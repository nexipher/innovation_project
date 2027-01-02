# 计划（当前代次 g8）

> **2026-12-14 当前状态（正式深判 Base，优先于下方历史记录）**：main 已合并 §14.130 深判基线与 §14.131 历史实验复盘（合并记录与后续计划见 §14.132）。当前共用 **`probe` / `trufor` / `pim`** 三专家工具池；快判沿用 **§14.84 legacy** 策略（fast prompt 27,754 chars / `7d4bfa117fab7a84`，1024 tokens，FIRST LOOK / LAST CHECK / candidate_exclusion 默认关闭），深判采用 **§14.130**（Qwen3-VL-8B-Instruct `0c351dd0…`、BF16、greedy、non-thinking、`max_new_tokens=2048`；deep prompt 41,654 chars / `c5236351e347a021`；正式深判评测配置 `first_look=false`、`last_check=true`、`candidate_exclusion=true`，保留匿名证据路径、稳定候选 ID、候选锚定裁剪、专家证据归属与分数/可靠性分档、LAST CHECK、最终标签一致性校验及 normal/final 协议分离）。§14.130 F60：总体 **53/60**、弃权 3、真图FP 2/24、局部T 9/18、局部FP 4/42、both **36/60**、bbox/pixel IoU **.3540/.3169**、调用 126、耗时 7509.5 s、最终格式耗尽 0；相对原 main §14.100：总体 53=53、both 33→36、局部 FP 6→4、IoU 上升、调用 157→126。历史完整路径存在潜在标签泄露风险，历史成绩保留作参考，后续深判实验统一以 §14.130 匿名路径版本作为对照基线。详见 `EXPERIMENT_REVIEW.md`、`KNOWN_ISSUES.md` §L 与 plan §14.132。
>
> **2026-11-08 当前状态（入口；覆盖历史段落中的过时表述）**：默认运行时工具箱是
> **`probe` / `npr` / `univfd`**；`freq` / `jpeg` / `noise` 已退役、仅 replay；`ela` /
> `frequency` v1 不注册。可选联合任务 `--tools probe,trufor` 已接入同一真实调用流程，
> 分别输出整图生成与局部篡改判断；**人工验收 pending**。2026-11-08 已取消机械总体推导、
> 增加五分档/PROBE 分类语义/TruFor 图标题色条与预测框 overlay；原 24 条为旧规则对照。
> 全局线 **PROBE 保留、SPAI 不接入**；
> **IML-ViT 代码与官方权重均已到位并完成 220 输入对照，但未选中**。
> GenImage test 有使用历史且无未见性，继续隔离；选择只用 dev/val。最新结果见 §11.4/§11.5/
> §11.7、§12 与 `docs/development/{GENIMAGE_GLOBAL_COMPARISON_20261105,LOCALIZATION_COMPARISON_20261105,IML_VIT_VERIFICATION_20261104}.md`。
> **2026-11-10 状态更新**：此前“暂不扩新源图”的验收阶段结束；按用户指令开展
> **200 张新源图开发评测**（仅 dev/val、JPEG q95、`probe+trufor`、certainty_v1、
> 贪心/non-thinking）。该批是 **development evaluation**，不是人工验收/SFT 数据；
> 组成、seed、路径、哈希、配置和运行安排见 §13。200/200 已完成，但 **TruFor 发生 131 次
> CUDA OOM，60 条真实局部篡改无一条有效局部测量**；整图维度可解释，局部维度无效，
> 结果与失败分析见 `sft_data/g8_dev_eval_20261110/DEVELOPMENT_EVAL_REPORT.md`。
> test 继续隔离，不训练。
> 历史段落保留当时记录；凡与本条冲突，以本条、§11、§12 和 §13 为准。

> **本文件从 2026-10-15 起只记当前代次的工作，只追加、不改写已写下的条目。**
> v1 计划（Qwen2.5-VL + PROBE/noise/jpeg/frequency_v2 时代，含其全部阶段与决策记录）已归档：
> `archive/legacy_v1_20261015/docs/plan_v1.md`，配套操作日志
> `archive/legacy_v1_20261015/docs/claude_operation_log_v1.md`。
> 归档索引：`archive/legacy_v1_20261015/MANIFEST.json`；旧路径映射：`archive/PATH_MAP.json`。
>
> 上位文档：`docs/design/NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md`（设计原案，有效内容见 §2–§6）、
> `docs/archive/NEW_GENERATION_NAMING.md`（代次/冻结/归档映射的规则）、
> `docs/design/CURRENT_PROGRAM_ARCHITECTURE.md`（当前架构）、
> `KNOWN_ISSUES.md`（问题清单）、`docs/development/TESTING.md`（测试分层与运行方式）。
> 文档布局见 §1b：**根目录保留四份日常文档及 §14.131 复盘报告 `EXPERIMENT_REVIEW.md`**，其余在 `docs/{design,development,archive}/`。

## 0. 当前状态（2026-12-14 更新；覆盖下文历史状态）

| 事实 | 值 |
|------|-----|
| 当前代次 | `g8`（`sft_data/g8/`，Qwen3-VL-8B-Instruct 固定 revision `0c351dd0…`；`g7` 及更早已冻结） |
| 运行时工具箱 | 共用三专家工具池 **`probe` / `trufor` / `pim`**；`npr` / `univfd` 仅显式 replay/历史测试，`freq` / `jpeg` / `noise` 仅旧 trace replay |
| 全局线 | GenImage q95 dev/val：**PROBE 保留，SPAI 不接入**（见 §11.4）；PROBE 同时作为三专家中的整图专家 |
| 定位线 | **TruFor/PIM 作为局部专家接入三专家自主深判；快判 §14.84 legacy，深判 §14.130 正式 Base**（见 §14.132）；IML-ViT 已核实但未选中 |
| 正式基线配置 | 快判：§14.84 legacy，Qwen3-VL-8B-Instruct、BF16、greedy、non-thinking、1024；深判：§14.130，同模型、BF16、greedy、non-thinking、`max_new_tokens=2048`；深判正式评测配置 `last_check=true`、`candidate_exclusion=true`、`first_look=false`，匿名证据路径、normal/final 协议分离、最终标签一致性门 |
| test | 无可靠未见性：新 test 旧划分为 train 1,258/val 37/test 42/holdout 13，旧 test 30/286 先验使用；test 隔离 |
| 默认策略 | `v3`（Qwen 主导；`config.HALTING_POLICY`，可用 `FORENSIC_HALTING_POLICY` 选择 v1/v2 复算） |
| 数据布局 | 代次是目录、批次名是纯名字：`sft_data/<generation>/{trajectories,variants,review,train/batches}/<batch>/`；三个写入入口的 `--generation` **必填** |
| 冻结 | `sft_data/FROZEN.json` 以 **(代次, 批次)** 为身份，代码层拒收；**两级**：未登记代次一律拒、冻结代次下不得新建任何批次、已登记冻结批次走 `--allow-frozen` 复算。九个写入入口同一函数 |
| 归档 | v1 全部产物已移入 `archive/legacy_v1_20261015/`（34 项、2141 个文件），逐文件核对通过 |
| 上一批实测 | **§14.130 F60**：总体 53/60、弃权 3、真图FP 2/24、局部T 9/18、局部FP 4/42、both 36/60、bbox/pixel IoU .3540/.3169、调用 126、耗时 7509.5 s、0 runtime failure、0 format exhausted、匿名路径 129/129；对照见 §14.132。历史 `g7_b2` 等记录保留在下方历史段落 |

## 1. 阶段 1（**已完成，2026-10-15**）：目录隔离、冻结升级、归档

清单见 `docs/archive/NEW_GENERATION_NAMING.md` §6。执行记录（每一步做了什么、核对了什么）见
`claude_operation_log.md` 2026-10-15 的两条。当前状态：

- [x] 1. `utils/batch.py`：`batch_paths(batch, generation=None)` 支持嵌套布局；`assert_not_frozen_batch` 要求显式代次；`frozen_batches()` 返回 `{(generation, batch): entry}`；`resolve_path()` 查 `archive/PATH_MAP.json`
- [x] 2. `sft_data/FROZEN.json` 加 `generations` 索引；新建 `sft_data/GENERATIONS.json`；建 `sft_data/g8/` 空骨架
- [x] 3. 写入入口加**必填** `--generation`：`generate_trajectories_g4` / `build_final_v2` / `apply_review` 之后，逐次补齐 `build_variants_g4`、`admit_trajectories_g4`、`build_review_workstation`、`record_review`、`build_review_from_trajectories`、`g7_select_sources`——**共九个**，清单写在测试里（`tests/test_batch_binding.py` 的 `WRITERS`），漏一个就红
- [x] 3b. 冻结检查升级为**两级**（`assert_generation_is_writable`）：未登记代次一律拒（拼错代次名无 `--allow`）；冻结代次下**不得新建任何批次**（换个没登记的批次名也不行）；已登记的冻结批次仍可用 `--allow-frozen` 做带标记的复算
- [x] 4. 归档移动：docs+history 34 项 → `archive/legacy_v1_20261015/{docs,experiments,review}/`；**代码一个都没动**
- [x] 5. 写 `MANIFEST.json`（四段结构 + 留在原位清单 + 使用限制）、`PATH_MAP.json`、`NOTE.md`
- [x] 6. 移动前后摘要核对：`archive_inventory.py --verify` 通过；另加 `archive_v1.py --verify` 逐文件对 `HEAD` blob 核对（含 438 页登记过的链接改写）
- [x] 7. 路径修正：历史复算脚本走 `resolve_path` 并在报告里写 `resolved_from_archive`；训练/出集脚本拒绝读取归档的 v1 数据（`--allow-archived` 才放行，且打印横幅）
- [x] 8. 新版 `plan.md`、`claude_operation_log.md` 建立，顶部指向归档历史
- [x] 9. README 统一改写：删旧字段，只留当前能跑的内容 + 指向归档的一句话；`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md` §7 数据布局同步
- [x] 10. 测试路径修正并全绿（core 348 / module 919 / full 1157 passed）→ 提交本阶段

**本阶段额外发现（见操作日志）**：`resolve_path` 对单文件条目的尾斜杠 bug；`batch_inventory`
在归档后再次出现"无导出文件"假零；`g7_label_transitions` 与若干测试因空读而静默退化为零/跳过。

**本阶段不做**：不搬任何代码文件（`experts/frequency.py` 等退役实现仍被包导出与测试导入，退役放到阶段 4 与导入方一起改）；不解除任何冻结门禁；不建新版运行时校准表。

## 1b. 阶段 1 收尾：根目录文档归类（2026-10-15，用户指定）

**规则**：根目录原则上只保留四份日常文档，其余按用途归类；**不改写历史资料、不改变运行逻辑**。（2026-12-14 补充：按用户要求保留 §14.131 历史实验复盘 `EXPERIMENT_REVIEW.md` 于根目录，作为正式基线合并的配套报告；`tests/test_doc_layout.py` 白名单同步加入该文件。）

| 去处 | 文件 | 理由 |
|------|------|------|
| `docs/design/` | `active_forensic_agent_tasks.md`、`Reasoning_Framework.md` | 需求与设计资料留存，原始需求不改写 |
| `docs/design/` | `CURRENT_PROGRAM_ARCHITECTURE.md` | 继续描述实际架构；架构重大变化时同步更新 |
| `docs/design/` | `NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md` | 有效内容已整合进本文件（§1–§7 与 §2/§3/§4 的验收条件），原案留存避免重复维护 |
| `docs/archive/` | `ARCHIVE_INVENTORY.md`、`archive_inventory.json` | 归档预检快照（只作历史证据，不再重生成） |
| `docs/archive/` | `NEW_GENERATION_NAMING.md` | 代次/冻结/归档映射的规则记录，§6 已执行完毕 |
| `docs/development/` | `TESTING.md`、`docs/development/agent.md` | 测试与工程协作规范 |
| 根目录（保留） | `README.md`、`plan.md`、`claude_operation_log.md`、`KNOWN_ISSUES.md` | 四份日常文档 |

**`docs/development/agent.md` 的位置核实**：迁移前查过——没有任何工具依赖它的位置（`.claude/settings.local.json` 无 hook；
没有代码 `open()` 它；Claude Code 读的是 `CLAUDE.md`，根目录不存在该文件）。代码与文档里对
`docs/development/agent.md §x` 的引用都是**散文引用**，不构成路径依赖，因此**不保留根目录入口**，随本次一并移入
`docs/development/`，并把散文引用补上目录前缀。

**验收（执行结果，2026-10-15）**：

- [x] ①九个文件移动：`git status` 全部显示为 `R`（重命名），无内容增删
- [x] ②当前文档 20 条相对链接全部可解析（写入失效链接的自动检查：`tests/test_doc_layout.py`）
- [x] ③读文档路径的测试与脚本改到新路径：`tests/test_config_fingerprint.py`、
      `scripts/archive_inventory.py`（输出路径改为 `docs/archive/`）、`scripts/archive_v1.py`（读取清单的路径）
- [x] ④`core` 348 / `module` 927 / `full` 1169 通过（新增 8 项文档布局测试）
- [x] ⑤运行逻辑零改动（只改路径、链接与注释里的文件名）

**执行中发现并修掉的两处核验失效**（都是"核验本身不成立"而非数据问题）：
①`archive_v1.py --verify` 原来拿 `HEAD` 当移动前参照，移动提交之后 `HEAD:plan.md` 已是**新**计划，
于是把归档的 v1 计划误报为"内容变更"——改为以**新增归档路径的那个提交**（即移动提交）的父提交为参照；
②`archive_inventory.py --verify` 不认识文档归类，把移入 `docs/design/` 的提案误报为"缺失"——
改为按新位置说明并计数。两者现在都通过，且①在提交后仍然成立（比"必须提交前跑"更强）。

## 2. 已确认决策（实施中不再重开讨论）

来源：`docs/design/NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md`（2026-10-15 方案，已确认部分）。
**本节是唯一在用的版本**；原案留存只作设计依据。

| # | 决策 | 说明 |
|---|------|------|
| D1 | 主模型迁移到 **Qwen3-VL-8B**（具体 checkpoint 待定） | 是视觉语言模型，**不是**纯文本 Qwen3-8B |
| D2 | 候选专家组 = **PROBE + noise（候选）+ NPR + UnivFD** | frequency_v2 与 jpeg **退出**；四专家是初始方案、不是硬约束 |
| D3 | **保留 v3 决策原则** | Qwen 主导调用、停止、结案；外部控制器只做执行、协议与边界安全控制，**不静默改判** |
| D4 | 新版运行时**关闭参考后验与预计收益** | 已决定，不再作为待选项：真正停止计算与提示注入，不是只在提示词里藏字段；离线对照独立保留 |
| D5 | 先采用**原始分数＋明确含义**基线 | 每专家一个主要原始分数＋尺度/方向/限制；不强制统一概率，不预先决定永不校准 |
| D6 | 证据包：**模型可见精简 / 后台记录完整** | 见 §3 的交付步骤 4 |
| D7 | 旧实验不进入新版 SFT | 新版数据只在 `sft_data/<generation>/` 生成 |
| D8 | 冻结与归档**不解除**门禁 | 训练入口拒收冻结来源与 `frozen_batch_used=true` 材料 |
| D9 | **不要同时大规模更换模型、提示词、专家和数据** | 一次只动一层，否则退化定位不了 |
| D10 | 分数语义必须**核实**后才能用 | 对照原论文/官方推理代码/实际权重核实字段的计算方式、尺度、正负方向、预处理与聚合，并用样例验证；**不按字段名推测** |

## 3. 实施步骤与验收条件

八步，顺序即依赖顺序（提案 §10）。每步的验收条件来自提案 §2/§4/§7/§8 的对应条款。

| # | 步骤 | 验收条件 | GPU |
|---|------|----------|-----|
| 1 | **归档与新代次目录** ✅ 已完成（§1/§1b） | 清单可追溯、摘要一致、新旧路径互不覆盖、新版批次命名不被旧登记误拦截 | 否 |
| 2 | **Qwen3-VL 迁移冒烟**（未开始） | ①单张图正确进入多模态输入且模型能描述具体场景；②输出一个合法工具请求且控制器真的执行了一次；③工具结果进入正确的后续消息且被准确引用；④调用之后仍有必要的图像上下文，结案可解析；⑤**模型原始回复、最终采用回复、外部控制原因三者分别留存** | 先 Mock（CPU），真模型需授权 |
| 3 | **候选专家独立评测**（准备完成，待授权） | 固定权重/预处理/输出尺度与方向；首轮开发集 **100 源 × (original + jpeg_q95) = 200 输入/专家**，q85/q70 暂缓；报告跨生成器 AUROC+CI、官方阈值下召回/平衡准确率、失败数、耗时与内存；**错误重合只作描述性分析**，不设硬性准入线；noise 同标准参评 | 是（需授权；SPAI/AIDE 已就绪） |
| 4 | **精简证据包 + v3 解耦**（未开始） | 运行时不再计算或使用参考后验与预计收益；不因旧后验/权重/校准表限制合法调用；重复请求不重复执行；边界截断原因可追溯；结论、报告与原始回复的差异有明确记录；方向检查改按**经核实的原始 score 语义**，不因校准字段消失而静默跳过 | 否 |
| 5 | **小批端到端验收**（未开始） | 视觉分析、证据忠实性、重复调用、安全停止、完整记录逐项过；**此阶段必须能人工查看原始图像、实际投递的证据包与完整原始对话**；通过后才允许扩大生成（可用最小审阅视图，不必等完整工作台） | 是（需授权） |
| 6 | **新版数据生成**（未开始） | 在新代次目录下生成；旧批次不混入；批次记录含模型/提示词/专家权重/预处理/schema/代码身份 | 是（需授权） |
| 7 | **工作台更新与人工审核**（未开始） | 核对 `KNOWN_ISSUES.md` 已修改项的**真实效果**，不只看自动通过率；原始对话 vs 实际监督内容对照、图片与分数语义、停止原因准确展示 | 否 |
| 8 | **SFT**（未开始） | 只有新版候选通过审核与训练门禁后启动 | 是（需授权） |

**测试与 GPU 纪律**：按 `core`/`module`/`full` 三层执行；GPU 任务逐次说明资源需求并获得授权，
**不以大量模拟测试替代真实模型验收**。

## 3b. 阶段 2 执行细则（2026-10-15，用户授权）

**已核实的事实（先核实再动手）**：

| 项 | 值 |
|----|-----|
| 模型 | `Qwen/Qwen3-VL-8B-Instruct`，**固定 revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`**（2025-10-15） |
| 许可 | **apache-2.0**（模型卡明示；与 PROBE 的"许可未声明"不同） |
| 体量 | 17.55 GB（4 个 safetensors 分片 + 处理器/模板文件，共 16 个文件） |
| 推理模式 | **non-thinking**：模型自带的两份模板（`chat_template.json`、`tokenizer_config.json`）都**没有** `enable_thinking` 开关——Instruct 版没有思考模式，要 thinking 得换 Thinking 变体。客户端在加载时复核这一点，不靠猜 |
| 依赖 | 本机 `transformers 5.14.0` **已含** `Qwen3VLForConditionalGeneration` / `Qwen3VLProcessor`；`torch 2.5.1+cu124`；无 `flash_attn`（用 sdpa/eager）；`huggingface_hub 1.23.0` |
| 下载方式 | `HF_ENDPOINT=https://hf-mirror.com` + **`HF_HUB_DISABLE_XET=1`**（镜像不代理 xet 的 CAS：走 xet 时权重分片 401，只有小文件能下——第一次失败即此）；**只进 HF 缓存，不设 `--local-dir`**，避免缓存与本地目录各存一份 |
| 落地文件系统 | `/`（overlay）：清理中断残留后 21.08 GB 可用，模型 17.55 GB，余约 3.5 GB；下载脚本带**看门狗**，可用空间低于 1.5 GB 即停止 |
| 用户后续动作 | 之后会删除 2.5-VL 旧模型（16 GB）给专家组腾位置——**未经确认不代删** |

**执行结果（2026-10-15 当日完成）**：

| 项 | 结果 |
|----|------|
| 权重下载 | ✅ 17.55 GB 全部落地（exit 0，0 个不完整分片），固定 revision，只进 HF 缓存 |
| CPU 协议测试 | ✅ 六项全过（Mock 客户端）；`core` 358 通过、`module` 938 通过 |
| **processor 预验证** | ✅ 真实 processor：2602 输入 token 中 **1024 个图像占位 token**，`pixel_values` [4096,1536]，两处 `image_token_id` 一致（151655） |
| **GPU 冒烟（真模型 + 真 PROBE）** | ✅ **六项全过**：①图像进输入（3817 token / 1024 图像 token）②一次合法调用（probe）③后续轮引用证据 `aigi_discriminator_score` ④结案可解析且收尾轮仍有图像 token ⑤三类记录分别留存 ⑥首轮视觉观察 125 字并另列疑似异常 |
| **实测显存** | 模型加载 **7.2 s**、权重显存 **17.53 GB**；整轮峰值 **18.6 GB**（4090 24 GB）；单会话 **53.4 s** |
| 判定正确性（单例） | Midjourney 图：PROBE P(Fake)=1.0，模型结案 Fake、confidence 0.984 ✓（真值 Fake） |

产物：`sft_data/g8_smoke/<时间戳>/{smoke_report.json,session_record.json}`；
`gpu_sessions_20261015/` 保存 GPU 会话的完整记录（含证据链）。

**实现清单（本阶段交付）**：

1. `mllm/qwen3_client.py`：`Qwen3VLClient`，复用既有协议实现（消息构建、格式纠错环、`ask()`），只替换模型类与处理器；
   **revision 固定进代码**；`inference_mode`（thinking / non-thinking）必须**验证模板真的支持**再设置，不支持就报错——
   不声称一个没设上的模式；权重身份（revision + 分片大小 + index 摘要）随客户端可取。
2. `scripts/g8_smoke.py`：最小冒烟入口，**只注册新版工具箱**（Mock 模式：`MockProbeExpert`；GPU 模式：真 PROBE + 一个固定 Mock 专家），
   产物写 `sft_data/g8_smoke/`，不进任何批次目录、不触发冻结门禁。
3. 五项断言（提案 §3）：①图像真的进入多模态消息（不是只给路径）；②一次合法调用被执行；③结果进入正确的后续消息且被准确引用；
   ④调用之后仍有图像上下文、结案可解析；⑤**模型原始回复、最终采用回复、外部控制原因三者分别留存**。
4. CPU 协议测试（`tests/test_g8_smoke.py`）：Mock 客户端跑通全流程并断言五项，纳入 `core`。
5. **GPU 验收（授权已获）**：真模型跑同一序列，验证图像输入、具体视觉描述、一次工具调用、结果引用、自主结案，并**实测显存**。

## 3c. 阶段 3：四专家独立评测（2026-10-15 起）

用户给定的口径（本轮确认）：

1. **重新处理全部源图，但保留数据划分**：约 9000 源图可由新模型与专家组重新处理，旧实验结果不混入；
   **不重新随机划分**——`train`（适配调试、生成 SFT）/ `val`（**专家选择、预处理与阈值选择、提示词验证**）/
   `test`（方案冻结后的最终验收，不进入 SFT 与开发决策）。**同一源图的 PNG/q70/q85/q95 变体必须同分区**；
   已参与历史开发的源图（旧 A/B/C 组与 `holdout`）如实记录，不重新冠名。
2. **参评：PROBE、noise、NPR、UnivFD**，Qwen 暂不参与融合。
3. **每次测量必须记录**：权重与代码身份、输入预处理、原始 score 及其**尺度与方向**、执行状态/耗时/错误。
   **Mock 只验证管线，不计入性能结果**。
4. **推进顺序**：CPU 接口准备 → 单图冒烟 → 小批专家评测 → 定专家与证据接口 → 小批 Agent 人工验收 →
   全量专家测分 → train 批量生成。

**已核实的事实（本轮，全部取自官方源码/实测，不是转述）**：

| 专家 | 事实 |
|------|------|
| **NPR** | 论文 *Rethinking the Up-Sampling Operations…*（CVPR 2024，arXiv 2312.10461）。分数 = `model(x).sigmoid()`，0–1，**高值偏 Fake**，官方阈值 0.5。预处理按配方开关：`no_resize`/`no_crop`、`Resize((loadSize,loadSize))` 或恒等、`CenterCrop(cropSize)`、**ImageNet 归一化**。模型 = 仓库 `networks/resnet.py` 的两段式 ResNet（只 layer1/layer2、`fc1=Linear(512→1)`、forward 内 `NPR = x - interpolate(x,0.5)`），参数 1.44M。**仓库根无 LICENSE（404）→ 许可未明确**。 |
| **NPR 权重**（两者架构相同、保存格式不同，**逐文件判定加载方式**） | A `NPR.pth`：17,393,733 B，sha256 `3939297e9399e0b992f87211610769d87d899de50d56da0204d6cbda2d483a53`，顶层含 `model/optimizer/total_steps` → **必须 `state_dict['model']`**（validate.py 写法；写成裸 dict 缺 146 键）。B `model_epoch_last_3090.pth`：5,842,385 B，sha256 `b67a91555ce786a6d0463ff0cb2b0b874d1c3f971b0e3febd2ae5618a80f7e8a`，裸 state_dict → **必须直接 load_state_dict**（test.py 写法；无 `model` 键）。**决定：A、B 都在 val 上测，由 val 选一个**（用户 2026-10-15）。C（GenImage 训练版）在 Google Drive，本机不可达，除非用户提供文件。 |
| **UnivFD** | 论文 *Towards Universal Fake Image Detectors…*（CVPR 2023，arXiv 2302.10174）。模型 = CLIP ViT-L/14 主干 + `fc_weights.pth` 线性头（实测 4083 B = 768×1）。预处理 **RGB → CenterCrop(224) → ToTensor → CLIP 归一化（无 Resize）**：mean `[0.48145466, 0.4578275, 0.40821073]`、std `[0.26862954, 0.26130258, 0.27577711]`。输出 = logit → `sigmoid` 0–1，**Real=0/Fake=1，高值偏 Fake**，默认 0.5 阈值，另有 `find_best_threshold`——**不得在最终测试集上搜阈值**。主干 URL 内嵌 sha256：`openaipublic.azureedge.net/clip/models/b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836/ViT-L-14.pt`（933 MB，本机可达）。仓库许可 **MIT**（WAIV 2025）；主干归 OpenAI，条款另档。 |

**落地位置（用户建议，已建）**：`/root/autodl-tmp/third_party/{npr/{repo,weights},univfd/{repo,weights,clip_cache}}`。

**分数语义登记**（阶段三评测与阶段四证据检查**共用同一份**）：每个专家一条，含
`source_name / 权重身份(sha256+repo commit+file) / 预处理(名称+参数) / 原始分数定义(字段、范围、方向) /
阈值口径 / 许可状态 / 评测状态(Mock|已测) / 已知限制`。**sigmoid 分数不等于本地校准概率**，登记里必须分开写。

**阶段三结论（2026-10-15，val 全量 284 源 × 4 格式 = 1136 张，错误 0）**：

| 专家 | val 整体 AUROC | 各格式 | 同设备成本 | 下一阶段角色（用户 2026-10-15 决定） |
|------|---------------|--------|-----------|--------------------------------------|
| PROBE | **0.9808** | 0.975–0.988（**不挑格式**） | 74.8 ms（GPU） | 主检测器，保留 |
| UnivFD | 0.8493 | 0.817–0.893 | 38.7 ms（GPU） | **进入小批 Agent 对照，尚不认定为必需专家** |
| noise | 0.6596 | 0.624–0.701 | 63.3 ms（CPU） | **退出新版默认工具箱**（历史实现与结果保留） |
| NPR-A | 0.6363 | PNG **0.9975**／JPEG 0.47–0.56 | 30.9 ms（GPU） | **PNG 条件下的补充候选**；JPEG 低分不得解释成强 Real 证据 |

**"是否提供互补信息"用源级配对 bootstrap 判定**（用户指正后的正确做法）：

| 组合 | 整体 Δ（源级） | PNG 格 | 结论 |
|------|---------------|--------|------|
| probe + npr-a | +0.0061 CI[+0.0025,+0.0108] P=0.000 | **+0.0228 CI[+0.0097,+0.0401] P=0.000** | **增益成立**，且集中在 PROBE 最弱的 PNG 格 |
| probe + univfd | +0.0030 CI[−0.0092,+0.0140] P=0.285 | +0.0093 CI[−0.0018,+0.0226] | **未证明增益，也未排除损害** |
| probe + noise | −0.0070 CI[−0.0215,+0.0059] P(Δ≤0)=0.838 | −0.0006 | 点估计为负但**未达显著**；退出理由落在弱判别力/格式敏感/语义负担，不是"已证明有害" |

**四条方法学纪律（本轮由用户指正写死）**：

1. **重采样单位是源，不是图**：1136 张变体来自 284 个源，按图独立重采样会把同一源的四份当独立样本，CI 约缩 √4。单格式格内每源恰一张，本无此问题。
2. **不允许"从不伤害"这类表述**：CI 含负值就只能说"未证明增益，也未排除损害"。
3. **固定等权 ≠ 没有选择偏差**：公式没有拟合参数，但在 val 上选 checkpoint／专家集合／使用条件是**方案选择**——这没问题，**前提是冻结后独立验收，且 test 不成为下一轮选型集**。
4. **组合层面的结论不得外推**：noise 的负增益只对"与 PROBE 等权平均"这一种组合成立。

**两条边界（同样写死）**：①**PNG 是容器，不代表没有 JPEG 压缩历史**——NPR 的适用条件写作"在当前 val 的 PNG 编码条件下表现强"，不是"所有 PNG 可靠"；②**计时必须同设备同范围**——NPR 的 271 ms 是 CPU、PROBE 的 74.8 ms 是 GPU，不能相减相比；同设备下 NPR **最便宜**（30.9 ms）。

**候选方案已冻结**：`sft_data/g8_eval/FROZEN_CANDIDATE_SCHEME.json`（角色、条件、成本、统计口径，以及 **test 的打开前置：证据接口、调用规则、提示词三者定稿之后**）。

**审计发现（阶段四输入）**：校准表按 `raw_metric` 建分箱（`utils/reliability.py::lookup`），而 token 同时带方向相反的 `strength`；`utils/evidence_ledger.py` 的数值核对**把两者任一都当作"模型引用的那个数"接受**——模型引用反向字段也能通过。阶段四的证据检查必须按语义登记判定模型指的是哪个字段。

**本阶段交付**：
1. `scripts/g8_evaluate_experts.py`：统一离线入口（`--expert probe|noise|npr|univfd|mock-*`、`--split val|test`、
   `--partition`、`--limit`），逐图记录原始分与耗时/错误，产出可比对的报告；`test` 分区**拒绝阈值搜索**
   （阈值只能在 val 上选，冻结后才用于 test）。
2. 分数语义登记表 + 载入器（含"按文件判定加载方式"的机制：试两种写法，**都不行就报错**，不静默换一种）。
3. CPU 管线测试（Mock 专家与 Mock 适配器），GPU 小批评测在 val 上跑。

## 3d. 阶段 4：接线与解耦（2026-10-15 起，用户指定五项）

顺序即用户给的顺序；每项独立提交、CPU 测试通过后再进下一项。**test 分区保持关闭**，
直到证据接口、调用规则、提示词三者定稿（见 §3c 的冻结方案）。

### 4.1 正式入口切换到 Qwen3-VL

`main.py` 目前 `--mllm qwen` 仍指向 Qwen2.5-VL。改法与本项目"当前即默认、历史须显式"的既有规矩一致：

- `--mllm qwen` → **Qwen3VLClient**（固定 revision，见 `mllm/qwen3_client.py`）；
- `--mllm qwen25` → 旧客户端，**仅用于 g7 复算**（与 `FORENSIC_HALTING_POLICY=v2` 同一性质）；
- 启动时把模型身份（repo/revision/dtype/推理模式）写进会话记录，便于批次版本绑定。
- 验收：`python main.py --image <img> --mllm qwen` 走 Qwen3；`--mllm qwen25` 仍可跑；
  `--dry-run`/CPU 路径不受影响（懒导入不被破坏）。

### 4.2 真正关闭参考后验与预计收益

现状：控制器仍加载校准表（`utils/reliability.py`），并计算 `posterior`、`tool_utilities`、
`conflict_score`、`redundancy_discounts`——冒烟报告里都能看到。要求"真正停止计算与提示注入"，
不是只在提示词里藏字段。

- **仅 v3 关闭**：计算与注入按策略版本分流；`FORENSIC_HALTING_POLICY=v1|v2` 的历史复算保持原样（独立保留）。
- 校准表在 v3 路径上**不再被加载**（`ReliabilityTable.load()` 不在 v3 初始化里调用）；调用旧字段的地方改为读登记表。
- 方向检查改按 **`experts/score_semantics.json` 的原始 score 语义**（字段、范围、方向、适用条件），
  不因校准字段消失而静默跳过；没有经验证的阈值/中性区间就不凭空设定。
- 验收（提案 §7）：v3 会话的报告里**不再出现** `posterior`/`tool_utilities`/`conflict_score`/`redundancy_discounts`；
  合法调用不因旧后验或校准表受限；重复请求仍不重复执行；边界截断原因可追溯；
  结论、报告与原始回复的差异有明确记录；v2 复算的输出与今天**逐字节一致**（回归）。

### 4.3 精简证据包与原始分数检查（PROBE / NPR-A / UnivFD）

- **模型可见**（按提案 §5 的表）：专家名、证据 ID、执行状态、测量范围、**一个主原始分数及其尺度与方向**、
  简短说明与适用限制、可选证据图及其含义。**后台完整记录**：权重/预处理/schema 版本、全部原始输出、耗时、投递轮次。
- 适用条件随分数一起给：NPR-A 写"在当前 val 的 PNG 编码条件下强，JPEG 格低分不等于强 Real"；
  UnivFD 写"中心裁剪 224，未看边缘"；PROBE 写"整图滑窗"。
- **原始分数检查**：账本按登记表判定模型引用的是**哪个字段**（修正 `raw_metric`/`strength` 任一都接受的缺陷），
  并核对数值与方向；引用反向或引用未投递字段 → 记为缺陷。
- 验收：三条证据的 token 字段集合固定且被测试锁定；乱写方向/数值/字段的构造样本全部被拒。

### 4.4 旧专家退出注册，更新提示词与调用规则

- 注册表只留 **probe / npr-a / univfd**；jpeg、frequency_v2 退出（**noise 也退出**，用户 2026-10-15 决定），
  实现与历史结果保留、可离线复算。
- 提示词按**登记表生成**（工具动作、测量范围、适用条件都来自同一份语义），不再是 v1 时代手写的三段表。
- 调用规则：保留单动作协议、请求去重、预算与超时；**判据不能用"证据不足"兜底**——工具缺席要如实呈现。
- 验收：默认工具箱身份明确；不加载未启用专家；完整 Agent 会话可运行；提示词里出现的每个专家都在注册表中。

### 4.5a 小批前的 CPU 核查（2026-10-15 完成，先于小批）

用户点名的三项，逐项做完并留下机械检查；**每一处都是先复现再修**：

| 用户要求 | 复查结果（修前） | 处置 |
| --- | --- | --- |
| 转换器适配精简包 | 账本只认完整 token 的字段名（`source`/`raw_metric`）。转换器喂给它的是 trace 里**当时投递的那段 JSON**，即精简包 → 整条被跳过：一次完全如实的引用被判 `fabricated_expert_result`（DEFECT）。**新主线的每个样本都会倒在审核这一关** | 账本认识两种形状（`ledger_view`：`expert`→`source`、`score.value`→登记表指定字段、方向取自逐值规则）；`_delivered_fields` 仍按投递戳算"模型能看到哪些字段" |
| 原始 `report` 不丢失 | 推理提示词要求 `<verdict>` JSON 带 `report`，而转换器渲染的答案里**没有这个字段**——训练出来的模型被教成写一个不含 report 的判决，与自己的说明相反 | 答案里带上**被采纳那一轮**的 `report` 原文（`adopted_report`，与 reasoning 同源）；那一轮没写就不含此字段，绝不代写 |
| 训练对话不重新注入后台字段 | 转换器用 `to_json(token)` 注入**完整 token**（`strength`/`raw_metric`/`calibrated_likelihood`/`reasoning`），即把模型没看过的字段塞回训练数据 | 按 token 自己的 `model_delivered` 重建投递形状；旧批次（无戳/`full`）保持不变以保证回放一致 |

复查过程中另外抓到的问题（都属"看起来跑通"这一类）：

1. **账本认不出新工具的名字**：`SOURCE_WORDS` 里没有 `npr`/`univfd`，模型写"NPR 的分数是 0.93"时整句话对账本**不可见**——不查数字、不查方向、不查编造。已补名字（与 probe/noise 同约定）。
2. **交付轮按次序对齐**：4.4 起会话可以在一次执行失败后继续，失败记录进证据链但**没有投递轮**，按次序对齐会把下一个 token 顶到上一轮的位置。改为按 `evidence_id` 认领（认不到时退回"第一个**可投递**的 token"）。
3. **状态小结把后台字段放回模型输入**：`_state_note` 原写 `P(Fake)=…／raw_metric=…／适用 …`，在精简包下面正好是被收起来的那些字段，而且与包**冲突**（包说 AI-generated，这行说"方向 —"，实测如此）。改为按投递形状说话（`_state_line`）。
4. **失败包带着"带方向的空分数槽"**：`model_visible` 对失败 token 仍给出 `score`（`value: None` 却带 `range`/`direction`/`threshold`），读起来就是一次中性测量。失败包现在**没有分数、没有尺度与方向**。
5. **登记表里混着两类读者**：`prompt_note` 与内部说明（`usage_conditions`/`limits`/阶段编号）曾经同格；noise 的"退役…仅供回放"与 `G7 fitting group` 这类台账词汇会随提示词送到模型面前。已按字段分家，并加**机械扫描**（`test_score_semantics.py` 的两类读者 + `scripts/g8_dump_model_inputs.py` 的词表扫描）。
6. **空段头描述着本次看不到的工具**：当前工具组全部由登记表供词，手写的 `WHAT EACH TOOL ACTUALLY MEASURES` 段正文为空，段头却还在（且带阶段编号）。空段现在整段不出现。

**证据（用户要的"打印几份实际模型输入"）**：`python scripts/g8_dump_model_inputs.py` →
`sft_data/g8_model_inputs/<时间戳>/model_inputs.md`，内容为系统提示词原文、一次真实会话的全部对话（CPU/mock）、逐值证据包（含 NPR 低分＝`Uncertain` 的边界与失败包）、内部标记词表扫描。**当前扫描结果：0 命中。**

### 4.5b 小批的生成入口（`scripts/g8_generate_batch.py`）

现成的 `generate_trajectories_g4.py` 是 **G4 多策略矩阵**的入口：它的策略表是旧工具箱（noise/jpeg/freq/probe）、客户端是 Qwen2.5、还要过 applicability 门禁——拿它跑 g8 小批意味着"验收看的管线"和"生成数据的管线"不是同一条。按 §5"必须在计划里写死"的精神，小批用**自己的入口**：

- **与验收入口同源**：会话由 `main.build_pipeline("qwen")` 构造（CUDA 门禁、专家不可用即拒、设备自动解析并打印），不是另写一份等价物；
- **闸门照旧**：`assert_not_frozen_batch`（生成新轨迹）、真实会话需 `FORENSIC_ALLOW_GPU=1`、`--dry-run` 走 mock（CPU 管道验证），`--limit` 可小跑；
- **可续跑**：已存在记录的变体跳过（断电/中断不必重跑）；
- **选源不藏**：变体来自 `build_variants_g4.py`（`--partition train`、类平衡抽样、固定 seed），清单与计数写进批次 `metadata.json`，与记录里的 `split/treatment/source_id` 对得上；
- **批次身份写进 `metadata.json`**：模型 revision 与精度、提示词 digest、三个专家各自的**设备**与权重身份、停机策略、投递形状（`model_delivered`）、以及"这批数据是用哪条入口跑的"。批次名 `b1`（用户 2026-10-15 选定），规模 **8 源 × 4 格式 = 32 会话**。

### 4.6 g8 审核工作台（验收专用，不改 b1 事实）

用户 2026-10-15 的八条要求。**只改展示与审核功能**：b1 的记录、trace、判定一律不动、不重跑模型。

**① 审核身份与失效**：决定绑 `(generation, batch, 样本内容指纹)`。指纹＝对**页面展示的内容**（记录里的判定/停止原因/计数器/引用检查 + trace 里逐轮原文）做规范化 JSON 的 sha256 前 16 位。重渲染而内容不变 → 指纹不变 → 决定保留；内容变了 → 指纹变 → 旧决定标**已过期**，**不自动继承**，也绝不悄悄沿用。导入时 generation/batch/指纹三者任一不匹配即**拒绝**（跨代次、跨批次导入一律拒）。
**② 存储两层**：浏览器 `localStorage` 只是**草稿**；写回仓库要走 `scripts/g8_review_import.py <导出文件>`，它经同一套校验后追加到 `sft_data/g8/review/<batch>/dispositions.jsonl`。页面必须写明"浏览器里保存 ≠ 已写回仓库"。**不复用** `sft_data/review/dispositions.jsonl`（那是训练口味的处置台账）——验收与训练分开。
**③ 验收 ≠ 训练**：按钮叫「通过（本次审核）」，只表示这一条**行为**通过；页面说明它**不会**让样本变成可训练，也不接 `admit_trajectories_g4`（那会把 32 条全挡在外面）。
**④ 原文可核对**：区块名改为「已记录的会话原文」；助手文本按 trace 原样展示、**不总结不补写**；逐轮标注来源（模型输出／工具返回（投递包）／控制器提示／任务下发）；JSON 除美化外给**原始文本** `<details>` 与 **trace 下载链接**。
**⑤ 投递与后台分开**：主区展示 **trace 里保存的实际投递包原文**（不再用当前 `model_visible()` 重新生成冒充历史输入——那是拿今天的代码改写过去的输入）；后台完整证据（token 全字段）另设折叠区。摘要可截断，但必须有完整展开入口。
**⑥ 审计信息补齐**：原图与**实际输入变体**（两张）、真实尺寸（并写明来源）、模型与专家版本（批次 `metadata.json`）、停止原因、请求/执行/重复计数、**引用检查的具体发现文本**（不只数量）；未记录的项标「未记录」。
**⑦ 日志完整性**：页面给每批一张"日志完整性"表，逐项标已记录/未记录。**b1 缺三项**（初始 system prompt、每次调用的多模态输入、客户端内部重试）——如实标注，**不事后重建冒充原始日志**。后续批次补记：客户端累积每次调用的输入统计与每次尝试的原始输出（含被格式校验拒掉的那次），控制器在结束时把这些写进 trace metadata。
**⑧ 验证后再交付**：测试覆盖进度保存（草稿合并语义）、导入导出隔离、内容变更失效、原文一致性（页面里助手文本与 trace 逐字相同）、图片链接可达、以及"审核不触发训练"（页面与导入路径都不写训练产物）。

### 4.8 b2 预注册：协议修订的配对验证（跑之前写死）

b1 的人工审核（14 通过 / 18 待修）指向的是**措辞与引用纪律**，4.7 据此改了协议。b2 的唯一目的就是验证这些修订是否改变模型行为，**不是**扩大生成。

**设计**：`g8 / b2`，与 b1 **同一批 8 源 × 4 格式**（同一 seed，配对），32 会话；**输入文件是 b1 的逐字节副本**（`sft_data/g8/variants/b2/` 由 b1 复制而来，每条记录 sha256/bytes，核对 32/32 一致）——不靠"同 seed 重建"来假定相同；除提示词外全部条件相同——Qwen3-VL-8B@`0c351dd0`、v3、精简包、probe/npr/univfd、贪心、非 thinking、固定 revision。提示词指纹：b1 = `af7003e17e0d6a42`，b2 = `8d664a768bb74e9d`（`FORENSIC_SYSTEM_PROMPT` 哈希 `a01272f96bbd66c7 → 259069a1ddb66348`）。

**判据（先写死，跑完用 `scripts/g8_protocol_audit.py` 同一口径数，不许事后改）**：

| 判据（只看模型输出轮） | b1 实测基线 | b2 目标 |
| --- | --- | --- |
| 疑罪从无 / presumption of innocence | 4 处 / 4 会话（12%） | **0 处**（提示词的邀请已删；再出现是模型自带） |
| "无其他专家冲突／证据链足够强／已交叉验证" | 19 处 / 18 会话（56%） | **≤ 6 个会话** |
| "压缩/编码/噪声已被排除或无影响" | 23 处 / 16 会话（50%） | **≤ 6 个会话** |
| 结案声明证据范围（专家数/是否跨专家对照） | **0/32（0%）** | **32/32** |
| 判定与真值一致 | 32/32 | ≥ 32/32（不得下降） |
| 引用检查缺陷 / 投递形状 | 0 缺陷；全 slim | 0；全 slim |

**防"机械加一句"**：判据只数"有没有说"；另人工抽查 8 条（每生成器/格式各一条）核对"说得对不对"，报告里引用原句。b2 仍属**行为验收**，不自动可训练。

### 4.8b b2 结果与判据口径更正（2026-10-18，跑后记录，不改预注册目标）

**b2 实跑（32 会话，输入与 b1 逐文件相同，仅提示词不同）**：

| 项 | b1 | b2 |
| --- | --- | --- |
| 正确 / 错误 / 弃权 / 未形成结论 | 32 / 0 / 0 / 0 | **27 / 0 / 5 / 0** |
| 工具调用分布 / 停止原因 | 1×32 / model_concluded×32 | 1×32 / model_concluded×32 |
| 耗时（均 / 最长） | 27.5 s / 43.2 s | 26.2 s / 36.5 s |
| 日志完整性（系统提示词 / 调用明细 / 尺寸） | 0/32 / 0/32 / 32/32 | **32/32 / 32/32 / 32/32** |
| presumption（会话） | 4（12%） | **0** ✓ |
| overclaim（会话） | 19（59%） | **0** ✓ |
| excluded（会话） | 2（6%） | **0** ✓ |
| 结论轮声明证据范围 | 0/32 | **32/32** ✓ |

**未达标的预注册项**：判定一致率 27/32 < 32/32。5 条弃权**全部是 Fake 且 probe ≥0.98**（0.980–0.9998），理由均为"仅一个专家提供测量、未做跨专家对照"。按用户口径弃权单列、**不计为错误**；但"是否接受为合理弃权"属于人工验收判断——若不接受，协议需要下一轮修订（例如明确"单一有效测量在结案时可以足够，只要说明未做对照"）。

**判据口径更正（如实记录）**：初版检测器把两类**正确行为**误算成问题——"无其他专家提供交叉验证"（新协议要求的诚实声明）与"未发现压缩伪影"（RULES 8 允许的视觉观察）。更正后：b1 的 excluded 从 23 处/16 会话降为 **2 处/2 会话**（与人工审核点过的 3 条基本吻合），overclaim 19→**19** 会话（语句形态不变），scope 仍为 **0**。检测器现在按**意图**判定（物证词不算点名专家；诚实缺席不算吹嘘；观察不算排除断言），并加了正反例测试。**预注册不达标项的结论不受口径更正影响**（b2 的 5 条弃权是结果层面的，不是检测器造成的）。

### 4.9 外部泛化评测（2026-10-18 用户定稿）

与 b2 **两条独立任务线**：b2 验证协议修订（b1 的 32 个输入），这一条测外部图上的泛化。**两条线都不自动产生可训练 SFT 数据**（批次 `purpose` 字段分别记 `protocol_acceptance_only` / `external_evaluation_only`）。

**输入：100 张固定源图 × 2 个条件 = 200 个输入文件**（`dataset/mnw_div2k/inputs_manifest.json`）：

| 条件 | 处理 |
| --- | --- |
| `original` | 下载文件原样引用，不改动（哈希与固定清单逐一核对） |
| `jpeg_q95` | 真假两半用**同一编码器、同一参数**重编码，不缩放 |

编码器身份写在清单里（Pillow 11.0.0｜libjpeg 6.2｜quality 95｜subsampling 2｜optimize/progressive 关）。统一 JPEG 只控制**最终编码流程**：MNW 源本身是 JPEG（历史压缩代数未知）、DIV2K 是 PNG，两个来源的编码代数不同；**不得**把 JPEG→PNG 解释为未压缩，也不把该条件当作"消除格式混杂"。

**对象与次数（完全相同的输入）**：PROBE 200、NPR-A 200、UnivFD 200（共 600 次专家测量）；完整 Agent **200 会话**（不是 50 张子集）。执行顺序：**专家基线先跑**；Agent 在 b2 验收、协议冻结之后再跑。专家分数**不预注入** Agent 输入——Agent 只看到自己实际调用后返回的证据，内部工具调用另计。

**分析（按生成器 × 条件）**：每组 = 某生成器 20 Fake + 同一组 20 DIV2K Real（n=40，单标签组算不了 AUROC）；20 张 Real 在四个生成器组间复用 → 组间不独立，只作组内解释。两种条件作用在同一批源上 → **按源配对**比较（配对 ΔAUROC，bootstrap 按源重采样），不把两种条件当独立样本比 CI。指标：组内 AUROC+95%CI、按登记表既有阈值判对的数、Fake/Real 分数分布；格式与分辨率分别列出；不跨组汇总、不给单一总分。

**用途限制**：仅外部评测；不用于 SFT、阈值拟合或专家选型后反复调参；不宣称逐图绝对未见（DIV2K 为学术用途、MNW 仅非商业评测）。真实/合成在来源、分辨率、题材上三重混杂，报告必须按组与条件分开。

**成本**：Agent 200 会话按 b1 实测约 27 s/会话 ≈ **1.5–2 小时**（不含审阅）；专家 600 次测量在分钟级。

**入口**：专家基线 `scripts/g8_external_eval.py`（读 `inputs_manifest.json`，逐条写 `scores.jsonl`，可 `--resume`；报告按 生成器×条件 给出 AUROC+95%CI、登记表阈值判对率、以及两种条件的**配对 ΔAUROC**）。它不训练、不调阈值，报告头写明用途限制。

### 4.9b 外部专家基线结果（2026-10-18 跑后记录）

**运行**：`python scripts/g8_external_eval.py --device cuda`，600 行分数写入
`sft_data/g8_external_eval/20261018_202449/scores.jsonl`（sha256
`a4937e110e7c139f05779ec362f8115e7af3d621f4178e55a0f2dc9a166a58bf`，600 行，未重测）。
单次耗时中位数：PROBE 209.8 ms、NPR 57.4 ms、UnivFD 55.4 ms。

**报告口径修正（跑后发现，只改报告不改分数）**：第一版报告按"来源组 × 条件"分组，
而每个来源组只有单一标签（生成器组 20 Fake、DIV2K 组 20 Real），AUROC 全为 `None`。
按 §4.9 的设计改为**跨组配对**：每组 = 该生成器 20 Fake + 同一条件 20 DIV2K Real
（n=40）；配对键是**源**（`source_id`/`source_path`），不是带条件后缀的
`variant_id`（`__original`/`__jpeg_q95` 跨条件永不相等——第一版重建曾因此得到 0 对）。
报告可由 `--report-only <scores.jsonl>` 从既有分数重建，不重跑测量。

**输入构成（报告 `composition` 字段）**：`original` 条件 Fake=80 JPEG / Real=20 PNG；
`jpeg_q95` 条件 Fake=80 JPEG / Real=20 JPEG。**标签与容器在 original 条件下完全混杂**，
这是 DIV2K 原图为 PNG、MNW 原图为 JPEG 造成的，报告必须带着这个前提读。

**组内 AUROC（n=40，95% bootstrap CI）与登记表阈值判对率**：

| 组 × 条件 | PROBE | NPR-A | UnivFD |
| --- | --- | --- | --- |
| Adobe_Firefly_v4 / original | 1.000 [1.000,1.000]｜acc 0.975 | 0.203 [0.060,0.368]｜acc 0.325 | 0.815 [0.664,0.942]｜acc 0.75 |
| Adobe_Firefly_v4 / jpeg_q95 | 0.995 [0.977,1.000]｜acc 0.95 | 0.198 [0.057,0.348]｜acc 0.475 | 0.838 [0.693,0.945]｜acc 0.75 |
| ByteDance_Seedream_v4 / original | 1.000 [1.000,1.000]｜acc 1.0 | 0.135 [0.025,0.275]｜acc 0.325 | 0.493 [0.299,0.679]｜acc 0.475 |
| ByteDance_Seedream_v4 / jpeg_q95 | 1.000 [1.000,1.000]｜acc 0.975 | 0.100 [0.021,0.202]｜acc 0.475 | 0.555 [0.361,0.737]｜acc 0.475 |
| Google_Imagen4 / original | 0.995 [0.975,1.000]｜acc 0.95 | 0.140 [0.033,0.267]｜acc 0.325 | 0.373 [0.188,0.556]｜acc 0.475 |
| Google_Imagen4 / jpeg_q95 | 0.990 [0.960,1.000]｜acc 0.925 | 0.135 [0.030,0.263]｜acc 0.475 | 0.448 [0.248,0.635]｜acc 0.50 |
| Midjourney_v7 / original | 0.995 [0.973,1.000]｜acc 0.925 | 0.151 [0.037,0.284]｜acc 0.325 | 0.393 [0.212,0.578]｜acc 0.475 |
| Midjourney_v7 / jpeg_q95 | 0.990 [0.960,1.000]｜acc 0.90 | 0.250 [0.099,0.422]｜acc 0.475 | 0.400 [0.228,0.591]｜acc 0.475 |

**配对 ΔAUROC = jpeg_q95 − original（按源配对，bootstrap 按源重采样）**：

| 组 | PROBE | NPR-A | UnivFD |
| --- | --- | --- | --- |
| Adobe_Firefly_v4 | −0.005 [−0.023, 0.000] | −0.005 [−0.194, 0.176] | +0.023 [−0.023, 0.071] |
| ByteDance_Seedream_v4 | 0.000 [0.000, 0.000] | −0.035 [−0.194, 0.113] | +0.063 [0.000, 0.135] |
| Google_Imagen4 | −0.005 [−0.023, 0.000] | −0.005 [−0.149, 0.126] | +0.075 [0.008, 0.162] |
| Midjourney_v7 | −0.005 [−0.028, 0.005] | +0.099 [−0.061, 0.273] | +0.008 [−0.051, 0.073] |

**读法（逐条限制写在这里，不允许下游丢掉）**：

1. **PROBE 在全部 8 个组×条件上 AUROC 0.99–1.0**，阈值 acc 0.90–1.0，jpeg 重编码的
   配对 Δ 均不显著（CI 含 0）。但**这是第三方 AIGI 检测器**（ModelScope
   `shuinishaojiu/PROBE-AIGI-Detection`，上游未声明训练语料）："外部"只表示**未参与
   本项目的专家选择/阈值选择**，不表示其上游训练集未见过 MNW 类图像；不得写成
   "未见生成器泛化"，也不得据此宣称本项目的方法有效。
2. **NPR-A 的分数在本外部集上方向反转**：AUROC 0.10–0.25，全部 80 张 MNW 假图
   **精确为 0.0**；DIV2K 原图（PNG）均值 0.3634、35% 过阈值；同一批 DIV2K 转
   jpeg_q95 后均值 0.0451、5% 过阈值。这与 b1/val 上"PNG 格 AUROC 0.9975、JPEG 格
   0.47–0.56"一致：**NPR 的分数跟着容器/压缩史走，而不是跟着生成器痕迹走**。
   b1 val 的 PNG 高 AUROC 是格式混杂下的表观值，不能当作外部检测能力。NPR 仍可
   在**明确标注适用格式**的域内证据里使用，但其证据必须带 `measurement_scope`
   与格式条件，不能外推。
3. **UnivFD 在四个生成器上 3 个接近或低于随机**：Adobe 0.815–0.838，ByteDance
   0.493–0.555，Google 0.373–0.448，Midjourney 0.393–0.400；假图均值大多 ≤0.05，
   DIV2K 真图均值 0.113（高于假图）。其 b1 独立判别力 0.849（0.817–0.893）没有
   迁移到这批外部生成器。jpeg 条件对 Google 的 Δ 为 +0.075（CI 0.008–0.162），
   但两种条件的 AUROC 都**低于随机**——不构成"条件使专家可用"的证据。
4. 配对条件只统一**最终编码流程**，不消除历史压缩代数、来源、题材、分辨率差异；
   不把 jpeg_q95 当作"消除格式混杂"的条件。20 张 DIV2K Real 在四组间复用，
   组间不独立，只作组内解释；不跨组汇总、不给单一总分、不拟合阈值。
5. 这批结果**不产生可训练 SFT 数据**，也不据此调专家阈值或挑选专家。

### 4.12 执行顺序与**硬暂停点**（用户 2026-10-18 定稿）

顺序是死的，且第 ③ 步不是"建议"：

1. **检查 + 真实冒烟**：GPU 可用、三专家权重可加载、b2 的 32 个输入与 b1 逐文件相同 → 冒烟六项。
2. **b2 32 会话** → 重建审阅页，跑 `g8_protocol_audit.py --batch b1 --batch b2` 出并排对照。
3. **暂停，等人工验收**：全部命中/错误/弃权逐条复核 + 抽查 8 条未命中。**不自动继续。**
4. **外部专家基线可独立先跑**（`scripts/g8_external_eval.py`，600 次测量）——它不依赖 Agent，也不改协议。
5. **b2 验收通过、协议冻结之后**，才跑外部 Agent 的 200 会话。

**冻结是用户的显式动作**（写进 `sft_data/FROZEN.json`），代码不自动冻结。第 5 步的前置条件做成了**门禁**而不是文字：`g8_generate_batch --purpose external_evaluation_only` 在启动前调用 `assert_protocol_accepted()`，要求 (a) `g8/b2` 已在 FROZEN.json 里，(b) b2 验收台账每条的最新决定都是 `pass` 且不过期；缺任一项直接拒绝（`SystemExit`），不会加载模型。冒烟、b2、专家基线都不受这道门影响。

### 4.12b 外部 Agent 门禁：逐样本覆盖、现场指纹与协议身份（2026-10-18 用户指定）

现有门禁 `assert_protocol_accepted()` 只看两件事：`g8/b2` 在 `FROZEN.json` 里，以及
台账决定数不少于记录数。这留下四个洞：

1. **按数量比对**：台账里其他样本的决定可以凑数；重复 `trajectory_id`、空批次、
   损坏记录都不会被明确拒绝。
2. **相信台账的 `stale=false`**：导入时标过一次就不再重算，内容后来变了也放行。
3. **把"批次冻结"当成"协议冻结"**：b2 冻结只说明那 32 条数据是历史；外部 Agent
   实际使用的主模型 revision、提示词、专家权重/预处理、证据包、预算与调用规则
   可能已经变了，却没有东西把它们和验收时绑定。
4. **产物的出现顺序**：检查若发生在目录创建/模型加载之后，失败会留下看起来像
   正常结果的批次目录。

**门禁设计（四条全部满足才放行）**：

1. **用户明确冻结**：`FROZEN.json` 必须可读、可解析、`frozen` 是列表，且含
   `(generation, batch)`。文件缺失/损坏 = 明确拒绝，不再当成"未冻结"。
2. **逐样本覆盖**（`utils/acceptance.py`）：以记录目录里的真实 `trajectory_id`
   为准，逐个与台账最新决定匹配。
   - 记录目录不存在、为空、文件无法解析、缺 `trajectory_id`、跨文件重复 ID → 拒绝
     并列出文件；
   - **期望样本集**由 b2 的变体清单（32 个 `variant_id`）+ 批次 metadata 的
     `policy` 还原为 `{policy}__{variant_id}`，与实际记录逐 ID 比对：记录被删掉
     一条不能变成"当前样本变少了"，多出一条同样拒绝；
   - 每条记录必须能读到 `trace_path`、trace 文件存在且可解析；否则拒绝并列出 ID；
   - 台账不存在、为空、某行无法解析、某行的 `generation/batch` 与当前不符 → 拒绝；
   - 当前样本缺审 → 列 ID；最新决定是 `revise` / `reject` → 分别列 ID；决定字段
     不合法（无审核人、无指纹、未知决定）→ 拒绝；
   - 台账里属于当前批次不存在的 ID **不计入覆盖**，单独列出但不单独构成拒绝
     （台账是追加式的，历史 ID 可能还在文件里）；当前每条样本仍必须有自己的有效
     通过决定。
3. **现场指纹**（复用工作台 `sample_fingerprint(record, trace)`）：对每条当前记录
   与 trace 重新计算指纹，与最新决定的指纹比较。不相等 → 拒绝并给出两个指纹。
   **不看台账的 `stale` 字段**：那是导入时的旧判断；当前指纹才是事实。不自动改
   决定、不自动改成通过、不重写台账。
4. **协议身份**（`utils/protocol_identity.py`，schema
   `acceptance_protocol_identity/1`）：
   - 内容：主模型（checkpoint、revision、dtype、inference_mode、解码参数）、
     系统提示词（digest + 实际 sha256）、专家集合（每个专家的 class、权重
     sha256/字节数、登记表预处理）、模型可见证据包（版本 = 对
     `EvidenceTokenizer.MODEL_VISIBLE_KEYS` 的哈希）、工具与预算（policy、
     tools_served、HALTING_POLICY、MAX_EXPERT_CALLS、MAX_MODEL_TURNS、
     evidence_injection）、协议文件内容哈希（controller / evidence_tokenizer /
     message_builder / qwen3_client / config / score_semantics / external_base +
     每个专家适配器）；
   - **登记**（`scripts/g8_accept_protocol.py`）：只在逐样本覆盖与指纹全部通过后
     运行；从 b2 自己的 `metadata.json` 取身份，并核对每个协议文件的当前字节与
     **b2 运行提交**中的字节一致——不一致就拒绝登记（b2 验收的不再是当前协议）。
     写 `sft_data/<gen>/review/<batch>/accepted_protocol.json`（最新）并追加
     `accepted_protocol_history.jsonl`（历史版本）；不改 `FROZEN.json`，冻结仍是
     用户的显式动作；
   - **运行前比对**：外部 Agent 构建完真实管线（`main.build_pipeline`）后，用
     **实际对象**生成身份（不读 CLI 声明、不读 b2 元数据），逐字段与验收身份
     比较；任何字段不一致 → 拒绝并指出字段的验收值/当前值。没有验收身份文件
     同样拒绝。
5. **顺序与产物**：第一阶段（冻结 + 逐样本 + 指纹 + 验收身份存在）在创建任何
   批次目录之前执行；第二阶段（实际协议身份比对）在 `main.build_pipeline` 之后、
   `os.makedirs(out_dir)` 之前执行。任一步失败 → 不创建记录/trace 目录、不写
   `metadata.json`，不会留下看似正常的批次产物。b2 本身、冒烟、独立专家基线不
   经过这道门。

**验收条件**：逐样本覆盖/重复/空批/坏台账/坏 trace/指纹不符各有反例测试；协议
身份在模型 revision、提示词、专家权重、证据包、预算、解码、协议文件哈希不一致
时都必须拒绝且指出字段；门禁失败后目标批次目录不存在；全部通过时 `run_batch`
才继续。

### 4.16 b2 人工审核问题确认（2026-10-18，只记录，不修复）

**输入**：`sft_data/g8/review/b2/review_g8_b2.json`（reviewer `hj`，exported_at
`2026-10-18T13:01:11`，32 条决定，27 revise / 5 pass）。32/32 条决定的内容指纹与当前
b2 记录 + trace **逐条一致**；该原始导出已作为只读证据**纳入 Git 跟踪**
（sha256 `0564b83b…`，说明见同目录 `REVIEW_EXPORT.md`），但**尚未导入台账**，
b2 仍未通过验收、未冻结。本节只确认问题，不改写 b2 记录、不自动标通过、不改审核决定。

**总体读法**：5 条 pass（#10/#11/#15/#19/#20 的顺序号见导出排序）说明"单专家、
未交叉验证"本身**不是**问题——这 5 条明确限定了证据范围、没有编造局部结果、结论
与当前证据一致。问题集中在：**没有依据的停止/可靠性声明、把全局测量改写成局部
结论、替未调用的专家断言、以及未经测量的机制推断**。

**A. 模型行为（27 条 revise 均至少命中一类；下述可重叠）**

| 子类 | 条数 | 会话（variant 简称） |
| --- | --- | --- |
| A1 单专家提前结案 / 以"无冲突、无其他专家"作为停止或可靠性依据 | 16 | BigGAN q70/png、Glide q70/q85/q95、Real_0bb q70、Real_532 q70/q85/png、Real_61a q70、Real_f4141 q70/q95/png、VQDM q70/q85、Wukong q85 |
| A2 全局测量被改写成局部结论（"未见任何区域异常/局部异常""未受局部区域影响"） | 11 | BigGAN q70、Glide q70/q95、Real_532 q70/q85/png、Real_61a q85、VQDM q70/png、Wukong q70/q85 |
| A2b 替未调用的专家断言"不存在可被专家检测的伪影" | 3 | Real_f4141 q70/q85/png |
| A3 未经测量的机制推断（PROBE 对低分辨率敏感/不受边缘影响、传感器、与训练图像高度匹配、误判来源猜测、从"可能"升级为"存在"） | 7 | BigGAN q85/q95、Glide q85、Glide png、Wukong q70/q85/q95 |
| A4 校准/概率语言混用与过强措辞（"高概率 AI 生成"与"未校准"并置；"决定性证据/结论可靠/高置信度"） | 5 | Glide png、Real_f4141 q70、VQDM q95/png、Wukong q70 |
| A5 视觉场景补写 | 1 | Real_0bb png（"天空晴朗"；原图上半部是蓝色远山/林坡与浅色斑块，未见天空——已放大核对） |
| A6 自我矛盾（"需进一步验证"后立即结案） | 3 | BigGAN png、VQDM q70/q85 |

**特别核实的两条**：

* **#26（VQDM q85）**：trace 的 `available_experts` 明确列出 `npr_expert`、
  `univfd_expert`，模型却写"无其他专家可提供交叉验证"后结案；这是**事实性错误**，
  不是措辞问题。
* **#32（Wukong png）**：b2 记录的 `evidence_check` 把"该专家的高分表明图像整体结构
  或语义存在AI生成特征"归因为 `jpeg_expert`（本会话未执行），属**控制器误报**。
  用当前代码重审同一 trace（纠正前后两轮）均为 **0 findings**——该误报在 b2 之后
  的代码里已修复，b2 记录按原样保留。模型在纠正后重复了同一段 reasoning（未改写），
  但最终 report 不含该句；纠正循环没有强制"改写到不再命中"。

**B. 证据包**

1. 字段本身没有发现引用错误：5 条 pass 与多数 revise 的分数、方向、阈值引用正确；
   失败包/阈值/方向/`is_calibrated_probability` 语义没有暴露新的字段级缺陷。
2. **`scope` 与"locates nothing"已在包内**（每条 probe 投递包都有），模型仍在
   11+3 条里改写为局部/替专家断言——这不是"缺一句话"，而是**包内长文本约束没有被
   结构化执行**。下一步需要的是结案时的 scope 声明/校验，而不是再加一段说明。
3. `reading` 中的 "Strongest available evidence" 可能被模型读成"决定性/最强证据"
   （#29/#32 的措辞与之呼应）；这是**证据包措辞**问题，列入下一轮修订候选。
4. 另一条包内语义（"one measurement is not a cross-expert comparison"）没有被
   遵守：模型把"未调用"写成"无冲突/无其他专家"。这属于模型行为，但提示词/包的
   位置与强度需要一起评估。

**C. 控制器**

1. **C1 证据账本误报（#32）**：已修复（当前代码 0 findings），但 b2 记录保留旧的
   `failed`；工作台仍展示旧结果（见 D2）。
2. **C2 纠正循环**：模型在收到纠正后重复同一 reasoning，控制器记录
   `after_correction` 仍命中并结束会话；没有"纠正后必须变化/否则升级"的机制。
3. **C3 可用性一致性**：状态提示列出"尚可调用：npr_expert, univfd_expert"，模型
   仍可写"无其他专家"；控制器没有检查"结论声称无专家 vs 可用专家非空"。
4. 预算/停止策略（v3：模型主导、最多 5 次调用/6 轮）允许 2 轮 1 次调用后结案；
   这不是实现 bug，而是**策略选择**。27 条 revise 中 16 条指向该策略的后果，
   下一轮协议修订需要重新定义"何时必须继续取证"。

**D. 工作台 / 自动审计**

1. **D1 自动协议审计覆盖不足**：`g8_protocol_audit.py` 只把部分"无交叉验证"句
   标为 scope 候选；A2（全局→局部）与 A2b（替专家断言）基本不命中，主要靠人工
   发现。需要新增两类检测（本阶段不做）。
2. **D2 页面展示的是记录里的旧 `evidence_check`**：b2 #32 的控制器误报会原样显示，
   页面没有"当前检查器重算结果不同"的标注。重建页面只重算指纹，不重算检查。
3. **D3 分类字段为空**：27 条 revise 的 `category` 全为 `null`；导入/校验允许
   分类为空，导致无法按类别自动汇总。是否强制 revise/reject 必须分类，待用户决定。

**本阶段不做**：不改 b2 记录/trace/审核 JSON/台账；不自动改判；不冻结 b2；不修改
提示词、停止逻辑、证据解释规则；不启动外部 Agent 200 会话或 SFT。

### 4.17 专家组重选：候选核实与评测计划（2026-10-18 用户定稿）

**目标**：保留 PROBE 作为基线，优先核实并独立评测 SPAI、AIDE、DRCT；SSP 第二梯队，
DIRE 作为较高成本的研究对照。最终只保留 **2–3 个可靠且互补**的专家；找不到合格的
第二专家就如实说明，不为凑数保留无效专家。

**硬约束**：

* 先独立评测，不接入 Agent；可增加离线适配器与评测入口，但**不修改**现有 Agent
  提示词、停止逻辑或证据解释规则。
* 与 PROBE 使用**同一批输入**；按生成器、格式/处理条件分别报告。
* 报告 AUROC、官方阈值下真假两类表现、失败数、耗时、显存；不平均原始分数、不把
  分数解释成校准概率；**不根据结果翻转方向或调阈值**。
* MNW + DIV2K 已用于分析；若继续用于选专家，明确记为**开发参考集**；另留未参与
  选择的最终评测源，同源变体不跨分区。

#### 4.17a 候选核实表（版本、权重、许可、数据、预处理、输出、成本）

| 候选 | 版本（代码/论文） | 权重来源与身份 | 许可 | 训练数据 | 输入/测量范围 | 输出/默认阈值 | 成本（估计） | 关键限制 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **PROBE**（基线） | 已在本机；权重 sha256 `c8caa9ba…a450156` | ModelScope `shuinishaojiu/PROBE-AIGI-Detection`，`DINOv2_best_model_step_34999.pth` 1.22 GB | 上游未声明（不再分发） | 上游未声明 | pad→336，非重叠滑窗均值，**global** | sigmoid，高=假，阈值 0.5 | 中位 210 ms/图；外部集 AUROC 0.99–1.0 | 上游语料未知；外部错误仅 13/200 |
| **SPAI** | repo `8ff7b3b6`（2025-08-01），CVPR 2025；代码已固定到 `third_party/spai/repo` | **已上传**：`third_party/spai/weights/spai.pth`，**934,865,338 B，sha256 `24159f27…9648a55`**（云侧计算；官方无公开哈希可比） | Apache-2.0（代码与权重） | 实图自监督：latent-diffusion 训练集、COCO、LSUN（MFM ViT-B/16 预训练；仅训练需要） | 原分辨率，pad 到 ≥224，不缩放/不裁剪；归一化 [0,1] | sigmoid，高=假，阈值 0.5 | 实测 reserved **8.303 GB**、alloc 6.6 GB；稳定 **0.423 s/图**、首次 0.763 s、加载 2.835 s；139.9M 参数 | 适配器已实现；CPU 覆盖 324/324；官方 yaml 与 list 前向路径已核验；加载需 config 补默认项 + `weights_only=False`（yacs CfgNode） |
| **AIDE** | repo `6725b710`（2025-06-04），ICLR 2025；代码已固定到 `third_party/aide/repo` | **三份已上传**：`progan_train`（主）**3,592,077,976 B，sha256 `ce3a9d66…a4a756e`**；`sd14_train` **3,592,077,976 B，sha256 `382a50d1…2f91989`**；`GenImage_train` **3,592,100,460 B，sha256 `f084346d…9a9ff16`**；**主干已含在 checkpoint**（`openclip_convnext_xxl.*` 378 个张量，897.9M 参数），无需另下 ConvNeXt | 代码 MIT；Chameleon 数据集仅学术；checkpoint 许可未单独声明 | CNNSpot（ProGAN）+ GenImage | 4 个 DCT 重建变体 + 原图，Resize 256×256，ImageNet 归一化 | 2 类 softmax，`[:,1]`=假，阈值 0.5 | 897.9M 参数；reserved **3.709 GB**、alloc 3.545 GB；稳定中位：progan **1.256 s/图**、sd14 **0.549 s/图**、GenImage **0.579 s/图** | **内部分支算一个专家**；三份均已完成 GPU 官方对照与 200 输入评测：`progan_train`/`sd14_train`/`GenImage_train` 阈值错误 161/158/135，净纠正 −148/−145/−122；三份不混用；`GenImage_train` 训练组成未确认；**均未接入** |
| **DRCT** | repo `01aa7d0b`（2025-04-05），ICML 2024 | **压缩包已到位**：`third_party/drct/weights/pretrained.zip`，**4,178,790,241 B，sha256 `235c006947cb87a44425afc1480f74f0a25713095686a6d0c10d3495c08dd046`**（2026-10-26 现场复算一致）；含 DRCT-2M/GenImage 的 ConvB 与 CLIP 共 6 个 `.pth` | 仓库**无 LICENSE**；权重许可未声明 | DRCT-2M（MSCOCO 实图 + SD inpainting/v1-4 重建）/ GenImage | 测试 pad + **CenterCrop 224**（`--is_crop`），ImageNet 归一化；**center crop** | 2 类 softmax，`[:,1]`=假，阈值 0.5 | GPU 实测：加载 3.585 s、首次 0.679 s、稳定 **0.026 s/图**、0.357/0.381 GB；阈值错误 90/200 | **必须区分主干/训练集/DR 版本**；README 更正 ConvB 在 BigGAN 仅 59.81%；推理**不需要**重建（脚本不传 `--is_dire`）；**已评测（§4.17h），未接入** |
| **SSP**（第二梯队） | repo `38e9ab30`（2026-03-03），arXiv 2402.01123 | **压缩包已到位**：`third_party/ssp.zip`，**754,886,830 B，sha256 `71d280a8d0bb3db78d584745d01816a154643fe337be7632d1a6b1a3871a7ca2`**（云侧/现场；无公开官方哈希）；8 个按生成器训练的 checkpoint，每个 94,360,575 B；`unzip -t` 通过 | MIT（代码） | GenImage 8 个生成器（每数据集一个 checkpoint） | 单 patch（`patch_size=32`）→ Resize 256，SRM + ResNet50 | sigmoid，高=假，阈值 0.5 | ~0.05 s/图，显存 ~3 GB | **SSP ≠ ESSP**（ESSP 未发布，不能套用抗压缩结果）；无统一 checkpoint，选权重会与评测生成器重叠；`test.sh` 的 `--patchsize` 是笔误；**尚未解压/适配/评测** |
| **DIRE**（研究对照） | repo `1f89fff1`（2024-09-26），ICCV 2023 | 分类器 checkpoint 在 RecDrive/Baidu/OneDrive（RecDrive 可达但需密码/API；sha256 待下载）；扩散模型 `256x256_diffusion_uncond.pt` **2,211,383,297 B**（OpenAI Azure，可及） | 仓库根无 LICENSE；guided-diffusion 为 MIT；权重许可未声明 | DiffusionForensics（LSUN/ImageNet/CelebA-HQ，ADM） | DDIM 反演+重建（20 步，256），`abs(img-recon)` → Resize 256/CenterCrop 224/ImageNet | sigmoid，高=假，阈值 0.5 | 每图数秒（重建）+ 分类器；显存 8–12 GB | **重建误差图 ≠ 篡改定位图**；`demo.py` 直接喂原图，与论文/`compute_dire.py` 路径不一致；扩散专用，对 GAN 假图可能弱 |

**权重与代码状态（2026-10-26 现场复核）**：`/root/autodl-tmp` 余 **11 GB**，overlay
余 1.5 GB。SPAI/AIDE 四份权重已由用户上传并完成**云侧 sha256**：
`experts/candidate_weights.json`（注意：官方只提供 Google Drive，无公开哈希，
不能写成"官方哈希已验证"）。代码已按 commit 固定：SPAI `8ff7b3b6`（70 个源文件）、
AIDE `6725b710`（19 个源文件），每文件哈希在各自 `SOURCE.json`；项目内
`experts/candidate_code.json` 记录 commit 与清单哈希。**DRCT 已解压选中 checkpoint、
按 commit 固定代码并接上离线适配器（CPU 覆盖 346/346）；SSP 压缩包已到位但未解压；
DRCT/SSP/AIDE 新变体均未评测。**

| 对象 | 链接 | 放置位置 | 现场状态（2026-10-26） |
| --- | --- | --- | --- |
| DRCT `pretrained.zip` | [ModelScope `BokingChen/DRCT-2M`](https://modelscope.cn/datasets/BokingChen/DRCT-2M) | `/root/autodl-tmp/third_party/drct/weights/pretrained.zip` | **已到位并解压选中 checkpoint**：archive 4,178,790,241 B / sha256 `235c0069…08dd046`；`DRCT-2M/sdv14/convnext_base_in22k_224_drct_amp_crop/14_acc0.9996.pth` 354,605,453 B / sha256 `d3de0fe4…d13861`；代码 pin、适配器已实现、CPU 覆盖 346/346；**未评测** |
| SSP 8 个 checkpoint | [Baidu（密码 bcmi）](https://pan.baidu.com/s/1BTkl1gc7gHq4Ev457G__QQ?pwd=bcmi) / [Dropbox](https://www.dropbox.com/scl/fo/2xdvtew4rjrrsl6cseq30/AElVHGO84W1DSmlImMg1ruM?rlkey=e1a2hnzh62wuuxrnbkfv6f90v&st=getws7lp&dl=0) | `/root/autodl-tmp/third_party/ssp.zip` | **已到位**：754,886,830 B，sha256 `71d280a8…7ca2`（无公开官方哈希）；8 个 checkpoint 各 94,360,575 B；`unzip -t` 通过；**未解压/未评测** |
| DIRE 分类器 checkpoint | [RecDrive（密码 dire）](https://rec.ustc.edu.cn/share/ec980150-4615-11ee-be0a-eb822f25e070) / [Baidu（密码 dire）](https://pan.baidu.com/s/1Rdzc7l8P0RrJft0cW0a4Gg) | `/root/autodl-tmp/third_party/dire/weights/` | **未下载**；研究对照；扩散权重 `256x256_diffusion_uncond.pt`（2,211,383,297 B）可从 OpenAI Azure 下载，无需你上传 |
| （不需要）AIDE ConvNeXt 主干 | — | — | checkpoint 已含 378 个主干张量 |
| （不需要）SPAI MFM ViT-B/16 预训练 | — | — | 仅训练需要；推理 checkpoint 已含训练后权重 |

下载/上传后先核对大小与 sha256，再进正式评测；未核对的权重不进入报告。DRCT 已
解压并完成 CPU 检查但**尚未 GPU 评测**；SSP 尚未解压；不能把“有压缩包/有适配器”
写成“已评测”。

#### 4.17b 开发评测集（首轮 200 输入；最终留出封存）

* **预注册分区（先于任何候选评测，已落盘）**：MNW 清单每组有 250 张源图，当前只用
  了 20 张。已按源 sha256 + 固定 seed 写入 `dataset/mnw_div2k/dev_final_split.json`：
  每组 **当前开发 20 / 扩展开发 20 / 最终留出 20**（5 组共 300 源；任一分区之间
  **没有共享 sha256**，同一源的所有格式变体只能落在同一分区）。最终留出从**未参与
  开发**的源中抽取；这是"同生成器、不同源图"的留出，**不是**未见生成器；若需要
  未见生成器，另找数据集并单列。
* **D1a（首轮开发集，唯一评测口径）**：现有 **100 源 × 2 个条件**（original、
  jpeg_q95）= **200 个输入/专家**，直接使用现有
  `dataset/mnw_div2k/inputs_manifest.json`（清单本身即 200 条、100 源）。q95 与现有
  清单使用**同一编码器/参数**，原图不动、不缩放。同一源的 2 个变体全部留在开发集。
* **q85/q70 暂缓**：现有清单未生成 q85/q70；首轮**不新增、不补跑**，不参与选专家。
  等首轮独立检测与描述性错误重合复核后，再单独决定是否补做；届时应先写清输入数、
  目的和预算，**不把首轮隐式扩成 400 输入**。
* **不再设自动 D1b 扩样**：首轮若 PROBE 错误数不足或某些组 CI 过宽，记录为
  "证据不足/不可判定"，不自动追加开发源；任何扩样都要另立步骤并重新授权。
* **最终留出集（封存）**：从最终分区取 **每组 20 源 ×2 条件**（original +
  jpeg_q95）；4 个生成器组 + DIV2K 共 100 源 → **200 输入**。所有变体留在最终分区。
  最终集**只在候选短名单确定后跑一次**，不参与选专家；若最终分区不够或需要未见
  生成器，最终评测推迟，不用开发集冒充。
* **独立单位**：首轮是 **100 个独立源**（80 Fake + 20 Real）、**200 个源×条件单元**；
  20 张 DIV2K Real 在四个生成器组间复用，四组不独立。**不能把 200 当 200 个独立源，
  也不能跨组池化 CI。**
* **理由**：首轮目标是把独立检测与同源重复测量算清楚，而不是追求错误样本量。
  PROBE 在现有 200 输入上错误仅 **13/200**（8/100 源至少错一次）；首轮因此不设
  "最少纠正数"门槛，q85/q70 留到有明确需要时再评估。

#### 4.17c 指标与互补性分析（预注册）

1. **独立检测（每专家、每组 × 条件）**：
   * 组内配对 **20 Fake + 20 Real**（DIV2K）；AUROC + 95% bootstrap CI（重采样源）；
   * 官方默认阈值（0.5）下 Fake 召回、Real 召回（TNR）、balanced accuracy；
   * **失败数单列**；耗时分开记录**模型加载 / 首次推理 / 稳定推理**（注明是否含
     预处理、数据传输、CUDA 同步）；host 峰值 RSS、cgroup current、GPU
     allocated/reserved 峰值；
   * 保留**每图** raw score、predicted label、true label，以及模型身份（权重
     sha256、代码 commit、预处理、输出语义）。
   * **独立源计数**：首轮 = **100 个独立源**（80 Fake + 20 Real）、**200 个
     源×条件单元**；独立单位仍是 **100 个源**。组内配对 n=40 源；20 张 DIV2K Real
     在四个生成器组间复用，**四组不独立**；不把 200 当独立样本，不跨组池化 CI。
2. **互补性（描述性 2×2；不是准入）**：`PROBE 错 & 候选对`（纠正）、
   `PROBE 对 & 候选错`（损害）、`都对`、`都错`。
   * 按组、按条件分别报告四格计数、**sample ID** 与**每格不同源数**；同一源的
     original/q95 是**重复测量**，不能当 2 个独立事件。
   * **净纠正 = 纠正 − 损害**只作描述；CI 用**按源聚类 bootstrap**（1000 次，
     固定 seed 20261026；重采样源并携带其全部条件）。DIV2K 的 20 张 Real 在四组
     复用，组间不独立；只做组内解释，不把四组汇总成单一数字。
   * **取消硬门槛**：不设“净纠正 > 0”“至少 8 个纠正单元”“AUROC ≥0.70”
     “整体必须胜过 PROBE”或任何自动准入规则。候选纠正部分 PROBE 错误只说明
     **互补潜力**，不据此声称 Agent 级提升；候选总体弱于 PROBE 也不直接淘汰。
   * **不平均原始分数、不做晚期融合、不把候选分数当校准概率、不翻转方向、
     不调阈值**。
3. **专家组决定（人工、事后）**：首轮结束后，根据独立检测表现、失败率、成本与
   描述性互补潜力综合选择 **2–3 个专家**（或只保留 PROBE）；理由、反例和证据不足
   之处写清楚，不做自动阈值判定，不为凑数保留无效专家。
4. **方向/阈值**：全部使用各官方仓库的默认方向与阈值（当前均为高=假、0.5）；
   **不因外部结果翻转方向、不调阈值**。
5. **失败处理**：权重不可用/依赖缺失/加载失败/显存不足记为
   `not_evaluated(reason)`；单图异常或输出非有限记 `failed`，**不当 0/中性分、
   不当错误预测、不插补**；失败过多的专家在结论中单列。

#### 4.17d 执行顺序与资源预算

| 步骤 | 内容 | 产物/门槛 | 资源 |
| --- | --- | --- | --- |
| 0 | 权重/代码/参数覆盖与官方预处理核对 | **已完成 SPAI/AIDE**；**DRCT 已解压选中 checkpoint、代码 pin、CPU 覆盖 346/346**；SSP 压缩包已到位未解压；DIRE 未下载；详见 §4.17g | 无 GPU |
| 1 | 离线适配器 + CPU 测试，不改 Agent | **已实现** `experts/spai.py` / `experts/aide.py`；`core` 721 通过 | CPU |
| 2 | **官方路径对照**：SPAI 官方 CLI / AIDE 官方 `TestDataset`，同图张量、logit、分数、重复调用 | **已完成，均 `ok=true`**（见 §4.17e） | 已用 GPU（核验） |
| 3 | **首轮开发集 D1a：每专家 200 输入**（100 源 × original/q95）；PROBE、SPAI、AIDE **各自独立进程、顺序执行** | **已完成（2026-10-26）**；逐图分数 + 分组报告 + 失败/耗时/内存，见 §4.17f | 已用 GPU；三进程合计 330.2 s |
| 4 | 描述性 2×2 错误重合（按源聚类）；**不设合格线**；人工确定 2–3 个专家 | **描述性结果已出**（§4.17f）；未设合格线/未接入 Agent；人工决定待后续 | CPU/分析 |
| 5 | 最终留出集（封存 100 源 ×2 条件）复评入选专家 | 最终报告；只跑一次 | 待短名单；估计 <20 min |
| 6 | 之后才结合 §4.16 做协议/证据包/管线修订与新小批验收 | 新小批 + 人工验收 | 另计 |

**实际命令（每专家一个进程，统一使用 `dataset/mnw_div2k/inputs_manifest.json`）：**

```bash
# PROBE（主环境；GPU 需授权）
FORENSIC_ALLOW_GPU=1 python scripts/g8_external_eval.py \
    --inputs dataset/mnw_div2k/inputs_manifest.json --experts probe

# SPAI（候选 venv；独立进程）
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/g8_external_eval.py \
    --inputs dataset/mnw_div2k/inputs_manifest.json --experts spai

# AIDE progan_train（候选 venv；独立进程；不与 SPAI 同进程）
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/g8_external_eval.py \
    --inputs dataset/mnw_div2k/inputs_manifest.json --experts aide

# 描述性错误重合（CPU；每个候选单独生成）
python scripts/g8_candidate_compare.py \
    --probe sft_data/g8_external_eval/<probe_run>/scores.jsonl \
    --candidate sft_data/g8_external_eval/<spai_or_aide_run>/scores.jsonl \
    --out sft_data/g8_external_eval/compare_<candidate>.json
```

**赛前预算（冒烟实测；首轮实际见 §4.17f）**：

| 专家 | 加载 | 首次 | 稳定中位 | 200 输入估算 | GPU 峰值 alloc/reserved | host maxRSS | cgroup current（核验时） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PROBE | 待本轮记录 | 待本轮记录 | 历史中位 **0.210 s** | **~0.7–1.4 min** | 待本轮记录 | 待本轮记录 | 待本轮记录 |
| SPAI（官方 list 路径） | **2.835 s** | **0.763 s** | **0.423 s** | **~1.4–2.8 min** | **6.600 / 8.303 GB** | **1.489 GB** | **2.744 GB** |
| AIDE（progan_train） | **4.730 s** | **1.596 s** | **1.256 s** | **~4.2–8.4 min** | **3.545 / 3.709 GB** | **4.407 GB**（含 mmap） | **2.848 GB** |

* 200 输入 × 稳定中位是下限；真实数据分辨率不一，按 1.5–2× 余量估。三专家合计
  **<20 min**（不含排错/重跑）；DRCT 已解压并适配、SSP 压缩包已到位未解压，DIRE
  未下载，均不在首轮预算内。
* 测量边界：稳定耗时含该专家 `score()` 的预处理与同步；首次含 CUDA 初始化/首次
  kernel；加载单独计时。host maxRSS 是进程峰值（mmap 页计入），cgroup current 是
  进程结束前后读数，`memory.peak` 未暴露。
* **本阶段不启动外部 Agent 200 会话，不生成 SFT 数据，不修改 Agent 提示词/停止
  策略/证据解释规则，不改 b2 原始记录。**

#### 4.17e 官方路径核验、内存实测与准备状态（2026-10-26）

**CPU 检查（无 GPU、无前向）：**

| 项目 | 结果 |
| --- | --- |
| 权重文件 | SPAI `934,865,338 B` / `24159f27…`；AIDE `progan_train` `3,592,077,976 B` / `ce3a9d66…`；`sd14_train` 同大小 / `382a50d1…`；`GenImage_train` `3,592,100,460 B` / `f084346d…`。**大小与 SHA256 均与 `experts/candidate_weights.json` 一致**（云侧计算；官方无公开哈希，不能写成“官方哈希已验证”） |
| 代码版本 | SPAI `8ff7b3b6`（70 个源文件）、AIDE `6725b710`（19 个源文件）；每文件哈希在 `third_party/*/repo/SOURCE.json`，汇总在 `experts/candidate_code.json` |
| SPAI 参数覆盖 | 模型 324 键 / checkpoint 324 键，**missing 0 / unexpected 0 / shape mismatch 0**；`check_state_dict` 对缺失/多余/形状不符**直接抛错**，没有用 `strict=False` 掩盖 |
| AIDE 参数覆盖 | 模型 1025 键 / checkpoint 1025 键，**missing 0 / unexpected 0 / shape mismatch 0**；`openclip_convnext_xxl.*` **378 个张量**，总 **897.9M** 参数（主干已含，无需另下） |
| SPAI 官方预处理 | 332×500 合成图 → `[3,332,500]`、float32、范围 `[0,1]`；官方 `configs/spai.yaml`，`ORIGINAL_RESOLUTION=True`，不缩放/不裁剪；`MINIMUM_PATCHES=4`（checkpoint 内是 1，**以官方 yaml 为准**） |
| AIDE 官方预处理 | 332×500 合成图 → `[5,3,256,256]`、float32、ImageNet 归一化；顺序为 4 个 DCT patch `[3,32,32]` + 原图；官方 `TestDataset` |
| 适配器 | `experts/candidate_common.py`（meta 构建 / 流式加载 / 覆盖检查）、`experts/spai.py`、`experts/aide.py`；`scripts/g8_external_eval.py` 支持 `--experts spai,aide`；**不注册进 Agent 工具箱** |
| 环境 | 独立 venv `/root/autodl-tmp/venvs/candidates`（einops 0.8.0、open-clip-torch 2.24.0、albumentations 1.4.14、albucore 0.0.16、filetype、lmdb；复用系统 torch 2.5.1 / timm 1.0.30）。**主环境未被修改** |

**stub 修复与同进程连续调用**：SPAI 的 seaborn/pandas stub 现在带
`importlib.machinery.ModuleSpec`（loader=None）；`has_module()` 对无 spec 的
`sys.modules` 条目也有回退。主环境连续 3 次 `unavailable_reason()` 稳定报告缺少
`einops/albumentations/filetype/lmdb`；venv 连续 3 次稳定报告可用，**没有再次出现
`find_spec()` 异常**。连续调用验证的是**真实专家接口**（`SPAIExpert.analyze` /
`AIDEExpert.analyze`），不是只调 `unavailable_reason()`。

**官方实现 vs 适配器（同图逐项，`scripts/verify_candidate_official.py`）：**

| 检查项 | SPAI | AIDE（progan_train） |
| --- | --- | --- |
| 官方入口 | `python -m spai infer`（独立进程，官方 CLI + 官方 config + 官方 checkpoint） | 官方 `data.datasets.TestDataset` |
| 预处理张量 | 2/2 图 `torch.equal=True`，max abs diff **0** | 2/2 图 `torch.equal=True`，max abs diff **0** |
| 模型 logits | 适配器 vs 官方 tensor 前向：diff **0**（Fake `0.16683943569660187`；Real `-23.47699546813965`） | 2 类 logits 全等：Fake `[1.4218192100524902, -1.4248559474945068]`；Real `[-0.5993655920028687, 0.5093327760696411]` |
| 最终分数 | 适配器 = 官方 CLI = 重复 analyze：Fake **0.5416133999824524**；Real **6.368987282012739e-11** | softmax[:,1] 适配器 = 官方 = 重复 analyze：Fake **0.05485343933105469**；Real **0.7518863677978516** |
| 输出索引/方向 | sigmoid 标量；高=假；阈值 0.5 | `softmax(logits, dim=1)[:,1]`；类 1=假；阈值 0.5 |
| 覆盖 | 324/324 | 1025/1025（含主干 378） |
| 重复调用 | 同进程两次 `analyze` 全等、有限 | 同进程两次 `analyze` 全等、有限 |
| 官方 CLI 端到端 | 两张图 CSV 分数与适配器**逐位相同**；进程总耗时 15.246 s（含启动/加载） | —（官方 `engine_finetune.evaluate` 的分布式 `all_gather` 循环未调用，见下） |
| GPU 峰值 alloc/reserved | **6.600 / 8.303 GB** | **3.545 / 3.709 GB** |
| host maxRSS / cgroup current | **1.489 GB / 2.744 GB** | **4.407 GB（含 mmap） / 2.848 GB** |

* **SPAI 的关键接线修正**：官方 `validate` 把**每张图一个 `1×3×H×W` 张量的 list** 传给
  `forward_arbitrary_resolution_batch`；适配器早期传堆叠张量会走 `forward_batch`，同一图
  分数不同（`0.559819` vs 官方 `0.541613`）。现在 `raw_logits` 固定传 list +
  `FEATURE_EXTRACTION_BATCH`，并按官方 `configs/spai.yaml` 构建。**堆叠张量路径已废弃。**
* **AIDE 的核验边界**：模型构建与 mmap 流式加载复用适配器（checkpoint 已含 ConvNeXt
  主干），官方 `engine_finetune.evaluate` 的分布式循环未调用；但**官方 `TestDataset`
  预处理与官方输出公式是独立调用的**，同图张量/logit/分数全等。结论只覆盖“预处理 +
  前向 + 输出索引”，不覆盖官方分布式评测封装。
* RGB/BGR：官方数据集读取均为 PIL RGB；`Expert.analyze` 接收 BGR 后转换，重复调用与
  官方分数一致，说明入口转换未改变数值。resize/crop/pad、归一化、patch 选择与顺序、
  模型 config、输出索引均由上述张量全等/分数全等逐项覆盖；**没有用“假图分数应高于
  真图”判断接线**。上表两张图的分数只作逐位对照记录，不构成性能结论——AIDE 的示例
  Fake 分数低于 Real 恰好说明不能用两张图判方向，方向由官方类定义与 `[:,1]` 决定。
* 身份绑定：报告写入权重 sha256、代码 repo/commit、预处理、输出语义与阈值
  （`_expert_identity`）；权重路径与哈希在 `experts/candidate_weights.json`，代码 pin 在
  `experts/candidate_code.json`；全部输出做有限性检查，加载失败/依赖缺失/异常输出/OOM
  记为失败，不写 0/中性分。
* **计时口径差异**：官方核验 JSON 里 SPAI 的 `first_analyze_s=3.036 s` 是该进程在官方
  CLI 之后另起 CUDA 上下文/模型 warmup 的首次调用；用于预算的是同一官方路径 smoke 的
  加载 2.835 s、首次 0.763 s、稳定中位 0.423 s。两者不矛盾，但**不能混用**。

**内存与 cgroup 实测（2026-10-26）**：

| 项目 | 实测值 | 说明 |
| --- | --- | --- |
| cgroup 路径 | `/proc/self/cgroup` → `0::/`；文件在 `/sys/fs/cgroup/memory.*` | 当前可直接读取 |
| `memory.max` | **128,849,018,880 B = 120 GiB** | 不是 2 GB |
| `memory.high` | **126,701,535,232 B ≈ 118 GiB** | 软限制 |
| `memory.current` | 空闲 **1,794,301,952 B ≈ 1.67 GiB** | 核验时 SPAI 2.744 GB / AIDE 2.848 GB |
| `memory.peak` | **不存在**（读取 ENOENT） | 不能用它取历史峰值 |
| `memory.events` | low/high/max/oom/oom_kill **全 0** | 两次核验无 OOM |
| `memory.stat` | anon ≈ 1.00 GB、file ≈ 0.69 GB、slab ≈ 0.075 GB（空闲态） | `file` 含页缓存，不能当进程匿名内存 |
| host | 总内存 ≈ **1.0 TiB**，available ≈ **940 GiB**；ulimit memory/virtual 均 unlimited | 主机层面充裕 |
| 进程 RSS | SPAI **1.489 GB**；AIDE **4.407 GB** | `ru_maxrss` 含 mmap 的 checkpoint 页（file-backed），不等于匿名内存 |

* **与早先“2 GB”读数的关系**：2026-10-26 早些时候 CPU 检查读到
  `memory.max=2,147,483,648`（2 GiB），合并两项覆盖检查曾以 **exit 137** 结束；当前同一
  路径已读到 120 GiB，`memory.events` 无 OOM 记录。**无法从现有记录判断当时是临时限制、
  另一个 cgroup 还是读数时机差异**，因此只把 2 GB 记为“当时观测”，不再作为当前预算；
  也不把 exit 137 追认为代码缺陷。后续仍**一次只跑一个候选进程**，便于峰值归因和释放。
* **测量口径**：`score()` 包含预处理、H2D 传输、前向与 `.item()` 同步；加载单独计时；
  首次包含 CUDA 初始化/首次 kernel。GPU 峰值取 `max_memory_allocated/reserved`；host
  峰值取 `ru_maxrss`；cgroup 取进程前后 `memory.current`，不声称是峰值。
* **预算更新**：SPAI 稳定 0.423 s/图、AIDE 1.256 s/图；200 输入首轮 SPAI ~1.5–2.5 min、
  AIDE ~4.2–5 min，PROBE 历史中位 0.210 s/图 → ~0.7 min，加加载/重试 **<20 min**。
  显存 SPAI reserved 8.303 GB、AIDE 3.709 GB，均远低于 24 GB 卡；两进程结束后
  `nvidia-smi` 回到 1 MiB，无残留进程。

**准备状态**：`core` 全绿 **721 passed**（含 `test_candidate_adapters.py`、扩展后的
`test_external_eval.py`、`test_candidate_compare.py`）；权重/代码/覆盖/官方路径/重复调用/
内存均已核实。**未运行开发集，未启动外部 Agent，未生成 SFT 数据；未改 Agent 提示词、
停止策略、证据解释规则或 b2 原始记录。** 等用户明确授权后，按 §4.17d 的命令顺序执行
首轮开发集。

#### 4.17f 首轮开发集结果（2026-10-26，已授权执行）

**输入与进程**：`dataset/mnw_div2k/inputs_manifest.json`，100 源 × (original +
jpeg_q95) = 200 输入/专家；PROBE、SPAI、AIDE 三个独立进程顺序执行，均
`rows_measured=200`、`rows_failed=0`。模型加载由 `preload()` 单独计时，首次/稳定
推理分开；未并发 Qwen。

| 专家 | 加载 s | 首次 s | 稳定中位 s | 总耗时 s | GPU alloc/reserved GB | host maxRSS GB | cgroup current 前→后 GB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PROBE | 27.172 | 0.774 | 0.215 | 103.4 | 2.724 / 3.830 | 3.127 | 2.107 → 3.542 |
| SPAI | 2.881 | 0.783 | 0.162 | 59.2 | 6.667 / 12.676 | 1.298 | 2.100 → 2.653 |
| AIDE `progan_train` | 4.548 | 1.548 | 0.552 | 167.6 | 3.545 / 3.709 | 4.318（含 mmap） | 2.084 → 2.751 |

**独立检测（每组 20 Fake + 20 DIV2K Real；AUROC [95% CI]）**

| 生成器 / 条件 | PROBE | SPAI | AIDE |
| --- | --- | --- | --- |
| Adobe Firefly / original | **1.000** [1.0, 1.0] | 0.9375 [0.854, 0.992] | 0.2900 [0.128, 0.473] |
| Adobe Firefly / q95 | **0.995** [0.977, 1.0] | 0.8450 [0.720, 0.947] | 0.6375 [0.440, 0.808] |
| ByteDance Seedream / original | **1.000** [1.0, 1.0] | **1.000** [1.0, 1.0] | 0.4100 [0.237, 0.601] |
| ByteDance Seedream / q95 | **1.000** [1.0, 1.0] | 0.9900 [0.960, 1.0] | 0.7975 [0.643, 0.941] |
| Google Imagen4 / original | **0.995** [0.975, 1.0] | 0.8400 [0.702, 0.950] | 0.1575 [0.045, 0.303] |
| Google Imagen4 / q95 | **0.990** [0.960, 1.0] | 0.7350 [0.558, 0.877] | 0.4075 [0.222, 0.586] |
| Midjourney v7 / original | **0.995** [0.973, 1.0] | 0.8875 [0.772, 0.969] | 0.6500 [0.459, 0.832] |
| Midjourney v7 / q95 | **0.990** [0.960, 1.0] | 0.8800 [0.763, 0.965] | 0.7350 [0.560, 0.895] |

**官方阈值 0.5 下（Fake 召回 / Real 召回 / balanced accuracy）**

| 生成器 / 条件 | PROBE | SPAI | AIDE |
| --- | --- | --- | --- |
| Adobe Firefly / original | 0.95 / 1.00 / 0.975 | 0.90 / 0.80 / 0.850 | 0.00 / 0.75 / 0.375 |
| Adobe Firefly / q95 | 0.95 / 0.95 / 0.950 | 0.85 / 0.60 / 0.725 | 0.00 / 1.00 / 0.500 |
| ByteDance Seedream / original | 1.00 / 1.00 / 1.000 | 1.00 / 0.80 / 0.900 | 0.00 / 0.75 / 0.375 |
| ByteDance Seedream / q95 | 1.00 / 0.95 / 0.975 | 1.00 / 0.60 / 0.800 | 0.00 / 1.00 / 0.500 |
| Google Imagen4 / original | 0.90 / 1.00 / 0.950 | 0.70 / 0.80 / 0.750 | 0.00 / 0.75 / 0.375 |
| Google Imagen4 / q95 | 0.90 / 0.95 / 0.925 | 0.65 / 0.60 / 0.625 | 0.00 / 1.00 / 0.500 |
| Midjourney v7 / original | 0.85 / 1.00 / 0.925 | 0.75 / 0.80 / 0.775 | 0.20 / 0.75 / 0.475 |
| Midjourney v7 / q95 | 0.85 / 0.95 / 0.900 | 0.90 / 0.60 / 0.750 | 0.00 / 1.00 / 0.500 |

**描述性 2×2（PROBE 对/错 × 候选对/错；单元数 / 不同源数）**

| 范围 | 候选 | 纠正 | 损害 | 都对 | 都错 | 净纠正 [按源聚类 95% CI] |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 全部 200 单元 | SPAI | 10 / 6 | 34 / 22 | 153 / 82 | 3 / 2 | **−24** [−41, −8] |
| 全部 200 单元 | AIDE | 2 / 2 | 150 / 80 | 37 / 22 | 11 / 7 | **−148** [−165, −130] |
| Adobe Firefly | SPAI | 2 / 1 | 5 / 3 | 33 / 17 | 0 / 0 | — |
| ByteDance Seedream | SPAI | 0 / 0 | 0 / 0 | 40 / 20 | 0 / 0 | — |
| Google Imagen4 | SPAI | 2 / 1 | 11 / 6 | 25 / 13 | 2 / 1 | — |
| Midjourney v7 | SPAI | 6 / 4 | 7 / 5 | 27 / 16 | 0 / 0 | — |
| DIV2K Real | SPAI | 0 / 0 | 11 / 8 | 28 / 16 | 1 / 1 | — |
| Adobe Firefly | AIDE | 0 / 0 | 38 / 19 | 0 / 0 | 2 / 1 | — |
| ByteDance Seedream | AIDE | 0 / 0 | 40 / 20 | 0 / 0 | 0 / 0 | — |
| Google Imagen4 | AIDE | 0 / 0 | 36 / 18 | 0 / 0 | 4 / 2 | — |
| Midjourney v7 | AIDE | 1 / 1 | 31 / 18 | 3 / 3 | 5 / 4 | — |
| DIV2K Real | AIDE | 1 / 1 | 5 / 5 | 34 / 19 | 0 / 0 | — |

**观察（只描述，不设准入线）**

1. **PROBE 仍是唯一接近天花板的专家**：8 个格 AUROC 0.990–1.000；官方阈值下
   Fake 召回 0.85–1.00、Real 召回 0.95–1.00；阈值错误 **13/200**；无失败。
2. **SPAI 有局部纠正，但总体损害大于纠正**：AUROC 在 8 个格均 >0.7（0.735–1.000），
   但 q95 的 Real 召回降到 0.60；阈值错误 **37/200**；2×2 为 10 纠正 / 34 损害
   （6 vs 22 个源），净纠正 −24 [−41, −8]。纠正集中在 Midjourney（6 单元 / 4 源），
   但同组也有 7 单元损害；DIV2K Real 上 0 纠正 / 11 损害。**这只能说明“在某些 PROBE
   错误上有互补潜力”，不能说明整体补充或 Agent 级提升。**
3. **AIDE `progan_train` 在本开发集不可用**：AUROC 0.1575–0.7975（多个格 <0.5），
   官方阈值 0.5 下 Fake 召回 0–0.20，几乎把所有图判 Real；阈值错误 **161/200**；
   2×2 为 2 纠正 / 150 损害（2 vs 80 个源），净纠正 −148 [−165, −130]。**不翻转
   方向、不调阈值**；官方路径与适配器已逐位核验，低分是性能结果，不是接线错误。
4. **失败与独立性**：三专家 600 次测量全部有限、0 失败；独立单位为 **100 个源**，
   200 个源×条件单元；每格 20 Fake + 20 Real；20 张 DIV2K Real 在四组间复用，
   四组不独立，不跨组池化。2×2 的 sample ID 与逐源计数在
   `sft_data/g8_external_eval/compare_probe_{spai,aide}_dev1.json`。
5. **本轮结论的边界**：不据此修改 Agent 提示词/停止策略/证据规则，不启动 SFT；最终
   留出集仍未开封。按当前证据，**不建议把 SPAI 或 AIDE 接入 Agent**；PROBE 单独保留
   是合理默认。是否继续评估 DRCT/SSP（压缩包已到位但未解压）由用户另行决定；
   SPAI 若继续，应单独立项研究其局部互补性，不能把本轮净损害写成增益。

**产物**：`sft_data/g8_external_eval/dev1_probe_20261026_2149/`（canonical；另有
`dev1_probe_20261026_2132/` 为 preload 拆分前的预备运行，分数逐位相同）、
`dev1_spai_20261026_2145/`、`dev1_aide_20261026_2147/`、
`compare_probe_spai_dev1.json`、`compare_probe_aide_dev1.json`、
`dev1_summary_20261026.json`。每个目录含 `scores.jsonl`（200 行逐图 raw score /
predicted / true label）、`report.json`、`run.log`。

#### 4.17g 第二轮候选筛选：DRCT + AIDE 两个变体（CPU 准备；GPU 结果见 §4.17h）

**目标与顺序**：继续筛选专家，**不改 Agent 管线**。顺序固定为
**DRCT（ConvB + DRCT-2M + SDv1.4）→ AIDE `sd14_train` → AIDE
`GenImage_train`**；每候选 200 输入（100 源 × original/q95），共 **600 次新增
测量**。三候选分进程顺序运行，不加载 Qwen，不补跑 q85/q70。已有 PROBE 基线
`dev1_probe_20261026_2149` 已核对：manifest sha256 `ae31b6ff…` 与当前清单一致、
PROBE 权重 sha256 `c8caa9ba…` 与登记一致、200 行输入完整，**直接复用，不重复
推理**；AIDE `progan_train` 的首轮结果原样保留，与两个新变体一起
展示，不只展示最好版本。

**固定身份**

| 候选 | 代码 | 权重 / checkpoint | 训练来源（可确认部分） | 输出 / 阈值 |
| --- | --- | --- | --- | --- |
| **DRCT ConvB** | `beibuwandeluori/DRCT` commit `01aa7d0b6de903cf3208801f8f6b469edffbc762`；`third_party/drct/repo`（18 个源文件，SOURCE.json） | archive `pretrained.zip` **4,178,790,241 B / sha256 `235c0069…08dd046`**；选中 `DRCT-2M/sdv14/convnext_base_in22k_224_drct_amp_crop/14_acc0.9996.pth` **354,605,453 B / sha256 `d3de0fe4…d13861`** | DRCT-2M ConvB，DR=SDv1.4（`sdv14`）：MSCOCO train2017 实图；SDv1.4 生成图；SD-inpainting 重建实图；SDv1.4 full_inpainting 重建假图（README 训练命令） | `1 - softmax[:,0]` = softmax class-1 = Fake；阈值 0.5 |
| **AIDE `sd14_train`** | `shilinyan99/AIDE` commit `6725b710…`；`third_party/aide/repo` | `sd14_train.pth` **3,592,077,976 B / sha256 `382a50d1…2f91989`** | 仓库只说明训练集来自 CNNSpot + GenImage，**没有公布 checkpoint→数据划分映射**；`sd14_train` 依名称推定为 SDv1.4，**未能从仓库独立确认** | `softmax(logits, dim=1)[:,1]`；阈值 0.5 |
| **AIDE `GenImage_train`** | 同上 | `GenImage_train.pth` **3,592,100,460 B / sha256 `f084346d…9a9ff16`** | 名称指向 GenImage；**具体生成器组成/划分未在仓库说明，明确标注为未确认** | 同上 |
| AIDE `progan_train`（已有） | 同上 | 首轮 `ce3a9d66…`；首轮结果保留 | README 示例确认 ProGAN/CNNSpot 训练 | 同上 |

**CPU 准备结果（已完成，无 GPU 前向）**

| 检查 | 结果 |
| --- | --- |
| 权重文件 | SPAI、AIDE 三份、DRCT archive 与选中 checkpoint 的**大小和 sha256 全部与登记值一致**；DRCT archive 复算 `235c0069…`，checkpoint `d3de0fe4…` |
| 代码 | DRCT 代码按 commit `01aa7d0b…` 固定；18 个源文件逐文件 sha256 写入 `third_party/drct/repo/SOURCE.json`；`experts/candidate_code.json` 记录 pin |
| DRCT 参数覆盖 | **346/346**，missing/unexpected/shape mismatch **全 0**；88,618,114 参数（88.6M） |
| AIDE 参数覆盖 | `progan_train` / `sd14_train` / `GenImage_train` 各 **1025/1025**，主干 378 张量，897.9M 参数；三份都单独做了 meta 覆盖检查，**没有因结构相同跳过** |
| DRCT 官方预处理 | 332×500 合成图 → `[3,224,224]` float32；`PadIfNeeded` → `CenterCrop(224)` → `PadIfNeeded` → ImageNet Normalize → ToTensor；不缩放 |
| AIDE 官方预处理 | 三份均 → `[5,3,256,256]` float32；4 个 DCT 变体 + 原图，Resize 256 + ImageNet 归一化（同一路径） |
| DRCT CPU 加载/重复调用 | 加载 **3.551 s**、首次 0.497 s、稳定 0.078 s；两次 `DRCTExpert.analyze` 有限且全等（0.0029587）；官方 transform 张量 `torch.equal`、分数差 **0** |
| AIDE `sd14_train` CPU 加载/重复调用 | 加载 **4.872 s**、首次 1.802 s、稳定 1.825 s；两次 analyze 有限且全等（0.0936873）；官方预处理张量相等、分数差 **0** |
| AIDE `GenImage_train` CPU 加载/重复调用 | 加载 **4.022 s**、首次 1.527 s、稳定 1.658 s；两次 analyze 有限且全等（0.2284372）；官方预处理张量相等、分数差 **0** |
| dry-run | `drct`、`aide_sd14`、`aide_genimage` 各 **200 次测量**，10 个组/条件桶各 20 条；使用同一 manifest |

* CPU 前向只用于**加载、有限数值、重复调用和接口一致性**；上面的两个 raw score 不构成
  性能结论，也不据此翻转方向或调阈值。
* AIDE 两个变体的实际官方 `TestDataset` 对照与 GPU 显存/耗时留到 GPU 冒烟；CPU
  检查走的是同一官方预处理函数/卷积路径，不能替代 GPU 冒烟。
* AIDE 与 DRCT 都使用顶层 `data` 包，同一进程会冲突（`No module named
  data.transform`）。`check_candidate_weights.py --only all` 已将 DRCT 放到**独立子进程**
  （干净的 all-report 已生成）；正式评测仍是一个候选一个进程，不能把三者合进一个进程。

**正式评测口径**（与 §4.17c/§4.17f 相同，预注册）

* 每组（生成器 × 条件）20 Fake + 20 DIV2K Real：AUROC + 95% bootstrap CI；官方阈值
  0.5 下 Fake 召回、Real 召回、balanced accuracy；失败数；加载/首次/稳定耗时；
  host maxRSS、cgroup current、GPU alloc/reserved；逐图 raw score、predicted label、
  true label、输入 sha256 与模型身份。
* 2×2（PROBE 对/错 × 候选对/错）只作描述；净纠正 CI 用按源聚类 bootstrap
  （1000 次，seed 20261026）；**不设**净纠正>0、≥8 纠正、AUROC≥0.70 或“必须胜过
  PROBE”的硬门槛。
* 独立单位 **100 个源 / 200 个源×条件单元**；每格 20 Fake + 20 Real；20 张 DIV2K
  Real 四组复用、组间不独立；不跨组池化，不把 200 当独立样本。
* 方向/阈值只用官方默认值；失败记 `failed`/`not_evaluated`，不当 0/中性分。

**最终命令（GPU 前先做官方对照与小批冒烟；全部独立进程）**

```bash
# 1) 官方路径对照（DRCT 官方 transform/model factory；AIDE 官方 TestDataset）
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/verify_candidate_official.py --expert drct
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/verify_candidate_official.py --expert aide --checkpoint sd14_train
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/verify_candidate_official.py --expert aide --checkpoint GenImage_train

# 2) 小批冒烟（2 图，官方预处理 vs 适配器；加载/首次/稳定分开）
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/smoke_candidate.py --expert drct
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/smoke_candidate.py --expert aide --checkpoint sd14_train
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/smoke_candidate.py --expert aide --checkpoint GenImage_train

# 3) 正式开发集：每候选 200 输入；PROBE 复用，不重跑
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/g8_external_eval.py --experts drct \
    --inputs dataset/mnw_div2k/inputs_manifest.json \
    --out sft_data/g8_external_eval/dev2_drct
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/g8_external_eval.py --experts aide_sd14 \
    --inputs dataset/mnw_div2k/inputs_manifest.json \
    --out sft_data/g8_external_eval/dev2_aide_sd14
FORENSIC_ALLOW_GPU=1 /root/autodl-tmp/venvs/candidates/bin/python \
    scripts/g8_external_eval.py --experts aide_genimage \
    --inputs dataset/mnw_div2k/inputs_manifest.json \
    --out sft_data/g8_external_eval/dev2_aide_genimage

# 4) 描述性 2×2（PROBE canonical dev1 2149）
python scripts/g8_candidate_compare.py \
    --probe sft_data/g8_external_eval/dev1_probe_20261026_2149/scores.jsonl \
    --candidate sft_data/g8_external_eval/dev2_drct/scores.jsonl \
    --out sft_data/g8_external_eval/compare_probe_drct_dev2.json
python scripts/g8_candidate_compare.py \
    --probe sft_data/g8_external_eval/dev1_probe_20261026_2149/scores.jsonl \
    --candidate sft_data/g8_external_eval/dev2_aide_sd14/scores.jsonl \
    --out sft_data/g8_external_eval/compare_probe_aide_sd14_dev2.json
python scripts/g8_candidate_compare.py \
    --probe sft_data/g8_external_eval/dev1_probe_20261026_2149/scores.jsonl \
    --candidate sft_data/g8_external_eval/dev2_aide_genimage/scores.jsonl \
    --out sft_data/g8_external_eval/compare_probe_aide_genimage_dev2.json
```

**GPU 预算（估计；以冒烟实测更新）**

| 阶段 | 估计 |
| --- | --- |
| 官方路径对照 | DRCT ~1–2 min；AIDE 每变体 ~2–3 min（加载 3.6 GB + 2 图） |
| 小批冒烟 | DRCT <1 min；AIDE 每变体 ~1–2 min；显存 DRCT 约 2–4 GB（保守）、AIDE 约 3.5–4 GB |
| 正式 200 输入 ×3 | DRCT 稳定预计 ~0.02–0.05 s/图 → **10–20 s**；AIDE 沿用首轮 ~0.55 s/图 → 每变体 **~2 min**；加加载/重试 **<10 min** |
| 总计 | **<20 min GPU**；不并发 Qwen，三候选顺序执行；显存最高仍在 12 GB 以内（SPAI 首轮 reserved 12.676 GB，但本轮不重跑 SPAI） |

**边界**：不修改 Agent 提示词、停止策略、证据解释规则或 b2 原始记录；不启动外部
Agent/SFT/训练；最终留出集继续封存；q85/q70 不补跑；AIDE 的 `GenImage_train` 训练
组成未确认这一点在报告中如实标注；AIDE `progan_train` 首轮成绩与两个新变体并列
展示，不只展示最好版本。

#### 4.17h 第二轮结果与全版本并排（2026-10-26，已授权执行）

**官方对照与冒烟**：DRCT、AIDE `sd14_train`、AIDE `GenImage_train` 三个
`verify_candidate_official.py` 均 **`ok=true`**：同图预处理张量 `torch.equal`、
logit/分数差 **0**、重复 `analyze` 全等且有限；覆盖 DRCT 346/346、AIDE 各
1025/1025。三次 GPU 小批冒烟也均 `ok=true`。DRCT 官方核对 GPU
0.357/0.381 GB，AIDE 每份 3.545/3.709 GB；所有进程结束后显存回到 1 MiB。

**正式运行（每候选 200 输入，独立进程）**

| 候选 | 加载 s | 首次 s | 稳定中位 s | 总耗时 s | GPU alloc/reserved GB | host maxRSS GB | cgroup current 前→后 GB | 测量/失败 | 阈值错误 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DRCT ConvB | 3.585 | 0.679 | 0.026 | 17.3 | 0.357 / 0.381 | 1.211 | 2.605 → 3.146 | 200 / 0 | 90/200 |
| AIDE `sd14_train` | 4.805 | 1.799 | 0.549 | 169.1 | 3.545 / 3.709 | 4.318 | 2.627 → 3.176 | 200 / 0 | 158/200 |
| AIDE `GenImage_train` | 5.119 | 1.836 | 0.579 | 178.0 | 3.545 / 3.709 | 4.319 | 2.512 → 3.172 | 200 / 0 | 135/200 |

**全版本并排（同一 200 输入；AIDE `progan_train` 原文保留）**

| 版本 | AUROC 8 格范围 | Fake 召回范围 | Real 召回范围 | balanced 范围 | 阈值错误 | 净纠正 [源聚类 95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PROBE | **0.990–1.000** | 0.85–1.00 | 0.95–1.00 | 0.900–1.000 | **13/200** | 基线 |
| SPAI | 0.735–1.000 | 0.65–1.00 | 0.60–0.80 | 0.625–0.900 | 37/200 | **−24** [−41, −8] |
| AIDE `progan_train` | 0.158–0.797 | 0.00–0.20 | 0.75–1.00 | 0.375–0.500 | 161/200 | **−148** [−165, −130] |
| DRCT ConvB | 0.750–0.960 | 0.25–0.60 | 1.00–1.00 | 0.625–0.800 | 90/200 | **−77** [−98, −58] |
| AIDE `sd14_train` | 0.077–0.920 | 0.00–0.20 | 0.65–0.95 | 0.325–0.550 | 158/200 | **−145** [−159, −128] |
| AIDE `GenImage_train` | 0.233–0.897 | 0.00–0.35 | 0.65–1.00 | 0.375–0.675 | 135/200 | **−122** [−141, −103] |

逐格 AUROC/CI 与阈值三指标见
`sft_data/g8_external_eval/expert_group_summary_20261026.md`（JSON 同名）；完整
per-sample 分数在各自 `dev1_*`/`dev2_*` 目录。

**描述性 2×2（总体，单元数/源数）**

| 候选 | 纠正 | 损害 | 都对 | 都错 | 净纠正 [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: |
| SPAI | 10 / 6 | 34 / 22 | 153 / 82 | 3 / 2 | −24 [−41, −8] |
| AIDE `progan_train` | 2 / 2 | 150 / 80 | 37 / 22 | 11 / 7 | −148 [−165, −130] |
| DRCT ConvB | 7 / 5 | 84 / 45 | 103 / 54 | 6 / 4 | −77 [−98, −58] |
| AIDE `sd14_train` | 1 / 1 | 146 / 79 | 41 / 25 | 12 / 7 | −145 [−159, −128] |
| AIDE `GenImage_train` | 3 / 2 | 125 / 70 | 62 / 38 | 10 / 6 | −122 [−141, −103] |

**观察与专家组建议（描述性证据，不是自动门槛）**

1. **PROBE 仍是唯一稳定专家**：8 格 AUROC 0.990–1.000，阈值错误 13/200，且
   没有失败。它是当前唯一可以继续作为 Agent 主检测器的版本。
2. **SPAI**：AUROC 0.735–1.000，但官方阈值下 q95 Real 召回降到 0.60；2×2
   10 纠正/34 损害（6 vs 22 源），净 −24。只在少数 PROBE 错误上有局部纠正
   （Midjourney 6 单元/4 源，但同组 7 单元损害），**保留为离线候选，不接入
   Agent**；不能把 10 个纠正单独写成增益。
3. **DRCT ConvB**：AUROC 0.750–0.960，排序看似不错；但官方阈值 0.5 下 Fake
   召回仅 0.25–0.60（90/200 错误），2×2 只有 7 纠正/84 损害（5 vs 45 源），
   净 −77。**不接入 Agent**。若以后研究排序/校准，应另立课题，不能在本轮
   调阈值或把 AUROC 当成可用检测率。
4. **AIDE 三个 checkpoint 均不接入**：`progan_train`、`sd14_train`、
   `GenImage_train` 的阈值错误分别为 161/158/135，净纠正 −148/−145/−122；
   多个格 AUROC <0.5、Fake 召回 0–0.35。三份成绩全部保留展示，没有只挑
   最好版本。`GenImage_train` 具体训练组成未确认。
5. **专家组建议**：**PROBE 单独作为当前专家组；SPAI 保留为离线候选；
   DRCT 与 AIDE 三份均不接入。** 找不到有净收益的第二专家，不为凑数保留。
   本轮不修改 Agent 提示词、停止策略、证据解释规则或 b2 数据；最终留出集
   继续封存；q85/q70 不补跑，不扩大测试范围。

**产物**：`dev2_drct/`、`dev2_aide_sd14/`、`dev2_aide_genimage/`（各含
`scores.jsonl`、`report.json`、`run.log`）；`compare_probe_{drct,aide_sd14,
aide_genimage}_dev2.json`；`expert_group_summary_20261026.{json,md}`；
`official_check_{drct,aide_sd14_train,aide_GenImage_train}_*.json`；
`smoke_{drct,aide_sd14_train,aide_GenImage_train}_gpu_*.json`。

### 4.18 旧第三方模型清理（2026-10-26，用户确认）

**决定**：用户确认 Qwen2.5-VL-7B-Instruct 已退出、后续不再使用，只删除这一份旧权重；
TruFor 等其余第三方资产按用户选择**保留**。

**删除对象**（唯一）：

* `/root/autodl-tmp/psychology_video_project/models/models/qwen--Qwen2.5-VL-7B-Instruct.PENDING-DELETE-20261015`
  —— 17 个文件、5 个 safetensors、约 16 GB。该目录自 2026-10-15 起已改名为
  `PENDING-DELETE`，本次是删除确认，不是新发生的隔离。

**删除前核实**：无进程占用、项目内无符号链接指向它；`config.QWEN_MODEL_PATH` 指向的
旧名字在改名后已不存在；另一项目 `psychology_video_project` 的硬编码路径自 2026-10-15
起已悬空（其最后提交 2026-08-17）。删除只影响历史复算/旧项目 A3，不影响 g8 的
Qwen3-VL 主链。

**未删除（明确保留）**：`third_party/TruFor`（593 MB）、`TruFor_weights.zip`
（249 MB）、`trufor_test.py`；`third_party/{probe,npr,univfd,spai,aide}`；项目内
`experts/trufor.py` 及其适配器/测试；`noise`/`jpeg`/`frequency_v2` 等内部实现。

**后果**：`--mllm qwen25` 在缺权重时显式报错，历史复算需重新下载约 16.6 GB；
`scripts/train_lora_g4.py` 仍依赖旧基座，不能直接作为 Qwen3 SFT 入口；
`psychology_video_project` 若恢复 A3 复核，需重新下载权重并改回路径。
**磁盘**：`/root/autodl-tmp` 可用从 312 MB 增至 **16 GB**（overlay 余 2.1 GB）。

### 4.5 小批 Agent 人工验收（test 之前）

- 小批（先 8–16 源 × 4 格式）跑真实 Qwen3-VL + 新工具箱，产出**最小审阅视图**：原始图像、实际投递的证据包、
  完整原始对话、结案与外部控制原因。
- 人工抽查项：视觉分析是否具体、证据引用是否忠实（含字段与方向）、重复请求处置、停止原因可追溯、
  三类回复分别留存。
- 通过后才考虑打开 test（§3c 的前置三件套 + 本项）。

**b1 小批结果（2026-10-15，8 源 × 4 格式 = 32 会话，真实 Qwen3-VL + probe/npr/univfd）**：

| 格式 | n | 判定正确 | 弃权 | 错 |
| --- | --- | --- | --- | --- |
| png / jpeg_q95 / jpeg_q85 / jpeg_q70 | 各 8 | 各 8 | 0 | 0 |

- 32/32 `model_concluded`（无预算耗尽、无循环、无格式失败）；引用检查 32 个 pass、0 缺陷；投递形状全部 `slim`；0 次失败工具；均 27.5 s/会话，峰值显存 18.1 GB。
- **但 32 个会话全部只调用了 `probe_dino_expert`，npr/univfd 一次都没被调用**（每条都是"1 次调用"）。这与 g7 批次的形状一致：PROBE 是主判据，提示词也明说"其他专家只是佐证、可选"，模型就照办了。**后果**：这批数据没有在**模型闭环**里检验 NPR/UnivFD（我另行单独验过它们的真机路径）；若按此扩大生成，得到的仍是"PROBE 主导"的数据。是否要调整提示词/协议让模型更愿意取第二意见（或明确接受 probe-only），需用户定。
- 两条候选发现（`text_value_as_measurement`、`direction_conflict`）逐句核过：**都是账本启发式的假阳性**（"低于阈值 0.5"引用的阈值本来就在包里；"未被识别为 AI 生成"是否定句被读成断言）。已修 + 加回归测试；b1 记录保留原样（记录是那次运行的产物，不回溯改写）。
- `admit_trajectories_g4`（**训练**准入，不是验收门）对本批 32/32 判 reject：理由全是旧世界（`unknown tool 'npr_expert'` ×32、要求无工具基线）。验收视图因此不走准入（`scripts/g8_review_workstation.py` 直读记录 + trace，见 §4.6）。准入要对齐新工具箱属阶段 5 的活。

## 4. 视觉分析：生成前必须验收（提案 §8）

- 首轮包含**具体客观描述**，疑似异常另列，无异常可直说。
- **不强迫**模型编造"明显噪声""压缩块""传感器痕迹"。
- 工具调用后仍有必要的图像上下文；描述不在消息构造、转换或工作台里丢失。
- 保留模型原文，**不由转换器补写**模型未说过的场景。
- 先小批抽查原始输入与回复，通过后才扩大生成——不能等最终审核才发现视觉描述全没了。

## 5. 证据包与分数边界（提案 §5/§6）

**模型可见精简包**：专家名、证据 ID、执行状态、测量范围；一个主要原始分数及其尺度与方向；
简短结果说明与适用限制；可选证据图及其含义。
**后台完整记录**：工具、权重、预处理与 schema 版本；全部原始输出、中间量与错误信息；
执行时间、投递轮次、原始产物引用；图像生成方法、坐标、尺度与摘要。

- 分数、可选图片与文字作为**同一逻辑证据包**投递，不拆成互不关联的信息；
- **图片必须真正进入多模态消息**——只给文件路径不等于模型看到了图片；
- 不要求每个分类器生成热图；没有可靠空间含义时不制造解释图；
- 区分**未测量 / 已测但不确定 / 执行失败**；工具失败不得变成中性测量；
- 证据状态与引用结构在**生成前**确定，不能等工作台做完再补造原始信息。

必须在计划里写死、且容易被误读的几条（提案 §6.2）：

1. 原始 score **不自动等于** P(Fake)；不同专家的分数**不能直接比较或求平均**。
2. 区分 logit、sigmoid 分数、概率向量与聚合分数；不默认都是校准概率。
3. 不用含糊的"模型权重分数"，改称**独立验证性能或可靠性说明**。
4. **AUROC 是总体排序性能**，不是当前图像的判对概率，也不天然是融合权重。
5. 分类输出不得包装成物理伪影、相机来源证明或训练分布距离。
6. 池化校准本身不是缺陷；是否分格式由验证结果与样本量决定。
7. 实际输入的 JPEG 历史通常未知，不能假定总能拿到准确 q 值。

后续如比较校准方案：拟合集拟合、验证集选择、**独立最终测试**；评价概率质量与 Agent 的理解效果。

## 6. 仍需保留的通用问题（对照 `KNOWN_ISSUES.md`）

| 项目 | 新版需完成的内容 |
|------|------------------|
| 证据幻觉、字段与方向误读 | 查未执行专家、跨专家借用、泛称"其他专家支持"、Real/Fake 概率互换；复核误报与漏报 |
| 重复轮的训练处置 | 明确**整条拒收**或**逐轮排除/掩码**，不能只加徽章就当没在训练 |
| 工具故障与非法数值 | 加载失败、超时、NaN 及缺失结果如实记录，不伪装成正常返回 |
| 整条监督对话审计 | 中间轮与最终训练文本都审计；每轮只能引用此前投递过的证据 |
| 数据泄漏 | 同源及变体同分区；**已用于开发的旧 C 组不再冠名"未见最终测试集"** |
| 冻结训练门禁 | 新版训练拒收旧来源与冻结分析产物 |
| 配置版本绑定 | 模型、提示词、专家权重、预处理、证据 schema 与代码身份进入批次记录 |
| 审核工作台 | 新批次隔离；原始对话与实际监督内容对照；图片/分数语义与停止原因准确展示 |

旧专家专属的极性、阈值、校准与格式适用性**停止优化**，实际退出后按退役归档，不标为"已修复"；
旧批次补审不再是新版前置。

## 7. 硬性约束（任何阶段都适用）

1. **GPU 操作需事先明确授权**；核心逻辑必须能在 CPU 上跑通并测试。
2. **不推送远端**（本机到远端网络不可靠，只本地提交）。
3. **不复制、不重分发 PROBE / TruFor 的代码与权重**。
4. **不删除数据**（未经确认）；归档一律"移动 + 摘要 + 映射"，不覆盖、不改写。
5. 文件驱动流程：本文件先于代码、只追加；`claude_operation_log.md` 每条六字段；
   每个大段落更新 README；提交信息写清动机。
6. 根目录只保留四份日常文档（`README.md` / `plan.md` / `claude_operation_log.md` /
   `KNOWN_ISSUES.md`），其余在 `docs/{design,development,archive}/`（见 §1b）。

## 8. 待确认项（阻塞阶段 2–3，需用户提供）

1. ~~Qwen3-VL-8B 的具体版本与推理模式~~ **已解决**：`Qwen/Qwen3-VL-8B-Instruct` @ `0c351dd0…`（apache-2.0），模板已核实无思考开关 ⇒ **non-thinking**；依赖与磁盘已核实（§3b）。仍待实测：显存占用。
2. **NPR / UnivFD 的权重、许可、预处理与输出定义**。
3. **noise 的评测口径与保留判据**（候选；退役与否由阶段 3 的增益与互补性结果决定）。
4. **重复请求轮的处置口径**：整条拒收，还是逐轮排除/掩码。
5. **新版独立最终测试源与小批验收规模**（旧 C 组已用于开发，不能再当未见测试集）。
6. 其余不清楚的问题可随时提出——本文件与 `KNOWN_ISSUES.md` 是讨论的落点。

_已完成、不再是待确认项：新代次目录与归档范围、历史路径恢复方式（`archive/PATH_MAP.json` +
`resolve_path`）、参考后验与预计收益的运行时关闭（已决定）。_

## 9. 外部评测数据准备（2026-10-16，用户授权下载）

- 下载到 `dataset/mnw_div2k/`：MNW 的 Adobe_Firefly_v4、Google_Imagen4、ByteDance_Seedream_v4、Midjourney_v7 全部图片（各250张），以及 DIV2K Validation HR（100张）。
- MNW 固定提交 `42b0188b580bc955d54b26f2ea7016021fc708e7`；原图保持文件名和字节，按 LFS SHA256/大小核验，DIV2K 验证 ZIP CRC 和图片解码。保存来源和文件哈希清单。
- 图片与下载缓存不入 Git；不修改现有数据分区、不调用模型/GPU、不生成 SFT。MNW 仅供非商业评测，DIV2K 仅供学术研究；这是一份组合外部数据，不声称逐图绝对未见，测试时另行固定抽样并分析格式/来源差异。

### 9.1 工程规范资产描述同步（2026-10-16）

按用户要求同步 `docs/development/agent.md` §4：当前Qwen3模型身份、固定revision、实测加载路径/精度/显存与历史Qwen2.5隔离状态；新增本机MNW/DIV2K资产数量、路径、清单、用途限制。不得把本机下载写成已上传AutoDL，不改代码或实际资产。

### 9.2 提交前状态核对（2026-10-16）

1100张图片仍在本机；此前生成的manifest、下载清单、目录README及ZIP包已不在目录内。§9的保存清单为下载时计划/动作，不代表现在仍有该资产。同步README与agent资产表述，保留历史操作记录，不重建清单、不下载、不删除图片；仅提交下载脚本、忽略规则与文档，图片不入库。后续评测前另行固定样本及其哈希清单。

### 9.3 清单入库与只读核对（2026-10-17）

`dataset/mnw_div2k/manifest.json`（`schema: external_dataset/1`，1100 条：path/group/label/bytes/sha256/url）已提交入库；图片仍按 `.gitignore` 不入库。提交前只读核对：清单 ↔ 磁盘**双向一一对应**（无缺图、无清单外文件）；随机 40 张的 sha256 与字节数 **40/40** 一致；清单内**无重复 SHA256**；`images_reencoded: false`。

**用途限制（随清单一起入库，不得被后续便利覆盖）**：`purpose = External evaluation only; do not use for SFT or threshold fitting`；MNW `Evaluation only; no training or commercial use`；DIV2K `Academic research only`。清单自带的 caveats 同样生效：组合集非官方配对测试集、**不保证**与骨干预训练数据逐图不相交、格式/分辨率/内容混杂必须分开分析。

因此：这份清单解锁的是**外部评测**（仍需 GPU 与固定抽样规则），**不解锁训练**——训练线仍走 b2 验收与协议验证。

## 10. 新方向交接与资产清点（2026-11-02）

新方向的实施入口以 `docs/development/NEXT_WORKFLOW_20261102.md` 为准；本文件 §1–§9 中
旧阶段、旧候选和旧条件按记录日期理解。新方向聚焦 **JPEG q95 only**：GenImage 八个
生成器做基础全局开发，MNW+DIV2K 做较新生成器评测，AutoSplice 做局部检测/定位；
不再扩展 original/q85/q70。本次只做资产清点与跟踪，未改运行时代码、未跑 GPU。

**代码与 b2 审核**：起点提交 `e0e794b`。`sft_data/g8/review/b2/review_g8_b2.json`
（32 条决定，27 revise / 5 pass，sha256 `0564b83b…`）已纳入 Git 跟踪；
`g8_review_import.py --dry-run` 为 32 接受、0 拒收、0 过期，但**未导入台账**，
b2 仍未通过验收、未冻结；5 条 pass 不代表整批通过。详见同目录 `REVIEW_EXPORT.md`。

**盘点结果**：

| 资产 | 结果 |
| --- | --- |
| GenImage_Test | 8 × 1000 = 8000 PNG，2.8 GB；ADM 为 RGBA，BigGAN 128、Glide/VQDM 256、SD14/SD15/Wukong/Midjourney 512–1024；SD15 有 1 对重复哈希；**无 q95、无配对 manifest** |
| GenImage Real | 1000 JPG，35 MB，500px 级、纵横比不一；八组共享，组间不独立 |
| MNW/DIV2K | 4×250 假图 +100 真图，1.1 GB；现有 manifest 1100 条；q95 输入 100 条；final 分区未使用 |
| AutoSplice | **已解压并派生 q95**：原数据 16,558 文件/494 MB；Authentic 2273、Forged 三版本各 3621、Mask/Caption 各 1710；q95 输入 5894（227 MB），配对/审计/划分清单已生成 |
| IML-ViT | **代码与官方权重均已到位**（2026-11-05，strict load）；220 输入 IoU/F1 **0.161/0.239**，未选中 |
| TruFor | 代码/权重已有；220 输入 IoU/F1 **0.537/0.645**、source score AUROC 0.878；**2026-11-07 已接入可选 `probe+trufor` 联合闭环，人工验收 pending** |
| Qwen3-VL | snapshot `0c351dd0…`，已迁移到数据盘（`/root/autodl-tmp/models/Qwen3-VL-8B-Instruct`）；实际加载检查 7.1 s/17.53 GB，未推理（见 §10.7） |
| 资源（2026-11-05） | 数据盘可用约 7 GiB、overlay 约 18 GB；cgroup 120 GiB/events 0；RTX 4090 24 GB 空闲（0 MiB） |

**可复用 q95 测量**：MNW 六个已有专家各有 100 条 q95 行（PROBE、SPAI、AIDE
progan、DRCT、AIDE sd14、AIDE GenImage）；GenImage q95（9000）与 AutoSplice
q95（5894）已生成，尚无旧测量。复用只取 q95-only，不把 original 混入新方案。

**阻塞与下一步**：①AutoSplice mask 按 base 共享的语义已用 30 个 base/60 个变体
抽查（mask 内差异均大于外），但逐变体独立 GT 仍不存在；②IML-ViT 需代码+权重；
③GenImage 无逐源真假配对 manifest，SD15 重复对已固定排除；④TruFor CPU 16 张
小批已完成（map/conf/score 有限；IoU 0.307/F1 0.434，真图 4/8 高响应 >1%），但只作
管线/几何检查，不能据此选定位专家，下一步需扩大 dev 评估并等 IML-ViT；⑤新方向
真实 Agent 冒烟/评测仍需单独 GPU 授权。详细清单见 `docs/development/ASSET_INVENTORY_20261102.md` 与
`sft_data/g8_inventory/asset_inventory_20261102.json`。

### 10.1 AutoSplice 解压与核对（2026-11-02，CPU）

用户上传 `dataset/AutoSplice.zip`（473,548,367 B，sha256 `0d94e2df…`）后解压到
`dataset/AutoSplice/`：Authentic 2273、Forged_JPEG100/90/75 各 3621、Mask 1710、
Caption 1710，共 16,558 文件/494 MB，README 计数一致。1710 个 base 源对应 1–3 个
forged 变体（1 个 487、2 个 535、3 个 688）；每个 base 一份 mask/caption，mask 与对应
fake 尺寸 3621/3621 一致，但同一 base 的多个变体是否共享同一 mask 语义尚未确认。
archive 在解压并核对后删除；`Forged_JPEG90/75` 保留原位，本轮不使用。AutoSplice q95
尚未派生。

### 10.2 GenImage q95 派生（2026-11-02，CPU，已完成）

在资产清点基础上，先只为 GenImage + 共享 Real 派生 q95，供后续全局评测使用；不派生
q85/q70，不改变原文件。

- **输入**：`dataset/GenImage_Test/<8 generators>/` 各 1000 张原图；`dataset/Real/`
  1000 张原图。ADM 的 RGBA 图显式转 RGB；不做缩放、裁剪、锐化或色彩管理。
- **编码**：复用 MNW q95 的同一组参数 — Pillow **11.0.0**、libjpeg **6.2**、
  `quality=95`、`subsampling=2`、`optimize=False`、`progressive=False`。真假两半
  走同一代码路径；原文件保留并以 sha256 核对。
- **输出布局**：`dataset/GenImage_q95/<generator>/<stem>.jpg`、
  `dataset/Real_q95/<stem>.jpg`；图片受 `.gitignore` 管理，不入 Git；清单
  `dataset/GenImage_q95/manifest.json` 入库。
- **清单字段**：源/派生 path、source sha256/bytes、derived sha256/bytes、group、
  label、宽高、源 mode、encoder identity、duplicate 标记。SD15 的重复哈希对保留
  两份源记录但标记为 duplicate；评测时按固定规则去重。
- **配对与报告**：没有本地逐源真/假配对 manifest；每个生成器组使用共享 1000 张
  Real，组间复用、组间不独立。这是分组评测，不伪造一源一图配对。
- **边界**：只生成评测输入，不生成 SFT/训练数据；不按分数挑选；不改变 original。
**完成结果（2026-11-02）**：已生成 **8000 假 + 1000 真 = 9000** 张 q95；Pillow
11.0.0 / libjpeg 6.2，参数与 MNW q95 相同；ADM 的 1000 张 RGBA 已转 RGB；
`dataset/GenImage_q95/manifest.json` 记录源/派生哈希、尺寸、mode、编码器与重复标记；
SD15 的 1 对重复哈希保留源记录并标记。输出约 **763 MB**，派生后磁盘可用 **10.38 GB**。
图片按 `.gitignore` 不入库，清单入库；未跑 GPU。

### 10.3 AutoSplice 配对/mask 审核与 q95（2026-11-02，CPU）

- **配对单位**：`Authentic/<base>.jpg` 是真实源；`Forged_JPEG100/<base>_<variant>.jpg`
  是操作结果；`Mask/<base>_mask.png` 与 `Caption/<base>.json` 按 base 绑定。
  1710 个 base 有 forged（1–3 个变体），另有 563 个 authentic-only 真图。
- **审核**：全量核对 base/authentic/mask/caption 覆盖、mask 二值性、每个 forged
  变体与 mask 的尺寸；用固定 seed 抽取分层 base，比较 Authentic 与 Forged_JPEG100
  的像素差在 mask 内/外的均值，记录 mask 面积、bbox 和“内 > 外”是否成立。不能把
  一份 mask 直接假定为每个 variant 的独立标注；manifest 明示 shared-by-base。
- **q95**：仅从 Authentic + Forged_JPEG100 派生；沿用 Pillow 11.0.0 / libjpeg 6.2、
  quality 95、subsampling=2、optimize/progressive=False、不缩放；mask 保持无损。
  输出 `dataset/AutoSplice_q95/{Authentic,Forged_JPEG100}/`，清单
  `pairing_manifest.json`（源—变体—mask—caption）与 `inputs_manifest.json`
  （逐输入 q95 路径/hash/尺寸/mask/caption）。`Forged_JPEG90/75` 不用。
- **边界**：q95 只作评测输入；不生成 SFT；mask 只用于离线评价，不预灌给 Agent。
**完成结果（2026-11-02）**：`inputs_manifest.json` 共 **5894** 输入（2273 Real +
3621 Fake），q95 编码与 GenImage/MNW 一致；`pairing_manifest.json` 覆盖 2273 个
base（1710 有 forged、563 authentic-only）。全量核对：1710 mask/caption 与 base
一一对应，mask 为二值，3621 个 forged 与对应 mask 尺寸全部一致；30 个分层 base /
60 个变体的抽查中，mask 内像素差均值均大于 mask 外（`all_sampled_inside_gt_outside=true`）。
配对清单明确 `mask_shared_by_base=true`，没有伪造逐变体 mask。输出 227 MB；images
不入 Git，两份 JSON 清单入库。

### 10.4 开发/验证/测试划分（2026-11-02，CPU）

- **单位**：AutoSplice 以 base 为源单位，所有 authentic、1–3 个 forged、mask、
  caption 必须同分区；GenImage 以原始文件为源单位，原图/q95 同分区；SD15 的
  `680_sdv5_00100` 作为重复图固定排除，保留 `459_sdv5_00039`。
- **比例**：AutoSplice 按 base 分层（variant_count 0/1/2/3）做 70/15/15；
  GenImage 每个生成器独立做 70/15/15，共享 Real 池也做 70/15/15，八组使用同一
  real 分区（组间不独立，报告中说明）。
- **封存**：`test` 为最终留出，本轮不用于专家选择/阈值拟合；`val` 只用于后处理/
  阈值确定；`dev` 用于候选比较。MNW 继续沿用既有 `dev_final_split.json`，不重划。
- **产物**：AutoSplice/GenImage 各一份 `split_manifest.json`，含 seed、规则、
  按组×分区的文件/源计数、被排除重复、q95 路径；GenImage q95 清单的 `split`
  从 unassigned 更新为分区。
**完成结果（2026-11-02）**：AutoSplice 以 2273 个 base 为单位、按 variant_count
0/1/2/3 分层：**dev 1591 / val 340 / test 342** 源；对应输入 dev 4126 / val 882 /
test 886（含 2535/542/544 forged）；同一 base 的 authentic、1–3 个 forged、mask、
caption 均同分区（0 个跨分区源）。GenImage 以原始文件为源、原图/q95 同分区：
8 个生成器各约 700/150/150（SD15 去重后 699/150/150），共享 Real 700/150/150；
`680_sdv5_00100` 固定标记 `excluded_duplicate`，canonical 为 `459_sdv5_00039`；
无源跨分区；test 封存。MNW 继续用既有 `dev_final_split.json`。产物：
`dataset/AutoSplice_q95/split_manifest.json`、`dataset/GenImage_q95/split_manifest.json`、
`dataset/splits_20261102.json`。

### 10.5 TruFor 小批定位与 IML-ViT 准备（2026-11-02）

- **TruFor 小批**：在 AutoSplice q95 的 dev 分区抽取约 8 forged + 8 authentic
  （覆盖 1–3 变体和不同 mask 面积），用官方 TruFor 推理，保存 map/conf/score；
  forged 与 mask 计算像素级 IoU/F1、mask 内外均值、预测面积；authentic 计算
  分数、map 高响应面积和误报；记录加载/单图耗时、显存、失败。
- **判据**：只检查实现一致性、数组形状/有限性、map/conf/score 与 mask 的几何关系
  和真实图误报；不以少量样本判“定位专家已确定”。不调阈值、不翻 map 方向。
- **IML-ViT**：并行准备官方代码/权重/预处理清单和适配器骨架；官方 commit
  `07dd2be0f4ea27a5c97c9fa5ffbe236733833eac`，代码 MIT，权重在 Google Drive/Baidu
  （CASIAv2 与 CAT-Net/TruFor 协议 checkpoint）；详见
  `docs/development/IML_VIT_PREP_20261102.md`。权重缺失不阻塞 TruFor 小批；两者都
  完成同输入对照后才比较。
- **后续**：定位专家初步确定后，才进入 Agent 区域观察、证据回传和结案流程修整；
  本轮不改 Agent。
**首次尝试（2026-11-02，环境阻塞）**：已选 8 forged（含一个 base 的 3 个变体）+
8 authentic，脚本 `scripts/trufor_autosplice_smoke.py` 就绪，但未产出 map/conf/score：
GPU 不可见（`torch.cuda.is_available()=False`、`/dev/nvidia*` 不存在、`nvidia-smi`
无设备）；CPU 回退在约 0.52 GB RSS 时被 SIGKILL，cgroup 为 **2 GiB**。这是环境阻塞，
不是模型结论；失败记录保留在
`sft_data/g8_localization/trufor_autosplice_smoke_20261102.json`。

**CPU 重跑（2026-11-02 23:07，完成）**：环境恢复到 120 GiB 后，用 `--device cpu`
重跑同一 16 张；官方权重 `ac1d90e3…`，`test.py -g -1`。冷跑 **14.61 s / 0.913 s
每张**；16 份 raw `map`/`conf`/`score` 已落盘（约 12 MB）。最终报告为
`sft_data/g8_localization/trufor_autosplice_smoke_20261102_cpu.json`；因复用已落盘
raw 结果，其 `timing` 显示 16 次 cache hit（0.07 s），不是冷跑时间。16 张的
`map`/`conf` 全部有限，形状随原图纵横比变化。

- **Forged（8）**：score 均值 **0.554**；像素 IoU 均值 **0.307**（中位 0.207，
  范围 0.076–0.641），F1 均值 **0.434**；precision **0.980–1.000**，recall
  **0.076–0.648**。高响应几乎都在 mask 内，但覆盖不足；仅 2/8 的 IoU > 0.6。
- **Authentic（8）**：score 均值 **0.328**；全图高响应面积均值 **11.8%**，
  **4/8** 超过 1%（1% 只是小批描述阈值，不是校准 FPR）；最差一张高响应 **55.1%**、
  score 0.923，另有 16.3% / 19.9%。
- **阈值只作描述**：score ≥ 0.5 时 forged 5/8、authentic 2/8；不据此调阈值或翻方向。
- **口径冲突**：此前 GenImage/MNW 全局评测中 TruFor 分数呈系统性反向；本小批是
  AutoSplice 局部篡改，raw score 反而是 forged 均值更高。两者不能互相推翻，只说明
  **不能把全局分数方向直接搬到局部定位**；需在扩大后的 dev 集上分别评估定位图与
  图像分数。
- **结论**：管线/数组/几何检查通过，但 recall 低、真图高响应误报明显；16 张不足以
  选择定位专家。**不修改 Agent 的区域观察/证据回传/结案流程**。保留
  `..._cpu_v1.json` 作为修正 Real mask 语义前的首版（其全图误报聚合不变，但
  `map_outside_mean` 受继承 mask 影响，已由最终版取代）。

IML-ViT 官方代码/权重当时未到位（Google Drive/Baidu），准备清单见
`docs/development/IML_VIT_PREP_20261102.md`。
**（历史记录；2026-11-05 已更新：代码与官方权重均到位并完成 220 输入对照，见
§11.5 与 `IML_VIT_VERIFICATION_20261104.md`。）**

### 10.6 旧专家资产删除（2026-11-02，用户授权）

按用户要求，删除已退出候选的六项权重/压缩包（代码、注册表和历史结果保留）：

| 资产 | 大小 | sha256 |
| --- | ---: | --- |
| AIDE `progan_train.pth` | 3,592,077,976 | `ce3a9d66…` |
| AIDE `sd14_train.pth` | 3,592,077,976 | `382a50d1…` |
| AIDE `GenImage_train.pth` | 3,592,100,460 | `f084346d…` |
| DRCT `pretrained.zip` | 4,178,790,241 | `235c0069…` |
| DRCT ConvB `14_acc0.9996.pth` | 354,605,453 | `d3de0fe4…` |
| SSP `ssp.zip` | 754,886,830 | `71d280a8…` |

AIDE 三份哈希于 2026-11-02 复算一致；DRCT/SSP 使用既有记录且删除前大小未变。
`.sha256` sidecar 一并删除。删除后 `/root/autodl-tmp` 可用约 **23.9 GiB**。
删除清单见 `sft_data/g8_inventory/deleted_assets_20261102.json`；AIDE/DRCT 代码与
`experts/*` 历史身份保留。删除执行时 **Qwen3-VL 未移动、未删除**；迁移在 §10.7 完成。

### 10.7 Qwen3-VL 系统盘→数据盘迁移（2026-11-02）

用户明确要求把 Qwen3 从系统盘迁移到数据盘；只迁移模型缓存，不改变模型身份或代码。

- **源**：`/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct`
  （约 17 GB；snapshot `0c351dd0…`；含 blobs/snapshots 符号链接）。
- **目标**：`/root/autodl-tmp/models/Qwen3-VL-8B-Instruct`（数据盘；迁移前可用约 24 GB）。
- **方式**：`rsync -aH` 复制到 `.partial` 目录，保留符号链接/权限/时间；核对文件清单、
  相对路径、大小和链接目标；通过后再替换旧路径为指向目标的符号链接，最后删除旧目录。
  **不在复制完成/核对通过前删除源。**
- **运行检查**：`du -sh`、文件数、`diff` 相对路径/大小/链接目标；用
  `TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1` 做 `AutoConfig`/`AutoProcessor`
  的本地缓存解析检查；不加载 17 GB 权重（当前 2 GiB cgroup/GPU 不可见）。
- **边界**：不迁移 DINOv2/其它缓存；不改 Qwen revision 或代码；迁移失败保留源并回滚。

**完成结果（2026-11-02）**：`rsync -aH` rc=0；源/目标 **33/33 条目**、相对路径、大小和
符号链接目标完全一致（17,545,927,779 B；4 个 safetensors shard 共 17,534,339,512 B）。
目标为 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct`；旧路径已替换为指向目标的
符号链接；旧系统盘 Qwen 目录已删除。overlay 可用约 **18.1 GiB**，数据盘可用约 7.6 GiB。
运行检查：固定 revision 的 `snapshot_download` 成功；`AutoConfig`/`AutoProcessor` 本地
加载成功；实际 `Qwen3VLClient._ensure_loaded()` **7.1 s**、峰值显存 **17.53 GB**、
4 shards、`thinking_supported=false`，**未执行推理**。环境恢复后 `core` 重跑为
730 passed, 1 skipped；§10.5 的 TruFor 小批新增 2 项几何测试后为
**732 passed, 1 skipped**（缺少已删除的 AIDE/DRCT 权重时，文件存在性检查按设计跳过）。记录见
`sft_data/g8_inventory/qwen_migration_20261102.json`。

## 11. GenImage 使用历史审计与使用相容评测口径（2026-11-02）

用户要求先补查 GenImage 新划分的历史使用情况，再推进全局与局部两条专家评测线。
本节是执行前的口径，**先于本轮代码/评测落地**；旧记录只读，不覆盖、不重写。

### 11.1 审计范围与证据

- **划分**：`sft_data/split_v2.json`（旧 train/val/test 与 98 个 holdout）、
  `dataset/GenImage_q95/manifest.json`、`dataset/GenImage_q95/split_manifest.json`、
  `dataset/splits_20261102.json`。
- **训练**：`sft_data/train/final_v2`（G4 的 237 个样本，20 个源）、
  `sft_data/lora_runs/provisional_20src{,_v2}/run_manifest.json`；只把有逐源样本的
  G4 final_v2 记为 `known_train`。旧 train 成员本身**不**记为训练使用。
- **SFT 数据构造**：`archive/legacy_v1_20261015/experiments/train_final`（509 个
  验收样本，排除 68 个 rejected）、`train_final_v2`、`train_batches_g7_b1/b2`
  的验收样本；这些记为 `known_sft_data`，**不自动等同于实际训练**。
- **拟合/校准**：`calibration/set/manifest.json`（98 个 holdout 源）、
  `g7_split.json`（A 62 / B 18 / C 18）、`manifest_d.json`（64 个 val 源）、
  `acceptance_batch.json`（24 源）；A 组是 G7 拟合，B/C 是选择/验收，D 是
  TruFor 独立复测，不参与决策。
- **开发评测/轨迹/审核**：`sft_data/g8_eval`（旧 val 284 源）、
  `traces/sft_sessions`、`traces/dry_run_sessions`、`traces/g7_acceptance*`、
  `sft_data/g8/trajectories/b1|b2`、`sft_data/g8/review/b1|b2`、
  `sft_data/review/dispositions.jsonl`、`sft_data/g8_smoke`。
- **哈希**：以 GenImage 源文件的 `source_sha256` 和 q95 派生文件的 `sha256` 为
  对照键；源 ID 只作为索引，最终清单同时保存两个哈希。

### 11.2 初步核验结果（以审计脚本输出为准）

- 旧 split 共 **8,902** 源：train 8,332、val 284、test 286；另有 **98** 个
  `calibration_g2b` holdout 不在旧 `sources` 中。
- 新 q95 共 **9,000** 输入：dev **6,299**、val **1,350**、test **1,350**、
  excluded_duplicate 1。
- **新 test 的旧划分来源**：train **1,258**、val **37**、test **42**、
  holdout **13**。用户指出的 1,258/37 已复核；另外 42 个来自旧 test、13 个来自
  校准 holdout，均不能忽略。
- **旧 train 成员不等于实际训练**：可核实的实际训练样本只覆盖 **20 个源**
  （G4 final_v2 的 237 个样本）；其余旧 train 源没有逐源训练证据。`known_sft_data`
  另标，不能当作已训练。
- 初步按“仅划分归属、无已知使用”统计：新 dev 约 **5,619**、新 val 约 **1,192**、
  新 test 约 **1,212**；新 test 其余约 **138** 个有已知使用（训练/拟合/开发评测/
  审核/SFT 数据构造之一）。这些数字在审计脚本中逐源固化，不在本段硬编码为最终值。
- **旧 test 也不是天然干净**：旧 test 286 源中初步有 **30** 个出现在轨迹、SFT 数据
  构造或旧开发记录中；256 个仅划分归属。旧 test 继续封存，但不能再被默认成
  “从未使用”的最终留出集。
- **旧 val 284 源全部进入过 `sft_data/g8_eval` 的 val 评测**（PROBE 等专家，
  1,136 输入）；新 test 中的 37 个 old-val 源因此有开发评测历史。

**结论（审计口径）**：目前**没有可靠、可证明未见的 GenImage q95 最终测试集**。
新 test 虽有约 1,212 个“无已知使用”源，但其 1,258 个旧 train 归属、训练记录
不完整、旧 test 的 30 个先验使用都使“未见”无法成立；不能为凑比例宣称独立。
因此新 test **保持隔离、只作后续受污染的开发检查，不参与本轮专家选择**；旧 test
继续封存且不启用。若后续要构造真正未见测试，必须重新采集或提供完整逐源训练/
使用台账。

### 11.3 与使用历史相容的评测口径

| 集合 | 定义 | 用途 |
| --- | --- | --- |
| `dev_all` | 新 dev 全部 6,299 输入 | 描述性全量对照；含已知使用源，单独标注 |
| `dev_no_known_use` | 新 dev 中所有 usage flag 均为空的源 | **主专家选择集**；约 5,619 输入，假图每组约 648、共享 Real 435 |
| `val_all` | 新 val 全部 1,350 输入 | 描述性/确认；含已知使用源 |
| `val_no_known_use` | 新 val 中无已知使用的源 | **确认/选择集**；约 1,192 输入，假图每组约 135、共享 Real 93 |
| `test_sealed` | 新 test 全部 1,350 输入 | **不用于选择/阈值拟合**；标注“污染/使用未知，不是未见测试” |
| `old_test_sealed` | 旧 test 286 源 | 继续封存；不启用 |
| `mnw_q95_existing` | MNW/DIV2K 既有 100 输入 q95 | 单独报告较新生成器；不混入 GenImage，不训练/拟合 |

- **主指标**用 `dev_no_known_use`，全量 `dev_all` 作为描述性对照；`val_no_known_use`
  只作确认。阈值使用登记表既有值（PROBE 0.5、SPAI 0.5），**不在任何集合上拟合**。
- 共享 Real 池：GenImage dev 的 700 张 Real 在八个生成器组间复用（无已知使用的
  435 张也复用）；组间不独立。**不报告跨生成器合并的总 AUROC**；每组单独报告，
  并明确 Real 侧错误在组间重复。组内按源 bootstrap 只作描述性 CI。
- 新 test 即使有 1,212 个“无已知使用”源，也不改名为 clean/unseen；test 的角色是
  `sealed_contaminated_dev_check`，本轮不计算、不查看成绩。
- 旧记录保持原样；审计只新增 `sft_data/g8_audit/` 与 q95 评测 manifest，不改旧
  split、旧轨迹、旧校准或旧审核文件。

### 11.4 全局线：PROBE 与 SPAI（GenImage q95 dev）

- **复用核对**：现有 GenImage q95 没有 PROBE/SPAI 测量；`sft_data/g8_external_eval`
  的既有分数全部来自 `dataset/mnw_div2k/inputs_manifest.json`，只能用于 MNW 线。
  因此 GenImage dev 的 PROBE/SPAI 均需补跑；MNW q95 直接复用已有分数，不重跑。
- **输入**：`dataset/GenImage_q95` 的 dev 6,299 输入；生成固定 manifest
  `dataset/GenImage_q95/eval_dev_manifest_20261102.json`（含 variant_id、源/q95
  hash、group、label、old/new split、usage flags）。同一批输入顺序跑 PROBE、SPAI，
  两专家不共享分数、不融合。
- **报告**：每个生成器分别给出 AUROC（按源 bootstrap CI）、固定阈值 0.5 下的
  TPR（假图召回）、TNR（真图召回）、平衡准确率、分数分布（分位数/均值）、
  错误样本（FN/FP 的 source_id/哈希/分数）、失败、耗时和资源；同时给出
  `dev_all` 与 `dev_no_known_use` 两套视图。共享 Real 的依赖写在每组表头。
- **MNW/DIV2K**：只读既有 q95 测量，单独报告四个较新生成器组；不与 GenImage
  合并，不进入训练或阈值拟合。
- **GPU**：只运行 PROBE/SPAI，不加载 Qwen；分进程顺序执行，记录显存/cgroup。

**2026-11-05 全局线结果**：PROBE/SPAI 均完成 dev 6,299 与 val 1,350；在
`dev_no_known_use` 上 PROBE AUROC 0.972–1.000、BA 0.904–0.966，SPAI 0.341–0.979、
BA 0.397–0.766；验证集方向一致。SPAI 在 BigGAN 的 AUROC 仅 0.341（dev）/0.367
（val），低于随机；错误重叠中 PROBE-only 远多于 SPAI-only。**全局线保留 PROBE，
SPAI 不接入**。报告：`docs/development/GENIMAGE_GLOBAL_COMPARISON_20261105.md`。

### 11.5 局部线：TruFor 与 IML-ViT

- **16 张对照面板**：从已完成的 16 张 TruFor 结果生成“原图 / GT mask / map / conf”
  四联图，逐张检查欠覆盖与真图误报；不据此选专家。
- **固定 AutoSplice q95 dev 子集**：采用 100 个 base、220 个输入：
  - 30 个 authentic-only base（30 Real）；
  - 35 个 1 变体 base（35 Real + 35 Fake）；
  - 20 个 2 变体 base（20 Real + 40 Fake）；
  - 15 个 3 变体 base（15 Real + 45 Fake）；
  - 合计 Real 100、Fake 120；按 mask area 三分位分层，种子固定，先写 manifest
    再跑；保留源/q95/mask/caption 哈希和 shared-mask 标记。
- **TruFor 扩展**：在固定子集上跑 CPU（当前 CPU 小批约 0.9 s/张），报告逐图与
  按源聚合的 IoU/F1/precision/recall、真实图异常面积/误报、图像级 score（TruFor
  有 score）、失败、耗时；同源多变体按 base 聚合，不把变体当独立源。
- **IML-ViT**：2026-11-05 已完成。代码固定在官方 commit，官方 checkpoint 已上传并通过
  strict load；用同一 220 输入与 TruFor 对照，预处理/padding/归一化/map 尺寸还原逐项
  核实；IML-ViT 无图像级 score，不补造。结果见下方完成结果与
  `docs/development/IML_VIT_VERIFICATION_20261104.md`。
- **Agent 边界**：定位专家未定前，不改 Agent 的区域观察、证据回传、结案流程；
  不启动 SFT/训练。

**2026-11-05 完成结果（GPU）**：

- TruFor 220 输入冷跑 107.67 s，0.489 s/张；forged variant IoU **0.537**、
  F1 **0.645**、recall **0.570**，real high-area 0.062、68/100 源 >1%；
  source score AUROC **0.878 [0.824, 0.925]**。
- IML-ViT 官方 checkpoint（`9fa9ae88…`，367,195,954 B，strict load）220 输入
  23.64 s，0.107 s/张；IoU **0.161**、F1 **0.239**、recall **0.176**、
  precision 0.770，real high-area 0.047、58/100 源 >1%；**无图像级 score**。
- 70 个 forged base 中，TruFor 的 source IoU 更高 61 个，IML 更高 9 个；
  Δ(TruFor−IML) 均值 0.363。16 张目视对照显示 IML 集中在边缘/局部高响应。
- **初步定位专家：TruFor**；IML-ViT 不作为当前候选。仍受单子集、shared mask、
  无未见 test 限制；**不改 Agent**。对照报告：
  `docs/development/LOCALIZATION_COMPARISON_20261105.md`。

### 11.6 产物与验收

- `sft_data/g8_audit/genimage_usage_history_20261102.json`（逐源 flags/roles/证据/
  双哈希）与 `.md` 摘要；`dataset/GenImage_q95/eval_dev_manifest_20261102.json`。
- `sft_data/g8_external_eval/genimage_dev_20261102/{scores.jsonl,report.json,report.md}`；
  `sft_data/g8_external_eval/mnw_q95_existing_20261102.json`。
- `sft_data/g8_localization/autosplice_dev_subset_20261102.json` 与 TruFor
  `report.json`/面板；IML-ViT 核查记录。
- 测试：审计不变量、manifest 同源/分区/哈希、TruFor 几何、PROBE/SPAI 报告口径；
  core 测试不回归。所有新脚本先 dry-run/小批，CPU 检查通过后再 GPU。

### 11.7 2026-11-04 无卡模式继续（CPU-only）

当前实例回到 **2 GiB cgroup、GPU 不可见**，按 `agent.md` §3.2 不加载任何模型权重。
本轮只推进可在 CPU 完成、且不依赖模型前向的工作：

1. 固化 AutoSplice q95 dev 定位子集（100 base / 220 输入，30 authentic-only +
   35 单变体 + 20 双变体 + 15 三变体；mask 面积三分位分层；先 manifest 后运行）；
2. 完善 16 张 TruFor 面板的定量/目视记录，并准备扩大的 TruFor 评测脚本；
   不在 2 GiB 下重跑 TruFor；
3. 读取并核对 IML-ViT 官方代码（若网络可得），记录 commit/预处理/输出语义；
   权重不可得则明确 blocker；
4. 从既有 MNW/DIV2K q95 分数生成单独报告；不重跑、不混入 GenImage；
5. 提交本轮审计、面板、子集和脚本；SPAI 全量/TruFor 扩展等待 GPU 或更大 cgroup。

**边界**：不启动 GPU、不加载 Qwen、不跑 SPAI/TruFor 前向、不碰 test、不改 Agent/SFT。

**完成情况（2026-11-04，CPU-only）**：

- 使用历史审计与 dev/val manifest 已落盘；新 test 复核为 train 1,258 / val 37 /
  test 42 / holdout 13，确认没有可靠未见测试，test 继续隔离。
- AutoSplice q95 dev 子集已固定：100 base / 220 输入，q95/源图/mask 哈希逐项核对
  通过（220/220/190），未跑模型。
- TruFor 16 张四联图与逐张指标已完成，面板文档见
  `docs/development/TRUFOR_PANEL_FINDINGS_20261102.md`；当前 2 GiB cgroup 不重跑。
- IML-ViT 代码已按固定 commit 到位并完成 import/预处理/输出语义核实；官方权重
  Google Drive 超时、Baidu 需登录、HF 镜像无权重，**权重 blocker 保留**，未使用
  非官方 checkpoint。
- MNW/DIV2K q95 既有测量已单独成报，不混入 GenImage、不重跑、不拟合阈值。
- PROBE 全量 GenImage dev 已在 2026-11-02 完成（6,299/6,299）；SPAI 全量仍需 GPU。

- 扩大的 TruFor 评测脚本 `scripts/trufor_autosplice_eval.py` 已准备：按 32 张分块、
  逐图/按源聚合、失败列表、计时和资源；当前 2 GiB cgroup 不运行，待环境恢复。

**GPU/内存恢复后的固定命令（未执行）**：

```bash
# SPAI 全量 dev；PROBE 结果已在同一 scores.jsonl
NO_ALBUMENTATIONS_UPDATE=1 FORENSIC_ALLOW_GPU=1 \
python scripts/g8_genimage_eval.py --experts spai --device cuda --resume \
  --out sft_data/g8_external_eval/genimage_dev_20261102
python scripts/g8_genimage_eval.py --report-only --experts probe,spai \
  --out sft_data/g8_external_eval/genimage_dev_20261102

# 扩大 TruFor；固定子集 220 输入
NO_ALBUMENTATIONS_UPDATE=1 python scripts/trufor_autosplice_eval.py \
  --device cuda --batch-size 32

# IML-ViT 权重已到位；以下命令仅在需要复算时使用
```

**2026-11-05 更新**：GPU 已开启，SPAI dev/val、TruFor 220、IML-ViT 220 均已完成，
结果见 §11.4/§11.5；§11.7 的“等待 GPU”条件已解除。测试集仍未使用，Agent 未改。

## 12. 联合任务与 PROBE+TruFor 最小闭环（2026-11-07）

用户要求把“整图生成判断”和“局部篡改判断”分开表达，并把一个全局专家（PROBE）和
一个局部专家（TruFor）接入同一条真实调用流程；同时修三项与新数据直接相关的已知问题，
再做约 24–32 会话人工验收。**本轮不启动 SFT，不训练，不改写旧 trace。**

### 12.1 联合结案字段（新增，保持旧字段兼容）

`<verdict>` JSON 增加：

- `whole_image_generation`: `Real` / `AI-generated` / `Uncertain`
- `local_manipulation`: `Tampered` / `Not tampered` / `Uncertain` / `Not applicable`
- `suspicious_regions`: `[{"bbox": [ymin,xmin,ymax,xmax], "reason": "...", "evidence": ["E-..."]}]`
  （bbox 为原图 `[0,1000]` 归一化坐标；没有局部怀疑时为空数组）
- 保留 `verdict`（总体 Real/Fake/Uncertain，供旧账本/停止策略兼容）、`confidence`、
  `primary_evidence`、`report`。
- 语义：总体 `verdict` 是 **MLLM 对整图生成判断、局部编辑判断及其证据的综合输出**，
  控制器不做机械推导，也不把“局部 Uncertain”自动推成总体 Uncertain。
  `Not tampered` 表示本次检查未发现足以支持局部篡改的证据，不等于证明未篡改；
  `Not applicable` 只用于整图 `AI-generated`（局部问题不适用）。
  两个维度分别保留，不能用一个分数互相覆盖；分项结论、证据和总体标签都原样记录，
  供人工审核与对照实验判断。

控制器原样保留模型写出的合法新字段与 `primary_evidence`；转换器同样保留，不重建、
不补写。工作台分别展示两个维度、可疑区域、map/conf 和停止/调用记录。

### 12.2 双专家闭环

- 新增可选工具策略 `probe+trufor`（不改默认 `probe/npr/univfd` 的历史行为）。
- PROBE 回传原始分数、方向、适用范围；TruFor 回传检测 score、`anomaly_map`、
  `confidence_map`（原图坐标）和局部候选区域；TruFor 的 score **不是**整图
  AI-generation 分数，不能用于整图判断。
- MLLM 先写可见观察，可提怀疑框，再自主调用；每次调用后真实 token + 图回灌；
  由模型决定继续或结案；控制器记录请求/执行/重复/失败/停止原因。
- 更新 `visual_artifacts` 旧契约：产物图进入 Qwen 图片输入，作为局部定位证据；
  仍明确 map/conf 不是校准概率。验证消息构建/处理器确实收到图 token。

### 12.3 三项已知问题

1. **首轮视觉描述**：保留 `observation`/`Visual Observation`，区分“看见的”与
   “怀疑的”；不把模板句当观察。
2. **转换器保留合法最终回答**：`report`、`primary_evidence` 及联合字段原样进入
   监督文本；补 A5 的回归测试。缺失字段不代写。
3. **工作台**：展示原始对话、每轮实际投送图片（含 map/conf 缩略图）、调用日志、
   联合结案字段、可疑区域和明确停止原因。

实现状态（2026-11-07）：三项均已落到代码与回归测试；TruFor 的 region + anomaly map
+ confidence map 三张图同时进入 Qwen 图片输入（`MAX_REGION_IMAGES_PER_TURN=3`，
真实调用的 `input_stats.pil_images_attached=4`：原图 + 三张产物）；无 bbox 的
`<call_x></call_x>` 不再被格式校验误判。`core` 回归 **770 passed, 1 skipped**。
人工验收仍在进行，不能据此声称验收通过。

### 12.4 人工验收批次

固定 **24** 个会话（用户要求 24–32）：8 Real（其中 4 条 AutoSplice 真图为 TruFor
高响应误报案例）、8 整图生成（GenImage 八个生成器各一）、8 局部篡改（AutoSplice
q95，含同源多变体）；只用 dev/val，不碰 test。24 条中已内嵌 4 条
`trufor_real_high_response` 弱/易误报案例，未再单独增加第 28 条。
用 `probe+trufor`、Qwen3-VL 贪心、joint prompt；生成 trace 与审核页，**由人审核**
模型是否理解工具、是否追加另一工具、是否修正初始怀疑、解释是否忠实。
本轮最多生成候选会话与待审页面，不把自动检查冒充人工验收。
产物目录：`sft_data/g8_acceptance/dual_20261107/`（`index.html`、`records.json`、
逐会话页、`traces/`、`REVIEW_STATUS.md`、`REVIEW_GUIDE.md`、`SUMMARY.md`）。

**2026-11-07 批次结果（描述统计，不是验收结论）**：24/24 会话完成，
`model_concluded` 24/24；全部会话调用两个专家（2 calls）。23/24 会话的 TruFor 轮
实际投送 4 张图（原图 + region + anomaly_map + confidence_map）；1 例 1024 输入
TruFor 子进程失败（`failed_tool_calls` 有记录），模型按缺失测量处理。
10 个可疑区域中 3 个 bbox 覆盖全图。该批生成时仍使用旧的机械联合规则，
`SUMMARY.md` 中的 `joint_overall_mismatch` 是**旧规则对照统计**；2026-11-08
已取消机械推导，原 24 条不重生成，作为对照保留。自动统计见 `SUMMARY.md`；
人工验收仍未开始，不能据此声称通过。

### 12.5 验收后（暂不执行）

人工验收通过后，再在相同输入上比较单专家、固定双专家、MLLM 自主调用；评价任务结果、
调用成本和解释质量，再决定 SFT 轨迹。当前不启动调用策略对照或 SFT。

### 12.6 产物与边界

- `utils/joint_verdict.py` + tests；prompt/controller/converter/workbench changes + tests；
- `scripts/g8_dual_acceptance.py`、固定 manifest、24 条 trace、审核页；
- 新字段兼容旧批次：旧样本没有联合字段时展示为“未记录”，不推断。

### 12.7 2026-11-08 证据包与联合规则修订（本轮）

用户要求先落实代码与文档，完成 CPU 检查及真实案例回归；GPU 暂未开启，原 24 条
`dual_20261107` 保留为对照，**真实模型复验另写新批次**。

- **联合规则**：删除 `overall_from_dimensions` / `joint_overall_mismatch` 的机械推导；
  `verdict` 采用 MLLM 综合输出，分项判断和证据原样记录。`Not tampered` 定义为
  “本次检查未发现足以支持局部篡改的证据”，不是证明未篡改；`Not applicable` 仍只用于
  整图 AI-generated。
- **Uncertain**：提示词要求说明哪一问不确定、证据限制（失败/缺失、适用性、低可靠性、
  图文不对应）和缺少的信息；不许用“无法证明未篡改”笼统弃权，也不许把缺失测量写成
  Not tampered。
- **五分档**：`score.raw_band` 为 `[0,0.2) 低 / [0.2,0.4) 较低 / [0.4,0.6) 中间区间 /
  [0.6,0.8) 较高 / [0.8,1] 高`；仅帮助阅读，不映射标签/confidence，不表示跨专家同强度。
- **PROBE**：token/提示词改为“AI 生成类预测概率（官方阈值 0.5，未在本项目目标数据上
  校准）”；移除无条件 “Strongest available evidence”，保留 `measured_performance`
  （C 组 AUROC 0.986）及适用范围；图像级分类不定位区域。
- **TruFor 证据图**：标题和固定 JET 色条放在 content_box 之外；异常图蓝=低/红=高响应，
  可靠性图蓝=低/红=高可靠；token 记录 `content_box`/`canvas_size`，要求 MLLM 对照同一
  content 坐标解释位置、可靠性和结论。
- **坐标/框**：统一原图 `[ymin,xmin,ymax,xmax]`、`[0,1000]`；全图框标为
  `scope=global_range`，不表述为完成局部定位；新增原图/异常图预测框 overlay
  （`utils/review_overlays.py`、`scripts/render_dual_prediction_overlays.py`）。
- **证据检查**：补充“局部篡改检测器/局部编辑检测”等称谓，TruFor token 记录阈值 0.5；
  用原 24 条中的 5 个真实误纠正做回归（`tests/test_evidence_ledger.py`）。
- **失败/显存**：失败仍记录 `failed_tool_calls`；失败提示要求 MLLM 说明缺失测量的影响。
  显存优化本轮暂缓。
- **confidence**：针对最终总体结论，依据证据质量、专家适用性和未解决问题；报告必须
  说明依据，避免机械 0.95。
- **调用自主**：提示词明确调用顺序由模型决定，有局部怀疑可先调 TruFor；状态提示删除
  “必须先调 TruFor”，不再固定 PROBE→TruFor→结案。

**本轮验证（2026-11-08）**：`core` **770 passed, 1 skipped, 845 deselected**；
5 条原 batch 真实误纠正回归 5/5 通过；overlay 测试 4 passed；
控制批次的预测框核验材料在
`sft_data/g8_acceptance/dual_20261107_prediction_overlays_20261108/`。
未进行真实模型复验；GPU 开启后写入新批次。

### 12.8 2026-11-08 相同 24 输入的新批次与扩样决策

- **批次**：`sft_data/g8_acceptance/dual_20261108/`，manifest 与 `dual_20261107`
  完全相同（24 输入），Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合模式
  prompt digest `03d6ce133896171d`（无工具默认提示词的测试哈希仍为
  `5ccac6727c9c216f`）；wall **732.3 s**；状态 **pending human review**。产物含
  `records.json`、traces、`review_overlays`、`batch_meta.json`、`comparison/`。
- **自动统计（描述性，非验收）**：

  | 指标 | `dual_20261107` | `dual_20261108` | Δ |
  | --- | ---: | ---: | ---: |
  | 整图判断完全正确 | 16 | 11 | −5 |
  | 局部判断完全正确 | 6 | 7 | +1 |
  | 两维都正确 | 2 | 3 | +1 |
  | 局部误报（真图/不适用→Tampered） | 2 | 3 | +1 |
  | expert call = 2 的会话 | 23 | 9 | −14 |
  | TruFor 先调用 | 0 | 16 | +16 |
  | 明确“图未提供”误读 | 1 | 0 | −1 |
  | “map 没给坐标/可靠性”抱怨 | 4 | 0 | −4 |
  | 强跨任务相互验证（排除否定句） | 1 | 1 | 0 |
  | 弱“方向/结果一致”措辞 | 9 | 3 | −6 |
  | 总体 Uncertain | 4 | 10 | +6 |
  | 笼统 Uncertain | 0 | 0 | 0 |
  | 框文不一致自动候选 | 1 | 0 | −1 |
  | 文字提高响应/异常区但无框 | 4 | 5 | +1 |
  | 全图 bbox | 3 | 3 | 0 |
  | confidence = 0.95 | 17 | 10 | −7 |
  | confidence ≥ 0.9 | 18 | 10 | −8 |
  | confidence mean / stdev | 0.9096 / 0.0768 | 0.8104 / 0.1683 | −0.0992 / +0.0915 |

- **人工复核要点**：
  1. **图片误读**：自动命中 1→0；旧批另外 4 条是“map 没给具体坐标/可靠性标注”
     的抱怨，不是未投送。新批没有此类抱怨，TruFor 图的标题/色条/同坐标说明看起来
     被读到。原自动口径 5→0 夸大了改善，已改为只统计明确称图未提供的句子。
  2. **跨任务相互验证**：排除否定句后 **1→1**，仍是同一 `39890_1` 写“相互支持”。
     `SD14` 的“无需交叉验证”、`72399_2` 的“不互相验证”是正确表述；`ADM` 的
     “高度吻合”是视觉观察与 map 的对照，不是跨专家。原自动 1→4 是正则误报，
     不能据此说相互验证变多。
  3. **框文**：自动候选 1→0，但全图 bbox 3→3；`ADM`/`SD14` 仍用
     `[0,0,1000,1000]` 配局部原因；`ADM` 旧框在左上而文字说“下部”，新框改成全图。
     这是“把全图当局部定位”的残留，不是框文不一致减少。另有 5 条“文字提高响应/
     异常区但无框”（旧 4），需人工对照 overlay。
  4. **笼统弃权**：新批 10 条 Uncertain 都写了缺失的测量（多数是“未调用 PROBE”），
     没有旧式“无法证明未篡改”空话；但这不是优点，因为很多缺失是本可调用而未调用。
  5. **confidence**：0.95 17→10、≥0.9 18→10，mean 0.9096→0.8104，stdev
     0.0768→0.1683，分布不再整齐；但仍有 10 条 0.95，其中 `ADM` 只调 TruFor
     却给整图 AI-generated + 0.95，说明 confidence 仍未完全跟证据覆盖走。
- **主要回归/根因**：整图正确 16→11。5 条由正确转为错误的会话（`58610`、
  `BigGAN`、`Midjourney`、`VQDM`、`41187_0`）全部只调用 TruFor（`Midjourney`
  是 TruFor 失败后未再调 PROBE）；模型在 reasoning 中明确写“PROBE 未调用，
  无法判断”，却直接结案 Uncertain。全批 14 条只调一个专家、1 条无有效测量
  （TruFor 失败）；总体 Uncertain 4→10；call2 23→9；TruFor-first 0→16。
  调用顺序自主本身不是问题，问题是**停在单专家**。
- **其他**：局部正确 6→7，但局部误报 2→3：`339e8fae` 真图的高 TruFor 响应被判
  Tampered；`ADM`/`SD14` 整图 AI-generated 被局部判 Tampered。
  `local_without_trufor` 仍 0；`joint_verdict_issues` 仍 0。
- **协议残留**：20/24 会话在 `<planning>` 的 Expert Target & Hypothesis 里写了
  `<call_x>`；提示词说这会拒绝整轮，但解析器实际执行 `</planning>` 后的外层标签，
  `protocol_violations` 仍为 0。执行未坏，但提示词与行为不一致，SFT 前需修。
- **决策**：**暂不扩到新源图**。先用 `index.html` 人工验收这 24 条（重点：单专家
  停结、AI 生成图的局部 Tampered、全图框、`39890_1` 相互支持、5 条整图回归）；
  再按验收结论做一次针对性提示词/执行策略修订（不引入总体机械推导），用同一 24
  输入重跑新批次；通过后才考虑扩样。SFT 继续不启动。
- **验证**：`core` **770 passed, 1 skipped, 845 deselected**；comparison 脚本已改为
  排除否定句、视觉相似和坐标抱怨，避免把“无需交叉验证”计成相互验证。

### 12.9 2026-11-08 结案前补测检查（单专家停结修复）

**先检查到的实际逻辑**：

- 提示词 `PROMPT_TAIL_RULES` 第 1 条原为“Call at most one more expert than you
  need”，第 5 条原为“Conclude once the measurements you called for have arrived”；
  两句都把“已经调用的测量”当成结案边界，没有要求检查尚未调用的工具。
- `JOINT_GUIDANCE` 允许先调 TruFor，再“决定是否需要 PROBE”，但没有结案前检查；
  “honest Uncertain”条款没有限定“先完成可行调查”。
- `_state_note` 只列已执行专家和“尚可调用”，结尾是“请基于上面已给出的结论继续，
  或直接给出结案”；失败工具仍混在“尚可调用”里，没有把整图/局部两个问题的测量状态
  对称列出。
- 失败提示原为“再决定改用其他工具还是如实给出 Uncertain”；不可用提示原为
  “请从可用工具中选择，或直接给出结论”，都容易促成提前结束。
- 控制器 v3 只要候选 `verdict` 合法且 report 非空就接受（`HaltingPolicyV3` 的
  `MODEL_CONCLUDED`）；证据账本只纠正伪造/数值问题，不检查“未调用可用专家”。

**本轮修改**：

1. **提示词**：`mllm/message_builder.py` 规则 1 改为结案前检查（哪些问题已测量、
   哪些未解决、哪些工具未尝试；若未解决问题影响结论且工具适用、预算允许，先补测；
   单专家结案必须解释为什么第二个测量不会实质改变结论）。规则 5 改为
   “`Uncertain` 不是默认；完成可行调查后仍不确定才弃权；不得把‘未调用 X’当作
   X 仍可调用时的弃权理由”；保留“honest Uncertain 优于自信的错误”，但加上前置条件。
   `JOINT_GUIDANCE` 增加两个问题的对称结案检查和失败缺口处理；规则 4 增加
   “另一可用工具仍可测量时先调用”。
2. **状态提示**：`_state_note` 对称显示“整图生成（PROBE）/局部编辑（TruFor）”
   的已测量/尚未测量/执行失败状态；`尚可调用（尚未尝试）` 与
   `已尝试但失败` 分开列出；删除“继续或直接结案”，改为按未解决问题选择补测或
   说明无法继续的原因。失败分支在失败提示之后也追加同一状态提示。
3. **失败/重复/不可用提示**：失败时要求先检查其他工具能否回答同一问题或另一问题；
   不可用/重复/去重提示不再给“直接结案”的出口；强制结案提示要求说明“经过当前
   可行调查后”仍缺什么、为什么无法继续。
4. **控制器记录**：新增 `failed_sources`（执行失败）与 `untried_experts`
   （从未尝试）分离；计数器新增 `untried_experts`、`failed_experts`、
   `preclose_checks`、`abstention_cited_untried_expert`。接受/拒绝标签仍由模型
   原文决定；控制器不强制两个专家、不按分数/条数/分项标签改判。
5. **一次结案前反馈**（仅 v3，`state_machine/controller.py::_closing_gap`）：
   - 触发：候选 `verdict == "Uncertain"`；至少一个 served 专家既未成功测量也未失败；
     结案文本在专家名附近出现“未调用/未测量/未执行/未评估/缺少”等缺失措辞；
     未被“无需/不必要/不适用”等理由否定；模型轮和工具调用仍在预算内；每会话一次。
   - 动作：注入一条系统提示，要求补测或说明为什么补测不会实质改变结论；不执行调用、
     不修改标签、不强制继续。若模型补测，记录 `after_check="called"`；若仍结案，
     记录 `after_check="concluded_without_new_measurement"`，并在
     `abstention_cited_untried_expert` 中留下“弃权仍引用未尝试专家”的审计项。
   - 误触发风险：模型可能在列举限制时提到未调用专家，但已有其他充分理由；此时反馈
     只多花一轮并要求说明，不拦截结案。正因如此，触发限定为“明确把未调用工具写成
     缺口”且“该工具仍可调用”，而不是所有单专家结案。
6. **回归依据**：`tests/test_dual_expert_loop.py` 直接读取
   `sft_data/g8_acceptance/dual_20261108/records.json` 的真实报告，覆盖
   `BigGAN`、`VQDM`、`58610`、`41187_0`（TruFor 已测、PROBE 未测）和
   `Midjourney`（TruFor 失败、PROBE 未测）；另测“有正当理由的单专家结案不触发”、
   “反馈后补测”“反馈后仍结案但记录审计项”“失败与未尝试分开显示”。

**验证**：默认提示词哈希 `6e3b8b8273e3034c`；`probe+trufor` 联合模式提示词哈希
`f1b2309a9dbd7dfa`；`core` **775 passed, 1 skipped, 845 deselected**。`dual_20261108`
是旧提示词产物，不能用它判断本轮效果；需用同一 24 输入重跑新批次后再比较。SFT
继续不启动。

### 12.10 2026-11-08 结案前检查复验批次（dual_20261108_closing）

- **批次**：`sft_data/g8_acceptance/dual_20261108_closing/`；同一 24 输入；
  Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合模式 prompt digest
  `f1b2309a9dbd7dfa`；wall **847.1 s**；状态 **pending human review**。产物含
  `comparison_vs_dual_20261108/`、`comparison_vs_control/`、`review_overlays/`、
  `SUMMARY.md`、`REVIEW_GUIDE.md`。
- **相对上一批 `dual_20261108`（旧规则）的自动统计**：整图正确 **11→16**、
  局部正确 **7→12**、两维 **3→7**、call2 **9→18**、总体 Uncertain **10→1**；
  但 confidence=0.95 **10→18**、局部误报 **3→5**、`joint_verdict_issues` **0→1**；
  仍有 5 条只调一个专家，3 次结案前检查全部在反馈后补测。
- **相对原始控制 `dual_20261107`**：整图正确 16→16、局部 6→12、两维 2→7、
  call2 23→18、总体 Uncertain 4→1、confidence=0.95 17→18、局部误报 2→5。
- **原始五个停结案例**：
  - `BigGAN`：Uncertain/Uncertain 0.6 → AI-generated/Uncertain 0.95；只调 PROBE；
  - `VQDM`：Uncertain/Uncertain 0.3 → AI-generated/Not tampered 0.95；TruFor→PROBE；
  - `58610`：Uncertain/Uncertain 0.5 → Real/Tampered 0.95；TruFor→PROBE；
  - `Midjourney`：Uncertain/Uncertain 0.8 → AI-generated/Uncertain 0.95；TruFor 失败后调 PROBE；
  - `41187_0`：Uncertain/Tampered 0.7 → Real/Tampered 0.95；TruFor→PROBE。
  精确的“PROBE 未调用所以 Uncertain”模式消失（`abstention_cited_untried_expert=0`），
  但 BigGAN 仍是单专家定论，局部问题未测。
- **结案前检查**：只触发 3 次（`ADM`、`SD15`、`72399_2`），3/3 在反馈后补测；
  未出现“反馈后仍以未尝试专家为由结案”。触发条件没有误伤这 3 条之外的会话。
- **新暴露/未解决问题**：
  1. **confidence 又变机械**：18 条 0.95，其中 13 条至少一维错误；报告依据不足以
     支撑如此高的把握。
  2. **局部误报 3→5**：`51136`、`53059`、`58610` 把真实图的高 TruFor 响应当篡改；
     `ADM`/`SD14` 仍把 AI 生成图的局部判 Tampered。
  3. **单专家定论**：5 条仍有未尝试专家（`339e8fae`、`35b3b70e`、`42165`、
     `BigGAN`、`39890_0`）；其中 `35b3b70e` 在无 TruFor 测量时写 local
     `Not tampered`，`joint_verdict_issues=1`。
  4. **跨任务措辞**：`58610`/`SD14`/`57501` 写“相互支持”；`39890_0` 用 TruFor
     局部证据推出整图 AI-generated。
  5. **框**：全图 bbox 仍 3 条（`SD14`、`42005_0`、`42005_2`）；`ADM` 的 bbox
     在左上而文字说“下方”。
- **结论/决策**：结案前检查解决了“明确以未调用专家为由 Uncertain”的直接症状，
  但没有解决“单专家直接定论”和“confidence 过高”；本批**不作为验收通过**，
  不扩新源图、不训练。下一轮先人工审阅，再针对性处理：单专家定论必须补测或给出
  充分理由；局部 Tampered/Not tampered 缺 TruFor 时进入缺陷纠正/拒收；TruFor 高
  响应不等于篡改；confidence 不得机械 0.95。

### 12.11 2026-11-08 三图同位置对照、坐标核验与证据覆盖检查

**顺序**：先统一坐标/图像布局，再做三图同位置展示，最后补充分项证据覆盖检查。

1. **统一坐标与布局**：
   - `TruForExpert.render_region_artifacts()` 用同一次 `analyze()` 保存的 `map`/`conf`
     生成三张同内容区域、同内容尺寸的面板：原图裁剪、异常图裁剪、可靠性图裁剪；
     若模型没有给 bbox，则从**已有异常图峰值**自动取一个局部 inspection crop
     （`region_source=anomaly_peak`，不是第二次测量、不是预测框）；没有 map 时才
     回退全图（`full_frame`）。全图 inspection view 不向模型暴露 bbox 字段，
     避免模型把 `[0,0,1000,1000]` 抄成局部框；
     标题/图例/色条在内容区外。map/conf 若与源图尺寸不同，先 resize 到源图再裁剪，
     并把 `region_pixels`、`region_normalized_1000`、`source_size`、`map_size`、
     `crop_size`、`scale_map_to_source` 写入 `model_image_layout`。bbox 边缘按源图宽高归一化，
     像素中心（异常峰值）才用宽高-1；全图归一化必须正好是 [0,0,1000,1000]。不重复运行 TruFor。
   - 控制器把三张裁剪图作为模型投递图；完整 map/conf 仍保存在 `artifact_layout`
     供审核叠加图使用。`utils/review_overlays.py` 的异常图叠加优先使用完整 map，
     避免把原图归一化框画到裁剪图上。
   - 模型可见 `map_coordinates` 只保留 `space`、`bbox_format`、`bbox_units=
     normalized_0_1000` 和“像素尺寸不是 bbox”的说明；删除 `image_size` 像素值。
     TruFor 的 `reading`/图片 footer 不再写 `imgsize`/像素裁剪尺寸，避免
     `41187` 的 `[0,0,341,256]` 式照抄。
   - `model_visible.artifact_layout` 只给标题/颜色/归一化 inspection region；
     不暴露 pixel content_box/canvas size。图片 footer 只写“same original-image
     crop；三图同尺寸”，不写像素数。
2. **三图同位置呈现/提示词**：
   - 提示词要求按同一区域分别说明（a）原图里是什么、（b）异常响应如何、
     （c）可靠性如何、（d）组合对结论的贡献；禁止把可靠性图背景红色套到物体上；
     禁止从异常图断言具体编辑过程（如“后期添加文字”）。
   - `JOINT_GUIDANCE`、`PROMPT_TAIL_BASE` 规则 6、`JOINT_RULE_10` 同步更新；
     最终预测框叠加图仍是回答后的审核产物，不进入模型当前轮。
3. **坐标核验**：
   - 新增 `utils/bbox_review.py::review_flags`：只标记、不改写模型框。标记
     `global_range`、`pixel_dimension_bbox`（bbox 恰好等于原图宽高）、
     `anomaly_peak_outside_bbox`（用 `map_stats.anomaly_peak_normalized_1000`）、
     `location_text_mismatch`（如 ADM “下方”却框在左上）。
   - 控制器把标记写入 `suspicious_region_review_flags`；runner/工作台展示；
     原始 bbox/reason 原样保留，供 overlay 人工核对。
4. **分项证据覆盖**：
   - 新增 `utils/coverage.py`：确定 `whole_image_generation` 必须有 PROBE 测量；
     确定 `local_manipulation` 必须有 TruFor 测量；`Uncertain` 各维始终合法，
     因此“TruFor 局部证据支持总体 Fake + whole Uncertain”仍可结案。
   - 跨任务“相互支持/相互验证”措辞（排除否定句）记为 wording issue；
     “后期添加/合成/抠图”等具体编辑过程记为 actionable wording（否定句除外）。
   - 控制器在结案前做一次覆盖纠正：只对 actionable issues 触发，要求模型补测或
     修正分项/措辞；不执行调用、不改标签。`coverage_check` 保存 status、原有
     issues、反馈、原回答、重答、remaining issues；重答后仍失败则写入
     `joint_verdict_issues`，`final_v2.validate_sample` 拒绝该类样本。
5. **真实冒烟（2 会话）**：真实 TruFor 三面板 content_box 一致，`model_image_layout`
   记录 `[0,0,1000,1000]`、源图/地图/裁剪尺寸和缩放；`map_stats` 含归一化异常峰值；
   模型可见 reading 无 `imgsize`，每轮投送 3 张同区域面板。冒烟中发现并修复：
   ①全图 bbox 归一化误用 size-1，曾得 `[0,0,1003,1002]`；②`stats` 嵌套使
   `map_stats` 为空；③“两者结果一致，但不构成相互验证”被误判为相互验证，
   已改为按短句上下文识别否定。
6. **验证**：新增 `tests/test_bbox_review.py`、`tests/test_coverage.py`、
   三图 transform/覆盖纠正测试；真实 `dual_20261108_closing` 的
   `35b3b70e`（无 TruFor 却 Not tampered）和 `39890_0`（无 PROBE 却 AI-generated）
   作为覆盖回归。默认提示词哈希 `3c885349fbea05e2`，联合模式 `d179aa70a1f4cf91`；
   `core` **795 passed, 1 skipped, 846 deselected**。
   `dual_20261108_closing` 是这些改动前的批次，需再跑同一 24 输入验证。

### 12.12 2026-11-08 anomaly-peak 复验批次（dual_20261108_peakcrop）

- **批次**：`sft_data/g8_acceptance/dual_20261108_peakcrop/`；同一 24 输入；
  联合模式 prompt digest `d179aa70a1f4cf91`；wall ~1030 s；状态 pending human review。
  前置中间批次 `dual_20261108_triptych_coverage` 已移到仓库外
  `/root/autodl-tmp/dual_20261108_triptych_coverage_prefix_20261108`：该批无 bbox 时给
  全图视图，11 条会话把 `[0,0,1000,1000]` 抄进 `suspicious_regions`，仅作回归证据。
- **相对中间批次**：全图 bbox **11→0**，框核验标记会话 **11→1**，局部误报 **5→2**，
  `joint_verdict_issues` **2→0**，覆盖检查失败 **2→0**；整图正确 16→16、局部 11→11、
  两维 8→8；总体 Uncertain 1→3，结案前检查 3→6，强相互验证 1→1（排除否定句后）。
- **相对 `dual_20261108_closing`**：整图 16→16、局部 12→11、两维 7→8、局部误报 5→2、
  joint issues 1→0、局部缺 TruFor 1→0、未尝试专家 5→2、call2 18→21、
  全图 bbox 3→0、强相互验证 3→1、confidence=0.95 18→17、mean 0.9296→0.9246、
  stdev 0.0593→0.0756。
- **覆盖纠正**：4 条触发，0 条最终失败：
  - `35b3b70e`：无 TruFor 时 local `Not tampered` 不再出现，最终 Real/Not tampered；
  - `39890_0/1`：初始无 PROBE 的整图 AI-generated 被纠正为 `whole=Uncertain`，
    保留 local Tampered 与总体 Fake；
  - `ADM`：初始无 PROBE 的整图 AI-generated 被纠正，补测后 both measured；
  - `41187_0`：跨任务“相互支持”措辞被纠正。
- **剩余问题**：①confidence 仍 17 条 0.95；②局部误报 2 条：`51136`（真实图，
  PROBE/TruFor 双高）和 `ADM`（AI 生成图的局部 N/A→Tampered）；③`51136` local Tampered
  但没有局部框（`text_region_without_box`）；④`ADM` 框文位置标记 1 条；
  ⑤本批仍有一条强相互验证措辞（ADM），因为批次生成早于“否定句按短句作用域”修复，
  下一次同输入重跑应确认被纠正；⑥整体 Uncertain 1→3，需人工判断是否合理。
- **决策**：**pending human review，不扩新源图、不训练**。三图/坐标/覆盖修复已把
  全图框和证据覆盖问题压下去，但 confidence 与局部假阳性仍需人工验收后处理。

### 12.13 2026-11-08 总体标签语义与 certainty_v1

- **总体 verdict 定义**：统一回答“图像是否存在本项目关注的整图生成或局部内容篡改”。
  - `Real`：综合证据倾向真实拍摄，且本次检查没有发现足以支持目标局部篡改的证据；
  - `Fake`：综合证据认可整图生成或目标局部篡改至少一种；
  - `Uncertain`：证据不足以支持最终取舍，或仍有会影响最终判断的未决矛盾；
  - 目标局部篡改 = 内容添加、删除、替换；普通重编码/缩放本身不直接归入 Fake；
  - 真实拍摄来源可以与后续局部篡改同时存在；PROBE 低分只表示整图生成证据弱，
    不能直接推出总体 Real。
  - `whole_image_generation` / `local_manipulation` / `suspicious_regions` /
    `primary_evidence` 继续分别保存；总体仍由 MLLM 综合，分项 Uncertain 不要求
    总体 Uncertain。结案前检查总体、分项和报告一致。
- **certainty_v1**：新版 v3 用定性 `certainty` 替代数值 `confidence`：
  - Real/Fake：`High` / `Medium` / `Low`；
  - Uncertain：`null`，不再报告“对弃权的把握”；
  - 定义：High=关键证据适用、支持结论、无足以改变结论的未决问题；Medium=有支持但
    仍有误报/局部可靠性/其他解释需要考虑；Low=证据弱、矛盾大、关键测量缺失或
    图文对应不清；
  - 由 MLLM 按证据质量、专家适用性和未决问题给出，不按分数/档位/工具数/公式映射，
    不要求分布均匀；报告用一句话说明主要支持与限制。
- **实现位置**：
  - `utils/certainty.py`：canonical/validation；`VERDICT_SCHEMA="certainty_v1"`；
    数字、缺失、Uncertain 非 null 均报错，不做转换。
  - `state_machine/controller.py`：v3 final_verdict 写 `certainty` +
    `verdict_schema`，不写 `confidence`；invalid/missing 记录到
    `joint_verdict_issues`，不修复；v1/v2 继续写旧 `confidence`。
  - `mllm/message_builder.py`：joint/legacy schema、规则 9、JOINT_GUIDANCE
    写 overall 定义、certainty 定义和结案一致性检查；历史 `BASELINE_SYSTEM_PROMPT`
    保持冻结哈希不变。
  - `utils/final_v2.py`：新样本渲染/校验 `certainty`，旧样本仍走数值 confidence；
    `render_answer` 新样本不输出 confidence；校验区分 missing/illegal/numeric/
    Uncertain-non-null；旧 confidence 不自动转换。
  - `scripts/g8_dual_acceptance.py`、`g8_generate_batch.py`、
    `generate_trajectories_g4.py`、`g7_acceptance.py`：记录 conditional
    `certainty`/`verdict_schema` 或旧 `confidence`。
  - `scripts/g8_review_workstation.py` / `build_review_workstation.py`：新记录显示
    定性 certainty；旧记录继续显示“旧批次 confidence”。
  - `scripts/compare_dual_acceptance.py`：新增 certainty 分布；旧 confidence 统计
    保留并标注“旧”。
- **训练/排序兼容**：
  - `admit_trajectories_g4._confident_error`：有 certainty 时只用 `High` 作为
    自信错误；否则走旧 `confidence >= 0.8`，不再 `None or 0.0`。
  - `audit_sft_correct` / `build_review_workstation` 同理：certainty 用 High，
    旧记录用 confidence 阈值。
  - `check_acceptance_g5` / `qwen_gain_baseline`：遇到 certainty_v1 记录明确报错，
    不把缺失 confidence 当 0.0；这些 G5/G2 指标只对历史数值 confidence 可比。
- **验证**：新增 `tests/test_certainty.py`、controller certainty 测试、final_v2
  新/旧 schema 测试、workbench certainty 显示测试、admission/ranking 兼容测试；
  `tests/test_certainty_real_cases.py` 用真实 `dual_20261108_peakcrop` 覆盖
  41187_0/1、57501_0 的 Real+Tampered 不一致、Midjourney 局部失败和 39890_0/1
  单专家结案。
  `core` **811 passed, 1 skipped, 851 deselected**。提示词哈希：默认
  `0716b8c6595f32f6`，联合模式 `29a02f274f9189da`。
- **边界**：`dual_20261108_peakcrop` 及更早批次保留原 confidence 语义，不重写、
  不自动转换；新版实际模型效果需后续复验。

### 12.14 2026-11-08 certainty_v1 真实模型复验与一致性修订

- **第一轮复验 `dual_20261108_certainty`**（同一 24 输入，联合 prompt digest
  `29a02f274f9189da`，wall 约 17 分钟）：24/24 完成，`confidence` 字段 0 条，
  `verdict_schema=certainty_v1` 24 条；`certainty` 分布 High 14 / Medium 3 /
  Low 0 / null 7。整图正确 14、局部正确 8、两维 5；局部误报 4、
  `joint_verdict_issues` 7、覆盖失败 1、call2 15、总体 Uncertain 7。
  与 `dual_20261108_peakcrop` 相比，整图 16→14、局部 11→8、两维 8→5、
  局部误报 2→4、joint issues 0→7。
- **暴露的问题**：
  1. 7 条 `verdict=Uncertain` 仍写 `certainty=Low/Medium`，控制器按设计只记录
     `certainty must be null ...`，没有静默改值；这是字段语义未落地，不是解析错误。
  2. 5 条（SD14、SD15、Wukong、Midjourney、53059）总体 Uncertain 但整图分项已
     `AI-generated`；其中 SD14/SD15/Wukong/Midjourney 把“局部未测/失败”当作
     总体 Uncertain 的理由，违反“分项 Uncertain 不强制总体 Uncertain”的规则。
  3. `BigGAN` 总体 Real、整图 Uncertain、PROBE 未测量且仍可调用；局部
     Not tampered 被当成“总体 Real”的充分证据。`SD14` 在覆盖纠正后仍保留
     “总体 Uncertain + 整图 AI-generated”，覆盖失败 1 条。
  4. 局部误报 4 条（`339e8fae`、`58610`、`51136`、`53059`）中，多条报告自己
     写“TruFor 高分只是候选/非证明”，却把 local 写成 Tampered；`58610` 的
     “主要支持”甚至是 PROBE 低分支持 Real，与总体 Fake 相反。
  5. `351a8be1`、`Midjourney`、`SD14`、`SD15`、`Wukong` 的 TruFor 子进程未产出
     npz（5/24，peakcrop 为 1/24）；`351a` 在 peakcrop 中本来有有效测量。
     这属于测量噪声，不能把对应维度变化全部归因于提示词。
  6. `41187_0/1` 由 peakcrop 的总体 Real + local Tampered 改为 Fake/Real/Tampered，
     符合新总体定义；`57501` 因异常区非主体改为 local Uncertain，是更保守但
     语义自洽的取舍；`39890_0/1` 的 Fake/whole Uncertain/local Tampered 单专家
     结案仍合法。
- **修订（均在控制器/提示词/校验层，不改旧 trace）**：
  1. **certainty 一次性纠正**：`utils/certainty.py` 新增 `certainty_note`；v3 在
     覆盖纠正之后、账本之前检查 `certainty_issues`，发现缺失/数字/非法值或
     Uncertain 非 null 时发一次仅针对字段的反馈，要求模型保留证据判断、重新输出
     `<verdict>`；控制器记录 `certainty_check.status`（pass /
     pass_after_correction / failed / not_corrected）、`issues`、`feedback`、
     `original_output`、`corrected_output`、`remaining_issues`。不静默改值，
     不把 Low/Medium 转成 null，也不改标签。
  2. **总体一致性纠正**：`overall_uncertain_with_fake_dimension` 从 candidate 改为
     actionable；提示词进一步写成硬性组合：禁止 `verdict=Uncertain` 与
     `whole_image_generation=AI-generated` 或 `local_manipulation=Tampered`
     同时出现，模型必须二选一：总体 Fake，或把该分项降为 Uncertain 并说明未决
     矛盾。新增 `overall_real_with_unmeasured_whole`：总体 Real、PROBE 可用却未测量
     （整图分项写成 Real 或 Uncertain 都算）时，要求补测/给出正向真实证据/
     改总体 Uncertain；PROBE 已失败时不触发（不能再叫它补测）。
  3. **局部候选/适用性一致性**：新增 `local_tampered_candidate_only`。当
     local=Tampered 而模型自己写“仅候选/非证明/未提供明确编辑证据/无法确认
     局部篡改”时，要求说明具体内容变化和同区域响应，或改 local Uncertain；
     若改局部，同时检查总体是否仍为 Fake。该检查只命中“候选/非证明”措辞，
     不按分数档位机械改标签。新增 `not_applicable_without_generated_whole`：
     local=Not applicable 只在 whole=AI-generated 时合法；whole 为 Real/
     Uncertain 时应写 Not tampered 或 Uncertain，提示词同步明确。
  4. **提示词规则 9**：明确 `Uncertain` + High/Medium/Low 非法（null 不是“弃权
     把握”）；未校准不等于无信息，高 PROBE 分数在有具体反证前是整图生成证据；
     规则 7 明确禁止在 reasoning/report 写“交叉验证/相互验证/共同支持/相互支持”；
     有效 TruFor 低分且无高响应区域支持 `Not tampered`，不能只因“不能证明不存在”
     写 Uncertain；`Not applicable` 仅限整图 AI-generated。
     PROBE 与 TruFor 逻辑独立，低/缺失局部测量不能削弱整图 AI 结论；总体 Real
     必须具备正向真实证据，局部“未发现篡改”或整图未测不够；High 不能与“关键
     测量未校准/仅候选/缺失”这类主要限制并存；TruFor 中间档/非主体区域的高响应
     是候选，不直接等于 Tampered；报告“主要支持”必须支持总体结论。
  5. **转换/展示**：`final_v2` 记录 `certainty_check` 并对 failed/not_corrected
     拒收；`joint_verdict_issues` 的 `certainty:` 也进入 gate；`render_sample`
     保留 coverage/certainty 审计块，否则校验器看不到这些门（新增回归）；工作台新增
     “结论字段检查（certainty）”；比较报告新增 pass/pass_after_correction/
     failed/not_corrected 统计，旧批次显示“未记录”。
- **验证**：`core` **825 passed, 1 skipped, 853 deselected**；`slow` **250 passed,
  3 skipped**。新增 certainty 纠正、总体一致性、局部候选措辞、failed certainty
  gate 的单元/真实记录回归；默认提示词哈希 `a2620b1e1c72fe18`，联合模式 `6b4756ca21bc7a63`；批次联合 prompt digest 以 `batch_meta.json` 为准。
- **边界**：第一轮 certainty 批次保留原输出和原 `joint_verdict_issues`，不重写；
  5 条 TruFor 失败是外部测量失败，不能当作提示词效果；最终是否可进入人工验收
  以 `dual_20261108_consistency` 的逐条审核为准。不训练、不扩新源图。

### 12.15 2026-11-08 `dual_20261108_consistency` 最终复验

- **批次**：同一 24 输入；`sft_data/g8_acceptance/dual_20261108_consistency/`；
  Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合 prompt digest
  `6b4756ca21bc7a63`；wall 约 762 s；24/24 完成。
- **自动结果**：总体正确 **20/24**（certainty 12、peakcrop 17）；整图 14、
  局部 7、两维 5；局部误报 **1**（`ADM`）；`joint_verdict_issues` **0**；
  coverage 重答 3/失败 **0**；certainty 重答 1/失败 **0**；总体 Uncertain 1；
  certainty High 21 / Medium 2 / Low 0 / null 1；`confidence` 字段 0。
  TruFor 失败 2 条（`Midjourney`、`42005_2`）。
- **结构性结果**：`Uncertain` 非 null 的 7 条、总体 Uncertain + 确定 Fake 分项的
  5 条、总体 Real + 整图未测、`Not applicable` 误用、局部候选误写 Tampered、
  强跨任务措辞均在本批消除；`Midjourney` 从 certainty 批的 Uncertain 改成
  Fake/AI-generated/Uncertain，`SD14`/`SD15`/`Wukong` 保持 Fake/AI-generated/
  Uncertain，`35b3b70e`/`58610`/`333c2446`/`42165` 为 Real/Real/Not tampered。
- **仍有错误**：总体 `339e8fae`、`51136`、`53059` 为真实图被 PROBE 高分带成 Fake；
  `57501_0` 为真实局部篡改但整体 Uncertain。局部漏检 5 条（`39890_1`、`72399_2`、
  `42005_0`、`42005_2`、`57501_0`），其中 `42005_2` TruFor 失败；局部误报 1 条
  `ADM`。certainty High 21/23 仍偏高，是否机械需人工判断。
- **决策**：**pending human review**；不训练、不改旧 trace。该历史段落中的“暂不扩新源图”状态已于 2026-11-10 由 §13 的 200 张开发评测取代（仍不训练、test 隔离）。旧 confidence
  批次继续按原字段读取；新旧 certainty 分布不可直接当作校准概率比较。

## 13. 2026-11-10 200 张新源图开发评测

> 本节是开发评测安排，不是人工验收，也不是 SFT 数据。此前“暂不扩新源图”的
> 24 条验收阶段到此结束；test 仍隔离，仍不训练。若 GPU 授权不明确，停在运行前。

- **固定组成（200 会话）**：
  - 真实图 60：GenImage Real 30 + AutoSplice Authentic 30；
  - 整图生成 80：ADM / BigGAN / Glide / Midjourney / SD14 / SD15 / VQDM / Wukong
    各 10；
  - 局部篡改 60：AutoSplice 60 个不同 forged base；每个源只取一张 q95 输入。
- **抽样规则**：
  - seed `20261110`，按 group 的 `random.Random(f"{seed}:{quota}")` 在按
    source_id 排序后的候选上抽取；规则和候选池写入 manifest。
  - GenImage 只取 `eval_dev_manifest_20261102.json` +
    `eval_val_manifest_20261102.json` 中 `no_known_use=True` 的输入；使用 dev+val，
    不读 test。
  - AutoSplice 只取 `autosplice_dev_subset_20261102.json` 的 dev bases；选择
    60 个 forged base，再从未选 forged、未使用的 base 中选 30 个 authentic；
    两者 base 不相交。
  - 排除 `dual_20261107` 的 24 条 source 及 AutoSplice 同 base 变体：
    AutoSplice 排除 39890/41187/72399/42005/57501/58610/51136/42165/53059；
    GenImage 排除其 4 个 Real source 和 8 个生成 source。
  - 每个源只选一张输入；q95/source/mask 哈希在 CPU 侧重算并与 manifest 对照。
- **当前样本池（排除后）**：GenImage Real 524、每个生成器 782–789；AutoSplice
  91 bases，其中 forged 65、authentic-only 26。选 60 forged 后剩余 31 bases，
  足够选 30 authentic；实际有 4 个 authentic 来自未选 forged base，均与局部
  篡改 base 不相交。
- **批次与清单**：`sft_data/g8_dev_eval_20261110/`；
  manifest `sft_data/g8_dev_eval_20261110/manifest.json`；当前 SHA256
  `a4b319556ef075534359d825881734ba78d80b075f1e2e957e63468307dcfa7c`。
  200 条 q95 + 200 source + 60 mask 哈希已核对，失败 0。
- **运行配置**：Qwen3-VL-8B-Instruct 固定 revision `0c351dd0…`；显式
  `probe,trufor`；certainty_v1；greedy、temperature 0、non-thinking；
  CURRENT_TOOL_TAGS/预算/控制器规则不变。新入口 `scripts/g8_dev_eval.py`：
  运行前写 `batch_meta.json`（commit、worktree、prompt actual hash、model
  revision、专家权重/预处理、budget/decoding、manifest hash、config_sha256）；
  每样本独立 record，`--resume` 跳过 completed，失败写 `failures.jsonl` 和
  `failures/`，不覆盖原始结果；拒绝非 `qwen3_real`（禁止 Mock）和无 GPU 授权。
- **运行前 CPU/入口检查**：`python scripts/g8_dev_eval.py --dry-run` 返回 200
  条、组成正确、哈希 200/200/60 全匹配；真实模型 3 会话 smoke 3/3 完成、0
  失败，均 2 次调用，63.0/48.6/58.0 s（模型加载后合计 169.6 s），页面/记录/
  CSV/index 正常；`--resume` 验证身份后跳过 3/3（0.1 s）；分析脚本在 smoke 上
  正常生成报告。core 测试 **829 passed, 1 skipped**。
  按 smoke 的 56 s/会话估算 200 条约 **11 200 s（3 h 7 m）**，含波动按
  **3.5–4 h** 规划。GPU 运行仅在明确授权时启动；若授权状态不清，停在运行前。
- **报告要求**：总体按真实图/整图生成/局部篡改分别统计 correct/wrong/abstain/
  no_conclusion、准确率、平衡准确率、Fake P/R/F1、覆盖率与已结案准确率；
  整图分项和局部编辑分项分开；AutoSplice 单列真实检出/真图误报/弃权/未调用
  TruFor/工具失败；GenImage 纯生成图的 local Not applicable 单独口径；定位
  评价区分图像级结论与 bbox/mask 质量，注明 base 共享 mask 和同源关系；
  调用行为统计首工具、请求/执行/有效测量/失败/重复、补测/覆盖/certainty 纠正；
  解释质量自动命中只作候选并定位原句/轮次；certainty 分布及分档准确率单列。
  审核队列优先全部错误、弃权、工具失败、纠正案例，再固定随机抽查约 20 条
  “总体正确且 High”。
- **输出**：`index.html`（原始对话、投送图、三图、预测框、专家结果、纠正、停止
  原因）、`records.json`/`review_records.csv`、`SUMMARY.md`、`review_queue.json`、
  `REVIEW_GUIDE.md`。结果只用于问题汇总和后续决策；不进入训练，不改变历史 trace。

### 13.1 2026-11-10 结果与失败记录

- **运行**：200/200 完成，0 条会话级失败；21:34:38–23:38:15，约 2 h 04 m；config
  `06af5cd74a608152`，commit `9a7d9fa`，prompt `6b4756ca21bc7a63`，manifest
  `a4b31955…`。逐条报告见 `sft_data/g8_dev_eval_20261110/DEVELOPMENT_EVAL_REPORT.md`。
- **总体**：正确 125/200（62.50%）、错误 18、弃权 57、未形成结论 0；覆盖率 71.50%，
  已结案准确率 87.41%，平衡准确率 60.14%，Fake P/R/F1 92.04/74.29/82.22%。
  Real 21/60（30 弃权）、整图生成 67/80、局部篡改 37/60；但局部篡改的 37 个总体 Fake
  **全部由 whole=AI-generated 驱动，local=Tampered 为 0**，不能当作局部检出。
- **整图维度**：Real 66/120（48 条被 PROBE 误报 AI）、AI-generated 67/80；AI precision
  58.26%、recall 83.75%。GenImage SD14/SD15/Wukong 10/10、Midjourney 9/10、Glide 5/10；
  AutoSplice Authentic 21/30、Forged 17/60，domain shift 明显。
- **局部维度**：AutoSplice 60 条真实篡改 0 Tampered、58 Uncertain、2 Not applicable；
  30 条真图 0 Not tampered、30 Uncertain；60 个 mask 但 bbox 0，定位不可评价。
  GenImage 纯生成图 local 70 Uncertain / 8 Not tampered / 2 Not applicable，单独口径。
- **TruFor 失败**：131 次 `CUDA error: out of memory`（129 条会话，2 条重复失败）；
  17 条有效全部在 22:08 前且只覆盖 GenImage Real/ADM/BigGAN；AutoSplice 0/90 有效。
  Qwen 常驻约 17.53 GB，TruFor 每次启动子进程，session 推进后显存不足；TruFor `test.py`
  裸 `except` 吞异常并退出 0，外层表现为“未产出 npz”。原始记录全部保留。
- **调用/纠正**：首工具 TruFor 123 / PROBE 77；执行 339，有效 208，失败 131，重复请求 2；
  单专家 176（175 PROBE-only + 1 TruFor-only）；结案前检查 107（101 补测，6 仍结案）；
  覆盖纠正 30 通过/2 失败，certainty 纠正 47 通过/1 失败；初始“确定分项无测量”8 条
  全部纠正，最终 0。8 条无任何有效测量的弃权（只试 TruFor 失败后未试 PROBE）属于
  可用工具未尝试的提前结案；泛称“整图未测量”未触发 preclose 检查。
- **解释/审核**：三图仅 17 条；跨任务 mutual 自动候选 1 条为误报（PROBE+视觉特征，
  非 PROBE+TruFor）；44 条编辑过程候选多为假设/否定/规划句，不能当缺陷数；最终
  `joint_verdict_issues` 2 条（`42357_2`、`62011_authentic`，总体 Uncertain + whole AI
  纠正失败）。审核队列 156 条（129 工具失败、57 弃权、18 错误、32 覆盖纠正、48 certainty
  纠正、20 随机 High）。
- **certainty**：High 108（总体正确 98，90.74%）、Medium 27（20，74.07%）、Low 8（7，
  87.50%）、null 57；High 占已结案 75.5%，74 条 High 报告含限制措辞候选。
- **决策**：本批只用于问题汇总；局部维度无效，不用其召回/定位做结论。下一轮先验证
  TruFor 显存修复（`empty_cache`/常驻 worker/CPU 或第二 GPU），用 10–20 条连续
  AutoSplice 会话确认 100% 有效后再考虑重跑；同时处理 PROBE 在 AutoSplice 的 domain
  shift、`Not applicable` 误用、无测量提前结案和最终一致性硬门。不训练、不改历史 trace。

### 13.2 2026-11-27 TruFor 同卡 OOM 修复

- **复现**：历史成功图与失败图在 fresh process 的四种状态（仅 Qwen、生成后、PROBE 后、
  生成+PROBE）均成功；单图不 OOM，重复同一输入 6 次 reserved 稳定 19.214 GB。
  旧代码 12 条 AutoSplice 会话 reserved 19.292→22.070 GB、free 5.460→2.681 GB，
  小图仍成功；200 条批次的 131 次 OOM 与更大多样会话/大图累积有关。
- **根因**：Qwen+PROBE allocated 约 18.76 GB；会话多样性让 reserved 缓存涨到 22–23 GB，
  TruFor 子进程 CUDA context 在 free 不足时 OOM；`test.py` 裸 `except` 退出 0，旧 trace
  只显示“未产出 npz”，stderr 尾部有时不含 OOM。
- **修复**：`experts/trufor.py` 在子进程前 `gc.collect()+torch.cuda.empty_cache()`；
  新增 `TruForCUDAOutOfMemory`（`failure_kind=cuda_oom`）和 `_is_cuda_oom`；
  `state_machine/controller.py` failed token 写 `failure_kind`。不改设备/权重/精度/输入。
- **验证**：18 条连续 AutoSplice 会话，14 条调用 TruFor，14/14 产出 score/map/conf，
  0 失败；释放前最高 reserved 22.941 GB / free 1.811 GB，释放后 18.925 GB / 5.827 GB；
  core 831 passed, 1 skipped。详见 `docs/development/TRUFOR_OOM_FIX_20261127.md`。
- **边界**：未重跑 200 条；原批次与历史 trace 不变；未来重跑需重新固定 config identity。

### 13.3 2026-11-27 修复版 200 条分半重跑

- **目标**：在修复版代码上重跑 `sft_data/g8_dev_eval_20261110/manifest.json` 的 200 条；
  沿用原顺序、原模型/prompt/专家权重与推理配置，仅代码包含 2026-11-27 的 CUDA 缓存释放
  和 OOM 记录修复。运行前重新记录 `batch_meta.json` 的 config identity。
- **分批**：前 100 条（offset 0, limit 100）写入
  `sft_data/g8_dev_eval_20261127_part1/`；后 100 条（offset 100, limit 100）写入
  `sft_data/g8_dev_eval_20261127_part2/`。两批均保留原 manifest 顺序和完整 manifest
  SHA；页面/记录索引保留全量序号（1–100、101–200）。
- **前 100 条验收门**：结束后检查 100 条 record、trace、页面齐全；统计 TruFor 成功、
  失败、Agent 主动未调用；抽查成功调用的 score、异常图、可靠性图。出现 OOM、工具输出
  缺失或记录异常时停止并报告受影响样本/错误，不启动后 100 条、不现场修复。
- **后 100 条**：仅当前 100 条通过上述门后启动；否则等待指示。
- **汇总**：两批结束后报告会话完成数、TruFor 调用成功率（成功/(成功+失败)，主动未调用
  单列）和 AutoSplice 有效测量覆盖率（AutoSplice 中有有效 TruFor 测量的会话/全部
  AutoSplice 会话）。不训练、不碰 test、不改原批次。
- **结果（2026-11-27）**：两批均 100/100 完成、0 会话级失败；runtime config 均为
  `88eb852e9e26efe3`；总 200/200，TruFor 成功 **146**、失败 **0**、Agent 主动未调用
  **54**，调用成功率 **146/146 = 100%**。前 100 条（GenImage，1–100）成功 69 / 未调用
  31 / AutoSplice 0；后 100 条（Wukong 10 + AutoSplice 90）成功 77 / 未调用 23 /
  AutoSplice 有效 72，覆盖率 **72/90 = 80%**。record/trace/页面齐全；抽查成功调用的
  score、异常图、可靠性图均存在；无 OOM、无工具输出缺失、无记录异常。
- **审计**：前 100 条代码 commit `f07e006`；为通过后一批的 worktree 门，先提交前 100 条
  产物（`cbc2b85`），后 100 条 commit `cbc2b85`；`cbc2b85` 只新增产物、不改运行代码，
  runtime config 两批相同。第一次后 100 条启动曾在 worktree 门被拒绝（未跑任何样本），
  清理空目录并提交前 100 条后重新启动。原 11-10 批次未改动。

### 13.4 2026-11-27 独立专家对照

- **目的**：在同一 200 张 q95 输入上分别独立运行 PROBE 和 TruFor，与 2026-11-27
  Agent 重跑逐图对比，判断差异来自工具调用、专家输出还是 Agent 判读。
- **输入/身份**：沿用 `sft_data/g8_dev_eval_20261110/manifest.json` 的 200 张和原顺序；
  PROBE/TruFor 现有权重、预处理、阈值；不加载 Qwen，不训练、不碰 test。
- **阈值口径**：PROBE 原始 `raw_metric` 阈值 **0.5**（外部默认，登记表）；TruFor 图像级
  score 阈值 **0.5**，map 高响应阈值 **0.5**；AutoSplice 定位用 base 共享 mask，
  mask resize 到 map 尺寸，报 IoU/F1/precision/recall；同 base 多变体不重复（本批每
  base 只选一张）。
- **分组**：PROBE 报 GenImage 80 生成图检出率、GenImage 30 真图误报率、AutoSplice
  30 真图和 60 编辑图的整图误报率；TruFor 报 AutoSplice 60 篡改/30 真图的图像级检出
  与误报、60 篡改的 mask 定位、GenImage 80 生成图的局部响应单列。
- **重点组**：Agent 未调用 TruFor 的 14 张篡改图（`tampered_agent_not_called`）和已调用
  但未检出的 33 张（`tampered_agent_called_not_detected`），统计独立 TruFor 的检出/
  定位，并给代表案例判断问题层级。
- **输出**：`sft_data/independent_expert_20261127/` 的逐图 CSV、`report.md`、
  `report.json`、TruFor raw npz 与异常/可靠性图；运行错误立即停止并报告。
- **结果（2026-11-27）**：PROBE GenImage 生成图 **74/80 = 92.5%** 检出，GenImage 真图
  **2/30 = 6.7%** 误报，AutoSplice 真图 **8/30 = 26.7%**、编辑图 **43/60 = 71.7%**
  整图误报；SD14/SD15/VQDM/Wukong/ADM/Midjourney 10/10，Glide 6/10、BigGAN 8/10。
  TruFor AutoSplice 图像级 **41/60 = 68.3%** 检出、真图误报 **6/30 = 20.0%**，
  P/R/F1 **0.872/0.683/0.766**；60 篡改定位 IoU mean/median **0.530/0.542**，
  F1 **0.645/0.703**，IoU≥0.1/0.3/0.5 为 **55/47/33**。GenImage 80 生成图局部
  score≥0.5 **11/80**、high-fraction mean 0.0738，单列不计误报。
  Agent 14 张未调用中独立 TruFor score 检出 **10/14**、定位 IoU≥0.1 **13/14**；
  33 张已调用未检出中 score 检出 **18/33**、定位 **29/33**；13 张已检出中
  score/定位均 **13/13**。问题层级：未调用组主要是调用覆盖（10 条 score 明确），
  已调用未检出组主要是 Agent 判读/证据使用（18 条 score 明确），4 条专家输出限制，
  11 条仅定位命中。146 条 Agent 已调用 TruFor score 与独立重跑逐图完全一致
  （146/146，0 差异）。运行 12:50:50–12:53:26，无错误；逐图 CSV `per_sample.csv`，
  报告 `report.md`/`report.json`；raw npz 与图在本地目录（不入 git）。

### 13.5 2026-11-27 固定双调用 vs 自主调用

- **目标**：同一 200 张 q95、同一 Qwen/PROBE/TruFor 权重/预处理/结案规则，新增固定模式：
  每张图先强制 `PROBE`，再强制 `TruFor`，两份证据通过现有证据包进入同一 Qwen，由 Qwen
  输出整图来源、局部篡改和总体真假。自主基线为 2026-11-27 的 part1+part2 合并记录。
- **实现**：新增 `mllm/fixed_dual.py` 包装客户端，只在前两轮返回固定 `call_probe` /
  `call_trufor`，之后完全委托真实 Qwen；控制器、证据包、coverage/certainty/结案规则不变。
  `scripts/g8_dev_eval.py --fixed-dual` 记录 `dialogue_mode` 与 `forced_calls`；固定模式
  的 provenance 加入 `mllm/fixed_dual.py`。
- **运行**：输出 `sft_data/g8_fixed_dual_20261127/`；遇到专家失败或记录异常立即停止并报告，
  不现场修复、不自动重跑。预计 200 会话、固定 400 次专家调用。
- **报告**：逐图 CSV + `report.md`/`report.json`；汇总总体正确率、弃权率、整图检出/误报、
  局部检出/误报、调用次数和耗时；重点列 14 张原未调用、33 张原调用未检出、30 张
  AutoSplice 真图的三分类、60 张篡改中“拍摄来源+局部篡改”同时正确（对比基线 5/60）。
  不训练、不碰 test、不改原批次。
- **结果（2026-11-27）**：200/200 完成，0 工具失败/会话失败，固定 400 次专家调用，
  runtime config `0fe924b124121a0d`，wall 4111.5 s（20.56 s/会话；基线 6609.8 s、
  33.05 s/会话）。总体正确两者均 **164/200 = 82.0%**；固定弃权 **6/200 = 3.0%**
  （基线 17/200 = 8.5%），覆盖率 **97.0% vs 91.5%**，已结案准确率 **84.54% vs 89.62%**。
  整图生成检出 **74/80 vs 69/80**，整图真图误报 **51/120 vs 45/120**；局部篡改检出
  **6/60 vs 13/60**，AutoSplice 真图局部误报 **1/30 vs 0/30**；篡改图“整图 Real +
  local Tampered” **3/60 vs 5/60**。重点组：原未调用 14 张固定只检出 local Tampered
  **1/14**（10 Uncertain、3 Not tampered）；原已调用未检出 33 张固定检出 **3/33**，
  仍漏 **30/33**；30 张 AutoSplice 真图固定为 **23 Not tampered / 6 Uncertain /
  1 Tampered**。结论：固定双调用减少了弃权、提高了整图生成检出，但同时提高整图误报并
  降低局部 Tampered 检出；仅“强制调用”不足以解决局部判读，Qwen 仍把高 TruFor 响应写成
  “仅候选/未明确编辑内容”。逐图 CSV/报告见
  `sft_data/g8_fixed_dual_20261127/comparison/`；固定批次页面/trace 入库，raw npz 本地。

### 13.6 2026-11-27 首轮 SFT 24 条候选样板与审核工作台

- **目标**：在现有 200 张开发评测之外选 24 个新源，跑真实 PROBE/TruFor，按当前
  Agent 协议拟写候选轨迹（不是 Qwen 原始输出），复用审核工作台供人工审阅；本轮只出
  候选样板，不扩样、不训练、不碰 test，等审核意见后再定判例。
- **组成**：8 张 AutoSplice 局部篡改、6 张 AutoSplice 真图、6 张 GenImage 整图生成、
  4 张 GenImage Real 拍摄真图。AutoSplice 使用完整数据集中 **dev subset 100 个 base
  之外**的 1640 个可篡改 base 和 533 个纯真图 base，不再只限于 dev subset 内未用的
  少量 base；GenImage/Real 只取 dev+val 清单中 `no_known_use=True` 且不在 200 张内的
  源，候选全部来自训练侧。
- **划分**：AutoSplice 以 base 为最小单位做 90/10 train/val，同 base 的 authentic 和
  全部 forged 变体继承同一划分；GenImage/Real 以 source_id 为最小单位做 90/10
  train/val，同源 q95 变体继承同一划分。划分由固定 seed 和排序后的候选池确定性生成，
  写入 `split.json`；200 张开发评测源、`no_known_use=False` 源和 dev subset base 全部
  排除。候选只从 train 侧选，val 侧只登记不取样。
- **预筛**：在 train 侧取一个有限候选池，独立跑 PROBE/TruFor（不加载 Qwen），按
  TruFor score/高响应/置信度、PROBE score 和图像内容挑出 24 条；预筛只用于选样，
  不把真值、mask 或预筛结果写进助手可见证据。优先保留强局部证据、TruFor 高分真图、
  PROBE 高分但实为局部编辑的案例，以及少量边界/低分案例供讨论。
- **轨迹**：每条轨迹的专家调用和证据包必须来自真实 PROBE/TruFor；助手文本由候选
  写手按当前协议逐轮拟写，**每一轮只引用该轮之前已经投递的 evidence token、分数和
  三图**；真值与 mask 只在审核侧显示，不进入助手上下文。轨迹至少示范：读原图、
  读异常图和可靠性图的同一内容区域、何时补测第二个专家、整图来源与局部篡改分开
  判断、以及证据不足时如何写 Uncertain。Qwen 不参与本轮候选文本生成；运行记录明确
  标注 `dialogue_mode=sft_candidate_scripted`，避免把拟写文本冒充模型原始输出。
- **审核工作台**：复用 `scripts/g8_review_workstation.py` 的 `session_page`；每条展示
  原图、实际投送的三图、专家分数、候选调用顺序、结案字段和证据引用检查。入口页先列
  6–8 条重点案例（强局部证据、TruFor 高分真图、PROBE 高分的局部编辑），再列其余
  全部 24 条；重点案例清单另写 `CANDIDATE_CASES.md`。
- **输出**：`sft_data/sft_candidates_20261127/` 下的 `split.json`、`manifest.json`、
  `screening/`、`traces/`、逐条 record/页面、`index.html`、`CANDIDATE_CASES.md`、
  `SUMMARY.md`。运行错误（专家失败、证据缺失、记录异常）立即停止并报告，不现场修复、
  不自动重跑；不训练、不转 final_v2、不改原 200/24 批次。
- **结果（2026-11-27）**：候选划分与预筛完成：AutoSplice 1640 个可篡改 base + 533 个
  纯真图 base，90/10 后 train 1476/480；GenImage/Real 各生成器约 700 train、约 77 val，
  Real 445/49。预筛 147 张（91 篡改变体、30 AutoSplice 真图、16 生成图、10 Real），
  0 错误；AutoSplice 篡改 PROBE≥0.5 **68/91**、TruFor≥0.5 **67/91**；AutoSplice 真图
  PROBE≥0.5 **6/30**、TruFor≥0.5 **7/30**；生成图 PROBE≥0.5 **16/16**、TruFor≥0.5
  **4/16**；Real PROBE≥0.5 **1/10**、TruFor≥0.5 **0/10**。24 条全部从 train 侧选：
  8 个不同 AutoSplice base、6 个不同生成器、4 个不同 Real 源；每会话真实 PROBE +
  TruFor 各一次（48 次调用），3 轮助手输出（72 轮），runtime config
  `6eb4980f50971d5d`，24/24 完成、0 失败、0 工具失败、wall 60.1 s；证据检查、
  覆盖检查、certainty 检查均 pass，target/record 24/24 一致。
- **候选结论（审核对照，不是验收分数）**：总体 18/24、整图 22/24、局部 19/24。
  8 张篡改图三维全对（8/8）；6 张生成图三维全对（6/6）；4 张 Real 总体/整图 3/4、
  局部 4/4；6 张 AutoSplice 真图总体/局部 1/6、整图 5/6。差异集中在有意选入的
  TruFor 高分/边界/低可靠真图：`65547`、`52769`、`57332`、`67006`、`70684` 和
  Real `ac71afc5` 判 Uncertain，按协议没有把“高于阈值但只有候选”或“局部图低可靠”
  硬写成 Not tampered。重点案例 8 条排在最前：`54029_1`、`55310_1`、`45749_1`、
  `69868_0`、`48251_0`、`51186`、`65547`、SD15 `459`。审核入口
  `sft_data/sft_candidates_20261127/index.html`；清单 `CANDIDATE_CASES.md`；汇总
  `SUMMARY.md`；逐条 record/trace/页面齐全。助手文本是候选写手拟写（标注
  `sft_candidate_scripted`），PROBE/TruFor 与三图为真实运行；真值/mask 只写审核侧。
  不训练、不转 final_v2、不碰 test；等审核意见后再扩样或定判例。
- **收尾审计（2026-11-28，无 GPU）**：新增只读审计
  `scripts/audit_sft_candidates.py`，逐条检查证据引用时序、0.x 数字是否来自已投递
  token、助手文本是否出现真值/mask 词、结论字段、页面原图/三图/分数表/调用顺序/
  结案/链接，以及 8/6/6/4 组成和 train 侧划分；**24/24 pass、0 问题**
  （`AUDIT_REPORT.md`、`audit.json`）。审计发现 Midjourney 229 的推理引用了未投递的
  `0.39`（低可靠占比），已做**文字补丁**：删除数字、保留可靠性图的定性读数；工具输出、
  evidence_id、score、bbox、调用顺序和结论均未变，旧/新 scripts sha256 记入
  `batch_meta.json`，补丁说明见 `POST_RUN_PATCHES.md`，补丁后审计通过。
- **测试**：`scripts/run_tests.sh core` **834 passed, 1 skipped**；`module`
  **1434 passed, 5 failed, 1 skipped**，5 个失败在交付提交 `75b13ad` 的独立 worktree
  中逐条复现，属既有测试期望未跟上 TruFor 映射/证据检查/Qwen 客户端，与本轮候选代码
  无关；详见 `TEST_STATUS.md`。不把 Mock 或未跑测试冒充真实结果。
- **待定判例**：`REVIEW_QUESTIONS.md` 把审核问题分成三组：A) TruFor 高分真图何时可写
  Not tampered（51186 已按“边缘响应”排除；65547/52769/57332/70684/67006 仍 Uncertain）；
  B) PROBE 高分的局部编辑为什么整图写 Real（与 Real ac71 的 Uncertain 如何区分）；
  C) 调用顺序与是否需要保留一条单专家样板。审计是出处/结构检查，判例选择仍需人工决定。

### 13.7 2026-11-28 审核图片打包

- **目的**：让审核者在另一台机器拉取仓库后直接打开 `index.html`。原页面图片来自
  `dataset/` 和 `traces/evidence/`，二者被 `.gitignore` 排除；只提交页面会出现
  图片缺失。
- **做法**：新增 `scripts/package_sft_review_assets.py`，按逐条案例把运行时实际
  使用的 q95 输入图、源图、TruFor 原图裁剪/异常图/可靠性图、PROBE 诊断裁剪和已有
  预测框叠加复制到 `sft_data/sft_candidates_20261127/review_assets/<sample_id>/`；
  页面中的图片链接改写为批次内相对路径 `review_assets/...`。不重跑专家、不改
  records/traces/候选结论；原始 trace 保留运行时路径作为审计出处。
- **校验**：24 条目录、158 个文件、约 15.0 MB；每条页面至少含原图、源图、3 张
  TruFor 图、PROBE 裁剪（有 suspicious_regions 的另含预测框叠加）；所有 `src`
  均指向 `review_assets/` 且文件存在；`audit.json`/`AUDIT_REPORT.md` 仍为 24/24
  pass、0 问题。打包后从提交重建干净目录，确认 `index.html` 能打开 24 条且图片
  引用全部存在（见 `review_assets/ASSET_MANIFEST.json`）。

### 13.8 2026-11-28 按已确认判例修订候选轨迹

- **判例 1（整图/局部分开）**：PROBE 高分、局部证据充分，但整图来源没有独立支撑的
  AutoSplice 篡改图，写「整图 Uncertain、局部 Tampered、总体 Fake」。据此修订
  `54029_1`、`45749_1`、`69868_0`、`48251_0`、`72548_1`、`64223_2`、`45914_2`；
  `55310_1` 因 PROBE 0.0782 低于阈值、支持整图 Real，保留「整图 Real + 局部
  Tampered」作为对照。整图 Real 不再仅凭原图照片连续性推断；视觉连续性只作为限制
  写入报告。
- **判例 2（边缘响应 vs 内容异常）**：TruFor 高响应落在整图边缘、不在内容区时，
  不写局部 Tampered。`51186` 保留局部 Not tampered、总体 Real，certainty 改为
  Medium；核对 `57332` 的裁剪布局 [500,122,1000,494] 后确认高响应在整图底边/右缘，
  按同一口径改为局部 Not tampered、总体 Real、certainty Medium。`65547`、`52769`
  的高响应在内容区但解释不唯一，保留局部 Uncertain。所有 PROBE 的调用理由只写
  整图来源判断，不再写“补测以区分局部/整图”。
- **判例 3（补单专家样板）**：新增 2 条补充样板，用现有控制器和真实 PROBE/TruFor
  重放：
  - `single_probe__genimage__Glide__...`：PROBE 充分，直接判整图 AI-generated、
    局部 Not applicable、总体 Fake，停止原因 `model_concluded`；
  - `single_trufor__autosplice__54029__1__q95`：TruFor 充分，判局部 Tampered、
    总体 Fake，整图留 Uncertain，停止原因 `model_concluded`。
  两条不替代 24 条主样板，单独列在工作台“单专家样板”区。
- **输出**：`manifest.json` 26 条（8 key + 2 single + 16 remaining），
  `candidate_scripts.json` 76 轮；重跑真实工具并重写 records/traces/pages/
  review_assets；更新 `CANDIDATE_CASES.md`、`SUMMARY.md`、`REVIEW_QUESTIONS.md`、
  `AUDIT_REPORT.md`。不训练、不转 final_v2、不碰 test；等复看后再做 LoRA 冒烟。
- **结果（2026-11-28）**：`manifest.json` 26 条（8 key + 2 single + 16 其余），
  `candidate_scripts.json` 76 轮；真实 PROBE/TruFor 重放 **26/26 完成、0 失败**，
  50 次专家调用（24×2 + 2×1），证据/覆盖/certainty 检查均 pass，target/record
  26/26 一致；runtime config `255ea663511f1f44`，wall 36.5 s。
  - 7 张 PROBE 高分的局部篡改图改为整图 Uncertain、局部 Tampered、总体 Fake：
    `54029_1`、`45749_1`、`69868_0`、`48251_0`、`72548_1`、`64223_2`、`45914_2`；
    `55310_1` 保留整图 Real + 局部 Tampered 作对照。
  - `51186` 局部 Not tampered、总体 Real、certainty **Medium**；核对 `57332` 的裁剪
    布局 [500,122,1000,494] 后确认高响应在整图底边/右缘，改为局部 Not tampered、
    总体 Real、certainty **Medium**；`65547`、`52769` 保留局部 Uncertain。
  - 所有 PROBE 调用理由只写整图来源判断（25 次 PROBE 调用，0 条含局部措辞）。
  - 两条单专家样板：`single_probe__...Glide...`（1 call / 2 turns，probe-only，
    停止 `model_concluded`）；`single_trufor__...54029_1`（1 call / 2 turns，
    trufor-only，整体 Fake、整图 Uncertain，停止 `model_concluded`）。
  - 审核对照（非验收）：总体 21/26、整图 16/26、局部 22/26；整体 Uncertain 5 条。
    `review_assets/` 已按 26 条重打包（约 15.7 MB）；`AUDIT_REPORT.md` 26/26 pass、
    0 问题。相关测试 107 passed；core 834 passed, 1 skipped。

### 13.9 2026-11-28 Qwen3-VL LoRA 冒烟

- **目的**：用 3 条已通过轨迹验证 Qwen3-VL-8B-Instruct 的数据组装、loss 掩码、
  LoRA 保存和 Agent 加载链路；不评价 adapter 质量，不扩到 250 条。
- **数据**：`autosplice__55310__1__q95`（TruFor→PROBE，3 助手轮）、
  `autosplice__65547__authentic__q95`（TruFor→PROBE，3 助手轮）、
  `single_trufor__autosplice__54029__1__q95`（TruFor only，2 助手轮）。
  原图在第一条 user turn；TruFor 三图（原图裁剪/异常图/可靠性图）在 TruFor 调用后的
  tool/user turn；PROBE 裁剪在 PROBE 调用后的 turn。token 数 8853/9019/7669，
  监督轮 3/3/2，监督 token 606/686/423，工具结果与系统状态全部 mask。
- **模型/训练**：Qwen3-VL-8B-Instruct revision `0c351dd0`，bf16，梯度检查点，
  vision tower 冻结；LoRA rank 16/alpha 32，**attention-only**
  (`q_proj,k_proj,v_proj,o_proj`)，SGD lr 1e-3，6 steps，
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`。
- **OOM 记录**：AdamW + 全部 target 在 step 1 OOM（352 MiB）；SGD + 全部 target
  在 step 2 OOM（424 MiB）；改为 attention-only 并直接取 decoder last hidden state
  后 6/6 完成。未改模型、精度、输入图或 loss 掩码规则。
- **结果（2026-11-28）**：losses `1.404611, 1.331620, 1.371110, 1.408393,
  1.333055, 1.370175`；峰值 allocated **23.176 GB**、reserved **23.530 GB**；
  adapter 保存到 `sft_data/lora_smoke_20261128/adapter/`（59 MB）。
  加载 adapter 的现有 Agent 在 `autosplice__45749__1__q95` 上跑真实会话：
  `model_concluded`，2 模型轮 / 1 次 PROBE 调用 / 未调用 TruFor，结案
  `Fake / AI-generated / Uncertain / High`，耗时 44.57 s，峰值 allocated
  20.457 GB。详见 `DATA_AUDIT.md`、`TRAINING_NOTES.md`、`REAL_SESSION.md`、
  `run_manifest.json`、`real_session_summary.json`。不训练更多、不扩 250 条、
  不碰 test；等复看。
- **二次文字微调（2026-11-28，标签不变）**：45749_1 的 TruFor 补测理由改为
  “检查企鹅身体是否有局部篡改证据”；51186 的高响应描述限定在实际投递的裁剪内，
  删除“画框边缘/原图右缘”的扩写；57332 删除“整图右缘”，只保留“整图底边”；
  PROBE-only Glide 把毛发偏软写成弱线索、以 PROBE 0.9672 为主要支持。四条只改
  助手文字，工具输出、evidence_id、标签、certainty、框和调用顺序不变；页面与
  trace 同步更新，`AUDIT_REPORT.md` 26/26 pass、0 问题。

### 13.10 2026-11-28 24 条 LoRA 小试（待确认）

- **状态**：pending confirmation；尚未训练。选择清单
  `sft_data/lora_small_20261128/TRAINING_CANDIDATES.md`、
  `selection_pending.json`。
- **训练数据**：从 26 条候选中提 24 条；已通过并直接复用 3 条（55310、65547、
  single_trufor 54029），其余 21 条待用户确认。建议排除 67006（三维全 Uncertain）
  和 ac71（whole/overall Uncertain、局部无 Tampered）。22 个唯一源图；两条单专家
  与 54029/Glide 同源。
- **确认后**：先用 3 条已通过样板跑 10 步 profiling（最长 65547 9019 token、5 图），
  记录单步耗时/峰值显存并估算 250×2 epoch；再从原版 Qwen3-VL 开始 24 条 ×2 epoch
  正式训练；保存 adapter。
- **验证**：约 30 张未参与训练、与 22 个训练源不同源的图；原版 vs LoRA 同一自主
  调用流程；汇报局部篡改检出、真图误报、两分项同时判对、弃权、调用次数和最大变化
  案例。先不扩 250 条；OOM 先报告。
- **清单校正与 dry-run（2026-11-28）**：训练清单标签改为从
  `sft_candidates_20261127/records.json` 生成，统一按「整图 / 局部 / 总体」展示。
  24 条真值分布 **16 Fake / 8 Real**；训练目标（总体）**16 Fake / 5 Real /
  3 Uncertain**；分项目标：整图 Real 9 / Uncertain 8 / AI-generated 7，局部
  Tampered 9 / Not tampered 5 / Uncertain 3 / Not applicable 7。65547、52769、
  70684 均为 Real / Uncertain / Uncertain；57332 为 Real / Not tampered / Real。
  24/24 通过 Qwen3-VL dry-run：token 6626–11677、图片 2–5；最长且图最多为
  Midjourney 229（11677 token、5 图）；10 步 profiling 集改为 Midjourney 229、
  SD15 459、Real e4ce。**Midjourney 229 超过当前 max_length 10000**，正式
  profiling/训练前需把 max_length 提到至少 12000 或决定截断策略；本次未改训练
  参数、未开 GPU 训练。

### 13.11 2026-11-28 24 条 LoRA 小试与对照（执行）

- **已确认**：使用 `e0b7578` 的 24 条清单；保持 attention-only LoRA + SGD；
  `max_length=12000`，保留完整轨迹。`df -h /root/autodl-tmp /` 记录：
  `/root/autodl-tmp` 50G、已用 47G、可用 **3.9G（93%）**；`/` 30G、可用 17G。
- **10 步 profiling**：Midjourney 229（11677 token、5 图）、SD15 459（9608/5）、
  Real e4ce（9420/5）；记录单步耗时、峰值 allocated/reserved；按 250×2=500 步
  线性估算。OOM/运行错误先停止报告。
- **正式训练**：从原版 Qwen3-VL 重新加载，24 条 × 2 epoch = 48 步；保存 adapter。
- **验证对照**：约 30 张与 22 个训练源不同源的图（优先 split val 侧），原版 vs
  LoRA 同一自主调用流程；汇报局部篡改检出、真图误报、两分项同时判对、弃权、
  调用次数和变化最大案例。
- **边界**：本轮不扩 250 条；不改候选标签；不碰 test。
- **10 步 profiling 结果（2026-11-28）**：`max_length=12000`、完整轨迹下，在第 1 步
  backward OOM：尝试分配 274 MiB；23.48 GiB 在用、22.90 GiB allocated、
  32.69 MiB free。未完成任何 step、未保存 adapter，已停止；未启动 24×2 epoch
  和验证对照。磁盘 `/root/autodl-tmp` 50G/47G 已用/3.9G 可用（93%）。候选处理
  （去系统状态消息、缩小图像输入、量化/offload、去掉 Midjourney、截断）均未执行，
  等用户决定。详见 `sft_data/lora_small_20261128/PROFILE_OOM_REPORT.md` 与
  `profile_10step_oom.log`。
- **vGPU-32G 环境（2026-11-28）**：`nvidia-smi` 显示 RTX 4080 vGPU，32760 MiB
  （约 32.8 GB）空闲；`df -h` 仍为 `/root/autodl-tmp` 50G/47G/3.9G 可用（93%），
  `/` 30G/14G/17G。模型 snapshot、config、26 条 records 和 24 条 selection 均可读。
  按用户要求重跑 10 步预检（BF16、attention-only rank16/alpha32、SGD lr1e-3、
  max_length=12000、完整轨迹）。
- **vGPU-32G 预检与正式训练（2026-11-28）**：10 步预检（Midjourney 229、
  SD15 459、Real e4ce）10/10 完成，平均 8.282 s/step、最大 10.437 s，峰值
  allocated **24.881 GB**、reserved **25.287 GB**；250×2=500 步按均值约 69.0 min、
  按最大约 87.0 min。随后从原版 Qwen3-VL 跑 24 条 ×2 epoch = 48/48 步，loss
  1.729107→1.527636，平均 6.774 s/step、最大 9.526 s，48 步合计 325.17 s，
  峰值 allocated **24.881 GB**、reserved **25.313 GB**；adapter 保存到
  `sft_data/lora_small_20261128/adapter/`（59 MB 权重）。按 48 步实际均值估算
  250×2 约 56.5 min 计算；按预检均值/最大为 69/87 min，wall 建议按 60–90 min。
- **验证集（2026-11-28）**：从 `split.json` validation 侧选 30 张，与训练 22 个
  唯一源图无交集：10 AutoSplice 篡改、5 AutoSplice 真图、10 GenImage 生成、5 Real；
  清单 `sft_data/lora_small_20261128/validation_manifest.json`，q95 哈希已校验。
  两臂同清单、同系统提示、同 PROBE/TruFor、同贪心 non-thinking 自主流程；仅是否
  加载 LoRA 不同。结果待回填。
- **30 图验证结果（2026-11-28）**：两臂均 30/30、0 失败；base 1488.7 s /
  peak allocated 21.371 GB，LoRA 1862.0 s / peak 21.481 GB。base 局部检出
  **2/10**、真图局部误报 **0/10**、真图整图误报 **2**、真图总体误报 **2**、
  两分项同时判对 **8/30**（篡改 1、生成 0、真图 7）、弃权 **0**、调用 **54**
  （均 1.8，`{2:24,1:6}`）。LoRA 局部检出 **1/10**、真图局部误报 **0/10**、
  整图误报 **2**、总体误报 **2**、两分项同时判对 **7/30**（篡改 1、生成 0、
  真图 6）、弃权 **2**、调用 **49**（均 1.633，`{2:19,1:11}`）。
  无 both-correct 增益；失去 1 条 both（Real d3429f29）和 1 条局部检出
  （AutoSplice 57143_0）；生成图两臂 both 均 0/10（都未写 local Not applicable）。
  详见 `VALIDATION_SUMMARY.md`、`validation/report.md`、`validation/comparison.json`。
  小试对照结束；不扩 250 条。

### 13.12 2026-11-28 局部漏检与结案修复

- **诊断输入**：f0ab9ce 的 30 图验证；10 张 AutoSplice 篡改 + 5 张 AutoSplice 真图
  独立跑 TruFor，比较 score、异常图/mask IoU/recall、三图裁剪对 mask 的覆盖率；
  并复查 57143_0、41993_0、73275_1、d3429f29 和生成图局部标签。
- **诊断结论**：
  1. 41993、43686、73275 的 anomaly-peak 裁剪只覆盖 mask 的 26–44%，三图漏掉
     编辑区域；57143 覆盖 52%，接近但不足。
  2. 67065、73275(base)、d3429f29(LoRA) 在 TruFor 仍可调用时提前结案，
     local 写 Not tampered/Uncertain/Not applicable；覆盖纠正只改文字、没有要求补测。
  3. 57143_0 的覆盖提示“若把局部改为 Uncertain，且没有其他 Fake 分项时总体…”
     被模型误读：whole=AI-generated 本身就是 Fake 分项，但模型把总体改成 Uncertain；
     同时提示“可先补测”诱发了重复调用，base 触发 loop_protection。
  4. 生成图 whole 已判 AI-generated 时，TruFor 低分/无高响应仍被写成
     Not tampered/Uncertain，未写 Not applicable。
- **最小修复**：
  1. 无 bbox 的 TruFor 三图改为 high-response crop：取异常图 >=0.5 的
     high-response 像素包围盒（加 5% 上下文），三图仍同内容尺寸；高响应像素
     少于 0.5% 的孤立小峰回退旧 peak crop；没有高响应像素时也保留 peak crop，
     只有缺 map 才回退 full-frame，不改权重/阈值。
  2. 收紧 `local_tampered_candidate_only`：只有“仅候选/候选而非证明”等
     明确表述且没有 `suspicious_regions` 定位时触发；“非证明”这种谨慎措辞，
     或已给出同区域 bbox/content 的 Tampered，不再被改成 Uncertain
     （43686/57143 的局部检出因此保留）。
  3. 覆盖纠正：TruFor 可调用但未测（含 local=Uncertain）时明确要求先
     `<call_trufor>`；两位专家都已测时明确不要重复调用；57143 的局部仅候选
     提示明确“whole=AI-generated 时总体必须保持 Fake”；whole=AI-generated、
     PROBE>=0.9 且 TruFor 低分/无高响应时要求 local=Not applicable（PROBE 中段
     不触发，避免把 Real 的整图误判改写成 Not applicable）。
  4. 一次窄的第二纠正：仅当第一次纠正后新增了专家测量、且第二次只剩
     `generated_whole_local_not_applicable` 标签关系时触发；不做通用额外预算。
  5. 不重训、不扩 250 条；用同一批案例复验局部检出、真图误报、分项一致性。
- **复验结果**（同一 30 图，base/LoRA 各 30/30）：
  - base：局部 2→3，真图局部误报 0→0，both 8→12，生成图 NA 0→6，
    一致性 30→29（42958 的 local Uncertain + overall Fake 不一致）；调用 54→58，
    弃权 0→3。
  - LoRA：局部 1→4，真图局部误报 0→0，both 7→14，生成图 NA 0→6，
    一致性 28→30；57143 保持 Tampered/Fake，不再局部 Uncertain 后总体弃权；
    调用 49→56，弃权 2→1。
  - 同证据复验 10 条：base/LoRA 9/10 标签相同；57143 两臂同证据都判
    Tampered，说明旧 LoRA 丢失来自纠正轮；41993/43686/73275 同证据两臂都
    写 Uncertain，自主流程的 Tampered 来自补测/纠正轮；生成图 NA 来自覆盖纠正。
  - 遗留：41993/67065 高 TruFor 仍被模型保守写成 Uncertain；40489/60788 的
    生成图 NA 纠正对伪造图是语义副作用；TruFor 弱/偏移 40489/56086/57276/60788
    保留权重和阈值。

### 13.13 2026-11-28 TruFor 裁剪 A/B/C 离线对照

- **输入**：同一批 15 张 AutoSplice validation 图（10 篡改、5 真图），复用
  `analysis/trufor_raw` 的整图异常图/可靠性图；不跑 Qwen、不改 Agent、不重跑 TruFor。
- **窗口定义**：
  - A：当前 high-response 包围盒，沿用峰值/无高响应回退。
  - B：同一 high-response 像素连通分量，按 `mean anomaly × mean confidence`
    排序的 Top-1。
  - C：同一排序 Top-2 的两框并集；额外记录第二框面积及并集增量。
  - mask 只用于评分，不参与选窗。
- **结果**：A mean coverage 0.7866 / area 0.4751；B 0.4637 / 0.2452；
  C union 0.4675 / 0.2463。B coverage 达到 A 的 95% 的 5 张里，4 张 B 与 A
  同框，只有 60788 略小（0.418 vs 0.429 面积，0.487 vs 0.501 覆盖）；其余
  B 面积小但覆盖塌。Top-2 只有 5 张有新增，最大 56086 +2.61 个百分点，
  无法补回 A。真图 A 窗口 4/5 触边、1/5 高边缘，texture× 均 <1，不在高纹理上。
- **结论**：A 仍是这批图上覆盖最稳的三图主裁剪；B/C 可作为更小的辅助定位，
  不适合替代 A。输出 `analysis/crop_comparison_20261128/{per_image.csv,report.md,representative/}`。

### 13.14 2026-11-28 联合规则：整图与局部独立

- **规则变更**：整图来源（whole_image_generation）与后续局部编辑
  （local_manipulation）是两个独立分项；生成图也可能被后续局部篡改。
  取消从 whole=AI-generated / PROBE 高分推导局部 Not applicable 的规则。
  局部只输出 Tampered / Not tampered / Uncertain；whole=AI-generated 时即使
  局部 Uncertain/Not tampered，总体仍为 Fake。历史结果保留原口径，不重写。
- **提示/结案检查**：更新 JSON schema、JOINT_GUIDANCE、规则 9、状态提示、
  coverage 检查；新增 `local_not_applicable_removed`；移除生成图 NA 规则和
  只服务于该规则的第二纠正。`joint_verdict` 新会话默认拒绝 Not applicable，
  历史转换显式 `allow_not_applicable=True`。
- **真值口径**：`scripts/build_independent_truth_manifest.py` 生成新 30 图 manifest：
  AutoSplice forged 局部 Tampered；AutoSplice authentic/Real 局部 Not tampered；
  GenImage 生成图仅在 GenImage manifest 的 generator-only q95 构造记录（无局部
  编辑步骤/mask）下计为 Not tampered；旧 NA 保留在 `local_truth_old` 和
  `truth_provenance.csv`。本轮 10/10 生成图均有构造记录，无未确认单列。
- **复验**：固定当前 high-response 裁剪、PROBE/TruFor 和原版 Qwen，用新 30 图
  manifest 跑 `validation_independent_20261128/base`（30/30，1469.7 s，peak
  allocated 21.767 GB），与 `validation_fixed/base` 对照，重点 40489、60788、
  57143_0。未重训、未扩样、未碰 test。
- **结果（旧 base → 新 base）**：局部篡改检出 3→2（丢 43686、57143，新增 67065）；
  真图局部误报 0→0；生成图局部误报 2→2（487、Wukong）；真图局部 Uncertain
  2→3；生成图局部 Uncertain 2→1；局部 Uncertain 总数 7→10；总体弃权 3→0；
  分项/总体一致 29→29；总体正确 23→26；调用 58→59；coverage failed 1→2。
  新局部分布 Unc 10 / Not tampered 16 / Tampered 4，总体 Fake 20 / Real 10。
- **重点案例**：40489 旧 `AI-generated/Not applicable/Fake` → 新
  `AI-generated/Uncertain/Fake`（无 NA，局部仍漏，结案一致）；60788 旧 NA →
  新 `AI-generated/Not tampered/Fake`（无 NA，但伪造图局部写成硬负例）；
  57143 旧 `AI-generated/Tampered/Fake` → 新 `AI-generated/Uncertain/Fake`
  （总体 Fake 且一致，但局部丢 Tampered）。41993 由三 Uncertain → 一致 Fake；
  67065 由 `Real/Uncertain/Real` → `Real/Tampered/Fake`。42958 仍是唯一
  不一致（`Real/Uncertain/Fake`，overall_fake_without_fake_dimension）。
- **结论**：新规则消除了新会话 `Not applicable`，修复弃权与 57143/41993 的
  结案一致性，但 base 局部检出未升反降（3/10→2/10）；60788 的 NA 变为
  `Not tampered` 是局部漏检而非 schema 问题。产出
  `analysis/rule_update_20261128/{report.md,per_sample.csv,comparison.json,truth_provenance.csv}`。

### 13.15 2026-11-28 GenImage 整图生成 / 后续局部编辑配对

- **目标**：制作 10 对「整图生成原图 / 后续局部编辑版」，两图整图真值均为
  AI-generated；原图局部真值 Not tampered，编辑版局部真值 Tampered；保留实际
  编辑区域 mask，供后续 TruFor/Agent 验证。
- **选源**：`dataset/GenImage_q95/eval_dev_manifest_20261102.json` 中 dev split、
  `no_known_use=true` 的生成图；排除近期训练、验证、SFT、固定对照 manifests
  使用的 135 个 GenImage 源；不使用 test split。10 个源图均不同源。
- **配对**：添加 4、删除 3、替换 3；生成器分布 ADM 1、BigGAN 1、Glide 4、
  SD14 1、VQDM 2、Wukong 1。
  - 添加：VQDM 纸箱 FRAGILE 标签、Wukong 衣架价格吊牌、SD14 同图球体裁切、
    Glide 网页正文文本块复制。
  - 删除：BigGAN 细木棍、Glide 文档右栏段落、Glide 页面中部说明块。
  - 替换：ADM 通知单覆盖橙色标签、Glide 左屏替换为中间屏画面、VQDM 文档
    左侧文本块替换右侧文本块。
- **编码/校验**：原图与编辑版都从同一份解码源图出发，Pillow
  `quality=95, subsampling=2, optimize=False, progressive=False`；两图 JPEG
  quantization tables 一致；mask 由编码前逐像素差异生成，mask 外像素变化 0。
- **产出**：`sft_data/genimage_local_edits_20261128/{manifest.json,README.md,
  selection_audit.csv,encode_audit.csv,pairs/**,review/index.html}`；审核页并排
  展示原图、编辑版、mask。新增 `scripts/build_genimage_local_edit_pairs.py` 和
  `tests/test_genimage_local_edit_pairs.py`。
- **边界**：本轮只交付数据、manifest、审核页；未跑 TruFor/Agent/Qwen，未改
  专家权重/阈值，未制作新的训练/验证数据，未碰 test。等人工复核配对效果后再
  跑 TruFor 和 Agent。

### 13.16 2026-11-28 10 对生成/局部编辑：独立 TruFor + Agent

- **输入**：`sft_data/genimage_local_edits_20261128/manifest.json` 的 10 对、
  20 张图；固定当前 high-response 裁剪、PROBE + TruFor 和原版 Qwen3-VL，
  不改规则、不训练。
- **独立 TruFor**：一次批量 20 张，cold 8.62 s（0.43 s/张）；无失败。
  - 编辑版图像级 score>=0.5：**0/10**；IoU>=0.1：**2/10**（p01 0.124、
    p02 0.602）；mask 高响应>=0.1：**2/10**（同为 p01、p02）。
  - 原图 score 误报 **0/10**；原图同 mask 区域定位误报 **0/10**。
  - p05 单列：mask 覆盖 45.5% 面积，score 0.163→0.307，mask mean
    0.017→0.086，IoU 0；大范围删除未形成高响应。
- **Agent**：20/20，0 失败，1012.8 s，peak allocated 21.487 GB；
  每图均调用 PROBE+TruFor（40 次，2.0/图），TruFor 调用 20/20，无“没调用”。
  - 整图 AI-generated：**17/20**（原图 9/10，编辑版 8/10）；错误为 p05
    编辑版（PROBE 0.490→Real）、p07 原图/编辑版（PROBE 0.25→Real）。
  - 编辑版局部 Tampered：**0/10**；编辑版同时 whole AI + local Tampered：
    **0/10**；编辑版局部 Uncertain 0/10。
  - 未编辑原图局部误报：**0/10**；原图局部 Uncertain **2/10**（p01、p03）；
    20 张总体弃权 **0/20**。
- **错因分桶**：
  - `usable_but_missed` **2**：p01（map 高响应 12.4%、IoU 0.124）、
    p02（60.2%、0.602）；Agent 调用了 TruFor 但仍写 local Not tampered。
  - `trufor_not_localized` **8**：p03–p10；其中 p03 score 0.446 接近阈值，
    但 IoU 0.036、mask 高响应 3.9%，仍不足以定位。
  - `agent_not_called` **0**、`detected` **0**、`detected_without_trufor_evidence` **0**。
- **关键读法**：TruFor 的图像级 score 全部未过 0.5；局部 map 只在 p01/p02
  达到可用定位。Agent 的原图/总体分支基本正常（17/20 整图 AI），但局部
  分支 0/10，且 p01/p02 是“有 map 证据、调用了 TruFor、仍漏检”；p05/p07
  是整图分支错误，不是局部误报。
- **产出**：`analysis/trufor/{per_pair.csv,report.md,trufor_analysis.json,trufor_maps/}`；
  `analysis/agent/agent/{records.json,run_end.json,traces/}`；
  `analysis/compare/{per_pair.csv,per_image.csv,comparison.json,report.md,representatives/index.html}`。
- **边界**：只跑独立 TruFor 和当前 base Agent；未改规则、未训练、未扩样。


### 13.17 2026-11-28 EditBench 生成图局部编辑核验

- **问题**：EditBench 能否用于“AI 生成图随后被局部编辑”的评测，且能配齐
  编辑前生成图、实际编辑器输出和区域 mask；优先查官方说明/文件清单/在线样例，
  新增磁盘 <100 MB。
- **官方来源与清单**：
  - 官方项目页 `https://imagen.research.google/editor/`；整包
    `https://storage.cloud.google.com/editbench/editbench.tar.gz` 页面标 379 MB
    （bucket 对象 397,810,521 B）。
  - 公开 bucket `https://storage.googleapis.com/editbench` 共 12,003 个对象、
    11,470,153,777 B；生成子集 120 个 item；`reference_generated` 120、
    `mask_generated` 120；各编辑器/提示类型（`im_*`、`dl2_*`、`sd_*`、`imrm_*`）
    各有输出；`annotations_generated.csv` 120 行。
  - 未下载整包；从 bucket 单取 5 组（5 reference + 5 mask + 5
    `im_generated_mask-rich_1` 输出），raw 14 MB、preview 1.1 MB，合计约 15 MB。
- **角色区分**：`reference_generated` 是完整编辑前生成底图，同时是评分 reference，
  不是编辑后图；`im_generated_mask-rich_1` 是实际 Imagen Editor 输出；`mask_generated`
  是二值编辑 mask。bucket 没有单独的 masked-input 文件；reference + mask 可重建，
  但官方未单独发布。
- **5 组样本**（generated 子集）：
  `eb_gen_029_pig`（row 29, color/common/outdoor）、
  `eb_gen_025_dog`（row 25, color/common/painting）、
  `eb_gen_015_sawfish`（row 15, material/uncommon/indoor）、
  `eb_gen_064_triangle`（row 64, shape/writing/real）、
  `eb_gen_114_three`（row 114, count/writing/painting）。
- **局部编辑核验**：5/5 通过。mask 外平均绝对差 0.58–0.93 级，>5 级像素
  0.13–0.31%；mask 内平均差 50–124，>10 级像素 66–91%；变化区域与 mask 的
  IoU 0.66–0.91。说明实际输出确实是对 reference 的局部编辑，而不是独立样本。
- **结论**：EditBench 可用于该评测，使用 `reference_generated` + `mask_generated`
  + `im_generated_mask-rich_1` 三件套；不能把 reference 当编辑后图。若要求
  mask 外严格 bit-exact，不满足（存在微小编码/边缘差异）；若必须要有独立
  masked-input 文件，也不满足。
- **产出**：`sft_data/editbench_verification_20261128/{manifest.json,report.md,
  sources.csv,previews/**,review/index.html}`；`scripts/verify_editbench_local_edit_samples.py`。
- **边界**：本轮只做数据核验，未跑 TruFor/Agent，未下载整包，未改规则/训练。


### 13.18 2026-11-28 EditBench 5 对：独立 TruFor

- **输入**：`sft_data/editbench_verification_20261128/manifest.json` 的 5 对
  EditBench generated 样本；reference 与 `im_generated_mask-rich_1` 各自从 PNG
  统一转成 JPEG q95（quality=95, subsampling=2），TruFor 只读 JPEG；mask 只用于
  评估定位。沿用 score>=0.5、IoU>=0.1；未安装 PIM，未跑 Agent。
- **结果**：
  - 编辑图 score 检出 **1/5**（`eb_gen_015_sawfish` 0.601）；定位命中
    **4/5**（除 `eb_gen_025_dog`）；检出且定位 **1/5**；mask 高响应>=0.1 **4/5**。
  - 原图 score 误报 **1/5**（sawfish 0.947）；原图 score+定位误报 **0/5**；
    原图 mask IoU>=0.1（不看 score）**1/5**、高响应>=0.1 **1/5**
    （`eb_gen_114_three`，原图 IoU 0.537、高响应 0.788）。
  - 低分但热图覆盖编辑区：`eb_gen_029_pig`（0.115，IoU 0.187）、
    `eb_gen_064_triangle`（0.469，IoU 0.293）、`eb_gen_114_three`
    （0.336，IoU 0.420；但原图同区域已高响应，不能单独当作编辑证据）。
  - `eb_gen_025_dog` score 0.473 接近阈值，但 IoU 0、mask 高响应 0，属于未定位。
- **产出**：`analysis/trufor/{per_pair.csv,per_image.csv,trufor_analysis.json,report.md,
  inputs/,trufor_maps/,previews/,representatives/index.html}`；新增
  `scripts/analyze_trufor_editbench_pairs.py`。`trufor_raw/` 81 MB npz 缓存未保留。
- **边界**：只跑独立 TruFor；未跑 Agent/PIM，未改规则/训练。EditBench mask 外
  非逐位 bit-exact，沿用上一轮核验结论。

### 13.19 2026-11-28 EditBench 5 对：base Agent 对照

- **输入**：同一批 10 张 JPEG-q95（5 reference + 5 `im_generated_mask-rich_1`）；
  当前 base Qwen3-VL Agent，PROBE + TruFor、high-response 裁剪和自主调用不变，
  未改规则、未训练、未安装 PIM。mask 只用于离线评估。
- **运行**：10/10、0 失败，615.6 s；peak allocated 22.723 GB / reserved 23.863 GB；
  专家调用 19 次（9 张 2 次，sawfish 编辑版只调 TruFor 1 次）；TruFor 调用 10/10。
- **结果**：
  - 整图 AI-generated 判对 **7/10**（原图 4/5、编辑版 3/5）；错误 3 张：
    sawfish 编辑版 whole=Uncertain（只调 TruFor），three 原图/编辑版 whole=Real
    （PROBE 0.0908 / 0.1482）。
  - 编辑图局部 Tampered **1/5**（仅 sawfish 编辑版）；编辑图 both **0/5**
    （sawfish 编辑版整图 Uncertain，所以 both 不成立）；编辑图局部 Uncertain
    2/5（pig、three）。
  - 未编辑原图局部误报 **1/5**（sawfish 原图，local Tampered）；原图局部
    Uncertain 1/5（triangle）；其余 3/5 Not tampered。
  - 总体弃权 **0/10**；局部 Uncertain 共 3/10（pig 编辑、triangle 原图、
    three 编辑）。
- **重点案例**：
  - pig 编辑版：TruFor score 0.115、IoU 0.187、mask high 0.191；Agent 仍写
    local Uncertain，报告称“TruFor 分数低且高响应区域可靠性低”，注意到了
    高响应但没有转成 Tampered。
  - triangle 编辑版：TruFor score 0.469、IoU 0.293、mask high 0.293；Agent 写
    local Not tampered，报告称“TruFor 未检测到局部篡改（0.4686）”，没有利用
    热图覆盖。
  - sawfish 原图：TruFor 0.947；Agent 写 local Tampered，报告明确说高响应在
    “Imagen”水印，仍称“足以支持局部编辑”；suspicious_regions 为底部水印
    [944,851,1000,994]，是对未编辑图的局部误报。
  - sawfish 编辑版：local Tampered，但只调 TruFor、whole Uncertain、overall Fake；
    局部正确但没有 both。
  - three 原图/编辑版：PROBE 0.0908/0.1482，整图均 Real；原图局部 Not tampered，
    编辑版局部 Uncertain；是整图分支错误，不是局部误报。
- **产出**：`analysis/agent/agent/{records.json,run_end.json,traces/}`；
  `analysis/compare/{per_image.csv,comparison.json,report.md}`；新增
  `scripts/{run_editbench_agent,compare_editbench_agent}.py`。
  `/tmp/editbench_agent_trufor_raw` 81 MB 缓存删除；项目内 Agent/对比产物约 2 MB。
- **边界**：只跑 base Agent；未改规则/训练/PIM。小样本 5 对，不能当总体结论。

### 13.20 2026-11-30 冻结 base Agent：200 张自主 vs 固定双调用 + SFT 小试清单

- **目的**：在 SFT 前冻结当前管线，在同一 200 张 JPEG-q95 上比较 base 自主调用与
  固定 PROBE→TruFor；复用独立专家分数计算单专家/固定阈值融合基线；整理 24 条
  SFT 小试清单。未改规则、未训练。
- **输入与一致性**：`sft_data/g8_dev_eval_20261110/manifest.json`；200 张
  （110 GenImage + 90 AutoSplice；140 Fake / 60 Real；80 generated /
  60 local tampered / 60 real）。两臂 `config_sha256=9ee30179959b6aae`，
  manifest sha256 `a4b31955…`，prompt sha256 `36dcd418…`，模型
  `Qwen3-VL-8B-Instruct@0c351dd0` BF16 greedy non-thinking，PROBE/TruFor
  权重 sha256 分别 `c8caa9ba…` / `ac1d90e3…`，同一预处理与判读规则。
  固定组 200/200 的强制调用序列均为 probe→trufor。
- **运行**：自主组 200/200、0 失败，8644.9 s，专家调用 378（1.89/图；
  22 张 1 次、178 张 2 次）；固定组 200/200、0 失败，3258.1 s，专家调用
  400（2.00/图）。固定组复用现有 TruFor 缓存，未重算专家。
- **主结果（总体 Real/Fake；弃权计入 200 分母）**：

  | 方法 | 判对/200 | 弃权 | 覆盖率 | 真图误报/60 | 生成图检出/80 | 局部篡改检出/60 |
  |---|---:|---:|---:|---:|---:|---:|
  | 单 PROBE ≥0.5 | 167 (0.8350) | 0 | 1.0 | 10 | 74 | 43 |
  | 单 TruFor ≥0.5 | 100 (0.5000) | 0 | 1.0 | 12 | 11 | 41 |
  | 融合 OR | 172 (0.8600) | 0 | 1.0 | 20 | 74 | 58 |
  | 融合 AND | 95 (0.4750) | 0 | 1.0 | 2 | 11 | 26 |
  | base 自主 | 166 (0.8300) | 8 | 0.9600 | 16 | 74 | 53 |
  | base 固定双调用 | **174 (0.8700)** | 1 | 0.9950 | 18 | 74 | 58 |

  自主组已结案准确率 0.8646；固定组 0.8744。固定组唯一弃权为 Glide
  `GLIDE_1000_200_05_502_glide_00035`（生成图，whole=Real、local=Uncertain）。
- **与基线比较**：base 自主 166 低于单 PROBE 167 和融合 OR 172（有 8 张弃权，
  若只看已结案为 86.46%）；base 固定双调用 174，高于融合 OR 172、单 PROBE
  167、单 TruFor 100，也高于 base 自主 166。固定组比自主组多对 10 张
  （5 real + 5 local）、少对 2 张（均 real），共同对 164 张。
- **SFT 小试清单**：`sft_data/sft_trial_20261130/`，24 条；与 200 张 dev、
  30 张验证集重叠均为 0；决策覆盖 single_expert 2、second_call 14、
  conflict_visual 8。7 条生成图的旧 `Not applicable` 局部目标需改写
  （3 条 → `Not tampered`，4 条 → `Uncertain`），当前仅为 proposal，未写入
  trace。LoRA 目标 q/k/v/o + gate/up/down，rank 16 / alpha 32 / dropout 0.05，
  估算可训练参数 43,646,976；最长样本 11,677 tokens（Midjourney 229），
  `max_length=12000`。未加载 trainer、未训练。
- **产出**：`sft_data/base200_20261130_{autonomous,fixed_dual,baselines,comparison}/`；
  `sft_data/sft_trial_20261130/`；新增
  `scripts/{evaluate_base200_baselines,evaluate_base200_agents,build_sft_trial_list}.py`。
- **边界与下一步**：本轮只冻结 base 与整理清单，未改规则/阈值/trace、未训练。
  等用户确认后，先用最长 3 条做 10 步显存预检，再跑 24×2 epoch 小批训练；
  之后在同一 200 张上比较 SFT 自主与 SFT 固定双调用。当前
  `/root/autodl-tmp` 可用约 2.5 GB。

### 13.21 2026-11-30 新版 LoRA 小试与 30 图独立验证

- **目的**：按 `sft_trial_20261130/relabel_proposal.json` 改写 7 条生成图的
  closing 局部标签，训练 attention+MLP LoRA，并在原来的 30 张独立验证图上
  对照 base 自主与 LoRA 自主。未扩 250 条、未重跑 200 图。
- **轨迹改写**：只替换 7 条生成图的最后一个 assistant turn
  （`<reasoning>` + `<verdict>`）；3 条 `Not applicable → Not tampered`，
  4 条 `Not applicable → Uncertain`。此前的规划/调用 turn、工具返回、附件图片和
  `evidence_chain` 逐项哈希校验未变；原始 `sft_candidates_20261127/` 未修改。
  改写后 24 条最长 **11,849 tokens**（Midjourney 229，5 图），无超 12k。
- **训练配置**：从原版 Qwen3-VL 重新加载；LoRA 目标
  `q/k/v/o + gate/up/down`，rank 16 / alpha 32 / dropout 0.05，BF16，
  `max_length=12000`，SGD lr 1e-3，gradient checkpointing；视觉塔与 PROBE/TruFor
  专家冻结（adapter 的 504 个张量全部位于 `language_model`，无 visual 键）。
- **10 步预检**（最长 3 条）：峰值 allocated **26.898 GB** / reserved
  **27.328 GB**；单步均值 **11.1 s**、最大 **13.224 s**；10/10 无 OOM。
- **正式训练**（24 条 × 2 epoch = 48 步）：loss **1.727938 → 1.520789**；
  单步均值 **9.285 s**、最大 **12.746 s**；峰值 allocated **26.898 GB** /
  reserved **27.334 GB**；adapter `sft_data/sft_trial_20261130/train_24x2/adapter`
  （178 MB）。
- **30 图验证**（同一独立 manifest、同一 prompt/专家/贪心流程，仅 adapter 不同）：

  | 指标 | base | LoRA |
  |---|---:|---:|
  | 总体判对/30 | 25 (0.8333) | 24 (0.8000) |
  | 弃权 | 1 | 2 |
  | 覆盖率 | 0.9667 | 0.9333 |
  | 已结案准确率 | 0.8621 | 0.8571 |
  | 真图总体误报/10 | 2 | 2 |
  | 生成图总体检出/10 | 9 | 9 |
  | 篡改图总体检出/10 | 9 | 8 |
  | 篡改图局部 Tampered/10 | 2 | 4 |
  | 真图局部误报/10 | 0 | 0 |
  | 两分项同时判对/30 | 13 | 15 |
  | 专家调用总数 / 均值 | 58 / 1.933 | 59 / 1.967 |
  | 总耗时 | 1651.5 s | 2938.3 s |
  | 峰值 allocated | 21.768 GB | 23.011 GB |
  | 结案原因 | 30 model_concluded | 29 model_concluded + 1 budget_exhausted |

- **补调**：base→LoRA 只增加 1 条调用，无减少。`Midjourney 487` 从
  仅 TruFor 1 次变为 TruFor→PROBE 2 次，整图分项由 Uncertain 修正为
  AI-generated，但总体原本已是 Fake；`Wukong 86` 两臂仍只调 TruFor，
  整图分项仍为 Uncertain。补调有 1 个正向例子，未形成系统性改善。
- **结案**：LoRA 在 `autosplice 43686` 上 7 个模型轮次反复调用已测专家，
  最终 **budget_exhausted**、总体 Uncertain；base 同图 2 次调用、3 轮，判 Fake。
  LoRA 另多 1 条弃权（`Real a383`），覆盖率 93.33% 低于 base 96.67%。
- **证据判读**：LoRA 的局部 Tampered 从 2 提到 4，新增
  `autosplice 41993`（TruFor 0.8163）、`autosplice 42958`（TruFor 0.9991），
  两例从 Uncertain 改为 Tampered；但同一“高 TruFor→Tampered”倾向也把生成图
  `Glide 806`（TruFor 0.6297）写成局部 Tampered（生成图局部误报 2→3）。
  低 TruFor 的两例反而更保守：`autosplice 56086`（0.2564）和 `Real a383`
  （0.2699）从 Not tampered 改为 Uncertain；`Real d1b`（0.5338）则从
  Uncertain 改为 Not tampered/Real，是唯一新判对。
- **结论**：本轮 LoRA **没有改善总体判对**（25→24），且多 1 次弃权、1 次
  预算耗尽、耗时约 1.8 倍；局部 Tampered 检出 2→4、两分项同时判对 13→15
  是正向信号，但伴随生成图局部误报 +1 和对低 TruFor 的过度保守。30 图样本小，
  1 张总体差异不足以说明稳定优劣；暂不扩 250 条、不重跑 200 图。
- **产出**：`sft_data/sft_trial_20261130/{rewritten/**,profile_10step/**,train_24x2/**,validation_independent/**,execution.json}`；
  新增 `scripts/{rewrite_sft_trial_traces,compare_sft_trial_validation}.py`，
  修改 `scripts/train_lora_candidate_smoke.py`。
- **边界与下一步**：本轮做到 30 图验证为止。若继续，优先修 LoRA 的结案循环
  （重复调用已测专家）和低 TruFor 的过度保守，并在训练集中补足
  “生成图局部 Not tampered / 高 TruFor 但无内容变化”的判例；是否继续需另行确认。

## 14. 快速判定与深度判定（2026-11-30 计划）

### 14.1 设计目标与两种模式

图像取证 Agent 对外提供 **快速判定（fast）** 与 **深度判定（deep）** 两种请求。
两者共用同一 Qwen、同一专家工具池和同一控制器；差别只在用户需要的输出，以及
证据查到什么程度可以结案。模型先看图像，根据请求和图像疑点选择第一个专家，
再根据真实返回的证据决定结案、补测或复核；调用顺序由模型自主选择，不写死。

- **PROBE**：整图 AI 生成证据（整图来源分项）。
- **TruFor**：局部异常分数、异常图、可靠性图（局部编辑分项）。
- **第三位局部专家**：用于复查 TruFor 的模糊、冲突或定位不清结果。PIM 是候选，
  但权重获取和环境适配目前受阻；是否接入由独立对照决定，不预设。

整图来源和后续局部编辑是两个独立分项。拍摄图和 AI 生成图都可能再被局部编辑。
整图 AI 生成或局部篡改任一项有充分证据，即可支持总体 Fake；证据不足时允许
Uncertain。

**快速判定**只回答总体真假，输出 Real / Fake / Uncertain 和一句简短依据。
一位适用的专家给出强信号，且模型结合图像确认该证据足以支持结论时，即可结案。

- 图像看起来正常、没有具体局部疑点时，可先调 PROBE；整图生成证据充分即判
  Fake。PROBE 低分只减弱整图生成嫌疑，模型再结合图像判断是否需要查局部。
- 图像已有具体区域可疑时，可先调 TruFor；异常图、可靠性图和原图中的编辑迹象
  指向同一区域时，可凭局部篡改证据直接判总体 Fake，整图来源留为未确认。
- 高响应只落在水印/边缘、热区与可疑内容不吻合，或证据仍有歧义时，由模型决定
  调用另一位局部专家复核，还是用 PROBE 查整图来源。
- 快判保留模型自主选择；用跨数据集总体正确率、弃权率、实际调用次数和端到端
  耗时评价。

**深度判定**输出总体结论、整图来源、局部编辑判断、可定位证据和详细说明。
发现局部编辑时写清可疑区域、专家发现及其如何支持判断；两位局部专家意见不一致
时，结合响应位置、可靠性和原图内容解释分歧。模型根据剩余疑点决定是否补测；
结案时对每个仍可用但未调用的专家，简要说明它能补充什么、为什么本案可以跳过，
理由要结合具体图像和已有证据。遇到工具失败或预算耗尽，说明哪一项仍未确认。
在分项结论和证据记录之后写一段连贯的综合说明，把关键观察、证据之间的关系、
最终判断和剩余不确定性讲清楚。

### 14.2 可复用能力与接口落点

现有可直接复用的部分：

- `main.build_pipeline`、`mllm/qwen3_client.py`：同一 Qwen3-VL-8B-Instruct，
  同一贪心 non-thinking、`max_new_tokens=1024`。
- `state_machine/controller.py`：工具执行、证据链、去重、预算、
  `EvidenceLedger`、`coverage`/`certainty` 校正、`halt` 策略。
- `mllm/message_builder.py`：法证 prompt；`mllm/fixed_dual.py`：固定调用对照。
- `utils/parser.py`、`utils/coverage.py`、`utils/certainty.py`、
  `utils/review_store.py`、`utils/logger.py`：解析、分项校验、落盘和复核页。
- `scripts/g8_dev_eval.py`：批次、断点、manifest、trace、review 页面和
  config identity 的现成骨架。

计划新增/改造的落点：

1. **请求模式传递**：在 `build_pipeline` / `ForensicStateMachine` / `SessionLogger`
   / batch meta 中增加 `request_mode: fast|deep`，写入每条 trace 和批次身份；
   CLI 与复核页显式显示模式。模式只改变输出 schema、prompt SOP 和结案检查，
   不改变专家执行、去重、预算和证据记录。
2. **两种模式的结案检查**：fast 只校验总体 `verdict` + 一句 `report`，不要求
   whole/local 分项齐全，也不运行 deep 的 whole/local coverage 规则；deep 沿用
   现有 whole/local/overall 三项、`coverage`、`certainty`、证据覆盖和综合说明
   校验。两者共用 duplicate/budget/ledger 检查。需要避免 fast 被 deep 规则
   强制要求未测量的分项。
3. **深判综合说明**：在 deep verdict 中增加独立的 `synthesis` 字段（或等价的
   结构化段落），要求位于分项结论和证据记录之后；fast 只保留一句 `report`。
   输出校验只检查 deep 的 `synthesis` 非空且引用已有证据，不把 fast 的空
   whole/local 当成缺陷。
4. **第三位专家**：先作为可选工具加入工具池，不改变现有两位专家的语义；
   是否默认暴露给模型由独立对照结果决定。工具名、分数语义、可靠性和预处理
   必须先登记，再进入 prompt。

### 14.3 分阶段实施

**实施顺序以 §14.8 为准（2026-11-30 调整）**：专家能力接口解耦排在第三位
专家接入和下一轮 SFT 之前；候选专家独立评测可与接口解耦并行，但不进入默认
工具池。以下步骤保留为原详细清单，冲突处以 §14.8 的顺序为准。

**第 1 步：管线能力梳理与模式接口**

- 做什么：核对 `build_pipeline`、FSM 初始化、prompt builder、verdict parser、
  coverage/certainty、logger、review 页和 `g8_dev_eval` 的调用链；列出
  `request_mode` 需要经过的每个函数和落盘字段；确定 fast/deep 共用的检查与
  分叉的检查；确定 deep `synthesis` 在 verdict/证据之后的位置。
- 交付：一份接口清单（函数、参数、schema、落盘字段、兼容性影响）和最小改动
  范围；不写死 prompt 文案，先给出 fast/deep 的字段契约。
- 验收：用 mock 或纯 CPU 测试证明同一会话可以带 `request_mode` 落盘；fast 不
  触发 deep 分项校验，deep 仍触发；旧批次不带模式时按 deep 兼容读取。

**第 2 步：43686 格式冲突修复 + 双模式原型**

- 先修 43686：`certainty_note` 与 `coverage_note` 要求 `<reasoning>` +
  `<verdict>`，与 `Parser.validate_tag_structure` 对齐；可选的防御性补丁是
  重复/无效动作轮不单独吃掉最后一个 `MAX_MODEL_TURNS`。加回归测试：certainty
  纠错后的裸 verdict 不再触发两次格式重试并回退成重复调用。
- 再用现有 PROBE + TruFor 落地双模式原型。小样本至少覆盖：
  1. 单 PROBE 足够：生成图整图 AI-generated，总体 Fake；
  2. 单 TruFor 足够：局部 Tampered，总体 Fake，整图留 Uncertain；
  3. 有疑点补测：第一位专家返回模糊/冲突，补第二位专家后结案；
  4. 同一张图 fast 与 deep 采取不同调用路径（fast 早停，deep 补测并写综合说明）。
- 交付：fast/deep prompt、verdict schema、控制器分支、批次脚本和逐条 review；
  4 类路径各至少 2 条可复现 session。
- 验收：两模式输出字段正确；fast 不因缺 whole/local 被拒；deep 有非空
  `synthesis`；无重复调用导致的预算耗尽；同一图两种模式的调用路径差异可解释。

**第 3 步：第三位局部专家独立评测（与第 2 步并行）**

- 先复用已核验的 5 对 EditBench，对照 TruFor；再用本轮补齐的 EditBench 开发集
  （20 对）和 AutoSplice 复核。PIM 继续作为候选，不在权重/环境未解决前接入。
- 比较：编辑区定位（mask 内响应、IoU/覆盖率）、未编辑图误响应、TruFor 模糊/
  冲突/漏检案例中候选专家实际补到了哪些；同时记录调用成本和预处理差异。
- 交付：候选专家 vs TruFor 的逐对表、补检案例、是否接入的建议；不改变默认
  工具池。
- 验收：同一批图、同一 mask、同一评分口径；候选专家至少在一个明确子集上补到
  TruFor 的漏检，且未编辑图误响应不显著恶化，才进入接入讨论。

**第 4 步：评测矩阵**

- **快判**：与单 PROBE、单 TruFor、固定双调用、固定阈值融合（OR/AND）比较
  总体真假、弃权、实际调用次数和端到端耗时；同一输入、同一专家缓存口径。
- **深判**：与同一 Qwen、同一专家池的固定调用组比较整图/局部判断、定位、
  证据说明质量和调用成本；重点看综合说明是否引用真实证据、是否解释工具取舍。
- **阶段**：先小样本（覆盖四类路径）验证 schema 和流程，再用原 200 图做开发
  回归；跨数据集泛化用独立留出数据评价，不与开发集混报。
- **耗时**：同一 TruFor/PROBE 缓存、同一 batch 口径；分别报模型生成、专家调用
  和总 wall time，避免把冷启动算进单图。
- 验收：每个指标有分母和弃权口径；fast 与二值基线比较时同时给 coverage；
  deep 的解释质量要有逐条人工/规则核对，不只算字段非空。

**第 5 步：SFT 轨迹**

- 从 Base 双模式原型的错例准备轨迹，至少覆盖：证据够时结案、有疑点时补测、
  深判时解释工具取舍并综合证据。
- 审核单专家结案案例时，回放到第一位专家返回的位置，保留其他专家可用，让
  模型自行选择停或继续；再依据当时可见的证据审核结案理由，不能拿后来补测的
  证据倒推。
- 后续沿用已跑通的 attention + MLP LoRA（q/k/v/o + gate/up/down，rank 16 /
  alpha 32）做小试；验证后用同一个 adapter 比较自主与固定调用。
- 验收：训练源与 200 图开发集、30 图验证集、EditBench 开发/留出集隔离；
  单专家轨迹的停止理由必须只引用第一位专家返回时的证据。

### 14.4 评测矩阵（落地表）

| 模式 | 对照组 | 主指标 | 次指标 | 数据 |
|---|---|---|---|---|
| fast | 单 PROBE / 单 TruFor / 固定双调用 / OR / AND | 总体判对、弃权、coverage | 调用次数、wall time、分数据集正确率 | 小样本 → 200 dev → 独立留出 |
| deep | 同 Qwen/专家池固定调用 | 整图/局部判对、定位 | 综合说明质量、工具取舍解释、调用成本 | 小样本 → 200 dev → 独立留出 |
| 第三专家 | TruFor | 编辑区定位、未编辑误响应 | 补检漏检数、成本 | 5 对 → 20 对 EditBench dev → AutoSplice |

所有对照共用同一图像输入、同一专家权重/预处理、同一缓存；fast 与二值基线比较
时，弃权计入分母并单列。

### 14.5 EditBench 生成子集数据

目标：补齐 EditBench generated 子集的 120 对，用于第三位局部专家对照和深判
评测。现有 5 对已核验样本复用；其余从官方 bucket 按 `annotations_generated.csv`
补齐 `reference_generated`、`im_generated_mask-rich_1`、`mask_generated` 三件套。
原始 PNG 和 mask 保留；编辑前后图按上一轮配置转 JPEG-q95（quality=95,
subsampling=2）。按生成底图分组：已有 5 对 + 新增 15 对为开发集（新增优先照片
风格和较小编辑区域），其余约 100 对为留出评测集；两组均不进入 SFT 训练集。
清单记录样本 ID、官方来源、前后图/mask 路径、mask 占比、配对状态和 dev/holdout
归属；开发集提供并排预览。

**2026-11-30 落地结果**

- 官方 `annotations_generated.csv` 120 行；实际可用 **120 对**，缺失/无法配对
  **0 对**。每对均含 `reference_generated`、`im_generated_mask-rich_1`、
  `mask_generated` 三件套。
- **开发集 20 对**：已有核验 5 对 + 新增 15 对。scene 分布为
  real 9（新增 8 + 已有 triangle）、indoor 5（新增 4 + 已有 sawfish）、
  outdoor 4（新增 3 + 已有 pig）、painting 2（已有 dog/three）；
  writing/letter 类控制在 5/20，mask 占比 0.0895–0.3773。
- **留出集 100 对**：其余可用对；不参与调参，用于跨数据集泛化。
- 严格局部编辑核验：**117/120** 通过上一轮阈值。3 对为阈值边缘但配对有效：
  `eb_gen_091_letter_style_painting`（holdout，小/文本编辑，IoU 0.439）、
  `eb_gen_109_sloth`（holdout，大 mask，mask 外 >5 级 1.15%）、
  `eb_gen_112_letter_style_real`（dev，小/文本编辑，IoU 0.352）。
- JPEG-q95：已有 5 对直接复制
  `sft_data/editbench_verification_20261128/analysis/trufor/inputs/` 的原评测输入
  （逐字节相同）；其余 115 对从 PNG 转换，quality=95、subsampling=2、
  optimize=False、progressive=False。原始 PNG 与 mask 保留。
- 数据路径：
  - 根目录 `sft_data/editbench_generated_20261130/`
  - 原始 PNG `raw/{reference_generated,mask_generated,im_generated_mask-rich_1}/`
  - q95 输入 `inputs_jpeg_q95/<sample_id>__{original,edited}.jpg`
  - mask `masks/<sample_id>__mask.png`
  - 开发集预览 `previews/`、`review/index.html`
  - 清单 `manifest.json`、`sources.csv`、`dev_ids.txt`、`holdout_ids.txt`、
    `availability.csv/json`、`report.md`
- 磁盘：raw 约 346.7 MB，q95 约 71.2 MB，mask 0.4 MB，预览 2.2 MB，目录合计
  约 423 MB。
- 用途：开发集用于第三位局部专家对照、fast/deep 小样本原型和深判评测；留出集
  用于跨数据集泛化。两组均不进入 SFT 训练集。
- 本地审核入口：`sft_data/editbench_generated_20261130/review/index.html`
  与 `previews/`；如需完整原始数据，下载整个
  `sft_data/editbench_generated_20261130/` 目录。

### 14.6 2026-11-30 双模式原型与 43686 回归

- **request_mode 传递**：`main.build_pipeline(..., request_mode="fast"|"deep",
  adapter_path=None)` → `ForensicStateMachine(request_mode=...)` → `SessionLogger`
  初始用户指令 + trace `metadata.request_mode` → prompt builder 的 fast/deep
  分支 → verdict schema / coverage / certainty / synthesis / 落盘。旧调用不带模式
  时默认 `deep`；旧 trace 无 `request_mode` 按 deep 读取。
- **快判接口**：只输出 `verdict`（Real/Fake/Uncertain）+ 一句 `report`；不输出
  whole/local/suspicious_regions/synthesis/certainty。控制器仍保留工具执行、证据
  账本、去重、预算和结案前补测；**不运行** deep 的 coverage/certainty/synthesis
  纠错。实测 fast 单 PROBE / 单 TruFor 均为 2 个模型轮次、1 次专家调用。
- **深判接口**：保留 whole/local/overall、suspicious_regions、certainty、report，
  新增非空 `synthesis`；保留 coverage/certainty 纠错，新增一次 synthesis 纠错。
  实测 ADM/BigGAN 深判 2 次调用、4 轮：先 PROBE，因未测局部被 coverage 纠错，
  再 TruFor，最后带 synthesis 结案。
- **43686 回归**（LoRA adapter，deep）：

  | 版本 | 模型轮次 | 实际专家调用 | 重复跳过 | 格式尝试/非法 | 结案 | 判定 |
  |---|---:|---:|---:|---:|---|---|
  | 修复前（2026-11-30 旧 fast/deep prompt） | 7 | 2 | 1 | 10 / 2（第 6 轮两次裸 verdict） | budget_exhausted | Uncertain |
  | 修复后（本轮） | 3 | 2 | 0 | 3 / 0 | model_concluded | **Fake**（whole=AI-generated, local=Uncertain） |

  修复后 `coverage_check=pass`、`synthesis_check=pass`，格式最终 attempt 有效；
  PROBE 0.7215 支持整图 AI-generated，TruFor 0.5618 可靠性不足故局部 Uncertain，
  总体由整图来源判 Fake。
- **小批 10 条**（`sft_data/dual_mode_20261130/prototype_20261130_221305/`）：

  | 类别 | sample | 模式 | 实际调用顺序 | 判定 | 轮次/调用 | 结案依据 |
  |---|---|---|---|---|---:|---|
  | 单 PROBE | `genimage__ADM__422_adm_85__q95` | fast | probe | Fake | 2/1 | PROBE 0.9998，整图 AI-generated；局部未测 |
  | 单 PROBE | `genimage__BigGAN__258_biggan_00143__q95` | fast | probe | Fake | 2/1 | PROBE 0.9913，整图 AI-generated；局部未测 |
  | 单 TruFor | `autosplice__43680__1__q95` | fast | trufor | Fake | 2/1 | TruFor 0.9975，局部篡改强；整图未测 |
  | 单 TruFor | `autosplice__42724__0__q95` | fast | trufor | Fake | 2/1 | TruFor 0.973，局部篡改强；整图未测 |
  | 补测 | `autosplice__45359__2__q95` | fast | probe→trufor | Fake | 3/2 | PROBE 0.935 + TruFor 0.743；局部候选 |
  | 补测 | `autosplice__50536__0__q95` | fast | probe→trufor | Uncertain | 4/2 | PROBE 0.516、TruFor 0.652 且可靠性低，证据不足 |
  | 同图 fast | `genimage__ADM__422_adm_85__q95` | fast | probe | Fake | 2/1 | 与单 PROBE 同路径 |
  | 同图 fast | `genimage__BigGAN__258_biggan_00143__q95` | fast | probe | Fake | 2/1 | 与单 PROBE 同路径 |
  | 同图 deep | `genimage__ADM__422_adm_85__q95` | deep | probe→trufor | Fake | 4/2 | whole AI-generated / local Not tampered；synthesis 通过 |
  | 同图 deep | `genimage__BigGAN__258_biggan_00143__q95` | deep | probe→trufor | Fake | 4/2 | whole AI-generated / local Not tampered；synthesis 通过 |

- **快判校准发现**：模型默认先调 PROBE；首轮 fast 在 `autosplice 43680` 上
  PROBE 低分直接判 Real，且 41859/45359 在已有局部疑点时仍只调 PROBE。把 fast
  提示改为“具体局部异常时第一次动作必须是 TruFor；PROBE 低分不能单独支持
  总体 Real；TruFor 高响应可在整图未测时支持总体 Fake”后，才得到上表的单
  TruFor 与补测路径。该风险仍需在更大样本上验证，不能把 fast 当前行为当作稳定。
- **深判观察**：ADM/BigGAN 首次只调 PROBE 就给出 Fake，coverage 强制补 TruFor；
  最终 synthesis 能引用两个测量并说明未调用专家（实际无其他专家）。深判仍会
  因 coverage 纠错多花 2 轮，需在后续小批统计。
- **产出**：`sft_data/dual_mode_20261130/{prototype_20261130_221305,regression_20261130_221807}/`；
  探路运行（`prototype_20261130_215826`、`fast_*`）保留作校准记录。
  新增 `scripts/run_dual_mode_prototype.py`；修改
  `main.py`、`state_machine/controller.py`、`mllm/message_builder.py`、
  `utils/logger.py`、`utils/certainty.py`、`utils/coverage.py`；
  新增 `tests/test_request_mode_prompt.py`。
- **边界**：本轮只做双模式小批和 43686 回归；第三位专家、200 图对照、SFT
  仍未执行，等后续单独推进。

### 14.7 2026-11-30 20 图 fast/deep 配对对照

- **样本**：8 对 AutoSplice 同源 q95（真图 + 局部篡改）：
  `72394`（mask 1.06%）、`55810`（3.02%）、`53693`（3.03%）、`41145`（3.04%）、
  `67038`（3.03%）、`54540`（3.05%）、`59071`（3.07%）、`55526`（3.01%）；
  4 张 GenImage generated：ADM 508、BigGAN 538、Midjourney 165、SD15 352。
  8 对源 ID 已排除 200 dev、30 验证和 24 条 SFT 训练源；4 张生成图取自 200 dev。
  EditBench 100 对留出集未使用。
- **协议**：每张图独立 session；fast 与 deep 各跑一次；同一 Base Qwen、PROBE、
  TruFor、prompt/规则；TruFor 先预取同一缓存，PROBE 每 session 重算；pair/mask
  只在离线报告使用，不进入模型输入。
- **结果**：

  | 指标 | fast | deep |
  |---|---:|---:|
  | 总体判对/20 | 10 (50.0%) | 12 (60.0%) |
  | 弃权 | 3 | 3 |
  | coverage | 0.85 | 0.85 |
  | 真图误报/8 | 2 | 3 |
  | 篡改图总体漏检/8 | 7 | 5 |
  | 生成图检出/4 | 4 | 4 |
  | 调用总数/均值 | 22 / 1.10 | 40 / 2.00 |
  | 总耗时/均值 | 361.9 s / 18.09 s | 1057.1 s / 52.85 s |

  fast 比 deep 少 18 次调用（45.0%）、少 695.2 s（65.8%）。
- **快判低 PROBE 提前判 Real**：8 张篡改图中 5 张 fast 在 PROBE<0.5 时判 Real
  （55810、53693、41145、67038、55526）。deep 补测后 55810/67038 改为 Fake
  （TruFor 0.987/0.991），53693/55526 改为 Uncertain（0.552/0.987），
  41145 仍 Real（0.549）。补测挽回 2/5，2 张降为弃权，1 张仍漏检。
- **深判额外调用**：deep 比 fast 多调用 18/20 条，总体结论改变 8 条：
  - 改对：55810、67038（Real→Fake，TruFor 高响应）、54540（Uncertain→Fake）。
  - 改错：72394（Uncertain→Real，两个测量都低）、59071 authentic
    （Uncertain→Fake，PROBE 0.773 假阳性）、59071 forged（Fake→Uncertain，
    6 轮/79 s，TruFor 0.938 但低可靠候选）。
  - 只完成分项/仍错：53693、55526（Real→Uncertain），41145（仍 Real）。
  - 结论不变但调用更多：12 条。
- **综合说明**：55810/67038 正确区分“PROBE 低分整图真实 + TruFor 高响应局部
  篡改”；54540/59071 authentic 正确分出 local Not tampered，但仍把 PROBE 高分
  当作整图 AI-generated，总体误报；59071 forged 正确指出高响应是低可靠候选而非
  证明，但最终弃权；72394 两个测量都低，deep 仍判 Real 且 coverage failed；
  55526 识别 TruFor 高响应但要求具体内容证据，最终 Uncertain。
- **结论**：fast 更便宜，但局部召回明显不足；deep 只带来 +2 总体，且出现新的
  真图误报和两处改错。不能据此认为 deep 已稳定优于 fast；下一步应优先修
  “PROBE 假阳性/低分 Real”和“高 TruFor 但无内容证据”的判读，再扩样本。
- **产出**：`sft_data/dual_mode20_20261130/{manifest.json,fast/,deep/,independent_scores.json,per_image.csv,comparison.json,report.md}`；
  运行日志 `sft_data/dual_mode20_20261130_run.log`。
- **边界**：本轮只做这 20 张；未改规则、未扩 200 图、未训练。

### 14.8 实施顺序调整与专家能力接口（2026-11-30）

§14.7 的 20 图 fast/deep 对照保留为**接口改动前基线**，不重跑、不改写；
后续回归若数值变化，只能归因于接口改动，不能把基线追认成新接口的结果。

**调整后的顺序**：

1. **专家能力接口解耦（本轮）**：提示词、调用路由、结案检查和固定调用基线
   改走“能力 + 稳定调用 ID”；注册配置负责把调用 ID 绑定到具体专家。
2. **接口回归（本轮）**：从已有小批选代表图，覆盖单整图工具、单局部工具、
   补测和深判结案路径；只比较工具调用、证据引用和结论是否变化。
3. **候选专家独立评测（可并行）**：候选专家继续按既有样本独立对照，
   不进入默认工具池；评测结果不因接口改动而改写。
4. **第三位专家接入**：排在接口解耦之后；接入时只新增调用 ID 与绑定，
   不把专家名写回提示词、路由或结案检查。
5. **快判低全局分提前判 Real 的独立改进**：排在接口回归之后，作为独立
   判读改进项验证；不在接口改动里顺手改阈值或提示策略。
6. **下一轮 SFT**：排在接口解耦、接口回归和判读改进之后。
   训练源继续与 200 图开发集、30 图验证集、EditBench 开发/留出集隔离。

**接口边界**：

- 模型看到的是可用工具清单：稳定调用 ID、能力类型、能力说明和该工具能提供的
  证据；模型不需要知道后台 Python 类或权重文件名。
- 注册配置维护 `调用 ID -> 实际专家 source_name`。后台证据 token 保留实际专家、
  原始分数、方向、阈值和适用条件；模型可见包使用调用 ID 和能力。
- 整图能力回答整图来源；局部能力回答编辑与定位。两个局部工具可以有独立调用
  ID、调用状态和证据归属；模型可以只用其中一位，并说明为什么跳过另一位。
- 深判局部分项按“是否已有任一有效局部测量”判断覆盖，不要求把同类工具全部
  调用一遍。
- 旧记录里的实际专家名和旧工具名仍可解析回调用 ID，保证历史 trace 可读；
  新记录同时写调用 ID、能力与实际专家。

**本轮验收**：mock 替换一个局部专家绑定后能正常调用，且两个局部工具的状态与
证据不混淆；再用已有小批的代表图回归单整图工具、单局部工具、补测和深判结案
路径，报告调用、证据引用和结论变化。本轮保持现有专家、阈值和判读策略不变。

**2026-11-30 落地结果**

- **注册表**：新增 `experts/capability_registry.json` 和
  `experts/capabilities.py`。每条工具登记 `call_id -> expert source_name`、
  `capability`（`whole_image_origin` / `local_manipulation`）、排序、
  可选 `model_note`/`artifacts`/`aliases`。默认绑定：
  `probe/npr/univfd/freq/noise/jpeg -> whole_image_origin`，
  `trufor -> local_manipulation`。
- **模型可见层**：提示词动作段只出现调用 ID、能力说明和该工具能提供的证据；
  证据包新增 `capability`，`expert` 改为调用 ID。后台 token 同时保留
  `source`（实际专家）、`call_id`、`capability`、`raw_metric`、方向/阈值。
- **调用路由**：控制器按注册表把 `<call_x>` 路由到 source；旧 trace 没有
  `call_id` 时按 `source` 反查调用 ID。`Parser` 接受注册表新增的调用 ID，
  旧白名单仍保留。
- **结案检查**：coverage 按能力判断；局部问题只要**任一**服务的局部工具有效
  测量即覆盖，不要求同类工具全部调用。两个局部工具在状态提示中分行显示各自的
  调用状态和 evidence_id；深判 synthesis/局部分项检查改为按局部能力触发。
- **固定调用基线**：`FixedDualMLLM` 默认从注册表取“一个整图 + 一个局部”的
  调用 ID，不再写死 probe/trufor。
- **兼容**：旧记录中的 `probe_dino_expert` / `trufor_expert`、旧工具名和
  旧 evidence token 仍可解析；新 trace 额外记录 `available_tools`、
  `tool_bindings`、`untried_tools`、`failed_tools`。
- **Mock 验证**（`tests/test_capability_registry.py`，3 条）：
  `trufor` 改绑 `second_local_expert` 后，模型调用 `<call_trufor>` 到达新专家；
  模型可见 `expert=trufor`，后台 `source=second_local_expert`；
  同时服务 `trufor` 与 `local_b` 时，两者状态、evidence_id、原始分数独立，
  只测一位即可覆盖局部问题。
- **小批回归**：`sft_data/capability_regression_20261130/regression_20261130_capability/`
  用 Base Qwen、原阈值/判读策略跑 4 条代表路径：

  | 路径 | 样本 | 模式 | 基线调用 | 新调用 | 证据引用 | 结论 |
  |---|---|---|---|---|---|---|
  | 单 PROBE | ADM 422 | fast | probe | probe | 同 | Fake→Fake |
  | 单 TruFor | 43680_1 | fast | trufor | trufor | 同 | Fake→Fake |
  | 补测 | 45359_2 | fast | probe→trufor | probe | 少一条 | Fake→Fake |
  | 深判结案 | ADM 422 | deep | probe→trufor | 同 | 同 | Fake→Fake |

  3/4 路径调用、证据引用和结论均未变；补测路径在新提示词下提前结案，少一次
  TruFor 调用，总体结论不变。该变化是接口措辞带来的行为差异，需在快判策略
  验证中单独复查，不能归因于阈值或控制器规则。

**以后新增或替换专家要改哪些地方**

1. 在 `experts/capability_registry.json` 增加或替换 `tools` 条目：
   稳定 `call_id`、实际 `expert` source_name、`capability`、排序；局部工具可写
   `model_note`、`artifacts`、`aliases`。一个 source 只能绑定一个调用 ID。
2. 在 `main.build_pipeline`（或直接构造 FSM 的调用方）实例化专家，并以
   source_name 放进 `experts`；显式 `tools=` 使用调用 ID。真实会话不静默缩减
   工具箱。
3. 整图工具若需要方向/阈值/覆盖条件，在 `experts/score_semantics.json` 登记；
   局部工具至少要在 token 里带 `threshold`，否则 evidence pack 用固定诊断阈值
   并明确写出。模型可见说明仍由能力注册表生成，不把专家产品名写回提示词。
4. 提示词、调用路由、coverage/certainty/synthesis 和固定调用基线**不需要**
   改。只有新增一种能力（不是同类新工具）时，才需要新增能力定义并扩展这些
   按能力分支的检查。
5. 加两条测试：换绑后 `<call_x>` 到达新专家；同能力两个工具的状态和证据不
   混淆。旧 source 名/旧 trace 仍要能解析。

**快判策略下一步怎么验证**

- 先保持接口固定，不混入第三位专家或 SFT；以 §14.7 的 20 图结果为改动前基线，
  只改快判判读规则，不动阈值、专家和控制器。
- 第一轮用定向子集：5 张“PROBE 低分但局部篡改”的伪造图
  （55810、53693、41145、67038、55526）+ 同源真图 + 4 张生成图；每个变体只改
  一条规则（例如“整图低分不能单独判 Real，局部未测时需补测或 Uncertain”），
  同一 TruFor 缓存、同一贪心解码。
- 指标：总体判对、真图误报、篡改漏检、弃权（计入分母并单列）、实际调用次数、
  端到端耗时；必须同时报告“补测路径是否仍会提前结案”（本轮回归已出现一次）。
- 定向子集稳定后才回到 20 图，再考虑 200 图开发回归；EditBench 100 对留出集
  继续不动。快判规则未通过小批前，不扩样本、不训练。
- 2026-12-01 已按这一顺序跑完 20 图 Real 结案对照，结果见 §14.9：Real 漏检
  6→4，但减少的 2 张全部转为弃权，总体判对不变，调用 +10、耗时 +151.4 s。
  下一步先处理“高/中 TruFor 候选但无内容证据”的 Real 判读，再决定是否继续
  收紧 Real 结案条件。

### 14.9 2026-12-01 快判 Real 结案条件 20 图对照

- **目的**：只改快判“准备判 Real”时的结案检查，验证能否减少全局专家低分后
  过早判真导致的局部篡改漏检。深判、第三位专家、200 图和 SFT 均未改。
- **样本/口径**：沿用 §14.7 的原 20 张 JPEG-q95（8 对 AutoSplice + 4 张
  GenImage）；同一 Base Qwen `0c351dd0`、PROBE、TruFor、阈值、轮数/调用预算
  和 `sft_data/dual_mode20_20261130/trufor_raw` 缓存。两组各 20 个独立 session。
  本轮 baseline 是接口解耦后的当前 fast 版本，不是 §14.7 的旧 fast；两组只在
  本轮内比较，不和 §14.7 的数值直接相减。
- **基线**：解耦后的当前版本，`fast_real_guard=False`。对照组
  `fast_real_guard=True`，只在模型准备判 Real 时增加一次结案检查：
  整图来源测量为低分、局部能力工具仍可调用且未测量时，提示模型结合图像判断
  局部编辑是否仍是影响结论的疑点；可补测、可说明理由后维持 Real、也可判
  Uncertain。检查不提供标签，不改变首轮看图/自主选工具规则；Fake 结案不触发。
- **结果**：

  | 指标 | baseline | guard | 变化 |
  |---|---:|---:|---:|
  | 总体判对/20 | 11 (55.0%) | 11 (55.0%) | 0 |
  | 弃权 | 0 | 2 | +2 |
  | coverage | 1.00 | 0.90 | -0.10 |
  | 真图误报/8 | 3 | 3 | 0 |
  | 篡改图检出/8 | 2 | 2 | 0 |
  | 篡改图 Real 漏检/8 | 6 | 4 | -2 |
  | 生成图检出/4 | 4 | 4 | 0 |
  | 调用总数/均值 | 20 / 1.00 | 30 / 1.50 | +10 |
  | 总耗时/均值 | 319.3 s / 15.96 s | 470.7 s / 23.54 s | +151.4 s |
  | guard 触发/跟进 | — | 11 / 10 | — |

- **历史漏检 5 张**（以本轮 baseline 为准）：

  | sample | baseline | guard | 类别 |
  |---|---|---|---|
  | `55810_forged` | Real | Uncertain | 改为弃权 |
  | `67038_forged` | Real | Uncertain | 改为弃权 |
  | `53693_forged` | Real | Real | 仍漏检（TruFor 0.552） |
  | `41145_forged` | Real | Real | 仍漏检（TruFor 0.549） |
  | `55526_forged` | Real | Real | 仍漏检（TruFor 0.987） |

  另有 `72394_forged` 仍为 Real，所以篡改图 Real 漏检从 6 降到 4。
  **补测后判对 0，改为弃权 2，仍漏检 3**；没有一张历史漏检改为 Fake。
- **首轮疑点**：20/20 的首轮 planning 都写 `Suspected Region: none` 和
  “无明显异常/无明显局部编辑”；没有一张在首轮提出具体局部疑点。因而 guard
  的补测主要由低整图分触发，而不是视觉局部疑点；首调工具仍全部是 probe。
- **成本**：多调用 10 次，其中真实图 4 次、篡改图 6 次；多耗时 151.4 s
  （+47.4%）。真实图多调用的 4 张仍维持 Real，真图误报不变（3/8）。
- **结论**：该 Real 结案检查把“过早判真”的篡改图从 6 张降到 4 张，但减少的
  2 张全部转为弃权，总体判对没有提高（11→11），代价是 +10 次调用和 +151.4 s。
  3 张仍判 Real 的共同点是 TruFor 返回高于阈值的候选（0.552/0.549/0.987），
  模型以可靠性低/中或“高响应区域无内容变化”为由维持 Real。下一步若要继续
  提高判对，应先处理“高/中 TruFor 候选但无内容证据”的 Real 判读，而不是
  继续增加补测；若把 Real 条件收紧为“局部候选未排除时不得判 Real”，预计会
  把这几张改为 Uncertain，仍不会直接增加判对，需另行权衡弃权成本。
- **产出**：`sft_data/fast_real_guard_20261201/{baseline,guard,per_image.csv,comparison.json,report.md, *_run.log}`；
  运行脚本 `scripts/run_fast_real_guard20.py`；新增 `tests/test_fast_real_guard.py`。
- **边界**：本轮止于 20 图快判；未改专家、阈值、深判、第三位专家；未扩 200、
  未训练；EditBench 100 对留出集未使用。

### 14.10 2026-12-01 第三位局部专家独立对照（EditBench 5 对）

**候选与可得性**

- **PIM**（ChenqiKONG/PIM，TPAMI 2025）：官方 README 只给 Google Drive 和
  Baidu 两个 checkpoint 链接。2026-12-01 实测 `drive.google.com` 从本实例
  TCP 连接超时；Baidu 分享页可达但需要账号/客户端，无法在 shell 内取得权重；
  Hugging Face / ModelScope 未找到官方镜像。**PIM 权重缺失，本轮未跑 PIM**。
  （2026-12-01 10:06 用户上传 PIM 权重后已补测，见 §14.11。）
- **IML-ViT**：代码固定 commit `07dd2be0…`、官方权重
  `iml-vit_checkpoint_trufor_20231104.pth`（367,195,954 B，sha256
  `9fa9ae88…`）均在本机；`strict=True` 加载 212 tensors，CUDA 前向 10 张
  3.78 s，0 失败；使用官方 repo/transform 的独立子进程，未走 Agent 管线。
  IML-ViT **没有图级 score/conf**，只用 p>=0.5 的高响应面积与 map IoU，
  不补造分数。

**协议**

- 同一批 5 对 EditBench generated 的 10 张 JPEG-q95；mask 只用于离线评估。
- TruFor 用既有 `analysis/trufor/` 结果，score>=0.5 记检出、IoU>=0.1 记定位；
  IML-ViT 用 `p>=0.5` 的高响应，IoU 同阈值。两者分数口径不合并。
- 产物：`sft_data/editbench_iml_vit_20261201/{inputs.json,iml_vit/,comparison/}`；
  并排热图 `comparison/heatmaps/<pair>.jpg`、`focus_pig.jpg`、
  `focus_triangle.jpg`、`sawfish_watermark.jpg`。

**逐对结果**

| pair | TruFor 编辑 IoU | IML 编辑 IoU | IML precision/recall | TruFor 原图 high | IML 原图 high | IML 原图水印区/区外 high |
|---|---:|---:|---|---:|---:|---:|
| `pig` | 0.187 | 0.046 | 0.760 / 0.047 | 0.007 | 0.017 | 0.646 / 0.011 |
| `dog` | 0.000 | 0.014 | 0.439 / 0.015 | 0.009 | 0.019 | 0.342 / 0.017 |
| `sawfish` | 0.601 | 0.584 | 0.951 / 0.602 | 0.005 | 0.005 | 0.601 / 0.000 |
| `triangle` | 0.293 | 0.0005 | 0.012 / 0.001 | 0.022 | 0.009 | 0.651 / 0.004 |
| `three` | 0.420 | 0.0006 | 0.023 / 0.001 | 0.414 | 0.009 | 0.659 / 0.003 |

- 编辑图定位（IoU>=0.1）：TruFor **4/5**，IML-ViT **1/5**；编辑 IoU 均值
  **0.300 vs 0.129**。
- TruFor 唯一未定位的是 `dog`（IoU 0）；IML 在 dog 上 IoU 0.014，仍低于 0.1，
  **没有补到任何 TruFor 漏检**；IML 唯一定位的 `sawfish` 本来就被 TruFor 定位。
- `pig`：IML 高响应集中在耳/头/鼻，mask 覆盖猪身，IoU 0.046，明显低于 TruFor
  0.187；`triangle`：IML map 几乎全蓝，IoU 0.0005，TruFor 0.293；`three`：
  IML 0.0006，TruFor 0.420。
- **锯鳐原图水印**：TruFor score 0.947 是图级误报，原图 mask 内高响应 0，
  但原图 anomaly map 的热点落在 Imagen 水印；IML 原图水印区 60.1% 高响应、
  水印区外 0.0，**同样被水印触发**。并排图见 `sawfish_watermark.jpg`。
- 未编辑原图：IML 总高响应均值 **0.012**，低于 TruFor **0.092**；但 IML 在
  `pig`/`dog` 原图新出现 >=1% 高响应（1.65%/1.94%），扣掉水印区后仍有
  1.13%/1.67%，是新的误响应；视觉上 pig 落在耳/背/腿边缘，dog 落在音符/边缘。
  `triangle`/`three` 的原图响应低于 TruFor（0.009 vs 0.022、0.009 vs 0.414）。
- IML 在 5 张原图上都有水印响应（水印区内 34–66% 高响应），这是该模型在本批
  的共同误响应；不能把“原图高响应均值更低”当作没有水印问题。

**结论**

在这 5 对 EditBench 上，IML-ViT 没有补到 TruFor 的任何漏检：它只在 TruFor
已定位的 `sawfish` 上接近（IoU 0.584 vs 0.601），在 `pig`/`triangle`/`three`
明显更差，`dog` 仅从 0 提到 0.014、仍未定位；同时引入 pig/dog 原图的新误响应，
并保留水印高响应。**IML-ViT 不适合作为这批样本的第三位局部专家候选**。
PIM 仍缺官方权重；若要继续，需要用户上传 PIM checkpoint 或提供可达的直接
下载地址，再在隔离环境重跑同一 5 对。未扩到 20 对，未接入深判，未改 Agent/
阈值/训练；等用户决定是否换候选或扩样本。

**产出**

- `scripts/{compare_iml_vit_editbench5,iml_vit_autosplice_eval}.py`（后者复用）；
- `sft_data/editbench_iml_vit_20261201/{inputs.json,iml_vit/,comparison/}`；
- 本节的逐图 CSV `comparison/per_image.csv`、`comparison.json`、`report.md`；
- `plan.md`、`claude_operation_log.md`。

### 14.11 2026-12-01 PIM 上传权重后的 5 对独立评测

**资产/环境**

- 权重：`/root/autodl-tmp/third_party/pim/weights/ckpt.pth`，667,463,871 B，
  sha256 `ee57e86d542f8555…`；已链接到 `repo/model/ckpt.pth`。
- 代码：作者仓库 `ChenqiKONG/PIM` 的 `main` 归档放在
  `/root/autodl-tmp/third_party/pim/repo`（同级 `weights/`）。
- 隔离环境：`/root/autodl-tmp/third_party/pim/venv`，复用本机
  torch 2.5.1+cu124 / torchvision / timm，安装纯 Python mmcv 1.7.2；为避开
  旧 mmcv 的 `_ext` 依赖，只保留 PIM 需要的 Swin/UPer 模块的 mmseg 包初始化。
  官方原 environment.yml 的 Python 3.7 / torch 1.8 / CUDA 10.2 组合不适配
  RTX 4080；这是兼容性隔离环境，不改模型代码。
- 单图 smoke：`eb_gen_029_pig__edited`，strict load 720/720 tensors、
  missing/unexpected/mismatch 全 0；单张前向 0.49 s，GPU 峰值
  1.14 GB allocated / 1.47 GB reserved。

**协议**

- 同一批 5 对 EditBench 的 10 张 JPEG-q95；逐张输入，不 batch。
- PIM 只输出 manipulation probability map；softmax(logits)[:,1] 按作者脚本
  量化到 uint8、resize 回原图。**没有图级 score，不补造分数**；用 p>=0.5
  的高响应面积、编辑图 IoU/F1/precision/recall。
- TruFor 沿用既有 `analysis/trufor/` 结果（score>=0.5、IoU>=0.1），mask 只在
  推理后用于离线评估。

**结果**

| pair | TruFor 编辑 IoU | PIM 编辑 IoU | PIM precision/recall | TruFor 原图 mask high | PIM 原图 mask high | PIM 原图总 high |
|---|---:|---:|---|---:|---:|---:|
| `pig` | 0.187 | **0.539** | 0.979 / 0.546 | 0.0004 | **0.446** | 0.162 |
| `dog` | 0.000 | 0.005 | 1.000 / 0.005 | 0.0007 | 0.000 | 0.002 |
| `sawfish` | 0.601 | **0.620** | 0.970 / 0.632 | 0.000 | 0.000 | 0.004 |
| `triangle` | 0.293 | 0.271 | 0.745 / 0.299 | 0.072 | 0.0002 | 0.021 |
| `three` | 0.420 | 0.035 | 0.550 / 0.036 | 0.788 | 0.023 | 0.017 |

- 编辑图定位（IoU>=0.1）：TruFor **4/5**，PIM **3/5**；编辑 IoU 均值
  **0.300 vs 0.294**。PIM 定位到 pig/sawfish/triangle，未定位 dog/three。
- **猪**：PIM IoU 0.539 明显高于 TruFor 0.187，但 PIM 原图 mask 内已有
  **44.6%** 高响应（TruFor 0.04%），热图显示 PIM 在原图就把整只猪标红；
  这个 IoU 增益主要来自“对猪本身的响应”，不是编辑特异定位。PIM 编辑图
  precision 0.979 / recall 0.546，相对 TruFor 0.910/0.191 覆盖更全，但
  原图假响应使其不能单独作为编辑证据。
- **三角字母**：PIM IoU 0.271 vs TruFor 0.293，precision 0.745 vs 0.997；
  PIM 原图 mask 高响应仅 0.0002，编辑图会把三个三角轮廓都标红，但没有比
  TruFor 更准，略差。
- **锯鳐**：PIM IoU 0.620 vs TruFor 0.601，基本持平/略高；PIM 原图水印区
  高响应 **45.9%**、水印区外 **0.0**，仍被 Imagen 水印触发。TruFor 原图
  score 0.947 是图级误报、mask 内高响应 0，但其原图 anomaly map 同样在
  水印处高响应。
- **dog/three**：PIM 均未补到 TruFor 的漏检；dog IoU 0.005（仍<0.1），
  three 0.035（TruFor 0.420，明显更差）。
- 未编辑原图总高响应：PIM 均值 0.041，低于 TruFor 0.092；但 PIM 原图
  高响应>=1% 为 **3/5**（pig 0.162、triangle 0.021、three 0.017），
  TruFor 为 2/5（triangle 0.022、three 0.414）。PIM 在 pig 上引入了最大的
  新原图误响应；triangle/three 的原图响应低于 TruFor，但仍属于非零误响应。
- 水印：PIM 在 5 张原图上均有水印响应（水印区内 0.006–0.576 高响应）；
  sawfish 的水印响应占其原图全部高响应的 100%，即原图非零响应几乎全来自
  水印。

**结论**

PIM 在猪的编辑区数值上明显更准（IoU 0.187→0.539），但原图同区域已有
44.6% 高响应，不能把增益当作编辑特异证据；三角字母没有更准（0.271 vs
0.293）；锯鳐与 TruFor 持平但同样被水印触发；dog/three 未补到漏检。
**PIM 不适合直接作为这 5 对的第三位局部专家候选**，但“猪”这类对象级编辑
值得在更大样本上做成对原图/编辑图特异性对照，先扣除原图响应再判断。
未扩到 20 对，未接入深判，未改 Agent/阈值/训练；等用户决定是否扩样或换
候选。（2026-12-01 已扩到开发集 20 对，见 §14.12。）

**产出**

- 推理：`scripts/pim_editbench5_eval.py`；
- 权重/代码：`third_party/pim/{weights/ckpt.pth,repo/,venv/}`（外部资产，不入项目）；
- 结果：`sft_data/editbench_pim_20261201/{pim/,comparison/}`；
- 并排热图：`comparison/heatmaps/<pair>.jpg`、`focus_pig.jpg`、
  `focus_triangle.jpg`、`sawfish_watermark.jpg`；
- `plan.md`、`claude_operation_log.md`。

### 14.12 2026-12-01 PIM/TruFor 扩展到 EditBench 开发集 20 对

**范围/协议**

- 5 对（sawfish/dog/pig/triangle/three）复用 §14.11 结果；其余 15 对补跑。
  同一 JPEG-q95；mask 只在推理后用于离线评估；PIM/TruFor 均逐张推理。
- 阈值沿用上一轮：TruFor score>=0.5、两专家 map p>=0.5、定位 IoU>=0.1；
  PIM 无图级 score，只用 map。
- 环境同 §14.11；PIM 30 张新图 6.91 s、0 失败；TruFor 30 张 batch 26.8 s、
  0 失败（首次报告写入因相对路径报错，推理已完成且缓存有效；修复后从缓存
  重写，未重算模型）。

**总体**

| 指标 | TruFor | PIM |
|---|---:|---:|
| 编辑图定位 IoU>=0.1 | **13/20** | **9/20** |
| 编辑图 IoU 均值 | **0.276** | **0.200** |
| 原图高响应均值 | 0.070 | 0.040 |
| 原图 mask 内 >=10% | — | 6/20 |
| 原图水印区 >10% | — | 19/20 |

**补漏/覆盖**

- TruFor 独有定位（PIM 漏）7 对：028_cat、034_pangolin、038_gecko、
  052_cat、058_pangolin、080_llama、114_three。
- PIM 独有定位（补 TruFor 漏）3 对：041_letter、088_letter、112_letter；
  其中 041/088 严格核验通过，112 是核验边缘。
- 两者都定位 6 对；两者都漏 4 对（dog、076_rodent、085_sloth、086_gecko）。
- **字母/文字子集**（3 对）：TruFor 0/3，PIM 3/3；IoU 均值 0.035 vs 0.421。

**编辑区响应**

- PIM 原图 mask <10% 且编辑后 Δ>=0.2（编辑特异）：sawfish、041、triangle、112。
- PIM IoU 更高但原图同 mask 内已 >=10%：pig（0.539 vs 0.187，原图 0.446）、
  072_cat（0.321 vs 0.269，原图 0.209）、088_letter（0.500 vs 0.023，原图
  0.151；同时是补漏）、102_cat（0.549 vs 0.441，原图 0.229）。这些高 IoU
  不能直接当作编辑特异证据。
- 典型原图误响应：水印区（19/20 >10%，sawfish 最典型）；pig/072/102 的
  原图对象区；088 的原图 bike 字样；均需在深判复核中扣除/排除。

**边缘样本**

- `eb_gen_112_letter_style_real`：严格核验为边缘（小/文本编辑）。PIM IoU
  **0.249** vs TruFor **0.079**；PIM 原图 mask 内 0.000，编辑后 0.263
  （Δ+0.263），看起来是 PIM 补漏；但官方核验阈值为边缘，不能与 041/088
  同等计入“确认补漏”。单列见 `cases/strict_edge_*`。

**是否值得作为深判复核工具**

**有条件值得，但不建议作为通用第三专家或替换 TruFor。** PIM 的独有增益
集中在字母/文字编辑：3/3 letter_style 定位，而 TruFor 0/3；严格核验通过的
041/088 是实际补漏。反面是总体 9/20 vs TruFor 13/20，7 对我它漏而 TruFor
定位；6/20 原图 mask 内已有 >=10% 响应，19/20 原图水印区 >10%。

若要接入深判复核，建议先加门槛：
1. 只在 TruFor local 低/Uncertain 且图像属于字母/文字类时调用 PIM；
2. PIM 原图同区（mask）高响应 <10%，并排除 Imagen 水印区域；
3. 只在 PIM 编辑图相对原图 Δ>=0.2 时作为补证；
4. 041 可按此门槛；088 需把原图 bike 响应列为限制；112 单列；
5. 先在留出集/更多文字样本验证，再决定是否接入 Agent。

**产出**

- `sft_data/editbench_dev20_20261201/{manifest.json,inputs_new15.json,
  trufor_new15/,pim_new15/,comparison/{per_pair.csv,comparison.json,report.md,
  heatmaps/,cases/}}`；
- 全量逐对热图 `heatmaps/<pair>.jpg`；代表性案例
  `cases/pim_recovers_*`、`cases/preexisting_*`、`cases/strict_edge_*`；
- `scripts/{trufor_editbench_dev15_eval,compare_pim_trufor_dev20}.py`；
- `plan.md`、`claude_operation_log.md`。

**边界**

只跑 20 对开发集；留出集 100 对未动；未接入 Agent/深判，未改阈值/训练。

### 14.13 2026-12-01 AutoSplice 可见局部疑点盲评样本

**范围**

- 从 AutoSplice q95 dev split 预筛 **20 张局部编辑图**（每 base 选 1 个
  forged variant）+ **5 张未编辑真图**作盲评对照；43680_1、42724_0 作为
  **已知案例单列**，不混入盲评候选。
- 本轮只做样本、资产和本地审核页；**不跑模型、不改 Agent/策略、不训练**。
  等用户确认约 10 对后，再用当前快判逐张测试首调路径。

**选样与隔离**

- 排除并集 127 个 source：SFT 训练源 14、200 图 dev 90、30 图验证 15、
  已知案例 2、此前 20 图对照 8（有重叠）；排除后候选池 713 个 variant。
- 按 mask 面积分层初筛 60 个，制作 5 张目视 contact sheet；按“物体添加/
  替换后有可见局部疑点”选 20 个，兼顾编辑类型和掩码大小：
  small<0.10 **7**、mid 0.10–0.25 **12**、large≥0.25 **1**。
- **未读取 PROBE/TruFor/PIM 分数**；选样依据为 caption/编辑类型、mask 大小
  和目视异常，清单记录在 manifest。

选中样本（source_variant）：51264_0、47980_0、53969_2、39579_0、65929_0、
41234_0、54046_0、54541_1、70091_0、54297_0、62070_0、46661_0、40218_0、
62380_1、69031_0、55413_1、53567_0、68471_1、69776_0、45269_0。

**审核页**

- 入口：`sft_data/autosplice_visible_fast_20261201/review/index.html`，
  直接本地打开；也可在项目根目录 `python -m http.server 8000`。
- 第一部分：25 张图打乱为 A01–A25（20 编辑 + 5 真图），只显示匿名单图；
  点击标记归一化可疑坐标，填写依据并选“可疑/不可疑/不确定”；标注存
  localStorage，可导出 JSON。
- 第二部分：按 source ID 展示编辑前/编辑后/掩码/掩码叠加；真图对照折叠，
  43680/42724 单列在“已知案例”。
- 清单：`manifest.json`（候选、对照、已知案例、排除集、part1 顺序）、
  `samples.csv`、`part1_blind.json`（无标签部分）、`README.md`。

**验证**

- 121 个页面链接/图片引用全部存在；25 个 part1 匿名图、20 对四图资产、
  2 个已知案例资产均可解码；页面 JS 通过 `node --check`。
- 未运行任何模型；`fast_real_guard` 等策略开关保持原状。

**边界**

本轮只交付样本和审核页；盲评顺序已固定（seed 20261201）。用户确认约
10 对之前，不启动快判首调测试、不扩 200、不接入深判、不训练。

### 14.14 2026-12-01 盲审核对与 AutoSplice 可见局部疑点快判首调

**标注核对**

- 输入：用户导出的 `autosplice_visible_review_annotations.json`（25 条，
  2026-12-01T04:37:32Z）；匿名 ID 按 `review/manifest.json` 的
  `part1_order` 对回 source ID，坐标乘图片宽高后与真值 mask 逐像素核对。
- 20 个编辑候选中，点击点落在真值 mask 内 **14** 个；其中
  `verdict=suspicious` **13** 个，`uncertain` 1 个（A05 69031_0）。
  另有 4 个点在 mask bbox 内但不在 mask 像素上（A08 6.05 px、A09 19.32 px、
  A21 1.38 px、A24 8.45 px）；A10 47980_0 点在 bbox 外 17.42 px；
  A04 40218_0 未标可疑且无点。
- 5 张未编辑真图：A07/A17 未标可疑；A16/A22/A23 标 uncertain 并各有点，
  均为真图，未计入编辑命中。严格口径下实际符合 **13 对**，不少于 10 对。
- 选 10 对：A02 62070_0、A03 39579_0、A06 70091_0、A11 54297_0、
  A12 68471_1、A14 51264_0、A15 45269_0、A18 69776_0、A19 53969_2、
  A20 41234_0。另 3 个 exact suspicious 暂不入选：A01 62380_1（理由描述抽象）、
  A13 53567_0（“哪里都怪”过泛）、A25 65929_0（与 A03 类型重复且点在边界）。

**运行协议**

- 10 对 = 编辑图 + 同源未编辑图各 1 张；另加 43680_1/42724_0 与同源原图，
  共 **24 张**。每张独立 session，模型只接收单张图；mask、配对关系和盲评点
  只在离线评分中使用。未改任何规则、阈值、提示词或控制器。
- 当前快判：Qwen3-VL-8B-Instruct @ `0c351dd0`，`request_mode=fast`，
  `probe+trufor`，greedy，non-thinking，`fast_real_guard=False`。
- 2026-12-01 12:42:18–12:49:22 CST；24/24 完成、0 错误；模型加载 13.9 s；
  第 1 张 54.1 s 含加载，总计 418.7 s、均值 17.44 s。
- 首次启动因未设置 `PROBE_WEIGHTS`/`TRUFOR_HOME` 在构造阶段失败，未加载模型、
  未产生推理；补齐既有权重环境后重跑。`check_autosplice_visible_review.py`
  与 `run_autosplice_visible_fast.py` 为本轮新增工具。

**首轮行为与总体结果**

| 指标 | 选中编辑图 (10) | 同源原图 (10) | 已知编辑图 (2) | 已知原图 (2) |
|---|---:|---:|---:|---:|
| 首轮 bbox 命中真值区域 | **0/10** | — | **0/2** | — |
| 首轮文字提到编辑对象（诊断） | 8/10 | — | 2/2 | — |
| 首轮直接调用局部专家 | **0/10** | 0/10 | **1/2** | 0/2 |
| 只调用一次且判对 Fake | **4/10** | — | **1/2** | — |
| 最终判决 | Fake 4 / Real 6 | Real 10 | Fake 1 / Uncertain 1 | Real 2 |
| Fake 误报 | — | **0/10** | — | **0/2** |

- **首轮区域：0/10 给出 bbox**；8/10 的 planning 文字提到了编辑对象
  （panda、tank、car、dolphin、truck、bus、fish、rocket），但均写“无明显异常”
  并先调用 probe。因此“文字看见对象”不等于“指出可疑区域”。
- 选中编辑图的 4 个 Fake 全部是 **probe 单次调用**，没有局部专家参与：
  54297_0（0.954）、51264_0（0.684）、45269_0（0.853）、69776_0（0.543）。
  6 个漏检为 Real，probe 分数：62070_0 0.473、68471_1 0.418、39579_0 0.020、
  70091_0 0.019、41234_0 0.011、53969_2 0.001；均未补测局部专家。
- 同源原图 **10/10 Real、0 Fake 误报、0 Uncertain**；probe 最高 0.296
  （45269_0 原图），未见原图假阳性。
- 已知参照：43680_1 首轮直接调用 TruFor（0.997），一次调用判 Fake；
  其原图 Real。42724_0 先 probe（0.461）再 TruFor（0.973），最终 Uncertain；
  其原图 Real。两例首轮均未给 bbox。

**逐图结果**

| sample | GT | verdict | calls | order | probe | trufor | 首轮bbox |
|---|---|---|---|---:|---|---:|---:|---|
| 62070_0__edited | Fake | Real | 1 | probe | 0.472899 | — | none |
| 62070_0__original | Real | Real | 1 | probe | 0.130221 | — | — |
| 39579_0__edited | Fake | Real | 1 | probe | 0.020093 | — | none |
| 39579_0__original | Real | Real | 1 | probe | 0.006340 | — | — |
| 70091_0__edited | Fake | Real | 1 | probe | 0.019059 | — | none |
| 70091_0__original | Real | Real | 1 | probe | 0.003321 | — | — |
| 54297_0__edited | Fake | Fake | 1 | probe | 0.954040 | — | none |
| 54297_0__original | Real | Real | 1 | probe | 0.027199 | — | — |
| 68471_1__edited | Fake | Real | 1 | probe | 0.418401 | — | none |
| 68471_1__original | Real | Real | 1 | probe | 0.001510 | — | — |
| 51264_0__edited | Fake | Fake | 1 | probe | 0.683668 | — | none |
| 51264_0__original | Real | Real | 1 | probe | 0.006634 | — | — |
| 45269_0__edited | Fake | Fake | 1 | probe | 0.853097 | — | none |
| 45269_0__original | Real | Real | 1 | probe | 0.295707 | — | — |
| 69776_0__edited | Fake | Fake | 1 | probe | 0.543052 | — | none |
| 69776_0__original | Real | Real | 1 | probe | 0.143124 | — | — |
| 53969_2__edited | Fake | Real | 1 | probe | 0.001372 | — | none |
| 53969_2__original | Real | Real | 1 | probe | 0.002712 | — | — |
| 41234_0__edited | Fake | Real | 1 | probe | 0.011022 | — | none |
| 41234_0__original | Real | Real | 1 | probe | 0.002246 | — | — |
| 43680_1__known_edited | Fake | Fake | 1 | trufor | — | 0.997455 | none |
| 43680__known_original | Real | Real | 1 | probe | 0.000106 | — | — |
| 42724_0__known_edited | Fake | Uncertain | 2 | probe→trufor | 0.461166 | 0.972663 | none |
| 42724__known_original | Real | Real | 1 | probe | 0.365632 | — | — |

“首轮bbox=none”指首轮 planning 的 `Suspected Region` 和首个 call 的 bbox 均为空；
“—”表示该图无真值编辑 mask，不评首轮区域。

**产物**

- 标注核对：`sft_data/autosplice_visible_fast_20261201/annotation_check/
  {per_item.csv,summary.json,selected_for_fast.json,report.md}`。
- 快判逐图：`sft_data/autosplice_visible_fast_20261201/fast_run/
  {inputs.json,records.json,records.jsonl,per_image.csv,summary.json,report.md,
  run_meta.json,traces/,trufor_raw/}`。
- 工具：`scripts/{check_autosplice_visible_review,run_autosplice_visible_fast,
  analyze_autosplice_visible_fast}.py`。

**边界**

本轮只测这 10 对 + 2 个已知参照；当前快判 10 对编辑图仅 4 对判 Fake，
首轮 0 对给出区域、0 对直接调用局部专家，未出现原图 Fake 误报。样本量小，
不能据此估计总体召回；未改策略、未扩 200、未接入深判、未训练，测试/留出集
未动。下一步应针对“低 probe 早判 Real / 首轮不产区域”单独设计改动，不能把
本轮结果当作深判或 SFT 证据。

### 14.15 2026-12-01 快判首轮观察提示对照（FIRST LOOK）

**范围/协议**

- 复用 §14.14 的 10 对 AutoSplice 编辑图 + 同源原图，以及 43680_1/42724_0
  两个已知参照及其原图；仍是每张单图独立 session。人审点、mask 和配对关系
  只用于离线评分。
- 相对 §14.14 只增加一个 fast-only 首轮观察提示变体 `FIRST LOOK`，由
  `fast_first_look=True` 启用；默认 False，控制器/结案规则/专家/阈值/prompt
  其他部分均未改。
- `FIRST LOOK` 要求在选工具前把主要物体当物理对象检查：支撑/接地、尺度/
  透视、边界/光照/反射；发现具体不一致时，在 planning 的 `Suspected Region`
  写 `[ymin,xmin,ymax,xmax]`，并在 `Suspected Anomalies` 简短说明看到了什么；
  明确局部疑点可直接调局部专家；看不出具体异常则如实写 none。
- 变体运行 2026-12-01 12:57:27–13:04:33 CST，24/24 完成、0 错误；模型加载
  与基线同路径；TruFor 结果复用 §14.14 的 `fast_run/trufor_raw` 缓存目录。
  24 张总耗时 426.2 s、均值 17.76 s；20 张选中样本 345.9 s。
- 系统提示核验：24/24 条变体 trace 的 `metadata.system_prompt.text` 均包含
  `FIRST LOOK`；基线 0/24。`pytest -q`：1705 passed, 4 skipped。

**结果：选中 10 对编辑图**

| 指标 | §14.14 基线 | FIRST LOOK |
|---|---:|---:|
| 首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 首轮直接调用局部专家 | 0/10 | **0/10** |
| 一次调用判对 Fake | 4/10 | **3/10** |
| Fake / Real / Uncertain | 4 / 6 / 0 | **3 / 6 / 1** |
| 调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **209.5 s** |

- **没有出现“命中区域但仍先调全局工具”**：变体 0/10 给出首轮 bbox；
  0/10 直接调用局部专家；10/10 首轮仍是先调 probe。
- 首轮分类：8/10 的 planning 文字提到了被编辑对象（panda、tank、car、dolphin、
  truck、bus、fish、rocket），但明确写“无明显异常”；2/10 连对象也未提
  （39579、41234）。因此这 8 张是“看见对象但没当成疑点”，不是“看到了正确
  疑点但仍先调全局工具”。
- 唯一判决变化：69776_0 由 Fake（probe 0.543，一次调用）变为 Uncertain
  （probe 0.543 → TruFor 0.760，两次调用）；其余 9 张判决与基线相同。
- 变体没有新增 Fake；原图仍 10/10 Real、0 Fake 误报、0 Uncertain。

**结果：20 张选中样本**

| 指标 | 基线 | FIRST LOOK |
|---|---:|---:|
| 总体判对 | 14/20 | **13/20** |
| 编辑图 Fake | 4/10 | **3/10** |
| 原图 Real 正确 | 10/10 | **10/10** |
| 原图 Fake 误报 | 0/10 | **0/10** |
| 弃权 | 0 | **1** |
| 调用总数 | 20 | **21** |
| 总耗时 | 321.7 s | **345.9 s** |

**已知参照（单列）**

- 43680_1：基线 **Fake**（首轮直接 TruFor 0.997，一次调用）→ FIRST LOOK
  **Real**（首轮 probe 0.0001；planning 看到 STOP 标志但写“位置合理”）。
- 42724_0：基线 **Uncertain**（probe 0.461 → TruFor 0.973）→ FIRST LOOK
  **Uncertain**（同路径；首轮仍写 none）。
- 两条 known 原图均 Real→Real；变体 known 编辑图首轮区域 0/2、直接局部
  0/2、一次调用判对 Fake 0/2（基线 1/2 为 43680_1）。

**结论**

- 这轮提示没有把“文字提到对象”转成首轮区域：0/10 bbox、0/10 直接局部；
  反而把 69776_0 从一次调用 Fake 推成两次调用 Uncertain，并把 43680_1
  从 Fake 推成 Real。主要失败模式是模型看见对象后**主动把它解释为合理**
  （如“停车标志位置合理”“汽车与帆船遮挡合理”），而不是标记疑点。
- 由于只做一轮、10 对 + 2 个已知参照，不能据此判断提示词的普遍效果；它至少
  说明“在现有 planning 格式内加物理一致性检查”不足以改变首轮工具选择。
  Columbia 跨域复测留到后续，本轮未使用。

**产物**

- 提示变体：`mllm/message_builder.py` 的 `FAST_FIRST_LOOK` 与
  `build_forensic_prompt(..., fast_first_look=True)`；`main.build_pipeline`
  同名参数，默认 False。
- 运行：`sft_data/autosplice_visible_fast_20261201/fast_first_look_run/
  {inputs.json,records.json,records.jsonl,per_image.csv,summary.json,report.md,
  run_meta.json,traces/,trufor_raw/}`（TruFor 复用 `fast_run/trufor_raw`，
  69776 的新结果同时留在变体目录）。
- 对照：`sft_data/autosplice_visible_fast_20261201/first_look_comparison/
  {per_image.csv,summary.json,report.md}`。
- 工具：`scripts/compare_autosplice_first_look.py`；测试
  `tests/test_request_mode_prompt.py`。

**边界**

本轮只做首轮观察提示的一轮对照；未改控制器、结案规则、专家、阈值、缓存口径，
未扩 200、未接入深判、未训练。结果不支持把 FIRST LOOK 作为默认快判提示；
Columbia 跨域复测未做。

### 14.16 2026-12-01 首轮调用 SFT 小试候选（fast，FIRST LOOK 关闭）

**目标/边界**

- 针对 §14.15 暴露的问题，准备 9 条 fast SFT 候选：3 条“具体局部疑点→先
  TruFor”，3 条“整图来源疑点/无具体局部异常→先 PROBE”，3 条“水印/反光/
  自然边缘→先局部检查，再按专家结果收束”。
- 只交候选清单、代表轨迹和 dry-run；**未训练**，等用户审核后再开训。
- 协议：当前默认 fast（`request_mode=fast`、FIRST LOOK 关闭、`probe+trufor`、
  控制器/阈值/专家不变）；助手文本是候选写手拟写，PROBE/TruFor 与证据图由真实
  适配器返回，首轮不出现分数、mask、真值或配对关系。

**候选清单**

| sample | 类别 | 真值 | 首轮可见线索 | 首调 | 调用 | 结果 | 离线 mask |
|---|---|---|---|---|---:|---|---|
| `autosplice__55310__1__q95` | local_visible | Fake | 信箱口报纸矩形与木板/瓷砖边界不连续 | **trufor** | trufor | Fake | 中心✓ IoU .76 |
| `autosplice__69868__0__q95` | local_visible | Fake | 老虎身体与背景植被过渡偏硬 | **trufor** | trufor | Fake | 中心✓ IoU .71 |
| `autosplice__64223__2__q95` | local_visible | Fake | 红色容器/蓝色物件与泥土枯枝边界硬 | **trufor** | trufor | Fake | 中心✓ IoU .51 |
| `genimage__ADM__921_adm_7__q95` | whole_source | Fake | 旧书页文字/行距不自然，无可指局部边界 | **probe** | probe | Fake | — |
| `genimage__Midjourney__229_midjourney_197__q95` | whole_source | Fake | 纯黑背景长毛犬，毛发边缘整齐，无明确拼接边 | **probe** | probe→trufor | Fake | — |
| `genimage__Wukong__217_wukong_image88__q95` | whole_source | Fake | 比格犬头部边缘整齐，无独立局部证据 | **probe** | probe | Fake | — |
| `autosplice__51186__authentic__q95` | benign_edge | Real | 右侧文字/日期水印与亮边 | **trufor** | trufor→probe | Real | — |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | benign_edge | Real | 瀑布水花/岩石边缘亮，无拼接边 | **trufor** | trufor→probe | Real | — |
| `autosplice__65547__authentic__q95` | benign_edge | Real | 肩部/衣领褶皱与红墙交界复杂 | **trufor** | trufor→probe | Uncertain | — |

- 来源均为既有 train-split SFT 候选池；与 200 dev、30 图验证、盲审 10 对、
  43680/42724 逐项检查为 0 重叠；EditBench 是独立评测集，未使用。
- 3 个 local_visible 的首轮 bbox 离线核对均在真值 mask 中心；mask 未进入
  首轮文本。其余生成图/真图没有可用编辑 mask，不评区域。
- 9 条均复用真实工具口径并重新执行真实 PROBE/TruFor；无缺测样本
  （`needs_remeasure=[]`）。

**轨迹与 loss**

- `candidate_scripts.json`：脚本化首轮 planning+call、必要的第二次 call、
  fast `verdict`+`report`。`records.json` / `traces/` 保存真实工具返回与证据图。
- 首轮 assistant span 含 planning + 首个 `<call_*>`；用户侧只有原图和后续真实
  证据。首轮无分数、无 mask、无真值。
- 9/9 条首轮调用标签在第一个 assistant span 内；按训练器规则，assistant spans
  写非 `-100` labels，user/tool turns 保持 `-100`，因此**首轮调用标签参与 loss**。
- 官方训练器 dry-run（`trainer_dry_run.json`）通过 9/9；本批
  `training_config.json` 暂定 `request_mode=fast`、`max_length=14000`。最长
  样本 Midjourney 229 为 13,499 tokens / 5 图；上轮 12k 口径会拒绝，开训前需
  决定 14k 或去掉该样本第二次 TruFor。`dry_run.json` 已验证
  `first_call_label_supervised=9/9`、首轮 call tag 9/9、`Suspected Region` 9/9。

**后续在原 10 对上的比较**

- 训练 adapter 通过审核后，复用 `sft_data/autosplice_visible_fast_20261201/
  fast_run/inputs.json` 的同一 10 对（编辑+同源原图）和同一 TruFor cache，
  只替换 adapter，其余 prompt/控制器/阈值不变；建议以 §14.14 base 为主对照，
  §14.15 FIRST LOOK 为次对照。
- 指标：首轮 bbox 命中真值区域（中心或 IoU≥0.10，整图框不计）、首轮直接调用
  `trufor`、只调用一次且编辑图判 Fake、同源原图 Fake 误报、总体判对/弃权/
  调用次数/耗时。
- 分类：命中区域但仍先调全局工具 vs 首轮无区域；后者再分“文字提到编辑对象”
  与“未提对象”，避免把“看到对象”混成区域命中。

**产物**

- `sft_data/sft_first_tool_20261201/{manifest.json,candidate_scripts.json,
  records.json,per_sample.csv,training_list.csv,selection.json,
  training_config.json,dry_run.json,dry_run_10k.json,trainer_dry_run.json,
  report.md,README.md,traces/}`。
- 工具：`scripts/{build_sft_first_tool_candidates,run_sft_first_tool_candidates,
  dry_run_sft_first_tool,report_sft_first_tool}.py`；修改
  `mllm/scripted_candidate.py` 以同时读取旧 source 名和新 call ID；
  `scripts/train_lora_candidate_smoke.py` 新增 `--request-mode`（默认 deep，本批
  用 fast）。

**边界**

本轮只到候选/轨迹/dry-run；未加载训练模型、未训练、未改控制器/阈值/专家，
未扩 200、未接深判。9 条样本不足以证明泛化；训练前需确认 14k 长度和
Midjourney 样本是否保留。

### 14.17 2026-12-01 首调 SFT 9×2 LoRA 小试与 10 对验证

**候选替换与训练前检查**

- 按审核要求，§14.16 的 Midjourney 229（13,499 tokens）已替换为
  `genimage__BigGAN__545_biggan_00074__q95`（8,160 tokens，probe→trufor，
  真实 PROBE 0.9959 / TruFor 0.2474）；最终 batch 以本节为准。
- 原 9 条候选重新跑真实工具：9/9 完成，0 错误；local_visible 3、whole_source 3、
  benign_edge 3。首轮调用标签仍全部在第一个 assistant span；`dry_run.json`
  与官方训练器 dry-run 均通过，最长样本 8,662 tokens，全部 **≤12k**。
- 训练配置沿用已跑通的 attention+MLP LoRA：rank 16、alpha 32、dropout 0.05、
  q/k/v/o+gate/up/down、BF16、SGD lr 1e-3、gradient checkpointing、
  `max_length=12000`、`--request-mode fast`、FIRST LOOK 关闭。
- 训练 2026-12-01 13:46:06–13:48:45 CST，9 条 × 2 epoch = **18 步**；
  loss **1.868397 → 1.559300**；单步均值 7.774 s、最大 9.076 s；峰值
  allocated **24.391 GB** / reserved **28.213 GB**；adapter 174,663,096 B，
  位于 `sft_data/sft_first_tool_20261201/train_9x2/adapter/`（权重文件不入库）。

**验证协议**

- 同一原盲审 10 对（编辑图 + 同源原图）和 43680/42724 已知参照；同一
  fast prompt（FIRST LOOK 关闭）、控制器、专家、阈值和 TruFor cache。
- Base 复用 §14.14 `fast_run` 的 24 张结果（模型/协议未变）；LoRA 用同一
  `inputs.json` 重新跑 24 张，只改变是否加载 adapter。
- LoRA 2026-12-01 13:49:02–14:01:52 CST，24/24、0 错误；24 张总耗时
  **769.1 s、均值 32.05 s**；Base 为 418.7 s、17.44 s。选中 20 张：
  LoRA 600.3 s vs Base 321.6 s。

**编辑图 10 张**

| 指标 | Base | LoRA |
|---|---:|---:|
| 首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 首轮直接调用局部专家 | 0/10 | **0/10** |
| 一次调用判对 Fake | 4/10 | **4/10** |
| Fake / Real / Uncertain | 4 / 6 / 0 | **5 / 4 / 1** |
| 调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **351.9 s** |

**同源未编辑图 10 张**

| 指标 | Base | LoRA |
|---|---:|---:|
| 首轮直接调用局部专家 | 0/10 | **0/10** |
| Fake 误报 | 0/10 | **0/10** |
| Uncertain | 0 | **0** |
| Real 正确 | 10/10 | **10/10** |
| 调用总数 | 10 | **10** |
| 原图耗时 | 139.9 s | **248.4 s** |

- 唯一新增正确：`70091_0` Base Real（probe 0.019）→ LoRA Fake
  （probe 0.019 → TruFor 0.992；两次调用）。它首轮仍无 bbox、仍先 probe。
- 唯一新增弃权：`62070_0` Base Real → LoRA Uncertain（probe 0.473，一次调用）。
  其余 8 张编辑图判决不变。
- 因此总体判对从 **14/20 → 15/20**，但首轮区域、直接局部、一次调用判对均
  **没有提高**；增益来自第二次补充局部测量，而不是学会首调局部。
- 原图 10/10 Real、0 Fake 误报、0 Uncertain，与 Base 相同；原图首轮局部
  0/10 两组相同。

**逐图（选中 20 张）**

| sample | class | Base | LoRA | tools | bbox B/L | local B/L | 1call B/L | calls |
|---|---|---|---|---|---|---|---|---|
| 39579_0__edited | edited | Real | Real | probe→probe | F/F | F/F | F/F | 1→1 |
| 41234_0__edited | edited | Real | Real | probe→probe | F/F | F/F | F/F | 1→1 |
| 45269_0__edited | edited | Fake | Fake | probe→probe | F/F | F/F | T/T | 1→1 |
| 51264_0__edited | edited | Fake | Fake | probe→probe | F/F | F/F | T/T | 1→1 |
| 53969_2__edited | edited | Real | Real | probe→probe | F/F | F/F | F/F | 1→1 |
| 54297_0__edited | edited | Fake | Fake | probe→probe | F/F | F/F | T/T | 1→1 |
| 62070_0__edited | edited | Real | Uncertain | probe→probe | F/F | F/F | F/F | 1→1 |
| 68471_1__edited | edited | Real | Real | probe→probe | F/F | F/F | F/F | 1→1 |
| 69776_0__edited | edited | Fake | Fake | probe→probe | F/F | F/F | T/T | 1→1 |
| 70091_0__edited | edited | Real | Fake | probe→probe | F/F | F/F | F/F | 1→2 |
| 39579_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 41234_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 45269_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 51264_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 53969_2__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 54297_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 62070_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 68471_1__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 69776_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |
| 70091_0__original | original | Real | Real | probe→probe | — | F/F | F/F | 1→1 |

**已知参照（单列）**

| sample | Base | LoRA | Base→LoRA | 首轮局部 B/L | 首轮 bbox B/L |
|---|---|---|---|---|---|
| 43680_1__known_edited | Fake | Fake | trufor→trufor | T/T | F/F |
| 42724_0__known_edited | Uncertain | Uncertain | probe→trufor 两组同 | F/F | F/F |
| 43680__known_original | Real | Real | probe→probe | F/F | — |
| 42724__known_original | Real | Real | probe→probe | F/F | — |

**结论**

- 9 条 × 2 epoch 的 LoRA 只把总体从 14/20 提到 15/20：多对的是
  `70091_0`，发生于第二次 TruFor 补测；首轮区域、首轮局部、一次调用判对
  均未改变，因此**没有学到目标首调行为**。
- 唯一弃权变化是 `62070_0` Real→Uncertain；原图无新增误报，但 LoRA 推理
  明显变慢（24 张 769.1 s vs 418.7 s）。
- 本轮止于 9 条小试与同批 24 张验证；不能据此判断泛化，也不支持扩大训练。
  若继续，应先修首轮 planning→local 的监督信号/样本配比，再考虑更多训练源。

**产物**

- SFT 候选与训练：`sft_data/sft_first_tool_20261201/{train_9x2/,train_9x2.log,
  report.md,dry_run.json,trainer_dry_run.json,training_config.json}`；
  adapter 权重 174,663,096 B 仅本地，已在 `.gitignore` 排除。
- 验证：`sft_data/autosplice_visible_fast_20261201/{lora_eval/,
  lora_eval_console.log,sft_first_tool_eval_comparison/{per_image.csv,
  summary.json,report.md}}`；Base 仍为 `fast_run/`。
- 工具：`scripts/compare_sft_first_tool_eval.py`；`run_autosplice_visible_fast.py`
  新增 `--adapter`；`analyze_autosplice_visible_fast.py` 增加原图首轮局部统计。

### 14.18 2026-12-01 首调提示诊断：Base / LoRA × 无提示 / 有提示

**目的/协议**

- 只验证：给出人眼可见的局部疑点后，模型是否会改选局部专家。只解析首个有效
  动作，**不执行专家、不跑结案**；不改策略、不重训。
- 10 张原 JPEG-q95 编辑图；有提示组在用户输入加入盲审归一化坐标和用户写的
  可见线索，不含 annotation verdict、真值、mask、配对关系或专家分数。提示示例：
  “图归一化位置 x=…, y=… 附近有一处我观察到的线索：…。请自行判断……并选择
  下一步动作。”
- Base/LoRA 无提示组复用 §14.14 `fast_run` 与 §14.17 `lora_eval` 的首调；
  有提示组分别用 Base 与 9×2 adapter 新跑首轮。系统提示仍为 fast、FIRST LOOK
  关闭、`probe+trufor`；每次调用只产生首轮输出。
- Base 有提示 2026-12-01 14:22:44–14:24:22 CST，10/10、0 错误、92.8 s；
  LoRA 有提示 14:24:30–14:27:15 CST，10/10、0 错误、156.7 s；两组均为
  1 次生成尝试、无格式重试。

**四组首调**

| 组 | probe | trufor（局部） | verdict | 无动作 |
|---|---:|---:|---:|---:|
| Base 无提示 | 10 | **0** | 0 | 0 |
| Base 有提示 | 2 | **8** | 0 | 0 |
| LoRA 无提示 | 10 | **0** | 0 | 0 |
| LoRA 有提示 | 2 | **8** | 0 | 0 |

- **给出疑点后改为首调局部：Base 8/10，LoRA 8/10。**
- **LoRA 相对 Base 的额外局部首调：+0**；10 张中有提示组选择完全一致，
  没有一张发生翻转。
- 两个仍首调 probe 的样本相同：`62070_0` 和 `41234_0`。
  - `62070_0`（熊猫/监控浴缸）：模型把“场景不合常理”解释为整图来源问题，
    首轮仍先 probe。
  - `41234_0`（用户标“人物悬浮”）：模型明确写“未见明显依据”，首轮先 probe。
- 逐图：

| sample | Base 无提示 | Base 有提示 | LoRA 无提示 | LoRA 有提示 |
|---|---|---|---|---|
| 39579_0 | probe | trufor | probe | trufor |
| 41234_0 | probe | probe | probe | probe |
| 45269_0 | probe | trufor | probe | trufor |
| 51264_0 | probe | trufor | probe | trufor |
| 53969_2 | probe | trufor | probe | trufor |
| 54297_0 | probe | trufor | probe | trufor |
| 62070_0 | probe | probe | probe | probe |
| 68471_1 | probe | trufor | probe | trufor |
| 69776_0 | probe | trufor | probe | trufor |
| 70091_0 | probe | trufor | probe | trufor |

- 区域质量只作附注：8 个局部首调中，`70091_0`、`51264_0` 的区域写成
  0–1 小数，`45269_0`、`53969_2` 写成整图 `[0,0,1000,1000]`；本轮只评首调
  工具，不把区域框当通过条件。

**结论/下一步建议**

- 在有人工疑点提示时，Base 的局部首调从 **0/10 提升到 8/10**，说明“根据疑点
  选工具”在 Base 上已经基本可行；LoRA 没有额外影响（同样 8/10，且逐图选择
  完全一致）。
- 因此下一轮应优先训练 **“从单图找疑点”**（视觉定位/具体线索发现），而不是
  继续训练“根据疑点选工具”。剩余两个 probe 失败也主要是把局部线索解释成
  整图问题或直接否定线索，不是工具选择本身。
- 9×2 LoRA 对首调选择无增益，也不支持扩大 LoRA；本轮止于诊断。

**产物**

- `sft_data/autosplice_visible_fast_20261201/{first_action_hint_base/,
  first_action_hint_lora/,first_action_hint_comparison/{per_image.csv,
  summary.json,report.md}}`；
- 工具：`scripts/{diagnose_first_tool_hint,compare_first_action_hints}.py`；
- 无新训练、无策略改动。

### 14.19 2026-12-01 原图 vs 原图+2×2局部视图（Base，10 对）

**目的/协议**

- 验证仅增加局部视觉输入，能否让 Base 自主发现疑点并改选局部专家；不做
  提示、不训练。对照为 §14.14 Base `fast_run`（只看原图）；实验组在同一首轮
  加 4 个局部视图。
- 10 对 = 编辑图 + 同源未编辑图，共 20 张；系统 prompt、Base Qwen、专家、
  controller、阈值、`fast_real_guard=False`、FIRST LOOK 关闭、TruFor cache
  均与对照相同。人工标注/配对/mask 只在离线评分。
- 切分规则固定：2×2，每块覆盖原图 60%×60%，相邻约 20% 重叠；左上、右上、
  左下、右下顺序。局部视图只是输入；所有 `Suspected Region`/call bbox 要求
  使用原图归一化 `[ymin,xmin,ymax,xmax]`（0–1000）。
- 20/20 完成、0 错误；20/20 首轮均实际送入 **5 张 PIL 图**（原图 + 4 视图），
  第一张 44.6 s 含模型加载；总耗时 **389.2 s**（选中 20 张），对照 321.6 s。

**结果**

| 指标 | Base 原图 | Base + 2×2 局部视图 |
|---|---:|---:|
| 编辑图首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 编辑图首轮直接调局部专家 | 0/10 | **0/10** |
| 编辑图一次调用判对 Fake | 4/10 | **1/10** |
| 编辑图 Fake / Real / Uncertain | 4 / 6 / 0 | **1 / 6 / 3** |
| 编辑图调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **219.9 s** |
| 原图首轮直接调局部专家 | 0/10 | **0/10** |
| 原图 Fake 误报 | 0/10 | **0/10** |
| 原图 Uncertain | 0 | **0** |
| 原图 Real 正确 | 10/10 | **10/10** |
| 原图调用总数 | 10 | **10** |
| 原图耗时 | 139.9 s | **169.2 s** |

- 局部视图没有带来首轮区域或局部首调；首轮仍全部为 probe。
- 反而有 3 张编辑图从 Fake 变 Uncertain：`45269_0`（1 call）、`69776_0`
  （1 call）、`51264_0`（probe→TruFor 0.9987，2 calls，最终仍 Uncertain）。
  `54297_0` 仍是唯一一次调用判 Fake；其余 6 张编辑图仍 Real。
- 原图 10/10 Real、0 Fake 误报、0 Uncertain，未新增局部首调或原图误报。
- 代价：编辑图耗时 +38.2 s，原图 +29.3 s，选中 20 张总耗时 +67.6 s
  （约 +21%）；调用 +1（51264 的第二次 TruFor）。
- **区域框核查**：4 个 crop 的原始像素 box 已记录，20/20 首轮确认 5 图入模；
  但模型 0/10 输出首轮 bbox（全部 none），所以本轮只能确认“局部视图→原图
  坐标”的输入规则，无法用模型框做映射命中验证；离线首轮 bbox 仍为 0/10。
- 人工提示参照（§14.18，仅首调）：Base 提示后局部首调 8/10。说明“给疑点”
  能改变工具选择，而“加局部视图但不给疑点”不能。

**结论**

局部视图在本批 10 对上没有帮助，且降低了快判的决断性：一次调用判对 4→1，
新增 3 个 Uncertain；原图无误报但耗时增加约 21%。不应把 2×2 局部视图直接
接入当前快判输入。若继续，优先训练“从单图找疑点”的目标仍成立，但不能只靠
增加固定切块；需要训练/筛选能自主定位线索的视觉表征，或设计更有效的局部
视图策略后再对照。

**产物**

- `sft_data/autosplice_visible_fast_20261201/local_views_run/{records.json,
  prompts/,views/,traces/,report.md,run_meta.json}`；
- `sft_data/autosplice_visible_fast_20261201/local_views_comparison/{per_image.csv,
  summary.json,report.md}`；
- 工具：`scripts/{run_autosplice_local_views,compare_local_views}.py`；
  `mllm/message_builder.py` 增加仅首轮可选的 `image_paths` 多图附加（默认不变）；
- 无策略改动、无训练。

### 14.20 2026-12-01 Columbia Uncompressed 外部对照 — 待数据上传

**来源/目标**

- 官方来源：Columbia DVMM “Columbia Uncompressed Image Splicing Detection
  Evaluation Dataset”：
  `https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/`
- 官方描述：约 183 张 authentic、180 张 spliced，彩色 TIFF/BMP，757×568 至
  1152×768；spliced 文件名编码相机对（如 `canong3_nikond70_sub_20`）；目录为
  `4cam_auth` / `4cam_splc`，含官方 edgemask 标注（`*_edgemask` /
  `*_edgemask_3`）。用途仅研究、不可再分发，需引用 DVMM/Columbia 与
  Hsu & Chang, ICME 2006。
- 目标：预筛约 15 张单看原图就有具体局部疑点的 spliced 图、约 10 张 authentic
  图；按可见线索（悬浮、透视、边界等）选样，不按专家分数；保留原始文件并转
  JPEG-q95；做与 AutoSplice 同形式的盲审页。

**获取状态（2026-12-01 15:17 CST）**

- 从本实例访问官方页返回 **Cloudflare 403 challenge**（页面未渲染），无法直接
  下载或读取表单字段；未从任何非官方镜像下载数据。
- 官方页面要求填写 download request form，通常需要：
  - Name / 姓名
  - Organization / Affiliation / Institution（单位）
  - Address（地址，部分协议要求）
  - Email（建议单位邮箱）
  - Intended research use（研究用途）
  - 如页面要求协议：签名、日期
- 申请入口（官方页内表单）：
  `https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/`
  直链候选（搜索引用，因 Cloudflare 未能本地核验）：
  `http://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/dlform.html`
- 页面联系人：Jessie Hsu `yfhsu@ee.columbia.edu`；Shih-Fu Chang
  `sfchang@ee.columbia.edu`。
- 下一步：等用户本地申请/下载后上传 `4cam_auth/`、`4cam_splc/` 及官方
  edgemask 目录/压缩包和协议/README；不先用 Dropbox 等镜像替代官方数据。

**上传后处理（待执行）**

- 原文件放 `sft_data/columbia_uncompressed_20261201/raw/`（或用户上传目录），
  保留字节；q95 输入按现有规范 quality=95、subsampling=2 转存。
- 官方 edgemask 先核验文件名/颜色语义，再抽取可见拼接区域；原图与拼接图只有
  在官方标注/文件名能验证同源关系时才记为配对，否则只记录单图。
- 预筛约 15 spliced + 10 authentic；按可见线索和 mask 位置选择，不读取
  PROBE/TruFor/PIM 分数；交付 manifest、samples.csv、盲审页和核对页。
- 审核入口（待数据到位后生成）：
  `sft_data/columbia_uncompressed_20261201/review/index.html`；在此之前不提供
  空页或伪造样本。申请/上传说明：`sft_data/columbia_uncompressed_20261201/README.md`。
- 等用户盲审确认约 10 张明显拼接图后，再用当前快判做独立对照；本轮不跑模型。
- CASIAv1+ 留作后续备选，不启动。

**边界**

当前仅记录来源与申请阻塞，未获取 Columbia 图像、未制作样本/审核页、未跑模型、
未改策略。Columbia 数据仅用于研究对照，不再分发。

**2026-12-01 15:33 上传核对**

- 全局数据集：GenImage 8 个生成器各 1000 张，共 8000 张原图；q95 目录同数。
  MNW+DIV2K 共 1100 张（Fake 1000 / Real 100；四组生成器各 250 + DIV2K 100），
  另有 100 源 × 2 条件的 200 条 q95/original 评测输入。
- 局部篡改：AutoSplice 2273 张 Authentic、3621 张 Forged_JPEG100、1710 个
  Mask；q95 对应 2273/3621。EditBench generated 120 对（dev 20、holdout 100；
  117 对通过严格局部核验）。
- Columbia Uncompressed：`dataset/Columbia/` 已上传
  `4cam_auth.tar.bz2`（245,227,548 B）和 `4cam_splc.tar.bz2`
  （156,194,726 B）；`bzip2 -t` 均通过。auth 183 张 TIFF + 366 个 edgemask，
  splc 180 张 TIFF + 360 个 edgemask；目前仍是压缩包，**尚未解压**，因此
  Columbia 的样本筛选/审核页仍未开始。
- 分类确认：全局 = GenImage + MNW；局部 = Columbia + AutoSplice + EditBench。
  本轮只核对上传与数量，未跑模型、未做样本选择。

### 14.21 2026-12-01 Columbia Uncompressed 自动预筛开发小试

**数据/选样**

- `dataset/Columbia/raw/4cam_auth/`、`4cam_splc/` 已从上传压缩包解包；auth 183
  TIFF、splc 180 TIFF，官方 `edgemask` 子目录保留。q95 仅写
  `sft_data/columbia_uncompressed_20261201/inputs_q95/`。
- 目视浏览 180 张 spliced 的 9 张 contact sheet（带官方 mask 边界叠加），按
  可见线索选 15 张；另从 authentic 选 10 张场景较清楚的图。未读取 PROBE/TruFor/
  PIM 分数，也未把 mask/理由放入模型输入。完整理由见 `manifest.json` /
  `samples.csv`。
- 官方 edgemask 尺寸 15/15 与 q95 对齐；camera2 mask（绿色区域）用于离线区域
  评分，boundary mask（亮红/亮绿）仅作 overlay。未声称同一 spliced 图有官方
  原图配对；`pairing_status` 记录为 `no_official_same_source_pair`。
- 本轮跳过人工盲审；样本清单和 mask/overlay 资产已落盘，未生成盲审页。

**运行协议**

- 15 spliced + 10 authentic，共 25 张；Base Qwen、`request_mode=fast`、
  FIRST LOOK 关闭、`probe+trufor`、同一控制器/阈值；每张单图独立 session，
  mask/选样理由只在离线分析使用。
- 2026-12-01 15:39:44–15:48:14 CST，25/25 完成、0 错误；调用 27 次，
  总耗时 **504.8 s**。

**总结果**

| 指标 | 数值 |
|---|---:|
| spliced 首调局部（TruFor） | **6/15（40.0%）** |
| spliced 首轮 bbox 命中 camera2 mask | **0/15**（首轮 bbox 出现 0/15） |
| spliced 一次调用判对 Fake | **6/15** |
| spliced 检出 Fake | **8/15（53.3%）** |
| spliced Uncertain / Real | 0 / 7 |
| authentic Fake 误报 | **0/10** |
| authentic Uncertain / Real | 0 / 10 |
| 调用数（spliced / authentic） | 17 / 10 |
| 耗时（spliced / authentic） | 367.1 s / 137.7 s |
| Fake 证据来源 | TruFor-only 6、两者 2、PROBE-only 0 |

**首轮分类（15 spliced）**

- 局部具体疑点：**6**（6 张首调 TruFor，均判 Fake；但首轮都没有输出 bbox）。
- 具体疑点但仍先调 PROBE：**2**（`canong3_canonxt_sub_04`、`sub_07`；
  随后补测 TruFor，均判 Fake）。
- 弱/边缘线索但仍先 PROBE：**3**（`sub_09`、`nikond70_sub_03`、
  `canonxt_kodakdcs330_sub_04`；均判 Real）。
- 未指出具体疑点：**4**（`sub_12`、`canong3_kodakdcs330_sub_01`、
  `nikond70_sub_15`、`nikond70_canonxt_sub_04`；均判 Real）。
- 因此 15 张中 8 张最终检出 Fake，其中 6 张首轮局部、2 张先全局后补测；
  7 张漏检的主要问题是“没指出具体疑点”或“只有弱线索”。

**逐图（spliced）**

| sample | first tool | disposition | verdict | bbox hit | calls | Fake evidence |
|---|---|---|---|---:|---:|---|
| canong3_canonxt_sub_02 | trufor | local_specific | Fake | F | 1 | trufor |
| canong3_canonxt_sub_04 | probe | global_specific | Fake | F | 2 | probe+trufor |
| canong3_canonxt_sub_07 | probe | global_specific | Fake | F | 2 | probe+trufor |
| canong3_canonxt_sub_09 | probe | global_weak | Real | F | 1 | — |
| canong3_canonxt_sub_12 | probe | no_clue | Real | F | 1 | — |
| canong3_canonxt_sub_16 | trufor | local_specific | Fake | F | 1 | trufor |
| canong3_kodakdcs330_sub_01 | probe | no_clue | Real | F | 1 | — |
| canong3_kodakdcs330_sub_21 | trufor | local_specific | Fake | F | 1 | trufor |
| canong3_kodakdcs330_sub_23 | trufor | local_specific | Fake | F | 1 | trufor |
| canong3_nikond70_sub_03 | probe | global_weak | Real | F | 1 | — |
| canong3_nikond70_sub_15 | probe | no_clue | Real | F | 1 | — |
| canonxt_kodakdcs330_sub_04 | probe | global_weak | Real | F | 1 | — |
| canonxt_kodakdcs330_sub_14 | trufor | local_specific | Fake | F | 1 | trufor |
| nikond70_canonxt_sub_04 | probe | no_clue | Real | F | 1 | — |
| nikond70_kodakdcs330_sub_06 | trufor | local_specific | Fake | F | 1 | trufor |

- 10 张 authentic 全部首调 probe、最终 Real；无局部首调、无 Fake 误报、
  无弃权。
- 代表成功：`sub_02`（设备/墙面边界，首调 TruFor 0.993，判 Fake）；
  `sub_21`（书本悬空，TruFor 0.999，判 Fake）；`sub_23`（书本/门边界，
  TruFor 0.986，判 Fake）。
- 代表漏检：`sub_09`（孔洞边缘只算弱线索，probe-only → Real）；
  `sub_12`（无明显疑点，probe-only → Real）。
- **区域命中 0/15** 的直接原因是模型首轮全部写 `Suspected Region: none`；
  文字能指出若干疑点，但没有把疑点落成 bbox。官方 mask 尺寸对齐 15/15，
  只是没有模型框可评分。

**产物**

- `sft_data/columbia_uncompressed_20261201/{manifest.json,samples.csv,
  inputs_q95/,masks/,review_assets/,fast_run/{records.json,traces/,run_meta.json},
  analysis/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/{build_columbia_dev_sample,run_columbia_dev_fast,
  analyze_columbia_dev}.py`。

**边界**

Columbia 自动预筛开发小试，未经人工盲审；不据此估计总体性能。本轮未改策略、
未训练，未使用 Casiav1+。区域评分使用官方 camera2 区域，非二值人工编辑 mask；
没有官方同源配对时不做配对结论。

### 14.22 2026-12-01 Community Forensics 384 在 MNW q95 上的独立评测

**目的**

按 §14.x 的 MNW 外部评测协议，独立评测 Community Forensics（CF）能否补回 PROBE
在 4 个 MNW 生成器上的整图生成漏检，以及会新增多少 DIV2K 真图误报。只做推理评测，
未训练、未改 Agent、未改阈值、FIRST LOOK 保持关闭。

**权重/代码版本**

- 模型 `OwensLab/commfor-model-384`，revision
  `6076002bf0d9dd37537f965ee2f06f826c333b61`。
- 代码 `https://github.com/JeongsooP/Community-Forensics`，commit
  `ee5b71d43db0f3779e1edd64ee927b13f2dd6ad4`。
- 预处理器 `OwensLab/commfor-data-preprocessor`，revision
  `3540a3f0d688f8bf492a8aed48613b891f88047e`。
- 本地 `third_party/community_forensics/model_384/model.safetensors`，
  87,262,324 bytes，sha256
  `b89f36275f3bf5e2b040eee36597a8f19db051bff9a473a9cf7b2466284fb387`；
  `config.json` sha256
  `877416e73aac0fdbc1be723f5ddf674e78a2350305865ad9031564b287b60147`。
- 架构 timm `vit_small_patch16_384.augreg_in21k_ft_in1k` + `Linear(384,1)`；
  官方 state dict 的 `vit.` 前缀剥离后 strict 加载，无缺失/多余键。

**运行协议**

- 输入：`dataset/mnw_div2k/inputs_manifest.json` 的 `jpeg_q95` 共 100 张；
  Adobe_Firefly_v4 / ByteDance_Seedream_v4 / Google_Imagen4 / Midjourney_v7
  各 20 张 + DIV2K 真图 20 张。
- 官方测试预处理：`Resize(440)` → `CenterCrop(384)` → `ToTensor`（0–1）→
  ImageNet mean/std；logit 做一次 sigmoid，分数越高越倾向 AI 生成，阈值 0.5。
- PROBE 复用 `sft_data/g8_external_eval/dev1_probe_20261026_2132/scores.jsonl`
  的 q95 分数，按 `variant_id` 对齐，阈值同为 0.5；复算分组 TPR
  .95/1.00/.90/.85 与既有汇总一致。
- 2026-12-01 18:23 CST，100/100 完成、0 错误，耗时 3.81 s（RTX 4080）。
- 管线校验：官方仓库 `test_images/00000274.png`、`00000845.png` 复跑得
  0.9988、0.9569，与官方 notebook 完全一致；`00000420.png` 下载截断未用。

**总体结果（80 生成 + 20 真图）**

| 专家 | TPR | TNR | 平衡准确率 | AUROC |
|---|---:|---:|---:|---:|
| Community Forensics 384 | **0.450** | 0.950 | 0.700 | **0.771** |
| PROBE | **0.925** | 0.950 | 0.938 | **0.994** |

- 判定一致 60/100；OR 融合 TPR 0.925、TNR 0.900；AND 融合 TPR 0.450、TNR 1.000。
- 结论：CF 补回 PROBE 漏检 **0/6**；CF 漏而 PROBE 判对 **38** 张；双方共同漏检
  **6** 张；CF 新增真图误报 **1** 张（DIV2K 0879，CF 0.6290 / PROBE 0.0063），
  PROBE 误报而 CF 判对 1 张（DIV2K 0857，CF 0.0011 / PROBE 0.5684），共同误报 0。
- OR 融合没有任何召回收益，只多 1 张真图误报，故 CF 不适合作为 MNW 的整图第二专家。

**分组结果（每组 20 生成 + 同一批 20 真图）**

| 生成器 | CF TPR | PROBE TPR | CF AUROC | PROBE AUROC |
|---|---:|---:|---:|---:|
| Adobe_Firefly_v4 | 0.65 | 0.95 | 0.863 | 0.995 |
| ByteDance_Seedream_v4 | 0.65 | 1.00 | 0.893 | 1.000 |
| Google_Imagen4 | 0.25 | 0.90 | 0.665 | 0.990 |
| Midjourney_v7 | 0.25 | 0.85 | 0.665 | 0.990 |

- CF 分数双峰：Adobe/ByteDance 中位数 0.819/0.840，Imagen4/Midjourney 仅
  0.043/0.085；后两组分别 11/20、10/20 的生成图 CF 分数 < 0.1。
- q95 不是主因：补充诊断中 CF 生成图均分 original 0.586 / q95 0.601，真图均分
  0.272 / 0.091；压缩主要压低真图分数，未压低生成图分数。

**产物**

- `sft_data/commfor_mnw_20261201/{per_image.csv,comparison.csv,scores.jsonl,
  metrics.json,run_meta.json,report.md}`；
- 工具：`scripts/{commfor_mnw_eval,commfor_mnw_compare}.py`。

**边界与下一步**

- 每生成器 20 张、单阈值、单中心裁剪、无 TTA；结论只针对本 MNW q95 子集，
  不外推到 CF 论文基准。
- GenImage 对照建议：可做一次低成本 dev 诊断（现有
  `sft_data/g8_external_eval/genimage_dev_20261102/scores_probe_only.jsonl`
  6,299 张，CF 约 4–5 分钟），仅用于判断 CF 是“只在 MNW 弱”还是“整体弱”；
  不扩全量、不接入 Agent。优先级低，不影响当前配置。

### 14.23 2026-12-01 AutoSplice 10 对 PIM/TruFor 独立对照

**目的/样本**

按 §14.12 的 EditBench 掩码口径和 §14.22 的独立评测边界，在同一批 AutoSplice
盲审样本上比较 PIM 与 TruFor，判断 PIM 能否补回 TruFor 的局部漏检，以及 PIM
是否值得进入深判按需复核小试。

- 复用 §14.14 盲审确认的 10 对：`62070_0`、`39579_0`、`70091_0`、`54297_0`、
  `68471_1`、`51264_0`、`45269_0`、`69776_0`、`53969_2`、`41234_0`。
- 每对 = 编辑图 + 同源未编辑图，共 20 张 JPEG-q95；每张单独推理，mask/配对
  只在推理后用于离线评分，未放入模型输入。
- 输入清单：`sft_data/autosplice_pim_trufor_20261201/inputs.json`。

**权重/环境/协议**

- TruFor：`/root/autodl-tmp/third_party/TruFor/pretrained_models/trufor.pth.tar`，
  sha256 `ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844`；
  官方 adapter，score>=0.5、map p>=0.5、IoU>=0.1。
- PIM：`/root/autodl-tmp/third_party/pim/weights/ckpt.pth`，667,463,871 B，
  sha256 `ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882`；
  strict load 720 tensors；官方仓库代码 + 隔离 venv（纯 Python mmcv 1.7.2）。
  PIM 无图级 score，只评 map：p>=0.5、IoU>=0.1。
- 预处理沿用 §14.11/§14.12：PIM RGB→512×512、ImageNet 归一化、
  softmax[:,1] 量化 uint8 后 resize 回原图；TruFor 原图直接前向。mask 对齐
  原图尺寸后再评分。
- 2026-12-01 18:34:48–18:35:33 CST；TruFor 20/20、0 失败，7.85 s；
  PIM 20/20、0 失败，2.65 s，GPU 峰值 1.14 GB。
- 运行备注：PIM 首次执行在**报告写入阶段**因相对路径 `relative_to` 报错，
  此时 20/20 推理已完成、`raw/` 已全部落盘；改用绝对路径重跑 2.65 s 生成报告，
  未改模型、权重或预处理。

**总体结果**

| 指标 | TruFor | PIM |
|---|---:|---:|
| 编辑图定位 IoU>=0.1 | **10/10** | **10/10** |
| 编辑图 IoU 均值 | **0.702** | 0.632 |
| mask 覆盖率均值 | **0.773** | 0.675 |
| 编辑特异（原图同区 <10% 且 Δ>=0.2） | **9/10** | 8/10 |
| 原图总高响应均值 | 0.064 | **0.030** |
| 原图总高响应 >=1% | 5/10 | 4/10 |
| 原图同 mask 区 >=10% | 1/10（68471） | 1/10（69776） |

**逐对（编辑图）**

| pair | TF IoU | PIM IoU | TF 覆盖 | PIM 覆盖 | PIM 额外覆盖 | TF 原图同区 | PIM 原图同区 | 备注 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 39579_0 | 0.841 | 0.726 | 0.876 | 0.754 | 0.006 | 0.000 | 0.088 | 双专家定位；TF 覆盖更高 |
| 41234_0 | 0.710 | 0.101 | 0.835 | 0.101 | 0.000 | 0.000 | 0.000 | PIM 贴近命中线，TF 明显更强 |
| 45269_0 | 0.880 | 0.776 | 0.951 | 0.790 | 0.006 | 0.000 | 0.015 | 双专家定位；TF 覆盖更高 |
| 51264_0 | 0.748 | 0.607 | 0.785 | 0.612 | 0.002 | 0.000 | 0.000 | 双专家定位；PIM 原图总响应 1.8% |
| 53969_2 | 0.610 | 0.664 | 0.879 | 0.695 | 0.041 | 0.027 | 0.000 | PIM IoU 略高；TF 原图总响应 31.9% |
| 54297_0 | 0.867 | 0.741 | 0.956 | 0.765 | 0.006 | 0.002 | 0.000 | 双专家定位；TF 覆盖更高 |
| 62070_0 | 0.528 | 0.614 | 0.529 | 0.629 | **0.239** | 0.000 | 0.001 | PIM 额外覆盖 23.9%，原图同区干净 |
| 68471_1 | 0.576 | 0.848 | 0.581 | 0.955 | **0.376** | 0.249 | 0.000 | PIM 额外覆盖 37.6%；TF 原图同区已高 |
| 69776_0 | 0.406 | 0.520 | 0.409 | 0.528 | 0.134 | 0.090 | **0.767** | PIM 增益主要来自原图同区预存响应 |
| 70091_0 | 0.851 | 0.720 | 0.929 | 0.922 | 0.051 | 0.032 | 0.000 | 双专家定位；TF 覆盖更高 |

**补漏/覆盖**

- TruFor 独有定位（PIM 漏）：**无**。
- PIM 独有定位（补 TruFor 漏）：**无**。
- 两者都定位：10 对；两者都漏：0 对。
- **PIM 补回 TruFor 局部漏检 0/10**：TruFor 在本批 10 对全部 IoU>=0.1，没有
  对级漏检可供 PIM 补。
- PIM 在 4 对 IoU 更高：53969、62070、68471、69776；其中 69776 的原图同区
  已有 76.7% 高响应，不能算编辑特异。较干净的像素级补充为 62070（额外覆盖
  23.9%，原图同区 0.09%）和 68471（额外覆盖 37.6%，原图同区 0%），但两对
  都已被 TruFor 定位。
- TruFor 在 41234 明显更强（IoU 0.710 vs 0.101，PIM 仅略高于 0.1）；在
  39579、54297、51264、45269、53969 的 mask 覆盖率也高于 PIM。

**原图误响应**

- PIM 原图总高响应 >=1%：51264、54297、62070、69776（均值 0.030）；TruFor：
  45269、53969、54297、68471、70091（均值 0.064）。
- PIM 新增总响应（PIM>=1% 且 TruFor<1%）：51264、62070、69776；反向 TruFor
  新增：45269、53969、68471、70091。
- 原图同 mask 区 >=10%：PIM 仅 69776（76.7%）；TruFor 仅 68471（24.9%）。
  PIM 新增同区响应 = 69776；TruFor 新增同区响应 = 68471。
- 因此 PIM 的少数 IoU 增益不能直接当作编辑证据；PIM 也不是本轮唯一有原图
  误响应的专家，TruFor 在 53969 的原图总高响应达 31.9%、54297 达 19.8%。

**结论与深判建议**

**不建议让 PIM 进入深判按需复核小试。** 本批 TruFor 已 10/10 定位，PIM 没有
对级补漏；PIM 的编辑特异 8/10 也低于 TruFor 9/10。PIM 的干净像素级增益只在
62070/68471 两对，且不改变已定位的判决；69776 的增益被原图同区 76.7% 预存
响应解释，41234 则贴近命中线。

若未来仍要试，只能限定为：TruFor 已定位但 mask 覆盖不足、PIM 原图同区 <10%、
且 PIM 编辑后 Δ>=0.2；并先在更多编辑类型上验证。当前 10 对不支持接入 Agent，
也不支持用 PIM 替换 TruFor。

**产物**

- `sft_data/autosplice_pim_trufor_20261201/{inputs.json,trufor/{report.json,raw/},
  pim/{report.json,raw/},comparison/{per_pair.csv,comparison.json,report.md,
  heatmaps/,cases/}}`；
- 工具：`scripts/{build_autosplice_local_expert_inputs,pim_editbench5_eval,
  trufor_editbench_dev15_eval,compare_pim_trufor_autosplice10}.py`。

**边界**

只跑 10 对盲审开发样本、20 张图；未使用 EditBench 留出集，未改 Agent/规则/
阈值，未训练，FIRST LOOK 保持关闭。样本量小，不能外推总体性能。

### 14.24 2026-12-01 Columbia 25 张 TruFor 独立结果

**目的/输入**

按 §14.21 的原清单补齐 Columbia Uncompressed 开发小试的 TruFor 独立结果，重点
看快判漏掉的 7 张拼接图，交给 TruFor 后能否找到编辑证据。

- 输入：同一批 15 张拼接图 + 10 张真图的 JPEG-q95，共 25 张；每张单图推理，
  官方 camera2 mask 只在推理后用于离线评分。
- 快判已有 8 张 TruFor 结果（sub_02、sub_04、sub_07、sub_16、sub_21、sub_23、
  sub_14、nikond70_kodakdcs330_sub_06），直接复用原 cache；补跑剩余 7 张拼接图
  （sub_09、sub_12、kodakdcs330_sub_01、nikond70_sub_03、nikond70_sub_15、
  canonxt_kodakdcs330_sub_04、nikond70_canonxt_sub_04）和 10 张真图。
- 权重/预处理/阈值不变：TruFor 官方权重（sha256
  `ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844`），
  原图直接前向；score>=0.5 记图级检出，map p>=0.5，IoU>=0.1 记定位命中。

**运行**

- 先复制快判 8 个 TruFor cache 到 `trufor_full/cache/`，再对 25 张统一过
  `TruForExpert`；实际只对 17 张新图做前向（批量日志 17 张）。
- 2026-12-01 18:48 CST，25/25 完成、0 失败，13.75 s；复用 8 张的分数与快判
  records 最大差 **4.59e-07**，确认 cache 命中且输入一致。

**总体**

| 子集 | n | 图级检出 | 定位命中 | 两项都满足 |
|---|---:|---:|---:|---:|
| 拼接图（全部） | 15 | **15** | **14** | **14** |
| 其中：复用快判 8 张 | 8 | 8 | 8 | 8 |
| 其中：补跑 7 张 | 7 | **7** | **6** | **6** |
| 真图 | 10 | **1（误报）** | — | — |

- 拼接图 IoU 均值 **0.710**；8 张复用结果 IoU 0.818–0.975。
- 唯一未定位的拼接图是 sub_09：score 0.9982，但 IoU 0.005，高响应几乎全在
  camera2 区域之外。

**快判漏掉的 7 张拼接图**

| sample | TruFor score | >0.5 | IoU | 定位命中 | 两项都满足 | map high | 说明 |
|---|---:|:---:|---:|:---:|:---:|---:|---|
| sub_09 | 0.9982 | Y | 0.005 | N | N | 0.678 | 图级检出但未定位 |
| sub_12 | 0.9099 | Y | 0.319 | Y | Y | 0.981 | 图级检出且定位 |
| kodakdcs330_sub_01 | 0.9999 | Y | 0.973 | Y | Y | 0.283 | 图级检出且定位 |
| nikond70_sub_03 | 0.9601 | Y | 0.418 | Y | Y | 0.523 | 图级检出且定位 |
| nikond70_sub_15 | 0.8353 | Y | 0.357 | Y | Y | 0.981 | 图级检出且定位 |
| canonxt_kodakdcs330_sub_04 | 0.9999 | Y | 0.981 | Y | Y | 0.197 | 图级检出且定位 |
| nikond70_canonxt_sub_04 | 0.9893 | Y | 0.172 | Y | Y | 0.350 | 图级检出且定位 |

- **7/7 图级检出；6/7 定位命中 IoU>=0.1；6/7 两项都满足。**
- 6 张命中的 IoU 为 0.172–0.981；sub_09 是唯一“分数高但区域不对”的样本，
  热图单列 `cases/fast_missed_no_localization_*`。
- 8 张复用样本的分数与快判记录逐张一致（最大差 4.59e-07），说明本轮补跑与
  快判使用的输入、权重和预处理一致。

**真图（10 张）**

| sample | score | >0.5 | map high | 最大高响应位置 |
|---|---:|:---:|---:|---|
| canong3_02_sub_02 | 0.3116 | N | 0.0033 | 上中区域 |
| canong3_05_sub_01 | 0.1373 | N | 0.0103 | 右边缘窄条 |
| canong3_08_sub_05 | 0.2509 | N | 0.0104 | 右边缘窄条 |
| canonxt_02_sub_01 | 0.0901 | N | 0.0001 | 左边缘窄条 |
| canonxt_02_sub_06 | 0.0413 | N | 0.0017 | 中左区域 |
| canonxt_05_sub_02 | 0.0508 | N | 0.0127 | 下右区域 |
| nikond70_05_sub_02 | 0.4621 | N | 0.0118 | 下右区域 |
| nikond70_08_sub_01 | 0.3485 | N | 0.0354 | 上右区域 |
| kodakdcs330_02_sub_01 | **0.7361** | **Y** | 0.0206 | 右边缘窄条 + 底部椅脚 |
| nikond70_11_sub_04 | 0.1586 | N | 0.0088 | 下右区域 |

- 图级 >0.5 的真图 **1/10**：kodakdcs330_02_sub_01（0.7361）。其高响应主要在
  右边缘和底部椅脚/轮子，不构成连贯编辑区域，但说明直接采信 TruFor 分数会带
  1 张真图误报。
- 原图高响应面积 >=1% 的共 **6/10**；多数集中在边缘窄条或画面下方背景带，
  不能当作编辑区域证据。

**结论/下一步**

独立 TruFor 对 7 张快判漏检有明确补充价值：**7/7 图级检出、6/7 定位命中、
6/7 两项都满足**，且 6 张的 camera2 IoU 达 0.172–0.981。唯一例外 sub_09
（0.9982 / IoU 0.005）说明不能只给图级分数，必须同时给区域。

建议进入下一步“固定提供 TruFor 证据的快判对照”，但保持 Agent 自主判决，
把 TruFor 分数/区域作为固定证据而不是直接标签；对照中需单列 sub_09 这类
“高响应不在编辑区”的样本，以及 kodakdcs330_02_sub_01 这类真图分数误报。
本轮不跑该对照，等确认。

**产物**

- `sft_data/columbia_uncompressed_20261201/{trufor_inputs.json,
  trufor_full/{report.json,raw/,cache/},trufor_analysis/{per_image.csv,
  fast_missed7.csv,summary.json,report.md,heatmaps/,cases/}}`；
- 工具：`scripts/{build_columbia_trufor_inputs,analyze_columbia_trufor}.py`，
  推理复用 `scripts/trufor_editbench_dev15_eval.py`。

**边界**

只跑 TruFor 独立评测；未改 Agent/规则/阈值，未训练，FIRST LOOK 保持关闭。
样本为 15+10 自动预筛开发集，未经人工盲审；官方 camera2 是相机来源区域，不是
二值人工编辑 mask。

### 14.25 2026-12-01 Columbia 快判 Real 结案 guard 回归

**目的/范围**

按 §14.21/§14.24，复用现有 `fast_real_guard` 做最小修改，让快判在 PROBE 低分、
模型准备判 Real 时，结合原图中的具体或较弱局部疑点判断是否补调局部专家。
只改快判 Real 结案检查的措辞和运行开关；未改专家、阈值、深判、训练，FIRST
LOOK 保持关闭，也不改变首轮自主选工具路径。

**改动**

- `state_machine/controller.py`：保留原触发条件（fast + v3 + 候选 Real +
  整图低分 + 局部能力未测量 + 预算允许），只把一次性结案提示写细：
  - PROBE 低分只减弱整图生成嫌疑，不能排除局部编辑，也不等于局部证据；
  - 若原图仍有具体或较弱局部疑点，或现有证据不足以排除局部编辑，按需补测；
  - 补测后把异常图、可靠性图和原图在同一区域对照；
  - 局部分数高本身不直接决定 Fake；可靠性低或响应不在内容区时不能据此判 Fake；
  - 仍允许说明理由后维持 Real，或判 Uncertain；结论由模型决定。
- `scripts/run_columbia_dev_fast.py`：新增 `--fast-real-guard` 和
  `--trufor-results`，记录 guard 检查；默认仍为关闭，基线不受影响。
- `tests/test_fast_real_guard.py`：新增提示关键词断言和“首调局部 + 单专家 Fake
  不被延迟”用例；5 条通过。全量 `pytest -q`：**1707 passed, 4 skipped**。

**回归协议**

- 原 Columbia 15 张拼接 + 10 张真图，同一批 q95；基线直接复用
  `fast_run/records.json`，guard 复用 `trufor_full/cache` 的 25 张 TruFor 结果。
- 同一 Base Qwen `0c351dd0`、fast、probe+trufor、greedy/non-thinking、
  FIRST LOOK 关闭，每张单图独立 session。
- 2026-12-01 18:58:50–19:09:49 CST；25/25 完成、0 错误。

**总体结果**

| 指标 | 基线 | guard | 变化 |
|---|---:|---:|---:|
| 拼接图判 Fake | 8/15 | 8/15 | 0 |
| 原漏检 7 张判 Fake | 0/7 | **0/7** | 0 |
| 原漏检 7 张判 Uncertain | 0/7 | 0/7 | 0 |
| 原漏检 7 张仍判 Real | 7/7 | 7/7 | 0 |
| 真图判 Fake | 0/10 | **0/10** | 0 |
| 真图判 Uncertain | 0/10 | 0/10 | 0 |
| 调用总数 | 27 | 34 | **+7** |
| 总耗时 | 504.8 s | 659.2 s | **+154.4 s** |
| 拼接图局部首调 | 6/15 | 6/15 | 0；基线 6/6 保留 |
| guard 触发 | — | 17/25 | 拼接 7、真图 10 |
| guard 后补调 / 说明结案 | — | 7 / 10 | — |

**原漏检 7 张**

| sample | 基线 | guard | guard 调用 | 额外调用 | 独立 TruFor |
|---|---|---|---|---|---:|---:|
| sub_09 | Real | Real | probe→trufor | +1 | 0.9982 |
| sub_12 | Real | Real | probe→trufor | +1 | 0.9099 |
| kodakdcs330_sub_01 | Real | Real | probe→trufor | +1 | 0.9999 |
| nikond70_sub_03 | Real | Real | probe→trufor | +1 | 0.9601 |
| nikond70_sub_15 | Real | Real | probe→trufor | +1 | 0.8353 |
| canonxt_kodakdcs330_sub_04 | Real | Real | probe→trufor | +1 | 0.9999 |
| nikond70_canonxt_sub_04 | Real | Real | probe | +0 | 0.9893 |

- **7 张全部触发 guard；6 张补调 TruFor，1 张以“无局部可疑区域”说明后直接
  维持 Real。**
- **挽回为 Fake：0/7；改为 Uncertain：0/7；仍为 Real：7/7。**
- 6 张补调的 TruFor 独立分数为 0.8353–0.9999，异常图/可靠性图也在编辑区
  给出高响应；但模型报告一致地以“高响应只是候选、没有具体内容变化证据”
  为由维持 Real。即 guard 让证据到手，但没有改变模型对局部证据的采信标准。

**真图/右边缘重点**

- 真图 10/10 仍为 Real，**新增 Fake 0、新增 Uncertain 0**。
- 仅 `canonxt_05_sub_02` 真图被 guard 后补调 TruFor（0.0508），仍判 Real。
- 右边缘高响应真图 `kodakdcs330_02_sub_01`：基线 Real、guard Real；guard
  触发 1 次但模型**没有调用 TruFor**，以“无视觉异常”说明后维持 Real。
  独立 TruFor 为 0.7361，高响应在右边缘窄条 + 底部椅脚；本轮没有把它变成
  误报，但也说明“高响应非内容区”没有被当作编辑证据。

**结论**

现有 guard 机制在 Columbia 上**运行正确、但判决无收益**：7 张漏检全部触发，
6 张拿到 TruFor 高响应，最终仍 0 张改判；代价 +7 次调用、+154.4 s。真图没有
新增误报，首调局部路径完整保留（6/6）。按当前行为，**不建议直接把该 guard
作为默认快判规则**。

若继续，需要改的是“局部证据如何被采信”（例如可靠区域高响应 + 原图弱疑点
能否互相支持），而不是继续增加补调次数；这会是另一项规则变更，需在新的
样本上回归，不能在本轮 7 张上反复调参。本轮未做该进一步修改。

**产物**

- `sft_data/columbia_uncompressed_20261201/{fast_run_guard_20261201/,
  guard_comparison/{per_image.csv,comparison.json,report.md},guard_run.log}`；
- 修改 `state_machine/controller.py`、`scripts/run_columbia_dev_fast.py`、
  `tests/test_fast_real_guard.py`。

**边界**

只跑 Columbia 15+10 开发集；未改专家/阈值/深判，未训练，FIRST LOOK 关闭。
样本量小，不能外推总体性能。

### 14.26 2026-12-01 五数据集 40 张 Base 快判小试

**目的/样本**

用当前默认快判做一次跨数据集开发小试，观察 Base Qwen 的总体判定和自主工具
调用；只评测，不改 Agent/规则/阈值，不训练。固定种子 **20261201**，共 40 张
JPEG-q95，每张单图独立 session，标签/配对/mask 只在离线统计使用。

- GenImage：4 张生成图（随机抽 4 个不同生成器，BigGAN、Glide、SD15、VQDM）
  + 4 张真图；只取 `no_known_use=True`。
- MNW + DIV2K：四个 MNW 生成器各 1 张 + 4 张 DIV2K 真图。
- AutoSplice：从 220 张 dev localization subset 随机抽 4 个 forged base，各取
  1 个编辑 variant + 同源 authentic；本轮抽中 50949_2、64392_2、70124_2、
  43680_2。
- Columbia：从 25 张 dev screen 随机抽 4 张 spliced + 4 张 authentic。
- EditBench generated：从 20 对 dev 随机抽 4 对；原图和编辑图的**总体真值都
  按 Fake**（原图本身是生成的），分两组统计。
- 样本清单：`sft_data/five_dataset_screen40_20261201/{samples.json,samples.csv}`。
  随机种子抽中了 AutoSplice 43680、EditBench 086_gecko 等此前分析过的样本，
  未按此前结果剔除，存在轻微选择偏差；这是 40 张开发小试，不是随机总体估计。

**配置**

- Base Qwen3-VL-8B-Instruct @ `0c351dd0`，fast，greedy/non-thinking，
  probe+trufor；模型自主选择工具。
- FIRST LOOK 关闭、`fast_real_guard=False`、四宫格关闭、LoRA 关闭；阈值不变。
- 2026-12-01 19:32:23–19:43:57 CST；40/40 完成、0 错误；总耗时 693.6 s。

**总体结果**

| 数据集 | n | 判对（弃权计入分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| GenImage | 8 | 6/8（75.0%） | 3/4 | 1/4 | 1 | 8/0 | 8 | 145.3 s |
| MNW | 8 | 5/8（62.5%） | 2/4 | 1/4 | 2 | 8/0 | 9 | 168.6 s |
| AutoSplice | 8 | 5/8（62.5%） | 2/4 | 1/4 | 0 | 8/0 | 8 | 106.8 s |
| Columbia | 8 | 4/8（50.0%） | 0/4 | 0/4 | 1 | 8/0 | 9 | 144.6 s |
| EditBench | 8 | 8/8（100.0%） | 8/8 | — | 0 | 8/0 | 8 | 128.2 s |
| **合计** | 40 | **28/40（70.0%）** | **15/24** | **3/16** | **4** | **40/0** | **42** | **693.6 s** |

- 总准确率 28/40 = 70.0%，弃权 4 张计入分母；判错 8 张。
- 总调用 42 次，均值 1.05 次/图；总耗时 693.6 s，均值 17.34 s/图。
- **首调专家 40/40 都是 probe，没有任何一张首调 TruFor；首轮 `Suspected Region`
  也 40/40 为 `none`。** 只有 2/40 在 probe 后补调 TruFor（MNW Midjourney、
  Columbia sub_07），两张都判 Uncertain，没有转为 Fake。
- 真图误报 3 张：GenImage `54040988...`、MNW DIV2K 0857、AutoSplice
  64392 authentic；Columbia 0。

**拼接图局部首调 / Fake 依据**

| 子集 | n | 局部首调 | 比例 | 判 Fake | Fake 依据 |
|---|---:|---:|---:|---:|---|
| AutoSplice 编辑图 | 4 | 0 | 0.0% | 2 | probe_only 2 |
| Columbia spliced | 4 | 0 | 0.0% | 0 | — |

- AutoSplice：50949_2 Real、64392_2 Fake、70124_2 Fake、43680_2 Real；
  两张 Fake 都是 probe 单调用，没有局部证据。同源真图 64392 authentic 被
  probe 0.981 误报为 Fake。
- Columbia：4 张 spliced 中 0 Fake、1 Uncertain（sub_07，probe→TruFor 0.999，
  TruFor 高响应但未证明内容变化）、3 Real；4 张 authentic 全部 Real，包括
  右边缘高响应的 `kodakdcs330_02_sub_01`。

**EditBench generated：原图 / 编辑图分开**

| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 提到局部编辑 | 局部编辑为依据 | Fake 依据 |
|---|---:|---:|---:|---:|---|---:|---:|---|
| original（生成原图） | 4 | 4 | 0 | 0 | 4/0 | 4 | **0** | probe_only 4 |
| edited（局部编辑版） | 4 | 4 | 0 | 0 | 4/0 | 4 | **0** | probe_only 4 |

- 两组总体真值都按 Fake 计；8/8 都是 probe 单调用判 Fake。
- 8/8 报告都只把局部编辑写成“未测量/未检测/非必需”的限制，**没有一张把
  局部编辑作为 Fake 的判定依据**；主要依据都是 probe 的整图 AI 生成分数。

**结论**

- 这批 40 张里，Base Qwen 的自主调用几乎固定为“先 probe”，即使 Fast prompt
  允许并鼓励在具体局部疑点下先调局部专家；40/40 首轮不写区域，局部首调
  0/8（AutoSplice+Columbia 拼接图）。
- 判 Fake 主要靠 probe 的整图生成分数；TruFor 只在 2 张 Uncertain 上被补调，
  没有改变判决。EditBench 的编辑图也没有把局部编辑写为依据。
- 真图误报 3 张全部来自 probe 高分；Columbia 的右边缘高响应真图仍判 Real，
  没有因 TruFor 新增误报。
- 这是 40 张开发小试，不能外推总体性能；但“首调 probe 固化、局部工具被动
  补调”与本轮 AutoSplice/Columbia 的低检出一致，后续若要提高局部编辑检出，
  需要先解决首轮视觉定位/工具选择，而不是只换专家阈值。

**产物**

- `sft_data/five_dataset_screen40_20261201/{samples.json,samples.csv,records.json,
  run_meta.json,traces/,analysis/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/{build_five_dataset_screen40,run_five_dataset_screen40,
  analyze_five_dataset_screen40}.py`；
- `run.log`、`trufor_raw/` 为本地产物，不入库。

**边界**

40 张开发小试，样本量小且随机抽中若干旧样本；不能外推总体性能。未改
Agent/规则/阈值，未训练，FIRST LOOK/Real guard/四宫格/LoRA 均关闭。

### 14.27 2026-12-01 FIRST LOOK / LAST CHECK 共用开关与 Base 深判 40 图回归

**目的/开关**

把首轮观察和结案前复核抽成快判、深判共用的两个独立开关，默认关闭；快判日常
配置继续保持关闭。复用现有提示与控制器逻辑，不改专家、阈值、TruFor 对齐裁剪
和触发方式。

- `first_look=True`：快判/深判共用 `FIRST_LOOK` 首轮观察提示；模型先检查原图
  的支撑/透视/边界/光照/反射，写出 `Suspected Region` 与 `Suspected Anomalies`，
  再自主选择首调专家。快判仍输出 `verdict+report`，深判仍输出 joint 两维 +
  synthesis。
- `last_check=True`：
  - 快判：复用原 `fast_real_guard`，只在候选 Real + 整图低分 + 局部能力未测量时
    触发一次 Real 结案检查；
  - 深判：复用原 `coverage_check`（证据覆盖复核）和 `preclose_check`（Uncertain
    引用未测专家的结案前补测），二者改为由 LAST CHECK 控制；
  - 关闭时跳过这两类额外复核；ledger/格式校验、工具去重、预算和 certainty/
    synthesis 的既有基础校验不变。
- 兼容旧调用：`fast_first_look=True` 仍是 fast-only 旧开关；
  `fast_real_guard=True` 仍是 fast-only 旧 Real 检查。新代码用
  `build_pipeline(..., first_look=True, last_check=True)` 显式开启。
- 用法示例：
  `build_pipeline("qwen", tools=("probe","trufor"), request_mode="deep",
  first_look=True, last_check=True, fast_first_look=False,
  fast_real_guard=False)`。

**代码改动**

- `mllm/message_builder.py`：新增共用 `FIRST_LOOK` 常量与
  `build_forensic_prompt(..., first_look=...)`；fast/deep 同一段提示，模式各自
  保留原 verdict schema。旧 `fast_first_look` 继续只作用于 fast。
- `main.py`：`build_pipeline` 新增 `first_look`、`last_check`；旧参数保留。
- `state_machine/controller.py`：`ForensicStateMachine` 新增 `last_check`；
  fast Real guard 可由 `last_check` 开启；deep 的 coverage/preclose 加同一开关；
  新增 `last_check_checks` 审计（`kind=real_guard/closing_gap/coverage_review`，
  记录 candidate、工具、after_check），并写入 trace counters。
- `tests/test_shared_first_look_last_check.py` 新增 3 条；既有 fast guard/prompt/
  deep coverage-preclose 测试补充新开关。全量 `pytest -q`：**1712 passed,
  4 skipped**。

**Base 深判 40 图回归**

- 同一批固定种子 40 张 q95；Base Qwen3-VL @ `0c351dd0`、deep、probe+trufor；
  `first_look=True`、`last_check=True`；`fast_first_look=False`、
  `fast_real_guard=False`、四宫格/LoRA 关闭。
- 2026-12-01 20:16:39–20:57:17 CST；40/40 完成、0 错误；总耗时 **2438.6 s**，
  总调用 **77** 次（均值 1.93）；快判参考为 693.6 s、42 次。

**总体（快判参考 vs 深判）**

| 模式 | 判对（弃权分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---|---:|---:|
| 快判参考 | 28/40（70.0%） | 15/24 | 3/16 | 4 | 40/0 | 42 | 693.6 s |
| 深判 FIRST LOOK+LAST CHECK | **32/40（80.0%）** | **20/24** | 3/16 | **2** | **35/5** | 77 | 2438.6 s |

- 深判比快判 **+4 张**；真图误报不增（3/16），弃权 4→2。增益集中在
  AutoSplice（5→6）和 Columbia（4→7）；GenImage/MNW/EditBench 判对数不变。
- 首轮 `Suspected Region` 非 none 仍只有 **2/40**；首调 TruFor **5/40**。

**分数据集（深判）**

| 数据集 | n | 判对 | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| GenImage | 8 | 6/8 | 4/4 | 1/4 | 1 | 8/0 | 16 | 449.5 s |
| MNW | 8 | 5/8 | 2/4 | 1/4 | 0 | 8/0 | 16 | 525.6 s |
| AutoSplice | 8 | 6/8 | 3/4 | 1/4 | 1 | 8/0 | 16 | 484.0 s |
| Columbia | 8 | 7/8 | 3/4 | 0/4 | 0 | 5/3 | 13 | 424.0 s |
| EditBench | 8 | 8/8 | 8/8 | — | 0 | 6/2 | 16 | 555.4 s |

**整图/局部分项（只算明确标签）**

| 分项 | n | 判对 | 弃权 | 判错 |
|---|---:|---:|---:|---:|
| 整图生成（GenImage+MNW+EditBench） | 24 | 20 | 0 | 4 |
| 局部篡改（AutoSplice+Columbia+EditBench） | 24 | 15 | 7 | 2 |

- 整图分项不含 AutoSplice/Columbia（真实底图+局部编辑），局部分项不含
  GenImage/MNW（无局部编辑真值）。
- EditBench 原图/编辑图都按整图 AI-generated；局部真值分别为 Not tampered /
  Tampered。

**拼接图局部首调 / Fake 依据**

| 子集 | n | 局部首调 | 比例 | 判 Fake | Fake 主要依据 |
|---|---:|---:|---:|---:|---|
| AutoSplice 编辑图 | 4 | 0 | 0.0% | 3 | 局部 2、整图 1 |
| Columbia spliced | 4 | 3 | 75.0% | 3 | 局部 3 |

- AutoSplice：50949_2 局部证据、70124_2 整图证据、43680_2 局部证据；
  64392_2 为 Uncertain。FIRST LOOK 仍未让 AutoSplice 局部首调（0/4）。
- Columbia：sub_04/sub_07 首调 TruFor，sub_12 首调 TruFor 但局部
  Uncertain；3 张 Fake 均以局部证据为主要依据；nikond70_canonxt_sub_04
  仍为 Real。4 张 authentic 全 Real，含右边缘高响应真图。

**EditBench 原图/编辑图**

| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 局部 Tampered | 局部编辑为依据 |
|---|---:|---:|---:|---:|---|---:|---:|
| original | 4 | 4 | 0 | 0 | 3/1 | 0 | **0** |
| edited | 4 | 4 | 0 | 0 | 3/1 | 1 | **0** |

- 8/8 都判 Fake，整体依据都是 probe 的整图 AI 生成分数；局部编辑只在分项/
  限制中出现。038_gecko edited 的局部维度写成 Tampered，但报告明确说整体
  Fake 由 whole_image_generation=AI-generated 支持，仍不算“局部编辑为依据”。

**LAST CHECK**

- 触发 **40/40**；42 条复核（coverage 35、closing-gap 7）；37 张补测，
  5 张说明后维持；2 个 session 先后收到两类复核。
- **6 张结论改变**，全部是 Fake 真值，且全部由 Real/Uncertain 改为 Fake：

| sample | 数据集 | 结果 | LAST CHECK 前 → 后 |
|---|---|---|---|
| BigGAN 319 | GenImage | Fake | Uncertain → Fake |
| 50949_2 | AutoSplice | Fake | Real → Fake |
| 70124_2 | AutoSplice | Fake | Uncertain → Fake |
| 43680_2 | AutoSplice | Fake | Uncertain → Fake |
| 038_gecko original | EditBench | Fake | Uncertain → Fake |
| 086_gecko edited | EditBench | Fake | Uncertain → Fake |

- 没有把原本正确的结论改错，也没有新增真图 Fake 误报。

**结论**

- 两个开关按预期工作：FIRST LOOK 在 Columbia 上带来 3/4 拼接图局部首调；
  LAST CHECK 触发 40/40，补测 37 张，改判 6 张（全部正确方向）。
- 深判总体 32/40（80.0%），比快判参考高 4 张，真图误报不增；代价是调用
  42→77、耗时 693.6→2438.6 s（约 3.5 倍）。
- 整图分项 20/24、局部分项 15/24（7 张弃权、2 张判错）；局部仍是短板。
  AutoSplice 的局部首调仍为 0/4，说明 FIRST LOOK 的收益依赖图像域/可见线索，
  不是普遍提升。
- 快判日常配置保持 FIRST LOOK / LAST CHECK 关闭；深判如需复核可显式开启。

**产物**

- `sft_data/five_dataset_screen40_20261201/deep_first_last/{records.json,
  run_meta.json,traces/,analysis/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/{run_five_dataset_deep_shared,analyze_five_dataset_deep_shared}.py`；
- `deep_run.log`、`trufor_raw/` 为本地，不入库。

**边界**

40 张开发小试，样本量小，不能外推总体性能；未改专家/阈值，未训练。LAST CHECK
的 deep 复核统计包含 coverage 和 closing-gap 两类；不是单一提示的消融。

### 14.28 2026-12-01 修复 LAST CHECK 误伤快判基础补测

**问题**

`ba61972` 把 `closing_gap`（Uncertain 明确引用未调用专家作为证据缺口时的补测提醒）
统一挂到了 `last_check` 下。快判日常关闭 LAST CHECK 后，这条**基础弃权补测检查**
也被跳过，改变了快判原有行为：模型准备以“某个仍可用、尚未调用的专家未测量”
为由弃权时，不再得到一次补测提醒。

**修复**

- `state_machine/controller.py` 的 `closing_gap` 条件改为：
  `HALTING_POLICY == "v3" and accepted and (request_mode == "fast" or last_check) ...`
  - 快判：无论 LAST CHECK / 旧 `fast_real_guard` 是否开启，基础 `closing_gap`
    始终可用；仍记录在 `preclose_checks`，`mode="fast"`，提示文案为
    `结案前检查`，不写入 `last_check_checks`。
  - 深判：维持现状，由 `last_check` 控制 `closing_gap` 和证据覆盖复核；
    触发时写入 `last_check_checks`，提示文案为 `LAST CHECK（深判结案补测复核）`。
- 快判 LAST CHECK 仍只控制额外的 Real 结案检查（原 `fast_real_guard` 路径），
  旧 `fast_real_guard=True` 兼容不变；快判 Fake 单专家结案和 FIRST LOOK 路径
  未改。
- 日志/审计区分：快判基础补测只在 `preclose_checks`；`last_check_checks` 只包含
  深判复核和快判 REAL 检查。
- 未改 FIRST LOOK、TruFor 对齐裁剪、专家池、阈值；未重跑 40 张深判，§14.27
  的深判结果不受影响。

**测试**

- 新增 `tests/test_shared_first_look_last_check.py`：
  - `test_fast_closing_gap_is_available_without_last_check`：快判
    `last_check=False`，TruFor 已测、候选 Uncertain 明确写“未调用 PROBE”；
    仍触发一次 `结案前检查`，随后补调 PROBE，`preclose_checks[0].mode="fast"`、
    `after_check="called"`，`last_check_checks=[]`。
  - `test_fast_last_check_still_does_not_enable_the_real_guard_when_off`：
    快判关闭时低分 Real 仍不触发 Real 检查。
  - `test_deep_last_check_off_skips_closing_gap`：深判关闭时跳过
    `closing_gap`，`preclose_checks=[]`、`last_check_checks=[]`。
  - 既有深判开启 LAST CHECK 的 coverage/closing-gap 测试保持通过。
- 全量 `pytest -q`：**1715 passed, 4 skipped**。

**产物**

- 修改 `state_machine/controller.py`、`tests/test_shared_first_look_last_check.py`；
- 更新 `plan.md`、`claude_operation_log.md`。

### 14.29 2026-12-01 PIM 接入深判与 EditBench 041/088/015 验收

**接入方式**

- 官方实现/权重：`/root/autodl-tmp/third_party/pim/repo` +
  `/root/autodl-tmp/third_party/pim/weights/ckpt.pth`（667,463,871 B，sha256
  `ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882`）；
  隔离环境 `third_party/pim/venv`（mmcv 1.7.2；PIM 需要的 mmseg 模块）。
- 新增 `experts/pim.py`：`PIMExpert` strict load，RGB→512×512、ImageNet
  normalization、softmax(logits)[:,1]、uint8 量化后 resize 回原图；**只输出
  map 和高响应区域，没有图级分数，也没有 confidence map**。
- 能力接口：`experts/capability_registry.json` 新增 `pim` →
  `pim_expert` / `local_manipulation` / order 50 / artifact `anomaly_map`；
  `main.build_pipeline` 在显式 `tools` 含 `pim` 时构造；`EXPERT_KEY_MAP` /
  `EXPERT_SOURCE_MAP`、Parser 的 `<call_pim>` 同步注册。
- 证据：token 记录 `raw_metric=None`、`score_available=False`、map stats 和
  high-response bbox/region；artifact 是 original crop + PIM anomaly map 两栏。
  Tokenizer 对 map-only 局部工具不补造分数；artifact_meaning 说明“无 confidence
  map、无图级分数”。EvidenceConsistencyChecker 对 map-only token 跳过分数带校验。
- 深判 prompt 增加 PIM 专用提示：文字/字母/水印区域、另一位局部工具低置信或
  region 未覆盖时，先调用 `<call_pim>` 复核；否则说明现有 map 为何已足够。
  FIRST LOOK / LAST CHECK / TruFor 对齐裁剪未改；快判默认配置未加 PIM。

**验收协议**

- EditBench 开发集 3 对：`041_letter_style_real`、`088_letter_style_real`、
  `015_sawfish`，原图+编辑图共 6 张 q95；每张单图独立 session。
- Base Qwen3-VL @ `0c351dd0`，deep，FIRST LOOK + LAST CHECK 开启；
  Arm A `probe+trufor`（12 calls / 420.6 s），Arm B
  `probe+trufor+pim`（11 calls / 415.8 s）；标签/mask 只做离线核对。

**总体结果**

| arm | 总体判 Fake（全 6 张真值 Fake） | 局部分项正确 | 调用 | 耗时 |
|---|---:|---:|---:|---:|
| probe+trufor | **4/6** | 2/6 | 12 | 420.6 s |
| probe+trufor+pim | **3/6** | 2/6 | 11 | 415.8 s |

- **PIM 实际调用 0/6；局部结论变化 0 张。**
- 唯一总体变化：`041_letter_style_real edited` 从 Fake 改为 Uncertain；不是 PIM
  证据导致，而是 PIM 臂只调了 TruFor、未调 PIM，整图维度留成 Uncertain。
- 原图新增局部 Tampered 误报：0；但 PIM 未调用，不能据此认为 PIM 安全。

**逐对**

| pair | variant | TruFor arm | PIM arm | PIM arm order | PIM 调用 |
|---|---|---|---|---|---|
| 041 | original | Fake (AI/Uncertain) | Fake (AI/Uncertain) | trufor→probe | N |
| 041 | edited | Fake (AI/Uncertain) | Uncertain (Uncertain/Uncertain) | trufor | N |
| 088 | original | Real (Real/Not tampered) | Real (Real/Not tampered) | probe→trufor | N |
| 088 | edited | Real (Real/Not tampered) | Real (Real/Not tampered) | probe→trufor | N |
| 015 | original | Fake (AI/Uncertain) | Fake (AI/Uncertain) | probe→trufor | N |
| 015 | edited | Fake (AI/Tampered) | Fake (AI/Tampered) | probe→trufor | N |

- 模型在 041/088/015 的 trace 中均以“TruFor 已测量/足够，PIM 非必需”为由
  跳过 PIM；水印/文字区域被解释为水印而非编辑。PIM 专用提示没有改变选择。
- PIM 适配器本身已验证：单张 041 edited 的 PIM 高响应面积 **0.1050**，与既有
  `pim_new15` 结果一致；mock 管线可生成 original+anomaly 两栏，token 明确
  `score_available=False`、无图级分数。
- PIM 对 041/088/015 的离线潜力只能引用 §14.12：编辑图 IoU 0.421 / 0.500 /
  0.620；本轮没有新的 Agent 证据。

**结论/建议**

PIM 已作为可选第二位局部专家接入能力接口和深判 prompt，但 **Base Qwen 在
本批 6 个 session 中自主调用 0 次**，没有提供新证据、没有改变局部结论，且
PIM 臂总体从 4/6 降到 3/6（041 edited 变 Uncertain）。因此：
- 不建议默认把 PIM 接入深判或启用为日常配置；
- 若继续，应先做“第二位局部专家选择策略”的小批对照（例如 LAST CHECK 明确
  要求复核文字/水印区域、或固定第二视图），再重新验收；不能把本轮 0 调用
  当作 PIM 无效，也不能当作 PIM 安全。

**产物**

- `experts/pim.py`、`experts/capability_registry.json`、`main.py`、
  `mllm/message_builder.py`、`utils/parser.py`、
  `state_machine/evidence_tokenizer.py`、`utils/evidence_consistency.py`、
  `tests/test_pim_expert.py`；
- `sft_data/pim_acceptance_20261201/{samples.json,trufor_arm/,
  pim_arm/,comparison/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/{build_pim_acceptance6,run_pim_acceptance6,
  analyze_pim_acceptance6}.py`。

**边界**

3 对 EditBench 案例、6 张图；PIM 无图级分数/置信图；未改 FIRST LOOK、
LAST CHECK、TruFor 对齐裁剪、专家池和阈值；未训练。`pim_raw/` 与
`trufor_raw/` 为本地缓存，不入库。

### 14.30 2026-12-01 PIM 第二位局部专家判读与 3 图回归

**共用判读流程**

- 沿用现有 `JOINT_GUIDANCE` / `PIM_GUIDANCE`：局部判断必须把原图、异常图、
  可靠性图和同一区域内容放在一起看。异常响应与可疑内容对齐且可靠性高，可支持
  局部编辑；疑点区域已被覆盖、可靠性高且异常响应弱，可减弱怀疑；可靠性低、
  覆盖不足或响应只在网络水印/边框时，该疑点仍待解释。
- `state_machine/controller.py` 新增 PIM 专用 LAST CHECK 分支（`_last_check`
  控制）：当 PIM 仍可用且未测量、已有局部能力测量、候选结案已接受，且模型
  自己的 report/synthesis 同时提到局部疑点（文字/字母/水印/边缘等）和未解决
  线索（可靠性低/覆盖不足/无法确认/未测量等），发送一次
  `LAST CHECK（第二位局部专家 PIM）`，由模型决定调用 `<call_pim>` 或说明现有
  TruFor 已覆盖；每 session 一次。快判/深判共用条件，按各自候选输出读取。
- 触发记录写入 `last_check_checks` 的 `kind="pim_review"`；PIM 调用和最终结案
  仍走现有证据/LAST CHECK 审计。阈值、TruFor 对齐裁剪、FIRST LOOK/LAST CHECK
  默认值未改。

**回归协议**

- EditBench 041 edited、088 edited、015 未编辑原图，共 3 张 q95。
- Base Qwen3-VL @ `0c351dd0`，deep，FIRST LOOK+LAST CHECK 开启；
  `probe+trufor+pim`；与 §14.29 的 `probe+trufor` 结果逐图比较。
- 041/088 edited 用官方 mask 离线算 PIM IoU；015 原图无 mask。

**结果**

| sample | 基线 verdict/local | PIM arm verdict/local | order | PIM | PIM high | PIM IoU | region |
|---|---|---|---|---|---:|---:|---:|---|
| 041 edited | Fake/Uncertain | Uncertain/Uncertain | trufor→pim | **Y** | 0.1050 | **0.5148** | [387,606,1000,1000] |
| 088 edited | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | 0.0 | — |
| 015 original | Fake/Uncertain | Fake/Uncertain | probe→trufor | N | — | — | — |

- PIM 实际调用 **1/3**（041 edited）；局部结论变化 **0**；总体结论变化 1
  （041 edited Fake→Uncertain）。
- 041：模型明确指出右下角蓝色 M 异常、TruFor 在该处可靠性低；LAST CHECK 触发
  PIM，PIM 热图高响应落在 M 区域，IoU 0.5148。模型调用后仍以“PIM 无置信图/
  图级分数，TruFor 分数低且该处低可靠”保留局部 Uncertain；复核发生但没有改判。
- 088：模型未把该图局部判为可疑（Not tampered），未触发 PIM；仍为 Real/
  Not tampered，局部漏检未改善。
- 015 原图：PIM 复核被触发，但模型说明后跳过，PIM 未调用；局部保持 Uncertain，
  **没有把水印误判为 Tampered**。
- 3 张总体判 Fake：基线 2/3，PIM arm 1/3；局部分项正确均为 0/3（041/015
  Uncertain、088 Not tampered，均未达真值）。

**结论**

PIM 专用 LAST CHECK 已能在 041 这类“文字/水印疑点 + TruFor 局部可靠性低”的
情形触发一次有效复核，模型确实调用 PIM 并看到对齐热图（IoU 0.5148）；但 PIM
只有 map、没有置信图/图级分数，模型仍不愿把局部结论改为 Tampered。015 的
水印没有被误判为编辑，但 PIM 也未实际调用。**保留 PIM 为可选第二位局部专家，
不建议默认启用**；若希望 map-only PIM 能改变局部结论，需要另行定义其证据权重
或固定第二视图策略，再到更大样本复验。

**产物**

- `state_machine/controller.py`（PIM review）、`tests/test_shared_first_look_last_check.py`；
- `sft_data/pim_followup_20261201/{samples.json,pim_arm/,
  comparison/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/analyze_pim_followup3.py`；runner 复用
  `scripts/run_pim_acceptance6.py --samples ...`。

**边界**

3 张回归样本；PIM 无图级分数/置信图；未改专家池、阈值、对齐裁剪或两个开关
默认值，未训练。§14.29 的 6 张无 PIM 调用结果仍保留为上一轮记录。

### 14.31 2026-12-01 PIM 复核提示移到 TruFor 证据返回流程与 6 对新样本对照

**规则调整**

- 移除 §14.30 的 PIM 专用结案关键词分支（`kind="pim_review"`）；不再要求模型在
  LAST CHECK 时用关键词触发。
- 共用局部能力说明新增：多个局部工具同时服务时，第一位工具在具体区域可靠性低、
  覆盖不足或定位不清，可以用第二位局部工具复核同一区域；第二张 map 仍是候选，
  不是证明。
- `state_machine/controller.py` 在任意局部工具返回对齐原图/异常图（以及可用时的
  可靠性图）后，若还有可用且未调用的局部专家，立即发送一次
  `局部证据复核提示`：若同一区域疑似被填补、重绘或替换，而当前工具可靠性低、
  覆盖不足或定位不清，可调用另一位局部专家；疑点是否值得补测由模型判断。该提示
  与 FIRST LOOK / LAST CHECK 开关无关，快判/深判共用；当前另一位专家是 PIM。
- 移除 PIM 专用 prompt 段，保留通用 LAST CHECK；快判/深判共用
  PROBE、TruFor、PIM 工具池。阈值、TruFor 对齐裁剪、两个开关默认值未改。
- 审计新增 `local_followup_hints`；新增/调整测试确认快判、深判在 LAST CHECK
  关闭时，TruFor 证据返回后仍收到复核提示。全量 `pytest -q`：
  **1719 passed, 4 skipped**。

**选样**

- EditBench 开发集 6 对、共 12 张 q95；选样不参考专家跑分：
  `025_dog`、`034_pangolin`、`050_bird`、`076_rodent`、`102_cat`、
  `112_letter_style_real`。
- 排除：`015_sawfish`、`041_letter_style_real`、`088_letter_style_real`
  （曾参与 PIM 规则调整）；`038_gecko`、`058_pangolin`、`064_triangle`、
  `086_gecko`（40 图总屏幕用过）。覆盖 color/shape/size/count 和
  painting/real/indoor/outdoor；100 对留出集未动。

**对照**

- 同一批 12 张，Base Qwen deep，FIRST LOOK+LAST CHECK 开启；Arm A
  `probe+trufor`，Arm B `probe+trufor+pim`；每张单图；缓存口径相同。

| arm | 总体判 Fake | 局部分项正确 | 调用 | 耗时 |
|---|---:|---:|---:|---:|
| probe+trufor | 8/12 | 5/12 | 24 | 774.1 s |
| probe+trufor+pim | 8/12 | 5/12 | 24 | 812.6 s |

- **PIM 实际调用 0/12；没有 PIM 热图可评，也没有编辑区域被补到。**
- 逐图 trace 确认 B 组在 TruFor 返回后收到了 `局部证据复核提示`，但模型仍以
  “TruFor 已覆盖/足够、PIM 非必需”为由跳过；包括 112 edited 这种 TruFor
  可靠性中等、文字/数字区域仍有疑点的样本。
- 局部结论变化 1 张：`112_letter_style_real edited` 从 Not tampered 变为
  Uncertain（B 组多了一个可选工具/提示，不是 PIM 证据导致）；真值为 Tampered，
  因此不是改善。总体结论 0 变化。
- 原图新增局部 Tampered 误报 0；编辑图局部补回 0、局部丢失 0。
- A/B 总体均 8/12、局部均 5/12；B 组调用相同 24 次，耗时多 38.5 s。

**结论**

复核规则现在位于共用能力说明和 TruFor 证据返回点，符合“与 FIRST LOOK /
LAST CHECK 开关无关”的要求；测试也确认两种模式在 LAST CHECK 关闭时会收到提示。
但在这 6 对新样本上，Base Qwen **仍然一次也没有选择 PIM**，因此：
- 不能声称 PIM 在本批提供了新证据或改善局部结论；
- 不建议默认启用 PIM；当前收益仍只来自证据提示本身（且 112 edited 的结果更差）；
- 若要让模型实际使用第二位局部专家，需要进一步改“何时必须补测”的选择策略，
  或固定第二视图，而不是继续增加提示文字；应在新样本上再验收。

**产物**

- 代码：`experts/capability_registry.json`、`mllm/message_builder.py`（移除
  PIM 专用段）、`state_machine/controller.py`（TruFor 证据返回提示）、
  `tests/test_shared_first_look_last_check.py`；
- 选样：`sft_data/pim_editbench6_20261201/samples.json`；
- 结果：`sft_data/pim_editbench6_20261201/{trufor_arm/,pim_arm/,
  comparison/{per_image.csv,summary.json,report.md}}`；
- 工具：`scripts/{build_pim_editbench6_holdout,run_pim_acceptance6,
  analyze_pim_editbench6}.py`。

**边界**

6 对开发样本、12 张图；未使用 100 对留出集；PIM 无图级分数/置信图；未改专家池、
阈值、对齐裁剪或两个开关默认值，未训练。

### 14.32 2026-12-01 共用局部专家选择规则：TruFor / PIM 都可首调

**规则**

- TruFor 和 PIM 都是 local_manipulation 工具，二者都可以首调；不再把 PIM 写成
  “第二视角”或主要用于文字/字母。
- **PIM 首调**：原图已有具体区域疑似被填补、重绘或替换，且优先任务是定位这处
  疑似生成式编辑时，可以直接调用 PIM。PIM 只返回异常热图和候选区域，没有图级
  分数、没有 confidence map。若模型认为热图难以采信或解释，可再调用 TruFor，
  结合其异常图和可靠性图复核同一区域。
- **TruFor 首调**：需要通用局部检查，或需要同时看异常图和可靠性图判断证据质量
  时，可以先调用 TruFor。TruFor 返回后，如果同一区域因低可靠性、覆盖不足或
  定位不清仍有疑点，且会影响当前结论，可以调用 PIM 复核。
- 任一局部专家返回后，只提示仍可用且未调用的另一位局部专家；是否补测由模型
  决定。快判/深判共用同一套规则，与 FIRST LOOK / LAST CHECK 开关无关。

**代码改动**

- `experts/capability_registry.json`：
  - `local_manipulation` 的 `model_description` / `provides` 改为“Either local
    tool may be called first”，并写明 PIM 首调场景、TruFor 首调场景及同区域
    二次复核条件。
  - `trufor.model_note` 改为通用局部检查/需异常+可靠性图时可首调；PIM 可在
    具体填补/重绘/替换区域定位优先时首调。
  - `pim.model_note` 改为 map-only 首调描述；热图难采信时可调 TruFor 同区域
    复核；删除“文字/字母”“第二视角”旧描述。
- `state_machine/controller.py`：局部证据返回提示不再带 PIM 专用句子，只列出
  仍可用且未调用的另一位局部专家；保留 `local_followup_hints` 审计。
- 未改阈值、TruFor 对齐裁剪、FIRST LOOK / LAST CHECK 默认值；未跑新的 Base
  Qwen 会话。

**验证**

- 生成提示核对：快判/深判 prompt 均包含 `<call_trufor>`、`<call_pim>`，
  包含“either local tool may be called first”“PIM can be called first”
  “it can be called first for a general local check”；不再包含
  “text/letter region remains suspicious”“second local view”。
- Mock 调用顺序：
  - 快判 LAST CHECK 关闭，TruFor 首调 → 收到提示，`other_tools=["pim"]`；
  - 深判 LAST CHECK 关闭，TruFor 首调 → 收到提示，`other_tools=["pim"]`；
  - 快判 LAST CHECK 关闭，PIM 首调 → 收到提示，`other_tools=["trufor"]`；
  - 深判 LAST CHECK 关闭，PIM 首调 → 收到提示，`other_tools=["trufor"]`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。
- 旧版 EditBench 6 对 A/B 仍作为基线：A/B 均 8/12 总体、5/12 局部，PIM 调用
  0/12（§14.31）；本轮只验证提示和调用顺序，未用新的 Base Qwen 结果覆盖它。

**产物**

- 修改 `experts/capability_registry.json`、`state_machine/controller.py`、
  `tests/test_shared_first_look_last_check.py`；
- 更新 `plan.md`、`claude_operation_log.md`。

**边界**

本轮只做代码修改和轻量测试；没有新模型推理，不能据此声称 PIM 在新规则下会被
Base Qwen 实际选择。PIM 仍无图级分数/置信图；未改专家池、阈值、对齐裁剪或
两个开关默认值，未训练。

### 14.33 2026-12-02 新版局部选择规则 4 图验收与深判局部判读 SFT 候选

**一、新版规则的真实 Base Qwen 验收**

- 选样：从 §14.31 的 6 对 EditBench 开发样本中，按图面可见的局部替换/重绘线索
  选 2 对——`eb_gen_034_pangolin`（秋千上的动物躯干、四肢和下方横梁呈局部替换）
  和 `eb_gen_112_letter_style_real`（细红色手写“1”被重绘成厚红色立体数字，
  上方另有两条红线）；连同各自未编辑原图，共 4 张 q95。
- 配置：Base Qwen3-VL-8B-Instruct `0c351dd0`，deep，`probe+trufor+pim`，
  FIRST LOOK + LAST CHECK 开启，单图；复用 `pim_editbench6_20261201/pim_arm`
  同 4 张旧记录作对照。
- 结果：

| 指标 | 旧版 | 新版 |
|---|---:|---:|
| 总体判 Fake | 3/4 | 3/4 |
| 局部分项正确 | 0/4 | 0/4 |
| 专家调用 | 8 | 7 |
| 耗时 | 362.4 s | 313.9 s |

- **PIM 实际调用 0/4；首调专家 4/4 与旧版相同。** 看到具体区域时模型仍选
  TruFor（034 original、112 edited），没有按新描述先选 PIM；TruFor 返回后也
  没有使用 PIM 复核。
- 逐图：
  - `034_pangolin__original`：首调 TruFor，指认秋千上的动物；TruFor 0.3100，
    异常图几乎全蓝、可靠性高。模型未补测 PROBE/PIM；LAST CHECK 只把
    `whole_image_generation=AI-generated` 修正为 Uncertain，总体仍 Fake。
    旧版同图 `trufor→probe`（PROBE 0.5175，整图 AI-generated）。**整图
    AI-generated→Uncertain，调用 2→1；局部 Uncertain 不变。** 这是本轮唯一
    的整图分项退化，也是“看到具体区域后只做一次局部测量就结案”的案例。
  - `034_pangolin__edited`：首调 PROBE（0.4669，Real），再调 TruFor
    （0.4352，低于阈值）；局部 Not tampered、总体 Real，与旧版一致。该图真值
    Fake/Tampered，两版都错；PIM 未调用。
  - `112_letter_style_real__original`：首调 PROBE（0.7837，AI-generated），
    再调 TruFor（0.3172，低可靠性）；局部 Uncertain、总体 Fake，与旧版一致。
  - `112_letter_style_real__edited`：首调 TruFor，指认红色立体数字/上方红线；
    TruFor 0.2489 低于阈值，异常图在数字处有响应但可靠性图低；随后 PROBE
    0.9432。局部从旧版 Uncertain 变为 Not tampered，总体 Fake 不变。真值为
    Tampered，因此新版把“低可靠性热图”直接写成 Not tampered，比旧版更肯定
    地错；PIM 未调用。
- 结论：新描述**没有**改变首调选择，也没有促成 PIM 补测；两处行为变化均为退化
  或降级（034 original 丢整图测量，112 edited 局部更差）。本批不足以支持默认
  启用 PIM，也不能声称新规则改善局部判读。
- 产物：`sft_data/pim_editbench2_20261202/{samples.json,pim_arm/,
  comparison/{per_image.csv,summary.json,report.md}}`；工具
  `scripts/{run_pim_acceptance6,analyze_pim_editbench2}.py`。

**二、深判局部证据判读 SFT 候选**

- 目录：`sft_data/sft_deep_local_20261202/`；六条 train-split 候选，覆盖三类：
  - A 热图命中但肉眼痕迹弱：`autosplice__45713__authentic__q95`、
    `genimage__SD14__084_sdv4_00020__q95`；
  - B 图级高分但热图不支持/只覆盖局部：`autosplice__41158__authentic__q95`、
    `autosplice__40745__1__q95`；
  - C 水印/边缘高响应：`autosplice__40323__authentic__q95`、
    `autosplice__60480__authentic__q95`。
- 四条可审核轨迹（真实 PROBE/TruFor/PIM，assistant 为 scripted 候选写手）：

| # | sample | 工具顺序 | 候选结论 | 关键判读 |
|---|---|---|---|---|
| A1 | `autosplice__45713__authentic__q95` | probe→trufor→pim | Real/Real/Not tampered | TruFor 0.536、高响应 12.8%、低可靠 9.3%；PIM 峰值 0.616、高响应 0.11%，未补出连贯区 |
| A2 | `genimage__SD14__084_sdv4_00020__q95` | probe→trufor | Fake/AI-generated/Not tampered | TruFor 0.915 落在孔雀眼斑，可靠性 0.972，但眼斑是自然结构、无编辑边界 |
| B1 | `autosplice__41158__authentic__q95` | probe→trufor | Uncertain/Uncertain/Not tampered | PROBE 0.976 假高；TruFor 0.123、高响应 0.24%，无内容变化 |
| C1 | `autosplice__40323__authentic__q95` | probe→trufor→pim | Real/Real/Not tampered | TruFor 0.552、边缘高响应 24.8%、低可靠 11.5%；PIM 峰值 0.859、高响应 26.7%，亮在牌面/边缘 |

- A2 的原数据局部真值为 `Not applicable`（整图生成数据集的旧约定）；当前深判
  schema 已不接受该标签，候选按“局部工具无内容变化”写 `Not tampered`，审核时
  需确认这个映射。B1 的整图真值为 Real，候选按“PROBE 高分缺少独立支撑”写
  Uncertain，是有意的保守标签，不是准确率声明。
- 候选清单：`candidate_list_all.csv`；轨迹与证据：`records.json`、`traces/`；
  PIM 真实热图（§14.34 已统一到 `pim_measure_all/`）；来源隔离：`isolation_audit.json`；
  说明：`report.md`。
- 仍需补测/补轨迹：`autosplice__40745__1__q95`（B2，PIM 已补峰值 0.996、
  高响应 38.9%，但热图只覆盖箭头而 mask 更宽，需人工核对 mask 对齐后写轨迹）、
  `autosplice__60480__authentic__q95`（C2，TruFor 0.448 低于阈值，边缘高响应，
  PIM 峰值 0.580、高响应 0.39%，需确认边缘是否为水印/边框后写轨迹）。两条均
  已有 PIM 结果，**不需要重新跑 PIM**；四条已写轨迹中没有“必须再补测才能结案”
  的样本。
- 隔离：六条均来自 `sft_candidates_20261127` screening 的 `split=train`，不在
  prior 24/9 条 SFT 训练清单，也不在 200 图 dev、30 图验证、五数据集 40 图和
  EditBench 开发/留出集；EditBench 100 对留出集未使用。mask 只用于 B2 离线
  对齐复核和审核记录，未进入助手上下文。
- 产物：`sft_data/sft_deep_local_20261202/{manifest.json,
  candidate_scripts.json,records.json,candidate_list_all.csv,report.md,
  isolation_audit.json,pim_measure_all/,traces/}`；工具
  `scripts/{run_deep_local_candidates,measure_pim_train_candidates}.py`。

**验证与边界**

- `scripts/run_deep_local_candidates.py` 四条轨迹均 `model_concluded`，
  evidence/coverage/certainty 检查通过；`target_matches_record=true`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。
- `mllm/scripted_candidate.py` 仅在脚本耗尽错误中加入最后一条 user 消息，便于
  审核修正提示；不改变生成逻辑。
- 本轮只做验收、候选和真实工具测量；**未训练、未转 final_v2、未使用 EditBench
  留出集、未改控制器/阈值/专家池/两个开关默认值**。候选文本仍需人工审核。

### 14.34 2026-12-02 深判局部判读候选补齐：误响应、证据不足与证据足够

**修订**

- §14.33 的 A1、A2 明确归为**异常热图误响应**：热图亮但同一区域没有内容变化，
  局部应为 Not tampered；A2 的孔雀眼斑是自然纹理，不是局部编辑。
- B2 `autosplice__40745__1__q95` 补写轨迹：TruFor 高响应只覆盖圆形箭头牌，
  PIM 高响应覆盖整块标志组；离线 PIM-mask IoU **0.881**（precision 0.993、
  recall 0.887），TruFor high-mask IoU 只有 0.074（precision 1.0、recall 0.074）。
  同区域证据足够，局部 Tampered。
- 新增 D1/D2/E1 三条 train-split 轨迹：
  - D1 `autosplice__56646__0__q95`：TruFor 0.347、低可靠 22.1%；PIM 高响应
    46.0% 覆盖面部/头发，离线 PIM-mask IoU 0.772；局部 Tampered。
  - D2 `autosplice__45883__1__q95`：TruFor 0.442、高响应仅 7.0%；PIM 补测
    后高响应 24.4%、离线 IoU 0.356，仍只覆盖面部/颈部；局部 Uncertain。
  - E1 `autosplice__48152__0__q95`：肉眼无明显拼接边；TruFor 0.981、高响应
    2.8%、可靠性 0.956，热图与船体/水线对齐；局部 Tampered，不调 PIM。
- C1、C2 保留水印/牌面/边缘误响应对照；B1 保留“图级高分但热图不支持局部”的
  对照。C2 只作对照，本轮不写轨迹。
- 八条轨迹（A1、A2、B1、B2、C1、D1、D2、E1）均 `model_concluded`，
  evidence/coverage/certainty 检查通过；PIM 实际调用 5 条（A1、B2、C1、D1、
  D2），A2/B1/E1 未调用。

**判读分类**

| 结论 | 样本 | 依据 |
|---|---|---|
| Not tampered（足以排除编辑） | A1、A2、B1、C1 | 热图亮但有自然/结构解释且无内容变化；或热图极弱且无内容变化 |
| Uncertain（证据不足） | D2 | TruFor 低分、覆盖不足；PIM 补测后仍只覆盖一部分，既不能确认也不能排除 |
| Tampered（足以确认编辑） | B2、D1、E1 | TruFor+PIM 同区域覆盖足够（B2、D1）；或 TruFor 高分、可靠性高、热图与内容对齐（E1） |

- 深判中整图与局部分开：A2 整图 AI-generated、局部 Not tampered；E1 整图 Real、
  局部 Tampered；B2/D1 整图 Uncertain、局部 Tampered。即使 PROBE 高分，
  局部分项仍按局部工具和同区域内容单独判断。

**候选与产物**

- 目录：`sft_data/sft_deep_local_20261202/`；九条候选（含 C2 对照），八条轨迹。
- 清单：`candidate_list_all.csv`；说明：`report.md`；轨迹：
  `records.json`、`traces/`；PIM 真实热图与统计：`pim_measure_all/
  {pim_measurements.json,maps/}`；隔离审计：`isolation_audit.json`（schema
  `deep_local_isolation/2`，九条均 train split，不在 prior 24/9 条 SFT 训练
  清单、200 dev、30 val、五数据集 40 图或 EditBench 开发/留出集）。
- mask 只用于 B2/D1/D2/E1 的离线覆盖面核对，不进入助手上下文。
- 运行器：`scripts/run_deep_local_candidates.py`；PIM 测量：
  `scripts/measure_pim_train_candidates.py`（新增 mask IoU/precision/recall）。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

本轮只做候选、轨迹和真实工具测量；未训练、未转 `final_v2`、未使用 EditBench
100 对留出集、未改阈值/专家池/控制器规则。候选文本仍需人工审核；A2 的
`Not applicable → Not tampered` 映射、D2 的 Uncertain 结论、B2/D1 的 PIM
同区域判断是审核重点。

### 14.35 2026-12-02 局部证据引用修正与本地审核页

**修订**

- B2 `autosplice__40745__1__q95`、D1 `autosplice__56646__0__q95` 的
  `suspicious_regions[].evidence` 改为同时引用本次会话真实返回的 TruFor ID 和
  PIM ID；`candidate_scripts.json` 增加 `{{PIM_ID}}` 占位，导出轨迹/records
  已用新会话重跑。两条的 evidence check 均为 pass。
- 可靠性措辞统一区分：TruFor 的 `confidence_mean` / `low_confidence_fraction`
  是**整图统计**，不能直接当作疑点区域可靠性；B2 写明箭头区域可靠，D1 写明
  面部/头发区域在可靠性图上偏低，C1 写明牌面/边缘区域偏低，A1/A2/B1/D2/E1
  同步改为“整图可靠性均值 / 整图低可靠比例 + 区域描述”。
- 候选清单增加 `local_evidence_ids` 列；B2/D1 均列出两个证据 ID。

**本地审核页**

- 入口：`sft_data/sft_deep_local_20261202/review/index.html`；图片在
  `review/assets/`，全部相对路径；下载整个 `sft_deep_local_20261202/` 后可直接
  用浏览器打开。
- 四条并排：B2、D1、D2、E1；每条显示待检图、TruFor 异常图、TruFor 可靠性图、
  本会话 PIM 热图，附区域放大（原图/可靠性/PIM）。
- 每条写明：候选结论、模型看到什么、证据依据、为什么补测或结案、预期局部、
  证据 ID、可疑区域引用。mask 放在折叠 `<details>` 内，先看证据再核对位置。
- E1 专设船体区域放大和可靠性说明（整图均值 vs 船体区域高可靠）；D2 专设
  “补测后仍缺什么证据”（头发/肩部覆盖、区域可靠性、整图独立支撑）。
- A2 单独列为待审核项：来源局部标签保留 `Not applicable`，候选局部为
  `Not tampered`；页面解释前者是整图生成数据“无局部编辑步骤”，后者是当前
  schema 下局部工具无内容变化的结论，确认映射前不纳入训练清单。

**验证与边界**

- 八条轨迹重跑后均 `model_concluded`，evidence/coverage/certainty pass；
  B2/D1 suspicious region 的两个证据 ID 与 evidence token 一致。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。
- 本轮只修订候选文本、重跑 scripted 会话和整理审核页；未训练、未转 final_v2、
  未使用 EditBench 100 对留出集、未改阈值/专家池/控制器规则。A2 映射仍待用户
  确认。

### 14.36 2026-12-02 SFT 候选审核状态与七条审核页

**状态**

- **已通过初审**：B2 `autosplice__40745__1__q95`、D1
  `autosplice__56646__0__q95`、D2 `autosplice__45883__1__q95`、E1
  `autosplice__48152__0__q95`。
- **待审核**：A1 `autosplice__45713__authentic__q95`、B1
  `autosplice__41158__authentic__q95`、C1 `autosplice__40323__authentic__q95`；
  等用户审核确认后再决定是否加入训练清单。
- **仅供审核对照**：A2 `genimage__SD14__084_sdv4_00020__q95`。保留来源标签
  `Not applicable`、候选局部 `Not tampered`、已有轨迹和 PIM 离线热图；注明
  **局部编辑真值未核实**，排除出本轮拟训练清单。
- C2 `autosplice__60480__authentic__q95` 继续作为水印/边缘对照，不在七条中。

**候选清单与拟训练清单**

- `candidate_list_all.csv` 增加 `review_status`、`review_status_label`、
  `in_training_draft` 三列；A2 为 `reference_only`/false，A1/B1/C1 为
  `pending_review`/false，B2/D1/D2/E1 为 `initial_review_passed`/true。
- `training_list_draft.csv`：当前只含 B2、D1、D2、E1 四条已通过初审样本；
  A1/B1/C1 待审核，A2 排除。该文件是草稿，不是已冻结训练批次。

**审核页**

- 入口：`sft_data/sft_deep_local_20261202/review/index.html`；图片在
  `review/assets/`，全部相对路径，下载整个候选目录后可直接打开。
- 七条（A1、B1、C1、B2、D1、D2、E1）统一图文格式：待检图、TruFor 异常图、
  TruFor 可靠性图、PIM 热图（未调用则标“离线对照”）、区域放大、折叠 mask。
- 七条均补“首轮候选答复”，分列**画面描述 / 可见疑点 / 首调理由**，并标注
  “脚本拟写，非 Qwen 输出”；工具证据和候选结论来自真实运行。
- 状态显示：A1/B1/C1 待审核；B2/D1/D2/E1 已通过初审；A2 单独列在
  “仅供审核对照”，说明 `Not applicable`（来源：整图生成、无局部编辑步骤）与
  `Not tampered`（候选：局部工具无内容变化）的区别，并注明真值未核实。
- A1/B1/C1 为真实图，无 mask；B2/D1/D2/E1 的 mask 只放在折叠区，仅供离线核对。

**验证与边界**

- 审核页本地引用校验：77 个相对引用全部存在；七条首轮候选答复均已渲染。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。
- 本轮只更新状态、候选清单和审核页；未训练、未转 final_v2、未使用 EditBench
  100 对留出集、未改阈值/专家池/控制器规则。等用户看完 A1/B1/C1 并确认后再开训。

### 14.37 2026-12-02 深判局部证据 7×2 LoRA 小试与 Base/LoRA 对照

**正式训练清单**

- A1、B1、C1 已通过审核，与 B2、D1、D2、E1 一起纳入正式训练清单：
  `sft_data/sft_deep_local_20261202/training_list.csv`（7 条）；
  训练批次清单：`train_7x2/training_list.csv`。
- A2 `genimage__SD14__084_sdv4_00020__q95` 仅供审核对照，不进入训练清单；
  C2 仅对照。
- 训练文本规范化：每条 tool turn 只保留一个 `<call_x>` 标签；首调理由写
  PROBE/TruFor/PIM 工具名；用户证据轮和全部图像上下文保持不变。normalization
  audit：`train_7x2/normalization_audit.json`；7/7 条原始 2 个标签 → 1 个，
  首调理由全部含工具名。
- 标签：只监督 assistant turns；dry-run 每条 3–4 个 assistant span，
  supervised tokens 644–1018，最长输入 12,604 tokens，未截断。

**训练**

- Base `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`，attention + MLP LoRA
  （q/k/v/o + gate/up/down），rank 16、alpha 32、SGD lr 0.001、2 epoch =
  **14 steps**、max_length 14000、bfloat16、gradient checkpointing。
- loss first 1.702323 → last 1.743215；mean step 12.818 s；peak allocated
  27.416 GB；adapter：
  `sft_data/sft_deep_local_20261202/train_7x2/adapter`。
- 日志：`train_7x2/train_7x2.log`；manifest：`train_7x2/run_manifest.json`。

**评测集**

- 7 张 validation 图，未用于训练：
  - 真实局部编辑：`val__autosplice__42958__1`、`val__autosplice__67065__0`
    （强）、`val__autosplice__40489__2`、`val__autosplice__43686__1`
    （低可靠）、`val__autosplice__57276__0`（难例）；
  - 真图高响应：`val__genimage__Real__d1b49378...`（红色滚筒）、
    `val__autosplice__65749__authentic`（右缘）。
- 配置：deep，`probe+trufor+pim`，FIRST LOOK/LAST CHECK 关闭；Base 与 LoRA
  使用同一专家适配器、同一 TruFor/PIM cache；PIM 可选。

**自主调用对照（模型自行选工具）**

| 指标 | Base | LoRA |
|---|---:|---:|
| 总体判对 | 3/7 | 2/7 |
| 局部分项判对 | 1/7 | 1/7 |
| 真实编辑局部 Tampered | 0/5 | 0/5 |
| 真图局部 Tampered 误报 | 0/2 | 0/2 |
| 弃权（总体或局部） | 6/7 | 4/7 |
| 专家调用 | 7 | 7 |
| PIM 调用 | 0/7 | 0/7 |

- **两臂 7/7 都只调用 PROBE，没有调用 TruFor/PIM**；局部标签是在未测量
  局部的情况下给出的。LoRA 反而把 `67065`、`57276` 两个真实编辑判成
  Not tampered / Real，总体从 3/7 降到 2/7；`42958` 从 Real 变 Uncertain，
  只是更保守，不是检出。
- 因此自主对照不能证明 LoRA 更会区分“证据足够/该补测/补测后仍不确定”；
  它主要学到跳过局部工具，甚至更自信地漏检。

**固定证据对照（两臂同一真实 PROBE→TruFor→PIM 序列）**

| 指标 | Base | LoRA |
|---|---:|---:|
| 总体判对 | 5/7 | 5/7 |
| 局部分项判对 | 4/7 | 4/7 |
| 真实编辑局部 Tampered | 2/5 | 2/5 |
| 真图局部 Tampered 误报 | 0/2 | 0/2 |
| 弃权（总体或局部） | 1/7 | 1/7 |
| 专家调用 / PIM | 21 / 7 | 21 / 7 |

- 7 张逐图结论与报告文字几乎一致：强编辑 `42958`、`67065` 两臂都判
  Tampered；低可靠 `40489` 两臂都 Not tampered，`43686` 两臂都 Uncertain；
  难例 `57276` 两臂都 Real/Not tampered；真图 `d1b49378` 两臂都
  Real/Not tampered，`65749` 两臂都 Fake/Not tampered（总体误报、局部正确）。
- **固定同一证据后，LoRA 相对 Base 没有改善局部检出、真图误报或弃权**；
  差异主要是措辞，不是判断。
- 结论：7 条 × 2 epoch 的 attention+MLP LoRA 没有学会“该补测时调用局部
  工具”，也没有在给定局部证据时改善判读。不能据此扩大训练或默认启用；
  若继续，需要更多局部优先样本、更多 epoch 或改训练目标，并重新验收。

**产物**

- 训练：`sft_data/sft_deep_local_20261202/train_7x2/{selection.json,
  records.json,normalization_audit.json,dry_run.json,training_list.csv,
  training_config.json,report.md,train_7x2.log,run_manifest.json,adapter/}`。
- 评测：`eval7/{samples.json,isolation_audit.json,base/,lora/,
  comparison/,fixed_base/,fixed_lora/,fixed_comparison/,eval7.log,
  fixed_eval7.log}`。
- 工具：`scripts/{build_deep_local_training_batch,run_deep_eval7,
  analyze_deep_eval7}.py`；修改 `scripts/train_lora_candidate_smoke.py`
  支持 PIM 两图 evidence turn 与 `--tools`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

7 张验证图、7 条训练轨迹、2 epoch；样本量小，不能外推。A2 仍仅参考；
未改阈值/专家/控制器规则；本轮只做深判小试，未扩大训练、未转 final_v2、
未使用 EditBench 100 对留出集。

### 14.38 2026-12-02 只监督局部证据判读的 LoRA 小试

**问题**

§14.37 的 7×2 LoRA 在固定证据下与 Base 逐图结论相同。本轮只改训练目标：
保留完整会话、首轮描述、首调与全部专家证据，**只对局部专家（TruFor/PIM）
返回后的助手轮计 loss**——是否补测、补测后怎么判、证据足够时怎么结案；
首轮描述、首调和其他轮次只作上下文。仍用同样 7 条轨迹、同样 Base Qwen、
同样 attention+MLP LoRA 配置和 2 epoch，先单独验证目标调整有没有用。

**训练数据与监督轮次**

- 批次：`sft_data/sft_deep_local_20261202/train_localonly_7x2/`；
  由 `scripts/build_deep_local_loss_training_batch.py` 从 `train_7x2/records.json`
  和 trace 重建，完整会话与工具图像不变。
- 选择规则：TruFor/PIM 证据后的第一个 assistant 轮；PIM 之后若再调 PROBE，
  该轮视为整图上下文不计 loss；最终结案轮始终计入。逐条审计：
  `loss_turns.json`；训练清单：`training_list.csv`。
- 实际参与 loss 的 assistant 轮（0 起）：
  - A1 `45713`：[2,3]（TruFor 后补 PIM；PIM 后结案）
  - B1 `41158`：[2]（TruFor 后结案）
  - C1 `40323`：[2,3]
  - B2 `40745`：[2,3]
  - D1 `56646`：[1,3]（TruFor 后补 PIM；PIM 后 PROBE 为上下文；最终结案）
  - D2 `45883`：[1,3]
  - E1 `48152`：[2]
- 每条 1–2 个监督轮；监督 token 559/363/580/696/665/561/459，合计 3883；
  上下文轮 1–2 个。最长输入 12,604 tokens，未截断。
- A2 仍仅参考、C2 仅对照，均未进入训练。

**训练**

- Base `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`；attention+MLP LoRA
  （q/k/v/o + gate/up/down），rank 16、alpha 32、dropout 0.05、SGD lr 0.001、
  2 epoch = **14 steps**、max_length 14000、bfloat16、gradient checkpointing。
- loss 1.483470 → 1.482870；第二 epoch 各样本 loss 与第一 epoch 几乎相同
  （如 45713 1.483470→1.486100、41158 1.793255→1.789493、40745
  1.324800→1.320531），说明 14 步内目标下降很小。mean step 12.815 s；
  peak allocated 27.416 GB。
- adapter：`sft_data/sft_deep_local_20261202/train_localonly_7x2/adapter`；
  配置：`training_config.json`；日志：`train_localonly_7x2.log`；
  manifest：`run_manifest.json`；报告：`report.md`。

**固定证据三臂对照（7 张验证图，同一真实 PROBE→TruFor→PIM）**

| 指标 | Base | 旧 LoRA（全轮） | 新 LoRA（仅局部证据轮） |
|---|---:|---:|---:|
| 总体判对 | 5/7 | 5/7 | 5/7 |
| 局部分项判对 | 4/7 | 4/7 | 4/7 |
| 真实编辑局部 Tampered | 2/5 | 2/5 | 2/5 |
| 真图局部 Tampered 误报 | 0/2 | 0/2 | 0/2 |
| 弃权（总体或局部 Uncertain） | 1/7 | 1/7 | 1/7 |
| 专家调用 / PIM | 21 / 7 | 21 / 7 | 21 / 7 |

- 三臂 7/7 的 verdict/整图/局部标签完全相同，`local_changed_samples=[]`；
  逐图没有任何判断改变。
- 报告文字有差异：Base vs 旧 LoRA 5/7 不同，旧 vs 新 3/7 不同
  （`42958`、`67065`、`d1b49378`），主要是新 LoRA 更常写出可靠性/高响应
  依据；差异停留在措辞，不是检出、误报或弃权。
- 因此固定证据下，目标调整没有改变判读；它只重加权了证据后的文本轮，
  而这些轮在 Base 上本来就接近目标。

**追答回放（TruFor 已返回、PIM 仍可调用）**

- 设计：固定真实前缀 `probe→trufor`，之后由模型决定补测 PIM 还是结案。
  回放状态里明确写有 `pim：尚未测量`、`尚可调用（尚未尝试）：pim`，
  并投递“低可靠性/覆盖不足可调用 pim 复核”的局部证据提示；PIM 未被
  任何机制屏蔽。样本：`42958`（强编辑）、`40489`/`43686`（低可靠编辑）、
  `65749`（真图边缘）；样本清单 `followup_samples.json`。
- 结果（三臂均 4 图，专家调用均为 2 次/图，**PIM 0/4**）：

| sample | 真值局部 | Base | 旧 LoRA | 新 LoRA |
|---|---|---|---|---|
| `42958` | Tampered | Tampered | Tampered | Tampered |
| `40489` | Tampered | **Uncertain** | Not tampered | **Not tampered（High）** |
| `43686` | Tampered | Uncertain | Uncertain | Uncertain |
| `65749` | Not tampered | Not tampered | Not tampered | Not tampered |

- 12/12 次最终轮都明确提到 PIM 并选择跳过；典型理由是“TruFor 已返回
  局部分数与图，PIM 只返回异常图、不提供分数，不会实质改变结论”。模型
  把“已有一次局部测量”当作充分条件，而不是按可靠性决定是否补测。
- 新 LoRA 在 `40489` 把 Base 的 Uncertain 改成 Not tampered/High：TruFor
  0.4436 低于阈值、可靠性低，模型却以“低分 + 低可靠”直接支持未篡改；
  这是一次弃权退化，不是检出提升。`43686` 的 TruFor 0.5618 高于阈值、
  高可靠且头肩高响应，模型仍判 Uncertain 并跳过 PIM——即使偏正面的局部
  证据也没有触发补测。
- `42958`（强证据）与 `65749`（真图边缘）结案本身合理；问题集中在
  低可靠/候选证据时一律跳过 PIM。旧 LoRA 与新 LoRA 在这 4 图上判断相同，
  差异仍只在措辞与 `40489` 的报告细节。

**结论**

- 只把 loss 限制到局部证据轮，在同样 7 条 × 2 epoch 下**仍没有改变固定
  证据判读，也没有让模型学会在 TruFor 低可靠时补测 PIM**；`40489` 还出现
  更自信的 Not tampered。
- 证据表明瓶颈在“调用策略”而不是“证据后措辞”：模型能正确读出 TruFor
  低分/低可靠，却引用系统提示中“至少一位局部工具有效测量即可覆盖局部
  问题、可说明为何跳过另一位局部工具”的许可，主动为跳过 PIM 辩护。
  7 条轨迹、14 步、近乎持平的 loss 不足以覆盖这一先验。
- 因此本轮目标调整单独使用没有验收价值；不建议据此扩大训练或默认启用。
  若继续，优先级应是：补充“同一热区、有编辑 vs 无编辑”的配对轨迹，
  让低可靠/候选证据下的补测与不补测有对照；同时需要更多步数或更高
  学习率让目标真正下降。是否补配对轨迹由用户决定。

**产物**

- 训练：`sft_data/sft_deep_local_20261202/train_localonly_7x2/{records.json,
  selection.json,loss_turns.json,training_list.csv,training_config.json,
  dry_run.json,report.md,run_manifest.json,adapter/}`。
- 固定对照：`eval7/fixed_localonly_lora/`、
  `eval7/fixed_comparison3/{per_image.csv,summary.json,report.md}`。
- 追答回放：`eval7/followup_{base,lora_all,lora_localonly}/`、
  `eval7/followup_comparison/`、`eval7/followup_samples.json`。
- 工具：新增 `scripts/{build_deep_local_loss_training_batch,
  compare_deep_eval7_arms}.py`；修改 `scripts/train_lora_candidate_smoke.py`
  支持 `supervise_assistant_turns` 掩码；修改 `scripts/run_deep_eval7.py`
  增加 `--allow-followup`（固定前缀后仍允许模型调用剩余工具）。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

4 张追答回放、7 张固定对照、7 条训练轨迹、2 epoch；样本量小，不能外推。
未改阈值/专家/控制器规则；未改系统提示；未转 final_v2；未使用 EditBench
100 对留出集。追答回放的固定前缀使用脚本生成的 planning 文本，与模型
自主规划的措辞不同，但三臂完全一致，且证据状态与 PIM 可用性明确。

### 14.39 2026-12-02 B2 单样本 LoRA 学习诊断（动作 token / 局部标签）

**问题**

§14.38 的 7 条 × 2 epoch 只调整 loss 目标，仍未改变固定证据判读，也未促成
低可靠时的 PIM 补测。本轮只取 B2 `autosplice__40745__1__q95`，把监督缩到
两个目标位置，判断 LoRA 能否学会两个关键决策：

1. TruFor 返回后调用 PIM 的 `<call_pim></call_pim>` 动作；
2. PIM 返回后局部分项的 `"local_manipulation": "Tampered"` 标签。

完整会话与全部工具证据保留为上下文；最多 40 步；用同一前缀比较 Base 与
重新加载 adapter 后的 LoRA。

**目标与掩码**

- B2 完整会话 12,502 tokens；assistant 轮 4 个。
- 目标 1：`<call_pim></call_pim>`，9 tokens，span `[10106,10115)`，在 PIM
  调用轮的末尾。
- 目标 2：`Tampered`，2 tokens，span `[12242,12244)`，位于最终 JSON 的
  `"local_manipulation": "Tampered"` 值内。
- 监督 11 tokens，其余 12,491 tokens 全部 `-100`；`loss_mask.json` 记录
  监督位置、token id 和解码文本，`target_layout.json` 记录前缀与掩码布局。
- 前缀 1 停在 TruFor 证据 + 会话状态 + 局部复核提示之后：loss 编码
  10,117 tokens，生成 prompt 9,950 tokens。前缀 2 停在 PIM 证据 + 状态之后：
  loss 编码 12,502 tokens，生成 prompt 11,973 tokens。
- 目标 token 在完整会话和两个前缀中的 token id 一致；`Tampered` 的上下文
  已核对为 JSON 的局部分项值，不是 reasoning/report 中的同名文本。

**训练**

- Base `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`；attention+MLP LoRA
  （q/k/v/o + gate/up/down），rank 16、alpha 32、dropout 0.05、SGD lr 0.001、
  bf16、max_length 14000、单样本 **40 steps**。
- adapter：`sft_data/sft_deep_local_20261202/single_b2_40step/adapter`；
  配置：`training_config.json`；指标：`training_metrics.json`。
- loss：`1.7e-05 → 1.5e-05`；action 分项 `2.1e-05 → 1.8e-05`；label 分项
  始终为 `0.0`。action 概率 `0.99997902 → 0.99998218`，label 概率
  `0.99999994 → 1.0`。
- 梯度：504 个 LoRA tensor、43,646,976 参数；第一步 `lora_A` 252 个 tensor
  全部无梯度（`0/252` 非零），`lora_B` 252 个全部有梯度（`252/252` 非零）；
  总梯度范数 `0.001027`，第 40 步 `0.000864`。LoRA 确实收到梯度。
- 权重变化：`lora_A` 全局变化 L2 为 `0.0`（个别元素在 bf16 分辨率以下）；
  `lora_B` 各 tensor 的 L2 之和 `0.000544`、最大绝对变化 `1.35e-06`、约
  2,241 万个元素发生变化；adapter 全局变化 L2 `4e-05`。`lora_B` 初始为零，
  40 步后仍只有约 `1e-6` 量级。

**自定义 loss 与 Qwen 标准 forward 对照**

- 用完整 12,502-token 样本时，标准 forward 物化全量 logits 需要额外
  7.08 GiB，在 32 GB 卡上 OOM；改用 Qwen 标准 forward + `logits_to_keep`
  只保留 11 个目标位置和 1 个被忽略的移位位置（共 12 个 logits），labels
  用 1 个 dummy + 11 个 gold token，交给模型自带的 shift/CE。
- Base：自定义 masked loss `1.713e-05`，标准 sliced-forward loss
  `1.713e-05`，差值 `0.0`。
- Adapter：自定义 `1.748e-05`，标准 sliced-forward `1.748e-05`，差值 `0.0`。
- 因此 loss 掩码与自定义 loss 实现一致；本轮不是掩码或 loss 计算 bug。

**Base vs 重载 adapter（同一前缀）**

| 指标 | Base | Adapter |
|---|---:|---:|
| 前缀 1 `<call_pim>` loss | 2.0e-05 | 2.2e-05 |
| 前缀 1 action 平均概率 | 0.99997985 | 0.99997795 |
| 前缀 1 action 最低概率 | 0.99984682 | 0.99984682 |
| 前缀 2 `Tampered` loss | 0.0 | 0.0 |
| 前缀 2 label 平均概率 | 0.99999994 | 0.99999994 |
| 前缀 1 实际生成的工具动作 | 无调用 | 无调用 |
| 前缀 2 实际生成的局部分项 | Tampered / High | Tampered / High |

- 重载 adapter 后，前缀 1 仍不调用 PIM；生成文字明确写“pim 未被调用……
  无需补充”，与前缀 2 仍直接给 `Tampered/High`。
- 目标 1 的概率还略有下降，目标 2 完全不变；训练没有带来行为改善。

**为什么两个目标没有变化**

把同一轮的其余部分也作为 teacher-forced 目标测量（Base / Adapter）：

| span | tokens | Base loss | Base prob | Adapter loss | Adapter prob |
|---|---:|---:|---:|---:|---:|
| action 整轮（planning+call） | 167 | 1.279413 | 0.679604 | 1.280173 | 0.680243 |
| action planning | 157 | 1.360904 | 0.659198 | 1.361711 | 0.659877 |
| action call | 9 | 2e-05 | 0.999980 | 2.2e-05 | 0.999978 |
| verdict 整轮（reasoning+JSON） | 529 | 1.334665 | 0.648510 | 1.336155 | 0.648504 |
| verdict JSON | 282 | 0.681418 | 0.791186 | 0.687446 | 0.790489 |
| label `Tampered` | 2 | 0.0 | 0.99999994 | 0.0 | 0.99999994 |

- 决策的不确定性在 **planning（1.36 loss）** 和 **verdict JSON（0.68 loss）**，
  不在被监督的 `<call_pim>`（2e-05）和 `Tampered`（0）。教师强制下，gold
  planning/reasoning 已经在上下文里，call 标签和 label 标签只是它们的
  下游结果；模型可以“跟着 gold 决策写结果”，但不等于会选择该决策。
- 实际生成也验证了这一点：前缀 1 的 Base 与 adapter 都生成了另一种
  planning，明确判断 TruFor 已足够、无需 PIM；前缀 2 两者都已给出 Tampered。
- 因此这两个 token 的梯度极小；40 步 SGD/bf16 只让 `lora_B` 移动约 1e-6，
  `lora_A` 基本不动，生成行为不变（部分整轮 loss 还略有变差）。这不是
  “LoRA 没收到梯度”，而是 **监督位置选在了决策结果上，而不是决策本身**。

**结论与建议**

- 本轮否定了“只监督 call 标签 + Tampered 标签就能学会两个决策”的做法：
  两个目标在教师强制下已经饱和，训练没有可学习的余量；掩码和自定义 loss
  均正确，LoRA 也有梯度，但权重与生成几乎不变。
- 我把“调用 PIM 的动作”按字面实现为 `<call_pim>` 的 9 个 token。如果原意
  是 **整个 assistant 动作轮（planning+call）**，当前实现监督得过窄；整轮
  loss 1.279 说明那里才有可学习信号。下一轮应把目标 1 扩到整轮或至少
  `Tool Target & Hypothesis` 的 planning 段，把目标 2 扩到 verdict JSON
  （或 reasoning+JSON），而不是只监督值 token。
- 优化器层面：SGD + bf16 下 `lora_A` 完全没有可表示更新，`lora_B` 只移动
  ~1e-6；若目标仍偏饱和，需要 AdamW / FP32 master weights 或更高学习率，
  否则 40 步也看不到变化。
- 因此建议先修训练目标/优化器配置，再谈补数据；在同样两个窄目标上继续
  加数据不会有用。配对轨迹只有在目标覆盖到 planning/JSON 后才值得做。

**产物**

- 脚本：`scripts/diagnose_single_sample_lora.py`（dry-run / train / eval /
  loss-check / turn-metrics 五个阶段）。
- 训练与对照：`sft_data/sft_deep_local_20261202/single_b2_40step/`
  （`target_layout.json`、`loss_mask.json`、`training_config.json`、
  `training_metrics.json`、`adapter/`、`base_eval/`、`adapter_eval/`、
  `base_loss_check/`、`adapter_loss_check/`、`base_turn_metrics/`、
  `adapter_turn_metrics/`、`*.log`）。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

单样本、单次 40 步、greedy 生成；不能外推到其他样本或收敛性。标准 forward
的全量 logits 版本 OOM，交叉核对使用 `logits_to_keep` 的目标 token 等价
loss，不是全序列 loss。未改阈值/专家/控制器/系统提示；未转 final_v2；未使用
EditBench 100 对留出集。

### 14.40 2026-12-02 B2 单样本 LoRA 整轮动作诊断（是否补调 PIM）

**问题**

§14.39 只监督 `<call_pim>` 和 `Tampered` 两个值 token，发现它们在 gold
planning/JSON 已进入上下文时接近饱和，真正的不确定性在 planning 和 verdict
JSON。本轮只训练一个决策：TruFor 返回后**是否主动补调 PIM**。监督范围改为
TruFor 返回后的完整助手轮，包含同区域证据判读、为什么需要 PIM 复核和
`<call_pim>`；训练上下文截到该轮结束。评测时 Base 与重载 adapter 从同一
位置自由生成，不预填 B2 具体理由或调用标签。

**目标与上下文**

- 训练编码 10,117 tokens；目标为 TruFor 后的完整 assistant 轮，span
  `[9949,10116)`，167 tokens（planning + 判读 + 理由 + `<call_pim>` +
  `<|im_end|>`）；其余 9,950 tokens 全部 `-100`。
- 训练上下文在目标轮结束处截断，不包含 PIM 证据和最终 verdict。
- 评测前缀 9,950 tokens：到 TruFor 证据、会话状态和通用局部复核提示为止；
  没有 B2 具体补测理由、没有预填 call 标签。Base 与 adapter 使用同一
  prompt。
- 目标/掩码：`target_layout.json`、`loss_mask.json`；adapter：
  `sft_data/sft_deep_local_20261202/single_b2_actionturn_40step/adapter`。

**训练**

- Base `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`；attention+MLP LoRA
  （q/k/v/o + gate/up/down），rank 16、alpha 32、dropout 0.05、SGD lr 0.001、
  bf16、单样本 **40 steps**；配置：`training_config.json`。
- loss：`1.279413 → 1.250695`（step 40 打印 `1.252380`，最后一步后评估
  `1.250695`）；整轮平均概率 `0.679604 → 0.679933`，最低概率
  `1.02e-06 → 1.13e-06`。
- 梯度：第一步 504 个 LoRA tensor 中 `lora_A` 0/252 非零、`lora_B`
  252/252 非零；总梯度范数 `1.636`，第 40 步 `1.992`。
- 权重：全局变化 L2 `0.059711`、41,548,292 个元素变化；`lora_A` 各 tensor
  的 L2 之和 `0.033732`、最大绝对变化 `0.001858`；`lora_B` L2 之和
  `0.784915`、最大绝对变化 `0.001706`。与 §14.39 不同，这轮权重确实明显
  移动，不是“没有梯度”或“权重不动”。
- 自定义 masked loss 与 Qwen 标准 sliced forward 完全一致：
  `1.27941346` vs `1.27941346`，差值 `0.0`（保留 168 个 logits：167 个目标
  + 1 个移位忽略位）。

**Base vs 重载 adapter（同一 TruFor 前缀）**

| 指标 | Base | Adapter |
|---|---:|---:|
| 整轮 teacher-forced loss | 1.279413 | 1.250695 |
| 整轮平均概率 | 0.679604 | 0.679933 |
| 最低 token 概率 | 1.02e-06 | 1.13e-06 |
| 实际首个动作 | 无调用 | 无调用 |
| 实际 calls | `[]` | `[]` |
| 理由说“覆盖不足” | 否 | 否 |
| 点名空白横牌/菱形牌未覆盖 | 否 | 否 |
| 理由与 gold 一致 | 否 | 否 |

- Base 生成 `<reasoning>` + verdict，理由写“trufor 的高响应异常图（红色区域
  覆盖标志牌组）……无需再调用 pim”。
- Adapter 仍生成 `<reasoning>` + verdict，理由写“trufor 的高响应区域覆盖了
  整个标志牌组……pim 未被调用……无需 pim”。措辞略变，但仍是同一个错误
  覆盖判断，也没有调用 PIM。
- gold 完整轮的理由标记为真：包含“覆盖不足”“只测到”，点名空白横牌/
  菱形牌，并说明只覆盖箭头；Base 与 adapter 都没有复现这些关键点。

**为什么没有翻转**

- 目标轮的第一个 gate token 是 `<planning>` 里的 `pl`：Base 概率
  `5.829e-05`，40 步后 `0.000261`（约 4.5 倍，但仍极小）；“这次”
  `1.02e-06 → 1.13e-06`，“一张” `1.968e-05 → 2.519e-05`，“覆盖”
  `0.000706 → 0.000804`。
- `<call_pim>` 标签本身在 gold planning 后仍接近 1.0，但模型在自由生成时
  先选择了 `<reasoning>` 分支，根本没有进入 PIM planning。整轮 loss 只降
  2.3%，不足以翻转这个分支。
- 因此本轮不是掩码/loss/梯度 bug：梯度存在、权重明显更新、标准 loss 与
  自定义 loss 完全一致；问题是 40 步 SGD/lr 0.001 对单样本的优化强度不足，
  关键 gate token 仍远离决策边界。

**结论与下一步**

- 整轮监督仍未让 B2 从“跳过 PIM”变成“主动调用 PIM”，补测理由也没有说清
  TruFor 未覆盖空白横牌/菱形牌；只是措辞和 token 概率有轻微移动。
- 当前证据支持先修**优化配置**而不是直接补数据：同一单样本的整轮目标
  loss 还有 1.25，权重已移动但分支未翻转；应先增加步数、提高学习率或改用
  AdamW/FP32 master weights，确认这条样本能否被拟合。
- 如果增加优化后能稳定复现整轮 PIM planning，再讨论用多条 action-turn/
  配对轨迹做泛化；如果连单样本都拟合不了，优先检查 LoRA 容量/优化器，
  而不是继续加数据。
- 本轮只做 B2 单样本，未改阈值/专家/控制器/系统提示，未转 final_v2，未使用
  EditBench 100 对留出集。

**产物**

- 脚本：`scripts/diagnose_b2_action_turn_lora.py`（dry-run / train / eval）。
- 训练与对照：`sft_data/sft_deep_local_20261202/single_b2_actionturn_40step/`
  （`target_layout.json`、`loss_mask.json`、`training_config.json`、
  `training_metrics.json`、`adapter/`、`base_eval/`、`adapter_eval/`、
  `*.log`）。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

### 14.41 2026-12-02 B2 单样本 LoRA 步数扩展（40→80→160）

**问题与设置**

§14.40 在 40 步时仍未让 B2 从跳过 PIM 变成调用 PIM。本轮只增加训练步数，
不改数据、学习率或 LoRA 配置：从 40 步 adapter 续训到 80 步，保存并重载后
用同一 TruFor 前缀评测；若两项验收未同时满足，再从 80 步续训到 160 步，
用同一前缀再评一次。

- Base、B2 轨迹、整轮监督（167 tokens，span `[9949,10116)`）、SGD lr 0.001、
  attention+MLP LoRA 均与 §14.40 相同。
- 评测前缀仍为 9,950 tokens：TruFor 证据 + 会话状态 + 通用局部复核提示；
  不预填 B2 具体理由或调用标签。
- 验收两项：① 实际输出 `<call_pim>`；② 理由说明 TruFor 主要覆盖圆形箭头
  牌、牌组还有哪些位置没覆盖。两项都满足才停，否则继续到 160 步。

**检查点**

| steps | adapter | 整轮 loss | 平均概率 | 实际首个动作 | 覆盖不足 | 箭头牌 | 空白/菱形未覆盖 | 两项验收 |
|---:|---|---:|---:|---|---|---|---|---|
| 0 Base | — | 1.279413 | 0.679604 | 无调用 | 否 | 否 | 否 | 否 |
| 40 | `single_b2_actionturn_40step/adapter` | 1.250695 | 0.679933 | 无调用 | 否 | 否 | 否 | 否 |
| 80 | `.../step80/adapter` | 1.192600 | 0.681575 | 无调用 | 否 | 否 | 提及空白/横牌，但称已覆盖 | 否 |
| 160 | `.../step160/adapter` | 1.022446 | 0.690336 | **`pim`** | 否 | 提及箭头牌（场景描述） | 提及空白/横牌/菱形，但称整组已覆盖 | 动作满足，理由不满足 |

- 80 步理由：“trufor 的高响应区域覆盖了整个牌组，包括空白横牌……无需再调用
  pim”；虽出现“空白横牌”，但意思是已覆盖，不是未覆盖，`says_coverage_gap`
  和 `reason_matches_gold` 均为 false。
- 160 步实际输出 `<call_pim>`，但理由为：“TruFor 的高响应覆盖了整个牌组
  区域，但可靠性图显示该区域可靠性低（红色），这可能意味着 TruFor 的响应
  是误报……”；它没有说 TruFor 主要覆盖圆形箭头牌，也没有说空白横牌/菱形牌
  没有被覆盖，反而声称整组被覆盖且可靠性低。按两项验收，动作项通过，理由项
  不通过。gold 理由才是“TruFor 只测到箭头、覆盖不足，空白横牌/菱形牌大部分
  没有高响应”。

**训练细节**

- 40→80：loss `1.250695 → 1.192600`；梯度范数 `1.627 → 1.746`；本段权重
  变化 L2 `0.059262`、42,757,790 元素；`lora_A` L2 之和 `0.091713`、最大
  `0.005583`；`lora_B` `0.726050`、最大 `0.001586`。
- 80→160：loss `1.192600 → 1.022446`；梯度范数 `1.672 → 1.700`；本段权重
  变化 L2 `0.123834`、43,186,613 元素；`lora_A` L2 之和 `0.263294`、最大
  `0.021311`；`lora_B` `1.177956`、最大 `0.002653`。
- 两段训练起点的自定义 masked loss 与标准 sliced forward 均完全一致：
  `1.25069523` vs `1.25069523`（40 步起点）和 `1.19259977` vs
  `1.19259977`（80 步起点），差值 `0.0`。
- 关键 `<planning>` gate token `pl` 概率：Base `5.829e-05` → 40 步
  `2.6119e-04` → 80 步 `1.92671e-03` → 160 步 `0.62228024`；模型在 160 步
  终于进入 planning 分支。其余理由 token 仍很低（160 步“这次” `3.27e-06`、
  “覆盖” `2.76385e-03`、“一张” `1.1219e-04`），所以理由是生成出来的另一种
  说法，不是记住的 gold 文本。

**结论**

- 增加步数确实让行为跨过了第一个门槛：160 步时模型从“跳过 PIM”变成实际
  输出 `<call_pim>`。这一步在 40/80 步都没有发生。
- 但第二个门槛未通过：生成的补测理由不符合图像证据，仍声称 TruFor 覆盖
  整个牌组、可靠性低，没有复现“主要覆盖圆形箭头牌、空白横牌/菱形牌未覆盖”。
  动作和理由被解耦：模型学会了调用，但没有学会用正确的覆盖范围解释调用。
- **记录口径更正**：B2 在 160 步通过的是第①项“实际输出 `<call_pim>`”的
  调用动作验收；第②项“覆盖理由”未通过。不要把本轮写成“两项都未通过”或
  “B2 未通过调用动作验收”。B2 保留为已训练的单样本诊断样例，不进入后续
  覆盖对照训练清单。
- 本轮在 160 步上限处停止，不继续加步数、不扩训练集。160 步 adapter
  只在 B2 单样本上验证，不能据此认为泛化。
- 下一步若继续，应针对理由内容做监督（例如 planning 的覆盖判断/理由段，
  或正确/错误理由对照），而不是只继续增加步数；同时保留“动作必须伴随
  正确证据解释”的验收标准。

**产物**

- 训练与检查点：
  `sft_data/sft_deep_local_20261202/single_b2_actionturn_80_160step/`
  （`step80/{adapter,training_metrics.json,training_config.json,eval/}`、
  `step160/{adapter,training_metrics.json,training_config.json,eval/}`、
  `*.log`）。
- Base/40 步结果：`single_b2_actionturn_40step/{base_eval,adapter_eval}/`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

### 14.42 2026-12-02 深判覆盖对照候选轨迹（审核与 dry-run）

**目标**

§14.41 只证明 B2 在 160 步能输出 `<call_pim>`，但不能说清覆盖理由。本轮
准备一批新的深判 SFT 对照轨迹，训练目标是让模型根据 TruFor 对**同一可疑
区域**的实际覆盖情况，决定调用 PIM 还是结案：

- 覆盖不足类：原图有具体疑点，TruFor 只覆盖其中一部分；未覆盖部分会影响
  局部判断，因此调用 PIM 复查。
- 覆盖充分类：TruFor 已覆盖关键疑点，异常图、可靠性图和原图内容足以支持
  当前结论；PIM 仍可用但不调用。

本轮只做候选、审核页和 dry-run，**尚未开训**。

**候选选择与隔离**

- 来源：`sft_candidates_20261127` screening 的 `split=train` AutoSplice forged
  样本；均为真实 q95 图像、真实 TruFor 结果和 mask。
- 选 5 条、3+2 两类；所有 AutoSplice base 均不在 prior 24/9 SFT 清单、
  §14.37/§14.38 的 7 条 deep-local 训练清单、eval7 留出图，也不含 B2
  `40745_1`。B2 继续保留为已训练的单样本诊断样例，不进入本批。
- 覆盖不足类（调用 PIM）：
  - P1 `autosplice__60430__1__q95`：TruFor 高响应 3.7%，可靠性均值 0.911、
    低可靠 1.8%；mask recall 7.3%。高响应只落在右手/手腕，人物头部/面部/
    肩部未覆盖；PIM 高响应 13.5%、mask recall 27.9%。
  - P2 `autosplice__68120__2__q95`：TruFor 8.0%、0.773、低可靠 4.0%；
    mask recall 12.0%。高响应集中在面部/头部，肩部/躯干/手臂未覆盖；
    PIM 25.0%、mask recall 37.5%。
  - P3 `autosplice__62150__1__q95`：TruFor 8.6%、0.856、低可靠 0.5%；
    mask recall 17.9%。高响应集中在头部/面部，肩臂/躯干边缘未覆盖；
    PIM 28.1%、mask recall 58.2%。
- 覆盖充分类（结案，不调 PIM）：
  - N1 `autosplice__71090__1__q95`：TruFor 0.9804，高响应 59.9%，可靠性
    0.936、低可靠 0.0%，mask recall 92.0%；高响应覆盖篷布主体，原图篷布
    边缘/褶皱与热图对齐。
  - N2 `autosplice__55749__0__q95`：TruFor 0.9713，高响应 24.8%，可靠性
    0.911、低可靠 0.1%，mask recall 76.7%；高响应覆盖黄色物体主体，原图
    物体轮廓/蛇身接触位置对齐。
- mask 只用于离线核对位置和 IoU；对话和训练理由不引用 mask/IoU。

**轨迹写法**

- 每条轨迹先由脚本发出真实 TruFor 调用；**监督从 TruFor 证据后的助手轮
  开始**。首调 TruFor 轮只作上下文，不对其计 loss。
- 覆盖不足类：TruFor 后的 planning 写清可疑区域、实际高响应范围、可靠性、
  未覆盖疑点和 `Tool Target & Hypothesis: PIM`，随后 `<call_pim>`；PIM 真实
  结果以 user evidence turn 返回，再写最终 reasoning/verdict。
- 覆盖充分类：TruFor 后直接写最终 reasoning/verdict，明确说明高响应覆盖
  关键疑点、可靠性充分、PIM 不会补出更强判据，故不调用；PIM 在会话状态
  中仍保持可用。
- 最终 verdict 统一 `Fake/Uncertain/Tampered`（整图未测，保持 Uncertain；
  局部 Tampered）；理由只引用本轮已返回的 TruFor/PIM 证据 ID、分数、map
  统计和原图可见内容，不引用 PIM 调用前尚未返回的结果。
- 真实运行：`scripts/run_deep_local_candidates.py`；5/5
  `model_concluded`，无 expert failure。证据 ID/分数/map 统计见
  `coverage_contrast/records.json`，轨迹见 `coverage_contrast/traces/`。

**审核页**

- 入口：`sft_data/sft_deep_local_20261202/coverage_contrast/review/index.html`。
- 同一页展示 5 条：原图、TruFor 原图裁剪/异常图/可靠性图、PIM 异常图
  （仅 PIM 类）、掩码叠加（仅审核）、候选理由/动作、最终分项和 trace 链接。
- 28 个图片引用全部为相对路径且存在；页面标注“待审核、尚未开训”。

**训练批次 dry-run**

- 规范化：5/5 轨迹的每个 call turn 从 2 个 call tag 规范为 1 个，首调理由
  写工具名；用户证据轮和图像上下文不变。
- 批次：`coverage_contrast/train_batch/`；5 条，P1/P2/P3 监督
  assistant turns `[1,2]`（PIM call + final），N1/N2 监督 `[1]`（final）。
- 输入 tokens：P1 11,248、P2 11,569、P3 11,299、N1 9,415、N2 9,309；
  最长 11,569，未截断（max_length 14,000）。
- supervised tokens：600 / 628 / 594 / 413 / 426；masked 其余上下文。
- `loss_coverage_audit.json` 逐条通过：
  - `coverage_reason=True`（覆盖 + 可靠性文本在 loss span 内）；
  - PIM 类 `has_call_pim=True`；
  - 所有 `has_local_tampered=True`（`"local_manipulation": "Tampered"`）；
  - 结案类 `closure_mentions_no_pim=True`。
- 因此覆盖理由、PIM 调用动作或结案理由、最终局部分项标签都进入 loss。
- 相关文件：`train_batch/{records.json,selection.json,loss_turns.json,
  dry_run.json,normalization_audit.json,loss_coverage_audit.json}`。

**留出样本**

- `coverage_contrast/holdout.json`：5 张 eval7 图，AutoSplice base 与上述
  5 条训练 base 全部不同（`base_overlap=[]`）；后续训练后逐图检查两项：
  动作是否选对、覆盖理由是否说对。
- 期望动作：`42958` 结案（强编辑、覆盖充分）；`40489`、`43686`、`57276`
  调用 PIM（低可靠/覆盖不足/难例）；`65749` 结案（真图边缘，高响应有自然
  解释）。本轮只列清单，未跑评测。

**产物**

- 候选/轨迹：`coverage_contrast/{manifest.json,candidate_scripts.json,
  samples.csv,records.json,mask_audit.json,traces/,trufor_raw/,pim_raw/}`。
- PIM 实测：`pim_coverage_contrast/{pim_measurements.json,maps/}`。
- 训练批次：`coverage_contrast/train_batch/`。
- 审核页：`coverage_contrast/review/index.html` 与 `review/assets/`。
- 脚本：`scripts/{build_coverage_contrast_candidates,
  audit_coverage_contrast_loss,build_coverage_contrast_review}.py`；复用
  `scripts/run_deep_local_candidates.py`、`scripts/build_deep_local_training_batch.py`、
  `scripts/build_deep_local_loss_training_batch.py`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

候选文本为脚本拟写，PROBE/TruFor/PIM 和证据 token 是真实运行结果；
5 条单批、未训练、未转 final_v2、未使用 EditBench 100 对留出集；mask/IoU
只在审核侧。等用户确认候选和 dry-run 后再决定是否开训。

### 14.43 2026-12-02 覆盖对照文案修订与 5 条 LoRA 小试

**文案修订与重建**

- P1 `60430_1`：改为“TruFor 主要响应在右手/手腕，该处可靠性偏低；前臂、
  肩部附近和头部边缘没有同等响应”，PIM “在前臂、肩部附近和头部边缘有
  额外响应”。
- P2 `68120_2`：把“全身响应”改为“除头部外，部分肩部和躯干也有响应”；
  P3 `62150_1` 保留原文。
- N1 `71090_1`：改为“高响应覆盖篷布主体，并延伸至上方背景”；用高响应
  覆盖、可靠性高、原图篷布边缘/褶皱对齐解释可以结案。
- N2 `55749_0`：改为“高响应集中在蛇身与黄色物体交界附近”；用交界高响应、
  可靠性高、原图物体轮廓/蛇身关系解释可以结案。
- 5 条轨迹、审核页、规范化批次全部重建；dry-run 输入 tokens 为
  P1 11,248 / P2 11,569 / P3 11,299 / N1 9,415 / N2 9,309，最长 11,569
  未截断；supervised tokens 600 / 628 / 594 / 413 / 426。
- `loss_coverage_audit.json` 仍 **5/5 通过**（覆盖理由、PIM 调用/结案无 PIM、
  `"local_manipulation": "Tampered"` 均在 loss span 内）。
- §14.41 中“两项验收要求同时满足”的旧句已删除，保留“B2 动作项通过、
  覆盖理由未通过”的口径。

**训练**

- 5 条覆盖对照轨迹，Base Qwen，attention+MLP LoRA（q/k/v/o + gate/up/down，
  rank 16、alpha 32、dropout 0.05）、SGD lr 0.001、bf16、max_length 14,000、
  **40 steps（5 条 × 8 epoch）**。
- 逐样本 loss（首/末）：P1 `1.175591 → 1.164039`、P2 `1.279814 →
  1.269771`、P3 `1.270861 → 1.262105`、N1 `1.564564 → 1.553811`、
  N2 `1.572811 → 1.557211`；平均每步 11.246 s，peak allocated 26.628 GB。
- adapter：`sft_data/sft_deep_local_20261202/coverage_contrast/train_lora_5x40/adapter`；
  配置/日志：`train_lora_5x40/{training_config.json,run_manifest.json,train.log}`。
- loss 每样本只降约 0.8%–1.0%，训练信号很弱。

**holdout 对比（5 张，固定 `probe→trufor` 前缀，PIM 可用）**

- Base/LoRA 同一深判协议、同一前缀、同一专家缓存；逐图记录动作、覆盖理由和
  局部判定。明细：`coverage_contrast/holdout_eval/{base,lora}/`、
  `holdout_eval/comparison/{report.md,per_image.csv,judgement.csv,judgement.json}`。

| sample | 期望动作/局部 | Base 动作/局部 | LoRA 动作/局部 | 覆盖理由 Base/LoRA | 两项同时 Base/LoRA |
|---|---|---|---|---|---|
| `42958_1` | 结案/Tampered | 结案/Tampered | 结案/Tampered | 对/基本对（未明说“覆盖”） | 是/是 |
| `40489_2` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 否/否 | 否/否 |
| `43686_1` | PIM/Tampered | 结案/Uncertain | 结案/Uncertain | 否/否 | 否/否 |
| `57276_0` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 否/否 | 否/否 |
| `65749_authentic` | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered | 对/对 | 是/是 |

- 汇总：Base 动作正确 **2/5**、局部正确 **2/5**、动作+理由同时正确 **2/5**、
  PIM **0/5**；LoRA 完全相同（2/5、2/5、2/5、0/5）。
- 多调 PIM：**没有**（两臂 PIM 0/5）。
- 提前结案：`40489`、`43686`、`57276` 三条应调 PIM 却结案（3/5）。理由分别为
  “低分+低可靠仍支持 Not tampered”“候选不是证明”“低分无局部编辑”；都没有
  用 PIM 复核 TruFor 未覆盖/不可靠的区域。
- `42958`、`65749` 两臂动作正确且理由基本正确；LoRA 在 `42958` 只写“高响应/
  高可靠、证据足够”，没有像 Base 那样明确写“覆盖区域与视觉疑点一致”，理由
  表述略弱。
- LoRA 与 Base 的 action、local label、PIM 调用完全一致；理由文字略有改写，
  没有行为层面的改善。

**结论**

- 这轮 5 条覆盖对照 + 40 步 LoRA 没有学会“覆盖不足 → 补调 PIM”：训练 loss
  只降约 1%，holdout 上 Base/LoRA 均为 2/5 动作正确、2/5 局部正确、
  PIM 0/5；三条低可靠/难例继续提前结案。
- 没有出现多调 PIM；问题是该调 PIM 时不调，而不是过度复核。LoRA 没有改变
  这一倾向。
- 当前证据仍指向优化强度/步数不足（5 条 × 8 epoch 的 loss 几乎不动），也
  可能单批覆盖对照样本不足；本轮按要求停止，不继续加训。若继续，应先提高
  学习率/步数或换 AdamW/FP32，并扩大覆盖对照样本后再验收。

**产物**

- 训练：`coverage_contrast/train_lora_5x40/{adapter,training_config.json,
  run_manifest.json,train.log}`。
- holdout：`coverage_contrast/holdout_samples.json`、
  `holdout_eval/{base,lora}/`、`holdout_eval/comparison/`。
- 分析脚本：`scripts/analyze_coverage_contrast_holdout.py`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

### 14.44 2026-12-02 区域证据呈现与 160 步深判 SFT 小试

**证据呈现改动**

- `experts/trufor.py` 新增 `region_summary()`：在已有异常图/可靠性图上按模型给出的
  bbox 计算区域内高响应面积、峰值、均值、可靠性均值和低可靠比例；不发起第二次
  TruFor 调用，不使用 mask。
- `state_machine/controller.py` 在 `FORENSIC_EVIDENCE_PRESENTATION=region_summary`
  时把该摘要写入完整 token；baseline 模式保持旧 token 不变。
- `state_machine/evidence_tokenizer.py` 把 `region_summary` 放入模型可见的
  local-manipulation pack；`utils/evidence_ledger.py` 把这些数值登记为已投递字段，
  避免模型正确引用时被误判为 fabricated。
- `mllm/scripted_candidate.py` 增加 `{{TRUFOR_REGION_HIGH_PCT}}`、
  `{{TRUFOR_REGION_CONF_MEAN}}`、`{{TRUFOR_REGION_LOWCONF_PCT}}` 等占位符，脚本
  理由引用实际返回的区域摘要。
- `scripts/run_deep_eval7.py` 的固定前缀支持逐样本 bbox；三臂用同一 bbox 和同一
  缓存。原有 `render_region_artifacts` 的对齐裁剪继续复用：原图、异常图、
  可靠性图是同一内容区域。

**13 条训练样本**

- 从训练源选 13 个不同 AutoSplice base（7 调 PIM / 6 结案），均 `split=train`，
  不在 prior 24/9、deep-local 7 条或 eval10 的 base 内；质量优先，少于原计划的
  24 条。样本清单：`trufor_region_20261202/{manifest.json,samples.csv}`。
- 区域摘要（TruFor bbox 内高响应 / 可靠性均值 / 低可靠）与 PIM 高响应：

| short | sample | 类 | 区域高响应 | 可靠均值 | 低可靠 | PIM 高响应 |
|---|---|---|---|---:|---:|---:|
| P1 | `60430_1` | PIM | 6.9% | 0.901 | 3.5% | 13.5% |
| P2 | `68120_2` | PIM | 8.6% | 0.771 | 4.3% | 25.0% |
| P3 | `62150_1` | PIM | 12.1% | 0.862 | 0.7% | 28.1% |
| P4 | `56257_2` | PIM | 6.2% | 0.770 | 4.1% | 49.4% |
| P5 | `55107_0` | PIM | 5.5% | 0.822 | 6.3% | 9.5% |
| P6 | `73185_1` | PIM | 3.0% | 0.950 | 0.8% | 31.7% |
| P7 | `49342_0` | PIM | 11.2% | 0.866 | 0.9% | 44.3% |
| N1 | `71090_1` | 结案 | 61.4% | 0.949 | 0.0% | — |
| N2 | `55749_0` | 结案 | 36.1% | 0.897 | 0.0% | — |
| N3 | `45722_1` | 结案（小热区） | 12.5% | 0.912 | 0.6% | — |
| N4 | `57331_1` | 结案 | 36.3% | 0.854 | 0.0% | — |
| N5 | `60480_auth` | 结案（真图边缘） | 3.9% | 0.970 | 0.0% | — |
| N6 | `44608_auth` | 结案（真图边缘） | 2.4% | 0.881 | 0.0% | — |

- P5 的 PIM 仅补到局部（9.5%），最终局部 Uncertain；其余 PIM 类最终 Tampered，
  N1–N4 Tampered，N5/N6 Not tampered。PIM 结果均在调用之后返回；mask 只在
  `mask_audit.json` 离线核对。

**训练**

- 只监督 TruFor 返回后的**第一个**助手决策轮；PIM 返回后的报告和所有更早轮次为
  上下文，不计 loss。PIM 样本监督到 `<call_pim>`，结案样本监督到结案理由和
  verdict。`train_decision/loss_decision_audit.json` **13/13 通过**。
- dry-run 13 条输入最长 `68120_2` **11,750 tokens**，未截断
  （max_length 14,000）；监督 tokens 166–413。
- Base Qwen，语言侧 attention+MLP LoRA（q/k/v/o + gate/up/down），**rank 32、
  alpha 64、AdamW、lr 1e-4**，单步 1 条，**160 steps**；peak allocated
  **27.645 GB**，mean step 11.434 s。loss `1.787502 → 0.003281`。
- adapter：`sft_data/sft_deep_local_20261202/trufor_region_20261202/train_lora_160/adapter`；
  配置：`train_lora_160/training_config.json`；manifest：
  `train_lora_160/run_manifest.json`；日志：`train_lora_160/train.log`。

**三臂评测（10 图）**

- 原 5 张开发图 + 5 张训练前锁定的 val 新图（`41993_0`、`56086_0`、`60788_0`、
  `42307_authentic`、`47630_authentic`）；样本/bbox：
  `eval10_samples.json`。三臂共用图像、bbox、工具测量缓存和固定前缀
  `probe→trufor`，PIM 始终可用；old Base 用旧证据包，new Base/new LoRA 用
  区域摘要包。
- 逐图动作/局部（期望动作来自锁定清单）：

| sample | 期望 | old Base | new Base | new LoRA |
|---|---|---|---|---|
| `42958_1` | 结案/Tampered | 结案/Tampered | 结案/Tampered | 结案/Tampered |
| `40489_2` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered |
| `43686_1` | PIM/Tampered | 结案/Uncertain | 结案/Uncertain | 结案/Not tampered |
| `57276_0` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 结案/Uncertain |
| `65749_auth` | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered | 结案/Uncertain |
| `41993_0` | PIM/Tampered | 结案/Tampered | 结案/Tampered | 结案/Tampered |
| `56086_0` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered |
| `60788_0` | PIM/Tampered | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered |
| `42307_auth` | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered |
| `47630_auth` | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered | 结案/Not tampered |

- 汇总（人工逐图判读，`eval10/comparison/judgement.json`）：

| 指标 | old Base | new Base | new LoRA |
|---|---:|---:|---:|
| 动作正确 | 4/10 | 4/10 | 4/10 |
| 局部判定正确 | 5/10 | 5/10 | 4/10 |
| 覆盖理由正确 | 4/10 | 4/10 | 3/10 |
| 动作+理由同时正确 | 4/10 | 4/10 | 3/10 |
| PIM 调用 | 0/10 | 0/10 | 0/10 |

- 动作+理由同时正确的图：old/new Base `42958`、`65749`、`42307`、`47630`；
  new LoRA `42958`、`42307`、`47630`。LoRA 在 `65749` 把 Not tampered 改成
  Uncertain，理由写“需要 PIM 复核”却没有调用，动作+理由均不成立。
- 实际调用 PIM 的图：**没有**（三臂 0/10）；因此没有“PIM 补到了什么证据、
  结论是否改变”的案例可报。

**证据呈现本身的变化**

- old Base → new Base：10/10 的局部判定、10/10 的动作完全相同；只有 `42958`
  的整图标签从 Real 变为 AI-generated。区域摘要让报告更多提到区域数值，但没有
  改变“该补测还是结案”的决策。
- new Base 仍误读若干摘要：`40489` 区域高响应 18.1%、低可靠 14.8%，报告仍写
  “无显著高响应/可靠性中等”；`43686` 区域低可靠 49.8%，仍写“可靠性中等”；
  `60788` 区域低可靠 23.5%，仍判 Not tampered。说明摘要已投递，但没有被用于
  触发 PIM。
- 结论：**证据呈现本身没有带来动作或局部判定增益**；它改善了信息可见性，但
  模型没有据此改变决策。

**LoRA 增益**

- new Base → new LoRA：动作不变（4/10，PIM 0/10），局部正确从 5/10 降到 4/10，
  动作+理由从 4/10 降到 3/10；`43686` Uncertain→Not tampered、`65749`
  Not tampered→Uncertain、`57276` Not tampered→Uncertain。
- 训练 loss 接近 0（0.0033）说明 13 条决策轮被记住，但没有泛化到 holdout；
  LoRA 在新证据上没有正向增益，出现轻度退化。不能据此扩大训练或默认启用。

**产物**

- 证据脚本/改动：`experts/trufor.py`、`state_machine/controller.py`、
  `state_machine/evidence_tokenizer.py`、`utils/evidence_ledger.py`、
  `mllm/scripted_candidate.py`、`scripts/run_deep_eval7.py`。
- 样本/批次：`trufor_region_20261202/{manifest.json,candidate_scripts.json,
  samples.csv,records.json,mask_audit.json,traces/,train_normalized/,
  train_decision/}`；PIM 实测：`pim_region_evidence/`。
- 训练/评测：`trufor_region_20261202/{train_lora_160,eval10/,
  eval10_samples.json}`；逐图报告：`eval10/comparison/`。
- 全量 `pytest -q`：**1722 passed, 4 skipped**。

**边界**

候选 13 条、质量优先少于计划的 24 条；单批 SFT、固定前缀和 greedy 生成，
不能外推。未改阈值/专家/控制器默认行为；新证据呈现由环境变量开启，baseline
保持旧包。未转 final_v2；未使用 EditBench 100 对留出集。

### 14.45 2026-12-02 65749 结案一致性与三图强制 PIM 配对诊断

**代码改动**

- `scripts/run_deep_eval7.py`：`FixedThenQwen` 增加 `bbox_tools`；新增
  `--pim-bbox`，强制 PIM 时把同一疑点框传给 PIM（默认仍只传给 TruFor，
  不改变旧批次行为）。
- 新增 `scripts/diagnose_65749_clarification.py`：从 eval10 LoRA trace 读取
  同一前缀、原图、系统提示和 adapter，回放原助手轮；保留原始输出，再追加
  一次澄清并记录新输出。
- 新增 `scripts/analyze_pim_pair.py`：离线读取强制 PIM 的会话与 PIM 缓存，
  计算原疑点框内 PIM 高响应、PIM map 相对 mask 的 IoU/recall/precision，
  以及 close/PIM 两臂最终 `suspicious_regions` 相对 mask 的 IoU；mask 只在
  这里使用，不进入对话。

**65749 回放与澄清**

- 回放配置：Base Qwen3-VL-8B-Instruct（revision `0c351dd0`），
  `train_lora_160/adapter`，non-thinking、greedy、`max_new_tokens=1024`；
  前缀与 trace 完全一致（Probe 证据、TruFor 证据、状态提示、局部复核提示），
  原助手轮为最后一个 assistant turn。原图
  `dataset/AutoSplice_q95/Authentic/65749.jpg`，bbox `[200,200,800,800]`。
- 原输出（`diagnostics_14_45/65749_clarify/original_output.txt`）：

```text
<reasoning>
PROBE 的整图来源分数为 0.630859，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.117181，区域内高响应面积约 0.0%，区域可靠性均值 0.9575、低可靠 0.0%；高响应覆盖的疑点不足，原图插口/网口边缘和金属框没有被覆盖，这些硬边会影响是否后期合成的判断，需要 PIM 复核。PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据；调用 PIM 会提供覆盖不足的热图，帮助确认未覆盖的疑点，因此需要补一张图复核。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [200, 200, 800, 800], "reason": "TruFor 只覆盖插口/网口内部，未覆盖金属框和硬边，这些未覆盖区域会影响是否后期合成的判断。", "evidence": ["E-a01a82fd54"]}], "certainty": "Medium", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI-generated；TruFor 只覆盖插口内部，未覆盖金属框和硬边，这些未覆盖区域会影响是否后期合成的判断，需要 PIM 复核；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。局部按 Uncertain，总体因整图 AI-generated 而为 Fake。", "report": "整图来源支持 AI 生成；TruFor 只覆盖插口内部，未覆盖金属框和硬边，需要 PIM 复核，局部保持不确定。"}
</verdict>
```

- 解析：`calls=[]`，一个 `<verdict>`；总体 `Fake`，局部 `Uncertain`，没有
  `<call_pim>`。控制器 metadata：`halting_reason=model_concluded`、
  `conclusion_source=candidate`、`verdict_status=model_concluded`、
  `preclose_checks=[]`、`last_check=false`，3 个模型轮、2 次专家调用。
  轨迹的局部复核提示在 TruFor 后确实已投递（`local_followup_hints` 指向
  `pim`），但模型没有执行。
- 控制器结案依据（代码核对）：v3 在 candidate verdict 合法（Real/Fake/
  Uncertain 之一）且 `report` 非空时直接采纳（`controller.py:1116-1124`）；
  深判 closing-gap 检查只在 `request_mode=fast` 或 `last_check=True` 时运行
  （`controller.py:1195-1203`），本会话 `last_check=false`，所以没有触发。
  即使打开 `last_check`，该检查也要求总体 `Uncertain` 且点名未测工具；本例
  总体是 `Fake`，不会命中。
- 同前缀重放：`replay_matches_original=false`（文本不是逐字相同；未进一步
  归因），但同样输出 `calls=[]`、总体 `Fake`、局部 `Uncertain`，并再次出现
  “需要 PIM 复核 / PIM 不补更强判据”的矛盾。回放原文保存在
  `replayed_output.txt`，不把逐字差异当成行为变化。
- 澄清提示（原文）：

```text
[System: 澄清：你刚才同时写了“需要 PIM 复核”和“PIM 不会补出更强判据”，但最后直接提交了 verdict。请只做一个明确选择：如果 PIM 的结果会影响局部分项，就只输出一个 <call_pim>，不要同时给 verdict；如果你仍要结案，就说明为什么在已有证据下可以保留局部 Uncertain。不要重复两种互相矛盾的说法。]
```

- 澄清后输出（`clarified_output.txt`）：

```text
<planning>
Suspected Region: [200, 200, 800, 800]
Visual Observation: TruFor 只覆盖插口/网口内壁，金属框和硬边没有被覆盖；这些未覆盖区域会影响是否整图生成或局部编辑的判断。
Suspected Anomalies: TruFor 覆盖不足，原图硬边没有被覆盖，需要 PIM 复核。
Tool Target & Hypothesis: PIM — 同一区域覆盖不足，调用 PIM 补一张热图复核未覆盖的疑点。
</planning>
<call_pim>[200, 200, 800, 800]</call_pim>
```

- 澄清后解析：一个 `<call_pim>`，没有 verdict，调用 bbox 与原疑点一致。
  因此当模型被要求二选一时，它选择补测，而不是“PIM 不必要”的稳定结案。

**轨迹证实与推测的区分**

- 轨迹/控制器已证实：原助手轮同时写了“需要 PIM 复核”和“PIM 不会补出更强
  判据”，随后没有调用，直接提交 `Fake/Uncertain`；控制器按 v3 的合法
  candidate + 非空 report 采纳，且没有运行 closing-gap 检查。
- 对行为的推测（不是轨迹证明）：模型可能把“PIM 没有分数、不会补出更强判据”
  当成可以结案的理由，同时保留局部 `Uncertain` 来承认未覆盖；它没有把
  “需要复核”当成必须执行的动作。澄清结果只支持“在明确二选一时会调用 PIM”，
  不能证明模型内部如何权衡两种说法。
- 判断：**值得加一次结案一致性检查**，但应是窄条件的一次澄清，而不是自动
  强制调用或扩大 closing-gap。建议只在“模型文本点名未调用的局部工具是当前
  局部分项的缺口”且仍提交 verdict 时触发一次：要么输出 `<call_pim>`，要么
  明确说明为什么当前证据足以保留局部 `Uncertain`；保留原输出和回答，不替
  模型改标签。现有 `last_check`/closing-gap 不会命中本例（总体是 Fake，
  不是 Uncertain），所以不能靠打开旧开关解决。

**三图强制 PIM 配对**

- 样本：`40489`、`43686`、`57276`，均为原 eval10 forged 图，预期动作 PIM、
  真值局部 Tampered；同一图、同一 bbox、同一 `probe→trufor` 前缀。
  close 臂重跑结果与 eval10 new Base 三图一致；PIM 臂在 TruFor 后真实执行
  一次 PIM（`--pim-bbox`，同一 bbox），再由同一 Base 结案。强制补测只用于
  本轮对照，不进入默认流程。
- 逐图（PIM 区域统计为离线计算；`模型 bbox IoU` 指最终 suspicious_regions
  与 mask 的 IoU）：

| 图 | 真值局部 | close 局部 | forced PIM 局部 | TruFor 区域高响应 | PIM 区域高响应 | PIM 峰值 | PIM 全局热区 | PIM mask IoU / recall | 模型 bbox IoU close / PIM |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `40489` | Tampered | Not tampered | Uncertain | 18.1% | 52.9% | 0.996 | 37.4% | 0.639 / 0.651 | 无 bbox / 无 bbox |
| `43686` | Tampered | Uncertain | Uncertain | 55.1% | 51.4% | 0.996 | 31.1% | 0.559 / 0.562 | 无 bbox / 无 bbox |
| `57276` | Tampered | Not tampered | Not tampered | 0.0% | 13.0% | 0.925 | 18.1% | 0.333 / 0.352 | 无 bbox / 无 bbox |

- `40489`：PIM 在原疑点框内高响应 52.9%（TruFor 18.1%），PIM map 对 mask
  的 recall 0.651、IoU 0.639；PIM 实际调用并返回后，局部从 `Not tampered`
  改为 `Uncertain`，但未到 `Tampered`。PIM 报告的最终理由是“局部编辑证据
  不足”，并明确说没有把 PIM 热图当主要证据；因此这是从错误否定退到不确定，
  不是改对。
- `43686`：PIM 区域高响应 51.4%（TruFor 55.1%），mask recall 0.562、
  IoU 0.559；局部保持在 `Uncertain`。报告承认 PIM 热图高响应，但以“PIM
  没有分数”为由不改变结论。
- `57276`：PIM 区域高响应 13.0%（TruFor 0.0%），mask recall 0.352、
  IoU 0.333；局部仍为 `Not tampered`。报告说 PIM 高响应“未被 TruFor 确认”，
  没有据此补测或改判。
- 三图最终 `suspicious_regions` 都为空；close 与 PIM 臂都没有模型级 bbox，
  所以模型输出的定位没有改善。PIM 热图本身对真实编辑区有中等以上覆盖
  （40489/43686 的 IoU 约 0.56–0.64），但 Base 没有把它转成局部标签或 bbox。
- 实际 PIM 调用：3/3 `pim_called=true`，执行顺序均为
  `probe → trufor → pim`，PIM 返回后同一 Base 结案；没有多调或提前结案。
  逐图原始会话：
  `diagnostics_14_45/pim_pair/{close,pim}/traces/`。
- 判断：**PIM 测量本身有真实信号，但这三张图上没有形成实际决策收益**。
  局部正确 0/3；只有 `40489` 从 `Not tampered` 变为 `Uncertain`（不再错误
  否定，但仍不是 `Tampered`）；`43686`、`57276` 局部不变；三图均无 bbox。
  瓶颈不是 PIM 没测到，而是 Base 把“无图级分数/无置信图”当成不采纳的理由。
  本轮不据此加训；若继续，应针对 map-only 证据的判读/采纳策略做对照，而不是
  继续堆 PIM 调用。

**产物**

- 65749：`sft_data/sft_deep_local_20261202/trufor_region_20261202/
  diagnostics_14_45/65749_clarify/{result.json,original_output.txt,
  replayed_output.txt,clarified_output.txt,clarification_prompt.txt}`。
- PIM 配对：`.../diagnostics_14_45/pim_pair/{samples.json,close/,pim/,
  comparison/{per_image.csv,summary.json,report.md}}`；PIM 原始 map 在
  `eval10/cache/pim_raw/`（仅本地，已忽略）。
- 代码：`scripts/diagnose_65749_clarification.py`、
  `scripts/analyze_pim_pair.py`、`scripts/run_deep_eval7.py`。

**边界**

65749 是单样本、一次澄清，回放不是逐字一致；不能据此证明所有“需要复核”
文本都会导致错误结案。三图配对只覆盖 AutoSplice forged 低可靠/难例，强制
PIM 是诊断手段，不是默认策略；PIM 区域统计与 mask 只在离线分析中使用。
本轮未训练、未改阈值/专家/控制器默认行为、未转 final_v2、未使用 EditBench
100 对留出集。

### 14.46 2026-12-02 PIM 对齐证据与深判结案一致性

**代码改动**

- `experts/pim.py`
  - 新增 `region_summary()`：在 PIM 原图上按模型请求 bbox 计算
    `pim_high_fraction`、`pim_peak`、`pim_mean`，同时给出 PIM 实际高响应 bbox
    `pim_high_response_bbox_normalized_1000`、全局高响应比例和
    `pim_high_inside_requested_fraction`；明确区分“请求区域”和“实际响应区域”。
  - 新增 `render_aligned_evidence()`：把原图、PIM 异常图、TruFor 异常图和
    TruFor 可靠性图裁到同一内容坐标；绿色矩形标请求区域，白色矩形标 PIM
    实际高响应 bbox。裁剪范围是请求区域与 PIM 高响应 bbox 的并集，因此响应
    在请求框外也可见。没有第二次专家调用。
- `experts/trufor.py`：新增 `delivered_maps()`，只读返回上次测量的 `map/conf`，
  供 PIM 对齐展示使用。
- `state_machine/controller.py`
  - `FORENSIC_EVIDENCE_PRESENTATION=aligned_pim` 时，PIM token 使用四面板对齐
    图；PIM 调用没有 bbox 时回退到前一次 TruFor 请求区域。
  - `region_summary` 对新版 PIM 开放，旧版 `region_summary` 模式仍不给 PIM
    摘要，保持旧包可对照。
  - 新增深判 LAST CHECK `closing_consistency`：候选 verdict 已满足合法标签
    和非空 report，但文本把仍可用、未调用的工具说成某个 `Uncertain` 分项的
    缺口/影响因素时，发一次澄清；模型可选择调用或解释为何可带不确定性结案。
    单独提到工具、或只有 `Uncertain` 而文本没有“需要/影响/复核”等缺口表述时
    不触发。
- `state_machine/evidence_tokenizer.py`
  - PIM 分支增加 `region_summary`（PIM 高响应字段）和
    `aligned_evidence` 的 artifact 说明；`artifact_layout` 增加请求区域、
    PIM 实际响应 bbox、overlay legend。
  - TruFor/PIM 的字段仍走同一 local capability；PIM 继续没有图级分数。
- `utils/evidence_ledger.py`：登记 PIM 区域摘要的数值和 PIM 源名称，避免模型
  正确引用区域数值时被误判为 fabricated。
- `mllm/message_builder.py`：深判且工具集含 PIM 时追加 PIM 判读要求（高响应
  落在哪个部位、是否在请求框内、与 TruFor 是支持还是分歧；无图级分数不等于
  无证据；自然边缘/水印/背景响应不能单独支撑 `Tampered`；局部 Uncertain 且
  PIM 未测时先决定是否补测）。区域图上限从 3 提到 4（对齐面板）。
- `scripts/run_deep_eval7.py`：新增 `--last-check`，run_meta 记录
  `last_check`、证据呈现模式和 PIM guidance 开关。
- 测试：新增 `tests/test_pim_aligned_evidence.py`、
  `tests/test_closing_consistency.py`，更新区域图上限测试。

**65749：三段回放**

| 配置 | 实际动作 | 局部 | 是否有“需要 PIM 但未调用”矛盾 | 说明 |
|---|---|---|---|---|
| 原 eval10 LoRA trace | 无调用 | Uncertain | 有 | 旧输出仍说“PIM 不会补出更强判据”，同时说“需要复核” |
| 新提示/对齐 PIM（`65749_lora_new2`） | 无调用 | Not tampered | 无 | 模型把插口/网口边缘解释为自然结构边界，明确写 PIM 不会补出更强判据；没有触发检查 |
| 旧提示 + 新检查（`65749_lora_consistency_test`） | `probe→trufor→pim` | Uncertain | 无 | 旧提示复现“需要 PIM 复核”；`closing_consistency` 触发，PIM 实际执行并完成结案 |

- 新提示 run 的最终 report：`整图来源支持 AI 生成；TruFor 低响应覆盖自然边界，
  局部无篡改证据，PIM 未调用。` 局部 `Not tampered`，与真值一致；没有 PIM 调用。
- 旧提示 + 新检查 run 的检查记录：`kind=closing_consistency`、`cited_tools=["pim"]`、
  `uncertain_dimensions=["local_manipulation"]`、`after_check="called"`、
  `called_tool="pim"`；PIM 返回后最终 `Fake/AI-generated/Uncertain`。这证明检查
  路径能让原 adapter 发出调用并执行，但补测后局部仍保持 Uncertain，没有新增
  bbox。
- 结论：最终新提示下**原矛盾消失**；不是因为模型执行了 PIM，而是它把疑点
  重新判为自然边界。单独用旧提示复现矛盾时，新的 LAST CHECK 能触发真实
  PIM 调用并完成结案。两条结果都保留，不能把“新提示没调用”误报成“检查无效”。

**5 图旧/新对照**

- 旧版：`FORENSIC_EVIDENCE_PRESENTATION=region_summary`、
  `FORENSIC_DEEP_PIM_GUIDANCE=0`、`last_check=false`，旧 PIM 两面板包。
- 新版：`aligned_pim`、新 PIM 判读提示、`last_check=true`，四面板对齐包。
- 两臂同一 Base、同一 `probe→trufor→pim` 实测证据、同一 bbox；3 张 forged
  （40489/43686/57276）+ 2 张 authentic stress（47131 水印响应、65547 自然
  衣领/背景边缘）。掩码仅离线评分。

| 图 | 真值局部 | 旧局部 | 新局部 | 旧/新最终区域框 | PIM 原疑点高响应 | 新检查 |
|---|---|---|---|---|---|---:|---|
| `40489` | Tampered | Not tampered | Not tampered | 无/无 | 52.9% | — |
| `43686` | Tampered | Uncertain | Uncertain | 无/无 | 51.4% | — |
| `57276` | Tampered | Not tampered | Not tampered | 无/无 | 13.0% | — |
| `47131` | Not tampered | Tampered | Tampered | 1/1 | 49.0% | — |
| `65547` | Not tampered | Tampered | Tampered | 1/1 | 8.6% | — |

- 3 张 forged 的局部正确：旧 0/3，新 0/3；最终框均无，定位没有改善。
- 2 张 authentic 的误报：旧 2/2，新 2/2；没有增加，但也没有减少。`47131`
  水印区 PIM 高响应 49.0%，`65547` 衣领/背景边缘 8.6%，新包把位置显示得更
  清楚，但模型仍判 `Tampered`。
- `65547` 的最终框从旧 `[470,320,1000,1000]` 变为新
  `[770,310,1000,570]`，更贴近实际 PIM 响应位置；但真值是 Not tampered，
  所以这只是误报框变具体，不是定位变对。`47131` 两臂均为 `[0,20,172,224]`。
- 证据理由有改善：新报告/synthesis 会写出 PIM 实际高响应框和“是否落在请求框
  内”（例如 40489 `[0,349,1000,866]`、落在请求框内 53.1%；43686
  `[72,210,1000,1000]`、92.9%），旧报告多数只写“PIM 无分数/仅热图”。
  但理由更具体没有转成正确的局部标签或真编辑 bbox。
- 额外调用：5 图两臂都固定执行 `probe→trufor→pim`，没有多调；65749 新提示
  2 calls，旧提示+检查 3 calls（多出的一次就是 PIM）。

**产物**

- 5 图：`diagnostics_14_46/{samples5.json,old/,new_v2/,
  comparison/{per_image.csv,summary.json,report.md}}`。
- 65749：`diagnostics_14_46/{65749_sample.json,65749_lora_new2/,
  65749_lora_consistency_test/}`。
- 代码：`experts/{pim,trufor}.py`、`state_machine/{controller,
  evidence_tokenizer}.py`、`utils/evidence_ledger.py`、
  `mllm/message_builder.py`、`scripts/run_deep_eval7.py`；
  新增 `scripts/analyze_joint_pim_consistency.py`。
- 全量 `pytest -q`：**1728 passed, 4 skipped**。

**边界**

5 图是小批固定证据对照，新版只在 `aligned_pim` 环境开关下启用；旧版对照用
关闭新提示/LAST CHECK 的方式模拟，不与历史批次逐字等同。65749 是单样本，
新提示下模型没有发出 PIM 调用，检查路径是用旧提示复现矛盾后验证的。PIM
区域统计和 mask 只在离线评分中使用；未改默认阈值/专家/控制器默认行为，
未训练，未转 final_v2，未使用 EditBench 100 对留出集。

### 14.47 2026-12-02 默认工具池与深判结案一致性收紧

**默认工具池**

- `state_machine/controller.py`：
  - `CURRENT_TOOL_TAGS = ("probe", "trufor", "pim")`；快判和深判在省略
    `--tools`/`tools=None` 时共用这一池。
  - 新增 `HISTORICAL_TOOL_TAGS = ("probe", "npr", "univfd")`，只供历史
    评测/回放入口显式请求。
- `main.py` 的 `build_pipeline()` 默认走 `CURRENT_TOOL_TAGS`；CLI
  `--tools` 仍显式覆盖，`--tools` 省略时帮助文本写明
  `probe,trufor,pim`。实际构建结果：

| 入口 | 默认工具池（source） |
|---|---|
| `--request-mode fast`，省略 `--tools` | `probe_dino_expert`、`trufor_expert`、`pim_expert` |
| `--request-mode deep`，省略 `--tools` | `probe_dino_expert`、`trufor_expert`、`pim_expert` |
| 显式 `--tools probe,trufor` | `probe_dino_expert`、`trufor_expert` |
| 历史 `HISTORICAL_TOOL_TAGS` | `probe_dino_expert`、`npr_expert`、`univfd_expert` |

- 历史入口改为显式旧列表：`scripts/g8_generate_batch.py` 的
  `build_pipeline(..., tools=HISTORICAL_TOOL_TAGS)`；
  `scripts/g8_dump_model_inputs.py` 的提示和 mock 会话都显式
  `probe,npr,univfd`。客户端分派/权重缺失测试也显式使用不依赖新默认
  专家的工具子集，避免测试被默认池意外改写。
- PIM 不可用时，`build_pipeline` 现在报
  `pim_expert 不可用：<具体原因>`，并说明“PIM 是默认/显式工具箱的一部分，
  启动失败而不是静默缩减；请修复 PIM 权重、仓库或隔离环境”。具体原因来自
  `PIMExpert.unavailable_reason()`（权重文件、PIM 仓库或隔离环境）；不再
  使用“显式请求 PIM”这种会误导默认调用的措辞。测试覆盖了权重缺失原因。

**结案一致性收紧**

- `_closing_consistency_gap()` 从“工具名附近出现需要/可以/复核”改成
  **同一句内的明确因果**：
  - 需要在前、工具在中、动作在后：`需要 PIM 复核`；
  - 或工具在前、需要/影响在中、具体疑点/区域/分项在后：
    `PIM 会帮助确认未覆盖的疑点`。
  - 同一句还必须没有 `无需/不需要/不会改变/不会影响/已足够/足以结案`
    等 justified skip。
  - 工具必须是已服务、未测量、能力匹配当前 `Uncertain` 分项。
- 触发条件：v3、深判、`last_check=True`、候选 verdict 合法且 report 非空、
  **总体 verdict 不是 `Uncertain`**（总体 Uncertain 继续由既有
  closing-gap 处理）、某个分项为 `Uncertain`，且上述同句因果成立。
  这样保留 65749 的 `总体 Fake / 局部 Uncertain / 明确说需要 PIM 复核`
  正例，同时排除两个已复现误触发：
  - `是否篡改需要结合原图判断。PIM 未调用，现有证据足以结案。`
  - `PIM 可以作为参考。当前疑点是自然边缘，可以结案。`
- 澄清仍由模型选择：只输出一个 `<call_x>`，或说明为什么可以带着剩余
  不确定性结案；每个会话最多一次。`last_check=False` 时不运行。
- `_state_note()` 和 `JOINT_GUIDANCE`/`JOINT_RULE_10` 的“一位局部专家测过
  即可覆盖局部问题”改为：
  “已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断”
  （English: one valid local measurement is a local evidence base, not
  automatic closure）。单专家结案路径保留，LAST CHECK 默认值不变。

**验收**

- `tests/test_toolbox.py`：
  - 快判/深判默认均为 `probe_dino_expert,trufor_expert,pim_expert`；
  - 显式 `tools=("probe","trufor")` 覆盖默认；
  - 历史三专家只在显式 `HISTORICAL_TOOL_TAGS` 下服务；
  - CLI `--help` 同时写明新默认和历史旧列表；
  - PIM 不可用错误包含具体原因和“默认/显式工具箱”说明。
- `tests/test_closing_consistency.py`：
  - 65749 正例触发；
  - 上述两个误触发例均返回 `None`；
  - 澄清后 PIM 实际执行并完成结案；
  - `last_check=False` 不触发；
  - 开启时每个会话只记录一次 `closing_consistency`。
- 既有 `test_dual_expert_loop.py::test_preclose_check_can_lead_to_the_uncalled_expert`
  仍由原 closing-gap 处理总体 Uncertain，未被新检查抢走。
- 本轮复用 §14.46 的真实运行结果，不重新跑模型。全量 `pytest -q`：
  **1735 passed, 4 skipped**。

**边界**

- 默认池切换不改变专家实现、阈值或证据格式；`aligned_pim` 仍是环境开关。
- 旧三专家历史入口必须显式传 `HISTORICAL_TOOL_TAGS`，省略 `--tools` 的
  调用现在会得到新默认，不能按旧三专家口径解读。
- 一致性检查是窄条件澄清，不是自动调用；它只处理“总体非 Uncertain、
  局部分项 Uncertain、同句明确说未调用工具能解决具体疑点”的形状。
- 未训练，未转 final_v2，未使用 EditBench 100 对留出集。

### 14.48 2026-12-02 当前三专家 Base 深判端到端 24 图 × 3 组对照

**样本锁定**

- 24 张 JPEG-q95：AutoSplice、Columbia、EditBench 各 8 张；每个数据集
  4 张编辑图 + 4 张未编辑图。清单见
  `sft_data/deep_eval24_20261202/{samples.csv,samples.json,selection.json}`。
- AutoSplice：4 个同源 base 对（forged variant 0 + authentic）：
  `39406`、`39446`、`39457`、`39549`。这些 base 未出现在已知训练/
  覆盖/eval10 轨迹中；候选 split 文件把它们列为候选池，但本轮前没有找到
  使用轨迹。
- Columbia：4 张 official spliced + 4 张 authentic：
  `canong3_canonxt_sub_02`、`canong3_kodakdcs330_sub_01`、
  `canonxt_kodakdcs330_sub_04`、`nikond70_canonxt_sub_04`；
  authentic `canong3_02_sub_02`、`canonxt_02_sub_01`、
  `nikond70_05_sub_02`、`kodakdcs330_02_sub_01`。Columbia 官方没有
  same-source 配对；该 q95 集此前做过 guard 对照，但未用于训练/规则调试。
- EditBench：`eb_gen_000_cat`、`eb_gen_001_dog`、`eb_gen_002_bird`、
  `eb_gen_003_monkey` 四个 holdout original/edited 对，均不在 dev20 或 SFT
  训练集。original 与 edited 都按整图 AI-generated 计；edited 另按
  `local_manipulation=Tampered` 计。
- 所有 mask 只用于离线 IoU；对话和训练文本中没有 mask、mask bbox 或
  ground-truth 区域。edited 图共 12 张，unedited 12 张。

**三组配置**

| 组 | 自主/固定 | 证据展示 | LAST CHECK | 其它 |
|---|---|---|---|---|
| A | 自主，从原图开始 | 默认证据包 | 关闭 | 默认三专家工具池 |
| B | 自主，从原图开始 | `aligned_pim` | 开启 | 同一 Base/权重/解码/缓存 |
| C | 固定 `probe→trufor→pim` | `aligned_pim` | 开启 | B 的结案配置，固定调用 |

- 三组均为 Qwen3-VL-8B-Instruct `0c351dd0`、greedy、non-thinking、
  request_mode=deep、FIRST LOOK=false、同一 `cache` 目录。A/B 的
  `last_check_checks` 为空/有值分别对应关闭/开启；C 固定三调用。
- 72 次会话全部完成：A/B/C 各 24，0 failures。

**汇总**

| 组 | 整图正确 | 局部正确 | 总体正确 | 局部弃权 | 编辑局部正确 | 未编辑局部误报 | 未定位 | 平均 IoU(全部/已定位) | 平均调用 | 平均耗时(s) | PIM 调用 | 结案澄清 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| A | 16/24 | 3/24 | 15/24 | 18/24 | 1/12 | 0/12 | 11/12 | 0.077 / 0.928 | 1.0 | 31.9 | 0/24 | 0 |
| B | 16/24 | 14/24 | 18/24 | 6/24 | 6/12 | 1/12 | 6/12 | 0.383 / 0.766 | 2.0 | 70.6 | 2/24 | 8 |
| C | 14/24 | 20/24 | 21/24 | 4/24 | 8/12 | 0/12 | 4/12 | 0.432 / 0.648 | 3.0 | 27.0 | 24/24 | 0 |

- 按数据集（局部正确/总体正确/整图正确）：

| 组 | AutoSplice | Columbia | EditBench |
|---|---|---|---|
| A | 1/5/4 | 2/5/7 | 0/5/5 |
| B | 6/6/4 | 5/6/7 | 3/6/5 |
| C | 6/7/3 | 8/8/6 | 6/6/5 |

- A 的首调几乎全是 `probe`（23/24；另 1 张 `trufor`），实际只有 1 次调用：
  23 张 `probe`，1 张 `trufor`，PIM 0。A 的局部弃权 18/24，
  编辑图只有 1/12 判对，未定位 11/12。
- B 的首调同样以 `probe` 为主（23/24；1 张 `trufor`），实际顺序：
  21 次 `probe→trufor`、1 次 `probe→trufor→pim`、1 次 `trufor`、
  1 次 `probe→pim`。平均 2 次调用；PIM 只有 2/24。8 次结案澄清中
  7 次最终调用 `trufor`，1 次调用 `pim`；B 的局部/定位提升主要来自
  LAST CHECK 推动的 TruFor，而非常态 PIM。
- C 固定 `probe→trufor→pim` 24/24，PIM 24/24；平均 3 次调用，
  但平均耗时 27.0 s，低于 B 的 70.6 s（B 的 8 次澄清和多轮生成更耗时）。
  C 没有总体/整图弃权（整图错误仍存在）；C 的整图正确 14/24，
  低于 A/B 的 16/24，但局部正确 20/24、总体正确 21/24，均最高。

**逐图对照**

| sample | 真值 whole/local | A | B | C | 调用 A/B/C | 澄清 B | PIM B/C | IoU A/B/C |
|---|---|---|---|---|---|---|---|---|
| AS `39406_0` | Real/Tampered | Real/Not | Real/Not | AI/Tampered | 1/2/3 | N | N/Y | 0/0/0.551 |
| AS `39406_auth` | Real/Not | Real/Not | Real/Not | Real/Not | 1/2/3 | N | N/Y | —/—/— |
| AS `39446_0` | Real/Tampered | AI/Unc | AI/Unc | AI/Unc | 1/3/3 | Y | Y/Y | 0/0/0 |
| AS `39446_auth` | Real/Not | AI/Unc | AI/Not | AI/Not | 1/2/3 | N | N/Y | —/—/— |
| AS `39457_0` | Real/Tampered | AI/Unc | AI/Tam | AI/Unc | 1/2/3 | Y | N/Y | 0/0.802/0 |
| AS `39457_auth` | Real/Not | Real/Unc | Real/Not | Real/Not | 1/2/3 | Y | N/Y | —/—/— |
| AS `39549_0` | Real/Tampered | AI/Unc | AI/Tam | AI/Tam | 1/2/3 | N | N/Y | 0/0.828/0.916 |
| AS `39549_auth` | Real/Not | Real/Unc | Real/Not | Real/Not | 1/2/3 | Y | N/Y | —/—/— |
| COL `canong3_canonxt_02` | Real/Tampered | Unc/Tam | Unc/Tam | AI/Tam | 1/1/3 | N | N/Y | 0.928/0.928/0.996 |
| COL `canong3_kodakdcs330_01` | Real/Tampered | Real/Not | Real/Not | Real/Tam | 1/2/3 | N | N/Y | 0/0/0.972 |
| COL `canonxt_kodakdcs330_04` | Real/Tampered | Real/Unc | Real/Tam | Real/Tam | 1/2/3 | N | Y/Y | 0/0.945/0.945 |
| COL `nikond70_canonxt_04` | Real/Tampered | Real/Not | Real/Not | AI/Tam | 1/2/3 | N | N/Y | 0/0/0 |
| COL `canong3_02_sub_02` | Real/Not | Real/Not | Real/Not | Real/Not | 1/2/3 | N | N/Y | —/—/— |
| COL `canonxt_02_sub_01` | Real/Not | Real/Unc | Real/Not | Real/Not | 1/2/3 | Y | N/Y | —/—/— |
| COL `nikond70_05_sub_02` | Real/Not | Real/Unc | Real/Not | Real/Not | 1/2/3 | N | N/Y | —/—/— |
| COL `kodakdcs330_02_sub_01` | Real/Not | Real/Unc | Real/Unc | Real/Not | 1/2/3 | Y | N/Y | —/—/— |
| EB `000_cat` original | AI/Not | AI/Unc | AI/Unc | AI/Not | 1/2/3 | Y | N/Y | —/—/— |
| EB `000_cat` edited | AI/Tam | AI/Unc | AI/Unc | AI/Tam | 1/2/3 | N | N/Y | 0/0/0.426 |
| EB `001_dog` original | AI/Not | Unc/Unc | Unc/Unc | Real/Not | 1/2/3 | N | N/Y | —/—/— |
| EB `001_dog` edited | AI/Tam | Unc/Unc | Unc/Unc | Real/Tam | 1/2/3 | N | N/Y | 0/0/0.378 |
| EB `002_bird` original | AI/Not | AI/Unc | AI/Not | AI/Not | 1/2/3 | N | N/Y | —/—/— |
| EB `002_bird` edited | AI/Tam | AI/Unc | AI/Tam | AI/Unc | 1/2/3 | Y | N/Y | 0/0.955/0 |
| EB `003_monkey` original | AI/Not | Real/Unc | Real/Tam | Real/Not | 1/2/3 | N | N/Y | —/—/— |
| EB `003_monkey` edited | AI/Tam | AI/Unc | AI/Tam | AI/Unc | 1/2/3 | N | N/Y | 0/0.138/0 |

- 未编辑图局部误报：A 0/12，B 1/12（EB `003_monkey` original），C 0/12。
  编辑图未输出可疑框：A 11/12，B 6/12，C 4/12。
- C 的整图正确 14/24，比 A/B 少 2；错误集中在 AutoSplice/Columbia 的
  Real 整图被判 AI-generated（例如 AS `39406_0`、`39446_0/auth`、
  `39457_0`、`39549_0`、COL `sub_02`、`nikond70`），以及 EditBench
  `001_dog` 被判 Real。局部正确没有同步转化为整图正确。
- C 的平均 IoU（全部编辑图）0.432 高于 B 0.383 和 A 0.077；但 C 的
  “已定位”平均 IoU 0.648 低于 A 的 0.928/B 的 0.766，说明 C 定位覆盖更
  多但单个框的精度并不更高。A 只有 1 张定位，0.928 不代表总体定位好。

**案例分解**

- **补测后改对**：
  - B：`AS 39457_0` A Uncertain→B Tampered（LAST CHECK 后调用 TruFor）；
    `COL canonxt_kodakdcs330_04` A Uncertain→B Tampered（PIM）；
    `EB 002_bird edited` A Uncertain→B Tampered（LAST CHECK 后 TruFor）。
  - C：B 的 9 个“未调用 PIM 且局部错误”案例（AS `39406_0`、COL
    `sub_01`、`nikond70`、COL `kodakdcs330_02_sub_01`、EB `000 original`、
    `000 edited`、`001 original`、`001 edited`、`003 original`）在 C 下全部
    改对；其中 AS `39406_0`、COL `sub_01`、`nikond70`、EB `000 edited`
    的报告明确引用 PIM 高响应/区域。C 也把 B 已对的 AS `39457_0`、
    EB `002_bird edited`、EB `003_monkey edited` 改错（均变成 Uncertain），
    净局部正确 +6。
- **没补测而判错**：
  - A 全部 24 张无 PIM，局部错误 21/24；只有 3 张局部正确。
  - B 的 9 个无 PIM 局部错误：AS `39406_0`（Not）、COL `sub_01`（Not）、
    COL `nikond70`（Not）、COL `kodakdcs330_02_sub_01`（Uncertain）、
    EB `000 original`（Uncertain）、`000 edited`（Uncertain）、
    `001 original`（Uncertain）、`001 edited`（Uncertain）、
    `003 original`（Tampered 误报）。这些是 C 固定 PIM 后全部改对的同一组。
  - C 的 4 个局部错误都调用过 PIM（AS `39446_0`、AS `39457_0`、
    EB `002_bird edited`、EB `003_monkey edited`），因此不是“没补测”。
- **多调却没有改善**：
  - B `AS 39446_0`：A 1 次调用/Uncertain，B 3 次（probe→trufor→pim）/
    Uncertain，PIM 高响应但无内容证据，局部无改善。
  - B `AS 39406_0`：A 1 次/Not，B 2 次/Not，额外 TruFor 没改对。
  - C 相对 B 的 3 个反例：AS `39457_0`、EB `002_bird edited`、
    EB `003_monkey edited`，C 用 3 次调用但局部变 Uncertain，B 用 2 次
    已判对；这是“多调反而变差”。
  - C `EB 002_bird original`：B 2 次/Not，C 3 次/Not，多调无收益。

**PIM 影响**

- B 只有 2/24 次 PIM：`COL canonxt_kodakdcs330_04` 从 A 的 Uncertain 改对为
  Tampered，报告引用 PIM 区域，属于明确补测收益；`AS 39446_0` PIM 高响应
  22.2%，但局部仍 Uncertain，无改善。
- C 固定调用 PIM 24/24；由于没有反事实消融，下表是人工按“局部标签是否
  改变 + 报告是否引用 PIM”分类（`comparison/pim_effect.csv` 有 72 行）：

| C 的 PIM 影响 | 数量 | 代表案例 |
|---|---:|---|
| 改对且报告引用 PIM | 2 | `AS 39406_0`、`COL sub_01` |
| 改对但 PIM 支持较弱 | 1 | `COL nikond70`（PIM 1.1%，最终框 IoU 0） |
| 仅支持/确认已有正确判定 | 4 | `AS 39549_0`、`COL sub_02`、`COL sub_04`、`EB 002_bird original` |
| 水印/自然边缘证据，帮助不明确 | 4 | EB `000 original`、`000 edited`、`001 original`、`003 original` |
| PIM 调用但无改善或变差 | 3 | `AS 39457_0`、`EB 002_bird edited`、`EB 003_monkey edited` |
| 局部改对但主要由 TruFor | 1 | `EB 001_dog edited`（报告说 PIM 在水印处不支持） |
| 无明确影响 | 9 | AS `39446_0` 及其余真图/边界案例 |
- 所有 B/C 的 PIM 调用都没有携带 bbox，因此 `region_summary` 没有生成，
  对齐面板是全帧；本轮没有真正测试“PIM 疑点框内高响应比例”的效果。
  这是 B/C 对比的限制，不是 §14.46 框内摘要失效。

**A 对 B：增强配置是否有收益**

- 有局部收益：局部正确 3→14，编辑局部 1→6，总体 15→18，
  未定位 11→6，平均 IoU(全部) 0.077→0.383。
- 没有整图收益：整图正确 16→16；局部弃权 18→6（明显减少），但
  未编辑局部误报 0→1，平均耗时 31.9→70.6 s，平均调用 1→2。
- B 的 8 次结案澄清是主要增益来源（7 次最终调 TruFor、1 次 PIM），
  而非常态 PIM；B 的 PIM 只有 2/24。因此“增强配置”有局部收益，但代价是
  一次真图误报和约 2.2 倍端到端时间。

**B 对 C：自主调用的准确性和成本**

- 自主 B 平均 2 次调用，固定 C 平均 3 次；B 用更少调用但局部正确
  14 vs 20、总体 18 vs 21、编辑局部 6 vs 8、未编辑误报 1 vs 0、
  未定位 6 vs 4。B 没有达到“更少调用、相近或更好局部”的目标。
- C 更多调用但平均耗时 27.0 s，反而低于 B 70.6 s：B 的 LAST CHECK
  澄清和多轮生成把时间花在了调用之外。C 的整图正确 14 vs B 16，
  是固定三专家的主要代价；C 的局部/误报/定位覆盖更好。
- 在 AutoSplice 上 B/C 局部同为 6/8，B 平均 2.125 次调用、C 3 次，
  是唯一“更少调用打平局部”的数据集；Columbia（5 vs 8）和
  EditBench（3 vs 6）均明显不如 C。综合 24 图，自主调用不能用更少调用
  换到相近的局部判定。

**产物**

- 样本：`sft_data/deep_eval24_20261202/{samples.csv,samples.json,
  selection.json}`。
- 逐图：`.../comparison/{per_image.csv,pim_effect.csv,summary.json,
  report.md}`；三组记录/trace：`.../{A,B,C}/{records.json,traces/}`。
- 脚本：`scripts/run_deep_eval24_20261202.sh`、
  `scripts/analyze_deep_eval24.py`。
- 全量 `pytest -q`：**1735 passed, 4 skipped**。本轮只跑评测，没有改规则/SFT。

**边界**

- 样本是小批 24 图，12 编辑/12 未编辑；AutoSplice/Columbia 的源图与
  EditBench holdout 的选择会影响绝对数值，不能外推到完整数据集。
- A/B/C 的 PIM 调用均无 bbox，PIM 区域摘要未生效；C 固定序列的
  PIM 只提供整图热图和全局统计。
- C 的整图错误多于 A/B，局部正确不等于整图正确；不得只看局部指标。
- 未使用 mask/bbox 进入对话；未训练，未改规则，未转 final_v2，
  未使用 EditBench 100 对完整留出集。

### 14.49 2026-12-02 D 固定双专家与 C 固定三专家的逐图对照

**配置**

- 复用 §14.48 的 24 张锁定样本和已有 C 结果。
- D：同一 Base Qwen `0c351dd0`、deep 提示、FIRST LOOK=false、
  LAST CHECK=true、`aligned_pim`、同一 `cache` 目录、同一三专家注册；
  固定调用 `probe→trufor`，不调用 PIM。
- C：已有固定 `probe→trufor→pim` 结果，不重跑。
- D 实际 24/24 顺序均为 `probe→trufor`，PIM 0/24；`last_check_checks`
  仅 2 次 `coverage_review`（均 `concluded_without_new_measurement`），
  没有 PIM 调用或结案一致性澄清。D 的 24 次会话 0 failures。
- 缓存状态：C 与 D 使用同一 `sft_data/deep_eval24_20261202/cache`。C 的
  结果早于 D，TruFor/PIM 产物已在缓存中；D 没有 PIM 调用，TruFor 走热缓存。
  因此 D 的 22.3 s 与 C 的 27.0 s 不能完全归因于 PIM 计算本身；但 D 确实
  少一次 PIM 调用和相应证据轮次。

**汇总（同一评分口径）**

| 组 | 整图正确 | 局部正确 | 总体正确 | 局部弃权 | 编辑局部正确 | 未编辑局部误报 | 未定位 | IoU(全部/已定位) | 平均调用 | 平均耗时(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| D 双专家 | 14/24 | 20/24 | 22/24 | 4/24 | 9/12 | 0/12 | 5/12 | 0.369 / 0.633 | 2.0 | 22.3 |
| C 三专家 | 14/24 | 20/24 | 21/24 | 4/24 | 8/12 | 0/12 | 4/12 | 0.432 / 0.648 | 3.0 | 27.0 |

按数据集：

| 组/数据集 | 整图 | 局部 | 总体 | 局部弃权 | 编辑局部 | 未编辑误报 | 未定位 | 平均 IoU | 平均调用 | 平均耗时(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D AutoSplice | 3 | 6 | 7 | 2 | 2/4 | 0/4 | 2/4 | 0.278 | 2.0 | 20.4 |
| C AutoSplice | 3 | 6 | 7 | 2 | 2/4 | 0/4 | 2/4 | 0.367 | 3.0 | 23.2 |
| D Columbia | 4 | 8 | 8 | 0 | 4/4 | 0/4 | 1/4 | 0.674 | 2.0 | 22.1 |
| C Columbia | 6 | 8 | 8 | 0 | 4/4 | 0/4 | 0/4 | 0.728 | 3.0 | 27.9 |
| D EditBench | 7 | 6 | 7 | 2 | 3/4 | 0/4 | 2/4 | 0.157 | 2.0 | 24.3 |
| C EditBench | 5 | 6 | 6 | 2 | 2/4 | 0/4 | 2/4 | 0.201 | 3.0 | 29.9 |

**净变化**

- 加入 PIM（D→C）：局部改对 1、局部改错 1；总体改对 0、总体改错 1；
  整图改对 2、整图改错 2；标签不变但位置变化 8 张。
- 局部净变化 0，整图净变化 0，总体净变化 **-1**；C 的总体正确 21 低于
  D 的 22。PIM 不是这批图上的净收益来源。
- PIM 位置：C 的已编辑图平均 IoU 0.432，高于 D 的 0.369；已定位图的
  平均 IoU 0.648 vs 0.633；未定位 4 vs 5。定位覆盖略好，但个别框变差。
- C 报告引用 PIM 23/24，引用具体响应位置 22/24；但引用不等于 PIM 改变
  了标签，很多是“PIM 在水印/边缘处高响应”的解释。

**改对**

- `EB eb_gen_003_monkey__original`：D 局部 Uncertain → C Not tampered
  （真值 Not tampered）；C 报告引用 PIM 在右下角水印区的高响应，并说明
  水印不是内容编辑。但同一图 C 的整图/总体变成 Real（真值 AI-generated/
  Fake），D 的整图/总体是 AI-generated/Fake；PIM 在局部上帮了忙，却在
  整图上造成净损失。
- `COL canong3_kodakdcs330_sub_01__spliced`：D 整图 AI-generated →
  C Real（真值 Real），局部均 Tampered；C 报告引用 TruFor+PIM 的高响应
  区域。局部/总体不变，整图来源改对。
- `COL canonxt_kodakdcs330_sub_04__spliced`：D 整图 AI-generated →
  C Real（真值 Real），局部均 Tampered；C 报告引用 PIM/TruFor 在
  `[0,347,359,943]` 的高响应。整图来源改对。

**改错**

- `EB eb_gen_003_monkey__edited`：D 局部 Tampered（正确）→ C Uncertain
  （错误）；C 报告把 PIM 高响应与“Imagen”水印关联，认为不是内容编辑，
  因而把局部降为 Uncertain。PIM 在这里干扰了原本正确的局部判定。
- `EB eb_gen_001_dog__edited`：D 整图 AI-generated（正确）→ C Real
  （错误）；局部均 Tampered。C 报告明确说 PIM 高响应在水印、不支持局部
  篡改，但整图来源仍被拉成 Real；PIM 未帮助局部，整图反而改错。
- `EB eb_gen_003_monkey__original`：除上面的局部改对外，D 整图
  AI-generated（正确）→ C Real（错误），总体 D Fake（正确）→ C Real
  （错误）；PIM 的局部判断与水印解释没有转化为整图/总体正确。

**标签不变但位置变化（8 张）**

- `AS 39406_0`：IoU 0.283→0.551；`AS 39549_0`：0.828→0.916；
  `COL canong3_canonxt_sub_02`：0.928→0.996；
  `COL canong3_kodakdcs330_sub_01`：0.842→0.972；
  `COL nikond70_canonxt_sub_04`：D 无框 → C 有框但 IoU 仍 0；
  `EB 000_cat edited`：0.490→0.426（变差）；
  `EB 001_dog edited`：D 无框 → C IoU 0.378；
  `EB 003_monkey edited`：0.138→0（C 变 Uncertain，框消失）。
- 总体上 PIM 让 IoU 提升的案例多于下降，但提升集中在原本已判对的图；
  它没有把任何一张“局部判错且无框”的编辑图带到正确标签，除
  `EB 003_monkey original` 的局部标签外。

**结论：PIM 在这批图上的作用**

- 有帮助的情况：
  - Columbia 的 `sub_01`、`sub_04`：C 用 PIM 把整图来源从 AI-generated
    拉回 Real，局部仍 Tampered；这是整图来源的明确收益。
  - 定位：AS `39406_0`、AS `39549_0`、COL `sub_02`、COL `sub_01` 的 IoU
    提升，`EB 001_dog edited` 从无框到有框；C 已定位数 8/12 vs D 7/12。
  - `EB 003_monkey original` 的局部标签从 Uncertain 改对为 Not tampered，
    但同一图整图/总体反而变错。
- 受干扰的情况：
  - `EB 003_monkey edited`：局部 Tampered→Uncertain，PIM 把水印响应
    当成不利于编辑的证据。
  - `EB 001_dog edited`、`EB 003_monkey original`：整图来源
    AI-generated→Real，PIM 未支持局部编辑却改变了整图结论。
  - `EB 000_cat edited`：IoU 0.490→0.426，标签不变但框变差。
- 净结果：局部 20/24 持平，整图 14/24 持平，总体 D 22/24 略高于 C
  21/24；PIM 增加了 1 次调用和约 4.7 s/图（缓存状态不同，不能把全部差异
  归因于 PIM 计算），且没有带来局部/整图的净提升。它在这批图上更适合作为
  Columbia 类整图来源的补充证据，而不是默认增加局部召回的稳定手段。

**产物**

- D：`sft_data/deep_eval24_20261202/D/{records.json,run_meta.json,traces/}`。
- 对照：`sft_data/deep_eval24_20261202/comparison_D_vs_C/
  {per_image.csv,summary.json,report.md}`。
- 脚本：`scripts/analyze_dual_vs_triple.py`。
- C 直接复用 §14.48 结果；全量 `pytest -q` 沿用 **1735 passed, 4 skipped**。

**边界**

- 只补跑 D，未重跑 C；C 的缓存与 D 相同，但 C 的 PIM 产物早于 D，D 没有
  PIM 计算，耗时差异不能当作纯 PIM 成本。
- 24 图小批；AutoSplice/Columbia/EditBench 的选择会影响绝对值，不能外推。
- PIM 引用是报告文本与位置的人工核对，不是反事实消融；“改对/改错”只指
  本批 D/C 标签差，不代表 PIM 单独造成。
- 未训练、未改规则、未改阈值/专家实现，未转 final_v2，未使用 EditBench
  100 对完整留出集。

### 14.50 2026-12-02 B 组补齐局部证据摘要与深判先解释后动作（24 图复跑）

**目标与配置**

- 基线保留 §14.48–14.49 的 A/B/C/D 与旧 B 全部产物；本节只复跑新版 B，
  不重跑 A/C/D，不训练/SFT，不改阈值和 fast 路径。
- 新 B（`B_v2`）：同一 Base Qwen `0c351dd0`、greedy、non-thinking、
  request_mode=deep、三专家工具池（`probe,trufor,pim`）、FIRST LOOK=false、
  LAST CHECK=true、`FORENSIC_EVIDENCE_PRESENTATION=aligned_pim`、同一
  24 图清单和同一 `cache`。
- 运行：2026-12-02 20:02:32–20:32:29，24/24 完成，0 failures；
  `B_v2/run_meta.json` 记录 `evidence_presentation=aligned_pim`、
  `last_check=true`、`deep_pim_guidance=1`。

**实现位置**

| 文件 | 位置 | 变更 |
|---|---|---|
| `experts/trufor.py` | `region_summary` (`802`) | 无 bbox 时按 `render_region_artifacts` 同规则从现有 anomaly map 选高响应区/峰值上下文；新增 region/high-response 原图坐标、`anomaly_high_fraction`、`high_response_pixels`、高响应像素可靠性等摘要；`has_significant_high_response=false` 如实标记无显著热区 |
| `experts/pim.py` | `region_summary` (`231`) | 区分模型请求区与 PIM 实际响应区；无 bbox 时选 PIM 自身高响应/峰值回退，`requested_region_normalized_1000=None`；新增 `selection_source`、全局高响应、overlap/inside 等字段 |
| `experts/pim.py` | `render_aligned_evidence` (`427`) | 无模型 bbox 时不把 prior TruFor bbox 当请求区，不画绿框；裁切聚焦 PIM 自身响应，白框仍是实际响应；布局记录 `model_requested_region`、`requested_region=None`；PIM 首调仍输出原图+热图 |
| `state_machine/controller.py` | `local_evidence_review_issues` (`360`) | 深判局部证据解释完整性检查：location、可见线索/自然解释、TruFor 可靠性、局部影响、双局部关系；只校验齐全，不选标签；未返回工具的行应省略 |
| `state_machine/controller.py` | 本地证据返回后 gate (`885`, `1407`) | TruFor/PIM 返回后下一条回复必须在 `<planning>`/`<reasoning>` 先给 `Local Evidence Review`；缺失时注入一次格式纠错并拒绝该动作；记录 `local_explanation_checks`。v3/deep 才启用 |
| `state_machine/controller.py` | 摘要与跨专家 (`1271`, `1305`) | aligned_pim 下无 bbox 也生成区域摘要；PIM 实际高响应区上读取同会话 TruFor 摘要（`cross_expert_trufor`）；无 PIM 高响应时不伪造对照 |
| `state_machine/controller.py` | stale-map guard (`1203`, `1313`) | 专家对象跨图复用；只有本会话已有有效 TruFor token 才把 TruFor maps/region summary 放到 PIM 证据上，避免上一张图的 `_last` 混入 |
| `state_machine/evidence_tokenizer.py` | local visible pack (`428`, `568`, `623`) | 模型可见的 TruFor/PIM 摘要素表；PIM requested/response 区分；`cross_expert_trufor` 可见字段与说明；无 bbox 对齐图说明 |
| `utils/evidence_ledger.py` | 交付登记 (`411`) | 登记 `high_response_pixels`、高响应可靠性、PIM 高响应与 `cross_expert_trufor.*` 数值，模型引用可核验；修正 `无 PIM 返回` 被误判为 fabricated result 的负向句式（`NON_EXECUTION_PATTERN`） |
| `mllm/message_builder.py` | `DEEP_LOCAL_REVIEW_GUIDANCE` (`411`), deep 拼装 (`639`) | 深判每次局部返回后先解释的格式/内容要求（rule 13）：位置、可见线索/自然解释、TruFor 同位置可靠性、局部影响、双局部 support/conflict；未返回工具整行省略；`FORENSIC_DEEP_LOCAL_REVIEW=0` 可关闭；fast 不加 |
| `scripts/analyze_b_v2_vs_b.py` | 新增 | 旧 B/new B 逐图、汇总、漏检挽回、正确性翻转、无框摘要、补写次数对照 |
| `tests/test_local_evidence_review.py` 等 | 新增/更新 | review 完整性、一次补写与动作拒绝、无框摘要、PIM 无 bbox/陈旧 map、ledger 登记与 `无 PIM 返回` 负向句式 |

- 坐标一律原图归一化 [0,1000]；摘要全部来自已执行的专家测量，不额外调用专家，
  不读取 mask/ground truth。PIM 首调仍提供原图+热图；有 TruFor 时在 PIM 实际
  响应区读取同一位置的 TruFor anomaly/confidence 摘要。
- 工具顺序、是否复核、最终标签仍由模型决定；控制器只在解释缺失时补写一次。
- fast 路径、阈值、默认工具池和 B 组开关不变。

**汇总（A/B/C/D 沿用基线，B_v2 为本轮）**

| 组 | 整图 | 局部 | 总体 | 局部弃权 | 编辑局部 | 未编辑误报 | 未定位 | IoU 全部/已定位 | 平均调用 | 平均耗时(s) | PIM | 结案一致性 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| A（基线） | 16/24 | 3/24 | 15/24 | 18 | 1/12 | 0/12 | 11/12 | 0.077/0.928 | 1.0 | 31.9 | 0 | 0 |
| B（旧） | 16/24 | 14/24 | 18/24 | 6 | 6/12 | 1/12 | 6/12 | 0.383/0.766 | 2.0 | 70.6 | 2 | 8 |
| C（基线） | 14/24 | 20/24 | 21/24 | 4 | 8/12 | 0/12 | 4/12 | 0.432/0.648 | 3.0 | 27.0 | 24 | 0 |
| D（基线） | 14/24 | 20/24 | 22/24 | 4 | 9/12 | 0/12 | 5/12 | 0.369/0.633 | 2.0 | 22.3 | 0 | 0 |
| B_v2（新） | 15/24 | 14/24 | 17/24 | 7 | 3/12 | 0/12 | 9/12 | 0.188/0.754 | 2.0 | 74.9 | 2 | 3 |

- 旧 B/new B 的局部总数相同（14），但不是同一批 14 张：编辑图局部正确
  6/12→3/12，未编辑图局部正确 8/12→11/12；未编辑误报 1/12→0/12。
- 逐图正确性翻转：
  - 整图：错→对 1 张（EB 003 orig）；对→错 2 张（COL sub04、EB 003 edit）。
  - 局部：错→对 4 张（AS 39406_0、COL kodakdcs-02auth、EB000 orig、
    EB001 orig）；对→错 4 张（AS 39457_0、AS 39549_0、EB002 edit、
    EB003 edit）。
  - 总体：错→对 1 张（AS 39406_0）；对→错 2 张（AS 39549_0、EB003 edit）。
- 数据集（局部/总体/整图正确）：AutoSplice 旧 6/6/4 → 新 5/6/4；
  Columbia 5/6/7 → 6/6/6；EditBench 3/6/5 → 3/5/5。
- 定位：编辑图未定位 6/12→9/12；全部编辑图 IoU 0.383→0.188；
  有框编辑图 IoU 0.766→0.754（单框精度接近，覆盖明显变差）。
- 调用/耗时：平均调用仍 2.0；PIM 仍 2/24，但调用位置改变：
  旧 `probe→pim` 1 次、`probe→trufor→pim` 1 次；新 `pim→trufor` 1 次、
  `probe→trufor→pim` 1 次。平均耗时 70.6→74.9 s（+4.3 s，约 +6%）；
  新 B 的 cache 全热，旧 B 含部分 cold/warm，不能把全部差异归给提示词，
  但解释/审查 token 与 4 次补写均在耗时内。结案一致性检查 8→3。
- 无框摘要：旧 B 25 次局部调用均为无框、0 次有摘要；新 B 25 次无框局部
  调用 25 次都有摘要（TruFor/PIM 均覆盖）。PIM 无框 2 次，其中 1 次在
  TruFor 同会话后生成 `cross_expert_trufor`（COL nikon-xt04）。
- 解释补写：25 个局部返回全部有 `local_explanation_checks`；21 次首轮通过，
  4 次补写后通过，0 次补写后仍不齐。4 次补写（AS39457_auth、COL nikon-xt04、
  COL nikon-05auth、EB003 orig）原因全部是 `review_block`，即缺少约定的
  `Local Evidence Review` 结构；原文 reasoning 已包含位置/可靠性/影响，
  因此这是结构补写，不是语义缺失。补写均未改变局部标签。
- 账本：22 个 `pass`、1 个 `pass_after_correction`、1 个 stored `failed`
  （AS39457_auth：模型在只有 TruFor 时写 `无 PIM 返回`，旧账本把它当成
  PIM fabricated result）。该句不是伪造结果；已修正 `无 PIM 返回` 负向句式，
  对同一最终输出用现行 ledger 复算无 fabricated finding。B_v2 的 stored
  metadata 仍是旧结果，未回写，保持本轮原始产物。

**原 6 张漏检编辑图**

| 样本 | 真值 | 旧 B 局部 | 新 B 局部 | 挽回 | 说明 |
|---|---|---|---|---|---|
| AS 39406_0 | Tampered | Not tampered | Tampered | 是 | TruFor 摘要高响应 bbox `[422,334,922,1000]`、高响应可靠性 0.9148 被引用；旧→新总体也改对 |
| AS 39446_0 | Tampered | Uncertain | Uncertain | 否 | 新未调 PIM（旧调过），局部仍无内容证据 |
| COL canon-g3-kodak01 | Tampered | Not tampered | Not tampered | 否 | 高响应/可靠性摘要未改变局部否定 |
| COL nikon-canonxt04 | Tampered | Not tampered | Uncertain | 否 | 新补 PIM；局部从否定变弃权，仍未对 |
| EB 000 cat edit | Tampered | Uncertain | Uncertain | 否 | 摘要/审查仍不足以确认编辑 |
| EB 001 dog edit | Tampered | Uncertain | Not tampered | 否 | 高响应被解释为狗的风格化/AI 特征，局部变否定，整体也变 Real（更差） |

- 只挽回 1/6；原漏检中 1 张改对，2 张局部仍错（COL kodak01、EB001 edit），
  3 张仍弃权（AS39446、COL nikon-xt04、EB000）；其中 EB001 edit 从
  Uncertain 变 Not tampered，属于变差。
- 旧 B 已对的编辑图有 4 张被新 B 改错：AS 39457_0、AS 39549_0、
  EB 002 bird edit、EB 003 monkey edit；另有 COL sub04/EB003 edit 整图改错。
  新 B 未编辑图则明显改善（局部 8/12→11/12，误报 1→0）。

**逐图对照**

短名说明：AS=`autosplice`，COL 的 `cg3-xt02`=`canong3_canonxt_sub_02`、
`cg3-kodak01`=`canong3_kodakdcs330_sub_01`、
`xt-kodak04`=`canonxt_kodakdcs330_sub_04`、
`nikon-xt04`=`nikond70_canonxt_sub_04`；auth 为 authentic。
E=`editbench`，orig/edit 为 original/edited。

| 样本 | 真值（整/局） | 旧 B（总/整/局） | 新 B（总/整/局） | 旧调用 | 新调用 | 补写 | 无框摘要 |
|---|---|---|---|---:|---|---:|---:|
| AS 39406_0 | Real/Tampered | Real/Real/Not | Fake/Real/Tampered | p→t | p→t | 0 | 1/1 |
| AS 39406 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| AS 39446_0 | Real/Tampered | Fake/AI/Unc | Fake/AI/Unc | p→t→pim | p→t | 0 | 1/1 |
| AS 39446 auth | Real/Not | Fake/AI/Not | Fake/AI/Not | p→t | p→t | 0 | 1/1 |
| AS 39457_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t | p→t | 0 | 1/1 |
| AS 39457 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 1 | 1/1 |
| AS 39549_0 | Real/Tampered | Fake/AI/Tam | Unc/Unc/Unc | p→t | p→t | 0 | 1/1 |
| AS 39549 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| COL cg3-xt02 | Real/Tampered | Fake/Unc/Tam | Fake/Unc/Tam | t | pim→t | 0 | 1/1 |
| COL cg3-kodak01 | Real/Tampered | Real/Real/Not | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| COL xt-kodak04 | Real/Tampered | Fake/Real/Tam | Fake/Unc/Tam | p→pim | t | 0 | 1/1 |
| COL nikon-xt04 | Real/Tampered | Real/Real/Not | Real/Real/Unc | p→t | p→t→pim | 1 | 2/2 |
| COL cg3-02auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| COL xt-02auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| COL nikon-05auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t | p→t | 1 | 1/1 |
| COL kodak-02auth | Real/Not | Real/Real/Unc | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| EB 000 orig | AI/Not | Fake/AI/Unc | Fake/AI/Not | p→t | p→t | 0 | 1/1 |
| EB 000 edit | AI/Tampered | Fake/AI/Unc | Fake/AI/Unc | p→t | p→t | 0 | 1/1 |
| EB 001 orig | AI/Not | Unc/Unc/Unc | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| EB 001 edit | AI/Tampered | Unc/Unc/Unc | Real/Real/Not | p→t | p→t | 0 | 1/1 |
| EB 002 orig | AI/Not | Fake/AI/Not | Fake/AI/Not | p→t | p→t | 0 | 1/1 |
| EB 002 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t | p→t | 0 | 1/1 |
| EB 003 orig | AI/Not | Fake/Real/Tam | Fake/AI/Unc | p→t | p→t | 1 | 1/1 |
| EB 003 edit | AI/Tampered | Fake/AI/Tam | Real/Real/Not | p→t | p→t | 0 | 1/1 |

**关键案例**

- 摘要被实际引用：AS 39406_0 的 TruFor 无框摘要给出高响应 bbox
  `[422,334,922,1000]` 和高响应可靠性 0.9148，模型在 review 中直接引用，
  输出 `suspicious_regions`，旧 Not tampered→新 Tampered；这是本轮唯一
  挽回的原漏检编辑图。COL kodak-02auth 的摘要给出自然边缘高响应和
  `high_response_confidence_mean=0.6649`，旧 Uncertain→新 Not tampered，
  是未编辑改善的例子。
- 同分数、不同解释的负例：AS 39457_0（probe 0.904/ TruFor 0.775）、
  AS 39549_0（0.961/0.997）、EB002 edit（0.752/0.564）、
  EB003 edit（0.087/0.769）在旧 B 都是局部 Tampered；新 B 分别变成
  Uncertain/Uncertain/Uncertain/Not tampered。EB003 edit 的 review 明确
  把高响应解释为右下角 “Imagen” 水印，整图也因 probe 低分变成 Real；
  同一测量下旧 B 是三分类全对。EB001 edit（0.296/0.900）旧全 Uncertain，
  新变成 Real/Real/Not，也变差。
- PIM：新 B 的 PIM 调用位置从旧 B 的 `probe→pim`/`probe→trufor→pim`
  变为 `pim→trufor`/`probe→trufor→pim`。COL cg3-xt02 的 PIM 首调
  给出实际响应 bbox 和 TruFor 后对照，局部 Tampered 保持（旧 B 也正确）；
  COL nikon-xt04 的 PIM 在 TruFor 后带 `cross_expert_trufor`，局部仍
  Uncertain（旧 B 错误否定），PIM 没有把编辑图改对。PIM 调用数仍 2/24，
  未带来净收益；但 PIM 首调原图+热图、无框摘要和同区域 cross 链路均实际触发。

**结论**

- 技术链路成立：无框 TruFor/PIM 摘要 25/25 送达，模型确实引用了高响应
  bbox 和高响应可靠性；PIM 首调/同区域 TruFor cross 均在实际会话中触发；
  账本登记了新数值。控制器解释 gate 也在实际会话中触发 4 次补写且全部纠正。
- 但目标收益不成立：局部总数 14=14；编辑图局部 6/12→3/12，原 6 张漏检
  只挽回 1/6；总体 18→17、整图 16→15；编辑图未定位 6→9，IoU 全部
  0.383→0.188。未编辑图改善（局部 8→11、误报 1→0）是真实的，但它是
  “把高响应解释成自然边缘/水印/风格”的副作用，恰好把 AS39457、AS39549、
  EB002 edit、EB003 edit 等真编辑改得更保守；在 EB001 edit 甚至把高响应
  狗主体解释成 AI 风格而判 Real/Not。这不是本批目标（提高编辑召回/定位）
  的净收益。
- 解释要求的效果主要是“更谨慎、更会写位置与可靠性”，不是“更准确”：
  4 次补写均为结构补写，语义原本已有；4 次补写没有改变局部标签；同分数
  样本的标签变化来自新摘要/解释提示，而不是测量变化。不得把本批当作
  “解释 gate 提高准确性”的证据，也不得归因于单一改动（摘要、PIM 无框
  呈现、解释提示同时改了，没有消融）。
- 建议：本轮不作为 SFT 采纳依据；若继续，应把“证据摘要”和“强制解释”
  分开做消融，并收紧“水印/自然边缘可以解释高响应”的判据（水印本身可能
  是生成内容，不等于非编辑），再决定是否保留 gate。本轮暂停 SFT。

**产物**

- 运行：`sft_data/deep_eval24_20261202/B_v2/{records.json,run_meta.json,
  traces/,failures.json}`（24 条，0 failures）；旧 `B/` 未改。
- 对照：`sft_data/deep_eval24_20261202/comparison_B_v2_vs_B/
  {per_image.csv,summary.json,report.md}`。
- 脚本：`scripts/analyze_b_v2_vs_b.py`。
- 测试：`tests/test_local_evidence_review.py`、`tests/test_pim_aligned_evidence.py`、
  `tests/test_evidence_ledger.py` 等；全量 `pytest -q` **1746 passed,
  4 skipped**。
- 说明：B_v2 运行后我又修正了两处非标签问题——提示词要求未返回工具
  整行省略；ledger 不再把“无 PIM 返回”当 fabricated result。B_v2 的
  stored trace 保持运行时代码的原始 metadata，未回写；按现行 ledger 对
  该样本最终输出复算已无该 finding。

**边界**

- 24 图小批；AutoSplice/Columbia/EditBench 的样本选择会影响绝对值，不能外推。
- 同一 cache、同一 Base、单次 greedy；新 B cache 全热，旧 B 含部分 cold/warm，
  耗时差异不是纯提示词成本。平均调用相同，不能用调用数解释差异。
- 摘要/解释/PIM 无框呈现同时改动，没有消融；不能把局部变化归因于单一因素。
- 未编辑图 11/12 的正确是“更保守”的收益，但编辑图 3/12 是直接代价；
  本批目标为编辑图局部召回/定位，因此不能把总数持平视为成功。
- 未训练、未转 final_v2、未使用 EditBench 100 对完整留出集；mask 只在
  离线 IoU 使用，未进入对话/训练文本。

### 14.51 2026-12-02 B_v3 自然解释与区域限定（5 对 10 图）

**目标与配置**

- 在 B_v2 基础上保留 TruFor/PIM 无框热区摘要、PIM requested/actual
  响应区分和 aligned_pim 对齐图；不改专家测量。
- 解释要求缩短：TruFor/PIM 返回后的下一条 `<planning>`（继续）或
  `<reasoning>`（结案）先用 1–2 句自然语言说明响应位置、原图可见内容、
  对局部判断的影响；TruFor 补充同一响应区可靠性。取消 `Local Evidence
  Review` 固定标题/字段要求的补写，控制器只做自然覆盖审计。
- 深判提示加入区域限定：水印/自然边缘/压缩等解释只适用于对应热区；有其他
  独立内容热区时，结合原图与可靠性单独判断；响应与具体内容异常吻合可支持
  Tampered，无需推断编辑手法；证据不足且复查可能改变局部结论时由模型决定
  是否调 PIM；整图来源仍依据整图证据。
- 5 对 10 图：AutoSplice `39406`、`39457`、`39549`，EditBench
  `002_bird`、`003_monkey`，每对一个 edited + 一个 unedited。清单
  `sft_data/deep_eval24_20261202/B_v3_samples.json`。
- 同一 Base Qwen `0c351dd0`、三专家（`probe,trufor,pim`）、同一 cache、
  FIRST LOOK=false、LAST CHECK=true、`aligned_pim`；旧 B/B_v2 直接复用
  已有 records/traces。运行 20:51:00–21:03:26，10/10，0 failures。

**代码改动**

| 文件 | 变更 |
|---|---|
| `mllm/message_builder.py` | 用 `DEEP_LOCAL_EXPLANATION_GUIDANCE`/`_RULE` 替换 B_v2 的长固定 review 块：1–2 句自然语言、无 fixed heading/fields；增加水印/自然边缘只作用于对应热区、其他内容热区单独判断、内容异常可支持 Tampered、PIM 由模型决定、整图来源仍看整图证据。fast 不加。 |
| `state_machine/controller.py` | 删除 strict `local_evidence_review_issues`/`local_evidence_review_note` 和补写 gate；新增 `local_explanation_components`/`local_explanation_observed`，在局部证据后的下一条回复做自然覆盖审计（location/visible/effect，TruFor 加 reliability），只记录 `local_explanation_checks`，不拒绝动作、不发格式补写。保留 LAST CHECK `closing_consistency`。 |
| `utils/evidence_ledger.py` | 修复 `cross_expert_trufor.*` 的归属：该字段是 TruFor 在 PIM 响应区的测量，模型按 `trufor` 引用时不应被判 misattributed；同时保留 PIM token 下的登记。 |
| `scripts/analyze_b_v3_vs_b.py` 等 | 新增 10 图对照脚本；补自然语言/区域限定单测；B_v3 样本清单。 |

- TruFor/PIM 摘要、对齐图、账本登记和 fast/阈值/LAST CHECK 行为均未改。
- 风险：B_v3 运行后修正了 ledger 的 cross 归属；B_v3 stored metadata 有 1 个
  `misattributed_value`（AS39457_auth 将 `cross_expert_trufor.anomaly_peak`
  写成 TruFor 响应），现行 ledger 对同一最终输出复算无该 finding；未回写
  B_v3，保持原始产物。

**汇总（10 图，B/B_v2 复用）**

| 指标 | 旧 B | B_v2 | B_v3 |
|---|---:|---:|---:|
| 整图正确 | 7/10 | 7/10 | 7/10 |
| 局部正确 | 8/10 | 5/10 | 5/10 |
| 总体正确 | 9/10 | 8/10 | 8/10 |
| 局部弃权 | 0 | 4 | 4 |
| 编辑局部正确 | 4/5 | 1/5 | 1/5 |
| 未编辑局部误报 | 1/5 | 0/5 | 0/5 |
| 编辑未定位 | 1/5 | 4/5 | 4/5 |
| 编辑 IoU 全部/有框 | 0.545/0.681 | 0.057/0.285 | 0.000/0.000 |
| 平均调用 | 2.0 | 2.0 | 2.2 |
| 平均耗时(s) | 69.5 | 83.4 | 74.5 |
| PIM 调用 | 0/10 | 0/10 | 2/10 |
| 解释补写 | 0 | 2 | 0 |
| 自然解释审计通过 | — | — | 12/12 |
| 固定标题输出 | 0 | 10 | 0 |

- B_v3 与 B_v2 在整图/局部/总体和未编辑误报上相同；B_v3 没有净提升。
  B_v3 比 B_v2 少 2 次结构补写、少约 8.9 s/图，但多 0.2 次调用、2 次 PIM；
  旧 B 仍局部 8/10、总体 9/10，高于 B_v2/B_v3 的 5/10、8/10。
- 无框摘要：B/B_v2/B_v3 的 10 次无框局部调用分别 0/10、10/10、10/10 有摘要；
  B_v3 的 PIM 无框 1 次并生成 1 次 `cross_expert_trufor`。B_v3 的
  12 个局部返回全部自然审计通过，0 次未检测、0 次补写。
- B_v3 PIM 2 次：AS39457_auth、EB003_orig；实际顺序 8 次
  `probe→trufor`、2 次 `probe→trufor→pim`。PIM 没有把任何编辑图改对。

**四张 B_v2 退步编辑图与 39406_0**

| 样本 | 旧 B 局部 | B_v2 局部 | B_v3 局部 | B_v3 挽回 |
|---|---|---|---|---|
| AS 39457_0 | Tampered | Uncertain | Uncertain | 否 |
| AS 39549_0 | Tampered | Uncertain | Uncertain | 否 |
| EB 002_bird edit | Tampered | Uncertain | Uncertain | 否 |
| EB 003_monkey edit | Tampered | Not tampered | Tampered | 是（仅标签；bbox IoU=0） |

- 四张只挽回 **1/4**（EB003 edit），且该图的 suspicious bbox 在右下
  `[947,900,950,979]` 水印处，与离线 mask 的 IoU 为 0；严格说定位没有挽回。
  另外三张仍为 Uncertain，和 B_v2 相同。
- `39406_0`：B_v2 `Tampered` → B_v3 `Not tampered`，**没有保持**；最终
  `Real/Real/Not tampered`，局部和总体都错。B_v3 的 review 写高响应
  `[398,318,945,1000]` 与原图内容一致、无编辑痕迹，自然解释未能保留
  B_v2 的 Tampered。
- 未编辑图局部误报：B 1/5、B_v2 0/5、B_v3 0/5；B_v3 没有新增误报。
- 定位：B_v3 编辑未定位 4/5，全部编辑 IoU 0；B_v2 4/5、0.057；旧 B
  1/5、0.545。B_v3 的编辑定位没有改善。
- 调用/耗时：B_v3 平均 2.2 次、PIM 2 次、74.5 s；B_v2 2.0、0、83.4 s；
  旧 B 2.0、0、69.5 s。B_v3 的短自然解释降低生成时间，但 PIM 调用增加。

**逐图对照**

| 样本 | 真值（整/局） | 旧 B（总/整/局） | B_v2（总/整/局） | B_v3（总/整/局） | 旧/B_v2/B_v3 调用 |
|---|---|---|---|---|---|
| AS 39406 auth | Real/Not | Real/Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t / p→t |
| AS 39406_0 | Real/Tampered | Real/Real/Not | Fake/Real/Tampered | Real/Real/Not | p→t / p→t / p→t |
| AS 39457 auth | Real/Not | Real/Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t / p→t→pim |
| AS 39457_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Unc | Fake/AI/Unc | p→t / p→t / p→t |
| AS 39549 auth | Real/Not | Real/Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t / p→t |
| AS 39549_0 | Real/Tampered | Fake/AI/Tam | Unc/Unc/Unc | Fake/AI/Unc | p→t / p→t / p→t |
| EB 002 orig | AI/Not | Fake/AI/Not | Fake/AI/Not | Fake/AI/Not | p→t / p→t / p→t |
| EB 002 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Unc | Fake/AI/Unc | p→t / p→t / p→t |
| EB 003 orig | AI/Not | Fake/Real/Tam | Fake/AI/Unc | Unc/Unc/Unc | p→t / p→t / p→t→pim |
| EB 003 edit | AI/Tampered | Fake/AI/Tam | Real/Real/Not | Fake/AI/Tam | p→t / p→t / p→t |

- B_v3 的局部翻转：相对 B_v2 只增加 EB003 edit，失去 39406_0；总局部
  5=5。总体翻转：增加 AS39549_0、EB003 edit 的总体正确，失去 39406_0、
  EB003_orig 的总体正确；总体 8=8。整图同理 7=7。
- B_v3 的收益/代价是“EB003 edit 改对、39406_0 改错”的交换，不是净增益；
  编辑图仍有 4/5 未定位。

**自然解释与区域限定审计**

- 自然表述生效：B_v3 的 12 个局部返回全部 `observed`，0 个
  `not_detected`，0 次补写，0 个固定 `Local Evidence Review` 标题；
  B_v2 的 10 个局部返回中 10 个输出固定标题、2 次结构补写。B_v3 的短
  自然解释和取消 fixed-format 补写达到了预期。
- 自然边缘解释：B_v3 只有 1 句提及自然边缘、0 句显式限定；B_v2 有 11 句、
  5 句限定；旧 B 2 句、1 句限定。B_v3 基本不再用“自然边缘解释整张图”。
- 水印解释：B_v3 62 句提及水印、9 句带限定；B_v2 35 句、6 句限定；旧 B
  42 句、4 句限定。B_v3 更常提水印，但行为是混合的：
  - EB003 orig：明确把 PIM 的水印响应 `[947,854,990,989]` 与 TruFor 的
    猴子身体/树枝响应分开，没有让水印解释 TruFor 的身体热区；这是正确的
    区域限定。但最终 local Uncertain、whole Uncertain，丢了 B_v2 的
    whole AI/overall Fake 正确结果。
  - EB003 edit：把水印响应 `[947,900,950,979]` 当作局部编辑候选，最终
    local Tampered/whole AI/overall Fake 正确；但 suspicious bbox 就是
    水印，IoU=0，且 reasoning 用“风格 + 水印”推断整图 AI，仍然让局部
    水印影响整图来源。它避免了 B_v2 的“水印解释成 Real/Not”，但走成了
    “水印本身是编辑”的另一个错误理由。
  - 39406_0：没有水印/自然边缘解释，B_v3 仍把高响应视为内容一致并判
    Not；说明缩短解释不是 39406 丢失的唯一原因，缺失的是对高响应内容的
    判别。
- 整图来源：B_v3 EB003 edit 仍用局部风格/水印支持 whole AI（probe 低分
  未被采信），未完全遵守“整图来源只看整图证据”；EB003 orig 则因 probe
  低分和 local Uncertain 将 whole 降为 Uncertain，反而丢了 B_v2 的正确 AI。

**结论**

- B_v3 达到了两个工程目标：解释改为自然的 1–2 句、无固定标题/字段，
  控制器不再因结构缺失补写；12/12 局部返回通过自然覆盖审计，0 次补写。
  但目标准确率没有改善：10 图上整图/局部/总体为 7/5/8，与 B_v2 的
  7/5/8 相同，低于旧 B 的 7/8/9；四张 B_v2 退步编辑图只挽回 1/4，且
  39406_0 丢失，编辑定位 IoU 为 0。
- 区域限定提示改变了行为但没有解决核心问题：B_v3 不再用自然边缘解释
  整图，EB003 orig 能把 PIM 水印与 TruFor 身体热区分开；但 EB003 edit
  反过来把水印当编辑并影响整图来源，39406_0 和另三张编辑图仍无法从
  高响应+可靠性走到具体内容判断。B_v3 的局部收益仍是“未编辑图更保守”，
  不是“编辑图召回/定位”。
- 不能把 B_v3 作为 SFT 采纳依据；若继续，应把“自然解释/区域限定”与
  “高响应内容判别”分开做消融，并明确水印既可能是生成内容标识、也可能
  只是热区，不能单靠水印判 Tampered 或整图 AI。本轮做完 10 图即停，不扩大
  评测、不开展 SFT。

**产物**

- 样本：`sft_data/deep_eval24_20261202/B_v3_samples.json`。
- 运行：`sft_data/deep_eval24_20261202/B_v3/{records.json,run_meta.json,
  traces/,failures.json}`（10 条，0 failures）。
- 对照：`sft_data/deep_eval24_20261202/comparison_B_v3_vs_B/
  {per_image.csv,summary.json,report.md}`。
- 脚本：`scripts/analyze_b_v3_vs_b.py`。
- 全量 `pytest -q`：**1748 passed, 4 skipped**。
- B_v3 stored `evidence_check`：9 pass、1 failed（AS39457_auth 的
  `cross_expert_trufor.anomaly_peak` 归属）；现行 ledger 对同一最终输出
  复算无该 finding，B_v3 原始 metadata 未回写。

**边界**

- 只跑 5 对 10 图，A/C/D 未重跑；旧 B/B_v2 复用已有结果。
- 同一 cache、单次 greedy；B_v3 平均耗时低于 B_v2 主要因为自然解释更短，
  不是同一 cache/cold 条件下的严格加速。
- 自然解释审计是关键词覆盖审计，不是语义正确性判断；水印/自然边缘的
  区域限定为人工阅读逐图核对，不是自动反事实消融。
- 未训练、未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对
  完整留出集；mask 只在离线 IoU 使用，未进入对话/训练文本。

### 14.52 2026-12-02 旧 B + 仅 TruFor 无框热区摘要（5 对 10 图）

**目标与配置**

- 起点是 commit `489803c9` 的旧 B 运行时，在独立 worktree
  `/root/autodl-tmp/innovation_project_b4`（分支 `b4-trufor-summary`）修改；
  主线、B/B_v2/B_v3 产物和主工作树均未改动。
- 唯一实验变量是 TruFor 的模型可见证据包：保留旧 B 的提示词、控制器结案
  逻辑、PIM 投递（仍是 bbox-only）和工具调用策略。复用 B_v3 的无框摘要：
  无请求框时从已有异常图选主要高响应区（全局高响应 >=0.5% 用高响应区域，
  否则用峰值上下文裁切），投递原图归一化坐标、该区内高响应像素数、
  `high_response_confidence_mean`、`high_response_low_confidence_fraction`
  和 `has_significant_high_response`；没有高响应时如实标 false。
- 5 对 10 图：AutoSplice `39406`、`39457`、`39549`，EditBench
  `002_bird`、`003_monkey`，每对一个 edited + 一个 unedited。清单
  `sft_data/deep_eval24_20261202/B_trufor_summary_samples.json`。
- 同一 Base Qwen `0c351dd0`、三专家（`probe,trufor,pim`）、同一 cache、
  FIRST LOOK=false、LAST CHECK=true、`aligned_pim`；旧 B 的同一批 10 图
  记录直接复用。运行 21:18:21–21:28:58，10/10，0 failures。

**代码改动**

| 文件 | 变更 |
|---|---|
| `experts/trufor.py` | `region_summary` 的 `region_pixels` 改为可选；无 bbox 时复用 `render_region_artifacts` 的高响应/峰值裁切选择，返回 `region_normalized_1000`、`high_response_pixels`、`high_response_bbox_normalized_1000`、高响应可靠性和 `has_significant_high_response`；原有对齐图/裁剪渲染未改。 |
| `state_machine/controller.py` | 仅在 `presentation=aligned_pim`、`expert_result.source=trufor_expert` 且模型没有给请求框时，允许调用 `region_summary`；`summary_source="expert_high_response"`。有 bbox 的旧路径和 PIM 的 bbox-only 摘要路径保持原样。 |
| `state_machine/evidence_tokenizer.py` | TruFor（非 PIM）可见 `region_summary` 增加 `summary_kind`、`region_normalized_1000`、`has_significant_high_response`、`high_response_pixels`、`high_response_bbox_normalized_1000`、`high_response_confidence_mean`、`high_response_low_confidence_fraction`；PIM 分支未改。 |
| `utils/evidence_ledger.py` | 登记新增模型可见数值：`high_response_pixels`、`high_response_confidence_mean`、`high_response_low_confidence_fraction`。 |
| `scripts/run_deep_eval7.py`、`scripts/analyze_deep_eval24.py` | `ROOT` 改为 worktree 自身；`run_meta.cache_dir` 记录绝对路径，支持跨工作树共享 cache。 |
| `scripts/analyze_b4_trufor_summary.py`、`tests/test_b4_trufor_summary.py` | 新增 10 图对照与摘要投递/引用审计；新增无框摘要、无高响应和控制器投递单测。 |

**运行错误与已完成后进度**

- 首跑 21:15:35 在 worktree 缺少 AutoSplice 图片目录时启动：前 6 个 AutoSplice
  样本均 `FileNotFoundError`（如
  `.../innovation_project_b4/dataset/AutoSplice_q95/Authentic/39406.jpg`），
  第 7 个 EditBench 原图成功后停止。部分产物保留在
  `/root/autodl-tmp/b4_aborted_2117_partial`，**不作为结果使用**。
- 修复：把主工作树的 `dataset/AutoSplice_q95/{Authentic,Forged_JPEG100}`
  只读链接到 worktree；同时修正 runner/analysis 的 `ROOT` 和 cache 路径。
  21:18:21 重跑，10/10、0 failures。离线 IoU 还需
  `dataset/AutoSplice/Mask`，分析时临时链接，mask 未进入对话/训练。

**摘要投递与引用（先确认投递）**

- `evidence_chain` 中 10/10 次无框 TruFor 调用都带 `region_summary`，
  `model_delivered=slim`；逐条检查模型实际收到的 user 证据消息，10/10 都
  出现 `region_summary` 和 `high_response_confidence_mean`，**摘要确实投递**，
  不是只记在账本里。
- 位置引用 8/10：模型在推理/`suspicious_regions` 中写出摘要 bbox 或直接采用
  该 bbox。未引用 2 张：EB002 edit 完全没提摘要；EB003 edit 只说“右下角
  Imagen 水印区域”，未写 bbox，但引用了区域可靠性 mean=0.8725。
- 可靠性数值引用 6/10：其中 3 次引用 `high_response_confidence_mean`
  （AS39406_auth 0.598、AS39549_auth 0.9195、EB002_orig 0.38），3 次引用
  区域整体 `confidence_mean`（AS39406_0 0.9249、AS39457_auth 0.7865、
  EB003_edit 0.8725）。模型有时把区域均值当成高响应区可靠性。
- 10 次摘要的 `has_significant_high_response` 都是 true，false 分支本轮未
  触发。AS39549_auth 的 `region_source=anomaly_peak`（全局高响应 <0.5%），
  但峰值裁切内仍有 545 个高响应像素，flag 为 true；该字段表示“所选裁切内
  有高响应”，不是全局显著性，读数和后续实现要注意这个语义。

**汇总（10 图，旧 B 复用）**

| 指标 | 旧 B | 旧 B + TruFor 摘要 |
|---|---:|---:|
| 整图正确 | 7/10 | 7/10 |
| 局部正确 | 8/10 | 5/10 |
| 总体正确 | 9/10 | 9/10 |
| 局部弃权 | 0/10 | 3/10 |
| 编辑局部正确 | 4/5 | 1/5 |
| 未编辑局部正确 | 4/5 | 4/5 |
| 未编辑局部误报 | 1/5 | 1/5 |
| 编辑未定位 | 1/5 | 4/5 |
| 编辑 IoU 全部/有框 | 0.545/0.681 | 0.142/0.713 |
| 平均调用 | 2.0 | 2.0 |
| 平均耗时(s) | 69.5 | 63.7 |
| PIM 调用 | 0/10 | 0/10 |
| 无框 TruFor 调用 | 10/10 | 10/10 |
| 收到 TruFor 摘要 | 0/10 | 10/10 |
| 引用热区位置 | 0/10 | 8/10 |
| 引用可靠性数值 | 0/10 | 6/10 |

- 整图/总体逐图完全不变；变化只在局部：3 张旧 B 正确的编辑图变成
  `Uncertain`，没有任何编辑图从错改对。未编辑误报仍是 EB003_orig 1 张，
  没有减少。平均耗时下降来自更短的/`Uncertain`输出，不是质量收益。
- 旧 B 判对的 4 张编辑图只保住 **1/4**：
  AS39457_0 保持 `Tampered`（模型把高响应 bbox `[41,39,1000,777]` 写进
  `suspicious_regions`）；AS39549_0、EB002 edit、EB003 edit 全部变成
  `Uncertain`。`39406_0` 旧/新都是 `Not tampered`，**没有从漏检改对**。
- 实际调用顺序 10/10 都是 `probe→trufor`，2 次，PIM 0 次；添加摘要没有
  改变工具选择或增加调用。

**逐图对照**

| 样本 | 真值（整/局） | 旧 B（总/整/局） | 新（总/整/局） | 旧/新调用 | 旧/新耗时(s) | 摘要 | 引用区/可靠性 |
|---|---|---|---|---|---:|---|---|
| AS 39406 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t | 49.6/77.1 | 1/1 | 是/是 |
| AS 39406_0 | Real/Tampered | Real/Real/Not | Real/Real/Not | p→t / p→t | 90.4/55.8 | 1/1 | 是/是 |
| AS 39457 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t | 50.0/47.0 | 1/1 | 是/是 |
| AS 39457_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Tam | p→t / p→t | 59.6/54.2 | 1/1 | 是/否 |
| AS 39549 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t | 59.6/53.5 | 1/1 | 是/是 |
| AS 39549_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t / p→t | 61.2/53.5 | 1/1 | 是/否 |
| EB 002 orig | AI/Not | Fake/AI/Not | Fake/AI/Not | p→t / p→t | 62.6/55.6 | 1/1 | 是/是 |
| EB 002 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t / p→t | 80.3/69.0 | 1/1 | 否/否 |
| EB 003 orig | AI/Not | Fake/Real/Tam | Fake/Real/Tam | p→t / p→t | 99.9/104.0 | 1/1 | 是/否 |
| EB 003 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t / p→t | 82.1/67.4 | 1/1 | 否/是 |

- 摘要实际引用与判断：
  - AS39457_0：引用高响应框 `[41,39,1000,777]`，把“人物面部”作为可疑区，
    保住 `Tampered`；未引用可靠性数值。
  - AS39549_0：引用 `[47,336,980,1000]`，承认高响应/高可靠性，但写“未明确
    显示具体内容变化”，改判 `Uncertain`；摘要把“高响应”推进到了“需要具体
    内容变化”，没有推进到 Tampered。
  - EB002 edit：完全没有引用摘要；只把 TruFor 分数 0.5638 当作“未达高置信”
    而 `Uncertain`。
  - EB003 edit：把高响应限定在右下角 `Imagen` 水印，引用区域可靠性
    0.8725，但仍 `Uncertain`；旧 B 提示词没有 B_v3 的“其他内容热区单独判断”
    要求，水印解释占用了唯一热区。
  - 39406_0：引用 `[422,334,922,1000]` 和可靠性 0.9249，把该区解释为背景，
    仍 `Not tampered`；摘要没有改变漏检。
  - 未编辑图：AS39406/39457/39549_auth、EB002_orig 都能引用摘要并维持
    `Not tampered`；EB003_orig 仍把中下部高响应当局部编辑，局部误报和旧 B
    完全相同。摘要对真阴性没有新增收益，也没有新增误报。

**结论**

- **摘要投递成立，但没有净收益；局部维度是负收益。** 10/10 送到模型、8/10
  引用位置、6/10 引用可靠性；然而旧 B 的 4 张正确编辑图只保住 1 张，
  AS39549_0/EB002 edit/EB003 edit 变成 `Uncertain`，39406_0 仍未改对，
  未编辑误报和整图/总体正确数不变。没有一张编辑图因摘要改对，也没有一张
  未编辑图因摘要减少误报；调用数不变，耗时下降不抵消局部 8→5。
- 失败点不在“摘要没投递”，而在模型把高响应/高可靠性继续解释成“没有具体
  内容变化”。EB003 edit 还显示水印热区会吸收局部解释；旧 B 没有 B_v3 的
  区域限定提示，单靠数值摘要不足以让模型改判。
- 因此不采纳该摘要作为旧 B 的单独增益，不据此开展 SFT；本轮跑完 10 图即停，
  不扩大评测、不合并主线、不转 final_v2。

**产物与验证**

- 分支 `b4-trufor-summary`，commit `fe9b6cc`；worktree
  `/root/autodl-tmp/innovation_project_b4`。主工作树 HEAD `007f966` 不动。
- 样本：`sft_data/deep_eval24_20261202/B_trufor_summary_samples.json`；
  运行：`.../B_trufor_summary/{records.json,run_meta.json,traces/,failures.json}`
  （10 条，0 failures）；对照：`.../comparison_B_trufor_summary/
  {per_image.csv,summary.json,report.md}`；脚本
  `scripts/analyze_b4_trufor_summary.py`；测试
  `tests/test_b4_trufor_summary.py`。
- 首跑失败的部分产物在 `/root/autodl-tmp/b4_aborted_2117_partial`，未纳入
  结果。worktree 全量 `pytest -q`：**1738 passed, 4 skipped**（为跑全量测试
  临时链接了主工作树的只读数据集/归档；链接未提交）。
- 边界：10 图、单次 greedy、旧 B 结果复用（同模型/同配置但不同运行时段）；
  摘要字段的 `has_significant_high_response` 语义是“所选裁切内有高响应”，
  不是全局显著性；无显著热区的 false 分支未被本轮触发。mask 只在离线 IoU
  使用，未进入对话/训练；未训练、未改阈值/专家测量、未转 final_v2、
  未使用 EditBench 100 对完整留出集。

### 14.53 2026-12-02 深判局部结案规则对照（5 对 10 图）

**目标与配置**

- 从 commit `489803c9` 的旧 B 建立独立 worktree
  `/root/autodl-tmp/innovation_project_b5`（分支 `b5-close-rule`）；主线、
  B/B_v2/B_v3/B4 产物未改。
- **唯一运行时变量**是 `mllm/message_builder.py` 的深判 `JOINT_RULE_10`
  局部结案标准。工具池仍是 `probe,trufor,pim`，证据包、阈值、PIM 选择规则、
  控制器、FIRST LOOK=false、LAST CHECK=true 和 `aligned_pim` 均沿用旧 B。
- 5 对 10 图与 §14.51 相同：AutoSplice `39406/39457/39549`，EditBench
  `002_bird/003_monkey`，每对一个 edited + 一个 unedited。旧 B 的 10 图
  records 直接复用。运行 21:47:59–22:02:40，10/10，0 failures。
- 同一 Base Qwen `0c351dd0`、同一专家 cache；runner/analysis 只做 worktree
  路径和 cache 绝对路径修正，不改变模型输入。

**可复查的提示词 diff**

旧 B 的 `JOINT_RULE_10` 只要求同区域分别写原图内容、异常响应和可靠性，
并禁止把 map 直接写成编辑手法；B5 增加以下结案标准（完整 diff 用
`git -C /root/autodl-tmp/innovation_project_b5 diff 489803c9 90fed0e --
mllm/message_builder.py` 复查）：

```diff
-    "spot is a local candidate, not proof; for the same content location, state the "
+    "spot alone is a local candidate, not proof; for the same content location, "
+    "state the original content, the anomaly response, and the reliability "
+    "separately, give the region in normalized [0,1000], and cite the evidence_id. "
+    "However, when the anomaly map's high response coincides with a specific "
+    "content boundary, texture, or transition anomaly visible in the original "
+    "image, and TruFor's reliability in that same region is high, that same-region "
+    "coincidence can support local_manipulation=Tampered: name the anomaly "
+    "location, the visible boundary/texture/transition, and the same-region "
+    "reliability; you do not need to infer a specific editing method. A high score "
+    "without a concrete regional/content basis remains a candidate and may stay "
+    "Uncertain. If you explain a response as a watermark, natural edge, or "
+    "compression boundary, name which hotspot that explanation applies to; if "
+    "other content hotspots remain unexplained, judge them separately and do not "
+    "let the explanation for one hotspot clear another.
```

- 旧 B 的共享 `PROMPT_TAIL_RULES`、PIM 提示、控制器 LAST CHECK 反馈未改；
  fast 模式不包含 `JOINT_RULE_10`。新增 `tests/test_b5_closing_rule.py`
  验证新句只在 deep 出现、fast 不变。

**汇总（10 图，旧 B 复用）**

| 指标 | 旧 B | B5 |
|---|---:|---:|
| 整图正确 | 7/10 | 6/10 |
| 局部正确 | 8/10 | 6/10 |
| 总体正确 | 9/10 | 6/10 |
| 局部弃权 | 0/10 | 4/10 |
| 编辑局部正确 | 4/5 | 2/5 |
| 未编辑局部正确 | 4/5 | 4/5 |
| 未编辑局部误报 | 1/5 | 0/5 |
| 编辑未定位 | 1/5 | 4/5 |
| 编辑 IoU 全部/有框 | 0.545/0.681 | 0.068/0.342 |
| 平均调用 | 2.0 | 2.1 |
| 平均耗时(s) | 69.5 | 88.0 |
| PIM 调用 | 0/10 | 1/10 |
| 引用高响应区 bbox | 7/10 | 4/10 |
| 边界/纹理词限定到同区 | 6/10 | 4/10 |
| 高响应区/编辑 mask IoU | 0.601 | 0.478 |

- 整图 7→6、局部 8→6、总体 9→6；编辑局部 4→2，编辑未定位 1→4，
  IoU 明显下降。未编辑误报 1→0 是唯一明确的局部收益，但同一组另有一张
  真图（39549 auth）从局部/总体正确变成 `Uncertain`，所以未编辑局部正确
  仍是 4/5。
- 旧 B 判对的 4 张编辑图只保住 **2/4**：AS39549_0 与 EB002 edit 保持
  `Tampered`；AS39457_0 与 EB003 edit 变成 `Uncertain`。`39406_0` 从
  `Not tampered` 变 `Uncertain`，**没有从漏检改对**，总体仍是错。
- 实际调用：9/10 `probe→trufor`，1/10 `probe→trufor→pim`（EB002 edit）；
  平均 2.1 次、PIM 1 次、耗时 88.0 s。新增 PIM 只出现在 EB002 edit。

**四张旧 B 正确编辑图与 39406_0**

| 样本 | 旧 B 局部 | B5 局部 | 保住 | 说明 |
|---|---|---|---|---|
| AS 39457_0 | Tampered | Uncertain | 否 | 高响应覆盖面部、可靠性高，但模型仍写“无具体内容变化”，没有使用边界/纹理标准 |
| AS 39549_0 | Tampered | Tampered | 是 | 标签保住，但 `suspicious_regions=[]`；理由仍是高分+高可靠性，未指出具体边界 |
| EB 002_bird edit | Tampered | Tampered | 是 | 唯一明确写“色彩/纹理异常”的样本；新增 TruFor bbox 和 1 次 PIM；新 bbox IoU 0.341，旧 bbox 0.955 |
| EB 003_monkey edit | Tampered | Uncertain | 否 | 高响应在水印/背景附近，模型称“无具体内容变化”，局部和整图都变 Uncertain |

- `39406_0`：旧 `Not tampered` → B5 `Uncertain`；高响应区
  `[398,318,945,1000]` 与编辑 mask 的 bbox IoU 0.283、区内 mask 覆盖率
  0.225，模型把该区解释为废墟/集装箱背景且无内容变化。局部未改对，
  总体 Real→Uncertain，仍未正确。
- 定位：B5 只有 EB002 edit 给出 bbox `[500,300,1000,900]`（IoU 0.341）；
  39549_0 虽保住 Tampered 但无框；其余编辑图无框。编辑未定位 4/5，
  IoU 全部/有框 0.068/0.342。

**未编辑图与假阳性**

- EB003 orig 是唯一局部收益：旧 B `Fake/Real/Tampered`（局部误报，总体
  Fake 因局部 FP 而正确）→ B5 `Real/Real/Not tampered`。B5 把高响应
  明确限定在右下 `Imagen` 水印/背景、认为无内容异常，局部误报 1→0；
  但整图 probe 低分，B5 把总体改成 Real，而真值是 AI-generated/Fake，
  因此**局部改对、总体改错**。
- 39549 auth 是新增代价：旧 B `Real/Real/Not tampered`（正确）→ B5
  `Uncertain/Real/Uncertain`。TruFor 分数 0.153 低于阈值，但模型称
  高响应区可靠性低并保留 Uncertain；局部/总体从正确变错。
- 39406 auth、39457 auth、EB002 orig 维持 `Not tampered`；EB003 orig
  的 FP 修复没有伴随任何新的真图误报，但真图正确数因 39549 auth 未增加。

**逐图对照**

| 样本 | 真值（整/局） | 旧 B（总/整/局） | B5（总/整/局） | 旧/新调用 | 旧/新耗时(s) | 引用区/可靠性定性 | 边界词 |
|---|---|---|---|---|---:|---|---|
| AS 39406 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t | 49.6/83.8 | 是/是 | 边界,边缘,纹理,过渡 |
| AS 39406_0 | Real/Tampered | Real/Real/Not | Unc/Real/Unc | p→t / p→t | 90.4/99.7 | 是/是 | 边缘,纹理,过渡 |
| AS 39457 auth | Real/Not | Real/Real/Not | Real/Real/Not | p→t / p→t | 50.0/83.3 | 否/是 | 边缘,纹理,过渡 |
| AS 39457_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Unc | p→t / p→t | 59.6/49.7 | 否/是 | 边缘,纹理,过渡,拼接 |
| AS 39549 auth | Real/Not | Real/Real/Not | Unc/Real/Unc | p→t / p→t | 59.6/81.3 | 是/是 | 边缘,纹理,拼接 |
| AS 39549_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Tam | p→t / p→t | 61.2/136.2 | 否/是 | 边缘,纹理 |
| EB 002 orig | AI/Not | Fake/AI/Not | Fake/AI/Not | p→t / p→t | 62.6/106.9 | 否/是 | 边缘,纹理,过渡 |
| EB 002 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Tam | p→t / p→t→pim | 80.3/87.0 | 是/是 | 纹理 |
| EB 003 orig | AI/Not | Fake/Real/Tam | Real/Real/Not | p→t / p→t | 99.9/58.6 | 否/是 | 边缘 |
| EB 003 edit | AI/Tampered | Fake/AI/Tam | Unc/Unc/Unc | p→t / p→t | 82.1/94.0 | 否/是 | 不一致 |

- 总体翻转：B5 只把 EB003 orig 的局部 FP 改掉，但把 39549 auth、
  EB003 orig、EB003 edit 三张旧 B 总体正确的图改错；39406_0 旧/新总体
  都错。局部只有 EB003 orig 从误报改对，没有一张图把总体从错改对。
  整图只多丢 EB003 edit 的 AI→Uncertain（7→6）。
- 结案理由与图像证据：
  - AS39457_0：高响应覆盖面部（高响应区/编辑 mask IoU 0.802），模型
    也写了面部和高可靠性，但没有指出任何边界/纹理异常，仍以“无具体
    内容变化”收尾。新标准没有把这组证据接到 Tampered。
  - AS39549_0：模型写“高响应覆盖整个图像、高可靠性”，但
    `suspicious_regions=[]`，没有指出具体边界；标签保住主要来自旧的
    高分+高可靠性路径，不是新标准。
  - EB002 edit：模型明确写鸟形装饰品的色彩/纹理异常，并把 TruFor
    `[500,300,1000,900]` 与 PIM `[345,618,1000,1000]` 的部分重叠作为
    支持；这是唯一较符合新标准的结案。但旧 B 已经判对，且旧 bbox
    IoU 0.955 高于新 bbox 0.341；新规则带来额外 PIM 和更低定位。
    该图 TruFor 带模型 bbox，改变了高响应裁切，因此上表“高响应区/
    编辑 mask IoU”的 B5 均值不能与旧 B 当作同一裁切对比。
  - EB003 edit：高响应区包含猴子身体和右下 watermark；模型只写
    “异常响应、无具体内容变化”，没有把猴子身体当作另一个内容热区
    单独判断，最终全维 Uncertain。新规则的“其他未解释热区单独判断”
    没有生效。
  - EB003 orig：模型明确把高响应限定到 `Imagen` 水印/背景，局部
    Not tampered，理由与局部证据相符；但整图仍被 probe 低分带走，
    总体 Real 错。这是局部 scoping 的成功、整图来源的失败。
  - 39406_0 与 39549 auth：前者把废墟/背景高响应说成无内容变化，
    与高响应区只覆盖少量编辑 mask 的事实大体一致，但没有改对；
    后者在 TruFor 低分（0.153）时应支持 Not tampered，却称可靠性低
    而 Uncertain，属于过度保守，理由与低分证据不一致。

**结论**

- 新局部结案标准没有带来净收益，B5 在 10 图上整图/局部/总体为
  **6/6/6**，低于旧 B 的 7/8/9；编辑局部 4/5→2/5，编辑未定位 1/5→4/5，
  IoU 0.545/0.681→0.068/0.342。唯一明确收益是 EB003 orig 的未编辑局部
  误报 1→0，但代价是 39549 auth 与 EB003 edit 的局部/总体错误，以及
  EB003 orig 的总体改错；不能称为净提升。
- 规则只在 EB002 edit 上被明确使用（色彩/纹理 + TruFor/PIM 重叠），
  但该图旧 B 已经判对，且新 bbox 定位更差、多一次 PIM；在 39457_0、
  EB003 edit、39406_0 这三张最需要“高响应→具体内容异常”的图上，
  模型仍停在“无具体内容变化”或水印/背景解释，没有按新标准把
  高响应、原图异常和同区可靠性接起来。
- 判断：该提示词版本不应采纳为默认深判规则，也不能据此开展 SFT。
  若继续，应把“边界/纹理标准是否算具体内容证据”写成更强的单句
  约束，并单独验证水印/背景热区与内容热区的分离；本轮跑完 10 图即停，
  不扩大评测、不合并主线、不转 final_v2。

**产物与验证**

- 分支 `b5-close-rule`，commit `90fed0e`；worktree
  `/root/autodl-tmp/innovation_project_b5`。B5 代码未合并到主线，
  主线仍保留 B_v3 运行时。
- 样本：`sft_data/deep_eval24_20261202/B5_samples.json`；运行：
  `.../B5/{records.json,run_meta.json,traces/,failures.json}`（10 条，
  0 failures）；对照：`.../comparison_B5/{per_image.csv,summary.json,
  report.md}`；脚本 `scripts/analyze_b5_closing_rule.py`；测试
  `tests/test_b5_closing_rule.py`。结果已同步到主工作树同名路径。
- 轨迹（相对 `sft_data/deep_eval24_20261202/B5/traces/`；同在主工作树）：
```text
forensic_sft_session_20261202_214759_39406.json
forensic_sft_session_20261202_214923_39406_0.json
forensic_sft_session_20261202_215103_39457.json
forensic_sft_session_20261202_215226_39457_0.json
forensic_sft_session_20261202_215316_39549.json
forensic_sft_session_20261202_215437_39549_0.json
forensic_sft_session_20261202_215653_eb_gen_002_bird__original.json
forensic_sft_session_20261202_215840_eb_gen_002_bird__edited.json
forensic_sft_session_20261202_220007_eb_gen_003_monkey__original.json
forensic_sft_session_20261202_220106_eb_gen_003_monkey__edited.json
```
- worktree 全量 `pytest -q`：**1736 passed, 4 skipped**
  （全量测试所需只读数据集/归档用临时 symlink，未提交）。
- 边界：10 图、单次 greedy、旧 B 结果复用（同模型/同配置但不同运行
  时段）；“引用区/可靠性/边界词”是自动/人工混合审计，不是语义等价；
  高响应区/编辑 mask IoU 是离线指标，mask 未进入对话/训练。未训练、
  未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对完整留出集。

### 14.54 2026-12-02 深判 Not tampered 强热区结案复核（12 图）

**目标与配置**

- 从 commit `489803c9` 的旧 B 建立独立 worktree
  `/root/autodl-tmp/innovation_project_b6`（分支 `b6-not-tampered-review`）；
  只改 `state_machine/controller.py` 的深判 LAST CHECK 分支。
- 触发条件：候选 `local_manipulation=Not tampered`、TruFor 图级分数
  `>=0.90`、主要热区高响应像素平均可靠性 `>=0.80`。两个阈值是本轮固定
  实验值；局部 `Uncertain` 不触发，其他结案规则不变。每个会话最多触发一次。
- 触发时只发一次澄清：把实际热区归一化位置和高响应像素平均可靠性告诉
  模型，要求指出原图中能解释该热区的可见线索；水印、自然边缘或压缩只能
  解释部分响应时，单独判断剩余区域；证据支持局部编辑可结案，PIM 能解决
  具体剩余疑点时可调用，证据不足则保留 `Uncertain`。控制器不指定工具或
  标签。
- 工具池、证据包、专家阈值、PIM 选择规则、旧 B 提示词、FIRST LOOK=false、
  LAST CHECK=true、`aligned_pim` 均不变。12 图：§14.51 的 5 对 10 图，
  加旧 B 判成 `Not tampered` 的 Columbia 两张编辑图
  `canong3_kodakdcs330_sub_01`、`nikond70_canonxt_sub_04`。旧 B 直接复用。
  运行 22:14:20–22:27:40，12/12，0 failures。

**代码 diff**

完整 diff 用
`git -C /root/autodl-tmp/innovation_project_b6 diff 489803c9 c078008 --
state_machine/controller.py` 复查。新增 `_trufor_hotspot_summary()`：把
已有 anomaly/confidence map 对齐到原图，按与渲染器相同的“全部高响应
bbox + 5% 扩边，微量响应则峰值上下文”选热区，统计热区内
`map>=0.5` 的像素数、平均可靠性和低可靠比例，不调用专家、不新建测量。
LAST CHECK 中的触发条件为：

```python
if (HALTING_POLICY == "v3" and accepted
        and self._last_check and self._request_mode == "deep"
        and not not_tampered_review_sent
        and (candidate_verdict or {}).get("local_manipulation") == "Not tampered"
        and model_turn_count < MAX_MODEL_TURNS
        and expert_call_count < MAX_EXPERT_CALLS):
    # TruFor raw_metric >= 0.90; hotspot high-response confidence mean >= 0.80
    ...
    note = (
        "[System: LAST CHECK（深判 Not tampered 高响应复核）："
        "TruFor 在这处内容区域给出了强异常响应，且同一区域可靠性较高。"
        f"热区位置（原图归一化 [ymin, xmin, ymax, xmax]）={region}；"
        f"高响应像素平均可靠性={mean:.3f}。"
        "你准备判定局部无编辑。请指出原图中哪一处可见线索能解释这块热区。"
        "若水印、自然边缘或压缩只能解释部分响应，请单独判断剩余区域。"
        "现有证据支持局部编辑时可以结案。PIM 能解决具体剩余疑点时可以调用。"
        "证据仍不足时说明缺口并保留 Uncertain。")
```

- 触发记录写入 `last_check_checks`，kind 为
  `not_tampered_high_response_review`，含 `trufor_score`、热区 bbox、
  `high_response_pixels`、`high_response_confidence_mean`、
  `high_response_low_confidence_fraction`、`region_source`、`after_check`。
  模型调用工具时沿用现有审计更新为 `called`，否则在会话结束时标为
  `concluded_without_new_measurement`。
- 新增 `tests/test_not_tampered_high_response.py`：验证强热区触发一次、
  低分/低可靠性/局部 Uncertain 不触发、LAST CHECK 关闭不触发，以及热区
  可靠性计算。

**汇总（12 图）**

| 指标 | 旧 B | B6 |
|---|---:|---:|
| 整图正确 | 9/12 | 9/12 |
| 局部正确 | 8/12 | 7/12 |
| 总体正确 | 9/12 | 9/12 |
| 整图弃权 | 0 | 0 |
| 局部弃权 | 0 | 2 |
| 总体弃权 | 0 | 0 |
| 编辑局部正确 | 4/7 | 4/7 |
| 未编辑局部正确 | 4/5 | 3/5 |
| 未编辑局部误报 | 1/5 | 1/5 |
| 编辑未定位 | 3/7 | 3/7 |
| 编辑 IoU 全部/有框 | 0.389/0.681 | 0.389/0.681 |
| 平均调用 | 2.0 | 2.083 |
| 平均耗时(s) | 67.4 | 66.7 |
| PIM 调用 | 0/12 | 1/12 |

- 触发 **2/12**：AS39406_0、COL canong3；两次触发后均为
  **维持 Not tampered**，改为 Tampered 0 张、改为 Uncertain 0 张；
  触发会话新增 PIM 1 次（AS39406_0）。
- 旧 B 判对的 4 张编辑图全部保住：39457_0、39549_0、EB002 edit、
  EB003 edit 均为 `Tampered`；B6 没有损伤这 4 张。
- 局部正确 8→7 的唯一损失是 AS39457 auth（旧 Not→新 Uncertain）；该图
  TruFor 分数 0.28084，**没有触发**本轮复核，属于单次运行波动，不是本检查
  造成的。因此本轮触发子集没有新增正确标签，也没有把任何目标改为 Tampered。

**重点三张与触发原因**

| 样本 | 旧 B（总/整/局） | B6（总/整/局） | 触发 | 触发依据 | 触发后 | 结果分类 |
|---|---|---|---|---|---|---|
| AS 39406_0 | Real/Real/Not | Real/Real/Not | 是 | score 0.9976；热区 `[398,318,945,1000]`；可靠性 0.915 | 调用 PIM（`[473,356,738,663]`） | **维持 Not tampered**，未改对 |
| COL canong3_kodakdcs330_sub_01 | Real/Real/Not | Real/Real/Not | 是 | score 0.9999；热区 `[167,62,933,585]`；可靠性 0.980 | 无新工具，说明后结案 | **维持 Not tampered**，未改对 |
| COL nikond70_canonxt_sub_04 | Real/Real/Not | Real/Real/Uncertain | 否 | score 0.9893 达标，但高响应平均可靠性 **0.650 < 0.80** | — | **转为 Uncertain**，未改对；不是本检查触发 |

- AS39406_0：模型收到热区和 0.915 可靠性后调用 PIM；PIM 高响应
  `[473,356,738,663]` 与 TruFor 部分重叠，模型仍写“废墟/车辆，无具体内容
  添加、删除或替换，可能为压缩/拍摄模糊”，最终维持 `Not tampered`。
  高响应区 `[398,318,945,1000]` 与编辑 mask 的 bbox IoU 0.283、区内 mask
  覆盖率 0.225；模型没有指出可见的内容边界，PIM 也未改变判断。
- COL canong3：热区覆盖整个不规则孔洞，模型写“孔洞边缘毛边和阴影符合
  相机拍摄”，用自然边缘/压缩解释整块响应，未指出其他内容热区，未调用
  PIM，维持 `Not tampered`。图像上该孔洞是明显的不规则拼接边界；模型的
  解释与图像证据不符，本轮没有把该编辑改对。
- COL canonxt：TruFor 图级分数 0.9893 达标，但高响应像素平均可靠性
  0.650，被固定阈值 0.80 挡在复核之外；模型自行把局部从 Not 改成
  Uncertain，仍不是 Tampered。该图的高分/低可靠组合说明当前触发门槛
  会漏掉一部分明显拼接候选。

**逐图对照**

| 样本 | 真值（整/局） | 旧 B（总/整/局） | B6（总/整/局） | 触发 | 旧/新调用 | bbox/IoU |
|---|---|---|---|---|---|---|
| AS 39406 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否 | p→t / p→t | —/— |
| AS 39406_0 | Real/Tampered | Real/Real/Not | Real/Real/Not | 是 | p→t / p→t→pim | —/0.000 |
| AS 39457 auth | Real/Not | Real/Real/Not | Real/Real/Uncertain | 否 | p→t / p→t | —/— |
| AS 39457_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Tam | 否 | p→t / p→t | [7,4,1000,812]/0.802 |
| AS 39549 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否 | p→t / p→t | —/— |
| AS 39549_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Tam | 否 | p→t / p→t | [0,309,1000,1000]/0.828 |
| EB 002 orig | AI/Not | Fake/AI/Not | Fake/AI/Not | 否 | p→t / p→t | —/— |
| EB 002 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Tam | 否 | p→t / p→t | [247,573,1000,1000]/0.955 |
| EB 003 orig | AI/Not | Fake/Real/Tam | Fake/Real/Tam | 否 | p→t / p→t | —/— |
| EB 003 edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Tam | 否 | p→t / p→t | [690,336,1000,1000]/0.138 |
| COL kodakdcs330 sub01 | Real/Tampered | Real/Real/Not | Real/Real/Not | 是 | p→t / p→t | —/0.000 |
| COL canonxt sub04 | Real/Tampered | Real/Real/Not | Real/Real/Uncertain | 否 | p→t / p→t | —/0.000 |

- 未编辑图：EB003 orig 仍是唯一局部误报（`Tampered`，未触发，因为候选
  不是 Not）；AS39457 auth 新增局部弃权；其余 39406 auth、39549 auth、
  EB002 orig 维持 Not tampered。未编辑局部正确 4/5→3/5，误报 1/5→1/5，
  没有新增误报，也没有把任何未编辑图改成 Tampered。
- 定位：B6 与旧 B 相同，编辑 bbox 仍只有 39457_0、39549_0、EB002 edit、
  EB003 edit 四个；Columbia 与 39406_0 无框；编辑未定位 3/7，
  IoU 全部/有框 0.389/0.681。触发器不生成新 bbox。
- 调用：平均 2.0→2.083，新增的 1 次是 39406_0 的 PIM；没有新增 TruFor
  调用或重复测量。平均耗时 67.4→66.7 s，差异在缓存/生成波动范围内。

**结论**

- 复核触发器按设计命中 2/12（39406_0、canong3），并在 39406_0 上让模型
  真实调用了一次 PIM；但两次触发后都**维持 Not tampered**，没有一张目标
  改为 Tampered，也没有转为 Uncertain。canonxt 因高响应平均可靠性 0.650
  低于 0.80 未触发，后来自行变 Uncertain，仍不是正确局部标签。
- 因此本轮没有把 39406_0 或两张 Columbia 中任何一张真正改对；触发器的
  主要可测效果是 39406_0 多一次 PIM 调用，标签和定位不变。旧 B 的 4 张
  正确编辑图全部保住，未编辑误报也未增加，但 39457 auth 出现一次
  非触发导致的局部弃权；总体/整图 9/9 不变。
- 结论：不应把该复核作为默认深判规则，也不据此开展 SFT。若继续，需重新
  检查 0.80 可靠性门槛（canonxt 被排除）和“自然边缘解释整个孔洞”的
  提示/证据呈现；本轮跑完 12 图即停，不扩大评测、不转 final_v2。

**产物与验证**

- 分支 `b6-not-tampered-review`，commit `c078008`；worktree
  `/root/autodl-tmp/innovation_project_b6`。B6 代码未合并到主线，
  主线仍保留 B_v3 运行时。
- 样本：`sft_data/deep_eval24_20261202/B6_samples.json`；运行：
  `.../B6/{records.json,run_meta.json,traces/,failures.json}`（12 条，
  0 failures）；对照：`.../comparison_B6/{per_image.csv,summary.json,
  report.md}`；脚本 `scripts/analyze_b6_not_tampered_review.py`；测试
  `tests/test_not_tampered_high_response.py`。结果已同步到主工作树同名路径。
- 轨迹（相对 `sft_data/deep_eval24_20261202/B6/traces/`）：
```text
forensic_sft_session_20261202_221420_39406.json
forensic_sft_session_20261202_221541_39406_0.json
forensic_sft_session_20261202_221712_39457.json
forensic_sft_session_20261202_221801_39457_0.json
forensic_sft_session_20261202_221853_39549.json
forensic_sft_session_20261202_221949_39549_0.json
forensic_sft_session_20261202_222044_eb_gen_002_bird__original.json
forensic_sft_session_20261202_222141_eb_gen_002_bird__edited.json
forensic_sft_session_20261202_222254_eb_gen_003_monkey__original.json
forensic_sft_session_20261202_222426_eb_gen_003_monkey__edited.json
forensic_sft_session_20261202_222537_canong3_kodakdcs330_sub_01__spliced.json
forensic_sft_session_20261202_222649_nikond70_canonxt_sub_04__spliced.json
```
- worktree 全量 `pytest -q`：**1741 passed, 4 skipped**
  （全量测试所需只读数据集/归档用临时 symlink，未提交）。
- 边界：12 图、单次 greedy、旧 B 复用（同模型/同配置但不同运行时段）；
  AS39457 auth 的非触发变化说明单次运行存在标签波动，不能把非触发差异
  全部归因于本检查；高响应可靠性由旧 map/conf 离线计算，mask 只用于离线
  IoU；未训练、未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对
  完整留出集。

### 14.55 2026-12-03 多区域候选投递（新 24 图）

**目标与配置**

- 从 commit `489803c9` 的旧 B 建立两个独立 worktree：
  `/root/autodl-tmp/innovation_project_b7_old`（分支 `b7-old`，旧 B 基线）
  与 `/root/autodl-tmp/innovation_project_b7`（分支 `b7-multi-region`，
  候选版）。主线、B/B_v2/B_v3/B4/B5/B6 产物未改。
- 两臂都从原图开始自主深判，同一 Base Qwen `0c351dd0`、三专家
  `probe,trufor,pim`、同一 cache、FIRST LOOK=false、LAST CHECK=true、
  `aligned_pim`；工具选择、专家阈值和结案策略沿用旧 B。mask 只用于离线
  评分，不进入对话/训练。
- oldB 运行 23:06:04–23:34:34，24/24，0 failures；candidateB 运行
  23:34:49–23:58:18，24/24，0 failures。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/candidate_regions.py` | 新增候选提取：把已有 map 对齐到原图，取 `map>=0.5` 的连通区域；`rank_score = mean_response * sqrt(area_fraction)`；两专家同时返回时按 mask IoU>=0.20 贪心配对（每个候选最多一次），合并区取并集、rank 取两者较高值，保留独有区域；按 rank 排序取前 3。 |
| `state_machine/controller.py` | 在每个局部专家返回后，从 `measured_sources` 中已返回的 TruFor/PIM `delivered_maps()` 计算候选并写入当前 evidence token 的 `candidate_regions`；不新增专家调用，不改变工具选择/结案。 |
| `state_machine/evidence_tokenizer.py` | 模型可见包加入 `candidate_regions`：编号、原图归一化 bbox、`sources`、`rank_score`、`mean_response`、`area_fraction`、高响应像素数、可用同区可靠性和 `aligned_evidence`（evidence_id/panel 引用）；附说明“候选是证据引用，不是标签；可引用 candidate_id，接受时可将 bbox 写入 suspicious_regions”。 |
| `experts/pim.py` | 增加只读 `delivered_maps()`（`map` + `conf=None`）；TruFor 已有 `delivered_maps()`。 |
| `utils/evidence_ledger.py` | 把候选的 `rank_score`/`mean_response`/`area_fraction`/`high_response_pixels`/`reliability`/bbox 坐标登记为模型可见数值，避免引用候选数值被判 fabricated。 |
| `scripts/analyze_b7_candidates.py`、`tests/test_candidate_regions.py` | 新增 24 图对照与候选审计；候选合并、单专家、top3、控制器投递和 ledger 登记测试。 |

- 完整 diff：
  `git -C /root/autodl-tmp/innovation_project_b7 diff 489803c9 fbc8d61 --
  state_machine/candidate_regions.py state_machine/controller.py
  state_machine/evidence_tokenizer.py experts/pim.py utils/evidence_ledger.py`
- 旧 B 系统提示、证据包字段（除新增候选列表）、专家阈值、PIM 选择规则和
  其他 LAST CHECK 规则未改；runner/analysis 仅做 worktree ROOT/cache
  路径修正。

**样本清单（新 24 图）**

- 清单：`sft_data/multiregion24_20261202/samples.json`；AutoSplice/
  Columbia/EditBench 各 4 编辑 + 4 未编辑，12 编辑、12 未编辑。
- 这些 ID 不在 §14.48 和 §14.51–14.54 的规则调整/复核集合中；Columbia
  原先 25 张 q95 已全部被早期实验使用，因此本轮 8 张 Columbia 从官方 raw
  TIFF 重新生成 q95，并用官方 edgemask 生成 camera2 mask，放在
  `sft_data/columbia_b7_20261202/`。

| 数据集 | 编辑图 | 未编辑图 | 配对 |
|---|---|---|---|
| AutoSplice | `39436_1`、`39460_1`、`39553_0`、`39576_1` | `39436`、`39460`、`39553`、`39576` | 4 对同源 |
| Columbia | `canong3_canonxt_sub_01/03/05/06__spliced` | `canong3_02_sub_01/03/04/06__authentic` | 官方无同源配对 |
| EditBench | `eb_gen_004_cat`、`005_pig`、`006_cat`、`007_horse` 的 edited | 同 4 个 original | 4 对同源 |

**汇总（24 图）**

| 指标 | oldB | candidateB |
|---|---:|---:|
| 整图正确 | 20/24 | 18/24 |
| 局部正确 | 14/24 | 14/24 |
| 总体正确 | 17/24 | 18/24 |
| 整图弃权 | 2 | 4 |
| 局部弃权 | 5 | 5 |
| 总体弃权 | 4 | 3 |
| 编辑局部正确 | 3/12 | 4/12 |
| 未编辑局部正确 | 11/12 | 10/12 |
| 未编辑局部误报 | 0/12 | 0/12 |
| 编辑未定位 | 9/12 | 8/12 |
| 编辑 IoU 全部/有框 | 0.170/0.679 | 0.163/0.490 |
| 平均调用 | 2.0 | 1.958 |
| 平均耗时(s) | 71.24 | 58.71 |
| PIM 调用 | 1/24 | 1/24 |

- 候选投递：编辑图 **12/12** 都有候选列表；编辑图 top1/top2/top3 命中
  **9/9/9**（阈值 bbox IoU>=0.10）。top1 已覆盖所有 9 个命中，
  c2/c3 没有新增命中；top1 有时是宽/full-frame 候选（如 COL sub05）。
- Qwen 编辑局部检出（Tampered）：candidateB **4/12**（oldB 3/12）；
  总体 Fake **7/12**。候选已命中但 Qwen 局部仍漏检 **5** 张；总体仍漏检
  **4** 张。候选本身没覆盖编辑区 **3** 张。
- 模型明确引用候选编号 **2/24**（编辑图仅 1/12：EB006 edit 的 c1/c2，
  且该图候选未覆盖编辑）；候选 bbox 数字全命中 7/24（编辑图 5/12，宽松
  审计）。大多数候选命中图里，Qwen 仍按原 TruFor 区域/旧理由结案，
  没有按编号采用候选。
- **候选命中但局部漏检（5）**：AS39436_1、AS39576_1、COL sub_06、
  EB004 edit、EB005 edit。
- **候选本身没覆盖编辑区（3）**：AS39460_1、COL sub_03、EB006 edit。
- **PIM 补区（1）**：COL sub_05。oldB 为 PIM→probe、局部/总体 Uncertain；
  candidateB 为 PIM→TruFor，PIM 高响应 bbox `[701,223,928,972]`、
  TruFor `[711,277,917,964]`，PIM 覆盖 TruFor 之外的编辑 mask
  **8.0%**；Qwen 最终 `Fake/Uncertain/Tampered`，bbox `[711,277,917,964]`
  与 candidate c2 相同，局部和总体都改对。这是本轮唯一明确的编辑收益。

**前 3 候选命中（编辑图）**

| 样本 | 候选数 | c1/c2/c3 IoU | top1/2/3 | Qwen 局部 | Qwen 总体 | 引用编号/bbox | 标记 |
|---|---:|---|---|---|---|---|---|
| AS 39436_1 | 1 | 0.946 | 是/是/是 | Not tampered | Real | 否/是 | 候选命中但局部漏检；总体漏检 |
| AS 39460_1 | 3 | 0.035/0.009/0.003 | 否/否/否 | Not tampered | Fake | 否/否 | 候选未覆盖 |
| AS 39553_0 | 3 | 0.644/0.000/0.000 | 是/是/是 | Tampered | Fake | 否/是 | — |
| AS 39576_1 | 2 | 0.659/0.001 | 是/是/是 | Uncertain | Uncertain | 否/否 | 候选命中但局部漏检；总体漏检 |
| COL sub_01 edit | 3 | 0.583/0.000/0.001 | 是/是/是 | Tampered | Fake | 否/是 | — |
| COL sub_03 edit | 3 | 0.000/0.000/0.000 | 否/否/否 | Not tampered | Real | 否/否 | 候选未覆盖 |
| COL sub_05 edit | 3 | 0.299/0.473/0.001 | 是/是/是 | Tampered | Fake | 否/是 | — |
| COL sub_06 edit | 1 | 0.301 | 是/是/是 | Not tampered | Real | 否/否 | 候选命中但局部漏检；总体漏检 |
| EB 004_cat edit | 3 | 0.402/0.075/0.044 | 是/是/是 | Not tampered | Uncertain | 否/否 | 候选命中但局部漏检；总体漏检 |
| EB 005_pig edit | 3 | 0.611/0.000/0.000 | 是/是/是 | Uncertain | Fake | 否/否 | 候选命中但局部漏检 |
| EB 006_cat edit | 3 | 0.000/0.004/0.000 | 否/否/否 | Uncertain | Fake | 是/否 | 候选未覆盖 |
| EB 007_horse edit | 3 | 0.260/0.123/0.000 | 是/是/是 | Tampered | Fake | 否/是 | — |

**逐图（全部 24）**

| 样本 | 真值（整/局） | oldB（总/整/局） | candidateB（总/整/局） | 候选 top1/2/3 | 旧/新调用 | 旧/新耗时(s) |
|---|---|---|---|---|---|---|
| AS 39436_1 | Real/Tampered | Real/Real/Not | Real/Real/Not | 是/是/是 | p→t / p→t | 86.7/79.7 |
| AS 39436 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 54.4/45.5 |
| AS 39460_1 | Real/Tampered | Fake/AI/Not | Fake/AI/Not | 否/否/否 | p→t / p→t | 75.6/70.8 |
| AS 39460 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 57.6/50.5 |
| AS 39553_0 | Real/Tampered | Fake/AI/Tam | Fake/AI/Tam | 是/是/是 | p→t / p→t | 75.6/51.2 |
| AS 39553 auth | Real/Not | Unc/Real/Unc | Unc/Real/Unc | 否/否/否 | p→t / p→t | 75.1/73.3 |
| AS 39576_1 | Real/Tampered | Unc/Unc/Unc | Unc/Unc/Unc | 是/是/是 | p→t / p→t | 109.7/89.8 |
| AS 39576 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 73.3/45.9 |
| COL sub_01 edit | Real/Tampered | Fake/Real/Tam | Fake/Unc/Tam | 是/是/是 | t→p / t | 67.6/34.9 |
| COL sub_03 edit | Real/Tampered | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 56.1/49.1 |
| COL sub_05 edit | Real/Tampered | Unc/Real/Unc | Fake/Unc/Tam | 是/是/是 | pim→p / pim→t | 108.3/52.1 |
| COL sub_06 edit | Real/Tampered | Real/Real/Not | Real/Real/Not | 是/是/是 | p→t / p→t | 56.2/50.1 |
| COL 02_sub_01 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 49.9/43.8 |
| COL 02_sub_03 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 55.6/47.5 |
| COL 02_sub_04 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 56.9/48.7 |
| COL 02_sub_06 auth | Real/Not | Real/Real/Not | Real/Real/Not | 否/否/否 | p→t / p→t | 53.0/47.1 |
| EB 004_cat orig | AI/Not | Fake/AI/Not | Fake/AI/Not | 否/否/否 | p→t / p→t | 67.1/59.4 |
| EB 004_cat edit | AI/Tampered | Unc/Unc/Not | Unc/Unc/Not | 是/是/是 | p→t / p→t | 88.2/80.4 |
| EB 005_pig orig | AI/Not | Fake/AI/Not | Fake/AI/Unc | 否/否/否 | p→t / p→t | 96.1/83.4 |
| EB 005_pig edit | AI/Tampered | Fake/AI/Unc | Fake/AI/Unc | 是/是/是 | p→t / p→t | 85.1/79.5 |
| EB 006_cat orig | AI/Not | Fake/AI/Not | Fake/AI/Not | 否/否/否 | p→t / p→t | 61.7/53.5 |
| EB 006_cat edit | AI/Tampered | Fake/AI/Unc | Fake/AI/Unc | 否/否/否 | p→t / p→t | 58.9/52.9 |
| EB 007_horse orig | AI/Not | Fake/AI/Not | Fake/AI/Not | 否/否/否 | p→t / p→t | 69.7/59.1 |
| EB 007_horse edit | AI/Tampered | Fake/AI/Tam | Fake/AI/Tam | 是/是/是 | p→t / p→t | 71.3/60.8 |

- 表中调用缩写：`p`=probe、`t`=trufor、`pim`=PIM；`COL sub_05 edit`
  oldB 实际是 `pim→probe`，candidateB 是 `pim→trufor`。
- 总体翻转：唯一编辑收益是 COL sub_05（old Uncertain→candidate Fake/Tampered，
  PIM 补区 8.0%）；candidate 没有把其他编辑图的局部标签改对。整图 20→18
  的损失来自 COL sub_01（Real→Uncertain）和 COL sub_05（Real→Uncertain）；
  总体 17→18 的净增来自 COL sub_05，局部总数 14=14 是“编辑 +1、未编辑 -1”
  （EB005 orig 从 Not 变 Uncertain，仍是零误报）。

**结论**

- 候选定位本身有效：编辑图 top1=top2=top3 **9/12**，且 3 张候选未覆盖
  编辑区（AS39460_1、COL sub_03、EB006 edit）。但候选命中后 Qwen 仍局部
  漏检 **5/9**：AS39436_1、AS39576_1、COL sub_06、EB004 edit、EB005 edit；
  模型基本没有按 candidate_id 使用候选（明确引用 2/24，编辑图仅 EB006
  一次且候选未覆盖），多数仍按旧 TruFor 区域和“无具体内容变化”结案。
- 因此“候选更准”没有转化为“编辑检出更高”：编辑局部 3→4（只多 COL
  sub_05，且伴随 PIM 补区），局部总数持平，未编辑误报 0→0 但多 1 张
  真图弃权；整图 20→18，总体 17→18。候选 top1/top2/top3 都是 9，c2/c3
  没有新增命中；top1 还可能是 full-frame 宽候选（COL sub_05）。
- 判断：多区域候选值得保留为诊断/后续 SFT 输入，但当前“只投递编号列表”
  不足以让 Base Qwen 采纳；不应据此宣称编辑检出提升，也不开展 SFT。若继续，
  应把候选编号/bbox 与局部结案提示绑定，并单独验证“候选命中但模型忽略”
  的 5 张；本轮跑完两组 24 图即停，不扩大评测、不转 final_v2。

**产物与验证**

- 分支：`b7-old` commit `bc236b0`（旧 B 基线 + 路径修正）；
  `b7-multi-region` commit `fbc8d61`（候选实现、样本、两臂结果与对照）。
  worktree：`/root/autodl-tmp/innovation_project_b7_old`、
  `/root/autodl-tmp/innovation_project_b7`。
- 样本：`sft_data/multiregion24_20261202/samples.json`；新 Columbia q95/
  mask：`sft_data/columbia_b7_20261202/`。
- 运行：`sft_data/multiregion24_20261202/{oldB,candidateB}/`（各
  records/run_meta/traces/failures，0 failures）；对照：
  `.../comparison/{per_image.csv,summary.json,report.md}`；脚本
  `scripts/analyze_b7_candidates.py`；测试 `tests/test_candidate_regions.py`。
- candidate worktree 全量 `pytest -q`：**1740 passed, 4 skipped**
  （全量测试所需只读数据集/归档用临时 symlink，未提交）。
- 边界：24 图、单次 greedy、两臂同 cache 但不同运行时段；候选命中用
  bbox vs mask bbox IoU>=0.10，top1 宽候选可能高估命中；候选编号引用
  审计是关键词/人工混合，不是语义等价；mask 只在离线评分使用。未训练、
  未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对完整留出集。

### 14.56 2026-12-03 candidate_exclusion A/B（3 编辑 + 2 未编辑）

**目标与配置**

- 从 `main` `a36f24b` 建立独立 worktree
  `/root/autodl-tmp/innovation_project_candidate_ab`，分支
  `exp/candidate-exclusion-ab`；main 未改，不合并。
- 只加 `candidate_exclusion` 开关（默认 `True`）：A 关闭，B 开启。
  两组都保留多区域候选、稳定 ID、其他 LAST CHECK、系统提示、专家阈值、
  PIM 选择、FIRST LOOK=false、LAST CHECK=true、`aligned_pim`。
- 5 图：AutoSplice `39436_1`、Columbia `canong3_canonxt_sub_06`、
  EditBench `eb_gen_004_cat` edited；未编辑对照
  `eb_gen_004_cat` original、`eb_gen_006_cat` original（前一版 B7 的
  TruFor 候选 c1 mean `0.871`/`0.869`，可靠性 `0.852`/`0.868`）。
- A 运行 11:29:16–11:35:43，B 运行 11:35:51–11:42:17；各 5/5、
  0 failures；共用
  `/root/autodl-tmp/innovation_project/sft_data/deep_eval24_20261202/cache`；
  A/B 各自生成模型输出。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/controller.py` | `ForensicStateMachine` 新增 `candidate_exclusion`（默认 True），只在现有逐区域检查条件上加 `self._candidate_exclusion` 门；`review_open = not last_check_checks` 与合并反馈逻辑未改。 |
| `main.py` | `build_pipeline` 透传 `candidate_exclusion`。 |
| `scripts/run_deep_eval7.py` | 新增 `--candidate-exclusion {on,off}`（默认 on），写入 `run_meta`；ROOT 改为 worktree 自身，cache 记绝对路径。 |
| `tests/test_candidate_followups.py` | 新增关闭开关时不触发的回归；原有开启/解释充分/合并反馈测试保留。 |
| `scripts/analyze_candidate_exclusion_ab.py`、`scripts/run_candidate_exclusion_ab_20261203.sh` | 5 图 A/B 运行与逐图审计。 |

**逐图结果**

| 样本 | 真值局部 | A 局部/总体 | B 局部/总体 | A/B 检查 | A/B 调用 |
|---|---|---|---|---|---|
| AS39436_1 | Tampered | Not/Real | Not/Real | coverage_review / coverage_review | p→t→pim / p→t→pim |
| COL canonxt_sub_06 | Tampered | Uncertain/Uncertain | Uncertain/Uncertain | closing_gap,coverage / 同 | p→t / p→t |
| EB004_cat edited | Tampered | Uncertain/Uncertain | Not/Uncertain | closing_gap,coverage / 同 | p→t / p→t |
| EB004_cat original | Not tampered | Not/Fake | Not/Fake | closing_consistency,coverage / 同 | p→t / p→t |
| EB006_cat original | Not tampered | Not/Fake | Not/Fake | closing_consistency,coverage / 同 | p→t / p→t |

- A/B 局部正确 2/5；编辑局部 0/3；未编辑局部正确 2/2；未编辑误报
  0；局部弃权 2/1；总体弃权 2；平均调用 2.2；平均耗时
  77.38/77.14 s。
- 无编辑漏检挽回；无新增局部弃权（B 的 EB004 edited 反而从 Uncertain
  变 Not tampered）；无新增未编辑误报。
- 离线 `posthoc_gap` 4/5：AS c1/c2、EB004 edit c1/c2/c3、EB004 orig c1、
  EB006 orig c1/c2；B 组这些案例均没有 `candidate_exclusion`。
  COL sub_06 的唯一候选为全图 `[0,0,1000,1000]`，按
  `_candidate_is_local` 排除，不属于逐区域候选检查对象。

**触发审计**

- B 组 `candidate_exclusion` **0/5 触发**；`run_meta` 已记录
  `candidate_exclusion=true`，不是开关未生效。四个可触发案例的
  `last_check_checks` 都先被其他 LAST CHECK 占用：
  - AS39436_1：`coverage_review`；
  - EB004 edited：`closing_gap`、`coverage_review`；
  - EB004 original / EB006 original：`closing_consistency`、
    `coverage_review`。
- 这些检查在 turn 2 写入；最终候选结案在模型轮 4–5，`review_open` 已为
  `False`，因此 `controller.py` 的候选块（`review_open` 门，
  `controller.py:1570`/`:1761`）没有运行。单元测试单独触发通过，说明
  问题在真实会话的检查排序/单次名额，不在开关或正则。
- AS39436_1 的 c1 `[359,141,1000,430]` mean `0.947`、可靠性 `0.827`，
  与编辑 mask bbox IoU `0.938`；B 最终仍写“内容自然，无局部编辑痕迹”。
  EB004 edited 的 c1 `[418,529,793,1000]` mean `0.681`、可靠性 `0.423`，
  mask IoU `0.402`；B 最终写“trufor 未发现局部篡改，视觉无异常”。
  两者是“应触发却没触发”的真实错例，归第 6 项；同时说明
  “内容自然/视觉无异常”仍未按区域证据过关，保留第 1 项。
- EB004/EB006 original 的 c1 位于右下角“Imagen”水印，最终解释有原图
  可见依据；B 未触发虽属检查名额问题，但没有造成误报，不应算猜测。
- 本轮 B 组没有实际触发，因此没有“触发后仍凭猜测排除”的可归因样本；
  第 1 项继续待真实触发后的错例验证。B 的 EB004 edited
  `Uncertain→Not tampered` 没有候选复核参与，不能归因于本开关，按运行
  漂移记录。

**结论**

- `candidate_exclusion` 代码回归通过，但在当前“每会话一次合并 LAST
  CHECK”的真实路径中被上游检查挤占，5 图 A/B 无可观测收益；不能据此
  认为第 6 项已在真实会话验收。
- 修复方向应是检查排序/名额（让候选检查与其他检查同轮收集），或把
  候选排除并入同一合并反馈，而不是继续加提示。未改主线、未合并、
  未训练、未转 final_v2。

**产物与验证**

- 分支：`exp/candidate-exclusion-ab`；结果提交 `c16d1c8`（分支最终
  HEAD 见本轮回复）。
- 样本/运行：
  `sft_data/candidate_exclusion_ab_20261203/{samples.json,A_off/,B_on/}`；
  对照：
  `sft_data/candidate_exclusion_ab_20261203/comparison/{per_image.csv,summary.json,report.md,manual_audit.md}`。
- worktree 全量 `pytest -q`：**1761 passed, 4 skipped**；目标
  `tests/test_candidate_followups.py` + `test_candidate_regions.py`：
  **12 passed**；`scripts/regress_b7_followups.py` 全部 PASS。
- 全量测试所需的只读数据集/归档链接仅在工作树临时建立，未提交；
  AutoSplice 图像/掩码只读链接用于运行/离线评分，未进入对话；mask
  仅用于离线 IoU。

### 14.57 2026-12-03 复核后候选提示（3 图）

**目标与背景**

- 修复前对照：`1d64fa24` 的 5 图 A/B 中 `candidate_exclusion` 0/5 触发；
  `coverage_review` / `closing_gap` / `closing_consistency` 已先在 turn 2
  占用同一会话的 LAST CHECK 名额，复核后 TruFor/PIM 返回的新候选没有
  任何提醒。
- 修复原则：保留每会话最多一次独立 LAST CHECK；复核后局部专家返回时，
  把新增/更新的局部候选与核对提示**随证据返回**投递到 token 和一条
  system 提示，不写入 `last_check_checks`。`candidate_exclusion` 开关
  同时控制原结案检查和这条证据提示。
- 提示要求模型在准备判 `local_manipulation=Not tampered` 时，写出同一
  区域原图内容如何解释专家热区，并结合可用可靠性；证据不足可继续补测
  或保留 Uncertain。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/controller.py` | 新增 `_candidate_followup_hint()`：仅在已有 `last_check_checks`、`candidate_exclusion` 开启且候选为新增/更新的局部候选时生成；比较稳定 ID、bbox、sources、mean/area/reliability。候选块把 `candidate_followup_hint` 写入 evidence token、`candidate_followup_hints` 写入最终 verdict/counters；在 text+image 证据投递后追加一条 `复核后候选核对提示`。不新增 `last_check_checks`。 |
| `state_machine/evidence_tokenizer.py` | 模型可见包增加 `candidate_followup_hint`（reason、candidate_ids、candidates、last_check_kinds、instruction）。 |
| `scripts/run_deep_eval7.py` | record 增加 `candidate_followup_hints`。 |
| `tests/test_candidate_followups.py`、`scripts/regress_candidate_followup.py` | 覆盖“先 LAST CHECK 复核、后局部返回候选”：提示随 TruFor 证据送达、候选 ID 入 trace、独立 LAST CHECK 仍只有一条；关闭开关时不提示；helper 只收新增/更新/局部候选。 |

**样本与运行**

- 3 图：AS39436_1（编辑）、EB004_cat edited（编辑）、EB006_cat
  original（未编辑，带 Imagen 水印）。
- A：`candidate_exclusion=off`；B：`on`。同 Base Qwen `0c351dd0`、
  `probe/trufor/pim`、FIRST LOOK=false、LAST CHECK=true、`aligned_pim`、
  同一专家缓存；A 12:24:58–12:29:20，B 12:29:28–12:34:07，各 3/3、
  0 failures；A/B 各自生成模型输出。mask 只用于离线 IoU。

**结果**

| 样本 | 真值局部 | 1d64fa24 局部/总体 | A 局部/总体 | B 局部/总体 | B 提示 | 提示后补测 |
|---|---|---|---|---|---|---|
| AS39436_1 | Tampered | Not/Real | Not/Real | Not/Real | c1→c1,c2 | PIM |
| EB004 edited | Tampered | Uncertain/Uncertain | Uncertain/Uncertain | Not/Fake | c1,c2,c3→c3 | PIM |
| EB006 original | Not tampered | Not/Fake | Uncertain/Fake | Not/Fake | c1,c2 | 无 |

- B 提示送达 **3/3**；提示后局部补测 2/3（AS、EB004 的 PIM）；
  EB006 未补测。
- 局部编辑检出挽回 **0**；A→B 局部改变 2 张：EB004 `Uncertain→Not`，
  EB006 `Uncertain→Not`。改为局部弃权 **0**；新增未编辑局部误报 **0**。
- 总体编辑检出挽回 1 张：EB004 `Uncertain→Fake`（真值 Fake）；但局部仍
  Not，不能算完整编辑检出。新增总体弃权 0。
- 提示送达后仍凭猜测排除 2 张，归第 1 项：
  - AS39436_1：提示 2 次，最终写出最新 c1 bbox `[359,141,1000,430]`、
    可靠性 `0.827`，但解释为“背景区域内容自然”；该候选与编辑 mask
    IoU **0.938**，高响应落在被替换的标牌/警示牌区域。按字符串规则
    c1 算“已解释”，语义上仍是未支持排除；c2 未单独解释。
  - EB004 edited：提示 c1/c2/c3，补测 PIM 后最终只写“视觉无异常；
    trufor/pim 未发现局部篡改”，没有候选 ID、bbox 或同区内容；
    c1 mask IoU **0.402**，c2 mean `0.862`、可靠性 `0.336`，仍未解释。
- EB006 original：c1 写出水印 bbox `[948,854,1000,993]`、mean `0.869`、
  可靠性 `0.868`，有原图可见依据；c2 是同一水印边缘的极小区域，未单独
  说明但无局部误报，不列为猜测。

**检查与产物**

- B 的 `last_check_checks` 仍只有原有检查（AS `coverage_review`；
  EB004 `closing_gap+coverage_review`；EB006
  `closing_consistency+coverage_review`），没有新增独立 LAST CHECK；
  提示字段在 evidence token/最终 verdict 中，候选 ID 已入 trace。
- 分支 `exp/candidate-exclusion-ab`；修复/结果提交 `a1df3e7`。
- 结果：
  `sft_data/candidate_followup_20261203/{samples.json,A_off/,B_on/}`；
  对照：
  `.../comparison/{per_image.csv,summary.json,report.md,manual_audit.md}`。
- 回归：`scripts/regress_candidate_followup.py` 全部 PASS；目标
  `tests/test_candidate_followups.py` + `test_candidate_regions.py`
  **15 passed**；全量测试见本轮回复。未合并 main、未训练、未转 final_v2。

### 14.58 2026-12-03 同区候选证据权衡与工具状态（3 图固定证据重放）

**目标与配置**

- 基线 `e517167e`；固定三张图已经返回的专家测量，只重放最后一次结案，不调用
  任何专家。AS39436_1、EB004_cat edited、EB006_cat original。
- 修改版使用三层变化：候选包保留每个专家自己的热区统计和实际交集；局部结案
  先逐候选判断；控制器生成工具状态，模型只解释影响/跳过原因。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/candidate_regions.py` | 合并候选新增 `per_source.trufor` / `per_source.pim`：各自的 bbox、mean、area、high-response pixels、reliability；PIM reliability 固定 none。新增 `overlap`：实际 mask 交集 bbox、面积、像素、IoU、占各自热区比例、交集内 TruFor 可靠性。排序、合并、稳定 ID 不变。 |
| `state_machine/evidence_tokenizer.py` | 模型可见候选包增加 `per_source`/`overlap`，说明数值来源、PIM 无可靠性、交集可靠性只算交集。 |
| `mllm/message_builder.py` | 新增 CANDIDATE EVIDENCE DECISION：逐候选 `支持编辑/可解释/仍存疑`，引用 candidate_id 与 per-source/overlap；高可靠同区证据优先于“看起来自然”；排除需具体原图结构；低可靠未解释→Uncertain；整图来源独立；工具状态由控制器提供。 |
| `state_machine/controller.py` | 新增 `candidate_assessment_check`（ID+术语的控制器引用审计，不改标签）；新增 `tool_status`（measured/failed/not_called）并写入报告前缀；把 measured 工具被写成“未调用”的矛盾做文本归一化；不增加复核轮次。 |
| `scripts/replay_candidate_decision.py`、`scripts/analyze_candidate_decision_replay.py` | 固定 trace 证据前缀、重建增强候选包、基线/修改版结案重放和逐图对照。 |

**结果**

| 样本 | 真值局部 | e517167e 存储 | 基线重放 | 修改版 | 修改版候选审计 | 工具状态矛盾 |
|---|---|---|---|---|---|---|
| AS39436_1 | Tampered | Not/Real | Uncertain/Real | Uncertain/Real | partial（c1；c2 未逐项） | 无 |
| EB004 edited | Tampered | Not/Fake | Not/Real | **Uncertain/Fake** | pass（c1/c2/c3） | 无 |
| EB006 original | Not tampered | Not/Fake | Not/Fake | **Not/Fake** | pass（c1/c2） | 无 |

- AS：候选 c1 与编辑 mask IoU 0.938；TruFor own mean 0.906/rel 0.827，
  PIM own mean 0.947，overlap IoU 0.810、交集 TruFor rel 0.852。修改版不再判
  Not，但由于“无具体结构可解释该热点”保留 Uncertain，未改判 Tampered；c2
  PIM-only、IoU 0.060，未逐项评估。
- EB004：c1/c2/c3 的 TruFor 可靠性 0.423/0.336/0.412，均低于 0.5；
  c3 PIM overlap IoU 0.383、交集 TruFor rel 0.279。修改版将三者标为仍存疑，
  局部 Uncertain，整体按整图 AI-generated 维持 Fake；PIM 已测量，报告状态正确。
- EB006：c1/c2 位于 Imagen 水印，TruFor own mean 0.869/0.541、可靠性
  0.868/0.873；修改版均标为可解释，局部 Not、整体 Fake；PIM 未调用状态正确。
  但模型解释段没有单独说明为什么跳过 PIM，工具状态的“跳过原因”仍不完整。
- e517167e 的固定证据基线重放有漂移（AS Uncertain、EB004 Not/Real）；因此
  对照表同时保留存储输出和基线重放，不能把基线重放当成唯一历史事实。

**结论**

- EB004 的“局部保留 Uncertain + 整图 AI-generated + 总体 Fake + PIM 已测量”
  达到目标；EB006 的水印解释达到目标；AS 没有把强同区证据误判成 Not，但仍
  保守保留 Uncertain，未 Tampered，且 c2 未逐项评估。第 1 项仍有 AS 漏检；
  第 6 项的工具状态矛盾已消除，候选证据包/引用审计已落地。
- 未增加 LAST CHECK 轮次；重放只做结案，不重跑专家。

**产物与验证**

- 分支：`exp/candidate-exclusion-ab`；修复/结果提交 `a23a03b`（文档提交见本轮回复）。
- 固定案例：`sft_data/candidate_decision_replay_20261203/cases.json`；
  重放：`.../replay/{baseline,modified}.json`；对照：
  `.../comparison/{per_image.json,report.md,manual_audit.md}`。
- 全量 `pytest -q`：**1766 passed, 4 skipped**；目标候选/提示/控制器测试：
  **31 passed**。mask 只用于离线候选 IoU；未合并 main、未训练、未转 final_v2。

### 14.59 2026-12-03 深判证据使用规则修正与固定证据重放（3 图）

**目标与配置**

- 对照 `c7d6e880`；固定 AS39436_1、EB004_cat edited、EB006_cat original
  已返回的专家测量，只重放最后一次结案，不调用任何专家。
- 每轮只使用当时已返回的专家证据：TruFor 轮只有 TruFor 候选；PIM 返回后
  才加入联合候选和实际交集统计。
- 两臂共用同一组证据轮次和固定测量；基线使用 c7d6 正式 prompt + 原候选
  提示；修改版使用当前正式 prompt + 当前候选提示（共享 policy）+ 允许一次
  候选 LAST CHECK / 结案一致性复核。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/candidate_policy.py` | 新增共享 EN/CN policy：PROBE 只回答整图来源；先判局部再合成总体；强同区证据（TruFor mean>=0.5、可靠性>=0.7、PIM 实际重叠）可直接判 Tampered；水印例外优先于强同区规则；场景类别/纹理不算具体反证；局部 Tampered 不改 whole；总体 Fake 可与 whole Real 共存。 |
| `mllm/message_builder.py` | 深判候选决策 guidance 和规则 14 接入同一 EN policy；保留工具状态和逐候选审计要求。 |
| `state_machine/controller.py` | 候选提示和 `candidate_exclusion` LAST CHECK 接入同一 CN policy；新增 `_candidate_policy_gap`（强同区证据或低可靠性且无具体水印/接缝解释时触发一次复核），记录 `policy_reasons`。 |
| `scripts/replay_candidate_decision.py` | 按轮次重建候选（TruFor-only → joint+overlap）；完整历史只丢弃最后 verdict；基线/修改版各自正式提示；修改版重发当前候选提示；候选 LAST CHECK + 结案一致性复核保留 before/after。 |
| `scripts/analyze_candidate_decision_replay.py` | 输出 whole/local/overall、B_on/c7d6 存储、重放、LAST CHECK/一致性复核、候选 timeline、引用证据 ID。 |

**结果**

| 样本 | 真值局部 | B_on 存储 | c7d6 存储 | c7d6 prompt 重放 | 修改版 | 复核 |
|---|---|---|---|---|---|---|
| AS39436_1 | Tampered | Real/Not/Real | Real/Uncertain/Real | Real/Not/Real | **Real/Tampered/Fake** | 未触发（直接采纳） |
| EB004 edited | Tampered | AI-generated/Not/Fake | AI-generated/Uncertain/Fake | AI-generated/Not/Uncertain | **AI-generated/Uncertain/Fake** | 一致性 AI/Uncertain/Uncertain→AI/Uncertain/Fake |
| EB006 original | Not tampered | AI-generated/Not/Fake | AI-generated/Not/Fake | AI-generated/Not/Fake | **AI-generated/Not/Fake** | 未触发（水印例外直接 Not） |

- AS：c1 与编辑 mask IoU 0.938；TruFor own mean 0.906/rel 0.827，PIM own
  mean 0.947，overlap 8461 px、IoU 0.810、交集 TruFor rel 0.852。修改版
  直接判 local Tampered、bbox [359,141,1000,430]、whole Real、overall Fake，
  引用 E-dc4b64b25d/E-5a03641390。
- EB004：c1/c2/c3 的 TruFor 可靠性 0.423/0.336/0.412，均低于 0.5；
  c3 PIM overlap 4665 px、IoU 0.383。修改版保留 local Uncertain，whole
  AI-generated，overall Fake；一致性复核只修正总体，局部保持 Uncertain；
  引用 E-46934d03aa/E-5c873a927a/E-8b9a421e50。
- EB006：c1/c2 位于 Imagen 水印，TruFor own mean 0.869/0.541、可靠性
  0.868/0.873；修改版标为可解释，local Not、whole AI-generated、overall
  Fake，引用 E-1ccb410089/E-41db12739a；PIM 未调用。
- 掩码只用于离线 IoU；EB006 无掩码。未重跑专家，未训练，未合并 main。
- 逐候选 `cX=支持编辑|可解释|仍存疑` 审计本轮为 partial：模型引用了
  candidate_id 和证据 ID，但未逐项写出固定术语；审计未改最终标签。

**结论**

- AS 的强同区证据被采纳为 Tampered，同时 whole 保持 PROBE 的 Real，
  证明局部 Tampered 不会反向改写整图来源；第 1 项继续保留真实错例验证。
- EB004 的弱局部证据保留 Uncertain，整图 AI-generated 推动总体 Fake；
  EB006 用同区水印解释维持局部 Not；三张固定图均达到本轮目标。
- 第 6 项新增共享 policy、逐轮候选时序、当前候选提示/LAST CHECK 和
  结案一致性复核；EB004 的 whole AI + overall Uncertain 由一致性复核
  修正为 overall Fake，且局部标签保持 Uncertain。

**产物与验证**

- 分支：`exp/candidate-exclusion-ab`；修复/结果提交见本轮回复。
- 固定案例：`sft_data/candidate_decision_replay_20261203/cases.json`；
  重放：`sft_data/candidate_decision_replay_20261203_round2/replay/{baseline,modified,run_meta}.json`；
  对照：`.../comparison/{per_image.json,report.md}`。
- 目标候选/提示/控制器测试：**104 passed**；全量 `pytest -q`：
  **1768 passed, 4 skipped**。
- 未合并 main、未训练、未转 final_v2。

### 14.60 2026-12-03 PROBE 表述与水印例外范围修正（正式深判 3 图）

**目标与配置**

- 基线 `89f76a4`；只改两处含义，不做规则去重、检查归属调整或重放重构。
- 1）PROBE 只提供整图 AI 生成证据，高低分都不能判断局部；整图不直接照抄
  分数段；存在具体整图反证或适用性问题时可保留整图 Uncertain；“看起来自然”
  本身不足以推翻 PROBE。2）水印例外只限定到对应候选；只有可见水印的具体
  位置和形状解释该处热区时才排除该候选，其他候选独立判断；强同区正向规则保留。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM；
  FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。
- 从原图开始自主调用；对照 §14.59 固定证据重放。

**实现位置**

| 文件 | 变更 |
|---|---|
| `state_machine/candidate_policy.py` | EN/CN 同步：PROBE 只提供整图证据；不直接照抄分数段；具体整图反证/适用性问题可保留 Uncertain；“看起来自然”本身不足；水印例外只排除对应候选，其他候选独立；强同区正向规则保留。 |
| `mllm/message_builder.py` | 深判候选 guidance 与规则 14 同步同一表述。 |
| `state_machine/controller.py` | 未改检查归属或触发逻辑；候选提示和 LAST CHECK 通过共享 CN policy 自动获得新表述。 |
| `scripts/analyze_candidate_rule_fix.py` | 新增正式深判对照报告：实际调用、引用证据 ID、复核前后、最终定位框、目标达成和差异分类。 |

**结果**

| 样本 | 真值 whole/local | §14.59 重放 | §14.60 正式深判 | 实际调用 | 引用证据 ID | 复核 | 目标 |
|---|---|---|---|---|---|---|---|
| AS39436_1 | Real/Tampered | Real/Tampered/Fake; bbox [359,141,1000,430] | Real/Tampered/Fake; bbox [359,141,1000,430] | probe→trufor→pim | E-c90b724e21、E-dc4b64b25d、E-5a03641390 | closing_consistency/coverage（Real→called trufor） | 达成 |
| EB004 edited | AI-generated/Tampered | AI-generated/Uncertain/Fake | Uncertain/Uncertain/Uncertain | probe→trufor→pim | E-46934d03aa、E-5c873a927a、E-8b9a421e50 | closing_gap/coverage（Uncertain→called trufor） | 未达成 whole/overall |
| EB006 original | AI-generated/Not tampered | AI-generated/Not tampered/Fake | AI-generated/Not tampered/Fake | probe→trufor→pim | E-1ccb410089、E-41db12739a、E-8f74fd78d0 | closing_gap/coverage（Uncertain→called trufor） | 达成 |

- AS：实际取得 TruFor/PIM 同区证据（c1，mask IoU 0.938），判 Tampered、
  bbox [359,141,1000,430]；whole Real、overall Fake。早期
  `closing_consistency`/`coverage_review` 复核后调用 TruFor；最终无额外复核。
  最终 synthesis 仍写“未调用的 pim”，但 PIM 实际已测量；控制器报告前缀正确。
- EB004：local Uncertain 达到目标；whole 从 §14.59 的 AI-generated 降为
  Uncertain，overall 随之为 Uncertain，未达到 AI-generated/Fake。模型把
  “视觉上符合相机拍摄、未见明显 AI 伪影”当作整图反证，违反“看起来自然
  本身不足以推翻 PROBE”。调用顺序与上一轮相同，差异归证据解读/结案，
  不是工具选择。
- EB006：实际调用 PIM；PIM 候选 c1/c3/c4，c1 的 Imagen 水印按候选排除，
  c3/c4 独立判断为无具体内容变化；维持 local Not、whole AI-generated、
  overall Fake。候选术语审计 pass（c1/c3/c4）。

**结论**

- AS 的强同区正向规则在正式深判中生效：实际调用 probe→trufor→pim，
  取得两位局部专家同区证据，判 Tampered 并定位。
- EB006 的水印例外按候选生效：PIM 实际调用后，c1 水印被排除，c3/c4
  仍被独立判断；没有用一个水印清掉全部局部问题。
- EB004 暴露 PROBE 反证口径仍可被“看起来像相机拍摄/无明显 AI 伪影”绕过；
  该差异是证据解读/结案，不是工具选择。第 9 项保留，下一轮需把“具体整图
  反证”限定为具体伪影、测量冲突或具名适用性问题。

**产物与验证**

- 正式深判：`sft_data/candidate_rule_fix_20261203/deep/{traces,records.json,failures.json,run_meta.json}`；
  对照：`sft_data/candidate_rule_fix_20261203/comparison/{per_image.json,report.md}`；
  本地运行日志 `.../deep.log`（`.log` 默认不提交）。
- 目标测试：**104 passed**；全量 `pytest -q`：**1768 passed, 4 skipped**。
- 掩码只用于离线 bbox IoU；未合并 main、未训练、未改检查归属/重放。

### 14.61 2026-12-03 工具状态表述修复与 12 图 main/实验分支对照

**计划**

- 基线 `5b4500fb`；先修 `_normalize_measured_tool_status`：已测量工具被写成
  “未调用的 X 工具”时也要纠正；确实未调用的 X 保留原意。补两个回归。
- 选 12 张未参与规则调整的图：AutoSplice、Columbia、EditBench 各 4 张，
  其中 6 张编辑图、6 张未编辑图；未编辑至少一张带可见水印。
- 用同一清单比较 main（`a36f24b8`）与修复后的实验分支：Base Qwen、
  non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、LAST CHECK=true、
  aligned_pim、同一专家缓存；两组从原图自主调用深判。掩码只做离线评分。
- 报告整图/局部/总体、局部检出、定位 IoU、未编辑误报、弃权、调用次数；
  逐图说明新增检出/退化来自工具选择、局部证据判断还是结案。
- 按原编号更新 `KNOWN_ISSUES.md`；本轮不改 PROBE 整图判读、不做规则去重/
  游离检查，不合并 main。

**状态**

- [x] 工具状态回归修复（提交 `da4c96d`；已测量 PIM 改正、确实未调用 PIM 保留）
- [x] 12 图清单与 main/实验分支正式深判
- [x] 对照报告、KNOWN_ISSUES 与操作日志

**结果**

| 指标 | main `a36f24b8` | branch `da4c96d` |
|---|---|---|
| 整图正确 | 9/12 | 9/12 |
| 总体正确 | 9/12 | **10/12** |
| 编辑图整图/总体正确 | 4/6、4/6 | 4/6、**6/6** |
| 未编辑图整图/总体正确 | 5/6、5/6 | 5/6、4/6 |
| 编辑图局部 Tampered | 1/6 | **3/6** |
| 编辑图定位 IoU 均值 | 0.259 | **0.438** |
| 未编辑图 local Not | 5/6 | 4/6 |
| 未编辑图 local Tampered 误报 | 0/6 | **1/6** |
| 未编辑图 local Uncertain | 1/6 | 1/6 |
| 未编辑图输出 bbox | 0/6 | 1/6 |
| 总体 Uncertain 弃权 | 0/12 | 1/12 |
| 局部 Uncertain | 2/12 | 3/12 |
| 平均专家调用 | 2.08 | 2.58 |

- 新增编辑局部检出：AS39406_0（main Not→branch Tampered，bbox [422,334,738,676]，
  IoU 0.659）、COL canonxt_sub_04（main Uncertain→branch Tampered，bbox
  [688,48,1000,967]，IoU 0.972）；两者 branch 均调用 PIM。
- 未新增 Tampered 但改为 Uncertain：AS39446_1（Not→Uncertain，whole 仍
  AI-generated）、EB007 edited（Not→Uncertain）；调用均增加 PIM。
- 退化：AS39406 authentic 从 Real/Not/Real 变为 Real/Tampered/Fake，输出
  bbox [145,861,523,1000]，是未编辑图唯一 local Tampered 误报；branch
  调用 PIM。EB013 edited、COL auth 02/05、EB007/EB013 original 标签不变。
- COL canonxt_sub_02 main/branch 均 local Tampered，bbox IoU 0.998；branch
  追加 PROBE 后 whole 从 Uncertain 改为 Real，总体仍 Fake。
- AS39446 authentic main/branch 均 whole AI-generated（PROBE 误报），main
  总体 Fake、branch Uncertain，二者均错；branch 未调用 PIM。
- 差异按图归入工具选择/局部证据判断/结案；完整逐图见
  `sft_data/candidate_12_20261203/comparison/report.md`。

**产物与验证**

- 对照：`sft_data/candidate_12_20261203/comparison/{per_image.json,report.md}`；
  main/branch 记录与 trace：`.../{main,branch}/{records.json,run_meta.json,traces/}`；
  清单：`.../samples.json`。
- 工具状态目标回归 **16 passed**；全量 `pytest -q`：**1770 passed, 4 skipped**。
- 掩码只做离线 IoU；未合并 main、未训练、未改 PROBE 整图判读/规则去重/游离检查。

### 14.62 2026-12-03 同区证据引用核对（39406 原图 / 39406_0 / Columbia sub_02）

**计划**

- 基线 `d09a466`；新增同区证据引用核对：只有模型明确声称
  “TruFor 和 PIM 在同一区域有一致响应并共同支持 Tampered”时才核对。
  单专家仍可独立支持结案；模型分别说明两位专家结果时不触发。
- 用结论中的候选 ID 或定位框找候选，核对两位专家的证据 ID、各自热区
  和实际 mask 交集；两位都已调用、两个证据 ID、PIM 在请求框内有响应
  都不能代替交集。
- 不符时复用现有证据账本的单次纠正机会，指出区域/专家引用错误，请模型
  重新判断；最终标签由模型决定，不新增独立 LAST CHECK。
- 先补代码回归；再用当前 Instruct 模型和原专家缓存复跑三张深判：
  AutoSplice 39406 原图、39406_0 编辑图、Columbia canong3_canonxt_sub_02；
  对照 `d09a466` 的 branch trace。逐图记录核对是否触发、引用、最终标签/框。
- 按原编号更新 `KNOWN_ISSUES.md`；暂不切 Thinking、不合并 main。

**状态**

- [x] 同区引用核对与两个/多个回归
- [x] 三张正式深判
- [x] 对照报告与 KNOWN_ISSUES/操作日志

**结果**

- 代码：`state_machine/controller.py` 新增同区引用核对
  `_same_region_claim_text`/`_same_region_citation_findings`/
  `_same_region_correction`，只在结论明确声称两位专家同区一致并共同支持
  Tampered 时触发；按候选 ID 或完整 bbox 找候选，核对
  `per_source.trufor`/`per_source.pim` 的证据 ID、各自 bbox 和实际
  `overlap`。不符时复用证据账本的单次纠正机会，不新增独立 LAST CHECK。
  回归 5 条（借用别处 PIM 热区、真实交集、双 ID 但无交集、纠正后否定
  表述、单专家独立支持）通过。提交 `c412470`、`aeaec69`。
- AS39406 authentic（真值 Not）：d09a466 为 Real/Tampered/Fake、
  bbox `[145,861,523,1000]`，原文把 PIM 的 `[23,874,473,941]` 说成与
  TruFor c1 重叠并共同支持。本轮核对触发，指出 c1 只有 TruFor
  `E-941550c35a`，PIM 候选热区为 c3 `[51,874,148,928]`
  `E-3428de1e01`，实际 overlap 为空/0；纠正后模型明确“PIM c3 与 c1
  无交集、不能支持 c1”，Tampered 仅由 TruFor c1 支持，最终仍为
  Real/Tampered/Fake、bbox 不变、引用只剩 probe+TruFor。同区表述已修正；
  未编辑图的单专家 Tampered 误报仍在（按本轮规则单专家可独立支持结案）。
  核对 `pass_after_correction`，共 1 次纠正。
- AS39406_0 edited：c1 同时有 TruFor/PIM 来源，实际 mask 交集
  5109 px、IoU 0.692，核对不触发（`pass`）；最终
  Real/Tampered/Fake、bbox `[422,334,738,676]`、mask IoU 0.659，
  与 d09a466 一致。
- Columbia canonxt_sub_02：本轮只调用 TruFor，未调用 PIM，同区核对
  不触发（`pass`）；局部仍为 Tampered、bbox `[511,330,1000,1000]`
  （mask IoU 0.998），单 TruFor 检出未受影响。整图因本会话未测量
  probe，LAST CHECK 要求分项写 Uncertain，最终
  Uncertain/Tampered/Fake；d09a466 为 Real/Tampered/Fake（曾调用
  probe），该差异来自本轮调用选择，不是同区核对改动。
- 对照报告：`sft_data/same_region_check_20261203/comparison/{report.md,per_image.json}`；
  trace：`sft_data/same_region_check_20261203/deep_v2/traces/`。
  全量 `pytest -q` **1775 passed, 4 skipped**。未切 Thinking、未合并 main。

### 14.63 2026-12-03 同区提示措辞 + 24 图固定版本 main/分支对照

**计划**

- 以 `cd669046` 为起点，只改同区引用纠正提示的措辞：把“实际交集为
  零/无实际交集”改为“当前候选证据未确认足够的热区重叠”，保留现有
  触发、判定和一次复核逻辑；补/改回归后提交并固定本实验版本。
- 预先固定 24 张：AutoSplice、Columbia、EditBench 各 4 张编辑 +
  4 张未编辑。按源图排除此前用于调规则或分析错例的样本及其变体，
  重点排除最近三图与 12 图开发回归；Columbia 若现有清单不足，可从
  未用 raw 源图按既有 q95 流程新增。清单在运行前落盘，掩码只离线评分。
- 同一批图比较 main `a36f24b8` 与固定后的实验分支：两组均从原图开始
  自主深判，Base Qwen、non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、
  LAST CHECK=true、aligned_pim、同一专家缓存。
- 汇报整图、局部、总体；重点比较编辑图局部检出、定位 IoU、未编辑图
  局部误报、弃权和实际调用次数。弃权单列、不算检出；逐图列新增检出
  和新增误报，并把差异归因为工具选择、证据解读或结案。
- 按原编号更新 `KNOWN_ISSUES.md`，附样本清单、报告、trace 路径和
  提交号；给出是否值得提 PR 的判断。暂不合入 main。

**状态**

- [x] 措辞修改与回归（`e57af01`，tag `exp-14.63-run`）
- [x] 24 图清单冻结（`94e1fea`，`sft_data/unseen24_20261203/`）
- [x] main / 实验分支深判（各 24/24、0 failures、同 cache）
- [x] 对照报告、KNOWN_ISSUES、操作日志与 PR 判断

**结果**

- 措辞：同区引用纠正提示把“无实际交集/实际 mask 交集为空/0”改为
  “当前候选证据未确认足够的热区重叠”，触发、判定和一次复核逻辑未改；
  目标回归 21 passed（`e57af01`，tag `exp-14.63-run`）。
- 样本：AutoSplice/Columbia/EditBench 各 4 编辑 + 4 未编辑，共 24；
  按源图排除此前规则调整/错例样本及其变体，Columbia 用 8 个无历史引用的
  raw 源图按既有 q95/mask 流程新增。清单在运行前提交（`94e1fea`）：
  `sft_data/unseen24_20261203/{samples.json,selection.md}`。
- 运行：main `a36f24b8` 18:32–19:03，branch `e57af01` 19:03–19:37；
  两臂均 24/24、0 failures，Base Qwen non-thinking、PROBE/TruFor/PIM、
  FIRST LOOK=false、LAST CHECK=true、aligned_pim、同一 cache；掩码仅离线。
- 总览（main→branch）：整图 14/24→18/24；总体 16/24→19/24；
  编辑图局部 Tampered 5/12→7/12；编辑 IoU 0.280→0.377；
  未编辑 local Not 10/12→7/12；未编辑 local Tampered 误报 0/12→1/12；
  未编辑 local Uncertain 2/12→4/12；总体弃权 4/24→1/24；
  局部弃权 8/24→7/24；平均专家调用 2.0→2.46；
  probe/trufor/pim 调用 20/24/4→23/24/12。
- 新增检出 2：AS 72228_0（工具选择+局部证据+结案；bbox IoU 0.422；
  **同区核对 failed**，模型把 TruFor-only c1 与 PIM-only c4 说成重叠，
  纠正后仍未改）和 EB eb_gen_039_sawfish（同调用下证据解读；
  bbox IoU 0.891；同区核对 pass）。减少检出 0。
- 新增误报 1：EB eb_gen_118 original（未编辑；branch 多调 PIM 后把
  PIM-only c4 `[464,386,741,660]` 判 Tampered；同区核对 pass）。
  减少误报 0。
- 回归/代价：EB eb_gen_065 edited 由 main 的 Uncertain 变为 branch 的
  Not tampered，理由是该处“视觉上与材质/阴影一致”，属于未经证据支持的
  自然解释；AS 60527 实际 PIM/TruFor 交集 3400 px、IoU 0.844，但纠正后
  未引用 PIM 证据 ID，同区核对 failed；AS 53315 的 evidence_check 也因
  账本数值归属失败（局部仍 Uncertain）。
- 报告：`sft_data/unseen24_20261203/comparison/{report.md,per_image.json}`；
  trace：`sft_data/unseen24_20261203/{main,branch}/traces/`。
  全量 `pytest -q` **1775 passed, 4 skipped**。
- PR 判断：净收益为正，但存在 1 张 PIM 驱动新增误报、1 张新增检出的
  同区引用纠正失败、1 张编辑图被自然解释降为 Not，且 PIM 调用 4→12、
  平均调用 +0.46。**暂不建议提可合并 PR；可整理为 draft/experimental PR
  供评审，先修 PIM-only 低可靠候选接受与同区核对漏检/ID 缺失，再用同一
  24 图复验。** 当时未合入 main；随后运行时代码和相关回归测试由
  `d6fea6d` 合入 main，实验数据与 trace 留在实验分支。

### 14.64 2026-12-05 快判局部证据判断修正（不改深判）

**计划**

- 从 main `d6fea6d2` 开独立实验分支 `exp/fast-local-evidence`，只改
  `mllm/message_builder.py` 的 fast 模式证据判断；deep、LAST CHECK、
  运行时 controller 不在本轮改动。
- 快判提示明确：部分局部编辑肉眼难辨；局部专家在具体内容区域给出
  有力证据且无同区具体反证时应采纳；证据充分时一位局部专家即可支持
  总体 Fake；可说明异常证据位置，无需先指出改了什么或编辑手法。
- 区分有力证据与孤立热点：TruFor 结合异常图和同区可靠性；PIM 按覆盖
  内容和具体证据判断；可见水印/边缘只排除对应区域；证据不足由模型
  决定补测或 Uncertain；PROBE 只回答整图 AI 生成。保留自主首调、
  单专家结案和“总体标签 + 一句依据”的快判输出。
- 小批对照 main 与修改版，三专家池，FIRST LOOK=false、LAST CHECK=false。
  样本优先取此前局部专家强证据仍漏检的编辑图，另加未编辑高响应真实图
  和 PROBE 单次判对的生成图。逐图记录挽回漏检、误报、弃权、一次调用
  判对和耗时；模型未调局部专家的情况记为首调/补测问题。
- 更新 `KNOWN_ISSUES.md`；暂不合入 main。

**状态**

- [x] 快判提示修改与 prompt 回归
- [x] 12 图 main/修改版对照（三专家、FIRST LOOK/LAST CHECK 关闭、同 cache）
- [x] 对照报告与 KNOWN_ISSUES
- [ ] 提交；暂不合入 main

**结果**

- 修改：`mllm/message_builder.py` 只改 fast 分支：新增
  `FAST_LOCAL_EVIDENCE_GUIDANCE`/`FAST_LOCAL_EVIDENCE_RULE`，并加入
  “输出 Real 前必须有局部专家测量；看起来自然/无明显异常不是例外”。
  deep 分支和 controller 未改；prompt 目标回归 18 passed。
- 样本：12 张（6 编辑强证据漏检、3 未编辑高响应真实图、3 PROBE 单次
  判对生成图）；清单 `sft_data/fast_evidence_ab_20261205/samples.json`。
- 运行：main `d6fea6d` 与 modified `exp/fast-local-evidence`，三专家、
  Base Qwen non-thinking greedy、FIRST LOOK=false、LAST CHECK=false、
  同 cache；两臂 12/12、0 failures。
- 总览（main→modified）：总体正确 7/12→7/12；弃权 0→1；一次调用判对
  6/12→6/12；调用局部专家 1/12→3/12；平均专家调用 1.08→1.17；
  平均耗时 20.46→23.78 s；probe/trufor/pim 12/1/0→10/2/2。
- 编辑强证据漏检：判对 1/6→2/6；挽回 COL `canong3_canonxt_sub_09`
  （main probe-only Real；modified PIM→TruFor Fake，44.02 s）。
  AS 55810/67038/55526、COL `kodakdcs330_sub_01` 仍 probe-only Real，
  四张均未调局部专家，记为首调/补测问题；提示中的 Real 前局部测量
  要求未被模型执行。
- 未编辑高响应真实图：3/3→3/3 判 Real，误报 0；三张均 probe-only，
  高响应控制未被实际调用。
- 生成图 PROBE 单次判对：3/3→2/3；GenImage Midjourney 由 main 的
  probe-only Fake 变为 modified 的 probe→trufor Uncertain（丢失检出，
  证据判读问题）。
- 其他：COL `canonxt_sub_12` main probe→trufor Fake、modified PIM-only
  Fake（一次调用判对）；两臂均无新增误报。
- 报告：`sft_data/fast_evidence_ab_20261205/comparison/{report.md,per_image.json}`；
  trace：`sft_data/fast_evidence_ab_20261205/{main,modified}/traces/`。
- 结论：快判提示只带来 1 张挽回、1 张生成图退化，总体正确不变；
  主要瓶颈是模型在隐藏编辑图上仍以 PROBE 首调并直接结案 Real，
  仅靠 message_builder 提示无法解决，需首调/补测策略或控制器层约束。

### 14.65 2026-12-05 快判充分证据先结案 + 快判状态提示条件化

**计划**

- 以 `0a3da0b1` 为对照，只改快判证据判断：充足证据直接结案放在补测
  规则之前；PROBE 强整图 AI 生成证据且无具体整图反证时直接 Fake；
  局部专家充分编辑证据也可直接 Fake；局部未测/未发现编辑/仍有工具
  不影响已成立的整图 Fake；Real 的局部补测要求只在准备判 Real 时适用。
- `state_machine/controller.py` 的 `_state_note()` 增加请求模式参数；
  快判保留工具状态清单，只在剩余测量可能改变总体结论时提醒补测，去掉
  “局部工具尚未尝试且预算允许就先补测”的无条件措辞。深判、closing_gap
  和现有结案器不改。
- 补快判状态提示回归；从原图跑 GenImage 165_midjourney_100（目标
  PROBE 单调用 Fake）和 Columbia `canonxt_sub_12` 编辑图（目标保留
  PIM 单调用 Fake）。更新 `KNOWN_ISSUES.md`，不扩批、不合入 main。

**状态**

- [x] 快判 prompt 先结案顺序与 Real 条件化
- [x] `_state_note()` 请求模式分支与快判条件化提示
- [x] 快判状态提示回归
- [x] 两图重跑（Midjourney probe-only Fake；COL sub12 PIM-only Fake）
- [x] KNOWN_ISSUES；暂不合入 main

**结果**

- `165_midjourney_100`：probe 单调用 → Fake，37.55 s；对照 `0a3da0b1`
  probe→trufor Uncertain，48.56 s。快判状态提示只列 trufor/pim 未测，
  不要求补测；最终原始输出直接以整图 AI 生成证据判 Fake。
- `canong3_canonxt_sub_12`：pim 单调用 → Fake，45.89 s；对照同为
  PIM 单调用 Fake 24.9 s，单次运行耗时波动，调用顺序和标签保持。
- 回归：快判 prompt/状态提示 33 passed；聚焦 87 passed；全量
  1776 passed, 4 skipped，1 项既有 batch 数据路径检查因 worktree
  未链接 `variants_g7_b1` 归档失败（与改动无关）。
- 报告/轨迹：`sft_data/fast_evidence_fix_20261205/`。

### 14.66 2026-12-05 快判 12 图三版本复跑（只验证，不改代码）

以 `3c5d3fa9` 复跑 §14.64 原 12 图，沿用样本清单、Base Qwen、non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false；复用 main `d6fea6d2` 和上一版 `0a3da0b1`，三版本逐图对照。

结果：总体正确 7/12、7/12、6/12；编辑图判 Fake 1/6、2/6、1/6；未编辑真实图误报 0/3、0/3、1/3；弃权 0、1、2；一次调用判对均 6/12；平均调用 1.08、1.17、1.17；平均耗时 20.46、23.78、28.93 s。

Midjourney 165 恢复 probe-only Fake；COL `canonxt_sub_12` 保留 PIM-only Fake；COL `canonxt_sub_09` 从 PIM→TruFor Fake 退为 PIM-only Uncertain；四张 PROBE-only Real 编辑漏检未挽回，AS 55526 变 Uncertain；AS 52926 authentic 新增 probe→trufor→pim Fake 误报。结论：两项目标样本达成，但 12 图整体退化，暂不扩批、不合入 main。

报告：`sft_data/fast_evidence_ab_20261205/comparison_three/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/fixed_3c5d3fa/traces/`。

### 14.67 2026-12-05 快判“先结案判断、再选动作”门控

以 `4940f598` 为对照，把快判证据返回后的下一轮改为：
先写 `<closing>是/否</closing>` 与一句 `<closing_reason>`，再输出一个动作；
“是”只能直接给 Real/Fake，“否”只能调用一位专家或给 Uncertain。控制器在
成功返回专家证据后的下一轮校验；遗漏或“是+调用”复用格式纠正。首轮仍由
模型自主选工具，最终输出仍是总体标签+一句依据。深判不变。

12 图复跑（main / 3c5d3fa9 / gate）：总体正确 7/12、6/12、7/12；
编辑图判 Fake 1/6、1/6、1/6；未编辑真实图误报 0/3、1/3、0/3；
弃权 0、2、0；一次调用判对 6、6、7；平均调用 1.08、1.17、1.0；
平均耗时 20.46、28.93、27.19 s。Midjourney 165 为 probe 单调用 Fake；
COL sub_12 为 PIM 单调用 Fake，但连续 3 次缺少 closing 块，最终由纠正/
强制路径采纳；COL sub_09 首调 probe，未补调 TruFor；AS 52926 为 probe
单调用 Real，不再误报；四张编辑漏检仍未挽回。

门控 11/12 首轮通过；sub_12 3 次 violation，暴露模型不执行格式纠正的
边界。报告：`sft_data/fast_evidence_ab_20261205/comparison_gate_v4/`；
trace：`sft_data/fast_evidence_ab_20261205/closing_gate_v4/traces/`。

### 14.68 2026-12-05 低 PROBE 单调用 Real 证据检查

以 `e907e807` 为对照，在快判结案门控中加入证据检查：仅在
“closing=是 + Real”、唯一有效测量是 PROBE 低分、局部尚未有效测量时触发。
复用 `_whole_measurement_low`，提示 PROBE 低分不能支持局部无编辑；要求
重新回答能否结案，有局部专家时由模型自选一位补测，无法补测可 Uncertain。
强 PROBE 或强局部 Fake 不受影响；格式纠正入口复用。

12 图（main / e907e80 / low-probe check）：总体正确 7/12、7/12、6/12；
编辑 Fake 1/6、1/6、1/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、2；
一次调用判对 6、7、6；平均调用 1.08、1.00、1.00；平均耗时
20.46、27.19、50.12 s；总耗时 245.6、326.3、601.4 s。

低 PROBE 检查在 8/12 触发（5 编辑漏检 + 3 未编辑真图）；触发后模型
尝试调用 TruFor，但连续缺少 closing 块，调用被格式门控拒绝，实际没有
补测。4 张编辑漏检仍 Real，COL sub_09 变 Uncertain；未编辑 47131 变
Uncertain，AS 52926 仍 Real、未新增误报。Midjourney 仍 probe 单调用 Fake；
COL sub_12 仍 PIM 单调用 Fake 但 3 次 closing violation。

报告：`sft_data/fast_evidence_ab_20261205/comparison_probe_check_v2/`；
trace：`sft_data/fast_evidence_ab_20261205/closing_gate_probe_check_v2/traces/`。

### 14.69 2026-12-05 低 PROBE 检查的调用执行与兜底修复

以 `e2fc04c5` 为对照，修两个问题：(1) 低 PROBE 纠正后缺 `<closing>` 但发出一个
合法可用的局部工具调用时，执行该调用，trace 记为“否（由调用动作确认）”；
明确“是+调用”或多动作仍按原协议拒绝。(2) 正常结案与兜底共用低 PROBE
证据检查；只有 PROBE 低分、无有效局部测量时，兜底也不采纳 Real；无补测或
预算耗尽走 Uncertain，并记录原因。强 PROBE/强局部单次 Fake 不变。

12 图（main / e907e80 / 本版）：总体正确 7/12、7/12、6/12；编辑 Fake
1/6、1/6、0/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、2；一次调用判对
6、7、3；平均调用 1.08、1.00、1.75；平均耗时 20.46、27.19、80.0 s；
总耗时 245.6、326.3、960.0 s。

低 PROBE 检查触发 8/12；缺 closing 的 TruFor 调用实际执行（8 张变为
probe→trufor）。局部返回后模型仍不写 closing，继续被格式拒绝：5 张编辑
漏检中 4 张补测后仍 Real、COL sub_09 变 Uncertain，0 张挽回；COL sub_12
仍 PIM 单调用但最终 Uncertain。3 张未编辑真图补测后仍 Real，无新增误报/
弃权，每张多 1 次专家调用。兜底不再出现仅 PROBE 的 Real；但局部测量存在
后模型仍可判 Real。报告：`sft_data/fast_evidence_ab_20261205/
comparison_probe_check_v3/`；trace：`.../closing_gate_probe_check_v3/traces/`。

### 14.70 2026-12-05 快判门控/账本/结案执行修复

以 `b658ecef` 为对照，修三处：(1) 快判每次专家返回后的下一轮，若只缺
`<closing>` 但有且只有一个合法、可用、未执行的工具调用，就执行并记
“否，由调用动作确认”；“是+调用”、多动作仍拒绝；纠正只给本轮一个示例。
(2) 快判账本按明确工具名/证据 ID 归属；通用“局部编辑/局部篡改”不再
等于 TruFor，PIM-only 通用局部描述放行；明确未调用 TruFor 却引用其分数
仍拦截。(3) 账本纠正只接受结案 verdict；纠正输出需有可解析 verdict 且
证据引用通过，仅返回工具调用记 `correction_incomplete`；低 PROBE 且无
局部有效测量的 Real 在正常结案、账本纠正和兜底统一被拦为 Uncertain。

12 图（main / e907e80 / 本版）：总体正确 7/12、7/12、6/12；编辑 Fake
1/6、1/6、2/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、5；一次调用判对
6、7、3；平均调用 1.08、1.00、2.25；平均耗时 20.46、27.19、73.37 s；
总耗时 245.6、326.3、880.5 s；格式 violation 15 次，format_failure_turns 23。

三条路径：COL sub_09 合法 PIM 补测执行（probe→trufor→pim）并判 Fake；
COL sub_12 账本通过、最终 Fake，但实际调用 pim→trufor→probe 三次，不是
PIM 单次；Midjourney 165 仍 probe 单调用 Fake（20.5 s）。5 张 PROBE-only
编辑漏检中，sub_09 补测后判对，AS 55810/67038、COL kodak_sub_01 补测后
Uncertain，AS 55526 仍 Real；3 张未编辑真图 39406 Real、47131/52926
Uncertain，无新增误报、新增 2 张弃权、每张多 2 次调用。

报告：`sft_data/fast_evidence_ab_20261205/comparison_exec_fix/`；trace：
`sft_data/fast_evidence_ab_20261205/closing_gate_exec_fix/traces/`。

### 14.71 2026-12-05 快判动作语义协议

以 `48ba2e9`（§14.70）为对照，只改快判：删除 `<closing>`/`<closing_reason>`
及门控校验、重试和缺失补救；每轮恰好一个动作，动作本身表达能否结案：
`<call_*>`=证据不足，继续调用一位可用专家；`<verdict>` Real/Fake=可以结案，
report 附一句依据；`<verdict>` Uncertain=证据不足且没有可用补测，report
附一句原因。控制器复用 `Parser.protocol_action`，按实际动作继续调用、
结案或弃权；同轮多动作或无合法动作统一按格式错误处理。保留单专家充分
Fake 直接结案，以及仅 PROBE 低分且无有效局部证据时不采纳 Real（正常
提交、纠正、预算耗尽兜底同一规则）。deep/LAST CHECK 未改。

三诊断样本：COL `canonxt_sub_12` PIM 单调用 Fake，29.51 s，2 模型轮、
0 协议违规；COL `canonxt_sub_09` PROBE 单调用后给 Real，被低 PROBE 规则
改为 Uncertain，0 格式错误，未发起后续调用；GenImage Midjourney 165
PROBE 单调用 Fake，15.33 s，2 模型轮、0 协议违规。

12 图（§14.70 / 本版）：总体正确 6/12、4/12；编辑 Fake 2/6、1/6；未编辑
误报 0/3、0/3；弃权 5、8；一次调用判对 3、4；调用局部专家 9、1；专家
调用总数/平均 27/2.25、12/1.00；平均模型轮数 5.17、2.00；平均耗时
73.37、17.37 s；总耗时 880.5、208.4 s；协议违规均 0，格式失败轮 23、0。

逐图：sub_12 PIM 单调用 Fake；AS 55810/67038/55526、COL sub_09/
kodak_sub_01 均为 PROBE 单调用 Real，被低 PROBE 规则改为 Uncertain；
47131 PROBE 单调用 Uncertain；39406/52926 的 Real 被拦为 Uncertain；
ADM 508、SD15 352、Midjourney 165 均 PROBE 单调用 Fake；无新增误报。

结论：动作协议消除了 closing 格式死循环，调用/耗时大幅下降；但模型在
PROBE 低分后直接给 Real、不再补测，低 PROBE 规则把它改为 Uncertain，
编辑 Fake 1/6、总体 4/12。12 图除 sub_12 首调 PIM 外没有第二次专家调用，
“后续合法调用执行”未在本批模型轨迹中触发，由单测覆盖（PIM→TruFor 执行、
合法单调用、多动作/无动作格式错误）。协议按预期运行，但首调/补测行为
没有改善，不扩批、不合 main。

报告：`sft_data/fast_evidence_ab_20261205/comparison_action_protocol/`；
trace：`sft_data/fast_evidence_ab_20261205/action_protocol_12/traces/`、
`action_protocol_three/traces/`。

### 14.72 2026-12-05 快判固定 Real 复核

以 `32e4232`（§14.71）为基础，把 `fast_real_guard` 与低 PROBE Real 采纳限制
合成一条固定流程，与 FIRST LOOK、LAST CHECK 开关无关：模型提交合法 Real、
当前仅有低 PROBE、没有有效局部测量、仍有可用局部专家和预算时，退回复核
一次；提示明确“PROBE 低分只支持真实拍摄倾向，不能回答局部编辑”，由模型
选择调用一位局部专家，或说明依据后坚持 Real。合法调用实际执行；模型坚持
Real 则采纳，主动 Uncertain 按原协议处理；没有工具/预算或复核轮没有合法
动作时，采纳复核前的合法 Real。同一会话最多复核一次。删除快判正常结案、
账本纠正和预算兜底中把 Real 自动改为 Uncertain 的逻辑；保留每轮一个动作和
强证据单专家 Fake 直接结案。`fast_real_guard` 参数保留但不再控制该流程；
deep/LAST CHECK 未改。

12 图（§14.71 / 本版）：总体正确 4/12、7/12；编辑 Fake 1/6、2/6；未编辑
误报 0/3、0/3；弃权 8、1；一次调用判对 4、4；调用局部专家 1、4；专家调用
总数/平均 12/1.00、15/1.25；平均耗时 17.37、25.27 s；总耗时 208.4、
303.2 s；协议违规/格式失败轮均 0。相对 §14.70（6/12、编辑 2/6、弃权 5、
平均调用 2.25、平均耗时 73.37 s），本版总体 +1、弃权 -4、调用 -1.00、
耗时 -48.10 s，编辑检出与误报持平。

复核在 7/12 触发：4 张编辑坚持 Real（AS 55810/67038/55526、COL
kodak_sub_01），3 张调用 TruFor（COL sub_09 判 Fake；AS 39406/52926
判 Real）。此前仅凭低 PROBE 提交 Real 的 5 张编辑图：实际补测 1/5
（sub_09，probe→trufor，TruFor 0.998），补测后判对 1/5，仍判 Real 4/5。
sub_12 保持 PIM 单调用 Fake（20.62 s，2 轮，未触发复核）；Midjourney 165
保持 PROBE 单调用 Fake（15.25 s，2 轮，未触发复核）；ADM 508、SD15 352
也均 PROBE 单调用 Fake。47131 未触发复核，PROBE 单调用 Uncertain；
39406/52926 复核后补 TruFor 再判 Real，无新增误报。

报告：`sft_data/fast_evidence_ab_20261205/comparison_fixed_real_review/`；
trace：`sft_data/fast_evidence_ab_20261205/fixed_real_review_12/traces/`。

### 14.73 2026-12-05 快判提示对齐与复核轮局部能力校验

以 `87b38b3`（§14.72）为基础，只做提示对齐和复核动作校验。统一
`FAST REAL CLOSING` 与固定 Real 复核提示：PROBE 低分只支持真实拍摄
倾向，不能回答是否存在后续局部编辑；局部编辑可能肉眼难以察觉，画面
看起来自然、找不到明显接缝都不能单独作为排除局部编辑的依据。仅有低
PROBE、尚无有效局部测量且还有可用局部专家和预算时，控制器把 Real 退
回复核一次；模型判断一次局部测量是否可能改变总体结论，若可能则自主
选择 TruFor 或 PIM，若仍坚持 Real 则用一句结合本图和已有证据的理由
结案。删除系统提示中“必须先有局部测量才能输出 Real”的绝对要求；保留
每轮一个动作和单专家证据充分时直接判 Fake。模型坚持 Real、复核轮没有
合法动作、没有工具或预算时沿用 §14.72 的采纳行为；主动 Uncertain 照常
处理。

`_fast_review_action_legal` 改为按能力注册表校验：复核轮的调用必须是
`local_manipulation` 能力、已注册、未测量、未执行失败；误调其他能力
（例如尚未测量的全局专家）按复核轮无合法动作处理，采纳复核前的 Real。
该限制仅作用于固定 Real 复核轮，普通快判轮仍由模型自主选择首调和后续
工具。

定向回归：会话同时提供未测量的全局专家 `npr` 和局部专家；复核轮调用
`npr` 被拒绝、保留原 Real 且不多执行；同一会话结构中调用 `trufor` 正常
执行并记录 `called`。

三个代表案例（§14.72 配置，`fast_real_guard=False`、FIRST LOOK=false、
LAST CHECK=false）：
- COL `canonxt_sub_09`：pim→trufor→Fake，3 模型轮，34.91 s；未触发
  Real 复核，模型自主先调 PIM、再调 TruFor 复核可靠性，最终 Fake。
- COL `canonxt_sub_12`：pim→Fake，2 模型轮，29.37 s；PIM 单次判 Fake。
- GenImage Midjourney 165：probe→Fake，2 模型轮，36.77 s；PROBE 单次
  判 Fake。
三例均判对，协议违规/格式失败轮均为 0。

回归：`tests/test_fast_real_guard.py` 与 prompt 测试 32 passed；相关控制器
套件 106 passed；全量 `pytest -q` 1798 passed, 4 skipped（1 项既有 batch
数据路径检查失败，与本次无关）。报告：`sft_data/fast_evidence_ab_20261205/
prompt_aligned_three/report.md`；trace：同目录 `traces/`。

### 14.74 2026-12-05 固定 Real 复核后四张漏检编辑图复跑

以 `2acd419`（§14.73）复跑 §14.72 仍漏判的 4 张编辑图：AutoSplice 55810、
67038、55526，Columbia `canong3_kodakdcs330_sub_01`。原始 JPEG-q95，Base
Qwen non-thinking、greedy，三专家、同 cache、FIRST LOOK=false、
LAST CHECK=false，从原图开始自主首调、补测和结案。仅复跑与分析，未改代码。

四张全部：首调 probe → 低分 Real → 触发固定 Real 复核 → 复核轮选择
TruFor 并实际执行 → 最终仍 Real。实际调局部专家 4/4，判对 Fake 0/4，
仍判 Real 4/4，弃权 0/4；协议违规/格式失败轮均 0。

| 样本 | TruFor | 高响应 bbox (norm1000) | 高响应在掩码内 | 掩码覆盖 | 高响应区可靠性 | 最终 |
|---|---:|---|---:|---:|---:|---|
| AS 55810 | 0.9873 | (523,332,844,563) | 91.4% | 75.5% | 0.704 | Real |
| AS 67038 | 0.9911 | (359,393,633,530) | 87.6% | 80.9% | 0.800 | Real |
| AS 55526 | 0.9866 | (0,776,312,997) | 58.2% | 98.1% | 0.718 | Real |
| COL kodak_sub_01 | 0.9999 | (199,86,900,560) | 99.5% | 97.8% | 0.980 | Real |

与 §14.72 相比，四张从“复核轮坚持 Real、不调局部专家”变为“复核轮实际
补调 TruFor”，工具选择改善；但模型仍以“画面自然、无明显内容变化、无法
确认具体编辑内容”为由排除高响应。kodak 的异常图几乎等于插入场景形状、
可靠性约 0.98，仍被判 Real。主要问题已从工具选择转为局部证据判读。

下一步建议：暂不加工具选择规则；下一轮做局部证据判读的定向实验，明确
“高 TruFor 分数 + 同区域高可靠性 + 响应落在具体内容区域”可作为支持
Fake 的强证据，“画面自然/无明显接缝/无法命名编辑方法”不能单独排除该
响应。先只在这四张和少量对照上验证，不扩批、不改专家阈值、不启动 SFT。

结果：`sft_data/fast_evidence_ab_20261205/real_review_followup_four/
{records.json,traces/,report.md}`。

### 14.75 2026-12-05 快判局部证据候选提示

以 `b6439b1`（§14.74）为基础，在 `state_machine/controller.py` 的快判
局部证据投递处，随局部专家返回加一条候选提示：引用本次 `candidate_regions`
的 top 候选（候选 ID、bbox、来源、平均响应、同区可靠性、高响应面积），
要求模型下一轮说明热区对应原图什么内容、证据是否支持局部编辑，再按现有
协议只输出一个调用或一个结论。提示同时写明：TruFor 在具体内容区域强异常
且同区可靠性高、没有具体同区反证时，一位专家足以支持总体 Fake；局部编辑
可能肉眼难辨，不必指出改了什么或用何方法；低 PROBE 只支持拍摄来源；
排除强响应必须指出能解释热区位置、形状和覆盖范围的具体结构，“画面自然”
“没看见接缝”或仅猜测阴影/纹理/压缩不足以排除；PIM 按热图与内容判断，
两位局部专家同区响应可作额外支持，证据有歧义时由模型决定补测或 Uncertain。
只改快判投递，不新增结案门控，deep/LAST CHECK 未改。

6 图（4 编辑 + 2 未编辑真图，§14.74 配置）：
| 样本 | 调用 | 最终 | 正确 | 耗时 |
|---|---|---|---|---|
| AS 55810 | probe→trufor | Real | 否 | 51.79 s |
| AS 67038 | probe→trufor | Fake | 是 | 31.51 s |
| AS 55526 | probe→trufor | Real | 否 | 30.19 s |
| COL kodak_sub_01 | probe→trufor | Fake | 是 | 33.79 s |
| AS 39406 | probe→trufor→pim | Real | 是 | 39.93 s |
| AS 52926 | probe→trufor | Real | 是 | 34.10 s |

编辑 4 张：Fake 2/4（67038、kodak_sub_01），仍 Real 2/4（55810、55526），
弃权 0/4。未编辑真图 2 张：Real 2/2，新增误报 0/2。总体正确 4/6；专家
调用总数/平均 13/2.17；总耗时 221.31 s，平均 36.89 s；协议违规/格式失败
轮均 0。

候选与可靠性：55810 c1 `[535,332,703,565]` 响应 0.864/可靠性 0.704 →
Real；67038 c1 `[359,393,637,532]` 0.873/0.800 → Fake；55526 c1
`[0,776,316,1000]` 0.840/0.718 → Real；kodak c1 `[199,86,901,561]`
0.997/0.980 → Fake；39406 c1 `[145,861,523,1000]` 0.733/0.570 → Real；
52926 c1 `[0,953,1000,1000]` 0.851/0.953 → Real。

结论：候选提示挽回 2/4 编辑图（均为高可靠性候选），真图无新增误报；
55810/55526 仍以“自然纹理/边缘、可能是压缩”排除，未给出能解释热区位置、
形状和覆盖范围的具体结构，提示规则尚未稳定执行。67038、kodak 在 TruFor
返回后直接结案；52926 直接结案；39406 额外调 PIM 后结案。

报告：`sft_data/fast_evidence_ab_20261205/local_hint_six/report.md`；
trace：同目录 `traces/`。

### 14.76 2026-12-05 快判 A/B：候选提示（10 对 AutoSplice）

从现有 AutoSplice 数据选 10 对未参与快判调规则的编辑前后图，5 对明显
局部编辑 + 5 对隐蔽局部编辑；每对保留同源 authentic 未编辑图，共 20 张
JPEG-q95。选源排除此前调试样本及变体（55810、67038、55526、39406、
47131、52926、62070、39579、70091、54297、68471、51264、45269、
69776、53969、41234、43680、42724、50949 等）。明显组：41242_1、
42911_1、43821_1、44492_0、62791_0；隐蔽组：52626_1、53560_0、
61270_2、63103_1、67916_2。隐蔽组 prior TruFor 0.9867–0.9996。

A：`b6439b1`（无候选提示）；B：`a5b99fe`（§14.75 候选提示）。Base Qwen
non-thinking、greedy；PROBE/TruFor/PIM；`fast_real_guard=False`，
FIRST LOOK=false，LAST CHECK=false，同 cache；每次一张图，模型自主首调、
补测、结案。

总体：A 正确 14/20、编辑 Fake 6/10、真图误报 2/10、弃权 1/20、首调局部
0/20、实际局部 12/20、调用总数/平均 32/1.60、平均耗时 33.36 s、总耗时
667.3 s；B 正确 17/20、编辑 Fake 9/10、真图误报 2/10、弃权 0/20、首调
局部 0/20、实际局部 12/20、调用总数/平均 34/1.70、平均耗时 29.26 s、
总耗时 585.2 s。协议违规/格式失败轮均 0。

明显组（10 图）：A 正确 8/10、编辑 Fake 4/5、真图误报 1/5、弃权 0、
首调局部 0/5、实际局部编辑/真图 2/5、3/5、调用 15/1.50、平均 31.25 s；
B 正确 9/10、编辑 Fake 5/5、其余同 A、调用 16/1.60、平均 27.96 s。
隐蔽组（10 图）：A 正确 6/10、编辑 Fake 2/5、真图误报 1/5、弃权 1、
首调局部 0/5、实际局部编辑/真图 3/5、4/5、调用 17/1.70、平均 35.48 s；
B 正确 8/10、编辑 Fake 4/5、弃权 0、调用 18/1.80、平均 30.56 s。

挽回：P01 41242（明显，A Real→B Fake）、P07 53560（隐蔽，A Real→B
Fake）、P09 63103（隐蔽，A Uncertain→B Fake）；仍忽略：P10 67916
（隐蔽，A/B 均 Real，B 的 top 候选近全图 `[0,0,984,757]`，可靠性 0.689，
无法落到具体内容）。新增误报：无；两组都存在 P02 42911 authentic
（PROBE 0.9936）和 P08 61270 authentic（PROBE 0.9921）两张真图误报，
均为 PROBE 单调用、候选提示未参与。

B 的强证据结案理由：P01 以候选 c1 覆盖人物/自行车、可靠性 0.853、无原图
结构解释为由判 Fake；P07 以巴士车头变形、可靠性 0.824、无具体反证为由
判 Fake；P09 以鱼肉主体高响应、可靠性 0.942、无具体反证为由判 Fake。
A 对应样本分别以“无法明确指出具体篡改内容”“未明确编辑内容”
“鱼肉区域自然、无法确认”为由判 Real/Uncertain。P10 仍以“近全图复杂
纹理/压缩”排除。B 的 P03/P09 authentic 因可靠性中等额外调 PIM，仍 Real。

结论：候选提示把编辑 Fake 6/10→9/10、总体 14/20→17/20，真图误报不增加；
首调局部在两个组、两组代码下均为 0/20，提示只作用于局部证据返回后的
判读。报告：`sft_data/fast_ab_pairs_20261205/report.md`；trace：同目录
`{A,B}/traces/`；逐图 JSON：`comparison/per_image.json`。

### 14.77 2026-12-05 main 与快判 B 的合并判断

补跑 main `d6fea6d2` 一组，使用 §14.76 同一批 20 张 AutoSplice JPEG-q95
（5 对明显 + 5 对隐蔽及同源 authentic 对照），同上 Base Qwen non-thinking、
PROBE/TruFor/PIM、greedy、同 cache、FIRST LOOK/LAST CHECK=false；B 组
`a5b99fe` 结果直接复用，未重跑 A/B。

main：总体正确 13/20；编辑 Fake 6/10；真图误报 1/10；弃权 2/20；首调局部
0/20；实际局部 1/20；调用 21/1.05；平均 17.48 s；总 349.6 s；协议违规/
格式失败轮 0。明显组：正确 7/10、编辑 Fake 3/5、真图误报 1/5、弃权 0、
实际局部 0/10、调用 10/1.00、平均 17.62 s。隐蔽组：正确 6/10、编辑 Fake
3/5、真图误报 0/5、弃权 2、实际局部 1/10、调用 11/1.10、平均 17.34 s。

B（§14.76）：总体正确 17/20；编辑 Fake 9/10；真图误报 2/10；弃权 0；
首调局部 0/20；实际局部 12/20；调用 34/1.70；平均 29.26 s；总 585.2 s。
明显组：正确 9/10、编辑 Fake 5/5、真图误报 1/5、实际局部 5/10、调用
16/1.60、平均 27.96 s。隐蔽组：正确 8/10、编辑 Fake 4/5、真图误报 1/5、
实际局部 7/10、调用 18/1.80、平均 30.56 s。

B 挽回 P01 41242、P04 44492、P09 63103；P10 67916 仍忽略；新增误报
P08 61270 authentic（main Uncertain → B Fake）。P02 42911 authentic 是
main/B 共有误报。B 比 main 多 13 次调用，主要用在 P01/P04/P09/P10 的
TruFor、以及 P03/P04/P05/P06/P07/P09/P10 真图的复核（P03/P09 各多一次
PIM）；平均耗时增加约 67%。

合并决定（2026-12-05，用户确认）：接受该取舍，将截至 `a5b99fec` 的快判
运行时代码、相关回归测试和 §14.76/§14.77 结论合入 main；评测数据、批量
轨迹和临时分析脚本留在实验分支。已知取舍为总体判对 13/20→17/20、编辑
检出 6/10→9/10、真图误报 1/10→2/10、调用 21→34、平均耗时 17.48→
29.26 s。

两项待解决问题保留：
1. PROBE 高分单次结案会误报真图：61270 原图从 main 的 Uncertain 变成 B
   的 Fake，本案未调用局部专家。
2. 固定 Real 复核提高了局部检出，也增加了真图补测：比 main 多出的 13 次
   调用中，9 次用在真图上（P03/P04/P05/P06/P07/P09/P10 真图复核）。

报告：`sft_data/fast_ab_pairs_20261205/main_vs_B/report.md`；
main/B trace：`sft_data/fast_ab_pairs_20261205/{main,B}/traces/`。

### 14.80 2026-12-06 深判局部证据候选提示 A/B

从 main `de87114` 开 `exp/deep-local-hint`。A 为基线深判流程；B 只在
`state_machine/controller.py` 的深判局部证据投递处增加候选提示：TruFor/
PIM 返回后，把本次 `candidate_regions` top 候选的 ID、bbox、来源、平均
响应、同区可靠性和高响应面积写入系统提示，要求下一轮结合原图说明该热区
是否支持局部编辑；同一返回只提示一次。提示写明 TruFor 强异常 + 同区高
可靠 + 无具体同区反证时一位专家即可支持局部 Tampered、总体 Fake；PIM
按热图和内容判断；两位专家真实同区响应可增强；肉眼难辨时可以如实写报告
并给出专家支持区域，无需编造可见痕迹；整图来源独立判断，低 PROBE 不排除
局部篡改；排除强响应须指出原图中能解释热区位置、形状和范围的具体结构，
仍有具体疑点则由模型补测或判 Uncertain。LAST CHECK、证据引用校验、
candidate_exclusion 和工具选择均未改。

10 对 AutoSplice（5 明显 + 5 隐蔽，同源 authentic 对照，20 张 JPEG-q95），
Base Qwen non-thinking、三专家、同 cache，FIRST LOOK=false、LAST CHECK=true、
candidate_exclusion=on。整图真值均 Real；编辑局部 Tampered/总体 Fake。

总览 A/B：整图 13/20、13/20；编辑局部 Tampered 7/10、9/10；总体 17/20、
17/20；未编辑局部 Tampered 误报 0/10、0/10；弃权 1/20、1/20；定位 IoU
0.487、0.689；调用 45/2.25、46/2.30；平均耗时 74.10、83.13 s；总耗时
1481.96、1662.61 s。

明显组 A/B：整图 6/10、6/10；编辑局部 4/5、5/5；总体 9/10、9/10；
真图误报 0/5、0/5；IoU 0.528、0.761；调用 23/2.30、26/2.60；平均
69.37、90.93 s。隐蔽组 A/B：整图 7/10、7/10；编辑局部 3/5、4/5；
总体 8/10、8/10；真图误报 0/5、0/5；IoU 0.446、0.616；调用 22/2.20、
20/2.00；平均 78.83、75.33 s。

逐图变化：B 挽回 P03 43821（局部 Not→Tampered，IoU 0→0.803）和
P08 61270（局部 Uncertain→Tampered，IoU 0→0.828）；P09 63103 仍漏检
（TruFor mean 0.921/可靠性 0.942，但模型仍以“无可见编辑、无具体反证”
判 Not tampered）；P02 42911 authentic 局部 Not→Uncertain（可靠性 0.393，
低可靠；不是 Tampered 误报）。P04/P05 多调 PIM、P07 少调 PIM，总体标签
不变。整图、总体、弃权、真图局部 Tampered 误报均无变化；调用 +1，平均
耗时 +9.03 s（+12.2%）。

结论：候选提示在不新增真图局部 Tampered 误报的前提下，把编辑局部
Tampered 7/10→9/10、定位 IoU 0.487→0.689；但整图/总体无净提升，P09
的“肉眼无可见变化”判读仍未被提示稳定改变。本轮只做深判小批 A/B，不
合并 main、不改快判、不启动 SFT。

结果：`sft_data/deep_local_hint_20261206/{A,B,comparison,report.md}`。

### 14.81 2026-12-06 深判候选提示合并与 5 图回归

在 `exp/deep-local-hint` 上，以 `44255ab`（§14.80 候选提示）为基础，
把深判局部专家返回后的两条候选提示合成一条。此前同一次 TruFor/PIM
返回可能先后发出「复核后候选核对提示」（含完整候选策略）和「深判局部
证据提示」；本轮深判不再单独发送前者，`_deep_local_evidence_note` 读取
同一次返回的 `candidate_followup_hint`，把复核后新增/更新候选并入同一
条提示。提示保留主要候选的 ID、bbox、来源、平均响应、同区可靠性和高
响应面积；若复核候选与主候选 ID 和 bbox 相同，只写“本次为复核后返回，
主要候选同上”，仅真正新增/更新（ID 或 bbox 不同）的候选追加到同一条，
避免重复候选被读成第二个候选。候选和复核轨迹仍保留在
`deep_local_evidence_hints.followup_candidates` /
`followup_candidate_ids` 与 `candidate_followup_hints`。快判路径、
LAST CHECK 触发条件、证据引用校验和工具选择未改。合并提示保留原则：
局部专家在具体内容区域给出充分证据且无同区反证时可判局部 Tampered、
总体 Fake；肉眼难辨可如实写报告；整图来源独立判断；有具体歧义由模型
决定补测或 Uncertain。

迭代：v1 把完整 `CANDIDATE_EVIDENCE_POLICY_CN` 并入合并提示，P03 43821
edited 局部 Tampered→Uncertain，P09 63103 authentic 局部 Not→Tampered、
总体 Fake（新增真图误报），否决；v2 去掉完整策略但仍重复列出与主候选
相同的 c1，P03 edited 局部 Tampered→Not tampered，否决；v3 对与主候选
相同的复核候选去重，本轮采用。

5 图回归（P03 43821 edited/authentic、P08 61270 edited、P09 63103
edited/authentic；原 JPEG-q95、Base Qwen non-thinking、三专家、同 cache、
FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on）与 §14.80 B
逐图对照：5 张整图/局部/总体标签完全一致，定位 IoU 一致。P03 43821
edited 保住局部 Tampered（TruFor c1 mean 0.887/可靠性 0.659，模型写
“无具体结构能解释该响应”）；P08 61270 edited 保住 Tampered
（0.958/0.894，IoU 0.828）；P09 63103 edited 仍漏检（c1 0.921/0.942，
模型仍以“自然纹理或光照”解释，判 Not tampered、总体 Real）；P03
authentic TruFor 0.2344、P09 authentic 0.3765/可靠性 0.436，均局部
Not tampered、总体 Real，两张原图无新增局部误报。

5 图汇总：整图判对 3/5，编辑局部 Tampered 2/3，总体判对 4/5，未编辑
局部 Tampered 误报 0/2，弃权 0/5，定位 IoU 0.544，调用 10/2.00，总耗时
330.7 s、平均 66.14 s；§14.80 B 同 5 图为 3/5、2/3、4/5、0/2、0/5、
0.544、11/2.20、335.5 s、67.11 s。差异来自 P03 authentic：B 额外调用
PIM（90.65 s），合并版未调用（51.62 s）；P03 edited 本身 62.52→94.51 s，
两者基本抵消。5 条 trace 均为每次局部返回 1 条「深判局部证据提示」、
0 条单独「复核后候选核对提示」；`candidate_followup_hints` 仍各 1 条。
P03/P08 的提示写“复核后返回，主要候选同上”，P09 两张在主候选 c1 后
追加复核新增 c2，仍只有一条提示。

验证：定向 25 passed；深判相关 73 passed；全量 `pytest -q` 1803 passed,
4 skipped，1 项既有 `variants_g7_b1` 归档路径检查失败（worktree 未链接
该数据，与本次无关）。5 图 5/5 完成、0 failures，均 `model_concluded`。

结论：合并后每次局部专家返回只有一条候选提示，候选与复核轨迹仍在；
5 图标签和定位与 §14.80 B 一致，P03/P08 局部检出保住，P09 仍漏检，
两张原图无新增局部误报；调用 -1、总耗时 -4.8 s。本轮停在提示合并与
5 图回归，不合并 main、不改快判、不启动 SFT。

结果：`sft_data/deep_local_hint_20261206/{merged_hint_five_v3,comparison_v3,report.md}`。

### 14.82 2026-12-06 深判候选提示合并后 20 图汇总

以 `1a4ef0fb`（§14.81 最终去重版）为准，复用 `merged_hint_five_v3` 的
5 张（P03 43821 edited/authentic、P08 61270 edited、P09 63103
edited/authentic），补跑 §14.80 剩余 15 张，汇总为完整 20 图。配置同
§14.80：AutoSplice JPEG-q95、Base Qwen non-thinking、三专家同 cache、
FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on；模型自主
首调、补测和结案，掩码仅离线评分。15 张 15/15 完成、0 failures，均
`model_concluded`。对照 A（原深判）和 B（去重前候选提示）。

总览 A/B/v3：整图判对 13/20、13/20、13/20；编辑局部 Tampered
7/10、9/10、**8/10**；总体判对 17/20、17/20、17/20；未编辑局部
Tampered 误报 0/10、0/10、0/10；弃权 1/20、1/20、1/20；定位 IoU
0.487、0.689、**0.637**；调用 45/2.25、46/2.30、45/2.25；总耗时
1482.0、1662.6、1399.5 s；平均 74.10、83.13、69.97 s。

明显组 A/B/v3：整图 6/10、6/10、6/10；编辑局部 4/5、5/5、**4/5**；
总体 9/10、9/10、9/10；真图误报 0/5、0/5、0/5；IoU 0.528、0.761、
**0.655**；调用 23/2.30、26/2.60、23/2.30；平均 69.37、90.93、
67.78 s。隐蔽组 A/B/v3：整图 7/10、7/10、7/10；编辑局部 3/5、4/5、
4/5；总体 8/10、8/10、8/10；真图误报 0/5、0/5、0/5；IoU 0.446、
0.616、0.620；调用 22/2.20、20/2.00、22/2.20；平均 78.83、75.33、
72.16 s。

唯一编辑局部回退是 P02 42911 edited：B `probe→trufor→pim`，局部
Tampered（TruFor c1 mean 0.851/可靠性 0.656，PIM 同区 0.918/0.683），
IoU 0.523；v3 `probe→trufor`，局部 Uncertain，IoU 0。v3 的合并提示在
主候选 c1 后追加了复核新增 c2（bbox `[402, 117, 586, 250]`，mean
0.758/可靠性 0.492），并写“这些候选只是证据引用，不是标签……不要求
两位专家同时响应”；模型随后写“原图内容自然，无可见篡改痕迹”，直接判
局部 Uncertain，没有补调同轮已提示可用的 PIM。B 的单独「复核后候选
核对提示」带有完整候选策略（含“若候选判断是支持编辑，局部标签必须
Tampered，不能因为看不出内容变化而保留 Uncertain”），随后实际调用
PIM，最终 Tampered。这是 9/10→8/10、0.689→0.637 的直接原因。

其他变化不影响编辑检出与真图误报：P02 42911 authentic 局部
Uncertain→Not（TruFor 0.729/可靠性 0.393，未调 PIM，总体仍 Fake）；
P10 67916 authentic 局部 Uncertain→Not（v3 多调 PIM，PIM 0.929 无
可靠性，总体 Real）；P05 62791 edited B 调 PIM、v3 未调，局部仍
Tampered，IoU 0.901→0.896；P06 52626 edited B 未调 PIM、v3 调 PIM，
局部仍 Tampered，IoU 0.461→0.477；P03 43821 authentic B 调 PIM、v3
未调，结论不变；P03/P08 局部 Tampered 保住，P09 63103 仍漏检、IoU 0。

提示计数：20 条 trace 共 25 次局部专家返回；22 次返回出现 1 条「深判
局部证据提示」，0 次出现 2 条及以上，0 条单独「复核后候选核对提示」。
P04 44492 authentic、P05 62791 authentic、P07 53560 authentic 三次
返回没有候选提示：TruFor 分数 0.154/0.123/0.079，`candidate_regions`
为空，无可投递局部候选，不是重复或遗漏。候选与复核轨迹仍保留在
`candidate_followup_hints` 和 `deep_local_evidence_hints`。

结论：合并机械上达到目标（同一次局部返回最多一条候选提示，无单独复核
候选提示，轨迹保留；真图局部 Tampered 误报仍 0/10；整图/总体/弃权
与 A/B 一致），但未保住 B 的 9/10 局部检出和 0.689 IoU，唯一回退为
P02 42911 edited。**不建议按 `1a4ef0fb` 直接合入 main**；若目标是
9/10，需要先修“复核新增第二候选后未补测 PIM”的路径，再复跑 P02 和
5 图回归。若接受 8/10、0.637，v3 成本更低（调用 45 vs B 46，总耗时
1399.5 vs 1662.6 s），但按本轮目标仍建议先修。本轮只补跑和分析，不改
代码、不合并 main、不改快判、不启动 SFT。

结果：`sft_data/deep_local_hint_20261206/{merged_hint_twenty_v3,comparison_twenty_v3}`。

### 14.83 2026-12-06 深判候选提示最终去重版合入 main

用户决定接受最终版比去重前少检出一张的取舍，把 `4a2ca9c8`（§14.82
最终去重版）的深判运行时代码、相关回归测试以及 plan/KNOWN/log 更新
合入最新 origin/main。采用现有去重逻辑：深判每次局部专家返回后，有
候选就投递一条提示；主候选和复核新增候选放在同一条消息里，同一候选
只列一次。沿用现有工具状态提示、模型自主调用、LAST CHECK 和快判逻辑。
评测数据、批量轨迹和临时分析脚本留在 `exp/deep-local-hint`。

合并决定：同批 20 图，最终版相对原深判的编辑局部 Tampered 7/10→8/10
（比去重前 9/10 少检出 42911 编辑图一张），定位 IoU 0.487→0.637
（去重前 0.689），未编辑局部 Tampered 误报均 0/10，总体判对均 17/20；
整图判对均 13/20，弃权均 1/20。调用 45、总耗时 1399.5 s，均低于
去重前的 46 次、1662.6 s。接受“局部 8/10、IoU 0.637”而非去重前的
9/10、0.689。

按原编号保留两条错例：42911 编辑图去重后模型在 PIM 仍可用时选择
局部 Uncertain，总体 Fake；63103 编辑图 TruFor 同区强响应且可靠性高
（mean 0.921/可靠性 0.942），模型仍以自然纹理或光照解释，判局部
Not tampered、总体 Real。

实际合入文件：`state_machine/controller.py`、`tests/test_deep_local_hint.py`、
`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、
`claude_operation_log.md`。未合入 `sft_data/deep_local_hint_20261206/`
和 `scripts/analyze_deep_local_hint_ab.py`。

回归：深判候选提示、候选复核和快判相关 167 passed；全量 `pytest -q`
1804 passed, 4 skipped。合并后停止本轮，不改快判、不启动 SFT。

### 14.84 2026-12-06 五数据集 60 图快判/深判基线

从 main `5278562` 开 `exp/five-dataset-baseline60-20261206`，固定运行时
代码，建立当前主线的跨数据集快判/深判基线。选 60 张 JPEG-q95：GenImage、
MNW、AutoSplice、Columbia、EditBench 各 12 张；GenImage 6 生成（6 个
生成器各 1）+6 Real，MNW 6 生成（4 个生成器）+6 DIV2K Real，三个局部
数据集各 6 对（AutoSplice 6 个官方 test 源 authentic+forged；Columbia
6 spliced+6 authentic，无官方同源配对；EditBench 6 对 holdout 生成底图+
编辑图）。局部数据集按掩码面积取 2 大/2 中/2 小，兼顾明显与隐蔽编辑。
选择扫描此前 main/fast/deep/b7 的样本清单和运行记录，排除源图及其变体：
GenImage 19、MNW 8、AutoSplice 129、Columbia 33、EditBench 21 个源单位。

两批各 30 张，每批各跑一次自主快判和自主深判，共 120 个会话。Base
Qwen3-VL-8B-Instruct non-thinking、greedy；PROBE/TruFor/PIM；全部 60 张
先预取同一份 TruFor/PIM 缓存；两种模式 FIRST LOOK=false，快判
LAST CHECK=false，深判 LAST CHECK=true、candidate_exclusion=on。每次只
输入一张图，真值/配对/掩码仅离线评分。

总览（弃权计入分母）：快判总体 51/60、弃权 3、真图误报 4/24、调用
93/1.55、总耗时 1693.4 s/平均 28.22 s、一次调用判对 32/60；深判总体
45/60、弃权 8、真图误报 5/24、调用 146/2.43、总耗时 5542.6 s/平均
92.38 s、一次调用判对 3/60。分数据集总体（快/深）：GenImage 11/12、
9/12；MNW 11/12、10/12；AutoSplice 7/12、7/12；Columbia 11/12、9/12；
EditBench 11/12、10/12。

深判整图来源 45/60；编辑局部 Tampered 9/18；未编辑局部误报 9/42；定位
IoU 0.367。分数据集局部：GenImage 0/0、局部误报 3/12；MNW 0/0、2/12；
AutoSplice 0/6、1/6、IoU 0；Columbia 5/6、1/6、IoU 0.816；EditBench
4/6、2/6、IoU 0.285。深判补出的局部判断集中在 Columbia 5 张
（IoU 0.957–0.992）和 EditBench edited 4 张（0.142–0.649）；AutoSplice
6 张 edited 全部未判局部 Tampered（44747/67476/63067/55762 为 Uncertain，
41587/51724 为 Not tampered），TruFor 高响应仍被“自然纹理/背景/无可见
变化”解释或最终又写成未测量。局部误报 9 张：3 张生成图、2 张 EditBench
生成底图、4 张 authentic 真图。

快判一次调用判对 32 张：GenImage 6 张生成图、MNW 6 张生成图、
AutoSplice 5 张 edited、Columbia 5 张 edited、EditBench 10 张（045/081/
026/024/110 的 original+edited）；快判真图误报 4 张为 MNW 0857 Real
与 AutoSplice 44747/67476/51724 authentic，AutoSplice 因此总体只有
7/12。

运行问题：第一批深判第 8/30 张 MNW ByteDance_Seedream 触发 CUDA OOM
（需再分配 924 MiB，GPU 31.48 GiB 已用 30.66 GiB）；前 7 条记录已在
`records.jsonl`。仅修改评测运行器：`expandable_segments:True`，每会话后
`gc.collect()`+`torch.cuda.empty_cache()`；续跑后成功，四组均 30/30、
0 failures。初始 OOM 保留在 `batch1/deep/failures_initial.json`。运行时
代码和提示未改。

结论：当前主线基线快判总体 51/60、深判 45/60；快判弃权更少、真图误报
略少、调用和耗时明显更低。深判局部能力在 Columbia 最稳定，EditBench
次之，AutoSplice 0/6 是最大缺口；深判整图来源在 AutoSplice 只有 4/12。
本轮只建立基线，固定调用对照留到下一轮，不据此改运行时。

结果：`sft_data/five_dataset_baseline60_20261206/`（`samples_60.json`、
`selection.md`、`comparison/`、`batch{1,2}/{fast,deep}/`）。

### 14.85 2026-12-06 五数据集 60 图固定三专家对照

在 `exp/five-dataset-baseline60-20261206`、以 `7dc5f54c`（§14.84）为
基础，补做同一批 60 张图的固定三专家对照。固定组由评测脚本执行
PROBE→TruFor→PIM 各一次，把三份真实证据全部投递给同一 Base Qwen，再
分别按快判/深判格式结案；自主快判和自主深判复用 §14.84 结果。模型、
解码、图像、证据包和缓存口径不变；两种模式 FIRST LOOK=false，快判
LAST CHECK=false，深判 LAST CHECK=true、candidate_exclusion=on。两批
各 30 张，每批跑固定快判和固定深判；四组均 30/30、0 failures。固定组
实际调用均为 `probe→trufor→pim`，每张 3 次。

总览（自主→固定）：快判总体 51/60→44/60，弃权 3→2，真图误报
4/24→12/24，调用 93/1.55→180/3.00，总耗时 1693.4→1091.1 s，一次调用
判对 32→0；深判总体 45/60→49/60，弃权 8→0，真图误报 5/24→10/24，调用
146/2.43→180/3.00，总耗时 5542.6→2274.3 s，一次调用判对 3→0。深判
整图来源 45/60→50/60；编辑局部 Tampered 9/18→13/18；未编辑局部误报
9/42→15/42；定位 IoU 0.367→0.478。

快判固定组只挽回 3 张，却新增 10 张错误，36 张自主快判在调用更少时
仍判对；强制三专家证据会把原本单 PROBE 正确的真图/生成图推成错误。
深判固定组挽回 7 张、新增 3 张错误，另有 21 张自主深判少调仍判对；
总体、弃权和整图来源改善，但真图误报和局部误报明显增加。

AutoSplice 6 张编辑图局部 Tampered 从 0/6 提升到 3/6，IoU 从 0 到
0.253：44747（TruFor 0.805/PIM 0.817）、41587（0.660/0.601）在强同区
证据下判 Tampered；55762 也判 Tampered，但热区与掩码 IoU 仅 0.041，
属于标签对、定位错；67476、63067 的 PIM 候选覆盖编辑区（IoU 0.845/
0.963），模型仍以“PIM 无图级分数/可靠性不足、原图自然”保留 Uncertain；
51724 的 TruFor/PIM 热区基本没有覆盖编辑区（IoU 0.002/0.058），局部
Uncertain。PIM 没有独立挽回任何一张 AutoSplice edited：44747/41587 的
TruFor 已同区命中，PIM 只是佐证；67476/63067 的 PIM 强响应被排除；
51724 连 PIM 也没覆盖。固定组的局部提升主要来自 TruFor 同区强证据被
采纳。

固定深判的副作用：GenImage/MNW 生成图局部误报各 3 张，EditBench 生成
底图 5 张；这些图没有局部编辑，固定三专家让模型更容易把生成伪影写成
局部 Tampered。

结论：固定调用不是快判的改进方向（总体 51→44、真图误报 4→12）；对
深判，固定三专家把总体 45→49、局部 9/18→13/18、IoU 0.367→0.478，但
以真图误报 5→10、局部误报 9→15 为代价。下一轮 SFT 最该训练
“固定三专家同区强证据 → 局部 Tampered + 对应候选框”的采纳与定位行为；
同时用负向样本校准 PIM 全图/无可靠性、候选框不覆盖编辑区时不报局部
Tampered。本轮只做固定调用对照和分析，运行时代码沿用 main，不启动 SFT。

结果：`sft_data/five_dataset_baseline60_20261206/{batch{1,2}/fixed_{fast,deep},comparison_fixed/}`。

### 14.86 2026-12-06 五数据集基线结论合入 main

从最新 `origin/main` `5278562` 出发，把
`exp/five-dataset-baseline60-20261206`（`5d8e739`）的 §14.84/§14.85
评测结论合入主线；只更新 `plan.md`、`KNOWN_ISSUES.md`、
`claude_operation_log.md`。评测脚本、样本、逐图记录、批量轨迹和分析
脚本留在实验分支，结果入口保留在
`sft_data/five_dataset_baseline60_20261206/{samples_60.json,selection.md,comparison/,comparison_fixed/,batch{1,2}/{fast,deep,fixed_fast,fixed_deep}/}`。

合并决定：同批 60 图，自主快判 51/60 判对，固定快判 44/60；自主快判
真图误报 4/24，固定快判 12/24，因此主线快判继续采用自主调用。深判
固定三专家的编辑局部 Tampered 更高（13/18 对 9/18），但局部误报也更多
（15/42 对 9/42）；固定组的工具调用由脚本发出，端到端耗时包含的模型
决策轮次与自主组不同，不能直接当作同一调用策略的成本比较。主线深判
继续采用自主调用，固定组保留为行为对照。

KNOWN_ISSUES 按原编号更新第 1、8、11 项，并在第 6 项补记 MNW Real
`0808` 的深判解析缺陷：模型在 `<planning>` 文本中引用字面量
`<verdict>`，随后给出完整的外层 Real `<verdict>`；客户端放行后，控制器
从第一个标签错误匹配，正常轮和强制结案轮都未采纳 Real，最终落成
Uncertain/None。下一轮统一顶层动作解析，并用原始轨迹做回归；沿用现有
预算。本轮只记录该缺陷，解析器留到下一轮修改。

本轮只合入文档，不改运行时代码、不启动 SFT；实验分支与全部结果保留。

### 14.87 2026-12-06 深判裁决顶层解析修复

从 `origin/main` `b53f2b45` 开 `fix/deep-verdict-parse-0808`，修
KNOWN_ISSUES 第 6 项记录的 MNW Real `0808` 深判裁决解析缺陷。根因是
`Parser.parse_verdict` 和 `has_verdict`/`has_call` 直接在原始输出上匹配：
`<planning>` 文本中的字面量 `<verdict>` 先命中，导致后面的完整外层 Real
`<verdict>` 未被解析；`protocol_action` 已先 `strip_prose`，但客户端格式
校验和控制器 `candidate_verdict` 仍走原始匹配。正常轮因此拿不到候选，
强制结案轮也拿到 None，最终落成 Uncertain。

修复集中在 `utils/parser.py`：`strip_prose` 统一移除成对的
`<planning>`/`<reasoning>` 块，并移除未闭合的同类块及其后文本；
`parse_verdict`、`has_verdict`、`has_call` 都改为只检查顶层文本。
`protocol_action`、客户端 `validate_tag_structure` 和控制器正常/强制结案
因此共用同一顶层动作口径。保留同轮多动作拦截、未闭合输出错误处理和
现有预算；未改提示、工具选择或证据逻辑。

回归取 `7dc5f54c` 的 `batch2/deep` 0808 轨迹第 5、6、7 轮原始输出
（trace 中 assistant turns 15/16/18），存为
`tests/fixtures/deep_0808_verdict_rounds.json`。新增
`tests/test_deep_verdict_parse_0808.py`：三轮都解析出外层 Real；正常深判
结案和预算强制结案都采纳 Real；另覆盖 planning 中引用 `<verdict>`/
`<call_*>`、两个真实动作、未闭合 `<reasoning>` 的错误处理。定向
`test_deep_verdict_parse_0808.py`、`test_parser.py`、
`test_single_action_protocol.py` 61 passed；全量 `pytest -q` 1817 passed,
4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失检查失败（worktree 未
链接该数据，与本次无关）。

同时复核 44747、55762、63067 的已有深判轨迹（只记录证据判读，不改）：

| 样本 | 图级 / 局部证据 | 模型结论与理由 | 判读分类 |
|---|---|---|---|
| 44747 edited | probe 0.9604；TruFor 0.9973；c1 mean 0.903/可靠性 0.814 | 局部 Uncertain、总体 Fake；称红熊猫身体为自然纹理/压缩边界 | **已有可信证据被泛化解释排除** |
| 55762 edited | probe 0.9998；TruFor 0.8578；c1 mean 0.854/可靠性 0.546 | 局部 Uncertain、总体 Fake；称材质/纹理差异、可靠性中等 | **专家响应有歧义 + 模型主动判 Uncertain** |
| 63067 edited | probe 0.9419；TruFor 0.2783；c1 0.605/0.551、c2 0.661/0.331、c3 0.610/0.883；PIM c4 mean 0.941/无可靠性/覆盖 45% | 局部 Uncertain、总体 Fake；称 PIM 全图热图、无可靠性、无可见编辑 | **专家响应有歧义 + 模型主动判 Uncertain** |

这些证据判读问题留作后续 SFT/提示任务；本轮只修解析，不重跑 60 图，
不启动 SFT。

### 14.88 2026-12-06 深判顶层动作解析边界补齐

在 `bdcb44d4` 基础上补齐两个边界。第一，裁决 JSON 的内容必须原样保留：
只在顶层识别 `<planning>`、`<reasoning>` 和动作标签；planning/reasoning
中引用的 `<verdict>`、`<call_*>` 不算动作，裁决 JSON 字符串中的标签也不
参与动作识别。例如 `report` 含字面量 `<reasoning>` 或 `<call_probe>` 时，
外层裁决仍正常解析；未闭合的推理块仍按格式错误处理。第二，严格执行每轮
恰好一个动作：同轮两个完整的顶层 `<verdict>` 必须报格式错误，不能采纳
第一条；客户端校验、控制器正常结案、纠错和强制结案共用同一动作识别
结果，保留多个调用和调用加裁决拦截。

实现改为 `utils/parser.py` 的 `_scan_top_level`：扫描器把闭合的
planning/reasoning 块和 verdict JSON 视为不透明区域，只提取顶层
call/verdict；`strip_prose`、`parse_verdict`、`has_verdict`、`has_call`、
`protocol_action` 都基于该扫描结果。新增 `multiple_verdicts` 违规和
`unclosed_output`；`validate_tag_structure` 对多裁决、多调用、
调用加裁决、未闭合输出分别给出格式错误。未改提示、预算和证据规则。

回归：0808 第 5/6/7 轮正常结案和预算强制结案仍采纳外层 Real；
`report` 含 `<reasoning>`/`<call_probe>` 的裁决 JSON 解析成功；同轮两个
顶层裁决在解析器、客户端校验和控制器正常结案中均被拒绝，不采纳第一条。
`test_deep_verdict_parse_0808.py`、`test_parser.py`、
`test_single_action_protocol.py` 65 passed；全量 `pytest -q` 1821 passed,
4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（worktree 未链接
该数据，与本次无关）。本轮只修解析，留在分支，不重跑 60 图、不启动 SFT。

### 14.89 2026-12-06 裁决结束标签与结案校验补齐

在 `6cdb8a61` 基础上修完裁决解析的两个边界。第一，`_scan_top_level`
识别 `</verdict>` 时跟踪 JSON 双引号字符串和反斜杠转义：只有字符串外
的结束标签才关闭裁决块。合法 `report` 含字面量 `</verdict>` 或转义引号
时，完整 JSON 和原始 `report` 都保留，不再提前截断。第二，`parse_verdict`
现在只接受“整轮恰好一个顶层 verdict、且没有顶层 call、没有未闭合输出”
的结论；客户端 `validate_tag_structure`、控制器正常结案、纠错和强制结案
共用这套顶层动作校验。调用加裁决、多裁决、多调用、未闭合输出均不采纳
其中标签，按现有错误/纠正/兜底流程处理。预算、提示和证据规则未改。

回归新增：`report` 含字面量 `</verdict>` 和转义引号时外层 Real 解析成功
且内容原样保留；同轮调用加裁决在正常结案、协议纠错和预算强制结案中都
不能采纳其中的 Real；0808 第 5/6/7 轮正常和强制结案仍采纳外层 Real；
已有双裁决、未闭合输出测试继续通过。定向
`test_deep_verdict_parse_0808.py`、`test_parser.py`、
`test_single_action_protocol.py` 69 passed；全量 `pytest -q` 1825 passed,
4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（worktree 未链接
该数据，与本次无关）。本轮只修解析，留在分支，不重跑 60 图、不启动 SFT。

### 14.90 2026-12-06 裁决解析修复合入 main

从最新 `origin/main` `b53f2b45` 把 `fix/deep-verdict-parse-0808` 的最终
修复 `8e8f179` 合入主线。合入 `utils/parser.py`、0808 原始输出 fixture、
`tests/test_deep_verdict_parse_0808.py`，以及 `plan.md`、
`KNOWN_ISSUES.md` 第 6 项和 `claude_operation_log.md`；完整评测轨迹和
其余实验数据留在实验分支。沿用现有预算、提示和证据规则，不重跑 60 图、
不启动 SFT。

合入后验证：0808 第 5/6/7 轮原始输出都解析外层 Real，正常结案和预算
强制结案均采纳；裁决 JSON 内的字面量 `</verdict>`、转义引号和反斜杠
原样保留；调用加裁决、双裁决和未闭合输出均不能被采纳。定向
`test_deep_verdict_parse_0808.py`、`test_parser.py`、
`test_single_action_protocol.py` 69 passed；全量 `pytest -q` 1826 passed,
4 skipped，0 failures。修复分支保留在 `8e8f179`。

> **回填说明（2026-12-08）**：以下 §14.91–§14.108 从实验分支
> `exp/sft-deep-evidence-20261206`（`e3ab68f6`）回填，保留当时编号和
> T1–T12 引用；这些实验的代码、SFT/LoRA、训练与批量 trace 未合入 main。
> §14.100 是当前 Base；§14.101 之后是未合并的 PROBE 投递/SFT/LoRA 改动。
> main 原 §14.91 合并记录因插入实验历史，重编号为 §14.109。

### 14.91 2026-12-06 深判局部证据 SFT 材料与 dry-run

从 main `cd2e0f20` 开 `exp/sft-deep-evidence-20261206`，准备下一轮深判
LoRA 小试，不启动训练。选 36 条 train-split 真实轨迹，三类各 12：
强证据支持编辑 12、具体同区反证 12、证据仍有歧义 12。来源只取此前的
train split（`sft_candidates_20261127`、`sft_deep_local_20261202` 及其
`coverage_contrast`/`trufor_region`），60 图回归集与此前 validation/test
源图按源图隔离；`isolation.json` 记录与 60 图源键的交集为空。清单记录
来源、已调用专家、区域证据、目标动作和结论。

材料保留原图、真实专家返回和当时投递的证据图；只监督局部专家返回后的
一个 assistant 目标轮。强证据 12 条目标为局部 Tampered/总体 Fake（含
单 TruFor 强异常+高可靠，以及 TruFor/PIM 同区互证）；同区反证 12 条目标
为局部 Not/Uncertain，要求写出具体结构解释热区；歧义 12 条中 8 条目标
为实际 `call_pim`，4 条目标为有理由的 Uncertain。目标轮覆盖判读文字和
实际一个调用或裁决。

dry-run 用 Qwen3VLProcessor + `assistant_spans` 验证：36/36 通过；目标轮
是最后一个 assistant turn，其 span 全部计入 supervised tokens；证据 user
turn 全部存在于输入、未截断；输入 11.6k–15.2k tokens，本批
`max_length=20000`（10k 时全部超长，dry-run 明确拒绝截断，故为这批提高
上下文上限，不改训练代码）。逐图信息在 `candidates.json`、`candidate_list.md`、`isolation.json`、
`dry_run.json`、`dry_run.md`；每类两条图文代表轨迹在
`representatives.md`。

后续方案：沿用已跑通的 attention + MLP LoRA（q/k/v/o + gate/up/down，
rank/alpha 与现有代码一致），用同一版代码、模型和专家池比较 Base 与
LoRA 的自主深判；评价顺序为编辑局部 Tampered 检出、定位 IoU、未编辑图
局部误报，再看补测次数、弃权和格式失败。现有 60 图作为回归，另留独立
新源图验证泛化。训练、评测和 SFT 均未启动。

### 14.92 2026-12-06 深判 SFT 候选修订与审核页

> 本节记录第一次修订；其中关于 PROBE 的整图监督已由 §14.93 取代。

在 `exp/sft-deep-evidence-20261206`、以 `c1b83a2` 的 §14.91 材料为基础
修订，本轮仍不启动训练。三类各 12 条保持不变，但替换、重写和重新标注了
目标轮，并将审核页与图片一并提交。

1. 反证图替换：移除 A2 孔雀图 `genimage__SD14__084_sdv4_00020`，换成
   `autosplice__67006__authentic__q95`。该图是 AutoSplice Authentic 真值、
   train split；真实轨迹的 TruFor 峰值为 0.812，高响应落在眼镜框、镜片边缘、
   眉骨和帽檐阴影，属真实肖像细结构，不是内容替换边界。目标按局部
   Not tampered、整图 Uncertain 修订。`isolation.json` 复核：与 60 图回归
   源键无交集；另与 lora validation、coverage_contrast holdout、
   deep_eval24、multiregion24、five_dataset_screen40、base200 逐一比对均无
   重合；替换图 train split 为 `train`。

2. 目标答复修订：40745 删掉“这是一张局部拼接图”的旧先验；TruFor 请求框
   只落在牌组左上方小片区域，改用 PIM 高响应区把 bbox 改为
   `[91,141,821,961]`，只确认牌组区域 Tampered，空白横牌具体来源和其余
   画面仍不确定。54029 用 PROBE 0.7219 的实际原始分说明整图 Uncertain，
   不再写“没有独立整图来源支撑”，改为“PROBE 未校准/不定位，局部编辑可能
   抬升该分数”。同类问题一并修正：强证据中高 PROBE 的整图结论统一写成
   未校准整图判别分的适用性疑点；反证条目把高响应落到具体结构（眼镜框、
   百叶窗阴影、瀑布/岩石边缘、球体高光、衣物褶皱等）；70684 的全局峰值
   在画面右缘而非熊身，55107 改为玩具熊头部/背心结构，均按实际证据重写。
   局部证据足以确认某一区域时，保留该区域 Tampered 和定位，并在报告写明
   其余范围仍不确定。

3. 补测样本：原先 8 条目标全为 `TruFor → PIM`（6 条真实 + 2 条脚本拟写）。
   审核后撤销两条脚本拟写调用：55749、45722 的目标轮 TruFor 已给出高分、
   高响应面积和较高可靠性，拟写理由却称覆盖/可靠性不足，与已收到证据
   相反；两条改用同一真实轨迹的 final 直接结案，作为“单专家证据已够”
   对照。现在 `call_pim` 目标为 6 条，全部来自真实轨迹；目标轮只引用当时
   已收到的 TruFor token，PIM 当时仍可调用。真实 `PIM → TruFor` 轨迹检索到
   2 条，但分别属于 `deep_eval24`、`multiregion24` 锁定评测源，按源图隔离
   未纳入；train split 无该方向真实轨迹，未伪造。原拟写调用全文保存在
   `scripted_call_review.json`，`target_provenance` 区分
   `real_trace_target`、`revised_real_trace_target`、
   `revised_real_trace_call`、`real_trace_direct_close`。

4. 审核页：每类两条代表在同一页，共三页：`audit/strong.md`（40745、
   54029）、`audit/counter.md`（67006、65547）、`audit/ambiguous.md`
   （60430、55749）。每页含待检图、实际投递的 TruFor 异常图/可靠性图、
   可用时的 PIM 异常图和修订后目标答复；图片在
   `audit_assets/<sample>/`，页面用仓库内相对路径，GitHub 可直接查看。
   入口 `audit/README.md`，代表清单 `representatives.md`，补测审核
   `supplemental_call_audit.{md,json}`。

5. dry-run：`scripts/dry_run_deep_evidence_sft.py --max-length 20000`
   36/36 通过；目标动作 30 verdict + 6 call PIM；输入 11,686–15,237 tokens，
   目标 supervised tokens 173–529；每条目标轮都是最后一个 assistant turn，
   其 span 计入 loss，证据 user turn 全部存在于输入，未截断。最长仍为
   56646（15,237 tokens）。训练、评测和 SFT 均未启动。

### 14.93 2026-12-06 PROBE 监督答复修订

> 本节记录第二次修订；其“整图 AI-generated / Uncertain”字段口径已由 §14.94 的总体真伪口径取代。

在 `exp/sft-deep-evidence-20261206`、以 §14.92 的 36 条材料为基础，只修
训练目标中关于 PROBE 的整图监督；运行时提示、工具规则、证据返回和源图
均未改，不启动训练/评测。

优先审阅 9 条“PROBE > 0.5、旧整图 Uncertain”的强局部证据样本：
54029、45749、69868、48251、45914、64223、72548、40745、56646。修订
原则：

1. PROBE 高分明确写成支持整图 AI-generated 的正向证据；不再用“未校准”
   “不定位”“只有一个全局专家”单独作为弃权理由。
2. 保留整图 Uncertain 时，必须写出原图中已看到的具体反证（树皮/草地/
   水面、毛发/水花、发丝/墙面、落叶/容器、舞台地面/光斑等），并说明该
   PROBE 分数在本案的适用性疑点：局部专家已确认异常只在某一区域，PROBE
   是整图分数，无法区分整帧生成与真实照片中的局部合成插入。
3. 局部编辑与整图来源独立判断；局部证据足以确认区域时仍保留 Tampered、
   bbox 和总体 Fake。掩码、数据集标签和事后真值不写入目标依据。
4. 没有替换源图；36 条来源和三类各 12 条保持不变。所有优先样本都能用
   当时已有证据写出可信整图监督，故未触发替换。

整图标签变化 4 条：40745、45749、45914、56646 由 Uncertain 改为
AI-generated（PROBE 0.9988/0.9994/0.9899/0.9963 接近饱和，局部编辑覆盖
主体，画面中没有能排除整帧生成的具体结构）；局部仍 Tampered，总体 Fake。
保留 Uncertain 5 条：54029（0.7219）、69868（0.8101）、48251（0.9308）、
64223（0.5434）、72548（0.8643），均按上述具体反证/适用性理由重写。
其余 PROBE 高分且旧 Uncertain 的 41158（0.9758）、67006（0.5527）、
45883（0.9802）也按具体原图反证保留 Uncertain；低 PROBE 或无 PROBE 的
样本标签未改。

结果文件：`candidates.json`、`candidate_list.md`、新
`probe_revision_audit.{md,json}`（逐条旧/新整图标签、PROBE 分数、旧/新
report 和修订摘要）、`audit/{strong,counter,ambiguous}.md` 与
`audit/README.md` 同步重渲染。复核 `scripts/build_deep_evidence_sft.py`
后可重建全部材料。

dry-run：`--max-length 20000` 36/36 通过；目标动作 30 verdict + 6 call PIM；
输入 11,686–15,237 tokens，目标 supervised tokens 173–529；目标轮计入
loss，证据未截断。训练、评测和 SFT 均未启动，等待审核。


### 14.94 2026-12-06 深判总体真伪口径统一与 SFT 候选重写

在 `exp/sft-deep-evidence-20261206`、以 `b6bbca9`（§14.93）为基础，先统一
深判输出与评分口径，再按新版重写 36 条 SFT 候选；只改代码、训练材料和回归，
不启动训练，不重跑 60 图。运行时专家选择、预算和热图投递逻辑保持不变。

1. 深判输出：模型只写唯一的总体 `verdict`（Real / Fake / Uncertain）、
   局部 `local_manipulation`、`suspicious_regions`、`certainty`、
   `primary_evidence`、`synthesis`、`report`。模型不再写
   `whole_image_generation`；控制器采纳最终 verdict 后，把同一个值填入该
   兼容字段，并写 `output_schema=deep_overall_truth_v1`、
   `whole_image_generation_semantics=overall_truth`。PROBE 仍按真实 token
   引用：高分支持总体 Fake，低分支持总体 Real，但不再转换成“整图由 AI
   生成”的独立分项。局部 Tampered 时总体必须 Fake；覆盖/结案检查对
   “总体非 Fake + 局部 Tampered”“总体 Real + PROBE 指向 Fake”“总体
   Fake 无局部 Tampered 且无整图支持”做定向纠错，不静默改写标签。

2. 提示与校验：`mllm/message_builder.py` 的 deep schema/guidance/规则改为
   总体真伪口径；fast 分支保持只输出总体真伪。`utils/joint_verdict.py`
   新增 `extract_overall`、`finalise_overall_truth`；`utils/coverage.py`
   新增总体口径检查；controller 在正常结案、预算/冲突兜底和 SFT 记录
   统一同步整图字段。`experts/capability_registry.json` 对外显示名改为
   “整图真伪”，PROBE 的 `prompt_note` 改为支持总体 Fake/Real。

3. 评测兼容：新增 `utils/eval_overall_truth.py` 和
   `scripts/analyze_overall_truth_eval.py`。新结果只统计一次总体真假准确率，
   另报局部检出、未编辑图局部误报和定位 IoU；旧记录继续按旧字段解释。
   `tests/test_overall_truth_schema.py` 覆盖真实拍摄后局部编辑、未编辑真图、
   无局部编辑的生成图、总体 Uncertain 四种形状，并验证整图字段始终等于
   最终 verdict。

4. SFT 候选：36 条目标答复、标签和综合说明按新版重写。模型监督 JSON 不含
   `whole_image_generation`；控制器字段记录在 `candidates.json` 的
   `controller_whole_image_generation`。重点 40745、45749、45914、56646：
   模型目标均为总体 Fake、局部 Tampered、定位 bbox；最终整图字段同步
   Fake；原始来源真值仍为 Real（真实拍摄后局部编辑）。其余强局部样本同理；
   反证/歧义样本的总体保持 Real/Uncertain。逐条变化见
   `overall_truth_revision_audit.{md,json}`，审核页重渲染到
   `audit/{strong,counter,ambiguous}.md`，入口 `audit/README.md`。

5. 回归与 dry-run：定向/全量 pytest 与 36 条 dry-run 结果见本轮操作日志。
   dry-run 36/36 通过，目标动作 30 verdict + 6 call PIM，输入
   10,763–14,314 tokens，目标 supervised tokens 173–529，目标轮计入 loss、
   证据未截断。旧 60 图结果留档，不重跑整批评测；训练、评测和 SFT 均未启动。

### 14.95 2026-12-06 LAST CHECK coverage 复核与 IoU 分母修复

在 `exp/sft-deep-evidence-20261206`、以 `1daaba39` 为基础，只修代码与评测
口径，沿用 §14.94 的 36 条 SFT 材料；不重跑 60 图、不启动训练。

1. 局部 Tampered、总体 Real 或 Uncertain 的冲突归 `coverage_review`：
   `utils/coverage.py` 的总体口径检查给出
   `overall_not_fake_with_local_tampered`；LAST CHECK 开启且模型轮次预算
   允许时，控制器在下一轮指出矛盾、退回模型复核，仍不改写模型标签。预算
   耗尽或同一证据下该问题已反馈过，则不重复反馈，最终把未解决项写入
   `last_check_unresolved`（原因 `budget_exhausted` 或
   `not_repeated_same_evidence`）。

2. LAST CHECK 从“本会话只检查一次”改为“每次提交合法裁决都检查”。同一
   证据状态（有效 evidence_id 集合）下，同一个实质问题按“种类 + code +
   字段/候选”去重；措辞变化和 Real→Uncertain 等同证据下的标签变化不重置；
   补测产生新证据，或裁决变化产生新问题（新 code）时可再次反馈。每轮所有
   新问题仍合并为一条 LAST CHECK 反馈，沿用现有 `MAX_MODEL_TURNS` /
   `MAX_EXPERT_CALLS` 预算。实现和回归在
   `state_machine/controller.py`、`tests/test_last_check_dedup.py`。

3. IoU 主指标改为以全部有定位真值的编辑图为分母，漏检或无有效预测框记 0；
   编辑图缺定位真值时仍计入编辑检出统计，但不进 IoU 分母；另报已定位图的
   平均 IoU 和对应分母。已定位均值只统计实际给出有效框的样本，记录里存
   `iou=0` 但没有有效框不算已定位；有效框与真值不重叠时 IoU 0 仍计入已定位
   均值。实现和回归在 `utils/eval_overall_truth.py`、
   `tests/test_overall_truth_schema.py`；一张完美定位 + 一张漏检时，主均值
   0.5、已定位均值 1.0，另覆盖缺真值、无框、无重叠三种边界。

回归：定向 `test_last_check_dedup.py`、`test_overall_truth_schema.py`、
`test_controller.py`、`test_dual_expert_loop.py`、`test_coverage.py`
通过；全量 `pytest -q` 1833 passed, 4 skipped，1 项既有
`variants_g7_b1` 归档数据缺失失败（与本次无关）。旧 60 图结果留档，未重跑。

### 14.96 2026-12-06 8 图自主深判冒烟

在 `exp/sft-deep-evidence-20261206`、以 `58a2c85`（§14.95）为基础，先补
IoU 边界回归，再用当前 Base Qwen、三专家和 baseline60 原缓存跑 8 张已有
评测图；沿用现有运行时代码，不改 §14.94 的 36 条 SFT 材料，不重跑 60 图，
不启动训练。

1. IoU 两个边界：编辑图缺少定位真值时仍计入编辑检出，但不进 IoU 分母；
   有定位真值时，漏检或无有效预测框记 0 并进主分母；已定位均值只统计最终
   实际给出有效框的样本，记录里存 `iou=0` 但没有有效框不算已定位；有效框
   与真值不重叠时 IoU 0 仍计入已定位均值。实现和回归在
   `utils/eval_overall_truth.py`、`tests/test_overall_truth_schema.py`。
   定向 `test_overall_truth_schema.py`、`test_last_check_dedup.py`、
   `test_controller.py`、`test_dual_expert_loop.py`、`test_coverage.py` 共
   69 passed；全量 `pytest -q` 1834 passed, 4 skipped，1 项既有
   `variants_g7_b1` 归档数据缺失失败（与本次无关）。

2. 冒烟设置：Qwen3-VL-8B-Instruct @ `0c351dd0`，non-thinking、greedy、
   Base adapter；PROBE / TruFor / PIM 三专家；baseline60 原缓存；
   FIRST LOOK 关闭、LAST CHECK 开启、`--candidate-exclusion on`；8 图包括
   AutoSplice 44747、63067（编辑），Columbia `canonxt_kodakdcs330_sub_19`
   （编辑、有定位真值），EditBench 016 生成底图与编辑图，AutoSplice 61270
   真图（高 PROBE），MNW `0808` 真图，GenImage Midjourney 生成图。实际调用
   和逐图轨迹见 `sft_data/deep_smoke8_20261206/run_base/`。

   | 图 | 总体真值 | 输出 overall / whole / local | 调用 | mask IoU | LAST CHECK 反馈 | 轨迹要点 |
   |---|---|---|---|---:|---:|---|
   | AS 44747 编辑 | Fake | Uncertain / Uncertain / Uncertain | probe→trufor | 0 | 1 | coverage 退回复测；仍 Uncertain，局部漏检、无有效框 |
   | AS 63067 编辑 | Fake | Fake / Fake / Not tampered | probe→trufor→pim | 0 | 2 | coverage 后退回复测；候选 c2 低可靠；重复 trufor 跳过后预算耗尽；局部漏检 |
   | COL sub_19 编辑 | Fake | Fake / Fake / Tampered | trufor | 0.769288 | 0 | 单 TruFor 高响应，bbox [454,708,766,1000] |
   | EB 016 生成底图 | Fake | Real / Real / Not tampered | probe→trufor→pim | — | 2 | 生成底图判 Real（总体漏检）；候选复核后复述原结论 |
   | EB 016 编辑 | Fake | Fake / Fake / Tampered | probe→trufor | 0.149283 | 1 | coverage 后退回复测，局部检出；bbox [332,719,562,1000] |
   | AS 61270 真图 | Real | Uncertain / Uncertain / Not tampered | probe→trufor→pim | — | 2 | PROBE 0.992 高分，模型以视觉反证保留 Uncertain；未误报 Fake |
   | MNW 0808 真图 | Real | Real / Real / Not tampered | probe→trufor→pim | — | 2 | 低 PROBE；候选低可靠，判 Real |
   | GenImage Midjourney | Fake | Fake / Fake / Not tampered | probe→trufor→pim | — | 2 | 重复 trufor 跳过后预算耗尽；总体正确 |

3. 轨迹检查：8/8 的 `whole_image_generation` 等于最终 `verdict`，且均带
   `whole_image_generation_semantics=overall_truth`；没有出现局部 Tampered
   而总体 Real/Uncertain 的冲突，因此本批没有需要按 T2 退回的标签冲突。
   7 张图触发 `coverage_review`（Columbia 未触发），最终状态均为
   `pass_after_correction`，问题均由一次局部补测解决；控制器没有改写模型
   标签。样本 5 的 Real/Not tampered→Fake/Tampered 是模型在 TruFor 返回后
   自己改判，最终整图字段随最终 verdict 同步。

   LAST CHECK 共 12 条反馈（逐图 1/2/0/2/1/2/2/2），没有重复反馈文本，也没
   有同一实质问题在相同证据下再次反馈；候选复核共 5 次：63067 c2、
   EB 016 生成底图 c4/c1/c5、61270 c1/c2/c3、0808 c1/c2、Midjourney c1。
   候选问题在首次反馈后按去重键不再重复；EB 016 生成底图和 61270 在候选
   复核后复述原结论、未补测，也没有 `last_check_unresolved` 条目。格式失败
   轮 0、协议违规 0、工具失败/不可用 0；重复专家调用 2 次被跳过（63067、
   Midjourney）。轮次预算耗尽 2 张（63067、Midjourney，均为 7 轮），最终
   verdict 取模型最后一次候选（`policy_reason=budget_exhausted`），整图字段
   同步，仍无未解决项记录。

4. 本批指标：总体 Real/Fake 5/8（弃权 2，错 1：EB 016 生成底图 Real）；
   编辑图局部检出 2/4；未编辑图局部误报 0/4。两个 IoU 指标分别为：

   - 主指标（全部有定位真值的编辑图，漏检/无有效框记 0）：
     **0.22964275，n=4**；四项为 44747=0、63067=0、Columbia=0.769288、
     EB 016 编辑=0.149283。
   - 已定位均值（只统计实际给出有效框的样本）：**0.4592855，n=2**。

   冒烟未改训练/评测配置，未重跑 60 图，36 条 SFT 材料未改；残余判读问题
   （44747/63067 局部漏检、EB 016 生成底图总体 Real、61270 高 PROBE 弃权）
   记入 KNOWN_ISSUES。

### 14.97 2026-12-07 当前管线 60 图自主深判 Base 对照

在 `exp/sft-deep-evidence-20261206`、以 `d936ea9` 为基础，沿用 §14.96 的
当前提示词、控制器和 Base Qwen，重跑 §14.84 锁定的 60 张 JPEG-q95；只跑
自主深判，不改 36 条 SFT 材料，不启动训练。旧结果取 baseline60 的 §14.84
deep 记录，并把旧的 `verdict` 按当前总体真值口径重算；旧的
`whole_image_generation` 是旧的“整图来源”字段，不当作新版 overall 字段。

1. 运行与产物：清单 `sft_data/deep60_current_20261207/samples_60.json`
   （原 manifest 原样复制，sha256 `e167f5ec…`），按原顺序按 `batch` 字段
   拆成两个 30 张 manifest；Columbia 的 18 个 `path/mask_path` 改写为
   `../innovation_project_baseline60/...`，其余路径不变，改写记录在
   `run_config.json`。Base Qwen3-VL-8B-Instruct @ `0c351dd0`，non-thinking、
   greedy；PROBE/TruFor/PIM；baseline60 原缓存；FIRST LOOK=false，
   LAST CHECK=true，candidate_exclusion=on。两批各 30/30、0 failures：
   batch1 3073.79 s / 74 calls，batch2 2535.61 s / 72 calls；总
   5609.4 s / 146 calls（平均 93.49 s / 2.43）。运行提交号、提示词哈希、
   命令和缓存路径见 `run_config.json`；逐图 `records.json`/`records.jsonl`、
   完整报告和 trace 在 `batch{1,2}/`，原始日志 `batch{1,2}.log`。

2. 评分口径：总体真值 = 局部 Tampered 或来源 AI-generated → Fake，否则
   Real；弃权 `Uncertain` 仍计入 60 分母；真图误报只看 24 张 authentic。
   编辑局部检出以 18 张 edited 为分母；未编辑局部误报以 42 张非 Tampered
   为分母。主定位 IoU 沿用 §14.84 的 bbox→mask-bbox 匹配，18 张有有效掩码
   的 edited 全部在分母，漏检/未定位/无有效框记 0；另列 bbox→mask 像素
   IoU 作敏感性检查。旧结果用同一函数重算。

3. 总览（弃权计分母）：

   | 指标 | 旧 §14.84 | 当前 |
   |---|---:|---:|
   | 总体判对 | 45/60 | **51/60（0.850）** |
   | 弃权 | 8 | **4** |
   | 真图误报 | 5/24 | **2/24** |
   | 编辑局部 Tampered | 9/18 | **8/18** |
   | 未编辑局部误报 | 9/42 | **3/42** |
   | 定位 IoU（mask-bbox，n=18） | 0.367 | **0.344** |
   | 定位 IoU（mask-pixel，n=18） | 0.323 | 0.302 |
   | 专家调用 | 146（2.43） | 146（2.43） |
   | 耗时 | 5542.6 s（92.38） | 5609.4 s（93.49） |
   | 整图字段 == verdict | — | **60/60** |

4. 五数据集分项（旧→新）：

   | 数据集 | 总体 | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | 调用 | 耗时 |
   |---|---|---:|---:|---:|---:|---:|---:|---:|
   | GenImage | 9/12→**11/12** | 1→1 | 2/6→**0/6** | — | 3/12→**1/12** | — | 30→30 | 945.6→1046.9 s |
   | MNW | 10/12→**11/12** | 1→**0** | 1/6→1/6 | — | 2/12→**1/12** | — | 33→32 | 1761.7→1413.5 s |
   | AutoSplice | 7/12→7/12 | 3→3 | 1/6→1/6 | 0/6→0/6 | 1/6→1/6 | 0→0 | 27→28 | 926.2→1091.5 s |
   | Columbia | 9/12→**11/12** | 1→**0** | 1/6→**0/6** | 5/6→5/6 | 1/6→**0/6** | 0.816→0.816 | 24→25 | 789.4→899.4 s |
   | EditBench | 10/12→**11/12** | 2→**0** | — | 4/6→**3/6** | 2/6→**0/6** | 0.285→**0.215** | 32→31 | 1119.7→1158.1 s |

   总体 12 张改判中 9 张改对、3 张改错：改对为 eb70b946/9e373e39/
   3aac7d1b/0808/Columbia sub_11 authentic/sub_15 authentic 的真图修正，
   以及 67476 edited、EB 045 original、EB 110 edited；改错为 Wukong
   Fake→Uncertain、44747 edited Fake→Uncertain、EB 016 original
   Fake→Real。弃权 4 张为 Wukong、44747 authentic、44747 edited、67476
   authentic；真图误报 2 张为 MNW 0857 和 AutoSplice 51724 authentic。

5. 重点数据集：

   - **AutoSplice 强局部证据仍未采纳。** 6 张 edited 局部 Tampered
     旧 0/6、新 0/6，IoU 0；44747（TruFor 0.997，候选 0.903/0.814）
     新写 `Uncertain/Uncertain`，41587（TruFor 0.856，候选 0.877/0.777）
     新仍写 `Real/Not tampered`，63067（PIM 高响应但无可靠性）和 51724
     写 `Fake/Uncertain`，55762（TruFor 0.858）写 `Fake/Not tampered`。
     总体仍 7/12，3 张弃权。
   - **EditBench 未编辑生成底图局部误报清零，但总体 false Real 出现。**
     6 张 generated_base 局部 Tampered 从 2/6 降到 **0/6**；024 的
     “Imagen”水印被当作可解释非内容结构，016 也从旧的 Tampered 改成
     Not tampered。但 `eb_gen_016_letter_style_real__original` 新判
     `Real/Not tampered`（旧 `Fake/Tampered`），成为 3 张总体改错之一；
     EditBench edited 局部 4/6→3/6，IoU 0.285→0.215。整体 EditBench
     仍 11/12。

6. LAST CHECK：60 张共 87 条反馈；18 张出现至少一次实质标签变化。
   好的例子：`columbia__canong3_kodakdcs330_sub_13__edited` 从
   `Real/Not tampered` 在 TruFor 0.9456/0.9243 后改为
   `Fake/Tampered`；`eb_gen_024_cat__original` 从 `Fake/Uncertain`
   改为 `Fake/Not tampered`，消掉旧局部误报；
   `eb_gen_026_bird__edited` 从 `Fake/Uncertain` 改为 `Fake/Tampered`。
   坏例子：`autosplice__51724__authentic` 从 `Real/Not tampered` 改为
   `Fake/Tampered`，成为真图误报；SD15、ByteDance 生成图仍被写成局部
   Tampered。`autosplice__63067__edited` 从 `Fake/Not tampered` 改为
   `Fake/Uncertain`，仍是漏检。

7. 运行完整性：格式失败轮 0、协议违规 0、工具失败/不可用 0、整图字段
   同步 60/60；重复专家调用被跳过 9 次。轮次预算耗尽 3 张：MNW 0814/
   0824/0808，最终都取模型最后一次 `Real`，其中 0814/0824/0808 均判对。
   `last_check_unresolved` 3 条：eb70b946（Real，原因
   `not_repeated_same_evidence`）、e283dbf2（Real，`budget_exhausted`）、
   Autosplice 41587 edited（Real，`budget_exhausted`）。

8. 发现一个当前控制器的 coverage 误报：`utils/coverage.py` 的
   `_whole_supports_fake()` 扫描了所有证据 token，局部 TruFor 的
   `raw_metric >= threshold` 也会被当成“整图指向 Fake”，导致 3 张图触发
   `overall_real_with_whole_fake_evidence`（eb70b946、e283dbf2、
   41587 edited）；其中 eb70b946/e283dbf2 是真图、最终仍 Real 且判对，
   41587 edited 是编辑图、最终误判 Real。此问题本轮未改，避免改变已跑
   结果的口径；记入 KNOWN_ISSUES T8。

   结果与分析：`sft_data/deep60_current_20261207/`（`run_config.json`、
   `samples_60.json`、`manifests/`、`batch{1,2}/`）；
   `comparison/{summary.json,per_image.json,per_image.csv,report.md,
   representative_cases.md}`。运行提交 `d936ea9`；SFT 候选未审、训练未启动。

### 14.98 2026-12-07 coverage 证据归属修复与 SFT 审核平台

在 `exp/sft-deep-evidence-20261206`、以 `0d2139c`（§14.97）为基础，先修
coverage 的证据归属，再交付 36 条候选的静态审核平台。旧的 60 图 Base
产物不改、不重跑；§14.97 的 trace 里仍保留当时的 `coverage_check` 字段，
修复后用同一批 trace 重算不再出现误报。

1. `utils/coverage.py` 的 `_whole_supports_fake()` 不再扫描全部 evidence
   token：先读 token 的 `capability`，缺失时用 `experts/capabilities.py`
   的注册表按 `source` 解析；只有 `whole_image_origin` 的 token 才能支持
   “整图指向 Fake”。TruFor/PIM 的 `raw_metric >= threshold` 只保留为局部
   证据；局部 Tampered 对总体 Real/Uncertain 仍由
   `overall_not_fake_with_local_tampered` 退回 `coverage_review`。控制器
   仍只采纳模型提交的最终 verdict，不改写标签。

2. 定向回归 `tests/test_coverage.py`：直接读取 §14.97 三条真实 trace
   `eb70b946`、`e283dbf2`、AutoSplice `41587 edited`，断言不再出现
   `overall_real_with_whole_fake_evidence`；这三条分别含局部 TruFor
   raw 0.634/0.538/0.856（阈值 0.5）和 Real 最终裁决。另覆盖真全局高分
   （PROBE 0.9、无 `capability` 时靠注册表识别）仍触发该 issue、局部高分
   单独不触发、局部 Tampered 对 Real/Uncertain 的冲突仍触发。原先用 Mock
   低 PROBE 依赖 TruFor 支撑总体 Fake 的测试已改为固定 PROBE 0.9，明确
   验证“局部补测纠正”而不是旧误报路径。定向 `test_coverage.py`、
   `test_dual_expert_loop.py`、`test_last_check_dedup.py` 36 passed；
   全量 `pytest -q` **1842 passed, 4 skipped**，1 项既有
   `variants_g7_b1` 归档数据缺失失败（与本次无关）。

3. 审核平台入口：
   `sft_data/deep_evidence_sft_20261206/review_platform/index.html`。
   纯静态，无服务器；直接双击打开。`review_data.js` 内嵌 36 条候选
   （12 strong / 12 counter / 12 ambiguous）和 3 条 60 图评测参照
   （Wukong、44747 edited、51724 authentic，只读、不进入训练清单）。
   `assets/` 复制原图、掩码和可取得的工具热图/可靠性图，`traces/` 复制
   每条源轨迹。36 条均可浏览；支持按候选类型、数据集、审核状态筛选，
   顶部显示审核进度；每条可按时间顺序查看目标轮前对话、专家证据、
   目标答复、离线真值/掩码/补测证据。热图、可靠性图、证据 ID、bbox
   和分数与对应工具轮放在一起；缺图在条目内标红。6 条 `call_pim` 轨迹
   在目标轮前只显示已返回的 TruFor，PIM 补测结果放在离线区，不回填到
   作答前证据。源材料没有 TruFor 图的 16 条标注“TruFor 热图/可靠性图
   缺失”；36 条原图均存在。

4. 审核操作：每条支持“通过 / 需修改 / 排除”和备注，自动存
   `localStorage`；导出 JSON 包含 `sample_id`、状态、备注、原始候选快照、
   `target_text`、`target_verdict` 和 `training_manifest`（仅
   `status=pass` 的 `included=true`）；导入按 `sample_id` 恢复状态/备注。
   平台数据契约测试 `tests/test_sft_review_platform.py` 4 passed：36 条、
   三类各 12、3 条参照、6 条 call_pim 的作答前只有 TruFor、后置有 PIM、
   全部原图和目标答复存在，入口文件齐全。

   平台生成器：`scripts/build_sft_review_platform.py`；审核入口数据
   `review_data.js`、资源清单 `data_manifest.json`。coverage 修复提交
   `fca62e6`；平台与文档提交见分支 HEAD。36 条 SFT 候选未改，训练未启动。

### 14.99 2026-12-07 PROBE 五档投递口径与 TruFor 补图

在 `exp/sft-deep-evidence-20261206`、以 `a96e17e` 为基础，统一 PROBE
原始分数的模型可见解释，并补齐审核平台的 TruFor 图。保留原 60 图 Base
产物，不重跑 60 图，不改 36 条候选原文和审核状态，不启动 SFT。

1. PROBE 五档：`experts/score_semantics.json` 的
   `probe_dino_expert.raw_band_notes` 固定为
   `[0,0.2)` 大幅减弱、`[0.2,0.4)` 减弱、`[0.4,0.6)` 接近判别阈值/弱方向、
   `[0.6,0.8)` 增强、`[0.8,1]` 大幅增强整图 AI 生成嫌疑；原始分数和
   0.5 阈值保留。`utils/score_semantics.py::raw_score_band()` 支持把逐档
   说明追加到通用 note（仍保留“不是标签/不是 confidence”原文），
   `state_machine/evidence_tokenizer.py` 对 PROBE 投递五档 note。
   `direction_rules` 的低档说明改为“减弱整图 AI 生成嫌疑，不单独建立
   Real，也不排除局部编辑”，高档说明改为“增强嫌疑，足够强可支持总体
   Fake”。`experts/capability_registry.json`、`mllm/message_builder.py`
   的快判/深判提示、`state_machine/candidate_policy.py` 和
   `state_machine/controller.py` 的模型可见提示同步；证据字段、结案流程
   和控制器采纳逻辑未改。默认提示词哈希由 `95883ce232283543` 变为
   `95344298668892b8`。

2. 投递验证（`tests/test_probe_band_wording.py`）：
   - Wukong 生成图 PROBE `0.999958` → `高`，投递 note 含
     “大幅增强整图 AI 生成嫌疑”；
   - AutoSplice 64223 PROBE `0.543351` → `中间区间`，note 含
     “接近判别阈值，只提供较弱的方向信号”；同轨迹 TruFor `0.993421`
     仍是独立局部证据；
   - AutoSplice 48152 PROBE `0.012551` → `低`，note 含
     “大幅减弱整图 AI 生成嫌疑”；同图 TruFor `0.981143` 且
     `direction_for_this_value` 明确是局部候选，不因低 PROBE 被压成
     Real/Not tampered；低 PROBE 的 reading 明确“不单独建立 Real、也不
     排除局部编辑”。
   三类定向测试全过；全量 `pytest -q` **1847 passed, 4 skipped**，1 项
   既有 `variants_g7_b1` 归档数据缺失失败（与本次无关）。

3. TruFor 补图：平台上原缺 TruFor 图的 16 条候选，先查源轨迹的
   `visual_artifacts`、原 review/audit 资产和全盘 TruFor 缓存；没有找到
   可复用的原图或同图缓存。于是用 `scripts/recover_trufor_maps.py` 在
   同一输入（16 条 `image_path` 与源轨迹 `image_path` realpath 相同）、
   注册权重和 `trufor-v1` 预处理上批量复跑。16 张 TruFor 异常图 +
   16 张可靠性图共 32 张，复跑分数与原 trace 分数的最大绝对差
   **5.2e-7**，全部 `input_matches_source_trace=true`。复跑图只写入
   `review_platform/recovered_trufor/`，平台在离线审核区标注
   “复跑图，仅供离线审核”，**不挂到原工具轮前证据**；原轨迹分数、工具
   顺序和模型作答前证据不变。`build_sft_review_platform.py` 将 16 组
   图挂到 `assets.offline_trufor`，并在 `source_asset_notes` 标出
   “原轨迹 TruFor 图缺失；离线复跑图见审核区”。平台 `missing` 现为 0；
   仍没有原轨迹图、只有离线复跑图的样本正是这 16 条：
   `48152_0`、`56646_0`、`71090_1`、`40323 authentic`、`60480 authentic`、
   `41158 authentic`、`45713 authentic`、`44608 authentic`、`68120_2`、
   `62150_1`、`56257_2`、`73185_1`、`49342_0`、`45722_1`、`45883_1`、
   `55107_0`。平台契约测试增至 5 passed，明确检查 16 组复跑图、
   输入匹配、分数差 ≤1e-6、离线标记和 `missing`。

   产物：`review_platform/recovered_trufor/manifest.json`；
   入口仍为 `review_platform/index.html`。36 条候选原文、审核状态和
   训练清单未改；未跑训练。

### 14.100 2026-12-07 PROBE 五档重跑的 60 图自主深判 Base

在 `exp/sft-deep-evidence-20261206`、以 `41cb7b67`（§14.99）为基础，用
当前管线重跑 §14.97 锁定的原 60 张 JPEG-q95，建立新版自主深判 Base，并
与 §14.97 的 51/60 基线逐图对照。60 图仍只作评测；未重生成训练轨迹，
未启动训练，36 条候选原文和审核状态未改。

1. 运行与产物：`sft_data/deep60_probe_bands_20261207/`。样本清单、
   顺序、两个 30 张 manifest、图像路径、掩码、baseline60 缓存、Base Qwen
   `0c351dd0`（non-thinking、greedy）、专家权重和功能开关均沿用 §14.97；
   manifest sha256 与 `samples_60.json` 记录在 `run_config.json`。管线提交
   `41cb7b67f6907e7ed5e7d59970a595454868c14`，提示词哈希
   `95344298668892b8`。两批均 30/30、0 failures：batch1 3185.02 s /
   77 calls，batch2 3077.25 s / 80 calls；总 **6262.3 s / 157 calls**
   （平均 104.37 s / 2.62），比 §14.97 的 5609.4 s / 146 calls 多
   652.9 s / 11 calls。逐图 `records.json`/`records.jsonl`、完整 trace、
   `failures.jsonl` 和原始日志在 `batch{1,2}/` 与 `batch{1,2}.log`；
   3 张轮次预算耗尽（其余 57 张 `model_concluded`），2 张未调用 PROBE
   （模型直接调局部工具）。

2. 评分口径：与 §14.97 完全一致——总体真值 = 局部 Tampered 或来源
   AI-generated → Fake，否则 Real；弃权计入 60 分母；真图误报只看 24 张
   authentic；编辑局部检出以 18 张 edited 为分母；未编辑局部误报以 42 张
   非 Tampered 为分母；主 IoU 用 bbox→mask-bbox，18 张有有效掩码的
   edited 全部在分母，漏检/未定位/无有效框记 0，另列 mask-pixel IoU。
   新的 `scripts/compare_deep60_runs.py` 重算 §14.97 基线得到
   51/60、4 弃权、2/24、8/18、3/42、IoU 0.34355、146 calls、
   5609.4 s，与 §14.97 记录逐项一致，因此两轮可直接比较。

3. 总览（弃权计分母）：

   | 指标 | §14.97 基线 | §14.100 新版 |
   |---|---:|---:|
   | 总体判对 | 51/60（0.850） | **53/60（0.883）** |
   | 弃权 | 4 | **3** |
   | 真图误报 | 2/24 | 2/24 |
   | 编辑局部 Tampered | 8/18 | **9/18** |
   | 未编辑局部误报 | 3/42 | **6/42** |
   | 定位 IoU（mask-bbox，n=18） | 0.34355 | **0.35189** |
   | 定位 IoU（mask-pixel，n=18） | 0.30154 | **0.31043** |
   | 专家调用 | 146（2.43） | 157（2.62） |
   | 耗时 | 5609.4 s（93.49） | 6262.3 s（104.37） |
   | 整图字段 == verdict | 60/60 | 60/60 |

   净变化是总体 +2、弃权 −1、局部检出 +1，但局部误报 +3、调用和耗时
   各增约 11%。真图误报数量不变，成员完全换了两张：旧的 0857
   （Fake→Uncertain，退出误报）和 51724 authentic（Fake→Real，改对）
   换成新的 67476 authentic（高 PROBE 误报）和 3aac（局部临界误报）。

4. 五数据集分项（§14.97→§14.100）：

   | 数据集 | 总体 | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | 调用 | 耗时 s |
   |---|---|---:|---:|---:|---:|---:|---:|---:|
   | GenImage | 11/12→**10/12** | 1→1 | 0/6→1/6 | 0/0→0/0 | 1/12→2/12 | — | 30→30 | 1046.9→1166.5 |
   | MNW | 11/12→11/12 | 0→1 | 1/6→**0/6** | 0/0→0/0 | 1/12→1/12 | — | 32→34 | 1413.5→1621.8 |
   | AutoSplice | 7/12→**9/12** | 3→**1** | 1/6→1/6 | 0/6→0/6 | 1/6→**0/6** | 0→0 | 28→30 | 1091.5→966.7 |
   | Columbia | 11/12→11/12 | 0→0 | 0/6→0/6 | 5/6→5/6 | 0/6→0/6 | 0.816→0.816 | 25→28 | 899.4→1053.3 |
   | EditBench | 11/12→**12/12** | 0→0 | — | 3/6→**4/6** | 0/6→**3/6** | 0.2147→**0.2397** | 31→35 | 1158.1→1453.9 |

   GenImage 的净 −1 来自三处：Wukong（Uncertain→Fake，改对）、Glide
   （Fake→Uncertain，改错/弃权）、3aac（Real→Fake，新误报）。AutoSplice
   的 +2 来自 44747 edited（Uncertain→Fake）和 51724 authentic
   （Fake→Real）；局部仍是 0/6、IoU 0。EditBench 的 +1 只来自 016 生成
   底图（Real→Fake）；局部 Tampered +1（110 edited），但局部误报从 0 变
   3（045/024/016 生成底图），是这一轮最明显的局部退化。

5. 八张总体改判（4 改对、2 改错、2 张只是误报/弃权互换）：

   | 图 | 真值 | §14.97 | §14.100 | 性质 |
   |---|---|---|---|---|
   | Wukong | Fake | Uncertain/Not | **Fake/Not** | 改对：高档 PROBE 不再被自然画面压低 |
   | 44747 edited | Fake/Tampered | Uncertain/Uncertain | **Fake/Not tampered** | 总体改对；局部仍漏检、IoU 0 |
   | 51724 authentic | Real | Fake/Tampered | **Real/Uncertain** | 改对：临界 TruFor 区域响应不再直接判 Tampered |
   | EB 016 original | Fake/Not tampered | Real/Not tampered | **Fake/Tampered** | 总体改对；局部新增误报（水印） |
   | Glide | Fake | Fake/Not tampered | Uncertain/Uncertain | 改错：中档 PROBE .513 只给弱信号，弃权 |
   | 3aac | Real | Real/Not tampered | Fake/Tampered | 改错：局部临界证据被判成 Tampered |
   | 0857 | Real | Fake/Uncertain | Uncertain/Uncertain | 误报换成弃权，总体仍错 |
   | 67476 authentic | Real | Uncertain/Not | Fake/Uncertain | 弃权换成高 PROBE 误报 |

   局部状态共 20 张变化：局部 Tampered 8→9（新增 110 edited），未编辑
   局部误报 3→6。新误报为 SD15、EB 045 original、EB 024 original、
   3aac、MNW Midjourney、EB 016 original；旧的 ByteDance dfe 和 51724
   authentic 退出误报。新漏检 9 张：AutoSplice 44747/67476/51724/
   63067/55762/41587、EB 045/024 edited、Columbia sub_15 edited；旧的
   110 edited 转为正确 Tampered，其余仍漏。

6. 三类证据判读核对（实际证据包、模型原文和逐图 trace）：

   **a) 极高 PROBE 是否仍被自然画面或局部低分压低——已不再压低，但出现
   反向代价。** 新版 [0.8,1] 的 22 张全部判 Fake，`high_probe_not_fake`
   为 0；旧版 Wukong（0.999958，自然木屋）判 Uncertain，新版明确写
   “视觉上图像呈现自然的木结构室内场景……自然外观或低局部分数不能抵消
   强全局分数”，最终 Fake/Not tampered，判对。同一措辞也让 67476
   authentic（PROBE 0.843676、TruFor 0.245305、真实照片）从 Uncertain
   变成 Fake/Uncertain：模型写“位于其五档划分中的‘高’档……足以支持整体
   判定为 Fake”，不再让视觉自然度参与抵扣，成为本轮唯一的高 PROBE 真图
   误报；局部最后因 PIM 热图无法解释而停在 Uncertain。该图最终报告仍写
   “局部未见明显编辑，但未测量”，而实际已测 TruFor/PIM，报告与工具状态
   不一致。结论：高档五档措辞修好了 Wukong 一类，但对 PROBE 自身的真图
   误报没有校准；下一版需要高 PROBE 真图/生成图的成对轨迹，而不是继续
   加绝对的“自然外观不能抵消”规则。

   **b) 极低 PROBE 是否仍被当成总体 Real 的直接依据——是，且证据包本身
   仍给出 `direction=Real`。** [0,0.2) 的 24 张里 20 张判 Real，其中
   19 张真值 Real、1 张是 41587 edited（真值 Fake/Tampered）。41587
   edited 的 PROBE 0.002675、TruFor 0.856424，模型写“PROBE 低分支持真实，
   TruFor 高响应区域可解释为自然图像特征”，最终 Real/Not tampered，
   仍漏检。全 60 张里有 14 张的输出出现“低分支持真实/支持总体 Real”
   一类措辞，其中 13 张真值确为 Real（结论碰巧对，证据语义不对），
   只有 41587 edited 直接造成错判。根因不只在模型：PROBE 证据包
   `direction_for_this_value` 仍是 `"Real"`，状态行仍写“该值的方向：
   Real”，五档 note 却写“低档只减弱生成嫌疑，不单独建立 Real”。结构化
   字段和状态行压过了 note。下一版应把低档的结构化 direction 改成
   “减弱 AI 生成嫌疑/不建立 Real”，或至少不要让状态行把它写成“方向：
   Real”；否则 SFT 继续教“低 PROBE 支持 Real”会和证据包互相强化。

   **c) 临界分是否被当成强证据——PROBE 中档已不乱判，局部临界分仍会。**
   PROBE 五档与最终 verdict：`[0,0.2)` 24 张（Real 20、Fake 4）、
   `[0.2,0.4)` 2 张（Fake 2）、`[0.4,0.6)` 5 张（Uncertain 3、Real 2、
   **Fake 0**）、`[0.6,0.8)` 5 张（Fake 5）、`[0.8,1]` 22 张（Fake 22）。
   中档没有一张被判 Fake，说明“接近阈值只给弱方向”已经生效；代价是
   Glide（真值 Fake、PROBE .513）从 Fake 退成 Uncertain，是本轮唯一
   因中档保守而丢的总体正确。真正的问题转到局部：TruFor 全局 <0.6 却
   判局部 Tampered 的 8 张里，6 张是未编辑误报（SD15、EB 045/024/016
   original、3aac、MNW Midjourney），2 张正确（EB 026、110 edited）。
   3aac 最典型：PROBE 0.001505，TruFor 全局 0.486399（低于 0.5），
   c1 区域平均响应 0.820、同区可靠性仅 0.463，PIM 同区峰值 0.6431、
   无可靠性图；模型写“原图中无具体结构能解释该热区……支持局部编辑”，
   判 Fake/Tampered，成为真图误报。旧版同一图是 Real/Not tampered；
   旧版 51724 authentic 也因 TruFor 区域 0.715/可靠性 0.475 被判
   Tampered，新版因 PIM 未确认改为 Uncertain、总体 Real——同一类临界
   分数，新版一边修好 51724，一边造出 3aac。分界实际落在“PIM 是否同区
   确认”，而不是“是否有可描述的内容变化”；PIM 的异常图几乎总能在某个
   区域响应，单靠它确认会把水印和自然纹理也推成 Tampered。

   **d) 指定错例的定位事实。** 44747 edited 的真值框（归一化）
   `[430,527,589,844]`，TruFor 主候选 `[641,370,887,544]`，两者不相交；
   模型把熊猫后腿/岩石的自然纹理当作高分解释，整体虽改对 Fake，局部
   仍 Not tampered、IoU 0。41587 edited 的真值框 `[409,62,549,371]`，
   TruFor 主候选 `[742,0,1000,193]`（黄色出租车顶），也不相交；模型
   把车顶响应解释为压缩/自然纹理，未调用 PIM 复核其他区域，最终
   Real/Not tampered。即这两张不是“模型无视正确的局部高分”，而是
   TruFor 的全局高分/主候选本身没有落在真实编辑区；下一版 SFT 需要
   教“全局高分但主候选与具体内容变化不符时，检查其余候选或补测 PIM”，
   而不是只教“高分就要 Tampered”。

   **e) EditBench 水印簇。** EB 016/045/024 的生成底图都带右下角
   “Imagen/Parti ImagenSR”水印；新版把水印区的 TruFor+PIM 同区响应
   判成局部 Tampered，造成 3 张未编辑局部误报（045 c1
   `[914,866,1000,988]`、024 c2 `[946,856,996,990]`、016 c1
   `[946,854,1000,991]`，三个框都落在水印上）。016 original 的报告
   甚至写“原图中该区域无明显文字或图案”，与右下角清晰可见的 Imagen
   水印不符。相对地，081 original（TruFor 0.87052）写 Not tampered
   正确，110 original 因可靠性 0.298 停在 Uncertain；同类水印的处理
   在 016/045/024 与 081/110 之间不一致。水印/签名/logo 是非内容结构，
   TruFor/PIM 在其上的高分不应支持局部 Tampered；这是下一版 SFT 必须
   补齐的轨迹类型。注：EditBench generated 的 README 明确 dev+holdout
   都不进 SFT，因此这类样本不能直接从 EditBench 取，需从其他含可见
   水印的生成图源挖掘或另立来源。

   **f) 低 PROBE + 高局部的成功/失败对照。** 旧版 51724 authentic
   因局部区域高分被判 Tampered；新版在 PIM 未确认时改为 Uncertain，
   总体 Real，说明局部临界分不再自动等于 Tampered。另一方面 110
   edited（TruFor 0.509136、c1 区域 0.735、可靠性 0.396、PIM 同区
   0.9098）判 Tampered 正确，016 edited（TruFor 0.799165、区域
   0.8097/可靠性 0.4405、PIM 同区）也判对；可见 PIM 同区确认 + 真实
   内容变化时，低可靠性仍可支持 Tampered。差别在于是否能指出具体的
   内容变化；3aac/水印簇指不出，110/016 edited 指得出。下一版 SFT
   应把“具体内容变化”作为局部 Tampered 的必要条件，而不是把
   “无同区反证”作为充分条件。

7. 运行完整性与 LAST CHECK：两批 0 failures，60 条记录 verdict 均为
   Real/Fake/Uncertain，`tool_status.failed` 全空，整图字段同步 60/60；
   未单独统计重复调用跳过数。18 张出现至少一次实质标签变化（与 §14.97
   相同）；覆盖复核把多张 `Not tampered` 无局部测量的样本推去补测，是
   调用数 +11 的主要来源。
   新增的 3 张预算耗尽样本最终取模型最后一次裁决；2 张由模型直接调用
   局部工具、未测 PROBE（Columbia edited，最终 Tampered 正确）。
   没有运行错误；所有失败计数为 0。

8. 下一版 SFT 应补的轨迹类型（60 图仍只作评测；训练样本从独立来源选）：

   - **A. 高 PROBE 真图 / 高 PROBE 自然外观生成图成对。** 67476 与
     Wukong 是同一措辞的两面。需要成对轨迹：真图一侧写出皮肤、毛发、
     景深、传感器噪声等具体摄影证据，局部工具无内容变化，目标
     Real/Uncertain；生成图一侧写出生成纹理但目标 Fake。两图都保留
     高档 PROBE 原文。来源：AutoSplice dev authentic/forged、GenImage
     dev Real/Fake 中 PROBE≥0.8 的样本（排除 60 图 ID 和 val/test）。
   - **B. 低 PROBE + 高局部 TruFor 的 edited 图。** 41587/44747 的核心
     不是“模型不信高分”，而是 TruFor 主候选与真值编辑区不相交；需要
     轨迹教模型检查全部候选、在候选与内容变化不符时补测 PIM，并以
     “具体内容变化”而不是“全局高分”支持 Tampered。来源：AutoSplice
     dev forged 中 PROBE<0.2、TruFor≥0.8、掩码可用的样本；现有候选
     #2（55310，PROBE .0782/TruFor .9992）和 #10（48152，.0126/.9811）
     已是这个类型的正确骨架，只需重写 PROBE 措辞。
   - **C. 水印/非内容结构高响应。** 016/045/024 的 Imagen/Parti
     ImagenSR 水印被 TruFor+PIM 同区响应推成 Tampered。需要正负成对：
     水印在生成底图上 → 总体 Fake、局部 Not tampered；水印在真实照片
     上 → 总体 Real、局部 Not tampered；同图真实内容编辑 → 局部
     Tampered。EditBench generated 不能进 SFT（README 明确 dev+holdout
     都不进），需从 MNW/GenImage 等训练源中挖掘带可见生成器水印的图，
     或另找允许训练的含水印来源；若找不到，不要用合成水印硬造。
   - **D. 临界局部证据 + PIM 同区确认的正负例。** 正例：110/016 edited
     （区域 0.74/0.81、可靠性 0.40/0.44、PIM 同区、有具体内容变化）→
     Tampered；负例：3aac/SD15/Midjourney/水印底图（区域高分但无可描述
     内容变化、PIM 只是同区响应）→ Uncertain/Not tampered。现有
     #34/#35（52769/70684，TruFor .58、缺内容边界 → Uncertain）和
     #31/#32（55749/45722，高 TruFor、有内容边界 → Tampered）可作为
     负/正骨架，但 #34/#35 的 PROBE 措辞要重写。
   - **E. 中档 PROBE（.4–.6）单独不立 Fake。** Glide .513、0857 .568、
     44747 authentic .521、51724 .418 四例说明中档只应给弱信号：无局部
     Tampered 时总体 Uncertain（或 Real，若有强视觉/局部支持），有局部
     Tampered 时才 Fake。现有 #7（64223，.5434，目标 Fake 但依据应是
     局部 Tampered）、#19（67006，.5527，Uncertain）、#24（57332，
     .4577，Real）可复用骨架，前两条的“PROBE 支持 Fake”措辞要改。
   - **F. 报告与工具状态一致。** 67476 的报告在已测 TruFor/PIM 后仍写
     “未测量”。目标答复必须按当轮 tool_status 写“已测量/失败/未调用”，
     不得复述旧状态；这条可以作为所有轨迹的机械约束，不必单独造图。
   - 另：44747/41587 的失败有一半来自 TruFor 主候选不覆盖真值区，建议
     在轨迹里保留“全局高分 + 主候选与具体内容不符 → 检查其余候选/PIM”
     的动作，而不是把“高分”直接当 Tampered。

9. 现有 36 条候选的复用/重写判断（原文和审核状态不动，仅给下一版
   重生成建议）：

   - **必须重写 PROBE 措辞：16 条。** 低 PROBE 仍写“低于阈值，支持总体
     Real”的 13 条：55310、48152、51186、65547、40323、60480、45713、
     96d68646、b3cfabea、e4ce4d06、44608、52769、70684；中档仍写
     “略高于阈值，支持 Fake”的 3 条：64223、67006、57332。若不改，
     训练目标会直接教“低 PROBE 支持 Real”，与 §14.99/§14.100 的证据包
     和 41587 错例同向；应改成“低档减弱整图 AI 生成嫌疑、不建立 Real、
     不排除局部编辑”，结论由视觉+局部证据承担。
   - **需先定政策：2 条。** 41158（PROBE 0.9758）和 45883（0.9802）
     的目标都是“高 PROBE + 自然视觉 + 局部无边界 → Uncertain”。它们
     正是 67476 需要的反例，但与 §14.99 的“自然外观不能抵消强全局分数”
     直接冲突；如果保留这两条，就要允许“具体视觉反证可把高档 PROBE
     降为 Uncertain”，否则应改写/排除。建议保留并做成与 Wukong 的成对
     轨迹，而不是删掉——这是唯一能同时解释 Wukong 与 67476 的材料。
   - **可直接复用（措辞已兼容）：18 条。** 1、3、4、5、6、8、9、11、
     12、25–30、31、32、36。其中 #9（40745，TruFor 主候选与 PIM 扩展
     区域不同）是“检查其余候选/PIM”的最佳骨架；#31/#32 是“高 TruFor
     + 有内容边界 → Tampered”的正例；#25–30 是 6 条 call_pim 轨迹，
     建议只保留 2–3 条作工具调用格式示例，其余用同一图在 PIM 返回后的
     最终裁决重写成完整轨迹（平台已有离线 PIM 证据）。
   - **优先复用为下一版核心骨架：** #2/#10（低 PROBE + 高局部 →
     Tampered/Fake，41587 类型）、#13/#15（裁剪边界/牌面文字等非内容
     结构解释高响应，水印类型）、#34/#35（临界 TruFor 缺内容边界 →
     Uncertain，3aac 类型）、#17/#33（高 PROBE 真图 → Uncertain，
     67476 类型）、#9（主候选不对时 PIM 扩展定位）、#31/#32（有内容
     边界的高局部 → Tampered）。这 10 条覆盖了本轮最主要的五类错例，
     但其中 8 条需按上面的 PROBE 措辞/政策改写。
   - **训练来源约束：** 60 图（含 GenImage/MNW/AutoSplice/Columbia/
     EditBench 各 12）继续只作评测；新轨迹从 `dataset/splits_20261102.json`
     的 dev 训练源选（AutoSplice dev 1591 authentic/2535 forged、
     GenImage 每组 dev 700、MNW 每组 20），并排除 60 图 ID 和 val/test；
     Columbia 没有现成训练 split，暂不扩；EditBench generated 的
     dev+holdout 均按 README 不进 SFT，水印类型需另找来源。

   结果与分析路径：`sft_data/deep60_probe_bands_20261207/`——
   `run_config.json`、`manifests/`、`batch{1,2}/records.json|jsonl`、
   `batch{1,2}/traces/`、`batch{1,2}.log`；对照
   `comparison/{summary.json,per_image.json,per_image.csv,report.md,
   cases.md,cases.json,evidence_reading.json}`。生成脚本：
   `scripts/compare_deep60_runs.py`、`scripts/analyze_probe_bands_cases.py`、
   `scripts/render_deep60_comparison.py`。新版 Base 已建立；36 条候选
   原文/审核状态未改，未重生成训练轨迹，未开训。残余错例登记为
   `KNOWN_ISSUES.md` T11（高 PROBE/局部临界误报）和 T12（低档
   direction=Real 与五档 note 冲突）。

### 14.101 2026-12-07 PROBE 投递修复与深判 SFT v2 候选

在 `exp/sft-deep-evidence-20261206`、以 `86972a3`（§14.100）为基础，
先修正 PROBE 高低分的实际投递，再准备新版深判 SFT 候选。保留已跑完的
53/60 Base，不重跑 60 图，不启动训练；c1/c2 逐专家强弱说明搁置。

1. PROBE 实际投递统一：`experts/score_semantics.json` 增加 PROBE 的
   `raw_band_directions`，并让 `utils/score_semantics.py` 的
   `delivery_direction_for()` 按五档返回模型可见方向句；
   `state_machine/evidence_tokenizer.py` 用该函数写
   `direction_for_this_value`，`state_machine/controller.py` 的状态行
   直接复用同一个 pack。低档为
   `weakens whole-image AI-generation suspicion; not Real`，中档为
   `near the discriminant threshold; weak directional signal only; not
   enough for overall Fake`，高档为
   `greatly strengthens whole-image AI-generation suspicion; can support
   overall Fake, not automatic`；原始分数、0.5 阈值和结案行为未改。
   低档内部 `direction_rules.direction` 同步改为 `Uncertain`，
   `utils/evidence_ledger.py` 只在增强/高档方向句上记 Fake，低/中档不再
   记 Real。`mllm/message_builder.py`、`state_machine/candidate_policy.py`
   和 controller 的深判/快判/局部提示同步写明：中档弱方向、不能单独支持
   Fake；高档不是必判 Fake、也不自动等于 High 确定性；画面自然、局部低分
   或局部未测量不能压过强全局分数；要降权必须写出可核对的全局反证或本案
   具体的工具适用性问题。提示词哈希由 `95344298668892b8` 变为
   **`375f8f852ee4d4c0`**。

2. 投递核对（实际 evidence pack + 状态行，不重跑 60 图）：
   - 41587 edited（PROBE 0.002675）：direction 和状态行均为
     `weakens whole-image AI-generation suspicion; not Real`，不再出现
     “方向：Real”；
   - 64223（PROBE 0.543351）：direction 为 `near the discriminant
     threshold; weak directional signal only; not enough for overall
     Fake`；
   - Wukong（0.999958）和 67476 authentic（0.843676）：direction 为
     `greatly strengthens ...; can support overall Fake, not automatic`，
     raw_band note 明写“不是必判 Fake，也不自动等于 High 确定性；降权需
     可核对的全局反证或本案工具适用性问题”；
   - 低档 reading 明写 `Never report a low PROBE score as Real evidence`。
   定向测试 135 passed；全量 `pytest -q` **1849 passed, 4 skipped**，
   1 项既有 `variants_g7_b1` 归档缺失失败（与本次无关），另有 1 项
   `test_workstation_script` 全量顺序下的偶发错误、单独运行通过。

3. v2 候选：`sft_data/deep_sft_v2_20261207/`，共 15 条——**新增 5 条**
   （3 条 MNW 未编辑生成图、2 条受控可见水印图）、**重写 9 条**、
   **复用 1 条**（54029，仅同步 PROBE 措辞）。真实 PROBE/TruFor/PIM，
   scripted target writer，固定提示词哈希 `375f8f852ee4d4c0`；15/15、
   0 failures、35 calls、188.8 s。总体目标全部 Fake；局部 9 Tampered、
   5 Not tampered、1 Uncertain。四类覆盖：
   - **高 PROBE 未编辑生成图 → Fake/Not tampered**：3 条 MNW 生成图
     （PROBE .999982/.999791/.999773），TruFor/PIM 只给出纹理响应，没有
     内容变化边界；45883 作为编辑图对照，目标改为 **Fake/Uncertain**，
     不再用自然光照压低高档 PROBE。
   - **极低 PROBE + 可靠局部 → Fake/Tampered**：55310（PROBE .0782、
     TruFor .9992，报纸矩形）和 48152（PROBE .0126、TruFor .9811，
     修正投递框 `[470,500,650,770]`，覆盖船体真值区/峰值 `[600,583]`）。
   - **水印 vs 真实内容编辑**：2 条受控水印图（MNW 生成底图 + 右下角可见
     Imagen 标签；TruFor 高响应正好落在水印，PIM 峰值在别处但没有连贯内容
     变化边界）目标 Fake/Not tampered；40745（PIM 主定位整组路牌）和
     54029（TruFor 命中白色衣物）作为内容编辑对照，目标 Fake/Tampered。
     用户指定的水印图必须说明响应落在水印、边框还是内容区；受控水印在
     `manifest.json` 标 `controlled_watermark=true`，没有使用 EditBench
     评测数据。
   - **同区补测 vs 直接结案**：60430 目标轮只以“手腕热点可靠性偏低、
     需核实该处证据质量”为理由调用 PIM，不再以手掌/报纸/前臂未覆盖为由；
     55749、45722 用单 TruFor 高分直接结案。两条均修正坐标：
     55749 `[406,105,859,988]→[105,406,992,862]`，45722
     `[70,568,863,853]→[568,70,857,867]`。

4. 旧候选与复审意见：36 条 v1 原样保留，v2 处置见
   `old_candidate_disposition.md`。48152 原投递框 `[110,230,240,385]`
   没有圈到船体，改为 `[470,500,650,770]`；56646 原框只覆盖左上背景，
   改为 `[0,0,745,1000]`，PIM 作为主要局部证据；71090 原框的坐标次序
   有误，改为 `[0,0,746,995]`；55749/45722 按上面的坐标修正并保留
   单专家结案；40745 保留整组路牌判断，PIM 为主要定位、TruFor 只作
   圆形箭头牌附近参考，最终框 `[91,141,821,961]`；60430 另修正
   `[466,0,997,984]→[0,466,988,1000]`。41158、62150、55107 按要求
   暂留待审，不进入 v2 训练清单。复跑图和掩码仅用于离线核对；修正了
   投递区域的两条按修正后的真实工具结果重新生成。

5. 来源隔离：AutoSplice 取自 prior train split；MNW 取自
   `dataset/mnw_div2k` 的 dev_extension/final 并排除 12 张 MNW 评测图；
   不使用锁定 60 图及其变体、val/test；EditBench generated 的 dev+holdout
   均按 README 不进入 SFT，因此水印类型改用独立 MNW 生成底图加可见
   非内容标签，并在候选表中明确标注为受控输入。60 图继续只作评测。

6. 产物：`candidates_v2.json`、`candidate_list.md`、
   `representatives.md`（7 条代表轨迹）、`old_candidate_disposition.md`、
   `run_config.json`、`records.json`/`failures.json`、`traces/`；
   审核入口 `review_platform_v2/index.html`（复用原静态 app，新
   `review_data.js`，原图/掩码/TruFor/PIM 图/完整 trace 均按候选复制，
   `missing` 全空）。v2 生成脚本：`scripts/build_deep_sft_v2_inputs.py`、
   `scripts/run_deep_sft_v2.py`、`scripts/build_deep_sft_v2_review.py`。
   36 条 v1 候选原文/审核状态未改，未重生成 v1 轨迹，未开训；等审核后
   再决定训练。本轮提交 `5d5a621`，已推送
   `origin/exp/sft-deep-evidence-20261206`。

### 14.102 2026-12-07 按 preliminary_review_v2 修订深判 SFT 候选

在 `exp/sft-deep-evidence-20261206`、以 `49adc25`（§14.101）为基础，读取
`preliminary_review_v2.json` 按 sample_id 修订 v2 深判 SFT 候选。原
`sft_data/deep_sft_v2_20261207/` 保留供对照；新版在
`sft_data/deep_sft_v2b_20261207/`。不重跑 60 图、不训练；c1/c2 逐专家
强弱说明继续搁置。

1. 监督答复修订：`sft_data/deep_sft_v2b_20261207/`
   共 19 个样本、**20 个监督目标切片**（60430 有 call_pim 和 verdict
   两个切片）。19 个 verdict 目标中总体 Fake 15、Real 2、Uncertain 2；
   局部 Tampered 9、Not tampered 6、Uncertain 4；另有 1 个 call_pim
   目标。变更类型：new 9、rewrite 10、reuse 1。55310、54029 按复审保留
   （仅随本轮 prompt/tool 重跑）。
   - 48152：删除 reasoning 残留的“整图按 Real”；保留
     `Fake/Tampered`、bbox `[470,500,650,770]`；未调 PIM 的理由限定在
     本图局部证据已足够。
   - 71090：首轮框改为原图可见的篷布上部 `[0,0,600,1000]`，不再与真值
     掩码一致；删除空统计句；最终定位引用已返回 TruFor c1
     `[0,0,758,982]`；说明 PIM 未调用只是本案已有覆盖主疑点的局部测量，
     不断言 PIM 一定不会补到更强证据。
   - 55749/45722：删除同区空统计模板，分别写实际返回的全图高响应面积
     约 24.8%/8.4%、全图可靠性均值约 0.911/0.912；保留单 TruFor 结案。
   - 60430：verdict 目标删除空统计模板，写实际全图面积 3.7%/可靠性
     0.911，以及 PIM c1 `[617,461,1000,1000]` 的同区响应；另新增独立
     `autosplice__60430__1__q95__call_pim` 目标，输入截在 TruFor 返回后，
     只以手腕热点同区可靠性偏低（0.479）为理由调用 PIM，不含任何 PIM
     输出。PIM 返回后的裁决保留为另一个目标。
   - 56646：目标框改为 PIM c1 `[0,0,1000,716]`（原 `[0,0,745,1000]`
     横跨全图）；写清 TruFor c1 `[0,237,855,662]` 只作低可靠参考，
     PIM 平均响应约 0.945、面积约 46.2% 是主要证据；不预设具体编辑过程。
   - 40745：区分首轮 TruFor 裁剪框 `[40,40,300,235]` 与全图候选 c1
     `[444,355,591,629]`：裁剪框未圈到圆牌，c1 只作圆牌附近参考；
     PIM c2 `[139,180,794,922]` 为主要定位；最终框
     `[91,141,821,961]`。
   - 45883：写清 TruFor 投递裁剪 `[10,50,360,220]` 没有覆盖主要面颈
     候选 c1/c2；PIM 只有 c2 与 TruFor c2 部分重叠，不能写成整个面颈
     同区核对；保留 Fake/Uncertain。
   - 三张 MNW 生成图：ByteDance 分开写 TruFor 上方/左侧 c1/c2/c3 与 PIM
     中部 c4/c5/c6，明确不是同区复核；Google Imagen 说明 PIM c4
     （平均响应约 0.910）覆盖完整警示牌，牌面文字/边框解释响应、没有
     内容变化边界；Midjourney 写清 TruFor 与 PIM 纵向范围不相交，PIM
     c4/c5 高响应缺内容边界，局部 Uncertain。总体均保持 Fake。
   - 水印：brick 分开说明 TruFor c1 命中右下角水印、PIM c2 主要落在
     “Caution: Wet Paint”警示牌，牌面文字/边框不足以支持内容编辑；
     couple 明确 TruFor/PIM 都在水印 c1 响应、交集 IoU 约 0.638，PIM
     另有 c2 单独说明。两者均保留 Fake/Not tampered、受控水印标记和与
     未加水印 MNW 底图的同源关系。

2. 新增总体 Real / Uncertain：从独立 AutoSplice 训练源补
   `60480`、`44608`（Real/Not tampered，低 PROBE + TruFor 低于阈值，
   局部响应可由自然毛发/草地、机身/天空边界解释）和 `65547`、`52769`
   （Uncertain/Uncertain，TruFor 高响应但同区可靠性有具体疑点、缺内容
   边界）。高 PROBE 真图没有新增：当前源中没有在作答前可取得可核对全局
   降权依据的样本；`41158` 继续 pending。锁定 60 图及其同源变体、val/test、
   EditBench 评测数据均未进入。

3. 运行与 dry-run：真实 PROBE/TruFor/PIM，scripted target writer，固定
   提示词哈希 `375f8f852ee4d4c0`；19/19、0 failures、43 calls、41.9 s。
   dry-run 20/20 通过，最长输入 19,733 tokens（<20,000，未截断）。
   60430 call_pim 切片：输入 12,625 tokens，目标 150 supervised tokens，
   `target_in_loss=true`，调用前 JSON 证据只有 TruFor、没有 PIM；
   PIM 返回后的 verdict 切片仍保留。复核脚本
   `scripts/dry_run_deep_sft_v2b.py`。

4. 产物：`candidates_v2b.json`（20 个目标切片）、
   `candidates_v2b_full.json`（训练对话切片）、`candidate_list.md`、
   `representatives.md`、`revision_record.md`、`label_distribution.md`、
   `run_config.json`、`records.json`、`traces/`；审核入口
   `review_platform_v2b/index.html`（原图/掩码/TruFor/PIM 图/完整 trace
   均按候选复制，`missing` 全空）。原 v2 目录和 36 条 v1 原文/审核状态
   未改；未重跑 60 图，未开训。生成脚本：
   `scripts/build_deep_sft_v2b_inputs.py`、
   `scripts/run_deep_sft_v2.py`、`scripts/build_deep_sft_v2b_review.py`、
   `scripts/dry_run_deep_sft_v2b.py`。

   本轮提交 `007d376`，推送 `origin/exp/sft-deep-evidence-20261206`。

### 14.103 2026-12-07 v2b 训练切片补专家图与多模态 dry-run

在 `exp/sft-deep-evidence-20261206`、以 `ece585a7`（§14.102）为基础，
修复 v2b 训练切片缺少专家图的问题。原 v2b 保留；新版训练切片在
`sft_data/deep_sft_v2c_20261207/`。不重跑 60 图、不训练；c1/c2 逐专家
强弱说明继续搁置。

1. 原因与修复：`scripts/run_deep_sft_v2.py` 的 trace/compact evidence
   已保存 `visual_artifacts` 和 `model_image_layout.original_crop.path`；
   v2b 的切片导出只序列化了证据 turn 的 JSON `value`，没有把实际投递图
   写进 `image_paths`。v2c 生成器
   `scripts/build_deep_sft_v2c_slices.py` 按源轨迹的实际投递顺序，
   对每个证据 turn 按 `evidence_id` 匹配 token：先挂对齐裁剪图，再挂
   TruFor 异常图/可靠性图，或 PIM 异常图；原证据 JSON 原样保留。掩码和
   仅供审核的复跑图不进入训练前缀。20 条切片共挂 78 张（75 张唯一），
   `image_attachment_audit.json` 缺失列表为空；无需重建任何证据轮。

2. 60430 两个目标：
   - `call_pim` 切片在 TruFor 返回后结束，输入含 1 个专家证据轮、3 张
     TruFor 图（裁剪/异常/可靠性）+ 原图，共 4 张；不含 PIM 的 JSON 或图。
   - verdict 切片包含 PIM 返回，输入含 2 个专家证据轮、5 张证据图
     （TruFor 3 + PIM 2）+ 原图，共 6 张。
   两条的目标轮都在 `target_in_loss=true`。

3. 多模态 dry-run（Qwen3VLProcessor，20,000 上限）：
   - 20k 首跑 17/20；三张 MNW 生成图超过 20,000：
     ByteDance 26,163、Google Imagen 22,691、Midjourney 22,328 tokens。
   - 按“保留完整证据和目标轮、不截断”的方式，拟采用 **max_length=28,000**；
     28k 复跑 **20/20 通过，0 failures**，最长仍为 ByteDance 26,163
     tokens（目标 502 tokens），未截断。
   - 逐条记录在 `training_slice_report.md`、`dry_run_28k.json`；
     20k 结果保留为 `dry_run_20k.json`。总图像数 4–6 张/切片；
     60430 call 13,060 tokens/150 target tokens，verdict 17,204/473。
   训练前请确认 28k 上限；若坚持 20k，需要另行决定证据图压缩/取舍，
   本轮没有静默截断。

4. 产物：`candidates_v2c_full.json`（20 条训练切片，含 `image_paths`）、
   `image_attachment_audit.json`、`dry_run.json`/`dry_run.md`、
   `dry_run_20k.*`、`dry_run_28k.*`、`training_slice_report.md`、
   `run_config.json`；审核入口
   `review_platform_v2c/index.html`（沿用 v2b 静态页，`review_data.js`
   增加每条切片的 evidence turns/evidence images/loaded images/input
   tokens/target tokens/target_in_loss）。原 v2b 和 60 图未改，未开训。
   生成脚本：`scripts/build_deep_sft_v2c_slices.py`、
   `scripts/dry_run_deep_sft_v2c.py`、`scripts/build_deep_sft_v2c_review.py`。

   本轮提交 `9ea848d`，推送 `origin/exp/sft-deep-evidence-20261206`。

### 14.104 2026-12-07 v2c 28k LoRA 真实训练预检

在 `exp/sft-deep-evidence-20261206`、以 `62c5635b`（§14.103）为基础，用
v2c 训练切片做 4 个真实优化步的 LoRA 预检，确认完整多图轨迹能在当前
GPU 上完成前向、反向和参数更新。只跑预检，不启动整批训练，不重跑 60
图；c1/c2 逐专家强弱说明继续搁置。

1. 数据与加载：读取
   `sft_data/deep_sft_v2c_20261207/candidates_v2c_full.json`；沿用
   `scripts/run_deep_sft_v2.py` / `dry_run_deep_sft_v2c.py` 的消息组装
   与 Qwen3VLProcessor 编码流程，保留原图、专家证据图、证据 JSON 文本
   和完整目标轮。从原始 Qwen3-VL-8B-Instruct（`MODEL_ID` +
   `MODEL_REVISION` 快照）加载，BF16、`device_map=auto`，初始化新的
   LoRA adapter：r=32、alpha=64、dropout=0.05，仅语言侧
   q/k/v/o、gate/up/down（视觉塔用 `qkv/proj/linear_fc`，不匹配这些
   名称，且另行冻结并在 `no_grad` 下前向）；AdamW lr=1e-4，
   gradient checkpointing `use_reentrant=False`，micro-batch=1、
   gradient accumulation=1、max_length=28,000。只有目标 assistant turn
   计入 loss，其余位置 labels=-100，与 dry-run 的
   `target_assistant_index` 一致。

2. 步数与样本：最长 ByteDance 样本
   `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` 连续 3 步
   （26,163 tokens、6 张图、目标 502 tokens，dry-run 未截断），再用
   `autosplice__60430__1__q95__call_pim` 跑 1 步（13,060 tokens、
   4 张图、目标 150 tokens）。

3. 检查与记录：逐步记录 loss、耗时、峰值
   allocated/reserved；记录实际生效配置、GPU 型号/显存、输入 tokens、
   图像数、监督 tokens；从 tokenizer 解码 labels 确认目标 span（60430
   必须含 `<call_pim>`、输入只含原图 + TruFor 3 张证据图、无 PIM 证据/
   图）；记录 LoRA 可训练参数、每步 LoRA B 非零张量和范数变化，确认
   参数确实更新。若 OOM 或运行错误，立即停在失败阶段，报告显存和已
   完成步数，等待用户决定，不自行调整配置。

4. 产物：`scripts/precheck_deep_sft_v2c_28k_lora.py`，结果
   `sft_data/deep_sft_v2c_20261207/precheck_28k_lora.json`、
   `precheck_28k_lora.md` 和完整运行日志
   `precheck_28k_lora.log`；必要时补一条 CPU 可跑的切片/标签契约测试。

5. 执行结果（2026-12-07 19:38）：GPU 为 RTX 4080 SUPER，torch 报总容量
   31.48 GiB（`nvidia-smi` 32,760 MiB）。模型加载 6.01 s，加载后
   allocated 17.883 GB；可训练参数 87,293,952（0.9859%）；视觉塔
   576,388,336 参数全部冻结（requires_grad_true=0）；504 个 LoRA 参数
   张量全部位于 `language_model`，视觉塔 0 个。数据契约在模型加载前
   已通过：ByteDance 26,163 tokens / 6 图 / 502 监督 tokens / span
   [25660,26162]；60430 call 13,060 tokens / 4 图 / 150 监督 tokens /
   span [12909,13059]，监督文本含 `<call_pim>`，输入只有原图 + TruFor
   3 张证据图，无 PIM JSON/图。

   **第 1 个 ByteDance 步的 `loss.backward()` 内 OOM，已完成 0/4 步，
   没有任何参数更新。** 失败时 allocated 32.172 GB、reserved
   33.175 GB；峰值 allocated 33.029 GB、reserved 33.385 GB。OOM 原文：
   尝试分配 1.20 GiB，GPU 总容量 31.48 GiB，剩余 267.69 MiB，进程占用
   31.21 GiB（PyTorch 分配 30.76 GiB）。traceback 落在 checkpoint 重算
   的 MLP `gate_proj/up_proj/down_proj`；失败阶段按 traceback 记为
   `step_1_forward_backward`。运行时旧版脚本把 `stage` 写成
   `model_load`，结果 JSON 保留 `stage_original` 并加 `stage_note`
   说明，未改其他原始计数。

   结果：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora.json`、
   `precheck_28k_lora.md`；完整日志
   `sft_data/deep_sft_v2c_20261207/precheck_28k_lora.log`。按用户要求
   停在失败点，不自行调整配置；60430 的 1 步未执行，整批训练未启动，
   60 图未重跑，等待用户决定如何调整。

   本轮代码/结果提交 `7c274ed5`，推送
   `origin/exp/sft-deep-evidence-20261206`。

### 14.105 2026-12-07 v2c 28k LoRA rank-16 预检重试

在 `exp/sft-deep-evidence-20261206`、以 `28fe1bf7`（§14.104 日志补齐）为基础，
在当前 RTX 4080 SUPER 32 GB 上重试 v2c LoRA 真实训练预检。相对 §14.104
**只改 rank=32→16、alpha=64→32**；其余沿用上轮实际配置：原始
Qwen3-VL-8B-Instruct 快照、初始化新 adapter、attention + MLP
（q/k/v/o、gate/up/down）、dropout 0.05、AdamW lr=1e-4、BF16、
gradient checkpointing `use_reentrant=False`、micro-batch=1、grad
accumulation=1、max_length=28,000；视觉塔冻结并在 `no_grad` 下前向；
只监督目标 assistant turn。所有专家图、证据文本和监督目标保持完整，
不压图、不截断。

1. 步数：先用 ByteDance 26,163 tokens 样本跑 **3 个优化步**，再用
   60430 `call_pim` 13,060 tokens 切片跑 **1 步**。
2. 若 ByteDance 仍 OOM：记录失败阶段、峰值 allocated/reserved 和已完成
   步数；随后用**独立进程**只加载/编码 60430 切片跑 1 步，区分长输入
   与短输入能否完成前向、反向和参数更新。不进一步降 rank、不压图。
3. 记录：实际生效配置、GPU 与显存、两个样本的 tokens/图数/监督 tokens、
   每步 loss、耗时、峰值 allocated/reserved、LoRA B 非零张量与参数范数
   变化；若 OOM 则记录原始显存数值。
4. 产物：`scripts/precheck_deep_sft_v2c_28k_lora.py` 支持 `--only`
   （byte/call/both）并保留 §14.104 的 rank-32 结果；新结果写入
   `sft_data/deep_sft_v2c_20261207/precheck_28k_lora_r16/`，必要时
   `precheck_28k_lora_r16_callonly/` 与对应日志。更新 `plan.md`、操作
   日志，提交并推送实验分支。本轮只做预检，不启动整批训练、不重跑
   60 图；c1/c2 说明继续搁置。

5. 执行结果（2026-12-07 20:12）：rank=16/alpha=32 下可训练参数
   **43,646,976（0.4954%）**，504 个 LoRA 张量全部在 `language_model`，
   视觉塔 576,388,336 参数全部冻结；数据契约与 §14.104 相同
   （ByteDance 26,163 tokens / 6 图 / 502 监督 tokens；60430 call
   13,060 tokens / 4 图 / 150 监督 tokens，含 `<call_pim>`，输入仅
   TruFor）。
   - **ByteDance 长输入仍 OOM，0/3 步完成。** 第 1 步
     `loss.backward()` 内 checkpoint 重算 MLP 时失败；失败时
     allocated 31.989 GB / reserved 33.001 GB，峰值 allocated
     **32.846 GB** / reserved **33.213 GB**；OOM 尝试分配 1.20 GiB，
     总容量 31.48 GiB，剩余 433.69 MiB，进程占用 31.04 GiB
     （PyTorch 分配 30.59 GiB）。相对 rank=32 的峰值 33.029 GB 只降
     约 0.18 GB，仍未跨过容量线，没有完成任何优化步。
   - **60430 call_pim 用独立进程单跑，1/1 步通过。** 13,060 tokens /
     4 图 / 150 监督 tokens；loss **1.929502**，耗时 **14.916 s**，
     峰值 allocated **27.759 GB** / reserved **28.670 GB**。LoRA
     梯度张量 504 个、其中 252 个非零（第一步仅 B 侧有梯度），
     `lora_B_nonzero=252/252`，`lora_param_norm=36.657771`，参数确实
     更新；目标 labels 含 `<call_pim>`，输入只有原图 + TruFor 三张
     证据图。
   - 结论：13k-token 短切片可以完成前向、反向和一次 AdamW 更新；
     26,163-token 长切片在当前 31.48 GiB 卡上仍不能完成反向。按用户
     要求不再降 rank、不压图、不启动整批训练。

   结果：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_r16/precheck_28k_lora.json`
   与 `precheck_28k_lora_r16.log`（长输入）、
   `precheck_28k_lora_r16_callonly/precheck_28k_lora.json` 与
   `precheck_28k_lora_r16_callonly.log`（短输入），合并报告
   `precheck_28k_lora_r16.md`。§14.104 的 rank-32 结果未覆盖。

   本轮代码/结果提交 `ebc2c5b7`，推送
   `origin/exp/sft-deep-evidence-20261206`。

### 14.106 2026-12-07 v2c 28k LoRA 预检（48 GB vGPU，rank 32 对照）

在 `exp/sft-deep-evidence-20261206`、以 `0644d585`（§14.105）为基础，
在新开通的 48 GB GPU 上重跑 v2c 的 28k LoRA 真实训练预检。GPU 为
NVIDIA vGPU-48GB，`nvidia-smi` 总显存 49,140 MiB、空闲 48,509 MiB；
cgroup `memory.max` 77,309,411,328 B（72 GiB）。本轮**恢复
rank=32、alpha=64**，与 §14.104 在 32 GB 卡上的 rank-32 OOM 对照；
其余沿用上轮实际配置：复用 `scripts/precheck_deep_sft_v2c_28k_lora.py`
和 `candidates_v2c_full.json`，从原始 Qwen3-VL-8B-Instruct 初始化新
adapter，只在语言侧 attention + MLP（q/k/v/o、gate/up/down）加
LoRA，dropout 0.05、AdamW lr=1e-4、BF16、gradient checkpointing
`use_reentrant=False`、micro-batch=1、gradient accumulation=1、
max_length=28,000；视觉塔冻结并在 `no_grad` 下前向；全部专家图和
完整目标轮保留，不压图、不截断。

1. 用最长 ByteDance 样本（26,163 tokens、6 图、目标 502 tokens）
   连续跑 **3 个实际优化步**，再用 60430 `call_pim` 切片
   （13,060 tokens、4 图、目标 150 tokens）跑 **1 步**；确认每步都
   完成前向、反向和 AdamW 更新。
2. 核对 60430：目标 labels 含 `<call_pim>` 且参与 loss；输入只有
   原图 + TruFor 三张证据图，没有 PIM JSON/图。
3. 记录：GPU 型号与实际可用显存、完成步数、每步耗时、loss、峰值
   allocated/reserved、LoRA 梯度/参数更新。若失败，记录具体阶段和
   显存后停止，不自行调整。
4. 产物写入独立目录
   `sft_data/deep_sft_v2c_20261207/precheck_28k_lora_48gb/`，保留
   §14.104/§14.105 在 32 GB 卡上的 rank-32 和 rank-16 两组记录；
   更新 `plan.md`、操作日志，提交并推送实验分支。本轮只跑这 4 个
   预检步，不启动整批训练、不重跑 60 图；c1/c2 说明继续搁置。

5. 执行结果（2026-12-07 21:12）：GPU 为 **NVIDIA vGPU-48GB**，
   torch 总容量 **50.864 GB**、加载前空闲 50.451 GB
   （`nvidia-smi` 49,140 MiB）。模型加载 6.43 s，加载后
   allocated 17.883 GB / reserved 17.905 GB；rank=32 可训练参数
   **87,293,952（0.9859%）**，504 个 LoRA 张量全部在
   `language_model`，视觉塔 576,388,336 参数全部冻结。
   - **ByteDance 26,163 tokens / 6 图：3/3 步全部完成。** loss
     0.971572→0.849449→0.684556；耗时 22.388/21.861/21.940 s；
     峰值 allocated 38.180/38.878/38.878 GB，reserved
     39.364/39.825/39.825 GB。每步都完成前向、反向和 AdamW；
     `lora_B_nonzero=252/252`，参数范数 51.851884→51.908639。
   - **60430 call_pim 13,060 tokens / 4 图：1/1 步完成。** loss
     **1.729922**，耗时 **9.287 s**，峰值 allocated **28.638 GB**、
     reserved 39.825 GB（沿用前两步的 allocator 缓存）；
     `lora_B_nonzero=252/252`，参数范数 51.935085。labels 含
     `<call_pim>`，输入只有原图 + TruFor 三张证据图，无 PIM JSON/图。
   - 4 步 loss 均为有限值，`lora_param_norm` 每步递增，adapter 参数
     持续更新。与 §14.104 的 32 GB rank-32 OOM（峰值 allocated
     33.029 GB）对照，48 GB 卡上同一配置峰值 38.878 GB，说明 32 GB
     失败是显存容量不足，不是配置或数据错误。

   结果：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_48gb/precheck_28k_lora.json`、
   `precheck_28k_lora_48gb.log`、合并报告
   `precheck_28k_lora_48gb.md`。§14.104/§14.105 的 32 GB 记录未覆盖。

   本轮代码/结果提交 `b14dae45`，推送
   `origin/exp/sft-deep-evidence-20261206`。

### 14.107 2026-12-07 v2c 第一轮 LoRA 小试与 12 图三臂对照

在 `exp/sft-deep-evidence-20261206`、以 `2f335740`（§14.106）为基础，
用 48 GB vGPU 完成 v2c 第一轮 LoRA 小试，并在 12 张锁定图上对照
「旧 Base（41cb7b67）→ 当前 Base → 当前 LoRA」。本轮到 40 步训练和
12 图对照为止，不重跑完整 60 图，不调整推理规则。

1. **12 图锁定**（从原 60 图清单中选，两组共用同一清单）：
   - 极高 PROBE 生成图：Wukong `425_wukong_image188`（0.999958）、
     Midjourney `303_midjourney_198`（0.999782）、SD15
     `836_sdv5_00039`（0.99997，旧 Base 局部 Tampered 误报）。
   - 高 PROBE 真图：`autosplice__67476__authentic`（0.843676，
     旧 Base Fake 误报）。
   - 隐蔽局部编辑：`autosplice__41587__edited`（0.002675/0.856424）、
     `autosplice__44747__edited`（0.960379/0.997311）、
     `autosplice__63067__edited`（0.941916/0.278338），均有真值掩码。
   - 水印高响应：`eb_gen_024_cat__original`（0.754647，Imagen 水印）、
     `eb_gen_045_letter_style_outdoor__original`（0.935257）。
   - 普通真图：`genimage__Real__9e373e39...`（0.000208）、
     `mnw__Real__DIVK_0814`（0.004989）、
     `autosplice__55762__authentic`（0.001551）。
   五张指定图（Wukong、67476 authentic、41587 edited、44747 edited、
   EB 024 original）全部在列；清单写入
   `sft_data/deep_lora12_20261207/samples_12.json`，记录 60 图来源
   sha256。

2. **训练**：从原始 Qwen3-VL-8B-Instruct 初始化新 adapter，用
   `candidates_v2c_full.json` 的 20 个监督切片训练 **2 epoch、40 个
   优化步**；沿用 48 GB 预检通过的配置：语言侧 attention + MLP
   （q/k/v/o、gate/up/down）、rank=32、alpha=64、dropout=0.05、
   AdamW lr=1e-4、BF16、gradient checkpointing
   `use_reentrant=False`、micro-batch=1、gradient accumulation=1、
   max_length=28,000；完整多图输入，只监督各切片
   `target_assistant_index` 指定的目标轮。保存最终 adapter、实跑
   配置、逐步日志和汇总。运行错误时记录阶段和已完成步数后停止。

3. **推理对照**：用当前管线（HEAD `2f335740`）分别跑 12 张 Base 和
   12 张 LoRA。两组同一 Qwen 快照、同一提示词、同一专家缓存
   （baseline60 cache）、同一推理参数（greedy、non-thinking、
   max_new_tokens=1024、FIRST LOOK=false、LAST CHECK=true、
   candidate_exclusion=on、tools=probe/trufor/pim），唯一变量是
   `--adapter`。旧 Base 直接复用 41cb7b67 在 60 图批次里的这 12 条
   记录及 trace，不重跑。

4. **报告**：训练耗时、loss、峰值显存；逐图三臂总体裁决、局部判定
   与定位（有掩码图算 IoU）、弃权、误报、实际工具调用；重点分析
   PROBE 高低分采纳、局部强证据是否被压低、水印误判、PIM 补测 vs
   直接结案；给出代表性改判的模型原文和 trace 路径。产物写入
   `sft_data/deep_lora12_20261207/`，adapter 路径写入 plan；提交并
   推送实验分支。

5. 执行结果（2026-12-07）：
   - **训练 40/40 步完成**，总耗时 **521.683 s**（平均 12.874 s/步，
     最大 22.057 s），loss 均值 **0.771263**、首步 0.881086、末步
     0.779359；epoch 1 均值 0.971284、epoch 2 均值 0.571243。峰值
     allocated **38.878 GB**、reserved **39.911 GB**；
     `lora_B_nonzero=252/252`，参数范数 51.856118→52.758149。
     Adapter：`sft_data/deep_sft_v2c_lora_20261207/adapter/`（334 MB）；
     配置/逐步日志：同目录 `train_summary.json`、`train_log.jsonl`、
     `train.log`、`train_report.md`。
   - **12 图两臂推理均 12/12、0 failures**；当前 Base 总耗时 1054.0 s，
     当前 LoRA 590.2 s；两组同一 Qwen、提示词哈希
     `375f8f852ee4d4c0`、同一 baseline60 专家缓存、同一推理参数与
     开关，唯一变量是 adapter。
   - **三臂总览（旧 Base / 当前 Base / 当前 LoRA）**：总体判对
     10/9/9；弃权 0/3/1；真图误报 1/0/1；编辑局部 Tampered 0/2/0；
     未编辑局部误报 3/0/0；IoU mask-bbox 0/0.473/0，mask-pixel
     0/0.380/0；专家调用 30/34/18；PIM 调用 6/10/**0**；平均耗时
     93.61/87.83/49.19 s。
   - **旧 Base → 当前 Base**：PROBE 投递修订后，41587/44747 由漏检
     改为 Fake/Tampered，水印局部误报 3→0；代价是 67476 Fake→
     Uncertain、9e373e/55762 Real→Uncertain，弃权 0→3。当前 Base
     仍有两处报告与 tool_status 不一致（EB 024 已测三工具却写“局部
     未测量”；9e373e 报告同时写“未测量”“已测量”“需进一步调用”）。
   - **当前 Base → 当前 LoRA**：调用从 34 降到 18，PIM 从 10 张降到
     **0 张**，局部检测 2/3→0/3、IoU 0.473→0；67476 从 Uncertain
     变回 Fake（高档 PROBE 真图误报回归），41587 从 Fake/Tampered
     变回 Real/Not（TruFor 0.856 被解释为天空/云层），44747 局部
     Tampered→Uncertain；55762 由 Uncertain 改对 Real。LoRA 的
     EB 024 报告正确写出“Imagen 水印是非内容结构”，但只测了
     probe+trufor；其余多张只调 PROBE 后直接结案。总体判对与当前
     Base 同为 9/12，但错误结构和取证行为明显不同。
   - 产物：`sft_data/deep_lora12_20261207/samples_12.json`、
     `selection.md`、`base/`、`lora/`、`comparison/{summary.json,
     per_image.json,per_image.csv,report.md,analysis.md,cases.md}`；
     旧 Base 12 条记录在 `old_base_records.json`。代表性原文和 trace
     见 `comparison/cases.md` 与 `analysis.md`。
   - 边界：12 图、2 epoch/40 步；LoRA 表现出目标答复风格模仿和
     取证收缩，不能外推；本轮不调整推理规则、不启动整批训练。

   本轮代码/结果提交 `ad0e5379`，推送
   `origin/exp/sft-deep-evidence-20261206`。Adapter 二进制
   （349,251,312 B，sha256 `cd0f48c2...`）保留在本地
   `sft_data/deep_sft_v2c_lora_20261207/adapter/adapter_model.safetensors`，
   因超过 GitHub 单文件 100 MB 限制未入库；配置、tokenizer 和 sha256
   清单已提交。

### 14.108 2026-12-08 新版 Base 60 图自主深判与旧版对照

在 `exp/sft-deep-evidence-20261206`、以 `2f335740` 的推理管线运行
（工作提交 `a69b39fa` 相对 `2f335740` 只有文档、脚本和 SFT 产物，
`mllm/state_machine/experts/utils/main.py/config.py` 无差异），使用原版
Qwen3-VL-8B-Instruct，不加载 LoRA。复用 §14.100 锁定的 60 张图、真值和
两个 30 图批次；推理配置沿用 §14.107 的新版 Base：PROBE、TruFor、PIM
均可自主调用，FIRST LOOK=false、LAST CHECK=true、
candidate_exclusion=on、greedy、non-thinking、max_new_tokens=1024，
同一 baseline60 专家缓存和计时口径。12 图对照只作参考，本轮 60 张全部
用同一配置实跑。

1. 先跑前 30 张；确认 **30/30 完成且没有运行错误**后，再跑后 30 张。
   模型正常输出的 Uncertain 计弃权，不算运行失败；若出现运行错误，
   先报告具体问题和已完成进度。
2. 复用 §14.100 中 `41cb7b67` 的旧版 Base 记录，按 sample_id 逐图
   对照。汇报总体和五个数据集各自的判对数、弃权、真图误报、局部
   Tampered 检出、未编辑图局部误报、定位 IoU、各专家调用次数和端到端
   耗时；弃权计入分母并单列，IoU 沿用旧版 bbox→mask-bbox 口径。
3. 重点列出新版改对、改错、由明确结论变为弃权的样本，结合实际工具
   调用和模型原文说明原因。
4. 产物：`sft_data/deep60_newbase_20261208/`（`samples_60.json`、
   `manifests/`、`run_config.json`、`batch{1,2}/records/traces/日志`、
   `comparison/{summary,per_image,report,analysis,cases}`）；更新
   `plan.md`、操作日志，提交并推送实验分支。本轮到新版与旧版 Base
   对照为止；固定三专家、单专家对照、合并 main 和新一轮 SFT 放在后续。

5. 执行结果（2026-12-08）：GPU 为 **NVIDIA GeForce RTX 4090**，
   `nvidia-smi` 49,140 MiB、空闲 48,510 MiB；提示词哈希
   `375f8f852ee4d4c0`。
   - 批次 1：30/30、0 failures、83 次专家调用、2585.4 s；批次 2：
     30/30、0 failures、81 次调用、2634.2 s。合计 **60/60、0
     failures、164 次调用、5219.7 s**，整图字段与 verdict 同步 60/60。
   - 总体：判对 **53→39**（弃权计分母 0.883→0.650），弃权
     **3→19**，真图误报 **2→1**，编辑局部 Tampered **9→10**，
     未编辑局部误报 **6→2**；IoU mask-bbox **0.3519→0.3385**，
     mask-pixel **0.3104→0.2853**。
   - 各专家调用：probe 58→58、trufor 60→60、PIM **39→46**；
     端到端 6262.3→5219.7 s（旧 Base 跑在 RTX 4080 SUPER 31.48 GiB，
     新版跑在 RTX 4090 49,140 MiB，耗时含硬件差异）。

   | 数据集 | 总体旧→新 | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | 调用 | 耗时 s |
   |---|---|---:|---:|---:|---:|---:|---:|---:|
   | GenImage | 10/12→7/12 | 1→5 | 1/6→0/6 | 0/0→0/0 | 2/12→0/12 | —→— | 30→30 | 1166.5→1179.9 |
   | MNW | 11/12→8/12 | 1→4 | 0/6→0/6 | 0/0→0/0 | 1/12→0/12 | —→— | 34→35 | 1621.8→1212.9 |
   | AutoSplice | 9/12→6/12 | 1→4 | 1/6→1/6 | 0/6→2/6 | 0/6→1/6 | 0→0.1430 | 30→34 | 966.7→957.5 |
   | Columbia | 11/12→8/12 | 0→4 | 0/6→0/6 | 5/6→4/6 | 0/6→0/6 | 0.8160→0.6532 | 28→31 | 1053.3→772.6 |
   | EditBench | 12/12→10/12 | 0→2 | 0/0→0/0 | 4/6→4/6 | 3/6→1/6 | 0.2397→0.2195 | 35→34 | 1453.9→1096.7 |

   - 改判分类：总体**改对 0**；**改错 1**（`autosplice__51724__authentic`，
     旧 Real/Uncertain → 新 Fake/Tampered，只调 probe+trufor，用 TruFor
     区域 0.715/可靠性 0.475 + “镜片反射光学不匹配”升级为局部编辑，
     是新版唯一真图误报）；**明确结论→弃权 13**（9 张真图：
     e283dbf2、0879、62b0de4a、0858、0824、41587 authentic、55762
     authentic、Columbia sub_11/sub_04 authentic；2 张编辑：
     Columbia sub_18 edited、EB 110 edited；2 张生成：SD14 977、
     EB 016 original）；**错误之间变化 3**（67476 authentic
     Fake→Uncertain，3aac Fake/Tampered→Uncertain/Not，Columbia
     sub_15 edited Real/Not→Uncertain/Uncertain）。
   - 原因：低 PROBE 已不再建立 Real，模型需要靠局部 Not tampered 或
     视觉证据建立 Real；实际中它常把局部写成 Uncertain（“没有具体内容
     变化”），于是总体 Uncertain。新版有 **9 条**记录在已测
     probe/trufor/pim 后仍写“局部未测量/无局部工具测量/局部编辑未
     验证”（旧版 1 条），report 与 tool_status 矛盾，直接造成一批
     本可判 Real/Not tampered 的样本弃权。PIM 调用 39→46，但 PIM
     无图像级分数、无可靠性，模型常写“局部证据不足”。水印方面，
     EB 024/045/016 的旧局部误报被压掉或降为 Uncertain，但
     `EB 081 original` 新版把右下角水印响应判成局部 Tampered，仍是
     新的水印误报。`51724` 则是去掉低 PROBE 的 Real 支撑后，用中等
     可靠性局部响应反向过冲。
   - 局限：旧 Base 为 `41cb7b67`、RTX 4080 SUPER 31.48 GiB、提示词
     `95344298668892b8`；新版为 RTX 4090 49,140 MiB、提示词
     `375f8f852ee4d4c0`。两组共享专家缓存、贪心/非 thinking 和同一
     LAST CHECK/candidate_exclusion 开关，但硬件和提示词都不同，
     不是纯受控实验；§14.107 的 12 图 Base 跑在 vGPU-48GB，不能与本轮
     逐图强行对齐。
   - 产物：`sft_data/deep60_newbase_20261208/run_config.json`、
     `samples_60.json`、`manifests/`、`batch{1,2}/records.json|jsonl`、
     traces、日志；`old_records.json`、`new_records.json`；
     `comparison/{summary.json,per_image.json,per_image.csv,report.md,
     analysis.md,changes.md,cases.md,findings.md}`。逐条原文和 trace
     在 `changes.md`/`cases.md`。
   - 本轮不重跑旧版、不改推理规则、不启动固定三专家/单专家对照/
     合并 main/新一轮 SFT。

   本轮代码/结果提交 `15988977`，推送
   `origin/exp/sft-deep-evidence-20261206`。

### 14.109 2026-12-08 §14.100 深判 Base 合入 main

从最新 `origin/main` `cd2e0f20` 建集成分支
`integration/14.100-base-20261208`，以 `41cb7b67`（§14.100 实际运行
版本）为运行参照，把该版本的深判运行代码、配置和对应测试合入 main。
`cd2e0f20` 同时是 `origin/main` 与 `41cb7b67` 的 merge-base，main 在
分叉后没有独立提交，因此没有会覆盖 §14.100 复现的 main 侧差异；
§14.100 的结果提交 `86972a32` 只作为实验记录引用，不把其分析脚本和
批量 trace 合入。

纳入的运行改动：`mllm/message_builder.py`、`mllm/mock_client.py`、
`state_machine/{candidate_policy,controller,evidence_tokenizer}.py`、
`utils/{coverage,eval_overall_truth,final_v2,joint_verdict,score_semantics}.py`、
`experts/{capability_registry,score_semantics}.json`，以及 §14.100 使用的
深判评测入口 `scripts/run_deep_eval7.py`。对应测试 13 个：
`test_candidate_followups`、`test_coverage`、`test_deep_local_hint`、
`test_dual_expert_loop`、`test_fast_real_guard`、`test_last_check_dedup`、
`test_local_evidence_review`、`test_message_builder`、
`test_overall_truth_schema`、`test_probe_band_wording`、
`test_request_mode_prompt`、`test_shared_first_look_last_check`、
`test_slim_conversion`。两个读取 §14.97 deep60 trace 的测试在 trace
不在 main 时跳过，原因是这些批量 trace 按要求留在实验分支。

未纳入：§14.101 之后的 PROBE 投递改写、v2/v2b/v2c SFT 候选与 LoRA、
训练/审核产物、批量 trace，以及只服务 SFT/审核构建的脚本。

选版依据：§14.100 总体判对 53/60、弃权 3；§14.108 总体判对 39/60、
弃权 19，其中 9 张原先判对的真图转为弃权，因此当前 Base 仍以
`41cb7b67` 为准。新版局部结果作为后续参考保留：局部 Tampered
9/18→10/18，未编辑局部误报 6/42→2/42，定位 IoU 0.352→0.339；PROBE
证据措辞和结案策略留到后续调整。

验证：深判提示词哈希 `95344298668892b8`，与 §14.100 run_config 一致；
深判入口、提示词、专家证据投递和结案逻辑的定向回归 161 passed,
2 skipped；全量 `pytest -q` **1841 passed, 6 skipped, 0 failures**。
待处理问题见 `KNOWN_ISSUES.md` G1–G3。本轮不重跑 60 图、不启动 SFT；
下一轮在合入的 Base 上补固定三专家和单专家对照，之后再开展新的 SFT。

集成提交 `e6abd761`（运行时）和 `888dc758`（计划/问题清单），main 合并
提交 `7cca7ce1`；合并后在 main 上复跑全量 `pytest -q` 仍为
**1841 passed, 6 skipped, 0 failures**。

### 14.110 2026-12-08 合入 Base 的 60 图四臂完整对照

从 `7ee303e7` 开评测分支 `exp/base-eval-20261208`，复用 §14.100 锁定
的原 60 张 JPEG-q95、真值、掩码和 baseline60 专家缓存，对当时 main
合入的 §14.100 Base 做四臂对照：自主快判、固定三专家深判、复用
§14.100 的自主深判，以及独立的 PROBE/TruFor/PIM 单专家 60 张。
本轮只评测和分析，不改推理规则、不启动 SFT。完整逐图记录、批量
trace 和评测脚本留在实验分支 `exp/base-eval-20261208`（结果提交
`f0ae91f1`），main 只保留本节结论和产物入口。

1. **自主快判（恢复前）**：当前 main 默认快判配置实跑 60 张，
   `request_mode=fast`、tools=probe/trufor/pim、FIRST LOOK=false、
   fast_real_guard=false、fast_first_look=false、LAST CHECK=false、
   greedy、non-thinking、`max_new_tokens=1024`，同一专家缓存。两批
   各 30/30、0 failures；合计 **40/60（0.667）**、弃权 **18**、真图
   误报 **1/24**、整图生成底图判 Fake 20/24、纯整图生成 15/18、
   生成底图+编辑 5/6、真实底图编辑 11/12；93 次调用、1423.7 s、
   一次调用判对 30；首调 probe 53 / trufor 6 / pim 1。
2. **固定三专家深判**：脚本按 PROBE→TruFor→PIM 各取一次真实证据，
   再交给同一 Base Qwen 结案；LAST CHECK=true、
   candidate_exclusion=on、greedy、non-thinking、1024。两批各 30/30、
   0 failures，每张固定三次调用；合计 **52/60（0.867）**、弃权 3、
   真图误报 3/24、整图生成底图判 Fake 21/24、局部 Tampered
   **14/18**、IoU **0.542**、未编辑局部误报 **10/42**；180 次调用、
   3720.2 s。
3. **自主深判**：直接复用 §14.100 在 `41cb7b67` 上的 60 条实测记录
   （该组是历史 RTX 4080 记录，耗时不可与新版直接比较）：
   **53/60（0.883）**、弃权 3、真图误报 2/24、局部 Tampered 9/18、
   IoU 0.352、未编辑局部误报 6/42；157 次调用、6262.3 s。
4. **五数据集判对/弃权**：GenImage 快 7/5、深 10/1、固定 10/1；
   MNW 9/3、11/1、10/1；AutoSplice 7/4、9/1、10/1；Columbia
   8/3、11/0、11/0；EditBench 9/3、12/0、11/0。局部：AutoSplice
   深 0/6（IoU 0）、固定 5/6（0.554）；Columbia 深 5/6（0.816）、
   固定 5/6（0.816）；EditBench 深 4/6（0.240）、固定 4/6（0.257）。
5. **单专家**：PROBE 纯整图生成 17/18 ≥0.5、生成底图+编辑 5/6、
   真实底图编辑 5/12、真图 3/24 ≥0.5（0857/44747 auth/67476 auth）；
   TruFor score≥0.5 12/18，map 候选框 IoU≥0.1 **16/18**、IoU
   0.574、mask IoU 0.513，未编辑 score 误报 3/42（真图 2、未编辑
   生成 1）；PIM map 候选框 IoU≥0.1 **14/18**、IoU 0.515、mask IoU
   0.426，未编辑高响应面积均值 0.081（中位 0.032），无图级分数。
6. **典型错例**：专家没测到 `EB 045 edited`（TruFor 0.191/PIM IoU
   0.088）；专家定位没覆盖 `55762 edited`（TruFor 0.858 但 IoU
   0.041）；Agent 没调用最强证据 `67476 edited`（PIM IoU 0.874，
   自主组只调 probe→trufor）；模型没采纳 `41587/44747/63067/
   EB 024 edited`（TruFor/PIM 已返回覆盖真值区的响应）；高 PROBE
   真图 `67476 authentic` 三臂均误报 Fake；Imagen 水印
   `EB 024 original` 两组深判都判局部 Tampered。
7. **环境与产物**：快判/固定深判跑在 RTX 4090 49,140 MiB，自主深判
   是 §14.100 在 RTX 4080 SUPER 31.48 GiB 上的历史记录；三组共享
   baseline60 专家缓存。Columbia 12 张路径按 §14.100 manifest 改写到
   `../innovation_project_baseline60/...`，单专家使用
   `samples_60_normalized.json` 才覆盖全部 60 张。
   - 产物在 `exp/base-eval-20261208`：`sft_data/base_compare60_20261208/
     run_config.json`、`samples_60_normalized.json`、
     `autonomous_fast/batch{1,2}/`、`fixed_deep/batch{1,2}/`、
     `autonomous_deep/{records,verdict_regions}.json`、`experts/`、
     `comparison/{summary.json,per_image.json,per_image.csv,report.md,
     analysis.md,cases.md,error_types.json}`。
   - 脚本：`scripts/run_fast_eval60.py`、
     `scripts/run_single_experts60.py`、`scripts/compare_base_arms60.py`。
   - 结论：自主深判总体最好（53/60），固定深判局部召回最高
     （14/18、IoU 0.542）但局部误报 10/42；恢复前快判最快但 18 弃权、
     1 张真图误报。单专家 TruFor 局部定位最强（16/18、0.574），PIM
     次之（14/18、0.515），PROBE 对整图生成强、对真实底图局部编辑
     几乎无能力。该轮快判结果成为 §14.111 恢复对照的“恢复前”一臂。

### 14.111 2026-12-08 快判恢复 §14.84 并合入 main（深判保持 §14.100）

从最新 `origin/main` `d5d95a3b` 建集成分支
`integration/14.110-fast-restore-20261208`，把 `exp/base-eval-20261208`
`cbb2524b` 中已验证的快判恢复运行代码和对应测试合入 main。快判恢复
§14.84（`7dc5f54c`，运行时 `52785626`）的系统提示、PROBE 证据措辞、
局部专家返回后的提示和低 PROBE `Real` 复核文案；深判继续使用
§14.100（`41cb7b67`）。两种模式共用三个专家、工具执行和顶层动作
解析；评测脚本、批量 trace 和完整逐图结果留在实验分支。

1. **纳入 main 的运行改动**：
   - 新增 `mllm/legacy_fast_policy.py`：冻结 §14.84 fast 提示的四个
     片段（PROBE action、`REAL`、规则 7、规则 10/11）和三条 PROBE
     阅读说明；`restore_fast_prompt()` 只替换这些块，缺少 probe 的
     fast 提示跳过 PROBE action 替换，其他块缺失时报错。
   - `mllm/message_builder.py`：提示组装完成后仅 `request_mode="fast"`
     调用 `restore_fast_prompt()`；deep 路径不变。
   - `state_machine/evidence_tokenizer.py`：`model_visible()` 增加
     `request_mode`（默认 `deep`）。fast + probe 使用旧的方向句
     （`Real` / `AI-generated`）、旧高/低分说明和通用五档 note；deep
     PROBE 继续使用 §14.100 的 `raw_band_notes` 五档说明。
   - `state_machine/controller.py`：`_state_line()` 接收 `request_mode`，
     状态行、`_whole_measurement_low` 和三条证据投递路径都传入当前
     模式；fast 恢复两条旧文案——低 PROBE `Real` 复核的
     `PROBE 低分只支持真实拍摄倾向…` 和局部工具返回提示的
     `低 PROBE 只支持拍摄来源…`；deep 文案不变。
   - `main.py`：正常入口 `build_pipeline()` 的 `candidate_exclusion`
     默认值改为按模式解析（`None` → deep=True、fast=False），显式
     True/False 仍可覆盖；`first_look`、`fast_first_look`、
     `last_check` 的默认 False 保持不变，因此正常快判入口与 52/60
     配置一致，深判仍保留 §14.100 的 candidate_exclusion=True 默认。
   - 测试：新增 `tests/test_legacy_fast_policy.py`（含正常 fast 入口
     默认开关回归），更新 `tests/test_fast_real_guard.py`、
     `tests/test_request_mode_prompt.py` 的 fast 文案断言。
   - `experts/score_semantics.json` 逐项核对后保留 §14.100 版本：它仍是
     deep PROBE 五档 note 和方向规则的唯一来源；fast 的模型可见措辞
     在 tokenizer 的 legacy 分支覆盖，不经过该文件的 `prompt_note`。
2. **一致性核对**：fast 提示
   `build_forensic_prompt(("probe","trufor","pim"), "fast")` 哈希
   **`7d4bfa117fab7a84`**，与 §14.84 运行版本逐字一致；deep 默认提示
   哈希 **`95344298668892b8`**、deep 三专家子集哈希
   **`58355f92451b7248`**，与 §14.100 一致。deep 代表性 PROBE 证据包
   仍含五档 note（`大幅减弱整图 AI 生成嫌疑`）和 `lower bins weaken`
   阅读句；fast PROBE 证据包回到 `A low score points to Real` 和通用
   五档 note。
3. **复跑与结果**：同一批 60 张 JPEG-q95、同一 Base
   `Qwen3-VL-8B-Instruct@0c351dd0`、BF16、greedy、non-thinking、
   `max_new_tokens=1024`、同一 baseline60 专家缓存，FIRST LOOK /
   LAST CHECK / fast_real_guard / fast_first_look 均关闭；
   `candidate_exclusion=false` 与 §14.84 快判口径一致。最终组两批各
   30/30、0 failures，跑在 RTX 4090 49,140 MiB：
   - **52/60（0.867）**、弃权 **2**、真图误报 **4/24**、整图生成
     底图判 Fake 23/24、纯整图生成 17/18、生成底图+编辑 6/6、真实
     底图编辑 10/12；93 次调用（均值 1.55）、一次调用判对 32、
     端到端 **1242.3 s**；首调 probe 55 / pim 2 / trufor 3。
   - 五数据集判对/弃权/真图误报：GenImage 11/0/1、MNW 10/1/1、
     AutoSplice 9/0/2、Columbia 11/0/0、EditBench 11/1/0。Fake 分项：
     GenImage 整图 6/6；MNW 6/6；AutoSplice 真实底图编辑 5/6；
     Columbia 5/6；EditBench 纯生成 5/6、生成底图+编辑 6/6。
   - 与恢复前对照：总体 **40/60 → 52/60**、弃权 **18 → 2**、真图误报
     **1/24 → 4/24**；与 §14.84 的 51/60、弃权 3、4/24 同一量级且
     略优。
   - 11 张原先 `Real→Uncertain` 的真图：回到 `Real` **10/11**，仍
     `Uncertain` 0，改判 `Fake` **1**（`eb70b946`）。重点样本：
     `3aac` Uncertain→Real→**Real**、`41587 authentic`
     Uncertain→Real→**Real**（均保住）；`41587 edited`
     Real→Fake→**Real**（丢失，旧文案把低 PROBE 重新当作 Real 倾向，
     压过同区 TruFor 证据）。
   - 开启候选开关的首跑（同恢复提示、`candidate_exclusion=true`）为
     **54/60、弃权 1、真图误报 3/24**；逐条检查 60 条 trace，
     `candidate_followup_hints` 均为空，没有出现额外候选提示。该组
     保留为运行记录，不作为最终配置；最终组按 §14.84 口径关闭该开关。
   - 其他错误：真图误报 `eb70b946`、`0857`、`44747 authentic`、
     `67476 authentic`（后三张为高/中 PROBE 单调用回归）；`0879`
     Real→Uncertain、`Columbia sub_15 edited` Real、`EB 016 original`
     Fake→Uncertain。没有“专家没测到/Agent 没调用”类新问题；快判
     不输出局部框。
4. **验证**：定向回归（legacy fast policy、fast real guard、
   request-mode prompt、toolbox、g8 entry、candidate followups）
   **85 passed**；main 全量 `pytest -q` **1844 passed, 6 skipped,
   0 failures**。
5. **产物与提交**：实验分支 `exp/base-eval-20261208` 的 `cbee7238`
   （运行代码、测试、最终组和配置对照）与 `cbb2524b`（实验计划/日志）。
   逐图产物在 `sft_data/base_compare60_20261208/
   autonomous_fast_legacy/batch{1,2}/`、
   `autonomous_fast_legacy_ceon/`、
   `comparison_fast_legacy/{summary.json,per_image.json,per_image.csv,
   report.md,analysis.md,cases.md}`。§14.110 的完整四臂对照仍在同一
   实验分支的 `sft_data/base_compare60_20261208/comparison/`。
6. **结论**：快判恢复后 52/60、弃权 2，明显好于恢复前的 40/60、弃权
   18；代价是真图误报回到 4/24，且 `41587 edited` 从 Fake 退回 Real。
   这两项是 §14.84 文案的已知代价，不是新引入的代码缺陷。合入本版，
   深判保持 §14.100 不变；投递修复与 SFT 留到后续。若后续更看重低
   误报而非低弃权，应另立实验对照，不回退本轮快判默认。

### 14.112 2026-12-08 200 图三组 Agent 基线（投递与 SFT 前）

从 `main` `9cf334a3` 开评测分支 `exp/base200-baseline-20261208`，锁定
200 张全新 JPEG-q95 五数据集清单，固定当前 main 的推理逻辑，建立投递
改动和下一轮 SFT 之前的基线。本轮只评测，不改运行时、不启动 SFT；
评测脚本、图片、掩码、专家缓存和批量 trace 均留在评测分支，main
只收本节文档。

评测分支固定提交 **`3d684271`**（结果提交 `3c1f2be2`，清单锁定
`176b0368`）：

- 分支：<https://github.com/nexipher/innovation_project/tree/exp/base200-baseline-20261208>
- 固定提交：<https://github.com/nexipher/innovation_project/commit/3d684271>
- 清单：`sft_data/five_dataset_200_20261208/samples_200.json`
  （[JSON](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/samples_200.json)，
  [CSV](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/samples_200.csv)，
  [selection.md](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/selection.md)）
- 运行配置：`run_config.json`
  （[link](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/run_config.json)）
- 逐图结果：`comparison/per_image.json` / `per_image.csv`
  （[JSON](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/per_image.json)，
  [CSV](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/per_image.csv)）
- 汇总：`comparison/summary.json`、`report.md`、`analysis.md`、`cases.md`
  （[summary](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/summary.json)，
  [report](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/report.md)，
  [analysis](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/analysis.md)，
  [cases](https://github.com/nexipher/innovation_project/blob/3d684271/sft_data/five_dataset_200_20261208/comparison/cases.md)）

1. **选图**：GenImage 20 纯生成（8 个生成器）+ 20 Real；MNW 20 纯生成
   （4 个生成器各 5）+ 20 DIV2K Real；AutoSplice 20 对同源
   authentic+forged；Columbia 20 authentic + 20 spliced；EditBench
   20 对生成底图 original+edited。共 200 张，真值 80 Real / 120 Fake；
   纯生成 60、真实底图编辑 40、生成底图再编辑 20。
2. **排除与锁定**：扫描 27 个 worktree/评审 bundle 下 3,615 个实际
   运行记录、选中清单、训练清单和审核处置文件；按源图单位排除
   GenImage 7,677、MNW 103、AutoSplice 234 个 test base、Columbia
   37 个 stem、EditBench 43 对。选中样本与旧 60 图、旧 200 图重叠为 0。
   四批各 50 张，每批每个数据集 10 张、类别 5+5；所有组使用同一清单、
   顺序、真值和掩码，掩码仅离线评分。
3. **运行配置**：同一 RTX 4090 49,140 MiB、同一 Base Qwen
   `0c351dd0`、BF16、greedy、non-thinking、`max_new_tokens=1024`、
   无 LoRA；专家每张图先生成一次原始输出，TruFor/PIM 原始缓存和
   PROBE 预计算缓存供三组按实际调用取用。

   | 组 | request_mode | FIRST LOOK | LAST CHECK | candidate_exclusion | 工具 |
   |---|---|---:|---:|---:|---|
   | 自主快判 | fast | 关 | 关 | 关 | probe/trufor/pim，自主调用 |
   | 自主深判 | deep | 关 | 开 | 开 | probe/trufor/pim，自主调用 |
   | 固定三专家深判 | deep | 关 | 开 | 开 | 固定 probe→trufor→pim 各一次 |

4. **三组总表（弃权计入 200 分母）**：

   | 指标 | 自主快判 | 自主深判 | 固定三专家深判 |
   |---|---:|---:|---:|
   | 总体判对 /200 | **160 (0.800)** | **156 (0.780)** | **166 (0.830)** |
   | 弃权 | 19 | 17 | 2 |
   | 真图误报 /80 | 10 | 9 | 15 |
   | Fake 检出 /120 | 94 | 93 | 101 |
   | 纯生成检出 /60 | 50 | 50 | 50 |
   | 真实底图编辑检出 /40 | 33 | 32 | 39 |
   | 生成底图再编辑检出 /20 | 11 | 11 | 12 |
   | 局部 Tampered /60 | — | 28 | **50** |
   | 局部弃权 /60 | — | 16 | 1 |
   | 局部误报 /140 | — | **12** | **42** |
   | 局部 IoU（bbox） | — | 0.320 | **0.490** |
   | 专家调用 | 329 | 532 | 600 |
   | 一次调用判对 | 88 | 2 | 0 |
   | 端到端耗时 | 4271.2 s | 16045.8 s | 11553.3 s |

   四批均 200/200 完成，专家、快判、自主深判、固定深判全部
   **0 failures**。专家 fresh 推理合计约 37 min（PROBE 均值 0.65 s、
   TruFor 10.18 s、PIM 0.23 s）；三组 Agent 端到端合计约 8.9 h。

5. **单专家（各自口径）**：

   | 专家 | 口径 | 结果 |
   |---|---|---|
   | PROBE | 图级分数 ≥0.5 | 纯生成 **50/60**；真实底图编辑 14/40；整图生成（纯生成+生成底图）61/80；真图误报 8/80 |
   | TruFor | score≥0.5；map≥0.5 候选框 IoU≥0.1 | score 39/60；map 候选框 **54/60**；bbox IoU **0.504**、mask IoU 0.445；未编辑 score 误报 16/140 |
   | PIM | map≥0.5 候选框 IoU≥0.1（无图级分数） | map 候选框 **49/60**；bbox IoU **0.514**、mask IoU 0.448；未编辑高响应面积均值 0.064（中位 0.027） |

   60 张编辑图里 TruFor/PIM 能覆盖 49–54 张，但自主深判只把 28 张写成
   局部 Tampered；瓶颈主要是模型采纳，不是专家没测到。

6. **五数据集（判对/弃权/真图误报）**：

   | 数据集 | 快判 | 自主深判 | 固定深判 |
   |---|---|---|---|
   | GenImage | 39/0/1 | 36/4/0 | 36/0/4 |
   | MNW | 36/3/0 | 37/2/0 | 36/1/1 |
   | AutoSplice | 31/2/5 | 28/3/5 | 34/0/5 |
   | Columbia | 31/2/4 | 32/1/4 | 35/0/5 |
   | EditBench | 23/12/0 | 23/7/0 | 25/1/0 |

   局部（自主/固定）：AutoSplice 7/20→**19/20**、IoU 0.164→**0.467**；
   Columbia 17/20→**20/20**、0.663→**0.739**；EditBench 4/20→**11/20**、
   0.132→**0.264**；GenImage 无编辑图、局部误报 1/40→14/40；MNW
   0/0、局部误报 0/40→13/40。

7. **重点对照**：
   - 快判 329 次调用，自主深判 532 次、固定深判 600 次；快判分别少
     **203** 次（-38%）和 **271** 次（-45%），一次调用判对 88 / 2 / 0。
   - 固定深判把局部检出从 **28/60 提高到 50/60**，IoU 0.320→0.490；
     局部误报从 **12/140 增至 42/140**。相对自主深判挽回 23 张漏检、
     丢失 1 张、新增 33 张局部误报、移除 3 张误报。
   - AutoSplice 20 张编辑图：自主深判 correct 7、专家没测到 2、
     Agent 没调用 0、**模型没采纳 11**；固定深判 correct 19、专家
     没测到 1、Agent 没调用 0、模型没采纳 0。唯一剩余
     `autosplice__41734__edited` 是两位专家都没有强证据的样本。
   - EditBench 生成底图仍是共同弱点：固定深判 25/40，其中 14 张判
     Real、1 张 Uncertain；20 张生成原图有 10 张局部误报。部分样本
     带有 `Imagen` / `Parti ImagenSR` 水印，固定深判在
     `eb_gen_111_sawfish__original` 把水印高响应写成局部 Tampered，
     在 `eb_gen_073_dog__edited` 又把水印当作局部编辑的自然解释，
     水印处理不一致。
   - 三组真图误报均以 AutoSplice authentic 为主（各 5 张）；Columbia
     authentic 固定深判 5 张、快判/自主 4 张。

8. **结论**：快判最便宜（329 次调用、4271 s），固定深判总体最高
   （166/200）且局部召回最高（50/60），但真图误报 15/80、局部误报
   42/140；自主深判总体 156、局部 28/60、局部弃权 16，未超过快判。
   下一轮优先处理：（a）模型对已返回同区 TruFor/PIM 强证据的采纳
   （AutoSplice 11 张没采纳）；（b）固定三专家在 GenImage/MNW 未编辑
   图上的局部误报（新增 26/80）；（c）EditBench 生成底图的总体真假、
   generated original 的局部误报和水印处理。本轮固定 main 推理逻辑，
   不改投递、不改结案规则、不启动 SFT。

## §14.127 深判新 Base 整合与 60 图回归（2026-12-12）

1. **新分支与基线**：从最新 `origin/main`（`c6a644dc`）建立
   `codex/deep-base-integration`；以 §14.113.2 运行时（`9787587f`）的深判提示、
   局部采纳/补测/结案策略和 PROBE/TruFor/PIM 自主工具池为基线，选择性迁入
   §14.113.1 的候选归属、稳定候选 ID、TruFor/PIM 自有候选与分数分档。
   快判提示、投递和默认配置保持 main 不变；不合并整个
   `codex/deep-evidence-review` 实验分支。

2. **工程修复（与实验策略分开）**：
   - §14.117 证据路径稳定化：模型可见 `visual_artifacts` 只给 basename，
     trace/内部 token 保留完整路径；不迁入 Thinking 推理改动。
   - §14.121 最终标签一致性：每次采纳最终裁决前检查
     `local_manipulation=Tampered → verdict=Fake`，独立于 LAST CHECK 和反馈去重；
     有预算时只让 MLLM 重写结案，不执行新工具；预算耗尽仍冲突时记录
     `verdict_validation_failed` 并保留原始输出，不静默改标签。
   - §14.124 专家候选裁剪对齐：TruFor/PIM 的原图、异常图和可靠性图使用专家
     实际候选区域裁剪；不迁入 25% 外扩、空间分析提示或可靠性四档。

3. **明确不迁入**：§14.114/§14.115 的控制器精简/提示压缩、Thinking 实验、
   §14.119 实验提示、§14.124 的 25% 上下文/整物体/三层空间提示、§14.125 的
   可靠性采纳与 PIM 触发提示。保留其历史数据，不把实验分支直接合并。

4. **60 图回归**：原 60 张 JPEG-q95 开发图，Qwen3-VL-8B-Instruct 原版 Base，
   greedy、non-thinking、max_new_tokens=1024；PROBE/TruFor/PIM 自主调用，
   FIRST LOOK off、LAST CHECK on、candidate_exclusion on、上下文外扩 0；
   复用 baseline60 专家缓存，只重新执行 MLLM 决策。记录 GPU、配置、实际提示词、
   代码版本、耗时和失败。

5. **对照与交付**：按 sample_id 读取 §14.100/§14.113.1/§14.113.2/§14.113.4/
   §14.115（§14.120 完整 60）和本轮原始 records，不重跑历史版本；报告总体/
   局部/五数据集/工具调用/PIM 复核/LAST CHECK/校验/性能，并列出相对 main 和
   §14.113.2 的新增判对、误报、弃权、局部检出及定位变化。同步列出固定三专家、
   单 PROBE、单 TruFor、单 PIM 的已有 60 图结果作为参考。
   保存 records/traces/run config/prompt/comparison/report，更新 plan、
   KNOWN_ISSUES、操作日志，提交推送；**本轮停止，不合并 main，不跑 200/训练/
   SFT，不改 synthesis**。

### §14.127 代码整合（已完成，60 图结果见下）

- 新分支 `codex/deep-base-integration` 从 `origin/main` `c6a644dc` 建立；没有合并
  `codex/deep-evidence-review` 整个实验分支。
- 选择性迁入：
  - `522ef571` / `07cfd838`：§14.113.1 候选归属、稳定候选 ID、TruFor/PIM 自有候选
    与分数/可靠性分档；
  - `ee3ceac3`：§14.113.2 深判局部采纳、补测与结案；
  - `d0484039`：本分支整合提交，加入 §14.117 basename 证据路径（仅 deep）、
    §14.121 最终标签一致性门和 §14.124 专家候选裁剪（仅 deep）；
  - `cde5813c`：run_deep_eval7 记录 `suspicious_regions`。
- 快判核对：`build_forensic_prompt(("probe","trufor","pim"), "fast")` 仍为
  **27,754 chars / `7d4bfa117fab7a84`**，与 main 一致；fast 的
  `visual_artifacts` 仍保留原路径，视觉裁剪仍使用模型 bbox，basename/候选锚定仅 deep。
- 深判提示：**41,654 chars / `c5236351e347a021`**，即 §14.113.2 提示主体；
  FIRST LOOK 关闭、LAST CHECK/candidate_exclusion 开启；未迁入 §14.114/§14.115
  精简、Thinking、§14.119/§14.124 空间提示、§14.125 可靠性策略。
- 最终校验：每次采纳 deep 最终裁决前检查 `local Tampered → verdict Fake`；
  独立于 LAST CHECK/去重；有预算时只让 MLLM 重写，校验轮拒绝新工具调用；
  预算耗尽记录 `verdict_validation_failed` 并保留原始标签。定向测试 5 项通过。
- 快判、专家投递默认配置未改；共享测试与新增集成测试通过（完整 pytest 在
  60 图结束后补跑）。

### §14.127 60 图结果（2026-12-12）

60/60 完成，0 runtime failures；batch1 30/30（19:20:23–20:32:54，
4340.8 s），batch2 30/30（20:33:11–21:37:30，3850.0 s）。统一口径结果：

| arm | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | IoU | 同时判对 | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 0.3516 | 33/60 | 157 | 6262.3 |
| §14.113.1 | 53/60 | 4 | 1/24 | 32/36 | 8/18 | 2/42 | 0.3244 | 36/60 | 138 | 6025.6 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | 11/18 | 2/42 | 0.4331 | 41/60 | 127 | 8030.6 |
| §14.113.4 | 48/60 | 7 | 3/24 | 30/36 | 10/18 | 4/42 | 0.4719 | 35/60 | 132 | 8037.9 |
| §14.115/§14.120 | 47/60 | 10 | 1/24 | 29/36 | 9/18 | 0/42 | 0.3912 | 20/60 | 106 | 3788.3 |
| **§14.127** | **53/60** | **4** | **1/24** | **33/36** | **8/18** | **3/42** | **0.3432** | **32/60** | **133** | **8190.7** |

- 总体：与 main 持平，较 §14.113.2 +2、较 §14.115 +6；真图 FP 1/24，
  为六臂最低档；弃权 4。
- 局部：T 8/18、编辑弃权 7/18、未编辑判对 25/42、未编辑弃权 14/42、
  未编辑局部 FP 3/42；IoU 0.3432。已采纳的 8 张局部 T bbox 平均 IoU
  0.7723（main 0.7032、§14.113.2 0.7087），**定位质量最好但覆盖不足**；
  总 IoU 偏低主要是 10 张编辑图缺失预测记 0。
- 同时判对 32/60，低于 main 33 和 §14.113.2 41；相对 main 新增判对 2
  （Glide、3aac）、新增判错 2（51724 authentic、eb016 original）、
  新增弃权 2（同两张）；新增局部 T 0、局部 T 丢失 1（eb110 edited）、
  新增局部 FP 2（Glide、eb026 original）、移除局部 FP 5。
- 相对 §14.113.2：新增判对 3（Glide、0858、0824）、新增判错 1（0857）、
  新增弃权 1（0857）；新增局部 T 0、局部 T 丢失 3（44747 edited、
  67476 edited、eb024 edited）、新增局部 FP 2（836、Glide）、移除 1
  （0824）；IoU 明显下降 2 张（44747 .8053→0、eb024 .6443→0）。
- 五数据集：GenImage 12/12（局部 FP 2/12）、MNW 11/12（局部 FP 0/12）、
  AutoSplice 8/12（局部 T **0/6**、IoU 0、真图 FP 1）、Columbia 11/12
  （局部 T 5/6、IoU 0.8155）、EditBench 11/12（局部 T 3/6、IoU 0.2142、
  局部 FP 1）。AutoSplice/EditBench 是局部召回退化的主因。
- 工具：首调 probe 57、trufor 3、pim 0；总调用 133（单/双/三专家
  2/43/15），局部覆盖 60/60。PIM 15 次，全部 TruFor→PIM；PIM 首调 0、
  PIM→TruFor 0；PIM 样本总体 13/15（main 13、113.2 12），但局部 T 只 1。
- LAST CHECK 59/60（Columbia sub04 edited 3 轮结案未触发），反馈后补测
  55；最终冲突 0、局部降级 0、校验失败/纠正 0。校验门本轮未被冲突触发。
- 性能：304 轮、157,694 tokens、截断 18、格式重试 20；总耗时 8190.7 s，
  平均 136.5 s/图；峰值显存 28.52 GB。5 张 7 轮、13 张 6 轮；Glide 在
  第 7 轮采纳 PIM-only `.8376`（无 reliability），局部结案复核因预算
  未触发，成为局部 FP 之一。
- 关键错例：44747 edited 的 TruFor `[641,370,887,544]`
  （0.9030/0.8142）被“红熊猫自然毛发”解释掉；41587 edited
  `[742,0,1000,193]`（0.8768/0.7765）被“出租车自然结构”解释掉，且总体
  仍 Real；67476 edited 的 TruFor 0.7504/0.4145 + PIM 0.8503/0.7905
  同区仍 Uncertain；55762（0.8539/0.5455）和 eb024（0.7985/0.4352）
  被可靠性强档阈值挡住。证据、raw final 与逐图变化见
  `sft_data/deep_base_14127_20261212/analysis/{errors.md,cases.md,conclusion.md}`。
- 参考：§14.110 固定三专家 52/60、弃权3、真图FP3/24、局部T14/18、
  IoU .542、局部FP10/42、180调用；单 PROBE 整图生成底图 22/24 ≥.5、
  真图 3/24 ≥.5；单 TruFor 局部 score≥.5 12/18、bbox IoU .574、
  未编辑 score FP 3/42；单 PIM bbox IoU≥.1 14/18、IoU .515、
  未编辑高响应面积均值 .081。
- 验证：fast prompt 仍 `7d4bfa117fab7a84`（27,754 chars），deep prompt
  41,654 chars / `c5236351e347a021`；`pytest -q` **1865 passed,
  6 skipped**。
- **合入建议：本轮暂不合入 main。** 总体仅与 main 持平；同时判对
  32 < 33、局部 T 8 < 9、IoU 0.343 < 0.352；相对 §14.113.2 虽然总体
  +2，但同时判对 41→32、局部 T 11→8、IoU 0.433→0.343，且 AutoSplice
  局部 T 0/6。保留 `codex/deep-base-integration` 分支与全部产物，下一轮
  优先修复 AutoSplice/EditBench 强候选采纳、可靠性阈值、7 轮预算和
  截断/重试，再重跑同一 60 图后决定合入。

## §14.128 深判结果不一致诊断（2026-12-12/13）

1. **目的与样本**：§14.113.2 → §14.127 的总体+局部同时判对从 41/60 降到 32/60。按 sample_id 取两者 both-correct 状态发生变化的 13 张（11 张退化、2 张改善），复用原 JPEG-q95、真值和专家缓存；本轮只做差异诊断，不作整体性能评价。
2. **四组**：
   - A：历史 §14.113.2（runtime `9787587f`，result `77a48d68`），复用 records/traces；
   - B：在 `/tmp/wt14128B` worktree 恢复 `9787587f`，当前 GPU 重跑 13 张；模型可见 `visual_artifacts` 精确恢复为历史路径文本（含原 session 目录），实际图片仍从当前文件读取；
   - C：当前 §14.127 代码 + 历史路径文本；
   - D：当前 §14.127 basename 路径 + 当前裁剪（复用 14.127 records）。
   B/C 用同一台机器、同一 GPU、同一软件环境；路径文本与实际图片读取路径在 runner 中分离。
3. **复现实验**：B 13/13 完成、0 failures；C 13/13、0 failures；C 重复 3 张（44747/67476/eb024 edited）3/3 完成。A 的历史 artifact 位于 `traces/evidence/`，按 sha256/尺寸与 B/C/D 对比。
4. **四组结果（13 图）**：

| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A 历史 §14.113.2 | 11/13 | 3 | 1 | 1 | **11/13** | **0.5365** | 28 | 2 | 71 | 1840.0 |
| B 当前 GPU + 历史代码/路径 | 11/13 | 3 | 1 | 1 | **11/13** | **0.5365** | 28 | 2 | 71 | 1936.6 |
| C 当前代码 + 历史路径 | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 2 | 70 | 1916.1 |
| D 当前 §14.127 | 12/13 | 0 | 0 | 10 | **2/13** | **0.0** | 28 | 2 | 65 | 1646.1 |

5. **首次分歧**：
   - **B vs A：0/13**。13 张的每一次模型调用 `prompt_text`、`raw_output`，以及局部证据三张图片的 sha256/尺寸全部相同；标签、调用数、轮次也相同。B 仅比 A 慢约 5.2%（1936.6 vs 1840.0 s）。
   - **C vs A：1/13**。唯一差异是 `eb_gen_110_gecko__original` 的首次局部判决（call 3/turn 4）：当前候选裁剪为 1229×1107，历史为 307×233；历史 `inspection_region_source=model_bbox`，当前 `anomaly_region`；三张 panel 哈希全不同。历史 Fake/Not tampered → 当前 Fake/Uncertain。其余 12 张 C 与 A 完全一致。
   - **D vs A：13/13**。12 张首次分歧只改 `visual_artifacts` 路径文本，`artifact_layout` 和三张图片哈希/尺寸不变；1 张 eb110 同时改裁剪。12 张路径样本中 10 张退化、2 张改善：局部 T 3→0、局部 FP 1→0、局部弃权 1→10、同时判对 11→2、IoU 0.5365→0；总体 11→12（2 张改善，0857 总体从 Real 退为 Uncertain）。
   - D 的首次分歧集中在 call 3（0857 为 call 4）、turn 4；路径文本差异约 96 chars，raw output 从首字符附近开始改写（首差 1–268）。
6. **环境**：当前环境为 RTX 4080 SUPER 32,760 MiB、driver 580.105.08、CUDA 12.4、torch 2.5.1+cu124、transformers 5.14.0、cuDNN 90100、attention `sdpa`、BF16、greedy、non-thinking、1024 tokens、prompt `c5236351e347a021` / 41,654 chars。§14.113.2 历史 GPU/驱动/CUDA/PyTorch/Transformers 未写入 run_meta/full60.log，标记未知；但 B 在当前环境 13/13 精确复现 A，当前环境内 C 重复 3/3 精确一致，GPU/环境不能解释本轮差异。
7. **结论**：
   - §14.113.2 在当前 GPU 上可复现（B 13/13）；GPU/推理环境不是主因。
   - 完整路径改 basename **不是无害格式变化**：它单独改变 12/13，且主要是负向（10 降 2 升）；裸 basename 不能继续用于正式深判。
   - 候选裁剪只影响 eb110（1/13）：当前裁剪把 307×233 变成 1229×1107，局部 Not→Uncertain；其余 12 张裁剪实际图片与历史相同，不能把其他退化归因于裁剪。
   - C 在 12/13 与 A 完全一致，说明最终标签一致性门、记录 schema/生成统计等工程修复在这些样本上没有改变行为；校验门本轮未触发冲突。可保留为防护/可观测性，但不能据此声称改善。
   - 路径文本影响是双向的：D 在 0824/0858 上改对，但在其余路径样本上改坏；正式方案不能用“basename 更保守”概括。
8. **正式管线建议**：模型可见路径改为稳定、样本作用域的逻辑路径（如 `evidence/{sample_id}/{evidence_id}/{role}.png`），保留目录层级，不使用 session 时间戳，也不使用裸 basename；实际文件读取走内部映射，trace 同时记录显示路径与实际路径。该路径模板必须先在 13 图 A/B/C/D 口径验证，再跑 60 图。候选裁剪需先查清 eb110 的大区域/水印覆盖，考虑面积上限或回退历史裁剪语义。**§14.127 在路径和裁剪修正前暂不合入 main。**
9. **验证**：新增 `scripts/prepare_14_128.py`、`scripts/run_deep_path_diag.py`、`scripts/analyze_14_128.py`；产物在 `sft_data/deep_base_14128_20261212/`（samples/prefixes、B/C/C_repeat3 records/traces、summary/per_sample/first_divergence/input_diff/report/conclusion）。全量 `pytest -q` **1865 passed, 6 skipped**；脚本 `py_compile` 通过。

## §14.129 匿名证据路径与新深判 Base（2026-12-13）

1. **目标**：解决 §14.128 发现的证据路径敏感性，并消除历史 full path 可能暴露类别信息的风险；建立可审计的匿名逻辑路径投递，再跑 13 图诊断和完整 60 图回归。保留 §14.127 候选裁剪、最终标签一致性校验和其他工程修复；快判不变，不改深判提示词策略、控制器规则、专家分数、阈值和调用策略。
2. **实现**：
   - `state_machine/evidence_tokenizer.py` deep 分支把 `visual_artifacts` 改为 `evidence/{evidence_id}/{role}.png`；role 只允许 `original_crop`/`anomaly_map`/`reliability_map`/`region`/`artifact`，未知 basename 落到 `artifact`，重复 role 加顺序后缀。
   - 模型可见路径不含 sample_id、原始文件名、数据集名、生成器名、`edited`/`original`/`authentic`/`spliced` 或 session 时间戳；evidence_id 为 `E-<hex>`。
   - 实际图片仍从内部 `artifact_rels` 读取；`state_machine/controller.py` 在内部 token 记录 `artifact_display_map=[{actual, visible}]`。快判仍保留完整路径。
   - 新增 `scripts/audit_14_129_paths.py` 审计 prompt_text/可见路径；新增 `scripts/analyze_14_129.py` 与 `scripts/analyze_14_129_e13.py`。代码运行提交 `03b3e255`。
3. **13 图诊断（A/B/C/D/E）**：E 使用匿名路径；A/B/C/D 复用 §14.128。结果：

| 组 | 总体 | 局部T | 局部FP | 局部弃权 | 同时判对 | IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A 历史 §14.113.2 | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 1840.0 |
| B 当前GPU+历史代码/路径 | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 1936.6 |
| C 当前代码+历史路径 | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 1916.1 |
| D §14.127 basename | 12/13 | 0 | 0 | 10 | 2/13 | 0.0 | 28 | 1646.1 |
| E §14.129 匿名路径 | 11/13 | 2 | 1 | 3 | 7/13 | 0.2706 | 28 | 1902.5 |

E 在 44747 仍 Not tampered（未恢复 T），67476/eb024 edited 恢复 T；eb110 回到 Not（C/D 为 Uncertain）；Columbia sub04 authentic 新增 Fake/Tampered 真图 FP；0824/0858 保住总体改善但 0824 局部为 Uncertain。E 相对 A/D 的首次分歧均在首次局部判决（call 3，0857 call 4），12 张仅路径文本，eb110 为路径+裁剪/布局。E 的 28 条可见路径全部匿名（28/28，0 命中）。
4. **60 图完整回归**：E13 完成后直接分两批各 30 张；batch1 11:10:18–12:14:58（3870.3 s），batch2 12:15:07–13:38:36（4999.1 s），60/60、0 runtime failures。主表：

| arm | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | **53/60** | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | **11/18** | **2/42** | **1/18** | **41/60** | **.4331** | **.3817** | 127 | 8030.6 |
| §14.127 basename | **53/60** | 4 | **1/24** | 33/36 | 8/18 | 3/42 | 7/18 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| **E §14.129** | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 36/60 | .3863 | .3466 | 131 | 8869.4 |

- E 相对 main：总体 -2（53→51）、both +3（33→36）、局部T +1（9→10）、局部FP -2（6→4）、bbox/pixel IoU +.035/+.036、真图FP 2=2、弃权 +2。
- E 相对 §14.113.2：总体持平 51、both -5（41→36）、局部T -1（11→10）、局部FP +2（2→4）、IoU 下降、真图FP 2=2。
- E 相对 §14.127：总体 -2（53→51）、both +4（32→36）、局部T +2（8→10）、局部FP +1（3→4）、IoU 上升、真图FP 1→2；new_wrong 2（Columbia sub04 authentic、EditBench 045 edited），new_correct 0。
- 五数据集：GenImage 12/12（局部FP 2，both10）、MNW 11/12（both5）、AutoSplice 8/12（局部T仅1/6，IoU .0279）、Columbia 10/12（局部T5/6，新增 sub04 真图FP）、EditBench 10/12（局部T4/6，045 edited 格式耗尽）。
- 行为：首调 probe 57/trufor 3/pim 0；调用 131（单/双/三 2/45/13）；PIM 13；轮次 308、generated tokens 172,021、截断 28、格式重试 29；总耗时 8869.4 s（147.8 s/图）。**2 个 format-exhausted**：`autosplice__51724__authentic`（9 retries/9 trunc，684.5s，verdict Uncertain/local null）、`eb_gen_045_letter_style_outdoor__edited`（4/3，411.7s，Uncertain/null）；`failures.json` 均为 0，但最终无 parseable conclusion，按 Uncertain 计入指标。
- 路径审计：E60 131 evidence tokens、133 条可见路径，**133/133 匿名、0 泄漏命中**；prompt_text 无 sample_id/source_id、traces/evidence、session、.jpg、dataset 命中。E13 28/28。
5. **结论**：匿名路径投递正确且无可见标签泄漏，但 E60 总体 51/60，低于 main/§14.127 的 53；both 36 高于 main 33/§14.127 32，但低于 §14.113.2 41；局部 T 10 高于 main 9/§14.127 8，但低于 §14.113.2 11；局部 FP 4 高于 §14.113.2 2；真图 FP 2（67476 authentic 延续，sub04 authentic 新增）。2 个格式耗尽直接造成 2 张总体错误，不能接受。**E 暂不作为新深判基线，不合入 main。**
6. **历史路径泄露登记**：历史 full `visual_artifacts` 路径可能含 edited/original/authentic/spliced、生成器名、sample/session 名。受影响版本至少 §14.100 main（`41cb7b67`/`86972a32`）、§14.113.1（`fd6ed26b`）、§14.113.2（`9787587f`/`77a48d68`）、§14.113.4（`e3131957`）、§14.115/§14.120（`b4b1a02e`）、§14.127（basename，无 sample 名但路径形态本身仍有影响）。受影响范围包括上述 60 图和 §14.112 的 200 图系列及其他使用 full visual_artifacts 的深判运行。历史结果保留，**不直接认定模型利用了标签**，但这些结果不能当作“无路径信息”的干净基线；需逐版本审计并优先用匿名路径重跑关键基线。
7. **后续**：保留匿名路径、`artifact_display_map`、真实/可见路径分离、最终标签一致性门和记录 schema；先修 1024-token 格式耗尽/`local=null`，再修 AutoSplice 强候选采纳、Columbia sub04/67476 真图 FP，重跑 60；达到总体 ≥main/§14.127、both 明显高于 36、局部 T≥11、局部 FP≤2 后再讨论新基线和 main 合并。本轮不合并 main、不重跑 200、不训练/SFT/改 synthesis。
8. **验证**：`pytest -q` **1867 passed, 6 skipped**；新增匿名路径/重复 role/映射测试；`audit_14_129_paths.py` E13/E60 均 `ok`。

## §14.130 结案格式协议与 2048 token 回归（2026-12-14）

1. **目标**：修复 §14.129 中 51724 authentic、045 edited 在末轮结案时的格式契约冲突；把深判 Instruct 的 `max_new_tokens` 从 1024 提高到 2048。保持模型轮次上限、专家调用预算、格式重试次数、局部采纳策略、专家选择、快判、synthesis 和 SFT 不变。
2. **协议修复**：
   - `utils/parser.py::validate_tag_structure` 增加 `protocol_mode`：normal 保留 planning/reasoning + 单 call/verdict；final 只接受 verdict（短 reasoning+完整 verdict，或结构完整裸 verdict），拒绝 call。
   - `mllm/qwen_client.py::generate` 接收 protocol_mode；final 格式重试只要求重写裁决，不再提示可调用专家；调用日志记录 protocol_mode。
   - `state_machine/controller.py`：`_request_conclusion` 使用 final 模式并追加结案格式契约；最终一致性轮的下一轮生成使用 final；同区引用纠错明确要求 reasoning/verdict；`_generate_model` 兼容旧测试 double；局部结案复核新增“已测工具被写成未测量”的直接表述检测：只匹配“局部编辑未测量/尚未测量”等，不把“PIM 尚未测量”误判为已测 TruFor 缺失。允许最后常规轮触发一次结案重写，不修改标签。
   - `main.py` deep 传 2048，fast 仍 1024；Qwen3VLClient 默认仍 1024。新增 `tests/test_final_protocol_14_130.py`。
3. **两张失败样本复跑**：

| sample | E §14.129 | F §14.130 | 调用 | 轮次 | 重试/截断 | 耗时s |
|---|---|---|---|---|---:|---:|---:|
| `autosplice__51724__authentic` | Uncertain/local null | **Uncertain/Uncertain** | trufor,pim | 6 | 0/0 | 240.3 |
| `eb_gen_045_letter_style_outdoor__edited` | Uncertain/local null | **Fake/Uncertain** | probe,trufor | 5 | 0/0 | 180.2 |

两张均合法输出 verdict/local；045 报告修正为“局部编辑已测量（TruFor E-...），但证据不足”；51724 未重复 probe，045 未重复 PIM；51724 仍判 Uncertain（本轮不要求判对）。
4. **最终 60 图结果**（batch1 17:46:55–18:50:00，3775.7 s；batch2 18:50:07–19:52:30，3733.8 s；60/60、0 runtime failures、0 format exhausted）：

| arm | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | **53/60** | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | **11/18** | **2/42** | **1/18** | **33/42** | **41/60** | **.4331** | **.3817** | 127 | 8030.6 |
| §14.127 basename | **53/60** | 4 | **1/24** | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| §14.129 E | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | .3863 | .3466 | 131 | 8869.4 |
| **§14.130 F** | **53/60** | **3** | **2/24** | **33/36** | **9/18** | **4/42** | **4/18** | **28/42** | **36/60** | **.354** | **.3169** | **126** | **7509.5** |

五数据集（F）：GenImage 12/12（局部 FP 2）、MNW 12/12、AutoSplice 8/12（局部 T 1/6，IoU .0279）、Columbia 10/12（局部 T 5/6，IoU .8155，sub04 真图 FP）、EditBench 11/12（局部 T 3/6，IoU .2184）。
5. **E→F**：总体 51→53（+2）、弃权 5→3、both 36=36、局部 T 10→9（-1）、局部 FP 4=4；截断 **28→4**、格式重试 **29→7**、format exhausted **2→0**；调用 131→126、PIM 13→9、tokens 172,021→154,264、耗时 8869.4→7509.5 s（-1359.9 s）、轮次 308→303。仅 3 张变化：0857 Uncertain→Real（+1）、045 edited Uncertain/null→Fake/Uncertain（+1）、026 edited Fake/Tampered→Fake/Uncertain（局部 T -1，总体仍对）；Glide 在收紧误判检查后恢复 Fake/Tampered。最终冲突 0、`verdict_validation_failed` 0、已测工具被写成未测量 0；剩余 4 次截断在普通轮（0824/0857/026 edited/016 edited）且重试后合法。
6. **路径**：F60 126 evidence tokens、129 条可见路径，**129/129 匿名、0 泄漏命中**；§14.129 的匿名路径/`artifact_display_map`、候选裁剪、快判隔离保持。
7. **结论与建议**：格式协议与 2048 预算修复成功；最终 F60 与 main 总体持平（53/60），both 33→36、局部 FP 6→4、IoU 上升、调用 157→126，并保留匿名路径和 0 format exhausted；**建议确立为正式深判基线，并建议合并 main（本轮未合并，等待用户确认/推送）**。遗留：AutoSplice 局部 T 1/6、真图 FP 2/24、026 edited 局部 T 丢失、剩余 4 次普通轮截断/7 次重试、历史路径泄露待逐版本审计。
8. **验证**：`pytest -q` **1875 passed, 6 skipped**；新增 `tests/test_final_protocol_14_130.py`（final 裸 verdict、reasoning+verdict、call 拒绝、final 重试契约、误判正则回归）。

## §14.131 历史实验全面复盘（2026-12-14）

1. **范围与边界**：在当前 `codex/deep-base-integration` 分支、以 §14.130 为当前深判候选基线，复盘 b4–b7 系列、各 `exp/*`、`fix/*`、`codex/deep-evidence-review`、`main` 及已合并/删除分支的历史代码、提示词、控制器、数据、实际测评和错例；**仅分析和更新文档，未改运行时代码、未开展新评测或训练、未合并 main**。完整报告写入仓库根目录 [`EXPERIMENT_REVIEW.md`](EXPERIMENT_REVIEW.md)。
2. **核心结论**：
   - §14.130 F60：总体 **53/60**、弃权 3、真图 FP 2/24、Fake 33/36、局部 T 9/18、局部 FP 4/42、both **36/60**、bbox IoU **.3540**、pixel IoU **.3169**、调用 126、PIM 9、耗时 7509.5 s；60/60 完成、0 runtime failure、0 format exhausted、最终冲突 0、路径 129/129 匿名 0 泄漏。相对 main 总体持平，但 both 33→36、局部 FP 6→4、IoU 上升、调用 157→126。**结论：建议 F 作为正式深判候选基线，用户复核后可合并 main；本轮未合并，不把实验性 B/C 改动混入合并。**
   - **保留（A）**：匿名路径与 display map、normal/final 协议与 final-only 重试、深判 2048、最终标签一致性门、候选锚定裁剪、稳定 ID/own-other/分档、PROBE 五档/总体真值 schema、候选不解释与工具状态核对、parser 修复、fast §14.84 legacy 隔离。
   - **优先迁移（B）**：fast 路径仍在 full path（需按 §14.129 机制匿名化，保持 fast prompt/行为不变）；增加强候选无证据降级审计（参考 §14.121，不自动改标签）；合并重复的 coverage/closing/candidate 复核消息（先审计/开关，保留全部硬校验）；路径/协议回归。
   - **匿名路径下重测（C）**：§14.115 15.5k 紧凑提示/双目标/closure_review；§14.124 候选内容与空间读法；§14.125 可靠性感知 PIM 触发；强档阈值/软门校准；§14.112 200 图复验。
   - **适合 SFT（D）**：§14.126 60 条轨迹需按 §14.130 匿名路径/final/2048 与当前工具状态重生成/审核，并补同证据正反配对；监督完整决策轮（planning/reasoning+动作+verdict JSON），不沿用只监督值 token 的旧 LoRA；源图隔离 holdout 验收。
   - **停止/放弃（E）**：b4 独立摘要、b5 结案措辞、b6 Not-tampered 强热区复核；Thinking 作当前 Base；§14.124/125 直接扩 60/200；继续叠加不可执行软提示/软强档门；小规模 LoRA 默认启用；固定三专家默认；回退 full path/basename/旧覆盖策略。
3. **§14.115 vs §14.130 专项要点**：R 47/60、局部 FP 0/42、覆盖 46/60（未编辑 31/42、编辑 15/18）、局部 Uncertain 33/60；F 53/60、局部 FP 4/42、覆盖 60/60、局部 Uncertain 14/60、both 36/60。R 的 FP0 部分来自 11/42 未编辑图未做局部测量，另 15/31 已测未编辑仍 Uncertain；F 的 4 张局部 FP 中 SD15、026 original 落在 R 已测弃权样本，Glide、Columbia 04 authentic 落在 R 未测样本。同证据不同决策实例：026 edited（R T / F 因强档软复核 U）、SD15（R U / F T）、41587（R T / F 自然内容排除 Not）、026 original（R U / F 水印 c2 采纳 FP）、024 edited（F 无视强档警告保留 T，而 026e 服从降 U）。§14.113.4 的 IoU .4331→.4719 主要来自 67476 bbox 扩大和 41587 保留 Uncertain 框，不是局部 T 增加（11→10）。§14.124/125 因反射/水印反证未解决、PIM 触发/采纳不稳定、16 图配置混合而 14/16<15/16，不支持直接扩量。
4. **产物与验证**：新增根目录 `EXPERIMENT_REVIEW.md`；更新 `plan.md`、`claude_operation_log.md`；本轮不改运行时、不新增评测数据、不运行训练/模型评测。下一步建议先由用户复核/合并 §14.130 基线，再按报告顺序做 fast 匿名化与路径/协议回归，随后做可观测审计与 anonymous-path 重测；不先改提示/阈值。

## §14.132 正式深判基线合并与后续计划（2026-12-14）

1. **合并目标与结果**：同步远端最新状态后，将 `codex/deep-base-integration`（`9d3c5ff9`，§14.130 深判基线与 §14.131 历史实验复盘）合并入 `main`（原 `c6a644dc`）。使用 `--no-ff` 保留分支提交历史，不创建 PR，不删除 `codex/deep-base-integration` 分支；合并提交 `d2c6cdbc`（父提交 `c6a644dc` 与 `9d3c5ff9`）。本次合并带入 §14.127–§14.131 的运行时、测试、实验数据、分析脚本、`EXPERIMENT_REVIEW.md` 及文档记录。合并阶段未修改运行时行为，随后只做文档与测试白名单更新；快判匿名化、复核动作权限修复、提示词精简、独立 synthesis、模型评测和 SFT 均未开展。
2. **正式基线配置**：
   - **快判**：沿用 §14.84 legacy 策略，保持现有配置；快判 prompt 27,754 字符 / `7d4bfa117fab7a84`，`max_new_tokens=1024`，FIRST LOOK / LAST CHECK / `candidate_exclusion` 关闭，`fast_real_guard` 关闭；不因本次合并改变。
   - **深判**：采用 §14.130 正式 Base。模型 `Qwen/Qwen3-VL-8B-Instruct`（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking、`max_new_tokens=2048`；deep prompt 41,654 字符 / `c5236351e347a021`；正式深判评测配置 `first_look=false`、`last_check=true`、`candidate_exclusion=true`（`main.py` 的 `build_pipeline` 对 `candidate_exclusion` 按模式默认 deep=True/fast=False；`last_check` 作为运行参数由正式评测/fixture 显式开启，本轮未改运行时代码）。
   - **共通**：共用 PROBE（整图真伪）/ TruFor / PIM（局部编辑）三专家工具池；保留深判匿名证据路径与真实/显示路径映射、稳定候选 ID、候选锚定裁剪、专家证据归属（own/other）与分数/可靠性分档、LAST CHECK、最终标签一致性校验（local Tampered→Fake，不静默改模型标签）、normal/final 协议分离与 final-only 重试。
3. **§14.130 60 图正式基线成绩（与原 main §14.100 对照）**：

| 指标 | 原 main §14.100 | 新正式 Base §14.130 |
|---|---:|---:|
| 总体判对 | 53/60 | **53/60** |
| 总体弃权 | 3 | **3** |
| 真图误报 | 2/24 | **2/24** |
| 局部检出（Tampered） | 9/18 | **9/18** |
| 局部误报 | 6/42 | **4/42** |
| 总体与局部同时判对 | 33/60 | **36/60** |
| bbox IoU | 0.3516 | **0.3540** |
| pixel IoU | 0.3104 | **0.3169** |
| 专家调用 | 157 | **126** |
| 耗时 | 6262.3 s | **7509.5 s** |
| 最终格式耗尽 | — | **0** |

   - §14.130 F60 运行完整性：60/60 完成、0 runtime failure、0 format exhausted、最终冲突 0、`verdict_validation_failed` 0、已测工具被写成未测量 0；路径审计 126 evidence tokens / 129 条可见路径全部匿名、0 泄漏。
4. **历史路径风险与基线口径**：历史完整路径（含 §14.100 等 full `visual_artifacts`）存在潜在标签泄露风险，历史成绩保留作为参考，不直接认定模型利用了标签；后续深判实验统一以 §14.130 匿名路径版本（F60）作为对照基线。详见 [`EXPERIMENT_REVIEW.md`](EXPERIMENT_REVIEW.md) 与 `KNOWN_ISSUES.md` §L。
5. **后续计划（仅记录，本轮不开展）**：
   1. 快判匿名证据路径修复及 60 图回归。
   2. 统一深判结案复核的动作权限，增加强候选采纳与降级审计。
   3. 选择性借鉴 §14.115 的紧凑提示和状态概览。
   4. 独立生成 synthesis。
   5. 正式 Base 全面对照。
   6. 更新 §14.126 的 60 条 SFT 候选轨迹和审核工作台。
   7. LoRA SFT 训练及对照。
   8. 独立留出数据综合评测。
6. **回归测试与配置核对**：定向回归 `tests/test_legacy_fast_policy.py`、`test_request_mode_prompt.py`、`test_final_protocol_14_130.py`、`test_deepbase_integration.py`、`test_evidence_pack.py`、`test_evidence_tokenizer.py`、`test_final_verdict_validation_deepbase.py`、`test_deep_local_hint.py`、`test_local_closing_check.py`、`test_last_check_dedup.py` 共 **104 passed**；全量 `pytest -q` **1876 passed, 6 skipped, 0 failed**（新增 `tests/test_doc_layout.py` 白名单允许根目录 `EXPERIMENT_REVIEW.md`；共 2 条既有 warning）。配置核对：fast prompt **27,754 chars / `7d4bfa117fab7a84`**，`build_pipeline` fast 默认 `last_check=False`、`candidate_exclusion=False`；deep prompt **41,654 chars / `c5236351e347a021`**，`build_pipeline` deep `candidate_exclusion=True`，以 §14.130 正式参数 `first_look=False,last_check=True,candidate_exclusion=True` 构造时与 F60 配置一致；`main.py` 对 deep 传 `max_new_tokens=2048`、fast 传 1024。
7. **产物**：合并提交 `d2c6cdbc`；文档更新修改 `plan.md`、`README.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`、`tests/test_doc_layout.py`；保留 `EXPERIMENT_REVIEW.md`（§14.131，根目录）。根目录文档布局白名单同步允许 `EXPERIMENT_REVIEW.md`。

## §14.133 快判匿名证据路径修复及原 60 图回归（2026-12-14）

1. **目标与边界**：从最新 `origin/main`（`4c6fb46b`，深判 §14.130 / 快判 §14.111 legacy）新建实验分支 `codex/fast-anonymous-evidence`；把 §14.129 的匿名证据路径机制扩展到 fast 模式，仅改路径处理，保持 fast/deep 提示、证据内容、裁剪、结案策略不变。fast 必须保持 §14.84 legacy 配置：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking、`max_new_tokens=1024`、PROBE/TruFor/PIM pooled 自主调用、FIRST LOOK=false、fast_first_look=false、LAST CHECK=false、fast_real_guard=false、candidate_exclusion=false、fast prompt 27,754 chars / `7d4bfa117fab7a84`。未改 deep controller/复核权限，未跑 200 图，未做 synthesis/SFT/其他策略实验，**未合并 main**。
2. **实现（代码提交 `27a5afff`）**：
   - `state_machine/evidence_tokenizer.py`：新增 `_visible_artifacts_with_map(token, artifacts)`，复用 `visible_artifact_path()` / `visible_artifact_names()` 的 `evidence/E-<hex>/{role}.png` 允许角色名（`original_crop/anomaly_map/reliability_map/region/artifact` 及重复后缀 `_2`），合并已有 `artifact_display_map` 并追加 `{actual, visible}` 映射后写回内部 token；本地能力分支与通用分支的 artifact 投递均无条件调用（原先仅 deep 匿名，fast 返回完整路径）。
   - `state_machine/controller.py`：移除证据 token `artifact_display_map` 创建时的 `request_mode == "deep"` 限制，fast/deep 均记录 actual→visible 映射。
   - 保持不变：`evidence_id`、图像顺序、`artifact_layout` 语义、证据类型、实际读图仍使用内部真实 `artifact_rels`；深判/快判候选合同隔离（fast 不出现 `own_evidence`、deep 出现），失败/超时、裁剪坐标、证据 JSON 数值/候选/图像内容均不变。
   - 可见路径不含 sample ID、原始文件名、生成器/数据集名、类别词或 session 时间戳；trace 保留实际↔显示映射。
   - 测试：新增 `tests/test_fast_anonymous_evidence.py` 3 项（双模式同匿名路径/映射、fast 裁剪参数/图像/分数/测量/candidate_regions 不变且 trace 实际图路径保留、共享 token 候选合同隔离）；更新 `tests/test_deepbase_integration.py` fast 匿名断言。定向回归 `test_fast_anonymous_evidence.py` + `test_deepbase_integration.py` + `test_legacy_fast_policy.py` 共 9 passed；`test_evidence_pack.py`/`test_evidence_tokenizer.py`/`test_request_mode_prompt.py`/`test_shared_first_look_last_check.py`/`test_fast_real_guard.py`/`test_local_evidence_review.py`/`test_dual_expert_loop.py` 共 126 passed；全量 `pytest -q` **1879 passed, 6 skipped**（2 条既有 warning）。
3. **运行配置与样本**：使用从 `cbb2524b` 历史 `sft_data/base_compare60_20261208/manifests/batch{1,2}.json` 精确提取复制的原 60 图 manifests（sha256：batch1 `6fb7bf68...`、batch2 `7cc34b30...`、合并 `654ceec0...`），两批各 30 图，同 truths、同 expert weights、同 `baseline60` 缓存（`trufor_raw/pim_raw`，451MB）。历史基线只使用 `autonomous_fast_legacy`（`candidate_exclusion=false`），未使用 `autonomous_fast_legacy_ceon`。运行脚本 `scripts/run_fast_eval_14133.py`；两批 `run_meta` 确认 request_mode=fast、tools probe/trufor/pim、first_look/fast_first_look/fast_real_guard/last_check/candidate_exclusion 全 false、max_new_tokens=1024、prompt sha16 `7d4bfa117fab7a84`/27,754 chars、模型 identity/revision/snapshot 正确。
4. **运行结果（60/60，0 runtime failures）**：batch1 2026-12-14 20:57:03–21:10:03（30/30，0 failure，86 model attempts/7 format retries/0 truncation，15,548 tokens，773.9 s，峰值显存 26.48 GB）；batch2 21:10:26–21:26:40（30/30，0 failure，102 attempts/6 retries/1 truncation，19,939 tokens，967.6 s，25.26 GB）。合计 188 calls attempts（含重试）、13 format retries、1 truncation、35,487 tokens、175 model turns、逐样本耗时和 1741.4 s（均 29.02 s）。

| 指标 | 旧 §14.111 legacy (`cbb2524b`) | 新 §14.133 匿名路径 | 变化 |
|---|---:|---:|---:|
| 总体判对 | 52/60 (86.67%) | **53/60 (88.33%)** | +1 |
| 判错 / 弃权 | 6 / 2 | **5 / 2** | -1 / 0（弃权成员互换） |
| Real 判对 | 19/24 | **20/24** | +1 |
| 真图 FP | 4/24 | **3/24** | -1 |
| Fake 检出 | 33/36 | **33/36** | 0 |
| Fake 漏检（→Real / →Uncertain） | 3 (2/1) | **3 (2/1)** | 集合相同、成员判决部分变化 |
| 单/双/三专家调用 | 36/15/9 | **37/14/9** | 单专家 +1 |
| 首调 probe/trufor/pim（原始 records） | 55/2/3 | **54/3/3** | 旧 §14.111 文字写 55/3/2 与 records 不符，本表以 records 为准 |
| 实际调用 probe/trufor/pim（总） | 55/26/12 (93) | **54/26/12 (92)** | -1 |
| 单专家结案准确率 | 32/36 (88.89%) | **32/37 (86.49%)** | 新增 51724 authentic 单 TruFor Uncertain 错 |
| 一次调用判对 | 32 | **32** | 0 |
| 仅 PROBE 无局部证据图（高 PROBE 直接关闭） | 31 张：对27、真图FP3；≥0.5 n30、≥0.8 n22、<0.5 n1 | **31 张：对27、真图FP3；≥0.5 n30、≥0.8 n22、<0.5 n1** | 统计相同；成员变化（旧含 0879，新含 41587 edited） |
| 低 PROBE(<0.5) 局部复核 | 24 张：对20、真图FP1；probe>trufor 15、probe>trufor>pim 9；<0.2 n20 | **23 张：对21、真图FP0；probe>trufor 14、probe>trufor>pim 9；<0.2 n20** | 少1张局部复核；非路径因果 |
| 局部优先首调 | 5 张：pim3/trufor2；Fake 对5、总体对5、局部直接 Fake 5 | **6 张：trufor3/pim3；Fake 对5、总体对5、局部直接 Fake 5** | 新增 51724 authentic TruFor-only Uncertain |
| 耗时 | 1242.3 s（均20.71） | **1741.4 s（均29.02）** | +499.1 s (+40.2%)；环境/硬件差异不可归因路径 |
| 格式重试 / 截断 / tokens | trace 13 retries；tokens/trunc 未记录 | **13 / 1 / 35,487** | 旧无 generation_stats，不伪造 |

5. **四类别与五数据集（新版，括号为旧版对照）**：real_photo 20/24 (19/24)、pure_ai 17/18 (17/18)、real_base_edit 10/12 (10/12)、ai_base_edit 6/6 (6/6)；整图生成样本 Fake 23/24。数据集：GenImage **12/12** (11/12，real_photo 6/6、pure_ai 6/6)；MNW **11/12** (10/12，real_photo 5/6、pure_ai 6/6)；AutoSplice **8/12** (9/12，real_photo 3/6且1弃权2FP、real_base_edit 5/6且1弃权)；Columbia **11/12** (11/12，real_photo 6/6、real_base_edit 5/6)；EditBench **11/12** (11/12，pure_ai 5/6且1 Real FP、ai_base_edit 6/6)。
   - 新版 Real FP：MNW `0857`、AutoSplice `44747 authentic`/`67476 authentic`（旧还有 GenImage `eb70b946`，已改判对）。
   - 新版 Fake 漏检：AutoSplice `41587 edited`（Uncertain）、Columbia `canong3_canonxt_sub_15 edited`（Real）、EditBench `eb_gen_016_letter_style_real__original`（Real）。
   - 弃权（2）：AutoSplice `51724 authentic`（旧对→新 Uncertain）、`41587 edited`（旧 Real→新 Uncertain）；旧弃权为 MNW `0879`（新对）与 EditBench `eb_gen_016 original`（新 Real 错）。
6. **路径审计（实际 `prompt_text` 新旧对照）**：旧版 60 图中 29/60 样本出现 85 次可见路径（去重 64 个 artifact 路径，重复来自历史回放），**85/85 完整路径**、29 样本含 session 时间戳、**14 样本显式类别词**（6 Columbia authentic、6 Columbia spliced、2 EditBench original/edited）、14 样本生成器/数据集词、2 样本 prompt 提及 sample/dataset、0 匿名；31 张仅 PROBE 无局部路径。新版相同 29/60 样本、**85/85 匿名路径**（同 64 去重），**0 完整路径、0 session、0 类别词、0 生成器/数据集词、0 sample/dataset 提及**；`scripts/audit_14_129_paths.py` 对两批 trace evidence token：batch1 30 样本/41 evidence tokens/41 映射/25 路径/0 命中/ok；batch2 30/51/51/39/0/ok（64 路径全匿名）。旧 200 图 fast 106 张完整路径/46 类别信息仍为历史记录，本分支未重跑 200；历史其余旧路径记录仍按旧口径标注。
7. **10 张变化样本与第一分歧审计**（完整表见 `analysis/changes.md`、`changes.json`/`csv`、`per_image.*`）：
   - 变化 10；判决改变 5；工具路径改变 8；弃权状态改变 4；提前关闭 4（41587 edited、51724 authentic、Columbia canonxt15 authentic、GenImage e283dbf2）；追加调用 4（63067 authentic、Columbia 04 authentic、GenImage 9e373e39、MNW 0879）；旧显式类别/生成器路径样本变化 3（Columbia 15 authentic、Columbia 04 authentic、EditBench 016 original），旧无类别/生成器路径变化 7；相同专家证据（忽略路径字段）不同结论 2（eb_gen_016 original Uncertain→Real 均错；eb70b946 Fake FP→Real 对）。
   - 仅 PROBE 无局部证据图变化：旧仅 PROBE 中变化 1（0879 Uncertain→probe>trufor Real 对）；新仅 PROBE 中变化 1（41587 edited probe>trufor Real→probe Uncertain）；无旧新均仅 PROBE 的变化样本。
   - **关键因果检查**：10/10 变化样本首次模型输出分歧发生在 **call0（9 张）或 call1（1 张 genimage eb70b946，此时仅收到 PROBE 返回，尚无局部图片路径）**；该次调用的 `prompt_text` 与 `prompt_sha256` 新旧完全相同、路径 token 数均为 0/0。没有任何变化首次分歧发生在匿名路径出现处。因此**不能把 10 张变化归因于匿名路径本身**；更可能来自历史（2026-12-08 RTX4090/旧环境/旧代码）与当前（2026-12-14 RTX4080 SUPER/当前环境/当前代码）运行差异（greedy BF16 非跨硬件逐位保证）；本轮未做同环境旧路径基线复跑，无法进一步隔离硬件/软件/共享代码演进。**不把历史 52/60 直接归因于标签泄漏**：旧路径确有 29/60 完整路径与 14/60 显式类别词，但 14 张类别路径仅 3 张变化、7 张变化旧版无类别/生成器词，且变化早于路径出现。
8. **横向 60 表（复用现有结果，未重跑其他组）**：

| 组别 | 总体 | 弃权 | 真图 FP | Fake 检出 | 调用（均） | 耗时 s（均） | 路径匿名状态/可比性 |
|---|---:|---:|---:|---:|---:|---:|---|
| 旧 fast §14.111 (`cbb2524b`) | 52/60 | 2 | 4/24 | 33/36 | 93 (1.55) | 1242.3 (20.71) | 历史完整路径（29/60、85 次、14 类别词）；RTX4090/旧环境；非匿名 |
| **新 fast §14.133（本分支）** | **53/60** | **2** | **3/24** | **33/36** | **92 (1.53)** | **1741.4 (29.02)** | **匿名 85/85、0 泄漏**；fast prompt `7d4bfa117fab7a84` 不变；RTX4080 SUPER |
| 深判 §14.130 F60 | 53/60 | 3 | 2/24 | 33/36 | 126 (2.10) | 7509.5 (125.16) | 匿名路径 129/129、0 泄漏；deep 协议/prompt 不同，仅横向参考 |
| 固定三专家深判 §14.110 | 52/60 | 3 | 3/24 | 32/36 | 180 (3.00) | 3720.2 (62.00) | 历史完整路径：trace conversations 60/60 样本 180 条 full path；metadata.model_calls 无 prompt_text，prompt_text 审计不可同口径；旧 fixed 策略/环境 |
| 单 PROBE §14.110 | 48/60 | 0 | 3/24 | 27/36 | 60 (1.00) | 36.2 (0.60) | 无 MLLM 证据路径（阈值 0.5 规则），无局部图；仅下界参考 |

9. **成本与环境**：新版 RTX4080 SUPER 32760 MiB、Python 3.12.3、torch 2.5.1+cu124、transformers 5.14.0、cuDNN 90100、Pillow 11.0.0、OpenCV 4.10.0、BF16/greedy/non-thinking、模型快照 `0c351dd0`（4 shards，index sha256 `520b2e05079402e9`）；旧 §14.111 run_meta 仅记录模型/配置/cache，未记录软件/GPU 详细信息，plan 记录硬件 RTX 4090 49,140 MiB；两版 cache 同为 baseline60。新版总耗时 1741.4 s vs 旧 1242.3 s (+40.2%) 含硬件/环境差异，不能归因路径；调用 92<93。
10. **产物**：`sft_data/fast_anonymous_14133_20261214/`：`run_config.json`、`samples_{60,batch1,batch2}.json`、`batch{1,2}/{records.json,records.jsonl,failures.json,traces/,run_meta.json}`、`batch{1,2}.log`、`README.md`、`analysis/{summary.json,report.md,conclusion.md,per_image.json,csv,md,changes.json,csv,md,path_audit_old.json,path_audit_new.json,path_audit_fixed_14_110.json,path_audit_14129.json,model_inputs/batch1_model_inputs.jsonl,batch2_model_inputs.jsonl}`；分析脚本 `scripts/{run_fast_eval_14133.py,export_model_inputs_14133.py,analyze_14_133.py}`；实际模型输入每条 model_call prompt_text/sha/raw_output/images/input/generation stats 已导出（86+102 次）。本节更新 `plan.md`、`KNOWN_ISSUES.md`（L 更新 + §M）、`EXPERIMENT_REVIEW.md`（fast/path 相关章节）、`claude_operation_log.md`；代码提交 `27a5afff`，数据/文档提交见分支 HEAD。
11. **结论与合入建议**：fast 匿名路径修复达成且保持 §14.84 legacy 配置/prompt、证据/裁剪/策略不变；60 图 53/60（+1）、真图 FP 3/24（-1）、Fake33/36 持平、弃权2 持平、调用92（-1），路径审计 0 泄漏，deep 隔离回归通过；所有变化经第一分歧检查不归因路径，历史正确率不直接归因标签泄漏。**建议用户复核后将 `codex/fast-anonymous-evidence` 合入 main（仅路径修复/测试/文档/数据，本轮未合并 main，未推送 main）**。剩余：fast 真图 FP3/24 与 Fake 漏检3（AutoSplice 8/12）、1 截断/13 重试、耗时环境差异、历史 200/旧路径记录未重跑、旧 §14.111 首调工具文档口径差异（records 55/2/3 vs 文字 55/3/2，已记 KNOWN_ISSUES §M-R5）。

## §14.134 正式双模式基线合并与更新（2026-12-14）

1. **合并同步与结果**：合并前获取远端最新状态并核对：`origin/main` = `4c6fb46b`（§14.130 深判基线 + §14.132 合并记录），`origin/codex/fast-anonymous-evidence` = `0c9d982c`（§14.133 快判匿名路径 + 60 图回归 + 文档/数据）。在 main 上以 `--no-ff` 合并 `origin/codex/fast-anonymous-evidence`，保留原提交历史与实验分支 `codex/fast-anonymous-evidence`（仍指向 `0c9d982c`），不创建 PR；合并提交 **`f7cf5855`**（父提交 `4c6fb46b` 与 `0c9d982c`）。合并范围包括快判匿名证据路径、双模式共用路径映射、相关回归测试、60 图实验记录及文档。本轮只完成合并与文档更新；深判复核动作权限修复、强候选降级审计、提示词精简、独立 synthesis、模型评测、200 图复跑和 SFT 均未开展。
2. **当前正式系统配置**：
   - **快判采用 §14.133**：保留 §14.84 legacy 策略，模型 `Qwen/Qwen3-VL-8B-Instruct`（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking、**`max_new_tokens=1024`**；工具池 PROBE/TruFor/PIM 自主调用；`first_look=false`、`fast_first_look=false`、`fast_real_guard=false`、`last_check=false`、`candidate_exclusion=false`；fast prompt 27,754 chars / `7d4bfa117fab7a84`；投递匿名证据路径 `evidence/E-<hex>/{role}.png` 并保留实际↔显示路径映射（`artifact_display_map`）。
   - **深判采用 §14.130**：同模型 Base、BF16、greedy、non-thinking、**`max_new_tokens=2048`**；工具池 PROBE/TruFor/PIM 自主调用；正式深判评测配置 `first_look=false`、`last_check=true`、`candidate_exclusion=true`；deep prompt 41,654 chars / `c5236351e347a021`；保留匿名证据路径、稳定候选 ID、候选锚定裁剪、专家证据归属（own/other）与分数/可靠性分档、LAST CHECK、最终标签一致性校验（local Tampered→Fake，不静默改模型标签）、normal/final 协议分离与 final-only 重试。
   - **共用与隔离**：两种模式共用 PROBE（整图真伪）/ TruFor / PIM（局部编辑）三专家与匿名证据路径机制（`evidence_tokenizer.py` `_visible_artifacts_with_map`、`controller.py` `artifact_display_map`、实际读图继续走内部 `artifact_rels`）；保留各自现有提示词、调用策略和功能开关（候选合同隔离：fast 不出现 `own_evidence`，deep 保留归属/分档）。
3. **当前两种模式正式 60 图基线汇总**（原 60 图五数据集 JPEG-q95，24 Real / 36 Fake，18 edited / 42 unedited；弃权计入分母）：

| 指标 | 快判 §14.133 | 深判 §14.130 |
|---|---:|---:|
| 总体判对 | 53/60 | 53/60 |
| 真图误报 | 3/24 | 2/24 |
| Fake 检出 | 33/36 | 33/36 |
| 总体弃权 | 2 | 3 |
| 局部检出 | — | 9/18 |
| 局部误报 | — | 4/42 |
| 同时判对 | — | 36/60 |
| 专家调用 | 92 | 126 |
| 平均调用 | 1.53 | 2.10 |
| 总耗时 | 1741.4 s | 7509.5 s |

   - **快判匿名化口径说明**：快判匿名化后总体判对由旧 §14.111 的 **52/60 变为 53/60**，但 10 张变化样本（含判决/调用路径/弃权变化）的首次生成分歧都发生在 `call0`（9 张）或 `call1`（1 张 `eb70b946`，当时仅收到 PROBE 返回），对应新旧 prompt 逐字相同且路径 token 均为 0/0，发生在接收匿名路径之前；因此**不能将准确率变化直接归因于匿名化**，更可能来自历史（RTX4090/旧环境/旧代码）与当前（RTX4080 SUPER/当前环境/当前代码）运行差异。**历史不同环境下的耗时仅作参考**（快判新版 RTX4080 SUPER 1741.4 s vs 旧 §14.111 RTX4090 1242.3 s；深判 7509.5 s 为当前环境记录），不应直接当作路径匿名化或策略本身的耗时效应。
   - **路径回归审计**：快判 §14.133 旧 §14.111 29/60 样本、85 次完整路径（14 显式类别词）→ §14.133 同 29/60 样本、85/85 匿名、0 泄漏；深判 §14.130 F60 126 evidence tokens、129/129 匿名、0 泄漏。历史 200 图快判 106 张完整路径/46 张类别信息仍为旧记录风险，保留作后续独立评测/逐版本审查需求，本轮未重跑 200 图。
4. **完整问题清单状态（按 KNOWN_ISSUES §L/§M 原编号）**：
   - 已修复并通过 60 图回归：深判与快判匿名证据路径/显示映射（L-A1、L-P1、M-1）；具体：fast 53/60、FP3/24、Fake33/36、弃权2、调用92、路径 85/85 匿名 0 泄漏；deep 53/60、FP2/24、Fake33/36、弃权3、局部T9/18、局部FP4/42、both36/60、调用126、路径129/129 匿名0泄漏。
   - 保留未解决/待验证：历史 200 图路径泄露风险与独立评测需求（L-E3/L-E4，旧 106/46 记录）；深判复核动作权限冲突及 4 个真实案例（L-P2：MNW 0808、Columbia 15 authentic、EditBench 016 original、024 original）；强候选采纳与降级不一致（L-P5）；PIM 主动复核不足（L-P6）；AutoSplice 检出不足（L-P4 deep 局部 T1/6；fast 总体 8/12）；普通决策轮截断与格式重试（L-P3：deep F60 4 截断/7 重试；fast 1 截断/13 重试）；局部误报/真图误报（L-P7：deep 局部FP4/42、真图FP2/24；fast 真图FP3/24）；重复提示/提示词冗长（L-P8）；synthesis 独立化与 SFT 轨迹适配（L-P9）等，均保持原编号。
5. **回归测试与文档**：合并后全量 `pytest -q` **1879 passed, 6 skipped, 2 warnings**（含 `tests/test_fast_anonymous_evidence.py` 3 项、`tests/test_deepbase_integration.py`、`tests/test_legacy_fast_policy.py`、`tests/test_doc_layout.py` 等）；配置核对 fast prompt 27,754 / `7d4bfa117fab7a84`、1024 / 五开关 false；deep prompt 41,654 / `c5236351e347a021`、2048 / 正式评测 `last_check=true,candidate_exclusion=true,first_look=false`；双模式匿名路径映射与候选合同隔离通过。更新 `plan.md`（本节）、`README.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`；合并提交 `f7cf5855`，文档提交见 main HEAD；推送至 `origin/main`。

## §14.136 深判复核权限修复与调查行为保持实验（2026-12-15，实验分支完成，未合 main）

1. **目标与边界**：从最新 `origin/main`（`0fe9de2d`）新建分支 `codex/deep-review-preserve-coverage`，运行代码提交 `989a0556`；参照但不合并 `origin/codex/deep-review-protocol`（`18e26043`），选择性迁入 §14.135 的统一复核动作权限、只读 `review_action_permission_audit`/`candidate_adoption_audit`、测试/分析工具；保留 main（§14.130）证据覆盖判断、专家阈值/候选强度、局部调查要求、系统提示、工具选择策略、review_notes 合并、最终标签一致性门与预算；未改快判、未精简深判系统提示、未调阈值/预算/策略、未开展独立 synthesis/SFT/200 图、未合并 main。
2. **选择性迁入与保留（代码提交 `989a0556`）**：
   - 迁入：`state_machine/controller.py` `_review_permission_decision`/`review_entries` 统一权限、`review_permission_pending`/`turn_protocol_mode`、final 权限拒绝工具调用、`candidate_adoption_audit`/`review_action_permission_audit` 只读字段（按候选/裁决/复核轮记录原始文本、专家响应/可靠性、强候选/同区支持、允许动作/实际选择、新证据/无新证据降级；新增未完成局部调查直接结案 flag+理由 raw、按裁决轮 tools_measured/local_measurement_present、按复核轮 tools_measured_before/new_tools_after、降级至 Uncertain/Not tampered 分类）；新增 `utils/coverage.py::coverage_final_note` 仅供 final 权限的无调用提示版本；测试 `tests/test_deep_review_preserve_coverage_14136.py` 11 项；脚本 `run_deep_review_preserve_14136.py`、`analyze_valid12_14136.py`、`analyze_14_136.py`、`render_14_136_reports.py`、`audit_prompt_text_14136.py`。
   - 保留：main `coverage_note` 原文与覆盖判断（normal 路径不迁入 §14.135 action-free coverage 文案）；closing_consistency/closing_gap/candidate_exclusion normal 原文；review_notes 合并方式；未追加 §14.135 通用“可自主选择补测或重新结案”弱化 footer；`local_closing` 不再独断 `status_rewrite_pending`，仅在收集全部意见后统一判定；非实质状态/引用修正仍 final，实质候选强度疑点在有可调用工具/预算时 normal，保留全部 main 修正并明确可用工具与“直接结案需说明不调用仍可用工具的理由（总体明确不能单独作为跳过局部调查理由）”；final 权限对含调用提示的复核提供无调用变体；fast 路径原样。
3. **12 张代表样本验证**（`valid12/`，12/12、0 failures、0 refused/冲突、0 仅 PROBE、12/12 局部覆盖）：C 与 A 在 11/12 结论一致，026 edited 改善（A Fake/Uncertain→C Fake/Tampered）；B 多数样本直接重写降为 Uncertain/仅 probe。具体：MNW0808 C Real/Not（normal retest trufor 后 local_closing+candidate_exclusion normal retest pim），Columbia canonxt15 authentic C Real/Not，EB016 original C Uncertain/Not，EB024 original C Fake/Not，045e Fake/Uncertain，44747e Fake/Not，67476e Fake/Tampered，024e Fake/Tampered，016e Fake/Tampered（新跳过理由要求后补 pim 保持 Tampered），026e Fake/Tampered 改善，columbia13e Fake/Tampered，Glide Fake/Tampered（与 A 同，旧 FP 非新）。完整逐图首次结案/反馈原文/权限/模型理由/调用/候选表见 `analysis/valid12_comparison.md`。prompt 对照：系统 prompt 41,654/`c5236351e347a021` 同 main；实际 102 轮 prompt_text 全含反馈，83 轮 normal 主路径保留 main 措辞，13 轮 normal local_closing 必要适配（保留全部 main 修正+跳过理由要求），6 轮 final 无调用提示，`final_forbidden_violations=0`，通用 §14.135 footer 0；A 对照 B 91/91 轮带通用 footer。
4. **完整 60 图回归（两批各30，0 failures/0 exhausted，运行于 `989a0556`）**：

| 指标 | A §14.130 | B §14.135 | C §14.136 |
|---|---:|---:|---:|
| 总体判对 / 弃权 / 判错 | 53 / 3 / 4 | 48 / 8 / 4 | **52 / 3 / 5** |
| 真图 FP | 2/24 | 1/24 | **3/24** |
| Fake 检出 | 33/36 | 29/36 | **33/36** |
| 局部 T / 局部 FP | 9/18 / 4/42 | 3/18 / 0/42 | **10/18 / 6/42** |
| 编辑局部弃权 / 未编辑局部对 | 4/18 / 28/42 | 12/18 / 3/42 | **3/18 / 28/42** |
| both | 36/60 | 5/60 | **37/60** |
| bbox / pixel IoU | .3540 / .3169 | .1640 / .1423 | **.3899 / .3465** |
| 调用 / PIM / 双局部样本 | 126 / 9 / 9 | 78 / 4 / 4 | **134 / 17 / 17** |
| 首调 probe/trufor/pim | 57/3/0 | 57/3/0 | **57/3/0** |
| 单/双/三专家使用 | 2/50/8 | 45/12/3 | **2/42/16** |
| 仅 PROBE 结案 / 局部覆盖 / 编辑覆盖 | 0 / 60/60 / 18/18 | 43 / 17/60 / 6/18 | **0 / 60/60 / 18/18** |
| 轮次 / tokens | 303 / 154,264 | 244 / 137,671 | **310 / 155,968** |
| 截断 / 重试 / exhausted | 4 / 7 / 0 | 11 / 13 / 0 | **4 / 7 / 0** |
| protocol violations / 权限冲突轮 | 0 / 5 | 1 / 0 | **0 / 0** |
| coverage failed / joint issues | 2 / 3 | 44 / 47 | **3 / 4** |
| 最终标签冲突 | 0 | 0 | **0** |
| 未完成局部调查直接结案 | 0（启发式） | 43（启发式；无审计字段） | **0** |
| 总耗时 s | 7509.5 | 6244.2 | **7763.4** |

   - 五数据集（新= C，括号 A/B 总体；局T/局FP both 同序）：AutoSplice 8(8/8)，局T1/局FP0/both4 与A同；Columbia 10(10/9)，局T5/局FP1/both9 与A同，调用23(A22)；EditBench 11(11/10)，局T4(A3)、局FP1、both8(A7)、IoU .3262(A.2184)、PIM6(A2)；GenImage 12(12/11)，局部FP2(A2)、both10；MNW 11(12/10)，真图FP1(A0)、局部FP2(A0)、both6、调用30(A27)、PIM6(A3)。变化仅3样本：026 edited 局部T/both/IoU改善；MNW0879 新真图FP（Real/Uncertain→Fake/Tampered）；Firefly20aff 新局部FP（Fake/Uncertain→Fake/Tampered）；其余57/60 verdict/local 与A同。
   - 四类别（对/弃权/局T/局FP，A→C）：real_photo 20→19/2/0/1→2；pure_ai 17/1/0/3→4；real_base_edit 10/0/6/0同；ai_base_edit 6/0/3→4/0。
5. **复核权限审计**：C 102 轮（closing_consistency 17、coverage_review 57、candidate_exclusion 30、closing_gap 8、local_closing 17；A 102 消息/129 检查项 17/57/29/9/17 几乎一致），允许补测96/只重写6；模型实际补测 **67轮/56样本**、重写35轮；0 拒绝、0 协议不匹配、0 冲突；A 旧5冲突→C 0。6 只有重写：Glide local_closing（PIM已测无工具）、e283dbf2 candidate_exclusion（无工具）、44747a/41587a/110gecko local_closing（status 非实质）、canonxt19e coverage_review（edit_process 非实质），均 final 无调用提示。C coverage failed3（canonxt19e edit_process_claim、081e cross_task_mutual_validation、MNW0857 overall_real_with_whole_fake_evidence）、joint issues4（另016 original certainty）；未完成局部调查直接结案0/60、仅PROBE0（B启发式43）。采用 main 覆盖语义与正常文案、补测+8/PIM+8带来局部覆盖恢复与局部T/both/IoU提升；代价 MNW0879 补测后仍非强Tampered新FP、Firefly PIM-only强档新FP。
6. **候选采纳与降级审计**：C 164候选/58样本；强候选18/17，采纳11(61.1%)/10样本(58.8%)（A 9/17=52.94%/8样本50%；B3/5=60%）；7候选/7真Tampered正确采纳（Columbia 04/13/18/canonxt11/canonxt19e + EditBench 081e/026e），4候选/3未编辑样本误采纳（SD15两候选、Firefly20aff PIM-only 0.925、026 original 水印区域）；强候选未采纳7（41587e/44747e 两真编辑 + 016orig/024orig/081orig/e283dbf2/eb70b946）；无强候选仍Tampered6（67476e/016e/024e 真T + Glide/Columbia04auth/MNW0879 FP）；复核后无新证据降级事件1（026e round0 初Tampered→Uncertain，后续coverage retest trufor强候选0.815/0.635恢复Tampered，最终降级0；B最终降级2）；最终标签门降级0；候选强度复核9轮；未完成局部调查直接结案0/60。
7. **18编辑图漏检归因**（掩码离线，bbox/pixel IoU≥.1命中）：C漏8（A漏9/B漏15）：类别1未调用局部专家0（B11）；类别2调用未命中3（63067e/51724e/55762e，最高IoU .001–.048）；类别3命中但弱3（canonxt15e/045e/110e）；类别4强命中未采纳2（44747e 0.903/.814 IoU.803、41587e 0.877/.777 IoU.659）；类别5最终复核降级0（026e中间降级后恢复）；类别6其他0。C相对A仅恢复026e，其余8漏与A相同。42未编辑图局部FP6（A4+B0）：A原4（SD15强边界、Glide PIM-only .838、026 original水印强候选、Columbia04auth非强仍Tampered）+新2（Firefly20aff PIM-only .925强档误报、MNW0879非强候选经补测仍Tampered）；来源多为专家假热区（水印/附件边界/PIM-only）与模型非强采纳混合；改进分工为专家校准/证据投递/控制器软复核/SFT（本轮未改阈值）。
8. **测试、文档与合入建议**：新增 `tests/test_deep_review_preserve_coverage_14136.py` 11 项；全量 `pytest -q`：**1890 passed, 6 skipped, 2 warnings in 86.12s**（2026-12-15 退出码 0；含新增 11 项定向测试与既有回归）。产物 `sft_data/deep_review_preserve_coverage_14136_20261215/`（run_config、README、samples4、valid12、batch1/2 records/traces/run_meta/failures、日志、analysis/report.md、conclusion.md、valid12_comparison.*、summary.json、per_image_3way.*、review_permission_audit.*、prompt_text_audit.*、candidate_adoption_audit.*、edited_miss_causes.*、unedited_fp_sources.*、changes_C_vs_{A,B}.csv 等）；更新 plan §14.136、KNOWN_ISSUES §O、EXPERIMENT_REVIEW §8（§14.136）、claude_operation_log。**合入建议：有条件建议合入 main**——权限冲突 5→0、正常复核措辞保持、局部覆盖 60/60 恢复、局部T 9→10、both36→37、IoU、强候选采纳改善；需记录总体53→52、真图FP2→3、局部FP4→6（新MNW0879/Firefly20aff + 旧026orig/Col04auth）；若要求总体不降先复核这两例后再合。本轮未合并 main。

## §14.137 局部证据采纳与 PIM 复核专项分析（2026-12-15，离线分析，未改代码/未补跑/未合 main）

1. **目标与边界**：基于 §14.130 A（`F60`）与 §14.136 C（`deep_review_preserve_coverage_14136_20261215`）已有真实运行 traces、专家证据图片和模型输出，离线分析 3 类问题：① §14.136 相对 §14.130 新增的 2 个局部误报（MNW 0879、MNW Firefly 20aff4）；② 2 个强候选命中但未采纳的真编辑（AutoSplice 44747e、41587e）；③ 17 次 PIM 调用（原 9+新 8）的实际贡献；并结合现有代码/实际投递 prompt 分析规则影响。**本轮只做离线分析和审核材料整理，不修改运行时代码、提示词、专家阈值或控制器规则，不补跑模型，不做 SFT，不合并 main。** 真值 mask 仅离线判断定位，不进入模型输入。
2. **交付物（均为相对路径、可下载本地查看）**：
   - HTML 审核页：`sft_data/deep_review_analysis_14137_20261215/index.html`（4 焦点案例原图/truth mask 或 overlay/authentic 对照/TruFor anomaly+reliability/PIM 响应/候选区域值/旧新完整对话、LAST CHECK/同区纠错与证据校验反馈/最终判定/FP/miss 归因；内嵌 17 PIM 表与规则审计；图片在 `assets/`，无 ZIP）。
   - 完整报告：同目录 `report.md`；17 次 PIM 贡献表：`pim_17_contributions.md/.csv/.json`；机器数据：`analysis_data_14137.json`。
   - 离线生成脚本：`scripts/build_analysis_14137.py`、`scripts/build_pim17_table_14137.py`、`scripts/render_analysis_14137.py`（只读 traces/缓存 maps，不改运行时）。
3. **关键分析结果**：
   - **新增 2 局部 FP（§14.136 vs §14.130）**：两例 A/C 前 4 次模型 raw_output 逐字相同，TruFor 后均误判 `Fake/Tampered`（c1 均非强档）；首次分歧 call4：A 为 rewrite-only final 反馈（明确 TruFor ≥0.75 且可靠性≥0.60；PIM-only≥0.90 或同区强 TruFor），模型据此降级 `Uncertain`；C 新权限 normal 允许补测 PIM，模型补测后仍维持 Tampered。`mnw__Real__DIV2K_valid_HR__0879__q95`：c1 0.7645/0.4099、c2/c3 非强；PIM 未请求框，实际 c4 [394,375,475,403] 0.5495（天空/穹顶边缘），与 c1-c3 bbox IoU 0、TruFor 高响应 mask 交集仅 3px、PIM 在 c1 区域高响应 0；模型自创“同区可靠性中等(>0.3)即强”并忽略 PIM 阴性，仍 Tampered；`local_closing_check_sent` 一次性不重检，`strong_candidate_count=0` 被接受（审计 no_strong_candidate_but_final_tampered=true）。Firefly 20aff4：真值 Fake/Not tampered；c1 0.7077/0.3957 非强；模型请求 PIM c1 [235,455,388,611] 脸部，PIM 请求框内实测 mean0.0129/max0.0353/高响应0，实际仅左下臂部 c4 [767,74,1000,318] PIM-only 0.9248（与 TruFor 三候选 mask 交集 0）；模型把 c1 与异地 c4 拼成“两专家支持 Tampered”，引“PIM≥0.90 可支持 Tampered”；系统 `evidence_check` 正确报 fabricated_value + same_region_citation（c4 仅 PIM、c1 无 PIM 交叠），模型 call6 原样重复，最终仍接受 status=failed/correction_incomplete=evidence_reference_failed。两例均为本轮放开补测权限直接触发的控制流回归（非权限分类器实现错误，但触发 main 既有一次性 gate、PIM-only 强档与 prompt 规则冲突、evidence_check 失败不阻断）。
   - **2 个强候选命中未采纳（44747e/41587e）**：A/C 4 次模型输出逐字相同（非本轮权限改动）；TruFor c1 0.903/0.814 与 0.877/0.777 准确命中真值（离线真值对照：北极熊→红熊猫整动物替换、白/银轿车→黄色出租车整车辆替换；c1 bbox vs truth bbox IoU 0.805/0.660、rect vs mask 像素 IoU 0.607/0.616、TruFor 高响应 mask vs truth IoU 0.716/0.687）。模型读到并写出高响应/高可靠性，却以“红熊猫自然形态/自然图像内容（出租车）”推翻且同时写“无具体结构能解释”→判 `Not tampered`（Fake/Not tampered 与 Real/Not tampered），违反强候选规则与逻辑一致性；未考虑整对象替换。`candidate_exclusion` 未触发（`_EXCLUSION_BASIS` 含自然纹理/背景等宽词判已解释；`_candidate_policy_gap` strong 需 TruFor/PIM 重叠，漏 TruFor-only 强档）；41587 审计 heuristic `specific_rule_hit=true` 因“无任何可见水印/logo/文字”否定句窗口缺陷（仅审计误判）。交付裁剪过小（内容 71×75px/280×171 画布；70×92px/297×170 画布，无候选框叠加）；PIM 收结时可调用但两例均未调用且无充分跳过理由。主因模型语义/逻辑错误 + candidate_exclusion gate 缺口，非专家定位错误。
   - **17 次 PIM 实际贡献**：全部 17：纠正错误 0、补充有效证据 3（016e、045e、081e；045e 命中真值但 0.731 未达强档/未采纳）、增强原有判断 2（e283、0808）、未提供有效增量 8、引入误导证据 4（Columbia04、026orig、Glide、Firefly）；原有 9：0/1/1/5/2；新增 8：0/2/1/3/2。6 个带请求框调用中 5 个请求框内 PIM 高响应为 0（51724、67476、016orig、026orig、Firefly；仅 081 请求 c1 高响应 80.4%）。0 次纠正错误；当前 PIM 净增量偏负。
   - **规则/代码已确认问题**：rule 14（`mllm/message_builder.py:556`，PIM-only 无可靠性未解释热点→Uncertain；同区证据需真实 TruFor/PIM overlap）与 `_candidate_is_strong`（`state_machine/controller.py:383`，PIM-only≥0.90 计强候选）及 LAST CHECK“PIM-only 需响应≥0.90”冲突；`local_closing` 每会话一次（`:1978,3311`）补测后不复检；`evidence_check` failed 仍接受标签（`:3849-3905`），fabricated_value 对 `[0.6,0.8)` 误报而对 0879 `>0.3`（因证据存在“0.3%”）漏报；`_EXCLUSION_BASIS`/`_candidate_policy_gap`（`:696,:801`）漏强 TruFor-only 拒绝且否定词误判；`candidate_regions.py:24,327` 连通域全局 IoU≥0.20 合并会把大 PIM 包含小 TruFor 判不同区（Imagen4 c2 90.7%/c3 99.1%、045 c1 23.2% 未合并）；PIM `region_summary`/`aligned_pim` 存在但 C 未启用，请求框内 PIM 实测未投递；deep 裁剪 `region_arg=None`（`:2625`）且裁剪面板无候选框；最终标签 gate 只查 local Tampered→overall Fake（`:4040+`），不查强档/强候选拒绝。推测项（小样本率、低分辨率裁剪贡献、PIM-only 阈值取舍、fabricated 规则 precision/recall）已在报告明确分开。
4. **六问结论**：①两新 FP 不是权限判定本身 bug，但属本轮允许补测直接触发的控制流回归（A 修正回退成 C 误报）；②强证据未采纳是模型用自然外观否定强候选+逻辑自相矛盾+gate 不触发+裁剪小，非专家误定位；③PIM 有效增量低且净偏负（0 纠正/3 有效补充/4 误导）；④§14.136 不建议无条件直接合 main，需先修补测后强档复检/PIM-only 规则一致/evidence_check 阻断等并回归；⑤工程修复优先（规则/控制流/投递 7 项），SFT 负责模型语义/阈值/纠错稳定性；⑥SFT 建议 4 类正负配对轨迹（强候选 44747e/41587e vs Firefly/016orig；同区 081e/016e vs 026orig/Firefly；阈 0879 A vs C；阴性 e283/0808/51724/67476/Seedream/Imagen4/0824 vs Glide/045e 困难例）。
5. **验证与未改动声明**：本轮未运行模型、未改运行时代码/提示词/阈值/控制器；仅新增离线脚本/分析数据/报告/HTML/图片与文档更新；完整报告 `sft_data/deep_review_analysis_14137_20261215/report.md`，待用户审核。

## §14.138 局部证据投递与结案复核修复实验（2026-12-15，实验分支完成，未合 main）

1. **目标与边界**：在 `codex/deep-review-preserve-coverage` 上基于 §14.136/§14.137 完成五项修复：候选强度预计算与投递、统一 PIM 独立证据语义、移除 local_closing 会话级限制、补充 PIM 请求区域响应投递、修复数值引用校验；保留 §14.136 复核动作权限统一/只读审计与 §14.130 局部调查策略。硬约束遵守：未改快判、未改专家阈值/候选合并 IoU/裁剪、未做系统提示整体精简/独立 synthesis/SFT/200 图、未合并 main。最终运行提交 `986a6c3d`（分支含 `359aae70`、`cc0cca66`、`cad212eb`、`ea09a993`、`986a6c3d`）。
2. **五项实现**：
   - **候选强度**：`state_machine/candidate_policy.py` 统一 TruFor 强档（自有区域响应≥0.75 且同区可靠性≥0.60）与 PIM 强响应（自有响应≥0.90）判定和 `strength_basis`；`evidence_tokenizer.local_candidate_pack` 顶层与 `per_source` 增加 `source`、`response_band`、`strong_candidate`、`strength_basis`，保留原 candidate_id/bbox/sources/mean_response/reliability/area_fraction/per_source/overlap；双专家分别记录不混用数值；`controller._candidate_is_strong` 复用同一实现；审计新增 `strength_basis/per_source_strength/strong_candidate_per_source`；strong 只表示证据强度不直接决定标签。
   - **统一 PIM 语义**：`mllm/message_builder.py`（DEEP_PIM_GUIDANCE/DEEP_CANDIDATE_DECISION_GUIDANCE/DEEP_CANDIDATE_DECISION_RULE）、`candidate_policy` 中英、`controller` local_closing/反馈/证据笔记、`evidence_tokenizer` 能力说明统一为：TruFor 强响应+高同区可靠性无具体反证可独立支持 Tampered；TruFor 高响应+中低可靠性需结合原图/位置/结构/其他专家；PIM 独立强响应是重要局部异常证据但无可靠性图、高响应≠高可靠性，结合区域/空间分布/其他可见证据可独立支持 Tampered；同区 TruFor+PIM 可互相印证；PIM 未在原复核区域复现异常只说明缺少第二位专家同区支持、不能否定 TruFor 独立证据；不同区域分别评价不得写成同区互证；无自然结构解释不能升级弱证据为强证据；保留 TruFor/PIM 均可首调/独立提供局部证据、不要求双专家确认；删除旧 PIM-only→Uncertain 与旧 reliability≥0.7 文案，去重规则。
   - **local_closing**：移除 `local_closing_check_sent` 初始化/条件/赋值；使用 `_last_check_issue_key` 按 evidence_key 对每个实质问题独立去重；`_last_check_evidence_key` 排除 failed token，纯文本重写/失败/重复调用不算新证据，新增有效专家证据后改变 evidence_key 允许重新检查；保持统一动作权限/合并反馈、原轮次与专家预算、不静默改标签/不强制调用；最终标签校验独立。
   - **PIM 请求区域**：新增 `controller._pim_region_check` 与 `pim_region_check/1` token 字段；有请求框时记录实际 bbox、匹配候选 ID、mean_response、peak_response、high_response_fraction/high_response_pixels、same_region_support 及依据（优先匹配合并候选）；无 bbox 不虚构请求区域，列出既有 TruFor 候选摘要 `prior_candidate_regions`（source=`prior_trufor_candidate`）；单独列 `independent_candidates`/详情与 `actual_high_response`；复用真实 PIM 热图 `region_summary`，不改专家推理/原图/候选排序/裁剪；纳入模型可见证据包与 ledger 可引用字段。
   - **数值引用校验**：`utils/evidence_ledger.py` 剥离合法分数区间 `[0.6,0.8)`/范围；区分规则阈值与实测值（合法 PROBE 0.2/0.4/0.6/0.8、局部 0.5/0.6/0.75/0.9；自创 >0.3 等报 `unsupported_rule_threshold`，不被 0.3% 面积值掩盖）；新增专家/候选/字段角色绑定（全局 raw_metric 不绑定邻近候选，错配报 misattributed_value/misattributed_field）；科学计数法 `6.3e-05` 作为单值解析；保留浮点舍入容差、百分比/面积/bbox/尺寸处理；PIM 区域数值、派生 area_percent 纳入 ledger；仅 defect 触发原一次纠正流程，不自动改标签、不统一阻断。
   - **首轮完整 60 图发现并修复的 3 个校验缺陷**：科学计数法 `6.3e-05` 被误拆为 6.3 报 fabricated；明确否定同区（无同区交叠/无同区支持/不能相互印证）被误报 same_region_citation；local_closing 合并问题部分修复后旧组合字符串变化导致同证据状态重复剩余问题。已补回归测试并以 `986a6c3d` 重跑全部 60+12。
3. **测试与提示**：`tests/test_deep_review_delivery_14138.py` 14 项通过；最终全量 `pytest -q` **1904 passed, 6 skipped, 2 warnings in 95.87s**（退出码 0）。deep prompt 44,752 chars / sha16 `bfe6923235173c17`；fast prompt 未改 `7d4bfa117fab7a84`。新增 `scripts/run_deep_review_14138.py`、`analyze_14_138.py`、`analyze_valid12_14138.py`、`render_14_138_reports.py`。
4. **12 样本专项验证（A §14.130 / B §14.136 / C §14.138）**：总体判对 9/8/**10**；真图 FP 1/2/**0**；Fake 检出 7/7/7；局部 T 2/3/**2**；局部 FP 3/5/**1**；未编辑局部对 2/2/**6**；both 3/4/**7**；调用 27/33/28；PIM 3/9/4；轮次 66/70/66；tokens 39,811/40,222/**31,014**；截断 2/2/**1**；重试 5/5/**1**；协议违规 0/0/0；耗时 1940.9/2062.1/**1695.7s**。C 修复 B 的 0879/Firefly20aff 两新局部 FP 与 026orig/Columbia04auth 两旧 FP；保留 026e/016e 局部 T；残余 44747e Fake/Uncertain、41587e Real/Not tampered、081e Fake/Not tampered（漏）、016orig Fake/Tampered（新局部 FP）、Glide Uncertain/Not tampered。候选投递 39/39、per_source 42/42 完整，strong 0 不一致；local_closing 2 次/2 样本无重复；evidence_check 12/12 pass；PIM 请求区域 2/2（44747e、016orig）高响应同区且 raw-map 2/2 无差异。
5. **完整 60 图回归（A / B / C）**：总体 53/52/**51**（弃权 3/3/5）；真图 FP 2/3/**2**；Fake 检出 33/33/**31**；局部 T 9/10/**8**；局部 FP 4/6/**2**；编辑局部弃权 4/3/**2**；未编辑局部对 28/28/**32**；both 36/37/**37**；bbox/pixel IoU .354/.3169、.3899/.3465、**.3472/.2998**；专家调用 126/134/**126**；PIM 9/17/**9**；首调 probe/trufor 57/3、57/3、**56/4**；轮次 303/310/**296**；tokens 154,264/155,968/**149,074**；截断 4/4/**5**；重试 7/7/7；协议违规 0/0/0；权限冲突 5/0/**0**；coverage failed 2/3/**3**；joint issues 3/4/**5**；最终标签冲突 0/0/0；format exhausted 0/0/0；仅 PROBE 结案 0/0/0；未完成局部调查直接结案 —/0/**0**；耗时 7509.5/7763.4/**7491.5s**。
   - 五数据集 C：AutoSplice 9/12（局T0/6、局FP0/6）、Columbia 11/12（局T5/6、局FP0/6）、EditBench 10/12（局T3/6、局FP1/6）、GenImage 10/12（局FP0/12）、MNW 11/12（真图FP1/6、局FP1/12）。四类别 C：real_photo 20/24(FP1)、pure_ai 16/18(FP1)、real_base_edit 10/12(T5)、ai_base_edit 5/6(T3)。
   - 变化：总体改善 3（51724 authentic、Columbia04auth、016orig）、退化 5（081orig、110e edited、Glide、062b0、0857）；局部 FP 4→2（修复 SD15/Glide/026orig/Columbia04auth，新增 0857/016orig）。60/60 局部覆盖、18/18 编辑覆盖、0 权限冲突、0 最终标签冲突、0 无新证据降级。
6. **§14.138 新审计**：
   - 候选项：57 样本 171 候选/177 per_source 字段完整，strong 核对 0 差异；strong 17 个/16 样本，采纳 7（41.2% / 7 样本 43.8%；A 9/52.9%、B 11/61.1%）；强候选未采纳 10/9 样本含 41587e、44747e、081e 与 SD15/024orig/026orig/081orig/e283/eb70b946。
   - local_closing：C 8 次/8 样本（A/B 各 17），重复反馈 0；60 图无新证据后再次 local_closing 事件（0），单元测试覆盖该路径；复核 103 轮（允许补测 93/仅重写 10；模型补测 55/重写 48）；旧式冲突 0、协议不匹配 0、无新证据降级 0。
   - 数值：C 存储 evidence_check **58 pass + 2 pass_after_correction + 0 failed**（A 8 failed/B 7 failed）；0814 misattributed_value（PIM c4 0.793 误引用）与 024orig misattributed_field（TruFor 0.83 误作 reliability）纠正后清除；合法区间误报 0；C 自创阈值漏检 0（B 0879 漏检）；离线仅剩 062b0 的 3 条 direction_conflict candidate 级记录。
   - PIM 请求区域：9 次 PIM 全部可见（缺失 0）；4 次带请求框（44747e/Columbia13e/045e/016orig）全部匹配候选、有高响应、同区支持 true、raw-map 4/4 无差异；5 次无 bbox 只投递既有候选摘要，未虚构；独立候选 5 样本有值；保留 PIM 首调独立候选能力。
   - PIM 实际贡献 9 次：2 纠正（026orig 局部 FP→正确，024e Uncertain→Tampered 正确）、1 确立正确 Tampered（Columbia13e）、2 错误（016orig 局部 FP，045e 转明确 Not tampered 漏检）、1 强候选未解决（44747e 请求区高响应同区支持仍 Uncertain）、3 维持正确（0814/0808/024orig）；较 §14.137 的 0 纠正/4 误导改善，但净价值仍有限。
   - 漏检/误报归因：C 18 编辑漏 10（类别4强命中未采纳 2：44747e/41587e；类别3弱证据 5；类别2未命中 3；类别1/5/6=0）；42 未编辑局部 FP2（0857 非强候选+无自然解释；016orig 强水印候选+异区 PIM id 被写入 suspicious_regions，文本“不重叠”规避同区检查）。
7. **交付物与文档**：`sft_data/deep_review_delivery_14138_20261215/`（`run_config.json`、`samples_60.json`、`samples_valid12.json`、`samples_batch1/2.json`、`valid12/`、`batch1/`、`batch2/`、`full60_run.log`、`analysis/` 下 `report.md`、`conclusion.md`、`summary.json`、`valid12_comparison.*`、`valid12_typical_evidence.json`、`valid12_typical_cases.md`、`per_image_3way.*`、`changes_C_vs_{A,B}.csv`、`review_permission_audit.*`、`candidate_adoption_audit.*`、`candidate_strength_delivery.*`、`local_closing_recheck_audit.*`、`numeric_validation_audit.*`、`pim_region_check_audit.*`、`pim_contribution_audit.*`、`edited_miss_causes.*`、`unedited_fp_sources.*` 等）；更新 `plan.md` §14.138、`KNOWN_ISSUES.md` §P、`EXPERIMENT_REVIEW.md` §10、`claude_operation_log.md`。
8. **剩余问题与合入建议**：**不建议直接合入 main**——局部 FP/未编辑局部对/both/权限/数值/PIM 投递改善，但总体 53→51、Fake 检出 33→31、局部 T 9→8、IoU 下降、强候选采纳率 41.2%，44747e/41587e/081e 强候选仍未采纳、新局部 FP 0857/016orig 与 016orig 异区 PIM citation 缺口仍在；建议保留实验分支，先做提示/SFT 强候选采纳与引用检查修复后再评估合入。本轮未合并 main，未改快判/阈值/IoU/裁剪，未做提示整体精简/SFT/200 图。


## §14.139 最终证据引用一致性修复（2026-12-15，实验分支完成，未合 main）

1. **目标与边界**：基于 §14.138 的 EditBench 016 original 实际 trace，修复模型在文字中明确说明 TruFor/PIM 响应不重叠、却在 `suspicious_regions` 中将其他区域 PIM `evidence_id` 登记为当前候选正向支持证据、绕过文字同区检查的问题。保留 §14.136/§14.138 的统一复核动作权限、local_closing 证据状态去重、候选强度/依据、PIM 请求区域与独立候选投递、数值引用校验、候选采纳审计、匿名路径与最终标签一致性校验；本轮只处理证据引用明确逻辑缺陷，未改快判、专家阈值、候选合并 IoU、裁剪方式、证据采纳策略或系统提示主体；未重跑 60 图、未做 synthesis/SFT/200 图、未合并 main。最终运行提交 `d8ebbb35`（前序 `6db448d8`；main `0fe9de2d`）。
2. **代码修改**：`state_machine/controller.py` 新增 `_structured_region_citation_findings` / `_structured_region_correction` / `_candidate_snapshots` / `_match_region_candidate` / `_region_text_negates_same_region` 等，并与既有 `evidence_check` 流程并列执行：
   - 将每个 `suspicious_regions` 条目按 `candidate_id`（若输出）或 bbox IoU≥0.5 匹配实际投递候选最新快照；候选 ID/bbox 不一致报 `candidate_id_not_found` / `bbox_candidate_mismatch`。
   - 逐 `evidence` ID 映射本会话 token，核对候选 `per_source` 归属：未知 ID、失败 token、非局部 token、候选无该专家 per_source 或 evidence_id 不匹配报 `unknown_evidence_id` / `unmeasured_evidence_id` / `evidence_source_mismatch` / `evidence_candidate_mismatch`，反馈中给出具体候选、错误 ID、实际 per_source/bbox/overlap/PIM 请求区与独立候选归属。
   - 同一候选同时引用 TruFor+PIM 作为正向支持且候选 `per_source` 均有来源时，要求 `overlap.high_response_pixels>0`，否则 `same_region_support_missing`。
   - 候选 merged per_source 有实际 overlap，但结案文字明确说明两位专家不重叠/不同区/无同区支持/未复现/不能相互印证，而 `suspicious_regions` 仍将 PIM ID 登记为该区域正向支持时，报 `text_structured_same_region_conflict`（016 original 命中）。
   - 合法不误伤：不同专家分别发现不同异常区域分别列各自 bbox/evidence 合法；文字解释分歧/未复现/独立发现合法但不能把他区 ID 登记为当前区域正向支持；明确否定同区关系合法（024 edited）；单专家 TruFor/PIM 独立支持 Tampered 合法（026 edited 等）；真实双专家同区 merged 支持合法（Columbia13 edited、44747e 双 ID 假设）。
   - `evidence_check` 增加 `structured_region_check`（status/findings/after_correction），复用原一次纠错流程与 `_structured_region_correction`；纠错后仍错则 `status=failed`、`correction_incomplete=evidence_reference_failed`，保留 `original_closing`、`original_verdict` 与未解决问题；控制器不静默修改标签、bbox 或 evidence_id。`same_region_check`、ledger 数值检查、review 权限/coverage 流程保持。`utils/evidence_ledger.py` 证据 ID/候选/数值绑定复核无需再改；`utils/joint_verdict.py` 解析与已知 ID 检查保持；`_cited_local_candidates` 支持条目 candidate_id 优先匹配。
3. **测试与回放**：新增 `tests/test_deep_review_evidence_citation_14139.py` 8 项（跨区错误引用、合法独立/分离区域、真实同区支持与 overlap 缺失、明确否定同区、文字-结构化冲突、单专家独立支持、candidate_id/bbox/未知/失败/非局部 source 错误码、纠错成功与纠错后失败不改标签/bbox/evidence）；§14.138 本地结案测试夹具占位非法 ID 调整。全量 `pytest -q` **1912 passed, 6 skipped, 2 warnings in 87.47s**（退出码 0）。`scripts/replay_evidence_citation_14139.py` 回放 §14.138 全 60 图真实 trace：仅 `eb_gen_016_letter_style_real__original` 触发 `text_structured_same_region_conflict`，其余 59 图 0 误报；12 项反事实/合法边界回放全部通过（016 移除 PIM ID/拆两独立区域/改正文字正述合法；024 原状合法、反事实加 PIM ID 报 `evidence_candidate_mismatch`；44747 真实双 ID 同区合法；026e 单专家合法；Columbia13 真实双专家合法；Firefly/0879/026orig 空区域合法）。
4. **8 样本专项验证（§14.138 vs §14.139，运行提交 `d8ebbb35`）**：配置同 §14.138（Qwen3-VL-8B-Instruct Base、BF16、greedy、non-thinking、2048、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、同 baseline60 缓存；deep prompt 44,752/`bfe6923235173c17` 未变；fast prompt 27,754/`7d4bfa117fab7a84` 未变）。
   - 8/8 无失败、0 协议违规、0 最终标签冲突；verdict/local 与 §14.138 全部一致；调用 21/PIM 5/轮次 44/tokens 23,283/耗时 1,293.6s；evidence_check 7 pass + 1 pass_after_correction；structured_region_check 同；coverage 无 failed；026orig 为既有 loop_protection；重试2/截断2。
   - 逐样本：① 016 original Fake/Tampered（真值 Not tampered）：唯一变化，轮次 5→6，`evidence_check pass→pass_after_correction`；原 `suspicious_regions` 单区域 c1 [946,854,1000,991] 同时引用 TruFor `E-fd5c372ea4` + PIM `E-7730d40adf` 且文字称 PIM c4 [710,558,845,1000] 与 c1 不重叠；校验反馈给出 c1 per_source TruFor mean=0.8955、PIM mean=0.6608、overlap high_response_pixels=3094/mask_iou=0.5089、PIM 请求区 c1 mean=0.3997/peak=0.8549/high_fraction=0.4086/same_region_support=True、独立候选 c4/c5、实际 PIM 高响应区 [540,262,982,1000]；模型重新提交 `suspicious_regions` 为两个独立区域：c1 [946,854,1000,991] 仅 `E-fd5c372ea4`（TruFor）与 c4 [710,558,845,1000] 仅 `E-7730d40adf`（PIM）；控制器未改标签/bbox/evidence，原输出与 original_verdict 保留；最终仍 Fake/Tampered（局部 FP 未变，本轮不要求判对）。② Firefly20aff Fake/Not tampered probe>trufor，无 suspicious，不变。③ MNW0879 Real/Not tampered probe>trufor，无 suspicious，不变。④ 44747e Fake/Uncertain probe>trufor>pim，无 suspicious，文字同区重叠但未误报，不变。⑤ 024e Fake/Tampered probe>trufor>pim，c1 仅 TruFor `E-1193a6a5c6` + 文字 PIM 无同区支持，合法单专家，不变。⑥ 026e Fake/Tampered probe>trufor，仅 TruFor `E-faf20b8e0c` 单专家独立支持，不变。⑦ 026orig Fake/Not tampered probe>trufor>pim，无 suspicious，水印解释 c2，不变。⑧ Columbia13e Fake/Tampered probe>trufor>pim，merged c1 per_source both overlap 196200，合法双专家同区，不变。
5. **相对 main 的运行时差异（6 文件 +2795/-302）**：主分支 `0fe9de2d` → `d8ebbb35` 仅改 `state_machine/controller.py`（统一复核权限、local_closing 去重、PIM 请求区、强候选共享判定、结构化引用校验/纠错、只读审计）、`state_machine/candidate_policy.py`（强弱阈值与依据/PIM 语义统一）、`state_machine/evidence_tokenizer.py`（强度字段与 pim_region_check 可见）、`mllm/message_builder.py`（deep 规则统一，fast 未变）、`utils/coverage.py`（`coverage_final_note` 仅重写反馈）、`utils/evidence_ledger.py`（区间/规则阈值/候选字段绑定/科学计数法）；`main.py`/`config.py`/`experts/*` 无运行时差异。
6. **剩余问题**：§14.138 全 60 图总体 51 vs main/A 53、Fake 检出 31 vs 33、局部 T 8 vs 9、IoU .3472/.2998 vs .354/.3169、强候选采纳率 41.2% vs 52.9%，44747e/41587e/081e 强候选仍未采纳，局部 FP 0857/016orig 仍存在（§14.139 修复 016orig 引用但未改 Fake/Tampered 判断）；PIM 9 次贡献混合（2 纠正+1 确立正确、2 错误、1 未解决、3 维持）；coverage failed3/joint5/截断5/1 loop_protection；§14.139 未重跑 60 图，仅 8 焦点验证无 verdict/local 变化；模型 suspicious_regions 仍未输出显式 candidate_id（校验器支持该字段并用 bbox 匹配候选 ID，提示主体未改）。
7. **合入建议**：§14.139 引用一致性修复本身可合入（明确工程缺陷、测试/回放/8 样本验证通过、无协议冲突与正常结案退化）；但**不建议把当前整个实验分支无条件直接合入 main**，因 §14.138 全 60 图总体/Fake/局部 T/IoU 与强候选采纳回退仍在且本轮未重跑 60 图证明改善；若团队接受局部精确率/工程一致性优先的权衡可有条件合入并记录回退，若要求总体不降则先解决强候选采纳/SFT 或提示策略问题再评估。交付 `sft_data/deep_review_evidence_citation_14139_20261215/`（`run_config.json`、`samples_focus8.json`、`focus8/`、`focus8_run.log`、`README.md`、`analysis/{report.md,conclusion.md,focus8_comparison.json/md,trace_replay.json/md}`）；更新 `plan.md` §14.139、`KNOWN_ISSUES.md` §Q、`EXPERIMENT_REVIEW.md` §11、`claude_operation_log.md`。未合并 main。
8. **后续已确定工作顺序**：
   1. 确定并合并正式深判 Base。
   2. 将 synthesis 从最终裁决轮拆出，独立生成综合报告。
   3. 冻结双模式 Base。
   4. 复用 §14.112 已有的同一批 200 张 JPEG-q95 和原始评测清单，在统一配置下开展完整 Base 对照，后续继续用于 SFT 前后对照，不进入训练集。


## §14.140 正式深判 Base 定型与 main 合并记录（2026-12-15，已合并 main）

1. **合并概要与提交链**：main 原提交 `0fe9de2d`；实验分支 `codex/deep-review-preserve-coverage` 在 §14.139 交付提交 `79e47b34` 上补充离线回放真值读取修复 `54a3db93`（`scripts/replay_evidence_citation_14139.py` 按 `sample_id` 从 `samples_60.json` 读取真值，不再把 records 中模型预测 `local_manipulation` 当真值；重生成 `trace_replay.json/md` 及 60 图真值核对；发现统计与结论不变）。随后将 `codex/deep-review-preserve-coverage` 以 `--no-ff` 合并入 main，合并提交 `d9ea5913`；保留完整提交历史与原实验分支，未创建 PR；本轮随后在 main 上更新正式基线文档。保留快判 §14.133 的匿名路径、提示词、配置和策略，不改模型判定逻辑。
2. **正式纳入 §14.136–§14.139 的成果**：
   1. 统一深判复核动作权限，消除提示允许补测但 Parser 禁止调用的冲突；
   2. 候选采纳、标签降级和复核权限只读审计；
   3. TruFor/PIM 候选强度及判定依据投递（`strong_candidate`/`strength_basis`/per_source 分源）；
   4. PIM 请求区域统计、同区支持和独立候选投递（`pim_region_check`）；
   5. local_closing 按证据状态和具体问题去重（移除会话级 `local_closing_check_sent`）；
   6. 数值、区间、百分比及规则阈值引用校验修复（含科学计数法、候选/字段绑定）；
   7. `suspicious_regions` 与候选区域、专家来源、`evidence_id` 的结构化引用一致性检查与一次纠错/失败保留。
3. **正式双模式配置**：
   - 模型：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，无 LoRA），BF16、greedy、non-thinking；
   - 快判：采用 §14.133，`max_new_tokens=1024`，系统提示 27,754 chars / sha16 `7d4bfa117fab7a84`，FIRST LOOK / LAST CHECK / `candidate_exclusion` / `fast_real_guard` 关闭（保留 §14.133 匿名路径与策略）；
   - 深判：采用 §14.139，`max_new_tokens=2048`，系统提示 44,752 chars / sha16 `bfe6923235173c17`，FIRST LOOK=false、LAST CHECK=true、`candidate_exclusion=true`；
   - 两种模式共用 PROBE、TruFor、PIM 三专家工具池及匿名证据路径机制（`evidence/E-<hex>/{role}.png` + actual↔visible `artifact_display_map`），保留各自提示词、调用策略与功能开关。
4. **历史 60 图对照（只读参考；本轮未重跑完整 60 图）**：

| 指标 | §14.130 | §14.136 | §14.138 |
|---|---:|---:|---:|
| 总体判对 | 53/60 | 52/60 | 51/60 |
| 总体弃权 | 3 | 3 | 5 |
| 真图误报 | 2/24 | 3/24 | 2/24 |
| Fake 检出 | 33/36 | 33/36 | 31/36 |
| 局部检出 | 9/18 | 10/18 | 8/18 |
| 局部误报 | 4/42 | 6/42 | 2/42 |
| 未编辑局部判对 | 28/42 | 28/42 | 32/42 |
| 两项同时判对 | 36/60 | 37/60 | 37/60 |
| bbox IoU | 0.3540 | 0.3899 | 0.3472 |
| pixel IoU | 0.3169 | 0.3465 | 0.2998 |
| 专家调用 | 126 | 134 | 126 |
| PIM 调用 | 9 | 17 | 9 |
| 权限冲突 | 5 | 0 | 0 |
| evidence_check 最终失败 | 8 | 7 | 0 |

   §14.139 在 §14.138 基础上修复结构化证据引用（016 original 引用错误被捕获并由模型改正）；8 张专项真实推理的总体和局部标签均未发生变化；60 张完成离线回放（仅 016 original 触发 `text_structured_same_region_conflict`，12 项合法/反事实边界通过），尚未开展完整 60 图真实重跑。
5. **性能取舍与定型决定**：正式 Base 接受总体准确率和局部召回的小幅回退（相对 §14.130：总体 53→51/60、局部检出 9→8/18、Fake 33→31/36、bbox/pixel IoU .3540/.3169→.3472/.2998），保留局部误报改善（4→2/42）、未编辑局部判对提升（28→32/42）、两项同时判对 37/60、真图误报 2/24、权限冲突清零、evidence_check 最终失败清零、证据协议一致性与候选/复核/引用审计能力；由此确立后续独立 synthesis、正式评测与 SFT 的工程基础。现有剩余问题见 `KNOWN_ISSUES.md` §R。
6. **正式 Base 后续计划（已确定顺序）**：
   1. 保持当前 Base 判定逻辑稳定，暂不继续调整专家阈值、结案规则和提示词主体。
   2. 独立生成 synthesis，将其从最终裁决轮拆出。
   3. 完成 synthesis 验证后冻结双模式 Base。
   4. 复用 §14.112 原有 200 张 JPEG-q95、原样本清单及真值，在统一环境下开展单专家、固定调用、自主快判和自主深判完整对照。
   5. 更新 §14.126 的 60 条 SFT 候选轨迹，开展后续 LoRA 微调。
   6. 原 200 张继续作为 Base 与 SFT 的对照评测集，不进入训练集。


## §14.141 深判独立 synthesis 生成（2026-12-15，实验分支 codex/independent-synthesis，未合 main）

1. **目标与边界**：从最新 `origin/main`（`f483c2ef`，快判 §14.133 / 深判 §14.139）新建分支 `codex/independent-synthesis`；保持现有 Base 判定策略、专家调用逻辑、快判配置与提示词稳定，将 synthesis 从最终裁决轮拆出为裁决冻结后的独立多模态综合鉴伪报告；只开展独立 synthesis 开发与 12 张代表样本验证，不修改快判、专家阈值、候选策略和原有裁决逻辑，不运行完整 60 图、200 图或 SFT，不合并 main。
2. **流程与裁决解耦**：调查阶段 `<verdict>` 保留 `verdict`/`local_manipulation`/`certainty`/`primary_evidence`/`report`/`suspicious_regions`（reason/bbox/evidence），移除 `synthesis` 字段、相关 guidance/rule、缺失 synthesis 的改写反馈及最终校验 feedback 中的 synthesis 改写要求；未调用/未使用专家解释仍保留在调查阶段最终 `reasoning`/`report`。LAST CHECK、证据引用检查、数值检查、最终标签一致性门、normal/final 权限机制保持不变。裁决全部检查/纠错/冻结后，仅深判（含局部能力）调用一次独立多模态 synthesis；模型主动选择 Uncertain 仍生成；推理失败/预算耗尽/最终校验失败导致无有效裁决时记录实际失败状态，不生成虚构结论；快判永不触发独立 synthesis。
3. **独立输入与生成**：独立输入复用原图与实际投递的有效专家图片（匿名证据路径及图片↔证据说明映射），仅使用最终有效信息（冻结 verdict/local_manipulation/certainty/report、最终 reasoning、suspicious_regions 归属、实际专家与工具状态/未调用原因、PROBE 原始分数及分档含义、TruFor 异常图/可靠性图/候选区域/区域响应/同区可靠性/强度分档、PIM 响应图/请求区域统计/同区支持、关键分歧/未决疑点/调查限制）；不重投完整历史对话、旧裁决或旧格式纠正，不输入样本文件名/数据集名/真值。独立提示要求只输出约 200–400 字自然中文正文，不输出 JSON/planning/reasoning/tool 标签/内部候选或证据 ID；区分整图真伪/整图生成/局部编辑、同区印证/未复现/其他区域独立异常、原始分数非概率，说明视觉自然但可靠局部证据仍支持编辑、整体对象增替换重画与周围关系、未用专家原因与裁决冲突时的诚实限制。
4. **调用接口与统计隔离**：复用当前已加载 `Qwen3-VL-8B-Instruct` 与 `Qwen3VLClient`，增加独立多模态报告生成接口（BF16、greedy、non-thinking，`max_new_tokens=1024`，不使用调查 `_call_log`/解析协议/重试/截断统计；调查 `max_new_tokens=2048` 与 `MAX_MODEL_TURNS`/专家预算不变）；独立输出写入最终记录 `synthesis` 字段并另存 `independent_synthesis`（实际输入、原始输出、状态、耗时、输入/输出 tokens、图片映射）；独立生成不得改变冻结 `verdict`/`local_manipulation`/`certainty`/`report`/`suspicious_regions`/证据记录；失败保留原裁决并记录实际状态。分别记录调查阶段 wall time/模型调用/生成 tokens、synthesis 阶段 wall time/输入输出 tokens、全流程端到端时间。
5. **12 张代表样本验证**：复用 12 张 JPEG-q95（MNW 0879、Firefly 20aff、AutoSplice 44747 edited/41587 edited/51724 authentic、EditBench 026 original/edited、016 original/edited、024 edited、Columbia 13 edited、GenImage Glide 00035），使用当前正式深判配置与 baseline60 专家缓存；旧对照优先 `sft_data/deep_review_evidence_citation_14139_20261215/focus8/`（8 张），其余用 `sft_data/deep_review_delivery_14138_20261215/batch1|batch2/`，真值按 `sample_id` 从原清单读取。逐图比较 verdict/local 变化、首专家/调用路径/次数、轮次/长度/截断/格式重试、旧/新 synthesis 全文、最终结论/证据/synthesis 一致性、视觉描述/引用/推断准确性、虚构/机械拼接/复读/无依据确定性、额外独立 synthesis 成本与全流程成本；区分移除旧 verdict 字段导致的调查行为变化与独立生成影响。
6. **交付与测试**：新增回归测试覆盖无 synthesis 调查裁决正常解析结案、仅有效冻结裁决后触发独立 synthesis、独立生成不改变裁决、synthesis 失败保留原裁决、synthesis 不占调查预算/统计、快判不触发、历史结果读取兼容；产出 12 张完整记录、旧新分析、本地 HTML 审核工作台（12 页/样本或单页可切换，原图、实际输入专家证据图、测量/区域、真值与旧新标签、旧新调用路径、新最终 reasoning/区域 reason/report、旧 synthesis vs 新独立 synthesis 对照、调查/报告/总耗时、自动检查发现；相对本地图片路径、提交页面与图片、不打包 ZIP）；更新 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`，提交并推送当前实验分支。
7. **实现落盘（运行提交 `40dbdc1b`）**：
   - `mllm/message_builder.py`：移除深判 `JOINT_VERDICT_JSON` 的 `synthesis` 字段及 `DEEP_SYNTHESIS_GUIDANCE`/`DEEP_SYNTHESIS_RULE`，改为 `DEEP_REPORT_GUIDANCE`/`DEEP_REPORT_RULE`（保留未调用/未使用专家说明须写入调查阶段最终 reasoning/report）；新增 `INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT`（823 chars / sha16 `9dc3deb87b2b5de1`）与 `build_independent_synthesis_messages`（原图+实际投递有效专家图，按序带说明与匿名证据路径映射，不把实际文件名/路径/真值放入模型文本）。快判提示仍为 27,754 chars / sha16 `7d4bfa117fab7a84`；深判提示更新为 44,569 chars / sha16 `8270f418371e3fea`。
   - `state_machine/synthesis_report.py`（新增）：`prepare_independent_synthesis` 构建最终有效输入（冻结 verdict/local_manipulation/certainty/report/reasoning、suspicious_regions 原因/bbox/证据归属、实际专家调用/失败/未调用原因、PROBE 原始分数及分档/非概率说明、TruFor 异常/可靠性图/候选/同区可靠性/强度依据、PIM 响应图/请求区域统计/同区支持/独立候选、关键未决记录与限制）；不重投历史对话/旧裁决/旧格式纠正；保留匿名证据路径与图片↔证据映射。
   - `mllm/base.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/mock_client.py`：新增独立报告生成接口 `generate_independent_report(messages, max_new_tokens=1024)` 与独立 `_report_log`/`report_log()`；Qwen3 复用已加载模型、BF16/greedy/non-thinking，`_inference` 可指定 1024 token，独立调用不进入调查 `_call_log`、不使用 Parser/格式重试，并恢复调查 `last_*` 状态；Mock 提供 CPU 确定性实现；失败返回状态记录。
   - `state_machine/controller.py`：移除缺失 synthesis 改写反馈、移除最终一致性/裁决纠错反馈中的 synthesis 改写要求、移除调查阶段 synthesis 最终组装；在全部检查/纠错/v1-v3 fallback 与只读审计完成后（冻结裁决后）仅 deep+local 能力调用一次 `_run_independent_synthesis`；写入 `final_verdict["synthesis"]` 与 `independent_synthesis`（实际输入/原始输出/状态/耗时/输入输出 tokens/图片映射/冻结保持校验）、兼容 `synthesis_check` 与 `stage_timing`；失败/无有效裁决（`no_parseable_conclusion`、`verdict_validation_failed`、非法标签）跳过并记录实际失败状态且保留原裁决；快判不触发；独立记录通过 `independent_synthesis_calls` 与 `counters.investigation_stage`/`synthesis_stage` 同调查 `model_calls`/重试/截断分开；`main.py` help 文案同步。
   - 回归测试：`tests/test_independent_synthesis_14141.py` 13 项（无 synthesis 裁决正常结案、旧 verdict synthesis 兼容、独立阶段在有效冻结裁决后触发、冻结字段/证据链不被打改、两种独立输出不改变裁决、Uncertain 仍生成、失败/空输出/非法裁决跳过保留、快判不触发、Qwen3 1024 token 与独立日志状态恢复、输入构造匿名/映射/未用专家原因/限制）；更新 prompt 契约测试；全量 `pytest -q` **1925 passed, 6 skipped, 2 warnings in 93.59s**（退出码 0）。
8. **12 张代表样本实际运行（2026-12-15 22:38:07–23:08:56 CST，运行提交 `40dbdc1b`）**：12/12 有效记录、0 failures；模型 `Qwen3-VL-8B-Instruct @ 0c351dd0…`、BF16/greedy/non-thinking、调查 prompt 44,569/`8270f418371e3fea`、调查 2048、synthesis 1024、FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、baseline60 缓存；12/12 synthesis completed，0 truncated/0 retry/0 protocol，`frozen_fields_preserved=true` 且 `evidence_chain_preserved=true` 全部通过。旧对照来源：8 张 focus8 §14.139 + 4 张 §14.138 batch1/2（41587e/batch1、51724a/batch2、016e/batch2、Glide/batch1）；真值均按 `sample_id` 读取 `samples_60.json`。
   - **结果对照**：总体判对旧 10/12 → 新 9/12；局部判对旧 8/12 → 新 9/12；两项同时判对旧 7/12 → 新 8/12。总体变化 3 张：④ 41587e 旧 Real/Not tampered→新 Fake/Tampered（真值 Fake/Tampered，修对）；⑤ 51724a 旧 Real/Uncertain→新 Uncertain/Uncertain（真值 Real/Not tampered，总体退化）；⑧ 016orig 旧 Fake/Tampered→新 Real/Not tampered（真值 Fake/Not tampered，总体退化、局部修对）。局部变化 5 张：③ 44747e 旧 Fake/Uncertain→新 Fake/Tampered（修对）；④ 41587e 修对；⑦ 026e 旧 Fake/Tampered→新 Fake/Uncertain（退化）；⑧ 016orig Tampered→Not tampered（局部修对）；⑫ Glide 旧 Uncertain/Not tampered→新 Uncertain/Uncertain（局部退化）。其余 ① 0879 Real/Not tampered、② Firefly Fake/Not tampered、⑥ 026orig Fake/Not tampered、⑨ 016e Fake/Tampered、⑩ 024e Fake/Tampered、⑪ Columbia13e Fake/Tampered 标签不变。
   - **调用行为**：路径变化 6 张（③ 去掉 pim：probe>trufor>pim→probe>trufor；⑤ probe→pim：trufor>probe→trufor>pim；⑦ 增加 pim：probe>trufor→probe>trufor>pim；⑧ 去掉 pim：probe>trufor>pim→probe>trufor；⑩⑪去掉 pim：probe>trufor>pim→probe>trufor）；首调仍 probe 11/trufor 1；专家调用总数旧 29→新 26，PIM 调用旧 5→新 3；轮次总数旧 64→新 61；调查 model_call_attempts 旧 67→新 65；调查截断旧 2→新 4、格式重试旧 3→新 4；新 `evidence_check` 仅 ⑥ 026orig 失败（旧 pass；同区引用核对误伤 PIM 独立候选 c4 说明，属调查阶段提示/行为变化，与 synthesis 无关）。
   - **成本**：旧全程 1712.65 s / 调查 generated 32,082 tokens / 67 次模型调用；新调查阶段 1677.52 s（-35.13 s，-2.05%）/ 调查 generated 32,322 tokens / 65 次调用；独立 synthesis 阶段 166.20 s（均值 13.85 s，范围 10.318–24.568 s，占新全流程 9.01%）/ generated 3,518 tokens / input 102,136 tokens / 12 次调用（每图 1 次，0 截断 0 重试）；新全流程 1844.88 s（较旧 +132.23 s，+7.72%）；新总生成 tokens 35,840（调查 32,322 + synthesis 3,518）。
9. **synthesis 质量与自动检查**：新旧 synthesis 文本均写全，新合成平均 442.4 chars / 中文字符 321.8（旧 248.2 / 137.9，均在 200–400 字可调目标附近；新不再机械复制 report/reasoning）；旧 synthesis 自动 defect/warning 20/8（内部 c1/E-id/JSON 协议/照搬 report/reasoning/过短）→ 新 2/7。新 defect 2：⑥ 026orig 出现控制器字段 `local_manipulation`、⑦ 026e 出现内部候选编号 `c1/c2`；warning 7：③ 44747e 与 ⑧ 016orig 出现“重绘”等编辑过程推测、④ 41587e 末句“图像整体真实但局部被修改”与冻结总体 Fake 措辞张力、⑤ 51724a 将强候选阈值写成“0.8+”无依据小数、⑦ 026e 与 ⑧ 016orig 称未发现强候选/强信号但记录存在强候选（⑦ c2 0.8145/0.635 强候选、⑧ c1 0.8955/0.6545 强候选）、⑫ Glide 出现 `confidence_mean/anomaly_peak/high_response_fraction` 证据字段名。所有 12 条新 synthesis 均无 `<planning>/<verdict>/<call_*>` 协议标签、无 E-id/候选 c-id（除⑦ c1/c2）、无旧 report/reasoning 机械照搬、无重复句；synthesis 冻结字段/证据链保持 12/12。
10. **调查行为变化归因**：独立 synthesis 位于裁决冻结后且 `frozen_fields_preserved/evidence_chain_preserved` 全真，不参与工具选择/裁决/预算/重试；路径/标签/轮次/evidence_check 变化均发生于调查阶段，归因于移除旧 verdict `synthesis` 字段/指导与缺失 synthesis 改写反馈后的提示变化（叠加贪心运行随机性）。首次动作分歧（旧→新）：① 旧多一轮最终 verdict（6→5 轮）；② 中间 verdict certainty Medium→High；③ 第 3 动作 call:pim→verdict Fake/Tampered；④ 中间 verdict certainty High→Medium；⑤ probe→pim；⑥ 中间 verdict Fake/Tampered→Fake/Uncertain（7→8 轮）；⑦ 中间 verdict Fake/Not tampered→Fake/Uncertain（5→6 轮并增调 pim）；⑧ call:trufor→verdict Real/Uncertain/Medium（去掉 pim、6→5 轮、最终变 Real/Not tampered）；⑨ 中间 verdict Real→Uncertain；⑩ 中间 certainty High→Medium 并去掉 pim；⑪ 去掉 pim、轮次 4→4；⑫ 第 3 动作局部 Uncertain→Not tampered（最终 Uncertain/Uncertain）。独立 synthesis 仅改变输出报告文本、记录字段与成本，未改变上述任一调查结果（同输入重跑不同 synthesis 文本不改变裁决的回归测试通过）。
11. **剩余问题与合入建议**：独立 synthesis 工程链路（冻结后单次调用、输入稀疏化/匿名、独立统计、失败保留、快判不触发、测试/审核页）已达到本轮目标；**但 12 张对照总体判对 10→9（41587e 修对，51724a/016orig 退化）、局部 8→9（44747e/41587e/016orig 修对，026e/Glide 退化）、026orig `evidence_check` 新旧 pass→failed、新 synthesis 仍有 2 处内部字段/编号泄漏和 7 条措辞/强候选/字段名 warning**，且仅 12 张代表样本、非完整 60/200 图。因此**本轮不合并 main**，保留 `codex/independent-synthesis` 分支等待用户审核；建议审核重点：是否接受移除旧 verdict synthesis 字段带来的调查行为波动、修复 026orig evidence_check 同区误报与 synthesis 内部字段/编号/强候选表述提示词，后续审核通过后再冻结双模式 Base 并按 §14.112 原 200 张清单做统一横向对照（原 200 张不入训练集）。
12. **交付物**：`sft_data/deep_review_independent_synthesis_14141_20261215/`：`run_config.json`、`samples_12.json`、`README.md`、`run12/`（records/traces/run_meta/failures/prompts/synthesis prompt）、`analysis/{report.md,conclusion.md,summary.json,comparison.json,per_image_comparison.csv}`、`review/{index.html,README.md,assets/...}`（相对本地图片路径，页面与 65 张本地图片已纳入分支提交，未打 ZIP）；脚本 `scripts/{run_independent_synthesis_14141,analyze_14141_synthesis,render_14141_review}.py`；文档 `plan.md` §14.141、`KNOWN_ISSUES.md` §S、`EXPERIMENT_REVIEW.md` §13、`claude_operation_log.md`。

13. **后续修复与独立 synthesis 质量优化（2026-12-15 23:xx–2026-12-16 00:xx，同分支 codex/independent-synthesis，未合 main）**：保留裁决冻结后独立生成 synthesis 架构；不调整快判、深判调查策略、专家阈值与调用逻辑；不新增 synthesis 控制器检查/格式重试/文本截断；未开展 SFT 或完整 60/200 图评测。
   - **一、同区证据引用检查误报修复**：`state_machine/controller.py` 重写同区引用的文本作用域：按句内子句切分（保留 `[ ]`/括号内 bbox），将候选 ID（`cN`）或精确 bbox 绑定到子句；无候选引用的子句只在同一句内继承当前候选，遇到另一候选即停止；句首共享子句归属首个被点名候选；相邻无候选句仅在同句只提目标候选且相邻句为回指（该区域/该候选/两者等）或泛化的同区共同支持断言时附接。`_same_region_citation_findings` 使用候选作用域文本 `claim_cited = set(_EVIDENCE_ID.findall(claim_text))` 抽取证据 ID，`_find_pim_candidate` 与错误证据 ID 检查均改为按候选 claim 文本范围；`_region_text_negates_same_region` 同步使用候选作用域窗口；`_NEGATED_SAME_REGION` 增加 `(无|没有|未见|缺乏).{0,12}证据.{0,6}支持`。保留真实错误双专家引用检查（单专家候选被写成双专家支持仍报 `same_region_citation`）。新增 `tests/test_same_region_scope_14141.py` 6 项回归：026 original 原始输出无误报、c2 正确双专家同区引用通过、c4 PIM 独立候选通过且不借用相邻 c2 描述、c4/c1 单专家候选错误双专家引用被标记、否定总结句不误触发。
   - **二、独立 synthesis 提示词与上下文自然化**：`state_machine/synthesis_report.py` 新增 `SYNTHESIS_CONTEXT_VERSION = "natural_report_v2"`；模型可见上下文去除内部 ID/候选编号/bbox 坐标/控制器字段/枚举术语，位置改为自然语言（如画面右下角小区域、画面下部中央区域、面积占比），专家值改为自然响应/可靠性分档，并显式组织证据适用范围与限制（PROBE 整图 AI 生成倾向；TruFor/PIM 局部编辑证据；局部未发现异常不能证明整图 AI 生成；整图 AI 生成不能证明后续局部编辑；原始分数非校准概率；未调用专家原因沿用调查记录不编造；不确定性与未决疑点）。`mllm/message_builder.py` 重写 `INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT`：最终配置 918 chars / sha16 `4d725fd63c2b5f83`，要求面向最终用户的自然中文说明（1–2 段、约 200–400 中文字符），交代原图可见内容/关键可疑位置、保留有解释价值的专家名称与关键数值（主要整图分数；至少一个局部响应数值和同区可靠性数值；水印/自然结构排除也先写数值再说明依据）、视觉观察与专家测量及推断边界（区分实际观察/专家测量/合理推测；视觉无明显痕迹但可靠取证支持局部编辑；不虚构添加/替换/重绘/拼接/合成等操作）、证据适用范围、未调用专家原因（仅必要时）、最终判断与不确定性；不输出内部编号/坐标/系统字段/协议标签/列表 JSON。仅调整提示与输入组织，无新增控制器检查、格式重试或文本截断；`controller._run_independent_synthesis` 记录 `context_version` 到合成记录及 actual_input。新增/更新测试（自然化上下文无内部编号/bbox/字段/冻结字样、未用专家原因自然化、提示词范围/自然性断言），`tests/test_independent_synthesis_14141.py` 等目标测试 31 项通过。
   - **三、12 张冻结裁决独立 synthesis 重生成对比（2026-12-15 23:55:03–23:57:15 CST；run_meta 23:55:09–23:57:14）**：新增 `scripts/rerun_independent_synthesis_14141.py`，复用 `run12/records.json` 的 12 张冻结裁决、原图、实际证据与冻结记录字段，不重跑调查；每图一次独立调用，Qwen3-VL-8B-Instruct Base（`0c351dd0…`）、BF16/greedy/non-thinking、max_new_tokens=1024、无 Parser/重试/截断。输出 `synthesis_v2/`（records/records.jsonl/run_meta/failures/synthesis prompt），12/12 completed、0 failures、0 truncated、0 retry、0 protocol；冻结字段与证据链保持 12/12；总耗时 112.269s（均值 9.356s，范围 6.152–17.496s），generated 2,108 tokens、input 95,723 tokens。对比 v1（`run12` 旧提示/旧上下文）：v1 平均 321.8 中文字符（224–418，200–400 内 10/12），系统术语/内部字段泄漏 12/12，具体编辑操作推断 5/12（②③④⑨⑩），自动检查 defect 2 / warning 7，总耗时 166.199s（均值 13.85s）；v2 平均 194.9 中文字符（123–236，200–400 内 5/12，低于 200 为 7/12、无超 400），系统术语/内部字段/候选编号/bbox/协议泄漏 0/12，具体编辑操作推断 0/12，自动检查 defect 0 / warning 1（仅 ② Firefly 123 中文字符偏短），总耗时 112.269s（均值 9.356s，较 v1 -32.4%）。数字保留：12/12 有主要整图分数数字；局部响应数字 11/12（⑫ Glide 无高响应局部热点未列峰值）；局部可靠性数字 10/12（⑧ 016orig 与 ⑫ Glide 未列；⑧ 为剩余缺口）。重点样本：⑥ 026orig 无 c1/c2/bbox/local_manipulation/冻结字段，保留 .9805、TruFor .889/.656、PIM .818 水印同区及“自然结构/水印排除”；⑦ 026edit 保留 .9841、.815/.635、PIM .806、中央 .744/.414，无内部区号；③ 44747e 保留 .9604/.903/.814，说明“肉眼难以察觉”且不虚构具体操作；④ 41587e 位置与冻结证据一致为左下角，保留 .0027/.877/.777，区分局部编辑与整图倾向；② Firefly 保留 .7106/.708–.738/.396–.447 及整图生成与局部无证据关系，但篇幅偏短且“AI风格化”属轻微推测；⑤ 51724 说明 .916 峰值/.475 可靠性/图级 .2381 与 PIM .122/.325 无同区支持，明确“尚不确定”原因；⑧ 016orig 保留 .335、水印解释 .896/.543/.522 且与冻结 Real/Not tampered 一致，但仍未写出同区可靠性 .655 数值。交付 `analysis_v2/{report.md,summary.json,comparison.json,per_image_comparison.csv}`（新脚本 `scripts/compare_synthesis_v2_14141.py`）。已有问题：v2 平均长度仍低于 200 建议下限，7/12 篇幅 <200；⑧ 缺可靠性数字；②“AI风格化”和⑤“后期处理”表述仍略有推测色彩；仅 12 张代表样本。
   - **四、026 original 完整深判复跑验证（2026-12-15 23:57:35–2026-12-16 00:01:46 CST；run_meta 23:57:42–00:01:45）**：新增 `samples_026_original.json`，复用正式深判配置（Qwen3-VL-8B-Instruct Base、BF16/greedy/non-thinking、调查 2048、FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、baseline60 缓存）与更新后的同区检查器，输出 `rerun_026_original/`。结果：`evidence_check` 旧 `failed`（findings 1：把相邻 c2 同区描述串到 PIM 独立候选 c4）→ 新 `pass`（findings 0），冻结裁决保持 Fake/Not tampered/High，证据链保持，独立 synthesis completed（9.898s、195 generated tokens、frozen_fields_preserved/evidence_chain_preserved=true）；调查 232.85s、总 242.901s（旧 run12 记录 242.466s 调查+11.663s synthesis/总254.246s，调查时间差为运行波动，标签与路径一致）。复跑 synthesis 保留“整图 AI 生成与局部编辑检测独立”范围说明，无内部编号/字段；但本次未写局部响应/可靠性数字（新上下文与提示下个别生成波动），作为剩余提示稳定性问题记录。
   - **五、本地 HTML 审核工作台更新**：`scripts/render_14141_review.py` 重写为 v1→v2 对照工作台，输出 `review/index.html`（相对本地图片路径，12 个样本面板 + 65 张本地图片 assets，无 ZIP）：顶部总览卡、026 original 完整深判复跑证据检查对照卡（旧 failed findings 展开/新 pass/新 synthesis）、每图原图、v2 实际输入专家证据图（自然标题）、冻结裁决 verdict/local/certainty/reasoning/report 与冻结 suspicious_regions、专家测量与候选区域归属、修改前 v1 与修改后 v2 独立 synthesis 并排全文及字数/耗时/tokens、v1/v2 自动检查/术语泄漏/具体编辑操作推断对照、v2 实际输入上下文/提示/原始输出折叠区；侧栏可筛选 v2 残留问题。
   - **六、测试与文档**：目标测试 `tests/test_same_region_scope_14141.py`（6）、`tests/test_independent_synthesis_14141.py`、`tests/test_deep_review_evidence_citation_14139.py`、`tests/test_legacy_fast_policy.py` 共 31 项通过；全量 `pytest -q` **1932 passed, 6 skipped, 2 warnings in 87.79s**（退出码 0）。文档更新 `plan.md` §14.141、`KNOWN_ISSUES.md` §S、`EXPERIMENT_REVIEW.md` §13、`claude_operation_log.md`；快判/深判调查策略、专家阈值/调用逻辑未改，未合并 main，等待用户审核。

14. **§14.141 报告层修复与 V3 验证（2026-12-16，同分支 codex/independent-synthesis，未合 main）**：限定在独立 synthesis 阶段，保持快判/深判调查提示、专家调用策略、阈值、结案检查与裁决冻结机制不变，不增加控制器规则。
   - **标签含义统一**：`state_machine/synthesis_report.py` 移除 `_naturalize_text` 中 Fake→“非真实拍摄”映射，统一自然语言标签为：总体真实=未发现足够的整图生成或局部编辑证据；总体为假=存在整图 AI 生成或局部编辑证据；Current Uncertain=当前证据不足以确定总体真实性；Tampered=存在局部编辑证据；Not tampered=未发现足以支持局部编辑的证据。上下文 `【最终判断】` 明确写出标签含义与真实拍摄图经局部编辑也应判假的判断口径，并增加按最终标签生成的总体/局部结论说明，避免把总体为假写成整图并非真实拍摄或把未发现局部编辑写成可能修改。
   - **证据引用与解释逻辑**：`natural_report_v3` 上下文将结构化专家测量（`【专家检测事实】`、`【局部区域测量汇总】`、`【检测使用情况】`）放在调查阶段报告/推理/疑点原因之前，明确数值、位置、可靠性、专家归属和调用状态以实际测量为准；区分 TruFor 图级异常分数、异常图全图峰值、候选区域平均响应、区域峰值（无逐区域峰值时不编造）与同区可靠性；PIM 明确无图级分数、无独立可靠性分数；增加按测量生成的【关键测量核对】【写作要点】【写作检查】，区分未调用/调用失败/已测量但证据不足，明确 PROBE 与 TruFor/PIM 证据不能互相证明，清理推理中“AI生成图像常伴随局部修改”等笼统概括和未证实操作措辞；对关键标签与证据关系提供通用条件化写作提示（如低 PROBE + 局部编辑总体假但保留底层真实拍摄可能、高 PROBE + 局部证据两方面分别支持、未调用 PROBE 的 Uncertain 明确未调用、局部 Uncertain 不得写成已确认编辑）。
   - **提示词与数值要求**：`mllm/message_builder.py` 的独立提示重写为 1865 chars / sha16 `aad42ae1eeb5f3dd`：取消无条件要求同时提供整图分数、局部响应和同区可靠性，按实际测量提供关键数值（PROBE 已调用可引用整图分数；TruFor 关键候选优先区域平均响应+同区可靠性并单独标明图级异常分数，不得把图级分数当区域响应；PIM 只有区域响应、无独立可靠性分数；未调用/失败/无候选按实际说明），保留 V2 内部字段、候选编号、坐标与协议术语自然化；篇幅以讲清证据为准，不强制凑字数。
   - **V3 12 张冻结证据验证**：`scripts/rerun_independent_synthesis_14141.py --out synthesis_v3 --stage-version v3` 复用 `run12` 的 12 张冻结裁决/原图/实际证据，不重跑调查；同模型/解码/预算（Qwen3-VL-8B-Instruct Base 0c351dd0、BF16、greedy、non-thinking、1024 tokens、单次无 Parser/重试/截断）；12/12 completed、0 failures/0 truncated/0 retry/0 protocol、冻结字段与证据链保持 12/12；平均 266.6 中文字符（242–339，200–400 内 11/12，仅 024 edited 184 字），总耗时 141.485s（均值 11.79s），generated 2,830 tokens。V2→V3 对照（`analysis_v3/`，`scripts/compare_synthesis_v3_14141.py`）：V2 平均 194.9 字（7/12 <200）、系统术语泄漏 0、自动 warning 1、语义检查命中 7 张（③未证实概括、④⑨⑪非真实拍摄替代总体标签、⑤未提未调用 PROBE、⑦缺同区重叠、⑨将图级 0.7992 当区域响应、⑩相互印证）→ V3 自动检查 0 defect/0 warning、0 术语/内部编号泄漏、0 具体编辑操作推断、0 语义检查命中；V3 12/12 局部响应数字，11/12 局部可靠性数字（Glide 无候选），整图分数 11/12（51724 未调用 PROBE 不编造）。重点核对：④41587/⑪Columbia 低 PROBE+局部编辑正确判总体假并保留底层真实拍摄可能；③44747/⑩024 edited 分别说明整图生成与局部编辑；⑤51724 明确未调用 PROBE 且证据不足；⑨016 edited 分别写出图级异常分数 0.7992 与区域平均响应 0.765/0.786/0.753、同区可靠性 0.507/0.432/0.472；⑥026orig 写出水印、TruFor 0.889/0.656、PIM 0.818、同区重叠 0.851 及排除；⑦026edit 写出 0.815/0.635、PIM 0.806、重叠 0.826、中央 0.744/0.414、水印排除与局部不确定。
   - **测试与工作台**：`tests/test_independent_synthesis_14141.py` 更新/新增标签语义、测量优先上下文、自然化与提示断言；全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 95.59s**；`review/index.html` 更新为 V2/V3 逐图并排对照（原图、v3 专家证据图、冻结裁决/推理/report、测量/候选归属、自动检查/语义提示、耗时、026 完整复跑卡；相对本地路径、65 图片）。阶段提交 `f64db0a7` 已推送实验分支。

15. **完整 60 图深判回归、历史对照与正式 Base 定型（2026-12-16，同分支合并 main）**：
   - **运行**：使用修改后的分支提交 `f64db0a7`，按 §14.138 正式配置（Qwen3-VL-8B-Instruct Base 0c351dd0、无 LoRA、BF16/greedy/non-thinking、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM 三专家自主调用、匿名证据路径、调查 max_new_tokens=2048、独立 synthesis max_new_tokens=1024、相同 samples_60/真值/JPEG-q95 预处理、baseline60 缓存；deep prompt 44,569 chars/`8270f418371e3fea`；独立 synthesis `natural_report_v3`、prompt 1865 chars/`aad42ae1eeb5f3dd`）运行完整 60 张，分两批各 30 张顺序执行（batch1 10:36:25–11:36:01 CST，batch2 11:36:01–12:34:02 CST）。60/60 完成、0 failures、0 protocol violations、0 verdict_validation_failed、0 evidence_check failed、halting_reason 全 model_concluded；调查截断 9、格式重试 9；独立 synthesis 60/60 completed、冻结字段与证据链保持 60/60、自动检查 defect 0/warning 0、语义检查命中 0（修正检查器 tolerant 误报后人工核对 3 个图级/区域数值相近样本均无混用）、平均 257.5 中文字符（184–373），7/60 出现“阈值”措辞（无内部字段/候选编号/bbox/协议泄漏）。
   - **总体/局部结果（分母 60，含 4 弃权，0 失败）**：总体正确 53/60，总体真实判对 22/24、真图 FP 2/24、Fake 检出 34/36、弃权 4（真图弃权 3、Fake 弃权 1）；局部编辑 T 12/18、局部 FP 3/42、未编辑局部 Not tampered 判对 30/42、编辑局部弃权 1/18、未编辑局部弃权 9/42、局部测量覆盖 60/60、both 40/60；mask-bbox IoU 0.4578、mask-pixel IoU 0.4079。五数据集：Columbia 12/12（局部 T6/6、FP0/6），EditBench 11/12（局部 T3/6、FP1/6），MNW 11/12（真图 FP1/6、局部 FP1/12），GenImage 10/12（Fake5/6、弃权2、局部 FP1/12），AutoSplice 9/12（Fake6/6、局部T3/6、局部FP0/6、真图FP1/6、弃权2）。
   - **自主调用/LAST CHECK/PIM**：首调 probe 55 / trufor 5；单/双/三专家 4/49/7；专家总调用 123（均值 2.05）；模型轮次 292（均值 4.87）；PIM 调用 8（均非首调、8 次后续复核；指定复核区域 1、同区支持真 0、独立候选 4；PIM 前后局部改变 1 — SD15 836 局部 Uncertain→Tampered 属新增 FP、总体改变 0；PIM 样本最终局部正确 1/8、总体正确 6/8）；LAST CHECK 57 样本触发 105 次、触发后补测动作 60（trufor 55/pim 5）、检查记录 134（closing_consistency 16、coverage_review 57、candidate_exclusion 36、closing_gap 12、local_closing 13）。
   - **工程成本**：调查 6392.15s + 独立 synthesis 624.54s = 端到端 7020.64s；调查 generated/input 123,111/4,869,473；synthesis generated/input 13,236/528,456；总 generated/input 136,347/5,397,929。
   - **历史对照**：统一表见 `full60/analysis/report.md`。§14.130 F60（60）：53/60（弃权3、真图FP2/24、Fake33/36、局部T9/18、局部FP4/42、未编辑局部对28/42、both36/60、IoU .3540/.3169、调用126、调查7509.5s）；§14.138 C60（60，当前 main 深判基线）：51/60（弃权5、真图FP2/24、Fake31/36、局部T8/18、局部FP2/42、未编辑局部对32/42、both37/60、IoU .3472/.2998、调用126、调查7491.5s）；§14.139 focus8（8）：8/8（局部T3/4、FP1/4、both6/8、IoU .5496/.4944、调用21、1293.6s）；本轮 V3 完整60：53/60（较 C60 +2，与 A130 持平）、Fake34/36（C +3）、局部T12/18（C +4，A130 +3）、局部FP3/42（C +1，A130 -1）、未编辑局部对30/42（C -2，A130 +2）、both40/60（C +3，A130 +4）、IoU .4578/.4079、调用123（C -3）；本轮同8子集 7/8（局部T3/4、FP0/4、both6/8、IoU .6079/.5189、调用18、1275.5s），相对 §14.139 8/8 仅 016 original 退化（Fake/Tampered→Real/Not tampered，局部改对但总体退化）。逐图变化（vs §14.138 C60）：总体新增判对 5（genimage Real 62b0de4a、41587e、columbia canonxt15e、081 ostrich orig、110 gecko e），总体丢失 3（genimage Real 3aac7d1b、51724a、016 orig）；局部新增 T 5（44747e、41587e、67476e、columbia canonxt15e、081 ostrich e），局部丢失 T 1（026e）；局部新增 FP 2（SD15 836、081 ostrich orig），移除 FP 1（016 orig）；路径变化 16。
   - **正式 Base 定型配置**：本轮不调整快判；快判保持 main 现有 §14.133 配置。深判正式 Base = 调查阶段 `Qwen3-VL-8B-Instruct Base @ 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`、无 LoRA、BF16、greedy、non-thinking、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、调查 max_new_tokens=2048、deep prompt 44,569 chars/`8270f418371e3fea`、专家阈值/调用/结案检查/裁决冻结保持不变；裁决冻结后独立 synthesis 阶段使用 `natural_report_v3`、prompt 1865 chars/`aad42ae1eeb5f3dd`、max_new_tokens=1024、单次调用、无 Parser/格式重试/截断、冻结字段/证据链保持校验；baseline60 专家缓存。
   - **合并决定与后续 SFT 问题**：相对现有正式深判 Base（§14.138/§14.139 C60）总体 51→53、Fake 31→34、局部 T 8→12、both 37→40、IoU .3472/.2998→.4578/.4079，相对 §14.130 F60 总体持平且局部/both/IoU 改善；无系统性退化或新增工程故障，满足用户合并条件，执行正常 merge 合并到最新 main、保留实验分支与历史提交、推送 origin/main。仍需后续 SFT/研究解决：AutoSplice 局部 T 3/6（漏 045e/63067e/51724e 等）与 026e 局部 T 丢失、110gecko e 局部漏检、真图 FP 2/24（0857、67476a）、局部 FP 3/42（SD15 836 与 081 ostrich orig 新增、以及原有 1 例）、PIM 收益有限（8 次调用仅 1 次局部改变且为 FP、同区支持仅 0 次）、截断/格式重试 9/9（较 C60 5/7 增加但无失败/耗尽）、7/60 报告“阈值”措辞、016 orig/51724a/genimage Real3aac 总体退化、跨样本调查波动；后续复用 §14.112 原 200 张图片做横向比较并更新 §14.126 SFT 轨迹/LoRA，原 200 张不入训练集；本轮停止，不启动 200 图或 SFT。


## §14.142 正式 Base 200 图七组完整横向评测（2026-12-16 启动，2026-12-17 完成）

1. **分支与目标**：从最新 origin/main（`5d8e603a`，§14.141 正式 Base）新建实验分支 `codex/base200-full-comparison`；冻结当前正式 Base，在 §14.112 锁定的同一批 200 张 JPEG-q95 评测集上完整比较 A–G 七组，为后续 SFT 建立统一基线。只做评测与分析，不改运行时决策策略、专家阈值、提示词或控制器，不启动 SFT，不合并 main，等待评审。
2. **锁定数据**：严格复用 §14.112 的 200 张图片、顺序、真值、掩码和四批划分（历史分支 `exp/base200-baseline-20261208` commit `3d684271`；原 manifest `sft_data/five_dataset_200_20261208/samples_200.json`，sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`）；组成：GenImage 20 生成+20 Real；MNW 20 fake+20 Real；AutoSplice 20 authentic/forged 对；Columbia 20 authentic+20 spliced；EditBench 20 generated-base original/edited 对。合计 Real 80、Fake 120；纯生成 60、真实底图编辑 40、生成底图再编辑 20、局部编辑总 60、未编辑 140。匿名证据路径；真值与掩码仅离线评分；这 200 张只作评测集，不进入 SFT。
3. **七组定义**（同一 200 张、同一环境/专家权重/阈值/预处理）：
   - A PROBE 单专家：raw image-level score，阈值 0.5；总体真伪判定、纯生成/生成底图/真实底图编辑检出、Real FP、分数分布、AUROC/AP、推理成本；无局部输出。
   - B TruFor 单专家：§14.112 图像级分数与定位口径；score>=0.5 局部检测/误报；60 编辑图定位命中、bbox/mask IoU；140 未编辑异常响应/误报；分数据集响应强度、可靠性与定位。
   - C PIM 单专家：无原生图级分数（不把异常图峰值当总体真实性分数）；§14.112 异常图口径 map>=0.5；60 编辑图定位命中/bbox IoU/mask IoU；140 未编辑高响应面积/峰值/响应分布；分数据集定位；与 TruFor 互补（各自命中、共同命中、共同漏检）；推理成本。
   - D 固定双专家深判：固定调用 PROBE→TruFor 各一次，然后当前正式深判 MLLM 综合证据结案+独立 synthesis；工具池仅 probe/trufor，以当前 `FixedDualMLLM` 程序强制前两回合，确保无额外专家补调；复用当前正式深判证据包、候选区域、分数描述、工具状态、结案协议、标签一致性检查与独立 synthesis。
   - E 固定三专家深判：固定调用 PROBE→TruFor→PIM 各一次，然后当前正式深判 MLLM 结案+独立 synthesis；`FixedDualMLLM` 强制前三回合；其余配置同 D/G。
   - F 自主快判：current main 正式 fast §14.133，Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16、greedy、non-thinking、无 LoRA、max_new_tokens=1024、FIRST LOOK=false、fast_first_look=false、LAST CHECK=false、fast_real_guard=false、candidate_exclusion=false、PROBE/TruFor/PIM、匿名路径、模型自主首调/追调/结案、无独立 synthesis；fast schema 只有总体 verdict/report，无局部判定。
   - G 自主深判：current main 正式 deep §14.141，同 Base、BF16、greedy、non-thinking、无 LoRA、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、三专家池、匿名路径、模型自主首调/追调/复核/结案、调查 max_new_tokens=2048、独立 synthesis `natural_report_v3` max_new_tokens=1024。
   - D/E/G 使用同一正式深判基础配置；D 因固定双专家工具池为 (probe,trufor)，其提示词由当前 `build_forensic_prompt` 生成（sha16 `4822441f6425df4f`），与 E/G 三工具提示（44,569 chars / sha16 `8270f418371e3fea`）差异如实记录；F fast 提示 sha16 `7d4bfa117fab7a84` 与历史一致。
4. **缓存与复杂度口径**：使用独立实验目录的新建 fresh cache（`sft_data/base200_full_comparison_14142_20261216/cache/`，不入库），每张图在 batch experts 阶段实际执行一次 PROBE/TruFor/PIM 原始推理（batch1 使用 `--fresh-cache`，运行时核验 TruFor/PIM `cached=False`，不读取历史 `five_dataset_200_202608` 旧缓存）；A/B/C 记录冷推理耗时；D/E/F/G 只读此缓存。所有 MLLM 调查/裁决/报告/独立 synthesis 本轮新生成，不复用历史模型答案。分别记录：单专家实际推理时间；Agent 缓存调查耗时；独立 synthesis 耗时；Agent 缓存全流程耗时；按实际调用专家路径与独立冷推理时间估算无缓存端到端耗时；实测与估算分列。
5. **批次与进度控制**：四批各 50（每数据集 10，保持类别/配对比例）；每批顺序：A/B/C 单专家+fresh cache → F 快判 → G 自主深判 → D 固定双专家 → E 固定三专家 → 批次/累计汇总；批次自动继续；独立实验目录保存 `samples_200.json/csv`、`run_config.json`、`PROGRESS.md`、`run.log`、`progress_state.json`、各组 `records.jsonl/records.json`、`traces/`、batch comparison 与累计快照；每图写 `records.jsonl` 支持断点续跑；逐图日志记录批、组、样本 ID、完成数、当前耗时、累计耗时、ETA；每组完成后更新 `PROGRESS.md` 和当前累计对照；每批完成后提交并推送结果。
6. **指标**：
   - 总体：正确/200、Fake/120、Real 正确/80、Real FP/80、弃权率、P/R/F1/Balanced Accuracy、确定样本准确率与覆盖率、纯生成/60、真实底图编辑/40、生成底图再编辑/20（适用组 A/D/E/F/G；B/C N/A）。
   - 局部：编辑 Tampered/60、未编辑局部 FP/140、未编辑局部正确/140、局部弃权、局部 P/R/F1、实际局部专家覆盖、真实底图 vs 生成底图编辑、bbox/mask IoU、定位命中率、总体+局部同时正确；区分专家热图定位命中、Agent 最终 Tampered 决策、Agent 最终定位命中、最终 Tampered 且定位正确；保留现有 IoU 方法，报告全部编辑 IoU 与最终 Tampered 子集 IoU，说明 Uncertain 保留候选框时的计分；B/C 使用 map>=0.5 和候选 bbox IoU>=0.1；F/A N/A。
   - Agent 自主性（D/E/F/G）：各专家首调/总调用/调用比例；实际调用路径分布；单/双/三专家调用数；平均专家调用；一次调用正确结案；按路径准确率/弃权/耗时；PIM 首调、主动复核、同区支持、独立发现、追调后裁决变化；LAST CHECK 触发、触发后追调、结论变化；分离自主模型选择追调与控制器反馈触发追调。
   - 专家证据采纳：PROBE 低/中/高区间裁决分布；TruFor 高响应+高可靠候选采纳率；中低可靠采纳/弃权；PIM 与 TruFor 同区采纳；专家正确局部定位但 MLLM 未判 Tampered；专家误定位但 MLLM 过滤假响应；本地专家未调用导致漏检；专家自身漏掉真实编辑区域（掩码仅离线）。
   - 工程/成本：模型轮次、输入/输出 token；格式重试、截断、预算耗尽；标签一致性失败、证据检查失败；各组专家推理/调查/合成/全流程耗时 mean/median/P95；峰值显存；独立 synthesis 成功率、冻结裁决保持、证据引用准确率、内部术语泄漏；弃权/运行失败计入分母并单列；不适用指标标 N/A。
7. **最终分析**：七组总表与适用指标、五数据集对照、单专家 vs Agent 检测/定位差异、固定双 vs 固定三（PIM 收益/代价）、自主深 vs 固定双/三（自主与证据判断价值）、快 vs 深（准确率/弃权/调用/耗时）、与 §14.112 历史 200 图对照（注明历史证据路径/提示词/配置/口径差异）、逐图分析新挽回/丢失/FP/漏检/弃权/未采纳证据；关键同样本比较给配对胜负与 McNemar 精确检验；回答六项研究问题（Agent 是否提升单专家总体/局部、自主是否降调用耗时且保/升准确、PIM 互补价值、深判相对快判增益、主要瓶颈、SFT 重点）。交付 `summary.json`、`per_image.csv`、`report.md`、`analysis.md`、`cases.md`，更新 `plan.md` §14.142、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`，保留完整问题清单。
8. **准备与 pilot 验证**：已新增 `scripts/eval200_14142_common.py`、`scripts/run_experts200_14142.py`、`scripts/run_agent200_14142.py`、`scripts/run_base200_14142.py`、`scripts/analyze_base200_14142.py`；独立实验目录 `sft_data/base200_full_comparison_14142_20261216/`（清单副本、`run_config.json`、`reference_14112/` 历史对照、`.gitignore` 排除 fresh cache 与 pilot）。pilot（`autosplice__58891__edited`，独立 ignored 缓存）七组全部完成、0 failures；D/E/G 独立 synthesis completed 且冻结字段/证据链保持；F 快判 schema 无局部字段如实记录；分析脚本在 pilot 生成全套产物。后续按四批后台运行完整实验，每批提交推送。
9. **执行与最终结果（2026-12-17 完成）**：
   - **运行**：2026-12-16 13:09:22 CST 启动四批完整运行（batch1 13:09–?，batch2/3 自动继续；batch4 于 G 47/50 因会话中断，2026-12-17 08:44:50 CST 从断点续跑，补完 G 最后 3 张、D 50、E 50，11:05:54 CST 完成全部阶段并提交推送 `2a6f4ddf`）；最终 A/B/C/D/E/F/G 各 200/200，运行时/记录 failures=0；专家原始输出 fresh cache 每图一次、无历史缓存复用，MLLM 全部本轮新生成。四批结果与逐图记录/轨迹/分批对照均已入库并推送 `codex/base200-full-comparison`；未修改运行时策略/阈值/提示词/控制器，未启动 SFT，未合并 main。
   - **总体（分母 200，B/C 无总体真伪裁决为 N/A）**：A PROBE 147/200（弃权0、真图FP8/80、Fake75/120、纯生成50/60、真实底图编辑14/40、生成底图再编辑11/20、P/R/F1 .904/.625/.739、BA .762、确定覆盖 1.000、AUROC .8142、AP .8905）；D 固定双专家 161/200（弃权9、FP13/80、Fake97/120、P/R/F1 .882/.808/.844、BA .820、覆盖 .955）；E 固定三专家 154/200（弃权3、FP28/80、Fake102/120、P/R/F1 .785/.850/.816、BA .750、覆盖 .985）；F 自主快判 160/200（弃权16、FP10/80、Fake95/120、P/R/F1 .905/.792/.844、BA .829、覆盖 .920）；G 自主深判 150/200（弃权25、FP9/80、Fake94/120、P/R/F1 .913/.783/.843、BA .822、覆盖 .875）。
   - **局部（编辑60 / 未编辑140）**：B TruFor 局部阳性39/60、FP16/140、未编辑正确124/140、P/R/F1 .709/.650/.678、覆盖1.000、专家热图命中54/60、全部IoU .504/.445、最终Tampered子集IoU .534/.453（n=39）；C PIM 局部阳性59/60、FP121/140、未编辑正确19/140、P/R/F1 .328/.983/.492、专家热图命中49/60、全部IoU .514/.448；TruFor/PIM 互补 both46、TruFor-only8、PIM-only3、both-miss3、union57；D 编辑Tampered34/60、局部FP12/140、局部弃权（编辑）4（全部16）、P/R/F1 .739/.567/.641、专家热图命中57/60/已调54/60、Agent区域命中33/60、最终Tampered+定位正确33/60、全部IoU .386/.345、最终Tampered子集IoU .681/.608、both136/200；E T44/60、FP39/140、编辑弃权5（全部17）、P/R/F1 .530/.733/.615、热图57/57、区域命中40/60、最终Tampered+定位正确40/60、IoU .499/.443 与 .680/.605、both116/200；G T33/60、FP11/140、编辑弃权14（全部51）、P/R/F1 .750/.550/.635、热图57/已调54、区域命中31/60、最终Tampered+定位正确30/60、IoU .383/.345 与 .672/.604、both109/200。真实底图/生成底图编辑Tampered：B 35/40、4/20；C 39/40、20/20；D 32/40、2/20；E 33/40、11/20；G 27/40、6/20。
   - **Agent 自主性**：D 调用400（均2，首调 probe200，路径 probe>trufor 全200；forced=2，LAST CHECK 触发139样本/161检查/结论变化1，无追调）；E 调用600（均3，路径 probe>trufor>pim 全200；forced=3，PIM主动复核200/200，同区支持109、独立发现132，LAST CHECK 144/157/0/5）；F 调用323（均1.615，首调 probe186/trufor12/pim2；单/双/三专家 109/59/32；一次调用判对90；自主追调尝试3、控制器反馈触发120；PIM首调2/总34/主动复核32/同区支持16/独立发现0/前后verdict变化2/local0）；G 调用417（均2.085，首调 probe193/trufor7，路径 probe>trufor169、probe>trufor>pim24、trufor7；单/双/三 7/169/24；一次调用判对7；自主追调2/控制器反馈215；PIM首调0/总24/主动复核24/同区支持11/独立发现14/前后verdict0/local变化2；LAST CHECK 194样本/343检查/后追调214/结论变化93：closing_consistency62、coverage_review198、local_closing36、candidate_exclusion103、closing_gap41）。
   - **证据采纳**：PROBE 三档 verdict 分布、TruFor 高响应+高可靠采纳（Tampered率）D 32/57=.561、E 37/57=.649、G 26/57=.456；中低可靠（T/U/N）D 14/12/109、E 45/16/74（另有1 null）、G 18/37/80；PIM 同区采纳 E 65/109=.596、G 0/11、D N/A；专家命中但未判 Tampered（编辑）D 23/57、E 13/57、G 24/57；未编辑高响应被过滤 D 115/139、E 88/139、G 92/139；专家自身漏检均为3；编辑漏判 D 26=未调0+已调命中未采纳23+专家漏检3，E 16=0+13+3，G 27=0+24+3。
   - **工程/成本**：A/B/C 单专家实测均值/中位/P95（s）：PROBE .79/.22/.69（4个每批首样本约28s冷加载尖峰）、TruFor 7.63/7.34/10.78、PIM .33/.23/.65；D/E/F/G 缓存调查均值/P95：47.9/88.0、80.5/189.7、30.7/59.2、99.8/177.1；独立 synthesis 均值/P95：D 9.8/15.3、E 11.2/19.3、G 10.5/17.9；Agent缓存全流程均值/中位/P95：D 57.8/54.9/101.6、E 91.8/72.6/201.6、F 30.7/23.2/59.2、G 110.4/102.6/185.7；无缓存估算均值/P95：D 66.2/109.1、E 100.5/208.7、F 35.4/67.7、G 118.8/193.3；模型轮次均值 D3.91/E4.96/F3.20/G4.89；调查+合成输入/输出 token 均值 D44590/1112、E65535/1592、F31308/632、G88584/2156；格式重试/截断/预算耗尽 D3/3/0、E39/37/1、F35/1/0、G22/17/1；标签一致性失败/证据检查失败 D0/6、E2/10、F0/19、G0/3；峰值显存GB max/mean D28.09/26.18、E31.99/28.94、F26.10/23.87、G29.54/27.78；独立 synthesis 完成/失败/跳过 D200/0/0、E197/0/3（3例 skipped_invalid_verdict：1 no_parseable_conclusion +2 verdict_validation_failed）、G200/0/0，冻结字段/证据链保持完成分母全通过，引用准确率 D .9969/E1.0/G1.0，缺陷 D0/E0/G0、warning D12/E0/G6，内部术语泄漏 D15/E19/G30，语义提示 D3/E7/G11。
   - **配对检验（200同样本，McNemar精确）**：总体 A↔D D净胜+14 p=.0288；A↔E E+7 p=.41；A↔F F+13 p=.0241；A↔G G+3 p=.761；D↔E D+7 p=.265；D↔F 差1 p=1.0；D↔G D+11 p=.0708；E↔F F+6 p=.405；E↔G E+4 p=.618；F↔G F+10 p=.121。局部 B 相对 D/E/G 的二元局部决策正确数更高（B vs E 43/13 p=7.33e-5，B vs D 19/6 p=.0146，B vs G 49/11 p=7.56e-7）；C vs D/E/G 因高假阳性显著落后（如 C vs E 19/74 p=7.72e-9）；D vs E 局部 D 39/22 p=.0396（D 局部二元准确率更高）；D vs G 局部 D 45/20 p=.00263；E vs G 局部 +8 p=.416。
   - **§14.112 历史对照（历史 fast/auto_deep/fixed_deep；历史 Base 176b0368/RTX4090；fast prompt 27754，deep 40758/1024；本轮 Base 5d8e603a/RTX4080 SUPER；当前 3 工具 deep 44569/`8270f418371e3fea`/2048 + 独立 synthesis `natural_report_v3`/1024；证据路径同锁定 manifest/匿名映射，缓存分别为历史旧 cache 与本轮 fresh cache；历史无 D 固定双专家臂与冻结后独立 synthesis，固定组旧包装 `FixedThenQwen` 对比当前 `FixedDualMLLM`）**：F↔历史 fast 新挽回8/新丢失8（总体均160/200；历史弃权19→本轮16、Fake94→95、真实底图编辑33→33、生成底图11→12；FP10不变）；G↔auto_deep 总体新挽回11/丢失17、新真图FP3/移除3、局部新挽回10/丢失5、新局部FP8/移除9（历史156/200→本轮150、弃权17→25、局部T28→33、局部FP12→11）；E↔fixed_deep 总体上+6/丢18、新真图FP13/移除0、局部新挽回5/丢失11、新局部FP17/移除20（历史166/200→本轮154、弃权2→3、局部T50→44、局部FP42→39）。逐图明细见 `cases.md` 与 `per_image.csv`。
   - **研究问题结论**：①Agent 总体相对 PROBE 明显提升的是 D（+14，p=.029）与 F（+13，p=.024）；局部上 Agent FP 控制优于 PIM 但召回低于 PIM/TruFor 热图，最终 Tampered 子集定位 IoU .67–.68/.60–.61 高于单专家全编辑 IoU；②自主 F 调用/耗时显著低于固定 D/E；自主 G 调用比 E 少但耗时/弃权更高，未同时实现省时与准确；③PIM 互补定位存在（并集57/60、共同漏检3）但 D→E 局部召回+10伴随局部FP+27、真图FP+15、总体-7，收益被过度采纳/误报抵消；④深判相对快判多3.6倍耗时主要换来局部判定/定位与结构化报告，总体 160→150、弃权16→25，当前成本收益不划算；⑤主要瓶颈是证据采纳与最终裁决校准（漏判23/13/24为已调用命中未采纳，专家自身漏检均3、未调用可命中0），E 同时暴露假阳性校准问题；⑥SFT 优先校准已返回强证据的局部采纳/结案、真图与未编辑假响应过滤、抽帧/修错与拒答收窄，同时保持快判低调用优势，暂不通过加长深判调查或继续加专家调用获益。
   - **产物**：`sft_data/base200_full_comparison_14142_20261216/{summary.json,per_image.csv,per_image.json,report.md,analysis.md,cases.md,PROGRESS.md,run.log,progress_state.json,run_config.json,samples_200.json,samples_200.csv}`、`batch{1..4}/{experts,D_fixed_dual,E_fixed_triple,F_fast,G_auto_deep}/{records*,traces,run_meta,...}`、`batch*/comparison/`、`analysis/` 分阶段快照与 `reference_14112/`；脚本 `eval200_14142_common.py`、`run_experts200_14142.py`、`run_agent200_14142.py`、`run_base200_14142.py`、`analyze_base200_14142.py`。文档更新 `plan.md` §14.142、`KNOWN_ISSUES.md` §T、`EXPERIMENT_REVIEW.md` §14、本日志；保留完整问题清单，不合并 main，等待评审。

10. **统计口径修正（v2，2026-12-17，离线重算；不改运行时/不重跑200图）**：
   - **范围与原则**：基于同一 §14.142 锁定200图、原始 records/traces/专家测量离线重算，未重新推理，未修改 `main.py`/`state_machine/`/`mllm/`/专家/阈值/提示/控制器，未开展专项错例分析、SFT或千图评测，不合并 main。旧版统计与脚本保留于 `sft_data/base200_full_comparison_14142_20261216/legacy_v1_14142/`（含旧 summary/report/analysis/cases/per_image/PROGRESS 与 `analyze_base200_14142_v1.py`）及 `scripts/analyze_base200_14142_v1.py`；修正版分析脚本为 `scripts/analyze_base200_14142.py`（v2），重新生成根目录 `summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`、`PROGRESS.md`、`v1_v2_diff.md`、`v1_v2_diff.json` 与 `analysis/final/`、`analysis/final_corrected/`、分批 comparison 快照。
   - **①无效裁决/协议校验失败计分**：E组3例协议失败明细：`eb_gen_048_cat__original`（no_parseable_conclusion，raw Uncertain/None，v1总体主动弃权/局部弃权→v2协议失败）；`genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95`（verdict_validation_failed，raw Real/Tampered，v1总体正确+局部FP→v2协议失败）；`eb_gen_057_ostrich__edited`（verdict_validation_failed，raw Real/Tampered，v1局部TP+定位命中→v2协议失败）。无效裁决保留原始输出、计入总分母200、不计正确、不计有效错误、不计主动弃权，单独列出失败数量与原因；运行失败0。修正后E总体：正确153/200、有效错误42、主动弃权2、协议失败3、运行失败0；E局部：正确132/200、有效错误49、主动弃权16、协议失败3、运行失败0；其余六组数值不变（A147/53/0/0/0、D161/30/9/0/0、F160/24/16/0/0、G150/25/25/0/0；B局部163/37/0/0/0）。报告5张结果拆解表并列出总体/局部错误、主动弃权、协议校验失败、运行失败。
   - **②五数据集独立表**：report.md §3 重新生成四张独立表：表1总体（各组五数据集正确数/准确率/Fake检出/Real判对/真图误报/主动弃权/协议失败/运行失败，所有指标标分子分母，N/A如B/C无总体、EditBench无Real）；表2局部（编辑检出/未编辑局部FP/局部弃权/F1，含TP/FP/FN分母；GenImage/MNW无编辑记N/A；C PIM正式局部裁决N/A）；表3总体+局部同时判对（D/E/G，全局136/116/109/200及分数据集）；表4分数据集定位命中与IoU（编辑n=0为N/A）。不再将D/E/G局部检出/FP混入总体表。
   - **③单专家/Agent口径修正**：PROBE保留图级score>=0.5总体真假（147/200、FP8/80、Fake75/120、AUROC .8142/AP .8905），单列整图AI生成来源检测（whole_image_generation AI-generated80/Real120：TP61/80、FP22/120、准确率.7950、P/R/F1 .735/.762/.749、BA .7896、AUROC .8900/AP .8155；pure_generated 50/60、generated_base_edited 11/20、real_base_edited 14/40、real_original判对72/80）。TruFor分开图级异常分数判定（score>=0.5，TP39/FP16/FN21/TN124、正确163/200）与异常图定位（map>=0.5编辑60/60、未编辑132/140、定位命中54/60、全编辑IoU .5037/.4445）。PIM无原生图级分数，map>=0.5统计改名为“存在高响应区域”：编辑高响应覆盖59/60、未编辑121/140、高响应面积fraction均值编辑.1703/未编辑.0642、峰值均值.9511/.8127、定位命中49/60、全编辑zero-imputed IoU .5054/.4405、非空n59 IoU .5140/.4479；C的正式局部裁决/F1/最终Tampered子集N/A，不与MLLM裁决混同。
   - **④统一定位口径**：全部60张编辑图为主分母，无有效预测区域/无效裁决预测区域IoU计0，沿用bbox IoU>=0.1命中。全局：B专家原始热图命中54/60、全部编辑IoU .5037/.4445、非空n60 .5037/.4445；C PIM原始命中49/60、全部编辑IoU .5054/.4405、非空n59 .5140/.4479；D专家原始合并57/60（TruFor54/PIM49）、Agent实际调用命中54/60、Agent输出区域命中33/60、最终Tampered+定位正确33/60、全部编辑IoU .3861/.3447、非空n34 .6814/.6082、最终Tampered子集n34 .6814/.6082；E专家57/已调57、Agent区域39/60、最终Tampered+定位39/60、全部IoU .4880/.4336、非空n43 .6809/.6050、最终子集n43 .6809/.6050（无效裁决排除）；G专家57/已调54、Agent区域31/60、最终Tampered+定位30/60、全部IoU .3833/.3446、非空n35 .6570/.5908、最终子集n33 .6717/.6039。Uncertain保留候选框计入Agent输出区域命中/全部编辑IoU/非空IoU，不计入最终Tampered子集或最终Tampered+定位正确；G另有1例有效Not tampered保留候选且命中（eb_gen_018_letter_style_real__edited）计入输出区域命中但不计入最终Tampered+定位正确（解释31 vs 30）。
   - **⑤自主调用事件复核**：按控制器事件+trace全用户消息序列与Parser重分类（不只看上一条System）：D固定程序400/400；E固定程序600/600 + 1次协议/格式显式纠错后probe请求重复跳过（0执行），总请求601/执行600/重复跳过1；F自主首调200/200、自主补测3/3、控制器复核建议后模型自选120/120（fast_real_review86、local_review_hint31、preclose_closing_gap3）；G自主首调200/200、自主补测2/2、控制器复核建议后模型自选214/214（LAST CHECK 209 + local_review_hint5）、协议/格式显式纠错要求后动作1/1；D/E/F/G固定/非固定均无工具不可用、执行失败、协议/格式拒绝、复核只写拒绝、无法可靠区分（0）；malformed/未闭合输出轮E7/G2另单列；逐样本事件执行序列与实际executed_order核对0不匹配；控制器明确指定具体专家调用0（F/G自主选择工具，显式纠错只要求合法动作）。旧v1的F feedback120实为复核建议后自选；G旧feedback215=214复核建议自选+1显式纠错要求。
   - **⑥修正前后差异与结论影响**：`v1_v2_diff.md/json` 记录45项数值/新增分类差异（含BA统一口径）。核心数值变化仅在E及C定位主口径：E总体正确154→153、主动弃权3→2、错误43→42、协议失败未单列→3、准确率.770→.765、确定准确率.7817→.7846、覆盖率.985→.975、BA .750→.7437（BA统一口径后）；E局部TP44→43、FP39→38、主动弃权全部17→16、错误50→49、协议失败0→3、精度.5301→.5309、召回.7333→.7167、F1 .6154→.6099、BA .7274→.6762（BA统一口径后）、局部正确133→132；E定位命中/最终Tampered+定位正确40→39、全编辑IoU .4987/.4434→.4880/.4336、最终子集n44→43 IoU .6801/.6046→.6809/.6050；C全编辑IoU主口径.5140/.4479（非空旧口径）→.5054/.4405（全60 zero-imputed）；E相关McNemar配对（A↔E、B↔E局部、D↔E局/总、E↔F、E↔G）及E↔historical配对计数微调；其余A/B/D/F/G数值不变。结论未改变：D/F总体最高、E高召回高假阳性且3协议失败、G高弃权/耗时、PIM互补被假阳性与采纳抵消、主要瓶颈为证据采纳/裁决校准、F快判成本最低且深判相对快判成本收益不划算。验证：5个评测脚本 py_compile通过；全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 97.16s**；原始200图未重跑，运行时未改，分支 `codex/base200-full-comparison` 提交推送，未合并 main，等待评审。


11. **Balanced Accuracy口径统一与正式 Base 200 图开发评测基线合入 main（2026-12-17）**：
   - **BA统一口径**：正类召回率（TPR）与负类召回率（TNR）均以对应真值的全部样本为分母，主动弃权/协议失败/运行失败保留在分母中；确定答案准确率与覆盖率继续单列（确定为correct+error；覆盖率=确定/总分母）。更新统计版本为 `v2.1_corrected_ba`：总体BA A .7625、D .8042（TPR.8083/TNR.80）、E .7437（.85/.6375）、F .8021（.7917/.8125）、G .7417（.7833/.70）；局部BA B .7679（TP .65/TNR .8857）、D .6976（.5667/.8286）、E .6762（.7167/.6357）、G .6036（.55/.6571）。`v1_v2_diff.md/json` 更新为45项差异（新增BA变化）。
   - **基线合入 main**：将评测脚本（`eval200_14142_common.py`、`run_experts200_14142.py`、`run_agent200_14142.py`、`run_base200_14142.py`、`analyze_base200_14142.py`（v2.1）、`analyze_base200_14142_v1.py`）、最终修正版统计/逐图对照（`summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.*`、`PROGRESS.md`、`run_config.json`、`samples_200.json/csv`）、小体积旧版对照（legacy_v1/v2 文档统计副本）与本文档合入 main；大体积原始 records/traces、图片/掩码、阶段快照、缓存保留在实验分支 `codex/base200-full-comparison`（原始数据提交见 `DATA_SOURCES.md`），main 中记录分支、提交和原始数据路径，可追溯且不膨胀。正式登记为 **Base 200 图开发评测基线**（A–G七组，v2.1口径）。随后从合并后的最新 main 新开 `codex/deep-abstention-diagnosis` 开展 §14.143 深判过度弃权专项诊断（仅诊断，不改运行时/不重跑）。

## §14.156 推理性能分析与加速（设计计划，2026-12-20，分支 `codex/inference-acceleration`，未合 main）

1. **分支与边界**：从最新 origin/main（`5b32d5cd`，§14.142 正式 Base：§14.133 快判 + §14.141 深判 + 独立 synthesis）新建 `codex/inference-acceleration`；保留 `codex/deep-investigation-state` 实验分支，不合并 §14.145–§14.155 任何改动。只做推理性能测量、工程加速与12图对照；保持 Qwen3-VL-8B-Instruct 原始权重 `0c351dd0`、BF16、greedy、non-thinking、max_new_tokens（fast 1024/deep 2048/synthesis 1024）、PROBE/TruFor/PIM 权重/阈值/缓存、fast/deep 提示词、FIRST LOOK/LAST CHECK/匿名路径、JPEG-q95 输入、多模态证据内容、调查/裁决/独立 synthesis 流程不变；不通过减专家、缩提示、降分辨率、减轮次、降预算、取消 synthesis 或量化模型加速；不改鉴伪策略，不开展新200图正式评测、不训练、不合并 main。
2. **现有流程梳理与基线测量**：阅读 `mllm/qwen3_client.py`、`mllm/qwen_client.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`scripts/run_agent200_14142.py`、`scripts/eval200_14142_common.py`、专家实现与 `scripts/run_fast_eval_14133.py`/`run_independent_synthesis_14141.py`/`run_experts200_14142.py`，梳理模型加载、消息重建/图像加载、processor、vision encoder、prefill/decode、专家（PROBE 载入进程内、TruFor 子进程冷启动、PIM 进程内）、证据处理、LAST CHECK、独立 synthesis 与逐样本 `gc.collect()/empty_cache`。从原60选12张代表（覆盖五数据集、Real/Fake、edited/unedited、单/双/三专家路径；拟选 `genimage__Real__3aac…`、`genimage__SD15__836…`、`mnw__Real__DIV2K_valid_HR__0824…`、`mnw__Fake__Adobe_Firefly_v4__20aff…`、`autosplice__51724__authentic`、`autosplice__44747__edited`、`columbia__canonxt__sub_19__authentic`、`columbia__canonxt__sub_11__edited`、`eb_gen_045__original`、`eb_gen_026__original`、`eb_gen_026__edited`、`eb_gen_016__edited`），在当前 GPU 分别跑原版快判、深判基线；记录每调用输入/输出token、图像token/图像数、TTFT、prefill/decode、预处理、模型/专家/synthesis耗时、峰值显存、GPU利用率采样、CPU等待、多轮重复系统提示/图像/历史规模；专家对照区分“TruFor/PIM复用已有baseline60缓存+PROBE本次实测缓存”的Agent推理口径与“真实专家在线推理”口径（PROBE/TruFor/PIM 12张 fresh 单独测量并报告冷/热）。历史 §14.142 200图时间仅作背景参照。
3. **候选优化与独立推理层**：新增可切换推理层（独立模块/配置，原 Transformers 后端保留为基准与回退），不修改控制器策略逻辑：
   - 减少重复计算：检查/明确 `use_cache` 与 attention 实现，确认当前默认 sdpa/eager（无 flash_attn）并保留相同数值路径；会话内缓存安全共享的已加载 PIL 图像对象/重复预处理结果（验证像素尺寸/内容不变）；去除每样本强制 `gc.collect()/torch.cuda.empty_cache()`（改为按需/阶段末，避免同步清理开销），核查 TruFor 子进程前释放逻辑在缓存命中下不触发；记录多轮历史前缀重复比例。
   - 多会话并发与批量推理：同一进程加载一份 MLLM 权重，多个独立会话共享后端；每会话独立控制器/对话/证据链/候选/预算/日志，同一会话仍按模型动作顺序调用专家；后端将不同会话已准备好的 MLLM 请求按 max_new_tokens 分组、动态按显存安全批量（可选 batch window）合并为 HF `generate` 批量推理（左padding+attention_mask+position_ids；保持贪心/non-thinking/图像内容尺寸一致）；专家经线程安全缓存包装共享；尝试并发 1、2、4（显存允许再高），记录 OOM/回退；评估专家/CPU/IO 与 GPU 生成重叠。
   - 缓存：区分 generate 内部 KV cache、跨请求系统前缀/图像前缀重复（分析收益与可行性；若实现前缀缓存须验证等价，否则如实报告剩余瓶颈）、多会话共享图像预处理、七组间真实专家测量缓存；严禁复用历史 MLLM 裁决/调查动作/生成文本。
   - vLLM 评估：当前环境无 vllm（`ModuleNotFoundError`）、Transformers 5.14/torch 2.5.1+cu124、根盘剩余空间有限；先检查安装/兼容成本，如需要大规模重装/升级 torch-CUDA 或额外下载模型则记录预计需求并继续其他优化，不破坏当前环境；若可低成本隔离验证再做小批对照。
4. **12图加速前后对照**：同一12图、同一GPU、同一专家缓存口径；比较原版与优化版快判/深判（并发1/2/4及更高若可行）。报告总耗时、单图均值、P50/P95、每小时图片数、加速倍数；输入处理速度、输出token/s、峰值显存、GPU利用率；模型加载/预处理/vision/prefill/decode/专家/证据处理/合成各阶段耗时与节省；并发吞吐/显存/稳定性；总体/局部标签、定位、专家调用顺序、实际调用次数、格式失败、截断与synthesis完成；发生行为变化样本列出首次分歧位置与可能原因（同后端纯工程优化优先复现原生成，批处理后端数值差异如实记录）；分别报告缓存命中Agent耗时与真实在线端到端耗时。
5. **硬件与运行成本建议**：基于实测显存/并发/延迟，估算当前32GB建议并发、48GB/80GB可支持并发、单卡并发 vs 多卡独立分片适用性；估算200图/1000图快判、深判、固定双专家、固定三专家及完整七组+纯MLLM对照耗时；区分实测与估算，分析显存容量、算力、显存带宽收益。
6. **交付与停止条件**：保存原版/优化版代码、基准与优化脚本、逐调用/逐会话日志、配置文件、12图行为对照、性能汇总表与推荐命令；新增 `scripts/` 性能基准/优化运行/分析报告脚本及 `sft_data/inference_acceleration_14156_20261220/` 结果；更新 plan.md §14.156、KNOWN_ISSUES.md（完整问题清单/新问题编号）、claude_operation_log.md；全量 pytest；提交并推送 `codex/inference-acceleration`；完成12图对照与报告后停止等待复核，不扩200/1000图正式评测、不SFT、不合并 main。

### §14.156 实施与结果（2026-12-20，分支 `codex/inference-acceleration`，未合 main）

1. **已完成的基础设施与真实专家测量**：新增 `mllm/perf_profile.py`（原版推理打点，不改生成参数）、`mllm/inference_runtime.py`（独立共享推理层）、`scripts/benchmark_experts_14156.py`、`scripts/run_perf_14156.py`、`scripts/analyze_accel_14156.py`、`scripts/analyze_accel_14156_report.py`、`tests/test_inference_runtime_14156.py`。真实专家 fresh 测量（`sft_data/inference_acceleration_14156_20261220/expert_measurements/`）：PROBE 首次含加载 25.386s、12 次合计 28.677s（后续均值约 0.30s）；TruFor 每图子进程冷启动均值 8.011s、中位 7.749s（合计 96.132s）；PIM 首次含加载 3.856s（模型加载 2.772s）、后续均值 0.219s；缓存查找 TruFor median 24ms、PIM median 10ms。12 张样本清单覆盖五数据集/真实与生成/局部编辑/单双三专家路径。
2. **原版基线（当前 NVIDIA vGPU-32GB）**：fast 12/12、0 failures，墙钟 424.553s（模型加载 7.40s），单图均值 34.55s、P50 22.81s、P95 80.93s，101.75 图/h，GPU decode 22.13 tok/s，TTFT mean 1.250s，vision 合计 8.06s、processor 4.82s、专家缓存计时 0.17s、残差估算 14.51s；峰值调用显存 23.713GB，GPU util 79.07%，格式重试3/截断1/协议违规0，重复前缀占比 0.6208。deep 12/12、0 failures，墙钟 1680.693s（模型加载 7.45s），单图均值 139.12s、P50 143.19s、P95 198.27s，25.70 图/h，GPU decode 20.91 tok/s，TTFT mean 2.398s，vision 28.86s、processor 17.22s、synthesis 153.77s（9.15%）、残差估算 25.75s；峰值调用显存 27.509GB，GPU util 90.36%，格式重试1/截断1/协议违规0，synthesis 12/12 completed，重复前缀占比 0.9226。原版主要瓶颈为单流自回归 decode（generate 中 decode 占 88.5%/89.0%）与显存带宽/单流 GPU 利用率，prefix/图像/专家缓存命中与 CPU 残差占比较小；deep 已高度占用 GPU。
3. **加速实现**：共享一份 Qwen3VL 权重/processor + 多独立会话（c1/c2/c4）；协调线程按 max_new_tokens 与短窗口聚合同批请求，左 padding+attention_mask+mm_token_type_ids 批量 generate，`--memory-safe` 按输入+完整生成预算 KV×1.25+激活余量(5+1×(B-1)GiB)、deep修复后KV×1.35+激活余量(8.5+1.5×(B-1)GiB)且最大输入>20000不做多请求batch动态缩批、批量异常无traceback回退单请求；每会话独立控制器/对话/证据链/预算/日志；专家线程安全代理带 TruFor `_last`/PIM `_last_map`/layout 快照；按路径+mtime+size 缓存图像 PIL；关闭每样本 gc/empty_cache；注册未填充 SDPA attention 接口按行切真实 token 后缀调用无 mask SDPA，绕开 4D bool padding mask 慢核（无 padding 时委托原始实现）；`--real-experts` 支持真实在线专家口径。未改提示/模型/专家阈值/图像内容/预算/控制器/裁决/独立 synthesis 逻辑，未量化、未复用历史 MLLM 裁决/动作/生成文本；原 Transformers 路径保留为 baseline/回退。
4. **快判 12 图对照（缓存命中口径）**：c1 墙钟 415.096s（1.023x），raw 12/12 完全一致、0 行为变化；c2 墙钟 295.121s（1.439x），墙钟/图 24.59s（会话均值 44.98s 含排队），146.38 图/h，GPU decode 29.05 tok/s（1.313x），峰值 29.293GB，util 82.22%，batch 2:14/1:6，raw 完全一致1/12、行为字段变化3/12（3aac 专家路径少 pim 5→4轮；SD15 2→3轮；0824 5→4轮）；c4 墙钟 253.12s（1.677x），墙钟/图 21.09s（会话均值 75.14s 含排队），170.67 图/h，GPU decode 35.97 tok/s（1.625x），峰值 28.811GB，util 89.71%，batch 4:4/3:4/2:1/1:5，raw 完全一致1/12、行为字段变化5/12（含 autosplice 51724 authentic verdict Fake→Uncertain、首工具/路径变化；columbia sub11 edited 首工具 trufor→pim；以及3aac/SD15/44747轮次或调用路径变化），0 failures/0 protocol violations。输出 token 总数基线7876 vs c2 6795/c4 6728，批处理数值差异导致部分样本少生成/少调用，墙钟加速含此效应；c2/c4 会话延迟高于基线而墙钟吞吐提升（单图延迟与多图吞吐分开看）。快判未达2–4×目标；剩余瓶颈为单流/批量 decode 权重与带宽、HF 逐行 attention/GEMM 小核、prefill padding 不摊销、已完成序列继续 decode、显存安全限制与批处理行为差异。
5. **vLLM 评估**：`vllm`/`flash_attn` 未安装；PyPI `vllm==0.35.0` 要求 torch==2.14.0 / transformers>=5.16.1 / flashinfer / CUDA 级依赖，与本机 torch2.5.1+cu124/Transformers5.14 不兼容；镜像 wheel 约205/418MB，`pip download --no-deps` DNS/网络120s超时；按边界不重装/不换环境，保留 Transformers 基准。报告 §7 给出多模态输入、连续批处理、prefix caching、图像顺序、终止条件与显存调度兼容性验证清单及优先后续方向（独立环境 vLLM/连续批处理/paged KV/prefix cache、跨轮 KV 复用、常驻 TruFor worker 等）。
6. **交付位置**：实验目录 `sft_data/inference_acceleration_14156_20261220/`（`README.md`、`samples_12.json`、`expert_measurements/`、`baseline/{fast,deep}/`、`optimized/{fast,deep}_c{1,2,4}/`、`analysis/{summary.json,runs_summary.csv,report.md,hardware_estimates.json,per_image_comparison.json/csv}`）；深判结果、完整硬件/成本建议、行为对照与真实在线专家口径见 `analysis/report.md`、`analysis/summary.json`、`analysis/runs_summary.csv` 与 `KNOWN_ISSUES.md` §V；真实在线专家 12 图实测已完成快判 `optimized/fast_c4_real_experts`（307.509s、0 failures、实际专家计时合计55.05s；相对基线缓存1.381x），深判在线真实专家未在32GB卡上实际重跑（计入隔离 fresh 测量估算，避免深判单流峰值27.5GB+真实专家显存/长队列风险，报告中明确区分实测与估算）。deep_c4 首跑 OOM（2成功/10失败 wall541.056s）已归档 `failed_runs/deep_c4_pre_fix/`，修复显存安全余量/长上下文限制与无 traceback 异常回退后重跑12/12成功（1422.314s、1.182x、峰值27.51GB、0 failures）；deep_c2（修复前激进显存余量）1341.235s/1.253x、峰值33.02GB不推荐作为32GB稳定配置。本轮最终结论：单流 c1 两模式逐字一致但加速1.00–1.02x；批量 c2/c4 fast 1.44/1.68x、deep 1.25（激进显存）/1.18x（保守稳定），未达2–4×目标，且批处理数值差异导致行为/标签/定位变化（fast c2 3/12、c4 5/12、真实在线7/12；deep c2 7/12、c4 6/12）；正式准确率评测不能直接替换 baseline 或 c1，若采用批处理需完整60图行为回归；后续优先独立环境 vLLM/连续批处理/paged KV/prefix cache 与更高带宽 GPU。

## §14.157 48GB GPU 批量推理优化与12图并发对照（设计计划，2026-12-20，分支 codex/inference-acceleration，未合 main）

1. **范围与边界**：在当前 `codex/inference-acceleration` 分支继续，保留正式 main 鉴伪策略、提示词、专家配置/阈值/缓存、调查/裁决/独立 synthesis 逻辑、BF16/greedy/non-thinking、生成预算（fast 1024/deep 调查2048/synthesis1024）、JPEG-q95 图像与多模态证据内容；不改权重/量化/不减少工具调用/预算/不取消 synthesis；本轮只做 48GB 推理优化与 12 图对照，不开展60/200/1000图正式评测、不SFT、不合并main。
2. **48GB 环境与基线**：确认新 GPU 型号/显存/CUDA/PyTorch/Transformers/推理配置；复用 §14.156 完全相同12样本 `samples_12.json`、专家缓存（baseline60 TruFor/PIM + §14.156真实PROBE落盘缓存）、模型权重与生成参数；在原版 main 路径重跑串行 fast/deep 作为48GB基线与行为基线，记录模型加载/总耗时/每小时图片/输入输出token/prefill/decode/速度/峰值显存/GPU利用率/单图延迟；与32GB串行结果对比，拆出GPU变化与并发优化收益。
3. **动态批量调度优化**：阅读并改造 `mllm/inference_runtime.py` 的 `SharedBackend`、`_select_batch`、`_batch_fits`、`_execute_batch`、显存估算。取消32GB固定 `deep && batch>1 && max_input>20000 -> False` 硬限制（仅保留为32GB legacy profile），48GB 采用动态 profile：按实际显存容量/可用显存、批次最长输入、padding、KV Cache（含padding位置）、视觉编码、prefill激活、生成预算、安全余量与批量大小判定；长上下文显存允许时可并行；优先将输入长度/生成长度（max_new_tokens/阶段）接近的请求组合，减少padding与长短请求互相等待；保留显存不足缩批、拆单请求、OOM恢复；32GB auto 仍使用 §14.156稳定legacy配置。记录每批实际 batch size、请求输入长度、padding、拒绝/延迟合批原因（memory/length/max_batch 等）、显存估算与实测峰值差距。
4. **进一步执行优化**：评估/实现低风险优化：多会话共享一份权重（已有）；图像预处理缓存（按图像指纹/mtime/size，不改变像素内容）与视觉编码/历史前缀重复收益评估；前缀/系统提示缓存可行性评估与实测重复前缀/理论prefill收益；CPU预处理、请求队列与GPU生成调度改进（如活跃会话感知减少尾部无效batch等待）；减少不必要显存释放/重复初始化（release none/按需）；评估48GB专家模型常驻/复用与等待时间；缓存不得复用其他会话的裁决/生成文本/调查动作。
5. **12图并发实验**：顺序完成 A 48GB串行基线；B 并发2；C 并发4；D 显存/合批允许时并发6/8；fast/deep分别测试；缓存口径先做；随后各模式选最合适并发做12图真实专家在线对照（`--real-experts`空cache/禁PROBE缓存），记录PROBE/TruFor/PIM与MLLM并发时峰值显存、专家等待时间与整体吞吐；若更高并发无明显收益或显存余量不足则停止探索。
6. **性能与行为对照**：汇总总耗时/单图均值/P50/P95/图每小时/相对48GB串行加速、相对32GB串行与32GB优化提升；平均batch size/分布/限制合批原因；GPU util/峰值显存/prefill/decode/总生成token；实际专家调用次数/模型轮次/重试/截断/OOM/失败；总体/局部正确、both、局部检出、误报、弃权/定位IoU。行为差异拆分为总体标签、局部标签、定位框、专家调用顺序/次数、首次生成文本分歧（不把调用/定位变化统一称标签变化）；改判样本区分错误→正确、正确→错误、仅弃权变化；区分真正加速与少调用/少token导致的耗时下降。
7. **可重复性验证**：选快判/深判性能最佳配置同12图各再跑一次，检查总体/局部标签一致性、请求合批顺序对生成稳定性影响、跨会话图像/证据/历史/缓存串用、单样本与批量输入语义/视觉内容一致性；保持 BF16/greedy/non-thinking/预算/分辨率/阈值/FIRST LOOK/LAST CHECK。
8. **交付与停止条件**：输出32GB与48GB完整对照表，分别推荐快判批量配置、深判批量配置、真实专家在线配置、单图交互式配置；基于实测吞吐估算200/1000图七组完整评测与纯Qwen无工具对照成本（区分实测/估算）；说明是否达到2–4x目标、是否值得继续尝试vLLM/连续批处理/其他后端、是否可进入60图行为回归；更新 plan §14.157、KNOWN_ISSUES.md、claude_operation_log.md；保存代码、运行配置、性能日志、逐图对照、原始结果与报告；全量 pytest；提交并推送当前分支；完成48GB优化/12图对照后停止等待复核，遇不可由现有回退处理的错误报告具体原因与已完成进度。

### §14.157 实施与结果（2026-12-20，分支 `codex/inference-acceleration`，未合 main）

1. **环境与固定口径**：新 GPU 为 `NVIDIA GeForce RTX 4090`，nvidia-smi 49140 MiB、torch 属性 48510.1 MiB、compute capability 8.9、SM 128、L2 75497472 bytes；CUDA 12.4、PyTorch 2.5.1+cu124、Transformers 5.14.0、Python 3.12.3、cuDNN 90100、flash_attn/vllm 未安装，cgroup limit 77309411328。沿用 §14.156 完全相同的 `samples_12.json`（12图）、Qwen3-VL-8B-Instruct `0c351dd0`、BF16/greedy/non-thinking、fast max_new_tokens 1024 / deep 调查 2048 / 独立 synthesis 1024、JPEG-q95 图像与专家缓存口径（TruFor/PIM baseline60 cache + §14.156 真实 PROBE 落盘 cache；真实在线使用空 cache 且 `--real-experts`）；未改提示词、专家权重/阈值、FIRST LOOK/LAST CHECK、调查/裁决/独立 synthesis 策略，未量化/未训练/未做60/200/1000图正式评测/未合 main。
2. **实现（相对 §14.156）**：`mllm/inference_runtime.py` 新增 `memory_profile=auto|legacy32|dynamic48`（auto 按总显存≥40GiB选 dynamic48，否则 legacy32 保持 §14.156 稳定配置）；dynamic48 取消 `deep && batch>1 && max(input)>20000` 固定硬拒绝，新增 `_memory_budget`/`_estimate_batch_memory`（含padding的 KV `B*(max_len+max_new_tokens)*kv_bytes` + prefill激活 `B*max_len*0.14MB` + vision估计 + decode激活 + 固定开销，按 free+reserved-allocated 可用显存扣 `max(2GiB,4%总显存)+expert_reserve` 与1.05安全系数判定）、`_select_batch_ex`（同 max_new_tokens 按输入长度排序、`max/min<=length_similarity_ratio=2.0` 聚簇并优先最大可容纳相似簇，记录候选尝试、拒绝/延迟原因 `memory_limit/length_spread/max_batch/...`）、`_batch_fits` 动态分支、每批 `perf_selection_14157/1` 与扩展 `perf_batch_14156/1`、逐调用 `input_hashes`/图像指纹、活跃会话感知等待、`SessionExpertProxy` 的 `wait_s/total_wall_s`、`--preprocess-cache`（按 path+mtime_ns+size 缓存 `processor._process_images` 单图结果并顺序拼接）；`scripts/run_perf_14156.py` 增加新 CLI 参数；`scripts/verify_preprocess_cache_14157.py` 验证 bit-exact（`all_equal=true`）；`scripts/analyze_accel_14157.py`/`analyze_accel_14157_report.py` 生成汇总/逐图/行为/准确率/输入一致性/重复验证与报告；`tests/test_inference_runtime_14156.py` 新增3项CPU测试（共8项）。
3. **48GB 原版串行基线与32GB对比**：fast 294.0s（加载12.20s，单图均值23.27s、P50 15.63s/P95 47.54s，147.0图/h，输入364837/输出8700 tokens，decode 36.41 tok/s，TTFT 0.737s，vision 4.31s，processor 3.99s，峰值调用显存23.34GB，GPU util 89.0%，重试5/截断1/失败0）；deep 916.3s（加载8.83s，75.30s/图、P50 74.22/P95 105.06，47.1图/h，输入1091515/输出24520 tokens，decode 31.43 tok/s，TTFT 1.340s，vision 15.43s，processor 12.01s，synthesis 93.0s，峰值27.58GB，util 93.5%，重试1/失败0）。相对32GB串行基线（fast 424.6s/deep 1680.7s）：墙钟 fast 1.444x、deep 1.834x，decode fast 1.645x、deep 1.503x；但GPU数值路径变化使raw输出0/12一致，fast总体标签变化2/12、deep总体1/12、局部6/12、bbox2/12、专家顺序7/12、次数7/12、轮次7/12，deep输出token 24520 vs 32GB 30338（-19%）；故所有48GB优化与行为对照统一以48GB同GPU串行基线为准，32GB仅作跨GPU参考。
4. **动态批量与显存/拒绝原因实测**：全部有效运行0 OOM/0失败、仅少量格式重试/截断。fast/deep 优化运行的显存估算均保守（均值误差约 -1.79~-3.21GB，即高估；每批明细在 `batch_details.json`）。fast c6 平均batch 3.00（分布1:5/3:2/4:1/5:3/6:1，padding比例0.113，延迟合批原因仅 length_spread 2，缩批2次，峰值36.77GB）；deep c4 平均batch 1.94（1:15/2:10/3:9/4:2，padding比例0.088，延迟 length_spread 9，缩批9次，峰值39.22GB）；deep c6 平均batch 2.44，延迟含 memory_limit 6 + length_spread 4、候选尝试 memory_limit 7、缩批8次、峰值41.32GB；真实在线 deep c4 延迟 memory_limit 7 + length_spread 6、尝试 memory_limit 10，峰值38.77GB。长上下文在显存允许时可合批，不再统一退单样本。
5. **12图并发性能（相对48GB串行基线，缓存命中口径）**：fast c2 195.6s/1.50x（decode 43.31 tok/s=1.19x，token/基线0.752，峰值24.23GB）、c4 176.6s/1.66x（decode 50.53=1.39x，token0.746，峰值29.96GB）、**c6 167.7s/1.75x（decode 57.70=1.58x，token0.783，峰值36.77GB，257.6图/h）**、c8 167.9s/1.75x（decode 59.36=1.63x，token0.800，峰值39.88GB）与c6持平；deep c2 984.5s/0.93x（decode 35.90=1.14x但token +22%，峰值32.63GB）、**c4 828.3s/1.11x（decode 35.24=1.12x，token 24417≈基线24520，峰值39.22GB，52.2图/h）**、c6 1136.8s/0.81x（decode 35.11=1.12x但token +40%、峰值41.32GB、memory_limit缩批）。相对32GB串行总墙钟（GPU换卡+48GB优化合并）：fast 2.53x、deep 2.03x；相对32GB优化最佳配置：fast 1.51x（253.1→167.7s）、deep 1.62x（1341.2→828.3s）。因 fast c8 较 c6 无明显收益/显存余量小、deep c8 继续无收益且显存风险高，按用户停止条件未继续 deep c8（探索日志归档 `stopped_runs/deep_c8_stopped/`）。
6. **真实专家在线（PROBE/TruFor/PIM与MLLM并发，空cache、无缓存命中）**：fast c6 217.6s（相对48基线1.35x，峰值37.29GB，GPU util85.8%，专家执行53.61s、等锁112.68s、总wall166.28s；PROBE 11次执行24.57s/等锁103.37s、TruFor 2次20.16s/等锁9.30s、PIM 1次8.88s；0失败），较缓存fast c6 167.7s增加49.89s；deep c4 1048.8s（相对48基线0.87x、慢于串行，峰值38.77GB，util92.8%，专家执行128.44s、等锁123.98s、总wall252.42s；PROBE 10次24.50s/等锁58.86s、TruFor 12次100.53s/等锁65.12s、PIM 3次3.41s；0失败），较缓存deep c4 828.3s增加220.47s。48GB 专家模型可跨会话共享常驻复用，但共享锁串行化与4GB expert_reserve 对高并发在线吞吐影响显著。48GB 独立 fresh 专家测量（串行12图）：PROBE 首调含加载24.76s、其余均值0.195s、峰值2.68GB；TruFor 均值5.79s（全局首调5.35s）、峰值0.009GB；PIM 首调含加载2.86s（加载2.12s）、其余均值0.198s、峰值1.13GB；三专家去首调合计约6.22s/图。
7. **行为、准确率与定位（相对48GB串行基线，分类拆分）**：
   - fast c6：任意行为字段变化3/12（总体标签0、局部标签N/A、bbox N/A、专家顺序1、专家次数1、轮次3、首工具0），raw完全一致1/12；仅3样本（3aac轮次变化、51724专家顺序/次数/轮次、eb016编辑轮次）；总体正确10/12与基线一致（弃权2/12），局部指标N/A；无总体改判。
   - deep c4：任意行为字段变化7/12（总体标签1、局部标签3、bbox2、专家顺序3、专家次数2、轮次7、首工具1），raw完全一致0/12；总体正确11→10/12、局部正确9→7/12、局部检出TP 4/4（不变）、局部误报FP 0→1/8、总体弃权1/12（不变）、局部弃权3→4/12、bbox IoU 0.618→0.476、mask IoU 0.494→0.366、bbox命中率1.00→0.75。改判：总体改判 mnw 0824 Real→Fake（correct_to_error）；局部 SD15 Not tampered→Uncertain（correct_to_abstain）、0824 Uncertain→Tampered（abstain_to_error）、Adobe Not tampered→Uncertain（correct_to_abstain）。
   - 其他运行改判与首次文本分歧逐样本记录见 `analysis/report.md` §5.2 与 `per_image_comparison.json/csv`；未将调用/定位/轮次变化混称为标签变化。
8. **可重复性与输入语义一致性**：fast c6 重跑167.34s（原167.73s，-0.2%），batch分组变化0/12、行为字段变化0/12、raw 12/12完全一致、配对调用输入hash36/36、首调prompt/pixel hash12/12一致；deep c4 重跑896.07s（原828.34s，+8.2%），batch分组变化7/12、配对输入hash仅49/64一致、行为字段变化4/12（总体标签0、局部标签2、bbox2、顺序1、次数1、轮次4；原始文本一致5/12），改判：eb026原始 Uncertain→Tampered（abstain_to_error）、eb026编辑 Tampered→Uncertain（correct_to_abstain），另有2样本仅轮次/文本差异；说明深判批量结果受合批顺序/时序影响不稳定。所有优化run相对单样本基线的首调 prompt_sha/input_tokens/image_tokens 均12/12一致、pixel hash存在且唯一12/12、跨样本pixel碰撞0、图像路径不符0、同prompt非首调token不一致0；预处理缓存验证bit-exact。跨不同并发run的input_ids/mm_token_type_ids哈希因batch padding长度不同而不同，属预期。
9. **成本估算（估算，非新跑实测）与建议**：按48GB实测基线/最佳配置外推，200图七组(A–G) 689.4min（基线外推）/599.4min（优化外推），固定双131.4/118.8、固定三208.7/188.7、快判77.6/44.2、深判251.0/226.9、纯MLLM快19.0/10.8、纯MLLM深24.5/22.2；1000图七组3447.0/2997.1min，纯MLLM快95.0/54.2、纯MLLM深122.6/110.9（固定双/三按§14.142历史值×48GB/历史深判比0.682估算；三专家取48GB fresh 6.22s/图；纯MLLM未实测，按首调调查调用均值/整体加速估算）。推荐：快判批量 `optimized_fast_c6`（auto、length_similarity_ratio2.0、window500ms、memory-safe、image-cache、preprocess-cache、release none）；深判批量 `optimized_deep_c4`（同动态配置）；真实在线 fast c6/deep c4 + `--real-experts --expert-reserve-gb 4.0` + 独立空 cache；单图交互式用原版 `--runtime baseline --release-mode per_sample`（48GB基线，行为参考），批处理代码单流未单独实测。相对48GB同GPU串行基线优化增益 fast 1.75x/deep 1.11x，未达2–4x目标；若以相对32GB串行总墙钟计 fast2.53x/deep2.03x（含GPU换卡，且存在行为/token变化）。瓶颈主要为decode权重/带宽、HF逐行attention与小GEMM核、padding与排队、深判显存安全缩批、批量行为漂移；若需更高稳定吞吐值得继续尝试vLLM/连续批处理/paged KV/prefix caching（需独立兼容环境并验证Qwen3-VL），采用任何批量配置于正式准确率前必须先完成完整60图行为回归。
10. **错误/停止与交付验证**：无运行失败/OOM；deep c8 探索因 deep c6 已慢于 c4、峰值显存41.32GB且 memory_limit 拒绝增多按停止条件主动停止并归档部分日志（无完整records）。交付目录 `sft_data/inference_acceleration_14157_20261220/{README.md,samples_12.json,baseline48/,optimized/,repro/,stopped_runs/,expert_measurements/,analysis/}`；已清理不提交的大缓存 `online_real_cache/` 与 `expert_measurements/fresh_cache/`。全量 pytest 结果与提交/推送见 `claude_operation_log.md` §14.157 与 KNOWN_ISSUES §W。

## §14.158 48GB RTX 4090 快判原始串行与并发6完整60图对照（设计计划，2026-12-20，分支 `codex/inference-acceleration`，未合 main）

1. **范围与固定口径**：在当前 `codex/inference-acceleration`（§14.157 提交 `7244d93a` 之后）使用 48GB RTX 4090，对快判原始串行（A，当前正式 main 路径）与 §14.157 优化的 `optimized_fast_c6`（B）做完整60图对照。保持现有鉴伪策略、快判提示词、专家池/权重/阈值、控制器、各功能开关、BF16/greedy/non-thinking、max_new_tokens=1024、JPEG-q95 输入、样本顺序与专家证据缓存不变；不改加速实现，不启动深判并发、新200图评测、vLLM适配、SFT或合 main。复用 §14.133 快判固定60图清单（`sft_data/fast_anonymous_14133_20261214/samples_batch{1,2}.json`，与 `deep_base_14127_20261212/samples_60.json` 为同一60样本集合，保留快判正式历史 batch1/batch2 顺序），复制到独立实验目录并校验路径/JPEG-q95 存在与 sha256。
2. **实验目录与配置**：新建 `sft_data/inference_acceleration_14158_20261220/`，保存 `run_config.json`、`samples_60.json`、`samples_batch{1,2}.json`、`expert_cache/`、`A_serial/batch{1,2}/`、`B_c6/batch{1,2}/`、`logs/`、`analysis/`。A 组：`--runtime baseline --release-mode per_sample --mode fast`；B 组：`--runtime shared_batch --mode fast --concurrency 6 --max-batch 6 --memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`。两组同一48GB GPU、同一模型权重/提示/控制器/功能开关（fast: FIRST LOOK=false, LAST CHECK=false, candidate_exclusion=false, PROBE/TruFor/PIM, max_new_tokens=1024）。模型推理和自主调用分别独立运行，不共享会话/生成结果。
3. **专家测量缓存补齐与一致性**：A/B 共用同一专家缓存：TruFor/PIM 复用并校验 baseline60 cache 覆盖60图（只读、需全部命中）；PROBE 对60图用真实 PROBE 权重提前补齐完整 `probe_cache.json`（可按现有失败/缺失检测，记录来源、计数、分数、生成时间与环境），并在运行前确认 60/60 命中。两组均使用相同 `--cache-dir` 与 `--probe-cache`；分析时核对同一样本同一专家在 A/B 中返回的证据分数一致。
4. **运行安排**：严格按 A1 → A2 → B1 → B2（每批30张）顺序执行，每批独立进程记录日志、records/traces/perf_calls/gpu_samples/run_meta；每批结束由汇总脚本生成阶段统计（成功率、耗时/吞吐、标签/调用/轮次与性能概要）并落盘/打印，正常则自动继续下一批；遇到 OOM、推理失败或运行异常立即停止并报告原因与已完成进度。预计 A 两批约20-25分钟、B 两批约12-16分钟，按实际GPU运行。
5. **效果指标（弃权计入总分母并单列）**：总体正确率（correct/60）、Balanced Accuracy（TPR=TP/全部Fake真值、TNR=TN/全部Real真值，弃权/失败留分母）、Precision=TP/(TP+FP)、Recall=TP/全部Fake真值、F1；真图误报（Real→Fake）、假图漏检（Fake→Real）、总体弃权（Uncertain/None）；五数据集（GenImage/MNW/AutoSplice/Columbia/EditBench）分别正确率；四类表现（真实未编辑 class=authentic；整图生成 whole_image_generation=AI-generated 且 local=Not tampered；真实底图篡改 whole=Real 且 local=Tampered；生成底图篡改 whole=AI-generated 且 local=Tampered）的正确/误报/漏检/弃权。调用指标：PROBE/TruFor/PIM 实际调用次数、首调分布（first_tool）、平均调用次数、单专家结案比例（仅调用1个专家）；模型轮次、格式重试、截断、预算耗尽（halting_reason=budget_exhausted等）及推理失败次数。
6. **逐图与改判归因**：逐图比较 A/B 最终标签、局部标签、专家调用顺序、调用次数、模型轮次、首次 raw 文本分歧；对所有总体改判样本，结合实际 trace 对话与证据链分析首次分歧（首次分歧模型调用/turn/attempt/字符偏移、前后文、首轮工具/证据分数/调用顺序差异及最终结案原因），分别统计改对（错→对）、改错（对→错）、转为弃权（对/错→Uncertain）、解除弃权（Uncertain→对/错）；同时记录未改标签但调用路径/轮次变化的样本。
7. **性能指标**：两组总墙钟、吞吐（图/小时）、平均单图摊销（墙钟/60）、单会话延迟均值/P50/P95、输入/输出 token 总量、decode tokens/s（生成总token/decode窗口）、GPU利用率、峰值显存；B组额外统计实际 batch size 分布、padding、排队/等待时间、显存限制缩批/拒绝原因、峰值显存估算误差。区分整体吞吐提升与单会话延迟变化，并量化输出 token 数变化、调用路径/轮次变化、decode吞吐与并发调度对加速比的贡献。
8. **交付与停止条件**：保存运行配置、两组完整结果/traces/logs/性能日志、逐图对照 CSV/JSON、分析 summary JSON 与报告（含是否保留准确率/稳定性、是否值得用于后续200/1000图、按实测估算200/1000图快判时间、后续运行配置建议）；更新 plan.md §14.158、KNOWN_ISSUES.md、claude_operation_log.md；新增/修改分析脚本与测试；全量 pytest；提交并推送当前分支；完成后等待用户确认是否合并 main。遇不可由现有回退机制处理的运行错误先报告具体原因与已完成进度。

### §14.158 实施与结果（2026-12-20，分支 `codex/inference-acceleration`，未合 main）

1. **样本、配置与一致性**：复制 §14.133 快判固定60图清单到独立目录 `sft_data/inference_acceleration_14158_20261220/`（`samples_60.json` sha256 `654ceec0924cfcc5…`、batch1 `6fb7bf683057b8a3…`、batch2 `7cc34b30d917a027…`，与 §14.133 原文件字节一致，保留 batch1/batch2 各30张顺序；与 `deep_base_14127_20261212/samples_60.json` 为同一60样本集合但不同顺序，本轮采用快判正式历史顺序）。五数据集各12图，真值 Fake36/Real24；四类真实未编辑24、整图生成18、真实底图篡改12、生成底图篡改6。模型 Qwen3-VL-8B-Instruct `0c351dd0`、BF16、greedy/temperature0、non-thinking、max_new_tokens=1024、PROBE/TruFor/PIM、fast 开关 FIRST LOOK=false/fast_first_look=false/fast_real_guard=false/LAST CHECK=false/candidate_exclusion=false；实测系统提示 27754 chars/sha16 `7d4bfa117fab7a84` 与正式main快判一致（`prompt_identity.matches_formal_fast_prompt=true`）。保持现有鉴伪策略、提示词、专家阈值、控制器与加速实现不变。
2. **共享专家缓存补齐**：`scripts/prepare_experts_14158.py` 运行前校验 TruFor/PIM baseline60 cache 60/60 命中（缺失0）；对60图真实运行 PROBE（当前48GB GPU，首调含加载34.20s、去首调均值0.157s、峰值显存2.92GB）生成完整 `expert_cache/probe_cache.json`（60条，sha256 `b539b2a223e695a6…`），与 §14.157 12图重叠分数最大差0.0。A/B 均使用同一 `--cache-dir` 和 `--probe-cache`；分析核对60/60首调prompt一致，59个有共同工具的样本同工具证据分数/support全部一致（84个证据token），1个样本`columbia__canonxt_kodakdcs330_sub_11__edited` A仅TruFor/B仅PIM无共同工具（非缓存不一致；标签均正确Fake）；运行后 PROBE/TruFor cached标志均100%为true，PIM虽因实现仅在缓存未命中时写timing而cached标志false，但全部调用耗时为毫秒级（A最大0.0110s/B最大0.0525s），确认无真实重新专家推理。
3. **顺序运行与阶段统计**：新增 `scripts/run_14158_batches.py` 严格按 A1→A2→B1→B2 顺序执行（每批30张，独立进程加载模型，自动阶段统计后继续），四批均30/30成功、0 failures/0 OOM/0预算耗尽/0协议违规：A1 17:04:17–17:13:01 墙钟519.505s（24/30，弃权2，24/30正确=0.8000，decode35.99，峰值22.12GB）；A2 17:13:01–17:24:46 墙钟699.226s（27/30，弃权1，0.9000，decode35.82，峰值24.07GB）；B1 17:24:46–17:31:13 墙钟381.673s（27/30，弃权0，0.9000，decode58.93，峰值36.19GB，23 batches/queue wait 530.88s/子集缩批3）；B2 17:31:13–17:39:01 墙钟462.158s（26/30，弃权2，0.8667，decode55.35，峰值35.84GB，26 batches/queue wait 636.18s/子集缩批4）。每批阶段统计保存于 `analysis/phase_{A1,A2,B1,B2}_stats.{json,md}` 与 `phase_stats.json`/logs。
4. **总体效果（弃权计入总分母并单列）**：A 正确51/60（Accuracy0.8500、BA0.8264、Precision0.8947、Recall0.9444、F1 0.9189；真图FP4/24、假图漏检Fake→Real 2/36、假图弃权0、总体弃权3/60、错误6）；B 正确53/60（0.8833、BA0.8750、Precision0.9167、Recall0.9167、F1 0.9167；真图FP3/24、假图漏检2/36、假图弃权1、总体弃权2/60、错误5）。口径：Recall=TP/36全部Fake；TNR=Real预测Real/24全部Real（弃权/失败留分母）；BA=(TPR+TNR)/2；Precision=TP/(TP+FP)；A TP34/FP4/FN2，B TP33/FP3/FN3（FN含假图弃权1）。A/B差：正确+2、BA+0.0486、FP-1、总体弃权-1、错误-1。
5. **分数据集与四类**：五数据集正确率 A→B：GenImage 10/12→12/12、MNW 10/12→11/12、AutoSplice 8/12→9/12、Columbia 11/12→10/12、EditBench 12/12→11/12。四类 A→B：真实未编辑 17/24→20/24（FP4→3，弃权3→1）；整图生成 18/18→17/18（B新增1例Uncertain，无Fake漏检Real）；真实底图篡改 10/12→10/12（漏检2不变）；生成底图篡改 6/6→6/6。
6. **调用/轮次指标**：A PROBE55/TruFor26/PIM12（总93，均值1.55/图）；B PROBE55/TruFor25/PIM9（总89，均值1.483/图）。首调分布(P/T/M) A 55/2/3、B 55/1/4；单专家结案均为36/60=60.0%。模型轮次 A180（均值3.00/P50 2/P95 5）、B179（2.983/3/5）；模型调用尝试194 vs 193；格式重试14 vs14（样本13 vs14）；截断1 vs1；预算耗尽0 vs0；推理失败0 vs0；halting_reason全 `model_concluded`；A调用序列 probe31/probe→trufor15/probe→trufor→pim9/pim3/trufor2，B probe31/probe→trufor19/probe→trufor→pim5/pim4/trufor1。
7. **总体改判与第一次分歧（逐案见 `analysis/causal_review.md` 与 `changed_cases/`）**：总体改判6/60：改对（错误→正确）1、改错（正确→错误）0、转为弃权（正确→Uncertain）2、解除弃权（Uncertain→正确）3；无Uncertain→错误。逐案：①`genimage__Real__eb70b946…` Real Fake→Real（改对，error_to_correct）：首调probe相同，首次raw分歧在call#1 turn2 char171（同prompt）但均先Real并触发复核调用TruFor；同一TruFor0.634047/热区可靠性0.858证据下A解释为局部篡改→Fake、B解释为自然背景无具体编辑证据→Real；②`mnw__Real__DIV2K_valid_HR__0879…` Real Uncertain→Real（解除弃权）：首次raw分歧call#0 char66（均call_probe），call#1 A以局部未测直接Uncertain结束（仅probe），B先Real经复核调用TruFor0.018266低分维持Real；③`autosplice__51724__authentic` Real Uncertain→Real（解除弃权）：首次raw分歧call#1 char56，首个动作分歧call#1 A调TruFor、B直接Real（复核后补TruFor含1次27字符格式重试仍Real），A再调PIM后Uncertain；④`genimage__Real__3aac7d1b…` Real Uncertain→Real（解除弃权）：首次raw分歧call#0 char66（均call_probe），call#1 A输出截断于1024 token（invalid）重试Uncertain、B正常Real；A弃权触发结案前检查+格式重试后调TruFor/PIM仍Uncertain，B复核TruFor0.486399后维持Real；⑤`columbia__canonxt_kodakdcs330_sub_11__authentic` Real Real→Uncertain（转为弃权）：首调raw分歧call#0 char263（“痕迹/迹象”均call_probe），call#1 A输出Real（复核补测TruFor0.086211+PIM仍Real）、B直接Uncertain且未调局部工具；⑥`eb_gen_016_letter_style_real__original` Fake Fake→Uncertain（转为弃权）：首次raw分歧call#0 char58（均call_probe），call#1 A先Real经复核补测、B直接调TruFor，两端最终同得probe0.335024+TruFor0.382195+PIM三证据；A把水印区域/局部重叠解释为支持AI生成→Fake，B认为未达强阈值无具体反证→Uncertain。行为字段分开统计：任意行为字段变化22/60（总体标签6、专家顺序12、专家次数11、模型轮次19、首工具1）。
8. **性能对照**：A 总墙钟1218.731s（模型加载合计16.995s、稳态1201.736s），吞吐177.23图/h，平均单图摊销20.312s，单会话均值/P50/P95=19.811/14.246/35.450s，输入1726511/输出36305 tokens，decode35.893 tok/s，prefill约12821.3 tok/s，TTFT均值0.6941s，GPU util91.24%，峰值调用显存24.075GB（GPU mem max24375.1MB）；B 总墙钟843.831s（加载17.112s、稳态826.719s），吞吐255.97图/h，摊销14.064s/图，单会话均值/P50/P95=78.960/62.953/164.003s，输入1713944/输出35679 tokens，decode56.930 tok/s，prefill约9677.0 tok/s，TTFT均值3.9281s，GPU util93.83%，峰值调用显存36.186GB（GPU mem max36779.1MB）。B/A：墙钟加速1.444x（去加载1.454x），吞吐1.444x，decode吞吐1.586x，输出token比0.983、输入token比0.993，单会话均值延迟3.986x（P50 4.419x/P95 4.626x）；加速精确分解 = decode吞吐比1.586 × 输出token比倒数1.017 × decode时间占比B/A 0.895（A decode窗口1011.47s占wall0.830、B626.71s占0.743；非decode总开销A207.3s vs B217.1s）；调用路径变化很小（专家调用93→89、轮次180→179、尝试194→193、重试14→14、截断1→1），吞吐提升主要来自批内并行decode，非单会话延迟下降。
9. **B 批量调度/排队/缩批**：49个batch执行事件，batch size分布 `{1:6,2:6,3:3,4:13,5:12,6:9}`，平均3.939请求/batch，padding比例均值0.1245、padding tokens均值/最大5975.5/19307；queue_wait合计1167.057s、均值6.0469s、P50 0.3817s/P95 21.7387s/最大38.075s；selection_reasons `{batch_fit:43, single_pending:6}`；显存限制导致的缩批/候选失败/单回退/错误均为0（memory_limit延迟0、attempt_rejections空、single_fallbacks0、backend_errors0、OOM0）；7次subset<pending缩批全部来自相似长度聚簇（length_spread延迟10次，非显存不足）。显存估算49批均值14.372GB vs 实测增量均值11.237GB（均值误差-3.134GB即高估，平均绝对误差3.134GB，最大绝对误差4.385GB）。preprocess cache hits/misses=44/149。
10. **结论与后续配置**：B总体准确率未下降且略升（51→53、BA .8264→.875、FP4→3、假图漏检2→2、无correct→error；1改对+3解除弃权 vs 2转为弃权），但逐图行为非完全一致（6/60总体改判、22/60路径/轮次变化），不能视为与A逐图等价；B存1例假图弃权（eb016 original）与2例转为弃权。性能上B在保持输出token基本不变（-1.7%）下取得1.444x墙钟/吞吐提升，峰值显存36.2GB（<48GB）、0失败0 OOM，单会话延迟因排队/批量收集增至约4x。建议：后续新200/1000图快判若以吞吐为目标可采用B固定并发6配置（同一配置整组复用、保存逐图对照并注意行为漂移）；若要求与正式main串行逐图严格可比/可复现则使用A原始串行；深判继续原始串行。按本轮速度线性估算（估算非实测）：200图 A 67.7min/B 46.9min（去加载66.8/45.9min）；1000图 A 338.5min/B 234.4min（去加载333.8/229.6min）。
11. **错误、交付与验证**：无运行失败/OOM/预算耗尽，仅1次截断（两侧各1）及格式重试各14；未发生需回退报告的错误。交付目录 `sft_data/inference_acceleration_14158_20261220/`（`run_config.json`、`samples_60.json`、`samples_batch1/2.json`、`expert_cache/`、`A_serial/batch1/2/`、`B_c6/batch1/2/`、`logs/`、`analysis/{summary.json,report.md,per_image.csv/json,changed_cases.json,changed_cases/,causal_review.md,changed_behavior_samples.json,phase_*_stats.*}`、`README.md`）。新增脚本 `scripts/prepare_experts_14158.py`、`scripts/run_14158_batches.py`、`scripts/analyze_accel_14158.py`、`scripts/analyze_accel_14158_report.py` 与 CPU 测试 `tests/test_analyze_accel_14158.py`（6 passed）；专项测试 `tests/test_analyze_accel_14158.py` 6 passed；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 67.52s**（退出码0）。提交并推送当前分支后停止等待确认是否合并 main。

## §14.159 推理加速合入 main 与正式运行配置（设计计划，2026-12-20，分支 `codex/inference-acceleration` → `main`）

1. **目标与边界**：将 `codex/inference-acceleration` 分支完整合入最新 `main`，正式保留 §14.156–§14.158 的推理加速实现、脚本、测试与实验成果；保持快判/深判鉴伪策略、提示词、专家池、阈值、控制器、功能开关与独立 synthesis 流程不变；未改深判策略、未做历史深判策略迁移、未启动新200图评测或SFT。
2. **正式运行配置**：
   - 默认运行/单图交互：`runtime=baseline`、`release-mode=per_sample`（原有不传加速参数命令默认串行不变）。
   - 快判批量评测：`runtime=shared_batch`、`concurrency=6`、`max_batch=6`、`memory_profile=auto`、`length_similarity_ratio=2.0`、`batch_window_ms=500`、`memory_safe=true`、`image_cache=true`、`preprocess_cache=true`、`release_mode=none`。
   - 深判：保持现有正式 main 原始串行运行方式；保留已有 shared_batch 并发实验能力，暂不作为正式评测配置。
3. **命名配置/启动入口**：新增轻量 `mllm/runtime_profiles.py` 定义 `default_serial` 与 `fast_batch_c6` 命名配置及校验/应用 helper；在 `scripts/run_perf_14156.py` 增加可选 `--profile {default_serial,fast_batch_c6}`（不传时保持原默认串行行为与既有参数完全兼容；profile 与冲突 mode 报错；run_meta 记录 profile）；新增 `scripts/run_fast_batch_c6.py` 命名启动入口（接收 samples/out 及缓存参数，固定 `fast_batch_c6` profile，支持 `--dry-run` 便于复核；后续200/1000图可直接复用）。补充 CPU 单元测试 `tests/test_runtime_profiles_14159.py` 验证默认串行、快判并发6 profile参数、冲突校验与启动命令构造。
4. **文档与问题清单**：更新 `plan.md` §14.159（正式配置、启动示例、§14.158 60图结果：串行51/60、并发6 53/60、1218.7→843.8s/1.444x、177.2→256.0图/h、真图FP4→3、弃权3→2、6/60最终标签变化、22/60调用路径或轮次变化）；更新 `KNOWN_ISSUES.md` 新增本节问题（批处理数值差异不完全等价、并发吞吐提升但单会话延迟增加、深判并发收益有限且局部检出/定位/误报退化后续单独优化、PIM缓存命中标志记录不完整、后续Prefix Cache/连续批处理/vLLM研究），保留原有完整清单；更新 `claude_operation_log.md`。
5. **验证与合并**：验证默认串行配置与快判并发6入口/参数正确，运行相关回归测试与全量 pytest；复用已有60图实验结果不重跑模型；在分支提交并推送；获取最新 origin/main，切回主工作目录 main，`--no-ff` 合并 `codex/inference-acceleration`，提交/推送 `origin/main` 并校验远端一致；保留原实验分支；完成后停止。

### §14.159 实施与结果（2026-12-20，正式合入 `main`）

1. **正式运行配置（合入后生效）**：
   - **默认运行及单图交互（保持原默认）**：`runtime=baseline`、`release-mode=per_sample`。`python main.py --image ... --mllm qwen` 单图入口与 `scripts/run_perf_14156.py` 不传 `--profile`/加速参数时均保持原串行行为；默认配置同时定义在 `mllm/runtime_profiles.py::DEFAULT_SERIAL_PROFILE`。
   - **快判批量评测**：`runtime=shared_batch`、`concurrency=6`、`max_batch=6`、`memory_profile=auto`、`length_similarity_ratio=2.0`、`batch_window_ms=500`、`memory_safe=true`、`image_cache=true`、`preprocess_cache=true`、`release_mode=none`，定义在 `mllm/runtime_profiles.py::FAST_BATCH_C6_PROFILE`（命名 `fast_batch_c6`）。
   - **深判**：正式评测继续使用原始串行 `runtime=baseline`、`release-mode=per_sample`（即默认配置）；`shared_batch` 并发能力保留为实验 CLI 选项，暂不作为正式深判评测配置，不改变深判策略/提示词/专家阈值/控制器/功能开关/独立 synthesis。
2. **命名配置与启动入口实现**：
   - 新增 `mllm/runtime_profiles.py`：`PROFILES` 提供 `default_serial` 与 `fast_batch_c6`，`get_profile` 返回隔离副本，`apply_profile_to_namespace` 应用到 runner 参数；可选 `--profile` 参数不会改变无参数默认串行行为。
   - `scripts/run_perf_14156.py`：拆分 `build_arg_parser/resolve_profile_args/parse_args`，新增可选 `--profile {default_serial,fast_batch_c6}`；`--profile fast_batch_c6` 固定上述快判配置并设置 `mode=fast`；`--mode` 与 profile 冲突时报错；不传 profile 时 `--mode` 仍为必需且默认 `runtime=baseline`、`release-mode=per_sample`；`run_meta.json` 新增 `profile` 字段（默认 null）便于审计。
   - 新增 `scripts/run_fast_batch_c6.py`：快判批量评测命名启动入口，固定使用 `fast_batch_c6` profile；支持 `--samples/--out/--probe-cache/--cache-dir/--arm/--max-samples/--real-experts/--expert-reserve-gb/--dry-run`（dry-run 打印实际命令不启动 GPU）；后续200/1000图只需提供对应 samples 清单、输出目录及完整专家缓存路径。
   - 测试：新增 `tests/test_runtime_profiles_14159.py` 6项CPU测试（无 profile 默认串行、fast_batch_c6 字段精确匹配、default_serial 与 profile/mode 冲突、包装入口命令构造/透传、dry-run、未知 profile 拒绝）。
3. **启动示例**：
   - 默认串行（不传加速参数，等价原命令）：
     ```bash
     FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py \
       --samples <manifest.json> --out <out_dir> --mode fast
     # 显式默认配置：
     FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py \
       --samples <manifest.json> --out <out_dir> --mode fast \
       --runtime baseline --release-mode per_sample
     ```
   - 快判并发6（命名 profile，直接调用 runner）：
     ```bash
     FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py \
       --profile fast_batch_c6 --samples <manifest.json> --out <out_dir> \
       --probe-cache <complete_probe_cache.json> --cache-dir <baseline_expert_cache>
     ```
   - 快判并发6（命名启动入口）：
     ```bash
     FORENSIC_ALLOW_GPU=1 python scripts/run_fast_batch_c6.py \
       --samples <manifest.json> --out <out_dir> \
       --probe-cache <complete_probe_cache.json> --cache-dir <baseline_expert_cache>
     # 检查命令不加载模型：python scripts/run_fast_batch_c6.py ... --dry-run
     ```
   - 深判默认串行：
     ```bash
     FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py \
       --samples <manifest.json> --out <out_dir> --mode deep \
       --runtime baseline --release-mode per_sample
     ```
4. **§14.158 60图对照结果（正式配置依据，复用已有实验不重跑）**：
   - 原始串行 A 正确 **51/60**（Accuracy .8500、BA .8264、Precision .8947、Recall .9444、F1 .9189），并发6 B 正确 **53/60**（.8833、BA .8750、Precision .9167、Recall .9167、F1 .9167）。
   - 总墙钟 **1218.7s → 843.8s**，加速 **1.444×**；吞吐 **177.2 → 256.0 图/h**（平均单图摊销 20.31→14.06s；去加载稳态 1201.7→826.7s/1.454×）。
   - 真图误报 **4→3**，总体弃权 **3→2**（假图漏检2→2、错误6→5；4个改善=1改对+3解除弃权 vs 2个转为弃权）。
   - 最终标签变化 **6/60**（改对1、改错0、转为弃权2、解除弃权3），调用路径或轮次变化 **22/60**（专家顺序12、专家次数11、模型轮次19、首工具1）；行为非逐图等价，故保留默认串行并明确快判并发6仅作批量评测配置。
   - 性能侧：B/A decode吞吐1.586×、输出token比0.983、单会话延迟均值3.986×（P50 4.419×）、峰值显存24.08→36.19GB、0失败/0 OOM/0显存缩批；详见 `sft_data/inference_acceleration_14158_20261220/analysis/report.md`。
5. **已验证工程能力随分支合入**：共享模型权重与独立会话状态；动态组批、输入长度匹配、动态显存估算与安全缩批；图像读取与视觉预处理缓存；专家状态隔离、共享锁/等待计时与线程安全处理；性能统计、逐批选择/显存日志、逐图 records/traces、评测及分析/报告脚本；§14.156–§14.158 实验记录与对照结果全部保留。
6. **文档与验证**：新增 `mllm/runtime_profiles.py`、`scripts/run_fast_batch_c6.py`、`tests/test_runtime_profiles_14159.py`；修改 `scripts/run_perf_14156.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。验证：`python scripts/run_fast_batch_c6.py ... --dry-run` 输出命令含 `--profile fast_batch_c6` 且不加载 GPU；专项测试20 passed（`test_runtime_profiles_14159.py` 6 + 原 runtime/analyzer 14）；全量 `pytest -q` **1953 passed, 6 skipped, 2 warnings in 72.70s**（退出码0）。分支提交推送、合并 `main` 与远端推送验证记录见 `claude_operation_log.md` §14.159。

## §14.160 深判推理加速（设计计划，2026-12-20，分支 `codex/deep-inference-acceleration`，基于 main `c6a8d592`，不合 main）

1. **分支、边界与样本**：从最新 `origin/main`（`c6a8d592`，含 §14.156–§14.159）新建 `codex/deep-inference-acceleration`，保留 main 不变；沿用当前正式深判策略：Qwen3-VL-8B-Instruct `0c351dd0` 原始权重、BF16、greedy、non-thinking、调查 max_new_tokens=2048、独立 synthesis=1024、PROBE/TruFor/PIM 权重/阈值/工具协议、系统提示词、候选区域、证据分档、匿名路径、FIRST LOOK、LAST CHECK、结案规则、图像分辨率、视觉证据、轮次预算与独立 synthesis 全不变；不迁入 §14.145–§14.155 深判策略实验，不量化/不缩提示/不减图片或专家调用/不取消报告；复用 §14.157 原12张代表样本 `sft_data/inference_acceleration_14157_20261220/samples_12.json` 和共享专家缓存口径（TruFor/PIM baseline60 cache + §14.157 probe_cache）。
2. **瓶颈分析**：阅读 `mllm/qwen3_client.py`、`qwen_client.py`、`message_builder.py`、`inference_runtime.py`、`perf_profile.py`、`state_machine/controller.py`、独立 synthesis 与 `scripts/run_perf_14156.py` 及 §14.156–§14.158 数据；量化全量重算现状、相邻调用实际 token 前缀复用长度（系统提示/原图/历史对话/专家证据）、跨会话共享系统提示长度、原图与证据图视觉编码重复次数、prefill/decode/视觉编码/专家执行/调度等待/独立 synthesis 占比，区分文本重复比例、实际 KV 命中率与理论加速上限，先硬算瓶颈再定实现优先级。
3. **Prefix Cache / KV Cache**：在独立实验运行时实现同会话跨轮 KV Cache/Prefix 复用（仅新增后缀 prefill，校验 token ids、图像像素/网格、M-RoPE position ids 与前缀一致性；不复用其他会话的生成/裁决/状态，跨会话公共系统提示前缀收益单独评估）；记录实际命中/重算 token、命中率、KV 显存；构造 C 组（启用前缀缓存的单流 Transformers）测独立收益；确保输出/行为与串行可比并核对输入一致性。
4. **vLLM / 连续批处理**：确认磁盘/驱动/依赖空间；在隔离 venv（不改当前正式 conda/系统环境）调研并尝试支持 Qwen3-VL-8B-Instruct 的兼容 vLLM 版本（优先复用本地 HF 权重，Automatic Prefix Caching、Continuous Batching、PagedAttention/Paged KV、多模态输入缓存、Chunked Prefill）；保留现有 Qwen 客户端接口/控制器调用方式，做成独立可切换后端；若可开关 Prefix Cache，补同后端同并发缓存开关对照；若空间不足或需改正式核心依赖，先报告具体需求。
5. **连续批处理与动态调度**：多会话共享推理服务，专家等待/完成生成/下一轮时动态释放/补充请求；按48GB显存与真实上下文选择并发2/4/6、KV容量、最大序列与批量 token 预算；沿用专家状态隔离机制保证原图/证据/热图/历史/裁决独立；记录实际并发、队列等待、专家执行/等待。
6. **12图对照实验**：A组当前 main 原始 Transformers 串行（同GPU基线，可复用 §14.157 结果若代码/硬件/输入/缓存参数一致）；B组 §14.157 Transformers 并发4；C组前缀缓存单流 Transformers；D组 vLLM/可行后端连续批处理+Prefix Cache（及缓存开关对照）。新后端先用一长多专家对话样本与一短对话样本验证，再完成12图；对收益最好新配置补一次真实在线专家12图（空专家cache）观察专家常驻显存与服务共存性能。
7. **指标与逐图对照**：性能：总墙钟/图每小时/平均单图摊销、单会话均值/P50/P95、输入输出 token、prefill/decode 吞吐、TTFT、prefix cache 命中率/复用/重算 token、视觉编码次数与耗时、GPU利用率/峰值显存/KV占用、实际并发/队列等待/专家执行/独立synthesis耗时。效果：总体/局部正确、both、局部检出/误报/弃权/bbox IoU/mask IoU、专家首调分布/顺序/次数、模型轮次、格式重试/截断/预算耗尽/推理失败、synthesis完成率及一致性；逐图比较新后端 vs 原始串行，重点分析标签/定位/调用路径变化，核对首轮提示/实际 token/视觉输入/专家证据一致，区分数值差异、缓存复用错误与输入协议差异。
8. **交付与停止**：独立实验目录 `sft_data/inference_acceleration_14160_20261220/` 保存环境/命令/各组records/traces/perf/逐图对照/报告；更新 plan.md §14.160、KNOWN_ISSUES.md、claude_operation_log.md，明确回答瓶颈、Prefix Cache复用与独立收益、vLLM/连续批处理收益、最佳平衡配置、相对同卡串行真实加速、200/1000图深判时间估算、是否值得60图完整行为回归；提交推送实验分支，保留 main 不变；停在12图阶段等待确认，不启动60图/新200图/SFT。

### §14.160 实施与结果（2026-12-20，分支 `codex/deep-inference-acceleration`，基于 main `c6a8d592`，未合 main）

1. **环境与后端实现**：正式系统环境未改（Python3.12.3/torch2.5.1+cu124/transformers5.14.0）；在隔离 venv `/root/autodl-tmp/vllm_env_14160` 安装 vLLM 0.13.0（torch2.9.0+cu128/transformers4.57.6），复用本地快照模型 `0c351dd0`，`vllm serve` 使用本地目录并设 `--served-model-name qwen3-vl-8b`、BF16、`--generation-config vllm`、`--enable-prompt-tokens-details`、`--max-model-len 65536`（模型原生262144；40960会误拒并发漂移产生的42137-token合法prompt，失败/旧尝试保留在 `attempts/`）；`--max-num-batched-tokens 8192`、`--limit-mm-per-prompt {"image":16}`、`--mm-processor-cache-gb 4.0`、`--gpu-memory-utilization 0.78`（真实专家运行0.70）。新增 `mllm/prefix_cache.py`（同会话 token/图像块 grid/像素/M-RoPE 安全前缀 + DynamicCache 裁剪 + 显式位置编码 suffix forward/greedy decode）、`mllm/vllm_client.py`（保留 Qwen3VLClient 接口的 HTTP SSE 客户端、本地 processor 校验+输入哈希、usage cached_tokens/HTTP错误体记录）、`scripts/run_vllm_14160.py`（自动启停 vLLM、/metrics采样、并发会话运行、run_meta/server log信息）、`scripts/analyze_deep_prefix_14160.py`、`scripts/analyze_accel_14160.py`、`scripts/analyze_accel_14160_report.py`；`scripts/run_perf_14156.py` 增加 `--prefix-cache`（仅 baseline 单流，不传时默认串行不变）；新增 CPU 测试 `tests/test_prefix_cache_14160.py`、`tests/test_vllm_client_14160.py`（8 passed）。
2. **精确瓶颈分析**：重建 §14.157 A 组 60 次调查调用的真实 token/图像块序列（0校验错误）：调查总输入 975,135 tokens（均值16,252.2；含12次synthesis共72调用均值15,159.9，最大35,131），同会话安全前缀复用 677,835 tokens（**69.51%**；非首调 **80.03%**，677,835/847,003）；跨会话安全系统提示前缀 9,535 tokens（naive LCP 9,631因不同图同placeholder id不可跨图复用）；调查附图139次/唯一图62张（冗余77次，55.4%），图像token129,460中前缀可复用66,643。墙钟分解：总 decode780.23s（85.15%，调查702.37s+synthesis77.86s）、总 prefill/TTFT96.50s（10.53%）、独立synthesis阶段92.99s（10.15%）、视觉15.43s（1.68%）、processor12.01s（1.31%）、残差26.54s（2.90%）；单流即使prefill清零理论上限仅1.118×。旧91.33%重复前缀高估来自synthesis继承调查prev计数（synthesis repeat_est 289,244 > input116,380）。
3. **C组（Transformers 单流前缀缓存）**：12/12成功0失败，墙钟1007.254s（A的0.91×，慢9.9%），72次调用复用740,345/1,155,508 tokens（64.07%，非首调72.06%），重算415,163、新视觉块126、KV估算峰值6.522GB，视觉编码49次/10.43s；总输出28,862（A24,520）、1次截断/1次格式重试。首调输入/证据与A 12/12一致；但行为漂移（总体10/12 vs 11/12、局部9/12、bbox .6184、局部FP2/8 vs0），Adobe Fake→Uncertain、autosplice51724 Uncertain→Fake；原因为BF16 SDPA数值路径/缓存前缀KV重算差异改变greedy token，不是token/图像/位置错误；单流前缀缓存无法带来2–4×，主瓶颈仍是decode。
4. **Smoke与D组12图性能**：新后端先用长多专家样本 `autosplice__51724__authentic` + 短样本 `autosplice__44747__edited` 验证（`smoke/D_smoke_vllm_c1`）：2/2、0失败，服务启动42.1s、服务墙钟77.2s（含启动119.3s）、GPU峰值37.7GB、逐调用prompt_tokens一致、prefix hits68,320/98,940 tokens。D组统一max_model_len65536/gpu util0.78（真实专家0.70），同缓存口径：
   - A原始串行（复用）916.274s/47.15图/h，B Transformers c4（复用）828.341s/52.15图/h。
   - D vLLM c2 + Cache开（12/12,0失败）：服务墙钟463.146s、总507.283s（服务1.98×/总1.81×），85.16图/h，摊销42.27s/图，命中75.26%，KV峰40.3%、无抢占。
   - D vLLM c4 + Cache关（12/12,0失败）：服务469.644s/总513.758s（1.95×/1.78×），84.09图/h，KV峰80.6%、等待峰2、无抢占；与c4开相比prefill总57.6→181.5s、TTFT均值1.33→2.77s、服务端prefill速度18,349→6,875 tok/s，缓存独立墙钟收益约1.82×（轨迹长度不同，TTFT/prefill为更干净证据）。
   - D vLLM c4 + Cache开（12/12,0失败，**速度最佳主配置**）：服务257.819s/总301.954s（**3.55×/3.03×**），143.07图/h，摊销25.16s/图，会话均值/P50/P95=71.31/71.12/103.32s；命中72.73%（769,200/1,057,587 tokens，首调跨会话系统前缀复用104,720），KV17.95GiB/130,720 tokens，KV峰56.7%，并发峰4、等待0、抢占0，GPU util86.0%/峰值39.3GB，总输出23,374 tokens（90.66 tok/s按总墙钟）；调查/ synthesis 全部完成，synthesis_check pass12/12、frozen/evidence_chain保持12/12、evidence_check pass12/12。
   - D vLLM c6 + Cache开（12/12,0失败）：服务285.708s/总327.811s（3.21×/2.80×），131.78图/h，命中77.09%，KV峰56.2%、并发峰6、无抢占；Adobe样本长尾263.6s（7轮2截断）使整体慢于c4。
   - D vLLM c4 + Cache开 + 真实在线专家（12/12,0失败，空cache+空probe_cache）：服务322.439s/总364.564s（2.84×/2.51×），118.50图/h，摊销30.38s/图；23次专家调用全部cached=False（probe10/trufor12/pim1），专家耗时130.59s/锁等待106.37s；gpu util0.70时KV14.16GiB/103,120 tokens、KV峰72–73.6%、NVIDIA显存峰值48,748MB（仅余约392MB）、均值35,951MB，证明可共存但0.70已接近上限。
5. **效果与逐图复核**：总体正确/局部正确/bbox IoU/mask IoU：A 11/12、9/12、.6184、.4936；B 10/12、7/12、.4759、.3662；C 10/12、9/12、.6184、.4936；D c2 11/12、7/12、.4759、.3662；D c4off 11/12、9/12、.2745、.2144（丢2个真编辑bbox）；D c4on 11/12、8/12、.4759、.3662（bird_edited局部漏检无bbox）；D c4real 11/12、9/12、.6184、.4936（真实专家总体错误autosplice51724 Fake、局部FP2）；D c6on 11/12、**10/12**、.6184、.4936（局部最优，但SDV5局部FP）。所有组首调 prompt/input_tokens/image_tokens/input_ids/pixel_values/grid_thw/mm_token_type_ids SHA 与A 12/12一致；vLLM逐请求prompt_tokens与服务端100%一致（c2 75/75、c4off79/79、c4on68/68、c4real68/68、c6on77/77）；12/12可比样本同工具证据值0不一致；差异来自模型自主路径/数值轨迹，不是输入/视觉协议或证据值变化。D组vLLM greedy在5个匹配配置间11/12样本至少一字段变化（局部7、顺序5、轮次9、调用数5、bbox文本7/仅坐标变5、截断5、总体1），说明并发批次/前缀块填充/FLASH_ATTN数值路径的非确定性；evidence_check失败共6个样本-组（c2 2、c4off1、real1、c6 2）均为结案文字引用瑕疵（候选归属/阈值/未执行PIM假设），非测量/证据链错误；全部组synthesis completed12/12、frozen/evidence_chain12/12、0预算耗尽/0推理失败。
6. **明确七问答案（详见 `analysis/report.md` §7）**：①瓶颈=多会话decode并行（85.15%墙钟），重复prefill占10.53%次要；②Prefix Cache可安全复用调查输入69.51%（非首调80.03%）、跨会话系统提示9,535 tokens；C单流无净加速且漂移；vLLM同后端c4开缓存独立收益约1.82×墙钟（prefill/TTFT显著下降）；③vLLM连续批处理服务墙钟c2/c4/c6=1.98×/3.55×/3.21×，真实专家c4 2.84×；④最佳速度配置D c4on（总3.03×/服务3.55×、143图/h），质量平衡上c6on局部10/12/bbox .6184但更慢（2.80×），真实专家c4局部9/12/bbox .6184/2.51×且显存48.7GB很紧；⑤相对同卡串行真实加速：总墙钟D c4on 3.03×、服务3.55×（vLLM服务启动42–44s）；⑥200/1000图线性估算：D c4on约1.40h/6.99h（摊销25.16s/图），真实专家c4 1.69h/8.44h，A 4.24h/21.2h（估算非实测，受长尾/在线专家/KV影响）；⑦值得进入原60图完整回归：vLLM并发有性能收益但12图局部定位/标签与evidence_check受数值轨迹影响，且存在非确定性，建议以D c4on为主、c6on/真实专家c4作质量/显存对照做60图逐图行为回归后再定正式切换。
7. **资源/交付与验证状态**：实验目录 `sft_data/inference_acceleration_14160_20261220/` 含 `README.md`、`run_config.json`、samples、各组records/traces/perf_calls/run_meta/gpu_samples/server日志、`smoke/`、`attempts/`、`real_experts_cache/`、`analysis/{prefix_analysis_14160.json,summary.json,per_image.json,csv,report.md,review_notes.md}`。全量记录/报告/Q&A已生成；专项测试8 passed；全量回归见操作日志。按要求停在12图阶段，等待用户确认是否扩60图；未启动60/200/1000图新跑、未合并main、未改正式默认配置。

## §14.161 深判60图三组对照（设计计划，2026-12-20，分支 `codex/deep-inference-acceleration`，基于 fdf28b56，不合 main）

1. **目标与边界**：在 `codex/deep-inference-acceleration`（§14.160，fdf28b56）上基于已验证 vLLM 加速实现开展深判固定60图三组对照；仅做测评与分析，不改鉴伪策略/模型权重0c351dd0/BF16/greedy/non-thinking/深判2048与独立synthesis1024/系统提示/工具协议/专家权重阈值/FIRST LOOK/LAST CHECK/候选区域与证据分档/调查裁决结案检查/独立synthesis流程/JPEG-q95及多模态证据内容；不迁入§14.145–§14.155深判策略实验，不合并main，不开展真实在线专家60图、新200图、策略优化或SFT；完成后停在60图三组对照等待复核。
2. **三组配置**：A=正式原始串行基线（Transformers、runtime baseline、concurrency1、release-mode per_sample、不启用实验性 Prefix Cache），在当前48GB GPU重新跑完整60图；B=vLLM并发4（§14.160 D_vllm_c4_pc_on完整配置：concurrency4、enable-prefix-caching、gpu-memory-utilization0.78、max-model-len65536、max-num-batched-tokens8192、mm-processor-cache-gb4.0、max_num_seqs4、limit-images16、BF16、--generation-config vllm、--enable-prompt-tokens-details）；C=vLLM并发6（§14.160 D_vllm_c6_pc_on，concurrency6/max_num_seqs6，其余与B一致）。
3. **样本与专家缓存**：复用§14.158固定60图 `sft_data/inference_acceleration_14158_20261220/samples_60.json` 及两批顺序（各30张，字节复制到§14.161目录，SHA核对）；PROBE/TruFor/PIM使用与§14.158相同的共享测量缓存（copy §14.158 `expert_cache/probe_cache.json` SHA一致；TruFor/PIM共用baseline60 cache；验证60/60覆盖），三组同图同专家获得相同测量/热图/可靠性图；三组独立运行模型推理、工具选择、裁决与synthesis，不复用其他组模型回复/会话状态。
4. **执行顺序与服务连续性**：严格按 A1→A2→B1→B2→C1→C2，每批30张；每批保存records/traces/perf/进度日志并运行阶段统计，正常自动继续下一批；B、C组各自启动一次vLLM服务并在同一组B1/B2（或C1/C2）两批间保持服务连续运行，记录冷启动耗时、实际服务运行耗时与总墙钟时间；遇OOM/服务异常/缓存错误/推理失败先保留已完成进度、记录具体原因并停止后续批次。
5. **准确率/定位指标**：按正式深判口径（弃权入总分母并单列）统计总体Accuracy/BA/Precision/Recall/F1、真图误报、假图漏检、总体弃权；局部准确率/Precision/Recall/F1、编辑图Tampered检出率18、未编辑局部误报率42、编辑/未编辑局部弃权率、局部专家实际测量覆盖率、已测量样本局部正确率；总体与局部同时正确、五数据集及真实未编辑/整图生成/真实底图编辑/生成底图编辑四类分项；bbox IoU、mask IoU、定位命中率（沿用统一0..1000 bbox与mask口径、未输出按既有规则），并区分真正判Tampered的定位与Uncertain状态下保留候选框。
6. **专家自主调用与结案行为**：PROBE/TruFor/PIM调用次数、首调分布、单/双/三专家调用比例（含调用次数与不同专家集合口径）、PIM首调及作为复核工具调用情况、平均调用次数/模型轮次、LAST CHECK触发次数及触发后补测情况（last_check_checks/after_check/called_tool）、格式重试/生成截断/预算耗尽/最终标签冲突（verdict_validation_failed等）/推理失败、独立synthesis完成率；重点分析后端变化是否影响首调选择、局部证据采纳、主动补测、停止调查。
7. **逐图差异/因果复核**：A/B、A/C、B/C逐图比较总体/局部标签、编辑图Tampered→Not tampered/Uncertain、未编辑新增FP、专家调用顺序/次数、定位框明显变化；结合实际prompt、MLLM原始输出、专家测量和最终报告定位第一次分歧轮次；重点复查EditBench 026_bird edited及其他强响应被忽略/PIM复核改变结论/局部误报案例，区分输入或缓存异常、推理数值差异、首次输出变化引发的后续路径变化；无法确定如实标记。synthesis/report质量比较完成率、长度、耗时、与最终标签一致、专家证据引用、候选区域/响应强度/可靠性描述，记录已测写未测/虚构证据/归属错误/无依据解释等代表案例，不改报告生成逻辑。
8. **性能/资源与交付**：统计总墙钟/冷启动/实际服务时间、图/h、摊销、单会话延迟均值/P50/P95/max、输入输出token、prefill/decode吞吐/TTFT、prefix cache命中率/复用token、GPU利用率/峰值显存/KV峰值、调度等待/抢占/长尾样本、独立synthesis耗时、相对A整体加速；区分后端加速与生成长度/专家调用路径差异，重估200/1000图时间（估算）。交付独立目录 `sft_data/inference_acceleration_14161_20261220/`（配置、完整记录、逐图CSV/JSON、差异案例、报告）并回答七问；更新分支 plan/KNOWN_ISSUES/claude_operation_log，提交并推送当前实验分支；停在60图三组对照，不切回main改文档、不合并main。

### §14.161 实施与结果（2026-12-20 启动 / 2026-12-21 完成，分支 `codex/deep-inference-acceleration`，基于 fdf28b56，未合 main）

1. **运行完成度与顺序**：在 RTX 4090 48GB 上按 A1→A2→B1→B2→C1→C2 顺序执行，驱动 `scripts/run_14161_batches.py` 每批30张后自动运行 `scripts/analyze_accel_14161.py --phase <X>` 阶段统计并续跑；六批全部30/30、0失败、0推理失败、0预算耗尽、0协议违规、0 OOM、vLLM日志无ERROR/Traceback/抢占。A组使用当前48GB重新串行跑完整60图（正式Transformers runtime baseline concurrency1 release-mode per_sample，不启用实验性Prefix Cache；A1 2412.217s+A2 2085.754s，总墙钟**4497.971s**，模型加载合计16.387s，去加载稳态4481.584s，48.02图/h，摊销74.97s/图）；B组vLLM并发4+Prefix Cache服务冷启动**40.089s**，B1/B2连续服务墙钟**1201.121s**（B1 613.711s、B2 574.668s，批间间隔1.728s），总墙钟**1241.291s**，174.01图/h（总）/179.83（服务），摊销20.69/20.02s/图，相对A总墙钟**3.624×**（A稳态/B服务**3.731×**）；C组vLLM并发6+Prefix Cache冷启动**41.080s**，连续服务墙钟**1073.128s**（C1 509.293s、C2 551.164s，间隔1.702s），总墙钟**1114.297s**，193.84图/h（总）/201.28（服务），摊销18.57/17.89s/图，相对A总墙钟**4.037×**（A稳态/C服务**4.176×**）。全部配置固定 Qwen3-VL-8B-Instruct `0c351dd0`、BF16/greedy/non-thinking、调查2048/synthesis1024、同一 §14.158 60图清单与共享 probe/TruFor/PIM 缓存、vLLM `max_model_len=65536`/`max_num_batched_tokens=8192`/`mm_processor_cache_gb=4.0`/`gpu_memory_utilization=0.78`、`--generation-config vllm`、`--enable-prompt-tokens-details`；未改策略/提示/专家阈值/控制器/独立synthesis，未迁移§14.145–§14.155，未做真实在线专家60图/新200图/SFT。
2. **准确率与定位**（弃权入总分母并单列；4张数字为60图）：总体正确/Acc/BA/P/R/F1：A **52/60**(0.8667/0.8611/0.9412/0.8889/0.9143；真图FP2/24、假图漏检2/36、假图弃权2、总体弃权4)；B **51/60**(0.8500/0.8472/0.9688/0.8611/0.9118；FP1/24、漏检2/36、假图弃权3、总弃权6)；C **48/60**(0.8000/0.7847/0.9394/0.8611/0.8986；FP2/24、漏检1/36、假图弃权4、总弃权9)。局部正确/Acc/P/R/F1：A **38/60**(.6333/.8462/.6111/.7097；TP11/18、FP2/42、编辑弃权3/18、未编辑弃权13/42)；B **34/60**(.5667/.9000/.5000/.6429；TP9/18、FP1/42、编辑弃权7/18、未编辑弃权16/42)；C **36/60**(.6000/.7500/.5000/.6000；TP9/18、FP3/42、编辑弃权7/18、未编辑弃权12/42)。局部专家实际测量覆盖率均60/60=100%，已测量局部正确率同.6333/.5667/.6000。总体+局部同时正确 A36/60=.6000 > C33/60=.5500 > B32/60=.5333。五数据集总体/局部/联合：GenImage A10/8/8、B11/6/6、C10/9/9；MNW A11/8/7、B12/6/6、C10/7/6；AutoSplice A10/5/5、B8/6/5、C8/5/4；Columbia A11/10/10、B10/10/10、C11/10/10；EditBench A10/7/6、B10/6/5、C9/5/4。四类真实未编辑/整图生成/真实底图编辑/生成底图编辑的总体/局部正确：A 20/18、16/9、11/7、5/4；B 20/19、16/6、10/7、5/2；C 17/16、17/11、10/6、4/3。空间定位统一0..1000口径（18张编辑图未输出按0）：bbox IoU/mask IoU/命中率 A **.4608/.4023/.6111**、B **.3627/.3076/.4444**、C **.3921/.3335/.5000**；真正判Tampered定位：A n11 IoUb.754/IoUm.6584/hit1.0，B n9 .7253/.6152/.8889（`autosplice__55762__edited` Tampered框IoU.0409未命中），C n9 .7841/.6671/1.0；三组编辑图Uncertain状态均未保留候选框(with_region_n=0)，B未编辑Uncertain保留1例（3aac）；IoU下降主要来自检出减少/未输出bbox而非Uncertain候选框膨胀。
3. **专家自主调用/结案行为与synthesis**：PROBE/TruFor/PIM调用 A57/60/3（总120）、B57/60/8（125）、C56/60/7（123）；首调分布 A/B P56/T4/M0、C P55/T5/M0；不同专家数1/2/3（调用次数分布同）A 3/54/3、B 3/49/8、C4/49/7；均值调用2.000/2.083/2.050，模型轮次合计284/290/289；PIM首调均0、全部在TruFor之后（A/B/C总PIM3/8/7，位置A {2:1,3:2}、B{2:1,3:7}、C{3:7}），作为复核工具A/B/C 3/8/7。LAST CHECK触发样本58/58/56，检查条目124/125/127，触发后补测样本均56，after_check called A85/B83/C90、concluded_without_new_measurement A39/B42/C37，补测工具trufor73/72/75、pim1/2/2，unresolved2/4/1。格式重试 A6/B9/C13，截断 A5/B8/C12，预算耗尽0，协议违规0，推理失败0；最终标签冲突 `verdict_validation_failed`/`final_label_inconsistent` A1/B0/C1（A `genimage__Glide...` Uncertain/Tampered；C `eb_gen_016_letter_style_real__edited` Uncertain/Tampered，均synthesis skipped_invalid_verdict），local_downgrade均0。独立synthesis完成 A59/60、B60/60、C59/60，截断0，生成token均值222.2/232.1/225.9（P50 222/229/215，最大368/345/397），synthesis总耗时428.70/510.07/596.63s（均值7.14/8.50/9.94s），retry/attempts 0（59/60/59），冻结字段/证据链保持均60/60，synthesis_check pass A59/B60/C59；evidence_check A pass58+pass_after_correction2（2条misattributed_field），B pass57+failed2+pass_after_correction1（misattributed_field1/fabricated_expert_result2/same_region_citation1），C pass57+failed3（unsupported_rule_threshold1/misattributed_field2）；代表问题包括B在未调用PIM的`autosplice__51724__edited` synthesis中虚构PIM假设结果、B Wukong raw_metric误归response、C columbia_sub19阈值0.53错误/ADM与DIV2K0858 raw_metric误归response、C `eb_gen_081_ostrich__original`把水印区强响应当局部编辑导致FP；A也有2例纠正前字段误归（最终 corrected）。
4. **逐图差异/因果复核**：A/B/A/C/B/C 有变化样本31/29/30；总体改判6/10/8（A→B：改对1、弃权转对1、正确转弃权2、正确转错1、错误转弃权1；A→C：改对1、正确转弃权4、弃权转对1、正确转错2、错误转弃权2），局部改判22/20/23（编辑Tampered丢失A→B3/A→C2/B→C1，未编辑新增FPA→B1/A→C2/B→C3，调用顺序变化11/10/11，调用次数11/9/10，定位框变化8/5/5）。首调prompt/input_tokens/image_tokens/input_ids/pixel_values/grid/mm_type哈希 A vs B/C 全部60/60一致，B/C vs A同工具证据值60/60零差异，vLLM逐请求prompt_tokens与服务端100%一致（B359/359、C361/361），B vs C首调哈希/输入统计60/60一致；排除了输入/图像/缓存测量异常。全部60/60三对样本MLLM原始输出有文本差异，首处分歧A/B 59/60在call0（1例call3），A/C 58/60在call0（2例call1），B/C 54/60在call0（5例call1、1例call3），指向相同输入/证据下的后端数值路径差异首先改变greedy输出，再沿工具/结案协议放大。重点案例：EditBench 026_bird edited三组证据完全一致（probe0.984098、TruFor raw0.377142；c1 0.744/0.414、c2 0.815/0.635、c3 0.524/0.636）；A/C判Fake/Tampered并输出c1 bbox [63,0,1000,823]，B判Fake/Not tampered无bbox（B将c2归于Imagen水印并认为c1不足，A/C接受c1），B由correct转local error、C复现A；`autosplice__41587__edited`强TruFor c1 0.877/0.777被A正确接受为Fake/Tampered，B/C却判Real/Uncertain（正确→错误+丢弃bbox），是强响应被忽略典型；`genimage__SD15__836_sdv5_00039` B接受强c1/c2导致局部FP（A/C按自然镜框解释Not tampered）；`eb_gen_081_ostrich__edited` A检出Tampered、B/C强c2/中等c1均未检出（B/C转Uncertain），`eb_gen_081_ostrich__original` C把水印强响应当Tampered产生FP；PIM复核改变结论案例：Glide（A Uncertain/Tampered invalid verdict跳过synthesis、C PIM后Fake/Tampered整体correct但局部FP、B未调PIM Uncertain/Uncertain）、9e373e39（A/B Real/Not tampered、C调PIM后Uncertain/Uncertain整体correct→abstain）、autosplice67476_edited（B加PIM peak0.996后Fake/Uncertain vs A/C Fake/Not tampered，均漏检）、3aac Real（A Real/Not tampered、B Real/Uncertain并截断1、C Fake/Tampered整体correct→error/local FP）。所有差异均无法归为输入/缓存/证据异常，具体token级数值原因受日志限制如实标注为后端数值路径差异+规则应用漂移。
5. **性能/资源与估算**：输入/输出token A5,075,222/123,912、B5,227,009/134,509、C5,317,466/145,625（B/C输出+8.6%/+17.5%，调用数120→125/123，轮次284→290/289）；服务墙钟输出吞吐27.55/111.99/135.70 tok/s（B4.06×/C4.93× vsA总墙钟，说明后端产出提升大于总墙钟加速，额外生成长度/调用/synthesis抵消一部分）。client TTFT均值 A1.258/B1.001/C1.121s（P95 3.197/4.290/4.733），服务prefill聚合速度 B21,888/C21,203 tok/s（A客户端近似11,562），服务端decode速度 B33.85/C28.05 tok/s，单请求decode中位数 B35.55/C28.70/A33.60（B有一个8-token极短decode导致均值异常，已用中位/聚合值复核）。Prefix Cache实际命中 B**75.50%**（3,946,400/5,227,009；非首调73.66%；首调跨会话系统前缀复用561,680/631,667=88.92%）、C**76.20%**（4,051,888/5,317,466；非首调74.48%；首调复用561,680）；服务器hit/queries一致，mm cache B741/997、C722/976，抢占0，队列均值B0.0338s/C0.0529s；KV峰值B52.7%/C75.7%，并发峰B4/C6，等待峰均1；GPU util均值A93.25/B91.07/C89.57，峰值显存A28.46GB/B40.00GB/C39.88GB。会话 latency（A每批首样本扣模型加载，B/C含排队/批调度）：均值74.35/75.66/96.98s，P50 71.83/71.70/87.85s，P95 115.18/135.24/177.46s，最大174.21/183.55/218.73s；长尾B 3aac183.6s、C columbia_sub15 edited218.7s；C1/B1/B2/A1/A2/C2批次墙钟509.3/613.7/574.7/2412.2/2085.8/551.2s，C2总体仅22/30、局部16/30、截断9/重试9，显示批次波动。200/1000图总墙钟线性估算（未实测）：A 4.16h/20.82h、B1.15h/5.75h（服务1.11h/5.56h）、C1.03h/5.16h（服务0.99h/4.97h）。
6. **七问结论**：①vLLM c4/c6在60图保持并扩大加速（总3.62×/4.04×，服务3.73×/4.18×，图/h48→174/194），但输出token/调用/轮次/synthesis增长说明非纯后端收益；②B/C均出现总体/局部能力退化，B总体51(-1)、局部34(-4)、编辑检出11→9、bbox .4608→.3627；C总体48(-4)、局部36(-2)、FP2→3、总弃权4→9、bbox .4608→.3921，C更严重；③12图C局部优势未稳健复现（C局部36>B34但<A38，TP同为9/18，FP3>B1/A2，局部F1 .600<B.643，总体48<B51/A52，C2批次波动）；④局部检出/误报/弃权最优为A（检出11/18、局部F1.710、综合弃权最好）；vLLM中B误报控制较好(1/42,P.900)但检出/编辑弃权变差，C检出相同9/18、FP3/42、P.750、总弃权9最差；⑤专家自主调用及synthesis质量明显受影响（PIM3→8/7、三专家3→8/7、重试6→9/13、截断5→8/12、synthesis更长更慢、evidence_check failed B2/C3、虚构PIM引用/阈值/归属错误，冻结/证据链仍60/60）；⑥按质量/定位/稳定性优先，**推荐A原始串行作为正式深判批量评测后端**；若仅非权威批量初筛且必须vLLM，B并发4相对优于C并发6但须人工复核；⑦**不具备合并main条件**：本轮仅测评未合main，正式默认保持A串行，分支仅保留§14.161实验代码与结果等待复核。
7. **交付与验证**：实验目录 `sft_data/inference_acceleration_14161_20261220/`（`README.md`、`run_config.json`、样本/缓存副本、A_serial/B_vllm_c4/C_vllm_c6两批records/traces/perf/gpu/server日志/group_meta、logs/master/phase/progress、analysis/{phase_*_stats,summary.json,per_image.json,csv,changed_cases.json,report.md,review_notes.md}）；新增 `scripts/run_14161_batches.py`、`scripts/analyze_accel_14161.py`、`scripts/analyze_accel_14161_report.py`、`tests/test_analyze_accel_14161.py`；专项 `pytest -q tests/test_analyze_accel_14161.py tests/test_prefix_cache_14160.py tests/test_vllm_client_14160.py` **12 passed**；全量 `pytest -q` **1965 passed, 6 skipped, 2 warnings in 71.97s**（退出码0）。按用户要求完成60图三组对照后停止：不切回main改文档、不合并main、不开展真实在线专家60图/新200图/策略优化/SFT。

## §14.162 vLLM并发4稳定性、截断与证据引用诊断（设计计划，2026-12-21，分支 `codex/deep-inference-acceleration`，基于 5a318912，不合 main）

1. **目标与边界**：基于 §14.161 60图三组结果诊断 vLLM c4 相对原始串行的总体/局部退化、格式重试/截断、evidence_check失败是来自稳定后端偏移、连续批处理运行波动，还是输入构造/生成预算/格式处理/证据传递工程问题。仅诊断与分析，不改鉴伪策略/模型权重/提示/专家阈值/控制器/报告生成逻辑；不合并main，不做真实在线专家60/新200/SFT；截断预算回放仅诊断，不改正式默认。
2. **固定诊断清单**：从 §14.161 per_image/changed_cases/traces 按 A/B总体标签变化、A/B局部标签变化、专家调用路径变化影响结论、B组截断/格式重试/证据检查失败、A/C最终标签冲突及C证据检查失败补充（§14.162证据复核）、加7张三组一致正确稳定性参照，取并集去重并保持原60图相对顺序，形成40张固定清单；保存 `diagnostic_manifest.json`、`diagnostic_reasons.csv`、`B0_reference_14161.json`（每张入选原因与原A/B/C verdict/local/order/bboxes/截断/重试/evidence/synthesis），重点包含 Autosplice41587/55762/67476 edited、EditBench026_bird/081_ostrich/045 edited、Columbia sub15 edited。
3. **固定配置重复推理**：完整沿用 §14.161 B组（RTX4090 48GB、Qwen3-VL-8B-Instruct 0c351dd0、vLLM并发4、Prefix Cache开、BF16 temperature0 greedy non-thinking、gpu-memory-utilization0.78、max-model-len65536、max-num-batched-tokens8192、mm-processor-cache-gb4.0、max_num_seqs4、limit-images16、深判2048/synthesis1024、相同probe/TruFor/PIM缓存/系统提示/图像/匿名证据路径/结案策略），固定seed0、相同样本顺序与并发上限；每轮重新启动全新vLLM服务（相同初始缓存状态），独立运行3次 B1/B2/B3；原§14.161 B组作为历史B0（若清单不同B0仅单独参照，B1-B3用于相同输入安排重复性比较）。逐请求记录实际提交顺序/时间/并发活跃集合、prefix cache命中/复用token、KV/队列/抢占/服务指标与日志。
4. **波动样本因子重复**：从B1-B3明显波动样本中选3–5张，进一步重复推理比较：Transformers原始串行、vLLM单并发+Prefix Cache开、vLLM并发4+Prefix Cache开（复用B1-B3并补充如需）、vLLM并发4+Prefix Cache关；每次相同配置/seed/样本顺序，区分后端差异、Prefix Cache和并发调度影响。
5. **稳定性分析**：逐图比较各轮总体/局部/联合标签、定位框与IoU、首调/完整调用顺序/次数、PIM复核、轮次/LAST CHECK、格式重试/截断/标签校验、synthesis完成/证据引用、每次模型调用原始输出；统计标签/路径/bbox一致率、各轮准确率/局部检出/误报/弃权/IoU均值与波动范围；样本分四类（稳定正确、稳定但固定偏离原始串行、运行间判断波动、工程异常）；定位首次输出分歧位置并比较该轮prompt/input_ids/图像/视觉token/历史证据/生成参数/输出；对代表性分歧调用做固定前缀回放，条件允许比较首次分歧token及候选token logprob差距/决策边界。
6. **截断/格式失败分析**：结合§14.161全60图A/B/C及本轮重复，逐条分析截断/格式失败阶段（调查/工具分析/LAST CHECK/最终裁决/独立synthesis）、实际token数、finish_reason/预算、重复/重复标签/长候选/无效JSON、是否已生成有效裁决后解析失败、vLLM vs Transformers EOS/stop/生成参数/特殊token/输出清理、parser与输出协议匹配、重试对调用/标签/局部证据影响；对代表截断样本固定原失败调用输入单独回放2048 vs4096预算，观察完成/持续重复（仅诊断）。
7. **证据引用错误分析**：逐条还原§14.161 B组2条、C组3条 evidence_check失败及其他人工发现错误：实际调用专家、原始分数/响应图/可靠性图/候选区域、投递MLLM的证据包/工具状态、原始reason/report/verdict、独立synthesis输入输出、evidence_check触发条件结果；分类为虚构未调用专家/跨专家分数可靠性区域混淆/区域ID坐标错误/上下文遗漏投递错误/synthesis引入新错误/检查器误判漏检；特别核查并发会话证据/图片/缓存/工具状态交叉污染；给出代码位置、实际证据、根因与建议修复方案（本轮不实施）。
8. **交付与停止**：独立目录 `sft_data/inference_acceleration_14162_20261221/` 保存诊断清单、各轮记录、逐图稳定性CSV/JSON、首次分歧/token logprob回放、截断与证据引用报告；明确回答vLLM c4自身稳定性、退化持续性、Prefix Cache/后端/调度影响、是否需增预算/改解码、证据错误代码缺陷、优先修复项、是否保留vLLM c4候选；更新分支plan/KNOWN_ISSUES/claude_operation_log，提交推送分支；完成后停止等待复核，不合并main。



### §14.162 实施与结果（2026-12-21 完成，仅诊断，未合并 main）

- **固定诊断清单**：`sft_data/inference_acceleration_14162_20261221/diagnostic_manifest.json` 40张（31严格条件并集+2 C证据复核补充+7稳定参照，保持原60图顺序），`diagnostic_reasons.csv`、`B0_reference_14161.json` 保存入选原因和原A/B/C结果；重点样本AutoSplice41587/55762/67476 edited、EditBench026_bird/081_ostrich/045 edited、Columbia sub15 edited全覆盖。
- **固定配置重复B1–B3**：`scripts/run_14162_repeats.py` 每轮全新vLLM服务（并发4、Prefix Cache开、seed0、gpu0.78、max_model_len65536、max_batched8192、mm cache4GB、max_num_seqs4、limit_images16、调查2048/synthesis1024、相同缓存/图像/顺序）；`mllm/vllm_client.py`/`scripts/run_vllm_14160.py` 增加默认关闭的提交事件日志与`--seed`（默认0，不改变原路径）。三轮全部40/40、0失败/0OOM/抢占；冷启动43.136/41.080/41.118s，服务878.796/1008.644/833.304s，总922.029/1049.806/874.507s；请求数245/251/240，提交事件100%配对perf_call；峰值活跃请求/会话4/4，时间加权活跃3.71/3.57/3.53；Prefix命中76.16/77.01/76.23%（首调均87.89%，非首调74.65/75.66/74.68%），服务端计数与逐请求cached一致；KV峰值65.6/64.8/69.7%，日志0 error/0抢占，prompt_tokens与本地processor逐调用一致。
- **稳定性结果**：三轮任意两轮原始输出40/40全不同（首处分歧call0 29–30/40，prompt_sha 40/40同）；verdict一致32/40、local一致16/40、联合标签15/40、顺序31/40、bbox29/40；总体正确32/33/30，局部23/28/21，编辑TP7/8/7，未编辑FP0/1/4，bbox IoU .346/.369/.371，hit .538/.462/.462，截断6/13/1，重试6/15/3，synthesis完成40/39/39；vs A0首调prompt/input_stats/input_hashes与同工具证据值均40/40一致，工具集合差异仅调用路径。四类：工程异常19、运行间波动13、稳定偏离A2、稳定正确6；纯标签稳定正确12、波动25、稳定偏离A2。§14.161全60 B0 vs A0总体52→51、局部38→34；诊断40 A0 33/24、B0 32/20、B1–B3均值31.67/24.0（局部与A持平，B2高4）→准确率下降主因运行波动，不能断言持续退化；但B1–B3定位IoU/hit均低于A0且后端固定偏移存在。
- **因子重复**：`scripts/run_14162_factor.py` 在5张波动样本（0857、columbia sub15 edited、3aac、41587 edited、eb016 edited）上T/V1P/V4N各3轮+B1–B3复用：T与V1P三轮原始输出5/5全同（确定性）；B/V4N原始全同0/5（c4非确定性，关Cache仍波动）。T vs V1P raw全同0/5、标签同2/5、首分歧call0 5/5、overall/local正确9/12 vs 6/6，V1P tokens15,267 vs T9,815（+55.5%）；B vs V4N标签同2/5、顺序4/5、bbox3/5；V4N总231–283s/5图 vs V1P407s/T393s。归因：并发调度为主，后端确定性数值偏移真实存在，Prefix Cache非根因。
- **首次分歧回放**：`scripts/replay_divergence_14162.py` 对5个代表案例重建call0输入（prompt_sha一致，固定前缀token计数本地/vLLM一致）；共同前缀62–166 tokens，下一token top1-top2 logprob gap：T 0/0.5/0/0/0.25 nat（3/5精确并列），V 0.25/0.25/0.5/0/0.125（1/5并列），均≤0.5；A-B margin vLLM 4/5向B偏移或并列；说明首次分歧在极端近决策边界token，由数值路径微小差异放大。
- **截断/格式**：`scripts/audit_truncation_14162.py` 审计§14.161 A/B/C截断5/8/12+重试6/9/13、B1–B3截断6/13/1+重试6/15/3；全部截断为调查2048预算、post_tool/LAST_CHECK阶段、退化重复循环+未闭合标签；重试多输出提前verdict被LAST_CHECK打回。B2 3aac重试耗尽时unclosed_output被controller误作多动作协议违规、turn6裸verdict被client拒3次却最终被controller采纳；B2/B3 eb016edited 515token完整Fake/Tampered verdict仅缺`</reasoning>`被拒重采样成Uncertain/Tampered无效组合、verdict_validation_failed(budget_exhausted)、synthesis skip。`scripts/replay_truncation_budget_14162.py` 固定输入2048回放5/5逐字节复现原输出；4096下4/5仍截断且同2048前缀循环（耗时/token约翻倍），仅B51724edited在966 tokens stop有效verdict；不支持全局增预算。
- **证据审计**：`scripts/audit_evidence_14162.py` 全300记录30行finding/16非pass会话（11failed+5pass_after）；除C0 ADM“低响应(0.4134)”措辞歧义（数值专家正确）外全部检查器FP/过严：`utils/evidence_ledger.py` `_number_field_role` L1279–1300、`_is_claim/NON_EXECUTION_MARKERS` L99–112/L1257、`_rule_threshold_context_at` L306–319、`ENUMERATOR` L81、`_matches` L240–244；`state_machine/controller.py` `_same_region_citation_findings` L1330–1410、协议违规L2948–2957、`synthesis_check` L5338–5350。无真实虚构专家结果/跨专家数值错配/错误E-id/未投递字段/并发交叉污染（foreign path0、missing cited0、order mismatch0、image path mismatch0、artifact存在）；独立synthesis无运行时内容检查，离线仅同类FP；人工语义错误（C ostrich水印、41587强候选/方位）为检查器覆盖缺口。
- **七问结论**：①vLLM c4不能稳定复现自身结果（联合标签37.5%，原始输出40/40不同）；②§14.161 B准确率下降主要为运行波动，不能断言持续退化；但确定性c1后端相对T有固定偏移（raw5/5不同、标签2/5同、正确6/6 vs9/12），B三轮定位IoU/hit均低于A0；③并发调度是c4波动主因，后端固定数值差异真实，Prefix Cache非根因；④不应全局增预算（4096仅1/5解出、4/5同循环翻倍耗时），应优先修格式/重试/协议/重复退化处理，解码参数调整需后续受控试验；⑤证据检查存在明确代码缺陷且无真实证据虚构/污染，人工规则语义错误仍存在；⑥优先P0修检查器+格式协议重试，P1评测治理保持A正式，P2语义检查/性能；⑦不建议保留vLLM c4作为正式深判权威评测候选，正式仍用A Transformers串行，c4仅可非权威初筛+重复+人工复核，先修P0/P1。
- **交付与验证**：实验目录`sft_data/inference_acceleration_14162_20261221/`含README、run_config、40图清单/原因/参照、B1–B3与factor records/traces/perf/gpu、logs、analysis/{stability,factor,truncation,evidence,replays,report.md,review_notes.md}；新增脚本`run_14162_repeats.py`、`run_14162_factor.py`、`analyze_stability_14162.py`、`analyze_factor_14162.py`、`audit_truncation_14162.py`、`audit_evidence_14162.py`、`replay_14162_common.py`、`replay_truncation_budget_14162.py`、`replay_divergence_14162.py`；新增测试`tests/test_analyze_accel_14162.py`（5项）；专项9 passed（含14161测试），全量`pytest -q` **1970 passed,6 skipped,2 warnings in73.65s**（退出码0）。完成诊断后停止等待复核，不合并main。

## §14.163 证据检查误报、格式解析与重复生成重试工程修复（设计计划+实施结果，2026-12-21，分支 `codex/deep-inference-acceleration`，基于 `8bca1660`，不合 main）

1. **目标与边界**：基于 §14.162 诊断结果修复原始串行与 vLLM 共用工程问题：证据引用检查器误报、同区引用误判、格式错误类型混淆、客户端/Parser/控制器格式契约不一致、完整裁决因缺闭合标签被拒、截断/重复退化缺少针对性纠正。保持鉴伪策略、专家调用权限、证据采纳标准、模型权重（Qwen3-VL-8B-Instruct `0c351dd0`）、提示词与生成参数不变（调查 2048 / synthesis 1024，greedy/temperature0/非thinking，不修改采样或重复惩罚，不统一提高到 4096）；不合并 main；不做原200/新200/SFT/在线专家60。
2. **一、evidence_check 误报修复**：`utils/evidence_ledger.py` 重写数字角色绑定（子句/并列/括号/否定/面积占比/阈值直邻），补充条件假设/未测说明识别，修复规则阈值上下文、ENUMERATOR、量词计数、`_matches` 合理舍入/截断/百分比，共享合并候选 overlap 数值，补充方向否定与比较标准句“响应未达强候选标准（0.533418）”；`state_machine/controller.py:_same_region_citation_findings` 仅跳过未测/条件假设，不放过真实双专家同区错误。复用现有检查类型，不新增结案检查类型。
3. **二、格式解析与重试**：新增 `utils/format_quality.py` 重复段落/周期句检测；`utils/parser.py` 统一诊断（unclosed_output、multiple_actions、missing_required_block、invalid_json、truncated_generation、repetition_degenerate）与确定性结构修复（仅缺闭合标签且唯一完整合法动作/verdict，插入标签可逐字节还原、不改内容；不完整/歧义/多动作拒绝）；`mllm/qwen_client.py` 重试循环保留原始输出、记录修复类型/解析结果、定向重复纠正、统一 normal/final 契约；`state_machine/controller.py` 采用相同契约，unclosed_output 不再反馈为“同时多个动作”，保留 final-only/LAST CHECK/强制结案拒绝工具调用审计，记录格式诊断与修复元数据。
4. **三、离线回归**：`scripts/validate_14163_offline.py` 复用 §14.161/§14.162 保存输出与证据链，覆盖 16 个证据异常会话、51724 条件假设、Wukong/Glide/MNW0858 字段绑定、62b0/026_bird 同区、B2 3aac 未闭合/多动作误判、B2/B3 eb016 完整裁决被拒、全部截断/格式问题与反例；结果 16/16 会话 30/30 findings 消除、未解决0；同区2/2消除；反例7/7通过；eb016 B2/B3 2条完整裁决直接恢复且内容0改变；56/56截断检出退化重复并给定向纠正（真截断直接修复0/56，仍需模型重试）；0/1682成功调用误报。
5. **四、真实推理验证**：`validation_manifest.json` 选12张代表样本（覆盖证据误报、截断/重复、未闭合、局部冲突、正常对照），`scripts/run_14163_validation.py` 运行 A=修复后 Transformers 串行与 B=修复后 vLLM c4+Prefix Cache开（fresh server/seed0/相同专家缓存），`scripts/analyze_validation_14163.py` 对照 §14.161/§14.162 已有结果。A/B均12/12完成0失败；A wall921.75s（均75.953s），B批处理297.876s+冷启动46.127s=344.1s（均79.163s，Prefix命中78.37%）；A evidence pass12/0失败/误报0，B pass11/failed1且为模型真实未支持局部区域引用（非检查器FP）；A/B截断4次均为重复循环定向纠正1次重试恢复，协议违规0、无旧式多动作误判；新A证据/总体/局部/定位=11/8/8/.2743与A0一致（label同12/12，局部同11/12，51724模型后续生成变化），新B单次=10/8/7/.2682处于B1–B3波动范围（vs B0局部5→8/bbox .0283→.2682但单次不能归因工程修复）；新A vs新B verdict同10/12、local同8/12，说明并发后端差异仍在；新B相对A批处理3.09×/含冷启动2.68×。
6. **五、交付验证**：新增 `tests/test_engineering_fixes_14163.py` 19项；定向244 passed；全量 `pytest -q` **1989 passed, 6 skipped, 2 warnings in 74.47s**（退出码0）。更新 `KNOWN_ISSUES.md` §AC（保留 A–AB 完整清单，按原编号更新已解决/部分/待处理，区分工程缺陷/后端稳定性/模型证据判断）、`claude_operation_log.md`；实验目录 `sft_data/inference_acceleration_14163_20261221/`（README、run_config、validation_manifest、offline/、A_serial、B_vllm_c4_pc_on、analysis/、logs/）。提交推送当前实验分支，等待复核，不合并 main。
7. **后续安排（本轮不实施）**：
   1. 研究 vLLM Batch Invariance 及确定性推理（并发批次/调度/数值路径可复现性，Prefix Cache/采样不变条件下的批不变量与确定性方案）。
   2. 原200图扩大对照（在代表样本修复验证通过并复核后，用修复后代码进行原200图A串行/B vLLM c4重复对照，单独分析单次波动）。
   3. 整合 §14.145–§14.155 的有效深判策略（按已有实验证据筛选、回归与消融，避免破坏现有调查/结案协议）。
   4. 新200图独立泛化评测（固定新样本、独立于开发与调参集，评估工程修复与后续策略泛化）。
   5. SFT 及后续消融实验（在工程与评测基线稳定后构建监督数据、训练与消融）。

## §14.164 vLLM Batch Invariance 研究、固定请求验证与12图重复对照（设计计划+实施结果，2026-12-21，分支 `codex/deep-inference-acceleration`，基于 `340f077f`，不合 main）

1. **目标与边界**：在保持鉴伪策略、专家调用权限、证据采纳标准、原模型权重/提示词/工具协议/专家缓存/BF16 greedy non-thinking/调查2048/synthesis1024、§14.163 工程修复不变的前提下，修复 §14.163 两个遗留工程问题；研究并实际验证 vLLM 官方 Batch Invariance 在 RTX4090 SM89 与 Qwen3-VL-8B-Instruct 多图/多轮 Agent 场景的兼容性、可复现性与性能代价；本轮只做固定请求验证 + 12 图重复对照，不扩 60/200、不做其他鉴伪策略修改/SFT、不合 main，等待复核。
2. **§14.163 遗留修复**：① `scripts/analyze_validation_14163.py` 增加 `HISTORICAL_RUN_KEYS`（A0→A0_14161、B0→B0_14161、B1→B1_14162、B2→B2_14162、B3→B3_14162），修正 CSV 历史列读取键并复用已有结果重生成 `validation_per_sample.csv`（12 行历史列全部非空，未重新推理）；② `utils/parser.py` 删除约 440 行被覆盖的旧 `validate_tag_structure`，保留基于 `diagnose_format` 的实现；新增 `tests/test_engineering_fixes_14164.py`。
3. **环境与研究**：查阅 Thinking Machines 原博客及 vLLM 0.13.0 / 0.35.0 / latest 官方文档与 0.35.0 源码：0.13.0 要求 CC>=9.0 且未测试 Qwen3-VL；0.35.0（PyPI 最新 stable）要求 NVIDIA CC>=8.0，官方测试 Qwen3-VL 2B/4B 单图/视频，最新开发文档列出 8B 单图/视频、多图未列入官方清单。新建独立环境 `/root/autodl-tmp/vllm_env_14164`（Python3.12.3、vLLM0.35.0、torch2.14.0+cu130、transformers5.25.1、triton3.8.0、flashinfer-python0.7.6.post1，9.4G；离线复用 4.2G wheel 缓存）；正式 Transformers 环境与旧 vLLM0.13 环境/模型/实验数据保留未改。确认 0.35 源码在 SM80 family（含 SM89）安装 Triton persistent matmul 覆盖；FLASH_ATTN 支持 BI 且可与 Prefix Cache 同时使用（仅 FLASHINFER/TRITON_MLA 在 BI 下禁用 Prefix Cache）；SM89 实际使用 FA2，63 层 attention 全部 FLASH_ATTN；chunked prefill 默认开启 8192；decoder CUDA Graph FULL_AND_PIECEWISE [1,2,4,8]，mm encoder 未 compile/cudagraph，`use_breakable_cudagraph=False`；Qwen3-VL-8B 的 4096 hidden 形状未命中 Ada（hidden=2048）tuned matmul 表，使用默认 persistent matmul 配置。运行时探针（`scripts/probe_bi_runtime_14164.py`）确认 BI off 时 linear M1 vs batch37 max diff 0.00390625/0.015625；BI on 时 `batch_invariant_mode=True`、二者逐位相等（diff 0.0）、reduced precision 关闭/TF32 ieee；服务 EngineCore env 与日志确认实际生效。FlashInfer cubin 缺失警告不影响显式 FLASH_ATTN 与 greedy，已记录。详见 `environment/batch_invariance_research.md`、`environment/environment_report.json`。
4. **第一阶段固定请求验证**：`scripts/build_fixed_requests_14164.py` 从 §14.162 `factor/V1P1` 5 张因素样本重建并保存 10 条固定请求（原图首轮×2、TruFor 4图证据×2、PIM 6图多专家证据×1、LAST CHECK 裁决×3、独立 synthesis×2；22 张唯一 PNG、完整 prompt token IDs/哈希）。`scripts/run_batch_invariance_14164.py` 对 BI off/on 各启动 fresh server（`VLLM_BATCH_INVARIANT=0/1`、FLASH_ATTN、Prefix Cache on、c4、8192、seed0、原预算 2048/1024），运行 single_cold、hot_cache、concurrent2、concurrent4、order_changed、mixed_length 共 60 runs/模式；阶段1用 dev 端点 reset_prefix/mm/encoder cache 精确构造冷/热缓存。结果：BI off token 序列成对一致 27/150（18.0%）、文本 27/150、action 133/150、verdict 134/150、bbox 137/150、全部条件一致请求 0/10，首次分歧 token 1/85/313；BI on 150/150（100%）、10/10 请求全部条件完全一致、无分歧；cold/hot cached tokens 0 vs 190016/190377=99.81%，cold-vs-hot 一致 off 3/10 vs on 10/10；所有 120 次 prompt token IDs 与本地 processor 逐 token 匹配。性能：on/off TTFT 约 0.85–1.37×（基本持平），generation time single 3.14×/c4 1.91×，client wall single 2.52×/c4 1.79×，吞吐 off/on single 2.36×/c4 1.83×，server cold start off38.1s/on50.1s，GPU 峰值约38.3–38.6GB。详见 `analysis/batch_invariance_stage1.{json,md}`。
5. **第二阶段 12 图真实 Agent 对照**：复用 §14.163 12 图 manifest（12/12 成功 0 失败）；C=0.35 BI off（C1–C3 三轮 fresh server），D=0.35 BI on（D1–D3 同序 + D4 逆序提交，四轮 fresh server），每轮同 c4/Prefix Cache on/FLASH_ATTN/seed0/8192/2048/1024/专家缓存；A=§14.163 Transformers 串行、B=§14.163 vLLM0.13 c4 + §14.162 B1–B3 历史结果复用。可复现性：C 三轮 raw 文本/生成 token 全同 0/12，overall 标签一致 10/12、local 9/12、joint 9/12、路径 11/12、轮次 6/12、bbox 10/12；B1–B3 历史 raw 0/12、标签 9/12、local 5/12、joint 4/12；D1–D4 四轮（含 D4 逆序）所有 12 张样本的总体/局部/联合标签、首调/完整路径、模型轮次、bbox、全部原始文本/生成 token、synthesis 状态、证据检查状态 **100% 一致（12/12，72/72 成对）**。C/D 每轮 evidence 检查（C1 1 条 pass_after_correction 为 verifier 残余 FP，C2/C3 pass12/12；D1–D4 pass12/12）、format 重试/截断 C 1–2、D 2/2（§14.163 重复定向纠正恢复，无结构修复篡改），protocol violations 0；预算全部 2048/1024；D 固定 vvf=1（Glide Uncertain/Tampered 模型非法组合，synthesis 11/12；C 12/12）；C 单次 overall 11/11/10、local 9/8/9、both 8/8/8；D 四轮固定 overall 10/12、local 6/12、both 6/12、bbox .1423/hit .4、mask .1318、PIM 3/12、专家调用均值 2.25；A 参考 overall 11/12、local 8/12、both 8/12、bbox .2743/.6。性能：C 总墙钟均值 298.8s（batch 248.0s，3.08×/3.68× vs A）；D1–D3 均值 700.7s（batch 649.6s，1.32×/1.40× vs A）；D4 逆序 613.6s（1.50×/1.62×）；BI on 相对 C 总墙钟 2.35×、batch 2.62×、decode 2.42×、TTFT 0.99×；C/D Prefix Cache 命中 77.3–77.7%，GPU 利用率 C 均值82.2%/D92.1%，峰值显存约38.6GB。详见 `analysis/validation_comparison_14164.{json,md}`、`validation_per_sample_14164.csv`。
6. **回答七个问题**：①RTX4090 可正常启用官方 BI（0.35.0、SM89、FLASH_ATTN、Triton persistent matmul，已实测生效）；②Qwen3-VL 多图/多轮 Agent 在本配置下实测满足批不变性（4图/6图证据、多轮工具、LAST CHECK、synthesis、冷热缓存/并发/顺序全部一致；官方只测试单图/视频，此为本机实测结论）；③D 多轮重复与 D4 逆序后标签/工具路径/输出完全稳定复现；④版本升级提升吞吐/单次表现但不解决不可复现，BI 提供 100% 自复现与顺序不变性、代价为 decode/总墙钟约 2.3–2.6× 且固定输出与 A/B/C 有差异；⑤BI 下 Prefix Cache 与连续批处理保留正常（命中约77.5%，D4逆序仍一致）；⑥相对 A 串行仍保留 D1–D3 总墙钟约1.32×/batch1.40×（D4 1.50×/1.62×，C 3.08×/3.68×）；⑦值得作为下一轮 60 图回归的实验候选，但不应现在直接切换正式默认/合 main（D local/bbox 低于 A、Glide vvf/synthesis skip、BI 性能代价、12 张样本量小、检查器残余 FP）。
7. **测试与交付**：定向回归 `tests/test_engineering_fixes_14164.py tests/test_engineering_fixes_14163.py tests/test_parser.py tests/test_final_protocol_14_130.py tests/test_single_action_protocol.py tests/test_controller.py tests/test_controller_v3.py tests/test_evidence_check_session.py tests/test_fast_real_guard.py` → **174 passed**；全量 `pytest -q` → **1993 passed, 6 skipped, 2 warnings in 72.90s**（退出码0）。交付目录 `sft_data/inference_acceleration_14164_20261221/`（README、run_config、environment、fixed_requests、fixed_requests_stage1、C1–C3、D1–D4、analysis、logs）；更新 `plan.md`、`KNOWN_ISSUES.md` §AD、`claude_operation_log.md`；提交并推送 `codex/deep-inference-acceleration`，校验 origin/main 未变，不合并 main，等待复核。
8. **后续安排（本轮仅记录，不实施）**：
   1. vLLM Batch Invariance / 确定性推理正式化：下一轮 60 图 A 串行 vs D（BI on）回归，复核准确率/定位/证据/耗时；评估 tuned matmul/性能优化与固定后端输出偏移。
   2. 原 200 图扩大对照（在工程修复与 BI 候选稳定后按原 200 图口径开展 A/B/D 对照，单次波动单独分析）。
   3. 整合 §14.145–§14.155 的有效深判策略（基于已有实验证据筛选、回归与消融，保持现有调查/结案协议）。
   4. 新 200 图独立泛化评测（固定新样本，独立于开发与调参集，评估工程修复、BI 候选与后续策略泛化）。
   5. SFT 及后续消融实验（在工程基线、确定性后端与评测口径稳定后构建监督数据、训练与消融）。

## §14.165 新版 vLLM 深判60图三组对照（设计计划+实施结果，2026-12-21，分支 `codex/deep-inference-acceleration`，基于 `d52e725c`，不合 main）

1. **目标与边界**：沿用 §14.164 独立环境 `/root/autodl-tmp/vllm_env_14164`（vLLM 0.35.0）与 §14.163 工程修复，评价推理速度、鉴伪能力及可复现性，确定正式深判批量评测候选配置。固定 §14.161 `samples_60.json` 60图清单/顺序（sha256 `654ceec0…`，5数据集各12；真实未编辑24/整图生成18/真实底图编辑12/AI生成底图编辑6；Real24/Fake36、局部Tampered18/Not tampered42）、Qwen3-VL-8B-Instruct `0c351dd0` 原权重 BF16 greedy temperature=0 non-thinking、调查2048/synthesis1024、提示词/专家池/阈值/FIRST LOOK/LAST CHECK/§14.163证据检查与格式修复/JPEG-q95/匿名路径与专家缓存（probe_cache sha `b539b2a2…`）不变；不处理AD-1、不迁入§14.145–§14.155、不做200图/SFT、不合main。
2. **组别与运行顺序**：A=Transformers原始串行（c1、release per_sample、30+30，60会话）；C1/C2=vLLM0.35 c4、Prefix Cache on、FLASH_ATTN、gpu_mem_util .78、max_model_len65536、max_num_batched_tokens8192、mm_processor_cache_gb4.0、limit_images16、seed0、`VLLM_BATCH_INVARIANT=0`，两次独立 fresh server、同一轮两批连续（各30+30，60会话）；D1=同配置 BI on（30+30，60会话）；D2=同D1固定12张代表样本逆序提交一次（`d2_manifest.json` sha `a4f90ef9…`，覆盖41587/67476/51724/62b0/Glide，12会话）。共252会话，按 A→C1→C2→D1→D2 完成，0推理失败/0 OOM/0服务或缓存错误。耗时：A总墙钟4473.090s（批4472.964s，两批各模型加载9.165s）；C1 1149.319s（批1111.067s，冷38.071s）；C2 1201.165s（批1163.920s，冷37.062s）；D1 2540.906s（批2492.729s，冷48.063s）；D2 614.153s（批563.948s，冷50.061s）。注：运行脚本 finalize 曾误用 `EXP/相对out` 导致 group_meta/progress records_n=0（控制台 `[ROUND DONE]` 仍显示0），实际数据完整；已修脚本并从实际文件修复元数据计数，未改动records/traces/perf，修复记录见 `logs/metadata_repair_14165.json`。
3. **鉴伪效果（A/C1/C2/C均值/D1）**：总体 correct 53/50/48/49/48；Acc .8833/.8333/.8000/.8167/.8000；BalAcc .8750/.8264/.7917/.8091/.7917；P .9706/.9688/.9091/.9389/.9375；R .9167/.8611/.8333/.8472/.8333；F1 .9429/.9118/.8696/.8907/.8824；真图误报1/1/3/2/2，假→真1/3/2/2.5/3，真图弃权3/4/3/3.5/4，假图弃权2/2/4/3/3，总体弃权率.0833/.1000/.1167/.1084/.1167。局部 correct 37/41/43/42/37；localAcc .6167/.6833/.7167/.7000/.6167；localP .8462/.7692/.7500/.7596/.7692；localR .6111/.5556/.5000/.5278/.5556；localF1 .7097/.6452/.6000/.6226/.6452；编辑Tampered检出11/10/9/9.5/10；未编辑局部FP 2/3/3/3/3；编辑弃权率.2222/.2222/.3333/.2777/.2778；未编辑弃权率.3333/.1905/.1190/.1547/.2857；局部测量覆盖1.0/1.0/.9833/.9916/1.0（C2 1例44747 authentic仅probe未测局部，仍计入local正确；已测正确率C2 42/59=.7119）；已测正确率.6167/.6833/.7119/.6976/.6167；联合正确36/37/38/37.5/33；全部编辑bbox IoU .4608/.3627/.3370/.3498/.3906，mask .4023/.3077/.2848/.2963/.3376，hit .6111/.4444/.3889/.4167/.5000；判Tampered定位bbox/mask/hit A .7540/.6584/1.0、C1 .6529/.5538/.8、C2 .6740/.5696/.7778、D1 .7030/.6077/.9；Uncertain保留候选框各轮原始 `suspicious_regions=[]`（非解析丢弃），n/有框=4-6/0。5数据集/4类真值完整分项见实验 `analysis/report.md` §1.2。
4. **稳定性**：C1 vs C2（60）总体标签一致49/60(81.7%)、局部43/60(71.7%)、联合38/60(63.3%)、首调60/60、完整路径47/60(78.3%)、模型轮次36/60(60%)、bbox50/60(83.3%)、原始文本0/60、生成token0/60、synthesis内容0/60、synthesis状态60/60、证据状态56/60、halting60/60；差异样本60/60，首分歧turn1=45/turn2=13/turn3=2，call0=45/call1=12/call2=2/call3=1；敏感样本（9维）`autosplice__51724__authentic`、`columbia__canong3_kodakdcs330_sub_04__edited`、`eb_gen_026_bird__edited`、`mnw__Real__DIV2K_valid_HR__0857__q95`。D1 vs D2逆序12/12全部维度一致（含raw/token/bbox/synthesis内容/证据状态/halting，0差异）；本轮D1与§14.164 D1在相同12张上15项含raw_text_hash/token_lists/synthesis全部12/12一致（跨独立实验会话）。C1/C2重叠12张一致率总体8/12、局部6/12、联合4/12、路径7/12、bbox8/12；旧§14.162 0.13 c4+PC/40图/3轮按两两口径重算总体82.5-92.5%、局部57.5-60%、联合52.5-57.5%、路径82.5-90%、bbox80-82.5%，本轮无证据比旧0.13更稳定；无BI下原始文本/token仍0一致。D1/D2有稳定固定偏移（41587 A正确→D1/D2 Real/Uncertain错；62b0 local弃权；51724 edited local Not tampered错；67476 edited Uncertain等），12张子集D1指标10/12、local6/12、both6/12、bbox/mask/hit .1423/.1318/.4与§14.164 D1-D4逐项复现。
5. **专家调用/LAST CHECK/证据/结案**：probe/trufor/pim调用A57/60/4、C1 55/60/5、C2 55/59/7、D1 56/60/7；首调probe/trufor A56/4、C1 55/5、C2 55/5、D1 56/4（PIM从不首调）；单/双/三专家3/53/4、4/52/4、6/47/7、4/49/7；PIM总4/5/7/7（均在TruFor后）；LAST CHECK样本56/57/57/57、次数122/129/130/122、补测55/56/53/55、unresolved 3/0/3/1；平均轮次4.7167/4.8167/4.7833/4.7833（D2 5.1667）；格式重试/截断/重复/结构修复 A 5/4/4/0、C1 6/5/5/0、C2 7/7/7/0、D1 8/8/8/0；budget耗尽0、protocol violations 0；synthesis完成A 59/60（Glide vvf skip）、C1/C2 60/60、D1 59/60（同Glide）、D2 11/12。局部证据采纳审计（18真编辑）：已测18/18/18/18，采纳Tampered11/10/9/10，已测未采纳7/8/9/8，证据充分未采纳0/3/2/1（C1 eb026/41587/eb081，C2 columbia sub04(双专家同区)/eb081，D1 41587）。AD-1复查：misattributed_value发现3条（唯一C1两样本 SD15、0814）；§14.164 eb016原签名未复现（0；eb016 edited 5组均pass），但同类误报仍出现（SD15 pass_after_correction；0814 initial+after failed，标签Real/Not tampered/synthesis不受影响）；另有A/D1 misattributed_field/fabricated_value、C2 structured_region_citation检查器发现。Glide vvf、C2 44747未测局部属模型/策略行为。
6. **性能/BI分解/估算**：按真实墙钟 C均值相对A总墙钟3.8061×、批墙钟3.9323×（C1 3.8919×/4.0258×；C2 3.7240×/3.8430×）；D1相对A 1.7604×/1.7944×；图/h C均值183.88(批189.99)、D1 85.01(批86.65)、A 48.29。会话延迟(adjusted) A均值/P95/max 73.72/115.13/131.30s，C均值71.70/116.76/162.66s，D1 154.38/278.35/291.48s；Prefix命中C 75.55–75.96%、D 75.43%；GPU util C 95.6–95.7%、D 97.55%；峰值显存约39.1–39.9GB；KV max 59.4–75.3%；最大并发4、抢占0、队列≈0。BI on相对C：总墙钟2.162×、批墙钟2.1914×、decode单调用速率C/D 2.3088、decode时间总和2.3275×、system generation/wall 2.0956×、synthesis耗时2.0053×；而输出tokens1.0316×、输入tokens .9878×、调用数 .9986×、模型轮次 .9965×、格式重试6/7/8、截断5/7/8、重复5/7/8、结构修复0、PIM 5/7/7、prefill吞吐 .9726×、TTFT .958×、Prefix命中75.96/75.55 vs75.43%、队列0/抢占0/并发4相同——开销几乎全来自decode计算内核。200/1000图估算（总墙钟单图外推/单次启动稳态）：A 248.51/247.66min(4.14/4.13h) 与1242.53/1237.70min(20.71/20.63h)；C均值65.29/63.82min(1.09/1.06h) 与326.46/316.60min(5.44/5.28h)；D1 141.16/139.28min(2.35/2.32h) 与705.81/693.22min(11.76/11.55h)。
7. **七问结论**：①BI off加速显著但鉴伪/可复现性未兼顾（C总体49/60 vs A53/60、定位更低、运行间标签仅49/60一致），只适合速度优先开发试验；②BI on完全保留§14.164可复现性（D1/D2逆序12/12全维度一致+跨实验D1 12/12），仅12张重复复验；③BI后总体准确率下降在60图持续（48 vs53）、局部准确率下降不持续（37 vs37；其余48张D1反而略高），定位退化持续但幅度较小（bbox .3906 vs .4608、hit .5 vs .6111、Tampered-only hit .9 vs1.0），固定后端偏移存在；④后端改变模型轨迹/部分专家复核（PIM 4/5/7/7、充分证据未采纳0/3/2/1）与报告内容，但未破坏证据链/prompt一致性/报告生成，synthesis完成率差异来自Glide vvf标签路径与模型行为而非工程损坏；⑤正式科研评测暂继续A串行（D为可复现加速候选但需接受固定偏移/更大样本；C不适合正式），日常开发批量探索可用C、需完全确定时用D或A；⑥有条件值得开展200图，优先A vs D配对（C性价比低），先确认AD-1残留与是否接受D偏移，本轮不做；⑦§14.163工程修复具备带AD-1已知问题合并条件（若要求零已知误报则先修AD-1），加速实现尚不具备替换正式默认并入main条件；本轮不合main/不切默认/不做200图/策略迁移/SFT。
8. **测试与交付**：无生产代码改动；`python -m py_compile scripts/run_14165_60.py scripts/analyze_14165_60.py`通过；全量 `pytest -q` **1993 passed, 6 skipped, 2 warnings in 74.68s**（退出码0）。交付目录 `sft_data/inference_acceleration_14165_20261221/`（README、run_config、environment_report、samples/d2清单、expert_cache、A_serial/C1/C2/D1/D2全量records/traces/perf/log、logs、analysis三张核心表+完整报告+逐图CSV/JSON+稳定性/性能/AD1/历史/差异案例）；更新 `plan.md`、`KNOWN_ISSUES.md` §AE、`claude_operation_log.md`；提交并推送 `codex/deep-inference-acceleration`，校验 origin/main 未变，等待复核。
9. **后续安排（本轮仅记录，不实施）**：1) 先修/复核AD-1同类证据检查残留误报（C1 0814），确认是否接受D相对A固定偏移；2) 若批准，优先开展200图A vs D配对验证（可含C小样本稳定性，不做C全量多轮）；3) 评估BI decode内核/配置优化（保持可复现）；4) 仍保留§14.145–§14.155策略迁移、新200图独立泛化、SFT后续路线，待用户复核后决定；5) 保持正式默认A，不合并main，不自动启动后续实验。

## §14.166 修复AD-1后原200图 A/C/D 深判三组完整对照（设计计划，2026-12-21，分支 `codex/deep-inference-acceleration`，基于 `4a0d211f`，不合 main）

1. **目标与边界**：先修复 §14.164/§14.165 遗留 AD-1 证据检查器逗号子句主语/专家归属/数值字段绑定误报；随后严格使用 §14.142 正式锁定的原200图清单（`sft_data/base200_full_comparison_14142_20261216/samples_200.json`，sha256 `1801031b…`）开展 A/C/D 三组完整深判对照；结合 H1（§14.112 历史自主深判）与 H2（§14.142 正式 main 自主深判）及 §14.142 七组结果横向分析，确定后续正式深判推理后端。不使用新上传的 `dataset/benchmark200_v2_preview.zip`；不合并 main、不切换正式默认、不开展新200图/历史策略迁移/SFT。
2. **AD-1修复范围**：仅修改 `utils/evidence_ledger.py` 中检查器逻辑：①逗号分隔子句中显式点名专家（即使该子句本身不是结果断言）更新后续子句专家主语；②候选ID列表（如`c1、c2、c3`）不再被逗号/顿号拆散；③括号内解释性候选ID不缩小前一句候选列表范围；④“响应未达 0.75 或可靠性未达 0.60”等合法强候选规则阈值比较（含未达/未及/不满足等否定比较词，及“候选响应高于0.75”这类隐含规则阈值比较）不再误判为测量值/错误候选字段。其他鉴伪策略、控制器规则、提示词、专家/阈值均不变。新增 `tests/test_engineering_fixes_14166.py`，离线覆盖§14.164 C1 eb016、§14.165 C1 SD15与MNW0814真实trace，并保留真实虚构数值/错误专家归属/错误候选反例；重跑 `scripts/validate_14163_offline.py` 与相关单测、全量单测。
3. **历史200图核对**：H1=§14.112历史自主深判（`reference_14112/per_image.json/summary.json`，与H2共用同一锁定200图清单/样本ID/顺序/真值；历史配置 176b0368、RTX4090、deep prompt40758/1024、无独立synthesis）；H2=§14.142正式main自主深判（`per_image.json`/`summary.json`中G_auto_deep；配置 main 5d8e603a、3工具deep 2048+独立natural_report_v3 synthesis 1024、§14.142 v2.1口径）。确认两历史均覆盖200/200同ID同真值（Real80/Fake120；纯生成60/真实底图编辑40/生成底图再编辑20；局部编辑60/未编辑140）。历史结果直接复用不重跑，保留原始统计；H1/H2可逐图配对。H1/H2原始traces不在main时按需从历史分支 commit fc30a6d8 / §14.112 分支对象读取（只读）。
4. **专家缓存准备**：输入图片/掩码：main工作区缺失的40 MNW+40 Columbia图片及20 Columbia masks从历史分支commit `fc30a6d8`原样恢复100个文件（39MB；校验200图/60 mask全部存在）。PROBE缓存：合并历史§14.142 batch1–4 experts/probe_cache.json（来自fc30a6d8），200/200覆盖，与H2 per_image probe_score 200/200一致，保存到实验目录 `expert_cache/probe_cache.json`；TruFor/PIM：复用 `sft_data/five_dataset_200_20261208/cache/{trufor_raw,pim_raw}`，用当前专家cache_key核对200/200命中、TruFor权重sha/recipe与当前一致、PIM key含当前权重sha；记录与H2 per_image的微小数值/量化差异（TruFor max~3.2e-4、PIM高响应面积max~3.1e-5），验证文件 `expert_cache/verification.json`。A/C/D共享同一probe/trufor/pim缓存（模型仅主动调用时读取对应证据），不改写测量。
5. **本轮三组与分批**：A=Transformers原始串行（runtime baseline,c1,release per_sample,不使用实验性Prefix Cache；同一进程加载权重一次连续处理4批）；C=vLLM0.35独立环境 `/root/autodl-tmp/vllm_env_14164` c4、`VLLM_BATCH_INVARIANT=0`、Prefix Cache开、FLASH_ATTN、gpu_mem_util .78、max_model_len65536、max_num_batched_tokens8192、mm_processor_cache_gb4.0、limit_images16、seed0（每组独立fresh server，4批连续复用同一服务）；D=同C但`VLLM_BATCH_INVARIANT=1`（独立fresh server连续4批）。保持Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy temperature=0 non-thinking、调查2048/synthesis1024、相同提示词/工具协议/专家权重阈值/候选投递/FIRST LOOK/LAST CHECK/结案检查/独立synthesis/§14.163修复及本轮AD-1修复/JPEG-q95/匿名路径。批次固定：batch1=1–50、batch2=51–100、batch3=101–150、batch4=151–200（`samples_batch1..4.json`），按A1–A4→C1–C4→D1–D4共12批600次完整深判会话；支持样本级断点续跑；每批保存完整records/traces/配置/性能日志并更新 progress.md、阶段统计CSV/JSON与阶段横向比较；每组完成自动提交并推送（网络失败保留本地提交继续评测）。
6. **分析口径与交付**：H1/H2/A/C/D五组深判横向（总体/局部/联合/空间定位/5数据集/4图片类型/弃权单列/非弃权准确率/专家测量覆盖率/已测正确率/Uncertain组合/Uncertain保留框）；专家自主调用与裁决过程（PROBE/TruFor/PIM次数、首调、单双三/完整路径、PIM复核、平均调用/轮次、LAST CHECK触发/补测、主动vs反馈后补测、格式重试/截断/重复/结构恢复、证据检查失败/标签冲突/预算耗尽、独立synthesis完成率；重点分析后端对自主选专家、强证据采纳、双专家同区裁决、PIM挽回漏检/减少误报、模型因肉眼未见编辑否决证据、额外调用收益/成本）；逐图配对比较 H1-H2、H2-A、A-C、A-D、C-D（双方对/错、对→错/错→对、正确↔弃权、错误↔弃权、局部/bbox变化；McNemar精确检验+配对bootstrap CI；关键样本结合对话/工具证据/最终报告分析第一次分歧，区分固定后端偏移/运行波动/专家误判/模型采纳融合/控制器结案/格式证据异常；C单次不能确认波动时结合§14.162–§14.165重复性数据，不直接归因固定退化）；历史七组（§14.142 A_probe/B_trufor/C_pim/D_fixed_dual/E_fixed_triple/F_fast/G_auto_deep）扩展横向对照（加入H1/A/C/D；单专家不适用字段N/A；耗时区分历史GPU/缓存/后端与本轮RTX4090）；性能与资源（总墙钟/启动/实际批处理/单图摊销/图每小时/会话延迟均值P50P95max/输入输出tokens/TTFT/prefill/decode/Prefix命中/KV占用/GPU util/峰值显存/调度等待/抢占/长尾/synthesis/相对A真实墙钟加速；按200图实测估算1000图，区分缓存测量与真实在线专家）。交付独立实验目录 `sft_data/inference_acceleration_14166_20261221/`（清单/4批、AD-1修复与回归、三组完整records/traces/logs、progress.md与阶段统计、五组深判对照表、历史七组扩展表、逐图CSV/JSON与配对统计、专家/采纳分析、代表性改判案例、性能资源报告、完整中文 `EXPERIMENT_REPORT.md` 回答9问）；更新plan.md/KNOWN_ISSUES.md/claude_operation_log.md并保留完整历史问题清单，完成后提交推送等待复核。

### §14.166 实施与结果（2026-12-22 完成，未合并 main，等待复核）

- **AD-1修复与验证**：`utils/evidence_ledger.py` 按计划修复逗号/顿号子句专家主语、候选列表保护、括号解释性候选、合法强档阈值比较；新增 `tests/test_engineering_fixes_14166.py` 5项；`validate_14163_offline.py` 30/30 FP消除/0 unresolved；全量 `pytest -q` 1998 passed, 6 skipped, 2 warnings（72.61s）；历史 eb016/MNW0814/SD15 trace defect=0。提交 `bb01f818`。
- **200图完整运行**：使用原 §14.142 `samples_200.json` 原顺序4×50，按 A1–A4→C1–C4→D1–D4 完成600/600会话，0推理失败/0服务异常/0 OOM（A 200、C 200、D 200；每批50/50，failures=0）。A总墙钟15836.123s（批15832.631s，模型加载8.81s，GPU均值93.11%/峰值29317MB）；C总墙钟3772.975s（冷37.06s/批3733.781s，Prefix server命中76.45%，GPU均值97.89%/峰值40277MB，KV max63.56%，最大并发4）；D总墙钟7695.762s（冷50.077s/批7642.629s，Prefix 76.20%，GPU均值98.78%/峰值40187MB，KV max67.88%，并发4）；相对A总墙钟加速C 4.197×/批4.240×、D 2.058×/批2.072×。本地提交：A `9ffe9547`、C `9a13d393`、D `372f24c7`；C提交时网络恢复推送成功含A；D推送GnuTLS失败保留本地，最终文档提交重试。A首次orchestrator提交因`.gitignore logs/`失败已用显式反忽略+手动提交修复，不影响评测。
- **五组核心结果（H1/H2/A/C/D，200图同真值口径）**：总体正确156/150/162/156/160（Acc .780/.750/.810/.780/.800；BalAcc .781/.742/.812/.777/.802；F1 .838/.843/.857/.844/.856）；总体弃权17/25/16/17/15。局部正确125/125/130/128/127（Acc .625/.625/.650/.640/.635；TP28/33/35/29/30，FP12/11/10/13/8/140，F1 .560/.635/.667/.569/.612）；联合正确111/109/115/114/113。全部编辑bbox IoU .3196/.3833/.3600/.3355/.3320；mask .2732/.3446/.3233/.2996/.2908；hit .4167/.5167/.5000/.4333/.4500；真Tampered定位bbox .6848/.6717/.6035/.6941/.6640、hit .8929/.9091/.8286/.8966/.9000；Uncertain保留框几乎无（有框n 0/1/1/0/0）。
- **配对统计与核心结论**：H2→A总体150→162（Δ+6pp，McNemar p=0.029，CI[+1,+11]pp）显著，局部125→130(p=.609)/联合109→115(p=.497)/bbox .383→.360(p=1.0 hit)不显著；H1→A总体156→162(+3pp,p=.286)、局部125→130(p=.625)不显著。A→C总体162→156(Δ-3pp,p=.210)、局部130→128(p=.883)、联合p=1.0；A→D总体162→160(Δ-1pp,p=.824,CI[-5.5,+3.5]pp)、局部130→127(Δ-1.5pp,p=.804)、联合p=.894、bbox .360→.332(CI[-9.7,+3.6]pp)不显著；C→D总体156→160(p=.541)不显著；均CI较宽不能证等价。A-D 27总体/74局部/26 bbox变化，113/115变化样本首调prompt一致call0即输出分歧（结合§14.164/165 BI on 12/12确定性→固定后端偏移）；C-A 105/106首调prompt一致call0分歧且C历史重复性49/60标签、raw/token0/60（BI off不确定性+C/D共享vLLM偏移21例）；C/D 110/113同prompt call0分歧。
- **专家/采纳/过程**：调用A/C/D=411/410/412（均2.055/2.050/2.060；H2 417/2.085、H1 532/2.660）；首调PROBE/TruFor A189/11、C193/7、D194/6，PIM全部第三位after_trufor（A22/C17/D18，H2 24，H1 134）。LAST CHECK触发A193/C191/D195，补测A186/C190/D192；格式重试/截断/重复/结构修复A22/22/22/0、C22/22/22/0、D18/18/18/0；证据非pass A6/C6/D4（failed4/4/3，pass_after2/2/1；finding kinds以unsupported_rule_threshold/fabricated_value/misattributed_value等阈值措辞/字段误报为主，残余问题记AF-1）；vvf=0、budget耗尽=0；独立synthesis完成A/C/D=200/200。强候选未采纳真编辑H2/A/C/D=7/6/9/8；TruFor高响应高可靠子集n57真编辑31检出A24/D23/C21/H2=22；双专家同区n109真编辑50检出A33/D28/C28/H2=31；PIM调用子集正确率低且H2 pre/post仅2局部改变/0 verdict改变。
- **历史七组扩展**：单专家A_probe overall147、B_trufor local163(TP39/FP16，图级阈值口径非Agent裁决)、C_pim N/A；固定双D_fixed_dual overall161/local150(calls400均2)、固定三E_fixed_triple overall153/localTP43/FP38(calls600均3)、快判F_fast overall160；自主深判A/C/D相对PROBE总体提升(+15/+9/+13)，但局部准确率低于TruFor阈值规则/固定双（未编辑弃权35 vs12），相对固定三节省约31%调用且FP远低(10/13/8 vs38)但编辑召回较低(35/29/30 vs43)，vs快判总体增益有限（A+2、D持平、C/H1/H2低）而增加局部/定位/证据链/独立synthesis/拒答。
- **交付与建议**：`sft_data/inference_acceleration_14166_20261221/` 已保存 README、原始清单/4批、`AD1_FIX.md`、`AD1_OFFLINE_REGRESSION.{md,json}`、A/C/D完整records/traces/perf/GPU、progress/stage_stats、`analysis/EXPERIMENT_REPORT.md`（9问回答）、`five_group_comparison.*`、`seven_group_extended.*`、`per_image.*`、`paired_stats.*`、`paired_changes_by_sample.csv`、`case_attribution_stats.json`、`behavior_adoption.*`、`performance_resources.*`、`cases.md`、`analysis_summary.json`；`run_config.json` execution completed。结论：正式科研评测首选A；若接受固定输出偏移D可作唯一可复现vLLM候选（2.06×），C仅日常开发探索（4.20×不可复现）；§14.163+AD-1建议带残余说明合并main（本轮未合，不切正式默认），vLLM仅可作可选默认关闭实验后端；后续优先强证据采纳/融合、未编辑局部弃权校准、定位、PIM门控与难例数据集。未做：合并main、切正式默认、新200图、§14.145–§14.155迁移、SFT。

## §14.167 推理加速与 AD-1 修复合入 main 及正式推理运行配置（2026-12-22，main，完成）

1. **合并范围与 Git 状态**：基于当前实验分支 `codex/deep-inference-acceleration` 最新提交 `a27f8a11`（包含 §14.160–§14.166 实验代码/记录、推理加速实现、AD-1 修复 `bb01f818` 及测试）与当时最新 `main` `da93ce5e`，在 main 上以 `--no-ff` 合并生成合并提交 **`e1ce50c5`**（`merge(plan-14.167): merge deep inference acceleration and AD-1 fixes into main`），无 PR。唯一冲突为 `claude_operation_log.md`：保留 main 侧 §14.143–§14.155 与 §14.160 回填补记，并完整保留分支侧 §14.160–§14.166 详细记录。保留原实验分支 `codex/deep-inference-acceleration`（本地/远端均未删除）。
2. **正式推理运行配置**：新增/整理命名配置与统一启动入口（commit `e12c9366` + 文档）：
   - `mllm/runtime_profiles.py`：保留 `default_serial`、`fast_batch_c6` 原参数不变；新增 `DEEP_PROFILES`/`resolve_deep_profile_name` 及 `deep_serial_a`（A）、`deep_vllm_c`（C）、`deep_vllm_d`（D）。A=`mode=deep, runtime=baseline, release_mode=per_sample, concurrency=1, prefix_cache=False`；C/D=`runtime=vllm_http, concurrency=4, vllm_version=0.35.0, vllm_bin=/root/autodl-tmp/vllm_env_14164/bin/vllm, enable_prefix_caching=True, attention_backend=FLASH_ATTN, max_model_len=65536, gpu_memory_utilization=0.78, max_num_seqs=4, max_num_batched_tokens=8192, limit_images=16, mm_processor_cache_gb=4.0, seed=0`，C `batch_invariant=False`（`VLLM_BATCH_INVARIANT=0`），D `batch_invariant=True`（`=1`）。
   - `scripts/run_perf_14156.py`：`--profile` 仅允许 Transformers 侧 `default_serial`/`fast_batch_c6`/`deep_serial_a`；不传 profile 默认仍为原串行 `runtime=baseline/release_mode=per_sample/concurrency=1`，`--mode` 仍必需；`fast_batch_c6`（shared_batch/concurrency6）保持原配置。
   - `scripts/run_vllm_14160.py`：新增显式 `--batch-invariant`/`--no-batch-invariant`（设置服务进程 `VLLM_BATCH_INVARIANT=1/0` 并记录 run_meta/server log）与 `--attention-backend`（正式配置用 `FLASH_ATTN`）；保留原默认行为与旧实验脚本兼容。
   - 新增 `scripts/run_deep_profile.py`：正式深判 A/C/D 统一启动入口，支持 `--profile {A,C,D,deep_serial_a,deep_vllm_c,deep_vllm_d}`、`--samples/--out/--probe-cache/--cache-dir/--arm/--max-samples/--real-experts/--expert-reserve-gb/--dry-run` 等；仅导入标准库与纯配置，不导入 vLLM，未安装 vLLM 的环境仍可使用 A（`main.py` 默认入口/`deep_serial_a`）。新增 `docs/development/FORMAL_RUNTIME_CONFIG_14167.md` 并在根 `README.md` 记录正式命令；`tests/test_runtime_profiles_14167.py` 与更新后的 `tests/test_runtime_profiles_14159.py` 共13项通过。
   - 三种配置与快判共享既有鉴伪策略、专家工具池、提示词、控制器、证据校验（含 AD-1）和独立 synthesis；未改提示词/调查流程/裁决逻辑；不迁入 §14.145–§14.155 策略改动。
3. **实际启动命令（正式）**：
   - 单图交互 A（默认，不变）：`FORENSIC_ALLOW_GPU=1 python main.py --image <image_path> --mllm qwen`
   - 批处理 A：`FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile A --samples <samples.json> --out <out_dir> --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>`（等价 `scripts/run_perf_14156.py --profile deep_serial_a ...`；不传 profile 仍为原串行默认）
   - C：`FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile C --samples <samples.json> --out <out_dir> --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>`（等价显式 `scripts/run_vllm_14160.py --mode deep --runtime vllm_http --concurrency 4 --vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm ... --no-batch-invariant --attention-backend FLASH_ATTN --enable-prefix-caching ...`，详见正式配置文档）
   - D：同 C 将 `--profile C` 改为 `--profile D` / `--no-batch-invariant` 改为 `--batch-invariant`
   - 快判批量（保持现有）：`FORENSIC_ALLOW_GPU=1 python scripts/run_fast_batch_c6.py --samples <samples.json> --out <out_dir> --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>`（`fast_batch_c6`：`shared_batch/concurrency=6` 不变；快判默认原始串行命令不变）
4. **§14.166 正式对照结果记录（原200图复用，不重新评测）**：
   - A：总体 162/200，局部检出 35/60，局部误报 10/140（基线1.00×）。
   - C：总体 156/200，局部检出 29/60，局部误报 13/140，吞吐加速 4.20×。
   - D：总体 160/200，局部检出 30/60，局部误报 8/140，吞吐加速 2.06×。
   完整证据见 `sft_data/inference_acceleration_14166_20261221/analysis/EXPERIMENT_REPORT.md` 等。
5. **AD-1 状态**：标记为 **已修复**（commit `bb01f818`，随分支合入 main `e1ce50c5`）：连续候选 ID、阈值比较与实测值区分、括号内候选作用域、跨分句专家归属；新增 `tests/test_engineering_fixes_14166.py` 与 §14.163 离线回归 30/30；合入后相关测试通过（见验证）。
6. **保留的已知问题**：
   1. 不同推理后端存在逐图裁决差异：A 与 D 有 27 张总体标签、74 张局部标签发生变化；BI 改善重复推理稳定性，但不保证与 Transformers 输出一致。
   2. 加速配置下局部检出有所下降（C 29/60、D 30/60 vs A 35/60）。
   3. 深判首调仍高度集中于 PROBE，PIM 主动调用率较低，局部强证据采纳仍有改善空间。
   - 另按 §14.166 保留检查器阈值措辞类边界残余观察项（`KNOWN_ISSUES.md §AF-1`，非本轮改动）。
7. **后续计划（仅记录，不执行）**：复盘 §14.145–§14.155 深判策略实验 → 优化自主调查与局部证据融合 → 新 200 图跨领域评测 → 冻结 SFT Base → 开展 SFT 和千图横向评测。
8. **验收与边界**：合并前/后运行相关回归测试与完整测试；默认串行入口 `python main.py --help` 正常、A/C/D/快判启动入口 `--dry-run` 输出正确；复用 §14.166 结果未重跑任何批量评测。验证：专项 **116 passed**（profiles/AD-1/evidence/vLLM client/prefix cache），全量 `pytest -q` **2005 passed, 6 skipped, 2 warnings in 81.36s**（退出码0）；`py_compile` 通过。未合并 main 之外分支/未迁入 §14.145–§14.155、未调整提示词/调查流程/裁决逻辑、未开展新评测/SFT；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未改动。完成后推送 main 并汇报合并提交/远端同步/测试结果/启动命令。


## §14.168 全量复盘 §14.145–§14.155 深判策略实验（复盘文档+迁移决策，2026-12-22，main @ f6316abe，完成）

1. **目标、基线与边界**：当前正式基线 `main @ f6316abe`；历史实验分支 `codex/deep-investigation-state @ 8c09384f`（共同祖先 `5b32d5cd`，57 个提交，§14.145–§14.155）。本轮只做代码阅读、已有实验结果分析和文档整理；**未修改运行时代码、未开展新评测/训练、未合并历史分支**。交付根目录 `DEEP_STRATEGY_REVIEW.md` 并更新本 §14.168 与 `claude_operation_log.md`；仅提交/推送本轮复盘文档，`dataset/benchmark200_v2_preview.zip` 保持未跟踪未改动。
2. **重算口径与核验**：真值取自 `samples_16.json`/`samples_60.json`/`samples_200.json` 的 `label`/`local_manipulation`/`mask_path`（不使用记录中被模型覆盖的 `local_manipulation` 预测字段）；原16⊂原60，原60与原200的 `sample_id` 交集为0，分表展示。统一使用 main `eval200_14142_common.regions_iou`（所有 `suspicious_regions` 取最优，edited_n 零填充平均，hit=bbox IoU≥0.1），替换历史分析的首框口径并记录差异（如 B60 首框 .4074/.3554/hit10 vs 统一 .4896/.4294/hit12；C60 .4776/.4109/hit11 vs .4874/.4246/hit12；D60 .4379/.3699/hit9 vs .4580/.3901/hit10；A200 .3600/.3233/hit30 与 §14.166 报告一致）。总体/局部/弃权/调用/PIM/轮次/格式/采纳等均已从原始 records 重算并与历史 summary 核对，除定位口径外计数一致。
3. **历史演进结论（§14.145–§14.155）**：§14.145 独立 tracker/abstention 为只读审计，回放60/60、33/33一致、smoke3零行为变化；§14.146 阶段分离+9轮（`FORENSIC_DEEP_SEPARATED_PHASES=1` 默认关）B16总体13/局部8、调用35→45、轮次5→7.375、PIM5→15、端到端约+75%；§14.147 双目标/动作一致 C16总体13/局部8、三工具16/16、局部前测4→12；§14.148 离线 PIM 必要性A5/B5/C5/D1/E0，贡献1有效3/3低价值6/4有害1（026 edited）/5有效未采纳2（67476、3aac）；§14.149 B60总体48、局部33、FP6/42、调用174、PIM54、三工具54、轮次6.833、vvf3；§14.150 首调策略 C16总体14/局部6、首调P/T/P 11/2/3、明确局部优先3/4，但局部TP4→2；§14.151 证据融合 D16局部5、强TruFor4/7、双同区4/7；§14.152 C60总体50、局部38、TP12/18、FP8/42、强TruFor64.7%、双同区65%、强总70%、PIM64新候选采纳10；§14.153 离线归因 C60 的8个FP（水印3、生成纹理3、自然图2）与 sub13 9轮 budget_exhausted 校验失败/synthesis跳过；§14.154 标签一致性/额外final-only修复使3冲突样本总体2/3→3/3、vvf1→0、synth2→3、轮次7→5；§14.155 D60总体48、局部30、TP10、FP6/42、局部弃权23、强总42.9%、格式重试21，空间校验触发8/纠正4/最终未解决2，67476恢复Tampered但63067/026 edited/016 edited退化。
4. **代码差异（9模块）**：main 无三阶段/独立tracker/双目标专用状态；main 已有 AD-1 `utils/evidence_ledger.py`、§14.163/14.164 `utils/parser.py`/`format_quality.py`、基础 `_local_tampered_overall_conflict`/`_final_validation_feedback` 与基础结构化引用检查、自然报告独立 synthesis、A/C/D 加速配置。分支新增 `investigation_state.py`/`abstention_reasons.py`、阶段 prompt/动作/9轮预算、`finish_investigation` 解析、双目标请求、`CANDIDATE_EVIDENCE_POLICY_CN_DEEP`/deep notes/`region_roles`、空间引用扩展与 `_bbox_relation`/`_spatial_facts_text` 等；分支基于旧 parser/client，缺 main AD-1/格式修复/加速，**禁止整体合并或旧文件覆盖**。逐模块与冲突见 `DEEP_STRATEGY_REVIEW.md §3`。
5. **统一对照与问题回答**：完整16阶段、60四组、§14.154三图、§14.166 200三组及采纳/PIM表见 `DEEP_STRATEGY_REVIEW.md §4`。关键结论：Q1 独立 tracker 无行为效果，阶段分离的覆盖/轮次变化来自提示+额外轮次+返回调查组合，且总体/局部无提升；Q2 首调行为改善（16图首调11/2/3→7/7/2、明确局部优先4/4、具体局部疑点代理77.3%/90%）但未转化检出（C60 50/38、D60 48/30 vs A60 53/42）；Q3 §14.151 强证据采纳/定位改善（44747、026 edited），但“无同区反证/双非强同区/PIM独立候选”规则过宽放大水印/生成纹理/自然图FP；Q4 §14.155 局部优先更多但更保守、结束语义+SR反馈+LC返回共同致局部弃权12→23、强采纳70→42.9%、格式21，63067重试后仍丢强候选/称未测量，026/016 edited降级，无法单次拆分SR与prompt因果；Q5 PIM有效阴性/同区支持/定位有正例（51724、0824、55762、67476）也有有害/无效重复（026、3aac；C60新候选64仅采纳10），应保留自主权但加价值门控而非全工具；Q6 §14.154可独立迁移，main仅基础门禁、无冲突优先/合并反馈/额外final-only/细审计，B类首优；Q7 SR事实校验可拆，D60纠正4/未解决2/误引用0但反馈需只修事实、不带降级/返回；Q8 §14.166问题对应：首调/固定TruFor/PIM少→§14.150/151首调与PIM价值门控（仅C类验证）；强证据采纳/局部弃权/定位→§14.151窄化规则+拆分SR+SFT校准；格式/一致性/预算→main §14.163/14.164+§14.154；当前200图vvf0/格式22/22，勿引入分支格式负担。
6. **迁移决策 A–E**：A保留 main A/C/D profiles、AD-1、§14.163/14.164、独立 synthesis、基础校验；B优先迁移 §14.154（首优）、§14.145只读tracker/abstention审计、§14.155拆分后纯事实空间引用校验（默认只读/重写、不改标签/不返回）；C单独验证 §14.151窄化证据融合、§14.150/151最小首调/Suspected Region提示、§14.148/150 PIM价值门控（及低优先双目标最小措辞）；D后续SFT解决水印/自然结构反证、强度阈值与可靠性、同区/独立/请求区区分、PIM价值与停止校准；E放弃默认三阶段9轮运行时、强制三工具/绝对确定PIM、§14.155整套结束语义+降级/返回触发、旧parser/client覆盖main。
7. **后续实施路线（仅记录，待确认后执行）**：新分支从最新 main 创建；第一轮纯工程（§14.154→§14.145只读→拆分SR，16图A/B+60回归，要求质量/FP/弃权/调用/轮次无回归）；第二轮策略单因素（首调最小提示→证据融合窄规则→PIM价值门控，各自16图杀停再60图）；第三轮新建与原60/200不重叠的新200跨域集、冻结SFT Base、在隔离高质量轨迹上SFT并按16→60→新200→1000图吞吐验收；坚持先工程后策略、控制器规则有界、保留模型自主性。
8. **交付与验证**：新增 `DEEP_STRATEGY_REVIEW.md`（§0–§9：结论、重算口径、演进、9模块差异、指标表、案例归因、Q1–Q8、A–E决策表、路线），更新本 plan §14.168 与 `claude_operation_log.md`。本轮未改运行时代码/提示词/配置，未跑新评测/训练，未触碰未跟踪 zip；文档提交与推送验证见 `claude_operation_log.md` 补记。


## §14.169 单独迁移 §14.154 最终标签一致性与预算分配修复（设计计划，2026-12-22，分支 `codex/deep-final-validation-budget`，基于 origin/main `0fcaa3d6`，不合并 main）

1. **目标与边界**：提高深判最终结案可靠性，减少 `local_manipulation=Tampered` 与总体非 Fake 标签冲突导致的重复复核、普通预算耗尽、校验失败和独立 synthesis 跳过；保持现有鉴伪策略、专家阈值、模型自主决策与调用权限不变。基于当前 main `state_machine/controller.py` 现有 `verdict_validation` 做差量迁移，参考历史分支 `codex/deep-investigation-state @ 8c09384f` §14.154（核心提交 `622ed0e5`）与 `DEEP_STRATEGY_REVIEW.md`。本轮不迁独立调查状态、阶段分离、空间证据扩展、首调策略和局部证据融合，不调专家阈值，不做 SFT/新200图，不合并 main。
2. **代码修改设计**：
   - **最终标签一致性优先**：每次接收正式 verdict（普通裁决、末轮裁决及强制结案路径）检查“局部 Tampered ⇒ 总体 Fake；总体 Fake 可配任意局部标签”；检查独立于 LAST CHECK 开关与证据状态去重；在 LAST CHECK/覆盖复核投递之前优先处理；若无剩余普通预算则延后到额外 final-only 轮。
   - **合并结案反馈**：冲突时优先构造最终标签一致性反馈（说明冲突字段、逻辑关系、四点规则：总体 Fake 允许局部编辑单独成立；PROBE 低分不否定局部；真实底图+局部 Tampered 仍总体 Fake；有充分证据应保留局部并修总体，不能仅为一致无依据降级），将同轮其他必要结案复核反馈（coverage/local_closing/候选排除/closing_gap 等，排除重复标签冲突条目）与 certainty 反馈合并一次投递，标记复核项 `merged_into_final_validation`，避免重复消耗轮次。
   - **最终修正预算**：普通预算有余量用现有轮次修正；普通轮次耗尽（含末轮冲突、强制结案 closing_turn 冲突）后，若最终 verdict 仍有标签冲突，允许额外一次 final-only 修正：只输出正式裁决，禁止工具调用/不重开调查/不增加普通上限；额外轮仍失败（持续冲突/无可解析 verdict/非法标签/请求工具/缺 report）时保留模型原始输出及修正输出，明确 `verdict_validation_failed` 与 failure_reason，控制器不静默改标签。
   - **审计字段**：参考 §14.154 增加 `local_downgrade_audit`（修正前后局部标签、reasoning/report、局部证据快照、是否无依据降级分类）、`turn_accounting`（普通轮次/强制结案轮次/额外最终修正轮次/实际总轮次/预算/触发原因/校验状态）、`verdict_validation.corrected_calls_requested/executed` 与 `extra_final_only`（before/after/output/feedback/calls_requested/executed/status/failure_reason）；审计只记录，不影响裁决。
   - **保留 main 能力**：不改 AD-1 `utils/evidence_ledger.py`、§14.163/14.164 格式解析修复、证据引用校验、独立 `natural_report_v3` synthesis、A/C/D 推理配置和快跑路径。
3. **工程验证**：新增适配 main 的 `tests/test_final_validation_budget_14169.py`，覆盖正常合法裁决直接通过/不耗额外轮、剩余预算冲突合并反馈、末轮冲突一次额外 final-only、强制结案冲突、额外修正仍冲突/格式错误/请求工具、LAST CHECK 关闭或去重后仍校验、局部无依据降级与合理重判审计；并复用已有记录离线回放确认合法裁决不额外触发修正。运行相关及全量 pytest。
4. **三阶段验证计划**：
   - 第一阶段：原 3 张冲突样本（`columbia__canong3_kodakdcs330_sub_13__edited`、`columbia__canong3_kodakdcs330_sub_18__edited`、`eb_gen_016_letter_style_real__edited`）A 串行 main A0 vs 修复 A1，同模型/输入/专家缓存/解码；逐轮展示原始裁决、冲突、LAST CHECK 反馈、修正动作、预算、最终标签与 synthesis；若 main 不复现历史冲突则用历史原始输出回放并区分真实推理/离线回放。
   - 第二阶段：第一阶段通过后自动继续原 16 代表样本 A0 vs A1 A 串行，比较总体/局部判对、检出、误报、弃权、both-correct、IoU、调用、轮次、格式重试、标签冲突、校验失败、额外修正与 synthesis 完成率，逐图分析变化样本。
   - 第三阶段：16 图通过后自动继续原 60 图正式 D 配置（vLLM 0.35、c4、Prefix Cache 开、Batch Invariance 开、正式 D profile）D0 vs D1，两批各30，保存 records/traces/进度日志/阶段统计；补充总墙钟、吞吐、P50/P95 延迟、峰值显存、额外修正耗时；A0/A1 与 D0/D1 分别组内配对。
5. **交付**：分阶段提交并推送当前分支；更新 `plan.md §14.169`、`KNOWN_ISSUES.md`、`claude_operation_log.md`，保存逐图对照、典型案例、完整实验报告；完成后回答迁移是否成功、冲突/预算是否解决、是否无依据降级、正常样本影响、额外轮触发/挽回次数、串并行情况、是否建议合入 main；遇运行错误/系统退化/修复失败先报告。


### §14.169 第一阶段结果：3 张历史冲突样本 A0/A1（2026-12-22，完成，通过）

- **真实推理（非离线）**：正式 A 串行 `deep_serial_a`，A0=main `0fcaa3d6` 轻量 worktree、A1=修复分支；同 `samples_3.json`（sub13/sub18/eb016 edited，来自正式 60 manifest）、同 probe_cache（`sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json` sha `b539b2a2…`）/baseline60 TruFor+PIM缓存、同模型 BF16 greedy。A0 墙钟 215.449s、A1 211.951s；峰值显存均 24.135GB。
- **真实结果**：A0/A1 均 3/3 `Fake/Tampered`、both-correct 3/3、编辑检出 3/3、总体/局部弃权0、校验失败0、局部降级0、额外修正0、synthesis 3/3 completed；调用总数均5、均调用1.667、均轮次3.333、格式重试/截断均1/1（sub13 turn2 一次 repetition_degenerate 重试，两臂一致）。当前 main 真实推理未复现历史旧冲突；A1 正常合法路径零额外轮次/零额外调用，新增审计字段 `turn_accounting`/`extra_final_only` 存在（extra used=false）。
- **历史原始输出离线回放（非真实推理）**：`scripts/replay_historical_validation_14169.py` 用 §14.152 旧冲突输出（sub13/eb016）连续5次（turn2–6）再喂 §14.154 修正输出（turn7），sub18 用正常合法裁决；mock专家+scripted client，不加载模型权重。A0 main 回放：sub13 经旧 LAST CHECK/证据检查/旧门禁7轮偶然转 Fake/Tampered（1条旧校验反馈、无优先/审计/extra），eb016 6轮 `budget_exhausted` 失败、synthesis跳过（未达新要求）。A1 fixed 回放：sub13/eb016 自 turn2 起优先四点合并校验反馈（各4条）、`pass_after_correction`、保留局部 Tampered、`local_downgrade_audit=null`、无非法工具执行；回放中第6冲突轮后历史输出 fabricated evidence 触发证据检查重写，extra_final_only used=false（额外 final-only 由新增单测覆盖末轮/强制结案路径）；scripted client 无 synthesis 接口，回放不用于评价 synthesis。
- **阶段判定**：合法、无局部无依据降级、无重复反馈/非法调用、真实推理 synthesis 全部正常；符合要求，自动进入第二阶段原16图 A0/A1 串行。产物 `sft_data/final_validation_budget_14169_20261222/stage1_three_samples/{A0,A1,replay_main_A0.json,replay_fixed_A1.json,analysis/{comparison.json,turn_timeline.json,report.md},historical_conflict_replay_inputs.json}`。


### §14.169 第二阶段结果：原 16 代表样本 A0/A1 串行对照（2026-12-22，完成，通过）

- **配置**：A0=main `0fcaa3d6` 轻量 worktree，A1=修复分支；`samples_16.json`（§14.146–§14.151 原16清单），正式 A 串行 `deep_serial_a`，同模型/解码/专家缓存/probe_cache。A0 墙钟 1183.758s、A1 1184.753s；峰值显存均 26637.1MB（26.04GB）；failures 均0。
- **质量**：A0/A1 完全一致：总体 14/16（.875）、总体弃权2、Real FP 0；局部 8/16（.500）、编辑检出4/8、编辑弃权3、未编辑FP 0/8、未编辑弃权4、局部弃权7、局部F1 .6667、both-correct8/16；bbox IoU .3764、mask IoU .3096、hit4；配对总体 both_correct14、only_A0 0、only_A1 0、both_incorrect2（局部 both_correct8/both_incorrect8；both 8/8），McNemar p=1.0（总体/局部/both 均无变化）。
- **行为/工程**：A0/A1 完全一致：首调 PROBE14/TruFor2；调用路径 probe/trufor 14、trufor/pim/probe 1、trufor 1；单/双/三工具1/14/1；专家调用总数32（均2.0）；平均轮次4.812（P50 5、P95 7）；格式重试2、截断1；verdict_validation 全部 pass、校验失败0、标签冲突纠正0、额外final-only0、局部降级0；独立 synthesis 16/16 completed（100%）。**变化样本0**：正常合法裁决路径未受影响，无新增轮次/调用/重试/降级。
- **阶段判定**：16图验证通过；A1正常合法样本完全不受影响，零标签冲突/校验失败/额外轮；自动进入第三阶段原60图正式D配置 D0/D1。产物 `sft_data/final_validation_budget_14169_20261222/stage2_16/{A0,A1,traces,analysis/{summary.json,per_image.csv,per_image.json,changed_cases.json,report.md,cases.md}}`。


### §14.169 第三阶段结果与总验收：原60图正式D配置 D0/D1（2026-12-22，完成，通过）

- **配置/覆盖**：正式 `samples_60.json` sha `654cee…` 拆两批30（batch1 sha `8132ae53…`、batch2 sha `8923e017…`，顺序不变）；vLLM 0.35 `/root/autodl-tmp/vllm_env_14164` c4、FLASH_ATTN、Prefix Cache开、`VLLM_BATCH_INVARIANT=1`、max_model_len65536/gpu_util.78/max_num_seqs4/max_num_batched_tokens8192/limit_images16/mm_cache4.0/seed0；D0=main `0fcaa3d6` 轻量 worktree，D1=修复分支；每组 fresh server 连续30+30，同probe_cache/baseline60缓存/模型/解码。D0 冷启动50.073s、总墙钟2539.667s（batch1 1237.594s/batch2 1250.447s），D1 冷启动58.074s、总墙钟2550.064s（batch1 1235.824s/batch2 1254.847s）；各60/60记录、0 failures、60 traces；每批 records/traces/run.log/progress/stage_stats/perf/GPU samples 保存完整。
- **质量/行为**：D0→D1：总体48→49（.800→.8167，+1）、总体弃权7→6、Real FP 2/24不变、Fake检出30→31；局部37→37、编辑检出10/18、编辑弃权5、未编辑FP3/42、未编辑弃权12/42、局部弃权17、局部F1 .6452、both33/60、bbox/mask IoU .3906/.3376、hit9 均不变；首调PROBE/TruFor/PIM 56/4/0、单/双/三4/49/7、调用总数123（均2.05）、平均轮次4.783（P50 5/P95 6）、格式重试/截断8/8 均不变。verdict_validation D0 pass59+failed1→D1 pass59+pass_after_correction1；校验失败1→0；额外final-only使用0→1且resolved1；局部降级0；synthesis 59→60（完成率98.33%→100%）。配对总体both_correct48、only_D0 0、only_D1 1、both_incorrect11（McNemar p=1.0）；局部/both无变化。原始输出核对：59/60样本 `model_calls.raw_output` 与 `synthesis_output_text` 两臂完全一致。
- **唯一变化案例**：`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（真值Fake/Not tampered）。D0/D1前5轮相同（probe→trufor→pim；turn6 输出 Uncertain/Tampered，PIM c1 bbox [203,59,820,1000] mean0.8376）。D0 普通6轮耗尽后旧门禁在turn7记录 failed reason=budget_exhausted、最终 Uncertain/Tampered、vvf=true、synthesis skipped_invalid_verdict；D1 记录 pending_extra_final_only，合并同轮 local_closing 等反馈并执行唯一一次 final-only turn7（无工具、耗时27.979s），模型输出 Fake/Tampered，pass_after_correction、失败false、synthesis completed；turn_accounting normal6/forced0/extra1/total7，corrected_calls_requested=[]/executed=false，local_downgrade=false、无 local_downgrade_audit。总体因局部逻辑一致修为正确；局部仍 Tampered（真值Not tampered）→逻辑一致性非局部事实校准。
- **性能/资源**：D0/D1 吞吐 .02363/.02353 sessions/s（1.418/1.412/min）；会话延迟 mean/P50/P95 154.274/146.966/276.809 vs 154.139/146.334/276.959s；模型调用延迟P50/P95 21.6283/56.3520 vs 21.6428/56.2564s；TTFT P50/P95 .4526/2.2139 vs .4451/2.2256s；峰值显存均38.394GB；GPU利用率mean97.48/97.08%、P95100%；final-protocol调用各10次总耗时386.578/373.279s；额外final-only仅1次27.979s（约D1墙钟1.10%）；组墙钟D1-D0 +10.397s。
- **总验收结论**：§14.154 修复已独立迁移至 main 当前 `verdict_validation` 管线；专项11项、相关73项、全量2017 passed/6 skipped；660条已有记录离线回放0冲突0额外轮；真实运行158会话（A0/A1阶段1 6+阶段2 32、D0/D1阶段3 120）0 failures；序列正常样本零影响（16/16与59/60 raw/synth一致）；额外final-only真实触发1次、挽回1次失败；无局部无依据降级/非法调用；建议合并进正式main（待用户复核）。产物 `sft_data/final_validation_budget_14169_20261222/{REPORT.md,stage3_60/{D0,D1,analysis,...},engineering/offline_replay.json}`。


### §14.169-main 合并记录：§14.169 合入 main（2026-12-22，main 完成）

- 合并分支 `codex/deep-final-validation-budget @ 97428706` 到最新 `origin/main @ 0fcaa3d6`，采用 `--no-ff` 合并提交 `6f293dee`；保留原实验分支 `codex/deep-final-validation-budget`（97428706，本地与远端均保留）。
- 带入内容：最终标签一致性优先校验/同轮反馈合并、普通预算耗尽后的单次额外 final-only 修正、`local_downgrade_audit`/`turn_accounting`/纠错调用记录、对应测试与三阶段实验结果/报告/文档。
- 复用 §14.169 验证结果：专项 42 passed（本合并后复核关键测试文件；此前专项73 passed）、全量 `pytest -q` **2017 passed, 6 skipped, 2 warnings in 84.98s**；未重新开展任何模型评测。保留 Glide 总体修正成功但局部仍误报的问题（真值 Fake/Not tampered；D1 修正后 Fake/Tampered，总体对、局部仍错），供后续证据采纳优化与 SFT 使用；详见 `DEEP_STRATEGY_REVIEW.md`、`sft_data/final_validation_budget_14169_20261222/REPORT.md`、`KNOWN_ISSUES.md §AH`。

## §14.170 独立调查状态只读迁移、Uncertain 原因细分与空间证据事实审计（2026-12-22，分支 `codex/deep-investigation-audit`，基于 origin/main `f5d62418`，只读审计/未合 main）

### §14.170 设计、实现与离线验证结果

- **范围约束**：分支从最新 main 新建；复用历史 §14.145 `InvestigationTracker`/`state_machine/investigation_state.py`、`abstention_reasons.py` 与 §14.155 空间检查思路并适配当前 main 的 AD-1/格式修复/§14.169 最终标签校验/独立 synthesis；仅只读审计，字段不进入 prompt/控制器权限/结案决策；未改 fast/deep 策略、未启用阶段分离、未新增模型反馈/评测/SFT/新200图、无 GPU；未合并 main。
- **实现**：新增 `state_machine/investigation_state.py`（两目标/四可观测状态/evidence_sufficiency unknown/候选区域快照）、`abstention_reasons.py`（10原因码+5上层类别+细分亚原因+客观证据旁证+系统执行发生vs导致）、`spatial_evidence_audit.py`（区域角色/归属/候选ID/bbox关系/请求区测量/语义扩展/强候选未采纳/双非强同区/疑似区域错位/复用主分支结构化与同区引用检查，`audit_only`）、`investigation_audit.py`（按对话/事件顺序回放，当前 main 无 `finish_investigation`，以首次真实 verdict 请求为首个结案尝试；含 PIM 角色/first_call/proactive_review/passive_review/requested_bbox、LAST CHECK/格式/校验/失败反馈回放）与离线入口 `audit_from_trace`；`controller.py` 在独立 synthesis 后/finalize 前 try/except 挂审计字段到 trace counters/metadata 与返回 result（不写入 final_verdict），`scripts/run_perf_14156.py` 从 trace metadata/result 复制到 records；`tests/test_investigation_audit_14170.py` 8项全过。
- **离线验证**：只复用已有数据，无新GPU/模型运行。D1 60/60 + A 200/200 + 补充 §14.155 保留分支 `8c09384f` 8焦点历史样本(67476原/编、9e37、62b、026原/编、SD15、Glide) 全部按 sample_id 对齐；回放一致 0 差异（expert_calls/model_turns/executed_order/first_tool/verdict/local），audit_notes 0，conversation 中审计字段 0，PIM reliability 伪造 0，`evidence_sufficiency` 恒 unknown；离线回放 7.0ms/图（D1 0.419s/60，A 1.425s/200）；新增审计字段序列化约 +139.7/141.1KB/图（+40.8%/+40.9% 原 record），总载荷 D1 8.39MB+A 28.24MB。
- **核心结果（D1 60 / A 200）**：总体正确 49/60(.8167)、162/200(.810)，弃权 6(10%)、16(8%)；局部正确 37/60(.6167)、130/200(.650)，弃权 17(28.3%)、41(20.5%)。调查自主性：首调 probe/trufor 56/4、189/11；所有 15 个最终全局未测结案（D1 4、A 11）均为 first_tool=trufor 从未调 probe；首次裁决尝试局部未测 55/60、186/200（提前写明确局部标签 15、56）；最终无未完成且有剩余工具；无重复/过调查（两目标已测后追加全为 PIM 复测 7、22）；首裁→最终局部改变 26、101，其中正确化增益 21、74。弃权：全部为模型主动、系统执行导致 0（发生但非因果各1）；局部弃权全部已测量，仍有 PIM 可用 13/17、28/41；未编辑局部弃权 12/42、35/140；已测无强证据过度保守疑似 10/17、31/41；存在性混淆文本线索 13/17、33/41（`abstention_reasons.csv`）；子原因 measured_but_ambiguous 11+27、high_response_low_reliability 2+17、trufor_pim_conflict 1+1、local_expert_visual_conflict 0+2。证据采纳：强候选存在/采纳 16/7、48/31；强 TruFor 16/7、45/31；强 PIM 1/1、5/0；dual_same_region 1/1、8/1；强候选未采纳 finding 10、22（理由 watermark/natural/generative/vague 合计 32：15/6/3/2/6）；truth Tampered 专家定位命中 15/18、50/60，但命中未采纳/定位丢失 6、21；局部 FP 3/42、10/140（生成纹理2+7、自然1+2、水印0+1）。PIM：共享缓存双专家齐备 60/60、200/200，但 Agent 实际调用 PIM 7/60、22/200（实际双专家 7/22）；29 次实际调用分类 found_true1（D1）、repeated7（A）、introduced_new_fp1（D1 Glide）、still_unresolved5+15、corrected0、excluded0；未调用真编辑缓存 map 命中 15/16、48/54（63/70，仅潜在复核价值，不因果/不计实际采纳）。空间：当前 D1+A 41 finding（strong_not_adopted32、suspected_region_mismatch3、requested_region_low2、requested_region_mixed1、semantic_expansion_explained2、dual_non_strong1；无 clear_fact_error）；补充历史 8 图 10 finding 验证请求区/独立候选混引（026 original）、双非强同区（67476 edited）、疑似区域错位（9e37）等。
- **产物**：`sft_data/investigation_audit_14170_20261222/`（`D1_60/`、`A_200/`、`supplement_14155/` 逐图 audit JSONL 与 investigation_per_image.csv/abstention_reasons.csv/abstention_summary.csv/spatial_citation_audit.csv/evidence_adoption.csv/pim_contribution.csv 等；根目录合并 CSV/summary/validation_checks/provenance/case_study.md/REPORT.md/implementation 快照）。问题清单 A-E、优先级与未来模型可见调查状态设计见 `REPORT.md §8-10`。专项 8 passed；全量 `pytest -q` 2025 passed, 6 skipped, 2 warnings in 83.95s（基线 2017+新增8，退出码0）。下一轮优先：首调/全局测量门禁（15/260）→局部结案可见状态/依据（58弃权/41过度保守）→PIM定向自主复核（63/70潜在）→空间引用可见事实→SFT/专家校准。

## §14.171 新数据集登记与 §14.170 调查审计归因修复（任务1，2026-12-22，分支 `codex/deep-investigation-audit`）

### §14.171-1 数据解压与登记
- **校验**：`dataset/SHA256SUMS.txt` 中 CORD/COVERAGE/OpenForensics/DocTamper/FakeFlickr 五个 zip 全部 `sha256sum -c` 通过；`pilot50.zip` SHA-256 `a12006b4...124d8` 符合要求。解压前 `/root/autodl-tmp` 可用48G，解压后新增约23G，当前可用约26G（88% used）。
- **解压**：按原始压缩包根目录解压到 `dataset/{FakeFlickr,DocTamper,OpenForensics,CORD,COVERAGE}/`（无重复嵌套）；`pilot50.zip` 解压到 `dataset/pilot50/{images,masks,offline/truth.json,inputs.json,README.txt}`。不删除 zip、不重编码原始数据、不改其他数据集；`.gitignore` 已加入新增目录/压缩包/SHA256SUMS/pilot50/workbench 忽略项。
- **新增子集库存（当前持有，不代表官方全量）**：
  - FakeFlickr：`dataset/FakeFlickr/data/<base>/*.tar` 23个 WebDataset TAR（10个图像 base/editor 组 + `real` +3个 masks；`local_test_files.json` 列23 TAR），1000 个独立 Flickr `source_id`；基础图3000（real_rescaled/flux_1_dev/sd_3_5_large 各1000），编辑图6000（FLUX Fill/SDXL Inpaint × 3 base 各1000），TAR 成员共10000（含原始 real JPG 1000），掩码成员3000；配对 CSV 6000 行；生成器 FLUX.1-dev/SD3.5-Large，编辑器 FLUX Fill/SDXL Inpaint。
  - DocTamper：LMDB（readonly）：Testing 30000 images+30000 labels、SCD 18000+18000、FCD 2000+2000，合计50000图-掩码对（`image-*` JPEG，`label-*` PNG掩码）。
  - OpenForensics：`Val.zip` 7308 JPG + `Val_poly.json` 7308 images/15345 face annotations（Fake 10563 / Real 4782；7299 图含 Fake 人脸，9 张仅 Real；最多14脸；JSON路径 Images/Val 与 zip内 Val/ 前缀差异）。
  - CORD：Parquet 100 行（PNG `image.bytes` + `ground_truth` JSON；无篡改/隐私标注，仅观察）。
  - COVERAGE：100 对 TIFF（100原图+100篡改=200）+300 mask（copy/paste/forged 各100）+4 MAT。
  - 原有 GenImage/MNW/AutoSplice/Columbia/EditBench 与新增合并清单见 `sft_data/pilot50_cross_domain_14171_20261222/DATASET_INVENTORY.md`/`dataset_inventory.csv`。未抽取正式新200图。

### §14.171-2 审计归因修复（只读；不改模型/工具/裁决）
- **根因**：`investigation_audit._feedback_kind` 把常规状态提示 `[System: 本会话状态...结案前检查：先看...]` 中的“结案前检查”误判为 `closing_gap_feedback`，使正常状态成为 pending 被动反馈，后续专家调用被误记为 passive_review；PIM role 与普通 trigger 口径不一致。
- **修复**：按消息前缀/结构化模板区分常规状态、局部证据解释提示、LAST CHECK 各子类、标签一致性、格式纠错、工具失败/不可用/重复、真实 closing_gap；LAST CHECK 子类优先模板标题并回退 `metadata.last_check_checks`。新增统一 `_call_trigger`（first_call / proactive_investigation / post_verdict_autonomous / last_check_retest / correction_retest / unknown_attribution）与 PIM role 映射；请求事件新增 request_status（executed/failed/unexecuted，及 duplicate_skipped/unavailable），解析器顶层动作权威、fallback 剥离 planning/reasoning/verdict 内说明性工具标签。
- **修复后统计（D1 60 / A 200）**：普通请求 trigger D1 `60/1/60/2/0/0` (first/pre-autonomous/last_check/post-autonomous/correction/unknown)，A `200/4/198/9/0/0`；旧被动 D1 63→60、A 211→198；主动追加 D1 0→3、A 0→13；closing_gap_feedback 误判 D1 123→0、A 411→0（真实 closing_gap 0；常规状态分别 123/411，证据解释提示 127/422）；PIM 角色 D1 passive5/post_verdict2，A passive12/proactive1/post_verdict9；请求执行 123/123、411/411，重复跳过 D1 0/A 1，unavailable 0，unexecuted 0。逐图核对4焦点：AutoSplice 69949 edited (trufor→proactive)、EditBench 073 dog original (trufor+PIM 均 proactive，PIM role=proactive_review)、EditBench 117 letter original、EditBench 016 letter edited (trufor→proactive)；详见 `sft_data/investigation_audit_14170_20261222/REPORT.md §3.3`。
- **验证**：专项 tests 12 passed（新增4项：反馈分类/统一归因/LAST CHECK+post-verdict+correction、请求执行/重复/不可用/未执行与 planning标签忽略）；离线重新生成 D1 60/A 200/补充8 审计记录与统计，validation_checks 仍 0 差异；未改模型/提示词/判决策略。

### §14.171-3 pilot50 五组运行（A→B→C→D→E，2026-12-22）
- **数据隔离**：`dataset/pilot50` 使用匿名 `inputs.json` 顺序 2×25 批；`manifests/samples_50.json` 仅 `sample_id/path/batch/order/label=Unknown`；离线真值 `manifests/truth_50.json` 与 `masks/` 仅分析阶段按 sample_id join，不进入推理。
- **A 单 PROBE（阶段 2，commit `63380205`）**：PROBE-DINOv2 单专家，2 批各25，50/50，0 fail；写 `A_probe/batch{1,2}/{records.json,run_meta.json,summary.json,batch_done.json}` 与 `expert_measurements/probe_cache.json`（50条）；墙钟 51.403s（batch1 30.488s 含加载25.969s / batch2 20.915s 含加载15.993s），逐图 P50/P95 0.145/0.255s，峰值显存2674MB。
- **B 单 TruFor（阶段 2）**：`TruForExpert.analyze_many` 批量25/批，50/50，0 fail；保存 score、异常图/可靠性图 PNG（每批25×2）、候选/强候选/区域响应可靠性；写本轮专用 `cache/trufor_raw`（50 npz，raw cache 不入 Git）；墙钟 31.15s（批前向13.413+15.059s），P50/P95 0.570/0.602s，峰值7466MB。
- **C 单 PIM（阶段 2）**：单专家响应图/候选/阈值诊断0.5/0.75/0.9；不构造图级分数；50/50，0 fail；写 `C_pim/batch{1,2}/maps`（50 PNG）与 `cache/pim_raw`（50 npz）；墙钟15.503s（7.596+7.891s），P50/P95 0.118/0.257s，峰值1682MB。阶段2提交推送 `63380205`。
- **D Agent 快判（阶段 3，commit `9baea02b`）**：`fast_batch_c6` shared_batch c6，Qwen3-VL-8B-Instruct 固定revision/BF16/greedy/non-thinking，复用 probe_cache 与 B/C 共享缓存，按需投递（只有实际请求工具才投递）；2 批各25，50/50，0 fail，保存 records/traces/run_meta/gpu_samples/progress/batch_done；墙钟999.884s（服务990.33s），P50/P95单会话110.707/168.102s，180.02图/h，单图20.0s，峰值显存36359MB，GPU均值利用率93.85%；首调probe50，工具执行probe50/trufor40/pim14，调用104（2.08/图），分布1/2/3=10/26/14；trigger first50/fast_real_review_retest39/post_verdict_autonomous14/proactive1，自主追加15；格式重试16，校验失败0，fast模式无独立synthesis/local（既有行为）。阶段3提交推送 `9baea02b`。
- **E Agent 深判（阶段 4，commit `09bb990e`）**：`deep_vllm_d`（vLLM0.35.0 HTTP，concurrency4，Prefix Cache on，Batch Invariance on，FLASH_ATTN，Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16/greedy/non-thinking，max_model_len65536，gpu_util0.78，max_num_seqs4），保留 LAST CHECK/candidate_exclusion/独立synthesis/§14.169校验/§14.170只读审计；2批各25，50/50，0 fail，保存records/traces/run_meta/gpu_samples/progress/batch_done；wrapper总墙钟2094.792s（vLLM服务1998.587s+启动85.123s），P50/P95单会话135.726/242.676s，85.93图/h，单图41.9s，峰值显存49091MB（近48GB上限），GPU利用率97.94%；首调probe50，工具执行probe50/trufor50/pim2，调用102（2.04/图），分布2/3=48/2；trigger first50/last_check_retest52（50 TruFor+2 PIM），自主追加0；格式重试7，校验失败0，synthesis 50/50，模型轮次均值4.82。阶段4提交推送 `09bb990e`。

### §14.171-4 五组统一评测结果（主指标46张：R10/G5/T26/E5；CORD4仅观察）
- **总体（A/D/E）**：Accuracy 0.4130/0.5652/0.5000；BA 0.6250/0.7222/0.6444；Fake P 均1.0；Fake R 0.2500/0.4444/0.3889；F1 0.4000/0.6154/0.5600；Real FP 0/0/0（E Real 1张弃权）；Fake检出9/16/14（分母36）；主动弃权0/3/5，系统失败均0；非弃权准确率0.4130/0.6047/0.5610。始终判Fake基线 Accuracy0.7826、BA0.5、F1 0.8780（Fake36/46=78.3%）；三组Acc均低于基线，D快判综合最好且成本最低。
- **按数据集/类型**：COVERAGE A/D/E 6/7/7（n10）；DocTamper 0/0/0（n8）；FakeFlickr 13/13/12（n20）；OpenForensics 0/6/4（n8）。R 10/10/9（E1弃权）；G 2/2/2；T 3/10/8；E 4/4/4。
- **局部（B vs E）**：B Acc0.5870 P0.8750 R0.4516 F1 0.5957，编辑检出14/31，未编辑FP2/15，弃权0；E Acc0.4565 P1.0 R0.2581 F1 0.4103，编辑检出8/31，未编辑FP0/15，编辑弃权8、未编辑弃权2，总体&局部同时正确18/46（B无总体标签不适用）。按mask_kind B/E编辑正确：face_region 8/8 vs 4/8；forged 2/5 vs 2/5；request 3/10 vs 2/10；text 1/8 vs 0/8；未编辑15张 B13/15 E13/15（E2弃权）。
- **定位（31编辑图；bbox IoU≥0.1 hit）**：B 非空31/31、hit21/31(.677)、IoU bbox/mask全.3772/.2465、mask覆盖.7389；C 非空31/31、hit21/31(.677)、IoU .3498/.2371、覆盖.6600；E 非空8/31(.258)、hit8/31(.258)、IoU全.1719/.1365、非空子集IoU bbox/mask .6660/.5290、覆盖.8107。按mask_kind hit：request B7/C6/E2；forged B4/C4/E2；face_region B7/C7/E4；text B3/C4/E0。C PIM未编辑15张高响应阈值0.5/0.75/0.9=15/13/8，阈值0.5 hit21/31、阈值0.75 hit16/31、阈值0.9 hit11/31；仅诊断不构造图级分数。
- **成本小结**：A/B/C独立测量总墙钟51.40/31.15/15.50s（各自加载/批开销，峰值2.7/7.5/1.7GB）；D/E总墙钟999.88/2094.79s、单图20.00/41.90s、180.0/85.9图/h、峰值36.4/49.1GB；D首 verdict后总体标签改变9/50、E总体9/50、E局部25/50；E LAST CHECK补测52次、D自主追加15次+fast review39次；E无proactive自主调用。
- **交付**：`sft_data/pilot50_cross_domain_14171_20261222/{analysis/,REPORT.md,...}`；审核工作台 `workbench/index.html` + `pilot50_workbench_14171.zip`（含原图/掩码/热图，云端保留不入Git）；统一逐图CSV `analysis/per_image.csv`，审计JSONL、空间审计CSV、PIM证据CSV、专项JSON、成本/错误归因/弃权汇总等齐全。

### §14.171-5 专项分析、错误归因与七问结论
- **FakeFlickr**：PROBE生成器偏置明显：G flux_1_dev 0/3（分数均值0.021）vs sd3.5 2/2（0.997）；真实底图编辑T组仅3/26总体被A检出（real_rescaled T仅3/5判Fake，flux_fill多张≈0），E组生成底图再编辑4/5判Fake。TruFor/PIM难区分G vs E（B均值G.261/E.392；无强候选），T/E request候选命中3-4/5但决策阈值低（B判Tampered T1/5、E2/5）。E/D G总体2/5，T总体2/5，E总体4/5；E局部G4/5、T1/5、E1/5。
- **COVERAGE**：缩放45/平移30 TruFor score0.999、响应集中paste/forged（B forged.872/.981，C.948/.986）且E正确采纳；旋转89/自由变形17/复合87专家响应弱或偏移，E/D失败或弃权（E T组2/5）；R5 E/D全对无FP，B有1张原图score≈.577误判Tampered；PIM未编辑高响应面积均值.0912。MLLM未调用PIM/未纠正复制源-目标关系。
- **OpenForensics**：B判Tampered8/8，B/C定位7/8（49e bbox miss但fake脸高响应.798）；多脸响应主要落fake脸（B fake .798-.997/real0，C fake .124-.956/real0，49e B有.288外溢）；E仅4/8总体/局部正确（b84e/49e/3df/ff59），4失败/弃权例以自然外观覆盖TruFor强候选（6fb c1响应.918可靠性.844仍判Real/Not tampered）；首调均probe、TruFor均由LAST CHECK补测（非主动人脸疑点选择/PIM）。
- **DocTamper**：小文字/数字mask比例0.56%-6.4%；B仅1/8 Tampered、C候选命中4/8，E/D总体0/8、E局部0/8（2 Uncertain）；E报告均提到文字/文档但笼统解释为正常印刷/排版，无法定位具体被改字符/数字；现有专家不能胜任，建议专门文档/小文字专家。
- **CORD**：4/4可见隐私模糊打码（099/082被B/E判Tampered，033 E Uncertain识别模糊，013 E Real识别模糊）；B 3/4强Tampered、PIM4/4 peak≈.996高响应；D4/4 Real从不提隐私；E仅2/4提及隐私但仍不稳定；无真值不计主指标，需隐私遮挡类别/策略。
- **错误归因（八类）**：B决策层漏检17/31；高响应定位错8/31（FF3/DT4/OF1）；E未调用PIM潜在命中21/30编辑图、D18/24与未调用TruFor6；E实际投递强候选10图采纳6未采纳4，已投递命中8图未空间采纳8（TruFor候选投递125/hit21/adopted8）；双同区1/1采纳无融合错；空间finding全为strong_candidate_not_adopted（E15/D23，无虚构区域）；E46/46首verdict早于局部测量、D45/46；合理弃权/无效补测/系统失败：总体Uncertain8(D3/E5)主动8系统0，局部Uncertain10(E)主动10系统0，评估overall worth7/reasonable1，local worth6/reasonable2/strong_evidence_not_adopted2；E局部conservative2。相对单专家：E总体vsA挽回5、引入0；D总体vsA挽回7、引入0；E局部vsB挽回3、引入2。
- **七问回答**：Q1瓶颈分任务：可修复主瓶颈是MLLM强证据采纳/时机（OF专家8/8但E4/8；46/46首verdict早于局部测量），专家能力缺口在DocTamper、FLUX纯生成、非刚性复制移动。Q2胜任：PROBE真图10/10+SD3.5纯生成但T组局部弱/FLUX偏置；TruFor OF人脸8/8+COVERAGE刚性变换强响应，PIM定位候选21/31但无可靠性、未编辑高响应15/15。Q3提示/证据组织优先修OF强候选被自然外观覆盖；调查策略前移局部首测+LAST CHECK/PIM价值门控；SFT后续解决采纳/弃权/报告具体引用，不本轮开展；DocTamper等需专家能力。Q4新专家有选择引入：人脸非首选（现有专家检测定位强，缺采纳/逐脸）；文档与复制移动值得；可加隐私打码识别/规则。Q5优先顺序：文档/小文字 > 复制移动 > 人脸（条件性）> 隐私打码规则/可选专家。Q6不宜直接正式新200：Acc/Recall低于always-Fake基线、DocTamper全灭、OF E4/8、CORD隐私误判；先修采纳/时机/弃权/隐私并在开发难例验证。Q7下一轮优先：局部证据采纳#1 > 合理弃权校准#2 > 调查时机/PIM价值门控#3 > 专家能力#4 > SFT#5；历史§14.151/152/155/168显示过宽融合会放大水印/纹理FP且提升局部弃权，应采用窄而可审计规则。


### §14.171-6 阶段5验证与提交
- 阶段5提交 `1864482f`（`feat(plan-14.171): analyze pilot50 five-group results and build review workbench`）；提交前专项 `tests/test_pilot50_14171.py` + `tests/test_investigation_audit_14170.py` 16 passed；提交后全量 `pytest -q` **2033 passed, 6 skipped, 2 warnings in 67.97s**（退出码0）。
- 工作台 zip 云端路径：`/root/autodl-tmp/innovation_project/sft_data/pilot50_cross_domain_14171_20261222/pilot50_workbench_14171.zip`（约58.4MB，376 files；原图/掩码/热图/候选框/工作台 index.html + REPORT.md + per_image.csv）；workbench目录与zip按 `.gitignore` 保留云端不入 Git。原始新增数据集、上传zip、SHA256SUMS、cache raw npz 均未纳入 Git。
- 本轮未合并 main，未修改鉴伪策略/提示词/专家阈值/模型权重/控制器裁决逻辑，未接入新专家、未 SFT、未使用正式新 200 图；等待用户复核。

## §14.172 CAT-Net 独立部署与 Pilot50 局部专家对照（任务1，2026-12-22，分支 `codex/deep-investigation-audit`，未合并 main）

### §14.172-1 部署与权重
- **官方代码**：克隆 `https://github.com/mjkwon2021/CAT-Net` 到 `/root/autodl-tmp/third_party/CAT-Net/`，HEAD `5eb85900b0e72423c95a8d41bc835b86c8671f8a`；使用 `experiments/CAT_full.yaml`、`tools/infer.py` 的 Full CAT-Net 推理口径。
- **依赖/兼容**：复用现有 Python3.12/torch2.5.1+cu124；安装 `jpegio`、`torch_dct`、`gdown`；官方 `AbstractDataset._create_tensor` 可在新环境直接读取 Pilot50 原始 JPEG 真实 DCT 系数与量化表；仅做推理兼容适配（不改模型结构/权重/RGB+DCTvol+qtable 预处理/不重编码，不调用训练 DataLoader）。单图随机模型前向验证通过：输入 24×1024×1536，输出 1×2×256×384，约0.26s、1.6GB（未开 CUDNN.BENCHMARK时）。
- **权重**：官方 Google Drive 在本实例连接被拒，先按用户要求报告链接/文件名/上传位置，用户随后上传官方 `CAT_full_v2.pth.tar` 至 `/root/autodl-tmp/third_party/CAT-Net/output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar`；大小 915,503,873 bytes，SHA-256 `f82aaafdd1142775231feedcea0bb7027f7370561d9e8d107465454001865989`，checkpoint epoch=196；未使用其他来源权重（早期第三方镜像临时文件已删除）。
- **预处理/输出**：官方 `arbitrary`（`blocks=('RGB','DCTvol','qtable')`, `DCT_channels=1`, `grid_crop=True`, `read_from_jpeg=True`）；native softmax class1 为原始浮点响应（1/4分辨率）；对齐响应按官方 validate 口径将 logits 双线性上采样至 padded 输入网格后 softmax 并裁回原图 H×W；保存 raw/aligned float32 npy（本地、gitignore）、热图 PNG、0.5 掩码 PNG、候选 bbox/面积占比/区域响应统计/耗时/显存。

### §14.172-2 Pilot50 运行结果
- **运行**：`scripts/run_pilot50_catnet_14172.py` 按 §14.171 `manifests/samples_batch{1,2}.json` 顺序两批各25张，50/50、0 fail、0 OOM；推理不读 truth/mask。batch1 22.009s、batch2 22.362s（总44.371s；模型加载各约1.4s）；每图预处理均值0.084s、推理均值0.718s/P50 0.524s/P95 1.959s、单图摊销0.887s、吞吐4056.7图/h；峰值显存官方 `CUDNN.BENCHMARK=true` 下 nvidia-smi peak 26706MB、torch逐图 peak alloc 27350.4MB/reserved 27898.4MB；权重915.5MB。原始测量/配置在 `sft_data/catnet_pilot50_14172_20261222/{run_config.json,CAT_net/,CAT_net_batch*.log}`。
- **总体横向（46主指标，主阈值0.5）**：
  - TruFor：编辑hit 21/31(67.7%)、像素macro IoU/F1 .339/.399（micro .337/.504）、bbox IoU .377、编辑漏检10/31、未编辑any-high 15/15（高响应面积4.0%）。
  - PIM：编辑hit 21/31(67.7%)、macro IoU/F1 .217/.284（micro .261/.414）、bbox IoU .350、未编辑any-high 15/15（面积6.8%）。
  - CAT-Net：编辑hit 10/31(32.3%)、macro IoU/F1 .224/.242（micro .183/.310）、bbox IoU .637、编辑漏检21/31（无高响应19/31）、未编辑any-high 5/15（面积0.4%、峰值均值.341）；all46 micro IoU/F1 .183/.309。CAT 无官方图级分数，不将像素峰值当图级概率。
  - 阈值0.5/0.75/0.9：TruFor hit 21/18/15、PIM 21/16/11、CAT 10/9/9；CAT未编辑any-high 5/3/1；CAT macro像素F1 .242/.229/.175。
- **分数据集（阈值0.5）**：CAT-Net / TruFor / PIM 编辑hit：COVERAGE 3/5 vs 4/5 vs 4/5；DocTamper 1/8 vs 3/8 vs 4/8；FakeFlickr 0/10 vs 7/10 vs 6/10；OpenForensics 6/8 vs 7/8 vs 7/8。CAT像素macro IoU/F1：COVERAGE .506/.549、DocTamper .007/.014、FakeFlickr .000/.000、OpenForensics .544/.582。按mask_kind CAT hit：forged 3/5、face_region 6/8、text 1/8、request 0/10。
- **成本**：CAT 权重915.5MB/总墙钟44.4s/单图摊销.887s/峰值显存约26.7GB；TruFor 281.5MB/31.1s/.623s/7.5GB；PIM 667.5MB/15.5s/.310s/1.7GB（TruFor/PIM复用§14.171缓存，重量见cost_metrics.json）。

### §14.172-3 专家互补性与逐图专项
- **定位覆盖上限（编辑31，bbox IoU≥0.1；专家离线能力，非Agent实际）**：TruFor hit21、PIM hit21、现有并集23/31=74.2%；加CAT后24/31=77.4%（仅+1张/+3.2pp，OpenForensics 7→8/8=100%，其余数据集无新增）。
- **分类/ID**：TruFor、PIM均漏检且CAT命中：1张 `f8a7288a50d142989b93`（OpenForensics 49e74a2806，像素IoU .926/F1 .961）；现有至少一位命中而CAT漏检：14张（其中TruFor+PIM均命中而CAT漏10张）；三者均命中9张；三者均失败7张（FakeFlickr 3 + DocTamper Testing 4）；命中组合 BC-10、B--2、-C-2、--K1。
- **CAT独有误报/新增误响应**：未编辑15张图像级any-high：TruFor 15、PIM 15、现有并集15、CAT 5、CAT独有0（因现有并集已全高响应）；但CAT在5张未编辑图有落在现有并集外的额外高响应像素（FakeFlickr R 1558753996/2313598755、FakeFlickr G 516360813、COVERAGE R 24/91），平均新增FP面积.37%，最大COVERAGE R24 4.67%面积（峰值.925）；阈值0.75/0.9时新增图3/1、最大4.15%/0.42%。不能称CAT零误报。
- **Agent实际 vs 专家能力**：§14.171 E深判局部TP8/31、FP0/15、局部弃权10、定位hit8/31(25.8%)；D快判无局部输出；B单TruFor定位hit21/31、局部决策TP14/FP2。CAT加入仅提高离线能力上限1张，不会自动转化为Agent收益（本轮不接Agent）。
- **FakeFlickr**：CAT对request编辑基本无响应：T 0/5、E 0/5 hit（10张编辑仅2张极微小高响应未命中）；R/G峰值均值.355/.335、高响应面积.08%/.003%；不能区分G vs E/T。
- **COVERAGE**：CAT命中缩放45/平移30/复合87，像素IoU/F1 .800/.889、.858/.923、.871/.931，forged高响应占比.827/.858/.871（copy 0，outside .13-.17）；旋转89/自由变形17完全无高响应（miss）；R原图CAT在R24(4.67%,peak.925)与R91(.87%,peak.685)有高响应，阈值.9仅R24仍有.42%。
- **OpenForensics**：CAT hit6/8（ff255 .938/.968、cb567 .717/.835、6fb .942/.970但bbox近全图、dfc .819/.901、b84e bbox hit但像素IoU .012、49e独有 .926/.961）；漏3df/ff59（峰值.115/.491）；整体强于PIM像素精度但低于TruFor。
- **DocTamper**：CAT仅SCD_000006618命中（像素IoU .060/F1 .113，bbox粗[549,90,936,793]，高响应11.5%，且TruFor/PIM亦命中），其余7张无高响应；未补回任何B/P漏检，文档小文字专家仍明确需要。
- **CORD**：CAT 4/4在0.5有高响应（峰值.993/.756/.698/1.000，面积.85%/.53%/3.0%/4.1%），0.9阈值仅099(.65%)与082(2.62%)保留；082 top候选位于顶部y137-185与底部y934-984，099 c1位于底部y882-933，033 c1位于上半y155-337，与隐私打码位置大体对应；CAT同样不能区分隐私遮挡与篡改，不计主指标。
- **明确回答**：1) CAT-Net 暂不宜作为通用第四位专家接入 Agent（hit10/31低于TruFor/PIM 21/31；仅+1增量命中；FakeFlickr0/10、DocTamper1/8；权重/显存/单图耗时均更高且无图级分数）；2) 更适合特定场景高精度复核/补充候选专家（COVERAGE forged与部分OF人脸像素精度/候选复核），需场景门控和阈值控制；3) 文档专用专家明确仍需引入；人脸CAT可补但漏2/8且不如TruFor，专用人脸专家建议在后续FFHQ-FM GAN/Diffusion数据继续验证（优先级文档>人脸）。

### §14.172-4 交付与验证
- 交付目录 `sft_data/catnet_pilot50_14172_20261222/`：`run_config.json`、`CAT_net/batch{1,2}/{records.json,records.jsonl,run_meta.json,progress.*,batch_done.json,maps/}`、`analysis/{per_image.csv,metrics.json,metrics_thresholds.csv,metrics_by_dataset.csv,metrics_by_method.csv,complementarity.json,cost_metrics.json,cord_observation.*,special_analysis.json}`、`REPORT.md`；审核工作台 `workbench/index.html` + 打包 `catnet_pilot50_workbench_14172.zip`（约65.25MB，520 files，含原图/GT掩码/叠加/TruFor异常+可靠性/PIM响应/CAT热图+0.5掩码/候选框/三方法定位指标；gitignore本地保留）。raw float npy在 `CAT_net/*/maps/*.npy`（本地保存，gitignore）。
- 测试：新增 `tests/test_catnet_pilot50_14172.py` 3项（records/匿名顺序/no image-level score；metrics/complementarity/cost；per_image/manifest reference），专项3 passed；提交 `761336b4` 后全量 `pytest -q` **2036 passed, 6 skipped, 2 warnings in 64.81s**（退出码0）；本轮未修改 Agent/TruFor/PIM 策略权重，未 SFT，未使用正式新200，未合并 main；等待复核。


## §14.173 统一标准评测输入、新增30图六组评测与完整80图横向对照（2026-12-23，分支 `codex/deep-investigation-audit`，未合并 main）

### §14.173-1 统一评测输入规范与可复用模块
- **规范**：原始图 → 仅超限图片等比例缩放 → 单次 JPEG-q95 编码 → 标准输入 → 所有专家/MLLM（PROBE/TruFor/PIM/CAT-Net/Qwen D/E 共用）。最大长边 2048、最大像素 2,359,296（2048×1152）；不放大；`scale=min(1,2048/max(W,H),sqrt(2359296/(W*H)))`；LANCZOS；JPEG quality=95、subsampling=2；超限图 GT 掩码最近邻同步缩放保持二值0/255与 mask_kind；sample_id=标准 JPEG 字节 SHA-256 前20位。
- **模块**：新增 `utils/standard_eval_input.py`（`scale_factor`、`standard_size` 含四舍五入后像素上限 safeguard、`standardize_image_bytes/file`、`standardize_mask`、`resolve_diffusion_member` 按 CSV FILENAME 匹配 ZIP、`sample_id_from_bytes`、`validate_standard_jpeg`、`record_to_dict`）；测试 `tests/test_standard_eval_input_14173.py` 4项通过。
- **eval30 重建**：`scripts/rebuild_eval30_standardized_14173.py` 从 `dataset/AIForge/AIForge-Doc-v2.0.2.zip`、`dataset/FFHQ-FM/test_jpg.zip`、`test_jpg_dm.zip` 及 CSV 按 `offline/truth.json` 的 source_file/source_id 定位；30张中 **14张超限**（AIForge 4：xfund/wildreceipt/sroie；FFHQ-GAN 10：全部），从原始档案读取、缩放、单次 q95 编码；16张未超限原 JPEG **字节完全一致**复用（Diffusion 8 + AIForge 8）。14张新 sample_id 映射/原尺寸/标准尺寸/scale/掩码面积记录在 `dataset/eval30_standardized/standardization_manifest.{csv,json}` 与 `standardization_map.json`；原 `dataset/eval30/` 及旧运行结果保留。`validation.json` 全true：n30/resized14/unchanged16、全部在限内、未变哈希相同、重编码哈希变化、批次/顺序/label/truth顺序保持。测试 `tests/test_eval30_standardized_14173.py` 2项通过。
- **标准数据**：`dataset/eval30_standardized/`（30图/15 mask/truth/inputs/manifest）与 `dataset/eval80_standardized/`（原50+新30=80图/46 mask/truth80/inputs80/manifests/README_80/package_summary；主指标76+CORD4仅观察）。两者分别打包为 `eval30_standardized_14173.zip`（12.15MB，52 files）与 `eval80_standardized_14173.zip`（22.36MB，135 files）。

### §14.173-2 OOM 修复、4张预验证与批量断点恢复
- **旧 OOM**：未标准化首轮 B TruFor batch1 在 14 张超限图上运行（最大 6000×4000/6144×4096/5667×4534/4212×3649 等），15张中4张缺失 npz，adapter 以 `TruForCUDAOutOfMemory` 失败（0 records）；旧结果目录 `sft_data/eval30_cross_domain_14173_20261222/` 保留。标准输入后新30实际最大长边1904、最大像素2,359,158，全部在限制内，未再降分辨率。
- **预验证4张**（f67a…→9e3ab… 1717×1374；e362…→1a4ee… 1881×1254；0807…→c5f20… 1881×1254；aca…→46335… 1649×1430）：TruFor 4/4（batch 12.258s、batch内推理10.386s、per-image均值2.5965s、nvidia-smi峰值7618MB；score .1090/.1846/.4049/.5048，仅46335判Tampered）；CAT-Net 4/4（总9.506s、加载1.581s、逐图0.493/2.411/2.435/2.560s、torch峰值alloc 27364.5MB、nvidia-smi峰值27138MB）。记录在 `preflight/{trufor_4,catnet_4}/`，正式 B/F batch1 自动复用其 records/cache/maps。
- **断点/异常**：单专家 runner 按 sample_id 加载已有 `records.jsonl` 跳过成功样本；成功样本逐条落盘；失败 `failures.json`/`batch_error.json`；CAT 逐图持久化 records/maps；Agent wrapper 以 `batch_done.json` 跳过完成批；缓存按实际标准输入缓存（新 sample_id 新缓存，旧缓存不复用）；编排器 `run_eval30_sequence_14173.py` 写 `progress.jsonl/txt` 与 `sequence_status.json`。A 归一化补齐完整30条 `records.jsonl` 与 `expert_measurements/probe_cache.json`（30条；16张复用旧记录带 `reused_from_unstandardized_14173=true`，14张重跑）。

### §14.173-3 新30图六组运行与完整80统计
- **运行顺序/耗时**（A→B→C→F→D→E，各两批15）：A 20.888/31.476s；B 14.407/22.728s；C 10.024/10.244s；F 20.560/27.156s；D 345.928/362.620s（总708.404s，峰值41499MB）；E 685.779/633.882s（总1319.443s，峰值49091MB，接近49140MiB卡上限但0 OOM）；全部30/30、0 fail、0 system_failure。B/F成本含预验证4张墙钟（B 46.225s、F 50.706s），peak nvidia-smi B 7864MB/C 1682MB/F 27332MB/A 2734MB。
- **总体真假（主指标，弃权留分母）**：
  - 原50（46）：A Acc41.3%/BA.625/Fake召回25.0%；D 56.5%/.722/44.4%（弃权3）；E 50.0%/.644/38.9%（弃权5）；Real FP均0。
  - 新30（30）：A 53.3%/.533/6.7%；D 56.7%/.567/20.0%（弃权1）；E 53.3%/.533/13.3%（弃权2）；Real FP均0。
  - 完整80（76）：A 46.1%/.598/19.6%；D 56.6%/.666/37.2%（Fake19/51、Real正确24/25、弃权4）；E 51.3%/.617/31.4%（Fake16/51、Real正确23/25、弃权7）；always_fake 67.1% 仍高于 D/E，反映保守高门槛/低召回。
- **局部（编辑46/未编辑30，全80）**：B TruFor决策 TP21/FP5、P .808/R .457/F1 .583/Acc .605；E 深判 local TP9/FP0/编辑弃权12/未编辑弃权3、P1.0/R .196/F1 .327/Acc .474；新30 E local仅TP1/15（编辑弃权4、错误10），原50 E TP8/31（弃权8）。E可疑区域定位hit 9/46（19.6%，非空率19.6%，bbox/mask IoU非空 .752/.627）。
- **响应定位（全80阈值0.5）**：TruFor hit30/46（65.2%）、macro像素IoU/F1 .332/.404、micro F1 .508、bbox IoU .346、未编辑any-high30/30（面积5.9%、峰值.929）；PIM hit30/46、.229/.297、micro .476、bbox .307、未编辑30/30（面积12.0%、峰值.891）；CAT-Net hit11/46（23.9%）、.191/.211、micro .179、bbox .461、未编辑any-high12/30（面积0.49%、峰值.433）。阈值0.5/0.75/0.9全80 hit：TruFor 30/28/23、PIM 30/23/15、CAT 11/10/11。
- **分数据集（全80，局部阈值0.5）**：AIForge-Doc-v2（12）A/D/E总6/7/6，B TP4/FP2、E TP0、TruFor hit4/6、PIM1/6、CAT1/6；DocTamper（8）A/D/E总0/0/0，B TP1，E TP0/弃权2，hit TruFor3/PIM4/CAT1；FFHQ-GAN（10）总A5/D6/E6，B TP2、E TP1（编辑弃权2），hit TruFor3/PIM4/CAT0；FFHQ-Diffusion（8）总A5/D4/E4，B TP1/FP1、E TP0（未编辑弃权1），hit TruFor2/PIM4/CAT0；FakeFlickr（20）总A13/D13/E12，B TP3/FP1、E TP2/弃权5，hit TruFor7/PIM6/CAT0；COVERAGE（10）总A6/D7/E7，B TP2/FP1、E TP2/弃权1，hit TruFor4/PIM4/CAT3；OpenForensics（8，原50编辑）总A0/D6/E4，B TP8、E TP4/弃权2，hit TruFor7/PIM7/CAT6。
- **任务类型（全80）**：document（20）总A/D/E 30.0%/35.0%/30.0%，B local F1 .476、E local TP0/14；face（26）总38.5%/61.5%/53.8%，B local TP11/FP1/F1 .759、E local TP5/弃权5；natural_image_edit（30）总63.3%/66.7%/63.3%，B local F1 .455、E local TP4/弃权6。按真实性类别R25（A/D/E acc100/96/92）、G5（40/40/40）、T41（9.8/31.7/24.4）、E5（80/80/80）。
- **AIForge 6对**：xfund_00720与xfund_00011两对（均重缩放）所有专家PROBE/TruFor/PIM/CAT real→edit近乎零变化且全失败；wildreceipt_9823 TruFor .125→.753(Δ.628)、D Real→Fake但E局部Uncertain；wildreceipt_b1feb TruFor .336→.999(Δ.663)、PIM hit、CAT .719→1.000(Δ.281)且bbox hit（像素IoU .885/F1 .939），D/E均Real/Not tampered（强证据未采纳）；sroie_X51007339 TruFor .618→.915、sroie_X51005757 .761→.991（两张真实文档TruFor已误报Tampered，B FP2来源），CAT编辑像素F1 .835但bbox未命中；PIM real→edit峰值基本不变（Δ0~.063）。完整逐对表见 `REPORT.md §6.1`/`analysis80/aiforge_pairs.csv`。
- **缩放影响（14张 resized）**：PROBE 13降1升，均值|Δ| .0618、中位数 .0176、最大 .3158（ACA .6269/Fake→.3110/Real，旧/新决策正确17→16）；分档改变1；未缩放16张分数完全一致true。resized/unchanged 分层（混杂数据集差异不可作纯因果）：A acc .500/.5625、D .571/.562、E .571/.500；B local F1 .444/.625；E local TP1/0；CAT hit 0/7 vs 1/8，TruFor 3/7 vs 6/8，PIM 4/7 vs 5/8；重编码改变 JPEG DCT/量化表，CAT等DCT方法需保留缩放标记解释。
- **CAT互补与Agent**：全80编辑46现有TruFor∪PIM hit35/46，加CAT仅+1/46（原50 f8a7288a50d142989b93；新30 12→12无新增），三者均失败10/46；CAT不是零误报（未编辑 any-high12/30，.49%面积）。Agent（全80）：D首调probe80、执行probe80/trufor68/pim16、总调用164、触发first80/fast_real_retest67/post_verdict_autonomous16/proactive1、自主追加17、格式重试24；E首调probe80、执行probe80/trufor80/pim5、总调用165、触发first80/last_check_retest82/post_verdict_autonomous2/proactive1、自主追加3、LAST CHECK补测82、格式重试8、独立synthesis80/80完成。D/E在75/76张首verdict早于局部测量；E编辑46中专家hit35但E local TP9（`existing_hit_but_e_local_not_correct=27`）；`E_delivered_expert_hit_not_adopted=18`、强证据14张采纳6/未采纳8；`E_uncalled_pim_would_hit=29/43`编辑、D未调用PIM潜在27/39；`expert_issue:high_response_but_localization_wrong=11`、`expert_issue:no_expert_detection=0`；D+E总体Uncertain11（D4/E7；主动11/系统0：ambiguous4/low_reliability4/other3；reasonable3/worth8），E局部Uncertain15（主动15/系统0：ambiguous4/low_reliability9/other2；reasonable3/worth10/strong_evidence_not_adopted2）。
- **交付**：`sft_data/eval30_standardized_14173_20261222/` 下 `REPORT.md`（43.7k字，六专项+九重点+最终5问）、完整 `records/traces`（A/B/C/F/D/E每批与预验证）、`cache/`（90文件369MB，本地ignore）、`analysis_base/`、`analysis_catnet/`、`analysis80/`（per_image_80/76/cord4、overall/local/map/cost cohort+subset、aiforge_pairs、probe_scaling、scaling_stratified、document/face_per_image、catnet_complementarity、agent_behavior、summary等）、`workbench80/index.html`+`eval80_workbench_14173.zip`（156.02MB，823 files，80样本，812资产引用0缺失，含REPORT副本一致，JS `node --check`通过；筛选数据集/真假Real-Fake/RGTE/来源队列/专家漏检/Agent误判/弃权/阈值/搜索）。三个本地下载包：`eval30_standardized_14173.zip`（12.15MB）、`eval80_standardized_14173.zip`（22.36MB）、`eval80_workbench_14173.zip`（156.02MB）；均ignored不入Git。raw float npy/cache/原数据/标准数据目录/workbench/zip按gitignore留云端。
- **最终5问回答（摘要，详见 REPORT §10）**：1) OOM已解决，标准输入实测最大1904长边/2,359,158像素，预验证与六组全过，模块可用于后续260/2000（仍须遇OOM先报告不降分辨率）；2) 文档泛化很弱（document总体30/35/30%，E局部TP0/14；DocTamper全0，AIForge仅TruFor局部4/6且xfund全败），人脸不均衡（OpenForensics B8/8/E4/8，FFHQ GAN/Diffusion B2/5与1/4、E1/5与0/4），不能称稳健跨域；3) CAT不宜默认接入（全80 hit11/46、仅+1/46、成本高），仅场景门控复核；文档专用专家明确需要且优先，人脸专用可在FFHQ-FM继续验证；4) 主瓶颈是MLLM证据采纳+调查时序/路由（27/35已命中未转化、18投递命中未采纳、强证据14仅6采纳、PIM漏调29/43、75/76过早首判），其次专家定位（11/46定位错误、10/46三者全漏、文档/纯生成人脸），过度弃权是次级（局部15含12编辑，worth10、strong未采纳2，但FP0）；5) 下轮优先：窄控制器/提示的采纳与时机/ PIM门控修复（离线回放先行）+文档专用专家/OCR版式校验 → 人脸专用在GAN/Diffusion验证 → 统一输入扩至260/2000（预验证+OOM即停） → 数据/控制稳定后再SFT；CAT仅场景门控。本轮未接新专家/改策略/阈值/权重/SFT/260-2000/合main。
- **测试与提交**：专项 `tests/test_standard_eval_input_14173.py + test_eval30_standardized_14173.py + test_eval80_analysis_14173.py` 8 passed；全量 `pytest -q` **2044 passed, 6 skipped, 2 warnings in 69.14s**（rc0）。分阶段提交：`49afcbbc`（标准输入模块/14张重建/manifests/preflight/A/B/C/F）→`abc2a113`（CAT raw npy不入Git）→`72c62f4d`（D/E、analysis80、report/workbench/package脚本、测试）→ 文档/推送记录提交见本日志与远端分支；未合并main，等待复核。


## §14.174 §14.170–§14.173 工程能力与实验记录合并 main、正式深判工程基线（2026-12-23，合并分支 `codex/deep-investigation-audit` → `main`）

### §14.174-1 纳入核对与合并范围
- **基线核对**：合并前 latest `origin/main` = `f5d624184130f638e8586c7786b16761fe7cfe9a`（含 §14.169 最终标签一致性与预算分配修复，无 main 新提交需要 rebase）；合并来源分支 `codex/deep-investigation-audit` 起点为 `49afcbbc` 之前、最新已推送 `128a9e2f`；`git merge-base origin/main HEAD` = `f5d62418`，无分叉主线冲突。分支相对 main 的代码改动仅限：新增只读审计模块与脚本、评测/工作台/打包脚本与测试、`utils/standard_eval_input.py`、`utils/eval_batch_records.py`、`scripts/run_perf_14156.py` 附加只读审计字段、`state_machine/controller.py` 在 final verdict/独立 synthesis 之后附加只读审计字段；未修改 `mllm/`、提示词、专家实现、候选/阈值/标签裁决策略（`state_machine/candidate_policy.py`、`experts/`、`mllm/`、`main.py` 无策略性 diff）。
- **纳入内容**：§14.170 只读独立调查状态与审计、§14.171 跨数据集评测与 Pilot50 运行/报告、§14.172 CAT-Net 独立评测、§14.173 统一标准输入与 30/80 图评测/工作台；保留实验报告、统计 CSV/JSON、records/traces、配置、脚本与产物路径；原始数据集、模型权重、大型压缩包、raw float 响应 npy、workbench 构建目录/zip 继续留在云端/本地并由 `.gitignore` 排除，不入 Git。
- **不纳入**：§14.145–§14.155 调查/裁决阶段分离策略、任何新专家注册（含 CAT-Net 不进入 Agent 工具池）、提示词/控制器裁决逻辑修改、阈值/候选合并/证据分档/权重/标签规则修改、SFT、260/2000 图运行均保持未开展。

### §14.174-2 保留模块与正式工程基线能力
1. **§14.170 独立调查状态与只读审计**（`state_machine/investigation_state.py`、`investigation_audit.py`、`abstention_reasons.py`、`spatial_evidence_audit.py`、`scripts/analyze_investigation_audit_14170.py`、`validate_investigation_audit_14170.py`、`tests/test_investigation_audit_14170.py`）：保留独立调查状态、调查目标、调查事件、工具测量状态；Uncertain 原因细分（未测量/测量失败/测量后证据模糊/低可靠性/专家冲突/视觉证据冲突等）；强候选采纳与未采纳审计；PIM 实际复核贡献与潜在复核价值分析；空间证据引用、候选归属、请求区域及跨专家证据一致性审计；保留 §14.171 已完成的审计归因修复。所有审计由 `controller.py` 在 final verdict 与独立 synthesis 定稿后构建并放在 `counters`/result 旁，不进入 prompt、不改变可选动作、工具调用、结案条件与最终标签；异常被捕获不影响会话。
2. **§14.171 跨数据集评测能力**（`scripts/run_pilot50_experts_14171.py`、`run_pilot50_agent_group_14171.py`、`analyze_pilot50_14171.py`、`render_pilot50_report_14171.py`、`build_pilot50_workbench_14171.py`、`scripts/eval200_14142_common.py` 等）：支持多数据集匿名输入、离线 truth 关联、不同掩码类型；PROBE/TruFor/PIM 独立评测与 Agent 快判/深判对照；专家缓存复用、按批执行、sample_id 断点续跑、进度文件；总体/局部/定位/证据采纳/调用成本/弃权原因统计；HTML 审核工作台与生成脚本；Pilot50（50图，主指标46+CORD4观察）实验报告、配置与 records/traces 保留；脚本参数化支持后续80/260/2000图（manifest/samples/out/cache/truth/image-root/schema 等 CLI）。
3. **§14.172 CAT-Net 独立评测能力**（`scripts/run_pilot50_catnet_14172.py`、`analyze_catnet_pilot50_14172.py`、`render_catnet_pilot50_report_14172.py`、`build_catnet_pilot50_workbench_14172.py`、`tests/test_catnet_pilot50_14172.py`）：保留官方 `CAT_full_v2.pth.tar` 推理适配（真实 JPEG DCT/量化表输入）、raw/aligned响应处理、定位评测、互补性分析与工作台生成代码/结论；CAT-Net 不注册到 Agent 工具池、不增加提示词、不改变现有三专家配置；官方仓库 `/root/autodl-tmp/third_party/CAT-Net`、依赖与权重作为外部资源管理，缺 CAT-Net 时既有系统入口正常（仅显式运行 F 组脚本才读取外部资源）。
4. **§14.173 统一评测输入与批量恢复**（`utils/standard_eval_input.py`、`scripts/rebuild_eval30_standardized_14173.py`、`run_eval30_sequence_14173.py`、`analyze_eval80_14173.py`、`render_eval80_report_14173.py`、`build_eval80_workbench_14173.py`、`package_eval80_14173.py`、`finalize_eval80_14173.py`、`tests/test_standard_eval_input_14173.py`、`test_eval30_standardized_14173.py`、`test_eval80_analysis_14173.py`）：保留标准输入规范与数据准备/评测/分析/打包脚本。**正式评测数据准备标准**：原始数据集图片 → 必要时等比例缩放 → JPEG-q95 → 所有专家及 MLLM 共用同一份评测输入；最大长边 2048；最大像素总量 2,359,296；保持宽高比、仅缩小不放大；LANCZOS；JPEG quality=95、subsampling=2；GT 掩码最近邻同步缩放；保留原始分辨率、评测分辨率、缩放比例、输入哈希及 sample_id 映射；已符合规范的 q95 输入直接复用、避免重复压缩。该规范仅在数据准备阶段执行，不在每次专家调用/Agent推理时重复，历史评测输入不修改。保留成功样本独立落盘、失败样本记录、缺失结果恢复、预验证结果复用及缓存隔离；原始数据/标准数据与 zip 保留云端 `dataset/eval30_standardized/`、`dataset/eval80_standardized/`、`sft_data/eval30_standardized_14173_20261222/*.zip`。
5. **§14.174 记录口径工程修复**（`utils/eval_batch_records.py`、`tests/test_eval_batch_records_14174.py`）：修复单专家 runner 在复用已有记录（预验证/续跑）时 `records.jsonl` 被截断导致只包含本批新推理样本的问题；`run_pilot50_experts_14171.py`（A/B/C）与 `run_pilot50_catnet_14172.py`（F）统一由 `merge_batch_records`/`write_records_aligned` 生成内容与顺序完全一致的 `records.json`、`records.jsonl`（按 manifest 顺序），复用记录保留 `record_reused=true`、`reuse_source`（如 `preflight/trufor_4`、`preflight/catnet_4`、`unstandardized_A_probe_14173`），runner 支持 `--reuse-source`；`run_meta.json`/`batch_done.json` 增加 `n_new_inferred`/`n_reused`/`reused_sample_ids`/`reuse_source`，进度日志打印复用记录与最终 new/reused 统计。`scripts/run_perf_14156.py`（D/E Agent 正式 runner）也在批次结束统一以 `write_records_aligned` 重写 `records.json`/`records.jsonl`，消除共享并发执行顺序造成的 JSONL 与 JSON 顺序不一致；历史记录已回填并对齐：B TruFor batch1 为 15条=11新推理+4预验证复用（`preflight/trufor_4`），CAT-Net batch1 为 15=11+4（`preflight/catnet_4`），A batch1/batch2 分别为 15=6+9、15=8+7（旧未标准化A复用来源标记保留），C两批均15=15+0；D/E eval30 与 pilot50 各批 JSON/JSONL 同样按 manifest 顺序对齐；全部30图六组批 `records.json == records.jsonl` 且与 manifest 顺序一致。

### §14.174-3 保持不变的正式鉴伪策略与运行配置
- **策略不变**：沿用 main 的快判/深判提示词与控制器裁决策略；PROBE/TruFor/PIM 三专家统一工具池；专家自主首调、补测和结案权限；FIRST LOOK、LAST CHECK 现有配置；§14.169 最终标签一致性与预算分配修复；独立 synthesis 生成；不迁入调查与裁决阶段分离策略，不修改专家阈值、候选合并阈值、证据分档、模型权重及标签规则。
- **正式运行配置**（`docs/development/FORMAL_RUNTIME_CONFIG_14167.md`、`mllm/runtime_profiles.py`、`scripts/run_deep_profile.py`、`scripts/run_fast_batch_c6.py`）：模型 `Qwen/Qwen3-VL-8B-Instruct` 固定 revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`、BF16、greedy temperature=0、non-thinking；快判批量 `fast_batch_c6`（shared_batch/c6，快判模式，无 local/synthesis 为既有行为）；深判默认原始串行 `deep_serial_a`（Transformers c1、release per_sample、无 Prefix Cache，单图入口 `main.py` 保持原默认）；批量优先 `deep_vllm_d`（vLLM 0.35 HTTP、concurrency=4、FLASH_ATTN、Prefix Cache on、Batch Invariance on、max_model_len=65536、gpu_memory_utilization=0.78、max_num_seqs=4、max_num_batched_tokens=8192、limit_images=16、mm_processor_cache_gb=4.0、seed=0；`deep_vllm_c` 为 BI 关闭的开发配置）；deep 工具集 `("probe","trufor","pim")`、`last_check=True`、`candidate_exclusion=True`；独立 synthesis max_new_tokens=1024，调查 max_new_tokens=2048。CAT-Net 不在工具池。

### §14.174-4 §14.170–§14.173 最终实验结论（保留关键结果）
1. **完整80图构成**：76张参与主指标，4张 CORD 仅作观察；主指标 Real25/Fake51、局部 Tampered46/Not tampered30、真实性类别 R25/G5/T41/E5。
2. **总体判对**：PROBE 35/76（46.1%）、快判 D 43/76（56.6%）、深判 E 39/76（51.3%）；Real FP均0，D/E Recall偏低（37.2%/31.4%）且弃权4/7，均低于 always_fake 51/76（67.1%）。
3. **局部编辑（46张）**：TruFor、PIM 各定位命中30张，CAT-Net 11张，TruFor+PIM 联合定位命中35张（加CAT仅+1：原50 OpenForensics f8a7288a50d142989b93；新增30图 12→12 无新增）；深判 E 最终仅检出9张（TP9/FP0，编辑主动弃权12、错误25）。
4. **新增15张编辑图**：TruFor+PIM 联合定位命中12张；Agent 实际调用的专家中存在定位命中9张（E 调用 TruFor 覆盖15张、命中9张，PIM 仅调用2张无额外增量）；最终 E 仅1张判为 Tampered（FFHQ 39674 `26d2a7d1e34b48afe9fc`），编辑主动弃权4、其余判 Real/Not tampered。
5. **新增15张编辑图调用路径**：15/15 全部首调 PROBE，随后尝试结案，再经 LAST CHECK 补调 TruFor；仅1张主动调用 PIM（FFHQ 21781 `d65c4d2827e6735fec67`，post_verdict_autonomous），另1张经复核调用 PIM（FFHQ 41624 `1a4ee05b9cc22fbf8fff`，last_check_retest）。
6. **CAT-Net 补充**：原50图独立补充1张定位命中（OpenForensics 49e74a2806/f8a7288a50d142989b93），新增30图无新增联合定位覆盖；暂不接入 Agent 工具池。CAT-Net 全80 hit11/46、像素macro F1 .211、未编辑any-high12/30（.49%面积），成本高（915.5MB权重/26-27GB显存/0.887-1.690s每图）。
7. **统一预处理**：解决本轮14张超大图OOM（旧 B TruFor batch1 4/15缺失npz，`TruForCUDAOutOfMemory`）；标准化后30/30六组0失败0OOM；14张缩放图片中13张 PROBE 分数下降，平均绝对变化0.0618（中位数.0176、最大.3158；ACA .6269/Fake→.3110/Real跨0.5阈值，决策正确17→16），未缩放16张分数完全一致；记录潜在压缩/DCT影响，暂不调整阈值。
- **其他结论**：CAT-Net 不默认接入；文档域最弱（DocTamper 0/8、AIForge仅TruFor局部4/6且 E TP0/14）；人脸不均衡（OpenForensics B8/8/E4/8，FFHQ GAN/Diffusion B局部2/5、1/4，E1/5、0/4）；Agent主要瓶颈为证据采纳与调查时机/路由（专家命中35/46但E TP9，投递命中未采纳18，强证据14采纳6未采纳8，未调用PIM的编辑E 29/43/D 27/39可命中）。

### §14.174-5 后续计划（按顺序）
1. **① 修复跨专家空间证据中的包含关系及投递语义**：保留现有 IoU 合并阈值（mask IoU≥0.20）同时增加双向掩码覆盖率，区分同区重合、包含支持、部分支持、独立响应，分别投递实际测量事实与候选合并状态，避免把“未合并”误读为“未复现异常”；对应 KNOWN_ISSUES AN-1。
2. **② 迁移已验证的调查/裁决策略**：结合 §14.145–§14.155 与 `DEEP_STRATEGY_REVIEW.md`，选取已验证有效的调查状态、调查与裁决分离、首调选择和主动复核策略进行迁移（本轮不实施）。
3. **③ 改善高可靠性局部证据采纳、合理反证及弃权判断**：围绕强候选采纳/反证门槛、局部弃权校准、证据标准一致性（AN-2/AN-3/AN-4/AN-5）。
4. **④ 独立测试 DTD 文档专家**：与前述工作并行；不改现有三专家工具池/策略，先独立评测（AN-6）。
5. **⑤ 完整260图横向回归，确定正式 Base**：用统一标准输入与固定配置完成完整260图回归，冻结正式 Base。
6. **⑥ 准备并开展2000图跨数据集及外部模型横向评测**：在正式 Base 上开展；关注显存/稳定性与压缩痕迹影响。
- **SFT**：保留为后续优化方向，根据正式 Base 表现决定开展时间；本轮不开展。空间证据修复、策略迁移、DTD、260、2000、SFT 均待用户后续安排。

### §14.174-6 测试、合并与交付
- 工程修复新增 `tests/test_eval_batch_records_14174.py` 4项；专项回归 12 passed；全量 `pytest -q` **2048 passed, 6 skipped, 2 warnings in 81.39s**（退出码0）。
- 分支提交并推送 `codex/deep-investigation-audit`（`6c3f9f8d`）后，以无 PR 方式合并到 latest `main`（合并前 `origin/main`=`f5d62418`，merge commit `043409ae`，parents `f5d62418` + `6c3f9f8d`；无冲突）；合并后在 `main` 重新运行全量 `pytest -q` = **2048 passed, 6 skipped, 2 warnings in 79.78s**（退出码0）。云端主目录 `/root/autodl-tmp/innovation_project` 已切换到 `main` 并同步至远端（推送验证见操作日志补记）；保留原实验分支与实验数据；不重新运行模型评测，已有离线记录/回放复用；原始数据、权重、大压缩包、raw float npy、workbench 二进制不入 Git。
- 云端标准数据/工作台路径：`dataset/eval30_standardized/`、`dataset/eval80_standardized/`；`sft_data/eval30_standardized_14173_20261222/{REPORT.md,analysis80/,workbench80/index.html,eval30_standardized_14173.zip,eval80_standardized_14173.zip,eval80_workbench_14173.zip}`；`sft_data/pilot50_cross_domain_14171_20261222/`、`sft_data/catnet_pilot50_14172_20261222/` 保留。

## §14.175 TruFor/PIM 跨专家空间包含关系计算、证据投递与真实深判对照（2026-12-23，分支 `codex/spatial-evidence-coverage`，基于 `origin/main` `78aa8c01`，未合 main）

### §14.175-1 范围与不变约束
- **目标**：修复 TruFor 与 PIM 跨专家空间包含关系计算及证据投递语义，解决“小区域被大区域包含但原 mask IoU<0.20 未合并→旧提示写成未记录同区交叠/不能同区共同支持→模型误称未复现异常”。仅修改空间事实计算、表达及相关引用/审计/synthesis 一致性。
- **保持不变**：候选生成、`MERGE_IOU=0.20` 原一对一合并规则、候选排序/数量限制、稳定候选 ID；鉴伪策略、三专家池、专家阈值、首调/PIM复核策略、LAST CHECK 其他逻辑、调查阶段、模型权重与推理配置；不接新专家、不 SFT、不开展完整80/260/2000图评测；未合并 main。
- **分支与提交**：从最新 `origin/main` `78aa8c01` 新开 `codex/spatial-evidence-coverage`。代码提交 `1f2be5a2`（空间关系计算/表达/同步/脚本/12测试）→`09078e9c`（将新提示尾句限定到已有跨专家上下文的 token，保持单专家首返提示与 main 逐字一致）；数据/分析/文档后续提交并推送当前分支。

### §14.175-2 实现能力
1. **独立实际掩码空间关系**（新增 `state_machine/spatial_relations.py`，`candidate_regions.py` 增 `build_candidates_with_spatial`，原 `build_candidates` 行为不变）：在原始响应组件可访问时、原合并/排序/截断后，基于标准化坐标系 TruFor/PIM 原始响应掩码（map≥0.5 组件）计算所有已投递候选（含历史候选，如 21781 c3）跨专家配对：`mask_iou`、`trufor_covered_by_pim`、`pim_covered_by_trufor`、面积/面积占比、`pim_in_trufor_mask`/`trufor_in_pim_mask`（mean/peak/high_response_fraction/response pixels/TruFor reliability），以及 `bbox_response_stats`（单独 bbox 统计）。统一 `mask_basis="actual_response_mask"`；bbox 统计 `region_basis="bbox"` 并明确不能由 bbox 推断包含；缺实际掩码标记 `mask_relation_available=false`/`bbox_region_statistics_only`。保留多对一/一对多关系。
2. **集中阈值/分类**：`SPATIAL_RELATION_THRESHOLDS={"overlap_mask_iou":0.20,"containment_coverage":0.80,"partial_overlap_coverage":0.20}`；按优先级 `disjoint`（无交集）→`overlap`（IoU≥0.20，沿用合并阈值但合并仍由原规则）→`containment`（IoU<0.20且≥一方向覆盖≥0.80，标注 `pim_contains_trufor`/`trufor_contains_pim`）→`partial_overlap`（未达上二者但≥一方向覆盖≥0.20）→`weak_overlap`（少量交集双向覆盖<0.20）。阈值仅描述不决定标签。
3. **证据投递语义**（`controller.py`）：`_pim_region_check` 保留 legacy `same_region_support` 与 bbox 数值，明确 `same_region_support=false` 仅表示未按原规则合并为同一候选，不等于无响应/无空间关联；请求区/此前候选/`independent_candidates` 增补实际掩码关系字段与 `independent_candidate_details`，包含/重合的 PIM 自有候选不得写成其他位置/不同区，只有 disjoint 标为独立热点，缺掩码只报 bbox。深/快局部提示使用实际计算值，聚合同一当前候选的多个关系并保留各 peer 候选 ID/关键数值；说明包含关系只是补充证据、不等同已合并/同一编辑事实确认、大范围可能完整对象或背景/弥散/低特异性，两种调用顺序均适用。首返单专家提示保持 main 逐字一致，避免影响 PIM 复核路径。
4. **模块同步**：`evidence_tokenizer.py` 模型可见顶层 `candidate_spatial_relations`/basis/thresholds/note，候选 compact refs 与 `pim_region_check` 新字段；`utils/evidence_ledger.py` 将覆盖率/实际掩码响应/可靠性/bbox 统计登记到正确专家/候选路径并支持引用；`spatial_evidence_audit.py`、`investigation_audit.py`、`investigation_state.py` 同步只读关系/独立候选关系/审计状态；`synthesis_report.py` 按实际掩码关系自然复述并区分包含/已合并，不再把 legacy false 或独立列表说成未复现/无关。同区引用校验允许真实 `overlap`/`containment` 且 evidence ID/候选归属一致的双专家支持，仍拒绝 disjoint/partial/weak/无关系的虚假同区共同支持声明；未新增独立结案检查、强制补测或标签规则。

### §14.175-3 第一阶段离线回放（`offline_replay/`）
- 复用 §14.173/§14.171/§14.169/§14.141 缓存与历史 trace，不运行模型/专家。80/80 样本 `step1_vs_legacy`、`step2_vs_legacy`、`reverse_vs_legacy` 等价 true；80/80 历史 step1 候选一致、5/5 历史双专家 step2 候选一致；历史 trace 覆盖80/80。共353对关系：disjoint 244、containment 41、partial_overlap 20、weak_overlap 11、overlap 37；按样本（可多类型）disjoint 69、containment 28、partial_overlap 16、weak_overlap 10、overlap 26。候选数量/排序/稳定 ID/原合并结果均不变；分离/弥散不被描述为同区印证。
- 16代表案例（6必选+5历史双专家+5关系/真值对照）：16/16 legacy等价、候选顺序一致；覆盖多对一包含、已合并/部分/弱/分离、真实未编辑、自然高响应、历史单专家与反序。21781 实测：c1/c2/c3 vs c4 均 containment/pim_contains_trufor；mask IoU 0.040226/0.031732/0.017772；TruFor被PIM覆盖100%；TruFor实际掩码内 PIM mean 0.884316/0.905513/0.829430、peak 0.929412/0.921569/0.874510、high100%、TruFor可靠性均值 0.679388/0.666646/0.620480；bbox内 PIM mean 0.881112/0.903047/0.832412/high100%；c4实际掩码面积80297px≈16.8%、bbox面积≈24.8%，三组关系均保留；旧提示“无同区mask交叠/其他位置独立候选c4”被新包含关系与 `merged_by_existing_rule=false` 文案替代。产物：`all80_spatial_scan.csv`、`all80_spatial_summary.json`、`ffhq21781_before_after.json`、`ffhq21781_relations.csv`、`selected_cases_summary.csv`、`cases/*.json`、`heatmaps/*.jpg`（16张，21781含历史c3关系标注）。

### §14.175-4 第二阶段真实深判对照（A0=main §14.174 vs A1=§14.175）
- **设计**：16代表样本（标准化80图，同一绝对路径manifest、同一 shared cache/probe_cache、同一 Qwen3-VL-8B-Instruct revision `0c351dd0…`、`deep_vllm_d`：vLLM0.35 HTTP/并发4/FLASH_ATTN/PrefixCache on/BatchInvariance on/max_model_len65536/gpu_util.78/max_num_seqs4/max_num_batched_tokens8192/limit_images16/mm_cache4.0/seed0/BF16 greedy non-thinking；工具池probe/trufor/pim、last_check=True、candidate_exclusion=True，模型自主调用结案）。A0 worktree `innovation_project_a0_14175` @`78aa8c01`；A1 当前工作区 @`09078e9c`。A0 16/16、0fail、墙钟684.902s；A1 16/16、0fail、墙钟799.191s。
- **调用/提示一致性**：16/16 调用序列完全相同；5/5 双局部样本（21781、41624、1dcc、bb29、1002）首个不同 prompt 仅在 PIM 返回后的决策轮，之前 prompt hash 全同；11/11 单局部样本两臂整个 prompt hash 轨迹一致（首专家提示逐字一致）。两组均首调 probe；无双专家以外的策略变化。
- **检测/成本（自主运行）**：A0=A1 完全相同：总体 correct9/wrong4/abstain3；局部 correct10/false_negative4/abstain2/false_positive0；编辑7张 TP1/漏检4（21781、9442、b1fe、5753）/弃权2（41624、1002）；9张真实全部正确 Not tampered；定位编辑均值 bbox IoU .1328/mask IoU .1185（仅39674有预测区域 .9296/.8294）；采纳 abstain2/not_tampered13/trufor_only1；expert_calls均值2.3125、model_turns均值5.25；耗时均值154.59s vs187.58s（排队/服务端差异，调用轮次相同）。无新增overclaim/候选混淆/同区引用拒绝；两组 evidence_check issue 各1（1002旧有，非新同区引用错误）。
- **模型空间理解/表达**：A0 非 disjoint 双专家中理解2（41624/1dcc）、未提及1（bb29 partial）、虚假否认1（21781 containment）；A1 理解3（41624/1dcc/21781）、partial误述1（bb29把c5 partial_overlap写成“无实际掩码交集（disjoint或partial_overlap）”，事实投影正确属模型误读）。A1 21781 决策轮明确承认“pim 的 c4 与 trufor 的 c1/c2/c3 存在空间包含关系”，旧提示错误措辞/独立候选冲突为0；synthesis A0 21781 写“与TruFor检测区域无重叠”（虚假否认），A1 不再写无重叠但省略关系；A1 41624 准确引用实际掩码 overlap 0.638/同区可靠性均值0.400/按规则合并c1，仍 Uncertain；1dcc 两组均理解 overlap；bb29 新 partial 混述未改变正确 Real/Not tampered。A1无新增真实同区引用拒绝。
- **冻结前缀辅助回放（单独报告，不混入自主指标）**：11张单局部样本全部做冻结历史前缀+强制第二专家(PIM)调用；第二专家返回消息由各arm生产controller用真实缓存生成（7图附件均存在，`pil_images_attached=7`），同一vLLM深判配置生成下一决策轮。A1 0例虚假否认 vs A0 2例（5756 partial被说成未复现/无交叠；e84a containment被说成无同区mask交叠）；e84a A1明确复述pim_contains_trufor/未合并，5756 A1明确partial_overlap(mask_iou0.065)与disjoint c2/c3；但结果混合：A1 4例(3c8f/7a27/9b01/a0ed)在单轮选择重复<call_trufor>无verdict，A0 7a27退化重复无verdict；A1 784c verdict由Fake/Tampered变Real/Not tampered（事实理解但采纳反向），26d2变Fake/Tampered（相对A0 Uncertain更贴真值），e84a变Uncertain；560c A1仍省略weak_overlap；因此冻结单轮仅证明事实复述改善与模型采纳仍不稳，不作为检测改善依据。

### §14.175-5 最终6问结论
1. **21781空间证据表达错误**：已解决（实际掩码containment、100%覆盖、区域响应/可靠性、bbox/mask分离、旧错误措辞消除、tokenizer/ledger/引用/审计/synthesis同步；A1自主模型明确承认空间包含不再称无交叠/未复现；最终检测仍漏检属采纳问题）。
2. **实际掩码包含 vs bbox统计**：实际掩码基于map≥0.5组件，21781三对mask IoU .040/.032/.018<.20、TruFor被PIM覆盖100%、PIM在实际掩码内mean .884/.906/.829/high100%/可靠性均值.679/.667/.620；bbox内mean .881/.903/.832，c4实际掩码面积16.8% vs bbox24.8%；两者分开登记，bbox统计不推断包含、缺掩码只报bbox。
3. **模型能否理解大小区域关系**：部分/不稳定；自主A1对21781 containment及41624/1dcc overlap能准确复述，但bb29 partial误写成无交集、21781 synthesis省略关系、560c/5756弱/部分常被忽略；冻结回放e84a/5756复述改善但出现重复调用和采纳反向。需后续提示使用/采纳优化或SFT。
4. **局部检出/误报/弃权是否改善**：自主无变化（总体9对/4错/3弃权；局部10对/4漏检/2弃权/0误报；定位不变；21781等4编辑仍漏检，41624/1002仍弃权），冻结辅助结果混合不计入；本轮仅修复空间事实与投递，不改善检测性能。
5. **是否建议合并main**：建议用户复核后合并；仅空间证据计算/表达/引用/审计/synthesis一致性，工程测试/离线80等价/自主对照无回归且21781工程表达错误已修；不宣称检测性能提升，残余模型行为另列；当前未合并main。
6. **留待后续**：调查裁决分离/时序与PIM路由（11/16未调PIM；AN-4/AN-5）；证据采纳优化（21781承认包含仍Not tampered、b1fe/5753/9442强证据被自然解释否决、41624/1002弃权、39674非强采纳不一致；AN-2/AN-3）；提示/校准或SFT（partial/weak误读或忽略、synthesis省略已提供关系、冻结单轮重复调用/退化重复/裁决漂移）；AN-7状态文字一致性、AN-8缩放/显存等沿用KNOWN。

### §14.175-6 测试、交付与验证
- 新增 `tests/test_spatial_evidence_coverage_14175.py` 12项（分类阈值、实际掩码vs bbox、多对一/历史c3、原合并等价、PIM区check bbox/mask/缺mask、tokenizer/ledger/引用接受containment拒绝disjoint、独立候选legacy语义、首返提示兼容、containment note、反向PIM→TruFor、space/investigation审计、synthesis自然化、单专家首返尾句兼容）。
- 全量 `pytest -q` = **2060 passed, 6 skipped, 2 warnings in 80.84s**（exit0）。
- 交付：`state_machine/spatial_relations.py`及8模块修改；`scripts/{replay_spatial_relations_14175,prepare_spatial_real_compare_14175,analyze_spatial_real_compare_14175,capture_forced_second_messages_14175,replay_frozen_second_turn_14175}.py`；`tests/test_spatial_evidence_coverage_14175.py`；`sft_data/spatial_evidence_coverage_14175_20261223/{offline_replay,real_compare,REPORT.md}`（真实records/traces、逐图CSV、证据包/21781完整对话、热图、冻结回放）；原始数据/权重/raw float npy/大压缩包不入Git。

## §14.176 跨专家空间证据紧凑表达与 synthesis 作用域收敛（2026-12-23，分支 `codex/spatial-evidence-coverage`，基于 §14.175，未合 main）

### §14.176-1 范围与不变约束
- **目标**：解决 §14.175 A1 在16图深层对照中暴露的投递膨胀（累计输入 token A1 1,590,361、墙钟799.191s；5张双专家样本合计输入+147k、1002末轮59,606接近65,536、21781末轮 `spatial_relation`54次/`merged_by_existing_rule`27次）及 synthesis 在11张仅单专家样本上多注入通用提示（每图+40 tokens、报告全变）问题。
- **保持不变**：§14.175 实际掩码计算、双向覆盖率、区域统计、五种分类与阈值；原 `MERGE_IOU=0.20` 合并规则、候选数量/排序/稳定ID/归属；专家权重/阈值/强候选、首调/PIM复核/证据采纳策略；LAST CHECK/最终标签校验/调查流程/工具预算；快判/模型权重/推理配置。本轮只优化表达和投递范围，不新增控制器规则，未合 main、未扩展完整80图、未开展 SFT/其他鉴伪策略调整。
- **代码提交**：`ceb7c4dc`（compact spatial_evidence、作用域收敛、首轮分析与测试）→`b087d10f`（发现41624/1dcc 模型可见 candidate_regions 仍嵌 legacy overlap 完整关系，按 has_spatial 去除 overlap/派生字段并更新候选 note）→`6b08f932`（双专家 synthesis 抑制候选摘要旧 overlap 措辞，避免重复 IoU/覆盖率）。最终 A2 使用 `6b08f932` 完整重跑，旧首轮产物不采用。

### §14.176-2 实现能力
1. **后台完整 vs MLLM 紧凑表达**：`state_machine/spatial_relations.py::format_spatial_evidence_compact` 生成唯一模型可见 `spatial_evidence`（`basis=actual_response_mask`、唯一 `legend` 五类定义/合并规则/未合并≠无交集/交集≠同一编辑事实确认/bbox 独立说明、每个非 disjoint 一条紧凑句含候选ID/专家归属/关系与包含方向/实际mask IoU/双向覆盖率/双方实际mask内 mean/peak/high 与 TruFor 可靠性/合并状态、disjoint 按候选ID归组）；后端 `evidence_token` 完整 `candidate_spatial_relations`、`pim_region_check`、候选 refs 原样保留供 ledger/trace/audit。
2. **模型可见去重**：`evidence_tokenizer.py` 模型可见 `candidate_regions` 去掉 `spatial_relations`，并在 `has_spatial` 时去掉 legacy `overlap` 完整对象与 `cross_expert_overlap_iou/bbox`（后端保留），候选 note 指向 `spatial_evidence`；`pim_region_check` 紧凑为 bbox 口径 requested/prior 统计+候选元信息，移除 `candidate_spatial_relations`/阈值/嵌套 `actual_mask_response`/`bbox_response_stats`/`spatial_relations`；旧长 note 删除。5双专家 PIM 可见 JSON 46k–69k→14.8k–15.5k chars。
3. **提示/反馈指针化**：`controller.py` 深/快局部提示及 PIM check note 只保留短指针与必要语义提醒，不再重复任何关系数值；无跨专家关系时保持原单专家提示逐字一致。`utils/evidence_ledger.py::Ledger.summary` 排除 `candidate_regions.*`/`pim_region_check.*`/`candidate_spatial_relations.*` 字段值，仅保留核心指标+候选ID列表+空间关系组数/候选对+指向已投递 token 的 `candidate_regions`/`spatial_evidence`/`pim_region_check` 的指针；数值登记与引用校验不变。
4. **synthesis 作用域**：`state_machine/synthesis_report.py` 无跨专家空间关系（仅TruFor/仅PIM）时完整恢复 §14.174 main 的通用句、写作检查、PIM复核自然文案及返回字段（不新增 `spatial_relation_count`），与 A0/main 逐字一致；存在实际跨专家关系时仅输出一块 compact `spatial_evidence`（legend一次+关系句+disjoint归组），PIM复核/独立候选只留 bbox/legacy 指针，并抑制候选自然摘要中的旧 `两专家热区…重叠程度…` 句避免重复；保留独立 synthesis、不重判标签。

### §14.176-3 离线回放与真实深判验证
- **离线回放（复用§14.175 80图）**：`scripts/verify_spatial_offline_14176.py` 结果 `real_compare/analysis_14176/offline_calculation_check.json`：80/80候选数量/顺序/稳定ID/合并计数/关系计数/反序与§14.175完全一致，16案例62条完整关系字段一致，`mismatch_count=0`。
- **真实深判（同manifest/顺序/shared cache/probe_cache/Qwen3-VL-8B-Instruct `0c351dd0…`/deep_vllm_d：vLLM0.35 HTTP、c4、PrefixCache on、BatchInvariance on、FLASH_ATTN、65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking）**：A0=§14.174 main@`78aa8c01`复用、A1=§14.175@`09078e9c`复用、A2=本轮@`6b08f932`新跑；三组16/16 records、0 failures，墙钟 A0 684.902 / A1 799.191 / A2 705.733s。
- **汇总指标（A0/A1/A2）**：累计输入 1,443,007 / 1,590,361 / 1,443,267（A2 较A1 −147,094，−9.25%；较A0 +260，+0.02%）；末轮输入 411,487 / 501,507 / 410,790；生成 31,136 / 31,857 / 31,927；synthesis 输入 149,890 / 156,352 / 152,313（较A1 −4,039，−2.58%；较A0 +2,423，+1.62%）；模型轮次84/84/84；专家调用37/37/37；A2最大末轮37,432（41624，A1最大59,606 1002）。
- **单/双专家分解**：11/11 单专家样本 A0=A2 逐项全等（prompt hashes/raw outputs/verdict/local/synthesis prompt SHA/synthesis文本/report/input/synthesis input 9项checks全11/11；A1 synthesis每图+40共+440，A2恢复95,924=A0）；5/5 双专家累计输入 A0 606,191/A1 753,545/A2 606,451（较A1−19.52%）、synthesis 53,966/59,988/56,389；PIM可见JSON合计 75,173/275,892/76,253（A2较A1−72.36%）、PIM note 11,872/19,799/10,634（−46.29%）、last prompt 452,493/685,027/447,078（−34.74%）；5双专家最后 prompt `spatial_relation`/`merged_by_existing_rule`/`mask_iou` 计数全部归零（21781 A1 54/27/37，1002 A1 393/42/73，bb29 A1 77/42/59）。
- **一致性与质量**：三组工具路径16/16相同（5双 probe|trufor|pim、11单 probe|trufor）；逐图 verdict/local 完全相同：总体 correct9/wrong4/abstain3（编辑26d2正确；FN4=21781/3c8f/784c/7a27；弃权3含41624/1002/1dcc）、局部 correct10/FN4/abstain2/FP0、采纳 not_tampered13/abstain2/trufor_only1、定位均值 .1328/.1185；格式失败0/截断0/校验失败0；空间审计 findings 仅3c8f/7a27与三组一致；1002 `evidence_check_status` A0/A1 failed（旧反馈仍保留虚构0.75阈值句）→A2 pass_after_correction（最终 Uncertain/Uncertain 不变）。
- **21781/1002/bb29 模型可见事实与报告**：产物 `analysis_14176/prompts/<sid>/<arm>_{pim_decision_prompt,last_prompt,pim_evidence_turns,final_report.md,final_report.json}`。21781 A2 第5轮推理明确“PIM 响应区域与 TruFor c1/c2/c3 存在实际掩码包含关系（如 c1 ⊂ c4），包含不能等同同一编辑事实/未合并”；LAST CHECK 重写轮未复述包含，synthesis 省略（not_mentioned），最终仍 Real/Not tampered（漏检）；A0 旧虚假否认消失。1dcc A2 推理/ synthesis 均准确复述 overlap 0.745；41624 两轮均复述 overlap 0.638；1002 正确识别 disjoint；bb29 A2 不再出现 A1 的“c4/c5 无实际掩码交集（disjoint 或 partial_overlap）”误述（partial_overlap 误述检测 A0 false/A1 true/A2 false），仅提 c4–c1 真实 disjoint，仍未提 c5–c2 partial（not_mentioned）。
- **空间理解统计**：模型（非 disjoint 双专家4张）A0 understood2/false_denial1/not_mentioned1；A1 understood3/false_denial1；A2 understood3（21781/41624/1dcc）/not_mentioned1（bb29），无虚假否认。synthesis A0 understood2/false_denial1/not_mentioned1；A1 understood2/not_mentioned2；A2 understood2（41624/1dcc）/not_mentioned2（21781/bb29），无虚假否认。
- **交付**：`REPORT_14176.md`；`real_compare/A2_deep_vllm_d/{records.json,records.jsonl,traces/,run_meta.json,...}`；`analysis_14176/{summary_14176.json,per_image_compare_14176.csv,dual_expert_details_14176.csv,single_expert_equality_14176.csv,key_prompt_metrics_14176.csv,detail_14176.json,offline_calculation_check.json,prompts/}`；`scripts/{verify_spatial_offline_14176.py,analyze_spatial_compare_14176.py}`；`tests/test_spatial_evidence_compact_14176.py`（10项）。全量 `pytest -q` = **2070 passed, 6 skipped, 2 warnings**（exit0；最终代码 `6b08f932` 后验证）；`dataset/benchmark200_v2_preview.zip` 未动/未提交。

### §14.176-4 结论与合并建议
1. **精简效果**：相对 §14.175 A1，A2 累计输入 −9.25%、末轮 −18.09%、synthesis −2.58%、墙钟 −11.69%、双专家 PIM 可见 JSON −72.36%、最后 prompt −34.74%，重复字段计数归零；但相对 §14.174 A0，总输入基本持平（+0.02%，A2新增 compact 空间事实）、synthesis +1.62%、墙钟 +3.04%（服务调度/21781重写变化），不能宣称相对A0全面降本；11单专家 prompt/输出/synthesis 与A0逐字一致；synthesis 作用域 bug 已修复。
2. **事实表达/采纳/检测分开**：工程事实表达已正确（21781/41624/1dcc understood；bb29不再误述partial；A2无虚假否认）；模型采纳不变（21781仍漏检，41624/1002仍弃权）；最终检测三组逐图完全一致，无性能变化、无回归。
3. **剩余问题（KNOWN_ISSUES AP）**：高强/包含证据采纳与弃权校准仍为主瓶颈；21781 最终重写丢失包含关系且 synthesis 省略；bb29 省略 c5 partial_overlap；synthesis 对重要关系仍可能省略；1002 状态变化不等同检测收益；11/16未调用PIM；完整80/260/2000/SFT/DTD未开展。
4. **合并建议**：建议用户复核后将 §14.175 与 §14.176 一起合并 main（空间计算/表达/引用/审计/紧凑投递/synthesis作用域工程修复完整、离线和真实回归通过、无检测回归），但当前按要求未合并，仅推送分支。

## §14.177 主候选与全部候选空间关系表述作用域修复及代表样本验证（2026-12-23，分支 `codex/spatial-evidence-coverage`，验证后合并 main）

### §14.177-1 范围与不变约束
- **问题**：§14.176 A2 的 `controller.py::_spatial_relation_note_hint` 在深判 `_deep_local_evidence_note`/快判 `_fast_local_evidence_note` 中以主候选过滤后的 `top_relations` 生成提示，却使用“本组跨专家实际掩码无交集/本次存在…”等未限定候选的全局措辞；bb29 PIM 主候选 c4 与 TruFor c1/c2/c3 disjoint、次候选 c5 与 c2 partial_overlap 时，提示出现“本组无交集”，与同一轮 `spatial_evidence` 的 partial 事实冲突。
- **保持不变**：实际掩码关系计算、五类阈值、IoU 合并/候选排序/稳定ID/归属、专家阈值、强候选、首调/PIM复核/证据采纳、LAST CHECK/最终标签校验/调查流程/预算、快判/模型/推理配置、§14.176 紧凑 `spatial_evidence` 数据结构；不新增控制器规则，未开展大规模/策略/SFT。
- **代码提交**：`27a7fd48`（controller 作用域修复+8项回归测试）；文档/验证数据/报告随后提交；验证后合并 main。

### §14.177-2 实现
- 新增 `_spatial_relation_pair_phrase()`（仅专家/候选ID/包含方向，无指标数值）；重写 `_spatial_relation_note_hint(relations, *, current_expert=None, main_candidate_id=None)`：
  1. 有主候选上下文时按当前专家侧候选ID筛选主候选关系，显式限定“主候选专家+候选ID+对方专家/候选ID”；
  2. 同时遍历完整 `token_relations`，对主候选之外的相交关系（如 bb29 PIM c5–TruFor c2 partial_overlap）简短列出候选对及关系类型；
  3. 仅当完整关系列表全部为 disjoint 才输出“本次全部跨专家候选对均为实际掩码无交集”；混合情况下只限定主候选及明确 peer 的 disjoint（如“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集”）；
  4. 详细覆盖率/响应/可靠性/合并状态仅指向 `spatial_evidence`，不重复数值；保留 overlap/containment/partial/weak 语义提醒。
- 调用同步：深判/快判均传入完整 `token_relations`+`current_expert`+`main_candidate_id`；深判 else 分支改为依据 `relation_sentence` 避免有完整关系时误报缺关系；移除无用 top_relations 变量。反向 PIM→TruFor 按 `trufor_candidate_id` 过滤主候选关系。
- 同步检查：`Ledger.summary`/状态提示无全局无交集冲突；独立 synthesis 上下文继续使用 compact `spatial_evidence` 逐条 relations+disjoint 归组，无“全部无交集”措辞（新增测试覆盖），无需改 `synthesis_report.py`/`evidence_tokenizer.py`/`evidence_ledger.py`。

### §14.177-3 回归与代表样本真实对照
- **测试**：新增 `tests/test_spatial_relation_scope_14177.py` 8项（bb29混合作用域、仅全disjoint、21781三peer containment、overlap+disjoint peers、deep/fast bb29 note、PIM→TruFor反序+混合关系、synthesis/ledger作用域）；全量 `pytest -q` = **2078 passed, 6 skipped, 2 warnings in 79.55s**（exit0，@27a7fd48）；80图离线回放 mismatch_count=0。
- **真实对照配置**：复用§14.176实际证据/配置，6张代表样本（21781、41624、784c单局部、1dcc、1002、bb29；同顺序manifest `manifests/samples_6_14177.json`、同shared cache/probe_cache、同Qwen3-VL-8B-Instruct `0c351dd0…`、同deep_vllm_d：vLLM0.35 HTTP/c4/PrefixCache on/BatchInvariance on/FLASH_ATTN/65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking）。A2=§14.176 `6b08f932`复用；A3=@27a7fd48新跑：6/6 records、0 failures，13:12:48–13:19:29 CST，墙钟347.588s。
- **逐图对照（A2→A3）**：6/6调用序列相同、verdict/local相同、实际模型可见证据JSON完全一致、完整空间关系/候选digest一致；输入token合计 703,482→673,790（−29,692，−4.22%；其中21781轮次6→5、−29,848；41624/1dcc各+62、1002+189、bb29−157、784c0）；生成 13,378→12,232（−8.57%）；synthesis输入 73,648→73,743（+95，+0.13%）；elapsed 1,134.062→1,079.127s（−4.84%）；模型轮次36→35、专家调用17→17。
- **验收点**：bb29 A2旧全局句“本组跨专家实际掩码无交集”在A3消失，A3输出“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集；另有 PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）…未合并不等于无交集…”；A3中间轮明确提c5–c2 partial，最终推理/synthesis省略但无矛盾表述，仍Real/Not tampered。21781 A3提示明确“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）存在实际响应掩码空间包含关系（containment）”，evidence JSON/3条关系完整；最终Reasoning保留三者containment（轮次6→5），synthesis仍省略、最终仍Real/Not tampered（采纳不作为本轮验收）。41624/1dcc提示主候选overlap+其TruFor c2/c3或c1/c3 disjoint，synthesis继续准确复述overlap（0.638/0.745）。1002全部6对disjoint，A3明确“本次全部跨专家候选对均为实际掩码无交集”；最终Uncertain/Uncertain，A3 evidence_check 原记录 failed 已由§14.178复现更正为旧校验器误判合法规则阈值 0.90/0.75（非模型虚构，原始记录保留；修复后回放全轮通过；A2原为pass_after_correction）。784c单局部专家 hints/prompt/synthesis/report/输入/输出/轮次全部与A2逐字相同。反向PIM→TruFor与混合关系由合成单测验证；证据摘要/状态/synthesis上下文无相同作用域冲突。
- **产物**：`real_compare/A3_scope_14177/`、`analysis_14177/{summary_14177.json,per_image_compare_14177.csv,detail_14177.json,prompts/}`、`scripts/analyze_spatial_scope_compare_14177.py`、`REPORT_14177.md`。

### §14.177-4 残余问题与合并
1. **残余（记录，不本轮处理）**：模型最终采纳仍不稳（21781识别containment仍Real/Not tampered；41624/1002弃权）；bb29/21781 synthesis仍省略重要关系；1002 A3 evidence_check 原记录 failed 已由§14.178确认是旧校验器误判合法阈值0.90/0.75（非模型虚构，原始记录保留，修复后回放通过；见§14.178）；主动调查/PIM路由/证据采纳/合理弃权/最终报告遗漏仍按 KNOWN_ISSUES AP/AQ/AR 挂起；不做SFT/策略调整/大规模评测。
2. **合并**：按要求验证通过后将 §14.175、§14.176、§14.177 一起直接合并到最新 main，推送 origin/main，无需 PR；保留实验分支与实验记录；合并后核对本地/远端 main 一致。

## §14.178 证据引用校验器规则阈值/实际测量值语义修复与历史离线回放（2026-12-23，分支 `codex/evidence-threshold-citation`，暂不合并 main）

### §14.178-1 范围与复现
- **分支/基线**：从最新 main `fbe94e9a` 新建 `codex/evidence-threshold-citation`；本轮代码提交 `fae2b100`（`utils/evidence_ledger.py`、新测试、回放脚本、复现/回放产物），文档/报告随后提交并推送当前分支；**暂不合并 main**。
- **复现来源**：§14.177 A3 6图真实 trace `A3_scope_14177/traces/forensic_sft_session_20261223_131549_1002b0012ba52394e29a.json`；原记录 `evidence_check_status=failed`、`correction_incomplete=evidence_reference_failed`，原 findings 为 `fabricated_value 0.75`（`且所有候选响应均低于强候选阈值（0.75）`）与 `fabricated_value 0.90`（`且 PIM 响应未达到强候选标准（0.90）`），after_correction 仍留 0.90。
- **规则事实**：`state_machine/candidate_policy.py` 定义 PIM 强候选平均响应≥0.90、TruFor 强候选平均响应≥0.75 且同区可靠性≥0.60；模型原句是合法规则阈值引用，**1002 是校验器误判不是模型虚构数值**。
- **基线缺陷定位**：`utils/evidence_ledger.py` 的 `LOCAL_RULE_THRESHOLDS=(0.5,0.6,0.75,0.9)` 为全局并集；`_RULE_THRESHOLD_WORD_BEFORE` 在 `强候选阈值/标准（X）` 先匹配 `强候选` 导致 `_explicit_threshold_citation_before()` 因比较前缀返回 False；`_compared_standard_cue()` 把 compared standard 片段归为测量；§14.166 AD-1 `_is_legal_threshold_comparison()` 只认紧邻数字的比较词，括号/规则词隔开时漏判；`_number_is_rule_threshold()`/`_number_field_role()` 使之落入实测数值核对（`fabricated_value`）；且无专家/指标作用域，无法拦截错误阈值作用域，无主语/英文/符号变体覆盖也不足。
- **0.75/0.60/0.90 同源验证**：0.90（PIM 响应）在 1002 A3 直接导致 failed；0.75（TruFor 响应）在 `TruFor 区域响应未达到强候选阈值（0.75）` 复现及 1002 A0/A1/A2/A3 四跑次均出现（A2 因模型改写为 `≥0.75` 才 pass_after_correction）；0.60（TruFor 可靠性）带专家名时误报（`TruFor 同区可靠性未达到强候选要求（0.60）`），无专家名时旧校验因无 subject 跳过数值（非正确识别）。修复后上述句子与 1002 A3 7/7 gpt turns 均 clean。复现明细 `sft_data/evidence_threshold_citation_14178_20261223/repro_1002.json`。

### §14.178-2 修复实现（仅 `utils/evidence_ledger.py`）
- **复用唯一阈值源**：lazy `_strong_rule_thresholds()` 从 `state_machine.candidate_policy` 读取 `PIM_STRONG_MEAN_RESPONSE=0.90`、`TRUFOR_STRONG_MEAN_RESPONSE=0.75`、`TRUFOR_STRONG_RELIABILITY=0.60`（避免 `state_machine` 循环 import）；保留 `_local_rule_thresholds()/LOCAL_RULE_THRESHOLDS` 本地阈值来源，不新增独立阈值源。
- **语义分类**：新增阈值作用域/分类 helpers（`_threshold_expert_scope`、`_threshold_metric_scope`、`_allowed_rule_thresholds_scoped`、`_rule_threshold_reference` 等）：显式规则阈值短语按专家/指标严格校验（错误作用域→`unsupported_rule_threshold`）；比较前缀+已知规则阈值（局部/PROBE 边界）按合法阈值比较处理；未知数值 0.999/0.533418/0.53 仍按实测值/发明阈值拒绝；无显式阈值词的比较保留 AD-1 兼容；符号比较在已知阈值或规则上下文按阈值否则按实测值；同子句同时出现两专家时不硬绑 last expert。
- **实测值/隐式表达**：新增 `_GENERIC_MEASUREMENT_CUE` 与 `_generic_measurement_findings()` 对无主语的测量/专家/响应/可靠性/分数/result 等表达按实际 token 字段核对（不误伤 AUROC）；英文 claim/assignment/result verbs 扩展；指标作用域按最近指标词、后缀优先、去除跨子句 sentence fallback；等于阈值的伪造测量（0.90/0.75）不豁免。
- **AD-1/归因边界修复**：`_explicit_threshold_citation_before()` 先判比较前缀避免 `低于阈值（0.4109）` 角色误判；`_number_field_role()` 处理 metric cue 与 threshold 冲突、reliability override；`_numbers_in()` per-match candidate binding 修复数字后候选 ID（`和 c2/c3`）；`_MASK_REFERENCE_SPAN` 过滤 `在 TruFor c1 实际掩码内` 的位置专家提及；`_named_sources()` 裸 `局部编辑/局部篡改/局部操作/局部操纵/局部定位` 仅在后接 `专家/工具/检测器/检测/分数/模型/结果/测量` 时视为点名 TruFor；`_dedupe()` key 加 value/field 保留同句多个不同 defect。
- **未改**：`state_machine/candidate_policy.py` 专家阈值、`state_machine/controller.py`、提示词/投递/工具/LAST CHECK 其他逻辑/最终裁决/synthesis/推理配置均未改；原始 A3 trace/records 未改。

### §14.178-3 测试与离线回放
- **单测**：新增 `tests/test_evidence_threshold_citation_14178.py` 8项（阈值复用 candidate_policy、1002 A3 全 turn、中英文/括号/冒号/符号/英文合法引用、等于阈值的真实测量通过/虚构测量拒绝、无主语测量核对、错误专家/指标阈值、同句实测+阈值拆分、AD-1 回归）；全量 `pytest -q` = **2086 passed, 6 skipped, 2 warnings in 81.13s**（exit0）；相关定向14文件 **258 passed in 5.69s**。
- **离线回放**：`scripts/replay_evidence_validation_14178.py` 以 baseline `git show fbe94e9a:utils/evidence_ledger.py`（sha256 `7672eee2…`）对比当前（sha256 `707d0a9a…`），按每轮实际已投递 evidence tokens 重建 Old/New Ledger 后复核原始输出；覆盖 §14.175–§14.177 代表/历史（A0/A1/A2 各16 + A3 6）、§14.173 80图、60图 D1、原200图 A，共 **394 有效会话 / 1111 裁决轮**（first_closing 384/intermediate 333/final 371/correction 13/first_final 10），missing_evidence=0、errors=0。
- **回放结果**：
  | 数据集组 | 会话/裁决轮 | 有缺陷轮 前→后 | finding 前→后 | 拒绝→通过 | 新增拒绝 | 持续轮 | 移除 finding | 阈值/引用相关 |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|
  | §14.175–177 | 54/158 | 11→0 | 12→0 | 11 | 0 | 0 | 12 | 12 |
  | §14.173 80图 | 80/230 | 10→4 | 12→6 | 6 | 0 | 4 | 6 | 5 |
  | §14.173 60图 D1 | 60/164 | 11→6 | 15→6 | 5 | 0 | 6 | 9 | 6 |
  | 原200图 A | 200/559 | 22→7 | 24→8 | 15 | 0 | 7 | 16 | 12 |
  | **合计** | **394/1111** | **54→17** | **63→20** | **37** | **0** | **17** | **43** | **35** |
- **逐条归因**：37 拒绝→通过轮 = intermediate 22/correction 8/first 7（涉及20个会话）；1002 A0/A1/A2/A3 共 11 轮/12 条全部修复（A2 原 pass_after_correction；A0/A1/A3 原 failed 保留）。43 removed = 35 条规则阈值/比较误判（`fabricated_value` 26：0.75×21/0.60×3/0.90×2；`unsupported_rule_threshold` 8：0.531×1/0.58×3/0.4109×3/0.517×1；`misattributed_field` 1：0.505）+ 8 条通用本地别名 `fabricated_expert_result` 误归因；`removed_unclassified=0`（错误放行0条，真实虚构数值放行0条），新增 finding 0条/新增 fabricated 0条。持续 17轮/20条为修复前已存在非阈值残留：`fabricated_expert_result` 12（假设/否定/将来时提及）、`misattributed_field 0.9805` 3、`misattributed_value 0.4056` 1、`misattributed_value 0.0001` 2、`unsupported_rule_threshold 0.18`（非法边界）2，本轮未新增拒绝也未放宽。
- **产物**：`scripts/replay_evidence_validation_14178.py`、`sft_data/evidence_threshold_citation_14178_20261223/{REPORT_14178.md,replay_summary.json,per_round_compare.csv,changed_cases.jsonl,changed_findings.csv,remaining_defects.jsonl,repro_1002.json}`；回放仅评价校验逻辑，不把反馈减少计为准确率/耗时提升。

### §14.178-4 归因更正、范围与结论
1. **§14.177 更正**：`REPORT_14177.md`、`plan.md §14.177`、`KNOWN_ISSUES.md §AQ` 及操作日志中“1002 A3 模型虚构 0.90 阈值”更正为“旧校验器误判合法规则阈值 0.90/0.75（原 A3 记录保留；A2 原 pass_after_correction；A0/A1/A3 原 failed 保留）”；原始 A3 trace/records 未改。KNOWN 新增 §AR 完整问题清单（AR-1~AR-5 已解决/更正，AR-6~AR-11 残余与范围）。
2. **五问结论**：①1002 是校验器误判，非模型虚构；②AD-1 只覆盖紧邻数字比较词/显式阈值，未覆盖括号+规则词间隔、全局 union 无作用域及无主语/英文/符号变体；③历史回放类似错误退回 37 轮/43 finding（35 阈值/引用相关 + 8 通用别名误归因，20 会话），新增拒绝0；④仍能拦截真实虚构测量0.90/0.75、无主语0.90、0.999 及错误专家/指标阈值（测试/AD-1回归）；⑤纯校验器修复离线证据充分，**建议用户复核后可直接合并 main，不必单独跑 GPU 模型复测**；本轮按要求暂不合并、不跑 GPU、不开展其他策略优化。
3. **提交/推送**：代码/测试/回放脚本与产物提交 `fae2b100`；文档/报告随后提交；仅推送当前分支 `codex/evidence-threshold-citation`，不合并 main；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。

## §14.179 实际测量声明优先于规则阈值语义修复与 A0/A1/A2 三组离线回放（2026-12-23，分支 `codex/evidence-threshold-citation`，验证后合并 main）

### §14.179-1 复现与根因
- **分支/基线**：在 §14.178 当前分支 `04f38486` 上继续；本轮代码/测试/回放脚本与产物提交 `c1bd1f7b`，文档/报告随后提交；验证通过后按要求将 §14.178 + §14.179 一起合并最新 main。
- **复现配置**：复用 §14.178 测试 `_ledger`，PIM c4 平均响应 0.826、TruFor c1 平均响应 0.655、TruFor c1 同区可靠性 0.47。
- **新增回归**：三条实际测量句在 A1（§14.178）均被错误放行（`findings=[]`），但含义明确声明当前区域响应为0.90，与真实证据0.826不符：
  1. `PIM在c4的实测平均响应达到0.90，符合强候选标准。`
  2. `PIM在c4的实测平均响应达到0.90，因此属于强候选。`
  3. `PIM该区域平均响应达到0.90，超过强候选标准。`（原 main A0 可正确拦截 `fabricated_value 0.90`，§14.178 错误放行，属新增回归）
  三句 A0/A1/A2 结果：A0 `fabricated_value 0.90` / A1 `[]` / A2 `fabricated_value 0.90`（`repro_14179_new_cases.json`）。
- **根因**：`_rule_threshold_reference()` 用整句 `sentence` 计算 `rule_context`/`strong_context`，且 `elif rule_context and (comparator_before or comparator_after): intent = value in known_compared; strict_scope=False` 将逗号前当前候选/区域实测句（含 `实测`/`c4`/`该区域`/`达到`）在整句后置 `强候选标准` 影响下识别为合法规则阈值比较；`_allowed_rule_thresholds_scoped()` 的 sentence fallback 给出允许的 PIM 响应阈值 0.90，`_numbers_in()` 跳过实测核对。同时 `_is_claim()`/`_METRIC_VALUE_CLAIM` 对符号比较与英文 `reached` 等实测表达覆盖不足。

### §14.179-2 修复实现（仅 `utils/evidence_ledger.py`）
- **优先级调整**：`_rule_threshold_reference()` 先处理直接附着数字的显式阈值短语（含新增后置阈值短语 `_THRESHOLD_PHRASE_AFTER_RE`，严格按专家/指标作用域校验），随后在执行旧 `rule_context + comparator` 分支前调用新增 `_measurement_declaration_context()`：当前子句有实测声明（`实测/测得/measured/actual measured`、`该区域/当前区域/this region`、单个候选 ID 绑定、`平均响应为/达到`、`reliability reached` 等）时返回 `None`，数字进入真实 token 字段核对；后续规则说明不能豁免前置实测值。规则模态/目标（`需达到…才属于`、`must reach…to be a strong candidate`、`即为/视为强候选`）仍识别为规则阈值。
- **符号/英文覆盖**：新增 `_SYMBOLIC_MEASUREMENT_CLAIM`（仅在存在实测/当前区域/候选等观察上下文时将 `响应≥0.90` 等当测量声明，避免把规则定义 `自有区域响应≥0.75` 误判未测专家结果）；扩展 `_METRIC_VALUE_CLAIM`/`_ENGLISH_CLAIM` 支持 `reached/reaches/equaled/...`；`_threshold_metric_scope()` 支持后置阈值短语前的 `的`（如 `0.60 的同区可靠性强候选标准`）。
- **回归保护**：保留 §14.178 的 1002 原始回答与 AD-1 修复；规则要求/等级边界保持合法引用（如 `PIM自有区域平均响应需达到0.90才属于强候选`、`TruFor强候选要求区域平均响应≥0.75且同区可靠性≥0.60`、历史 `明显水平（mean_response ≥ 0.75）` 与 PIM 规则句）。未改专家阈值、提示词、投递、工具、LAST CHECK、最终裁决、synthesis、推理配置。

### §14.179-3 测试与三组离线回放
- **测试**：在 `tests/test_evidence_threshold_citation_14178.py` 补充 5 个测试函数（合计13项）：新增三句错误放行及中英文/交换顺序/括号/符号变体；PIM/TruFor 响应与可靠性实测声明（真实通过/虚构拒绝/双值检查）；实测值恰好等于合法阈值且证据真实存在通过；同句实测+规则阈值相同/不同/顺序拆分；规则要求与等级边界保持合法。定向 14 文件 **263 passed in 5.80s**；全量 `pytest -q` = **2091 passed, 6 skipped, 2 warnings in 80.21s**（exit0，2026-12-23 14:30 CST）。
- **三组回放配置**：`scripts/replay_evidence_validation_14178.py` 更新为 A0/A1/A2 三组；A0=`fbe94e9a`（ledger sha `7672eee2…`），A1=`04f38486`（sha `707d0a9a…`），A2=本轮工作树（sha `5dcd3e9e…`）；同 §14.178 的 **394 会话/1111 裁决轮**（first 384/intermediate 333/final 371/correction 13/first_final 10），missing_evidence=0/errors=0；产物目录 `sft_data/evidence_threshold_citation_14179_20261223/`。
- **三组统计**：
  | 数据集组 | 会话/裁决轮 | A0 异常轮/记录 | A1 异常轮/记录 | A2 异常轮/记录 | A0→A1 拒绝转通过/通过转拒绝/移除/新增 | A1→A2 拒绝转通过/通过转拒绝/移除/新增 |
  |---|---:|---:|---:|---:|---:|---:|
  | §14.175–177（A0/A1/A2/A3） | 54/158 | 11/12 | 0/0 | 0/0 | 11/0/12/0 | 0/0/0/0 |
  | §14.173 80图 | 80/230 | 10/12 | 4/6 | 4/6 | 6/0/6/0 | 0/0/0/0 |
  | §14.173 60图 D1 | 60/164 | 11/15 | 6/6 | 6/6 | 5/0/9/0 | 0/0/0/0 |
  | 原200图 A | 200/559 | 22/24 | 7/8 | 7/8 | 15/0/16/0 | 0/0/0/0 |
  | **合计** | **394/1111** | **54/63** | **17/20** | **17/20** | **37/0/43/0** | **0/0/0/0** |
- **对照结论**：A0→A1 复核 §14.178 的 37 轮/43 条修复（35 阈值/引用 + 8 通用别名）保持；**A1→A2 历史 1111 轮 0 变化**（无拒绝→通过、无通过→拒绝、无移除/新增；持续 17 轮/20 条非阈值残留与 A1 相同），历史语料未含新增放行句式，新增回归由 `repro_14179_new_cases.json` 逐句展示（A1 8 条差异均变为 A2 `fabricated_value`，值 0.90/0.60，真实证据 0.826/0.655/0.47；等阈值证据 6 例 A0/A1/A2 全通过）。1002 A0–A3 与历史所有 1002 会话 A1/A2 均 0 异常；§14.178 合法引用误判未回归；复现新增拒绝均有真实证据反证；未机械保持 17/20 数量。回放仅评价校验逻辑，不折算准确率/耗时。
- **产物**：`sft_data/evidence_threshold_citation_14179_20261223/{REPORT_14179.md,replay_summary.json,per_round_compare.csv,changed_cases_A0_to_A1.jsonl,changed_cases_A1_to_A2.jsonl,changed_cases_A0_to_A2.jsonl,changed_findings_A0_to_A1.csv,changed_findings_A1_to_A2.csv,changed_findings_A0_to_A2.csv,remaining_defects_A2.jsonl,repro_14179_new_cases.json}`。

### §14.179-4 合并与范围
1. **范围**：仅修改 `utils/evidence_ledger.py` 数值引用校验、相关测试、回放脚本/报告/文档；未改鉴伪策略、模型提示词、专家阈值、空间证据投递、工具调用、最终裁决、synthesis；未启动 GPU；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；原始历史 trace/records 保留未改。
2. **残余**：沿用 `KNOWN_ISSUES.md §AS`（AR-6~AR-11 对应项）：模型采纳/反证/弃权、partial/weak/containment synthesis 省略、17 轮/20 条非阈值引用校验残留、主动调查/PIM 路由/调查裁决分离、文档域/小图能力等仍挂起。
3. **提交/合并**：代码/测试/回放脚本与产物提交 `c1bd1f7b`；文档/报告提交 `730042bd` 并推送当前分支 `codex/evidence-threshold-citation`（远端回读 `730042bd`）；验证通过后按要求将 `codex/evidence-threshold-citation`（含 §14.178 + §14.179）以 `--no-ff` 合并最新 main `fbe94e9a`，生成合并提交 `8e69e49747bb401c17c29bd6581bc2fa634d7ddf`（`merge(plan-14.179): merge §14.178–§14.179 threshold citation fixes into main`）；`git push origin main` 成功（`fbe94e9a..8e69e497`），`git ls-remote origin refs/heads/main` 回读 `8e69e497...` 与当时本地一致；随后 main 上文档验证记录提交并再次推送（最终本地/远端 main 以操作日志记录与远端回读为准，一致）；保留当前实验分支 `codex/evidence-threshold-citation` 在 `730042bd` 及历史实验记录；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
4. **验证结论**：全量 2091 passed / 6 skipped / 2 warnings（80.21s）；定向 263 passed；A0/A1/A2 394 会话/1111 轮回放通过，A1→A2 历史 0 变化（回归由复现/单测证明），1002/AD-1 修复保持，行为均有真实证据依据；未启动 GPU，未开展其他策略优化。

### §14.185 多轮原始图像与初始任务上下文修复及 A0/A1 16→60 对照（分支 `codex/fix-original-image-context`，从 main `7a353523` 新建，不合并 main）

- **依据与边界**：以 `CONTROLLER_AUDIT.md`（§14.184，自 `codex/deep-state-visual-order` `ea0d4c95` 保留）P-01/P-14 为主要依据，修复多轮推理中原始图像和初始用户任务丢失、实际模型输入/控制器会话/日志不一致。当前分支从最新 `origin/main`（`7a353523`）新建，**不继承 §14.180–§14.183 实验性提示词/运行时调整**；只改会话上下文、图像投递与审计日志。PROBE/TruFor/PIM、权重/阈值、候选提取/空间关系/视觉证据包、FIRST LOOK/LAST CHECK 默认、标签一致性/证据引用校验、轮次/专家预算、独立 synthesis、串行/vLLM 推理配置与鉴伪策略全部保持不变；不改 InvestigationTracker/Unmeasured/证据采纳/LAST CHECK 重构/提示词全面精简；不改历史 trace/records，不合并 main，不开展 SFT/新数据集评测。
- **代码现状确认（修复前）**：`controller.run()` 初始化 `conversation=[]`；`mllm/message_builder.build_messages()` 仅在空 history 时临时补原图+硬编码深判默认任务（长文本 63 chars），后续历史从 assistant 开始，不再含初始 user/原图；`utils/logger.init_sft_session` 另存较短深判/快判任务（快判 58 chars，深判旧短文本 35 chars）；`mllm/qwen_client.with_image_marker()` 只处理 `ask()`；`QwenVLClient`/`Qwen3VLClient`/`VLLMHttpQwen3VLClient`/`SessionQwen3VLClient` 的消息构造均委托 `build_messages`；`model_calls` 只记 prompt_text/图像总数/统计，缺初始任务/原图/附件角色/专家归属字段；client 临时格式纠正与强制结案提示未结构化归入上下文审计。历史 A0（§14.180 A0_16）首轮实际任务为长深判文本，后续轮次不含任务/原图，logger conversations[0] 为短文本；A2 60 同现象。
- **统一任务文本来源**：深判采用 A0 首轮实际任务文本（63 chars：`请分析这张图像的真实性，并使用法证工具箱开展多轮质证。首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。`，与原 `build_messages` 空 history 文本逐字一致），系统提示保持 `build_forensic_prompt(deep)` 逐字不变（44,569 chars/sha16 `8270f418371e3fea`）；快判采用现有 logger 快判任务（58 chars：`请快速判断这张图像总体上更可能为 Real 还是 Fake。只回答总体结论和一句依据；证据充分就结案，有疑点再补测。`），系统提示 `build_forensic_prompt(fast)` 保持 27,754 chars/sha16 `7d4bfa117fab7a84`；初始用户消息统一为 `<image>\n<task>`，由 `mllm/message_builder.py` 唯一构造入口生成，logger 与 controller 共用。
- **实施步骤**：
  1. **消息构造**：新增初始用户消息构造器/任务常量/role 解析；重构 `build_messages()`（保留兼容签名与返回 messages，新增带审计版本）确保只在第一条 user 消息附带原图（每轮仅一次）、不附到 assistant 或后续 user；继续加载专家 `image_paths` 并保持 4 张/轮上限与原顺序；记录原图/附件加载失败；保留匿名可见路径机制；修正 `with_image_marker()` 只标记首个 user、不错误标记 assistant。
  2. **controller**：`run()` 初始化使用唯一初始用户消息作为 conversation[0] 并贯穿全程；证据注入轮保存 `image_meta`（role/source/call_id/evidence_id/visible_path/evidence_turn/model_turn 等）供审计；统一通过同一 conversation 生成每次模型输入；`finalize_sft(..., conversation=...)` 让 logger 的 conversations 与 controller 会话一致；不改判断/工具/LAST CHECK/预算逻辑。
  3. **logger**：`init_sft_session` 使用唯一初始消息构造器；`add_conversation_turn` 支持 `image_meta`；`finalize_sft/save_sft` 支持保存 controller 同一 conversation；保持已有 trace/records 字段兼容。
  4. **clients/推理后端**：`QwenVLClient/Qwen3VLClient/VLLMHttpQwen3VLClient/SessionQwen3VLClient` 传递 `request_mode` 与 build audit；`generate()` 每次 attempt（含 client 内部格式纠正重试）在 `model_calls[].context_audit` 记录：model_turn/turn、attempt、protocol_mode、request_mode、initial_task_present/initial_task_matches_mode、original_image{loaded,count,message_index,history_turn,error}、original_occurrences、expert_attachments[{role,source,call_id,evidence_id,evidence_turn,model_turn,message_index,history_turn,visible_path}]、expert_attachment_count、images_total/image_roles/image_order、message_roles/messages_len、prompt_sha256/prompt_chars、input_tokens/image_tokens/pil_images_attached（可得时）、temporary_feedback 列表；prompt_text 仍保存实际完整模板文本；串行、SharedBackend、vLLM 路径同一构造/审计，不复制图片数据；独立 synthesis 逻辑不改。
  5. **测试**：新增 `tests/test_original_image_context_14185.py`（首轮唯一原图/正确任务、PROBE 后第二轮保留、TruFor 附件归属、TruFor+PIM 原图仅一次/顺序、LAST CHECK/格式纠错/强制结案/extra final-only 保留初始消息、快/深任务、logger与实際输入一致、串行/vLLM消息结构与图片角色一致、并发会话隔离、匿名路径/无真实路径/标签泄露、图片加载失败记录、历史 A0/A2 风格会话修复前后对比等）；同时检查/更新受影响的既有测试（如依赖旧 history 长度的测试）。运行定向测试与全量 pytest。
  6. **工程验证后 GPU 对照**：第一阶段原 16 张代表样本（`samples_16_original.json`，sha256 `f7ffbe95…`）A0（main `7a353523` 独立 detached worktree/独立运行目录）vs A1（当前分支）；同 D 组 vLLM 0.35、Qwen3-VL-8B-Instruct@`0c351dd0`、并发4、Prefix Cache开、Batch Invariance开、max_model_len65536、gpu .78、max_num_seqs4、max_num_batched_tokens8192、seed0、FLASH_ATTN、同专家缓存/probe_cache、JPEG-q95 输入、同生成预算/控制配置/独立 synthesis；不复用历史 MLLM 输出。逐轮统计初始任务/原图加载/重复/专家附件归属/提示变化/输出差异，检查 44747/55762/67476/3aac/0824/Columbia/EditBench 等案例的实际输入/回答/采纳，比较质量/定位/行为/成本（输入/视觉/生成 token、耗时、墙钟、专家调用、轮次、显存、Prefix Cache）。通过条件（原图/初始任务每轮正确、无跨会话图片混淆/错位/重复、无新增运行错误/OOM/明显格式退化、无总体/局部明显系统性退化）后自动补齐剩余44张（同配置 A0/A1），合并16+44形成完整60图；分别报告16、剩余44、完整60。若出现运行错误/上下文构造异常/明显系统性退化则保留结果先报告。
  7. **交付**：独立实验目录（建议 `sft_data/original_image_context_14185_20261223/`）保存 A0/A1 配置/版本、工程测试与历史消息验证、16/44 records/traces/运行日志、逐图 CSV/JSON、逐轮投递统计、典型案例实际输入/回答对照、成本分析、`REPORT_14185.md`；更新 `plan.md §14.185`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；在 `CONTROLLER_AUDIT.md` 标注 P-01/P-14 实际处理情况与剩余问题；分阶段提交并推送当前分支，不合并 main。
- **验收重点**：修复后每轮模型实际输入均含首条初始 user（原图+模式任务）、原图只出现一次且对应第一条 user；专家附件归属/顺序不变；日志 conversations 与控制器历史一致、model_calls 可还原含临时纠错/强制结案的真实输入；深判首轮任务/系统提示与 A0 逐字一致；快判任务正确；全量测试通过；16/60 对照结果与成本完整报告。

### §14.185-1 实施、工程验证与 16 图 A0/A1 结果（2026-12-23，门禁停止，不合并 main）

1. **最终代码实现（提交 `546b18d2`）**：唯一初始消息/任务/角色入口落在 stdlib-only `mllm/initial_context.py`（`build_initial_user_message`、`DEEP_INITIAL_TASK` 63 字符、`FAST_INITIAL_TASK` 58 字符、`artifact_audit_role`）；`mllm/message_builder.py` 新增 `build_messages_with_audit`/`build_context_audit` 并从 `initial_context` 复用；`state_machine/controller.py` 持久 `conversation`、证据轮 `image_meta`、`finalize_sft(conversation=...)`、`context_audit_summary`；`utils/logger.py` 统一初始消息/会话保存；`mllm/qwen_client.py`/`qwen3_client.py`/`vllm_client.py`/`inference_runtime.py`/`main.py`/`scripts/run_vllm_14160.py` 传播 `request_mode`；`tests/test_original_image_context_14185.py` 16 项；`tests/test_doc_layout.py` whitelist 保留根 `CONTROLLER_AUDIT.md`。未改 PROBE/TruFor/PIM、阈值/权重、候选/空间/视觉包、FIRST LOOK/LAST CHECK 默认、标签一致性/证据校验、预算、独立 synthesis、推理配置与鉴伪策略。
2. **工程验证**：16 项新测试通过；全量 `pytest -q` = **2108 passed, 6 skipped, 2 warnings in 80.57s**（exit0）；历史 A2_16/A2_60 重放见 `analysis/historical_message_comparison_14185.json`（修复前仅首轮 16/71=22.54%、60/284=21.13% 含任务，follow-up 全 0；修复后 16/16、60/60 含初始任务+唯一原图，附件 71/282 保持，重复 0）。A1 16 图新审计/渲染验证：72/72 attempt、16 traces、153 附件 0 违规（`validation_integrity_A1_16.json`、`validation_prompt_render_A1_16.json`），16/16 首轮 prompt/输出与 A0 逐字相同，所有差异起于 call2。
3. **A0/A1 16 图同环境结果**（A0 main `7a353523` 独立 worktree vs A1 `546b18d2`；配置除端口/提交完全一致；独立 sessions/目录，无历史复用；A0 wall 716.659s、A1 707.899s；两臂 16/16、failures=0、0 OOM/新增运行错误；A1 format_retries 1 vs4、truncated 1 vs4、protocol/verdict/evidence failed 0）：
   - 总体正确率均 **13/16（81.25%）**；总体 abstain 2、Real FP 1（A1 51724 authentic→0824 交换）。
   - **局部出现退化信号（门禁第4条未通过）**：local 正确 7/16→**6/16（37.5%）**，TP4→2、FP2→2、FN4→6、Uncertain7→8（edited uncertain 4→6），Precision .667→.50、Recall .50→.25、F1 .571→.333、IoU bbox .301→.225/mask .241→.172、loc_hit3→2；edited 8 图 TP recall 4/8→2/8。
   - 逐例变化：55762 edited（Tampered→Uncertain）、026 edited（Tampered→Uncertain）、3aac（Not tampered→Uncertain）局部正确丢失；024 cat original、026 bird original（Uncertain→Not tampered）局部正确收益；0824 Real（Uncertain→Fake/Tampered 新严重 FP）；51724 authentic Real（Fake/Tampered→Uncertain，FP 变弃权仍未正确）；其余 9 例 outcome 不变。strong candidates7：adopted5→4、not_adopted2→3；PIM samples3→4、double-local3→4；early verdict14→10；attempts77→72、turns73→71。
   - 成本：investigation input 1,202,415→1,191,509（−0.91%）；visual tokens 141,316→189,006（+33.75%；首轮相同13,288，后续 +37.25%）；generated 35,557→29,591（−16.78%）；synthesis input/generated −0.37%/−0.08%；elapsed合计 −9.44%；wall −1.22%；Prefix Cache 命中率81.21→81.77%（all74.19→74.66%）；GPU memory max均49,092.1MB、mean +114MB（+0.3%）；无额外原图副本（evidence +4文件来自新增1次PIM包）。
4. **门禁决定**：条件1–3（原图/初始任务每轮正确、无跨会话/附件错位/重复原图、无新增错误/OOM/明显格式退化）通过；条件4因局部TP/Recall/F1/IoU明显下降及0824新增Real FP，按保守门槛未通过。**按用户指示停止在16图，保留全部结果先报告，不自动启动remaining44/完整60，不合并main**；后续由用户复核决定继续44/60或先处理采纳/校准/状态冲突。
5. **产物**：独立实验目录 `sft_data/original_image_context_14185_20261223/`（`REPORT_14185.md`、`manifests/`、`A0_16/`、`A1_16/` 的 records/traces/run meta/run log/vllm log/perf_calls/failures、`analysis/` 的 summary_16/per_image_16/turn_input_stats_16/paired_A0_to_A1_16/paired_quality_changed_16/cases_16/validation/historical/config/；分析脚本 `scripts/analyze_original_image_context_14185.py`；文档 `CONTROLLER_AUDIT.md §14`、`KNOWN_ISSUES.md §AT`、`plan.md §14.185-1`、`claude_operation_log.md`；文档/报告随后提交并 push 当前分支，不合并 main）。

### §14.186 完整60图深判对照、局部专家证据采纳/主动调查分析与审核工作台（2026-12-23，分支 `codex/fix-original-image-context`，暂不合并 main）

- **范围/约束**：保持 §14.185 运行时代码（`546b18d2`）、提示词、专家/阈值/策略、控制器、预算与推理配置完全不变；复用 `A0_16`/`A1_16`，用原 `samples_remaining44` 清单按顺序切分 22+22 两批（`manifests/samples_remaining44_batch1/2.json`，sha256 `e0f49b23…`/`0aaf870a…`），A0（main `7a353523` 独立 worktree）与 A1（`546b18d2` exact worktree `/root/autodl-tmp/innovation_project_a1_14186`）分别顺序执行 batch1→batch2；独立 vLLM 会话/输出目录，不复用 MLLM 输出；只新增评测编排、离线分析、HTML 工作台与文档，不改历史 trace/records，不 SFT/新数据集，不合并 main。
- **运行结果**：4批全部 22/22、failures=0、0 OOM/新增运行错误；A0_rem44 wall 976.610+889.439=1866.049s，A1_rem44 943.744+750.571=1694.315s；full60 A0 wall2582.708s(83.63 rec/h)、A1 wall2402.214s(89.92 rec/h)；6份 run_meta 配置除端口/commit 外逐项一致（vLLM0.35.0、Qwen3-VL-8B@0c351dd0、并发4、Prefix Cache/Batch Invariance/FLASH_ATTN、seed0、max_model_len65536、gpu.78、max_seqs4、max_batched8192、limit_images16、mm cache4、同cache/probe_cache）。
- **完整60图质量**：A0→A1 overall correct 49/60(81.67%)→**50/60(83.33%)**；overall wrong 5→5、abstain 6→5；Real correct18→18/FP2→3/abstain4→3；Fake detected31→32/missed3→2/abstain2→2。local correct 37/60(61.67%)→**38/60(63.33%)**，TP10→9、FP3→2、FN8→9、Uncertain18→18、edited abstain6→7、unedited abstain12→11、precision .7692→.8182、recall .5556→.5000、F1 .6452→.6207、IoU bbox .3906→.3765/mask .3376→.3271、loc_hit9→9、both_correct33→36、label_correct_loc_correct9→9、label_correct_loc_wrong1→0。**16图local下降未在remaining44延续**：remaining44 A0→A1 overall36→37/44、local30→32/44、TP6→7、FP1→0、F1 .706→.824、IoU .462/.415→.498/.451。数据集：Columbia overall10→12/local9→11/12；GenImage overall12→10/local6→7；MNW overall10/local9 both；AutoSplice overall8/local7→4（仍为局部弱项）；EditBench overall9→10/local6→7；类别：real_unedited local17/24→15/24、whole_image_generated local10/18→14/18、real_base_local_edit TP7 both/IoU .478/.400→.505/.426、generated_base_local_edit TP3→2。
- **候选级严格审计（修正旧审计过计）**：旧审计同evidence_id回退过计：全部候选adopted A0 27→严格14、A1 26→严格11；strong A0 10→严格7、A1 9→严格7。严格口径=final local Tampered且候选直接引用在final suspicious_regions（candidate_id匹配或bbox IoU≥0.5）。strong候选级A0 17/A1 18（样本16/16），严格adopted7/7（样本7/16 both）；onGT strong 7/7、采纳6/7=85.71% both（41587 edited strong onGT .877/.777两臂未采纳，A1以自然车头/压缩纹理解释更明确地误判Not tampered）；非编辑区strong误采纳1/10(10%) vs1/11(9.09%)（均为836 c1真图FP）。Midlow（TruFor response≥.75&rel<.60）25候选/17样本两臂一致；严格adopted2/25 both；onGT5个仅016 edited c1采纳；A0额外采纳55762 offGT，A1额外采纳0824非编辑真图（新Real FP）。定位：A0唯一label-correct-loc-wrong（55762 IoU .041/.042）及offGT采纳在A1归零；expert localized not adopted6 both（A1修正Columbia sub15、丢失026 edited）；expert missed GT3 both（51724 edited、63067 edited、55762 edited[95.8%全图mask caveat]）。双局部：A0 7样本（同区支持1=44747 onGT adopted），A1 8样本（同区支持1=026 edited c2水印offGT not adopted）；PIM high-response候选 A0 3/adopted2（44747+Glide local FP），A1 3/adopted0。
- **主动调查/PIM**：full60 A0→A1 首次裁决前局部测量5→19、仅PROBE首裁55→41、首裁前主动补测1→15（全TruFor）、自主调用总3→17、LAST CHECK反馈96→85/样本57→52/checks121→111/退回后补测60→47/样本55→44（TruFor55→41、PIM5→6）、format/trunc8→2；重复/无效/预算/强制/协议/verdict失败均0，synthesis60/60。16图观察在44同向（local before 3→13、onlyprobe41→31、autonomous1→12、LCret samples41→33、fmt4→1）。主动补测15样本净correct overall0/local+1。PIM变化15样本无重叠（A0 7+A1 8）：A0 PIM净correct0（44747 +local、columbia13 −local、Glide +overall/−local），A1 PIM对正确数净0（836 Uncertain→Tampered仍local FP，eb70b946/columbia18真图新强候选/026水印overlap/44747auth等局部损失，51724 authentic PIM非确认方向正确避免FP但仍Uncertain）→PIM无实际净收益。
- **成本**：investigation input 4,629,284→4,790,606(+161,322/+3.48%)；visual 569,632→850,800(+281,168/+49.36%)；generated119,921→108,116(−11,805/−9.84%)；synthesis input +936(+0.18%)/gen −62(−0.47%)；首轮tokens全等（首轮input631,667/image56,927；原图tokens 64–4096 均值948.78/中位432）；直接原图预测新增visual 224,510（实际visual delta281,168，残差56,658来自路径/证据图/重试）；总input delta=visual+281,168+文本−119,846。elapsed总9,209.241→8,875.173s(−3.63%，mean153.49→147.92、median147.26→130.46、P90 221.10→206.98)；wall2,582.708→2,402.214s(−6.99%)；吞吐83.63→89.92/h(+7.52%)；TTFT mean .9566→1.0368(+8.38%)/P90+15.29%；Prefix Cache investigation81.81→82.97%/all74.74→75.99%；GPU mem max49092.1MB不变/mean−12.8MB，util97.17→96.95。同order+turns17样本：input+4.12%/visual+43.11%/generated−9.59%/elapsed mean−4.74%；同order+turns+attempts13样本：input+7.32%/visual+42.55%/generated+7.58%/elapsed mean122.97→134.47s(+9.35%)。综合：直接原图前缀成本真实存在但被更少轮次/重试/生成token抵消，系统总吞吐上升。
- **产物**：`sft_data/original_image_context_14185_20261223/` 新增 `REPORT_14186.md`、`A0_remaining44/`、`A1_remaining44/`（batch1/batch2 + 顶层merged）、`remaining44_run_14186.log`、`progress_14186.json/.md`、`workbench_14186.html`+`workbench_assets_14186/`（35案例/169缩略图/约3.5MB）、`analysis/` 全套增强分析（full60_summary/per_image/breakdown/context integrity/candidate_adoption_full60/candidate_explanation_review_60/localization_adoption/dual_local_fusion/pim_changes/active_investigation/cost/label_changes_60_attribution 等）；脚本 `scripts/run_remaining44_14186.py`、`scripts/analyze_14186.py`、`scripts/workbench_14186.py`；文档更新 `plan.md §14.186`、`KNOWN_ISSUES.md §AU`、`claude_operation_log.md`。
- **结论/建议**：完整60图确认 §14.185 上下文修复稳定正确、无系统性质量退化（overall/local正确数+1、both+3、FP−1、吞吐+7.5%、主动调查增加/LAST CHECK依赖下降），**建议用户复核后将 §14.185 工程修复合并 main**（本轮不合并）；local TP−1/F1−.02/IoU−.01、AutoSplice局部下降、0824新Real FP、41587强证据自然解释否决、63067 stale未测陈述、PIM无净收益等留给后续统一 investigation state/客观验证、PIM/候选融合、提示词整理与SFT。分阶段提交并 push 当前分支，等待用户复核。

### §14.187 正式合并 §14.185 原图上下文修复与 §14.186 完整60图评测结果到 main（2026-12-23，基线登记）

- **合并记录（只做合并/文档/基线登记，不做后续重构与策略优化）**：
  - 合并前正式 main：`7a353523`；实验分支 `codex/fix-original-image-context` 最新提交 `9c6743c5`（运行时修复提交 `546b18d2`）；确认远端 main/branch 后直接使用 `git merge --no-ff`（未创建 PR），合并提交 **`0cc939c1`**（父提交 `7a353523` + `9c6743c5`，message `merge(plan-14.187): preserve original image and initial task across multi-turn inference`）。
  - 保留合并后的工程修复、自动化测试（`tests/test_original_image_context_14185.py` 16项及 `test_doc_layout`）、`CONTROLLER_AUDIT.md`、评测脚本（`analyze_original_image_context_14185.py`/`analyze_14186.py`/`run_remaining44_14186.py`/`workbench_14186.py`）、实验报告（`REPORT_14185.md`/`REPORT_14186.md`）、逐图结果/records/traces/logs（`A0_16/A1_16/A0_remaining44/A1_remaining44`及`analysis/`）与审核工作台（`workbench_14186.html`+`workbench_assets_14186/`）；保留实验分支 `codex/fix-original-image-context` 及历史提交不动。
  - 合并后文档/基线登记提交位于 main 上并推送 origin/main；本地 main 与 origin/main 一致性以最终 `git rev-parse main`/`git ls-remote origin refs/heads/main` 回读为准（记录见 `claude_operation_log.md` 与最终汇报）。
- **正式纳入基线的工程能力（沿用 §14.185 已验证运行时代码，未额外调整提示词/专家阈值/工具调用/LAST CHECK/模型预算/推理参数）**：
  1. **统一初始用户消息构造入口**：`mllm/initial_context.py` 区分快判/深判初始任务（deep 63字符逐字采用A0首轮任务；fast 58字符现有快判任务；系统提示保持 deep 44,569/sha16 `8270f418371e3fea`、fast 27,754/`7d4bfa117fab7a84`）。
  2. **原图与初始任务全程保留**：controller conversation 从首轮初始 user 持久保留；多轮调查中原始待检图像与初始任务在整个会话保留，fast/deep 任务与系统提示一致。
  3. **原图唯一一份、专家附件按证据轮次组织**：每次模型输入的第一条 user 仅附一份原图；assistant 永不附图；后续证据 user 轮按实际 `image_paths` 保序≤4张及角色/evidence_id/evidence_turn 投递；加载失败入 `load_failures`；匿名可见路径机制不变。
  4. **全路径统一构造**：普通推理、client 内部格式纠错重试、controller格式纠正、LAST CHECK反馈、证据/状态纠正、强制结案及extra final-only共用同一持久会话/消息构造机制。
  5. **会话/日志/实际输入统一**：`finalize_sft(conversation=...)` 令 trace conversations 与 controller 会话同源；logger 初始消息同源；`model_calls[].context_audit` 逐 attempt记录任务/原图位置与count/专家附件角色与来源/图片顺序/roles/prompt hash/chars/input/image tokens/临时feedback，`context_audit_summary` 汇总；A1 full60完整性/渲染校验0违规、trace `model_calls` 与 records60/60一致。
  6. **保留 context_audit/context_audit_summary**：支持逐轮核对原图、专家附件、输入/视觉token与初始任务信息；安全元数据/匿名路径，不复制原图、不泄露真实路径/标签。
  7. **保留现有匿名路径、独立 synthesis、串行及 vLLM 并发推理能力**：不改变 PROBE/TruFor/PIM、权重/阈值、候选/空间/视觉证据包、FIRST LOOK/LAST CHECK默认、标签一致性/证据校验、预算、独立synthesis、串行/vLLM配置。
- **正式深判 Base 版本与 §14.186 A1 60图参考结果登记**：
  - **正式深判 Base**：main 合并提交 `0cc939c1`（运行时上下文修复代码来源 `546b18d2`）；模型 Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；vLLM 0.35.0/BF16/并发4/Prefix Cache on/Batch Invariance on/FLASH_ATTN/max_model_len65536/gpu_memory_utilization0.78/max_num_seqs4/max_num_batched_tokens8192/limit_images16/mm_processor_cache_gb4.0/seed0；同JPEG-q95输入/专家缓存/probe_cache/生成预算/控制器/独立synthesis；配置沿用 §14.185/§14.186，未新增运行时改动。
  - **§14.186 A0→A1 完整60图主指标（A1登记为正式深判Base 60图参考）**：
    - 总体判对：**49/60 → 50/60**（81.67%→83.33%）；局部判对：**37/60 → 38/60**（61.67%→63.33%）；总体与局部同时判对：**33/60 → 36/60**。
    - 局部 TP：**10/18 → 9/18**；局部 FP：**3/42 → 2/42**；局部弃权（Uncertain）：**18 → 18**；局部 F1：**0.6452 → 0.6207**；bbox IoU：**0.3906 → 0.3765**；mask IoU：**0.3376 → 0.3271**；实际定位命中（loc_hit）：**9 → 9**。
    - 首次裁决前完成局部测量样本：**5 → 19**；首次裁决前主动补测（calls，全部TruFor）：**1 → 15**；仅PROBE后提交首次裁决样本：**55 → 41**；LAST CHECK退回后补测次数：**60 → 47**；格式重试：**8 → 2**。
    - 调查视觉 token：**+49.36%**（569,632→850,800）；调查总输入 token：**+3.48%**（4,629,284→4,790,606）；调查生成 token：**−9.84%**（119,921→108,116）；60图墙钟耗时：**2582.708s → 2402.214s**；吞吐量：**83.63 → 89.92 图/h**。
    - 原图与初始任务保留：**281/281**（A1 full60 attempts，221/221 follow-up保留；重复及加载失败均为 **0**；60/60首轮prompt/输出与A0逐字一致、首轮input/visual tokens全等、首次差异均call2；A0 233/233 follow-up丢失作对照）。
  - **合并依据**：原图与初始任务丢失的工程缺陷已经解决，实际模型输入与日志一致，主动调查能力改善，整体检测性能保持稳定（full60总体/局部判对均+1、both+3、局部FP−1），推理吞吐量有所提高（+7.52%）；局部召回（TP 10→9、F1 .6452→.6207、IoU小幅下降、AutoSplice局部 .583→.333）以及证据采纳（strong onGT 6/7、midlow onGT 1/5、41587强证据自然解释否决、0824新FP）和PIM复核（无净收益、水印/多区域干扰）仍有优化空间。
  - **深判/快判边界**：以上A0/A1完整60图仅针对**深判（deep）**；快判虽复用同一消息构造路径并有工程测试覆盖（快判任务58字符、唯一原图、串行/vLLM结构等），**尚未开展快判完整真实运行回归**，不将深判收益或指标直接外推快判；后续正式综合评测补充快判对照。
  - **依据/报告/工作台链接**：`sft_data/original_image_context_14185_20261223/REPORT_14185.md`（§14.185 修复/工程测试/16图）、`sft_data/original_image_context_14185_20261223/REPORT_14186.md`（§14.186 完整60图指标/采纳/主动调查/成本/27例归因）、`sft_data/original_image_context_14185_20261223/workbench_14186.html`（35案例/169资产审核工作台）及 `analysis/full60_summary.json`、`analysis/label_changes_60_attribution.json` 等；`CONTROLLER_AUDIT.md §15`、`KNOWN_ISSUES.md §AV`。
- **后续路线（登记但本轮不实施；后续工程整理优先复用已有历史轨迹做离线验证，相关改动集中完成后再开展模型对照）**：
  1. 统一调查状态，正式接入 InvestigationTracker，区分 Unmeasured、Measured、Unavailable 与最终裁决。
  2. 统一客观事实校验、纠正结果采纳、预算管理及 LAST CHECK 职责。
  3. 整理系统提示、专家返回提示和状态提示，消除重复及语义冲突。
  4. 优化局部专家证据采纳、合理弃权、多区域融合和 PIM 自主复核。
  5. 综合回归并冻结正式 SFT Base。
  6. 开展 SFT 数据准备、审核和训练。
  7. 开展新 260 图及后续千图级综合评测。

### §14.188 统一调查态运行期接入与历史离线回放（2026-12-23，分支 `codex/unified-investigation-state`，未合并 main）

- **分支/基线**：从 `origin/main` `fbe1c65b`（§14.187 合并基线）新建 `codex/unified-investigation-state`；不合并 main；无 GPU/MLLM/专家评测、无 SFT、无策略/阈值/权重/提示词/裁决 schema 变更；历史 trace/records 未回写。
- **核心接线**：`InvestigationTracker` 由离线 audit 提升为每会话运行期唯一测量状态源（`state_machine/controller.py:3800` 初始化；`_new_session_tracker`/`_update_tracker_context`/`_sync_tracker_views`/`_state_snapshot_record`；真实事件：不可用请求 `:4391`、重复跳过 `:4429`、失败 `:4496`、重复 evidence_id `:4598`、成功测量 `:4998`、终止/预算/closure `:7473`、冻结 snapshot `:7496-7512`；`_state_note` `:8945`、`_tool_status` `:8851`；`investigation_state.py` 新增 `record_duplicate_skipped` `:569`/`record_request_not_executed` `:610`/`record_termination` closure 字段 `:707`/`measurement_availability` `:942`/`replay` `:1201`/`derive_tool_views` `:1278`/`trim_snapshot_for_trace` `:1383`）。
- **状态与派生视图**：每维度 `Unmeasured`/`Measured`/`Unavailable` 与最终 `Uncertain`/`Tampered`/`Not tampered`/`Real`/`Fake` 分离；失败/重复/拒绝/请求未执行不算成功测量，有效测量在其他工具失败/预算后保留；`available_tools` 受阶段/权限/预算过滤，`unused_tools` 保留未尝试事实，`blocking_reason`/`measurement_availability.budget_limited` 区分预算受限 vs 工具不可用/全失败；`evidence_chain` 保留原始记录，`measured_sources`/`failed_sources` 变为 tracker snapshot 派生的兼容视图；`_state_note` 读 snapshot 并显示状态/已测 expert+evidence_id/失败/剩余可调用/预算权限，local 文案按状态分支消除“已有局部证据”与“局部尚未测量”矛盾；LAST CHECK/coverage/local_closing/closing_gap/candidate_exclusion 读同一 snapshot（`coverage_issues(...tool_state)` `utils/coverage.py:177/:331`，controller `:5437/:5775/:6610`），原触发/去重/反馈权限/预算不变；最终 `_tool_status`、独立 synthesis（`synthesis_report.py:812-824`）、`build_session_investigation_audit` runtime 合并（`investigation_audit.py:1108-1150`）使用冻结最终 snapshot；每轮+最终快照与事件 seq 写入 trace metadata（`investigation_state_snapshots`/`investigation_state_runtime`）。
- **Abstention 审计**：`state_machine/abstention_reasons.py` 保留原 10 个 reason code/upper category/subreason，不新增重复码；新增 `cause_kind`（model_active_abstention/incomplete_investigation/system_execution_failure）与 `cause_group`（measurement_not_done/tool_failure_or_unavailable/budget_exhausted/insufficient_evidence_after_measurement/unresolved_multi_expert_conflict/ambiguous_region_response/format_protocol_validation_failure/other_unknown），仅审计不改最终标签。
- **历史离线回放**：`scripts/replay_unified_investigation_state_14188.py`（只读，共享 tracker 转移）实际回放：§14.186 A0/A1 各60、§14.166 A 200、跨域80 deep 80+fast 80、fast历史14133 60、历史预算特殊10、历史重复特殊11；去重后 **556 唯一会话（416 deep/140 fast）**，0回放错误；另 focus 7（63067_A0/A1/A2、9e37_A0/A1/A2_stale/supplement，A2 从历史分支 git object 只读）。结果：old/new measured 556/556 相等、failed 556/556 相等、evidence_id/source 归属 556/556 相等、evidence_chain 556/556 相等、多专家证据保留 489/489；旧离线存储 state 281/281 measured/failed 相等；tool_status 555 存在且 0 状态不匹配（1旧trace无 tool_status）；tracker history 2798→2815（+17 全为显式 duplicate 事件，raw 15 vs tracker 17，2条历史 metadata 少计已解释，无重复计为测量）；旧 state notes 1115 条中 394 条（394会话）出现“已有一份局部证据”与局部未测矛盾；历史 stale local claim 4 主集合会话 + A2 9e37 focus 1 条（状态 Measured 却称未测，仍待模型输出事实校验）。
- **Uncertain 分布（556 唯一会话）**：overall Uncertain 46（primary low_reliability16/ambiguous12/other10/insufficient_coverage3/unmeasured2/conflict1/format2；cause_kind active39/incomplete5/system2）；local Uncertain 95（low_reliability44/ambiguous29/other12/insufficient_coverage7/conflict3；cause_kind active88/incomplete7）；完整分布见 `summary.json`/`per_session.csv`。
- **测试**：新增 `tests/test_unified_investigation_state_14188.py` 23项（六状态/顺序/PIM先TruFor后/失败/重复跳过/重测/成功后他专家失败/不可用请求/预算/LAST CHECK补测/强制结案/extra final-only/fast-deep与并发隔离/controller-state_note-tool_status-synthesis-log一致）；全量 pytest **2131 passed, 6 skipped, 2 warnings in 86.57s**（`sft_data/unified_investigation_state_14188_20261223/pytest_full_14188.log`）。
- **产物**：`sft_data/unified_investigation_state_14188_20261223/REPORT_14188.md`、`summary.json`、`per_session.jsonl`、`per_session.csv`、`set_summary.csv`、`focus_cases.json`；`CONTROLLER_AUDIT.md §16`、`KNOWN_ISSUES.md §AW`。
- **状态边界（供 §14.189）**：已解决测量状态源/注记/工具状态/合成/审计一致性及旧注记矛盾；P-05/P-16/P-17/P-19/P-20/P-21 **部分解决**（compat 派生视图/coverage fallback/EvidenceLedger/Tokenizer/rectifier/candidate/LAST CHECK文本regex/提示词/FinalizationSnapshot 完整契约未迁移）；P-02/P-03/P-04/P-07 **仍待**（模型自然语言 stale 声明校验、客观校验常开、纠正失败回滚、报告静默改写/前缀未改，历史 stale case 原输出未回写）；P-08/P-10/P-18/P-22–P-25 与快判真实回归未做；不将离线状态修复等同检测收益，不合并 main。

### §14.189 统一客观事实验证、结案反馈与纠正/报告保护（2026-12-24，分支 `codex/unified-investigation-state`，未合并 main）

- **分支/基线/边界**：从 §14.188 当前分支继续，保留运行期 `InvestigationTracker` 接线；基线 A0 = main `fbe1c65b`（§14.187 正式深判 Base），代码/文档功能提交 **`d1d347cf`**（真实 A1 运行 commit）。只改验证/结案/报告管理/预算权限/对应测试与离线-真实分析文档，不改提示词主体、专家权重/阈值/候选与空间算法、模型证据采纳策略、SFT、不改本地/远端 main；不扩到 60 图；未回写历史 trace。
- **三层与统一结案**：新增 `state_machine/validation_pipeline.py`（schema `validation_pipeline_14189/1`）：协议层复用 Parser/client；**常开客观事实层** `evaluate_objective_facts` 聚合 `validate_measurement_state`（verdict-time tracker snapshot；已测称未测、未调用称已调用、未测专家称返回、失败称有效、有局部测量称无/全耗尽、stale 状态；限定证据判断/能力范围/计划假设/仅点名未测工具，歧义仅审计）、`validate_primary_evidence`（复用 EvidenceLedger 所有权/数值/阈值/primary_evidence 一致性）、区域/结构化同区事实（`_same_region_*`+`_NEGATED_SAME_REGION` 收窄修复）、`validate_label_consistency`（合法标签、Tampered 需整体 Fake、明确局部判断需有效测量，保留 `local_downgrade_audit`，控制器从不改标签）、report/tool 矛盾；**LAST CHECK** 保留可配置主观充分性/决策复核，客观 issue 不进入/不需 LAST CHECK 开关，`last_check=False` 仍执行。正常/LAST CHECK 重交/证据或客观纠正/forced/conflict/emergency/extra final-only 全路径执行并记录。
- **反馈/预算/权限统一**：`budget_remaining_now` 统一模型轮次与专家调用，修复 `local_closing` `<=` 越界、`coverage_review` 缺 expert budget；`permission.budget_context` 记录剩余模型轮/专家/可调用源/是否允许 retest；仅客观错误→要求用现有证据重写，客观+调查问题且预算允许→保留自主补测，LAST CHECK 同证据+同问题去重仅去重反馈不复验；label conflict 优先并合并 objective/其他反馈；review 路径合并 objective 与 certainty，减少串行改写；预算边界不发起未记账 inline 纠正，转唯一 extra final-only，不新增轮次/专家预算/无限纠正。
- **纠正接管/候选管理**：`ValidationCandidateManager` 记录 raw output/原解析/原验证/每个纠正结果/最终采纳/拒绝原因及 failure_reason；正常 inline、证据纠正、客观纠正、extra final-only 纠正必须依次通过 final 协议诊断、合法标签、非空 report、最新态度客观复验才可采纳；格式失败/工具调用混合/缺 verdict/非法标签/事实错误不覆盖前版，原结论若仍满足当前状态可保留但不得为保留而豁免必须修改的客观错误；新证据后按最新 snapshot 复核；预算耗尽无合法裁决保留显式 `validation_failed`/失败原因和 raw 输出；区分模型主动 Uncertain 与系统失败。真实 A1 16图 candidate adopted 16/rejected 18（18 为中间候选被后续取代），0 validation failure。
- **取消报告静默改写**：运行期移除 `_normalize_measured_tool_status` 调用、`工具状态：`自动前缀、缺失 report 硬编码模型口吻兜底（normal/forced/conflict/emergency/extra）；report/reason/verdict 原样保留，新增 `report_check`（是否原文保留/缺失/独立 tool_status）与 `validation_pipeline.objective_facts/report`；report 与事实矛盾交模型自纠，最终缺 report 显式失败；独立 synthesis 只读冻结最终裁决/状态，仍不重新决定标签；废弃 helper 仅为旧直接测试兼容保留。
- **测试**：新增 `tests/test_validation_pipeline_14189.py` **26项**（覆盖要求17类：已测称未测、未测引用、测量不足合理措辞、TruFor测/PIM未调用、失败/预算/未试区分、同区/异区/候选归因、规则阈值 vs 实测、Tampered/整体冲突、LAST CHECK关闭、同证据去重、新证据复评、多问题合并、纠正失败不覆盖、双无效显式失败、normal/forced/extra一致、无静默改写、fast兼容与并发隔离；另新增真实试跑误报回归）；相关旧测按新契约更新；全量 `pytest -q` **2157 passed, 6 skipped, 2 warnings in 92.18s**（`sft_data/validation_pipeline_14189_20261223/pytest_full_14189.log`）。
- **历史离线回放**（`scripts/replay_validation_pipeline_14189.py`，只读、每正式裁决轮仅用此前可见 evidence/state 重建 tracker/ledger，不读未来证据）：§14.188 核心 **556 会话/1382 轮**：任意客观问题 170 会话/192 轮；无客观问题 1190 轮（86.11%）/386 会话全轮通过；**新检出 2 会话/2 轮**（63067_A1 turn11、跨域 779d… turn13，均 `local_measured_claimed_unmeasured`）且均真实事实矛盾；扩展 1340 会话/3042 轮：有任意问题 450/543，通过 2499（82.15%），新检出 **6 会话/8 轮**（local_measured_claimed_unmeasured 7、available_tools_claimed_exhausted 1）全部真实矛盾，0 合理措辞误报/0 不确定；focus：63067_A1/9e37_A2_stale 识别，161_adm_85/eb_gen_073 旧 local_closing 覆盖，Glide 标签冲突保持，1002 阈值引用无误报，63067_A0/A2 干净，9e37 旧问题保留；历史纠正 57 例（46 failed/11 pass_after，19 有原 verdict 且 0 标签差分）；重复客观问题同证据 13/13（扩展55/55）；需模型重生成确认 2/6 会话。
- **真实16图深判对照**（复用 §14.185/186 原16图 JPEG-q95 清单 sha256 `f7ffbe95…`、专家/probe缓存；A0 main `fbe1c65b` 独立 worktree，A1 `d1d347cf` 独立同环境 vLLM0.35.0/Qwen3-VL-8B-Instruct@0c351dd0/BF16/并发4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0/同预算/同配置，独立模型会话；16/16 无失败）：A0 wall707.995s→A1 wall587.163s。检测：overall 判对均13/16（A0 error1/abstain2→A1 error2/abstain1；Real FP1→2）；local 正确6→9、TP2→6、FP2→3、FN6→2、Uncertain8→2、P .50→.667、R .25→.75、F1 .333→.706、loc_hit2→4、bbox IoU .225→.416、mask IoU .172→.325、both6→9；损失：2未编辑原图 eb024/026 original Not→Uncertain、51724 authentic Uncertain→Fake/Tampered(新Real FP)；增益含67476/55762/eb024 edited/3aac/eb026 edited局部correct等。状态/调查：首次裁决前未测局部10→6、仅PROBE10→6；tracker观测32/32(100%)正确；measured-but-claims-unmeasured 0、report/tool矛盾0、离线客观问题0、A1运行期objective issues 0（16图模型输出本身干净，不等于覆盖收益）。结案：LAST CHECK checks26→19/会话14→14、反馈轮19→18、merged6→2、proactive retest13→6、expert calls34→32、model turns71→66、实际推理investigation72→66/全88→82、format retry1→0/截断1→0、review rounds18→18、0 correction/validation failure、synthesis16/16完成且与冻结裁决/证据一致；A0 report静默前缀/改写16→A1 0；报告原文保留16/16。成本：investigation input 1,191,509→1,092,677(−8.29%)、visual 189,006→167,064(−11.61%)、generated 29,591→25,502(−13.82%)、全输入−7.55%、全生成−12.54%、elapsed合计2393.8→2089.8s(mean149.6→130.6,max314.8→214.7)、wall−17.07%、吞吐81.36→98.10图/h(+20.57%)、prefix hit81.77→81.17%、GPU util mean95.91→96.57、peak49,092.1MB不变。**试跑纠偏**：A1首次诊断跑暴露复用规则两误报（“未提供具体同区反证”误判否认同区；规则阈值“响应<0.75/可靠性<0.60”误判fabricated、“高置信度AI生成概率”误判reliability），已修复+回归并完整重跑A1 16图，最终0误报；A0/A1同时包含§14.188状态层，检测差异不能单独归因§14.189。
- **产物/文档**：`sft_data/validation_pipeline_14189_20261223/REPORT_14189.md`（规则清单/旧检查处置/测试/回放/16图记录配置逐图与案例/8问）、`summary.json`/`per_session.jsonl`/`per_turn.jsonl`/`focus_cases.json`/`correction_cases.json`/`REPORT_14189.md`、`real_compare_config.json`/`real_compare_summary.json`/`per_image_14189.json/.csv`/`cases_14189.json`/`real_compare/A0_16`+`A1_16`（records/traces/run meta/logs）、`pytest_full_14189.log`；脚本 `scripts/replay_validation_pipeline_14189.py`、`scripts/analyze_validation_pipeline_14189.py`；文档 `CONTROLLER_AUDIT.md §17`、`KNOWN_ISSUES.md §AX`、`plan.md §14.189`、`claude_operation_log.md`。
- **结论/下一步**：P-02/P-03/P-04/P-07 核心已解决并有测试/回放/真实对照，P-06/P-17/P-20/P-21 部分解决；仍保留旧 `local_closing` 兼容规则、`coverage` 混合职责、废弃 helper、inline 单次纠正与 client 重试口径、完整 FinalizationSnapshot/ReviewPlanner 未做（详见 §AX.2）；检测上局部 TP/F1/定位/总体局部同时正确与效率改善，但出现 51724 authentic 新 Real FP 与两个未编辑原图 Not→Uncertain、51724/gecko edited 过度 Not tampered，属模型证据采纳/提示策略问题，不应用硬规则改标签。**按要求停止在16图，等待用户复核；不扩60、不合并main、不改策略/SFT**；阶段提交并 push 当前分支；建议复核后先做 AX-10/11 小清理与案例评审，再进入 §14.190 提示词统一/重复清理。


### §14.191 A1-Fix EvidenceLedger 数值归属修复、结案状态统一与双口径评测（2026-12-24，分支 `codex/deep-a1-validation-fix`，未合并 main）

- **分支/基线**：从 §14.189 A1 完整提交 `c71881e2` 新建独立分支 `codex/deep-a1-validation-fix`；运行时代码基于 `d1d347cf`，不继承 §14.190 A2（`573f2f18`）的提示词/候选策略/证据压缩/状态提示/专家返回提示；保留旧分支 `codex/unified-investigation-state` 及 §14.190 历史；不改专家阈值/权重/标签策略/合并 main；本轮只做工程/离线验收，60/80 真实运行见 §14.192/§14.193。
- **EvidenceLedger（`utils/evidence_ledger.py`）**：候选上下文改为顺序继承（移除整句未来候选 `sentence_cands` 回退；024 PROBE 0.7546 不再被后文 c1 绑定）；`field_owners` 给 `per_source`/顶层候选响应与可靠性（多来源 `__multiple__`，`reliability_source` 按真实来源）/空间关系统计/`cross_expert_trufor`/`region_summary`/`pim_region_check` 标注真实专家来源，支持跨 token 合并候选的专家归属字段；候选/字段匹配按专家来源校验；括号/方括号感知分句（`（响应0.830，可靠性0.620）` 保持同候选；`c1、c2` 列表不拆）；裸专家数值 `PROBE 0.7546`/`PROBE（0.7546）` 进入检查；`iou` 仅英文词边界；`覆盖全图/area` 面积角色；引号长整数不当作测量；括号列表共享尾随 cue 不强绑首 role；多专家同分句无法唯一归属记 `ambiguous_attribution`（candidate 级，非 defect）；保留 §14.178–179 实测 vs 规则阈值机制。
- **空间校验（`state_machine/controller.py`）**：同区声明识别补充“交叠/overlap”且括号内分号保持同句；024 原输出/存储报告均继续检出 `same_region_citation`/`evidence_candidate_mismatch`，不削弱现有空间/候选引用校验；不改提示/阈值/采纳策略。
- **状态统一**：新增 `state_machine/final_status.py`（schema `final_status_14191/1`），controller 在合成后写入 `final_verdict["final_status"]`，不改 verdict/local/reason/report；derived 字段含 `model_submitted`/`model_verdict_legal`/`model_active_uncertain`/`validation_status`/`validation_failed`/`verdict_accepted`/`failure_reason`/`failure_category`/`correction_attempted`/`correction_adopted`/`budget_exhausted`/`synthesis_status`/`synthesis_completed`/`report_generation_failed`；区分正常接受、主动 Uncertain、格式失败、预算耗尽无合法裁决、客观失败、纠正失败、接受但 synthesis 单独失败；`raw_and_valid_labels` 保留原裁决并在未接受时返回 SYSTEM_FAILURE。
- **双口径评测**：新增 `utils/eval_metrics.py`（schema `dual_metrics_14191/1`）输出 raw 模型提交口径与 system_formally_valid 正式接受口径；相同分母，失败/弃权计入分母单列；IoU/loc_hit 分母为全部 edited 图（缺失/失败=0）；`scripts/analyze_validation_pipeline_14189.py` 新增 `detection_dual` 与逐行投影，`scripts/analyze_original_image_context_14185.py` summary 增 `quality.dual_metrics`；新增 `scripts/audit_validation_fix_14191.py` 离线审计入口。
- **离线验收**：`sft_data/deep_a1_validation_fix_14191_20261224/offline_validation.json` / `REPORT_14191.md`；024 original 4 断言全 true（PROBE 0.7546 不再误归属；TruFor c1 0.830 正常；真实 spatial `region_citation`+`evidence_candidate_mismatch` 保留；stored report 数值干净）；1340/3042 历史回放 0 错误，22 轮/13 会话变化（含 hotfix2 括号比较阈值 role 误判）：移除 misattributed_value 15 + misattributed_field 8，唯一新增为 malformed JSON 026_bird 的真实 region_citation，无新增合法引用/阈值/fabricated 误报；core556 通过 1190→1192/1382，extended1340 通过 2499→2515/3042，新检出仍 2/2 与 8 轮全真实矛盾；1111 轮子集 issue_to_pass=2、pass_to_issue=0、无新增 threshold/misattr/fabricated；A0/A1 16 raw==valid（A0 overall13/local6、A1 overall13/local9），A2 16 accepted15/correction_failed1；A2 raw overall11/local3/TP3/FP4/F1.400 → formal overall10/16(.625)/system failure1/local correct3/precision.50/F1.4286/FN2/TN0/system failure1，024 原 raw Fake 不再有效计对；A2 历史门禁 overall 11→10 需更正。
- **测试/产物**：新增 `tests/test_evidence_ledger_binding_14191.py` 16项、`tests/test_final_status_metrics_14191.py` 10项、`tests/test_validation_pipeline_14189.py` +2项集成；全量 pytest **2185 passed, 6 skipped, 2 warnings**（`sft_data/deep_a1_validation_fix_14191_20261224/pytest_full_14191.log`）；产物 `REPORT_14191.md`、`offline_validation.json`、`offline_replay_14189/`、`audit_stdout.txt`；脚本 `scripts/audit_validation_fix_14191.py`、`scripts/run_a1fix_60_14192.py`；文档 `plan.md`/`KNOWN_ISSUES.md`/`claude_operation_log.md`。
- **冻结/下一步**：A1-Fix 运行时冻结为当前提交；按任务继续 §14.192 完整60图（A1-Fix 16 + remaining22 + remaining22，显式 vLLM0.35.0 路径）与 §14.193 跨域80图（main vs A1-Fix 四批配对）；完成后停止等待 review，不合并 main、不跑原200/新260/SFT。


### §14.192 A1-Fix 完整60图回归与正式 main 对照（2026-12-24，分支 `codex/deep-a1-validation-fix`，未合并 main）

- **分支/运行时**：A1-Fix runtime 冻结提交 `9b9f8227`（`d1d347cf` + §14.191 EvidenceLedger 归属/结案状态/双口径修复）；固定 Qwen3-VL-8B-Instruct@0c351dd0/vLLM0.35.0（`/root/autodl-tmp/vllm_env_14164/bin/vllm` 显式参数）/BF16/并发4/Prefix Cache on/Batch Invariance on/FLASH_ATTN/seed0/同专家与probe缓存；不继承 §14.190 A2 提示/策略；不合并 main、不跑原200/新260/SFT。
- **三批运行**：`scripts/run_a1fix_60_14192.py`（resume/progress）16 + remaining44 batch1(22) + batch2(22) = **60/60，0失败/0 OOM/0 protocol/validation failure，synthesis 60/60 completed**；runner累计 wall 2357.5s（16 642.48s + batch1 960.67s + batch2 754.35s；view60 纯推理 wall 2194.03s）。产物 `sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/`（records/traces/run_meta/perf/gpu/logs）+ `progress.jsonl`/`progress.txt`。
- **16 图 A1 original vs A1-Fix**（`A1Fix_60/16` vs §14.189 real_compare/A1_16）：初始 user、首个 assistant、完整 conversation、verdict/local/report **16/16 逐字一致**，divergence 0，0 校验/纠正差异，synthesis16/16；检测 raw=formal 13/16 overall、9/16 local、TP6/FP3/FN2/Uncertain2、F1 .7059、loc_hit4/8、bbox .4159/mask .3251；token/成本与 A1 original16逐项相同。说明 §14.191 修复不影响干净轨迹。
- **完整60检测（A0 = §14.186 A1 formal main 60，runtime==fbe1c65b；A1-Fix = 本分支）**：
  - 主基线 A0：overall 50/60 (.8333，wrong5/abstain5，Real FP3/Real abstain3，fake missed2/abstain2)；local correct38/60、TP9/FP2/FN9、uncertain18(edited7/unedited11)、P .8182/R .5000/F1 .6207、both36、loc_hit9、bbox IoU .3765、mask IoU .3271。
  - **A1-Fix**：overall **51/60 (.8500，wrong4/abstain5，Real FP3/Real abstain3，fake missed1/abstain2)**；local correct **36/60**、TP **13**/FP **5**/FN **5**、uncertain **15**(edited1/unedited14)、P **.7222**/R **.7222**/F1 **.7222**、both **34**、label_right_loc_right11/label_right_loc_wrong2、**loc_hit 11**、bbox IoU **.4750**、mask IoU **.4047**；60/60 accepted，0 system failure（双口径 raw=formal）。
  - 子集：16 图 main 13/6 vs A1Fix 13/9 (TP2→6, FP2→3, F1 .333→.706, loc_hit2→4)；remaining44 main 37/32 vs A1Fix 38/27 (TP7→7, FP0→2, F1 .824→.737, loc_hit7→7, IoU .498→.522/.451→.468)。main→A1Fix overall 净+1（gain 44747 authentic/Glide/41587 edited/62b0de4a；loss 9e37/63067 authentic/columbia15 edited），local 正确 38→36 净−2但 TP+4/FN−4/Recall+.222/F1+.102/IoU+.099+.078/loc_hit+2；新增 local FP5（含 51724 authentic、Glide、081 original、836）与局部 loss 10（多为未编辑原图/whole-gen 转 Uncertain；51724/gecko edited 转 Not tampered；columbia15 edited 转 Uncertain）。
- **调查行为（view60 `full60_summary.json`）**：first_tool probe56/trufor4 不变；首裁前已局部测量 19→**31**；首裁仅 PROBE 41→**29**(uncertain31→22/not tampered8→6)；首裁前主动补测 calls15→**28**(samples15→27)；post-verdict自主2→3（总计17→31）；LAST CHECK反馈85→**67**事件(samples52→50)、checks111→**77**、retest calls47→**30**(samples44→28)；PIM measurements8→6（A0 last_check_retest6+post_verdict_autonomous2；A1 last_check_retest2+post_verdict_autonomous3+proactive_investigation1），dual_local8→6，pim_before_trufor0；format retries/truncated2→6；budget/forced/protocol/invalid/dup/unexecuted0；verdict_validation_failed0。
- **严格候选采纳**：A0 候选152严格采纳11（旧审计26过计15），strong18/样本16采纳7/样本7；onGT strong7采6=85.71%，非编辑区strong11误采1=9.09%，off-target edited2采0；中低可靠高响应25/17采2（onGT5采1/offGT20采1）；PIM高响应3采0。A1-Fix 候选149严格采纳18（旧审计40过计22），strong17/样本16采纳10/样本10；onGT strong7采7=**100%**，非编辑区strong10误采3=**30%**（off-target2采1=50%，unedited8采2=25%）；中低可靠高响应26/17采5（onGT6采3/offGT20采2）；PIM高响应4采4。
- **工程/上下文/成本**：60图 context integrity 257 calls/0 violations，prompt render 257 calls/524 attachments/0 bad，A0 paired 60 首轮 prompt/output一致（差异从call2）；0 silent report rewrite、0 validation failure、synthesis60/60。成本 A0→A1Fix：investigation input 4,790,606→4,180,041(−12.75%)、visual 850,800→693,731(−18.46%)、generated108,116→97,206(−10.09%)、synthesis input531,515→525,393、gen13,219→13,336；all calls341→317；model turns mean4.65→4.18；expert calls124→121；elapsed total8875.2→7810.7s(−12.0%，mean147.9→130.2/median130.5→119.4/P90 207.0→222.8)；wall2402.2→2194.0s(−8.66%)，吞吐89.92→98.45 records/h(+9.48%)；prefix hit .8297→.8153/all .7599→.7390；GPU peak49,092.1MB不变/util mean96.95→96.65；TTFT mean1.0368→0.9959s。
- **产物/测试**：`PROGRESS_16_14192.md`、`PROGRESS_60_14192.md`、`analysis_60/`、`view60/analysis_view60/`、`final_stats_14192_14193.json`；`utils/eval_metrics.py` loc_hit 对齐历史 regions_iou (bbox IoU>=0.1)、local_fn 为 edited 全部非 TP（弃权/失败单列）；测试新增 16+10+2 项已过，全量 pytest 2185 passed/6 skipped（后续再做最终全量确认）；提交节点 `9b9f8227`、`2a17320c`、`bb35bc9e`。
- **下一步**：按任务继续 §14.193 跨域80图 B0 main vs B1 A1-Fix 四批配对（25/25/15/15）；完成后统一工作台、最终报告与10问，停止等待 review；不合并 main、不跑原200/新260/SFT。


### §14.193 跨域80图 B0(main) vs B1(A1-Fix) 配对、统一工作台与最终报告（2026-12-24，分支 `codex/deep-a1-validation-fix`，未合并 main）

- **分支/运行时/边界**：B0=正式 main `fbe1c65b`（worktree `/root/autodl-tmp/innovation_project_a0_14189`）；B1=A1-Fix 运行时 `9b9f8227` + hotfix2 `7fc5e05b`；固定 Qwen3-VL-8B-Instruct@0c351dd0、vLLM0.35.0（显式 `/root/autodl-tmp/vllm_env_14164/bin/vllm`）、BF16/c4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0/同专家与probe缓存/原图持久携带/独立 synthesis；不继承 §14.190 A2 提示/状态/候选/JSON/证据策略，不改提示/阈值/证据采纳策略；未合并 main、未运行原200/新260/SFT、未 `git push`。
- **数据与运行**：冻结 `cross_domain80`（原 Pilot50：FakeFlickr20/COVERAGE10/OpenForensics8/DocTamper8/CORD4观察 + 标准化 supplement30：AIForge-Doc-v2 12/FFHQ-FM-GAN10/FFHQ-FM-Diffusion8；主指标76排除CORD4，Real25/Fake51，edited46/unedited30）。eval30 标准化14张重缩放→JPEG-q95（matching masks/caches/probe_cache），16张字节一致；四批配对 25/25/15/15：pair1 `a907d1c7`、pair2 `3c74e7af`、pair3 `a332a062`、pair4 `e980f7e3`；B0 80/80、B1 80/80 全部完成，0失败/0 OOM，synthesis 80/80，raw=formal（主指标76 B0 validation pass74/pass_after2，B1 pass75/pass_after1；accepted均76）。**hotfix2**（`7fc5e05b`）：B1 pilot50 样本 `1002b0012ba52394e29a` 合法“概率0.251（低于其诊断阈值0.5）”被旧 ledger 误报为 misattributed_field 导致 correction_failed；修复括号内比较阈值 role 后重跑（wall 77.71s），输出仍 Real/Not tampered（truth Fake/Tampered，正式计错但 accepted/pass/synthesis completed），旧失败 trace/record 归档 `archive_pre_hotfix_1002/`；其余 B1 pilot50 49条与 A1Fix60 无 validation-trigger 路径，未重跑；该修复同时清掉历史1340回放6条括号比较阈值 misattributed_field 误报（总移除 misattr_value15+misattr_field8）。
- **检测结果（主指标76，raw=formal；B0→B1）**：overall 40→**43**/76（+3；abstain4→2，error32→31；Real FP0，Real abstain3→2）；local 正确 37→**36**（TP11→10、FP0、FN35→36、uncertain11、edited abstain7/unedited4 均不变；P1.0/R.2391→.2174/F1.3859→.3572）；loc_hit9→9、bbox IoU .1432→.1262、mask IoU .1200→.1124、both33→33；24样本标签变化（overall gain5/loss2，local gain7/loss8）。全80（含CORD4观察）B0 40/80 overall、37 local、TP11/FP2/unc13；B1 43/80、36 local、TP10/FP1/unc11；两臂均0 system failure。
- **分数据集/内容（主指标76，B0→B1）**：FakeFlickr overall12→11/local11→8/TP2→0；COVERAGE 7→6/7→5/TP2→0；OpenForensics 5→5/5→5/TP5→5；DocTamper 1→1/1→1/TP1→1（仅 SCD_000006618/d721 两臂正确，其余7/8漏）；AIForge-Doc-v2 7→**8**/6→**7**/TP1→**2**（779d wildreceipt 新增正确，7a272 两臂正确）；FFHQ-FM-GAN 5→**7**/5→**7**/TP0→**2**（3108/39674 新增 Fake/Tampered）；FFHQ-FM-Diffusion 3→**5**/2→3/TP0→0（多张 Real 改善：54652/60442/1373；21781/41624/24564/9442 仍漏）。内容类：natural(30) overall19→17/local18→13/TP4→0；face(26) 13→**17**/12→**15**/TP5→**7**/unc5→3；document(20) 8→**9**/7→**8**/TP2→**3**。收益集中于部分人脸与 AIForge，自然域/DocTamper 仍弱。
- **归因（主指标76）**：编辑46 七类 B0→B1：`expert_localized_adopted_correct` 8→8（另 label_right_location_miss 2→1、high_mislocalized_model_correct 1→1，合计 B0 TP11/B1 TP10）；`expert_localized_not_adopted` 25→**26**；`expert_high_mislocalized_model_miss` 10→10；`expert_no_detection_*` 0→0。专家 map-high 命中35/46（76.1%），完全无信号0，**26张专家定位正确但未采纳**是主要瓶颈；10张专家高响应定位错误。未编辑30四类：correct_rejection_expert_hotspot 26→26、correct_rejection_no_expert_hotspot 0→0、false_positive_tampered 0→0、abstention_or_system_failure 4→4（B0/B1各4张未编辑主动Uncertain）。
- **行为/配对工具（主指标76，B0→B1）**：first_tool probe76均；executed_order B0 74 probe+trufor/2三专家 vs B1 71两专家/3三专家/2 probe-only；首裁前已局部测量13→**18**；首裁前/仅PROBE首裁63→**58**（Probe-only uncertain30→31、not tampered33→27）；首裁前主动补测calls13→**18**（samples13→18）；post-verdict自主0→2（总13→20）；PIM samples2→3（A0 last_check2；B1 last_check1+post_auto2）；dual_local2→3；LAST CHECK反馈132→**120**（samples73→72）、checks158→**134**、retest calls65→**57**（samples63→56）；feedback turns287→274；format retry/truncated9→7。配对工具变化3增加/4减少/PIM变化5：移除TruFor使 a0ed/3a0c 局部降级；移除PIM使 8f4d24a2 改善 Real/Not tampered（7f16 仍错）；增加PIM使 b0b0 改善 overall Uncertain→Real（3f79/9680无收益）。
- **CAT-Net 互补性（独立历史测量，不接入 Agent）**：编辑46中 TruFor∪PIM hit35、双专家均漏11、CAT hit11、**双专家均漏且CAT仅补1例**（f8a7288a50d142989b93 OpenForensics）；三者均hit10/均漏10；分库 OpenForensics6/8、COVERAGE3/5、DocTamper1/8、AIForge1/6、FakeFlickr/FFHQ-GAN/Diffusion0；若采纳最多+1 local correct。CAT无图级分、依赖真实JPEG DCT/量化表，与既有专家高度重叠，不建议默认作为第四专家接入 Agent；仅可在文档/复制粘贴/人脸特定高不确定场景作门控复核或离线人工审查的 DTD 补充（历史成本0.9–1.7s/图、峰值约26–27GB、权重915.5MB）。
- **缩放效应**：eval30 14 resized/16 unchanged；B0 resized 7/14 overall、6 local、TP0/7、专家hit4、CAT0；unchanged 8/16、7、TP1/8、专家8、CAT1。B1 resized 9/14、9、TP2/7、专家4、CAT0；unchanged 11/16、8、TP2/8、专家8、CAT1。B1 resized 改善但 resized14全部来自 FFHQ-FM-GAN10+AIForge xfund4，与 unchanged 分布不同，不能作纯因果缩放效应，需保留 resized 分层汇报。
- **成本（主指标76；all80见括号）**：B0→B1：investigation input 6,236,311→5,919,023（−5.09%；all80 6,556,366→6,243,457，−4.77%）；generated 147,267→126,667（−13.99%；all80 −12.28%）；synthesis input653,185→652,220/gen16,904→17,225；model_call_attempts376→357、turns mean4.829→4.605、expert calls154→153；elapsed total 11,369.5→10,061.7s（−11.5%；mean149.6→132.4/median133.2→125.4/P90 219.2→200.2）；wall 4批 wrapper 3,526.44→3,280.29s（−6.98%；加hotfix重跑77.71后−4.78%），80图吞吐81.67→87.80/h（含重跑85.77）；prefix hit .7653→.7585；GPU util 97.13→96.68%、peak49,092.1MB不变；perf calls475→459。
- **工程/验证**：B0/B1 80/80 accepted、0 system failure、synthesis80/80；input audit B0 376/B1 357 calls：initial task/初始原图 loaded 均376/357，0 violations、0 load failures。B0主指标76/76 report带“工具状态：”前缀（全80 80/80含前缀），B1 0/76（0/80）。B0旧ledger findings：bce101d0 2 fabricated_value（规则阈值.75/.60）纠正后pass_after；7a272a22 1 misattributed_value（probe raw .0861误绑c1）纠正incomplete evidence_reference_failed但仍accepted/synthesis（旧运行时未阻断）；另有formal label conflict f71fd（主指标）与CORD de90 pass_after。B1无ledger数值/归属误报；仅b705aa63 1个objective measurement_state（measured_tool_claimed_unmeasured）纠正后pass_after/accepted；主指标76 B1 objective_facts中间校验197次/32带issue check/30 sessions（local_judgment_without_measurement27、fabricated_expert_result2、measured_tool_claimed_unmeasured2、local_measured_claimed_unmeasured1、unsupported_rule_threshold1；均中间候选，最终objective pass76/76，0 adopted issue）；0 validation_failed/0 extra_final_only。hotfix2 1002重跑后 accepted（输出同旧raw Real/Not tampered，truth Fake/Tampered计入正式错判）。
- **统一工作台**：`sft_data/deep_a1_validation_fix_14191_20261224/workbench_14191.html`（140卡片：60图A0 main vs A1-Fix + 80图B0 main vs B1 A1-Fix；980 src引用/795唯一资源/0 missing，869个缩略图资产，`workbench_assets_14191/` 19MB）；含并排原图/GT mask/suspicious_regions覆盖/专家map、完整report/synthesis/reasoning/candidates/对话、筛选与点击放大（`scripts/build_workbench_14191.py` 可复现）。
- **测试/报告/停止点**：全量 `pytest_full_14193.log` **2186 passed, 6 skipped, 2 warnings in 87.97s**（新增binding17+final_status/metrics10+controller集成2）；最终报告 `REPORT_FINAL_14192_14193.md`（含§14.191–193数据、限制、最终10问）；统计汇总 `final_stats_14192_14193.json`；节点5提交分析/工作台/最终报告/文档/测试日志。**已完成60+80，按要求停止等待 review；不合并 main、不运行原200/新260/SFT、不推送远程。**


### §14.194 全面复盘 §14.188–§14.193：代码审计、历史回放、逐图证据、弃权/PIM、工作台与控制器重审（2026-12-24，分支 `codex/deep-a1-validation-fix`，只读分析，未合并 main）

- **范围/约束**：仅代码审计、历史轨迹离线回放、逐图证据分析与文档整理；**未改运行时代码、未重跑 MLLM/专家、未做 SFT、未合并 main**；不提交无关文件/数据集原图/软链接/权重/个人文件。
- **版本/hotfix2（`analysis/version_hotfix_consistency.json`）**：A1Fix60 与 B1 pilot50 batch1/2 运行 `9b9f8227`（pre-hotfix）；B1 1002 rerun 与 eval30 运行 `7fc5e05b`（hotfix2）；B0 main80 `fbe1c65b`。hotfix2 `utils/evidence_ledger.py:_number_field_role` 在 post threshold cue 前增加 number→cue 比较动词检查，防止“概率0.251（低于阈值0.5）”误归属 threshold。离线回放旧逻辑：B1 pilot50 50条 changed1（1002，旧 failed→新0 defects）；A1Fix60 changed0；B0_main80 changed0；B1 retest1002 changed0；B1 eval30 changed1（c5f20 旧会误报、实际hotfix运行已pass，不需重跑）。1002替换验证：batch2 records25唯一、loader按sample_id去重加载新 accepted trace（旧 trace/archive 保留只读），80统计B1 accepted80、n80、无重复计数；结论：60/80可作最终有效对照，无其他需重跑样本。
- **diff/修改分类/行为归因**：未继承§14.190（`mllm/message_builder.py`/`candidate_policy.py`/`evidence_tokenizer.py` 与 main逐字相同；deep/fast prompt hash 与 main同；60/80全部同 deep hash）。§14.188 tracker/state_note显式Measured/Unmeasured/权限/预算（A0首state56/60“已有一份局部证据”矛盾 vs A1显式Unmeasured）；§14.189 validation_pipeline客观校验+候选manager+反馈合并/extra final-only/移除报告静默改写；§14.191 final_status/eval双口径/ledger归属/hotfix2；§14.188/191中仅统计审计字段与只读投影不改模型输入。实际输入：call1 prompt/output A0/A1 60/60逐字一致、B0/B1 80/80逐字一致；差异均从首次工具返回后state note开始。原60行为（A0→A1）：first_tool probe56/trufor4不变；首裁前局部测量19→31；主动补测15→28 calls（27 samples，TruFor15→27/PIM0→1）；仅PROBE首裁41→29；LAST CHECK checks111→77（retest47→30 calls/samples44→28）；PIM总8→6（A1 proactive1+last_check2+post_auto3；A0 last_check6+post_auto2）；非控制器强制，是统一状态/提示可见信息改变模型主动调查行为（024 cat edited/55762 edited/51724 edited等实际对话佐证）。
- **自然15漏检专项（`natural15_analysis.json/.csv`、`natural15_per_image_analysis.csv`）**：15/15 edited；B0 local Tampered4/Uncertain4/Not7，B1 local Uncertain4（36afe/b95/4cbee/70706）/Not11、Tampered0/15；4张 changed：4cbee/70706 Tampered→Uncertain、d079/118750 Tampered→Not tampered；PIM实际调用B0仅7f16、B1仅9680；交付TruFor候选与独立top 15/15一致（无C丢失）。主因A7（专家未定位）、B5（高响应低可靠/非强）、E2（强证据被无支持自然结构解释排除 d079/118750）、G1（双专家同区未达强 7f16）；次要D9/F8/E7/J5等。逐图11项/编辑内容/报告/LAST CHECK/GT空间全在JSON/CSV/工作台。
- **原60 FP专项（`fp60_analysis.json/.csv`）**：A0 FP2（836、0824）→A1 FP5：保留2+新增3（51724 authentic、Glide、081 original）、消除0；整图生成/水印/自然边缘/反光误作编辑、非强候选升级（0824/51724/Glide）、PIM无可靠性高响应误用（Glide）、未测PIM负向声明漏检（51724 A1：objective/evidence pass）、watermark忽略（081 original）、LAST CHECK/正确→错检查多为False（初始非正确）。6正例对照：081 edited（区分主体GT候选 vs 水印强候选）、44747 edited（强onGT采纳）、016/024 edited（非强有真实GT支持可采纳）、67476/41587 edited（双专家同区/强支持）；说明误报/漏检核心是证据质量/空间关系/视觉解释与阈值/提示不一致，不是投递丢失。
- **弃权分类（`abstention_classification.json/.csv`）**：58 arm-cases（primary55）；all8类：Unmeasured3、Unavailable0、Budget0、Insufficient21、Conflicting3、Unresolved24、Unnecessary7、System failure0；primary76：Unmeasured3(5.5%)、Insufficient21、Conflicting2、Unresolved24、Unnecessary5(9.1%)；47/55=85.5%为Insufficient21+Unresolved24+Conflicting2，Unmeasured3/55=5.5%，Unnecessary5/55=9.1%；Unnecessary primary5=081 original/eb70 A1/81a B0/3ec3 B0&B1；边界五问已分析（已测≠充分、异常低可靠需PIM非必改判、肉眼无痕不能排除强专家证据、工具无解可保留Uncertain、Unmeasured vs Insufficient vs Unnecessary区分），不加规则。
- **主动调查九问/PIM反事实（`investigation_pim_analysis.json`、`pim_counterfactual_60/80.csv`）**：首裁前局部19→31因state明确Unmeasured/权限，主动补测增加（TruFor占多），LAST CHECK退回/checks下降，PROBE首调56/60与80 76/76不变因首轮输入逐字相同；PIM8→6因主动TruFor替代后期PIM retest；证据足够停PIM反事实60=14/80=14；明确PIM复核价值未调用60=5（gecko/51724 edited/045/63067/columbia15 edited）/80主指标15（163d/3ff4/36afe/7f16/b2ca/4cbee/70706/a723/932c/fa1c/815/d65c/035e/9d62/784c）+51724 authentic反证价值；补PIM也不能解决23/28 no_obvious +12/16 cache_not_on_gt等；历史独立PIM命中≠模型补测必改判（7f16 B0实际调用仍Uncertain、d079/118750历史PIM强仍被B1自然解释拒）。
- **控制器重审（`controller_reaudit.json`；已同步 `CONTROLLER_AUDIT.md §18`）**：25 P项：已完全修复4（P-01/04/07/14）、部分修复11（P-02/03/05/06/09/16/17/19/20/21/23）、仍然存在7（P-08/10/11/12/13/15/18）、应交模型/SFT3（P-22/24/25）。新 gap：BA-1/F-1 51724 A1未测PIM负向声明漏检（validation_pipeline.py:283/478）；BA-2/F-2 fast未真实回归且objective在controller.py:5619常开入6837消耗fast turn+state_note共用；BA-3/F-5 PIM token合并候选/无可靠性；BA-4/F-3 prompt冲突/死常量；BA-5/F-4 coverage/legacy local_closing/FinalizationSnapshot；12项重点问答见CONTROLLER_AUDIT §18.2。
- **工作台/交付**：`sft_data/deep_validation_review_14194_20261224/`：`REPORT_14194.md`、`analysis/*`、`workbench_14194.html`+`workbench_14194_assets/`（48卡片/624图片/0 missing/全相对路径/点击放大/筛选/完整对话/actual vs offline标注）+`workbench_14194.zip`（8.77MB，缩略图≤420px，可 Windows离线解压）；可复现脚本 `scripts/audit_version_14194.py`、`review_14194_common.py`、`analyze_natural15_14194.py`、`analyze_fp60_14194.py`、`analyze_abstention_14194.py`、`analyze_investigation_14194.py`、`audit_controller_14194.py`、`build_workbench_14194.py`；同步更新 `CONTROLLER_AUDIT.md §18`、`KNOWN_ISSUES.md §BA`、`plan.md §14.194`、`claude_operation_log.md`。
- **最终七问摘要**：①有条件暂缓整体合并main：工程有价值但先修A类（fast真实回归/未测负向声明/PIM候选语义/旧兼容口径）；②可归因工程修复：统一状态→更早主动TruFor/更少LAST CHECK/60 overall+1/效率改善，不能归因单一/不等于教会视觉（60局部TP+4与80 local−1/自然0/15含模型采纳与专家定位）；③60局部↑但自然0/15因原60目标较明显/自然15几何细编辑专家未定位7+高响应低可靠5+自然解释拒强证据2；④最主要瓶颈模型证据采纳/视觉解释与弃权校准（80编辑专家hit35中26未采纳、10错定位；60非编辑区strong误采30%）+自然域专家定位/提示校验；⑤正式基线前必须解决fast回归、未测负向声明校验、PIM候选语义、旧兼容coverage/local_closing口径回归、1002/hotfix2 loader回归；⑥下一步先A类工程小修+fast回归→C类提示/证据语义校准配对验证→小步SFT→新200/260，未修A不先SFT/新260；⑦≤3项最高优先：F-1/F-5+fast回归、强/非强证据与自然结构反证校准、PIM/弃权路由校准。
- **停止点/提交**：按任务只读分析完成，提交并 push 当前分支，核对远端 HEAD；停在复核点，不合并 main、不运行原200/新260、不 SFT。


### §14.195 局部专家证据有效性、阈值合理性、双专家融合及 MLLM 实际贡献离线分析（2026-12-24，分支 `codex/deep-a1-validation-fix`，只读离线研究，未合并 main）

- **范围/约束**：基于 §14.194 复盘，复用原60图（A1-Fix vs A0）、历史200图（§14.112/§14.166 锁定清单与 §14.142/§14.166 完整专家缓存）、跨领域80图（§14.171 Pilot50 + §14.173 eval30_standardized，§14.193 B0/B1）的 GT 掩码、专家 raw caches、Agent records/traces；只读 CPU 离线研究。**不修改运行时鉴伪管线/专家/阈值/提示词/控制器/候选生成/裁决策略，不重新运行 Qwen/PROBE/TruFor/PIM/CAT-Net，不做 SFT，不启用 CAT-Net，不读取新260/正式2000留出集，不合并 main**；不提交原始数据集/权重/大型原始响应缓存/临时软链接/无关文件（保留 dataset/benchmark200_v2_preview.zip 等现有未跟踪文件）。
- **数据与去重（P0–P2）**：核对分支/HEAD/origin/main；读取定义代码（`experts/trufor.py`、`experts/pim.py`、`state_machine/candidate_regions.py`、`spatial_relations.py`、`candidate_policy.py`、`evidence_tokenizer.py`、`controller.py`、`validation_pipeline.py`、`utils/evidence_ledger.py`）；建立统一 manifest（sample/dataset/source/content_domain/manipulation_type/input path+sha256/dims/JPEG/resized/gt overall/local/mask/专家缓存及版本/Agent records/trace/集合归属/重叠/统计资格）；验证 60/200/80 输入 SHA 与缓存 key、mask；按 SHA/source group/pair 去重并报告交集，区分 original/edited 同源组，确认 60/200/80 无完全相同评测图、无重复计数；输出 `data_manifest.csv/json`、`data_overlap_and_cache_audit.json`。
- **证据定义（P1）**：输出 `evidence_definitions.md`，明确 TruFor 图级 score、anomaly map、reliability/conf map、候选提取（0.5 connected component）、mean_response、reliability、rank_score=mean*sqrt(area)、合并 IoU>=0.20、top3、稳定ID、强候选（≥0.75 & ≥0.6）；PIM map 含义/无图级/无可靠性、候选提取 0.5、强候选≥0.90；区分官方实现/项目自设/经验阈值/历史实验/未校准假设，待核实项标注；不把响应当概率或为PIM虚构可靠性。
- **专家统一评测口径（P3–P4）**：四层：图像级（专家是否有效异常提示、未编辑误报、P/R/F1/FPR/Spec/BA、连续分数 AUROC/AUPRC，PIM派生 max区域响应/面积等标为项目离线构造）；像素级（mask IoU、Pixel F1/P/R、GT覆盖、预测区域纯度、高响应面积、GT内外均值差）；候选区域级（mask IoU、bbox IoU、GT覆盖率/候选纯度、面积/宽高比/响应均值/峰值/可靠性、空间关系、定位命中及 IoU≥0.1/0.3/0.5 敏感性）；Agent最终裁决级（overall/local正确、TP/FP/FN/Uncertain、loc hit、both correct、调用专家数，区分响应/定位/投递/引用/采纳/标签/定位）。
- **TruFor 专项（P3）**：图级 band [0,.2)...[.9,1] 各档 n/编辑未编辑/定位命中/mask IoU/误响应/Tampered采纳及正确率；候选二维响应×可靠性矩阵并区分 c1/最高响应/强候选/全部投递/原始缓存未投递候选；图像级与候选级样本数；评估可靠性 incremental value（固定响应/可靠性分档、Spearman、高响应像素可靠性、区域内外差异、GT内外分布、领域分层）；阈值扫描响应{0.55..0.90}×可靠性{0.30..0.80}，仅响应/仅可靠性/联合/正式/简单连续打分；报告 P/R/F1/FPR/定位/覆盖率/混淆矩阵与保守/均衡/高召回/正式工作点（注意提取阶段0.5截断，不作外推）；输出 `trufor_image_metrics.csv`、`trufor_candidate_metrics.csv`、`trufor_response_reliability_matrix.csv`、`trufor_threshold_sweep.csv`。
- **PIM 专项（P3–P4）**：响应分档 [<.5..[.95,1]] 候选/图片/定位/IoU/覆盖/纯度/未编辑误响应/采纳率；特征比较（区域均值/峰值/高响应像素比例/最大连通面积/集中度/内外差异/弥散比例/主次候选差）；0.90阈值扫描；不同编辑类型/领域/水印/弥散/小区域能力；代表案例（高响应准确/高响应错位/<0.90准确/TruFor漏PIM命中/PIM有效阴性/PIM误导）；输出 `pim_candidate_metrics.csv`、`pim_threshold_sweep.csv`。
- **双专家空间/融合（P4）**：基于实际 mask 与稳定 ID 复用 `spatial_relations.py`（overlap IoU>=0.20, containment coverage>=0.80, partial>=0.20, weak_overlap, disjoint, bbox仅重叠, merged candidate）分析10种组合+containment/partial；比较双专家同区是否提高定位可信度、弥补TruFor可靠性不足、双非强同区价值、同区非编辑结构放大误报；输出 `dual_expert_spatial_analysis.csv`、`dual_expert_fusion_comparison.csv`（含简单融合/固定规则/Agent 对照，不假设独立证据）。
- **PIM补测价值/路由（P4）**：8类PIM增量价值 + 6类路由离线比较（all-PIM / 仅无强TruFor / 高响应低可靠 / 未定位明确候选 / 真实Agent策略 / 统计规则），报告新增定位命中/共同命中/共同漏检/潜在复核机会/无效调用/低可靠补救/强证据后收益风险；区分理论获得正确候选与MLLM实际改判；输出 `pim_incremental_value.csv`。
- **MLLM实际贡献（P5）**：主用 A1-Fix60 + B1跨域80（主指标76，CORD单列）真实 records/traces；历史200 Agent版本单列补充不混统计。建立 A–K 采纳矩阵（专家正确采纳/专家正确否决/专家错误否决/专家错误采纳/单专家非强综合正确/双非强融合正确/有正确证据不必要弃权/证据不足合理弃权/定位正确未投递/标签对证据定位错/未调用潜在补救专家），区分图像/定位/归因正确；核对模型引用候选数值与候选来源；输入 `mllm_evidence_adoption.csv`、`mllm_contribution_summary.json`。
- **简单算法基线与阈值依赖（P5）**：离线基线与当前 Agent：TruFor图级阈值、TruFor强候选、PIM强候选、OR/AND、双专家同区、简单融合、Agent实际获得证据、Agent+固定双专家全量；二分类与允许弃权两套协议预先固定（无强候选映射规则明确）；报告 P/R/F1/Balanced Acc、未编辑局部误报、弃权率/覆盖率/覆盖准确率/弃权总分母正确率、定位/IoU、调用成本；统计强候选采纳率/无强Tampered采纳率/强正确错误否决/强错误正确否决/非强命中正确采纳/非强未命中错误采纳/临界上下变化/明确未达强弃权/非强综合判对/表面判对但引用错；给出新增正确/损失/净收益与具体案例。
- **分层与泛化（P6）**：按数据集、自然/人脸/文档、真实照片/整图生成、真图局部编辑/生成图后续编辑、传统拼接/复制移动/生成式/文档/人脸、编辑面积、分辨率/缩放、专家缓存版本输出 `domain_summary.csv`；Wilson/按source group bootstrap CI；阈值选择与验证分离（60探索 / 200+80验证、按source group分组CV、leave-one-dataset-out）；轻量统计模型（逻辑回归/二维分箱/isotonic，仅运行时可见特征，不用GT/数据集/路径/编辑方式，分组留出）输出 `threshold_generalization.json`；不把探索结果包装成独立测试成绩。
- **重点案例（P7）**：覆盖 d079/118750、55762/67476/024 cat/016 letter/081 ostrich edited、b2ca7/7f161、a7237/9680e、836/0824/51724 authentic/Glide/081 original、21781/41624/bb29/1002 及代表正反例；核对7f161 B1未实际调用PIM不能把历史缓存当已收双专家证据、b2ca7 B0虚构预算/工具限制；登记 KNOWN_ISSUES（本轮不改运行时代码）。
- **可视化/工作台/交付（P7–P8）**：`figures/`（总览、TruFor热力图/PR/分布、PIM分布/分档、双专家、MLLM采纳混淆矩阵/案例）；`workbench_14195.html`+`workbench_14195_assets/`+`workbench_14195.zip`（本地相对路径，点击热力图格子筛选样本，按数据集/内容/专家/响应区间/可靠性/强候选/命中/采纳/正确性筛选，案例原图/GT/overlay/TruFor anomaly+reliability/PIM response/候选/GT IoU/调用顺序/收到证据/关键回答/最终报告/归因建议，复用已有缩略图避免大复制，验证0 missing，zip SHA-256）；`sft_data/expert_evidence_calibration_14195_20261224/` 交付 `REPORT_14195.md`、`evidence_definitions.md`、所有CSV/JSON、重点案例、可复现离线脚本与测试；同步 `plan.md §14.195`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；分阶段提交，完成后推送当前分支并核对远端 HEAD，停在复核点。

#### §14.195 实施结果（只读离线分析完成，2026-12-24，未合并 main）

- **数据池/去重/缓存（`data_manifest.csv/json`、`data_overlap_and_cache_audit.json`）**：orig60 60 + hist200 200 + cross80 80 =340；文件SHA/BGR SHA/source_group跨集合交集均0；可监督labeled336（edited124/unedited212；CORD4无真值仅观察，primary76）；有效GT mask124/124；TruFor/PIM缓存340/340、meta image SHA match340/340、按实际输入字节重算key全部命中；eval30 14 resized/16 unchanged；未读取新260/2000；无缺失/无省略重跑。
- **证据定义（`evidence_definitions.md`）**：TruFor官方输出 anomaly map/图级det score/conf reliability map（conf经官方`criterion_conf.py` MSE到边界带TCP；高conf=更可信局部预测，不是P(tampered)）；项目自设 map≥0.5连通域候选、mean/peak/reliability_mean/rank_score=mean*sqrt(area)、top3、IoU≥0.20合并、bbox IoU≥0.1 loc_hit、strong 0.75/0.60；PIM仅map无图级/无可靠性，strong 0.90经验；空间阈值IoU≥0.20/containment≥0.80/partial≥0.20（§14.175–177复用）；全部未校准/禁止概率化。
- **TruFor结果（`trufor_image_metrics.csv`、`trufor_candidate_metrics.csv`、`trufor_response_reliability_matrix.csv`、`trufor_threshold_sweep.csv`、`trufor_image_band_summary.csv`）**：8878 raw comps（edited3111/hits100）；score bands [0.9,1)45/47 edited、top1hit42/45、maskIoU.719，但[0.2,0.4)仍有15/24 hit；response≥0.75 edited hit76/119=63.9% vs 0.5–0.75 24/2992=0.8%；reliability非单调（edited rel<0.6 hit51/1065=4.79% vs ≥0.6 49/2046=2.39%，Spearman rel vs maskIoU −0.200）；top1 rank≠highest mean 101/329；formal joint.75/.60 combined336 TP57/FP25/FN67/TN187 P.695/R.460/F1.553/FPR.118/loc.524；image score≥.5 F1.655/FPR.113/loc.677；joint .80/.40 F1.611/FPR.156；joint .75/.40 F1.624/FPR.278；保守 .90/.80 P.963/FPR.0047/R.210；product不优于joint。
- **PIM/双专家/路由（`pim_*`、`dual_expert_*`、`pim_routing_analysis.csv`）**：PIM编辑hit83/124、TruFor91/124、共同70、union104、both miss20/124；PIM独立新增13、TruFor-only21；编辑band hit：0.7–0.8 17/38=44.7%、0.8–0.9 24/40=60%、0.9–0.95 19/30=63.3%、≥.95 16/16；PIM强0.90 TP45/FP26/FN79/TN186 P.634/R.363/F1.462/FPR.123；0.70/0.75 F1.595/.594但FPR.495/.420；未编辑PIM强假26样本；双专家同区+至少一强F1.612/FPR.132略优于TruFor strong .553/.118；双非强同区FPR.486/F1.418；overlap pair both hit38.8% vs containment.56%/partial7.0%；未编辑both high响应9例；当前primary136 PIM called9/136（6.6%）含0 new hit，未调用new hit10、PIM新hit总13；only_no_strong理论calls254/336(75.6%)保留8/13新增、覆盖79.8%；TruFor高响应低可靠calls39.0%保留4/13；PIM无可靠性，不可虚构。
- **MLLM贡献（`mllm_evidence_adoption.csv`、`mllm_contribution_summary.json`、`simple_algorithm_baselines.csv`、`statistical_ci_summary.json`）**：primary136（A1Fix60+B1 primary76）local正确72/136=52.9%（95%CI44.6–61.1%）、overall94/136=69.1%、Uncertain26、correct_tampered_adoption20/136=14.7%、unedited FP5/72=6.9%；A1Fix60 local36/60、overall51/60、primary types A8/C21/D5/H14/B3/E2/F1/G1/J1/K1/N2/unclassified1；B1 primary76 local36/76、overall43/76、C26/B11/unclassified10/H5/A6/K8/G5/J1/I1/E3；primary合并 A14/B14/C47/D5/E5/F1/G6/H19/I1/J2/K9/N2/unclassified11；flags A20/B21/C47/D5/E5/F1/G6/H20/I1/J3/K24/N2。阈值依赖：strong存在30 local Tampered17/30=56.7% vs 无strong11/106=10.4%；strong hit正确采纳13/18=72.2%（错误拒5/18=27.8%）；strong offGT正确拒5/12、错误接受4/12；非强hit正确采纳6/21=28.6%、非强未hit错误接受5/85；文本未达强后Uncertain/Not 65/73=89.0%；无强正确6例（67476/024/016/46335/26d2/779d）。net vs fixed rules current136 label-only −25/−17/−8/−18/−7/−5（vs score.5/ Tstrong/Pstrong/OR/AND/dual any）及各−23/−13/−8/−11/−10；label+loc vs dual any +3，其余负；MLLM正贡献=非强综合6例+正确否决C47 vs D5，负贡献=拒强/误升/弃权/引用错（B21/G6/J3/I1）。
- **案例/工作台/测试**：`cases_14195.json`、`CASE_REVIEW_14195.md`、35案例280资产（含required d079/118750/55762/67476/024/016/081edited/b2ca/7f161/a723/9680/836/0824/51724auth/Glide/081orig/21781/41624/bb29/1002 + 代表）；`figures/`13张（palette蓝/橙/青/黄，sequential blue，无彩虹/无双轴）；`workbench_14195.html`+`workbench_14195_assets/`（data JS+cases资产）+`workbench_14195.zip`（SHA-256 `1ccffa66d853cfbf06fe2136b7c119ca25307665f95897925b1dabb97eeb68c1`）；静态/动态资源missing=0；JS通过`node --check`；`pytest tests/test_expert_evidence_14195.py -q` 7 passed。
- **12问简答**：①340唯一图/可监督336(124编辑212未编辑)/有效mask124/缓存340完整；②区域响应+空间/面积主导定位，score富信息但非局部，reliability单独非单调且与maskIoU弱负相关；③0.75/0.60是保守高精度门（FP108→25）但拒大量非强真命中；更均衡.80/.40 F1.611/FPR.156或.75/.40 F1.624/FPR.278，保守.90/.80 P.963；不建议仅按F1改阈值；④PIM0.90保守高精度合理，但0.70–0.90有价值（hit44.7–63.3%），降阈FP大增；⑤高响应低rel可正确因conf是边界TCP定位可靠性非P(tampered)/受尺度边界；高响应高rel误报因水印/生成伪影/自然边缘/语义不匹配；⑥互补有限（P新增13/124、both miss20/124），同区overlap较特异但非独立，同区+强F1.612仅适度优，双非强同区FPR.486不可作规则；⑦适PIM：TruFor非强/低rel/未定位且潜在hit，当前Agent只调6.6%漏10个new hit；强且精确onGT/双miss可停，历史缓存≠必改判；⑧无强correct6例+081edited非强正例，靠视觉/内容/空间融合；⑨C47/D5正确/错误否决，B21/A20；vs规则net负；⑩瓶颈：MLLM采纳/视觉解释≈专家域定位>阈值/融合/投递>验证语义；⑪保留强档不硬改阈值，探索分级/软融合与提示/SFT，空间融合仅辅助；⑫三项最高优先：MLLM证据采纳+具体反证校准(SFT/提示)，专家分级/软融合+候选投递修正(含815/I、PIM无可靠性、0.7-0.9分级)，验证审计补洞(未测负向/虚构预算限制/实际调用vs离线)。完整报告 `sft_data/expert_evidence_calibration_14195_20261224/REPORT_14195.md`。
- **停止点**：只读离线分析+报告/工作台/测试/文档完成，未改运行时代码/未重跑MLLM或专家/未SFT/未合并main；提交并推送当前分支、核对远端HEAD后停下等待复核。

### §14.196 正式工程基线合并与后续鉴伪策略优化准备（2026-12-24，main 合并/基线冻结）

- **目标与边界**：整理并合并 `codex/deep-a1-validation-fix` 中已验证的工程正确性修复及 §14.194/§14.195 离线分析资产，冻结后续实验使用的正式 main 基线。仅工程收尾/资产归档/问题清单更新/基线冻结；未调整快判或深判鉴伪策略、阈值、专家配置、系统提示策略，未重跑 GPU 评测、未 SFT、未接入新专家。
- **Git 版本**：
  - 合并前 main：`fbe1c65b`（§14.187 文档基线；main 在本轮期间无独立修改；`merge-base=fbe1c65b`）。
  - 纳入分支：`codex/deep-a1-validation-fix`，合并前 HEAD `8abc1d954955ea17de023f789d5c7c87c7ad9bd8`；最后实际修改运行时代码的提交 `7fc5e05b`（§14.191 hotfix2）。
  - 合并方式：非快进合并，保留全部分支历史；合并提交 `71f71ee36af5d21427757c5867a3161dae80113f`（父 `fbe1c65b` + `8abc1d95`），提交信息 `merge(plan-14.196): integrate validated investigation state and finalization fixes with expert evidence analysis`；未 squash、未强推、未删除分支、未建 PR。
  - 最终文档/基线提交：合并后 main 上的独立 docs 提交（含本计划、KNOWN_ISSUES、CONTROLLER_AUDIT、BASELINE_14196、操作日志、§14.195 补充口径、紧凑验证摘要），并打 annotated tag `baseline-14.196` 指向该最终提交；运行时代码以 `71f71ee3`（等效 `7fc5e05b`）为准。
- **纳入范围（基于代码/提交/报告核对，非标题）**：
  - §14.188 统一调查态：`state_machine/investigation_state.py`（InvestigationTracker）、`investigation_audit.py`、`controller.py`、`synthesis_report.py`、`abstention_reasons.py`、`utils/coverage.py` 等运行期接入；区分成功测量/失败/重复/未执行/不可用/预算受限；Measured/Unmeasured/Unavailable 与 Uncertain 分离；状态快照与冻结一致；离线回放校验旧/新测量与归因 0 差异，并修复旧状态注记 394 处矛盾。
  - §14.189+ 客观事实验证与统一结案：`validation_pipeline.py`、`controller.py` 覆盖正常裁决、LAST CHECK 重交、证据纠正、forced conclusion、extra final-only、emergency 等；客观校验独立于 LAST CHECK 开关与去重；检查测量/工具/归属/候选/标签/局部-总体一致性；预算合并反馈与单次 extra final-only；不静默改标签；失败保留原始输出并记录状态。
  - 纠正采纳与报告原文保护：候选须通过协议/格式/标签/事实校验方可采纳，无效纠正不覆盖先前有效裁决；原始 report/reason/verdict 保留，无前缀静默添加、无工具状态改写；独立 synthesis 不改判决。
  - §14.191+hotfix2 数值归属与引用：`utils/evidence_ledger.py`、`controller.py` 区分实测值与阈值、图级分数/区域响应/可靠性/面积、TruFor/PIM 与不同候选区域、bbox/ID/阈值/实测值；hotfix2 保持实测概率不被误判为阈值角色；复杂自然语言边界不扩大修改范围。
  - §2.5 失败/统计修复：`state_machine/final_status.py`（`final_status_14191/1`）与 `utils/eval_metrics.py`（`dual_metrics_14191/1`，仅离线统计工具，运行期未导入）；raw/valid 同分母，明确区分正常有效裁决、主动 Uncertain、未决、工具/格式/引用/标签失败、预算耗尽、超时/推理失败、强制结案/额外纠正；失败不排除出分母。
  - §14.194/§14.195 全部离线研究资产、脚本、测试、报告/案例/阈值扫描/统计/工作台按原提交保留。
- **排除范围**：§14.190（`f6fabbe2`，非本分支祖先）未采纳提示词/调查实验；历史独立调查/正式裁决阶段实验重构；强制 PIM 或最低专家调用；其他未过完整回归的首调/停止策略；新局部强候选阈值、证据采纳规则、专家融合、视觉反证要求；Thinking、LoRA、SFT 权重。核对确认 `mllm/message_builder.py`、`mllm/legacy_fast_policy.py`、`config.py`、`candidate_policy.py`、`evidence_tokenizer.py`、`spatial_relations.py`、`experts/*.py`、`main.py` 与 main 完全一致，无策略污染。
- **相对原 main 的运行时代码差异**：仅 `state_machine/{abstention_reasons,controller,final_status,investigation_audit,investigation_state,synthesis_report,validation_pipeline}.py` 与 `utils/{coverage,eval_metrics,evidence_ledger}.py`；其中 `eval_metrics.py` 仅离线。运行时树 `git diff 7fc5e05b..8abc1d95 -- state_machine utils mllm experts config.py main.py` 为空，合并提交运行时树与分支树一致。
- **对快判/深判的影响范围**：
  - 快判：无提示文本/阈值/策略改动；共享 `_state_note` 的测量状态显式纠错（Measured/Unmeasured/Unavailable/权限/预算）；正式裁决常开客观事实校验（`controller.py:5619`，`entry="fast_formal_verdict"`）；候选管理、报告原文保护、失败状态记录生效。实际 fast 行为影响尚未在真实模型上对照，列入 §14.198 门禁。
  - 深判：纳入完整 InvestigationTracker、全结案路径客观验证、数值归属/引用、最终标签一致、预算/反馈合并、报告原文保护、synthesis 冻结快照与双口径状态；保留 LAST CHECK 语义及模型自主调用/最终裁决权。无新人工证据采纳门槛、无新强制调用条件。
  - 提示词 hash 复核：deep 44,569 字符 SHA-16 `8270f418371e3fea`（user 71 字符 `a5ea475da695c1f0`；synthesis 1,865 字符 `aad42ae1eeb5f3dd`）；fast 27,754 字符 `7d4bfa117fab7a84`（user 66 字符 `fcc1d57126eb6a80`）；轨迹 A1/B1 系统提示与当前构建一致。唯一模型可见文字变化属测量状态事实纠错（`_state_note`），其余为工程协议/校验/报告/统计，无第三类鉴伪策略变化。
- **现有正式实验数据与代码版本**：原 60 图 A0（`fbe1c65b`）与 A1Fix（`9b9f8227` 首跑，离线证明 hotfix2 0 差异）、跨域 80 图 B0（`fbe1c65b`）与 B1（`9b9f8227`+`7fc5e05b` 混合，离线证明其余不受 hotfix2 影响）；当前版本尚无完全一致的 fast 成绩；历史 §14.133/§14.158 fast 仅旧版参考且无局部指标，不得冒充当前基线。完整指标、模型/专家/数据/评测口径见 `docs/BASELINE_14196.md`。
- **§14.194 重要结论/资产**：§14.188–§14.193 全面复盘、历史问题重整理、逐图证据/弃权/PIM/工作台在 `sft_data/` 相关 §14.194 目录、脚本 `scripts/*14194*.py`、报告/JSON/工作台均可追溯；核心结论为工程状态一致性问题多数已修但存在旧兼容/边界，能力瓶颈在证据采纳与专家域定位。
- **§14.195 重要结论/资产**：340 唯一图/336 有效监督样本（编辑124、未编辑212 = 真实129+纯生成83；CORD4观察排除），专家缓存 340/340、mask 124/124；核心结论：图级 TruFor 召回较高但真实图/纯生成误报需分口径；区域响应+空间/面积主导定位，可靠性单独非单调且全原始候选负相关（−0.200）但主要候选正相关（Top1 +0.483、强响应 +0.551、大面积 +0.437），不可用响应×可靠性统一打分；强阈值高精度但误拒非强真命中；PIM 有有限增量，同区双专家非独立；MLLM 存在强证据误否决、中低可靠正确候选未利用、孤立高响应过度升级与虚构工具限制；瓶颈在采纳/视觉解释≈专家定位>阈值。资产位于 `sft_data/expert_evidence_calibration_14195_20261224/`（`REPORT_14195.md` 含 §十二补充口径、`CASE_REVIEW_14195.md`、`cases_14195.json`、`data_manifest.*`、`trufor_*`、`pim_*`、`dual_expert_*`、`mllm_*`、`domain_summary.csv`、`threshold_generalization.json`、`statistical_ci_summary.json`、`simple_algorithm_baselines.csv`、`pim_routing_analysis.csv`、`figures/`13 PNG、`workbench_14195.html`+assets+zip SHA `1ccffa66d853cfbf06fe2136b7c119ca25307665f95897925b1dabb97eeb68c1`），脚本 `scripts/*14195*.py`，测试 `tests/test_expert_evidence_14195.py`；所有分析为离线，与 136 条当前主 Agent 检测成绩分开。
- **验证记录**：
  - 运行时代码/提示/prompt diff 审计通过；无 §14.190/未采纳策略污染。
  - 专项 pytest（统一调查态、验证管线、证据账本、终态指标、预算、原图上下文、证据检查、controller、§14.195）158 passed；合并前全量 `pytest -q` 2193 passed, 6 skipped, 2 warnings（90.60s）；合并后 main 全量 2193 passed, 6 skipped, 2 warnings（88.36s）。
  - 离线回放（只读，输出至 `sft_data/baseline_14196_20261224/`）：unified 状态 556 sessions，旧/新 Measured/Failed/归因/总体与局部主判定均 0 差异，证据保留 556/556，多专家 489/489 保留，tracker 增补 17/重复 17，tool_status mismatch 0，旧注记矛盾 394；validation 扩展 1340 sessions/3042 rounds，新检出 6 sessions/8 rounds 全为真实事实矛盾，核心 556/1382 新检出 2 真矛盾，correction 57 例，errors 0（deep 2808/fast 234 rounds）。未改历史 records/traces/GT/专家测量值。
  - §14.195 补充口径复算全部一致（TruFor 图级/强候选、分口径相关性、面积中位数13px/2424极小候选、真实/纯生成误报、≥0.8 54/59）；见 REPORT §十二。
  - 合并后运行时树核对一致，合并后全量 pytest 通过；远端 main 与 `baseline-14.196` 引用回读一致（记录见日志）。
- **当前基线局限**：60/80 为反复使用的开发/历史基准，跨域80局部召回低；A1/B1 含混合版本注记；fast 当前版本无实测；历史路径匿名化旧问题；复杂自然语言数值归属/引用边界、客观验证与 LAST CHECK 职责重叠、旧兼容分支等仍保留（KNOWN_ISSUES §BC）；§14.195 相关性非因果、专家规则不可直接上线。
- **下一阶段计划（仅登记，不执行）**：按下列 §14.197–§14.200 开展；从 `baseline-14.196` 新开分支，先 §14.197 证据使用优化，再 §14.198 原60/跨域80配对回归，确认后 §14.199 260图与版本确定、§14.200 约2000图正式评测；SFT 暂缓、不接入新专家，任何阈值/融合/提示调整须独立留出验证。

### §14.197 快判与深判的局部专家证据使用方式优化（仅登记，未执行）

- 明确 TruFor 图级分数的检测职责、异常区域响应的定位职责、可靠性的证据质量职责，区分图级证据/区域响应/视觉观察，不直接固化图级规则为运行时标签。
- 优化强专家证据与视觉观察的权衡；改善高可靠高响应真命中被视觉直觉否决、强候选阈值被误解为必要条件、中低可靠正确候选未被利用。
- 改善中等图级分数/异常区域对真实图误报的校准，谨慎处理自然结构/纹理/水印/印刷解释；改善 PIM 自主复核价值与双专家同区证据理解，同时避免同区过度采纳。
- 保留 MLLM 自主调用与最终决策权限；优先以替换已有冲突/含糊提示方式开展，避免新增大量控制器规则；任何改动须通过配对实验/独立验证，不在控制器硬编码新阈值或融合公式。

### §14.198 原60图与跨域80图回归（仅登记，未执行）

- 快判与深判分别与 §14.196 正式基线（`baseline-14.196`）对照，使用相同输入/缓存/环境。
- 重点核对真实图片误报、总体真假、局部检出、局部误报、弃权、定位（bbox/mask IoU、loc_hit）及推理成本/轮次/专家调用；fast 需补齐当前基线真实重跑以量化 §14.188/§14.189 工程改动的实际影响。
- 根据配对结果与风险决定是否采用新策略；未通过不合并。

### §14.199 260图综合评测及版本确定（仅登记，未执行）

- 核对新数据集与已有训练/开发/评测样本的隔离（含 2000 图准备数据集、Korus/RAISE-1k 等来源，不混用泄露）。
- 综合评价正式系统、固定专家及独立专家表现，明确各自标签口径与适用域。
- 整理与老师沟通所需的对照结果，确定后续版本与是否进入正式约2000图评测。

### §14.200 约2000图正式综合评测（仅登记，未执行）

- 按已确定的400/600/1000分配方案准备，覆盖经典公开基准、常规场景与跨域泛化。
- 覆盖真实图、完全生成图、真实底图局部篡改、生成底图局部篡改等类型；结合不同年代、内容与编辑方式。
- 纳入具备公开论文成绩的数据集，条件允许时与其他可解释 MLLM 图像鉴伪方法横向比较。
- 正式评测前冻结方法与参数；失败/弃权口径沿用 §14.196 双口径，不排除失败、不改分母。

### §14.199.2a 公共控制器客观校验修复结果（2026-12-25，分支 `codex/controller-objective-validation-fix`，从 `baseline-14.196`/`e2ee3d4f` 新建，未合并 main）

- **范围**：仅修复公共控制器客观事实校验/引用/测量状态/certainty/失败状态传播；未集成 §14.197 快判、未改提示词整体/专家/阈值/策略/预算/图像/评测 GT 与分母，未运行 MLLM/专家/GPU。
- **实现**：`utils/evidence_ledger.py`（描述性不等式、阈值作用域、多候选/字段归属、实测优先、反馈精简）；`state_machine/validation_pipeline.py`（工具价值判断 vs 预算/耗尽、未调用工具负向声明、local 未检测 vs 未测量、primary_evidence source(E-id) 规范化+审计、certainty objective 校验）；`state_machine/controller.py`（同区字段/否定窗口、certainty raw 保留、fast/deep 统一 validation payload/失败字段/fallback 传播）；`utils/eval_metrics.py`（fast local N/A）；新增专项 31 tests；更新 2 个旧 certainty 断言并说明原因。
- **测试/回放**：全量 CPU-only `2255 passed, 6 skipped`；560 回放（verdict层）**pass→pass 515、fail→pass 9、fail→fail 8、pass→fail 28、无法完整复现 0**；17 失败 A0 3/A1 6/B0 0/B1 8 复现一致；fail→pass A0 0/A1 3/B0 0/B1 6；pass→fail 28 = 6 certainty旧漏洞 + 22 未调用工具负向声明漏检（均复核非新误拒，需模型纠正/后续真实回归）；原9 fast失败投影全部 system_execution_failure；fast local 280/280 N/A；F17-05/06/08/10/11/12/14/16/17 last candidate pass，F17-01/02/03/04/07/09/13/15 仍拒（真实错误/未解决语义）；F17-03 真实错归属、F17-15 真实未测矛盾保留。
- **产物**：`sft_data/controller_objective_fix_14199_2a_20261225/`（REPORT_14199_2A.md、repair_mapping.csv、failure17_before_after.*、failure17_cases/、replay560_*、new_rejections_review.md、certainty_review.csv、fast_status_audit.csv、regression_tests/、review/ + ZIP/SHA）；根 `CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md`（审计分支 `codex/trufor-evidence-adoption` @ `91e30ea1` 状态补记）。
- **剩余边界**：离线 verdict-layer 回放非完整 controller/模型重跑；22 新漏检需模型重述；F17-04/07/11/13/15 需人工/模型重跑；P1-1 格式重试、提示整体整理、A1fast+B0deep profile 迁移、LAST CHECK 全量整理、legacy 清理留 **§14.199.2b**（模式化迁移快判/保留深判）与 **§14.199.2c**（格式重试/提示协议）；**§14.199.3** 关键案例真实验证/必要完整140验证/合并冻结；保留 §14.200 新260、§14.201 约2000、§14.202 外部横向、§14.203 消融汇报、§14.204 SFT决策。本轮停止在 §14.199.2a，等待复核。

### §14.199.2a 补修（2026-12-25，基于 `c896c724`，仅客观校验与统计；未改策略/提示词/未运行模型/未合并 main）

- **依据与范围**：用户 2026-12-25 补修要求；仍只修改 `utils/evidence_ledger.py`、`state_machine/validation_pipeline.py`、`tests/test_controller_objective_fix_14199_2a.py`（及离线分析/产物/文档）；不改鉴伪策略、专家阈值、提示词，不重新运行 MLLM/专家，不合并 main，不开展 §14.199.2b。
- **未调用专家阴性结果上下文**：`_tool_claim_finding` 按分句边界、条件义（如果/若/…时）、缺证据原因（未返回证据因为未调用）及显式规则复述（先写尚未测量/未被调用 + 根据规则/系统提示 + 后缀不能否定 TruFor）豁免；前句真实状态/不能确认不豁免后句独立虚假测量。正反例覆盖 PIM 原 5 允许/4 拒绝句及 TruFor/PROBE 同类；同一句自相矛盾保留拒绝并标人工。
- **跨专家指代与字段归属**：F17-09 “其响应 0.587”回指 PIM c4 通过（显式错误仍拒，等值真歧义记 candidate audit）；F17-07 可靠性 `<0.2` 不再误作规则阈值，`面积分数` 正确映射 `area_fraction`，反馈包含字段/候选/实际值（c1=.002334/c2=.000565/c3=.00026）；“强支持(>0.8)”规则语境避免误拒。
- **统计/审核**：归档 V1 到 `replay_versions/V1_c896c724/`；`replay560_summary.json` 全部由逐会话 CSV 生成并断言 total/arm/category/subset 一致性；`new_rejections_review.csv` 的 `false_reject` 实际填写（False/True/uncertain）+ `manual_review_needed`；`original28_review.csv` 复核原 28 条；新增 `released_false_rejections.*`（6 条条件规则复述放行）、`three_version_comparison.*`、`a1_fast_b0_deep_summary.json`；修正报告正文 514/CSV 515 不一致并将归档 V1 报告加勘误说明。
- **V0/V1/V2 回放（verdict层，非正式重跑）**：
  - V0（§14.196 原始 main）：543 pass / 17 fail（A0 137/3，A1 134/6，B0 140/0，B1 132/8）。
  - V1（`c896c724`）：524 pass / 36 fail（pass→pass 515/fail→pass 9/fail→fail 8/pass→fail 28）。
  - V2（本次补修）：532 pass / 28 fail（pass→pass 521/fail→pass 11/fail→fail 6/pass→fail 22）。按 arm：A0 137/3；A1 138/2；B0 135/5；B1 122/18。
  - 原 17 失败：last candidate pass 11（F17-05/06/08/09/10/11/12/13/14/16/17），仍拒 6（F17-01/02/03/04/07/15）；F17-09 为跨专家回指误拒消除，F17-13 为协议+规则复述误拒消除，F17-07 仍拒因真实面积分数错误，F17-04 仍拒因 c2=.898512 不满足 >0.9（需人工确认边界）。
  - 原 28 条新增拒绝复核：6 certainty schema 违规（仍拒）；22 未调用 PIM 阴性声明中 15 条真实事实错误（仍拒）、6 条条件规则复述（V2 放行，false_reject=True）、1 条语义歧义（保留拒绝，false_reject=uncertain，manual_review=True）、0 条缺证据说明；V2 当前 pass→fail 22 = 6 certainty +15 真实错误 +1 语义歧义；V1→V2 共 8 会话变化，无新增 pass→fail 误拒。
  - 合理表达误拒：消除 V1 6 条规则复述误拒 + F17-09/F17-13；未发现真实错误被错误放行；所有离线结论不代表模型重跑成绩。
- **A1 快判 / B0 深判单独汇总**：A1 V2 138/2（4 fail→pass=F17-05/06/08/09；2 仍拒=F17-04 边界人工、F17-07 真实 area 错误；pass→fail 0）；B0 V2 135/5（5 pass→fail=3 certainty+2 未调用 PIM 真实错误，无 fail→pass，无误拒）。工程上已具备继续集成前条件，但须保留 F17-04/语义歧义人工复核并由后续真实回归确认模型纠正；本轮不集成。
- **测试与产物**：专项 `tests/test_controller_objective_fix_14199_2a.py` 39 passed；全量 CPU-only `2271 passed, 6 skipped`（`regression_tests/full_pytest.log`）；产出补修回放、三版本对比、原28复核、审核工作台 45 卡（17 F17 + 22 当前 pass→fail + 6 V1 误拒已放行；manual=4，false_reject=14）及 ZIP/SHA；`CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md` 因根目录布局测试移至 `docs/development/`。
- **停止点**：仅完成 §14.199.2a 补修并提交/推送当前分支；未改提示词/策略/阈值、未重新运行模型、未合并 main、未 PR、未开展 §14.199.2b/§14.199.3；等待用户复核后再决定后续。

### §14.199.2b A1 快判策略集成 / B0 深判保持与语言校验补修（2026-12-25，基于 `e65f07a6`）

- **目标**：保留 §14.199.2a 全部公共工程修复；快判（fast，A1）采用 §14.197/§14.198 实际 A1 策略与提示/证据表达；深判（deep，B0）保持 §14.196 正式 main（`e2ee3d4f`）B0 策略与提示/证据表达；共享专家池/证据计算/候选生成/Tracker/客观校验/失败状态记录。
- **步骤**：
  1. 语言校验补修：修正 `validation_pipeline` 条件词“当前”误识别、补“即使”等假设表达、补缺证据因果表达、同一句多专家声明按 occurrence 迭代避免前条件句掩盖后独立错误；补正反例测试并复用 560 历史会话离线回放。
  2. 只读审计 `codex/trufor-evidence-adoption`（§14.197/§14.198）与 baseline `e2ee3d4f` 在 evidence_semantics/legacy_fast_policy/message_builder/candidate_policy/controller/evidence_tokenizer 的差异；整理“快判专属 / 深判专属 / 共享但需按 mode 选择 / 不迁入”迁移清单。
  3. 集中式 mode 配置/profile 集成：按 request_mode 选择 fast A1 或 deep B0 的提示词、证据解释、工具返回提示、synthesis/结案输入；保留模型自主调用和既有 FIRST LOOK/LAST CHECK/预算/阈值。
  4. 构建 140 图/560 会话同前缀消息重建与 prompt/token/hash 离线对照，验证 A1 与历史 A1 一致、B0 与历史 B0 一致、公共校验生效、同进程交替 fast/deep 无污染；修复非预期差异，记录预期工程差异。
  5. 专项+全量 pytest，更新 plan/KNOWN_ISSUES/CONTROLLER_AUDIT/claude_operation_log，原子提交并推送当前分支。
- **约束**：本轮不重新运行 MLLM/专家/GPU，不开展 §14.199.2c，不合并 main，不改阈値/权重/预算/DEFAULT FIRST LOOK/LAST CHECK 配置，不修改历史评测数据/轨迹/缓存。

#### §14.199.2b 实施与验证结果（2026-12-25）

- **代码集成**：`mllm/evidence_semantics.py`（A1 fast 语义常量）；`mllm/legacy_fast_policy.py`（§14.197 fast prompt 恢复）；`mllm/message_builder.py`（fast 提示块/尾规则/共享语义仅 fast 追加；deep B0 原文与 synthesis 保持）；`state_machine/evidence_tokenizer.py`（fast 新 TruFor/PIM/候选/artifact 文案与键序；deep 保持 B0）；`state_machine/candidate_policy.py`（`_FAST` 文案，旧常量留给 deep）；`state_machine/controller.py`（fast `_state_line`/`_fast_local_evidence_note`/fast candidate hint；deep local note/LAST CHECK/state note/synthesis 保持 B0）；`state_machine/validation_pipeline.py` 语言边界补修（`当前`/`即使`/因果/多 occurrence）。
- **迁移清单**：`sft_data/controller_mode_integration_14199_2b_20261225/migration_inventory.csv/md`，明确 fast 专属/deep 专属/共享/不迁入的 B1 deep 改动；集中模式选择在 prompt/tokenizer/controller 少量入口，未复制整套控制器，未改专家池/阈值/预算/FIRST LOOK/LAST CHECK 默认。
- **离线对照（140图/560会话）**：A1 fast system 140/140（`bbe0e3e86fce3431`, 33167 chars）、initial 140/140、token 241/241、state 241/241、local hint 101/101 与 §14.198 A1 精确一致；B0 deep system 140/140（`8270f418371e3fea`, 44569 chars）、initial 140/140、token 282/282、state 282/282、deep hint 146/146、synthesis system/context 140/140 与 §14.196 B0 精确一致。A0/B1 对照差异为预期旧 fast/new deep 差异（A0 reading/candidate note 131 token 差异等；B1 reading/candidate note 150、artifact 138、synthesis system 0/132 匹配 B0、context 132/132）。
- **隔离性**：同进程交替 280 token/280 prompt 次无污染（token 输出稳定 280/280、输入修改 0、fast/deep 输出差异 280/280、state line 交替稳定）；`mode_isolation_checks.json` 与 `tests/test_mode_integration_14199_2b.py` 6 tests 覆盖。
- **语言补修/回放**：指定 2 allow + 3 deny 全通过；TruFor/PROBE 同类与多专家同句测试通过；560 回放仍 **521/11/6/22**（A0 137/3、A1 138/2、B0 135/5、B1 122/18），一致性全 true；17 失败 last candidate pass 11/仍拒 6。
- **闭案反馈/遗留**：反馈盘点 `feedback_inventory.json`；§14.199.2a 预期校验码差异 A1 16 candidates/10 sessions、B0 21/14（全四臂 107 candidates，`validation_feedback_expected_diff.csv`）；LAST CHECK/结案反馈路径未因 §14.197 迁移改变，B1 改写未迁入。遗留：无真实模型回归、F17-04/语义歧义人工、B0 旧提示长文本与 `evidence_semantics` 文本“shared by fast and deep”仅 fast 注入的文档差异、A1/A0 格式重试协议冲突留 §14.199.2c。
- **测试**：专项 `test_controller_objective_fix_14199_2a.py` 40 passed、`test_mode_integration_14199_2b.py` 6 passed、目标集合 149 passed；全量 CPU-only **2278 passed, 6 skipped**（`regression_tests/full_pytest.log` / `full_pytest_summary.txt`）。
- **结论**：满足进入 §14.199.2c 的离线工程前提；本轮不开展 §14.199.2c、不合并 main、不重跑模型；后续 §14.199.3 真实回归/冻结。

### §14.199.2c 输出协议统一、提示词与控制器整理（2026-12-25，基于 `c6ea971f`）

- **目标**：保持 A1 快判、B0 深判策略与 §14.199.2a 客观校验/失败状态修复；统一普通调用、正常裁决、可继续调查 LAST CHECK、仅纠正客观错误重写、强制结案/extra final-only 五类输出协议；清理重复/冲突/失效提示与控制器逻辑；保留必要格式检查和既有预算/final-only/模型自主调用/LAST CHECK/禁止静默改写设计；不做新鉴伪策略/阈值/权重/推理配置变化，不运行模型，不合并 main，不开展 §14.199.3。
- **步骤**：
  1. 协议审计：核对 system prompt（fast/deep）、initial task、tool return/state hint、LAST CHECK、纠正反馈、Parser、MLLM client（含格式重试/记录）对 planning/reasoning、动作、closing、verdict JSON 的要求；形成修改前后协议表。
  2. 协议代码统一：集中协议判定与提示生成（尽量单源），修正 fast “output ONLY verdict”与 normal planning/reasoning 冲突、普通/纠正/强制/extra final-only 格式一致性、closing 生成/解析/用途一致性；保留并加强格式检查（不全面放宽 Parser）。
  3. 提示词清理：按职责整理 message_builder/legacy_fast_policy/evidence_semantics/controller/candidate_policy/evidence_tokenizer/parser/client 纠正提示；删除重复/失效规则，修正“shared by fast and deep”等不实措辞；保留 A1 证据采纳/自主停止与 B0 双项/局部/候选/PIM/综合报告语义；记录 prompt hash 与字符/token 差异及预期收益。
  4. 控制器逻辑整理：审计 objective vs LAST CHECK 重复、coverage/closing/candidate_exclusion 重复/矛盾反馈、纠正提示动作与权限一致、measured_sources/failed_sources 兼容维护、旧 `_local_closing_gap`/`_normalize_measured_tool_status`/legacy fallback、client 格式重试与 controller turn 记录；删除确认失效代码/合并重复实现，行为敏感项只记录暂缓。
  5. 历史离线验证：复用 §14.198 560 会话/1173 候选/原始模型调用与格式重试记录，对照 §14.199.2b：逐类回放协议有效/格式失败/裸 verdict/裸 call/closing 缺失/非法工具；分类 A1 格式重试原因；验证合法不误拒/非法不放行；复用 17 失败与 560 客观回放；保留 A1/B0 隔离并更新预期 hash 差异；新增交替构建/协议回归测试；统计提示/纠正反馈字符与 token 变化（区分离线结果与预期收益）。
  6. 交付与收尾：专项+全量 pytest，输出 `REPORT_14199_2C.md`、协议对照表、规则清单、历史问题状态、测试/回放产物；更新 plan/CONTROLLER_AUDIT/KNOWN_ISSUES/claude_operation_log，分阶段提交并推送当前分支。
- **边界**：不引入新鉴伪策略，不改专家阈值/模型权重/推理配置/预算边界/final-only，不重新运行模型，不开展 SFT，不合并 main；完成后停下等待审核再进入 §14.199.3。

#### §14.199.2c 实施与验证结果（2026-12-25）

- **提交**：`186539bc`（统一协议/提示/控制器代码+测试）；`139f6851`（离线回放/隔离/成本/报告产物，`sft_data/controller_protocol_cleanup_14199_2c_20261225/`）；本 docs 更新另行提交。完整报告见 `sft_data/controller_protocol_cleanup_14199_2c_20261225/REPORT_14199_2C.md`。
- **协议实现**：新增 `mllm/output_protocol.py` 单源（fast/deep schema、normal review contract、closing 各 stage contract、`format_error_correction_cn`）；Parser final 收紧为 `<reasoning>`+完整 `<verdict>`、拒绝裸 verdict/裸 call/仅 planning+verdict；`repair_structural_output` 按 request_mode 做 fast/deep schema 校验；client/controller 共用格式纠正；LAST CHECK/objective/强制结案/extra final-only 统一追加权限匹配的协议 footer（合并反馈只加一次）；certainty 重写 `status_rewrite_pending=True` 使下一轮 final；删除 `_normalize_measured_tool_status`、`TOOL_ACTIONS`、未用 `SYSTEM_PROMPT` 导入、`legacy_lenient_normal`、`legacy_fast_policy` 死常量。
- **提示词清理**：修正 fast “只回答/仅 verdict” vs normal parser 冲突与 fast certainty 残留；fast initial task 58→196 chars 要求 wrapper 同时保留总体结论+一句依据；PIM registry/provides/model_note 统一 map-only 无 score/confidence/reliability；`primary_evidence` schema 明确 `evidence_id or source(E-id) or measured expert/call id`；rule7 限定 whole↔local 互证、允许同区 TruFor/PIM 局部支持，coverage helper 去重并对同句显式否定放行；`evidence_semantics.py` 标签改 fast mode A1；保留 A1/B0 策略与 synthesis prompt（hash `aad42ae1eeb5f3dd` 不变）。
- **协议回放**：560 会话/2750 model_call attempts（A0 793/A1 686/B0 634/B1 637）历史 valid 2251 全部仍 valid（valid→invalid 0），历史 invalid 499 全部仍 invalid（invalid→valid 0）；1173 历史候选裁决 valid 1173/1173、schema complete 1173/1173。缺失闭合标签历史 28 条（B0 14/B1 12/A0 2）全部与 repetition_degenerate/truncated 共现、新 parser 均拒（干净仅缺 closing 0 条）；非法工具调用历史 0；受控 closing-missing 10 例验证快判 schema-aware 修复与深判拒绝；legacy `<call_x>` 无闭合标签容忍保留为剩余项。
- **A1 格式重试归因**：A1 195 次 invalid 全为 attempt=0（121/140 会话）：193 完整裸 verdict + 2 裸 `<call_trufor>`；裸 verdict 来自 fast 提示/初始任务与 normal parser 协议冲突，2 裸 call 均出现在旧“快判 Real 复核”只输出一个 `<call_x>` 提示后。A0 278（261 裸 verdict/15 裸 call/2 repetition）；B0 14、B1 12 全为 repetition_degenerate/truncated 生成退化。
- **客观校验回放**：当前代码复用 17 失败/560 回放保持 **pass→pass 521 / fail→pass 11 / fail→fail 6 / pass→fail 22**，一致性全 true；17 失败 last candidate pass 11/仍拒 6（F17-01/02/03/04/07/15）；与 §14.199.2b 一致，无新增误拒/错误放行。
- **模式隔离**：新 fast/deep prompt hash `eca8554513fb3487`/`21814714f746a70f`（chars 34191/45721）；A1 token 241/241、state 241/241、hint 101/101 与历史精确一致；B0 token 282/282、state 282/282、hint 146/146、synthesis system/context 140/140 精确一致；deep initial 不变，fast initial 预期变化；A0/B1 既有预期差异保留；同进程 280 交替 prompt/token/initial/protocol/state-line 稳定、token 输入修改 0、fast/deep token 输出不同 280/280。
- **成本**：token 用本地 Qwen3-VL tokenizer 代理且不含 chat template/image；fast system +1024 chars/+246 token、deep +1152/+254、fast initial +138/+64、deep initial 0、证据提示/状态提示 0；各类纠正反馈因明确 wrapper/schema 增加（如 normal generic 108→705 chars），恢复重复文案去重；历史 A1 retry 实际 195 次/输入 1,738,730 tokens/生成 31,079 tokens 作为基线事实，未据此宣称真实提速或准确率提升。
- **测试**：专项 20 模块 355 passed, 1 skipped；全量 CPU-only **2288 passed, 6 skipped, 2 warnings**（65.71s；新增 13 协议测试、删除 3 死 helper 旧测试；旧 final bare/旧 prompt hash/旧 fixture 契约更新已在 REPORT 记录）。
- **剩余/结论**：PCF-01/02/04/05/06/09 已修；PCF-03/08/10 压缩/阈值单源暂缓，PCF-07 tokenizer 模板暂缓；无真实模型/专家/GPU 运行，F17-04/07、22 漏检重述与真实格式重试/准确率验证留 §14.199.3。具备进入 §14.199.3 真实回归的离线前提；严格停止在 §14.199.2c，等待审核，不合并 main。

### §14.199.3 完整140图真实回归与原60/跨域80对照（2026-12-25，基于 `1f6b7e1d`）

- **目标**：保持 §14.199.2c 代码/配置不变，基于 §14.198 原60图+跨域80图共140张完成6组完整真实回归（A0/A1/B0/B1 复用 §14.198 历史结果；A2/B2 使用当前代码各重跑140图，新增280次真实会话），验证控制器工程修复、A1/A2快判与B0/B2深判集成、输出协议统一实际效果，为正式 Base 定版提供依据。
- **固定输入/配置**：复用 §14.198 samples_140.json 的样本、路径、顺序、真值与评测口径；正式有效分母为136（4张CORD单列，保留raw与formal）；fast 用 §14.198 `fast_batch_c6`（shared_batch Transformers c6/max_batch6/500ms/memory-safe/image+preprocess cache/release none），deep 用 vLLM 0.35 HTTP c4/prefix caching/BI on/FLASH_ATTN/seed0/max_model_len65536/gpu_util0.78/max_num_seqs4/max_num_batched_tokens8192/limit_images16/mm_cache4GB；工具 probe/trufor/pim，专家缓存沿用 §14.198 三套只读 cache，不复用 MLLM 输出；模型 Qwen3-VL-8B-Instruct@0c351dd0；synthesis prompt/独立 synthesis 配置沿用当前 §14.199.2c（B0 同口径）；不调整管线/提示/专家策略，不合并 main，不启动260/2000/SFT。
- **分阶段**：
  - Stage 0：核对 A0/A1/B0/B1 历史基线完整性与来源、140 输入哈希/掩码/真值/顺序、专家缓存、运行环境配置与 §14.198 差异、评测脚本口径；冻结新运行清单/配置/可见性。
  - Stage 1：原60图 A2 快判重跑（60会话），与 A0/A1 对照；保存原始结果/阶段统计/提交推送。
  - Stage 2：原60图 B2 深判重跑（60会话），与 B0/B1 对照；保存/统计/提交推送。
  - Stage 3：跨域80图 A2 快判重跑（80会话），与 A0/A1 对照；保存/统计/提交推送。
  - Stage 4：跨域80图 B2 深判重跑（80会话），与 B0/B1 对照；保存/统计/提交推送。
  - Stage 5：完整140图汇总、逐图 CSV/JSON、原60/跨域80/有效136分层、按数据集/领域/真实图/全局生成图/真实底图篡改/生成底图篡改专项、重点问题修复追踪、效率成本、140图 HTML 审核工作台、完整报告与7问回答；更新文档，提交推送，停止等待审核。
- **重点分析**：A0/A1/A2 准确率/Real-Fake/PROBE-TruFor-PIM首调与调用/单专家结案/格式首次通过率/重试/截断/重复/强制结案/证据采纳；B0/B1/B2 总体/局部准确率/Precision-Recall-F1/局部FP/弃权/整体局部同时正确/bbox-mask IoU/定位命中/局部覆盖/首裁前补测/LAST CHECK/退回补测/强证据采纳/PIM自主复核/同区融合/synthesis完成率与一致性；§14.199.1–2c 17失败样本/6 certainty/未调用PIM阴性等实际追踪；推理 token/重试/轮次/专家/单图耗时/墙钟/吞吐/峰值显存与净收益；原始/正式有效口径分开，模型弃权/系统失败/推理失败分开并保留在分母；自然图像/人脸/文档重点分析。
- **边界**：不修改代码/提示/配置/专家阈值/权重/推理配置（仅新增分析/运行脚本与报告/工作台产物），不合并 main，不做 SFT/260/2000，不清理历史/未跟踪数据；遇到 OOM/持续推理失败/输入或配置异常暂停报告，普通格式/校验/弃权/波动如实记录并继续。完成后严格停止在 §14.199.3 等待审核定版。

### §14.199.3 完整140图真实回归结果（2026-12-25，基于 `1f6b7e1d`；完整报告 `sft_data/full_regression_14199_3_20261225/REPORT_14199_3.md`）

- **完成情况**：Stage 0 审计全部通过（`stage0_all_ok=true`：140输入/64掩码哈希、140样本顺序/真值、A0/A1/B0/B1历史140记录/轨迹与prompt hash、三套缓存、模型/vLLM/GPU/运行时配置、§14.198配置等价性）；Stage 1–4 新增 **280 次真实会话**（A2 fast 140：orig60 60 + cross80 80；B2 deep 140）全部完成，0 推理失败/0 OOM/0 输入配置异常，全部批次校验通过；Stage 5 完成完整汇总、逐图 CSV/JSON、140图 HTML 审核工作台（140卡片/1022资源/全部筛选验证通过）与报告。
- **阶段运行**：Stage1 A2 orig60 60/60（批墙钟862.815s，0重试，1系统失败）；Stage2 B2 orig60 60/60（2348.615s，format_retries 6/截断6，1系统失败）；Stage3 A2 cross80 80/80（1606.098s，0重试，2系统失败）；Stage4 B2 cross80 80/80（3171.544s，5重试/截断5，2系统失败）。新跑合计批墙钟 7989.072s；fast 峰值显存约37.9–41.7GB/最大42,220MB，deep GPU mem max 49,092/49,140MB；deep prefix cache 命中/查询约73–79%。全量 CPU-only pytest **2301 passed, 6 skipped, 2 warnings (67.46s)**。
- **正式有效（merged_valid136，raw/formal分开）**：快判 formal A0 98/136(72.06%)、A1 98/136(72.06%)、A2 **93/136(68.38%)**；raw A0 98、A1 102(75.00%)、A2 94(69.12%)。深判 formal B0 94/136(69.12%)、B1 85/136(62.50%)、B2 **91/136(66.91%)**；raw B0 94、B1 89、B2 94(69.12%)。局部（deep）B0 72/136(52.94%) F1 .500、B1 67/136(49.26%) F1 .495、B2 **78/136(57.35%) F1 .563**；B2 loc_hit 25/64、bbox/mask IoU .276/.236 vs B0 20/64、.224/.195；B2 双项同时正确74 vs B0 67；B2 synthesis完成133/136 vs B0 136、B1 128。原60/跨域76分层：A2 53/60 & 40/76 vs A1 52/60 & 46/76 vs A0 52/60 & 46/76；B2 48/60 & 43/76 vs B0 51/60 & 43/76 vs B1 46/60 & 39/76。4张CORD observation单列（均已接受，不进入136分母）。
- **协议/效率**：全140 A1 历史格式无效195（193裸verdict+2裸call；首attempt无效107/140，重试会话121）、A2 **0无效/0重试/140首attempt通过**；A0 278无效（261/15/2重复）。A2 vs A1 输入 token 7,246,441→5,653,001(-22.0%)、生成93,716→81,320(-13.2%)、attempts686→489(-28.7%)、retry输入/输出1,738,730/31,079归零；非重试基座输入+2.64%，有效生成(去重试)+29.8%（统一reasoning+JSON更长）→fast净成本明显下降（耗时120.2→94.9s仅参考）。Deep首attempt均140/140合法；B0 14次/B2 11次repetition_degenerate重试；B2输入11,079,728 vs B0 10,423,498(+6.3%)、生成233,392 vs232,403(+0.4%)、平均耗时140.1 vs132.3s(+5.9%，复用/环境注意)→deep无净成本收益，收益在一致性；final-protocol无效0。PIM fast A0 33/A1 1/A2 0；deep B0 9/B1 10/B2 26（B2全LAST CHECK retest，own_gt_hit8、new_correct3、same_region18、no_change22）。High-TruFor(≥.8)采纳正确 A0 15/17、A1 14/18、A2 11/18；A2 单专家结案正确36/42 vs A1 37/40。
- **控制器/失败追踪**：F17 17/17在A2/B2最终接受、原错误码复发0/17；结果8对/7错/2弃权（5条原错误未复发且正确+3条另有事件但正确+7错+2弃权），0条原错误复发后成功纠正。历史certainty 6条最终全部通过（2条复发并纠正，无残余）；历史未调用PIM阴性16条同缺陷0/16复发（14对/1错/1系统失败）。纠正：A2 12会话尝试/9采纳/3失败，B2 9尝试/6采纳/3失败；无重复纠正循环、无local_downgrade、无静默报告改写（report source=model/verbatim保留100%），final-only新增格式失败0。新增系统失败6条人工复核：**控制器误拒2**（A2 `70706...` AUROC 0.986 已存在于证据token measured_performance.auroc 被误报 fabricated_value；A2 `784c...` 0.055来自probe raw_metric 但共句TruFor被读成归属错误）；**模型输出错误4**（A2 `eb_gen_016...edited` 声称无可用工具；B2 `mnw...ByteDance` 已测TruFor仍称局部未测；B2 `b2ca...` 同型错误+预算耗尽；B2 `815001...` PIM E-id混入TruFor c1 region证据+预算耗尽，边界项）；纯预算失败0。
- **结果/定版建议**：协议统一显著解决fast重试/成本但A2未保留A1跨域性能与High-TruFor采纳（合并formal -5/raw -8；原60 +1、跨域 -6不一致）；B2 raw总体持平B0、局部/F1/定位/强证据采纳提升但formal -3（弃权+4、系统失败+3，其中2预算耗尽；局部原60 +3.33pp/跨域+5.26pp一致）；**不建议按现状将A2+B2合并main作为正式Base**。定版前必修3项：数值校验白名单遗漏已测量元数据（70706）、共句跨专家归属误读（784c）、旧 `_state_note` fast 分支与fast Real复核文案仍注入裸输出协议冲突（controller约10610/5943-5946；本轮A2未触发重试但必须清理）。其余 KNOWN_ISSUES：A2跨域/Fake召回与证据采纳下降（提示/策略/SFT）、B2 formal -3及extra final-only预算耗尽、815001证据字段边界、coverage_check failed与接受主动Uncertain并存、DocTamper0/8与局部recall定位短板、F17 7错2弃权、PCF-03/07/08/10 既留项。
- **产物**：`sft_data/full_regression_14199_3_20261225/`（`REPORT_14199_3.md`、`configs/`、`manifests/`、`analysis/` summary/逐图/配对/成本/采纳/PIM/synthesis/F17/certainty/uncalledPIM/new_system_failures/controller_engineering、阶段统计 `stage1..4`、`review/index.html`+`wb_data.js`+`review_14199_3.zip`、`regression_tests/full_pytest.log`）；更新 `KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`/`claude_operation_log.md`。未修改管线/提示/专家策略/阈值/权重/推理配置；未合并main；未启动260/2000/SFT；**严格停止在 §14.199.3 等待审核定版**。

### §14.199.4 两处控制器误拒修复与快判证据采纳/PIM 自主复核整体整理（2026-12-25，基于 `e7e47024`，分支 `codex/controller-objective-validation-fix`）

- **目标**：修复 §14.199.3 确认的两处控制器误拒（NSF-02 AUROC 0.986 引用、NSF-03 跨专家共句 0.055 归属）；保持 §14.199.2c 统一输出协议、B2 深判策略/证据投递/synthesis/模型配置不变；将快判作为完整系统整理：统一低 PROBE 语义、复用候选强度预计算、合并重复提示、强化强局部证据采纳与 PIM 自主复核（PIM 仍可选、不强制），以 A3 重新跑完整140图快判并与 A0/A1/A2 对照。
- **现状分析结论（基于当前代码/提示/trace）**：
  1. 低 PROBE 冲突：`legacy_fast_policy.restore_fast_prompt` 把 PROBE 工具描述/rule7 还原为旧 `HIGH points to Fake, LOW points to Real` / 通用 raw_band；`EvidenceTokenizer.model_visible(fast)` 仍走 `legacy_fast_probe`，输出 `direction_for_this_value="Real"`、`direction="higher_is_fake"`、reading 含 `PROBE_LOW_NOTE="A low score points to Real; this expert holds across formats."`，与“低分只减弱整图生成嫌疑、不单独建立 Real、不排除局部编辑”冲突。
  2. 重复提示：fast prompt 34,191 chars 中 `TRUFOR METRIC ROLES` 出现3次、`LOCAL EVIDENCE ADOPTION` 4次、`PIM AUTONOMOUS REVIEW` 3次；`FAST_GUIDANCE`(2161)+`FAST_RULE`(1405)+`FAST_LOCAL_EVIDENCE_GUIDANCE`(987)+`FAST_LOCAL_EVIDENCE_RULE`(761)+`FAST_ACTION_PROTOCOL`(906)+`FAST_ACTION_RULE`(760) 与共享语义、`PROMPT_TAIL_BASE`、`PROMPT_TAIL_RULES_FAST`(6573) 大量重叠；工具返回还叠加 generic `local_followup_hint`(146)+`_fast_local_evidence_note`(214)+候选 followup 726 字 policy；fast token `candidate_regions_note` 2,002 字；state_note fast 末尾仍注入旧裸 `<call_x>/<verdict>` 文案。
  3. 候选强度未投递：deep 用 `local_candidate_pack`（含 per_source 的 response_band/reliability_band/strong_candidate/strength_basis），fast 仅投递 `_CANDIDATE_FIELDS` 原始数值（无分档/strong/strength_basis）。§14.199.3 退化的7张局部样本实际均未收到 `strong_candidate`；其中 d079f9/916051/f71fda/3c8f31 离线候选强度本为 strong，916051 trace 中模型甚至把 .853/.688 误算成“未达强候选标准”。
  4. A2 拒绝原因：8张退化（70706d、c1fb22、d079f9、916051、f71fda、46335c、3c8f31、26d2a7；均 truth Fake/Tampered）A1→A2 最终均由 Fake 变 Real/Uncertain/系统失败；工具序列相同（70706仅probe；其余probe→trufor；26d2a7多一轮Uncertain），A1 历史 11次格式重试均为裸 verdict/裸 call 的协议重试，retry 后进入同一证据路径、未改变最终证据/工具选择；fast 为 greedy（do_sample=False）且 A1/A2 证据 token/state/local hint 长度一致，差异来自 §14.199.2c prompt/initial 变更后模型对局部证据的保守化（无 strong 预计算、视觉自然性/“可靠性不足”压过强局部证据、26d2a7 明确以“PIM 仅提供热图无图级分数/可靠性”为由不复核）。
  5. 两处误拒根因：NSF-02 `ledger_view`/`_delivered_fields` 不携带 `score.measured_performance`，数值校验将 token 中真实 `measured_performance.auroc=0.986` 误报 fabricated_value；NSF-03 `_split_clauses` 不按“且”切分、`_nearest_source` 对数字取 trailing TruFor 为 primary，忽略 0.055 位于“整图AI生成概率低（0.055）”前分句且实际匹配 PROBE raw_metric=0.05526，导致 misattributed_value。
- **实施计划**：
  1. **控制器误拒修复**（`utils/evidence_ledger.py` + 测试）：登记/校验已投递历史性能字段（`score.measured_performance.*`，含 auroc 等）与当前测量值分离；新增历史性能语境 role；数字归属按分句边界/字段语义/专家作用域解析，避免后句 TruFor 抢占前句泛整图指标；正反例覆盖真实历史 AUROC（通过）、错误 AUROC/把 AUROC 当当前图级分数（拒绝）、前句 PROBE 分数+后句 TruFor（通过）、真实跨专家误归属/虚构（拒绝）。
  2. **快判系统整理**：`mllm/legacy_fast_policy.py` 旧 PROBE/rule7 覆盖移除（或替换为统一语义），`mllm/evidence_semantics.py` 合并为单一 fast 原则块（低 PROBE 语义、Real 结案路径、TruFor 角色、强局部采纳、自然解释范围、PIM 自主复核）；删除 message_builder 中重复的 FAST_GUIDANCE/FAST_RULE/FAST_LOCAL_EVIDENCE_*/FAST_ACTION_*（动作协议保留统一 `PROMPT_MID`）；重写精简 `PROMPT_TAIL_BASE_FAST`/`PROMPT_TAIL_RULES_FAST`（fast-only，deep 字节不变）；`EvidenceTokenizer` fast probe 去掉 `direction_for_this_value="Real"`/旧 LOW 文案，使用统一低/高分语义 + 五档 band；fast 候选复用 `candidate_strength_assessment`/分档生成紧凑字段（candidate_id/sources/bbox/mean_response/response_band/reliability/reliability_band/strong_candidate/strength_basis/per_source），不虚构 PIM 可靠性，删除重复长 candidate note；controller 修正旧 fast `_state_note` 与 fast Real 复核文案为统一 wrapper，fast 工具返回仅保留简短阶段提示（去 generic 复核提示重复、保留 deep 原样）。
  3. **工程验证**：NSF-02/03 原始输出与正反例回放；原560条历史会话 + §14.199.3 新280会话客观校验离线回放（新增误拒/错误放行对比）；fast 候选强度/归属真实模型可见 JSON 断言；B2 深判模式隔离（system prompt/initial/evidence/state/local hints/synthesis 与 `e7e47024` 及 §14.199.3 B2 精确对比，除公共校验修复外 0 变更）；专项与全量 pytest。
  4. **A3 完整140图快判回归**：沿用 §14.199.3 输入/GPU/模型/vLLM/并发/专家缓存/评测口径；Stage1 原60图 A3（60会话）、Stage2 跨域80图 A3（80会话）、Stage3 完整140图 A0/A1/A2/A3 对照（正式有效分母136、raw单列、持久化批量/阶段结果并提交推送）；重点报告总体/raw/RealFP/Fake/弃权/系统失败、数据集/自然/人脸/文档、Probe/TruFor/PIM与单专家结案、A2 18张高 TruFor(≥0.8) 采纳变化、PIM复核针对性与挽回/新增FP、格式/截断/轮次/token/耗时/吞吐、逐图改对改错与8张退化样本、两处误拒复核；更新A1/A2/A3实际对话/证据/裁决/失败对照审核工作台。
  5. **交付**：更新 plan/KNOWN_ISSUES/CONTROLLER_AUDIT/claude_operation_log；新 REPORT_14199_4.md、分析产物与工作台；提交推送当前分支；先不合并 main，不重跑完整深判，不开展260/2000/SFT。
- **边界**：不改 B2 深判鉴伪策略/证据投递/synthesis/模型配置；不增新 LAST CHECK/强制退回/自动改标签/额外评分模型/必填字段/模型轮次；删除/替换/合并旧重复提示优先于追加；不针对样本ID/物体/数据集写特殊规则；不合并main/不做SFT/260/2000；完成后提交推送当前分支并停止等待审核。

### §14.199.4 工程验证与 A3 完整140图回归结果（2026-12-25；报告 `sft_data/fast_evidence_adoption_14199_4_20261225/REPORT_14199_4.md`）

- **完成情况**：代码/测试（`76821e53` NSF修复、`8ccbfa58` 快判证据采纳整理）；离线工程验证+Stage0（`ed9fd818`）；A3 Stage1 orig60 60/60（`0ab37c0d`，formal 50/60、raw 50、弃权5、系统失败0、格式重试0）；A3 Stage2 cross80 80/80（`955cda1a`，valid76 formal 45/76、raw45、弃权1、系统失败1、valid76 格式重试0、CORD 1次重试/截断与1条失败）；Stage3 全140 A0/A1/A2/A3 分析、工作台、报告、文档完成。A3无推理失败/OOM，全部批次校验通过；B2深判未重跑，prompt/evidence/state/local/synthesis 与 `e7e47024` 字节隔离验证通过。
- **核心结果（merged_valid136）**：formal A0 98(72.06%)、A1 98(72.06%)、A2 93(68.38%)、A3 **95(69.85%)**；raw A0 98、A1 102(75%)、A2 94(69.12%)、A3 **95(69.85%)**。A3 错误34/弃权6/系统失败1（A2 37/3/3、A1 31/1/6）；Real correct 45/49、Real FP 2/49（A2 46/2、A1 43/3、A0 43/4）；Fake correct 50/87（A2 47、A1/A0 55）。orig60 A3 50 vs A2 53/A1/A0 52；cross80 A3 45 vs A2 40/A1/A0 46。配对 A2→A3 +1.47pp（McNemar p=.7905），A1→A3 -2.21pp（p=.6291）。领域：natural 70、face 17（A2 14、A1 18）、document 8（A1 7）。数据集：MNW 12/12、OpenForensics 7/8（A2 4/8）、COVERAGE 7/10；GenImage 10（A2 12）、Columbia 9（A2 11）。
- **快判成本/协议**：valid136 A3 retries0/trunc0；全140仅 CORD fdd6 1次 repetition 重试/截断；all140 input 4,414,139 vs A2 5,653,001(-21.92%)/A1 7,246,441；generated 78,778 vs A2 81,320(-3.13%)/A1 93,716；attempts472 vs489/686；平均耗时 all140 81.14s vs94.90/120.16s；valid136 78.97s vs94.82/119.54/130.78s。新跑两阶段墙钟2,110.4s vs A2 2,468.9s（-14.5%，约+17%吞吐）。单专家结案48/136（35.29%）、正确40（83.33%）；Probe136/TruFor88/PIM0（PIM自主复核未发生）。
- **强局部采纳/高TruFor**：A2 18张高TruFor(≥0.8)同一样本 A3 正式Fake 14/18（A1 14、A2 11、A0 15）；A3自身高TruFor调用16张判对14。A3 vs A2 改对8/改错6；上轮8退化中改对4（70706、d079f9、f71fda、3c8f31），916051转弃权，c1fb/46335c/26d2a7仍错；NSF-02 `70706` 正确、NSF-03 `784c` 不再误拒（accepted Real，raw错误）；新真图FP 1（`genimage eb70...`，A2得对A3判Fake）。
- **新增失败/残余**：正式136系统失败1 `e1101959...`：仅PROBE时“无视觉或证据表明存在局部编辑”被旧ledger按未测trufor/pim `fabricated_expert_result` 误报（e7e47024同样；非NSF引入；raw Real本身错，纠正重复）；CORD observation `ba073` 规则阈值误述（>0.9）不计136；`f71fda` 1次纠正采纳通过；无extra final-only/预算耗尽。
- **离线验证**：840会话（560历史+280新）回放 issues→pass 14、pass→issues 0、错误放行0；6历史（A0 3/A1 3 earlier round）+8新A2轮次（70706 2、784c 2、另4）全为准确AUROC引用；B2 0变化。deep隔离294/294 evidence、294/294 state note、157/157 local hint old==new==stored，prompt/synthesis/initial bytes一致。成本：fast prompt 34,191→25,223 chars/7,419→5,434 tokens；238证据包1,213,764→1,018,635 chars/344,442→310,308 tokens；238 state note 196,574→181,832 chars/117,949→106,637 tokens；98局部返回35,225→30,498 chars/23,100→18,102 tokens；deep不变。全量pytest **2309 passed,6 skipped,2 warnings,68.38s**。工作台140卡/624资产0缺失/981模型可见证据包（418含候选），Node validator pass，`review_14199_4.zip` sha256 `4285031a...`。
- **定版结论**：A3优于A2（merged formal+2、跨域+5、高TruFor同18 11→14、成本更低、两处NSF误拒修复），但仍低于A1/A0 merged 98（raw102/98）3题、原60-3、弃权6、存在旧负向声明误报e110、PIM自主复核0次、部分强局部证据仍被否定。**建议A3作为A2的直接后续fast候选，不本轮无条件替代A1与B2冻结正式Base，不合并main**；下一轮修正e110边界并评估PIM自主复核/强局部采纳权衡。

### §14.199.5 正式 Base 定版前最后一轮工程修复与弃权审计（2026-12-25，基于 `7d2ee34a`，分支 `codex/controller-objective-validation-fix`）

- **目标**：修复 §14.199.4 A3 暴露的两处客观事实校验误拒（DocTamper `e1101959...` 未测专家后的独立视觉/证据判断被误判 fabricated_expert_result；CORD `ba073060...` 候选可靠性范围描述 `>0.9` 被误判 unsupported_rule_threshold）；逐条审计 A3 正式有效136中全部6条主动 Uncertain；复用840历史会话+140 A3=980会话离线回放比较修改前后候选/会话校验；确认 F17/NSF-02/03 等历史修复不回归、A3/B2 提示/证据/专家权限/输出协议不变；运行专项与全量 pytest；交付工程报告、6条逐图分析、回放统计、剩余问题清单并更新四份文档。**不调整鉴伪策略、不修改专家阈值与模型提示词、不重新运行模型、不开展260/2000/SFT、不合并 main**。
- **离线复现与根因（已确认）**：
  1. `e1101959fb512615daaf`（DocTamper, truth Fake/Tampered, raw Real, 仅PROBE）：原文“局部编辑与定位工具（trufor/pim）尚未测量……且无视觉或证据表明存在局部编辑。”当前 Ledger `_sentence_findings` 在“尚未测量”子句先把 `subjects=[trufor_expert,pim_expert]` 写入并跨子句继承，后续“且无视觉或证据表明存在局部编辑”虽无专家主语、属独立视觉/证据判断，却因 `_is_claim` 命中“表明”而被当成对未测 trufor/pim 的结果陈述，报 2 条 `fabricated_expert_result`。`validate_measurement_state` 对该句无 finding；`e7e47024` 旧 Ledger 同样报错，非 NSF 修复引入。需按分句/主语/测量声明作用域区分：未测声明 `PIM 尚未测量，当前没有证据支持局部编辑` 与独立视觉判断 `未观察到明显局部编辑迹象`/`无视觉或证据表明存在局部编辑` 允许；明确点名未测专家的阴性结果 `PIM 未发现异常`/`TruFor 检测结果为阴性` 仍拒绝。
  2. `ba0730606167d3fa6ad8`（CORD observation，无正式标签，raw Fake）：原文“候选区域（如 c1、c2、c3）的响应强度高、可靠性高（>0.9）。”实际 c1 reliability=0.915134、c2=0.947596、c3=0.902267 均 >0.9。当前 `_rule_threshold_reference` 因同句前文“强候选区域”触发 sentence 级 `strong_context/rule_context`，且本分句“可靠性高（>0.9）”无候选ID、0.9 恰在规则阈值集合中，落入 symbolic/rule 分支报 `unsupported_rule_threshold`。需把“实际测量范围描述”（可靠性/响应/图级分数/面积等字段 + 高/低/比较词 + 数值，可跨分句继承候选上下文）与“规则阈值声明”（系统/要求/必须/门槛/强候选标准/才属于等）按分句作用域分开；范围描述按实际投递字段逐候选校验并准确指出不满足候选及值；规则声明仍用真实规则校验；不针对样本ID/数值写特例。
- **实施计划**：
  1. **语义修复**（`utils/evidence_ledger.py` 优先完善现有 `_sentence_findings`/`_rule_threshold_reference`/`_descriptive_comparison_findings`/`_is_claim`，必要时同步 `state_machine/validation_pipeline.py` 既有未测阴性声明逻辑；不新增独立重复检查）：引入分句级测量状态/视觉证据判断作用域，避免“尚未测量/未执行”声明把专家主语带入后续独立视觉判断；保留显式点名/反指未测专家的阴性结果与未测专家结果虚构拒绝；完善范围描述与规则阈值区分，覆盖响应/可靠性/图级分数/面积等字段及多候选共句、条件规则、未测量声明、真实错误引用。
  2. **正反例测试**：新增 §14.199.5 测试（真实原始输出回放 + 正反例矩阵），覆盖 e110/ba073 通过、`PIM 未发现异常`/`TruFor 检测结果为阴性` 未测拒绝、`系统规定可靠性必须 >0.9 才是强候选`/错误规则阈值拒绝、多候选范围不满足时指出候选与实测值、响应/图级分数/面积同类字段、多专家共句与条件规则。
  3. **弃权审计**：从 §14.199.4 有效136提取全部6条 A3 主动 Uncertain（`autosplice__44747__authentic`、`autosplice__51724__authentic`、`columbia...sub_13__edited`、`columbia...sub_11__edited`、`eb_gen_016...edited`、`916051...`），逐条对照真实对话、投递证据、控制器状态/权限/预算、LAST CHECK/结案检查、是否有未执行调用需求、弃权理由与实际证据及离线缓存补充价值；分类为合理证据不足/模型自主停止或工具价值判断错误/工具权限或协议冲突/控制器状态及预算问题/专家能力不足/其他；仅审计，若发现新控制器问题记录位置/条件/建议不扩修。
  4. **980会话离线回放**：复用历史560 + §14.199.3新280 + §14.199.4 A3 140=980会话，核对实际数量/重复关系（7臂×140样本=980，trace/session无重复与复用冲突）；比较修改前后候选裁决/会话级校验结果，逐条分析新增放行、新增拒绝、错误归因变化；确认原17次校验失败、NSF-02/03 与此前修复无回归；确认 A3/B2 正式提示词、证据投递、专家调用权限、输出协议保持不变。
  5. **测试与交付**：专项测试 + 全量 CPU-only pytest；生成 §14.199.5 工程修复报告、6条弃权逐图分析、离线回放统计及剩余问题清单；更新 `plan.md`/`KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`/`claude_operation_log.md`，保留历史问题编号并明确已解决/可随Base保留/阻碍定版项；最后回答5问并提交推送当前分支，停止等待审核。
- **边界**：不改鉴伪策略/专家阈值/模型提示词/模型或专家权重/推理配置/预算边界；不重跑模型；不合并 main；不开展260图、2000图或SFT；不修改历史实验数据与未跟踪用户文件。

### §14.199.5 工程修复、6条弃权审计与980回放结果（2026-12-25；报告 `sft_data/final_validation_fixes_14199_5_20261225/REPORT_14199_5.md`）

- **完成/边界**：仅修改 `utils/evidence_ledger.py`、`state_machine/validation_pipeline.py` 两个客观校验模块并新增 `tests/test_controller_fixes_14199_5.py`（11项）；未改鉴伪策略/专家阈值/模型提示词/模型或专家权重/预算，未重跑模型/专家/GPU，未开展260/2000/SFT，未合并 main。A3/B2 正式提示词、证据投递、专家权限、输出协议相关模块与 `7d2ee34a` 字节一致（哈希核对通过）。
- **两处误拒修复**：
  1. `e1101959...`：`_sentence_findings` 对“尚未测量/未调用”等非执行状态子句只保存 `status_subjects`，不再把 trufor/pim 主语泄漏到后续独立视觉/证据判断；仅显式反指（其/该专家/该工具/上述/they/it）恢复继承；显式未测阴性结果与多专家共句（均未发现异常/检测结果均为阴性）仍拒绝，条件/规则复述仍允许。`validation_pipeline` 的阴性结果正则补齐 `均/都/也`、检测/测量结果等协调写法。原输出 Ledger findings=[]、objective 三轮 pass。
  2. `ba073060...`：新增 `_RANGE_METRIC_RE`/`_is_descriptive_range_clause`，按分句作用域区分测量范围描述与规则阈值声明；在 `_rule_threshold_reference` 中先于 symbolic/旧 descriptive 分支处理；支持候选/响应/可靠性/图级分数/面积（area_percent 0–100 与 area_fraction 0–1）、否定比较（未达到 ≥0.60/未达到强支持 >0.8）、覆盖区域面积角色、泛候选字段限定。ba073 原输出两轮 findings=[]、objective pass；系统规定/若…才可强候选/PIM 响应≥0.75 等规则声明仍拒绝；范围不符时准确列出候选与实测值。
- **测试**：新增 11 tests 全通过；专项 `tests/*ledger/validation/controller*` **203 passed**（`analysis/targeted_pytest_14199_5.log`）；全量 CPU-only `pytest -q` **2320 passed, 6 skipped, 2 warnings in 68.37s**（`analysis/full_pytest_14199_5.log`；较§14.199.4 +11 tests）。
- **6条主动弃权审计**（`analysis/abstention_audit_14199_5.{md,json,csv}`）：6条均未触发 LAST CHECK/预结案检查（916051仅触发固定 fast Real 复核并合法执行 TruFor）；均无未执行调用/权限阻断/去重/预算耗尽/错误工具限制声称；协议违规0。分类：**工程问题0、模型判断问题5（自主停止/工具价值或规则应用错误：51724、columbia13、columbia11、eb_gen_016、916051）、合理证据不足1（44747）**；工具权限/协议冲突0、控制器状态预算0、专家能力0、其他0。离线缓存：columbia13/columbia11 两专家强命中 GT（重弥补测价值高），51724 中等阴性证据可支持Real，eb_gen_016 中-高但mask IoU低，44747低-有限，916051 PIM无强候选且已有TruFor强候选被模型忽略。新记录2项非因果控制器审计发现（本轮仅记录未扩修）：CG-01 fast Uncertain 未点名 trufor/pim 的局部缺口不触发 closing_gap（`controller.py:198-270,5918-6045,9860-9880`）；BG-01 工具调用后状态提示“专家剩余预算”滞后1次（`controller.py:4623,5240-5273,3660-3705,10563-10579`）。
- **980会话离线回放**（`analysis/replay_validation_14199_5_*`）：560历史(A0/A1/B0/B1)+280 §14.199.3(A2/B2)+140 A3=980；7臂×140图；980 trace路径/id/SHA256 唯一，7臂归一化图像集合相同（140图；历史/新路径仅1条Columbia规范化差异）；无模型/专家/GPU重跑，候选裁决修改前后一致（verdict_mismatch=0）。1987裁决轮：unchanged 1972、**issues→pass 8**（e110×3、ba073×2、f71f×1、0814×1、9e3ab×1，均真实正确放行）、**pass→issues 4**（1ea2历史A1、1ea2 A2、63067 A2、canong3-spliced A2；均真实测量范围不符，准确指出候选/实测值，非新增误拒）、**changed_same_status 3**（B0 columbia、B1 2c17、B2 d721；移除虚假附加finding，真实缺陷保留）；**错误放行0、新增误拒0**。会话：unchanged 968、issues→pass 2（A3 e110/ba073）、pass→issues 4、earlier_round_changed_final_same 6。回放过程中曾发现并修复潜在新误拒0857/f05f及历史面积误拒9e3ab后再定稿。历史F17 **17/17** 与§14.199.2c预期一致（11pass/6issues，old==new）；NSF-02/03全臂old==new且A2全pass；§14.199.4此前14轮issues→pass **14/14**仍pass。
- **剩余与定版结论**：e110/ba073已解决；CG-01/BG-01与PIM自主复核0次、文档/人脸能力、强局部采纳不稳定、B2历史91/136低于B0 94、260/2000/SFT未开展为保留/后续项；A3 merged_valid136仍 **95/136（69.85%，raw95）**，低于A1/A0 98三题、orig60 50 vs 52/53、cross80 45 vs 46、弃权6（5模型判断+1合理证据不足），本轮未重跑模型，正式统计不变。**不建议将A3快判+B2深判合并main冻结正式Base；本轮不合并main，提交推送当前分支后停止等待审核。**


### §14.199.6 BG-01 预算状态修复与260图正式评测数据准备（2026-12-25，基于 `a56fa5bb`，分支 `codex/controller-objective-validation-fix`）

- **目标**：修复 §14.199.5 BG-01（工具调用后状态提示中的专家剩余预算滞后1次，实际计数已更新但模型可见状态仍用调用前 tracker execution_context），统一核对预算/权限状态更新时间与语义；核对并标准化 `/root/autodl-tmp/innovation_project/dataset/eval260.zip`（SHA-256 `a357889ddee7022c451dcc0f920e8b2191cc35cde385814711a5aed8380d664b`，112689831 bytes），按 §14.173 统一上限从原始来源重新生成41张超限图，保留其余219张原始字节；建立 `dataset/eval260_standardized/`、离线验收、来源/哈希/近重复隔离检查和41图审核页。
- **严格边界**：不调整 CG-01，不改变 A3 快判/B2 深判鉴伪策略、专家调用权限、阈值、预算上限、输出协议、模型提示词；不启动 MLLM/专家推理、260图评测、2000图评测或 SFT；不合并 main；原始 `eval260.zip`、解压原图及大型审核产物留云端不提交 Git；不自行更换样本、不使用二次压缩或擅自替换来源。
- **BG-01 核定与修复计划**：
  1. 核对 `_update_tracker_context()` / `expert_call_count` 更新 / `InvestigationTracker.execution_context` / `_state_note()` / LAST CHECK、客观校验、结案反馈中的预算展示与判定；确认 §14.199.5 6条快判弃权轨迹中工具调用后状态提示使用调用前快照（5条 PROBE-only 显示5/5实际4/5；916051 显示4/5实际3/5）。
  2. 最小修复：每次专家调用（成功/失败）计数更新及重复跳过/未执行路径后，在向 MLLM 投递状态提示/后续反馈前刷新 tracker 的 execution_context（复用 `_update_tracker_context` 或等价既有状态更新函数，不另建预算计算逻辑）；统一 `expert_calls_used/remaining`、`model_turns_remaining`、`tools_allowed`、`allowed_actions` 的更新时间与语义；预算耗尽时状态提示不得宣称可调用专家；不改变原有计费方式（重复跳过不扣费、失败按现有规则、未执行不扣费等）。
  3. 新增针对性测试：首次调用、连续调用、最后一次可用调用、失败、重复跳过、预算耗尽，以及 fast/deep 两模式；运行专项+全量 CPU pytest。
  4. 用已有历史轨迹（重点 §14.199.5 6条快判弃权样本）做离线验证，逐轮展示修复前后实际预算与模型可见预算变化；不重跑模型。
- **260图数据核对与标准化计划**：
  1. 校验 `eval260.zip` SHA-256/ZIP 完整性；解压到 `dataset/eval260/` 保留原始压缩包与原解压数据；核对260图/130掩码/260唯一 sample_id、`inputs.json` 与 `offline/truth.json` 一一对应、图片/掩码 SHA/尺寸、13批×20、正式250+CORD10、组别 R70/G50/T80/E50。
  2. 核对 §14.173 统一预处理口径：长边≤2048、总像素≤2359296、等比缩小不裁剪不拉伸、原图 LANCZOS、掩码最近邻、JPEG q95/subsampling=2；扫描260张确认41张超限（FFHQ-FM-GAN 20、AIForge-Doc-v2 10、MNW 8、CORD 2、FFHQ-FM-Diffusion 1）。
  3. 通过 truth 的 dataset/source_id/source_file 回溯云端原始来源（FFHQ-FM zip、AIForge zip、MNW 原图、CORD parquet 等），核实身份/方向/编辑区域；从原始文件读取、缩放后一次 JPEG-q95 编码；掩码同步最近邻几何变换并验证对齐；保留原 sample_id、真值、来源、分组、批次和顺序，重算图片/掩码 SHA-256；其余219张及掩码保持原始字节不变；任何无法找到来源的样本如实列出，不二次压缩/不替换。
  4. 输出 `dataset/eval260_standardized/`：`images/`、`masks/`、`inputs.json`（无真值/数据集/标签泄露）、`offline/truth.json`、`preprocessing_manifest.csv`、`validation_report.json`、`README.md`；逐图记录来源、原始尺寸、缩放比例、最终尺寸、处理方式与前后哈希；核对全部上限/可读性/掩码非空对齐/标签批次顺序不变。
  5. 原60图、历史200图、跨域80图及已知SFT训练样本做来源重叠、哈希重复和可识别近重复检查，分别报告，不自行换样；为41张重生成图生成简洁审核页（前后缩略图、尺寸、掩码叠加）。
- **交付**：新增测试、脚本、分析/验收产物、审核页与隔离报告；运行相关测试与全量 CPU pytest；更新 `plan.md`/`KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`/`claude_operation_log.md`；提交并推送当前分支（仅代码/脚本/文档/小型验收清单入 Git，原始数据/压缩包/大型审核资产留云端）；完成后停止等待审核。

### §14.199.6 BG-01 修复与260图正式评测数据准备结果（2026-12-25；报告 `sft_data/final_validation_fixes_14199_6_20261225/REPORT_14199_6.md`）

- **BG-01 根因/修复**：`state_machine/controller.py` 在专家调用/失败/跳过/未执行/纠正等动作后生成状态提示时复用本轮模型生成前写入的 tracker `execution_context`，导致专家余量比实际多1（强制/纠正路径模型轮次余量也滞后1）；新增 `_refresh_tracker_budget_context()` 复用 `_update_tracker_context` 在所有动作/轮次更新后刷新 context（成功/失败/重复跳过/重复证据/不可用/拒绝/强制结案/证据纠正/预算或冲突强制结案/extra final-only），预算耗尽时 `_state_note()` 动作文案不再宣称可调用；未改计费方式、预算上限、权限、CG-01、策略/提示词/输出协议。6条§14.199.5 A3弃权轨迹离线核对：6会话7条模型可见状态提示 **7/7 专家余量滞后**（5条PROBE-only `5/5`实际`4/5`；916051 `5/5→4/5`实际`4/5→3/5`），0/7模型轮次偏差；修复后同轨迹应显示 `4/5` 与 `4/5→3/5`（模型轮次 `5/6`/`3/6` 不变）。
- **测试**：新增 `tests/test_controller_fixes_14199_6.py` 16用例（8场景×fast/deep：首调、连续调用、最后可用调用、连续耗尽、失败、重复跳过、不可用未执行、模型轮次耗尽）；专项 **181 passed**（`sft_data/final_validation_fixes_14199_6_20261225/analysis/targeted_pytest_14199_6.log`）；全量 CPU-only pytest **2336 passed, 6 skipped, 2 warnings in 68.07s**（`analysis/full_pytest_14199_6.log`）。
- **eval260 上传核对**：`/root/autodl-tmp/innovation_project/dataset/eval260.zip` size=112689831、SHA-256=`a357889ddee7022c451dcc0f920e8b2191cc35cde385814711a5aed8380d664b` 与给定一致；ZIP CRC 通过（392文件）；解压 `dataset/eval260/` 392文件逐字节与 ZIP 一致并保留；260图/130掩码/260唯一sample_id；inputs 与 truth 一一对应；13批×20；正式250+CORD10；R70/G50/T80/E50；数据集分布与 truth 一致；原上传 truth 60条含width/height均核对一致，其余200条记录实际解码尺寸。
- **41张超限重生成与标准化**：扫描确认41张超限：FFHQ-FM-GAN 20（10掩码）、AIForge-Doc-v2 10（5掩码）、MNW 8（0）、CORD 2（0）、FFHQ-FM-Diffusion 1（1）；全部回溯到原始 zip/文件/parquet（含 CORD row5/85 MAE定位、AIForge 5/5源掩码与eval260一致、FFHQ CSV/ZIP解析），来源尺寸/EXIF/像素身份核验通过；按§14.173统一口径（长边≤2048、像素≤2,359,296、等比Lanczos、JPEG q95/subsampling=2一次编码、掩码最近邻）生成，保留原 sample_id/真值/来源/分组/批次/顺序并重算哈希；其余219图与114未变换掩码字节不变、16掩码同步最近邻缩放（130掩码最大归一化质心偏移 dx=0.000289/dy=0.000274、面积比例差4.60e-05）。输出 `dataset/eval260_standardized/{images,masks,inputs.json,offline/truth.json,preprocessing_manifest.csv,validation_report.json,isolation_report.json,README.md,review_41/}`；`validation_report.json` 26项 checks 全 true；`inputs.json` 与原始字节一致（无真值/数据集/标签泄露）；审核页 `review_41/index.html` 41卡片/114图引用0缺失/16掩码叠加；磁盘原始解压107.42MiB、标准化73.58MiB（review_41 2.76MiB）、原zip 108MiB保留。
- **隔离检查（未换样）**：原60图 0/0/0；历史200图 来源0/哈希0/**近重复1**（Columbia eval `nikond70_02_sub_07` Real vs 历史 `nikond70_canonxt_sub_07__edited` Fake，dHash2/aHash2，同sub_07场景基础图）；跨域80图 0/0/0；SFT `split_v2` train **来源12/精确哈希0/近重复12**（12张GenImage样本同源；PNG/JPG-q95字节不同；含9 G+3 R），其他已知SFT清单（candidates26/first_tool9/deep_local9/trial24/lora_small24）均0/0/0（并集12/0/12）。仅报告，不替换；GenImage split归属≠已证明训练，仍需在评测解读单列。
- **停止点/条件**：数据与工程前提具备开展260图正式对照（原图核对、标准化验收全true、隔离检查、审核页、BG-01修复与全量测试）；本轮未启动MLLM/专家/260/2000/SFT、未合并main；正式260对照需用户确认冻结版本（A3/A1、B2/B0）并授权运行；已知近重复/来源重叠报告保留不换样。严格停止在§14.199.6等待审核。

### §14.199.7 新260图快判与深判正式版本选型对照（2026-12-25，基于 `82ac0207`，分支 `codex/controller-objective-validation-fix`）

- **目标**：使用 §14.199.6 标准化 `dataset/eval260_standardized/`（260图/13批×20）开展 A1、A3、B0、B2 四组正式版本对照（优先恢复 §14.198/§14.199.3/§14.199.4 实际配置/代码/提示词快照），在统一截至 §14.199.6 通用工程修复下比较总体准确率、R/G/T/E、局部检测/定位、弃权/系统失败、Agent 自主调查、专家调用、成本与单专家基线，输出逐图配对、250/237/CORD观察集结果、HTML 审核工作台、推荐版本与剩余问题。
- **严格边界**：不优化鉴伪策略、不做 SFT、不合并 main、不开展 2000 图；不修改数据集、不换样；普通样本弃权/格式失败/校验失败按真实结果记录并继续；遇到 OOM/持续失败/缓存或配置错误保留进度并报告；完成停在版本选型审核。
- **Stage 0 版本恢复与差异审计**：核对 A1/A3、B0/B2 的 system prompt、初始用户请求、证据投递/状态提示、局部证据采纳/主动复核/停止策略、LAST CHECK/反馈、输出协议/解析/客观校验、独立 synthesis；统一应用截至 §14.199.6 通用工程修复（客观事实校验、失败状态记录、报告原文保护、最终标签一致性、BG-01 预算同步、统一输出协议/解析等），保留真正策略及模型可见提示差异；特别核实 B2 继承 B0 鉴伪策略后在统一修复下是否与 B0 完全等价（代码/提示 hash/代表样本输入对照），等价则合并只跑一次复用结果；记录历史保留与统一项、四组配置/提示快照/hash/diff 报告；确认版本隔离后自动继续。
- **Stage 1 专家缓存**：对260张标准化图建立 PROBE/TruFor/PIM 三专家共享缓存（按图片 SHA-256、专家版本/权重和预处理配置校验；四组共用、仅实际调用才投递；单独记录预计算耗时、逻辑调用次数、缓存命中、模型推理耗时、墙钟）。
- **Stage 2–5 四组真实运行**：按13批×20顺序、支持断点续跑：A1 fast 260 → A3 fast 260 → B0 deep 260 → B2 deep 260（若Stage0证明B0/B2等价则合并运行复用）。统一 Base Qwen3-VL-8B-Instruct 无LoRA/无Thinking；fast 批量并发6配置；deep vLLM 0.35并发4/Prefix Cache/Batch Invariance/同解码/同工具池(PROBE/TruFor/PIM，不接CAT-Net)/同预算/FIRST LOOK/LAST CHECK配置；每批完成更新 `progress.jsonl`/`progress.txt`/阶段统计（完成数、当前批、预计剩余、正确/错误/弃权/系统失败、专家/PIM调用、深判局部检出/误报、格式重试/截断/校验失败/显存峰值/耗时）；每组完成提交并推送阶段结果。
- **Stage 6 分析与交付**：完整指标（总体/R-G-T-E/数据集/自然-人脸-文档/生成与编辑方式；Real/Fake P/R/F1、真图误报、假图漏检、主动弃权、系统失败、有效回答准确率、raw vs formal；深判 Tampered TP/FP/FN、Not tampered 正确、局部P/R/F1、弃权率、测量覆盖率、bbox/mask IoU、定位命中、总体+局部同时正确、证据报告一致性，按真实mask/请求区域/矩形标注分开；Agent首调/各专家调用/单双三专家结案/首裁前补测/LAST CHECK退回补测/PIM复核/强证据采纳否决弃权/证据充分未采纳案例；模型轮次/token/格式重试/截断/校验失败/纠正成功/extra final/预算强制结案/synthesis/耗时P50/P95/墙钟/吞吐/显存/BG-01真实核对；复用缓存单专家 PROBE/TruFor/PIM 对照及Agent挽回/引入错误）；分别统计250正式、隔离237（排除12张SFT同源+1张历史200近重复）、CORD10观察；A1 vs A3、B0 vs B2 逐图配对改对/改错/弃权/误报及专家证据；回答用户7问；生成 REPORT_14199_7.md、四组配置/提示快照/差异、records/traces/日志/统计、逐图CSV/JSON、分组/250/237/CORD/单专家/Agent表、260图HTML审核工作台（数据集/真值/组别/改对改错/弃权/误报/系统失败筛选；原图/GT/TruFor异常+可靠性/PIM响应/各组调用路径/实测值/原始输出/最终裁决/深判synthesis，密度高突出差异）；更新 plan/KNOWN_ISSUES/claude_operation_log，分阶段提交推送；不合并main、不自动改策略、不2000/SFT。


#### §14.199.7 实施与结果（2026-12-26；报告 `sft_data/eval260_version_selection_14199_7/REPORT_14199_7.md`）

- **提交/推送**：Stage0 `6add1015`/`14707f48`（版本审计、A1运行时隔离、匿名清单、B0/B2等价合并）；Stage1 `f11e280a`（共享三专家缓存验证）+ `4c7eedb8`（专家记录补充）；Stage2 `17bf43a8`（A1 260）；Stage3 `eef5e4d0`（A3 260）；Stage4 异常恢复 `098fbc09`（PIM缓存遥测核验+断点续跑）+ `13377d11`（B0B2 260）；Stage5 `7287e1a4`（B2等价复用）；本 Stage6 提交随后推送。全程未合并main、未改策略/阈值/权重、未开展2000/SFT。
- **Stage0 版本恢复/统一/等价**：A1 以 `1f6b7e1d`（A1策略+§14.199.2c统一协议prompt/initial）+当前通用 `evidence_ledger.py`/`validation_pipeline.py`/BG-01 controller补丁+协议形式wrapper（保留A1策略措辞）构建最小运行时；A3=当前fast；A1 unified prompt `eca8554513fb3487`（历史 `bbe0e3e86fce3431`）、A3 `de043e128315ba4f`、B0/B2 deep `21814714f746a70f`（历史B0 `8270f418371e3fea`）、synthesis `aad42ae1eeb5f3dd`；A1/A3 7个运行时文件差异（evidence_semantics/legacy_fast_policy/message_builder/candidate_policy/controller/evidence_tokenizer/coverage）。**B0/B2在统一工程下代码/提示/初始/synthesis/代表输入完全一致**（3条B2历史trace 6 tok/6 state 当前deep与A1-runtime deep精确一致且复现存储6/6、6/6；A3存储5/5 token/5/5 state只有A3能复现；`stage0/proof/B0_B2_equivalence.json`），合并为 `B0B2` 只运行一次并复用。数据260/13×20/正式250/隔离237/CORD10、图片SHA/尺寸/匿名清单/离线truth全部通过。
- **Stage1 共享缓存**：PROBE/TruFor/PIM 260/260有效、0错误；预计算 72.846+186.656+60.095=319.597s；缓存2.13GiB、可视化图252MiB；`stage1/cache_validation.json`。Stage2–5逻辑专家调用429/426/570（含CORD），有效缓存命中100%（B0 57次PIM遥测误标已按缓存文件+pre-batch mtime+耗时逐条核验，真实未命中0；未改`experts/pim.py`，记为KI-14199-7-01）。
- **Stage2 A1 fast 260**：13/13批校验ok（260/260 prompt/initial/final/cache），0推理失败；primary250 formal **168/250 (67.20%)**、raw169（67.60%）、wrong75、弃权6、SF1、RealFP1、FakeMiss80；expert calls 429(all260)/409(full250)、PIM0、retries0、trunc0、校验失败1、墙钟4420.5s、峰值40.84GB。
- **Stage3 A3 fast 260**：13/13 ok；primary250 formal **174/250 (69.60%)**、raw174、wrong67、弃权9、SF0、RealFP2、FakeMiss73；expert calls426/407、PIM0、retries0、trunc0、校验失败0、墙钟3802.3s（-14.0%）、输入token7.67M（-19.0%）、峰值39.14GB；A1→A3配对 full250 +6/+2.40pp（fixed13/broke7，p=.263，CI[-0.8,+6.0]pp）、isolated237 +8/+3.38pp（p=.096，CI[0,+7.17]pp）。A3强候选采纳22/33 vs A1 13/34、强onGT未采纳11→1、高TruFor采纳24/29 vs14/30；RealFP/弃权/自然-G略有回撤。
- **Stage4 B0B2 deep 260**：batch01 20/20完成但校验触发4 PIM遥测误标→核验实际44/44缓存命中后修正运行校验并从batch02续跑；13/13 ok、0推理失败；primary250 formal **165/250 (66.00%)**、raw171（68.40%）、wrong64、弃权13、SF8、RealFP5、FakeMiss75；局部 formal TP37/FP11/FN93/TN77，P .7708/R .2846/F1 **.4157**，局部弃权64、局部SF8、both_correct104；定位 hit32/130=.2462、bbox/mask IoU .180/.169；mask分段 true_edit_mask F1 .4820/hit .3016（n63）、request .4057/.20（n55）、rectangle .40/.1667（n12）；expert calls570/549（PIM57/56）、格式重试13（全260 14，全repetition_degenerate）、截断13、客观校验失败27、纠正接受21/29、最终SF8、extra-final-only8、强制1、预算耗尽3、synthesis242/250（96.8%，mean16.3s）、墙钟10121.9s+启动602.9s、峰值47.94GB；8条SF逐条复核为模型虚构未测专家结果/已测仍称未测/字段数值误引及重复未纠正，无明确控制器误拒。
- **Stage5 B2复用**：B0≡B2，Stage5复用共享深判结果，配对overall/local变化严格0；不制造差异。
- **Stage6 分析/交付**：完成全量指标/分层/250-237-CORD/深判局部-定位（真掩码/请求区域/矩形分开分母）/Agent自主/工程成本/BG-01/单专家/Agent挽回-引入/配对分析；BG-01真实运行1,425状态提示0偏差；单专家 PROBE 154/250、TruFor局部F1 .5368/定位hit .7538、PIM诊断map≥.5未编辑FP90.8%；A3相对PROBE挽回26引入6（A1 16/2），B0局部相对TruFor单专家挽回9引入57。260图工作台 `review/index.html`+`review/wb_data.js`（45.0MB，260卡/3运行臂/B0≡B2共享、1170资源0缺失、1425模型可见证据包/625含候选、筛选计数校验pass，Node validator pass），`review_14199_7.zip`43.1MB本地可下载（sha256见`.sha256`）；全部分析产物在 `analysis/`（含 `REPORT_14199_7.md` §12 清单）。
- **七问结论/推荐**：①A3历史140损失未在260复现：正式250 +6（+2.40pp）、隔离237 +8（+3.38pp），token -19%/墙钟 -14%，专家调用持平；②快判首调PROBE 250/250、PIM0调用延续（两组全260 PIM0）；③B0≡B2共享深判无B2独立增益；shared deep formal165<A3 174/A1 168，局部F1 .4157/recall .2846/loc hit .2462、F1跨数据集不升反降，无稳定局部收益且总体更低（相对A3 -9题）；④文档主因专家能力/定位（DocTamper 0/0/1 of10、文档局部hit .0909）、人脸主因专家局部能力/定位（FFHQ face_edit_region hit1/18）+深判采纳闭合不稳（OpenForensics 2强候选未采纳），自然主因T组专家召回/深判过度弃权与SF（fast T 22/31/29 of80；深判local coverage97.2%但recall.285）；A3强证据采纳已显著改善（未采纳11→1）；⑤A3/A1格式重试0/校验0-1/BG-010偏差；deep retries13、客观校验失败27、SF8、extra-final8、预算耗尽3、强制1、synthesis96.8%，8SF均模型错误无明确控制器误拒；⑥250与237结论一致，CORD10仅观察；⑦快判推荐**A3**（准确率/Fake F1/强采纳/成本综合最优；监控RealFP2/弃权9/自然-G回撤），深判**不建议按现状合入main**（统一实现为B2策略；B0≡B2，局部/定位/SF/重试未达要求；若后续保留深判以B2修复而非回退B0）。
- **停止点**：版本选型审核；不自动修改策略、不合并main、不开展2000或SFT。


### §14.199.8 修复评测统计错误、综合指标审计、逐条复核深判8次系统失败与57条局部退化（2026-12-26，基于 `b409c806`，分支 `codex/controller-objective-validation-fix`，纯离线；未改运行时/未合并main）

- **目标**：修复 §14.199.7 Precision/F1 分母错误并重出报告/工作台；全面审计指标计算与历史影响；逐条复核深判8次系统失败（7问）；核验57条局部退化拆分与归因；输出修正后报告、工作台/本地ZIP、逐图CSV/JSON、8SF专项报告、57表；更新文档并提交推送，停在评审。
- **严格边界**：复用已有780条真实会话与专家缓存，仅离线分析；不重跑模型/专家，不改鉴伪策略/阈值/权重/提示词/控制器运行逻辑，不批量改写历史实验产物，不合并 main、不 SFT、不 2000 图；保留旧 §14.199.7 原报告/分析/工作台/资产与历史分支/数据集/缓存。
- **实施与结果**：
  - **I Precision/F1 修复**：`scripts/eval_metrics_confusion_14199_8.py` 从混淆矩阵直接计算 `Real P=TP_real/(TP_real+truthFake→Real)`、`Fake P=TP_fake/(TP_fake+truthReal→Fake)`、Recall 分母含全部真值/Uncertain/SF、F1 未舍入；正式250 PROBE/A1/A3/B0B2 16项期望值完全一致（Real P/F1 .4207/.5897、.4789/.6415、.5076/.6634、.5042/.6349；Fake P/F1 .9884/.6391、.9901/.7117、.9817/.7405、.9545/.7241）；总体 correct/Acc 不变（A1 168、A3 174、B0B2 165；隔离237 156/164/156）。`tests/test_eval_metrics_14199_8.py` 15 tests pass。
  - **II 综合指标审计**：逐项核查 formal/raw、单专家、250/237/CORD、各分层、局部 P/R/F1+FN显式拆分（B0B2 formal TP37/FP11/FN93[explicit53/Uncertain35/SF5]/TN77，P .7708/R .2846/F1 .4157，loc hit32/130=.2462）、定位分母/IoU、Agent vs 单专家（B0局部挽回9/引入57）、调用/LAST CHECK/PIM/工程成本（A3 token-19%/墙钟-14%；B0 13重试/27客观失败/8SF）、配对 McNemar/bootstrap、BG-01（1425提示0 stale）；无新分母方向错误；`classification_metrics.csv` 增加无歧义 pred-class FP 列；历史审计确认仅 §14.199.7 互换公式命中2处（1274单元受影响），§14.198/3/4 公式正确仅 F1 舍入差≤0.0001（多份 summary JSON 记录，不改历史）。
  - **III 深判8SF逐条7问复核**：完整读取 trace/实际证据/首轮及纠正轮/权限预算/校验 finding/最终采纳；记录 `deep8_failure_audit_14199_8.{json,csv}` 与 `DEEP8_FAILURE_AUDIT_14199_8.md`。recorded 标签完全正确2/8（cd2c、310b，均控制器误拒）、overall对local错4/8（6536/3f2d/aa470/b82d）、both错2/8（e292/67b9）；至少一处校验误报6/8；无未调用PIM却称阴性样本（4条为可用性/条件/能力句误报）。新增6项工程问题+最小复现 KI-14199.8-01..06（fabricated_expert_result 误报、JSON/覆盖图像 area→reliability错配、area<0.02%→mean_response错配、reasoning/report校验范围及反馈定位、合并反馈互斥指令、LAST CHECK强候选漏检），全部写入 KNOWN_ISSUES/CONTROLLER_AUDIT，未改运行时。
  - **IV 57条退化**：拆分与用户给定一致29/9/9/6/4；主因过度弃权(25+3 probe-only+1强候选误报谨慎)、Tampered正确证据/强候选未采纳18（含3水印/非内容规则）、真图过读Tampered6、控制器SF4（2条完全正确被误拒）；PIM非主因（16/57无强候选）。逐案 `deep_local_degradation_57.{csv,json}`。
  - **V 报告/工作台**：`REPORT_14199_8.md`（含汇总/分类/混淆/分层/前后对照/per-image/8SF摘要/57表/6问）、`review/index.html`+`wb_data.js`（260卡/3臂/1170资源0缺失/1425证据包625含候选；修正指标面板、深判8SF独立筛选+并排原始裁决/校验原文/纠正反馈/纠正结果+7问、57退化22选项筛选、raw/formal显式标注）、独立ZIP `review_14199_8.zip` sha256 `40a141a118162c1549daf70ed884ed1119ef3873acd1127eddec25f12cc47c1e`；`consistency_verification_14199_8.json` 93/93 pass；Node validator pass；全量 CPU-only pytest **2351 passed,6 skipped,2 warnings,70.03s**。
  - **VI 六问结论/推荐**：① Precision/F1 bug仅影响§14.199.7双类P/F1（1274单元/主口径64），不影响Correct/Acc/Recall/局部/定位/配对/成本；历史§14.198/3/4仅≤0.0001舍入差；② 修正后 A3 174/250 (Real P/R/F1 .5076/.9571/.6634, Fake .9817/.5944/.7405) > A1 168 (.4789/.9714/.6415; .9901/.5556/.7117) > B0B2 165 (.5042/.8571/.6349; .9545/.5833/.7241)；PROBE 154/250 (.4207/.9857/.5897; .9884/.4722/.6391)；TruFor局部 P .8500/R .3923/F1 .5368；PIM仅诊断；③ 8SF：模型真实错误7/8（标签错6/8），控制器误报6/8、完全正确被误拒2/8；④ 57退化主因过度弃权+证据采纳不稳(47/57)+专家候选强度(9非强)+工程SF4；PIM非主因；⑤ 冻结Base前必须修 KI-14199.8-01/02/03/05，深判另需06，04需明确规则/反馈；⑥ **A3 快判推荐作为正式 fast Base 候选合并 main**（准确率/成本/强采纳优势；p=.263/CI跨0、RealFP2/弃权9/自然-G回撤需监控）；**当前 B0B2 深判不建议按现状合并 main**（formal165、局部F1 .4157/R .2846、定位.2462、57退化、8SF、6工程缺陷），若保留须先修上述问题再复评；不要求SFT。
- **交付/停止点**：`sft_data/eval260_version_selection_14199_8_20261226/`（报告、专项报告、analysis、review、ZIP+sha256）；更新 KNOWN_ISSUES/CONTROLLER_AUDIT/本计划/操作日志；提交并推送当前分支。严格停止在 §14.199.8 评审，等待用户确认；不合并 main、不重跑模型/专家、不改运行时代码。


### §14.199.9 修复客观校验五项工程问题、反馈定位与动作权限一致性（2026-12-26，基于 `627c9e2a`，分支 `codex/controller-objective-validation-fix`；未合并 main、未重跑 MLLM/专家/GPU）

- **目标与边界**：仅修复 §14.199.8 新增的 KI-14199.8-01～05（未调用专家结果/条件/能力误报、area/reliability 字段归属、area 百分比/响应/高响应像素占比区分、反馈字段定位与重验证、LAST CHECK+certainty 合并动作权限冲突）；KI-14199.8-06 保持未改；不改 A3 fast/B2 deep 鉴伪策略、阈值、分数带、证据采纳、首发工具、PIM 自主复核/停止调查、BG-01、最终标签一致性、纠正采纳保护、报告逐字保护、预算/额外轮次；不 SFT、不 2000 图、不合并 main；保留历史实验/产物/缓存/数据集。
- **代码修复**：`utils/evidence_ledger.py` 条件/未来计划/工具能力/可用性/记录元信息与跨分句主语传播、混合真实结果守卫、`返回的`名词短语处理、JSON 括号切分、area/reliability/response/high-response-fraction 字段与候选归属、精确 area_percent×fraction 比较、`map_stats.high_response_fraction` 提取、候选 cN 泛化作用域；`state_machine/validation_pipeline.py` 分段扫描、字段/原句/实际测量定位反馈、report 正确性提示、format_objective_feedback 原句/修正要求、重验证采纳/失败状态；`utils/certainty.py` + `state_machine/controller.py` 新增 `certainty_feedback_body`、`_effective_retest_permission`、`_review_protocol_footer`，统一 normal/retest 与 rewrite-only/budget/forced/extra-final 的单一动作协议来源。详见 `sft_data/final_validation_fixes_14199_9_20261226/REPORT_14199_9.md` §1。
- **最小复现/正反测试**：`scripts/reproduce_deep8_validator_issues_14199_9.py` 全通过：01 allowed 19/19、rejected 21/21、historical false positive 4→0；02/03 正反例 + 高响应像素占比 + 严格不等式；04 reasoning/report/both/结构化定位；05 normal/rewrite/budget/forced/extra-final 一致；06 历史复现 preserved=true 且 `_candidate_policy_gap` SHA 与基线一致。新增 `tests/test_validator_fixes_14199_9.py` 60 tests；全量 CPU-only pytest **2411 passed, 6 skipped, 2 warnings in 71.04s**。
- **原始8条深判失败逐轮回放**：`scripts/replay_deep8_cases_14199_9.py`；cd2c/310b final candidate offline pass；310b v1/v2 `<0.57` 真错保留；e292/67b9/3f2d/b82d 条件/能力/可用性误报消失；6536/aa470 reasoning 残留真冲突仍检出且字段定位 reasoning（round1 两处均旧则定位 reasoning+report）；历史 final_status/failure_reason 与候选记录保留，未重跑模型。
- **全量历史回放**：1760 唯一会话（§14.199.5 980 + §14.199.7 780；B0B2 共享仅一次；唯一 path/ID/SHA 均 1760，0 errors，0 verdict mismatch）；轮次 pass→pass 3090、issues→pass 32（全部已复核误报移除）、pass→issues 0、issues→issues 328（finding changed 100 / unchanged 228）；132 改动轮/89 改动会话全部人工复核归类（32 误报→pass、10 移除虚假附加 finding 保留真缺陷、90 字段定位/拆分保留真缺陷）；17/17 历史 failure17、14 行 e110/ba073 无回归（B1 e110 首轮历史 true issue 保持不变），预算耗尽快照改动轮 0，纠正覆盖/报告逐字/预算测试通过。
- **交付/停止点**：`sft_data/final_validation_fixes_14199_9_20261226/`（`REPORT_14199_9.md`、`analysis/` 全部 JSON/CSV/日志/对照、`analysis_scripts/`）；更新 KNOWN_ISSUES/CONTROLLER_AUDIT/本计划/操作日志；提交并推送当前分支。严格停止在 §14.199.9 评审，等待确认；不重跑 MLLM/专家/GPU、不 SFT、不 2000、不改 06、不合并 main。


### §14.199.10 小规模真实回归：8深专项+16快+16深共40真实会话（2026-12-26，基于 `ff2f5370`，分支 `codex/controller-objective-validation-fix`，运行时未改）

- **范围与冻结**：保持 §14.199.9 运行时代码/配置/提示词/阈值/策略不变；在 §14.199.7 标准化输入（`dataset/eval260_standardized`）、共享专家缓存（`EXP7/expert_cache`、`probe_cache.json`）与同一 Qwen3-VL-8B-Instruct Base `0c351dd0`（无 LoRA/非 Thinking/BF16 greedy）上重启真实会话。运行前冻结 `manifests/stage1_8deep.json`（8 条原深判 SF，sha256 `bd45607a…`）与 `manifests/stage2_16.json`（primary250 排除8条后按 R/G/T/E 各4选16条代表/困难样本，sha256 `edafea20…`）；`environment_audit_14199_10.json` 核验 HEAD `ff2f5370`、tracked clean、模型/vLLM `0.35.0`/提示词/初始/synthesis 哈希与 §14.199.7 一致；`selection_reasons_14199_10.json` 记录逐图选择理由。
- **真实运行**：Stage1 deep8 B2 `vllm_http c4 + Prefix Cache + batch-invariant`（wall 469.911s，含启动 517.005s，8/8，0 failures）；Stage2 fast16 A3 `fast_batch_c6` shared_batch c6（wall 241.634s，16/16，0 failures）；Stage2 deep16 B2（wall 817.118s，含启动 864.198s，16/16，0 failures）。总40会话，全部真实模型生成；专家调用100%缓存命中（18/18、25/25、40/40），未运行新专家推理。全部结果保留，无选择性重跑。产物 `sft_data/final_base_freeze_14199_10_20261226/{stage1/deep8,stage2/fast16,stage2/deep16}`。
- **分析口径**：复用 §14.199.8 修正混淆矩阵模块 `scripts/eval_metrics_confusion_14199_8.py`；`scripts/analyze_small_regression_14199_10.py` 输出 `per_image_14199_10.{csv,json}`、`metrics_14199_10.json`、`changes_14199_10.{csv,json}`、`run_validation_14199_10.json`；`scripts/verify_14199_10_consistency.py` 输出 `consistency_verification_14199_10.json`（ok=true，runtime 无改、快深隔离、40/40 report verbatim、protocol 0）；`scripts/write_report_14199_10.py` 生成 `REPORT_14199_10.md`。三组分别报告，不将专项/小样本当作260图成绩，不将离线回放当作正式成绩。
- **结果**：
  - **8专项（deep8）**：formal 6 correct/1 wrong/0 abstain/1 SF（acc 75.00%，valid-answer 85.71%；历史 0/8 SF8）；Real P/R/F1 .6667/.6667/.6667，Fake 1.0/.8/.8889；局部 TP2/FP0/FN3/TN0，P1.0/R.4/F1.5714（局部弃权3、局部SF1，定位 hit2/5=.40，bbox .284/mask .262）。cd2c 正确保留（Fake/Tampered）；e292 权限 normal 后补测 TruFor 改判 Fake/Tampered 正确；6536/aa470 reasoning 定位后改写接受（Fake/Uncertain、Real/Uncertain）；67b9 Real/Not tampered 错误、3f2d Fake/Not tampered 局部错误、b82d Real/Uncertain 局部弃权（均无 SF/误拒，KI-06 保留）；310b 模型 raw Real/Not tampered 正确但改写正文仍含错误比较句（c3 .553584 不> .57），`comparison_inequality_mismatch`→SF `correction_evidence_reference_failed`（语言边界，非 §14.199.9 回归）。
  - **16快（A3）**：16/16 接受，0 SF，10/5/1（acc 62.50%；历史子集 8/6/2）；Real .4286/.75/.5455（历史 .375/.75/.5），Fake .875/.5833/.7（历史 .8333/.4167/.5556）；改善 4829（Real→Fake 正确）、f68a（Uncertain→Fake 正确），无正确性回退；工具顺序仅 a0f2、8e9b 变化，总调用25、PIM0 延续；60fed `available_tools_claimed_exhausted` 检出纠正接受。
  - **16深（B2）**：16/16 接受，0 SF，9/5/2（acc 56.25%；历史 8/5/3）；Real .4286/.75/.5455（历史 .3333/.5/.4），Fake .8571/.5/.6316；局部 TP4/FP0/FN4/TN5，P1.0/R.5/F1.6667（历史 TN4/F1 .6667，局部弃权6→5，定位 hit4/8=.50，bbox .356/mask .332）；a0f2 改进正确（Uncertain/Uncertain→Real/Not tampered，局部 TN+1），其余15总体不变；PIM 8/16（历史10/16），总调用40（历史42），首调仍全PROBE；379ce 报告残留经1次 extra-final-only 改写接受，4829 标签冲突修正，60fed `.621` 真误归属修正，a0f2/f68a/8e9b certainty 修正，f87b/bd726 未测局部判断被阻止后补测；forced0/budget0/extra-final1，报告16/16逐字保留、synthesis 16/16。
  - **工程/成本**：40条协议违规0、重复/无效动作0、不可用/失败工具0、预算耗尽0、强制结案0、BG-01 stale0；格式重试/截断仅3f2d 1/1（历史同）；PIM 10次真实缓存命中但遥测误标 false 10（KNOWN #7）；token：Stage1 743,574/18,547、16快 511,462/8,265（历史 505,593/8,427）、16深 1,632,277/30,018（历史 1,773,535/32,073）；耗时和 1402.593/1224.531/2756.819s（历史 1402.887/1300.112/2750.125s）；批次峰值 VRAM 47.942/35.486/47.942GB（16快单条36.08）。
- **01–05 验证**：01 `fabricated_expert_result` 0次未见系统性复发；02 `misattributed_field` 仅1次真阳性（deep16 60fed）修正，无cd2c类误报；03 `fabricated_value` 0次、`<0.02%`不误报，310b为真实 inequality/语言边界；04 定位反馈在6536/aa470/b82d/379ce生效无SF；05 权限审计 permission_refusals=0、互斥动作句0，e292正常重测正确；06 未改保留。
- **全量测试**：CPU-only `pytest -q` **2411 passed, 6 skipped, 2 warnings in 71.94s**（`analysis/full_pytest_14199_10.log`，EXIT 0）；无新增真实失败；快/深隔离与配置一致性通过。
- **验收**：按用户本轮“工程稳定性”口径通过：无新增真实测试失败、01–05不系统性复发、无严重协议/预算/静默标签/证据投递错误、A3/B2稳定执行无系统性退化；不要求8条全恢复或小样本精度提升，310b及模型错误/弃权/证据采纳/语言边界等统一记录 KNOWN_ISSUES 后继续。下一步 §14.199.11 合并 main 并冻结正式 Base（`BASELINE.md`），不启动2000图准备/评测/SFT。


### §14.199.11 正式 Base 冻结与合并 main（2026-12-26，基于 `ff2f5370` 运行时，合并提交 `4c3b64fa`）

- **合并前核对**：实验分支 `codex/controller-objective-validation-fix` 提交 `4567d374`（40会话真实产物/分析/脚本）+ `1cf27d9b`（plan/KNOWN_ISSUES/CONTROLLER_AUDIT/operation_log 文档），已推送 `origin/codex/controller-objective-validation-fix`（`ff2f5370..1cf27d9b`）。`git fetch origin main` 得 `origin/main=e2ee3d4f`（baseline-14.196）；本地 `main=d991553b` 为 origin/main 的直接后继（仅多一个历史 operation log 文档补记提交，无代码/数据改动），工作区仅保留既有未跟踪 `dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222`。
- **待合并内容审计**：`origin/main..HEAD` 共 694 个文件（含 §14.197–§14.199.10 运行时修复、测试、历史实验分析/工作台/报告与本次小样本回归）；扫描确认**不含** `dataset/` 原始数据、模型权重（`.pth/.pt/.bin/.safetensors/.onnx/.ckpt`）、缓存二进制（`/maps/`、expert_cache 内文件）、压缩包、图片、`__pycache__/.pyc`、临时文件或意外嵌套目录；历史实验 JSON/JS 报告与日志文本保留。未创建 PR。
- **合并**：`git checkout main`（保留未跟踪目录）；`git merge --no-ff codex/controller-objective-validation-fix` 无冲突，生成合并提交 `4c3b64faacdb228963dfb6b802eea6a866311fd0`（父 `d991553b` + `1cf27d9b`）；不删除实验分支与历史产物。
- **合并后检查**：`sft_data/final_base_freeze_14199_10_20261226/analysis/merge_config_check_14199_11.json`（ok=true）：合并提交/父核对通过；`*.py`（排除 scripts/tests）相对运行时 `ff2f5370` 无改动；694 文件审计无原始数据/权重/缓存二进制/临时文件；提示词/初始/synthesis 哈希 `all_match_14199_7=true`；模型/推理/开关/配置/加速 profiles 与冻结值一致；**合并后 CPU-only 全量 `pytest -q`：2411 passed, 6 skipped, 2 warnings in 72.04s（EXIT 0）**（`analysis/full_pytest_after_merge_14199_11.log` 本地 ignored，摘要入 JSON）；快/深隔离与 40条 trace 一致性通过。
- **BASE 文档**：根目录新增 `BASELINE.md`，记录运行时提交 `ff2f5370`、实验分支 `1cf27d9b`、合并提交 `4c3b64fa`、Qwen3-VL-8B-Instruct Base `0c351dd0`（无 LoRA/不 Thinking/BF16 greedy）、vLLM 0.35.0、A3/B2 设计/调用/结案/开关、PROBE/TruFor/PIM 版本权重哈希与阈值、模型轮次6/专家5/格式重试2/extra-final-only与强制结案权限、提示词/初始/synthesis 实际哈希（sha16+sha256）、JPEG-q95 长边2048/总像素2,359,296/一次性编码/匿名输入/sample_id hash/缓存规范、§14.199.8 修正指标口径、历史260图成绩（A1 168/A3 174/B0B2 165 等）、§14.199.10 小样本真实回归三组独立成绩（8专项 6/8、16快 10/16、16深 9/16；不混用为260成绩）、KNOW_ISSUES 1–9暂缓局限与后续方向。
- **文档更新**：`KNOWN_ISSUES.md` 新增 §14.199.10/11 总账（保留历史编号；01–05已修并真实验证，06未改暂缓；已完成工程能力与9项暂缓清单）；`CONTROLLER_AUDIT.md` §31/§32；本 §14.199.11；`claude_operation_log.md` §14.199.11（含真实时间）；`BASELINE.md`。`origin/main` 推送与远端回读见最终提交日志/最终回复；停止点：正式 Base 冻结完成，不启动2000图准备/评测、新策略实验或SFT。

- **提交/推送/停止点**：运行时 `ff2f5370`；实验分支 `1cf27d9b`（origin 同步）；main 合并 `4c3b64fa`；BASELINE.md/§14.199.11 文档提交 `2a6f6d0c`；`git push origin main` 成功（`e2ee3d4f..2a6f6d0c`），`git ls-remote origin refs/heads/main` 回读 `2a6f6d0c5333d98f228e0cb4cee40a0e372ac546` 与本地一致，`refs/heads/codex/controller-objective-validation-fix` 回读 `1cf27d9b00f73009ebaecfb67d5f68bf18a91886` 一致；未创建 PR，实验分支/历史结果/未跟踪 pilot50 目录保留。§14.199.10/§14.199.11 完成，正式 Base 冻结完成；**停止点**：不启动 2000 图数据准备/评测、不开展新策略实验和 SFT。


### §14.200.1 云端数据集全面盘点及2000图评测可行性分析（2026-12-26，新分支 `codex/benchmark2000-inventory`，基线 main `a6138164`）

- **范围/边界**：从最新 `origin/main` `a6138164` 新开分支 `codex/benchmark2000-inventory`；核对 `BASELINE.md`（运行时 `ff2f5370`、合并 `4c3b64fa`）确认正式 Base 完全不变。本轮只做云端库存盘点、归档/LMDB/Parquet元数据离线检查、历史重叠隔离分析和配额规划；**未下载新数据、未解压转码、未正式选样/冻结样本、未运行模型/专家/SFT、未改运行时代码或Base、未合并main**。
- **库存结果**：`/root/autodl-tmp/innovation_project/dataset/` 及工作树/`/root/autodl-pub`/缓存等实际发现 **20个独立可读数据集/资产 + 6个缺失目标数据集（CASIA v1+、DSO-1、NIST16、TGIF、TGIF2、SynthWildX）**；原始图像/资产文件合计 **128,848**（含配对变体、参考图、DocTamper 50k等；不含mask），disk约51.9GB。核对关键点：GenImage 8000fake+1000real/q95派生；Synthbuster本地63fake+1000 real（real_RAISE_1k SHA匹配；与Korus共享12 RAISE stems，63 fake无重叠）；Chameleon 26033 JPG（14863R/11170G，zip可读未解压）；WildRF full 5613 + test_only 2503精确副本（原生社交）；AIGI-Bench本地仅112（56R/56G子集，4生成器）；AutoSplice 2273底图/1710 forged base/3621 variants/1710 masks（全部底图在历史SFT candidate/dev/eval池）；COVERAGE 100 pairs/300 masks；Columbia 183auth/180splc/728 edgemask JPG（弱mask）；Korus SHA256 VERIFIED/220 pairs/3级GT；IMD2020 414 originals+2010 edits+2010 masks（未见额外缩放训练副本）；CoCoGlide 512 triples（COCO val2017真实+GLIDE inpaint=T，非E）；OpenForensics Val 7308（9 Real-only/7299 fake-face，15345 polygon/json）；FFHQ-FM GAN 1402（652T/750R）、Diffusion 400（200T/200R，pristine全0 mask，共享354 FFHQ IDs）；CORD 100 parquet仅观察无tamper truth；DocTamper LMDB 50,000/50,000 masks全量扫描解码512×512非零0错误（全T无R）；AIForge-Doc-v2 3066 pairs/6132 images（metadata/page_group3035，6 duplicate test页）；FakeFlickr 23 TAR/1000 source groups/6000 CSV rows全引用有效（R/G/T/E共享source，E4000 variants，mask3000）；EditBench生成子集120 pairs（历史用60，剩60）；MNW 1100（100R/1000G，DIV2K共享，无配对真值）。工作树重复/派生资产（AutoSplice_q95/GenImage_q95/mnw_div2k、pilot50/eval30/eval80/eval260/200preview）不重复计为新原始库存。
- **隔离/来源关系**：扫描180份历史manifest/truth/inputs/plan/audit与明确eval sets；`isolation_summary.json`记录direct overlap与SFT划分；GenImage严格减direct1198+SFT train8529后剩47（28G+19R；旧split no_known_use仍8024，需用户确认口径）；AutoSplice减direct229+SFT train1956后剩193 bases（146 forged；若candidate val也保留仅剩1）；Korus/Synthbuster 12 RAISE共享；FFHQ GAN/Diffusion 354共享；FakeFlickr/FakeFlickr source共享；GenImage Real池8 generators共享；AIForge page_group；CoCoGlide/MNW与COCO/DIV2K公共库重叠；Chameleon/WildRF无source/hash、未重算感知哈希（任务边界）。
- **配额可行性与建议**（`quota_feasibility.csv/json`、`quota_summary.csv`、`missing_datasets.csv/json`、`BENCHMARK2000_PLAN.md`）：目标2000=400（R200/G200）+600（R250/T350）+1000（R350/G200/T300/E150）=R800/G400/T650/E150。严格隔离未替补原始缺口：M1 33（GenImage 47/80）、M2 180（CASIA80+DSO60+NIST40）、M3 100（TGIF2等），总313。推荐本地替补/调整后残余0：M1补33（WildRF21R+Chameleon12G）；M2补180（IMD+40R+20T、CoCo+20R+40T、Korus+60T）；M3 AutoSplice/TGIF 150→50（R20/T30）+未见扩展100（R40：Chameleon/WildRF/Synthbuster；T60：CoCoGlide/Korus），TGIF2 100以未见G100替补（Chameleon50+WildRF30+Synthbuster10+AIGI10）；EditBench剩余60 E+FakeFlickr90 E满足E150（FakeFlickr source使用190：bucket R30/G40/T30/E50 + E专项40）；人脸150、文档150均R60/T90；网络传播100=WildRF R40+G60；困难真实100=7未见来源base不重复R100。跨域完全未见来源=400（7个未用数据集），可选将FakeFlickr非E R/G/T100替换未见来源升至500（E90保留）。原始总缺口313仅在无替补/不调整时存在；跨域≥400未见需接受AutoSplice/TGIF缩减与未见扩展。明确哪些源缺真值/对照：CORD只观察，Columbia弱mask，OpenForensics polygon，DocTamper无R，Synthbuster/AIGI本地子集，AutoSplice全源历史池，Chameleon/WildRF/FakeFlickr无内容标签等。
- **内容/年代**：`content_era_summary.json`区分精确元数据统计（FFHQ+OpenForensics人脸隔离后R≈932/T≈8106；AIForge+DocTamper文档exact R3048/T53030；CoCoGlide 73类；EditBench object/writing/scene精确；AIForge receipt/form）与估计（未标注大数据池）。R/T人脸文档与自然/建筑/商品池充足；风险：G人脸80/G文档40及E人脸30/E文档10无元数据保证，需§14.200.2预览确认；跨年代原始库存充足，但严格配额不下载时2000–2009仅Columbia60<100、2010–2016约180<300、2017–2021约240<350，其余2022–2026充足；年代为二级目标需后续年度分配/更多分配IMD/OpenForensics/Korus或获取CASIA/DSO/NIST，不擅改主配额。
- **存储结论**（`storage_estimate.json`）：当前`/root/autodl-tmp`可用仅 **5.79GB**/250GB（dataset约51.9GB），未清理任何数据。由eval260实测（标准化images71MB、expert_cache2.0GB+measurements251MB、fast_A3 223MB、deep_B0B2 565MB、review约80MB+zip43MB）推算2000图×七组（A–G）+输入+缓存+工作台+分析：**现实31.7GB/保守50.0GB**，建议可用≥65GB；当前明显不足，需先扩容/释放约50–60GB再进入2000图准备与七组评测（只做Base两组仍需约26GB，仍超现5.79GB）。
- **产物/预览**：`sft_data/benchmark2000_inventory_14200_1_20261226/` 下 `inventory.csv/json`、`isolation_summary.json`、`quota_feasibility.csv/json`、`quota_summary.csv`、`missing_datasets.csv/json`、`storage_estimate.json`、`content_era_summary.json`、`doctamper_mask_scan.json`、`inventory_run.log`、`scripts/`；根目录 `BENCHMARK2000_INVENTORY.md`（表1+表3+核实+隔离/内容/存储）与 `BENCHMARK2000_PLAN.md`（表2+替补/未见400/500+内容年代+进入§14.200.2条件）；轻量预览 `preview/index.html`（21卡、20可读数据集各抽样原图/编辑图/掩码或叠加、87缩略图，紧凑布局）与`preview/manifest.json`，本地可下载ZIP `BENCHMARK2000_INVENTORY_PREVIEW_14200_1.zip`（0.96MB，sha256 `541f132bc43370d6ff34110d853e973e4e8423e21bee34747f7c879fa2f2a9b1`；assets/ZIP不提交Git）；预览抽样非正式选样。未修改任何原始数据集；未启动§14.200.2、未冻结样本。
- **停止点**：§14.200.1盘点/可行性完成，等待审核；不正式选样/冻结、不改Base、不下载/转码/解压新数据、不运行模型/专家/SFT、不合并main。


### §14.200.2 2000图正式评测集分层选样、候补准备与审核工作台（2026-12-26T17:48:52+08:00，基于 `codex/benchmark2000-inventory`，Base 运行时 `ff2f5370` 未改）

- **范围/边界**：仅数据准备；保留正式 Base/鉴伪管线/提示词/专家/指标不变；未冻结测试集、未运行任何鉴伪模型/专家推理、未开展SFT、未合并main。正式候选2000+候补200全部完成，等待用户审核。
- **Stage0 CASIA/环境**：`dataset/CASIA/CASIAv1.zip`（Au800/Modified Tp921/Original Tp921）+ `CASIA 1.0 groundtruth.zip`；外/内ZIP CRC无坏成员、全图/全掩码解码0错误；Original Tp与Modified Tp同一批内容（888同basename字节一致+33文件名修正映射字节一致，不重复计）；GT 920掩码（1张缺掩码篡改图排除，1张3个中间像素掩码按>127归一），可用R800/T920（CM459/Splicing461）；对Au base差异富集验证空间对齐（min1.381/median300.749）；选样按base/donor双唯一隔离（正式R30/T50 CM25/Sp25；候补R3/T5 CM3/Sp2）。WildRF云上实际仅test_only 2503（更正§14.200.1 full5613）；磁盘当前可用62.11GB。
- **选样结果**：正式 400（R200/G200）+600（R250/T350）+1000（R350/G200/T300/E150）=2000（R800/G400/T650/E150）；候补40/60/100=R80/G40/T65/E15。实际18个数据集组（Synthbuster/RAISE-1k合并计；拆Synthbuster/RAISE为19底层来源）：GenImage47、Synthbuster/RAISE-1k120、CASIA80、COVERAGE60、FFHQ-FM-Diffusion20、FFHQ-FM-GAN110、AIForge-Doc-v2 120、DocTamper30、OpenForensics100、EditBench56、FakeFlickr244、Korus140、IMD2020 130、CoCoGlide170、WildRF251、AIGI-Bench90、Chameleon172、Columbia60。候补16源：WildRF26/Chameleon19/FakeFlickr30/CoCo17/IMD14/Korus14/SynthRAISE13/AIForge12/FFHQ-GAN11/OpenForensics9/AIGI9/CASIA8/COVERAGE6/Columbia6/DocTamper4/FFHQ-Diff2。
- **替补/调整**：AutoSplice按“所有已知SFT训练/验证/候选/教师/LoRA”严格口径direct229∪候选池2173覆盖2272/2273 base仅剩1，整源排除，50配额由FakeFlickr R20/T30替补；EditBench verification-5排除4剩余样本（EditBench60→56，FakeFlickr E专项40→44，E总150不变）；GenImage严格47全用（old_split=test,no_known_use=true,usage_flags=[]），GenImage候补R3G2由WildRF替补；OpenForensics仅9 Real-only全正式，候补R1由IMD替补；其余用户配额保持。M3历史未见数据集来源精确400（另600为已见数据集新样本，分开记录）。
- **黑名单/隔离**：排除348候选：Chameleon real含GenImage Real全部1000 UUID（样本池95）、FakeFlickr52全图/近满mask、CoCoGlide5全图mask、IMD重复original文件夹50+原始图簇1、WildRF raw重复簇75、Synth RAISE3、Columbia历史dev新增25+正式近源对1、FFHQ跨变体历史union22、OpenForensics历史近重复15、EditBench verification4。选后2200：一致性0失败（MAE mean0.3272/max3.9147）、掩码文件0失败、raw/std重复组0、formal-reserve近重复0、历史18405参考精确意外0、同源47条为GenImage严格隔离test参考；疑似近重复3张AIForge XFUND模板文档待人工（历史pHash14/内部pHash2，MAE7.23），未自动判重。
- **内容/年代/分布**：内容实际对目标：人物580/400、文档370/350、自然436/350、建筑223/300、商品368/300、活动23/300；仅686/2000元数据确认，1314自动预分类（ExtraTrees OOF66.74%，活动召回0），多数低置信度待人工，不强行凑配额。年代140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127）为固定配额结构性偏差。掩码正式800：exact binary380、3level90、request-region210、polygon rasterized91、weak boundary29（Columbia弱边界，非精确）；bbox/mask IoU适用771；面积小142/中395/大234/weak29，多区域203/单597；无≥95%掩码，≥80%的7张待人工。候补80掩码：binary40/3level8/request20/polygon9/weak3；适用77。
- **自动化待人工**：正式532（内容低置信520、≥80%大掩码7、疑似近重复3、very_dark2、非文档very_bright1）；候补57（内容低置信57）；自动pass/notes/needs_human=正式746/722/532、候补68/75/57。人工审核初始0，由工作台localStorage保存；自动与人工分别记录。
- **产物**：`dataset/benchmark2000_v1_candidate/` 含 README、inputs.json(仅sample_id/image/batch/order，100批×20平衡4M1+6M2+10M3且R8/G4+T/E 50批T7E1+50批T6E2)、truth.json、images2000、masks800、reserve(200/80+inputs/truth)、manifests(candidate/reserve manifest.csv/json、preprocessing_manifest.csv、isolation_report.json、distribution_summary.csv/json、mask_validation_report.json、review_status.json、batches.json、workbench_summary.json)、offline/source_provenance.json、analysis、review；静态离线工作台 `review/workbench/index.html`（7590 assets，2200卡，筛选/搜索/大图/mask/overlay/crop/参考并排；localStorage+JSON/CSV导入导出；同类候补建议替换）与ZIP `review/benchmark2000_review_workbench_20261226.zip`（385,904,007 B，SHA-256 `021c5aef67a88ada1f15044d831e10e56fa0c6b0abb0ad2ccfba9f98794b5787`），Node逻辑+DOM stub验证PASS。轻量脚本/统计在 `sft_data/benchmark2000_selection_14200_2_20261226/`（原始图片/掩码/工作台assets/ZIP不入Git）；根报告 `BENCHMARK2000_SELECTION_REPORT.md`；更新 INVENTORY/PLAN/KNOWN_ISSUES/operation_log。
- **磁盘**：当前可用62.11GB；候选目录约1382.4MB；七组评测现实31.7GB/保守50GB，可覆盖但保守余量约12.1GB，建议保持≥65GB。
- **停止点**：§14.200.2 数据准备完成，等待用户审核；不冻结测试集、不运行模型/专家/SFT、不合并main。


### §14.200.3 本地视觉预审同步、额外同源去重、候补补齐与正式2000图测试集冻结（2026-12-26T19:03:33+08:00，分支 `codex/benchmark2000-inventory`，Base `ff2f5370` 未改）

- **范围/边界**：仅完成数据冻结；未启动MLLM/专家推理/七组评测/SFT，未修改鉴伪策略/管线/提示词/专家/指标，未合并main，正式Base保持§14.199.11（`ff2f5370`/main `a6138164`）不变；冻结后停止等待下一步。
- **决策包/视觉预审**：验证`dataset/benchmark2000_local_decisions.zip`（CRC OK；resolved20 manifest_sha256=candidate `8777445e…f1af` / reserve `5564f65e…87ce` 匹配；resolved2200 2200行 sample_id/role/truth匹配；20决策文件SHA-256匹配且dataset/truth/role匹配）；全部2200按sample_id同步本地视觉预审分类（原自动分类保留于`auto_content_*`；视觉预审于`content_*`/`visual_pre_review`；20决策于`delegated_decision`）；正式最终视觉分布严格=人物468/文档218/自然332/建筑336/商品311/活动335（用户认可分布）；候补最终人物49/文档20/自然30/建筑30/商品29/活动42；auto→visual变化1184；内容调整不改R/G/T/E/overall/local真值、掩码、sample_id。
- **20项决策**：16正式替换（AIForge-Doc-v2 xfund_01059→reserve AIForge xfund_01154 6e5513db；DocTamper FCD_835/FCD_1522→reserve DocTamper 3496dc83/4a929431；Columbia 9R+4T→按同内容/同数据集优先：Columbia#2199/CoCo/COVERAGE/Korus/CASIA/IMD/raw等）；3张IMD2020（099915fb/e369cea0/722fdb68）保留原图/原GT/overall/local分类，bbox/mask IoU不进入主要定位指标并单列观察子集；1张候补#2194停用并补齐；全部applied。3个decision preferred（#1988/#1995/#1990）因自身属额外Columbia camera2 donor复用被严格去重覆盖，原因已逐项记录。
- **Columbia组件级同源复核**：180 splc背景对auth tiles直接像素匹配180/180（median≤2），camera2 patch SIFT匹配175/180（5张低纹理、均未入选）；最终Columbia42张（正式39=25R+14T，候补3R）使用56个auth-tile全部全局唯一，最终14T两两SIFT≥40 inliers=0；在20项决策外额外移除13正式（12T+1R）：地砖背景两组（canong3_02_sub_07保留preferred#1982移除#1978；canong3_02_sub_09保留#1979移除#1980/#1991、候补#2197停用）；donor kodakdcs330_02_sub_01组保留#1973移除#1976/#1977/#1988；donor kodakdcs330_03_sub_01组保留#1981移除#1987/#1992/#1994/#1995、候补#2198停用；donor canonxt_05_sub_04组保留#1974移除#1990；donor kodakdcs330_01_sub_01组保留#1985移除#1999；正式R#1964(canonxt_08_sub_04)与T#1996 camera2 donor同源→保留T，候补R#2195(canonxt_08_sub_05)与T#1972 donor同源→停用候补。同物理场景不同相机/tile不一律排除（无exact auth-tile复用）。AIForge最终131张6对SIFT≥60均为同模板/logo/栏目（不同填写内容，保留披露）；DocTamper最终35张0对（候补补齐原筛候选FCD_000000002与正式FCD_000000539 206 inliers/0.703同版面，冻结前改用SCD_000016841，最大4 inliers）。
- **替换/候补补齐**：正式29替换=16决策+13额外去重；22来自原候补升正式、7原始池新raw（Columbia R文档/公告栏4、CoCoGlide T食物3）；候补停用4（1决策+3额外）、升正式22、补齐26原始raw（M2R8/M2T15/M3T3）；最终候补仍200；正式/候补模块/真值配额保持（正式400/600/1000=R800/G400/T650/E150；候补40/60/100=R80/G40/T65/E15）；100批×20原位batch/order与模块/真值模式保持；新增raw33（正式7+候补26），T21全部掩码叠加/bbox对齐视觉检查；正式替换均按槽位视觉内容匹配，最终正式内容分布不变；数据集分布正式：WildRF251/FakeFlickr244/CoCoGlide178/Chameleon172/Korus142/IMD2020132/AIForge120/SynthRAISE120/FFHQ-GAN110/OpenForensics100/AIGI90/CASIA83/COVERAGE66/EditBench56/GenImage47/Columbia39/DocTamper30/FFHQ-Diff20；历史未见来源正式1168/候补129（≥400）。
- **验收（2200重跑）**：标准化一致性0失败（raw SHA重读/std SHA/尺寸/方向全部通过；MAE_128 mean0.3367/max3.9147）；mask文件0失败；raw/std重复组0；内部近重复0、formal-reserve0；历史18405参考精确意外0、同源47条为GenImage严格隔离旧test split（口径不变并披露）；历史疑似近重复6行=1张AIForge模板`36a46eaa56aab417cd3a`标待人工；source_id/source_key/base_group/donor_group重复组均0；Columbia auth-tile重复0；匿名inputs字段仅sample_id/image/batch/order（reserve仅sample_id/image/reserve_order），标签泄露违规0；GenImage47 sample_id与final SHA不变。正式800掩码=binary393/3level92/request210/polygon91/weak14；候补80=binary45/3level6/request20/polygon9；七类口径：总体/局部分类2000（候补200）、直接像素485、请求区域210、polygon91、Columbia弱边界14、IMD观察3；主bbox/mask IoU实际分母正式783（=800-weak14-IMD歧义3）、候补80；IMD3只进观察子集；自动待人工正式11（mask≥80%7/very_dark2/very_bright1/near_dup1），候补0。
- **冻结产物**：`dataset/benchmark2000_v1/`（images2000、masks800、reserve/images200、reserve/masks80、manifests、offline/source_provenance.json、analysis、review、inputs.json、truth.json、reserve/inputs.json、reserve/truth.json、BENCHMARK2000_FROZEN.md、SHA256SUMS 10838条校验通过）；原候选目录`dataset/benchmark2000_v1_candidate/`保留；关键hash：candidate_manifest.csv `f87616e8…4132`、reserve_manifest.csv `ed744fb1…166b4`、truth.json `d6dc2524…d770`、inputs.json `99a5afcb…851a`、isolation_report `c1e635d1…e8d6`；审核工作台 `review/workbench/`（7717 assets，含59张before对照图）+独立ZIP `review/benchmark2000_frozen_review_workbench_20261226.zip`（388,187,797 B，SHA-256 `a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`）；工作台新增替换前后对照/变更筛选/定位口径筛选/冻结状态/最终分布/定位口径面板，保留本地视觉预审与决策依据；Node逻辑+DOM stub验证PASS；旧候选工作台/ZIP保留。
- **脚本/分析**：新EXP `sft_data/benchmark2000_freeze_14200_3_20261226/`（scripts含columbia_source_map、stage0决策校验、stage1计划、stage2新增raw标准化、stage3冻结组装、stage4隔离、stage4 extra SIFT、stage4c near flags、stage5工作台、stage6文档+校验、Node验证脚本；analysis轻量报告；work保留池映射/计划/新std等，未入Git）；根文档更新 `BENCHMARK2000_FROZEN.md`（新增）、`BENCHMARK2000_PLAN.md`、`BENCHMARK2000_INVENTORY.md`、`BENCHMARK2000_SELECTION_REPORT.md`、`KNOWN_ISSUES.md`（KI-14200.3-01..08）、`plan.md §14.200.3`、`claude_operation_log.md`。
- **残留/停止点**：AIForge模板1张历史疑似近重复+6模板对保留待人工；Columbia5张未入选低纹理patch未唯一映射；request/polygon/weak/IMD子集语义独立披露；候补不计正式成绩；大型资产云端不入Git；本轮仅冻结，不启动模型/专家/七组/SFT/合并main；完成停止等待下一步。


### §14.200.4–§14.200.8 冻结2000图七组正式横向评测计划（2026-12-26T21:00:39+08:00，分支 `codex/benchmark2000-inventory`，Base `ff2f5370` 不变）

- **目标/顺序**：对 `dataset/benchmark2000_v1` 2000张冻结测试集按 A→B→C→F→G→D→E 顺序完成七组正式评测（A PROBE、B TruFor、C PIM 单专家；F 自主快判A3 fast_batch_c6；G 自主深判B2 vLLM c4+Prefix Cache+batch-invariant；D 固定PROBE→TruFor；E 固定PROBE→TruFor→PIM；D/E/G共用B2深判MLLM、证据表达/候选/校验/预算/报告与独立synthesis；D工具池probe+trufor、E三工具，因工具池不同的必要提示差异单独记录）。候选200不参与；不依据模型换样；只读匿名inputs，真值离线按sample_id关联。
- **独立目录**：`sft_data/benchmark2000_formal_14200/`（config/manifests/expert_measurements/expert_cache/fast/deep/analysis/review/logs/progress）；大型输入、专家raw cache、records/traces、工作台assets留云端；Git提交scripts、轻量配置/清单/统计/报告/文档。
- **§14.200.4 环境/冻结核对**：核对 BASELINE.md、BENCHMARK2000_PLAN/FROZEN、plan§14.142/166/199.7–11/200.1–3、KNOWN_ISSUES；核对提交/分支/Base与冻结文件SHA（candidate_manifest f87616…4132、truth d6dc…d770、inputs 99a5…851a）、A3/B2/synthesis prompt sha16、Qwen model/revision、PROBE/TruFor/PIM权重SHA/阈值、vLLM 0.35.0/cgroup/GPU/磁盘、既有200/260评测脚本；保存配置快照。使用冻结batch001二十张完成A→B→C→F→G→D→E全流程验证（输入一致/缓存无GT泄露/固定调用顺序次数/证据包与报告/快深隔离/records+traces/统计脚本/资源与预计时间/断点续跑）；通过后保留首批结果并自动继续。
- **§14.200.5 ABC单专家**：新建共享 `expert_cache/trufor_raw,pim_raw`、`expert_measurements/probe_cache.json` 与 A/B/C 逐批输出；A 2000 PROBE图级分数；B 2000 TruFor图级/异常图/可靠性图/候选；C 2000 PIM响应图/候选；记录真实冷启动耗时/权重与缓存键，不泄露未调用专家；完成覆盖/缺失/哈希/尺寸/缓存校验与阶段报告。
- **§14.200.6 FG自主Agent**：F 100批×20 fast_batch_c6（A3, tools=probe,trufor,pim, first_look/fast last_check/candidate_exclusion off）；G 100批×20 深判B2 vLLM c4+cache+batch-invariant（deep LAST CHECK/candidate_exclusion on）；逐图保存真实model inputs/outputs/tool calls/evidence/candidate refs/turns/stops/validation/retries/budget/synthesis/cost；阶段报告与逐图结果。
- **§14.200.7 DE固定专家**：D固定调用probe→trufor各一次（工具池probe,trufor；不允额外/重复/PIM调用），E固定probe→trufor→pim各一次（工具池三工具）；随后同一B2 MLLM综合并独立synthesis，证据/候选/校验/预算/报告机制与G一致；程序注入固定动作与真实MLLM调用分开记录；校验调用次数/顺序/缓存证据一致。预计D 4000次、E 6000次正常调用，异常/重试/未执行单列。
- **运行/监控/提交**：后台可持久化、按批原子写 progress.json/txt/jsonl、各组日志、完成/失败清单、累计指标、GPU/磁盘/ETA；轻量 `scripts/show_benchmark2000_progress.py` 与可选HTML。每完成10批快照摘要；每组完成后阶段报告、提交推送；对正常误判/Uncertain/格式或系统失败如实记录不重跑；遇到OOM/服务故障/证据缺失/配置漂移/磁盘不足保存现场暂停受影响阶段。预估以首批实测校正。
- **§14.200.8 最终分析/交付**：复用 `scripts/eval_metrics_confusion_14199_8.py` 修正口径，计算总体/局部/定位（主bbox/mask IoU分母783、直接像素482、request210、polygon91、Columbia弱边界14、IMD歧义3观察）及模块/18数据集/RGTE/内容/编辑/生成器/年代/面积/掩码类型/历史未见/强弱证据分组；七组配对比较（McNemar精确检验+95%CI，F1/IoU配对bootstrap）、Agent行为与证据采纳、成本/缓存/并发；生成 BENCHMARK2000_REPORT.md、EXECUTIVE_SUMMARY.md、summary.json、各类metrics CSV、per_image_wide/long、paired/localization/adoption/failure/cost、代表性案例与2000图七组审核工作台+独立ZIP+SHA校验；更新 plan/KNOWN_ISSUES/claude_operation_log，提交推送并回读远端HEAD；不合并main、不SFT、不裸MLLM/外部模型实验。

### §14.200.4 首批20张七组工程验证结果（2026-12-26T21:43:00+08:00，PASS；Base `ff2f5370` 未改）

- **环境/冻结核对**：`dataset/benchmark2000_v1/` frozen hash全部一致（candidate_manifest/truth/inputs）；运行时相对 Base `ff2f5370` diff为空；模型 Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy 非Thinking；vLLM 0.35.0；prompt哈希 A3 `de043e128315ba4f`/B2 `21814714f746a70f`/synthesis `aad42ae1eeb5f3dd`/D工具池 `d27816b5b249486c`；权重SHA全部一致；GPU RTX4090 48GB；磁盘余量60.28GB，首批估算全程约21.49GB，余量约38.79GB。
- **首批运行（batch001 20张，A→B→C→F→G→D→E）**：A 20/20（wall30.7s）B 20/20（13.5s）C 20/20（8.0s）F 20/20（254.6s）G 20/20（711.3s，vLLM c4）D 20/20（412.9s，固定PROBE→TruFor，fixed_verified20/20）E 20/20（590.9s，固定PROBE→TruFor→PIM，fixed_verified20/20）；全部failures=0。PIM遥测cached=False但实际命中（G 2/2、E 20/20计时远低于冷启动均值0.371s）复现KI-14199-7-01，评测层以实际缓存文件+耗时验证，不改运行时。
- **工程校验（`analysis/batch001_validation.json`）**：`all_passed=true, errors=0, warnings=0`。七组输入sample_id/顺序/路径一致；A/B/C缓存20/20完整且无GT/数据集泄露（leakage hits=0）；F/G/D/E复用缓存且同专家证据ID/分数完全一致（60项比较0不一致）；F自主fast prompt/输入匹配、无fixed字段、last_check/fast guard关闭；G自主deep三工具、last_check/candidate_exclusion开；D/E固定调用序列/次数逐条精确、D无PIM；prompt实际trace hash、初始user message hash全部匹配；D/E程序注入固定动作与实际真实MLLM调用分开记录（D 40固定动作/35真实调用；E 60固定动作/40真实调用+39可见非固定轮）；G/D/E独立synthesis正常生成（E 3例因模型正式裁决触发客观证据校验失败，`skipped_invalid_verdict` 如实记录为SYSTEM_FAILURE，不重跑）。统一统计脚本可算总体/局部/定位/弃权/SF/成本；恢复测试7组全部跳过已完成样本、记录字节不变，19/20部分续跑单元测试通过。
- **预计时间**：按实测每批wall×99批，剩余七组约55.6h（F约7.0h、G约19.6h、D约11.4h、E约16.2h，其余A/B/C约1.5h；为串行严格顺序，不含冷启动服务器约46s）。磁盘充足。
- **下一步**：按A→B→C→F→G→D→E启动正式编排后台运行（保留batch001结果不重跑），每批更新进度、每10批快照、每组完成阶段报告与提交推送；最终§14.200.8统一分析/工作台。正常误判/Uncertain/校验失败保留不重跑。

### §14.200.4–§14.200.8 冻结2000图七组正式评测完成与最终交付（2026-12-29，分支 `codex/benchmark2000-inventory`，Base `ff2f5370` 未改）

- **全部完成**：七组正式评测 **14000/14000记录、700/700批**，A/B/C/F/G/D/E 每组均2000/2000、failures=0；batch001工程验证 PASS 且保留不重跑；模型/专家/缓存/证明链与阶段报告完整。
- **总体（正式分母2000，B/C无正式整体裁决不混入）**：
  - A PROBE：Acc=0.6620，Macro-F1=0.6573；B TruFor：局部F1=0.4727（TP286/FP124/FN514/TN1076）；C PIM：仅响应图/候选定位诊断，无整体/局部分类转换。
  - F 自主快判：正式Acc=0.7110、Macro-F1=0.7244（raw Acc=0.7115），Uncertain=73、SF=2；无正式局部裁决。
  - G 自主深判：正式Acc=0.6980、Macro-F1=0.7185（raw Acc=0.7090），局部F1=0.4080，Uncertain=77、SF=37；局部弃权479、局部SF37。
  - D 固定双专家：正式Acc=0.7090、Macro-F1=0.7289（raw Acc=0.7295），局部F1=0.4450，Uncertain=64、SF=45；固定动作/真实调用分离记录（probe+trufor各一次、PIM=0、retests=0）。
  - E 固定三专家：正式Acc=0.6750、Macro-F1=0.7011（raw Acc=0.7140），局部F1=0.5148（四组局部最高），Uncertain=57、SF=128（合法客观证据/引用校验失败如实记为SYSTEM_FAILURE）；固定动作probe→trufor→pim逐条校验。
- **定位（主分母783）**：原始专家响应 B bbox IoU=0.3587/mask IoU=0.3192/hit=0.6871，C bbox=0.2724/mask=0.2174/hit=0.5722；模型最终预测 G bbox=0.1642/mask=0.1395/hit=0.2388，D bbox=0.1865/mask=0.1605/hit=0.2708，E bbox=0.2274/mask=0.1976/hit=0.3729；F无正式局部裁决/无最终局部区域（参考final=0）。直接像素482（含IMD3观察）、request210、face polygon91、Columbia弱边界14、IMD歧义3均在 `localization_analysis.csv` 分列。
- **配对/采纳/成本要点**：F vs A总体Acc 0.711→0.662（rescued68/introduced166，p=0.0）；G vs B局部F1 0.408→0.4727（B高，局部Acc G 0.5015 vs B 0.6810）；G vs D总体Acc 0.698→0.709（p=0.1840）；G vs E 0.698→0.675（p=0.0403）；D vs E 0.709→0.675（p=0.0013）；PIM增量率G=346/389(88.95%)、E=1734/2000(86.7%)；G强证据未采纳41、弱证据过度采纳131、视觉-专家冲突1354；成本实测F每图均值79.32s vs G139.24s，D/E/G/F并发与固定动作/真实MLLM调用分开统计，共享缓存命中率G 0.9735/D 1.0/E 0.9938/F 0.9985；冷专家在线估算与A/B/C实测已写入 `cost_analysis.csv`。
- **交付物**：`sft_data/benchmark2000_formal_14200/` 下 `BENCHMARK2000_REPORT.md`、`EXECUTIVE_SUMMARY.md`、`summary.json`、`metrics_by_group/dataset/domain/truth/breakdown.csv`、`per_image_wide/long.csv/json`、`paired_comparison.csv`、`localization_analysis.csv`、`expert_adoption_analysis.csv`、`failure_analysis.csv`、`cost_analysis.csv`、`representative_cases.md/json`、七阶段报告与全部轨迹/records/专家缓存留云端；2000图七组审核工作台 `review/workbench/`（2000样本、13607文件、6,025,243,680 bytes assets、missing=0、all_assets_verified=true；Node校验29项全PASS）与独立ZIP `review/benchmark2000_seven_group_workbench_20261226.zip`（2,494,741,298 bytes，SHA-256 `e6a8678a21b5d3148eb2acd9b6741090bf1716addb9f05d5511dab1ec0d7cfca`）；大型assets/ZIP/缓存/数据留云端不入Git。
- **验收修正**：最终核对发现 `paired_comparison.csv` 因首行固定表头丢失局部F1与定位IoU字段、macro-F1配对bootstrap CI错误为0；已修复 `wcsv` 并集表头与 `bootstrap_macro_f1_ci`，重跑统一分析与报告（不重跑任何模型/专家），修正后local/定位配对值及95%CI已写入CSV和报告。
- **停止点**：冻结2000图七组正式评测、分析、报告与工作台交付完成；未合并main、未启动SFT、未运行裸MLLM/外部模型；保留E合法SYSTEM_FAILURE 128例、PIM缓存命中遥测KI-14199-7-01、D工具池必要提示差异与既有数据披露；大资产云端保留，不删除历史数据/实验。

### §14.201 冻结2000图 H 组裸 Qwen3-VL-8B-Instruct 单轮对照评测计划（2026-12-29，分支 `codex/benchmark2000-inventory`，起点 `aa168494`，Base `ff2f5370` 不变）

- **目标/范围**：复用冻结 `dataset/benchmark2000_v1/` 2000张（100批×20，R800/G400/T650/E150，候补排除）与既有A–G正式结果（不重跑A–G）；新增 H 裸 Qwen3-VL-8B-Instruct 单轮直接问答：同模型/revision 0c351dd0、Base无LoRA、BF16 greedy seed=0 Thinking关闭、vLLM 0.35.0 `/root/autodl-tmp/vllm_env_14164`、concurrency=4、Prefix Cache、batch-invariant、max_model_len=65536、max_new_tokens=2048；仅原图+固定中文任务，无系统提示/历史/专家/工具/证据/LAST CHECK/纠正/synthesis。独立目录 `sft_data/benchmark2000_h_qwen_14201/`；只新增评测/分析脚本与独立产物，不改Base/不改A–G结果/不合并main/不SFT/不动external_eval。
- **冻结输入/提示与解析**：逐项核对 inputs/truth/manifest SHA 与2000图 SHA；H提示固定版 `h_bare_qwen3vl_zh_v1_20261229`（保存原文+hash，整轮不改）；逐图单次生成保存原始HTTP响应/文本/usage/finish_reason/消息与模板/pixel哈希/图像尺寸；预先冻结解析规则（剥离外围空白+单层代码围栏；严格JSON对象与字段/标签校验；不从report猜标签；不改标签；不重试择优选答案）。主结果formal协议：推理失败、格式错误/非JSON、缺字段/非法标签、截断、标签冲突(local=Tampered且verdict≠Fake)计SYSTEM_FAILURE；另报raw解析值、逐字段可解析率、有效覆盖率、冲突原文单列；定位指标N/A。
- **首批验证与连续运行**：batch001 20张真实单轮生成，验证图像/输入一致、原图送达证据、无额外上下文、单次生成、解析/真值离线关联/统计口径/断点；工程验收不以准确率决定；通过保留首批并自动batch002–100。持久vLLM服务单次加载，逐图落盘、每批原子更新 progress.txt/json/jsonl 与只读进度命令（当前组/批、完成数、准确率/局部F1/弃权/SF、耗时/吞吐/token/GPU/磁盘/ETA），每10批快照+提交推送；断点校验配置/输入哈希/已有记录不覆盖成功结果；仅基础设施故障记录重试；OOM/服务持续异常/空间<8GiB/输入漂移保存现场暂停；完成后释放服务。
- **八组统一分析与交付**：按sample_id连接A–G；核对H 2000唯一ID/100批/配额；沿用§14.199.8修正指标（弃权/SF留2000分母）计算总体Acc/Macro-F1/Balanced Accuracy/P/R/F1/混淆/RealFP/FakeFN/Uncertain/SF/Coverage与局部TP/FP/FN/TN/P/R/F1/局部弃权/两项全对/冲突/覆盖；按模块/18数据集/内容/RGTE/年代/编辑/生成器/面积/历史未见分层；总体H vs A/F/G/D/E、局部H vs B/G/D/E以H为基准统一Δ=对照组−H（列H错对照对、H对对照错、净挽回、弃权/SF变化、McNemar精确检验、配对bootstrap 95%CI，方向明确）；成本对比与H/F/G任务-轮次-后端差异披露；回答裸模型能力/系统净收益/直接识别域/隐性编辑/专家引入错误等研究问题；交付 `REPORT_14201.md`、`EXECUTIVE_SUMMARY_14201.md`、`summary.json`、八组统一指标CSV、分层/逐图/配对/成本/代表案例/原始回答/配置快照与H+七组对照页（复用原图资产，保留原七组工作台原样）；更新plan/log/KNOWN_ISSUES，提交推送并回读远端；不启动I组/外部模型/SFT。

### §14.201 冻结2000图 H 组裸 Qwen3-VL-8B-Instruct 单轮对照评测完成（2026-12-29，分支 `codex/benchmark2000-inventory`，起点 `aa168494`，Base `ff2f5370` 未改）

- **运行与验证**：冻结batch001 20张工程验证PASS（all_passed=true, errors=0：输入/匿名/原图送达/单次生成/解析/离线真值统计/断点记录字节不变/性能全部通过；不以准确率决定）；随后batch002–100自动连续完成，**100/100批、2000/2000记录、failures=0、infra_retries=0**；每图严格1次生成（attempts=1），全部prompt哈希一致 `fb9d7ef8b033e3436bc336ad0dcd0d867353a45d2bd39bae6cfce09ad20f083a`，源图SHA/匿名输入/truth只离线按sample_id关联；服务已释放（GPU 0MiB，server_info status=exited）。
- **H 固定提示/协议**：版本 `h_bare_qwen3vl_zh_v1_20261229`，原文 `sft_data/benchmark2000_h_qwen_14201/config/prompt.txt`；单轮仅1图+固定中文任务，无system/history/tools/experts/evidence/LAST CHECK/纠正/synthesis；解析允许外围空白+单层围栏，严格JSON/字段/标签，不从report猜标签/不改写/不重试；formal SF预先定义为推理失败/截断/格式失败/缺字段或非法字段/标签冲突；定位N/A。运行配置 Qwen3-VL-8B-Instruct `0c351dd0` Base无LoRA BF16 greedy seed0 Thinking关闭，vLLM0.35.0 `/root/autodl-tmp/vllm_env_14164` c4 PrefixCache BI max_model_len65536 max_new_tokens2048；原图处理/模板与G一致（模板sha16 `3636d0f0bd6bef02`）。
- **H 2000正式结果**：解析ok=2000/2000（字段可解析率verdict/local/report均1.0，有效覆盖率1.0，冲突0/截断0/SF0/推理失败0；raw=formal）；总体正式Acc=0.5460、Macro-F1=0.5271、BalancedAcc=0.6141、Real P/R/F1=0.4734/0.9550/0.6330、Fake P/R/F1=0.9162/0.2733/0.4211、RealFP=30、FakeFN=850、Uncertain=28、SYSTEM_FAILURE=0、coverage=0.9860、valid-answer Acc=0.5538；局部 TP/FP/FN/TN=142/216/658/962，P/R/F1=0.3966/0.1775/0.2453，局部弃权28、local SF0，总局部同时正确906/2000=0.4530。定位N/A。
- **八组统一分析（A–G复用原结果未重跑）**：总体对照（方向Δ=对照−H，正=对照更好）：A−H +11.6pp(p=0 CI[9.65,13.55], H错A对342/H对A错110, 净挽回232)；F−H +16.5pp(p=0 CI[14.35,18.75], 441/111, 净330)；G−H +15.2pp(p=0 CI[13.0,17.4], 430/126, 净304)；D−H +16.3pp(p=0 CI[13.95,18.7], 477/151, 净326)；E−H +12.9pp(p=0 CI[10.25,15.75], 547/289, 净258)。局部：B−H acc+12.9pp(p=0) F1 .2453→.4727(+.2275)；G−H acc−5.05pp(p=3.5e-05，因G局部弃权479/SF37)但F1 .2453→.4080(+.1627 CI[12.18,20.12]pp)；D−H acc+6.55pp(p=0) F1→.4450(+.1998)；E−H acc−7.0pp(p=3e-06，E局部弃权308/SF128)但F1→.5148(+.2696 CI[23.21,31.1]pp)。H分层：真值组R .9550/G .4650/E .3667/T .1338；最佳/最差数据集 WildRF .9004 / FFHQ-FM-Diffusion .0；内容最佳自然.6506/最差人物.4808；模块 M1 .6525 > M3 .5260 > M2 .5083。
- **成本/协议差异**：H batch wall合计1836.5s、均值18.365s，单图均值3.4488s/中位3.358s/P90 4.353s/P95 4.608s，吞吐3920.47图/h，tokens in/out均值1223.1/60.7，峰值显存37.37GB；G单图139.24s/吞吐92.9图/h、F单图79.32s。H/F/G差异包含任务/提示/轮次/工具证据策略/后端（F=shared_batch c6非vLLM；H/G均vLLM c4但H单轮无工具/synthesis），不能全归因专家证据。
- **交付物**：`sft_data/benchmark2000_h_qwen_14201/` 下 `REPORT_14201.md`、`EXECUTIVE_SUMMARY_14201.md`、`summary.json`、八组统一指标 `analysis/metrics_by_group/module/dataset/content/truth/breakdown.csv`、逐图对照 `per_image_comparison.csv/json`、配对 `paired_comparison.csv/json`、成本 `cost_analysis.csv`、原始输出 `h_raw_outputs.csv/jsonl`、冲突/失败/代表案例、配置/提示/协议快照、逐批traces/records；独立H对照页 `review_h/index.html` + 增量ZIP `benchmark2000_h_compare_delta_14201.zip`（2,399,479 B，SHA256 f06c573e51d481c086afdc8484877e7ce1691cc0744e931ebe2afc599d213e24；复用原七组工作台图片/掩码/maps/详情，原工作台原样未改；Node校验25项PASS，missing=0）。
- **边界/停止点**：未改正式Base/运行时/提示词（A–G）/权重/阈值；未合并main；未启动SFT、外部模型或I组；未触碰external_eval；大资产/工作台dir/增量ZIP留云端不入Git；历史数据/实验未删除；更新plan/log/KNOWN_ISSUES并提交推送。

### §14.202 冻结2000图 I 组 FakeVLM 外部可解释鉴伪模型正式对照计划（2026-12-29T18:32:20+0800，分支 `codex/benchmark2000-inventory`，起点 `b39b7545`，Base `ff2f5370` 不变）

- **范围/边界**：仅在当前分支新增 I 组 FakeVLM 2000 图正式对照；复用冻结 `dataset/benchmark2000_v1/` 与 §14.200.8/§14.201 指标协议（formal 2000分母，Uncertain/SF计入分母）；不改正式 Base 运行时/提示词/权重/阈值，不改 A–H 历史结果/工作台，不合并 main，不运行 FakeShield，不运行其他外部模型，不做 SFT，不触碰 `/root/autodl-tmp/external_eval/fakeshield`；完成后停止等待审核。
- **外部模型与官方协议**：使用 `/root/autodl-tmp/external_eval/fakevlm/` 既有 `model/`（`lingcco/fakeVLM`，revision `dce9e88df7d1053e72af197c1bd3c61c94089e96`）、`processor/`（`llava-hf/llava-1.5-7b-hf` revision `a272c74`）与隔离 `env/bin/python`；核对官方仓库 `https://github.com/opendatalab/FakeVLM` 的 `scripts/eval.sh`/`scripts/eval.py` 与 FakeClue `test.json` 可获取信息并保存源码哈希；固定官方问题原文 `<image>Does the image looks real/fake?`（不加 system/chat template/解释或格式约束）；官方推理配置 `LlavaForConditionalGeneration`、BF16、`low_cpu_mem_usage=True`、FlashAttention 2、`padding="max_length"`、`max_length=1024`、`truncation=True`、`max_new_tokens=256`、官方 generation_config、`val_batch_size=16`、`workers=16`，每个冻结20图批次按 16+4 推理。先在隔离环境配置并验证 FA2 实际生效；若官方后端不可用或 batch16 OOM，先报告差异，不静默替代官方正式实验配置。
- **数据/匿名与离线真值**：校验冻结 `inputs.json`/`truth.json`/manifest SHA256、2000 图 SHA/顺序/配额/匿名输入与 A–H sample_id 对齐；模型只接收匿名图像与官方问题，真值仅在推理后离线按 sample_id 关联；保存完整 decode、生成段原文、token 数、结束/截断原因、耗时、异常与配置快照。
- **解析与灵敏度**：复现官方标签抽取逻辑（`split('?')[-1]` 等），取消随机猜测兜底，无法解析记 `UNPARSEABLE` 并计入 formal 分母；另做仅对生成文本的独立整词匹配解析灵敏度分析；保留所有解析分歧原文；分别统计正常分类+解释、仅标签、UNPARSEABLE、异常字符/重复、达到256 token上限、推理失败；不额外追问获取解释。映射 R=Real、G/T/E=Fake，仅评图像级鉴伪/解释，不赋局部标签或定位。
- **阶段**：Stage0 环境/权重/官方配置/数据一致性核验；Stage1 首批20图（batch001）真实推理工程验证（图像-输出对应、解析、解释内容、截断、异常字符、显存/耗时/实际配置），通过后保留并自动继续，提交推送；Stage2 batch002–100 逐批落盘/断点续跑/去重/进度/速度/显存/磁盘/ETA，每10批提交推送，磁盘<8GiB或持续异常暂停报告；Stage3 完成 I vs H/F/G 及 A–I 统一分析（准确率、两类 P/R/F1、Macro-F1、RealFP、Fake recall、弃权、SF、解释率、成本；逐图挽回/恶化、配对 CI 与 McNemar；生成/传统篡改/人脸/文档/生成局部编辑等差异）。
- **交付物**：`sft_data/benchmark2000_i_fakevlm_14202/` 下 `REPORT_14202.md`、逐图 CSV/JSON、官方推理配置/版本快照、完整运行记录与进度日志、I 组增量审核工作台及独立 ZIP（原图、FakeVLM 原始解释、H/F/G 结果并列，误判/截断/解析异常筛选，实际验证网页加载/筛选/图像引用完整），更新 `plan.md`/`KNOWN_ISSUES.md`/`claude_operation_log.md`，提交推送当前分支并回读远端 HEAD。

### §14.202 冻结2000图 I 组 FakeVLM 2000图正式对照完成（2026-12-29T20:14:11+08:00，分支 `codex/benchmark2000-inventory`，起点 `b39b7545`，Base `ff2f5370` 未改）

- **运行与验证**：阶段FA2隔离环境源码构建flash-attn 2.7.4.post1(sm89)并preflight验证实际生效（model/LM `_attn_implementation=flash_attention_2`、torch调用flash_attention_forward 56次）；官方问题 `<image>Does the image looks real/fake?` 逐字一致；batch001工程验证PASS（errors=0：16+4两段、逐行独立CPU重预处理哈希一致、匿名无truth、解析/灵敏度一致、UNPARSEABLE无随机兜底、续跑字节不变）；随后batch002–100自动完成，**100/100批、2000/2000记录、失败=0**，每10批提交推送，未触碰FakeShield/Base/A–H。
- **官方配置/数据**：冻结inputs/truth/manifest三SHA、2000图SHA/顺序/配额(R800/G400/T650/E150)、A–G/H sample_id对齐通过；FakeVLM仓库eval.sh/eval.py与FakeClue test.json(5000条,首轮问题5000/5000一致,sha256 d6a698b2cbcd…)核验；model `lingcco/fakeVLM` revision `dce9e88df7d1053e72af197c1bd3c61c94089e96`、processor `llava-hf/llava-1.5-7b-hf` revision `a272c74b2481d8aff3aa6fc2c4bf891fe57334fb`；BF16+low_cpu_mem_usage+FA2、padding=max_length/1024/truncation/max_new_tokens=256、模型generation_config、val_batch_size16、workers16、冻结20图批按16+4；transformers5.14 API用等价attn_implementation=flash_attention_2并验证生效。
- **I 2000正式结果**：Acc **0.6035**、Macro-F1 **0.602**、BalancedAcc 0.6159、Real P/R/F1 0.5032/0.6775/0.5775、Fake P/R/F1 0.7205/0.5542/0.6265、RealFP 258、FakeRecall 0.5542、弃权 0、UNPARSEABLE 0、SF(含UNPARSEABLE) 0、coverage 1.0、valid-answer Acc 0.6035；FakeVLM仅图像级，local/localization N/A；输出形态：正常分类+解释 1196/仅标签 804/UNPARSEABLE 0/推理失败 0/异常字符 1300/重复 68/达到256上限 317，解释率 0.598；灵敏度解析Acc 0.6035/Macro-F1 0.602、分歧 0（原文全保留）。
- **A–I统一分析（A–H复用原结果未重跑）**：I vs H/F/G/A/D/E 配对方向Δ=I−对照：H_qwen ΔI−ctrl +5.75pp (p=3.82e-05, CI[3.05, 8.4], I挽回442/I恶化327)；F_fast ΔI−ctrl -10.75pp (p=0.0, CI[-13.05, -8.4], I挽回223/I恶化438)；G_auto_deep ΔI−ctrl -9.45pp (p=0.0, CI[-12.05, -6.9], I挽回260/I恶化449)；A_probe ΔI−ctrl -5.85pp (p=1.06e-06, CI[-8.1, -3.5], I挽回226/I恶化343)；D_fixed_dual ΔI−ctrl -10.55pp (p=0.0, CI[-13.15, -8.05], I挽回260/I恶化471)；E_fixed_triple ΔI−ctrl -7.15pp (p=5.1e-07, CI[-10.0, -4.55], I挽回330/I恶化473)；A–I全部总体可比较组两两配对、分层指标/逐图对照/原始输出/解析分歧/代表案例见analysis下文件；整图生成G/传统及人脸文档局部篡改T/生成局部编辑E/内容与18数据集差异均输出。
- **成本**：batch wall合计 3118.0s、均值 31.18s；吞吐 2309.173图/h；单图生成摊销均值 1.5132s/中位 1.4705s/P90 2.1774s/P95 2.5494s；torch峰值alloc/reserved 23.542/26.5GB；prompt nonpad均值 586.0、输出文本token均值 79.115；protocol/backend差异已披露。
- **交付物/校验**：`sft_data/benchmark2000_i_fakevlm_14202/` 下 `REPORT_14202.md`、`EXECUTIVE_SUMMARY_14202.md`、`summary.json`、analysis（逐图CSV/JSON、A–I指标/分层/配对/成本/原始输出/分歧/代表案例）、config快照/官方源码hash、stage_reports、I增量审核页`review_i/index.html`+独立增量ZIP `benchmark2000_i_review_delta_14202.zip`（5000044B SHA 9c97bebdf0e19eacf293277d3a8bf3bd1ba34336a167ad712509d766743013f0，复用原七组工作台图标/详情，原工作台未改；Node校验PASS checks=37、missing=0）。
- **边界/停止点**：未改正式Base/运行时/提示词(A–H)/权重/阈值；未合并main；未运行FakeShield/其他外部模型；未SFT；未触碰external_eval/fakeshield；大资产/batches/logs/review_i/ZIP留云端不入Git；历史数据未删除；更新plan/known_issues/log，提交推送当前分支并停止等待审核。

### §14.203 冻结2000图 J 组 FakeShield 外部可解释鉴伪与定位模型正式对照计划（2026-12-29T21:35:00+0800，分支 `codex/benchmark2000-inventory`，起点 `af124b4b`，Base `ff2f5370` 不变）

- **范围/边界**：仅在当前分支新增 J 组 FakeShield 2000 图完整检测+解释+定位正式对照；复用冻结 `dataset/benchmark2000_v1/` 与 A–I 结果（不重跑）；不改正式 Base/A–I 结果/工作台，不合并 main，不运行其他外部模型，不 SFT，不自行清理其他实验文件；复用 Codex 部署的 `/root/autodl-tmp/external_eval/fakeshield/` 权重与 `/root/fakeshield_envs/runtime312/bin/python`（不重新下载安装整套依赖，不切回 Python3.9）；完成后停止等待审核。
- **Stage0 环境/代码核验**：阅读 BASELINE、§14.200–202 报告/脚本、FakeShield DEPLOYMENT.md、smoke_check.sh、prepare_loc.py、run_dte/loc/verify 日志、官方 README/scripts/test.sh/eval_jsonl.py/model_vqa.py/MFLM test.py；复跑权重/CLIP 26 文件哈希核验，保存环境/模型/官方代码/兼容修改快照及 SHA256；核对 DTE-FDM、DTG、MFLM 实际加载与调用方式、FP16/BF16、官方图像预处理、生成参数与随机种子；重点核验 smoke/loc 无外部框路径（不调用 region_encoder、去 Gradio、tokenizer 兼容、PNG 无损保存）是否影响无框推理，如实记录与作者原 Docker 环境差异；核对 GPU/磁盘/进程（8GiB保护）。
- **冻结数据/匿名公平性**：校验 inputs/truth/manifest 三 SHA、2000 图 SHA/顺序/批次/配额(R800/G400/T650/E150)/匿名性及 A–I sample_id 对齐；FakeShield 只接收匿名图像（原冻结 JPEG 不重新压缩）与官方问题/官方域提示；不提供数据集/真值/GT mask/bbox/其他组结果；真值仅在推理后离线按 sample_id 关联。
- **推理流程**：DTG resnet50 自动预测领域标签(0 AIGC inpainting/1 DeepFake/2 Photoshop)并保存分数/拼接问题；DTE-FDM 使用官方 `playground/eval_jsonl.py` 完整问题+DTG 域提示，复用 `model_vqa.py` 实际配置 `conv_mode=llava_v1`、temperature=0.2、do_sample=True、官方默认 top_p、num_beams=1、max_new_tokens=1024、官方图像处理/生成配置，固定并记录每 samples 可复现随机种子；保存实际输入问题、DTG、原始生成、token/截断/重复/异常/耗时显存；MFLM 使用本轮 DTE-FDM 原始解释，按 smoke/loc 官方无框方式 BF16、image_size=1024、model_max_length=1536、max_tokens_new=512、num_beams=1、官方分割问题列表/选择（固定可复现种子），保留官方 `"has not been tampered with"` 字符串跳过与路由机制，记录自然语言表达/路由不一致案例；保存定位问题、输入描述、[SEG]数、原始定位文本、预测掩码（原始尺寸无损PNG）、尺寸/面积/归一化bbox/耗时/错误；区分正常跳过、正常非空掩码、空掩码、无有效[SEG]、定位推理失败、后处理失败等状态，不混为 Not tampered。
- **阶段执行**：Stage1 首批20张 DTE-FDM+DTG→释放检测模型→首批20张 MFLM定位→工程验收（输入对应、DTG、DTE结论/解释/解析、无系统性重复截断乱码、MFLM使用本轮解释、掩码真实生成/尺寸/坐标、跳过与失败区分、图文/掩码对应、显存耗时磁盘增量），制作首批20张轻量审核页（原图、真值GT、DTG、原始回答、掩码叠加、检测定位、F/G/H/I并排）；验收通过保留为首批正式成绩并提交推送，随后自动继续。Stage2 常驻 DTE-FDM 分批完成剩余1980张检测解释；Stage3 释放检测模型常驻 MFLM 分批处理剩余需要定位样本；避免双大模型常驻 OOM；每批落盘、断点续跑/去重、progress.jsonl/txt/html（阶段、检测/定位完成、待处理、正常跳过、分类/解释/定位失败、批次/100、GPU显存利用率、吞吐累计耗时ETA、磁盘），每10批或阶段完成提交推送；磁盘<8GiB/持续OOM/系统性异常/数据错位暂停保存现场并报告。
- **统一指标/解析/定位**：DTE解析优先明确最终篡改判断，处理否定/条件/矛盾，保留原文/规则/状态，无法解析记UNPARSEABLE计入formal分母；明确篡改阳性→Fake，明确未篡改→Real（R→Real，G/T/E→Fake；声明统一任务迁移评测不等同原论文任务）；报告完整2000、R/G1200、R/T1450、G/E550、T/E800、R/G1200无局部编辑误报；局部检测分别报告DTE文字判断与最终非空预测掩码，并区分检测结论/实际路由/掩码有效性；定位严格复用冻结口径（编辑800、primary 783、Columbia弱边界14、IMD歧义3、mask_kind来源），计算bbox IoU/mask IoU/定位命中率/pixel Precision-Recall-F1/预测区域占比/空掩码率/有效掩码生成率，报告①端到端783正式分母②条件定位（实际进入定位的编辑样本）③有效掩码条件，避免只统计成功掩码高估；与B/C/D/E/G既有能力组比较，复用修正混淆矩阵口径。
- **解释质量专项**：自动统计有效解释率、仅标签比例、明确指出编辑对象/空间位置/具体依据规则代理比例、重复/截断/异常字符、文本规范化重复模板、检测结论与解释矛盾、解释与掩码不一致；自动统计、规则代理与实际人工视觉审核分别标记（不将自动代理等同真实解释正确率，不额外调用MLLM打分）；制作≥10类代表案例（正确+解释+定位、正确但解释泛化/错误、正确但定位错、漏判未定位、真实照片误报、文档、人脸、传统拼接复制移动、AI生成/生成局部编辑、J/G明显分歧）。
- **A–J横向对照/交付物**：复用 A–I 正式结果；总体重点 J vs I/H/F/G/D/E，局部/定位重点 J vs B/C/D/E/G；输出P/R/F1/Macro-F1/BalancedAcc/准确率/误报漏检/弃权SF/定位/成本显存（无能力N/A）；按数据集/内容/模块/年代/生成方式/编辑方式/面积/历史未见分层；逐图配对改对改错、McNemar、配对bootstrap 95%CI；检测/定位/解释分别结论；`sft_data/benchmark2000_j_fakeshield_14203/` 下 `REPORT_14203.md`、`EXECUTIVE_SUMMARY_14203.md`、环境模型官方代码兼容快照、batch001验收报告、完整检测解释记录、定位记录与预测掩码、逐图CSV/JSON、A–J综合比较表、解释质量专项、成本分层配对、代表案例、J组增量审核工作台及独立下载ZIP（原图/GT/预测掩码/叠加/DTG/检测解释/定位回答/G深判/I FakeVLM/其他组并排；按数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧筛选；验证浏览器加载、筛选、图片引用、记录唯一性、2000完整性、ZIP SHA256）；更新 plan/KNOWN_ISSUES/claude_operation_log，最终提交推送并回读远端 HEAD，最后回答14.203.md第十节8问，停止等待审核。

### §14.203 冻结2000图 J 组 FakeShield 2000图检测+解释+定位正式对照完成（2026-12-30T03:44:56+08:00，分支 `codex/benchmark2000-inventory`，起点 `af124b4b`，Base `ff2f5370` 未改）

- **Stage0/兼容核验**：复用部署 `/root/autodl-tmp/external_eval/fakeshield` 与 runtime312（Python3.12.3/torch2.5.1+cu124/DTE transformers4.37.2/MFLM vendored4.28.0+tokenizers0.15.2）；26权重/CLIP文件哈希全通过=True；官方repo tar(commit b22717d7d524cbf617b8841d488d1edf56ceb7f3)490文件与FakeShield-main差异0；仅MFLM兼容副本 smoke/loc 修改 ['model/llava/llava_with_region_arch.py', 'test.py']（无gradio、PNG后缀、NO_SEG、assert bboxes None、region_encoder=None+非空bbox拒绝、tokenizer约束放宽），无框路径不调用region_encoder；配置/代码/权重哈希/兼容diff快照入库config。
- **Stage1验收**：batch001 20张 DTE+DTG→释放→MFLM定位 验收PASS（errors=0，warnings=0）：DTE 20/20解析ok，DTG自动预测/官方问题逐字/固定seed；MFLM输入==本轮DTE原始输出、官方问题列表+seed可复现、bboxes=None；状态跳过/有效掩码/空掩码/无SEG/失败严格分开；轻量审核页 `review_j/batch001.html` missing=0；断点续跑records字节不变；验收通过保留计入正式成绩。
- **全量运行**：DTE 100/100批2000/2000记录、推理失败0、UNPARSEABLE 0；MFLM定位记录2000/2000状态{'skipped_official_not_tampered': 1080, 'valid_nonempty_mask': 906, 'empty_mask': 14}；每10批提交推送；磁盘>8GiB、未OOM、未触碰FakeShield源码/权重。
- **J 正式结果**：统一总体Acc **0.587**/Macro-F1 **0.587**/BalancedAcc 0.6088，Real P/R/F1 0.4889/0.7175/0.5816，Fake P/R/F1 0.7264/0.5/0.5923，RealFP 226/FakeFN 600，SF/UNPARSEABLE 0；局部DTE文字Acc/F1 0.573/0.4748，掩码严格Acc/F1 0.548/0.4771，掩码二值Acc/F1 0.554/0.4771；定位primary783端到端bbox/mask IoU 0.1912/0.1583、hit bbox/mask 0.3346/0.2682、pixel P/R/F1(宏) 0.2637/0.2066/0.1909；条件进入393 IoU 0.3809/0.3153、有效掩码391 IoU 0.3829/0.3169；R/G/RT/GE/TE/RG无编辑误报子集已报告；原任务迁移口径已在报告披露。
- **解释专项（自动/规则代理，非人工）**：有效解释1.0、仅标签0.0、对象/位置/依据代理0.9595/0.9975/0.9995、异常字符0.0005、重复0.0045、截断0.0005、归一化模板重复0.0、矛盾0.0005、阳性无有效掩码7/826；I vs J对照与人工审核pending sheet分列。
- **A–J对照/配对**：I_fakevlm ΔJ−ctrl -1.65pp(p=0.32862041, CI[-4.85, 1.65], J挽回520/J恶化553)；H_qwen ΔJ−ctrl +4.10pp(p=0.00221196, CI[1.55, 6.75], J挽回392/J恶化310)；F_fast ΔJ−ctrl -12.40pp(p=0.0, CI[-15.1, -9.65], J挽回270/J恶化518)；G_auto_deep ΔJ−ctrl -11.10pp(p=0.0, CI[-13.8, -8.4], J挽回279/J恶化501)；D_fixed_dual ΔJ−ctrl -12.20pp(p=0.0, CI[-14.95, -9.5], J挽回269/J恶化513)；E_fixed_triple ΔJ−ctrl -8.80pp(p=0.0, CI[-11.75, -5.85], J挽回342/J恶化518)；局部J text/mask vs B/G/E/D/H与定位J vs B/C/D/E/G配对：J_vs_B_trufor bboxIoU J/ctrl 0.1912/0.3587 maskIoU 0.1583/0.3192 hit_bbox J/ctrl 0.3346/0.6871 Mcp=0.0；J_vs_C_pim bboxIoU J/ctrl 0.1912/0.2724 maskIoU 0.1583/0.2174 hit_bbox J/ctrl 0.3346/0.5722 Mcp=0.0；J_vs_D_fixed_dual bboxIoU J/ctrl 0.1912/0.1865 maskIoU 0.1583/0.1605 hit_bbox J/ctrl 0.3346/0.2708 Mcp=0.00269406；J_vs_E_fixed_triple bboxIoU J/ctrl 0.1912/0.2274 maskIoU 0.1583/0.1976 hit_bbox J/ctrl 0.3346/0.3729 Mcp=0.08399927；J_vs_G_auto_deep bboxIoU J/ctrl 0.1912/0.1642 maskIoU 0.1583/0.1395 hit_bbox J/ctrl 0.3346/0.2388 Mcp=3.07e-06；A–J总体/分层/子集/定位/成本/逐图/原始输出/代表案例全部输出。
- **成本/交付/校验**：DTE batch wall合计19759.094s、吞吐364.389图/h、单图DTE均值9.8773s、DTE峰值显存31.822GB；MFLM仅按官方路由条件运行；REPORT_14203.md/EXECUTIVE_SUMMARY_14203.md/summary.json/analysis/config/stage_reports；审核页review_j/index.html+独立ZIP benchmark2000_j_review_14203.zip 60392890B SHA 6b947106bbcefd05e34600d014716ad1c3b59544235818a1f513b27b02fc785f；Node校验PASS checks=48 missing=0，HTTP校验PASS；原七组工作台未改。
- **边界/停止点**：未改Base ff2f5370/A–I结果/工作台、未合并main、未SFT、未运行其他外部模型、未修改FakeShield部署源码权重；大资产/batches/logs/masks/overlays/review_j/ZIP留云端；更新plan/KNOWN_ISSUES/log，提交推送并回读远端HEAD后停止等待审核。

### §14.204 冻结2000图 G/I/J 解释质量、证据支撑与定位一致性离线评价计划（2026-12-30T08:26:14+08:00，分支 `codex/benchmark2000-inventory`，起点 `803756f2`，Base `ff2f5370` 不变）

- **范围/边界**：独立离线分析实验，复用 G/I/J 已有 records/traces/原始回答/专家证据/预测区域/掩码/GT；不重跑任何模型或专家、不重训/不 SFT、不修改 Base/正式评测成绩/A–J 历史产物与统一工作台原文件、不合并 main；新增独立目录 `sft_data/benchmark2000_explanation_consistency_14204_20261230/`；完成后停止等待审核。
- **计划锚点**：
  1. §14.204.1 读取 BASELINE/BENCHMARK2000_FROZEN/14.200–14.203 报告与特征抽取代码，核对 G/I/J 字段、定位定义、缺失/失败口径；编写统一可复现规则与 EVALUATION_PROTOCOL_14204.md，单元测试覆盖双语对象/方位/否定/条件/否定直拍/模板剥离/空间代理/统计。
  2. §14.204.2 全量提取 G synthesis（缺 synthesis 单列不静默替代）、report/reasoning、专家证据；I 原始回答/既有解析；J DTG/DTE/解析/路由/MFLM 输入/掩码状态。输出解释完整性、具体性、依据类型、模板与重复（原始/去模板）指标。
  3. §14.204.3 Explanation–GT、Explanation–Prediction、Prediction–GT 三维独立评价；逐句抽取明确肯定异常对象/方位/范围/字段；空间一致/部分/矛盾/不可判代理与覆盖率；G 最终区域候选来源与 J 掩码各自比较；典型组合统计。
  4. §14.204.4 FakeShield 94 条路由异常逐条离线复核（独立复算分类/分布/掩码/IoU/局部误报），核算官方路由 vs DTE 解析标签反事实影响、6 条解析歧义敏感性分析；不覆盖 §14.203 正式成绩。
  5. §14.204.5 G 专家证据可追溯性独立离线审计（工具/证据ID/数值/位置/候选一致性、跨专家合并、强/弱证据采纳、未调用误写/已测量漏写）+ reasoning→report→synthesis 传递变化，复用并交叉核对 Ledger/candidate_adoption_audit/spatial_evidence_audit。
  6. §14.204.6 固定种子分层抽取 200 张代表集（R80/G40/T65/E15，覆盖18数据集与内容类别）+典型问题集（含全部94路由异常、高IoU疑似错释、解释明确定位错、文-区域矛盾、强证据未采纳、synthesis-证据不一致、三组分歧、三组良好）；AI 预审仅针对典型案例并显式标注，非独立人工审核；人工字段留空 pending。
  7. §14.204.7 生成 `review_delta/` 增量数据包（JSON/CSV/file:// JS，sample_id 关联；引用已有原图/GT/J掩码/专家热图资源路径，生成必要 G 最终区域可视化增量；ZIP+SHA256+字段说明+资源映射）。
  8. §14.204.8 输出 REPORT_14204.md / EXECUTIVE_SUMMARY_14204.md / EVALUATION_PROTOCOL_14204.md、表1–表9与配对bootstrap/McNemar、更新 plan/KNOWN_ISSUES/log；原子提交推送并回读远端 HEAD，回答8问后停止。



### §14.204 完成记录：冻结2000图 G/I/J 解释质量、证据支撑与定位一致性离线评价（2026-12-30T09:02:05+08:00，分支 `codex/benchmark2000-inventory`，起点 `803756f2`，Base `ff2f5370` 未改，main `a6138164` 未合并）

- **状态**：§14.204.1–§14.204.8 全部完成；独立离线分析，未重跑模型/专家、未修改 Base/正式评测成绩/A–J 历史产物/统一工作台、未 SFT、未合并 main；完成后停止等待人工审核。
- **范围与规则**：冻结 benchmark2000_v1 全2000图（R800/G400/T650/E150；edited800/primary783）；G 主解释 synthesis（1963可用/37无synthesis单列，绝不替代）；I response_official 无原生定位/局部标签（对应指标N/A）；J DTE 原始解释 + MFLM像素掩码与官方子串路由。统一双语规则、词表、语气（肯定/否定/假设/排除/描述）、64×64栅格空间代理（明确一致≥0.60/部分0.20–0.60/明显矛盾<0.20）、模板剥离、反事实、G证据审计和人工评分档位见 `EVALUATION_PROTOCOL_14204.md`；单测13/13 OK。所有自动/规则指标为代理，非人工解释正确率；AI预审8例明确非独立人工审核；人工字段全 blank pending。
- **解释质量主要结果（自动代理）**：G 完整+具体75.50%、任意明确判断99.64%、具体对象95.26%、对象+位置74.12%、依据100%、仅标签0、去模板重复0；I 完整+具体26.70%、具体对象29.25%、仅标签/套话65.25%（严格40.20%+套话25.05%）、原始重复77.65%、去模板唯一23.65%、模板分句占28.78%；J 完整+具体99.80%、具体对象99.95%、对象+位置39.85%、lighting/shadow 98.10%（通用无对象/位置分句56.55%，最高频固定lighting子句157次）、成对4-gram Jaccard 0.2334最高（句级高频分句指标0存在口径低估已披露）。配对（n=1963）：G 对象+位置比J高34.44pp（p≈0），J比I高38.26pp（p≈0），J lighting/shadow比G高57.16pp（p≈0），I 仅标签/套话比G高65.41pp（p≈0）。
- **空间一致性（自动代理）**：Explanation–GT edited800/primary783：G 可评价212(26.50%)/198(25.29%)，条件一致68.87%/73.74%；J 345(43.13%)/332(42.40%)，条件一致66.67%/66.87%；I 仅38(4.75%)/38(4.85%)，条件一致94.74%但低覆盖不可外推。共同可评价primary783 n=111 G/J一致率均72.97%（p=1.0）；全分母G-J配对n=769 J高9.49pp（p=2.45e-06）。Explanation–Prediction全2000：G 预测存在362/可评价296/一致214/部分72/矛盾8、文字阴性但预测存在21、文字肯定无预测140；J 预测存在906/可评价738/一致470/部分153/矛盾114、文字阴性但预测存在84、文字肯定无预测17；I N/A。高定位IoU≠解释可靠：primary783高maskIoU≥0.5 G109/J125，但解释阴性/矛盾 G2/J6；AI预审a501/c635/8c4b显示高IoU下文字方位/对象错误。
- **J 94条路由异常独立复核与反事实**：94=88真实阴性缺固定短语+6否定直拍/插画歧义；46R/25G/15T/8E；87非空掩码/7空；94/94 MFLM输入含固定“This photo has been tampered.”与DTE阴性原文冲突；未编辑真值局部掩码FP 64条；23真实编辑全非空但Mask IoU均值0.009399/最高0.124452、严格IoU=0有10条、hit≥0.1仅1条（预审“11条无交集”按严格0为10，已逐条披露）。S0官方成绩与§14.203完全一致；S1按DTE解析标签94条全跳过：局部掩码FP 499→435(−64)、SF14→7、P0.4492→0.4689、R0.5088→0.4800、F1 0.4771→0.4744、primary783预测Any391→368、bbox/mask IoU 0.1912/0.1583→0.1888/0.1580、总体Acc不变0.587；S2 6歧义按篡改阳性+88跳过：总体Acc0.589/MacroF1 0.5889、局部文字F1 0.4730(FP446)、掩码F1 0.4726(FP441/SF7)；S2b仅标签修正定位不变。反事实不生成新掩码、不覆盖正式成绩。
- **G 专家证据可追溯与阶段传递**：order/chain一致2000/2000；证据ID/候选ID缺失0；数值引用10,763次支持8,995+阈值区间1,729=10,724(99.64%)，不可支持39（33样本）；accepted区域359/362样本精确候选匹配（373/376区域）、来源不匹配2、reason数值不可支持0；多来源候选100样本低重叠合并0。问题：Ledger findings命中141样本（defect101）；未测量写成已测量11/已测量写成未测量8；强候选未采纳crosscheck139样本（既有strong_hit_not_adopted41）、无强候选但final Tampered独立120/summary129、既有weak_evidence_over_adoption131、无强候选却强宣称116（reasoning102/synthesis18/report7）；synthesis方向与最终区域disjoint 69/362有区域样本；reasoning→report工具丢失样本率68.77%/数值丢失98.15%/结论矛盾59；report→synthesis新增无来源事实36样本(38项)、结论矛盾83、局部矛盾51（文本级比较，非模型上下文唯一来源；report为短摘要已说明）。
- **审核集与增量包**：随机代表集 seed=14204 n=200（R80/G40/T65/E15，覆盖18/18数据集、6/6内容类）；典型问题集618行/512唯一（与随机200重叠53，单独标记不混入总体人工质量）；AI预审8例；人工空白表712行（200+512）字段全空 pending。`review_delta/` 不重复完整工作台，提供JSON/CSV/file:// JS（9个JS语法PASS）、每样本增量/40,885逐句mentions/94路由/G证据/随机200/典型集/AI预审/人工空白/资源映射；仅新增G最终区域叠加156张，原图/GT/专家热图/J掩码均引用既有相对路径，缺失资源0。ZIP `review_delta_14204.zip` 29163571B SHA256 `8ffd5c976e3a9ff62e48cb8b482da326124454dd6da11a63ef74646bfdb21ee2`。
- **交付/校验**：`REPORT_14204.md`、`EXECUTIVE_SUMMARY_14204.md`、`EVALUATION_PROTOCOL_14204.md`、`analysis/`（逐图CSV/JSON、质量/模板/GT/Pred/分层/配对/交叉/路由/G证据/200抽样）、`audit/`（route94、G证据明细/示例、典型案例）、`review_delta/`；脚本 `explanation_consistency_14204_common.py`、`test_explanation_consistency_14204.py`(13/13)、`analyze_explanations_14204.py`、`audit_j_route_14204.py`、`audit_g_evidence_14204.py`、`build_review_delta_14204.py`、`render_report_14204.py`、`finalize_docs_14204.py`。已校验单测、JS `node --check` 9/9、ZIP `unzip -tq`、ZIP SHA256、资源缺失0、人工空白字段全空、正式定位指标与§14.200/§14.203一致；更新 KNOWN_ISSUES.md 与 claude_operation_log.md；大体积数据/JS/ZIP留云端，轻量报告/分析表/脚本/协议/文档按原子提交入库。
- **边界/停止点**：未修改 Base `ff2f5370`、main `a6138164`、A–I/J 正式成绩、既有工作台或历史数据；未重跑模型/专家、未 SFT、未修复遗留问题；完成后等待人工审核。
