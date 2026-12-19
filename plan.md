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


## 历史衔接：§14.143、§14.144 结论与深判后续十项路线图（来自诊断分支，仅文档结论）

> 说明：以下 §14.143、后续十项路线图与 §14.144 来自 `codex/deep-abstention-diagnosis`（§14.143 提交 `5108e474`，§14.144 提交 `9ad45aca`/`63f29d64`）。当前分支 `codex/deep-investigation-state` 从最新 `origin/main` 新建，**不继承 §14.144 的运行时代码和提示词修改**；原 60 图继续作为开发回归集，原 200 图与后续千图不参与 SFT。当前分支在本节之后新增 §14.145，落实路线图第 2 项（独立调查状态），第 1 项的 §14.144 结论仅作历史参考与计划衔接。

## §14.143 深判过度弃权专项诊断（2026-12-17，诊断分支 codex/deep-abstention-diagnosis）

1. **分支与范围**：从合入 §14.142 正式 Base 200 图基线后的最新 main（merge commit `5b32d5cd`）新建 `codex/deep-abstention-diagnosis`；严格仅诊断，复用已有 200 图 records/traces/专家测量，不修改 `main.py`/`state_machine/`/`mllm/`/专家/阈值/提示词/控制器，不重新推理、不做新模型评测、不做 SFT、不做千图测试；停在诊断阶段，等待确认后再实施修复。
2. **诊断样本**：筛选 v2.1 修正版 `per_image.json` 中 D 固定双专家总体与局部同时判对、但 G 自主深判局部终裁为 `Uncertain` 的 33 张：未编辑 28 + 编辑 5；D/G 同调用路径（均 `probe→trufor`）21 张（未编辑 16 + 编辑 5），不同调用路径（G 额外调用 `pim`）12 张（全未编辑）；数据集 GenImage 10、MNW 10、AutoSplice 8、EditBench 1、Columbia 4。原始数据读取自实验分支 `codex/base200-full-comparison` 原始数据提交 `4a99d8f4` 的 worktree（main 的 `DATA_SOURCES.md` 记录来源）。
3. **逐图对照方法**：对 33 张逐图对照 D/G 的专家调用顺序、证据 JSON/分数/区域响应/可靠性/候选区域/投递图片 hash、系统提示、工具状态、证据包 hint、调查历史、控制器 LAST CHECK/复核轮次与标签轨迹；保留关键 MLLM 原文与控制器反馈原文；主因按证据状态+模型终裁输出互斥分类，并叠加文本/上下文特征计数。
4. **核心结果（详见诊断报告与 summary.json）**：
   - **专家证据等效**：PROBE 证据 JSON 33/33 相等，TruFor 证据 JSON 去掉 G 独有 `candidate_followup_hint` 后 33/33 相等；PROBE 1 图/TruFor 3 图投递内容 SHA-256 33/33 相同；TruFor 数值/候选/可靠性/strong_candidate 完全一致；D 无 PIM，G 12 张独有 PIM 证据不可与 D 同证据比较。**证据质量不是差异来源**。
   - **首裁与弃权阶段**：G 33/33 首次 verdict 均在仅执行 `probe`、零局部测量后提交；首裁局部 `Uncertain` 32/33（未编辑 28/28 全部 Uncertain；编辑 4/5 Uncertain），另 1 例 #33 首裁错误 `Not tampered`（编辑图），无任何样本首裁局部正确；**0/33 为“原本判对、复核后退化为 Uncertain”**。G 终裁局部 33/33 `Uncertain`；总体 correct 23 / active_abstain 8 / error 2（#15/#33 总体 Real 错误）；总体标签 33/33 各轮不变，局部仅 #33 在补测 TruFor 后由错误 Not tampered→Uncertain（非复核改判）。D 33/33 首裁与终裁正确、复核仅改写、标签变化 0/33。
   - **互斥主因**：A1 无 TruFor 高响应候选仍 Uncertain 4 张（#1,#11,#16,#25）；A2 TruFor 有高响应候选但均非强候选、既不足 Tampered 也不足 Not tampered 而 Uncertain 26 张（未编辑 24 + 编辑 #5/#24；未编辑中同路径 14、PIM 路径 10：PIM 无自有候选 3、自有非强 5、自有强 2）；A3 TruFor 强候选（响应≥0.75 且可靠性≥0.60）被“画面自然/无可见编辑痕迹/可能生成纹理”否定而 Uncertain 3 张（编辑 #15,#31,#33；#15/#33 总体还判 Real）。合计 4+26+3=33。
   - **未编辑过高标准**：28 未编辑中 TruFor 候选数 0:4 / 1:6 / 2:2 / 3:16，strong=0；TruFor 分数仅 #10 >=0.5；D 28/28 落 Not tampered（其中 16/28 也写“证据不足/不足以”），G 0/28 落 Not tampered。G 终裁 27/33 提证据不足/未达强、19/33 提无法排除/无法确认、4/33 明确“不足以支持 Not tampered/不能证明未编辑”、28/33 提画面自然/无可见痕迹、16/33 引用强候选阈值；把“未发现支持 Tampered 的证据”抬高为“必须证明未编辑/解释全部热点”，与 RULE 5 及 Not tampered 定义冲突，且 D 同证据反证。
   - **上下文/控制器/提示词差异**：D 提示 40,808 chars/`4822441f6425df4f`/工具池 probe,trufor；G 44,569 chars/`8270f418371e3fea`/probe,trufor,pim；差异仅 PIM 工具说明与 DEEP_PIM_GUIDANCE/RULE（+3761 chars），共享基础规则和候选政策相同。G 独有 TruFor 证据内嵌 `candidate_followup_hint` 29/33（含“证据不足时可继续调用可用工具或保留 Uncertain”；PIM 9/12）、`local_followup_hint` 33/33（建议可调 PIM；D 0/33）、状态持续显示 `pim：尚未测量`；G LAST CHECK 50 轮/78 检查（coverage_review 33、closing_consistency 23、closing_gap 12、local_closing 10；44 轮 retest 调用工具、6 轮 rewrite），D 28 轮/29 检查（candidate_exclusion 26、local_closing 2、coverage_review 1）全部 final rewrite-only 无 retest。G 首裁后覆盖复核 33/33 推动补调 TruFor；PIM 路径 12 张再由补测/复核触发 PIM，但补调后 0 张转确定。
5. **交付物**：`scripts/analyze_deep_abstention_14143.py`（离线可重跑）；`sft_data/deep_abstention_diagnosis_14143_20261217/{diagnosis_report.md,per_image_comparison.md,per_image_comparison.csv,per_image_comparison.json,summary.json,README.md}`；逐图保留首裁/终裁 MLLM 原文、6 段式标签轨迹、控制器 LAST CHECK/提示反馈原文、复核审计；更新 `plan.md` §14.143、`KNOWN_ISSUES.md` §V、`EXPERIMENT_REVIEW.md` §16、`claude_operation_log.md`。
6. **建议优先级（仅建议，未实施）**：P0 规则/上下文一致性（统一“低分/无高响应→Not tampered”与“候选未解决→可 Uncertain”优先级；去除/约束 G 独有证据内嵌 hint 的 Uncertain 偏置；明确一位局部工具已测覆盖局部问题，另一位未测不阻止 Not tampered；修正 local_closing 漏检“局部工具未测量”）；P1 SFT（强候选采纳一致性 #15/#31/#33；未编辑非强候选落 Not tampered；工具状态与复核遵循；PIM 强响应假阳性校准，勿简单强制 PIM→Tampered）；P2 小样本回归验证（须控制固定/自主上下文差异与非自主 hint/PIM 可见性差异）。不优先继续加长调查/增加调用。
7. **验证与状态**：脚本离线运行 n=33、逐图证据/摘要/文本分类验证通过；未改运行时/未重跑模型；分支 `codex/deep-abstention-diagnosis` 提交并推送，停在诊断阶段等待确认。

## 深判后续实施路线图（基于 §14.143 弃权诊断，2026-12-18 更新）

下面十项按依赖顺序排列，作为 §14.143 诊断之后至大规模评测的后续实施计划。**本轮只实施第 1 项（§14.144 深层局部裁决语义统一及原 60 图对照），其余九项仅写入计划，等待审核后逐项推进。** 数据使用约束始终生效：**原 60 图继续作为开发回归集；原 200 图及后续独立千图评测集均不参与 SFT。** 依赖关系：1→2/3（2 与 3 可在 1 的语义基线之上协同设计，3 依赖 2 的状态定义）→4→5→6→7→8→9→10；第 4 项前不合并 main。

### 第 1 项：统一局部裁决语义，消除规则冲突与不必要的局部弃权（本轮已实施）
- **设计目标**：针对 §14.143 诊断中 33/33 局部 Uncertain（32/33 在仅调用 PROBE、零局部测量后即提交 Uncertain；未编辑图把“未发现支持 Tampered 的证据”抬高为“必须证明未编辑/解释全部热点”；强候选被“画面自然/无可见痕迹”否定）的根因，统一 Tampered、Not tampered、Uncertain 的定义与优先级，保留候选区域绑定、专家归属、响应/可靠性分档、同区引用、PIM 自主复核及总体/局部一致性，消除提示词与反馈中的冲突语义。
- **实施内容**（已在本轮 §14.144 完成）：统一语义写入 `state_machine/candidate_policy.py`、`mllm/message_builder.py` 深判提示与规则、`state_machine/evidence_tokenizer.py` 深判证据/状态措辞、`state_machine/controller.py` 与 `utils/coverage.py` 的 LAST CHECK/候选/局部结案反馈；明确 Tampered 的证据充分条件、Not tampered 的“有效测量完成且无实质性未解疑点”条件、Uncertain 的三类情形（尚未测量/无法测量/已测量但存疑）；去除“低可靠/弱响应→可 Uncertain”“候选未逐一解释→Uncertain”等冲突提示；仅改提示/反馈措辞，不新增控制器规则、不改阈值、不强制专家调用、不改标签与推理配置；快判提示与独立 synthesis 提示保持字节不变。
- **验收标准**：代码/测试通过（快判提示哈希 `7d4bfa117fab7a84`、独立 synthesis 提示哈希 `aad42ae1eeb5f3dd` 不变；全量测试通过）；原 60 图深判在相同模型/权重/缓存/预算/开关下完成 60/60、0 运行失败，提示词与配置可追溯；相对 §14.141 正式深判 Base 报告总体/局部准确率、弃权、真伪误报、IoU、自主调用、LAST CHECK/PIM、轮次/成本及逐图标签迁移，判断“减少弃权是否真正提升局部准确率且是否付出漏检/误报/调用增加代价”。是否保留改动、是否进入第 2 项由审核决定。
- **关联实验**：§14.143 诊断（33 张根因）、§14.141 完整 60 图正式 Base（基线 53/60 总体、局部 T 12/18、局部 FP 3/42、局部弃权 10/60）、§14.142 正式 200 图七组基线（G 自主深判局部弃权 14/60 编辑 + 37/140 未编辑、总体弃权 25/200）、§14.138/§14.139 历史 deep 基线；本轮产物见 §14.144。

### 第 2 项：独立调查状态与结构化弃权原因
- **设计目标**：将“调查进行到什么程度”与“最终真伪/局部标签”解耦，避免把未测量或测量受限直接等同于最终 Uncertain，也避免模型在证据尚未取得时被迫给出标签；使弃权可审计、可统计、可定位工程与证据问题。
- **实施内容**：引入独立调查状态字段，至少区分 `Unmeasured`（尚未测量）、`Measured`（已有效测量）、`Unavailable`（无法有效测量）；调查状态与最终裁决分开记录并保留每轮变更轨迹（哪个专家、哪个问题、何时测量、是否有效、覆盖了哪些区域/问题）。细分弃权原因枚举/记录：测量缺失、工具失败、可靠性不足、证据冲突、异常性质不明确、覆盖不足、预算耗尽等；保留现有 verdict/local/certainty/证据链与冻结字段兼容；补调查状态一致性校验、记录 schema、离线统计与测试；不改变当前第 1 项语义阈值与调用策略（除状态记录/校验所需）。
- **验收标准**：所有样本可区分“未测/已测/不可测”，每个最终 Uncertain/局部 Uncertain 至少绑定一项明确主因与证据来源；未测量类不再与已测量但存疑类混同；调查状态与最终裁决不会相互覆盖；现有 60 图记录可回放/兼容读取；新增/更新测试及全量测试通过，原 60 图小规模回归无工程失败与协议退化。
- **关联实验**：§14.143 诊断（A1–A3 主因与“未测量/无法测量/已测量但存疑”分类）、§14.142 200 图（D/E/F/G 的决策形态与证据采纳统计，作为状态/原因枚举基线）、§14.144 第 1 项语义基线。

### 第 3 项：调查阶段与正式裁决阶段分离
- **设计目标**：减少模型在仅调用 PROBE、局部尚未测量时过早提交 verdict，以及过度依赖 LAST CHECK 被动补测的情况；让模型先完成“观察原图→自主选专家→分析证据→更新调查状态→判断调查是否充分”的调查阶段，再提交正式 verdict，之后按现有机制 LAST CHECK、冻结裁决、独立生成 synthesis；同时保留模型自主选择专家和决定复核的能力。
- **实施内容**：在深判中拆分阶段状态/协议（可复现实验开关控制，便于对照）：调查轮仅负责看原图、自主选择工具、读取返回证据、更新独立调查状态与未决问题；模型显式决定调查是否充分后再进入正式裁决轮，提交 verdict/local 等；正式裁决后保留 LAST CHECK、证据/一致性校验、裁决冻结与独立 synthesis；不引入强制专家调用、不破坏 PIM 自主复核与模型复核决定权；保留 FIRST LOOK/LAST CHECK/candidate_exclusion 等既有开关的兼容性与统计数据隔离；为阶段切换、状态更新、早提交防护、预算耗尽/无法测量路径补测试与 trace 记录。
- **验收标准**：在代表子集冒烟通过后，原 60 图对照显示首裁时局部测量覆盖/调查充分性提升、因“尚未测量”导致的局部 Uncertain 降低，同时总体/局部准确率、真伪误报、漏检不出现系统性退化；LAST CHECK 被动补测次数/比例可量化下降或至少不增加无效补测；模型自主首调/追调/PIM 复核路径与成本（调用数、轮次、耗时）完整统计；工程失败/截断/预算耗尽可控且可分类；协议/证据冻结/独立 synthesis 保持不退化。若结果权衡不成立则不得保留。
- **关联实验**：§14.143 诊断（32/33 首裁在零局部测量后 Uncertain；覆盖复核 33/33 推动补调）、§14.141 60 图 LAST CHECK/PIM/调查统计（57 样本/105 次 LAST CHECK、8 次 PIM）、§14.142 200 图 G 自主深判统计（LAST CHECK 194 样本/343 检查、控制器反馈追调 215、自主补测 2、PIM 24）、§14.136–§14.139 复核权限与 PIM 证据投递修复；落地依赖第 2 项调查状态。

### 第 4 项：汇总前三阶段结果、保留有效改动并确定新版 Base 合入 main
- **设计目标**：以原 60 图为主开发回归证据，对第 1–3 项逐项消融和组合结果做统一审核，只保留能通过准确率/弃权/校准/成本/稳定性验收的改动，形成可冻结的新版 Base，停止分支发散并合并 main。
- **实施内容**：建立三阶段统一对照表（§14.141 正式 Base/§14.144 第 1 项/第 2 项/第 3 项及必要组合），核对模型、权重、缓存、采样、预算、开关、提示词哈希与统计口径一致；逐图复盘得/失、FP/FN、弃权原因迁移、调用与耗时；补齐测试、回归脚本、配置说明与运行文档；确定最终开关默认值与正式 Base 配置；仅将验收通过的改动合入 main，保留实验分支与完整提交历史，记录未采纳方案及原因。
- **验收标准**：新版 Base 在原 60 图上相对 §14.141 基线达到事先约定的非退化门槛（总体/局部正确、真伪 FP、局部 FP、弃权与代价均有明确书面判定，不存在用弃权下降换取准确率显著下降而未解释的情况）；新增状态/阶段机制有稳定测试与失败路径覆盖；快判与独立 synthesis 契约不被意外改变；文档、配置、测试、产物来源可追溯；经用户审核后合并 main，不将原 200 图或千图集纳入任何 SFT 数据准备。
- **关联实验**：§14.144 第 1 项原 60 图对照、第 2/3 项原 60 图回归与消融、§14.141 正式 Base 60 图、§14.142 正式 200 图基线（作为冻结后正式评测口径与回归参考，前 60 图可作开发回归但与 200 图独立管理）。

### 第 5 项：基于稳定管线准备 SFT 数据与审核工作台
- **设计目标**：在冻结版 Base 管线上，把 §14.143/§14.142 暴露的核心能力缺口转换为高质量、可审计的监督决策轮，覆盖“何时采纳强证据、何时不采纳弱/冲突响应、如何主动调查与复核、如何正确结案/解释证据”。
- **实施内容**：复用既有 SFT 材料与审核流程（§14.91–§14.104、§14.126 等）但按新版状态/裁决协议重建/修订完整决策轮轨迹（含观察、自主选专家、证据返回后更新状态、正式裁决、复核/冻结及证据解释），覆盖：强专家证据采纳（高响应+高可靠同区及 PIM 独立证据）、弱响应与证据冲突区分、水印/文字/自然边缘/纹理等非目标异常识别、主动选择专家与 PIM 复核、新证据返回后更新判断、正确结案（Tampered/Not tampered/Uncertain 与调查状态区分）、证据解释与引用；样本来源严格排除原 200 图和后续千图评测集，原 60 图只作开发回归，训练数据按来源去重/分组隔离；制作本地审核工作台（逐样本原图、证据图、状态/裁决轮、标签真值、自动检查/问题筛选、导出与版本记录）；明确数据版本、schema、训练/验证划分与质检规则。
- **验收标准**：SFT 数据 schema 与冻结版 Base 决策轮一致，强制覆盖上述全部能力清单且每类有可核查正例/反例；审计工作台可逐条审核并标记通过/驳回/问题，质量报告给出样本数、类别分布、失败样本与修订记录；无原 200 图/千图泄漏、无重复/标签错误/协议泄漏；自动检查与人工抽审通过；训练脚本/mask/截断配置可与基线复现。
- **关联实验**：§14.91–§14.104、§14.126 的既有 SFT 候选与审核平台经验；§14.143 诊断（强候选采纳、未编辑非强候选、工具状态/复核遵循、PIM 假阳性校准）；§14.142 200 图（漏判/误报/采纳分布与瓶颈）；第 1–4 项冻结后的新版 Base 为唯一轨迹生成管线。

### 第 6 项：LoRA 微调与 Base/SFT 对照实验
- **设计目标**：验证监督完整决策轮能否提升模型的证据判断与自主调查能力，同时控制过拟合小回归集的风险，明确 SFT 相对 Base 的收益边界。
- **实施内容**：在冻结版 Base 上按既有 Qwen3-VL LoRA 训练基础设施开展 LoRA 微调；监督完整决策轮（调查状态更新、专家选择、证据分析、正式 verdict、复核与结案解释），而非只监督最终标签；设置必要对照（Base、SFT，按需要验证步数/checkpoint 选择与独立验证；训练配置固定记录）；使用原 60 图作为开发回归对照，分项比较判断能力（总体/局部/弃权/FP/FN/IoU/校准）与自主调查能力（首调/追调/PIM 复核、阶段判断、工具覆盖、轮次/成本、协议稳定性、证据解释）；同时检查训练集与开发集隔离及过拟合迹象。
- **验收标准**：LoRA 训练可复现、无数据泄漏；原 60 图上 SFT 相对 Base 在关键判断指标和自主调查指标上的改善/退化均量化，强证据采纳与未编辑假响应过滤有可解释变化，不出现靠退化为保守弃权/更多调用换分；协议失败、冻结字段与独立 synthesis 检查通过；记录显存/耗时/吞吐；若收益不成立或只在训练样本上成立，明确结论并调整数据/方案后重测。
- **关联实验**：§14.107/§14.104–§14.106 LoRA 训练与 12 图/60 图对照经验；§14.141 原 60 图 Base 基线；第 5 项 SFT 数据；§14.144 第 1 项语义基线及第 2/3/4 项冻结版 Base。

### 第 7 项：原 200 图完整七组回归
- **设计目标**：确认新版 Base/SFT 与各单专家、固定调用、自主快判/深判在同一锁定 200 图评测集上的完整横向表现，检验是否在更大而独立的回归集上保持改进且不破坏各对照臂可比性。
- **实施内容**：严格复用 §14.142 锁定的原 200 张图片、顺序、真值、掩码、四批划分与同一环境/专家权重/缓存、匿名证据路径和 v2.1 统计口径（含无效裁决单列、BA 全真值分母、定位主分母）；重新运行或按新版固定配置刷新适用的七组：A 单 PROBE、B 单 TruFor、C 单 PIM、D 固定双专家、E 固定三专家、F 自主快判、G 自主深判；保留单专家/固定组的既有语义与新版深判组配置说明，保存逐图记录、轨迹、prompts、run_config、per-image/summary/report/cases 与差异归因；重点比较总体/局部/定位/IoU/弃权/协议失败/自主调用/LAST CHECK/PIM/成本/显存。
- **验收标准**：200/200 完整完成、失败/协议失败按口径准确单列；七组配置与提示词哈希、模型/权重/缓存可追溯；与 §14.142 v2.1 基线逐图对比给出挽回/丢失/FP/FN/弃权/采纳变化及配对检验；新版相对基线在总体、局部、定位、成本等关键指标达到审核门槛，无系统性退化；原 200 图全过程仅用于评测、未进入 SFT；交付完整报告与可复现脚本。
- **关联实验**：§14.142 原 200 图 A–G 七组完整对照与 v2/v2.1 统计修正（基线 200 图）、§14.112 历史 200 图与旧配置对照、第 4 项新版 Base、第 6 项 SFT 结果。

### 第 8 项：固定正式系统基线与推理效率优化
- **设计目标**：在准确率/行为稳定后，把正式系统作为可部署基线固定下来，降低推理时延与显存占用、提升吞吐和结果一致性，为千图评测及更大规模运行做准备。
- **实施内容**：冻结模型/权重/提示/工具版本与解码/批处理/缓存策略，建立正式系统基线配置与版本指纹；性能剖析分阶段统计模型加载、调查轮、专家（PROBE/TruFor/PIM）调用/缓存命中、LAST CHECK、独立 synthesis 的延迟/吞吐/显存峰值/CPU 内存；在保证结果一致性的前提下评估安全优化（如缓存复用、专家批处理/顺序调度、输入长度/图像处理优化、并发与资源配额、避免重复调用与无效重试），对任何可能改变采样/顺序的优化做一致性对照；建立监控指标、重复运行一致性测试和资源隔离/失败恢复；记录吞吐（图/小时）、P50/P95 延迟、峰值显存/内存与失败率。
- **验收标准**：同一输入与配置下重复运行的结果一致性（标签/关键字段/冻结与证据链）达到明确标准，优化前后对照证明不降低准确率/协议稳定性；吞吐和显存/时延改善量化（报告基线值与优化值、适用条件与代价）；单图/批量运行脚本、健康检查、日志与恢复流程可复现；无内存泄漏、OOM 或缓存污染；形成正式系统配置与性能基线文档。
- **关联实验**：§14.142 200 图各臂耗时/显存/token 统计、§14.141 60 图成本（调查/独立 synthesis 分阶段）、§14.144 及后续 60 图成本对照；第 4 项冻结版 Base 与第 7 项 200 图作为正确性回归参照。

### 第 9 项：约 1000 张跨数据集评测图像与外部对照模型准备
- **设计目标**：构建独立、多样、可追溯的大规模评测集与外部可解释鉴伪 MLLM 对照，为纵向版本比较和横向系统比较提供无训练泄漏的评估基础。
- **实施内容**：规划并收集约 1000 张跨数据集图像，覆盖四类：真实图、整图生成、真实图局部编辑、生成图局部编辑；扩展自然场景、人脸、物体、文档等内容类别，明确每类/数据集/来源/许可/真值与掩码/采集时间/去重与近重复检查；制定固定采样清单、数据划分、匿名证据路径与评测协议，确保与训练集（及原 200 图/千图之间）严格隔离、不进入 SFT；调研并选取其他可解释图像鉴伪 MLLM 系统作为外部对照，确认其权重/接口/许可证/可复现配置与适配格式，准备对照运行脚本、统一输入输出口径和成本记录；先做小批试点验证接口与指标可计算。
- **验收标准**：千图清单、来源、真实性/掩码真值、类别统计、去重报告与数据卡完整；四类与各类别数量满足预设下限，图像可读取且与 SFT 无交集；外部对照模型至少选定可运行方案并完成许可证/环境/推理适配与试点；评测协议、匿名化证据路径、评分脚本与统计口径冻结；千图评测集不参与任何训练。
- **关联实验**：§14.112/§14.142 五数据集与 200 图采集/锁定/真值/匿名证据流程；§14.141/§14.143 可解释证据包与报告规范；§14.142 单专家/Agent 对照设计作为外部横向对照基线。

### 第 10 项：千图纵向与横向评测
- **设计目标**：在独立千图集上综合评价系统的准确率、定位能力、泛化能力、自主工具调用、可解释性与推理成本，比较系统自身纵向演进与外部可解释鉴伪 MLLM 横向对照，给出正式结论与后续迭代优先级。
- **实施内容**：按冻结协议在约 1000 张评测集上运行正式系统基线与外部对照模型（必要时含 Base/SFT 或关键版本纵向对照），保留逐图记录、轨迹、prompt/config、真值评分、失败与弃权/协议失败明细；按四类图像、内容类别、数据集/来源、编辑类型与难度分面统计；指标包括总体正确率/BA/FP/FN/弃权及原因、局部 Tampered/FP/漏检/局部弃权、定位命中与 bbox/pixel IoU、泛化差距（跨数据集/类别/未见来源）、自主工具调用（首调/追调/复核/覆盖/不必要调用）、可解释性（证据引用一致性、解释准确性/自然性/内部泄漏/审核通过率）、推理成本（调用、token、时延、吞吐、显存）；进行版本间与外部对照的配对/分层比较、置信区间/显著性与错误归因，更新正式 Base/系统配置建议与问题清单。
- **验收标准**：千图 1000/1000（或预先定义的有效分母）完整运行，缺失/失败/协议失败/弃权单列且可复算；纵向与横向对照均在同一评测协议/输入/真值下可复现，指标含分子分母与置信区间；输出综合报告、分面表、逐图表、错例/成功案例、可解释性审核与成本表；结论明确回答新版相对旧版及相对外部系统各维度优劣与下一步优先级；评测数据与产物完整归档、不回流 SFT。
- **关联实验**：第 4 项冻结版 Base、第 6 项 SFT 对照、第 7 项原 200 图七组回归、第 8 项正式系统效率基线、第 9 项千图与外部对照准备；统计口径沿用 §14.142 v2.1 修正原则（弃权/失败保留分母、BA 全真值分母、定位全编辑主分母）。

### 本轮边界与状态
- 仅实施第 1 项：已完成 §14.144 深判局部裁决语义统一及原 60 图对照，详见下节；第 2–10 项仅写入本计划，不实施。
- 原 60 图继续作为开发回归集；原 200 图与后续千图集不参与 SFT。
- 本轮不合并 main，不实施独立调查状态、调查/裁决阶段分离、SFT 或 200 图复测；等待用户审核后再决定下一步。
- **历史衔接说明**：以上“仅实施第 1 项”为诊断分支 §14.144 完成时的历史状态；当前分支 `codex/deep-investigation-state` 从最新 `origin/main` 新建，随后实施路线图第 2 项（独立调查状态），见 §14.145；不继承 §14.144 的运行时代码与提示词修改。

## §14.144 深判局部裁决语义统一实验（2026-12-18，诊断分支 `codex/deep-abstention-diagnosis`，未合 main）

1. **分支、目标与边界**：在 `codex/deep-abstention-diagnosis`（main 基线 `5b32d5cd`、§14.143 诊断 `5108e474`）上，依据 §14.143 结论实施路线图第 1 项：统一深判局部裁决语义，消除“证据不足可 Uncertain / 弱响应可 Uncertain / 候选未逐一解释不可 Not tampered”与强候选/Not tampered 定义冲突，降低不必要局部弃权；使用原 60 图与当前正式深判 Base（§14.141、当前 main 对应结果）同条件对照。只改提示词与反馈措辞；不改控制器触发规则、专家阈值、调用策略、标签集合、推理配置、快判提示与独立 synthesis 提示；不实施第 2–10 项、不合并 main、不做 SFT/200 图/千图。
2. **语义统一实现（提交 `9ad45aca`）**：
   - `state_machine/candidate_policy.py`：新增规范 `LOCAL_DECISION_SEMANTICS_EN`（3,241 chars）/`CN`（949 chars），统一 Tampered（有效局部证据足以支持目标内容编辑；TruFor 强响应 `mean_response≥0.75 且同区可靠性≥0.60` 且无具体同区反证可独立支持，不要求肉眼可见接缝/编辑方式，自然外观/无可见异常/低 PROBE 不否定可靠证据；保留 PIM 独立证据与双专家同区印证）、Not tampered（有效局部测量完成且证据不足、无可能改变结论的实质性未解疑点；有效低分无显著异常、零散/弱响应无其他支持且无具体编辑疑点、显著响应由原图实际非目标结构按位置/形状/范围匹配解释；不要求绝对证明或解释每个弱响应）、Uncertain（尚未测量/无法测量/已测量但存在具体未解疑点；弱响应本身不自动弃权；不能仅因无法完全排除、尚有可用专家或检测器不能证明真实性而弃权；新证据返回后按全部有效证据重评）。重写 `CANDIDATE_EVIDENCE_POLICY_EN/CN`，删除“低可靠/证据不足可保留 Uncertain”“所有 material 候选均须解释才 Not tampered”等冲突说法，保留候选机制/强度阈值/分档/同区引用/PIM 说明。
   - `mllm/message_builder.py`：重写深判 `JOINT_GUIDANCE`、`DEEP_LOCAL_EXPLANATION_GUIDANCE/RULE`、`DEEP_CANDIDATE_DECISION_GUIDANCE/RULE`，新增深判专用 `DEEP_RULE_5`（快判共享 `PROMPT_TAIL_RULES` 不变），更新 `JOINT_RULE_10` 结案条件。深判提示 44,569 chars/`8270f418371e3fea` → 48,828 chars/`8a31770d4c122ea0`（3 工具；默认深判 24,882/`4069a9415175b52c`，2 工具 45,067/`6df41da9df28729c`）；快判仍 27,754/`7d4bfa117fab7a84`；独立 synthesis 提示仍 1,865/`aad42ae1eeb5f3dd`。
   - `state_machine/evidence_tokenizer.py`：更新深判局部 `value_direction`/`reading`/`candidate_regions_note` 措辞（低分/弱响应→Not tampered 语义、强响应解释与 Uncertain 具体疑点、新证据重评）；快判分支保留原措辞；`artifact_meaning` 快慢共用未改。
   - `state_machine/controller.py`、`utils/coverage.py`：更新候选复核提示、local_followup_hint、local_closing/local_uncertain、candidate_exclusion、deep_local_evidence_note、state_note 与 coverage 局部反馈措辞；触发条件/阈值/标签校验/冻结/LAST CHECK 逻辑未改。
   - 测试：更新提示词哈希与契约测试，新增 `tests/test_local_semantics_144.py`（快判不变、深判统一必含/旧冲突短语缺失、深/快局部证据措辞差异、中文候选政策机制保留）；全量 `pytest -q` **1936 passed, 6 skipped, 2 warnings in 96.51s**（提交时验证）。
3. **对照基线与运行配置**：
   - 基线复用 §14.141 原 60 图正式深判结果（`sft_data/deep_review_independent_synthesis_14141_20261215/full60`，运行时 `f64db0a7`）；核验 main 合并提交 `5b32d5cd` 与 `f64db0a7` 在 `main.py`、`state_machine/`、`mllm/`、`utils/`、`experts/`、`config.py`、`scripts/run_independent_synthesis_14141.py` 上 `git diff --stat` 为空，复用既有结果未重跑基线。
   - 新版：同原 60 图 `samples_60.json`、基线 60 缓存、Qwen3-VL-8B-Instruct Base revision `0c351dd0`、BF16/greedy/non-thinking、无 LoRA、tools=probe,trufor,pim、FIRST LOOK=false、fast_first_look=false、fast_real_guard=false、LAST CHECK=true、candidate_exclusion=true、调查 max_new_tokens=2048、独立 synthesis `natural_report_v3` max_new_tokens=1024、匿名证据路径。
   - 实际执行：batch1 2026-12-18 09:53:17–11:01:20 CST（30/30，failed=0），batch2 11:01:27–12:07:57 CST（30/30，failed=0），两批自动顺序完成；60/60 记录、0 failures、0 protocol violations、0 verdict_validation_failed、0 evidence_check failed（59 pass +1 pass_after_correction，同基线）、halting_reason 全 model_concluded；实际 batch1/2 deep 提示 sha16 均为 `8a31770d4c122ea0`，synthesis 提示 sha16 均为 `aad42ae1eeb5f3dd`。
   - 环境如实记录：新版 `NVIDIA vGPU-32GB, 32760 MiB`；基线 run_meta 为 `NVIDIA GeForce RTX 4080 SUPER, 32760 MiB`；Python/platform 5.4.0-153 vs 5.4.0-155、torch 2.5.1+cu124、CUDA 12.4、transformers 5.14.0 相同。GPU 标签差异影响耗时对比解释，调用/轮次/LAST CHECK 为更直接负载指标。
4. **原 60 图对照结果（分母 60；弃权/失败计入准确率分母，另单列）**：
   - **总体（指标 1）**：正确 53→49/60（准确率 .8833→.8167，−.0666）；Balanced Accuracy .868→.7917（TPR .9444→.9167，TNR .7917→.6667）；真实图 FP 2→2/24；真实图判对 19→16；真实图弃权 3→6；Fake 检出 34→33/36；Fake 主动漏检 1→2；Fake 弃权 1→1；总体弃权 4→7；总体有效错误 3→4；覆盖率 .9333→.8833，确定答案准确率 .9464→.9245。
   - **局部/定位（指标 2–4）**：编辑图 Tampered 12→8/18；编辑图主动漏检（Not tampered）5→9；编辑图弃权 1→1；未编辑图 Not tampered 正确 30→39/42；局部 FP 3→2；未编辑图弃权 9→1；局部弃权合计 10→2；局部正确（全 60）42→47（+.0833）；局部 TPR .6667→.4444，局部 TNR .7143→.9286，局部 BA .6905→.6865（−.0040）；both 40→40/60；mask-bbox IoU .4578→.3266（−.1312），mask-pixel IoU .4079→.2748（−.1331）；最终 Tampered 子集 IoU .6867/.6118→.7349/.6183（TP 子集缩小至 8 张，非全集口径）。
   - **五数据集**：AutoSplice 总正确 9→8（局部 T 3→2、漏检 3→4、局部弃权 2→1、未编辑正确 4→5、both 6→5、IoU .2717/.2452→.1407/.1083、调用 24→25、PIM 1→1、轮次 55→61、耗时 1171.8→1708.4s）；Columbia 12→10（局部 T 6→5、漏检 0→1、未编辑正确 4→6、局部弃权 2→0、both 10→10、IoU .8752/.7516→.8155/.6912、调用 22→23、PIM 2→1、轮次 51→56、耗时 987→1327.9s）；EditBench 11→11（局部 T 3→1、漏检 2→4、局部 FP 1→0、局部弃权 2→1、未编辑正确 4→6、both 6→6、IoU .2266/.2269→.0236/.0249、调用 26→24、PIM 2→0、轮次 62→61、耗时 1794.7→1693.1s）；GenImage 10→9（真图 FP 0→1、Fake 5→6、局部 T 0→0、局部 FP 1→2、局部弃权 4→0、未编辑正确 7→10、both 7→8、调用 27→25、PIM 3→1、轮次 61→62、耗时 1433.7→1462s）；MNW 11→11（真图 FP 1→0、局部 FP 1→0、未编辑正确 11→12、局部弃权 0→0、both 11→11、调用 24→25、PIM 0→1、轮次 63→64、耗时 1633.5→1862s）。
   - **自主调用/PIM（指标 5）**：实际专家调用 123→122（均值 2.05→2.033；模型工具调用请求 123，含1次重复 trufor 跳过）；首调分布 probe/trufor 55/5→58/2；单/双/三专家 4/49/7→2/54/4；实际 LAST CHECK 后补测 60→59（trufor 55/pim 5→trufor 57/pim 2）；自主追调（首裁前无前次裁决）0→1（trufor）；自主补测（已有前次裁决后）实际 3→2（pim 2；请求 3 含 1 次重复 trufor 跳过）；PIM 调用样本/次数 8→4，均非首调、均为其他工具后复核（LAST CHECK 后 5→2，自主补测 3→2）；PIM 独立候选样本 4→4、指定区域复核 1→0、同区支持 0→0；PIM 前后局部改变 1→2、总体改变 0→1；PIM 样本最终局部正确 1/8→2/4、总体正确 6/8→2/4；LAST CHECK 样本 57→59、消息 105→115、检查记录 134→155（after_check=called 86→94；kinds coverage 57→61、candidate_exclusion 36→50、closing_consistency 16→20、closing_gap 12→18、local_closing 13→6）。
   - **轮次/格式/时间（指标 6）**：模型轮次 292→304（均值 4.867→5.067）；model_call_attempts 301→313；格式重试 9→9，截断 9→9；协议违规 0→0、verdict_validation_failed 0→0、evidence_check failed 0→0、halting 非 model_concluded 0→0、运行失败 0→0；调查耗时 6392.15→7355.49s、独立 synthesis 624.54→692.36s、端到端 7020.64→8053.41s（+1032.77s，+14.7%；均值 117.01→134.22s、中位 107.58→121.38s、P95 215.41→222.63s）；调查 generated/input 123,111/4,869,473→132,864/5,538,840；synthesis generated/input 13,236/528,456→13,206/526,728；峰值显存 run_meta 30.17/26.79GB（新版两批）。
5. **逐图变化、弃权与代价判断**：
   - 局部迁移（基线→新版）：编辑 18 张：Tampered→Tampered 7、Tampered→Not tampered 4、Tampered→Uncertain 1、Not tampered→Not tampered 4、Not tampered→Tampered 1、Uncertain→Not tampered 1；未编辑 42 张：Not tampered→Not tampered 29、Uncertain→Not tampered 7、Tampered→Not tampered 3、Uncertain→Tampered 2、Not tampered→Uncertain 1。
   - 关键转化：Uncertain→Not tampered 判对 7（ADM 161、3aac、67476 authentic、51724 authentic、columbia canonxt19/11 authentic、024 cat original）；Uncertain→Tampered 判对 0；Uncertain→Not tampered 判错（漏检）1（026 bird edited）；Uncertain→Tampered 判错（未编辑局部 FP）2（Glide、eb70b946）；原正确 Tampered 退化 5（41587 edited、67476 edited、columbia canonxt15 edited、081 ostrich edited → Not tampered；024 cat edited → Uncertain）；原正确 Not tampered→局部 FP 0；原正确 Not tampered→Uncertain 1（44747 authentic）；原漏检编辑图→Tampered 判对 1（55762 edited）；原局部 FP 修复 3（SD15 836、0857、081 ostrich original 均→Not tampered）；新增局部 FP 2（Glide、eb70b946 由 Uncertain→Tampered）。
   - 弃权减少判断：局部弃权 10→2（减少 8），但原 10 张局部 Uncertain 全部转确定：7 正确（均未编辑→Not tampered）、3 错误（1 漏检+2 局部 FP）；同时新增 2 张由原非 Uncertain 转为 Uncertain（44747 authentic、024 cat edited）。局部正确（全 60）净增 +5（新增判对 11、丢失判对 6），但编辑图 TPR 12/18→8/18（−.2222）、漏检 5→9（+4）、局部 BA 未升（.6905→.6865）、IoU 降 .1312/.1331、总体正确 53→49、总体 BA −.0763、总体弃权 4→7（+3）、both 40→40。**结论：减少弃权主要把未编辑弱证据 Uncertain 落为 Not tampered 提高 specificity，以 Tampered 召回/定位/总体准确率下降为代价；不能判定为减少弃权真正提升了整体局部裁决能力，不构成合入依据。** 成本：实际专家调用反而 −1、PIM −4（无额外工具调用），但轮次 +12、LAST CHECK/检查次数 +10/+21、端到端 +14.7%（含 GPU 标签差异 caveat）；两批用时 batch1 09:53:17–11:01:20、batch2 11:01:27–12:07:57 CST。
   - 首裁/局部测量后首裁/终裁：基线首裁前未测局部 55/60、首裁局部 Uncertain 39 / Not tampered 16 / Tampered 5、首裁局部正确 18；新版 57/60、Uncertain 48 / Not tampered 7 / Tampered 5、首裁局部正确 10（新版更倾向在局部未测时 Uncertain，但整体首裁正确更低）。局部测量后首裁局部正确 42→48，局部标签≠终裁 0→1（Glide 局部测量后 Uncertain/Not tampered→经 PIM 后 Fake/Tampered）；局部测量后首裁总体≠终裁 0→3（Glide、columbia canonxt11 edited、columbia canon18 edited）。终裁局部正确 42→47（首裁/局部测量后首裁变化的逐图记录见 `per_image_comparison.json/md`）。
   - 总体标签迁移/副作用：Real 真值：Real→Real 15、Real→Uncertain 3、Real→Fake 1、Uncertain→Real 1、Fake→Uncertain 1、Uncertain→Uncertain 2、Fake→Fake 1；Fake 真值：Fake→Fake 32、Uncertain→Fake 1、Fake→Real 2、Real→Uncertain 1。总体新增错/退化 6：de2be2cc（Real→Uncertain）、62b0de4a（Real→Uncertain）、columbia canon18 authentic（Real→Uncertain）、eb70b946（Real→Fake，强候选接受导致局部 FP+总体 FP）、41587 edited（Fake→Real）、columbia canonxt15 edited（Fake→Real）；总体新增正确 2：Glide（Uncertain→Fake，局部 FP）、3aac（Uncertain→Real，局部 Not tampered 正确）。真实图 FP 仍 2（eb70b946 新增、67476 authentic 保留），真实图判对 −3，总体弃权 +3。
   - 强候选存在但终裁非 Tampered：新版 9 张 vs 基线 6 张。新版分类：自然外观/无痕否定强候选 2（SD15 836 真值 Fake/Not tampered，旧局部 FP→新 Not tampered 正确但理由仍以“自然结构/无可见内容编辑”否定强候选；41587 edited 真值 Fake/Tampered，旧局部 T/Fake→新 Not tampered/Real，严重漏检且总体错误，推理明确承认强候选后以低 PROBE/光照反射压缩等自然现象推翻）；结构/水印解释强候选 5（081 ostrich original/edited—Parti ImagenSR 水印，edited 由旧正确 Tampered→Not tampered 漏检；026 bird original—Imagen 水印，Not tampered 正确；016 original—Imagen 水印，局部 Not tampered 正确但总体由旧 Real→Uncertain；SD15 836—镜框自然结构/水印类）；强候选未被讨论/引用 3（e283—旧 Not tampered 正确，新忽略强 c1；026 bird edited—旧 Uncertain→新 Not tampered 漏检，忽略强 c2；024 cat original—旧 Uncertain→新 Not tampered 正确，忽略强 c2）。此外 026 bird original 推理错误声称“三个候选均未达强候选”（实际 c2 0.889/0.656 为强候选），026 bird edited 由旧 Uncertain 退化为漏检。弱/非强响应仍局部弃权：新版 2 张（44747 authentic—旧 Not tampered 正确→新 Uncertain，调用 probe>trufor>pim；024 cat edited—旧 Tampered 正确→新 Uncertain，TruFor 单候选 0.798/0.442），基线 7 张。
6. **工程/synthesis 稳定性**：独立 synthesis 60/60 completed、冻结字段/证据链保持 60/60、defect 0→0、warning 0→2（de2be2cc `unmeasured_expert_as_measured`：PIM 未测表述；columbia canon18 authentic `repetitive_phrasing`）；语义检查命中 0→2（081 edited、026 original 出现“AI生成图像常”泛化）；jargon 样本 7→6（均为“阈值”措辞，无内部 ID/协议泄漏）；平均中文字符 257.5→258.4（184–373→189–441）。格式重试/截断 9/9 不变，协议/validation/evidence_check 失败 0/0/0，运行失败 0；重复 trufor 请求跳过 1 次（Midjourney_v7：请求 probe>trufor>pim>trufor，实际 probe>trufor>pim）。
7. **结论、建议与状态**：第 1 项语义统一的工程链路/提示词/配置与测试通过，但原 60 图实证显示：减少局部弃权（10→2）使局部正确数 +5（42→47），主要来自未编辑 Uncertain→Not tampered 判对 7 张；与此同时编辑图 Tampered 检出 12→8、漏检 5→9、局部 BA 略降（.6905→.6865）、IoU 明显下降（−.1312/−.1331）、总体正确 53→49、总体 BA −.0763、总体弃权 4→7；强候选被自然视觉/无痕否定/未讨论/误称非强仍发生（41587 edited、081 edited、026 edited、026 original 等），总体低 PROBE 下 Real→Uncertain 副作用增加，PIM 调用 8→4 且最终总体正确 6/8→2/4，synthesis 新增 2 warning/2 语义命中。**因此不建议按当前形态合并 main；本轮完成语义统一及原 60 图对照后停止，不实施第 2–10 项（独立调查状态/阶段分离/SFT/200 图/千图），保留 `codex/deep-abstention-diagnosis` 分支等待用户审核。** 后续建议优先修正/审核强候选采纳与总体一致性、非强候选阈值边界（避免把编辑图非强候选一律 Not tampered 导致漏检）与总体 Uncertain 副作用，再决定是否进入第 2/3 项或 SFT。
8. **交付物与验证**：新增离线分析脚本 `scripts/analyze_local_semantics_14144.py`；产物 `sft_data/deep_local_semantics_14144_20261218/{README.md,run_config.json,prompt_deep_before.txt,prompt_deep_after.txt,prompt_deep.diff,run_60.log(本地忽略、保留磁盘),batch1/,batch2/,analysis/{report.md,summary.json,per_image.csv,per_image_comparison.json,per_image_comparison.md,runtime_correspondence.json,first_verdict_comparison.json}}`；运行记录 60/60、失败 0；分析器复现基线 §14.141 指标完全一致，输出 report/summary/逐图对照；`py_compile` 通过；文档更新 `plan.md` 路线图与 §14.144、`KNOWN_ISSUES.md` §W、`EXPERIMENT_REVIEW.md` §17、`claude_operation_log.md`。本轮未改运行时（代码提交 `9ad45aca` 后运行，运行后仅新增分析脚本与文档/产物），未合并 main，等待审核。


## §14.145 独立调查状态实验（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

1. **分支、目标与边界**：从最新 `origin/main`（`5b32d5cd`，§14.141 正式深判 Base）新建 `codex/deep-investigation-state`，不继承 `codex/deep-abstention-diagnosis` 的 §14.144 运行时/提示词修改，仅将 §14.143、§14.144 结论与十项路线图作为文档衔接。本轮实施路线图第 2 项：将调查进度、工具执行状态与最终裁决分开表示，为 §14.146 调查与正式裁决阶段分离做准备。保持最终 `verdict`/`local_manipulation` 标签集合不变；**不修改快判、深判裁决策略、专家阈值、LAST CHECK、独立 synthesis 与任何模型可见提示词，不引入新动作标签，不限制 verdict 提交时机**；不做 SFT、200 图复测或千图，不合并 main。
2. **独立调查状态设计（`state_machine/investigation_state.py`）**：
   - **维度与能力**：`global_investigation` ↔ 能力 `whole_image_origin`（默认工具 `probe`）；`local_investigation` ↔ 能力 `local_manipulation`（默认工具 `trufor`、`pim`）。维度判定完全读取 `CapabilityRegistry` 绑定（按 `call_id → source → capability`），不按专家类名硬编码，后续替换/新增专家只改能力登记表。
   - **状态定义**：`Unmeasured`（无有效测量，且仍有适用工具可调用）；`Measured`（至少获得一份有效对应能力测量）；`Unavailable`（无有效测量，且已无适用工具可完成：无适用工具、全部适用工具失败或可用性移除）。初始无适用工具时为 `Unavailable`，否则 `Unmeasured`。
   - **转换规则**：任一有效测量→`Measured`；已 `Measured` 后另一位专家失败/可靠性低/响应低/证据冲突均保持 `Measured`（质量与测量状态分开记录）；一位局部专家失败而另一位仍可用→保持 `Unmeasured` 并保留继续调查能力；全部适用工具失败或无适用工具→`Unavailable`；预算耗尽单独记录，不改变调查状态，`can_retest = 仍有剩余适用工具且未预算耗尽`；`mark_tool_unavailable` 支持运行时可用性变化。每次工具返回、失败或可用性变化均更新 `last_change`/`last_status_change`/`history`。
   - **结构化字段**：每个维度记录 `dimension/capability/status/measured_tools/measured_experts/measurements(evidence_id)/failed_tools/failed_experts/failures/available_tools/available_experts/served_tools/served_experts/last_change/last_status_change/can_retest/budget_exhausted/termination_reason/evidence_quality/history`；`evidence_quality` 独立记录 `supports/strengths/reliabilities/conflict_observed/low_reliability_observed`，不参与状态判定。顶层 `investigation_state` 还记录 `budget`、`termination`、`history` 与 `consistency`（与真实 `evidence_chain`/`measured_sources`/`failed_sources` 对账）。
   - **复用现有事实**：控制器只在既有成功证据 token 入链处与失败分支调用 `record_measurement`/`record_failure`，工具/证据 ID 取自同一 `evidence_token`/`failed_sources`/`measured_sources`；与 `tool_status`、EvidenceLedger、专家注册表、预算/终止记录同源，不维护第二套工具事实。
   - **接口（供 §14.146）**：`InvestigationTracker(registry, served_tools)`、`record_measurement()`、`record_failure()`、`mark_tool_unavailable()`、`record_budget_exhausted()`、`record_termination()`、`status()/is_measured()/can_retest()`、`dimension_snapshot()/snapshot()`、`reconcile()`、`audit_trail()`、`prompt_state_lines()`（本轮未接入提示词）、`replay()`、`extract_investigation_record_fields()`。
3. **独立弃权原因审计（`state_machine/abstention_reasons.py`）**：
   - **不改变标签**：现有 `verdict`（Real/Fake/Uncertain）与 `local_manipulation`（Tampered/Not tampered/Uncertain）保持不变；新分类记录在独立的 `abstention_reasons`，按 `overall`/`local` 维度分开，每条含 `abstention_kind`（`model_active_abstention` / `system_execution_failure` / `none`）、`model_active_abstention`、`system_execution_failure`、`forced_by_budget`、`primary_reason`、`reasons`（含 source 与 snippets/details）、`objective`、`semantic_audit`、`notes`。
   - **原因码**：`unmeasured`（尚未获得必要测量）、`measurement_failure`（必要工具失败）、`tool_unavailable`（无适用可用工具）、`low_reliability`（已有测量但可靠性不足）、`conflicting_evidence`（有效证据实质冲突）、`ambiguous_response`（异常区域性质无法明确）、`insufficient_coverage`（具体疑点未有效覆盖）、`budget_exhausted`（调查/生成预算耗尽）、`format_failure`（未能生成有效裁决）、`other`（其他或无法确定）；保留原因目录说明。
   - **客观 vs 语义**：客观原因由控制器调查状态/失败记录/终止/预算/校验记录给出；语义原因仅从模型实际最终 reasoning/report 文本按句审计并保存命中片段，无法确定记 `other` 并标记 `no_auditable_reason_cue`，不推测模型意图；系统执行失败（无可解析裁决/最终校验失败/format/loop protection）与模型主动 Uncertain 分开记录；预算耗尽可同时作为客观原因且单列 `forced_by_budget`。
   - **记录落盘**：`state_machine/controller.py` 在最终裁决后（不写入 `final_verdict` 标签字段）将快照写入 `metadata`（经 counters 展平为 `investigation_state`/`global_investigation`/`local_investigation`/`abstention_reasons`）并加入 `run()` 返回；`scripts/run_independent_synthesis_14141.py` 与 `scripts/run_agent200_14142.py` 将同等字段复制到评测记录顶层（`global_investigation`、`local_investigation`、`investigation_state`、`abstention_reasons`、`abstention_reason_overall/local`、`abstention_kind_overall/local`）。未改变提示词（实测深判 44569 chars/`8270f418371e3fea`、快判 27754/`7d4bfa117fab7a84`、独立 synthesis 1865/`aad42ae1eeb5f3dd` 均保持）。
4. **回归测试**：新增 `tests/test_investigation_state_14145.py` 共 14 项，覆盖：①初始 global/local 均 Unmeasured；②单 PROBE 成功→global Measured；③单 TruFor 或单 PIM 成功→local Measured；④一位局部失败、另一位仍可用；⑤两位局部均失败→Unavailable；⑥已有局部测量后另一位失败保持 Measured；⑦低可靠性/低响应/专家支持冲突仍 Measured 且质量字段分离；⑧预算耗尽保留状态与 `can_retest=false`、格式失败记为系统执行失败并记录原因；另覆盖无适用工具初始 Unavailable、`prompt_state_lines`/`reconcile`/`replay`/记录提取接口、提示词哈希不变、控制器成功路径与“失败→另一位局部成功”真实 trace 字段与一致性。针对性测试 **14 passed**；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 96.53s**（退出码 0；较 main 基线 1933 passed 增加 14 项新增测试）。
5. **离线回放审计**（`scripts/analyze_investigation_state_14145.py`，不调用模型/专家；输出 `sft_data/investigation_state_14145_20261218/analysis/`；提示词核对 14141/143 全部 `8270f418371e3fea`）：
   - **数据**：§14.141 原 60 图正式深判轨迹（60/60）与 §14.143 33 张诊断 G 轨迹（33/33）；两套回放的调查状态与真实证据/执行记录一致性 **60/60、33/33**，`executed_order` 一致 60/60、33/33；0 不一致。
   - **首次提交 verdict 时状态**：§14.141：global `Measured` 55 / `Unmeasured` 5；local `Unmeasured` 55 / `Measured` 5；状态对 `Measured|Unmeasured` 55、`Unmeasured|Measured` 5；**55/60 首裁前未做局部测量**；首裁总体确定标签但 global 未 Measured **4 张**（`columbia canonxt19/11 edited`、`canong3 canon18/04 edited`，均首调 trufor 直接 Fake）；首裁局部确定标签但 local 未 Measured **17 张**（16 张 Not tampered + 1 张 Tampered，如 `eb_gen_081_ostrich__original`）。§14.143：global `Measured` 33、local `Unmeasured` 33（全部仅 probe 后首裁）；首裁总体确定标签但 global 未测 0；首裁局部确定标签但 local 未测 **1 张**（`columbia__canonxt_kodakdcs330_sub_01__edited` 错误 Not tampered，即 §14.143 #33）。
   - **最终结案时状态**：§14.141 global `Measured` 55 / `Unmeasured` 5（5 张全程只测局部、从未调用 probe：`51724 authentic` 与 4 张 `columbia ... edited`），local `Measured` 60；结案时总体确定标签但 global 未 Measured **4 张**（4 张 columbia edited 最终 Fake/Tampered），局部确定标签但 local 未测 0；已测工具：global probe 55/none 5，local trufor 52 / trufor+pim 8；失败工具 0。§14.143 global `Measured` 33、local `Measured` 33（trufor 21 / trufor+pim 12）；结案未测确定标签 0/0；失败工具 0。
   - **主动补测 vs LAST CHECK 后补测**：§14.141 实际执行调用 123 = 首调 60 + LAST CHECK 后补测 60（56 样本）+ 首裁后自主补测 3（3 样本）；自主补测 /（自主 + LAST CHECK 后补测）= **0.0476**，LAST CHECK 后补测占比 **0.9524**。§14.143 实际执行 78 = 首调 33 + LAST CHECK 后补测 44（33 样本）+ 首裁后自主补测 1；自主比例 **0.0222**，LAST CHECK 占比 **0.9778**。两套均无首裁前自主追调、无重复跳过。结果印证原 Base 严重依赖 LAST CHECK 退回补测。
   - **最终弃权原因分布**（全部为模型主动弃权，系统执行失败 0）：§14.141 总体 4：`low_reliability` 1、`ambiguous_response` 1、`unmeasured` 1（`51724 authentic`：PIM/trufor 已测但 global probe 未测）、`other` 1；局部 10：`low_reliability` 5、`ambiguous_response` 3、`insufficient_coverage` 1、`other` 1（全部原因计数 local：low 5、ambiguous 5、coverage 3、other 1）。§14.143 总体 8：`ambiguous_response` 4、`low_reliability` 3、`other` 1；局部 33：`low_reliability` 19、`ambiguous_response` 8、`insufficient_coverage` 4、`other` 2（全部原因计数 local：low 19、ambiguous 19、coverage 13、other 2；overall：ambiguous 5、low 3、coverage 3、other 1）。语义原因按最终 reasoning/report 句级线索审计并保留片段；不能归入已知线索的记 `other`，不推测意图。
   - **获得局部证据前后裁决变化**：§14.141 55/60 首裁在局部测量前；首裁→局部测量后首裁局部迁移：Uncertain→Not tampered 20、Uncertain→Uncertain 9、Uncertain→Tampered 9、Not tampered→Not tampered 15、Not tampered→Tampered 1、Tampered→Tampered 1；总体：Fake→Fake 26、Real→Real 17、Uncertain→Uncertain 3、Uncertain→Real 3、Uncertain→Fake 5、Real→Fake 1；首裁→终裁局部 Uncertain→Not 20、Uncertain→Uncertain 10、Uncertain→Tampered 9、Not→Not 15、Not→Tampered 1、Tampered→Tampered 5；局部测量后首裁→终裁 0 变化（35/10/15 锁定）。§14.143 33/33 首裁在局部测量前；首裁→局部测量后首裁局部 32 张 Uncertain→Uncertain、1 张 Not tampered→Uncertain（#33 补测新证据后纠正），总体标签 33/33 不变；首裁→终裁、局部测量后首裁→终裁均同（33/33 终裁局部 Uncertain）。说明当前 Base 首裁过早且局部证据后很少改变终裁；§14.146 需在正式裁决前显式展示调查状态并允许模型先决定调查充分性。
   - **状态示例（回放）**：§14.141 `genimage__Midjourney__303_midjourney_198__q95` 首裁 `global Measured (probe), local Unmeasured (available trufor,pim)` → 终裁 `global Measured, local Measured (trufor, available pim)`；§14.143 `genimage__BigGAN__569_biggan_00074__q95` 首裁 `global Measured(probe), local Unmeasured` → 终裁 `global Measured, local Measured(trufor, available pim)`，局部弃权主因 `insufficient_coverage`（原文线索审计）。回归测试示例：两位局部均失败→`Unavailable`（`available_tools=[]`, `can_retest=false`）；已有 TruFor 后 PIM 失败→`Measured` 保持、`failed_tools=[pim]`；预算耗尽→状态不变、`budget.exhausted=true`、`can_retest=false`；格式失败→`system_execution_failure`/`format_failure`、状态不变。
6. **§14.146 调查与裁决分离建议（本轮未实施）**：
   - **阶段与状态源**：在控制器加入显式 `phase`（`investigation` → `judging` → `closing/verdict → frozen`）；`InvestigationTracker` 继续作为唯一调查事实源，每轮工具返回/失败/可用性变化/预算变化后更新；`prompt_state_lines()`/结构化 `dimension_snapshot()` 可作为下一阶段状态提示的输入，但只呈现“是否已获得测量、有哪些工具/缺口/是否仍可补测”，不替模型判断充分性或证据支持。
   - **流程**：① investigation 阶段只允许观察原图、自主调用专家（保留现有 `<call_x>` 与工具自主权）、接收证据并更新状态；模型看到的提示在 §14.146 新增调查状态摘要与“是否充分”决策提示（本轮不改提示）；② 模型显式决定“调查充分/无需继续”后进入 judging/正式裁决阶段（建议新增一个明确阶段切换动作，避免把早期 `<verdict>` 直接当正式裁决；保持模型可自主决定补测，不强制逐专家调用）；③ 正式 verdict 提交后仍走当前 LAST CHECK（若触发 retest，则回到调查状态更新并更新正式裁决），全部校验/冻结后独立生成 synthesis；④ 记录每阶段/每次 verdict 的 `investigation_state`，用于比较“正式首裁”时状态、LAST CHECK 补测比例及准确率/成本。
   - **建议顺序与验收**：先加开关做小批验证（不改变默认行为/提示哈希）；回归测试覆盖阶段切换、提前 verdict 处理、LAST CHECK 后补测、状态提示不改变标签集合；再按原 60 图对照（§14.143/§14.144 结论为历史参照，不继承 §14.144 运行时代码/提示词），验收目标为减少“Unmeasured 时提交确定标签”和 LAST CHECK 被动补测，同时不引入 §14.144 的 Tampered 召回/总体准确率回退；确认后再评估 SFT/200 图。
7. **验证、交付与状态**：运行时代码新增 `state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`，修改 `state_machine/controller.py`、`scripts/run_independent_synthesis_14141.py`、`scripts/run_agent200_14142.py`；新增 `scripts/analyze_investigation_state_14145.py`、`tests/test_investigation_state_14145.py`；产物 `sft_data/investigation_state_14145_20261218/{README.md,reference_14143_selection.json,analysis/{report.md,summary.json,per_sample_14141.csv/json,per_sample_14143.csv/json},smoke3/（3 张真实运行验证）}`。**未改提示词、快判/深判裁决策略、专家阈值、LAST CHECK、独立 synthesis、标签集合、动作标签与 verdict 提交时机；未完成/未启动第 3–10 项、SFT、200 图或千图；不合并 main；完成后等待审核。**

8. **真实运行记录验证（smoke3，2026-12-18 12:42–12:48 CST）**：选取 §14.141 原60图 3 张代表样本（`autosplice__44747__edited`、`genimage__SD15__836_sdv5_00039__q95`、`mnw__Real__DIV2K_valid_HR__0879__q95`），以原正式深判配置与 baseline60 缓存真实运行（`sft_data/investigation_state_14145_20261218/smoke3/`，`run_meta` 记录工作区运行于基础提交 `5b32d5cd` 之上的 §14.145 未提交修改；prompt 44569 chars/`8270f418371e3fea` 与基线一致；模型 Qwen3-VL-8B-Instruct Base `0c351dd0`，NVIDIA vGPU-32GB）。3/3 记录完成、0 failures、0 protocol/validation/evidence_check 失败；实际 trace `metadata` 与 `records` 顶层均包含 `global_investigation`/`local_investigation`/`investigation_state`/`abstention_reasons` 及平铺弃权原因字段；3/3 `state_consistency.consistent=true`（与 evidence token/measured/failed 对账一致）；3/3 最终标签、调用顺序与模型轮次与 §14.141 基线完全相同（`Fake/Tampered probe>trufor 4 轮`、`Fake/Tampered probe>trufor>pim 5 轮`、`Real/Not tampered probe>trufor 5 轮`）；3/3 独立 synthesis completed 且冻结字段/证据链保持；3 张均总体/局部弃权原因 `kind=none`。状态示例：样本1 `global Measured(probe,available=[]); local Measured(trufor,available=[pim],can_retest=true)`；样本2 `global Measured(probe); local Measured(trufor,pim,available=[],can_retest=false)`；样本3 `global Measured(probe); local Measured(trufor,available=[pim],can_retest=true)`。完整汇总见 `smoke3/smoke_summary.json`。该 smoke 仅验证真实运行时记录/状态一致性与提示词/标签不变，不用于准确率结论，不重跑完整60图。


## §14.146 深判调查与裁决分离实验（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

1. **目标与范围**：基于 §14.145（`a25f9640`）实施路线图第 3 项：在深判中加入显式的“调查阶段 → 正式裁决阶段”流程与新动作 `<finish_investigation>...</finish_investigation>`，让模型在提交正式 verdict 前自主完成/结束证据调查；同时完善 §14.145 两处工程问题：关键节点独立调查状态快照、调查状态与控制器真实工具权限/预算同步。先用原16张代表样本（§14.114/§14.115/§14.124 清单）做 A/B 对照（A=§14.141 正式深判 Base 的对应16条记录；B=本实验16张重跑），不扩到完整60图。
2. **开关与边界**：新增独立深判开关 `FORENSIC_DEEP_SEPARATED_PHASES=1`（缺省关闭；关闭时保持 §14.145 原有行为与提示词哈希）。仅作用于深判 v3；快判、FIRST LOOK、独立 synthesis、专家权重/阈值/解码方式、单次生成预算（2048）与专家调用预算（5）不变。为容纳 finish_investigation、正式裁决及 LAST CHECK 返查所需的模型轮次，实验组深判模型轮次预算由 6 调整为 9（+3，保留正式裁决/复核空间；记录同步），其余预算不变。本轮不继承 §14.144 提示词修改，不改专家阈值/标签集合/LAST CHECK 语义/独立 synthesis；不合并 main，不做 SFT、200 图复测或千图。
3. **阶段协议设计**：
   - **调查阶段**：首调保留 PROBE/TruFor/PIM 全部权限；每轮合法动作仅为一个现有 `<call_x>` 或一个 `<finish_investigation>说明…</finish_investigation>`；禁止输出 `<verdict>`（提前 verdict 由客户端校验与控制器双重拒绝，不执行为正式裁决、不发 LAST CHECK、不静默改标签，并记协议违规）。调查输出不要求/不允许提前填写最终标签；模型可连续多轮自主调用不同专家，无固定顺序/最低专家数/必调专家；结束调查由模型在 `<finish_investigation>` 中说明已覆盖问题、剩余不确定性、未用工具为何无需调用；结束动作本身不算 verdict，不触发 LAST CHECK。
   - **阶段切换与正式裁决阶段**：合法 finish 后控制器保存 finish 原因/状态快照、切换至 `verdict` 阶段与正式裁决系统提示，并注入简短阶段切换提示（要求依据完整会话原图、实际证据、候选区域、调查状态与结束理由，按当前深判 verdict schema 提交正式裁决）；正式裁决阶段仅允许 `<verdict>`，拒绝/不执行任何 `<call_x>` 与 `<finish_investigation>`；保留当前 main 裁决语义、证据强度定义、候选归属、同区引用与最终标签一致性校验，不继承 §14.144 提示词修改。正式裁决阶段的工具权限同步为不可调用，但未测量维度仍保持 `Unmeasured` 并保留 `unused_tools`，不误记 `Unavailable`。
   - **LAST CHECK 衔接**：保留现有 LAST CHECK、review permission、去重、工具去重、最终校验与预算机制。复核仅涉及格式/引用/报告/标签一致性（rewrite-only）时留在 `verdict` 阶段让模型重写 verdict，记为纯裁决重写；复核允许补测（normal/retest）时返回 `investigation` 阶段、恢复允许补测的工具权限与提示，模型可自主调用补测或输出 finish 说明现有证据已足够；获得新证据更新状态后再次 finish → 正式裁决。分别统计调查阶段主动补测、LAST CHECK 后补测、纯裁决重写；避免 finish 与 verdict 间无效循环，预算耗尽沿用现有合法结案/失败记录，控制器不静默修改标签。
4. **提示词与协议**：复用现有深判基础提示并派生阶段版本（原始 44,569 chars/`8270f418371e3fea` 保持不变；调查版替换动作结构与规则中与 verdict 冲突处，正式版保留完整裁决语义并移除工具调用动作指引）；通过 `InvestigationTracker.prompt_state_lines()`/等价结构化 `prompt_state_block()` 在每次证据返回与阶段切换时投递客观调查状态（`global_investigation/local_investigation` 的 status、measured、remaining/unused、当前阶段、当前允许动作、预算），明确 `Measured` 仅表示已获有效测量、不代表证据充分；保存修改前后实际系统提示、状态提示、阶段切换/返回提示原文与 chars/token 统计。解析器扩展 `finish_investigation` 顶层动作与 `protocol_mode="investigation"` 校验；Qwen 客户端补充调查阶段格式纠正文案。
5. **§14.145 工程完善**：
   - **关键节点快照**：复用 `InvestigationTracker`，在初始、专家调用前后、每次 finish、每次正式 verdict、LAST CHECK 反馈/返回调查、最终结案记录独立快照（节点/阶段/模型轮次/动作类型/tool、global/local 状态与已测/evidence_id/失败/剩余工具、剩余专家调用与模型轮次预算、finish 理由/返回原因等），写入 trace/records/runner 顶层字段。
   - **权限与预算同步**：`InvestigationTracker` 新增执行上下文（phase、phase 是否允许工具、LAST CHECK 实际允许工具、专家调用余量、模型轮次余量、强制结案/rewrite-only），动态计算 `available_tools`（当前阶段立即可调用）、`unused_tools`（尚未测量/失败工具）与 `can_retest`；将“仍有未使用专家”和“当前阶段允许立即调用”分开，正式裁决阶段禁调不改变未测维度状态，预算/强制结案/LAST CHECK 权限与实际控制器同步。
6. **工程验证与测试**：新增针对性回归测试覆盖：首调不同专家与连续自主调用；单专家与多专家 finish；调查阶段提前 verdict 协议处理；finish 解析与阶段切换；正式裁决阶段禁工具；LAST CHECK 返回调查及纯裁决重写；工具失败/不可用/预算耗尽与权限状态同步；快照写入及最终 verdict/证据链冻结。按需先真实运行少量样本确认阶段切换，再完成其余16张（有效结果并入统计）。运行沿用同一 JPEG-q95 输入、Base Qwen3-VL-8B-Instruct@0c351dd0 BF16/greedy/non-thinking、三专家池、阈值与 baseline60 缓存；记录实际 GPU/环境与基线差异。
7. **16图对照与交付**：A=§14.141 原16条记录，B=§14.146 重新运行；输出判断能力（总体判对/弃权/真图FP、局部Tampered检出/FP/弃权、同时判对、mask-bbox IoU、mask-pixel IoU）、自主调查（首调分布、首次正式裁决前全局/局部测量覆盖、首裁前≥2专家、未测确定标签分类、调查主动补测/LAST CHECK后补测、PIM自主复核与采纳、单/双/三专家结案、finish理由合理性）、成本稳定性（调用数、调查/裁决/复核轮次、finish次数、格式重试/截断/预算/协议失败、token、调查/synthesis/端到端耗时）与16图逐图表（首调→后续顺序→首裁状态→LAST CHECK→最终结论），附代表性能改善/退化案例原文、工具证据与阶段转换；分析是否真正提前主动补测、是否减少被动补测并保留单专家结案、强局部证据采纳、PIM复核、机械全调、质量/成本变化。更新 plan.md/KNOWN_ISSUES/EXPERIMENT_REVIEW/claude_operation_log，保留历史编号；代码与实验结果分别提交推送当前分支；本轮完成后停止等待审核，不扩60图、不合并 main、不 SFT/200图。


## §14.146 实施与16张对照结果（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

1. **代码/测试提交**：`57532697 feat(plan-14.146): separate deep investigation and formal verdict phases`、`0c4cc18f`（16样本清单+§14.141基线）、`f2ddd7d0`/`128022d4`/`bb0adfea`（runner/分析脚本/统计修正）。新增/修改：`utils/parser.py`、`mllm/qwen_client.py`、`mllm/message_builder.py`、`state_machine/investigation_state.py`、`state_machine/controller.py`、`state_machine/halting_v3.py`、`main.py`、`scripts/run_deep_phased_14146.py`、`scripts/analyze_deep_phased_14146.py`、`tests/test_deep_phased_investigation_14146.py`；既有两评测 runner 在开关开启时复制 phase 字段。开关 `FORENSIC_DEEP_SEPARATED_PHASES` 默认关闭；仅深判 v3；关闭保持 §14.145 行为与冻结提示 44,569 chars/`8270f418371e3fea`。
2. **阶段/提示/快照/权限实现**：
   - 调查阶段只接受 `<call_x>` 或 `<finish_investigation>...</finish_investigation>`，提前 `<verdict>` 由 parser/Qwen 客户端校验与控制器双重拒绝（不触发 LAST CHECK、不改标签）；合法 finish 后切换正式裁决阶段并投递阶段切换提示；正式阶段只接受 `<verdict>`，拒绝工具调用与重复 finish；LAST CHECK 允许补测时返回调查阶段（13 次），rewrite-only 留正式裁决（13 次）、纯裁决重写 14 次；模型轮次预算 6→9，单次生成 2048 与专家调用预算 5 不变，其余配置不变。
   - 调查阶段 system 46,026 chars/9,696 tokens/`6e9917b484025331`（+1,457/+170）；正式裁决阶段 44,174/9,359/`2ceea5e43b445c2e`（-395/-167）；阶段切换模板 590/212/`a6eaafc2484b7648`；LAST CHECK 返回模板 250/122/`007b80041340e8fc`；schema 行 369/111/`57f93864bcf8f928`。状态提示通过 `prompt_state_block` 投递 status/measured/remaining/unused/phase/actions/budget，并注明 Measured 不代表证据充分或支持标签；原文保存在实验目录 `analysis/prompts/` 与每条 trace 的 `phase_protocol.prompt_artifacts`/`prompt_messages`。
   - 快照覆盖初始、每次专家调用前后、每次 finish、每次正式 verdict、LAST CHECK 反馈/返回、强制结案、最终结案，写入 trace metadata、result 与 records；16图累计 initial16、expert_call_before/after各45、finish29、finish_phase_switch29、formal_verdict43、last_check_feedback26、last_check_return13、final_closure16；状态与真实证据/执行记录对账一致 16/16。
   - `InvestigationTracker` 同步执行上下文（phase/tools_allowed/allowed_tools/剩余专家调用与模型轮次/强制结案/LAST CHECK retest 权限），区分 `unused_tools` 与 `available_tools`；正式裁决阶段工具暂不可调时未测维度仍为 `Unmeasured`、`unused_tools` 保留，不误记 `Unavailable`；控制器/测试覆盖失败→另一局部成功、双局部失败、无适用工具、预算耗尽与强制结案。
   - 回归测试 `tests/test_deep_phased_investigation_14146.py` 16项；全量 `pytest -q` **1963 passed, 6 skipped, 2 warnings in 96.73s**（退出码 0；代码提交前运行；运行时文件之后未改）。
3. **16张真实运行（pilot3 + rest13，均纳入正式统计）**：2026-12-18 13:33:30–14:37:37 CST；Qwen3-VL-8B-Instruct Base `0c351dd0`/BF16/greedy/non-thinking，三专家+缓存；A 为 §14.141 原16条记录；B 16/16 完成、0 failures、0 protocol/validation/evidence_check 失败；格式重试 6（investigation 3/review_investigation 2/review_verdict 1）、截断 4、协议违规 0、预算/强制结案 0；synthesis 完成 16/16、冻结字段保持 16/16、证据链保持 16/16。A 环境记录 RTX 4080 SUPER 32GB；B 运行记录 NVIDIA vGPU-32GB 同 32GB/torch/CUDA/transformers，具体见 `run_meta.json`。
4. **判断能力（A→B）**：总体判对 14→13（0.8750→0.8125）、总体弃权 2→1、真图 FP 0/4→2/4、Fake 检出 12→11；局部 Tampered 4/8→4/8、未编辑局部 FP 1/8→2/8、编辑局部弃权 1/8→3/8、未编辑局部弃权 3/8→2/8、局部正确 8→8、总体+局部同时判对 8→8；mask-bbox IoU 0.3256→0.4011（+0.0755）、mask-pixel 0.2768→0.3097（+0.0329），命中≥0.1 均 4/8。IOU 提升来自已检出框贴合（如 67476、026 bird edited），但局部 FP/编辑弃权与真实图误报恶化。
5. **自主调查行为（A→B）**：首调分布均 probe14/trufor2/pim0；B 首正式裁决前 global 已测14/16、local 已测2→4/16、两维均已测0→2/16、已测≥2专家0→2/16；首裁总体确定但 global 未测1→2（B 51724 authentic/columbia 均为 local Tampered 支持 Fake 的合理类），首裁局部确定但 local 未测2→3（B 0858/55762/026 bird original 为 local Not tampered 未测类）；B 调查阶段主动补测 4 次（仅 0824、3aac 各2），A 0；B LAST CHECK 后补测 25 次（13样本）vs A 18 次（15样本），LAST CHECK 返回调查 13 次、rewrite-only 13 次、纯重写 14 次、正式 verdict 43 次；B finish 共29次（16/16），初始 finish 时已测专家数分布 1:14、3:2，后续 finish 3:12、2:1；最终单/双/三专家 B 1/1/14 vs A 1/11/4。结论：模型仍多在首位专家后尽早 finish，没有减少 LAST CHECK 被动补测，最终三专家比例主要由复核返回补齐驱动。
6. **PIM/成本与稳定性（A→B）**：PIM 调用样本 5→15（总次数 5→15）；A 首裁前0/LAST CHECK后4/首裁后其他自主1；B 首正式裁前2（0824、3aac）/LAST CHECK后13/其他0；PIM 增加但主要在首次正式裁决后/复核返回。专家调用 35→45（均值2.188→2.812），模型轮次 80→118（均值5.0→7.375）；阶段轮次 B investigation74、verdict44、review27（review_investigation13/review_verdict14）、forced0；输入 token 1,380,428→2,472,188，输出 token 38,582→60,820；端到端均值 133.36→234.30s（P95 225.45→396.17s），调查均值 123.06→221.91s，synthesis 均值 10.24→12.29s；峰值显存 29.72→29.95GB。
7. **逐图变化与案例**：改善 3（eb_gen_024_cat__original、eb_gen_026_bird__edited、genimage__Real__3aac7d1b...）；退化 4（eb_gen_024_cat__edited、mnw__Real__DIV2K_valid_HR__0824__q95、eb_gen_110_gecko__edited、genimage__Midjourney__303_midjourney_198__q95）；标签变化 10。代表案例（`analysis/report.md` §6/`analysis/cases.json`）：024 original Fake/Uncertain→Fake/Not tampered（局部改善）；026 bird edited Fake/Uncertain→Fake/Tampered（局部+定位改善，IoU 0→0.5702）；3aac Uncertain/Uncertain→Real/Not tampered（首正式 Real/Tampered 经2次重写修正，总体/局部改善）；024 edited Fake/Tampered→Fake/Uncertain（局部退化）；0824 Real/Not→Fake/Tampered（真图FP+局部FP，退化）；51724 authentic Uncertain/Uncertain→Fake/Tampered（真图FP，标签变化）；案例附原始 MLLM 输出、实际工具证据与阶段转换记录。
8. **结论/状态**：工程实现、协议、快照与权限同步通过；本轮 Base 在调查/裁决分离形态下仍存在“首专家后过早 finish”、“LAST CHECK 依赖未减反增”、“真实图局部过度采纳（0824/51724 authentic）”、“总体/局部准确率未升、成本显著增加”等问题，**不支持直接扩到完整60图或合并 main**；后续建议另开实验针对提前 finish 的提示/决策校准与真实图局部 FP 校准，再评估是否扩60图。交付 `sft_data/deep_phased_investigation_14146_20261218/`（README、samples_16、baseline_16、records/run_meta、runs/pilot3+rest13、analysis/{report.md,summary.json,per_image_16.csv/json,cases.json,prompt_comparison.json,prompts/}）；本轮未做 SFT、200图/千图复测、未合并 main，完成后停止等待审核。


## §14.147 深判双调查目标与结束调查策略实验（设计计划，2026-12-18，分支 `codex/deep-investigation-state`）
1. **目标与边界**：在 §14.146 调查/正式裁决分离架构上，仅修改深判用户请求、调查阶段任务/结束调查策略与 LAST CHECK 反馈动作一致性，验证是否减少“总体判完即跳过局部”和被动补测；保持现有专家证据包、分数阈值、候选区域策略、局部裁决语义、冻结深判基础提示 44,569 chars/`8270f418371e3fea`、正式裁决语义/schema、快判/FIRST LOOK/独立 synthesis、轮次预算9、专家预算5、max_new_tokens=2048 及推理配置不变，不继承 §14.144 修改。同一批16张代表样本做 A=§14.141 Base、B=§14.146、C=§14.147 对照，重点 B→C 并保留 A→C。
2. **双调查目标用户请求与传递**：新建共享用户请求常量；深判实际投递给 MLLM 的首轮用户请求改为分别回答（1）总体是否存在 AI 生成/局部篡改等造假；（2）是否存在添加/删除/替换/重绘等局部内容编辑及定位/依据，两目标独立调查、即使总体 Fake 仍需判断局部编辑、自主选专家并分别给出判断/证据/不确定性。检查 `mllm/message_builder.py`、`QwenVLClient`/`Qwen3VLClient`、`main.py` 请求构建与传递以及 `utils/logger.py` trace 初始会话，确保实际模型输入与 trace 均使用新版深判请求；快判请求不变。保存修改前后实际请求原文、字符数、token 数及 hash。
3. **调查阶段提示与结束依据**：更新调查阶段任务描述/规则/finish 指引：明确两个独立目标及关系（整图 AI 生成图也可能有后续局部编辑；PROBE 高分支持总体 Fake 但不可替代局部调查；可靠局部篡改证据可同时支持局部 Tampered 和总体 Fake；独立不等于固定工具数）；把仅评估单一“judgment”的表述统一为对两个目标分别评估；每次证据返回按四项（总体是否充分、局部是否有效调查/需定位、剩余专家能否实质改变任一分项/定位/解释、继续或结束）决定。未测时不能仅凭总体结论不变、原图自然、无肉眼异常跳过局部调查；局部可靠证据已支持总体 Fake+局部 Tampered+定位且剩余专家不能实质改善时可结束。已测时 Measured 仅表示有效测量，按强度/同区可靠性/覆盖/图像内容/疑点决定复核；TruFor 充分可靠可直接采纳无需为补齐调 PIM；TruFor 候选具体疑点/低可靠/覆盖不足/定位不清可调 PIM；PIM 首调不足可调 TruFor；有效局部测量无值得调查异常可结束局部调查；实质分歧结合证据决定。保留 `<call_x>`/`<finish_investigation>` 动作标签与 parser，调查阶段不要求提前输出 verdict/标签；finish_investigation 需分别说明总体/局部问题已获支持或限制、为何剩余工具无法实质改善判断/定位/证据解释；控制器不强制两维测量/PIM/最低调用数、不加新结案拦截，保留自主首调/顺序/补测/结束。
4. **LAST CHECK 动作一致性反馈**：检查 LAST CHECK 各类反馈生成、合并、最终投递与返回模板；在分离阶段按反馈类别统一动作协议：（a）允许补测/返回调查阶段：保留具体复核问题与缺失证据说明，删除/替换要求立即重新提交 verdict 的指令，只允许调用当前可用专家或输出 `<finish_investigation>`；补测后重新评估两目标自主继续/结束，不机械调用全部剩余专家；（b）留在正式裁决纯重写：只要求依据已有证据重新提交合法 `<verdict>`，不出现工具调用指引/不可执行专家提示；（c）多项复核合并共享同一动作头，确保系统提示、反馈、调查状态、parser 接受动作一致；保留现有触发条件、复核权限、去重与预算。记录不同反馈类型/合并前后原文。
5. **工程实现/测试**：新增针对性回归测试：快判/深判实际请求独立；新版深判请求进入模型输入与 trace；调查阶段可连续自主调用不同专家；单专家证据充分仍可合法 finish；LAST CHECK 返回调查反馈不再要求提交 verdict；纯重写阶段不出现工具调用指令；多项复核合并动作协议一致；既有 §14.145/14.146 测试通过。保存修改前后用户请求、调查系统提示、finish_investigation 提示、LAST CHECK 反馈原文及字符/token 统计。全量 pytest 通过后先提交代码。
6. **C组真实运行与三组分析**：复用 §14.146 `samples_16.json`、JPEG-q95/缓存/配置与同一三专家、Base Qwen3-VL-8B-Instruct@0c351dd0、greedy/non-thinking；先 pilot3 检查实际请求/阶段/动作协议正常，再自动完成其余13张，正常结果纳入统计。分析 A/B/C 自主调查能力（首调、首位专家后立即 finish、首裁前≥2专家、首裁前 global/local/两维覆盖、局部未测确定标签、主动补测、LAST CHECK 后补测/返回调查、PIM 首裁前与复核后调用、单/双/三专家结案、两位已足仍调第三位）、判断效果（总体判对/弃权/真图FP/Fake检出；局部 Tampered/FP/弃权；both；mask-bbox/pixel IoU）、成本稳定性（专家调用、调查/正式裁决/复核轮次、finish 次数/纯重写、token、格式重试/截断/协议失败/预算耗尽、调查/合成/端到端耗时）。输出16张逐图三组表（首调专家→首次 finish 前调用顺序→首次 finish 理由→首次正式裁决→LAST CHECK→最终调用顺序→最终裁决）；重点复查 AutoSplice 44747/67476/55762、EditBench 024/026/110、MNW 0824、GenImage 3aac、AutoSplice 51724 authentic、Columbia sub19 edited；附首次 finish 原文、调用依据、LAST CHECK 反馈原文；回答六问（自主调查是否增加、被动推动是否减少、合理单/双专家结案是否保留、新增调查是否改善检测/局部/定位、轮次成本是否下降、是否值得扩60图）。
7. **交付**：结果目录 `sft_data/deep_dual_investigation_14147_20261218/`（samples_16、records/run_meta、runs/pilot3+rest13、analysis/含 report/summary/per_image_16/cases/prompts/prompt_comparison、README）；更新 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`，保留历史记录；代码与实验结果分别提交并推送 `codex/deep-investigation-state`；完成后停止等待审核，暂不扩60图、不合并 main、不做 SFT/200图复测。


## §14.147 实施与16张A/B/C结果（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

1. **代码/测试提交与分析工具**：`8ec469f5 feat(plan-14.147): dual investigation targets and action-consistent LAST CHECK`（新增 `user_requests.py`、修改 `mllm/message_builder.py`/`mllm/qwen_client.py`/`mllm/qwen3_client.py`/`main.py`/`utils/logger.py`/`state_machine/controller.py`、新增 `tests/test_deep_dual_investigation_14147.py` 10项）；`b80fd6b8 feat(plan-14.147): add A/B/C three-arm analysis script`（`scripts/analyze_deep_dual_14147.py`）。全量 `pytest -q` **1973 passed, 6 skipped, 2 warnings in 97.53s**（代码提交前，退出码0）。运行沿用 `scripts/run_deep_phased_14146.py` 同一配置（arm=`deep_dual_14147`，`FORENSIC_DEEP_SEPARATED_PHASES=1`，轮次预算9，专家预算5，max_new_tokens2048），模型/专家/阈值/候选策略/局部语义/独立 synthesis 不变，不继承 §14.144；快判/FIRST LOOK/synthesis 不变，基础深判冻结提示44,569/`8270f418371e3fea`与正式裁决提示44,174/9,359/`2ceea5e43b445c2e`保持。
2. **请求/提示/LAST CHECK 实现**：
   - 用户请求改为双独立调查目标（总体造假 vs 局部内容编辑/定位），`build_messages` 通过 `request_mode` 构造，`QwenVLClient`/`Qwen3VLClient`/`main.build_pipeline` 透传，`SessionLogger` 深判 trace 初始会话同步；快判实际请求保持旧版。B/C 实际 trace 首轮 `prompt_text` 提取核验：B==旧请求 True、C==新请求 True；用户请求 63 chars/38 tokens/`0b467349a8676bec` → 207/117/`88c5a93948f0fa6f`（+144/+79 tokens）。
   - 调查阶段 system 46,026/9,696/`6e9917b484025331` → 51,127/10,617/`141d23d8da350928`（+5,101 chars/+921 tokens），明确两独立目标及关系、未测/已测结束依据、TruFor 充分可靠可不调 PIM、具体疑点可调 PIM、PIM 首调不足可调 TruFor、无固定调用数/无最低调用数/控制器不强制两维或 PIM；finish 提示块 1,781/346/`49557806432fa29c` → 2,344/441/`e1bcd97e69a40649`（+563/+95）；LAST CHECK 返回模板 250/122/`007b80041340e8fc` → 371/196/`a04bceeb22bd0362`（+121/+74）；正式裁决/阶段切换/schema 未变。
   - 分离阶段 LAST CHECK 统一按权限动作生成/合并反馈：返回调查仅允许当前允许专家 `<call_x>` 或 `<finish_investigation>`，保留具体缺失证据、删除重新提交 verdict 指令；rewrite-only 仅要求依据已有证据重交合法 `<verdict>`、无工具调用指令；多项复核共用单动作头；修复 local_closing final note 选用缺陷。反馈动作审计：B normal 13 条全部 13 冲突（含“重新输出 `<verdict>`”/缺 finish）、rewrite-only 13 条 0 冲突；C normal 6 条 0 冲突且均含两目标+finish 指引、rewrite-only 10 条 0 冲突。保留 LAST CHECK 触发/权限/去重/预算，状态提示/系统提示/parser 动作同步。
3. **16张真实运行（pilot3 + rest13 均纳入统计）**：2026-12-18 15:09:26–15:19:53（pilot3 3/3）与 15:20:19–16:06:39 CST（rest13 13/13）；Qwen3-VL-8B-Instruct Base `0c351dd0`/BF16/greedy/non-thinking，NVIDIA vGPU-32GB（32760MiB）/torch2.5.1+cu124/CUDA12.4/transformers5.14.0；C 16/16 完成、0 failures、状态与证据对账一致16/16；协议违规0、提前 verdict0、正式阶段调用/重复 finish 拒绝0、预算/强制结案0；格式重试4、截断4、重复调用跳过请求2（44747、0824）；**verdict 校验失败1/16**（`columbia__canonxt_kodakdcs330_sub_19__edited`：LAST CHECK rewrite-only 后仍提交非法 `Uncertain/Tampered` 并用尽轮次，`synthesis_status=skipped_invalid_verdict`）；synthesis 完成15/16、冻结字段保持/证据链保持16/16；快照节点 initial16、expert_call_before/after各50、finish22、phase_switch22、formal_verdict35、last_check_feedback16、last_check_return6、final_closure16。
4. **判断效果（A/B/C）**：总体判对 14/13/13、总体弃权 2/1/2、真图FP 0/2/1、Fake检出 12/11/11；局部Tampered 4/4/4、未编辑局部FP 1/2/1、编辑局部弃权 1/3/2、未编辑局部弃权 3/2/3、局部正确 8/8/8、both 8/8/7；IoU bbox .3256/.4011/.3097、pixel .2768/.3097/.2512；检出Tampered子集IoU bbox .6512/.8021/.6194、pixel .5536/.6194/.5023；IoU≥0.1命中4/4/3。B→C真图FP/局部FP降低（2→1、2→1），但both 8→7、IoU下降；局部T未升。
5. **自主调查/结案结构（B→C）**：首位专家后立即finish 14/16→5/16；首正式裁决前 global/local/两维已测 14/4/2→15/12/11，≥2专家 2→11/16；首调 probe/trufor/pim 14/2/0→15/1/0；调查阶段主动补测 4→22次；LAST CHECK后补测 25→10次（样本13→5）、返回调查13→6次（样本13→5）、rewrite-only 13→10次、复核轮次26→16、pure rewrites 14→13、finish 29→22；最终单/双/三专家 A=1/11/4、B=1/1/14、C=0/0/16；**C 16/16前两位专家已覆盖两维仍调第三位，11/16在首次finish前自主调完三位（probe→trufor→pim），5/16仍首位后finish（55762/026 orig/0824/Midjourney303/columbia sub19）后经LAST CHECK补齐**——未保留合理单/双专家结案（B single TruFor columbia sub19 与 double 51724 authentic 均消失），从机械提前finish转为机械三位。
6. **PIM/成本稳定性（A/B/C）**：PIM调用样本 5/15/16，次数 5/15/16；首裁前调用 0/2/11、LAST CHECK后/首裁后 4/13/5、复核返回后 0/13/5。专家调用 35/45/48（均值2.188/2.812/3.0）；模型轮次 80/118/110（5.0/7.375/6.875）；阶段轮次 B investigation74/verdict44/review27（review_inv13/review_ver14）→C 72/38/20（review_inv6/review_ver14）；输入token 1,380,428/2,472,188/2,290,174（B→C −7.4%）、输出38,582/60,820/56,754（−6.7%）；端到端均值133.36/234.30/212.51s（B→C −9.3%，P95 225.45/396.17/290.70s，−26.6%），调查均值123.06/221.91/200.77s，synthesis均值10.24/12.29/11.64s；峰值显存29.72/29.95/29.57GB。
7. **重点样本**：AutoSplice 44747 A/B/C `Fake/Tampered`（C 首次finish前三位全调、无LAST CHECK、IoU .8034/.6073保持）；67476 A/B `Fake/Tampered`→C `Fake/Uncertain`（IoU .8456/.5917→0，退化）；55762 A/B `Fake/Not tampered`→C `Fake/Tampered`（IoU 0→.0407/.0423，局部改善但仍首位probe后finish+LAST CHECK返回补齐）。EditBench 024 edited A `Fake/Tampered`→B `Fake/Uncertain`→C `Fake/Tampered`（IoU 0→.6443/.5904恢复）；024 original A `Fake/Uncertain`→B/C `Fake/Not tampered`；026 original A/B `Fake/Not tampered`→C `Fake/Uncertain`（退化）；026 edited A `Fake/Uncertain`→B `Fake/Tampered`→C `Fake/Not tampered`（IoU .5702/.5095→0退化）；110 A `Fake/Not`、B `Uncertain/Uncertain`→C `Fake/Uncertain`（总体改善、局部仍弃权）。MNW 0824 A `Real/Not`、B `Fake/Tampered`→C `Real/Not`（修复真图FP+局部FP）；GenImage 3aac A `Uncertain/Uncertain`、B `Real/Not`→C `Fake/Tampered`（新增真图FP+局部FP，退化）；AutoSplice 51724 authentic A `Uncertain/Uncertain`、B `Fake/Tampered`→C `Uncertain/Uncertain`（去FP仍弃权）；Columbia sub19 edited A/B `Fake/Tampered`（B单TruFor）→C `Uncertain/Tampered`（局部/IoU .9894/.7693保持，但失单专家结案、总体弃权且verdict校验失败）。
8. **六问回答**：①增加首裁前自主调查？是（局部4→12、两维2→11、≥2专家2→11、立即finish14→5、主动补测4→22）；②降低LAST CHECK被动推动？是（后补测25→10、返回13→6、样本13→5/16=81.2%→31.2%、复核轮次26→16）；③保留合理单/双专家结案？否（0/0/16，16/16前两维已覆盖仍调第三位，单/双消失）；④改善检测/局部/定位？混合、总体未提升（真图FP2→1、局部FP2→1、编辑弃权3→2，但总体判对13→13、局部T4→4、both8→7、IoU .4011→.3097/.3097→.2512）；⑤减少额外轮次/推理成本？小幅是（模型轮次118→110、review27→20、输入−7.4%、输出−6.7%、端到端−9.3%/P95−26.6%；但专家调用45→48且1例verdict校验失败）；⑥值得扩60图？**暂不建议直接扩原60图完整回归**：自主性改善明显，但机械三位/无单双结案、both/IoU回退、1/16校验失败、局部T未提升，应先校准停止条件/避免机械第三位与定位/验证，再评估扩量。
9. **交付/状态**：实验目录 `sft_data/deep_dual_investigation_14147_20261218/`（README、samples_16、baseline_16、records.json/jsonl、run_meta.json、failures.json、runs/pilot3+rest13、analysis/{report.md,summary.json,per_image_16.csv/json,cases.json,prompt_comparison.json,prompts/}）；文档 plan §14.147、KNOWN_ISSUES §Z、EXPERIMENT_REVIEW §20、本日志、实验 README；代码与结果/文档分开提交并推送 `codex/deep-investigation-state`；本轮完成停止等待审核，不扩60图、不合并 main、不做 SFT/200图复测。


## §14.148 自主调查与 PIM 调用必要性离线分析（设计计划，2026-12-18，分支 `codex/deep-investigation-state`）
1. **边界**：仅离线读取/分析已有代码、§14.147 16张 traces/records/证据包/候选区域/map 图像与模型原始输出、§14.141/§14.142 历史结果；不修改运行时代码/提示词/控制器，不重新运行模型、不训练、不合并 main；分析脚本与新实验产物单独提交并推送当前分支，完成后停止等待审核。
2. **逐图调查过程还原**：每张按时间还原初始原图视觉观察与首调理由、第一位专家证据/模型解读、第二位调用理由/结果、第三位调用前全部证据、PIM 调用理由/请求区域/返回、PIM 后分析/finish 理由/最终裁决、LAST CHECK 影响；明确区分主动调查、LAST CHECK 补测、格式重试。
3. **首调选择合理性**：仅依据第一轮可见原图/模型观察（不得用后续证据/真值倒推）判断哪些图已有具体明显局部异常、哪些有边缘/透视/光照/反射/空间/拼接/重绘疑点、哪些明确指出局部疑点仍首调 PROBE、哪些更适合首调 TruFor/PIM；检查系统提示/工具描述/示例顺序/客户端实现的首调偏向，引用具体代码位置与实际输出。
4. **PIM 调用前必要性回放与分类**：隐藏 PIM 结果与真值，回放到 PIM 调用前，依据 PROBE、TruFor 图级分、候选 c1/c2 响应/可靠性/空间位置/覆盖/原图内容、未决疑点、已有证据是否足够、PIM 预期新增价值、模型实际 PIM 理由，按策略 1–6 将16次 PIM 调用分 A（明确复核必要）/B（合理但也可结束）/C（证据充分价值有限）/D（理由与能力不匹配）/E（记录不足），逐图给依据；特别判断因具体疑点还是因工具未用/追求绝对确定。
5. **PIM 实际贡献评价**：查看真实 PIM 结果/最终裁决/真值，评价新候选、同区支持、定位提升、排除误响应、引入干扰、模型采纳；对照 A/B/C 同图轨迹与裁决变化，仅在存在实际因果证据时归因，明确区分实际观测与离线双专家推断；按1–5类（合理有增益/合理无新增/必要低无明显增益/新增导致误判或弃权/有效未采纳）汇总，列入干扰噪声/格式重试。
6. **16张难度与选择偏差**：追溯原16张选取来源/目的/历史记录；离线比较16张 vs §14.141原60图剩余44张（优先）及§14.142原200图对应数据集参照；按数据集/真假/编辑类型分层比较 PROBE 分数档/临界、TruFor 图级分、候选响应/可靠性、高响应低可靠、强候选/多候选、专家错误/定位偏差/冲突、Base 总体正确/局部 T/FP/弃权/IoU、PIM/三专家调用率/LAST CHECK 触发；区分样本固有难度与 Agent 策略影响，说明缺失/不可比指标；判断16/16全调是否部分源于选样及是否值得先跑剩余44张验证自主停止。
7. **代码/提示倾向分析**：逐项引用 §14.147 实际用户请求、调查 system、工具描述、候选证据提示、finish_investigation 规则、LAST CHECK 反馈与代码位置，定位是否反复强调剩余工具改善/缺少充分停止表述/未调工具解释成本过高/控制器或提示使 PIM 难跳过/默认顺序或示例影响首调；区分代码硬限制、提示词倾向、模型自身行为（引用实际输出）。
8. **交付**：新增离线分析脚本与 `sft_data/offline_analysis_14148_20261218/`（或等价命名）：逐图专家选择与 PIM 必要性对照表、调用前后分类贡献汇总、16/44/200难度比较、典型案例原文与专家证据、代码/提示倾向、建议的自主调查与合理停止策略；回答下一步三选一（保留§14.147直接验证剩余44张 / 先调整第三位价值判断与停止策略同批对照 / 保留架构做SFT学习专家选择、采纳和停止）；更新 `plan.md` §14.148、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`；提交推送当前分支，停止等待审核。

## §14.148 实施与离线分析结果（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与数据口径**：仅离线读取已有代码、§14.147 16 张 C traces/records/证据包/候选区域/map、§14.146 B records、§14.141 A baseline_16+full60、§14.142 200 图 per_image/summary 与 samples 真值；未修改任何运行时代码/提示词/控制器，未重新运行模型、未做新推理/训练、未合并 main。发现并纠正数据陷阱：§14.147 C records 与 §14.141 full60 records 的 `local_manipulation` 已被最终预测覆盖，不能作真值；全部真值只从 `samples_16.json` / `samples_60.json` / `samples_200.json` 的 `label`、`local_manipulation`、`mask_path` 读取。项目 `bbox_normalized_1000` 约定为 `[y0,x0,y1,x1]`，IoU 沿用 §14.146/§14.147 分析脚本约定（仅最终 Tampered 框计入，Uncertain 保留框另存）。
2. **脚本与产物**：新增 `scripts/analyze_offline_14148.py`（核心提取、证据/定位/难度计算）、`scripts/offline_14148_report.py`（人工离线评分与逐图/首调/必要性/贡献/时间线/原始摘录输出）、`scripts/offline_14148_docs.py`（难度/提示倾向/案例/主报告/README 生成）；提交 `33c64674`（脚本）、`f040905c`（产物，不重写运行时）。产物目录 `sft_data/offline_analysis_14148_20261218/`：`README.md`、`analysis/{report.md,per_image_16.csv/json,per_image_timelines.md,first_call_analysis.md/json,pim_before_states.md/json,pim_necessity.md/json,pim_contribution.md/json,difficulty_comparison.md/json,code_prompt_tendency.md,cases.md,raw_excerpts.json}`；16 张逐图原输出/证据原文均保留在 `raw_excerpts.json` 与 §14.147 traces。
3. **16 张轨迹还原（C）**：16/16 最终实际测量 probe+trufor+pim（48 次有效测量）；首调 15 PROBE/1 TruFor(columbia sub19)/0 PIM，16/16 首轮 `Suspected Region: none`；11/16 在首次正式裁决前主动调完三位、5/16 在 LAST CHECK 返回后补 PIM（columbia sub19、55762、026 original、0824、Midjourney303×2）；格式重试 4 次（44747、026 orig、0824、SD15 各1）、重复调用跳过 2 次（44747、0824）、LAST CHECK 触发 11/16 样本 19 条检查（coverage_review 7、candidate_exclusion 7、local_closing 3、closing_gap 1、closing_consistency 1）、返回调查 6 次/5 样本、rewrite-only 10 次/9 样本、1 例 verdict 校验失败（columbia sub19）。逐图 7 步时间线（首轮观察/首调、第一/二/三位专家返回与解读、第三位前全部证据、PIM 理由/请求区/返回、PIM 后 finish/最终裁决、LAST CHECK 影响）见 `per_image_timelines.md`。
4. **首调选择合理性（仅首轮原图+模型输出，不用后续证据/真值）**：`clear_local_suspicion` 4/16（51724 authentic 镜片反射卡通画面疑叠加、columbia sub19 右下异常叶片、024 edited 猫尾阴影/蛋糕装饰/水印字体、3aac Real 无人机接触阴影反射/峡谷边缘模糊）；其中 3 张（51724 authentic、024 edited、3aac）在模型文字已明确写出局部疑点时仍首调 PROBE，仅 columbia sub19 首调 TruFor 合理（但未给 Suspected Region/bbox）。`borderline_local_doubt` 4/16（55762、026 edited、SD15、110）；无具体局部疑点/整图语义异常 8/16（PROBE 合理，026 original 属整图语义异常）。评价：appropriate 9、appropriate_borderline 1、appropriate_with_minor_gap 1、suboptimal_borderline 2、suboptimal 3。更适合首调：columbia sub19→TruFor；51724 authentic/024 edited/3aac→TruFor 或 PIM；55762/026 edited 若坚持局部优先→TruFor（PROBE 可接受）。首调 PROBE 偏向既有提示/工具顺序因素（registry order probe=10/trufor=40/pim=50；实际 system prompt 第7-30行 probe 首列；用户问题1总体先于问题2局部；Suspected Region 可选），也有模型自身未遵循“明确局部疑点优先局部专家”的行为因素。
5. **PIM 调用前必要性（隐藏返回与真值回放）**：A=5（明确复核必要：51724 authentic、67476、55762、024 edited、3aac）、B=5（合理复核价值但已有证据可结束：024 original、026 original、026 edited、0824、110 gecko）、C=5（证据充分/价值有限：0858、44747、SD15、Midjourney303、51724 edited）、D=1（理由与 PIM 能力错配：columbia sub19 用 PIM 判断 AI 生成/后期来源）、E=0。触发动机：concrete_doubt 10、absolute_certainty 3、capability_mismatch 1、last_check_pressure 1、tool_completion 1。即仅 5/16 明确必要，10/16 属可选或低价值，1/16 能力错配；B/C 边界（024original、026 edited、0824、110、51724 auth、024 edited 等）已在 `pim_necessity.md` 逐图标注。
6. **PIM 调用后实际贡献（真实返回/最终裁决/真值；A/B/C 对照）**：1 类合理且有效增益 3（51724 authentic 请求区 mean .122/高响应0→避免 Tampered FP；0824 prior c1–c3 PIM .019/.198/0→维持 Real/Not；55762 请求区 mean .267/peak .722 同区合并 c1→C 局部 Uncertain→Tampered 正确）；2 类合理但无有效新增 4（024 original 仅水印同区确认；024 edited c1 请求区 .028 阴性、模型短暂误用被 LAST CHECK 纠正，最终同 A；026 original c1 阴性 .006/水印同区/独立 c4 .677；110 gecko c1 请求区 .110 弱、模型先误引外区 .9098 后纠正）；3 类必要性低且无明显增益 6（0858、columbia sub19、44747、SD15、Midjourney303、51724 edited）；4 类新增证据导致误判 1（026 edited：PIM 请求 c1 阴性 .023+水印同区→C 放弃 TruFor c1 判 Not tampered 错，A Uncertain/B Tampered 但不同提示）；5 类有效证据未正确采纳 2（67476 PIM 合并 c2 bbox IoU .8456/pixel .5917 明显优于 TruFor c1 .1675/.2473，B 采纳、C Uncertain 丢框；3aac PIM c1 零响应强阴性未采纳，LAST CHECK 强制总体 Real→Fake）。明确区分实际观测（trace 数值/模型引用/裁决）与离线推断（无反事实重跑；A/B/C 跨版本不可单因归 PIM；columbia sub19 的总体弃权/校验失败不能归因 PIM；55762/67476 等跨臂差异注明提示/流程交互）。
7. **16 vs 剩余44 vs 原200 难度/选择偏差**：原 16 张为 §14.114/§14.115/§14.124 从 60 图挑选的代表样本（obvious 6/subtle 2/mid 3/Real 3/SD15 1/Midjourney 1；无随机抽样/种子记录），非 60 图无偏缩影。§14.141 同版本 A 中 16 vs 44：总体正确 14/16（87.5%）vs 39/44（88.6%）接近（16 编辑图 8/8 总体判 Fake 正确、PROBE 均值 .923，但局部仅 4/8 Tampered）；局部正确 8/16（50%）vs 34/44（77.3%，探索性 Fisher p≈0.058）、编辑 Tampered 4/8 vs 8/10、未编辑局部 FP 1/8 vs 2/34、未编辑局部弃权 3/8 vs 6/34、IoU bbox/pixel .3256/.2768 vs .5636/.5128；TruFor 专家局部错误 3/16（18.8%）vs 6/44（13.6%），top 候选定位 pixel IoU .2826 vs .4127、命中 4/8 vs 6/10。样本固有分布：16 编辑 50% vs 44 22.7% vs 200 30%；PROBE 高档 [.8,1] 9/16 vs 13/44 vs 66/200；临界 [.4,.6) 0/16 vs 4/44 vs 11/200；TruFor 候选响应≥.75 41.0% vs 24.3%、强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%、map high_frac .132 vs .075、低可靠像素比例 .098 vs .031（200 map 高响应低可靠 67.5%）。§14.141 同 16 张 A 仅 4/16 三专家、5/16 PIM；§14.147 C 16/16 三专家/PIM；§14.142 200 G_auto_deep 三专家/PIM 均 24/200（12%）、首调 probe 193/200；说明 16/16 三专家主要不是选样造成，而是 C 提示/状态/LAST CHECK 策略驱动，选样只提高局部难度/强候选/高响应低可靠富集。200 缺逐候选列表/PIM 明细，候选级指标仅作 map/region 代理并已标注不可比。因此**不值得直接按 §14.147 形态跑剩余 44 验证**：机械三位在低分/无编辑样本上仍会发生，应先做第三位价值判断与停止策略同批对照。
8. **代码/提示倾向**：无硬限制要求首调 PROBE/全部三专家/直调 PIM（阶段动作、单动作、工具一次、预算/LAST CHECK 权限等为硬约束；`_review_permission_decision` 允许 retest 或 finish）；提示倾向为①工具清单顺序 probe(10)→trufor(40)→pim(50)（`experts/capability_registry.json`、`mllm/message_builder.py:788`）、用户问题1总体先于2局部（`user_requests.py:19-28`）、实际调查 prompt 第7-30行 probe 首列，虽第19/20/27行明确允许局部/PIM 首调但模型未遵循；②`message_builder.py:887-940,985-1066,1103-1130,1181-1231` 每轮要求评估 remaining tools，finish 必须解释剩余工具“would not materially change”，PIM untried 必须决定/解释（“do not leave an unused relevant tool unexplained”）；③`investigation_state.py:860-906` 每轮列 `remaining/unused` 与 `当前允许动作：call_trufor / call_pim / finish_investigation`；④LAST CHECK `controller.py:1843-1850,2018+,2225-2385,5831-5897` 的 coverage/candidate_exclusion 触发局部补测，Not tampered 未解释候选（含低可靠）触发复核；Midjourney303 第二次 candidate_exclusion 只剩 PIM 未测时 allowed_tools=['pim']，模型遂调 PIM。模型自身：16/16 Suspected Region none、15/16 首调 PROBE、51724 edited 理由自相矛盾（称无需 PIM 却 call_pim）、55762 首次 finish 误称预算耗尽、110/024 edited 误读 PIM 外区峰值、3aac/67476 不采纳。详见 `code_prompt_tendency.md`。
9. **建议与三选一**：建议下一步优先**第 2 项：调整第三位专家价值判断与合理停止策略后，再做同批 16 张对照**（不直接扩 44、不先 SFT）。具体：首调决策表+要求具体局部疑点填 Suspected Region/局部优先并消除工具顺序锚定；显式停止门（强 TruFor ≤ 策略1 直接采纳无需 PIM；低图级分且无 ≥.75 候选/无具体疑点可结束；PIM 仅在 TruFor ≥.75 但可靠性<.60/定位不清、或原图具体疑点未覆盖/冲突、或强候选与水印/自然解释冲突时调用）；状态块在 Measured 后改为 optional tools 并降低 finish 解释成本；candidate_exclusion 仅针对高响应≥.75/强候选未解释，不因低可靠或未用 PIM 机械触发，避免只剩 PIM 的 allowed 暗示；明确 PIM 不能判断整图 AI 生成/来源，区分请求区与实际高响应区，规范 67476 型正采纳与 026edited 型阴性不得否定独立疑点；若规则/提示调整后仍不稳定再做 SFT（第3项）。
10. **交付/状态**：新增/提交 `scripts/analyze_offline_14148.py`、`scripts/offline_14148_report.py`、`scripts/offline_14148_docs.py`（`33c64674`）与 `sft_data/offline_analysis_14148_20261218/` 全部产物（`f040905c`）；更新 plan §14.148、KNOWN_ISSUES §AA、EXPERIMENT_REVIEW §21、claude_operation_log；未修改运行时/提示/控制器，未重跑模型、未训练、未合并 main，完成后停止等待审核。

## §14.149 补齐原60图剩余44张深判评测与完整60图汇总（设计计划，2026-12-19，分支 `codex/deep-investigation-state`）
1. **边界**：在 §14.147（`9af31122`）双调查目标版本上，仅补齐原 §14.141 60 图清单中未包含在 §14.147 16 张代表样本里的剩余 44 张深判评测；不修改运行时策略/控制器/提示词，不修改专家阈值与缓存口径，不训练、不合并 main。沿用 §14.147 相同模型（Qwen3-VL-8B-Instruct Base @ `0c351dd0`，BF16/greedy/non-thinking）、调查/正式裁决分离机制（`FORENSIC_DEEP_SEPARATED_PHASES=1`，轮次预算9、专家预算5、max_new_tokens=2048）、LAST CHECK/candidate_exclusion、独立 synthesis 与 baseline60 专家缓存。
2. **样本与分批**：从 `sft_data/deep_review_delivery_14138_20261215/samples_60.json` 按 `sample_id` 排除 §14.147 `samples_16.json` 的 16 张，剩余 44 张；写 `sft_data/deep_dual_investigation_14149_20261219/samples_44.json` 与 `samples_batch1.json`/`samples_batch2.json`（各 22 张，确定性按数据集/真值/编辑类型分层交替划分并保持原始顺序，均衡两批数据构成/编辑图比例）。
3. **运行**：复用 `scripts/run_deep_phased_14146.py` 与 §14.147 同一配置（arm=`deep_dual_14149_rest44`，cache=`/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`），新增调度脚本 `scripts/run_dual_rest44_14149.py` 顺序执行 batch1 22 张，正常完成（22/22 记录、0 failures、退出码0）后自动继续 batch2 22 张；遇错立即停止并报告具体问题与已完成进度。记录实际 GPU/运行环境/开始结束时间/逐图 records+traces/failures/run_meta/prompt 产物。
4. **合并与对照**：复用 §14.147 16 张 C 结果（实际 sources：`sft_data/deep_dual_investigation_14147_20261218/{records.json,runs/...}`），与新增 44 张合并为完整 60 图；与 §14.141 正式 main 基线（`sft_data/deep_review_independent_synthesis_14141_20261215/full60` 60 张）逐图对照。新增分析脚本（如 `scripts/analyze_deep_dual_14149.py`）输出完整60图逐图 records/对照 CSV/JSON、总体/局部/定位指标、调用与成本指标（原16/剩余44/完整60分层）与报告。
5. **指标**：总体准确率、Balanced Accuracy、真图误报、总体弃权；局部篡改检出、未编辑局部误报、编辑/未编辑局部弃权、总体与局部同时判对、mask-bbox/pixel IoU（沿用项目 `[y0,x0,y1,x1]` 与最终 Tampered 框口径）；首调专家分布、首裁前主动补测次数/比例、LAST CHECK 后补测次数/比例；PIM 调用率、单/双/三专家调用分布；模型轮次、专家调用次数、调查/端到端耗时、generated/input token；格式重试、截断、预算耗尽、协议违规、最终裁决校验失败、synthesis 完成/冻结字段与证据链保持。
6. **重点回答**：结合 §14.148 离线分析（机械三位、PIM 必要性/贡献、首调偏向）：①剩余44张是否同样机械调用全部三位；②简单样本能否证据充分时自主结束；③原16张高 PIM 调用率多大程度与样本难度/选样有关；④相比正式 main（§14.141），双调查目标+阶段分离是否带来实际判断收益（总体/局部/定位/成本/稳定性）。
7. **交付与状态**：新增 `sft_data/deep_dual_investigation_14149_20261219/`（README、samples_44/batch1/batch2、runs/batch1+batch2 的 records/traces/run_meta/failures/prompts、combined_60 逐图 records/对照表/analysis report+json+csv/cases）；更新 `plan.md` §14.149、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`；提交推送 `codex/deep-investigation-state`，完成后停止等待审核。

## §14.149 实施与完整60图结果（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与复用配置**：在 §14.147 双调查目标版本上仅补齐原60图剩余44张并复用原16张 C 结果合并完整60图；未修改运行时策略/控制器/提示词、专家阈值/缓存口径与推理参数，不训练、不合并 main。运行 HEAD `a0e1bdad`（之前 `43351688` 为分析脚本、`8cad6aef` 为结果；`8ec469f5` 以来 `mllm/state_machine/utils/main.py/user_requests.py/experts/tests` 无代码差异），模型 Qwen3-VL-8B-Instruct Base `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`、BF16/greedy/non-thinking、max_new_tokens2048、`FORENSIC_DEEP_SEPARATED_PHASES=1`、轮次预算9、专家预算5、LAST CHECK/candidate_exclusion=true、独立 synthesis、baseline60 专家缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。Prompt/请求核验：调查 system 51,127/10,617/`141d23d8da350928`、正式裁决 44,174/9,359/`2ceea5e43b445c2e`、基础深判 44,569/9,526/`8270f418371e3fea`、阶段切换 `a6eaafc2484b7648`、LAST CHECK 返回 `a04bceeb22bd0362`、schema `57f93864bcf8f928`；batch1/batch2 prompt_mismatch=[]；60/60 traces 实际用户请求 `88c5a93948f0fa6f` 与 §14.147 一致。
2. **剩余44张清单与两批运行**：从 `samples_60.json` 按 sample_id 排除 §14.147 `samples_16.json` 的16张，剩余44张（AutoSplice7/Columbia11/EditBench7/GenImage9/MNW10；Fake24/Real20；Tampered10/Not34）；`scripts/run_dual_rest44_14149.py` 确定性按数据集/真值/编辑类型分层交替并平衡至22/22（batch1：GenImage5/MNW3/AutoSplice4/Columbia6/EditBench4，Fake13/Real9，Tampered6；batch2：GenImage4/MNW7/AutoSplice3/Columbia5/EditBench3，Fake11/Real11，Tampered4）。运行：batch1 2026-12-19 10:14:06–11:26:21 CST（22/22、0 failures、rc0）正常完成后自动继续 batch2 11:26:28–12:47:12 CST（22/22、0 failures、rc0）；44/44完成0 failures，无协议违规、无预算耗尽；运行环境 `NVIDIA vGPU-32GB, 32760 MiB`（batch1/2 env free 14143MiB/used 18216MiB）、torch2.5.1+cu124/CUDA12.4/transformers5.14.0、cgroup limit 96636764160、峰值显存31.86GB；prompt 核验批1/批2 均通过。
3. **合并60与真值口径**：`scripts/analyze_deep_dual_14149.py` 复用 §14.147 16张 C records/traces 与新增44张合并为 `combined_60/records_60.json`（60唯一sample_id，trace_index 60/60存在），真值全部从 `samples_60.json` 的 label/local_manipulation/mask_path 读取（records.local_manipulation 为预测，不作真值）；对照 §14.141 正式 main（`deep_review_independent_synthesis_14141_20261215/full60` 60张，真值同源）。逐图对照与报告写入 `sft_data/deep_dual_investigation_14149_20261219/analysis/{summary.json,per_image_60_comparison.csv/json,report.md,cases.md/json,...}`。
4. **判断指标（§14.149 双目标+分离 vs §14.141 main）**：
   - 完整60 dual：总体正确 48/60（80.0%）、Balanced Accuracy 0.7847、真图FP 3、总体弃权 7；局部正确 33/60、编辑Tampered 11/18、未编辑局部FP 6/42、编辑/未编辑局部弃权 3/18 与 14/42、both 31/60、IoU bbox/pixel 0.4074/0.3554；局部 BA 0.5675。
   - 完整60 main：总体正确 53/60（88.3%）、BA 0.8681、真图FP 2、总体弃权 4；局部正确 42/60、编辑Tampered 12/18、未编辑局部FP 3/42、编辑/未编辑局部弃权 1/18 与 9/42、both 40/60、IoU 0.4578/0.4079；局部 BA 0.6905。
   - 原16 dual/main：总体 13/14、BA 0.7083/0.7500、真图FP 1/0、总体弃权 2/2、局部正确 8/8、Tampered 4/8 vs 4/8、未编辑局部FP 1/8 vs 1/8、both 7/8、IoU .3097/.2512 vs .3256/.2768。
   - 剩余44 dual/main：总体 35/44（79.5%）vs 39/44（88.6%）、BA 0.7917 vs 0.8833、真图FP 2/2、总体弃权 5/2、局部正确 25/44 vs 34/44、Tampered 7/10 vs 8/10、未编辑局部FP 5/34 vs 2/34、编辑/未编辑局部弃权 1/10 与 11/34 vs 0/10 与 6/34、both 24/32、IoU .4855/.4389 vs .5636/.5128。
   - 配对 main→dual 完整60：overall main-only 5 / dual-only 0（McNemar p=0.0625）；local 16/7（p=0.0931）；both 15/6（p=0.0784）；总体 verdict 改变8/60、局部标签改变30/60；IoU pixel Δ=-0.0525；净改善7样本 vs 净退化18样本。改善如 55762 edited、024 original、045 edited、081 original、0857、columbia sub19/sub11 authentic；退化如 67476 edited、columbia sub19 edited、026 original、eb70b946、41587 edited、canonxt sub15 edited、016 original、Glide 等。
5. **调用、自主调查与停止行为**：完整60 dual 首调 probe/trufor/pim=59/1/0（main 55/5/0）；单/双/三专家=0/6/54（main 4/49/7），三专家率 90.0% vs 11.7%，PIM 54/60=90.0% vs 8/60=13.3%；模型轮次均值6.83 vs4.87，专家调用均值2.90 vs2.05；阶段轮次 investigation262/verdict148/review82（review_inv26/review_ver56）/forced0；finish总86；首裁前局部已测41、两维均已测40、≥2专家40；首裁前主动补测71次/40样本；LAST CHECK触发49/60样本78条、返回调查26次、rewrite-only42次、LAST CHECK后补测43次/23样本。剩余44：首调全probe；最终三专家38/44（86.4%）、双专家6/44（全 probe>trufor）、单专家0；首次finish已测1/2/3工具=15/9/20；首正式裁决前已测3专家20/44（45.5%）；主动补测49次/29样本；LAST CHECK触发38样本59条、返回20次、rewrite-only32次、LAST CHECK后补测33次/18样本。双专家样本：eb70b946(强TruFor)、41587 authentic(清晰Real低TruFor)、63067 authentic(清晰Real低TruFor)、columbia sub11 edited、canong3 sub18 edited、canong3 sub04 edited（后3强TruFor）。
6. **四问回答**：①**剩余44仍明显机械三位**：三专家38/44=86.4%（原16 100%），无单专家，仅6双专家；清晰Fake高PROBE低TruFor桶 C（n=9）9/9三专家且PIM 9/9，强候选桶 A（n=10）仅4/10双专家、6/10三专家，高响应低可靠桶 E（n=11）11/11三专家；首次finish仅测3工具20张，LAST CHECK/状态/PIM untried 条款仍推动补齐（与§14.148一致）。②**简单样本大多不能证据充分即自主结束**：清晰Real低TruFor桶 B（n=8）仅2/8双专家、6/8三专家；清晰Fake低TruFor桶 C 0/9双专家、9/9三专家（其中6/9首次finish仅probe，经LAST CHECK coverage返回后才补TruFor+PIM）；0单专家；只有部分强TruFor（4/10）和2张清晰Real能以2专家结束。③**原16高PIM率主要不是难度**：同C版原16 100% vs 剩余44 86.4%；剩余44 edited PIM 70% vs unedited91.2%、strong TruFor60% vs no-strong94.1%、TruFor≥.5 60% vs <.3 92.9%、PROBE≥.8/中间100%；原16富集强候选（37.5% vs22.7%）但旧16强候选6/6全调PIM而剩余44强候选4/10跳过PIM，且更简单/无强候选层PIM率更高（94-100%），说明主因是提示/状态/LAST CHECK机械推动而非样本难度；高响应低可靠层两批均100%（但仅占旧16 5张、新44 11张，不能解释全部）。④**相比正式main无实际判断收益且退化**：总体48 vs53（-5）、BA .7847 vs .8681（Δ-.0834）、真图FP3 vs2、总体弃权7 vs4、局部正确33 vs42（-9）、Tampered11 vs12、未编辑局部FP6 vs3、局部弃权17 vs10、both31 vs40（-9）、IoU .4074/.3554 vs .4578/.4079（Δ pixel -.0525）；配对McNemar方向一致但p>0.05（样本量60）；成本与稳定性显著上升/变差（见下）；净改善7 vs退化18；改善不足抵消多数退化。
7. **成本、稳定性与失败**：完整60 dual 专家调用174（vs main123）、模型轮次410（vs292）、input tokens 8,621,115（vs4,869,473）、generated 209,578（vs123,111）、调查耗时均值197.2s（vs106.5s）、端到端均值209.2s（vs117.0s，P95310.8s vs215.4s）、synthesis均值11.88s（vs10.41s）、峰值显存31.86GB；格式重试19（旧16 4+新44 15）vs9、截断19 vs9、协议违规0、预算耗尽0；**verdict校验失败3/60 vs0**（3例均 `Uncertain/Tampered` 组合：columbia sub19 edited、Glide 00035、016 original，synthesis skipped_invalid_verdict 3/60 vs0，synthesis完成57/60）；冻结字段保持60/60、证据链保持60/60、状态一致60/60；synthesis完成57/60。新44分两批：batch1总体18/22、局部11/22、PIM19/22、三专家19/22、1校验失败；batch2总体17/22、局部14/22、PIM19/22、三专家19/22、1校验失败。
8. **典型案例与文件**：`analysis/cases.md/json` 记录15个重点案例（改善/退化、简单桶/早停、失败/非法组合等）含原始模型输出与关键专家证据；完整逐图 traces：新增 `runs/batch1/traces` 22、`runs/batch2/traces` 22（原16复用 §14.147 traces），合并 `combined_60/records_60.json`、`trace_index.json`，对照 `analysis/per_image_60_comparison.csv/json`。
9. **结论与下一步建议**：本轮只补44并完成60汇总，未改运行时策略/控制器/提示词。结果与 §14.148 离线判断一致：双目标+阶段分离在完整60上未带来实际判断收益，反而总体/局部/定位/成本/稳定性（尤其 3 例非法 `Uncertain/Tampered` 校验失败与机械三位/PIM）退化。建议等待用户审核后再决定修复停止/价值判断/标签一致性策略（先受控同批16/60对照）或回退/合并选择；本轮不扩量、不训练、不合并 main。
10. **交付/状态**：脚本 `scripts/run_dual_rest44_14149.py`、`scripts/analyze_deep_dual_14149.py`、`scripts/analyze_deep_dual_14149_report.py`；产物 `sft_data/deep_dual_investigation_14149_20261219/`（README、samples_*/batch_manifest、runs/batch1+batch2 的 records/traces/prompts/run.logs/run_meta/failures/prompt_comparison、records_44.json、run_meta.json、combined_60/、analysis/ 全部）；文档 plan §14.149、KNOWN_ISSUES §AB、EXPERIMENT_REVIEW §22、oplog；提交 `a0e1bdad`（调度/清单）、`43351688`（分析脚本）、`8cad6aef`（运行结果/产物）及本轮文档提交；完成后停止等待审核。

## §14.150 首调专家选择与停止调查策略优化实验（设计计划，2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与目标**：基于 §14.149（`e514a34c`），保留调查/正式裁决分离架构、双独立调查目标、专家模型/权重/响应与可靠性阈值、控制器权限/工具去重/LAST CHECK 触发逻辑、候选区域提取与最终标签一致性校验、正式裁决证据采纳策略、快判/独立 synthesis/推理参数（Qwen3-VL-8B Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，缓存口径，轮次预算9、专家预算5、max_new_tokens 2048）。不新增固定顺序、强制调用、最低次数、硬编码停止条件或针对样本策略，不增加关键词拦截/强制动作替换/新控制器检查；本轮只优化调查决策提示与状态投递，强局部证据最终采纳、PROBE 与局部证据关系、PIM 返回后证据解释留待下一阶段。
2. **首调选择策略**：在调查系统提示与用户请求中统一首轮观察→选工具框架：先看原图，有具体局部疑点（融合/边缘/透视阴影反射/接触/重复缺失等）优先局部专家（通用局部异常检测/异常图/可靠性分析可首调 TruFor；具体区域疑似填补/重绘/替换/生成式编辑可首调 PIM）；无明确局部疑点或主要怀疑整体生成/全局纹理/语义异常可首调 PROBE；统一 Visual Observation、Suspected Anomalies、Suspected Region、Tool Target & Hypothesis 含义，已有具体疑点时 Suspected Region 说明对应区域/对象，不虚构；明确用户请求两目标无固定先后、工具注册顺序不代表优先级；消除默认 probe 示例/顺序暗示，保留三专家自主首调权限。
3. **继续/停止五步判断**：①现有有效证据；②两目标分别解决程度；③是否存在具体且可能影响判断/定位的未解决问题；④哪位剩余专家能针对该问题提供有价值新证据；⑤无此类具体问题即结束。继续调用须有明确调查需求，工具可用/希望确认/无法证明绝对真实不自动构成理由；保留两目标独立，总体 Fake 不能单独跳过局部。按用户列出的停止/继续典型情况写成非硬编码判断指引（沿用现有分数/可靠性分档），并单列 PIM 价值/定位边界及保留 PIM→TruFor 路径。精简 finish 解释负担：只需简要说明两目标有效证据、是否仍有影响判断的具体疑点、为何可结束；某目标未有效测量仍决定停止需说明原因。
4. **状态投递与动作一致**：调整 `InvestigationTracker.prompt_state_block/lines` 等，区分「尚未测量」与「已测量、剩余同类专家可供复核」，例如 `Meatured; measured: probe` 与 `available_for_review: pim`；客观展示已测/剩余可用/预算并保留权限、未使用工具记录与预算同步；减少 remaining/unused/未调用解释在多个提示重复投递。统一 planning/reasoning 与动作，明确「无需调用」不再调用、需复核且预算允许执行动作、证据充分输出 finish_investigation；通过统一动作说明/决策提示/示例改善，离线分析记录仍存在的矛盾（重点是 51724 edited 类），不加运行时拦截或强制替换。
5. **实现范围与保留项**：重点检查 `user_requests.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/investigation_state.py`、专家能力/证据返回提示。替换/合并/精简调查阶段策略提示，保存修改前后实际提示 chars/tokens/hash 对比（调查系统提示原 51,127 chars/10,617 tokens；保持基础深判 44,569/`8270f418371e3fea`、正式裁决 44,174/`2ceea5e43b445c2e` 及正式证据采纳策略不变，必要时仅在调查版 builder 派生替换）。更新/新增 §14.150 回归测试并跑全量 pytest。
6. **16图 A/B/C 对照**：复用 §14.147 `samples_16.json`、配置与缓存；A=§14.141 main 历史结果，B=§14.147 双目标历史结果，C=§14.150 优化版本重新运行 16 张（先 3 张代表样本确认流程，随后自动剩余 13 张；有效结果纳入正式统计）。保存 records/traces/prompts/run_meta/failures 与环境信息。指标：
   - 首调：PROBE/TruFor/PIM 分布、Suspected Region 与视觉描述一致性、§14.148 明确局部疑点 4 张是否合理局部首调、首调理由与动作一致性；
   - 自主调查与停止：首裁前主动连续调用样本数、首裁前两维均已测、单/双/三专家结案、调用第1/2位后主动结束、调查阶段主动补测 vs LAST CHECK 后补测、PIM 总调用率/主动复核率/实际理由、文字-动作矛盾次数；沿用 §14.148 PIM 调用前必要性 A（明确需要5张）/B（合理但可结束5张）/C（证据充分价值有限5张）/D（能力不匹配1张）对照，重点是否减少 C/D 同时保留 A 合理复核（分类仅离线分析，不进推理输入）；
   - 判断质量：总体正确率/真图FP/总体弃权、编辑局部检出/未编辑局部FP/局部弃权、both、mask-bbox/pixel IoU、裁决标签冲突与校验失败、synthesis 完成；
   - 成本：专家调用次数、调查/正式裁决/复核轮次、input/output tokens、格式重试/截断/预算耗尽、调查/独立 synthesis/端到端耗时。
7. **重点案例与交付**：逐图调用路径、首调理由、停止理由、PIM 必要性、最终裁决及 A/B/C 对照；附典型原始模型输出；重点复查 44747、67476、MNW 0858、Columbia sub19、51724 authentic/edited、024 edited、3aac、MNW 0824、EditBench 026。最终评价以调查合理性和判断质量为主，不以单纯降低 PIM 调用率为成功标准。产物目录 `sft_data/deep_dual_investigation_14150_20261219/`；更新 `plan.md` §14.150、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`（保留历史）；代码与评测结果分别提交并推送 `codex/deep-investigation-state`；完成 16 图后停止等待审核，不扩剩余44、不合并 main、不开展 SFT 或 200 图复测。


## §14.150 实施与16张A/B/C结果（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界、代码与测试**：在 §14.149（`e514a34c`）基础上仅开展 §14.150 调查决策优化与16图 A/B/C 对照；保留调查/裁决分离、双独立目标、专家模型/权重/阈值/缓存、控制器执行权限/工具去重/LAST CHECK 触发、候选区域提取与标签一致性校验、正式裁决证据采纳策略、快判/独立 synthesis/推理参数；未新增关键词拦截/强制动作/硬编码停止条件或样本特化，不扩剩余44、不合并 main、不做 SFT/200。运行时提交 `25577cf9`，分析与调度脚本提交 `69e3cbce`，评测结果提交 `70b02908`。修改 `user_requests.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/investigation_state.py` 与测试（新增 `tests/test_deep_dual_investigation_14150.py` 3 项；更新历史提示/状态断言）；全量 `pytest -q` 1976 passed, 6 skipped。
2. **提示/请求改动（实际提示保存前后原文）**：
   - 用户请求：207 chars/117 tokens/`88c5a93948f0fa6f` → 472/284/`1beb437b0d5975e9`；明确两目标无固定调查顺序、工具列出顺序不代表优先级；先观察原图再选首项测量（具体局部疑点优先局部专家：通用局部异常/异常图/可靠性首调 TruFor，具体区域疑似填补/重绘/替换/生成式编辑首调 PIM；无明确局部疑点或主要怀疑整图生成/全局纹理/语义异常可首调 PROBE）；三位专家保留自主首调权限。
   - 调查系统提示：51,127 chars/10,617 tokens/`141d23d8da350928` → 46,309/9,785/`5a327d00aa1c9466`（−4,818 chars/−832 tokens，约 −9.4%/−7.8%）；重写调查 header、Structure A/B、规则1/3/5/11 与 finish 指引，统一 Visual Observation / Suspected Anomalies / Suspected Region / Tool Target & Hypothesis 含义（具体局部异常不得写 Region=none，无明确疑点允许 none 不虚构），去掉 `e.g. probe` 固定示例与默认 probe 动作表述，写入 5 步继续/停止判断、各 6 类停止/继续情形、低可靠性不自动触发补测、PIM 能力边界与调用前说明、PIM→TruFor 路径、简洁 finish 和动作一致性；调查版以简短 `EVIDENCE CONTEXT` 替换重复的 `DEEP TASK` 长段；专家能力描述/registry 检查后未改（已支持两局部工具先调）。
   - 保留项核验：基础深判 44,569/9,526/`8270f418371e3fea`、正式裁决 44,174/9,359/`2ceea5e43b445c2e`、阶段切换 590/212/`a6eaafc2484b7648`、schema 369/111/`57f93864bcf8f928` 均不变；finish 结构 1,451/270/`abfae00dc6a199ef` → 1,436/281/`00db8f18bbbb2d28`（去掉逐项未调用专家论证要求，加入未有效测量停止说明），finish 指引 492/97→501/104，LAST CHECK 返回模板 371/196/`a04bceeb22bd0362` → 292/153/`c6eb36c8f4bd0971`。
   - 状态/控制器：`InvestigationTracker.prompt_state_block/lines` 区分 `Unmeasured; available:` 与 `Measured; measured: ...; available_for_review: ...`（如 `local_investigation: Measured; measured: trufor; available_for_review: pim`），注明 available_for_review 仅为可选复核资源而非待办；不可调用时保留 `unused:`、真实权限与预算；控制器 LAST CHECK/返回/状态注记/证据返回提示精简解释义务但保持动作契约、权限/触发/去重/预算不变。
3. **16图运行**：复用 §14.147 `samples_16.json`、同模型 Qwen3-VL-8B-Instruct Base `0c351dd0`/BF16/greedy/non-thinking/JPEG-q95/缓存/2048/专家5/轮次9/LAST CHECK/candidate_exclusion/分离阶段/独立 synthesis；`scripts/run_dual_14150.py` 先跑 pilot3（3/3，0 failures，`2026-12-19 13:45:00–13:54:16 CST`，555.33s），自动校验 3/3 记录、0 failures、提示哈希/请求匹配后自动续跑 rest13（13/13，0 failures，`13:54:16–14:34:22 CST`，2406.44s）；16/16 完成，0 failures，0 预算耗尽，0 协议违规，verdict 校验失败 0，synthesis 完成 16/16，16/16 状态一致/冻结字段/证据链保持；环境 NVIDIA vGPU-32GB 32760MiB、torch 2.5.1+cu124/CUDA12.4/transformers5.14.0、cgroup limit 96636764160、峰值显存 29.11GB；16/16 prompt hashes 与 trace 实际用户请求均核验通过。
4. **A/B/C 判断质量（A=§14.141 main，B=§14.147 dual，C=§14.150）**：
   - A：总体14/16、弃权2、真图FP0、Fake12；局部正确8、Tampered4/8、未编辑FP1/8、编辑/未编辑弃权1/8与3/8、both8、bbox/pixel IoU .3256/.2768。
   - B：总体13/16、弃权2、真图FP1、Fake11；局部正确8、Tampered4/8、未编辑FP1/8、编辑/未编辑弃权2/8与3/8、both7、IoU .3097/.2512。
   - C：总体14/16、弃权2、真图FP0、Fake12；局部正确6、Tampered2/8、未编辑FP2/8、编辑/未编辑弃权4/8与2/8、both6、IoU .1288/.1014。
   - B→C 变化：`columbia sub19` 由 Uncertain/Tampered→Fake/Tampered（总体修正+1、校验失败消失）；`44747` Fake/Tampered→Fake/Uncertain；`024 edited` Fake/Tampered→Fake/Not tampered；`026 original` 新增局部 Tampered 误报（整体仍 Fake）；`026 edited` Fake/Not→Fake/Uncertain；`3aac` Fake/Tampered→Uncertain/Uncertain（消除真图FP但仍非正确）；`SD15` Uncertain→Tampered（仍误报）；`110 gecko` Uncertain→Not tampered；`51724 edited` Not tampered→Uncertain（均错）。最终标签冲突/校验失败 B 1/1→C 0/0；synthesis 15→16。
5. **首调、字段与动作一致性**：首调 probe/trufor/pim A=14/2/0、B=15/1/0、C=11/2/3；§14.148 明确局部疑点4张（51724 authentic、columbia sub19、024 edited、3aac）局部专家首调 B 1/4→C 3/4（C 仍漏 3aac，首轮写无明显异常→PROBE）；C 首调具体：51724 authentic、024 edited、026 original 首调 PIM，columbia、55762 首调 TruFor；具体异常却 Suspected Region=none B 8/16→C 0/16；首调理由与动作一致 16/16；C 有2张具体异常填整图 [0,0,1000,1000]（55762、026 edited）。严格文字-动作矛盾（称某专家无需调用却调用，或 finish 称仍需调用）B 2 次/2样本→C 0 次（B：columbia finish 称需调 PIM、51724 edited 称无需调 PIM 却调用）；C 仍有 planning 目标名不一致 1 次（0824 turn4 写 PROBE 却调用 TruFor）。
6. **继续/停止与 PIM**：C 最终单/双/三专家 1/4/11（B 0/0/16，A 1/11/4）；首次 finish 在第1/2位专家后 B 5/0→C 10/3；但 C 第1位专家后首次 finish 的10张中9张被 LAST CHECK 返回调查（仅 columbia 单专家直接成立），C 首裁前两维均已测 11→3、首裁前≥2专家 11→6、调查阶段主动补测 22→9，LAST CHECK 返回调查 6次/5样本→12次/9样本、LAST CHECK 后补测 10→17 次；说明早 finish 多数并非证据充分，而把调查转嫁给 LAST CHECK。PIM 总调用 B16/16→C14/16；主动（首次LAST CHECK返回前）样本 11→6、被动 5→8；§14.148 必要性 A 5/5→5/5、B 5/5→5/5、C 5/5→4/5（0858 跳过 PIM）、D 1/1→0/1（columbia 单 TruFor）。PIM 实际理由、调用前区域/问题与工具能力边界见 report §5。C 专家调用48→42，模型轮次110→112，输入 token 2,290,174→2,204,613，输出 56,754→45,778，端到端均值212.5→183.8s（P95 290.7→290.9s），调查均值200.8→171.2s，synthesis 11.64→12.49s，格式重试4→0，截断4→0，预算耗尽0。
7. **结论**：首调选择、Suspected Region一致性、严格文字-动作矛盾与最终标签稳定性有明确改善，PIM 必要性 C/D 各减1且 A 类保留5/5；但局部正确/Tampered检出/both/IoU显著退化，早 finish→LAST CHECK 拉回使主动补测下降、被动补测上升，B类PIM仍5/5、总PIM仍87.5%。局部回退涉及本轮按要求未修改的强局部证据最终采纳、PROBE与局部证据关系、PIM返回后证据解释（如44747同调三位强证据仍未采纳、024 edited首调PIM后转Not tampered），需下一阶段处理；本轮完成16图后停止等待审核，不建议扩剩余44或合并 main。
8. **交付**：`sft_data/deep_dual_investigation_14150_20261219/`（README、samples_16、records/failures/run_meta/run_status/batch_manifest/scheduler.log、runs/pilot3+rest13 的 records/traces/prompts/run_meta/prompt_comparison/run.log、analysis 的 report.md/cases.md/json/summary.json/per_image_16.csv/json/prompt_comparison.json/prompts）；脚本 `scripts/run_dual_14150.py`、`scripts/analyze_deep_dual_14150.py`、`scripts/analyze_deep_dual_14150_report.py`；文档 plan §14.150、KNOWN_ISSUES §AC、EXPERIMENT_REVIEW §23、oplog。

## §14.151 局部专家证据采纳与融合实验（含文字-动作审计修复）设计计划（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界**：基于 §14.150（`b9e9c1d7`），保留 §14.150 用户请求与首调专家选择策略、调查/正式裁决分离、InvestigationTracker 状态与权限同步、finish_investigation/停止策略、LAST CHECK 触发与动作权限、模型轮次9/专家预算5/max_new_tokens2048；不新增强制采纳、固定融合公式、硬编码标签规则或强制专家调用；不修改专家模型/检测阈值/候选区域提取算法/快判/独立 synthesis/最终标签一致性校验/控制器自动修正或拦截。仅优化收到局部专家证据后的解读提示、正式裁决证据融合说明、证据包提示文本，以及离线文字-动作审计口径与回归测试。
2. **现状排查**：检查 `mllm/message_builder.py`（JOINT_GUIDANCE/规则10/12-15、DEEP_PIM、DEEP_LOCAL_EXPLANATION、DEEP_CANDIDATE_DECISION、DEEP_OVERALL_RULES）、`state_machine/controller.py`（`_deep_local_evidence_note` 与候选/证据提示、review 文案）、`state_machine/candidate_policy.py`（CANDIDATE_EVIDENCE_POLICY_EN/CN 与强候选定义）、`state_machine/evidence_tokenizer.py`（local_candidate_pack/model_visible/artifact_meaning/candidate_regions_note）与 §14.150 原始输入输出。重点删除/替换把肉眼可见痕迹当必要条件、把强响应一律降格为候选、以 PROBE 低分否定局部证据、以 PIM 未确认否定 TruFor、忽略 PIM 独立候选/更准确定位、混淆图级/区域/可靠性/区域外峰值等冲突表述；将相关规则合并为统一证据解读与融合说明，避免重复追加。
3. **统一证据采纳与融合说明**：
   - 区分视觉观察（内容、空间关系、语义异常、可能非编辑解释）与局部专家（发现肉眼不可见异常信号）；可靠充分专家证据应优先采纳，无可见异常/画面自然/无接缝/物体合理/无法描述修改过程不单独构成反证；只有原图中实际存在且位置、形状、覆盖范围能具体解释同区响应的结构（水印/logo/文字/反射/自然边缘等）才构成有效同区反证。弱证据/低可靠/冲突时结合原图、空间、其他专家综合判断。
   - TruFor：区分图级异常分数、区域响应、同区可靠性与其他区域峰值，不简单相乘，不改阈值。强响应+高可靠+无有效同区反证 → 可独立支持局部 Tampered 与总体 Fake，即使肉眼无痕/无法确定原始内容，保留 bbox 并如实说明无可见痕迹但测量可靠；高响应+中低可靠 → 结合覆盖内容、环境、形状、视觉疑点与 PIM，低可靠不自动否定也不直接判决 Uncertain；低响应/非强候选 → 查具体视觉疑点、其他有效证据、独立异常区域，不能仅因未达强档否认，也不能因无法解释弱响应升级。
   - TruFor/PIM 区域级融合：按候选ID/位置/内容逐项对照两专家自有响应、可靠性与空间关系。同区有效响应可相互加强（不要求最高分档），具体内容+缺少具体反证可支持 Tampered；PIM 未同区确认仅表示缺额外支持，不否定 TruFor；TruFor 图级低分不否决 PIM 有效独立证据；PIM 独立候选/更准确范围可更新最终 bbox/候选选择，不要求沿用第一位专家主候选；响应可覆盖整个添加/替换/重绘对象，需结合对象、边界与环境；不同区分别评价，不合并同区互证；明确 PIM 请求区域响应、区域外高响应、全图峰值，禁止区域外峰值当请求区证据；水印/logo/文字/反射/自然边缘等仅当实际存在且位置形状范围吻合时可排除该候选，不能靠猜测，也不能因某候选是水印忽略其他独立内容候选。
   - 正式裁决：结合完整调查和所有有效证据重新判断两目标，允许初步判断被后续证据修正；PROBE 低分与真实拍摄后局部编辑兼容，可靠局部证据应支持 local Tampered 且 verdict Fake；PROBE 高分支持总体 Fake 但不证明局部编辑；局部证据强弱不由 PROBE 决定；报告准确反映测量、采纳与剩余不确定性，不虚构视觉痕迹，不把已测写未调用。
4. **实现位置**：优先修改 `state_machine/candidate_policy.py` 的深判策略文本（保持阈值/强候选 helper 不变），`mllm/message_builder.py` 的深判证据/融合/正式裁决提示常量与 `FORMAL_VERDICT_PHASE_HEADER`，`state_machine/controller.py` 的 `_deep_local_evidence_note` 与深判 review 反馈文案（保持所有触发/权限/逻辑不变），`state_machine/evidence_tokenizer.py` 的 deep 分支提示文本（fast 保持原样）；保留 §14.150 首调/停止/状态/LAST CHECK 段落。保存修改前后实际 system prompt、证据包示例/本地证据提示原文与 chars/tokens/sha16 对比。
5. **离线文字-动作矛盾审计修复**：新增统一审计模块（离线）覆盖五类：①明确无需调用某专家却调用该专家；②明确调查未完成/需继续调查/需补测却 finish；③明确证据充分/可结束却继续调用且无新增调查需求；④planning 明确选择目标工具与实际动作不同；⑤报告/推理称工具未调用但实际已测量。正确处理能力描述（“可以调用”“仍有工具可用”）与明确决定、否定、转折及中英文表达；用真实输出 3aac、51724 edited、Columbia sub19、0824 建回归测试并覆盖合理结束/合理继续反例；用统一口径重统计 §14.147、§14.150、§14.151；仅离线分析，不增加控制器拦截/重试/自动修正。
6. **16图四组对照（A=§14.141 main，B=§14.147 dual，C=§14.150，D=§14.151）**：复用 samples_16 与同模型/缓存/JPEG-q95/greedy/轮次9/专家5/2048/分离阶段/状态/首调策略；仅运行 D（先3 pilot确认流程正常→自动剩余13；有效结果纳入正式统计）。指标：判断效果（总体正确/真图FP/总体弃权、局部Tampered/未编辑局部FP/局部弃权、both、bbox/pixel IoU、最终校验失败、synthesis完成）；重点新增指标（存在TruFor强候选样本数及采纳/未采纳、强候选因明确同区反证排除 vs 仅因视觉自然/看不出编辑被否决、双专家有效同区响应采纳、PIM新候选采纳/改善定位/未采纳、PIM未确认导致原可靠证据降级、不同区域误引用、文字-动作矛盾、低PROBE与局部Tampered被误视为冲突）；保留上轮收益（首调分布/明确局部4张局部首调率、首裁前主动补测/LAST CHECK后补测、单双三专家/PIM率、轮次/token/格式重试/截断/耗时）。输出逐图裁决变化、候选区域证据采纳表、统一审计、典型改善/退化原始输出。
7. **重点案例与交付**：逐图分析 44747、67476、024 edited、026 edited/original、SD15、51724 authentic、0824、3aac、Columbia sub19、55762、110 gecko；案例仅离线分析，策略通用。产物 `sft_data/deep_dual_investigation_14151_20261219/`（samples/runs/records/traces/prompts/analysis report、summary、per_image、cases、candidate adoption tables、unified audit for 14147/14150/14151、prompt & evidence package before/after comparison）。更新 plan.md §14.151、KNOWN_ISSUES.md、EXPERIMENT_REVIEW.md、claude_operation_log.md，保留历史；代码与评测结果分别提交推送当前分支；完成16图后停止等待审核，不扩剩余44、不合并 main、不开展 SFT 或200图复测。

### §14.151 实施与结果（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

- **代码改动（运行时/提示/证据包/离线审计）**：提交 `f1eaebd1`（运行时与测试/审计）、`22f6b633`（D 组调度与分析脚本）、`8f980689`（审计/采纳细化）、`5482abac`（报告口径说明）、`f873c539`（环境/显存记录）。修改 `state_machine/candidate_policy.py`（统一 EN 深判证据采纳/融合策略 + `CANDIDATE_EVIDENCE_POLICY_CN_DEEP`，旧 CN 保留给 fast，阈值/强候选 helper 不变）、`mllm/message_builder.py`（deep-only JOINT/DEEP 证据/融合/正式裁决 header 与 investigation evidence context；保留 §14.150 首调/停止/状态/LAST CHECK/锚点，fast/PROMPT_TAIL_RULES 未改）、`state_machine/controller.py`（deep 证据提示/候选 follow-up/review 使用统一深判 CN，执行/触发/权限/去重/预算不变）、`state_machine/evidence_tokenizer.py`（仅 deep 分支 reading/candidate note/artifact meaning 增加采纳融合说明，数值/结构不变）、`scripts/text_action_audit_14151.py`（五类离线审计）+ `scripts/analyze_deep_dual_14150.py` 委托新口径。全量 `pytest -q`：**1991 passed, 6 skipped**。
- **提示与证据包 before/after（C §14.150 → D §14.151）**：用户请求 472/284/`1beb437b0d5975e9` 不变；基础深判 44,569/9,526/`8270f418371e3fea` → 49,876/10,482/`eb2ffa1a5ff4169e`（+5,307 chars/+956 tokens）；调查系统提示 46,309/9,785/`5a327d00aa1c9466` → 50,050/10,461/`59b81f8413427d85`（+3,741/+676）；正式裁决 44,174/9,359/`2ceea5e43b445c2e` → 50,585/10,508/`e8a1db02d24f8b73`（+6,411/+1,149）；LAST CHECK 292/153/`c6eb36c8f4bd0971`、阶段切换 590/212/`a6eaafc2484b7648`、schema 369/111/`57f93864bcf8f928`、finish 结构 1,436/281/`00db8f18bbbb2d28`、finish 指引 501/104/`d21cecb7eff9080a` 均不变；fast 提示 `7d4bfa117fab7a84` 不变。实际 trace 证据包示例：TruFor（51724 authentic）10,684/3,006→13,004/3,426（+420 tokens，reading/note/artifact_meaning 变化，pim_region_check 不变）；PIM（67476）15,469/5,425→17,265/5,570（+145 tokens）；深判局部证据提示（0858）1,823/1,155→1,575/981（−174 tokens）。完整原文/统计在 `sft_data/deep_dual_investigation_14151_20261219/analysis/{prompt_comparison.json,evidence_pack_comparison.json,prompts/,evidence_*_before/after.txt}`。
- **D 组运行**：`scripts/run_dual_151.py` pilot3 `2026-12-19T15:01:22→15:10:10 CST`（3/3，0 failures，528.27s，自动校验 prompt hash 通过）→ 自动 rest13 `15:10:10→15:44:01 CST`（13/13，0 failures，2030.92s）；16/16 完成，0 协议违规/预算耗尽/校验失败，synthesis 16/16，状态/冻结字段/证据链一致 16/16；GPU NVIDIA vGPU-32GB 32760MiB，cgroup limit 96636764160，峰值显存 29.85GB，缓存/Qwen3-VL-8B Base `0c351dd0`/BF16/greedy/JPEG-q95/轮次9/专家5/2048 同前。
- **四组 A/B/C/D 指标（16张：4 Real/12 Fake；8 编辑/8 未编辑）**：总体判对 14/13/14/13；真图误报 0/1/0/0；总体弃权 2/2/2/3；局部正确 8/8/6/5；编辑局部 Tampered 4/4/2/4；未编辑局部 FP 1/1/2/2；编辑/未编辑局部弃权 1/3、2/3、4/2、4/5；both 8/7/6/5；mask-bbox/pixel IoU A .3256/.2768、B .3097/.2512、C .1288/.1014、D .3005/.2410；最终标签冲突 0/1/0/0；校验失败 0/1/0/0；synthesis 16/15/16/16。
- **新增局部证据采纳与融合（B/C/D，bbox/候选ID 实际采纳口径；不用 shared-evidence_id 回退）**：强 TruFor 候选样本 6/6/6（编辑3/未编辑3）；强 TruFor 候选采纳 B 2/7、C 2/7、D 4/7；强候选因仅自然外观/无可见痕迹被否决 B1/C1/D0；明确同区反证排除 B2/C2/D1；其他/未讨论 B2/C2/D2。样本采纳（编辑/未编辑）B 2/0、C 1/1、D 2/2；未采纳样本 B 1/3、C 2/3、D 1/2（同一样本可能同时有采纳与未采纳候选，候选级为 B/C/D 7=2+5、2+5、4+3）。双专家有效同区候选采纳 B 3/7、C 1/6、D 4/7。PIM 新/重定位候选事件 B18/C21/D18，采纳 1/2/2，未采纳 17/19/16，定位改善 1/1/1（67476 PIM c2 bbox 扩展 GT mask 像素 IoU .592 vs TruFor .247，仍未被采纳，D 保持 Fake/Uncertain）。PIM 未同区确认导致强 TruFor 降级疑点 B1/C1/D0；不同区域/图级/峰值误引用疑点样本 B0/C2/D3（D：024 edited 把 TruFor 图级 0.5006 当局部响应；026 edited/55762 把 PIM 峰值 0.9725/0.722 当区域响应）；低 PROBE 与局部 Tampered 被写冲突 B1/C0/D0。
- **统一新口径文字-动作审计（离线，重统计 B/C/D）**：五类计数 B `{negated_called_tool:1, continue_needed_but_finished:2, sufficient_but_called_without_new_need:0, planning_tool_mismatch:0, measured_tool_reported_uncalled:4}`（严格7/总7）；C `{0,8,0,1,0}`（严格8/planning1/总9）；D `{0,5,0,0,0}`（严格5/planning0/总5）。D 严格事件为局部调查尚未测量/未测量却 finish（44747、67476、SD15、Midjourney×2），无①③⑤；C planning mismatch 仍 0824（planning 写 using PROBE 实调 TruFor）；D 51724 edited planning 提到 TruFor/PIM 背景但未明确选工具，按统一口径不计 mismatch。旧 §14.150 报告口径 B严格2/C严格0、B planning0/C planning1；新口径重算同一 B/C 为 B7/C8，补出旧脚本漏检的 continue-needed 与已测 PIM 未调用等类别；同时排除“根据规则，即使…仍需完成局部编辑调查”等规则引用与“需要进一步确认…”残余不确定性表述。
- **重点案例与评价**：改善：44747 C Fake/Uncertain→D Fake/Tampered（强 TruFor 0.903/0.814 + PIM 0.918 同区采纳）；026 edited C Fake/Uncertain→D Fake/Tampered（Imagen 水印作为具体同区反证排除强候选 c2，保留鸟形区域局部编辑判断）；局部 Tampered 检出 2→4/8、IoU 恢复至接近 B。退化/遗留：0824 Real/Not tampered→D Uncertain/Uncertain（首调 TruFor 无 PROBE，局部冲突并重复 PIM 跳过，总/局部均失）；024 original Fake/Not tampered→D Fake/Uncertain（未识别真实 Imagen 水印、未采纳强 TruFor c2 0.762/0.922）；Midjourney 303 Fake/Not tampered→D Fake/Uncertain（仅 PROBE，两次 finish 未测局部，审计 continue-needed×2）；026 original 与 SD15 仍为未编辑局部 FP（水印/强候选误报未消除）；67476 PIM 更准确定位仍未采纳；024 edited/026 edited/55762 仍有图级分数/峰值误写；024 edited 仍 Fake/Uncertain 未检出局部。保留收益：首调分布 D probe7/trufor7/pim2（C 11/2/3），明确局部疑点4张局部首调 C 3/4→D 4/4，首调理由一致 16/16；首裁前两维已测 3→6、≥2专家 6→11、主动补测 9→16、LAST CHECK 返回 12→6、后补测 17→8、单/双/三专家 1/4/11→1/6/9、PIM 调用 14→14；专家调用 42→40、轮次 112→97、输入/输出 token 2,204,613/45,778→2,001,880/38,727、端到端均值 183.8→158.6s（P95 290.9→244.3s）、格式重试/截断 0/0。结论：采纳/融合、正式裁决证据关系与审计口径有可验证改善，但总体/局部正确率回退、未编辑 FP 未降、水印识别与图级/峰值引用仍不稳定、PIM 定位改善未采纳；本轮完成16图后停止等待审核，不建议据此直接扩剩余44或合 main；不开展 SFT/200复测。产物 `sft_data/deep_dual_investigation_14151_20261219/{README.md,records.json/jsonl,run_meta.json,run_status.json,samples_16.json,analysis/{report.md,summary.json,per_image_16.csv/json,cases.json/md,candidate_adoption_table.csv/json,adoption_cases.json,prompt_comparison.json,evidence_pack_comparison.json,prompts/,evidence_*},runs/pilot3,rest13}`；结果提交 `0c8d37be`，随后文档提交。

## §14.152 §14.151 版本剩余44张补齐、完整60图汇总与三组对照设计计划（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与基线**：运行时保持 §14.151（`dac41618`）不变，不修改提示词、控制器、专家配置/缓存/阈值、状态/首调/停止/LAST CHECK/独立 synthesis；只补齐 §14.149 原剩余44张样本的评测并汇总完整60图。A=§14.141 正式 main 原60图历史结果；B=§14.149 双调查目标原60图历史结果；C=§14.152 本轮 §14.151 版本完整60图（复用 §14.151 原16张 + 新跑剩余44张）。
2. **样本与分批**：复用 §14.149 `samples_44.json` / `samples_batch1.json`（22）/ `samples_batch2.json`（22）的样本清单、顺序与确定性分层方式，逐样本校验与 §14.149 完全一致；复用原60图 manifest 真值（`label`、`local_manipulation`/`mask_path`），不从 records 预测取真值。
3. **运行配置**：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家与 baseline60 缓存，独立调查状态、调查/裁决分离、双目标、首调/停止/局部证据采纳与融合、LAST CHECK、独立 synthesis，轮次预算9、专家预算5、max_new_tokens=2048；每批记录实际 GPU、torch/CUDA/transformers、cgroup/磁盘、git 版本与 status、prompt hashes（基础深判 `eb2ffa1a5ff4169e`、调查 `59b81f8413427d85`、正式裁决 `e8a1db02d24f8b73`、阶段切换 `a6eaafc2484b7648`、LAST CHECK 返回 `c6eb36c8f4bd0971`、schema `57f93864bcf8f928`，用户请求 `1beb437b0d5975e9`），自动校验 batch1 22/22 正常后自动继续 batch2。
4. **三组完整横向对照**：分别汇总原16/剩余44/完整60，并按五个数据集与真实类别（Real/Fake、edited/unedited）分组；检测指标含总体正确率、Balanced Accuracy、Precision/Recall/F1、Real 判对/误报/弃权、Fake 检出/漏检/弃权、编辑 Tampered 检出/漏检/弃权、未编辑 Not tampered 判对/误报/弃权、局部正确率/BA/P/R/F1、both、mask-bbox/pixel IoU、定位命中率、局部 Tampered 且定位正确数；弃权与校验失败保留在准确率分母并单独统计，明确计算口径。
5. **自主调查、采纳融合、稳定性与成本**：按用户清单统计首调分布、明确局部疑点局部首调、首裁前两维/主动连续调用/主动补测 vs LAST CHECK 后补测、单双三专家、实际调用顺序及判断效果、PIM 首调/主动/LAST CHECK 后复核、无 PROBE 总体弃权/无局部专家局部弃权、首次 finish 退回；沿用 §14.151 候选级实际采纳口径（最终 suspicious_regions bbox/ID 实际匹配并排除可见结构解释候选）在历史记录支持范围内比较强 TruFor 采纳/否决原因、双专家同区、PIM 独立/重定位、PIM 未确认降级、非目标结构误报、图级/区域/峰值/跨区域误引用、低 PROBE 与局部 Tampered 冲突表述，并对历史缺失字段注明不可比较（不把缺失当0）；统计专家调用、轮次、分阶段/端到端均值中位数P95、token、峰值显存、格式重试/截断/重复/预算耗尽、标签冲突/校验失败/synthesis、统一五类文字-动作审计；区分会话级预算耗尽与末轮裁决校验因预算不足失败。
6. **逐图与结论**：输出三组逐图 CSV（调用路径、总体局部标签、候选采纳、定位 IoU、弃权原因、耗时）、A→C/B→C 改对/改错/弃权转化/保持计数与样本；重点案例原始输出；回答六问（16图首调收益在44保持性、机械三专家与必要复核、强/双专家证据采纳对检出定位、未编辑弃权普遍性、vs main/§14.149 改善退化与代价、SFT Base 适配性与工程/提示/SFT 优先级建议）。
7. **交付**：新建 `sft_data/deep_dual_investigation_14152_20261219/`（samples_44/batch manifests、runs/batch1+batch2 records/traces/prompts/run.logs/run_meta/failures/prompt_comparison、records_44、combined_60 records/samples/trace_index、analysis report/summary/per_image_60_three_arm/adoption/audit/cases/provenance）；更新 `plan.md` §14.152、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`（保留历史/编号）；完成两批运行与全部分析后提交并推送当前分支；不合并 main、不开展 SFT/200图复测，完成后停止等待审核。

### §14.152 实施与结果（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

- **提交与边界**：运行时严格保持 §14.151（`dac41618`）不变，未修改提示词、控制器、专家配置/缓存/阈值、状态/首调/停止/LAST CHECK/独立 synthesis；本轮仅评测/分析。提交：`366dbbf4`（§14.152 设计计划+剩余44调度器）、`a2e5316e`（完整60三组分析/报告/README脚本+离线审计否定上下文修正与测试）、`050973de`（新44结果、完整60合并、全部分析产物与README）。main 未合并，未开展 SFT/200图复测。
- **两批运行进度与验证**：`scripts/run_dual_rest44_14152.py` 自动 batch1→batch2；batch1 `2026-12-19T16:48:06→17:55:55 CST`（4069.4s，22/22 records，22 traces，0 failures，rc=0，自动校验通过）→ 自动 batch2 `17:55:56→19:05:08 CST`（4152.57s，22/22，22 traces，0 failures，rc=0，校验通过）；合计44/44、0 failures，精确复用 §14.149 `samples_44/batch1/batch2` 样本顺序与原始60 manifest 真值。每批记录 environment_before/after、run.log、run_meta/run_status；环境 GPU `NVIDIA vGPU-32GB` 32760MiB（batch1/2 before：32356MiB free），torch 2.5.1+cu124/CUDA 12.4/transformers 5.14.0，cgroup limit 96636764160，磁盘可用16G；C 完整60峰值显存 32.18GB；模型 Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，三专家原缓存，轮次9/专家5/max_new_tokens=2048，调查/裁决分离、双目标、LAST CHECK、独立 synthesis。
- **提示词/产物哈希核验**：batch1/batch2 prompt_comparison 与 record prompt_artifacts 对 §14.151 预期全部一致（0 mismatch）；C60 trace 用户请求 sha16 全为 `1beb437b0d5975e9`、system prompt 全为 `e8a1db02d24f8b73`；prompt hashes：基础深判 `eb2ffa1a5ff4169e`、调查 `59b81f8413427d85`、正式裁决 `e8a1db02d24f8b73`、阶段切换 `a6eaafc2484b7648`、LAST CHECK `c6eb36c8f4bd0971`、schema `57f93864bcf8f928`；分析 warnings=[]。
- **覆盖与三组**：A=§14.141 main 原60；B=§14.149 双目标原60；C=§14.152 §14.151 完整60（复用原16 + 本轮剩余44），C/B/A 均60/60无缺失；真值统一来自原始 `samples_60.json`（Real24/Fake36/edited18/unedited42；五数据集各12）。
- **完整60检测与定位（A/B/C）**：总体正确 53/48/50（88.3%/80.0%/83.3%），总体BA .868/.7847/.8125，总体P/R/F1 A .9444/ B .9118/.8611/.8857 / C .9167；Real24 判对/FP/弃权 19/2/3、17/3/4、17/3/4；Fake36 检出/漏检/弃权 34/1/1、31/2/3、33/1/2；edited18 Tampered/漏检/弃权 12/5/1、11/4/3、12/2/4；unedited42 Not tampered/FP/弃权 30/3/9、22/6/14、26/8/8；局部正确 42/33/38（70.0%/55.0%/63.3%），局部BA .6905/.5675/.6428，局部P/R/F1 A .8/.6667/.7273、B .6471/.6111/.6286、C .6/.6667/.6316；both 40/31/35；bbox/pixel IoU A .4578/.4079、B .4074/.3554、C .4776/.4109（检出Tampered子集 C .7164/.6163），定位命中 pixel≥.1 12/18、10/18、11/18（bbox同），局部Tampered且定位正确 12/10/11；弃权与校验失败均在准确率分母并单列；原16/剩余44分层与原细项见 `analysis/report.md` §2.1/§2.2/§2.3 及 summary。
- **分组（完整60）**：真实类别 Real/Fake 与 edited/unedited 均已单列（2.2）；五数据集（2.3）C 相对 A/B：Columbia 总体 10/12 vs A12/12、B10/12，局部 11/12 vs B9/12；AutoSplice 总体9/12 vs B7/12、局部8/12 vs B4/12；EditBench 总体12/12 vs A/B11/12 但局部5/12低于A/B7/12（未编辑FP 3/6）；GenImage 总体8/12低于A10/B9、局部5/12（未编辑FP3/12）；MNW 总体11/12=A/B，局部9/12低于A11/12、高于B8/12；完整分组数值以 `summary.json` 的 `by_dataset/by_label/by_local` 为准。
- **自主调查（完整60）**：C 首调 probe/trufor/pim 42/15/3（70.0%/25.0%/5.0%）vs A 55/5/0、B 59/1/0；明确局部疑点4张局部首调 C4/4、A2/4、B1/4；首轮具体异常代理局部首调 C17/22=77.3% vs B1/21、A5/23；首次正式裁决前整体/局部已测 C46/26、B59/41，两维均测 C12/B40，仅整体 C34/B19，仅局部 C14/B1，均未测0/0，无局部测量却给明确局部标签 C24/B5，无整体测量却给明确总体 C9/B0；首裁前≥2次调用 C24/B40（调用次数分布 C 1/2/3=36/15/9，B=20/9/31）；主动补测 C33次/24样本 vs B71/40，LAST CHECK后补测 C61/37 vs B43/23（次数占比35.1%:64.9% vs 62.3%:37.7%）；首次finish后LC返回调查 C39 vs B23；单/双/三专家 C3/20/37 vs B0/6/54 vs A4/49/7；PIM调用 C46（76.7%）vs B54（90.0%）vs A8（13.3%），PIM首调 C3、主动非首调首裁前 C18/18、LAST CHECK后复核 C25；无PROBE而总体弃权 C2/60（3aac、0824）vs A1/B0，无局部专家而局部弃权 C1/60（Midjourney303）；完整60实际调用顺序C共8种（probe>trufor>pim 30、probe>trufor 11、trufor>pim 8、trufor>pim>probe 5、pim>trufor>probe 2、trufor 2、pim>trufor 1、probe 1），各顺序正确/局部/IoU见报告§3.2；PIM首裁前/后LC调用 C21/25、B31/23。
- **局部证据采纳/融合（完整60）**：强 TruFor 候选样本16（编辑9/未编辑7），样本采纳率 C 编辑7/9=77.8%、未编辑4/7=57.1%、总11/16=68.8% vs B 66.7%/28.6%/50.0% vs A 77.8%/28.6%/56.2%；候选采纳 C11/17=64.7% vs B8/17=47.1% vs A9/17=52.9%；C未采纳6原因=同区反证1/仅自然2/未讨论2/其他1；双专家同区候选 C20采纳13=65.0% vs B19/9=47.4% vs A2/0；PIM新/重定位事件 C64采纳10（独立50/2=4.0%，重定位14/8=57.1%）vs B70/7（57/2,13/5）vs A8/1（6/1,2/0）；PIM定位改善1未采纳1（67476 edited c2 GT mask IoU .592 vs TruFor .247，最终Uncertain）；PIM未确认导致强TruFor降级疑点 C0 vs B2/A1；图级/峰值误引用 C3句/3样本（PIM峰值2：55762 edited、026 edited；TruFor图级1：024 edited）vs A6句/5样本（全部TruFor图级）vs B0；低PROBE+局部Tampered C2（sub13 edited冲突/标签冲突/校验失败1；41587 edited正确协调）、B7（sub19 edited冲突1）、A3（均正确协调）；低PROBE“不支持整体Fake”措辞筛选 C3/B4/A0（非均算冲突）；非目标结构词正向文本FP C2/8（9e37自然阴影边缘、016original水印）、B3/6（3aac反射阴影、045original水印、016original水印）、A0/3；人工复核结构相关FP C4/8（水印3：081original、026original、016original；自然结构1：9e37；其他4）、B3/6（水印2、自然1、其他3）、A2/3（水印1、自然1、其他1）；B 高亮强候选未采纳: 081original水印、026edited水印、024original水印等；A/B/C 缺失字段按4.1标注不可比（A无phase/abstention，三组无独立formal/review elapsed）。
- **稳定性/成本（完整60 A/B/C）**：专家调用总/均值 123/2.05、174/2.9、154/2.567；模型轮次均值/中位/P95 4.867/5/6、6.833/6.5/9.05、7.033/7.5/9；synthesis前合并调查阶段均值/中位/P95 106.536/96.253/202.488、197.222/197.462/300.066、166.995/161.914/260.535s；单独正式裁决/复核耗时三组均未记录（N/A，不视为0）；synthesis均值/中位/P95 10.409/9.346/16.402、11.876/11.489/18.884、11.535/10.856/19.213s；端到端均值/中位/P95 117.011/107.582/215.413、209.207/210.211/310.814、178.635/173.069/271.911s；输入/输出token 4,869,473/123,111、8,621,115/209,578、9,022,611/159,168；峰值显存29.72/31.86/32.18GB；格式重试9/19/6、截断9/19/4、重复跳过0/2/2；会话预算耗尽0/0/0、forced_conclusion 0/0/0；verdict_validation_failed 0/3/1（B/C全部为budget_exhausted预算原因，非会话级预算耗尽）；最终标签冲突0/3/1；synthesis完成60/57/59（C失败1为sub13 edited：validation failed budget_exhausted + skipped_invalid_verdict）。
- **统一五类文字-动作审计（完整60）**：A无phase_turn_records/finish字段不可比（非0）；B五类={negated1, continue4, sufficient1, planning0, measured_uncalled4}严格10/总10；C={0,19,0,0,0}严格19/总19；C old16 5、rest44 14，B old16 7/rest44 3（旧口径B strict2/C0差异为旧脚本漏检，按§14.151统一规则重算）。本轮修正离线审计一处否定上下文误报（“无具体未解决疑点需要进一步调查”曾被前文“但”触发），C完整60 continue 20→19；其余C 19条均为文字称局部未测量/仍需确认却finish（18样本，Midjourney×2），属文字-动作矛盾，后续可能经LAST CHECK返回，不等同最终标签错误；B 4条 continue 含3条局部未测/需继续或矛盾+1条新需求，另有negated_call 51724 edited、sufficient_call Wukong、measured_tool_reported_uncalled sub19（4句）。A/B/C 事件明细见 `analysis/unified_text_action_audit.json`。
- **转化（完整60）**：A→C 总体 改对2/弃→对0/改错3/坚持正确48/对→弃2/错→弃0/保持弃权4/保持错误1/标签变化7；局部 3/7/7/28/对→弃7/错→弃2/残弃3/保持错误3/标签变化26；both 改善8/保持正确27/退化13/非both12；配对 McNemar overall 5/2 p=.453、local14/10 p=.541、both13/8 p=.383。B→C 总体 2/4/2/44/2/1/保持弃权3/保持错误2；局部5/9/5/24/4/2/2/6/3；both 改善14/保持21/退化10/非both15；McNemar overall4/6 p=.754、local9/14 p=.405、both10/14 p=.541。
- **六问结论**：①16图局部首调倾向在剩余44保持但衰减：C首轮代理剩余44 8/13=61.5%（B 0/13），原16 9/9；完整60 C17/22=77.3% vs B1/21，但代理非人工评分。②C较B显著减少机械三专家（90.0%→61.7%）与PIM调用（90.0→76.7%），但仍高于A11.7%；主动补测少（33 vs B71）而LAST CHECK返回/后补测重（50/39 vs B26/23；61/37 vs 43/23），首要问题是首裁前局部测量不足/提前finish（首裁前局部已测26 vs B41；无局部测量却给明确局部24 vs B5；审计19 vs B10）。③采纳提升：强TruFor 64.7% vs A52.9/B47.1，双专家同区65.0% vs B47.4/A0；IoU C .4776/.4109优于A/B，但编辑Tampered C12/18仅与A持平、局部正确38/60低于A42/60、未编辑FP8/42高于A3/B6，采纳改善未转化为相对A净提升。④未编辑大量弃权主要是原16困难特性（C old16 5/8=62.5% vs rest44 3/34=8.8%、full42=8/42=19.0%），剩余44/完整60主要问题转为未编辑局部FP升高（C完整8/42=19.0% vs A7.1%/B14.3%）。⑤vs A：C总体-3正确/BA-.0555/真图FP+1/局部-4/both-5，但IoU略升、局部探测/IoU略有改善；vs B：总体+2/局部+5/both+4但未编辑FP+2；成本更高时长提示/轮次/LAST CHECK返工，显存略升，相比B调用与端到端下降。⑥当前C不宜直接作为后续SFT唯一候选Base；优先级：①工程修复（分阶段耗时与校验/审计记录、可复现性与失败根因）、②提示词优化（水印/非目标结构实际匹配与否认矛盾、自然阴影边缘误报、低PROBE协调不得阻止局部Tampered→Fake、停止策略与两维测量/减少首裁前局部未测finish、引用约束）、③SFT待工程+提示稳定后再评估（以A/main或修正C为基线，聚焦融合/校准/弃权/停止高质量轨迹，保留独立评测集）。
- **重点案例**：sub13 edited C Uncertain/Tampered validation_failed budget_exhausted、synthesis skipped_invalid_verdict（PROBE 0.0001低 + TruFor 0.946/0.924 + PIM 0.927同区；模型因低PROBE无法将整体改Fake导致预算耗尽）；B sub19 edited 同类冲突/校验失败（Uncertain/Tampered）；B sub04 edited 校验修正后JSON verdict=Fake但reasoning仍写“整体判断Real”存在文本-标签不一致（控制器只校验JSON）；C Midjourney303 仅probe、局部未测却finish→局部Uncertain（无局部专家而局部弃权唯一）；C 9e37 Real/Not tampered 凭自然视觉/阴影裁Fake/Tampered且两工具候选未覆盖请求区域；C 081/026 original 水印区域FP（026文本否认水印）；C 016 original 正向水印FP；B 045/016 original 水印正向FP；C 3aac/9e37 自然阴影边缘正向误报；C autosplice55762 edited/026 edited PIM峰值当区域响应、024 edited TruFor图级0.5006当局部响应。
- **交付**：`sft_data/deep_dual_investigation_14152_20261219/`：README、samples_44/batch1/2、batch_manifest、scheduler.log、run_meta/run_status、runs/batch1/2（records.json/jsonl、traces 44、prompts、run.log、failures、prompt_comparison、run_meta）、records_44.json、combined_60/{records_60.json/jsonl,samples_60.json,trace_index.json}、analysis/{report.md,summary.json,per_image_60_three_arm.json/csv,candidate_adoption_table.json/csv,adoption_cases.json,unified_text_action_audit.json,run_provenance.json,cases.json/md}；更新 plan §14.152、KNOWN_ISSUES §AE、EXPERIMENT_REVIEW §25、claude_operation_log。全量 pytest 1991 passed/6 skipped。完成后停止等待审核完整60结果。


## §14.153 §14.152 完整60图离线错例分析与后续方向（设计计划，2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界**：仅复用 §14.152 完整60已有 records、traces、专家证据/候选、热图/可靠性图（如已保存）与原图做离线分析；不重新运行模型/专家，不修改运行时代码、提示词、控制器、专家配置或缓存，不开展 SFT/200图复测，不合并 main；分析与产物单独提交并推送当前分支，完成后停止等待审核。
2. **8张局部误报逐图分析**：锁定 §14.152 C 完整60中实际未编辑但判局部 Tampered 的8张（2张真实照片+6张未编辑生成图），逐图结合原图、专家热图/可靠性图/候选区域、实际 MLLM 多轮对话与最终报告回答：首轮视觉观察/首调专家理由；TruFor/PIM 返回的候选响应、可靠性、空间位置、实际画面内容与对应热图；两专家是否同区及模型是否混用不同候选证据；模型如何解释及哪轮决定采纳（引用原始输出）；响应可能来源（真实编辑/水印/自然结构/生成伪影/专家误报）与证据支持度；对照 A=§14.141 main、B=§14.149 为何未误报或是否同样误报；区分专家高响应、模型误读强度/可靠性、跨区错误融合、整图生成伪影误当局部编辑、知道合理解释仍过度采纳；为每/类误报配对证据特征相似、实际编辑且成功检出的正例，提出既减误报又保留隐性编辑检出的方向。
3. **提前停止与调查过程统计（完整60）**：遍历 C 完整60调查轨迹，统计首调 PROBE/TruFor/PIM 后直接结束调查、首次正式裁决前自主完成第2/3次专家调用、首次 finish 时仍有目标未测量/疑点未解决、LAST CHECK 退回后补测、补测后首次→最终结论改善/退化/不变；重点复盘仅全局证据结束局部未确认、仅局部证据结束整图缺失（如 0824）、TruFor 已返回但未解决局部疑点未主动调 PIM、文字称需补测却 finish/verdict、已有充分证据仍低价值补测；结合对话判定问题归属（目标理解/专家选择/证据解读/停止条件/动作协议/控制器限制），区分合理提前结束（如强 TruFor 高响应高可靠已足够）与过早停止，不把调全专家当完成标准。
4. **最终标签冲突复盘**：按时间线复盘 Columbia `columbia__canong3_kodakdcs330_sub_13__edited` 每轮模型输出/工具执行、专家证据与解释、首次标签冲突、LAST CHECK 反馈及后续修改、轮次/剩余预算/最终失败原因；判断低 PROBE 是否仍被当作否定总体 Fake、是否理解局部 Tampered 足以支持 Fake、是否存在重复反馈/无效重写消耗裁决预算、一致性检查是否按预期执行及工程改进空间；检查其余59张曾出现、随后成功修正的标签冲突并对比成功/失败原因。
5. **代码/提示词归属与历史去重**：阅读当前分支系统提示、证据投递、调查状态、finish_investigation、LAST CHECK、最终裁决及预算处理代码；对问题按 A 工程/协议缺陷、B 提示词/证据投递冲突、C 模型证据理解/融合/自主决策（适合 SFT）、D 专家能力/数据局限分类（可多类），给实际案例、代码位置、原因与建议；结合 `EXPERIMENT_REVIEW.md` §14.144–§14.152 说明已尝试但效果有限的方法，避免重复。
6. **交付与建议**：输出离线报告（8张误报逐图+正反例配对；60图停止/主动补测统计；标签冲突全过程与根因；按 A/B/C/D 问题清单；SFT 前优先修复项；§14.152 是否适合固定为下一阶段 SFT 候选基线的判断；SFT 问题需准备的正反例类型、监督哪一轮输出、希望学会的行为，原60/200仅分析评测不入训练集）；保存分析脚本、逐图/逐候选对照表、时间线 JSON/CSV、报告到 `sft_data/offline_analysis_14153_20261219/`；更新 `plan.md` §14.153、`KNOWN_ISSUES.md`、`claude_operation_log.md`，提交并推送当前分支；完成后停止，不改管线/控制器/不 SFT/不合 main。

### §14.153 实施与结果（2026-12-19，离线分析，分支 `codex/deep-investigation-state`，未合 main）

- **范围与产物**：仅离线复用 §14.152 完整60 records/traces/专家证据/候选/热图/original 与 A/B 历史结果，不重新运行模型/专家，不改任何运行时提示词/控制器/专家/缓存。脚本：`scripts/analyze_offline_error_14153.py`、`scripts/analyze_offline_error_14153_report.py`；产物 `sft_data/offline_analysis_14153_20261219/`（README、analysis/report.md、summary.json、fp8_analysis.json、fp8_per_image.csv、fp8_candidates.csv、fp8_timeline_turns.csv、positive_pairs.json/csv、stop60_analysis.json、stop60_per_image.csv、label_conflict_analysis.json、label_conflict_sub13_timeline.csv、strong_before_pim.json/csv、audit_continue_needed_events.json/csv、issue_matrix.json/csv、sft_plan.csv）。提交：脚本 `b6b55edc`、结果 `e7952310`、文档随本次提交推送。
- **8张局部误报（C 未编辑却 Tampered=8/42；2真实照片+6未编辑生成图；A/B/C FP集合3/6/8）**：①水印3张：`eb_gen_081_ostrich__original`（TruFor c1 0.873/0.805+PIM 0.902，IoU0.834，右下 Parti ImagenSR 水印；A/C FP、B 正确排除）、`eb_gen_026_bird__original`（TruFor c2 0.889/0.656+PIM 0.818，Imagen 水印；最终文本误称无水印；A 排除、B Uncertain、C FP）、`eb_gen_016_letter_style_real__original`（TruFor 0.896/0.655，PIM 请求区 mean0.400/peak0.855 被过度称支持；模型明确看到 Imagen 水印却称可能后期添加；A 正确、B/C FP）；②生成伪影/人脸/手臂3张：`genimage__SD15__836_sdv5_00039__q95`（单 TruFor c1 0.776/0.650 近强档接受，PIM 跳过；A/C FP、B Uncertain）、`mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`（PIM 独立 c4 0.925 在自拍前景手臂，TruFor 面部非强不重叠；A/B 正确、C 新增FP）、`mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`（PIM 0.955 人脸+TruFor 0.719/0.337，IoU0.412 合并升级；A 正确、B/C FP）；③真实照片自然主体2张：`genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`（首调 PIM 请求 bbox [580,130,900,550] 实为白椅区、零高响应；PIM 独立 c1 0.817 实际在黄椅区；TruFor c4/c5 非强；最终 bbox 无任何工具高响应，凭‘黄椅悬浮’视觉幻觉+跨区支持判 Tampered；A/B Not tampered、C 新增FP）、`genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`（TruFor 0.840/0.474+PIM 0.853 同区 IoU0.722，双非强被升级 Tampered；A/B 正确、C 新增FP）。正例配对：单 TruFor 强 sub04 edited 0.989/0.923、sub11 edited 0.993/0.988；双强同区 44747 edited 0.903/0.814+PIM0.918 IoU0.898、sub19 edited 0.988/0.981+PIM0.964 IoU0.973、41587 edited 0.877/0.777+PIM0.849 IoU0.622；PIM-only 强正例 63067 edited PIM0.941；水印同源编辑版正例 081/026/016 edited（排除水印并检出中央/花朵真实编辑）；非强同区真编辑 eb016 edited 0.786/0.432+PIM0.810 IoU0.884（说明单纯提高强档拒非强会损失真实召回）。
- **60图停止/补测统计**：首调后仅1次调用即 finish 36/60（PROBE 34、TruFor 2（sub11/sub04 edited 0.99+正确合理）、PIM 0）；首调 PROBE 42例中34例（81.0%）直接 finish，33/34 后被 LAST CHECK 拉回补局部，仅 Midjourney303 从未补局部；首裁前自主调用数 1/2/3=36/15/9（≥2=24、≥3=9）；首次 finish 状态仅整体测34（首裁前无局部测量却给明确局部标签24）、仅局部测14（9e37/3aac/0824 全程未PROBE，sub13 后被LC补PROBE，Firefly150/Google 后补PROBE），两维均测12（其中首裁局部仍 Uncertain 4：51724 authentic/edited、024 edited、110 gecko edited）；首次正式裁决无整体测量却给明确总体9/60；LAST CHECK 返回39样本/50次，返回后补测37样本/61次（trufor33/pim25/probe3），2例返回未补测（Midjourney303、0808）；补测后（37样本）总体改善4/退化0/不变32/非正确改写1，局部改善4（Google Imagen4、44747/41587/63067 edited）/退化1（SD15 Not tampered→Tampered FP）/不变29/非正确改写3（62b、dfe5、eb081 original Uncertain→Tampered仍错），both改善5/退化1；19条 continue_needed_but_finished 审计（18样本，Midjourney303两次，全部文字称局部未测量/需验证却 finish；无①③④⑤）。
- **重点停止案例**：0824（局部 trufor+pim 后无 PROBE 直接 finish，首裁/最终 Uncertain/Uncertain，重复 PIM 被去重跳过，覆盖检查未拦截 overall Uncertain+整图未测）；Midjourney303（probe-only 两次 finish 忽略 LAST CHECK coverage，issue 去重后 coverage_check failed 仍 synthesis completed，final local Uncertain 无局部测量）；Wukong（TruFor 低分后文本误写局部未测量、称无其他专家可补，PIM 实际可用，final local Uncertain）；0808（TruFor 0.732/0.363 低可靠，LAST CHECK candidate_exclusion 允许 PIM 但模型不调、重复 finish，最终 Real/Not tampered 正确但过程可疑）；eb70/e283（强 TruFor 0.773/0.858、0.780/0.857 被‘自然/无痕迹’否决、不调 PIM，最终正确但与提示冲突，显示选择性采纳不一致）；SD15（强 TruFor 0.776/0.650 接受 FP）；sub11/sub04 edited（合理提前结束正例）；11例强 TruFor 后仍调 PIM（7例左右为同区确认/水印强化，eb081/026 edited/024 original 用于其他区域；sub19 请求 bbox 还出现坐标交换 [710,460,999,760]）。
- **标签冲突复盘**：`columbia__canong3_kodakdcs330_sub_13__edited`：GT Fake/Tampered，T1 TruFor c1 0.946/0.924、T2 PIM 同区0.927 IoU0.878、T6 PROBE 6.3e-05；T3 finish（overall无测量）、T4 formal Uncertain/Tampered（首次冲突）→LAST CHECK coverage_review 要求改 Fake 或降级局部→T5 仍 Uncertain/Tampered→LAST CHECK closing_gap 允许 probe 返回调查→T6 调 PROBE 低分→T7 finish→T8 formal Uncertain/Tampered→LAST CHECK coverage rewrite→T9 formal Uncertain/Tampered（“无法将整体 verdict 改为 Fake，因为 PROBE 低分不支持…”）；模型轮次9/9耗尽，final validation gate 因 `model_turn_count<turn_budget` 为假直接记 failed checklist turn9 reason=budget_exhausted（feedback=null），synthesis skipped_invalid_verdict；formal verdict 4次、pure rewrites2、finish2、LC返回1/后补测1、expert calls3/5。检测本身正确，失败因模型反复不服从 local Tampered→Fake（仍把极低PROBE当总体Fake否决）+ LAST CHECK rewrite/closing_gap 与 final gate 顺序消耗完预算、未预留纠正轮。其余59张曾冲突并修正2张：sub18 edited（T4 Uncertain/Tampered→一次 coverage_review→T5 Fake/Tampered pass，轮次5/9）与 eb016 edited（T4 Uncertain/Tampered→T5/T6 仍拒→final validation correcting 反馈→T7 Fake/Tampered pass_after_correction，轮次7/9）；比较：成功者及时服从或仍有 final 纠正余量，sub13 多一次 probe 返工且四次拒绝。C 其他未解决覆盖记录：Midjourney303（local_uncertain_without_trufor）、0857（overall_real_with_whole_fake_evidence）、eb016 original（edit_process_claim）均 synthesis completed；B 历史 validation 非pass 6例（3失败3修正），A 0。
- **问题清单与归属**：I-01 A/P0 finish无目标门控+coverage去重后静默接受；I-02 A/P0 标签冲突final gate在预算边界无纠正轮/无安全降级；I-03 A/P0 grounding仅验evidence_id不验bbox高响应；I-04 A/B/P1 水印/非目标结构无客观核验；I-05 B/P1 CN_DEEP允许非强同区互证/PIM独立强但缺‘非强无正证不升级’防线（与正例tradeoff）；I-06 B/A/P0 停止/双目标提示冲突（no requirement to measure both dimensions vs 独立调查）+覆盖漏 overall Uncertain未测整图；I-07 C/B/P0 低PROBE均当overall Fake否决、指令遵循失败；I-08 C/B/P1 跨区融合/坐标错配/视觉幻觉；I-09 C/B/P2 强TruFor选择性采纳/自然性否决不一致；I-10 C/P3 充分证据仍11例低价值PIM补测；I-11 D/C/P2 专家对水印/生成人脸手臂/自然主体高响应及EditBench水印数据边界；I-12 A/P2 分阶段耗时/可观测性缺口。历史去重：§14.144语义统一、§14.146阶段分离、§14.147双目标、§14.150首调停止、§14.151证据采纳提示均已显示效果有限或副作用，不建议重复大幅改提示/强制专家。
- **SFT 前优先级与基线建议**：P0先修I-02、I-01/I-06、I-03；P1修I-04、I-05、I-07短提示提醒；P2/P3 I-12/I-09/I-10/I-11。**暂不直接固定§14.152(C)为下一阶段SFT唯一候选基线**：C完整60总体50/60 vs A53/B48、局部38 vs A42/B33、both35 vs A40/B31、未编辑FP8 vs A3/B6、validation_failed1/synthesis59、审计19 vs B10、首裁前局部已测26 vs B41；优势是IoU0.4776/0.4109最高、强TruFor采纳64.7%/双专家65.0%最高、比B总体/局部/both提升。若现在必须选检测稳定性基线，A §14.141 main更稳；应先修P0工程+P1最小提示并复测原60，再评估C-fixed。SFT计划S-01~S-05：低PROBE+局部Tampered→Fake正反例；证据采纳/跨区/校准（强/双强/PIM-only/非强/水印/生成伪影正反例）；停止/双目标/主动补测正反例；坐标引用一致性；专家局限不应交给SFT修正。监督轮次为证据返回后的planning/reasoning、finish_investigation、formal verdict、validation纠正轮；原60/200仅分析评测不入训练集。
- **完成状态**：全量离线分析完成；更新 plan §14.153、KNOWN_ISSUES §AF、claude_operation_log；提交脚本/结果/文档并推送当前分支；未修改运行时/控制器/提示词/专家，未 SFT、未200图复测、未合并 main；完成后停止等待审核。


## §14.154 最终标签一致性检查与预算分配修复（设计计划，2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与保留项**：基于 §14.152 运行时与 §14.153 离线分析，仅修复最终标签一致性检查的优先级/反馈合并/预算分配，并修复 `scripts/analyze_offline_error_14153.py` 的 `fp8_per_image.csv` 导出遗漏；保持 §14.151 首调策略、局部证据融合、调查结束条件、PIM 自主复核、区域引用机制、快判不变；不改专家/缓存/阈值/标签语义，不开展完整60/200图/SFT，不合并 main；完成后三图验证并停止等待确认。
2. **标签一致性优先检查**：每次收到正式 verdict 时先做最终标签一致性检查（local_manipulation=Tampered → verdict=Fake）；该检查独立于 LAST CHECK 开关、证据状态去重与普通复核次数限制；若同时存在其他结案/coverage 问题，合并为一次反馈并优先明确指出标签冲突，避免多个检查依次退回重复消耗轮次；控制器不直接改标签，只反馈给 MLLM 重新输出合法正式裁决。
3. **反馈内容**：一次性纠正反馈明确说明：总体 Fake 表示整图生成或局部篡改任一成立；PROBE 低分仅减弱整图 AI 生成嫌疑，不能否定已成立的局部编辑；即使底图是真实拍摄，只要局部 Tampered 成立总体仍应为 Fake；保留已有且有证据支持的局部判断与定位，不得仅为满足标签一致性而降级局部标签。
4. **预算与 final-only 纠正**：保留常规调查/专家预算；常规模型轮次有余量时优先用现有轮次纠正；若最后一轮或强制结案仍出现标签冲突，允许额外一次 final-only 纠正轮（不重新开放调查、不调用专家、不重复普通 LAST CHECK，使用已有正式裁决输出协议，每会话最多一次）；纠正后仍冲突则保留模型原始输出与纠正输出，记录 `verdict_validation_failed` 及具体原因，跳过 synthesis；若模型将原本有充分证据支持的 Tampered 降为 Not tampered/Uncertain，记录降级前后标签、证据与理由，区分合理重新判断与仅消除冲突而降级；记录普通模型轮次、额外纠正轮次、触发原因、纠正前后标签、最终校验状态，区分实际调查成本与协议纠正成本。
5. **CSV 导出修复**：检查并修复 `scripts/analyze_offline_error_14153.py` 生成 `fp8_per_image.csv` 的遗漏遍历（当前疑为循环缩进/覆盖导致仅导出最后一条），复用已有离线分析结果重生成 CSV，确保8张误报全部列出且与 `fp8_analysis.json` 一致。
6. **验证与交付**：先写针对性回归（正常裁决不额外消耗轮次；有剩余预算冲突；最后一轮冲突；LAST CHECK 关闭/普通复核去重仍检查；额外纠正后仍冲突；降级局部审计记录）；全量相关测试通过后用 §14.152 同配置真实运行 `columbia__canong3_kodakdcs330_sub_13__edited`、`columbia__canong3_kodakdcs330_sub_18__edited`、`eb_gen_016_letter_style_real__edited` 三张，逐图对照 §14.152 对话/专家调用/轮次/标签/synthesis 并输出对照报告；更新 `plan.md` §14.154、`KNOWN_ISSUES.md`（保留原编号，说明已修复/剩余）、`claude_operation_log.md`；提交代码、测试、修复 CSV、三图记录与对照报告并推送当前分支；三图完成后停止。

### §14.154 实施与结果（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

- **范围与边界**：基于 §14.152 运行时（§14.151 策略）与 §14.153 离线分析，仅修复最终标签一致性检查优先级/反馈合并/预算分配，以及 `scripts/analyze_offline_error_14153.py` 的 `fp8_per_image.csv` 导出遗漏。保持 §14.151 首调策略、局部证据融合、调查结束条件、PIM 自主复核、区域引用机制与快判不变；未改专家/缓存/阈值/提示词（三图运行 prompt/artifact hash 0 mismatch）、未开展完整60/200图/SFT、未合并 main。代码提交 `622ed0e5`（控制器/测试/脚本），结果提交 `3200240e`（CSV/对照/README）与 `b9ab317f`（三图原始 records/traces/prompts/run.log/run_meta）。
- **一致性检查优先与合并反馈**：每次正式裁决被接受后，在 LAST CHECK 复核反馈/返回调查之前先检查 `local_manipulation=Tampered` 是否对应总体 `verdict=Fake`；该检查独立于 `last_check` 开关、`last_check_seen_issues` 去重与普通复核次数/分类。冲突时：
  - 过滤 `coverage_review` 中重复的 `overall_not_fake_with_local_tampered` 条目（避免其“或降级局部”措辞与四要点冲突），将同一份结案的其他复核问题（LAST CHECK coverage/local_closing/candidate_exclusion/closing_*）与 `certainty` 字段问题合并为一条反馈，标签冲突说明置首；反馈明确四要点（总体 Fake = 整图生成或局部篡改任一成立；PROBE 低分仅减弱整图 AI 生成嫌疑，不能否定已成立的局部编辑；底图真实拍摄但局部 Tampered 成立总体仍为 Fake；保留已有且有证据支持的局部判断与定位，不得仅为一致性降级局部标签），并说明控制器不修改标签、由 MLLM 重新输出正式裁决。
  - 冲突纠正轮固定为 final-only 重写（`verdict_validation_pending` 拒绝工具调用），常规预算余量（`model_turn_count < turn_budget`）优先使用下一常规轮；检查记录 `correcting` + `budget_mode=existing_normal_turn_budget` + `merged_review_types`/`merged_other_feedback`；LAST CHECK 原始 check 仍保留并标 `merged_into_final_validation=True`。
- **预算与一次 extra final-only 纠正**：保留 turn_budget=9 与 expert limit=5。若最后一轮或强制结案后仍有标签冲突，gate 记录 `pending_extra_final_only`，循环结束后执行一次 `_request_conclusion(..., protocol_mode="final", context="extra_final_validation", extra_final_validation=True)`：不重新开放调查、不执行专家调用（若输出含 `<call_*>` 仅记录 `corrected_calls_requested`，`corrected_calls_executed=False`）、不重复普通 LAST CHECK；每会话最多一次（`extra_final_validation_turns`）。纠正后仍冲突/无合法 verdict/缺 report/含工具调用时，保留 `original_output`/`original_verdict`/`original_local`、`final_output`/`final_verdict`/`final_local` 与 `extra_final_only.corrected_output` 及 `failure_reason`，置 `verdict_validation_failed=true`（含顶层 `verdict_validation_failure_reason`），synthesis 沿用既有 `skipped_invalid_verdict`/`verdict_validation_failed` 跳过。控制器从不直接改标签。
- **降级审计与轮次核算**：若原冲突的局部 Tampered 最终变为 Uncertain/Not tampered，`verdict_validation.local_downgrade_audit` 记录前后 verdict/local/regions/reasoning/report、局部 evidence tokens/候选/strong_candidate、`before/after` 及分类（`reasonable_rejudgment` vs `downgrade_merely_to_clear_conflict` vs `unclear`）与证据依据；分类是基于模型文本/引用的审计启发式，不是控制器语义改判。轮次记录写入 `verdict_validation.turn_accounting`、`final_verdict.turn_accounting`、counters、`phase_protocol.turn_counts`（`ordinary_model_turns`、`extra_final_validation_turns`、`model_turn_count_final` 含 extra）与 `phase_protocol.verdict_validation_accounting`；extra turn 的 phase turn record 标 `context=extra_final_validation` 与 `verdict_validation_extra_turn=true`。
- **CSV 导出修复**：原 `fp8_per_image.csv` 生成代码为单元素列表字面量，`sid` 泄漏到外层循环导致仅导出最后 1 行；新增 `write_fp8_per_image_csv()`（遍历 `fp8_cards`/`fp8_ids`）与 `--fp8-csv-only`，从既有 `fp8_analysis.json` 重生成并校验：`fp8_per_image.csv` 8 行（表头+8），8/8 `sample_id` 与 `fp8_analysis.json` 一致，`final_verdict/final_local/C_verdict_local` 逐行一致。
- **回归测试**：新增 `tests/test_final_validation_budget_14154.py` 11 项，更新 `tests/test_last_check_dedup.py`（3 项）与 `tests/test_shared_first_look_last_check.py`（1 项）。覆盖：正常裁决不额外消耗轮次；有剩余预算冲突走现有轮且合并其他结案/ certainty 反馈；最后一轮冲突走一次 extra final-only；强制结案（phased budget=1）冲突走 extra；LAST CHECK 关闭仍校验；LAST CHECK 去重后仍重复校验；extra 后仍冲突保留双向输出/失败原因/synthesis 跳过；extra 输出工具调用不增加 expert calls；降级审计（仅消除冲突 vs 有局部证据理由）；phase 轮次核算与 extra turn record。全量 pytest：`2002 passed, 6 skipped, 2 warnings in 98.56s`。
- **三图真实运行**：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_three_14154.py`，2026-12-19T20:25:27→20:31:59 CST（3/3，0 failures，exit 0，prompt mismatch 0，artifact mismatch 0）；GPU `NVIDIA vGPU-32GB, 32760 MiB, 32358 MiB, 1 MiB`，cgroup limit 96636764160，torch 2.5.1+cu124，Qwen3-VL-8B-Instruct Base `0c351dd0` BF16/greedy/non-thinking；配置与 §14.152 相同（turn_budget 9/expert limit 5/max_new_tokens 2048/LAST CHECK/candidate exclusion/分离阶段/独立 synthesis）。样本顺序 sub13、sub18、eb016，manifest 复用 §14.152 原样本对象。
- **三图对照（旧 §14.152 C → 新 §14.154，详细全文见 `sft_data/deep_dual_investigation_14154_20261219/analysis/report.md`）**：

| sample_id | 旧 verdict/local, turns, experts, validation, synthesis | 新 verdict/local, turns, experts, validation, synthesis | 标签/证据/bbox 变化 | 新旧耗时/tokens |
|---|---|---|---|---|
| `columbia__canong3_kodakdcs330_sub_13__edited` | `Uncertain/Tampered`，9，3（trufor,pim,probe），`failed`（turn9 budget_exhausted），`skipped_invalid_verdict` | `Fake/Tampered`，5，2（trufor,pim），`pass_after_correction`（T4 correcting→T5 pass），`completed` | 标签由 Uncertain→Fake，局部仍 Tampered；共享 TruFor/PIM 证据顺序/指标一致；原 bbox `[0,330,873,996]` 与两 evidence_id 保留；不再触发 LAST CHECK 返回补 probe | 227.9→132.5s；219704/3595→105526/1853 |
| `columbia__canong3_kodakdcs330_sub_18__edited` | `Fake/Tampered`，5，2，`pass`，`completed` | `Fake/Tampered`，5，2，`pass_after_correction`（T4→T5），`completed` | 标签不变；TruFor/PIM 整链证据/指标一致；bbox `[637,120,1000,1000]` 保留；旧 LAST CHECK coverage 反馈改为新一致性反馈（含 certainty 合并） | 107.3→107.8s；106187/1499→106559/1478 |
| `eb_gen_016_letter_style_real__edited` | `Fake/Tampered`，7，2，`pass_after_correction`（T6→T7），`completed` | `Fake/Tampered`，5，2，`pass_after_correction`（T4→T5），`completed` | 标签不变；整链证据/指标一致；bbox `[360,455,578,672]` 保留；旧版局部候选复核+结论字段检查+最终校验三次反馈（T5/T6/T7）合并为 T4 一次 1681 chars 反馈（冲突+strong_candidate=false 局部复核+certainty）→T5 修正 | 216.9→143.9s；170804/3281→112913/2155 |

  - **sub13 细节**：T4 正式裁决 `Uncertain/Tampered`（`certainty` 字段也需修正）收到合并反馈（1000 chars，四要点+certainty），T5 明确写入“保留原有局部 Tampered 判断与定位，不因标签一致性要求降级局部标签”，输出 `Fake/Tampered`，certainty Medium；`synthesis completed`，报告明确“局部编辑证据足以支持总体为假；未调用 PROBE 不否定局部”。旧版 LAST CHECK 返回调查补 probe（T6）、两次 finish、四次 formal verdict、T9 预算耗尽失败全部消失；expert calls 3→2、turns 9→5、耗时 227.9→132.5s。
  - **sub18 细节**：T4 `Uncertain/Tampered` 收到一致性+certainty 合并反馈，T5 输出 `Fake/Tampered`、certainty High，保留两 evidence_id 与 bbox；validation 状态由 `pass` 变 `pass_after_correction`（同一规则改由一致性检查优先处理，T5 前不再走普通 LAST CHECK coverage 反馈），synthesis completed。
  - **eb016 细节**：T4 `Uncertain/Tampered` 收到一致性+`local_closing`（引用候选 strong_candidate 均 false 需说明依据）+certainty 合并反馈（1681 chars），T5 同时完成总体 Fake 与局部非强候选说明（保留 Tampered 与 bbox），`pass_after_correction`，synthesis completed；turns 7→5、耗时 216.9→143.9s。
  - 三图均在常规预算余量内完成纠正（`extra_final_only.used=false`，`normal_model_turns=total_model_turns=5`，`extra_final_validation_turns=0`）；最后一轮/强制结案的 extra final-only 路径由回归测试验证（含失败保留双向输出与 synthesis 跳过）。
- **交付与范围状态**：`sft_data/deep_dual_investigation_14154_20261219/`（`samples_3.json`、`run_summary.json`、`README.md`、`runs/three/{records.json/jsonl,traces(3),prompts,run_meta.json,run.log,prompt_comparison.json,failures.json}`、`analysis/{comparison.json,turn_comparison.csv,report.md}`）；脚本 `scripts/run_three_14154.py`、`scripts/compare_three_14154.py`、`scripts/make_readme_14154.py`、`scripts/analyze_offline_error_14153.py` 更新、`scripts/run_deep_phased_14146.py` 增加 `turn_accounting` 输出字段。本轮只做三图验证，未扩完整60/200/SFT，未合并 main，停止等待用户确认下一步。


## §14.155 深判调查结束语义与空间证据引用一致性修复（设计计划，2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

1. **边界与保留项**：基于 §14.154 最新代码与 §14.153 离线分析，仅统一深判调查结束/双目标语义并完善空间证据引用一致性；严格保留 §14.150 首调策略、§14.151 局部证据融合策略、§14.154 最终标签一致性检查/反馈合并/额外纠正预算/降级审计，保留模型自主选择专家、补测和结束调查权限；不改快判、专家模型/阈值/缓存、不开展200图/SFT、不合并 main。调查结束语义通过提示/证据状态改善主动补测，不增加强制双调用、固定顺序或未测量禁止 finish 的控制器规则；空间核对复用现有 structured_region_check/候选归属/LAST CHECK 与证据状态去重，不新增独立多轮流程，不修改模型标签或定位框。
2. **统一调查结束语义**：
   - 深判两个独立调查目标：总体目标（总体是否存在造假）、局部目标（是否存在局部内容编辑并在证据允许时定位）；结束前分别考虑两目标已有证据、未解决疑点及剩余专家能否提供可能改变判断/定位的新信息；一个目标解决不代表另一个自动解决，同一证据可同时支持两目标。
   - 证据关系：PROBE 高分支持总体 Fake 但不能回答局部编辑；PROBE 低分仅减弱整图 AI 生成嫌疑，不能排除真实拍摄后的局部编辑或否定已成立局部篡改；局部编辑可能肉眼不可见，画面自然/无明显痕迹不足以视为完成；TruFor 在具体内容区域高响应高可靠性充分证据可支持局部 Tampered 与总体 Fake，两目标均解决可直接结束无需补 PROBE/PIM；PIM 独立充分局部证据同样允许直接结束；TruFor/PIM 证据歧义且另一位局部专家可帮助解决具体疑点时由模型自主复核；局部专家未发现明确编辑但整图生成嫌疑未确认时考虑 PROBE 是否补充必要证据。保留原图具体局部疑点直接首调 TruFor/PIM 与自主选择调用顺序。
   - `finish_investigation` 复用现有协议简要说明两目标已有证据及仍未测/未解决目标为何剩余工具不能提供足以改变结论的新信息；明确区分已测量且有充分证据/已测量但证据有歧义/尚未测量/工具不可用或失败；不得把未调查局部写成未发现局部编辑，不得把总体 Fake 已成立作为忽略局部目标唯一依据。更新 investigation system prompt（重点替换 `_INVESTIGATION_RULE_1` 中“no requirement to measure both dimensions or call PIM”）、finish 结构/指引、调查状态提示、专家返回提示与 LAST CHECK 返回调查提示；保持 base deep/formal 已冻结提示与用户请求不变。
3. **空间证据引用一致性**：
   - 在现有证据包清晰区分 requested region（模型请求专家检查的区域）、detected candidate（专家实际高响应候选）、final suspicious region（模型最终认为编辑的区域，在 verdict suspicious_regions 输出）；复用候选 ID/bbox/own-other/请求区域统计，明确请求区低响应而专家在其他位置高响应时分别对应哪个区域；允许转向专家新发现区域但需说明原因。
   - 融合原则：每个局部判断引用与该区域实际对应的专家证据；多专家仅空间上支持同一内容/同一编辑事件才可相互印证；不同区域高响应不能直接叠加为同一区域强证据；单专家充分证据可独立成立；视觉异常与工具证据分开，不能把工具不支持的区域宣称为专家确认；允许结合完整对象/环境/边界/遮挡/光照/阴影/接触关系做合理语义区域扩展，最终框不要求与候选框一致、不以固定 IoU 直接否决，但模型需解释专家响应与最终区域的空间/内容关联。
   - 复用/完善 structured_region_check、`_same_region_citation_findings` 与 LAST CHECK：核对宣称区域高响应但该区实测低响应/引用高候选在他处、宣称双专家同区但实际引用不同位置不同内容候选、最终编辑区域与引用候选明显分离且无关联解释；将具体区域与测量事实合并进入现有复核反馈（含去重与 review permission/rewrite-only 兼容），让模型自行修正引用、重新解释、补测或重新裁决；允许合理语义扩展/歧义区域，不由控制器改标签/定位框。
4. **代表样本验证**：复用 §14.151 原16张并补充关键案例（9e37、62b、Firefly/Seedream 生成伪影、EditBench 081/026/016 original 水印、026/016 edited 真编辑与扩展、AutoSplice 44747/41587/67476/63067 edited、Columbia sub04/sub11/sub13/sub18 edited、0824、Midjourney303、典型首调 PROBE 后 finish 被 LAST CHECK 拉回补测样本等），重复去重；运行前列出实际清单与数量后直接执行。沿用 §14.152 模型/专家/阈值/图像/解码/缓存/FIRST LOOK/LAST CHECK 配置与 §14.154 预算机制，保存实际提示、records/traces。对照首调分布、首次 finish 前双目标考虑、probe-only finish 后 LAST CHECK 拉回、单局部专家充分时自主结束、跨区错误引用、局部检出/误报/弃权/定位、标签冲突/降级、格式/重复/预算异常。
5. **完整60回归**：代表样本运行正常、协议正确、空间核对符合预期且无明显系统性退化时，直接复用代表样本结果并补跑剩余样本，按原 sample_id 合并完整60（分批记录进度）；若运行错误/明显系统性退化/协议异常，先报告具体问题与进度并暂停等待确认，不自行改策略继续。对照 A=§14.141 main、B=§14.149、C=§14.152、D=§14.155，并单独对照 §14.154 已验证三图。
6. **评测指标与交付**：判定与定位（总体/局部正确率、BA、真图FP、总体弃权、编辑Tampered检出、未编辑FP、局部弃权、both、mask-bbox/pixel IoU、定位命中、五数据集分表，弃权计入分母并区分主动/校验失败/运行失败）；自主性（首调分布、首次finish前1/2/3调用、首次finish仅全局/仅局部/均测、首调PROBE后主动补局部比例、局部首调合理结束、首次正式裁决前主动补测样本/次数、LAST CHECK返回样本/次数/补测、主动/被动补测改对/改错/不变、PIM收益/低价值调用）；证据采纳与空间一致性（强TruFor/强PIM/双同区采纳、中低可靠性采纳/误报、请求区与检测区不一致、跨区错误引用/错误同区融合/合理扩展、空间核对触发/修正/最终结果、§14.153 8张FP逐图变化及新增误报/漏检）；工程稳定性成本（正常/额外纠正轮、标签冲突/纠正/降级审计、synthesis完成率、三专家调用/均值、token、端到端耗时，调查/正式裁决/synthesis分段成本，历史缺失标N/A）。保存代码、测试、实际提示、records、traces、逐图对照、关键错例与汇总报告到 `sft_data/deep_dual_investigation_14155_20261219/`；更新 plan.md §14.155、KNOWN_ISSUES.md（保留原编号并重整完整清单）、claude_operation_log.md；最终回答七个问题；提交并推送当前分支，完成60图对照后停止等待复核，不 SFT/200图/合 main。

### §14.155 实施与结果（2026-12-19→2026-12-20，分支 `codex/deep-investigation-state`，未合 main）

- **实现与提示口径**：`mllm/message_builder.py` 重写 `INVESTIGATION_PHASE_HEADER/_INVESTIGATION_STRUCTURE_B/_INVESTIGATION_RULE_1/_INVESTIGATION_RULE_5 开场插入/_INVESTIGATION_FINISH_GUIDANCE/_INVESTIGATION_RULE_11/_INVESTIGATION_EVIDENCE_CONTEXT/LAST_CHECK_RETURN_TEMPLATE`，删除 `no requirement to measure both dimensions` 冲突句，统一双调查目标、PROBE/TruFor/PIM 证据关系、四状态（已测充分/已测歧义/未测/不可用或失败）、不把未测局部写成未发现局部编辑、不以总体 Fake 忽略局部目标；保留旧兼容短语与模型自主首调/结束权限，不加强制双调用/固定顺序/未测禁止 finish 控制器规则。`state_machine/investigation_state.py`、`state_machine/evidence_tokenizer.py`、`state_machine/controller.py` 同步 deep 状态提示、局部证据区三类区域角色（requested region/detected candidate/final suspicious region）、融合原则、视觉与工具区分及合理完整对象语义扩展说明；fast 快判字段/提示不变。
- **提示/产物 hash**：investigation system prompt len 55988 / `f97df71b6efa5d2d`（§14.152 `59b81f8413427d85`），LAST_CHECK_RETURN_TEMPLATE len 450 / `38c3cab14ecafb5b`，finish_investigation_structure `c89d4ee97b3e1289`，finish_investigation_guidance `305e15c9098df384`；base deep `eb2ffa1a5ff4169e`、formal `e8a1db02d24f8b73`、phase_switch formal `a6eaafc2484b7648`、verdict schema `57f93864bcf8f928`、deep user request before/after `0b467349a8676bec`/`1beb437b0d5975e9` 不变。D 60/60 records prompt/artifact mismatch 0。
- **空间引用一致性实现**：`controller.py` 增加 bbox 归一化面积/关系、语义扩展锚点（候选至少50%被最终区域覆盖且最终区域面积≥候选0.9倍，不固定 IoU）、锚点证据归属、requested_region 实测（`region_roles`、PIM requested/region_summary/token request bbox）与 `_spatial_facts_text`；扩展 `_structured_region_citation_findings` 输出 `bbox_candidate_mismatch/low_response_in_claimed_region/requested_region_measurements/cited_candidate_locations/semantic_expansion_anchors/spatial_relation` 及双专家不同区 `different_region_cited_as_same_region_support`；`_structured_region_correction` 更新三类区域/融合/扩展说明；新增 `spatial_citation` LAST CHECK 复核入口（复用证据状态去重与 review permission，不新增独立多轮、不改标签或定位框），并与 §14.154 冲突合并/extra final-only 机制并存。`tests/test_investigation_spatial_14155.py` 新增 10 项回归，更新 `test_deep_evidence_adoption_14151.py`/`test_deep_dual_investigation_14147.py`/`test_deep_dual_investigation_14150.py` hash/len/旧短语；最终全量 pytest `2012 passed, 6 skipped, 2 warnings in 100.30s`。代码/测试/runner 提交 `1d62e3d8`，分析脚本见交付提交。
- **运行与门禁**：`scripts/run_dual_155.py --stage manifest` 生成代表32（§14.151 原16+补充关键案例16，去重后32）与剩余28（batch1/2 各14），`scripts/run_dual_155.py --stage representative` 2026-12-19T21:03:24→22:58:43 CST（32/32、0 failures、artifacts 0 mismatch、rc=0）；代表32门禁：validation_failed=0、synthesis 32/32、protocol_violations=0、无预算耗尽/强制结案；对比 C 总体25=25、局部13→14、both12→14、未编辑局部FP8→5、真图FP2→1，但编辑Tampered 11→9（全为局部 Uncertain）、IoU .5349/.4516→.4822/.4010、LAST CHECK 返回15→18、空间触发7/修正4/未解决2，无系统性崩溃或协议异常，按授权继续。`--stage remaining` batch1 2026-12-19T23:01:46→2026-12-20T00:03:52（14/14、0 failures、3726.64s、rc0）→batch2 00:03:53→00:54:27（14/14、0 failures、3034.07s、rc0）；合并原60样本 60/60、0 failures、prompt/artifact mismatch 0、traces 60。
- **完整60判定与定位（A/B/C/D）**：总体正确 53/48/50/48（83.3/80.0/83.3/80.0%，BA .868/.7847/.8125/.7778），真图FP 2/3/3/2，总体弃权 4/7/6/10；局部正确 42/33/38/30（70/55/63.3/50%，BA .6905/.5675/.6428/.5159），编辑Tampered检出/漏检/弃权 12/5/1、11/4/3、12/2/4、10/1/7，未编辑局部FP 3/6/8/6，局部弃权 10/17/12/23；both 40/31/35/30；mask-bbox IoU .4578/.4074/.4776/.4379，mask-pixel .4079/.3554/.4109/.3699，定位命中 12/10/11/9；弃权按主动/校验/运行失败拆分：D 总体10全为主动（校验0/运行失败0）、局部23全为主动（0/0），C 总体6（主动5校验1）、局部12（主动12），A/B 历史字段不足标 N/A。五数据集 D vs C：AutoSplice 总体9=9/局部8→7/FP0=0；Columbia 10→11/11=11/FP0=0；EditBench 12→10/5→3/FP3→2；GenImage 8=8/5→4/FP3→2；MNW 11→10/9→5/FP2=2。关键转对 0824 Real/Not tampered、sub13 Fake/Tampered、67476 Fake/Tampered、eb081 original Fake/Not tampered、eb024 original Fake/Not tampered；转误/退化 ADM161 与 Google Imagen4 新增局部FP、63067/026edited/016edited/045edited 等编辑图局部转 Uncertain/Not tampered，以及 0857/0808/GLIDE/Firefly150f/Seedream6f2/67476auth/eb045orig/eb110orig 等未编辑正确转 Uncertain。
- **自主性与停止语义**：D 首调 probe/trufor/pim=40/20/0（C 42/15/3；A55/5/0、B59/1/0），具体局部疑点局部首调率 .90（C .7727）、明确局部疑点1.0；首次finish前调用1/2/3+=33/17/10（C36/15/9），仅整体/仅局部/两者 32/16/12（C34/14/12）；首位裁前局部已测28（C26/B41）、两维12（C12/B40）、首裁前≥2次调用27（C24）；主动补测27样本/37次（C24/33），PROBE首调后主动补局部率 .20（C .1905），局部首调单专家直接结束1（C2）。首次finish文本：双目标60/60、充分58（C11）、歧义27（C2）、未测48（C33）、不可用/失败8（C0）、未测局部写成未发现局部编辑0（C5）。LAST CHECK 返回40样本/48次（C39/50），LC后补测38样本/58次（C37/61），仅PROBE首finish32/60（C34）全部被LC拉回（100%），LC后旧finish理由重复/仍称局部未测2样本（Firefly 20aff、63067 edited；另有6f2 Seedream reason identical）。被动补测改判 D：总体 improved2/unchanged36、局部 improved3/worsened1/unchanged33/changed_noncorrect1；主动补测无补测前正式标签，按最终结果记录（27样本最终总体16/局部10/both10正确），不捏造反事实。
- **证据采纳、空间与FP**：D 强TruFor采纳8/17=47.1%（C11/17=64.7%，A52.9/B47.1），双专家同区采纳10/19=52.6%（C13/20=65.0%，B47.4/A0），强PIM采纳5/9=55.6%（C7/7=100%，B4/7=57.1%），强候选总采纳9/21=42.9%（C14/20=70%）；非强候选采纳 D6/171=3.5%（C4/173=2.3%），D未编辑FP非强采纳3候选（ADM161/9e37/Google Imagen4），无强TruFor采纳的Tampered8、未编辑局部FP5；PIM调用率46/60=76.7%同C，PIM首调0（C3），强TruFor之后仍调用PIM14样本，PIM新候选事件60采纳8（C64/10），定位改善1未采纳0（C1/1）。空间核对：触发8/60样本、10条检查，corrected4（9e37、67476edited、026edited、016original），最终未解决2（dfe5 text_structured_same_region_conflict、026original different_region_cited_as_same_region_support），最终区域与引用候选分离0，requested_low_response7，合理语义扩展保留1（026original），region classes matched24+semantic_expansion1；误引用审计0样本（C3）。FP8逐图：8张C局部FP→D 6张（解决4：eb081 original、62b、SD15、Firefly 20aff；新增2：ADM161、Google Imagen4；遗留4：026orig/016orig/9e37/dfe5）；C编辑严格漏检2→D1（解决columbia15edited，D新严格漏检0；C编辑弃权4→D7，弃权→Tampered 67476，Tampered→弃权63067/026edited/016edited/columbia15edited）。
- **工程/成本/校验**：D validation状态 pass56/pass_after_correction4/validation_failed0；标签冲突0，extra final-only使用0，local_downgrade0；synthesis完成60/60（C59/60）；format_retries 21（13样本；C6/3样本，B19，A9）、truncated18（10样本；C4，B19，A9）、protocol_violations 2（eb70b946，C1）、重复跳过5（C2）、无预算耗尽/强制结案；专家调用均值2.58（A2.05/B2.90/C2.57）、模型轮次均值7.08（A4.87/B6.83/C7.03）、端到端均值226.99s（A117.01/C178.64/B209.21）、调查+裁决+复核均值214.30s、synthesis12.58s；输入token总数 A4.87M/B8.62M/C9.02M/D10.35M、输出 A123k/B210k/C159k/D207k；D分阶段token调查5,956,209/125,132、正式裁决3,097,497/57,366、复核1,298,782/24,353、extra0、synthesis581,671/14,239；A无phase_model_stats标N/A，synthesis四组均统计；正式/复核各自elapsed仍无记录标N/A（investigation_elapsed_s为synthesis前合并耗时）。
- **三图§14.154对照**：sub13 edited §14.154 Fake/Tampered/5轮/2专家/pass_after_correction → D Fake/Tampered/4轮/2专家/pass；sub18 edited 两版均 Fake/Tampered/2专家/pass（§14.154 5轮→D 4轮，synthesis完成，bbox保留）；eb016 edited §14.154 Fake/Tampered/5轮/2专家/pass_after_correction → D Uncertain/Uncertain/8轮/3专家/pass（新增局部歧义与probe复核，出现退化）。详细见 `sft_data/deep_dual_investigation_14155_20261219/analysis/three_image_154_vs_155.json` 与 report §6。
- **关键案例与七问结论**：9e37 仍 Fake/Tampered FP，但空间复核后引用由错位 TruFor 改为 PIM c4 实际候选（修正通过）；62b C Fake/Tampered→D Uncertain/Uncertain（局部FP转为弃权，probe-only首finish被LC拉回补trufor/pim）；Firefly 20aff 局部FP转Uncertain且LC后finish理由重复；eb081 original 水印FP转正确 Not tampered；eb026 edited 空间反馈后由 Fake/Tampered 降为 Fake/Uncertain（bbox/同区反馈与弱证据交互）；eb016 edited Fake/Tampered→Uncertain/Uncertain（中等可靠性双同区被模型判歧义）；sub13 由 C Uncertain/Tampered→D Fake/Tampered（强同区直接支持两目标）；67476 由 C Uncertain→D Fake/Tampered（空间修正）；63067 edited PIM-only强候选因LC后旧finish理由重复未采纳而丢检；ADM161/Google Imagen4新增局部FP；0857/0808等未编辑正确转弃权。七问回答见 report §7：Q1 主动补测行为未真正增加（文本语义改善），Q2 LAST CHECK依赖未降（40样本返回、probe-only首finish32例100%拉回），Q3 局部首调保留/PIM首调丢失且§14.151强证据采纳收益未保留，Q4 空间引用局部改善（触发8/修正4/分离0/合理扩展1）但2例未解决并有编辑图降级风险，Q5 D 相比C总体-2/局部-8/both-5/FP-2/弃权大增/IoU下降/成本+27%、相比main更远，Q6 I-02/CSV/提示文本/空间入口/validation/synthesis闭环已解决但行为停止/采纳/校准/格式稳定性仍适合SFT，Q7 当前D不适合作为下一阶段SFT唯一候选基线，检测稳定性参照继续用A，先修弃权/采纳/停止与工程重试后再评估。
- **交付与范围**：新增 `scripts/analyze_deep_dual_155.py`、`scripts/analyze_deep_dual_155_report.py`、`scripts/gate_representative_155.py`；结果 `sft_data/deep_dual_investigation_14155_20261219/` 保存 manifest、representative/batch1/batch2 原始 records/traces/prompts/run_summary、combined_60、analysis（report/README/summary/per_image/spatial/finish/fp8/key_cases/three_image/provenance/representative_gate）与 README；`KNOWN_ISSUES.md` §AH、`claude_operation_log.md` 同步；未改快判/专家模型/阈值/缓存/200图/SFT/未合 main。2026-12-20 完成60图对照后停止，等待用户复核决定是否修复或开展SFT。

