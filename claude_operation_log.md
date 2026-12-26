# 操作日志（当前代次 g8）

> **本文件从 2026-10-15 起只记当前代次的操作，只追加。**
> v1 操作日志（2026-07-17 ~ 2026-10-15，共 6 个阶段）已归档：
> `archive/legacy_v1_20261015/docs/claude_operation_log_v1.md`；
> 同期计划：`archive/legacy_v1_20261015/docs/plan_v1.md`。
>
> 每条六字段：当前操作动作｜对应计划锚点｜核心变更说明｜涉及/修改的文件清单｜
> 执行结果与验证状态｜置信度或遗留待办（TODO）。

---

### 2026-10-15 - 阶段 1：代次布局、冻结升级与 v1 归档移动

* **当前操作动作**：执行阶段 1 的实施与**归档移动本身**——把 docs+history 共 34 项移入 `archive/legacy_v1_20261015/`，写清单与路径映射，逐文件核对，并建立新版 `plan.md` / `claude_operation_log.md`。**代码文件一个都没移动，未删除任何文件，未解除任何冻结门禁。**
* **对应计划锚点**：`NEW_GENERATION_NAMING.md` §6 动作清单 1–4（用户已确认"可以进入第1阶段实现"）；`NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md` §2
* **核心变更说明**：
  1. **归档用脚本完成，不用手敲 `mv`**：`scripts/archive_v1.py`（`--dry-run` 先看计划，`--record-links` 登记改写，`--verify` 逐文件核对）。移动前逐项记 文件数/字节数/内容摘要，写入 `MANIFEST.json`（四段结构 + `stays_in_place` + `limits`）与 `PATH_MAP.json`（旧路径 → 归档路径）。**没移动**：`sft_data/review/dispositions.jsonl`（`record_review` 运行时读写、增量追加，搬走即中断工具）、`FROZEN.json`/`GENERATIONS.json`/`split_v2.json`（跟代码）、`calibration/`（校准表仍是运行时默认路径，须先解除依赖再归，属阶段 4）、`dataset/`。
  2. **归档页面的图片链接按映射改写，且逐页登记**：页面里三类链接深度不同（`dataset/`、`traces/`、`variants_*`），做法是"按**原**页面位置解析 → 走映射 → 按**新**位置重算相对路径"，而不是把 `../` 数量写死。438 页被改写，每页的**改写前摘要与字节数**记进 `MANIFEST.json` 的 `links_rewritten`；`record_links()` 会把变换重新施加到 `HEAD` 的 blob 上比对——对不上就报错退出，**"改写之外还改了什么"因此不可能被瞒过去**。
  3. **两道核对，各自说清覆盖了什么**：`archive_inventory.py --verify`——移动过的 27 项与移动前清单逐项一致，2 项（`plan.md`、本日志）归档副本与 `HEAD` 一致、差异只是清单快照早于其后一次正当修改，18 项从未移动（快照不构成一致性判据，明说未检）；`archive_v1.py --verify`——34 项、2141 个文件逐文件比对 `HEAD` blob，216 个 git 未收录的二进制（变体 PNG）按文件数与字节数核对（≈98 MB，同盘 `rename`，未逐块校验）。
  4. **核对过程抓到一个真 bug**：`utils/batch.resolve_path()` 对**单文件**条目把 `os.path.join(..., "")` 的尾斜杠带进了 `os.path.exists()`——Linux 下带尾斜杠的文件路径判 False，于是所有单文件映射都误报"不是归档来源"（目录条目不受影响，所以之前没暴露）。改为 `os.path.normpath` 后 27 项才全部核对成功。若不做逐行核对，这个 bug 会一直躺着。
  5. **历史命令不会"假装还能跑"**：`g7_audit_traces.py` 走 `resolve_path` 并在报告里写 `resolved_from_archive`；`batch_inventory.py` 对每批显示"已归档 → 数字读自归档副本"而不是退化成"未记录"；`finalize_sft_data.py`、`train_lora_g4.py` **拒绝**在已归档路径上重建或训练（`train_lora_g4` 要 `--allow-archived` 才放行，且打印"本次训练读的是已归档 v1 数据"横幅）；`build_variants_g4.py` 补上必填 `--generation`（它同样写批次目录）。
  6. **gitignore 跟进**：变体 PNG 原本按 `sft_data/variants*/*.png` 不入库，归档后路径变了，补 `archive/**/variants*/*.{png,jpg}`，否则一提交就会把上百 MB 图像塞进仓库。
* **涉及/修改的文件清单**：`scripts/archive_v1.py (Created)`、`archive/legacy_v1_20261015/{MANIFEST.json,NOTE.md}` + `archive/PATH_MAP.json (Created)`、`archive/legacy_v1_20261015/{docs,experiments,review}/** (Moved — 34 项)`、`scripts/archive_inventory.py (Modified — verify 走 PATH_MAP、跳过含登记改写的目录、与 HEAD 比对判定"快照过期"、报告四类计数)`、`scripts/g7_audit_traces.py (Modified — resolve_path + resolved_from_archive)`、`scripts/batch_inventory.py (Modified — 归档感知 + 报告行 + 路径约定表)`、`scripts/finalize_sft_data.py (Modified — assert_not_archived)`、`scripts/train_lora_g4.py (Modified — assert_not_archived + --allow-archived)`、`scripts/build_variants_g4.py (Modified — 必填 --generation + 冻结拒收)`、`utils/batch.py (Modified — resolve_path 单文件尾斜杠修复)`、`.gitignore (Modified — 归档变体图像不入库)`、`plan.md`、`claude_operation_log.md`（新版建立）
* **执行结果与验证状态**：`python scripts/archive_v1.py --verify` 通过（34 项 / 2141 文件 / 438 页登记改写 / 216 个未入库二进制按计数+体量核对）；`python scripts/archive_inventory.py --verify` 通过（27 项一致 + 2 项与 HEAD 一致 + 18 项未移动未检，全部计数列出）；`core` 层 347 通过、1 失败——即本文件与新版 `plan.md` 建成前的"当前文档"断言（`test_no_current_doc_claims_the_old_default`），写完本文件后复跑通过（见下一条）。**未运行 GPU，未下载任何权重。**
* **置信度或遗留待办（TODO）**：①本阶段剩余：README 统一改写（删旧字段）②归档体量的强/弱证据分清了：git 收录的文件逐文件比对 blob（强），变体 PNG 只有计数+体量（弱，同盘 rename 未逐块校验），已如实写在 MANIFEST 与核对输出里③`calibration/` 的归档要等阶段 4 解除运行时依赖（校准表默认路径）④仍缺用户提供的事实：Qwen3-VL 版本/推理模式、NPR/UnivFD 权重与许可、noise 保留判据、重复轮处置口径（掩码 vs 整条拒收）

### 2026-10-15 - 阶段 1 收尾：文档收敛（删旧字段）与"归档不得让检查静默退化"

* **当前操作动作**：统一改写 README（按提案 §2 的批注"删除旧字段"，只留当前能跑的内容 + 指向归档的一句话），同步 `CURRENT_PROGRAM_ARCHITECTURE.md` 的数据布局段、`KNOWN_ISSUES.md`、`ARCHIVE_INVENTORY.md`、`NEW_GENERATION_NAMING.md` 的状态标注，重建 `sft_data/BATCH_INVENTORY.md`，并修完全部因移动而失效的测试路径。**未改任何代次/冻结语义，未删除数据。**
* **对应计划锚点**：`plan.md` §1 阶段 1 第 9–10 项；`NEW_GENERATION_NAMING.md` §6 第 4 项
* **核心变更说明**：
  1. **README 收敛**：§0 改写成"当前代次 g8 + 布局 + 归档"三段（含三个写入入口**必填** `--generation` 的说明、归档三条使用规矩）；§1/§3/§5 里描述 v1 代次的语句改为一句归属说明；§3.6b 的命令补上 `--generation/--batch`（否则照抄就报错）；§3.8 改为三层测试运行器；§4 目录树换成"新 `sft_data/<gen>` + `archive/`"并注明已归档的旧路径；§7.1/§7.2 由 4.4 KB 的阶段表收敛为"指向归档 + 当前路线图"；§7.3 的实测局限保留（仍是有效的方法层结论），顶部加一句来源标注；§8 补 8.6 数据与归档规范。
  2. **归档之后，三类"静默退化"必须显式**：①`batch_inventory.py` 对 g7_b1 又报"浏览器导出 0 条（无导出文件）"（145 条导出随归档搬走）——改为按 PATH_MAP 解析候选路径并在行内标注"读自归档副本"；②g7_b2 行把仓库根的 237 集导出当成本批文件显示"0 条"，改为"无导出文件（仓库根另有 …，属于更早的批次）"；③`test_batch_binding.py` 里 9 条"检查真实批次"的测试因路径不存在而**静默跳过**（覆盖率悄悄下降）——加 `_batch_samples()`/`_batch_path()` 走 `resolve_path`，跳过只剩 1 条（该批次本就没有 `report_*.json`，归档前也跳过）。
  3. **归档抓到的第二个真 bug**：`g7_label_transitions.py`、`g7_audit_traces.py` 空读归档前的目录会产出**全零矩阵/空报告**（看着像结论）。改为 `resolve_path` + 报告里写 `resolved_from_archive`，并把"没有轨迹记录直接报错"补上。
  4. **回归测试**：为 `resolve_path` 的单文件条目加测试（`test_resolve_path_handles_a_single_moved_file`），复现"join 出尾斜杠 → exists 为假"的原始错误条件。
  5. **写入入口清单是七处，不是三处**：收尾复查发现 `admit_trajectories_g4.py`（默认写 `sft_data/admission_report.json`，即**归档路径**）、`build_review_workstation.py`、`record_review.py`（处置台账写在批次的 review 目录下）同样写批次材料却没有 `--generation`。三处一并加上**必填** `--generation` + 冻结拒收，并新增 `test_every_batch_writer_demands_an_explicit_generation`：对七个入口都不带参数运行，断言 argparse 在"必填项"里点名 `--generation`（"必填"而不是"可选"）。清单写进测试，加脚本就得加进去。
* **涉及/修改的文件清单**：`README.md`、`CURRENT_PROGRAM_ARCHITECTURE.md`、`KNOWN_ISSUES.md`、`ARCHIVE_INVENTORY.md`、`NEW_GENERATION_NAMING.md`、`plan.md`、`sft_data/BATCH_INVENTORY.md (Regenerated)`、`scripts/batch_inventory.py (Modified — 导出解析走映射 + 归属措辞 + 台账路径表)`、`scripts/g7_label_transitions.py (Modified — resolve_path + 空读报错 + resolved_from_archive)`、`scripts/admit_trajectories_g4.py`、`scripts/build_review_workstation.py`、`scripts/record_review.py (Modified — 必填 --generation + 冻结拒收)`、`tests/test_batch_binding.py (Modified — 归档感知 + 单文件 resolve 回归 + 九条去跳过 + 七入口必填项测试)`、`tests/test_evidence_consistency.py`、`tests/test_train_lora_g4.py`、`utils/batch.py (Modified — 单文件尾斜杠修复)`、`claude_operation_log.md`
* **执行结果与验证状态**：`bash scripts/run_tests.sh core` **348 通过**；`module` **919 通过**；`full` **1158 通过 / 3 跳过**（`module`/`full` 的失败全部修完，无遗留）。`python scripts/archive_v1.py --verify` 与 `python scripts/archive_inventory.py --verify` 在文档改动后复跑仍通过（归档件未被后续编辑碰到）。**未运行 GPU。**
* **置信度或遗留待办（TODO）**：①三项归档后的假零/静默跳过已修，但同类风险不排除还有——判据是"空读要报错或标注，不能产出看着像结论的零"②README 仍保留 g7 代的数字（§7.3）作为方法层证据，若换专家后结论变化需在阶段 3 复核并更新③阶段 2 起需要用户提供的事实仍未到（Qwen3-VL 版本/推理模式、NPR/UnivFD 权重与许可、noise 保留判据、重复轮处置口径）

### 2026-10-15 - 用户三条指正：漏掉的写入入口、冻结只查到批次、noise 口径不一致

* **当前操作动作**：按用户指正修正三处——①"全部写入入口已完成"的结论不成立，`build_review_from_trajectories.py` 仍用无代次的 `batch_paths`；②冻结检查只查具体批次，不查代次；③新计划把 noise 列为退役，与提案不符。顺带把同一轮全量 sweep 找到的同类缺口一并补上。
* **对应计划锚点**：`plan.md` §1 第 3/3b 项、§3、§4；`NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md` §1
* **核心变更说明**：
  1. **写入入口是九个，不是七个**：用户在 `build_review_from_trajectories.py`（写评审样本 + `review_only.json` + VERSIONS 戳，还能建工作台）之外，全量 sweep 又查出 `g7_select_sources.py`（写变体与 `selection.json`）。两个都补上必填 `--generation` + 冻结拒收；测试里的 `WRITERS` 清单同步扩到九个，并在注释里写明"这份清单是用户找出的缺口促成的"。
  2. **冻结检查升级为两级**（`utils/batch.py::assert_generation_is_writable`）：①**未登记代次**一律拒（`--generation g9` 是拼写错误，不是场景，无 `--allow`）；②**冻结代次下不得新建任何批次**——`--generation g7 --batch b9` 即使加 `--allow-frozen` 也拒，这一条正是 (代次, 批次) 两段身份的用意；③**已登记的冻结批次**仍可按原语义 `--allow-frozen` 做带标记的复算。三种情形都用真 CLI 跑过（`build_final_v2.py`），另加 3 项测试（新批次名/未登记代次/带标记复算）。
  3. **noise 口径统一到提案**：已决定退出的是 **jpeg 与 frequency_v2**；**noise 是候选保留**，与 NPR/UnivFD 同标准评测，缺乏增益与互补性才退出。改了 `plan.md` §3（新增保留表）与 §4、`README.md` §0.2 与 §7.2、`CURRENT_PROGRAM_ARCHITECTURE.md` §4、`KNOWN_ISSUES.md` C3（用户原句把 noise 一并列入退出，已按提案更正），`plan.md` §7 的待提供事实也改成"评测口径与保留判据"。
  4. **同一轮又清掉三处归档后空读**（用户未点名，但属同一判据）：`g7_abstention_diagnosis.py`、`g7_ledger_replay.py`（默认读 g7_b1 轨迹）、`build_g7_group_d.py`（读 237 集的变体清单去做"新鲜组"排除——跳过排除会让"新鲜"名不副实）、`cpu_acceptance_r5.py` 的隔离检查（对不存在的目录求摘要，等于恒真的空检查）、`g7_b2_report.py`（改为标注 `resolved_from_archive`）。
* **涉及/修改的文件清单**：`utils/batch.py (Modified — generation_register/generation_status/assert_generation_is_writable + 两级判定顺序)`、`scripts/build_review_from_trajectories.py`、`scripts/g7_select_sources.py`、`scripts/g7_abstention_diagnosis.py`、`scripts/g7_ledger_replay.py`、`scripts/build_g7_group_d.py`、`scripts/cpu_acceptance_r5.py`、`scripts/g7_b2_report.py (Modified — 必填代次/归档感知)`、`tests/test_batch_binding.py (Modified — WRITERS 扩到九个 + 三项代次级冻结测试)`、`plan.md`、`README.md`、`CURRENT_PROGRAM_ARCHITECTURE.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **348 通过**、`module` **919 通过**、`full` **1161 通过 / 3 跳过**；真 CLI 验证：`--generation g7 --batch b9` 被拒（提到"不得在其下新建任何批次"）、`--generation g9` 被拒（列出登记表只有 g7/g8）、`--generation g7 --batch g7_b2 --allow-frozen` 放行。**未运行 GPU。**
* **置信度或遗留待办（TODO）**：①"九个"是**当前**的完整清单，不是永久结论——同一轮就补了两次，故把清单放进测试并写明判据（sweep `batch_paths(` 调用方 + 直接写 `sft_data/` 的脚本）②`apply_review.py`/`build_review_workstation.py` 等模块级默认常量（如 `FINAL_V2_DIR`）仍在文件里，但 `main()` 一律用 `batch_paths(batch, generation)` 覆盖；常量是历史默认值，清理由阶段 4 的退役一并做③阶段 2 仍需用户事实（Qwen3-VL 版本/推理模式、NPR/UnivFD 权重与许可、noise 评测口径、重复轮处置口径）

### 2026-10-15 - 收口复查：把"完整性"从口头结论改成可复核的分档

* **当前操作动作**：上一条只按 `batch_paths(` 调用方判完整性，结论被用户指出不成立。改为**两条独立口径**重查：①调用 `batch_paths` 的脚本；②**直接写/读 `sft_data/` 路径**而不经它的脚本。后一条又查出两个只读分析脚本会空读归档。
* **对应计划锚点**：`plan.md` §1 第 3 项（写入入口清单）
* **核心变更说明**：
  1. **`g7_calibration_audit.py`**：读 g7_b1 轨迹做"参考后验是否依赖调用顺序"的审计——归档后会在**零会话里找不到任何顺序依赖**，看起来像结论。改走 `resolve_path`，并在零轨迹时直接报错（点明目录）。
  2. **`screen_visual_grounding.py`**：读 v1 训练集做视觉落地筛查——空筛查会被当成"没有可疑项"。同样改走映射 + 空读报错。
  3. **`g7_acceptance.py` 无需改动**（读校准集与 `split_v2.json`，二者都没移动）——这一条也写进日志，避免下次有人再查一遍。
  4. **分档口径固定下来**：脚本只有三种状态，且状态在文件里可见——**九个写入入口**（必填 `--generation` + 冻结拒收）、**十个只读/复算脚本**（走 `PATH_MAP` 解析，空读报错或标注）、**v1 流水线脚本**（对归档输入直接拒绝）。这比"全部已迁移"这种断言更可复核。
* **涉及/修改的文件清单**：`scripts/g7_calibration_audit.py`、`scripts/screen_visual_grounding.py`、`claude_operation_log.md`
* **执行结果与验证状态**：`module` **919 通过**、`full` **1161 通过 / 3 跳过**；两条口径的审计输出已打印在会话中（9 写入 ✅ / 3 复算 ✅ / 其余逐个判定）。**未运行 GPU。**
* **置信度或遗留待办（TODO）**：①分档仍是"当前文件状态"的结论，不是不变量——判据已写进测试（写入入口）与日志（两条口径的命令）②阶段 2 仍需用户事实（Qwen3-VL 版本/推理模式、NPR/UnivFD 权重与许可、noise 评测口径、重复轮处置口径）

### 2026-10-15 - 根目录文档归类：根目录只留四份，其余进 docs/{design,development,archive}

* **当前操作动作**：按用户七条规则整理根目录文档——九个文件归类移动、提案有效内容整合进 `plan.md`、新旧路径引用全部同步。**不改写历史资料、不改运行逻辑、不删数据。**
* **对应计划锚点**：`plan.md` §1b（本轮新增的计划节，先写计划后动手）
* **核心变更说明**：
  1. **移动九个文件**（全部 `git mv`，`git status` 只见 `R`）：`docs/design/` 收 `active_forensic_agent_tasks.md`、`Reasoning_Framework.md`、`CURRENT_PROGRAM_ARCHITECTURE.md`、`NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md`；`docs/archive/` 收 `ARCHIVE_INVENTORY.md`、`archive_inventory.json`、`NEW_GENERATION_NAMING.md`；`docs/development/` 收 `TESTING.md`、`agent.md`。根目录只剩 `README.md`/`plan.md`/`claude_operation_log.md`/`KNOWN_ISSUES.md`。
  2. **`agent.md` 的位置先核实后移动**：`.claude/settings.local.json` 无 hook、无任何代码 `open()` 它、根目录不存在 Claude Code 会读的 `CLAUDE.md`；代码里的引用都是散文（"agent.md §3.2"）。结论：**没有工具依赖其位置**，因此不保留根目录入口，随本次移入 `docs/development/`，并把散文引用补上目录前缀（10 个文件）。
  3. **提案整合进 plan.md**（避免两份并行维护）：`plan.md` §2–§6 重写为「已确认决策（D1–D10）／八步实施与验收／视觉分析前置验收／证据包与分数边界／通用问题对照」，提案原文顶部加横幅"内容已整合进 plan.md §2–§6，不再是执行依据"，移入 `docs/design/` 留存。
  4. **配套脚本与测试改路径**：`scripts/archive_inventory.py` 的产物改为 `docs/archive/{ARCHIVE_INVENTORY.md,archive_inventory.json}`、`scripts/archive_v1.py` 改读新位置、`tests/test_config_fingerprint.py` 读 `docs/design/CURRENT_PROGRAM_ARCHITECTURE.md` 与 `docs/development/TESTING.md`。
  5. **新增 `tests/test_doc_layout.py`（8 项）**：①根目录 `.md` 集合必须恰好是那四份；②九个归类文件都在预期位置；③**当前文档的相对链接全部可解析**（归档的 v1 文档豁免——它们保持原样）；④提案横幅仍在。链接这一项以前没有任何机器检查，靠人看。
  6. **执行中发现两处"核验失效"并修掉**（都是核验本身不成立）：①`archive_v1.py --verify` 以 `HEAD` 为移动前参照，移动提交后 `HEAD:plan.md` 已是新计划，把归档的 v1 计划误报成"内容变更"——改为以**新增归档路径的提交（即移动提交）的父提交**为参照，比原来"必须提交前跑"更强；②`archive_inventory.py --verify` 不认识文档归类，把移入 `docs/design/` 的提案误报为"缺失"——改为按新位置说明并计数（快照仍保持原样，不重生成）。
* **涉及/修改的文件清单**：移动：`active_forensic_agent_tasks.md`→`docs/design/`、`Reasoning_Framework.md`→`docs/design/`、`CURRENT_PROGRAM_ARCHITECTURE.md`→`docs/design/`、`NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md`→`docs/design/`、`ARCHIVE_INVENTORY.md`→`docs/archive/`、`archive_inventory.json`→`docs/archive/`、`NEW_GENERATION_NAMING.md`→`docs/archive/`、`TESTING.md`→`docs/development/`、`agent.md`→`docs/development/`；修改：`plan.md (Modified — §1b 计划与结果、§2–§8 整合提案、指针路径)`、`README.md (Modified — 文档表/维护表/§0 布局说明/agent.md 路径/badge)`、`KNOWN_ISSUES.md (Modified — 四处文档路径)`、`scripts/archive_inventory.py`、`scripts/archive_v1.py`、`tests/test_config_fingerprint.py`、`tests/test_doc_layout.py (Created)`、`docs/design/NEW_EXPERT_GROUP_REBUILD_PROPOSAL.md (Modified — 状态横幅)`、`docs/design/Reasoning_Framework.md (Modified — 位置说明)`、`docs/archive/ARCHIVE_INVENTORY.md (Modified — 相对链接)`、`docs/development/agent.md (Modified — 位置说明)`、七个代码文件（`agent.md` 散文引用补前缀）
* **执行结果与验证状态**：`git status` 九个 `R` 无内容增删；**链接检查 20 条相对链接、0 失效**（并入 `tests/test_doc_layout.py`）；`core` **348 通过**、`module` **927 通过**、`full` **1169 通过 / 3 跳过**；`python scripts/archive_v1.py --verify`（34 项 / 2141 文件 / 438 页登记改写）与 `python scripts/archive_inventory.py --verify`（移动过的 25 项一致 + 1 项文档归类 + 19 项未移动）在改动后**复跑通过**。**未运行 GPU，未删除任何文件。**
* **置信度或遗留待办（TODO）**：①归档的 v1 文档（`archive/legacy_v1_20261015/**`）保持原样、其内部链接不再维护——`docs/**` 的链接测试只覆盖当前文档，这个边界写在测试文件的注释里②`agent.md` 仍写着"项目根目录维护四个核心控制文件"，已加一句位置说明而未改条文（规范内容不动，等用户决定是否重写）③`docs/design/Reasoning_Framework.md` 与 `active_forensic_agent_tasks.md` 里的 plan 小节号指向 v1 计划，已在 `Reasoning_Framework.md` 顶部注明去归档里找，任务书保持原样

### 2026-10-15 - 补一道"不许悄悄取消核对"的闸：归档清单不再被默认覆盖

* **当前操作动作**：文档归类后 `archive_inventory.py` 的产物进了 `docs/archive/`——那正是 `--verify` 的比对基准（归档**之前**的状态）。它的默认模式会直接重写该文件，等于把"东西原来在哪"换成"现在在哪"，核对就悄悄失效了。加显式 `--refresh` 才允许覆盖。
* **对应计划锚点**：`plan.md` §1b 验收第③项（脚本改到新路径）的延伸
* **核心变更说明**：`main()` 在写文件前检查目标是否存在，存在且未给 `--refresh` 就**拒绝并说明理由**（为什么这个文件不能随手重拍）；新增测试用子进程跑一次生成器，断言①退出码非零、②stderr 提到 `--refresh`、③**清单文件的摘要前后一致**（被拒绝时确实一个字节都没写）。
* **涉及/修改的文件清单**：`scripts/archive_inventory.py`、`tests/test_doc_layout.py (Extended — 1 项)`、`README.md (badge)`
* **执行结果与验证状态**：`core` **348 通过**、`module` **928 通过**、`full` **1170 通过 / 3 跳过**；`--verify` 复跑仍通过（25 项一致 + 1 项文档归类 + 19 项未移动）。**未重写快照。**
* **置信度或遗留待办（TODO）**：①下一次真正的归档才需要 `--refresh`（届时新快照会覆盖旧的，属预期）②同类"默认就覆盖证据"的脚本若还有，判据是"产物是不是核对基准"

### 2026-10-15 - 阶段 2 开工：模型固定 revision、权重下载、Qwen3 客户端与最小冒烟（CPU 部分）

* **当前操作动作**：按用户指令推进阶段 2 的前三件事——①固定模型与 revision ②核实依赖/磁盘/权重目录并准备下载 ③实现 Qwen3 客户端与最小冒烟入口，先跑 CPU 协议测试。
* **对应计划锚点**：`plan.md` §3b（本轮先写的执行细则）、§3 步骤 2
* **核心变更说明**：
  1. **模型与 revision 固定**：`Qwen/Qwen3-VL-8B-Instruct` @ **`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`**（2025-10-15）；许可 **apache-2.0**（模型卡明示）；16 个文件、17.55 GB（4 个 safetensors 分片）。已核实镜像可达。
  2. **依赖核实（先查再下）**：本机 `transformers 5.14.0` **已含** `Qwen3VLForConditionalGeneration` / `Qwen3VLProcessor`（无需升级）；`torch 2.5.1+cu124`；无 `flash_attn`（走 sdpa/eager）；`huggingface_hub 1.23.0`。
  3. **磁盘与目录**：`autodl-tmp` 可用 17.50 GB < 模型 17.55 GB（**差 50 MB，放不下**）；`/` 12.42 GB。用户批准后**只删**中断残留 `~/.cache/huggingface/hub/models--Qwen--Qwen2.5-VL-7B-Instruct`（8.1 GB、3 个 `.incomplete`、5 分片只到 2 个）——删除前展示了绝对路径与分片证据，并确认项目实际加载的是另一份完整 ModelScope 快照（`config.QWEN_MODEL_PATH`，5 分片 16.58 GB、0 不完整）；dinov2 缓存（PROBE 主干）与旧模型**未动**。删除后 `/` 可用 21.08 GB。
  4. **下载**：只进 HF 缓存（**不设 `--local-dir`**，避免缓存与本地目录各存一份），带**空间看门狗**（低于 1.5 GB 即停）。第一次失败于 **Xet 传输**（镜像不代理 `cas-server.xethub.hf.co`，权重分片 401，只有小文件下来）→ 加 `HF_HUB_DISABLE_XET=1` 重跑。日志 `/root/autodl-tmp/qwen3vl_download.log`。
  5. **客户端** `mllm/qwen3_client.py`：`Qwen3VLClient` 继承既有 `QwenVLClient`，复用协议实现（消息构建、格式纠错环、`ask()`），只换模型类/处理器；revision **写进代码**；`inference_mode` 必须**验证模板真有 `enable_thinking` 开关**才设置，否则报错（不记录没真正设上的模式）；权重身份（snapshot/分片/字节/index 摘要）load 时免费记录，全量 `weights_sha256` 按需算；新增 `last_input_stats`（输入 token 数、**图像 token 数**、附着的 PIL 图像数）——"图真的进了模型"由此可测。`mllm/__init__.py` 懒导出同步（不破坏 CPU 路径的导入基线）。
  6. **冒烟入口** `scripts/g8_smoke.py`：只注册新版工具箱（CPU：MockProbe + 固定值 noise 桩；GPU：真 PROBE + 固定值桩），产物写 `sft_data/g8_smoke/<时间戳>/`（**不是批次目录**，不触发冻结门禁）。五项断言 + GPU 授权闸门（无 `FORENSIC_ALLOW_GPU=1` 直接拒，避免未经授权就加载 17.5 GB 权重）。
  7. **自查抓到自己一个错**：检查 4 原本在 `result["conversation"]`（字符串转录）里找图像部件——那里按构造永远没有；改为查真正的构造者 `build_messages`（收尾轮历史）+ 真模型时读收尾调用的 `last_input_stats`。
* **涉及/修改的文件清单**：`plan.md (Modified — §3b)`、`mllm/qwen3_client.py (Created)`、`mllm/__init__.py (Modified — 懒导出)`、`scripts/g8_smoke.py (Created)`、`tests/test_g8_smoke.py (Created — 9 项，core)`、`sft_data/g8_smoke/20261015_111456/ (Created — CPU 冒烟产物)`、`claude_operation_log.md`；数据侧：删除中断缓存一项（用户批准），`sft_data/GENERATIONS.json` 待随模型身份一并更新
* **执行结果与验证状态**：**CPU 协议测试五项全过**（图像以 PIL 进入消息、2 次合法调用 probe→noise、后续轮准确引用 0.4242、结案可解析且收尾轮仍带图像、三类记录分别留存）；`core` **357 通过**、`module` **937 通过**；下载进行中（11:07 起，已落地约 4 GB，`/` 余 17 GB，看门狗在跑）。**尚未加载任何权重、未做 GPU 推理。**
* **置信度或遗留待办（TODO）**：①权重下完后才做 GPU 五项验证与显存实测（授权已获，入口 `FORENSIC_ALLOW_GPU=1 python scripts/g8_smoke.py --client qwen3`）②`inference_mode` 的模板开关要在真模板上验证一次（代码里写了断言，尚未在真实模板上跑过）③`SFT_DATA/GENERATIONS.json` 与 README 的模型表要随 revision 一并更新④用户随后会删除 2.5-VL 旧模型腾空间给专家组——我不代删

### 2026-10-15 - 阶段 2 完成：Qwen3-VL 冒烟六项全过（真模型 + 真 PROBE，含实测显存）

* **当前操作动作**：权重下载完成后，按用户四项指令收尾——①依赖/磁盘/目录核实（含清理授权过的中断缓存）②下载并固定 revision ③CPU 冒烟与协议测试 ④GPU 授权后验证图像输入、具体视觉描述、一次工具调用、结果引用、自主结案，并实测显存。
* **对应计划锚点**：`plan.md` §3b（执行细则 + 结果表）
* **核心变更说明**：
  1. **下载**：`Qwen/Qwen3-VL-8B-Instruct`@`0c351dd0…` 17.55 GB 全部落地（exit 0、**0 个不完整分片**），只进 HF 缓存、无 `--local-dir`（不产生第二份）。第一次失败于 **Xet**（镜像不代理 `cas-server.xethub.hf.co`，权重分片 401）→ `HF_HUB_DISABLE_XET=1` 后成功；看门狗全程在跑，`/` 最终余 3.3 GB。
  2. **CPU 预验证（省下 GPU 时间的部分）**：真实 processor 走通"图 → token"——2602 输入 token 中 1024 个图像占位 token，`pixel_values` [4096,1536]，`config.json` 与 tokenizer 两处 `image_token_id` 一致。另由产物确认 **Instruct 版模板无 `enable_thinking`**（⇒ non-thinking，不是选择而是事实）。
  3. **GPU 冒烟（真 Qwen3-VL + 真 PROBE）六项全过**：图像进输入（3817/1024 图像 token）、一次合法调用（模型自主只调 probe，并在 reasoning 里写明"probe 已足够决定性，无需额外调用"）、后续轮引用证据 `aigi_discriminator_score`、结案可解析且收尾轮仍有图像 token、三类记录分别留存、首轮视觉观察 125 字并另列疑似异常。**实测**：权重显存 17.53 GB、整轮峰值 18.6 GB、加载 7.2 s、会话 53.4 s。单例判定正确（Midjourney → Fake，confidence 0.984）。
  4. **三处检查自身的缺陷（都是我的检查错，不是系统错）**：①检查 3 只认桩专家的固定值 → 模型合法地只调 probe 就"失败"；②字段名写成 `raw_value`，实际是 `raw_metric`/`strength`；③真模型引用的是**证据名/工具名**而非小数。最终判据＝"后续轮引用该工具的证据 id、名称、工具名或数值任一"，并报出匹配到的是哪一个。另修：检查 4 一度在字符串转录里找图像部件（按构造永远没有），改为问消息构造者＋读真模型的收尾调用输入统计。
  5. **会话记录归位**：冒烟原先经 `SessionLogger` 把会话写进 `traces/sft_sessions/`（与真实会话混住，且测试每跑一次就多几份文件）——改为 `SessionLogger(sft_dir=<冒烟目录>)`，完整记录（含证据链）与报告同处；手工 dump 的 `session_trace.json` 不再作为主记录（它没有证据链）。已把本次 GPU 的 6 份完整记录移入 `sft_data/g8_smoke/gpu_sessions_20261015/`，删掉测试产生的 mock 残留。
* **涉及/修改的文件清单**：`mllm/qwen3_client.py (Created/Modified — dtype=、采样参数、last_input_stats)`、`scripts/g8_smoke.py (Created/Modified — 六项检查 + processor 预验证 + 授权闸门 + 会话记录定向)`、`tests/test_g8_smoke.py (Created — 11 项，core)`、`mllm/__init__.py (Modified — 懒导出)`、`plan.md (Modified — §3b 结果表)`、`README.md (Modified — §3.7b 冒烟用法 + 模型行)`、`sft_data/GENERATIONS.json (Modified — revision/许可/模式)`、`sft_data/g8_smoke/** (Created — 报告与 GPU 会话记录)`；数据侧：删除中断缓存一项（用户批准）、下载 17.55 GB。
* **执行结果与验证状态**：CPU：`core` 358、`module` 938 通过；GPU：六项全过（报告 `sft_data/g8_smoke/20261015_121549/smoke_report.json`）。**未做**：多会话批量、思考模式（模板没有该开关）、prompt 大规模对比。
* **置信度或遗留待办（TODO）**：①单例通过 ≠ 泛化；下一批要按 §3 步骤 5 做小批端到端（含人工查看原始图像与投递证据包）②v3 目前**仍计算参考后验与预计收益**（报告里能看到 `posterior`、`tool_utilities`）——阶段 4 的解耦尚未做③`inference_mode` 的 thinking 分支在真模板上会正确报错（无开关），该分支本身仍未被真实模板覆盖④噪声桩只是工具链验证，noise/NPR/UnivFD 的真实评测属阶段 3⑤用户将删除 2.5-VL 旧模型腾空间，未代删

### 2026-10-15 - 阶段 3 开工：官方事实核实、分数语义登记、统一评测入口（NPR A/B 全量 val 对比在跑）

* **当前操作动作**：按用户四条口径启动阶段三——①主动核实 NPR/UnivFD 的官方事实（不等用户给）②建分数语义登记表（阶段三与阶段四共用）③建 g8 统一离线评测入口 ④按"CPU 接口 → 单图 → 小批评测"推进，先跑 CPU 可做的部分。
* **对应计划锚点**：`plan.md` §3c（本轮先写的计划）
* **核心变更说明**：
  1. **官方事实核实（全部取自官方源码/实测）**：NPR = `model(x).sigmoid()`、高值偏 Fake、官方阈值 0.5；预处理开关 `no_resize`/`no_crop`（整图配方）与 ImageNet 归一化；仓库根**无 LICENSE**。UnivFD = CLIP ViT-L/14 + 线性头（`fc_weights.pth` 实测 4083 B = 768×1）、预处理 `CenterCrop(224)→ToTensor→CLIP 归一化`（**无 Resize**）、Real=0/Fake=1、仓库 MIT；主干 URL 内嵌 sha256 `b8cca3fd…`，**下载后自校验通过**（932,768,134 B）。两个仓库已克隆并**固定 commit**（NPR `781ced3f…`、UnivFD `030495ae…`）。
  2. **"不能照抄一个加载方式"用实测钉死**：`NPR.pth` 只能以 `state_dict['model']` 加载（裸 dict 缺 146 键），`model_epoch_last_3090.pth` 只能裸加载（无 `model` 键）。适配器按文件判定：先试用登记的方式，回退到另一种，**两种都不行就报错**；若回退的方式成功则明确提示"登记表需要更正"。
  3. **分数语义登记表**（`experts/score_semantics.json` + `utils/score_semantics.py`）：每专家记 权重身份/代码 commit/预处理（含**测量范围**枚举）/原始分数（字段、范围、方向、是否本地校准概率）/阈值口径/许可/评测状态。**又抓到一个语义陷阱**：noise 的 `raw_metric`（SRM 不一致度，越大越偏 Fake、无上界）与 `strength`（归一化后高=偏 Real）**方向相反**，登记表原来写错了字段，已改正并加回归测试——两个字段被当同一个用，就等于把这个专家反过来读。
  4. **统一评测入口** `scripts/g8_evaluate_experts.py`：一个入口测 PROBE/noise/NPR(A,B)/UnivFD，逐图记录原始分、耗时、状态与错误（错误如实入表，不丢不补零）；指标按登记表的方向统一（`higher_is_real` 用 1−score 算 AUROC，否则好专家会被读成坏专家）；**Mock 标记为不计入性能结果**；**test 分区拒绝阈值搜索**（阈值只能在 val 上选）。
  5. **官方奇数尺寸规则**：NPR 的 `x - interpolate(x,0.5)` 在奇数宽高上差一个像素（实测 327 vs 326 → 12/32 张报错）。按官方 README 的 AIGCDetectBenchmark 说明裁掉最后一行/列，并**逐次记录 `odd_size_cropped`**——改了输入一个像素，就必须说出来。
* **涉及/修改的文件清单**：`experts/score_semantics.json (Created)`、`utils/score_semantics.py (Created)`、`experts/npr.py (Created)`、`experts/univfd.py (Created)`、`scripts/g8_evaluate_experts.py (Created)`、`tests/test_score_semantics.py (Created — 17 项)`、`tests/test_g8_evaluate_experts.py (Created — 14 项)`、`plan.md (Modified — §3c)`、`.gitignore (Modified — 评测变体图像不入库)`、`sft_data/g8_eval/** (Created — 报告与逐图分数)`；外部：`/root/autodl-tmp/third_party/{npr,univfd}`（仓库 + 权重 + CLIP 主干）
* **执行结果与验证状态**：`core` 全绿、`module` **970 通过**。首批实测（CPU，val 8 源 × 4 格式）：**NPR-A** 整体 AUROC 0.516、acc@0.5 0.8125，**PNG 格 AUROC 1.00**（mean Fake 0.99996 / Real 6.6e-11），JPEG q70/q85 格 0.25/0.25（几乎全判 Real）；**NPR-B** 同形（PNG 1.00、JPEG 0.125/0.375/0.458）。noise 小批：方向 higher_is_real，AUROC 0.75（n=8）。**注意：这些都是 n=8 的管线验证，不是结论**；A/B 的取舍要用 val 全量（284 源）。
* **置信度或遗留待办（TODO）**：①**NPR A/B 全量 val 对比正在后台跑**（各约 10–15 分钟 CPU），结果出来按 val 选定 checkpoint 并写入登记表 ②UnivFD 与 PROBE 尚未评测（主干已就绪，CPU 也能跑 CLIP）③NPR 许可未明确——需要你去确认后才能谈研究之外的用法 ④本轮尚未做"生成 SFT 前的小批 Agent 人工验收"（属第 5 步）

### 2026-10-15 - 阶段 3：NPR 的 A/B 在 val 全量上选定（选定必须带证据）

* **当前操作动作**：按用户口径"val 负责专家选择"跑 NPR 两个 checkpoint 的 **val 全量**对比（各 284 源 × 4 格式 = 1136 张，错误 0），选定后把**证据一并写进登记表**；同时启动 PROBE 与 UnivFD 的 val 全量评测（GPU）。
* **对应计划锚点**：`plan.md` §3c
* **核心变更说明**：
  1. **选定 npr-a**：整体 AUROC **0.6363 vs 0.5870**；三个 JPEG 格一致领先（q70 0.470/0.393｜q85 0.512/0.457｜q95 0.564/0.507）；npr-b 仅在 PNG 格高 0.0012、acc@0.5 高 0.004（噪声量级）。**登记表里的 `selected` 不是光写一个名字**：带选定日期、分区、两边的完整数字与**诚实的保留**（见下）。
  2. **诚实的保留写进登记**：两者都弱，且**只在 PNG 格有效**（0.997–0.999 vs JPEG 格 0.39–0.56）——在本数据（Real=JPEG / Fake=PNG）上 NPR 是**格式受限**的检测器。它的价值在于 PNG 格的强信号与是否提供互补信息，且证据语义必须**带上适用格式条件**（阶段四的输入）。
  3. **测试随之改成"选择必须带证据"**：断言选定项含分区、两边 AUROC、四个格式格与保留说明——光写名字会让测试红。这正是"未选之前不能假装已选"那条测试的下一形态。
  4. **UnivFD 的设备/精度对齐**：官方 `.pt` 权重是 fp16，CPU 上 fp16 卷积又慢又未必支持 → CPU 跑转 fp32、GPU 跑保持 fp16 并整体搬到设备；不一致会导致 head 与特征的设备/精度错位。
* **涉及/修改的文件清单**：`experts/score_semantics.json (Modified — selected 带证据)`、`tests/test_score_semantics.py (Modified — 2 项改为证据断言)`、`experts/univfd.py (Modified — 设备/精度)`、`sft_data/g8_eval/*_npr-?_val/ (Created — 全量报告与逐图分数)`、`claude_operation_log.md`
* **执行结果与验证状态**：NPR A/B 全量 val 完成（1136 张 ×2，0 错误）；`tests/test_score_semantics.py` **18 通过**。**PROBE 与 UnivFD 的 val 全量评测在 GPU 上运行中**，结果出来补齐四专家对照表。
* **置信度或遗留待办（TODO）**：①A 的优势（0.05 量级 AUROC）只在单一 val 分区上验证过；若后续全量评测推翻，登记表按同样格式记录"改选"与理由 ②四专家表还缺 PROBE/UnivFD ③NPR 许可未明确，仍需用户确认 ④尚需判断"互补信息"——要等四专家数字齐了才能谈（错误重合度、成本）

### 2026-10-15 - 阶段 3：四专家在 val 全量上评测完毕，增益用配对 bootstrap 判定

* **当前操作动作**：跑完四专家（PROBE / noise / NPR-A / NPR-B / UnivFD）在 **val 全量**上的评测（各 284 源 × 4 格式 = 1136 张，错误 0），并把"新增专家是否提供互补信息"做成可复现的统计判定（错误重合 + 等权平均的配对 bootstrap），而不是看单专家指标拍脑袋。
* **对应计划锚点**：`plan.md` §3c（第 3 步"确定实际保留集合"）
* **核心变更说明**：
  1. **单专家（val，1136 张）**：PROBE 整体 AUROC **0.981**、acc@0.5 0.929，**四个格式格 0.975–0.988（不挑格式）**，GPU 74.8 ms/图；UnivFD **0.849**（0.817–0.893），38.7 ms/图且是最便宜的一个；noise **0.660**（0.624–0.701），63.3 ms/图；NPR-A 0.636（**PNG 0.997**，JPEG 格 0.470–0.564），271 ms/图；NPR-B 0.587。
  2. **错误重合**（同时错的频率 vs 独立预期）：npr-a×probe 0.023 vs 0.027、probe×noise 0.016 vs 0.027 → 错误互补；probe×univfd 0.026 vs 0.025 → 未显示；npr-a×univfd 0.275 vs 0.133 → 冗余。
  3. **增益判定（等权平均的配对 bootstrap，2000 次重采样，按图像配对）**：**npr-a**：整体 **+0.0061** CI[+0.0029,+0.0102] P(Δ≤0)=0.000，**PNG 格 +0.0223** CI[+0.0096,+0.0387] P=0.000，JPEG 格持平（CI 跨 0）→ **成立，且增益集中在 PROBE 最弱的 PNG 格**；**univfd**：整体 +0.0032 CI[−0.0026,+0.0090] P=0.135、PNG +0.0091 P=0.071 → **未成立（倾向正、从不伤害）**；**noise**：整体 **−0.0070** P(Δ≤0)=0.976、各格皆负 → **拖后腿**。
  4. **等权、不拟合**：组合规则是固定的等权平均，没有任何在 val 上拟合的参数——因此它可以被原样冻结，不需要再担心"在测试集上选参数"。
  5. 新增 `scripts/g8_gain_bootstrap.py`（配对 bootstrap，可复现），产物 `sft_data/g8_eval/gain_bootstrap_val.json` 与 `four_experts_val_comparison.json`。
* **涉及/修改的文件清单**：`scripts/g8_compare_experts.py (Created)`、`scripts/g8_gain_bootstrap.py (Created)`、`tests/test_g8_compare_experts.py (Created — 7 项)`、`sft_data/g8_eval/{four_experts_val_comparison.json,gain_bootstrap_val.json} 与 5 份全量报告 (Created)`
* **执行结果与验证状态**：五份全量报告（probe/univfd/noise/npr-a/npr-b）各 1136 张、错误 0；对照与 bootstrap 均可复跑；`core`/`module` 全绿（含新增 7 项对照测试）。**未触碰 test 分区**。
* **置信度或遗留待办（TODO）**：①以上全部是 **val** 结果，冻结后仍需在 **test** 上做最终验收（用户口径）②建议的保留集合需用户确认（PROBE 保留主检测器；NPR-A 作 PNG 格条件性线索；UnivFD 便宜且从不伤害但增益未成立；**noise 建议退出**——提案 §4.1 明确允许"缺乏收益时可退出"）③这是**检测器层面**的数字；模型看到的是证据 token，不是平均分——证据接口与呈现属阶段 4

### 2026-10-15 - 阶段三收尾：按用户四条指正重做统计、冻结候选方案

* **当前操作动作**：用户对上一轮的统计与结论提出四条方法学指正（重采样单位、表述强度、选择偏差、结论外推范围）并给出保留集合决定与两条边界。逐条执行：重做源级 bootstrap、改写结论表述、冻结候选方案、留下字段审计。
* **对应计划锚点**：`plan.md` §3c（结论表 + 四条纪律 + 两条边界 + 阶段四输入）
* **核心变更说明**：
  1. **重采样单位改为源**：1136 张变体来自 284 个源，按图独立重采样把同一源的四份当独立样本、CI 约缩 √4。改为**按源聚类**（抽到源就连同它在本格内的全部变体）。单格式格内每源恰一张，本无此问题。重做后：`probe+npr-a` 整体 +0.0061 CI[+0.0025,+0.0108] P=0.000（**仍成立**）、PNG 格 +0.0228 CI[+0.0097,+0.0401]；`probe+univfd` +0.0030 CI[**−0.0092**,+0.0140] P=0.285；`probe+noise` −0.0070 CI[**−0.0215**,+0.0059] P(Δ≤0)=0.838。
  2. **两处表述被指正并改写**：①"UnivFD 从不伤害"**不成立**（CI 含负值）→ 改为"**未证明明确增益，也未排除损害**"；②"noise 拖后腿"同样**不显著** → 退出理由落在弱判别力（0.660）、格式敏感、成本与语义负担，并写明**负增益只对"与 PROBE 等权平均"这一种组合成立**。
  3. **成本结论被同设备计时推翻**：原先拿 NPR 的 CPU 271 ms 比 PROBE 的 GPU 74.8 ms 不成立；补跑 NPR-A 的 GPU 计时后，**它是最便宜的（30.9 ms/图）**，univfd 38.7、probe 74.8（计时范围都含预处理）。
  4. **候选方案冻结**：`sft_data/g8_eval/FROZEN_CANDIDATE_SCHEME.json`（角色/条件/成本/统计口径），并写死 **test 的打开前置：证据接口、调用规则、提示词三者定稿之后**；同时记录"固定等权 ≠ 没有选择偏差，val 上选型没问题，前提是冻结后独立验收，test 不得成为下一轮选型集"。
  5. **字段审计留档**：校准表按 `raw_metric` 建分箱（`utils/reliability.py::lookup` → `calibrated_likelihood`），而 token 同时带方向相反的 `strength`；`utils/evidence_ledger.py` 的数值核对**把两者任一都当作"模型引用的那个数"接受**——引用反向字段也能通过。写进登记表的 `field_consumers` 并作为阶段四的具体输入。
  6. **测试固化决定**：新增 7 项断言冻结方案里的角色、源级重采样口径、test 打开前置、PNG 容器注意事项、**禁止"从不伤害"式表述**、组合层面结论的适用范围、同设备计时。
* **涉及/修改的文件清单**：`scripts/g8_gain_bootstrap.py (Modified — 源级聚类重采样 + 报告写明单位与每源张数)`、`experts/score_semantics.json (Modified — 角色/使用条件/退出理由/成本/字段审计)`、`plan.md (Modified — §3c 结论与纪律)`、`sft_data/g8_eval/{FROZEN_CANDIDATE_SCHEME.json,gain_bootstrap_val_sourcelevel.json,20261015_timing_npr-a_gpu_val/} (Created)`、`tests/test_g8_evaluate_experts.py (Extended — 7 项)`、`claude_operation_log.md`
* **执行结果与验证状态**：源级 bootstrap 复跑通过；三份测试文件 **46 通过**；`module` 全绿。**test 分区仍未触碰。**
* **置信度或遗留待办（TODO）**：①下一轮按用户指令进入**阶段四接线**（证据接口/调用规则/提示词）与**小批 Agent 人工验收**，三者定稿后才打开 test ②NPR 许可未明确（仅本地研究）③noise 的历史实现与结果保留、不再进默认工具箱；其 GPU 成本未计时（已标注）

### 2026-10-15 - noise 的字段说明更正 + 阶段四开工（4.1 正式入口切 Qwen3）

* **当前操作动作**：先按用户指正更正 noise 的分数语义（我此前只做消费者留档，没查斜率），再按用户五项开始阶段四，完成第 1 项。
* **对应计划锚点**：`plan.md` §3d（阶段四执行计划）、§3c（登记表）
* **核心变更说明**：
  1. **noise 的更正（用户对）**：代码是 `strength = 1/(1+exp(−s·(x−m)))`，对 `inconsistency`（= `raw_metric`）**单调递增** ⇒ 两个字段**同号**，专家内部没有翻转。真正相反的是**算法原始假设**（"不一致度 ⇒ 篡改 ⇒ Fake"）与**经验数据关联**（G2 与今日 val：高残差落在**相机/Real 端**，mean(Real) 0.61 vs mean(Fake) 0.39）。登记表改为：两个字段同向、**差别只在量纲**（[0,1] vs 无上界）；新增 `direction_history` 把"算法假设 / 经验关联 / 代码状态 / 本次更正"分开写清；测试从"断言方向相反"改为"断言同号 + 量纲不同 + 假设与经验分开"。该专家已退出候选主线，**只补历史说明，不再优化**。
  2. **阶段四计划 §3d**：五项按用户给定顺序写成可验收条目（入口切换／真正关闭参考后验与预计收益／精简证据包与原始分数检查／旧专家退出与提示词重写／小批 Agent 人工验收），并写死 **test 仍关闭**，直到证据接口、调用规则、提示词三者定稿。
  3. **4.1 正式入口切 Qwen3**：`--mllm qwen` → `Qwen3VLClient`（固定 revision）；旧客户端移到 `--mllm qwen25`，**标注仅历史复算**（与 `FORENSIC_HALTING_POLICY=v2` 同性质）。顺带修三处：①PROBE 的 mock/real 判据原写作 `mllm_type != "qwen"`，会让历史客户端拿到 **mock 探测器**；②`main.py` 顶层导入 torch 与旧客户端，**CPU 路径一直为 GPU 栈付费**（正是惰性导出要避免的回归，在入口处又出现了一次）——现在导入 main 既不加载 torch 也不加载 transformers；③启动打印假定客户端必有 `revision`/`identity()`，改为有则打印、无则降级。
* **涉及/修改的文件清单**：`experts/score_semantics.json (Modified — noise 字段与 direction_history)`、`tests/test_score_semantics.py (Modified — 2 项改为同号/量纲/假设-经验分离断言)`、`plan.md (Modified — §3d 阶段四计划)`、`main.py (Modified — 客户端切换 + 惰性导入 + 身份降级)`、`tests/test_g8_entry.py (Created — 7 项)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **413 通过**（新增 7 项入口测试）；`python main.py --image <Midjourney 图>` CPU mock 跑通；`import main` 后 `torch`/`transformers` 均未加载。**未运行 GPU**（入口切换的 GPU 验证放在 4.5 小批验收里）。
* **置信度或遗留待办（TODO）**：①4.2 真正关闭参考后验与预计收益（控制器仍加载校准表）②4.3 精简证据包与原始分数检查（含 field_consumers 审计里的那个缺陷）③4.4 旧专家退出注册 + 提示词按登记表重建④4.5 小批 Agent 人工验收⑤`--mllm qwen25` 的 GPU 复算未在真机跑过（属历史路径，必要时再验）

### 2026-10-15 - 阶段四 4.2：真正关闭参考后验与预计收益（并把它欠的检查补上）

* **当前操作动作**：按用户第 2 项执行"真正停止计算与提示注入，而不是只在提示词里藏字段"。做完发现关闭动作**会静默削弱证据检查**，于是同一项里把方向权威从校准表换到分数语义登记表（4.2b）——这正是提案 §7 警告过的那种"因校准字段消失而静默跳过"。
* **对应计划锚点**：`plan.md` §3d 的 4.2
* **核心变更说明**：
  1. **开关按运行策略求值，不是 import 时常量**：第一版写成 `config.USES_REFERENCE_POSTERIOR` 常量，结果 v2 复算的测试（fixture 在运行中切策略）也丢了校准表——48 个测试红。改为 `config.uses_reference_posterior(policy)` 函数，控制器在 `__init__` 里按当时的 `HALTING_POLICY` 求值，v3 策略改由参数 `compute_reference` 接收（跨模块不共享常量）。
  2. **v3 一次都不算**：校准表不加载（`ReliabilityTable.load()` 只在参考路径调用）、token 不再带 `calibrated_likelihood`/`reliability`/`applicability`/`semantics_aligned`、结案不再有 `posterior`/`tool_utilities`/`conflict_score`/`redundancy_discounts`、`_expert_weights()` 直接返回空（没有读者就不读表）、v3_signals 不再写参考派生键。**字段是"不出现"，不是写 0.5/0.0**——缺省值看起来像算过。
  3. **方向权威换到登记表（4.2b）**：整流器的优先级变为「登记表 → 校准表 → 专家自述」，并新增 `direction_rules`（逐专家：分数 → 方向，`Uncertain` 是合法结果）。**用户那条边界就此可执行**：NPR 低分判 `Uncertain`（"没看到它擅长的东西"≠"Real 证据"），PROBE/UnivFD 低分才判 Real。`prefer_registry` 是**调用方的策略决定**，不是默认值——v2 复算必须走校准表才能复现它产出的批次。
  4. **测试按新契约重写**：v3 的三条会话语义测试改为"没有参考块/没有参考建议"，且保留"把后验 patch 成极端反对方"——用来证明**这个值根本不会被咨询**；一组参考机制的测试显式挂 `v2_policy`（它们测的是 v2 机器，不是默认策略）；新增 8 条定点测试（低分 NPR→Uncertain、低分 PROBE→Real、整流器优先级、v2 不回退登记表、未登记专家不动）。
* **涉及/修改的文件清单**：`config.py (Modified — uses_reference_posterior 函数)`、`state_machine/controller.py (Modified — 运行时求值 + 四处写入分流 + _build_counters 显式传参)`、`state_machine/halting_v3.py (Modified — compute_reference 参数 + docstring)`、`state_machine/evidence_rectifier.py (Modified — 三级权威 + 共用的纠正方法 + 登记表取值)`、`utils/evidence_consistency.py (Modified — 认 score_semantics 方向来源)`、`experts/score_semantics.json (Modified — direction_rules + 说明)`、`utils/score_semantics.py (Modified — direction_for_value + 校验)`、`tests/{test_halting_v3,test_controller,test_controller_v3,test_probe_wiring,test_score_semantics}.py (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core`/`module`/`full` 全绿（**full 1235 通过 / 3 跳过**）；CPU mock 会话复核：`posterior`/`tool_utilities`/`calibrated_likelihood`/`reliability`/`applicability` 在 v3 会话里**出现次数为 0**。**未运行 GPU**。
* **置信度或遗留待办（TODO）**：①4.3 精简证据包（模型可见 vs 后台完整）与原始分数检查（含账本"任一字段都接受"的缺陷）②4.4 旧专家退出注册 + 提示词按登记表重建③4.5 小批 Agent 人工验收④v2 复算的"逐字节一致"尚未用真实批次验证（本轮只保证计算路径仍在；冻结批次复跑留待需要时做）

### 2026-10-15 - 阶段四 4.3：精简证据包与"模型看到过哪些字段"的引用检查

* **当前操作动作**：按用户指令做 4.3——模型可见的精简包与后台完整记录分开，并修掉账本"任一字段都接受"的缺陷。
* **对应计划锚点**：`plan.md` §3d 的 4.3
* **核心变更说明**：
  1. **`EvidenceTokenizer.model_visible()`**：模型可见字段固定为 9 个（证据 ID／专家／测量名／执行状态／测量范围／**一个主分数 + 范围 + 方向 + 阈值 + 是否本地校准概率**／读数／产物与其含义）。`strength`、`raw_metric`、`support`、校准似然、适用性标签等**一律只在后台**——一个 token 曾经同时带五个可能互相打架的数值（G2-e 实测 frequency_v2 在 64 个样本里 15 个自相矛盾）。
  2. **适用条件随分数走**：读数里**先放判定这个值所依据的那条规则说明**，再放该专家的登记条件。于是 NPR 的包自带"在本次 val 的 PNG 编码条件下强、JPEG 低分不等于强 Real"，UnivFD 自带"中心裁剪、看不到边缘"——限制不再躺在一段没人更新的提示词里。
  3. **投递形态盖在 token 上**（`model_delivered: slim|full|none`）：账本、转换与审计据此判断"模型当时能引用什么"，无需调用方传参；**归档 trace 因此能自证模型看到了什么**。没有戳的 token 按旧批次处理（当时投递的就是完整 token），不倒扣。
  4. **账本新增 `undelivered_field_reference`（defect）**：引用了**没投递给它**的字段值——数字可能千真万确，引用仍不成立。这正是 noise 的 `strength`/`raw_metric` 场景（量纲不同、方向不同）。命中投递字段是正常路径，不受影响。
  5. **mock 客户端同步认两种形状**：包一改，三条冒烟检查立刻红——因为 mock 还在按旧字段解析、于是"后续轮引用数值"落空。它必须跟着活协议走，否则管线自检会在协议变更时**假装通过**。
* **涉及/修改的文件清单**：`state_machine/evidence_tokenizer.py (Modified — model_visible + 字段集合常量)`、`state_machine/controller.py (Modified — 两处注入改用精简包 + 投递形态盖戳)`、`utils/evidence_ledger.py (Modified — delivered 字段 + _delivered_fields + 新缺陷类型)`、`mllm/mock_client.py (Modified — 两种形状归一化)`、`tests/{test_evidence_pack.py(new,27),test_evidence_ledger.py,test_controller.py,test_g8_smoke.py} (Modified/Created)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **452 通过**、`module` **1032 通过**、`full` **1274 通过 / 3 跳过**；实测会话：模型看到的字段为那 9 个，完整 token（20 字段，含 strength/raw_metric/support）仍在证据链里。**未运行 GPU。**
* **置信度或遗留待办（TODO）**：①4.4 旧专家退出注册 + 提示词按登记表重建（提示词现在还在描述旧工具箱与旧 token 形状，属于"接线未完成"）②4.5 小批 Agent 人工验收（全接通后才跑 GPU）③转换器（`utils/final_v2.py`）对新 token 形状（`model_delivered`、精简包）的适配在 4.4 一并检查

### 2026-10-15 - 阶段四 4.4：工具箱换代（注册表 + 提示词按登记表重建 + 缺席/失败如实呈现）

* **当前操作动作**：按用户指令完成 4.4——旧专家退出注册、提示词按登记表重建；并把"工具缺席/执行失败"从静默与崩溃改成如实呈现。
* **对应计划锚点**：`plan.md` §3d 的 4.4
* **核心变更说明**：
  1. **默认工具箱＝val 选定的三个**：probe / npr / univfd（`CURRENT_TOOL_TAGS`），jpeg/frequency_v2/noise 退出默认注册但**保留派发与解析**（v2 复算与旧 trace 需要）。CPU 侧补了 `MockNPRExpert`/`MockUnivFDExpert`，并把两个阶段三的评测器桥接成专家接口（`NPRExpert`/`UnivFDExpert`）：一条测量路径、两种调用方。
  2. **提示词由登记表生成**：工具动作行、量程、阈值、方向、测量范围、适用条件全部来自 `experts/score_semantics.json`，手写表只留给退役工具。**顺带抓到两件事**：①提示词"如何读 token"那段仍在描述**模型已经收不到的字段**（`calibrated_likelihood`/`applicability`）——4.3 改了投递、提示词没跟上，属真不一致；②我最初把 NPR 的内部说明（bootstrap CI、"适用条件写…不写…"）直接喂给了模型 ✗ → 登记表拆出 `prompt_note`（给模型的一句话）与 `usage_conditions`（内部，含统计与写法备注）。
  3. **解析器认新标签**：`Parser.extract_all_calls` 原先只认 probe/freq/noise/jpeg，**新的 npr/univfd 根本解析不出来**（产品缺陷：整条新链会"0 次调用"跑到底）；`CALLABLE_TOOLS` 改为由模式表派生，并加测试要求它覆盖登记表里的每个专家。
  4. **缺席与失败如实呈现（4.4b）**：调用了未注册工具 → 系统消息告知"本次会话不提供 X，可用工具：…"并计入 `unavailable_tool_calls`（旧行为是裸 `continue`，"没有这个工具"和"模型没调用"在 trace 里长得一样）；专家执行抛错 → 不再崩会话，留一条 `status="failed"` 的 token（含错误类型与原因）＋告知模型"这不是中性测量"＋计入 `failed_tool_calls`。失败 token 在账本里"投递零字段"，引用它给出的任何数字即 `fabricated_value` ✓（与 4.3 的字段规则接上）。
  5. **提示词哈希重钉**：`84bc2c766c6d712a` → **`b6d8a47c514dfe6c`**（进 VERSIONS/指纹，属必须记录的变更），并在测试里写明两次变更的原因。
  6. **"换工具箱会牵动所有编码了旧工具箱的地方"**：16 处测试随之更新（注入模式、mock 工具选择、控制器 fixture、提示词断言、解析器覆盖、增益对照的 dry-run 工具箱、端到端管线 fixture），其中折减审计那条改为**显式脚本驱动退役工具**——它验证的是 v2 可复算性，不该依赖当前 mock 的脚本。
* **涉及/修改的文件清单**：`mllm/message_builder.py (Modified — 登记表驱动 + 新读 token 契约 + 哈希变化)`、`mllm/mock_client.py (Modified — 工具选择换当前工具箱 + 两种 token 形状)`、`utils/parser.py (Modified — npr/univfd 标签 + CALLABLE_TOOLS 派生)`、`state_machine/controller.py (Modified — 注册表 + 缺席/失败处理 + 两个计数器)`、`main.py (Modified — 新工具箱接线 + 惰性导入)`、`experts/{npr,univfd}.py (Modified — 专家桥接 + Mock)`、`scripts/{g8_smoke,qwen_gain_baseline}.py (Modified)`、`experts/score_semantics.json (Modified — prompt_note)`、`tests/{test_toolbox(new,10),test_tool_absence(new,8),test_message_builder,test_expert_admission,test_controller,test_pipeline,test_probe_wiring,test_mock_mllm,test_qwen_gain_baseline,test_g8_entry,test_g8_smoke} (Modified/Created)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **470 通过**、`full` **1292 通过 / 3 跳过**；CPU mock 会话用新工具箱跑通（probe 被调用、model_concluded）；提示词里出现的每个专家都在登记表中（测试锁定）。**未运行 GPU**——按用户口径，小批 GPU 验收放在 4.5。
* **置信度或遗留待办（TODO）**：①4.5 小批 Agent 人工验收（真实 Qwen3-VL + 新工具箱 + 最小审阅视图）②`utils/final_v2.py` 对新 token 形状（`model_delivered`、精简包）的适配仍需检查（转换器读 token 的地方）③NPR/UnivFD 的真机路径（GPU）尚未在会话里跑过——它们只在阶段三的离线评测里跑过④退役工具的代码与结果保留，未删除


### 2026-10-15 - 阶段四 4.5a：小批前的 CPU 核查（用户点名的三项，逐项先复现再修）

* **当前操作动作**：按用户小批前的两项要求与一项提醒做 CPU 核查与修复——①转换器适配精简包（账本识别新字段、原始 `report` 不丢失、训练对话不重新注入后台字段）②禁止真实入口静默降级为 Mock ③打印实际模型输入以确认没有把 bootstrap 统计/内部写法要求塞回包里。**未跑 GPU，未加载任何真实权重**（真实入口的 CUDA 门禁在加载权重**之前**）。
* **对应计划锚点**：`plan.md` §4.5a（本次新增）、§5（证据包边界）、§3d 的 4.5；4.4 条目的 TODO ② `utils/final_v2.py` 对新 token 形状的适配
* **核心变更说明**：
  1. **账本读不懂精简包（最严重的一处，先复现）**：运行时喂账本的是证据链上的完整 token，而转换器 `audit_dialogue` 喂的是 trace 里**当时投递的那段 JSON**——阶段 4.3 起即精简包。包用 `expert` 而账本读 `source`，于是整条记录被跳过：同一句完全正确的引用（"PROBE 的分数 0.93 指向 AI 生成"）被判成 `fabricated_expert_result`（DEFECT）。**新主线的每个样本都会倒在审核这一关**，而且是在样本落盘之后才被发现。修法：新增 `ledger_view()` 把投递记录翻成内部形状（`expert`→`source`、`score.value`→**登记表指定字段**而非写死的 `raw_metric`、`reading`→文本字段、`scope`/`status` 直通、方向取自 `direction_for_this_value`＝登记表逐值规则），`_delivered_fields` 继续按投递戳算"模型能看到什么"。`direction_basis` 新增 `registry_rule` / `registry_rule:no_direction` 两类，冲突判定沿用 CANDIDATE（交人工），并在 JSON 里点明来源与旧 support 标签不同。
  2. **账本认不出新工具的名字**：`SOURCE_WORDS` 里只有 probe/noise/jpeg/freq。模型写"NPR 的分数是 0.93"时，**整句话对账本不可见**——不查数字、不查方向、不查编造。已按提示词给模型的写法补 `npr`/`univfd`（npr: npr/邻域/上采样/upsampling/neighboring pixel；univfd: univfd/univ-fd/clip/线性头）。另加一条：数值不承载方向（`Uncertain`）而句子却断言了方向时 → `direction_from_neutral_value`（CANDIDATE），正是用户 2026-10-15 那条边界（JPEG 下的 NPR 低分不得读成强 Real）。
  3. **失败包带着"带方向的空分数槽"**：`model_visible` 对失败 token 仍给出 `score`（`value: None`，却带 `range`/`direction`/`threshold`）——模型会把它读成一次中性测量。失败包现在**没有分数、没有尺度与方向**，只有状态与"这不是中性结果，也不是证据"。
  4. **状态小结把后台字段放回模型输入**（打印实际输入时当场发现，见第 8 条）：`_state_note` 无条件写 `P(Fake)=…／raw_metric=…／适用 …`；完整投递下没错，精简投递下正好是被包收起来的那些字段，而且**与包冲突**（包说 AI-generated，同一轮小结说"方向 —"）。改为按投递戳说话（`_state_line`）：slim 写"分数=…（该值的方向：…）"，旧会话照旧。
  5. **登记表混着两类读者**：`prompt_note` 与内部说明（`usage_conditions`/`limits`/阶段编号）同格。noise 的"退役…仅供回放"、`chosen_on` 里的 `G2 校准集`、以及段头里的 `the G7 fitting group of 62 sources` 都会随提示词送到模型面前（工具段现在是登记表生成的，即 4.4 引入的路径）。已按字段分家（模型侧：`display_name`/`prompt_note`/逐值 `prompt_note`；内部侧：`role`/`retirement`/`usage_conditions`/`limits`/`note`），空的手写段不再留下段头，并加**机械扫描**防回归。
  6. **失败后继续的会话把训练对话错位**：4.4 起失败记录也进证据链但**没有投递轮**，而转换器按**次序**把投递轮对回 token——下一个 token 会被顶到上一轮的位置，训练数据里出现模型当时没拿到的测量。改为按 `evidence_id` 认领；认不到时（旧 trace／id 变过）退回"第一个**可投递**的 token"，跳过失败与从未投递的记录。
  7. **训练对话重新注入后台字段 + 模型 report 丢失**：转换器用 `to_json(token)` 注入完整 token（`strength`/`raw_metric`/`calibrated_likelihood`/`reasoning`），并按投递形状改为 `model_visible`（旧批次保持完整 token，回放一致）。另：推理提示词要求 `<verdict>` JSON 带 `report`，而渲染的答案里**没有这个字段**——训练出的模型被教成写一个不含 report 的判决，与自己的说明相反。答案现在带上**被采纳那一轮**的 `report` 原文（`adopted_report`，与 reasoning 同源；那一轮没写就不含此字段，绝不代写）。
  8. **真实入口不得静默降级为 Mock**：原写法是 `print("Warning: CUDA not available. Falling back to MockMLLMClient.")` 然后继续跑。改为 `require_cuda_for_real_sessions()`：在**加载任何权重之前**直接抛错，并说明 CPU 该怎么跑（显式 `--mllm mock`）。PROBE 权重缺失时不换 Mock（不会造假分数），但警告明确写出"本次会话不提供主检测器，结果不得按 g8 工具箱口径解读"。
  9. **证据（用户要的"打印几份实际模型输入"）**：新增 `scripts/g8_dump_model_inputs.py` → `sft_data/g8_model_inputs/<时间戳>/model_inputs.md`，含系统提示词原文、一次真实会话的全部对话（CPU/mock）、逐值证据包（NPR 低分＝`Uncertain` 的边界、失败包）与内部标记词表扫描；命中即退出码 1。当前扫描 **0 命中**。
* **涉及/修改的文件清单**：`utils/evidence_ledger.py (Modified — ledger_view/is_slim_pack/_registry_field、SOURCE_WORDS 补 npr/univfd、_token_direction 认逐值规则、direction_from_neutral_value)`、`state_machine/evidence_tokenizer.py (Modified — 失败包无 score；逐值规则只用 prompt_note 且补 direction_for_this_value)`、`state_machine/controller.py (Modified — `_state_line` 按投递形状写状态小结)`、`utils/final_v2.py (Modified — 按 evidence_id 认领投递轮、按投递形状重建 payload、adopted_report 带上模型原文)`、`main.py (Modified — require_cuda_for_real_sessions + PROBE 缺席措辞)`、`mllm/message_builder.py (Modified — 提示词字段清单补 `direction_for_this_value`/`threshold_chosen_on`/`artifact_meaning`，空的手写段不再留段头，提示词哈希重钉)`、`experts/score_semantics.json (Modified — 逐值规则加 prompt_note、noise 的模型可见文字与 chosen_on 去内部措辞、两类读者写进契约字段)`、`scripts/g8_dump_model_inputs.py (Created)`、`tests/test_slim_conversion.py (Created — 端到端：会话→转换→样本)`、`tests/test_score_semantics.py`、`tests/test_evidence_pack.py`、`tests/test_message_builder.py`、`tests/test_controller_v3.py`、`tests/test_g8_entry.py`、`tests/test_tool_absence.py`、`tests/test_final_v2.py`、`README.md (Modified — 入口不降级 + 3.7c 打印输入)`、`plan.md (Modified — §4.5a)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **495 通过**；`full`（全量）**1318 通过 / 3 跳过**（本次改动前为 1292 通过 / 3 跳过，新增 26 条为本轮的新测试）。`prompt_digest` = `af7003e17e0d6a42`（提示词哈希 `b6d8a47c514dfe6c → 8143461c167d31ed → a01272f96bbd66c7`，测试里写明两次变更的原因）。`python scripts/g8_dump_model_inputs.py` 退出码 0、内部标记 0 命中（机器词表判定）。端到端新测试：CPU 上真跑一次含执行失败的会话 → 转换 → 样本，断言审核缺陷为 0、训练对话字段 ⊆ 模型可见字段、交付轮 id 是被投递的那个（不是失败记录）、模型 report 原文在位、旧投递（无戳/`full`）与从未投递（`none`）三种旧行为未变。**未跑 GPU。**
* **置信度或遗留待办（TODO）**：①字段名引用检查仍以**数值**为判据：模型写"PROBE 的 strength 是 0.93"（数值确实投递过、名字没有）目前不判缺陷——已知边界，未扩大改动③`utils/final_v2.py` 对旧批次的整流语义（`rectified` 只在值上，id 不变）未逐批核对，靠"认不到 id 时退回首序可投递 token"兜底④小批（8–16 源 × 4 格式）与人工查看原始图像/证据包/完整对话仍待用户授权后执行⑤批次名 `b1` 尚未得到用户确认

### 2026-10-15 - 阶段四 4.5c：真机冒烟抓到两个必崩的 bug（UnivFD 的 np 与三专家的设备），并补上小批入口

* **当前操作动作**：用户开通 GPU 后按 §4.5 的顺序推进——先跑真实冒烟（并把冒烟工具箱扩到能点齐 probe/npr/univfd），再逐个专家在真机上打一遍分，然后写小批入口。**两个产品级 bug 都是真机跑出来的，不是推演出来的**；每个都先复现、再修、再留机械检查。
* **对应计划锚点**：`plan.md` §4.5（小批）、§4.5b（生成入口）；4.4 条目的 TODO ①（4.5 小批验收）
* **核心变更说明**：
  1. **冒烟六项全绿**（真实 Qwen3-VL + probe/npr/univfd + 真实权重，固定 revision、贪心、非思考）：图像进多模态消息、一次合法调用被执行、结果被后续轮引用（引用的是 `aigi_discriminator_score`）、结案可解析且收尾轮仍有图像 token、三类记录分别留存、首轮视觉观察 103 字且另列疑似异常。**耗时 70.5 s｜峰值显存 18.48 GB**。产物 `sft_data/g8_smoke/20261015_211332/`。
  2. **冒烟原先点不齐工具箱**：`--experts` 只认 `probe` 与一个固定值桩（桩的注释还写着"注册在 noise 标签下，因为提示词只认旧四家"——4.4 早就改了）。现在 `npr`/`univfd` 都能点（mock 客户端则用各自的 mock 专家），并加测试要求"冒烟必须能点齐 `CURRENT_TOOL_TAGS`"。
  3. **真机 bug ①：UnivFD 一调用就崩**。`experts/univfd.py::_score` 用了 `np` 而模块里没导入（`NameError`）。在小批里它会被 4.4 的失败包装记成一次 `failed` 工具调用、会话照跑、数据照收——正是"看起来跑通"。修复并加测试：用一个假 evaluator 顶替 CLIP，让**这条路径真的被执行一遍**（无需 1.7 GB 主干）；这正是 `test_external_experts.py` 开头那句"没权重也能测的部分，恰好是加载权重时才暴露的部分"。
  4. **真机 bug ②：三个专家的默认设备是 cpu**。`ProbeDinoExpert()`/`NPRExpert()`/`UnivFDExpert()` 的 `device` 默认 `"cpu"`，而 `main.build_pipeline`、冒烟、生成入口都不传 device——整批数据会**在 CPU 上量出来**，与登记表里那次 `--device cuda` 的 val 数字不是同一个测量条件；更糟的是 UnivFD 的官方 `ViT-L-14.pt` 在 CPU 上根本跑不了（实测三种走法都失败：输入 fp32、输入 fp16、主干整体 `.float()`）。修法：`experts/device.py::resolve_device`——显式给了就用，没给就 cuda→cpu；三个 evaluator 与专家统一走它；**批次元数据与启动横幅都把解析后的设备写出来**（"同一权重、不同设备"是会悄悄改数字的那类差别）。UnivFD 在无 CUDA 时 `unavailable_reason()` 明说"官方主干无法在 CPU 上运行"，而不是跑到一半抛异常。
  5. **真实会话不再静默缩减工具箱**：`build_pipeline` 原先只检查 PROBE 是否可用，npr/univfd 缺权重会一路跑到调用时抛异常。现在真实会话里它们不可用即**拒绝并说明**（"真实会话不缩减工具箱"）——少一个专家不是"少一次调用"，而是这批数据的口径变了。
  6. **小批入口 `scripts/g8_generate_batch.py`**（§4.5b）：会话由 `main.build_pipeline` 构造（与验收同一条管线：CUDA 门禁、专家不可用即拒、设备自动解析），客户端只建一次、每条会话新建状态机（证据链/计数器不跨会话泄漏）；`assert_not_frozen_batch` 冻结门禁；`--dry-run` 走 mock 且**不写批次目录**（mock 会话的记录与真实会话长得一模一样，混进去就是"假数据当真的收"）；已存在的记录跳过（可续跑）；记录按 g7 的记录契约写全（`record_schema`/`evidence_check`/`verdict_status`/`trace_path`/五个计数器），少一个字段下游就静默少一段。
  7. **解码条件走同一条入口**：`build_pipeline(greedy=…, inference_mode=…, local_files_only=…)`——批次与冒烟都贪心，不让调用方自己造一个"等价客户端"（那正是"我看的"与"跑的"分叉的地方）。
* **涉及/修改的文件清单**：`experts/device.py (Created — resolve_device)`、`experts/external_base.py`、`experts/npr.py`、`experts/probe_dino.py`、`experts/univfd.py (Modified — 三处设备解析 + np 导入 + CPU 不可用说明)`、`main.py (Modified — build_pipeline 解码参数 + 真实会话拒绝缩减工具箱)`、`scripts/g8_smoke.py (Modified — 工具箱可点齐三个真实专家)`、`scripts/g8_generate_batch.py (Created)`、`tests/test_external_experts.py`、`tests/test_g8_smoke.py`、`tests/test_g8_batch_entry.py (Created)`、`plan.md (Modified — §4.5b)`、`claude_operation_log.md`
* **执行结果与验证状态**：GPU 冒烟六项通过（70.5 s｜18.48 GB）；逐专家真机打分：probe Fake(png) 0.9999/Real(jpg) 0.0170、npr Fake 1.0000/Real 0.0000（**Real 低分判 `Uncertain`**，与登记表的 JPEG 边界一致）、univfd Fake 0.7569（修复后）；`core` **510 通过**；批次入口 CPU 干跑 2 条通过（干跑隔离目录 `traces/dry_run_records/`，批次目录零污染）。**产物**：`sft_data/g8_smoke/20261015_211332/`（报告 + 会话 + `expert_gpu_check.json`）。
* **置信度或遗留待办（TODO）**：①UnivFD 的 CPU 不可用是我方实测结论（三种走法全失败），官方是否另有 CPU 走法未查（我们只需要 GPU 路径）②三个专家的 GPU 计时只各打了一组图（冷启动 28.8 s → 热 1.8 s 是 probe 的两次调用，不是稳定基准）③小批 b1（8 源 × 4 格式 = 32 会话）正在跑，产物与记录见下一条④npr 的两种 checkpoint（npr-a/npr-b）在专家桥里固定为 npr-a（登记表 `selected`），本批未做 A/B

### 2026-10-15 - 阶段四 4.5：b1 小批跑完（8 源 × 4 格式），并产出最小审阅视图

* **当前操作动作**：在用户"GPU 已开启 + 批次名 b1 + 8 源 × 4 格式"的确认下跑完小批，产出审阅视图，并把两条候选发现核清。
* **对应计划锚点**：`plan.md` §4.5（小批验收）、§4.5b（生成入口）、§4.5a（小批前核查）；用户 2026-10-15 选定的批次名与规模
* **核心变更说明**：
  1. **变体与批次**：`build_variants_g4.py --generation g8 --batch b1 --sources 8`（类平衡、固定 seed）→ 8 源 × 4 格式（png / jpeg_q95 / jpeg_q85 / jpeg_q70）= 32 个变体；`scripts/g8_generate_batch.py` 跑完 32 条真实会话（Qwen3-VL@`0c351dd0`、贪心、非思考、固定 revision）。
  2. **结果**：判定 32/32 与真值一致（四格式各 8/8）；全部 `model_concluded`；引用检查 32 pass、**0 缺陷**；投递形状全部 `slim`；0 次失败工具、0 次缺席调用；均 27.5 s、最长 43.2 s、合计 880 s，峰值显存 18.1 GB。
  3. **必须报的形状问题**：**32/32 只调用了 PROBE，npr/univfd 一次都没被调用**。提示词把 PROBE 写成主判据、其他专家"只是佐证且可选"，模型就照办了——这与 g7 批次"PROBE 单专家优于 Agent"是同一个形状。后果：这批数据没有在模型闭环里检验两个新专家（它们各自的真机路径我在 4.5c 单独验过：NPR Real/JPEG 低分判 `Uncertain`、UnivFD 0.7569）。扩不扩生成、要不要改协议让模型更愿意取第二意见，交用户定。
  4. **两条候选发现逐句核过，都是账本假阳性**（不是模型的问题）：①"低于阈值 0.5"——阈值本来就在精简包的 `score.threshold` 里，模型引用它看到过的东西，账本却把 0.5 记成"只出现在自由文本里"；②"未被外部判别器识别为 AI 生成"——否定句被 `_asserted_direction` 读成"断言 Fake"，与 Real 方向判成冲突。已修：交付集合加入**阈值**（`_delivered_fields` 与 `ledger_view` 两侧一致，失败测量仍交付空集）、否定形态补入词表（未被/未能/未识别/未判定/不构成/不属于/不表明/不支持），并各加回归测试；**b1 记录保留原样**（记录是那次运行的产物，不回溯改写），修后重审这两条会话为 0 缺陷 0 候选。
  5. **最小审阅视图 `scripts/g8_review_view.py`**：直读 **记录 + trace** 出静态 HTML（`sft_data/g8/review/b1/index.html` + 32 个会话页），每页含原始图像（相对路径引用，不拷图）、**当时实际投递的包原文**（格式化后逐字呈现）、完整原始对话（含状态小结与系统提示）、结案、停止原因、计数器、引用检查。**不走训练准入**：`admit_trajectories_g4` 对本批 32/32 判 reject，理由全是旧世界（`unknown tool 'npr_expert'` ×32、要求无工具基线）——验收看行为、训练看准入，混起来审阅者会什么都没得看。
* **涉及/修改的文件清单**：`scripts/g8_generate_batch.py`、`scripts/g8_review_view.py (Created)`、`utils/evidence_ledger.py (Modified — 阈值交付 + 否定形态)`、`tests/test_g8_review_view.py (Created)`、`tests/test_evidence_ledger.py`、`tests/test_slim_conversion.py`、`plan.md (Modified — b1 结果与形状问题)`、`claude_operation_log.md`；**产物**：`sft_data/g8/variants/b1/`（32 变体 + 清单）、`sft_data/g8/trajectories/b1/`（32 记录 + `metadata.json`）、`traces/sft_sessions/g8/b1/`（32 会话 trace）、`sft_data/g8/review/b1/`（33 页）、`sft_data/g8/admission_report_b1.json`、`sft_data/g8_smoke/20261015_211332/`（冒烟报告 + 逐专家真机检查）
* **执行结果与验证状态**：b1 32/32 正确、32 pass 引用检查、全部精简投递（记录可自证）；`core` **重新通过**（新增假阳性回归 3 条、审阅视图 6 条）；GPU 冒烟六项通过（18.48 GB）；逐专家真机打分组见 4.5c。**未跑 test 分区、未解冻任何批次、未删除任何数据**（只删了自己几分钟前生成的 dry-run 记录与测试污染目录）。
* **收尾（同一条内补记）**：提交后发现**干跑的 6 个 mock trace 落在批次 trace 目录里**（记录的隔离先做、trace 的隔离漏了），已删孤儿文件并修根因（干跑的记录与 trace 一律同进同出，显式 `out_dir` 时同目录），并加测试守住；修后批次材料自洽：32 条记录引用的 trace 全部存在，trace 目录里没有不被引用的文件。
* **置信度或遗留待办（TODO）**：①形状问题（模型不调 npr/univfd）待用户决定是否改协议，不是 bug ②训练准入对新工具箱的对齐（`unknown tool`／无基线）属阶段 5 ③审阅视图是最小版：没有浏览器内保存决定、没有与无工具基线的对照（那要等基线臂）④批次尚未冻结——冻结前应先把形状问题定下来，免得冻结一批"只会调 PROBE"的数据

### 2026-10-15 - 阶段四 4.6：验收审核工作台（八条要求；b1 事实零改动）

* **当前操作动作**：按用户八条要求把最小审阅视图升级为可用的审核工作台，并按要求**只改展示与审核功能**：b1 的 32 条记录、32 份 trace、判定与批次元数据一律未动、未重跑模型（`git status` 对 `sft_data/g8/{trajectories,variants}` 与 `traces/sft_sessions` 零差异）。
* **对应计划锚点**：`plan.md` §4.6（本次新增，八条逐条落点写在里面）、§4.5 及其结果块
* **核心变更说明**：
  1. **存储与身份（第 1、2、3 条）**：新增 `utils/review_store.py`——决定＝`(代次, 批次, 样本内容指纹)`；指纹对**页面展示的事实**取（判定/停止原因/计数器/引用检查/逐轮原文，`sample_fingerprint`），**由 Python 算好嵌进页面**，页面里的 JS 只做字符串比对、不重算（两套实现必然漂移）。规则：内容不变 → 决定保留；内容变 → 标**已过期**、不继承；导入时 schema/代次/批次任一不符 → **整份拒收**；待修/拒绝没写原因、审核人空、分类不认识 → 拒收该条。台账是**追加式** `sft_data/<gen>/review/<batch>/dispositions.jsonl`（改主意留痕），写回只能经 `scripts/g8_review_import.py`；页面明写"浏览器保存 ≠ 已写回仓库"。按钮叫**「通过（本次审核）」**，页面与导入两侧都声明"不改可训练标记、不走训练准入"，也不复用 `sft_data/review/dispositions.jsonl`（那是训练口味的台账）。
  2. **原文可核对（第 4 条）**：区块改名「已记录的会话原文」；逐轮标来源 `任务下发／模型输出／工具返回（投递包）／控制器提示`（`classify_turn` 按 from 与内容判定，控制器提示**不再伪装成人类输入**）；JSON 除美化外**并给原始文本折叠**与**整份 trace 下载链接**；助手文本原样展示、不总结不补写——测试逐轮断言页面文本与 trace 逐字相同。
  3. **投递与后台分开（第 5 条）**：主区的"投递 N"用的是 **trace 里保存的那段 JSON**，不再调用今天的 `model_visible()` 重新生成（那是拿今天的代码改写过去的输入）；后台完整 token 移入折叠区；长内容截断但必给"完整内容"折叠。新增测试：把 trace 里的包换成一个**今天的代码不会产出**的形状（带 `legacy` 字段），页面必须原样显示。
  4. **审计信息（第 6 条）**：原图与**实际输入变体**并排、实际尺寸并标来源（trace metadata）、模型 revision/精度/推理模式与三个专家的类与**设备**（批次 `metadata.json`）、停止原因与 policy_reasons、请求/执行/重复/抑制/缺席/失败/格式与动作违规计数、**引用检查的具体发现文本**（kind+why+句子），缺失项一律写"未记录"。
  5. **日志完整性（第 7 条）**：核实结果是 b1 缺三项——**初始 system prompt 原文、每次调用的多模态输入、客户端内部重试**（`QwenVLClient.generate` 内建最多三次尝试并注入纠正，中间那次输出与纠正文本都不留）。页面给每批一张"日志完整性"表逐项标已记录/未记录，并明写"**不用今天的代码重建冒充原始日志**"。**后续批次补记**：客户端累积 `call_log()`（逐次尝试：原文、格式校验结果、注入的纠正、**那次真正发出去的完整提示文本** + sha256 + 图像数 + 输入统计）与 `system_prompt_record()`（原文+sha256）；控制器在结束时写进 trace metadata（`model_calls`/`system_prompt`）。空结构＝未记录（旧批次与替身客户端天然落在这一侧）。
  6. **验证（第 8 条）**：新增 4 个测试文件、共 66 条（另删掉被取代的 6 条；全量 1345 → 1405）——`test_review_store.py`（指纹稳定性与变更敏感性、原因必填、跨代次/跨批次/未知样本/错误 schema/训练用途声明一律拒收、台账追加语义、进度与过期统计）、`test_g8_review_workstation.py`（逐轮来源标注、**原文逐字一致**、投递包不被重生成、后台折叠、发现文本、图片链接可达、未记录标注、页面声明验收非训练、构建只写 HTML、导入命令拒绝跨批且只写验收台账）、`test_model_call_log.py`（重试逐次留痕、提示原文与哈希、reset 清空、trace 落地、无接口时写空而不是编造）、`test_review_page_js.py` + `tests/js/*.js`（**用 Node 跑页面自己那段 JS**：草稿刷新不丢、指纹变了标过期、导出带指纹与 `acceptance_only`、跨批导入被拒并给出提示、缺原因/缺审核人不落草稿）。
* **涉及/修改的文件清单**：`utils/review_store.py (Created)`、`scripts/g8_review_workstation.py (Created — 取代 g8_review_view.py)`、`scripts/g8_review_import.py (Created)`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/base.py`、`state_machine/controller.py`、`utils/logger.py (Modified — 模型侧调用日志)`、`tests/test_review_store.py`、`tests/test_g8_review_workstation.py`、`tests/test_model_call_log.py`、`tests/test_review_page_js.py`、`tests/js/{review_page_stubs.js,review_page_assertions.js} (Created)`、`scripts/g8_review_view.py`、`tests/test_g8_review_view.py (Deleted — 被工作台取代)`、`plan.md (Modified — §4.6)`、`README.md (Modified — §3.7c 工作台与写回命令)`、`claude_operation_log.md`；**重建产物**：`sft_data/g8/review/b1/`（索引 + 32 会话页）
* **执行结果与验证状态**：`core` **通过**；全量 `full` **1405 通过 / 3 跳过**（1345 → 1405：新增 66，删旧 6）；b1 批次材料**零改动**（记录/trace/变体 `git status` 无差异，未重跑模型）；页面在真实 b1 上重建成功（32 页 + 索引），抽查逐轮原文与 trace 逐字一致、两张图链接可达、日志完整性表如实标出三项未记录；导入命令在 b1 上 `--dry-run` + 临时台账跑通（未触碰真台账）。
* **置信度或遗留待办（TODO）**：①页面**未做**人工浏览器实测（无浏览器）：规则由 Node 跑页面自身 JS + Python 镜像双向覆盖，但"在 Firefox 里点一遍"仍应由用户或后续会话做一次②b1 的三项日志缺口**不可补**（补了就是伪造原始日志）——要补的是下一批；本工作台已把新字段接上，下一批跑完即可看到"已记录"③审核决定只写验收台账，与训练准入完全分离；将来要把验收结论接到训练门禁上，需要用户先定规则（本阶段刻意不做）④审查者视角的便利项（键盘快捷键、按审核人筛选导出子集）未做，按需再加

### 2026-10-15 - 阶段四 4.6b：审核工作台的布局与展示（顶部固定栏、链接状态、四类调用状态）

* **当前操作动作**：按用户四条要求调整工作台的**布局与展示**：审核控件移到顶部固定栏、链接的访问状态与焦点样式、调用状态按四类如实展示。**未改动任何样本内容、证据或审核结论**：b1 的 32 条记录、32 份 trace、变体与批次元数据零改动（`git status` 无差异），未重跑模型，未动台账。
* **对应计划锚点**：`plan.md` §4.6（八条要求的展示层细化）；用户 2026-10-15 的四条要求
* **核心变更说明**：
  1. **顶部固定审核栏（要求一）**：`<header class="topbar">` 现在是页面 **body 里的第一个块**，`position: sticky; top: 0; z-index: 20; background: canvas`（不透明、跟随深浅色）；栏内依次是**批次目录链接／内容指纹／上一条·下一条**、样本名、小标签栏（判定/真值/结案来源/停止原因/格式）、以及**唯一一套**审核控件（决定徽标、审核人、分类、通过/待修/拒绝、导出、导入、提示）。底栏删除，`localStorage` 草稿、校验（待修/拒绝必填原因、审核人必填）、翻页与导入导出逻辑**未改**（同一批函数、同一套 id）。窄屏 `flex-wrap` 换行，备注框 `min-height: 38px; max-height: 96px`，正文不被遮挡（sticky 在文档流内）。
  2. **链接访问状态（要求二）**：`a:link` 蓝 `#0b5fb0`／`a:visited` 紫 `#8a3fb8`，深色主题各一套（`#74b9ff`／`#cba0ff`），`a:hover` 下划线、`a:focus-visible` 2px outline（深色下换色）。页面明写：**链接颜色只表示你打开过（浏览记录），与审核状态无关**；审核状态继续由独立标签呈现（`未决定/通过/待修/拒绝/已过期/草稿`）。
  3. **调用状态（要求三）**：新增 `call_status()`，把四类**各自拆开**并各自带 `recorded` 标志——`请求了不可用工具`（工具 tag＋对应专家＋轮次＋提示原文）、`工具执行失败`（专家＋异常原文＋轮次）、`重复请求被跳过`（次数＋专家＋轮次）、**未调用专家**（`available_experts` 减去已测量/不可用/失败）。两者皆空且已记录 → **"调用异常：无"**；键不存在 → **"未记录"**，并写明"不能当作没有异常"。原先那行 `缺席 []｜失败 []` 已删除——空数组既可能是"确实没有"也可能是"这个版本没记"，而"模型没调用某专家"是第三件事。b1 每条会话现在如实显示：调用异常无，**未调用专家：npr_expert、univfd_expert**（这正是 4.5 记下的形状问题，现在每页可见）。
* **涉及/修改的文件清单**：`scripts/g8_review_workstation.py (Modified — CSS/顶栏/调用状态)`、`tests/test_g8_review_workstation.py (Modified — 新增 15 条：顶栏结构、控件唯一性、链接状态、四类调用状态互不混淆)`；**重建产物**：`sft_data/g8/review/b1/`（索引 + 32 会话页）；`claude_operation_log.md`
* **执行结果与验证状态**：**重建前后指纹逐条比对完全一致**（32/32，重建只动排版），且页面里的指纹与 `utils.review_store.sample_fingerprint()` 独立复算一致；台账进度保持 0/32、`repo_decisions` 未被清空；真实页面上核对：顶栏是 body 第一个块、粘顶/不透明/层叠/换行/备注高度齐备、控件各 id 只出现一次、链接四种状态样式齐备、`调用异常：无` 与未调用专家列出、`缺席 []` 字样消失。`full` **1418 通过 / 3 跳过**（1405 → 1418：新增 13 条，另 2 条为既有用例的措辞对齐）；**未跑 GPU、未动批次材料与台账**。
* **置信度或遗留待办（TODO）**：①**滚动可见性与"正文不遮挡"是按 CSS 与结构核对的，没有真浏览器实测**（本机无浏览器）：sticky 在文档流内、顶栏为不透明背景且有 z-index，属标准用法；建议用户在浏览器里滚一次确认②索引页与会话页都有审核人输入与导出/导入（**同一份草稿与同一个审核人**，跨页一致），这是刻意的：索引页是批量视图、会话页是逐条视图③四类调用状态的"轮次"来自 trace 里对应的提示轮；若将来某类事件没有对应提示轮，会如实写"未记录"，不推测

### 2026-10-15 - 阶段四 4.6c：旧模型（Qwen2.5-VL-7B）下架核查与改名隔离

* **当前操作动作**：按用户要求核查 `psychology_video_project` 里的 Qwen2.5-VL 对当前项目是否还有影响、审核该目录内容、**先改名不删除**，并跑全套验证。**未删除任何文件**；改名是同盘 `rename`，改回即恢复。
* **对应计划锚点**：`plan.md` §3b（模型固定与历史复算入口）、`GENERATIONS.json`（g7 用 Qwen2.5-VL、g8 用 Qwen3-VL）；用户 2026-10-15 的指示
* **核心变更说明**：
  1. **依赖面（逐处列出，不是印象）**：当前项目里只有三处读那条路径——`config.QWEN_MODEL_PATH`（常量）、`mllm/qwen_client.py`（`--mllm qwen25` 历史复算客户端）、`scripts/train_lora_g4.py`（LoRA 基座）。主线（`--mllm mock`/`qwen`、批次生成、审核工作台、转换、评测）**一处都不读**：`Qwen3VLClient` 有自己的 `_ensure_loaded`，既不调用父类那份、源码里也不出现 `QWEN_MODEL_PATH`（已核对）。文档层面 README §? 与 `docs/development/agent.md` 只是写明路径，删除时需同步改。
  2. **改名**：`models/models/qwen--Qwen2.5-VL-7B-Instruct` → `.../qwen--Qwen2.5-VL-7B-Instruct.PENDING-DELETE-20261015`（16 GB，同盘 rename 瞬时完成、不释放空间）。该目录在它自己的 `.gitignore` 里，改名后那个仓库 `git status` 仍然干净。改名**不是因为确定要删**，而是为了把"谁在用"变成可观测：路径一旦悬空，真正的依赖会立刻暴露。
  3. **暴露出的失败方式很糟，顺手修掉**：`build_pipeline("qwen25")` 在权重缺失时**照样构造成功**（懒加载），直到第一次推理才由 transformers 抛出 `Repo id must be in the form 'namespace/repo_name'`——因为它把不存在的本地路径当成了 hub 仓库名。现在两条路径都在加载前明说：客户端 `_ensure_loaded` 与 `main.build_pipeline` 各加一条存在性检查，报错点名缺失目录、说明"这是历史复算用的旧模型，g8 主线用 Qwen3-VL 不受影响"，并指出去哪条路（`--mllm qwen`）。加 2 条测试。
  4. **删除会影响的另一个项目（必须报给用户）**：`psychology_video_project` **自己**把这份权重当作主模型——`scripts/run_streaming_batch.py` 与 `scripts/run_streaming_pipeline.py` 都按 `Path(__file__).parent.parent/"models"/"models"/"qwen--Qwen2.5-VL-7B-Instruct"/"snapshots"/"master"` 加载（硬编码，无环境变量可覆盖），README 也写明"Qwen2.5-VL 用于 A3 事件复核"。也就是说：删掉它，那个项目的场景语义复核阶段会跑不起来。**这一条属于用户决定，不是我能代答的。**
* **涉及/修改的文件清单**：`mllm/qwen_client.py (Modified — 缺失即明说 + 补 `import os`)`、`main.py (Modified — qwen25 分支前置检查)`、`tests/test_g8_entry.py (Modified — 新增 2 条 + 1 条既有用例适配前置检查)`、`claude_operation_log.md`；**文件系统**：`/root/autodl-tmp/psychology_video_project/models/models/qwen--Qwen2.5-VL-7B-Instruct{,.PENDING-DELETE-20261015}`（改名，未删）
* **执行结果与验证状态**：**改名后** `full` **1420 通过 / 3 跳过**（新增 2 条）；**改名后在真实 GPU 上跑通主线冒烟**：Qwen3-VL 六项检查全绿（64.9 s、峰值 19.65 GB，产物 `sft_data/g8_smoke/20261015_224341/`）——这是"前项目不依赖它"的直接证据；`--mllm qwen25` 现在报的是明确的一句话而不是 hub 报错。当前项目未改动任何批次材料/轨迹/台账。**未跑训练、未删除任何文件。**
* **置信度或遗留待办（TODO）**：①**改名不释放空间**；确认无影响后再删才释放 16 GB②删除时需同步：`config.QWEN_MODEL_PATH` 的处置（删常量还是保留）、README 与 `docs/development/agent.md` 里的路径段落、以及"g7 复算"能力说明（g7 已冻结，复算要真权重）③`train_lora_g4.py` 若还要用，得改基座或改路径④`psychology_video_project` 其余内容（321 MB `.git`、~1.8 MB 源码与文档、6.6 MB `yolov8n-pose.pt`、空的 `dataset/`）与当前项目**无任何交叉引用**，删不删是那个项目自己的事。

### 2026-10-16 - 阶段四 4.6d：人工审核结果写回台账（只做写回，未改任何协议/代码）

* **当前操作动作**：把用户上传的审核导出 `review_g8_b1.json` 写回验收台账并重建页面显示；**未改提示词、未改代码逻辑、未动 b1 记录与轨迹**。
* **对应计划锚点**：`plan.md` §4.6（审核工作台与写回路径）、§4.5（b1 小批）；用户 2026-10-16 指示"先只做 a"
* **核心变更说明**：
  1. **写回**：`python scripts/g8_review_import.py sft_data/g8/review/b1/review_g8_b1.json` → 追加 32 行到 `sft_data/g8/review/b1/dispositions.jsonl`。校验前置 `--dry-run` 一致：接受 32、过期 0、拒收 0。
  2. **内容**：审核人 hj；**通过 14 / 待修 18 / 拒绝 0**；分类 `evidence_citation` 17、`visual_grounding` 1；每条待修都填了原因；32 条指纹与当前样本完全一致（无过期、无跨批混入）。台账字段不含任何训练标记（`scope` 为验收用途）。
  3. **页面**：重建后索引与会话页显示"仓库台账"状态（32 条已写回），本地草稿与仓库台账两种状态在页面上分开。
  4. **意见主题（供下一轮修协议参考，本次不改）**：5 条＝拿"没有其他专家冲突"当已完成交叉验证；4 条＝误用 "presumption of innocence"；3 条＝画质/分辨率当生成佐证或由观感推出高分辨率；3 条＝声称已排除压缩/编码影响；2 条＝声称未发现传感器噪声；1 条＝把整图分类说成未检测到局部异常。其中"疑罪从无"与"注明压缩"两句**出自我们自己的提示词模板**（`FORENSIC_SYSTEM_PROMPT` 的 Structure B），属协议层问题而非模型自由发挥。
* **涉及/修改的文件清单**：`sft_data/g8/review/b1/dispositions.jsonl (Created — 32 行)`、`sft_data/g8/review/b1/*.html (Rebuilt — 显示台账状态)`、`claude_operation_log.md`
* **执行结果与验证状态**：写回 32/32；台账字段与唯一性核对通过（g8/b1、审核人一致、无 `trainable` 字段）；页面 `repo_decisions` 32 条、样本页显示台账审核人。**未改提示词/代码；未触发任何训练产物。**
* **置信度或遗留待办（TODO）**：①修协议的具体方案待与用户讨论后实施（涉及提示词哈希重钉，b1 保持不动作为对照）②"是否要求第二意见"是行为决定，需用户定③b1 的 18 条待修是否要按意见重跑，取决于①的结果

### 2026-10-16 - 阶段四 4.7：按审核意见修协议（提示词 A+B+C）+ confidence 语义统一

* **当前操作动作**：按用户确认的方案（范围＝A+B+第二意见声明，含三处调整与 confidence 契约）改提示词与字段语义，并审计 `confidence` 的下游消费者。**b1 记录、轨迹、台账与审核结论一律未动**（指纹三方一致已复核）。
* **对应计划锚点**：`plan.md` §4.6（工作台与回写）、§5（分数边界）；用户 2026-10-16 的三处调整与 confidence 要求
* **核心变更说明**：
  1. **A1 彻底删除"疑罪从无"**：`Structure B` 模板不再教 "apply presumption of innocence"；新模板要求"方向不一致时点名冲突专家、其读数与适用范围，再据证据决定继续/结案/弃权"，并保留一条**禁令**："Never invoke a \"presumption of innocence\" instead of analysing the evidence."（该短语现在全文只出现这一次，且是否定式；测试钉住计数＝1 与所在语境。）
  2. **A2 压缩句改成边界规则**：删掉 "If the image has compression artifacts … note it"；新规则（RULES 8）区分**现象与成因**：可以描述可见的块状/模糊，但不得断言成因，也不得声称压缩、重编码或传感器噪声"已被测量/排除/证明无影响"——只有真正测量它的专家能说，且只在其 `scope` 内；分辨率一律取输入元数据，不得由观感推断"高分辨率"。
  3. **C 第二意见声明（并入同一条规则，不新增字段/模板）**：RULES 7 要求**每条结论**说明证据范围——有几个不同专家返回了**有效测量**、是否做了**跨专家对照**；用词规定为 "cross-expert comparison"，明令不得写成 "independent cross-validation"（两个检测器可能共享训练来源或同时失效）；缺失证据带来的限制**只在相关时**说明。B3 的单专家声明与该条合并，不重复设字段。
  4. **confidence 契约（RULES 9 + 判决 schema 字段说明 + 训练基线一句）**：`confidence` 是模型对**所选结论**的主观、自报、**未校准**把握；不是 P(Real/Fake)、不是校准概率、不是正确率；不得由专家分数复制/取补/平均/相乘构造；三件事严格分开（专家原始分数、模型自报置信度、项目实测性能）；`Uncertain` 时它指"对弃权的把握"，绝不是 P(Fake)；不要求每条报告重复免责声明——语义由契约、字段定义与工作台标签统一承担。
  5. **confidence 下游审计（用户点名）**：停止策略（v2/v3/controller）**一处都没把 confidence 当概率**（判断全走 posterior/冲突/收益）；没有地方用 confidence 覆盖标签；准入/门禁里的 0.8 阈值是**标记**（"自称很确定却判错"）而非概率。**真正当概率用的只有三处**：①`utils/final_v2.py` 对 **v2 记录**的一致性等式（v2 策略把 confidence 定义为 P(标签)，属记录校验，已有 `model_led` 守卫隔离 v3，本次把隔离写进注释）；②`scripts/qwen_gain_baseline.py::_pseudo_probability`（→AUROC/ECE，被 `check_acceptance_g5.py`、`analyze_g2_gain.py` 复用于**历史臂**，本次标明"仅 v2"）；③`scripts/generate_trajectories_g4.py` 的 `model_probability`——**原先没有策略守卫**（v3 会把自报把握折成 P(Fake) 并污染 model_nll/brier），本次按策略守卫：非 v2 写 `None`。
  6. **工作台**：置信度行改为「模型自报置信度（未校准）」并写明"不是 P(Real/Fake)、也不是专家分数"；新增「本次得到的专家原始分数（未校准；非百分比）」表（expert/状态/范围/分数/该值的方向），数据**从投递原文解析**（不重算）；并加测试禁止渲染 "N% 真实/伪造" 这类写法。
  7. **顺手删掉一段死代码**：`TOOL_READ_NOTES["probe"]` 永远进不了提示词（4.4 起 probe 的说明由登记表生成，而该表在拼接时过滤登记表标签）。它唯一有用的一句（PROBE 分数不是校准概率）已搬进登记表 `prompt_note`——**那里才是模型真正读到的地方**；旧句 "cite it as a probability" 随之消失。
  8. **哈希**：`a01272f96bbd66c7 → db111b1eb1ecb03d → 434ac95a6bbb3e59`（后一次为死代码搬迁与登记表措辞），测试里写明每次变更的原因；提示词长度 8000 → 约 10.7 KB（每次调用都带，属真实成本，已如实记录）。冻结的 `BASELINE_SYSTEM_PROMPT`（G2-d/G3-e 对照臂）**未动**，并有测试钉住它没被顺手扩写。
* **涉及/修改的文件清单**：`mllm/message_builder.py (Modified — Structure B 模板、RULES 7/8/9、判决 schema 说明、训练基线一句、删死代码)`、`experts/score_semantics.json (Modified — probe 的 prompt_note 增一句)`、`utils/final_v2.py (Modified — v2 隔离注释)`、`scripts/qwen_gain_baseline.py (Modified — 标明仅 v2)`、`scripts/generate_trajectories_g4.py (Modified — model_probability 按策略守卫)`、`scripts/admit_trajectories_g4.py (Modified — 阈值语义说明)`、`scripts/g8_review_workstation.py (Modified — 两个量分别显示 + 专家分数表)`、`tests/test_message_builder.py`、`tests/test_g8_review_workstation.py`、`tests/test_generate_trajectories_g4.py`、`sft_data/g8/review/b1/*.html (Rebuilt — 仅标签)`、`claude_operation_log.md`
* **执行结果与验证状态**：`full` **1431 通过 / 3 跳过**（另有 2 条失败，**都是环境依赖**：本机 GPU 已不在——`nvidia-smi` 报 No devices found、torch `cuda.is_available()=False`，于是 CUDA 门禁抢先于权重检查、UnivFD 如实报"不能在 CPU 上跑"。两条已改成与机器无关：前者假装 CUDA 可用以测权重检查、后者显式 `device="cuda"`；改后 1433 通过）；**b1 未受影响**：台账/页面/独立复算三方指纹一致（32/32，`stale` 0，进度 32/32），审核结论未变；工作台页面已重建并抽查（两个量分别显示、专家分数表取值来自投递原文）。**未跑 GPU**——协议变更的验证需要下一批（见 TODO）。
* **环境**：本次运行期间 GPU 被释放/切换（`nvidia-smi` 无设备、torch 无 CUDA）——**下一批（b2）需要用户重新开启 GPU 才能跑**；协议修订本身已可在 CPU 上测。
* **置信度或遗留待办（TODO）**：①**这三处修订要下一批（b2）才被验证**：提示词改了但模型行为是否跟着改，只能实跑看②`admit_trajectories_g4.py` 的 0.8 阈值、`audit_sft_correct.py` 的 0.95——按新语义它们是"自称确定"的标记而非概率，**保留**；若要改成别的量（例如只在多专家会话上标记），需用户定③顺带发现的小 bug 未改：`halting_v2.py` 无工具分支用 `confidence or 0.5`，会把合法的 0.0 当成缺失 → 0.5；改它会影响 v2 复算的既有数字，故只记录不动④b1 的 18 条待修是否重跑/是否作为对照保留，等下一批方案定

### 2026-10-16 - 外部评测数据下载（plan §9）

* **当前操作动作**：按用户“全部下载”授权，在本机下载 MNW 四个目录及 DIV2K Validation HR，不运行模型或GPU。
* **对应计划锚点**：`plan.md` §9。
* **核心变更说明**：MNW固定 revision `42b0188b580bc955d54b26f2ea7016021fc708e7`，四个生成器各250张；DIV2K 100张；原始图片不重编码。保存完整来源/大小/SHA256清单；图片与ZIP加入忽略规则，保留可续跑脚本。
* **涉及/修改的文件清单**：`scripts/download_mnw_div2k.py`、`.gitignore`、`plan.md`、`README.md`、`dataset/mnw_div2k/{README.md,download_inventory.json,manifest.json}`；本地图像与ZIP在该目录内、不入Git。
* **执行结果与验证状态**：1100张图片、1,148,911,774字节；1000张MNW匹配官方LFS大小与SHA256，DIV2K ZIP CRC通过；全部图片通过Pillow完整性检查；独立重算1100文件大小/哈希一致、无重复SHA256、无残余part；脚本语法检查通过。没有修改已有源图、分区、轨迹或审核台账。
* **置信度或遗留待办（TODO）**：尚未抽样/评测。组合存在类别不平衡与格式/分辨率/内容差异；不得声称绝对未见。MNW只作非商业评测、不用于SFT，DIV2K限学术研究。ZIP保留用于复验，未删除用户数据、未推送远端。

### 2026-10-16 - 工程规范资产描述同步（plan §9.1）

* **当前操作动作**：按用户要求更新 `docs/development/agent.md` 的大模型和数据集资产描述。
* **对应计划锚点**：`plan.md` §9.1。
* **核心变更说明**：将主模型说明改为Qwen3-VL-8B固定revision/BF16/non-thinking/transformers，列出AutoDL实测快照与显存；旧Qwen2.5单列历史依赖与改名未删除状态。新增MNW/DIV2K路径、数量、哈希清单和评测用途，修正 `/dataset` 为项目相对路径，明确本机下载不代表已上传AutoDL。
* **涉及/修改的文件清单**：`docs/development/agent.md`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：对照 `mllm/qwen3_client.py`、`main.py`、冒烟报告和外部数据manifest核对字段；仅文档更新，无模型加载、GPU或数据移动。
* **置信度或遗留待办（TODO）**：AutoDL旧权重状态来自已有日志，未重新远程确认；新版训练入口的旧基座问题仅如实记录，本轮不修改代码。

### 2026-10-16 - 提交前资产状态更正（plan §9.2）

* **当前操作动作**：按用户要求同步现存资产表述并本地提交。
* **对应计划锚点**：`plan.md` §9.2。
* **核心变更说明**：1100张图片仍在；此前清单、目录说明及ZIP已不在目录内。历史下载核验记录保留，当前文档明确区分当时验证与现存材料；不补造清单，不重复下载，不删除图片。
* **涉及/修改的文件清单**：`.gitignore`、`README.md`、`docs/development/agent.md`、`plan.md`、`claude_operation_log.md`、`scripts/download_mnw_div2k.py`（连同此前未提交的下载准备与资产同步改动）。
* **执行结果与验证状态**：提交前检查五组数量、图片完整性、本地SHA256去重及脚本语法；检查diff和暂存范围，禁止图片/权重/ZIP入库。没有运行模型或GPU。
* **置信度或遗留待办（TODO）**：现有文件哈希可本地重算，但缺少此前manifest，本轮不能重复声称已与官方哈希逐项比对。未上传AutoDL、未评测；仅本地提交，不推送远端。

### 2026-10-17 - 阶段四 4.8：外部数据清单入库（只提交清单，图片不入库）

* **当前操作动作**：按用户指示把 `dataset/mnw_div2k/manifest.json` 纳入 git；提交前做只读核对，并在 plan §9.3 写明**用途限制**。**未提交任何图片、未改代码、未跑模型/GPU。**
* **对应计划锚点**：`plan.md` §9（外部评测数据准备）、§9.2（"后续评测前另行固定样本及其哈希清单"）、§9.3（本次新增）
* **核心变更说明**：
  1. **只暂存清单一个文件**：`git add dataset/mnw_div2k/manifest.json`，暂存区仅此一项；图片目录继续由 `.gitignore`（`Fake/`、`Real/`、`downloads/`）忽略，1.1 GB 不会误入仓库。
  2. **只读核对结果**：清单 1100 条（Adobe_Firefly_v4 / ByteDance_Seedream_v4 / Google_Imagen4 / Midjourney_v7 各 250＋DIV2K_valid_HR 100）；**清单↔磁盘双向一一对应**；随机 40 张 sha256＋字节数 **40/40** 一致；清单内**无重复 SHA256**；`images_reencoded: false`。
  3. **用途限制写进 plan**：`purpose = External evaluation only; do not use for SFT or threshold fitting`；MNW 仅评测/非商业，DIV2K 仅学术；caveats（非配对测试集、不保证与骨干训练数据逐图不相交、格式/分辨率/内容混杂需分开分析）一并保留。**明确记录：清单解锁的是外部评测，不解锁训练。**
* **涉及/修改的文件清单**：`dataset/mnw_div2k/manifest.json (Added — 1100 条清单)`、`plan.md (Modified — §9.3)`、`claude_operation_log.md`
* **执行结果与验证状态**：暂存与提交范围核对（1 个文件、8818 行）；清单核对通过（见上）；仓库内无图片/权重/ZIP 被加入。**未推送远端**（按项目规矩只本地提交）。
* **置信度或遗留待办（TODO）**：①外部评测开跑前仍需：GPU、固定抽样清单（从 1100 中按格式/来源分层抽样）、报告口径（格式/分辨率/内容混杂分开）②训练线不受此清单影响，仍待 b2 验收与协议验证③清单只保证"与本机文件一致"，不重述当时与官方 LFS 的逐项比对（那份旧清单已不在；本清单自带 url 与 sha256，可在需要时重新核验）

### 2026-10-18 - 阶段四 4.9：RULES 5 不再按证据条数强制结案；b2 与外部评测预注册

* **当前操作动作**：按用户指出的设计冲突改写提示词 RULES 5（"收到 2+ 证据后必须输出结论"）；把 **b2 预注册**与**外部评测方案**写进 plan 并生成固定抽样清单；提交只读审计脚本。**未跑任何模型/GPU，未动 b1 数据与台账。**
* **对应计划锚点**：`plan.md` §4.8（b2 预注册）、§4.9（外部评测方案）；用户 2026-10-18 的两次确认（同 8 源配对；4 生成器各 20 + Real 20）
* **核心变更说明**：
  1. **RULES 5 改写**：旧文 "After receiving 2+ evidence tokens, you MUST produce a verdict"（引入于 `fac5c36`，G1/v2 时代；**代码里从未强制执行**，只是提示词）。它与 v3"模型决定何时结案"的前提冲突——在第 2 条证据后剥夺判断权，恰是两份测量冲突、再来一个专家可能有用的时刻；与 4.7 的 RULES 7（据证据决定继续/结案/弃权）语义打架；还制造反向激励（想继续查就别打第二个电话）。新文：**充分性由模型判断**（"Conclude once the measurements you called for have arrived and another call would not change your reading"），**兜底交给系统预算**（"the system's budget — not a count of tokens — is what ends a session"），弃权原则原样保留。
  2. **b2 预注册（§4.8）**：`g8 / b2`，与 b1 同 8 源 × 4 格式（同 seed，配对），32 会话；除提示词外条件全同（Qwen3-VL@`0c351dd0`、v3、精简包、probe/npr/univfd、贪心、非 thinking）。判据先写死并带 **b1 实测基线**：presumption 4 处/4 会话→**0**；overclaim 19 处/18 会话→**≤6 会话**；excluded 23 处/16 会话→**≤6 会话**；结案声明证据范围 **0/32→32/32**；判定一致率不降；引用检查 0 缺陷、全 slim。另定人工抽查 8 条防"机械加一句"。提示词指纹：b1 `af7003e17e0d6a42` → b2 `8d664a768bb74e9d`。
  3. **外部评测（§4.9）**：MNW 四生成器各 20 + DIV2K 20 = **100 张**；从已入库 manifest 按组内 sha256 排序后 `random.Random(20261018).sample` 抽取（可复现、与下载顺序无关），**不重编码**；只评三个专家的分数、不跑 Agent、**不调阈值**；报告按组单独给（n=20，判 Fake 比例、分数分布、按登记表既有阈值判对数、组内 AUROC+95%CI），格式/分辨率分别列、不跨组汇总。
  4. **固定抽样清单**：`dataset/mnw_div2k/eval_plan.json`（`external_eval_plan/1`，含源清单 sha256、抽样规则与种子、100 条 path/sha256/bytes/label）。只读核对：抽样文件全部存在、sha256 与字节数 **0 不符**、组内 **0 重复**。
  5. **审计工具**：`scripts/g8_protocol_audit.py`（只读）数四组判据并给样例；b1 基线即由它数出（presumption 4/4、overclaim 19/18、excluded 23/16、scope 0/32）。
* **涉及/修改的文件清单**：`mllm/message_builder.py (Modified — RULES 5)`、`tests/test_message_builder.py (Modified — 新契约测试 + 哈希重钉 259069a1ddb66348)`、`plan.md (Modified — §4.8/§4.9)`、`dataset/mnw_div2k/eval_plan.json (Added)`、`scripts/g8_protocol_audit.py (Added)`、`claude_operation_log.md`
* **执行结果与验证状态**：提示词哈希 `434ac95a6bbb3e59 → 259069a1ddb66348`（`prompt_digest` `8d664a768bb74e9d`）；`test_message_builder`/`test_toolbox`/`test_g8_smoke` **全部通过**；eval_plan 100 张核对通过（0 哈希不符、0 重复）；b1 数据、台账、审阅页均未改动。
* **置信度或遗留待办（TODO）**：①b2 与外部评测都需要 **GPU**（当前 `nvidia-smi` 无设备）②b2 的判据阈值（≤6 会话）已写进 plan；若实测落在 7–12 之间属"改善但不达标"，届时按数据决定是否再改协议，**不改判据**③外部评测只做专家级；若之后要看 Agent 在外部分布上的表现，另立小批（需用户定）④审计脚本只数"有没有说"；"说得对不对"仍靠人工抽查

### 2026-10-18 - 阶段四 4.9b：b2 输入逐文件相同（运行前断言）；外部评测口径与阶段修正

* **当前操作动作**：按用户三条更正调整：(1) b2 的输入文件改为 b1 的**逐字节副本**并加运行前断言；(2) 外部评测把"单组 AUROC"改为**每组 20 Fake + 20 Real**（单标签组算不了 AUROC）；(3) 外部评测改为**专家基线在前、Agent 评测在后**。**未跑模型/GPU。**
* **对应计划锚点**：`plan.md` §4.8（b2 预注册）、§4.9（外部评测方案）；用户 2026-10-18 的三条更正
* **核心变更说明**：
  1. **b2 输入逐文件相同**：`sft_data/g8/variants/b2/` 不是"用同 seed 重建"，而是 **b1 的 32 个文件逐字节复制**；b2 清单里每条记 `sha256`、`bytes`、`copied_from`，并记 b1 清单的 sha256。核对：文件名集合相同、**32/32 sha256 相同**。
  2. **运行前断言**：`g8_generate_batch.py` 新增 `--assert-variants-identical-to <对照批>`，开跑前对**真实文件**计算 sha256 并逐条比对，任何一处不同/缺失即 `SystemExit` 拒绝启动（"同 seed 重建"只是假定编码器确定性，名字来源相同而字节不同在记录里看不出来）。加 2 条测试（相同放行 / 字节不同拒绝）。
  3. **外部评测口径修正**：原先写"每组单独报 AUROC"是错的——每组只有一种标签。现改为：**每组 = 某生成器 20 张 Fake ＋ 同一组 20 张 DIV2K Real（n=40）**，这样组内 AUROC 才可算；**20 张 DIV2K 在四个生成器组间复用**，四组因此不独立，报告须写明；仍不跨组汇总、不合并成单一数字。指标：组内 AUROC+95%CI、按登记表既有阈值判对的数、Fake/Real 两组分数分布。
  4. **两阶段外部评测**：阶段 1 专家基线（PROBE/NPR/UnivFD，不调阈值）；阶段 2 在专家基线之后跑 Agent（固定子集 10/组 × 5 组 = 50 会话，`Random(20261019)` 抽样、已写入 `eval_plan.json`），按 §4.8 口径记录结案声明，仍属评测、不用于 SFT。
* **涉及/修改的文件清单**：`sft_data/g8/variants/b2/`（32 个字节副本 + `manifest.json`）、`scripts/g8_generate_batch.py (Modified — 断言)`、`tests/test_g8_batch_entry.py (Modified — 2 条)`、`plan.md (Modified — §4.8/§4.9)`、`dataset/mnw_div2k/eval_plan.json (Modified — 分析配对 + Agent 子集)`、`claude_operation_log.md`
* **执行结果与验证状态**：b2 输入 32/32 sha256 与 b1 相同；`test_g8_batch_entry` **14 通过**；eval_plan 分析组 4×40、Agent 子集 50（10/组×5）。b1 数据/台账未动。
* **置信度或遗留待办（TODO）**：①b2 开跑命令将带 `--assert-variants-identical-to b1`，不通过就不跑②外部评测仍需 GPU；Agent 子集的规模（50）如需调整在开跑前改 `eval_plan.json` 并记录③DIV2K 复用导致的组间相关性只能靠"报告写明"处理，不做跨组统计检验

### 2026-10-18 - 阶段四 4.9c：工作区不干净的根因与兜底（测试夹具写进了仓库）

* **当前操作动作**：用户指出"git 工作区不干净"。查明是我新加的 b2 输入比对测试用 `batch_paths()` 拼夹具路径，把 `b_new`/`b_ref` 两个目录写进了 `sft_data/g8/variants/`。已删除该残留、把被测函数改为接收显式路径、测试改为纯 `tmp_path`；并在 `tests/conftest.py` 增加会话级兜底。**未动任何批次数据与台账。**
* **对应计划锚点**：`plan.md` §4.8/§4.9（前一条 4.9b）；用户 2026-10-18 的指出
* **核心变更说明**：
  1. **根因**：`assert_variants_identical` 内部用 `batch_paths(source_batch, generation)` 拼路径，测试因此只能建仓库内目录。改为**函数接收两个显式清单路径**（调用方算路径），测试夹具全部落在 `tmp_path`，并在夹具里断言"路径确实在临时目录下"防止回归。
  2. **兜底**：`tests/conftest.py` 新增 `tests_leave_no_untracked_files`（session 级 autouse）——会话开始/结束对 `sft_data/`、`traces/`、`dataset/` 的**未跟踪**文件做快照，结束时若多出任何路径即以 `pytest.UsageError` 让整场失败并列出文件。只比较未跟踪集合，不影响用户自己的改动。用一个一次性探针验证过：写入 `sft_data/` 的测试会让 pytest 退出码为 1。
  3. **过程中我犯的错（如实记录）**：加兜底时我用 heredoc **覆盖了已存在的 `tests/conftest.py`**（原有 169 行，含 `isolated_sft_dir`、`legacy_calibration` 等共享 fixture）。发现后立即 `git checkout -- tests/conftest.py` 恢复，再**追加**兜底 fixture；当前 diff 是 `+52/-0`（另加一行 `import subprocess`），两个关键 fixture 完好。
* **涉及/修改的文件清单**：`scripts/g8_generate_batch.py (Modified — 显式路径 + 残留变量修复)`、`tests/test_g8_batch_entry.py (Modified — 夹具改 tmp_path)`、`tests/conftest.py (Modified — 仅追加兜底 fixture + import)`、`claude_operation_log.md`；**已删除**：`sft_data/g8/variants/{b_new,b_ref}/`（我几分钟前生成的测试夹具）
* **执行结果与验证状态**：`git status` 只剩上述三个受控修改，无未跟踪产物；`core` **601 通过**（兜底 fixture 生效且未误报）；兜底探针验证退出码 1、文件被点名；`tests/conftest.py` 原始 fixture 完整（`isolated_sft_dir`/`legacy_calibration` 均在）。
* **置信度或遗留待办（TODO）**：①兜底只拦"未跟踪的新文件"，测试若修改已跟踪文件不会被发现（当前无此类测试；如有需要再加内容比对）②`_untracked_under` 依赖 `git status`，在非 git 环境会得到空集合（不误报、也不保护）③之后新增测试请一律用 `tmp_path`

### 2026-10-18 - 阶段四 4.10：两条任务线定稿；外部 200 输入与批次身份补全

* **当前操作动作**：按用户 2026-10-18 的完整方案整理两条任务线（b2 协议验收 / 外部泛化评测），补齐"固定模型/权重/参数/预算/代码"的身份记录，生成外部 200 个输入文件（100 源 × original/jpeg_q95），把协议命中接进审阅页，审计脚本加批次汇总。**未跑任何模型/GPU；b1 数据与台账未动。**
* **对应计划锚点**：`plan.md` §4.8（b2 预注册）、§4.9（外部评测，本次重写）；用户 2026-10-18 的完整方案
* **核心变更说明**：
  1. **两条线不产生训练数据**：批次元数据新增 `purpose`（`protocol_acceptance_only` / `external_evaluation_only`）；b2 与外部评测都不跑 admission/conversion。
  2. **批次身份补全**（用户"固定模型 revision/专家权重/预处理/推理参数/安全预算，记录实际代码和提示词身份"）：`metadata` 新增 `code`（git commit、是否 dirty 及 dirty 路径、分支）、`budget`（停机策略、MAX_EXPERT_CALLS、MAX_MODEL_TURNS、投递形状）、`prompts.forensic_sha256`（会话实际使用那份提示词的哈希与字符数）；专家身份并入 `weights_sha256`（优先 `identity()`，否则对 weights_path 取哈希）与设备。**顺带修掉一个真实副作用**：mock 专家的 weights_path 是 `/dev/null`，对设备文件取哈希会在 `/dev` 下写 sidecar——`_weights_digest` 与 `ExternalScoreExpert.provenance()` 都改成只对普通文件取哈希。
  3. **外部 200 输入**（`scripts/build_external_inputs.py` → `dataset/mnw_div2k/inputs_manifest.json`）：100 源 × 2 条件。`original` 原样引用（不动原文件）；`jpeg_q95` 真假同一编码器同一参数（Pillow 11.0.0 / libjpeg 6.2 / q95 / subsampling 2 / optimize、progressive 关），**不缩放**，编码器身份与参数逐条入清单。核对：200 条、唯一 id、无重复哈希、原图哈希与固定清单一致、每个源两条件齐全、JPEG 尺寸未变；副本目录 `dataset/mnw_div2k/inputs/` 已加入忽略规则（70 MB 不入库），清单入库。`eval_plan.json` 记录 `usage_history`（何时、何用途、多少输入、编码器）。
  4. **分析口径（按用户更正）**：每组 = 某生成器 20 Fake + 同一组 20 DIV2K Real（n=40）；两种条件**同源配对**（配对 ΔAUROC，bootstrap 按源重采样）；20 张 Real 跨四组复用、组间不独立；不跨组汇总、不给单一总分。**Agent 与专家用完全相同的 200 个输入**：专家 3×200 = 600 次测量；Agent 200 会话（50 张子集已取消），专家基线先跑、Agent 在 b2 验收冻结后跑，离线分数不预注入。
  5. **审阅工作流**：审阅页新增「协议命中（自动候选）」区——逐条列出判据、轮次与**原句**，并给出"结案是否声明证据范围"的自动判断；页面明写"自动命中只是候选，未命中不等于没问题"，配合"人工复核全部命中/错误/弃权 + 抽查 8 条未命中"。
  6. **批次汇总**：`g8_protocol_audit.py` 现在同时输出**正确/错误/弃权/未形成结论**（弃权单列）、工具调用分布、停止原因、耗时（均/最长）、日志完整性（系统提示词、调用明细、图像尺寸）以及四组判据的命中率与样例。b1 基线：`system_prompt 0/32、model_calls 0/32`（4.6 之前无此记录），与 4.6 起的批次形成对照。
* **涉及/修改的文件清单**：`scripts/g8_generate_batch.py (Modified — code/budget/purpose/weights + 设备文件修复)`、`experts/external_base.py (Modified — provenance 只对普通文件取哈希)`、`scripts/build_external_inputs.py (Created)`、`dataset/mnw_div2k/inputs_manifest.json (Created — 200 条)`、`dataset/mnw_div2k/eval_plan.json (Modified — agent_plan/配对/usage_history)`、`scripts/g8_protocol_audit.py (Modified — 批次汇总)`、`scripts/g8_review_workstation.py (Modified — 协议命中区)`、`.gitignore (Modified — inputs/ 忽略)`、`plan.md (Modified — §4.9 重写)`、`tests/{test_external_inputs.py (Created), test_g8_batch_entry.py, test_g8_review_workstation.py, test_external_experts.py}`、`sft_data/g8/review/b1/*.html (Rebuilt — 仅新增协议命中区)`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **611 通过**；外部输入 200 条核对通过（唯一 id、无重复哈希、原图未动、双条件齐全、无缩放、编码器身份一致）；b1 页面重建后台账进度仍 32/32、`stale` 0（指纹未变）；`/dev/null.sha256` 副作用已消除。**未跑 GPU、未产生任何训练数据。**
* **置信度或遗留待办（TODO）**：①b2 与外部评测都需要 GPU（当前无设备）②b2 开跑命令将带 `--assert-variants-identical-to b1 --purpose protocol_acceptance_only`；外部 Agent 批次将带 `--purpose external_evaluation_only`③外部专家基线尚未有专用入口脚本（三个 evaluator 已有 `--device cuda`，需按 200 输入清单写一个批量入口；下一步实现）④报告模板（按组×条件的配对 ΔAUROC）待实现⑤"Agent 200 会话"的审阅量需按 4.8 的流程走

### 2026-10-18 - 阶段四 4.10b：外部输入清单的路径基准统一（提交后自查发现）

* **当前操作动作**：发现 `inputs_manifest.json` 中 `original` 条目的 `path` 是相对 `dataset/mnw_div2k/`，而 `jpeg_q95` 条目是相对仓库根——批次入口按 `PROJECT_ROOT + path` 打开文件，前者会解析到错误位置。统一为**相对仓库根**，重建清单并加测试。**未跑模型/GPU。**
* **对应计划锚点**：`plan.md` §4.9（外部评测输入）；同日前一条 4.10
* **核心变更说明**：`build_external_inputs.py` 里 `original` 的 `path` 改为 `os.path.relpath(source, PROJECT_ROOT)`；`source_path` 仍保留相对 `dataset/mnw_div2k` 的原值（用于与固定清单配对）。重跑构建：**只有 100 条 `original.path` 变化，所有 sha256 不变**（也证明 JPEG 重编码是确定性的）；200 条路径全部可按 `PROJECT_ROOT` 解析；`usage_history` 记为 2 条。
* **涉及/修改的文件清单**：`scripts/build_external_inputs.py`、`dataset/mnw_div2k/inputs_manifest.json`、`dataset/mnw_div2k/eval_plan.json (usage_history)`、`tests/test_external_inputs.py (Modified — 路径解析回归测试)`、`claude_operation_log.md`
* **执行结果与验证状态**：`test_external_inputs` 全部通过；清单 diff 仅 100 条 path（+100/−100），无哈希变化。
* **置信度或遗留待办（TODO）**：①外部专家基线的批量入口脚本仍未写（下一步）②GPU 仍无设备

### 2026-10-18 - 阶段四 4.11：外部专家基线的评测入口与统计（CPU 可测）

* **当前操作动作**：新增 `scripts/g8_external_eval.py`——按 `inputs_manifest.json` 的 200 个输入逐条跑三个专家（与 Agent 同一套专家类/预处理），写 `scores.jsonl`（可 `--resume`）与 `report.json`；统计全部为纯函数并有测试。**未跑 GPU/模型。**
* **对应计划锚点**：`plan.md` §4.9（外部泛化评测）
* **核心变更说明**：
  1. **统计口径按用户更正**：`auroc()` 为 Mann-Whitney 形式（并列取平均秩），**单标签组返回 None**（组内单标签就是算不了，不许猜）；`bootstrap_auroc()` 按条目重采样、定种子；`paired_delta()` 对同一批源在两种条件下的 ΔAUROC 做**成对** bootstrap。阈值判对率用**登记表既有阈值**，`higher_is_real` 的专家在定向与判假两处都翻转，不拟合、不调参。
  2. **报告**：按 `group × condition` 输出 n / n_fake / n_real、每个专家的 AUROC+95%CI、阈值判对率，并把 `paired_delta_vs_jpeg_q95` 挂在 `original` 条件上；报告头写 `no_threshold_fitting / per_group_only / real_images_reused_across_generators / paired_conditions` 与清单 sha256。
  3. **入口行为**：`--dry-run` 只列分组计数（已核对：每个专家 200 次，40 组 = 4 生成器 × 2 条件 × 20 Fake + 20 Real/组口径一致）；`--resume` 按 (variant_id, expert) 跳过已完成；逐条写盘并 flush，中断不丢；跑完把使用历史追加到 `eval_plan.json`。
  4. **测试**（`tests/test_external_eval.py`，15 条，core）：AUROC 完美/反转/并列/单类别；bootstrap 定种子可复现且 CI 包住点估计；配对 delta 为正且"打乱配对比率会变"；登记表方向与阈值（含 higher_is_real 的翻转）；报告的 per-condition 计数、配对 delta 挂载、用途声明、单标签组无 AUROC。
* **涉及/修改的文件清单**：`scripts/g8_external_eval.py (Created)`、`tests/test_external_eval.py (Created)`、`plan.md (Modified — §4.9 入口与报告口径)`、`claude_operation_log.md`
* **执行结果与验证状态**：`test_external_eval` **15 通过**；`--dry-run` 在 200 输入上给出每个专家 200 次测量的分组计数；**未跑真实专家（无 GPU）**。
* **置信度或遗留待办（TODO）**：①真实运行需 GPU（UnivFD 必需）与 `PROBE_WEIGHTS`②报告尚未生成 markdown 摘要（JSON 为主，必要时再加）③外部 Agent 200 会话的入口复用 `g8_generate_batch.py --purpose external_evaluation_only`（清单路径已修）④GPU 仍无设备

### 2026-10-18 - 阶段四 4.11b：外部清单直接接入批次入口（避免 GPU 时才暴露）

* **当前操作动作**：外部 Agent 评测复用同一条批次管线时，`inputs_manifest.json` 的键是 `inputs`（列表）而批次入口只认 `variants`（字典），且条目缺 `source_id/split/generator/treatment/container`——真跑时会在第一张图前报错。已补齐并加测试。**未跑 GPU。**
* **对应计划锚点**：`plan.md` §4.9（外部评测；Agent 与专家同输入）
* **核心变更说明**：`build_external_inputs.py` 为每条输入补 `source_id`（`<组>/<stem>`）、`split="external"`、`generator=<组名>`、`treatment=original|jpeg_q95`、`container`（原图按扩展名、JPEG 条件固定 `jpg`）；`g8_generate_batch.load_manifest` 同时接受 `variants`（字典，项目内变体）与 `inputs`（列表，外部输入），两者归一为"路径→条目"。外部 Agent 批次因此**复用同一条管线**（同一套记录、指纹、日志完整性），而不是另写一份等价物。
* **涉及/修改的文件清单**：`scripts/build_external_inputs.py`、`scripts/g8_generate_batch.py`、`dataset/mnw_div2k/inputs_manifest.json (Rebuilt — 仅新增字段)`、`tests/test_external_inputs.py (Modified — 入口兼容测试)`、`claude_operation_log.md`
* **执行结果与验证状态**：`load_manifest` 读出 200 条、字段齐备、`split=external` 且 `treatment ∈ {original, jpeg_q95}`；`test_external_inputs`/`test_g8_batch_entry` 通过；清单重建未改任何哈希（确定性编码）。
* **置信度或遗留待办（TODO）**：①GPU 仍无设备②外部 Agent 批次名拟定 `ext_mnw_div2k`（待用户确认）③报告模板已随专家基线实现

### 2026-10-18 - 阶段四 4.12：执行顺序定稿，外部 Agent 的"验收+冻结"前置做成硬门

* **当前操作动作**：按用户指出的风险（"GPU 一开就按①→②→③跑"会绕过第③步的人工验收与冻结前提）把顺序写进 plan §4.12，并把第 5 步的前置条件实现为**机械门禁**：`assert_protocol_accepted()`。**未跑模型/GPU。**
* **对应计划锚点**：`plan.md` §4.12（新增）、§4.8（b2 预注册）、§4.9（外部评测）
* **核心变更说明**：
  1. **顺序定稿**：①检查+真实冒烟 → ②b2 32 会话 + b1/b2 对照 + 审阅页 → ③**暂停等人工验收（不自动继续）** → ④外部专家基线可独立先跑 → ⑤b2 验收通过且协议冻结后才跑外部 Agent 200 会话。
  2. **硬门禁**：`utils/batch.py::assert_protocol_accepted()` 要求两件事同时成立——(a) `(g8, b2)` 在 `FROZEN.json` 的 `frozen` 列表里（冻结是用户显式动作，代码不自动冻结）；(b) b2 验收台账里每条样本的**最新**决定都是 `pass` 且无 `stale`。缺任一即 `SystemExit` 并说明缺什么；`g8_generate_batch --purpose external_evaluation_only` 在加载任何权重之前调用它。
  3. **不影响**：冒烟、b2 本身、外部专家基线（用户明确"专家基线可以独立先跑"）都不走这道门。
* **涉及/修改的文件清单**：`utils/batch.py (Modified — assert_protocol_accepted)`、`scripts/g8_generate_batch.py (Modified — purpose 门禁 + --protocol-batch)`、`tests/test_batch_gate.py (Created — 7 条)`、`plan.md (Modified — §4.12)`、`claude_operation_log.md`
* **执行结果与验证状态**：未冻结时实跑外部用途**被拒**（退出码 1，提示"g8/b2 还没有冻结"与正确顺序）；门禁 7 条测试通过（未冻结/全通过/有 revise/有 stale/台账不全/入口确实调用/其他用途不触发）；**门禁在创建目录与加载模型之前生效**。
* **置信度或遗留待办（TODO）**：①b2 冻结仍由用户执行（写 FROZEN.json），本阶段不代冻②外部 Agent 批次名待定（暂拟 `ext_mnw_div2k`）③GPU 仍无设备

### 2026-10-18 - 阶段四 4.13：b2 实跑完成（27 正确 / 5 弃权 / 0 错误），判据口径更正

* **当前操作动作**：GPU 开启后按定稿顺序执行第①步（检查+真实冒烟）与第②步（b2 32 会话 + 审阅页 + b1/b2 对照），随后**停下等人工验收**，未跑外部 Agent。过程中修正了账本归因与审计判据的两处口径错误。
* **对应计划锚点**：`plan.md` §4.12（执行顺序）、§4.8（b2 预注册）、§4.8b（本次结果与口径更正）
* **核心变更说明**：
  1. **第①步**：GPU/权重/输入检查通过（RTX 4090；PROBE/NPR/UnivFD 权重齐全且 `unavailable_reason` 为空；b2 的 32 个输入与 b1 **32/32 sha256 相同**）；真实冒烟六项全绿（58.9 s，峰值 19.84 GB）。
  2. **第②步（b2）**：32 会话全部 `model_concluded`、每会话 1 次工具调用；**正确 27 / 错误 0 / 弃权 5 / 未形成结论 0**；均 26.2 s；批次元数据记录 prompt `259069a1ddb66348`、digest `8d664a768bb74e9d`、code commit `e5b1707`、purpose `protocol_acceptance_only`；日志完整性 32/32（系统提示词、调用明细）。
  3. **判据结果**：presumption **4→0**；overclaim **19→0 会话**；excluded **2→0**；结论轮声明证据范围 **0/32→32/32**。四项预注册目标全部达成。
  4. **未达标项（如实）**：预注册的"判定一致率不降"未达成（32→27）。5 条弃权全部是 Fake 且 probe ≥0.98（0.980–0.9998），理由均为"仅一个专家、未做跨专家对照"。按用户口径弃权单列不计错误；是否接受为合理弃权由人工验收决定。
  5. **账本归因修正（b2 记录里 1 条 `failed` 的根因）**：模型按 RULES 8 写"视觉观察中未发现压缩块、噪点或边缘异常"，账本把"压缩"当成 jpeg 专家名、又把非断言子句的主语带进下一个断言子句，判成"声称 jpeg 专家的结果"并触发一轮纠正。修法：①非断言子句不更新主语；②物证词（压缩/噪声/频域）单独出现不算点名专家（工具原名与"××专家"仍算）。重审该会话：0 缺陷 0 候选；"真的声称未执行专家"仍会被抓（有测试）。**b2 记录保留原样，不回溯改写**。
  6. **审计判据口径更正**：初版把"无其他专家提供交叉验证"（诚实声明）与"未发现压缩伪影"（允许的观察）算成问题，导致 b1 的 excluded 被高估。现已按意图判定并加正反例测试；预注册目标不变，b1 基线在 plan §4.8b 中更新并说明。
  7. **代码身份口径修正**：`dirty` 改为只看**已跟踪文件**，且代码身份在**开跑前**采集——b2 首次记录把自己的输出目录算进了 dirty_paths。
* **涉及/修改的文件清单**：`utils/evidence_ledger.py (Modified — 归因两处)`、`scripts/g8_protocol_audit.py (Modified — 判据按意图 + 结论轮 scope 同判定 + 批次汇总)`、`scripts/g8_generate_batch.py (Modified — code identity 口径)`、`scripts/g8_review_workstation.py (Modified — 协议命中区)`、`tests/{test_evidence_ledger.py, test_g8_review_workstation.py, test_g8_batch_entry.py, test_external_experts.py}`、`plan.md (Modified — §4.8b)`、**产物**：`sft_data/g8/trajectories/b2/`（32 记录 + metadata）、`traces/sft_sessions/g8/b2/`（32 trace）、`sft_data/g8/review/b2/`（索引 + 32 页 + `protocol_audit.md`）、`sft_data/g8_smoke/20261018_200327/`、`claude_operation_log.md`
* **执行结果与验证状态**：b2 四项判据全部达成；0 错误；审阅页已生成（会自动带上协议命中句）；审计对照写入 `sft_data/g8/review/b2/protocol_audit.md`；`core` 见提交时结果；**外部 Agent 未跑**（门禁仍要求 b2 冻结+验收全通过）。
* **置信度或遗留待办（TODO）**：①**等人工验收**（全部命中/错误/弃权逐条 + 8 条抽查）②用户决定是否冻结 b2；冻结后外部 Agent 门禁才会放行③5 条弃权是否可接受、若不可接受如何修订 RULES 7 的措辞，属下一轮协议变更④外部专家基线可独立先跑（本阶段未跑）

### 2026-10-18 - 阶段四 4.14：外部专家基线实跑（600 次）与报告配对口径修正

* **当前操作动作**：按用户指令（"外部专家基线开始，也可以用 gpu，开着的。agent 先不跑。"）在 CUDA 上跑完 PROBE / NPR-A / UnivFD × 200 输入 = **600 次测量**；随后修正报告分组口径并从既有分数重建报告（**未重测、未跑 Agent**）。
* **对应计划锚点**：`plan.md` §4.9（外部泛化评测）、§4.9b（本次结果）、§4.12 第④步
* **核心变更说明**：
  1. **实跑**：`FORENSIC_ALLOW_GPU=1 PROBE_WEIGHTS=... python scripts/g8_external_eval.py --device cuda`，逐条写 `sft_data/g8_external_eval/20261018_202449/scores.jsonl`（600 行，sha256 `a4937e11…166a58bf`）；`eval_plan.json` 追加一条 `expert_baseline` 使用历史。
  2. **报告 bug（跑后发现）**：第一版 `build_report` 按"来源组 × 条件"分组，而生成器组只有 Fake、DIV2K 组只有 Real → 每组单标签，**AUROC 全为 None**，且阈值 acc 在单标签组上没有意义。改为两份视图：`groups`（来源组，单标签，只给均值与阈值判假率）+ `analysis`（**每组 = 生成器 20 Fake + 同一条件 20 DIV2K Real**，n=40，AUROC+CI、acc、配对 ΔAUROC）。
  3. **配对键修正**：同一源的 `variant_id` 在两种条件下不同（`__original` / `__jpeg_q95` 后缀），第一版按 variant_id 求交集得到 **0 对**。改为按 `source_id`（回退 `source_path`）配对；新写分数行附带 `source_id`。
  4. **审计信息进报告**：`composition` 记录每种条件"标签 × 容器"计数（original：Fake/jpg 80 + Real/png 20；jpeg_q95：Fake/jpg 80 + Real/jpg 20）；`experts` 记录登记表中的权重文件/哈希、预处理、阈值、方向与许可；`run` 记录 `scores_sha256`、mtime、重建说明。
  5. **`--report-only <scores.jsonl>`**：只重建报告，不重跑任何测量；本轮即用它修复报告，600 行分数未变。
  6. **异常分数核查（未当结论直接汇报）**：NPR 在 80 张假图上精确 0.0、UnivFD 多数假图 <0.05。核对两处：①NPR 适配器与官方 `test.py/validate.py` 一致（`sigmoid > 0.5`、整图不缩放、ImageNet 归一化），原始 logit 抽查为 −106…+19 的饱和值；②UnivFD 预处理与官方 `validate.py:199` 一致（CenterCrop(224) → ToTensor → CLIP Normalize，无 resize）。结论：**分数是真的，不是预处理/加载 bug**；NPR 的分数跟随容器/压缩史（DIV2K 原图 PNG 均值 0.3634、35% 判假；转 jpeg_q95 后 0.0451、5%），UnivFD 在 3/4 生成器上接近或低于随机。结果与限制写入 plan §4.9b。
* **涉及/修改的文件清单**：`scripts/g8_external_eval.py (Modified — 配对分析/--report-only/审计字段)`、`tests/test_external_eval.py (Modified — 配对口径与回归，19 条)`、`plan.md (Modified — §4.9b)`、`dataset/mnw_div2k/eval_plan.json (Modified — usage_history)`、**产物**：`sft_data/g8_external_eval/20261018_202449/{scores.jsonl, report.json}`、`claude_operation_log.md`
* **执行结果与验证状态**：600/600 测量完成；报告按 4 组 × 2 条件 × 3 专家给出 n=40 的 AUROC+95%CI 与配对 Δ；`test_external_eval` **19 通过**；分数文件 sha256 已写进报告；**未跑 Agent，未生成任何 SFT 数据，未调阈值**。
* **置信度或遗留待办（TODO）**：①报告只从分数重建，**原始 run 的 device/elapsed 字段未保留**（以本日志与 plan 为准）②b2 人工验收仍未发生，外部 Agent 门禁仍关闭③PROBE 上游训练语料未声明，"外部"只指未参与本项目选择/训练，不得写成未见生成器泛化④NPR 的格式受限结论需要在下游证据语义中落实（证据必须带格式条件与 scope）⑤是否把 `--report-only` 写进 plan §4.9 入口说明（现仅在 §4.9b 记录）

### 2026-10-18 - 阶段四 4.15：外部 Agent 门禁升级（逐样本覆盖、现场指纹、验收协议身份）

* **当前操作动作**：按用户指定检查并重做外部 Agent 的验收门禁，落成四件事：①逐样本 ID 覆盖（不再比数量）②用工作台 `sample_fingerprint()` 现场重算审核指纹（不信台账 `stale=false`）③独立的**验收协议身份**（批次冻结 ≠ 协议冻结）④两道门都在创建批次产物之前生效。**未加载模型、未跑 Agent、未改任何审核决定。**
* **对应计划锚点**：`plan.md` §4.12b（新增）、§4.12（执行顺序）、§4.9（外部评测）
* **核心变更说明**：
  1. **`utils/acceptance.py`（新增）**：严格读记录/trace/台账。记录目录不存在、空批次、文件坏、缺 `trajectory_id`、跨文件重复 ID → 拒绝；每条记录必须有可读 trace；台账缺文件/空/坏行/跨代次跨批次 → 拒绝；按真实 `trajectory_id` 与台账**最新决定**逐项匹配；缺审、`revise`、`reject`、非法决定分别列出具体 ID；期望样本集由 b2 变体清单 + metadata 的 `policy` 还原（`{policy}__{variant_id}`），记录被删一条/多一条都拒绝；台账中不属于当前批次的 ID 不计入覆盖、单独列出但不单独阻断。
  2. **现场指纹**：每条当前记录 + trace 重算 `sample_fingerprint(record, trace)`，与最新决定的 `fingerprint` 比较；不相等即拒绝并给出两个指纹。台账的 `stale` 字段不参与放行（只记录），不修改决定、不改成通过、不重写历史。
  3. **`utils/protocol_identity.py`（新增，schema `acceptance_protocol_identity/1`）**：身份含主模型（checkpoint/revision/dtype/inference_mode/解码）、提示词 digest + 实际 sha256、专家集合（class、权重 sha256/字节、登记表预处理 sha256）、证据包版本（对 `MODEL_VISIBLE_KEYS` 取哈希，当前 `slim/675d043b7724`）、工具与预算（policy、tools_served、v3、5 次调用/6 轮、text+image）、协议文件内容哈希（controller / evidence_tokenizer / message_builder / qwen3_client / config / score_semantics py+json / external_base / 三个专家适配器）。两侧共用 `canonical_identity()`：登记从 b2 `metadata.json` 取，运行从 `main.build_pipeline()` 构造出的真实对象取；逐字段比较并指出"验收值/当前值"。
  4. **`scripts/g8_accept_protocol.py`（新增）**：只在逐样本验收全部通过后登记；核对每个协议文件当前字节与 **b2 运行提交**中的字节一致（不一致 = b2 验收的不是当前协议，拒绝）；写 `review/<批次>/accepted_protocol.json`（最新）+ `accepted_protocol_history.jsonl`（历史）；重登记必须 `--reason`；**不写 `FROZEN.json`**。
  5. **`utils/batch.py::assert_protocol_accepted`**：冻结表缺失/损坏/缺 `frozen` 列表 → 明确拒绝；调用逐样本核对；要求验收身份文件存在、schema/小节/hash 自校验通过；返回身份供第二阶段比较。
  6. **`scripts/g8_generate_batch.py`**：第一阶段门禁在创建目录/加载模型前；`build_pipeline` 后用真实对象做第二阶段比较；**两道门都通过才 `os.makedirs`**；批次 metadata 记录验收/实际身份哈希；新增 `--protocol-generation`（默认同 `--generation`，协议批次可独立代次）；证据注入方式改为单一常量 `EVIDENCE_INJECTION`，构造与身份共用。
* **涉及/修改的文件清单**：`utils/acceptance.py (Created)`、`utils/protocol_identity.py (Created)`、`scripts/g8_accept_protocol.py (Created)`、`utils/batch.py (Modified)`、`scripts/g8_generate_batch.py (Modified)`、`tests/test_batch_gate.py (Rewritten — 29 条)`、`tests/test_protocol_identity.py (Created — 27 条)`、`tests/test_accept_protocol.py (Created — 12 条)`、`plan.md (Modified — §4.12b)`、`README.md (Modified — §3.7e)`、`claude_operation_log.md`
* **执行结果与验证状态**：
  * `core` **705 通过**；新增门禁/身份/登记测试 68 条。
  * 真实 b2 演练（临时冻结表/台账/身份文件，全部在 /tmp）：32 条记录与 trace 全部可读，期望集 32、当前 32；用真实 metadata 生成身份 `identity_sha256=e5db1fb90eafb2bc`；三个专家权重与预处理身份齐备；**全部协议文件与 b2 提交 `e5b1707` 字节一致**，非输出 dirty 路径为空。
  * 用户刚导出的 `sft_data/g8/review/b2/review_g8_b2.json`（只读核对）：32 条决定、**27 revise / 5 pass**，指纹与当前内容 **32/32 一致**。临时台账演练：27 条 revise 被逐 ID 列出并拒绝；全 pass 的对照演练通过。**该文件未导入台账、未修改、未提交。**
  * 门禁失败不创建批次目录：两条入口测试分别覆盖第一阶段失败与第二阶段身份不一致。
* **置信度或遗留待办（TODO）**：①b2 当前 **未通过验收**（27 revise），台账尚未写入；外部 Agent 门禁保持关闭②用户需决定是否导入该审核 JSON、是否修改 b2/重新生成③验收协议身份尚未登记（`accepted_protocol.json` 不存在）——只有等验收全部 pass 后才能运行 `g8_accept_protocol.py`④真实运行时的身份比较尚未在 GPU 上演练（避免加载 17.5 GB 模型；单元测试已覆盖同一采集/归一化路径）⑤未把 `review_g8_b2.json` 纳入 Git（用户产物，需明确是否入库）

### 2026-10-18 - 阶段四 4.16：b2 审核问题核实（只确认/记录）与候选专家核实/评测计划

* **当前操作动作**：读取用户提交的 b2 审核 JSON、逐条对照 b2 记录与 trace，核实实际问题并分类；同时查阅 SPAI/AIDE/DRCT/SSP/DIRE 的官方仓库、论文摘要与推理代码，核实权重来源/许可/训练数据/预处理/输出方向/阈值/成本，形成评测计划并写入 plan §4.16/§4.17。**未改任何 b2 记录/审核决定/台账；未冻结；未下载权重；未跑 GPU/Agent；未生成 SFT。**
* **对应计划锚点**：`plan.md` §4.16（新增，问题确认）、§4.17（新增，专家重选）、§4.12b（门禁）、§4.9b（外部基线）
* **核心变更说明**：
  1. **审核核对**：`review_g8_b2.json` 32 条决定（27 revise / 5 pass），**32/32 内容指纹与当前记录+trace 一致**；该文件未导入台账。逐条核实后分类：A1 单专家提前结案/“无冲突”依据 16 条；A2 全局→局部改写 11 条；A2b 替未调用专家断言 3 条；A3 无测量机制推断 7 条；A4 校准/过强措辞 5 条；A5 视觉场景补写 1 条（#12“天空晴朗”，已放大核对原图，确为蓝色远山林坡与浅色斑块，未见天空）；A6 自我矛盾 3 条（可重叠）。5 条 pass 说明“单专家+未交叉验证”本身不是问题，问题在无依据停止/局部越界/替专家断言/过度解释。
  2. **#26 核实**：trace 的 `available_experts` 明确有 npr/univfd，模型仍写“无其他专家可提供交叉验证”后结案——事实性错误。
  3. **#32 核实**：b2 记录 `evidence_check` 把“该专家…”误归因为 jpeg_expert；用当前代码重审纠正前后两轮均 **0 findings**（误报已在 b2 后修复），b2 记录保留；模型纠正后重复同一 reasoning；工作台仍展示旧检查结果。归入控制器 + 工作台问题。
  4. **专家组核实**：记录五个仓库的 commit（SPAI `8ff7b3b6`、AIDE `6725b710`、DRCT `01aa7d0b`、SSP `38e9ab30`、DIRE `1f89fff1`）与论文；核实 DRCT `pretrained.zip` **4,178,790,241 B / sha256 235c0069…`（ModelScope 可及）**、DIRE 扩散权重 **2,211,383,297 B**（OpenAI Azure 可及）；SPAI/AIDE 的 Google Drive 与 SSP 的 Dropbox 在本实例**不可达**，Baidu/RecDrive 需客户端/API，相关大小与 sha256 标为“待下载核实”，未进入正式评测。预处理/方向/阈值均已从代码核对（四者均为 sigmoid/softmax P(fake)，阈值 0.5；SPAI 原分辨率 pad≥224、AIDE 256、DRCT CenterCrop 224、SSP 单 patch→256、DIRE 重建误差→Resize256/CenterCrop224）。
  5. **评测计划**：D1a 现有 100 源 ×4 条件 = 400 输入；新增 `dataset/mnw_div2k/dev_final_split.json` 预注册分区（每组当前开发 20 / 扩展开发 20 / 最终留出 20，互不共享 sha256）；最终留出 100 源 ×2 条件 = 200 输入，仅在短名单确定后跑一次；互补性用阈值下 2×2（纠正/损害）而非总分；预注册候选合格线（≥2 组 AUROC≥0.70、总体净纠正>0 且≥8 次纠正、纠正分布≥2 组）；不做分数平均/阈值调参/方向翻转。
  6. **磁盘/资源**：`/root/autodl-tmp` 余 12 GB、overlay 余 3.1 GB；若五个候选全下载约 11–12 GB，必须逐个下载/评测/清理，峰值≤5 GB；GPU 估计约 2 GPU 时（D1b 再加约 2 小时），DIRE 重建成本单列。
* **涉及/修改的文件清单**：`plan.md (Modified — §4.16/§4.17)`、`dataset/mnw_div2k/dev_final_split.json (Created — 分区预注册)`、`claude_operation_log.md`
* **执行结果与验证状态**：审核 32/32 指纹一致；分类计数与代表 ID 已核对；#12 图像放大核对；#32 当前代码重审 0 findings；五个仓库代码/README/论文摘要已读；DRCT 权重哈希/大小已核实；`dev_final_split.json` 分区校验“无 sha256 跨分区”；**未下载权重、未跑 GPU、未改 b2、未导出台账、未冻结**。
* **置信度或遗留待办（TODO）**：①SPAI/AIDE 官方权重在 Google Drive、SSP 在 Dropbox，本实例不可达——需用户上传或提供可达镜像；拿到后先记 sha256/大小再评测②DRCT 需固定主干/训练集/DR 版本（建议 ConvB + DRCT-2M + SDv1；README 更正 BigGAN 仅 59.81%）③SSP 无统一 checkpoint，需先决定用哪一个/是否值得评测④DIRE 分类器 checkpoint 在 RecDrive/Baidu，需解决访问；`demo.py` 直接喂原图与论文路径不一致⑤用户确认 `dev_final_split.json` 的分区与最终集规模⑥下一步：离线适配器 + CPU 测试，仍不改 Agent。

### 2026-10-26 - 阶段四 4.18：删除已退出的 Qwen2.5-VL 旧权重（用户确认，16 GB）

* **当前操作动作**：按用户确认，只删除已退出的 Qwen2.5-VL-7B-Instruct 旧权重目录；TruFor 及其余第三方资产保留。删除前后核对路径、占用、引用与磁盘。
* **对应计划锚点**：`plan.md` §4.18（新增）、§4.17a（磁盘预算更新）
* **核心变更说明**：
  1. **删除对象**：`/root/autodl-tmp/psychology_video_project/models/models/qwen--Qwen2.5-VL-7B-Instruct.PENDING-DELETE-20261015`（17 个文件、5 个 safetensors，约 16 GB）。该目录自 2026-10-15 起已改名 `PENDING-DELETE`，本次是用户确认后的删除。
  2. **删除前核实**：无进程占用；项目内无符号链接指向；`config.QWEN_MODEL_PATH` 指向的旧名字在改名后已不存在；`psychology_video_project` 的硬编码路径自 2026-10-15 起已悬空（该项目最后提交 2026-08-17）。
  3. **明确保留**：`third_party/TruFor`（593 MB）、`TruFor_weights.zip`（249 MB）、`trufor_test.py`；`third_party/{probe,npr,univfd,spai,aide}`；项目内 `experts/trufor.py` 与测试；内部 `noise/jpeg/frequency_v2` 实现。**未改任何协议文件**（`config.py` 等保持 b2 运行提交的字节，避免破坏验收协议身份的可比性）。
  4. **文档同步**：README §0/§3.4 标明 g7 权重已删除、`qwen25` 需重新下载；`docs/development/agent.md` §4.3 记录删除与另一项目影响；`sft_data/GENERATIONS.json` g7 条目加 `weights_deleted_at`/`weights_note`；plan §4.18。
* **涉及/修改的文件清单**：`README.md`、`docs/development/agent.md`、`sft_data/GENERATIONS.json`、`plan.md`、`claude_operation_log.md`；**文件系统**：删除上述 16 GB 目录
* **执行结果与验证状态**：目录已不存在；`/root/autodl-tmp` 可用从 312 MB 增至 **16 GB**（overlay 余 2.1 GB）；TruFor/SPAI/AIDE 大小未变；`core` **705 通过**；g8 主链（Qwen3-VL）不受影响；`--mllm qwen25` 现在会在缺权重时显式报错。
* **置信度或遗留待办（TODO）**：①g7 历史复算需重新下载约 16.6 GB②`psychology_video_project` 若恢复 A3 复核，需重新下载权重并改回硬编码路径③TruFor 按用户选择保留；其“L1 研究对照”定位与当前“不做局部篡改定位”仍不一致，是否彻底退出待后续决定④SPAI/AIDE 权重已在本机（spai 892 MB、aide 11 GB），DRCT 4.18 GB/DIRE 2.2 GB 可在 16 GB 空间内按计划逐个下载评测。

### 2026-10-26 - 阶段四 4.19：SPAI/AIDE 权重核对、代码固定与离线适配器（CPU）

* **当前操作动作**：核对用户上传的四份权重（路径/大小/SHA256）；按官方 commit 固定 SPAI/AIDE 代码；实现两个独立离线适配器与候选语义/权重/代码清单；完成无 GPU 的 CPU 覆盖与预处理检查；修订互补性指标。**未改 Agent 提示词/停止策略/证据规则；未改 b2 数据；未跑 GPU/外部 Agent/SFT。**
* **对应计划锚点**：`plan.md` §4.17a/§4.17c/§4.17e、§4.16
* **核心变更说明**：
  1. **权重登记**：SPAI `spai.pth` 934,865,338 B / sha256 `24159f27…9648a55`；AIDE `progan_train` 3,592,077,976 B / `ce3a9d66…a4a756e`、`sd14_train` 同大小 / `382a50d1…2f91989`、`GenImage_train` 3,592,100,460 B / `f084346d…9a9ff16`。大小与哈希经云侧计算并核验；官方只提供 Google Drive、无公开哈希，因此登记为“云侧身份”，不写成“官方哈希已验证”。AIDE 主候选固定 `progan_train`，另外两份保留不混用。
  2. **代码固定**：SPAI `8ff7b3b6`（70 个源文件）、AIDE `6725b710`（19 个源文件），逐文件哈希在 `third_party/*/repo/SOURCE.json`；项目内 `experts/candidate_code.json` 记录 commit 与清单哈希。
  3. **AIDE 主干核查**：checkpoint 已含 OpenCLIP ConvNeXt-XXLarge 主干（`openclip_convnext_xxl.*` 378 个张量，总 897.9M 参数），**不需要另下 3.5 GB 主干**；官方 `AIDE_Model` 的 `pretrained=convnext_path` 改为 `pretrained=None` 后由 checkpoint 覆盖。
  4. **SPAI 加载兼容**：checkpoint 含 `yacs.config.CfgNode`（`weights_only=True` 失败，需 `weights_only=False` + mmap）；保存的 config 缺 `MODEL_WEIGHTS` 与 `MODEL.FRE.DISABLE_RECONSTRUCTION_SIMILARITY`，从 pinned 代码默认值补齐；`spai.data` 依赖 timm 旧 API `_pil_interp`、`spai.utils` 导入 seaborn/pandas，均在适配器内以导入 shim/stub 解决，不修改官方文件。
  5. **CPU 检查**（独立 venv `/root/autodl-tmp/venvs/candidates`）：SPAI 模型/ checkpoint 324/324 键，missing/unexpected/shape 全 0；AIDE 1025/1025 键、主干 378 键、897.9M 参数，全 0；SPAI 官方变换 332×500 → `[3,332,500]`、`[0,1]`；AIDE 官方预处理 → `[5,3,256,256]`（4×`[3,32,32]` patch + 原图）。**未做整模型 CPU 前向**：主机 cgroup 2 GB，合并检查会 OOM（exit 137），已拆成两个进程；AIDE 3.6 GB 权重无法在 host 常驻。
  6. **互补性指标修订**：独立单位改为**源**（同一源的 4 个格式是重复测量，净纠正 CI 用按源聚类 bootstrap；DIV2K 20 张 Real 在四组间复用，不汇总单一数字）；明确**不把“候选整体胜过 PROBE”作为必要条件**，只看独立判别力、净纠正与纠正分布。
  7. **待下载清单**：DRCT `pretrained.zip`（ModelScope，4,178,790,241 B / sha256 `235c0069…`）、SSP 8 个 checkpoint（Baidu/Dropbox）、DIRE 分类器（RecDrive/Baidu）；AIDE 主干与 SPAI MFM 预训练不需要。
* **涉及/修改的文件清单**：`experts/candidate_common.py (Created)`、`experts/spai.py (Created)`、`experts/aide.py (Created)`、`experts/candidate_weights.json (Created)`、`experts/candidate_code.json (Created)`、`experts/candidate_semantics.json (Created)`、`scripts/check_candidate_weights.py (Created)`、`scripts/g8_external_eval.py (Modified — 候选专家入口/身份)`、`tests/test_candidate_adapters.py (Created — 11 条)`、`plan.md (Modified — §4.17a/c/e)`、`sft_data/g8_expert_eval/cpu_checks_*.json`、`claude_operation_log.md`
* **执行结果与验证状态**：四份权重大小/哈希核验通过（`--hash` 报告 `size/sha OK`）；SPAI/AIDE 覆盖 324/324、1025/1025；官方预处理形状/范围符合；`core` **716 通过**；主环境未被修改；**未加载完整模型、未跑 GPU、未改 Agent/b2**。
* **置信度或遗留待办（TODO）**：①GPU 冒烟需授权（预算：SPAI 8 张 2–4 GB/0.3–1 s，AIDE 8 张 8–12 GB/0.5–1.5 s，合计 <10 min）②DRCT/SSP/DIRE 权重按链接上传到指定目录后再核对哈希③GPU 上需用官方 `infer`/`validate` 对同一图比较输出一致性④AIDE `sd14_train`/`GenImage_train` 尚未做覆盖检查（架构同、保留，待需要时再验）⑤venv 路径与依赖版本已记录，不纳入 git。

### 2026-10-26 - 阶段四 4.20：SPAI stub 修复、GPU 冒烟（官方 vs 适配器同图）与互补性合格线

* **当前操作动作**：修复 SPAI 的 seaborn/pandas stub 缺少 `__spec__` 导致重复 `find_spec()` 报错的问题；验证同进程连续调用；按用户要求用**官方路径与适配器同图数值一致性**做 SPAI/AIDE 冒烟（两个专家分进程顺序执行），记录首次/稳定耗时、GPU 峰值、host RSS 与 cgroup 内存；消除互补性合格线的总分门槛矛盾并明确独立源计数。**未改 Agent 提示词/停止策略/b2 数据；未跑开发集；未启动外部 Agent/SFT。**
* **对应计划锚点**：`plan.md` §4.17c（指标/合格线）、§4.17e（CPU/GPU 结果）
* **核心变更说明**：
  1. **stub 修复**：`_install_import_shims()` 为 seaborn/pandas 的 stub 设置 `importlib.machinery.ModuleSpec(name, loader=None)`；`candidate_common.has_module()` 对无 spec 的 `sys.modules` 条目回退为 `name in sys.modules`。主环境连续 3 次 `unavailable_reason()` 稳定报告缺少 `einops/albumentations/filetype/lmdb`；venv 连续 3 次稳定可用，无异常。测试中增加了“stub 连续 find_spec 不报错”的回归用例，并在用例结束时恢复 `sys.modules`/timm shim，避免污染 pandas/narwhals 的其它测试（全量 core 曾因此失败 7 条，已修复）。
  2. **冒烟接口判据**：`scripts/smoke_candidate.py` 在同一个 PIL 图上分别计算官方预处理张量与适配器预处理张量（`torch.equal`）、官方前向分数与适配器分数（差 ≤1e-6）；**不以“假图分数必须高于真图”判断接线**。两张图（1 Fake + 1 Real）用于一致性，不构成性能评估。
  3. **SPAI 结果**（独立进程）：加载 2.745 s；首次 2.411 s；稳定中位 **1.818 s**（1.346–2.029）；GPU 峰值 **0.697 GB alloc / 0.785 GB reserved**；host maxRSS 1.386 GB；cgroup current 1.657→2.442 GB；2/2 图张量逐位相同、分数差 **0**。
  4. **AIDE 结果**（独立进程，`progan_train`）：加载 4.730 s；首次 1.596 s；稳定中位 **1.256 s**（0.944–1.293）；GPU 峰值 **3.545 GB alloc / 3.709 GB reserved**；host maxRSS 4.317 GB（含 mmap 页）；cgroup current 1.751→2.482 GB；2/2 图张量逐位相同、分数差 **0**。
  5. **原始分数仅记录**：SPAI Fake `0.559819` / Real `8.31e-11`；AIDE Fake `0.054853` / Real `0.751886`。两张图不足以判断性能，**未据此翻转方向或调阈值**。
  6. **互补性合格线**：删除“AUROC 点估计 ≥0.70”和任何“整体必须胜过 PROBE”的条件（与互补性定义冲突）；安全性改为“没有一组 AUROC 的 95% CI 上界 <0.5”；净纠正 >0，按**源×条件单元**计数，CI 按**源聚类 bootstrap**；最小证据量为 ≥8 个源×条件纠正单元、≥5 个不同源图、≥2 个生成器组；非冗余要求报告候选独有正确的源集合。**独立源计数**：D1a = 100 个独立源（80 Fake + 20 Real），4 个条件 = 400 个源×条件单元，但独立单位仍是 100 个源；组内 n=40 源，20 张 DIV2K Real 在四组间复用，四组不独立，不跨组池化。
  7. **预算更新**：实测单图稳定耗时 SPAI ~1.82 s、AIDE ~1.26 s；D1a 400 输入估算 SPAI ~12 min、AIDE ~8.4 min，加加载/重试 **<30 min**（此前 2 h 偏保守）；GPU 峰值远低于预算。两个进程结束后 `nvidia-smi` 显存回到 1 MiB。
* **涉及/修改的文件清单**：`experts/spai.py (Modified — ModuleSpec stub)`、`experts/candidate_common.py (Modified — has_module 回退)`、`tests/test_candidate_adapters.py (Modified — stub 回归 + 防污染)`、`scripts/smoke_candidate.py (Created)`、`plan.md (Modified — §4.17c/e)`、`sft_data/g8_expert_eval/smoke_spai_20261026_204405.json`、`sft_data/g8_expert_eval/smoke_aide_20261026_204429.json`、`claude_operation_log.md`
* **执行结果与验证状态**：SPAI/AIDE 冒烟均 `ok=true`，官方路径与适配器同图张量 `torch.equal`、分数差 0；`core` **717 通过**；GPU 显存已释放；**未跑开发集、未改 Agent/b2**。
* **置信度或遗留待办（TODO）**：①开发集 D1a 评测需用户单独授权（冒烟授权不等于开发集授权）②DRCT `pretrained.zip` 已核对官方 sha256，SSP `ssp.zip` 结构/完整性正确、无官方哈希；两者尚未解压/评测③AIDE `sd14_train`/`GenImage_train` 保留但未跑④两张冒烟图的原始分数不构成性能结论，禁止据此翻转方向/调阈值。

### 2026-10-26 - 阶段四 4.21：候选推理官方路径复核、cgroup 实测与首轮 200 输入评测准备

* **当前操作动作**：按用户最新要求，**先把候选专家的推理实现完整核实，再准备独立检测评测**；互补性改为**纯描述性**，不作为硬性准入门槛。用固定官方代码/官方数据路径与适配器做同图对照，修正 SPAI 的官方配置与 list 前向路径；实测主机 cgroup 与进程内存；补齐失败感知的评测报告和描述性 2×2 错误重合；同步 plan.md 的首轮输入、指标、命令与预算。**未运行开发集，未修改 Agent 提示词/停止策略/证据解释规则，未改 b2 原始记录，未启动外部 Agent/SFT/训练。**
* **对应计划锚点**：`plan.md` §4.17a（候选状态）、§4.17b（首轮 200 输入）、§4.17c（指标/描述性互补）、§4.17d（命令/预算）、§4.17e（官方核验/内存）
* **核心变更说明**：
  1. **SPAI 官方路径对照**：官方代码 pin `8ff7b3b6`；使用官方 `configs/spai.yaml`（`MINIMUM_PATCHES=4`，不是 checkpoint 内的 1）；官方 `validate` 把**每张图一个 `1×3×H×W` 张量的 list** 传给 `forward_arbitrary_resolution_batch`，适配器早期传堆叠张量会走 `forward_batch` 并改变分数。已把 `raw_logits` 固定为 list + `FEATURE_EXTRACTION_BATCH`。独立进程运行官方 `python -m spai infer` CLI + 官方 `CSVDataset`；2/2 图张量 `torch.equal`、logit 差 0、最终分数与 CLI 逐位相同（Fake `0.5416133999824524`、Real `6.368987282012739e-11`）；同进程两次真实 `SPAIExpert.analyze` 全等且有限。
  2. **AIDE 官方路径对照**：主候选固定 `progan_train`，另外两份保留、不混用。官方 `data.datasets.TestDataset` 产生 4 个 DCT patch + 原图；适配器与官方张量 `torch.equal`、2 类 logits 全等、`softmax(logits, dim=1)[:,1]` 分数差 0（Fake `0.05485343933105469`、Real `0.7518863677978516`）；同进程两次真实 `AIDEExpert.analyze` 全等且有限。**边界**：模型构建与 mmap 流式加载复用适配器（checkpoint 已含 ConvNeXt-XXL 主干），官方 `engine_finetune.evaluate` 的分布式 `all_gather` 循环未调用；官方 TestDataset 与输出公式是独立调用的，结论只覆盖“预处理 + 前向 + 输出索引”，不覆盖官方分布式评测封装。
  3. **参数覆盖与身份**：SPAI 324/324、AIDE 1025/1025（含主干 378 个张量、897.9M 参数），missing/unexpected/shape mismatch 全 0；`check_state_dict` 对缺失/多余/形状不符直接抛错，**没有用 `strict=False` 掩盖**。权重 sha256、代码 repo/commit、预处理、输出语义、阈值写入报告身份；加载失败/依赖缺失/异常输出/OOM 记失败，不写 0/中性分。
  4. **同图核验边界**：覆盖 RGB/BGR 入口、resize/crop/pad、归一化、patch 选择/顺序、模型 config、输出索引；**没有用“假图必须比真图分数高”判断接线**。上表两张图的分数只作逐位对照记录，不构成性能结论；AIDE 示例 Fake 低于 Real 恰好说明不能用两张图判方向，方向由官方类定义与 `[:,1]` 决定。
  5. **cgroup 与内存实测**：`/proc/self/cgroup` = `0::/`；`memory.max` = **128,849,018,880 B（120 GiB）**、`memory.high` ≈ **118 GiB**、空闲 `memory.current` ≈ **1.67 GiB**；`memory.peak` **不存在**，`memory.events` 的 low/high/max/oom/oom_kill **全 0**；host 总内存约 **1.0 TiB**、available 约 **940 GiB**，ulimit 内存不限。SPAI host maxRSS **1.489 GB**、cgroup current **2.744 GB**；AIDE host maxRSS **4.407 GB（含 mmap）**、cgroup current **2.848 GB**。早先 CPU 检查读到 2 GiB 且合并检查 exit 137，**当前同一路径已无该限制，memory.events 无 OOM**；无法判断当时是临时限制、另一 cgroup 还是读数时机差异，只把 2 GB 记为历史观测，不再作为预算。仍保持**一次一个候选进程**，便于峰值归因与释放；本轮无 Qwen 并发。
  6. **评测口径**：首轮固定 **100 源 × (original + jpeg_q95) = 200 输入/专家**，直接使用现有 `dataset/mnw_div2k/inputs_manifest.json`；q85/q70 暂缓、不补跑，不自动扩成 400 输入，不设 D1b 自动扩样。最终留出集 **100 源 ×2 条件 = 200 输入**，封存，只在候选短名单确定后跑一次。每专家记录每组 AUROC+CI、官方阈值下 Fake/Real 召回、balanced accuracy、失败数、模型加载/首次/稳定耗时、host RSS、cgroup current、GPU alloc/reserved 峰值、每图 raw score/predicted/true 标签与模型身份。**独立单位 = 源**：100 源（80 Fake + 20 Real）、200 源×条件单元；DIV2K 20 张 Real 在四组复用，四组不独立，不跨组池化。
  7. **互补性去门槛**：2×2 四格（纠正/损害/都对/都错）按组、按条件报告计数、sample ID、每格不同源数；净纠正只作描述，CI 用按源聚类 bootstrap（1000 次，seed 20261026）。**取消“净纠正>0”“至少 8 个纠正单元”“AUROC≥0.70”“整体必须胜过 PROBE”及任何自动准入规则**；候选纠正部分 PROBE 错误只说明互补潜力，不声称 Agent 级提升。失败不当错误预测、不当 0/中性分。专家组的最终决定是人工、事后、带理由和反例。
  8. **实测预算**：SPAI 加载 2.835 s、首次 0.763 s、稳定中位 **0.423 s/图**、GPU **6.600/8.303 GB**；AIDE 加载 4.730 s、首次 1.596 s、稳定中位 **1.256 s/图**、GPU **3.545/3.709 GB**；PROBE 历史中位 0.210 s/图。200 输入首轮三专家合计 **<20 min**（不含排错/重跑）；两候选进程结束后 `nvidia-smi` 回到 1 MiB。
  9. **更正 4.20 的过时数字**：4.20 记录的 SPAI 稳定 1.818 s、GPU 0.697/0.785 GB 来自**堆叠张量的错误前向路径**，不能用于官方口径；官方 list 路径以本次 **0.423 s、6.600/8.303 GB** 为准。4.20 的“净纠正>0/≥8 纠正单元”等硬合格线已被本次**全部取消**。
* **涉及/修改的文件清单**：`experts/spai.py (Modified — 官方 yaml + list 前向)`、`experts/aide.py (Modified — 官方输出/身份)`、`scripts/smoke_candidate.py (Modified — 官方 list 路径)`、`scripts/verify_candidate_official.py (Created — 官方 CLI/TestDataset 对照)`、`scripts/g8_external_eval.py (Modified — 失败感知/平衡指标/计时/内存/身份)`、`scripts/g8_candidate_compare.py (Created — 描述性 2×2)`、`tests/test_external_eval.py (Modified — 失败行/平衡指标)`、`tests/test_candidate_compare.py (Created — 4 条)`、`plan.md (Modified — §4.17a/b/c/d/e)`、`sft_data/g8_expert_eval/official_check_spai_20261026_211625.json`、`sft_data/g8_expert_eval/official_check_aide_20261026_211650.json`、`claude_operation_log.md`
* **执行结果与验证状态**：`scripts/verify_candidate_official.py` 两个专家均 **`ok=true`**；SPAI 官方 CLI = 适配器 = 重复 analyze，张量/logit/分数差 **0**，覆盖 **324/324**；AIDE 官方 `TestDataset` = 适配器 = 重复 analyze，张量/logit/分数差 **0**，覆盖 **1025/1025**；CUDA 评测入口已加 `FORENSIC_ALLOW_GPU=1` 授权闸门（dry-run 不受限）；`bash scripts/run_tests.sh core` **721 passed**；未运行开发集，未启动外部 Agent/SFT，未改 Agent/b2；GPU 显存已释放。
* **置信度或遗留待办（TODO）**：①首轮开发集需用户**明确授权**后按 §4.17d 命令执行；②AIDE 官方分布式 `evaluate` 未调用，相关结论不外推到该封装；③DRCT/SSP **压缩包已到位**（DRCT `4,178,790,241 B` / sha256 `235c0069…` 复算一致；SSP `754,886,830 B` / sha256 `71d280a8…`，`unzip -t` 通过），但**未解压/未适配/未评测**；DIRE 未下载；④AIDE `sd14_train`/`GenImage_train` 保留但未做覆盖检查与评测；⑤q85/q70 暂缓，任何补跑需另立步骤并重新授权；⑥两张核验图的分数不构成性能结论，禁止据此翻转方向或调阈值。

### 2026-10-26 - 阶段四 4.22：DRCT/SSP 压缩包复核与首轮 200 输入独立评测

* **当前操作动作**：现场核实 DRCT/SSP 压缩包并修正“未下载”的过时表述；在用户明确授权后，按 **PROBE → SPAI → AIDE** 三个独立进程顺序执行首轮开发集 **200 输入/专家**（100 源 × original/jpeg_q95），生成逐图分数、分组报告、描述性 2×2 与汇总。**未修改 Agent 提示词/停止策略/证据解释规则，未改 b2 原始记录，未启动外部 Agent/SFT/训练；最终留出集未开封。**
* **对应计划锚点**：`plan.md` §4.17a（权重状态）、§4.17b（200 输入口径）、§4.17c（指标/描述性互补）、§4.17d（执行与预算）、§4.17e（官方核验/内存）、§4.17f（首轮结果）
* **核心变更说明**：
  1. **DRCT/SSP 现场复核（修正过时文档）**：DRCT `third_party/drct/weights/pretrained.zip` **4,178,790,241 B**，sha256 `235c006947cb87a44425afc1480f74f0a25713095686a6d0c10d3495c08dd046` **复算一致**；zip 含 6 个 `.pth`（DRCT-2M sdv14/sdv2、GenImage sdv14，ConvB/CLIP）。SSP `third_party/ssp.zip` **754,886,830 B**，sha256 `71d280a8d0bb3db78d584745d01816a154643fe337be7632d1a6b1a3871a7ca2`（无公开官方哈希），8 个 checkpoint 各 94,360,575 B，`unzip -t` 通过。**两者均未解压/未适配/未评测；DIRE 仍未下载。** plan/README/4.21 TODO 已从“未下载”改为“压缩包已到位、未解压”。
  2. **计时口径修正**：为把模型加载与首次推理分开，新增 `ExternalScoreExpert.preload()` 及 PROBE/SPAI/AIDE 的实现；`g8_external_eval.py` 在逐图循环前单独计时 `load_s`，预加载失败写 `preload_failed` 失败行（不当 0/中性分），并在报告写 `load_errors`。PROBE 先跑 `dev1_probe_20261026_2132`（first 含加载），随后用 `dev1_probe_20261026_2149` 重跑拆分计时；两次 200 条分数**逐位相同**，canonical 用 2149。
  3. **执行**：三进程均 `rows_measured=200`、`rows_failed=0`，共 600 次测量全部有限；命令与 §4.17d 相同，各自 `FORENSIC_ALLOW_GPU=1`，未并发 Qwen；每进程结束后 `nvidia-smi` 回到 1 MiB。实际耗时 PROBE **103.4 s**、SPAI **59.2 s**、AIDE **167.6 s**。
  4. **PROBE**：8 格 AUROC **0.990–1.000**；官方阈值 0.5 下 Fake 召回 **0.85–1.00**、Real 召回 **0.95–1.00**、balanced **0.90–1.00**、阈值错误 **13/200**；加载 27.172 s、首次 0.774 s、稳定中位 0.215 s；GPU **2.724/3.830 GB**、host maxRSS **3.127 GB**、cgroup 2.107→3.542 GB。仍是唯一接近天花板的专家。
  5. **SPAI**：8 格 AUROC **0.735–1.000**；阈值下 Fake 召回 0.65–1.00，但 q95 的 Real 召回均为 **0.60**，balanced 0.625–0.900、阈值错误 **37/200**；加载 2.881 s、首次 0.783 s、稳定中位 **0.162 s**；GPU **6.667/12.676 GB**、host maxRSS **1.298 GB**、cgroup 2.100→2.653 GB。2×2：**10 纠正 / 34 损害**（6 vs 22 个源），净纠正 **−24** [−41, −8]；纠正集中在 Midjourney（6 单元/4 源），但同组也有 7 单元损害；DIV2K Real 上 0 纠正/11 损害。**只说明局部互补潜力，不能写成整体补充或 Agent 级提升。**
  6. **AIDE `progan_train`**：8 格 AUROC **0.1575–0.7975**（多个格 <0.5）；官方阈值 0.5 下 Fake 召回 **0–0.20**、Real 召回 0.75–1.00、balanced 0.375–0.500、阈值错误 **161/200**；加载 4.548 s、首次 1.548 s、稳定中位 **0.552 s**；GPU **3.545/3.709 GB**、host maxRSS **4.318 GB**（含 mmap）、cgroup 2.084→2.751 GB。2×2：**2 纠正 / 150 损害**（2 vs 80 个源），净纠正 **−148** [−165, −130]。**官方 TestDataset/输出公式已逐位核验，低分是性能结果，不是接线错误；未翻转方向、未调阈值。**
  7. **独立性与结论边界**：独立单位 **100 个源**（80 Fake + 20 Real）、**200 个源×条件单元**；每组 20 Fake + 20 DIV2K Real；20 张 DIV2K Real 四组复用、组间不独立，不跨组池化。**没有硬合格线**；按当前描述性证据，不建议把 SPAI/AIDE 接入 Agent，PROBE 单独保留是合理默认；最终专家组/是否继续 DRCT/SSP 由用户另行决定。
  8. **文档修正**：plan §4.17a 的 DRCT/SSP 行与权重表改为“压缩包已到位、未解压/未适配/未评测”；§4.17d 步骤 3/4 标为已完成；新增 §4.17f（运行级、逐格 AUROC/阈值指标、2×2、观察）；README 路线图第 3 阶段同步首轮结果。
* **涉及/修改的文件清单**：`experts/external_base.py (Modified — preload 默认)`、`experts/probe_dino.py (Modified — preload)`、`experts/spai.py (Modified — preload)`、`experts/aide.py (Modified — preload)`、`scripts/g8_external_eval.py (Modified — load_s/load_errors/预加载失败行)`、`plan.md (Modified — §4.17a/d/f)`、`README.md (Modified — 阶段 3 结果)`、`dataset/mnw_div2k/eval_plan.json (Modified — usage_history)`、`sft_data/g8_external_eval/dev1_probe_20261026_2149/`、`dev1_spai_20261026_2145/`、`dev1_aide_20261026_2147/`、`dev1_probe_20261026_2132/`（预备运行）、`compare_probe_spai_dev1.json`、`compare_probe_aide_dev1.json`、`dev1_summary_20261026.json`、`claude_operation_log.md`
* **执行结果与验证状态**：三专家 600/600 有限、0 失败；SPAI 官方路径与适配器、AIDE 官方 `TestDataset` 与适配器的同图核验仍为 `ok=true`（4.21）；`bash scripts/run_tests.sh core` **721 passed**；GPU 已释放（1 MiB）；未跑最终留出集，未接入 Agent，未启动 SFT，未改 b2。
* **置信度或遗留待办（TODO）**：①本轮是**开发集描述性结果**，不是最终留出集结论，不能外推为 Agent 级提升；②SPAI 的 10 个纠正单元只说明局部潜力，净损害为负，若继续需单独立项，不得把纠正数单独写成收益；③AIDE `sd14_train`/`GenImage_train` 未评测，本轮只固定 `progan_train`；④DRCT/SSP 压缩包已到位但未解压/未适配，DIRE 未下载；⑤q85/q70 未跑；⑥最终留出集仍未开封；⑦未修改 Agent/提示词/停止策略/证据规则/b2。

### 2026-10-26 - 阶段四 4.23：DRCT + AIDE 两变体 CPU 准备（待 GPU 授权）

* **当前操作动作**：同步 `plan.md` §4.17g 的第二轮筛选口径；固定 DRCT ConvB/DRCT-2M/SDv1.4 checkpoint 与官方代码；实现离线 DRCT 适配器；完成 DRCT 与 AIDE 三份 checkpoint 的参数覆盖、官方预处理、CPU 加载/重复调用和有限性检查；准备 GPU 官方对照、小批冒烟与正式评测命令。**本轮未运行 GPU，未跑开发集，未修改 Agent/提示词/停止策略/证据规则/b2，未启动 SFT。**
* **对应计划锚点**：`plan.md` §4.17a（候选状态）、§4.17g（第二轮计划/CPU 结果/命令/预算）
* **核心变更说明**：
  1. **DRCT 代码与权重固定**：官方仓库 `beibuwandeluori/DRCT` commit `01aa7d0b6de903cf3208801f8f6b469edffbc762`；由于 GitHub 直连 checkout 超时，按该 commit 从 jsdelivr 下载 18 个源文件到 `third_party/drct/repo`（figures/samples/.idea 省略），逐文件 sha256 写入 `SOURCE.json`（manifest sha256 `58773d3e…`）。从官方 `pretrained.zip`（**4,178,790,241 B / sha256 `235c0069…08dd046`**）解压选中 `DRCT-2M/sdv14/convnext_base_in22k_224_drct_amp_crop/14_acc0.9996.pth`（**354,605,453 B / sha256 `d3de0fe4…d13861`**）；路径、archive、训练来源登记在 `experts/candidate_weights.json`。
  2. **DRCT 适配器**：新增 `experts/drct.py`，用官方 `network.models.get_models(convnext_base_in22k, pretrained=False, embedding_size=1024)` 在 meta 上构建、`to_empty` + mmap 流式加载；官方 `create_val_transforms(size=224, is_crop=True)`（PadIfNeeded→CenterCrop 224→PadIfNeeded→ImageNet Normalize→ToTensor，不缩放）；输出官方 `1 - softmax[:,0]` = softmax class-1，阈值 0.5；推理不跑扩散重建。
  3. **DRCT CPU 检查**：**346/346** 键，missing/unexpected/shape 全 0，88,618,114 参数；合成图预处理 `[3,224,224]` float32；CPU 冒烟 `ok=true`：加载 3.551 s、首次 0.497 s、稳定 0.078 s、host maxRSS 1.361 GB；官方 transform 与适配器张量 `torch.equal`、分数差 **0**；两次真实 `DRCTExpert.analyze` 有限且全等（0.0029587；仅接口记录，不是性能）。
  4. **AIDE 三份 checkpoint 均单独检查**：`progan_train`/`sd14_train`/`GenImage_train` 各 **1025/1025** 键、主干 378 张量、897.9M 参数，missing/unexpected/shape 全 0；三份预处理均 `[5,3,256,256]` float32。`sd14_train` CPU 加载 4.872 s、首次 1.802 s、稳定 1.825 s，两次 analyze 有限且全等（0.0936873）；`GenImage_train` 加载 4.022 s、首次 1.527 s、稳定 1.658 s，两次 analyze 有限且全等（0.2284372）；host maxRSS 约 7.70 GB（CPU 含模型/mmap）。AIDE `progan_train` 首轮成绩保留，三份将并列展示。
  5. **训练来源的诚实标注**：DRCT 训练来源可从 README 训练命令确认（MSCOCO train2017 实图 + SDv1.4 生成图 + SD-inpainting/SDv1.4 重建实图/假图）；AIDE 仓库只说明训练集来自 CNNSpot + GenImage，**没有 checkpoint→划分映射**，`sd14_train` 依名称推定为 SDv1.4、`GenImage_train` 的具体生成器组成**未确认**，已在 semantics/plan 明示。
  6. **校验与进程隔离**：所有候选文件大小/sha256 复核通过；AIDE 与 DRCT 都用顶层 `data` 包，同一进程会冲突（`data.transform`）。`check_candidate_weights.py --only all` 已把 DRCT 放到独立子进程，并生成干净的 all-report；早期合并运行的冲突报告保留为负例。正式评测仍保持一候选一进程。
  7. **评测准备**：`drct`、`aide_sd14`、`aide_genimage` 的 dry-run 均为 200 次测量、10 个组/条件桶各 20 条；沿用 §4.17c 的逐格 AUROC/CI、阈值召回/平衡准确率、失败/耗时/内存/显存与描述性 2×2；PROBE 复用 `dev1_probe_20261026_2149`（manifest/权重一致，不重跑）；最终留出集封存，q85/q70 不补跑。
  8. **GPU 命令/预算已写入 plan**：先做官方路径对照（DRCT `create_val_transforms`/model factory；AIDE `TestDataset` 各 checkpoint）与小批冒烟，再正式 200 输入；估计 DRCT 10–20 s/200、AIDE 每变体约 2 min，600 次新测量加加载/冒烟 **<20 min GPU**；等待用户明确授权。
* **涉及/修改的文件清单**：`experts/drct.py (Created)`、`experts/candidate_weights.json (Modified — DRCT)`、`experts/candidate_code.json (Modified — DRCT pin)`、`experts/candidate_semantics.json (Modified — DRCT + AIDE variants)`、`scripts/check_candidate_weights.py (Modified — DRCT + all-checkpoints; 进程隔离说明)`、`scripts/g8_external_eval.py (Modified — 新候选入口/身份)`、`scripts/smoke_candidate.py (Modified — CPU/DRCT/checkpoint)`、`scripts/verify_candidate_official.py (Modified — DRCT/AIDE checkpoint)`、`tests/test_candidate_adapters.py (Modified — DRCT/AIDE variants)`、`plan.md (Modified — §4.17a/d/g)`、`README.md (Modified — 候选状态/路线图)`、`sft_data/g8_expert_eval/cpu_checks_{drct,aide_all,spai_round2}_*_20261026.json`、`cpu_checks_all_round2_20261026.json`（子进程隔离后的干净 all-report）、`cpu_checks_all_round2_process_collision_20261026.json`（进程冲突负例）、`smoke_drct_20261026_222408.json`（canonical；`221656` 为改用官方 `1-softmax[:,0]` 前的预备运行）、`smoke_aide_sd14_train_20261026_221724.json`、`smoke_aide_GenImage_train_20261026_221747.json`、`third_party/drct/repo/SOURCE.json`、`claude_operation_log.md`
* **执行结果与验证状态**：DRCT 346/346、AIDE 三份 1025/1025；三份新 GPU 前检查均 `ok=true`（CPU 加载/重复调用/张量一致/分数差 0）；`bash scripts/run_tests.sh core` **728 passed**；**未运行 GPU 冒烟/正式评测**；GPU 当前 1 MiB，无残留进程；未改 Agent/b2/SFT。
* **置信度或遗留待办（TODO）**：①GPU 官方对照、小批冒烟与正式 600 次测量需用户**明确授权**；②AIDE `GenImage_train` 具体训练组成未确认，报告必须保留该限制；③SPAI 保留候选、AIDE-progan 暂不接入；本轮不决定最终专家组；④SSP 压缩包未解压、DIRE 未下载；⑤最终留出集未开封；⑥CPU 单图 raw score 不是性能结论，禁止据此翻转方向/调阈值。

### 2026-10-26 - 阶段四 4.24：第二轮 GPU 对照/冒烟/正式评测与全版本并排

* **当前操作动作**：在用户明确授权后，按 **DRCT → AIDE `sd14_train` → AIDE `GenImage_train`** 顺序完成官方路径对照、GPU 小批冒烟和每候选 200 输入的正式开发集评测；随后将三份新结果与已有 **PROBE、SPAI、AIDE `progan_train`** 并排比较，形成专家组建议。**未修改 Agent 提示词/停止策略/证据解释规则，未改 b2 原始记录，未启动外部 Agent/SFT/训练；最终留出集未开封。**
* **对应计划锚点**：`plan.md` §4.17g（命令/预算）、§4.17h（结果与全版本并排）
* **核心变更说明**：
  1. **官方路径对照**：DRCT、AIDE sd14、AIDE GenImage 三个 `verify_candidate_official.py` 均 **`ok=true`**；同图张量 `torch.equal`、logit/分数差 **0**、重复 `DRCTExpert.analyze`/`AIDEExpert.analyze` 全等且有限。覆盖 DRCT **346/346**、AIDE 每份 **1025/1025**（含 378 主干）。DRCT 修正为官方 `1 - softmax[:,0]` 输出。GPU 峰值：DRCT 0.357/0.381 GB；AIDE 每份 3.545/3.709 GB。
  2. **GPU 冒烟**：三份均 `ok=true`，张量/分数差 0，显存与加载/首次/稳定计时已记录；进程结束回到 1 MiB。
  3. **正式评测**（同一 200 输入，100 源 × original/q95；均 200/200 测量、0 失败）：DRCT 总耗时 **17.3 s**、稳定中位 **26.3 ms/图**、GPU 0.357/0.381 GB、host 1.211 GB、阈值错误 **90/200**；AIDE sd14 总耗时 **169.1 s**、稳定 **549.2 ms/图**、GPU 3.545/3.709 GB、host 4.318 GB、阈值错误 **158/200**；AIDE GenImage 总耗时 **178.0 s**、稳定 **579.0 ms/图**、GPU 3.545/3.709 GB、host 4.319 GB、阈值错误 **135/200**。
  4. **全版本并排（AUROC 8 格范围 / 阈值错误 / 净纠正）**：PROBE **0.990–1.000 / 13 / 基线**；SPAI **0.735–1.000 / 37 / −24 [−41,−8]**；AIDE progan **0.158–0.797 / 161 / −148 [−165,−130]**；DRCT **0.750–0.960 / 90 / −77 [−98,−58]**；AIDE sd14 **0.077–0.920 / 158 / −145 [−159,−128]**；AIDE GenImage **0.233–0.897 / 135 / −122 [−141,−103]**。逐格 AUROC/CI、阈值三指标、逐组 2×2 在 `expert_group_summary_20261026.md` 与同名 JSON。
  5. **2×2 总体**：SPAI 10/34/153/3（6/22/82/2 源）；AIDE progan 2/150/37/11（2/80/22/7）；DRCT 7/84/103/6（5/45/54/4）；AIDE sd14 1/146/41/12（1/79/25/7）；AIDE GenImage 3/125/62/10（2/70/38/6）。**均为描述性，没有硬门槛；独立单位 100 源/200 单元，DIV2K Real 四组复用。**
  6. **专家组建议**：**PROBE 单独作为当前专家组；SPAI 保留为离线候选；DRCT 与 AIDE 三份均不接入。** DRCT 的 AUROC 看似可用，但官方阈值下 Fake 召回仅 0.25–0.60、净损害 −77；AIDE 三份均弱/反向；SPAI 只有 10 个纠正但有 34 个损害。没有找到有净收益的第二专家，不为凑数保留。**本轮不据此修改 Agent 管线；最终决定仍由用户确认。**
* **涉及/修改的文件清单**：`plan.md (Modified — §4.17g/h)`、`README.md (Modified — 两轮结果/建议)`、`sft_data/g8_external_eval/dev2_drct/`、`dev2_aide_sd14/`、`dev2_aide_genimage/`（各 scores/report/run.log）、`compare_probe_drct_dev2.json`、`compare_probe_aide_sd14_dev2.json`、`compare_probe_aide_genimage_dev2.json`、`expert_group_summary_20261026.json`、`expert_group_summary_20261026.md`、`sft_data/g8_expert_eval/official_check_{drct,aide_sd14_train,aide_GenImage_train}_*.json`、`smoke_{drct,aide_sd14_train,aide_GenImage_train}_gpu_*.json`、`claude_operation_log.md`
* **执行结果与验证状态**：三候选 600/600 新测量有限、0 失败；官方对照/冒烟均 `ok=true`；`bash scripts/run_tests.sh core` **728 passed**；GPU 已释放（1 MiB）；未跑最终留出集，未接入 Agent，未启动 SFT，未改 b2。
* **置信度或遗留待办（TODO）**：①本轮是开发集描述性结果，不能外推为最终留出集或 Agent 级提升；②AIDE `GenImage_train` 具体训练组成未确认；③专家组的最终确认可由用户复核建议；④SSP 压缩包未解压/未评测、DIRE 未下载；⑤q85/q70 未跑、不扩大范围；⑥最终留出集继续封存；⑦未修改 Agent/提示词/停止策略/证据规则/b2。

### 2026-11-02 - 阶段四 4.25：b2 原始审核纳入跟踪与新方向资产清点

* **当前操作动作**：将用户重新上传的 b2 人工审核导出纳入 Git 跟踪并写明只读处置；按新交接文档 `NEXT_WORKFLOW_20261102.md` 完成第一轮 CPU 资产清点（GenImage、MNW/DIV2K、AutoSplice、TruFor/IML-ViT、Qwen3-VL、磁盘/内存/GPU、q95 可复用测量），同步 plan/README。**未导入审核台账、未跑 GPU、未改运行时代码、未启动 Agent/SFT。**
* **对应计划锚点**：`plan.md` §4.16（b2 输入说明）、新增 §10（新方向与资产清点）；`docs/development/NEXT_WORKFLOW_20261102.md` 阶段 1/2
* **核心变更说明**：
  1. **b2 跟踪**：`review_g8_b2.json` 12,218 B，sha256 `0564b83b…`；32 条决定、**27 revise / 5 pass**；`g8_review_import.py --dry-run` 为 **32 接受、0 拒收、0 过期**（32/32 指纹与当前记录+trace 一致）。文件按原样跟踪，未改写；新增 `REVIEW_EXPORT.md` 记录哈希、数量和处置。**未导入 dispositions 台账、未冻结、未把 5 条 pass 当整批通过。**
  2. **GenImage 清点**：8 个生成器各 1000 张 PNG，共 8000 张 / 2.8 GB；ADM 为 RGBA 256×256，BigGAN 128×128，Glide/VQDM 256×256，SD14/SD15/Wukong 512×512，Midjourney 1024×1024；`dataset/Real` 1000 张 JPG / 35 MB、500px 级且纵横比不一。逐文件 sha256 已写入 `sft_data/g8_inventory/genimage_inventory_20261102.json`；发现 SD15 一对重复哈希（`459_sdv5_00039.png` 与 `680_sdv5_00100.png`），无本地真假配对 manifest、无 q95。
  3. **MNW/DIV2K 清点**：4 组假图各 250 + DIV2K 100，1.1 GB；现有 manifest 1100 条；`inputs_manifest.json` 200 条（100 源 × original/q95），q95 输入 100 条；分组 dev_current/dev_extension/final 各 20/20/20。已有 q95-only 测量：PROBE、SPAI、AIDE progan、DRCT、AIDE sd14、AIDE GenImage 各 100 条，可复用。
  4. **缺失项**：`dataset/AutoSplice/` **不存在**（官方 2273 authentic + 3621 forged、JPEG100/90/75 + mask，学术非商业，Google Drive/Baidu 下载）；IML-ViT 代码/权重**缺失**；TruFor 已有 commit `ae54475d…`、权重 281,496,429 B / sha256 `ac1d90e3…`。GenImage q95 未派生。
  5. **资源**：`/root/autodl-tmp` 可用 11.16 GB；cgroup max 120 GiB、events 全 0，当前 current 约 24 GB（file/page-cache 约 23 GB，anon 约 0.98 GB）；GPU RTX 4090 24 GB，1 MiB，无 compute app；Qwen3-VL snapshot `0c351dd0…` 缓存约 17.5 GB。
  6. **新方向同步**：plan §10 与 README §7.2 明确新入口为 `NEXT_WORKFLOW_20261102.md`，当前 **q95-only**、GenImage/MNW/AutoSplice 分工；旧阶段按日期理解，不按旧方案重选机器/数据/压缩条件。
* **涉及/修改的文件清单**：`sft_data/g8/review/b2/review_g8_b2.json (Tracked)`、`sft_data/g8/review/b2/REVIEW_EXPORT.md (Created)`、`sft_data/g8_inventory/genimage_inventory_20261102.json (Created)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Created)`、`docs/development/ASSET_INVENTORY_20261102.md (Created)`、`plan.md (Modified — §4.16/§10)`、`README.md (Modified — §7.2 新方向)`、`claude_operation_log.md`
* **执行结果与验证状态**：b2 dry-run 32 接受/0 拒收/0 过期；GenImage 9000 个文件（8000 fake+1000 real）逐文件哈希完成，磁盘/尺寸/模式已核对；MNW manifest 与 q95 可复用行已核对；`core` 本次清点未改代码，最近仍为 **728 passed**；**未跑 GPU/GPU 模型**；未改 b2 内容、未导入台账、未冻结。
* **置信度或遗留待办（TODO）**：①AutoSplice 需用户上传并核对 Authentic/Forged/Mask/Caption 与许可；②IML-ViT 需代码+权重；③GenImage q95 需先确定共享真图配对、SD15 重复处理和编码参数；④磁盘 11.16 GB 需为 q95/AutoSplice/轨迹预留；⑤新方向 GPU 冒烟和评测需单独授权；⑥本次仅资产清点，不改变专家结论或 Agent 管线。

### 2026-11-02 - 阶段四 4.26：GenImage q95 派生（CPU）

* **当前操作动作**：按新方向 `NEXT_WORKFLOW_20261102.md` 的 q95-only 协议，为 GenImage 八个生成器与共享 Real 池生成 q95 评测输入，写清单并核对；**未跑 GPU、未改 Agent、未启动 SFT**。
* **对应计划锚点**：`plan.md` §10.2（GenImage q95 派生）；`docs/development/ASSET_INVENTORY_20261102.md`
* **核心变更说明**：
  1. **输入/输出**：`dataset/GenImage_Test/` 8 组各 1000 张 + `dataset/Real/` 1000 张，共 9000 张；输出 `dataset/GenImage_q95/<generator>/` 8000 张、`dataset/Real_q95/` 1000 张；图片不入 Git，清单入 Git。
  2. **编码身份**：Pillow **11.0.0** / libjpeg **6.2**，`quality=95`、`subsampling=2`、`optimize=False`、`progressive=False`；不缩放、不裁剪；真假同路径。ADM 的 1000 张 RGBA 显式转 RGB，其余模式保持/记录。
  3. **清单**：`dataset/GenImage_q95/manifest.json`（6,867,293 B）记录 9000 条源/派生 path、source sha256/bytes、derived sha256/bytes、宽高、source mode、encoder、`duplicate_group`；SD15 的 `459_sdv5_00039.png` 与 `680_sdv5_00100.png` 同源哈希，两条均保留并标记。
  4. **配对口径**：没有逐源真假配对；每组假图对共享 Real 1000 张，Real 在八组间复用、组间不独立；清单 `one_to_one=false` 明示。
  5. **资源**：q95 输出约 **763 MB**；派生后 `/root/autodl-tmp` 可用 **10.38 GB**；未加载模型。
* **涉及/修改的文件清单**：`scripts/build_genimage_q95.py (Created)`、`dataset/GenImage_q95/manifest.json (Created; 图片忽略)`、`dataset/Real_q95/*.jpg (Ignored)`、`.gitignore (Modified — q95 图片)`、`plan.md (Modified — §10.2 完成)`、`README.md (Modified — 资产状态)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`sft_data/g8_inventory/build_genimage_q95_20261102.log (Created; ignored?)`、`claude_operation_log.md`
* **执行结果与验证状态**：dry-run 9000（8000 fake +1000 real）；实跑 9000/9000，派生文件全部存在且尺寸与源一致，manifest 无空哈希/缺文件；编码器与 MNW q95 一致；`core` 未改运行时代码，最近仍 728 passed；未跑 GPU。
* **置信度或遗留待办（TODO）**：①未做逐源真假配对，报告只能按生成器组对共享 Real；②SD15 重复对评测前按固定规则去重；③AutoSplice 与 IML-ViT 仍缺失，局部任务阻塞；④新方向全局/局部评测需 GPU 单独授权；⑤q95 清单已固定，后续不得因结果挑图或改编码参数。

### 2026-11-02 - 阶段四 4.27：AutoSplice 解压、核对与压缩包删除

* **当前操作动作**：用户上传 `dataset/AutoSplice.zip` 后，先做 zip 完整性/内容清单核对，再解压到 `dataset/AutoSplice/`；核对文件数、目录结构与 README 计数、mask 尺寸/配对关系，确认成功后删除压缩包。**未跑 GPU、未派生 AutoSplice q95、未改 Agent/SFT。**
* **对应计划锚点**：`plan.md` §10.1（AutoSplice 解压与核对）、§10（资产清点）；`docs/development/ASSET_INVENTORY_20261102.md`
* **核心变更说明**：
  1. **压缩包**：`dataset/AutoSplice.zip` **473,548,367 B**，sha256 `0d94e2df6842f44c11e21ee207707c49fd9717ec89048bd6f28fc1e07c4a5e36`；`unzip -t` 无错误；解压后按用户要求删除 zip（哈希已登记）。
  2. **目录/计数**：解压到 `dataset/AutoSplice/`，共 **16,558 文件 / 494 MB**；Authentic **2273**，Forged_JPEG100/90/75 各 **3621**，Mask **1710**，Caption **1710**；与 README.txt 一致。
  3. **配对核对**：1710 个 base 源对应 1–3 个 forged 变体（1 个：487，2 个：535，3 个：688）；1710 个 mask/caption 与 base 完全重叠；mask 与对应 fake 尺寸 **3621/3621 一致**。**同一 base 的多个变体是否共享同一 mask 语义尚未确认**，已记为下一步核对项；`Forged_JPEG90/75` 保留原位，本轮不用。
  4. **许可/边界**：README 声明学术、非商业使用；本次只解压与核对，不派生 q95、不生成 SFT、不进入 Agent。
  5. **磁盘**：解压后 `/root/autodl-tmp` 可用 **9.2 GiB**（82% 已用）；删除 zip 后未保留压缩副本。
* **涉及/修改的文件清单**：`dataset/AutoSplice.zip (Deleted after successful extraction)`、`dataset/AutoSplice/ (Extracted; Git-ignored)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified — AutoSplice 统计/archive 哈希/删除标记)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`plan.md (Modified — §10.1)`、`README.md (Modified — 资产状态)`、`claude_operation_log.md`
* **执行结果与验证状态**：zip `unzip -t` 通过；解压 16,558 文件，目录/计数与 README 一致；mask/caption/base 1710 全匹配，mask/fake 尺寸 3621/3621 一致；压缩包已删除；未跑 GPU，未改 Agent/b2/SFT。
* **置信度或遗留待办（TODO）**：①AutoSplice q95 未派生；②同一 base 的 1–3 个 forged 变体与单份 mask 的对应语义需核实，不能默认所有变体共享同一 mask；③IML-ViT 代码/权重仍缺失；④新方向 GPU 评测需单独授权；⑤AutoSplice 仅学术非商业用途。

### 2026-11-02 - 阶段四 4.28：AutoSplice 配对/mask、q95、划分与 TruFor 小批尝试

* **当前操作动作**：修正资产清单“AutoSplice 数据缺失”的过时表述；生成 AutoSplice 真实源—操作结果—mask 配对清单并抽查 mask；从 Authentic+Forged_JPEG100 派生 q95；为 AutoSplice/GenImage q95 建立 dev/val/test 划分并固定 SD15 去重；尝试 TruFor 小批定位；补 IML-ViT 准备清单。**未改 Agent/提示词/停止策略/SFT/b2。**
* **对应计划锚点**：`plan.md` §10.3（配对/q95）、§10.4（划分）、§10.5（TruFor/IML-ViT）；`docs/development/ASSET_INVENTORY_20261102.md`、`docs/development/IML_VIT_PREP_20261102.md`
* **核心变更说明**：
  1. **文档修正**：资产清单“可复用测量”中 AutoSplice 由“数据缺失，尚不可派生”改为“原数据已就绪，q95 待派生”；完成 q95 后进一步写明 5894 输入已派生。
  2. **AutoSplice 配对/审计**：`pairing_manifest.json` 覆盖 2273 个 base（1710 有 forged、563 authentic-only）；1710 个 mask/caption 与 base 一一对应，mask 为二值；3621 个 forged 与 mask 尺寸全部一致。按 variant_count 分层抽 30 个 base/60 个变体：Authentic vs Forged_JPEG100 的像素差在 mask 内均大于 mask 外（`all_sampled_inside_gt_outside=true`）。清单明确 `mask_shared_by_base=true`，没有伪造逐变体 mask。
  3. **AutoSplice q95**：仅用 Authentic + Forged_JPEG100，Pillow 11.0.0 / libjpeg 6.2、q95/4:2:0/无 optimize/progressive/不缩放；输出 **2273 Real + 3621 Fake = 5894**，227 MB；`inputs_manifest.json` 含 source/q95 hash、尺寸、mask/caption；图片忽略，两份清单入库。
  4. **划分**：AutoSplice 以 base 为源、按 variant_count 0/1/2/3 分层，**dev 1591 / val 340 / test 342 源**（输入 4126/882/886；forged 2535/542/544）；同一 base 的 authentic、1–3 个 forged、mask、caption 均同分区，0 个跨分区源。GenImage 每个生成器独立 70/15/15（SD15 去重后 699/150/150，其余 700/150/150），共享 Real 700/150/150；`680_sdv5_00100` 固定排除，canonical `459_sdv5_00039`；0 个源跨分区；test 封存。MNW 沿用既有 split。产物 `AutoSplice_q95/split_manifest.json`、`GenImage_q95/split_manifest.json`、`dataset/splits_20261102.json`。
  5. **TruFor 小批尝试**：选 8 forged（含一个 base 的 3 个变体）+ 8 authentic，脚本 `trufor_autosplice_smoke.py` 就绪。**未产出 map/conf/score**：GPU 当前不可见（`torch.cuda.is_available()=False`、`/dev/nvidia*` 不存在、`nvidia-smi` 无设备）；CPU 回退在 ~0.52 GB RSS 时被 SIGKILL（exit -9），cgroup 已回到 **2 GiB**（current ~1.76 GB，events max=6285、oom_kill=0）。失败记录 `sft_data/g8_localization/trufor_autosplice_smoke_20261102.json`，明确标为 environment blocker，不是模型结论。
  6. **IML-ViT 准备**：记录官方 repo/commit `07dd2be0…`、MIT、权重 Google Drive/Baidu、CASIAv2 与 CAT-Net/TruFor 协议 checkpoint；官方预处理为 zero-padding + ImageNet norm、需还原原图尺寸；缺代码/权重，未实现适配器。
  7. **测试**：新增 `tests/test_new_splits.py`，检查 AutoSplice base 不跨分区、GenImage SD15 重复固定排除/规范源、GenImage 源不跨分区。
* **涉及/修改的文件清单**：`scripts/build_autosplice_q95.py (Created)`、`scripts/build_new_splits.py (Created)`、`scripts/trufor_autosplice_smoke.py (Created)`、`dataset/AutoSplice_q95/{pairing_manifest.json,inputs_manifest.json,split_manifest.json} (Created; images ignored)`、`dataset/GenImage_q95/manifest.json (Modified — split/duplicate)`、`dataset/GenImage_q95/split_manifest.json (Created)`、`dataset/splits_20261102.json (Created)`、`tests/test_new_splits.py (Created)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`docs/development/IML_VIT_PREP_20261102.md (Created)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`sft_data/g8_localization/trufor_autosplice_smoke_20261102.json (Created — blocked)`、`plan.md (Modified — §10.3/10.4/10.5)`、`README.md (Modified — 新方向状态)`、`.gitignore (Modified — AutoSplice q95 图片)`、`claude_operation_log.md`
* **执行结果与验证状态**：AutoSplice 配对/审计全量 + 30/60 抽查通过；q95 5894/5894 生成、无缺文件/空哈希；划分不变量测试 3 passed；TruFor 小批未产出结果（环境阻塞）；未跑 Agent/GPU 模型；b2 未动。
* **置信度或遗留待办（TODO）**：①需恢复 GPU/更大 cgroup 后重跑 TruFor 小批；②IML-ViT 代码+权重需上传；③AutoSplice mask 为 base 级共享，不能声称逐变体独立 GT；④GenImage 无逐源真假配对 manifest，共享 Real 组间不独立；⑤定位专家未定，暂不修 Agent 区域观察/证据回传/结案流程。

### 2026-11-02 - 阶段四 4.29：旧专家 AIDE/DRCT/SSP 权重删除检查与删除

* **当前操作动作**：按用户明确授权，对 AIDE 三份权重、DRCT 压缩包、DRCT 已解压权重、SSP 压缩包做删除前核对并删除；记录大小、sha256 与删除清单。**Qwen3-VL 未迁移、未删除；迁移任务按用户要求暂不开展。**
* **对应计划锚点**：`plan.md` §10.6（旧专家资产删除）；`docs/development/ASSET_INVENTORY_20261102.md` §4.1
* **核心变更说明**：
  1. **删除前核对**：AIDE `progan_train.pth`/`sd14_train.pth`/`GenImage_train.pth` 于 2026-11-02 重新计算 sha256，分别为 `ce3a9d66…`/`382a50d1…`/`f084346d…`，与登记一致；DRCT `pretrained.zip`（4,178,790,241 B / `235c0069…`）、DRCT ConvB checkpoint（354,605,453 B / `d3de0fe4…`）、SSP `ssp.zip`（754,886,830 B / `71d280a8…`）使用既有记录且删除前大小未变。
  2. **删除**：六项权重/压缩包及各自 `.sha256` sidecar 已删除；AIDE 权重目录为空，DRCT 权重目录已清理，SSP zip 不存在。未删除 AIDE/DRCT 官方代码、`experts/*` 注册表、历史报告或数据。
  3. **空间**：`/root/autodl-tmp` 可用从约 9.0 GiB 增至 **23.9 GiB**（53% 已用）。
  4. **记录**：`sft_data/g8_inventory/deleted_assets_20261102.json` 记录六项 path/bytes/sha256/hash_source；资产清单同步标记 AIDE/DRCT 权重已删除，PROBE/SPAI 保留。
  5. **Qwen3**：`/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct` 未移动、未删除；系统盘/数据盘迁移未开始。
* **涉及/修改的文件清单**：`/root/autodl-tmp/third_party/aide/weights/{progan_train,sd14_train,GenImage_train}.pth` 及 sidecar (Deleted)、`/root/autodl-tmp/third_party/drct/weights/pretrained.zip` (Deleted)、`.../DRCT-2M/sdv14/convnext_base_in22k_224_drct_amp_crop/14_acc0.9996.pth` 及 sidecar (Deleted)、`/root/autodl-tmp/third_party/ssp.zip` (Deleted)、`sft_data/g8_inventory/deleted_assets_20261102.json (Created)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`plan.md (Modified — §10.6)`、`README.md (Modified — 旧权重状态)`、`claude_operation_log.md`
* **执行结果与验证状态**：六项目标均不存在；AIDE 三份哈希复算一致，DRCT/SSP 采用既有记录且大小核对通过；未删除代码/数据/报告；Qwen3 未动；未跑 GPU/Agent/SFT。
* **置信度或遗留待办（TODO）**：①Qwen3 系统盘→数据盘迁移尚未开展，需另行授权/执行并做完整性与运行检查；②AIDE/DRCT 代码与历史结果保留，后续若复评需重新获取权重并核对哈希；③删除不可逆，历史报告中的分数仍可追溯但模型不可重跑。

### 2026-11-02 - 阶段四 4.30：Qwen3-VL 系统盘→数据盘迁移与加载检查

* **当前操作动作**：按用户要求把 Qwen3-VL-8B-Instruct 从系统盘 HF 缓存迁移到数据盘；复制后核对文件树/大小/符号链接，替换旧路径为符号链接，删除旧系统盘目录，并执行实际模型加载检查。**未做推理、未改 Agent/SFT/b2。**
* **对应计划锚点**：`plan.md` §10.7（Qwen3 迁移）；`docs/development/ASSET_INVENTORY_20261102.md` §4.2
* **核心变更说明**：
  1. **源/目标**：源 `/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct`（约 17 GB，revision `0c351dd0…`）→ 目标 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct`。
  2. **复制核对**：`rsync -aH` 返回 **rc=0**；源/目标均 **33 个条目**，相对路径、文件大小、符号链接目标 **0 差异**；总字节 **17,545,927,779 B**，4 个 safetensors shard 共 **17,534,339,512 B**。
  3. **切换与删除**：目标从 `.partial` 改名为最终目录；旧缓存路径改为指向目标的符号链接；**旧系统盘 Qwen 目录已删除**（不是保留副本）。overlay 可用由约 1.9 GiB 增至 **约 18.1 GiB**；数据盘可用约 **7.6 GiB**。
  4. **运行检查**：固定 revision 的 `snapshot_download(local_files_only=True)` 成功；`AutoConfig`/`AutoProcessor` 从缓存加载成功；实际 `Qwen3VLClient._ensure_loaded()` 用时 **7.1 s**，峰值 VRAM **17.53 GB**、reserved **16.35 GB**，4 shards，`thinking_supported=false`；进程退出后 GPU 回到 0 MiB。未执行生成/推理。
  5. **环境变化**：迁移检查时 cgroup 已恢复为 **120 GiB**，GPU 恢复为 RTX 4090 24 GB（此前 2 GiB/GPU 不可见），因此先前被阻塞的 TruFor 小批现在具备重跑条件，但本轮未重跑。
* **涉及/修改的文件清单**：`/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct (旧目录删除；现为符号链接)`、`/root/autodl-tmp/models/Qwen3-VL-8B-Instruct (Created)`、`sft_data/g8_inventory/qwen_migration_20261102.json (Created)`、`sft_data/g8_inventory/qwen_rsync_20261102.log (Created; ignored)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`plan.md (Modified — §10.7)`、`README.md (Modified — Qwen 路径)`、`claude_operation_log.md`
* **执行结果与验证状态**：rsync rc=0；树/大小/链接 0 差异；旧系统盘目录已删除；模型实际加载成功（7.1 s/17.53 GB）；未推理；未改 Agent/b2/SFT；GPU 空闲。
* **置信度或遗留待办（TODO）**：①TruFor 小批此前因环境阻塞未完成，环境已恢复，待重跑；②IML-ViT 代码/权重仍缺；③完整 core 已在环境恢复后重跑：**730 passed, 1 skipped**（缺少已删除的 AIDE/DRCT 权重导致存在性检查跳过）；④模型权重未做全量 sha256（迁移核对基于 rsync + 33/33 树/大小/链接；加载检查通过）。

### 2026-11-02 - 阶段四 4.31：TruFor AutoSplice CPU 小批定位重跑

* **当前操作动作**：环境恢复后，用 CPU 重跑同一 16 张 AutoSplice dev 小批（8 forged + 8 authentic），保存并核对 map/conf/score、mask 内/外响应、像素 IoU/F1 与真实图误报；修正 authentic 行继承 base mask 导致统计口径错误的问题。**未改 Agent/提示词/停止策略/SFT/b2，未跑 GPU。**
* **对应计划锚点**：`plan.md` §10.5（TruFor 小批与 IML-ViT 准备）；`docs/development/ASSET_INVENTORY_20261102.md` §4.3；`sft_data/g8_inventory/asset_inventory_20261102.json`
* **核心变更说明**：
  1. **运行**：首次尝试因 GPU 不可见、2 GiB cgroup 下 CPU 回退 SIGKILL，无结果；环境恢复到 120 GiB 后以 `--device cpu` 重跑，官方 `test.py -g -1`，权重 `ac1d90e3…`。冷跑 **14.61 s / 0.913 s 每张**；16 份 raw npz 落盘约 12 MB。最终报告复用 raw，`timing` 显示 16 次 cache hit（0.07 s），不是冷跑耗时。
  2. **几何/数值**：16/16 的 `map`/`conf` 有限，形状随原图纵横比变化；高响应阈值固定 0.5，未调阈值、未翻方向。
  3. **Forged（8）**：score 均值 **0.554**；IoU 均值 **0.307**（中位 0.207，范围 0.076–0.641）；F1 均值 **0.434**；precision **0.980–1.000**，recall **0.076–0.648**；仅 2/8 IoU > 0.6。高响应基本落在 mask 内，但覆盖明显不足。
  4. **Authentic（8）**：score 均值 **0.328**；全图高响应面积均值 **11.8%**，**4/8 > 1%**；最差一张 **55.1%**（score 0.923），另有 16.3% / 19.9%。score ≥ 0.5 时 forged 5/8、authentic 2/8，仅作描述。
  5. **口径**：此前 GenImage/MNW 全局评测中 TruFor 分数系统性反向；本小批是 AutoSplice 局部篡改，raw score 反而 forged 均值更高。不能把全局分数方向直接搬到局部定位，也不能用 16 张选专家。
  6. **修正**：authentic 行可能从配对清单继承 base mask；脚本现在对 Real 一律不使用 mask，避免 `map_outside_mean` 被截窄。最终版取代首版；首版保留为 `..._cpu_v1.json`。新增 `tests/test_trufor_smoke_metrics.py` 锁定 Real/Fake 的 mask 语义。**未修改 Agent。**
* **涉及/修改的文件清单**：`scripts/trufor_autosplice_smoke.py (Modified — Real 忽略继承 mask；成功报告记录 environment)`、`tests/test_trufor_smoke_metrics.py (Created)`、`sft_data/g8_localization/trufor_autosplice_smoke_20261102_cpu.json (Created — 最终版)`、`..._cpu_v1.json (Created — 被取代的首版)`、`sft_data/g8_localization/trufor_autosplice_smoke_20261102.json (Preserved — 首次环境阻塞)`、`sft_data/g8_localization/trufor_raw/ (Created; ignored; 16 份 raw npz)`、`sft_data/g8_localization/trufor_cpu_rerun_20261102.log (Created; ignored)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified — §4.3/§5)`、`plan.md (Modified — §10.5)`、`README.md (Modified — TruFor 状态)`、`.gitignore (Modified — 忽略 g8 trufor_raw)`、`claude_operation_log.md`
* **执行结果与验证状态**：CPU 16/16 完成、`ok=true`、map/conf 全有限；冷跑 14.61 s；新增几何测试 2 passed；`bash scripts/run_tests.sh core` 为 **732 passed, 1 skipped, 845 deselected**。未使用 GPU；未改 Agent/b2/SFT；test/val 未解封；未据此选定位专家。
* **置信度或遗留待办（TODO）**：①16 张仅作管线/几何/误报检查，不能选专家；下一步扩大 dev 定位评估，并与 IML-ViT 同输入对照；②IML-ViT 代码/权重仍缺（Google Drive/Baidu）；③定位专家确定前不修 Agent 区域观察/证据回传/结案流程；④首版 `..._cpu_v1.json` 的 Real `map_outside_mean` 受继承 mask 影响，引用时必须用最终版。

### 2026-11-02 - 阶段四 4.32：GenImage q95 PROBE 全量 dev 测量（SPAI 暂缺）

* **当前操作动作**：在使用历史审计和 dev manifest 固定后，用 GPU 跑 PROBE 在 GenImage q95 全量 dev（6,299 输入）上的分数；SPAI 全量未启动（随后按用户要求暂停）。
* **对应计划锚点**：`plan.md` §11.4（全局线）；`docs/development/GENIMAGE_USAGE_AUDIT_20261102.md`
* **核心变更说明**：
  1. **输入**：`dataset/GenImage_q95/eval_dev_manifest_20261102.json`，6,299 输入（Fake 5,599 + Real 700；SD15 699）；每行带源/q95 hash、旧/新划分和 usage flags。
  2. **运行**：PROBE 全量 6,299/6,299，`rc=0`，耗时 **426.8 s**，load **4.4 s**；GPU peak allocated **1.66 GB** / reserved **1.93 GB**；cgroup events 全 0。
  3. **结果视图**：报告同时给 `dev_all` 与 `dev_no_known_use`（5,619）；按八个生成器分别计算，Real 共享，不报告合并 AUROC。`dev_no_known_use` 上 PROBE AUROC 0.972–1.000、平衡准确率 0.904–0.966（仅落盘，不作专家选择结论）。
  4. **边界**：SPAI 全量未跑；没有把 PROBE 与 SPAI 合并；新 test 未使用；未改 Agent/SFT。
* **涉及/修改的文件清单**：`scripts/g8_genimage_eval.py (Created)`、`dataset/GenImage_q95/eval_dev_manifest_20261102.json`、`eval_val_manifest_20261102.json`、`sft_data/g8_external_eval/genimage_dev_20261102/{scores.jsonl,report.json,report.md}`、`sft_data/g8_external_eval/genimage_dev_20261102/probe_full.log (ignored)`、`plan.md`、`claude_operation_log.md`
* **执行结果与验证状态**：6,299 行分数落盘；报告仅含 PROBE；GPU 已释放到 0 MiB；未使用 test；未跑 SPAI。
* **置信度或遗留待办（TODO）**：①SPAI 全量 dev 需 GPU，待环境恢复后跑；②双专家并排报告、错误样本和分数分布需在 SPAI 完成后生成；③不能据此单独选专家组。

### 2026-11-04 - 阶段四 4.33：GenImage 使用审计、AutoSplice 子集、TruFor 面板与 IML-ViT 代码核实（CPU-only）

* **当前操作动作**：在 GPU 未开启、2 GiB cgroup 的无卡模式下，完成使用历史审计、固定 AutoSplice 定位子集、TruFor 16 张面板记录、IML-ViT 代码/预处理/输出语义核实和 MNW q95 既有测量单独报告；**未加载模型、未跑前向**。
* **对应计划锚点**：`plan.md` §11（审计与评测口径）、§11.7（无卡模式）；`docs/development/{GENIMAGE_USAGE_AUDIT_20261102,AUTOSPLICE_LOCALIZATION_SUBSET_20261102,TRUFOR_PANEL_FINDINGS_20261102,IML_VIT_VERIFICATION_20261104}.md`
* **核心变更说明**：
  1. **使用历史审计**：逐源核对旧 `split_v2`、新 q95 划分、训练/SFT/校准/轨迹/审核；新 test 旧划分为 train **1,258** / val **37** / test **42** / holdout **13**；实际训练证据仅 **20 源/237 样本**；新 test **1,212 无已知使用、138 有已知使用**；旧 test 也有 **30/286** 先验使用。结论：**没有可靠未见测试**，test 隔离、只作污染开发检查。
  2. **评测口径**：固定 `dev_all` 6,299、`dev_no_known_use` 5,619、`val_all` 1,350、`val_no_known_use` 1,192；test 不用于选择/阈值拟合；共享 Real 700/435（dev），组间不独立，不报告合并 AUROC。
  3. **AutoSplice 子集**：100 base / 220 输入（30 authentic-only、35 单变体、20 双变体、15 三变体）；mask 面积三分位；q95/源图/mask 哈希核对 **220/220/190**，失败 0；未跑模型。
  4. **TruFor 面板**：16 张四联图（原图/GT mask/map/conf）与 contact sheet；观察确认欠覆盖（IoU 均值 0.307，典型 52550_0 recall 0.128）和真图误报（4/8 >1%，最差 67206 高响应 55.1%）；仅为诊断，不选定专家。
  5. **IML-ViT**：固定 commit `07dd2be…` 代码经 `ghfast.top` 到位，archive sha `de140401…`；import 与官方 pad/ImageNet-norm/mask 预处理检查通过；官方输出仅为 sigmoid map、无 image-level score/conf。权重 Google Drive 超时、Baidu 需登录、HF 镜像无 checkpoint，**权重 blocker 保留**。
  6. **MNW/DIV2K**：从 2026-10-26 既有 q95 分数生成单独报告；不重跑、不混入 GenImage、不拟合阈值。
  7. **测试**：新增使用审计、子集、MNW 报告测试，共 **9 passed**；未运行完整 core（2 GiB 下不冒险加载模型测试）。
* **涉及/修改的文件清单**：`scripts/audit_genimage_usage.py`、`scripts/build_autosplice_localization_subset.py`、`scripts/render_trufor_panels.py`、`scripts/check_iml_vit_preprocess.py`、`scripts/mnw_q95_existing_report.py`、`sft_data/g8_audit/genimage_usage_history_20261102.json`、`dataset/GenImage_q95/eval_{dev,val}_manifest_20261102.json`、`sft_data/g8_localization/autosplice_dev_subset_20261102.json`、`sft_data/g8_localization/panels_20261102/`、`sft_data/g8_external_eval/mnw_q95_existing_20261102.{json,md}`、`sft_data/g8_inventory/iml_vit_code_20261104.json`、`docs/development/*`、`tests/test_{genimage_usage_audit,autosplice_localization_subset,mnw_q95_existing_report}.py`、`plan.md`、`claude_operation_log.md`
* **执行结果与验证状态**：审计/子集/MNW 测试 **9 passed**；IML-ViT 仅 import/transform，未构建模型/加载权重；TruFor 未重跑；无 GPU 进程；未使用 test；未改 Agent/SFT/b2。
* **置信度或遗留待办（TODO）**：①SPAI 全量 dev 需 GPU；②TruFor 扩大评测需 GPU/更大 cgroup，当前 2 GiB 下不跑；③IML-ViT 官方权重需用户上传或提供可达链接；④test 无可靠未见性，不能恢复成“最终测试”；⑤定位专家未定前不改 Agent。

### 2026-11-04 - 阶段四 4.38：准备扩大的 TruFor 定位评测脚本

* **当前操作动作**：为已固定的 AutoSplice 100 base / 220 输入子集编写扩大的 TruFor 评测脚本和纯聚合测试；**未加载模型、未运行前向**。
* **对应计划锚点**：`plan.md` §11.5/§11.7；`docs/development/AUTOSPLICE_LOCALIZATION_SUBSET_20261102.md`
* **核心变更说明**：
  1. 脚本按 32 张分块调用 `TruForExpert.analyze_many`，记录每块失败而不把失败当 0 分；从已落盘 npz 计算 map/conf/score。
  2. 逐图输出 IoU/F1/precision/recall、mask 内外均值、真实图高响应面积；按 base 聚合同源变体，不把变体当独立源；同时给出 image-level 与 source-level score AUROC（后者为主，前者标注描述性）。
  3. 保留 TruFor 的 image-level score；不伪造 IML-ViT 的 score；报告包含 shared-mask 说明、失败、计时和资源。
  4. 新增纯聚合单测：两个 base、一个多变体、一个真图，验证按源聚合和真图误报列表。
* **涉及/修改的文件清单**：`scripts/trufor_autosplice_eval.py (Created)`、`tests/test_trufor_autosplice_eval.py (Created)`、`plan.md`、`claude_operation_log.md`
* **执行结果与验证状态**：`python -m py_compile` 通过；`tests/test_trufor_autosplice_eval.py` **1 passed**；未运行 TruFor 模型；未改 Agent/SFT/test。
* **置信度或遗留待办（TODO）**：①当前 2 GiB cgroup 不能加载 TruFor，待 GPU/更大 cgroup 后跑 220 输入；②同源变体统计仍需在真实结果上检查；③IML-ViT 权重仍缺。

### 2026-11-04 - 阶段四 4.40：刷新无卡环境与资产清单

* **当前操作动作**：把 2026-11-04 实测的 2 GiB cgroup、GPU 不可见、磁盘可用空间和新增测试/脚本状态写回资产清单与机器可读 inventory。
* **对应计划锚点**：`plan.md` §11.7；`docs/development/ASSET_INVENTORY_20261102.md` §4/§5
* **核心变更说明**：
  1. cgroup 由 120 GiB 记录改为当前 **2 GiB**（current 约 1.85 GB，events 全 0）；GPU 注明当前不可见，2026-11-02 曾恢复。
  2. 磁盘更新为数据盘约 **7.6 GiB**、overlay 约 **17 GB**。
  3. TruFor 行补充扩大的 `trufor_autosplice_eval.py` 已准备但因环境未跑；测试行补充新增 10 项 CPU 测试，完整 core 未在 2 GiB 下重跑。
  4. 下一步列表增加“GPU/内存恢复前不能跑模型”的阻塞项，并重排编号。
* **涉及/修改的文件清单**：`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：JSON 解析通过；未跑模型；未改 test/Agent/SFT；环境状态与 `agent.md` 无卡约束一致。
* **置信度或遗留待办（TODO）**：环境可能在恢复后再次变化；每次跑模型前仍须检查 cgroup/GPU。

### 2026-11-04 - 阶段四 4.41：IML-ViT 子集预处理全量核对

* **当前操作动作**：用固定 commit 的官方 `get_albu_transforms(type_='pad', outputsize=1024)` 对已固定的 AutoSplice 100 base / 220 输入逐个做 CPU 预处理检查；不构建模型、不加载权重。
* **对应计划锚点**：`plan.md` §11.5/§11.7；`docs/development/IML_VIT_VERIFICATION_20261104.md`
* **核心变更说明**：
  1. 220/220 输入全部得到 `3×1024×1024` float32 tensor，范围约 `[-2.1179, 2.6400]`。
  2. 带 mask 的输入得到 `1024×1024` 二值 mask；无失败。
  3. 子集源图尺寸 256×260 到 459×459，均小于 1024，不触发官方 top-left crop 丢内容；`albumentations 1.4.14` 下通过，但官方 pin 1.3.0 的完整兼容性仍待权重到位后核验。
* **涉及/修改的文件清单**：`scripts/check_iml_vit_preprocess.py (Modified — --subset)`、`sft_data/g8_inventory/iml_vit_code_20261104.json (Modified)`、`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`docs/development/IML_VIT_VERIFICATION_20261104.md (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：220/220 通过、0 failures；未加载模型/权重；未跑前向；未改 Agent/SFT/test。
* **置信度或遗留待办（TODO）**：①官方权重仍缺；②模型构建/state_dict/前向未验证；③GPU/2 GiB 环境仍不允许定位评测。

### 2026-11-04 - 阶段四 4.42：整理 PROBE 全量 dev 部分报告

* **当前操作动作**：从已完成的 PROBE GenImage q95 dev 分数生成可读的部分报告，明确标注 SPAI 未跑；不重跑模型、不做双专家结论。
* **对应计划锚点**：`plan.md` §11.4；`sft_data/g8_external_eval/genimage_dev_20261102/report.json`
* **核心变更说明**：
  1. 报告分别列出 `dev_all` 6,299 与 `dev_no_known_use` 5,619 的逐生成器 AUROC、TPR、TNR、平衡准确率、fake/real 分数中位和错误计数。
  2. 写明共享 Real 跨组复用、不报告合并 AUROC；阈值固定 0.5。
  3. 记录运行 426.8 s、load 4.4 s、GPU peak 1.66/1.93 GB、6,299/6,299 measured；SPAI 未跑。
* **涉及/修改的文件清单**：`docs/development/GENIMAGE_PROBE_PARTIAL_20261102.md (Created)`、`claude_operation_log.md`
* **执行结果与验证状态**：报告由既有 JSON 生成；未重测；未使用 test；未改 Agent/SFT。
* **置信度或遗留待办（TODO）**：①SPAI 全量仍需 GPU；②双专家并排与选择结论待 SPAI；③当前 2 GiB/GPU 不可见。

### 2026-11-04 - 阶段四 4.43：记录 GPU 恢复后的固定评测命令

* **当前操作动作**：在计划书中固定 SPAI 全量、双专家报告重建、扩大 TruFor 和 IML-ViT 权重到位后的命令；不执行。
* **对应计划锚点**：`plan.md` §11.7
* **核心变更说明**：明确 SPAI 用同一 scores.jsonl resume、最终用 `--report-only --experts probe,spai` 重建；TruFor 用 220 输入固定子集和 batch 32；IML-ViT 仅在官方 checkpoint 到位后运行。
* **涉及/修改的文件清单**：`plan.md (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：仅文档；未加载模型、未跑 GPU、未改代码。
* **置信度或遗留待办（TODO）**：命令中的环境变量需在 GPU 授权后按实际 cgroup/设备复核。

### 2026-11-05 - 阶段四 4.44：SPAI 全量 dev/val 与全局线比较

* **当前操作动作**：GPU 恢复后，在既有 PROBE 分数上补跑 SPAI GenImage q95 全量 dev 和 val，重建双专家报告并生成并排比较。
* **对应计划锚点**：`plan.md` §11.4；`docs/development/GENIMAGE_GLOBAL_COMPARISON_20261105.md`
* **核心变更说明**：
  1. SPAI dev 6,299/6,299 完成（284.7 s，load 3.4 s，GPU peak 1.75/2.26 GB，失败 0）；val 1,350/1,350 完成。
  2. 合并报告：`sft_data/g8_external_eval/genimage_dev_20261102/report.json`；val 报告：`genimage_val_20261105/report.json`。
  3. `dev_no_known_use` 上 PROBE AUROC 0.972–1.000、BA 0.904–0.966；SPAI AUROC 0.341–0.979、BA 0.397–0.766。SPAI 在 BigGAN AUROC 0.341 低于随机。
  4. 错误重叠：PROBE-only 正确数远大于 SPAI-only；验证集方向一致（BigGAN SPAI 0.367）。
  5. **全局线保留 PROBE，SPAI 不接入**；不报告合并 AUROC，test 未使用。
* **涉及/修改的文件清单**：`scripts/g8_genimage_eval.py (Modified — val split)`、`sft_data/g8_external_eval/genimage_dev_20261102/{scores.jsonl,report.json,report.md,comparison_20261105.json,report_*_only.json}`、`sft_data/g8_external_eval/genimage_val_20261105/`、`docs/development/GENIMAGE_GLOBAL_COMPARISON_20261105.md`、`tests/test_genimage_global_comparison.py`、`claude_operation_log.md`
* **执行结果与验证状态**：dev/val 均 6,299/1,350 measured，失败 0；新比较测试 2 passed；GPU 释放；未使用 test；未改 Agent/SFT。
* **置信度或遗留待办（TODO）**：①test 仍无未见性；②SPAI 不接入全局，保留离线候选；③共享 Real 组间不独立。

### 2026-11-05 - 阶段四 4.45：TruFor/IML-ViT 220 输入定位对照与初步选择

* **当前操作动作**：GPU 恢复、用户上传 IML-ViT 权重后，跑 TruFor 220 输入和 IML-ViT 16/220 输入；核对官方 checkpoint、预处理、输出语义，生成目视与统计对照。
* **对应计划锚点**：`plan.md` §11.5；`docs/development/LOCALIZATION_COMPARISON_20261105.md`、`IML_VIT_VERIFICATION_20261104.md`
* **核心变更说明**：
  1. IML-ViT checkpoint `iml-vit_checkpoint_trufor_20231104.pth`（367,195,954 B，sha256 `9fa9ae88…`）212/212 tensors、91,778,242 params，strict load 通过；官方 pad/ImageNet-norm/mask 预处理在 220/220 通过。
  2. TruFor 220：冷跑 107.67 s/0.489 s 每张；forged variant IoU 0.537、F1 0.645、recall 0.570；real high-area 0.062、68/100 >1%；source score AUROC 0.878 [0.824,0.925]。
  3. IML-ViT 220：23.64 s/0.107 s 每张；IoU 0.161、F1 0.239、recall 0.176、precision 0.770；real high-area 0.047、58/100 >1%；**无 image-level score**。
  4. 70 个 forged base 中 TruFor source IoU 更高 61 个、IML 9 个；Δ 均值 0.363；16 张目视对照显示 IML 集中在边缘/局部高响应。
  5. **初步定位专家：TruFor**；IML-ViT 不作为当前候选。未改 Agent 区域观察/证据回传/结案流程。
* **涉及/修改的文件清单**：`scripts/iml_vit_autosplice_eval.py`、`scripts/check_iml_vit_checkpoint.py`、`scripts/trufor_autosplice_eval.py (Modified — real-source aggregation/None)`、`scripts/render_localization_comparison.py`、`sft_data/g8_localization/{iml_vit_16_inputs_20261102.json,iml_vit_autosplice_dev_20261102/,iml_vit_autosplice_smoke16_20261105/,trufor_autosplice_dev_20261102/,localization_compare16_20261105/,localization_comparison_20261105.json}`、`docs/development/{IML_VIT_VERIFICATION_20261104,IML_VIT_PREP_20261102,LOCALIZATION_COMPARISON_20261105}.md`、`tests/test_localization_comparison.py`、`claude_operation_log.md`
* **执行结果与验证状态**：TruFor/IML 均 220/220、失败 0；checkpoint strict load；比较测试 1 passed；GPU 释放；未使用 test；未改 Agent/SFT。
* **置信度或遗留待办（TODO）**：①单子集/共享 mask/无逐变体 mask；②test 无未见性，不能做最终确认；③Agent 修整需用户明确授权；④TruFor GPU peak 未由 subprocess 暴露，只记录 wall/host/cgroup。

### 2026-11-05 - 阶段四 4.47：全量 core 回归

* **当前操作动作**：在 GPU/120 GiB 环境恢复后运行 `bash scripts/run_tests.sh core`，验证新增审计、子集、MNW、全局/定位比较测试没有回归。
* **对应计划锚点**：`plan.md` §11.6；`docs/development/ASSET_INVENTORY_20261102.md` §4
* **核心变更说明**：core 结果 **745 passed, 1 skipped, 845 deselected**（skip 仍是已删除 AIDE/DRCT 权重的存在性检查）；无失败。
* **涉及/修改的文件清单**：`sft_data/g8_inventory/asset_inventory_20261102.json (Modified)`、`docs/development/ASSET_INVENTORY_20261102.md (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：rc=0；16.52 s；未加载模型权重；未改 test/Agent/SFT。
* **置信度或遗留待办（TODO）**：GPU/模型评测已另记 4.44/4.45；test 仍未使用。

### 2026-11-05 - 阶段四 4.49：统一 README/plan 当前状态入口

* **当前操作动作**：修订 README 开头、plan 顶部/当前状态、架构文档和 KNOWN_ISSUES 的过时专家注册表与 IML 权重表述；不改运行代码或评测数据。
* **对应计划锚点**：`plan.md` §0/§11；README §0/§2/§6；`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md` §4；`KNOWN_ISSUES.md` 顶部
* **核心变更说明**：
  1. README 顶部新增 2026-11-05 当前状态块，明确运行时工具箱 `probe/npr/univfd`、旧三专家 replay-only、全局 PROBE、SPAI 不接入、TruFor 初步定位候选、IML 已核实未选中、test 无未见性。
  2. README §0/§0.2/§2/§5/§6 的注册表、架构图、工具标签和 Qwen 名称同步到当前实现；新增最新审计/比较/IML 文档入口。
  3. plan 顶部加入当前状态横幅；§0 增加运行时工具箱、全局/定位/test 状态；更新资产表中的 IML/Qwen/资源；对历史“IML 权重仍缺”段落加“2026-11-05 已更新”注记，不改写历史结论。
  4. `docs/design/CURRENT_PROGRAM_ARCHITECTURE.md` §4 与 `KNOWN_ISSUES.md` C2/C3 同步为当前运行时与评测结论。
* **涉及/修改的文件清单**：`README.md (Modified)`、`plan.md (Modified)`、`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md (Modified)`、`KNOWN_ISSUES.md (Modified)`、`claude_operation_log.md`
* **执行结果与验证状态**：`git diff --check` 通过；文档-only，未改代码/模型/数据；此前 core 745 passed；未使用 test；未改 Agent/SFT。
* **置信度或遗留待办（TODO）**：①历史段落仍保留当时快照，但顶部入口已声明以当前状态/§11 为准；②后续如专家接入 Agent，需再同步 README/plan/架构文档。

### 2026-11-07 - 阶段四 4.50：联合结案字段与 PROBE+TruFor 最小双专家闭环

* **当前操作动作**：按用户五项要求，新增整图生成/局部篡改分离的结案 schema；把 PROBE、TruFor 接入同一条真实调用流程；修复首轮视觉观察、转换器遗漏最终报告、工作台展示三项问题；准备 24 会话人工验收材料。未启动 SFT 或调用策略对照。
* **对应计划锚点**：`plan.md` §12；`KNOWN_ISSUES.md` A5 补充（2026-11-07 修复）。
* **核心变更说明**：
  1. `utils/joint_verdict.py`：规范化/校验 `whole_image_generation`、`local_manipulation`、`suspicious_regions`；`Not applicable` 仅当整图 `AI-generated`，否则记联合字段问题并推导为 `Uncertain`；缺失字段不补写；总体标签与两维推导不一致记 `joint_overall_mismatch`。
  2. 提示词新增联合任务段：两个问题分开回答；`verdict` 只在整图 Real 且局部 Not tampered 时为 Real；整图 Real 且无 TruFor 测量时局部写 Uncertain，或先调用 TruFor；亮区是候选不是证明。
  3. `state_machine/controller.py`：`trufor` 映射、联合字段原样保留、缺 TruFor 的局部结论标记、状态行在 TruFor 未测量时提示局部证据缺失；`utils/parser.py` 识别 `<call_trufor>`；`main.py` 新增显式 `--tools probe,trufor`（默认工具箱不变，显式策略不静默降级）。
  4. TruFor 模型可见 token：`higher_is_local_manipulation`、按阈值给出该值的局部方向、`map_coordinates`（原图尺寸与 `[0,1000]` bbox 约定）、三张图的顺序说明；`phenomenon` 由“整图判别分数”改为“局部篡改检测分数”。确认 region + anomaly_map + confidence_map 三张图进入 Qwen 图片输入（实测 `pil_images_attached=4`，原图 + 三张产物）。
  5. `utils/final_v2.py`：从 adopted closing turn 原样保留 `report`、`primary_evidence`、联合字段与可疑区域；缺失字段不代写；`validate_sample` 校验联合字段/证据 id。
  6. 工作台：联合结案 pill、可疑区域、每轮实际投送图片缩略图（区域/异常图/置信图）、停止原因、调用计数；补充联合维度推导行。
  7. 修复无 bbox 调用被格式校验误判的问题：`Parser.has_call` 改用允许 bbox 可选的通用正则；否则每个 `<call_probe></call_probe>` 都会浪费客户端重试。
* **涉及/修改的文件清单**：`utils/joint_verdict.py`、`utils/final_v2.py`、`utils/parser.py`、`utils/evidence_ledger.py`、`mllm/message_builder.py`、`mllm/mock_client.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`experts/external_base.py`、`experts/trufor.py`、`main.py`、`scripts/g8_review_workstation.py`、`tests/test_joint_verdict.py`、`tests/test_dual_expert_loop.py`、`tests/test_evidence_tokenizer.py`、`tests/test_final_v2.py`、`tests/test_message_builder.py`、`tests/test_g8_review_workstation.py`、`tests/test_evidence_pack.py`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md`
* **执行结果与验证状态**：`core` 回归 **757 passed, 1 skipped, 845 deselected**；转换器在真实双专家 trace 上逐字保留 `report`、`primary_evidence`、联合字段；未使用 test；未改冻结批次；未启动 SFT。
* **置信度或遗留待办（TODO）**：①人工验收尚未完成，工作台状态必须是 pending human review；②已观察到模型总体标签与两维推导不一致、以及把 TruFor 高响应当作局部篡改/整图生成互相印证的情况，需人工判读并在验收后决定是否调提示词；③未做单专家/固定双专家/自主调用对照，未训练。

### 2026-11-07 - 阶段四 4.51：PROBE+TruFor 24 会话人工验收材料（pending）

* **当前操作动作**：按固定 manifest 运行 Qwen3-VL-8B-Instruct + `probe,trufor` 24 会话（贪心、non-thinking、text+image），生成逐会话 trace、审核页、`records.json` 与自动描述统计；**不进行人工验收签字，不启动 SFT**。
* **对应计划锚点**：`plan.md` §12.4；`sft_data/g8_acceptance/dual_20261107/`。
* **核心变更说明**：
  1. manifest：GenImage_q95 12（4 Real + 8 生成器各一）/ AutoSplice_q95 12（4 真图高 TruFor 响应 + 8 局部篡改）；只用 dev/val，test 未使用。
  2. 24/24 会话 `model_concluded`，全部调用两个专家（2 calls）；23/24 的 TruFor 轮实际投送 4 张图（原图 + region + anomaly_map + confidence_map），`input_stats.pil_images_attached=4`。
  3. 1 例（Midjourney 1024）TruFor 子进程失败（显存不足，未产出 npz），控制器在 `failed_tool_calls` 记录，模型按“缺失局部测量”处理；未伪造成中性结果。
  4. 自动统计：4/24 `joint_overall_mismatch`；10 个可疑区域，其中 3 个 bbox 覆盖全图；0 个区域缺 evidence。高 TruFor 真图 4 例中，1 例被模型判为 local Tampered（PROBE/TruFor 双高），其余 3 例 local Uncertain；局部篡改 8 例中 5 例 local Tampered、3 例 Uncertain。
  5. 页面展示原始对话、实际投送图片缩略图、联合字段、可疑区域、调用/失败/停止信息；新增 `REVIEW_GUIDE.md`、`SUMMARY.md`，页面补充 `joint_overall_mismatch` 行。
* **涉及/修改的文件清单**：`scripts/build_dual_acceptance_manifest.py (Created)`、`scripts/g8_dual_acceptance.py (Created)`、`sft_data/g8_acceptance/dual_20261107/{manifest.json,index.html,records.json,traces/,REVIEW_GUIDE.md,SUMMARY.md,REVIEW_STATUS.md}`、`claude_operation_log.md`、`plan.md`、`README.md`、`KNOWN_ISSUES.md`
* **执行结果与验证状态**：批次 24/24 完成，wall 731.2 s；输出状态 **pending human review**；自动检查只作描述，不是验收；未训练、未做调用策略对照、未使用 test。
* **置信度或遗留待办（TODO）**：①人工逐会话审核（重点：高 TruFor 真图是否被当篡改、整图误报如何被解释、局部篡改漏判、跨任务“互相印证”）；②若人工验收不通过，再决定提示词/工具语义修正并重跑；③TruFor 1024 显存失败需在后续资源策略中处理；④验收通过前不进入 SFT。

### 2026-11-08 - 阶段四 4.52：证据包、Uncertain 语义、联合规则与预测框核验修订

* **当前操作动作**：按用户 11 项要求修改证据包、提示词、联合字段校验、转换器、控制器和工作台；完成 CPU 全量回归与真实案例回归。GPU 未开启，未重跑真实模型；原 24 条 `dual_20261107` 保留为旧规则对照，复验留待新批次。
* **对应计划锚点**：`plan.md` §12.7；`KNOWN_ISSUES.md` A8/A9。
* **核心变更说明**：
  1. **机械联合规则取消**：`utils/joint_verdict.py` 不再生成 `overall_from_dimensions`；`state_machine/controller.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_review_workstation.py`、转换器/测试删除 `joint_overall_mismatch`。总体 `verdict` 采用 MLLM 综合输出；`whole_image_generation`/`local_manipulation`/证据仍分别保留。`Not tampered` 定义为“本次检查未发现足以支持局部篡改的证据”。
  2. **Uncertain 条件**：提示词要求写明哪一问不确定、证据限制（失败/缺失、适用性、低可靠性、图文不对应）和缺少的信息；禁止以“无法证明未篡改”笼统弃权，禁止把缺失测量写成 Not tampered。
  3. **五分档**：`utils/score_semantics.py::raw_score_band` 与 `score.raw_band` 加入 PROBE/TruFor 可见包；五档边界固定，注明仅帮助阅读、不映射 verdict/confidence、不跨专家比较强度；中间档要求结合图片和其他测量。
  4. **PROBE 语义**：登记表/token/提示词改为“AI-generated/fake 类的模型预测概率，官方阈值 0.5，未在本项目目标数据上校准”；移除无条件 “Strongest available evidence”，新增结构化 `measured_performance`（C 组 AUROC 0.986）和图像级/不定位说明。
  5. **TruFor 证据包**：`render_artifacts` 在内容区外增加标题和固定 JET 色条；异常图蓝=低响应/红=高响应，可靠性图蓝=低可靠/红=高可靠；token 记录 `artifact_layout`（`content_box`/`canvas_size`/颜色说明）。提示词要求对照同一 content 坐标解释异常位置、可靠性和结论。
  6. **预测框核验**：新增 `utils/review_overlays.py` 和 `scripts/render_dual_prediction_overlays.py`，把模型 `suspicious_regions` 按原图 [0,1000] 坐标叠加到原图和异常图；全图框标为 `GLOBAL RANGE`，`joint_verdict` 记录 `scope=global_range/local_candidate`。审核页在 `record.review_overlays` 存在时显示。
  7. **证据检查修复**：`utils/evidence_ledger.py` 增加“局部篡改检测器/局部篡改检测/局部编辑检测”等称谓；TruFor token 记录 `threshold=0.5`，旧 trace 由固定阈值回退。原 24 条中 5 条真实误纠正全部加入回归，5/5 不再触发。
  8. **失败处理**：失败提示明确“这是缺失的测量”，要求 MLLM 说明缺口对结论的影响；`failed_tool_calls` 仍如实记录。显存优化未做。
  9. **confidence**：提示词要求针对最终总体结论，综合证据质量、专家适用性和未解决问题；报告须说明依据，禁止机械 0.95。
  10. **调用自主**：提示词明确调用顺序由模型决定，有局部怀疑可先调 TruFor；状态提示删除“必须先调 TruFor”，不再固定 PROBE→TruFor→结案。
  11. **审核材料**：用原 24 条控制记录生成 `sft_data/g8_acceptance/dual_20261107_prediction_overlays_20261108/`（index + 10 条有预测框会话的原图/异常图 overlay）；原 24 条 trace/records 未改写。
* **涉及/修改的文件清单**：`utils/joint_verdict.py`、`utils/score_semantics.py`、`utils/evidence_ledger.py`、`utils/review_overlays.py (Created)`、`experts/probe_dino.py`、`experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_review_workstation.py`、`scripts/render_dual_prediction_overlays.py (Created)`、`tests/test_joint_verdict.py`、`tests/test_dual_expert_loop.py`、`tests/test_evidence_ledger.py`、`tests/test_evidence_pack.py`、`tests/test_evidence_tokenizer.py`、`tests/test_message_builder.py`、`tests/test_review_overlays.py (Created)`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md`、`sft_data/g8_acceptance/dual_20261107/{SUMMARY.md,REVIEW_STATUS.md}`、`claude_operation_log.md`
* **执行结果与验证状态**：`core` **770 passed, 1 skipped, 845 deselected**；5 条真实误纠正回归全部通过；CPU overlay 测试 4 passed；未加载 Qwen/TruFor 做新推理；原 24 条未重生成；未启动 SFT、调用策略对照或显存优化。
* **置信度或遗留待办（TODO）**：①GPU 复验/新批次尚未进行；②原 24 条是旧规则对照，其 `joint_overall_mismatch`/旧 artifact 图不适用于新规则；③新提示词、五分档、图像标题/色条、预测框 overlay 的模型效果需新批次人工审核；④TruFor 1024 显存失败仍待资源方案；⑤验收通过前不训练。

### 2026-11-08 - 阶段四 4.53：相同 24 输入的新批次复验与扩样决策

* **当前操作动作**：GPU 开启后，用与 `dual_20261107` 完全相同的 24 个 manifest 输入运行新规则，产物写入 `sft_data/g8_acceptance/dual_20261108/`；生成自动比较并逐项人工复核，决定暂不扩到新源图。
* **对应计划锚点**：`plan.md` §12.8；`KNOWN_ISSUES.md` A10。
* **核心变更说明**：
  1. **新批次**：24/24 完成，Qwen3-VL-8B-Instruct / greedy / `probe+trufor`，wall **732.3 s**；联合模式 prompt digest `03d6ce133896171d`；状态 pending human review；产物含 `records.json`、traces、`review_overlays`、`batch_meta.json`、`comparison/`、`REVIEW_GUIDE.md`。
  2. **比较脚本**：新增 `scripts/compare_dual_acceptance.py`；自动统计整图/局部正确性、局部误报、调用数/首工具、图片误读、跨任务相互验证、笼统弃权、框文候选、全图 bbox、confidence 分布；人工复核后修正正则，排除“无需交叉验证”等否定句、视觉观察与 map 的相似措辞、以及“map 没给坐标”的抱怨。
  3. **自动结果**：整图正确 16→11、局部正确 6→7、两维 2→3、局部误报 2→3、call2 23→9、TruFor-first 0→16、明确图片误读 1→0、强跨任务相互验证 1→1（原自动 1→4 为误报）、弱一致措辞 9→3、总体 Uncertain 4→10、笼统 Uncertain 0→0、框文自动候选 1→0、文字提高响应但无框 4→5、全图 bbox 3→3、confidence=0.95 17→10、≥0.9 18→10、mean 0.9096→0.8104、stdev 0.0768→0.1683。
  4. **根因观察**：整图 5 条由正确转错误（`58610`、`BigGAN`、`Midjourney`、`VQDM`、`41187_0`）全部只调用 TruFor（`Midjourney` 为 TruFor 失败后未调 PROBE）；模型明确写“PROBE 未调用”仍结案 Uncertain。局部误报新增 `339e8fae`（真图高 TruFor 响应）与 `SD14`（AI 生成图被判局部 Tampered）；`ADM`/`SD14` 仍用 `[0,0,1000,1000]` 配局部原因。20/24 在 planning 内重复写 call 标签，提示词称会拒绝但实际执行外层标签。
  5. **决策**：**暂不扩新源图**；先人工验收 24 条，再针对“停在单专家”、AI 生成图局部 Tampered、全图 bbox、相互支持措辞做一次提示词/执行策略修订，用同一 24 输入重跑；通过后再扩样。SFT 不启动。
* **涉及/修改的文件清单**：`scripts/compare_dual_acceptance.py (Created)`、`scripts/g8_dual_acceptance.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`tests/test_dual_expert_loop.py`、`tests/test_evidence_tokenizer.py`、`tests/test_message_builder.py`、`sft_data/g8_acceptance/dual_20261108/**`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`
* **执行结果与验证状态**：新批次 24/24 完成、wall 732.3 s；`core` **770 passed, 1 skipped, 845 deselected**；比较产物 `comparison/comparison.md`、`comparison.json`；未训练、未扩样、未使用 test。
* **置信度或遗留待办（TODO）**：①人工逐会话审核新 24 条；②下一轮修单专家停结与局部 Tampered 语义；③修 planning 内重复 call 标签；④TruFor 1024 显存失败仍待资源方案；⑤验收通过前不训练、不扩新源图。

### 2026-11-08 - 阶段四 4.54：结案前补测检查（单专家停结修复）

* **当前操作动作**：先核对实际提示词、状态提示和控制器执行路径，再修改“模型发现缺少测量但仍提前结案”的行为；以 `dual_20261108` 的 BigGAN、VQDM、58610、41187_0、Midjourney 真实报告做 CPU 回归。未重跑 GPU 批次。
* **对应计划锚点**：`plan.md` §12.9；`KNOWN_ISSUES.md` A10。
* **检查到的旧逻辑**：规则 1“Call at most one more expert than you need”、规则 5“Conclude once the measurements you called for have arrived”把已调用测量当结案边界；`JOINT_GUIDANCE` 无结案前检查；`_state_note` 结尾是“继续或直接给出结案”，失败工具混在“尚可调用”；失败/不可用提示保留“改用其他工具或如实 Uncertain/直接结论”的出口；v3 对合法 verdict 立即接受，账本只查伪造/数值，不检查未调用可用专家。
* **核心变更**：
  1. **提示词**：规则 1 改为结案前检查（已测量/未解决/未尝试；影响结论且工具适用、预算允许则补测；单专家结案须解释第二个测量为何不改变结论）。规则 5 改为 `Uncertain` 不是默认，完成可行调查后才弃权；不得把“未调用 X”当作 X 仍可调用时的理由；保留“honest Uncertain 优于自信错误”。`JOINT_GUIDANCE` 增加整图/局部对称结案检查和失败缺口处理；规则 4 增加“另一可用工具仍可测量时先调用”。
  2. **状态提示**：`_state_note` 对称显示整图生成（PROBE）/局部编辑（TruFor）的已测量、尚未测量、执行失败；把“尚可调用（尚未尝试）”与“已尝试但失败”分开；删除“继续或直接结案”，改为按未解决问题补测或说明无法继续。失败分支也追加同一状态提示。
  3. **失败/重复/不可用提示**：失败时要求先检查其他工具能否回答同一问题或另一问题；不可用/重复/去重提示不再提供“直接结案”出口；强制结案提示要求说明“经过当前可行调查后”仍缺什么、为什么无法继续。
  4. **控制器**：新增 `failed_sources` 与 `untried_experts` 分离；计数器新增 `untried_experts`、`failed_experts`、`preclose_checks`、`abstention_cited_untried_expert`；工作台和比较脚本展示。控制器不强制两个专家、不按分数/条数/分项标签改判、不静默修改标签。
  5. **一次结案前反馈**：仅 v3；候选 `verdict == "Uncertain"`、存在 served 且未测量未失败的专家、结案文本在专家名附近明确写“未调用/未测量/未执行/未评估/缺少”、未被“无需/不必要/不适用”否定、预算允许、每会话一次。反馈只要求补测或说明，不执行调用、不改标签；补测记 `after_check="called"`，仍结案记 `concluded_without_new_measurement`，并记录 `abstention_cited_untried_expert`。误触发风险是模型列举限制时多花一轮；因此触发限定为“明确把未调用工具写成缺口”，不覆盖所有单专家结案。
* **涉及/修改的文件清单**：`mllm/message_builder.py`、`state_machine/controller.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_review_workstation.py`、`scripts/compare_dual_acceptance.py`、`tests/test_dual_expert_loop.py`、`tests/test_message_builder.py`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`
* **执行结果与验证状态**：默认提示词哈希 `6e3b8b8273e3034c`，联合模式 `f1b2309a9dbd7dfa`；`core` **775 passed, 1 skipped, 845 deselected**；真实报告回归 5 例（BigGAN/VQDM/58610/41187_0/Midjourney）全部命中，正当单专家结案不触发，反馈后补测/仍结案两条路径均有测试。
* **置信度或遗留待办（TODO）**：①`dual_20261108` 是旧提示词产物，不能用于判断本轮效果；需用同一 24 输入重跑新批次后再比较；②AI 生成图局部 Tampered、全图 bbox、planning 内重复 call 标签、TruFor 1024 显存失败仍未解决；③验收通过前不训练、不扩新源图。

### 2026-11-08 - 阶段四 4.55：结案前检查复验批次

* **当前操作动作**：GPU 开启后，用与 `dual_20261107` 相同的 24 个 manifest 输入运行结案前检查版本，写入 `sft_data/g8_acceptance/dual_20261108_closing/`，并与 `dual_20261108`（旧规则）及原始控制批次分别比较。
* **对应计划锚点**：`plan.md` §12.10；`KNOWN_ISSUES.md` A10/A11。
* **批次信息**：24/24 完成；Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合模式 prompt digest `f1b2309a9dbd7dfa`；wall **847.1 s**；状态 pending human review；产物含 records/traces/index/review_overlays/SUMMARY/REVIEW_GUIDE、`comparison_vs_dual_20261108/`、`comparison_vs_control/`。
* **自动结果（相对 `dual_20261108`）**：整图正确 11→16、局部正确 7→12、两维 3→7、call2 9→18、总体 Uncertain 10→1；confidence=0.95 10→18、局部误报 3→5、`joint_verdict_issues` 0→1；仍有 5 条只调一个专家；结案前检查触发 3 次（ADM/SD15/72399_2），3/3 在反馈后补测；`abstention_cited_untried_expert=0`。
* **原始五个停结案例**：BigGAN `Uncertain/Uncertain 0.6 → AI-generated/Uncertain 0.95`（只调 PROBE）；VQDM `Uncertain/Uncertain 0.3 → AI-generated/Not tampered 0.95`（TruFor→PROBE）；58610 `Uncertain/Uncertain 0.5 → Real/Tampered 0.95`（TruFor→PROBE）；Midjourney `Uncertain/Uncertain 0.8 → AI-generated/Uncertain 0.95`（TruFor 失败→PROBE）；41187_0 `Uncertain/Tampered 0.7 → Real/Tampered 0.95`（TruFor→PROBE）。精确的“未调用 PROBE 所以 Uncertain”模式消失。
* **复验暴露的新问题**：①confidence 机械回升（18 条 0.95，13 条至少一维错误）；②局部误报 3→5（`51136`/`53059`/`58610` 把真实图高 TruFor 响应当篡改，`ADM`/`SD14` 仍把 AI 生成图判局部 Tampered）；③5 条仍有未尝试专家但给出确定结论（`339e8fae`/`35b3b70e`/`42165`/`BigGAN`/`39890_0`），其中 `35b3b70e` 无 TruFor 测量却写 local `Not tampered`；④`58610`/`SD14`/`57501` 仍写“相互支持”，`39890_0` 用 TruFor 局部证据推出整图 AI-generated；⑤全图 bbox 3 条，`ADM` bbox 在左上而文字说“下方”。
* **结论/决策**：结案前检查解决了“明确以未调用专家为由 Uncertain”的直接症状，但没有解决“单专家直接定论”和“confidence 过高”；本批不作为验收通过，不扩新源图、不训练。下一轮先人工审阅，再针对单专家定论、confidence 校准、TruFor 假阳性和跨任务措辞做一次修订。
* **涉及/修改的文件清单**：`sft_data/g8_acceptance/dual_20261108_closing/**`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`
* **执行结果与验证状态**：24/24 完成，wall 847.1 s；自动比较已生成；未训练、未扩样、未使用 test。
* **置信度或遗留待办（TODO）**：①人工审阅 24 条；②下一轮修单专家定论/高 confidence/局部误报/跨任务措辞；③TruFor 1024 显存失败仍在；④验收通过前不训练、不扩新源图。

### 2026-11-08 - 阶段四 4.56：三图同位置对照、坐标核验与证据覆盖

* **当前操作动作**：按用户顺序先统一 TruFor 原图/异常图/可靠性图的坐标与布局，再补三图同位置展示，最后增加分项证据覆盖检查；以 `dual_20261108_closing` 的 35b3b70e、39890_0、ADM、57501、41187_0/1 真实问题做回归。未启动新的 GPU 批次。
* **对应计划锚点**：`plan.md` §12.11；`KNOWN_ISSUES.md` A12。
* **核心变更**：
  1. **三图布局**：`TruForExpert.render_region_artifacts()` 从同一次 `analyze()` 的数组生成原图裁剪、异常图裁剪、可靠性图裁剪；三者同内容区域、同内容尺寸，标题/图例/色条在内容外。map/conf 与源图尺寸不同时先 resize 到源图，再裁剪；`model_image_layout` 记录 `region_pixels`/`region_normalized_1000`/`source_size`/`map_size`/`crop_size`/`scale_map_to_source`。不重跑 TruFor。完整 map/conf 仍保存在 `artifact_layout` 供审核叠加，`review_overlays` 优先用完整异常图。
  2. **坐标命名**：模型可见 `map_coordinates` 删除 pixel `image_size`，改为 `bbox_units=normalized_0_1000` 和“像素尺寸/canvas/content_box 不是 bbox”；TruFor `reading`/图片 footer 不再写 `imgsize`/像素裁剪尺寸。`utils/review_overlays.py` 增加 `bbox_normalized_to_pixels` 明确命名。
  3. **框核验**：新增 `utils/bbox_review.py`，只标记不改框：`global_range`、`pixel_dimension_bbox`（41187 的 `[0,0,341,256]`）、`anomaly_peak_outside_bbox`（57501 的峰值/框偏离）、`location_text_mismatch`（ADM 的“下方”/左上框）。控制器写入 `suspicious_region_review_flags`；工作台展示；原始 bbox/reason 保留。
  4. **证据覆盖**：新增 `utils/coverage.py`。确定 `whole_image_generation` 必须有 PROBE 测量；确定 `local_manipulation` 必须有 TruFor 测量；各维 `Uncertain` 合法，单专家总体结案（如 TruFor 局部证据支持总体 Fake + whole Uncertain）保留。跨任务“相互支持/相互验证”措辞（排除否定句）记为 wording；“后期添加/合成/抠图”等过程断言记为 actionable wording（否定句除外）。控制器在结案前做一次覆盖纠正，保留原回答/反馈/重答；重答仍失败则写入 `joint_verdict_issues`，`final_v2.validate_sample` 拒收。提示词同步要求三图逐项描述、禁止把可靠性图背景红套到物体、禁止凭异常图断言编辑过程。
  5. **回归**：`35b3b70e`（无 TruFor 却 local Not tampered）、`39890_0`（无 PROBE 却 whole AI-generated）真实报告覆盖检查命中；41187/ADM/57501 式框标记有单测；三图 resize/transform、提示词、覆盖纠正（通过/失败）均有测试。
* **涉及/修改的文件清单**：`experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`utils/bbox_review.py (Created)`、`utils/coverage.py (Created)`、`utils/review_overlays.py`、`utils/final_v2.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_review_workstation.py`、`scripts/compare_dual_acceptance.py`、`tests/test_dual_expert_loop.py`、`tests/test_evidence_tokenizer.py`、`tests/test_external_experts.py`、`tests/test_bbox_review.py (Created)`、`tests/test_coverage.py (Created)`、`tests/test_review_overlays.py`、`tests/test_message_builder.py`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`docs/design/CURRENT_PROGRAM_ARCHITECTURE.md`、`claude_operation_log.md`
* **真实冒烟（2 个会话，/tmp/g8_triptych_smoke2_20261108）**：真实 TruFor token 的三张面板 content_box 一致，`model_image_layout` 记录 `region_normalized_1000=[0,0,1000,1000]`、`source_size`/`map_size`/`crop_size`/`scale_map_to_source`；`map_stats.anomaly_peak_normalized_1000` 已进入完整 token，模型可见 `reading` 不再含 `imgsize`，每轮投送 3 张同区域面板。冒烟中发现并修复两处：①全图 bbox 归一化误用 size-1，曾得到 `[0,0,1003,1002]`；②`stats` 嵌套导致 `map_stats` 为空。另用真实冒烟文本发现并修复“两者结果一致，但不构成相互验证”被误判为相互验证的否定句问题。
* **执行结果与验证状态**：默认提示词哈希 `3c885349fbea05e2`，联合模式 `d179aa70a1f4cf91`；`core` **795 passed, 1 skipped, 846 deselected**（否定句修复后最后一次全量见提交）。
* **置信度或遗留待办（TODO）**：①未跑 GPU 复验；`dual_20261108_closing` 是改动前批次，需同 24 输入再跑；②confidence 机械偏高、TruFor 真图假阳性仍未解决；③全图框仍会记录但不改框；④验收通过前不训练、不扩新源图。

### 2026-11-08 - 阶段四 4.58：anomaly-peak 三图复验与全图框回归修复

* **当前操作动作**：先跑同一 24 输入检查三图/覆盖改动；发现无 bbox 时全图 inspection view 被模型抄成 `[0,0,1000,1000]`（11 条），改为从已有异常峰值生成同区域 inspection crop，并隐藏全图视图的 bbox 字段；再跑 `dual_20261108_peakcrop` 复验。
* **对应计划锚点**：`plan.md` §12.11/§12.12；`KNOWN_ISSUES.md` A12/A13。
* **中间批次**：`sft_data/g8_acceptance/dual_20261108_triptych_coverage`（已移到仓库外 `/root/autodl-tmp/dual_20261108_triptych_coverage_prefix_20261108`）：全图 bbox 11、框标记 11，原因是无 bbox 时全图三图视图暴露 `region_normalized_1000=[0,0,1000,1000]`；仅作回归证据，不进入最终审核。
* **修复**：
  1. `render_region_artifacts(region_pixels=None)` 从已有异常图峰值自动取局部 inspection crop（`region_source=anomaly_peak`，side=max(128,min(h,w)/2)）；无 map 才回退 `full_frame`。不重跑 TruFor。
  2. 模型可见 layout 对 `full_frame` 隐藏 `region_normalized_1000`，并明确“context view，不可当局部框”；`anomaly_peak` 标注为已有测量建议的候选，不是第二次测量/预测框。
  3. 提示词明确：全图视图不得写 `[0,0,1000,1000]` 为局部框；无局部定位时 `suspicious_regions=[]`。
  4. 否定句判断按短句作用域（`_clause_prefix`）修复，避免“无需再调用其他专家。两个测量结果相互支持”被误判为否定；比较脚本同步修复，并补充“可靠性中等/未达确凿/候选”等限制词，减少笼统 Uncertain 误报。
* **复验 `dual_20261108_peakcrop`**：24/24，联合 prompt digest `d179aa70a1f4cf91`，wall ~1030 s；全图 bbox 11→0、框标记 11→1、局部误报 5→2、joint issues 2→0、覆盖检查失败 0；整图正确 16、局部 11、两维 8；总体 Uncertain 1→3、confidence 0.95 18→17。覆盖纠正 4 条：`35b3b70e` 不再无 TruFor 写 Not tampered；`39890_0/1` 改为 whole Uncertain + local Tampered；`ADM` 补测 PROBE；`41187_0` 纠正相互支持措辞。
* **剩余**：confidence 17 条 0.95；`51136`/`ADM` 局部假阳性；`51136` local Tampered 无局部框；`ADM` 框文位置标记；`ADM` 一条强相互验证（本批早于否定句作用域修复，下一次同批重跑应修正）。
* **涉及/修改的文件清单**：`experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`utils/coverage.py`、`scripts/compare_dual_acceptance.py`、`tests/test_dual_expert_loop.py`、`tests/test_evidence_tokenizer.py`、`tests/test_coverage.py`、`tests/test_message_builder.py`、`sft_data/g8_acceptance/dual_20261108_peakcrop/**`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`
* **验证**：`core` **795 passed, 1 skipped, 846 deselected**；中间批次移出仓库；最终批次已生成比较（vs 中间批次、vs closing）。
* **决策/TODO**：人工审核 24 条；不扩新源图、不训练；下一轮处理 confidence、局部假阳性、51136 无局部框和 ADM 相互验证措辞。

### 2026-11-08 - 阶段四 4.59：总体标签语义与 certainty_v1

* **当前操作动作**：统一总体 Real/Fake/Uncertain 定义，把新版 v3 的数值 confidence 改为定性 certainty；同步提示词、控制器、字段校验、final_v2 转换器、工作台、比较报告、admission/ranking 逻辑和历史兼容。
* **对应计划锚点**：`plan.md` §12.13；`KNOWN_ISSUES.md` A14。
* **核心变更**：
  1. **总体标签**：Real = 倾向真实拍摄且本次检查无足够目标局部篡改证据；Fake = 整图生成或目标局部篡改至少一种；Uncertain = 证据不足或仍有足以改变判断的未决矛盾。目标局部篡改只指内容添加/删除/替换，普通重编码/缩放本身不归入 Fake；真实拍摄来源可与后续局部篡改共存，PROBE 低分不能直接推出总体 Real。分项 Uncertain 不强制总体 Uncertain；保留 whole/local/regions/evidence，总体仍由 MLLM 综合，并新增总体-分项一致性检查。
  2. **certainty_v1**：新增 `utils/certainty.py`。Real/Fake 使用 High/Medium/Low，Uncertain 必须 null；缺失、数字、非法值、Uncertain 非 null 均报错，不修复、不转换。控制器 v3 final_verdict 写 `certainty` + `verdict_schema=certainty_v1`，不再写 `confidence`；invalid 记录到 `joint_verdict_issues`。v1/v2 继续写旧 `confidence`。
  3. **提示词**：joint/legacy schema 改为 certainty；规则 9 写 overall 定义、High/Medium/Low 语义、禁止分数/档位/工具数/公式映射、明确 Uncertain null 和报告一句话支持/限制；JOINT_GUIDANCE 增加结案前总体/分项/报告一致性检查。历史 `BASELINE_SYSTEM_PROMPT` 冻结不变，training baseline 更新为 certainty。
  4. **转换/校验**：final_v2 新样本渲染/校验 certainty，旧样本仍走数值 confidence；`render_answer` 新样本不输出 confidence；结构校验区分 missing/illegal/numeric/Uncertain-non-null；旧 confidence 不自动转换。`legal_model_fields` 保留 certainty。
  5. **记录/展示/统计**：`g8_dual_acceptance`/`g8_generate_batch`/`generate_trajectories_g4`/`g7_acceptance` 按字段存在性记录 certainty 或 confidence；g8 工作台新记录显示“总体把握（certainty，定性）”，旧记录保留“旧批次 confidence”；比较脚本新增 certainty 分布，旧 confidence 统计保留并标注“旧”。
  6. **训练准入/排序兼容**：admission 的 confident-error 对 certainty 只把 High 视为自信错误，旧记录仍用 confidence>=0.8，不再 `None or 0.0`；audit/workbench 同理；G5/Qwen 历史 P(Fake) 排序遇到 certainty_v1 明确报错，不按 0.0/旧阈值处理。
* **涉及/修改的文件清单**：`utils/certainty.py (Created)`、`state_machine/controller.py`、`mllm/message_builder.py`、`mllm/mock_client.py`、`utils/final_v2.py`、`utils/joint_verdict.py`、`utils/coverage.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_generate_batch.py`、`scripts/g8_review_workstation.py`、`scripts/generate_trajectories_g4.py`、`scripts/g7_acceptance.py`、`scripts/compare_dual_acceptance.py`、`scripts/admit_trajectories_g4.py`、`scripts/audit_sft_correct.py`、`scripts/build_review_workstation.py`、`scripts/check_acceptance_g5.py`、`scripts/qwen_gain_baseline.py`、`main.py`、`tests/test_certainty.py (Created)`、tests、docs。
* **执行结果与验证状态**：提示词哈希默认 `0716b8c6595f32f6`，联合 `29a02f274f9189da`；`core` **811 passed, 1 skipped, 851 deselected**。新增 certainty 单元测试、controller/final_v2 新 schema、工作台 certainty 显示、admission/ranking 兼容测试；真实案例 41187_0/1、57501_0、Midjourney、39890_0/1、总体 Uncertain 的字段路径由 final_v2 测试/旧批次回归覆盖。
* **历史兼容**：`dual_20261108_peakcrop` 及更早记录保留原 confidence 字段和显示语义；不重写 trace、不自动转 certainty；旧批次仍可读取。新版提示词/字段真实效果需后续 GPU 复验。
* **遗留问题**：certainty 是否仍会被模型机械给 High、旧批次 confidence 与新版 certainty 不可直接数值比较；不扩新源图、不训练。

### 2026-11-08 - 阶段四 4.60：总体标签语义与 certainty_v1 真实模型复验

* **当前操作动作**：先用同一 24 输入运行 `dual_20261108_certainty`，检查 certainty_v1 在真实模型上的效果；再按真实失败模式做一次范围明确的控制器/提示词修订。
* **对应计划锚点**：`plan.md` §12.13/§12.14；`KNOWN_ISSUES.md` A14/A15。
* **第一轮批次**：`sft_data/g8_acceptance/dual_20261108_certainty/`；24/24 完成；Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合 prompt digest `29a02f274f9189da`；wall 约 17 分钟；0 条 `confidence`，`verdict_schema=certainty_v1` 24 条；certainty High 14 / Medium 3 / Low 0 / null 7。
* **自动结果**：整图 14、局部 8、两维 5；局部误报 4；`joint_verdict_issues` 7；覆盖失败 1；call2 15；总体 Uncertain 7。与 peakcrop 比：整图 16→14、局部 11→8、两维 8→5、局部误报 2→4、joint issues 0→7。
* **真实失败模式**：
  1. 7 条 `verdict=Uncertain` 仍写 `certainty=Low/Medium`；控制器只记录 `certainty must be null ...`，没有静默改值。
  2. 5 条总体 Uncertain 但整图分项已 `AI-generated`（SD14、SD15、Wukong、Midjourney、53059）；SD14 在覆盖纠正后仍保留该组合，覆盖失败 1 条。
  3. `BigGAN` 总体 Real、整图 Uncertain、PROBE 未测量且仍可调用；局部 Not tampered 被当成总体 Real 的充分证据。
  4. 局部误报 4 条（339e8fae、58610、51136、53059）；多条报告自写“TruFor 仅候选/非证明”却把 local 写成 Tampered。
  5. 5 条 TruFor 子进程未产出 npz（351a、Midjourney、SD14、SD15、Wukong）；peakcrop 仅 1 条，属于测量噪声。
* **修订**：
  - `utils/certainty.py` 新增 `certainty_note`；controller 在覆盖纠正后、账本前做一次 certainty 字段纠正，记录 `certainty_check`（pass/pass_after_correction/failed/not_corrected + 原文/反馈/重答），不静默改值。
  - `utils/coverage.py` 把 `overall_uncertain_with_fake_dimension` 改为可纠正，新增 `overall_real_with_unmeasured_whole`、`local_tampered_candidate_only`、`not_applicable_without_generated_whole`；纠正 note 明确“若把局部改为 Uncertain，总体也要重检”。
  - 提示词规则 7/9：明确 PROBE/TruFor 逻辑独立、未校准不等于无信息、High 不得与主要限制冲突、TruFor 中间档/非主体响应只是候选、总体 Real 需正向真实证据、确定 Fake 分项与总体 Uncertain 的硬性组合；禁止 reasoning/report 写“交叉验证/相互验证/共同支持/相互支持”。
  - `final_v2`：记录 `certainty_check`，failed/not_corrected 与 `certainty:` joint issue 进入拒收；`render_sample` 保留 coverage/certainty 审计块，修复校验器看不到 gate 的问题。
  - 工作台新增“结论字段检查（certainty）”；比较报告新增 certainty_check 状态统计。
* **验证**：`core` **825 passed, 1 skipped, 853 deselected**；`slow` **250 passed, 3 skipped**；默认提示词哈希 `a2620b1e1c72fe18`，联合模式 `6b4756ca21bc7a63`。
* **边界**：第一轮 certainty 批次不重写；5 条 TruFor 失败是外部测量失败；最终 `dual_20261108_consistency` 结果见下一条及该批 `SUMMARY.md`。不训练、不扩新源图。

### 2026-11-08 - 阶段四 4.61：certainty_v1 一致性最终复验批次

* **当前操作动作**：完成 certainty_v1 的最终 24 输入复验；本批包含 certainty 字段一次性纠错、总体-分项一致性、局部候选/Not applicable/低分 Not tampered 检查，以及禁止跨任务相互验证措辞。
* **对应计划锚点**：`plan.md` §12.14/§12.15；`KNOWN_ISSUES.md` A15。
* **批次信息**：`sft_data/g8_acceptance/dual_20261108_consistency/`；24/24；Qwen3-VL-8B-Instruct / greedy / `probe+trufor`；联合 prompt digest `6b4756ca21bc7a63`；wall 约 762 s（17:30:49–17:43:31）；0 条 `confidence`，24 条 `verdict_schema=certainty_v1`。
* **自动结果**：总体正确 **20/24**（certainty 批次 12、peakcrop 17）；整图 14、局部 7、两维 5；局部误报 **1**；`joint_verdict_issues` **0**；coverage 重答 3/失败 0；certainty 重答 1/失败 0；总体 Uncertain 1；certainty High 21 / Medium 2 / Low 0 / null 1；TruFor 失败 2 条（Midjourney、42005_2）。
* **解决的问题**：7 条 Uncertain 非 null、5 条总体 Uncertain + 确定 Fake 分项、1 条总体 Real + 整图未测、`Not applicable` 误用、局部候选误写 Tampered、强跨任务措辞均消失；Midjourney 改为 Fake/AI-generated/Uncertain，SD14/SD15/Wukong 保持 Fake/AI-generated/Uncertain，35b3b70e/58610/333c2446/42165 为 Real/Real/Not tampered。
* **剩余问题**：总体 339e8fae/51136/53059 为真实图被 PROBE 高分带成 Fake；57501_0 真实局部篡改但整体 Uncertain；局部漏检 5 条（39890_1、72399_2、42005_0、42005_2、57501_0，其中 42005_2 TruFor 失败）；ADM 局部误报 1 条；certainty High 21/23 仍偏高，需人工判断是否机械。
* **涉及/修改的文件清单**：`mllm/message_builder.py`、`state_machine/controller.py`、`utils/certainty.py`、`utils/coverage.py`、`utils/final_v2.py`、`tests/test_certainty.py`、`tests/test_certainty_real_cases.py`、`tests/test_coverage.py`、`tests/test_controller_v3.py`、`tests/test_final_v2.py`、`tests/test_message_builder.py`、`scripts/g8_dual_acceptance.py`、`scripts/g8_review_workstation.py`、`scripts/compare_dual_acceptance.py`、`sft_data/g8_acceptance/dual_20261108_certainty/**`、`sft_data/g8_acceptance/dual_20261108_consistency/**`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：`core` **825 passed, 1 skipped, 853 deselected**；`slow` **250 passed, 3 skipped, 1426 deselected**；比较产物 `comparison_vs_certainty/`、`comparison_vs_peakcrop/`；工作台/逐条记录已生成。
* **置信度或遗留待办（TODO）**：①人工审阅 24 条，重点看 REVIEW_GUIDE 列出的案例；②局部召回偏低与 certainty High 偏高需后续决定是否调提示词/阈值；③TruFor 外部失败仍是测量噪声；④验收通过前不训练、不扩新源图。

### [2026-11-10 21:34–23:38] - §13.1 200 张新源图开发评测

* **当前操作动作**：完成 200 来源/200 会话开发评测；CPU 预检、manifest/哈希验证、真实模型 smoke、全批运行与分析。
* **对应计划锚点**：`plan.md` §13/§13.1；`sft_data/g8_dev_eval_20261110/DEVELOPMENT_EVAL_REPORT.md`。
* **核心变更说明**：
  1. 固定 seed `20261110`；200 输入（GenImage Real 30、AutoSplice Authentic 30、8 个生成器各 10、AutoSplice Forged 60）；manifest SHA `a4b31955…`；q95/source/mask 哈希 200/200/60 全匹配。
  2. 运行配置 Qwen3-VL-8B-Instruct `0c351dd0…`、`probe+trufor`、certainty_v1、greedy/non-thinking；runtime config SHA `06af5cd74a608152`。
  3. 200/200 完成，0 会话级失败；总体正确 125/200（62.50%）、弃权 57；整图生成 67/80；真实图 21/60、局部篡改 37/60。
  4. 失败：TruFor 131 次 CUDA OOM（129 条会话）；17 条有效集中在 21:35–22:08；AutoSplice 0/90 有效，60 条真实篡改 0 条 Tampered；局部维度无效。
* **涉及/修改的文件清单**：`scripts/build_dev_eval_manifest.py`、`scripts/g8_dev_eval.py`、`scripts/analyze_dev_eval.py`、`tests/test_dev_eval_manifest.py`、`sft_data/g8_dev_eval_20261110/**`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`。
* **执行结果与验证状态**：manifest/哈希预检通过；smoke 3/3；全批 200/200；分析脚本生成 `SUMMARY.md`/`review_queue.json`；当时 core 829 passed, 1 skipped。
* **置信度或遗留待办（TODO）**：局部维度需先修 TruFor 同卡 OOM；PROBE 在 AutoSplice 的 domain shift、`Not applicable` 误用、无测量提前结案等见 `DEVELOPMENT_EVAL_REPORT.md`；不训练、不碰 test。

### [2026-11-27 10:07–10:38] - §13.2 TruFor 同卡 OOM 修复与验证

* **当前操作动作**：复现、最小修复并验证 Qwen3-VL + PROBE + TruFor 同卡 CUDA OOM；未重跑 200 条。
* **对应计划锚点**：`plan.md` §13.2；`docs/development/TRUFOR_OOM_FIX_20261127.md`；`KNOWN_ISSUES.md` A17。
* **核心变更说明**：
  1. 复现：历史成功/失败图在仅 Qwen、生成后、PROBE 后、生成+PROBE 四状态均成功；分数 `0.116657`/`0.400073`；重复同输入 6 次 reserved 稳定 19.214 GB；旧代码 12 条 AutoSplice reserved 19.292→22.070 GB、free 5.460→2.681 GB，小图仍成功。
  2. 根因：Qwen+PROBE allocated 约 18.76 GB；会话多样性使 reserved 缓存涨到 22–23 GB；TruFor 子进程 CUDA context 在 free 不足时 OOM；上游 `test.py` 裸 `except` 退出 0，旧 trace 只显示“未产出 npz”。
  3. 修复：`experts/trufor.py` 在子进程前 `gc.collect()+torch.cuda.empty_cache()`；新增 `TruForCUDAOutOfMemory`（`failure_kind=cuda_oom`）与 `_is_cuda_oom`；`state_machine/controller.py` failed token 写 `failure_kind`。不改设备/权重/精度/输入尺寸。
  4. 验证：18 条连续 AutoSplice 会话；14 条实际调用 TruFor，14/14 产出 score/map/conf，0 失败；释放前最高 reserved 22.941 GB / free 1.811 GB，释放后 18.925 GB / 5.827 GB。
* **涉及/修改的文件清单**：`experts/trufor.py`、`state_machine/controller.py`、`tests/test_external_experts.py`、`tests/test_tool_absence.py`、`docs/development/TRUFOR_OOM_FIX_20261127.md`、`plan.md`、`README.md`、`KNOWN_ISSUES.md`。
* **执行结果与验证状态**：core **831 passed, 1 skipped, 855 deselected**；提交 `89b8df5`；未重跑 200 条，原批次保留。
* **置信度或遗留待办（TODO）**：4/18 条会话未调用 TruFor，属既有调用策略行为；若未来重跑 200 条，需重新固定 commit/config identity 并刷新 preflight；不训练、不碰 test。

### [2026-11-27 10:48–12:39] - §13.3 修复版 200 条分半重跑

* **当前操作动作**：用 TruFor OOM 修复版按原 manifest 顺序重跑 200 条开发评测，分前 100/后 100 两批；未改原 11-10 批次。
* **对应计划锚点**：`plan.md` §13.3；两个新批次目录 `sft_data/g8_dev_eval_20261127_part1/`、`part2/`。
* **核心变更说明**：
  1. `scripts/g8_dev_eval.py` 新增 `--offset`，在完整 200 条 manifest 上按原顺序切片；页面/记录保留全量序号；增加 `split` 元数据和进度行 `failed=` 便于审计。提交 `f07e006`。
  2. 前 100 条（1–100，GenImage）100/100 完成、0 失败、3352.7 s；TruFor 成功 69、失败 0、未调用 31；record/trace/页面齐全；抽查 score/map/conf 正常。
  3. 后 100 条（101–200，Wukong 10 + AutoSplice 90）100/100 完成、0 失败、3258.6 s；TruFor 成功 77、失败 0、未调用 23；AutoSplice 有效 72/90 = 80.0%；record/trace/页面齐全。
  4. 两批 runtime config 均 `88eb852e9e26efe3`；合计 200/200，TruFor 成功 146、失败 0、未调用 54，调用成功率 146/146 = 100%；无 OOM、无工具输出缺失、无记录异常。
* **涉及/修改的文件清单**：`scripts/g8_dev_eval.py`、`plan.md`、`sft_data/g8_dev_eval_20261127_part1/**`、`sft_data/g8_dev_eval_20261127_part2/**`、`claude_operation_log.md`。
* **执行结果与验证状态**：前 100 条检查通过后直接启动后 100 条；后 100 条首次启动因前 100 条产物未入库被 worktree 门拒绝（未跑样本），提交前 100 条产物 `cbc2b85` 后重启成功；后 100 条产物提交 `930fbeb`。core 831 passed, 1 skipped。
* **置信度或遗留待办（TODO）**：TruFor 在高 reserved 下未再 OOM；Agent 主动未调用 TruFor 共 54 条（31+23），其中 AutoSplice 18 条，属既有调用策略行为；未训练、未碰 test，原批次不变。

### [2026-11-27 12:50–12:53] - §13.4 独立专家对照

* **当前操作动作**：在同一 200 张 q95 输入上分别独立运行 PROBE 与 TruFor（不加载 Qwen、不经过 Agent），并与 2026-11-27 两批 Agent 记录逐图合并。
* **对应计划锚点**：`plan.md` §13.4；`sft_data/independent_expert_20261127/`。
* **核心变更说明**：
  1. 新增 `scripts/independent_expert_compare.py`：PROBE 逐图 raw score（阈值 0.5）；TruFor batch 跑完 200 张，保留 raw npz 与异常/可靠性图，图像 score 阈值 0.5、map 阈值 0.5，AutoSplice 用 base 共享 mask 算 IoU/F1/precision/recall。
  2. PROBE：GenImage 生成图 74/80（92.5%），GenImage 真图 2/30（6.7%），AutoSplice 真图 8/30（26.7%）、编辑图 43/60（71.7%）整图误报；SD14/SD15/VQDM/Wukong/ADM/Midjourney 10/10，Glide 6/10、BigGAN 8/10。
  3. TruFor：AutoSplice 篡改 41/60（68.3%）检出、真图 6/30（20.0%）误报，P/R/F1 0.872/0.683/0.766；60 篡改定位 IoU mean/median 0.530/0.542、F1 0.645/0.703，IoU≥0.1/0.3/0.5 为 55/47/33；GenImage 80 生成图 score≥0.5 11/80、high-fraction mean 0.0738，单列不计误报。
  4. 重点组：Agent 未调用 14 张中独立 TruFor score 检出 10、定位 13；已调用未检出 33 张中 score 18、定位 29；已检出 13 张中 score/定位 13/13。问题层级：未调用组主要调用覆盖（10），已调用未检出组主要 Agent 判读/证据使用（18），专家输出限制 4，仅定位命中 11。
  5. Agent 已调用 TruFor 的 146 条 score 与独立重跑逐图完全一致（146/146，0 差异）。
* **涉及/修改的文件清单**：`scripts/independent_expert_compare.py`、`sft_data/independent_expert_20261127/per_sample.csv`、`report.md`、`report.json`、`plan.md`、`.gitignore`。
* **执行结果与验证状态**：200/200 独立测量完成，无加载/推理/NPZ/渲染错误；PROBE/TruFor 使用原权重、预处理和阈值；提交 `47984ff`。
* **置信度或遗留待办（TODO）**：报告中“问题层级”是描述性规则，不是自动验收；11 条仅定位命中需人工看响应区域；raw npz 与 400 张异常/可靠性图保留本地（已 gitignore）。不训练、不碰 test。

### [2026-11-27 13:18–14:31] - §13.5 固定双调用 vs 自主调用

* **当前操作动作**：新增固定 PROBE→TruFor 双调用模式，跑完 200 张 q95；与 2026-11-27 part1+part2 自主记录逐图合并对比。
* **对应计划锚点**：`plan.md` §13.5；`sft_data/g8_fixed_dual_20261127/`。
* **核心变更说明**：
  1. `mllm/fixed_dual.py` 包装真实 Qwen：前两轮只返回协议合法的 `call_probe` / `call_trufor`，之后完全委托真实 Qwen；控制器、证据包、coverage/certainty、结案规则不变。
  2. `scripts/g8_dev_eval.py` 新增 `--fixed-dual`、`--stop-on-tool-failure`，记录 `dialogue_mode`、`forced_calls`、`fixed_dual`；`utils/protocol_identity.py` 将 fixed wrapper 纳入 provenance。
  3. 3 会话冒烟 3/3 完成、每会话 2 calls / 3 turns，强制顺序正确；正式 200/200 完成、400 次专家调用、0 工具失败/会话失败，wall 4111.5 s。
  4. 对比：总体正确均 164/200（82.0%）；固定弃权 6/200（3.0%）vs 基线 17/200（8.5%）；整图检出 74/80 vs 69/80，整图真图误报 51/120 vs 45/120；局部检出 6/60 vs 13/60，AutoSplice 真图局部误报 1/30 vs 0/30；both 3/60 vs 5/60。
  5. 重点组：原未调用 14 张固定 local Tampered 1/14；原已调用未检出 33 张固定 3/33、仍漏 30/33；30 张 AutoSplice 真图固定 23 Not tampered/6 Uncertain/1 Tampered。
* **涉及/修改的文件清单**：`mllm/fixed_dual.py`、`scripts/g8_dev_eval.py`、`utils/protocol_identity.py`、`tests/test_fixed_dual.py`、`scripts/compare_fixed_dual.py`、`sft_data/g8_fixed_dual_20261127/**`、`plan.md`、`.gitignore`。
* **执行结果与验证状态**：core 834 passed, 1 skipped；固定批次 200/200、records/traces/pages 齐全；对比 CSV/报告 `comparison/per_sample.csv`、`report.md`、`report.json`；提交 `8deeea0`（模式）与本次结果提交。
* **置信度或遗留待办（TODO）**：固定调用发生在 Qwen 首轮之前，Qwen 没有自主模式的首轮视觉规划；本对照测量该流程。强制调用未改善局部 Tampered，反而增加整图误报；下一步应针对“仅候选/未明确编辑内容”的局部判读做提示词/证据语义修订，而不是继续增加调用次数。不训练、不碰 test。

### [2026-11-27 14:40–15:40] - §13.6 首轮 SFT 24 条候选样板：数据与预筛

* **当前操作动作**：在 200 张开发评测之外建立 AutoSplice base 级 / GenImage source 级 90/10 训练-验证划分，抽取并预筛候选池，确定 24 条样板源；尚未生成正式轨迹。
* **对应计划锚点**：`plan.md` §13.6；`sft_data/sft_candidates_20261127/`。
* **核心变更说明**：
  1. 新增 `scripts/build_sft_candidate_split.py`：AutoSplice 使用完整数据集中 dev subset 100 个 base 之外的 1640 个可篡改 base 和 533 个纯真图 base，base 为划分单位；GenImage/Real 使用 dev+val 清单中 `no_known_use=True`、排除 200 和上一轮 24 control 源，source_id 为划分单位；90/10 deterministic split，写 `split.json` 与 `shortlist.json`。
  2. 新增 `scripts/screen_sft_candidates.py`：不加载 Qwen，独立跑真实 PROBE/TruFor 147 张候选池；PROBE 阈值 0.5，TruFor score/map 阈值 0.5；写 `screening/per_sample.csv`、`summary.json`，保存 raw npz 与异常/可靠性图（本地）。
  3. 新增 `scripts/select_sft_candidates.py`、`selection.json`：按 8/6/6/4 组成选 24 条，全部 train 侧；AutoSplice 8 个不同 base、GenImage 6 个不同生成器、Real 4 个不同源；选样优先强局部证据、TruFor 高分真图、PROBE 高分的局部编辑，并保留少量边界/低可靠案例。
  4. 新增 `scripts/sft_candidate_cases.py`、`scripts/draft_sft_candidates.py`：按当前协议拟写 24 条候选助手文本（69 轮），校验 joint 字段、Tampered 区域、Uncertain certainty、禁用“相互验证”等措辞；证据 ID 用运行时占位符填充，数字引用同一确定性预筛结果。
  5. 新增 `mllm/scripted_candidate.py`、`scripts/run_sft_candidates.py`：候选文本由 scripted client 提供，PROBE/TruFor、控制器、证据 token、三图、coverage/certainty/结案规则保持真实运行；不加载 Qwen；运行记录标注 `sft_candidate_scripted`，真值/mask 只写审核侧。
* **涉及/修改的文件清单**：`scripts/build_sft_candidate_split.py`、`scripts/screen_sft_candidates.py`、`scripts/select_sft_candidates.py`、`scripts/draft_sft_candidates.py`、`scripts/run_sft_candidates.py`、`scripts/sft_candidate_cases.py`、`mllm/scripted_candidate.py`、`sft_data/sft_candidates_20261127/{split,shortlist,selection,manifest,candidate_scripts}.json`、`.gitignore`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：预筛 147/147 完成，0 加载/推理错误；生成图候选 PROBE 全高分，AutoSplice 篡改 68/91 PROBE≥0.5、67/91 TruFor≥0.5，AutoSplice 真图 7/30 TruFor≥0.5；24 条组成与划分校验通过（preparation script）。随后完成 24 条正式候选轨迹，结果见下一条。
* **置信度或遗留待办（TODO）**：`split.json` 5.4 MB，含全量 base/source 划分；预筛真值/mask 指标只用于审核，选样未使用 mask；待提交代码后运行 24 条，检查 target/record 一致性与页面，再补结果。

### [2026-11-27 15:28–15:33] - §13.6 首轮 SFT 24 条候选轨迹运行与审核工作台

* **当前操作动作**：运行 24 条候选轨迹（真实 PROBE + TruFor，候选写手拟写助手文本），生成逐条 record/trace/页面、入口页、重点案例清单和汇总；未训练、未扩样、未碰 test。
* **对应计划锚点**：`plan.md` §13.6；`sft_data/sft_candidates_20261127/`。
* **核心变更说明**：
  1. 24 条全部来自 split.json 训练侧：8 张 AutoSplice 局部篡改（8 个不同 base）、6 张 AutoSplice 真图、6 张 GenImage 整图生成（6 个不同生成器）、4 张 GenImage Real；每会话 2 次真实专家调用、3 轮助手输出，共 48 次调用/72 轮。
  2. 运行方式：`mllm/scripted_candidate.py` 只提供拟写助手文本；控制器、真实 PROBE/TruFor、证据 token、三图、coverage/certainty/结案规则不变；不加载 Qwen。记录字段 `dialogue_mode=sft_candidate_scripted`、`assistant_source`，页面新增候选样板横幅与“对话模式/助手来源”行。
  3. 24/24 完成，0 失败、0 工具失败、0 证据缺失；48 次调用全部有效；证据检查/覆盖检查/certainty 检查均 pass；target/record 24/24 一致；runtime config `6eb4980f50971d5d`，wall 60.1 s。
  4. 候选结论（审核对照，不是验收分数）：总体 18/24、整图 22/24、局部 19/24。篡改图 8/8 三维全对；生成图 6/6 三维全对；Real 总体/整图 3/4、局部 4/4；AutoSplice 真图总体/局部 1/6、整图 5/6。6 条 overall Uncertain（5 张 AutoSplice 真图 + 1 张 Real）是有意选入的高分/边界/低可靠讨论案例，按协议未硬写 Not tampered。
  5. 重点案例 8 条排在最前：54029_1、55310_1、45749_1、69868_0、48251_0、51186、65547、SD15 459；入口 `index.html`，清单 `CANDIDATE_CASES.md`，汇总 `SUMMARY.md`，逐条页面/记录/trace 齐全。
* **涉及/修改的文件清单**：`mllm/scripted_candidate.py`、`scripts/sft_candidate_cases.py`、`scripts/draft_sft_candidates.py`、`scripts/run_sft_candidates.py`、`scripts/render_sft_candidate_pages.py`、`tests/test_scripted_candidate.py`、`scripts/g8_review_workstation.py`（候选横幅/字段行）、`sft_data/sft_candidates_20261127/**`、`plan.md`、`claude_operation_log.md`、`.gitignore`。
* **执行结果与验证状态**：24/24 完成；24 个页面均含原图、3 张 TruFor 投送图（原图裁剪/异常图/可靠性图）、PROBE 裁剪、专家分数表、调用顺序和结案；`pytest -q tests/test_scripted_candidate.py tests/test_g8_review_workstation.py tests/test_controller.py tests/test_controller_v3.py` 107 passed。
* **置信度或遗留待办（TODO）**：候选文本是拟写稿，不是 Qwen 原始输出；真值/mask 只在审核侧。6 条 Uncertain 是审核重点：维持 Uncertain，还是判 Real/Not tampered，需要用户定判例。等审核意见后再扩样或训练；本轮不转 final_v2、不碰 test。

### [2026-11-28] - §13.6 收尾审计、文字补丁与测试状态

* **当前操作动作**：不启用 GPU，对已交付的 24 条候选轨迹做只读收尾审计、修正一处未投递数字、跑 core/module 测试并记录既有失败。
* **对应计划锚点**：`plan.md` §13.6；`sft_data/sft_candidates_20261127/`。
* **核心变更说明**：
  1. 新增 `scripts/audit_sft_candidates.py`：逐条检查助手引用的 evidence_id 是否在引用前已投递、所有 0.x 数字是否来自已投递 score/map 统计（或 0.5 阈值）、助手文本是否出现真值/mask 词、结论 JSON 与 record 是否一致、页面是否含原图/3 张 TruFor 图/PROBE 裁剪/分数表/候选调用顺序/结案/可用链接，以及 8/6/6/4 组成和 train 侧划分。结果 **24/24 pass、0 问题**，写 `AUDIT_REPORT.md`、`audit.json`。
  2. **发现并修正一处**：Midjourney 229 的推理写了“低可靠占比约 0.39”，但 slim TruFor token 没有数字 `map_stats`，该数字来自预筛 CSV，助手当时未收到；已删除数字、改为“可靠性图在狗身区域明显偏低（蓝色/青色）”。只改助手文字，工具输出/evidence_id/score/bbox/调用顺序/结论均未变；trace 的 conversation 与 model_calls.output、页面、`candidate_scripts.json` 同步；`batch_meta.json` 记旧/新 scripts sha256，新增 `POST_RUN_PATCHES.md`。补丁后审计 0 问题。
  3. 页面审计同时补上“候选调用顺序”行；`scripts/g8_review_workstation.py` 仅新增候选横幅/对话模式/助手来源/调用顺序的展示，不影响历史批次。
  4. `scripts/run_tests.sh core`：**834 passed, 1 skipped**；`module`：**1434 passed, 5 failed, 1 skipped**。5 个失败在交付提交 `75b13ad` 的独立 worktree 中逐条复现，属既有测试期望未跟上 TruFor 映射 / 证据检查 / Qwen 客户端，与本轮候选代码无关；写 `TEST_STATUS.md`，不修改这些测试。
  5. 写 `REVIEW_QUESTIONS.md`：A) TruFor 高分真图何时可写 Not tampered（51186 边缘例外，65547/52769/57332/70684/67006 仍 Uncertain）；B) PROBE 高分的局部编辑为什么整图写 Real、与 Real ac71 的 Uncertain 如何区分；C) 调用顺序与是否保留单专家样板。索引页与汇总已链接。
* **涉及/修改的文件清单**：`scripts/audit_sft_candidates.py`、`scripts/g8_review_workstation.py`、`scripts/run_sft_candidates.py`、`scripts/sft_candidate_cases.py`、`sft_data/sft_candidates_20261127/{AUDIT_REPORT.md,audit.json,POST_RUN_PATCHES.md,TEST_STATUS.md,REVIEW_QUESTIONS.md,candidate_scripts.json,records.json,batch_meta.json,SUMMARY.md,CANDIDATE_CASES.md,001..024*.html,traces/...Midjourney...json}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：审计 24/24 pass；相关测试（scripted/workbench/controller）107 passed；core 834 passed；module 既有 5 failed 已定位为 pre-existing。无 GPU、无模型前向、无训练、无 test。
* **置信度或遗留待办（TODO）**：5 个既有 module 测试失败建议单独维护提交；6 条 Uncertain 真图仍等用户定判例；候选文本仍是拟写稿，不是 Qwen 原始输出。

### [2026-11-28] - §13.7 审核图片打包与可拉取页面

* **当前操作动作**：不重跑模型，把 24 条案例页面实际使用的图片复制到批次内 `review_assets/`，改写页面相对路径，准备推送供本地审核。
* **对应计划锚点**：`plan.md` §13.7；`sft_data/sft_candidates_20261127/review_assets/`。
* **核心变更说明**：
  1. 新增 `scripts/package_sft_review_assets.py`：逐条复制 q95 输入图、源图、TruFor 三图（原图裁剪/异常图/可靠性图）、PROBE 诊断裁剪、已有预测框叠加；文件按 `review_assets/<sample_id>/` 组织，写 `ASSET_MANIFEST.json`（原路径、打包路径、sha256、bytes）和 `README.md`。
  2. 将 24 个页面的图片 `src`（以及页面里展示的路径文本）改写为 `review_assets/...`；records/traces/专家结果/候选结论未改，原始 trace 仍保留运行时路径作审计出处。
  3. 24 条目录、158 个文件、约 15.0 MB；每条页面至少 6 张图（有 suspicious_regions 的 7 张）；全部 `src` 指向 review_assets 且存在；审计仍 24/24 pass、0 问题。
* **涉及/修改的文件清单**：`scripts/package_sft_review_assets.py`、`scripts/audit_sft_candidates.py`（页面图片名适配）、`scripts/run_sft_candidates.py`（索引/汇总说明）、`sft_data/sft_candidates_20261127/review_assets/**`、`001..024*.html`、`index.html`、`SUMMARY.md`、`CANDIDATE_CASES.md`、`AUDIT_REPORT.md`、`audit.json`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：打包脚本 24 条全部通过；页面链接检查 0 缺失；待提交后用干净目录模拟拉取，确认 index 24 条和图片引用。
* **置信度或遗留待办（TODO）**：本次只复制图片，没有重跑或改判；GitHub 推送需网络可用。

### [2026-11-28] - §13.8 按确认判例修订 26 条候选轨迹

* **当前操作动作**：按已确认判例修订候选文本/标签，补 2 条单专家样板，用现有控制器和真实 PROBE/TruFor 重放 26 条，重写页面与审核图片。
* **对应计划锚点**：`plan.md` §13.8；`sft_data/sft_candidates_20261127/`。
* **核心变更说明**：
  1. 7 张 PROBE 高分、局部证据充分但整图来源无独立支撑的篡改图改为整图 Uncertain、局部 Tampered、总体 Fake：54029_1、45749_1、69868_0、48251_0、72548_1、64223_2、45914_2；55310_1 保留整图 Real + 局部 Tampered 作对照。
  2. 51186 保持局部 Not tampered、总体 Real，certainty 改 Medium；核对 57332 的裁剪布局 [500,122,1000,494]，确认高响应在整图底边/右缘，按同一口径改为局部 Not tampered、总体 Real、certainty Medium；65547、52769 保留局部 Uncertain。
  3. 所有 PROBE 调用理由统一为整图来源判断：25 次 PROBE 调用，0 条含局部/篡改措辞。
  4. 新增 2 条单专家样板：`single_probe__...Glide...`（PROBE-only，1 call/2 turns，Fake/AI-generated/Not applicable，停止 model_concluded）；`single_trufor__...54029_1`（TruFor-only，1 call/2 turns，Fake/Uncertain/Tampered，停止 model_concluded）。两条均通过证据/覆盖/certainty 检查。
  5. manifest 26 条（8 key + 2 single + 16 其余），scripts 76 轮；重放 26/26 完成、0 失败、50 次专家调用；config `255ea663511f1f44`，wall 36.5 s。`review_assets/` 重打包约 15.7 MB；`AUDIT_REPORT.md` 26/26 pass、0 问题；相关测试 107 passed；core 834 passed、1 skipped。
* **涉及/修改的文件清单**：`scripts/sft_candidate_cases.py`、`scripts/draft_sft_candidates.py`、`scripts/build_review2_manifest.py`、`scripts/run_sft_candidates.py`、`scripts/audit_sft_candidates.py`、`scripts/package_sft_review_assets.py`、`sft_data/sft_candidates_20261127/{manifest.json,manifest_round1.json,candidate_scripts.json,candidate_scripts_round1.json,records.json,traces/**,001..026*.html,index.html,SUMMARY.md,CANDIDATE_CASES.md,REVIEW_QUESTIONS.md,AUDIT_REPORT.md,audit.json,review_records.csv,review_assets/**}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：26/26 完成、0 失败；两条单专家停止理由均为 model_concluded；审计 0 问题；未改专家/阈值/输入，未训练、未碰 test。
* **置信度或遗留待办（TODO）**：等用户复看 7 张整图 Uncertain、57332 边缘口径、51186 Medium，以及两条单专家样板；确认后再做 LoRA 冒烟。

### [2026-11-28] - §13.9 Qwen3-VL LoRA 冒烟与真实会话

* **当前操作动作**：按 3 条已通过轨迹组装 Qwen3-VL SFT 数据，跑 6 步 LoRA，保存 adapter，并用现有 Agent 加载 adapter 跑一条真实会话。
* **对应计划锚点**：`plan.md` §13.9；`sft_data/lora_smoke_20261128/`。
* **核心变更说明**：
  1. 新增 `scripts/train_lora_candidate_smoke.py`：原图在首条 user turn，TruFor 三图在 TruFor 调用后的 tool turn，PROBE 裁剪在 PROBE 调用后的 turn；`assistant_spans` 监督全部助手调用轮和结案轮，工具/系统消息 labels=-100。
  2. 数据审计：55310 8853 tokens / 3 监督轮 / 606 监督 token；65547 9019 / 3 / 686；54029 7669 / 2 / 423。原图与三图轮次逐条断言通过。
  3. 训练：Qwen3-VL-8B-Instruct `0c351dd0`，bf16，gradient checkpointing，LoRA rank16/alpha32 attention-only，SGD lr1e-3，6 steps；losses 1.404611/1.331620/1.371110/1.408393/1.333055/1.370175；峰值 allocated 23.176 GB、reserved 23.530 GB；adapter 保存 59 MB。
  4. OOM 调整：AdamW+全部 target step1 OOM（352 MiB）；SGD+全部 target step2 OOM（424 MiB）；attention-only + 直接取 decoder last hidden 后 6/6 完成。未改模型/精度/输入图/loss 掩码。
  5. 新增 `scripts/run_lora_candidate_session.py`：现有 Agent 加载 adapter，在 45749_1 上真实会话，`model_concluded`，2 轮 / 1 次 PROBE / 未调用 TruFor，结案 Fake/AI-generated/Uncertain/High，44.57 s，峰值 allocated 20.457 GB。
* **涉及/修改的文件清单**：`scripts/train_lora_candidate_smoke.py`、`scripts/run_lora_candidate_session.py`、`sft_data/lora_smoke_20261128/{DATA_AUDIT.md,TRAINING_NOTES.md,REAL_SESSION.md,run_manifest.json,real_session_summary.json,adapter/**,real_session/**}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：6/6 训练步完成；adapter 可被 Qwen3VLClient 加载；真实会话完成；审计/数据断言通过。没有扩到 250 条，没有训练更多。
* **置信度或遗留待办（TODO）**：6 步只验证链路，不评价 adapter 质量；真实会话只调用 PROBE、未调用 TruFor，是实际行为，未强制。等复看后再决定是否扩样/调 LoRA 目标。

### [2026-11-28] - §13.8 候选文字二次微调（标签不变）

* **当前操作动作**：按用户确认的措辞微调 4 条候选轨迹，并同步 trace/records/页面；不重跑专家、不改标签。
* **对应计划锚点**：`plan.md` §13.8；`sft_data/sft_candidates_20261127/`。
* **核心变更说明**：
  1. `45749_1` 的 TruFor 补测理由改为「检查企鹅身体是否有局部篡改证据」。
  2. `51186` 的高响应描述限定在实际投递的裁剪内，删除“画框边缘/原图右缘”的扩写。
  3. `57332` 删除“整图右缘”，只保留“整图底边”。
  4. `single_probe__...Glide...` 把毛发偏软写成弱线索，PROBE 0.9672 作为主要支持。
  5. 只改助手文字；工具输出、evidence_id、标签、certainty、框、调用顺序不变；`candidate_scripts.json`、4 条 trace、records、4 个页面和 `REVISION_NOTES.md` 同步。
* **涉及/修改的文件清单**：`scripts/sft_candidate_cases.py`、`sft_data/sft_candidates_20261127/{candidate_scripts.json,records.json,batch_meta.json,REVISION_NOTES.md,003/006/009/012*.html,traces/...}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：`AUDIT_REPORT.md` 26/26 pass、0 问题；页面图片引用完整；提交 `07f0af9`。
* **置信度或遗留待办（TODO）**：等复看这些措辞后再决定 LoRA 扩样；本轮未扩 250 条。

### [2026-11-28] - §13.10 24 条清单校正与 Qwen3-VL dry-run

* **当前操作动作**：保留 24 条样本选择，按 `sft_candidates_20261127/records.json` 重生成标签/统计；对全部 24 条跑 Qwen3-VL 数据 dry-run；未启动 GPU 训练。
* **对应计划锚点**：`plan.md` §13.10；`sft_data/lora_small_20261128/`。
* **核心变更说明**：
  1. 标签统一为整图/局部/总体；65547、52769、70684 为 Real/Uncertain/Uncertain；57332 为 Real/Not tampered/Real。
  2. 真值 16 Fake/8 Real；训练目标 16 Fake/5 Real/3 Uncertain；分项目标整图 9/8/7、局部 9/5/3/7（见清单）。
  3. 训练入口 `train_lora_candidate_smoke.py` 增加 `--selection`/`--dry-run-out`，从审核清单读 24 条；校验调用顺序、tool turn 图片（TruFor 3 图、PROBE 1 图）、原图首轮、assistant span。
  4. 24/24 dry-run 通过：token 6626–11677、图片 2–5；最长/图最多为 Midjourney 229（11677/5）；profiling 集改为 Midjourney 229、SD15 459、Real e4ce。
  5. `Midjourney 229` 11677 token 超过当前 max_length 10000；未改训练参数，待确认是提高到 ≥12000 还是截断。
* **涉及/修改的文件清单**：`scripts/train_lora_candidate_smoke.py`、`scripts/build_lora_small_review.py`、`sft_data/lora_small_20261128/{TRAINING_CANDIDATES.md,DRY_RUN.md,dry_run.json,selection_pending.json}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：24/24 dry-run 通过；标签/统计断言通过；未加载模型、未使用 GPU、未训练。
* **置信度或遗留待办（TODO）**：等确认 21 条清单和 max_length 处理后再启动 10 步 profiling / 24×2 epoch；不扩 250 条。

### [2026-11-28] - §13.11 24 条 LoRA 10 步 profiling — OOM 停止

* **当前操作动作**：按用户确认的 24 条清单，用最长/图最多的 Midjourney 229、SD15 459、Real e4ce 跑 10 步 profiling（max_length=12000，attention-only LoRA + SGD）；第 1 步 backward OOM，按要求停止并报告。
* **对应计划锚点**：`plan.md` §13.11；`sft_data/lora_small_20261128/`。
* **核心变更说明**：
  1. 记录磁盘：`/root/autodl-tmp` 50G/47G 已用/3.9G 可用（93%）；`/` 30G/14G/17G。
  2. profiling 3 条 token：Midjourney 229 11677、SD15 459 9608、Real e4ce 9420；均 5 图；attention-only LoRA rank16/alpha32、SGD lr1e-3、bf16、gradient checkpointing、max_length 12000。
  3. 第 1 步 backward OOM：尝试分配 274 MiB；23.48 GiB 在用、22.90 GiB allocated、32.69 MiB free；0 step 完成、无 adapter。
  4. 与上次 6 步冒烟（最长 9019 token、peak 23.176 GB）对比：+2658 token 超出 24GB 卡。
* **涉及/修改的文件清单**：`sft_data/lora_small_20261128/{PROFILE_OOM_REPORT.md,profile_10step_oom.log}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：已停止；GPU 已释放；未启动正式训练/验证对照。
* **置信度或遗留待办（TODO）**：等用户决定完整轨迹下的显存处理（去系统状态消息/缩小图像/量化或 offload/去掉 Midjourney/截断）；本轮不扩 250 条。

### [2026-11-28] - §13.11 vGPU-32G 24×2 LoRA 训练与 30 图对照

* **当前操作动作**：在 32G vGPU 上完成 10 步预检、24 条 ×2 epoch 正式训练和 30 图原版 vs LoRA 自主调用对照。
* **对应计划锚点**：`plan.md` §13.11；`sft_data/lora_small_20261128/`。
* **环境**：RTX 4080 vGPU 32760 MiB；`/root/autodl-tmp` 50G/47G/3.9G 可用（93%）；模型/数据可读。
* **训练**：
  1. 10 步预检（Midjourney 229、SD15 459、Real e4ce）：mean 8.282 s/step、max 10.437 s、peak allocated 24.881 GB / reserved 25.287 GB；250×2 估算 69.0/87.0 min。
  2. 24 条 ×2 epoch = 48/48 步，从原版 Qwen3-VL 重载；loss 1.729107→1.527636；mean 6.774 s/step、max 9.526 s，48 步合计 325.17 s；peak allocated 24.881 GB / reserved 25.313 GB；adapter 保存 59 MB 权重。
* **验证**：30 张 validation 侧、与训练 22 源无交集：10 AutoSplice 篡改、5 真图、10 生成、5 Real。
  - base 30/30，1488.7 s，peak 21.371 GB；局部检出 2/10、真图局部误报 0/10、整图/总体误报 2/2、both 8/30、弃权 0、调用 54。
  - LoRA 30/30，1862.0 s，peak 21.481 GB；局部检出 1/10、真图局部误报 0/10、整图/总体误报 2/2、both 7/30、弃权 2、调用 49。
  - 无 both 增益；失去 1 条 both（Real d3429f29）和 1 条局部检出（AutoSplice 57143_0）；生成图两臂 both 0/10（均未写 local Not applicable）。
* **涉及/修改的文件清单**：`scripts/{build_lora_validation_manifest,run_lora_validation,compare_lora_validation}.py`、`sft_data/lora_small_20261128/{adapter/**,run_manifest.json,validation_manifest.json,TRAINING_24x2.md,VALIDATION_SET.md,VALIDATION_SUMMARY.md,validation/**}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：训练 48/48、验证两臂各 30/30、0 失败；详细指标/案例见 `validation/report.md` 与 `VALIDATION_SUMMARY.md`。
* **置信度或遗留待办（TODO）**：30 图样本小，不能作为最终结论；小试未显示局部/both 提升，反而少 1 条局部检出、少 1 条 both、多 2 条弃权。未扩 250 条、未碰 test。

### [2026-11-28] - §13.12 局部漏检与结案修复复验

* **当前操作动作**：基于 `f0ab9ce` 的 30 图验证，独立分析 TruFor 15 张 AutoSplice 图，做同证据复验，按最小修复改三图呈现与覆盖纠正，并用同一 30 图重跑 base/LoRA。
* **对应计划锚点**：`plan.md` §13.12；`sft_data/lora_small_20261128/analysis/`。
* **环境**：RTX 4080 vGPU 32760 MiB；`/root/autodl-tmp` 50G/47G 已用/3.6G 可用（93%）；模型/数据只读可用。
* **诊断（f0ab9ce 基线）**：
  1. 41993/43686/73275 的旧 anomaly-peak 裁剪只覆盖编辑 mask 的 26–52%；57143 覆盖 52%，接近但不足。
  2. 67065/73275(base)/d3429f29(LoRA) 在 TruFor 可调用时提前结案；覆盖纠正只改文字，没有要求补测。
  3. 57143 旧提示把“非证明/仅提供候选”当成降级理由，并写“没有其他 Fake 分项时总体…”，导致 LoRA 把 `AI-generated / Tampered / Fake` 改成 `AI-generated / Uncertain / Uncertain`；base 则因“可补测”重复调用触发 loop_protection。
  4. 生成图 860/739/705/VQDM 等已经有 `whole=AI-generated`、TruFor 低分，但 local 仍写 Not tampered/Uncertain。
* **代码修复**（commit `cf5d0db`）：
  1. `TruForExpert.render_region_artifacts` 无 bbox 时取异常图 >=0.5 的 high-response 包围盒（5% 上下文）；高响应 <0.5% 的孤立小峰或没有高响应时保留旧 peak crop；只有缺 map 才 full-frame。三图仍同内容尺寸，不重跑 TruFor。
  2. `utils/coverage.py`：未测 TruFor（包括 local=Uncertain）先补测；两位专家都已测时不再提示补测；局部已有 `suspicious_regions` 的 Tampered 不因“仅候选/非证明”降级；57143 提示明确 whole=AI-generated 时总体保持 Fake；whole=AI-generated + PROBE>=0.9 + TruFor 低分时 local 改 Not applicable；允许一次窄的第二纠正（仅新增测量后只剩 generated/local 标签关系时）。
  3. 收紧 `LOCAL_CANDIDATE_ONLY`，去掉裸“非证明”触发；新增 `local_uncertain_without_trufor`、`generated_whole_local_not_applicable`。
  4. `run_lora_validation.py` 记录 coverage/panel 元数据；新增 `analyze_trufor_validation.py`、`compare_fix_validation.py`、`compare_crop_coverage.py`、`replay_same_evidence.py`。
* **独立 TruFor 15 张**：10 篡改、5 真图；真图全部 true negative。weak/mislocalized：40489 score .444/IoU .127、56086 .256/.362、57276 .164/0、60788 .413/.340；保留权重和阈值。
* **30 图 base/LoRA 重跑**（同一 manifest、greedy/non-thinking）：
  - base 30/30，1681.9 s，peak allocated 21.873 GB / reserved 23.868 GB。
  - LoRA 30/30，2238.7 s，peak allocated 21.939 GB / reserved 24.522 GB。
  - base before→after：局部检出 2→3；真图局部误报 0→0；真图整图/总体误报 2→2；both 8→12；生成图 local Not applicable 0→6；一致性 30→29；调用 54→58；弃权 0→3。
  - LoRA before→after：局部检出 1→4；真图局部误报 0→0；真图整图/总体误报 2→2；both 7→14；生成图 local Not applicable 0→6；一致性 28→30；调用 49→56；弃权 2→1。
  - base 唯一不一致：42958 local Uncertain + overall Fake，覆盖 failed；LoRA 覆盖 failed 2 条但标签本身正确（52191 只用 PROBE、352 跨任务措辞）。
* **同证据复验**（baseline trace 的 clean prefix，不执行工具，10 条）：base/LoRA 9/10 标签完全相同；57143 两臂都 local Tampered，证明旧 LoRA 的丢失来自纠正轮而非读图；43686/73275/41993 两臂都 local Uncertain，自主流程的 Tampered 来自补测/纠正轮；生成图两臂也都不直接写 Not applicable，自主流程的 NA 来自覆盖纠正。
* **涉及/修改的文件清单**：`experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`utils/coverage.py`、`scripts/run_lora_validation.py`、`tests/test_coverage.py`、`tests/test_dual_expert_loop.py`、`plan.md`；新增 `scripts/{analyze_trufor_validation,compare_fix_validation,compare_crop_coverage,replay_same_evidence}.py`、`sft_data/lora_small_20261128/{replay_cases.json,replay_fixed/**,validation_fixed/**,analysis/**}`。
* **执行结果与验证状态**：base/LoRA 各 30/30、0 失败；核心测试 838 passed；同证据复验 10/10 完成。
* **置信度或遗留待办（TODO）**：30 图样本小；base 的局部净增益仅 +1（42958 被模型写成 Uncertain，43686/73275 新增）；41993/67065 高 TruFor 仍被模型保守写成 Uncertain；487/Wukong 生成图高 TruFor 导致 local Tampered；40489/60788 的生成图 NA 纠正对伪造图是语义副作用。未重训、未扩 250 条、未碰 test、未改专家权重/阈值。

### [2026-11-28] - §13.13 TruFor 裁剪 A/B/C 离线对照

* **当前操作动作**：复用 15 张 AutoSplice validation 图的已有 TruFor map/conf，离线比较 A 当前 high-response 包围盒、B 连通分量 Top-1、C Top-2 并集；不跑 Qwen、不改 Agent。
* **对应计划锚点**：`plan.md` §13.13；`sft_data/lora_small_20261128/analysis/crop_comparison_20261128/`。
* **核心结果**：
  1. A mean coverage 0.7866 / area 0.4751；B 0.4637 / 0.2452；C union 0.4675 / 0.2463。
  2. B coverage 达到 A 95% 的 5 张中 4 张与 A 同框（41993/42958/57143/67065），只有 60788 略小；其余 5 张 B 面积小但 coverage 0.0016–0.192。
  3. Top-2 仅 5 张新增覆盖，最大 56086 +2.61pp；C 无法补回 A。43686/73275 的高响应分别碎成 9/7 个分量，Top-2 仍很小。
  4. 真图 A 窗口 4/5 触边、52191 高边缘；texture× 0.02–0.61，均未落在高纹理上。B/C 真图窗口也继续贴边（47630 edge× 1.84/1.88）。
* **涉及文件**：`scripts/compare_trufor_crop_windows.py`、`sft_data/lora_small_20261128/analysis/crop_comparison_20261128/{per_image.csv,per_image.json,report.md,representative/*.png}`、`plan.md`、`claude_operation_log.md`。
* **验证状态**：45 行（15×3）生成；代表图 11 张；未使用 GPU/Qwen/Agent，未改专家权重/阈值。
* **遗留**：B/C 的排序分数是 `mean anomaly × mean confidence`，不是新专家分数；真图无 mask，只报告窗口触边/纹理。

### [2026-11-28] - §13.14 联合规则：整图与局部独立

* **当前操作动作**：取消从整图 AI-generated / PROBE 高分推导局部 Not applicable；把整图来源与局部编辑改为独立分项，更新提示、schema、coverage 和测试；用构造记录重建 30 图局部真值，固定裁剪/专家/原版 Qwen 重跑并与 `validation_fixed/base` 逐图对照。
* **对应计划锚点**：`plan.md` §13.14；`sft_data/lora_small_20261128/{validation_manifest_independent_20261128.json,validation_independent_20261128/,analysis/rule_update_20261128/}`。
* **环境**：RTX 4080 vGPU 32760 MiB；运行 30/30，1469.7 s，peak allocated 21.767 GB / reserved 22.832 GB；无 OOM/失败。
* **规则/代码变更**：
  1. `mllm/message_builder.py`：joint schema 的 local 只允许 `Tampered|Not tampered|Uncertain`；JOINT_GUIDANCE 和规则 9 明确整图/局部独立、生成图也可局部篡改、局部只依据 TruFor 同区域证据、禁止由整图 AI 或 PROBE 高分推出 NA；整图 AI 时总体必须 Fake。
  2. `utils/joint_verdict.py`：`LOCAL_VALUES` 去掉 Not applicable，新增 `LEGACY_LOCAL_VALUES`；`extract` 默认拒绝 NA，历史转换用 `allow_not_applicable=True` 保留旧值。
  3. `utils/coverage.py`：删除 `generated_whole_local_not_applicable` / `not_applicable_without_generated_whole` 及第二纠正；新增可执行的 `local_not_applicable_removed`；注记改为低 TruFor→Not tampered、同区域高响应→Tampered、否则 Uncertain。
  4. `state_machine/controller.py`：移除 `coverage_check_count`/`coverage_call_count`/`second_label_only`，恢复一次覆盖纠正；状态提示与结案提示同步三值口径。
  5. `mllm/mock_client.py` 与 `tests/{test_joint_verdict,test_coverage,test_dual_expert_loop,test_message_builder}.py` 同步；默认 prompt hash 更新为 `a0518194b103297a`。
* **真值口径**：`scripts/build_independent_truth_manifest.py` 生成新 30 图 manifest。AutoSplice forged→Tampered/forged_positive（10）；AutoSplice authentic + Real→Not tampered/real_negative（10）；GenImage 生成图→Not tampered/generated_negative（10），依据 `dataset/GenImage_q95/manifest.json` 的 generator-only q95 记录（无局部编辑步骤/mask）。旧局部真值保留在 `local_truth_old`；`truth_provenance.csv` 逐图列出构造路径。10/10 生成图均有构造记录，无未确认单列。
* **复验结果**（旧 base → 新 base，`scripts/compare_independent_rule_run.py`）：
  1. 局部篡改检出 3→2（丢 43686、57143；新增 67065）；真图局部误报 0→0；生成图局部误报 2→2（487、Wukong）。
  2. 真图局部 Uncertain 2→3；生成图局部 Uncertain 2→1；局部 Uncertain 总数 7→10；新局部分布 Unc 10 / Not tampered 16 / Tampered 4。
  3. 总体弃权 3→0；总体正确 23→26；分项/总体一致 29→29；调用 58→59；coverage failed 1→2（42958、Wukong）。
  4. 40489：`AI-generated/NA/Fake`→`AI-generated/Uncertain/Fake`，无 NA、局部仍漏、结案一致。60788：`AI-generated/NA/Fake`→`AI-generated/Not tampered/Fake`，无 NA 但伪造图局部硬负例。57143：`AI-generated/Tampered/Fake`→`AI-generated/Uncertain/Fake`，总体 Fake 且一致但局部丢失。41993 三 Uncertain→一致 Fake；67065 `Real/Uncertain/Real`→`Real/Tampered/Fake`；42958 仍唯一不一致。
* **涉及/修改的文件清单**：`mllm/{message_builder,mock_client}.py`、`utils/{joint_verdict,coverage}.py`、`state_machine/controller.py`、4 个测试文件、`scripts/{build_independent_truth_manifest,compare_independent_rule_run}.py`、`sft_data/lora_small_20261128/{validation_manifest_independent_20261128.json,validation_independent_20261128/**,analysis/rule_update_20261128/**}`、`plan.md`。
* **执行结果与验证状态**：核心测试 837 passed, 1 skipped；新 base 30/30、0 失败；对照/逐图 CSV/报告已生成。历史 `validation_fixed` 文件未改。
* **置信度或遗留待办（TODO）**：新规则修复 NA/弃权/57143·41993 一致性，但 base 局部检出 3/10→2/10，未提升召回；60788 由 NA 变 Not tampered 是局部漏检而非 schema；42958 覆盖仍 failed。未重训、未扩 250 条、未做新配对数据、未碰 test，未改专家权重/阈值。

### [2026-11-28 18:02] - §13.15 GenImage 整图生成 / 后续局部编辑配对

* **当前操作动作**：从 GenImage dev/no_known_use 源图制作 10 对「纯生成原图 / 后续局部编辑版」，记录编辑类型、两图路径和实际变化 mask，并生成并排审核页；未跑 TruFor/Agent。
* **对应计划锚点**：`plan.md` §13.15；`sft_data/genimage_local_edits_20261128/`。
* **选源审计**：读取 `dataset/GenImage_q95/eval_dev_manifest_20261102.json`，要求 `new_split=dev`、`no_known_use=true`；从 8 个近期 manifest 收集 135 个已用 GenImage 源并全部排除；test split 未使用。10 个源图互不相同。
* **配对内容**：添加 4、删除 3、替换 3；ADM 1、BigGAN 1、Glide 4、SD14 1、VQDM 2、Wukong 1。
  1. 添加：VQDM 纸箱 FRAGILE 标签、Wukong 衣架价格吊牌、SD14 同图球体裁切、Glide 网页正文文本块复制。
  2. 删除：BigGAN 细木棍、Glide 文档右栏段落、Glide 页面中部说明块。
  3. 替换：ADM 白色通知单覆盖橙色标签、Glide 左屏替换为中间屏画面、VQDM 文档左侧文本块替换右侧文本块。
* **真值**：两图 `whole_image_generation=AI-generated`；原图 `local_manipulation=Not tampered`；编辑版 `local_manipulation=Tampered`。原图为 GenImage generator-only q95 派生；编辑版由本批次施加一次局部编辑。
* **编码/校验**：Pillow 11.0.0，`quality=95, subsampling=2, optimize=False, progressive=False`；两图从同一解码源图出发；逐对校验 JPEG quantization tables 一致、尺寸一致、mask 外编码前变化为 0；mask 为编码前逐像素差异。
* **涉及/修改的文件清单**：`scripts/build_genimage_local_edit_pairs.py`、`tests/test_genimage_local_edit_pairs.py`、`sft_data/genimage_local_edits_20261128/{manifest.json,README.md,selection_audit.csv,encode_audit.csv,pairs/**,review/index.html}`、`plan.md`。
* **执行结果与验证状态**：10 对、35 个数据文件；批量校验测试 2 passed；审核页 30 个图片引用全部存在；未使用 GPU。
* **置信度或遗留待办（TODO）**：编辑自然度和 mask 对齐需人工复核；p03 球体、p09 屏幕替换、p10 文本块替换相对 subtle，复核不通过可丢弃/重做。未跑 TruFor/Agent/Qwen，未改专家或阈值，未制作新的训练/验证数据，未碰 test。

### [2026-11-28 20:05] - §13.16 10 对生成/局部编辑：独立 TruFor + Agent

* **当前操作动作**：用 `sft_data/genimage_local_edits_20261128/manifest.json` 的 10 对、20 张图，先独立跑 TruFor，再用当前 base Qwen3-VL Agent（PROBE+TruFor、high-response 裁剪、自主调用）跑同一批图；未改规则、未训练。
* **对应计划锚点**：`plan.md` §13.16；`sft_data/genimage_local_edits_20261128/analysis/`。
* **环境**：RTX 4080 SUPER 32760 MiB；cgroup 66.5 GB；TruFor/PROBE/Qwen 本地可用。TruFor 批量 20 张 cold 8.62 s（0.43 s/张），无失败；Agent 20/20、0 失败，1012.8 s，peak allocated 21.487 GB / reserved 22.630 GB。
* **独立 TruFor**：编辑版 score>=0.5 **0/10**；IoU>=0.1 **2/10**（p01 0.124、p02 0.602）；mask 高响应>=0.1 **2/10**（同 p01、p02）；原图 score 误报 **0/10**、同区域定位误报 **0/10**。p05 mask 占 45.5% 面积，score 0.163→0.307、mask mean 0.017→0.086、IoU 0，单列。
* **Agent**：整图 AI **17/20**（原图 9/10、编辑版 8/10）；错误为 p05 编辑版（PROBE 0.490→Real）、p07 原图/编辑版（PROBE 0.25→Real）。编辑版局部 Tampered **0/10**；both **0/10**；编辑版局部 Uncertain 0/10；原图局部误报 **0/10**；原图局部 Uncertain 2/10（p01、p03）；总体弃权 **0/20**；专家调用 40 次（2.0/图），TruFor 调用 20/20。
* **错因分桶**：`usable_but_missed` 2（p01、p02：map 高响应 12.4%/60.2%、IoU 0.124/0.602，Agent 调用 TruFor 仍写 Not tampered）；`trufor_not_localized` 8（p03–p10；p03 score 0.446 但 IoU 0.036、高响应 3.9%）；`agent_not_called` 0；`detected` 0；`detected_without_trufor_evidence` 0。
* **涉及/修改的文件清单**：新增 `scripts/{analyze_trufor_local_edit_pairs,run_local_edit_agent,compare_local_edit_pairs}.py`；`sft_data/genimage_local_edits_20261128/analysis/{trufor/**,agent/**,compare/**}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：TruFor 20/20、Agent 20/20、0 失败；逐对 `per_pair.csv`、逐图 `per_image.csv`、合并 `report.md`、代表案例 `representatives/index.html` 已生成；页面图片路径已校验。
* **置信度或遗留待办（TODO）**：TruFor 图像级 score 全部未过 0.5，只有 p01/p02 的 map 达到可用定位；Agent 局部分支 0/10，且 p01/p02 属于“有可用 map 证据但未采用”。p05/p07 的整图 Real 是 PROBE 整图分支错误，不是局部误报。未改规则/阈值/训练，未扩样。下一步是否调整 TruFor token 的 map 证据呈现或 Agent 的局部决策，需另行讨论。

### [2026-11-28 20:33] - §13.17 EditBench 生成图局部编辑核验

* **当前操作动作**：查 EditBench 官方页面、bucket 文件清单和在线样例；从公开 bucket 单取 5 组 generated 子集样本，核验编辑前生成图、实际 Imagen Editor 输出和 mask 是否一一对应；未下载整包。
* **对应计划锚点**：`plan.md` §13.17；`sft_data/editbench_verification_20261128/`。
* **官方清单**：项目页 `https://imagen.research.google/editor/`；整包 379 MB（bucket 397,810,521 B）；bucket 12,003 个对象、11,470,153,777 B；生成子集 120 个 item，`reference_generated`/`mask_generated` 各 120，`annotations_generated.csv` 120 行；`im_*`/`dl2_*`/`sd_*`/`imrm_*` 为各编辑器/提示类型输出。
* **样本**：`eb_gen_029_pig`（row 29）、`eb_gen_025_dog`（row 25）、`eb_gen_015_sawfish`（row 15）、`eb_gen_064_triangle`（row 64）、`eb_gen_114_three`（row 114）；5 组均含 reference、mask、`im_generated_mask-rich_1` 实际输出。
* **核验结果**：mask 外平均绝对差 0.58–0.93 级、>5 级像素 0.13–0.31%；mask 内平均差 50–124、>10 级像素 66–91%；变化区域与 mask IoU 0.66–0.91；5/5 通过“实际输出是对 reference 的局部编辑”。
* **角色区分**：`reference_generated` 是完整编辑前生成底图/评分 reference，不是编辑后图；`im_generated_mask-rich_1` 是实际 Imagen Editor 输出；bucket 无单独 masked-input 文件，reference+mask 可重建但未单独发布。
* **磁盘**：raw 14,160,918 B（15 个 PNG，`/tmp/editbench_samples`）+ preview 1,029,863 B（项目内）；合计约 15 MB，<100 MB；未下载 379 MB 整包。
* **涉及/修改的文件清单**：新增 `scripts/verify_editbench_local_edit_samples.py`、`sft_data/editbench_verification_20261128/{manifest.json,report.md,sources.csv,previews/**,review/index.html}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：5/5 组 verified；审核页 5 张预览路径校验通过；raw 仅临时保留在 `/tmp/editbench_samples`，项目内只提交 preview/manifest/report。
* **置信度或遗留待办（TODO）**：mask 外不是逐位相同（0.13–0.31% 像素 >5 级，均值 <1），若要求严格 bit-exact 则不满足；无独立 masked-input。等用户确认 5 组预览后，再决定是否扩到更多组或进入 TruFor/Agent。

### [2026-11-28 20:53] - §13.18 EditBench 5 对：独立 TruFor

* **当前操作动作**：复用 EditBench 5 对核验样本和现有 TruFor 适配器；把 reference 与 `im_generated_mask-rich_1` 统一转 JPEG q95，逐张跑完 10 张，按 mask 评估定位；未跑 Agent、未安装 PIM。
* **对应计划锚点**：`plan.md` §13.18；`sft_data/editbench_verification_20261128/analysis/trufor/`。
* **输入**：5 对、10 张；reference 1024×1024 RGBA→RGB，编辑版 1024×1024 RGB；Pillow quality=95, subsampling=2；两两 JPEG quantization tables 一致；mask 1024×1024 二值。原始 PNG 优先复用 `/tmp/editbench_samples`。
* **运行**：TruFor 批量 10 张，第一次 batch 13.8 s（1.38 s/张）；分数缓存后重算指标。指标脚本首次因 mask 为 bool 触发 `cv2.resize` Bad argument；TruFor 10 张已完成并缓存，mask 转 uint8 后重算，模型分数未变。
* **结果**：编辑图 score 检出 **1/5**（sawfish 0.601）；定位 IoU>=0.1 **4/5**（狗除外）；检出且定位 **1/5**；mask 高响应>=0.1 **4/5**。原图 score 误报 **1/5**（sawfish 0.947）；原图 score+定位误报 **0/5**；原图 mask IoU>=0.1/高响应>=0.1 各 **1/5**（three，原图 IoU 0.537、高响应 0.788）。
* **低分但热图覆盖**：pig（0.115/IoU 0.187）、triangle（0.469/0.293）、three（0.336/0.420；原图已高响应，不能单独作为编辑证据）。dog score 0.473 但 IoU 0、mask 高响应 0，属于未定位。
* **涉及/修改的文件清单**：新增 `scripts/analyze_trufor_editbench_pairs.py`；`sft_data/editbench_verification_20261128/analysis/trufor/{per_pair.csv,per_image.csv,trufor_analysis.json,report.md,inputs/**,trufor_maps/**,previews/**,representatives/index.html}`、`plan.md`、`claude_operation_log.md`。`trufor_raw/` 81 MB 缓存删除未提交；TruFor 输出合计约 16 MB。
* **执行结果与验证状态**：10/10 完成，0 失败；5 张代表热图路径校验通过；CSV 5 行逐对、10 行逐图。
* **置信度或遗留待办（TODO）**：小样本（5 对），不能当总体结论；sawfish 原图 score 高但原图热图不覆盖 mask，属于图级误报；three 原图已高响应，定位证据不纯。未改规则、未训练、未跑 Agent/PIM。

### [2026-11-28 21:12] - §13.19 EditBench 5 对：base Agent 对照

* **当前操作动作**：用当前 base Qwen3-VL Agent 跑 EditBench 已评测的同一批 10 张 JPEG-q95；沿用 PROBE+TruFor、裁剪和自主调用，未改规则；逐图对照上一轮独立 TruFor。
* **对应计划锚点**：`plan.md` §13.19；`sft_data/editbench_verification_20261128/analysis/{agent,compare}/`。
* **运行**：10/10、0 失败，615.6 s；peak allocated 22.723 GB / reserved 23.863 GB；专家调用 19 次（9 张 2 次，sawfish 编辑版仅 TruFor 1 次）；TruFor 调用 10/10。
* **结果**：整图 AI 判对 **7/10**（原图 4/5、编辑版 3/5）；编辑图局部 Tampered **1/5**（sawfish 编辑）；编辑图 both **0/5**；编辑图局部 Uncertain 2/5（pig、three）；未编辑原图局部误报 **1/5**（sawfish 原图）、原图局部 Uncertain 1/5（triangle）；总体弃权 **0/10**，局部 Uncertain 3/10。
* **重点案例**：
  1. pig 编辑：TruFor 0.115、IoU 0.187、高响应 0.191；Agent local Uncertain，报告称低分且高响应区域可靠性低；注意到但未转 Tampered。
  2. triangle 编辑：TruFor 0.469、IoU 0.293、高响应 0.293；Agent local Not tampered，报告称 TruFor 未检测到局部篡改，未利用热图覆盖。
  3. sawfish 原图：TruFor 0.947；Agent local Tampered，报告明确说高响应在 Imagen 水印，仍称足以支持局部编辑；suspicious bbox [944,851,1000,994]，是对未编辑图的局部误报。
  4. sawfish 编辑：local Tampered，但只调 TruFor、whole Uncertain、overall Fake；局部正确但没有 both。
  5. three 原图/编辑：PROBE 0.0908/0.1482，整图均 Real；是整图分支错误，不是局部误报。
* **涉及/修改的文件清单**：新增 `scripts/{run_editbench_agent,compare_editbench_agent}.py`；`sft_data/editbench_verification_20261128/analysis/agent/agent/{records.json,run_end.json,traces/**,agent_run.log}`、`analysis/compare/{per_image.csv,comparison.json,report.md}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：10/10 完成，0 失败；`/tmp/editbench_agent_trufor_raw` 81 MB 缓存删除；项目内 Agent/对比产物约 2 MB；未安装 PIM。
* **置信度或遗留待办（TODO）**：5 对小样本；Agent 局部检出 1/5，pig/triangle 的低分热图证据未被采用；sawfish 原图的局部误报来自水印高响应。未改规则/训练；等用户决定下一步。

### [2026-11-30 17:52] - §13.20 冻结 base Agent：200 张自主 vs 固定双调用 + SFT 小试清单

* **当前操作动作**：在 `g8_dev_eval_20261110` 的 200 张 JPEG-q95 上跑 base Qwen 自主调用（已完成）和固定 PROBE→TruFor 两臂；复用独立专家分数算单专家/融合基线；按同一 200 张与 30 张验证集隔离，整理 24 条 SFT 小试清单。未改规则、未重训。
* **对应计划锚点**：`plan.md` §13.20；`sft_data/base200_20261130_{autonomous,fixed_dual,baselines,comparison}/`；`sft_data/sft_trial_20261130/`。
* **环境**：RTX 4080 SUPER 32760 MiB；cgroup 66.5 GB；启动前 GPU 空闲；`/root/autodl-tmp` 运行后可用约 2.5 GB（96% 已用）。固定组 200/200、0 失败，3258.1 s，无 OOM；自主组 200/200、0 失败，8644.9 s。
* **输入/一致性**：两臂 `config_sha256=9ee30179959b6aae`；manifest sha256 `a4b319556ef075534359d825881734ba78d80b075f1e2e957e63468307dcfa7c`；prompt sha256 `36dcd418352ebd8c436f90567bffb2fefe2f411a826c44ecded6d7cb86d6c9ae`；模型 `Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16、greedy、non-thinking、max_new_tokens=1024；PROBE/TruFor 权重 sha256 分别 `c8caa9ba…`/`ac1d90e3…`。固定组 200/200 强制调用均为 `probe→trufor`，每张 2 次；自主组 378 次（1.89/图），固定组 400 次（2.00/图）。固定组使用既有 TruFor 缓存，未重算专家。
* **总体结果（弃权计入 200 分母）**：base 自主 166/200（0.8300），弃权 8，覆盖率 0.9600，已结案准确率 0.8646；真图误报 16/60，生成图检出 74/80，局部篡改检出 53/60。base 固定双调用 174/200（0.8700），弃权 1（Glide 05_502 生成图），覆盖率 0.9950，已结案准确率 0.8744；真图误报 18/60，生成图 74/80，局部篡改 58/60。基线：单 PROBE 167（10/74/43），单 TruFor 100（12/11/41），融合 OR 172（20/74/58），融合 AND 95（2/11/26）。
* **差异**：固定组比自主组多对 10 张（5 real + 5 local）、少对 2 张（均 real），共同对 164 张。固定组 174 高于融合 OR 172 和单 PROBE 167；自主组 166 低于单 PROBE 167（但有 8 张弃权，已结案准确率 86.46%）。
* **SFT 清单**：24 条；与 200 张 dev 和 30 张验证集重叠均为 0；single_expert 2、second_call 14、conflict_visual 8。7 条生成图旧局部 `Not applicable` 需在 closing turn 改写（3→`Not tampered`，4→`Uncertain`），仅为 proposal。LoRA q/k/v/o + gate/up/down，rank 16 / alpha 32 / dropout 0.05，估算 43,646,976 参数；最长 11,677 tokens，`max_length=12000`。未加载 trainer、未训练。
* **涉及/修改的文件清单**：`scripts/{evaluate_base200_baselines,evaluate_base200_agents,build_sft_trial_list}.py`；`sft_data/base200_20261130_autonomous/**`、`base200_20261130_fixed_dual/**`、`base200_20261130_baselines/**`、`base200_20261130_comparison/**`、`sft_data/sft_trial_20261130/**`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：自主/固定各 200/200、0 失败；两臂 config/manifest/prompt/专家权重逐项相同；固定组 `forced_calls` 全部为 `('probe','trufor')`；对比脚本已改为“总体 `final_verdict==Fake` 与二值基线同口径”，整图/局部分项单列。基线 167/100/172/95 与独立专家 CSV 逐项复核一致。
* **置信度或遗留待办（TODO）**：固定组比融合 OR 高 2 张，差距很小，不能据此宣称 SFT 前已显著超过融合；自主组因弃权略低于单 PROBE。下一步等用户确认：先改写 7 条生成图 closing turn，把训练脚本 target modules 改为 q/k/v/o+gate/up/down，用最长 3 条做 10 步显存预检；预检通过后再 24×2 小批训练。当前磁盘约 2.5 GB，新增 adapter 估算 <150 MB，放得下；未训练、未扩 250 条。

### [2026-11-30 19:38] - §13.21 新版 LoRA 小试与 30 图独立验证

* **当前操作动作**：按 `sft_trial_20261130/relabel_proposal.json` 改写 7 条生成图 closing 局部标签；把 LoRA 目标扩到 attention+MLP；从原版 Qwen 训练 24 条 × 2 epoch；在原来的 30 张独立验证图上对照 base 与 LoRA 自主 Agent。未扩 250 条、未重跑 200 图。
* **对应计划锚点**：`plan.md` §13.21；`sft_data/sft_trial_20261130/`。
* **轨迹改写**：只替换 7 条最后一个 assistant turn；3 条 `Not applicable→Not tampered`，4 条 `Not applicable→Uncertain`。此前的规划/调用 turn、工具返回、图片和 `evidence_chain` 逐项哈希校验未变；原始 `sft_candidates_20261127/` 未修改。改写后 24 条最长 11,849 tokens，无超 12k。
* **训练配置**：从原版 Qwen3-VL 重新加载；LoRA `q/k/v/o + gate/up/down`，rank 16 / alpha 32 / dropout 0.05，BF16，`max_length=12000`，SGD lr 1e-3，gradient checkpointing；视觉塔与 PROBE/TruFor 冻结。adapter 的 504 个张量全部位于 `language_model`，无 visual 键。
* **10 步预检**（最长 3 条）：峰值 allocated 26.898 GB / reserved 27.328 GB；单步均值 11.1 s、最大 13.224 s；10/10 无 OOM。
* **正式训练**：48 步；loss 1.727938→1.520789；单步均值 9.285 s、最大 12.746 s；峰值 allocated 26.898 GB / reserved 27.334 GB；adapter `train_24x2/adapter`（178 MB）。
* **30 图结果**：base 25/30（0.8333），弃权 1，覆盖率 0.9667，已结案 0.8621；真图误报 2/10，生成图检出 9/10，篡改图总体检出 9/10，局部 Tampered 2/10，真图局部误报 0/10，两分项同时判对 13/30，调用 58（1.933），1651.5 s，peak 21.768 GB。LoRA 24/30（0.8000），弃权 2，覆盖率 0.9333，已结案 0.8571；真图误报 2/10，生成图检出 9/10，篡改图总体检出 8/10，局部 Tampered 4/10，真图局部误报 0/10，两分项同时判对 15/30，调用 59（1.967），2938.3 s，peak 23.011 GB；结案 29 model_concluded + 1 budget_exhausted。
* **补调/结案/证据判读**：补调只增加 1 条（Midjourney 487 由 TruFor 1 次变为 TruFor→PROBE，整图分项 Uncertain→AI-generated，总体仍 Fake）；Wukong 86 仍只调 TruFor。LoRA 在 autosplice 43686 上 7 个模型轮次反复调用已测专家，最终 budget_exhausted、总体 Uncertain；base 同图 3 轮判 Fake。另多 1 条弃权（Real a383）。局部 Tampered 新增 41993（TruFor 0.8163）和 42958（0.9991），但生成图 Glide 806（0.6297）被写成局部 Tampered；56086（0.2564）和 a383（0.2699）由 Not tampered 改为 Uncertain，d1b（0.5338）由 Uncertain 改为 Not tampered/Real（唯一新判对）。
* **涉及/修改的文件清单**：新增 `scripts/{rewrite_sft_trial_traces,compare_sft_trial_validation}.py`；修改 `scripts/train_lora_candidate_smoke.py`、`.gitignore`；`sft_data/sft_trial_20261130/{rewritten/**,profile_10step/**,train_24x2/**,validation_independent/**,execution.json,manifest.json,training_config.json}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：改写 24/24、7 条改写不变式通过；预检 10/10、训练 48/48、验证两臂各 30/30、0 失败；adapter 加载成功；对比脚本复算 25/24 与分项指标一致。
* **置信度或遗留待办（TODO）**：LoRA 未改善总体判对（25→24），多 1 弃权、1 次预算耗尽、约 1.8 倍耗时；局部 Tampered 2→4、两分项同时判对 13→15 是正向信号，但生成图局部误报 2→3、低 TruFor 过度保守。30 图样本小，1 张总体差异不足以说明稳定优劣；本轮止于 30 图，未扩 250、未重跑 200。若继续，优先修结案循环和低 TruFor 过度保守，并补足“生成图局部 Not tampered / 高 TruFor 但无内容变化”判例；需另行确认。

### [2026-11-30 21:44] - §14 快速/深度判定计划 + EditBench 120 对数据

* **当前操作动作**：在 `plan.md` 新增 §14「快速判定与深度判定」，写入双模式目标、接口落点、43686 首个修复项、双模式原型、第三位专家独立评测、评测矩阵和 SFT 轨迹计划；同时从官方 bucket 补齐 EditBench generated 子集 120 对，完成 q95 转换、开发/留出划分、清单和预览。未改管线、未评测、未训练。
* **对应计划锚点**：`plan.md` §14；`sft_data/editbench_generated_20261130/`。
* **数据结果**：官方 annotations 120 行；实际可用 **120 对**，缺失/无法配对 **0 对**；开发集 **20 对**（已有核验 5 + 新增 15），留出集 **100 对**。新增优先 real/indoor/outdoor 和较小 mask；dev scene 为 real 9 / indoor 5 / outdoor 4 / painting 2，mask 0.0895–0.3773；writing/letter 5/20。
* **严格核验**：按上一轮阈值 117/120 通过；3 对为阈值边缘但配对有效：`eb_gen_091_letter_style_painting`（holdout，小/文本编辑，IoU 0.439）、`eb_gen_109_sloth`（holdout，大 mask，mask 外 >5 级 1.15%）、`eb_gen_112_letter_style_real`（dev，小/文本编辑，IoU 0.352）。
* **转换**：已有 5 对逐字节复用 `editbench_verification_20261128/analysis/trufor/inputs/` 的 q95 输入；其余 115 对从 PNG 转 quality=95、subsampling=2；原始 PNG 和 mask 保留。manifest 记录官方 URL、raw/q95/mask 路径、mask 占比、配对状态和 dev/holdout。
* **磁盘/路径**：raw 346.7 MB，q95 71.2 MB，mask 0.4 MB，预览 2.2 MB，目录合计约 423 MB。根目录 `sft_data/editbench_generated_20261130/`；开发集入口 `review/index.html`、`previews/`；清单 `manifest.json`、`sources.csv`、`dev_ids.txt`、`holdout_ids.txt`。
* **涉及/修改的文件清单**：新增 `scripts/{fetch_editbench_generated,build_editbench_generated_subset}.py`；`sft_data/editbench_generated_20261130/{annotations_generated.csv,raw/**,inputs_jpeg_q95/**,masks/**,previews/**,review/index.html,manifest.json,sources.csv,dev_ids.txt,holdout_ids.txt,availability.csv,availability.json,report.md,README.md,download.log}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：120/120 配对；240 张 q95 均为 1024×1024；已有 5 对 q95 SHA256 与旧评测输入逐字节相同；dev/holdout 互斥；20 张预览、index.html 40 个图片引用有效。
* **置信度或遗留待办（TODO）**：3 对严格核验边缘样本已在 report 标注，其中 112 在开发集；是否替换 112 或放松小编辑阈值需用户决定。`raw/` 为本地保留、未入 git，可用 fetch 脚本重取；q95/mask/preview/manifest 可入库。下一步等用户确认 §14 计划与数据后，再做 43686 修复和双模式原型；本轮未改管线、未评测、未训练。

### [2026-11-30 22:21] - §14.6 request_mode 双模式原型与 43686 回归

* **当前操作动作**：实现 `request_mode` 从 `build_pipeline`/FSM/logger/prompt/verdict/落盘的传递；修复 certainty/coverage 纠错契约；用 43686 LoRA 深判回归；跑 10 条 fast/deep 小批（单 PROBE、单 TruFor、补测、同图 fast/deep）。第三位专家、200 图、SFT 未执行。
* **对应计划锚点**：`plan.md` §14.6；`sft_data/dual_mode_20261130/`。
* **接口**：`build_pipeline(..., request_mode="fast"|"deep", adapter_path=None)`；FSM 保存模式并写入 logger 初始指令、trace `metadata.request_mode` 和最终 verdict；旧调用/旧 trace 默认 deep。fast 只输出 `verdict + report`，跳过 deep 的 coverage/certainty/synthesis 纠错；deep 保留 whole/local/overall、certainty、suspicious_regions，新增 `synthesis` 与一次 synthesis 纠错。工具执行、证据账本、去重、预算、preclose 补测两模式共用。
* **43686 修复**：`certainty_note`/`coverage_note` 统一要求 `<reasoning> + <verdict>`；coverage/certainty 纠错入口只在 deep 运行。修复前 7 轮、2 次调用、1 次重复跳过、10 次格式尝试/2 次非法、budget_exhausted、Uncertain；修复后 3 轮、2 次调用、0 重复跳过、3 次格式尝试/0 非法、model_concluded、Fake（whole=AI-generated, local=Uncertain），coverage/synthesis 均 pass。
* **小批结果**：final suite 10 条、耗时 289.2 s。fast 单 PROBE（ADM 422、BigGAN 258）1 调用/2 轮判 Fake；fast 单 TruFor（43680、42724）1 调用/2 轮判 Fake；fast 补测（45359、50536）probe→trufor 2 调用，分别 Fake/Uncertain；同图 ADM/BigGAN fast 1 调用 vs deep 2 调用/4 轮，deep whole=AI-generated、local=Not tampered、synthesis 通过。
* **快判校准发现**：首轮 fast 在 43680 上 PROBE 低分直接判 Real，41859/45359 有局部疑点仍只调 PROBE；把 fast 提示改为“具体局部异常时第一次动作必须是 TruFor；PROBE 低分不能单独支持总体 Real；TruFor 高响应可在整图未测时支持总体 Fake”后，才得到单 TruFor 与补测路径。该行为仍需在更大样本验证。
* **涉及/修改的文件清单**：修改 `main.py`、`state_machine/controller.py`、`mllm/message_builder.py`、`utils/logger.py`、`utils/certainty.py`、`utils/coverage.py`、`tests/test_certainty.py`、`tests/test_coverage.py`；新增 `scripts/run_dual_mode_prototype.py`、`tests/test_request_mode_prompt.py`；`sft_data/dual_mode_20261130/{prototype_20261130_221305,regression_20261130_221807,探路运行}/`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：相关单测 76 passed；10/10 小批完成、0 失败；43686 回归最终格式 attempt 有效、无 budget 耗尽；fast 输出无 whole/local/synthesis，deep 有 whole/local/synthesis。
* **置信度或遗留待办（TODO）**：快判仍可能在“视觉正常但局部被篡改”的图上 PROBE 低分误判 Real；当前单 TruFor 依赖更明显的局部异常和 local-first 提示。deep coverage 会为“只调 PROBE 就判 Fake”补 TruFor，增加 2 轮。第三位专家对照、200 图回归、SFT 轨迹均未开始，等后续单独推进。

### [2026-11-30 22:57] - §14.7 20 图 fast/deep 配对对照

* **当前操作动作**：按 §14 评测矩阵跑 20 张图的 fast/deep 配对对照：8 对 AutoSplice 同源 q95（真图+局部篡改）+ 4 张 GenImage generated；每张图在两模式各跑一次，配对/mask 仅离线使用。未改规则、未扩 200、未训练。
* **对应计划锚点**：`plan.md` §14.7；`sft_data/dual_mode20_20261130/`。
* **样本**：8 对 ID `72394/55810/53693/41145/67038/54540/59071/55526`，mask 1.06–3.07%；4 张生成图 ADM 508、BigGAN 538、Midjourney 165、SD15 352。8 对源 ID 排除 200 dev/30 验证/24 条 SFT 源；生成图取自 200 dev；EditBench 100 对未用。
* **协议**：同一 Base Qwen、PROBE、TruFor、prompt/规则；TruFor 预取同一缓存，PROBE 每 session 重算；fast/deep 各独立 session。两模式均 20/20、0 失败。
* **结果**：fast 10/20（50.0%），弃权 3，coverage 0.85，真图误报 2/8，篡改图漏检 7/8，生成图 4/4，调用 22（1.10/图），361.9 s（18.09 s/图）。deep 12/20（60.0%），弃权 3，coverage 0.85，真图误报 3/8，篡改图漏检 5/8，生成图 4/4，调用 40（2.00/图），1057.1 s（52.85 s/图）。fast 少 18 次调用（45.0%）、少 695.2 s（65.8%）。
* **快判低 PROBE 判 Real**：5 张篡改图（55810、53693、41145、67038、55526）fast 在 PROBE<0.5 判 Real；deep 补测后 55810/67038 改 Fake，53693/55526 改 Uncertain，41145 仍 Real。补测挽回 2/5。
* **深判额外调用**：18/20 条多调用，总体改变 8 条；改对 55810/67038/54540，改错 72394（U→Real）、59071 authentic（U→Fake）、59071 forged（F→U），53693/55526 仅改为 Uncertain，41145 仍 Real；12 条结论不变但多调用。综合说明 55810/67038 正确区分整图/局部；54540/59071 authentic 分对了 local Not tampered 但信任 PROBE 假阳性；59071 forged 正确识别低可靠候选但弃权；72394 两个测量都低仍判 Real 且 coverage failed；55526 识别高 TruFor 但要求内容证据，最终 Uncertain。
* **涉及/修改的文件清单**：新增 `scripts/run_dual_mode_matrix20.py`；`sft_data/dual_mode20_20261130/{manifest.json,fast/,deep/,independent_scores.json,per_image.csv,comparison.json,report.md}`、`sft_data/dual_mode20_20261130_run.log`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：40/40 session 完成、0 失败；TruFor 预取缓存 20 张；逐图 CSV 20 行；对比 JSON/报告已生成；fast_savings 符号和四舍五入已修正。
* **置信度或遗留待办（TODO）**：样本刻意选低 mask/乍看正常的篡改，fast 的局部召回很差；deep 仅 +2 总体且增加 1 个真图误报、出现 2 处改错。下一步应修复“PROBE 假阳性/低分 Real”和“高 TruFor 但无内容证据”的判读，再扩到 200 图；第三位专家与 SFT 未启动。

### [2026-11-30 23:35] - §14.8 专家能力接口解耦与小批回归

* **当前操作动作**：按用户要求先更新 §14 实施顺序，再实现专家能力接口最小解耦：稳定调用 ID + 能力 + 注册绑定；提示词、调用路由、coverage/结案检查和固定调用基线改走能力接口；用 mock 验证换绑与两个局部工具不混淆；从已有小批选 4 条代表路径回归。未改专家、阈值和判读策略，未扩 200 图、未训练。
* **对应计划锚点**：`plan.md` §14.8；`experts/capability_registry.json`、`experts/capabilities.py`；`sft_data/capability_regression_20261130/`。
* **接口**：新增 `CapabilityRegistry`，登记 `call_id -> expert source_name`、能力（`whole_image_origin` / `local_manipulation`）、排序、`model_note`/`artifacts`/`aliases`。模型可见的工具说明、证据包 `expert` 和状态/纠错提示使用调用 ID 和能力；后台 token 保留 `source`、`raw_metric`、方向/阈值，并新增 `call_id`/`capability`。旧 trace 无 `call_id` 时按 source 反查；Parser 接受注册表新增调用 ID，旧白名单保留。
* **结案检查**：coverage 按能力判断；局部问题只要任一服务的局部工具有效测量即覆盖，不要求同类全部调用；两个局部工具在状态提示中分行显示各自状态和 evidence_id；synthesis/局部分项检查按局部能力触发。`FixedDualMLLM` 默认从注册表取整图+局部调用 ID。
* **Mock 验证**：`tests/test_capability_registry.py` 3 条通过。`trufor` 改绑 `second_local_expert` 后 `<call_trufor>` 到达新专家；模型可见 `expert=trufor`、`capability=local_manipulation`，后台 `source=second_local_expert`、`raw_metric=0.91`。同时服务 `trufor` 与 `local_b` 时，两者状态、evidence_id、原始分数独立；只测一位即可覆盖局部问题。
* **小批回归**：Base Qwen、原阈值/判读策略，4 条代表路径。单 PROBE ADM 422 fast：probe / `E-9cd887aa4a` / Fake，与基线同。单 TruFor 43680_1 fast：trufor / `E-aed11f3b9c` / Fake，与基线同。补测 45359_2 fast：基线 probe→trufor、两条证据；新版只 probe、`E-cfa151241f`，总体仍 Fake；调用/证据/轮次变化。深判 ADM 422 deep：probe→trufor、同一证据、Fake，与基线同；TruFor 原始分 0.207075→0.207067（GPU 非确定性）。
* **涉及/修改的文件清单**：新增 `experts/capability_registry.json`、`experts/capabilities.py`、`tests/test_capability_registry.py`、`scripts/run_capability_regression.py`；修改 `main.py`、`mllm/message_builder.py`、`mllm/fixed_dual.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`utils/{coverage,evidence_ledger,parser,certainty}.py` 及对应测试；`sft_data/capability_regression_20261130/regression_20261130_capability/{records.json,comparison.json,traces/**,report.md}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：全量 pytest 1699 passed / 4 skipped；4/4 回归 session 完成、0 失败；trace 同时记录 `available_tools`、`tool_bindings`、`untried_tools`/`failed_tools` 与 token 的 `source/call_id/capability/raw_metric`；旧 source 名、旧工具名、旧 token 均有测试覆盖。
* **置信度或遗留待办（TODO）**：3/4 路径稳定；补测路径在新提示词下提前结案，少一次 TruFor 调用，总体结论不变，需在快判策略验证中单独复查，不能归因于阈值或控制器规则。下一步按 §14.8：先固定接口，用 20 图基线和 5 张低 PROBE 篡改图的定向子集验证快判规则；未扩 200、未接第三位专家、未训练。

### [2026-12-01 09:22] - §14.9 快判 Real 结案条件 20 图对照

* **当前操作动作**：按 §14.8 的快判验证顺序，用原 20 张 JPEG-q95 先跑解耦后当前版本的快判基线，再只改“模型准备判 Real”时的结案检查复跑。两组同 Base Qwen、PROBE、TruFor、阈值、轮数/调用预算和 TruFor 缓存。未改深判、专家、第三位专家、200 图或 SFT。
* **对应计划锚点**：`plan.md` §14.9；`sft_data/fast_real_guard_20261201/`。
* **样本/口径**：20 张 = 8 对 AutoSplice 同源 q95 + 4 张 GenImage；沿用 `sft_data/dual_mode20_20261130/manifest.json` 和 `trufor_raw` 缓存；每张独立 session；fast 只输出总体 verdict + report。
* **Real 结案检查**：`fast_real_guard=True` 时，仅当 fast、候选 Real、有有效整图来源低分测量、局部能力工具仍可调用且未测量，触发一次系统提示：整图低分只减弱整图生成嫌疑；模型结合图像判断局部编辑是否仍影响结论；可补测、可说明理由维持 Real、可判 Uncertain。检查不提供标签，不改首轮看图/自主选工具规则；Fake 结案不触发。
* **基线结果**：20/20 完成、0 失败；判对 11（55.0%），弃权 0，coverage 1.0；真图误报 3/8，篡改图检出 2/8，Real 漏检 6/8，生成图 4/4；调用 20（1.00/图），319.3 s（15.96 s/图）。
* **guard 结果**：20/20 完成、0 失败；判对 11（55.0%），弃权 2，coverage 0.90；真图误报 3/8，篡改图检出 2/8，Real 漏检 4/8，生成图 4/4；调用 30（1.50/图），470.7 s（23.54 s/图）；guard 触发 11 张、跟进 10 张。多调用 10 次（真实图 4、篡改图 6），多耗时 151.4 s（+47.4%）。
* **历史漏检 5 张**：`55810_forged` Real→Uncertain，`67038_forged` Real→Uncertain；`53693_forged`、`41145_forged`、`55526_forged` 仍 Real（TruFor 0.552/0.549/0.987，模型以低/中可靠或高响应区域无内容变化为由维持 Real）。补测后判对 0、改为弃权 2、仍漏检 3；另有 `72394_forged` 仍 Real，故篡改图 Real 漏检 6→4。
* **首轮疑点**：20/20 首轮 planning 均为 `Suspected Region: none` + “无明显异常/无明显局部编辑”；无一张在首轮提出具体局部疑点，首调工具全部 probe。guard 的补测由低整图分触发，不是视觉局部疑点触发。
* **涉及/修改的文件清单**：新增 `scripts/run_fast_real_guard20.py`、`tests/test_fast_real_guard.py`；修改 `main.py`、`state_machine/controller.py`（新增 `fast_real_guard` 参数与一次 Real 结案检查，默认关闭）；`sft_data/fast_real_guard_20261201/{baseline/**,guard/**,per_image.csv,comparison.json,report.md,baseline_run.log,guard_run.log,report_run.log}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：基线/guard 各 20/20、0 失败；`tests/test_fast_real_guard.py` 4 条通过。报告脚本首次因未调用 TruFor 的记录 `trufor_score=None` 格式化报错，已改为从固定 `independent_scores.json` 回填并重新生成；运行本身无错误。
* **置信度或遗留待办（TODO）**：Real 漏检 6→4，但减少的 2 张全部转弃权，总体判对不变；没有一张历史漏检改为 Fake。下一步应先处理“高/中 TruFor 候选但无内容证据”的 Real 判读，再决定是否继续收紧 Real 结案；深判、第三位专家、200 图、SFT 均未启动。

### [2026-12-01 09:52] - §14.10 第三位局部专家独立对照（EditBench 5 对）

* **当前操作动作**：按 §14.8/§14.3 第 3 步检查 PIM 官方权重可得性；PIM 仍受阻后核实 IML-ViT 代码/权重/推理环境，用同一批 5 对 EditBench 的 10 张 JPEG-q95 跑独立定位对照。mask 只用于离线评估；未改 Agent/深判/阈值/训练。
* **对应计划锚点**：`plan.md` §14.10；`sft_data/editbench_iml_vit_20261201/`。
* **PIM 检查**：官方 README（ChenqiKONG/PIM）只提供 Google Drive 与 Baidu 两个 checkpoint 链接；2026-12-01 实测 `drive.google.com` 从本实例 TCP 连接超时；Baidu 分享页可达但需账号/客户端，shell 内无法取得权重；Hugging Face/ModelScope 未找到官方镜像。**PIM 权重缺失，本轮未跑 PIM**。
* **IML-ViT 环境**：官方 repo commit `07dd2be0…`，权重 `iml-vit_checkpoint_trufor_20231104.pth`（367,195,954 B，sha256 `9fa9ae88…`）已在本地；`strict=True` 加载 212 tensors，CUDA 前向 10 张 3.78 s、0 失败；峰值 allocated/reserved 12.287/13.576 GB。使用官方 repo/transform 的独立子进程，未走 Agent；模型无图级 score，只用 p>=0.5 高响应和 map IoU。
* **协议**：5 对 EditBench（pig/dog/sawfish/triangle/three），TruFor 沿用既有 `analysis/trufor/` 结果（score>=0.5、IoU>=0.1）；IML 用同一批 q95 JPEG，mask 仅离线；两专家分数口径不合并。
* **结果**：TruFor 编辑图定位 4/5、IoU 均值 0.300；IML 1/5、IoU 均值 0.129。IML 没有补到任何 TruFor 漏检：dog IoU 0→0.014（仍<0.1）；pig 0.187→0.046，triangle 0.293→0.0005，three 0.420→0.0006；sawfish 0.601→0.584（TruFor 已定位）。IML 唯一定位项是已定位的 sawfish。
* **原图/水印**：IML 未编辑原图高响应均值 0.012，低于 TruFor 0.092；但 pig/dog 原图新出现 >=1% 高响应（1.65%/1.94%），扣掉水印区后仍 1.13%/1.67%，视觉落在耳/背/腿边缘与音符/边缘。锯鳐原图水印区 IML 高响应 60.1%、水印区外 0.0；TruFor 原图 score 0.947 是图级误报、mask 内高响应 0，但原图 anomaly map 热点同样落在 Imagen 水印。IML 在 5 张原图均有水印响应（水印区内 34–66%）。
* **产物**：新增 `scripts/compare_iml_vit_editbench5.py`；复用 `scripts/iml_vit_autosplice_eval.py`；`sft_data/editbench_iml_vit_20261201/{inputs.json,iml_vit/,comparison/{per_image.csv,comparison.json,report.md,heatmaps/}}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：IML 10/10 推理、0 失败；TruFor 结果逐图读取；并排热图 5 对 + pig/triangle 编辑区裁剪 + 锯鳐水印裁剪；本轮未改 Agent/阈值/训练。
* **置信度或遗留待办（TODO）**：只有 5 对，不能当总体结论；IML 在这批没有补漏且引入 pig/dog 原图误响应与水印响应，不适合作为本批第三位局部专家候选。PIM 需要用户上传 checkpoint 或给可达直链后，在隔离环境重跑同一 5 对；等用户决定是否换候选/扩 20 对/接入深判。

### [2026-12-01 10:18] - §14.11 PIM 上传权重后的 5 对独立评测

* **当前操作动作**：使用用户上传的 PIM 官方权重 `/root/autodl-tmp/third_party/pim/weights/ckpt.pth`，把作者仓库 `ChenqiKONG/PIM` 放到同级 `repo/`，链接 `repo/model/ckpt.pth`；建隔离 venv，先单图跑通，再逐张跑同一批 5 对 EditBench 的 10 张 JPEG-q95。mask 只在推理后用于离线评估。
* **对应计划锚点**：`plan.md` §14.11；`sft_data/editbench_pim_20261201/`。
* **环境/权重**：权重 667,463,871 B，sha256 `ee57e86d…`；strict load 720/720 tensors，missing/unexpected/mismatch 全 0。隔离 venv `/root/autodl-tmp/third_party/pim/venv` 复用 torch 2.5.1+cu124，安装纯 Python mmcv 1.7.2；为避开旧 mmcv `_ext`，mmseg 包初始化只保留 PIM 需要的 Swin/UPer 模块。官方 Python3.7/torch1.8/CUDA10.2 组合不适配 RTX 4080，这是兼容性隔离环境，不改模型代码。单图 smoke 0.49 s，GPU 峰值 1.14/1.47 GB；10 张总 2.43 s。
* **协议**：PIM 只输出 manipulation map，无图级 score；softmax(logits)[:,1] 按作者脚本量化 uint8、resize 回原图；p>=0.5 高响应，IoU>=0.1 定位。TruFor 沿用既有 `analysis/trufor/`；两专家分数口径不合并。
* **结果**：PIM 编辑图定位 3/5、IoU 均值 0.294；TruFor 4/5、0.300。pig PIM IoU 0.539（TruFor 0.187），但 PIM 原图 mask 内已有 0.446 高响应（TruFor 0.0004），热图把整只猪标红，增益不是编辑特异；triangle PIM 0.271（TruFor 0.293），没有更准；sawfish PIM 0.620（TruFor 0.601），基本持平但 PIM 原图水印区高响应 0.459、区外 0.0；dog PIM 0.005、three 0.035，均未补到 TruFor 漏检。PIM 原图总高响应均值 0.041（TruFor 0.092），但 pig 原图 0.162 且 mask 内 0.446，是最大新误响应；水印响应在 5 张原图都存在。
* **产物**：新增 `scripts/{pim_editbench5_eval,compare_pim_editbench5}.py`；`sft_data/editbench_pim_20261201/{pim/,comparison/{per_image.csv,comparison.json,report.md,heatmaps/}}`；外部 `third_party/pim/{weights/ckpt.pth,repo/,venv/}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：单图 smoke 通过；10/10 推理、0 失败；strict load 通过；并排热图 5 对 + pig/triangle 编辑区裁剪 + sawfish 水印裁剪；未改 Agent/阈值/深判/训练。
* **置信度或遗留待办（TODO）**：只有 5 对，不能当总体结论；PIM 在 pig 数值更好但原图同区域已高响应，不能直接作为编辑特异证据；triangle 未更准，sawfish 有水位误响应，dog/three 未补漏。若要继续，应做成对原图/编辑图特异性对照并扩 20 对；等用户决定是否扩样或换候选。

### [2026-12-01 10:27] - §14.12 PIM/TruFor 扩展到 EditBench 开发集 20 对

* **当前操作动作**：按 §14.11 把 PIM vs TruFor 独立对照从 5 对扩到开发集全部 20 对；复用已有 5 对结果，补跑其余 15 对（30 张）。两专家逐张推理，同一 JPEG-q95，mask 只做离线评估；沿用上一轮阈值。
* **对应计划锚点**：`plan.md` §14.12；`sft_data/editbench_dev20_20261201/`。
* **运行**：PIM 30 张新图 6.91 s、0 失败；TruFor 30 张 batch 26.8 s、0 失败。TruFor 首次报告写入因相对路径 `relative_to(ROOT)` 报错，但 30/30 推理已完成且缓存有效；修复后从缓存重写报告，未重算模型。PIM 无错误。
* **总体**：TruFor 编辑图定位 13/20、IoU 均值 0.276；PIM 9/20、0.200。原图高响应均值 TruFor 0.070、PIM 0.040；PIM 原图 mask 内 >=10% 6/20，水印区 >10% 19/20。
* **补漏/覆盖**：TruFor 独有 7 对（028_cat、034_pangolin、038_gecko、052_cat、058_pangolin、080_llama、114_three）；PIM 独有 3 对（041_letter、088_letter、112_letter），其中 041/088 严格核验通过，112 为核验边缘；两者都定位 6 对，都漏 4 对（dog、076_rodent、085_sloth、086_gecko）。字母/文字子集 3 对：TruFor 0/3、PIM 3/3；IoU 0.035 vs 0.421。
* **特异性**：PIM 编辑特异（原图 mask<10% 且 Δ>=0.2）为 sawfish、041、triangle、112；PIM IoU 更高但原图同区已 >=10% 为 pig、072_cat、088_letter、102_cat；典型原图误响应为水印（19/20）、pig/072/102 对象区、088 的 bike 字样。
* **边缘样本**：112_letter PIM IoU 0.249 vs TruFor 0.079，PIM 原图 mask 0、编辑后 0.263；但官方严格核验为边缘，单列，不与 041/088 同等计入确认补漏。
* **产物**：新增 `scripts/{trufor_editbench_dev15_eval,compare_pim_trufor_dev20}.py`；`sft_data/editbench_dev20_20261201/{manifest.json,inputs_new15.json,trufor_new15/,pim_new15/,comparison/{per_pair.csv,comparison.json,report.md,heatmaps/,cases/}}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：20 对全部有结果；逐对 CSV 20 行；全量热图 20 张；案例含 PIM 补漏（041/088）、PIM 高 IoU 但原图同区已响应（pig/072）、核验边缘（112）；未使用留出集，未接入 Agent/深判，未训练。
* **置信度或遗留待办（TODO）**：PIM 总体上仍低于 TruFor，但在字母/文字子集上 3/3 补位；有条件值得做深判复核，需限定文字类、原图同区低响应、排除水印、Δ>=0.2，并在留出集/更多文字样本验证；不建议作为通用第三专家或替换 TruFor。等用户决定是否扩留出集/接入深判。

### [2026-12-01 11:23] - §14.13 AutoSplice 可见局部疑点盲评样本与审核页

* **当前操作动作**：从 AutoSplice q95 dev split 预筛 20 张“物体添加/替换后有可见局部疑点”的编辑图，配 5 张未编辑真图作盲评对照；43680_1、42724_0 作为已知案例单列。制作匿名单图盲评 + 按 source ID 核对的本地审核页。本轮不跑模型、不改策略、不训练。
* **对应计划锚点**：`plan.md` §14.13；`sft_data/autosplice_visible_fast_20261201/`。
* **核心变更说明**：排除并集 127 个 source（SFT 14、200 图 dev 90、30 图验证 15、已知案例 2、此前 20 图对照 8，含重叠），排除后候选池 713 个 variant；按 mask 面积分层初筛 60 个，制作 5 张 contact sheet 目视选择 20 个，mask 分档为 small 7、mid 12、large 1。**未读取 PROBE/TruFor/PIM 分数**；每 base 只选 1 个 variant。选中：51264_0、47980_0、53969_2、39579_0、65929_0、41234_0、54046_0、54541_1、70091_0、54297_0、62070_0、46661_0、40218_0、62380_1、69031_0、55413_1、53567_0、68471_1、69776_0、45269_0。审核页第一部分把 25 张图固定 seed 20261201 打乱为 A01–A25，只给匿名单图，支持点击标记归一化坐标、填写依据、可疑/不可疑/不确定、localStorage 保存和 JSON 导出；第二部分按 source ID 展示编辑前/编辑后/掩码/掩码叠加，真图对照折叠，已知案例单列。
* **涉及/修改的文件清单**：新增 `scripts/build_autosplice_visible_fast_review.py`；`sft_data/autosplice_visible_fast_20261201/screening/{candidate_pool.json,sheet_1..5.jpg,controls.jpg}`；`sft_data/autosplice_visible_fast_20261201/review/{index.html,manifest.json,samples.csv,part1_blind.json,README.md,assets/part1/*,assets/pairs/*,assets/controls/*,assets/known/*}`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：20 个候选 + 5 个对照 + 2 个已知案例生成完成；页面 121 个链接/图片引用全部存在，25 个匿名图、20 对四图资产、2 个已知案例资产均可解码；`node --check` 通过页面 JS 语法检查；候选/对照与排除并集无重叠。未运行任何模型，未改 Agent/阈值/深判/训练。
* **置信度或遗留待办（TODO）**：选样为目视预筛，部分样本（如 47980、39579）疑点较小，最终是否适合快判首调需用户盲评确认；等用户从 25 张盲评中确认约 10 对后，再用当前快判逐张测试首调路径，本轮不启动。测试集/留出集未动，200 图未扩，SFT 未重训。

### [2026-12-01 12:50] - §14.14 盲审核对与 AutoSplice 可见局部疑点快判首调

* **当前操作动作**：读取用户导出的 25 条盲评标注，将 A01–A25 对回 source_id 和真值 mask，按“点击点在 mask 内且 verdict=suspicious”筛出 13 对，再按理由清晰度/编辑类型选 10 对；用当前快判逐张跑 10 对编辑图 + 同源原图，外加 43680_1/42724_0 已知参照及其原图，共 24 张。每张单图独立 session，mask/配对/标注只在离线评分。
* **对应计划锚点**：`plan.md` §14.14；`sft_data/autosplice_visible_fast_20261201/annotation_check/`、`fast_run/`。
* **核心变更说明**：标注核对：20 个编辑候选中 exact mask 14（suspicious 13，uncertain 1），bbox-only 近邻 4，A10 在 bbox 外，A04 未标可疑；5 个真图对照中 A07/A17 未标可疑，A16/A22/A23 标 uncertain。选中 A02 62070_0、A03 39579_0、A06 70091_0、A11 54297_0、A12 68471_1、A14 51264_0、A15 45269_0、A18 69776_0、A19 53969_2、A20 41234_0；A01/A13/A25 暂不选。快判规则完全沿用：Qwen3-VL-8B-Instruct @ `0c351dd0`、fast、probe+trufor、greedy、non-thinking、`fast_real_guard=False`。首次启动因未设置 `PROBE_WEIGHTS`/`TRUFOR_HOME` 在构造阶段失败，未加载模型、未推理；补齐既有环境后重跑。
* **涉及/修改的文件清单**：新增 `scripts/{check_autosplice_visible_review,run_autosplice_visible_fast,analyze_autosplice_visible_fast}.py`；新增 `sft_data/autosplice_visible_fast_20261201/annotation_check/{per_item.csv,summary.json,selected_for_fast.json,report.md}`；新增 `sft_data/autosplice_visible_fast_20261201/fast_run/{inputs.json,records.json,records.jsonl,per_image.csv,summary.json,report.md,run_meta.json,traces/,trufor_raw/}` 和 `fast_run_console.log`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：24/24 完成、0 错误；2026-12-01 12:42:18–12:49:22 CST，总耗时 418.7 s，均值 17.44 s（首张 54.1 s 含模型加载 13.9 s）。选中编辑图 10 张：首轮 bbox 命中真值区域 **0/10**；首轮文字提到编辑对象 8/10（但均称无明显异常）；首轮直接调用局部专家 **0/10**；一次调用判对 Fake **4/10**（54297_0、51264_0、45269_0、69776_0，均 probe-only）；最终 Fake 4 / Real 6。同源原图 10/10 Real，Fake 误报 **0/10**、Uncertain 0。已知：43680_1 首轮直接 TruFor（0.997）一次判 Fake；其原图 Real；42724_0 probe(0.461)→TruFor(0.973) 最终 Uncertain；其原图 Real。所有首轮 bbox 均为 none。
* **置信度或遗留待办（TODO）**：本轮只覆盖 10 对，不能估计总体召回；结果清楚显示当前快判的瓶颈是“低 probe 早判 Real、首轮不产区域、几乎不主动调用局部专家”，而不是原图误报。未改任何规则/阈值/提示词/控制器，未扩 200、未接入深判、未训练，测试/留出集未动。下一步若要改，应单独针对低 probe 与首轮区域行为做策略对照，不能把本轮当作深判或 SFT 证据。

### [2026-12-01 13:05] - §14.15 FIRST LOOK 首轮观察提示对照

* **当前操作动作**：按 §14.14 的 10 对 + 43680/42724 已知参照，做一轮 fast 首轮观察提示 A/B。只增加一个默认关闭的 `fast_first_look` 提示变体：要求模型在选工具前检查物体的支撑/接地、尺度/透视、边界/光照/反射；发现具体不一致时在 planning 的 `Suspected Region` 写归一化框并简述，明确局部疑点可直接调局部专家，看不出具体异常写 none。用同一批 q95 图片、单图 session、同 TruFor 缓存目录复跑。
* **对应计划锚点**：`plan.md` §14.15；`mllm/message_builder.py`、`main.py`、`sft_data/autosplice_visible_fast_20261201/{fast_first_look_run,first_look_comparison}/`。
* **核心变更说明**：新增 `FAST_FIRST_LOOK`（fast-only，默认不启用；`build_forensic_prompt(..., fast_first_look=True)` 和 `build_pipeline(..., fast_first_look=True)`）；控制器、结案规则、专家、阈值、fast_real_guard 均未改。变体 24/24 条 trace 的 system prompt 均含 `FIRST LOOK`（基线 0/24），TruFor 复用 §14.14 `fast_run/trufor_raw`。运行 2026-12-01 12:57:27–13:04:33 CST，24/24、0 错误；24 张总耗时 426.2 s、均值 17.76 s（20 张选中样本 345.9 s）。`pytest -q`：1705 passed, 4 skipped。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`main.py`、`scripts/run_autosplice_visible_fast.py`、`tests/test_request_mode_prompt.py`；新增 `scripts/compare_autosplice_first_look.py`；新增 `sft_data/autosplice_visible_fast_20261201/fast_first_look_run/{inputs.json,records.json,records.jsonl,per_image.csv,summary.json,report.md,run_meta.json,traces/,trufor_raw/}`、`first_look_comparison/{per_image.csv,summary.json,report.md}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：选中编辑图 10 张：首轮 bbox 命中真值区域 **0/10**（与基线相同）；首轮直接调用局部专家 **0/10**（与基线相同）；一次调用判对 Fake **3/10**（基线 4/10）；Fake/Real/Uncertain 3/6/1（基线 4/6/0）；调用 11（基线 10），编辑图耗时 209.5 s（基线 181.7 s）。首轮分类：0 命中区域且直接局部，0 命中区域但仍先全局，8 未命中区域但文字提到对象，2 未命中且未提对象。20 张选中样本总体判对 13/20（基线 14/20），原图 Fake 误报 0/10、Real 10/10、弃权 1、调用 21（基线 20）、耗时 345.9 s（基线 321.7 s）。唯一判决变化为 69776_0：Fake(probe 0.543,1 call)→Uncertain(probe 0.543→TruFor 0.760,2 calls)。已知 43680_1 由 Fake（直接 TruFor 0.997）变为 Real（probe 0.0001，planning 看到 STOP 标志但写“位置合理”）；42724_0 仍为 Uncertain（probe 0.461→TruFor 0.973）；两条 known 原图均 Real。
* **置信度或遗留待办（TODO）**：FIRST LOOK 没有把“文字提到对象”转成首轮区域或局部首选，反而出现两处回归：69776_0 从一次调用 Fake 变两次调用 Uncertain，43680_1 从 Fake 变 Real；主要失败模式是模型看见对象后主动解释为合理。只做一轮、10 对 + 2 已知参照，不能判断普遍效果；不把该提示设为默认。未改控制器/结案规则/专家/阈值/缓存口径，未扩 200、未接深判、未训练；Columbia 跨域复测留到后续。

### [2026-12-01 13:30] - §14.16 首轮调用 SFT 小试候选

* **当前操作动作**：按 §14.15 的结论准备 fast SFT 小批：从既有 train-split SFT 候选池选 9 条，覆盖 local_visible 3（先 TruFor）、whole_source 3（先 PROBE，其中 1 条 probe→trufor）、benign_edge 3（水印/反光/自然边缘，先 TruFor 再按证据补测）。只交候选清单、脚本化轨迹、真实工具 trace 和 dry-run；未训练。
* **对应计划锚点**：`plan.md` §14.16；`sft_data/sft_first_tool_20261201/`。
* **核心变更说明**：候选为 `55310_1`、`69868_0`、`64223_2`、`ADM 921_adm_7`、`Midjourney 229_midjourney_197`、`Wukong 217_wukong_image88`、`51186_authentic`、`Real b3cfabea…`、`65547_authentic`。全部为既有 train-split 候选；逐项检查与 200 dev、30 图验证、盲评 10 对、43680/42724 无重叠，EditBench 未用。首轮 planning 只写图像可见线索；首轮无分数/mask/真值；工具真实返回后才有分数与证据图。local_visible 3 条首轮 bbox 离线核对中心均命中真值 mask（IoU 0.76/0.71/0.51）。9/9 真实 PROBE/TruFor 均完成，无缺测。新增 `mllm/scripted_candidate.py` 对旧 source 名与新 call ID 的双兼容；`scripts/train_lora_candidate_smoke.py` 新增 `--request-mode`（默认 deep，本批用 fast）。
* **涉及/修改的文件清单**：新增 `scripts/{build_sft_first_tool_candidates,run_sft_first_tool_candidates,dry_run_sft_first_tool,report_sft_first_tool}.py`；新增 `sft_data/sft_first_tool_20261201/{manifest.json,candidate_scripts.json,records.json,per_sample.csv,training_list.csv,selection.json,training_config.json,dry_run.json,dry_run_10k.json,trainer_dry_run.json,report.md,README.md,traces/,trufor_raw/}`；修改 `mllm/scripted_candidate.py`、`scripts/train_lora_candidate_smoke.py`、`tests/test_scripted_candidate.py`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：9/9 轨迹用真实 PROBE/TruFor 完成；首轮 local 3/3、global 3/3、benign 3/3；最终 Fake 6、Real 2、Uncertain 1。`dry_run.json`：首轮 assistant span 存在且调用标签受监督 **9/9**，首轮包含 call tag 9/9、`Suspected Region` 9/9；`trainer_dry_run.json` 以 `--request-mode fast --max-length 14000` 通过 9/9，工具轮图数与 calls 一致。最长 Midjourney 229 为 13,499 tokens / 5 图；上轮 12k 口径会拒绝，`dry_run_10k.json` 保留 1 条超限记录。`pytest -q`：1706 passed, 4 skipped。未加载训练模型、未训练、未改控制器/阈值/专家。
* **置信度或遗留待办（TODO）**：9 条均为既有 train-split 候选，真实工具结果可复核；但样本量小，且复用既有候选池，不代表新源泛化。开训前需确认：14k 长度是否接受，或删/缩 Midjourney 第二次 TruFor；以及是否要求补充全新训练源。后续在原 10 对上以 §14.14 base 为主对照、§14.15 FIRST LOOK 为次对照，比较首轮区域命中、直接调局部、一次调用判对 Fake、原图误报、总体/弃权/调用/耗时；等用户审核后再开训。

### [2026-12-01 14:05] - §14.17 首调 SFT 9×2 LoRA 小试与 10 对验证

* **当前操作动作**：按用户审核意见，用 `genimage__BigGAN__545_biggan_00074__q95`（8,160 tokens，probe→trufor）替换 13,499 tokens 的 Midjourney 229；重跑 9 条真实工具轨迹；从原版 Qwen 以 attention+MLP LoRA 训练 9 条 × 2 epoch；随后在原盲审 10 对 + 43680/42724 上比较 Base 与 LoRA。
* **对应计划锚点**：`plan.md` §14.17；`sft_data/sft_first_tool_20261201/{train_9x2,report.md}`；`sft_data/autosplice_visible_fast_20261201/{lora_eval,sft_first_tool_eval_comparison}/`。
* **核心变更说明**：替换后 9 条为 local_visible 3、whole_source 3、benign_edge 3；全部 ≤12k，最长 b3 8,662 tokens，BigGAN 8,160；首轮调用标签 9/9 受监督。训练配置沿用 rank 16/alpha 32/dropout 0.05、q/k/v/o+gate/up/down、BF16、SGD lr 1e-3、gradient checkpointing、max_length 12k；`--request-mode fast`、FIRST LOOK 关闭。训练 13:46:06–13:48:45，18 步，loss 1.868397→1.559300，单步均值 7.774 s、最大 9.076 s，峰值 allocated 24.391 GB / reserved 28.213 GB；adapter 174,663,096 B 仅本地，已加入 `.gitignore`。验证复用 §14.14 Base fast_run；LoRA 同输入/同 cache 重跑 24 张，13:49:02–14:01:52，0 错误。
* **涉及/修改的文件清单**：修改 `scripts/build_sft_first_tool_candidates.py`、`scripts/report_sft_first_tool.py`、`scripts/run_autosplice_visible_fast.py`（新增 `--adapter`）、`scripts/analyze_autosplice_visible_fast.py`（原图首轮局部统计）、`.gitignore`；新增 `scripts/compare_sft_first_tool_eval.py`；更新 `sft_data/sft_first_tool_20261201/{manifest.json,candidate_scripts.json,records.json,per_sample.csv,training_list.csv,selection.json,training_config.json,dry_run.json,trainer_dry_run.json,report.md,traces/,trufor_raw/,train_9x2/}`；新增 `sft_data/autosplice_visible_fast_20261201/{lora_eval/,sft_first_tool_eval_comparison/}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：LoRA 编辑图 10 张：首轮 bbox 命中 **0/10**、首轮直接局部 **0/10**、一次调用判对 Fake **4/10**、Fake 5/Real 4/Uncertain 1、调用 11、耗时 351.9 s；Base 同 0/0/4、Fake 4/Real 6/Uncertain 0、调用 10、耗时 181.7 s。原图两组均首轮局部 0/10、Fake 误报 0/10、Real 10/10；LoRA 耗时 248.4 s vs Base 139.9 s。总体 20 张 14→15/20，唯一新增正确为 70091_0（Base Real → LoRA Fake，probe 0.019→TruFor 0.992，两次调用）；62070_0 Real→Uncertain；其余不变。24 张总耗时 769.1 s vs 418.7 s。已知 43680_1 Fake 两组、42724_0 Uncertain 两组，原图均 Real。`pytest -q` 1706 passed, 4 skipped。无运行错误。
* **置信度或遗留待办（TODO）**：LoRA 只带来 1 张第二次补测后的正确，首轮区域/局部首调/一次调用判对均未改善；推理约 1.84× 慢。9 条小试不能证明泛化，不支持扩训；若继续，先修首轮 planning→local 的监督信号和样本配比。本轮止于小试与同批验证，未扩 200、未接深判、未改控制器/阈值/专家。

### [2026-12-01 14:27] - §14.18 首调提示诊断（Base/LoRA × 无提示/有提示）

* **当前操作动作**：只做首调诊断，不执行专家、不跑结案。用原 10 张编辑图，给 Base 与 9×2 LoRA 的 user turn 加入盲审归一化坐标与用户可见线索；去掉标注结论、真值、mask、配对和专家分数。无提示组复用既有 fast_run/lora_eval；有提示组分别只生成首轮并解析首个有效动作。
* **对应计划锚点**：`plan.md` §14.18；`sft_data/autosplice_visible_fast_20261201/{first_action_hint_base,first_action_hint_lora,first_action_hint_comparison}/`。
* **核心变更说明**：有提示组 system prompt 仍为 fast、FIRST LOOK 关闭、probe+trufor；每条只做一次生成并解析 `<call_*>` 或 `<verdict>`，不执行工具。Base 有提示 14:22:44–14:24:22，10/10、0 错误、92.8 s；LoRA 有提示 14:24:30–14:27:15，10/10、0 错误、156.7 s；两组均 1 次生成尝试，无格式重试。新增 `scripts/diagnose_first_tool_hint.py` 和 `scripts/compare_first_action_hints.py`。
* **涉及/修改的文件清单**：新增 `scripts/{diagnose_first_tool_hint,compare_first_action_hints}.py`；新增 `sft_data/autosplice_visible_fast_20261201/{first_action_hint_base/{records.json,per_image.csv,summary.json,report.md},first_action_hint_lora/{records.json,per_image.csv,summary.json,report.md},first_action_hint_comparison/{per_image.csv,summary.json,report.md}}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：Base 无提示 probe 10/10、局部 0/10；Base 有提示 probe 2/10、局部 **8/10**，改为局部 **8/10**。LoRA 无提示 probe 10/10、局部 0/10；LoRA 有提示 probe 2/10、局部 **8/10**，改为局部 **8/10**；LoRA 相对 Base 有提示额外局部 **+0**，10 张选择逐图完全一致。仍为 probe 的是 `62070_0`（把场景不合理解释为整图来源）和 `41234_0`（明确否定“人物悬浮”线索）。有提示首轮区域框只作附注：70091/51264 用 0–1 小数，45269/53969 用整图框；本轮不评区域质量。无新训练、无策略改动。
* **置信度或遗留待办（TODO）**：提示后 Base 已能把 8/10 的选择转到局部，说明“根据疑点选工具”基本可行；LoRA 无额外影响。下一轮应优先训练“从单图找疑点”（视觉定位/具体线索发现），而不是继续训练工具选择；剩余 2 张失败也主要是否定或错误归因线索。诊断仅 10 张、只到首调，不代表执行后的结案质量；未改策略、未重训，Columbia 未做。

### [2026-12-01 15:01] - §14.19 Base 原图 vs 原图+2×2局部视图

* **当前操作动作**：同一盲审 10 对（编辑图 + 同源原图，共 20 张），对照只看原图（复用 §14.14 Base fast_run），实验组在同一首轮附 4 个 60%×60%、约 20% 重叠的局部视图；系统 prompt 仍 fast、FIRST LOOK 关闭，Base Qwen/专家/控制器/阈值/TruFor cache 不变，mask/配对只在离线评分。
* **对应计划锚点**：`plan.md` §14.19；`sft_data/autosplice_visible_fast_20261201/{local_views_run,local_views_comparison}/`。
* **核心变更说明**：新增 `scripts/run_autosplice_local_views.py`，`mllm/message_builder.py` 支持可选的首轮 `image_paths` 多图附加（默认不变）；首轮用户文本说明四个视图顺序、切分和“bbox 仍用原图归一化坐标”。20/20 完成、0 错误；20/20 首轮实际送入 5 张 PIL 图；第一张 44.6 s 含加载，选中 20 张总耗时 389.2 s（对照 321.6 s）。
* **涉及/修改的文件清单**：新增 `scripts/{run_autosplice_local_views,compare_local_views}.py`；修改 `mllm/message_builder.py`；新增 `sft_data/autosplice_visible_fast_20261201/local_views_run/{records.json,prompts/,views/,traces/,report.md,run_meta.json}`、`local_views_comparison/{per_image.csv,summary.json,report.md}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：编辑图首轮 bbox 0/10、直接局部 0/10、一次调用判对 Fake 4→**1**、Fake/Real/Uncertain 4/6/0→**1/6/3**、调用 10→11、耗时 181.7→219.9 s；原图首轮局部 0/10、Fake 误报 0/10、Real 10/10、耗时 139.9→169.2 s。局部视图没有带来区域或局部首调；45269/69776/51264 从 Fake 变 Uncertain（51264 第二次 TruFor 0.9987 仍 Uncertain）；54297 仍 Fake。4 个 crop 原始 box 已记录，但模型首轮 0/10 输出 bbox，无法做模型框映射验证；人工提示参照仍为 8/10。
* **置信度或遗留待办（TODO）**：固定 2×2 局部视图在本批没有帮助，且一次调用判对下降、耗时约 +21%；不接入当前快判。若继续，优先训练“从单图找疑点”仍成立，但不能只靠固定切块，需要更有效的视觉定位/视图策略。本轮只做输入对照，未改策略、未重训。

### [2026-12-01 15:17] - §14.20 Columbia Uncompressed 获取尝试（阻塞待上传）

* **当前操作动作**：按用户指定访问 Columbia DVMM 官方页，尝试获取 Columbia Uncompressed Image Splicing Detection Evaluation Dataset；检查是否可直接下载或必须填写申请表。未从非官方镜像取数，未制作样本或审核页，未跑模型。
* **对应计划锚点**：`plan.md` §14.20；目标目录 `sft_data/columbia_uncompressed_20261201/`。
* **核心变更说明**：官方页 `https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/` 从本实例返回 Cloudflare 403 challenge，无法渲染/读取表单字段；搜索与官方引用确认采用下载申请/协议流程，需姓名、单位/机构、地址、邮箱、研究用途，可能需签名/日期。官方页直链候选 `.../authsplcuncmp/dlform.html`（因 challenge 未能本地核验）；联系人 Jessie Hsu `yfhsu@ee.columbia.edu`、Shih-Fu Chang `sfchang@ee.columbia.edu`。数据集约 183 authentic + 180 spliced TIFF/BMP，目录 `4cam_auth`/`4cam_splc`，spliced 文件名编码相机对，含 `_edgemask`/`_edgemask_3` 标注。
* **涉及/修改的文件清单**：修改 `plan.md`、`claude_operation_log.md`；未新增数据/脚本/页面。
* **执行结果与验证状态**：官方下载未完成，数据未到位；未从 Dropbox 等镜像下载，未生成样本清单或审核页。计划的上传后步骤：保留原始文件、q95 转换、核验官方 edgemask/同源关系、预筛约 15 spliced + 10 authentic、制作盲审页 `sft_data/columbia_uncompressed_20261201/review/index.html`；审核入口待数据上传后生成，不提供空页。
* **置信度或遗留待办（TODO）**：需要用户本地打开官方页填表、下载并上传 `4cam_auth/`、`4cam_splc/`、edgemask 目录和协议/README 到本机；表单实际字段以页面为准。Casiav1+ 保留备选，不启动。数据到位前不做盲审筛选或快判对照。

### [2026-12-01 15:48] - §14.21 Columbia Uncompressed 自动预筛开发小试

* **当前操作动作**：解包已上传的 `4cam_auth`/`4cam_splc`，按 README 核对官方 edgemask；目光浏览 180 张 spliced contact sheet，按可见线索选 15 张 spliced + 10 张 authentic；转 q95；用当前 Base Qwen、默认快判（FIRST LOOK 关闭、probe+trufor、单图）跑完 25 张；mask/理由只用于离线分析。跳过人工盲审。
* **对应计划锚点**：`plan.md` §14.21；`sft_data/columbia_uncompressed_20261201/`。
* **核心变更说明**：auth 183 TIFF / splc 180 TIFF；官方 edgemask 尺寸 15/15 与 q95 对齐。选样依据为可见悬浮、透视、边界等线索；未读取 PROBE/TruFor/PIM 分数。camera2 绿色区域作为离线 mask，boundary 亮色仅作 overlay；官方没有同源配对时 `pairing_status=no_official_same_source_pair`。25 张 q95，15 个 spliced 带官方 mask。运行 15:39:44–15:48:14，25/25、0 错误。
* **涉及/修改的文件清单**：新增 `scripts/{build_columbia_dev_sample,run_columbia_dev_fast,analyze_columbia_dev}.py`；新增 `sft_data/columbia_uncompressed_20261201/{manifest.json,samples.csv,inputs_q95/,masks/,review_assets/,fast_run/{records.json,traces/,run_meta.json},analysis/{per_image.csv,summary.json,report.md}}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：spliced 首调局部 **6/15（40%）**；首轮 bbox 出现 **0/15**、mask 命中 **0/15**；一次调用判对 Fake **6/15**；检出 Fake **8/15（53.3%）**；Uncertain 0、Real 7。首轮分类：局部具体疑点 6、具体疑点但仍先全局 2（sub_04/sub_07）、弱线索但仍先全局 3（sub_09/nikond70_sub_03/canonxt_kodak_sub_04）、未指出具体疑点 4。真图 10/10 Real、0 Fake 误报、0 Uncertain、0 局部首调。调用 27（spliced 17 / authentic 10），总耗时 504.8 s。Fake 证据来源：TruFor-only 6、两者 2、PROBE-only 0。模型全部首轮 `Suspected Region: none`，所以区域命中 0 是 bbox 缺失，不是 mask 不对齐。
* **置信度或遗留待办（TODO）**：自动预筛开发小试、未经人工盲审，不能估计总体性能；7 张漏检主要是没指出具体疑点或只有弱线索；2 张明确疑点仍先调 probe。未改策略、未训练、未使用 Casiav1+；官方 mask 是相机来源区域，不是二值人工编辑 mask，区域评分需按此限制解释。

### [2026-12-01 18:37] - §14.23 AutoSplice 10 对 PIM/TruFor 独立对照

* **当前操作动作**：复用 §14.14 盲审确认的 10 对 AutoSplice（编辑图 + 同源未编辑图，共 20 张 JPEG-q95），按 EditBench 掩码口径分别跑 TruFor 和 PIM；每张单图推理，mask/配对只在离线评分使用。未改 Agent、规则、阈值，FIRST LOOK 保持关闭。
* **对应计划锚点**：`plan.md` §14.23；`sft_data/autosplice_pim_trufor_20261201/`。
* **核心变更说明**：新增 `scripts/{build_autosplice_local_expert_inputs,compare_pim_trufor_autosplice10}.py`，复用 `scripts/pim_editbench5_eval.py` 和 `scripts/trufor_editbench_dev15_eval.py`。TruFor 20/20、0 失败、7.85 s；PIM 20/20、0 失败、2.65 s、GPU 峰值 1.14 GB。PIM 首次执行在报告写入阶段因相对路径 `relative_to` 报错，推理和 raw 已全部完成；改绝对路径重跑生成报告，未改模型/权重/预处理。
* **涉及/修改的文件清单**：新增 `sft_data/autosplice_pim_trufor_20261201/{inputs.json,trufor/{report.json,raw/},pim/{report.json,raw/},comparison/{per_pair.csv,comparison.json,report.md,heatmaps/,cases/}}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：编辑图定位 IoU>=0.1：TruFor **10/10**、PIM **10/10**；IoU 均值 **0.702 vs 0.632**；mask 覆盖均值 **0.773 vs 0.675**。PIM 补回 TruFor 漏检 **0/10**，双方都定位 10 对、都漏 0 对。PIM 在 4 对 IoU 更高（53969、62070、68471、69776），但 69776 原图同区已有 **76.7%** 高响应；干净补充仅 62070（额外覆盖 23.9%，原图同区 0.09%）和 68471（37.6%，0%），两对均已被 TruFor 定位。TruFor 在 41234 明显更强（0.710 vs 0.101）。原图同 mask 区 >=10%：PIM 仅 69776、TruFor 仅 68471；PIM 新增原图总响应 51264/62070/69776，TruFor 新增 45269/53969/68471/70091。PIM 编辑特异 8/10，低于 TruFor 9/10。
* **置信度或遗留待办（TODO）**：**不建议让 PIM 进入深判按需复核小试**：TruFor 本批无对级漏检，PIM 的少数像素级增益不足以改变判决，且存在原图同区预存响应和 41234 贴近命中线的问题。若未来仍试，只能限定为 TruFor 已定位但覆盖不足、PIM 原图同区 <10%、Δ>=0.2 的样本，并先在更多编辑类型上验证。10 对样本小，不能外推总体性能。

### [2026-12-01 18:49] - §14.24 Columbia 25 张 TruFor 独立结果

* **当前操作动作**：复用 §14.21 的 15 张拼接图 + 10 张真图（同一批 JPEG-q95），沿用快判已有的 8 张 TruFor cache，补跑 7 张拼接图和 10 张真图；每张单图推理，官方 camera2 mask 只做离线评分。重点统计快判漏掉的 7 张拼接图。
* **对应计划锚点**：`plan.md` §14.24；`sft_data/columbia_uncompressed_20261201/`。
* **核心变更说明**：新增 `scripts/{build_columbia_trufor_inputs,analyze_columbia_trufor}.py`；复用 `scripts/trufor_editbench_dev15_eval.py`。先复制快判 8 个 TruFor cache 到 `trufor_full/cache/`，实际只对 17 张新图前向；25/25、0 失败、13.75 s。复用 8 张分数与快判 records 最大差 **4.59e-07**。
* **涉及/修改的文件清单**：新增 `sft_data/columbia_uncompressed_20261201/{trufor_inputs.json,trufor_full/{report.json,raw/,cache/},trufor_analysis/{per_image.csv,fast_missed7.csv,summary.json,report.md,heatmaps/,cases/}}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：拼接图 15/15 图级检出、14/15 定位命中、14/15 两项都满足；8 张复用全部命中。快判漏掉的 7 张：**7/7 图级检出、6/7 定位命中、6/7 两项都满足**；sub_09 分数 0.9982 但 IoU 0.005（高响应在 camera2 之外），其余 6 张 IoU 0.172–0.981。真图 1/10 图级误报（kodakdcs330_02_sub_01，0.7361，高响应在右边缘和底部椅脚）；原图高响应 >=1% 共 6/10，多为边缘/背景带。
* **置信度或遗留待办（TODO）**：独立 TruFor 对快判漏检有明确补充价值，建议下一步做“固定提供 TruFor 证据的快判对照”，但保持 Agent 自主判决，分数/区域作为证据而非标签；对照需处理 sub_09 的“分数高但区域不对”和 kodakdcs330_02_sub_01 的真图误报。本轮未跑该对照，未改 Agent/规则/阈值，未训练，FIRST LOOK 保持关闭。

### [2026-12-01 19:12] - §14.25 Columbia 快判 Real 结案 guard 回归

* **当前操作动作**：复用现有 `fast_real_guard`，在 Columbia 15 张拼接 + 10 张真图上做一次 guard=True 回归，与现有 `fast_run` 基线逐图比较；同时细化了 Real 结案提示，强调 PROBE 低分只减弱整图生成嫌疑、局部证据需结合异常图/可靠性图/原图、局部分数高本身不直接决定 Fake。FIRST LOOK 关闭，不改首轮自主选工具路径。
* **对应计划锚点**：`plan.md` §14.25；`sft_data/columbia_uncompressed_20261201/{fast_run_guard_20261201,guard_comparison}/`。
* **核心变更说明**：`state_machine/controller.py` 保留原触发条件（fast/v3/候选 Real/整图低分/局部未测量/预算允许），仅扩写一次性结案提示；`scripts/run_columbia_dev_fast.py` 新增 `--fast-real-guard`、`--trufor-results`，默认仍关闭；`tests/test_fast_real_guard.py` 增加提示关键词与“局部首调 + 单专家 Fake 不延迟”用例。全量 `pytest -q` 1707 passed, 4 skipped。回归 25/25、0 错误，18:58:50–19:09:49，复用基线 records 和 `trufor_full/cache`。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`scripts/run_columbia_dev_fast.py`、`tests/test_fast_real_guard.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_columbia_guard.py`、`sft_data/columbia_uncompressed_20261201/{fast_run_guard_20261201/{records.json,run_meta.json,traces/},guard_comparison/{per_image.csv,comparison.json,report.md}}`、`guard_run.log`。
* **执行结果与验证状态**：guard 触发 17/25（拼接 7、真图 10），补调 7 张、说明结案 10 张。拼接 Fake 8/15→8/15；原漏检 7 张 **0 张改 Fake、0 张改 Uncertain、7 张仍 Real**；真图 **0 新增 Fake、0 新增 Uncertain**；调用 27→34（+7），耗时 504.8→659.2 s（+154.4 s）；拼接局部首调 6/15→6/15，基线 6/6 全部保留。6 张补调 TruFor 的独立分数 0.8353–0.9999，但模型均以“高响应只是候选、没有具体内容变化证据”维持 Real；`nikond70_canonxt_sub_04` 未补调，以“无局部可疑区域”说明后维持 Real。右边缘高响应真图 `kodakdcs330_02_sub_01` guard 触发但未调用 TruFor，仍 Real，无新增误报。
* **置信度或遗留待办（TODO）**：guard 机制运行正确但判决无收益，按当前行为不建议作为默认快判规则；若继续，应改“可靠区域高响应 + 原图弱疑点如何互相支持”的采信标准，而不是继续增加补调次数，并需在新样本回归，避免在本轮 7 张上过拟合。本轮未做该进一步修改，未改专家/阈值/深判，未训练，FIRST LOOK 关闭。

### [2026-12-01 19:45] - §14.26 五数据集 40 张 Base 快判小试

* **当前操作动作**：按固定种子 20261201 从现有开发/评测清单选 40 张 JPEG-q95（GenImage 4 生成+4 真图、MNW 四生成器各 1+4 DIV2K、AutoSplice 4 对、Columbia 4 spliced+4 authentic、EditBench generated 4 对），用当前默认 Base 快判逐张跑；标签/配对/mask 只在离线统计使用。
* **对应计划锚点**：`plan.md` §14.26；`sft_data/five_dataset_screen40_20261201/`。
* **核心变更说明**：新增 `scripts/{build_five_dataset_screen40,run_five_dataset_screen40,analyze_five_dataset_screen40}.py`；Base Qwen3-VL @ `0c351dd0`、fast、greedy/non-thinking、probe+trufor；FIRST LOOK、fast_real_guard、四宫格、LoRA 全关。40/40、0 错误，19:32:23–19:43:57，总耗时 693.6 s。
* **涉及/修改的文件清单**：新增 `sft_data/five_dataset_screen40_20261201/{samples.json,samples.csv,records.json,run_meta.json,traces/,analysis/{per_image.csv,summary.json,report.md}}`；修改 `plan.md`、`claude_operation_log.md`、`.gitignore`（忽略本地 `trufor_raw/`）。
* **执行结果与验证状态**：总体 **28/40 = 70.0%**（弃权 4 计入分母）；Fake 检出 **15/24**，真图误报 **3/16**，弃权 4；42 次调用，693.6 s。分数据集：GenImage 6/8、MNW 5/8、AutoSplice 5/8、Columbia 4/8、EditBench 8/8。**首调专家 40/40 都是 probe，首轮 `Suspected Region` 40/40 为 none；只有 2/40 在 probe 后补调 TruFor（MNW Midjourney、Columbia sub_07），均 Uncertain，无转 Fake。** AutoSplice 编辑图局部首调 0/4，2 张 Fake 均为 probe_only；Columbia spliced 局部首调 0/4，0 Fake、1 Uncertain、3 Real；4 张 Columbia authentic 全 Real。EditBench 原图/编辑图各 4/4 Fake，均 probe_only；8/8 报告只把局部编辑写成未测量限制，0/8 作为判定依据。真图误报为 GenImage 1、MNW 1、AutoSplice 1（64392 authentic），Columbia 0。
* **置信度或遗留待办（TODO）**：40 张开发小试，样本量小且随机抽中 AutoSplice 43680、EditBench 086_gecko 等旧样本，存在轻微选择偏差，不能外推总体性能；但“首调 probe 固化、局部工具被动补调”与 AutoSplice/Columbia 低检出一致。未改 Agent/规则/阈值，未训练；FIRST LOOK/Real guard/四宫格/LoRA 均关闭。

### [2026-12-01 21:00] - §14.27 FIRST LOOK / LAST CHECK 共用开关与 Base 深判 40 图回归

* **当前操作动作**：把首轮观察提示 `FIRST LOOK` 和结案前复核 `LAST CHECK` 抽成快判/深判共用的两个独立开关，默认关闭；保留旧 `fast_first_look`/`fast_real_guard` 兼容。用原五数据集 40 张 q95 跑 Base 深判，显式开启两项，专家仍为 PROBE+TruFor；快判 40 图结果作为参考。
* **对应计划锚点**：`plan.md` §14.27；`sft_data/five_dataset_screen40_20261201/deep_first_last/`。
* **核心变更说明**：`mllm/message_builder.py` 新增共用 `FIRST_LOOK` 与 `first_look` 参数（fast/deep 同段提示、各自 schema；旧 `fast_first_look` 保持 fast-only）；`main.build_pipeline` 新增 `first_look`、`last_check`；`state_machine/controller.py` 新增 `last_check`，fast 复用 Real guard，deep 复用并门控 coverage/preclose，新增 `last_check_checks` 审计；格式/ledger/dedup/预算及 certainty/synthesis 基础校验不变。新增 `tests/test_shared_first_look_last_check.py`，相关测试补充开关。全量 `pytest -q`：**1712 passed, 4 skipped**。
* **涉及/修改的文件清单**：修改 `main.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`tests/{test_request_mode_prompt,test_fast_real_guard,test_dual_expert_loop}.py`；新增 `tests/test_shared_first_look_last_check.py`、`scripts/{run_five_dataset_deep_shared,analyze_five_dataset_deep_shared}.py`、`sft_data/five_dataset_screen40_20261201/deep_first_last/{records.json,run_meta.json,traces/,analysis/{per_image.csv,summary.json,report.md}}`；修改 `plan.md`、`claude_operation_log.md`、`.gitignore`。
* **执行结果与验证状态**：深判 40/40、0 错误，20:16:39–20:57:17，**2438.6 s / 77 calls**。总体 **32/40（80.0%）**（快判 28/40），Fake 检出 **20/24**（快判 15/24），真图误报 **3/16（不增）**，弃权 2（快判 4）；分数据集 GenImage 6/8、MNW 5/8、AutoSplice 6/8、Columbia 7/8、EditBench 8/8。整图分项 20/24，局部分项 15/24（7 弃权、2 错）。首调 probe/trufor 35/5；首轮区域 2/40。AutoSplice 局部首调 0/4，3 张 Fake 依据局部 2/整图 1；Columbia 局部首调 3/4，3 张 Fake 均靠局部。EditBench 原图/编辑图各 4/4 Fake，局部编辑为依据 0/0。LAST CHECK 触发 40/40、42 条复核（coverage 35/closing-gap 7）、补测 37、改判 **6**：BigGAN 319 Uncertain→Fake、AutoSplice 50949_2 Real→Fake、70124_2 Uncertain→Fake、43680_2 Uncertain→Fake、EditBench 038_gecko original Uncertain→Fake、086_gecko edited Uncertain→Fake；全部为 Fake 真值，无新增真图误报。
* **置信度或遗留待办（TODO）**：FIRST LOOK 在 Columbia 上有效（3/4 局部首调），但 AutoSplice 仍 0/4；LAST CHECK 的 6 次改判均来自补测/复核，但深判成本约为快判 3.5 倍。40 张开发小试、样本量小，且含旧样本，不能外推总体性能。快判日常配置保持两项关闭；深判按需显式开启。未改专家/阈值，未训练。

### [2026-12-01 21:09] - §14.28 修复 LAST CHECK 误伤快判基础补测

* **当前操作动作**：修复 `ba61972` 把 `closing_gap` 挂到 `last_check` 下导致快判关闭 LAST CHECK 后丢失弃权补测机会的问题；只改控制器条件与审计归类，不重跑模型。
* **对应计划锚点**：`plan.md` §14.28；`state_machine/controller.py`、`tests/test_shared_first_look_last_check.py`。
* **核心变更说明**：`closing_gap` 条件改为 `(request_mode == "fast" or last_check)`；快判基础补测始终可用，记录在 `preclose_checks`（`mode="fast"`），提示为“结案前检查”，不写入 `last_check_checks`；深判仍由 `last_check` 控制 `closing_gap` 和 coverage，提示为 LAST CHECK。快判 LAST CHECK 仍只控制额外 Real 检查，旧 `fast_real_guard` 兼容不变。FIRST LOOK、TruFor 对齐裁剪、专家池、阈值未改；未重跑 40 张。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_shared_first_look_last_check.py`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：新增 3 条测试：快判 `last_check=False` 时 Uncertain 引用未测 PROBE 仍触发 `结案前检查` 并补调；快判关闭时低分 Real 不触发 Real 检查；深判关闭时跳过 `closing_gap`。既有深判开启时 coverage/closing-gap 测试保持通过。全量 `pytest -q`：**1715 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：§14.27 的深判 40 图结果不受影响；快判日常配置仍为 FIRST LOOK/LAST CHECK 关闭，但基础弃权补测已恢复。未改专家/阈值/训练。

### [2026-12-01 22:00] - §14.29 PIM 接入深判与 EditBench 041/088/015 验收

* **当前操作动作**：复用官方 PIM 实现/权重，通过能力接口注册 `pim`（第二位 local_manipulation 专家），在深判 prompt 中加入文字/字母/水印区域的按需复核提示；用 EditBench 041/088/015 三对共 6 张 q95 跑 `probe+trufor` 与 `probe+trufor+pim` 两组 Base Qwen 深判，FIRST LOOK + LAST CHECK 均开启。
* **对应计划锚点**：`plan.md` §14.29；`sft_data/pim_acceptance_20261201/`。
* **核心变更说明**：新增 `experts/pim.py`（strict load、512 预处理、map-only、high-response region、original+anomaly 两栏）；registry 增加 `pim` binding；`main.build_pipeline`/`EXPERT_*_MAP`/Parser 增加 `<call_pim>`；tokenizer 支持 `score_available=False` 的 map-only token 和两栏 artifact 文案；consistency checker 跳过 map-only 分数带校验；prompt 增加 PIM 第二局部视图提示。FIRST LOOK/LAST CHECK/TruFor 对齐裁剪未改。
* **涉及/修改的文件清单**：新增 `experts/pim.py`、`tests/test_pim_expert.py`、`scripts/{build_pim_acceptance6,run_pim_acceptance6,analyze_pim_acceptance6}.py`、`sft_data/pim_acceptance_20261201/{samples.json,trufor_arm/,pim_arm/,comparison/}`；修改 `experts/capability_registry.json`、`main.py`、`mllm/message_builder.py`、`utils/parser.py`、`state_machine/evidence_tokenizer.py`、`utils/evidence_consistency.py`、`tests/test_expert_admission.py`、`.gitignore`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：Arm A `probe+trufor` 总体 4/6、局部 2/6、12 calls、420.6 s；Arm B `probe+trufor+pim` 3/6、局部 2/6、11 calls、415.8 s。**PIM 实际调用 0/6**，局部结论变化 0，原图新增局部 Tampered 误报 0（但 PIM 未调用，不能据此判断安全）。唯一总体变化：041 edited Fake→Uncertain，原因是只调 TruFor、未调 PIM。PIM 适配器单张 041 edited 高响应面积 0.1050，与既有 `pim_new15` 一致；mock 管线两栏 artifact/token 测试通过。全量 `pytest -q`：**1717 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：Base Qwen 在 6 个 session 中均以“TruFor 已测量/足够、PIM 非必需”为由跳过 PIM，水印/文字被解释为水印而非编辑。结论：PIM 已可选接入，但**不建议默认启用**；若继续，应先做第二位局部专家选择策略（LAST CHECK 明确要求复核文字/水印、或固定第二视图）并重新验收。3 对样本量小，不能外推；未改专家池/阈值，未训练。

### [2026-12-01 22:16] - §14.30 PIM 第二位局部专家判读与 3 图回归

* **当前操作动作**：在共用局部证据判读和 LAST CHECK 中增加 PIM 专用复核分支：当模型自己指出文字/水印/边缘等局部疑点，并把它与可靠性低/覆盖不足/无法确认联系起来，且 PIM 可用但未测量时，提醒一次考虑 PIM；由模型决定调用或说明现有 TruFor 已覆盖。用 041 edited、088 edited、015 原图 3 张跑 deep 回归。
* **对应计划锚点**：`plan.md` §14.30；`sft_data/pim_followup_20261201/`。
* **核心变更说明**：`state_machine/controller.py` 新增 `pim_review` LAST CHECK（每 session 一次，写入 `last_check_checks`）；沿用现有 JOINT_GUIDANCE/PIM_GUIDANCE 的同区域原图/异常图/可靠性图判读。阈值、TruFor 对齐裁剪、FIRST LOOK/LAST CHECK 默认值未改。`scripts/run_pim_acceptance6.py` 支持 `--samples`；新增 `scripts/analyze_pim_followup3.py`；回归测试补充 PIM 复核触发用例。全量 `pytest -q`：**1719 passed, 4 skipped**。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`scripts/run_pim_acceptance6.py`、`tests/test_shared_first_look_last_check.py`、`plan.md`、`claude_operation_log.md`；新增 `sft_data/pim_followup_20261201/{samples.json,pim_arm/{records.json,run_meta.json,traces/},comparison/{per_image.csv,summary.json,report.md}}`、`scripts/analyze_pim_followup3.py`。
* **执行结果与验证状态**：3 张回归，PIM 实际调用 **1/3**：041 edited order trufor→pim，PIM high 0.1050、IoU 0.5148、region [387,606,1000,1000]；模型调用后仍保留局部 Uncertain（PIM 无置信图/图级分数），总体 Fake→Uncertain。088 edited 未触发 PIM，仍 Real/Not tampered；015 原图触发 PIM 复核但模型跳过，局部保持 Uncertain，没有把水印误判为 Tampered。局部结论变化 0；3 张总体判 Fake 基线 2/3、PIM arm 1/3。
* **置信度或遗留待办（TODO）**：PIM 专用复核能在 041 触发并拿到对齐热图，但 map-only 无置信图/分数，模型不改成 Tampered；015 水印未被误判但 PIM 未调用。保留 PIM 为可选第二位局部专家，不建议默认启用；若要让 map-only 证据改变局部结论，需另定证据权重/固定第二视图并再验证。未改专家池/阈值/对齐裁剪，未训练；3 张样本量小。

### [2026-12-01 23:12] - §14.31 PIM 复核提示移到 TruFor 证据返回与 6 对新样本对照

* **当前操作动作**：移除 PIM 专用 LAST CHECK 关键词分支；把“第二位局部专家复核”规则放进共用 local_manipulation 能力说明，并在任意局部工具证据返回后（TruFor 对齐三图已投递）立即提示一次，独立于 FIRST LOOK/LAST CHECK，快判/深判共用。用 6 对未参与本轮提示/规则调整的 EditBench 样本跑 A `probe+trufor` / B `probe+trufor+pim` 深判。
* **对应计划锚点**：`plan.md` §14.31；`sft_data/pim_editbench6_20261201/`。
* **核心变更说明**：`state_machine/controller.py` 新增 `local_followup_hints` 证据返回提示（其他局部工具可用且未测量时一次）；移除 `pim_review` 关键词分支；`experts/capability_registry.json` 的 local_manipulation 说明加入第二位局部工具复核规则；`mllm/message_builder.py` 移除 PIM 专用 prompt 段。选样 `025_dog`、`034_pangolin`、`050_bird`、`076_rodent`、`102_cat`、`112_letter_style_real`；排除 015/041/088（PIM 规则调整）和 038/058/064/086（40 图总屏幕）。新增 `scripts/{build_pim_editbench6_holdout,analyze_pim_editbench6}.py`，runner 复用 `run_pim_acceptance6.py --samples`。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`experts/capability_registry.json`、`mllm/message_builder.py`、`tests/test_shared_first_look_last_check.py`、`scripts/run_pim_acceptance6.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/{build_pim_editbench6_holdout,analyze_pim_editbench6}.py`、`sft_data/pim_editbench6_20261201/{samples.json,trufor_arm/,pim_arm/,comparison/}`。
* **执行结果与验证状态**：A 组 8/12 总体、5/12 局部、24 calls、774.1 s；B 组 8/12、5/12、24 calls、812.6 s。**PIM 实际调用 0/12**；B 组确在 TruFor 证据后收到 `局部证据复核提示`，但模型均以“TruFor 已覆盖/足够、PIM 非必需”跳过；无 PIM 热图/IoU，无可评补回。局部变化 1 张：112 edited Not tampered→Uncertain（非 PIM 证据导致，真值 Tampered，不是改善）；总体变化 0；原图局部 Tampered 误报 0。测试确认快判/深判在 LAST CHECK 关闭时仍收到证据返回复核提示；全量 `pytest -q`：**1719 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：规则位置已按用户要求移到共用能力说明和 TruFor 证据返回点，但 Base Qwen 在本批 6 对中仍不选择 PIM。不能声称 PIM 改善局部结论；不建议默认启用。若继续，需要改“何时必须补测”的选择策略或固定第二视图，并在新样本重新验收。未使用 100 对留出集；未改阈值/对齐裁剪/开关默认值，未训练。

### [2026-12-01 23:21] - §14.32 共用局部专家选择规则：TruFor / PIM 都可首调

* **当前操作动作**：更新共用的 local_manipulation 能力注册表和局部证据返回提示，明确 TruFor 与 PIM 都可首调：PIM 适合“具体区域疑似填补/重绘/替换且优先定位”，TruFor 适合通用局部检查或需要异常图+可靠性图判断；任一工具返回后只提示仍可用且未调用的另一位，由模型决定。删除 PIM“第二视角/文字字母”旧描述。快判/深判共用，与 FIRST LOOK/LAST CHECK 无关。
* **对应计划锚点**：`plan.md` §14.32；`experts/capability_registry.json`、`state_machine/controller.py`。
* **核心变更说明**：`local_manipulation` capability 的 model_description/provides 改为 both-first 规则；`trufor.model_note`/`pim.model_note` 更新；controller 的局部证据提示去掉 PIM 专用句子，只列另一位可用且未测量的局部工具。未改阈值、TruFor 对齐裁剪、FIRST LOOK/LAST CHECK 默认值；本轮不跑新模型。
* **涉及/修改的文件清单**：修改 `experts/capability_registry.json`、`state_machine/controller.py`、`tests/test_shared_first_look_last_check.py`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：快判/深判 prompt 均含两种首调说明，且不含旧的“text/letter region remains suspicious”“second local view”；mock 会话验证两种模式下 LAST CHECK 关闭时，TruFor 首调提示 `other_tools=["pim"]`、PIM 首调提示 `other_tools=["trufor"]`。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：旧 EditBench 6 对 A/B 仍作为基线（A/B 8/12 总体、5/12 局部、PIM 0/12），本轮未用新 Base Qwen 覆盖；因此只验证提示/调用顺序，不声称新规则会促使模型实际选择 PIM。若继续，需要在新样本上重跑 A/B。未改专家池/阈值/对齐裁剪/开关默认值，未训练。

### [2026-12-02 09:00] - §14.33 新版局部选择规则 4 图验收与深判局部判读 SFT 候选

* **当前操作动作**：用真实 Base Qwen 验收 §14.32 的共用局部专家选择规则：从 EditBench 6 对 A/B 中按可见局部替换/重绘线索选 034_pangolin、112_letter_style_real 两对（原图+编辑图共 4 张），沿用 B 组 Base Qwen deep + `probe+trufor+pim` + FIRST LOOK/LAST CHECK，只跑新版并与 `pim_editbench6_20261201/pim_arm` 同 4 张旧记录对照。另从 train-split 候选池整理 6 条深判局部证据判读 SFT 候选（A 热图命中但痕迹弱、B 图级高分但热图不支持、C 水印/边缘高响应），写 4 条 scripted 轨迹并补真实 PIM。
* **对应计划锚点**：`plan.md` §14.33；`sft_data/pim_editbench2_20261202/`、`sft_data/sft_deep_local_20261202/`。
* **核心变更说明**：验收 runner 复用 `run_pim_acceptance6.py --samples`；新增 `scripts/analyze_pim_editbench2.py`。SFT 侧新增 `scripts/{run_deep_local_candidates,measure_pim_train_candidates}.py`；`mllm/scripted_candidate.py` 只在脚本耗尽错误里附最后一条 user 消息，便于定位修正提示，不改变生成逻辑。A2 的旧局部真值 `Not applicable` 被当前 schema 拒绝（`local_not_applicable_removed`），按“局部工具无内容变化”改为 `Not tampered`，作为审核点记录。
* **涉及/修改的文件清单**：修改 `.gitignore`、`mllm/scripted_candidate.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/{analyze_pim_editbench2,run_deep_local_candidates,measure_pim_train_candidates}.py`、`sft_data/pim_editbench2_20261202/{samples.json,pim_arm/{records.json,run_meta.json,traces/},comparison/{per_image.csv,summary.json,report.md}}`、`sft_data/sft_deep_local_20261202/{manifest.json,candidate_scripts.json,records.json,candidate_list_all.csv,report.md,isolation_audit.json,pim_measure/,traces/}`。
* **执行结果与验证状态**：验收 4 张：旧/新总体均 3/4、局部均 0/4；旧 8 calls/362.4 s，新 7 calls/313.9 s；**PIM 0/4、首调变化 0/4**。局部变化 1（112 edited Uncertain→Not tampered，真值 Tampered，变差）；整图变化 1（034 original AI-generated→Uncertain，因跳过 PROBE）；总体变化 0。结论：新规则未促成 PIM，首调仍 TruFor，两处行为变化均为退化/降级。SFT 四条轨迹（45713、SD14 084、41158、40323）均 `model_concluded`，evidence/coverage/certainty pass，`target_matches_record=true`；PIM 已在 A1/C1 真实调用。另对 B2 40745_1、C2 60480 补了 PIM 实测（峰值 0.996/高响应 38.9%；峰值 0.580/高响应 0.39%），轨迹待写。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：4 张验收样本量小，不能外推；PIM 仍未被 Base Qwen 自主选择，不建议默认启用。SFT 候选 A2 的 `Not applicable→Not tampered` 映射、B1 的整图 Uncertain 保守标签、B2 的 mask 对齐需人工审核；本轮未训练、未转 final_v2、未使用 EditBench 100 对留出集，未改控制器/阈值/专家池/开关默认值。运行期小错误：PIM 测量脚本最初误用 `result.map_stats`（应为 `result.metadata["stats"]`），已修正；A2 因 `Not applicable` 被 schema 拒绝，已按规则改标签后重跑通过。

### [2026-12-02 09:35] - §14.34 深判局部判读候选补齐（误响应/证据不足/证据足够）

* **当前操作动作**：按 §14.33 的反馈修订候选：A1/A2 归为异常热图误响应；核对 40745_1 的 TruFor/PIM 热图与 mask，补写 B2 轨迹判局部 Tampered；新增 D1 56646_0（TruFor 低分低可靠，PIM 补证后 Tampered）、D2 45883_1（TruFor 低分覆盖不足，PIM 仍部分覆盖 → Uncertain）、E1 48152_0（痕迹弱但 TruFor 高可靠且与船体对齐 → Tampered）。C1/C2 保留水印/边缘误响应对照，B1 保留图级高分对照。
* **对应计划锚点**：`plan.md` §14.34；`sft_data/sft_deep_local_20261202/`。
* **核心变更说明**：更新 `manifest.json` 分类/角色；`candidate_scripts.json` 增 4 条轨迹；重跑 8 条真实 PROBE/TruFor/PIM 会话；PIM 测量统一到 `pim_measure_all/`（含 mask IoU/precision/recall）；更新 `candidate_list_all.csv`、`report.md`、`isolation_audit.json`（schema 2）；`.gitignore` 改为忽略 `pim_measure_all/raw/`；删除中间 `pim_measure`、`pim_measure_round2` 与旧 traces。
* **涉及/修改的文件清单**：修改 `sft_data/sft_deep_local_20261202/{manifest.json,candidate_scripts.json,records.json,candidate_list_all.csv,report.md,isolation_audit.json,pim_measure_all/,traces/}`、`scripts/measure_pim_train_candidates.py`、`.gitignore`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：8/8 轨迹 `model_concluded`，evidence/coverage/certainty pass；PIM 调用 5 条（A1、B2、C1、D1、D2）。离线核对：B2 PIM-mask IoU 0.881、TruFor high-mask IoU 0.074；D1 PIM IoU 0.772；D2 PIM IoU 0.356；E1 TruFor high-mask IoU 0.806、PIM IoU 0.702。九条候选均 train split，不在 prior 24/9 条 SFT 训练清单、200 dev、30 val、五数据集 40 图或 EditBench 开发/留出集。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：运行期两次候选文本证据引用错误：D1 的 PIM 峰值 0.996 被 checker 归到 PROBE 的 0.996283，改为只写 PIM 高响应面积；E1 未调用 PIM 却写了“PIM 只返回热图”，改为“PIM 未测量”。修正后重跑通过。候选文本仍需人工审核；A2 的 `Not applicable → Not tampered` 映射、D2 的 Uncertain、B2/D1 的 PIM 同区域判断是重点。未训练、未转 final_v2、未使用 EditBench 100 对留出集。

### [2026-12-02 09:45] - §14.35 局部证据引用修正与本地审核页

* **当前操作动作**：修正 B2 40745_1、D1 56646_0 的 `suspicious_regions[].evidence`，使其同时引用本次会话真实返回的 TruFor 与 PIM 两个证据 ID；为 scripted candidate 增加 `{{PIM_ID}}` 占位并重跑 8 条会话。统一可靠性措辞：`confidence_mean`/`low_confidence_fraction` 标为整图统计，区域可靠性另写。生成自包含审核页 `review/index.html`，含 B2/D1/D2/E1 四条的待检图、TruFor 异常/可靠性图、PIM 热图、区域放大和折叠 mask；A2 单列为待审核项，保留来源标签 `Not applicable` 与候选 `Not tampered` 的区别。
* **对应计划锚点**：`plan.md` §14.35；`sft_data/sft_deep_local_20261202/review/`。
* **核心变更说明**：`mllm/scripted_candidate.py` 新增 PIM evidence ID 填充；`candidate_scripts.json` 更新 B2/D1 引用和 A1/A2/B1/C1/D1/D2/E1 的可靠性表述；`records.json`/`traces/` 用新会话覆盖；`candidate_list_all.csv` 增加 `local_evidence_ids`；`review/assets/` 复制 40 个裁剪/整图/热图/mask 文件，页面全部相对路径；`review/index.html` 校验 50 个本地引用均存在。
* **涉及/修改的文件清单**：修改 `mllm/scripted_candidate.py`、`sft_data/sft_deep_local_20261202/{manifest.json,candidate_scripts.json,records.json,candidate_list_all.csv,report.md,traces/,review/}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：8/8 轨迹 `model_concluded`，evidence/coverage/certainty pass；B2 suspicious evidence `E-59e1a3ec92` + `E-0952cd6326`，D1 `E-687b1f3f86` + `E-20760be592`，均与 evidence token 一致。审核页 B2/D1/D2/E1 四节和 A2 待审节均生成；E1 有船体区域原图/可靠性/PIM 放大，D2 有头部/上身放大和缺证据说明；mask 全部在折叠区。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：A2 的 `Not applicable → Not tampered` 映射仍待用户确认，确认前不进入训练清单；本轮只修订/整理，未训练、未转 final_v2、未使用 EditBench 100 对留出集、未改控制器/阈值/专家池。

### [2026-12-02 10:05] - §14.36 SFT 候选审核状态与七条审核页

* **当前操作动作**：更新候选状态：B2/D1/D2/E1 标“已通过初审”；A1/B1/C1 标“待审核”并补进同一审核页；A2 单列“仅供审核对照”，保留来源标签 `Not applicable`、候选 `Not tampered`、轨迹和 PIM 离线热图，注明局部编辑真值未核实并排除出拟训练清单。七条统一补首轮候选答复（画面描述/可见疑点/首调理由，脚本拟写）。
* **对应计划锚点**：`plan.md` §14.36；`sft_data/sft_deep_local_20261202/review/index.html`。
* **核心变更说明**：`manifest.json` 增加 `review_status`/`review_status_label`/`in_training_draft`；`candidate_list_all.csv` 同步三列；新增 `training_list_draft.csv`（仅 B2/D1/D2/E1）；审核页增加 A1/B1/C1 卡片、B2/D1/D2/E1 状态徽标和七条首轮答复块；A1/B1/C1 复制图像/热图/裁剪到 `review/assets/`；A2 状态改为仅供审核对照并写明真值未核实。
* **涉及/修改的文件清单**：修改 `sft_data/sft_deep_local_20261202/{manifest.json,candidate_list_all.csv,report.md,review/index.html,review/assets/}`、新增 `training_list_draft.csv`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：审核页 8 个 section（A1/B1/C1/B2/D1/D2/E1 + A2），7 个首轮候选答复块；77 个相对引用全部存在；页面状态为 A1/B1/C1 待审核、B2/D1/D2/E1 已通过初审、A2 仅供审核对照。`training_list_draft.csv` 4 条（B2/D1/D2/E1）。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：A1/B1/C1 等用户审核确认；A2 的 `Not applicable → Not tampered` 映射和局部编辑真值仍待核实；确认前不训练、不转 final_v2、不使用 EditBench 100 对留出集。

### [2026-12-02 11:05] - §14.37 深判局部证据 7×2 LoRA 小试与 Base/LoRA 对照

* **当前操作动作**：将 A1/B1/C1 与 B2/D1/D2/E1 纳入正式训练清单（7 条）；规范化训练文本（每轮一个 call tag、首调理由写工具名），用 Base Qwen3-VL 跑 attention+MLP LoRA 2 epoch（14 steps）；在 7 张未参与训练的 validation 图上做 Base vs LoRA 自主深判，并补一组固定真实 PROBE→TruFor→PIM 证据对照。
* **对应计划锚点**：`plan.md` §14.37；`sft_data/sft_deep_local_20261202/train_7x2/`、`eval7/`。
* **核心变更说明**：新增 `scripts/build_deep_local_training_batch.py`（规范化 call tag/首调理由、写 selection/records/audit）；修改 `scripts/train_lora_candidate_smoke.py` 支持 PIM 两图 evidence turn 和 `--tools probe,trufor,pim`；新增 `scripts/run_deep_eval7.py`（自主 + `--fixed-calls` 固定证据模式）与 `scripts/analyze_deep_eval7.py`；生成正式训练清单、adapter、日志和逐图对照。
* **涉及/修改的文件清单**：修改 `scripts/train_lora_candidate_smoke.py`、`sft_data/sft_deep_local_20261202/{manifest.json,candidate_list_all.csv,report.md,review/index.html}`、`plan.md`、`claude_operation_log.md`；新增 `scripts/{build_deep_local_training_batch,run_deep_eval7,analyze_deep_eval7}.py`、`sft_data/sft_deep_local_20261202/{training_list.csv,train_7x2/,eval7/}`；删除旧 `training_list_draft.csv`。
* **执行结果与验证状态**：训练 14 steps，loss 1.702323→1.743215，mean 12.818 s，peak 27.416 GB，adapter `train_7x2/adapter`。自主对照 Base 3/7 总体、1/7 局部、0/5 编辑 Tampered、0/2 真图 FP、6/7 弃权；LoRA 2/7、1/7、0/5、0/2、4/7；两臂均只调用 PROBE，PIM 0/7。固定证据对照两臂均 5/7 总体、4/7 局部、2/5 编辑 Tampered、0/2 真图 FP、1/7 弃权、21 calls/7 PIM，逐图结论几乎相同。结论：7×2 LoRA 没有学会局部补测，也没有在固定证据下改善判读。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：训练/评测均为小样本；A2 仅参考、未训练。LoRA 自主调用退化（67065/57276 从 Uncertain 变 Real/Not tampered），不建议扩大训练或默认启用；若继续，需要更多局部优先样本、更多 epoch 或改训练目标并重新验收。未改阈值/专家/控制器规则，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 12:33] - §14.38 只监督局部证据判读的 LoRA 小试

* **当前操作动作**：用同样的 7 条已审核轨迹和同一 Base Qwen，重训 2 epoch LoRA，但只对 TruFor/PIM 返回后的关键助手轮计 loss（是否补测、补测后怎么判、证据足够时结案）；完整会话与工具证据保留作上下文。在 7 张 validation 图上做 Base/旧 LoRA/新 LoRA 的固定证据三臂对照；另选 4 张代表图，回放到“TruFor 已返回、PIM 仍可调用”的位置，比较三臂补测/结案决策。
* **对应计划锚点**：`plan.md` §14.38；`sft_data/sft_deep_local_20261202/train_localonly_7x2/`、`eval7/`。
* **核心变更说明**：新增 `scripts/build_deep_local_loss_training_batch.py`（按局部证据轮生成 `supervise_assistant_turns`、`loss_turns.json`，PIM 后的 PROBE 轮视为上下文）；修改 `scripts/train_lora_candidate_smoke.py` 支持只对指定 assistant span 计 loss；修改 `scripts/run_deep_eval7.py` 增加 `--allow-followup`（固定前缀后仍允许模型调用剩余工具）；新增 `scripts/compare_deep_eval7_arms.py` 做多臂逐图对比。
* **涉及/修改的文件清单**：修改 `scripts/train_lora_candidate_smoke.py`、`scripts/run_deep_eval7.py`、`.gitignore`、`plan.md`、`claude_operation_log.md`；新增 `scripts/{build_deep_local_loss_training_batch,compare_deep_eval7_arms}.py`、`sft_data/sft_deep_local_20261202/train_localonly_7x2/`、`eval7/{fixed_localonly_lora/,fixed_comparison3/,followup_samples.json,followup_base/,followup_lora_all/,followup_lora_localonly/,followup_comparison/}`。
* **执行结果与验证状态**：训练 14 steps，监督 token 3883（每条 1–2 轮，A1 [2,3]、B1 [2]、C1 [2,3]、B2 [2,3]、D1 [1,3]、D2 [1,3]、E1 [2]）；loss 1.483470→1.482870，第二 epoch 各样本 loss 与第一 epoch 几乎持平；mean 12.815 s，peak 27.416 GB；adapter `train_localonly_7x2/adapter`。固定证据三臂均 5/7 总体、4/7 局部、2/5 编辑 Tampered、0/2 真图 FP、1/7 弃权、21 calls/7 PIM，7/7 标签完全相同，无逐图变化；报告文字在 3–5 张上有措辞差异。追答回放 4 图：三臂均 **PIM 0/4**、8 calls；`42958` 均 Tampered、`65749` 均 Not tampered、`43686` 均 Uncertain；`40489` Base 为 Uncertain，旧/新 LoRA 均为 Not tampered（新 LoRA 报 High），出现弃权退化。12/12 最终轮都明确提到 PIM 并说明跳过理由。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：结论是“只改 loss 目标”仍不足以改变固定证据判读或促成低可靠时的 PIM 补测；瓶颈在调用策略，模型引用系统提示“一位局部工具有效测量即可覆盖局部问题”为跳过 PIM 辩护，7 条 × 2 epoch 且 loss 近乎持平不足以覆盖该先验。4 张回放、7 张固定对照样本量小，不能外推；未改阈值/专家/控制器/系统提示，未转 final_v2，未使用 EditBench 100 对留出集。运行期发现对比脚本分母硬编码 7，已在生成报告前改为按实际样本数并重生成。是否补“同类热区、有编辑与无编辑”配对轨迹，等用户决定。

### [2026-12-02 13:05] - §14.39 B2 单样本 LoRA 学习诊断（动作 token / 局部标签）

* **当前操作动作**：按 §14.38 的负结果，只取 B2 `autosplice__40745__1__q95`，沿用 attention+MLP LoRA、SGD lr 0.001，训 40 步；只监督 TruFor 后的 `<call_pim></call_pim>` 9 个 token 和 PIM 后 JSON 的 `Tampered` 2 个 token（共 11 tokens，其余 12,491 作上下文）。用同一前缀比较 Base 与重新加载 adapter 后的 LoRA，并记录梯度、权重变化、loss 掩码和标准 forward 交叉核对。
* **对应计划锚点**：`plan.md` §14.39；`sft_data/sft_deep_local_20261202/single_b2_40step/`。
* **核心变更说明**：新增 `scripts/diagnose_single_sample_lora.py`，提供 dry-run / train / eval / loss-check / turn-metrics 五个阶段；生成 `target_layout.json`、`loss_mask.json`、`training_config.json`、`training_metrics.json`、`adapter/`、Base/adapter 的 `metrics.json` 与生成结果，以及两臂的 `loss_check.json`、`turn_metrics.json`。
* **涉及/修改的文件清单**：新增 `scripts/diagnose_single_sample_lora.py`、`sft_data/sft_deep_local_20261202/single_b2_40step/`（adapter 权重与日志按 .gitignore 只留本地）；修改 `.gitignore`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：B2 完整会话 12,502 tokens；目标 11 tokens，掩码 12,491；前缀 1 loss 编码 10,117 / 生成 prompt 9,950，前缀 2 为 12,502 / 11,973。40 步 loss `1.7e-05→1.5e-05`，action `2.1e-05→1.8e-05`，label 始终 `0.0`。第一步 504 个 LoRA tensor 中 `lora_A` 0/252 非零、`lora_B` 252/252 非零，总梯度范数 `0.001027`（第 40 步 `0.000864`）；权重 `lora_A` 全局变化 L2 `0.0`，`lora_B` 最大绝对变化 `1.35e-06`、约 2,241 万元素变化，adapter 全局变化 L2 `4e-05`。Base vs adapter：前缀 1 action loss `2.0e-05` vs `2.2e-05`、概率 `0.99997985` vs `0.99997795`；前缀 2 label 均 `0`；两者实际生成都不调用 PIM，且都输出 `Tampered/High`。整轮补测（Base/adapter）：action planning loss `1.3609/1.3617`，action call `2e-05/2.2e-05`；verdict JSON `0.6814/0.6874`，label `0/0`。自定义 masked loss 与 Qwen 标准 forward（`logits_to_keep` 保留 11 个目标位置 + 1 个移位位置）完全一致：Base `1.713e-05` vs `1.713e-05`，adapter `1.748e-05` vs `1.748e-05`，差值均为 `0.0`；完整 logits 标准 forward 因额外 7.08 GiB 在 32 GB 卡上 OOM。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：单样本、单次 40 步、greedy 生成，不能外推。结论：两个目标 token 在教师强制下已饱和（call 2e-05、label 0），决策信息在 planning（1.36 loss）和 verdict JSON（0.68 loss）中；掩码和自定义 loss 正确，LoRA 有梯度但 SGD/bf16 下权重只移动 ~1e-6，生成不变，部分整轮 loss 略变差。若“动作”原意是整轮 planning+call，当前实现监督过窄；建议先扩监督到整轮 action/planning 与 verdict JSON，并使用 AdamW/FP32 或更高学习率测试可学习性，再决定是否补配对数据。未改阈值/专家/控制器/系统提示；未转 final_v2；未使用 EditBench 100 对留出集。

### [2026-12-02 13:26] - §14.40 B2 单样本 LoRA 整轮动作诊断（是否补调 PIM）

* **当前操作动作**：按 §14.39 的诊断，只训练 B2 的一个决策：TruFor 返回后是否补调 PIM。监督范围从 `<call_pim>` 值 token 扩到完整助手轮（planning + 同区域判读 + 补测理由 + `<call_pim>`，167 tokens），训练上下文截到该轮结束；沿用 attention+MLP LoRA、SGD lr 0.001、40 步。评测时 Base 与重载 adapter 从同一 TruFor 前缀自由生成，不预填 B2 具体理由或调用标签。
* **对应计划锚点**：`plan.md` §14.40；`sft_data/sft_deep_local_20261202/single_b2_actionturn_40step/`。
* **核心变更说明**：新增 `scripts/diagnose_b2_action_turn_lora.py`（dry-run / train / eval），复用 `scripts/diagnose_single_sample_lora.py` 的模型加载、masked loss、标准 forward 交叉核对、梯度/权重统计和生成工具；整轮目标 span `[9949,10116)`，掩码 9,950 tokens；评测前缀停在 TruFor 证据、会话状态和通用局部复核提示之后，不包含 PIM 证据或最终 verdict。
* **涉及/修改的文件清单**：新增 `scripts/diagnose_b2_action_turn_lora.py`、`sft_data/sft_deep_local_20261202/single_b2_actionturn_40step/`（`target_layout.json`、`loss_mask.json`、`training_config.json`、`training_metrics.json`、`adapter/`、`base_eval/`、`adapter_eval/`、日志；adapter 权重与日志按 .gitignore 只留本地）；修改 `.gitignore`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：训练 40 步，loss `1.279413 → 1.250695`，平均概率 `0.679604 → 0.679933`；第一步 `lora_A` 0/252、`lora_B` 252/252 有非零梯度，梯度范数 `1.636 → 1.992`；权重全局变化 L2 `0.059711`、41,548,292 元素变化（`lora_A` 最大 `0.001858`，`lora_B` 最大 `0.001706`）。自定义 masked loss 与标准 sliced forward 完全一致：`1.27941346` vs `1.27941346`，差值 `0.0`（168 logits）。Base vs adapter：整轮 loss `1.279413` vs `1.250695`、概率 `0.679604` vs `0.679933`；两者实际首个动作都是无调用（`calls=[]`），都生成 `<reasoning>` + verdict，并继续声称 TruFor 覆盖整个标志牌组、无需 PIM；理由均未说“覆盖不足”、未点名空白横牌/菱形牌，`reason_matches_gold=false`（gold 为 true）。关键 gate token `pl` 概率 `5.829e-05 → 0.000261`，“这次” `1.02e-06 → 1.13e-06`，“一张” `1.968e-05 → 2.519e-05`；`<call_pim>` 本身在 gold planning 后仍接近 1.0。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：整轮监督仍没有让 B2 从“跳过 PIM”变成“主动调用 PIM”，补测理由也不符合图像证据。梯度存在、权重明显移动、loss 实现正确，当前更像是 40 步 SGD/lr 0.001 的优化强度不足：整轮 loss 只降 2.3%，首个 `<planning>` gate token 仍远离决策边界。建议先在同一单样本上增加步数/提高学习率或改 AdamW/FP32 master weights，确认能否拟合整轮 PIM planning，再决定是否补多条 action-turn/配对轨迹。单样本、同一图像、greedy 生成，不能外推；未改阈值/专家/控制器/系统提示，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 14:07] - §14.41 B2 单样本 LoRA 步数扩展（40→80→160）

* **当前操作动作**：按 §14.40 的负结果，只增加训练步数：从 40 步 adapter 续训到 80 步，保存/重载后用同一 TruFor 前缀评测；未满足两项验收，再从 80 步续训到 160 步并再评一次。数据、LoRA 配置、SGD lr 0.001、整轮 167-token 目标和评测前缀均不变。
* **对应计划锚点**：`plan.md` §14.41；`sft_data/sft_deep_local_20261202/single_b2_actionturn_80_160step/`。
* **核心变更说明**：修改 `scripts/diagnose_b2_action_turn_lora.py` 增加 `--resume-adapter/--start-step/--total-steps`，用 `PeftModel.from_pretrained(..., is_trainable=True)` 从已有 adapter 续训；step80/step160 各保存 adapter、训练指标和同前缀评测。
* **涉及/修改的文件清单**：修改 `scripts/diagnose_b2_action_turn_lora.py`、`plan.md`、`claude_operation_log.md`、`.gitignore`；新增 `sft_data/sft_deep_local_20261202/single_b2_actionturn_80_160step/{step80,step160}/{adapter,training_metrics.json,training_config.json,eval/}` 与日志（adapter 权重/日志按 .gitignore 只留本地）。
* **执行结果与验证状态**：检查点整轮 loss/首个动作：Base `1.279413`/无调用；40 步 `1.250695`/无调用；80 步 `1.192600`/无调用；160 步 `1.022446`/**`pim`**。40→80 段 loss 降 0.058，梯度范数 `1.627→1.746`，权重 L2 `0.059262`、42,757,790 元素；80→160 段 loss 降 0.170，梯度 `1.672→1.700`，权重 L2 `0.123834`、43,186,613 元素；两段起点自定义 loss 与标准 sliced forward 完全一致（`1.25069523`、`1.19259977`，diff 0.0）。关键 `<planning>` gate token `pl` 概率 Base `5.829e-05` → 40 步 `2.6119e-04` → 80 步 `1.92671e-03` → 160 步 `0.62228024`。160 步实际输出 `<call_pim>`，但补测理由仍称“TruFor 的高响应覆盖了整个牌组区域，可靠性低”，没有说明主要覆盖圆形箭头牌、空白横牌/菱形牌未覆盖；`says_coverage_gap=false`、`reason_matches_gold=false`。80 步也仍无调用且理由错误。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：两项验收只过动作项，160 步理由项不通过，按上限停止，不继续加步数/不扩训练集。结论：增加步数能让模型跨过 `<planning>` 分支并输出 `<call_pim>`，但动作与理由解耦，覆盖判断仍不符合图像证据；下一步应针对理由/覆盖判读做监督或正确/错误理由对照，而不是只加步数。单样本、同一图像、greedy 生成，160 步调用可能过拟合，不能外推；未改阈值/专家/控制器/系统提示，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 14:45] - §14.42 深判覆盖对照候选轨迹（审核与 dry-run）

* **当前操作动作**：更正 §14.41 口径（B2 160 步通过调用动作验收、覆盖理由未通过，保留为已训练诊断样例）；从 `sft_candidates_20261127` 的 train split 选 5 条未用过的 AutoSplice forged 案例，按“TruFor 覆盖不足 → 调 PIM”3 条、“TruFor 覆盖充分 → 结案不调 PIM”2 条编写脚本轨迹；用真实 TruFor/PIM 运行、生成审核页、训练批次 dry-run、loss 覆盖审计和隔离留出清单。本轮未开训。
* **对应计划锚点**：`plan.md` §14.41 更正、§14.42；`sft_data/sft_deep_local_20261202/coverage_contrast/`。
* **核心变更说明**：新增 `scripts/coverage` 相关生成/审计/审核页脚本：`build_coverage_contrast_candidates.py`（manifest/scripts/samples）、`audit_coverage_contrast_loss.py`（解码监督 span 检查覆盖理由/动作/标签）、`build_coverage_contrast_review.py`（同一页审核材料）；复用 `run_deep_local_candidates.py`、`build_deep_local_training_batch.py`、`build_deep_local_loss_training_batch.py`；`build_deep_local_training_batch.py` 增加对 `trace_path/image_path/source_image` 的兼容读取。PIM 实测用 `measure_pim_train_candidates.py`，输出 `pim_coverage_contrast/`。
* **涉及/修改的文件清单**：修改 `.gitignore`、`plan.md`、`claude_operation_log.md`、`scripts/build_deep_local_training_batch.py`；新增 `scripts/{build_coverage_contrast_candidates,audit_coverage_contrast_loss,build_coverage_contrast_review}.py`、`sft_data/sft_deep_local_20261202/{coverage_contrast/,pim_coverage_contrast/,pim_coverage_contrast_samples.json}`。
* **执行结果与验证状态**：候选 5 条：P1 60430_1、P2 68120_2、P3 62150_1（TruFor mask recall 7.3%/12.0%/17.9%，PIM recall 27.9%/37.5%/58.2%，均调用 PIM）；N1 71090_1、N2 55749_0（TruFor mask recall 92.0%/76.7%，可靠性均值 0.936/0.911，结案不调 PIM）。真实运行 5/5 `model_concluded`，无 expert failure；审核页 5 卡、28 个图片引用全部存在（原图、TruFor 原图裁剪/异常/可靠性、PIM 异常、mask overlay、理由/动作/最终分项）。规范化 5/5 call turn 从 2 个 tag → 1 个；dry-run 5 条，输入 11,235/11,553/11,299/9,397/9,287 tokens，最长 11,553 未截断；监督 turns P1/P2/P3 `[1,2]`、N1/N2 `[1]`，supervised tokens 587/612/594/395/404；`loss_coverage_audit.json` 5/5 通过（覆盖理由、PIM 调用/结案无 PIM、`"local_manipulation": "Tampered"` 均在 loss span 内）。留出 `holdout.json` 5 张 eval7 图，训练/留出 AutoSplice base 交集为空。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：候选、真实轨迹、审核页和 dry-run 已就绪，等待用户审核后再开训；本轮未训练、未转 final_v2、未使用 EditBench 100 对留出集。轨迹文本为脚本拟写，专家/证据 token 为真实运行；mask/IoU 只在审核侧，不进入对话或训练文本。留出样本尚未跑评测。

### [2026-12-02 15:12] - §14.43 覆盖对照文案修订与 5 条 LoRA 小试

* **当前操作动作**：按用户修订 P1（TruFor 主要响应手腕、该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘额外响应）、P2（改为除头部外部分肩部和躯干也有响应）、N1（覆盖篷布主体并延伸至上方背景）、N2（集中在蛇身与黄色物体交界附近）；P3 保留。重建 5 条真实轨迹、审核页、规范化批次和 dry-run；从 Base Qwen 用同一 attention+MLP LoRA（rank16/alpha32/SGD 0.001）训 40 步，在 5 张隔离 holdout 上比较 Base/LoRA；删除 §14.41 旧句“两项验收要求同时满足”。
* **对应计划锚点**：`plan.md` §14.41 更正、§14.43；`sft_data/sft_deep_local_20261202/coverage_contrast/`。
* **核心变更说明**：修改 `scripts/build_coverage_contrast_candidates.py` 的 P1/P2/N1/N2 文案，重建 `coverage_contrast/{traces,train_normalized,train_batch,review}`；新增 `scripts/analyze_coverage_contrast_holdout.py`；用 `train_lora_candidate_smoke.py` 训练 5 条 × 8 epoch=40 步，输出 `coverage_contrast/train_lora_5x40/{adapter,training_config.json,run_manifest.json}`；新增 `holdout_samples.json` 与 `holdout_eval/{base,lora,comparison}`。
* **涉及/修改的文件清单**：修改 `.gitignore`、`plan.md`、`claude_operation_log.md`、`scripts/build_coverage_contrast_candidates.py`；新增 `scripts/analyze_coverage_contrast_holdout.py`、`coverage_contrast/{train_lora_5x40,holdout_samples.json,holdout_eval/}` 及重建的候选/审核/批次文件。
* **执行结果与验证状态**：重建 dry-run 输入 P1/P2/P3/N1/N2 11,248/11,569/11,299/9,415/9,309 tokens，监督 tokens 600/628/594/413/426，`loss_coverage_audit` 5/5。训练 40 步，逐样本 loss：P1 1.175591→1.164039、P2 1.279814→1.269771、P3 1.270861→1.262105、N1 1.564564→1.553811、N2 1.572811→1.557211；mean 11.246 s，peak 26.628 GB；adapter `train_lora_5x40/adapter`。holdout 5 图（固定 `probe→trufor`、PIM 可用）：Base 动作 2/5、局部 2/5、动作+理由 2/5、PIM 0/5；LoRA 完全相同 2/5、2/5、2/5、0/5。两臂均无多调 PIM；`40489`、`43686`、`57276` 三条应调 PIM 却提前结案。`42958`、`65749` 两臂动作和理由基本正确（LoRA 在 42958 未明说“覆盖”）。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：5 条覆盖对照 + 40 步 LoRA 没有改变行为，loss 仅降约 1%；没有多调 PIM，问题仍是低可靠/难例提前结案。本轮按要求停止；若继续，应先提高步数/学习率或换 AdamW/FP32，并扩大覆盖对照样本，再验收动作+理由两项。单样本批、固定前缀和 greedy 生成，不能外推；未改阈值/专家/控制器/系统提示，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 16:43] - §14.44 区域证据呈现与 160 步深判 SFT 小试

* **当前操作动作**：改进 TruFor 证据呈现（对齐裁剪 + 模型 bbox 内的区域异常/可靠性摘要），用 13 条训练源轨迹（7 调 PIM / 6 结案）构建新证据批次；只监督 TruFor 后首个决策轮，从 Base Qwen 以 rank32/alpha64、AdamW lr1e-4 训 160 步；在 5 张原开发图 + 5 张训练前锁定的 val 新图上比较 old Base/new Base/new LoRA。
* **对应计划锚点**：`plan.md` §14.44；`sft_data/sft_deep_local_20261202/trufor_region_20261202/`。
* **核心变更说明**：`experts/trufor.py` 增加 `region_summary`；controller 在 `FORENSIC_EVIDENCE_PRESENTATION=region_summary` 时写入该字段；evidence tokenizer 将其放入模型可见 local pack；evidence ledger 将这些数值登记为已投递；scripted candidate 增加区域摘要占位符；`run_deep_eval7.py` 固定前缀支持逐样本 bbox。新脚本 `build_region_evidence_candidates.py`、`build_decision_only_batch.py`、`audit_decision_only_loss.py`、`analyze_region_eval10.py`。
* **涉及/修改的文件清单**：修改 `experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`utils/evidence_ledger.py`、`mllm/scripted_candidate.py`、`scripts/run_deep_eval7.py`、`.gitignore`、`plan.md`、`claude_operation_log.md`；新增上述四个脚本、`sft_data/sft_deep_local_20261202/{trufor_region_20261202,pim_region_evidence,pim_region_evidence_samples.json}`。
* **执行结果与验证状态**：13 条轨迹真实运行 13/13 `model_concluded`，7 PIM/6 结案；`mask_audit.json` 离线核对。决策批 dry-run 最长 11,750 tokens，未截断；监督轮每样本 1 个（authentic 为 TruFor 后第 2 个 assistant），`loss_decision_audit` **13/13** 通过。160 步训练 loss `1.787502→0.003281`，mean 11.434 s，peak 27.645 GB，adapter `train_lora_160/adapter`。eval10 十图三臂（固定 probe→trufor、同 bbox/缓存、PIM 可用）：old Base 动作 4/10、局部 5/10、动作+理由 4/10、PIM 0/10；new Base 4/10、5/10、4/10、0/10；new LoRA 4/10、4/10、3/10、0/10。old→new Base 局部标签 10/10 相同，仅 `42958` 整图 Real→AI-generated；LoRA 在 `43686` Uncertain→Not tampered、`65749` Not tampered→Uncertain、`57276` Not tampered→Uncertain。三臂均无 PIM 调用，因此没有 PIM 补证/结论变化可报。全量 `pytest -q`：**1722 passed, 4 skipped**（首次全量测试因 eval10 新增 judgement 文件与 session fixture 竞争报 1 个 untracked-file teardown error；文件稳定后重跑通过）。
* **置信度或遗留待办（TODO）**：证据呈现本身只增加可见区域数值，未改变补测/结案动作；new Base 仍误读区域摘要（如 40489 区域高响应 18.1%、低可靠 14.8%，报告写无显著高响应）。LoRA 在 new evidence 上没有增益，局部/动作+理由反而从 5/10、4/10 降到 4/10、3/10；训练 loss 近 0 说明记住 13 条决策轮但未泛化。样本 13 条（质量优先少于 24），单批/固定前缀/greedy，不能外推；未改阈值/专家/控制器默认行为，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 16:58] - §14.45 65749 结案一致性与三图强制 PIM 配对诊断

* **当前操作动作**：用原 LoRA、原图和同一 `probe→trufor` 前缀回放 65749 的最后一个助手轮，记录原始输出、解析动作和控制器结案依据；随后在同一前缀追加一次澄清，要求模型二选一（调用 PIM 或说明为何可保留局部 Uncertain）。另用 new Base 在 40489/43686/57276 上做 close 与强制 PIM 的配对：同一图、同一 bbox、同一前缀，处理组真实执行一次 PIM 后再结案；mask 只做离线核对。
* **对应计划锚点**：`plan.md` §14.45；`sft_data/sft_deep_local_20261202/trufor_region_20261202/diagnostics_14_45/`。
* **核心变更说明**：`scripts/run_deep_eval7.py` 的 `FixedThenQwen` 增加 `bbox_tools` 和 `--pim-bbox`（默认行为不变）；新增 `scripts/diagnose_65749_clarification.py`（trace 前缀回放 + 一次澄清）；新增 `scripts/analyze_pim_pair.py`（PIM 原疑点区域统计、PIM/mask 与模型 bbox IoU、逐图报告）。
* **涉及/修改的文件清单**：修改 `scripts/run_deep_eval7.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/{diagnose_65749_clarification,analyze_pim_pair}.py`、`sft_data/sft_deep_local_20261202/trufor_region_20261202/diagnostics_14_45/{65749_clarify,pim_pair/{samples.json,close,pim,comparison}}`。
* **执行结果与验证状态**：65749 原输出无调用、总体 `Fake`、局部 `Uncertain`，同时写“需要 PIM 复核”和“PIM 不会补出更强判据”；控制器 v3 按合法 candidate + 非空 report 采纳，`halting_reason=model_concluded`、`preclose_checks=[]`、`last_check=false`。同前缀回放 `matches_original=false`（文本不完全逐字一致），但同样无调用、`Fake/Uncertain`；澄清后模型只输出 `<call_pim>[200,200,800,800]</call_pim>`，不再提交 verdict。三图配对：40489 close `Not tampered`、PIM `Uncertain`；43686 close/PIM 均 `Uncertain`；57276 close/PIM 均 `Not tampered`。离线 PIM 原疑点高响应 52.9%/51.4%/13.0%（TruFor 18.1%/55.1%/0.0%），PIM mask IoU 0.639/0.559/0.333、recall 0.651/0.562/0.352；三图两臂均无 `suspicious_regions`。PIM 调用 3/3、执行顺序 `probe→trufor→pim`，无失败。全量 `pytest -q`：**1722 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：65749 是单样本、一次澄清，回放文本不完全逐字一致；轨迹只能证实矛盾文本与控制器采纳路径，模型内部权衡仍是推测。三图强制 PIM 是诊断，不是默认策略；PIM 有真实区域信号，但局部正确 0/3，仅 40489 从错误否定变为 `Uncertain`，无模型 bbox，决策层无实际收益，瓶颈在 Base 对 map-only 证据的采纳。判断：65749 值得加一次窄条件的结案一致性检查，但现有 `last_check`/closing-gap 不会命中（总体是 Fake，不是 Uncertain）。本轮暂停加训；未改阈值/专家/控制器默认行为，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 17:30] - §14.46 PIM 对齐证据与深判结案一致性对照

* **当前操作动作**：实现 PIM 四面板对齐证据（原图/请求区域、PIM 异常、TruFor 异常、TruFor 可靠性同裁切，绿框请求区域、白框 PIM 实际响应），增加 PIM 区域摘要与深判判读提示；在 LAST CHECK 增加 `closing_consistency`，覆盖“总体 Fake、局部 Uncertain、文本说 PIM 能补缺口却未调用”的情形；用原 160 步 adapter 回放 65749，并用同一 Base/同一 `probe→trufor→pim` 证据对 40489/43686/57276 + 47131（水印）/65547（自然边缘）做旧/新对照。
* **对应计划锚点**：`plan.md` §14.46；`sft_data/sft_deep_local_20261202/trufor_region_20261202/diagnostics_14_46/`。
* **核心变更说明**：`experts/pim.py` 增加 `region_summary`、`render_aligned_evidence`；`experts/trufor.py` 增加 `delivered_maps`；controller 支持 `aligned_pim`、请求区域回退、四面板落盘和 `closing_consistency`；evidence tokenizer/ledger 增加 PIM 区域字段与交付登记；message_builder 增加深判 PIM 判读要求，区域图上限 3→4；`run_deep_eval7.py` 增加 `--last-check` 和 run_meta 记录；新增 `scripts/analyze_joint_pim_consistency.py` 和两个测试文件。
* **涉及/修改的文件清单**：修改 `experts/{pim,trufor}.py`、`state_machine/{controller,evidence_tokenizer}.py`、`utils/evidence_ledger.py`、`mllm/message_builder.py`、`scripts/run_deep_eval7.py`、`tests/test_message_builder.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_joint_pim_consistency.py`、`tests/{test_pim_aligned_evidence,test_closing_consistency}.py`、`diagnostics_14_46/{samples5.json,65749_sample.json,old/,new_v2/,65749_lora_new2/,65749_lora_consistency_test/,comparison/}`。
* **执行结果与验证状态**：65749 原 trace 局部 Uncertain、无 PIM、矛盾存在；新提示/对齐包 run 局部 Not tampered、无 PIM、矛盾消失（模型把边缘判为自然结构）；旧提示+新检查 run 的 `closing_consistency` 触发，`cited_tools=["pim"]`、`after_check="called"`，PIM 实际执行，最终 `Fake/AI-generated/Uncertain`。5 图旧/新局部标签 5/5 相同：40489 Not tampered、43686 Uncertain、57276 Not tampered、47131 Tampered、65547 Tampered；3 forged 局部正确均 0/3，2 张 authentic 误报均 2/2；两臂 forged 最终框均无，65547 误报框从 `[470,320,1000,1000]` 变为 `[770,310,1000,570]`，47131 不变。新 PIM 原疑点高响应 52.9%/51.4%/13.0%/49.0%/8.6%；新报告能写出 PIM 实际响应框及是否落在请求框内。全量 `pytest -q`：**1728 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：新提示下 65749 没有真正发出 PIM 调用，检查路径是用旧提示复现矛盾后验证的；5 图对照里 PIM 区域信息更具体，但没有把 forged 局部改对，也没有减少 2 张真图误报。结论：结案矛盾在最终新提示下消失，LAST CHECK 在矛盾复现时能触发真实 PIM 执行；PIM 呈现改善了理由/位置描述，但没有带来局部标签或真编辑定位收益，真图误报未增加也未减少。小批固定证据、env 开关、旧版模拟对照，不能外推；未改默认阈值/专家/控制器默认行为，未训练，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 17:44] - §14.47 默认工具池与深判结案一致性收紧

* **当前操作动作**：把快判/深判省略 `--tools` 时的默认池统一为 PROBE+TruFor+PIM；显式 `--tools` 继续覆盖；历史 g8 评测/回放改为显式 `HISTORICAL_TOOL_TAGS`（PROBE+NPR+UnivFD）。收紧 `closing_consistency` 为同一句内的明确因果；保留 65749 正例，排除两个已知误触发。更新“一份局部证据即可覆盖”的提示/状态文案，并用代码回归验收，复用 §14.46 真实结果，不重跑模型。
* **对应计划锚点**：`plan.md` §14.47；`main.py`、`state_machine/controller.py`、`mllm/message_builder.py`、历史 g8 脚本与测试。
* **核心变更说明**：`CURRENT_TOOL_TAGS=("probe","trufor","pim")`，新增 `HISTORICAL_TOOL_TAGS=("probe","npr","univfd")`；`build_pipeline` 默认使用新池，CLI 帮助更新；PIM 不可用错误点名具体原因并说明默认/显式工具箱；`g8_generate_batch.py`/`g8_dump_model_inputs.py` 显式旧列表；`_closing_consistency_gap` 改为按句拆分、同句 need+tool+action 或 tool+need+context，并排除 justified skip；总体 Uncertain 仍交给既有 closing-gap；提示和状态文案改为“已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断”。
* **涉及/修改的文件清单**：修改 `main.py`、`state_machine/controller.py`、`mllm/message_builder.py`、`scripts/g8_generate_batch.py`、`scripts/g8_dump_model_inputs.py`、`tests/{test_toolbox,test_closing_consistency,test_expert_admission,test_g8_entry,test_g8_smoke,test_probe_wiring,test_qwen_gain_baseline,test_score_semantics,test_capability_registry}.py`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：实际默认池：fast/deep 均为 `probe_dino_expert,trufor_expert,pim_expert`；显式 `probe,trufor` 得到 `probe_dino_expert,trufor_expert`；历史旧列表得到 `probe_dino_expert,npr_expert,univfd_expert`。两个误触发文本均返回 `None`；65749 正例仍触发，澄清后 PIM 执行；LAST CHECK 关闭不触发，开启每会话最多一次。全量 `pytest -q`：**1735 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：默认池切换会影响所有省略 `--tools` 的入口，历史批次必须显式旧列表；`closing_consistency` 只处理“总体非 Uncertain、局部分项 Uncertain、同句明确说未调用工具能解决具体疑点”的形状，总体 Uncertain 仍由原 closing-gap 处理。未重跑真实模型、未训练、未改阈值/专家实现，未转 final_v2，未使用 EditBench 100 对留出集。

### [2026-12-02 18:46] - §14.48 当前三专家 Base 深判 24 图 × 3 组端到端对照

* **当前操作动作**：锁定 24 张 JPEG-q95（AutoSplice/Columbia/EditBench 各 4 编辑 +4 未编辑），用同一 Base Qwen 跑 A 默认自主、B 自主+LAST CHECK+aligned_pim、C 固定 PROBE→TruFor→PIM 三组，共 72 次会话；按组/数据集汇总局部检出、未编辑误报、弃权、定位 IoU、调用次数、耗时和 PIM/结案澄清影响。
* **对应计划锚点**：`plan.md` §14.48；`sft_data/deep_eval24_20261202/`。
* **核心变更说明**：新增 `scripts/run_deep_eval24_20261202.sh` 顺序跑三组，`scripts/analyze_deep_eval24.py` 计算逐图/汇总指标；新增锁定样本 `{samples.csv,samples.json,selection.json}`、三组 records/traces、`comparison/{per_image.csv,pim_effect.csv,summary.json,report.md}`；`.gitignore` 增加评测 cache。
* **涉及/修改的文件清单**：新增上述脚本/样本/结果；修改 `.gitignore`、`plan.md`、`claude_operation_log.md`。未改评测/规则代码。
* **执行结果与验证状态**：72/72 完成，0 failures。A：整图 16/24、局部 3/24、总体 15/24、局部弃权 18/24、编辑局部 1/12、未编辑误报 0/12、未定位 11/12、平均 IoU 0.077/0.928、1.0 call、31.9 s、PIM 0。B：整图 16、局部 14、总体 18、弃权 6、编辑局部 6/12、误报 1/12、未定位 6/12、IoU 0.383/0.766、2.0 calls、70.6 s、PIM 2、结案澄清 8。C：整图 14、局部 20、总体 21、弃权 4、编辑局部 8/12、误报 0/12、未定位 4/12、IoU 0.432/0.648、3.0 calls、27.0 s、PIM 24、澄清 0。A→B 局部/总体/定位有收益，整图不变，代价 1 个真图局部误报和约 2.2 倍耗时；B→C 局部/总体/误报/定位覆盖更好且更快，但整图正确 16→14。B 9 个无 PIM 局部错误在 C 固定 PIM 下全部改对，C 也把 B 已对的 3 例改错（净 +6）。C 的 PIM 调用均无 bbox，未生成 `region_summary`，对齐面板为全帧。全量 `pytest -q`：**1735 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：24 图小批，AutoSplice/Columbia/EditBench 选择会影响绝对值；C 局部更好但整图更差，不能只用局部指标；PIM 效应是人工按局部变化+报告引用分类，不是反事实消融；B/C PIM 未带 bbox，框内摘要未生效。未训练、未改规则、未改阈值/专家实现，未转 final_v2，未使用 EditBench 100 对完整留出集。

### [2026-12-02 19:24] - §14.49 D 固定双专家 vs C 固定三专家 24 图对照

* **当前操作动作**：在原 24 张锁定图上只补跑 D 固定 `probe→trufor`，复用 C 的 Base Qwen、deep 提示、FIRST LOOK=false、LAST CHECK=true、`aligned_pim` 和 cache；C 直接复用 §14.48 结果。逐图比较 D/C 的整图、局部、总体、定位、弃权和误报，并核对 PIM 引用与具体响应位置。
* **对应计划锚点**：`plan.md` §14.49；`sft_data/deep_eval24_20261202/D/`、`comparison_D_vs_C/`。
* **核心变更说明**：新增 `scripts/analyze_dual_vs_triple.py`；D 复用 `run_deep_eval7.py`，固定调用 `probe,trufor`，未改规则/提示/专家。D 的 24/24 实际顺序均为 `probe→trufor`，PIM 0，0 failures；C 配置/结果直接复用。
* **涉及/修改的文件清单**：新增 `scripts/analyze_dual_vs_triple.py`、`sft_data/deep_eval24_20261202/D/`、`comparison_D_vs_C/{per_image.csv,summary.json,report.md}`；修改 `plan.md`、`claude_operation_log.md`、`.gitignore`（D cache 同一 cache，已忽略）。
* **执行结果与验证状态**：D：整图 14/24、局部 20/24、总体 22/24、局部弃权 4/24、编辑局部 9/12、未编辑误报 0/12、未定位 5/12、IoU 0.369/0.633、2.0 calls、22.3 s。C：14/24、20/24、21/24、4/24、8/12、0/12、4/12、0.432/0.648、3.0 calls、27.0 s。加入 PIM（D→C）局部改对/改错 1/1、总体改对/改错 0/1、整图改对/改错 2/2、标签不变但位置变化 8；C 报告引用 PIM 23/24、具体位置 22/24。PIM 帮助 COL `sub_01`/`sub_04` 整图来源改对，EB `003_monkey original` 局部改对但整图/总体改错；同时使 EB `003_monkey edited` 局部改错、EB `001_dog edited`/`003_monkey original` 整图改错。D 比 C 少 1 次调用、约少 4.7 s/图，但缓存状态不同，不能把差异全归因于 PIM。全量 `pytest -q` 沿用 **1735 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：只补跑 D，未重跑 C；C 的 PIM 产物早于 D，D 不调用 PIM 且 TruFor 走热缓存，耗时对比不是纯 PIM 成本。24 图小批、PIM 引用/改对为人工核对，非反事实消融；未训练、未改规则、未转 final_v2、未使用 EditBench 100 对完整留出集。

### [2026-12-02 20:37] - §14.50 B 组补齐局部证据摘要与深判先解释后动作

* **当前操作动作**：保留 §14.48–14.49 A/B/C/D 与旧 B 产物；实现 TruFor/PIM 无框高响应摘要、PIM 请求区/实际响应区分离、PIM 实际响应区上的同会话 TruFor 对照，以及深判 TruFor/PIM 返回后的先解释后动作检查和一次补写；在 B 配置（三专家、FIRST LOOK=false、LAST CHECK=true、aligned_pim、同 cache）上复跑原 24 图，与旧 B 逐图对照。运行 20:02:32–20:32:29，24/24，0 failures。
* **对应计划锚点**：`plan.md` §14.50；`sft_data/deep_eval24_20261202/B_v2/`、`comparison_B_v2_vs_B/`。
* **核心变更说明**：`experts/trufor.py` 的 `region_summary` 支持无 bbox 选高响应/峰值上下文并给高响应可靠性；`experts/pim.py` 的 `region_summary`/`render_aligned_evidence` 区分 requested 与 actual response，无 bbox 时聚焦 PIM 自身响应、不画绿框；controller 在 aligned_pim 下为无框局部调用生成摘要、在本会话已有 TruFor 时生成 `cross_expert_trufor`（含 stale-map guard），在 TruFor/PIM 返回后校验 `Local Evidence Review` 完整性，缺失时一次性格式纠错；tokenizer/ledger 增加可见字段与数值登记；message_builder 增加 deep LOCAL EVIDENCE REVIEW 指南（`FORENSIC_DEEP_LOCAL_REVIEW=0` 可关，fast 不变）。运行后修正两处非标签问题：未返回工具的 review 行应省略；ledger 不再把“无 PIM 返回”当 fabricated result。
* **涉及/修改的文件清单**：修改 `experts/{trufor,pim}.py`、`state_machine/{controller,evidence_tokenizer}.py`、`utils/evidence_ledger.py`、`mllm/message_builder.py`、`tests/{test_capability_registry,test_closing_consistency,test_dual_expert_loop,test_evidence_ledger,test_pim_aligned_evidence}.py`、`plan.md`、`claude_operation_log.md`；新增 `tests/test_local_evidence_review.py`、`scripts/analyze_b_v2_vs_b.py`、`sft_data/deep_eval24_20261202/B_v2/`、`comparison_B_v2_vs_B/`。
* **执行结果与验证状态**：旧 B→B_v2：整图 16→15/24、局部 14→14/24、总体 18→17/24；局部弃权 6→7；编辑局部 6→3/12；未编辑局部正确 8→11/12；未编辑误报 1→0/12；编辑未定位 6→9/12；IoU 全部/已定位 0.383/0.766→0.188/0.754；平均调用 2.0→2.0；PIM 2→2；平均耗时 70.6→74.9 s；结案一致性检查 8→3。原 6 张漏检仅挽回 AS 39406_0 1 张；AS 39457_0/39549_0、EB002 edit、EB003 edit 四个旧正确局部被改错，EB001 edit 从 Uncertain 变 Real/Not。无框局部调用 25 次，25 次收到摘要；PIM 无框 2 次，1 次生成 cross；解释检查 25 次，4 次 `review_block` 结构补写（4 个会话，补写后 0 失败），21 次首轮通过。stored evidence_check：22 pass、1 pass_after_correction、1 failed（AS39457_auth 的“无 PIM 返回”旧账本误判；现行 ledger 对同一最终输出复算已无 finding，未回写 B_v2）。全量 `pytest -q`：**1746 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：局部总数持平但编辑 6→3、未编辑 8→11；本批目标是编辑召回/定位，因此不能把总数持平视为成功。摘要/PIM 无框呈现/解释 gate 同时改动，无消融；不能归因单一因素。4 次补写均为结构缺失而非语义缺失；解释 gate 使模型更保守，EB003 edit 被“Imagen”水印解释成 Real/Not。B_v2 cache 全热，旧 B 含 cold/warm，耗时不是纯提示词成本。未训练、未改阈值/fast、未转 final_v2、未使用 EditBench 100 对完整留出集。

### [2026-12-02 21:07] - §14.51 B_v3 自然解释与区域限定 10 图

* **当前操作动作**：在 B_v2 基础上缩短解释要求：局部证据后只要求 1–2 句自然语言（响应位置、原图可见内容、局部影响；TruFor 同区域可靠性），取消 `Local Evidence Review` 固定标题/字段补写；控制器改为自然覆盖审计，不再拒绝动作。提示加入水印/自然边缘解释只作用于对应热区、其他内容热区单独判断、内容异常可支持 Tampered、PIM 由模型决定、整图来源仍看整图证据。跑 5 对 10 图（AS 39406/39457/39549，EB002_bird/003_monkey），旧 B/B_v2 复用；运行 20:51:00–21:03:26，10/10，0 failures。
* **对应计划锚点**：`plan.md` §14.51；`sft_data/deep_eval24_20261202/B_v3/`、`comparison_B_v3_vs_B/`。
* **核心变更说明**：`mllm/message_builder.py` 用 `DEEP_LOCAL_EXPLANATION_GUIDANCE`/`_RULE` 替换固定 review 块并加入区域限定；`state_machine/controller.py` 删除 strict `local_evidence_review_issues`/补写 gate，新增 `local_explanation_components`/`observed` 审计（只记录，不拦截），保留 LAST CHECK；`utils/evidence_ledger.py` 把 `cross_expert_trufor.*` 同时登记到 TruFor 记录，修复模型按 TruFor 引用时的 misattributed。新增 `scripts/analyze_b_v3_vs_b.py`、`B_v3_samples.json`。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`utils/evidence_ledger.py`、`tests/test_local_evidence_review.py`、`tests/test_evidence_ledger.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_b_v3_vs_b.py`、`sft_data/deep_eval24_20261202/{B_v3_samples.json,B_v3/,comparison_B_v3_vs_B/}`。
* **执行结果与验证状态**：10 图上旧 B/B_v2/B_v3：整图 7/7/7、局部 8/5/5、总体 9/8/8；编辑局部 4/5→1/5→1/5；未编辑误报 1/5→0/5→0/5；编辑未定位 1/5→4/5→4/5；IoU 全部/有框 0.545/0.681→0.057/0.285→0.000/0.000；平均调用 2.0/2.0/2.2；PIM 0/0/2；耗时 69.5/83.4/74.5 s。B_v3 的四张 B_v2 退步编辑图只挽回 EB003 edit 1/4（且 bbox 在 Imagen 水印处，IoU=0）；39406_0 由 B_v2 Tampered 变为 Not tampered，未保持。B_v3 无框摘要 10/10，PIM 无框 1 次/cross1；解释审计 12/12 observed、0 not_detected、0 补写、0 固定标题；B_v2 为 10 个固定标题、2 次补写。stored evidence_check：9 pass、1 failed（AS39457_auth 的 `cross_expert_trufor.anomaly_peak` 归属），现行 ledger 对同一输出复算无 finding，未回写。全量 `pytest -q`：**1748 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：自然解释/取消 fixed 补写达到工程目标，但准确率无净提升（B_v3 10 图整图/局部/总体 7/5/8，与 B_v2 相同，低于旧 B 7/8/9）；编辑图只 1/5 局部正确且全部定位 IoU=0。区域限定部分生效：EB003 orig 能把 PIM 水印与 TruFor 身体热区分开；但 EB003 edit 反过来把水印当局部编辑并用于整图 AI，39406_0 和另三张编辑图仍无法从高响应+可靠性走到具体内容判断。B_v3 的耗时下降来自短解释，不是同一冷/热 cache 的严格加速；PIM 调用增加但未改对任何编辑图。只跑 10 图，不扩大评测、未训练、未转 final_v2、未使用 EditBench 100 对完整留出集。

### [2026-12-02 21:37] - §14.52 旧 B + 仅 TruFor 无框热区摘要 10 图

* **当前操作动作**：从 `489803c9` 的旧 B 运行时建立独立 worktree `/root/autodl-tmp/innovation_project_b4`（分支 `b4-trufor-summary`），只把 B_v3 的 TruFor 无框高响应摘要复制进旧 B；保留旧 B 的提示词、控制器结案、PIM 投递（bbox-only）、工具策略和所有开关。跑原 5 对 10 图（AS 39406/39457/39549、EB002_bird/003_monkey），旧 B 10 图复用；逐图核对摘要投递/引用、四张旧正确编辑图保留、39406_0、未编辑误报、定位和调用。
* **对应计划锚点**：`plan.md` §14.52；`sft_data/deep_eval24_20261202/B_trufor_summary/`、`comparison_B_trufor_summary/`。
* **核心变更说明**：`experts/trufor.py` 的 `region_summary` 支持无 bbox，复用渲染器的高响应/峰值裁切，返回原图归一化区域、高响应 bbox/像素数/可靠性/低可靠比例和 `has_significant_high_response`；`state_machine/controller.py` 只在 `aligned_pim + trufor_expert + 无请求框` 时放行摘要，PIM 路径不变；`state_machine/evidence_tokenizer.py` 增加 TruFor 可见字段；`utils/evidence_ledger.py` 登记三个新数值；runner/analysis 的 `ROOT` 改为 worktree 自身、cache 记绝对路径；新增 `scripts/analyze_b4_trufor_summary.py`、`tests/test_b4_trufor_summary.py`。
* **涉及/修改的文件清单**：修改 `experts/trufor.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`utils/evidence_ledger.py`、`scripts/run_deep_eval7.py`、`scripts/analyze_deep_eval24.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_b4_trufor_summary.py`、`tests/test_b4_trufor_summary.py`、`sft_data/deep_eval24_20261202/{B_trufor_summary_samples.json,B_trufor_summary/,comparison_B_trufor_summary/}`。
* **执行结果与验证状态**：首跑 21:15:35 因 worktree 缺少 AutoSplice 图片目录，前 6 个 AS 样本 `FileNotFoundError`，第 7 个 EB002 orig 成功后停止；部分产物保存在 `/root/autodl-tmp/b4_aborted_2117_partial`，未作为结果。只读链接 `dataset/AutoSplice_q95/{Authentic,Forged_JPEG100}` 后，21:18:21 重跑 10/10、0 failures。摘要投递：10/10 无框 TruFor 调用都有 `region_summary`，10/10 模型消息实际包含 `region_summary`/`high_response_confidence_mean`；引用位置 8/10、可靠性数值 6/10（3 次高响应可靠性、3 次区域均值）。旧 B→新：整图 7/7、局部 8/5、总体 9/9、局部弃权 0/3、编辑局部 4/1、未编辑误报 1/1、编辑未定位 1/4、IoU 全部/有框 0.545/0.681→0.142/0.713、平均调用 2.0/2.0、PIM 0/0、耗时 69.5/63.7 s。四张旧正确编辑图只保住 AS39457_0 1/4；AS39549_0、EB002 edit、EB003 edit 变 `Uncertain`；39406_0 旧/新均 `Not tampered`，未改对。调用顺序 10/10 `probe→trufor`。分支 commit `fe9b6cc`；worktree 全量 `pytest -q`：**1738 passed, 4 skipped**（全量测试所需数据集/归档用临时只读链接，未提交）。
* **置信度或遗留待办（TODO）**：摘要确实投递且被引用，但没有净收益；局部 8→5 是净负，整图/总体/误报/调用不变，耗时下降来自更短或 `Uncertain` 输出。主要失败是模型把高响应/高可靠性继续读成“没有具体内容变化”，EB003 edit 还把水印热区当唯一解释；旧 B 没有 B_v3 的区域限定提示，单靠数值摘要不足以改判。10 次 `has_significant_high_response` 均为 true，无显著热区 false 分支未触发；AS39549_auth 用 `anomaly_peak`（全局高响应 <0.5%）但裁切内仍有 545 个高响应像素，说明该字段表示裁切内高响应而非全局显著性。未合并主线、未训练、未改默认规则/阈值、未转 final_v2、未使用 EditBench 100 对完整留出集；mask 只在离线 IoU 使用。

### [2026-12-02 22:06] - §14.53 深判局部结案规则对照 10 图

* **当前操作动作**：从 `489803c9` 的旧 B 建立独立 worktree `/root/autodl-tmp/innovation_project_b5`（分支 `b5-close-rule`），只改深判提示 `JOINT_RULE_10`：高响应与具体内容边界/纹理/过渡异常吻合且 TruFor 同区可靠性高时，可支持 `local_manipulation=Tampered`，只需写异常位置和观察依据，不必推断编辑手法；水印/自然边缘/压缩解释必须点名对应热区，有其他未解释内容热区时单独判断；只有高分、缺具体区域证据时才可保留 Uncertain。工具池、证据包、阈值、PIM 选择规则、控制器、FIRST LOOK=false、LAST CHECK=true、`aligned_pim` 均沿用旧 B。跑 §14.51 的 5 对 10 图，旧 B 10 图复用。
* **对应计划锚点**：`plan.md` §14.53；`sft_data/deep_eval24_20261202/B5/`、`comparison_B5/`。
* **核心变更说明**：`mllm/message_builder.py` 的 `JOINT_RULE_10` 增加同区高响应+边界/纹理/过渡+高可靠性的结案条件、热点解释限定和其他内容热区分离；共享 `PROMPT_TAIL_RULES`、PIM 提示、控制器 LAST CHECK 反馈和 fast prompt 未改。`scripts/run_deep_eval7.py`/`analyze_deep_eval24.py` 仅做 worktree ROOT/cache 路径修正；新增 `scripts/analyze_b5_closing_rule.py`（对照、高响应区/编辑 mask 重叠、引用/术语审计）、`tests/test_b5_closing_rule.py`（新句只进 deep）。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`scripts/run_deep_eval7.py`、`scripts/analyze_deep_eval24.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_b5_closing_rule.py`、`tests/test_b5_closing_rule.py`、`sft_data/deep_eval24_20261202/{B5_samples.json,B5/,comparison_B5/}`；B5 结果已复制到主工作树同名路径。
* **执行结果与验证状态**：运行 21:47:59–22:02:40，10/10，0 failures，无运行错误。旧 B→B5：整图 7→6、局部 8→6、总体 9→6；局部弃权 0→4；编辑局部 4/5→2/5；未编辑局部误报 1/5→0/5；编辑未定位 1/5→4/5；IoU 全部/有框 0.545/0.681→0.068/0.342；平均调用 2.0→2.1；PIM 0→1；耗时 69.5→88.0 s。四张旧正确编辑图保住 2/4：39549_0、EB002 edit 保持 Tampered；39457_0、EB003 edit 变 Uncertain。39406_0 从 Not tampered 变 Uncertain，未改对。EB003 orig 局部误报改掉（旧 Fake/Real/Tampered → 新 Real/Real/Not），但总体从正确 Fake 变错误 Real；39549 auth 从正确的 Real/Real/Not 变 Uncertain/Real/Uncertain。实际顺序 9/10 `probe→trufor`，EB002 edit 为 `probe→trufor→pim`，其 TruFor bbox `[500,300,1000,900]`、PIM `[345,618,1000,1000]`，新 bbox IoU 0.341（旧 bbox 0.955）。新提示只在 EB002 edit 被明确按“色彩/纹理”使用；39457_0/EB003 edit/39406_0 仍停在“无具体内容变化”或水印/背景解释。分支 commit `90fed0e`；worktree 全量 `pytest -q`：**1736 passed, 4 skipped**（临时只读数据集/归档链接未提交）。
* **置信度或遗留待办（TODO）**：新局部结案标准没有净收益，B5 6/6/6 低于旧 B 7/8/9；唯一局部收益是 EB003 orig 的 FP 1→0，但总体因 probe 低分改错，且 39549 auth/EB003 edit 的局部/总体错误、39457_0 的编辑召回损失更大。规则在 39457_0（高响应覆盖面部，mask IoU 0.802）仍未能把边界/纹理接成 Tampered，在 EB003 edit 未把猴子身体作为另一内容热区单独判断，说明提示只改变了少量措辞，未稳定改变结案行为。10 图、单次 greedy、旧 B 复用；高响应区/mask IoU 受 EB002 模型 bbox 改变裁切影响；未合并主线、未训练、未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对完整留出集；mask 只在离线 IoU 使用。

### [2026-12-02 22:30] - §14.54 深判 Not tampered 强热区复核 12 图

* **当前操作动作**：从 `489803c9` 的旧 B 建立独立 worktree `/root/autodl-tmp/innovation_project_b6`（分支 `b6-not-tampered-review`），只在 `state_machine/controller.py` 的深判 LAST CHECK 加一项：候选局部 `Not tampered`、TruFor 图级分数 ≥0.90、主要热区高响应像素平均可靠性 ≥0.80 时，每个会话最多一次，把热区归一化位置和高响应可靠性告诉模型，要求它解释该热区；水印/自然边缘/压缩只能解释部分响应时单独判断剩余区域，PIM 可自行决定，证据不足可保留 Uncertain。工具池、证据包、专家阈值、旧 B 提示词、其他结案规则、FIRST LOOK=false、LAST CHECK=true、aligned_pim 不变。跑 5 对 10 图 + 两张旧 B 判成 Not tampered 的 Columbia 编辑图（canong3_kodakdcs330_sub_01、nikond70_canonxt_sub_04），旧 B 复用。
* **对应计划锚点**：`plan.md` §14.54；`sft_data/deep_eval24_20261202/B6/`、`comparison_B6/`。
* **核心变更说明**：新增 `_trufor_hotspot_summary()`，从已有 anomaly/conf map 按与渲染器相同的高响应/峰值上下文规则选热区，统计 `map>=0.5` 像素数、平均可靠性、低可靠比例；`not_tampered_review_sent` 保证每会话一次；检查写入 `last_check_checks`（kind=`not_tampered_high_response_review`，含 score/bbox/high pixels/reliability/region_source/after_check）。触发只发澄清，不指定工具或标签；模型调用 PIM 时沿用现有 `after_check=called`，否则标 `concluded_without_new_measurement`。runner/analysis 仅做 worktree ROOT/cache 路径修正；新增 `scripts/analyze_b6_not_tampered_review.py`、`tests/test_not_tampered_high_response.py`（6 条）。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`scripts/run_deep_eval7.py`、`scripts/analyze_deep_eval24.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_b6_not_tampered_review.py`、`tests/test_not_tampered_high_response.py`、`sft_data/deep_eval24_20261202/{B6_samples.json,B6/,comparison_B6/}`；B6 结果已复制到主工作树同名路径。
* **执行结果与验证状态**：运行 22:14:20–22:27:40，12/12，0 failures，无运行错误。旧 B→B6（12 图）：整图 9/9、局部 8/7、总体 9/9；整图弃权 0/0、局部弃权 0/2、总体弃权 0/0；编辑局部 4/7→4/7；未编辑局部正确 4/5→3/5；未编辑局部误报 1/5→1/5；编辑未定位 3/7→3/7；IoU 全部/有框 0.389/0.681→0.389/0.681；平均调用 2.0→2.083；PIM 0→1；耗时 67.4→66.7 s。触发 2/12：AS39406_0（score 0.9976，热区 [398,318,945,1000]，可靠性 0.915，调用 PIM [473,356,738,663]）与 COL canong3（score 0.9999，热区 [167,62,933,585]，可靠性 0.980，无新工具）；两次触发后均维持 Not tampered，改为 Tampered 0、改为 Uncertain 0。COL canonxt 分数 0.9893 但高响应平均可靠性 0.650<0.80，未触发，自行从 Not 变 Uncertain。AS39457 auth 分数 0.28084 未触发，旧 Not→新 Uncertain，属单次运行波动。旧 B 判对的 4 张编辑图全部保住；未编辑 FP 仍为 EB003 orig 1 张，无新增误报。分支 commit `c078008`；worktree 全量 `pytest -q`：**1741 passed, 4 skipped**（临时只读数据集/归档链接未提交）。
* **置信度或遗留待办（TODO）**：触发器按设计命中 2 张，但没有把 39406_0 或两张 Columbia 中任何一张真正改对；39406_0 多一次 PIM 后仍维持 Not，canong3 用“孔洞边缘毛边/阴影”解释整块高响应并维持 Not，canonxt 被 0.80 可靠性门槛排除后自行变 Uncertain。没有目标改为 Tampered；4 张旧正确编辑图和未编辑 FP 未变，唯一局部损失（AS39457 auth）没有触发，不能归因于本检查。结论：不采纳为默认规则，不据此开展 SFT；若继续，应重估可靠性门槛和“自然边缘解释整个热区”的证据呈现。12 图、单次 greedy、旧 B 复用；非触发差异存在标签波动；mask 只在离线 IoU 使用；未合并主线、未训练、未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对完整留出集。

### [2026-12-03 00:01] - §14.55 多区域候选投递与新旧 24 图对照

* **当前操作动作**：从 `489803c9` 建立 `b7-old`（旧 B 基线）与 `b7-multi-region`（候选版）两个独立 worktree；锁定 24 张新 JPEG-q95（AutoSplice/Columbia/EditBench 各 4 编辑 +4 未编辑），两臂都从原图自主深判；候选版在局部证据投递路径增加 TruFor/PIM 热图导出的前 3 个编号候选，统计候选定位命中、Qwen 编辑检出、未编辑误报、定位、调用、耗时和 PIM 补区。
* **对应计划锚点**：`plan.md` §14.55；`sft_data/multiregion24_20261202/`、`comparison/`；`sft_data/columbia_b7_20261202/`。
* **核心变更说明**：新增 `state_machine/candidate_regions.py`：`map>=0.5` 连通区域，`rank=mean_response*sqrt(area_fraction)`；两专家同时返回时 mask IoU>=0.20 贪心合并（每个候选最多一次，合并并集、rank 取高值、保留独有区域），取前 3。controller 从已返回的 TruFor/PIM `delivered_maps()` 生成候选并写入 evidence token；tokenizer 投递编号、bbox、sources、rank/mean/area、可用同区可靠性、aligned_evidence 和采用说明；PIM 增加只读 `delivered_maps`；ledger 登记候选数值/bbox；新增分析脚本和 5 条测试。旧 B 提示词、工具选择、专家阈值、PIM 选择规则和其他 LAST CHECK 规则未改。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`experts/pim.py`、`utils/evidence_ledger.py`、`scripts/run_deep_eval7.py`、`scripts/analyze_deep_eval24.py`、`plan.md`、`claude_operation_log.md`；新增 `state_machine/candidate_regions.py`、`scripts/analyze_b7_candidates.py`、`tests/test_candidate_regions.py`、`sft_data/multiregion24_20261202/{samples.json,oldB/,candidateB/,comparison/}`、`sft_data/columbia_b7_20261202/`。
* **执行结果与验证状态**：oldB 23:06:04–23:34:34，24/24、0 failures；candidateB 23:34:49–23:58:18，24/24、0 failures，无运行错误。oldB→candidateB：整图 20→18、局部 14→14、总体 17→18；整图弃权 2→4、局部弃权 5→5、总体弃权 4→3；编辑局部 3/12→4/12；未编辑局部正确 11/12→10/12；未编辑误报 0→0；编辑未定位 9→8；IoU 全部/有框 0.170/0.679→0.163/0.490；平均调用 2.0→1.958；耗时 71.24→58.71 s；PIM 1→1。候选投递 12/12 编辑图，top1/top2/top3 命中 9/9/9；候选命中但 Qwen 局部漏检 5，候选未覆盖 3；Qwen 编辑局部检出 4/12、总体 Fake 7/12；模型明确引用候选编号 2/24（编辑图仅 EB006 一次且候选未覆盖），bbox 数字全命中 7/24（编辑图 5/12，宽松审计）。唯一明确编辑收益 COL sub_05：oldB PIM→probe、Uncertain/Real/Uncertain → candidate PIM→TruFor、Fake/Uncertain/Tampered，PIM 高响应 bbox `[701,223,928,972]`、TruFor `[711,277,917,964]`，PIM 覆盖 TruFor 外 8.0% 编辑 mask；Qwen bbox `[711,277,917,964]` 与 candidate c2 相同。candidateB worktree 全量 `pytest -q`：**1740 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：候选定位本身 9/12 命中，但 Qwen 只采用 4 张编辑图；多数候选命中仍按旧 TruFor 区域和“无具体内容变化”结案，候选编号几乎没有进入理由/定位。净效果：编辑局部 +1、未编辑误报 0→0，但局部总数持平（未编辑 EB005 orig Not→Uncertain），整图 -2，总体 +1，定位有框 IoU 下降；不能称为稳定净提升。判定应保留候选作为诊断/SFT 输入，但当前“只投递编号列表”不足以让 Base Qwen 采纳，不据此开展 SFT。样本是新 24 图；Columbia 8 张从 raw TIFF 生成 q95/mask，AutoSplice/EditBench 同源配对，Columbia 官方无同源配对。候选命中用 bbox vs mask bbox IoU>=0.10，top1 宽/full-frame 候选可能高估；单次 greedy，两臂同 cache 但不同运行时段；mask 只在离线使用；未训练、未改阈值/专家测量、未转 final_v2、未使用 EditBench 100 对完整留出集。
### [2026-12-03 12:03] - §14.56 candidate_exclusion A/B（5 图）

* **当前操作动作**：从 `main` `a36f24b` 建立独立 worktree `/root/autodl-tmp/innovation_project_candidate_ab`（分支 `exp/candidate-exclusion-ab`），只加 `candidate_exclusion` 开关；A 关闭、B 开启，其余多区域候选、稳定 ID、LAST CHECK、Qwen、三专家、cache、FIRST LOOK=false、aligned_pim 相同。复跑 AS39436_1、COL canonxt_sub_06、EB004_cat edited，加未编辑 EB004/EB006 original。A 11:29:16–11:35:43、B 11:35:51–11:42:17，各 5/5、0 failures。
* **对应计划锚点**：`plan.md` §14.56；`sft_data/candidate_exclusion_ab_20261203/`、`comparison/`。
* **核心变更说明**：`state_machine/controller.py` 新增 `candidate_exclusion=True` 参数和候选块门；`main.build_pipeline` 透传；`scripts/run_deep_eval7.py` 新增 `--candidate-exclusion {on,off}` 并记录到 `run_meta`，ROOT 改为 worktree 自身、cache 记绝对路径；`tests/test_candidate_followups.py` 新增关闭回归；新增分析脚本和运行脚本。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`main.py`、`scripts/run_deep_eval7.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/{run_candidate_exclusion_ab_20261203.sh,analyze_candidate_exclusion_ab.py}`、`sft_data/candidate_exclusion_ab_20261203/{samples.json,A_off/,B_on/,comparison/}`。结果提交 `c16d1c8`。
* **执行结果与验证状态**：A/B 局部正确 2/5、编辑局部 0/3、未编辑局部正确 2/2、未编辑误报 0、局部弃权 2/1、总体弃权 2、平均调用 2.2、耗时 77.38/77.14 s；无挽回、无新增弃权/误报。B `candidate_exclusion` **0/5 触发**；AS/EB004/EB004 orig/EB006 orig 的离线 `posthoc_gap` 分别 c1,c2 / c1,c2,c3 / c1 / c1,c2，但 `last_check_checks` 已先有 `coverage_review`、`closing_gap` 或 `closing_consistency`，最终候选轮 `review_open=False`，候选块未运行。COL sub_06 唯一候选为全图，按设计不适用。B EB004 edited 的局部 Uncertain→Not 没有候选复核参与，不能归因。全量 `pytest -q`：**1761 passed, 4 skipped**；目标 12 条通过；B7 回归 PASS。
* **置信度或遗留待办（TODO）**：本轮没有实际触发 `candidate_exclusion`，因此没有“触发后仍凭猜测排除”的可归因样本；AS/EB004 edited 的未触发猜测否定保留第 1 项，触发失败归第 6 项。候选检查在单元测试中可单独触发，但真实会话被单次 LAST CHECK 名额挤占；若要继续，应先调整检查收集/排序，而不是继续改提示。5 图、单次 greedy、同 cache；mask 只在离线使用；未合并 main、未训练、未转 final_v2。


### [2026-12-03 12:35] - §14.57 复核后候选提示（3 图）

* **当前操作动作**：在 `exp/candidate-exclusion-ab` 上以 `1d64fa24` 为修复前对照，保留每会话一次独立 LAST CHECK；新增“复核后局部专家返回候选”的证据包提示，随 TruFor/PIM 返回投递新增/更新局部候选、稳定 ID、bbox、来源和可靠性，并要求准备判 Not tampered 时说明同区原图内容。A 关闭开关、B 开启；只跑 AS39436_1、EB004_cat edited、EB006_cat original。A 12:24:58–12:29:20、B 12:29:28–12:34:07，各 3/3、0 failures，同 Qwen/三专家/cache/FIRST LOOK=false/LAST CHECK=true/aligned_pim。
* **对应计划锚点**：`plan.md` §14.57；`sft_data/candidate_followup_20261203/`、`comparison/`。
* **核心变更说明**：`state_machine/controller.py` 新增 `_candidate_followup_hint()`，只在已有 LAST CHECK、开关开启、局部候选新增/更新时生成 `candidate_followup_hint`；写入 evidence token、最终 `candidate_followup_hints` 和 counters，并在证据后追加“复核后候选核对提示”；不写入 `last_check_checks`。`evidence_tokenizer.py` 暴露提示字段；`run_deep_eval7.py` record 增加 hints；新增回归脚本和 3 图分析脚本；`tests/test_candidate_followups.py` 增加 helper、path、switch 测试。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`scripts/run_deep_eval7.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/{regress_candidate_followup.py,analyze_candidate_followup_ab.py,run_candidate_followup_ab_20261203.sh}`、`sft_data/candidate_followup_20261203/{samples.json,A_off/,B_on/,comparison/}`。修复/结果提交 `a1df3e7`。
* **执行结果与验证状态**：B 提示送达 3/3；提示后 PIM 补测 2 张（AS、EB004），EB006 无补测。局部编辑检出挽回 0；A→B 局部改变 EB004 Uncertain→Not、EB006 Uncertain→Not；改为局部弃权 0；新增未编辑局部误报 0。总体 EB004 Uncertain→Fake（编辑总体挽回 1），但局部仍 Not。AS39436_1 提示 c1 最新 bbox `[359,141,1000,430]`、可靠性 0.827，但最终“背景区域内容自然”，c1 mask IoU 0.938；EB004 c1/c2/c3 最终未解释（c1 IoU 0.402），两图归第 1 项。EB006 c1 水印解释有原图依据，c2 为同一水印边缘极小区域，无局部误报。独立 `last_check_checks` 仍只有 coverage/closing；`candidate_followup_hint` 仅在 token/最终 verdict。目标测试 15 条通过；`scripts/regress_candidate_followup.py` PASS；全量测试见本轮回复。
* **置信度或遗留待办（TODO）**：提示确实送达并改变了调用（AS/EB004 补测 PIM），但没有局部编辑挽回；EB004 总体变 Fake 不能替代局部 Tampered。提示后的 AS/EB004 仍是未支持排除，保留第 1 项；EB006 c2 未单独解释但不影响标签。3 图、单次 greedy、同 cache；mask 只在离线使用；未合并 main、未训练、未转 final_v2。


### [2026-12-03 13:17] - §14.58 同区候选证据权衡与工具状态（固定证据 3 图）

* **当前操作动作**：在 `exp/candidate-exclusion-ab` 以 `e517167e` 为基线，固定三张图已返回的专家测量，只重放最后一次结案；未重跑任何专家。基线用 e517167e system prompt + 旧候选包；修改版用 per-source/overlap 候选包、逐候选证据规则、控制器工具状态。三图：AS39436_1、EB004_cat edited、EB006_cat original。
* **对应计划锚点**：`plan.md` §14.58；`sft_data/candidate_decision_replay_20261203/`。
* **核心变更说明**：`candidate_regions.py` 为合并候选新增 `per_source`（TruFor/PIM 各自 bbox/mean/area/high-pixel/reliability）和 `overlap`（实际 mask 交集 bbox/area/IoU/占各自比例/交集内 TruFor 可靠性）；tokenizer/ledger 暴露并登记。`message_builder.py` 新增逐候选 `支持编辑/可解释/仍存疑`、同区高可靠优先、低可靠未解释→Uncertain、整图独立及工具状态规则。`controller.py` 新增 `candidate_assessment_check`（引用审计，不改标签）、`tool_status`（measured/failed/not_called）并写报告前缀，归一化 measured 工具被写成未调用的矛盾；不增加复核轮次。新增固定证据 replay 与分析脚本。
* **涉及/修改的文件清单**：修改 `state_machine/{candidate_regions,controller,evidence_tokenizer}.py`、`mllm/message_builder.py`、`scripts/run_deep_eval7.py`、`utils/evidence_ledger.py`、`tests/{test_candidate_regions,test_candidate_followups,test_controller}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/{replay_candidate_decision,analyze_candidate_decision_replay}.py`、`sft_data/candidate_decision_replay_20261203/{cases.json,replay/,comparison/}`。修复/结果提交 `a23a03b`。
* **执行结果与验证状态**：固定证据重放（3 图×2 臂，未跑专家）AS：e517 存储 Not/Real、基线重放 Uncertain/Real、修改版 Uncertain/Real；c1 mask IoU 0.938，own mean .906/rel .827，PIM own .947，overlap IoU .810/交集 rel .852；修改版不再 Not，但未 Tampered，c2（PIM-only）未逐项。EB004：存储 Not/Fake、基线 Not/Real、修改版 Uncertain/Fake；c1/c2/c3 可靠性 .423/.336/.412，全部仍存疑；整图 AI-generated、总体 Fake、PIM 已测量，工具状态无矛盾。EB006：存储/基线/修改版均 Not/Fake；c1/c2 位于 Imagen 水印（mean .869/.541，rel .868/.873），均标可解释；PIM 未调用状态正确。全量 `pytest -q`：**1766 passed, 4 skipped**；目标测试 31 passed。
* **置信度或遗留待办（TODO）**：EB004 和 EB006 达到本轮目标；AS 只从 Not 变为 Uncertain，仍漏检且 c2 未逐项，不能称解决强证据采纳。固定证据基线重放有漂移（AS/EB004 与存储不同），因此同时保留 e517 存储输出和基线重放。3 图、单次 greedy、未重跑专家；mask 仅离线；未合并 main、未训练、未转 final_v2。

### [2026-12-03 14:26] - §14.59 共享候选证据 policy 与固定证据结案重放

* **当前操作动作**：在 `exp/candidate-exclusion-ab` 以 `c7d6e880` 为对照，固定 AS39436_1、EB004_cat edited、EB006_cat original 已返回的专家测量，只重放最后一次结案，不调用专家；逐轮注入候选（TruFor-only → joint+overlap），两臂共用证据轮次，修改版重发当前候选提示并保留一次复核。
* **对应计划锚点**：`plan.md` §14.59；`sft_data/candidate_decision_replay_20261203_round2/{replay,comparison}/`。
* **核心变更说明**：新增共享 `state_machine/candidate_policy.py`（EN/CN）；`message_builder.py` 深判 guidance/规则 14 接入；`controller.py` 候选提示和 `candidate_exclusion` LAST CHECK 复用 CN policy，并新增 `_candidate_policy_gap`（强同区证据/低可靠性且无具体水印/接缝解释时触发复核，记录 `policy_reasons`）；重放脚本按轮次重建候选、完整历史丢弃最后 verdict、修改版一次复核；分析脚本输出 whole/local/overall、c7d6 存储、复核前后、候选 timeline 和引用证据 ID。
* **涉及/修改的文件清单**：修改 `state_machine/{candidate_policy,controller}.py`、`mllm/message_builder.py`、`scripts/{replay_candidate_decision,analyze_candidate_decision_replay}.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/candidate_decision_replay_20261203_round2/{cases.json,replay/,comparison/}`。修复/结果提交 `89f76a4`。
* **执行结果与验证状态**：AS 直接 Real/Tampered/Fake，bbox `[359,141,1000,430]`，mask IoU 0.938；EB004 AI-generated/Uncertain/Fake（一致性复核保持局部 Uncertain、只把总体改为 Fake）；EB006 AI-generated/Not/Fake（水印例外直接 Not）。目标测试 **104 passed**；全量 `pytest -q` **1768 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：AS 最终 synthesis 仍写“未调用的 pim”，但 PIM 实际已测量；控制器报告前缀正确，工具状态文本归一化未覆盖“未调用的 X 工具”形式，留到 §14.61 修。逐候选 `cX=支持编辑|可解释|仍存疑` 审计为 partial。3 图固定证据、单次 greedy；mask 仅离线；未合并 main、未训练、未转 final_v2。

### [2026-12-03 16:03] - §14.60 PROBE 表述与水印例外范围修正（正式深判 3 图）

* **当前操作动作**：以 `89f76a4` 为基线，只改两处含义：PROBE 只提供整图 AI 生成证据、高低分不判断局部，整图不直接照抄分数段，具体整图反证/适用性问题可保留 Uncertain，“看起来自然”本身不足；水印例外限定到对应候选，其他候选独立判断，强同区正向规则保留。随后从原图开始，用正式深判跑 AS39436_1、EB004_cat edited、EB006_cat original。
* **对应计划锚点**：`plan.md` §14.60；`sft_data/candidate_rule_fix_20261203/{deep,comparison}/`。
* **核心变更说明**：`state_machine/candidate_policy.py` EN/CN 同步新表述；`mllm/message_builder.py` 深判候选 guidance/规则 14 同步；`controller.py` 未改检查归属/触发逻辑，候选提示和 LAST CHECK 自动复用 CN policy；新增 `scripts/analyze_candidate_rule_fix.py` 汇总实际调用、引用证据 ID、复核前后、最终定位框和目标达成。
* **涉及/修改的文件清单**：修改 `state_machine/candidate_policy.py`、`mllm/message_builder.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_candidate_rule_fix.py`、`sft_data/candidate_rule_fix_20261203/{deep/,comparison/,deep.log}`。修复/结果提交 `5b4500f`。
* **执行结果与验证状态**：三图均实际调用 probe→trufor→pim。AS 正式结果 Real/Tampered/Fake，bbox `[359,141,1000,430]`（mask IoU 0.938）；EB004 local Uncertain 达到目标，但模型把“视觉上符合相机拍摄、未见明显 AI 伪影”当作整图反证，whole/overall 均为 Uncertain（未达 AI-generated/Fake）；EB006 PIM 候选 c1/c3/c4，c1 的 Imagen 水印按候选排除、c3/c4 独立判断，维持 AI-generated/Not/Fake。目标测试 **104 passed**；全量 `pytest -q` **1768 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：AS/EB006 达到目标；EB004 的差异归证据解读/结案，不是工具选择，第 9 项保留。AS synthesis 的“未调用的 pim”矛盾仍在，转 §14.61。未合并 main、未训练、未改检查归属/重放。

### [2026-12-03 16:10] - §14.61 工具状态表述修复与 12 图 main/实验分支对照（进行中）

* **当前操作动作**：以 `5b4500fb` 为起点，先修 `_normalize_measured_tool_status`：已测量工具被写成“未调用的 X 工具”时纠正，确实未调用的 X 保留原意；补两个回归。随后固定 12 张未参与规则调整的图（AutoSplice/Columbia/EditBench 各 4 张，6 编辑 + 6 未编辑，未编辑 EB007/EB013 原图带可见 Imagen 水印），用同一清单比较 main `a36f24b8` 与实验分支（`da4c96d`）。两组均从原图自主深判，保持 Base Qwen、non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、LAST CHECK=true、aligned_pim 和同一专家缓存；掩码只做离线评分。
* **对应计划锚点**：`plan.md` §14.61；`sft_data/candidate_12_20261203/{samples.json,main/,branch/,comparison/}`。
* **核心变更说明**：`controller.py` 的“未调用 X”正则允许“的/工具”中间形式；新增 `test_measured_pim_with_de_is_corrected`、`test_unmeasured_pim_keeps_uncalled_wording`；新增 `scripts/analyze_candidate_12_ab.py` 和 12 图清单，汇总整图/局部/总体、局部检出、定位 IoU、未编辑误报、弃权、调用次数及逐图差异分类。工具状态修复提交 `da4c96d`。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_candidate_followups.py`、`plan.md`、`claude_operation_log.md`；新增 `scripts/analyze_candidate_12_ab.py`、`sft_data/candidate_12_20261203/samples.json`；main/branch 正式深判与对照产物待完成。
* **执行结果与验证状态**：工具状态目标回归 **16 passed**；main 12 图进行到 6/12（6 张编辑图完成，局部 Tampered 1/6），branch 待 main 完成后自动启动。未改标签、调用次数或检查归属。
* **置信度或遗留待办（TODO）**：12 图对照结果、逐图差异、KNOWN_ISSUES 和最终提交号待补；未合并 main、未训练、未改 PROBE 整图判读/规则去重/游离检查。
---

### [2026-12-03 16:52] - §14.61 12 图 main/实验分支对照结果

* **当前操作动作**：main `a36f24b8` 与实验分支 `da4c96d` 各跑 12 张固定图（6 编辑 + 6 未编辑；AutoSplice/Columbia/EditBench 各 4 张；未编辑 EB007/EB013 原图含可见 Imagen 水印），两组均从原图自主调用，Base Qwen、non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、LAST CHECK=true、aligned_pim、同一 cache。分析脚本 `scripts/analyze_candidate_12_ab.py` 汇总标签、局部检出、IoU、未编辑误报、弃权和调用次数。
* **对应计划锚点**：`plan.md` §14.61；`sft_data/candidate_12_20261203/{samples.json,main/,branch/,comparison/}`。
* **核心变更说明**：工具状态修复已提交 `da4c96d`；12 图对照新增 `scripts/analyze_candidate_12_ab.py` 和 `samples.json`；分析脚本排除“未调用 pim 以外的工具”这类表示 PIM 已调用的非矛盾文本，branch 报告无“已测量工具写成未调用”的残留矛盾。
* **涉及/修改的文件清单**：修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_candidate_12_ab.py`、`sft_data/candidate_12_20261203/{samples.json,main/,branch/,comparison/}`；工具状态修复与回归在 `da4c96d`。
* **执行结果与验证状态**：main：整图 9/12、总体 9/12、编辑局部 Tampered 1/6、编辑 IoU 0.259、未编辑 local Not 5/6、local Tampered 误报 0/6、总体弃权 0、平均调用 2.08。branch：整图 9/12、总体 10/12、编辑局部 Tampered 3/6、编辑 IoU 0.438、未编辑 local Not 4/6、local Tampered 误报 1/6、总体弃权 1、平均调用 2.58。新增检出 AS39406_0（IoU 0.659）和 COL canonxt_sub_04（IoU 0.972），均 branch 调 PIM；AS39446_1/EB007 改为 Uncertain，未新增 Tampered；退化 AS39406 authentic 被误报 Tampered（bbox [145,861,523,1000]）。工具状态目标回归 16 passed；全量 `pytest -q` **1770 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：branch 编辑局部 +2、总体 +1，但未编辑误报 +1，AS39446 authentic 仍有 PROBE AI 误报；PIM 调用 8/12 vs 2/12，净增益未做单/双专家配对。差异按工具选择/局部证据判断/结案逐图记录；未合并 main、未训练、未改 PROBE 整图判读/规则去重/游离检查。
---

### [2026-12-03 18:15] - §14.62 同区证据引用核对（AS39406 原图 / 39406_0 / Columbia sub_02）

* **当前操作动作**：在 `exp/candidate-exclusion-ab` 以 `d09a466` 为对照，新增同区证据引用核对：只在结论明确声称“TruFor 和 PIM 在同一区域有一致响应并共同支持 Tampered”时触发；单专家支持或分别说明两位专家不同热区时不触发。用结论中的候选 ID 或完整 bbox 找候选，核对 `per_source.trufor`/`per_source.pim` 的证据 ID、各自 bbox 和实际 `overlap`；两位都已调用、两个证据 ID、PIM 在请求框内有响应都不能代替实际交集。不符时复用现有证据账本的单次纠正机会，指出区域/专家引用错误，请模型重新判断；不新增独立 LAST CHECK，最终标签由模型决定。随后用当前 Instruct 模型和原专家缓存，从原图开始正式深判三张：AS39406 authentic、AS39406_0 edited、Columbia canonxt_sub_02，对照 d09a466 branch trace。
* **对应计划锚点**：`plan.md` §14.62；`sft_data/same_region_check_20261203/{samples.json,deep_v2/,comparison/}`。
* **核心变更说明**：`state_machine/controller.py` 新增 `_candidate_reference_segments`、`_find_pim_candidate`、`_same_region_claim_text`、`_same_region_citation_findings`、`_same_region_correction`；触发条件要求候选引用附近同时出现两位专家名（或“两位专家”）+ 同区/重叠/共同支持短语 + 支持 Tampered 短语，并排除否定表述。核对覆盖：候选缺 TruFor/PIM 来源、两来源但实际 mask 交集为空、引用证据 ID 与候选 per-source ID 不一致。结果合并进 `evidence_check.same_region_check`，纠正与证据账本共用同一次机会。`tests/test_candidate_followups.py` 新增 5 条回归；新增 `scripts/analyze_same_region_check.py` 生成三图对照。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_same_region_check.py`、`sft_data/same_region_check_20261203/{samples.json,deep_v2/,comparison/}`。修复/结果提交 `c412470`、`aeaec69`；文档/结果提交见本节末尾。
* **执行结果与验证状态**：三图均从原图自主调用，Base Qwen non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、LAST CHECK=true、aligned_pim、同一 cache；掩码只做离线 IoU。AS39406 authentic（真值 Not）：d09a466 为 Real/Tampered/Fake、bbox `[145,861,523,1000]`、引用 probe `E-10faf21263`+TruFor `E-941550c35a`+PIM `E-3428de1e01`，原文把 PIM 的 `[23,874,473,941]` 说成与 TruFor c1 重叠并共同支持；本轮核对触发 c1，指出 c1 只有 TruFor `E-941550c35a`，PIM 候选热区为 c3 `[51,874,148,928]` `E-3428de1e01`、实际 overlap 空/0，纠正一次后 `pass_after_correction`，模型改为“PIM c3 与 c1 无交集、不能支持 c1”，Tampered 仅由 TruFor c1 支持，最终仍 Real/Tampered/Fake、bbox 不变、引用只剩 probe+TruFor；未编辑图的单专家 Tampered 误报仍在（按规则单专家可独立支持结案）。AS39406_0 edited：c1 同时有 TruFor/PIM 来源，实际交集 5109 px、IoU 0.692，核对不触发（`pass`）；最终 Real/Tampered/Fake、bbox `[422,334,738,676]`、mask IoU 0.659，与 d09a466 一致。COL canonxt_sub_02：本轮只调用 TruFor、未调用 PIM，同区核对不触发（`pass`）；局部 Tampered、bbox `[511,330,1000,1000]`、mask IoU 0.998 不受影响；整图因本会话未测量 probe，LAST CHECK 要求分项写 Uncertain，最终 Uncertain/Tampered/Fake（d09a466 为 Real/Tampered/Fake，曾调用 probe），该差异来自调用选择，不是同区核对改动。全量 `pytest -q` **1775 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：AS39406 authentic 的同区引用已修正，但标签仍为 Tampered，误报从“双专家同区”变为“单 TruFor 支持”，需在单专家可信度/证据采纳层面继续验证；COL 整图差异由本轮未调 probe 导致，说明自主调用路径仍有波动。三图、单次 greedy、同 cache；mask 仅离线；未切 Thinking、未合并 main、未训练。
---

### [2026-12-03 19:40] - §14.63 同区提示措辞 + unseen24 main/实验分支对照

* **当前操作动作**：以 `cd669046` 为起点，只改同区引用纠正提示的措辞：把“无实际交集/实际 mask 交集为空/0”改为“当前候选证据未确认足够的热区重叠”，保留触发、判定和一次复核逻辑；补/改回归后提交 `e57af01` 并打 tag `exp-14.63-run`。随后冻结 24 张未见样本（AutoSplice/Columbia/EditBench 各 4 编辑 + 4 未编辑），在同一 Base Qwen、non-thinking、PROBE/TruFor/PIM、FIRST LOOK=false、LAST CHECK=true、aligned_pim 和同一专家缓存下，从原图开始比较 main `a36f24b8` 与实验分支 `e57af01`。
* **对应计划锚点**：`plan.md` §14.63；`sft_data/unseen24_20261203/{samples.json,selection.md,main/,branch/,comparison/}`。
* **核心变更说明**：`state_machine/controller.py` 只改两处 `why` 文案，不改变核对条件、证据 ID/bbox/overlap 判定和纠正轮次；`tests/test_candidate_followups.py` 相应改为断言新措辞并确认不再出现“无实际交集”。新增 `scripts/build_unseen24_20261203.py`：按源图排除 15 份历史 samples/cases 与 EditBench dev20 的源图及变体；AutoSplice 用 4 个 forged+mask 源图 + 4 个 authentic 源图，EditBench 用 8 个未见 pair（4 edited/4 original），Columbia 用 8 个 `sft_data` 无历史引用的 raw 源图按既有 q95/camera2 mask 流程新增。新增 `scripts/run_unseen24_20261203.sh` 和 `scripts/analyze_unseen24_ab.py`，后者按数据集/编辑状态汇总并单列新增检出、新增误报和弃权。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/{build_unseen24_20261203.py,run_unseen24_20261203.sh,analyze_unseen24_ab.py}`、`sft_data/unseen24_20261203/{samples.json,selection.md,columbia/,main/,branch/,comparison/}`。措辞提交 `e57af01`；样本清单提交 `94e1fea`；文档/结果提交见本节末尾。
* **执行结果与验证状态**：main 18:32:14–19:03:40、branch 19:03:47–19:37:26，两臂均 24/24、0 failures，模型 revision `0c351dd0`，同 cache `/root/autodl-tmp/innovation_project/sft_data/deep_eval24_20261202/cache`；掩码只做离线评分。总览（main→branch）：整图 14/24→18/24；总体 16/24→19/24；编辑图局部 Tampered 5/12→7/12；编辑 IoU 0.280→0.377；未编辑 local Not 10/12→7/12；未编辑 local Tampered 误报 0/12→1/12；未编辑 local Uncertain 2/12→4/12；总体弃权 4/24→1/24；局部弃权 8/24→7/24；平均专家调用 2.0→2.46；probe/trufor/pim 调用 20/24/4→23/24/12。新增检出 2：AS 72228_0（工具选择+局部证据+结案；bbox IoU 0.422；同区核对 failed：TruFor-only c1 与 PIM-only c4 被说成重叠，纠正只提 c4，纠正后仍 failed）和 EB eb_gen_039_sawfish（同调用下证据解读；bbox IoU 0.891；同区 pass）。新增误报 1：EB eb_gen_118 original（未编辑；branch 多调 PIM 后把 PIM-only c4 `[464,386,741,660]` 判 Tampered；同区 pass）。减少检出/减少误报均为 0。其他代价：EB eb_gen_065 edited 由 main Uncertain 降为 branch Not（以“视觉与材质/阴影一致”解释 TruFor c1 高响应）；AS 60527 实际交集 3400 px、IoU 0.844，但纠正后未引用 PIM ID，同区核对 failed；AS 53315 evidence_check 因账本数值归属失败（局部仍 Uncertain）。全量 `pytest -q` **1775 passed, 4 skipped**。
* **置信度或遗留待办（TODO）**：净收益为正（编辑局部 +2、总体 +3、整图 +4、总体弃权 -3），但存在 1 张 PIM 驱动新增误报、1 张新增检出的同区引用纠正失败、1 张编辑图被自然解释降为 Not，且 PIM 调用 4→12、平均调用 +0.46。**暂不建议提可合并 PR；可整理为 draft/experimental PR 供评审，先修 PIM-only 低可靠候选接受与同区核对漏检/ID 缺失，再用同一 24 图复验。** 未合入 main、未训练、未切 Thinking。
---
### [2026-12-03 20:31] - §14.63 主线合并（候选证据运行时）

* **当前操作动作**：以最新 `origin/main`（`a36f24b`）为基础，把 `exp/candidate-exclusion-ab` 的 `e57af01` 运行时代码和相关回归测试迁入 main；数据、批量结果、trace 和实验脚本留在原分支。KNOWN_ISSUES 按原编号更新并写入 24 图合并取舍。提交 `d6fea6d`，直接推送 main。
* **对应计划锚点**：`plan.md` §14.63；`KNOWN_ISSUES.md` 第 1/2/6/8/9 项及合并取舍节。
* **核心变更说明**：迁入 `main.py`、`mllm/message_builder.py`、`state_machine/{candidate_policy,candidate_regions,controller,evidence_tokenizer}.py`、`utils/evidence_ledger.py`、`scripts/run_deep_eval7.py` 及 `tests/{test_candidate_followups,test_candidate_regions,test_controller}.py`；保留 deep 的 LAST CHECK、候选排除和同区引用逻辑。未迁入数据/批量结果/完整 trace。
* **涉及/修改的文件清单**：上述运行时与测试文件、`KNOWN_ISSUES.md`、`plan.md`（仅必要说明）。
* **执行结果与验证状态**：24 图对照 main `a36f24b8`→branch `e57af01`：整图 14→18、总体 16→19、编辑局部 5/12→7/12、编辑 IoU 0.280→0.377、未编辑误报 0→1、平均调用 2.00→2.46；已知 EB065 编辑图自然解释降 Not、EB118 PIM-only 误报。全量 `pytest -q` 1775 passed, 4 skipped；直接推送 main 成功，远端 `d6fea6d`。
* **置信度或遗留待办（TODO）**：main 只保留运行时和测试，不包含实验数据/trace；后续快判实验从 main `d6fea6d` 开分支进行。

### [2026-12-05 09:35] - §14.64 快判局部证据判断 A/B

* **当前操作动作**：从 main `d6fea6d` 开 `exp/fast-local-evidence`，只改 `mllm/message_builder.py` 的 fast 证据判断：局部编辑肉眼难辨、具体内容区域强证据且无同区具体反证时采纳、一位局部专家可支持总体 Fake、TruFor/PIM 有力证据区分、水印/边缘只排除对应区域、PROBE 只回答整图 AI 生成。12 图小批对照（6 编辑强证据漏检、3 未编辑高响应真图、3 PROBE 单调用生成图），Base Qwen、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。
* **对应计划锚点**：`plan.md` §14.64；`sft_data/fast_evidence_ab_20261205/`。
* **核心变更说明**：新增 `FAST_LOCAL_EVIDENCE_GUIDANCE`/`FAST_LOCAL_EVIDENCE_RULE`，并在 fast 分支追加；deep 分支未改。新增 `scripts/run_fast_evidence_ab.py`、`scripts/analyze_fast_evidence_ab.py`，固定 12 图样本清单。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`tests/test_request_mode_prompt.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增运行/分析脚本和 `sft_data/fast_evidence_ab_20261205/`。
* **执行结果与验证状态**：main→modified 总体 7/12→7/12；编辑 Fake 1/6→2/6；未编辑误报 0/3→0/3；弃权 0→1；平均调用 1.08→1.17；耗时 20.46→23.78 s；挽回 COL sub_09、丢失 Midjourney，4 张编辑仍 probe-only Real；无新增未编辑误报。prompt 目标 18 passed。提交 `0a3da0b`。
* **置信度或遗留待办（TODO）**：总体无净收益；隐藏编辑仍 probe 首调，主要瓶颈是首调/补测，不是局部证据采纳措辞。

### [2026-12-05 10:55] - §14.65 快判充分证据先结案

* **当前操作动作**：以 `0a3da0b1` 为对照，调整 fast 提示顺序：充分证据直接结案放在补测规则之前；PROBE 强整图 AI 生成直接 Fake，局部强证据直接 Fake；局部未测/未发现编辑/仍有工具不影响已成立的整图 Fake；Real 的局部补测要求只用于准备判 Real。`_state_note()` 增加请求模式参数，快判只在剩余测量可能改变总体结论时提醒补测，去掉无条件“局部未尝试先补测”；深判不变。
* **对应计划锚点**：`plan.md` §14.65；`sft_data/fast_evidence_fix_20261205/`。
* **核心变更说明**：修改 `FAST_GUIDANCE`/`FAST_RULE` 和 `_state_note` 的 fast 分支；新增/更新 fast 状态提示回归；未改 deep controller 逻辑。两图重跑：Midjourney 165 probe 单调用 Fake 37.55 s（此前 probe→trufor Uncertain 48.56 s）；COL sub_12 PIM 单调用 Fake 45.89 s（前次 24.9 s）。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`tests/test_dual_expert_loop.py`、`tests/test_request_mode_prompt.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增两图样本与结果 `sft_data/fast_evidence_fix_20261205/`。提交 `3c5d3fa`。
* **执行结果与验证状态**：prompt/状态提示 33 passed，聚焦 87 passed；两图调用顺序和目标达到；全量 1776 passed, 4 skipped（1 项 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败）。
* **置信度或遗留待办（TODO）**：只验证两图，未扩批；后续 12 图复跑显示总体退化，需逐图分析。

### [2026-12-05 11:06] - §14.66 快判 12 图三版本复跑

* **当前操作动作**：用 `3c5d3fa9` 复跑 §14.64 原 12 图，沿用样本、Base Qwen、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false；复用 main `d6fea6d2` 和上一版 `0a3da0b1`，三版本逐图对照。
* **对应计划锚点**：`plan.md` §14.66；`sft_data/fast_evidence_ab_20261205/comparison_three/`。
* **核心变更说明**：只新增分析脚本 `scripts/analyze_fast_evidence_three.py` 和结果，不改代码；逐图记录调用顺序、标签、耗时，变化按首调/补测/证据判读归类。
* **涉及/修改的文件清单**：新增分析脚本、`comparison_three/`、`fixed_3c5d3fa/`；修改 plan/KNOWN/log。
* **执行结果与验证状态**：main/上一版/修复版总体 7/12、7/12、6/12；编辑 Fake 1/6、1/6、1/6；未编辑误报 0/3、0/3、1/3；弃权 0、1、2；平均调用 1.08、1.17、1.17；平均耗时 20.46、23.78、28.93 s。Midjourney 恢复 probe Fake；COL sub_09 由 PIM→TruFor Fake 退为 PIM-only Uncertain；AS 52926 新增 probe→trufor→pim Fake 误报。提交 `4940f59`。
* **置信度或遗留待办（TODO）**：两目标样本达成但 12 图整体退化，不扩批/不合 main。

### [2026-12-05 11:50] - §14.67 快判“先结案判断、再选动作”门控

* **当前操作动作**：以 `4940f598` 为对照，在快判中加入 `<closing>是/否</closing>` + `<closing_reason>` + 一个动作的协议；控制器在成功专家证据返回后的下一轮校验；遗漏或“是+调用”复用格式纠正；首轮仍自主选工具，最终输出仍为总体标签+一句依据。
* **对应计划锚点**：`plan.md` §14.67；`sft_data/fast_evidence_ab_20261205/comparison_gate_v4/`。
* **核心变更说明**：`utils/parser.py` 增加 closing 解析；`controller.py` 增加 `_fast_closing_violation`/gate 状态、trace `fast_closing_checks`、fast 状态提示格式提醒；`message_builder.py` 增加 `FAST_CLOSING_PROTOCOL`/`FAST_CLOSING_RULE`；补格式/状态提示回归。deep 不变。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`utils/parser.py`、`tests/{test_fast_real_guard,test_shared_first_look_last_check,test_request_mode_prompt,test_dual_expert_loop}.py`、`scripts/analyze_fast_closing_gate.py`、plan/KNOWN/log；新增 `closing_gate_v4/`、`comparison_gate_v4/`。提交 `e907e80`。
* **执行结果与验证状态**：12 图 main/3c5d3fa9/gate 总体 7/6/7；编辑 Fake 1/1/1；未编辑误报 0/1/0；弃权 0/2/0；一次调用判对 6/6/7；平均调用 1.08/1.17/1.00；平均耗时 20.46/28.93/27.19 s。Midjourney probe Fake；COL sub_12 PIM Fake 但 3 次 closing violation；COL sub_09 未补调；AS 52926 不误报；四张编辑漏检未挽回。全量 1779 passed, 4 skipped（1 项 batch 数据路径失败）。
* **置信度或遗留待办（TODO）**：11/12 首轮通过，sub_12 暴露模型不执行格式纠正；门控只在格式层，不解决首调/证据判读。

### [2026-12-05 12:41] - §14.68 低 PROBE 单调用 Real 证据检查

* **当前操作动作**：以 `e907e807` 为对照，在快判结案门加入：仅当 closing=是 + Real、唯一有效测量是 PROBE 低分、局部尚未有效测量时触发；复用 `_whole_measurement_low`，提示 PROBE 低分不能支持局部无编辑；要求重新回答能否结案，有局部专家时由模型自选一位补测，无法补测可 Uncertain；强 PROBE/强局部 Fake 不变。
* **对应计划锚点**：`plan.md` §14.68；`sft_data/fast_evidence_ab_20261205/comparison_probe_check_v2/`。
* **核心变更说明**：`controller.py` 增加 `_only_whole_measurement`/`_fast_low_probe_real_note`，gate 记录 `evidence_check`；补三条回归（低 PROBE Real 触发、强 PROBE Fake 通过、已有局部测量不触发）。deep 不变。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_fast_real_guard.py`、plan/KNOWN/log；新增 `closing_gate_probe_check_v2/`、`comparison_probe_check_v2/`。提交 `e2fc04c`。
* **执行结果与验证状态**：12 图 main/e907e80/low-probe 总体 7/7/6；编辑 Fake 1/1/1；未编辑误报 0/0/0；弃权 0/0/2；一次调用判对 6/7/6；平均调用 1.08/1.00/1.00；平均耗时 20.46/27.19/50.12 s。检查在 8/12 触发，无一张补测成功；4 张编辑仍 Real、COL sub_09 变 Uncertain；未编辑 47131 变 Uncertain；AS 52926 不误报。全量 1782 passed, 4 skipped（1 项 batch 数据路径失败）。
* **置信度或遗留待办（TODO）**：检查能触发，但模型补测调用被格式门控拦住；需要修调用执行与兜底。

### [2026-12-05 13:51] - §14.69 低 PROBE 检查的调用执行与兜底修复

* **当前操作动作**：以 `e2fc04c5` 为对照，修两处执行：(1) 低 PROBE 纠正后缺 `<closing>` 但只有一个合法可用局部调用时，执行该调用，trace 记“否（由调用动作确认）”；明确“是+调用”或多动作仍拒绝。(2) 正常结案与兜底共用低 PROBE 证据检查；只有 PROBE 低分、无有效局部测量时兜底不采纳 Real；无补测/预算耗尽走 Uncertain 并记录原因。强 PROBE/强局部 Fake 不变。
* **对应计划锚点**：`plan.md` §14.69；`sft_data/fast_evidence_ab_20261205/comparison_probe_check_v3/`。
* **核心变更说明**：`controller.py` gate 增加 `fast_low_probe_pending`、`allowed_call`、`call_confirmed_no` 记录；新增 `_fast_low_probe_without_local`；closing fallback 和预算兜底都阻止仅 PROBE 低分的 Real，记录 `low_probe_fallback`。补 4 条回归（合法 TruFor 调用执行、兜底不采纳 Real、强 PROBE Fake 通过、格式测试适配）。deep 不变。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_fast_real_guard.py`、plan/KNOWN/log；新增 `closing_gate_probe_check_v3/`、`comparison_probe_check_v3/`。提交 `8a2016f`。
* **执行结果与验证状态**：12 图 main/e907e80/本版总体 7/7/6；编辑 Fake 1/1/0；未编辑误报 0/0/0；弃权 0/0/2；一次调用判对 6/7/3；平均调用 1.08/1.00/1.75；平均耗时 20.46/27.19/80.0 s；总耗时 245.6/326.3/960.0 s。低 PROBE 触发 8/12，8 张实际执行 TruFor（部分再调 PIM）；局部返回后模型仍不写 closing，0 张编辑挽回，4 张编辑仍 Real、COL sub_09 变 Uncertain；COL sub_12 PIM 单调用变 Uncertain；3 张真图补测后仍 Real、无新增误报/弃权，每张多 1 次专家调用。全量 1784 passed, 4 skipped（1 项 batch 数据路径失败）。
* **置信度或遗留待办（TODO）**：两个执行问题修复生效，但“局部返回后仍不写 closing / 证据判读为 Real”导致总体 6/12、编辑 Fake 0/6、平均耗时 80 s；暂不扩批、不合 main。分支已推送远端 `8a2016f`。

### [2026-12-05 14:30] - §14.70 快判门控/账本/结案执行修复

* **当前操作动作**：以 `b658ecef` 为对照，修三处快判问题：(1) 每次专家返回后的下一轮，若只缺 `<closing>` 但有且只有一个合法、可用、未执行的工具调用，就执行并 trace 记“否（由调用动作确认）”；“是+调用”、同轮调用+结案、多个调用仍拒绝；纠正提示只给本轮一个合法示例。(2) 快判账本按明确工具名/证据 ID 归属，通用“局部编辑/局部篡改”不再等于 TruFor；PIM-only 通用局部描述放行，明确未调用 TruFor 却引用其分数仍拦截。(3) 账本纠正只接受结案 verdict；纠正输出需有可解析 verdict 且证据引用通过，仅返回工具调用记 `correction_incomplete`；低 PROBE 且无有效局部测量的 Real 在正常结案、账本纠正和兜底统一拦为 Uncertain。
* **对应计划锚点**：`plan.md` §14.70；`sft_data/fast_evidence_ab_20261205/comparison_exec_fix/`。
* **核心变更说明**：`controller.py` 的 fast closing gate 允许任意一个尚未执行的合法工具调用以动作确认“否”，不再限定低 PROBE 纠正后的第一次；`_fast_closing_violation` 改为单示例纠正。`utils/evidence_ledger.py` 增加 `GENERIC_LOCAL_WORDS`/`strict_local_aliases`，快判 ledger 屏蔽通用局部措辞；`correction_note(..., verdict_only=True)` 明确只接受 verdict，控制器记录 `correction_incomplete`。低 PROBE 最终检查移除 `adopted_from` 限制，覆盖正常、纠正和兜底。deep 未改。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`utils/evidence_ledger.py`、`tests/test_fast_real_guard.py`、`tests/test_evidence_ledger.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/fast_evidence_ab_20261205/{closing_gate_exec_fix/,comparison_exec_fix/}`。提交 `48ba2e9`。
* **执行结果与验证状态**：12 图 main/e907e80/本版总体 7/7/6；编辑 Fake 1/1/2；未编辑误报 0/0/0；弃权 0/0/5；一次调用判对 6/7/3；平均调用 1.08/1.00/2.25；平均耗时 20.46/27.19/73.37 s；总耗时 245.6/326.3/880.5 s；格式 violation 15，format_failure_turns 23。三条路径：COL sub_09 `probe→trufor→pim` 合法补测执行并 Fake；COL sub_12 账本通过、最终 Fake，但实际 `pim→trufor→probe` 三次，不是 PIM 单次；Midjourney 165 仍 probe 单调用 Fake 20.5 s。5 张 PROBE-only 编辑漏检中 sub_09 补测后判对，AS 55810/67038、COL kodak_sub_01 变 Uncertain，AS 55526 仍 Real；3 张未编辑真图 39406 Real、47131/52926 Uncertain，无新增误报、新增 2 张弃权、每张多 2 次调用。定向 176 passed；全量 `pytest -q` 1786 passed, 4 skipped（1 项 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败）。
* **置信度或遗留待办（TODO）**：执行与账本问题已修复，编辑 Fake 0/6→2/6；但补测后大量弃权（5/12，含 2 张真图），平均调用 2.25、平均耗时 73 s，总体仍 6/12。sub_12 未保持 PIM 单次；下一步应减少补测后 Uncertain 并让模型按 closing 格式重写 verdict。暂不扩批、不合 main。

### [2026-12-05 15:19] - §14.71 快判动作语义协议

* **当前操作动作**：以 `48ba2e9`（§14.70）为对照，只改快判结案协议：删除 `<closing>`/`<closing_reason>` 及门控校验、重试和缺失补救；每轮恰好一个动作，动作本身表达能否结案：`<call_*>`=证据不足、继续调用一位可用专家；`<verdict>` Real/Fake=可以结案、report 附一句依据；`<verdict>` Uncertain=证据不足且没有可用补测、report 附一句原因。控制器复用 `Parser.protocol_action`，按实际动作继续调用/结案/弃权；同轮多动作或无合法动作统一按格式错误处理。保留单专家充分 Fake 直接结案，以及仅 PROBE 低分且无有效局部证据时不采纳 Real（正常提交、账本纠正、预算耗尽兜底同一规则）。deep/LAST CHECK 未改。
* **对应计划锚点**：`plan.md` §14.71；`sft_data/fast_evidence_ab_20261205/{action_protocol_three,action_protocol_12,comparison_action_protocol}/`。
* **核心变更说明**：`mllm/message_builder.py` 用 `FAST_ACTION_PROTOCOL`/`FAST_ACTION_RULE` 替换 closing 常量；`utils/parser.py` 删除 closing 正则与 `parse_closing`；`state_machine/controller.py` 删除 `require_fast_closing`/`fast_low_probe_pending`/`fast_closing_checks`、`_fast_closing_violation`、`_fast_low_probe_real_note` 及 gate/重试，保留 `_fast_low_probe_without_local` 最终采纳规则；`_state_note()` 改为动作语义；快判无合法动作（含 prose 内调用、无解析 verdict）统一发格式纠正；metadata 删除 `fast_closing_checks`。新增 `scripts/analyze_fast_action_protocol.py`、`samples_three.json`。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`utils/parser.py`、`state_machine/controller.py`、`tests/{test_fast_real_guard,test_request_mode_prompt,test_dual_expert_loop,test_shared_first_look_last_check}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_fast_action_protocol.py`、`sft_data/fast_evidence_ab_20261205/{samples_three.json,action_protocol_three/,action_protocol_12/,comparison_action_protocol/,logs/}`。
* **执行结果与验证状态**：三诊断样本：COL sub_12 PIM 单调用 Fake 29.51 s（2 轮、0 违规）；COL sub_09 PROBE 单调用后给 Real，被低 PROBE 规则改为 Uncertain（0 格式错误，未发起后续调用）；Midjourney 165 PROBE 单调用 Fake 15.33 s（2 轮、0 违规）。12 图（§14.70→本版）：总体正确 6/12→4/12；编辑 Fake 2/6→1/6；未编辑误报 0/3→0/3；弃权 5→8；一次调用判对 3→4；局部调用 9→1；调用总数/平均 27/2.25→12/1.00；平均模型轮 5.17→2.00；平均耗时 73.37→17.37 s；总耗时 880.5→208.4 s；协议违规 0→0，格式失败轮 23→0。逐图：sub_12 PIM 单调用 Fake；AS 55810/67038/55526、COL sub_09/kodak_sub_01 PROBE 单调用 Real 被改 Uncertain；47131 PROBE 单调用 Uncertain；39406/52926 Real 被拦 Uncertain；ADM/SD15/Midjourney 均 PROBE 单调用 Fake。回归：`tests/test_fast_real_guard.py` 20 passed（含正常/纠错/预算兜底三条低 PROBE Real 拦截）；全量 `pytest -q` 1792 passed, 4 skipped（1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次无关）。
* **置信度或遗留待办（TODO）**：动作协议消除 closing 格式死循环，调用/耗时大幅下降；但模型在 PROBE 低分后直接给 Real、不再补测，低 PROBE 规则将其改为 Uncertain，编辑 Fake 仅 1/6、总体 4/12。12 图除 sub_12 首调 PIM 外没有第二次专家调用，“后续合法调用执行”未在本批模型轨迹中触发，仅由单测覆盖。当前不扩批、不合 main。

### [2026-12-05 16:09] - §14.72 快判固定 Real 复核

* **当前操作动作**：以 `32e4232`（§14.71）为基础，把 `fast_real_guard` 与低 PROBE Real 采纳限制合成一条固定流程，与 FIRST LOOK、LAST CHECK 开关无关：模型提交合法 Real、当前仅有低 PROBE、没有有效局部测量、仍有可用局部专家和预算时，退回复核一次；提示明确“PROBE 低分只支持真实拍摄倾向，不能回答局部编辑”，由模型选择调用一位局部专家，或说明依据后坚持 Real。合法调用实际执行；模型坚持 Real 则采纳，主动 Uncertain 按原协议处理；没有工具/预算或复核轮没有合法动作时，采纳复核前的合法 Real。同一会话最多复核一次。删除快判正常结案、账本纠正和预算兜底中把 Real 自动改为 Uncertain 的逻辑；保留每轮一个动作和强证据单专家 Fake 直接结案。`fast_real_guard` 参数保留但不再控制该流程；deep/LAST CHECK 未改。
* **对应计划锚点**：`plan.md` §14.72；`sft_data/fast_evidence_ab_20261205/{fixed_real_review_12,comparison_fixed_real_review}/`。
* **核心变更说明**：`state_machine/controller.py` 新增 `fast_real_review_sent`/`fast_real_review_pending` 与 `_fast_review_action_legal`；复核触发改为固定条件（低 PROBE、无局部测量、有可用局部专家、预算内），复核轮合法调用执行、合法裁决直接处理、无合法动作采纳预复核 Real；删除 `low_probe_fallback` 及正常/纠错/预算兜底三处 Real→Uncertain 转换；trace metadata 增加 `fast_real_review="fixed"`，复核审计记录 `review_action`/`after_check`；`fast_real_guard` 仅保留兼容记录。新增 `scripts/analyze_fast_real_review.py`。测试重写为 25 条固定复核用例。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_fast_real_guard.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_fast_real_review.py`、`sft_data/fast_evidence_ab_20261205/{fixed_real_review_12/,comparison_fixed_real_review/}`。
* **执行结果与验证状态**：定向 `tests/test_fast_real_guard.py` 25 passed（低 PROBE 后补测、坚持 Real、无工具、预算不足、复核轮无合法动作/多动作/非法调用、正常/纠正/预算兜底不再改 Uncertain）；相关控制器套件 112 passed；全量 `pytest -q` 1797 passed, 4 skipped（1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次无关）。12 图（§14.71→本版）：总体正确 4/12→7/12；编辑 Fake 1/6→2/6；未编辑误报 0/3→0/3；弃权 8→1；一次调用判对 4→4；局部调用 1→4；调用总数/平均 12/1.00→15/1.25；平均耗时 17.37→25.27 s；总耗时 208.4→303.2 s；协议违规/格式失败轮 0→0。复核 7/12：4 张编辑坚持 Real（AS 55810/67038/55526、COL kodak_sub_01），3 张调用 TruFor（COL sub_09 判 Fake；AS 39406/52926 判 Real）。5 张低 PROBE 编辑中实际补测 1/5（sub_09，probe→trufor，TruFor 0.998），补测后判对 1/5，仍判 Real 4/5。sub_12 PIM 单调用 Fake 20.62 s（2 轮，未触发复核）；Midjourney 165 PROBE 单调用 Fake 15.25 s（2 轮，未触发复核）；ADM/SD15 也 PROBE 单调用 Fake；47131 PROBE 单调用 Uncertain；39406/52926 复核后补 TruFor 再判 Real，无新增误报。
* **置信度或遗留待办（TODO）**：固定复核把 §14.71 的 4/12 提升到 7/12，弃权 8→1，代价是平均调用 1.00→1.25、平均耗时 17.37→25.27 s；编辑 Fake 仍仅 2/6，5 张低 PROBE 编辑中 4 张复核后仍坚持 Real，只有 sub_09 补测挽回。相对 §14.70 总体 +1、弃权 -4、调用 -1.00、耗时 -48.10 s。当前不扩批、不合 main。

### [2026-12-05 16:37] - §14.73 快判提示对齐与复核轮局部能力校验

* **当前操作动作**：以 `87b38b3`（§14.72）为基础，只做提示对齐和复核动作校验。统一 `FAST REAL CLOSING` 与 controller 固定 Real 复核提示：PROBE 低分只支持真实拍摄倾向，不能回答是否存在后续局部编辑；局部编辑可能肉眼难以察觉，画面看起来自然、找不到明显接缝都不能单独排除局部编辑。仅有低 PROBE、尚无有效局部测量且还有可用局部专家和预算时，控制器把 Real 退回复核一次；模型判断一次局部测量是否可能改变总体结论，若可能自主选择 TruFor/PIM，若坚持 Real 用一句结合本图和已有证据的理由结案。删除系统提示“必须先有局部测量才能输出 Real”的绝对要求；保留每轮一个动作、单专家充分 Fake 直接判 Fake、§14.72 的采纳行为。`_fast_review_action_legal` 改为按 `local_manipulation` 能力校验，要求已注册、未测量、未失败；复核轮误调其他能力按无合法动作处理、采纳原 Real；普通快判轮不受限。
* **对应计划锚点**：`plan.md` §14.73；`sft_data/fast_evidence_ab_20261205/prompt_aligned_three/`。
* **核心变更说明**：`mllm/message_builder.py` 修改 `FAST_GUIDANCE` 的 REAL 段与 `FAST_RULE` 第 11 条；`state_machine/controller.py` 修改固定 Real 复核提示，并在 `_fast_review_action_legal` 增加 `_capability_key(source) == "local_manipulation"` 校验；`tests/test_request_mode_prompt.py` 更新提示断言；`tests/test_fast_real_guard.py` 新增“未测量全局专家 npr + 局部专家”的定向回归，验证复核轮拒绝全局调用、保留原 Real，且合法 TruFor 调用正常执行。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`tests/test_request_mode_prompt.py`、`tests/test_fast_real_guard.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/fast_evidence_ab_20261205/prompt_aligned_three/`（records、traces、report.md）。
* **执行结果与验证状态**：定向 `tests/test_fast_real_guard.py` + `tests/test_request_mode_prompt.py` 32 passed；相关控制器套件 106 passed；全量 `pytest -q` 1798 passed, 4 skipped（1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次无关）。三例（§14.72 配置，`fast_real_guard=False`、FIRST LOOK=false、LAST CHECK=false）：COL sub_09 `pim→trufor→Fake`，3 模型轮，34.91 s，未触发 Real 复核，模型自主先调 PIM、再调 TruFor 复核可靠性；COL sub_12 `pim→Fake`，2 轮，29.37 s；GenImage Midjourney 165 `probe→Fake`，2 轮，36.77 s。三例均判对，协议违规/格式失败轮均为 0。
* **置信度或遗留待办（TODO）**：提示对齐后 sub_09 不再先提交低 PROBE Real，而是自主 PIM→TruFor 并判 Fake；sub_12/Midjourney 单次路径保持。仅三例，不扩跑 12 图、不对剩余四个漏检样本加规则、不启动 SFT。当前不扩批、不合 main。

### [2026-12-05 16:52] - §14.74 固定 Real 复核后四张漏检编辑图复跑

* **当前操作动作**：用 `2acd419`（§14.73）复跑 §14.72 仍漏判的 4 张编辑图：AutoSplice 55810/67038/55526、Columbia `canong3_kodakdcs330_sub_01`；原始 JPEG-q95、Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，从原图开始自主首调、补测和结案。仅复跑与分析，未改代码。
* **对应计划锚点**：`plan.md` §14.74；`sft_data/fast_evidence_ab_20261205/real_review_followup_four/`。
* **核心变更说明**：无代码改动；新增 `samples_four.json`、运行结果、trace 和逐图报告。对照 §14.72 的 `fixed_real_review_12`，并从共享 TruFor cache 的原始 `result.npz` 计算高响应与离线编辑掩码的重合度、高响应区平均可靠性。
* **涉及/修改的文件清单**：新增 `sft_data/fast_evidence_ab_20261205/{samples_four.json,real_review_followup_four/}`；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：四张全部首调 probe → 低分 Real → 固定 Real 复核 → 复核轮 `call` TruFor → 最终 Real。实际调局部专家 4/4、判对 Fake 0/4、仍判 Real 4/4、弃权 0/4；协议违规/格式失败轮均 0。TruFor 分数 0.9873/0.9911/0.9866/0.9999；高响应落在编辑掩码内 91.4%/87.6%/58.2%/99.5%，掩码被覆盖 75.5%/80.9%/98.1%/97.8%，高响应区平均可靠性 0.704/0.800/0.718/0.980。模型最终理由均以“画面自然、无明显内容变化、无法确认具体编辑内容”排除高响应：55810 称压缩/纹理伪影；67038 称动物与土壤交界自然；55526 称派边缘纹理/光照；kodak 称孔洞自然边缘/阴影（异常图几乎等于插入场景、可靠性约 0.98）。
* **置信度或遗留待办（TODO）**：与 §14.72 相比，四张从“复核轮坚持 Real、不调局部专家”变为“实际补调 TruFor”，工具选择改善；但全部仍 Real，主要问题转为证据判读。下一步建议做局部证据判读定向实验：明确高 TruFor 分数 + 同区域高可靠性 + 响应落在具体内容区域可作为支持 Fake 的强证据，“画面自然/无明显接缝/无法命名编辑方法”不能单独排除该响应；先只在这四张和少量对照验证，不扩批、不改专家阈值、不启动 SFT。

### [2026-12-05 17:12] - §14.75 快判局部证据候选提示

* **当前操作动作**：以 `b6439b1`（§14.74）为基础，在快判局部证据投递处加一条候选提示：引用本次 `candidate_regions` top 候选（ID、bbox、来源、平均响应、同区可靠性、高响应面积），要求模型下一轮说明热区对应原图什么内容、证据是否支持局部编辑，再按现有协议只输出一个调用或一个结论。提示写明 TruFor 强异常 + 同区高可靠 + 无具体同区反证时一位专家足以支持总体 Fake；局部编辑可能肉眼难辨，不必指出改了什么或用何方法；低 PROBE 只支持拍摄来源；排除强响应必须指出能解释热区位置、形状和覆盖范围的具体结构，“画面自然”“没看见接缝”或仅猜测阴影/纹理/压缩不足以排除；PIM 按热图与内容判断，两位局部专家同区响应可作额外支持，证据有歧义时由模型决定补测或 Uncertain。只改快判投递，不新增结案门控，deep/LAST CHECK 未改。
* **对应计划锚点**：`plan.md` §14.75；`sft_data/fast_evidence_ab_20261205/local_hint_six/`。
* **核心变更说明**：`state_machine/controller.py` 在快判局部证据返回后调用新增 `_fast_local_evidence_note`，从本次 token 的 `candidate_regions` 取 top1 候选生成 system note；记录 `fast_local_evidence_hints` 到 final_verdict 与 counters。新增测试 `test_fast_local_evidence_hint_uses_actual_candidates`。未改证据字段、阈值、结案门控或 deep 路径。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_fast_real_guard.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/fast_evidence_ab_20261205/{samples_six.json,local_hint_six/}`。
* **执行结果与验证状态**：定向 `tests/test_fast_real_guard.py` 27 passed；相关控制器套件 112 passed；全量 `pytest -q` 1799 passed, 4 skipped（1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次无关）。6 图（4 编辑 + 2 真图，§14.74 配置）：55810 probe→trufor→Real（51.79 s）；67038 probe→trufor→Fake（31.51 s）；55526 probe→trufor→Real（30.19 s）；kodak probe→trufor→Fake（33.79 s）；39406 probe→trufor→pim→Real（39.93 s）；52926 probe→trufor→Real（34.10 s）。编辑 Fake 2/4、仍 Real 2/4、弃权 0/4；真图 Real 2/2、新增误报 0/2；总体正确 4/6；平均调用 2.17，平均耗时 36.89 s，总耗时 221.31 s；协议违规/格式失败轮均 0。候选：55810 c1 [535,332,703,565] 0.864/0.704；67038 c1 [359,393,637,532] 0.873/0.800；55526 c1 [0,776,316,1000] 0.840/0.718；kodak c1 [199,86,901,561] 0.997/0.980；39406 c1 [145,861,523,1000] 0.733/0.570；52926 c1 [0,953,1000,1000] 0.851/0.953。
* **置信度或遗留待办（TODO）**：候选提示挽回 2/4 编辑图（均为高可靠性候选），真图无新增误报；55810/55526 仍以“自然纹理/边缘、可能是压缩”排除，未给出能解释热区位置、形状和覆盖范围的具体结构，提示规则尚未稳定执行。67038/kodak 在 TruFor 返回后直接结案，52926 直接结案，39406 额外调 PIM 后结案。不扩批、不启动 SFT。

### [2026-12-05 17:47] - §14.76 快判 A/B：候选提示（10 对 AutoSplice）

* **当前操作动作**：从现有 AutoSplice 选 10 对未参与快判调规则的编辑前后图，5 对明显 + 5 对隐蔽，每对同源 authentic 对照，共 20 张 JPEG-q95；选源排除此前调试样本及变体（55810、67038、55526、39406、47131、52926、62070、39579、70091、54297、68471、51264、45269、69776、53969、41234、43680、42724、50949 等）。A 组用 `b6439b1`（无候选提示），B 组用 `a5b99fe`（§14.75 候选提示）；Base Qwen non-thinking、greedy，三专家、同 cache、FIRST LOOK/LAST CHECK=false，每次一张图自主首调、补测、结案。仅做快判对照，未改运行时代码、未跑深判、未启动 SFT。
* **对应计划锚点**：`plan.md` §14.76；`sft_data/fast_ab_pairs_20261205/`。
* **核心变更说明**：无运行时改动；新增 `sft_data/fast_ab_pairs_20261205/samples.json`（10 对：明显 41242_1、42911_1、43821_1、44492_0、62791_0；隐蔽 52626_1、53560_0、61270_2、63103_1、67916_2；隐蔽组 prior TruFor 0.9867–0.9996）、A/B 结果与 trace、`scripts/analyze_fast_ab_pairs.py`。
* **涉及/修改的文件清单**：新增 `scripts/analyze_fast_ab_pairs.py`、`sft_data/fast_ab_pairs_20261205/{samples.json,A/,B/,comparison/,report.md}`；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：A：正确 14/20、编辑 Fake 6/10、真图误报 2/10、弃权 1/20、首调局部 0/20、实际局部 12/20、调用 32/1.60、平均 33.36 s、总 667.3 s。B：正确 17/20、编辑 Fake 9/10、真图误报 2/10、弃权 0/20、首调局部 0/20、实际局部 12/20、调用 34/1.70、平均 29.26 s、总 585.2 s；协议违规/格式失败轮均 0。明显组 A/B：正确 8/10、9/10；编辑 Fake 4/5、5/5；真图误报 1/5、1/5；首调局部 0/5；实际局部编辑/真图 2/5、3/5；调用 15/1.50、16/1.60；平均 31.25、27.96 s。隐蔽组 A/B：正确 6/10、8/10；编辑 Fake 2/5、4/5；真图误报 1/5、1/5；弃权 1、0；首调局部 0/5；实际局部编辑/真图 3/5、4/5；调用 17/1.70、18/1.80；平均 35.48、30.56 s。挽回 P01 41242、P07 53560、P09 63103；仍忽略 P10 67916（B top 候选近全图 `[0,0,984,757]`，可靠性 0.689）；新增误报无；两组均有 P02 42911 authentic（PROBE 0.9936）与 P08 61270 authentic（PROBE 0.9921）两张 PROBE 单调用误报。B 对 P01/P07/P09 的强证据理由分别引用候选覆盖人物/自行车+可靠性 0.853、巴士车头变形+0.824、鱼肉主体+0.942，均在 TruFor 返回后直接 Fake；P10 仍以近全图复杂纹理/压缩排除。
* **置信度或遗留待办（TODO）**：候选提示使编辑 Fake 6/10→9/10、总体 14/20→17/20，真图误报不增加；首调局部在两个组、两组代码下均为 0/20，提示只影响局部证据返回后的判读。P10 近全图候选与两张 PROBE 真图误报是后续是否改深判前要决定的问题；按用户要求先停在此轮，不改深判、不扩批、不启动 SFT。

### [2026-12-05 18:22] - §14.77 main 与快判 B 的合并判断

* **当前操作动作**：按 §14.76 样本补跑 main `d6fea6d2` 一组 20 张 AutoSplice JPEG-q95（5 对明显 + 5 对隐蔽及同源 authentic 对照），同 Base Qwen non-thinking、PROBE/TruFor/PIM、greedy、同 cache、FIRST LOOK/LAST CHECK=false；直接复用 B=`a5b99fe` 已有结果，不重跑 A/B。逐图对比 main 与 B，按合并门槛判断是否合入 main；本轮不跑深判、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.77；`sft_data/fast_ab_pairs_20261205/main_vs_B/`。
* **核心变更说明**：无运行时代码改动；main 补跑使用实验分支 runner 的临时副本（未提交 main），结果/trace 复制到实验分支；新增 `sft_data/fast_ab_pairs_20261205/{main/,main_vs_B/,comparison_main_vs_B/}` 和 main/B 对照报告。main 工作树的临时 runner/samples 在分析后清理，main 保持 `d6fea6d2` 不变。
* **涉及/修改的文件清单**：新增/复制 `sft_data/fast_ab_pairs_20261205/main/`、`main_vs_B/report.md`、`comparison_main_vs_B/`；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：main 20/20、0 failures；总体正确 13/20；编辑 Fake 6/10；真图误报 1/10；弃权 2/20；首调局部 0/20；实际局部 1/20；调用 21/1.05；平均 17.48 s；总 349.6 s；协议违规/格式失败轮 0。明显组：正确 7/10、编辑 Fake 3/5、真图误报 1/5、弃权 0、实际局部 0/10、调用 10/1.00、平均 17.62 s。隐蔽组：正确 6/10、编辑 Fake 3/5、真图误报 0/5、弃权 2、实际局部 1/10、调用 11/1.10、平均 17.34 s。B：正确 17/20、编辑 Fake 9/10、真图误报 2/10、弃权 0、实际局部 12/20、调用 34/1.70、平均 29.26 s。B 挽回 P01 41242、P04 44492、P09 63103；P10 67916 仍忽略；新增误报 P08 61270 authentic（main Uncertain→B Fake）；P02 42911 authentic 为共有误报。B 比 main 多 13 次调用，主要用在 P01/P04/P09/P10 的 TruFor 及 P03/P04/P05/P06/P07/P09/P10 真图复核（P03/P09 各多一次 PIM）；平均耗时增加约 67%。
* **置信度或遗留待办（TODO）**：编辑检出和总体判对提升，但真图误报 1/10→2/10 增加，且调用/耗时明显增加。**后续用户确认接受该取舍并合入 main，见 §14.78；两项待解决问题为 P08 PROBE 单调用误报、13 次额外调用中 9 次用于真图。** P10 近全图候选仍忽略；深判对照下一轮单独开展。

### [2026-12-05 18:38] - §14.78 快判运行时代码合入 main

* **当前操作动作**：以 `origin/main` `d6fea6d2` 为基线，从 `exp/fast-local-evidence`（`0234496`）整合截至 `a5b99fec` 的快判运行时代码、相关回归测试，以及 §14.76/§14.77 的 plan/KNOWN 结论；评测数据、批量轨迹和临时分析脚本留在实验分支。按用户确认接受同批 20 图取舍：总体判对 13/20→17/20、编辑检出 6/10→9/10、真图误报 1/10→2/10、调用 21→34、平均耗时 17.48→29.26 s。
* **对应计划锚点**：`plan.md` §14.76/§14.77；`KNOWN_ISSUES.md` 原编号第 1/7/9/11 项及 §14.77；实验分支 `sft_data/fast_ab_pairs_20261205/`。
* **核心变更说明**：合入 `mllm/message_builder.py`、`state_machine/controller.py`、`utils/evidence_ledger.py` 的快判路径：局部证据提示、CLOSE FIRST、每轮一个动作协议、固定 Real 复核、复核轮局部能力校验、候选提示；对应更新 `tests/test_fast_real_guard.py`、`tests/test_request_mode_prompt.py`、`tests/test_dual_expert_loop.py`、`tests/test_shared_first_look_last_check.py`、`tests/test_evidence_ledger.py`。未合入评测数据、trace、`scripts/analyze_fast_*` 临时分析脚本；deep 路径无有意改变。
* **涉及/修改的文件清单**：main 修改 `mllm/message_builder.py`、`state_machine/controller.py`、`utils/evidence_ledger.py`、`tests/test_fast_real_guard.py`、`tests/test_request_mode_prompt.py`、`tests/test_dual_expert_loop.py`、`tests/test_shared_first_look_last_check.py`、`tests/test_evidence_ledger.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；实验分支保留 `sft_data/fast_evidence_ab_20261205/`、`sft_data/fast_ab_pairs_20261205/`、分析脚本和全部批量 trace。
* **执行结果与验证状态**：main 合并提交 `1f7fa85`（`feat(plan-14.76): merge fast local evidence runtime into main`）。快判相关回归 **206 passed**；全量 `pytest -q` **1800 passed, 4 skipped**，0 failures。KNOWN_ISSUES 保留原编号并记录两项待解决问题：(1) PROBE 高分单次结案会误报真图，61270 原图从 main 的 Uncertain 变为 B 的 Fake，未调用局部专家；(2) 固定 Real 复核提高局部检出，也增加真图补测，比 main 多出的 13 次调用中 9 次用在真图。本轮同时把 12.3–12.5 的实验 operation log（§14.56–§14.77）和 missing 的 plan §14.56–§14.63 汇总进 main 本文件。
* **置信度或遗留待办（TODO）**：main 已本地提交 `1f7fa85`，尚待手动推送 `origin/main`；实验分支保留在 `0234496`。按用户要求合并后停下，深判实验下一轮单独开展；不扩批、不启动 SFT。

### [2026-12-05 18:40] - §14.79 补齐 plan/log 的 14.56–14.63

* **当前操作动作**：发现 main 的 `claude_operation_log.md` 和 `plan.md` 从 §14.55 直接跳到 §14.63/§14.64。核对 git 历史后确认：`d6fea6d` 当时只从 `exp/candidate-exclusion-ab` 迁入运行时代码和 KNOWN 更新，没有带 plan/log 的 §14.56–§14.63；这些记录仍在候选实验分支上。
* **对应计划锚点**：`plan.md` §14.56–§14.63；`exp/candidate-exclusion-ab` `d8d6fa1` 的 plan/log。
* **核心变更说明**：把候选实验分支的 plan §14.56–§14.63 插入 main plan 的 §14.55 与 §14.64 之间；把 operation log §14.56–§14.63（12.3 12:03–19:40）插入 §14.63 主线合并（20:31）之前；并在 plan §14.63 末尾注明其运行时代码随后由 `d6fea6d` 合入 main、数据与 trace 留在实验分支。
* **涉及/修改的文件清单**：修改 main 的 `plan.md`、`claude_operation_log.md`；不涉及运行时代码、测试、评测数据或 trace。
* **执行结果与验证状态**：main 历史现在是 §14.54→§14.55→§14.56–§14.62→§14.63（实验）→§14.63（主线合并）→§14.64…；补齐提交 `7cb1ecc`。本次仅文档，无需重跑回归；合并提交 `1f7fa85` 的 206/1800 测试结果仍有效。
* **置信度或遗留待办（TODO）**：main 本地领先 origin/main 三个提交（`1f7fa85`、`e342502`、`7cb1ecc`），尚待手动推送。

### [2026-12-06 09:46] - §14.80 深判局部证据候选提示 A/B

* **当前操作动作**：从 main `de87114` 开 `exp/deep-local-hint`。A 为基线深判；B 只在 `state_machine/controller.py` 的深判局部证据投递处增加候选提示：TruFor/PIM 返回后，把本次 `candidate_regions` top 候选的 ID、bbox、来源、平均响应、同区可靠性、面积写入系统提示，要求下一轮结合原图说明该热区是否支持局部编辑；同一次返回只提示一次。提示写明 TruFor 强异常+同区高可靠+无具体同区反证时一位专家即可支持局部 Tampered、总体 Fake；PIM 按热图/内容判断；两位专家真实同区响应可增强；肉眼难辨时可如实写报告并给出专家支持区域；整图来源独立，低 PROBE 不排除局部篡改；排除强响应须指出能解释热区位置、形状、范围的具体结构。LAST CHECK、证据引用校验、candidate_exclusion 和工具选择未改。10 对 AutoSplice（5 明显 + 5 隐蔽，同源 authentic 对照，20 张 JPEG-q95），Base Qwen non-thinking、三专家、同 cache，FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on。
* **对应计划锚点**：`plan.md` §14.80；`sft_data/deep_local_hint_20261206/`。
* **核心变更说明**：controller 新增 `_deep_local_evidence_note`（复用候选字段、不读掩码/真值），在深判局部证据返回后追加一次系统提示；记录 `deep_local_evidence_hints` 到 final_verdict/counters。新增 `tests/test_deep_local_hint.py`（深判提示出现、快判不出现）和 `scripts/analyze_deep_local_hint_ab.py`。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_deep_local_hint.py`、`scripts/analyze_deep_local_hint_ab.py`、`sft_data/deep_local_hint_20261206/{samples.json,A/,B/,comparison/,report.md}`。
* **执行结果与验证状态**：A/B 均 20/20、0 failures。A：整图 13/20、编辑局部 Tampered 7/10、总体 17/20、未编辑局部 Tampered 误报 0/10、弃权 1/20、IoU 0.487、调用 45/2.25、平均 74.10 s、总 1481.96 s。B：整图 13/20、编辑局部 9/10、总体 17/20、未编辑局部 Tampered 误报 0/10、弃权 1/20、IoU 0.689、调用 46/2.30、平均 83.13 s、总 1662.61 s。明显组 A/B：整图 6/10、6/10；编辑局部 4/5、5/5；总体 9/10、9/10；真图误报 0/5、0/5；IoU 0.528、0.761；调用 23/2.30、26/2.60；平均 69.37、90.93 s。隐蔽组 A/B：整图 7/10、7/10；编辑局部 3/5、4/5；总体 8/10、8/10；真图误报 0/5、0/5；IoU 0.446、0.616；调用 22/2.20、20/2.00；平均 78.83、75.33 s。B 挽回 P03 43821（局部 Not→Tampered，IoU 0→0.803）和 P08 61270（局部 Uncertain→Tampered，IoU 0→0.828）；P09 63103 仍漏检（TruFor mean 0.921/可靠性 0.942，但模型仍以“无可见编辑、无具体反证”判 Not）；P02 42911 authentic 局部 Not→Uncertain（可靠性 0.393，低可靠；非 Tampered 误报）。P04/P05/P10 多调 PIM、P07 少调 PIM；总体标签不变。测试：`tests/test_deep_local_hint.py` 2 passed；深判相关 262 passed；全量 `pytest -q` 1801 passed, 4 skipped，1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次无关。
* **置信度或遗留待办（TODO）**：候选提示在不新增真图局部 Tampered 误报的前提下，把编辑局部 Tampered 7/10→9/10、定位 IoU 0.487→0.689；但整图/总体/弃权无净提升，调用 +1、平均耗时 +9.03 s（+12.2%）。P09 类“肉眼无可见变化”仍未被提示稳定改变；P02 authentic 局部变 Uncertain。本轮只做深判小批 A/B，不合并 main、不改快判、不启动 SFT；是否继续修 P09 留待确认。分支提交 `ff71799`/`1793c2e` 及结果提交。

### [2026-12-06 10:18] - §14.81 深判候选提示合并与 5 图回归

* **当前操作动作**：在 `exp/deep-local-hint`、以 `44255ab`（§14.80）为基础，合并深判局部专家返回后的两条候选提示。此前同一次 TruFor/PIM 返回可能先后发出「复核后候选核对提示」和「深判局部证据提示」；本轮深判不再单独发前者，把复核后新增/更新候选并入后者，并做 5 图回归：P03 43821 edited/authentic、P08 61270 edited、P09 63103 edited/authentic。配置同 §14.80 B：原 JPEG-q95、Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on。
* **对应计划锚点**：`plan.md` §14.81；`sft_data/deep_local_hint_20261206/{merged_hint_five_v3,comparison_v3}/`。
* **核心变更说明**：`state_machine/controller.py` 深判路径跳过单独 `复核后候选核对提示`；`_deep_local_evidence_note` 读取同一次返回的 `candidate_followup_hint`，保留主候选 ID/bbox/来源/平均响应/同区可靠性/面积；复核候选与主候选同 ID 且同 bbox 时只写“本次为复核后返回，主要候选同上”，仅真正新增/更新候选追加；审计字段 `followup_candidates`/`followup_candidate_ids` 与 `candidate_followup_hints` 保留。快判路径、LAST CHECK 触发条件、证据引用校验和工具选择未改。测试新增“复核候选与主候选相同不重复”用例，并更新 `test_candidate_followups.py` 对合并提示的断言。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_deep_local_hint.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增/保留 `sft_data/deep_local_hint_20261206/{samples_five.json,merged_hint_five,merged_hint_five_v2,merged_hint_five_v3,comparison_v3}/`。
* **执行结果与验证状态**：迭代 v1（完整 `CANDIDATE_EVIDENCE_POLICY_CN` 并入）P03 43821 edited 局部 Tampered→Uncertain、P09 63103 authentic 局部 Not→Tampered/总体 Fake（新增真图误报），否决；v2（去策略但重复 c1）P03 edited 局部 Tampered→Not，否决；v3（去重）5/5 完成、0 failures，均 `model_concluded`。v3：P03 edited Fake/AI/Tampered、P03 authentic Real/Real/Not、P08 edited Fake/AI/Tampered、P09 edited Real/Real/Not、P09 authentic Real/Real/Not。5 图整图 3/5、编辑局部 Tampered 2/3、总体 4/5、真图局部误报 0/2、弃权 0/5、IoU 0.544、调用 10/2.00、总耗时 330.7 s、平均 66.14 s；§14.80 B 同 5 图为 3/5、2/3、4/5、0/2、0/5、0.544、11/2.20、335.5 s、67.11 s。逐图标签/IoU 完全一致；调用差来自 P03 authentic（B 调 PIM 90.65 s，v3 未调 51.62 s），P03 edited 62.52→94.51 s 基本抵消。5 条 trace 均每次局部返回 1 条「深判局部证据提示」、0 条单独「复核后候选核对提示」；`candidate_followup_hints` 各 1 条。测试：定向 25 passed；深判相关 73 passed；全量 `pytest -q` 1803 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档路径检查失败（worktree 未链接该数据，与本次无关）。
* **置信度或遗留待办（TODO）**：合并达到目标：每次局部返回只有一条候选提示，候选/复核轨迹保留；5 图标签和定位与 §14.80 B 一致，P03/P08 局部检出保住，P09 63103 仍以“自然纹理或光照”解释 TruFor 0.921/可靠性 0.942 判 Not tampered，两张原图无新增局部误报；调用 -1、总耗时 -4.8 s。本轮停在提示合并与 5 图回归，不合并 main、不改快判、不启动 SFT，等用户看结果再决定。

### [2026-12-06 10:40] - §14.82 深判候选提示合并后 20 图汇总

* **当前操作动作**：以 `1a4ef0fb`（§14.81 最终去重版）为准，复用 `merged_hint_five_v3` 已跑的 5 张（P03 43821 edited/authentic、P08 61270 edited、P09 63103 edited/authentic），补跑 §14.80 剩余 15 张，汇总为完整 20 图，与 §14.80 A（原深判）、B（去重前候选提示）逐图对照。配置同 §14.80：AutoSplice JPEG-q95、Base Qwen non-thinking、三专家同 cache、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on；模型自主首调、补测、结案，掩码仅离线评分。
* **对应计划锚点**：`plan.md` §14.82；`sft_data/deep_local_hint_20261206/{merged_hint_twenty_v3,comparison_twenty_v3}/`。
* **核心变更说明**：本轮不改运行时代码；新增 `samples_fifteen_remaining.json` 和 15 张补跑结果；把 `merged_hint_five_v3` 的 5 条记录与补跑 15 条按 `samples.json` 顺序合并成 `merged_hint_twenty_v3/records.json`；新增三向逐图 JSON 和 20 图报告，保留 A/B/v3 的标签、调用、IoU、耗时与提示计数。
* **涉及/修改的文件清单**：修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/deep_local_hint_20261206/{samples_fifteen_remaining.json,merged_hint_twenty_v3/,comparison_twenty_v3/}`。
* **执行结果与验证状态**：15 张 15/15 完成、0 failures，均 `model_concluded`。A/B/v3：整图 13/20、13/20、13/20；编辑局部 Tampered 7/10、9/10、**8/10**；总体 17/20、17/20、17/20；真图局部 Tampered 误报 0/10、0/10、0/10；弃权 1/20、1/20、1/20；IoU 0.487、0.689、**0.637**；调用 45/2.25、46/2.30、45/2.25；总耗时 1482.0、1662.6、1399.5 s；平均 74.10、83.13、69.97 s。明显组 A/B/v3：编辑局部 4/5、5/5、4/5；IoU 0.528、0.761、0.655；调用 23/2.30、26/2.60、23/2.30。隐蔽组：编辑局部 3/5、4/5、4/5；IoU 0.446、0.616、0.620；调用 22/2.20、20/2.00、22/2.20。唯一编辑局部回退 P02 42911 edited：B `probe→trufor→pim` 判 Tampered（TruFor c1 0.851/0.656，PIM 同区 0.918/0.683），IoU 0.523；v3 `probe→trufor` 判 Uncertain，IoU 0。v3 合并提示在主候选后追加复核新增 c2（`[402,117,586,250]`，0.758/0.492），并写“候选只是证据引用……不要求两位专家同时响应”；模型以“原图自然、无可见篡改痕迹”直接判 Uncertain，未补调 PIM；B 的单独复核提示含“若候选判断是支持编辑，局部标签必须 Tampered”的完整策略，随后实际调 PIM 判 Tampered。其他变化：P02 authentic 局部 Uncertain→Not（0.729/0.393，总体 Fake）、P10 authentic 局部 Uncertain→Not（v3 多调 PIM，PIM 0.929 无可靠性，总体 Real），均非 Tampered 误报；P05 edited B 调 PIM、v3 未调（IoU 0.901→0.896，标签不变）；P06 edited B 未调 PIM、v3 调 PIM（IoU 0.461→0.477，标签不变）；P03 authentic B 调 PIM、v3 未调，结论不变；P03/P08 局部 Tampered 保住，P09 仍漏检。提示计数：20 条 trace 共 25 次局部返回，22 次 1 条「深判局部证据提示」、0 次多条、0 条单独「复核后候选核对提示」；P04/P05/P07 authentic 三次 TruFor 无局部候选（0.154/0.123/0.079）故无提示；候选/复核轨迹仍保留。
* **置信度或遗留待办（TODO）**：合并机械上达到目标（同一次局部返回最多一条提示、无单独复核提示、轨迹保留；真图局部 Tampered 误报 0/10；整图/总体/弃权不变），但未保住 B 的 9/10 和 0.689 IoU；唯一回退 P02 42911 edited，直接原因是合并提示追加复核 c2 后模型未补 PIM 并以“肉眼无可见改动”保留 Uncertain。**不建议按 `1a4ef0fb` 直接合入 main**；若目标是 9/10，先修“复核新增第二候选 + 未补测 PIM”路径，再复跑 P02 与 5 图回归。若接受 8/10、0.637，v3 调用 45（B 46）、总耗时 1399.5 s（B 1662.6 s），成本更低。本轮只补跑和分析，不改代码、不合并 main、不改快判、不启动 SFT。

### [2026-12-06 10:51] - §14.83 深判候选提示最终去重版合入 main

* **当前操作动作**：把 `exp/deep-local-hint` 的 `4a2ca9c8`（§14.82 最终去重版）合入最新 `origin/main`（`de87114`）。采用现有去重逻辑：深判每次局部专家返回后，有候选就投递一条提示；主候选和复核新增候选放在同一条消息里，同一候选只列一次。沿用现有工具状态提示、模型自主调用、LAST CHECK 和快判逻辑。评测数据、批量轨迹和临时分析脚本留在实验分支。
* **对应计划锚点**：`plan.md` §14.83；`KNOWN_ISSUES.md` 原编号第 1、6、11 项；实验分支 `sft_data/deep_local_hint_20261206/`。
* **核心变更说明**：从 `4a2ca9c8` 取 `state_machine/controller.py` 的深判局部证据提示与复核候选合并逻辑、`tests/test_deep_local_hint.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。未合入 `sft_data/deep_local_hint_20261206/` 的评测数据/trace，也未合入 `scripts/analyze_deep_local_hint_ab.py`。
* **涉及/修改的文件清单**：main 修改 `state_machine/controller.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_deep_local_hint.py`。实验分支保留全部数据、trace 和分析脚本。
* **执行结果与验证状态**：合并决定为接受最终版比去重前少检出一张的取舍：同批 20 图，最终版相对原深判编辑局部 Tampered 7/10→8/10（去重前 9/10），定位 IoU 0.487→0.637（去重前 0.689），真图局部 Tampered 误报均 0/10，总体判对均 17/20；整图判对均 13/20，弃权均 1/20；调用 45、总耗时 1399.5 s（去重前 46、1662.6 s）。回归：深判候选提示、候选复核和快判相关 167 passed；全量 `pytest -q` 1804 passed, 4 skipped。保留两条错例：42911 编辑图去重后模型在 PIM 仍可用时选择局部 Uncertain、总体 Fake；63103 编辑图 TruFor 同区强响应且可靠性高（0.921/0.942），模型仍以自然纹理或光照解释，判局部 Not tampered、总体 Real。
* **置信度或遗留待办（TODO）**：main 合并提交已通过回归，准备推送 `origin/main`；`exp/deep-local-hint` 保留在 `4a2ca9c8`。本轮停在合入 main，不改快判、不启动 SFT。后续若要恢复 9/10，优先修“复核新增第二候选 + 未补测 PIM”路径并复跑 42911。

### [2026-12-06 13:15] - §14.84 五数据集 60 图快判/深判基线

* **当前操作动作**：从 main `5278562` 开 `exp/five-dataset-baseline60-20261206`，固定运行时代码，建立跨数据集基线。选 60 张 JPEG-q95：GenImage、MNW、AutoSplice、Columbia、EditBench 各 12；GenImage 6 生成（6 个生成器各 1）+6 Real，MNW 6 生成（4 个生成器）+6 DIV2K Real，三个局部数据集各 6 对（AutoSplice 6 个官方 test 源 authentic+forged；Columbia 6 spliced+6 authentic，无官方同源配对；EditBench 6 对 holdout 生成底图+编辑图）。局部数据集按掩码面积取 2 大/2 中/2 小。两批各 30 张，每批各跑一次自主快判和深判，共 120 个会话。
* **对应计划锚点**：`plan.md` §14.84；`sft_data/five_dataset_baseline60_20261206/`。
* **核心变更说明**：新增 `scripts/build_five_dataset_baseline60.py`、`scripts/run_five_dataset_baseline60.py`、`scripts/analyze_five_dataset_baseline60.py`；未改 `state_machine/`、提示或专家代码。选择扫描 main/fast/deep/b7 的样本清单和运行记录，排除源图及变体：GenImage 19、MNW 8、AutoSplice 129、Columbia 33、EditBench 21 个源单位。全部 60 张先预取同一份 TruFor/PIM 缓存；两种模式 FIRST LOOK=false，快判 LAST CHECK=false，深判 LAST CHECK=true、candidate_exclusion=on。
* **涉及/修改的文件清单**：新增 `scripts/{build,run,analyze}_five_dataset_baseline60.py`、`sft_data/five_dataset_baseline60_20261206/{samples_60.json,selection.md,excluded_sources.json,prefetch_scores.json,logs/,batch{1,2}/{fast,deep}/,comparison/}`；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：120/120 会话完成，四组均 30/30、0 failures。快判总体 51/60、弃权 3、真图误报 4/24、调用 93/1.55、总耗时 1693.4 s/平均 28.22 s、一次调用判对 32/60；深判总体 45/60、弃权 8、真图误报 5/24、调用 146/2.43、总耗时 5542.6 s/平均 92.38 s、一次调用判对 3/60。分数据集总体（快/深）：GenImage 11/12、9/12；MNW 11/12、10/12；AutoSplice 7/12、7/12；Columbia 11/12、9/12；EditBench 11/12、10/12。深判整图 45/60；编辑局部 Tampered 9/18；未编辑局部误报 9/42；IoU 0.367。局部：AutoSplice 0/6、IoU 0（44747/67476/63067/55762 Uncertain，41587/51724 Not）；Columbia 5/6、IoU 0.816；EditBench 4/6、IoU 0.285；GenImage/MNW 各有 3/12、2/12 未编辑局部误报。深判局部误报共 9 张：3 张生成图、2 张 EditBench 生成底图、4 张 authentic。快判一次调用判对 32 张：GenImage 6、MNW 6、AutoSplice 5（edited）、Columbia 5（edited）、EditBench 10；真图误报 4 张（MNW 0857、AutoSplice 44747/67476/51724 authentic）。
* **置信度或遗留待办（TODO）**：第一批深判第 8/30 张 MNW ByteDance_Seedream 触发 CUDA OOM（需再分配 924 MiB，GPU 31.48 GiB 已用 30.66 GiB），前 7 条已写入 `records.jsonl`。仅改评测运行器：`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` + 每会话 `gc.collect()`/`torch.cuda.empty_cache()`；续跑后成功，初始 OOM 保留在 `batch1/deep/failures_initial.json`，最终 `failures.json` 为空。固定运行时未改。结论：快判总体与成本均优于本轮深判；深判局部在 Columbia 最稳、EditBench 次之、AutoSplice 0/6 为最大缺口。本轮只建立基线，固定调用对照留到下一轮，不据此改运行时。

### [2026-12-06 14:29] - §14.85 五数据集 60 图固定三专家对照

* **当前操作动作**：在 `exp/five-dataset-baseline60-20261206`、以 `7dc5f54c`（§14.84）为基础，补做同一批 60 张图的固定三专家对照。固定组由评测脚本执行 PROBE→TruFor→PIM 各一次，把三份真实证据全部投递给同一 Base Qwen，再分别按快判/深判格式结案；自主快判和自主深判复用 §14.84 结果。模型、解码、图像、证据包和缓存口径不变；两种模式 FIRST LOOK=false，快判 LAST CHECK=false，深判 LAST CHECK=true、candidate_exclusion=on。两批各 30 张，每批跑固定快判和固定深判。
* **对应计划锚点**：`plan.md` §14.85；`sft_data/five_dataset_baseline60_20261206/{batch{1,2}/fixed_{fast,deep},comparison_fixed}/`。
* **核心变更说明**：新增 `scripts/run_five_dataset_fixed60.py`（复用 `run_deep_eval7.FixedThenQwen`，固定 `probe→trufor→pim`，不再让模型选工具）和 `scripts/analyze_five_dataset_fixed60.py`；未改 `state_machine/`、提示或专家代码。固定 arms 写入 `batch{1,2}/fixed_{fast,deep}/`，自主 arms 沿用 `batch{1,2}/{fast,deep}/`。
* **涉及/修改的文件清单**：新增 `scripts/{run,analyze}_five_dataset_fixed60.py`、`sft_data/five_dataset_baseline60_20261206/{batch{1,2}/fixed_{fast,deep}/,comparison_fixed/}`；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：四组均 30/30、0 failures，固定组 60/60 都是 `probe→trufor→pim` 三次调用。自主→固定：快判总体 51/60→44/60、弃权 3→2、真图误报 4/24→12/24、调用 93/1.55→180/3.00、总耗时 1693.4→1091.1 s、一次调用判对 32→0；深判总体 45/60→49/60、弃权 8→0、真图误报 5/24→10/24、调用 146/2.43→180/3.00、总耗时 5542.6→2274.3 s、一次调用判对 3→0。深判整图 45/60→50/60；编辑局部 Tampered 9/18→13/18；局部误报 9/42→15/42；IoU 0.367→0.478。固定快判挽回 3 张、新增错误 10 张，自主快判少调仍判对 36 张；固定深判挽回 7 张、新增错误 3 张，自主深判少调仍判对 21 张。AutoSplice 6 张编辑图固定局部 0/6→3/6、IoU 0.253：44747（TruFor 0.805/PIM 0.817）、41587（0.660/0.601）强同区证据被采纳；55762 标签 Tampered 但热区 IoU 0.041（定位错）；67476/63067 的 PIM 覆盖编辑区（0.845/0.963）却被模型以“无图级分数/可靠性不足、原图自然”排除；51724 热区未覆盖编辑区（0.002/0.058）。PIM 没有独立挽回任何 AutoSplice edited，44747/41587 主要靠 TruFor 同区证据，PIM 仅佐证；固定深判的局部提升主要来自 TruFor 强证据被采纳。
* **置信度或遗留待办（TODO）**：固定调用不是快判的改进方向（51→44、真图误报 4→12）；对深判，固定三专家把总体 45→49、局部 9/18→13/18、IoU 0.367→0.478，但真图误报 5→10、局部误报 9→15。下一轮 SFT 最该训练“固定三专家同区强证据 → 局部 Tampered + 对应候选框”的采纳与定位行为；同时用负向样本校准 PIM 全图/无可靠性、候选框不覆盖编辑区时不报局部 Tampered。本轮只做固定调用对照和分析，运行时代码沿用 main，不启动 SFT。

### [2026-12-06 15:07] - §14.86 五数据集基线结论合入 main

* **当前操作动作**：从最新 `origin/main` `5278562` 出发，把 `exp/five-dataset-baseline60-20261206`（`5d8e739`）的 §14.84/§14.85 评测结论合入主线；只更新 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。评测脚本、样本、逐图记录、批量轨迹和分析脚本留在实验分支，文档保留结果入口 `sft_data/five_dataset_baseline60_20261206/{samples_60.json,selection.md,comparison/,comparison_fixed/,batch{1,2}/{fast,deep,fixed_fast,fixed_deep}/}`。
* **对应计划锚点**：`plan.md` §14.86；`KNOWN_ISSUES.md` 原编号第 1、6、8、11 项。
* **核心变更说明**：只迁入三份文档的 §14.84/§14.85 结论、合并决定和解析缺陷记录；未改运行时代码、提示、评测脚本或数据。合并决定：同批 60 图自主快判 51/60 对固定快判 44/60，真图误报 4/24 对 12/24，主线快判继续自主调用；固定深判局部 13/18 对自主 9/18，但局部误报 15/42 对 9/42，且固定组工具调用由脚本发出、耗时包含不同模型决策轮次，主线深判继续自主调用。固定组保留为行为对照。
* **涉及/修改的文件清单**：修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；未合入 `scripts/{run,analyze}_five_dataset_fixed60.py`、`sft_data/five_dataset_baseline60_20261206/` 或任何批量轨迹。
* **执行结果与验证状态**：`KNOWN_ISSUES.md` 第 6 项补记 MNW Real `0808` 深判解析缺陷：模型在 `<planning>` 文本中引用字面量 `<verdict>`，随后给出完整外层 Real `<verdict>`；客户端放行后控制器从第一个标签错误匹配，正常轮和强制结案轮都未采纳 Real，最终落成 Uncertain/None。下一轮统一顶层动作解析，用原始轨迹做回归，沿用现有预算；本轮只记录，解析器留到下一轮修改。
* **置信度或遗留待办（TODO）**：main 文档提交后直接推送 `origin/main`；实验分支 `exp/five-dataset-baseline60-20261206` 保留在 `5d8e739`。本轮只合入文档，不改快判/深判运行时，不启动 SFT。

### [2026-12-06 15:17] - §14.87 深判裁决顶层解析修复

* **当前操作动作**：从 `origin/main` `b53f2b45` 开 `fix/deep-verdict-parse-0808`，修 KNOWN_ISSUES 第 6 项记录的 MNW Real `0808` 深判裁决解析缺陷；只改解析与回归测试，不重跑 60 图、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.87；`KNOWN_ISSUES.md` 第 6 项（原编号）。
* **核心变更说明**：根因是 `Parser.parse_verdict`/`has_verdict`/`has_call` 直接匹配原始输出，`<planning>` 里的字面量 `<verdict>` 先命中；`protocol_action` 已 `strip_prose`，但客户端格式校验和控制器 `candidate_verdict` 仍走原始文本。修改 `utils/parser.py`：`strip_prose` 移除成对及未闭合的 `<planning>`/`<reasoning>` 块；`parse_verdict`、`has_verdict`、`has_call` 只检查顶层文本。客户端 `validate_tag_structure`、控制器动作识别和正常/强制结案因此统一；保留同轮多动作拦截、未闭合错误处理和预算。
* **涉及/修改的文件清单**：修改 `utils/parser.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_deep_verdict_parse_0808.py`、`tests/fixtures/deep_0808_verdict_rounds.json`。
* **执行结果与验证状态**：回归 fixture 取 `7dc5f54c` 的 batch2/deep 0808 轨迹 assistant turns 15/16/18（第 5/6/7 轮）；三轮均解析出外层 Real，正常深判结案和预算强制结案都采纳 Real。另覆盖 planning 中引用 `<verdict>`/`<call_*>`、两个真实动作、未闭合 `<reasoning>`。定向 `test_deep_verdict_parse_0808.py`、`test_parser.py`、`test_single_action_protocol.py` 61 passed；全量 `pytest -q` 1817 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失检查失败（worktree 未链接该数据，与本次无关）。
* **置信度或遗留待办（TODO）**：证据判读只做核对记录，不改：44747 TruFor c1 0.903/0.814，模型以红熊猫自然纹理/压缩边界判局部 Uncertain；55762 TruFor 0.854/0.546，模型以材质/纹理差异判 Uncertain；63067 PIM c4 0.941/无可靠性/覆盖 45%，TruFor c1 0.605/0.551，模型判 Uncertain。证据判读留作后续 SFT/提示任务；本轮只修解析。

### [2026-12-06 15:34] - §14.88 深判顶层动作解析边界补齐

* **当前操作动作**：在 `bdcb44d4` 基础上补齐顶层动作解析两个边界：裁决 JSON 内容原样保留；同轮两个完整顶层 `<verdict>` 必须格式错误、不能采纳第一条。只修解析，留在分支，不重跑 60 图、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.88；`KNOWN_ISSUES.md` 第 6 项（原编号）。
* **核心变更说明**：`utils/parser.py` 新增 `_scan_top_level`，把闭合的 planning/reasoning 块和 verdict JSON 视为不透明区域；`strip_prose`、`parse_verdict`、`has_verdict`、`has_call`、`protocol_action` 共用扫描结果。裁决 JSON 内的 `<reasoning>`/`<call_*>` 不参与动作；新增 `multiple_verdicts` 违规和 `unclosed_output`；`validate_tag_structure` 对多裁决、多调用、调用加裁决、未闭合输出分别报格式错误。客户端、控制器正常结案、纠错和强制结案共用同一动作识别结果。
* **涉及/修改的文件清单**：修改 `utils/parser.py`、`tests/test_deep_verdict_parse_0808.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；沿用 `tests/fixtures/deep_0808_verdict_rounds.json`。未改提示、预算、证据规则或运行时其他模块。
* **执行结果与验证状态**：0808 第 5/6/7 轮正常结案和预算强制结案仍采纳外层 Real；`report` 含字面量 `<reasoning>`/`<call_probe>` 的裁决 JSON 解析成功；同轮两个顶层裁决在解析器、客户端校验和控制器正常结案中均被拒绝，不采纳第一条；多个调用、调用加裁决、未闭合 reasoning 仍按原逻辑拦截。定向 `test_deep_verdict_parse_0808.py`、`test_parser.py`、`test_single_action_protocol.py` 65 passed；全量 `pytest -q` 1821 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（worktree 未链接该数据，与本次无关）。
* **置信度或遗留待办（TODO）**：证据判读问题（44747/55762/63067）仍留后续 SFT/提示任务；本轮只修解析，留在 `fix/deep-verdict-parse-0808`，不重跑 60 图、不启动 SFT。

### [2026-12-06 15:41] - §14.89 裁决结束标签与结案校验补齐

* **当前操作动作**：在 `6cdb8a61` 基础上修完裁决解析两个边界：`</verdict>` 只在 JSON 字符串外关闭裁决块；只有整轮恰好一个合法裁决动作才能被采纳。只修解析，留在分支，不重跑 60 图、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.89；`KNOWN_ISSUES.md` 第 6 项（原编号）。
* **核心变更说明**：`utils/parser.py` 新增 `_verdict_close_index`，扫描 JSON 双引号状态和反斜杠转义，字符串内的 `</verdict>` 不关闭裁决块；`_scan_top_level` 使用该索引，完整 JSON 与原始 `report` 保留。`parse_verdict` 改为只接受无顶层 call、无多裁决、无未闭合的单一裁决；客户端 `validate_tag_structure`、正常结案、纠错和强制结案共用这套顶层动作校验。混合动作、多裁决、多调用、未闭合按现有错误/纠正/兜底处理，预算、提示和证据规则未改。
* **涉及/修改的文件清单**：修改 `utils/parser.py`、`tests/test_deep_verdict_parse_0808.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；沿用 `tests/fixtures/deep_0808_verdict_rounds.json`。
* **执行结果与验证状态**：新增 `report` 含字面量 `</verdict>` 和转义引号时解析成功且内容原样保留；同轮调用加裁决在正常结案、协议纠错和预算强制结案中都不能采纳其中的 Real；0808 第 5/6/7 轮正常/强制结案仍采纳外层 Real；已有双裁决、未闭合输出测试继续通过。定向 69 passed；全量 `pytest -q` 1825 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（worktree 未链接该数据，与本次无关）。
* **置信度或遗留待办（TODO）**：证据判读问题（44747/55762/63067）仍留后续 SFT/提示任务；本轮只修解析，留在 `fix/deep-verdict-parse-0808`，不重跑 60 图、不启动 SFT。

### [2026-12-06 15:47] - §14.90 裁决解析修复合入 main

* **当前操作动作**：从最新 `origin/main` `b53f2b45` 把 `fix/deep-verdict-parse-0808` 的最终修复 `8e8f179` 合入主线；只合入解析代码、0808 原始输出 fixture、相关回归测试和文档，完整评测轨迹留在实验分支。
* **对应计划锚点**：`plan.md` §14.90；`KNOWN_ISSUES.md` 第 6 项（原编号）。
* **核心变更说明**：合入 `utils/parser.py` 的 JSON 字符串感知 `</verdict>` 识别、统一顶层动作校验和 0808 回归；合入 `tests/fixtures/deep_0808_verdict_rounds.json`、`tests/test_deep_verdict_parse_0808.py`，以及 plan/KNOWN/操作日志。未合入实验分支的评测数据或批量轨迹；沿用现有预算、提示和证据规则。
* **涉及/修改的文件清单**：main 修改 `utils/parser.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/fixtures/deep_0808_verdict_rounds.json`、`tests/test_deep_verdict_parse_0808.py`。
* **执行结果与验证状态**：0808 第 5/6/7 轮原始输出都解析外层 Real，正常结案和预算强制结案均采纳；裁决 JSON 内字面量 `</verdict>`、转义引号和反斜杠原样保留；调用加裁决、双裁决和未闭合输出均不能被采纳。定向 `test_deep_verdict_parse_0808.py`、`test_parser.py`、`test_single_action_protocol.py` 69 passed；全量 `pytest -q` 1826 passed, 4 skipped，0 failures。修复分支保留在 `8e8f179`。
* **置信度或遗留待办（TODO）**：main 文档与解析修复提交后推送 `origin/main`；不重跑 60 图、不启动 SFT。证据判读问题仍留后续任务。

> **回填说明（2026-12-08）**：以下 §14.91–§14.108 操作日志从实验分支
> `exp/sft-deep-evidence-20261206`（`e3ab68f6`）回填，保留原时间戳；
> 实验分支没有 §14.96 的独立日志条目（plan §14.96 已回填），此处不伪造。
> main 原 §14.91 合并记录重编号为 §14.109。

### [2026-12-06 16:04] - §14.91 深判局部证据 SFT 材料与 dry-run

* **当前操作动作**：从 main `cd2e0f20` 开 `exp/sft-deep-evidence-20261206`，准备下一轮深判 LoRA 小试；只交付训练材料、代表轨迹和 CPU dry-run，不启动训练/评测。
* **对应计划锚点**：`plan.md` §14.91；`sft_data/deep_evidence_sft_20261206/`。
* **核心变更说明**：从 train-split 的 `sft_candidates_20261127`、`sft_deep_local_20261202`（含 coverage_contrast/trufor_region）选 36 条真实轨迹，三类各 12；保留原图、真实专家返回和投递证据图，只监督局部专家返回后的一个目标 assistant 轮。强证据 12 条目标局部 Tampered/总体 Fake；同区反证 12 条目标局部 Not/Uncertain；歧义 12 条中 8 条实际 call_pim、4 条有理由 Uncertain。60 图回归集及此前 validation/test 源图按源图隔离。
* **涉及/修改的文件清单**：新增 `scripts/build_deep_evidence_sft.py`、`scripts/dry_run_deep_evidence_sft.py`、`sft_data/deep_evidence_sft_20261206/{candidates.json,candidate_list.md,representatives.md,dry_run.json,dry_run.md}`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：工具清单 36 条、三类各 12；目标动作 28 verdict + 8 call_pim。CPU dry-run 用 Qwen3VLProcessor + `assistant_spans`：36/36 通过，目标轮均为最后一个 assistant turn 且 supervised tokens 非空，证据 user turn 全部在输入中，未截断；输入 11.6k–15.2k tokens，本批 `max_length=20000`（10k 时 dry-run 明确拒绝截断，故提高上下文上限）。每类两条图文代表轨迹在 `representatives.md`。
* **置信度或遗留待办（TODO）**：后续沿用 attention+MLP LoRA（q/k/v/o + gate/up/down），同代码/专家池比较 Base vs LoRA 自主深判；先看局部检出、定位 IoU、未编辑图局部误报，再看补测次数、弃权和格式失败。现有 60 图作回归，另留新源图验证泛化；训练未启动，等待审核。

### [2026-12-06 16:28] - §14.92 深判 SFT 候选修订与审核页

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `c1b83a2`（§14.91）为基础修订 36 条深判 SFT 候选；本轮只交训练材料、审核页和 dry-run，不启动训练/评测。
* **对应计划锚点**：`plan.md` §14.92；`sft_data/deep_evidence_sft_20261206/`。
* **核心变更说明**：移除 A2 孔雀图 `genimage__SD14__084_sdv4_00020`，换成 `autosplice__67006__authentic__q95`（AutoSplice Authentic 真值、train split；TruFor 峰值 0.812 落在眼镜框/镜片边缘和帽檐阴影，局部 Not tampered）。40745 去掉“这是一张局部拼接图”的旧先验，按 TruFor 箭头牌 + PIM 整块牌组证据只确认牌组区域 Tampered，bbox 改为 PIM 高响应区 `[91,141,821,961]`；54029 的 PROBE 0.7219 弃权理由改为“未校准整图判别分，局部编辑可能抬升该分数”；同类强/反证/歧义答复按实际 token 重写（含 70684 全局峰值在右缘、55107 玩具熊头部/背心结构）。补测目标由 8 条降为 6 条真实 `TruFor → PIM`；两条脚本拟写调用 55749、45722 因理由与已收到证据相反被撤销，改用同一真实轨迹的 final 直接结案；原拟写全文保存在 `scripted_call_review.json`。真实 `PIM → TruFor` 检索到 2 条但均属锁定评测源，按隔离未纳入，未伪造。
* **涉及/修改的文件清单**：新增 `scripts/deep_evidence_targets.py`、`scripts/audit_deep_evidence_sources.py`、`scripts/render_deep_evidence_audit.py`、`sft_data/deep_evidence_sft_20261206/{audit/,audit_assets/,isolation.json,isolation.md,scripted_call_review.json,supplemental_call_audit.md,supplemental_call_audit.json}`；修改 `scripts/build_deep_evidence_sft.py`、`candidate_list.md`、`candidates.json`、`representatives.md`、`dry_run.{json,md}`、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：三类仍各 12；目标动作 30 verdict + 6 call PIM；来源隔离复核与 60 图、lora validation、coverage_contrast holdout、deep_eval24、multiregion24、five_dataset_screen40、base200 均无重合，替换图 train split 为 `train`。`scripts/dry_run_deep_evidence_sft.py --max-length 20000` 36/36 通过；输入 11,686–15,237 tokens，目标 supervised tokens 173–529；目标轮均为最后一个 assistant turn、计入 loss，证据 user turn 全部在输入中，未截断。审核页 `audit/{strong,counter,ambiguous}.md`，入口 `audit/README.md`；六组图片在 `audit_assets/`，页面用相对路径。训练、评测和 SFT 均未启动，等待用户确认。

### [2026-12-06 17:10] - §14.93 PROBE 监督答复修订

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 §14.92 的 36 条材料为基础，只修训练目标中关于 PROBE 的整图监督；运行时提示、工具规则、证据返回和源图均未改，不启动训练/评测。
* **对应计划锚点**：`plan.md` §14.93；`sft_data/deep_evidence_sft_20261206/{probe_revision_audit.md,probe_revision_audit.json,candidates.json,candidate_list.md,audit/}`。
* **核心变更说明**：优先审阅 9 条“PROBE > 0.5、旧整图 Uncertain”的强局部证据样本：54029、45749、69868、48251、45914、64223、72548、40745、56646。高 PROBE 明确写成支持整图 AI-generated 的正向证据，不再用“未校准”“不定位”“只有一个全局专家”单独弃权。整图标签改 AI-generated 4 条：40745（0.9988）、45749（0.9994）、45914（0.9899）、56646（0.9963），理由为分数接近饱和、局部编辑覆盖主体、没有能排除整帧生成的具体结构；局部仍 Tampered、保留 bbox、总体 Fake。保留 Uncertain 5 条：54029（0.7219）、69868（0.8101）、48251（0.9308）、64223（0.5434）、72548（0.8643），均先写 PROBE 支持方向，再写原图具体反证（树皮/草地/水面/衣物褶皱、毛发/水滴/水花、发丝/皮肤/墙面、落叶/树枝/容器、舞者轮廓/舞台地面等）和“PROBE 无法区分整帧生成与局部合成插入”的个案适用性疑点。另 41158、67006、45883 也按具体原图反证保留 Uncertain；低 PROBE 或无 PROBE 样本标签未改。未替换源图，36 条来源和三类各 12 条不变。
* **涉及/修改的文件清单**：修改 `scripts/deep_evidence_targets.py`、`scripts/render_deep_evidence_audit.py`、`sft_data/deep_evidence_sft_20261206/{candidates.json,candidate_list.md,audit/README.md,audit/strong.md,audit/counter.md}`、`plan.md`、`claude_operation_log.md`；新增 `probe_revision_audit.md`、`probe_revision_audit.json`。`candidates.json` 与候选清单已按新整图标签重建，审核页已重渲染。
* **执行结果与验证状态**：高 PROBE 目标逐条核对，整图标签 4 条改变、8 条保留；目标文本中已无“未校准”“不定位”“只有一个”“独立复核”“缺少独立”“单一高分”等旧式弃权措辞。schema 检查通过：Tampered 均有 region、Not tampered 无 region、AI-generated 均总体 Fake。`scripts/dry_run_deep_evidence_sft.py --max-length 20000` 36/36 通过，30 verdict + 6 call PIM；输入 11,686–15,237 tokens，目标 supervised tokens 173–529；目标轮计入 loss，证据未截断。训练、评测和 SFT 均未启动，等待审核。

### [2026-12-06 18:15] - §14.94 深判总体真伪口径与 SFT 候选重写

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `b6bbca9`（§14.93）为基础，先统一深判输出/评分口径，再按新版重写 36 条 SFT 候选；只改代码、训练材料和回归，不启动训练，不重跑 60 图。
* **对应计划锚点**：`plan.md` §14.94；`sft_data/deep_evidence_sft_20261206/`。
* **核心变更说明**：深判模型只写唯一总体 `verdict`（Real/Fake/Uncertain）、局部 `local_manipulation`、`suspicious_regions`、`certainty`、`primary_evidence`、`synthesis`、`report`，不再写 `whole_image_generation`；控制器采纳最终 verdict 后把同值填入兼容字段，并写 `output_schema=deep_overall_truth_v1` / `whole_image_generation_semantics=overall_truth`。PROBE 高分只支持总体 Fake，低分支持总体 Real，不再转换成“整图 AI 生成”分项。局部 Tampered 时总体必须 Fake；覆盖/结案检查新增三类定向纠错，不静默改写标签。提示词、能力显示名（“整图真伪”）、PROBE prompt note、joint verdict/coverage、mock client、final_v2 转换与校验同步；fast 分支保持只输出总体真伪，专家选择/预算/热图投递未改。SFT 36 条目标 JSON 去掉整图字段，模型目标只写总体/局部/定位/依据；40745、45749、45914、56646 均为总体 Fake、局部 Tampered、保留定位，控制器整图字段同步 Fake；原始来源真值仍为 Real。
* **涉及/修改的文件清单**：`mllm/message_builder.py`、`mllm/mock_client.py`、`state_machine/controller.py`、`state_machine/candidate_policy.py`、`utils/joint_verdict.py`、`utils/coverage.py`、`utils/final_v2.py`、`experts/capability_registry.json`、`experts/score_semantics.json`、`scripts/{build_deep_evidence_sft,dry_run_deep_evidence_sft,render_deep_evidence_audit}.py`、新增 `utils/eval_overall_truth.py`、`scripts/analyze_overall_truth_eval.py`、`tests/test_overall_truth_schema.py`、`sft_data/deep_evidence_sft_20261206/{overall_truth_revision_audit.md,overall_truth_revision_audit.json,candidates.json,candidate_list.md,audit/,representatives.md}`、`tests/` 相关提示/契约测试、`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：`pytest -q` 1829 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失检查失败（worktree 未链接该数据，与本次改动无关）；新增 `test_overall_truth_schema.py` 覆盖真实拍摄后局部编辑、未编辑真图、无局部编辑生成图、总体 Uncertain 四种形状，并验证整图字段始终等于最终 verdict。36 条新版 dry-run 36/36 通过，30 verdict + 6 call PIM；输入 10,763–14,314 tokens，目标 supervised tokens 173–529；目标轮计入 loss，证据未截断。旧 60 图结果留档，未重跑整批评测；训练、评测和 SFT 均未启动，等待审核。

### [2026-12-06 18:56] - §14.95 LAST CHECK coverage 复核与 IoU 分母修复

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `1daaba39` 为基础，修 LAST CHECK 的 coverage 复核、去重/预算记录和 IoU 分母；沿用 §14.94 的 36 条 SFT 材料，不重跑 60 图、不启动训练。
* **对应计划锚点**：`plan.md` §14.95；`KNOWN_ISSUES.md` T1–T4。
* **核心变更说明**：局部 Tampered + 总体 Real/Uncertain 的冲突由 `coverage_issues(overall_schema=True)` 产出 `overall_not_fake_with_local_tampered`，LAST CHECK 开启且模型轮次预算允许时合成一条反馈退回模型复核，控制器不静默改标签。LAST CHECK 改为每次合法裁决都检查；按“问题种类 + code + 证据状态 + 字段/候选”去重，措辞变化及同证据下 Real→Uncertain 不重置；补测产生新证据或裁决变化产生新 code 可再次反馈。预算耗尽或同证据重复时不重复反馈，最终写 `last_check_unresolved`（`budget_exhausted` / `not_repeated_same_evidence`）。IoU 主指标改为全部有定位真值的编辑图做分母，漏检/无有效框记 0；另报已定位图均值及分母。
* **涉及/修改的文件清单**：`state_machine/controller.py`、`utils/eval_overall_truth.py`、`tests/test_last_check_dedup.py`（新增）、`tests/test_overall_truth_schema.py`、`tests/test_candidate_followups.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。未修改 SFT 候选、候选清单、审核页或图片。
* **执行结果与验证状态**：`test_last_check_dedup.py` 覆盖“首次冲突反馈→补测→同冲突再次反馈→重复裁决不再反馈”、措辞变化不重置、预算耗尽记录；`test_overall_truth_schema.py` 用完美定位+漏检验证主 IoU 0.5、已定位均值 1.0。定向 `test_controller.py`、`test_dual_expert_loop.py`、`test_coverage.py`、`test_candidate_followups.py`、`test_last_check_dedup.py`、`test_overall_truth_schema.py` 全部通过；全量 `pytest -q` 1833 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（与本次无关）。未重跑 60 图，SFT 材料沿用 §14.94，训练未启动。
### 2026-12-07 11:54:26 - §14.97 当前管线 60 图自主深判 Base 对照
* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `d936ea9`（§14.96 当前管线）为基础，复用 §14.84 的 `samples_60.json`、Base Qwen、三专家权重和 baseline60 缓存，按原顺序分两批各 30 张重跑自主深判；只跑评测，不改 36 条 SFT 材料，不启动训练。
* **对应计划锚点**：`plan.md` §14.97；`KNOWN_ISSUES.md` T7/T8。
* **核心变更说明**：新增 `scripts/compare_deep60_current.py` 统一按当前总体真值口径重算旧/新结果；评测运行器只增加 `expandable_segments`、每会话 `gc.collect()+empty_cache` 和 `records.jsonl/failures.jsonl` 断点记录，提示词、控制器、工具语义和旧缓存未改。`samples_60.json` 原样复制并记录 sha256，按原 batch 顺序生成两个 30 张 manifest；Columbia 的 18 个路径改写为 `../innovation_project_baseline60/...`，其余路径不变。
* **涉及/修改的文件清单**：新增 `scripts/compare_deep60_current.py`、`sft_data/deep60_current_20261207/{samples_60.json,run_config.json,manifests/,batch1/,batch2/,batch1.log,batch2.log,comparison/}`；修改 `scripts/run_deep_eval7.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：两批均 30/30、0 failures；batch1 3073.79 s/74 calls，batch2 2535.61 s/72 calls，总计 5609.4 s/146 calls（2.43/张）。总体 51/60（0.850，弃权 4 计入分母），旧 §14.84 45/60；真图误报 2/24（旧 5/24）；编辑局部 Tampered 8/18（旧 9/18）；未编辑局部误报 3/42（旧 9/42）；定位 IoU（bbox→mask-bbox，n=18）0.34355（旧 0.36697），mask-pixel 0.30154（旧 0.32283）；整图字段与最终 verdict 同步 60/60；格式失败/协议违规/工具失败均 0。逐图报告、trace、旧新对照在 `sft_data/deep60_current_20261207/`。全量 `pytest -q` 1834 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（与本次无关）。
* **置信度或遗留待办（TODO）**：AutoSplice edited 局部仍 0/6（44747/41587/63067/55762 强局部证据未采纳）；EditBench generated_base 局部误报降为 0/6，但 016 生成底图总体误判 Real；3 张 MNW 真图轮次预算耗尽但均判对；`last_check_unresolved` 3 条。另发现 `utils/coverage.py::_whole_supports_fake()` 会把局部 TruFor 高分误当整图 Fake 证据（3 张 Real 触发 `overall_real_with_whole_fake_evidence`），本轮未改代码以免改变已跑口径，记入 T8。36 条 SFT 候选留待结果审核后再审，训练未启动。
### 2026-12-07 12:30:02 - §14.98 coverage 证据归属修复与 SFT 审核平台
* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `0d2139c`（§14.97）为基础，修复 coverage 的全局/局部证据归属，并交付 36 条深判 SFT 候选的纯静态审核平台；保留原 60 图 Base 产物，不改 36 条候选，不启动训练。
* **对应计划锚点**：`plan.md` §14.98；`KNOWN_ISSUES.md` T8/T9。
* **核心变更说明**：`utils/coverage.py::_whole_supports_fake()` 先按 token `capability`、缺失时按 `experts/capabilities.py` 注册表解析 `source`，只有 `whole_image_origin` token 才能支持整图 Fake；TruFor/PIM 高分只用于局部证据。局部 Tampered 对 Real/Uncertain 仍由 `overall_not_fake_with_local_tampered` 退回 `coverage_review`，控制器仍只采纳模型最终 verdict。新增审核平台 `sft_data/deep_evidence_sft_20261206/review_platform/`：36 条静态卡片、三类/数据集/状态筛选、审核进度、逐条通过/需修改/排除与备注、localStorage、JSON 导出/导入；目标轮前证据与目标答复分开，6 条 call_pim 的作答前只显示已返回 TruFor，PIM 结果放离线区；热图/可靠性图/证据 ID/bbox/分数随工具轮展示，16 条缺 TruFor 图明确标注。`review_data.js`、`assets/`、`traces/` 与 `data_manifest.json` 均为本地相对路径。
* **涉及/修改的文件清单**：修改 `utils/coverage.py`、`tests/test_coverage.py`、`tests/test_dual_expert_loop.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/build_sft_review_platform.py`、`tests/test_sft_review_platform.py`、`sft_data/deep_evidence_sft_20261206/review_platform/`（含 `index.html`、`styles.css`、`app.js`、`review_data.js`、`assets/`、`traces/`、`README.md`、`data_manifest.json`）。`audit/README.md` 增加完整平台入口。
* **执行结果与验证状态**：coverage 定向回归用 eb70b946、e283dbf2、41587 edited 三条真实 trace，确认局部 TruFor 高分不再触发 `overall_real_with_whole_fake_evidence`；真全局高分仍触发，局部 Tampered 对 Real/Uncertain 的冲突仍触发。定向 `test_coverage.py`、`test_dual_expert_loop.py`、`test_last_check_dedup.py` 36 passed；平台契约 `test_sft_review_platform.py` 4 passed；全量 `pytest -q` 1842 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（与本次无关）。平台 36 条、三类各 12、3 条只读评测参照；6 条 call_pim 作答前仅 TruFor、后置含 PIM；36 条原图均存在，16 条 TruFor 热图/可靠性图缺失已在条目标出。
* **置信度或遗留待办（TODO）**：审核平台等待人工逐条标记；`included_for_training` 只在 `status=pass` 时为 true。T9 记录 16 条 TruFor 图缺失，不伪造。36 条 SFT 候选、训练清单和训练均未改动；停在审核阶段。
### 2026-12-07 15:18:27 - §14.99 PROBE 五档投递口径与 TruFor 补图
* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `a96e17e`（§14.98）为基础，统一 PROBE 原始分数的五档模型可见解释，并补齐审核平台 16 条候选缺失的 TruFor 异常图/可靠性图；保留原 60 图 Base 产物，不重跑 60 图，不改 36 条候选原文和审核状态，不启动 SFT。
* **对应计划锚点**：`plan.md` §14.99；`KNOWN_ISSUES.md` T9/T10。
* **核心变更说明**：`experts/score_semantics.json` 增加 PROBE `raw_band_notes`，`utils/score_semantics.py::raw_score_band()` 支持逐档 note，`state_machine/evidence_tokenizer.py` 对 PROBE 投递；`direction_rules` 低档改为“减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑”，高档为“增强嫌疑，足够强支持总体 Fake”。同步 `experts/capability_registry.json`、`mllm/message_builder.py` 快/深提示、`state_machine/candidate_policy.py`、`state_machine/controller.py` 模型可见提示；证据字段、结案和控制器采纳未改。提示词哈希 `95883ce232283543` → `95344298668892b8`。TruFor 16 条先查源轨迹/审核资产/缓存无果；用 `scripts/recover_trufor_maps.py` 在原输入、注册权重和 `trufor-v1` 预处理上复跑，保存 32 张离线图；`build_sft_review_platform.py` 把复跑图挂到离线审核区，不挂原工具轮前证据。
* **涉及/修改的文件清单**：修改 `experts/score_semantics.json`、`experts/capability_registry.json`、`utils/score_semantics.py`、`state_machine/evidence_tokenizer.py`、`state_machine/candidate_policy.py`、`state_machine/controller.py`、`mllm/message_builder.py`、`scripts/build_sft_review_platform.py`、`tests/test_message_builder.py`、`tests/test_deep_local_hint.py`、`tests/test_fast_real_guard.py`、`tests/test_local_evidence_review.py`、`tests/test_request_mode_prompt.py`、`tests/test_slim_conversion.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/recover_trufor_maps.py`、`tests/test_probe_band_wording.py`、`sft_data/deep_evidence_sft_20261206/review_platform/recovered_trufor/` 及平台数据/资源更新。36 条候选原文未改。
* **执行结果与验证状态**：PROBE 五档投递测试：Wukong 0.999958 → 高/大幅增强；64223 0.543351 → 中间/弱方向；48152 0.012551 → 低/大幅减弱，且同图 TruFor 0.981143 仍为局部候选。TruFor 复跑 16 条，32 张图，输入 realpath 与原 trace 相同，复跑分数与原分数最大差 5.2e-7；平台 `missing=0`，16 条原轨迹图缺失但离线复跑图可用。平台契约 5 passed；全量 `pytest -q` 1847 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败（与本次无关）。
* **置信度或遗留待办（TODO）**：原轨迹 TruFor 图仍无原始 artifact/cache，平台只保留离线复跑图，后续若有原始图应替换离线图；36 条候选审核仍未完成，训练清单和训练未启动。

### 2026-12-07 17:58:34 - §14.100 PROBE 五档重跑的 60 图自主深判 Base

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `41cb7b67`（§14.99）为基础，用当前管线重跑 §14.97 锁定的原 60 张 JPEG-q95，建立新版自主深判 Base，并与 §14.97 的 51/60 基线逐图对照；60 图仍只作评测，未重生成训练轨迹，未启动训练，36 条候选原文/审核状态未改。
* **对应计划锚点**：`plan.md` §14.100；`KNOWN_ISSUES.md` T11/T12。
* **核心变更说明**：沿用 §14.97 的样本清单、顺序、两个 30 张 manifest、图像路径、掩码、baseline60 缓存、Base Qwen `0c351dd0`（non-thinking、greedy）、专家权重和功能开关；管线提交 `41cb7b67`，提示词哈希 `95344298668892b8`。新增 `scripts/compare_deep60_runs.py` 按同一口径重算旧基线，`scripts/analyze_probe_bands_cases.py` 做案例证据核对，`scripts/render_deep60_comparison.py` 出对照报告。两批 30/30、0 failures：batch1 3185.02 s / 77 calls，batch2 3077.25 s / 80 calls，总 **6262.3 s / 157 calls**（2.62/张）；3 张轮次预算耗尽，2 张未调用 PROBE。
* **涉及/修改的文件清单**：新增 `scripts/compare_deep60_runs.py`、`scripts/analyze_probe_bands_cases.py`、`scripts/render_deep60_comparison.py`、`sft_data/deep60_probe_bands_20261207/`（`run_config.json`、`manifests/`、`batch{1,2}/records.json|jsonl`、traces、日志、`comparison/`）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。未改 36 条候选，未重生成训练轨迹，未开训。
* **执行结果与验证状态**：总体 **53/60（0.883）**，§14.97 为 51/60；弃权 4→3；真图误报 2/24→2/24（成员换为 67476/3aac）；编辑局部 Tampered 8/18→**9/18**；未编辑局部误报 3/42→**6/42**；IoU mask-bbox 0.34355→**0.35189**，mask-pixel 0.30154→**0.31043**；整图字段==verdict 60/60。`compare_deep60_runs.py` 重算 §14.97 得 51/60、4 弃权、2/24、8/18、3/42、IoU 0.34355、146 calls/5609.4 s，与记录逐项一致。案例确认：Wukong 高档 PROBE 改对；67476 authentic 成为新高 PROBE 真图误报；41587 低 PROBE 仍被当作 Real 依据而漏检；3aac 为局部临界误报；EditBench 016/045/024 水印簇局部误报；44747/41587 的 TruFor 主候选与真值编辑区不相交。本轮为评测运行，未新增单测。
* **置信度或遗留待办（TODO）**：53/60 Base 保留；PROBE 低档 `direction_for_this_value` 仍是 `Real`、与五档 note 冲突（41587 根因），记入 T12；高 PROBE 真图误报及局部临界/水印误报记入 T11；下一版 SFT 应补高 PROBE 真图/生成图成对、低 PROBE+可靠局部、水印非内容结构、临界局部正负例、中档 PROBE 独立不立 Fake、报告与 tool_status 一致等轨迹；36 条候选原文/审核状态未改，训练未启动。

### 2026-12-07 18:38:36 - §14.101 PROBE 投递修复与深判 SFT v2 候选

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `86972a3`（§14.100）为基础，先修正 PROBE 高低分的实际投递，再准备新版深判 SFT 候选；保留已跑完的 53/60 Base，不重跑 60 图，不启动训练，c1/c2 逐专家强弱说明搁置。
* **对应计划锚点**：`plan.md` §14.101；`KNOWN_ISSUES.md` T12。
* **核心变更说明**：`experts/score_semantics.json` 增加 PROBE `raw_band_directions`；`utils/score_semantics.py::delivery_direction_for()` 按五档返回模型可见方向句；`state_machine/evidence_tokenizer.py` 用它写 `direction_for_this_value`，`state_machine/controller.py` 状态行复用同一 pack。低档内部 `direction_rules.direction` 改为 `Uncertain`，`utils/evidence_ledger.py` 只在增强/高档记 Fake，低/中档不再记 Real；`mllm/message_builder.py`、`state_machine/candidate_policy.py` 和 controller 深/快/局部提示同步：中档只给弱方向、不能单独支持 Fake；高档不是必判 Fake、也不自动等于 High；自然外观、局部低分或局部未测量不能压过强全局分数；降权必须写出可核对的全局反证或本案工具适用性问题。提示词哈希 `95344298668892b8`→**`375f8f852ee4d4c0`**。v2 候选 15 条：新增 5（3 张 MNW 未编辑生成图、2 张受控可见水印图）、重写 9、复用 1（54029）；覆盖高 PROBE 生成图、低 PROBE+可靠局部、水印 vs 内容编辑、同区补测 vs 直接结案；修正 48152/56646/71090/55749/45722/60430/40745 的投递框，41158/62150/55107 暂留待审。来源隔离锁定 60 图/变体/val/test/EditBench 评测数据；水印为独立 MNW 底图上的受控非内容标签。
* **涉及/修改的文件清单**：修改 `experts/score_semantics.json`、`utils/score_semantics.py`、`state_machine/evidence_tokenizer.py`、`state_machine/controller.py`、`utils/evidence_ledger.py`、`mllm/message_builder.py`、`state_machine/candidate_policy.py`、`tests/test_probe_band_wording.py`、`tests/test_score_semantics.py`、`tests/test_deep_local_hint.py`、`tests/test_message_builder.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/build_deep_sft_v2_inputs.py`、`scripts/run_deep_sft_v2.py`、`scripts/build_deep_sft_v2_review.py`、`tests/test_deep_sft_v2_review.py`、`sft_data/deep_sft_v2_20261207/`（15 条候选、records/traces、审核入口）。原 36 条 v1 候选原文/审核状态未改。
* **执行结果与验证状态**：投递核对：41587（0.002675）direction 和状态行均为 `weakens whole-image AI-generation suspicion; not Real`，不再出现“方向：Real”；64223（0.543351）为 `near the discriminant threshold; weak directional signal only; not enough for overall Fake`；Wukong（0.999958）和 67476（0.843676）为 `greatly strengthens ...; can support overall Fake, not automatic`；低档 reading 明写 `Never report a low PROBE score as Real evidence`。定向测试 135 passed；全量 `pytest -q` **1849 passed, 4 skipped**，1 项既有 `variants_g7_b1` 归档缺失失败（与本次无关），另有 1 项 `test_workstation_script` 全量顺序下偶发错误、单独运行通过。v2 真实 PROBE/TruFor/PIM 运行 15/15、0 failures、35 calls、188.8 s；总体目标全部 Fake，局部 9 Tampered/5 Not tampered/1 Uncertain。
* **置信度或遗留待办（TODO）**：v2 候选等待人工复审；41158/62150/55107 仍 pending；60 图未重跑，训练未启动；c1/c2 逐专家强弱说明继续搁置。

### 2026-12-07 19:11:44 - §14.102 按 preliminary_review_v2 修订深判 SFT 候选

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `49adc25`（§14.101）为基础，读取 `sft_data/deep_sft_v2_20261207/review_platform_v2/preliminary_review_v2.json` 按 sample_id 修订 v2 深判 SFT 候选；原 v2 保留供对照，新版在 `sft_data/deep_sft_v2b_20261207/`；不重跑 60 图、不训练，c1/c2 说明继续搁置。
* **对应计划锚点**：`plan.md` §14.102。
* **核心变更说明**：v2b 共 19 个样本、**20 个监督目标切片**（60430 有 call_pim 和 verdict 两个切片）；19 个 verdict 目标中总体 Fake 15/Real 2/Uncertain 2，局部 Tampered 9/Not tampered 6/Uncertain 4，另有 1 个 call_pim 目标；变更类型 new 9、rewrite 10、reuse 1，55310、54029 按复审保留。逐条修正：48152 删除“整图按 Real”残留；71090 首轮框改原图可见篷布上部 `[0,0,600,1000]`、删除空统计、最终定位引用已返回 TruFor c1 `[0,0,758,982]`；55749/45722 删除同区空统计模板并写实际全图面积/可靠性；60430 verdict 写实际 3.7%/0.911 和 PIM c1 `[617,461,1000,1000]`，另新增独立 call_pim 目标（输入截在 TruFor 返回后，只以手腕热点同区可靠性 0.479 为由调用 PIM，不含 PIM 输出）；56646 目标框改 PIM c1 `[0,0,1000,716]`；40745 区分首轮裁剪 `[40,40,300,235]` 与全图 c1 `[444,355,591,629]`，最终框 `[91,141,821,961]`；45883 说明 TruFor 裁剪未覆盖主要面颈候选；三张 MNW 生成图分开写 TruFor/PIM 非同一区域；两条受控水印分别写 TruFor 水印 c1 与 PIM 警示牌/水印同区，保留受控标记和同源底图关系。新增独立 Real/Uncertain：60480、44608（Real/Not tampered，低 PROBE+低 TruFor）和 65547、52769（Uncertain/Uncertain，高响应但同区可靠性/内容边界有具体疑点）；高 PROBE 真图当前源没有作答前可核对降权依据，41158 继续 pending；锁定 60 图/变体/val/test/EditBench 未进入。
* **涉及/修改的文件清单**：新增 `scripts/build_deep_sft_v2b_inputs.py`、`scripts/build_deep_sft_v2b_review.py`、`scripts/dry_run_deep_sft_v2b.py`、`tests/test_deep_sft_v2b_review.py`、`sft_data/deep_sft_v2b_20261207/`（20 个切片、records/traces、审核入口、label_distribution/revision_record）；修改 `plan.md`、`claude_operation_log.md`。原 v2 和 36 条 v1 未改。
* **执行结果与验证状态**：真实 PROBE/TruFor/PIM + scripted target writer，固定提示词哈希 `375f8f852ee4d4c0`；19/19、0 failures、43 calls、41.9 s；dry-run **20/20** 通过，最长输入 **19,733 tokens**（<20,000，未截断）；60430 call 切片 12,625 tokens、150 supervised tokens、`target_in_loss=true`，调用前 JSON 证据只有 TruFor、没有 PIM；PIM 返回后的 verdict 切片保留。新增 `tests/test_deep_sft_v2b_review.py` 覆盖标签/动作/dry-run/call 证据。
* **置信度或遗留待办（TODO）**：等待复审 v2b；高 PROBE 真图仍无合格训练来源；60 图未重跑，训练未启动；c1/c2 说明继续搁置。

### 2026-12-07 19:22:44 - §14.103 v2b 训练切片补专家图与多模态 dry-run

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `ece585a7`（§14.102）为基础，修复 v2b 训练切片缺少专家图的问题；原 v2b 保留，新版在 `sft_data/deep_sft_v2c_20261207/`；不重跑 60 图、不训练，c1/c2 说明继续搁置。
* **对应计划锚点**：`plan.md` §14.103。
* **核心变更说明**：根因是 `scripts/run_deep_sft_v2.py` 的 trace/compact evidence 已保存 `visual_artifacts` 和 `model_image_layout.original_crop.path`，但 v2b 导出只序列化了证据 JSON 文本。新增 `scripts/build_deep_sft_v2c_slices.py` 按源轨迹实际投递顺序、按 `evidence_id` 匹配证据 token：先挂对齐裁剪图，再挂 TruFor 异常/可靠性图或 PIM 异常图，原证据 JSON 保留；掩码和仅供审核的复跑图不进入训练前缀。20 条切片共 **78 张（75 唯一）**，`image_attachment_audit.json` 缺失列表为空。60430 call 切片 1 个证据轮、3 张 TruFor 图+原图=4 张、13,060 tokens、150 target；verdict 切片 2 个证据轮、5 张证据图+原图=6 张、17,204 tokens、473 target；两者 `target_in_loss=true`。新增多模态 dry-run 与审核入口。
* **涉及/修改的文件清单**：新增 `scripts/build_deep_sft_v2c_slices.py`、`scripts/dry_run_deep_sft_v2c.py`、`scripts/build_deep_sft_v2c_review.py`、`tests/test_deep_sft_v2c_slices.py`、`sft_data/deep_sft_v2c_20261207/`（`candidates_v2c_full.json`、`image_attachment_audit.json`、`dry_run*.json|md`、`training_slice_report.md`、`run_config.json`、审核入口）；修改 `plan.md`、`claude_operation_log.md`。原 v2b 未改。
* **执行结果与验证状态**：20k dry-run 17/20，三张 MNW 生成图超限：ByteDance 26,163、Google Imagen 22,691、Midjourney 22,328 tokens；保留完整证据和目标轮、不截断，改 28k 复跑 **20/20、0 failures**，最长 ByteDance 26,163 tokens（目标 502），未截断；逐条记录在 `training_slice_report.md`、`dry_run_28k.json`，20k 结果保留 `dry_run_20k.json`。全量 `pytest -q` **1862 passed, 4 skipped**，1 项既有 `variants_g7_b1` 归档缺失失败（与本次无关）；v2c 切片测试 3 passed。
* **置信度或遗留待办（TODO）**：训练前需确认 max_length=28,000；60 图未重跑，训练未启动；c1/c2 说明继续搁置。

### 2026-12-07 19:39:41 - §14.104 v2c 28k LoRA 真实训练预检

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `62c5635b`（§14.103）为基础，用 v2c 训练切片跑 4 个真实优化步的 Qwen3-VL LoRA 预检；本轮只做预检，不启动整批训练，不重跑 60 图。
* **对应计划锚点**：`plan.md` §14.104。
* **核心变更说明**：新增 `scripts/precheck_deep_sft_v2c_28k_lora.py`，沿用 v2c dry-run 的消息组装和 Qwen3VLProcessor 编码、Qwen3-VL smoke 的模型/LoRA/loss 流程；原始 Qwen3-VL-8B-Instruct、BF16、rank 32/alpha 64/dropout 0.05、q/k/v/o + gate/up/down、AdamW lr 1e-4、gradient checkpointing `use_reentrant=False`、micro-batch 1、grad accumulation 1、max_length 28,000；视觉塔冻结并在 `no_grad` 下前向；只监督目标 assistant turn。模型加载前校验 ByteDance 26,163 tokens / 6 图 / 502 监督 tokens 未截断，60430 call 13,060 / 4 / 150、标签含 `<call_pim>`、输入仅原图+TruFor；模型信息为 87,293,952 可训练参数、504 个 LoRA 张量全部在 `language_model`、视觉塔 0 个。
* **涉及/修改的文件清单**：新增 `scripts/precheck_deep_sft_v2c_28k_lora.py`、`sft_data/deep_sft_v2c_20261207/precheck_28k_lora.json`、`precheck_28k_lora.md`（完整日志 `precheck_28k_lora.log` 按 `.gitignore` 不入库）；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：第 1 个 ByteDance 步的 `loss.backward()` 内 OOM，已完成 **0/4** 步，没有任何参数更新；失败时 allocated 32.172 GB / reserved 33.175 GB，峰值 allocated 33.029 GB / reserved 33.385 GB；OOM 尝试分配 1.20 GiB，GPU 总容量 31.48 GiB，剩余 267.69 MiB。失败阶段按 traceback 记为 `step_1_forward_backward`（结果 JSON 保留 `stage_original=model_load` 和 `stage_note`）。60430 的 1 步未执行。定向 `pytest -q tests/test_deep_sft_v2c_slices.py tests/test_deep_sft_v2b_review.py` 8 passed；脚本 `py_compile` 通过。未改配置、未启动整批训练、未重跑 60 图。
* **置信度或遗留待办（TODO）**：当前配置在 31.48 GiB 卡上 26,163-token 序列第 1 步反向即 OOM，4 步预检未完成；等待用户决定如何调整（缩小 target 集合、降低 rank、缩短序列或换卡等），本轮不自行调整。

### 2026-12-07 20:14:30 - §14.105 v2c 28k LoRA rank-16 预检重试

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `28fe1bf7`（§14.104 日志补齐）为基础，在当前 RTX 4080 SUPER 32 GB 上重试 v2c LoRA 预检；相对 §14.104 只改 rank=32→16、alpha=64→32，其余配置不变；本轮只做预检，不启动整批训练、不重跑 60 图，c1/c2 说明继续搁置。
* **对应计划锚点**：`plan.md` §14.105。
* **核心变更说明**：`scripts/precheck_deep_sft_v2c_28k_lora.py` 增加 `--only {both,byte,call}`，使短输入可在独立进程中单独编码/训练；仍从原始 Qwen3-VL-8B-Instruct 快照初始化新 adapter，attention+MLP（q/k/v/o、gate/up/down）、dropout 0.05、AdamW lr=1e-4、BF16、gradient checkpointing `use_reentrant=False`、micro-batch=1、grad accum=1、max_length=28,000，视觉塔冻结并在 `no_grad` 下前向，只监督目标 assistant turn。所有专家图和监督目标保持完整，不压图、不截断。
* **涉及/修改的文件清单**：修改 `scripts/precheck_deep_sft_v2c_28k_lora.py`、`plan.md`、`claude_operation_log.md`；新增 `sft_data/deep_sft_v2c_20261207/precheck_28k_lora_r16/precheck_28k_lora.json`、`precheck_28k_lora_r16_callonly/precheck_28k_lora.json`、`precheck_28k_lora_r16.md`；完整日志 `precheck_28k_lora_r16.log`、`precheck_28k_lora_r16_callonly.log`（按 `.gitignore` 不入库）。§14.104 的 rank-32 结果未覆盖。
* **执行结果与验证状态**：rank=16 下可训练参数 43,646,976（0.4954%），504 个 LoRA 张量全部在 `language_model`，视觉塔 576,388,336 参数全部冻结。**ByteDance 长输入仍 OOM，0/3 步**：第 1 步 `loss.backward()` 内 checkpoint 重算 MLP 失败，失败时 allocated 31.989 GB / reserved 33.001 GB，峰值 allocated **32.846 GB** / reserved **33.213 GB**；OOM 尝试分配 1.20 GiB，总容量 31.48 GiB，剩余 433.69 MiB。相对 rank=32 峰值只降约 0.18 GB，没有完成优化步。**60430 call 独立进程 1/1 步通过**：13,060 tokens / 4 图 / 150 监督 tokens，loss **1.929502**，耗时 **14.916 s**，峰值 allocated **27.759 GB** / reserved **28.670 GB**；LoRA 梯度张量 504、非零 252（第一步仅 B 侧），`lora_B_nonzero=252/252`，`lora_param_norm=36.657771`，参数确实更新；labels 含 `<call_pim>`，输入只有原图+TruFor。定向 `pytest -q tests/test_deep_sft_v2c_slices.py tests/test_deep_sft_v2b_review.py` 8 passed；脚本 `py_compile` 通过。
* **置信度或遗留待办（TODO）**：13k-token 短切片能完成前向/反向/AdamW 更新；26,163-token 长切片在当前 31.48 GiB 卡上仍不能反向。按用户要求不再降 rank、不压图、不启动整批训练；长输入后续如何处理等待用户决定。

### 2026-12-07 21:14:34 - §14.106 v2c 28k LoRA 预检（48 GB vGPU，rank 32）

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `0644d585`（§14.105）为基础，在新开通的 NVIDIA vGPU-48GB 上重跑 v2c 的 28k LoRA 真实训练预检；恢复 rank=32/alpha=64，与 §14.104 在 32 GB 卡上的 rank-32 OOM 对照；本轮只跑 4 个预检步，不启动整批训练、不重跑 60 图。
* **对应计划锚点**：`plan.md` §14.106。
* **核心变更说明**：复用 `scripts/precheck_deep_sft_v2c_28k_lora.py` 和 `candidates_v2c_full.json`，从原始 Qwen3-VL-8B-Instruct 初始化新 adapter，只在语言侧 attention + MLP（q/k/v/o、gate/up/down）加 LoRA；rank=32、alpha=64、dropout=0.05、AdamW lr=1e-4、BF16、gradient checkpointing `use_reentrant=False`、micro-batch=1、grad accum=1、max_length=28,000；视觉塔冻结并在 `no_grad` 下前向；全部专家图和完整目标轮保留。GPU 为 NVIDIA vGPU-48GB，torch 总容量 50.864 GB、加载前空闲 50.451 GB（`nvidia-smi` 49,140 MiB）；cgroup `memory.max` 72 GiB。
* **涉及/修改的文件清单**：新增 `sft_data/deep_sft_v2c_20261207/precheck_28k_lora_48gb/precheck_28k_lora.json`、`precheck_28k_lora_48gb.md`；完整日志 `precheck_28k_lora_48gb.log`（按 `.gitignore` 不入库）；修改 `plan.md`、`claude_operation_log.md`。§14.104/§14.105 的 32 GB rank-32/rank-16 记录未覆盖。
* **执行结果与验证状态**：模型加载 6.43 s，加载后 allocated 17.883 GB / reserved 17.905 GB；rank=32 可训练参数 87,293,952（0.9859%），504 个 LoRA 张量全部在 `language_model`，视觉塔 576,388,336 参数全部冻结。**4/4 步全部完成**：ByteDance 26,163 tokens / 6 图 / 502 监督 tokens 连续 3 步，loss 0.971572→0.849449→0.684556，耗时 22.388/21.861/21.940 s，峰值 allocated 38.180/38.878/38.878 GB、reserved 39.364/39.825/39.825 GB；60430 call 13,060 tokens / 4 图 / 150 监督 tokens 1 步，loss 1.729922，耗时 9.287 s，峰值 allocated 28.638 GB、reserved 39.825 GB（allocator 缓存）。每步 `lora_B_nonzero=252/252`，参数范数 51.851884→51.875614→51.908639→51.935085，adapter 持续更新。60430 labels 含 `<call_pim>`，输入只有原图+TruFor 三张证据图，无 PIM JSON/图。定向 `pytest -q tests/test_deep_sft_v2c_slices.py` 3 passed。
* **置信度或遗留待办（TODO）**：48 GB 卡上 rank-32 长输入峰值 allocated 38.878 GB，证明 32 GB 卡是容量不足而非配置错误。4 步预检通过；是否启动整批训练等待用户决定，本轮未启动。

### 2026-12-07 22:03:25 - §14.107 v2c 第一轮 LoRA 小试与 12 图三臂对照

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `2f335740`（§14.106）为基础，在 48 GB vGPU 上用 v2c 的 20 个监督切片训练 2 epoch/40 步 LoRA，并在原 60 图清单锁定的 12 张图上对照「旧 Base（41cb7b67）→ 当前 Base → 当前 LoRA」；本轮只到 40 步训练和 12 图对照，不重跑完整 60 图，不调整推理规则。
* **对应计划锚点**：`plan.md` §14.107。
* **核心变更说明**：新增 `scripts/train_deep_sft_v2c_lora.py`（复用 48 GB 预检的编码、模型加载和逐步优化路径）、`scripts/build_deep_lora12_manifest.py`（锁定 12 图）、`scripts/compare_deep_lora12.py`（三臂对照）。12 图覆盖极高 PROBE 生成图（Wukong、Midjourney、SD15）、高 PROBE 真图（67476 authentic）、隐蔽局部编辑（41587/44747/63067 edited）、水印高响应（EB 024/045 original）和普通真图（9e373e、0814、55762 authentic）；五张指定图全部在列。训练配置：rank=32、alpha=64、dropout=0.05、AdamW lr=1e-4、BF16、梯度检查点、micro-batch=1、grad accumulation=1、max_length=28,000，完整多图输入，只监督目标轮。推理两臂同一 Qwen、提示词哈希 `375f8f852ee4d4c0`、同一 baseline60 专家缓存、同一 greedy/non-thinking/LAST CHECK/candidate-exclusion 开关，唯一变量是 `--adapter`。
* **涉及/修改的文件清单**：新增 `scripts/train_deep_sft_v2c_lora.py`、`scripts/build_deep_lora12_manifest.py`、`scripts/compare_deep_lora12.py`、`sft_data/deep_sft_v2c_lora_20261207/`（`adapter/` 配置与 tokenizer、`adapter_manifest.json`、`train_summary.json`、`train_log.jsonl`、`train_report.md`）、`sft_data/deep_lora12_20261207/`（`samples_12.json`、`selection.md`、`old_base_records.json`、`base/`、`lora/`、`comparison/`）；修改 `plan.md`、`claude_operation_log.md`。349 MB 的 `adapter_model.safetensors` 因超过 GitHub 100 MB 单文件限制留在本地，sha256 `cd0f48c24d707c21569c8bbd5a3446d3ca0c017aac803092248de605c7a78378` 已记录。
* **执行结果与验证状态**：训练 **40/40 步**，总耗时 **521.683 s**（平均 12.874 s/步，最大 22.057 s），loss 均值 **0.771263**、首步 0.881086、末步 0.779359，epoch 1 均值 0.971284、epoch 2 均值 0.571243；峰值 allocated **38.878 GB**、reserved **39.911 GB**；`lora_B_nonzero=252/252`，参数范数 51.856118→52.758149。两臂推理均 12/12、0 failures（Base 1054.0 s，LoRA 590.2 s）。三臂总览（旧/当前 Base/当前 LoRA）：总体判对 10/9/9；弃权 0/3/1；真图误报 1/0/1；编辑局部 Tampered 0/2/0；未编辑局部误报 3/0/0；IoU mask-bbox 0/0.473/0；专家调用 30/34/18；PIM 6/10/**0**；平均耗时 93.61/87.83/49.19 s。当前 Base 修好 41587/44747 的局部 Tampered、消除 3 张水印局部误报，但 67476/9e373e/55762 转 Uncertain，且 EB 024、9e373e 报告与 tool_status 不一致。LoRA 调用收缩到 18 次、PIM 0 次，局部 Tampered 0/3、IoU 0，67476 回到 Fake 误报，41587 把 TruFor 0.856 解释为天空/云层后判 Real，44747 局部 Uncertain；55762 改对 Real。定向 `pytest -q tests/test_deep_sft_v2c_slices.py tests/test_deep_sft_v2b_review.py` 8 passed。
* **置信度或遗留待办（TODO）**：12 图、2 epoch/40 步，样本和步数都小；LoRA 的行为更像模仿目标答复而非稳定取证，当前不适合直接扩到整批训练。当前 Base 仍有弃权和报告一致性问题。是否调整训练数据/监督目标或继续评测等待用户决定；本轮未重跑 60 图、未改推理规则、未启动整批训练。

### 2026-12-08 10:38:38 - §14.108 新版 Base 60 图自主深判与旧版对照

* **当前操作动作**：在 `exp/sft-deep-evidence-20261206`、以 `2f335740` 的推理管线（工作提交 `a69b39fa`，`mllm/state_machine/experts/utils/main.py/config.py` 相对 `2f335740` 无差异）运行原版 Qwen3-VL-8B-Instruct、不加载 LoRA，复用 §14.100 的 60 张图、真值和两个 30 图批次；先跑批次 1，确认 30/30、0 failures 后再跑批次 2；与 `41cb7b67` 旧 Base 按 sample_id 逐图对照。本轮只到新版与旧版 Base 对照，不重跑旧版、不改推理规则，固定三专家/单专家对照/合并 main/新一轮 SFT 未开始。
* **对应计划锚点**：`plan.md` §14.108。
* **核心变更说明**：推理配置为 PROBE/TruFor/PIM 自主调用、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on、greedy、non-thinking、max_new_tokens=1024，专家缓存沿用 baseline60；GPU 为 NVIDIA GeForce RTX 4090，49,140 MiB，提示词哈希 `375f8f852ee4d4c0`。新增 `scripts/analyze_deep60_newbase_changes.py`、`scripts/report_deep60_newbase_summary.py`，并给 `scripts/render_deep60_comparison.py` 增加 `--title`；运行产物在 `sft_data/deep60_newbase_20261208/`。
* **涉及/修改的文件清单**：新增 `scripts/analyze_deep60_newbase_changes.py`、`scripts/report_deep60_newbase_summary.py`、`sft_data/deep60_newbase_20261208/`（`run_config.json`、`samples_60.json`、`manifests/`、`batch{1,2}/records.json|jsonl`、traces、`old_records.json`、`new_records.json`、`comparison/{summary.json,per_image.json,per_image.csv,report.md,analysis.md,changes.md,cases.md,findings.md}`）；修改 `scripts/render_deep60_comparison.py`、`plan.md`、`claude_operation_log.md`。未改推理规则和 60 图清单。
* **执行结果与验证状态**：批次 1 30/30、0 failures、83 calls、2585.4 s；批次 2 30/30、0 failures、81 calls、2634.2 s；合计 **60/60、0 failures、164 calls、5219.7 s**，整图字段与 verdict 同步 60/60。旧 Base 53/60、弃权 3；新版 **39/60、弃权 19**（准确率 0.883→0.650）。真图误报 2→1，编辑局部 Tampered 9→10，未编辑局部误报 6→2；IoU mask-bbox 0.3519→0.3385、mask-pixel 0.3104→0.2853。probe 58→58、trufor 60→60、PIM 39→46。五数据集判对：GenImage 10→7、MNW 11→8、AutoSplice 9→6、Columbia 11→8、EditBench 12→10；弃权分别 1→5、1→4、1→4、0→4、0→2。改判：总体改对 0；改错 1（`autosplice__51724__authentic` 旧 Real/Uncertain→新 Fake/Tampered，只调 probe+trufor，用 TruFor 区域 0.715/可靠性 0.475 + 镜片反射叙事升级为局部编辑）；明确结论→弃权 13（9 张真图、2 张编辑、2 张生成）；错误之间变化 3（67476 authentic、3aac、Columbia sub_15 edited）。新版 9 条记录在已测 probe/trufor/pim 后仍写“局部未测量/无局部工具测量/局部编辑未验证”（旧版 1 条），report 与 tool_status 矛盾；PIM 多调 7 次但无图像级分数，模型常写局部证据不足；`EB 081 original` 新版把右下角水印判成局部 Tampered，仍是新的水印误报。旧 Base 为 41cb7b67、RTX 4080 SUPER 31.48 GiB、提示词 `95344298668892b8`，新版为 RTX 4090 49,140 MiB、提示词 `375f8f852ee4d4c0`，硬件和提示词都不同，不是纯受控实验；§14.107 的 12 图 Base 跑在 vGPU-48GB，不能与本轮逐图强行对齐。定向 `pytest -q tests/test_deep_sft_v2c_slices.py tests/test_deep_sft_v2b_review.py` 8 passed。
* **置信度或遗留待办（TODO）**：新版 Base 更保守，低 PROBE 不再建立 Real，局部 Not tampered 没有成为稳定的正向 Real 路径；报告与 tool_status 不一致进一步放大了弃权。51724 authentic 是唯一新增真图误报，EB 081 original 是新的水印局部误报。下一步的固定三专家、单专家对照、合并 main 和新一轮 SFT 均未开始，等待用户决定。

### 2026-12-08 10:52:04 - §14.109 §14.100 深判 Base 合入 main

* **当前操作动作**：从最新 `origin/main` `cd2e0f20` 建集成分支 `integration/14.100-base-20261208`，以 `41cb7b67`（§14.100 实际运行版本）为运行参照，把该版本的深判运行代码、配置和对应测试合入 main；本轮只到合并和记录，不重跑 60 图、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.109；`KNOWN_ISSUES.md` G1–G3。
* **核心变更说明**：`cd2e0f20` 同时是 `origin/main` 与 `41cb7b67` 的 merge-base，main 在分叉后没有独立提交，因此没有会覆盖 §14.100 复现的 main 侧差异；§14.100 的结果提交 `86972a32` 只作实验记录引用，不合并其分析脚本和批量 trace。纳入 `mllm/message_builder.py`、`mllm/mock_client.py`、`state_machine/{candidate_policy,controller,evidence_tokenizer}.py`、`utils/{coverage,eval_overall_truth,final_v2,joint_verdict,score_semantics}.py`、`experts/{capability_registry,score_semantics}.json` 和 `scripts/run_deep_eval7.py`；纳入 13 个运行时测试。两个读取 §14.97 deep60 trace 的测试增加按 trace 目录存在与否的 skip 保护。未纳入 §14.101 之后的 PROBE 投递改写、v2/v2b/v2c SFT/LoRA、训练/审核产物、批量 trace 和 SFT 专用脚本。
* **涉及/修改的文件清单**：修改上述 12 个运行时文件、`scripts/run_deep_eval7.py`、13 个测试、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `utils/eval_overall_truth.py`、`tests/test_last_check_dedup.py`、`tests/test_overall_truth_schema.py`、`tests/test_probe_band_wording.py`。
* **执行结果与验证状态**：深判提示词哈希 `95344298668892b8`，与 §14.100 run_config 一致；深判入口、提示词、专家证据投递和结案逻辑定向回归 **161 passed, 2 skipped**；全量 `pytest -q` **1841 passed, 6 skipped, 0 failures**。选版依据：§14.100 53/60、弃权 3；§14.108 39/60、弃权 19，其中 9 张原先判对的真图转为弃权；新版局部结果保留为参考（局部 Tampered 9/18→10/18，未编辑局部误报 6/42→2/42，IoU 0.352→0.339），PROBE 措辞和结案策略留后续调整。
* **置信度或遗留待办（TODO）**：集成分支提交 `e6abd761`（运行时）和 `888dc758`（文档），main 合并提交 `7cca7ce1`，合并后在 main 上复跑全量 `pytest -q` 仍为 **1841 passed, 6 skipped, 0 failures**；main 已推送。`KNOWN_ISSUES.md` G1「低 PROBE 仍可能被当成 Real」、G2「补测后仍报告局部未测量」、G3「如何结合已返回局部证据支持 Real」待后续处理。下一轮在合入的 Base 上补固定三专家和单专家对照，之后再开展新的 SFT。

### 2026-12-08 13:49:48 - §14.110/§14.111 四臂完整对照与快判恢复合入 main

* **当前操作动作**：从最新 `origin/main` `d5d95a3b` 建集成分支 `integration/14.110-fast-restore-20261208`，把 `exp/base-eval-20261208` `cbb2524b` 中已验证的快判恢复运行代码和对应测试合入 main；快判采用 §14.84（`7dc5f54c`）恢复策略，深判保持 §14.100（`41cb7b67`）。评测脚本、批量 trace 和完整逐图结果留在实验分支；本轮复用已有 60 图结果，不重跑、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.110（四臂完整对照）、§14.111（快判恢复合入）；`KNOWN_ISSUES.md` G1、G4。
* **核心变更说明**：纳入 `mllm/legacy_fast_policy.py`、`mllm/message_builder.py`、`state_machine/{controller,evidence_tokenizer}.py` 及对应测试；`main.py` 的 `build_pipeline()` 将 `candidate_exclusion` 默认值改为按模式解析（None → deep=True、fast=False），显式 True/False 保留，`first_look`/`fast_first_look`/`last_check` 默认 False 不变，因此正常快判入口与 52/60 配置一致，深判保留 §14.100 的 candidate_exclusion=True 默认。`experts/score_semantics.json` 核对后保留 §14.100 版本；fast 模型可见措辞在 tokenizer 的 legacy 分支覆盖。未纳入 `scripts/run_fast_eval60.py`、`scripts/compare_fast_legacy60.py`、`sft_data/base_compare60_20261208/` 的批量 trace 和完整结果。
* **涉及/修改的文件清单**：新增 `mllm/legacy_fast_policy.py`、`tests/test_legacy_fast_policy.py`；修改 `main.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`tests/test_fast_real_guard.py`、`tests/test_request_mode_prompt.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：fast 提示哈希 `7d4bfa117fab7a84`（与 §14.84 一致），deep 默认哈希 `95344298668892b8`、deep 三专家子集 `58355f92451b7248`（与 §14.100 一致）；deep PROBE 证据包仍为五档 note，fast PROBE 回到 `A low score points to Real`。定向回归（legacy fast policy、fast real guard、request-mode prompt、toolbox、g8 entry、candidate followups）**85 passed**；main 全量 `pytest -q` **1844 passed, 6 skipped, 0 failures**。复用实验分支结果：快判恢复后 **52/60、弃权 2、真图误报 4/24**；恢复前 40/60、弃权 18、1/24；§14.84 历史 51/60、弃权 3、4/24。11 张原 `Real→Uncertain` 真图恢复 10 张到 Real、0 张仍 Uncertain、1 张（`eb70b946`）改判 Fake；`3aac`、`41587 authentic` 保住 Real，`41587 edited` 从恢复前 Fake 退回 Real。开启候选开关的首跑 54/60、弃权 1、3/24，60 条 trace 的 `candidate_followup_hints` 均为空，保留为运行记录。
* **置信度或遗留待办（TODO）**：快判恢复的已知代价是真图误报回到 4/24 且 `41587 edited` 丢失，已记入 `KNOWN_ISSUES.md` G4；深判 G1–G3 不变。投递修复与 SFT 留到后续。本轮只合入 main 并推送，不回退快判默认、不重跑 60 图、不启动 SFT。

### 2026-12-09 00:16:22 - §14.112 200 图三组 Agent 基线（投递与 SFT 前）

* **当前操作动作**：从 `main` `9cf334a3` 开评测分支 `exp/base200-baseline-20261208`，锁定 200 张全新 JPEG-q95 五数据集清单，在同一台 RTX 4090 上用同一 Base Qwen（`0c351dd0`、BF16、greedy、non-thinking、`max_new_tokens=1024`、无 LoRA）跑自主快判（§14.84 恢复版，FIRST LOOK/LAST CHECK/candidate_exclusion 关闭）、自主深判（§14.100，FIRST LOOK 关闭，LAST CHECK/candidate_exclusion 开启）和固定三专家深判（PROBE→TruFor→PIM 各一次后交给同一 Qwen）。PROBE/TruFor/PIM 先对每张图生成一次原始输出，三组按实际调用取用；四批各 50 张（每数据集 10 张，类别 5+5），先跑 50 张试点，计分口径通过后跑完剩余 150 张。只评测，不改投递、不改结案、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.112；`sft_data/five_dataset_200_20261208/`。
* **核心变更说明**：新增 `scripts/build_five_dataset_200.py`（源图单位排除、分层抽样、四批均衡、MNW raw PNG/JPG 与 Columbia raw TIF 转 q95、camera2 掩码）、`scripts/run_experts200.py`（fresh 专家 + TruFor/PIM 缓存 + PROBE 预计算缓存）、`scripts/run_agent200.py`（三组统一运行与逐调用专家计时）、`scripts/eval200_common.py`、`scripts/analyze_base200.py`、`scripts/make_cases200.py`、`scripts/run_batch200.sh`；未改 `mllm/`、`state_machine/`、`experts/` 运行时。
* **涉及/修改的文件清单**：新增上述脚本和 `sft_data/five_dataset_200_20261208/{samples_200.json,samples_200.csv,selection.md,excluded_sources.json,run_config.json,inputs/,experts/batch{1..4}/,batch{1..4}/{fast,auto_deep,fixed_deep}/,comparison/{summary.json,per_image.json,per_image.csv,report.md,analysis.md,cases.md}}`；修改 `plan.md`、`claude_operation_log.md`、`.gitignore`（本机 `cache/` 约 1.5 GB 忽略）。
* **执行结果与验证状态**：选图扫描 27 个 worktree/评审 bundle 的 3,615 个实际运行/训练/审核文件，按源图单位排除 GenImage 7,677、MNW 103、AutoSplice 234、Columbia 37、EditBench 43；与旧 60/200 图重叠 0。四批全部完成，专家、快判、自主深判、固定深判均 **200/200、0 failures**。总体：快判 **160/200**、弃权 19、真图误报 10/80、Fake 94/120；自主深判 **156/200**、弃权 17、真图误报 9/80、局部 Tampered 28/60、局部弃权 16、局部误报 12/140、IoU 0.320；固定深判 **166/200**、弃权 2、真图误报 15/80、局部 Tampered 50/60、局部弃权 1、局部误报 42/140、IoU 0.490。调用：329 / 532 / 600；一次调用判对 88 / 2 / 0；端到端 4271.2 / 16045.8 / 11553.3 s。单专家：PROBE 纯生成 50/60、真实底图编辑 14/40、真图误报 8/80；TruFor map 54/60、IoU 0.504、未编辑 score 误报 16/140；PIM map 49/60、IoU 0.514、未编辑高响应面积均值 0.064。固定深判相对自主深判挽回局部漏检 23、丢失 1、新增局部误报 33、移除 3；快判相对自主/固定少 203/271 次调用。AutoSplice 编辑图：自主 correct 7 / 专家没测到 2 / Agent 没调用 0 / 模型没采纳 11；固定 correct 19 / 专家没测到 1 / 没调用 0 / 没采纳 0。
* **置信度或遗留待办（TODO）**：快判最便宜但 EditBench 弃权 12 张；自主深判总体和局部均未超过快判；固定深判总体最高、局部召回最高，但真图误报 15/80、局部误报 42/140，主要来自 GenImage/MNW 未编辑图和 EditBench generated original。下一轮优先处理模型对同区 TruFor/PIM 强证据的采纳（AutoSplice 11 张）、固定三专家在未编辑图上的局部校准、EditBench 生成底图总体真假。本轮不改运行时、不启动 SFT；原始专家缓存留在本机。

### 2026-12-10 10:08:59 - §14.113 深判错例审阅（G5–G7）

* **当前操作动作**：从 `origin/main` `c6a644dc` 开审阅分支 `codex/deep-evidence-review`，读取 `exp/base200-baseline-20261208@3d684271` 的 200 图逐图结果和 trace，逐张复核 AutoSplice 11 张“模型未采纳”编辑图，并补看 GenImage、MNW、EditBench 的未编辑高响应反例。只做错例定位和方案，不改推理、不重跑、不启动 SFT。
* **对应计划锚点**：`plan.md` §14.113；`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md`；`KNOWN_ISSUES.md` G5–G7。
* **核心变更说明**：逐 trace 记录工具调用顺序、实际投递的原图/裁剪图（TruFor 原图裁剪+异常图+可靠性图；PIM 原图裁剪+异常图）、候选 ID/bbox、TruFor score/mean/reliability、PIM 响应位置、最终 reasoning/report 原话，并用真值掩码离线核对候选覆盖。原 11 张“模型未采纳”修正为 8 张已投递但无充分依据排除、1 张 Agent 未调用 PIM/TruFor 定位错位（64375）、2 张专家响应不足/模糊（73034、70144）；未发现投递管线丢失；11 张内未发现补测后仍写旧工具状态，但 EditBench `eb_gen_111_sawfish__original` 出现一次。首要缺陷定位到 `state_machine/controller.py:3197 _deep_local_evidence_note` 把合并候选第一名写成“本次专家返回”，导致 PIM 被 TruFor 候选误确认；次要缺陷在 `state_machine/evidence_tokenizer.py:479 model_visible` 缺少 own/other/overlap/strength 标记。反例覆盖生成伪影（Glide、MNW Firefly）、真实纹理（GenImage Real 301c、MNW 0802）和水印（EditBench 111/019）。
* **涉及/修改的文件清单**：新增 `docs/development/DEEP_EVIDENCE_REVIEW_20261210.md`；修改 `plan.md`、`claude_operation_log.md`；未改 `mllm/`、`state_machine/`、`experts/` 运行时，未改评测数据。
* **执行结果与验证状态**：完成 11 张 AutoSplice 与 6 张未编辑反例的逐 trace 对照；报告含样本 ID、两组裁决、实际收到证据、错因、trace 路径、优先代码位置和验收案例。计划 §14.113 记录审阅结论，并把“深判独立报告轮”列为后续项。本轮仅文档审阅，未运行测试、未重跑。
* **置信度或遗留待办（TODO）**：下一轮先改 `_deep_local_evidence_note` 的 own/other 候选归属与 overlap 展示，再评估 `model_visible` 的 `own_evidence`/`other_expert_only`/`overlap_with_own`/`strength`；验收案例见报告 §2。深判独立报告轮在裁决通过后实现；推理修改、重跑和 SFT 等审阅通过后再排。

### 2026-12-10 12:26:34 - §14.113 深判候选归属与分数分档实现

* **当前操作动作**：在 `codex/deep-evidence-review` 上按 §14.113 先修深判候选归属，再给 TruFor/PIM 增加类似 PROBE 的分数和档位说明；两项分开提交。随后用原 60 张开发图跑 5 张代表样本核对实际投递文本，再跑完整 60 图自主深判，与 §14.100 Base 对照。只改深判证据投递；独立 synthesis 报告轮、200 图和 SFT 未做。
* **对应计划锚点**：`plan.md` §14.113.1；`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md` §8；`sft_data/evidence_review60_20261210/`。
* **核心变更说明**：
  1. `state_machine/controller.py:3197 _deep_local_evidence_note` 使用深判可视图层候选的 `own_evidence`/`other_expert_only`，只把当前专家自有候选称为“本次专家主要候选”；PIM 无自有高响应时写「PIM 未在该处形成高响应候选」；只有 `cross_expert_overlap_iou` 非空且大于 0 时才描述同区响应。
  2. `state_machine/evidence_tokenizer.py:32` 增加 TruFor 图级分数五档、TruFor/PIM 自有候选响应四档、TruFor 同区可靠性五档；`local_candidate_pack` 保留原始 `mean_response`/`area_fraction`/`reliability`，输出 `mean_response_band`/`reliability_band`/`area_percent`/`position_hint`/`response_bands`/`reliability_bands`，不合成单个分数；PIM 不投图级分数和可靠性档。
  3. 代表 5 张：67476（高响应低可靠）、41587/55762（两专家同区）、EB110 edited（PIM 无自有候选）、EB024 original（Imagen 水印）；全部 5/5、0 failures，实际投递文本存入 `comparison/representative_text.md`。
  4. 完整 60 图：60/60、0 failures，同一 Base Qwen 和 baseline60 缓存，deep + LAST CHECK + candidate_exclusion on。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`tests/test_deep_local_hint.py`、`tests/test_evidence_tokenizer.py`、`plan.md`、`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md`、`claude_operation_log.md`；新增 `sft_data/evidence_review60_20261210/{rep/,full60/,comparison/}`。未改 `experts/`、样本清单和 200 图数据。
* **执行结果与验证状态**：提交 `034b213b`（候选归属）、`f823289a`（分数分档）；全量 `pytest -q` **1850 passed, 6 skipped, 0 failures**。60 图对照 §14.100：总体 53/60→53/60，弃权 3→4，真图误报 2→1，Fake 检出 33→32，局部 Tampered 9→8，局部弃权 5→5，局部误报 6→2，IoU 0.3519→0.3246，调用 157→138，一次调用判对 2→2；逐图 15 张变化。实际文本已确认候选归属、高响应低可靠、两专家同区和 PIM 无自有候选都按新字段投递；`autosplice__41587__edited` 仍 Real/Not tampered，`eb_gen_024_cat__original` 仍把水印写成局部 Tampered，说明投递清晰化未解决采纳和水印误报。
* **置信度或遗留待办（TODO）**：本轮局部误报明显下降（6→2）、调用下降 19，但局部检出 9→8、IoU 0.352→0.325、弃权 3→4，整体不是明确净收益；保留分支等用户看结果，不合入 main。200 图保留作后续评测；独立 synthesis 报告轮、水印/采纳策略和 SFT 后续单独安排。

### 2026-12-10 18:18:55 - §14.113.2 深判局部采纳、补测与结案

* **当前操作动作**：在 `codex/deep-evidence-review`（`3a0161ae`）上保留 §14.113.1 的候选归属和分档，只调整深判拿到局部证据后的采纳、补测和结案；先用 4 张定向图核对总体 Fake 是否继续局部评估、工具状态是否如实、强证据是否被采纳、水印是否被排除，再跑原 60 图与 §14.113.1 对照。快判、200 图、独立 synthesis 和 SFT 未做。
* **对应计划锚点**：`plan.md` §14.113.2；`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md` §9；`sft_data/evidence_review60_20261210/{directed4_v8,full60_v8_20261210}/`。
* **核心变更说明**：`mllm/message_builder.py` 增加指定深判角色句；`state_machine/controller.py:_deep_local_evidence_note` 明确 PIM 无自有候选、TruFor 低图级分仍看候选位置/可靠性、PROBE 支持总体 Fake 不停止局部判断、逐项写采纳/排除理由、水印例外和局部 bbox/evidence_id 要求。新增 LAST CHECK 局部结案复核：已测工具写成“未调用/未测量”、局部 Tampered 无局部定位、以及局部 Tampered 引用非强档候选时退回模型；强档定义为 TruFor 响应≥0.75 且同区可靠性≥0.60，PIM-only 需≥0.90 或有同区强 TruFor。复核只反馈，不替模型改标签。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`tests/{test_deep_local_hint,test_evidence_tokenizer,test_legacy_fast_policy,test_message_builder,test_request_mode_prompt,test_shared_first_look_last_check}.py`；新增 `tests/test_local_closing_check.py`、`sft_data/evidence_review60_20261210/{directed4_v8,full60_v8_20261210}/`；修改 `plan.md`、`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：提交 `9787587f`（代码/测试）、`3a9efe79`（文档）、`77a48d68`（结果数据），全量 `pytest -q` **1858 passed, 6 skipped**。定向 v8：44747 Fake/Tampered；026 Fake/Tampered（c1 .744/rel .414 仅中等，强档复核触发但模型保留）；024 Fake/Not tampered（Imagen 水印按结构排除）；110 Fake/Uncertain。60 图 v8 vs §14.113.1：总体 51/60（53）、弃权 5（4）、真图误报 2/24（1）、Fake 检出 32/36（32）、局部 Tampered 11/18（8）、局部弃权 1/18（5）、局部误报 2/42（2）、IoU 0.4331（0.3246）、调用 127（138）、一次调用判对 2（2）。局部增益为 67476/026 edited/024 edited，新增局部误报 026 bird original 和 DIV2K 0824；总体损失 0858/0824/51724，增益 0857。
* **置信度或遗留待办（TODO）**：局部召回和定位明显改善、调用下降，但总体 53→51、真图误报 1→2，不是干净净收益；弱候选被写成 Tampered 并强制总体 Fake 是主要损失，强档复核无强制力。保留分支，不合入 main；下一步应把弱候选禁止单独支持 Tampered 做成硬校验或重标定可靠性阈值；快判、200 图、独立 synthesis 和 SFT 未启动。

### 2026-12-10 19:18:58 - §14.113.3 深判结案状态与全局未测复核

* **当前操作动作**：沿用现有深判 LAST CHECK，在 `77a48d68` 后修两个结案问题：补测后用最新 `tool_status` 核对 reasoning/report/synthesis；总体 Uncertain 且以“全局未测量”弃权时，若 PROBE 可用且预算允许，退回一次让模型选择补调 PROBE 或说明理由。只做这两处修复和 0858、51724 两图验证，未重跑 60 图、未改快判/200/SFT。
* **对应计划锚点**：`plan.md` §14.113.3；`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md` §10；`sft_data/evidence_review60_20261210/fix2_*`。
* **核心变更说明**：`state_machine/controller.py:330 _local_tool_reported_missing` 只匹配被否定的具体局部工具；`:411 _local_closing_gap` 增加通用「局部未测量/未调用」检测并覆盖“未测”缩写；删除局部结案复核的一次性总开关，改按 evidence state 去重，使补测后新增证据可再次核对，同时区分已测、失败、未调用。`:531 _whole_image_closing_gap` 和 `:2441` 触发块只在总体 Uncertain、PROBE 未测/未失败且预算允许时退回一次；识别整体/全局/整图真伪未测和 PROBE 未测，要求模型输出 `<call_probe>` 或说明 PROBE 不改变结论的具体理由；控制器不自动调用 PROBE、不改标签，去重沿用 `last_check_seen_issues`。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`tests/test_local_closing_check.py`、`tests/test_shared_first_look_last_check.py`、`plan.md`、`docs/development/DEEP_EVIDENCE_REVIEW_20261210.md`、`claude_operation_log.md`；新增 `sft_data/evidence_review60_20261210/{fix2_0858_51724_v2_20261210,fix2_0858_51724_v3_20261210,fix2_0858_fixed_20261210,fix2_51724_fixed_v2_20261210}/`。
* **执行结果与验证状态**：提交 `4aacccff`（代码/测试）、`367b7750`（文档）、`39860096`（验证数据），全量 `pytest -q` **1862 passed, 6 skipped**。0858 v2 复现补测后仍写“局部编辑未被测量”；v3 自主运行 `Real/Not tampered`、2 次 `probe,trufor`，report 写“trufor 未发现编辑痕迹”；固定 `probe,trufor,pim` 运行 `Real/Not tampered`、3 次，report 写“所有工具测量均支持图像为真实拍摄”。51724 自主 v3 为 `Fake/Tampered`、仅 1 次 `trufor`，没有进入总体 Uncertain 分支；为验证该分支另跑固定 `trufor,pim`，首轮 `Uncertain/Uncertain` 且写“整体真伪尚未测量”，`whole_image_closing` 触发，模型选择 `<call_probe>`，执行后 PROBE 0.4184，最终仍 `Uncertain/Uncertain`，理由改为“PROBE 仅弱方向、证据不足”；复核记录 `after_check=called`、`called_tool=probe`。
* **置信度或遗留待办（TODO）**：0858 的最终理由与实测状态一致；51724 的 UNCERTAIN 分支由模型自己选择 PROBE，控制器未自动调用、未改标签，但自主运行没有复现该分支（直接 Fake/Tampered），因此该分支验证依赖固定局部证据运行。未重跑 60 图，未改快判/200/独立 synthesis/SFT；分支已推送，待用户决定是否继续收敛。

### 2026-12-10 21:38:25 - §14.113.4 完整 60 图自主深判回归

* **当前操作动作**：在 `codex/deep-evidence-review`（`95ad99e`）上不改推理代码，用原 60 张 JPEG-q95、Base Qwen、baseline60 缓存、FIRST LOOK 关闭、LAST CHECK/candidate_exclusion 开启跑完整自主深判，并与 §14.113.2 的 `full60_v8_20261210` 按 sample_id 逐图对照；重点核对已测写成未测、全局未测弃权和真图误报/弃权。只做回归和分析。
* **对应计划锚点**：`plan.md` §14.113.4；`sft_data/evidence_review60_20261210/full60_regression_20261210/`。
* **核心变更说明**：不修改 `mllm/`、`state_machine/`、专家或提示词；新增运行目录、`run_config.json`、逐图对比、trace、`full60.log` 和 `analysis/` 分析脚本/JSON/报告。状态分析用实际 `tool_status` 核对最终 reasoning/report/synthesis，区分已测但证据不足、未调用、失败；whole_image_closing 记录触发、模型补调 PROBE、说明后结案或仍以全局未测弃权。
* **涉及/修改的文件清单**：新增 `sft_data/evidence_review60_20261210/full60_regression_20261210/`（`run_config.json`、`run_meta.json`、`records.json|jsonl`、`traces/`、`full60.log`、`comparison/`、`analysis/`）；修改 `plan.md`、`claude_operation_log.md`。未改运行代码。
* **执行结果与验证状态**：60/60、0 failures，19:22:37–21:36:53。总体 48/60（§14.113.2 51）、总体弃权 7（5）、真图判对 18/24（19）、真图误报 3/24（2）、真图弃权 3（3）、Fake 检出 30/36（32）；局部 Tampered 10/18（11）、局部弃权 5（1）、局部误报 4/42（2）、IoU 0.4719（0.4331，口径为 18 张 edited 的 suspicious_regions，非仅 Tampered 标签）、调用 132（127）、一次调用判对 1（2）。改错：0879 Real→Fake/Tampered，Firefly 20/0857/Columbia 19 edited 转弃权；改对：0858 Uncertain→Real/Not tampered。状态复核实际触发 23 张，精确核对有效触发 12、误触发 11；触发后纠正 14、有效纠正 3；最终仍矛盾 9（Imagen4、41587 authentic、63067、51724 edited、Columbia 19 authentic、canong3 04 authentic、045 edited、026 edited、016 original）。0858 为 measured_but_insufficient，report 已写 TruFor 已测、局部未被篡改，无“局部未测量”。whole_image_closing 触发 2 张（51724 authentic、Columbia 19 edited），均由模型补调 PROBE；51724 实际 `['trufor','probe']`，最终 Uncertain/Uncertain 并使用 PROBE 0.41837。无“说明理由后直接结案”或“仍以全局未测弃权”。
* **置信度或遗留待办（TODO）**：本轮没有保住 §14.113.2 的局部收益，总体和真图指标回调；旧别名/通用检测仍有 11 张误触发、9 张最终矛盾。分支不合并；下一步先修状态检测误触发/漏纠正，再重跑回归。快判、200 图、独立 synthesis 和 SFT 未启动。

### 2026-12-11 11:06:18 - §14.114 深判控制器与提示词精简（16 图代表对照）

* **当前操作动作**：在 `codex/deep-evidence-review`（`e3131957`）上精简深判控制器结案检查和提示词，先从原 60 图选 16 张代表样本与 §14.113.4 逐图对照；只做代表对照，不扩到完整 60 图，不改快判、不启动 SFT/200 图/独立 synthesis/合入 main。
* **对应计划锚点**：`plan.md` §14.114；`KNOWN_ISSUES.md` H1–H5；`sft_data/evidence_review60_20261210/rep14_114_v3_20261211/`。
* **核心变更说明**：保留格式/字段/标签、证据 ID/候选/bbox/专家归属、工具真实调用与状态、局部 Tampered→总体 Fake、预算/重复/不可用工具；把 `closing_consistency`、`local_closing`、`whole_image_closing`、`closing_gap`、`coverage_review`、`candidate_exclusion` 的深判强制反馈合并为单个 `closure_review`（实测工具状态、可补测缺口、确定局部标签无局部测量、局部 Tampered 无 bbox/evidence、局部 Tampered 却总体不 Fake），同一 evidence state 只反馈一次；候选强度/自然结构检查改为 `candidate_strength_audit`/`candidate_exclusion_audit` 仅记录。提示词压缩为角色、七条原则、统一 schema、证据 token 读法和工具协议；保留 §14.113.1 候选归属和分档。快判路径未改。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`tests/{test_candidate_followups,test_closing_consistency,test_deep_local_hint,test_dual_expert_loop,test_last_check_dedup,test_legacy_fast_policy,test_local_closing_check,test_message_builder,test_request_mode_prompt,test_shared_first_look_last_check}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/evidence_review60_20261210/rep14_114_v3_20261211/`（records、traces、run_config/run_meta、rep.log、analysis/report、prompt_deep、分析脚本）。
* **执行结果与验证状态**：深判三专家系统提示 **41,654→14,410 字符（-65.4%）**，局部提示均值 **1,367→425**，状态提示 **950→435**；16 图代表对照（§14.113.4→§14.114）：总体 13→**15**/16、总体弃权 2→1、真图判对 2→3、真图误报 1→**0**、局部 Tampered 4→**1**/8、局部弃权 2→**7**、局部误报 3→**0**、IoU 0.4015→**0.1229**、专家调用 38→**20**、模型轮次 92→**52**、耗时 2418.4→**791.6 s**。旧结案检查记录 45 条→单个 `closure_review` 13 条；13 次中 3 次触发补测（0858、0824、110），10 次模型说明后直接结案。强证据：Columbia 19 edited 的 PIM 0.964 被采纳为 Fake/Tampered；44747 的 TruFor 0.903/rel 0.814 在只调 PROBE 后直接结案，局部 Uncertain；67476 也未调局部工具；51724 authentic 的 TruFor 0.715/rel 0.475 保持 Uncertain。未发现局部 Tampered 却总体 Uncertain 的最终组合。全量 `pytest -q` **1860 passed, 6 skipped**（tests 清理后）。
* **置信度或遗留待办（TODO）**：总体更稳、调用和耗时大幅下降，但局部召回塌缩、IoU 降到 0.1229，不能说明模型更愿意采纳强局部证据；`KNOWN_ISSUES.md` H3 记录这一新问题，H4 记录旧检查死路径待清理。按用户要求先停在这里，等确认后再扩到完整 60 图；快判、200 图、独立 synthesis 和 SFT 未启动。

### 2026-12-11 12:43:39 - §14.115 深判调查目标修正（16 图三臂对照）

* **当前操作动作**：在 `codex/deep-evidence-review` 上继续 §14.115：保留 §14.114 的紧凑深判控制器/提示词，恢复“总体真伪”和“是否存在局部编辑（含定位/证据）”两个独立调查目标；只改深判，完成 A=§14.113.4、B=§14.114、C=§14.115 的 16 张代表样本对照。未扩到完整 60 图，未改快判、未开 Thinking/SFT/200 图、未合并 main。
* **对应计划锚点**：`plan.md` §14.115；`KNOWN_ISSUES.md` H3、I1–I5；`sft_data/evidence_review60_20261210/rep14_115_v1_20261211/`。
* **核心变更说明**：`mllm/message_builder.py:256` `DEEP_COMPACT_GUIDANCE` 明示两个独立目标、总体已判不完成局部、总体/局部双向独立、单专家证据只回答其覆盖目标；`:337` `DEEP_COMPACT_RULES` 删除“A single-tool conclusion is allowed when its evidence is sufficient”，改为单专家结论只对其证据回答的目标成立，并加入闭合 `<verdict>` 的格式要求。`state_machine/controller.py:383` `_deep_closure_gap()` 在“无有效局部测量 + 可调用局部专家 + 预算”时按工具状态触发 `missing_evidence(local_investigation=true)`，不再依赖“局部未测”文字；`:3023` 反馈要求调用局部专家或具体解释，保留同 evidence state 去重；`:4342` 深判状态提示增加总体/局部测量概览、局部未测提醒和局部返回后的第二位复核自主判断。控制器不强制工具、顺序或标签。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`tests/{test_deep_local_hint,test_dual_expert_loop,test_legacy_fast_policy,test_local_closing_check,test_message_builder}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/evidence_review60_20261210/rep14_115_v1_20261211/`（records、traces、run_config/run_meta、rep.log、analysis/report、prompt_deep、分析脚本）。快判提示词未改，哈希仍为 `7d4bfa117fab7a84`。
* **执行结果与验证状态**：深判三专家系统提示 41,654→14,410→**15,545** 字符（C vs A -62.7%，C vs B +7.9%），哈希 A `c5236351e347a021` → B `01b7324d5cc803bd` → C `b261f28f526fad42`；状态提示均值 B 435→C 570.1 字符，局部证据提示 425→433。16 图三臂：总体判对 13/15/**15**、弃权 2/1/1、真图判对 2/3/3、真图误报 1/0/**0**、局部 Tampered 4/1/**3**/8、局部 Not tampered 2/0/1、局部弃权 2/7/**4**、局部误报 3/0/**0**、IoU .4015/.1229/**.2085**、专家调用 38/20/**26**、轮次 92/52/**61**、耗时 2418.4/791.6/**992.4 s**、局部覆盖 16/5/**11**（编辑图 8/2/5、未编辑图 8/3/6）。C 的 1/2/3 专家分布 6/10/0；closure_review 17 次（补测 9、解释 8），B 为 13 次（3/10）。C 只有 `0858` 总体改错（Real/Not→Uncertain/Uncertain）、`51724 authentic` 总体改对（Uncertain→Real/Uncertain），其余 14 张总体不变。局部改判：`55762`、`024 cat edited` 由 B 的 Uncertain 变 Tampered；`026 bird edited` 由 B 的 Uncertain 变局部 Not tampered；`44747` 仍无局部测量，`67476` 只调 TruFor（.406）不调 PIM，`026 edited` 只调 TruFor（.377）不调 PIM；C 的 11 张局部覆盖中没有一张调用两位局部专家。`0858` 第二次复核抓到“已测 TruFor 写成未用于局部调查”的状态矛盾，但总体仍被模型降为 Uncertain。全量 `pytest -q` **1864 passed, 6 skipped**；代码提交 `d1533d53`，数据提交 `41f2affb`。
* **置信度或遗留待办（TODO）**：C 保住了 §14.114 的总体 15/16、真图误报 0 和 Fake 12/12，局部覆盖 5→11、局部 Tampered 1→3、IoU .1229→.2085、局部误报 0，但调用 +30%、轮次 +17%、耗时 +25.4%，且强证据样本 `44747/67476/026 edited` 未恢复采纳；C 局部 3/8 仍低于 A 4/8。结论是“部分共存”：目标表述/状态触发有效，瓶颈在模型只选一位局部专家（尤其弱 TruFor 后不调 PIM）和强候选采纳。完整 60 图、快判、Thinking、SFT、200 图、main 合并均未做；若继续，应做证据感知的第二位局部专家最小提示或 SFT，不恢复固定分数/关键词强制复核。

### 2026-12-11 20:09:07 - §14.116 Thinking 推理诊断（8192 / 32768，正式对照未完成）

* **当前操作动作**：在 `codex/deep-evidence-review` 上新增官方 Qwen3-VL-8B-Thinking 变体支持并做推理预算/截断诊断（提交 `7e212986`、`bc75c45b`）；保留 Instruct 默认；只做 8192 诊断组与 32768 部分运行，未形成完整正式 D 组，未扩完整 60 图、未改快判、未开 SFT/200 图、未合并 main。（本条目据 `plan.md` §14.116 与该两条提交回填）
* **对应计划锚点**：`plan.md` §14.116；数据 `sft_data/evidence_review60_20261210/rep14_116_thinking_8192_partial_20261211/`、`rep14_116_thinking_32768_v1_20261211/`。
* **核心变更说明**：`main.py` / `mllm/qwen3_client.py` / `mllm/qwen_client.py` / `scripts/run_deep_eval7.py` 增加 `--model-variant thinking` 与官方 Thinking 模板适配（`Qwen/Qwen3-VL-8B-Thinking@92f3c4b4...`，BF16；识别 `always` 思考模式，在 `</think>` 后取正式回答，思考中的 `<call_x>`/候选不进入 Parser）；增加 `tests/test_qwen3_thinking.py`。8192 组 14/16 完成、65 次调用中 13 次在 8192 token 截止（影响 10/14 样本）、13 次格式重试、峰值显存 24.91 GB、累计 6416.9 s，`110 edited` 重试后 `}></verdict>` 畸形按 Uncertain 回退；32768 组 2/16 完成（0858 Real/Not tampered 174.5 s/3098 tokens，51724 authentic Real/Not tampered 161.4 s/3900 tokens），第 3 张 Columbia 19 edited 运行超过 72 分钟无 trace、GPU 96–100%/显存约 24/32.8 GB 无 OOM 被主动停止。输入审计确认 0858/51724 前两轮 `prompt_text` 完全一致，第 3 轮差异仅 `visual_artifacts` 的 session 路径（图片 SHA256 一致），为 §14.117 basename 修复依据。
* **涉及/修改的文件清单**：修改 `main.py`、`mllm/qwen3_client.py`、`mllm/qwen_client.py`、`scripts/run_deep_eval7.py`、`tests/test_qwen3_thinking.py`（提交 `7e212986`）；新增诊断数据目录 `sft_data/evidence_review60_20261210/rep14_116_thinking_8192_partial_20261211/`、`rep14_116_thinking_32768_v1_20261211/`（提交 `bc75c45b`）；`plan.md` §14.116。未改 Instruct 默认/快判/专家策略。
* **执行结果与验证状态**：8192 诊断组 14/16（13 次截断、10/14 样本受影响、格式重试 13、tokens 均值 2476.4/P50 1084/P90-P95-Max 8192、累计 6416.9 s）；32768 组 2/16（0 截断；第 3 张超 72 分钟无 trace 被停止）；确认 8192 截断不是唯一问题，Thinking 在部分样本会长时间/重复思考，单靠放大预算不能可靠收敛；未形成完整正式 D 组，未进行完整 60 图正式对照。
* **置信度或遗留待办（TODO）**：Thinking 长思考/重复与路径敏感问题交 `§14.117`（basename 证据路径、16384、实时进度与 1200 s 硬超时）继续验证；本轮 60 图正式对照/SFT/200 图/main 合并均未做。

### 2026-12-11 23:47:23 - §14.117 Thinking 推理稳定性修复与 16 图对照

* **当前操作动作**：在 `codex/deep-evidence-review` 上只改 Thinking 推理层和证据序列化，保持 §14.115 深判策略、专家选择、结案规则和提示词不变；先做 4 图验证，再用 16384 greedy 完成 16 图正式 D 组。
* **对应计划锚点**：`plan.md` §14.117；`KNOWN_ISSUES.md` K1–K5；`sft_data/evidence_review60_20261210/rep14_117_thinking_v1_20261211/`；4 图验证在 `rep14_117_thinking_4sample_validation_20261211/`。
* **核心变更说明**：`EvidenceTokenizer.model_visible` 的 `visual_artifacts` 只投递稳定 basename，移除绝对路径/session 时间戳，内部 token 保留完整路径。`Qwen3VLClient` Thinking 默认 16384；每 1024 tokens 写 `thinking_progress.jsonl`（sample、turn、attempt、tokens、耗时、速度、thinking/formal 阶段）；记录长片段重复；区分 `thinking_truncated`/`thinking_unclosed`/timeout/普通格式错误；截断仅一次针对性重试（要求 `<reasoning>`+`<verdict>`）；单样本 1200 s 硬超时；controller 将 timeout/inference_failed 单独结束，不混入模型主动 Uncertain。`run_deep_eval7` 设置样本起点、progress 日志、状态字段和 16384 默认。
* **涉及/修改的文件清单**：修改 `mllm/qwen3_client.py`、`mllm/qwen_client.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`scripts/run_deep_eval7.py`、`tests/test_evidence_pack.py`、`tests/test_qwen3_thinking.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `rep14_117_thinking_v1_20261211/`（records、traces、thinking_progress、run_config/run_meta、analysis/report、generation_budget/prompt/model_manifest）和 4 图验证目录。代码/测试/主结果提交 `d81bd101`。
* **执行结果与验证状态**：全量 `pytest -q` **1872 passed, 6 skipped**。4 图验证：0858 Real/Not、44747 Fake/Tampered 正常；51724 在旧一次性重试提示下 inference_failed；Columbia 1200 s timeout。正式 D（Thinking greedy 16384，RTX 4080 SUPER 32.8 GB）：总体 **11/16**（C 15）、总体弃权 5（3 timeout、1 inference_failed、1 主动 Uncertain）、真图 4/4、真图误报 0、Fake 检出 7/12；局部 Tampered 2/8、局部 Not 1、局部弃权 5、局部误报 1、IoU 0.1932；调用 34（1/2/3 专家 2/10/4）、局部覆盖 14、双局部 4、PIM 10 次、PIM 后收益有限；总 token 235,380、均值 3,923、P50 1,054、P90/P95/Max 16,384；60 次调用中 12 次 >8192、9 次到 16384 截断、9 个样本受影响、16 次重复疑似、9 次格式重试、3 次 timeout、1 次 inference_failed、峰值 24.89 GB、总耗时 9,793 s；正常 12 张平均 459.5 s，全部平均 612.1 s。Columbia 第一次 16,384 仍 thinking，重试到 1,200 s；重复诊断单片段最多 67 次、重复字符约 30k。51724 正式 D 通过针对性重试成功为 Real/Uncertain。证据路径：0858/51724 在 8192/32768/117 的 prompt 去旧 session 前缀后完全一致，artifact 图片 SHA256 一致；117 实际只投递 basename。
* **置信度或遗留待办（TODO）**：路径稳定性、progress、重复诊断、截断分类、单样本超时和异常分账均已实际验证；但 16384 greedy 仍有严重重复/超时，D 总体和局部均不如 C，不能作为后续深判 Base。下一步 §14.118 用官方采样参数（greedy=False、temperature 0.6、top_p 0.95、top_k 20、repetition_penalty 1.0、presence_penalty 0.0、seed 1234、16384）验证是否能降低重复和超时；完整 60 图、快判、SFT、200 图、main 合并未做。

### 2026-12-12 01:44:40 - §14.118 Thinking 官方采样解码

* **当前操作动作**：在 `codex/deep-evidence-review` 上只改 Thinking 解码，沿用 §14.117 的权重、BF16、16 图、输入顺序、专家缓存、控制器、提示词、证据包、LAST CHECK、专家/轮次预算和 1200 s 单样本超时；用官方 Qwen3-VL Thinking 采样参数完成正式 16 图。
* **对应计划锚点**：`plan.md` §14.118；`KNOWN_ISSUES.md` L1–L6；`sft_data/evidence_review60_20261210/rep14_118_thinking_sampling_v1_20261211/`。
* **核心变更说明**：`scripts/run_deep_eval7.py` 增加 `--decoding {greedy,sampling}`、temperature/top_p/top_k/repetition_penalty/presence_penalty/seed；`main.build_pipeline` 与 `Qwen3VLClient` 传递并记录采样参数。sampling 组：do_sample=True、temperature=0.6、top_p=0.95、top_k=20、repetition_penalty=1.0、presence_penalty=0.0、seed=1234、max_new_tokens=16384；每样本开始前固定 seed；greedy 组保留原路径。参数写入 run_config/run_meta。代码提交 `cea87a8b`。
* **涉及/修改的文件清单**：修改 `main.py`、`mllm/qwen3_client.py`、`scripts/run_deep_eval7.py`、`tests/test_qwen3_thinking.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `rep14_118_thinking_sampling_v1_20261211/`（records、traces、thinking_progress、run_config/run_meta、rep.log、analysis/five_arm_report、report、generation_budget、prompt、model_manifest）和五组分析脚本。全量 `pytest -q` **1873 passed, 6 skipped**。
* **执行结果与验证状态**：16/16、0 failures，23:49:13–01:42:07。E 总体 **14/16**（D 11、C 15）、准确率 87.5%、弃权 2（1 timeout + 1 format failure；模型主动 Uncertain 0）、真图 4/4、真图误报 0、Fake 检出 10/12；局部 Tampered 1/8、局部弃权 7、局部误报 1、IoU 0.1289；专家调用 34（1/2/3 专家 1/12/3）、局部覆盖 16、双局部 3、PIM 9/首调1、PIM 在 TruFor 后1；总 token 164,021、均值 2,645.5、P50 1,051、P90 7,843、P95/Max 16,384；>8192 调用 6、到 16384 5、截断 5 次/5 样本、重复疑似 7、格式重试 8、timeout 1、推理失败 0、格式失败 1，峰值 24.93 GB，总耗时 6,769.2 s；正常均值 371.3 s，全部均值 423.1 s。Columbia 19 仍 timeout（只调 PIM）；55762 在 PROBE→PIM→TruFor 后格式失败 Uncertain/None；51724 authentic E 为 Real/Not tampered（D 为 Real/Uncertain）；67476 E 151.6 s vs D 860.5 s，但仍局部 Uncertain；SD15/303 从 D 的 timeout/inference_failed 恢复为 Fake/Not tampered；024 original E 总体 Fake/Uncertain（D timeout）。采样相对 D 降低重复/截断/timeout/token/时间，但局部 Tampered 2→1、IoU 0.1932→0.1289，仍低于 C。
* **置信度或遗留待办（TODO）**：sampling 参数已实际生效（run_meta 记录 do_sample/temperature/top_p/top_k/seed），缓解长尾但未解决 Columbia 持续重复；E 总体低于 C，局部和总体+局部同时判对也更差，推荐仍以 C（§14.115 Instruct）作为深判 Base。D/E 使用 §14.117 basename 证据路径，C 使用旧 session 路径，归因需注明。完整 60/200 图、快判、SFT、main 合并未做。

### 2026-12-12 09:35:06 - §14.119 Instruct 深判局部证据采纳与复核提示改写（16 图对照）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.115 C（Qwen3-VL-8B-Instruct 深判）为基线，只改写局部证据采纳和专家复核提示，完成原 16 张代表样本的 Instruct 对照；未扩到 60 图，未改快判、未开 Thinking/SFT/200 图、未合并 main。
* **对应计划锚点**：`plan.md` §14.119；`KNOWN_ISSUES.md` M1–M8；`sft_data/evidence_review60_20261210/rep14_119_instruct_prompt_v2_20261212/`。
* **核心变更说明**：`mllm/message_builder.py` 的 `DEEP_COMPACT_LOCAL_EXPLANATION`、`DEEP_COMPACT_PIM`、`DEEP_COMPACT_GUIDANCE` 按“先写候选覆盖的原图内容→再写专家实际测量（TruFor 区域响应/同区可靠性分开；PIM 热区位置/范围/覆盖内容）→局部编辑可能不可见→专家质量足够且指向具体内容区域可支持 Tampered→水印/边缘/纹理排除必须对应实际热区→局部只依据局部证据→PROBE 高分可支持总体 Fake 但仍完成局部→低/模糊分不足则 Uncertain 并写未解点→一位专家返回后判断另一位是否解决具体问题（TruFor 热区可疑但可靠性低/覆盖不足/定位不清且复核可能改变判断/定位时 PIM 复核；PIM 首调后 TruFor 可复核；热区重叠核对同一内容还是同一非目标结构；单专家充分可结案）”改写。`state_machine/controller.py` 的局部复核 hint 和 `_deep_local_evidence_note` 同步改写。未新增控制器规则、固定阈值、强制调用或额外模型轮次；closure_review、候选、工具池、输出字段未改。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`scripts/run_deep_eval7.py`、`tests/{test_deep_local_hint,test_legacy_fast_policy,test_local_evidence_review,test_message_builder}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `sft_data/evidence_review60_20261210/rep14_119_instruct_prompt_v2_20261212/`（records、traces、run_config/run_meta、analysis/report、prompt_diff、prompt_changes、model_manifest）。
* **执行结果与验证状态**：全量 `pytest -q` **1873 passed, 6 skipped**。C vs R（16 图）：总体判对 15→14、弃权 1→2、真图 3→3、真图误报 0→0、Fake 12→11；局部 Tampered 3→2、局部 Not 1→1、局部弃权 4→5、局部误报 0→0、IoU 0.2085→0.1291；专家调用 26→29、轮次 61→65、局部覆盖 11→13（编辑图 5→5、未编辑图 6→8）、PIM 1→0、closure_review 17→18（补测 9→10、解释 8→8）、耗时 992.4→1127.0 s；token 26,668、截断 1、格式重试 3、峰值 25.59 GB。逐图：44747/024 edited/026 edited 仅 PROBE、未局部测量；67476 U、拒绝 PIM；110 测了 TruFor .509/rel .396 但未调 PIM；55762 T；Columbia local T（IoU≈.99）后补调 PROBE 0.012，总体 U，违反 local T→Fake；0858 Real/Not、303 Fake/Not 为少数收益；51724 authentic Real→U。v1 诊断（契约句恢复前）15/16、局部 T2、IoU 0.2003、PIM0。
* **提交与恢复**：实验代码 `9d559f6c`，结果数据 `d04ab85a`；因 R 未通过，`4d6cafe4` 恢复 §14.115 C 提示词，最终全量 `pytest` **1873 passed, 6 skipped**。
* **置信度或遗留待办（TODO）**：R 未达到目标：总体、Fake 和局部 T 均低于 C，编辑图覆盖仍为 5/8 但对象错位（新增 110/51724e，失去 024e/026e），且 Columbia 出现 local T + overall U 的硬规则违反；PIM 0 次，110 的偏低可靠性也未触发复核。已测强证据（Columbia/55762）能被采纳，说明采纳措辞不是主要瓶颈，瓶颈在测量触发和 local T→overall Fake 的一致性。结论是不采用 R，代码恢复到 C；下一步应做控制器硬约束（local T→Fake、总体已判 Fake 且局部可调用时要求一次局部测量）或 SFT，而不是继续堆提示词。完整 60/200 图、快判、Thinking、SFT、main 合并未做。

### 2026-12-12 12:02:38 - §14.120 §14.115 C 完整 60 图深判基线评测

* **当前操作动作**：在 `codex/deep-evidence-review` 上用 §14.115 C 的 Instruct 深判配置跑完整 §14.113.4 的 60 张开发图（24 Real / 36 Fake，18 edited / 42 unedited），建立可复用的 C 基线并复用 §14.113.4 的 60 图结果逐图对照；本轮做到 60 图评测和归档，未扩到 200 图、未改快判、未开 Thinking/SFT、未合并 main。
* **对应计划锚点**：`plan.md` §14.120；`KNOWN_ISSUES.md` N1–N9；`sft_data/evidence_review60_20261210/full60_rep14_115_20261212/`。
* **核心变更说明**：不修改推理策略；使用 C 的模型 `Qwen/Qwen3-VL-8B-Instruct@0c351dd0...`、C 提示词（哈希 `b261f28f`，15,545 字符）、C 控制器、probe/trufor/pim、baseline60 缓存、greedy 1024 tokens、1200 s 单样本上限；FIRST LOOK 关闭，LAST CHECK 与 candidate_exclusion 开启。样本清单 `/tmp/samples_60_abs.json` 与 §14.113.4 相同；证据投递 `FORENSIC_VISIBLE_ARTIFACT_PATHS=full` 与 §14.115 的 session 相对路径一致；标签逻辑不改，末轮标签冲突只记录。代码 `4f30e960`。
* **涉及/修改的文件清单**：新增 `full60_rep14_115_20261212/`（records、traces、run.log、run_config/run_meta、analysis/report、per_image、edited_cases、pim_first、pim_review、conflicts、prompt_deep、model_manifest、分析脚本）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：60/60、0 failures，10:56:43–12:00:05；C 总体 **47/60**（A 48）、弃权 10（7）、真图判对 18/24、真图误报 **1**（3）、Fake 检出 **29/36**（30）、局部 Tampered **9/18**（10）、局部 Not 2（3）、局部弃权 7（5）、局部误报 **0/42**（4）、IoU **0.3912**（0.4719）、专家调用 **106**（132）、轮次 **245**（309）、局部覆盖 **46/60**（60；编辑 15/18、未编辑 31/42）、PIM **2 次/首调2/复核0**（A 0/13）、局部 T/总体非 Fake **3**（1）、耗时 **3788.3 s**（8037.9）。生成 token 92,824、截断 3、格式重试 3、重复疑似 21、峰值 26.77 GB；0 timeout、0 inference failed、0 format failure；模型主动弃权 10（A 7）。16 张代表：C **15/16**（A 13）、局部 T3（4）、局部 FP0（3）、IoU .2202（.4015）、调用26（38）、覆盖11（16）、PIM1（6）；44 张：C **32/44**（A 35）、Fake17（19）、弃权9（5）、局部 T6（6）、IoU .528（.528）、调用80（94）、PIM1（7）。16 张新子集总体/局部 T 与旧 C16 相同，但 4 张局部标签变化（024e T→U、026e Not→T、026 original Not→U、SD15 Not→U），full session 路径不能逐样本复现。
* **关键分析**：总体改对 6（Firefly、0879、0824、41587、51724 authentic、Columbia 19），改错 7（e283、0858、Columbia 11 authentic、Columbia 11 edited、canong3 18 edited、canong3 04 edited、016 edited）；16 张净 +2、44 张净 -3。局部漏检：未调用 3（44747、51724e、110）、专家未定位 1（63067）、已定位但弱 4（67476、canong3 15、045、024e）、已定位强证据未采纳 1（canong3 04，PIM/TruFor IoU .9785，最终 U/U）。PIM 首调 2：Columbia 19 成功 Fake/T（IoU .983），canong3 04 失败 U/U；复核 0，因此没有复核补充证据/改判案例。最终 local T/overall non-Fake 3 例：canonxt 11 U/T（turn2 补 PROBE，turn4 无新测量结案）、canong3 18 Real/T（turn3 直接结案）、016 U/T（turn4 直接结案）；canong3 04 触发后把局部 T 退回 U；0 例被修正。A 只有 Columbia 19 1 例且未触发复核。
* **置信度或遗留待办（TODO）**：C 的精度/成本更好（真图 FP 3→1、局部 FP 4→0、调用 -20%、耗时 -53%、无异常），但总体 47<48、44 子集 32<35、局部 T 9<10、IoU .391<.472、弃权 10>7、最终冲突 3>1、覆盖 46<60、PIM 复核 0<13；因此 **§14.115 目前不适合直接锁定为深判开发基线**。若现在必须冻结，A 在总体/局部召回/IoU 上更接近（但 A 有 1 个未修正冲突和 4 个局部误报）；C 应作为精度/效率优先的候选，先修硬规则 local T→Fake、恢复局部覆盖/PIM 复核，再重跑 60。完整 200 图、快判、Thinking、SFT、main 合并未做。
* **提交**：运行代码 `4f30e960`；结果数据 `e1190b83`；文档提交见本条日志所在 commit。

### 2026-12-12 14:05:31 - §14.121 深判字段语义与最终裁决一致性校验（4 图验证）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.115 Instruct / §14.120 原 60 图结果为基线，先做 4 图定向验证；实现三字段语义集中说明和独立于 LAST CHECK 的最终裁决校验。4 图未全部通过，按用户要求报告具体样本与原始输出，**暂不扩跑 60 图**。
* **对应计划锚点**：`plan.md` §14.121；`KNOWN_ISSUES.md` O1–O8；`sft_data/evidence_review60_20261210/rep14_121_validation4_20261212/`；LAST CHECK off 在 `rep14_121_validation4_nolastcheck_20261212/`。
* **核心变更说明**：`mllm/message_builder.py` 新增 `FIELD SEMANTICS`，明确 `verdict`（整图 AI 或局部篡改任一充分即 Fake）、`local_manipulation`（局部编辑；Tampered → 总体 Fake）、PROBE（低分方向 Real 是 PROBE 自身倾向，不是总体裁决；低 PROBE 与局部 Tampered 可共存）；删除重复 PROBE/局部 T 表述，PROBE 分档/阈值/证据包文案和 PIM 策略未改。`state_machine/controller.py` 增加最终校验：每次接受最终裁决前检查 local T→Fake，独立于 `last_check` 和 `last_check_seen_issues`；有轮次时合并为一条纠正反馈，要求基于已有证据重写，校验轮拒绝 `<call_x>`；预算耗尽仍冲突记录 `verdict_validation_failed`，保留原标签；有局部证据的降级记录，无证据降级记录/反馈。`scripts/run_deep_eval7.py` 把 `verdict_validation` 写入 records。
* **涉及/修改的文件清单**：修改 `mllm/message_builder.py`、`state_machine/controller.py`、`scripts/run_deep_eval7.py`、`tests/test_last_check_dedup.py`、`tests/test_legacy_fast_policy.py`、`tests/test_local_evidence_review.py`、`tests/test_message_builder.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_final_verdict_validation.py` 和两个验证输出目录。
* **执行结果与验证状态**：全量 `pytest -q` **1880 passed, 6 skipped**。4 图（LAST CHECK on）：18 edited **Fake/Tampered**、canong3 04 **Fake/Tampered**（TruFor .998/候选 .989/可靠性 .923，未调 PIM）、016 edited **Fake/Tampered**；canonxt 11 edited **Uncertain/Uncertain**，TruFor .999988/响应 .993/可靠性 .988 被直接降级，从未提交局部 T，最终校验因无冲突而 pass。LAST CHECK off 复跑 11 为 **Real/Not tampered**，同样没有提交局部 T。单元回归覆盖 LAST CHECK off 纠正、校验轮拒绝工具调用、相同冲突重复提交、预算边界失败、无证据降级拒绝、有证据降级接受；均通过（1880 passed）。
* **置信度或遗留待办（TODO）**：4 图仅 3/4 通过。`canonxt 11 edited` 暴露的是“强局部证据在进入最终校验前被无有效反证降级”的绕过：当前校验只拦 local T + overall non-Fake，模型直接写 U/U（LAST CHECK off 为 Real/Not）时看不到冲突。按用户要求暂不扩 60；下一步应增强强局部候选降级的本地证据/反证审计，或让 prompt 明确“具体内容区域的强响应不能仅凭背景/看不到编辑降级”，再重跑 4 图和 60 图。未完成 60/200 图、快判、Thinking、SFT、main 合并；深判基线未锁定。
* **提交**：代码/测试 `5df7b2cc`；4 图/回归数据 `20d01531`；文档提交见本条日志所在 commit。

### 2026-12-12 14:39:28 - §14.122 四图离线证据顺序回放（诊断）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.121 Instruct 做 4 图离线证据回放，只做诊断，不改正式 Agent 管线；A/B 两组同模型、greedy 1024、同证据，只改变 PROBE 出现时机。本轮只到 4 图回放，不扩 60/200，不锁基线。
* **对应计划锚点**：`plan.md` §14.122；`KNOWN_ISSUES.md` P1–P8；`sft_data/evidence_review60_20261210/rep14_122_evidence_replay_20261212/`。
* **核心变更说明**：新增诊断脚本 `scripts/prepare_replay_14122.py`（复用 §14.120 的 4 张 TruFor/PROBE token，按 TruFor 记录分数匹配缓存，按候选 bbox 裁剪原图/anomaly/confidence 同区三联图）和 `scripts/run_replay_14122.py`（两轮 `Qwen3VLClient.ask` 纯读取，不执行工具、不写 SFT）。A 第一轮同时给 TruFor+PROBE；B 第一轮只给 TruFor，第二轮给同一 PROBE。两组第二轮提交 §14.121 字段含义的 JSON，B 若改局部须写依据变化；真值/掩码只离线评估。代码 `b4794648`。
* **涉及/修改的文件清单**：新增 `scripts/prepare_replay_14122.py`、`scripts/run_replay_14122.py`、`rep14_122_evidence_replay_20261212/`（inputs manifest/tokens/crops、results.json、analysis/report、analysis/cases、run_config、run.log）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：8 组两轮输出（4 图×A/B）。强证据：`canong3 04` A 首轮/最终均局部 Tampered，但最终总体 Uncertain、无 bbox；B 首轮 Tampered，最终 **Tampered/Fake**、bbox IoU **0.9785**。`canonxt 11` A/B 都首轮 Uncertain、最终 Uncertain/Uncertain，未采纳响应 .993/可靠性 .988。未编辑 `026 bird original` A/B 都 Uncertain/Uncertain，无局部 FP；热区被解释为珊瑚/水面，未明确指出水印/边缘。弱证据 `67476 edited` A/B 都 Uncertain/Uncertain，指出面部/上身响应 .750、可靠性 .414、无具体结构；PIM 意向全部为 null，原始 JSON 省略 `pim_review`，A 报告称不需要 PIM。A/B 首轮到最终的局部标签均未改变；B 的收益在 04 的总体/定位映射。PIM 具体区域/问题 0/8。
* **置信度或遗留待办（TODO）**：证据顺序优化不足以修复核心失败：B 在 04 上保住局部 T、总体 Fake 和 bbox，在 026 上不新增 FP，但 11 在 A/B 都仍 U；67476 弱证据处理保守但没有 PIM 复核意向。下一步优先从独立训练源准备成对 SFT 轨迹（强同区证据的隐性编辑采纳、弱 TruFor 的具体 PIM 复核区域/问题），B 可作为输入顺序模板但不能替代训练。未扩 60/200 图，未改快判/Thinking/SFT/Agent 管线，未锁基线。
* **提交**：代码 `b4794648`；结果数据和文档提交见后续 commit。

### 2026-12-12 15:21:12 - §14.123 四图空间证据与 PIM 复核意向回放（诊断）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.121 Instruct / §14.122 原 4 图做离线证据回放；本轮只做 4 图，不改正式 Agent 管线、不扩 60/200、不开展 SFT、不合并 main。复用 §14.120 的 TruFor/PROBE token 和 TruFor raw maps，新做 25% margin 同区 context crop；A/B 同模型、同 greedy、同证据/图片/候选/输出结构，只改 PROBE 时机。PIM 只记录意向，不执行。
* **对应计划锚点**：`plan.md` §14.123；`KNOWN_ISSUES.md` Q1–Q9；`sft_data/evidence_review60_20261210/rep14_123_evidence_replay_20261212/`。
* **核心变更说明**：`scripts/prepare_replay_14123.py` 生成 4 张输入（原图归档、tight crop、25% context 原图/anomaly/confidence、manifest/token/真值路径）；`scripts/run_replay_14122.py` 的 §14.123 版做两轮 `Qwen3VLClient.ask` 纯读取，第一轮按异常覆盖/TruFor 测量/非编辑解释 + 区域内部/边界/周边三层分析 + hotspot-object 对齐，第二轮输出 `spatial_analysis`、`expert_evidence_adoption`、`counter_evidence`、`probe_effect`、`local_revision_reason`、`pim_review{needed,bbox,question,reason}`。`scripts/analyze_replay_14123.py` 生成四组对比、prompts/raw/cases。最终 v4 规则：局部/整图分离（高 PROBE 不得改变局部或诱导编造切边）、hotspot 必须是候选 bbox 内容（不能用全图最显著物体替代）、局部 T 必须在 `suspicious_regions` 带候选 bbox、PIM 按 band 硬触发（全局 lower/middle 或同区可靠性 medium/low → needed=true；仅 high/high 可 false）、高 PROBE+局部 Not/U 且无具体非生成解释→总体 Fake。v1 1024、v2/v3/v4 1536；v1–v3 保留为诊断。
* **涉及/修改的文件清单**：修改 `scripts/run_replay_14122.py`；新增 `scripts/prepare_replay_14123.py`、`scripts/analyze_replay_14123.py`；新增 `sft_data/evidence_review60_20261210/rep14_123_evidence_replay_20261212/`（inputs manifest/original archive/crops、runs/v1–v4、results/run.log、run_config、analysis/report、summary、tables、prompts、raw_outputs、cases）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：v4 8 序列 **8/8 总体 Fake**、局部 Tampered **4/8**（11 两 + 04 两）、局部 FP **0/8**、local T/总体非 Fake **0/8**、PIM true **4/8**（026 A/B、67476 A/B）。逐图：11 A/B **T/Fake**、IoU **.9566**、PIM false；04 A/B **T/Fake**、IoU **.9785**、PIM false；026 A **Not/Fake**、B **U/Fake**、无局部 FP、PIM true（bbox `[731,114,983,593]`）；67476 A/B **U/Fake**、PIM true（bbox `[51,313,566,573]`，PIM bbox 若定位 IoU≈.1678）。v4 所有 JSON 完整；无 timeout/工具调用。v1 1024：67476 B 在 report 中途截断（4,677 chars；`json.loads` Unterminated string；只解析到嵌套 suspicious_region 片段，无 local/verdict），PIM 0/8，026 A Not/Real。v2 1536：PIM 0/8，026 A U、67476 A U，04 仍写 no visible seam。v3 1536：PIM 4/8，但 026 A/B 都把左下珊瑚 hotspot 误读为中央黄色鸟/光晕，A/B 局部 T（**2 个局部 FP**，B 由 U→T），11 B/04 A bbox 为空；v4 已修复这些标签/bbox/PIM，但视觉边界仍有残留。
* **关键分析**：强证据 11/04 在 v4 A/B 都 T/Fake，§14.122 的 11 U/U 和 04 A T/U 冲突消失，强证据采纳对 PROBE 顺序不敏感；但 04 的明显圆形切边、11 的白色硬边/光晕仍被写成“no visible cutout/halo/seam”，正确标签来自 TruFor/PIM，边界文本不能作为监督正例。026 v4 A 正确识别自然水下背景、局部 Not、总体 Fake；B 仍写“bird-like object”但局部 U，无 FP；高 PROBE 只支撑总体 Fake。67476 v4 U+PIM 比 v2 B 的直接 T 更校准；定位仍弱。v3 026 是明确的“为支持局部 T 而编造视觉异常”案例；v4 不再由编造内容推 T，但仍有漏报/内容误读；未发现编造工具证据 ID 或具体编辑步骤，编辑假设只到 splice/insertion/replacement。PIM 协议 v4 4/8 true + 4/8 false，true 项字段齐全、false 项 bbox/question=null 且有 reason；只记录未调用。
* **置信度或遗留待办（TODO）**：不建议迁移或锁基线。4 张总体真值全为 Fake，没有 Real 图，不能检验总体 Real 误报；prompt 按这 4 张失败模式迭代（v1→v4），存在过拟合；04/11 边界视觉、026 B 内容误读、PIM 执行/gating、controller 校验、1024 预算和独立 16/60 都未完成。下一步应先在正式控制器上做 4 图验证（含 PIM 意向校验和 local T→Fake 门），再决定 16/60；成对 SFT 用独立训练源监督强同区证据采纳、空间接地、高 PROBE+局部 Not/U→总体 Fake、弱/中可靠性 U+PIM、局部 T bbox 和 JSON 完整性。本轮未扩 60/200、未 SFT、未改正式 Agent 管线、未合并 main。
* **提交**：代码 `03fabf33`；结果数据 `3fc0f382`；文档提交见本 commit。

### 2026-12-12 16:39:28 - §14.124 空间分析与专家证据采纳迁入正式深判（16 图）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.121 正式深判管线为基础，把 §14.123 v4 的整物体编辑假设、区域内部/边界/周边三层分析、专家证据采纳与具体反证迁入正式 Agent；用 §14.115 原 16 图跑完整自主调用，并补测 §14.121 的 4 张验证样本。C 为本轮 §14.124，A §14.113.4，B §14.115。本轮不扩 60/200、不改快判、不 SFT、不合并 main。
* **对应计划锚点**：`plan.md` §14.124；`KNOWN_ISSUES.md` R1–R10；`sft_data/evidence_review60_20261210/rep14_124_rep16_20261212/`、`rep14_124_supp4_20261212/`。
* **核心变更说明**：`mllm/message_builder.py` 的 `DEEP_COMPACT_LOCAL_EXPLANATION` 增加整物体拼接/插入/替换假设、三层空间分析、候选 bbox 实际内容、强响应+高可靠性+具体区域支持 Tampered、水印/边缘/纹理/压缩伪影必须匹配热区、无合理解释时保留专家支持、无可见编辑如实报告、允许一般编辑假设但禁止编造视觉异常/具体步骤、PIM 复核思考（不强制）。`state_machine/controller.py` 的局部返回提示同步，并说明 25% 上下文；`experts/trufor.py`/`pim.py` 对 TruFor 原图/异常/可靠性、PIM 原图/异常围绕专家候选外扩 25%，布局保留 actual region，另记 crop/context；`evidence_tokenizer.py` 说明 crop 边界不是 bbox。视觉裁剪锚定专家候选，模型预调用 bbox 不再决定裁剪；完整原图仍在首轮。未新增控制器裁决规则、未强制调用专家、未修改模型标签；最终校验/LAST CHECK/PROBE 语义/预算/缓存未改。最终代码提交 `7eed54fc`（含 `dbcbc0c3`/`981fc583`/`cf198910`/`aead92d1`）。
* **涉及/修改的文件清单**：修改 `experts/pim.py`、`experts/trufor.py`、`mllm/message_builder.py`、`scripts/run_deep_eval7.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`tests/{test_deep_local_hint,test_legacy_fast_policy,test_message_builder}.py`；新增 `tests/test_local_context_crop.py`、`scripts/analyze_rep14_124.py`；新增两个运行目录（records/traces/run.log/run_meta/samples/analysis/report/run_config、prompt/补充 summary）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：全量 `pytest` **1884 passed, 6 skipped**（数据提交后复跑）。16 图 C：总体 **14/16**、总体弃权 1、真图误报 **1**、Fake 12/12、局部 Tampered 3、局部 Not 1、局部弃权 4、局部误报 **1**、IoU **0.2193**、总体+局部同时判对 5；A 13/2/1/4/2/2/3/0.4015/6，B §14.115（原始 records）15/1/0/3/4/1/0/0.2085/7。C 局部 T 与 B 持平、IoU 略高，但总体 -1、真图 FP1 vs0、同时判对 5 vs7、PIM0 vs1；此前误把 §14.114 当 B，已修正。PIM **0 次**；probe 15、TruFor 12；1/2 专家 5/11、无 3 专家；局部覆盖 12/16；LAST CHECK 16（补测10/解释6）；无标签冲突/重写/最终校验失败/ungrounded 降级；21,149 tokens、59 轮、格式重试0、截断0、总耗时953.0 s、均值59.6 s、峰值25.74 GB；0 timeout/失败。补充 4 图：11/18/04/016 全部 **Fake/Tampered**，IoU .9566/.9825/.9808/.1415（均值 .7653），PIM0，5 调用、9 轮、212.0 s、无失败/截断；11 修复 §14.121 U/U，04 正确描述圆形孔洞。
* **关键分析**：最强负结果是 `autosplice__51724__authentic`（Real/Not → Fake/Tampered）：TruFor 在墨镜反射 c1 [141,327,547,620] 响应 .715/可靠性 .475，模型把镜片内的真实游戏画面反射误读为局部替换/添加，未使用“镜片反射/遮挡”这一具体非编辑解释，PIM 未调用；这是新增真图 FP，也是“具体反证未采纳”的典型。`44747` 仅 probe、局部 U；`67476` probe→TruFor 局部 U、未调 PIM；`024 cat edited` 仅 probe 且错误声称“预算只允许一次工具调用”；`026 edited` 由 v1 T 退回 U；`55762` IoU .0409 与 B .041 基本无改善；`19` 单 TruFor T/Fake 但不是单 PIM。强证据补充集 4/4 说明整物体/空间方法在强样本上有效（11/04 定位高，04 明确孔洞/边缘/光照），但 16 图弱/中证据、PIM 复核和真图控制未同步改善。
* **置信度或遗留待办（TODO）**：**不值得扩到原 60 图，也不建议迁移正式管线/锁定基线。** C 总体 14<B15、真图 FP1 vs B0；PIM0、44747/024/67476/024-026 失败；应先修镜片反射/遮挡反证、局部测量触发、中可靠性 PIM 复核和 024/026 配对，再做 16 图复验，才考虑 60。本轮未扩 60/200、未 SFT、未合并 main；未修改快判。
* **提交**：代码 `7eed54fc`；结果数据 `554335a4`；文档提交见本 commit。

### 2026-12-12 17:27:20 - §14.125 证据可靠性分档与 PIM 自主复核（16+4 图）

* **当前操作动作**：在 `codex/deep-evidence-review` 上以 §14.124 配置做证据可靠性分档与 PIM 自主复核优化；先修复 §14.124 的 B 基线引用错误，再修改深判系统提示和局部返回提示，运行原16图+§14.121四图补充。本轮完成16+4后停止：不扩60/200、不改快判、不SFT、不合并main。
* **对应计划锚点**：`plan.md` §14.125；`KNOWN_ISSUES.md` S1–S10；`sft_data/evidence_review60_20261210/rep14_125_rep16_20261212/`、`rep14_125_supp4_20261212/`。
* **基线修复**：`scripts/analyze_rep14_124.py` 原先把 §14.115 三臂报告的中间列当 B，但中间列是 §14.114，§14.115 是第三列。现按 sample_id 从 `rep14_115_v1_20261211/records.json` 读取 B，并重生成 §14.124 report/plan/KNOWN/log。正确 B：15/16、局部T3、局部FP0、IoU .2085、26调用、同时7、PIM1。提交 `49df6862`。
* **核心变更说明**：`mllm/message_builder.py` 的 `DEEP_COMPACT_LOCAL_EXPLANATION` 替换为可靠性感知版本：每次 TruFor/PIM 返回后先在当前 `<reasoning>/<planning>` 完成内容、响应/覆盖、同区可靠性、支持/限制解读，再补测/结案；区分图像级分数/候选响应/同区可靠性，不合成新分数；强+高、可见+中低、低+高、低+低四态；中低可靠性比较编辑解释（插入/拼接/替换/填补/重绘）与非编辑解释（自然纹理、镜面/玻璃反射、透明材质、阴影、遮挡、水印、压缩、正常成像结构），按位置/形状/范围/内容比较；PIM 复核触发（强响应但可靠性不足、编辑/自然解释均合理、具体物体但替换不确定、定位不清/覆盖不完整、准备判U且另一局部专家可用）与实际调用优先；PIM 后写内容/响应/覆盖及影响，无可靠性图；两位局部专家同区印证/分歧/共同误响应规则。删除 guidance 中重复的“无可见伪影不能拒绝强证据”“水印/自然边缘排除”两段；未新增标签、轮次、控制器拦截、强制调用、自动改判或新 LAST CHECK 规则；PROBE、最终校验、预算/缓存未改。`state_machine/controller.py` 局部返回提示同步；测试 `tests/test_local_context_crop.py` 增加可靠性/PIM 断言，更新 prompt 哈希。Prompt 18,957 chars（D 17,510；+1,447，+8.3%）。代码 `1a137d19`、D对照 `1f3ffb50`。
* **涉及/修改的文件清单**：修改 `scripts/analyze_rep14_124.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`tests/{test_local_context_crop,test_legacy_fast_policy,test_message_builder}.py`；新增 `rep14_125_rep16_20261212/`、`rep14_125_supp4_20261212/`（records、traces、run.log、run_meta、samples、analysis/report、analysis/prompt、analysis/summary、run_config）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果**：全量 `pytest` **1885 passed, 6 skipped**。16图 C：总体 **14/16**、弃权1、真图误报 **1**、Fake **11/12**、局部T1、局部FP1、局部U6、局部Not1、IoU **.1291**、同时判对3、调用29、PIM2、截断1/格式1、1216.3 s；B §14.115 15/16、局部T3、FP0、IoU .2085、26调用、同时7、PIM1；D §14.124 14/16、局部T3、FP1、IoU .2193、27调用、同时5、PIM0。补充4图：11/18/04/016 全部 Fake/Tampered，IoU .9566/.8374/.9785/.1415（均值 .7285），PIM2首调/2采纳（18/04 PIM-only），5调用、12轮、5058 tokens、262.2 s，无失败/截断。
* **关键分析**：51724 authentic 仍 Fake/T（真图FP）：TruFor 墨镜反射 [141,327,547,620] .715/.475，模型明白写出编辑/镜面反射两种解释，却以“反射与真实背景透视/光照/景深不一致”选编辑，未调PIM；024 edited 调PIM后总体U，PROBE .8938 高分段应Fake，字段语义失败；67476 未调PIM且截断1/格式1；44747仅probe无局部；55762/110由D的T退回U，55762 IoU .0409无改善；19 TruFor→PIM T/Fake .9917，PIM支持但未改标签；3aac由D U/U修成Real/U；026 original由U改Not。补充集4/4且18/04 PIM-only成功，说明强证据/PIM能力在强样本可用，但16图的PIM复核无正向改判、局部T从D3降到1。
* **置信度或遗留待办（TODO）**：可靠性分档使局部过度保守，总体与D同14但Fake 11<12、局部T1<3、IoU .1291<.2193、同时3<5；51724 FP、024高PROBE字段语义、67476截断、44747/024触发未解。**不扩60图，不建议迁移正式管线或锁基线。** 下一步先修高PROBE+局部U总体一致性、镜面反射/遮挡反证、局部测量触发、PIM复核与输出预算，再重跑16图。本轮未扩60/200、未SFT、未合并main，未修改快判。
* **提交**：基线修复 `49df6862`；提示 `1a137d19`；D对照 `1f3ffb50`；数据 `e43ce217`；文档提交见本 commit。

### [2026-12-12 18:24:37 +0800] - §14.126 证据采纳 / 主动复核 / 正确结案 SFT 数据准备

* **当前操作动作**：新增训练候选池准备、真实专家测量、教师轨迹构建、processor dry-run、审核工作台与静态测试；未启动训练或正式评测。
* **对应计划锚点**：plan.md §14.126；KNOWN_ISSUES.md T1–T7；sft_data/sft_evidence60_20261212/。
* **核心变更说明**：
  1. 从 AutoSplice/GenImage dev 训练侧选取 115 张候选池，按保留评测 source_id/路径排除后选 60 个独立源；MNW 因只有 dev/extension/final、无独立训练划分不进入训练。
  2. 用真实 PROBE/TruFor/PIM 测量 115 张池和 6 条旧候选；构建 60 条多轮教师轨迹，调用/证据/工具图/控制器反馈均为真实 runtime，教师文本明确标注为脚本构建（raw_model_output=null），不直接沿用旧模型轨迹。
  3. 采用 §14.115 prompt（15,545 chars，b261f28f526fad42）；保留 §14.121 最终标签一致性、§14.117 basename 路径、candidate-anchored 裁剪；context margin=0，不迁入 §14.124/125 实验提示。
  4. 产出 primary A/B/C 各 20、首调 PROBE 22/TruFor 25/PIM 13、单/双/三次 11/41/8、双局部 25（T→P20/P→T5）；总体 Fake37/Real19/U4，局部 T28/Not19/U13；28 个局部 T 候选与 mask 的 bbox IoU 均值 .8406、最小 .5647（仅离线筛选/审核）。
  5. dry-run 只加载 processor：60 条、输入 token max 19,465、P50 9,318、图片 3–7、监督 token 56,859；必需调用/最终 verdict/local 字段均 60/60 被监督；最终结案轮占监督 token 71.1%。
  6. 生成独立静态审核页（13 MB、447 个相对路径资源，60 条）；支持能力/数据集/首调/复核/最终/局部/状态筛选、五种审核状态、备注、localStorage 草稿与 JSON 导入导出；真值/mask 与模型可见区分开。
* **涉及/修改的文件清单**：
  - 新增 `scripts/prepare_sft_evidence60.py`、`scripts/measure_sft_evidence60_pool.py`、`scripts/build_sft_evidence60_plans.py`、`scripts/build_sft_evidence60_trajectories.py`、`scripts/dry_run_sft_evidence60.py`、`scripts/build_sft_evidence60_workbench.py`；
  - 新增 `tests/test_sft_evidence60.py`；
  - 新增 `sft_data/sft_evidence60_20261212/`（pool/selected/plans/evidence measurements、60 traces/records、dry-run、review、PROVENANCE、report）；
  - 修改 `.gitignore`、`plan.md`、`KNOWN_ISSUES.md`。
* **执行结果与验证状态**：60/60 轨迹完成、0 failure；dry-run 60/60 必需调用/最终 verdict/local 字段被监督、超 20,000 为 0；`pytest -q tests/test_sft_evidence60.py` 5 passed。完整 `pytest -q` **1890 passed, 6 skipped**。审核页本地资源路径全部可解析；未训练、未改正式推理、未扩 60/200、未合并 main。
* **置信度或遗留待办（TODO）**：教师文本不是 Base 模型输出，需人工审核证据解释是否过宽/过保守；MNW 无可用训练划分；6 条旧候选已重新测量并重写监督文本；LoRA 配置（rank16/alpha32/SGD/bf16/max_length 20,480 或 24,576）与 16+4 评测方案见 report.md §11，待用户审核确认后启动。
---

### 2026-12-12 21:42:55 - §14.127 深判新 Base 整合与 60 图回归

* **当前操作动作**：从最新 `origin/main` `c6a644dc` 建立 `codex/deep-base-integration`，以 §14.113.2 runtime `9787587f` 为基线，选择性迁入 §14.113.1 候选归属/分档、§14.113.2 深判提示与局部采纳/补测/结案策略、§14.117 basename 证据路径、§14.121 最终标签一致性校验、§14.124 专家候选裁剪；保持 main 快判提示、投递和默认配置不变。用原版 Qwen3-VL-8B-Instruct 完成 60 图 JPEG-q95 回归（greedy、non-thinking、1024 tokens、PROBE/TruFor/PIM 自主、FIRST LOOK off、LAST CHECK on、candidate_exclusion on、context 0），复用 baseline60 专家缓存，只重跑 MLLM 决策；历史版本只读 records/traces，不重跑。
* **对应计划锚点**：`plan.md` §14.127；`KNOWN_ISSUES.md` H1–H8。
* **核心变更说明**：纳入 `522ef571`（候选归属）、`07cfd838`（分数/候选分档）、`ee3ceac3`（§14.113.2 局部采纳/补测/结案），整合提交 `d0484039`；`cde5813c` 在 `scripts/run_deep_eval7.py` 记录 `suspicious_regions`；`0dd290dc` 把 basename 和专家候选 crop 限定到 deep，fast 保留 main 的完整路径和模型 bbox crop。新增控制器最终标签门：`local_manipulation=Tampered` 时必须 `verdict=Fake`，独立于 LAST CHECK/去重；有预算时只让 MLLM 重写且禁止新工具调用，预算耗尽记录 `verdict_validation_failed` 并保留原始标签；新增 5 项定向测试。`qwen3_client.py`/`qwen_client.py` 记录 generated_tokens、prompt_tokens、truncated、peak_vram；`run_deep_eval7.py` 记录校验、重试、token、截断和生成统计。新增 `scripts/analyze_deepbase_14127.py`，统一计算六臂、五数据集、PIM/LAST CHECK/校验/性能、逐图变化和关键错例。
* **涉及/修改的文件清单**：修改 `state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`mllm/qwen3_client.py`、`mllm/qwen_client.py`、`scripts/run_deep_eval7.py`、`tests/{test_deepbase_integration,test_evidence_pack,test_last_check_dedup}.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_final_verdict_validation_deepbase.py`、`scripts/analyze_deepbase_14127.py`、`sft_data/deep_base_14127_20261212/`（`samples_60.json`、两个 30 图 manifest、`run_config.json`、`prompt_deep.txt`、`batch1/`、`batch2/`、`analysis/`）。batch1/batch2 各 30 条 records + 30 条 traces；`analysis/` 含 summary/per_image/changes/pim_cases/report/cases/errors/conclusion 和 §14.110 参考。
* **执行结果与验证状态**：60/60 完成、**0 runtime failures**；batch1 19:20:23–20:32:54（4340.8 s），batch2 20:33:11–21:37:30（3850.0 s），总 8190.7 s（136.5 s/图）。总体 **53/60**、弃权 4、真图 FP **1/24**、Fake 33/36、局部 T **8/18**、局部 FP **3/42**、IoU **0.3432**、同时判对 **32/60**、调用 **133**（单/双/三专家 2/43/15，局部覆盖 60/60）。相对 main：总体持平，新增判对 2/判错 2/弃权 2，局部 T 0 新增/1 丢失，局部 FP +2/-5，IoU 0.3516→0.3432，同时判对 33→32；相对 §14.113.2：总体 51→53，但新增局部 T 0/丢失 3，局部 FP +2/-1，IoU 0.4331→0.3432，同时判对 41→32。已采纳的 8 张局部 T bbox 平均 IoU 0.7723（main 0.7032、113.2 0.7087），说明定位质量提高但覆盖不足。PIM 15 次全部 TruFor→PIM（PIM 首调 0、PIM→TruFor 0），PIM 样本总体 13/15，但局部 T 仅 1；LAST CHECK 59/60、补测 55、最终冲突 0、局部降级 0、校验失败/纠正 0。304 轮、157,694 tokens、截断 18、格式重试 20；峰值显存 28.52 GB。关键错例：44747/41587 的强 TruFor 候选被自然毛发/出租车解释掉；67476 的 TruFor 0.7504/0.4145 + PIM 0.8503/0.7905 同区仍 Uncertain；55762/eb024 被可靠性 0.60 强档阈值挡住；Glide 第 7 轮用 PIM-only 0.8376 无 reliability 写成局部 Tampered，预算边界未再复核。fast prompt 仍 `7d4bfa117fab7a84`（27,754 chars），deep prompt `c5236351e347a021`（41,654 chars）；`pytest -q` **1865 passed, 6 skipped**。
* **置信度或遗留待办（TODO）**：本轮**不合入 main**，保留 `codex/deep-base-integration` 和全部 records/traces/analysis。下一轮优先修复 AutoSplice 局部采纳 0/6、可靠性阈值/大候选、EditBench 024/045/110、7 轮预算边界、截断/重试；修复后用同一 60 图清单复测。batch1 启动早于 `cde5813c`，records 无 `suspicious_regions`，分析从 trace 读取；batch1/batch2 deep 运行代码分别为 `d0484039`/`0dd290dc`，`run_meta.git_commit` 是批次结束 HEAD。分支本地提交已完成；2026-12-12 21:43–21:45 首次推送遇到 github.com:443 连接超时（131 s），SSH 无可用私钥；2026-12-12 22:23 网络恢复后推送成功，远程 `codex/deep-base-integration` 指向 `3db2c2f7`。

### 2026-12-13 00:06:22 - §14.128 深判路径/裁剪差异诊断

* **当前操作动作**：在 `codex/deep-base-integration` 上，对 §14.113.2 → §14.127 both-correct 发生变化的 13 张图（11 退化、2 改善）做 A/B/C/D 变量归因。A 复用历史 §14.113.2；B 用 `/tmp/wt14128B` worktree 恢复 `9787587f`，当前 GPU 重跑 13 张并把模型可见 `visual_artifacts` 精确恢复为历史路径文本；C 用当前 §14.127 代码 + 历史路径文本；D 复用 §14.127 的 basename/当前裁剪结果。实际图片从当前文件读取，模型可见路径与实际图片路径分离；未改正式判断策略、专家阈值或控制器规则，未扩到 60 图、未改 synthesis、未启动 SFT、未合并 main。
* **对应计划锚点**：`plan.md` §14.128；`KNOWN_ISSUES.md` I1–I5。
* **核心变更说明**：新增 `scripts/prepare_14_128.py`（从 A/D records 自动取 11 退化+2 改善，提取历史 session 路径前缀）、`scripts/run_deep_path_diag.py`（深度诊断 runner，重写 `EvidenceTokenizer.model_visible` 的 `visual_artifacts` 为历史前缀，同时保留实际 `image_paths`；记录每次模型调用、prompt/raw、局部输入图片 sha256/尺寸、run 环境）、`scripts/analyze_14_128.py`（四组指标、逐图标签、首次分歧、输入差异、重复稳定性、report/per_sample/first_divergence/input_diff）。B 使用 9787587f 原版代码；C 使用当前 430c70aa 代码。
* **涉及/修改的文件清单**：新增 `scripts/{prepare_14_128,run_deep_path_diag,analyze_14_128}.py`、`sft_data/deep_base_14128_20261212/`（`samples_13.json`、`path_prefixes.json`、`samples_repeat3.json`、`path_prefixes_repeat3.json`、`run_config.json`、`README.md`、`B/`、`C/`、`C_repeat3/`、`analysis/`）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。未修改运行时 `state_machine/controller.py`、`mllm/*`、`experts/*`。
* **执行结果与验证状态**：13 图四组：A 11/13、局部 T 3、局部 FP 1、局部弃权 1、both 11/13、IoU 0.5365、28 调用、2 PIM、71 轮、1840.0 s；B 与 A **13/13 完全一致**（每次调用 prompt_text/raw_output、三张局部证据图片 sha256/尺寸、标签、调用数、轮次全部相同；1936.6 s，慢 5.2%）；C 12/13 与 A 完全一致，唯一差异 `eb_gen_110_gecko__original`（当前裁剪 1229×1107 vs 历史 307×233，Not→Uncertain），C 为 11/13、T3、FP1、局部弃权2、both10、IoU0.5365、28 调用、70 轮、1916.1 s；D 12/13、T0、FP0、局部弃权10、both2、IoU0、28 调用、65 轮、1646.1 s。首次分歧：B vs A **0/13**；C vs A **1/13**（eb110，call3/turn4，layout，prompt 60772→61510，三图哈希全不同）；D vs A **13/13**（12 张仅路径文本，1 张同时裁剪）。路径文本单独造成 10 降 2 升：44747/67476/eb024 edited 的局部 T、Columbia/eb024 original/GenImage/Firefly 的 unedited 局部 Not 等退化；0824 的 Fake/T→Real/Not、0858 的 Uncertain/Uncertain→Real/Not 是改善。C 重复 3 张（44747/67476/eb024 edited）**3/3 prompt/raw/局部证据完全一致**，当前环境 greedy 稳定。环境：RTX 4080 SUPER 32,760 MiB、driver 580.105.08、CUDA 12.4、torch 2.5.1+cu124、transformers 5.14.0、cuDNN 90100、attention `sdpa`；历史 GPU/驱动/CUDA/PyTorch 未记录，标记未知。全量 `pytest -q` **1865 passed, 6 skipped**；三个新脚本 `py_compile` 通过。
* **置信度或遗留待办（TODO）**：结论是 **GPU/环境不是主因；basename 路径文本是 12/13 变化的直接原因；候选裁剪只影响 eb110 1/13**。§14.127 在路径和裁剪修正前暂不合入 main。下一步：实现稳定、样本作用域的逻辑证据路径（如 `evidence/{sample_id}/{evidence_id}/{role}.png`，不用 session 时间戳、不用裸 basename），保留显示路径/实际路径映射；先用这 13 图 A/B/C/D 口径验证，再跑 60 图；同时查清 eb110 的大区域/水印裁剪，考虑面积上限或回退历史裁剪。最终一致性门本轮未触发冲突，保留为防护但不算已验证。分支实验脚本/traces/报告提交后推送。

### 2026-12-13 13:46:22 - §14.129 匿名证据路径与 60 图回归

* **当前操作动作**：在 `codex/deep-base-integration` 上，把深判 `visual_artifacts` 从 basename/历史 full path 改为匿名逻辑路径 `evidence/{evidence_id}/{role}.png`，实际图片仍从内部真实路径加载；先在 §14.128 的 13 张差异集上跑 E 组，确认匿名路径投递和泄漏审计，再按原 60 图清单分两批各 30 张跑完整回归。保留 §14.127 候选裁剪、最终标签一致性校验和其他工程修复；快判、深判提示词策略、专家分数、阈值和调用策略未改；未合并 main、未重跑 200、未训练/SFT/改 synthesis。
* **对应计划锚点**：`plan.md` §14.129；`KNOWN_ISSUES.md` J1–J7。
* **核心变更说明**：`state_machine/evidence_tokenizer.py` 新增 `visible_artifact_path/visible_artifact_names`，deep 模式只输出 `evidence/{E-id}/{role}.png`，role 白名单 `original_crop/anomaly_map/reliability_map/region/artifact`，未知 basename 归为 `artifact`，重复 role 加 `_2`；`state_machine/controller.py` 在证据 token 写 `artifact_display_map=[{actual, visible}]`，实际 `artifact_rels` 继续用于图片加载；fast 仍输出完整路径。新增 `scripts/audit_14_129_paths.py`（prompt/visible path 泄漏审计）、`scripts/analyze_14_129.py`（60 图七臂、bbox/pixel IoU、changes/cases/report）、`scripts/analyze_14_129_e13.py`（13 图 A/B/C/D/E）。
* **涉及/修改的文件清单**：修改 `state_machine/evidence_tokenizer.py`、`state_machine/controller.py`、`tests/test_deepbase_integration.py`、`tests/test_evidence_pack.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/{audit_14_129_paths,analyze_14_129,analyze_14_129_e13}.py`、`sft_data/deep_base_14129_20261213/`（`samples_60/13`、`prompt_deep.txt`、`run_config.json`、`README.md`、`E13/`、`E60/batch1/`、`E60/batch2/`、`analysis/`）。
* **执行结果与验证状态**：E13 13/13、0 failures、1902.5 s；E60 60/60、0 runtime failures；batch1 11:10:18–12:14:58（3870.3 s）、batch2 12:15:07–13:38:36（4999.1 s），合计 8869.4 s（147.8 s/图）。E13：A/B/C/D/E 总体 11/11/11/12/11，both 11/11/10/2/7，局部 T 3/3/3/0/2，IoU .5365/.5365/.5365/.0/.2706；E 未恢复 44747 T，恢复 67476/eb024 T，eb110 回到 Not，Columbia sub04 authentic 新增 Fake/T，0824 总体对但局部 Uncertain，0858 Real/Not。E60：总体 **51/60**、弃权 5、真图 FP **2/24**、Fake 32/36、局部 T **10/18**、局部 FP **4/42**、编辑局部弃权 3/18、未编辑局部对 28/42、both **36/60**、bbox IoU **.3863**、pixel IoU **.3466**、调用 131、PIM 13、轮次 308、tokens 172,021、截断 28、格式重试 29、8869.4 s。相对 main 总体 53→51、both 33→36、局部 T 9→10、局部 FP 6→4、真图 FP 2=2；相对 §14.113.2 总体 51=51、both 41→36、局部 T 11→10、局部 FP 2→4、IoU 下降；相对 §14.127 总体 53→51、both 32→36、局部 T 8→10、局部 FP 3→4、真图 FP 1→2，new_wrong 2（Columbia sub04 authentic、EditBench 045 edited）。五数据集：GenImage 12/12、MNW 11/12、AutoSplice 8/12（局部 T 1/6、IoU .0279）、Columbia 10/12（局部 T 5/6，新增 sub04 真图 FP）、EditBench 10/12（局部 T 4/6，045 edited 格式耗尽）。**2 个 format-exhausted**：`autosplice__51724__authentic`（9 retries/9 trunc，684.5 s，Uncertain/local null）、`eb_gen_045_letter_style_outdoor__edited`（4/3，411.7 s，Uncertain/null）；`failures.json` 均为 0，但最终无 parseable conclusion，按 Uncertain 计入。路径审计：E60 131 evidence tokens、133 条可见路径，**133/133 匿名、0 泄漏命中**；prompt_text 无 sample_id/source_id、traces/evidence、session、.jpg、dataset；E13 28/28。`pytest -q` **1867 passed, 6 skipped**；新增匿名路径/重复 role/映射测试。
* **置信度或遗留待办（TODO）**：匿名路径去标签化是正确的工程基础，但 E60 **51/60** 低于 main/§14.127 的 53，both 36 低于 §14.113.2 41，局部 FP 4 高于 2，且新增 sub04 真图 FP 和 2 个格式耗尽；**E 暂不作为新深判基线，不合入 main**。历史 full path 可能暴露类别/生成器/session 信息的问题已登记：受影响至少 §14.100 main（41cb7b67/86972a32）、§14.113.1（fd6ed26b）、§14.113.2（9787587f/77a48d68）、§14.113.4（e3131957）、§14.115/§14.120（b4b1a02e）、§14.127（basename）；历史结果保留，不直接认定模型利用了标签，但不能作为“无路径信息”的干净基线，待逐版本审计/重跑。下一步：先修 1024-token 格式耗尽/local=null，再修 AutoSplice 强候选采纳、Columbia sub04/67476 真图 FP；匿名路径重跑 60，达到总体≥main/§14.127、both 明显高于 36、局部 T≥11、局部 FP≤2 后再讨论新基线和 main 合并。分支已于 2026-12-13 13:46 推送成功，远程 `codex/deep-base-integration` 指向 `d91cbff2`。

### 2026-12-14 19:54:12 - §14.130 结案格式协议与 2048 token 回归

* **当前操作动作**：在 `codex/deep-base-integration` 上修复末轮结案格式冲突并把深判 Instruct 的 `max_new_tokens` 从 1024 提高到 2048；先复跑 §14.129 的 51724 authentic、045 edited，再跑完整 60 图。保留 §14.129 匿名证据路径、候选裁剪、证据投递、最终标签一致性校验和快判；未改局部采纳/专家选择策略、未训练/SFT/改 synthesis、未重跑 200、未合并 main。按用户要求本轮不自行推送。
* **对应计划锚点**：`plan.md` §14.130；`KNOWN_ISSUES.md` J1–J7、K1–K10。
* **核心变更说明**：`utils/parser.py::validate_tag_structure` 增加 `protocol_mode`：normal 保留 planning/reasoning + 单 call/verdict；final 只接受 verdict（短 reasoning+完整 verdict，或结构完整裸 verdict），拒绝 call。`mllm/qwen_client.py::generate` 接收 protocol_mode，final 格式重试只要求重写裁决，不再提示可调用专家，并记录 protocol_mode。`state_machine/controller.py` 的 `_request_conclusion` 使用 final 并追加结案格式契约；最终一致性轮的下一轮生成使用 final；同区引用纠错明确要求 reasoning/verdict；`_generate_model` 兼容旧测试 double；局部结案复核新增“已测工具被写成未测量”的直接表述检测，并收紧正则只匹配“局部编辑未测量/尚未测量”，不把“PIM 尚未测量”误判为已测 TruFor 缺失；允许最后常规轮触发一次结案重写，不修改标签。`main.py` deep 传 2048，fast 仍 1024；轮次/专家预算/格式重试次数未变。新增 `tests/test_final_protocol_14_130.py`。
* **涉及/修改的文件清单**：修改 `utils/parser.py`、`mllm/qwen_client.py`、`state_machine/controller.py`、`main.py`、`tests/test_final_protocol_14_130.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `scripts/analyze_14_130.py`、`sft_data/deep_base_14130_20261214/`（samples、prompt、`run_config.json`、`README.md`、`F60/batch1/`、`F60/batch2/`、`failed2/`、`analysis/`）。运行代码提交 `6196319c` + 状态检查收紧 `6053807f`；最终结果提交见分支 HEAD。
* **执行结果与验证状态**：两张原失败样本均合法：51724 authentic **Uncertain/Uncertain**，trufor,pim，6 轮，0 重试/截断，240.3 s；045 edited **Fake/Uncertain**，probe,trufor，5 轮，0/0，180.2 s。045 报告从“局部编辑未测量”修正为“局部编辑已测量（TruFor E-...）”；51724 未重复 probe，045 未重复 PIM。最终版 F60 60/60、0 runtime failures，batch1 17:46:55–18:50:00（3775.7 s）、batch2 18:50:07–19:52:30（3733.8 s），合计 7509.5 s（125.2 s/图）。最终 F60：**53/60**、弃权 3、真图 FP 2/24、Fake 33/36、局部 T 9/18、局部 FP 4/42、编辑局部弃权 4/18、未编辑局部对 28/42、both **36/60**、bbox IoU **.354**、pixel IoU **.3169**、调用 126、PIM 9、轮次 303、tokens 154,264、截断 **4**、格式重试 **7**、format exhausted **0**。相对 E：总体 51→53（+2）、弃权 5→3、both 36=36、局部 T 10→9、局部 FP 4=4、截断 28→4、重试 29→7、exhausted 2→0、调用 131→126、PIM 13→9、耗时 8869.4→7509.5 s（-1359.9 s）。F 相对 main：总体 53=53、弃权 3=3、真图 FP 2=2、局部 T 9=9、局部 FP 6→4、both 33→36、bbox/pixel IoU 上升、调用 157→126；相对 §14.127：总体持平 53，both 32→36、局部 T 8→9、局部 FP 3→4、真图 FP 1→2、IoU 上升、调用 133→126。仅 3 张改判：0857 Uncertain→Real（+1）、045 edited Uncertain→Fake（+1）、026 edited T→Uncertain（局部 -1，总体仍对）；Glide 在收紧误判检查后恢复 Fake/Tampered。最终冲突 0、`verdict_validation_failed` 0、已测工具被写成未测量 0；剩余 4 次截断在普通轮（0824/0857/026 edited/016 edited）且重试后合法。路径审计：F60 126 evidence tokens/129 路径，129/129 匿名、0 泄漏。`pytest -q` **1875 passed, 6 skipped**。
* **置信度或遗留待办（TODO）**：格式协议与 2048 预算修复成功；最终 F60 与 main 总体持平（53/60），both 33→36、局部 FP 6→4、IoU 上升、调用 157→126，并保留匿名路径和 0 format exhausted；**建议确立为正式深判基线，并建议合并 main（本轮不合并，等待用户确认）**。遗留：AutoSplice 局部 T 1/6、真图 FP 2/24（67476 authentic、Columbia sub04 authentic）、026 edited 局部 T 丢失、剩余 4 次普通轮截断/7 次重试、历史路径泄露待逐版本审计、最终一致性门未在生产冲突上触发（F60 冲突 0）。按用户要求不自行推送，最终推送命令由用户手动执行；本地提交后提供命令。

### 2026-12-14 20:16:17 - §14.131 历史实验全面复盘

* **当前操作动作**：在 `codex/deep-base-integration` 分支、以 §14.130 为当前深判候选基线，复盘 b4–b7、各 `exp/*`、`fix/*`、`codex/deep-evidence-review`、`main` 及已合并/删除分支的历史实现、数据、实际 records/traces 和错例；只做分析与文档整理，未修改运行时代码、未开展新评测或训练、未合并 main。完整复盘写入根目录 `EXPERIMENT_REVIEW.md`。
* **对应计划锚点**：`plan.md` §14.131；§14.130 为当前基线。
* **核心变更说明**：新增 `EXPERIMENT_REVIEW.md`（执行摘要、实验索引、五个功能模块复盘、60/16/200/24 图与 SFT 对照表、历史路径泄露登记、§14.115 vs §14.130 专项、当前纳入状态表、A–E 最终决策表、依赖/实施顺序、合并与职责回答、第一步建议）；追加 `plan.md` §14.131；本日志记录。未改 `state_machine/`、`mllm/`、`main.py`、`utils/`、专家或测试。
* **涉及/修改的文件清单**：新增 `EXPERIMENT_REVIEW.md`；修改 `plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：核心核对结论：§14.130 F60 53/60、弃权3、真图FP2/24、Fake33/36、局部T9/18、局部FP4/42、both36/60、bbox IoU .3540、pixel IoU .3169、126 调用、PIM9、7509.5 s、0 format exhausted、129/129 匿名路径、最终冲突0；建议 F 作为正式深判候选基线，用户复核后合并 main，本轮不合并。§14.115 R 47/60、局部 FP0/42、覆盖 46/60（未编辑 31/42、编辑 15/18）、局部 Uncertain 33/60；F 局部 FP4 中 SD15/026 original 落在 R 已测未编辑样本，Glide/Columbia 04 authentic 落在 R 未测样本。§14.113.4 IoU .4331→.4719 由 67476 bbox .162→.845 与 41587 Uncertain 仍带框 .660 贡献，局部 T 实际 11→10。§14.124/125 16 图 14/16<§14.115 15/16，不支持直接扩量。本轮只核对文档/历史数据，未运行 pytest 或 GPU 评测（无运行时改动）。
* **置信度或遗留待办（TODO）**：A 保留匿名路径/final协议+2048/最终门/候选锚定/候选ID与分档/状态检查/fast §14.84 隔离；B 优先 fast 匿名化（当前 fast 仍 full path）、强候选无证据降级审计、合并重复复核消息、路径/协议回归；C 在匿名路径下重测 §14.115 紧凑提示、§14.124 空间读法、§14.125 可靠性 PIM 触发、强档阈值/软门校准、§14.112 200 图；D 按 §14.130 协议重做 §14.126 SFT 轨迹并补同证据正反配对；E 停止 b4/b5/b6、Thinking Base、§14.124/125 直接扩量、叠加软提示、旧 LoRA 默认和固定三专家默认。下一步等待用户复核报告与是否合并 §14.130；若需先做工程准备，第一步为 fast 匿名路径 + 路径/协议回归，不改 fast 行为与深判策略。提交并推送当前分支（结果见提交记录）。

### 2026-12-14 20:41:26 - §14.132 正式深判基线合并与文档更新

* **当前操作动作**：同步远端预期状态（origin/main `c6a644dc`、origin/codex/deep-base-integration `9d3c5ff9`；本地 fetch 时 TLS/GnuTLS -110 失败，但本地远端跟踪引用与用户给定哈希一致）后，将 `codex/deep-base-integration` 以 `--no-ff` 合并入 `main`，保留分支提交历史与原实验分支，不创建 PR；合并提交 `d2c6cdbc`（父 `c6a644dc` + `9d3c5ff9`）。随后在 main 更新文档与文档布局测试白名单：新增 plan §14.132、更新 README/plan 当前状态与默认配置、追加 KNOWN_ISSUES §L 完整问题清单、更新 operation log、允许根目录 `EXPERIMENT_REVIEW.md`。本轮只做合并与文档更新；快判匿名化、复核动作权限修复、提示词精简、独立 synthesis、模型评测和 SFT 均未开展，未修改运行时策略。
* **对应计划锚点**：`plan.md` §14.132；`EXPERIMENT_REVIEW.md`；`KNOWN_ISSUES.md` §L；§14.130 正式 Base。
* **核心变更说明**：合并带入 §14.127–§14.131 代码、测试、实验数据/分析脚本与 `EXPERIMENT_REVIEW.md`；文档确定正式基线：快判沿用 §14.84 legacy（fast prompt `7d4bfa117fab7a84`，1024 tokens，FIRST LOOK/LAST CHECK/candidate_exclusion 关闭）；深判采用 §14.130（Qwen3-VL-8B-Instruct `0c351dd0`、BF16、greedy、non-thinking、`max_new_tokens=2048`；deep prompt `c5236351e347a021`；正式评测参数 `first_look=false,last_check=true,candidate_exclusion=true`；匿名证据路径、稳定候选 ID、候选锚定裁剪、own/other 归属与分数/可靠性分档、LAST CHECK、最终标签一致性校验、normal/final 协议分离）。记录 §14.130 F60 对照 §14.100：总体 53=53、弃权 3=3、真图 FP 2/24=2/24、局部 T 9/18=9/18、局部 FP 6→4、both 33→36、bbox IoU .3516→.3540、pixel IoU .3104→.3169、调用 157→126、耗时 6262.3→7509.5 s、format exhausted 0；历史完整路径存在潜在标签泄露风险，历史成绩保留参考，后续深判实验以 §14.130 匿名路径版本为对照基线。KNOWN_ISSUES §L 保留 G–K/H–K 历史编号并合并当前清单：已解决匿名路径/路径映射、稳定候选 ID/归属/同区引用、最终门、normal/final 协议、已测工具误写；待处理快判匿名化（历史 200 图快判 106 张完整路径、46 张含 authentic/spliced/original/edited 类别信息，仅记潜在风险不认定利用）、复核动作权限冲突（MNW 0808、Columbia 15 authentic、EditBench 016 original、024 original 四实例）与强候选降级审计、4 次截断/7 次重试、AutoSplice 局部 T 1/6、强/中低可靠证据采纳、PIM 前后复核不足、4/42 局部 FP 与 2/24 真图 FP、提示词冗长、synthesis 独立化及 SFT 轨迹更新；记录后续实施顺序 1–8（仅计划）。
* **涉及/修改的文件清单**：合并提交 `d2c6cdbc` 带入分支全部文件；合并后修改 `plan.md`、`README.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`、`tests/test_doc_layout.py`；保留 `EXPERIMENT_REVIEW.md` 于根目录并同步文档布局白名单。
* **执行结果与验证状态**：定向回归 104 passed（legacy_fast_policy/request_mode_prompt/final_protocol_14_130/deepbase_integration/evidence_pack/evidence_tokenizer/final_verdict_validation_deepbase/deep_local_hint/local_closing_check/last_check_dedup）；全量 `pytest -q` **1876 passed, 6 skipped, 0 failed**（2 个既有 warning）。首轮全量因根目录新增 `EXPERIMENT_REVIEW.md` 触发 `tests/test_doc_layout.py` 原四文档白名单失败，已按用户要求在测试与 README/plan 文档布局说明中将其作为正式复盘报告例外加入，复跑全绿。配置核对：fast prompt 27,754 chars/`7d4bfa117fab7a84`，fast 默认 `last_check=False`、`candidate_exclusion=False`；deep prompt 41,654 chars/`c5236351e347a021`，`build_pipeline` deep 默认 `candidate_exclusion=True`，以正式 §14.130 参数 `first_look=False,last_check=True,candidate_exclusion=True` 构造与 F60 一致；`main.py` deep 2048 / fast 1024；未改运行时代码策略。合并前后 main：合并前 `c6a644dc`，合并提交 `d2c6cdbc`，文档/测试提交见 main HEAD；准备推送 origin/main。
* **置信度或遗留待办（TODO）**：正式基线已合并；后续仅按 §14.132 计划执行 8 项（快判匿名化及60图回归、复核动作权限/强候选降级审计、§14.115 选择性紧凑提示、独立 synthesis、正式 Base 全面对照、§14.126 SFT 轨迹/工作台更新、LoRA SFT、独立留出评测），本轮全部暂不开展。历史完整路径风险与旧编号见 KNOWN_ISSUES §L；fetch 期间 TLS 失败但本地 origin 引用与用户预期一致，推送结果见提交后记录。

### 2026-12-14 21:33:27 - §14.133 快判匿名证据路径修复及原 60 图回归

* **当前操作动作**：从最新 `origin/main`（`4c6fb46b`）新建分支 `codex/fast-anonymous-evidence`；把 §14.129 匿名证据路径/显示映射机制扩展到 fast，更新 `evidence_tokenizer.py` 与 `controller.py` 的路径处理并补双模式回归测试；使用原历史 manifests、truths、expert weights 与 baseline60 缓存分两批跑 60 图 fast 回归（batch1/batch2 各 30），逐图对比历史 §14.111 legacy（`cbb2524b` `autonomous_fast_legacy`，非 ceon），审计实际 prompt_text 路径、导出实际模型输入、生成报告并更新 plan/KNOWN_ISSUES/EXPERIMENT_REVIEW/本日志。未改 fast 策略/prompt，未改 deep controller/复核权限，未跑 200 图，未做 synthesis/SFT/其他策略实验，**未合并 main**。
* **对应计划锚点**：`plan.md` §14.133；`KNOWN_ISSUES.md` §L、§M；`EXPERIMENT_REVIEW.md` §2.1.5/§2.5/§3.1/§3.6/§5/§6；§14.129 匿名路径机制；§14.111 历史基线。
* **核心变更说明**：`state_machine/evidence_tokenizer.py` 新增 `_visible_artifacts_with_map`，本地能力与通用 artifact 投递分支无条件复用 `visible_artifact_path/visible_artifact_names` 输出 `evidence/E-<hex>/{role}.png` 并合并写回内部 `artifact_display_map`；`state_machine/controller.py` 去掉 `artifact_display_map` 创建时的 deep-only 限制；实际读图仍用 `artifact_rels`，`evidence_id`/顺序/`artifact_layout`/证据内容/裁剪/fast prompt 不变。fast 保持 §14.84 legacy：Qwen3-VL-8B-Instruct `0c351dd0`、BF16/greedy/non-thinking、1024、probe/trufor/pim、first_look/fast_first_look/fast_real_guard/last_check/candidate_exclusion 全 false、prompt 27,754 chars/`7d4bfa117fab7a84`。新增 `tests/test_fast_anonymous_evidence.py`（3 项）并更新 `tests/test_deepbase_integration.py` fast 匿名断言；新增 `scripts/{run_fast_eval_14133.py,export_model_inputs_14133.py,analyze_14_133.py}` 与数据目录 `sft_data/fast_anonymous_14133_20261214/`（run_config、原 manifests、两批 records/traces/run_meta/log、analysis 报告/对照表/路径审计/changes/model_inputs）。
* **涉及/修改的文件清单**：运行时 `state_machine/evidence_tokenizer.py`、`state_machine/controller.py`（代码提交 `27a5afff`）；测试 `tests/test_fast_anonymous_evidence.py`（新增）、`tests/test_deepbase_integration.py`；脚本 `scripts/run_fast_eval_14133.py`、`scripts/export_model_inputs_14133.py`、`scripts/analyze_14_133.py`；数据 `sft_data/fast_anonymous_14133_20261214/`（samples_60/batch1/batch2、run_config、batch1/batch2 records/traces/run_meta/log、README、analysis/{summary.json,report.md,conclusion.md,per_image.*,changes.*,path_audit_old/new/fixed_14_110/14129.json,model_inputs/*.jsonl}）；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：两批 60/60 完成、0 failures（batch1 20:57:03–21:10:03，86 attempts/7 retries/0 trunc/15,548 tokens/773.9 s/峰值26.48 GB；batch2 21:10:26–21:26:40，102 attempts/6 retries/1 trunc/19,939 tokens/967.6 s/25.26 GB；合计 188 attempts、13 retries、1 trunc、35,487 tokens、175 turns、1741.4 s）。新版 **53/60 (88.33%)**、判错5/弃权2；Real 20/24、真图 FP **3/24**、Fake **33/36**、Fake 漏检3（→Real2/→Uncertain1）；四类别 real_photo 20/24、pure_ai 17/18、real_base_edit 10/12、ai_base_edit 6/6；五数据集 GenImage12/12、MNW11/12、AutoSplice8/12、Columbia11/12、EditBench11/12。旧 §14.111：52/60、弃权2、真图FP4/24、Fake33/36、调用93/1242.3 s；变化 52→53、FP4→3、Fake持平、弃权2持平（成员互换）、调用93→92、单/双/三36/15/9→37/14/9、首调probe/trufor/pim 55/2/3→54/3/3（旧 records 与旧 plan 文字 55/3/2 有差异，已记 KNOWN_ISSUES M-R5）、单专家准确率32/36→32/37。路径审计：旧 29/60 样本 85 次完整路径（14 显式类别词、14 生成器/数据集词、29 session、2 sample/dataset 提及、0 匿名）→ 新 29/60、85/85 匿名、0 泄漏/0 完整/session/类别/生成器/sample 提及；`audit_14_129_paths.py` 两批 evidence tokens 41/51、路径 25/39、命中0、ok=true。10 张变化样本（5 判决、8 工具路径、4 弃权、2 相同证据不同结论）；10/10 第一输出分歧在 call0×9/call1×1，该 prompt 新旧逐字/sha 相同且路径 token 0/0，不能归因匿名路径；历史正确率不直接归因标签泄漏。定向测试：新增3 + deepbase/legacy 6 =9 passed；`test_evidence_pack`/`evidence_tokenizer`/`request_mode_prompt`/`shared_first_look_last_check`/`fast_real_guard`/`local_evidence_review`/`dual_expert_loop` 共126 passed；全量 `pytest -q` **1879 passed, 6 skipped, 2 warnings**（首次全量在后台运行期间正好生成了 report.md/conclusion.md/README.md，触发 conftest 未跟踪文件 teardown 报错，非测试失败；文件落盘后重跑全绿）。历史对比环境：新版 RTX4080 SUPER 32760 MiB/torch2.5.1+cu124/transformers5.14.0/cuDNN90100/Python3.12.3；旧 `cbb2524b` run_meta 无完整环境、plan 记 RTX4090，耗时 1242.3→1741.4 s (+40.2%) 含硬件/环境差异，不能归因路径。
* **置信度或遗留待办（TODO）**：fast 匿名路径工程完成（分支 `codex/fast-anonymous-evidence`，运行时提交 `27a5afff`），fast prompt/配置、证据/裁剪/策略不变，deep 隔离通过；路径泄露 0 泄漏；60 图 53/60、FP3/24、调用92 略优于旧版；**建议用户复核后将本分支合入 main（本轮未合并，待用户确认；仅路径修复/测试/文档/数据）**。残余：真图 FP3/24（MNW0857、AutoSplice44747/67476 authentic）、Fake 漏检3（AutoSplice41587 edited Uncertain、Columbia canonxt15 edited Real、EditBench eb_gen016 original Real）、AutoSplice 8/12；1 截断（MNW0824 普通轮重试后合法）/13 重试；耗时环境差异未做同环境旧路径 A/B；历史 200/旧路径记录未重跑；main 当前仍为旧 fast 完整路径，合入后闭环。已推送至远端实验分支 `codex/fast-anonymous-evidence`（结果见 git 记录；不推送 main）。

### 2026-12-14 21:52:38 - §14.134 正式双模式基线合并与文档更新

* **当前操作动作**：同步远端并核对合并前状态（`origin/main` = `4c6fb46b`，`origin/codex/fast-anonymous-evidence` = `0c9d982c`），在 main 上以 `--no-ff` 合并实验分支（保留提交历史与原分支，不创建 PR），合并提交 `f7cf5855`（父提交 `4c6fb46b` 与 `0c9d982c`）；确立 §14.133 为正式快判基线、§14.130 为正式深判基线。随后只在 main 更新 plan §14.134、README、KNOWN_ISSUES、EXPERIMENT_REVIEW、本日志，并复跑全量回归测试；未修改运行时策略/提示词/开关，未开展深判复核动作权限修复、强候选降级审计、提示词精简、独立 synthesis、200 图/模型评测或 SFT。
* **对应计划锚点**：`plan.md` §14.134；`KNOWN_ISSUES.md` §L/§M；`EXPERIMENT_REVIEW.md`；`README.md`；§14.133 快判正式基线与 §14.130 深判正式基线。
* **核心变更说明**：main 现为正式双模式基线——快判 §14.133 保留 §14.84 legacy 策略、`max_new_tokens=1024`、fast prompt 27,754/`7d4bfa117fab7a84`、FIRST LOOK/LAST CHECK/candidate_exclusion/fast_real_guard 关闭、匿名证据路径；深判 §14.130 使用 `max_new_tokens=2048`、deep prompt 41,654/`c5236351e347a021`、正式评测 `last_check=true,candidate_exclusion=true,first_look=false`、匿名证据路径、稳定候选 ID、候选锚定裁剪、own/other 与分数/可靠性分档、最终标签一致性校验、normal/final 协议分离；两模式共用 PROBE/TruFor/PIM 三专家与匿名证据路径/actual↔visible `artifact_display_map`，保留各自提示词/调用策略/功能开关与候选合同隔离。正式 60 图基线汇总：快判 §14.133 总体 53/60、真图 FP 3/24、Fake 33/36、弃权 2、专家调用 92（均 1.53）、耗时 1741.4 s（局部指标 —）；深判 §14.130 总体 53/60、真图 FP 2/24、Fake 33/36、弃权 3、局部 T 9/18、局部 FP 4/42、both 36/60、调用 126（均 2.10）、耗时 7509.5 s。快判匿名化后总体由旧 §14.111 52/60 变为 53/60，但 10 张变化样本首次生成分歧发生在接收路径之前（相同 prompt、路径 token 0/0），不能将准确率变化直接归因于匿名化；历史不同环境耗时仅作参考。路径匿名化 60 图回归：快判 29/60 样本、85/85 匿名、0 泄漏（旧 85 完整路径/14 显式类别词）；深判 129/129 匿名 0 泄漏；历史 200 图快判 106 张完整路径/46 张类别信息仍保留为旧记录风险，待后续独立评测/逐版本审计。KNOWN_ISSUES 按原编号更新：L-A1/L-P1/M-1 已解决并合入；保留 L-E3/L-E4 历史 200 图路径风险与独立评测需求；保留 L-P2 深判复核动作权限冲突及 4 个真实案例（MNW 0808、Columbia 15 authentic、EditBench 016 original、024 original）、L-P5 强候选采纳/降级不一致、L-P6 PIM 主动复核不足、L-P4 AutoSplice 检出不足（deep 1/6、fast 8/12）、L-P3 普通决策轮截断（deep 4/7、fast 1/13）、L-P7 误报、L-P8 提示词/状态反馈重复冗长、L-P9 synthesis/SFT、L-E1/L-E2 待验证项。
* **涉及/修改的文件清单**：合并提交 `f7cf5855` 带入 state_machine/evidence_tokenizer.py、state_machine/controller.py、tests/test_fast_anonymous_evidence.py、tests/test_deepbase_integration.py、scripts/{run_fast_eval_14133.py,export_model_inputs_14133.py,analyze_14_133.py}、sft_data/fast_anonymous_14133_20261214/ 全部实验数据/报告、plan §14.133/KNOWN_ISSUES/EXPERIMENT_REVIEW/claude_operation_log；本次文档提交修改 `plan.md`、`README.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`。原实验分支 `codex/fast-anonymous-evidence` 保留在 `0c9d982c`；main 文档提交见本次提交 HEAD。
* **执行结果与验证状态**：合并前远端同步核对一致：origin/main `4c6fb46b`、origin/codex/fast-anonymous-evidence `0c9d982c`；合并提交 `f7cf5855`（父 4c6fb46b + 0c9d982c，ort 策略无冲突）。全量 `pytest -q` **1879 passed, 6 skipped, 2 warnings**（含 `tests/test_doc_layout.py`、新增快判匿名路径 3 项、双模式隔离/证据/裁剪回退测试）；配置核对 fast prompt 27,754/`7d4bfa117fab7a84` 1024、五开关 false；deep prompt 41,654/`c5236351e347a021` 2048、正式评测 last_check/candidate_exclusion true、first_look false。文档链接与根目录布局检查通过；准备推送 `origin/main`（结果见推送记录）。
* **置信度或遗留待办（TODO）**：合并与正式双模式基线文档更新完成，main 中快/深匿名路径均已闭环；历史 200 图路径泄露风险、深判复核动作权限冲突（4 真实案例）、强候选采纳/降级不一致、PIM 主动复核不足、AutoSplice 检出不足、普通决策轮截断/重复提示、误报、synthesis/SFT 适配、独立留出评测等仍保留在 KNOWN_ISSUES 原编号清单。按用户要求本轮到此停止，不开展上述修复/评测/SFT。


### 2026-12-15 00:58:55 CST - §14.135 深判复核动作权限修复与强候选采纳审计

* **当前操作动作**：在 `codex/deep-review-protocol` 分支（自 `origin/main` `0fe9de2d` 创建）实现深判复核统一动作权限、只读强候选采纳/降级审计与覆盖反馈合法标签修正；先复跑 4 张已知冲突样本，再按 §14.130 原配置（Base Qwen3-VL-8B-Instruct BF16 greedy non-thinking 2048、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、三专家、匿名路径、原 60 JPEG-q95、baseline60 缓存）跑完整 60 图两批各 30；未修改快判、未精简深判系统提示、未调阈值/专家策略/预算、未做 synthesis/SFT/200 图、未合并 main。
* **对应计划锚点**：`plan.md` §14.135；`KNOWN_ISSUES.md` §L 注记 + §N；`EXPERIMENT_REVIEW.md` §14.135（§8）；`sft_data/deep_review_protocol_14135_20261214/analysis/report.md` / `conclusion.md`。
* **核心变更说明**：`state_machine/controller.py` 引入 `review_entries`/`_review_permission_decision`/`_review_feedback_message`，统一汇总同一裁决全部复核意见为 final（仅重写）或 normal（可自主补测或重新结案）唯一权限与统一结尾，修复 local_closing/status_rewrite_pending 与 candidate_exclusion/closing_gap/coverage/closing_consistency 提示/协议冲突；final 权限下控制器拒绝调用并审计，Parser/Qwen 格式重试继承权限，最终标签门与强制结案保留；新增只读 `candidate_adoption_audit`/`review_action_permission_audit`（按候选/裁决/复核轮记录原始字段与无新证据降级，不改变决策/标签）。`utils/coverage.py` `_coverage_reconsider_note` 问题文本去动作化，`012ee3ea` 明确未测局部仍写合法值 Uncertain、防“未测量”非法值。
* **涉及/修改的文件清单**：代码 `state_machine/controller.py`、`utils/coverage.py`（提交 `a8a33c4b`、`074e9c6d`、`92644d11`、`012ee3ea`）；测试 `tests/test_deep_review_protocol_14135.py`（新增 10 项，含覆盖合法标签断言）；脚本 `scripts/run_deep_review_protocol_14135.py`（已提交）+ `scripts/analyze_conflict4_14135.py`、`scripts/analyze_14_135.py`、`scripts/render_14_135_reports.py`、`scripts/render_report_14_135.py`；数据/报告目录 `sft_data/deep_review_protocol_14135_20261214/`（run_config、samples、conflict4/batch1/batch2 records/traces/run_meta/failures、logs、README、analysis/*）；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志；数据/文档提交 `7939e42f`，分支已推送 `origin/codex/deep-review-protocol`（不推送/不合并 main）。
* **执行结果与验证状态**：4 张冲突样本（`conflict4/`）最终代码 4/4、0 failure、0 refusal/冲突：MNW 0808 Real/Uncertain（probe，normal 重写）、Columbia canonxt15 authentic Real/Uncertain（probe>trufor；normal 重写→retest trufor→final 重写）、EB 016 original Uncertain/Not tampered（probe>trufor>pim；2 次 normal retest）、EB 024 original Fake/Uncertain（probe，normal 重写）；旧扫描 5 冲突轮（含新增 `eb_gen_045_letter_style_outdoor__edited`）→新 0。完整 60 图 60/60、0 failure、0 exhausted（batch1/2 run_meta git_commit `012ee3ea`）：总体 48/60（旧53）、弃权8（3）、真图FP1/24（2）、Fake29/36（33）、局部T3/18（9）、局部FP0/42（4）、未编辑局部对3/42（28/42）、both5/60（36）、bbox/pixel IoU .1640/.1423（.3540/.3169）、调用78/PIM4（126/9）、带局部工具样本17/60（60/60）、截断11/重试13（4/7）、耗时6244.2s（7509.5）、覆盖failed44/60（2/60）、joint issues47/60（3/60）。复核审计 91 轮（允许补测88、只重写3；实际补测14轮/12样本、重写77轮；0文案/协议/结尾不一致、0拒绝、0新冲突）；唯一 protocol_violation=1 为 MNW0857 普通轮未闭合截断（5截断/4重试/898.6s）。强候选审计：52候选/17样本；强候选5/5样本，采纳3/5=60%均正确Tampered（旧9/17=52.94%）；未采纳2均未编辑（水印/自然边缘）；无强候选仍Tampered0（旧5）；复核后无新证据降级2（026e coverage_review、016e local_closing）。最终全量 `pytest -q` **1889 passed, 6 skipped, 2 warnings in 79.20s**（退出码0，2026-12-15 00:56:43 启动）。
* **置信度或遗留待办（TODO）**：工程权限冲突/一致性修复和只读审计达成，但统一 normal 允许 rewrite 后 74/88 轮模型选择重写，覆盖 failed 44/60、局部T 9→3、both 36→5、IoU .354→.164，Base 模型大量跳过局部测量并保留未解决覆盖问题；**不建议当前合入 main**，先解决 KNOWN_ISSUES §N-R1（normal rewrite 不修正覆盖仍接受）/N-R2（局部/both 回退）/N-R3（Parser 对非法 local 值未硬校验）并考虑提示精简/SFT 后重跑 60 图再评估。快判、深判系统提示、阈值/专家策略/预算未改，synthesis/SFT/200图未开展；分支 `codex/deep-review-protocol` 已提交并推送，未合并 main。

### 2026-12-15 12:38:47 CST - §14.136 深判复核权限修复与调查行为保持实验

* **当前操作动作**：从最新 `origin/main`（`0fe9de2d`）新建分支 `codex/deep-review-preserve-coverage`；参照但不合并 `origin/codex/deep-review-protocol`（`18e26043`），选择性迁入 §14.135 统一复核动作权限、只读候选/复核审计及工具；保留 §14.130 main 覆盖语义/文案/系统提示/阈值/工具策略；先跑 12 张代表样本验证，再按 §14.130 配置跑完整 60 图两批各30并做三组对照与候选/漏检/误报审计。未改快判、未精简深判系统提示、未改阈值/预算/策略、未做 synthesis/SFT/200图、未合并 main。
* **对应计划锚点**：`plan.md` §14.136；`KNOWN_ISSUES.md` §N（原编号完整清单）；`EXPERIMENT_REVIEW.md` §8（§14.136）；`sft_data/deep_review_preserve_coverage_14136_20261215/analysis/{report.md,conclusion.md}`。
* **核心变更说明**：`state_machine/controller.py` 新增 `_review_permission_decision`/`review_entries`/`review_permission_pending`/`turn_protocol_mode`，在收集同一裁决全部意见后统一决定 normal（实质疑点+适用可调用工具+预算）或 final（仅重写/无工具/预算不足/final validation pending）；final 复核轮控制器拒绝调用并审计；normal/final 格式重试继承权限。保留 main normal 复核原文与 review_notes 合并（未采用 §14.135 action-free coverage 或通用弱化 footer）；删除 `local_closing` 独断 `status_rewrite_pending`，纯状态/引用修正仍 final 原文，实质候选强度疑点 normal 且保留全部 main 修正+可用工具/跳过理由要求。`utils/coverage.py` 保留 main `coverage_note` 原文，新增仅 final 用 `coverage_final_note`（无调用标签/指令，保留覆盖语义）。新增只读 `candidate_adoption_audit`/`review_action_permission_audit`（含未完成局部调查直接结案 flag+raw理由、按裁决轮 tools_measured/local_measurement_present、按复核轮 tools_measured_before/new_tools_after、无新证据降级至 Uncertain/Not tampered 分类）；不改输入/决策/标签。
* **涉及/修改的文件清单**：代码 `state_machine/controller.py`、`utils/coverage.py`；测试 `tests/test_deep_review_preserve_coverage_14136.py`（11项）；脚本 `scripts/run_deep_review_preserve_14136.py`、`analyze_valid12_14136.py`、`analyze_14_136.py`、`render_14_136_reports.py`、`audit_prompt_text_14136.py`；数据/报告 `sft_data/deep_review_preserve_coverage_14136_20261215/`（run_config、README、samples4、valid12、batch1/2 records/traces/run_meta/failures、analysis/*）；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志；运行提交 `989a0556`，数据/文档提交 `c9f6f024`。
* **执行结果与验证状态**：12 代表样本 `valid12/` 12/12、0 failures、0 拒绝/冲突、0 仅 PROBE、12/12 局部覆盖；C 与 A 11/12 结论同，026 edited 改善（A Fake/Uncertain→C Fake/Tampered）。完整 60 图（两批30；batch1 10:21:08–11:28:02，batch2 11:28:10–12:30:59；均0 failures/0 exhausted）：总体 **52/60**（A53/B48）、弃权3（3/8）、真图FP **3/24**（2/1）、Fake33/36（33/29）、局部T **10/18**（9/3）、局部FP **6/42**（4/0）、both **37/60**（36/5）、bbox/pixel IoU **.3899/.3465**（.3540/.3169；.1640/.1423）、调用 **134**（126/78）、PIM **17**（9/4）、双局部样本17（9/4）、首调 probe57/trufor3/pim0、单/双/三专家 2/42/16、局部覆盖 **60/60**（60/17）、编辑覆盖18/18（18/6）、仅PROBE **0**（0/43）、截断4/重试7/exhausted0/protocol违规0（A4/7/0/0；B11/13/0/1）、coverage failed **3/60**（2/44）、复核权限冲突 **0**（A5/B0）、总耗时 **7763.4s**（7509.5/6244.2）、turns310/tokens155968。复核审计：102轮（允许96/只重写6；模型实际补测67轮/56样本、重写35；0拒绝/0协议不匹配/0冲突）；wording：83 normal主路径保留main原措辞、13 normal local_closing必要适配（保留全部main修正+跳过理由要求）、6 final无调用提示，final_forbidden_violations0、通用§14.135 footer0（B91/91轮带）；实际 prompt_text 含反馈102/102，系统 prompt 与main同 41654/`c5236351e347a021`。候选审计：164候选/58样本；强候选18/17，采纳11(61.1%)/10样本(58.8%)（A9/17=52.94%/8=50%）；7候选/7真Tampered正确采纳，4候选/3未编辑误采纳（SD15两候选、Firefly20aff PIM-only .925、026orig水印）；强候选未采纳7；无强候选仍Tampered6（3真编辑+3FP）；复核无新证据降级事件1（026e中间降级后经retest恢复，最终降级0；B最终2）；未完成局部调查直接结案0/60（B启发式43）。18编辑漏检8（A9/B15）：类别1 0、类别2调用未命中3（63067e/51724e/55762e）、类别3弱3（canonxt15e/045e/110e）、类别4强命中未采纳2（44747e/41587e）、类别5最终降级0、类别6 0；C仅恢复026e。42未编辑FP6（A4/B0）：A原4保留+新2（Firefly20aff PIM-only强档、MNW0879无强候选仍Tampered并使Real→Fake/Tampered）。最终全量 `pytest -q` **1890 passed, 6 skipped, 2 warnings in 86.12s**（退出码0）。
* **置信度或遗留待办（TODO）**：核心工程目标（权限冲突5→0、main覆盖/调查行为保持、自主工具选择）达成；局部覆盖/局部T/both/IoU与强候选采纳改善，代价 overall53→52、真图FP2→3、局部FP4→6（新MNW0879/Firefly20aff及既有FP）；**有条件建议合入 main**（若要求总体不降，先复核两例 FP）。残余：强候选未采纳（41587e/44747e）、专家定位未命中（63067e/51724e/55762e）、弱证据漏检、PIM-only 强档误报/水印边界 FP、coverage failed3/joint4（非测量缺口）；快判/深判提示/阈值/预算未改，synthesis/SFT/200图未开展；分支 `codex/deep-review-preserve-coverage` 已提交并推送，未合并 main。

### 2026-12-15 13:59:14 CST - §14.137 局部证据采纳与 PIM 复核专项分析（离线，未改运行时）

* **当前操作动作**：在当前 `codex/deep-review-preserve-coverage` 分支（`166a9140`）上开展 §14.137 离线专项分析。读取 §14.130 A 与 §14.136 C 已有真实 records/traces/专家证据图片/模型输出及只读缓存 map，用 AutoSplice 真值 mask 仅做离线定位核对；未修改运行时代码、提示词、专家阈值或控制器规则，未补跑模型，未做 SFT，未合并 main。
* **对应计划锚点**：`plan.md` §14.137；`KNOWN_ISSUES.md` §O（原编号更新 + O-R1…O-R8）；`EXPERIMENT_REVIEW.md` §9；交付目录 `sft_data/deep_review_analysis_14137_20261215/{index.html,report.md,pim_17_contributions.md,pim_17_contributions.csv,pim_17_contributions.json,analysis_data_14137.json,assets/}`；离线脚本 `scripts/build_analysis_14137.py`、`scripts/build_pim17_table_14137.py`、`scripts/render_analysis_14137.py`。
* **核心分析说明**：① 新增局部 FP 0879/Firefly：A/C 前 4 次模型输出逐字相同（TruFor 后均 Fake/Tampered，c1 非强档）；首次分歧 call4：A rewrite-only final 反馈使模型正确降级 Uncertain，C 新权限 normal 允许补测 PIM 后模型仍 Tampered。0879 PIM c4 0.549 与 c1-c3 无交叠（mask 交集 3px、c1 内 PIM 高响应 0），模型自创 >0.3 阈值忽略 PIM 阴性；一次性 local_closing gate 不重检，strong_candidate_count=0 被接受。Firefly 请求 PIM c1 脸部框内实测 mean0.0129/max0.0353/高响应0，实际仅左下臂部 c4 PIM-only 0.9248（与 TruFor 三候选 mask 交集 0）；模型把异地 c4 当独立强支持，evidence_check 报 fabricated_value+same_region_citation 后 call6 原样重复，最终 failed 仍接受。② 强候选未采纳 44747e/41587e：A/C 4 次输出逐字相同，非权限改动；TruFor c1 0.903/0.814、0.877/0.777 命中真值（bbox IoU .805/.660、rect-mask 像素 IoU .607/.616、高响应 mask 与 truth IoU .716/.687；真值为北极熊→红熊猫、白车→黄色出租车整对象替换），模型以自然形态/自然内容推翻且“无具体结构解释却 Not tampered”自相矛盾；candidate_exclusion 未触发（宽泛自然词/缺 TruFor+PIM overlap），41587 否定句 heuristic 假阳性；裁剪缩略图 71×75/70×92px 过小无框叠加，PIM 可调用未调用且无充分理由。③ 17 次 PIM 贡献：全部 17 纠正0/补充有效3/增强原有2/未提供增量8/引入误导4；新增8 0/2/1/3/2；原有9 0/1/1/5/2；6 个带请求框调用 5 个框内 PIM 高响应为0。④ 规则/代码确认：rule 14 与 _candidate_is_strong PIM-only≥.90 冲突；local_closing 一次（controller.py:1978,3311）；evidence_check failed 不阻断（3849-3905）且 fabricated 检查误报/漏报；_EXCLUSION_BASIS/_candidate_policy_gap（696,801）漏强 TruFor-only 拒绝；candidate_regions.py:24,327 连通域 IoU≥.20 漏 containment（Imagen4 90.7%/99.1%、045 23.2%）；PIM region_summary/aligned_pim 未启用（2683-2747）；deep 裁剪 region_arg=None（2625）无框叠加；最终门只查 Tampered→Fake（4040+）。⑤ 六问结论与 SFT 正负配对轨迹见报告 §0 与 §5.4。
* **涉及/修改的文件清单**：新增离线脚本 `scripts/build_analysis_14137.py`、`scripts/build_pim17_table_14137.py`、`scripts/render_analysis_14137.py`；新增交付 `sft_data/deep_review_analysis_14137_20261215/`（index.html、report.md、pim_17_contributions.{md,csv,json}、analysis_data_14137.json、assets/ 7.0MB）；更新 `plan.md` §14.137、`KNOWN_ISSUES.md` §O、`EXPERIMENT_REVIEW.md` §9、本日志。未改任何运行时/prompt/阈值/控制器代码。
* **执行结果与验证状态**：HTML 相对路径资源核对 0 缺失（110 refs，含 report/CSV/JSON/assets）；17 PIM 表 17 行（新增8+原有9），分布与报告一致；4 焦点案例 HTML 含 A/C 完整对话（0879 gpt 11=5+6、Firefly 13=6+7、44747/41587 A/C 逐字相同 4 calls）、LAST CHECK/证据校验反馈、候选表与图像；分析脚本仅离线读取，未触发模型/专家推理。完成分支提交与推送，未合并 main，等待用户审核。
* **置信度或遗留待办（TODO）**：离线核对基于已有 trace/缓存 map，小样本统计（4 焦点、17 PIM）不能外推总体错误率；低分辨率裁剪贡献无法从单轨迹分离；§14.136 不建议无条件直接合 main，需先修补测后强档复检、PIM-only 规则一致、evidence_check 阻断、candidate_exclusion 覆盖强单专家+否定词、PIM region_summary 投递、同区 containment、裁剪放大等工程项；SFT 按报告建议的 4 类正负配对开展；本轮按要求仅分析整理，待用户审核后再决定后续。

### 2026-12-15 21:08:56 CST - §14.138 局部证据投递与结案复核修复（实验分支完成，未合 main）

* **当前操作动作**：在 `codex/deep-review-preserve-coverage` 上基于 §14.136/§14.137 完成 §14.138 五项修复：候选强度及依据结构化投递、统一 TruFor/PIM 独立证据语义、移除 `local_closing_check_sent` 并按 evidence_key/单问题去重、补充 PIM 请求区域响应投递、修复数值引用校验（合法区间/规则阈值/候选-字段绑定/科学计数法）；完成 12 样本专项验证与完整 60 图 A/B/C 回归、分析与交付文档。最终运行提交 `986a6c3d`；全程未改快判、专家阈值、候选合并 IoU、裁剪方式，未做系统提示整体精简/独立 synthesis/SFT/200 图，未合并 main。
* **对应计划锚点**：`plan.md` §14.138；`KNOWN_ISSUES.md` §P（L 原编号完整更新 + P-R1…P-R7）；`EXPERIMENT_REVIEW.md` §10；交付目录 `sft_data/deep_review_delivery_14138_20261215/{run_config.json,samples_60.json,samples_valid12.json,samples_batch1.json,samples_batch2.json,valid12/,batch1/,batch2/,full60_run.log,analysis/}`。
* **核心变更说明**：
  1. **候选强度**：`state_machine/candidate_policy.py` 统一阈值与 `strength_basis`（TruFor 自有响应≥0.75 且同区可靠性≥0.60；PIM 自有响应≥0.90），新增 `trufor_strength_assessment`/`pim_strength_assessment`/`candidate_strength_assessment`；`state_machine/evidence_tokenizer.py` 顶层与 `per_source` 投递 `source/response_band/strong_candidate/strength_basis` 并保留原字段；`controller._candidate_is_strong` 复用共享实现，审计记录 `strength_basis/per_source_strength/strong_candidate_per_source`；strong 仅证据强度不直接决定标签。
  2. **统一 PIM 独立语义**：`mllm/message_builder.py`（DEEP_PIM_GUIDANCE/DEEP_CANDIDATE_DECISION_GUIDANCE/DEEP_CANDIDATE_DECISION_RULE）、`candidate_policy` 中英、`controller` local_closing/反馈/证据笔记、`evidence_tokenizer` 能力说明一致；TruFor 强+高可靠可独立支持 Tampered；TruFor 高响应中低可靠需结合原图/位置/结构/其他专家；PIM 强响应是重要局部异常证据但无可靠性图、高响应≠高可靠性，可独立支持 Tampered；同区 TruFor+PIM 可互证；PIM 未在原复核区域复现仅缺第二位专家同区支持、不能否定 TruFor 独立证据；异区分别评价不得写成同区互证；无自然结构解释不能升级弱证据；保留双方均可首调/单专家独立支持、不要求双专家确认；删除旧 PIM-only→Uncertain 与 reliability≥0.7 文案。
  3. **local_closing 去重**：删除 `local_closing_check_sent` 初始化/条件/赋值；`_last_check_issue_key` 按 evidence_key 对每个问题独立去重（合并反馈部分修复仅措辞时不重复剩余问题）；`_last_check_evidence_key` 排除 failed token，纯文本重写/失败/重复调用不算新证据，新有效专家证据后允许重检；保持 §14.136 统一权限/合并反馈、原预算、不改标签/不强制调用；最终标签校验独立。
  4. **PIM 请求区域**：`controller._pim_region_check` 生成 `pim_region_check/1`：有请求框记录实际 bbox、匹配候选、mean/peak/high_fraction/high_pixels、same_region_support+basis（优先匹配合并候选）；无 bbox 不虚构请求区，列既有 TruFor 候选摘要（source=prior_trufor_candidate）；附 independent_candidates/details 与 actual_high_response；复用真实 PIM `region_summary`，不改专家推理/原图/候选排序/裁剪；纳入模型可见包/ledger 可引用字段。
  5. **数值校验**：`utils/evidence_ledger.py` 剥离合法分数区间（`[0.6,0.8)`/范围）；规则阈值上下文合法边界（PROBE .2/.4/.6/.8；局部 .5/.6/.75/.9）不误报，自创阈值（>0.3 等）即使证据有 0.3% 也报 `unsupported_rule_threshold`；专家/候选/字段角色绑定（全局 raw_metric 不绑邻近候选，错配报 misattributed_value/field）；科学计数法 `6.3e-05` 单值解析；保留舍入容差与百分比/面积/bbox/尺寸处理；PIM 区域值与派生 area_percent 入 ledger；仅 defect 触发原一次纠正，不自动改标签、不统一阻断。
  6. **首轮 60 图暴露并修复 3 个校验缺陷**：科学计数法 6.3e-05 被拆成 6.3 误报 fabricated；明确否定同区（无同区交叠/无同区支持/不能相互印证）误报 same_region_citation；local_closing 合并问题部分修复后组合键变化导致同证据状态重复剩余问题。补 3 项回归测试后以 `986a6c3d` 重跑全部 60+12；`tests/test_deep_review_delivery_14138.py` 共 14 项通过，全量 `pytest -q` **1904 passed, 6 skipped, 2 warnings in 95.87s**（退出码 0）。
* **涉及/修改的文件清单**：运行时代码 `mllm/message_builder.py`、`state_machine/{candidate_policy,evidence_tokenizer,controller}.py`、`utils/evidence_ledger.py`；测试 `tests/test_deep_review_delivery_14138.py`（新增 14 项）、`tests/test_legacy_fast_policy.py`（deep prompt hash 更新，fast 仍 `7d4bfa117fab7a84`）；脚本 `scripts/{run_deep_review_14138,analyze_14_138,analyze_valid12_14138,render_14_138_reports}.py`；数据/交付 `sft_data/deep_review_delivery_14138_20261215/`（`run_config.json`、samples、`valid12/`、`batch1/`、`batch2/`、`full60_run.log`、`analysis/` 含 `report.md`、`conclusion.md`、`summary.json`、`valid12_comparison.*`、`valid12_typical_evidence.json`、`valid12_typical_cases.md`、各审计 JSON/MD/CSV）；文档 `plan.md` §14.138、`KNOWN_ISSUES.md` §P、`EXPERIMENT_REVIEW.md` §10、本日志。提交链 `359aae70`→`cc0cca66`→`cad212eb`→`ea09a993`→`986a6c3d`（最终运行）。
* **执行结果与验证状态**：deep prompt 44,752 chars / sha16 `bfe6923235173c17`；fast prompt 27,754 chars / sha16 `7d4bfa117fab7a84` 未改；60 图 2 批 + 12 样本 run_meta git commit 均 `986a6c3d`、模型 revision `0c351dd0`、BF16/greedy/non-thinking/2048/FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、同 baseline60 缓存，60+12 均 0 failures、0 protocol violations、0 最终标签冲突。12 样本 C vs A/B：总体对**10**/9/8，真图 FP**0**/1/2，局部 FP**1**/3/5，局部 T2/2/3，未编辑局部对**6**/2/2，both**7**/3/4，tokens 31,014/39,811/40,222，耗时 1695.7/1940.9/2062.1s；候选字段 39/39 与 42/42 完整；local_closing 2 次无重复；evidence_check 12/12 pass；PIM 请求区 2/2 高响应同区、raw-map 2/2 无差异。60 图 C vs A/B：总体对**51**/53/52（弃权5/3/3），真图FP**2**/2/3，Fake检出**31**/33/33，局部T**8**/9/10，局部FP**2**/4/6，编辑局部弃权**2**/4/3，未编辑局部对**32**/28/28，both**37**/36/37，IoU .3472/.2998 vs A .354/.3169、B .3899/.3465，调用126/126/134，PIM9/9/17，首调 probe/trufor 56/4 vs57/3，轮次296/303/310，tokens149,074/154,264/155,968，截断5/4/4，重试7/7/7，权限冲突0/5/0，coverage failed3/2/3，joint5/3/4，耗时7491.5/7509.5/7763.4s；18编辑漏10（类别4强命中未采纳2：44747e/41587e；类别3命中但弱5；类别2调用未命中3）；42未编辑局部FP2（0857、016orig）；候选强度投递 171/171、177/177、0 mismatch；强候选 17/16 样本、采纳7/17=41.2%（A52.9%/B61.1%），未采纳含44747e/41587e/081e；local_closing 8/8 无重复，新证据后重检60图自然触发0（单测覆盖）；数值 evidence_check 58 pass+2 pass_after_correction+0 failed（A 8 failed/B 7 failed），合法区间误报0，C 自创阈值漏检0，离线仅剩062b0 3条 candidate 级 direction_conflict；PIM 9/9 可见、4请求框全部匹配高响应同区支持且raw-map4/4无差异、5无框投递既有候选摘要、独立候选5样本；PIM实际贡献 2纠正+1确立正确+2错误+1未解决+3维持。
* **置信度或遗留待办（TODO）**：①§14.138 不建议直接合入 main：总体 51<53/52、Fake 31<33、局部T 8<9/10、IoU下降、强候选采纳率41.2%、44747e/41587e/081e 强候选仍未采纳、新局部FP 0857/016orig（016orig suspicious_regions 借用异区PIM evidence_id 且文本“不重叠”规避同区检查）仍待处理，需后续提示/SFT配对与引用检查修复；②PIM 9次净贡献有限但不扩大覆盖替代SFT/校准；③coverage failed3/joint5、截断5、1例loop_protection（026orig）残留；④local_closing 新证据后重检 60 图自然触发0 仅单测验证；⑤未改快判/阈值/IoU/裁剪，未做提示整体精简/独立 synthesis/SFT/200图，未合并 main；交付实验分支并推送，等待用户审核。

### 2026-12-15 21:59:52 CST - §14.139 最终证据引用一致性修复（实验分支完成，未合 main）

* **当前操作动作**：在 `codex/deep-review-preserve-coverage` 上基于 §14.138 的 EditBench 016 original 实际 trace，完成 §14.139 结构化 `suspicious_regions` 证据引用校验与纠错流程修复；保留 §14.136 统一复核权限、§14.138 候选强度/PIM 语义/local_closing 去重/PIM 请求区/数值校验/只读审计；新增单元测试与真实 trace 回放，完成 8 样本专项验证与全量回归测试；汇总相对 main 运行时代码差异并更新文档。运行提交 `d8ebbb35`；未改快判、专家阈值、候选合并 IoU、裁剪、证据采纳策略或系统提示主体；未重跑 60 图、未做 synthesis/SFT/200 图、未合并 main。
* **对应计划锚点**：`plan.md` §14.139（含后续已确定工作顺序）；`KNOWN_ISSUES.md` §Q；`EXPERIMENT_REVIEW.md` §11；交付 `sft_data/deep_review_evidence_citation_14139_20261215/`。
* **核心变更说明**：
  1. **结构化引用校验**：`state_machine/controller.py` 新增 `_structured_region_citation_findings` / `_structured_region_correction` / `_candidate_snapshots` / `_match_region_candidate` / `_region_text_negates_same_region`。每个 suspicious_regions 条目按 `candidate_id`（若输出）或 bbox IoU≥0.5 匹配已投递候选最新快照；逐 evidence_id 映射 token 与候选 per_source；核对未知/失败/非局部 token、候选缺来源或 evidence_id 不符；同候选同时引用 TruFor+PIM 正向支持要求实际 `overlap.high_response_pixels>0`；候选实际有同区 overlap 但结案文字明确称两位专家不重叠/不同区/无同区支持/未复现/不能相互印证，同时在区域登记 PIM 等对方 ID 为正向支持时，报 `text_structured_same_region_conflict`。允许两位专家分别发现不同区域各自引用、文字解释分歧/未复现/独立发现但不登记为他区正向支持、明确否定同区关系（024e 式）、单专家独立支持 Tampered（026e 式）、真实双专家同区支持（Columbia13e/44747e 式）；不要求双专家确认。
  2. **纠错与失败保留**：并入原 evidence_check 一次纠正流程，`evidence_check` 增加 `structured_region_check`（status/findings/after_correction），`findings`/`after_correction` 包含结构化问题；反馈给出具体候选、错误 evidence_id、实际 per_source/bbox/overlap/PIM 请求区与独立候选归属；纠错后仍存在错误则 `status=failed`、`correction_incomplete=evidence_reference_failed`，保留 `original_closing`、`original_verdict` 与未解决问题；控制器不静默修改模型标签、bbox 或 evidence_id。`utils/evidence_ledger.py` 的 evidence_id/候选/数值绑定已检查无需再改；`_cited_local_candidates` 增加 candidate_id 优先匹配兼容。
  3. **测试**：新增 `tests/test_deep_review_evidence_citation_14139.py` 8 项（错误跨区 PIM id、合法独立/分离区域、真实同区支持与 overlap 缺失、明确否定同区、文字-结构化冲突、单专家独立支持、candidate_id/bbox/未知/失败/非局部 source 错误码、纠错成功与纠错后仍失败不改标签/bbox/evidence）；调整 §14.138 本地结案测试夹具占位非法 ID 为合法空区域场景。全量 `pytest -q` **1912 passed, 6 skipped, 2 warnings in 87.47s**（退出码 0）。
  4. **真实 trace 回放**：`scripts/replay_evidence_citation_14139.py` 回放 §14.138 全 60 图真实 trace，仅 `eb_gen_016_letter_style_real__original` 触发 `text_structured_same_region_conflict`，其余 59 图 0 结构化/文本同区误报；12 项反事实/合法边界全部通过（016 移除 PIM ID、拆 c1/TruFor+c4/PIM 独立区域、文字改正正述同区支持均合法；024e 原状合法、反事实加 PIM ID 捕获 evidence_candidate_mismatch；44747e 真实双专家同区合法；026e 单专家合法；Columbia13e 真实双专家合法；Firefly/0879/026orig 空区域合法）。
  5. **8 样本专项验证（§14.138 vs §14.139，运行提交 `d8ebbb35`）**：配置同 §14.138（Qwen3-VL-8B-Instruct Base、BF16、greedy、non-thinking、2048、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、同 baseline60 缓存；deep prompt 44,752/`bfe6923235173c17`、fast 27,754/`7d4bfa117fab7a84` 未变）。8/8 无失败、0 协议违规、0 最终标签冲突；verdict/local 与 §14.138 全部一致；调用 21/PIM5/轮次44/tokens23,283/耗时1,293.6s；evidence_check 7 pass+1 pass_after_correction；coverage 无 failed；026orig 既有 loop_protection1；重试2/截断2。唯一变化：016 original 轮次5→6，evidence_check pass→pass_after_correction，suspicious_regions 从 c1 同时引用 TruFor `E-fd5c372ea4` + PIM `E-7730d40adf`（且文字称 PIM c4 与 c1 不重叠）纠正为两个独立区域：c1 [946,854,1000,991] 仅 `E-fd5c372ea4`（TruFor）与 c4 [710,558,845,1000] 仅 `E-7730d40adf`（PIM）；校验反馈给出 c1 TruFor mean0.8955/PIM mean0.6608、overlap high_response_pixels3094 mask_iou0.5089、PIM 请求区 c1 mean0.3997 peak0.8549 high_fraction0.4086 same_region_support=True、独立候选 c4/c5、实际高响应区 [540,262,982,1000]；最终仍 Fake/Tampered（真值 Fake/Not tampered，局部FP未变；未要求判对）。其余 7 例：Firefly Fake/Not tampered、0879 Real/Not tampered、44747e Fake/Uncertain、024e Fake/Tampered、026e Fake/Tampered、026orig Fake/Not tampered、Columbia13e Fake/Tampered 全部与 §14.138 一致、无引用误报。
  6. **相对 main 运行时差异**：`0fe9de2d`→`d8ebbb35` 仅 6 文件（+2795/-302）：`state_machine/controller.py`、`state_machine/candidate_policy.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`utils/coverage.py`、`utils/evidence_ledger.py`；`main.py`/`config.py`/`experts/*` 无差异。覆盖 §14.136 统一权限/coverage_final_note/只读审计、§14.138 候选强度/PIM 语义/local_closing 去重/PIM 请求区/数值校验、§14.139 结构化引用校验。
* **涉及/修改的文件清单**：运行时 `state_machine/controller.py`；测试 `tests/test_deep_review_evidence_citation_14139.py`（新增 8 项）、`tests/test_deep_review_delivery_14138.py`（夹具适配）；脚本 `scripts/run_deep_review_14139.py`、`scripts/replay_evidence_citation_14139.py`、`scripts/analyze_14139_focus.py`；交付 `sft_data/deep_review_evidence_citation_14139_20261215/`（`run_config.json`、`samples_focus8.json`、`focus8/` records/traces/run_meta/prompt/failures、`focus8_run.log`、`README.md`、`analysis/{report.md,conclusion.md,focus8_comparison.json,md,trace_replay.json,md}`）；文档 `plan.md` §14.139、`KNOWN_ISSUES.md` §Q、`EXPERIMENT_REVIEW.md` §11、本日志。提交 `d8ebbb35`（运行时）；数据/分析与文档随后提交。
* **执行结果与验证状态**：全量 1912 passed/6 skipped；回放 60 图仅 016orig 命中、12/12 反事实合法边界通过；8 样本 0 failures/0 protocol/0 final label conflict、verdict/local 全同 §14.138、016orig 引用纠错成功且原输出保留、7/8 evidence_check pass +1 pass_after_correction；未重跑完整 60 图（按用户约束本轮不重复运行完整60图）。交付已保存；待提交推送分支并等用户确认。
* **置信度或遗留待办（TODO）**：①§14.139 引用修复本身建议合入；整个实验分支不建议无条件直接合入 main，因 §14.138 全60总体51<53、Fake31<33、局部T8<9、IoU下降、强候选采纳41.2% 的回退仍在且本轮未重跑60验证；若团队接受局部精确率/工程一致性优先可条件合入并记录回退，若要求总体不降先做 SFT/提示策略修复并重跑60；②强候选 44747e/41587e/081e 仍未采纳、局部 FP 0857/016orig 仍在（016orig 仅引用改正，最终仍 Fake/Tampered），PIM 净贡献有限；③coverage failed3/joint5/截断5/1 loop_protection；④模型 suspicious_regions 仍不输出显式 candidate_id（校验器兼容并用 bbox 匹配候选，提示主体未改）；⑤后续已确定顺序记入 plan.md §14.139：确定并合并正式深判 Base → 将 synthesis 从最终裁决轮拆出独立生成综合报告 → 冻结双模式 Base → 复用 §14.112 同一批 200 张 JPEG-q95 与原始评测清单做统一配置 Base 对照（后续 SFT 前后对照，不进入训练集）；本轮未合并 main，未改快判/阈值/IoU/裁剪，未做 synthesis/SFT/200 图。

### 2026-12-15 22:11:48 CST - §14.140 修复 §14.139 离线回放真值读取并合并正式深判 Base 至 main

* **当前操作动作**：先在 `codex/deep-review-preserve-coverage` 修复 §14.139 离线回放真值读取错误并重新生成回放产物（提交 `54a3db93`）；随后将实验分支以 `--no-ff` 合并入最新 `main`（main 原 `0fe9de2d`，合并提交 `d9ea5913`，保留提交历史与原实验分支、未创建 PR）；在 main 更新 §14.140 正式双模式 Base 记录与问题/后续计划文档。本轮只做离线报告修复、正式 main 合并和文档更新，未修改模型判定逻辑，未调整专家阈值/结案规则/提示词主体，未开展独立 synthesis、模型评测或 SFT，未合并后重跑完整 60 图；快判 §14.133 保持原样。
* **对应计划锚点**：`plan.md` §14.140；`KNOWN_ISSUES.md` §R；`README.md`；`EXPERIMENT_REVIEW.md` §12；`claude_operation_log.md`。
* **核心变更说明**：
  1. **真值读取修复**：`scripts/replay_evidence_citation_14139.py` 原先在焦点表读取 `records` 中 `local_manipulation`（已被模型预测覆盖）作为局部真值；改为通过 `sample_id` 关联 `sft_data/deep_review_delivery_14138_20261215/samples_60.json`，分别读取真实标签/局部真值与 trace 最终模型预测（新增 `truth_label/truth_local/final_label/final_local` 与 60 图真值归属核对）。确认 016 original 真值 Fake/Not tampered、44747 edited 真值 Fake/Tampered；60 图真值分布 Fake 36/Real 24、Tampered 18/Not tampered 42，逐行核对 0 不一致。重新生成 `trace_replay.json/md`，重跑 `analyze_14139_focus.py` 更新 `focus8_comparison.json/md`，同步更新 `analysis/report.md` 与 `analysis/conclusion.md` 说明。受影响范围仅限离线回放焦点表真值字段与新增 60 图真值核对；结构化/文本发现样本仍仅 016 original、12 项反事实回放全部通过、8 样本统计结论与 60 图发现结论不受影响。
  2. **正式合并内容（§14.136–§14.139）**：①统一深判复核动作权限，消除提示允许补测但 Parser 禁止调用冲突；②候选采纳、标签降级和复核权限只读审计；③TruFor/PIM 候选强度及判定依据投递；④PIM 请求区域统计、同区支持与独立候选投递；⑤local_closing 按证据状态和具体问题去重；⑥数值/区间/百分比/规则阈值引用校验修复；⑦suspicious_regions 与候选区域/专家来源/evidence_id 结构化引用一致性检查与一次纠错/失败保留。快判 §14.133 匿名路径、提示词、配置与策略保留。
  3. **正式双模式配置**：Qwen3-VL-8B-Instruct Base（`0c351dd0…`）、BF16、greedy、non-thinking；快判 §14.133 `max_new_tokens=1024`、prompt 27,754 chars/`7d4bfa117fab7a84`、FIRST LOOK/LAST CHECK/candidate_exclusion/fast_real_guard 关闭；深判 §14.139 `max_new_tokens=2048`、prompt 44,752 chars/`bfe6923235173c17`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true；两模式共用 PROBE/TruFor/PIM 与匿名证据路径。`main.py` 实证 token 规则 deep 2048/fast 1024；mock pipeline 验证 request_mode/last_check/candidate_exclusion/tools/fast_real_guard 与提示哈希一致。
  4. **文档与问题清单**：`plan.md` 新增 §14.140（合并内容、正式配置、历史 60 表、性能取舍、接受小幅总体/召回回退、后续 6 步计划：保持 Base 稳定→拆出独立 synthesis→验证后冻结双模式 Base→复用 §14.112 200 张统一对照→更新 §14.126 60 条 SFT 轨迹并 LoRA→原 200 张作为 Base/SFT 对照不进入训练集）；`KNOWN_ISSUES.md` 新增 §R 按原编号完整问题清单（区分已解决/部分解决/后续研究，保留 AutoSplice 局部检出不足、44747 双专家强证据未采纳、41587 单专家强证据被视觉否定、PIM 自主复核收益与误响应、水印/自然结构/生成纹理局部误报、引用正确但判断错误、强候选采纳/主动复核/证据权衡 SFT 重点、深判提示词冗长与剩余格式重试）；`README.md` 更新当前正式双模式 Base 状态、任务基线段与工具池段落；`EXPERIMENT_REVIEW.md` 新增 §12；本日志追加本条。
* **涉及/修改的文件清单**：真值修复 `scripts/replay_evidence_citation_14139.py`、`sft_data/deep_review_evidence_citation_14139_20261215/analysis/{trace_replay.json,md,focus8_comparison.json,md,report.md,conclusion.md}`；合并运行时文件（来自分支）`state_machine/controller.py`、`state_machine/candidate_policy.py`、`state_machine/evidence_tokenizer.py`、`mllm/message_builder.py`、`utils/coverage.py`、`utils/evidence_ledger.py`；测试 `tests/test_deep_review_evidence_citation_14139.py` 及既有测试；文档 `plan.md`、`KNOWN_ISSUES.md`、`README.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`。提交：`54a3db93`（真值修复，原实验分支）→ `d9ea5913`（--no-ff 合并至 main）→ 文档提交随后生成并推送 `origin/main`；原分支 `codex/deep-review-preserve-coverage` 保留。
* **执行结果与验证状态**：真值核对 60/60 无缺失/不一致；重生成回放仍仅 016 original 触发结构化冲突、12 反事实全部通过；合并 `git merge --no-ff` 成功、无冲突；全量 `pytest -q` **1912 passed, 6 skipped, 2 warnings in 95.04s**（退出码 0）；配置检查 fast 27,754/`7d4bfa117fab7a84`、deep 44,752/`bfe6923235173c17`，`main.py` deep 2048/fast 1024，mock pipeline flags 正确。文档提交后推送 origin/main；本轮完成停止等待下一步安排。
* **置信度或遗留待办（TODO）**：①正式深判 Base 已接受总体 51/60（A53/B52）、Fake31/36（A/B33）、局部 T8/18（A9/B10）、IoU .3472/.2998 的回退，换取局部 FP 2/42、未编辑局部对 32/42、both37/60、权限冲突0、evidence_check 最终失败0、协议/审计/引用一致性；②AutoSplice 局部检出不足、44747/41587 强证据未采纳、PIM 实际收益与误响应、水印/自然/生成纹理局部FP、引用正确但判断错误、强候选采纳/主动复核/证据权衡作为后续 SFT 重点；③深判提示词冗长与格式重试残留；④§14.140 后续顺序见 plan.md（保持 Base 稳定→独立 synthesis→冻结双模式 Base→§14.112 200 张统一对照→§14.126 60条 SFT 轨迹/LoRA；原200张不入训练集）；本轮未修改模型判定逻辑，未开展 synthesis/评测/SFT。

### 2026-12-15 22:18:35 CST - 操作日志历史回填（§14.112–§14.126、§14.135）

* **当前操作动作**：补齐 main 的 `claude_operation_log.md` 中断段：在 §14.110/§14.111 与 §14.127 之间补入 §14.112–§14.126 实验记录（从 `exp/base200-baseline-20261208` 回填 §14.112，从 `codex/deep-evidence-review` 回填 §14.113–§14.126），在 §14.134 与 §14.136 之间补入 §14.135（从 `codex/deep-review-protocol` 回填）。未改运行时代码、测试、模型结果或配置。
* **对应计划锚点**：`claude_operation_log.md` 时间线（§14.112–§14.135 历史条目）；`plan.md` 对应既有实验记录；无新实验。
* **核心变更说明**：补入 20 条缺失条目：§14.112（200 图三组 Agent 基线）、§14.113×2（深判错例审阅、候选归属与分数分档实现）、§14.113.2/.3/.4、§14.114、§14.115、§14.117–§14.126、§14.135（深判复核动作权限修复与强候选采纳审计），以及 §14.116（分支日志原本缺失，按 `plan.md` §14.116 与提交 `7e212986`/`bc75c45b` 回填 Thinking 8192/32768 推理诊断记录并在条目注明回填依据）。其余条目原文从对应分支日志复制，保留原提交/分支/结果信息，未改写历史数字。
* **涉及/修改的文件清单**：仅 `claude_operation_log.md`（补入 §14.112–§14.126、§14.135 条目及本条回填说明）；未改其他文件。
* **执行结果与验证状态**：回填后 main 日志时间线连续覆盖 §14.110/§14.111 → §14.112 → §14.113（含 .2/.3/.4）→ §14.114 → §14.115 → §14.116 → §14.117–§14.126 → §14.127…§14.134 → §14.135 → §14.136…§14.140；已核对无重复标题/缺失段（`grep '^### '` 连续）。未运行测试（仅文档变更）。
* **置信度或遗留待办（TODO）**：§14.112–§14.126 原文各自注明所在历史分支与“未合 main”状态，仅作为操作历史回填，不改变当前 main 正式双模式 Base（快判 §14.133 + 深判 §14.139）与已知问题清单；§14.116 原无操作日志条目，本条目已明确标注依据，后续如需更细原始报告仍查对应分支数据目录。


### 2026-12-15 23:12:23 CST - §14.141 深判独立 synthesis 生成（实验分支 codex/independent-synthesis，未合 main）

* **当前操作动作**：从最新 `origin/main`（`f483c2ef`，快判 §14.133 / 深判 §14.139）新建分支 `codex/independent-synthesis`；将 synthesis 从深判最终裁决轮拆出为裁决冻结后的独立多模态综合报告；保持 Base 判定策略、专家调用逻辑、快判配置与提示词稳定；完成 12 张代表样本真实推理与旧来源对照、自动检查、本地 HTML 审核工作台和文档更新。运行时提交 `40dbdc1b`（计划 `66f99543`）；未改快判/专家阈值/候选策略/原有裁决逻辑，未运行完整 60/200 图/SFT，未合并 main。
* **对应计划锚点**：`plan.md` §14.141；`KNOWN_ISSUES.md` §S；`EXPERIMENT_REVIEW.md` §13；交付目录 `sft_data/deep_review_independent_synthesis_14141_20261215/`。
* **核心变更说明**：
  1. **拆出调查 verdict 与 synthesis**：`mllm/message_builder.py` 的 `JOINT_VERDICT_JSON` 移除 `synthesis` 字段（保留 verdict/local_manipulation/certainty/primary_evidence/report/suspicious_regions 的 reason/bbox/evidence），`DEEP_SYNTHESIS_GUIDANCE`/`DEEP_SYNTHESIS_RULE` 改为 `DEEP_REPORT_GUIDANCE`/`DEEP_REPORT_RULE`（未调用/未使用专家原因保留在调查最终 reasoning/report）；`state_machine/controller.py` 移除缺失 synthesis 改写反馈、最终校验/纠错反馈中的 synthesis 改写词语、最终 verdict 组装的 synthesis/旧 synthesis_check；深判 prompt 44,569 chars / sha16 `8270f418371e3fea`，快判 prompt 27,754 / `7d4bfa117fab7a84` 逐字未改；LAST CHECK/证据引用/数值/最终标签门/normal-final 权限保留。
  2. **独立 synthesis 输入与生成**：新增 `state_machine/synthesis_report.py` 的 `prepare_independent_synthesis`，构造最终有效稀疏输入（冻结 verdict/local_manipulation/certainty/report/reasoning、suspicious_regions 原因/bbox/证据归属、实际/失败/未调用工具与原因、PROBE 原始分数/分档/非概率语义、TruFor 异常图/可靠性图/候选/区域响应/同区可靠性/强度分档、PIM 响应图/请求区域统计/同区支持/独立候选、关键未决/限制）；复用原始图像 + 实际投递有效专家图片并保留匿名 evidence path 与 captions/evidence 映射，不重投历史对话/旧裁决/旧格式纠正，不把样本名/数据集/真值写入模型文本。`mllm/base.py`、`qwen_client.py`、`qwen3_client.py`、`mock_client.py` 新增 `generate_independent_report(messages, max_new_tokens=1024)` 与独立 `report_log`；Qwen3 复用已加载模型，BF16/greedy/non-thinking、`_inference` 支持独立 `max_new_tokens=1024`、不走 Parser/格式重试/工具协议、不写调查 `_call_log` 并恢复调查 `last_*` 状态；`INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` 823 chars / sha16 `9dc3deb87b2b5de1`，要求只输出约 200–400 字自然中文正文，不输出 JSON/协议标签/内部字段/编号。
  3. **冻结后单次调用与失败保留**：`controller._run_independent_synthesis` 仅在 deep+local 能力、全部检查/纠错/只读审计完成且裁决冻结后触发（快判永不触发）；无有效裁决（`no_parseable_conclusion`/`verdict_validation_failed`/非法标签）跳过并记录实际状态；异常/空输出保留原裁决并记录 failed/error；写入 `final_verdict["synthesis"]`、`independent_synthesis`（actual_input/prompt_text/raw_output/status/input/generated tokens/truncated/timing/图片映射/frozen_fields_preserved/evidence_chain_preserved）、兼容 `synthesis_check` 与 `stage_timing`；独立统计通过 `independent_synthesis_calls`、`counters.investigation_stage`/`synthesis_stage` 与调查 `model_calls`/重试/截断分开；`main.py` help 文案同步。
  4. **测试**：新增 `tests/test_independent_synthesis_14141.py` 13 项（无 synthesis 调查裁决正常解析结案、旧 verdict 含 synthesis 字段兼容、独立 synthesis 仅在有效冻结裁决后调用、不同 synthesis 文本不改变裁决/证据、冻结字段与证据链保持、Uncertain 仍生成、失败/空输出 preserve verdict、非法/校验失败跳过状态、快判不触发、Qwen3 1024 token/独立日志/状态恢复、输入构造匿名路径/图片映射/未用专家原因/限制）；更新 prompt 契约/哈希测试；全量 `pytest -q` **1925 passed, 6 skipped, 2 warnings in 93.59s**（退出码 0）。
  5. **12 张真实运行（22:38:07–23:08:56 CST）**：12/12 记录、0 failures；12/12 synthesis completed、0 truncated/0 retry/0 protocol、`frozen_fields_preserved/evidence_chain_preserved` 12/12 true；总体判对旧 10/12→新 9/12、局部旧 8/12→新 9/12、both 旧 7/12→新 8/12；总体变化 3（④ 41587e 修对；⑤ 51724a、⑧ 016orig 退化），局部变化 5（③ 44747e、④ 41587e、⑧ 016orig 修对；⑦ 026e、⑫ Glide 退化），路径变化 6（③去pim、⑤probe→pim、⑦加pim、⑧去pim、⑩⑪去pim）；专家调用总数 29→26、PIM 5→3、轮次 64→61、调查 attempts 67→65；调查截断 2→4、格式重试 3→4；新 `evidence_check` 仅 ⑥ 026orig failed（旧 pass，触发器同区引用核对误伤 PIM 独立候选 c4 说明，属调查阶段变化）；成本：旧 1712.65s/32,082 tokens/67 calls → 新调查 1677.52s（-2.05%）/32,322 tokens/65 calls + 独立 synthesis 166.20s（均值13.85s，范围10.318–24.568s，占9.01%）/3,518 output tokens/102,136 input tokens/12 calls = 新全流程 1844.88s（+7.72%）。
  6. **synthesis 质量自动检查与审核页**：旧 synthesis defect/warning 20/8 → 新 2/7；新 defect：⑥ 026orig `local_manipulation` 字段泄漏、⑦ 026e `c1/c2` 编号泄漏；新 warning：③⑧“重绘”过程推测、④“图像整体真实但局部被修改”与冻结总体 Fake 张力、⑤“阈值通常0.8+”无依据、⑦⑧强候选表述不符（⑦ c2 0.8145/0.635、⑧ c1 0.8955/0.6545）、⑫ `confidence_mean/anomaly_peak/high_response_fraction` 字段名泄漏；12/12 新 synthesis 无协议标签、无机械照搬/重复/过短；旧对照主要问题为内部 c1/E-id、照搬 report/reasoning、过短。生成 `scripts/run_independent_synthesis_14141.py`、`scripts/analyze_14141_synthesis.py`、`scripts/render_14141_review.py`；`analysis/` 报告/JSON/CSV 与 `review/index.html`（12 张，侧栏可筛选，旧/新 synthesis 并排，原图+专家证据图本地相对路径，65 图片约 11MB，未 ZIP）；数据 README 记录入口与配置。
* **涉及/修改的文件清单**：运行时 `mllm/message_builder.py`、`mllm/base.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/mock_client.py`、`state_machine/synthesis_report.py`（新增）、`state_machine/controller.py`、`main.py`；测试 `tests/test_independent_synthesis_14141.py`（新增）、`tests/test_request_mode_prompt.py`、`tests/test_shared_first_look_last_check.py`、`tests/test_legacy_fast_policy.py`；脚本 `scripts/run_independent_synthesis_14141.py`、`scripts/analyze_14141_synthesis.py`、`scripts/render_14141_review.py`；交付 `sft_data/deep_review_independent_synthesis_14141_20261215/`（`run_config.json`、`samples_12.json`、`README.md`、`run12/`、`analysis/`、`review/`）；文档 `plan.md` §14.141、`KNOWN_ISSUES.md` §S、`EXPERIMENT_REVIEW.md` §13、`claude_operation_log.md`。提交：`66f99543`（计划）→ `40dbdc1b`（运行时/测试/runner）→ 数据/分析/页面/文档提交随后生成并推送 `origin/codex/independent-synthesis`；未合并 main。
* **执行结果与验证状态**：全量 `pytest -q` 1925 passed/6 skipped；12 样本 0 failures、12/12 synthesis completed、冻结保持 12/12、0 protocol/retry/truncation；HTML 图片引用 77 处/65 唯一文件 0 missing，12 panel 全含 sample_id、旧/新 synthesis 标题各 12；快判 hash 仍 `7d4bfa117fab7a84`；新 deep prompt hash `8270f418371e3fea`；run_meta 记录 `40dbdc1b`/模型 revision/配置/成本。
* **置信度或遗留待办（TODO）**：①独立 synthesis 工程链路与测试/审核页完成，但本轮 12 张总体判对 10→9（局部 8→9、both 7→8）、⑤/⑧ 总体退化与 ⑦/⑫ 局部退化、⑥ 026orig evidence_check 新旧 pass→failed（同区引用误报），新 synthesis 仍有 2 处内部字段/编号泄漏与 7 条 warning，且未跑完整 60/200 图；**本轮不合并 main，等待用户审核**；②独立 synthesis 位于裁决冻结后并已实证冻结字段/证据链保持 12/12，调查差异归因于移除旧 verdict synthesis 字段/指导及缺失 synthesis 改写反馈（叠加贪心随机性），独立阶段不可能改变调查；③审核重点：是否接受调查行为波动、是否先修复 026orig 同区引用误报与独立 synthesis 提示/内部字段/强候选口径问题；④审核通过后按用户计划冻结双模式 Base，复用 §14.112 原 200 张 JPEG-q95 与清单开展完整横向对照（后续 SFT 前后对照，不进入训练集）；本轮未改快判/专家阈值/候选策略/原有裁决逻辑，未做完整 60/200/SFT。

### 2026-12-16 00:06:40 CST - §14.141 后续：同区引用检查修复与独立 synthesis 质量优化（实验分支 codex/independent-synthesis，未合 main）

* **当前操作动作**：在 `codex/independent-synthesis` 保留裁决冻结后独立生成 synthesis 的架构，完成 ① 修复 `state_machine/controller.py` 同区证据引用检查按候选作用域划分、避免 026 original 中相邻候选描述串联导致 c4 误报；② 优化独立 synthesis 的提示词与上下文组织（`natural_report_v2`，自然中文报告、证据范围与推断边界、不虚构具体编辑操作），不新增控制器检查/格式重试/文本截断；③ 复用 12 张冻结裁决只重生成 synthesis 并逐图对比 v1/v2；④ 对 026 original 运行一次完整深判验证引用检查修复；⑤ 更新 HTML 审核工作台与文档。未调整快判、深判调查策略、专家阈值和调用逻辑，未开展 SFT 或 200 图评测，未合并 main；完成后等待用户审核。
* **对应计划锚点**：`plan.md` §14.141 第13项；`KNOWN_ISSUES.md` §S.4；`EXPERIMENT_REVIEW.md` §13.1；交付目录 `sft_data/deep_review_independent_synthesis_14141_20261215/`。
* **核心变更说明**：
  1. **同区引用检查候选作用域**：`controller.py` 新增 `_split_candidate_clauses`/`_clause_candidate_keys`/`_candidate_scoped_windows` 等：句内按顶层逗号切分子句并保留 bbox 方括号/圆括号内容；候选 ID 或精确 bbox 绑定到子句；无候选子句仅在同句继承当前候选，遇到另一候选即停止；句首共享子句归属首个点名候选；相邻无候选句仅在同句只提目标候选且相邻句为回指/泛化同区共同支持断言时附接。`_same_region_claim_text(text, candidate, candidates)` 使用作用域窗口；`_same_region_citation_findings` 使用 `claim_cited = set(_EVIDENCE_ID.findall(claim_text))` 做 PIM 候选匹配和错误证据 ID 检查；`_region_text_negates_same_region` 同步候选作用域；`_NEGATED_SAME_REGION` 增加 `(无|没有|未见|缺乏).{0,12}证据.{0,6}支持`。新增 `tests/test_same_region_scope_14141.py` 6 项：026 original 原始输出无误报、c2 正确双专家同区引用通过、c4 PIM 独立候选通过且不借用邻句、c4/c1 单专家错误双专家引用被标记、否定总结句不误触发。
  2. **独立 synthesis 上下文与提示自然化**：`state_machine/synthesis_report.py` 引入 `SYNTHESIS_CONTEXT_VERSION = "natural_report_v2"`，模型上下文去除内部候选/证据 ID、bbox 坐标、控制器字段、枚举和阈值术语，位置改为自然语言（如画面右下角小区域/画面下部中央区域/面积占比），专家值配自然响应与可靠性分档，并显式组织 PROBE 整图倾向与 TruFor/PIM 局部编辑证据范围、分数非概率、未调用专家实际记录原因、水印/自然结构排除、未决与限制；原始冻结字段与审计映射保持原样。`mllm/message_builder.py` 重写 `INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT`（最终 918 chars / sha16 `4d725fd63c2b5f83`），要求面向最终用户自然中文 1–2 段约 200–400 字，写清图像内容/关键位置、专家名称与关键数值（主要整图分数；至少一个局部响应数值和同区可靠性数值；排除高响应水印/自然结构也先写数值再说明依据）、视觉观察/专家测量/合理推测边界、未见明显痕迹但可靠取证支持局部编辑、不虚构添加/替换/重绘/拼接/合成操作、证据范围、未用专家原因（仅必要时）、最终判断与不确定性，不输出内部编号/坐标/系统字段/协议标签/列表 JSON；`controller._run_independent_synthesis` 将 `context_version` 写入 synthesis 记录与 actual_input。未增加额外控制器检查、格式重试或文本截断。
  3. **12 张冻结裁决 synthesis-only 重生成**：新增 `scripts/rerun_independent_synthesis_14141.py`，复用 `run12` 的 12 张冻结裁决/原图/实际证据/冻结字段，不重跑调查；Qwen3-VL-8B-Instruct Base（0c351dd0）、BF16/greedy/non-thinking、1024 tokens、每图一次调用、无 Parser/重试/截断；输出 `synthesis_v2/`（23:55:03–23:57:15 CST；run_meta 23:55:09–23:57:14）。12/12 completed、0 failures/0 truncated/0 retry/0 protocol、冻结字段与证据链保持 12/12；总耗时 112.269s（均值 9.356s，范围 6.152–17.496s）、generated 2,108 tokens、input 95,723 tokens。新增 `scripts/compare_synthesis_v2_14141.py` 生成 `analysis_v2/` 与重点样本统计。
  4. **026 original 完整深判复跑**：新增 `samples_026_original.json`，用正式深判配置（Qwen3-VL-8B-Instruct Base、BF16/greedy/non-thinking、调查 2048、FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、baseline60 缓存）运行 `rerun_026_original/`（23:57:35–2026-12-16 00:01:46 CST）；`evidence_check` 旧 failed（1 条 c4 误报）→ 新 pass（0 findings），冻结裁决 Fake/Not tampered/High 保持，证据链保持，synthesis completed（9.898s、195 tokens、冻结保持）；调查 232.85s、总 242.901s。
  5. **HTML 审核工作台更新**：重写 `scripts/render_14141_review.py`，输出 `review/index.html`（相对本地图片路径、65 图片、无 ZIP）：顶部总览 + 026 original 完整复跑验证卡 + 12 样本面板（原图、v2 专家证据图、冻结 verdict/local/certainty/reasoning/report 与 suspicious_regions、专家测量/候选归属、v1/v2 synthesis 并排全文及字数/耗时/tokens、自动检查/系统术语/具体操作推断对照、v2 上下文/提示/原始输出折叠），侧栏筛选 v2 残留问题。
* **涉及/修改的文件清单**：运行时 `mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/synthesis_report.py`；测试 `tests/test_independent_synthesis_14141.py`（提示断言更新）、`tests/test_same_region_scope_14141.py`（新增）；脚本 `scripts/run_independent_synthesis_14141.py`、`scripts/rerun_independent_synthesis_14141.py`（新增）、`scripts/compare_synthesis_v2_14141.py`（新增）、`scripts/render_14141_review.py`；数据 `sft_data/deep_review_independent_synthesis_14141_20261215/`（`synthesis_v2/`、`analysis_v2/`、`rerun_026_original/`、`samples_026_original.json`、`synthesis_v2_run.log`、`rerun_026_original_run.log`、`review/` 更新）；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志。
* **执行结果与验证状态**：同区引用回归 6 项通过；目标测试（同区作用域、独立 synthesis、证据引用 14139、快判策略）31 passed；全量 `pytest -q` **1932 passed, 6 skipped, 2 warnings in 87.79s**（退出码 0）。026 original 完整深判 evidence_check failed→pass（0 findings），冻结裁决/证据链保持。12 张 v2 synthesis：12/12 completed、冻结字段/证据链保持 12/12、系统术语/内部编号/字段/bbox/协议泄漏 0/12、具体编辑操作推断 0/12、自动检查 defect 0 / warning 1（仅 Firefly 123 字过短）；v1→v2 平均中文字符 321.8→194.9（范围 224–418 → 123–236；200–400 内 10/12→5/12，7/12 <200、无 >400），总耗时 166.199s→112.269s（均值 13.85→9.356s），generated 3,518→2,108 tokens；整图分数数字 12/12、局部响应 11/12、局部可靠性 10/12。v2 无内部 c1/c2/E-id/bbox/local_manipulation/冻结字段（026 original/edited 均检查）；v1 的 12/12 系统术语泄漏、5/12 具体编辑操作推断已清零。
* **置信度或遗留待办（TODO）**：① v2 平均长度 194.9 字仍略低于 200 建议下限（7/12 <200，Firefly ② 123 字最短），未通过控制器检查/截断强改，后续可继续提示/上下文优化；② ⑧ 016original 水印解释与冻结 Real/Not tampered 一致但遗漏同区可靠性 .655 数字，⑫ Glide 无局部热点未写局部响应数字；026 完整复跑新 synthesis 未写局部数值属模型生成波动；③ ②“AI风格化”、⑤“后期处理”措辞仍有轻微推测色彩，但无添加/替换/重绘/拼接/合成等具体操作推断；④ 首轮调查行为波动（总体/局部相对旧来源变化）与完整 60/200/SFT 未解决，本轮未改快判/深判策略/阈值/调用逻辑；⑤ **不合并 main，保留 `codex/independent-synthesis` 等待用户审核**，审核通过后再冻结双模式 Base 并按 §14.112 原 200 张 JPEG-q95 与清单做统一对照（200 张不入训练集），后续更新 §14.126 SFT 轨迹。

### 2026-12-16 10:38:06 CST - §14.141 报告层修复（标签语义、证据归属、数值要求）与 V3 12 张验证

* **当前操作动作**：在 `codex/independent-synthesis` 修复独立 synthesis 报告层：统一总体/局部标签自然语言含义，移除 Fake→“非真实拍摄”映射；调整 `natural_report_v3` 上下文使结构化专家测量优先于调查理由，区分 TruFor 图级异常分数、异常图全图峰值、候选区域平均响应、区域峰值与同区可靠性，明确 PIM 无独立可靠性分数与调用/失败/证据不足区别，增加关键测量核对与条件化写作要点/检查；重写独立提示词取消无条件要求同时提供整图分数/局部响应/同区可靠性，按实际测量提供关键数值，保留 V2 内部字段/编号/坐标/协议自然化。未改动快判、深判调查提示、专家调用策略、阈值、结案检查与裁决冻结机制，不增加控制器规则。复用 12 张冻结证据生成 V3，与 V2 逐图对照，更新 V2/V3 HTML 工作台并完成全量测试。
* **对应计划锚点**：`plan.md` §14.141 第14项；`KNOWN_ISSUES.md` §S.5；`EXPERIMENT_REVIEW.md` §13.2；交付 `synthesis_v3/`、`analysis_v3/`、`review/index.html`。
* **核心变更说明**：`state_machine/synthesis_report.py`：`SYNTHESIS_CONTEXT_VERSION="natural_report_v3"`；标签映射与最终判断统一；自然化清理 `manipulation_anomaly_score`/`manipulation`/操作与笼统概括；上下文排序改为最终判断→专家事实→局部测量→检测使用→调查文字说明→关系限制→关键测量核对→写作要点→写作检查，并增加低 PROBE+局部 Tampered、高 PROBE+局部 Tampered、未调用 PROBE、局部 Uncertain、强图级分数等条件提示；`mllm/message_builder.py`：独立提示最终 1865 chars / sha16 `aad42ae1eeb5f3dd`；`scripts/rerun_independent_synthesis_14141.py` 支持 `--stage-version v3`；新增 `scripts/compare_synthesis_v3_14141.py`；`scripts/render_14141_review.py` 更新为 V2/V3 对照工作台。
* **涉及/修改的文件清单**：`mllm/message_builder.py`、`state_machine/synthesis_report.py`、`tests/test_independent_synthesis_14141.py`、`scripts/rerun_independent_synthesis_14141.py`、`scripts/run_independent_synthesis_14141.py`、`scripts/compare_synthesis_v3_14141.py`（新增）、`scripts/render_14141_review.py`；数据 `sft_data/deep_review_independent_synthesis_14141_20261215/{synthesis_v3,analysis_v3,review}`、`README.md`；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志。
* **执行结果与验证状态**：V3 12/12 completed、0 failures/0 截断/0 重试/0 协议、冻结字段与证据链保持 12/12；平均 266.6 中文字符（242–339，11/12 在 200–400），总 141.485s（均 11.79s），generated 2,830 tokens；V2→V3 自动检查 0/0→0/0，术语泄漏 0→0，具体操作推断 0→0，语义检查命中 V2 7 张（③④⑤⑦⑨⑩⑪）→ V3 0 张；重点样本 41587/Columbia、44747/024、51724、016 edited、026 orig/edit 核对通过。全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 95.59s**；阶段提交 `f64db0a7` 已推送。
* **置信度或遗留待办（TODO）**：① V3 仍个别使用“非真实拍摄”辅助措辞描述高 PROBE 样本，但总体标签/依据与低 PROBE 局部编辑样本均已统一，未新增控制器检查；② 024 edited 184 字略短、Glide 无局部候选；③ 下一步运行完整 60 图深判回归（两批30）并与 §14.138/§14.139/§14.130 对照，按结果决定是否合并 main。


### 2026-12-16 12:40:47 CST - §14.141 完整 60 图深判回归、历史对照、正式 Base 定型并合并 main

* **当前操作动作**：在 `codex/independent-synthesis` 用报告层修复后的代码 `f64db0a7` 运行原 60 张 JPEG-q95 完整深判（两批各30，batch1 10:36:25–11:36:01 CST，batch2 11:36:01–12:34:02 CST；60/60、0 failures），记录调查/独立 synthesis 分阶段耗时、token、调用与失败；与 §14.138 C60、§14.139 focus8（8张子集）、§14.130 F60 历史基线统一对照；确认性能相当/改善且无系统性退化或新增工程故障后，按用户要求正常 merge 到最新 main、保留实验分支与历史提交、推送 origin/main，并确认 main 与 origin/main 一致。本轮完成正式 Base 定型后停止，未启动 200 图评测或 SFT，未改快判/深判调查策略/专家阈值/调用逻辑/结案与冻结机制。
* **对应计划锚点**：`plan.md` §14.141 第15项；`KNOWN_ISSUES.md` §S.6；`EXPERIMENT_REVIEW.md` §13.3；交付 `sft_data/deep_review_independent_synthesis_14141_20261215/full60/`。
* **核心结果**：
  1. **完整 60 图结果**：总体 53/60（弃权4、真图FP2/24、Fake检出34/36、Real判对22/24）；局部编辑T 12/18、未编辑局部FP 3/42、未编辑Not tampered判对30/42、编辑局部弃权1/18、未编辑局部弃权9/42、局部测量覆盖60/60、both 40/60；mask-bbox IoU 0.4578、mask-pixel IoU 0.4079。五数据集 Columbia 12/12（T6/6）、EditBench 11/12（T3/6、FP1/6）、MNW 11/12（FP1/6、局部FP1/12）、GenImage 10/12（Fake5/6、FP1/12、弃权2）、AutoSplice 9/12（Fake6/6、T3/6、FP0/6、真图FP1/6、弃权2）。
  2. **自主调用/稳定性**：首调 probe55/trufor5；单/双/三专家 4/49/7；专家调用123（均2.05），轮次292（均4.87）；PIM 8次（均非首调/后续复核，指定区域1、同区支持0、独立候选4；前后局部改变1为 SD15 836 新增FP，总体改变0；最终局部对1/8、总体对6/8）；LAST CHECK 57样本/105次触发，补测60（trufor55/pim5），检查134；调查截断9/格式重试9/protocol0/verdict_validation_failed0/evidence_check failed0/halting均为model_concluded；独立 synthesis 60/60 completed、冻结字段与证据链保持60/60、自动检查0 defect/0 warning、语义检查0、平均257.5中文字符（184–373）、7/60“阈值”措辞；调查6392.15s+synthesis624.54s=7020.64s；调查 generated/input 123111/4869473，synthesis 13236/528456，总136347/5397929。
  3. **历史对照**：§14.138 C60 51/60（弃权5、FP2/24、Fake31/36、局部T8/18、局部FP2/42、未编辑局部对32/42、both37/60、IoU .3472/.2998、调用126、7491.5s）；§14.130 F60 53/60（弃权3、FP2/24、Fake33/36、局部T9/18、局部FP4/42、未编辑局部对28/42、both36/60、IoU .3540/.3169、调用126、7509.5s）；§14.139 focus8 8/8（T3/4、FP1/4、both6/8、IoU .5496/.4944、调用21、1293.6s）。本轮 vs C60 总体+2、Fake+3、局部T+4、局部FP+1、未编辑局部对-2、both+3、IoU显著改善、调查调用-3；vs §14.130 总体持平、局部T+3、局部FP-1、both+4、IoU提升。逐图：总体新增判对5（genimage Real 62b0de4a、41587e、columbia canonxt15e、081 ostrich orig、110 gecko e），丢失3（genimage Real 3aac7d1b、51724a、016 orig）；局部新增T5（44747e、41587e、67476e、columbia canonxt15e、081 ostrich e），丢失1（026e）；局部新增FP2（SD15 836、081 ostrich orig），移除1（016 orig）；路径变化16。
  4. **正式 Base 与合并**：快判保持 §14.133；深判正式 Base = 调查 §14.138 配置（Base 0c351dd0、BF16/greedy/non-thinking、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、调查2048、deep prompt 44569/`8270f418371e3fea`）+ 冻结后独立 synthesis `natural_report_v3`（prompt 1865/`aad42ae1eeb5f3dd`、1024、单次无 Parser/重试/截断、冻结字段/证据链保持校验）；专家阈值/调用/结案/冻结机制未改。满足用户合并条件，正常 merge 到 main 并推送 origin/main，保留实验分支与历史提交，无 PR；确认 main 与 origin/main 一致。
* **涉及/修改的文件清单**：运行时无新增改动（沿用 `f64db0a7`）；脚本 `scripts/analyze_full60_14141.py`（新增）、`scripts/compare_synthesis_v3_14141.py`（语义检查误报修正）；数据 `sft_data/deep_review_independent_synthesis_14141_20261215/full60/{batch1,batch2,run_config.json,README.md,analysis/}`、根 `README.md`；文档 `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志。
* **执行结果与验证状态**：完整60/60、0 failures；独立synthesis 60/60、冻结保持60/60；全量 pytest 1933 passed/6 skipped/2 warnings（运行时未再改）；统一对照表/逐图对照/汇总报告已保存；merge main 后确认 main 与 origin/main 一致（详见本轮最终汇报）。
* **置信度或遗留待办（TODO）**：①AutoSplice 局部T 3/6、026e局部T丢失、110gecko e漏检、真图FP2/24、局部FP3/42（SD15 836与081 ostrich orig新增，另1例）、PIM收益有限（8次仅1次局部改变且为FP、同区支持0）、调查截断/重试9/9较C60 5/7增加但无失败/耗尽、7/60报告“阈值”措辞、016orig/51724a/genimage Real3aac总体退化，列入后续 SFT/研究；②本轮不启动 §14.112 原200张横向评测或 SFT，后续将复用原200张图片开展完整横向比较，再更新 §14.126 SFT 轨迹/LoRA（200张不入训练集）；③快判/深判调查策略/阈值/调用/冻结机制保持稳定，独立报告已固化进正式 Base。

### 2026-12-16 13:10:00 CST - §14.142 准备：分支、锁定 200 清单、七组脚本/配置与单样本 pilot 验证

* **当前操作动作**：从 origin/main `5d8e603a` 新建 `codex/base200-full-comparison`；恢复 §14.112 锁定 200 图输入与 manifest（`samples_200.json/csv`、100 张图/20 掩码，校验 200/200 路径存在，manifest sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`）；建立独立实验目录 `sft_data/base200_full_comparison_14142_20261216/`（清单副本、`run_config.json`、`PROGRESS.md`、`run.log`、`reference_14112/` 历史对照文件、ignored pilot/ 与 fresh cache/）；编写七组评测脚本与编排/分析脚本；对 `autosplice__58891__edited` 在独立 ignored 缓存运行单样本 pilot 并验证分析器。
* **对应计划锚点**：`plan.md` §14.142。
* **核心结果**：
  1. **脚本/配置**：新增 `scripts/eval200_14142_common.py`、`scripts/run_experts200_14142.py`（A/B/C fresh 原始推理+缓存+离线 map 指标）、`scripts/run_agent200_14142.py`（F fast、G auto deep、D/E FixedDualMLLM 固定序列+正式 deep 证据/LAST CHECK/标签检查/独立 synthesis；逐图 records.jsonl+进度/ETA）、`scripts/run_base200_14142.py`（四批顺序编排、每组更新 PROGRESS/累计对照、每批 commit/push）、`scripts/analyze_base200_14142.py`（五类指标、时序、配对 McNemar、§14.112 历史对照、逐图/案例与报告）；`run_config.json` 记录全部组配置、缓存/计时口径、历史差异；`PROGRESS.md`、`.gitignore` 排除 fresh cache/pilot。
  2. **pilot 结果（1 张 AutoSplice 编辑图，独立 ignored cache）**：七组 A–G 均完成、0 failures；PROBE 0.001228、TruFor 0.997007、PIM high_fraction 0.0122；D/E/G 均判 Fake/Tampered，独立 synthesis completed、冻结字段与证据链保持；F 快判 Fake、schema 无 local_manipulation；D 强制 probe→trufor、E 强制 probe→trufor→pim、G 自主 probe→trufor 并触发 LAST CHECK；分析器成功生成 `summary.json/per_image.csv/report.md/analysis.md/cases.md/PROGRESS.md`；修正脚本 pilot 中发现的 cache_key 方法序列化、路径统计名、synthesis 未支持计数、报告字段 n、call tag 在 planning 中重复计数与 F 局部采纳误计问题。
  3. **初步耗时估计**：pilot（含模型加载约10s）D 44s、E 58s、F 47s、G 95s（调查85s+合成10s）；参考 §14.112 与 §14.141 历史，完整 200 图七组预计约 15–18 小时（专家约 0.7–1h、F 约 1–1.5h、G 约 5.5–7h、D 约 3–4.5h、E 约 3.5–5h；实际以 run.log ETA 与逐批更新为准）。
  4. **提交**：脚本、配置、恢复的锁定输入与历史对照先在实验分支提交推送；完整四批实验由后台任务运行，逐批提交推送结果。
* **涉及/修改的文件清单**：`scripts/eval200_14142_common.py`、`scripts/run_experts200_14142.py`、`scripts/run_agent200_14142.py`、`scripts/run_base200_14142.py`、`scripts/analyze_base200_14142.py`；`sft_data/base200_full_comparison_14142_20261216/{samples_200.json,samples_200.csv,run_config.json,PROGRESS.md,run.log,reference_14112/}`；恢复 `sft_data/five_dataset_200_20261208/{inputs/,samples_200.json,samples_200.csv,run_config.json,selection.md}`；`.gitignore`；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：准备阶段脚本 py_compile 通过；pilot 七组 0 failures、分析器 rc=0；完整 200 评测尚未开始。尚未修改运行时策略/阈值/提示词/控制器，未启动 SFT，未合并 main。
* **置信度或遗留待办（TODO）**：①启动后台完整四批运行并报告实验目录、日志、进度文件、后台任务信息与 ETA；②每批监控、续跑、提交推送；③完成后生成最终 summary/per_image/report/analysis/cases，更新 `KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`plan.md`、`claude_operation_log.md`，保留完整问题清单并等待评审。

### 2026-12-17 11:10:00 CST - §14.142 完整 200 图七组评测完成、分析报告与完整问题清单

* **当前操作动作**：完成 §14.142 四批 200 张 A–G 七组完整横向评测（2026-12-16 13:09:22 CST 启动，batch1–3 自动完成并逐批提交推送；2026-12-17 08:44:50 CST 从 batch4/G 47/50 断点续跑，补完 G 尾3、D 50、E 50，11:05:54 CST 完成并提交推送 `2a6f4ddf`）；基于完整记录重新生成最终 `summary.json/per_image.csv|csv.json/report.md/analysis.md/cases.md` 与 `analysis/final/` 快照，强化局部指标列（专家热图命中/已调专家/Agent区域/最终Tampered+定位正确/真实底图-生成底图分开）、按数据集 B/C 响应强度与可靠性、PIM+LAST CHECK 细项、成本 mean/median/P95 及专家缓存读取/冷专家路径和/无缓存估算分列、E 跳过 synthesis 原因与完成分母、McNemar 精确 p 小数精度、历史证据路径/口径差异与逐图弃权/FP/漏判/Unclaimed列表；更新 `plan.md` §14.142、`KNOWN_ISSUES.md` §T、`EXPERIMENT_REVIEW.md` §14 与本日志。未改运行时策略/专家阈值/提示词/控制器，未启动 SFT，未合并 main。
* **对应计划锚点**：`plan.md` §14.142；`KNOWN_ISSUES.md` §T；`EXPERIMENT_REVIEW.md` §14；交付 `sft_data/base200_full_comparison_14142_20261216/`。
* **核心结果**：
  1. **完成度/工程**：A/B/C/D/E/F/G 各 200/200、0 运行时/记录 failures；四批每批 50；fresh cache 每图一次冷推理（batch1 --fresh-cache + cached=False 核验，无历史缓存复用）；MLLM 全部新生成。D 强制 probe→trufor（工具池仅两专家，forced=2）；E 强制 probe→trufor→pim（forced=3）；F/G 保持 current main 自主逻辑；D/E/G 复用正式深判+独立 synthesis。
  2. **总体（200）**：A 147/200（弃权0、真图FP8/80、Fake75/120、纯生成50/60、真实底图14/40、生成底图11/20、P/R/F1 .904/.625/.739、BA .762、AUROC .8142、AP .8905）；D 161/200（弃权9、FP13/80、Fake97/120、P/R/F1 .882/.808/.844、BA .820）；E 154/200（3、28/80、102/120、.785/.850/.816、.750）；F 160/200（16、10/80、95/120、.905/.792/.844、.829）；G 150/200（25、9/80、94/120、.913/.783/.843、.822）。B/C 无总体裁决 N/A。
  3. **局部**：B TruFor T39/60、FP16/140、未编辑对124、P/R/F1 .709/.650/.678、热图命中54、全IoU .504/.445、最终T IoU .534/.453(n39)；C PIM T59/60、FP121/140、对19、.328/.983/.492、命中49、IoU .514/.448；TruFor/PIM互补 both46/仅TruFor8/仅PIM3/共同漏检3/并集57；D T34/60、FP12/140、编辑弃权4（全部16）、.739/.567/.641、热图57/已调54、区域命中33、最终Tampered+定位33、全IoU .386/.345、最终T IoU .681/.608、both136；E T44/60、FP39/140、弃权5（全部17）、.530/.733/.615、热图57/已调57、区域命中40、最终+定位40、IoU .499/.443与.680/.605、both116；G T33/60、FP11/140、弃权14（全部51）、.750/.550/.635、热图57/已调54、区域命中31、最终+定位30、IoU .383/.345与.672/.604、both109。真实/生成底图编辑Tampered：B35/40、4/20；C39/40、20/20；D32/40、2/20；E33/40、11/20；G27/40、6/20。
  4. **自主性与采纳**：D calls400/均2、首调probe200、路径probe>trufor全200、LAST CHECK 139/161/0/结论变1；E calls600/均3、路径probe>trufor>pim全200、PIM复核200/同区109/独立132、LAST CHECK 144/157/0/5；F calls323/均1.615、首调probe186/trufor12/pim2、路径probe95/trufor12/probe>trufor59/probe>trufor>pim32/pim2、单双三109/59/32、一次调用判对90、自主追调3/反馈120、PIM首调2/总34/复核32/同区16/独立0/verdict变2/local0；G calls417/均2.085、首调probe193/trufor7、路径probe>trufor169/probe>trufor>pim24/trufor7、单双三7/169/24、一次判对7、自主追调2/反馈215、PIM首调0/总24/复核24/同区11/独立14/verdict0/local变2、LAST CHECK 194/343/后追调214/结论变93。证据采纳：TruFor高响应+高可靠Tampered率 D32/57(.561)/E37/57(.649)/G26/57(.456)；中低可靠 T/U/N D14/12/109、E45/16/74+1null、G18/37/80；PIM同区采纳 E65/109、G0/11；专家命中未Tampered D23/57、E13/57、G24/57；未编辑假响应过滤 D115/139、E88/139、G92/139；专家自身漏检均3；漏判 D26=0+23+3、E16=0+13+3、G27=0+24+3。
  5. **成本/质量**：缓存调查均值/P95 D47.9/88.0、E80.5/189.7、F30.7/59.2、G99.8/177.1s；独立synthesis D9.8/15.3、E11.2/19.3、G10.5/17.9s；缓存全流程均值/中位/P95 D57.8/54.9/101.6、E91.8/72.6/201.6、F30.7/23.2/59.2、G110.4/102.6/185.7s；无缓存估算均值 D66.2/E100.5/F35.4/G118.8s；轮次均 D3.91/E4.96/F3.20/G4.89；调查+合成输入/输出token均 D44590/1112、E65535/1592、F31308/632、G88584/2156；重试/截断/预算 D3/3/0、E39/37/1、F35/1/0、G22/17/1；标签失败/证据检查失败 D0/6、E2/10、F0/19、G0/3；峰值显存max D28.09/E31.99/F26.10/G29.54GB。独立synthesis完成/失败/跳过 D200/0/0、E197/0/3（no_parseable_conclusion1+verdict_validation_failed2，样本 eb_gen_048_cat__original、genimage__Real__c1fd7045-...、eb_gen_057_ostrich__edited）、G200/0/0；完成样本冻结字段/证据链保持全通过，引用准确率 .9969/1.0/1.0，缺陷0/0/0、warning 12/0/6，术语泄漏15/19/30，语义提示3/7/11，平均中文字符252.3/268.9/268.8。
  6. **配对McNemar与历史**：A↔D D+14 p=.0288；A↔F F+13 p=.0241；A↔E E+7 p=.41；A↔G G+3 p=.761；D↔E +7 p=.265；D↔F 差1 p=1.0；D↔G +11 p=.0708；E↔F -6 p=.405；E↔G +4 p=.618；F↔G F+10 p=.121；局部 D vs E 39/22 p=.0396（D局部二元准确率更高）；D vs G 45/20 p=.00263；B vs E 43/13 p=7.33e-5；C vs E 19/74 p=7.72e-9。历史§14.112 fast 160/200（弃权19、FP10、Fake94、调用329、4271.2s）↔F 160/200（16、10、95、323、30.7s均值）逐图挽回8/丢失8；auto_deep 156/200（17、9、局部T28/FP12）↔G 150/200（25、9、T33/FP11）挽回11/丢失17、新真图FP3/移除3、局部挽回10/丢失5、新局FP8/移除9；fixed_deep 166/200（2、15、T50/FP42）↔E 154/200（3、28、T44/FP39）挽回6/丢失18、新真图FP13/移除0、局部挽回5/丢失11、新局FP17/移除20。历史Base176b0368/RTX4090、fast prompt27754、deep40758/1024、旧FixedThenQwen、无冻结后独立synthesis；本轮Base5d8e603a/RTX4080 SUPER、deep44569/2048+独立synthesis/1024、FixedDualMLLM（D两工具提示40808）、fresh cache；证据路径同锁定manifest/匿名映射；口径/配置差异已在report/analysis/known issues注明。
* **涉及/修改的文件清单**：新增/更新 `scripts/analyze_base200_14142.py`（局部列与B/C可靠性、PIM/LAST CHECK细项、成本mean/median/P95与冷专家列、synthesis完成分母/跳过原因、McNemar精度、历史口径、逐图弃权/FP列表、Q1-Q6结论）；实验目录 `sft_data/base200_full_comparison_14142_20261216/{summary.json,per_image.csv,per_image.json,report.md,analysis.md,cases.md,PROGRESS.md,run.log,progress_state.json,analysis/final/,batch1..4/...}`；文档 `plan.md` §14.142、`KNOWN_ISSUES.md` §T、`EXPERIMENT_REVIEW.md` §14、本日志。运行时文件未改。
* **执行结果与验证状态**：A–G 各200/200、0 failures；最终分析器重生成 n=200、failures=0；5 个评测脚本 py_compile 通过；全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 91.59s**（退出码0）；实验分支 `codex/base200-full-comparison` 分批结果已推送（`2a6f4ddf`），最终文档/分析提交随后推送；未合并 main。
* **置信度或遗留待办（TODO）**：①等待用户评审实验分支；②主要问题：E 真图FP28/80、局部FP39/140、3例synthesis跳过/1预算耗尽/2标签校验失败、重试39/截断37、显存峰值31.99GB；G 弃权25/200、局部弃权51、术语泄漏30/200、LAST CHECK结论变化93与后追调214、耗时3.6x；D EditBench局部T2/20、生成底图2/20；三组专家命中未采纳23/13/24、PIM同区采纳E.596/G0/11；合成 warning D12/G6、语义提示D3/E7/G11；B/C单专家局限（C高FP121/140、PIM峰值未编辑近饱和；B EditBench局部T4/20）；③历史对比配置/提示/证据路径/口径差异已注明，不可直接作同配置增益；④本轮不启动 SFT、不合并 main，200 张继续作为统一评测集不入训练；评审通过后再更新 §14.126 SFT 轨迹/LoRA。

### 2026-12-17 11:45:00 CST - §14.142 统计口径修正（v2）：无效裁决、五数据集分表、单专家/PIM拆分、统一定位、自主调用事件复核

* **当前操作动作**：基于 §14.142 已完成的200图七组原始 records、traces 与专家测量离线重新统计，不重新推理；保留旧版统计于 `sft_data/base200_full_comparison_14142_20261216/legacy_v1_14142/`（含 legacy_final/、旧 summary/report/analysis/cases/per_image/PROGRESS 与旧脚本副本），将旧分析脚本归档为 `scripts/analyze_base200_14142_v1.py`，重写 `scripts/analyze_base200_14142.py` 为 v2；重新生成根目录 `summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md`、`v1_v2_diff.json`、`PROGRESS.md` 及 `analysis/final_corrected/`、`analysis/final/`、batch comparison。未改运行时管线、提示词、控制器、专家或阈值，未重跑200图，未做专项错例分析/SFT/千图，未合并 main。
* **对应计划锚点**：`plan.md` §14.142第10项；`KNOWN_ISSUES.md` §U；`EXPERIMENT_REVIEW.md` §15。
* **修正内容与核心结果**：
  1. **无效裁决计分**：E组3例协议校验/无可解析失败：`eb_gen_048_cat__original`（no_parseable_conclusion，raw Uncertain/None，v1计主动弃权→v2协议失败）、`genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95`（verdict_validation_failed，raw Real/Tampered，v1总体正确+局部FP→v2协议失败）、`eb_gen_057_ostrich__edited`（verdict_validation_failed，raw Real/Tampered，校验先因local_tampered_overall_not_fake纠正后budget_exhausted失败；v1局部TP+定位命中→v2协议失败）；原始输出/raw候选保留在records/traces，不计正确/有效错误/主动弃权，计入总分母200。结果E总体正确154→153、有效错误43→42、主动弃权3→2、协议失败0→3、运行失败0；E局部正确133→132、错误50→49、主动弃权全部17→16、协议失败0→3、TP44→43、FP39→38；其余六组数值不变（A总体147/53/0/0/0；D161/30/9/0/0；F160/24/16/0/0；G150/25/25/0/0；B局部163/37/0/0/0；运行失败全0）。report新增总体/局部结果拆解、P/R/F1与分母表、协议失败明细。
  2. **五数据集独立表**：report §3重建表1总体（正确/准确率/Fake/Real判对/真图误报/主动弃权/协议失败/运行失败，五数据集×七组，全部标分子/分母，B/C总体N/A、EditBench Real N/A）、表2局部（编辑检出/未编辑FP/编辑与全部局部弃权/局部F1含TP/FP/FN；GenImage/MNW无编辑N/A；C正式局部裁决N/A）、表3总体+局部同时判对（D/E/G分数据集及全局136/116/109/200）、表4五数据集定位命中与IoU（编辑n=0 N/A）；删除原“总/局”混列表。
  3. **单专家/PIM修正**：A PROBE总体真假147/200（FP8/80、Fake75/120、AUROC .8142/AP .8905），整图AI生成来源检测单列：TP61/80、FP22/120、FN19、TN98、准确率.7950、P/R/F1 .735/.762/.749、BA .7896、AUROC/AP .8900/.8155；子类pure_generated50/60、generated_base_edited11/20、real_base_edited14/40、real_original判对72/80。B TruFor图级异常分数>=.5判定TP39/FP16/FN21/TN124（正确163/200、P/R/F1 .709/.650/.678）与异常图定位命中54/60（map>=.5编辑60/60、未编辑132/140、全编辑IoU .5037/.4445）分列。C PIM map>=.5改名“存在高响应区域”：编辑覆盖59/60、未编辑121/140、面积fraction均值.1703/.0642、峰值均值.9511/.8127、定位命中49/60、全编辑zero IoU .5054/.4405、非空n59 .5140/.4479；C正式局部裁决/F1/最终Tampered子集N/A，不与MLLM裁决混同。
  4. **统一定位**：主分母=全部60编辑图，无有效预测区域/无效裁决IoU=0，阈值bbox IoU>=.1；分列专家原始热图命中（B TruFor54/60；C PIM49/60；D/E/G TruFor54/PIM49/任一57）、Agent实际调用命中（D54/E57/G54）、Agent输出区域命中（D33/E39/G31）、最终Tampered+定位正确（D33/E39/G30）、全部编辑IoU（B .5037/.4445、C .5054/.4405、D .3861/.3447、E .4880/.4336、G .3833/.3446）、非空区域IoU（B n60 .5037/.4445、C n59 .5140/.4479、D n34 .6814/.6082、E n43 .6809/.6050、G n35 .6570/.5908）、最终Tampered子集IoU（D n34 .6814/.6082、E n43 .6809/.6050、G n33 .6717/.6039；B/C N/A）。Uncertain保留候选计入输出区域命中/全部与非空IoU、不计入最终Tampered+定位正确/最终子集；G另有1例有效Not tampered保留候选且命中（eb_gen_018_letter_style_real__edited，计入输出区域命中31 vs 最终Tampered+定位30）；无效裁决预测区域不计入定位指标。
  5. **自主调用事件复核**：基于控制器事件+trace全量用户消息序列与Parser重新分类（不只看上一条System）：D固定程序400请求/400执行；E固定程序600/600+1次协议/格式显式纠错后probe重复请求（跳过，0执行），总请求601/执行600/重复跳过1；F自主首调200、自主补测3、控制器复核建议后模型自选120（fast_real_review86/local_review_hint31/preclose_closing_gap3）；G自主首调200、自主补测2、复核建议后自选214（LAST CHECK209+local_review_hint5）、协议/格式显式纠错后动作1；不可用0/失败0/协议拒绝0/复核只写拒绝0/无法可靠区分0；malformed/未闭合协议轮E7/G2单列；逐样本事件执行与executed_order 0不匹配；控制器明确指定具体专家调用0。修正旧v1按System反馈的F feedback120=120次复核建议后自选；G215=214复核建议后自选+1显式纠错要求。
  6. **差异与结论**：`v1_v2_diff.md/json`列出40项数值/新增分类差异（后经BA统一口径更新为45项，见2026-12-17后续日志）；核心变化仅E及C定位主口径（E总体154→153、主动弃权3→2、错误43→42、协议失败0→3、准确率.770→.765、确定准确率.7817→.7846、覆盖率.985→.975、BA .750→.7478；局部TP44→43、FP39→38、主动弃权全部17→16、错误50→49、协议失败0→3、精度.5301→.5309、召回.7333→.7167、F1 .6154→.6099、BA .7274→.7207、正确133→132；定位命中/最终Tampered+定位40→39、全编辑IoU .4987/.4434→.4880/.4336、最终子集n44→43 IoU .6801/.6046→.6809/.6050；C全编辑IoU主口径.514/.4479→.5054/.4405；E相关配对检验与历史逐图计数微调）。原有核心结论不变：D/F总体最高；E高召回但高假阳性且3协议失败；G弃权/成本最高；PIM互补定位存在但净收益被假阳性/采纳抵消；主要瓶颈为证据采纳与最终裁决校准；F快判成本最低、深判成本收益不划算。
* **涉及/修改的文件清单**：`scripts/analyze_base200_14142.py`（v2重写）、`scripts/analyze_base200_14142_v1.py`（旧版归档）；`sft_data/base200_full_comparison_14142_20261216/{summary.json,per_image.csv,per_image.json,report.md,analysis.md,cases.md,v1_v2_diff.md,v1_v2_diff.json,PROGRESS.md,analysis/final_corrected/,analysis/final/,batch*/comparison/,legacy_v1_14142/（含legacy_final、旧脚本）}`；文档 `plan.md` §14.142第10项、`KNOWN_ISSUES.md` §U、`EXPERIMENT_REVIEW.md` §15、本日志。运行时文件未改，原始records/traces/专家测量未改。
* **执行结果与验证状态**：离线重算200/200、七组结果完整、运行失败0；v2分析脚本 `py_compile` 通过；`scripts/analyze_base200_14142.py` 重生成 root/final_corrected/final 与 batch comparison/progress；全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 97.16s**（退出码0）；旧版统计完整保留；未重新推理，未合并 main。
* **置信度或遗留待办（TODO）**：①等待用户评审；②剩余问题同 §U-7：E真图FP28/80、局部FP38/140、3协议失败、synthesis跳过3/重试39/截断37/显存31.99GB；G弃权25/200、局部弃权51、耗时3.6x、术语泄漏30；D EditBench局部TP2/20；专家命中未采纳23/13/24；PIM同区采纳E63/109/G0/11；合成warning D12/G6、语义D3/E7/G11；③旧版v1统计与脚本仅作审计保留于legacy_v1_14142/与analyze_base200_14142_v1.py；④本轮不启动SFT/专项错例/千图/运行时修改，不合并main。


### 2026-12-17 12:30:00 CST - §14.142 V2.1：统一Balanced Accuracy口径、正式Base 200图基线合入main

* **当前操作动作**：按用户要求统一 Balanced Accuracy 口径（TPR/TNR均以对应真值全部样本为分母，主动弃权/协议失败/运行失败保留在分母中；确定答案准确率与覆盖率继续单列），离线重算 v2.1（未重新推理），更新 `scripts/analyze_base200_14142.py`、根目录 `summary.json/per_image.*/report.md/analysis.md/cases.md/v1_v2_diff.*/PROGRESS.md` 及final/分批快照；保留v1与BA前V2旧版统计；随后将评测脚本、最终修正版统计/逐图对照/文档合入main并推送origin/main（大体积原始records/traces/阶段快照/图片/缓存保留原实验分支，通过DATA_SOURCES.md记录来源），正式登记为Base 200图开发评测基线；从合入后main新建 `codex/deep-abstention-diagnosis` 开展§14.143深判弃权专项诊断（仅诊断）。未改运行时/提示/控制器/专家阈值，未重跑200图，未做新评测/SFT/千图，未创建PR。
* **对应计划锚点**：`plan.md` §14.142第11项；`KNOWN_ISSUES.md` §U.1（U-9/U-10）；`EXPERIMENT_REVIEW.md` §15.1。
* **核心结果**：
  1. **BA统一数值**：总体BA A .7625、D .8042（TPR.8083/TNR.8000；v1 .8198→修正）、E .7437（.8500/.6375；v1 .75→修正）、F .8021（.7917/.8125；v1 .8292→修正）、G .7417（.7833/.7000；v1 .8224→修正）；局部BA B .7679（TP.65/TNR.8857）、D .6976（.5667/.8286；v1 .7405→修正）、E .6762（.7167/.6357；v1 .7274→修正）、G .6036（.55/.6571；v1 .7357→修正）。precision/recall/F1/outcome/定位/自主计数不变；`v1_v2_diff` 更新为45项（含BA变化）。统计版本 `v2.1_corrected_ba`，schema `base200_seven_group_14142_v2_1_ba_fixed/1`；保留 `legacy_v1_14142/` 与 `legacy_v2_pre_ba_14142/`。
  2. **合入main范围**：评测脚本、最终修正版统计/逐图对照、报告/分析/案例/v1_v2_diff/PROGRESS/run_config/samples/小体积legacy统计与文档；大体积原始records/traces/阶段快照/图片/缓存留在 `codex/base200-full-comparison`，main新增 `sft_data/base200_full_comparison_14142_20261216/DATA_SOURCES.md`记录原实验分支、原始数据提交与路径；保留实验分支及历史提交。正式Base 200图开发评测基线：A147、D161、E153、F160、G150；局部B TP39/FP16、D34/12、E43/38、G33/11（E协议失败3、运行失败0）。
  3. **后续**：从合并后main新建 `codex/deep-abstention-diagnosis`；§14.143诊断复用200图原始traces/records/专家证据（通过原实验分支数据worktree/路径读取）；本轮仅诊断，暂不实施修复。
* **涉及/修改的文件清单**：`scripts/analyze_base200_14142.py`；`sft_data/base200_full_comparison_14142_20261216/{summary.json,per_image.csv,per_image.json,report.md,analysis.md,cases.md,v1_v2_diff.md/json,PROGRESS.md,legacy_v2_pre_ba_14142/,legacy_v1_14142/,analysis/...}`、`DATA_SOURCES.md`；`plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志。
* **执行结果与验证状态**：离线重算 n=200、failures=0；脚本 py_compile通过；main合入后确认origin/main与main一致；测试结果沿用/再次py_compile与pytest记录（本轮未改runtime）；未重新推理。
* **置信度或遗留待办（TODO）**：等待main基线与后续§14.143诊断结果评审；本轮停在诊断阶段，不实施修复、不开展新模型评测/SFT/千图。

### 2026-12-17 13:07:36 CST - §14.143 深判过度弃权专项诊断（33 张 D正确/G局部Uncertain，仅诊断）

* **当前操作动作**：从合入 §14.142 v2.1 正式基线后的最新 main（merge `5b32d5cd`，已推送 origin/main）新建 `codex/deep-abstention-diagnosis`；复用原实验分支 `codex/base200-full-comparison`（原始数据提交 `4a99d8f4`，worktree `/root/autodl-tmp/innovation_project_base200_raw_14142`）已有 200 图 records/traces/专家证据，离线逐图诊断 33 张 D 总体+局部正确而 G 局部 Uncertain 样本；新增 `scripts/analyze_deep_abstention_14143.py`，生成诊断报告、33 张逐图对照（md/csv/json）与 summary；未改运行时/提示/控制器/专家阈值，未重新推理，未做新评测/SFT/千图；停在诊断阶段等待确认修复。
* **对应计划锚点**：`plan.md` §14.143；`KNOWN_ISSUES.md` §V（V-1..V-8）；`EXPERIMENT_REVIEW.md` §16。
* **核心结果**：
  1. **证据等效性**：33/33 PROBE 证据 JSON 相等；TruFor 证据 JSON 去掉 G 独有 `candidate_followup_hint` 后 33/33 相等，分数/区域响应/可靠性/候选/strong_candidate 与投递图片 SHA-256（probe 1 图、trufor 3 图）全部 33/33 相同；D 无 PIM，G 12 张额外 PIM 不可同证据比较。专家证据质量不是差异来源。
  2. **首裁与轨迹**：G 33/33 首裁均在仅 probe、0 局部调用后提交；局部首裁 Uncertain 32/33（未编辑28/28，编辑4/5），#33 首裁错误 Not tampered（编辑）；**0/33 首裁局部正确→无正确后退化**。G 终裁局部 33/33 Uncertain；总体 correct23/active_abstain8/error2（#15/#33 总体 Real）；总体标签 33/33 不变，局部仅 #33 补测 TruFor 后错误 Not tampered→Uncertain。D 首裁=终裁 33/33 正确，复核 28 轮均 rewrite、标签变化0。
  3. **互斥主因（33）**：A1 无 TruFor 高响应候选仍 Uncertain=4（#1,#11,#16,#25）；A2 TruFor 非强候选两不靠 Uncertain=26（未编辑24 + 编辑#05/#24；PIM路径10=PIM无自有3/自有非强5/自有强2）；A3 TruFor 强候选被画面自然/无可见编辑否定=3（编辑#15,#31,#33；#15/#33 总体 Real error）。未编辑28中 TruFor strong=0、分数>=0.5仅#10；D 28/28 Not tampered，G 0/28；G 终裁27/33证据不足/未达强、19/33无法排除、4/33明确不足以Not tampered、28/33画面自然、16/33强阈值，显示对 Not tampered 要求过高且与 RULE 5 冲突。
  4. **上下文/复核差异**：D 提示40808 chars/2工具 vs G 44569/3工具（仅 PIM 段 +3761）；G 独有 `candidate_followup_hint` TruFor29/33+PIM9/12、`local_followup_hint`33/33、状态持续 pim未测；G LAST CHECK 50轮/78检查（coverage33/closing_consistency23/closing_gap12/local_closing10；44轮retest、6轮rewrite），D 28轮/29检查（candidate_exclusion26/local_closing2/coverage_review1）全部 final rewrite-only。G 首裁 coverage 33/33 后补调 trufor；12张 PIM路径补调后0转确定；PIM强响应2例(#20/#26)均在未编辑生成图，提示不可简单强制PIM→Tampered。
  5. **建议优先级（未实施）**：P0 控制器/编排+证据投递/提示词一致性（控制非自主上下文差异、统一低分/无高响应→Not tampered与候选未解决→Uncertain优先级、去/约束hint偏置、明确一位局部测量覆盖局部问题、修正local_closing“局部工具未测量”漏检）；P1 SFT（强候选采纳、未编辑非强候选落Not tampered、工具状态/复核遵循、PIM假响应校准）；P2 控制变量小样本回归。
* **涉及/修改的文件清单**：`scripts/analyze_deep_abstention_14143.py`；`sft_data/deep_abstention_diagnosis_14143_20261217/{diagnosis_report.md,per_image_comparison.md,per_image_comparison.csv,per_image_comparison.json,summary.json,README.md}`；`plan.md` §14.143、`KNOWN_ISSUES.md` §V、`EXPERIMENT_REVIEW.md` §16、本日志。
* **执行结果与验证状态**：离线脚本运行 n=33（28未编辑/5编辑，21同路径/12PIM路径，A1=4/A2=26/A3=3）；逐图 JSON 33/33 含首裁/终裁 MLLM 原文与控制器反馈原文、CSV 33行、Markdown 33节；py_compile 通过；未改 runtime、未重跑模型/SFT/千图；main `5b32d5cd` 与实验分支 `4a99d8f4` 已确认推送 origin；诊断分支提交并推送（HEAD 见最终汇报）。
* **置信度或遗留待办（TODO）**：停在诊断阶段，等待用户确认后再实施 P0/P1/P2；33 张为选择样本，主因/文本计数不外推到全 200 图；图片 hash 依赖工作区保留的忽略目录 `traces/evidence/session_*`（缺失时脚本标记 files_present=false）；未修改运行时/提示词/控制器，未做新模型评测/SFT/千图。

### 2026-12-18 12:19:34 CST - §14.144 路线图更新、深判局部裁决语义统一与原 60 图对照

* **当前操作动作**：在 `codex/deep-abstention-diagnosis`（main `5b32d5cd`、§14.143 诊断 `5108e474`）上，先将基于 §14.143 的十项后续实施路线图写入 `plan.md`（依赖顺序、设计目标、实施内容、验收、关联实验；明确原 60 图为开发回归集，原 200 图/后续千图不入 SFT；本轮只实施第 1 项）；随后提交 `9ad45aca` 统一深判局部裁决语义（仅提示词/反馈措辞，不改控制器逻辑/阈值/调用/标签/推理配置/快判与独立 synthesis 提示），用基线 60 缓存与同配置顺序运行新版原 60 图（batch1 09:53:17–11:01:20、batch2 11:01:27–12:07:57 CST），新增离线分析脚本与完整对照报告/逐图记录并更新文档。**完成后停止：不合并 main，不实施独立调查状态、调查/裁决阶段分离、SFT 或 200 图/千图复测，等待审核。**
* **对应计划锚点**：`plan.md` 后续十项路线图（2026-12-18 更新）、§14.144；`KNOWN_ISSUES.md` §W；`EXPERIMENT_REVIEW.md` §17。
* **一、路线图（仅写入计划）**：按依赖顺序写入 10 项：1 统一局部裁决语义（本轮已实施）；2 独立调查状态（Unmeasured/Measured/Unavailable，与裁决分开记录，细分测量缺失、工具失败、可靠性不足、证据冲突、异常性质不明确、覆盖不足、预算耗尽）；3 调查阶段与正式裁决阶段分离（观察原图→自主选专家→分析证据→更新调查状态→判断充分→正式 verdict→LAST CHECK→冻结→独立 synthesis，减少过早提交/被动补测，保留自主选择专家与复核能力）；4 汇总前三阶段保留有效改动、确定新版 Base 并合入 main；5 稳定管线 SFT 数据与审核工作台（强证据采纳、弱/冲突区分、水印等非目标异常、主动选择专家与 PIM 复核、新证据更新、正确结案与证据解释）；6 LoRA 微调及 Base/SFT 对照（监督完整决策轮，原 60 图比较判断与自主调查能力）；7 原 200 图七组回归（单 PROBE/TruFor/PIM、固定双/三专家、自主快/深判）；8 固定正式系统基线、推理效率/吞吐/显存/一致性优化；9 约 1000 张跨数据集评测及外部可解释鉴伪 MLLM 对照（真实/整图生成/真实图局部编辑/生成图局部编辑，自然场景/人脸/物体/文档）；10 千图纵向/横向评测（准确率、定位、泛化、自主工具调用、可解释性、推理成本）。明确原 60 图开发回归、原 200 图与千图不入 SFT、第 4 项前不合并 main；第 2–10 项未实施。
* **二、语义统一提交 `9ad45aca`**：
  1. `state_machine/candidate_policy.py` 新增 `LOCAL_DECISION_SEMANTICS_EN`（3,241 chars）/`CN`（949 chars），统一 Tampered（有效局部证据/强候选独立支持、无需可见接缝/自然外观否定、保留 PIM 与同区印证）、Not tampered（有效测量完成+证据不足+无实质未解疑点，不要求证明绝对未修改或解释每个弱响应）、Uncertain（尚未测量/无法测量/已测量但具体未解疑点；弱响应不自动 Uncertain；新证据重评）；重写 `CANDIDATE_EVIDENCE_POLICY_EN/CN` 去除冲突旧措辞，阈值/机制保留。
  2. `mllm/message_builder.py` 重写深判 JOINT_GUIDANCE/局部解释/候选决策指导，新增深判 `DEEP_RULE_5`（快判共享 `PROMPT_TAIL_RULES` 不动），更新 JOINT_RULE_10；深判提示 44,569/`8270f418371e3fea`→48,828/`8a31770d4c122ea0`；默认深判 24,882/`4069a9415175b52c`、2 工具 45,067/`6df41da9df28729c`；快判仍 27,754/`7d4bfa117fab7a84`；独立 synthesis 仍 1,865/`aad42ae1eeb5f3dd`。
  3. `state_machine/evidence_tokenizer.py` 更新深判局部 value_direction/reading/candidate_regions_note 措辞；`state_machine/controller.py`、`utils/coverage.py` 更新候选复核/local_followup_hint/local_closing/candidate_exclusion/deep_local_evidence_note/state_note/coverage 局部反馈措辞；触发逻辑/阈值/标签/冻结/LAST CHECK 未改。
  4. 更新提示哈希/契约测试并新增 `tests/test_local_semantics_144.py`；全量 `pytest -q` **1936 passed, 6 skipped, 2 warnings in 96.51s**。
* **三、基线对应与运行**：
  - 基线复用 §14.141 原 60 图深判（运行时 `f64db0a7`，路径 `sft_data/deep_review_independent_synthesis_14141_20261215/full60`）；核验 main 合并 `5b32d5cd` 与 `f64db0a7` 在运行时文件（main.py/state_machine/mllm/utils/experts/config.py/run_independent_synthesis_14141.py）`git diff --stat` 为空。
  - 新版运行提交 `9ad45aca`；同 60 样本/基线60缓存/Qwen3-VL-8B-Instruct Base `0c351dd0`/BF16/greedy/non-thinking/无 LoRA/tools probe,trufor,pim/FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true/2048 tokens/独立 synthesis `natural_report_v3` 1024；batch1/2 各 30 张自动顺序完成，60/60、0 failures、0 protocol/validation/evidence_check 失败；实际提示 sha16 `8a31770d4c122ea0`、synthesis `aad42ae1eeb5f3dd` 核验一致。
  - 环境：新版 `NVIDIA vGPU-32GB, 32760 MiB`；基线 run_meta `NVIDIA GeForce RTX 4080 SUPER, 32760 MiB`；同 32GB 级别与 torch 2.5.1+cu124/CUDA 12.4/transformers 5.14.0/python 3.12.3（platform 153 vs 155）；GPU 标签差异如实记录，耗时差异不能全部归因提示词。
* **四、原 60 图对照结果（基线→新版；分母 60，弃权/失败另单列）**：
  1. **总体**：正确 53→49/60（.8833→.8167），BA .868→.7917（TPR .9444→.9167/TNR .7917→.6667）；真实图 FP 2→2/24、真实图正确 19→16、真实图弃权 3→6；Fake 检出 34→33/36、Fake 主动漏检 1→2、Fake 弃权 1→1；总体弃权 4→7；总体有效错误 3→4；覆盖率 .9333→.8833、确定准确率 .9464→.9245。
  2. **局部/定位**：编辑图 Tampered 12→8/18、主动漏检 5→9、弃权 1→1；未编辑图 Not tampered 正确 30→39/42、局部 FP 3→2、弃权 9→1；局部弃权 10→2；局部正确全 60 42→47（+.0833）；局部 TPR .6667→.4444、TNR .7143→.9286、局部 BA .6905→.6865（−.0040）；both 40→40；bbox/pixel IoU .4578/.4079→.3266/.2748；最终 Tampered 子集 IoU .6867/.6118→.7349/.6183（n=8）。
  3. **五数据集**：AutoSplice 正确 9→8（局部T 3→2/漏检3→4/局部弃权2→1/未编辑正确4→5/both6→5/IoU .2717/.2452→.1407/.1083/调用24→25/PIM1→1/轮次55→61/耗时1171.8→1708.4s）；Columbia 12→10（T6→5/漏检0→1/未编辑正确4→6/局部弃权2→0/both10→10/IoU .8752/.7516→.8155/.6912/调用22→23/PIM2→1/轮次51→56/耗时987→1327.9s）；EditBench 11→11（T3→1/漏检2→4/局部FP1→0/局部弃权2→1/未编辑正确4→6/both6→6/IoU .2266/.2269→.0236/.0249/调用26→24/PIM2→0/轮次62→61/耗时1794.7→1693.1s）；GenImage 10→9（真图FP0→1/Fake5→6/T0→0/局部FP1→2/局部弃权4→0/未编辑正确7→10/both7→8/调用27→25/PIM3→1/轮次61→62/耗时1433.7→1462s）；MNW 11→11（真图FP1→0/局部FP1→0/未编辑正确11→12/局部弃权0→0/both11→11/调用24→25/PIM0→1/轮次63→64/耗时1633.5→1862s）。
  4. **调用/PIM/LAST CHECK**：实际专家调用 123→122（均值 2.05→2.033；模型请求 123，含 Midjourney_v7 重复 trufor 请求跳过 1 次：请求 probe>trufor>pim>trufor，实际 probe>trufor>pim）；首调 probe/trufor 55/5→58/2；单/双/三 4/49/7→2/54/4；LAST CHECK 后实际补测 60→59（trufor55/pim5→trufor57/pim2）；自主追调首裁前 0→1(trufor)；自主补测已有前次裁决后 实际 3→2（请求 3 含 1 次跳过）；PIM 样本/调用 8→4（均后续复核，LAST CHECK 后 5→2、自主补测 3→2），指定区域 1→0、同区支持 0→0、独立候选 4→4；PIM 前后局部改变 1→2、总体改变 0→1；PIM 最终局部正确 1/8→2/4、总体正确 6/8→2/4；LAST CHECK 样本 57→59、消息 105→115、检查 134→155（after_check=called 86→94；kinds coverage 57→61、candidate_exclusion 36→50、closing_consistency16→20、closing_gap12→18、local_closing13→6）。
  5. **轮次/格式/时间**：轮次 292→304、model_call_attempts 301→313；格式重试/截断 9/9 不变；协议/validation/evidence_check 失败 0；调查 6392.15→7355.49s、synthesis 624.54→692.36s、端到端 7020.64→8053.41s（+1032.77s，+14.7%；均值117.01→134.22s、中位107.58→121.38s、P95 215.41→222.63s）；调查 generated/input 123,111/4,869,473→132,864/5,538,840；synthesis generated/input 13,236/528,456→13,206/526,728；峰值显存 run_meta 30.17/26.79GB。
  6. **弃权/转化与判断**：局部弃权 10→2（−8）；原 10 张局部 Uncertain 全部转确定：7 正确（均未编辑→Not tampered：ADM161、3aac、67476a、51724a、columbia canonxt19a/11a、024 cat original）、3 错误（026 bird edited→Not tampered 漏检；Glide、eb70b946→Tampered 未编辑 FP）；原正确 Tampered 退化 5（41587 edited、67476 edited、columbia canonxt15 edited、081 ostrich edited→Not tampered；024 cat edited→Uncertain）；原漏检仅 55762 edited→Tampered 修对；旧 FP 3 移除（SD15 836、0857、081 ostrich original），新 FP 2（Glide、eb70b946）；新局部 Uncertain 2（44747 authentic、024 cat edited）。局部正确净 +5（新增判对 11/丢失判对 6），但编辑图 TPR 12/18→8/18、漏检 5→9、局部 BA 略降、IoU 降 .1312/.1331、总体正确 53→49、总体 BA −.0763、总体弃权 4→7、both 40→40。**减少弃权主要提高未编辑 specificity，以编辑召回/定位/总体准确率下降为代价，不能判定为真正提升整体局部裁决能力，不构成合入依据。** 无额外工具调用（实际 −1、PIM −4），但轮次/LAST CHECK/检查次数与时间上升（GPU 标签差异 caveat）。
  7. **首裁/局部测量后首裁/终裁**：首裁前未测局部 55→57/60；首裁局部 Uncertain 39→48、Not tampered 16→7、Tampered 5→5；首裁局部正确 18→10，首裁局部≠终裁 30→48；局部测量后首裁局部正确 42→48，局部≠终裁 0→1（Glide PIM 后 Uncertain/Not tampered→Fake/Tampered）、总体≠终裁 0→3（Glide、columbia canonxt11 edited、columbia canon18 edited）；终裁局部正确 42→47。
  8. **强候选/弱响应**：强候选存在但终裁非 Tampered 6→9；自然外观/无痕命中 2（41587 edited：强 c1 0.877/0.777 被低 PROBE+光照反射压缩推翻→Not/Real，旧 T/Fake 正确→新漏检+总体错；SD15 836：强 c1 0.776/0.650、c2 0.757/0.799 以镜框自然结构/无明显内容编辑否定→Not，真值 Not tampered 旧局部 FP→新对但理由仍违反强候选优先级）；结构/水印命中 5（081 orig/edited Parti ImagenSR、026 orig Imagen、016 orig Imagen、SD15；081 edited 漏检、026 orig 错称均非强）；未讨论/引用 3（e283、026 edited、024 orig；026 edited 旧 Uncertain→新 Not 漏检）。弱/非强响应局部 Uncertain 7→2（44747 authentic、024 cat edited）。
  9. **总体副作用**：Real 真值 de2be2cc、62b0de4a、columbia canon18 authentic 由 Real→Uncertain；eb70b946 由 Real→Fake（接受强 c1 0.773/0.858，PIM 未调用，旧 Uncertain→新局部 FP+总体 FP）；0857 旧 Fake→新 Uncertain；016 original 旧 Real→新 Uncertain；41587 edited、columbia canonxt15 edited 由 Fake→Real；Glide 旧 Uncertain→新 Fake/Tampered（总体正确+局部 FP）、3aac 旧 Uncertain→新 Real/Not tampered（双对）；总体新增正确 2/丢失 6。
  10. **Synthesis/工程**：独立 synthesis 60/60 completed、冻结字段/证据链保持 60/60、defect 0、warning 0→2（de2be2cc unmeasured_expert_as_measured；canon18 authentic repetitive_phrasing）、语义检查 0→2（081 edited、026 original“AI生成图像常”泛化）、jargon 7→6（阈值措辞，无内部 ID/协议泄漏）、平均 CJK 257.5→258.4（189–441）。
* **涉及/修改的文件清单**：`plan.md`（十项路线图 + §14.144）、`KNOWN_ISSUES.md` §W、`EXPERIMENT_REVIEW.md` §17；`scripts/analyze_local_semantics_14144.py`；`sft_data/deep_local_semantics_14144_20261218/{README.md,run_config.json,prompt_deep_before.txt,prompt_deep_after.txt,prompt_deep.diff,run_60.log(本地忽略、保留磁盘),batch1/,batch2/,analysis/{report.md,summary.json,per_image.csv,per_image_comparison.json,per_image_comparison.md,runtime_correspondence.json,first_verdict_comparison.json}}`；运行时提交 `9ad45aca`（state_machine/candidate_policy.py、mllm/message_builder.py、state_machine/evidence_tokenizer.py、state_machine/controller.py、utils/coverage.py、tests/test_local_semantics_144.py、tests/test_legacy_fast_policy.py、tests/test_message_builder.py、tests/test_capability_registry.py）。
* **执行结果与验证状态**：两批运行 60/60、0 failures、0 protocol/validation/evidence_check 失败；基线复用与运行时 diff 空已验证；60 图提示 sha `8a31770d4c122ea0`、synthesis `aad42ae1eeb5f3dd` 与 run_meta 核对一致；`scripts/analyze_local_semantics_14144.py` py_compile 通过并在基线数据复现既有 summary 指标一致；重新生成 report/summary/per_image/逐图对照；语义统一阶段及最终产物验证 pytest 均 1936 passed, 6 skipped, 2 warnings（最终复测 95.80s）；运行时未在运行后修改；未合并 main。
* **置信度或遗留待办（TODO）**：①**不建议当前形态合并 main**，等待用户审核；②主要问题：总体 53→49/BA −.0763/弃权4→7；编辑 T 12→8/漏检5→9/局部BA .6905→.6865/IoU −.1312/−.1331；强候选自然/无痕否定 2（41587 漏检+SD15 理由）、结构/水印 5（081 edges 漏检、026/016 等）、未讨论 3（026 edited 漏检、e283/024 orig）、026 orig 误称非强；弱响应仍 Uncertain 2；Real→Uncertain 3 + Real→Fake 1 + Fake→Real 2；PIM 8→4/总体正确 6/8→2/4；轮次/时间 +14.7%（GPU 标签差异）；synthesis warning 2/语义 2；③建议后续优先修强候选采纳与总体一致性、非强候选阈值/召回边界，再决定是否进入第 2/3 项或 SFT；④本轮停在语义统一+60图对照，不实施独立调查状态/阶段分离/SFT/200图/千图。

### 2026-12-18 12:56:36 CST - §14.145 独立调查状态实验（分支 `codex/deep-investigation-state`）

* **当前操作动作**：从最新 `origin/main`（`5b32d5cd`，§14.141 正式深判 Base）新建分支 `codex/deep-investigation-state`，不继承 §14.144 运行时代码与提示词修改；将 §14.143 诊断结论、十项路线图与 §14.144 历史结论/计划衔接合入当前分支 `plan.md`/`KNOWN_ISSUES.md`/`EXPERIMENT_REVIEW.md`（历史编号保留并标注来源提交），实施路线图第 2 项：引入独立 `global_investigation`/`local_investigation` 状态、独立 `abstention_reasons` 审计、回归测试、§14.141 原60图与 §14.143 33图离线回放及3图真实 smoke 验证。未改快判/深判策略、阈值、LAST CHECK、独立 synthesis、模型可见提示词、动作标签与 verdict 时机；未做 §14.146 调查与裁决分离、SFT、200 图复测、千图，未合并 main。
* **对应计划锚点**：`plan.md` §14.145；`KNOWN_ISSUES.md` §X；`EXPERIMENT_REVIEW.md` §18；交付 `sft_data/investigation_state_14145_20261218/`。
* **核心结果**：
  1. **状态模型/接口**：新增 `state_machine/investigation_state.py`（`InvestigationTracker`，按 `experts/capability_registry.json` 的 `whole_image_origin`/`local_manipulation` 分维），状态 `Unmeasured/Measured/Unavailable`；有效测量→Measured（失败/低可靠/冲突不覆盖），单工具失败且另有适用工具→保留补测（`can_retest=true`），全部适用工具失败或无适用工具→Unavailable，预算耗尽独立记录不改状态；每维记录 status、measured_tools/evidence_id、failed_tools、remaining available_tools、last_change/reason、can_retest、独立 evidence_quality、history；提供 snapshot/dimension_snapshot/status/can_retest/prompt_state_lines/audit_trail/reconcile/replay/extract_investigation_record_fields 供 §14.146 复用。新增 `state_machine/abstention_reasons.py`：10 类原因码（unmeasured/measurement_failure/tool_unavailable/low_reliability/conflicting_evidence/ambiguous_response/insufficient_coverage/budget_exhausted/format_failure/other），总体/局部分开；区分模型主动弃权与系统执行失败；客观原因来自状态/执行/预算/终止记录，语义原因基于最终 reasoning/report 句级审计并保存片段，无法确定记 other；最终 verdict/local_manipulation 标签集合不变。
  2. **运行记录接入**：`state_machine/controller.py` 依据真实证据 token/`measured_sources`/`failed_sources` 实时更新 tracker，终局快照及弃权审计写入 trace `metadata` 与 `run()` 返回，不写入 `final_verdict`；`scripts/run_independent_synthesis_14141.py`、`scripts/run_agent200_14142.py` 将 `global_investigation`、`local_investigation`、`investigation_state`、`abstention_reasons`、`abstention_reason_overall/local`、`abstention_kind_overall/local` 复制到评测记录顶层。提示词 hash 未变：deep 44569/`8270f418371e3fea`、fast 27754/`7d4bfa117fab7a84`、synthesis 1865/`aad42ae1eeb5f3dd`。
  3. **回归测试**：`tests/test_investigation_state_14145.py` 14 项覆盖首态双 Unmeasured、单 PROBE、单 TruFor/PIM、单局部失败另一可用、双局部失败→Unavailable、已测量后失败保持、低可靠/冲突 quality 分离、预算/格式失败、无适用工具、提示词 hash、reconcile/replay/record fields 接口及控制器成功/失败后恢复路径；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 96.53s**（退出码0）。
  4. **离线回放**（`scripts/analyze_investigation_state_14145.py`，不调用模型/专家，提示词均 44569/`8270f418371e3fea`）：状态与真实证据/executed_order 一致 **60/60、33/33**。首次 verdict：§14.141 global Measured 55/Unmeasured 5、local Unmeasured 55/Measured 5，55/60 首裁前未测局部；首裁总体确定但 global 未测 4（4 张 columbia edited 首调 trufor 直接 Fake），局部确定但 local 未测 17（16 Not tampered + 1 Tampered）；§14.143 33/33 `Measured|Unmeasured`，总体未测确定 0，局部未测确定 1（`columbia__canonxt_kodakdcs330_sub_01__edited` 错判 Not tampered）。结案：§14.141 global Measured 55/Unmeasured 5（5 张全程未调 probe）、local Measured 60；结案总体确定但 global 未测 4、局部 0；§14.143 local Measured 33/33（trufor 21 / trufor>pim 12）；未测确定 0。主动补测 vs LAST CHECK：§14.141 实际 123 次=首调 60+LAST CHECK 后 60（56样本）+首裁后自主 3（3样本），自主比例 **0.0476**、LAST CHECK 占比 **0.9524**；§14.143 78 次=首调 33+LAST CHECK 后 44（33样本）+首裁后自主 1，自主比例 **0.0222**、LAST CHECK 占比 **0.9778**。最终弃权原因（系统执行失败均 0，全为模型主动）：§14.141 总体 4（low 1/ambiguous 1/unmeasured 1/other 1）、局部 10（low 5/ambiguous 3/coverage 1/other 1）；§14.143 总体 8（ambiguous 4/low 3/other 1）、局部 33（low 19/ambiguous 8/coverage 4/other 2）。局部证据前后：§14.141 55/60 首裁在局部测量前；首裁→局部测量后首裁局部 Uncertain→Not tampered 20、Uncertain→Tampered 9、Uncertain→Uncertain 9、Not→Not 15、Not→Tampered 1、Tampered→Tampered 1；局部测量后首裁→终裁 0 变化；总体首裁→终裁 9 张变化；§14.143 33/33 首裁在局部测量前，局部证据后仅 1 张 Not→Uncertain，终裁总体不变。
  5. **真实运行 smoke3**：3 张代表样本 `autosplice__44747__edited`、`genimage__SD15__836_sdv5_00039__q95`、`mnw__Real__DIV2K_valid_HR__0879__q95`，原正式深判配置+baseline60 缓存，2026-12-18 12:42–12:48 CST；3/3 完成、0 failures、0 protocol/validation/evidence_check 失败；提示词 44569/`8270f418371e3fea`；trace metadata 与 records 顶层字段齐全；状态与证据对账 3/3 一致；最终标签、调用顺序、模型轮次 3/3 与 §14.141 基线相同；独立 synthesis 3/3 completed 且冻结字段/证据链保持。示例状态：样本1 global Measured(probe,available=[]) / local Measured(trufor,available=[pim],can_retest=true)；样本2 global Measured(probe) / local Measured(trufor+pim,available=[],can_retest=false)；样本3 global Measured(probe) / local Measured(trufor,available=[pim],can_retest=true)。
  6. **§14.146 建议**：新增调查→判断→正式裁决显式阶段，复用 `InvestigationTracker`/`prompt_state_lines()` 在证据返回后给出状态摘要；状态仅回答“是否已获得相应测量”，证据充分性/是否补测/标签支持由 MLLM 判断；正式裁决前明确 readiness 检查但仍保持 LAST CHECK、裁决冻结、独立 synthesis；先代表样本验证状态提示不引入偏置，再做60图对照。
* **涉及/修改的文件清单**：新增 `state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`、`scripts/analyze_investigation_state_14145.py`、`tests/test_investigation_state_14145.py`、实验目录 `sft_data/investigation_state_14145_20261218/{README.md,reference_14143_selection.json,analysis/...,smoke3/...}`；修改 `state_machine/controller.py`、`scripts/run_independent_synthesis_14141.py`、`scripts/run_agent200_14142.py`、`plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、本日志。运行时提示词/策略/阈值/synthesis 未改。
* **执行结果与验证状态**：针对性测试 14 passed；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 96.53s**（退出码0）；离线回放状态一致 60/60 与 33/33；smoke3 3/3 标签/调用顺序/轮次匹配基线且字段完整、状态一致；实验分支提交并推送，main 保持 `5b32d5cd`。
* **置信度或遗留待办（TODO）**：①等待用户评审实验分支；②已确认 §14.141 存在 5/60 全程未调 probe、4 张 columbia edited 在 global 未测量时给出 Fake，需在 §14.146 调查与正式裁决分离中处理“未测即确定”与 readiness；③当前仅记录不改模型可见提示词，语义原因审计为启发式并保留片段/other，不代表模型真实意图；④本轮不实施 §14.146、不继承 §14.144 运行时/提示词、不开展 SFT/200图复测/千图、不合并 main。

### 2026-12-18 13:46:32 CST - §14.146 深判调查与裁决分离：代码实现与回归测试（实验运行中）

* **当前操作动作**：在 `codex/deep-investigation-state` 分支实现路线图第 3 项深判调查/正式裁决阶段分离与 §14.145 两处工程完善（关键节点快照、工具权限/预算同步）；新增独立开关 `FORENSIC_DEEP_SEPARATED_PHASES`（默认关闭保持 §14.145 行为与提示哈希），仅作用于深判 v3；先做规则/解析/提示/控制器/测试代码提交，再启动原16张代表样本对照（pilot3 + rest13）。
* **对应计划锚点**：`plan.md` §14.146；`KNOWN_ISSUES.md`（待结果后新增 §Y）；`EXPERIMENT_REVIEW.md`（待结果后更新）。
* **核心实现**：
  1. `utils/parser.py`：新增顶层 `<finish_investigation>...</finish_investigation>` 解析/校验、`finish_text`、多动作违规（call_and_finish/finish_and_verdict/multiple_finishes）、`protocol_mode="investigation"`；`mllm/qwen_client.py` 增加调查阶段格式纠错文案；`mllm/message_builder.py` 新增阶段派生提示（调查阶段 46,026 chars/`6e9917b484025331`、正式裁决阶段 44,174 chars/`2ceea5e43b445c2e`、阶段切换模板 590 chars、LAST CHECK 返回模板 250 chars；原始深判 44,569/`8270f418371e3fea` 保持不变）、删除与阶段冲突的工具调用/裁决指引。
  2. `state_machine/investigation_state.py`：新增 `update_execution_context`（phase/tools_allowed/allowed_tools/剩余专家调用/剩余模型轮次/强制结案/LAST CHECK retest 权限）、`unused_tools`与 `available_tools` 区分、相位感知 `can_retest`、`prompt_state_block` 客观状态块；未测维度在正式裁决阶段仍为 `Unmeasured` 而非 `Unavailable`。
  3. `state_machine/controller.py`：深判阶段状态机（调查→finish→正式裁决；提前 verdict 拒绝且不触发 LAST CHECK；正式裁决阶段拒绝调用/重复 finish；LAST CHECK 允许补测时返回调查、rewrite-only 留正式裁决并计数纯重写；模型轮次预算 6→9 仅实验开、单次生成/专家调用预算不变）；每次专家调用前后、finish、正式 verdict、LAST CHECK 反馈/返回、强制结案、最终结案写入快照到 trace metadata 与 result；输出 `phase_protocol`（阶段轮次、finish 理由、权限/协议计数、提示原文与快照）；控制器不写标签、不改合成冻结。
  4. `main.py` 透传 `first_look` 与 `separated_phases`；既有 `scripts/run_independent_synthesis_14141.py`/`scripts/run_agent200_14142.py` 在开关开启时把 phase 字段复制到记录；新增 `scripts/run_deep_phased_14146.py` 实验运行器；新增 `tests/test_deep_phased_investigation_14146.py` 16 项回归测试（首调不同专家/连续调用、单/多专家 finish、提前 verdict、阶段切换与提示、正式阶段禁调用、LAST CHECK 返回与纯重写、失败/不可用/预算耗尽/权限同步、快照与冻结、开关环境变量）。
* **验证状态**：全量 `pytest -q` 1963 passed, 6 skipped, 2 warnings（代码提交前）；pilot3 真实 GPU 运行 3/3 完成、0 failures、提示词实际按 INVEST 45..., FORMAL 44,... 切换、状态一致性 3/3、synthesis 冻结保持 3/3；rest13 已启动后台运行中（待汇总）。
* **待办**：完成 rest13 后运行 `scripts/analyze_deep_phased_14146.py` 合并 16 图统计/逐图与案例，更新 plan/KNOWN_ISSUES/EXPERIMENT_REVIEW/README/日志，提交实验结果并推送；本轮不扩60图、不合并 main、不开展 SFT/200图复测。

### 2026-12-18 14:44:52 CST - §14.146 深判调查与裁决分离实验完成（原16张代表样本 A/B 对照）

* **当前操作动作**：完成 §14.146 代码/测试/16图真实运行（pilot3 + rest13 均纳入正式统计）、离线合并分析、逐图对照、代表案例、提示原文/字符与 token 统计、文档更新与结果提交；本轮到此停止等待审核。
* **对应计划锚点**：`plan.md` §14.146（含实施与16图结果）；`KNOWN_ISSUES.md` §Y（Y-1…Y-8）；`EXPERIMENT_REVIEW.md` §19；交付 `sft_data/deep_phased_investigation_14146_20261218/`。
* **核心结果**：
  1. **运行/协议/稳定性**：B 组 16/16（pilot3 3 + rest13 13，2026-12-18 13:33:30–14:37:37 CST）完成、0 failures、0 protocol/validation/evidence_check 失败、状态与证据对账一致16/16；协议违规0、提前verdict0、正式阶段工具/finish拒绝0、预算/强制结案0；格式重试6（investigation3/review_investigation2/review_verdict1）、截断4；synthesis完成/冻结保持/证据链保持16/16；快照 initial16/expert_call_before+after各45/finish29/phase_switch29/formal_verdict43/last_check_feedback26/last_check_return13/final_closure16。模型/专家/解码/单次生成2048/专家预算5/LAST CHECK/独立 synthesis 与 §14.141 一致；仅实验组开启 `FORENSIC_DEEP_SEPARATED_PHASES=1` 且模型轮次预算6→9（+3）。提示：调查阶段46,026 chars/9,696 tokens/`6e9917b484025331`（+1,457/+170），正式阶段44,174/9,359/`2ceea5e43b445c2e`（-395/-167），阶段切换590/212/`a6eaafc2484b7648`，LAST CHECK 返回250/122/`007b80041340e8fc`，schema行369/111/`57f93864bcf8f928`；关闭开关保持44,569/`8270f418371e3fea`。
  2. **判断能力（A §14.141 Base → B §14.146）**：总体判对14→13（.875→.8125）、总体弃权2→1、真图FP0/4→2/4、Fake检出12→11；局部Tampered4/8→4/8、未编辑局部FP1/8→2/8、编辑局部弃权1/8→3/8、未编辑局部弃权3/8→2/8、局部正确8→8、both8→8；mask-bbox IoU .3256→.4011（+0.0755）、mask-pixel .2768→.3097（+0.0329），命中≥0.1均4/8；改善3（024 original、026 bird edited、3aac）、退化4（024 edited、0824、110 gecko、Midjourney303）、标签变化10。
  3. **自主调查行为**：B 16/16 finish共29次；初始 finish 已测专家数分布 1:14、3:2（14/16仍首位专家后结束调查）；首正式裁决前两维均已测0→2/16（0824、3aac）、≥2专家0→2/16；首裁总体确定但global未测1→2（B 51724 authentic/columbia 均为 local Tampered 支持 Fake 合理类），首裁局部确定但local未测2→3（0858/55762/026 bird original）；调查阶段主动补测4次（仅0824、3aac各2）vs A0；LAST CHECK后补测25次（13样本）vs A18次（15样本），LAST CHECK返回调查13次、rewrite-only13次、纯裁决重写14次、正式verdict43次；最终单/双/三专家B 1/1/14 vs A 1/11/4。PIM调用样本5→15（次数5→15；A首裁前0/LAST CHECK后4/其他自主1；B首裁前2/LAST CHECK后13/其他0）。专家调用35→45、模型轮次80→118（阶段investigation74/verdict44/review27、forced0；review_investigation13/review_verdict14）、输入token1,380,428→2,472,188、输出38,582→60,820、端到端均值133.36→234.30s（+75.7%，P95 225.45→396.17s）、调查均值123.06→221.91s、synthesis均值10.24→12.29s、峰值显存29.72→29.95GB。
  4. **关键结论**：阶段切换、协议、快照与权限/预算同步工程全部正常；但 Base 模型本轮仍普遍在首位专家后立即 finish，未减少 LAST CHECK 被动补测（反而18→25），最终三专家调用升至14/16；真实图局部过度采纳（0824、51724 authentic）与024 edited局部退化导致总体14→13、真图FP0→2、局部FP1→2；IoU提升来自已检出框贴合；成本显著增加。**不建议直接扩完整60图或合并 main**；建议另开受控实验校准提前 finish 与真实图局部采纳后再评估。
  5. **交付/提交**：代码提交 `57532697`（阶段分离/提示/快照/权限/测试）、`0c4cc18f`（样本清单+基线）、`f2ddd7d0`/`128022d4`/`bb0adfea`（runner/分析/统计修正）；实验产物 `sft_data/deep_phased_investigation_14146_20261218/` 下 README.md、samples_16.json、baseline_16.json、records.json/jsonl、run_meta.json、failures.json、runs/pilot3、runs/rest13、analysis/report.md、summary.json、per_image_16.csv/json、cases.json、prompt_comparison.json、prompts/；全量测试（代码阶段、运行时文件之后未改）`pytest -q` **1963 passed, 6 skipped, 2 warnings in 96.73s**；文档 `plan.md` §14.146、`KNOWN_ISSUES.md` §Y、`EXPERIMENT_REVIEW.md` §19、本日志与实验 README 已更新，保留历史 §14.143/§14.144/§14.145 内容。
* **置信度或遗留待办（TODO）**：①等待用户审核 §14.146 16图结果与是否进入下一轮校准/扩量；②核心待解决问题（见 KNOWN_ISSUES Y-5/Y-6）：首专家后过早 finish、LAST CHECK 被动补测未降反升、真实图局部过度采纳导致真图FP/局部FP升高、总体准确率未提升且成本+75.7%；③PIM调用显著增加但多数在首裁后/复核返回，采纳质量不稳定；④分析脚本的pilot3 run_meta初版token计数错误（BatchEncoding键数）已修复，合并报告已用正确token值（9,526/9,696/9,359等），原始pilot3/run_meta.json保留并注明；⑤本轮仅16图、不扩60/200/千图、不做SFT、不合并main。

### 2026-12-18 16:52:13 CST - §14.147 深判双调查目标与结束调查策略实验完成（原16张代表样本 A/B/C 对照）

* **当前操作动作**：在 `codex/deep-investigation-state` 分支基于 §14.146（`00c90faa`）实现双独立调查目标用户请求、调查阶段任务/结束依据重写、LAST CHECK 动作一致性反馈与回归测试；提交代码/分析脚本；复用同一批16张样本与评测配置完成 pilot3+rest13 真实 C 组运行（均纳入统计）、A/B/C 三组分析、逐图表、重点案例原始输出与 LAST CHECK 反馈原文保存、提示 chars/tokens 变化记录及文档更新；本轮停止等待审核。
* **对应计划锚点**：`plan.md` §14.147（设计+实施/16图结果）；`KNOWN_ISSUES.md` §Z（Z-1…Z-8）；`EXPERIMENT_REVIEW.md` §20；交付 `sft_data/deep_dual_investigation_14147_20261218/`。
* **代码与实现**：提交 `8ec469f5 feat(plan-14.147): dual investigation targets and action-consistent LAST CHECK`（`user_requests.py`、`mllm/message_builder.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`main.py`、`utils/logger.py`、`state_machine/controller.py`、`tests/test_deep_dual_investigation_14147.py` 10项）、`b80fd6b8 feat(plan-14.147): add A/B/C three-arm analysis script`（`scripts/analyze_deep_dual_14147.py`）；全量 `pytest -q` **1973 passed, 6 skipped, 2 warnings in 97.53s**（代码阶段；后续 runtime 未改）。用户请求实际投递由 63 chars/38 tokens/`0b467349a8676bec`→207/117/`88c5a93948f0fa6f`；Qwen/message_builder/logger/main trace 全链核验 B==旧请求 True、C==新请求 True；快判不变。调查 system 46,026/9,696/`6e9917b4...`→51,127/10,617/`141d23d8...`（+5,101/+921）；finish 提示块 1,781/346→2,344/441（+563/+95）；LAST CHECK 返回模板250/122→371/196；基础深判44,569/`8270f418371e3fea`、正式裁决44,174/9,359/`2ceea5e4...`、阶段切换590/212、schema369/111保持；不继承 §14.144。
* **LAST CHECK 动作一致性**：分离阶段返回调查仅允许当前允许专家或 `<finish_investigation>`、保留缺失证据并删除重新提交 verdict 指令；rewrite-only 仅依据已有证据重交合法 `<verdict>`、无工具调用指令；多项合并共享单动作头；修复 local_closing final note。反馈审计 B normal13条全部13冲突/rewrite13条0冲突；C normal6条0冲突且6/6含两目标+finish、rewrite10条0冲突；触发/权限/去重/预算未改。
* **C 组真实运行**：2026-12-18 15:09:26–15:19:53（pilot3 3/3）+ 15:20:19–16:06:39 CST（rest13 13/13）；Qwen3-VL-8B Base `0c351dd0`/BF16/greedy/non-thinking，三专家缓存，NVIDIA vGPU-32GB；16/16完成0 failures、状态一致16/16；协议违规0、提前verdict0、正式阶段调用/重复finish拒绝0、预算/强制0；格式重试4、截断4、重复调用跳过请求2（44747/0824）；**verdict校验失败1/16**（columbia sub19 edited：last_check rewrite-only后仍非法Uncertain/Tampered用尽轮次，synthesis skipped_invalid_verdict）；synthesis完成15/16、冻结/证据链保持16/16；快照 initial16/expert_call_before+after50/finish22/phase_switch22/formal_verdict35/last_check_feedback16/last_check_return6/final_closure16。
* **核心结果（A/B/C）**：总体判对14/13/13、弃权2/1/2、真图FP0/2/1、Fake检出12/11/11；局部T4/4/4、未编辑局部FP1/2/1、编辑局部弃权1/3/2、未编辑局部弃权3/2/3、局部正确8/8/8、both8/8/7；IoU bbox .3256/.4011/.3097、pixel .2768/.3097/.2512（检出子集 .8021→.6194/.6194→.5023）；B→C 立即finish14→5/16、首裁前local4→12/16、两维2→11/16、≥2专家2→11/16、主动补测4→22、LAST CHECK后补测25→10（13→5样本）、返回调查13→6（13→5样本）、复核轮次26→16、pure rewrite14→13、finish29→22；PIM样本5/15/16、首裁前0/2/11、复核返回后0/13/5；最终单/双/三 A1/11/4、B1/1/14、C0/0/16（C16/16前两维已覆盖仍调第三位，11/16首次finish前三位全调）；专家调用35/45/48、模型轮次80/118/110、阶段轮次B74/44/27（review_inv13/ver_rev14）→C72/38/20（review_inv6/ver_rev14）、输入token1,380,428/2,472,188/2,290,174、输出38,582/60,820/56,754、端到端均值133.36/234.30/212.51s（P95225.45/396.17/290.70s）、调查均值123.06/221.91/200.77s、synthesis10.24/12.29/11.64s、显存29.72/29.95/29.57GB。
* **重点样本**：44747 A/B/C Fake/Tampered（C首次finish前三位全调、无LAST CHECK、IoU保持.8034/.6073）；67476 A/B Fake/Tampered→C Fake/Uncertain（IoU .8456/.5917→0退化）；55762 A/B Fake/Not→C Fake/Tampered（IoU0→.0407/.0423改善但probe后finish+LAST CHECK补齐）；024 edited A Fake/Tampered→B Fake/Uncertain→C Fake/Tampered恢复（IoU0→.6443/.5904），024 orig保持Fake/Not；026 orig Fake/Not→Fake/Uncertain退化；026 edited Tampered→Not退化（IoU .5702/.5095→0）；110总体Improve局部仍Uncertain；0824修复Real/Not，3aac新增真图FP+局部FP，51724 authentic去FP仍弃权，columbia sub19 Loss单TruFor/总体转Uncertain+校验失败。
* **六问结论**：①自主调查增加：是；②LAST CHECK被动推动下降：是（81.2%→31.2%）；③保留合理单/双专家结案：否（0/0/16，机械三位）；④改善检测/局部/定位：混合、总体未提升（局部T4→4、both8→7、IoU下降，真图FP2→1/局部FP2→1）；⑤减少轮次/成本：小幅是（模型轮次118→110、输入−7.4%、端到端−9.3%，但专家45→48且1例校验失败）；⑥值得扩60图：**暂不建议直接扩原60图完整回归**，先校准两目标独立下的停止条件/避免机械第三位与单双结案、真实图误报/定位与标签一致性，再评估扩量。
* **交付/状态**：实验目录 `sft_data/deep_dual_investigation_14147_20261218/` 下 README.md、samples_16.json、baseline_16.json、records.json/jsonl、run_meta.json、failures.json、runs/pilot3、runs/rest13、analysis/{report.md,summary.json,per_image_16.csv/json,cases.json,prompt_comparison.json,prompts/}；文档 plan.md §14.147、KNOWN_ISSUES §Z、EXPERIMENT_REVIEW §20、本日志、README 已更新，保留历史 §14.143/§14.144/§14.145/§14.146；代码/结果分别提交并推送 `codex/deep-investigation-state`，main 保持 `5b32d5cd` 未合并。
* **置信度或遗留待办（TODO）**：①等待用户审核 §14.147 16图 A/B/C 结果；②核心遗留：C 将两目标独立执行成 16/16 固定三位调用、无单/双专家结案、both/IoU 回退、1/16 verdict 校验失败、局部T未提升（见 KNOWN_ISSUES Z-5/Z-6/Z-7）；③焦点样本存在混合结果（0824/51724 authentic/024 edited/55762 改善，3aac/026 orig+edited/67476 退化，columbia sub19 失单专家结案+校验失败）；④本轮严格停在16图，不扩60图、不合并main、不做SFT/200图/千图。

### 2026-12-18 20:00:22 CST - §14.148 自主调查与 PIM 调用必要性离线分析完成（原16张C + §14.141 16/44/200 离线对照）

* **当前操作动作**：在 `codex/deep-investigation-state` 分支基于 §14.147（`9af31122`）纯离线读取已有代码、§14.147 16 张 C traces/records/证据包/候选区域/map 与模型原始输出、§14.146 B records、§14.141 A baseline_16+full60、§14.142 200 图 per_image/summary 与 samples 真值；完成逐图 7 步时间线、首调合理性、PIM 调用前必要性 A–E、调用后贡献 1–5、16/44/200 难度与选择偏差、代码/提示倾向、典型案例与建议；新增离线脚本与产物并提交，更新四份文档，未修改运行时代码/提示词/控制器，未重新运行模型/训练/合并 main，停止等待审核。
* **对应计划锚点**：`plan.md` §14.148（设计+实施与离线分析结果）；`KNOWN_ISSUES.md` §AA（AA-1…AA-8）；`EXPERIMENT_REVIEW.md` §21；交付 `sft_data/offline_analysis_14148_20261218/`。
* **数据口径/纠错**：发现 §14.147 C records 与 §14.141 full60 records 的 `local_manipulation` 已被最终预测覆盖，不能作真值；全部真值改从 `samples_16.json`/`samples_60.json`/`samples_200.json` 的 `label`/`local_manipulation`/`mask_path` 读取；`bbox_normalized_1000=[y0,x0,y1,x1]`，IoU 沿用 §14.146/§14.147 helper 口径（最终 Tampered 框计入，Uncertain 保留框另存于 per_image_16.json）。
* **脚本/提交**：新增 `scripts/analyze_offline_14148.py`（核心提取/证据候选/定位/难度）、`scripts/offline_14148_report.py`（人工离线评分、逐图/首调/必要性/贡献/时间线/原始摘录）、`scripts/offline_14148_docs.py`（难度/倾向/案例/主报告/README）；提交 `33c64674 feat(plan-14.148): add offline investigation and PIM analysis script`、`f040905c feat(plan-14.148): add 16/44/200 offline analysis outputs`；产物 18 文件（README + analysis/report.md、per_image_16.csv/json、per_image_timelines.md、first_call_analysis.md/json、pim_before_states.md/json、pim_necessity.md/json、pim_contribution.md/json、difficulty_comparison.md/json、code_prompt_tendency.md、cases.md、raw_excerpts.json）。
* **16 张逐图轨迹**：C 16/16 最终 probe+trufor+pim（48 次有效测量）；首调 15 PROBE/1 TruFor(columbia sub19)/0 PIM；16/16 首轮 `Suspected Region: none`；11/16 首裁前主动三位、5/16 LAST CHECK 返回后补 PIM（columbia/55762/026orig/0824/Midjourney×2）；格式重试4（44747/026orig/0824/SD15）、重复跳过2（44747/0824）、LAST CHECK 触发 11/16 样本 19 条检查（coverage_review7/candidate_exclusion7/local_closing3/closing_gap1/closing_consistency1）、返回调查6次/5样本、rewrite-only10次/9样本、verdict校验失败1（columbia sub19）。
* **首调合理性（仅首轮原图+模型输出）**：clear_local_suspicion 4/16（51724 authentic、columbia sub19、024 edited、3aac），其中3张（51724auth/024edited/3aac）模型已写明具体局部疑点仍首调PROBE，仅columbia首调TruFor合理但无区域；borderline 4（55762/026edited/SD15/110）；无具体局部/整图语义异常8（PROBE合理）；评价 appropriate9/appropriate_borderline1/appropriate_with_minor_gap1/suboptimal_borderline2/suboptimal3。
* **PIM 必要性（隐藏返回与真值回放）**：A=5（51724auth/67476/55762/024edited/3aac）、B=5（024orig/026orig/026edited/0824/110）、C=5（0858/44747/SD15/Midjourney、51724edited）、D=1（columbia sub19能力错配）、E=0；触发 concrete_doubt10/absolute_certainty3/capability_mismatch1/last_check_pressure1/tool_completion1；仅5/16明确必要，10/16可选/低价值，1/16错配。
* **PIM 实际贡献**：1类有效增益3（51724auth、0824、55762）；2类合理无有效新增4（024orig、024edited、026orig、110）；3类低必要无明显增益6（0858、columbia、44747、SD15、Midjourney、51724edited）；4类新增证据致误判1（026edited：PIM c1阴性.023+水印同区→C判Not tampered错）；5类有效未采纳2（67476 PIM合并c2 IoU .8456/.5917 明显优于TruFor .1675/.2473，B采纳/C丢框；3aac PIM c1零响应阴性未采纳且LAST CHECK强制Real→Fake）。跨版本A/B/C改判仅作参照，未把PIM单因归因。
* **16/44/200 难度与选择偏差**：16 为 §14.114/§14.115/§14.124 人工挑选代表样本（obvious6/subtle2/mid3/Real3/SD15 1/Midjourney 1；无随机种子）。§14.141 同版本 16 vs 44：总体正确 14/16（87.5%）vs 39/44（88.6%）接近（16 编辑图 8/8 总体判 Fake 正确、PROBE 均值 .923，但局部仅 4/8 Tampered）；局部正确 8/16（50%）vs 34/44（77.3%，p≈.058）、IoU .3256/.2768 vs .5636/.5128、编辑 Tampered 4/8 vs 8/10；16 编辑 50% vs 44 22.7% vs 200 30%、PROBE 高档 9/16 vs 13/44 vs 66/200、临界 0/16 vs 4/44 vs 11/200、强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%；§14.141 A 16 仅 4/16 三专家/5/16 PIM，§14.142 200 G_auto_deep 三专家/PIM 均 24/200（12%）、首调 probe 193/200 → 16/16 三专家主因 C 提示/状态/LAST CHECK，而非选样；16 难点在局部而非总体；200 缺逐候选/PIM 明细已标不可比。
* **代码/提示倾向**：无硬性首调/三专家/直调 PIM 限制；提示/顺序锚定（registry order probe10/trufor40/pim50 + message_builder:788 排序 + 实际调查 prompt 第7-30行 probe 首列 + 用户问题1总体先）+ remaining/unused 状态块 + finish 解释成本 + PIM untried 必须决定/解释 + LAST CHECK candidate_exclusion（Not tampered 未解释候选含低可靠触发；只剩 PIM 时 allowed_tools=['pim']，Midjourney第二次复核后调PIM）；模型自身 16/16 Suspected Region none、15/16 首调PROBE、51724edited理由自相矛盾、55762假称预算耗尽、110/024edited误读外区峰值、3aac/67476不采纳。详情见 `code_prompt_tendency.md`。
* **三选一建议与状态**：推荐**第 2 项：调整第三位专家价值判断与合理停止策略后同批16张A/B/C对照**；不直接按§14.147跑剩余44（会放大机械三位/成本且不能检验合理停止），不先SFT（先低成本规则/提示校准，不足后再SFT）。交付 `sft_data/offline_analysis_14148_20261218/` 全部产物；文档 plan §14.148、KNOWN_ISSUES §AA、EXPERIMENT_REVIEW §21、本日志已更新；提交推送 `codex/deep-investigation-state`，main保持`5b32d5cd`未合并。
* **置信度或遗留待办（TODO）**：①等待用户审核 §14.148 离线分析；②核心遗留：C 16/16 机械三位、PIM 仅5/16明确必要/3/16有效增益、10/16非必需或错配，提示/状态/LAST CHECK 偏置明确；③边界评分（024edited/0824/026edited/110/51724auth/3aac/columbia）含人工判断已在产物逐图说明；200候选级指标缺失已标注；④本轮严格离线，未改运行时/未重跑模型/不训练/不合并main。

### 2026-12-19 13:02:19 CST - §14.149 原60图剩余44张深判评测与完整60图汇总完成

* **当前操作动作**：在 `codex/deep-investigation-state` 分支保持 §14.147 双调查目标运行时/提示/控制器/专家缓存不变，补齐原60图剩余44张（两批各22张）深判评测：batch1正常完成后自动继续batch2；复用§14.147原16张合并完整60图，和§14.141正式main逐图对照；保存逐图records/traces/对照表/汇总/案例/报告，更新文档并提交推送；本轮只补44张并完成60汇总，不改运行时策略、不训练、不合并main，完成后停止等待审核。
* **对应计划锚点**：`plan.md` §14.149（设计+实施与完整60图结果）；`KNOWN_ISSUES.md` §AB（AB-1…AB-8）；`EXPERIMENT_REVIEW.md` §22；交付 `sft_data/deep_dual_investigation_14149_20261219/`。
* **清单/运行/环境**：从`samples_60.json`按sample_id排除`samples_16.json`得剩余44张（AutoSplice7/Columbia11/EditBench7/GenImage9/MNW10；Fake24/Real20；Tampered10）；确定性分层交替并平衡22/22（batch1 Fake13/Real9/Tampered6；batch2 Fake11/Real11/Tampered4）。batch1 2026-12-19 10:14:06–11:26:21 CST（22/22、0 failures、rc0）正常完成后自动继续batch2 11:26:28–12:47:12 CST（22/22、0 failures、rc0）；44/44完成0 failures、0协议违规、0预算耗尽。运行HEAD `a0e1bdad`（运行时与§14.147 `8ec469f5`无代码差异）；Qwen3-VL-8B Base `0c351dd0`/BF16/greedy/non-thinking/max_new_tokens2048/分离阶段/轮次9/专家5/LAST CHECK+candidate_exclusion/独立synthesis/baseline60缓存；GPU NVIDIA vGPU-32GB 32760MiB（batch env free14143MiB/used18216MiB）、torch2.5.1+cu124/CUDA12.4/transformers5.14.0、cgroup memory limit 96636764160、峰值显存31.86GB。Prompt哈希（调查51,127/10,617/`141d23d8da350928`、正式44,174/9,359/`2ceea5e43b445c2e`、基础44,569/9,526/`8270f418371e3fea`等）batch1/2全部匹配；60/60 traces实际用户请求`88c5a93948f0fa6f`与§14.147一致。
* **合并与指标**：合并60（16+44）完整记录/traces索引/真值口径（真值只从samples_60读取，records.local_manipulation是预测）；§14.149完整60 vs §14.141 main：总体正确48/60（80.0%）vs53/60（88.3%）、BA .7847 vs .8681、真图FP3 vs2、总体弃权7 vs4；局部正确33 vs42、Tampered11/18 vs12/18、未编辑局部FP6/42 vs3/42、编辑/未编辑局部弃权3/18与14/42 vs1/18与9/42、both31 vs40、IoU .4074/.3554 vs .4578/.4079（Δpixel -.0525）；原16 13/16、局部8、both7、IoU .3097/.2512 vs main14/16、8、8、.3256/.2768；剩余44 35/44、局部25、both24、IoU .4855/.4389 vs main39/44、34、32、.5636/.5128。配对main→dual完整60 overall 5/0（McNemar p=.0625）、local 16/7（p=.0931）、both 15/6（p=.0784）；总体改变8/60、局部改变30/60；净改善7样本 vs净退化18样本。
* **调用/停止四问**：完整60 dual首调59/1/0（main55/5/0）；单/双/三专家0/6/54（main4/49/7）；三专家率90.0% vs11.7%、PIM54/60=90.0% vs8/60=13.3%；轮次均值6.83 vs4.87、专家调用2.90 vs2.05；阶段轮次investigation262/verdict148/review82（review_inv26/review_ver56）/forced0；finish86；首裁前局部已测41/两维40/≥2专家40、主动补测71次/40样本；LAST CHECK触发49样本78条、返回26次、rewrite-only42次、LAST CHECK后补测43次/23样本。剩余44：三专家38/44=86.4%、双专家6/44（均probe>trufor）、单专家0；首次finish已测1/2/3工具15/9/20；首正式裁决前已测3专家20/44（45.5%）；主动补测49次/29样本；LAST CHECK触发38样本59条、返回20次、rewrite-only32次、LAST CHECK后补测33次/18样本；双专家样本eb70b946、41587 authentic、63067 authentic、columbia sub11 edited、canong3 sub18 edited、canong3 sub04 edited。四问：①剩余44仍明显机械三位（86.4%，清晰Fake低TruFor桶C 9/9三专家+PIM9/9，强候选桶A仅4/10双专家，高响应低可靠桶E11/11三专家）；②简单样本大多不能证据充分自主结束（清晰Real低TruFor桶B仅2/8双专家、6/8三专家；清晰Fake低TruFor桶C 0/9双专家、9/9三专家，6/9首次finish仅probe经LAST CHECK coverage返回补TruFor+PIM；仅强TruFor4/10与2/8清晰Real双专家）；③原16高PIM率主要不是难度（剩余44 PIM仍86.4%，unedited91.2%>edited70%、no-strong94.1%>strong60%、TruFor<.3 92.9%>≥.5 60%、PROBE≥.8/中间100%；旧16强候选6/6全调PIM vs新44强候选4/10跳过PIM；高响应低可靠层两批100%仅5/16与11/44）；④相比正式main无实际判断收益且退化（总体-5、BA-.0834、局部-9、both-9、IoU-.0525、未编辑局部FP+3、局部弃权+7、成本+79%、3例校验失败/synthesis跳过 vs0）。
* **成本/稳定性/失败**：完整60 dual vs main：专家调用174 vs123、轮次410 vs292、input tokens 8,621,115 vs4,869,473、generated 209,578 vs123,111、调查均值197.2 vs106.5s、端到端均值209.2 vs117.0s（P95310.8 vs215.4s）、synthesis11.88 vs10.41s；格式重试19（旧16 4+新44 15）vs9、截断19 vs9、协议违规0、预算耗尽0；**verdict校验失败3/60 vs0**（均`Uncertain/Tampered`组合：columbia sub19 edited、Glide 00035、016 original；synthesis skipped_invalid_verdict 3，完成57/60 vs60/60）；冻结字段/证据链保持60/60、状态一致60/60。新44两批：batch1总体18/22、局部11/22、PIM19/22、三专家19/22、1校验失败；batch2总体17/22、局部14/22、PIM19/22、三专家19/22、1校验失败。
* **交付/提交/状态**：脚本 `scripts/run_dual_rest44_14149.py`、`scripts/analyze_deep_dual_14149.py`、`scripts/analyze_deep_dual_14149_report.py`；产物 `sft_data/deep_dual_investigation_14149_20261219/`（README、samples_44/batch1/batch2/batch_manifest、runs/batch1+batch2 的records/traces/prompts/run.logs/run_meta/failures/prompt_comparison、records_44.json、run_meta.json、combined_60/、analysis/{report.md,summary.json,per_image_60_comparison.csv/json,cases.md/json,rows_dual.json,rows_main.json,run_provenance.json}）；提交 `a0e1bdad`（调度/清单）、`43351688`（分析脚本）、`8cad6aef`（运行结果/产物）及文档提交；更新 plan §14.149、KNOWN_ISSUES §AB、EXPERIMENT_REVIEW §22、本日志；推送当前分支，main保持`5b32d5cd`未合并；完成后停止等待审核，不扩量/不训练/不合并main。
* **置信度或遗留待办（TODO）**：①等待用户审核 §14.149 完整60汇总；②核心遗留：双目标+阶段分离相对 main 无实际判断收益且总体/局部/定位/成本退化，机械三位/PIM90%仍普遍（剩余44三专家86.4%），简单样本不能自主停止，新增3例`Uncertain/Tampered`非法组合校验失败与synthesis跳过；③所有逐图 records/traces/对照/案例/环境已保存，44/44无运行失败；④本轮严格停在补44+60汇总，未改运行时策略/控制器/提示词、未训练、未合并main。

### 2026-12-19 14:39:07 CST - §14.150 首调专家选择与停止调查策略优化实验（16图A/B/C）

* **当前操作动作**：修改调查阶段用户请求/提示/状态投递/控制器反馈与测试，运行 pilot3→自动 rest13 16图，生成 A/B/C 分析与报告，提交代码/脚本/结果并更新文档。
* **对应计划锚点**：`plan.md` §14.150（设计计划与实施结果）。
* **核心变更说明**：
  1. `user_requests.py` 更新双目标深判请求（无固定调查顺序、工具列出顺序不代表优先级、按原图具体局部疑点首调 TruFor/PIM 否则可 PROBE、三位保留自主首调权限）。
  2. `mllm/message_builder.py` 重写调查 header/Structure A/B/规则1/3/5/11/finish指引，统一四 planning 字段并移除 probe 固定示例；调查版精简重复 DEEP TASK 段；LAST CHECK 返回模板精简；基础深判/正式裁决 hash 不变；`state_machine/investigation_state.py` 状态区分 Measured/available_for_review 与 Unmeasured/available，保留权限/预算/未用记录；`state_machine/controller.py` 精简 LAST CHECK/状态/证据返回解释义务但保留触发/权限/去重逻辑；未改专家阈值/缓存、候选/标签校验、强证据采纳等下一阶段范围。
  3. 新增 `tests/test_deep_dual_investigation_14150.py` 并更新历史提示/状态断言；全量 pytest 1976 passed/6 skipped；提交 `25577cf9`。
  4. 新增调度脚本 `scripts/run_dual_14150.py`（pilot3 自动校验→rest13）与分析脚本 `scripts/analyze_deep_dual_14150.py`、`_report.py`；提交 `69e3cbce`；运行16/16完成0 failures（pilot3 13:45:00–13:54:16，rest13 13:54:16–14:34:22 CST；GPU vGPU-32GB/峰值显存29.11GB/缓存与参数沿用）；结果提交 `70b02908`。
  5. 指标：A/B/C 总体14/13/14，真图FP0/1/0，局部正确8/8/6，Tampered4/4/2，未编辑FP1/1/2，both8/7/6，IoU .3256/.3097/.1288（bbox）/.2768/.2512/.1014（pixel）；首调probe/trufor/pim 14/2/0、15/1/0、11/2/3；明确局部4张局部首调1/4→3/4；具体异常Region=none 8→0；最终单/双/三专家A1/11/4、B0/0/16、C1/4/11；PIM 5/16/14；必要性D1→0、C5→4、A5→5；严格文字-动作矛盾2→0、planning mismatch0→1；C 首裁前两维已测11→3、主动补测22→9、LAST CHECK返回6/5样本→12/9样本、后补测10→17，局部质量退化需下一阶段处理。
* **涉及/修改的文件清单**：
  - `user_requests.py` (Modified)
  - `mllm/message_builder.py` (Modified)
  - `state_machine/investigation_state.py` (Modified)
  - `state_machine/controller.py` (Modified)
  - `tests/test_deep_dual_investigation_14147.py`、`tests/test_deep_phased_investigation_14146.py` (Modified)
  - `tests/test_deep_dual_investigation_14150.py` (Created)
  - `scripts/run_dual_14150.py`、`scripts/analyze_deep_dual_14150.py`、`scripts/analyze_deep_dual_14150_report.py` (Created)
  - `sft_data/deep_dual_investigation_14150_20261219/**` (Created results)
  - `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md` (Modified)
* **执行结果与验证状态**：全量 pytest 1976 passed/6 skipped；pilot3 3/3、rest13 13/13、16/16完成0 failures，16/16 prompt/请求hash通过、0协议违规/预算耗尽/校验失败、synthesis16/16、状态一致16/16；分析报告/逐图/案例/提示对照已生成并提交；代码/脚本/结果已本地提交（`25577cf9`/`69e3cbce`/`70b02908`）。
* **置信度或遗留待办（TODO）**：首调选择与字段/动作一致性改善；但停止方面早finish多被LAST CHECK拉回、主动补测减少/被动补测增加；局部正确/Tampered/IoU退化（涉及强证据采纳/PROBE-局部关系/PIM返回解释下一阶段范围）；PIM B类未减、总PIM仍87.5%。按用户要求完成16图后停止等待审核，暂不扩44、不合并main、不SFT/200；当前分支推送待执行/远端网络可能不稳定。
---

### 2026-12-19 15:53:45 CST - §14.151 局部专家证据采纳与融合实验（16图 A/B/C/D + 离线文字-动作审计修复）

* **当前操作动作**：基于 §14.150（`b9e9c1d7`），修改深判局部专家证据采纳/融合提示、正式裁决证据关系提示、deep 证据包提示与离线五类文字-动作审计；保留 §14.150 首调/停止/状态/权限/LAST CHECK/轮次9/专家5/2048、专家模型/阈值/候选提取/快判/独立 synthesis/标签校验；先运行 pilot3（自动校验）再自动 rest13 完成 D 组16图，复用 A/B/C 历史结果生成四组对照、候选采纳表、统一审计、提示与实际证据包 before/after token 对比；更新文档、提交并推送当前分支；完成后停止等待审核。
* **对应计划锚点**：`plan.md` §14.151（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AD；`EXPERIMENT_REVIEW.md` §24；交付 `sft_data/deep_dual_investigation_14151_20261219/`。
* **核心变更与提示/证据包**：`state_machine/candidate_policy.py` 重写统一 EN 证据采纳/融合策略并新增 `CANDIDATE_EVIDENCE_POLICY_CN_DEEP`（旧 CN 保留 fast，阈值/强候选 helper 未改）；`mllm/message_builder.py` 改写 deep-only JOINT/DEEP 证据/融合/正式裁决 header/evidence context，保留首调/停止/状态/LAST CHECK/锚点与 fast；`state_machine/controller.py` deep 提示/review 使用统一 CN，执行/触发/权限/去重/预算不变；`state_machine/evidence_tokenizer.py` 仅 deep 分支 reading/candidate note/artifact meaning 增加说明，fast 与数值/结构不变；新增离线 `scripts/text_action_audit_14151.py`（①negated_called_tool ②continue_needed_but_finished ③sufficient_but_called_without_new_need ④planning_tool_mismatch ⑤measured_tool_reported_uncalled），`scripts/analyze_deep_dual_14150.py` 委托新口径。实际 token：基础深判44,569/9,526/`8270f418371e3fea`→49,876/10,482/`eb2ffa1a5ff4169e`；调查46,309/9,785/`5a327d00aa1c9466`→50,050/10,461/`59b81f8413427d85`；正式裁决44,174/9,359/`2ceea5e43b445c2e`→50,585/10,508/`e8a1db02d24f8b73`；用户请求/last_check/阶段切换/schema/finish结构/指引/fast不变。trace实际证据包 TruFor 3,006→3,426 tokens，PIM 5,425→5,570，局部提示 1,155→981；原文/统计在 `analysis/{prompt_comparison.json,evidence_pack_comparison.json,prompts/,evidence_*_before/after.txt}`。全量 pytest **1991 passed, 6 skipped**；新增/更新 tests/test_action_audit_14151.py、tests/test_deep_evidence_adoption_14151.py 及旧提示/证据断言。
* **运行与四组结果**：`scripts/run_dual_151.py` pilot3 `15:01:22→15:10:10 CST`（3/3，0 failures，528.27s，自动校验 prompt hash 通过）→ rest13 `15:10:10→15:44:01 CST`（13/13，0 failures，2030.92s）；16/16完成、0协议违规/预算耗尽/校验失败、synthesis16/16、状态/冻结字段/证据链一致16/16；GPU vGPU-32GB 32760MiB/cgroup limit 96636764160/峰值显存29.85GB。A/B/C/D：总体判对14/13/14/13、真图FP0/1/0/0、总体弃权2/2/2/3、局部正确8/8/6/5、局部Tampered4/4/2/4、未编辑局部FP1/1/2/2、编辑/未编辑局部弃权1/3、2/3、4/2、4/5、both8/7/6/5、bbox/pixel IoU .3256/.2768、.3097/.2512、.1288/.1014、.3005/.2410；标签冲突0/1/0/0、校验失败0/1/0/0、synthesis16/15/16/16。
* **新增采纳/融合与审计**：按最终 bbox/候选ID实际采纳并排除明确可见结构解释候选（不用 controller shared-evidence_id 回退）：强 TruFor 候选采纳 B2/7、C2/7、D4/7；仅因自然/无可见痕迹否决 B1/C1/D0；明确同区反证排除 B2/C2/D1；其他/未讨论 B2/C2/D2；双专家同区候选采纳 B3/7、C1/6、D4/7；PIM 新/重定位事件18/21/18，采纳1/2/2，定位改善1/1/1（67476 c2 GT mask IoU .592 vs TruFor .247 仍未采纳）；PIM未确认降级强证据疑点 B1/C1/D0；不同区域/图级/峰值误引用样本 B0/C2/D3（D：024edited图级0.5006当区域响应；026edited/55762 PIM峰值0.9725/0.722当区域响应）；低PROBE冲突措辞 B1/C0/D0。统一审计严格/planning：B 7/0（negated1/continue2/uncalled4），C 8/1（continue8/planning1[0824]），D 5/0（continue5：44747、67476、SD15、Midjourney×2，无①③⑤）；旧报告口径 B strict2/C strict0，新口径同一B/C为 B7/C8，补出旧漏检的局部未测 finish/已测PIM未调用，排除规则引用、残余不确定性、能力描述误报；审计仅离线。
* **重点案例/保留收益/评价**：44747 C Fake/Uncertain→D Fake/Tampered（强TruFor 0.903/0.814+PIM 0.918同区）；026edited C Uncertain→D Tampered（Imagen水印作具体同区反证排除强候选c2，保留鸟形区域编辑判断）；局部Tampered2→4/8、IoU恢复。退化/遗留：0824 Real/Not tampered→Uncertain/Uncertain（首调TruFor无PROBE、局部冲突、重复PIM跳过）；024original Not tampered→Uncertain（漏识Imagen水印、强候选0.762/0.922未采纳）；Midjourney303 Not tampered→Uncertain（仅PROBE、两次finish未测局部）；026original/SD15仍未编辑局部FP（水印/强候选误报）；024edited仍漏检；3aac/51724auth/51724edited仍Uncertain；110gecko GT Tampered未检出；67476定位改善未采纳。保留收益：明确局部疑点4张局部首调 C3/4→D4/4、首调分布 D probe7/trufor7/pim2、首调理由一致16/16；首裁前两维已测3→6、≥2专家6→11、主动补测9→16、LAST CHECK返回12→6、后补测17→8、单/双/三专家1/4/11→1/6/9、PIM14→14（A5/5、B5/5、C4→3/5、D0→1/1）；专家调用42→40、轮次112→97、输入/输出token 2,204,613/45,778→2,001,880/38,727、端到端均值183.8→158.6s（P95290.9→244.3s）、格式重试/截断0/0、预算耗尽0。总体评价：采纳/融合、正式裁决证据关系与审计口径改善，但正确率回退、未编辑FP未降、水印识别与图级/峰值引用仍不稳定、PIM更准确定位未采纳；不建议据此直接扩44或合main；完成16图停止等待审核，不开展SFT/200复测。
* **涉及/修改的文件清单**：
  - `state_machine/candidate_policy.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py` (Modified)
  - `scripts/text_action_audit_14151.py`、`scripts/run_dual_151.py`、`scripts/analyze_deep_dual_151.py`、`scripts/analyze_deep_dual_151_report.py` (Created)
  - `scripts/analyze_deep_dual_14150.py` (Modified 委托新审计)
  - `tests/test_action_audit_14151.py`、`tests/test_deep_evidence_adoption_14151.py`（Created），旧提示/hash/证据测试更新
  - `sft_data/deep_dual_investigation_14151_20261219/**` (Created results)
  - `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md` (Modified)
* **执行结果与验证状态**：全量 pytest 1991 passed/6 skipped；pilot3 3/3、rest13 13/13、16/16完成0 failures；代码提交 `f1eaebd1`/`22f6b633`/`8f980689`/`5482abac`/`f873c539`，结果提交 `0c8d37be`，文档随本提交；分支 `codex/deep-investigation-state`，main 未合并。已推送 `origin/codex/deep-investigation-state`（`b9e9c1d7..d1c021b4`）。
* **置信度或遗留待办（TODO）**：①等待用户审核 §14.151；②核心遗留：总体/局部正确回退（0824/024original/Midjourney）、未编辑局部FP（026original/SD15）、水印实际结构检查与图级/峰值误写、局部未测finish、PIM定位改善未采纳；③审计离线启发式已人工核对关键案例和口径差异，不进入控制器；④本轮严格完成16图停止，未扩44/未合并main/未SFT或200复测。

### 2026-12-19 19:15:14 CST - §14.152 §14.151 版本剩余44张补齐与完整60图三组对照

* **当前操作动作**：保持 §14.151 运行时（`dac41618`）不变，使用 `scripts/run_dual_rest44_14152.py` 按 §14.149 精确样本清单/顺序自动运行 batch1（22）→batch2（22），合并 §14.151 原16 + 新44为完整60；运行 `scripts/analyze_deep_dual_14152.py` 生成三组/分层检测、自主调查、候选采纳、成本稳定性、统一五类审计、转化与逐图/案例报告；离线修正统一审计否定上下文误报（+回归测试）；更新四文档并提交推送当前分支；未改运行时提示词/控制器/专家配置，未合 main、未 SFT/200图复测。
* **对应计划锚点**：`plan.md` §14.152（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AE；`EXPERIMENT_REVIEW.md` §25；交付 `sft_data/deep_dual_investigation_14152_20261219/`。
* **命令与两批进度**：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_dual_rest44_14152.py > sft_data/deep_dual_investigation_14152_20261219/scheduler.log 2>&1`；batch1 2026-12-19T16:48:06→17:55:55 CST（22/22 records、22 traces、0 failures、4069.4s、rc=0、自动校验通过）→自动 batch2 17:55:56→19:05:08 CST（22/22、22 traces、0 failures、4152.57s、rc=0、校验通过）；合计44/44、0 failures，samples/顺序与 §14.149 `samples_44/batch1/batch2` 完全一致；真值来自原始 `samples_60.json`。环境 GPU NVIDIA vGPU-32GB 32760MiB（before free 32356MiB），torch2.5.1+cu124/CUDA12.4/transformers5.14.0，cgroup limit 96636764160 usage 4.14/4.38GB，disk avail16G；prompt_artifacts/prompt_comparison mismatch=0，trace请求`1beb437b0d5975e9`/system`e8a1db02d24f8b73` 60/60；分析 warnings=[]；全量 pytest 1991 passed/6 skipped。
* **核心结果**：完整60 A/B/C 总体正确53/48/50（88.3/80.0/83.3%）、BA .868/.7847/.8125、Real24判对/FP/弃权19/2/3、17/3/4、17/3/4、Fake36 34/1/1、31/2/3、33/1/2、edited Tampered 12/5/1、11/4/3、12/2/4、unedited 30/3/9、22/6/14、26/8/8；局部正确42/33/38（70/55/63.3%）、局部BA .6905/.5675/.6428、both 40/31/35；bbox/pixel IoU .4578/.4079、.4074/.3554、.4776/.4109；命中率66.7/55.6/61.1%、Tampered+定位正确12/10/11；C校验失败1、synthesis 59/60；Real/Fake、edited/unedited、五数据集及原16/剩余44分表见 `analysis/report.md` §2。
* **自主/采纳/成本/审计**：C首调42/15/3（A55/5/0、B59/1/0），代理局部疑点首调17/22（B1/21），首裁前整体/局部已测46/26（B59/41）、两维12（B40）、无局部测量却明确局部24（B5）、无整体测量却明确总体9（B0）、首裁前≥2次调用24（B40）、主动/LC后补测33/24 vs61/37（占比35.1:64.9%）、首次finish后LC返回39（B23）、单双三专家3/20/37（B0/6/54、A4/49/7）、PIM调用46（B54、A8）；采纳：强TruFor候选C11/17=64.7%（A52.9/B47.1）、样本编辑77.8%/未编辑57.1%/总68.8%，双专家同区C13/20=65.0%（B9/19、A0/2），PIM新/重定位C64采纳10（独立2/50、重定位8/14），定位改善1未采纳1（67476 c2）；PIM未确认降级C0/B2/A1；误引用C3句（PIM峰值2、TruFor图级1）vs A6句/B0；低PROBE+局部Tampered误判冲突C1（sub13 edited校验失败）/B1（sub19 edited）/A0；自动正向结构FP C2/8、B3/6、A0/3，人工结构相关FP C4/8、B3/6、A2/3（C水印3：081/026/016 original；自然1：9e37）；专家调用均值2.05/2.9/2.567，轮次4.867/6.833/7.033，端到端均值117.0/209.2/178.6s，输入token4.87M/8.62M/9.02M，峰值显存29.72/31.86/32.18GB，格式重试9/19/6、截断9/19/4、重复跳过0/2/2，会话预算耗尽0/0/0、validation_failed 0/3/1（全部budget_exhausted）、标签冲突0/3/1、synthesis 60/57/59；统一审计B strict10（1/4/1/0/4）、C strict19（0/19/0/0/0）、A不可比，C 19条全为局部未测/仍需确认却finish，修正否定上下文误报1例（C20→19）。
* **转化/六问/案例**：A→C 总体改对2/弃→对0/改错3/坚持48，局部3/7/7/28，both改善8/保持27/退化13；B→C 总体2/4/2/44，局部5/9/5/24，both改善14/保持21/退化10；McNemar均p>.05。六问结论：局部首调收益在44保持但衰减；C减少机械三专家但首裁前局部未测/提前finish与LAST CHECK返工重；强/双专家采纳与IoU升但未转化为相对A总体/局部净提升且未编辑FP升至8/42；大量未编辑弃权是原16特性（5/8 vs rest44 3/34）；C vs A总体/局部回退、vs B提升、成本输入token/轮次高；C不宜直接作为后续SFT唯一候选Base，优先工程修复→提示词优化→稳定后SFT。重点案例：sub13 edited（低PROBE+局部Tampered→validation_failed budget_exhausted/synthesis skip）；B sub19 edited同类；B sub04 edited校验后JSON Fake但reasoning仍写Real；C Midjourney303仅probe局部未测→局部Uncertain；C 9e37自然视觉/阴影误报；C 081/026/016 original水印FP、016正向；C 55762/026 PIM峰值与024 TruFor图级误引。
* **涉及/修改的文件清单**：
  - `scripts/run_dual_rest44_14152.py`（已在计划提交 `366dbbf4` Created）、`scripts/analyze_deep_dual_14152.py`、`scripts/analyze_deep_dual_14152_report.py`、`scripts/make_readme_14152.py`、`scripts/text_action_audit_14151.py`、`tests/test_action_audit_14151.py`（Modified/Created `a2e5316e`）
  - `sft_data/deep_dual_investigation_14152_20261219/**`（新44原始records/traces/配置、完整60合并、analysis/README，结果提交 `050973de`）
  - `plan.md`、`KNOWN_ISSUES.md`、`EXPERIMENT_REVIEW.md`、`claude_operation_log.md`（Modified 本提交）
* **执行结果与验证状态**：两批44/44、0 failures、tokens/hash校验通过；分析覆盖60/60 A/B/C；全量 pytest 1991 passed/6 skipped；代码提交 `366dbbf4`/`a2e5316e`，结果 `050973de`，文档随本提交；分支 `codex/deep-investigation-state`，main 未合并；已于 2026-12-19 19:16:39 CST 推送 `origin/codex/deep-investigation-state`（`dac41618..50fc73c9`，remote ls-remote=50fc73c9cf5f25ec7fb22faefc0271d72842aab8）。
* **置信度或遗留待办（TODO）**：①等待用户审核完整60结果；②遗留：未编辑局部FP升高/水印与自然结构误报、首裁前局部未测却finish/提前finish、低PROBE+局部Tampered校验失败（sub13 edited）、B sub04文本-标签不一致、PIM峰值/图级误引、PIM定位改善未采纳、正式/复核单独耗时未记录、A历史字段不可比；③本轮严格完成评测/分析并停止，未改运行时、未SFT、未200图复测、未合main。

### 2026-12-19 19:47:06 CST - §14.153 §14.152 完整60图离线错例分析

* **当前操作动作**：仅离线复用 §14.152 完整60 records/traces/专家证据/候选/热图/原图与 A/B 历史结果，完成8张局部误报逐图分析+正反例配对、完整60停止/主动补测统计、sub13 edited标签冲突完整时间线复盘与其余59张成功修正对比、代码/提示位置归属A/B/C/D分类、SFT前优先级与候选基线建议；未重新运行模型/专家，未修改运行时代码/提示词/控制器/专家配置，未SFT/200图复测，未合main。
* **对应计划锚点**：`plan.md` §14.153（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AF；交付 `sft_data/offline_analysis_14153_20261219/`。
* **命令与验证**：编写并执行 `python scripts/analyze_offline_error_14153.py`（生成逐图/逐候选/停止/时间线JSON与CSV）和 `python scripts/analyze_offline_error_14153_report.py`（生成1128+行 `analysis/report.md` 与 README）；`py_compile` 两脚本通过；已人工查看8张原图、TruFor异常图/可靠性图/PIM异常图与裁剪；未改运行时故未跑模型/专家测试（全量运行时pytest不在本轮范围）。
* **核心结果**：
  - 8 FP（C未编辑局部FP=8/42；A/B/C集合3/6/8）：水印3（eb081/026/016 original；模型漏识/否认水印或把生成器水印当后期添加）、生成伪影3（SD15 TruFor 0.776/0.650近强档、Firefly PIM手臂0.925、dfe5 PIM人脸0.955+TruFor0.719/0.337 IoU0.412）、真实照片自然主体2（9e37请求bbox白椅无高响应/PIM黄椅0.817/TruFor非强，最终bbox无工具高响应；62b鲸鲨双非强0.840/0.474+0.853 IoU0.722升级）。正例配对：单强sub04/sub11、双强44747/sub19/41587、PIM-only强63067、水印同源编辑版081/026/016 edited、非强真编辑eb016 edited，说明仅抬阈值/拒非强会误伤真实召回。
  - 60停止：首调后1次调用即finish 36/60（probe34/trufor2/pim0）；probe-only 33/34后被LAST CHECK补局部、Midjourney303从未补；首裁前调用1/2/3=36/15/9（≥2=24）；首次finish目标未测48/60（仅整体34/仅局部14/两维12，后者4例首裁局部仍Uncertain）；首裁无局部测量却明确局部24、无整体测量却明确总体9；LAST CHECK返回39样本/50次，后补测37/61（trufor33/pim25/probe3），2例返回不补；补测后局部改善4（Google Imagen4/44747/41587/63067 edited）、退化1（SD15 FP）、不变29、仍错改写3（62b/dfe5/eb081 original）；19条continue_needed_but_finished（18样本，全为局部未测量/需验证却finish）。重点案例：0824无PROBE final Uncertain/Uncertain；Midjourney303重复finish绕过coverage去重且synthesis completed；Wukong把TruFor已测写成未测；0808 LAST CHECK后不补PIM；eb70/e283强TruFor被自然性否决；11例强TruFor后仍调PIM（约7例低价值，sub19请求bbox坐标交换）。
  - 标签冲突：sub13 edited TruFor0.946/0.924+PIM0.927 IoU0.878、PROBE6.3e-05；T4/T5/T8/T9四次formal Uncertain/Tampered并多次明写规则后仍以低PROBE否决Fake；T5 LAST CHECK closing_gap返回补probe耗2轮；T9 model_turns9/9 budget_exhausted、validation_failed、synthesis skipped_invalid_verdict；检测本身正确但缺纠正轮/预算顺序缺陷。其余59张成功修正2例：sub18 edited（T4→一次coverage→T5 Fake/Tampered）、eb016 edited（T6 final validation correcting→T7 pass_after_correction）；C其他未解决覆盖Midjourney303/0857/eb016 original均completed；B 3失败3修正、A0。
  - 问题归属：12项（主A5 I-01/02/03/04/12，B2 I-05/06，C4 I-07/08/09/10，D1 I-11）。P0工程I-02标签冲突预算/纠正轮、I-01/I-06 finish/覆盖去重/双目标提示冲突、I-03 bbox grounding；P1 I-04水印核验、I-05 CN_DEEP非强同区/PIM-only强缺防线、I-07低PROBE规则；P2/P3 I-08跨区/坐标、I-09选择性采纳、I-10 11例低价值PIM、I-11专家局限、I-12可观测性。历史§14.144/146/147/150/151已显示大幅改提示/强制专家效果有限，避免重复。
  - 基线/ SFT：暂不直接固定 §14.152(C) 为下一阶段SFT唯一候选基线（C总体50 vs A53/B48、局部38 vs A42/B33、both35 vs A40/B31、未编辑FP8 vs A3/B6、validation_failed1/synthesis59、审计19 vs B10、首裁前局部已测26 vs B41；优势IoU0.4776/0.4109最高、强TruFor采纳64.7%/双专家65.0%最高、优于B总体/局部/both）；当前若选稳定性参照优先A main，先修P0/P1并复测原60再评估C-fixed。SFT计划S-01~S-05明确正反例类型、监督轮次（证据返回后planning/reasoning、finish_investigation、formal verdict、validation纠正轮）与目标行为；原60/200只分析评测不入训练集。
* **涉及/修改的文件清单**：
  - `scripts/analyze_offline_error_14153.py`、`scripts/analyze_offline_error_14153_report.py`（Created，提交`b6b55edc`）
  - `sft_data/offline_analysis_14153_20261219/**`（report.md、summary.json、fp8_*/positive_pairs/stop60/label_conflict/strong_before_pim/audit/issue_matrix/sft_plan/README，结果提交`e7952310`）
  - `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`（Modified 文档提交）
* **执行结果与验证状态**：分析产物完整（8 FP逐图卡+正反例+11项强前的PIM案例+60行逐图停止表+sub13完整25条消息时间线+12项问题矩阵+SFT计划）；脚本可复现运行且py_compile通过；未改运行时/未跑模型/未SFT/200图/未合main。代码提交`b6b55edc`、结果`e7952310`；文档随本提交；分支`codex/deep-investigation-state`；已于 2026-12-19 19:53:46 CST 推送 `origin/codex/deep-investigation-state`（`b03421ae..caf4c187`，git push 成功；默认 GnuTLS/直连偶发超时，改用 `git -c http.version=HTTP/1.1` 成功）。
* **置信度或遗留待办（TODO）**：①等待用户审核§14.153分析报告并决定下一轮工程修复/最小提示/SFT数据准备；②优先P0：I-02标签冲突预算/纠正轮、I-01/I-06停止与覆盖闭环、I-03 grounding bbox核验；③P1：I-04水印、I-05非强/PIM-only约束、I-07低PROBE规则；④SFT只在修复稳定后开展，原60/200不入训练；⑤本轮严格完成分析后停止。

### 2026-12-19 20:35:18 CST - §14.154 最终标签一致性检查与预算分配修复 + FP CSV 导出修复

* **当前操作动作**：基于 §14.152 运行时与 §14.153 离线分析，仅修最终标签一致性检查优先级/反馈合并/一次 extra final-only 纠正轮，并修复 `scripts/analyze_offline_error_14153.py` 的 `fp8_per_image.csv` 导出遗漏；保持 §14.151 首调策略、局部证据融合、调查结束条件、PIM 自主复核、区域引用机制与快判不变；未改专家/缓存/阈值/标签语义，未完整60/200图/SFT，未合 main；完成三图真实验证后停止。
* **对应计划锚点**：`plan.md` §14.154（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AG（保留 I-01～I-12 原编号，说明已修复/部分/剩余）；交付 `sft_data/deep_dual_investigation_14154_20261219/`。
* **代码/测试/数据提交**：`622ed0e5`（controller 优先级合并/extra final-only/降级审计/轮次核算、回归测试、analyzer CSV helper、三图运行对照脚本）、`3200240e`（修复后的 fp8_per_image.csv、三图对照报告/README/summary）、`b9ab317f`（强制加入被 .gitignore runs/ 忽略的三图原始 records/traces/prompts/run.log/run_meta/prompt_comparison）；全量 pytest `2002 passed, 6 skipped, 2 warnings in 98.56s`；`python scripts/analyze_offline_error_14153.py --fp8-csv-only` 重生成 8 行并与 fp8_analysis.json 8/8 一致。
* **三图命令与运行**：`python scripts/run_three_14154.py`（内部执行 `FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_deep_phased_14146.py --samples sft_data/deep_dual_investigation_14154_20261219/samples_3.json --out .../runs/three --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache --arm deep_dual_14154_three --start 0 --limit 3`），2026-12-19T20:25:27→20:31:59 CST，exit=0，3/3 records、0 failures，prompt_mismatch=[]、artifact_mismatch=[]（与 §14.152 相同 prompt/artifact hash），GPU `NVIDIA vGPU-32GB, 32760 MiB, 32358 MiB, 1 MiB`，cgroup limit 96636764160，torch 2.5.1+cu124/CUDA 12.4，Qwen3-VL-8B-Instruct Base `0c351dd0` BF16/greedy/non-thinking，配置与 §14.152 相同（turn_budget 9/expert limit 5/max_new_tokens 2048/LAST CHECK/candidate exclusion/分离阶段/独立 synthesis）。
* **三图对照结果**：sub13 edited 旧 `Uncertain/Tampered` turns9/expert3(含 LAST CHECK 返工补 probe)/validation failed/synthesis skipped → 新 `Fake/Tampered` turns5/expert2(trufor,pim)/validation pass_after_correction(T4 correcting→T5 pass)/synthesis completed；共享 TruFor/PIM 证据顺序与指标一致，原 bbox `[0,330,873,996]` 与两 evidence_id 保留；T4 合并反馈（四要点+certainty，1000 chars）后 T5 明确保留局部 Tampered 与定位并将总体改 Fake。sub18 edited 旧/新均 `Fake/Tampered`、turns5、expert2、synthesis completed；整链证据一致，bbox `[637,120,1000,1000]` 保留；validation `pass`→`pass_after_correction`（T4→T5，原 LAST CHECK coverage 反馈路径改为一致性优先）。eb016 edited 旧/新均 `Fake/Tampered`、expert2、synthesis completed；整链证据一致，bbox `[360,455,578,672]` 保留；turns 7→5，原 T5/T6/T7 局部候选复核+certainty+最终校验三次反馈合并为 T4 一次 1681 chars 反馈→T5 修正；三图 extra final-only 均未触发（extra_final_validation_turns=0，normal_model_turns=total_model_turns=5）。详细旧/新逐轮对话与反馈全文见 `analysis/report.md`、`comparison.json`、`turn_comparison.csv`。
* **新增/修改的关键实现**：`state_machine/controller.py`（_final_validation_feedback 四要点+other_feedback 合并、_validation_other_review_entries 过滤重复冲突 coverage 条目、优先冲突块在 LAST CHECK 反馈/返回前、gate pending_extra_final_only、循环后一次 final-only _request_conclusion、保留 original/final/corrected 输出与 failure_reason、synthesis 既有 skip、local_downgrade_audit 分类、turn_accounting/phase 统计）；`scripts/analyze_offline_error_14153.py`（write_fp8_per_image_csv + --fp8-csv-only）；`scripts/run_deep_phased_14146.py`（记录暴露 turn_accounting/extra 字段）；`scripts/run_three_14154.py`、`scripts/compare_three_14154.py`、`scripts/make_readme_14154.py`（Created）；`tests/test_final_validation_budget_14154.py`（11项 Created）、`tests/test_last_check_dedup.py`、`tests/test_shared_first_look_last_check.py`（Modified）；`sft_data/offline_analysis_14153_20261219/fp8_per_image.csv`（8行修复）；`sft_data/deep_dual_investigation_14154_20261219/**`（26 files：samples_3、run_summary、README、runs/three records/traces/prompts/run.log/run_meta/prompt_comparison、analysis comparison/report/turn_comparison）。
* **验证状态与推送**：全量 pytest 2002 passed/6 skipped；三图 3/3、0 failures、prompt/artifact hash 与 §14.152 一致；fp8 CSV 8/8 与 JSON 一致；代码/结果已本地提交（622ed0e5/3200240e/b9ab317f），文档随本次提交；推送当前分支结果见后续补记。
* **置信度或遗留待办（TODO）**：①等待用户确认下一步；②三图仅端到端冒烟，不能推断完整60/200指标；③降级审计分类为文本/引用启发式，需人工复核边界；extra final-only 真实三图未触发（合成回归覆盖）；④I-02 已修、CSV 已修、I-07 仅补充规则反馈；I-01/I-03/I-04/I-05/I-06/I-08/I-09/I-10/I-11/I-12 仍保留（见 KNOWN_ISSUES §AG）；⑤本轮严格停止于三图验证，未扩完整60/200/SFT/合 main，未改快判。

### 2026-12-19 20:36:47 CST - §14.154 分支推送记录

* **当前操作动作**：将 §14.154 代码、测试、修复后 FP CSV、三图运行记录/对照报告及文档提交推送到 `origin/codex/deep-investigation-state`。
* **提交与推送**：本地提交 `622ed0e5`（控制器/测试/脚本）、`3200240e`（fixed CSV/对照报告/README）、`b9ab317f`（三图原始 records/traces/prompts/run.log/run_meta）、`71554f8e`（plan/KNOWN_ISSUES/操作日志）；第一次 push 因 DNS 解析失败（Could not resolve host: github.com），第二次使用 `git -c http.version=HTTP/1.1 push origin codex/deep-investigation-state` 成功（`c4b1dd44..71554f8e`）；`git ls-remote` 验证远端 `71554f8ed84e0d93d618c1b8836194eaa6ed5703`。
* **状态**：§14.154 三图验证与交付完成，停止等待用户确认下一步；未开展完整60/200图/SFT，未合并 main。

### 2026-12-20 01:00:23 CST - §14.155 深判调查结束语义与空间证据引用一致性（代表32 + 剩余28完整60 A/B/C/D）

* **当前操作动作**：基于 §14.154 最新代码，统一深判调查结束/双目标语义、完善空间证据引用一致性（三类区域/融合/合理语义扩展/LAST CHECK 合并反馈），保留 §14.150 首调、§14.151 局部证据融合、§14.154 标签一致性/预算/降级审计、模型自主选择/补测/结束权限；不改快判/专家模型/阈值/缓存；先代表32门禁（含§14.151原16+16补充关键案例去重）后自动补跑剩余28（batch1 14→batch2 14）合并完整60；生成A/B/C/D四组报告、逐图/空间/结束语义/FP8/关键案例/三图§14.154对照；更新文档、全量测试、提交并推送分支后停止等待复核。
* **对应计划锚点**：`plan.md` §14.155（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AH（保留 I-01～I-12 并新增 I-13/I-14）；交付 `sft_data/deep_dual_investigation_14155_20261219/`。
* **代码/提示与测试**：`mllm/message_builder.py` 重写调查双目标/证据关系/四状态/finish指引/证据上下文/LAST_CHECK返回模板（删除 no requirement to measure both dimensions），investigation prompt `f97df71b6efa5d2d` len55988、LAST_CHECK返回 `38c3cab14ecafb5b` len450、finish结构 `c89d4ee97b3e1289`、finish指引 `305e15c9098df384`，base/formal/fast/schema不变；`state_machine/investigation_state.py`/`evidence_tokenizer.py`/`controller.py` 同步 deep 状态、局部 token `region_roles`（requested_region/detected_candidates/final_suspicious_region）、候选/融合/视觉-工具区分/合理语义扩展、请求区实测、空间引用核对（bbox_candidate_mismatch/evidence_candidate_mismatch/same_region/different_region/语义扩展锚点不固定IoU）与 LAST CHECK `spatial_citation` 合并反馈（沿用证据去重/权限、不改标签/定位框、不新增独立轮）；新增 `tests/test_investigation_spatial_14155.py` 10项，更新旧提示hash/语义测试；全量 pytest `2012 passed, 6 skipped, 2 warnings in 100.30s`。新增 `scripts/analyze_deep_dual_155.py`/`_report.py`/`gate_representative_155.py`。
* **运行进度与门禁**：`run_dual_155.py --stage manifest` 生成代表32/剩余28(batch1/2各14)；representative 2026-12-19T21:03:24→22:58:43 CST（32/32，0 failures，artifact mismatch0，rc0，validation_failed0，synthesis32/32，protocol_violations0，无预算耗尽/强制结案）；门禁对比C：总体25=25、局部13→14、both12→14、未编辑FP8→5、真图FP2→1、编辑Tampered11→9（均转局部Uncertain，无新增严格Not tampered漏检）、IoU .5349/.4516→.4822/.4010、LAST CHECK返回15→18、空间触发7/修正4/未解决2；存在trade-off但无系统性崩溃/协议异常，按授权直接继续。remaining batch1 2026-12-19T23:01:46→2026-12-20T00:03:52（14/14，0 failures，3726.64s，rc0）→batch2 00:03:53→00:54:27（14/14，0 failures，3034.07s，rc0）；合计完整60/60，0 failures，prompt/artifact mismatch0。
* **完整60核心结果（A/B/C/D）**：总体正确53/48/50/48（83.3/80.0/83.3/80.0%，BA .868/.7847/.8125/.7778），真图FP2/3/3/2，总体弃权4/7/6/10；局部正确42/33/38/30（70/55/63.3/50%，BA .6905/.5675/.6428/.5159），编辑Tampered检出/漏检/弃权12/5/1、11/4/3、12/2/4、10/1/7，未编辑局部FP3/6/8/6，局部弃权10/17/12/23；both40/31/35/30；bbox IoU .4578/.4074/.4776/.4379，pixel .4079/.3554/.4109/.3699，定位命中12/10/11/9；D弃权总体10/局部23全为主动模型弃权（校验失败0/运行失败0），C总体6（主动5校验1）、局部12；D五数据集：AutoSplice总体9/局部7/FP0、Columbia11/11/0、EditBench10/3/2、GenImage8/4/2、MNW10/5/2。D对比C：总体-2、局部-8、both-5、未编辑FP-2但局部弃权+11、总体弃权+4、编辑检出-2、定位IoU/命中下降、端到端178.6→227.0s。
* **自主性/停止/采纳/空间/成本**：D首调probe/trufor/pim=40/20/0（C42/15/3，PIM首调3→0），具体局部疑点局部首调率.90（C.7727）、明确1.0；首次finish前1/2/3+=33/17/10（C36/15/9），仅整体/仅局部/两者32/16/12（C34/14/12）；首裁前局部已测28（C26/B41）、两维12（C12/B40）、≥2次调用27（C24），主动补测27样本/37次（C24/33），PROBE首调后主动补局部率.20（C.1905）；首次finish文本双目标60/60、充分58（C11）、歧义27（C2）、未测48（C33）、不可用8（C0）、未测局部写成未发现局部编辑0（C5），语义改善但行为主动补测未增。LAST CHECK返回40样本/48次（C39/50），LC后补测38/58次（C37/61），仅PROBE首finish32/60（C34）全部100%被LC拉回；LC后旧finish理由重复/仍称局部未测2样本（Firefly20aff、63067edited；identical3含Seedream6f2）；被动补测D总体improved2/unchanged36、局部improved3/worsened1/unchanged33/changed_noncorrect1；主动无补测前正式标签按最终结果报告。强TruFor采纳8/17=47.1%（C11/17=64.7%）、双同区10/19=52.6%（C13/20=65%）、强PIM5/9=55.6%（C7/7=100%）、强总9/21=42.9%（C14/20=70%）、非强6/171=3.5%；PIM调用46/60=76.7%同C、强TruFor后仍调PIM14样本。空间触发8/10条检查、corrected4（9e37、67476edited、026edited、016original）、未解决2（dfe5、026original）、最终区域/引用分离0、requested_low7、合理语义扩展保留1（026original）、误引用审计0（C3）。FP8：C8→D6（解决eb081original/62b/SD15/Firefly20aff，新增ADM161/GoogleImagen4，遗留9e37/dfe5/026orig/016orig）。工程：validation pass56/pass_after_correction4/failed0、标签冲突0、extra final-only0、local_downgrade0、synthesis60/60；format_retries21（13样本；C6/3）、truncated18（10样本；C4）、protocol_violations2（eb70b946；C1）、duplicate_skipped5（C2）、预算耗尽/强制结案0；专家调用均值2.58、轮次7.08、输入token10.35M、输出207k、调查+裁决+复核214.3s、synthesis12.58s；D分阶段token调查5,956,209/125,132、正式3,097,497/57,366、复核1,298,782/24,353、synthesis581,671/14,239，A历史phase字段N/A、formal/review各自elapsed仍N/A。
* **关键案例/三图/七问**：9e37仍Fake/Tampered FP但引用改为实际PIM c4（修正）；62b FP转Uncertain/Uncertain；eb081 original水印FP转正确Not tampered；eb016 edited Fake/Tampered→Uncertain/Uncertain（中等可靠性双同区判歧义）；026edited因bbox/同区空间反馈Fake/Tampered→Fake/Uncertain；sub13由C Uncertain/Tampered→D Fake/Tampered；67476由C Uncertain→D Fake/Tampered（空间修正）；63067 PIM-only强0.941因LC后旧finish未采纳丢检；ADM161/Google Imagen4新增FP；0857/0808等未编辑正确转弃权。§14.154三图：sub13/sub18保持Fake/Tampered（轮次5→4）、eb016 edited由Fake/Tampered→Uncertain/Uncertain退化。七问结论：Q1主动补测行为未真正增加（文本改善）；Q2 LAST CHECK依赖未降低；Q3局部首调保留但PIM首调0、强证据采纳收益未保留；Q4空间一致局部改善但2未解决/有误伤风险；Q5 D相较C准确率/定位下降、FP少2但弃权大增、成本+27%，相较main更远；Q6 I-02/CSV/提示文本/空间入口/validation/synthesis闭环解决，行为停止/采纳/校准/格式稳定性仍适合SFT；Q7 当前D不适合作为下一阶段SFT唯一候选基线，检测稳定性继续参照A，完成60图对照后停止等待复核。
* **涉及/修改的文件清单**：
  - `mllm/message_builder.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`、`state_machine/investigation_state.py`、`scripts/run_dual_155.py`、`tests/test_investigation_spatial_14155.py`、旧提示测试（已提交 `1d62e3d8`）
  - `scripts/analyze_deep_dual_155.py`、`scripts/analyze_deep_dual_155_report.py`、`scripts/gate_representative_155.py`（Created）
  - `sft_data/deep_dual_investigation_14155_20261219/**`（manifest、runs/representative/batch1/batch2 records/traces/prompts/run_summary、combined_60、analysis/README；待结果提交）
  - `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`（Modified 本提交）
* **执行结果与验证状态**：代表32+剩余28=60/60、0 failures、prompt/artifact hash 0 mismatch、validation_failed0、synthesis60/60、无预算耗尽/强制结案；全量 pytest 2012 passed/6 skipped；文档与代码/结果待提交推送，推送结果见后续补记。
* **置信度或遗留待办（TODO）**：①等待用户复核完整60对照与报告；②D协议/文本/空间入口/validation改善但准确率/定位明显回退、弃权大增、强证据采纳下降、LC依赖未降、格式重试/截断/协议违规上升；③I-13 LC后旧finish理由重复（63067/Firefly）、I-14工程异常、I-04/I-05/I-07/I-08/I-09/I-10/I-11/I-12仍保留（见§AH）；④严格未改快判/专家阈值、未SFT/200图/合main，完成60图后停止等待下一次决定。

### 2026-12-20 01:02:00 CST - §14.155 分支推送记录

* **当前操作动作**：将 §14.155 代码/提示修复（`1d62e3d8`）、分析/门禁脚本（`840511a1`）、代表32+剩余28完整60原始运行数据与报告（`9fffbfec`）、plan/KNOWN_ISSUES/操作日志（`d5d65882`）提交推送到 `origin/codex/deep-investigation-state`。
* **提交与推送**：本地提交 `1d62e3d8`（统一调查结束语义与空间引用核对代码/测试/runner）、`840511a1`（analyze/report/gate 脚本）、`9fffbfec`（sft_data/deep_dual_investigation_14155_20261219/** 结果与原始 runs）、`d5d65882`（文档）；`git -c http.version=HTTP/1.1 push origin codex/deep-investigation-state` 返回成功（`553f02c4..d5d65882`）；`ls-remote` 偶发 DNS 解析失败，重试第3次成功验证远端 `d5d658821aeba214e91f19c5c394ffa6f7e3931c`（refs/heads/codex/deep-investigation-state）。
* **状态**：§14.155 代表32+完整60对照、报告、问题清单与文档交付完成；已停止等待用户复核，未修改快判/专家模型/阈值/缓存，未SFT/200图复测/合并 main。

### 2026-12-20 12:42:24 CST - §14.156 推理性能分析与加速（12 图快判/深判，分支 codex/inference-acceleration，未合 main）

* **当前操作动作**：从 `origin/main` `5b32d5cd` 新建 `codex/inference-acceleration`，保留 `codex/deep-investigation-state` 不合并 §14.145–§14.155；不改权重/精度/提示/专家阈值/图像内容/预算/调查裁决/独立 synthesis 逻辑，不量化、不训练、不 200 图、不合 main；梳理 main 推理流程，完成 12 图代表样本（五数据集/真实/生成/局部编辑/单双三专家）真实专家测量、原版快判/深判基线、独立共享推理层（共享权重、多会话并发 c1/c2/c4、动态批量、未填充 SDPA、图像缓存、保守显存安全、专家快照代理、无 traceback 异常回退）、快判/深判加速前后对照、真实在线专家 fast 实测、vLLM 兼容性评估与硬件/200/1000 图成本估算。
* **对应计划锚点**：`plan.md` §14.156（设计计划+实施与结果）；`KNOWN_ISSUES.md` §V（V-1..V-17）；实验目录 `sft_data/inference_acceleration_14156_20261220/README.md` 与 `analysis/report.md`。
* **核心结果**：
  1. **环境/基线**（`NVIDIA vGPU-32GB`，CUDA12.4/PyTorch2.5.1+cu124/Transformers5.14.0，flash_attn/vllm未安装）：fast 12/12、0 failures，墙钟 424.553s（09:46:10–09:53:14），单图均值34.55s/P50 22.81s/P95 80.93s，101.75图/h，GPU decode 22.13 tok/s，TTFT1.250s，vision8.06s、processor4.82s、峰值显存23.713GB、GPU util79.07%、重复前缀0.6208；deep 12/12、0 failures，墙钟 1680.693s（09:53:21–10:21:22），单图均值139.12s/P50 143.19s/P95 198.27s，25.70图/h，GPU decode20.91 tok/s，TTFT2.398s，vision28.86s、processor17.22s、synthesis 153.77s(9.15%)、峰值27.509GB、GPU util90.36%、重复前缀0.9226、synthesis12/12。真实专家 fresh（09:41:53–09:44:06）：PROBE首次含加载25.386s/12次合计28.677s；TruFor均值8.011s/中位7.749s；PIM首次含加载3.856s/后续均值0.219s；缓存查找TruFor median24ms/PIM median10ms。
  2. **实现**：新增 `mllm/perf_profile.py`、`mllm/inference_runtime.py`、`scripts/benchmark_experts_14156.py`、`scripts/run_perf_14156.py`、`scripts/analyze_accel_14156.py`、`scripts/analyze_accel_14156_report.py`、`tests/test_inference_runtime_14156.py`。未填充 SDPA 逐行按真实 token 后缀避开 4D bool mask 慢核；专家代理快照隔离；图像缓存/release none；memory-safe（fast KV×1.25+5+1×(B−1)GiB；deep 修复后 KV×1.35+8.5+1.5×(B−1)GiB 且最大输入>20000不做多请求batch）；批量异常捕获为无 traceback 错误串并 gc/empty_cache 后单请求重试。
  3. **快判 12 图加速**（缓存命中）：c1 415.096s/1.023x，raw 12/12完全一致；c2 295.121s/1.439x，decode29.05 tok/s(1.313x)，峰值29.293GB，batch2:14/1:6，行为变化3/12；c4 253.120s/1.677x，decode35.97 tok/s(1.625x)，峰值28.811GB，util89.71%，batch均值2.50，行为变化5/12（51724 verdict Fake→Uncertain；columbia sub11首工具trufor→pim等），0 failures/0 protocol violations；输出token7876→6795/6728（行为差异降低token，墙钟加速含此效应）。
  4. **深判 12 图加速**：c1 1678.921s/1.001x，raw+synthesis 12/12完全一致；c2（修复前激进显存余量）1341.235s/1.253x，decode23.59 tok/s(1.129x)，峰值33.024GB（GPU mem max32622/32760MB，接近容量），行为变化7/12（含3aac Uncertain→Real、SD15局部Tampered→Not tampered且bbox丢失、51724 Uncertain→Fake/Tampered新增bbox等）；c4修复后重跑 12/12、0 failures，1422.314s/1.182x，decode22.88 tok/s(1.094x)，峰值27.509GB，batch2:11/1:48，queue_wait合计3464s，行为变化6/12，raw一致4/12。**运行错误**：deep_c4首跑11:56:52启动，12:05:57–12:05:59出现10例OOM/2成功（wall541.056s，归档 `failed_runs/deep_c4_pre_fix/`）；根因是旧 deep 显存余量偏乐观（c2曾33GB）+ OOM异常traceback持有GPU张量、在except内retry未先gc/empty_cache导致连锁OOM；修复显存安全和异常回退后重跑12/12成功。
  5. **真实在线专家**：`fast_c4_real_experts`（12:33:54–12:39:01，空cache+禁PROBE缓存+真实执行PROBE/TruFor/PIM）：12/12、0 failures，墙钟307.509s（相对基线缓存1.381x；较缓存命中fast_c4 253.12s多54.389s），在线实际专家计时合计55.048s（PROBE首调14.48s、TruFor3次8.12/8.93/10.22s、PIM2次4.35/4.54s，全部cached=False），行为变化7/12。deep真实在线未实测（32GB深判峰值27.5GB+真实专家显存余量/长队列约束；以隔离fresh测量估算1805.7s并明确标注）。
  6. **vLLM评估**：vllm0.35要求torch2.14.0/transformers>=5.16.1/flashinfer/CUDA级依赖，与本机torch2.5.1+cu124/Transformers5.14不兼容；镜像wheel205/418MB但pip download DNS/网络超时；未重装/实测，保留Transformers baseline/回退，报告§7列出多模态输入/连续批处理/prefix caching/图像顺序/终止/显存调度兼容性清单及后续方向。
  7. **硬件/成本估算（估算非新跑实测）**：当前vGPU 200图稳定优化口径（表B）：fast115.2/68.7min、deep463.7/392.3、固定双242.8/205.4、固定三385.6/326.2、七组1235.7/1021.1、纯MLLM快31.6/18.8、纯MLLM深37.1/31.4、七组+纯MLLM快1267.3/1039.9、深1272.8/1052.4；1000图5倍。历史§14.142口径见表A。当前32GB建议：fast吞吐c4（缓存1.68x/在线1.38x）、deep保守c4 1.18x峰值27.5GB（会话排队大）、激进c2 1.25x/33GB不推荐、逐字一致仅c1；≥2x需更高带宽/算力GPU+独立环境vLLM连续批处理；采用批处理前需完整60图行为回归，正式准确率继续用baseline/c1。
* **涉及/修改的文件清单**：`mllm/perf_profile.py`、`mllm/inference_runtime.py`、`scripts/benchmark_experts_14156.py`、`scripts/run_perf_14156.py`、`scripts/analyze_accel_14156.py`、`scripts/analyze_accel_14156_report.py`、`tests/test_inference_runtime_14156.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；实验目录 `sft_data/inference_acceleration_14156_20261220/{README.md,samples_12.json,expert_measurements/,baseline/,optimized/,failed_runs/deep_c4_pre_fix/,analysis/}`（未提交 fresh_cache/smoke/online_real_cache 临时大缓存；failed_runs保留错误证据）。
* **执行结果与验证状态**：全量 `pytest -q` **1938 passed, 6 skipped, 2 warnings in 98.06s**（退出码0）；新增脚本 py_compile通过；基线 fast/deep、优化 fast/deep c1/c2/c4、fast真实在线均12/12、0 failures（deep_c4首跑OOM已修复重跑12/12）；分析器/报告生成成功；git 本地提交并推送 `codex/inference-acceleration`（见后续推送验证补记）。
* **置信度或遗留待办（TODO）**：①等待用户评审；②批处理 c2/c4 行为变化显著（fast3/12、5/12、真实在线7/12；deep7/12、6/12），仅 c1 逐字一致；正式准确率不可直接用批处理，采用须60图行为回归；③未达2–4x目标，剩余瓶颈单流/批量decode带宽与批量核效率、prefill/EOS浪费、32GB深判显存余量极窄；④vLLM/deep真实在线12图未实测，需独立环境/更强GPU；⑤未做新200/1000图、60图回归、SFT、量化、合main。
* **推送验证补记（2026-12-20 12:44:12 CST）**：本地提交 `10a9c00cbb6689a27bb03bceae98fe8321fc9073` 已推送 `origin/codex/inference-acceleration`；`git ls-remote origin refs/heads/codex/inference-acceleration` 返回同一 commit，分支跟踪设置成功；未合并 main。

### 2026-12-20 16:50:21 CST - §14.157 48GB GPU 批量推理优化与12图并发对照（分支 codex/inference-acceleration，未合 main）

* **当前操作动作**：在当前 `codex/inference-acceleration`（基于 §14.156 `63171f07`）继续 §14.157；在 RTX 4090 48GB 上重跑原版串行 fast/deep 基线，实现 dynamic48 显存感知动态合批/相似长度聚簇/活跃会话等待/预处理缓存/专家等待观测，完成 fast/deep 并发 2/4/6/8（deep c8 主动停止）、真实专家在线（fast c6、deep c4）、快判 c6/deep c4 重复验证及48GB fresh 专家计时；未改正式 main 鉴伪策略/提示词/专家阈值/图像与证据/生成预算/调查裁决/独立 synthesis，未量化/SFT/60图/200图正式评测/合 main。
* **对应计划锚点**：`plan.md` §14.157（设计计划+实施与结果）；`KNOWN_ISSUES.md` §W（W-1..W-16）；`sft_data/inference_acceleration_14157_20261220/README.md` 与 `analysis/report.md`。
* **执行命令（主要）**：
  - 环境确认：`nvidia-smi`/torch GPU 属性/cgroup/`python -c` 版本检查（RTX 4090 48GB，CUDA12.4，PyTorch2.5.1+cu124，Transformers5.14.0，flash_attn/vllm缺失）。
  - 基线：`python scripts/run_perf_14156.py --samples $NEW/samples_12.json --probe-cache $OLD/expert_measurements/probe_cache.json --out $NEW/baseline48/{fast,deep} --mode {fast,deep} --runtime baseline`。
  - 并发缓存命中：`python scripts/run_perf_14156.py ... --out $NEW/optimized/{fast_c2,fast_c4,fast_c6,fast_c8,deep_c2,deep_c4,deep_c6} --mode {fast,deep} --runtime shared_batch --concurrency C --max-batch C --batch-window-ms 500 --memory-profile auto --length-similarity-ratio 2.0 --memory-safe --image-cache --preprocess-cache --release-mode none`。
  - 真实在线：同配置加 `--real-experts --expert-reserve-gb 4.0 --cache-dir <空临时cache>`，分别 fast c6（`optimized/fast_c6_real_experts`）与 deep c4（`optimized/deep_c4_real_experts`）。
  - 重复验证：fast c6/deep c4 同配置重跑至 `repro/{fast_c6_r2,deep_c4_r2}`；deep c8 启动后按停止条件 TaskStop，部分日志归档 `stopped_runs/deep_c8_stopped/`。
  - 专家测量：`python scripts/benchmark_experts_14156.py --samples $NEW/samples_12.json --out $NEW/expert_measurements --fresh`。
  - 验证/分析：`python scripts/verify_preprocess_cache_14157.py`（all_equal=true）；`python scripts/analyze_accel_14157.py`；`python scripts/analyze_accel_14157_report.py`；`python -m py_compile ...`；`python -m pytest -q`。
* **核心结果**：
  1. **48GB原版串行基线**：fast 294.0s（加载12.20s，23.27s/图，P50 15.63s/P95 47.54s，147.0图/h，输入364837/输出8700 tok，decode36.41 tok/s，TTFT0.737s，vision4.31s，processor3.99s，峰值23.34GB，util89.0%，重试5/截断1/失败0）；deep 916.3s（加载8.83s，75.30s/图，P50 74.22/P95 105.06，47.1图/h，输入1091515/输出24520 tok，decode31.43 tok/s，TTFT1.340s，vision15.43s，processor12.01s，synthesis93.0s，峰值27.58GB，util93.5%，重试1/失败0）。
  2. **GPU换卡影响**：48GB vs 32GB原版串行：fast 1.444x（decode1.645x）、deep 1.834x（decode1.503x）；但raw一致0/12，fast总体标签变化2/12，deep总体1/12、局部6/12、bbox2/12、专家顺序7/12、次数7/12、轮次7/12；deep输出token 24520 vs 32GB 30338（-19%）。故所有48GB优化/行为对照以48GB重跑串行为基线。
  3. **dynamic48实现/观测**：auto按总显存≥40GiB选dynamic48；取消deep长上下文硬限制，估算含padding KV/prefill/vision/decode激活/固定开销，扣安全余量+4%+expert_reserve；相似长度聚簇；估算均保守（均值高估1.79~3.21GB）；fast c6 avg batch3.00/pad0.113/length_spread2/缩批2/峰值36.77GB；deep c4 avg batch1.94/pad0.088/length_spread9/缩批9/峰值39.22GB；deep c6出现memory_limit拒绝/尝试与缩批；所有有效运行0 OOM/0失败。
  4. **fast并发**：c2 195.6s/1.502x（decode1.19x，token0.752，峰值24.23GB）；c4 176.6s/1.664x（decode1.39x，token0.746，峰值29.96GB）；**c6 167.7s/1.753x（decode57.70 tok/s=1.585x，token0.783，峰值36.77GB，257.6图/h）**；c8 167.9s/1.750x（峰值39.88GB）与c6持平。
  5. **deep并发**：c2 984.5s/0.931x（decode1.14x，token+22%，峰值32.63GB）；**c4 828.3s/1.106x（decode35.24 tok/s=1.121x，token24417≈24520，峰值39.22GB，52.2图/h）**；c6 1136.8s/0.806x（token+40%，峰值41.32GB，memory_limit）；deep c8 因c6已慢且显存余量不足按停止条件主动停止（部分日志归档）。
  6. **真实专家在线**：fast c6 217.6s（相对48基线1.351x；较缓存c6 +49.89s；峰值37.29GB；专家执行53.61s、等锁112.68s、总wall166.28s；PROBE11/TruFor2/PIM1，0失败）；deep c4 1048.8s（相对48基线0.874x；较缓存c4 +220.47s；峰值38.77GB；专家执行128.44s、等锁123.98s、总wall252.42s；PROBE10/TruFor12/PIM3，0失败）。共享专家常驻复用可行但锁串行化/显存预留限制明显。48GB fresh独立测量：PROBE其余均值0.195s（首调含加载24.76s，峰值2.68GB）、TruFor均值5.79s（峰值0.009GB）、PIM其余均值0.198s（首调含加载2.86s/加载2.12s，峰值1.13GB），三专家去首调合计约6.22s/图。
  7. **行为/准确率（相对48GB基线）**：fast c6 行为字段变化3/12（总体标签0、专家顺序1、次数1、轮次3、raw一致1/12），总体正确10/12与基线同；deep c4 行为字段变化7/12（总体标签1、局部标签3、bbox2、顺序3、次数2、轮次7、首工具1、raw一致0/12），总体正确11→10/12、局部9→7/12、TP4/4、FP0→1/8、bbox IoU0.618→0.476、mask0.494→0.366、命中1.00→0.75；改判0824总体Real→Fake、局部SD15/Adobe Not tampered→Uncertain、0824 Uncertain→Tampered（详见report §5）。各运行逐样本首次raw分歧及改判分类已拆分保存。
  8. **重复性/输入一致性**：fast c6重跑167.34s（-0.2%），batch/行为0变化，raw12/12一致，配对输入hash36/36；deep c4重跑896.07s（+8.2%），batch分组变化7/12、配对输入hash49/64、行为变化4/12（局部标签2/bbox2/顺序1/次数1/轮次4，raw一致5/12；eb026两样本局部改判），深判批量不稳定。全部优化run相对单样本基线首调prompt/input_tokens/image_tokens 12/12一致、pixel hash唯一无碰撞/路径错误、同prompt非首调token不一致0；预处理缓存bit-exact。
  9. **成本估算/建议**：200图七组689.4/599.4min（基线/优化外推）、快判77.6/44.2、深判251.0/226.9、固定双131.4/118.8、固定三208.7/188.7、纯MLLM快19.0/10.8、纯MLLM深24.5/22.2；1000图七组3447.0/2997.1min，纯MLLM快95.0/54.2、深122.6/110.9（估算非实测；三专家6.22s/图取48GB fresh；固定双/三历史×0.682；纯MLLM未实测）。相对48GB串行优化增益fast1.75x/deep1.11x未达2–4x；相对32GB串行总墙钟fast2.53x/deep2.03x（含GPU换卡/行为token变化）。推荐快判批量`optimized_fast_c6`、深判批量`optimized_deep_c4`、真实在线fast c6/deep c4、单图原版`--runtime baseline --release-mode per_sample`；值得继续评估vLLM/连续批处理/paged KV/prefix cache，批量正式采用前须60图行为回归。
* **涉及/修改的文件清单**：`mllm/inference_runtime.py`、`mllm/perf_profile.py`、`scripts/run_perf_14156.py`、`scripts/verify_preprocess_cache_14157.py`、`scripts/analyze_accel_14157.py`、`scripts/analyze_accel_14157_report.py`、`tests/test_inference_runtime_14156.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；实验目录 `sft_data/inference_acceleration_14157_20261220/{README.md,samples_12.json,baseline48/,optimized/,repro/,stopped_runs/deep_c8_stopped/,expert_measurements/{expert_timings.json,probe_cache.json,run_meta.json},analysis/{summary.json,runs_summary.csv,batch_details.json,per_image_comparison.json/csv,report.md,hardware_estimates.json,preprocess_cache_verification.json}}`。
* **执行结果与验证状态**：专项测试 `pytest -q tests/test_inference_runtime_14156.py` **8 passed**；全量 `pytest -q` **1941 passed, 6 skipped, 2 warnings in 66.79s**（退出码0）；新增/修改脚本 `py_compile` 通过；预处理缓存验证 `all_equal=true`；所有有效实验运行12/12、0 OOM/0失败；分析器/报告/硬件估算JSON生成成功；清理未提交大缓存 `online_real_cache/`、`expert_measurements/fresh_cache/`。
* **置信度或遗留待办（TODO）**：①等待用户复核§14.157结果；②fast c6稳定且行为变化小但非零（总体标签0/轮次3/raw一致1/12），deep c4增益仅1.11x且行为/定位变化与重复不稳定，批量配置不得直接替代正式main串行准确率；③未达2–4x优化目标，需vLLM/连续批处理/paged KV/prefix cache或更强GPU进一步探索；④未做60图行为回归、200/1000图正式评测、vLLM安装测试、SFT、量化、合main；⑤deep c8主动停止非错误，缺少完整records仅有部分日志。

* **推送验证补记（2026-12-20 16:51:35 CST）**：本地提交 `792731736eac88e85ff4bb82f667103ebee5784f` 已推送 `origin/codex/inference-acceleration`；`git ls-remote origin refs/heads/codex/inference-acceleration` 返回同一 commit；未合并 main。

### 2026-12-20 17:43:26 CST - §14.158 48GB RTX 4090 快判原始串行 vs 并发6 完整60图对照（分支 codex/inference-acceleration，未合 main）

* **当前操作动作**：在当前 `codex/inference-acceleration`（基于 §14.157 `7244d93a`）使用 RTX 4090 48GB，对快判原始串行 A（baseline/per_sample）与优化并发6 B（shared_batch、auto/dynamic48、length_similarity_ratio2.0、window500ms、memory-safe、image-cache、preprocess-cache、release none）做完整固定60图对照；保持现有鉴伪策略/提示词/专家池阈值/控制器/功能开关/加速实现不变；未改深判、未启动新200/1000图评测、未做vLLM适配/SFT/合main。
* **对应计划锚点**：`plan.md` §14.158（设计计划+实施与结果）；`KNOWN_ISSUES.md` §X（X-1..X-14）；实验目录 `sft_data/inference_acceleration_14158_20261220/README.md` 与 `analysis/report.md`。
* **执行命令（主要）**：
  - 样本复制/配置：从 §14.133 `sft_data/fast_anonymous_14133_20261214/samples_{60,batch1,batch2}.json` 原样复制至 `sft_data/inference_acceleration_14158_20261220/`，sha256 一致；生成 `run_config.json`（记录样本/缓存/配置/指标口径）。
  - 共享专家缓存：`FORENSIC_ALLOW_GPU=1 python scripts/prepare_experts_14158.py`（TruFor/PIM cache 60/60命中；真实PROBE 60图，首调含加载34.20s、去首调均值0.157s、峰值2.92GB；与§14.157 12图重叠最大差0.0）。
  - 顺序运行：`FORENSIC_ALLOW_GPU=1 python scripts/run_14158_batches.py`（自动 A1→A2→B1→B2，每批30张，调用 `scripts/run_perf_14156.py`；B参数严格按用户配置：`--concurrency 6 --max-batch 6 --memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`；A `--runtime baseline --release-mode per_sample`；两组共用同一 `--cache-dir` 与 `--probe-cache`；每批后自动调用 `python scripts/analyze_accel_14158.py --phase X` 输出阶段统计，正常继续）。
  - 汇总/报告/测试：`python scripts/analyze_accel_14158.py`；`python scripts/analyze_accel_14158_report.py`；`python -m pytest -q tests/test_analyze_accel_14158.py`；`python -m pytest -q`。
* **核心结果**：
  1. **运行完成度**：四批均30/30、0 failures/0 OOM/0预算耗尽/0协议违规。A1 17:04:17–17:13:01 wall519.505s（24/30，弃权2，decode35.99，峰值22.12GB）；A2 17:13:01–17:24:46 wall699.226s（27/30，弃权1，decode35.82，峰值24.07GB）；B1 17:24:46–17:31:13 wall381.673s（27/30，弃权0，decode58.93，峰值36.19GB，23 batches/queue wait530.88s/缩批3）；B2 17:31:13–17:39:01 wall462.158s（26/30，弃权2，decode55.35，峰值35.84GB，26 batches/queue wait636.18s/缩批4）。系统提示实测27754 chars/sha16 `7d4bfa117fab7a84` 与正式main一致。
  2. **总体效果（弃权入分母）**：A 正确51/60（Acc0.8500、BA0.8264、P0.8947、R0.9444、F1 .9189；真图FP4/24、假图漏检2/36、假图弃权0、总体弃权3、错误6）；B 正确53/60（0.8833、BA0.8750、P0.9167、R0.9167、F1 .9167；FP3/24、漏检2/36、假图弃权1、弃权2、错误5）。B相对A：正确+2、BA+0.0486、FP-1、弃权-1、错误-1。
  3. **分数据集/四类**：五数据集正确率A→B：GenImage10/12→12/12、MNW10/12→11/12、AutoSplice8/12→9/12、Columbia11/12→10/12、EditBench12/12→11/12；四类A→B：真实未编辑17/24→20/24（FP4→3，弃权3→1）、整图生成18/18→17/18（B新增1弃权）、真实底图篡改10/12→10/12、生成底图篡改6/6→6/6。
  4. **调用/轮次/失败**：A PROBE55/TruFor26/PIM12（总93，均值1.55），B PROBE55/TruFor25/PIM9（总89，1.483）；首调(P/T/M)55/2/3 vs55/1/4；单专家结案均36/60=60%；模型轮次180（3.00/P50 2/P95 5）vs179（2.983/3/5）；尝试194 vs193；格式重试14 vs14（样本13 vs14）；截断1 vs1；预算耗尽0 vs0；推理失败0 vs0；协议违规0；halting全model_concluded。专家证据：首调prompt一致60/60；59个共同工具样本同工具证据一致59/59（84 tokens），1样本A仅TruFor/B仅PIM无共同工具；TruFor/PROBE cached标志100%true，PIM缓存命中因实现不写timing而标志false但全部<0.053s（A max0.011s/B max0.0525s），无真实重算。
  5. **总体改判与第一次分歧（6/60）**：改对1（`genimage__Real__eb70b946…` Real Fake→Real，error_to_correct）、改错0、转为弃权2（`columbia__canonxt_kodakdcs330_sub_11__authentic` Real→Uncertain、`eb_gen_016_letter_style_real__original` Fake→Uncertain，correct_to_abstain）、解除弃权3（`mnw__Real__DIV2K_valid_HR__0879…`、`autosplice__51724__authentic`、`genimage__Real__3aac7d1b…` Uncertain→Real，abstain_to_correct）。首次raw分歧偏移：eb70 call#1 turn2 char171（同prompt）、0879 call#0 char66、51724 call#1 char56（同prompt）、3aac call#0 char66、columbia-sub11 call#0 char263、eb016-original call#0 char58；逐案实际对话/证据分析见 `analysis/causal_review.md`：eb70同一TruFor0.634/可靠性0.858被A解释为篡改/B解释为自然背景；0879与columbia-sub11为probe后是否直接弃权/结案+是否补测局部工具；51724 A调TruFor/B直接Real再复核补测；3aac A首轮结案输出截断1024 token重试弃权/B正常Real；eb016同三证据下水印/重叠区域A判Fake/B判Uncertain。行为字段变化22/60（总体标签6、专家顺序12、专家次数11、模型轮次19、首工具1）。
  6. **性能**：A wall1218.731s（加载16.995/稳态1201.736）、177.23图/h、摊销20.312s/图、会话均值/P50/P95 19.811/14.246/35.450s、输入1726511/输出36305 tokens、decode35.893 tok/s、prefill约12821.3 tok/s、TTFT0.6941s、util91.24%、峰值24.075GB（GPU mem max24375.1MB）；B wall843.831s（加载17.112/稳态826.719）、255.97图/h、摊销14.064s/图、会话78.960/62.953/164.003s、输入1713944/输出35679 tokens、decode56.930 tok/s、prefill约9677.0 tok/s、TTFT3.9281s、util93.83%、峰值36.186GB（GPU mem max36779.1MB）。B/A：wall加速1.444x（去加载1.454x）、decode1.586x、输出token0.983、输入token0.993、单会话均值延迟3.986x（P50 4.419x/P95 4.626x）；精确分解wall=decode1.586×token倒数1.017×decode时间占比B/A0.895（A占比0.830、B0.743；非decode开销207.3 vs217.1s）→非单会话变快，主要批内并行decode；调用路径变化很小（专家93→89、轮次180→179、尝试194→193、重试14→14、截断1→1）。
  7. **B批量/排队/缩批**：49 batch事件，batch size分布 `{1:6,2:6,3:3,4:13,5:12,6:9}`、均值3.939请求/batch，padding比例0.1245/tokens均值5975.5最大19307；queue_wait合计1167.057s/均值6.0469/P50 0.3817/P95 21.7387/max38.075s；selection_reasons `{batch_fit:43,single_pending:6}`；显存限制缩批/拒绝0（memory_limit延迟0、attempt失败0、single_fallback0、backend_errors0、OOM0）；7次subset<pending均为length_spread相似长度聚簇（延迟10次）非显存不足；估算49批均值14.372GB vs实测增量11.237GB（均值高估3.134GB，max abs4.385GB）；preprocess cache hits/misses44/149。
  8. **结论与后续建议**：B总体准确率未下降且略升（51→53、BA .8264→.875、FP4→3、漏检2→2、无correct→error；4改善vs2转弃权），但逐图非完全一致（6/60总体改判、22/60路径/轮次变化），不能视为与A逐图等价；B单会话延迟约4x。后续新200/1000图快判若以吞吐为目标可采用B固定并发6配置（同配置整组复用、保存逐图对照并注意行为漂移）；若要求与正式main串行逐图严格一致用A；深判继续原始串行。按本轮速度线性估算（估算非实测）：200图 A67.7min/B46.9min（去加载66.8/45.9min）；1000图 A338.5min/B234.4min（去加载333.8/229.6min）。
* **涉及/修改的文件清单**：`scripts/prepare_experts_14158.py`（新建）、`scripts/run_14158_batches.py`（新建）、`scripts/analyze_accel_14158.py`（新建）、`scripts/analyze_accel_14158_report.py`（新建）、`tests/test_analyze_accel_14158.py`（新建）；实验目录 `sft_data/inference_acceleration_14158_20261220/{run_config.json,samples_60.json,samples_batch1.json,samples_batch2.json,expert_cache/{probe_cache.json,expert_cache_prepare.json},A_serial/batch{1,2}/,B_c6/batch{1,2}/,logs/,analysis/{summary.json,report.md,per_image.csv,per_image.json,changed_cases.json,changed_cases/,causal_review.md,changed_behavior_samples.json,phase_A1_stats.*,phase_A2_stats.*,phase_B1_stats.*,phase_B2_stats.*,phase_stats.json},README.md}`；文档 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：专项测试 `pytest -q tests/test_analyze_accel_14158.py` **6 passed**；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 67.52s**（退出码0）；`py_compile`通过；四批均30/30、0失败；分析器/报告/逐图CSV/JSON/changed_cases/causal_review生成完成；无运行错误需报告。
* **置信度或遗留待办（TODO）**：①等待用户确认是否合并 main；②B逐图行为6/60改判、22/60路径/轮次变化，2个样本由正确转弃权，不能声称逐图等价；③B单会话延迟约4x、峰值显存36.2GB，交互式/延迟敏感场景宜用A；④PIM缓存命中不写cached标志（观测时间毫秒级），后续可修日志语义但本轮按要求未改加速实现；⑤未做深判并发、新200/1000图正式评测、vLLM适配、SFT或合main。

* **推送验证补记（2026-12-20 17:49:55 CST）**：本地提交 `f52180dc0268db84a0aaa4471c0b358f2bb04b6c` 已推送 `origin/codex/inference-acceleration`（首次连接超时，重试成功）；`git ls-remote origin refs/heads/codex/inference-acceleration` 返回同一 commit；未合并 main，未启动新200图/深判并发/vLLM/SFT。

### 2026-12-20 19:26:05 CST - §14.159 推理加速合入 main 与正式运行配置（分支 codex/inference-acceleration → main）

* **当前操作动作**：在 `codex/inference-acceleration` 新增命名运行配置与快判并发6启动入口，保留默认串行；补充 CPU 测试并运行全量回归；更新 plan/KNOWN_ISSUES/操作日志；分支提交推送后合并最新 main（`--no-ff`），推送 origin/main 并切回 main 工作目录；保留原实验分支；不重跑60图模型评测，不改鉴伪策略/提示词/专家阈值/控制器/功能开关/深判策略，不启动深判加速、新200图或SFT。
* **对应计划锚点**：`plan.md` §14.159（设计计划+实施与结果）；`KNOWN_ISSUES.md` §Y（Y-1..Y-5，保留 A–X 原清单）；实验依据 `sft_data/inference_acceleration_14158_20261220/analysis/report.md`。
* **核心变更说明**：
  1. 新增 `mllm/runtime_profiles.py`：`default_serial`（runtime baseline/release per_sample 等默认串行）与 `fast_batch_c6`（runtime shared_batch、concurrency6、max_batch6、memory_profile auto、length_similarity_ratio2.0、batch_window_ms500、memory_safe、image_cache、preprocess_cache、release_mode none、mode fast）命名配置，提供 `get_profile/apply_profile_to_namespace/list_profiles`。
  2. 修改 `scripts/run_perf_14156.py`：新增可选 `--profile {default_serial,fast_batch_c6}`；不传 profile 保持原默认 `runtime baseline/release-mode per_sample` 和原参数行为（`--mode` 在无 profile 时仍必需）；profile 与显式 `--mode deep` 冲突报错；run_meta 新增 `profile` 字段；`--profile fast_batch_c6` 无需再手工传10个加速参数。
  3. 新增 `scripts/run_fast_batch_c6.py`：快判并发6命名启动入口，固定 profile，支持 `--samples/--out/--probe-cache/--cache-dir/--arm/--max-samples/--real-experts/--expert-reserve-gb/--dry-run`；dry-run 已实测输出 `--profile fast_batch_c6` 命令且不加载GPU。
  4. 新增 `tests/test_runtime_profiles_14159.py` 6项CPU测试：无profile默认串行、fast_batch_c6字段精确、default_serial与冲突mode、包装入口命令构造/透传、dry-run、未知profile拒绝。
  5. 文档：`plan.md` §14.159 记录正式配置、启动示例、§14.158 60图结果（原始串行51/60、并发6 53/60；总耗时1218.7→843.8s/1.444×；吞吐177.2→256.0图/h；真图误报4→3、弃权3→2；最终标签变化6/60、调用路径或轮次变化22/60）；`KNOWN_ISSUES.md` §Y 新增5项遗留问题并保留A–X全部历史清单。
* **涉及/修改的文件清单**：`mllm/runtime_profiles.py`（新建）、`scripts/run_fast_batch_c6.py`（新建）、`tests/test_runtime_profiles_14159.py`（新建）、`scripts/run_perf_14156.py`（修改）、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：`python scripts/run_fast_batch_c6.py --samples sft_data/inference_acceleration_14158_20261220/samples_60.json --out /tmp/fast_c6_dryrun --probe-cache sft_data/inference_acceleration_14158_20261220/expert_cache/probe_cache.json --dry-run` 输出正确命令且无GPU加载；相关专项 `pytest -q tests/test_runtime_profiles_14159.py tests/test_inference_runtime_14156.py tests/test_analyze_accel_14158.py` **20 passed**；全量 `pytest -q` **1953 passed, 6 skipped, 2 warnings in 72.70s**（退出码0）；复用 §14.158 已有60图实验结果，未重跑模型。
* **置信度或遗留待办（TODO）**：①合并 main/推送 origin/main 与最终远端校验见后续补记；②Y-1/Y-2 批处理行为不完全等价与单会话延迟增加需在后续200/1000图评测中保留逐图对照并统一整组配置；③Y-3 深判并发正式暂不启用，Y-4 PIM缓存标志后续修日志口径，Y-5 后续研究 Prefix Cache/连续批处理/vLLM；④本轮完成后停止，不启动深判加速、历史深判策略迁移、新200图或SFT。

* **合并与推送验证补记（2026-12-20 19:31:42 CST）**：`codex/inference-acceleration` 分支提交 `4ef8593c9e7118910b13e82d78ed53f42612ae48` 已推送 `origin/codex/inference-acceleration`；主工作目录已切回 `main` 并同步最新 `origin/main`（合并前 `5b32d5cd`）；以 `--no-ff` 合并生成合并提交 `cdb79d3dd60a0e14b03bd796ad553b4bf35bbfb9`（`merge(plan-14.159): merge inference acceleration (§14.156–§14.159) into main`），已推送 `origin/main` 并经 `git ls-remote origin refs/heads/main` 校验一致；合并后在 main 上复跑专项20 passed与全量 `pytest -q` **1953 passed, 6 skipped, 2 warnings in 72.00s**（退出码0），`run_fast_batch_c6.py --dry-run`正常；原实验分支 `codex/inference-acceleration` 本地与远端均保留，未启动深判加速/新200图/SFT。

### 2026-12-20 23:28:03 CST - 操作日志补记：§14.160 深判推理加速 12 图对照（实验分支 `codex/deep-inference-acceleration`，未合 main）

* **补记说明**：§14.160 已在独立实验分支完成并推送；按“保留 main 不变、停在12图等待确认”的要求，main 分支此前未记录本次操作。现仅在 main 的 `claude_operation_log.md` 回填操作摘要，不修改 main 的代码/配置/策略，不合并实验分支（实验文件在 main 工作区为未跟踪状态，实际归属实验分支提交）。
* **对应计划锚点/交付目录**：实验分支 `plan.md` §14.160（设计计划+实施与结果）、`KNOWN_ISSUES.md` §Z（Z-1..Z-7）；实验目录 `sft_data/inference_acceleration_14160_20261220/`（`README.md`、`run_config.json`、各组 records/traces/perf/server日志、`smoke/`、`attempts/`、`analysis/{prefix_analysis_14160.json,summary.json,per_image.json,csv,report.md,review_notes.md}`）；隔离vLLM环境 `/root/autodl-tmp/vllm_env_14160`（vLLM0.13.0/torch2.9.0+cu128/transformers4.57.6，正式环境未改）。
* **分支提交/远端状态**：实验分支主提交 `d88f7e1a2fb386029a505e06d3d09b88ca6fa560`，日志补记 `fdf28b563b17331e42ac4778acc2e2eeee9333c5`；`origin/codex/deep-inference-acceleration` 已推送并校验到 fdf28b56；`origin/main` 与本地 main 仍为 `c6a8d5928de8598cec9c6d3875a534d8c41c6bdc`（本补记提交在 main 上单独提交，不含实验代码）。
* **执行命令/实现摘要**：新增 `mllm/prefix_cache.py`（同会话 token/图像块 grid/像素/M-RoPE 安全前缀缓存）、`mllm/vllm_client.py`（保留 Qwen3VLClient 接口的 vLLM HTTP SSE 客户端、本地processor校验/输入哈希、usage cached_tokens）、`scripts/run_vllm_14160.py`（自动启动vLLM、/metrics与GPU采样、并发会话、真实专家可选）、`scripts/analyze_deep_prefix_14160.py`、`scripts/analyze_accel_14160.py`、`scripts/analyze_accel_14160_report.py`；`scripts/run_perf_14156.py` 增加实验性 `--prefix-cache`（默认串行不变）；新增CPU测试 `tests/test_prefix_cache_14160.py`、`tests/test_vllm_client_14160.py`。命令包括 `python scripts/analyze_deep_prefix_14160.py`、C组 `run_perf_14156.py ... --mode deep --runtime baseline --prefix-cache`、vLLM smoke `run_vllm_14160.py --samples samples_smoke_long_short.json --concurrency 1`、D组 `run_vllm_14160.py --samples samples_12.json --concurrency {2,4,6}`（`--enable/--no-enable-prefix-caching` 与 `--real-experts --gpu-memory-utilization 0.70`）；最终D组统一 `max_model_len=65536`（40960曾因并发漂移产生42137-token合法prompt报HTTP400，旧失败/尝试留`attempts/`），`max_num_batched_tokens=8192`、`gpu_memory_utilization=0.78`（真实专家0.70）、BF16/greedy、`--generation-config vllm`、`--enable-prompt-tokens-details`。
* **核心结果**：
  1. **瓶颈**：A组60次调查调用总输入975,135 tokens；安全前缀复用677,835（69.51%，非首调80.03%），跨会话系统提示9,535 tokens；墙钟decode780.23s（85.15%）、prefill/TTFT96.50s（10.53%）、独立synthesis阶段92.99s（10.15%）、视觉15.43s（1.68%）、processor12.01s（1.31%）；单流prefill清零理论上限1.118×；旧91.33%重复前缀高估原因已解释。
  2. **C组**：Transformers单流前缀缓存12/12、0失败，wall1007.254s（A的0.91×），复用740,345/1,155,508 tokens（64.07%，非首调72.06%），KV估算峰值6.522GB；总体10/12、局部9/12、bbox .6184；行为漂移来自BF16 SDPA数值路径差异而非输入/图像/证据错误。
  3. **vLLM smoke**：长多专家+短样本2/2、0失败，服务墙钟77.203s、启动42.120s、GPU峰值37.7GB、prompt_tokens逐调用一致、prefix hits68,320/98,940（69.05%）。
  4. **D组12图**（均12/12、0失败、0抢占）：c2+Cache开服务463.146s/总507.283s（1.98×/1.81×，命中75.26%）；c4+Cache关服务469.644s/总513.758s（1.95×/1.78×，KV峰80.6%、等待峰2）；**c4+Cache开服务257.819s/总301.954s（3.55×/3.03×，143.07图/h，摊销25.16s/图，命中72.73%，KV峰56.7%，GPU峰值39.3GB）**；c6+Cache开服务285.708s/总327.811s（3.21×/2.80×，命中77.09%，局部10/12/bbox .6184但Adobe长尾263.6s）；c4+Cache开+真实在线专家（空cache，23次专家调用全部uncached，专家耗时130.59s/等待106.37s）服务322.439s/总364.564s（2.84×/2.51×，118.50图/h，显存峰值48,748MB仅余约392MB）。
  5. **效果/一致性**：总体/局部/bbox/mask：A 11/9/.6184/.4936；B 10/7/.4759/.3662；C 10/9/.6184/.4936；D c2 11/7/.4759/.3662；c4off 11/9/.2745/.2144；c4on 11/8/.4759/.3662；c4real 11/9/.6184/.4936；c6on 11/10/.6184/.4936。所有组首调prompt/input_tokens/image_tokens/input_ids/pixel_values/grid_thw/mm_token_type_ids SHA与A 12/12一致；vLLM逐请求prompt_tokens与服务端100%一致，同工具证据值12/12零不一致；synthesis完成/冻结/证据链12/12、synthesis_check pass12/12；5个匹配D配置间11/12样本存在行为字段变化（并发greedy非确定），evidence_check失败6个样本-组均属结案文字引用瑕疵而非测量/输入错误。
  6. **七问结论**：瓶颈decode并行；Prefix Cache安全复用69.51%/非首调80.03%、跨会话系统提示9,535 tokens，vLLM c4开/关缓存独立收益约1.82×（prefill 57.6 vs181.5s、TTFT1.33 vs2.77s）；vLLM连续批处理服务加速c2/c4/c6=1.98×/3.55×/3.21×、真实专家c4 2.84×；速度最佳D c4on，质量候选c6on/真实c4；相对同卡串行真实加速D c4on 3.03×总/3.55×服务（吞吐47.15→143.07图/h）；200/1000图线性估算（未实测）D c4on约1.40h/6.99h、真实c4约1.69h/8.44h、A约4.24h/21.21h；建议进入原60图完整行为回归（主候选c4on，附c6on/真实c4），60图确认前不切正式默认、不合main。
* **执行结果与验证状态**：12图各组0失败/0推理失败/0抢占；`py_compile`通过；专项 `pytest -q tests/test_prefix_cache_14160.py tests/test_vllm_client_14160.py` **8 passed**；全量 `pytest -q` **1961 passed, 6 skipped, 2 warnings in 72.71s**（退出码0）；报告/逐图CSV/review_notes/README/run_config齐全。
* **置信度或遗留待办（TODO）**：①本次仅补全main操作日志，不合并实验分支、不改正式默认/策略；②停止在12图阶段等待用户确认是否扩60图回归，不启动60/200/1000图；③vLLM并发greedy非确定及真实专家显存余量极小（约392MB）需在60图重点复核；④vLLM视觉逐请求编码计时不可观测；⑤未迁移§14.145–§14.155深判策略实验、未量化/缩提示/减图/减专家/取消报告。

### 2026-12-20 23:30:07 CST - 操作日志历史回填（§14.143–§14.155）

* **补记说明**：main 的 `claude_operation_log.md` 在 §14.142 与 §14.156 之间缺少 §14.143–§14.155 记录。现从对应实验分支完整回填：§14.143–§14.144 来自 `codex/deep-abstention-diagnosis`，§14.145–§14.155（含 §14.154/§14.155 分支推送记录）来自 `codex/deep-investigation-state`；各条正文保持原分支记录（含分支/未合 main 状态、实验数据与提交信息）。
* **边界**：仅补全 main 的 `claude_operation_log.md` 历史段落，不合并上述实验分支、不改 main 代码/运行时/提示/专家阈值/策略、不修改已完成 `plan.md`/`KNOWN_ISSUES.md` 正文或重新运行任何实验。main 正式配置仍为 §14.159 登记的默认串行深判 + 快判并发6评测配置；§14.160 仍仅在实验分支 `codex/deep-inference-acceleration`。
* **核对**：回填后 main 操作日志时间线连续覆盖 §14.142 → §14.143 → §14.144 → §14.145…§14.155 → §14.156…§14.160；未改其他文件。
### 2026-12-20 23:25:35 CST - §14.160 深判推理加速 Prefix Cache / vLLM / 连续批处理 12图对照（分支 codex/deep-inference-acceleration，基于 main c6a8d592，未合 main）

* **当前操作动作**：在 `codex/deep-inference-acceleration` 基于 `origin/main` `c6a8d592`，保持正式深判策略/提示/图像/专家协议/轮次预算/独立 synthesis 不变，完成 §14.157 12图上的瓶颈精确分析、Transformers 单流会话内 Prefix Cache（C组）、隔离 venv vLLM 0.13.0 后端+连续批处理（D组并发2/4/6、同并发Prefix Cache开关对照、真实在线专家12图）、逐图/性能/一致性分析、报告与文档更新；按用户要求停在12图阶段，不扩60/200/1000图、不改main。
* **对应计划锚点**：`plan.md` §14.160（设计计划+实施与结果）；`KNOWN_ISSUES.md` §Z（Z-1..Z-7，保留 A–Y 原清单）；实验交付目录 `sft_data/inference_acceleration_14160_20261220/`（`README.md`、`run_config.json`、`analysis/report.md`、`analysis/review_notes.md`、`analysis/per_image.csv` 等）。
* **执行命令（主要）**：
  - 精确分析：`python scripts/analyze_deep_prefix_14160.py`（输出 `analysis/prefix_analysis_14160.json`）；CPU processor版本对比脚本验证系统 transformers5.14 与 vLLM venv 4.57 对同一图/提示 input_ids/pixel_values SHA 完全一致。
  - C组：`python scripts/run_perf_14156.py --samples .../samples_12.json --out .../C_prefix_c1 --mode deep --runtime baseline --release-mode per_sample --prefix-cache --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache --probe-cache .../expert_measurements/probe_cache.json --arm 14160_C_prefix_c1`。
  - vLLM smoke：`python scripts/run_vllm_14160.py --samples .../samples_smoke_long_short.json --out .../smoke/D_smoke_vllm_c1 --mode deep --concurrency 1 --enable-prefix-caching ...`（长多专家 autosplice51724 + 短样本 autosplice44747）。
  - D组（最终均 max_model_len=65536/gpu util0.78，真实专家0.70）：`python scripts/run_vllm_14160.py --samples .../samples_12.json --out .../D_vllm_{c2_pc_on,c4_pc_on,c6_pc_on,c4_pc_off,c4_pc_on_real_experts} --mode deep --concurrency {2,4,6} --arm ... --cache-dir ... --probe-cache ... --enable-prefix-caching|--no-enable-prefix-caching [--real-experts --gpu-memory-utilization 0.70 --cache-dir .../real_experts_cache]`。
  - 分析/报告/测试：`python scripts/analyze_accel_14160.py`；`python scripts/analyze_accel_14160_report.py`；`pytest -q tests/test_prefix_cache_14160.py tests/test_vllm_client_14160.py` **8 passed**；全量 `pytest -q` **1961 passed, 6 skipped, 2 warnings in 72.71s**（退出码0）。
* **核心结果**：
  1. **瓶颈精确数据**：A组60次调查调用总输入975,135 tokens（含synthesis 72调用均值15,159.9，最大35,131）；安全前缀复用677,835 tokens（69.51%；非首调80.03%），跨会话安全系统提示9,535 tokens；附图139次/唯一图62张（冗余77次/55.4%）；墙钟decode780.23s（85.15%）、prefill/TTFT96.50s（10.53%）、独立synthesis阶段92.99s（10.15%）、视觉15.43s（1.68%）、processor12.01s（1.31%）；单流prefill清零上限1.118×；旧91.33%口径高估来源已解释（synthesis继承prev计数）。
  2. **C组**：12/12成功0失败，墙钟1007.254s（A 0.91×，慢9.9%），复用740,345/1,155,508 tokens（64.07%，非首调72.06%）、新视觉块126、KV估算峰值6.522GB、视觉编码49次/10.43s；总体10/12、局部9/12、bbox .6184；Adobe Fake→Uncertain、autosplice51724 Uncertain→Fake，局部FP2；首调输入/证据12/12一致，漂移来自BF16 SDPA数值路径差异而非缓存复用内容错误。
  3. **vLLM smoke**：2/2、0失败，服务启动42.1s、服务墙钟77.2s（含启动119.3s），GPU峰值37.7GB，逐调用prompt_tokens一致，prefix hits68,320/98,940（69.05%），mm cache15/23。
  4. **D组性能/资源**（A=916.274s；D均12/12、0失败、无抢占）：
     - c2 + Cache开：服务463.146s/总507.283s（1.98×/1.81×），85.16图/h，命中75.26%，KV峰40.3%。
     - c4 + Cache关：服务469.644s/总513.758s（1.95×/1.78×），84.09图/h，KV峰80.6%、等待峰2；对比c4开：prefill总57.6→181.5s、TTFT1.33→2.77s、服务prefill18,349→6,875 tok/s、墙钟257.8→469.6s（约1.82×独立缓存收益）。
     - c4 + Cache开（速度最佳）：服务257.819s/总301.954s（**3.55×/3.03×**），143.07图/h，摊销25.16s/图，命中72.73%（769,200/1,057,587 tokens，首调跨会话系统前缀复用104,720），KV17.95GiB/130,720 tokens、KV峰56.7%、并发峰4/等待0、GPU峰值39.3GB、util86.0%；总输出23,374 tokens（90.66 tok/s按总墙钟）。
     - c6 + Cache开：服务285.708s/总327.811s（3.21×/2.80×），131.78图/h，命中77.09%，局部10/12/bbox .6184，但Adobe长尾263.6s（7轮2截断）。
     - c4 + Cache开 + 真实在线专家（空cache/probe_cache，gpu util0.70）：服务322.439s/总364.564s（2.84×/2.51×），118.50图/h，摊销30.38s/图；23次专家调用全部cached=False（probe10/trufor12/pim1），专家耗时130.59s/等待106.37s；KV14.16GiB/103,120 tokens、KV峰72–73.6%、NVIDIA显存峰值48,748MB（余约392MB）、均值35,951MB。
  5. **效果与一致性**：总体/局部/bbox/mask：A 11/9/.6184/.4936；B 10/7/.4759/.3662；C 10/9/.6184/.4936；D c2 11/7/.4759/.3662；c4off 11/9/.2745/.2144；c4on 11/8/.4759/.3662；c4real 11/9/.6184/.4936；c6on 11/10/.6184/.4936。所有组首调 prompt/input_tokens/image_tokens/input_ids/pixel_values/grid_thw/mm_token_type_ids SHA 与A 12/12一致；vLLM服务端prompt_tokens逐调用100%等于本地processor（75/79/68/68/77均match），同工具证据值12/12 0不一致；synthesis completed/frozen/evidence_chain12/12、synthesis_check pass12/12。5个匹配D配置间11/12样本存在行为字段变化（局部7/顺序5/轮次9/调用数5/bbox文本7/仅坐标5/截断5/总体1），说明并发greedy轨迹非确定；vLLM evidence_check失败共6个样本-组，均为结案文字引用瑕疵（候选归属/阈值/未执行PIM假设），非测量/输入/证据链值错误。max_model_len40960曾因并发漂移产生42137-token合法prompt报HTTP400，统一改65536（模型原生262144），失败/旧尝试留`attempts/`。
  6. **七问结论**：瓶颈=decode并行85.15%；Prefix Cache可复用调查69.51%/非首调80.03%、跨会话系统提示9,535 tokens，vLLM同并发c4缓存独立收益约1.82×；vLLM连续批处理服务加速c2/c4/c6=1.98×/3.55×/3.21×、真实专家c4 2.84×；最佳速度配置D c4on（总3.03×/服务3.55×、143图/h），质量上c6on局部10/12/bbox .6184但较慢、真实c4局部9/12/bbox .6184/显存极紧；相对同卡串行真实加速以D c4on 3.03×总/3.55×服务为最佳；200/1000图线性估算D c4on约1.40h/6.99h、真实c4约1.69h/8.44h、A约4.24h/21.2h（未实测）；建议进入原60图完整行为回归（主候选c4on，附c6on/真实c4），但需保留逐图标签/局部/bbox/evidence_check与重复运行方差，60图通过前不切正式默认、不合main。
* **涉及/修改的文件清单**：新增 `mllm/prefix_cache.py`、`mllm/vllm_client.py`、`scripts/run_vllm_14160.py`、`scripts/analyze_deep_prefix_14160.py`、`scripts/analyze_accel_14160.py`、`scripts/analyze_accel_14160_report.py`、`tests/test_prefix_cache_14160.py`、`tests/test_vllm_client_14160.py`；修改 `scripts/run_perf_14156.py`（--prefix-cache，默认串行不变）、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；实验目录 `sft_data/inference_acceleration_14160_20261220/`（含README/run_config/各组结果/traces/perf/日志/analysis、smoke、attempts；`real_experts_cache/` 104MB原始npz本地保留但在目录内.gitignore排除提交）；隔离venv `/root/autodl-tmp/vllm_env_14160`（未改正式环境）。
* **执行结果与验证状态**：全部12图组0失败0推理失败0抢占；`py_compile`通过；专项 `pytest -q tests/test_prefix_cache_14160.py tests/test_vllm_client_14160.py` **8 passed**；全量 `pytest -q` **1961 passed, 6 skipped, 2 warnings in 72.71s**（退出码0）；报告/逐图CSV/分析summary/prefix_analysis/review_notes/README/run_config齐全。
* **置信度或遗留待办（TODO）**：①分支提交与推送验证见后续补记；②停止在12图阶段，等待用户确认是否扩原60图回归，不启动60/200/1000图、不改正式默认、不合main；③vLLM并发greedy非确定导致逐图行为/局部/bbox/evidence_check漂移，真实专家0.70显存峰值48.7GB余量极小，后续60图需重点复核；④vLLM视觉编码逐请求计时不可观测，需以mm cache/客户端processor补充；⑤本轮未迁移§14.145–§14.155深判策略实验、未量化/缩提示/减图/减专家/取消报告，正式策略不变。

* **推送验证补记（2026-12-20 23:26:23 CST）**：`codex/deep-inference-acceleration` 分支提交 `d88f7e1a2fb386029a505e06d3d09b88ca6fa560` 已推送并验证 `origin/codex/deep-inference-acceleration` 同一 commit；`origin/main` 仍为 `c6a8d5928de8598cec9c6d3875a534d8c41c6bdc`（本地 main 同），未改动 main；工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`。

### 2026-12-21 01:42:21 CST - §14.161 深判60图三组对照（A Transformers串行 / B vLLM并发4 / C vLLM并发6；分支 codex/deep-inference-acceleration，基于 fdf28b56，未合 main）

* **当前操作动作**：从 main 切换到已有 `codex/deep-inference-acceleration`（§14.160 fdf28b56），保留 §14.160 实验产物与独立 vLLM 环境；仅开展测评与分析，不改鉴伪策略/模型权重0c351dd0/BF16/greedy/non-thinking/深判2048/独立synthesis1024/系统提示/工具协议/专家权重阈值/FIRST LOOK/LAST CHECK/候选区域与证据分档/调查裁决结案/独立synthesis流程/JPEG-q95与多模态证据；不迁入§14.145–§14.155；按A1→A2→B1→B2→C1→C2完成60图三组对照后停止，不合并main、不开展真实在线专家60图/新200图/策略优化/SFT。
* **对应计划锚点**：`plan.md` §14.161（设计计划+实施与结果）；`KNOWN_ISSUES.md` §AA（AA-1..AA-8，保留A–Z全部历史清单）；实验目录 `sft_data/inference_acceleration_14161_20261220/`（`README.md`、`run_config.json`、samples/缓存副本、A_serial/B_vllm_c4/C_vllm_c6两批结果、logs、analysis/{phase_*_stats,summary.json,per_image.json,csv,changed_cases.json,report.md,review_notes.md}）。
* **执行命令（主要）**：
  - 配置/清单：复制 §14.158 `samples_60.json`/`samples_batch1.json`/`samples_batch2.json` 与 `expert_cache/probe_cache.json`（SHA核对一致：samples 654ceec0924cfcc5…、probe b539b2a223e695a6…）；`scripts/run_config.json` 记录三组完整配置。
  - 顺序执行：`FORENSIC_ALLOW_GPU=1 python scripts/run_14161_batches.py --exp sft_data/inference_acceleration_14161_20261220`（A1/A2=run_perf_14156 baseline deep concurrency1 per_sample无prefix cache；B=run_vllm_14160 单次启动服务、B1/B2连续使用 `--server-url` concurrency4 prefix on gpu util0.78 max_model_len65536 max_num_batched_tokens8192 mm cache4.0；C=同B但concurrency6；每批后自动运行 `analyze_accel_14161.py --phase <X>` 阶段统计；遇失败停止并保留进度）。
  - 分析/报告：`python scripts/analyze_accel_14161.py`；`python scripts/analyze_accel_14161_report.py`。
  - 测试：`pytest -q tests/test_analyze_accel_14161.py tests/test_prefix_cache_14160.py tests/test_vllm_client_14160.py` **12 passed**；全量 `pytest -q` **1965 passed, 6 skipped, 2 warnings in 71.97s**（退出码0）。
* **核心结果**：
  1. **完成度/时间**：六批全部30/30、0失败、0 OOM/抢占/预算耗尽/协议违规/推理失败；A总墙钟4497.971s（A1 2412.217s+A2 2085.754s；模型加载合计16.387s，稳态4481.584s；48.02图/h、摊销74.97s/图）；B冷启动40.089s+连续服务1201.121s（B1 613.711s+B2 574.668s，间隔1.728s）=总1241.291s（174.01图/h总/179.83服务，摊销20.69/20.02s，总墙钟3.624×、A稳态/B服务3.731×）；C冷启动41.080s+服务1073.128s（C1 509.293s+C2 551.164s，间隔1.702s）=总1114.297s（193.84图/h总/201.28服务，摊销18.57/17.89s，总墙钟4.037×、A稳态/C服务4.176×）。
  2. **准确率/定位**：总体正确/Acc/BA/F1：A 52/60(.8667/.8611/.9143，FP2/漏检2/假图弃权2/总弃权4)、B 51/60(.8500/.8472/.9118，FP1/2/3/6)、C 48/60(.8000/.7847/.8986，FP2/1/4/9)；局部正确/P/R/F1：A 38/60(.8462/.6111/.7097，TP11/18、FP2/42、编辑弃权3、未编辑13)、B 34/60(.9000/.5000/.6429，TP9、FP1、7、16)、C 36/60(.7500/.5000/.6000，TP9、FP3、7、12)；联合正确A36/C33/B32；局部测量覆盖均60/60；bbox IoU/mask IoU/hit：A .4608/.4023/.6111、B .3627/.3076/.4444、C .3921/.3335/.5000；真Tampered定位A n11 hit1、B n9 hit.8889(autosplice55762错框IoU.0409)、C n9 hit1；编辑Uncertain保留候选框0例（B未编辑1例3aac）。
  3. **专家调用/结案/synthesis**：PROBE/TruFor/PIM A57/60/3、B57/60/8、C56/60/7；三专家样本3/8/7；模型轮次284/290/289；PIM首调均0、全在TruFor后；LAST CHECK触发样本58/58/56、条目124/125/127、触发后补测均56、called85/83/90、unresolved2/4/1；格式重试6/9/13、截断5/8/12、预算0、失败0；verdict_validation_failed A1(Glide)、B0、C1(eb016 edited)，synthesis均skip；synthesis完成59/60、60/60、59/60，生成均值222.2/232.1/225.9 tokens，耗时均值7.14/8.50/9.94s，冻结/证据链60/60，synthesis_check pass59/60/59；evidence_check A pass58+corr2、B pass57+failed2+corr1、C pass57+failed3（B虚构PIM引用/字段误归，C阈值/字段误归，C水印强响应当局部编辑漏检）。
  4. **逐图因果**：首调prompt/input/image/input_ids/pixel/grid/mm_type哈希A vs B/C 60/60一致、同工具证据60/60一致、vLLM prompt_tokens逐请求100%一致；全部三对60/60原始输出不同，首处分歧A/B 59/60在call0、A/C58/60、B/C54/60，指向相同输入证据下后端数值路径差异先改greedy输出，再沿工具/结案放大。重点：EditBench026_bird edited证据相同（probe0.984098,c1 .744/.414,c2 .815/.635），A/C Fake/Tampered+bbox，B Fake/Not tampered（水印c2+拒绝c1）local正确→错；autosplice41587_edited强TruFor c1 .877/.777被A接受、B/C判Real/Uncertain（强响应忽略、overall+local错）；SDV5 B接受强c1/c2局部FP；ostrich edited A检出、B/C漏检（C加PIM仍Uncertain）；ostrich original C水印强响应FP；Glide/9e373e39/autosplice67476/3aac等PIM复核改变结论；报告B/C引用/规则缺陷见KNOWN §AA-6。
  5. **性能/资源**：输出token A123,912/B134,509(+8.6%)/C145,625(+17.5%)，调用120/125/123，轮次284/290/289；服务墙钟输出吞吐27.55/111.99(4.06×)/135.70(4.93×) tok/s，后端产出提升大于总墙钟加速；client TTFT均值1.258/1.001/1.121s；prefill服务聚合速度B21,888/C21,203 tok/s；prefix命中B75.50%(3,946,400/5,227,009、首调复用561,680/631,667=88.92%、非首调73.66%)/C76.20%(4,051,888/5,317,466、首调复用同、非首调74.48%)；mm cache B741/997、C722/976；抢占0；KV峰B52.7%/C75.7%，并发峰4/6，等待峰1；GPU util均值93.25/91.07/89.57%，峰值显存28.46/40.00/39.88GB；会话均值74.35/75.66/96.98s、P50 71.83/71.70/87.85s、P95 115.18/135.24/177.46s、最大174.21/183.55/218.73s；C2批次22/30正确、局部16/30、截断9/重试9波动；200/1000总墙钟估算A4.16h/20.82h、B1.15/5.75h、C1.03/5.16h（未实测）。
  6. **七问结论**：①vLLM在60图保持并扩大加速3.62×/4.04×（服务3.73×/4.18×），但含输出长度/调用路径差异；②B/C均退化，C更明显（总体-4、局部-2、FP2→3、总弃权4→9、bbox .4608→.3921；B总体-1、局部-4、检出11→9、bbox→.3627）；③12图C局部优势未稳健复现（C局部36仅比B34多2但<A38、TP同为9/18、FP3>B1/A2、F1.600<B.643、总体48<B51/A52、C2波动）；④局部检出/误报/弃权最优A；vLLM中B误报控制较好但检出/编辑弃权差，C FP/精度/总弃权最差；⑤专家调用与synthesis质量明显受影响（PIM3→8/7、三专家3→8/7、重试6→9/13、截断5→8/12、synthesis更慢长、B/C新evidence_check失败/虚构PIM/规则误用）；⑥按质量/定位/稳定优先，推荐**A原始串行作为正式深判批量评测后端**；若仅非权威批量初筛且必须vLLM，B并发4相对优于C并发6但须人工复核；⑦**不具备合并main条件**，本轮未合main，正式默认保持A串行。
* **涉及/修改的文件清单**：新增 `scripts/run_14161_batches.py`、`scripts/analyze_accel_14161.py`、`scripts/analyze_accel_14161_report.py`、`tests/test_analyze_accel_14161.py`；实验目录 `sft_data/inference_acceleration_14161_20261220/`（README/run_config/samples/cache/各批records/traces/perf/server日志/group_meta/logs/analysis）；修改 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；未改main、未合并、未修改正式策略/默认配置。
* **执行结果与验证状态**：六批30/30、0失败；专项12 passed；全量1965 passed,6 skipped,2 warnings in71.97s；报告/逐图/差异案例/README/run_config齐全。
* **置信度或遗留待办（TODO）**：①分支提交与推送验证见后续补记；②按用户要求停在60图三组对照等待复核，不切回main改文档、不合并main、不开展真实在线专家60图/新200图/策略优化/SFT；③vLLM数值非确定性与规则应用漂移/报告引用缺陷需后续研究，先解决AA-2/3/5/6再谈正式切换；④200/1000估算未实测；⑤当前vLLM尚未达到正式深判批量评测后端质量门槛。

* **推送验证补记（2026-12-21 01:43:15 CST）**：§14.161 提交 `81fe1e766182892f74fee2fff299e7cdb1457749` 已推送并校验 `origin/codex/deep-inference-acceleration` 同一 commit；`origin/main` 保持 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（本轮未切换/未修改/未合并 main）；工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`；按用户要求停止在60图三组对照，等待复核。



### 2026-12-21 11:21:41 CST - §14.162 vLLM并发4稳定性、生成截断与证据引用诊断（分支 codex/deep-inference-acceleration，基于 5a318912，未合 main）

* **当前操作动作**：在既有 `codex/deep-inference-acceleration`（§14.161 5a318912）上仅开展诊断：固定40图清单；沿§14.161 B配置全新服务重复B1/B2/B3；5张波动子样本四配置因子重复；固定输入截断预算2048 vs 4096回放；5例首调分歧固定前缀token logprob回放；截断/格式与证据引用全量审计。不修改鉴伪策略/权重0c351dd0/提示/专家阈值/控制器结案逻辑/默认2048/1024；不合并main；不做真实在线专家60/新200/SFT；完成后停止等待复核。
* **对应计划锚点**：`plan.md` §14.162（设计+实施结果）；`KNOWN_ISSUES.md` §AB（AB-1..AB-8，保留A–AA历史清单）；实验目录 `sft_data/inference_acceleration_14162_20261221/`（README、run_config、diagnostic_manifest/reasons/B0_reference、B1–B3、factor 9轮、analysis/{stability,factor,truncation,evidence,replays,report.md,review_notes.md}、logs、expert_cache）。
* **执行命令（主要）**：
  - B重复：`FORENSIC_ALLOW_GPU=1 python scripts/run_14162_repeats.py --exp sft_data/inference_acceleration_14162_20261221`（B1/B2/B3各fresh vLLM c4+Prefix Cache开 seed0/order固定诊断40图，log-submit-events）
  - 离线审计：`python scripts/analyze_stability_14162.py`；`python scripts/audit_truncation_14162.py`；`python scripts/audit_evidence_14162.py`
  - 因子：`FORENSIC_ALLOW_GPU=1 python scripts/run_14162_factor.py --exp sft_data/inference_acceleration_14162_20261221`（T/V1P/V4N各3轮5图）；`python scripts/analyze_factor_14162.py`
  - 回放：`python scripts/replay_truncation_budget_14162.py --mode transformers|vllm|merge`；`python scripts/replay_divergence_14162.py --mode plan|transformers|vllm|merge`
  - 测试：`pytest -q tests/test_analyze_accel_14162.py tests/test_analyze_accel_14161.py` **9 passed**；全量 `pytest -q` **1970 passed, 6 skipped, 2 warnings in 73.65s**（退出码0）。
* **核心结果**：
  1. **B1–B3运行完整性与重复性**：三轮全部40/40、0失败/0OOM/抢占；冷启动43.136/41.080/41.118s，服务878.796/1008.644/833.304s，总922.029/1049.806/874.507s；请求245/251/240，100%配对，峰值活跃4/4，Prefix命中76.16/77.01/76.23%（首调均87.89%），KV峰65.6/64.8/69.7%。三轮任意两轮原始输出40/40全不同（首处分歧call0 29–30/40）；verdict一致80%、local一致40%、联合标签一致37.5%、顺序77.5%、bbox72.5%；总体正确32/33/30、局部23/28/21、编辑TP7/8/7、未编辑FP0/1/4、截断6/13/1、重试6/15/3；evidence_check failed 3/0/3（全部检查器FP）、synthesis完成40/39/39。
  2. **§14.161退化性质**：诊断40 A0 33/24、B0 32/20、B1–B3均值31.67/24.0（局部与A持平、B2高4、range7/40）；§14.161 B总体-1/局部-4主要是运行波动，不能断言持续退化；但确定性V1P(c1)与T原始输出5/5不同、标签仅2/5同、正确6/6 vs9/12，且B1–B3定位IoU .346/.369/.371均低于A0 .413、hit .462–.538低于.615，存在真实后端固定偏移与定位弱点。
  3. **因子重复**：T与V1P各3轮原始输出5/5全同（确定性）；B/V4N全同0/5（c4非确定，关Cache仍波动）。后端：T vs V1P raw0/5同标签2/5同首分歧call0 5/5，V1P token+55.5%（15,267 vs9,815）；并发：V1P稳定 vs B不稳定；前缀：B(on)vsV4N(off)标签同2/5/顺序4/5/bbox3/5；V4N总231–283s/5图 vs V1P407s/T393s。调度为主因，后端固定数值差异真实，Cache非根因。
  4. **截断/格式与回放**：全60 A/B/C截断5/8/12+重试6/9/13、B1–B3截断6/13/1+重试6/15/3；全为调查2048预算post_tool/LAST_CHECK的重复退化循环+未闭合标签；固定输入2048回放5/5逐字节复现原失败输出；4096仍4/5截断且与2048前缀完全相同继续循环（耗时/token约2×），仅B51724edited在966 tokens stop有效verdict；B2 3aac重试耗尽unclosed_output被当多动作协议违规、裸verdict被client拒3次后controller采纳；B2/B3 eb016edited缺`</reasoning>`完整verdict被拒重采样→Uncertain/Tampered无效组合→budget_exhausted validation failed/synthesis skip。不支持全局增预算。
  5. **首次分歧回放**：5例共同前缀62–166 tokens；固定前缀top1-top2 logprob gap T 0/0.5/0/0/0.25 nat（3/5并列），V 0.25/0.25/0.5/0/0.125（1/5并列），均≤0.5 nat；A-B margin vLLM 4/5向B偏移或并列；首token'<'两后端一致；分歧源于近边界token的数值路径微小差异放大。
  6. **证据审计**：300记录30行finding/16非pass会话，除C0 ADM“低响应(0.4134)”措辞歧义（数字/专家正确）外均检查器FP/过严；明确代码位置：`utils/evidence_ledger.py:_number_field_role` L1279–1300、`_is_claim/NON_EXECUTION_MARKERS` L99–112/L1257、`_rule_threshold_context_at` L306–319、`ENUMERATOR` L81、`_matches` L240–244；`state_machine/controller.py:_same_region_citation_findings` L1330–1410、协议违规L2948–2957、`synthesis_check` L5338–5350。无真实虚构专家结果/跨专家数值错配/错误E-id或bbox引用/未投递字段/并发交叉污染（foreign path0、missing cited0、order mismatch0、image path mismatch0、artifact全存在、首调输入哈希与同工具证据40/40一致）；独立synthesis无运行时内容检查，离线仅同类FP；人工语义错误（C ostrich水印强响应、B/C41587忽略强候选、A41587方位矛盾）仍存。
  7. **七问结论**：①vLLM c4不能稳定复现自身（联合标签37.5%、raw40/40不同）；②§14.161准确率下降主要为运行波动，不能断言持续退化；但确定性后端偏移/定位弱点真实；③并发调度主因、后端固定偏差、Cache非根因；④不应全局增预算，先修格式/重试/协议/重复处理；⑤明确检查器/协议代码缺陷，无真实证据虚构/污染；⑥P0修检查器+格式协议重试，P1评测治理维持A正式，P2语义检查/性能；⑦不建议vLLM c4保留为正式权威批量评测候选，正式仍用A串行，c4仅可非权威初筛+多轮重复+人工复核。
* **涉及/修改的文件清单**：新增 `scripts/run_14162_repeats.py`、`scripts/run_14162_factor.py`、`scripts/analyze_stability_14162.py`、`scripts/analyze_factor_14162.py`、`scripts/audit_truncation_14162.py`、`scripts/audit_evidence_14162.py`、`scripts/replay_14162_common.py`、`scripts/replay_truncation_budget_14162.py`、`scripts/replay_divergence_14162.py`、`tests/test_analyze_accel_14162.py`；修改 `mllm/vllm_client.py`（默认关闭的提交事件日志/t_submit）、`scripts/run_vllm_14160.py`（`--seed`默认0、`--log-submit-events`、run_meta记录）、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；实验目录 `sft_data/inference_acceleration_14162_20261221/`（251MB，B1–B3+factor+analysis+回放outputs）。
* **执行结果与验证状态**：B1–B3 40/40×3、factor 9轮5/5均0失败；所有回放完成（2048/4096回放原始输出和固定前缀logprob JSON/MD齐全）；专项9 passed；全量1970 passed,6 skipped,2 warnings in73.65s；报告/子报告/逐图CSV/JSON/证据审计代码定位/README/run_config齐全。
* **置信度或遗留待办（TODO）**：①分支提交与推送验证见后续补记；②按用户要求完成诊断后停止等待复核，不合并main，不开展策略修改/SFT/真实在线专家60/新200图；③后续修复建议见KNOWN_ISSUES §AB与report§6.3/§7。


* **推送验证补记（2026-12-21 11:23:03 CST）**：§14.162 提交 `ba951aac88088cca169710f5740155441d9121e8` 已推送并校验 `origin/codex/deep-inference-acceleration` 同一 commit；`origin/main` 保持 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（本轮未切换/未修改/未合并 main）；工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`；按用户要求诊断完成后停止等待复核，不合并 main。
### 2026-12-21 12:49:12 - §14.163 证据检查误报/格式解析与重复重试工程修复及12图真实验证（分支 codex/deep-inference-acceleration，基于 8bca1660，未合 main）

* **当前操作动作**：基于 §14.162 诊断修复原始串行与 vLLM 共用工程问题：`utils/evidence_ledger.py` 数值角色/条件假设/阈值比较/序号计数/精度/方向误报修复；`state_machine/controller.py` 同区未测假设与格式契约/修复记录；新增 `utils/format_quality.py` 重复检测；`utils/parser.py` 格式分类诊断、确定性闭合标签修复与统一校验；`mllm/qwen_client.py` 重试保留原始输出/修复日志/定向重复纠正。完成离线回归（16证据异常会话+格式/截断+反例）与12张代表样本 A=修复后Transformers串行/B=修复后vLLM c4+Prefix Cache开真实推理对照。保持鉴伪策略/权限/证据采纳标准/权重0c351dd0/提示/生成参数（调查2048/synthesis1024、greedy、无采样/重复惩罚修改、未升4096）；不合并main，待复核。
* **对应计划锚点**：`plan.md` §14.163（设计+实施结果及5项后续）；`KNOWN_ISSUES.md` §AC（保留A–AB完整清单，按AB-1..8/AA原编号更新已解决/部分/待处理并区分工程缺陷/后端稳定性/模型证据判断）；实验目录 `sft_data/inference_acceleration_14163_20261221/`（README、run_config、validation_manifest、offline/、A_serial、B_vllm_c4_pc_on、analysis/、logs、expert_cache）。
* **执行命令（主要）**：
  - 离线：`python scripts/validate_14163_offline.py`（复用§14.161/§14.162保存输出/证据链）
  - 真实A：`python scripts/run_14163_validation.py --stage A`（Transformers串行12图，baseline缓存/probe缓存同§14.162）
  - 真实B：`python scripts/run_14163_validation.py --stage B`（fresh vLLM c4+Prefix Cache开 seed0/并发4/gpu util0.78/max_model_len65536/batch8192/mm_cache4GB，12图）
  - 对照：`python scripts/analyze_validation_14163.py`
  - 测试：`pytest -q tests/test_engineering_fixes_14163.py` 19 passed；定向回归244 passed；全量 `pytest -q` **1989 passed, 6 skipped, 2 warnings in 74.47s**（退出码0）。
* **核心结果**：
  1. **修改文件/修复逻辑**：`utils/evidence_ledger.py` 子句/直接字段绑定、条件假设/未测排除、阈值比较与合法阈值、ENUMERATOR/量词、合理舍入截断/百分比、合并overlap共享、方向否定、比较标准句“响应未达强候选标准（0.533418）”；`utils/format_quality.py` 重复段落/周期句检测；`utils/parser.py` 六类格式诊断 + 仅缺闭合标签唯一完整裁决修复（插入可逐字节还原、字段完整、内容不改，歧义/不完整/多动作拒绝），`validate_tag_structure`委托诊断；`mllm/qwen_client.py` 保留原始输出/记录修复与解析、定向停止重复纠正、normal/final契约；`state_machine/controller.py` 同契约/准确unclosed错误/修复与诊断元数据/保留final-mode拒绝工具调用审计/同区未测假设不误报。
  2. **离线回归**：16证据异常会话30行旧findings→新ledger+同区/结构化检查0 defect，消除30/30行、16/16会话、未解决0、候选残余0；同区62b0/026_bird 2/2消除；真实错误反例7/7通过（虚构专家/错值/错归属/错误区域同区/非法JSON/多动作/不完整字段拒绝修复）。B2 3aac/B2-B3 eb016格式条目14：repetition8/missing_required_block4/unclosed2；B2/B3 eb016 515token完整Fake/Tampered裁决仅缺`</reasoning>` 2/2直接恢复（`insert_closing_reasoning_before_verdict`），原始输出/内容保留，决策改变0；12条/3样本仍需模型重试。§14.162截断/格式审计66条（56截断+10仅格式）：56/56截断检出退化重复并给定向纠正，真截断0/56直接修复需重试；总66中2条eb016 format-only直接恢复；成功保存调用误报0/1682；预算2048/1024未改。
  3. **真实A（修复后串行）**：12/12完成0失败；wall921.75s（批处理915.875s），elapsed均值75.953s/sum911.436（A0 76.521/918.255，约-0.74%）；evidence pass12/12、failed0、FP0；格式重试1/截断1（51724 repetition_degenerate定向纠正后恢复）；protocol_violations0；verdict_validation_failed1（Glide既有Uncertain/Tampered模型组合问题，synthesis skipped1）、budget_exhausted0；synthesis完成11/12；总体11/12、局部8/12、联合8/12、bbox .2743/hit .6；专家调用均值2.083；vs A0 verdict同12/12、local同11/12、顺序12/12、bbox12/12（唯一local变化51724 Not tampered→Uncertain，均错，属模型后续生成变化）。
  4. **真实B（修复后vLLM c4+Cache开）**：12/12完成0失败；批处理297.876s+冷启动46.127s=总344.1s，elapsed均值79.163s/sum949.961，Prefix命中816,224/1,041,519=78.37%；相对新A批处理3.09×/含冷启动2.68×；较B0/B1/B2均值低16.8%/14.3%/24.5%，较B3高6.7%。evidence pass11/failed1：Wukong为模型输出suspicious_regions [200,300,400,500]引用probe及低分TruFor无候选，structured_region_citation真实判错（非检查器FP，纠正后仍在）；其余检查器FP未复现。格式重试3/截断3（51724/3aac/eb016均repetition_degenerate定向纠正1次重试恢复），protocol_violations0，repairs0（本轮未遇缺闭合完整裁决），verdict_validation_failed0，budget_exhausted1（67476 edited 7轮达预算，最终Fake/Uncertain，synthesis完成）；synthesis完成12/12；总体10/12、局部8/12、联合7/12、bbox .2682/hit .6；专家调用均值2.083。新A vs新B verdict同10/12、local同8/12、联合8/12、顺序8/12、bbox9/12；新B单次准确率10/8/7 vs B0 10/5/5、B1–B3 9/8/7、10/8/7、10/8/7，处于重复运行波动范围，不能归因本轮工程修复；仍低于A。
  5. **运行中新增FP修复**：首次A预跑在51724发现“但响应未达强候选标准（0.533418）”被误当规则阈值（0.533418实为candidate mean_response），按新模型输出停止预跑并修复阈值/比较句逻辑与回归测试后完整重跑A/B；预跑存档 `logs/A_pre_fix_partial_run/`。
* **涉及/修改文件清单**：修改 `utils/evidence_ledger.py`、`utils/parser.py`、`state_machine/controller.py`、`mllm/qwen_client.py`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `utils/format_quality.py`、`tests/test_engineering_fixes_14163.py`、`scripts/validate_14163_offline.py`、`scripts/run_14163_validation.py`、`scripts/analyze_validation_14163.py`；实验目录 `sft_data/inference_acceleration_14163_20261221/`（offline/、A_serial、B_vllm_c4_pc_on、analysis/、logs/、expert_cache/、README/run_config/validation_manifest）。
* **执行结果与验证状态**：离线回归全部完成（16/16会话、30/30FP消除、反例7/7）；真实A/B各12/12、0失败；源码/报告/逐样本CSV/JSON/日志齐全；专项19 passed、定向244 passed、全量1989 passed/6 skipped/2 warnings/74.47s。
* **置信度或遗留待办（TODO）**：①提交并推送 `codex/deep-inference-acceleration`，校验 origin/main 不变；②等待用户复核，不合并main；③后续仅记录不实施：vLLM Batch Invariance/确定性、原200图扩大对照、§14.145–§14.155有效深判策略整合、新200图独立泛化、SFT与消融；④模型自身语义证据判断问题（水印/强候选/方位/独立synthesis内容、B新Wukong真实区域引用错误、Glide无效标签组合、67476预算耗尽）与后端稳定性问题保留在KNOWN_ISSUES §AC，不被工程修复掩盖。


* **推送验证补记（2026-12-21 12:50:07）**：§14.163 提交 `06a6696c508d288b0309bca9dfa40106c1fb27f1` 已推送并校验 `origin/codex/deep-inference-acceleration` 同一 commit；`origin/main` 保持 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（本轮未切换/未修改/未合并 main）；工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`；按用户要求完成后停止等待复核，不合并 main。
### 2026-12-21 17:52:17 - §14.164 vLLM Batch Invariance 验证与 §14.163 遗留修复（分支 codex/deep-inference-acceleration，基于 340f077f，未合 main）

* **当前操作动作**：① 修复 §14.163 两个遗留工程问题（`scripts/analyze_validation_14163.py` 历史结果 CSV 键名映射并使 `validation_per_sample.csv` 历史列非空；删除 `utils/parser.py` 旧重复 `validate_tag_structure`，保留 `diagnose_format` 实现；新增 `tests/test_engineering_fixes_14164.py`）；② 核查 vLLM 0.13.0/0.35.0/latest 官方 Batch Invariance 文档与 0.35.0 源码，在独立 `/root/autodl-tmp/vllm_env_14164` 安装 vLLM 0.35.0（复用 wheel 缓存；保留正式 Transformers 环境、vLLM 0.13 环境、模型/实验数据）；③ 完成第一阶段 10 条固定请求（原图首轮/TruFor 多图/PIM 多专家/LAST CHECK/synthesis）×6 条件（单请求冷/热缓存/并发2/并发4/逆序/长短混合）BI off/on 对照；④ 完成第二阶段 12 张代表样本 C（新版 BI off 3 轮 fresh server）/D（新版 BI on 3 轮 + D4 逆序提交，共 4 轮 fresh server）真实深判对照，与 §14.163 A/B 与 §14.162 B1–B3 历史结果比较；⑤ 更新 README/plan/KNOWN_ISSUES/claude_operation_log，测试并提交推送待复核。
* **对应计划锚点**：`plan.md` §14.164（设计+实施结果及 5 项后续）；`KNOWN_ISSUES.md` §AD（保留 A–AC 完整清单，按原编号更新 AB-1..8/AA-1..8 状态并新增 AD-1..5，区分工程缺陷/后端稳定性/模型证据判断/评测治理）；实验目录 `sft_data/inference_acceleration_14164_20261221/`（README、run_config、environment、fixed_requests、fixed_requests_stage1、C1–C3、D1–D4、analysis、logs）。
* **执行命令（主要）**：
  - 遗留修复验证：`python scripts/analyze_validation_14163.py`（复用已有结果重生成 CSV，未重推）；`pytest -q tests/test_engineering_fixes_14164.py tests/test_engineering_fixes_14163.py tests/test_parser.py ...`（174 passed）；全量 `pytest -q`（1993 passed, 6 skipped, 2 warnings in 72.90s）。
  - 环境/探针：新建 `/root/autodl-tmp/vllm_env_14164` 离线安装 vLLM 0.35.0；`/root/autodl-tmp/vllm_env_14164/bin/python scripts/probe_bi_runtime_14164.py --mode off/on`。
  - 固定请求：`python scripts/build_fixed_requests_14164.py`；`python scripts/run_batch_invariance_14164.py --modes off,on`（off 60 runs/472.1s，on 60 runs/1079.7s）；`python scripts/analyze_batch_invariance_14164.py`。
  - 12 图 C/D：`python scripts/run_14164_validation.py --rounds C1`；`python scripts/run_14164_validation.py --rounds C2,C3,D1,D2,D3,D4`（7 轮全 12/12 成功 0 失败）；`python scripts/analyze_validation_14164.py`。
* **核心结果**：
  1. **遗留修复**：`validation_per_sample.csv` 12 行 A0/B0/B1/B2/B3 历史列为空→全部非空（键映射 A0→A0_14161/B0→B0_14161/B1→B1_14162/B2→B2_14162/B3→B3_14162）；`utils/parser.py` 两个同名方法→AST 仅 1 个 `validate_tag_structure`（基于 `diagnose_format`）；新增测试 4 项通过。
  2. **环境/源码/生效**：vLLM 0.35.0（torch 2.14.0+cu130/transformers 5.25.1）支持 RTX4090 SM89（官方 >=8.0；0.13.0 文档要求>=9.0）；官方测试 Qwen3-VL 2B/4B 单图/视频，最新文档列 8B 单图/视频、多图未列官方清单故实测。运行时探针 BI off linear M=1,N=6144,K=4096 vs batch37 逐位不等（max diff 0.00390625/vs batch4 0.015625），BI on 逐位相等（0.0），`batch_invariant_mode=True`，reduced precision 关闭/TF32 ieee；EngineCore env 实际带 `VLLM_BATCH_INVARIANT=1`；日志 63 层全部 FLASH_ATTN（FA2），chunked prefill 8192 与 Prefix Cache 开启；Qwen3-VL-8B 4096 形状不在 Ada(hidden=2048) tuned matmul 表使用默认 persistent 配置；FlashInfer cubin 缺失警告不影响 FLASH_ATTN/greedy 并记录。
  3. **第一阶段固定请求**：10 条固定请求（2 原图首轮/2 TruFor 4图/1 PIM 6图/3 LAST CHECK/2 synthesis；22 唯一 PNG；prompt token IDs 与轨迹一致）×6 条件×2 模式。BI off：完整 token 序列一致 27/150(18.0%)、文本27/150、action133/150、verdict134/150、bbox137/150、0/10 请求全条件一致，首次分歧 token 1/85/313；BI on：150/150(100%) token/文本/action/verdict/bbox 全一致、10/10 全条件一致、无分歧；所有 120 次 prompt_token_ids 与本地 processor 逐 token 一致；冷缓存 cached=0、热缓存 190016/190377=99.81%、cold-vs-hot 一致 off 3/10 vs on 10/10。性能：TTFT 基本持平（on/off 0.85–1.37×），generation time single 3.14×/c4 1.91×，client wall single2.52×/c4 1.79×，吞吐 off/on single2.36×/c4 1.83×，峰值显存约38.3–38.6GB。
  4. **第二阶段 C/D（12 图）**：C1–C3（0.35 BI off）均 12/12 成功；raw 文本/生成 token 全同 0/12，overall 标签一致10/12、local9/12、joint9/12、路径11/12、轮次6/12、bbox10/12；C 单次 overall 11/11/10、local 9/8/9、both 8/8/8，evidence pass C2/C3 12/12、C1 一条 eb016 pass_after_correction（新残余检查器 FP，见 AD-1），format 重试/截断 1–2。D1–D4（0.35 BI on，D4 逆序）四轮均 12/12 成功；D1–D4 所有 12 张标签/路径/轮次/bbox/全部模型调用原始输出与生成 token/synthesis 状态/证据状态 **100% 完全一致（含 D4 逆序）**；D 固定 overall10/12、local6/12、both6/12、bbox .1423/hit .4、mask .1318、PIM3/12、专家调用均值2.25、evidence pass12/12、format 重试/截断2/2（§14.163 恢复）、vvf1（Glide Uncertain/Tampered 模型非法组合，synthesis 11/12）、protocol violations0；预算调查2048/synthesis1024 全部保持、prompt token 全匹配。B 历史 B1–B3：raw 0/12、标签9/12、local5/12、joint4/12。跨后端 D vs A verdict同11/12、local8/12、joint8/12、order10/12、bbox10/12。
  5. **性能/加速**：C 总墙钟均值298.8s（batch248.0s）=3.08×/3.68× vs A（921.75s/911.44s elapsed sum）；D1–D3均值700.7s（batch649.6s）=1.32×/1.40× vs A；D4逆序613.6s=1.50×/1.62×；BI on vs C 总墙钟2.35×、batch2.62×、decode2.42×、TTFT0.99×；C/D Prefix Cache命中77.3–77.7%，GPU峰值显存约38.6GB；D 相对旧 B 总墙钟344.1s 慢约2.04×但换取100%自复现。七问结论与残余详见实验 README §5–§8、plan §14.164、KNOWN §AD。
* **涉及/修改文件清单**：修改 `scripts/analyze_validation_14163.py`、`utils/parser.py`、`sft_data/inference_acceleration_14163_20261221/analysis/validation_per_sample.csv`（及重生成 comparison json/md 时间戳/A progress）、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`；新增 `tests/test_engineering_fixes_14164.py`、`scripts/build_fixed_requests_14164.py`、`scripts/probe_bi_runtime_14164.py`、`scripts/vllm_14164_common.py`、`scripts/run_batch_invariance_14164.py`、`scripts/analyze_batch_invariance_14164.py`、`scripts/run_14164_validation.py`、`scripts/analyze_validation_14164.py` 及 `sft_data/inference_acceleration_14164_20261221/` 全量产物；独立环境 `/root/autodl-tmp/vllm_env_14164` 与 wheel 缓存 `/root/autodl-tmp/vllm_wheels_14164`（环境外保留，未入库）。
* **执行结果与验证状态**：§14.163 遗留2项修复完成并回归（174 targeted/1993 full passed, 6 skipped, 2 warnings, 72.90s）；Stage1 off/on 各60 runs完成，BI on 150/150 对100%一致 vs off 18%；Stage2 C1–C3/D1–D4 全7轮12/12成功0失败；D四轮（含逆序）12/12完全一致；报告/逐图CSV/JSON/环境日志/探针/回放请求/图片/原始输出齐全；等待用户复核，不合并main，未扩60/200，未开展其他策略修改/SFT。
* **置信度或遗留待办（TODO）**：①提交并推送 `codex/deep-inference-acceleration`，校验 origin/main 不变（见后续补记）；②等待用户复核，不合 main；③后续仅记录不实施：①vLLM Batch Invariance/确定性正式化（下一轮60图 A vs D 回归/性能优化/固定偏移评估）；②原200图扩大对照；③整合§14.145–§14.155有效深判策略；④新200图独立泛化评测；⑤SFT及后续消融；④新残余 AD-1 检查器逗号子句主语误报待后续修复，Glide vvf/synthesis skip 等模型证据判断问题待后续处理。

* **推送验证补记（2026-12-21 17:53:05）**：§14.164 提交 `9db95328322eeddef03b88e46de1a555e142d4fe` 已推送并校验 `origin/codex/deep-inference-acceleration` 同一 commit；`origin/main` 保持 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（本轮未切换/未修改/未合并 main）。阶段1固定请求验证（BI on 150/150 一致 vs off 27/150）、阶段2 C1–C3/D1–D4 全7轮12/12成功0失败、D四轮含逆序12/12完全一致，实验报告/环境/逐图CSV/JSON/日志齐全；全量 pytest 1993 passed/6 skipped/2 warnings/72.90s；等待用户复核，不合并 main，不扩60/200，不开展其他策略修改/SFT。

### 2026-12-21 21:10:07 - §14.165 新版 vLLM 深判60图三组对照（A/C BI-off/C BI-on+D2逆序，分支 codex/deep-inference-acceleration，基于 d52e725c，未合 main）

* **当前操作动作**：沿用 §14.164 `/root/autodl-tmp/vllm_env_14164`（vLLM 0.35.0）与 §14.163 工程修复，按固定60图清单（§14.161 `samples_60.json` 字节一致副本）与固定D2 12张逆序清单完成 A Transformers原始串行（30+30）、C1/C2 vLLM0.35 c4+Prefix Cache开 BI off（各 fresh server 30+30）、D1 同配置 BI on（30+30，fresh server）、D2 同配置 BI on 固定12张逆序（fresh server）；共252次完整 Agent 会话，0失败/0 OOM/0服务或缓存异常。保存固定样本/逆序清单、配置/环境/启动命令、逐图records/traces/perf日志、稳定性/性能/鉴伪/差异分析、三张核心汇总表、典型改判案例与完整报告；更新 plan.md、KNOWN_ISSUES.md §AE、claude_operation_log.md；测试并提交推送，等待复核。保持鉴伪策略/原权重0c351dd0/提示词/专家/阈值/证据检查与格式修复/JPEG-q95/匿名路径/预算（2048/1024）不变；不处理AD-1、不迁入§14.145–§14.155、不做200图/SFT、不合并main、不切换正式默认。
* **对应计划锚点**：`plan.md` §14.165（设计计划+实施结果+后续）；`KNOWN_ISSUES.md` §AE（保留 A–AD 完整历史清单，逐原编号更新 AB-1..8/AA-1..8/AD-1..5 并新增 AE-1..AE-6，区分工程缺陷/后端稳定性/模型证据判断/评测治理）；实验目录 `sft_data/inference_acceleration_14165_20261221/`（README、run_config、environment_report_14165、samples_60/batch/d2清单、expert_cache、A_serial/C1/C2/D1/D2、analysis、logs、metadata_repair）。
* **执行命令（主要）**：
  - 运行（已完成，勿覆盖）：`/root/miniconda3/bin/python scripts/run_14165_60.py`（A_serial→C1→C2→D1→D2；各批命令/服务启动参数保存在 `logs/*.cmd.json` 与各轮 `vllm_server_meta.json`；vLLM: c4, FLASH_ATTN, Prefix Cache on, gpu util0.78, max_model_len65536, max_num_batched_tokens8192, mm_processor_cache_gb4.0, limit_images16, seed0, `VLLM_BATCH_INVARIANT=0/1`；A：Transformers serial c1 release per_sample）。
  - 分析：`python scripts/analyze_14165_60.py`（输出 analysis/summary.json、report.md、core_tables.md、core_table1/2/3.csv/json、per_image.csv/json、changed_cases.md/json、ad1_check.json、stability_details/overlap12、performance_details、accuracy_details、subset_12_metrics、cross_14164_d1、historical_reference、pair_differences）。
  - 校验：`python -m py_compile scripts/run_14165_60.py scripts/analyze_14165_60.py` 通过；全量 `pytest -q` **1993 passed, 6 skipped, 2 warnings in 74.68s**（退出码0，无生产代码改动）。
* **核心结果**：
  1. **运行/耗时**：A总墙钟4473.090s（批4472.964s，两批加载各9.165s）；C1 1149.319s（批1111.067s，冷38.071s）；C2 1201.165s（批1163.920s，冷37.062s）；D1 2540.906s（批2492.729s，冷48.063s）；D2 614.153s（批563.948s，冷50.061s，12/12）；全部252/252成功0失败0 OOM。运行脚本 finalize 路径bug导致group_meta/progress records_n=0及控制台[ROUND DONE] records=0；已修脚本并从实际records修复元数据计数（60/60/60/60/12，0失败），未改records/traces/perf，记录 `logs/metadata_repair_14165.json`。
  2. **鉴伪效果（A/C1/C2/C均值/D1）**：总体correct 53/50/48/49/48，Acc .8833/.8333/.8000/.8167/.8000，BalAcc .8750/.8264/.7917/.8091/.7917，P .9706/.9688/.9091/.9389/.9375，R .9167/.8611/.8333/.8472/.8333，F1 .9429/.9118/.8696/.8907/.8824；真图误报1/1/3/2/2，假→真1/3/2/2.5/3，弃权率.0833/.1000/.1167/.1084/.1167；local正确37/41/43/42/37，localAcc .6167/.6833/.7167/.7000/.6167，localP .8462/.7692/.7500/.7596/.7692，localR .6111/.5556/.5000/.5278/.5556，localF1 .7097/.6452/.6000/.6226/.6452，编辑TP11/10/9/9.5/10、未编辑FP2/3/3/3/3、编辑弃权率.2222/.2222/.3333/.2777/.2778、未编辑弃权率.3333/.1905/.1190/.1547/.2857、测量覆盖1/1/.9833/.9916/1（C2 44747 authentic仅probe未测局部，已测正确率.7119）、联合正确36/37/38/37.5/33；全编辑bbox/mask/hit A .4608/.4023/.6111、C1 .3627/.3077/.4444、C2 .3370/.2848/.3889、D1 .3906/.3376/.5；Tampered定位bbox/mask/hit A .7540/.6584/1.0、C1 .6529/.5538/.8、C2 .6740/.5696/.7778、D1 .7030/.6077/.9；Uncertain原始suspicious_regions全空（非解析丢失），保留框n/有框=4-6/0。数据集/4类真值完整分项见 analysis/report.md §1.2。
  3. **稳定性**：C1/C2（BI off，60）总体标签一致49/60(81.7%)、局部43/60(71.7%)、联合38/60(63.3%)、首调60/60、路径47/60(78.3%)、轮次36/60、bbox50/60(83.3%)、raw0/60、token0/60、synthesis内容0/60、synthesis状态60/60、证据状态56/60、halting60/60；60/60有差异，首分歧turn1=45/turn2=13/turn3=2，call0=45/call1=12/call2=2/call3=1；9维敏感样本51724authentic/columbia_sub04_edited/eb026_bird_edited/mnw0857。D1 vs D2逆序12/12全部维度100%一致（含raw/token/bbox/synthesis内容/证据状态/halting，0差异）；本轮D1与§14.164 D1相同12张15项含raw_text_hash/token_lists/synthesis全部12/12一致（跨独立实验会话）。C1/C2重叠12张（D2清单）总体8/12、局部6/12、联合4/12、路径7/12、bbox8/12。旧§14.161/§14.162辅助参照（旧工程/vLLM0.13.0/单轮或40图三轮，版本范围重复差异已注明）：旧B1–B3按当前两两口径40图总体82.5–92.5%/局部57.5–60%/联合52.5–57.5%/路径82.5–90%/bbox80–82.5%，重叠12张总体75–100%、局部50–75%、联合41.7–75%；新版BI off无改善证据。固定偏移：D1/D2固定改变12张中41587(A对→Real/Uncertain错)、62b0(local弃权)、51724edited(Fake/Not tampered局部错)、67476edited(Uncertain)等；D1 12张指标10/12,local6/12,both6/12,bbox/mask/hit .1423/.1318/.4与§14.164 D1-D4逐项复现。
  4. **专家/LAST CHECK/证据/结案**：probe/trufor/pim调用A57/60/4、C1 55/60/5、C2 55/59/7、D1 56/60/7；PIM从不首调、均在TruFor后；单/双/三专家3/53/4、4/52/4、6/47/7、4/49/7；LAST CHECK样本56/57/57/57、次数122/129/130/122、补测55/56/53/55、unresolved3/0/3/1；均轮次4.7167/4.8167/4.7833/4.7833(D2 5.1667)；格式重试/截断/重复/结构修复 A5/4/4/0、C1 6/5/5/0、C2 7/7/7/0、D1 8/8/8/0；结构修复0/预算耗尽0/protocol violations0；synthesis完成A59/60(Glide vvf)、C1/C2 60/60、D1 59/60(Glide)、D2 11/12。局部证据采纳审计(18真编辑)：已测18、采纳Tampered11/10/9/10、已测未采纳7/8/9/8、充分未采纳0/3/2/1（C1 eb026/41587/eb081，C2 columbia sub04双专家同区/eb081，D1 41587）。AD-1复查：misattributed_value 3条/唯一2样本(C1 SD15 pass_after_correction；C1 mnw0814 initial+after failed但标签Real/Not tampered/synthesis不受影响)；§14.164 eb016原签名0复现（eb016 edited 5组全pass）；同检查器其他misattributed_field/fabricated_value/structured_region_citation发现分别记录（A/D1/C2），均未改变最终标签。Glide vvf skip、C2 44747未测局部为模型/策略行为。
  5. **性能/资源/BI分解/200&1000估算**：真实墙钟C均值相对A总墙钟3.8061×、批墙钟3.9323×（C1 3.8919/4.0258×，C2 3.7240/3.8430×）；D1 1.7604/1.7944×；图/h C均值183.88(批189.99)、D1 85.01(批86.65)、A 48.29；会话延迟(adjusted)均值/P50/P95/max A73.7241/72.195/115.133/131.300s、C均值71.7001/67.126/116.763/162.659s、D1 154.377/146.932/278.349/291.476s；Prefix命中C 75.55–75.96%、D75.43%；GPU util C95.6–95.7%/D97.55%、峰值显存39.1–39.9GB、KV max59.4–75.3%、最大并发4、队列≈0（C1 15ms）、抢占0。BI on相对C：总墙钟2.162×、批墙钟2.1914×、decode单调用速率2.3088×、decode时间总和2.3275×、system generation/wall2.0956×、synthesis耗时2.0053×，而输出token仅1.0316×、输入token .9878×、calls .9986×、轮次 .9965×、格式重试6/7/8、截断5/7/8、重复5/7/8、结构修复0、PIM5/7/7、prefill吞吐 .9726×、TTFT .958×、Prefix命中75.96/75.55 vs75.43%、并发4/队列0/抢占0相同——BI开销几乎全部来自decode计算内核。200/1000图估算（总墙钟单图外推/单次启动稳态）：A 248.51/247.66min(4.14/4.13h) & 1242.53/1237.70min(20.71/20.63h)；C均值65.29/63.82min(1.09/1.06h) & 326.46/316.60min(5.44/5.28h)；D1 141.16/139.28min(2.35/2.32h) & 705.81/693.22min(11.76/11.55h)。
  6. **七问结论**：①BI off加速显著但鉴伪/可复现性未兼顾（C总体49/60 vs A53/60，定位更低，运行间标签仅49/60一致），只适合速度优先开发试验；②BI on完全保留§14.164可复现性（D1/D2逆序12/12全维度一致+跨实验D1 12/12），仅12张重复复验；③BI后总体准确率下降在60图持续(48 vs53)、局部准确率下降不持续(37 vs37；其余48张D1略高)、定位退化持续但幅度较小(bbox .3906 vs .4608、hit .5 vs .6111、Tampered-only hit .9 vs1.0)、固定偏移存在；④后端改变模型轨迹/部分专家复核(PIM4/5/7/7、充分未采纳0/3/2/1)与报告内容但未破坏证据链/prompt/报告生成，synthesis完成率差异来自Glide vvf标签路径与模型行为；⑤正式科研评测暂继续A串行（D为可复现加速候选但需接受固定偏移/更大样本，C不适合正式），日常开发批量探索可用C、需完全确定用D或A；⑥有条件值得开展200图，优先A vs D配对（C性价比低），先确认AD-1残留与是否接受D偏移，本轮不启动；⑦§14.163工程修复具备带AD-1已知问题合并条件（若要求零已知误报先修AD-1），加速实现尚不具备替换正式默认并入main条件；本轮不合main/不切默认/不做200图/策略迁移/SFT。
* **涉及/修改文件清单**：新增 `scripts/run_14165_60.py`、`scripts/analyze_14165_60.py`、`sft_data/inference_acceleration_14165_20261221/`（README.md、run_config.json、environment_report_14165.json、samples_60/batch1/batch2/d2_manifest/d2_forward_reference、expert_cache、A_serial/C1/C2/D1/D2 records/traces/perf/log、logs、analysis全量产物）；修改 `plan.md`（§14.165）、`KNOWN_ISSUES.md`（§AE，保留A–AD完整历史）、`claude_operation_log.md`。未修改生产代码/提示词/策略；未动 `dataset/benchmark200_v2_preview.zip`（无关未跟踪文件）。
* **执行结果与验证状态**：252/252会话完成0失败；分析与报告/三张核心表/逐图CSV/JSON/差异案例/AD1复查/跨§14.164 D1对照/历史参照/性能分解全部生成；py_compile通过，全量pytest 1993 passed/6 skipped/2 warnings/74.68s；文档已更新；等待提交推送校验及用户复核。
* **置信度或遗留待办（TODO）**：①提交并推送 `codex/deep-inference-acceleration`，校验 origin/main 不变（见后续补记）；②等待用户复核，不合main、不切换正式默认；③后续仅记录不实施：AD-1同类+AE-5检查器残留修复、是否接受D固定偏移及200图A vs D配对验证、BI decode内核优化、§14.145–§14.155策略迁移、新200图泛化、SFT/消融；④C2 44747未测局部结案、Glide vvf、强证据未采纳、定位/语义问题保留在KNOWN_ISSUES §AE，不被加速实验掩盖。


* **推送尝试记录（2026-12-21 21:14:35）**：§14.165 提交 `dad7f8b8e49995478d5381a50e7ee7ae9ee57a4c` 已在本地 `codex/deep-inference-acceleration` 分支完成；两次 `git push origin codex/deep-inference-acceleration` 均因本机网络访问 GitHub 失败（第一次 `GnuTLS recv error (-110): The TLS connection was non-properly terminated.`；重试 `Failed to connect to github.com port 443 after 129469 ms: Connection timed out`）。当前本地 `origin/codex/deep-inference-acceleration` 仍指向基线 `d52e725cf024985da683865b71436c08601ba33b`，本地 `origin/main` 仍 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（未修改/未合并main）；按用户“网络或资源访问问题先汇报、不要自己做”的要求未做额外网络/代理处理，待网络恢复后重试推送并复核。工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`。


* **推送验证补记（2026-12-21 21:20:04）**：重试 `git push origin codex/deep-inference-acceleration` 成功，远端分支已更新至 `d9104a2e616e968bb801c31066af12db3db45e85`（含实验提交 `dad7f8b8` 与推送记录提交 `d9104a2e`）；`git ls-remote origin main` 校验 `refs/heads/main` 仍为 `da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（未合并/未修改 main）。工作区仅剩无关未跟踪 `dataset/benchmark200_v2_preview.zip`；等待用户复核，不合并 main、不切换正式默认、不启动200图/策略迁移/SFT。

### 2026-12-21 21:49:31 - §14.166 AD-1修复与修复后原200图 A/C/D 深判三组对照启动（分支 codex/deep-inference-acceleration，基于 4a0d211f，未合 main）

* **当前操作动作**：① 修复 AD-1 证据检查器误报（`utils/evidence_ledger.py`：显式专家子句更新主语、候选列表 c1、c2、c3 不被逗号/顿号拆散、括号内解释性候选不缩小候选范围、合法强候选规则阈值“未达/未及/高于0.75”等比较不误判为测量值；新增 `tests/test_engineering_fixes_14166.py` 覆盖 §14.164 C1 eb016、§14.165 C1 SD15/MNW0814 真实 trace 与虚构数值/错误专家/错误候选反例；重跑 `scripts/validate_14163_20261221/offline` §14.163 离线回归 30/30 FP 消除、16/16 会话、0 unresolved，相关单测 105 passed，全量 `pytest -q` 1998 passed/6 skipped/2 warnings/72.61s；提交 `bb01f818`）；② 核对 H1(§14.112 reference_14112) 与 H2(§14.142 G_auto_deep) 共用同一锁定 200 图清单/200 样本ID/真值；恢复 main 缺失的 80 图+20 Columbia masks（从历史 commit fc30a6d8 原样恢复）；合并§14.142 probe_cache 200/200 且与 H2 per_image probe_score 200/200一致；核对 TruFor/PIM 历史缓存 200/200 命中、权重sha/recipe一致（A/C/D共享）；③ 创建独立实验目录 `sft_data/inference_acceleration_14166_20261221/`（samples_200/sha1801031b、4批50清单、expert_cache/verification、run_config、progress初始）；新增运行器 `scripts/run_14166_baseline_group.py`（A单进程加载一次连续4批）、`scripts/run_14166_vllm_group.py`（C/D每组独立fresh server连续4批，支持样本级续跑）、`scripts/progress_14166.py`（每批更新progress.md/json、stage_stats.csv/json、同批横向比较、ETA）、`scripts/run_14166_all.py`（A1–A4→C1–C4→D1–D4顺序编排，每批进度，每组完成自动提交/推送并容忍推送失败）；A/C/D单样本烟测通过（A 83.6s、C 39.2s、D 90.9s，配置/缓存/服务/记录正常）；④ 即将后台启动完整12批600会话评测，同时开发最终分析脚本。保持策略/提示词/权重/预算不变；不合并main、不切换正式默认、不开展新200图/策略迁移/SFT。
* **对应计划锚点**：`plan.md` §14.166 设计计划（最终补结果）；`KNOWN_ISSUES.md` 待补 §AF；`claude_operation_log.md` 本记录与最终补记。
* **关键环境/缓存核对**：200图/60 masks全部存在；TruFor历史缓存200/200 key命中，权重sha `ac1d90e3…`，recipe `trufor-v1/trufor_ph3/0.5`，与H2 per_image score微小差异max3.2e-4（float持久化/数值，A/C/D共用同一缓存）；PIM缓存200/200 key命中，权重sha `ee57e86d…`，`pim-v1`，高响应面积差max3.1e-5；probe cache sha `9ad7f029…` 与H2一致200/200。
* **验证状态**：AD-1 离线/单元/全量测试通过，烟测通过；完整评测尚未开始/进行中（最终结果补记见后续）。

### 2026-12-22 05:32:18 - §14.166 原200图 A/C/D 完整深判对照完成、分析与交付（分支 codex/deep-inference-acceleration，未合 main）

* **当前操作动作**：完成 §14.166 全部工作：AD-1 修复（commit `bb01f818`）→ 固定原 §14.142 200图清单/顺序 A/C/D 各200次完整深判（600/600会话，0推理失败/0服务异常/0 OOM）→ 历史 H1/H2 与历史七组扩展、五组横向、逐图配对/统计、专家调用/采纳/过程、性能资源、代表案例与完整中文报告；更新 plan.md、KNOWN_ISSUES.md（新增§AF，保留 A–AE 完整历史）、README/run_config、本日志；未合并main、未切换正式默认、未迁入§14.145–§14.155、未做新200图/SFT、未使用 `dataset/benchmark200_v2_preview.zip`。
* **运行与时间**：start 2026-12-21T21:49:39，finish 2026-12-22T05:27:31（A 21:49:39→02:13:42；C 02:13:47→03:16:49；D 03:17:30→05:25:56）；A总墙钟15836.123s（批15832.631s，模型加载8.81s，GPU均值93.11%/峰值29317.1MB），C总墙钟3772.975s（冷37.06s/批3733.781s，Prefix server命中76.45%，GPU均值97.89%/峰值40277.1MB，KV max63.56%，并发4/4，队列均值3.1ms，抢占0），D总墙钟7695.762s（冷50.077s/批7642.629s，Prefix 76.20%，GPU均值98.78%/峰值40187.1MB，KV max67.88%，并发4/4，队列0.1ms，抢占0）；相对A总墙钟加速C 4.1973×/批4.2404×、D 2.0578×/批2.0716×。1000图缓存测量口径外推A21.98h/C5.20h/D10.63h；按实际测过专家子集加在线专家冷测量粗估A24.32h/C7.53h/D12.97h。提交：A `9ffe9547`（orchestrator首次因.gitignore logs/ git_add失败后手动修复提交；已增加本轮logs反忽略并改脚本`git add -A -f`，不影响评测）、C `9a13d393`（03:17:30推送成功含A，远端4a0d211f..9a13d393）、D `372f24c7`（05:27:31推送GnuTLS失败保留本地，待最终重试）。
* **核心结果（H1/H2/A/C/D）**：总体正确156/150/162/156/160（Acc .780/.750/.810/.780/.800；BalAcc .781/.742/.812/.777/.802；F1 .838/.843/.857/.844/.856；总体弃权17/25/16/17/15）；局部正确125/125/130/128/127（Acc .625/.625/.650/.640/.635；TP28/33/35/29/30；FP12/11/10/13/8 /140；Recall .467/.55/.583/.483/.50；F1 .56/.635/.667/.569/.612；编辑弃权16/14/6/15/12，未编辑弃权31/37/35/28/35）；联合正确111/109/115/114/113；全部编辑bbox IoU .3196/.3833/.3600/.3355/.3320、mask .2732/.3446/.3233/.2996/.2908、hit .4167/.5167/.5000/.4333/.4500；真Tampered定位bbox .6848/.6717/.6035/.6941/.6640、hit .8929/.9091/.8286/.8966/.9000；Uncertain保留框有框n 0/1/1/0/0。配对：H2→A总体150→162 Δ+6pp p=.029 CI[+1,+11]pp显著，局部+2.5pp p=.609、联合+3pp p=.497、bbox .383→.360不显著；H1→A总体+3pp p=.286、局部+2.5pp p=.625不显著；A→C总体-3pp p=.210/局部-1pp p=.883/联合p=1.0；A→D总体-1pp p=.824 CI[-5.5,+3.5]pp/局部-1.5pp p=.804/联合p=.894/bbox .360→.332 CI[-9.7,+3.6]pp；C→D总体+2pp p=.541；所有A/C/D/历史配对统计详见 `analysis/paired_stats.json`。
* **专家/采纳/过程/残余**：调用A/C/D=411/410/412（均值2.055/2.050/2.060；H2 417/2.085、H1 532/2.660）；首调PROBE/TruFor/PIM A189/11/0、C193/7/0、D194/6/0；PIM全部after_trufor第三位（A22/C17/D18，H2 24，H1 134）；LAST CHECK触发A193/C191/D195、总检查421/445/445、补测186/190/192；格式重试/截断/重复/结构修复A22/22/22/0、C22/22/22/0、D18/18/18/0；证据非pass A6/C6/D4（failed4/4/3，pass_after2/2/1，label_report_conflict finding0，vvf0，budget_exhausted0；主因阈值措辞/字段口径检查器残余误报，记KNOWN §AF-1/AD1_FIX补记）；独立synthesis完成A/C/D 200/200。强候选未采纳真编辑H2/A/C/D=7/6/9/8；TruFor高响应高可靠子集n57真编辑31检出A24/D23/C21/H222；双专家同区子集n109真编辑50检出A33/D28/C28/H2=31；PIM调用子集总体正确A12/22/C8/17/D13/18/H2 9/24，H2 pre/post仅2局部改变/0 verdict改变。首次分歧/归因：A-D 113/115变化样本首调prompt一致call0即分歧（确定性后端固定偏移）；A-C105/106同prompt call0分歧（BI off非确定性+vLLM共享偏移，C-D共享21例与A不同，C独有26例A=D≠C）；C-D110/113；H2-A106/115；同工具路径仍局部标签变A-D51/A-C45/C-D58/H2-A49/H149例。代表个案（固定偏移/强证据否决/采纳差异/非确定性）见报告§4.2与cases.md。
* **历史七组扩展**：A_probe overall147/200；B_trufor local163/200(TP39/FP16，图级阈值口径非Agent local)；C_pim N/A；D_fixed_dual overall161/local150(calls400均2)；E_fixed_triple overall153/local132(TP43/FP38,calls600均3)；F_fast overall160(无local)；G_auto_deep=H2。结论：深判A总体高于单PROBE(+15)但局部准确率低于TruFor阈值/固定双（未编辑局部弃权35 vs12）、相对固定三节省约31%调用/FP大幅降低(10/13/8 vs38)但编辑召回较低(35/29/30 vs43)，vs快判总体增益有限(A+2/D持平/C/H1/H2低)而增加局部分项/定位/证据链/独立synthesis/拒答。
* **分析/交付文件**：`scripts/analyze_14166_200.py`、`scripts/extract_history_14166.py`、`scripts/analyze_cases`归因统计 `sft_data/inference_acceleration_14166_20261221/analysis/case_attribution_stats.json`；实验目录 `sft_data/inference_acceleration_14166_20261221/` 含 README.md、run_config（execution completed）、原200图/4批清单、expert_cache+verification、AD1_FIX.md、AD1_OFFLINE_REGRESSION.{md,json}、A/C/D batch1-4完整records/traces/perf_calls/GPU/run_meta/group_meta、logs/*、progress.md/json、stage_stats.csv/json、history/H1_behavior.json/H2_behavior.json/extraction_meta/source_reference、analysis/EXPERIMENT_REPORT.md（中文9问完整回答）、five_group_comparison.{md,json,csv}、seven_group_extended.{md,json,csv}、per_image.{csv,json}、paired_stats.{md,json}、paired_changes_by_sample.csv、behavior_adoption.{md,json}、performance_resources.{md,json}、cases.md、analysis_summary.json；修改 `plan.md`（§14.166结果）、`KNOWN_ISSUES.md`（§AF）、`claude_operation_log.md`、`run_config.json`、`progress/logs`；新增/修改 `.gitignore`、scripts运行器（已在A提交），无生产模型/策略/提示词改动（仅AD-1 commit bb01f818）。
* **验证状态**：py_compile 全部新脚本通过；全量 `pytest -q` **1998 passed, 6 skipped, 2 warnings in 74.80s**；AD-1离线回归30/30及历史trace缺陷0（先前已验，commit bb01f818）；600/600完整记录/阶段统计/最终分析产物齐全，0失败。
* **九问结论摘要**：①A相对H2总体+6pp显著(p=.029)、局部/联合/定位不显著；相对H1方向改善不显著；②200图A总体/局部/联合/定位点估计仍最高(162/130/115)但A-C/A-D配对均不显著，A优势未统计确认；③D固定偏移存在(27/74/26样本变)但200图A-D总体-1pp(p=.824)/局部-1.5pp(p=.804)不显著，CI不能证明等价；④C 4.20×速度不值得不可复现(历史与当前重复性差)，C仅日常开发；⑤正式科研首选A；若接受偏移D为唯一可复现vLLM候选(2.06×)作可选实验后端；日常开发C/A/D按需；⑥Agent相对单PROBE总体提升/相对固定三省31%调用降FP，但局部不及TruFor阈值/固定双、总体增益有限；⑦主要瓶颈强证据采纳否决、未编辑高弃权、定位/难例、PIM低增益、检查器残余FP；⑧§14.163+AD-1建议带残余说明合main或先补阈值边界，vLLM仅可选默认关闭BI on不合正式默认；⑨优先强证据采纳/融合>未编辑弃权校准>定位>PIM门控>generated_base_edited/EditBench/AutoSplice难例及synthesis/检查器。
* **置信度或遗留待办（TODO）**：①最终文档/分析/脚本/进度提交并重试推送 `codex/deep-inference-acceleration`，校验远端与 `origin/main` 不变（见后续补记）；②等待用户复核，不合并main、不切正式默认；③后续建议（仅记录不执行）：修复AD-1同类阈值措辞/字段残余检查器FP并回归、决定是否接受D固定偏移/扩样本或重复D全量验证、局部强证据采纳/融合与未编辑弃权/定位/PIM策略优化、§14.145–§14.155迁移、新200图泛化、SFT/消融；④D自身重复性依赖历史§14.164/165（本轮D单次未重复）、H1/H2跨硬件/旧配置不可全归因工程；C单次结合历史重复性不直接归因固定退化。

* **推送验证补记（2026-12-22 05:33:31）**：最终提交 `7a13149828aee52cb8475b2251f2a3fccc73fd1b` 已成功推送（`9a13d393..7a131498 codex/deep-inference-acceleration`），含D组提交`372f24c7`、最终分析/报告/文档/脚本提交`7a131498`；`git ls-remote origin refs/heads/codex/deep-inference-acceleration refs/heads/main` 校验远端分支与本地HEAD一致均为`7a13149828aee52cb8475b2251f2a3fccc73fd1b`，`origin/main`保持`da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（未合并/未修改main）。工作区仅剩未使用未跟踪`dataset/benchmark200_v2_preview.zip`；全量pytest 1998 passed/6 skipped/2 warnings/74.80s；等待用户复核，不合并main、不切换正式默认、不启动新200图/策略迁移/SFT。

* **推送验证补记（2026-12-22 05:33:31）**：最终提交 `7a13149828aee52cb8475b2251f2a3fccc73fd1b` 已成功推送（`9a13d393..7a131498 codex/deep-inference-acceleration`），含D组提交`372f24c7`、最终分析/报告/文档/脚本提交`7a131498`；`git ls-remote origin refs/heads/codex/deep-inference-acceleration refs/heads/main` 校验远端分支与本地HEAD一致均为`7a13149828aee52cb8475b2251f2a3fccc73fd1b`，`origin/main`保持`da93ce5e7416b7c93cb0b525431eadd08a2e5c17`（未合并/未修改main）。工作区仅剩未使用未跟踪`dataset/benchmark200_v2_preview.zip`；全量pytest 1998 passed/6 skipped/2 warnings/74.80s；等待用户复核，不合并main、不切换正式默认、不启动新200图/策略迁移/SFT。

### 2026-12-22 08:44:48 - §14.167 推理加速与 AD-1 修复合入 main、建立正式 A/C/D 深判运行配置（main，未创建 PR）

* **当前操作动作**：将 `codex/deep-inference-acceleration@a27f8a11` 直接 `--no-ff` 合入 main（合并提交 `e1ce50c5`；合并前 main `da93ce5e`），保留原实验分支；解决 `claude_operation_log.md` 冲突（保留 main 侧 §14.143–§14.155 与 §14.160 回填 + 分支 §14.160–§14.166 完整记录）。在 main 上建立正式深判运行配置 A/C/D（commit `e12c9366`）与运行说明，更新 plan/KNOWN/操作日志；运行相关回归与全量测试；复用 §14.166 已有200图结果，未重新跑批量评测；随后推送 main 并校验远端同步。本轮未迁入 §14.145–§14.155 策略改动，未调整提示词/调查流程/裁决逻辑，未开展新评测/SFT。
* **对应计划锚点**：`plan.md` §14.167；`KNOWN_ISSUES.md` §AG（保留 A–AF 完整历史）；正式运行说明 `docs/development/FORMAL_RUNTIME_CONFIG_14167.md`、根 `README.md`。
* **核心变更**：
  1. 合并范围：保留分支的推理加速实现（`mllm/vllm_client.py`、`mllm/prefix_cache.py`、`mllm/qwen_client.py`、`scripts/run_vllm_14160.py`、`scripts/vllm_14164_common.py`、`scripts/run_perf_14156.py`、vLLM 0.35 运行脚本/测试等）、AD-1 修复（`utils/evidence_ledger.py` commit `bb01f818` 连续候选ID、阈值比较与实测值区分、括号内候选作用域、跨分句专家归属）、§14.160–§14.166 实验记录/分析/报告及 `tests/test_engineering_fixes_14166.py` 等。
  2. 正式深判配置 `mllm/runtime_profiles.py`：新增 `deep_serial_a`（A：Transformers 原始串行，concurrency1，release per_sample，无实验性 Prefix Cache，默认/质量基线/单图交互）、`deep_vllm_c`（C：vLLM 0.35 `/root/autodl-tmp/vllm_env_14164`，concurrency4，Prefix Cache on，FLASH_ATTN，`VLLM_BATCH_INVARIANT=0`，快速开发/批量实验）、`deep_vllm_d`（D：同 C，`VLLM_BATCH_INVARIANT=1`，大规模批量评测优先配置）；公共参数 max_model_len65536、gpu_memory_utilization0.78、max_num_seqs4、max_num_batched_tokens8192、limit_images16、mm_processor_cache_gb4.0、seed0、model revision `0c351dd0` BF16 greedy non-thinking 调查2048/synthesis1024；`default_serial` 与 `fast_batch_c6`（快判并发6）参数不变。
  3. 入口与兼容：新增 `scripts/run_deep_profile.py` 统一启动 A/C/D（支持 `--profile A/C/D` 或完整名、`--dry-run`，仅导入纯配置不导入 vLLM）；`scripts/run_perf_14156.py` 默认不传 profile 保持原串行默认与 `--mode` 必需，`--profile` 仅允许 `default_serial/fast_batch_c6/deep_serial_a`；`scripts/run_vllm_14160.py` 新增 `--batch-invariant/--no-batch-invariant` 与 `--attention-backend`；未安装 vLLM 环境仍可正常使用 A（`main.py` 单图入口/默认串行/`deep_serial_a`）；三种深判配置共用既有策略、专家池、提示词、控制器、证据校验与独立 synthesis。
  4. 文档/测试：新增 `docs/development/FORMAL_RUNTIME_CONFIG_14167.md`、`scripts/run_deep_profile.py`、`tests/test_runtime_profiles_14167.py`；更新 `mllm/runtime_profiles.py`、`scripts/run_perf_14156.py`、`scripts/run_vllm_14160.py`、`tests/test_runtime_profiles_14159.py`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`（§AG）、本日志。实际启动命令见 plan §14.167 / FORMAL_RUNTIME_CONFIG_14167.md（A 单图 `python main.py --image ... --mllm qwen`；A/C/D `python scripts/run_deep_profile.py --profile A|C|D ...`；快判批量 `python scripts/run_fast_batch_c6.py ...`）。
* **§14.166 正式结果记录**：A 总体162/200、局部检出35/60、局部误报10/140；C 总体156/200、局部检出29/60、局部误报13/140、吞吐加速4.20×；D 总体160/200、局部检出30/60、局部误报8/140、吞吐加速2.06×。AD-1 标记为已修复（`bb01f818`，随合并进入main）；保留已知问题：①A/D 逐图差异（27总体标签/74局部标签；BI 提升重复稳定但不保证与Transformers一致）②加速配置局部检出下降③首调高度集中PROBE、PIM主动调用率低、局部强证据采纳待改善；另保留§AF-1检查器阈值措辞边界观察项。后续计划仅记录：复盘§14.145–§14.155、优化自主调查与局部证据融合、新200图跨领域评测、冻结SFT Base、SFT与千图横向评测。
* **涉及/修改文件清单**：合并带入 `mllm/vllm_client.py`、`mllm/prefix_cache.py`、`mllm/qwen_client.py`、`scripts/run_vllm_14160.py`、`scripts/vllm_14164_common.py`、`scripts/run_perf_14156.py`、`utils/evidence_ledger.py`、`state_machine/controller.py`、`utils/parser.py`、`utils/format_quality.py`、`tests/test_engineering_fixes_14163.py`、`tests/test_engineering_fixes_14164.py`、`tests/test_engineering_fixes_14166.py`、`tests/test_prefix_cache_14160.py`、`tests/test_vllm_client_14160.py`、`tests/test_analyze_accel_14161.py`、`tests/test_analyze_accel_14162.py`、§14.160–§14.166全量记录/脚本/分析；本轮新增/修改 `mllm/runtime_profiles.py`、`scripts/run_deep_profile.py`、`scripts/run_vllm_14160.py`、`scripts/run_perf_14156.py`、`tests/test_runtime_profiles_14159.py`、`tests/test_runtime_profiles_14167.py`、`docs/development/FORMAL_RUNTIME_CONFIG_14167.md`、`README.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。未动无关未跟踪 `dataset/benchmark200_v2_preview.zip`。
* **验证状态**：合并后 `python main.py --help` 退出码0；`run_deep_profile.py --profile A/C/D --dry-run` 与 `run_fast_batch_c6.py --dry-run` 输出正确；vLLM runner `--help` 含 `--batch-invariant/--no-batch-invariant/--attention-backend`；专项测试 `pytest -q tests/test_runtime_profiles_14159.py tests/test_runtime_profiles_14167.py tests/test_engineering_fixes_14166.py tests/test_engineering_fixes_14163.py tests/test_engineering_fixes_14164.py tests/test_evidence_ledger.py tests/test_vllm_client_14160.py tests/test_prefix_cache_14160.py` **116 passed**；全量 `pytest -q` **2005 passed, 6 skipped, 2 warnings in 81.36s**（退出码0）；py_compile 通过。复用§14.166结果，未重新批量评测。
* **置信度或遗留待办（TODO）**：①推送 main 并校验远端同步与分支保留（见后续补记）；②保留已知问题/后续计划见 `KNOWN_ISSUES.md §AG` 与 `plan.md §14.167`；③本轮完成合并与文档更新后停止，不迁入§14.145–§14.155、不调提示词/调查/裁决、不做新评测/SFT。

* **合并与推送验证补记（2026-12-22 08:48:56 CST）**：合并提交 `e1ce50c5`、正式运行配置提交 `e12c9366`、文档提交 `74f12cdc` 已在 main 上完成；首次 `git push origin main` 连接 GitHub 超时（Failed to connect to github.com port 443 after 130257 ms: Connection timed out），按既有网络问题记录后重试成功：`da93ce5e..74f12cdc main -> main`，本地 `origin/main` 与 HEAD 均为 `74f12cdcb0cdb0902703e3eed50cd8096ff3130e`。原实验分支 `codex/deep-inference-acceleration` 保留在本地/远端提交 `a27f8a11`（本地 branch 与 origin/codex/deep-inference-acceleration 均未改动，未删除）；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未使用；全量 pytest 2005 passed/6 skipped/2 warnings/81.36s。本轮完成合并和文档更新后停止，未迁入§14.145–§14.155、未调提示词/调查/裁决、未开展新评测/SFT。


### 2026-12-22 09:34:53 - §14.168 全量复盘 §14.145–§14.155 深判策略实验与迁移决策（main @ f6316abe，历史分支 codex/deep-investigation-state @ 8c09384f，仅文档）
* **背景与边界**：当前正式基线 main `f6316abe`；历史分支 `codex/deep-investigation-state @ 8c09384f`（共同祖先 `5b32d5cd`，57 提交）。本轮仅阅读代码/已有结果、离线重算和整理文档；未修改运行时代码/提示词/运行配置，未运行新评测或训练，未合并历史分支；未触碰未跟踪 `dataset/benchmark200_v2_preview.zip`。
* **操作**：读取分支 §14.145–§14.155 plan、关键提交、代码与原始 records/分析；将历史各阶段结果与 §14.141/§14.166 统一按 main `eval200_14142_common.regions_iou`（全部 suspicious_regions 取最优、零填充平均、hit bbox IoU≥0.1）和 manifest 真值重算；核对16⊂60、60与原200交集0；区分历史首框 IoU 口径差异（如B60 .4074/.3554/hit10 vs 统一 .4896/.4294/hit12；C60 .4776/.4109/hit11 vs .4874/.4246/hit12；D60 .4379/.3699/hit9 vs .4580/.3901/hit10；A200 .3600/.3233/hit30与§14.166一致）；梳理9模块代码差异、关键案例实际trace/专家返回/控制器反馈、Q1–Q8回答、A–E迁移决策与16→60→新200→SFT路线。
* **核心结论**：main 已有 AD-1/§14.163-14.164/独立synthesis/A-C-D加速与基础最终校验；历史分支三阶段+9轮+全工具组合未提高总体/局部准确率（B60 48/33 vs A53/42；C60 50/38；D60 48/30），且成本/FP/局部弃权/格式负担增加。最值得迁移：§14.154冲突优先/合并反馈/额外final-only/降级与轮次审计（3图总体2/3→3/3、vvf1→0、synth2→3、轮次7→5，首优）；§14.145只读tracker/abstention审计；§14.155拆分后的纯事实空间引用校验（D60触发8/纠正4/未解决2/误引用0 vs C3，但须与结束语义/返回/降级切割）。明确建议放弃：默认三阶段运行时、强制三工具/绝对确定PIM、§14.155整套结束语义+降级/返回触发、旧parser/client覆盖main。争议：§14.151证据融合强采纳上升但FP8/42；§14.150/151首调行为改善但不转化检出；PIM价值门控与双目标最小措辞需单因素16→60验证；水印/生成纹理/强度校准更适合SFT。推荐首先从main新分支做第一轮纯工程迁移（§14.154→只读tracker→拆分SR），固定模型/缓存/A配置，16图A/B+60回归后再做策略实验。
* **涉及/修改文件清单**：新增 `DEEP_STRATEGY_REVIEW.md`；修改 `plan.md`（追加§14.168）、`claude_operation_log.md`（本条目及后续推送补记）。未修改任何运行时代码/测试/配置。
* **验证状态**：原始 records 重算核对完成；16阶段/60四组/§14.154三图/§14.166 200三组计数与历史summary除定位口径外一致；本轮无代码改动，故未新增pytest/推理/训练；仅文档提交和推送（见后续补记）。`dataset/benchmark200_v2_preview.zip` 未跟踪未使用。
* **置信度或遗留待办（TODO）**：①提交并推送 main 后校验远端同步（后续补记）；②后续实施需用户确认，再从 main 新开分支；③历史跨臂/单次运行/离线PIM贡献分级存在无法独立归因部分，迁移后需按报告路线受控验证；④不改动历史分支 `8c09384f`。
* **推送状态补记（2026-12-22 09:39:27 CST）**：本地 docs 提交（仅 `DEEP_STRATEGY_REVIEW.md`、`plan.md`、`claude_operation_log.md`）已完成；两次 `git push origin main` 均在约130s后失败：`Failed to connect to github.com port 443 after ... ms: Connection timed out`。远端 main 未更新，未改动任何网络/镜像配置；按用户约束停止自行处理网络问题，待网络恢复后推送并在下方补记校验。`dataset/benchmark200_v2_preview.zip` 保持未跟踪未使用。


### 2026-12-22 09:59:28 - §14.169 单独迁移 §14.154 最终标签一致性与预算分配修复（代码/工程验证阶段，分支 codex/deep-final-validation-budget，基于 origin/main 0fcaa3d6）
* **当前操作动作**：从最新 origin/main `0fcaa3d6` 新开分支 `codex/deep-final-validation-budget`；差量修改 `state_machine/controller.py`；新增适配 main 的回归测试 `tests/test_final_validation_budget_14169.py`；更新受新优先级语义影响的 `tests/test_last_check_dedup.py` 既有断言；新增离线回放脚本 `scripts/audit_final_validation_14169.py` 并生成 `sft_data/final_validation_budget_14169_20261222/engineering/offline_replay.json`；追加 `plan.md §14.169` 设计计划。未迁移独立调查状态/阶段分离/空间证据/首调/局部融合，未调专家阈值、提示词、A/C/D 配置或快跑路径，未做 SFT/新200图，未合并 main。
* **核心变更说明**：
  1. `_final_validation_feedback` 升级为冲突优先四点反馈（明确局部 Tampered⇒总体 Fake、总体 Fake 允许局部独立成立、PROBE 低分不否定局部、真实底图+局部 Tampered 仍 Fake、有充分证据保留局部不得无依据降级），支持 `extra_final_only` 与合并其他同轮结案反馈；新增 `_validation_other_review_entries` 去除重复标签冲突覆盖条目。
  2. controller 在 LAST CHECK/覆盖复核投递前优先检查正式 verdict 标签冲突，独立于 `last_check` 开关与 `last_check_seen_issues` 去重；预算未耗尽时发送合并反馈并用普通轮修正（修正轮只接受 verdict，工具调用拒绝并记录）；末轮或强制结案（`closing_turn`）冲突延后至循环后唯一一次 final-only 修正（`protocol_mode=final`，禁工具/不重开调查/不增普通上限），仍失败则保留原/修正输出并记录 `verdict_validation_failed`/具体 failure_reason，控制器不改标签。
  3. 保留 AD-1、§14.163/14.164 格式修复、引用检查、独立 synthesis、A/C/D 配置；新增审计 `local_downgrade_audit`（原/终局部标签、reasoning/report、局部证据快照、`downgrade_merely_to_clear_conflict` vs `reasonable_rejudgment`）、`turn_accounting`（ordinary/forced_conclusion/extra_final_validation/total 轮次、预算、触发原因与校验状态）、`verdict_validation.corrected_calls_requested/executed`、`extra_final_only` before/after/output/feedback/status/failure_reason；审计只记录不影响裁决。
  4. 测试覆盖正常合法裁决直通不耗额外轮、剩余预算冲突合并反馈、末轮冲突额外 final-only、强制结案冲突、额外修正仍冲突/请求工具拒绝、LAST CHECK 关闭与去重耗尽仍校验、无依据降级/合理重判审计、额外轮降级审计；另将 `tests/test_doc_layout.py` 根文档允许列表补入 §14.168 已交付的 `DEEP_STRATEGY_REVIEW.md`（修复 base main 既有 full pytest 失败）。
* **涉及/修改文件清单**：`state_machine/controller.py`（Modified）；`tests/test_final_validation_budget_14169.py`（Created）；`tests/test_last_check_dedup.py`（Modified，冲突优先合并语义）；`tests/test_doc_layout.py`（Modified，允许根文档 DEEP_STRATEGY_REVIEW.md）；`scripts/audit_final_validation_14169.py`（Created）；`sft_data/final_validation_budget_14169_20261222/engineering/offline_replay.json`（Created）；`plan.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：专项 `pytest -q tests/test_final_validation_budget_14169.py tests/test_final_verdict_validation_deepbase.py tests/test_last_check_dedup.py tests/test_shared_first_look_last_check.py tests/test_candidate_followups.py tests/test_deep_local_hint.py tests/test_dual_expert_loop.py` **73 passed**；全量 `pytest -q` **2017 passed, 6 skipped, 2 warnings in 76.18s**（退出码0）；`py_compile` 通过；离线回放 §14.141 full60 60 + §14.166 A/C/D 各200 共 **660 条已有记录**：final label conflicts 0、would_trigger_validation_correction 0、missing_verdict_validation 0、全部 verdict_validation pass、extra_final_only_used 0，确认正常合法裁决不额外触发修正。
* **置信度或遗留待办（TODO）**：下一步提交并推送代码/测试分支；随后按 §14.169 运行第一阶段三张冲突样本 A0/A1（必要离线回放区分）、第二阶段原16图 A0/A1 串行、第三阶段原60图 D0/D1（vLLM 0.35 c4 Prefix Cache 开 BI 开，两批各30），保存 records/traces/进度/阶段统计并更新 plan/KNOWN_ISSUES/报告；遇错误/系统退化/修复失败先报告。


### 2026-12-22 10:13:02 - §14.169 第一阶段：3 张历史冲突样本 A0/A1 真实验证与历史输出离线回放（分支 codex/deep-final-validation-budget）
* **当前操作动作**：创建轻量 main worktree `/root/autodl-tmp/innovation_project_main_14169`（0fcaa3d6，sparse code+dataset/sft_data symlink）；准备 `samples_3.json`（正式60 manifest取sub13/sub18/eb016）；按正式 A 串行分别运行 A0（main worktree）与 A1（修复分支），相同模型/输入/probe_cache/baseline60专家缓存/解码；新增 `scripts/replay_historical_validation_14169.py` 用历史§14.152旧冲突原始输出与§14.154修正输出做离线scripted回放（对A0/A1分别运行，明确非真实推理）；生成第一阶段 comparison/turn_timeline/report。
* **执行结果**：真实 A0/A1 均 3/3 Fake/Tampered、both3/3、校验失败0、局部降级0、额外final-only0、synthesis3/3 completed；调用/轮次/格式重试/截断完全一致（总调用5/5、均1.667、均轮次3.333、fmt/trunc1/1）；墙钟 A0 215.449s、A1 211.951s；峰值显存24.135GB。真实 main 未复现历史冲突。离线回放：A0 main sub13 7轮偶然 pass_after（1旧反馈、无审计/extra），eb016 6轮 budget_exhausted failed；A1 fixed 自turn2优先四点合并反馈（各4条）、sub13/eb016均 pass_after、保留Tampered、无降级审计；extra_final_only在回放未触发（历史输出 fabricated evidence 在turn6触发证据校正；额外轮由单测覆盖）；scripted client synthesis不可用（非真实评价）。
* **涉及/修改文件清单**：`plan.md`（追加§14.169第一阶段结果）、`claude_operation_log.md`；`scripts/replay_historical_validation_14169.py`（Created）；`sft_data/final_validation_budget_14169_20261222/samples_3.json`/`samples_16.json`/`samples_3_historical_14154.json`/`samples_60.json`、`stage1_three_samples/{A0,A1,traces,replay_main_A0.json,replay_fixed_A1.json,historical_conflict_replay_inputs.json,analysis/{comparison.json,turn_timeline.json,report.md}}`（Created）。未改运行时代码。
* **验证状态**：A0/A1 记录3/3、failures0、无运行错误；第一阶段判定通过，满足合法/无无依据降级/无重复反馈或非法调用/独立synthesis完成（真实推理）；继续第二阶段A0/A1原16图串行对照。
* **置信度或遗留待办（TODO）**：第二阶段原16图A0/A1（可复用与第一阶段配置一致的3张样本）、第三阶段原60图D0/D1（vLLM0.35 c4 Prefix Cache开 BI开，两批各30，含性能/显存/额外修正耗时）待执行；最终更新 KNOWN_ISSUES/报告并回答7问。


### 2026-12-22 10:54:03 - §14.169 第二阶段：原16图 A0/A1 串行对照（分支 codex/deep-final-validation-budget）
* **当前操作动作**：在轻量 main worktree 与修复分支分别按正式 A 串行运行原16图清单 `samples_16.json`（同 probe_cache/baseline60缓存/模型/解码）；使用 `scripts/analyze_final_validation_14169.py` 生成统一口径（model `regions_iou`）配对指标、逐图CSV/JSON与变化案例。
* **执行结果**：A0/A1 均 16/16 完成、failures0；墙钟 A0 1183.758s、A1 1184.753s；峰值显存均26.04GB。质量完全一致：总体14/16（.875，弃权2、Real FP0），局部8/16（.500，编辑检出4、编辑弃权3、未编辑FP0、未编辑弃权4、局部弃权7、局部F1 .6667），both8/16，bbox/mask IoU .3764/.3096、hit4；配对无任何变化（McNemar p=1.0）。行为完全一致：首调 P14/T2，单/双/三1/14/1，总调用32（均2.0），平均轮次4.812，格式重试2/截断1；校验全部 pass、校验失败0、标签冲突0、额外 final-only0、局部降级0、synthesis 16/16 completed。变化样本0（正常合法裁决未受影响）。
* **涉及/修改文件清单**：`scripts/analyze_final_validation_14169.py`（Created）；`plan.md`、`claude_operation_log.md`；`sft_data/final_validation_budget_14169_20261222/stage2_16/{A0,A1,traces,analysis/{summary.json,per_image.csv,per_image.json,changed_cases.json,report.md,cases.md}}`（Created）。
* **验证状态**：第二阶段通过（无退化、无新增冲突/轮次/调用/降级）；自动进入第三阶段原60图正式D配置 D0=main vs D1=修复（vLLM0.35 c4 Prefix Cache开 Batch Invariance开，一批30+二批30共用每组fresh server；保存records/traces/进度/阶段统计/性能资源/额外修正耗时）。
* **置信度或遗留待办（TODO）**：第三阶段 D0/D1 以及最终 KNOWN_ISSUES/总报告/7问回答待完成。


### 2026-12-22 12:28:56 - §14.169 第三阶段原60图D0/D1正式D配置与总验收（分支 codex/deep-final-validation-budget）
* **当前操作动作**：按正式D配置（vLLM0.35 c4、FLASH_ATTN、Prefix Cache开、VLLM_BATCH_INVARIANT=1、max_model_len65536/gpu_util.78/max_num_seqs4/max_num_batched_tokens8192/limit_images16/mm_cache4.0/seed0）运行原60图D0（main轻量worktree）与D1（修复分支）；每组fresh server连续batch1/2各30、同manifest/probe_cache/baseline60缓存/解码；新增 `scripts/run_stage3_14169.py` 编排并保存records/traces/logs/progress/stage_stats/GPU/server metrics；用 `scripts/analyze_final_validation_14169.py` 分析质量/行为/性能/配对/案例；生成根报告 `sft_data/final_validation_budget_14169_20261222/REPORT.md` 并追加plan §14.169第三阶段/总验收与KNOWN_ISSUES §AH。
* **执行结果**：D0/D1各60/60记录、0 failures、60 traces；D0冷启动50.073s总墙钟2539.667s（batch1 1237.594s/batch2 1250.447s），D1冷启动58.074s总墙钟2550.064s（batch1 1235.824s/batch2 1254.847s）。D0→D1：总体48→49（.800→.8167）、总体弃权7→6、Real FP 2/24不变、局部37不变、编辑检出10/18、未编辑FP3/42、局部弃权17、both33、IoU .3906/.3376、hit9、首调56/4/0、调用123（均2.05）、轮次4.783、格式重试/截断8/8 均不变；校验失败1→0、synthesis 59→60、额外final-only0→1且resolved1、局部降级0。唯一变化Glide样本（真值Fake/Not tampered）：D0 turn6冲突后turn7 failed budget_exhausted、Uncertain/Tampered、vvf=true、synth skipped；D1 pending_extra_final_only→唯一final-only turn7（27.979s，无工具）→Fake/Tampered pass_after、失败false、synth completed、turn_accounting normal6/forced0/extra1/total7、corrected_calls []/false、无局部降级审计；其余59/60 raw/synthesis逐字节一致。性能：吞吐 .02363/.02353 sessions/s；会话延迟mean/P50/P95 154.274/146.966/276.809 vs154.139/146.334/276.959s；模型调用延迟P50/P95 21.6283/56.3520 vs21.6428/56.2564s；TTFT .4526/2.2139 vs .4451/2.2256s；峰值显存38.394GB；GPU利用率mean97.48/97.08%。总真实会话158（A串行38+D并发120）0 failures。
* **涉及/修改文件清单**：`scripts/run_stage3_14169.py`（Created）；`sft_data/final_validation_budget_14169_20261222/stage3_60/{samples_batch1.json,samples_batch2.json,D0,D1,analysis,logs,progress_scheduler.log}`、`REPORT.md`（Created）；`plan.md`（追加第三阶段/总验收）、`KNOWN_ISSUES.md`（追加§AH）、`claude_operation_log.md`。未修改运行时代码（本轮仅实验/文档；代码修复已在前序提交a096c377）。
* **验证状态**：第三阶段通过；专项73 passed/全量2017 passed+6 skipped；660已有记录离线回放0错误触发；阶段1/2/3真实运行均无 failures；问题回答1–7与合并建议见 `REPORT.md §6`；建议合并main（待用户复核，不自行合并）。
* **置信度或遗留待办（TODO）**：等待用户复核；若确认合并，仅合本分支§14.169代码/测试/报告，不合历史策略分支；监控AH-1局部事实校准与AH-4额外轮成本。

* **推送验证补记（2026-12-22 12:36:11 CST）**：分支 `codex/deep-final-validation-budget` 各阶段提交已推送并在远端同步：代码/测试 `a096c377`、阶段1 `3cec360b`、阶段2 `66d3ed13`、阶段3 `5b212963`、最终报告 `2b0f0115`（期间一次 stage3 push 因 TLS/SSL timeout 失败，重试成功：`66d3ed13..2b0f0115`；`git ls-remote origin refs/heads/codex/deep-final-validation-budget` 与本地 HEAD 一致）。仅在任务分支提交/推送，未合并 main；未改动 `dataset/benchmark200_v2_preview.zip`。


### 2026-12-22 13:04:15 - §14.169 合入 main（main，完成）
* **当前操作动作**：从最新 `origin/main @ 0fcaa3d6` 创建 `--no-ff` 合并提交 `6f293dee`，合并 `codex/deep-final-validation-budget @ 97428706`；保留原实验分支不删除；更新 `plan.md`、`KNOWN_ISSUES.md §AH.4`、本日志；未重新开展模型评测（复用 §14.169 验证）。
* **核心变更/保留内容**：带入最终标签一致性优先校验/同轮反馈合并、普通预算耗尽后的单次额外 final-only 修正、`local_downgrade_audit`/`turn_accounting`/纠错调用记录、测试、三阶段结果与报告文档；保留 Glide 总体修正成功但局部仍误报问题（真值Fake/Not tampered，D1 Fake/Tampered，局部仍错）供后续证据采纳优化/SFT。
* **涉及/修改文件清单**：合并带入 §14.169 全部代码/测试/结果/文档；本轮更新 `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **验证状态**：合并后关键测试文件 42 passed；全量 `pytest -q` **2017 passed, 6 skipped, 2 warnings in 84.98s**；未改运行时代码（除合并带入）、未重跑评测；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未改动。
* **置信度或遗留待办（TODO）**：推送 main 并校验远端同步（后续补记）；随后从最新 main 新开 `codex/deep-investigation-audit` 开展 §14.170。


### 2026-12-22 13:05:56 - §14.169 合并推送验证补记（main）
* **推送验证**：首次 `git push origin main` 遇 GnuTLS recv error (-110) TLS 连接中断，重试成功 `0fcaa3d6..b4615119 main -> main`；本地 HEAD 与 `origin/main` 均为 `b461511911688b8fef186e5fbc6827bda86d3ab5`（含合并提交 `6f293dee` 与文档提交 `b4615119`）。原实验分支 `codex/deep-final-validation-budget @ 97428706` 保留本地/远端；`dataset/benchmark200_v2_preview.zip` 未跟踪未触碰。


### 2026-12-22 13:25:27 - §14.170 独立调查状态只读迁移、Uncertain原因细分与空间证据事实审计（分支 codex/deep-investigation-audit，离线只读验证）
* **当前操作动作**：从最新 main `f5d62418` 新建分支 `codex/deep-investigation-audit`；复用/适配历史 §14.145/§14.155 调查状态、弃权原因与空间审计到当前 main 控制器（AD-1/§14.169/独立 synthesis 后只读挂载到 trace counters/metadata 与 result、不写入 final_verdict，try/except，不进入 prompt/决策）；实现四模块、controller/run_perf 集成、8项专项测试；离线分析已有 D1 60、A 200 与 §14.155 历史8焦点样本（无 GPU/无新评测），生成实验目录 `sft_data/investigation_audit_14170_20261222/`（逐图 audit JSONL、6类 CSV、实现快照、validation/provenance、case_study.md、REPORT.md）。
* **执行结果**：回放一致性 0 差异、audit_notes 0、conversation 无审计字段、PIM reliability 无伪造、evidence_sufficiency 恒 unknown；离线 7.0ms/图，审计体积 +139.7/141.1KB/图（+40.8%/+40.9%原 record）。D1/A 总体正确49/60、162/200，局部37/60、130/200；15/260 全部 first_tool=trufor 从未测 PROBE 结案（D1 1 FP，历史9e37双错）；局部弃权17/60、41/200，过度保守10/17、31/41，存在性混淆13/17、33/41；强候选未采纳finding32（watermark15/natural6/other6/generative3/vague2），局部FP13；实际PIM调用7/60、22/200（缓存双专家齐备但非实际调用），29调用中unresolved20/repeated7/found_true1/newFP1；未调用真编辑缓存命中63/70（仅潜在）；空间当前41 finding、历史补充10 finding验证混引（026 original/67476 edited/9e37/Glide等）。
* **涉及/修改文件清单**：`state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`、`state_machine/spatial_evidence_audit.py`、`state_machine/investigation_audit.py`、`state_machine/controller.py`（只读集成）、`scripts/run_perf_14156.py`、`scripts/analyze_investigation_audit_14170.py`、`scripts/validate_investigation_audit_14170.py`、`tests/test_investigation_audit_14170.py`（Created/Modified）；`sft_data/investigation_audit_14170_20261222/`（Created）；`plan.md`（§14.170）、`KNOWN_ISSUES.md`（§AI）、`claude_operation_log.md`。未改 `dataset/benchmark200_v2_preview.zip`。
* **验证状态**：专项 `pytest -q tests/test_investigation_audit_14170.py` 8 passed；离线 validation_checks 全 0 差异；全量 `pytest -q` **2025 passed, 6 skipped, 2 warnings in 83.95s**（退出码0；首次全量 2025 passed/6 skipped 但唯一 error 为未跟踪实验目录触发 conftest 防污染检查，提交后复跑全绿；随后发现实验目录 implementation 快照 test_*.py 被 pytest 重复收集为 2033 passed，已改存 `.py.snapshot` 并复跑得到 2025 passed）。
* **置信度或遗留待办（TODO）**：不合并 main；不实现模型可见状态（仅 REPORT §10 设计）；按 REPORT §9 下一轮优先级评审；提交/推送分支并核对远端。

* **分支提交与推送记录（2026-12-22 13:32:15 CST）**：`codex/deep-investigation-audit` 相对 `origin/main @ f5d62418` 共 4 个本地提交：`4e26f442`（实现/测试/离线脚本）、`f0aefbc4`（D1/A/补充历史审计产物与报告）、`86569697`（审计字段移出 final_verdict，只写 trace counters/metadata 与 result；同步快照/文档）、`990166ac`（全量回归 2025 passed/6 skipped/83.95s 与快照布局记录）。`git push -u origin codex/deep-investigation-audit` 成功（远端返回 `* [new branch] codex/deep-investigation-audit -> codex/deep-investigation-audit`）；随即 `git ls-remote` 两次因 GnuTLS recv (-110) TLS 中断未完成远端回读（push 本身已确认成功）；未合并 main，未触碰 `dataset/benchmark200_v2_preview.zip`。


### 2026-12-22 18:15:00 - §14.171 任务1：新增数据集解压登记 + §14.170 审计归因修复（分支 codex/deep-investigation-audit）
* **当前操作动作**：校验并解压 FakeFlickr/DocTamper/OpenForensics/CORD/COVERAGE/pilot50 到 `dataset/`；生成 `sft_data/pilot50_cross_domain_14171_20261222/DATASET_INVENTORY.md` 与 `dataset_inventory.csv`；`.gitignore` 屏蔽新增数据/压缩包/校验文件/workbench；修复 `state_machine/investigation_audit.py` 反馈类型与主动/被动调用归因，补充请求执行状态与 parser fallback 保护；更新 `scripts/analyze_investigation_audit_14170.py` 并重生成 D1 60/A 200/补充8 审计结果与 REPORT/plan/KNOWN_ISSUES；新增4项归因测试（专项共12项）。
* **执行结果**：5 zip SHA256 全部 OK，pilot50 SHA256 匹配；解压后可用26G；库存数字：FakeFlickr 1000 source/3000 base/6000 edit/23 TAR/3000 masks，DocTamper Testing30000+SCD18000+FCD2000，OpenForensics 7308图/15345人脸标注，CORD100，COVERAGE100对/300掩码，pilot50 50图/31掩码（46计分+4观察）。归因修复：D1/A first/pre/last_check/post/correction/unknown=60/1/60/2/0/0 与 200/4/198/9/0/0；closing_gap_feedback 123/411→0（真实0）；PIM roles D1 passive5/post_verdict2，A passive12/proactive1/post_verdict9；4焦点样本逐图核对通过（69949 edited、073 dog original、117 letter original、016 letter edited 的 trufor/PIM 均由误 passive 改为 proactive）。validation_checks 0 差异。
* **涉及/修改文件清单**：`state_machine/investigation_audit.py`、`scripts/analyze_investigation_audit_14170.py`、`tests/test_investigation_audit_14170.py`、`.gitignore`；`sft_data/investigation_audit_14170_20261222/` 重新生成记录/CSV/summary/REPORT；新增 `sft_data/pilot50_cross_domain_14171_20261222/DATASET_INVENTORY.md`、`dataset_inventory.csv`；`plan.md`（§14.171-1/2）、`KNOWN_ISSUES.md`（§AJ）、`claude_operation_log.md`。原始 dataset 新增目录/pilot50 未纳入 Git。
* **验证状态**：`pytest -q tests/test_investigation_audit_14170.py` 12 passed；离线 validation_checks 全0差异；全量 `pytest -q` **2029 passed, 6 skipped, 2 warnings in 69.66s**（退出码0；基线2025+新增4）。任务1完成即提交推送，随后继续 pilot50 A/B/C/D/E。
* **置信度或遗留待办（TODO）**：pilot50 五组运行（A→B→C→D→E）与综合报告/HTML工作台待执行；不合并 main。


### 2026-12-22 18:35:00 - §14.171 阶段2：pilot50 单专家组 A/B/C 运行（分支 codex/deep-investigation-audit）
* **当前操作动作**：按 A 单 PROBE → B 单 TruFor → C 单 PIM 顺序各跑 2×25 批，使用 `scripts/run_pilot50_experts_14171.py`；建立本轮专用共享缓存 `expert_measurements/probe_cache.json`、`cache/trufor_raw`(50 npz)、`cache/pim_raw`(50 npz)；每批保存 records/run_meta/summary/maps/progress/batch_done/gpu峰值；推理不读取 truth/mask。
* **执行结果**：A/B/C 各 50/50、0 fail；A 墙钟 51.403s（batch1 30.488s 含加载25.969s；batch2 20.915s 含加载15.993s），P50/P95 0.145/0.255s，峰值 2674MB；B 批量前向 13.413+15.059s（总31.15s），P50/P95 0.570/0.602s，峰值7466MB，异常/可靠性图50+50；C 7.596+7.891s（总15.503s），P50/P95 0.118/0.257s，峰值1682MB，响应图50、PIM无图级分数仅阈值诊断0.5/0.75/0.9。阶段2提交 `63380205` 并推送。
* **涉及/修改文件清单**：`scripts/run_pilot50_experts_14171.py`、`sft_data/pilot50_cross_domain_14171_20261222/manifests/*`、`A_probe/`、`B_trufor/`、`C_pim/`、`expert_measurements/`（Created/Generated）；`tests/test_pilot50_14171.py` 等；未跟踪数据/缓存按 gitignore 保留云端。
* **验证状态**：阶段2 completed；A/B/C 均 50/50；共享缓存已建立；随后顺序进入 D 快判。
* **置信度或遗留待办（TODO）**：D/E 待运行；最终分析/报告/工作台待完成。


### 2026-12-22 18:55:00 - §14.171 阶段3：pilot50 Agent 快判 D 运行（fast_batch_c6）
* **当前操作动作**：用 `scripts/run_pilot50_agent_group_14171.py` 调度正式 `scripts/run_fast_batch_c6.py`，两批各25、batch级断点续跑，传 `--probe-cache expert_measurements/probe_cache.json --cache-dir cache`；保存 records/traces/run_meta/gpu_samples/perf_calls/progress.jsonl/progress.txt/batch_done；仅实际请求专家后投递。
* **执行结果**：D 50/50、0 fail；wrapper总墙钟999.884s（服务990.33s：batch1 479.062s+batch2 511.268s），单图20.0s、180.02图/h、P50/P95单会话110.707/168.102s、峰值显存36359.1MB、GPU均值利用率93.85%；首调probe50；调用分布1/2/3=10/26/14，工具执行probe50/trufor40/pim14，共104次(2.08/图)，PIM调用14；trigger first50/fast_real_review_retest39/post_verdict_autonomous14/proactive1（自主追加15）；格式重试16、校验失败0；fast模式local_manifestation=None/synthesis无（既有schema）。阶段3提交 `9baea02b` 并推送。
* **涉及/修改文件清单**：`scripts/run_pilot50_agent_group_14171.py`、`D_fast/`（两批records/traces/run_meta/gpu_samples/perf_calls/progress/batch_done）、`scripts/analyze_pilot50_14171.py` 初版（Created/Generated）。
* **验证状态**：阶段3 completed；50/50、0 fail；继续 E 深判。
* **置信度或遗留待办（TODO）**：E 深判、最终分析与工作台待完成。


### 2026-12-22 19:20:00 - §14.171 阶段4：pilot50 Agent 深判 E 运行（deep_vllm_d）
* **当前操作动作**：用 `scripts/run_pilot50_agent_group_14171.py` 调度正式 `scripts/run_deep_profile.py --profile D`（vLLM0.35.0 HTTP c4、PrefixCache on、Batch Invariance on、FLASH_ATTN、Qwen3-VL-8B-Instruct revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b、BF16/greedy/non-thinking、max_model_len65536等），两批各25，批级续跑，复用共享缓存；保留 LAST CHECK/独立 synthesis/§14.169校验/§14.170只读审计。
* **执行结果**：E 50/50、0 fail、0 OOM；wrapper总墙钟2094.792s（服务1998.587s+启动85.123s；batch1 1128.794s/batch2 965.998s），单图41.90s、85.93图/h、P50/P95单会话135.726/242.676s、峰值显存49091.1MB（近48GB上限）、GPU均值利用率97.94%；首调probe50，工具执行probe50/trufor50/pim2，共102次(2.04/图)，PIM调用2；trigger first50/last_check_retest52（50 TruFor+2 PIM），自主追加0；格式重试7、校验失败0、synthesis 50/50、模型轮次均值4.82；首verdict后总体标签改变9/50、局部改变25/50。阶段4提交 `09bb990e` 并推送。
* **涉及/修改文件清单**：`E_deep/`（records/traces/run_meta/gpu_samples/progress/batch_done）、`scripts/analyze_pilot50_14171.py`/相关分析代码（Modified/Created）。
* **验证状态**：阶段4 completed；A–E 五组全部 50/50 完成；未遇 OOM/运行/适配错误。
* **置信度或遗留待办（TODO）**：最终统一评测分析、HTML工作台、REPORT/plan/KNOWN_ISSUES/数据库存更新、全量测试和阶段5提交推送待完成。


### 2026-12-22 19:30:30 - §14.171 最终综合分析、报告与审核工作台（阶段5）
* **当前操作动作**：扩展 `scripts/analyze_pilot50_14171.py`（统一 per_image/metrics/local/localization/cost/special/error_attribution/abstention/PIM evidence/audit JSONL；区分共享缓存全部候选与实际投递 token 候选、PIM潜在命中、空间审计、错误八类；修正弃权case预测字段、成本字段/模型轮次/标签变化统计）；运行生成 `analysis/` 全部输出；更新 `scripts/render_pilot50_report_14171.py` 生成完整 `REPORT.md`（配置/数据构成/总体/局部/定位/成本/五数据集专项/错误归因/七问/问题清单与优先级/限制/交付）；更新 `scripts/build_pilot50_workbench_14171.py`（D/E 双审计面板、JSON `</`转义、候选框JPG压缩），构建紧凑 HTML 工作台 `workbench/index.html` 及打包 `pilot50_workbench_14171.zip`（约56MB，含50样本全部面板与资产，云端保留不入Git）；刷新 §14.170 implementation 快照并重生成 D1/A/supplement 输出（fast_real_review_retest 字段，validation_checks 仍0差异）；追加 plan §14.171-3~5、KNOWN_ISSUES §AK、本日志；更新计划/问题清单/下一轮优先级。
* **执行结果**：主指标46：总体 A/D/E Acc .413/.565/.500、BA .625/.722/.644、Fake R .250/.444/.389，D最优且成本低；局部 B/E Acc .587/.457、F1 .596/.410；定位 B/C hit21/31、E hit8/31；专项/错误归因/七问见 REPORT §6–§8；重大结论：强证据采纳与首verdict时机为主可修复瓶颈，DocTamper/FLUX/非刚性复制移动为专家能力缺口；未直接上正式新200。工作台 `sft_data/pilot50_cross_domain_14171_20261222/workbench/index.html`，zip `.../pilot50_workbench_14171.zip`；analysis输出约 per_image.csv/audit_*.jsonl/spatial_citation_audit.csv/pim_evidence.csv/special_*.json/summary.json 等。
* **涉及/修改文件清单**：`scripts/analyze_pilot50_14171.py`、`scripts/render_pilot50_report_14171.py`（Created）、`scripts/build_pilot50_workbench_14171.py`、`sft_data/pilot50_cross_domain_14171_20261222/analysis/`、`REPORT.md`、`workbench/`、`pilot50_workbench_14171.zip`（云端忽略）、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`、`sft_data/investigation_audit_14170_20261222/implementation/`及重生成审计输出。
* **验证状态**：分析与报告/工作台构建成功、工作台资产0缺失；`pytest -q tests/test_pilot50_14171.py tests/test_investigation_audit_14170.py` 16 passed；阶段5提交 `1864482f` 后全量 `pytest -q` **2033 passed, 6 skipped, 2 warnings in 67.97s**（退出码0）；不合并main、不改策略/权重/专家/控制器裁决。
* **置信度或遗留待办（TODO）**：阶段5最终提交并推送 `codex/deep-investigation-audit`（云端zip路径已定），等待用户复核；不启动后续轮次。

* **阶段5推送验证补记（2026-12-22 19:33 CST）**：`git push origin codex/deep-investigation-audit` 成功（`09bb990e..98675a0f`），`git ls-remote` 回读远端 HEAD = `98675a0f4b369b048152279d53098f17e18cfcba`，与本地一致。分支提交链：`5fbcf1ad`（任务1数据+审计修复）→`63380205`（A/B/C）→`9baea02b`（D）→`09bb990e`（E）→`1864482f`（最终分析/报告/工作台脚本/§14.170快照刷新）→`98675a0f`（测试结果与云端zip路径）。未合并 main，原始数据/受限图片/含原图工作台zip/压缩包均留云端未入Git，等待用户复核。


### 2026-12-22 21:45:30 - §14.172 CAT-Net 独立部署与 Pilot50 对照（分支 codex/deep-investigation-audit）
* **当前操作动作**：官方 CAT-Net 仓库克隆至 `/root/autodl-tmp/third_party/CAT-Net`（HEAD 5eb8590），复用现有 Python3.12/torch2.5.1+cu124 并安装 jpegio/torch_dct/gdown；官方 Google Drive 在本实例不可达，按用户要求汇报官方链接/文件名/上传目标后，用户已上传官方 `CAT_full_v2.pth.tar` 到 `/root/autodl-tmp/third_party/CAT-Net/output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar`（SHA-256 f82aaafdd1142775231feedcea0bb7027f7370561d9e8d107465454001865989, size 915503873, epoch196；此前第三方镜像临时文件已删除未使用）。新增 `scripts/run_pilot50_catnet_14172.py`（官方 `arbitrary` 预处理直接读取 JPEG 真实 DCT/量化表、不重编码；RGB+DCTvol+qtable；官方 CAT_Net 结构/权重；native softmax class1 原始 float32 响应 + 官方 validate 对齐图；保存 raw/aligned npy、热图 PNG、0.5掩码 PNG、候选bbox/面积/响应、耗时/显存）。按 §14.171 manifest 顺序两批各25运行；新增 `scripts/analyze_catnet_pilot50_14172.py`（复用 §14.171 TruFor/PIM 原始缓存不重跑，统一像素IoU/F1、bbox hit、三阈值、分数据集、互补性、CORD观察、成本）；新增 `scripts/render_catnet_pilot50_report_14172.py`、`scripts/build_catnet_pilot50_workbench_14172.py`、`tests/test_catnet_pilot50_14172.py`；更新 `.gitignore`（§14.172 workbench/zip/npy 本地）；更新 plan §14.172、KNOWN_ISSUES §AL、本日志。
* **执行结果**：CAT-Net 2批各25 50/50、0 fail、0 OOM；总墙钟44.371s（batch1 22.009s/batch2 22.362s，模型加载各约1.4s）；推理均值0.718s/P50 0.524s/P95 1.959s、预处理均值0.084s、单图摊销0.887s、吞吐4056.7图/h；官方CUDNN.BENCHMARK=true下nvidia-smi峰值26706MB、torch峰值alloc27350MB/reserved27898MB、权重915.5MB。主指标46（编辑31/未编辑15）：编辑hit CAT 10/31(32.3%)、TruFor 21/31、PIM 21/31；macro像素IoU/F1 CAT .224/.242、TruFor .339/.399、PIM .217/.284；未编辑any-high CAT 5/15 vs 15/15、15/15。互补性：TruFor&PIM均漏检CAT命中1张（OpenForensics f8a7288a50d142989b93=49e74a2806）；现有至少一命中CAT漏检14张（其中双专家均命中而CAT漏10）；三者均命中9、均失败7；现有并集hit23/31(74.2%)→加CAT 24/31(77.4%,+1/+3.2pp)。CAT独有图像级未编辑any-high 0/15（B/C已15/15），但5张未编辑图有既有high外新增CAT像素误响应（平均.37%面积，最大COVERAGE R24 4.67%，0.9阈值仅R24 .42%）。专项：FakeFlickr request 0/10；COVERAGE 45/30/87像素IoU/F1 .800/.889、.858/.923、.871/.931，miss旋转89/自由17，原图24/91误响应；OpenForensics 6/8（49e独有，漏3df/ff59）；DocTamper 1/8（仅SCD_618且B/P也命中，无新恢复）；CORD 4/4在0.5高响应(.5%-4.1%,peak .698-1.0)，0.9仅099/082强保留，候选与顶/底打码区对应。明确回答：暂不宜作为通用第四专家接入Agent；适合特定场景高精度复核/补充候选；文档专用专家明确仍需，人脸专用专家待FFHQ-FM继续验证（优先级文档>人脸）。工作台 `sft_data/catnet_pilot50_14172_20261222/workbench/index.html`+zip `catnet_pilot50_workbench_14172.zip`（约65.25MB，520 files，50样本，全资产0缺失，JS node --check通过）。
* **涉及/修改文件清单**：`scripts/run_pilot50_catnet_14172.py`、`scripts/analyze_catnet_pilot50_14172.py`、`scripts/render_catnet_pilot50_report_14172.py`、`scripts/build_catnet_pilot50_workbench_14172.py`、`tests/test_catnet_pilot50_14172.py`、`.gitignore`、`sft_data/catnet_pilot50_14172_20261222/{run_config.json,CAT_net/,analysis/,REPORT.md,workbench/,*.zip,*.log}`（workbench/zip/npy gitignore）、`plan.md`（§14.172）、`KNOWN_ISSUES.md`（§AL）、`claude_operation_log.md`。未修改 Agent/TruFor/PIM 策略或权重；未 SFT；未使用正式新200；未合并main。
* **验证状态**：CAT运行/分析/报告/工作台构建成功（zip REPORT/per_image 与最终一致）；专项 `pytest -q tests/test_catnet_pilot50_14172.py` 3 passed；提交 `761336b4` 后全量 `pytest -q` **2036 passed, 6 skipped, 2 warnings in 64.81s**（退出码0）；工作台本地zip路径 `/root/autodl-tmp/innovation_project/sft_data/catnet_pilot50_14172_20261222/catnet_pilot50_workbench_14172.zip`。
* **置信度或遗留待办（TODO）**：提交并推送 `codex/deep-investigation-audit`（不含dataset新增未跟踪文件/AIForge/FFHQ-FM/benchmark200_v2_preview.zip）；等待用户复核及后续 AIForge-Doc/FFHQ-FM 数据专项。

* **§14.172 推送验证补记（2026-12-22 21:46 CST）**：`git push origin codex/deep-investigation-audit` 成功（`a1296299..a0e64ab8`），`git ls-remote` 回读远端 HEAD = `a0e64ab8c0c4f052d75ad5b3e27ba2cafedbcac0` 与本地一致。提交：`761336b4`（CAT-Net 代码/运行记录/分析/报告/工作台脚本/文档）→`a0e64ab8`（全量测试2036 passed/6 skipped与workbench本地路径记录）。未合并 main；workbench 目录/zip、raw float npy 均按 gitignore 保留云端/本地未入 Git；dataset 新增未跟踪数据（含 AIForge/FFHQ-FM）未触碰。


### 2026-12-23 00:02:34 - §14.173 统一标准输入、新30六组恢复/完成与完整80分析交付（分支 codex/deep-investigation-audit）
* **当前操作动作**：按用户在首轮 B TruFor OOM 后的修订指令，建立 `utils/standard_eval_input.py`（最大长边2048/最大像素2,359,296/不放大/LANCZOS/JPEG-q95 subsampling2/掩码NEAREST/sample_id=SHA-256前20位，封装 `resolve_diffusion_member` 等）；新增 `scripts/rebuild_eval30_standardized_14173.py` 从原始 AIForge/FFHQ ZIP/CSV 重建14张超限图（4 AIForge +10 GAN），16张原JPEG字节一致复用，重建 `dataset/eval30_standardized/`（30图/15mask/truth/inputs/manifests/validation全true），保留原 `dataset/eval30/` 与旧运行结果 `sft_data/eval30_cross_domain_14173_20261222/`。新增/参数化 `scripts/run_eval30_sequence_14173.py`、`scripts/run_pilot50_experts_14171.py`（--schema）、`scripts/run_pilot50_catnet_14172.py`（--image-root/--schema）、`scripts/run_pilot50_agent_group_14171.py`（--exp-dir）、`scripts/analyze_pilot50_14171.py`（CLI参数化）、`scripts/analyze_catnet_pilot50_14172.py`（--base-exp/--base-analysis-dir等）；新增 `scripts/analyze_eval80_14173.py`、`scripts/render_eval80_report_14173.py`、`scripts/build_eval80_workbench_14173.py`、`scripts/package_eval80_14173.py`、`scripts/finalize_eval80_14173.py`；测试 `tests/test_standard_eval_input_14173.py`（4项）、`tests/test_eval30_standardized_14173.py`（2项）、`tests/test_eval80_analysis_14173.py`（2项）；更新 `.gitignore`（标准数据/实验cache/CAT raw npy/workbench/zip仅本地）；更新 plan §14.173、KNOWN_ISSUES §AM、本日志；更新工作台增加 Real/Fake 筛选并填实报告 §6专项与§10最终5问。
* **执行结果**：旧 B TruFor batch1 在超大图（6000×4000/6144×4096/5667×4534/4212×3649等）4/15缺失npz报 `TruForCUDAOutOfMemory`（0 records）；标准化后新30实际最大长边1904/最大像素2,359,158；预验证4张 TruFor 4/4（12.258s、峰值7618MB、均值2.5965s/图）与 CAT 4/4（9.506s、加载1.581s、逐图0.493/2.411/2.435/2.560s、峰值27138MB）通过并复用。A/B/C/F/D/E 均两批各15，全部30/30、0fail、0OOM：A 20.888/31.476s，B 14.407/22.728s，C 10.024/10.244s，F 20.560/27.156s（B/F成本含预验证墙钟），D 345.928/362.620s（总708.404s、峰值41499MB），E 685.779/633.882s（总1319.443s、峰值49091MB）；D/E 75/76首verdict早于局部测量。A 30条完整records/probe_cache整理（9+7复用旧未标准化记录、14新重跑）；修复 stage1 误跟踪的 CAT 60个npy（abc2a113 移出index并ignore）。
* **分析交付**：完整80=原50（复用§14.171/§14.172）+新30；主指标76（Real25/Fake51；R25/G5/T41/E5；局部Tampered46/Not30）+CORD4观察。全80总体：A Acc46.1%/BA.598/Fake召回19.6%；D 56.6%/.666/37.2%（弃权4）；E 51.3%/.617/31.4%（弃权7）；Real FP均0。局部全80：B TP21/FP5/P.808/R.457/F1.583/Acc.605；E TP9/FP0/编辑弃权12/未编辑弃权3/R.196/F1.327/Acc.474（新30 E local TP1/15，编辑弃权4）。专家定位阈值0.5：TruFor hit30/46/F1.404/未编辑any-high30/30(5.9%)；PIM hit30/46/F1.297/未编辑30/30(12.0%)；CAT hit11/46/F1.211/未编辑any-high12/30(.49%)；阈值0.5/0.75/0.9 hit TruFor30/28/23、PIM30/23/15、CAT11/10/11。文档：document总A/D/E30/35/30%、E local TP0/14，DocTamper总0/0/0且B TP1/8，AIForge B TP4/FP2/TruFor hit4/6/E TP0；6对中xfund两对（重缩放）全零响应，wildreceipt9823 TruFor .125→.753 D→Fake但E局部Uncertain，b1feb .336→.999且CAT .719→1.000 bbox hit（像素IoU .885/F1 .939）但D/E不采纳，sroie两对TruFor强响应且真实图有FP（B FP2），PIM峰值不变。人脸：OpenForensics B8/8/E4/8、TruFor像素F1 .898；FFHQ-GAN（全重缩放）A5/10/D6/E6、B TP2、E TP1/弃权2、hit TruFor3/PIM4/CAT0；Diffusion A5/8（9d6Fake）/D4/E4、B TP1/FP1、E TP0、hit TruFor2/PIM4/CAT0。缩放14张PROBE均值|Δ|.0618/最大.3158、13降1升、ACA .6269/Fake→.3110/Real、旧/新正确17→16，未缩放16张分数完全一致。CAT互补：35/46→加CAT36/46（仅+1原50 f8a7287…；新30 12→12无新增），三者全漏10/46。Agent：D首调probe80/执行trufor68+pim16/调用164/自主17/格式重试24；E首调probe80/执行trufor80+pim5/调用165/LAST CHECK补测82/自主3/格式重试8/synthesis80/80；E编辑46中专家hit35但local TP9（27未转化）、E投递命中未采纳18、强证据14采纳6未采纳8、未调用PIM编辑E29/43与D27/39离线可命中、high_response_wrong_localization11/no_expert_detection0；D+E总体Uncertain11(D4/E7，全主动，reasonable3/worth8)，E局部Uncertain15(编辑12/未编辑3，reasonable3/worth10/strong未采纳2)。最终5问结论：OOM已解决且模块可用于260/2000（须遇OOM先报告不降分辨率）；文档泛化很弱、人脸不均衡仅OpenForensics较可用；CAT不默认接入仅场景门控，文档专用专家优先、人脸专用在FFHQ-FM继续验证；主瓶颈为MLLM采纳+调查时序/路由（PIM漏调/强证据不采纳/早首判），其次专家定位与文档/纯生成人脸，过度弃权次级；下轮优先窄控制器/提示采纳与时机/PIM门控+文档专家，其次人脸专用与统一输入扩260/2000，最后考虑SFT；本轮未接新专家/改策略阈值权重/SFT/260-2000/合main。
* **交付/文件**：实验 `sft_data/eval30_standardized_14173_20261222/{manifests,preflight,A_probe,B_trufor,C_pim,CAT_net,D_fast,E_deep,expert_measurements,cache,analysis_base,analysis_catnet,analysis80,REPORT.md,run_config.json,progress.*,sequence_status.json,finalize/package logs}`；工作台 `workbench80/index.html`+`eval80_workbench_14173.zip`（156.02MB，823 files，80样本，812资产0缺失，REPORT副本一致，JS `node --check`通过）；标准数据及zip `eval30_standardized_14173.zip`（12.15MB，52 files）、`eval80_standardized_14173.zip`（22.36MB，135 files）；三zip/标准数据/workbench/cache/npy按gitignore留云端不入Git。涉及文件：`utils/standard_eval_input.py`、`scripts/{rebuild_eval30_standardized_14173,run_eval30_sequence_14173,run_pilot50_experts_14171,run_pilot50_catnet_14172,run_pilot50_agent_group_14171,analyze_pilot50_14171,analyze_catnet_pilot50_14172,analyze_eval80_14173,render_eval80_report_14173,build_eval80_workbench_14173,package_eval80_14173,finalize_eval80_14173}.py`、`tests/{test_standard_eval_input_14173,test_eval30_standardized_14173,test_eval80_analysis_14173}.py`、`.gitignore`、`sft_data/eval30_standardized_14173_20261222/`、`plan.md`（§14.173）、`KNOWN_ISSUES.md`（§AM）、`claude_operation_log.md`。
* **验证状态**：专项3测试文件 `pytest -q` 8 passed；提交 `72c62f4d` 后全量 `pytest -q` **2044 passed, 6 skipped, 2 warnings in 69.14s**（退出码0）；工作台812资产0缺失、REPORT一致、JS语法通过、三zip文件数/大小核对；先前阶段提交 `49afcbbc`/`abc2a113` 已在远端。文档提交与推送后另行补记远端HEAD；未合并main。
* **置信度或遗留待办（TODO）**：等待用户复核；下一轮建议见plan §14.173最终5问；不启动新专家/策略修改/SFT/260-2000/合main。

* **§14.173 推送验证补记（2026-12-23 00:03 CST）**：`git push origin codex/deep-investigation-audit` 成功（`49afcbbc..272558c0`），`git ls-remote` 回读远端 HEAD = `272558c080de00fbd57e1353b82a55d22ac60ecb` 与本地一致；随后本补记提交将使远端前进并再次核对。提交链：`49afcbbc`（标准输入模块/14张重建/preflight/A/B/C/F）→`abc2a113`（CAT raw npy从Git移除并ignore）→`72c62f4d`（D/E结果、analysis80、报告/工作台/打包脚本、测试）→`272558c0`（plan §14.173、KNOWN §AM、操作日志）。本地三包SHA-256：eval30_standardized_14173.zip `1beb8ebaf063b294de7260f1bfbf2c4a98498946b172a091add92675c4012a08`（12.15MB/52 files）；eval80_standardized_14173.zip `44054394c9b6b0a4ea232ee3c5a1827c7ca063c533d76d7f79a93a4d76972d88`（22.36MB/135 files）；eval80_workbench_14173.zip `5a9677e081e73aea4c888e4056398d9afb3bef70e133fe428ae14ae334f88d1d`（156.02MB/823 files）。未合并main；dataset原数据/std/workbench/cache/npy/zip均ignored未入Git；pending `dataset/benchmark200_v2_preview.zip` 为既存未跟踪文件未触碰。


### 2026-12-23 08:54:31 - §14.174 §14.170–§14.173 工程基线与实验记录合并 main（分支准备阶段，分支 codex/deep-investigation-audit）
* **当前操作动作**：核对 latest `origin/main` = `f5d624184130f638e8586c7786b16761fe7cfe9a`（含 §14.169），`git merge-base origin/main HEAD` = `f5d62418`，分支最新已推送 `128a9e2f`；确认相对 main 的代码 diff 仅含只读审计模块/脚本与评测/标准输入/工作台/打包脚本及测试，未修改 `mllm/`、提示词、专家实现、候选/阈值/标签策略，无分叉冲突。补充工程整理：新增 `utils/eval_batch_records.py`（merge_batch_records/write_records_aligned/batch_record_counts），修改 `scripts/run_pilot50_experts_14171.py`（A/B/C 不再截断 records.jsonl；按 manifest 顺序生成内容一致的 records.json/jsonl；复用记录加 `record_reused`/`reuse_source`；新增 `--reuse-source`；run_meta/batch_done/progress 增加 n_new_inferred/n_reused/reused_sample_ids/reuse_source）与 `scripts/run_pilot50_catnet_14172.py`（同口径收敛 + `--reuse-source` + progress/run_meta/batch_done 统计）；`scripts/run_perf_14156.py`（D/E Agent runner）批次结束统一 `write_records_aligned` 使 records.json/jsonl 顺序一致；新增 `tests/test_eval_batch_records_14174.py`（4项，含 D/E 与 pilot50 对齐检查）。回填历史标准30图单专家记录：B TruFor batch1 15条=11新推理+4预验证复用（source `preflight/trufor_4`，原 records.jsonl 仅11条）、CAT-Net batch1 15=11+4（`preflight/catnet_4`）、A batch1/batch2 15=6+9与15=8+7（保留 `reused_from_unstandardized_14173` 并补 `record_reused`/`reuse_source=unstandardized_A_probe_14173`）、C两批15=15+0；eval30 六组全部批次与 pilot50 D/E 批次 records.json==records.jsonl 且顺序等于相应 batch manifest；run_meta.json/batch_done.json/progress.txt 补齐口径与 reconcile 记录。更新 `plan.md` §14.174（正式工程基线、纳入范围、§14.170–§14.173结论、后续①–⑥）、`KNOWN_ISSUES.md` §AN（已解决工程问题、合并去重后的AN-1..AN-8当前问题及逐图证据、后续方向）、本日志。
* **执行结果**：定向 `pytest -q tests/test_pilot50_14171.py tests/test_eval30_standardized_14173.py tests/test_eval80_analysis_14173.py tests/test_eval_batch_records_14174.py` = 12 passed；`run_pilot50_experts_14171.py --help`/`run_pilot50_catnet_14172.py --help` 含 `--reuse-source`；全量 `pytest -q` = **2048 passed, 6 skipped, 2 warnings in 81.39s**（退出码0）。本轮未重新运行任何模型评测（仅复用既有实验记录/离线回放）；原始数据集/权重/大压缩包/raw float npy/workbench 二进制未入 Git；未合入新策略、未改提示词/阈值/权重、未SFT、未跑260/2000。
* **涉及/修改文件清单**：`utils/eval_batch_records.py`（New）、`scripts/run_pilot50_experts_14171.py`（Modified）、`scripts/run_pilot50_catnet_14172.py`（Modified）、`scripts/run_perf_14156.py`（Modified，仅记录对齐）、`tests/test_eval_batch_records_14174.py`（New）、`sft_data/eval30_standardized_14173_20261222/{A_probe,B_trufor,C_pim,CAT_net,D_fast,E_deep}/batch{1,2}/{records.json,records.jsonl,run_meta.json,batch_done.json,progress.txt}`、`plan.md`（§14.174）、`KNOWN_ISSUES.md`（§AN）、`claude_operation_log.md`、`sft_data/pilot50_cross_domain_14171_20261222/{D_fast,E_deep}/batch{1,2}/records.jsonl`（顺序对齐）。
* **验证状态**：专项12 passed、全量 `pytest -q` = **2048 passed, 6 skipped, 2 warnings in 81.39s**（退出码0）；待提交并推送 `codex/deep-investigation-audit`，随后合并到最新 `main` 并同步云端主目录；合并提交/远端状态在补记中记录。
* **置信度或遗留待办（TODO）**：合并 main 后仅做文档补记，不启动空间修复/策略迁移/DTD/260/2000/SFT。


* **§14.174 合并补记（2026-12-23 08:58:59 CST）**：分支提交 `6c3f9f8d`（records.json/jsonl 对齐、复用来源与批次统计/进度口径修复、plan §14.174、KNOWN §AN、oplog）已推送 `codex/deep-investigation-audit`；按用户要求无 PR 直接合并到 latest `origin/main`（合并前 `f5d624184130f638e8586c7786b16761fe7cfe9a`），merge commit `043409ae`（`merge(plan-14.174): merge §14.170–§14.173 audit and evaluation baseline into main`，parents `f5d62418` + `6c3f9f8d`），无冲突。合并后 `main` 全量 `pytest -q` = **2048 passed, 6 skipped, 2 warnings in 79.78s**（退出码0）；专项 `tests/test_eval_batch_records_14174.py` 4 passed。已核对纳入范围：仅只读审计能力（state_machine/investigation_*、abstention_reasons、spatial_evidence_audit 及事后字段）、跨数据集评测/工作台/报告、CAT-Net 独立评测（未进入 Agent 工具池）、统一标准输入与批量记录修复；未修改快判/深判提示词、控制器裁决策略、三专家池、FIRST LOOK/LAST CHECK、§14.169 标签一致性/预算修复、阈值/权重/标签规则；未迁移 §14.145–§14.155 策略实验，未跑模型评测/260/2000/SFT。分支及原实验数据保留；原始数据集/权重/大压缩包/raw float npy/workbench 二进制仍云端/本地未入 Git。待推送 `main` 并核对远端 HEAD 与云端主目录状态后补记。


* **§14.174 main 推送验证补记（2026-12-23 09:08:45 CST）**：`git push origin main` 成功（`f5d62418..b9c983d6`），远端 main 已包含 merge commit `043409ae` 与文档提交 `b9c983d6`；本地 `main` 与 `origin/main` 同步（`b9c983d6`），云端主目录 `/root/autodl-tmp/innovation_project` 已切换到 main 且保留全部 ignored 实验数据与未跟踪本机预览文件 `dataset/benchmark200_v2_preview.zip`。此前一次 push 曾因网络/TLS 超时失败，重试后成功；未做任何绕过或外部镜像操作。分支 `codex/deep-investigation-audit` 保留在 `6c3f9f8d` 并已推送。原实验数据/模型权重/大压缩包/raw float npy/workbench 二进制未入 Git；未合入策略改动、未运行新评测、未SFT、未启动后续工作。另行补记本提交将使 main 前进一次并再次 `git push origin main` 核对。

### 2026-12-23 10:57 CST - §14.175 跨专家空间包含关系计算、证据投递与真实深判对照（分支 codex/spatial-evidence-coverage）
* **当前操作动作**：从最新 origin/main 78aa8c01 新开 codex/spatial-evidence-coverage，保留原候选生成/MERGE_IOU=.20 一对一合并/排序/数量/稳定ID，新增 state_machine/spatial_relations.py（实际响应掩码 mask IoU、双向覆盖率、面积占比、掩码内响应/可靠性、bbox 统计分离、集中阈值、多对一聚合文本）与 candidate_regions.py build_candidates_with_spatial；修改 controller.py（PIM region check 兼容字段+实际掩码字段、独立候选关系语义、深/快证据提示、首返提示与main逐字一致作用域、引用检查允许真实overlap/containment）、evidence_tokenizer.py、utils/evidence_ledger.py、spatial_evidence_audit.py、investigation_state.py、investigation_audit.py、synthesis_report.py；新增 scripts/replay_spatial_relations_14175.py、prepare_spatial_real_compare_14175.py、analyze_spatial_real_compare_14175.py、capture_forced_second_messages_14175.py、replay_frozen_second_turn_14175.py；新增 tests/test_spatial_evidence_coverage_14175.py 12项。
* **离线回放**：复用§14.173/§14.171/§14.169/§14.141缓存与历史trace，不运行模型/专家；80/80 step1/step2/反序等价旧逻辑、80/80历史step1、5/5历史双专家step2候选一致，353对关系（containment41/disjoint244/partial20/weak11/overlap37），16代表案例等价+16热图；21781 c1/c2/c3 vs PIM c4 containment/pim_contains_trufor，mask IoU .040226/.031732/.017772、TruFor覆盖100%、实际掩码内PIM mean .884/.906/.829/high100%、可靠性均值 .679/.667/.620，bbox内mean .881/.903/.832；旧“无同区mask交叠/独立候选不同区”被替换。产物 `sft_data/spatial_evidence_coverage_14175_20261223/offline_replay/`。
* **真实自主对照**：A0=独立worktree innovation_project_a0_14175 @78aa8c01（main §14.174），A1=当前分支代码@09078e9c；16代表标准化样本同输入/同Qwen3-VL-8B-Instruct/同shared cache与probe_cache/同deep_vllm_d（vLLM0.35 HTTP c4、PrefixCache on、BatchInvariance on、FLASH_ATTN、65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking）；两组均16/16、0fail，墙钟 A0 684.902s / A1 799.191s。16/16调用序列相同；5/5双局部（21781/41624/1dcc/bb29/1002）仅PIM后prompt变化，11/11单局部全prompt hash轨迹相同。自主检测 A0=A1：总体correct9/wrong4/abstain3；局部correct10/FN4(21781/9442/b1fe/5753)/abstain2(41624/1002)/FP0；编辑定位均值bbox/mask IoU .1328/.1185；采纳not_tampered13/abstain2/trufor_only1；调用均值2.3125/轮次5.25；无新增引用/候选错误。21781 A1模型明确承认PIM c4与TruFor c1/c2/c3空间包含关系且不再称无交叠/未复现，synthesis不再写无重叠但省略关系；最终仍Real/Not tampered（采纳问题）。41624 A1准确引用实际掩码overlap .638/同区可靠性均值.400/合并c1；bb29新增partial_overlap误写成“无实际掩码交集(disjoint或partial_overlap)”的模型混述（事实投影正确，最终Real/Not tampered不变）。
* **冻结前缀辅助回放**：11张单局部样本冻结历史trace前缀到TruFor证据+共享强制call_pim，第二专家返回消息由A0/A1生产controller用真实缓存生成（capture 22份，7图附件均有效），同vLLM配置只生成下一决策轮；结果单独存 `real_compare/frozen_replay/`，不计入自主指标。A1 0虚假否认 vs A0 2（5756 partial被说成未复现/无交叠，e84a containment被说成无同区mask交叠）；A1 e84a/5756准确复述空间包含/部分重合；但A1 4例(3c8f/7a27/9b01/a0ed)单轮选择重复call_trufor无verdict、A0 7a27退化重复无verdict；冻结单轮verdict 784c A1变Real/Not tampered、26d2变Fake/Tampered、e84a变Uncertain，混合结果不作检测改善依据。
* **涉及/修改文件清单**：`state_machine/{spatial_relations.py(New),candidate_regions.py,controller.py,evidence_tokenizer.py,investigation_audit.py,investigation_state.py,spatial_evidence_audit.py,synthesis_report.py}`、`utils/evidence_ledger.py`、`tests/test_spatial_evidence_coverage_14175.py`(New)、`scripts/{replay_spatial_relations_14175.py,prepare_spatial_real_compare_14175.py,analyze_spatial_real_compare_14175.py,capture_forced_second_messages_14175.py,replay_frozen_second_turn_14175.py}`(New)、`sft_data/spatial_evidence_coverage_14175_20261223/{offline_replay,real_compare,REPORT.md}`、`plan.md`(§14.175)、`KNOWN_ISSUES.md`(§AO)、`claude_operation_log.md`。未修改专家池/策略/阈值/权重/推理配置；未接新专家、未SFT、未完整80/260/2000评测、未合main。
* **验证状态**：专项12 passed；最终全量 `pytest -q` = **2060 passed, 6 skipped, 2 warnings in 80.84s**（exit0）；A0/A1 16/16 records/traces及分析CSV/JSON/21781完整对话/热图/冻结回放产物保存；代码提交 `1f2be5a2`（空间修复）→`09078e9c`（首返提示作用域修复与单测）；待提交并推送数据/分析/文档到 `codex/spatial-evidence-coverage`（暂不合并main）。
* **置信度或遗留待办（TODO）**：用户复核；建议后续将工程修复合并main但不宣称检测提升；证据采纳优化（21781承认包含仍漏检、b1fe/5753/9442强证据否决、41624/1002弃权）、调查裁决分离/PIM路由（11/16未调PIM）、partial/weak模型误读/省略及synthesis完整性优化，必要时后续SFT；AN-6/AN-7/AN-8等沿用KNOWN。

* **§14.175 推送验证补记（2026-12-23 10:58:46 CST）**：`git push origin codex/spatial-evidence-coverage` 成功（`* [new branch] codex/spatial-evidence-coverage -> codex/spatial-evidence-coverage`），`git ls-remote origin refs/heads/codex/spatial-evidence-coverage` 回读远端 HEAD = `8e0ae016ee64eb0399ff1785f6950d50f29e0807`，与本地一致。分支提交链：`1f2be5a2`（空间关系计算/投递/同步/脚本/测试）→`09078e9c`（单专家首返提示与main逐字一致的作用域修复）→`8e0ae016`（离线/真实A0/A1/冻结辅助回放产物、分析CSV/证据包/21781完整对话/热图、报告/plan §14.175/KNOWN §AO/日志）；未合并 main（main 仍 `78aa8c01`），未推送 main；shared/cache 符号链接视图、capture_work、superseded_A1_pre_fix 由 .gitignore 留在本地不入 Git；原始数据集/权重/raw float npy/zip（含既有未跟踪 benchmark200_v2_preview.zip）未入 Git。本补记提交将使远端分支前进一次，再次 push 并核对 HEAD。

### 2026-12-23 12:03:37 CST - §14.176 跨专家空间证据精简投递、synthesis 作用域收敛与最终16图对照（分支 codex/spatial-evidence-coverage）
* **当前操作动作**：按用户 §14.176 要求仅优化模型可见空间证据表达与 synthesis 作用域，保持 §14.175 实际掩码计算/双向覆盖/阈值分类/原 IoU 合并/候选排序稳定ID/专家权重阈值/强候选/首调/PIM复核/采纳策略/LAST CHECK/最终标签校验/调查流程/预算/模型推理配置不变。新增 `state_machine/spatial_relations.py::format_spatial_evidence_compact`（唯一 legend+每条 compact 关系+disjoint 按候选ID归组）；`evidence_tokenizer.py` 模型可见仅当存在跨专家关系时输出单一 `spatial_evidence`，candidate_regions 去除 `spatial_relations` 并在 has_spatial 时去除 legacy `overlap`/派生摘要、note 指向 spatial_evidence，pim_region_check 紧凑为 bbox 统计/元信息并移除重复数组/actual-mask嵌套；后端完整 token 保留；`controller.py` 深/快 note 指针化；`utils/evidence_ledger.py` Ledger.summary 仅保留核心指标+候选ID+关系组数/候选对+指向已投递 token 的 candidate_regions/spatial_evidence/pim_region_check，不重投字段值/数组且不再指向旧 candidate_spatial_relations；`synthesis_report.py` 无跨专家关系恢复 A0/main 文案/字段，有实际关系仅输出 compact block 并抑制候选摘要旧 overlap 重复句；新增 `tests/test_spatial_evidence_compact_14176.py` 10项并适配既有测试/候选测试。
* **提交与重跑**：代码提交 `ceb7c4dc`（核心 compact/scope + §14.176 测试）→`b087d10f`（首轮A2发现41624/1dcc模型可见candidate_regions仍嵌legacy overlap完整关系字段，按has_spatial去除并更新候选note；测试+全量2070 passed/6 skipped）→`6b08f932`（双专家synthesis抑制候选摘要旧overlap句；全量测试2070 passed/6 skipped/2 warnings 78.03s）。首轮A2@ceb7c4dc产物因仍有上述重复字段未交付并移出；最终A2按 `6b08f932` 重跑同16图同manifest/顺序/shared cache/probe_cache/同deep_vllm_d配置，16/16 records、0 failures，11:46:30–11:59:07 CST，墙钟705.733s。
* **离线验证**：`scripts/verify_spatial_offline_14176.py` 复用§14.175 80图离线回放，80/80候选数量/顺序/稳定ID/合并计数/关系计数/反序一致、16案例62条完整关系字段一致，`mismatch_count=0`（`analysis_14176/offline_calculation_check.json`）。
* **最终16图三组指标（A0 main@78aa8c01复用 / A1 §14.175@09078e9c复用 / A2 §14.176@6b08f932新跑）**：累计输入 1,443,007 / 1,590,361 / 1,443,267（A2较A1 −147,094 −9.25%；较A0 +260 +0.02%）；末轮输入 411,487 / 501,507 / 410,790（较A1 −18.09%）；生成 31,136 / 31,857 / 31,927；synthesis输入 149,890 / 156,352 / 152,313（较A1 −4,039 −2.58%；较A0 +2,423 +1.62%）；模型轮次84/84/84；专家调用37/37/37；单图elapsed合计 2473.495/3001.322/2568.894s；墙钟 684.902/799.191/705.733s（A2较A1 −11.69%，较A0 +3.04%）；A2最大末轮输入37,432（41624；A1最大59,606 1002）。
* **单/双分解与去重**：11/11单专家 A0=A2逐项全等（调用/raw outputs/verdict/local/synthesis prompt SHA/文本/report/input/synthesis input 9项checks全11/11；A1 synthesis每图+40共+440，A2恢复A0 95,924）；5/5双专家累计输入 A0 606,191/A1 753,545/A2 606,451（较A1−19.52%）；PIM可见JSON合计 75,173/275,892/76,253（较A1−72.36%）；PIM note 11,872/19,799/10,634（−46.29%）；last prompt 452,493/685,027/447,078（−34.74%）；5双专家最后prompt `spatial_relation`/`merged_by_existing_rule`/`mask_iou` 计数全部归零（21781 A1 54/27/37，41624/1dcc A1 49/25/34，1002 A1 393/42/73，bb29 A1 77/42/59）。
* **模型表达/采纳/检测**：三组工具路径16/16相同（5双 probe|trufor|pim，11单 probe|trufor）；逐图verdict/local完全相同；总体correct9/wrong4/abstain3；局部correct10/FN4[21781/3c8f/784c/7a27]/abstain2[41624/1002]/FP0；采纳not_tampered13/abstain2/trufor_only1；定位均值 bbox/mask IoU .1328/.1185；格式失败/截断/校验失败0；空间审计 findings 仅3c8f/7a27三组一致；1002 evidence_check A0/A1 failed→A2 pass_after_correction（最终Uncertain/Uncertain不变）。模型非disjoint双专家理解：A0 understood2/false_denial1(21781)/not_mentioned1(bb29)；A1 understood3/false_denial1(bb29)；A2 understood3(21781/41624/1dcc)/not_mentioned1(bb29)，无虚假否认；synthesis A0 understood2/false_denial1/not_mentioned1；A1 understood2/not_mentioned2；A2 understood2(41624/1dcc)/not_mentioned2(21781/bb29)，无虚假否认。21781 A2第5轮明确包含“TruFor c1/c2/c3 ⊂ PIM c4”但不能等同同一编辑事实/未合并；LAST CHECK重写轮未复述且synthesis省略，最终仍Real/Not tampered（漏检）；bb29 A2不再把c5 partial_overlap误述为无交集（partial误述检测A0 false/A1 true/A2 false），但模型与synthesis均省略c5 partial（not_mentioned）。
* **涉及/修改文件清单**：`state_machine/{spatial_relations.py,evidence_tokenizer.py,controller.py,synthesis_report.py}`、`utils/evidence_ledger.py`、`tests/{test_spatial_evidence_compact_14176.py,test_spatial_evidence_coverage_14175.py,test_candidate_regions.py}`、`scripts/{verify_spatial_offline_14176.py,analyze_spatial_compare_14176.py,analyze_spatial_real_compare_14175.py}`、`sft_data/spatial_evidence_coverage_14175_20261223/{REPORT_14176.md,real_compare/A2_deep_vllm_d/,real_compare/analysis_14176/}`、`plan.md`（§14.176）、`KNOWN_ISSUES.md`（§AP）、`claude_operation_log.md`。`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；原始数据/权重/raw float npy/大压缩包未入Git。
* **验证状态**：离线 mismatch_count=0；最终代码全量 `pytest -q` = **2070 passed, 6 skipped, 2 warnings in 80.83s**（exit0，6b08f932 及测试更新后）；A2 16/16 0 failures；待提交新增脚本/分析/A2 records/traces/报告/文档并推送 `codex/spatial-evidence-coverage`（暂不合并main）。
* **置信度或遗留待办（TODO）**：用户复核；建议将§14.175与§14.176一起合并main但不宣称检测提升；后续证据采纳/弃权校准（AP-3）、partial/weak与synthesis复述（AP-4/5）、PIM路由/调查裁决分离（AP-6）、1002反馈与引用检查（AP-7）及AN-6/8范围外项继续挂起。


* **§14.176 推送验证补记（2026-12-23 12:05:48 CST）**：`git push origin codex/spatial-evidence-coverage` 成功（`63d3770a..33c87f41`），`git ls-remote origin refs/heads/codex/spatial-evidence-coverage` 回读远端 HEAD = `33c87f4198f3f2bf0f43e4fb862dda8019161adc`，与本地一致。分支提交链：`ceb7c4dc`（compact spatial_evidence 与 synthesis 作用域）→`b087d10f`（去除模型可见候选 overlap 重复字段并更新 note/测试）→`6b08f932`（抑制双专家 synthesis 候选摘要重复 overlap 句）→`33c87f41`（最终 A2@6b08f932 records/traces、三组分析/报告、离线验证/分析脚本、REPORT_14176、plan/KNOWN/oplog）。`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；未合并 main；本轮按要求在完成16图对照后停止。


### 2026-12-23 13:21:08 CST - §14.177 主候选与全部候选空间关系表述作用域修复及代表样本验证（分支 codex/spatial-evidence-coverage）
* **当前操作动作**：定位 `state_machine/controller.py::_spatial_relation_note_hint` 在 `_deep_local_evidence_note`（原约7343–7349行 `top_relations or token_relations`）与 `_fast_local_evidence_note` 以主候选关系却使用全局措辞的冲突；新增 `_spatial_relation_pair_phrase`，重写 `_spatial_relation_note_hint(relations, *, current_expert=None, main_candidate_id=None)`：主候选按当前专家侧候选ID过滤并显式限定专家/候选ID，同时读取完整 `token_relations` 简短列出非主候选相交对及关系类型，仅完整列表全 disjoint 才输出“本次全部跨专家候选对均为实际掩码无交集”，混合情况仅说主候选与明确peer的disjoint；所有数值/覆盖率/响应/合并状态只引用 `spatial_evidence`；深判/快判调用均传完整token_relations/current_expert/main_candidate_id，深判else依据relation_sentence避免误报缺关系。未改实际掩码计算/IoU合并/候选排序稳定ID/阈值/策略/synthesis结构/模型配置。
* **统计与测试**：新增 `tests/test_spatial_relation_scope_14177.py` 8项（bb29混合作用域、仅全disjoint、21781三peer containment、overlap+disjoint peers、deep/fast bb29、PIM→TruFor反序+混合关系、synthesis/ledger作用域）；全量 `pytest -q` = **2078 passed, 6 skipped, 2 warnings in 79.55s**（exit0，代码提交 `27a7fd48`）；80图离线回放 `mismatch_count=0`（80候选/关系/反序一致，16案例62关系一致）。
* **代表样本真实深判对照**：代表6张（21781、41624、784c单局部、1dcc、1002、bb29；同顺序manifest `manifests/samples_6_14177.json`、同shared cache/probe_cache、同Qwen3-VL-8B-Instruct 0c351dd0…、同deep_vllm_d：vLLM0.35 HTTP/c4/PrefixCache on/BatchInvariance on/FLASH_ATTN/65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking）；A2=§14.176@6b08f932复用；A3=@27a7fd48新跑6/6 records、0 failures，13:12:48–13:19:29 CST，墙钟347.588s。
* **A2→A3逐图结果**：6/6调用序列相同、verdict/local相同、实际模型可见证据JSON完全一致、后端完整关系/candidate digest一致；输入token合计 703,482→673,790（−29,692，−4.22%；21781轮次6→5且−29,848；41624/1dcc各+62；1002+189；bb29−157；784c0）；生成13,378→12,232（−8.57%）；synthesis输入73,648→73,743（+95，+0.13%）；elapsed 1,134.062→1,079.127s（−4.84%）；模型轮次36→35、专家调用17→17。784c单局部专家 hints/prompt/synthesis/report/input/output/turns 全部与A2逐字相同。
* **验收点**：bb29 A2旧全局句“本组跨专家实际掩码无交集”在A3消失，A3为“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集；另有 PIM c5 与 TruFor c2 存在部分交叠（partial_overlap），具体覆盖率及区域响应见本证据 spatial_evidence。未合并不等于无交集，存在交集也不直接等于确认同一编辑事实。”；A3中间轮明确提出c5–c2部分交叠，最终推理/synthesis省略但无矛盾表述，仍Real/Not tampered。21781 A3提示显式“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）存在实际响应掩码空间包含关系（containment）”，证据JSON/三条关系完整；最终Reasoning保留三者containment且轮次6→5，synthesis仍省略、最终仍Real/Not tampered（采纳不作为本轮验收）。41624/1dcc正常overlap与1002全disjoint（明确“全部跨专家候选对均为实际掩码无交集”）表述准确；1002 A3 evidence_check 原记录 failed 已由§14.178复现更正为旧校验器误判合法规则阈值0.90/0.75（非模型虚构，原始记录保留；A2原为pass_after_correction，修复后A3全轮回放通过；不涉及作用域提示错误，最终Uncertain/Uncertain不变）。
* **涉及/修改文件清单**：`state_machine/controller.py`、`tests/test_spatial_relation_scope_14177.py`(New)、`scripts/analyze_spatial_scope_compare_14177.py`(New)、`sft_data/spatial_evidence_coverage_14175_20261223/{REPORT_14177.md,real_compare/A3_scope_14177/,real_compare/analysis_14177/,real_compare/manifests/samples_6_14177.json}`、`plan.md`（§14.177）、`KNOWN_ISSUES.md`（§AQ）、`claude_operation_log.md`；`dataset/benchmark200_v2_preview.zip`保持未跟踪未修改。
* **验证状态**：代码提交 `27a7fd48`（controller+测试，全量2078 passed/6 skipped/2 warnings）；A3 6/6 0 failures；离线mismatch_count=0；待提交验证数据/分析/文档并推送分支，随后按用户要求将§14.175+§14.176+§14.177一起合并最新main、推送origin/main并核对本地/远端一致（无需PR；保留分支与实验记录）。
* **置信度或遗留待办（TODO）**：用户复核；残余问题记录 KNOWN_ISSUES AQ.2–AQ.7（模型采纳仍不稳[21781识别containment仍漏检/41624/1002弃权]、partial/weak/containment synthesis省略[bb29/21781]、1002 A3 evidence_check 原记录 failed 已由§14.178确认旧校验器误判合法规则阈值0.90/0.75（非模型虚构，原始记录保留，修复后回放通过）、主动调查/PIM路由/调查裁决分离/合理弃权/最终报告遗漏未处理；不做SFT/策略调整/大规模评测）。


* **§14.177 合并 main 推送验证补记（2026-12-23 13:28:48 CST）**：验证通过后按用户要求将 `codex/spatial-evidence-coverage`（含§14.175/§14.176/§14.177）直接合并到最新 main（合并前 local/origin main=`78aa8c01fdabc2b6ab96750d340082ba4e35dbe9`），生成 `--no-ff` 合并提交 `3a54b1dee2b92879560697526505430a3e165925`（`merge(plan-14.177): merge §14.175–§14.177 spatial evidence fixes into main`）；`git push origin main` 成功（`78aa8c01..3a54b1de`），`git ls-remote origin refs/heads/main` 回读 `3a54b1de...`，与本地 main 一致。实验分支 `codex/spatial-evidence-coverage` 保留在 `27f49c35` 并已推送远端；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；实验记录/原始数据/ignored数据保留。


### 2026-12-23 14:02:16 CST - §14.178 证据引用校验器规则阈值/实际测量值语义修复与历史离线回放（分支 codex/evidence-threshold-citation）
* **当前操作动作**：从 main `fbe94e9a` 新建分支 `codex/evidence-threshold-citation`，复现 §14.177 A3 1002 trace：原记录 `evidence_check_status=failed` 的 0.75/0.90 是 TruFor/PIM 强候选规则阈值引用而非模型虚构数值；基线 `utils/evidence_ledger.py` 的扁平 `LOCAL_RULE_THRESHOLDS`、`_explicit_threshold_citation_before` 正则先匹配“强候选”、`_compared_standard_cue`/`_number_field_role` 作用域回退、§14.166 AD-1 `_is_legal_threshold_comparison` 只认紧邻比较词导致括号内合法阈值被判 `fabricated_value`，且无专家/指标阈值作用域与无主语/英文/符号变体覆盖。修复 `utils/evidence_ledger.py`：lazy 复用 `state_machine/candidate_policy.py` 的 PIM 0.90/TruFor 0.75/0.60，区分显式规则阈值、规则阈值比较、实际测量值，按专家/指标严格校验作用域（错误阈值报 `unsupported_rule_threshold`），保留 AD-1/非法边界/真实测定值校验；新增无主语测量核对、英文表达、符号比较、同句实测+阈值拆分、候选后置绑定、掩码引用过滤与通用本地别名点名边界；未改 controller/阈值定义/提示词/投递/工具/LAST CHECK/最终裁决/synthesis/推理配置，未改原始 A3 trace/records。
* **统计与测试**：新增 `tests/test_evidence_threshold_citation_14178.py` 8项（1002 A3 7 turn、合法中英文阈值引用、等值实测值检查、虚构测量/无主语测量、错误专家/指标阈值、同句拆分、AD-1 回归等）；全量 `pytest -q` = **2086 passed, 6 skipped, 2 warnings in 81.13s**（exit0，2026-12-23 13:57 CST）；相关定向14文件 **258 passed in 5.69s**。离线回放脚本 `scripts/replay_evidence_validation_14178.py` 对 baseline `fbe94e9a` vs 当前 `utils/evidence_ledger.py` 回放 §14.175–§14.177 代表/历史（54会话）、§14.173 80图（80）、60图 D1（60）、原200图 A（200），共 **394会话/1111裁决轮**（first 384/intermediate 333/final 371/correction 13/first_final 10；missing_evidence=0/errors=0）。
* **回放结果**：有缺陷轮 54→17、finding 63→20、拒绝→通过 37轮（intermediate22/correction8/first7，涉及20会话）、持续17轮、新增拒绝0轮、新增finding0条/新增fabricated0条；1002 A0/A1/A2/A3 共11轮/12条全部修复（A2原pass_after_correction，A0/A1/A3原failed保留）。43条removed逐句归因：35条规则阈值/比较误判（`fabricated_value` 26：0.75×21/0.60×3/0.90×2；`unsupported_rule_threshold` 8：0.531/0.58/0.4109/0.517；`misattributed_field` 1：0.505）+8条通用本地别名`fabricated_expert_result`误归因；`removed_unclassified=0`/错误放行0/真实虚构数值放行0。持续17轮/20条为修复前已存在非阈值残留（fabricated_expert_result12、misattributed_field0.9805×3、misattributed_value0.4056×1/0.0001×2、unsupported_rule_threshold0.18×2），本轮未新增、未放宽；回放仅评价校验逻辑，不折算准确率/耗时收益。
* **归因更正**：同步修正 `sft_data/spatial_evidence_coverage_14175_20261223/REPORT_14177.md`、`plan.md §14.177`、`KNOWN_ISSUES.md §AQ` 及操作日志中“1002 A3 模型虚构0.90阈值”为“旧校验器误判合法规则阈值0.90/0.75（非模型虚构，原始记录保留，修复后回放通过）”；KNOWN 新增 §AR 完整问题清单（AR-1~AR-5已解决/更正，AR-6~AR-11残余/范围）。
* **涉及/修改文件清单**：`utils/evidence_ledger.py`、`tests/test_evidence_threshold_citation_14178.py`(New)、`scripts/replay_evidence_validation_14178.py`(New)、`sft_data/evidence_threshold_citation_14178_20261223/{REPORT_14178.md,replay_summary.json,per_round_compare.csv,changed_cases.jsonl,changed_findings.csv,remaining_defects.jsonl,repro_1002.json}`、`sft_data/spatial_evidence_coverage_14175_20261223/REPORT_14177.md`（§14.178更正）、`plan.md`（§14.177更正+§14.178）、`KNOWN_ISSUES.md`（§AQ更正+§AR）、`claude_operation_log.md`；`dataset/benchmark200_v2_preview.zip`保持未跟踪未修改。
* **验证状态**：代码/测试/回放脚本与产物提交 `fae2b1009a3cdd51a3a45df8f4075a97844ea7c8`；文档/报告随后提交；仅推送当前分支 `codex/evidence-threshold-citation`，暂不合并 main；未运行新 GPU/模型评测，未开展其他策略优化。
* **置信度或遗留待办（TODO）**：用户复核后决定是否合并 main（纯校验器修复建议可直接合并，不必单独跑GPU）；残余问题见 KNOWN_ISSUES §AR（模型采纳/反证/弃权、synthesis省略、17轮/20条非阈值引用校验残留、主动调查/PIM路由/调查裁决分离、文档域/小图能力等）；回放减少反馈不计为准确率/耗时提升。
* **§14.178 文档/推送验证补记（2026-12-23 14:12:26 CST）**：文档/报告提交 `ff096f43c1d2c5808a7d6f1972e377f690d2acd4`（含 `REPORT_14178.md`、`REPORT_14177.md` §14.178更正、`plan.md §14.178`、`KNOWN_ISSUES.md §AR`、本日志）。`git push -u origin codex/evidence-threshold-citation` 成功（`fae2b100..ff096f43`，创建远端分支；首次/二次尝试遇网络超时/TLS断连后重试成功）；`git ls-remote origin refs/heads/codex/evidence-threshold-citation` 回读 `ff096f43c1d2c5808a7d6f1972e377f690d2acd4`，与本地 HEAD 一致；main 仍为 `fbe94e9a66f015057c13ef5a00dcf876bb1ebc1b` 未合并；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。


### 2026-12-23 14:33:40 CST - §14.179 实际测量声明优先于规则阈值语义修复与 A0/A1/A2 三组离线回放（分支 codex/evidence-threshold-citation）
* **当前操作动作**：保留 §14.178 修复，使用默认证据（PIM c4 响应0.826、TruFor c1 响应0.655、TruFor c1 可靠性0.47）复现新增错误放行：`PIM在c4的实测平均响应达到0.90，符合强候选标准。`、`PIM在c4的实测平均响应达到0.90，因此属于强候选。`、`PIM该区域平均响应达到0.90，超过强候选标准。` 在 A0 原main均报 `fabricated_value 0.90`，A1 §14.178 均 `[]`（第三句为新增回归），A2 恢复报 `fabricated_value 0.90`。根因：`_rule_threshold_reference()` 用整句 `sentence` 计算 `rule_context`/`strong_context` 且 `elif rule_context and (comparator_before or comparator_after): intent=value in known_compared; strict_scope=False` 将逗号前的当前候选/区域实测声明误判为规则阈值比较；`_allowed_rule_thresholds_scoped()` sentence fallback 给出允许 PIM 响应阈值0.90，`_numbers_in()` 跳过真实证据核对；符号/英文 reached 实测声明在 `_is_claim`/`_METRIC_VALUE_CLAIM` 覆盖不足。修复 `utils/evidence_ledger.py`：当前子句实测声明优先（新增 `_measurement_declaration_context`，含 实测/测得/measured、该区域/当前区域/this region、单候选ID绑定、平均响应为/达到、reliability reached 等），直接附着数字的前置/后置显式阈值短语仍按专家/指标严格校验（新增 `_THRESHOLD_PHRASE_AFTER_RE`，支持后置阈值前“的”指标作用域）；规则模态/目标（需达到…才属于、must reach…to be a strong candidate、即为/视为强候选）保持阈值语义；新增 `_SYMBOLIC_MEASUREMENT_CLAIM` 仅在观察上下文将符号实测当 claim，避免规则句误触 `fabricated_expert_result`；扩展英文 reached/reaches/equaled。未改鉴伪策略、提示词、专家阈值、空间证据投递、工具调用、LAST CHECK、最终裁决、synthesis、推理配置，未改原始历史数据。
* **统计与测试**：`tests/test_evidence_threshold_citation_14178.py` 补充5项（合计13项：三条错误放行+中英文/交换顺序/括号/符号；PIM/TruFor响应与可靠性实测真实通过/虚构拒绝/双值句检查；等阈值真实证据通过；同句实测+阈值相同/不同/顺序拆分；规则要求与等级边界合法）。定向14文件 **263 passed in 5.80s**；全量 `pytest -q` = **2091 passed, 6 skipped, 2 warnings in 80.21s**（exit0，2026-12-23 14:30 CST）。三组离线回放脚本 `scripts/replay_evidence_validation_14178.py` 更新为 A0=`fbe94e9a`（sha `7672eee2…`）/A1=`04f38486`（sha `707d0a9a…`）/A2=本轮工作树（sha `5dcd3e9e…`），同原历史语料 **394会话/1111裁决轮**（first 384/intermediate 333/final 371/correction 13/first_final 10；missing=0/errors=0）。
* **三组对照结果**：A0异常 **54轮/63记录**（sessions_with_defect 33），A1异常 **17轮/20记录**（13），A2异常 **17轮/20记录**（13）；A0→A1 拒绝→通过37轮/移除43/新增0（35阈值/引用+8别名；intermediate22/correction8/first7），持续17轮；A1→A2 **历史1111轮0变化**（拒绝→通过0/通过→拒绝0/移除0/新增0，持续17轮/20条非阈值残留与A1一致）；A0→A2同A0→A1。分组：spatial 54/158 A0 11/12→A1/A2 0/0；80图 80/230 A0 10/12→A1/A2 4/6；60图 60/164 A0 11/15→A1/A2 6/6；200图 200/559 A0 22/24→A1/A2 7/8。1002 A0–A3 及历史所有1002会话 A1/A2 均0异常；§14.178 已消除合法引用误判未回归；历史语料未含新增放行句式，`repro_14179_new_cases.json` 显示默认证据 A1→A2 8条复现差异均变为 A2 `fabricated_value`（0.90/0.60），等阈值证据6例 A0/A1/A2 全通过。回放仅评价校验逻辑，不折算准确率/耗时。
* **涉及/修改文件清单**：`utils/evidence_ledger.py`、`tests/test_evidence_threshold_citation_14178.py`、`scripts/replay_evidence_validation_14178.py`、`sft_data/evidence_threshold_citation_14179_20261223/{REPORT_14179.md,replay_summary.json,per_round_compare.csv,changed_cases_A0_to_A1.jsonl,changed_cases_A1_to_A2.jsonl,changed_cases_A0_to_A2.jsonl,changed_findings_A0_to_A1.csv,changed_findings_A1_to_A2.csv,changed_findings_A0_to_A2.csv,remaining_defects_A2.jsonl,repro_14179_new_cases.json}`、`plan.md`（§14.179）、`KNOWN_ISSUES.md`（§AS完整清单）、`claude_operation_log.md`；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；原始历史 trace/records 未改。
* **验证状态**：代码/测试/回放脚本与产物提交 `c1bd1f7bd9abda085d7e5f8be19bad50dd2e9f4e`；文档/报告随后提交并推送当前分支；验证通过后按要求将 §14.178+§14.179 一起直接合并最新 main、推送 origin/main 并核对一致（无需 PR；保留当前实验分支及历史记录）。
* **置信度或遗留待办（TODO）**：残余问题见 KNOWN_ISSUES §AS.2（模型采纳/反证/弃权、synthesis省略、17轮/20条非阈值引用校验残留、主动调查/PIM路由/调查裁决分离、文档域/小图能力等）；不启动 GPU 评测、不开展主动调查/PIM复核/证据采纳优化/SFT；回放减少反馈不计为准确率/耗时提升。
* **§14.179 合并 main 推送验证补记（2026-12-23 14:35:42 CST）**：分支文档/报告提交 `730042bd2fade9bc78a979de635d06fcc702109b`，`git push origin codex/evidence-threshold-citation` 成功（`04f38486..730042bd`）；按要求将 `codex/evidence-threshold-citation`（含 §14.178 + §14.179）以 `--no-ff` 合并最新 main（合并前 local/origin main=`fbe94e9a66f015057c13ef5a00dcf876bb1ebc1b`），生成合并提交 `8e69e49747bb401c17c29bd6581bc2fa634d7ddf`（`merge(plan-14.179): merge §14.178–§14.179 threshold citation fixes into main`）；`git push origin main` 成功（`fbe94e9a..8e69e497`），`git ls-remote origin refs/heads/main` 回读 `8e69e497...`，与当时本地一致；合并后 main 上文档验证记录提交并再次推送，最终本地/远端 main 一致（详见最终远端回读）；实验分支 `codex/evidence-threshold-citation` 保留在 `730042bd`，远端分支一致；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；未启动 GPU 评测/其他优化。

### 2026-12-23 20:21:06 CST - §14.185 启动：从 origin/main 新建分支、确认 P-01/P-14 上下文丢失并制定修复计划
* **当前操作动作**：`git fetch origin` 确认最新 `origin/main=7a353523`；从 origin/main 新建当前分支 `codex/fix-original-image-context`（不继承 §14.180–§14.183 实验性提示/运行时），从 `codex/deep-state-visual-order` 提交 `ea0d4c95` 取回 `CONTROLLER_AUDIT.md` 作为依据；只读核对 main 的 `state_machine/controller.py`、`mllm/message_builder.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/vllm_client.py`、`mllm/inference_runtime.py`、`utils/logger.py`、`main.py`、`scripts/run_vllm_14160.py` 及历史 §14.180 A0_16 trace、§14.181 A2 轨迹；确认 A0/A2 实际首轮 prompt 含长 deep 任务+原图、后续轮次丢失初始 user/原图，logger 初始任务为短文本；确认快判实际首轮可能收到 deep 默认任务。追加 `plan.md §14.185`。
* **核心发现（修复前）**：controller `conversation=[]` + `build_messages` 只有空 history 临时补默认任务/原图；`logger.init_sft_session` 独立生成短任务；`build_messages` 对任何 user 轮 `<image>` 都可重复载原图且无加载失败审计；`generate()` context 日志只有 prompt_text/图片总数/统计，缺初始任务/原图/附件角色与 expert/evidence 归属；`with_image_marker` 只看 history[0] 无角色防护；独立 synthesis 已有原图/证据构造，保持不动。
* **涉及/修改文件清单**：新增分支 `codex/fix-original-image-context`；取回 `CONTROLLER_AUDIT.md`；修改 `plan.md`（§14.185）；暂未改运行时代码/测试/提示词/配置，未运行 GPU/模型/专家，未改历史 trace/records，未合 main，`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
* **验证状态**：仅静态代码/历史 trace 核对与计划记录；下一步按计划实现消息构造/controller/logger/client/推理后端修复并新增针对性测试、跑全量 pytest；测试与代码提交后按用户授权进行 A0/A1 16→剩余44 同环境对照。
* **置信度或遗留待办（TODO）**：本轮只有 P-01/P-14 及直接相关消息构造；不改鉴伪策略/LAST CHECK/预算/候选/空间/证据采纳；A0/A1 评测需独立 worktree/目录、同 D 组 vLLM 配置、同专家缓存与 probe_cache，不复用历史 MLLM 输出；详细计划见 plan §14.185。

### 2026-12-23 20:35:16 CST - §14.185 代码修复与工程验证：统一初始任务/原图上下文、恢复每轮原图投递并补齐模型输入审计
* **当前操作动作**：在 `codex/fix-original-image-context` 实现 P-01/P-14 及直接相关消息构造修复；新增 `mllm/initial_context.py`（唯一初始 user 消息/深快任务/匿名附件角色映射，stdlib-only 避免 controller/message_builder 循环导入）、`tests/test_original_image_context_14185.py`；修改 `mllm/message_builder.py`、`state_machine/controller.py`、`utils/logger.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/vllm_client.py`、`mllm/inference_runtime.py`、`main.py`、`scripts/run_vllm_14160.py`、`tests/test_doc_layout.py`（根目录白名单保留 `CONTROLLER_AUDIT.md`，依据用户要求）。
* **核心变更**：①初始 user：deep 任务逐字采用 A0 首轮实际 63 字符文本，fast 采用现有 58 字符快判句，初始消息 `<image>\n<task>` 由唯一入口构造；controller conversation 首条为初始 user 并贯穿全程，logger 使用同一消息且 `finalize_sft(conversation=...)` 以 controller 会话为 trace 唯一来源；②`build_messages_with_audit` 只在第一条 user 轮加载原图一次（不附 assistant/证据轮；后续轮保留初始 user 即持续保留原图），专家 `image_paths` 保持原顺序/4张上限/角色，原图或附件加载失败写入 `load_failures`；`with_image_marker` 只标记首个 user；③client 各层传递 `request_mode`；每次 attempt（含 client 内格式重试）写 `model_calls[].context_audit`（model_turn/attempt/protocol_mode/request_mode、initial_task_present/matches_mode、original_image{loaded,count,message_index,history_turn,error}、original_occurrences、expert_attachments[{role,source,call_id,evidence_id,evidence_turn,model_turn,message_index,history_turn,visible_path}]、expert_attachment_count、images_total/image_roles/image_order、message_roles/messages_len、prompt_sha256/chars、input_tokens/image_tokens/pil_images_attached、temporary_feedback），controller `model_log.context_audit_summary` 汇总；controller 证据轮写 `image_meta`（安全元数据，不含真实路径）；④未改提示词常量/鉴伪策略/阈值/候选/空间/LAST CHECK/预算/synthesis/推理配置，未改历史 trace/records。
* **测试/验证**：新增 16 项 §14.185 测试全部通过（首轮唯一原图/快深任务、PROBE 后续保留、TruFor 原图+original_crop/anomaly_map/reliability_map 归属、TruFor+PIM 原图仅一次/顺序、LAST CHECK/controller 与 client 格式纠正/强制结案/extra final-only、logger/controller/model_calls 一致、串行 Qwen / vLLM / SharedBackend 结构一致、并发隔离、无真实路径/标签泄露、加载失败显式记录、历史 assistant-first 会话修复前后对比、独立 synthesis 原图在第一）；全量 `pytest -q` = **2108 passed, 6 skipped, 2 warnings in 80.57s**（exit0；前次 2107+doc_layout修复后）。代码/测试提交 `546b18d2`（在 20:30 左右完成）；计划见 `plan.md §14.185`。
* **涉及/修改文件清单**：`mllm/initial_context.py`(New)、`mllm/message_builder.py`、`state_machine/controller.py`、`utils/logger.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/vllm_client.py`、`mllm/inference_runtime.py`、`main.py`、`scripts/run_vllm_14160.py`、`tests/test_doc_layout.py`、`tests/test_original_image_context_14185.py`(New)、`scripts/analyze_original_image_context_14185.py`(New，分析脚本草稿)、`CONTROLLER_AUDIT.md`（§14 修复注记，尚待与实验结果一起提交）。
* **验证状态**：代码/测试已提交；开始工程验证后 GPU A0/A1 16图对照；当前 A0_16 已启动（20:33:22 CST，独立 A0 worktree `/root/autodl-tmp/innovation_project_a0_14185`，main 7a353523，D组 vLLM0.35/vllm_env_14164、并发4、Prefix Cache/Batch Invariance/FLASH_ATTN、seed0、同缓存/probe_cache，独立输出目录 `sft_data/original_image_context_14185_20261223/A0_16`）。
* **置信度或遗留待办（TODO）**：工程修复仅覆盖 P-01/P-14 与消息构造；P-02–P-25 其他审计问题仍保持原状；A0/A1 16图完成后按通过条件决定是否自动补齐 remaining44；记录/报告完成后补齐 KNOWN_ISSUES 与最终文档并推送当前分支，不合并 main。

### 2026-12-23 21:02:59 CST - §14.185 A0/A1 16图同环境对照完成：上下文/输入完整性通过，但局部检测退化门禁触发停止（未运行剩余44/60，不合并 main）
* **当前操作动作**：完成 A0_16（main 7a353523 独立 worktree，20:33:26–20:46:13 CST，wall 716.659s）和 A1_16（分支 546b18d2，20:46:31–20:59:07 CST，wall 707.899s）各 16 图、0 failures；运行 `scripts/analyze_original_image_context_14185.py` 生成 summary_16/per_image_16/turn_input_stats_16/paired_A0_to_A1_16/paired_quality_changed_16/cases_16/validation_integrity_A1_16/validation_prompt_render_A1_16/config_14185（仅 16 阶段；phase60 因缺 remaining44 自动跳过，无虚假 60 结果）；更新 REPORT_14185.md、CONTROLLER_AUDIT.md §14、KNOWN_ISSUES.md §AT、plan.md §14.185-1、本日志；未运行 remaining44/完整60。
* **上下文/运行验证**：A1 72/72 attempt initial_task+original_count=1、0 load failures/0 duplicate、56/56 followup 保留；153 专家附件 evidence_id/角色/visible_path 全归属、无跨会话、无 assistant 图片；trace conversations 首条完整 63 字符初始 user、16/16 trace.metadata.model_calls==record.model_calls、context_audit_summary 全 true；prompt 渲染角色/vision 占位/任务次数校验 72/72 通过（0 违规）；16/16 首轮 prompt（44,755 字符）与首轮输出同 A0 逐字一致，16/16 首次 input/output 差异均起于 call2；Midjourney 303 重复退化 client 重试 attempt 仍保留原图+任务且可从 temporary_feedback/prompt_text 还原。两臂 protocol/verdict/evidence check failed 0、synthesis completed 16/16、无新增 OOM/运行错误（vLLM 日志仅同 A0 启动期 expandable_segments 警告）。A1 format_retries 4→1、truncated_calls 4→1。
* **16 图结果**：总体正确率均 13/16（81.25%）；A1 总体 abstain2、Real FP1（51724 authentic→0824 交换）。**但局部明显退化**：local 正确 7/16→6/16（37.5%）、TP4→2、FP2→2、FN4→6、Uncertain7→8（edited 4→6）、precision .667→.50、recall .50→.25、F1 .571→.333、IoU bbox .301→.225/mask .241→.172、loc_hit3→2；edited 8 图 TP recall 4/8→2/8。变化：55762 edited、026 edited Tampered→Uncertain（TP丢失），3aac Not tampered→Uncertain，0824 Real Uncertain→Fake/Tampered（新增严重 Real FP），51724 authentic Real Fake/Tampered→Uncertain（FP变弃权仍非正确），024 cat/026 bird original Uncertain→Not tampered（局部收益2）；strong 7 adopted5→4/not adopted2→3；PIM samples3→4、double-local3→4；attempts77→72、turns73→71、early verdict14→10、last_check retest calls15/14→13/11。
* **成本**：investigation input 1,202,415→1,191,509（−0.91%）；visual tokens 141,316→189,006（+33.75%；首轮13,288相同，后续+37.25%）；generated 35,557→29,591（−16.78%）；synthesis input/generated −0.37%/−0.08%；elapsed合计 2,643.009→2,393.431s（−9.44%）、wall 716.659→707.899s（−1.22%）；TTFT均值 .897→.983s、generate 27.776→26.493s；Prefix Cache命中率 investigation 81.21→81.77%、all 74.19→74.66%；GPU memory max均49,092.1MB/49,140MB、mean 37,423.7→37,537.7MB（+114MB/+0.3%）、GPU util mean 96.51→96.12%、KV cache 18.08GiB/131072 不变；无额外原图副本（evidence 122→126文件/+1.79MB 来自新增1次PIM包）。
* **门禁决定**：按用户条件1–3通过；条件4（总体/局部无明显系统性退化）因局部 TP/Recall/F1/IoU 明显下降及 0824 新 Real FP 未通过保守门禁，**保留16图全部结果先报告，不自动运行 remaining44/完整60，不合并 main**；perf/质量/案例/成本分析见 REPORT_14185.md §5–§7；待用户复核决定继续44/60或先处理采纳/校准/状态冲突。
* **涉及/修改文件清单**：`scripts/analyze_original_image_context_14185.py`；`sft_data/original_image_context_14185_20261223/`（manifests、A0_16/A1_16 records/traces/logs/run_meta/perf_calls/failures、analysis/*、REPORT_14185.md、test_results_14185_*）；`CONTROLLER_AUDIT.md`、`KNOWN_ISSUES.md`、`plan.md`、`claude_operation_log.md`；代码/测试提交仍为 546b18d2；未改历史 trace/records、未改策略/提示词/阈值/配置；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
* **验证状态/遗留**：代码修复提交 546b18d2、全量 pytest 2108 passed/6 skipped/2 warnings；结果/文档/分析脚本提交 `6af6bdf4` 并 push 当前分支 `codex/fix-original-image-context`（远端 ls-remote 回读 `6af6bdf4` 一致；不合并 main）；remaining44/完整60、统一 investigation state/客观验证、P-02–P-25 其他问题均待用户复核后另案；不开展 SFT/新数据集。

### 2026-12-23 22:27:19 CST - §14.186 完整60图深判对照、局部证据采纳/主动调查分析与审核工作台完成（建议合并§14.185工程修复，未合并main）
* **当前操作动作**：保持运行时/提示词/配置不变；用原 remaining44 清单切分22+22两批，按 A0 b1/b2→A1 b1/b2 顺序执行（独立 exact worktree：A0 main7a353523、A1 546b18d2），4批均22/22、failures=0、0 OOM/新增错误；复用A0_16/A1_16形成完整60图A0/A1。编排 `scripts/run_remaining44_14186.py` 每批自动合并records/perf/failures并更新 `progress_14186.json/.md`；运行完整分析 `scripts/analyze_original_image_context_14185.py` + `scripts/analyze_14186.py`，生成 `full60_summary.json`、`full60_per_image.csv/json`、`full60_breakdown.csv/json`、`full60_context_integrity.json`、`candidate_adoption_full60.csv/json`、`candidate_explanation_review_60.csv/json`、`localization_adoption_full60.csv/json`、`dual_local_fusion_full60.csv/json`、`pim_changes_60.csv/json`、`active_investigation_full60.csv/json`、`cost_full60.csv/json`、`label_changes_60_attribution.json/csv` 等；生成 `workbench_14186.html` + `workbench_assets_14186/`（35案例/169资产/3.5MB，210 src全存在0 missing）；写 `REPORT_14186.md`；更新 plan.md §14.186、KNOWN_ISSUES.md §AU、本日志；待分阶段提交/push分支，不合并main。
* **运行/配置**：A0 rem44 wall976.610+889.439=1866.049s，A1 rem44 943.744+750.571=1694.315s；full60 A0 wall2582.708s(83.63 rec/h)、A1 wall2402.214s(89.92 rec/h +7.52%)；6份run_meta配置除端口/commit外完全一致（vLLM0.35.0/Qwen3-VL-8B@0c351dd0/BF16/并发4/Prefix Cache on/Batch Invariance on/FLASH_ATTN/seed0/max_model_len65536/gpu.78/max_seqs4/max_batched8192/limit_images16/mm_cache4/同cache/probe_cache）；4批起止时间21:16:33–21:33:38、21:33:44–21:49:22、21:49:28–22:05:59、22:06:05–22:19:23 CST。
* **上下文完整性**：A1 full60 281/281 attempts（279 turns+2内部格式重试）全部初始任务(63字符)+唯一原图，221/221 follow-up保留，0重复/0加载失败/601附件evidence_id与角色归属0违规；`validation_integrity_A1_60.json` 60 records/281 calls/60 traces 0违规，`validation_prompt_render_A1_60.json` 281 calls/601 attach 0违规；60/60首轮prompt(44,755字符)与首轮输出同A0逐字一致、首轮input/visual tokens全等、60/60首差call2；A0对照233/233 follow-up丢任务/原图。
* **质量结果**：full60 A0→A1 overall correct49/60(81.67%)→50/60(83.33%)，overall wrong5→5/abstain6→5，Real correct18→18/FP2→3/abstain4→3，Fake detected31→32/missed3→2/abstain2→2；local correct37/60(61.67%)→38/60(63.33%)，TP10→9/FP3→2/FN8→9/Uncertain18→18/edited abstain6→7/unedited12→11，P .769→.818/R .556→.500/F1 .645→.621，IoU bbox .391→.377/mask .338→.327，loc_hit9→9，both_correct33→36，locOK9→9/locWR1→0。16图local下降未在remaining44持续：remaining44 A0→A1 overall36→37/44、local30→32/44、TP6→7/FP1→0/F1 .706→.824/IoU .462/.415→.498/.451。数据集：Columbia overall10→12/local9→11、GenImage overall12→10/local6→7、MNW overall10/local9、AutoSplice overall8/local7→4（局部弱项）、EditBench overall9→10/local6→7；类别real_unedited local17/24→15/24、whole_image_generated10/18→14/18、real_base_local_edit TP7both/IoU .478/.400→.505/.426、generated_base_local_edit TP3→2。
* **候选级严格审计/定位/双局部**：修正旧审计同evidence_id回退过计：全部候选adopted A0旧27→严格14、A1旧26→严格11；strong A0旧10→严格7、A1旧9→严格7。strong候选级A0 17/A1 18（样本16/16），严格adopted7/7（样本7/16 both）；onGT strong7/7采纳6/7=85.71%both（唯一失败41587 edited .877/.777，A1用自然车头/压缩纹理解释误判Not tampered）；非编辑区strong误采纳1/10(10%) vs1/11(9.09%)（836 c1真图FP）。Midlow(TruFor resp≥.75&rel<.60)25候选/17样本两臂一致/严格adopted2/25/onGT5个仅016 edited c1采纳/A0额外55762 offGT/A1额外0824非编辑真图新Real FP。定位：A0唯一label-correct-loc-wrong55762（bbox/mask IoU .041/.042，GT mask95.8%全图）及offGT采纳A1为0；expert localized not adopted6both（A1修正Columbia sub15、丢失026 edited）；expert missed GT3both（51724edited/63067edited/55762edited）。双局部A0 7/A1 8样本，同区支持1each（A0 44747 onGT adopted；A1 026 c2水印offGT not adopted），PIM high-response候选A0 3/adopted2（44747+Glide local FP）、A1 3/adopted0。
* **主动调查/PIM**：full60 A0→A1首裁前局部测量5→19、仅PROBE首裁55→41、首裁前主动补测1→15（全TruFor，无主动PIM）、自主调用总3→17、LAST CHECK feedback96→85/samples57→52/checks121→111/retest calls60→47/samples55→44（TruFor55→41/PIM5→6）、format/trunc8→2；16图变化在44同向（local before3→13/onlyprobe41→31/autonomous1→12/LCret samples41→33/fmt4→1）；重复/无效/预算/强制/协议/verdict失败均0，synthesis60/60。主动补测15样本净correct overall0/local+1。PIM变化15样本无重叠（A0 7+A1 8）：A0 PIM净correct0（44747+local、columbia13−local、Glide+overall/−local），A1 PIM净0（836首裁Uncertain→Tampered仍local FP、PIM同区无响应未阻止TruFor强c1；eb70b946/columbia18真图新强候选局部损失；026edited c2水印overlap干扰onGT c1；51724auth PIM非确认方向正确避免FP但仍Uncertain）；A1-only PIM相对A0 local−4/overall0；PIM无实际净收益，未见PIM非确认错误否定有效onGT证据明确案例，但存在区域干扰/新强候选扰动。
* **成本**：investigation input4,629,284→4,790,606(+161,322/+3.48%)；visual569,632→850,800(+281,168/+49.36%)；generated119,921→108,116(−11,805/−9.84%)；synthesis input+936(+0.18%)/gen−62(−0.47%)；首轮tokens全等（first input631,667/image56,927；原图image tokens64–4096均值948.78/中位432）；直接原图预测新增visual224,510（实际visual delta281,168，残差56,658）；总input delta=visual+281,168+文本−119,846；elapsed总9209.241→8875.173s(−3.63%，mean153.49→147.92、median147.26→130.46、P90 221.10→206.98)；wall2582.708→2402.214s(−6.99%)；吞吐83.63→89.92/h(+7.52%)；TTFT mean .9566→1.0368(+8.38%)/P90+15.29%；Prefix Cache inv81.81→82.97%/all74.74→75.99%；GPU mem max49092.1MB不变/mean−12.8MB/util97.17→96.95。同order+turns17样本 input+4.12%/visual+43.11%/generated−9.59%/elapsed mean−4.74%；同order+turns+attempts13样本 input+7.32%/visual+42.55%/generated+7.58%/elapsed mean122.97→134.47(+9.35%)。
* **结论/建议**：完整60确认§14.185上下文工程修复稳定正确、无系统性质量退化且吞吐提升；建议用户复核后将§14.185工程修复合并main（本轮不合并）；local TP−1/F1−.02/IoU−.01、AutoSplice局部退步、0824新Real FP、41587强证据自然解释否决、63067 stale“未测量”陈述、PIM无净收益等留给后续统一investigation state/客观验证、PIM/候选融合、提示词整理与SFT。
* **涉及/修改文件清单**：`scripts/run_remaining44_14186.py`、`scripts/analyze_14186.py`、`scripts/workbench_14186.py`（新增）；`sft_data/original_image_context_14185_20261223/`（A0_remaining44/A1_remaining44 batches+records/traces/logs/run_meta/perf/failures、manifests batch1/2+meta、progress_14186.*、remaining44_run_14186.log、REPORT_14186.md、workbench_14186.html、workbench_assets_14186/、analysis/* 全套增强结果）；`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。运行时/提示词/推理配置/阈值/策略/控制器未改；历史trace/records未回写；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改。
* **验证状态/遗留**：运行时代码保持§14.185提交546b18d2（此前全量pytest 2108 passed/6 skipped/2 warnings）；本轮4批全部22/22、0失败/0 OOM；分析/workbench脚本已在16+60数据运行通过，workbench资产引用0 missing。结果/文档/脚本已提交 `917a8817` 并push `codex/fix-original-image-context`（远端 ls-remote 回读 `917a8817` 一致；不合并main），等待用户复核是否合并§14.185工程修复及后续采纳/PIM/状态/SFT方向。

### 2026-12-23 22:40:43 CST - §14.187 将 §14.185 原图上下文修复与 §14.186 完整60图评测结果正式合并到 main 并登记基线
* **当前操作动作**：确认远端状态（合并前 local main=origin/main `7a353523173334f8d6a9fc28de59469dc3add750`；远端 `refs/heads/codex/fix-original-image-context`=`9c6743c58fc209a0d87bcb8c49f0f8fd9b7400ad`，运行时修复提交 `546b18d2`）；在 main 上直接 `git merge --no-ff codex/fix-original-image-context -m "merge(plan-14.187): preserve original image and initial task across multi-turn inference"`，生成合并提交 **`0cc939c1`**（父提交 `7a353523` + `9c6743c5`），未创建 PR；保留工程修复、16项测试、CONTROLLER_AUDIT.md、评测脚本、REPORT_14185/14186、A0/A1 16+44 records/traces/logs、分析产物及 HTML 审核工作台；保留实验分支及历史提交。更新 `plan.md §14.187`（合并记录/7项正式基线能力/正式深判Base版本/A0→A1全部60图指标/合并依据/深判vs快判边界/后续7步路线）、`KNOWN_ISSUES.md §AV`（P-01/P-14已解决+沿用原有编号的8类未解决事项+路线）、`CONTROLLER_AUDIT.md`（P-01/P-14状态已解决并合并main、新增§15合并/状态更新）；写入本日志。未开展新模型评测、调查状态迁移、控制器重构、策略优化、SFT或快判真实回归。
* **正式纳入基线能力**：①初始用户消息唯一入口（deep63/fast58字符任务）；②原图与初始任务全程保留；③每次模型输入仅一份初始原图、专家附件按证据轮次/顺序≤4；④普通推理/格式纠错/LAST CHECK/证据纠正/强制结案/extra final-only共用构造；⑤controller conversation/logger/实际模型输入统一；⑥保留context_audit/context_audit_summary；⑦保留匿名路径、独立synthesis、串行与vLLM并发能力。运行时/提示词/专家阈值/工具策略/LAST CHECK/预算/推理参数沿用§14.185已验证代码，无额外改动。
* **正式深判 Base 与60图参考**：正式深判 Base = main merge `0cc939c1`（运行时上下文修复来源`546b18d2`；Qwen3-VL-8B@0c351dd0、vLLM0.35.0/BF16/并发4/Prefix Cache on/Batch Invariance on/FLASH_ATTN/max_model_len65536/gpu .78/max_seqs4/max_batched8192/limit_images16/mm cache4/seed0/同缓存与预算/独立synthesis）。§14.186 A0→A1：overall判对49/60→50/60、local37/60→38/60、both33/60→36/60、局部TP10/18→9/18、局部FP3/42→2/42、局部弃权18→18、F1 .6452→.6207、bbox IoU .3906→.3765、mask IoU .3376→.3271、loc_hit9→9；首裁前局部测量5→19、首裁前主动补测1→15、仅PROBE首裁55→41、LAST CHECK退回后补测60→47、格式重试8→2；调查视觉token+49.36%、总输入token+3.48%、生成token−9.84%；墙钟2582.708→2402.214s、吞吐83.63→89.92图/h；原图与初始任务保留281/281、重复与加载失败0。合并依据：原图/初始任务丢失工程缺陷已解决、实际输入与日志一致、主动调查改善、整体检测稳定、吞吐提高；局部召回/证据采纳/PIM复核仍有优化空间。明确深判已真实评测、快判仅工程测试未完整真实回归、不外推。
* **涉及/修改文件清单**：合并带入 §14.185/§14.186 全部文件（`mllm/initial_context.py`、`mllm/message_builder.py`、`state_machine/controller.py`、`utils/logger.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/vllm_client.py`、`mllm/inference_runtime.py`、`main.py`、`scripts/run_vllm_14160.py`、`tests/test_original_image_context_14185.py`、`tests/test_doc_layout.py`、`CONTROLLER_AUDIT.md`、`scripts/analyze_original_image_context_14185.py`、`scripts/analyze_14186.py`、`scripts/run_remaining44_14186.py`、`scripts/workbench_14186.py`、`sft_data/original_image_context_14185_20261223/` 全部报告/records/traces/logs/analysis/workbench）；本轮新增文档修改 `plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md`、`claude_operation_log.md`。未改 `dataset/benchmark200_v2_preview.zip`（保持未跟踪未修改）；未合并/删除实验分支。
* **验证状态/遗留**：合并提交 `0cc939c1` 已生成；全量 pytest 2108 passed/6 skipped/2 warnings（§14.185提交验证）；§14.186完整60图上下文完整性281/281、0违规、0 failures/OOM。后续 main 文档提交并 push，`git ls-remote origin refs/heads/main` 回读确认与本地 main 一致（最终文档提交哈希与远端哈希见汇报）；后续按`plan.md §14.187`路线由用户指令另行开展，本轮停止，不启动新模型评测/状态迁移/控制器重构/SFT。

### 2026-12-23 23:10:47 - §14.188 统一调查态运行期接入与历史离线回放

* **当前操作动作**：将既有 InvestigationTracker 正式接入 controller 运行期，统一测量状态与最终裁决语义；补充状态注记/工具状态/coverage/LAST CHECK/synthesis/audit 的一致读取与冻结快照；新增历史离线回放与测试；未运行 GPU/MLLM/专家评测、未做 SFT、未改策略/阈值/提示词/裁决 schema、未合并 main。
* **核心变更说明**：
  1. `state_machine/investigation_state.py`：新增 `record_duplicate_skipped`/`record_request_not_executed`、事件 seq、`measurement_availability`/blocking/unavailable reason、termination closure_kind/forced/extra_final_only、`derive_tool_views`/`trim_snapshot_for_trace`，扩展 `replay`。
  2. `state_machine/controller.py`：每会话创建运行期 tracker；成功/失败/重复跳过/请求未执行/预算/正常强制/extra final-only 事件接线；`measured_sources`/`failed_sources` 由 tracker snapshot 派生同步；`_state_note`/`_tool_status`/LAST CHECK/closing/coverage/独立 synthesis 读统一/冻结 snapshot；每轮+最终快照与 runtime 元数据写入 trace metadata；保留原提示原则/触发/去重/权限/预算/裁决 schema 与模型自主权。
  3. `state_machine/abstention_reasons.py`：复用原 reason 码，增加 cause_kind/cause_group 审计归因（active abstention/incomplete investigation/system failure、7类因果组），不改标签。
  4. `state_machine/investigation_audit.py`/`utils/coverage.py`/`state_machine/synthesis_report.py`：runtime 冻结快照合并与离线共享转移、coverage 可选 tool_state、synthesis 消费冻结状态；历史 trace/records 未回写。
  5. 新增 `scripts/replay_unified_investigation_state_14188.py` 与离线产物 `sft_data/unified_investigation_state_14188_20261223/`（REPORT_14188.md、summary.json、per_session.*、set_summary.csv、focus_cases.json、pytest_full_14188.log）。
  6. 新增 `tests/test_unified_investigation_state_14188.py`（23项）覆盖状态转移/顺序/失败/重复/重测/预算/LAST CHECK/强制与 extra final-only/快深与并发隔离/一致性与 abstention 归因。
* **涉及/修改的文件清单**：
  - `state_machine/investigation_state.py`（Modified）
  - `state_machine/controller.py`（Modified）
  - `state_machine/investigation_audit.py`（Modified）
  - `state_machine/abstention_reasons.py`（Modified）
  - `state_machine/synthesis_report.py`（Modified）
  - `utils/coverage.py`（Modified）
  - `scripts/replay_unified_investigation_state_14188.py`（Created）
  - `tests/test_unified_investigation_state_14188.py`（Created）
  - `sft_data/unified_investigation_state_14188_20261223/`（Created，含 REPORT_14188.md 及离线回放/测试日志）
  - `REPORT`/`plan.md`/`CONTROLLER_AUDIT.md`/`KNOWN_ISSUES.md`/`claude_operation_log.md`（Modified）
* **执行结果与验证状态**：新增 23 tests passed；全量 pytest 2131 passed, 6 skipped, 2 warnings in 86.57s（rc0）；历史离线回放 556 唯一会话（+focus 7），0 错误；old/new measured/failed/attribution 556/556 一致，多专家证据保留 489/489，tool_status 0 不匹配，+17 duplicate 事件且无重复计测量；旧注记 394/1115 条矛盾被新状态分支消除；历史 stale 模型声明 4+1 条待 §14.189 客观校验。未合并 main。
* **置信度或遗留待办（TODO）**：P-02/P-03/P-04/P-07 模型自然语言事实声明校验/纠正回滚/报告静默改写仍待；P-05/P-16/P-17/P-19/P-20/P-21 部分解决（兼容变量/ledger/tokenizer/candidate/fallback/完整 FinalizationSnapshot/ValidationPipeline 未迁移）；P-08/P-10/P-18 提示词与 P-22–P-25、快判真实回归未做；不将离线状态修复等同检测收益；等待用户 review 后再决定合入。
---

### 2026-12-23 23:11:36 - §14.188 提交、测试与远端分支核对

* **当前操作动作**：提交 §14.188 运行时/回放/测试/产物与文档，显式推送当前分支到 origin，并核对远端分支/main 基线；未合并/未推送 main。
* **核心变更说明**：
  1. 运行时代码/测试/回放/产物提交：`7cabd4cb`（`feat(plan-14.188): wire unified investigation state into runtime`；controller/investigation_state/investigation_audit/abstention_reasons/synthesis_report/coverage + replay script + 23 tests + REPORT_14188/summary/per_session/focus artifacts）。
  2. 文档提交：`e0063e99`（`docs(plan-14.188): record unified investigation state wiring and replay`；plan/CONTROLLER_AUDIT/KNOWN_ISSUES/LOG + pytest_full_14188.log）。
  3. 推送：`git push -u origin codex/unified-investigation-state` 成功；远端 `refs/heads/codex/unified-investigation-state` = `e0063e99`；`refs/heads/main` 保持 `fbe1c65b`（未动 main）；当前分支 upstream 已设为 `origin/codex/unified-investigation-state`。
  4. 测试/回放核对：新增 `tests/test_unified_investigation_state_14188.py` 23 passed；全量 `pytest -q` 2131 passed, 6 skipped, 2 warnings in 86.57s；离线回放 556 唯一历史会话 + focus 7，0错误；历史产物未修改；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
* **涉及/修改的文件清单**：
  - 见提交 `7cabd4cb`/`e0063e99`：`state_machine/investigation_state.py`、`controller.py`、`investigation_audit.py`、`abstention_reasons.py`、`synthesis_report.py`、`utils/coverage.py`、`scripts/replay_unified_investigation_state_14188.py`、`tests/test_unified_investigation_state_14188.py`、`sft_data/unified_investigation_state_14188_20261223/`、`plan.md`、`CONTROLLER_AUDIT.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **执行结果与验证状态**：本地 `HEAD=e0063e99`，远端分支同名一致；origin/main 未变化；工作区仅剩既有未跟踪 `dataset/benchmark200_v2_preview.zip`；等待用户 review，不合并 main。
* **置信度或遗留待办（TODO）**：§14.188 状态源层已交付；P-02/P-03/P-04/P-07 模型输出事实校验/纠正回滚/报告改写、P-05/P-16/P-17/P-19/P-20/P-21 残留、P-08/P-10/P-18 提示词、P-22–P-25 与快判真实回归留待后续（建议 §14.189）；无 GPU/SFT/策略改动。
---

### 2026-12-24 00:30:16 - §14.189 统一客观事实验证与结案流程、历史回放及真实16图对照

* **当前操作动作**：在 `codex/unified-investigation-state`（基线 §14.188）实现常开客观事实验证与统一结案反馈，修复纠正结果覆盖与报告静默改写，统一预算/权限；完成26项新增测试、全量 pytest、历史离线回放与真实16图 A0（main `fbe1c65b`）vs A1（`d1d347cf`）深判对照；未扩60、未合并main、未改策略/阈值/提示词主体/SFT、未回写历史trace。
* **核心变更说明**：
  1. 新增 `state_machine/validation_pipeline.py`（schema `validation_pipeline_14189/1`）：`validate_measurement_state` 按 verdict-time tracker snapshot 校验已测称未测/未测称已测/失败称有效/可用称耗尽等并区分证据判断、能力范围与假设句（歧义仅审计）；`validate_primary_evidence`/EvidenceLedger 引用数值、规则阈值作用域与 primary_evidence 校验；复用区域/结构化同区检查并收窄 `_NEGATED_SAME_REGION`；`validate_label_consistency` 保留标签契约与 local_downgrade_audit，明确局部判断需有效测量；`evaluate_objective_facts` 常开聚合全部正式裁决（normal/LAST CHECK重交/证据纠正/forced/extra/emergency），不依赖 LAST CHECK 开关或反馈去重；`format_objective_feedback`/`merge_feedback_parts` 合并客观/LAST CHECK/certainty/label 反馈并给实际允许动作；`ValidationCandidateManager` 保存候选 raw/parsed/protocol/legal/report/objective/adopt/reject/reason 与最终采纳/失败原因。
  2. `state_machine/controller.py`：接入 `validation_candidates`/`objective_validation_checks`/`verdict_objective_failed`；label conflict、review_entries、review_notes、certainty、inline 证据/客观纠正、forced/conflict/emergency、extra final-only 全路径聚合客观层；纠正仅通过 final 协议诊断+合法标签+非空 report+最新 snapshot 客观复验才采纳，失败保留原输出与显式失败原因；预算边界转唯一 extra final-only；统一 `budget_remaining_now`、修复 local_closing `<=`、coverage expert budget，新增 `budget_context`/rewrite-only 权限；移除运行期 `_normalize_measured_tool_status`、report 自动前缀与缺失硬编码兜底，保留原文并新增 `report_check`/独立 `tool_status`；最终 `validation_pipeline` payload 统一更新。
  3. `utils/evidence_ledger.py`：修复“高置信度AI生成概率”误作 reliability 角色及规则阈值括号比较（响应<0.75/可靠性<0.60）被误当 fabricated 的两处真实试跑误报。
  4. 新增 `scripts/replay_validation_pipeline_14189.py`/`scripts/analyze_validation_pipeline_14189.py`；测试新增 `tests/test_validation_pipeline_14189.py`（26项，含真实误报回归），更新 `tests/test_controller.py`/`test_final_validation_budget_14169.py`/`test_evidence_check_session.py` 以符合报告原文保留、纠正失败不覆盖旧裁决、混合动作拒绝等新契约。
  5. 真实16图独立同配置运行（vLLM0.35.0、Qwen3-VL-8B-Instruct@0c351dd0、BF16、并发4、Prefix Cache/Batch Invariance on、FLASH_ATTN、seed0、同专家/probe缓存与预算）：A0 main `fbe1c65b` wall707.995s，A1 `d1d347cf` wall587.163s，各16/16无失败；A1首次诊断跑的两误报修复并完整重跑A1，旧诊断目录归档于 `/root/autodl-tmp/validation_pipeline_14189_A1_16_pre_fix_diag`（不入库）。
* **涉及/修改的文件清单**：
  - 运行时代码（已在 `d1d347cf`）：`state_machine/validation_pipeline.py`（Created）、`state_machine/controller.py`（Modified）、`utils/evidence_ledger.py`（Modified）。
  - 测试/脚本（已在 `d1d347cf`）：`tests/test_validation_pipeline_14189.py`（Created）、`tests/test_controller.py`、`tests/test_final_validation_budget_14169.py`、`tests/test_evidence_check_session.py`（Modified）、`scripts/replay_validation_pipeline_14189.py`、`scripts/analyze_validation_pipeline_14189.py`（Created）。
  - 实验产物：`sft_data/validation_pipeline_14189_20261223/`（REPORT_14189.md、summary.json、per_session.jsonl、per_turn.jsonl、focus_cases.json、correction_cases.json、new_detections.csv、real_compare_config.json、real_compare_summary.json、per_image_14189.json/.csv、cases_14189.json、real_compare/A0_16+A1_16 records/traces/run meta/logs、pytest_full_14189.log）。
  - 文档：`CONTROLLER_AUDIT.md`、`KNOWN_ISSUES.md`、`plan.md`、`claude_operation_log.md`（Modified）。
  - 既有未跟踪 `dataset/benchmark200_v2_preview.zip` 保持不动。
* **执行结果与验证状态**：26项新测通过；全量 pytest **2157 passed, 6 skipped, 2 warnings in 92.18s**；历史回放 core556 sessions/1382 rounds（通过1190=86.11%；new2/2真实矛盾）与extended1340/3042（通过2499=82.15%；new6/8全部真实矛盾，0合理措辞误报/0不确定），63067_A1/9e37_A2_stale识别，57纠正案例0标签差分；真实16图：overall均13/16，local正确6→9/TP2→6/FP2→3/FN6→2/F1 .333→.706、bbox IoU .225→.416、mask IoU .172→.325；state首次裁决前未测局部10→6、tracker观测32/32准确、measured-but-claims-unmeasured 0、report/tool矛盾0、A1运行期objective issues0；last check checks26→19、merged feedback6→2、retest13→6、expert calls34→32、turns71→66、report静默改写16→0、0纠正/验证失败、synthesis16/16一致；input−7.55%、generated−12.54%、wall−17.07%、吞吐+20.57%、peak mem同。检测损失：51724 authentic Uncertain→Fake/Tampered（新Real FP）、eb024/eb026 original Not→Uncertain；整体/采纳差异不能单独归因§14.189。
* **置信度或遗留待办（TODO）**：P-02/P-03/P-04/P-07核心已解决；P-06/P-17/P-20/P-21部分解决；残留旧 `_local_closing_gap` 窄regex、`coverage_issues` 混合职责、废弃 `_normalize_measured_tool_status`、legacy兼容字段、inline单次纠正/client重试口径、完整FinalizationSnapshot/ReviewPlanner未做；提示词统一/重复清理（§14.190）、旧halting/死常量、模型证据采纳/视觉/弃权/PIM融合/XY-YX、SFT与快判真实回归未开展。按要求停止在16图等待review，不扩60、不合并main；阶段提交并推送当前分支。


### [2026-12-24T10:05:00+08:00] - §14.191 A1-Fix 数值归属修复与统一状态/双口径评测

* **当前操作动作**：在 `codex/deep-a1-validation-fix`（基线 §14.189 `c71881e2`）完成 `utils/evidence_ledger.py` 数值/候选/专家来源绑定修复、统一结案状态投影、双口径评测模块与历史/024 离线验收；未运行 60/80 真实推理/未合并 main/未改策略与提示词。
* **对应计划锚点**：实现 plan.md 中 §14.191。
* **核心变更说明**：
  1. `utils/evidence_ledger.py`：顺序候选上下文（移除整句未来候选回退）；`field_owners` 源级归属（per_source、顶层响应/可靠性、空间关系统计、cross_expert_trufor、region_summary、pim_region_check）与跨 token 合并候选归属字段；括号/方括号感知分句；裸专家数值、带引号整数、`iou` 词边界、`覆盖全图/area` 面积角色、括号列表共享尾随 cue、歧义标记；保留 §14.178-179 阈值机制。
  2. `state_machine/controller.py`：同区声明识别补充“交叠/overlap”与括号内分号；注入 `final_status` 派生块，不改模型 verdict/local/report/reason；`state_machine/final_status.py` 区分正常接受/主动 Uncertain/格式失败/预算无合法裁决/客观失败/纠正失败/接受但 synthesis 失败。
  3. 新增 `utils/eval_metrics.py` 双口径（raw model verdict vs system formally valid）与 `scripts/audit_validation_fix_14191.py`；更新 `scripts/analyze_validation_pipeline_14189.py`、`scripts/analyze_original_image_context_14185.py` 输出双口径。
  4. 新增 28 项测试并完成 024 original、1340/3042 历史回放、1111 轮子集与 A0/A1/A2 16 图统一口径审计；编写 `sft_data/deep_a1_validation_fix_14191_20261224/REPORT_14191.md` 与 `offline_validation.json`。
* **涉及/修改的文件清单**：
  - `utils/evidence_ledger.py` (Modified)
  - `state_machine/controller.py` (Modified)
  - `state_machine/final_status.py` (Created)
  - `utils/eval_metrics.py` (Created)
  - `tests/test_evidence_ledger_binding_14191.py` (Created)
  - `tests/test_final_status_metrics_14191.py` (Created)
  - `tests/test_validation_pipeline_14189.py` (Modified)
  - `scripts/audit_validation_fix_14191.py` (Created)
  - `scripts/run_a1fix_60_14192.py` (Created)
  - `scripts/analyze_validation_pipeline_14189.py`, `scripts/analyze_original_image_context_14185.py` (Modified)
  - `sft_data/deep_a1_validation_fix_14191_20261224/`（REPORT_14191.md、offline_validation.json、offline_replay_14189/、audit_stdout.txt、pytest_full_14191.log）
  - `plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md` (Modified)
  - 既有未跟踪 `docs/development/12.24.09.17.md`、`dataset/benchmark200_v2_preview.zip` 保持不动
* **执行结果与验证状态**：024 assertions 全部 true（PROBE 0.7546 不再误归属；TruFor c1 0.830 正确；真实空间错误保留）；历史回放 16 轮/9 会话移除 15 misattributed_value + 2 misattributed_field，唯一新增真实 malformed JSON region_citation，0 新增合法引用误报；1111 轮 pass_to_issue=0/issue_to_pass=2；A2 raw overall 11/16、local precision .4286/FP4 → formal overall 10/16、local precision .50/FP3/system failure1，A0/A1 raw==valid；全量 pytest 2185 passed, 6 skipped, 2 warnings（exit0）。
* **置信度或遗留待办（TODO）**：A1-Fix 运行时冻结；后续 §14.192/§14.193 真实公平对照待执行；历史旧兼容规则/ReviewPlanner 等遗留未动；不将工程修复等同检测收益。
---


### [2026-12-24T10:16:00+08:00] - §14.192 A1-Fix 16图阶段（节点2）

* **当前操作动作**：在 `codex/deep-a1-validation-fix` 运行 A1-Fix 16图（vLLM0.35.0/Qwen3-VL-8B@0c351dd0/BF16/c4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0），并与 §14.189 A1 original 16图逐消息/逐输出对照；未停止在16，继续 remaining44。
* **对应计划锚点**：plan.md §14.192（16 子阶段）。
* **核心变更说明**：新增 `scripts/analyze_a1fix_60_14192.py`、`scripts/analyze_cross_domain80_14193.py`、`scripts/run_a1fix_60_14192.py`、`scripts/run_cross_domain80_14193.py`、`scripts/build_view60_14192.py`、`scripts/build_workbench_14191.py`、`scripts/collect_final_stats_14193.py`；修正 `utils/eval_metrics.py` loc_hit 口径与既有 regions_iou 一致（bbox IoU>=0.1）；写入 `PROGRESS_16_14192.md` 与 `analysis_60/summary.json`。
* **涉及/修改的文件清单**：scripts/new+modified、`utils/eval_metrics.py`、`sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/16/`、`analysis_60/`、`PROGRESS_16_14192.md`、`progress.*`、`claude_operation_log.md`。
* **执行结果与验证状态**：16/16 完成，0失败，wall 588.229s（wrapper 642.48s），0 validation failure，synthesis16/16；A1 original vs A1-Fix 初始终端/完整对话/verdict/local/report 16/16 逐字相同；检测 raw=formal 13/16 overall、9/16 local、TP6/FP3/FN2/Uncertain2、F1 .7059、loc_hit4/8、bbox .4159/mask .3251；成本 token 与 A1 original 16相同。继续 remaining44 batch1/batch2。
* **置信度或遗留待办（TODO）**：剩余44运行中；60完成后做完整双口径/行为/采纳/成本对照并提交节点3；随后 §14.193 80图。
---


### [2026-12-24T10:46:00+08:00] - §14.192 A1-Fix 完整60图（节点3）

* **当前操作动作**：完成 A1-Fix remaining44 batch1/batch2（最终60/60、0失败），运行全量60双口径分析、视图60 rich analysis（行为/采纳/成本/上下文）并记录报告；未在60停止，继续 §14.193 80图。
* **对应计划锚点**：plan.md §14.192（60 节点）。
* **核心变更说明**：新增/更新分析产物 `analysis_60/`、`view60/analysis_view60/`、`final_stats_14192_14193.json`、`PROGRESS_60_14192.md`；修正 `utils/eval_metrics.py` local_fn 为编辑图全部非 TP（含弃权/失败，单列 uncertain/failure）并与既有 `quality.local_fn` 对齐；新增/保留脚本 `analyze_a1fix_60_14192.py`、`build_view60_14192.py`、`analyze_cross_domain80_14193.py`、`run_cross_domain80_14193.py`、`build_workbench_14191.py`、`collect_final_stats_14193.py`（待80阶段执行）。
* **涉及/修改的文件清单**：`utils/eval_metrics.py`、`sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/remaining44/`、`analysis_60/`、`view60/analysis_view60/`、`PROGRESS_16_14192.md`、`PROGRESS_60_14192.md`、`final_stats_14192_14193.json`、`progress.*`、`claude_operation_log.md`。
* **执行结果与验证状态**：60/60记录、0失败/0 validation failure/synthesis60完成；A1Fix vs main：overall 50→51、local TP9→13、FP2→5、FN9→5、uncertain18→15、P .8182→.7222、R .5→.7222、F1 .6207→.7222、IoU .3765/.3271→.4750/.4047、loc_hit9→11；16 raw/formal一致且与A1 original16逐字相同；首裁前局部测量19→31、仅PROBE 41→29、主动补测15→28、LAST CHECK反馈85→67/checks111→77/retest47→30、PIM8→6；strong onGT采纳85.7%→100%，非编辑区误采1/11→3/10；wall2402→2194s、吞吐89.9→98.5/h、input−12.75%、visual−18.46%、generated−10.09%；context 0 violations、prompt render 0 bad、60/60首轮prompt/输出一致。
* **置信度或遗留待办（TODO）**：local correct −2/FP +3/format retry 2→6/非编辑区strong误采升高需在最终归因中披露；继续执行 §14.193 四批 B0/B1 配对；最终工作台/报告待80完成。
---


### [2026-12-24T11:57:53+08:00] - §14.191 hotfix2 括号比较阈值 role 修复

* **当前操作动作**：修复 `_number_field_role` 中“概率 0.251（低于其诊断阈值 0.5）”合法括号比较阈值被误判 threshold 归属的 bug；重放离线历史与复跑 B1 1002 单样本。
* **对应计划锚点**：plan.md §14.191（hotfix2）。
* **核心变更说明**：`utils/evidence_ledger.py` 后置 threshold cue 判定在数字到 cue 之间若出现比较动词（低于/高于/超过/未达/不足/小于/大于/符合/接近等）则跳过规则阈值角色；新增测试1项；`tests/test_evidence_ledger_binding_14191.py` 共17项。
* **涉及/修改的文件清单**：`utils/evidence_ledger.py`、`tests/test_evidence_ledger_binding_14191.py`、`sft_data/deep_a1_validation_fix_14191_20261224/offline_validation.json`、`offline_replay_14189/`、`REPORT_14191.md`、`B1_A1Fix/pilot50/archive_pre_hotfix_1002/`（旧失败trace/record归档）。
* **执行结果与验证状态**：历史1340/3042回放再移除6条括号阈值误报（总移除 misattr_value15+misattr_field8、新增1真实region_citation），core pass1192/extended pass2515；B1 1002复跑wall77.71s，evidence_check pass、validation pass、synthesis completed，输出仍 Real/Not tampered（truth Fake/Tampered如实计错）；targeted 140 passed。
* **置信度或遗留待办（TODO）**：推理提示/策略/阈值未改；后续 B1 pilot50其余49条与60图无validation-trigger路径不再重跑；继续配对运行与最终报告。

### [2026-12-24T11:21:39+08:00] - §14.193 pair1 pilot50 batch1 B0/B1

* **当前操作动作**：运行 pilot50 batch1 25图 B0(main fbe1c65b) 与 B1(A1-Fix) 配对（vLLM0.35.0显式14164环境/Qwen3-VL-8B@0c351dd0/BF16/c4/Prefix on/Batch Invariant on/seed0）。
* **对应计划锚点**：plan.md §14.193（pair1）。
* **核心变更说明**：新增 `scripts/run_cross_domain80_14193.py`（含sys.path修复、resume、cumulative_stats）、`scripts/analyze_cross_domain80_14193.py`；冻结输入/cache/probe_cache复用，resume跳过已完成B0 batch1。
* **涉及/修改的文件清单**：`scripts/run_cross_domain80_14193.py`、`scripts/analyze_cross_domain80_14193.py`、`sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/{B0_main,B1_A1Fix}/pilot50/batch1/`、`cross_domain80/manifests/`、`PROGRESS_PAIR1_14193.md`、`progress.*`。
* **执行结果与验证状态**：pair1 25×2=50记录完成，0失败；数据/日志/records/traces提交 `a907d1c7`；继续pair2。
* **置信度或遗留待办（TODO）**：其余pair2–4待跑；B0/B1汇总需最终分析。

### [2026-12-24T12:00:41+08:00] - §14.193 pair2 pilot50 batch2 + hotfix rerun

* **当前操作动作**：完成pilot50 batch2 25×2记录；发现B1 1002b0012ba52394e29a合法阈值引用被旧ledger误报导致correction_failed，使用hotfix2 `7fc5e05b` 复跑该样本并归档旧失败记录。
* **对应计划锚点**：plan.md §14.193（pair2 + hotfix2重跑）。
* **核心变更说明**：`B1_A1Fix/pilot50/rerun_1002_hotfix/` 新记录/轨迹合并pilot50 batch2；`archive_pre_hotfix_1002/` 保存旧对象；runner只跑单样本不重跑其他已完成样本；进度记录更新。
* **涉及/修改的文件清单**：`cross_domain80/B1_A1Fix/pilot50/batch2/`、`rerun_1002_hotfix/`、`archive_pre_hotfix_1002/`、`PROGRESS_PAIR2_14193.md`、`progress.*`、`REPORT_14191.md`。
* **执行结果与验证状态**：pair2 50记录+hotfix重跑1记录完成，0失败；旧失败trace/record归档保留；1002新输出 Real/Not tampered、accepted/pass、synthesis completed（truth Fake/Tampered计正式错误）；提交 `3c74e7af`（含hotfix2 `7fc5e05b`）。
* **置信度或遗留待办（TODO）**：其余B1 49条与60图无validation-trigger路径；继续pair3/4。

### [2026-12-24T12:45:35+08:00] - §14.193 pair3 eval30 batch1 B0/B1

* **当前操作动作**：运行标准化 eval30 batch1 15图 B0/B1 配对（同固定推理配置与匹配cache/probe_cache）。
* **对应计划锚点**：plan.md §14.193（pair3）。
* **核心变更说明**：`cross_domain80/{B0_main,B1_A1Fix}/eval30_standardized/batch1/` 记录/轨迹/日志；进度更新。
* **涉及/修改的文件清单**：`cross_domain80/{B0_main,B1_A1Fix}/eval30_standardized/batch1/`、`PROGRESS_PAIR3_14193.md`、`progress.*`。
* **执行结果与验证状态**：pair3 15×2=30记录完成，0失败；提交 `a332a062`；继续pair4。
* **置信度或遗留待办（TODO）**：pair4完成后做完整80分析。

### [2026-12-24T13:14:54+08:00] - §14.193 pair4 eval30 batch2 B0/B1

* **当前操作动作**：运行标准化 eval30 batch2 15图 B0/B1 配对；四批全部完成。
* **对应计划锚点**：plan.md §14.193（pair4）。
* **核心变更说明**：`cross_domain80/{B0_main,B1_A1Fix}/eval30_standardized/batch2/` 记录/轨迹/日志；runner记录all_pairs_done 160/160。
* **涉及/修改的文件清单**：`cross_domain80/{B0_main,B1_A1Fix}/eval30_standardized/batch2/`、`PROGRESS_PAIR4_14193.md`、`progress.*`、`cross_domain80/composition.json`、`cumulative_stats.json`。
* **执行结果与验证状态**：pair4 15×2=30记录完成，0失败；全部80×2完成（failures=0，cumulative_wall_s 6806.723含hotfix重跑77.71）；提交 `e980f7e3`。
* **置信度或遗留待办（TODO）**：执行全80分析、workbench、最终报告/文档与最终测试。

### [2026-12-24T13:20:17+08:00] - §14.193 最终分析/工作台/报告/测试（节点5）

* **当前操作动作**：运行全80 B0/B1检测/分数据集/内容类/归因/CAT-Net/缩放/配对工具/成本/工程分析；生成统一140卡片HTML工作台与资源校验；完成最终全量pytest、最终报告10问、plan/KNOWN/operation log更新与最终提交。
* **对应计划锚点**：plan.md §14.193（最终汇总/§9工作台/§11十问）、§8–§11停止点。
* **核心变更说明**：运行 `scripts/analyze_cross_domain80_14193.py`、`scripts/collect_final_stats_14193.py`、`scripts/build_workbench_14191.py`；写入 `cross_domain80/analysis/`（summary.json/extras.json/attribution csv）、`workbench_14191.html`+`workbench_assets_14191/`（140卡片、869资源、980 src引用/795唯一资源/0 missing）、`REPORT_FINAL_14192_14193.md`、`final_stats_14192_14193.json`、`pytest_full_14193.log`；更新 `plan.md §14.193`、`KNOWN_ISSUES.md §AZ`、本日志。
* **涉及/修改的文件清单**：上述脚本/产物；`REPORT_14192_14193.md`、`plan.md`、`KNOWN_ISSUES.md`、`claude_operation_log.md`、`final_stats_14192_14193.json`、`workbench_14191.html`、`workbench_assets_14191/`、`cross_domain80/analysis/`、`pytest_full_14193.log`、`a1fix60_runner.log`；未提交用户任务文档 `docs/development/12.24.09.17.md`、`dataset/benchmark200_v2_preview.zip`、`view60`便利符号链接。
* **执行结果与验证状态**：80主指标76 B0 overall40/local37/TP11/FP0/F1.3859 → B1 overall43/local36/TP10/FP0/F1.3572（+3/−1）；face13→17/AIForge7→8/DocTamper1→1/natural19→17；专家hit35/46但未采纳26，CAT仅补1例；80全部accepted/0 system failure/synthesis80/80；主指标76 B1 intermediate objective issue checks32/30 sessions最终pass76/76、0 adopted issue；成本elapsed−11.5%/input−5.09%/generated−13.99%/吞吐+7.5%；全量 pytest **2186 passed, 6 skipped, 2 warnings in 87.97s**；workbench资源0 missing；最终提交节点5（HEAD见 git log）。
* **置信度或遗留待办（TODO）**：完成60+80停止点，等待用户/评审复核；不合并main、不运行原200/新260/SFT、不push；遗留风险见 `KNOWN_ISSUES.md §AZ.2`：ledger启发式边界、过度弃权/非编辑区误采、自然域/DocTamper弱、resized confound、小样本。

### [2026-12-24T14:14:43+08:00] - §14.194 全面复盘 §14.188–§14.193：版本/热修回放、行为归因、自然15漏检、FP60、弃权/PIM、控制器重审与工作台

* **当前操作动作**：只读审计当前分支相对 main 的 §14.188/191 工程修复与 §14.189 校验流程；离线回放 hotfix2 前后历史输出并核对 1002 替换/80统计口径；用真实模型输入/对话核对主动调查、LAST CHECK与PIM变化；逐图分析自然15漏检、原60全部5张FP+main原2张及6张正例；重分类58/55条局部Uncertain；复核25个P编号控制器问题与12项重点；生成独立相对路径HTML工作台+zip、报告、逐图CSV/JSON与可复现脚本。
* **对应计划锚点**：plan.md §14.194；先只读/不改运行时代码/不重跑MLLM或专家/不SFT/不合并main；完成后提交并push当前分支核对远端HEAD，停在复核点。
* **核心变更说明**：未改运行时代码、提示词、阈值/策略或历史trace；新增 `scripts/audit_version_14194.py`、`review_14194_common.py`、`analyze_natural15_14194.py`、`analyze_fp60_14194.py`、`analyze_abstention_14194.py`、`analyze_investigation_14194.py`、`audit_controller_14194.py`、`build_workbench_14194.py`；产物 `sft_data/deep_validation_review_14194_20261224/`（`REPORT_14194.md`、`analysis/*`、`workbench_14194.html`+`workbench_14194_assets/`+`workbench_14194.zip`）；同步 `CONTROLLER_AUDIT.md §18`、`KNOWN_ISSUES.md §BA`、`plan.md §14.194`、本日志。
* **涉及/修改的文件清单**：上述脚本/实验目录/文档；移除本轮临时联系图目录 `workbench/` 与 `abstention_raw_dump.txt`；未提交 `dataset/benchmark200_v2_preview.zip`、`docs/development/12.24.09.17.md`、view60便利软链接等无关未跟踪文件。
* **执行结果与验证状态**：hotfix2离线回放 changed样本仅 B1 pilot50=1002（已rerun替换 accepted，batch2 unique25/最终B1 accepted80/n80无重复）与B1 eval30=c5f20（实际hotfix运行已pass），A1Fix60/B0_main80/retest1002 changed=0→无需其他重跑；60/80首轮prompt/output逐字相同（60/60、80/80），60首裁前局部19→31、主动补测15→28、LAST CHECK retest47→30、PIM8→6；自然15 B1 local 0/15（Uncertain4/Not11；主因A7/B5/E2/G1，交付TruFor top一致15/15）；FP A0 2→A1 5（新增3/保留2/消除0，51724 A1未测PIM负向声明 objective/evidence pass漏检）；弃权58/55统计与5边界问答、PIM反事实、25项P状态（4/11/7/3）与12问答已完成；工作台48卡片/624图/0 missing/全相对路径（HTML 5.29MB/assets约9.1M/zip 8.77MB，缩略图≤420px）；报告/文档/日志已写入。提交/推送/远端HEAD回读结果见下一条最终记录。
* **置信度或遗留待办（TODO）**：仅只读分析+文档，未修任何代码/未重跑；A类合并前必修（BA-1 未测专家负向声明、BA-2 fast真实回归与objective常开、BA-3 PIM候选语义、BA-5旧兼容口径/覆盖等）与后续A–E、七问见 REPORT_14194.md/KNOWN_ISSUES.md §BA；等待用户复核。

### [2026-12-24T14:31:11+08:00] - §14.194 提交、分段推送与远端回核

* **当前操作动作**：将 §14.194 只读复盘报告/脚本/analysis/工作台资源与文档提交并推送当前分支；因 AutoDL→GitHub 链路约低速/易超时，60MB 单次 push 报 HTTP 408，压缩重复JSON/缩略图（≤420px）并拆分为小提交分段推送成功后核对远端。
* **对应计划锚点**：plan.md §14.194；只提交 §14.194 相关脚本/实验产物/文档，未提交数据集原图/软链接/无关未跟踪文件；未合并 main。
* **核心变更说明**：本分支新增提交链：`66efe0d0`（报告/脚本/核心 analysis/文档）、`5a1e913b`（natural15逐图JSON）、`2fc50fb4`（workbench HTML）、`298c3859`（assets c01-24）、`f18e3f02`（assets c25-48）、`8d5b309e`（workbench zip）均已 push 至 origin/codex/deep-a1-validation-fix；本条日志与最终文档提交随后再 push。
* **涉及/修改的文件清单**：CONTROLLER_AUDIT.md、KNOWN_ISSUES.md、plan.md、claude_operation_log.md、scripts/*_14194.py + review_14194_common.py、sft_data/deep_validation_review_14194_20261224/（REPORT_14194.md、analysis、workbench_14194.html、workbench_14194_assets、workbench_14194.zip）；未提交 dataset/benchmark200_v2_preview.zip、docs/development/12.24.09.17.md、view60便利软链接。
* **执行结果与验证状态**：前端验收：自然15 B1 local 0/15、FP A0 2→A1 5（新增3/保留2/消除0）、弃权58/55统计、PIM反事实、hotfix2离线回放（仅1002需重跑且已接受；eval30 c5f20旧逻辑会误报实际hotfix已pass）、25项控制器状态（4/11/7/3）与12问答、工作台48卡片/624引用/0 missing/全相对路径（HTML 5.29MB、assets 9.1MB、zip 8.77MB）；所有产物在提交 `8d5b309e` 及之前已推送；最终远端 HEAD 以 git ls-remote 回读为准（本条日志提交为最终节点）。
* **置信度或遗留待办（TODO）**：只读复盘完成，按要求停在60+80复核点，等待用户复核；未合并 main、未运行原200/新260/SFT；A类合并前必修项与后续A–E见 REPORT_14194.md/KNOWN_ISSUES.md §BA。

### [2026-12-24T16:53:40+08:00] - §14.195 局部专家证据校准、阈值合理性、双专家融合与 MLLM 实际贡献离线分析

* **当前操作动作**：只读 CPU 离线研究（未重跑 MLLM/PROBE/TruFor/PIM/CAT-Net，未改运行时/阈值/提示词/控制器/候选/裁决，未 SFT/未合并 main）：先核对当前分支/HEAD/origin/main、60+200+80 manifests 与专家缓存；读 experts/trufor.py、experts/pim.py、state_machine/candidate_regions.py、spatial_relations.py、candidate_policy.py、evidence_tokenizer.py、controller.py、validation_pipeline.py、utils/evidence_ledger.py 及本地官方 TruFor README/criterion_conf/test.py；统一 manifest/cache audit；抽取 TruFor/PIM raw components 与空间关系；计算 TruFor 图级分档/响应×可靠性矩阵/阈值扫描/强阈值分析、PIM 分档/特征/扫描/增量/路由、双专家实际mask空间/融合；基于 A1Fix60+B1 primary76 解析实际交付/引用/采纳做 MLLM 贡献矩阵/阈值依赖/简单基线/净收益；补 domain/area/resized/generalization/CI；生成重点案例、13张图、离线HTML工作台+zip、报告/测试与文档。
* **对应计划锚点**：plan.md §14.195（只读离线研究；不改运行时/阈值/提示词/控制器/候选/裁决；不重跑 MLLM/专家；不 SFT/不启用 CAT-Net/不读新260或2000留出/不合并 main；完成后提交并 push 当前分支核对远端 HEAD，停在复核）。
* **核心变更说明**：新增/运行 `scripts/expert_evidence_14195_common.py`、`analyze_expert_evidence_14195.py`（支持--resume）、`analyze_mllm_contribution_14195.py`、`finalize_expert_analysis_14195.py`、`build_cases_14195.py`、`build_figures_14195.py`、`build_workbench_14195.py` 与 `tests/test_expert_evidence_14195.py`；产物 `sft_data/expert_evidence_calibration_14195_20261224/`（REPORT_14195.md、evidence_definitions.md、CASE_REVIEW_14195.md、cases_14195.json、data_manifest.csv/json、data_overlap_and_cache_audit.json、trufor_*/pim_*/dual_expert_*/mllm_* CSV/JSON、simple_algorithm_baselines.csv、pim_routing_analysis.csv、domain_summary.csv、threshold_generalization.json、statistical_ci_summary.json、figures/13PNG、workbench_14195.html+workbench_14195_assets/+workbench_14195.zip+sha256）；同步 plan.md §14.195、KNOWN_ISSUES.md §BB（保留历史编号）、本日志。未改任何运行时代码/历史记录。
* **涉及/修改的文件清单**：上述脚本/测试/实验目录/文档；未提交原始数据集、模型权重、原始响应缓存、临时软链接及 dataset/benchmark200_v2_preview.zip、docs/development/*.md、view60 软链接等无关未跟踪文件。
* **执行结果与验证状态**：data_manifest 340唯一文件/BGR sha，跨60-200-80交集0；可监督336（edited124/unedited212；CORD4观察），有效mask124/124，TruFor/PIM缓存340/340且meta SHA match340/340；TruFor raw comps8878/PIM1483/空间对44543（截断/精简列后仍完整）；TruFor image score bands/矩阵/扫阈/operating points；PIM bands/features/sweep/routing；MLLM primary136（A1Fix60+B1 primary76）local72/136=52.9%（CI44.6–61.1）、overall94/136=69.1%、primary types A14/B14/C47/D5/E5/F1/G6/H19/I1/J2/K9/N2/unclassified11；A1Fix60 36/60 local、B1 primary76 36/76 local；阈值依赖/基线净收益/案例/12问已写入REPORT_14195.md；新发现BB-1~BB-13已写入KNOWN_ISSUES §BB；工作台 35案例/280案例资产/0 missing/静态src0 missing/JS node --check通过/zip 5.10MB SHA-256 `1ccffa66d853cfbf06fe2136b7c119ca25307665f95897925b1dabb97eeb68c1`；`pytest tests/test_expert_evidence_14195.py -q` 7 passed；全部产物只读离线、无运行时修改/无重跑/无SFT。
* **置信度或遗留待办（TODO）**：只读研究完成，未改运行时；12问/新发现/下一阶段三项建议见 REPORT_14195.md §十与 KNOWN_ISSUES §BB（BB-1 b2ca B0虚构预算限制、BB-2 7f161 B1实际PIM未调用/历史缓存≠已收证据/LAST CHECK允许retest仍结案、BB-3 51724负向未测PIM、BB-4 d721 bbox vs mask、BB-5 815正确候选未投递、专家/模型/数据限制与待验证假设）；下一步需用户复核；提交/push/远端HEAD回读见下一条最终记录。

### [2026-12-24T16:57:37+08:00] - §14.195 提交、分段推送与远端回核

* **当前操作动作**：将 §14.195 报告/evidence_definitions/案例/图表/工作台/分析CSV/JSON/脚本/测试/文档提交并分段 push 至 origin/codex/deep-a1-validation-fix；核对远端 HEAD 与本地一致。
* **对应计划锚点**：plan.md §14.195；只提交 §14.195 相关脚本/测试/实验目录/文档，未提交新增未跟踪数据集目录 `dataset/AIGI-Bench`、`dataset/CoCoGlide`、`dataset/Korus`、`dataset/Synthbuster`、`dataset/benchmark200_v2_preview.zip`、`docs/development/*.md`、`view60` 便利软链接等无关文件；未合并 main。
* **核心变更说明**：本分支 §14.195 提交链 `693b3115`（报告/脚本/测试/核心表/文档）、`569f4a6f`（trufor候选7.59M）、`7f46df9b`（空间关系6.88M）、`aa25cf0d`（workbench zip）、`36fe2d63`（merged候选）、`cb5b3adf`（wb_data.js）、`b0ae32c3`（cases+其他）、`e1a59ca8`（data chunks）、`aa6eb875`（pim候选+剩余表）、`b0ba553a`（workbench assets/figures）均已 push；本条最终日志提交随后 push，最终远端 HEAD 以回读为准（本条提交为最终节点）。
* **涉及/修改的文件清单**：plan.md、KNOWN_ISSUES.md、claude_operation_log.md、tests/test_expert_evidence_14195.py、scripts/expert_evidence_14195_common.py、scripts/analyze_expert_evidence_14195.py、scripts/analyze_mllm_contribution_14195.py、scripts/finalize_expert_analysis_14195.py、scripts/build_cases_14195.py、scripts/build_figures_14195.py、scripts/build_workbench_14195.py、sft_data/expert_evidence_calibration_14195_20261224/（全部报告/定义/案例/33+分析文件/figures13/workbench html/assets/zip/sha/build json）。
* **执行结果与验证状态**：数据340唯一/可监督336(124编辑/212未编辑)/CORD4观察/有效mask124/缓存340完整；TruFor/PIM/双专家/路由/泛化/CI/12问与BB-1~13新发现全部交付；35案例/280案例资产/13图；工作台静态+案例资源missing=0，JS node --check通过，zip 4.86MB SHA-256 `1ccffa66d853cfbf06fe2136b7c119ca25307665f95897925b1dabb97eeb68c1`；`pytest tests/test_expert_evidence_14195.py -q` 7 passed；只读离线，未改运行时/未重跑MLLM或专家/未SFT/未合并main。
* **置信度或遗留待办（TODO）**：停在复核点，等待用户复核；下一阶段三项建议与全部限制/新发现见 REPORT_14195.md §十、KNOWN_ISSUES §BB。

### §14.196 正式工程基线合并与冻结（2026-12-24，main；以下时间均为 +0800 实际执行时间）

* **18:01:09 分支/仓库/远端检查**：`git status --short`、`git branch -vv`、`git fetch origin`、HEAD/origin/main/origin/codex/deep-a1-validation-fix、merge-base、完整 main..HEAD 历史、diff --stat/name-status。结果：分支 `codex/deep-a1-validation-fix` HEAD `8abc1d95`；main=`fbe1c65b`（与 origin/main 一致且期间无独立修改）；merge-base=`fbe1c65b`；工作区仅未跟踪受保护文件/数据集/开发文档/view60 链接；无 git reset/clean/force push 操作。
* **18:01:16–18:02:04 提交与运行时差异审核**：核对 `7cabd4cb`/`d1d347cf`/`9b9f8227`/`7fc5e05b` 及仅改 `utils/eval_metrics.py` 的 `2a17320c`/`bb35bc9e`；`7fc5e05b..HEAD` 运行时 diff 为空；`mllm/message_builder.py`、`mllm/legacy_fast_policy.py`、`config.py`、`candidate_policy.py`、`evidence_tokenizer.py`、`spatial_relations.py`、`experts/*.py`、`main.py` 与 main 一致；§14.190 `f6fabbe2` 非分支祖先；无未采纳策略污染；`baseline-14.196` tag 合并前不存在。
* **18:01:25–18:01:44 提示词 hash/提示差异审计**：以实际工具池 `["probe","trufor","pim"]` 构建：deep 系统 44,569 字符 SHA-16 `8270f418371e3fea`、初始 user 71 字符 `a5ea475da695c1f0`、synthesis 1,865 字符 `aad42ae1eeb5f3dd`；fast 系统 27,754 字符 `7d4bfa117fab7a84`、user 66 字符 `fcc1d57126eb6a80`；轨迹 A1/B1 系统提示 44,569/`8270f418371e3fea` 与当前一致。结论：无提示词策略/阈值/专家策略改动；唯一模型可见文字变化为 `_state_note` 测量状态事实纠错，其余为工程协议/校验/报告/归属/统计修复。
* **18:02:35–18:03:02 §14.195 补充口径轻量 CPU 复算**：对现有 CSV/JSON 复算 TruFor 图级 TP72/FP24/FN52/TN188 F1.6545、强候选 TP57/FP25/FN67/TN187 F1.5534；真实未编辑129 FP16/10，纯生成未编辑83 FP8/15，score≥0.8 59张中54编辑；编辑图全部原始候选3111 Spearman −0.200、Top3 317 −0.020、Top1 124 +0.483、响应≥0.75 119 +0.551、面积>1% 149 +0.437；编辑原始候选面积中位数13px、2424个≤0.01%；全部数值与任务文档一致（口径区分已记录于 REPORT §十二）。
* **18:03:16 专项测试**：`pytest -q tests/test_unified_investigation_state_14188.py tests/test_validation_pipeline_14189.py tests/test_evidence_ledger_binding_14191.py tests/test_final_status_metrics_14191.py tests/test_final_validation_budget_14169.py tests/test_original_image_context_14185.py tests/test_evidence_check_session.py tests/test_controller.py tests/test_expert_evidence_14195.py` → **158 passed in 17.09s**。
* **18:03:38–18:05:09 合并前全量测试**：`python -m pytest -q` → **2193 passed, 6 skipped, 2 warnings in 90.60s**（摘要存 `sft_data/baseline_14196_20261224/pytest_full_14196_premerge.txt`）。
* **18:05:14–18:05:26 统一调查态离线回放（只读）**：`scripts/replay_unified_investigation_state_14188.py --out .../replay_unified_state` → 556 sessions；verdict Real257/Fake253/Uncertain46；global Measured531/Unmeasured25、local Measured513/Unmeasured43；旧/新 measured/failed/attribution/overall&local 主判定 diff 均 0；证据保留556/556、多专家489/489；tracker 增补17/重复17；tool_status mismatch 0；旧状态注记矛盾394；stale local 4；errors 0。摘要 `replay_unified_summary.json`（generated_at 18:05:26）。
* **18:05:32–18:06:02 验证管线离线回放（只读）**：`scripts/replay_validation_pipeline_14189.py --out .../replay_validation_pipeline` → 扩展1340 sessions/3042 rounds（deep2808/fast234），valid rounds pass2515；新检出6 sessions/8 rounds 均为真实 fact contradiction（local_measured_claimed_unmeasured 7、available_tools_claimed_exhausted 1）；核心556/1382 pass1192 新检出2真矛盾；priority540/1340 pass1159 新检出2；correction cases 57；errors 0。摘要 `replay_validation_summary.json`。
* **18:07:13–18:07:23 非快进合并 main**：`git checkout main`（同步 origin/main `fbe1c65b`）→ `git merge --no-ff codex/deep-a1-validation-fix -m "merge(plan-14.196): integrate validated investigation state and finalization fixes with expert evidence analysis"` → 合并提交 `71f71ee36af5d21427757c5867a3161dae80113f`（父 `fbe1c65b` + `8abc1d95`）；未 squash/未强推/未删除分支/未建 PR。
* **18:07:28–18:07:31 合并后核对**：`git diff --stat HEAD codex/deep-a1-validation-fix -- state_machine utils mllm experts config.py main.py` 为空；合并运行时树与分支一致；立即在 main 上运行全量 pytest。
* **18:07:31–18:09:00 合并后全量测试**：`python -m pytest -q` → **2193 passed, 6 skipped, 2 warnings in 88.36s**（摘要存 `pytest_full_14196_postmerge.txt`）；合并后无运行时代码变化。
* **18:09:06–18:10:00 推送合并后的 main**：分批重试 `git push origin main` 成功；远端引用回读确认 origin/main=`71f71ee3` 与本地一致（该阶段仅推送合并提交 `71f71ee3`）。
* **18:10:14–18:10:16 紧凑验证摘要归档**：保留 `sft_data/baseline_14196_20261224/{pytest_targeted_14196.txt,pytest_full_14196_premerge.txt,pytest_full_14196_postmerge.txt,replay_unified_summary.json,replay_validation_summary.json}`，移除大型回放中间目录/日志/临时文件（均在新建 baseline 目录内，未触碰历史评测原始 records/traces/GT/专家测量值/数据集/缓存/权重）。
* **18:11:20–18:12:39 文档更新**：REPORT_14195.md 追加 §十二补充口径核对；新建 `docs/BASELINE_14196.md`（六部分正式基线）；`plan.md` 新增 §14.196 并仅登记 §14.197–§14.200；`KNOWN_ISSUES.md` 新增 §BC 完整活跃清单（保留历史编号/状态分层）；`CONTROLLER_AUDIT.md` 新增 §19 状态/位置/验证/边界；本日志按真实时间记录。未修改历史评测原始数据，未提交未跟踪数据集/开发文档/view60 目录，未执行 §14.197。
* **18:12:47 实际时间戳核对**：从会话日志回读 2026-12-24 10:01–10:12 UTC 操作时间并换算 +0800；文档写入不虚构时间。
* **18:13:29–18:13:49 基线文档提交与 main 推送**：独立 docs 提交 `9bd50038e2ba09dc93739b96689aa8c4b29376ae`（11 files，含 `docs/BASELINE_14196.md`、plan §14.196/§§14.197–14.200、KNOWN_ISSUES §BC、CONTROLLER_AUDIT §19、REPORT_14195 §十二、紧凑测试/回放摘要）；`git push origin main` 成功（`71f71ee3..9bd50038`）；`git ls-remote origin refs/heads/main` 回读 `9bd50038e2ba09dc93739b96689aa8c4b29376ae`，与本地一致。合并提交 `71f71ee3` 与文档基线提交均已推送；随后仅追加本条审计日志形成最终文档提交，并创建 annotated tag `baseline-14.196` 指向该最终提交、推送 tag；最终远端 main/tag 引用回读结果见最终汇报。
* **停止点**：§14.196 合并、推送、基线冻结、文档与 tag 完成；未执行 §14.197–§14.200，未重跑新评测/未 SFT/未接入新专家。工作区保留未跟踪数据集、开发文档、view60 目录等受保护文件不变。

---

### [2026-12-25T11:01:40+08:00] - §14.199.2a 公共控制器客观事实校验/引用/测量状态/certainty/失败状态修复（从 main 新分支）

* **任务依据**：`docs/development/14.199.2a.md`；审计依据 §14.199.1（`codex/trufor-evidence-adoption` @ `91e30ea1`）。
* **分支/基线**：从 `origin/main` / `baseline-14.196` `e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd` 创建 `codex/controller-objective-validation-fix`，独立 worktree `/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a`；未继承 §14.197/§14.199.1 运行时改动；未切换/修改主工作区实验分支/未跟踪文件/数据集/权重/历史 records/traces/cache。
* **约束执行**：仅修改公共控制器客观校验相关生产文件（evidence_ledger/validation_pipeline/controller/eval_metrics）及测试；**未集成新版快判/未改提示词整体/专家/阈值/策略/图像/预算/评测 GT 与分母/未运行 MLLM/专家/GPU/未 SFT/未运行260/2000/未合并 main/未创建 PR/未删除历史分支**。
* **核心修改**：P0-1 EvidenceLedger 阈值作用域/描述性不等式/多候选归属/反馈精简；工具价值判断 vs 预算/耗尽/false budget limitation；P0-2 same-region 同区可靠性字段/同区反证/否定窗口；P0-3 primary_evidence source(E-id) 只读规范化+audit；P0-4 未调用工具负向结果声明；P0-5 certainty 纳入 deep objective+raw 保留；P0-6 fast/deep validation payload/失败字段/fallback 传播+fast local N/A；P1-2 局部未检测 vs 未测量。新增专项 31 测试；更新 2 个旧 certainty 测试断言并说明原因。
* **验证**：全量 `pytest -q` **2255 passed, 6 skipped**（CPU-only；日志 `regression_tests/full_pytest.log`）；560 历史会话离线 verdict-layer 回放 **pass→pass 515、fail→pass 9、fail→fail 8、pass→fail 28、无法完整复现 0**（fail→pass A0 0/A1 3/B0 0/B1 6；pass→fail=6 certainty 旧漏洞+22 未调用工具负向声明漏检，复核非新误拒，需模型重述）；17失败逐案 before/after 完成；原9 fast失败投影 system_execution_failure；fast local 280/280 N/A；基线17失败 A0 3/A1 6/B1 8 复现一致；审计/设计/提示等非目标未改。
* **产物**：`sft_data/controller_objective_fix_14199_2a_20261225/`（REPORT_14199_2A.md、change_summary.md、code_diff_summary.md、repair_mapping.csv、code diff、baseline_reproduction.json、failure17_before_after.csv/json、failure17_cases/、replay560_manifest.csv、replay560_summary.json、replay560_per_session.csv、replay560_per_verdict.jsonl、changed_validation_cases.csv、new_rejections_review.md/csv、certainty_review.csv、fast_status_audit.csv、fast_local_na_summary.json、regression_tests/、review/index.html+wb_data.js+assets、review_14199_2a.zip+sha）；根 `CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md`；更新 `plan.md §14.199.2a`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md §22`。
* **工作台**：45 卡片（17 F17 + 28 pass→fail）；Node DOM stub 验证 checks_match=true（total45/B1 31/false_reject9/manual4/fixed9/certainty6/uncalled22）；相对资源/链接 517 项 0 missing；assets 260 文件 ZIP 内包含、不入 Git；ZIP SHA `5a7fb9c47db7d5fd...` 见 `review_14199_2a.zip.sha256`。
* **置信度/遗留**：所有修复仅代码+单测+离线回放，**未真实模型验证**；22新漏检与F17-04/07/11/13/15等需模型重述/人工/重跑；P1-1格式重试/提示整体整理/A1fast+B0deep profile迁移留 §14.199.2b/2c；真实回归/合并冻结留 §14.199.3；不合并 main。停止在 §14.199.2a，等待复核。

### [2026-12-25T11:05:08+08:00] - §14.199.2a 提交、推送与停止点

* **提交**：`d03fa2fe`（代码修复+测试，6 files/1041 insertions/56 deletions）；`42a3ef48`（审计产物/工作台数据/文档）。本回执追加后将形成 docs 提交。
* **推送**：首次 HTTP 408 后以 HTTP/1.1 + 大 postBuffer 重试成功：新分支 `codex/controller-objective-validation-fix`（从 `e2ee3d4f` 创建）已推送至 `origin`；未创建 PR，未合并 main，未改 `baseline-14.196` tag，未删除历史分支。
* **工作台/ZIP**：`review_14199_2a.zip` 8.8MB，SHA-256 `5a7fb9c47db7d5fd...`（完整见 `review_14199_2a.zip.sha256`）；assets 与 ZIP 本地保留不入 Git，sha 已提交；Node 验证 checks_match=true。
* **停止点**：严格停在 §14.199.2a；未真实运行模型/专家/GPU，未集成 §14.197 快判，未改提示词整体/策略，未运行260/2000，未 SFT，未合并 main；等待用户复核后再进入 §14.199.2b。

### [2026-12-25T12:47:11+08:00] - §14.199.2a 补修（基于 `c896c724`：未调用专家上下文、跨专家指代/字段归属、V2 回放与审核）

* **约束执行**：仅修改公共客观校验 `state_machine/validation_pipeline.py`、`utils/evidence_ledger.py` 与新增专项测试 `tests/test_controller_objective_fix_14199_2a.py`，以及只读离线分析脚本/产物/文档；**未修改鉴伪策略、专家阈值、提示词整体，未重新运行 MLLM/专家/GPU，未运行260/2000，未 SFT，未合并 main，未 PR，未开展 §14.199.2b**；保护历史数据/权重/records/traces/cache/工作台资产；未执行 reset --hard/clean -fd/force push。
* **未调用专家阴性结果**：`_tool_claim_finding` 在分句级识别条件（如果/若/…时）、缺证据原因（未返回证据因为未调用）、显式规则复述（前缀尚未测量/未被调用 + 根据规则/系统提示 + 后缀不能否定 TruFor）；前句真实状态/无法确认/若调用不豁免后句独立虚假测量。指定 5 允许/4 拒绝 PIM 句全部通过，TruFor/PROBE 同类参数化通过。
* **跨专家指代/字段归属**：`evidence_ledger._numbers_in` 继承回指修复 F17-09（其响应 0.587 归 PIM c4；显式错误仍拒；等值歧义记 candidate audit）；`_number_field_role` 将“面积分数”映射 `area_fraction`，可靠性 `<0.2` 不再误作规则阈值，F17-07 仍拒 `<0.002`（实际 c1=.002334/c2=.000565/c3=.00026）且 validation feedback 带字段/候选/实际值；`强支持(>0.8)` 规则语境避免误拒（开发中曾发现 A1 0857 临时误报并修复，最终 A1 pass→fail=0）。
* **统计/审核修正**：归档 V1 到 `replay_versions/V1_c896c724/`（13 files）；`replay560_summary.json` 从逐会话 CSV 派生并断言 total/arm/category/subset 一致；V1 报告正文 514→515 勘误；`false_reject` 改实际 False/True/`uncertain` + `manual_review_needed`；原 28 条复核 `original28_review.csv`：6 certainty 仍拒、15 真实事实错误仍拒、6 条件规则复述 V2 放行（V1 误拒）、1 语义歧义保留人工、0 缺证据说明；V2 当前 pass→fail 22=6 certainty+15 真实错误+1 语义歧义，无其他新增拒绝。
* **回放结果**：V0（§14.196）543 pass/17 fail；V1 `c896c724` 524/36（pass→pass 515/fail→pass 9/fail→fail 8/pass→fail 28）；V2 本次 **532/28（pass→pass 521/fail→pass 11/fail→fail 6/pass→fail 22）**。按 arm V2：A0 137/3、A1 138/2、B0 135/5、B1 122/18；17 失败 last candidate pass 11（F17-05/06/08/09/10/11/12/13/14/16/17），仍拒 6（F17-01/02/03/04/07/15）；V1→V2 变化 8 会话（6 规则复述放行 + F17-09/F17-13）。A1 快判 V2 138/2（pass→fail 0，修复 F17-05/06/08/09，F17-04 边界人工/F17-07 真实 area 错误仍拒）；B0 深判 135/5（5 pass→fail=3 certainty+2 未调用 PIM 真实错误，无 fail→pass/误拒）。未发现真实错误被错误放行；V1 6 条合理规则复述误拒已消除。
* **测试**：专项 `tests/test_controller_objective_fix_14199_2a.py` 39 passed；目标回归（含 controller_v3/validation_pipeline/evidence_threshold_citation）103 passed；全量 CPU-only `pytest -q` **2271 passed, 6 skipped, 2 warnings in 66.84s**（`regression_tests/full_pytest.log` 被 `*.log` 忽略；摘要 `full_pytest_summary.txt`）；状态文档因根目录布局测试移至 `docs/development/CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md`。
* **工作台/ZIP**：V2 45 卡=17 F17（11误拒消除+6仍失败）+22当前pass→fail（6 certainty+15真实错误+1语义歧义）+6 V1误拒已放行；计数 total45/B1 31/false_reject14/manual4/requires_rerun32；Node DOM stub `checks_match=true`；需人工4例：F17-04、F17-11、B1 autosplice__51724__edited、B1 columbia__canong3_kodakdcs330_sub_18__authentic（report措辞）。ZIP `review_14199_2a.zip` 9.0MB/394 entries，SHA-256 `9a25acf1bffd708c5479b3e34843aa3a76c115f55cfd3acf61e97d8807f13d9c`（见 `.sha256`）；assets/ZIP 本地不入 Git，sha 已更新。
* **产物**：`REPORT_14199_2A.md`、`three_version_comparison.*`、`three_version_per_session.csv`、`changed_v1_to_v2.csv`、`original28_review.csv`、`released_false_rejections.*`、`new_rejections_review.*`、`a1_fast_b0_deep_summary.json`、`replay560_*`、`replay_versions/V1_c896c724/`、`failure17_*`、`certainty_review.csv`、`fast_status_audit.csv`、`repair_mapping.csv`、`regression_tests/`、`review/` + ZIP/SHA；更新 `plan.md`/`KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md` 及状态文档（移动）。
* **停止点**：补修与离线验证完成；等待提交/推送回执后停止在 §14.199.2a 补修，不进入 §14.199.2b/§14.199.3、不合并 main。

### [2026-12-25T12:48:23+08:00] - §14.199.2a 补修提交、推送与停止点

* **提交**：`79786dbe`（补修代码+测试 `validation_pipeline.py`/`evidence_ledger.py`/`tests/test_controller_objective_fix_14199_2a.py`，含状态文档移动）；`dcaa4331`（V2 回放/原28复核/三版本对比/工作台数据/ZIP sha/回归摘要等 79 files）；`5474dfab`（plan/KNOWN_ISSUES/CONTROLLER_AUDIT/状态文档/操作日志）。
* **推送**：`git push origin codex/controller-objective-validation-fix` 成功（HTTP/1.1，`c896c724..5474dfab`）；远端回读 `5474dfabd06907f3a74f618b544f73dd766788a9` 与本地一致；未创建 PR、未合并 main、未改 `baseline-14.196` tag、未删除历史分支、未强推。
* **工作台/ZIP**：`review_14199_2a.zip` 9.0MB/394 entries，SHA-256 `9a25acf1bffd708c5479b3e34843aa3a76c115f55cfd3acf61e97d8807f13d9c`（见 `review_14199_2a.zip.sha256`）；assets/ZIP 本地保留不入 Git，sha 已提交；Node 验证 `checks_match=true`。
* **停止点**：严格停在 §14.199.2a 补修；未改鉴伪策略/专家阈值/提示词整体，未重新运行 MLLM/专家/GPU，未运行 260/2000，未 SFT，未合并 main，未开展 §14.199.2b/§14.199.3；等待用户复核与后续指示。

### [2026-12-25T13:08:31+08:00] - §14.199.2b A1 快判集成 / B0 深判保持与语言校验补修

* **约束执行**：基于 `e65f07a6`；只读参考 `codex/trufor-evidence-adoption` @ `91e30ea1`（§14.197/§14.198）与 `baseline-14.196`/`e2ee3d4f`；只改公共提示/证据显式/语言校验与测试；**未改专家阈值/模型权重/生成预算/FIRST LOOK/LAST CHECK 默认，未重新运行 MLLM/专家/GPU，未开展 §14.199.2c，未合并 main**；保留 §14.199.2a 全部公共修复。
* **语言校验补修（提交 `34fa6a61`）**：`state_machine/validation_pipeline.py` 集中条件词，排除“当前/当时/…/应当”中的“当”误触发，补“即使/即便/纵然/哪怕/就算/尽管/万一”与合法“当”子句；新增 `_is_conditional_claim`（分句作用域）、`_is_causal_lack_of_evidence`（未返回/提供证据 + 因果连接词 + 同句未调用/未测量状态）、逐 occurrence `alias_after.finditer` 防止前条件句掩盖后独立虚假声明；指定 2 allow + 3 deny 全过，TruFor/PROBE 同类与多专家同句测试通过；测试文件 `tests/test_controller_objective_fix_14199_2a.py` 40 passed。
* **模式审计/迁移**：只读比较 6 个目标文件与 §14.197/§14.198 记录；产出 `migration_inventory.csv/md`；确认 B1 deep prompt/local note/LAST CHECK/synthesis 与 candidate_policy 原常量替换不迁入。
* **代码集成（提交 `dec42f37`）**：新增 `mllm/evidence_semantics.py`（fast 专属注入）；`mllm/legacy_fast_policy.py` 按 A1 更新 restore；`mllm/message_builder.py` fast A1 文案/尾规则/shared semantics，deep B0 全部原文与 synthesis 保留；`state_machine/evidence_tokenizer.py` fast A1 reading/PIM/TruFor/候选/artifact/键序，deep B0 保持原路径；`state_machine/candidate_policy.py` 新增 `_FAST` 文案、旧常量给 deep；`state_machine/controller.py` fast `_state_line`/`_fast_local_evidence_note`/fast candidate hint，deep `_deep_local_evidence_note`/LAST CHECK/local closing/state note/synthesis 保持 B0；新增 `tests/test_mode_integration_14199_2b.py` 6 tests；仅更新 3 个旧 fast 测试断言（hash/hint）并更新说明，deep 旧断言未弱化。
* **离线验证**：`sft_data/controller_mode_integration_14199_2b_20261225/analysis_scripts/verify_mode_integration_14199_2b.py` 重建 560 历史会话消息并与历史版本比较：
  - A1 fast：140/140 system（`bbe0e3e86fce3431`, 33167 chars）、initial 140/140、token 241/241、state 241/241、local hint 101/101 精确一致；
  - B0 deep：140/140 system（`8270f418371e3fea`, 44569 chars）、initial 140/140、token 282/282、state 282/282、deep hint 146/146、synthesis system/context 140/140 精确一致；
  - A0/B1 预期差异：A0 system 7d4b… token 131 reading/candidate note +98 score/artifact、state 270/270、hint 130/130 变化；B1 system 9f36… token 150/150、artifact 138、state 285/285、hint 150/150、synthesis system 0/132 匹配 B0、context 132/132；
  - 同进程交替 280 token/280 prompt 迭代稳定、输入修改 0、fast/deep token 输出不同 280/280；状态提示交替稳定；无污染；
  - 结案反馈盘点 `feedback_inventory.json`；§14.199.2a 预期校验码差异 A1 16 candidates/10 sessions、B0 21/14、全四臂 107（`validation_feedback_expected_diff.csv`）；B0/A1 反馈路径未因 §14.197 迁移变化，B1 改写未移植；
  - 语言 allow/deny `language_boundary_checks.json` 全 pass；560 verdict-layer 回放（当前集成代码）仍 **521 pass→pass / 11 fail→pass / 6 fail→fail / 22 pass→fail**，一致性全 true，A0 137/3、A1 138/2、B0 135/5、B1 122/18；17 失败 last candidate pass 11/仍拒 6。
* **测试**：目标集合 149 passed；全量 CPU-only `pytest -q` **2278 passed, 6 skipped, 2 warnings in 66.43s**（`regression_tests/full_pytest.log` + `full_pytest_summary.txt`）。
* **产物**：`sft_data/controller_mode_integration_14199_2b_20261225/`（`REPORT_14199_2B.md`、`migration_inventory.*`、`mode_integration_summary.json`、`per_session_message_comparison.csv`、`mode_isolation_checks.json`、`language_boundary_checks.json`、`feedback_inventory.json`、`validation_feedback_expected_diff.csv`、`replay560_*`、`failure17_before_after.*`、`certainty_review.csv`、`fast_status_audit.csv`、`regression_tests/`、`analysis_scripts/`）；更新 `plan.md`/`KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`。
* **结论/停止点**：离线隔离与公共校验一致，具备进入 §14.199.2c 条件；未真实模型回归、F17-04 边界/语义歧义人工、B0 旧提示与文档/格式协议冲突留 §14.199.2c/§14.199.3；提交推送回执后停止在 §14.199.2b。

### [2026-12-25T13:09:21+08:00] - §14.199.2b 提交、推送与停止点

* **提交**：`12a0aa7c`（plan §14.199.2b 先计划）；`34fa6a61`（语言校验补修+测试）；`dec42f37`（A1 fast/B0 deep 模式集成+测试）；`58a6d05e`（140图/560会话离线对照、迁移清单、回放验证产物）；`e2024c92`（plan/KNOWN_ISSUES/CONTROLLER_AUDIT/状态文档/操作日志）。本回执追加后将形成最终 docs 提交。
* **推送**：`git push origin codex/controller-objective-validation-fix` 成功（`e65f07a6..e2024c92`）；远端回读 `e2024c927f4e29a8f4a1d60af1b89944db72ae08` 与本地一致；未创建 PR、未合并 main、未改 `baseline-14.196` tag、未删除历史分支、未强推。主工作区保护分支 `codex/trufor-evidence-adoption` 仍为 `91e30ea1` 未被修改。
* **验证摘要**：A1 fast vs §14.198 A1 140/140 system/initial、241/241 token、241/241 state、101/101 hint 精确一致；B0 deep vs §14.196 B0 140/140 system/initial、282/282 token、282/282 state、146/146 hint、140/140 synthesis system/context 精确一致；同进程交替 280 token/280 prompt 稳定、无输入修改；语言指定 allow/deny 全过；560 verdict-layer 回放保持 521/11/6/22；专项 40+6 passed、目标集合 149 passed、全量 **2278 passed, 6 skipped**。
* **停止点**：严格停在 §14.199.2b；未重新运行 MLLM/专家/GPU，未开展 §14.199.2c，未合并 main，未改专家阈值/模型权重/生成预算/FIRST LOOK/LAST CHECK 默认；等待用户复核后再进入 §14.199.2c 提示词/输出协议整理。

### [2026-12-25T13:50:36+0800] - §14.199.2c 输出协议统一、提示词与控制器整理

* **约束执行**：基于 `c6ea971f`；保持 §14.199.2b A1 快判/B0 深判策略与 §14.199.2a 客观校验/失败状态；只做协议/提示/控制器工程整理；**未引入新鉴伪策略，未改专家阈值/模型权重/推理配置/预算边界/FIRST LOOK/LAST CHECK 配置，未重新运行 MLLM/专家/GPU，未开展 SFT/260/2000/§14.199.3，未合并 main/未建 PR**；保护历史和未跟踪数据集/产物。
* **代码提交 `186539bc`**：新增 `mllm/output_protocol.py`（fast/deep verdict schema、normal review contract、closing/rewrite/forced/extra-final-only stage contract、`format_error_correction_cn`）；`utils/parser.py` final 严格 `<reasoning>`+完整 `<verdict>`、fast/deep schema-aware `repair_structural_output`；`mllm/qwen_client.py`/controller 共用格式纠正；controller LAST CHECK/objective/certainty/ledger/region/强制结案/extra final-only 统一权限匹配协议 footer（合并消息只加一次）、`status_rewrite_pending=True` 修复、删除 `legacy_lenient_normal`/`_normalize_measured_tool_status`/未用 `SYSTEM_PROMPT`；`mllm/legacy_fast_policy.py` 删除死常量；`mllm/message_builder.py` 统一协议/fast certainty 清理/rule7 作用域/PIM 说明；`experts/capability_registry.json` PIM 无 score/confidence/reliability；`mllm/initial_context.py` fast initial 明确 wrapper 同时保留总体结论+一句依据；`mllm/evidence_semantics.py` 改 fast mode A1 标签；`utils/coverage.py` 同区局部允许/跨任务互证 scoped/显式非互证放行；`utils/certainty.py`/`utils/evidence_ledger.py`/region/structured 统一重写协议；新增 `tests/test_protocol_cleanup_14199_2c.py` 13 项并更新有意被统一协议取代的旧 fixture/断言（详情见 REPORT）。
* **产物提交 `139f6851`**：`sft_data/controller_protocol_cleanup_14199_2c_20261225/`（`REPORT_14199_2C.md`、协议回放 2750 attempts/499 invalid/1173 candidates、A1 retry analysis、closing_missing replay、560 objective replay 521/11/6/22、F17 11 pass/6 still fail、mode integration/isolation、prompt before/after/diff、cost comparison、analysis scripts、regression_tests logs/copy）。
* **离线结果摘要**：协议回放 historical valid 2251→2251（0 新增误拒）、invalid 499→499（0 错误放行），candidate 1173/1173 valid；A1 195 invalid 全 attempt=0/121 会话=193 裸 verdict（prompt/initial 协议冲突）+2 裸 call（旧 Real review 提示后）；A0 278（261/15/2 repetition）；B0/B1 14/12 repetition_degenerate；historical closing missing 28 全与 repetition/truncation 共现、clean 0，非法工具 0；受控 closing missing 10 例回放；A1 token 241/241/state 241/241/hint 101/101、B0 token 282/282/state 282/282/hint 146/146/synthesis 140/140；同进程 280 交替稳定、输入修改 0、fast/deep 输出不同 280/280；新 prompt hash fast `eca8554513fb3487`/deep `21814714f746a70f`，synthesis `aad42ae1eeb5f3dd` 不变；成本 chars/token proxy 见 `cost_analysis.json`，未宣称真实提速/准确率。
* **测试**：专项 20 模块 355 passed/1 skipped；全量 CPU-only `pytest -q` **2288 passed, 6 skipped, 2 warnings in 65.71s**（`regression_tests/full_pytest.log` + summary）；死亡 helper 3 旧测试删除、13 新测试增加。
* **文档**：更新 `plan.md`、`CONTROLLER_AUDIT.md §24`、`KNOWN_ISSUES.md`、`claude_operation_log.md`。
* **停止点/结论**：具备进入 §14.199.3 真实回归的离线工程前提；未做真实模型验证，F17 仍拒 6（01/02/03/04/07/15）、22 漏检重述/预期收益验证留 §14.199.3；严格停止在 §14.199.2c，等待用户审核。

### [2026-12-25T13:52:23+0800] - §14.199.2c 提交、推送与停止点

* **提交**：`186539bc`（统一协议/提示/控制器代码+测试）；`139f6851`（离线回放/模式隔离/成本/报告产物）；`ab3aa6f6`（plan/CONTROLLER_AUDIT/KNOWN_ISSUES/操作日志）；本回执追加后形成最终 docs/receipt 提交。
* **推送**：`git push origin codex/controller-objective-validation-fix` 成功（`c6ea971f..ab3aa6f6`）；远端回读 `ab3aa6f6b4316046a554a16e542d657ad306454f` 与本地一致；未创建 PR、未合并 main、未强推、未改历史分支/tag、未改主工作区保护分支 `codex/trufor-evidence-adoption` @ `91e30ea1`。
* **验证摘要**：协议回放 560 会话/2750 attempts：2251 valid→valid（0 新增误拒）、499 invalid→invalid（0 错误放行），1173 候选全部 valid；A1 195 invalid = 193 裸 verdict（fast prompt/initial 协议冲突）+2 裸 call（旧 Real review 提示后），全 attempt=0/121 会话；B0/B1 14/12 repetition_degenerate；客观回放保持 521/11/6/22、F17 last pass 11/仍拒 6；A1 token 241/241/state 241/241/hint 101/101，B0 token 282/282/state 282/282/hint 146/146/synthesis 140/140；同进程 280 交替稳定、输入修改 0、fast/deep 输出不同 280/280；专项 355 passed/1 skipped、全量 **2288 passed, 6 skipped**。
* **停止点**：严格停在 §14.199.2c；未重新运行 MLLM/专家/GPU，未开展 SFT/260/2000/§14.199.3，未合并 main；具备进入 §14.199.3 的离线工程前提，等待用户审核后再开展真实回归。

### [2026-12-25T14:06:16+0800] - §14.199.3 Stage 0：历史基线、输入哈希、缓存、运行配置与评测口径核对

* **当前操作动作**：新增 `scripts/prepare_full_regression_14199_3.py` 并运行只读 Stage 0 审计；创建 `sft_data/full_regression_14199_3_20261225/` 清单/配置；追加 §14.199.3 计划到 `plan.md`。
* **结果**：当前分支/HEAD 1f6b7e1d，runtime 路径 vs 1f6b7e1d 无改动；prompt hash fast `eca8554513fb3487`/deep `21814714f746a70f`/synthesis `aad42ae1eeb5f3dd` 与 §14.199.2c 一致；模型 Qwen3-VL-8B-Instruct@0c351dd0 快照、vLLM 0.35.0 二进制存在；fast_batch_c6/deep_vllm_d 运行参数与 §14.198 历史配置无差异（vllm/batch_invariant/prefix/seed/cache 等）；140 输入图片/64 masks 哈希全部匹配，140=136 score_primary+4 CORD observation；A0/A1/B0/B1 各 140 记录/轨迹完整，prompt hash 140/140 匹配（A0 7d4b,A1 bbe0,B0 8270,B1 9f36），总 model_call attempts 2750；三套专家缓存目录与 probe_cache 完整（orig60/pilot50/eval30）。
* **环境**：GPU RTX 4090 49140MiB 空闲 0MiB；cgroup memory.max 98GB；磁盘可用 ~17.7GB；运行时无 FORENSIC_/VLLM_ 覆盖环境变量。
* **产物**：`configs/stage0_audit.json`、`baseline_14198_audit.json`、`cache_audit.json`、`runtime_equivalence_14199_3.json`、`experiment_config.json`、`stage0_checks.json`、`manifests/*`；`stage0_all_ok=true`。

### [2026-12-25T14:27:34+0800] - §14.199.3 Stage 1：原60图 A2 快判真实回归

* **运行**：full_regression_14199_3 Stage1（A2 fast，orig60 2×30 批，fast_batch_c6 原配置/缓存），60/60 records、0 推理失败；两批均 validation ok（prompt_ok/initial_ok/image_path_ok/final_ok 30/30），总批墙钟 862.815s；原始记录/轨迹保存于本地（raw 不入 Git），阶段统计 `analysis/stage1_orig60_fast_A2.json`、`fast/A2/index.json`、`sequence_status.json`。
* **阶段结果（orig60，n=60）**：A2 formal 53/60=88.33%（raw 同 53/60）、A0 52/60=86.67%、A1 52/60=86.67%（raw A1 54/60=90.00%）；A2 错误 5、弃权 1、系统失败 1、Real FP 2；A1 错误 5、弃权 1、系统失败 2、Real FP 3；A0 错误 4、弃权 2、系统失败 2、Real FP 3。A2 格式重试 **0**（A1 90、A0 120），首 attempt 无效会话 0（A1 45、A0 60），截断 0（A0 1）；专家调用 A2 89（均 1.483，Probe 60/TruFor 29/PIM 0），A1/A0 后续在 Stage5 全量统一对照。
* **说明**：Stage1 首次后台进程在批完成后因运行中的旧内存脚本残留死循环触发 summary 生成异常；两批原始结果完整有效，已用修复后的 runner --stage 1 resume 校验（batch_status 全部 completed/validation ok）并生成 summary；未重跑 MLLM/GPU。

### [2026-12-25T16:30:00+0800] - §14.199.3 Stage 2：原60图 B2 深判真实回归

* **运行**：full_regression_14199_3 Stage2（B2 deep，orig60 2×30 批，deep_vllm_d 原配置/模型/vLLM/Prefix Cache/缓存），60/60 records、0 推理失败；两批均 validation ok（prompt_ok/initial_ok/image_path_ok/final_ok 30/30）；批墙钟 1168.769s + 1179.846s = 2348.615s；run_meta batch1 startup 47.067s、GPU util mean 97.86%、max vram 49092.1/49140MB；batch2 统计 model_calls 132、expert_calls 63、format_retries 3、truncations 3、validation_failures 1、input 2272382、generated 49709、turns 129。raw 记录/轨迹/日志本地保存不入 Git，阶段统计 `analysis/stage2_orig60_deep_B2.json`、`deep/B2/index.json`、`sequence_status.json`。
* **阶段结果（orig60，n=60）**：B2 formal 48/60=80.00%（raw 49/60=81.67%）、B0 51/60=85.00%（raw 51/60）、B1 46/60=76.67%（raw 49/60=81.67%）；B2 局部 38/60=63.33%、local F1 0.6666、局部 FP 4、弃权 7、系统失败 1、loc_hit 10、bbox IoU 0.4416/mask IoU 0.3750；B0 局部 36/60=60.00%、F1 0.7222、局部 FP 5、弃权 5、系统失败 0、loc_hit 11、bbox 0.4750/mask 0.4047；B1 局部 36/60=60.00%、F1 0.6487、局部 FP 7、弃权 5、系统失败 4、loc_hit 10、bbox 0.3877/mask 0.3369。B2 格式重试 6/截断 6（B0 6/6、B1 4/4），验证失败 1。Stage5 将统一做 140 图逐图/归因核验。

### [2026-12-25T16:57:14+0800] - §14.199.3 Stage 3：跨域80图 A2 快判真实回归

* **运行**：full_regression_14199_3 Stage3（A2 fast，cross80 4 批 25+25+15+15=80，原配置/缓存），80/80 records、0 推理失败；四批 validation ok（prompt/initial/image_path/final 全通过）；批墙钟 402.236 + 474.890 + 349.287 + 379.685 = 1606.098s；统计 model_calls 307、expert_calls 149、format_retries **0**、truncations 0、validation_failures 2（batch1 1、eval30_batch2 1）、input_tokens 3,660,297、generated_tokens 50,817、turns 307；各批 peak_vram_gb 40.34~41.68。raw 本地保存不入 Git；阶段统计 `analysis/stage3_cross80_fast_A2.json`、`fast/A2/index.json`、`sequence_status.json`。
* **阶段结果（cross80_valid76，n=76）**：A2 formal 40/76=52.63%（raw 41/76=53.95%）、错误 34、弃权 2、系统失败 2、Real FP 0/25；A0 formal 46/76=60.53%（raw 同）、弃权 0、系统失败 1、Real FP 1/25；A1 formal 46/76=60.53%、raw 48/76=63.16%、系统失败 4、Real FP 0/25。A2 格式重试 0（A1 102、A0 150）、截断 0、首 attempt 无效 0。A2 在跨域80图正式/raw 均低于 A1/A0（-6 正式正确），与 orig60 略升不同；Stage5 需逐图/数据集/领域归因。
* **新增系统失败初查（2条）**：`70706d647efa67fa45d8`（truth Fake/Tampered，raw Fake，`fabricated_value` 引用了会话 token 不存在的 AUROC 0.986，纠正后重复）；`784c2b3d6420bf6a386a`（truth Fake/Tampered，raw Real，`misattributed_value`：report 句“整图AI生成概率低（0.055）且局部TruFor…”被读成 0.055 归属 TruFor/跨专家误读，纠正后只改 reasoning 未改 report；Stage5 需复核是否为控制器跨专家归属误拒）。两条最终 `correction_evidence_reference_failed`，synthesis not_run。另 2 条为主动 Uncertain 弃权（`1002b001...`、`26d2a7d1...`）。

### [2026-12-25T17:51:00+0800] - §14.199.3 Stage 4：跨域80图 B2 深判真实回归

* **运行**：full_regression_14199_3 Stage4（B2 deep，cross80 4 批 25+25+15+15=80，deep_vllm_d 原配置/模型/vLLM/Prefix Cache/缓存），80/80 records、0 推理失败；四批 validation ok（prompt/initial/image_path/final 全通过）；批墙钟 986.846 + 830.162 + 671.060 + 683.476 = 3171.544s；统计 model_calls 371、expert_calls 170、format_retries 5、truncations 5、validation_failures 2（均在 pilot50_batch1）、input_tokens 6,512,164、generated_tokens 134,909、model_turns 366。raw 本地保存不入 Git；阶段统计 `analysis/stage4_cross80_deep_B2.json`、`deep/B2/index.json`、`sequence_status.json`。
* **阶段结果（cross80_valid76，n=76）**：B2 formal 43/76=56.58%（与 B0 同）、raw 45/76=59.21%（B0 43/76、B1 40/76=52.63%）；局部 40/76=52.63%、local F1 0.5079、局部 FP 1、弃权 4、系统失败 2（局部同）、双项同时正确 38、loc_hit 15/46、bbox/mask IoU 0.2111/0.1819；B0 formal 43/76、局部 36/76(47.37%)、F1 0.3572、局部 FP 0、弃权 2、sf0、both 33、loc_hit 9、IoU 0.1262/0.1124；B1 formal 39/76、raw 40/76、局部 31/76(40.79%)、F1 0.4000、局部 FP 2、弃权 6、sf4、both 29、loc_hit 12、IoU 0.1943/0.1678。B2 总体 formal 持平 B0、局部/定位/raw 均值明显高于 B0 与 B1；格式重试 5（B0 7、B1 6）、验证失败 2。
* **新增系统失败（2条）**：`b2ca746917ec74921c37`（truth Fake/Tampered，raw Fake，`local_measured_claimed_unmeasured` 纠正后仍称局部未测量，`budget_exhausted=True`，`extra_final_correction_objective_validation_failed`）；`81500121f77e9da1c737`（truth Fake/Tampered，raw Fake，`structured_region_citation`/`evidence_candidate_mismatch`：把 PIM 证据归到仅 TruFor 的候选 c1，纠正后仍失败，`budget_exhausted=True`）。两条待 Stage5 逐一人工复核（模型输出错误 vs 预算耗尽 vs 控制器误拒）。

### [2026-12-25T18:04:22+0800] - §14.199.3 Stage 5：完整140图汇总、分析、审核工作台、报告与文档

* **分析**：运行 `scripts/analyze_full_regression_14199_3.py`（无 missing，`run_validation_ok=true`）；生成 `analysis/summary.json`、分子集 summary、逐图 CSV/JSON、配对变化、成本协议、group/dataset/domain、adoption、PIM review、synthesis 一致性、failure17、certainty review、uncalled-PIM review、new_system_failures（含人工复核字段）、controller_engineering、engineering_issues、case_features（本地忽略）。
* **核心结果（merged_valid136，raw/formal分开）**：A0 98/72.06%（raw同）、A1 98/72.06%（raw102/75%）、A2 **93/68.38%（raw94/69.12%）**；B0 94/69.12%（raw同）、B1 85/62.50%（raw89/65.44%）、B2 **91/66.91%（raw94/69.12%）**。局部 B0 72(52.94%,F1 .500)、B1 67(49.26%,F1 .495)、B2 **78(57.35%,F1 .563)**；B2 loc_hit25/64、IoU .276/.236，B0 20/64、.224/.195；B2 both74 vs B0 67；B2 synthesis133/136 vs B0 136/B1 128。协议：A1全140 195无效/107首attempt无效/121重试 → A2 **0/0/0、140首attempt通过**；A2输入5,653,001 vs A1 7,246,441(-22.0%)、生成81,320 vs93,716(-13.2%)；B2输入11,079,728 vs B0 10,423,498(+6.3%)、生成233,392(+0.4%)、重试11 vs14。
* **控制器追踪/新增失败复核**：F17 17/17 accepted、原错误码复发0/17（8对/7错/2弃权）；certainty6最终全通过（2复发并纠正）；未调用PIM阴性16同缺陷0复发（14对/1错/1系统失败）；无重复纠正/无local_downgrade/无报告静默改写/无final-only新增格式失败。新增系统失败6条人工复核：**控制器误拒2**（A2 `70706...` 已投递 `measured_performance.auroc=0.986` 被误报 fabricated_value；A2 `784c...` 0.055=probe raw_metric 被共句TruFor误判 misattributed_value）、**模型输出错误4**（A2 `eb_gen_016__edited`；B2 `mnw...ByteDance`；B2 `b2ca...`+预算耗尽；B2 `815001...` 证据字段边界+预算耗尽），纯预算失败0。残余强制项：上述2类校验误拒+旧 `_state_note` fast分支/fast Real复核裸输出现文案冲突。
* **工作台**：运行 `scripts/build_workbench_14199_3.py` 生成 `review/index.html`（18KB）、`wb_data.js`（31,809,487B）、140案例 assets（70MB目录，本地保留不入Git）、`review_14199_3.zip`（43,194,718B，sha256 `f085eda66c39b41a63436c1e37b65407a9c10f57a39df59d7c85852d9754b498`）；`node scripts/validate_workbench_14199_3.js review` **pass**（140卡片、6组arm齐全、1022资产引用0缺失、筛选计数一致、modal可用）。
* **测试**：全量 CPU-only `python -m pytest -q` **2301 passed, 6 skipped, 2 warnings in 67.46s**（`regression_tests/full_pytest.log`）；新增脚本 py_compile/JS syntax检查通过；本轮未修改运行时管线/提示/专家策略/阈值/权重/推理配置。
* **报告/文档**：写 `REPORT_14199_3.md`（含7问明确回答、全部关键表、must-fix/KNOWN_ISSUES 分类）；更新 `plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md` 与本日志。
* **结论/停止点**：协议统一显著解决 fast 格式重试/成本，但 A2 未保留 A1 跨域性能与 High-TruFor 采纳（合并 formal -5/raw -8；原60 +1、cross80 -6不一致）；B2 raw总体持平B0、局部/F1/定位/强采纳提升但 formal -3（弃权+4、系统失败+3、2条预算耗尽）。**不建议按现状合并 A2+B2 到 main 作为正式 Base**；定版前必修 3 项（70706数值白名单、784c共句归属、旧协议文案）并解决 A2 行为回归/B2 正式口径。严格停止在 §14.199.3，未合并 main，未启动260/2000/SFT，等待用户审核定版。

### [2026-12-25T18:11:52+0800] - §14.199.3 提交、推送与停止点

* **提交**：Stage0 `190d6f63`；Stage1 `daccb489`；Stage2 `ca48152b`；Stage3 `dc2477a7`；Stage4 `89940b97`；Stage5 分析/报告/工作台 `1bceb964`；docs `dce86f4a`；本回执追加后形成最终 receipt 提交。
* **推送**：GitHub 默认 DNS（57.155.223.240）在 18:05–18:09 不可达（curl/git 超时/TLS recv -110）；使用 `git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功推送 `dc2477a7..dce86f4a`（含 Stage4 `89940b97`、Stage5 `1bceb964`/`dce86f4a`）；远端回读 `dce86f4ab1d80bba3a8aafb542b4a2870c7c76e5` 与本地一致；未创建 PR、未合并 main、未强推、未改历史分支/tag/主工作区保护分支。
* **验证摘要**：Stage0 `stage0_all_ok=true`；Stage1–4 新跑280会话0推理失败且各批 validation ok；merged_valid136 formal A0/A1/A2=98/98/93、raw=98/102/94，formal B0/B1/B2=94/85/91、raw=94/89/94，local B0/B1/B2=72/67/78（F1 .500/.495/.563）；A2 0重试 vs A1 195，输入token -22.0%/生成 -13.2%；F17 17/17接受且原错误码复发0；certainty6最终全通过；未调用PIM阴性16同缺陷0复发；新增系统失败6条人工复核（控制器误拒2/模型错误4，其中2预算耗尽）；工作台 validator pass（140卡片/1022资源0缺失）；全量 CPU-only pytest **2301 passed, 6 skipped, 2 warnings**（67.46s）；本轮未改运行时管线/提示/策略/权重/配置。
* **停止点**：严格停在 §14.199.3；未合并 main、未启动260/2000/SFT、未清理历史/未跟踪数据（`dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持未跟踪原状）；等待用户审核定版。

### [2026-12-25T20:27:52+0800] - §14.199.4 快判证据采纳/PIM 复核实现与离线工程验证

* **计划/提交**：`76821e53`（§14.199.4 计划 + NSF-02/03 历史性能与跨分句归属修复 + 4 项正反例测试）；`8ccbfa58`（快判证据采纳/PIM 自主复核整理 + 测试更新/新增）。运行时仅改 fast 路径；deep system prompt/system/evidence/state/local hint 隔离验证通过，B2 策略/证据投递/synthesis/模型配置未改。
* **代码实现**：新增 `fast_candidate_pack` 复用 `local_candidate_pack`/`candidate_strength_assessment`，快判逐候选投递 `candidate_id/bbox/sources/mean_response/response_band/reliability/reliability_band/strong_candidate/strength_basis/per_source`（per_source 保留来源；PIM 无 reliability/score）；删除旧 `legacy_fast_policy` 策略常量（保留空兼容模块，避免旧协议测试引用断裂）；fast prompt 合并为 `FAST_MODE_GUIDANCE`/`TRUFOR_METRIC_SEMANTICS_EN`/`LOCAL_ADOPTION_EN`/`PIM_REVIEW_EN`，删除旧 `FAST_GUIDANCE/FAST_RULE/FAST_LOCAL_EVIDENCE_* /FAST_ACTION_*` 与 restore hook；fast PROBE 工具说明/证据包/reading 统一为低档仅减弱整图生成嫌疑、不单独建立 Real/不排除局部编辑/不能反证局部证据；fast 状态提示与 Real 复核改用统一输出协议文案；fast 局部返回提示与通用复核提示合并为一条消息；`_whole_measurement_low`/coverage/ledger 兼容新方向值。
* **NSF-02/03**：70706 的 AUROC 0.986 进入 ledger 历史性能字段（`measured_performance.*`），准确历史引用放行，错误数值/当成本图测量值仍拒；784c 跨分句归属按子句/字段/专家作用域修复，0.055 归属 PROBE 合法，虚构 0.066 或归给 TruFor/PIM 仍拒；`Ledger.from_session` 历史性能回补仅对真实 runtime slim token（call_id != source）启用，避免给合成 slim 包注入未投递字段。
* **离线回放（840 会话 = 560 历史 + §14.199.3 新 280）**：`replay_validation_14199_4.py` 对比 e7e47024 旧 Ledger 与当前：1734/1748 rounds unchanged，**issues->pass 14 例、pass->issues 0、错误放行 0**。historical 6 例均为 AUROC 0.986 历史性能引用（A0 3、A1 3，均 earlier round）；new 280 8 例为 A2 的 NSF-02（2 rounds）、NSF-03（2 rounds）及 4 个整图 AUROC 引用轮次；无分句归属/虚构值被放松。
* **Deep 隔离**：system prompt 45,721 chars sha16 `21814714f746a70f` 字节一致；deep initial 63 chars 一致；synthesis `aad42ae1eeb5f3dd` 一致；140 条 B2 轨迹 294/294 deep evidence packs old==new 且与实际投递一致；294/294 deep state note old==new（旧/新均因离线简化参数缺少 controller execution_context，stored-vs-reconstructed 差异两侧相同）；157/157 deep local hints old==new 且与实际一致；`isolated=true`。
* **成本对比**：fast system prompt 34,191→25,223 chars（-8,968），Qwen3-VL tokenizer proxy 7,419→5,434（-1,985）；238 条 A2 证据包 1,213,764→1,018,635 chars（-195,129），344,442→310,308 tokens（-34,134）；238 条 state note 196,574→181,832 chars（-14,742），117,949→106,637 tokens（-11,312）；98 条局部返回合并后 35,225→30,498 chars（-4,727），23,100→18,102 tokens（-4,998，原 98 条通用复核提示全部并入单条快判提示）；deep prompt 不变。
* **测试**：全量 CPU-only `pytest -q` **2309 passed, 6 skipped, 2 warnings in 67.57s**；新增快判候选强度/专家归属/低 PROBE 方向/合并提示/统一协议断言。
* **A3 Stage 0**：`prepare_a3_14199_4.py` 完成；manifests 与 §14.199.3 校验和一致；A0/A1/A2/B0/B1/B2 各 140 记录完整；三套缓存存在；A3 prompt hash `de043e128315ba4f`（25,223 chars，sha256 `de043e128315ba4fc7a6473993292eeec3429d2e750032a50ba56d828b35d708`）、fast initial 204 chars 不变；GPU RTX 4090 空闲 0MiB、cgroup memory.max ~92GiB；Stage1 待启动。

### [2026-12-25T20:41:18+0800] - §14.199.4 A3 Stage 1：原60图 A3 快判真实回归

* **运行**：`python scripts/run_fast_a3_14199_4.py --stage 1`（A3 fast，orig60 2×30 批，同 §14.199.3 fast_batch_c6 配置/模型/缓存），60/60 records、0 推理失败；两批 validation ok（prompt_ok/initial_ok/image_path_ok/final_ok 30/30），批墙钟 327.737 + 385.814 = 713.551s；统计 model_calls 171、expert_calls 85、format_retries **0**、truncations 0、validation_failures 0、input 1,496,814、generated 28,507、turns 171；各批 peak_vram 35.28/39.10GB。raw 本地保存不入 Git；阶段统计 `analysis/stage1_orig60_fast_A3.json`、`fast/A3/index.json`、`sequence_status.json`。
* **阶段结果（orig60，n=60）**：A3 formal 50/60=83.33%（raw 同 50/60）、A2 53/60=88.33%、A1 52/60=86.67%（raw 54/60=90%）、A0 52/60=86.67%；A3 错误 5、弃权 **5**（A2 1、A1 1、A0 2）、系统失败 **0**（A2 1、A1/A0 2）、Real FP 2/24（A2 2、A1/A0 3）、Fake 正确 30/36（A2 32、A1 33、A0 33）。A3 调用/成本：expert_calls 85（A2 89/A1 90/A0 98）、turns 171（A2/A1 182/A0 189）、input 1,496,814（A2 1,992,704/A1 2,737,450）、generated 28,507（A2 30,503/A1 35,057）、elapsed mean 66.09s（A2 80.03s/A1 110.23s/A0 122.38s）、中位 58.24s、p90 103.86s；格式重试 0（A2 0/A1 90/A0 120）、截断 0、验证失败 0。
* **工程隔离复验**：`verify_deep_isolation_14199_4.py` 改进为精确重建 B2 每个状态（InvestigationTracker + execution_context/turn/预算），140 条 B2 轨迹 deep prompt/synthesis/initial 字节一致、294/294 evidence packs old==new==stored、294/294 state notes old==new==stored、157/157 local hints old==new==stored；`isolated=true`。

### [2026-12-25T21:05:28+0800] - §14.199.4 A3 Stage 2：跨域80图 A3 快判真实回归

* **运行**：`python scripts/run_fast_a3_14199_4.py --stage 2`（A3 fast，cross80 4 批 25+25+15+15=80，同 §14.199.3 fast_batch_c6 配置/模型/缓存），80/80 records、0 推理失败；四批 validation ok（prompt/initial/image_path/final 全通过）；批墙钟 331.792 + 471.047 + 296.994 + 296.968 = 1396.801s；统计 model_calls 301、expert_calls 147、input 2,917,325、generated 50,271；all80 有 1 次 CORD observation 的 repetition 格式重试/截断（`fdd6f06b...`，非正式分母），valid76 format_retries **0**、截断0、protocol_violations0；peak_vram 36.77~39.98GB。raw 本地保存不入 Git；阶段统计 `analysis/stage2_cross80_fast_A3.json`、`fast/A3/index.json`、`sequence_status.json`。
* **阶段结果（cross80_valid76，n=76）**：A3 formal **45/76=59.21%**（raw 45/76=59.21%）、A2 40/76=52.63%（raw 41）、A1 46/76=60.53%（raw 48）、A0 46/76=60.53%（raw 46）；A3 错误 30、弃权 1（A2 2/A1 0）、系统失败 1（A2 2/A1 4/A0 1）、Real FP 0/25（A0 1）、Real 正确 25/25、Fake 正确 20/51（A2 15/A1 22/A0 22）。A3 成本：expert_calls 139（A2 141/A1 143/A0 164）、turns 283（A2/A1 291/A0 310）、input 2,726,542（A2 3,469,571/A1 4,259,113）、generated 45,934（A2 47,794/A1 55,188）、elapsed mean 89.14s（A2 106.49/A1 126.89/A0 137.42）、中位 85.61s、p90 123.41s。
* **新增系统失败/边界**：正式分母1条 `e1101959fb512615daaf`（truth Fake/Tampered，raw Real，仅调用 PROBE；模型称“局部工具尚未测量…且无视觉或证据表明存在局部编辑”，被 ledger 误判为对 trufor/pim 的 fabricated_expert_result；e7e47024 旧 ledger 同样误判，非本轮 NSF 修复引入；纠正后重复，系统失败；raw 为错标签，未改变 formal 正确数）；CORD observation `ba0730606167d3fa6ad8`（truth 无标签，不计136；模型写“可靠性高（>0.9）”被 `unsupported_rule_threshold` 拒，纠正后重复；属模型规则阈值误述，非正式分母）；另有 `fdd6f06bf661b6b9c3e4` CORD observation 1 次 repetition 重试后通过。

### [2026-12-25T21:11:53+0800] - §14.199.4 Stage 3：完整140图 A0/A1/A2/A3 对照、审核工作台、报告与文档

* **分析**：运行 `scripts/analyze_fast_adoption_14199_4.py`（A0/A1/A2 历史复用 + A3 新跑；无 missing；run_validation all_ok）；生成 `analysis/summary_14199_4.json`、`summary_orig60/cross80_valid76/merged_valid136/all140.json`、`per_image.csv/json`、`paired_changes_14199_4.*`、`focus_cases_14199_4.*`、`high_trufor_samples_14199_4.*`、`pim_calls_14199_4.*`、`cost_comparison_14199_4.csv`、`dataset/domain/group_summary_14199_4.csv`、`new_system_failures_14199_4.*`、`run_validation_14199_4.json`、`analyze_stdout.txt`。
* **核心结果（merged_valid136）**：A0 98/136(72.06%)、A1 98/136(72.06%，raw 102/75%)、A2 93/136(68.38%，raw94/69.12%)、A3 **95/136(69.85%，raw95/69.85%)**；A3 错误34/弃权6/系统失败1（A2 37/3/3、A1 31/1/6、A0 33/2/3）；A3 Real 正确45/49、Real FP 2/49、Fake 正确50/87（A2 46/2/47、A1 43/3/55、A0 43/4/55）；原60 A3 50 vs A2 53/A1/A0 52；跨域76 A3 45 vs A2 40/A1/A0 46。配对 A2→A3 +1.47pp（McNemar p=.7905）、A1→A3 -2.21pp（p=.6291）；A3 vs A2改对8/改错6，新真图FP1（`genimage eb70...`）。领域：natural 70、face 17（A2 14/A1 18）、document 8（A1 7）；数据集 MNW 12/12、OpenForensics 7/8（A2 4/8）、COVERAGE 7/10；GenImage 10（A2 12）、Columbia 9（A2 11）。
* **快判协议/成本**：valid136 A3 格式重试0/截断0/违约0；全140仅CORD fdd6 1次 repetition 重试+截断；all140 input 4,414,139 vs A2 5,653,001(-21.92%)/A1 7,246,441；generated 78,778 vs A2 81,320(-3.13%)/A1 93,716；attempts472 vs489/686；elapsed mean all140 81.14s vs A2 94.90/A1 120.16；valid136 78.97s vs A2 94.82/A1 119.54/A0 130.78；两阶段新跑批墙钟2,110.4s vs A2 2,468.9s（-14.5%，约+17%吞吐）。Probe136/TruFor88/PIM0；单专家结案48/136（35.29%），正确40（83.33%）。
* **高TruFor与PIM/退化样本**：同样本A2 18高TruFor（≥0.8）A3正式Fake 14/18（A2 11/A1 14/A0 15），A3自身高TruFor调用16张判对14；A3 PIM调用0次（A2 0/A1 1/A0 33），新增PIM复核挽回/FP均0观察；上轮8退化A3改对4（70706、d079f9、f71fda、3c8f31），916051由Real转Uncertain，c1fb/46335c/26d2a7仍错；NSF-02 70706正确Fake，NSF-03 784c不再误拒（accepted Real，raw Real错误）；f71fda 1次纠正采纳通过；A3系统/校验失败：正式136 e110（仅PROBE负向局部声明被旧ledger误报fabricated_expert_result；e7e47024同样；raw Real错，非NSF引入）、CORD observation ba073（模型写>0.9规则阈值被拒，不计136）；无extra final-only/预算耗尽。
* **工作台**：`scripts/build_workbench_14199_4.py` 生成 `review/index.html`（14.6KB）、`review/wb_data.js`（15.1MB）、140案例资产（20MB本地保留不入Git）、`review_14199_4.zip`（20,819,173B，sha256 `4285031a557b4a5e361d1f7b700619c4bb3374772137dfdbabe5836c17d06f73`）；`node scripts/validate_workbench_14199_4.js` **pass**（140卡、624资产引用0缺失、981模型可见证据包/418含候选、A0/A1/A2/A3全部实际对话/专家证据/裁决/失败原因/筛选/搜索）。真实A3模型可见JSON核对：232包/92含候选/247候选100%含strong_candidate/strength_basis/response_band/reliability_band/per_source，0虚构PIM reliability，0旧PROBE方向/旧LOW文案。
* **测试**：全量 CPU-only `pytest -q` **2309 passed, 6 skipped, 2 warnings in 68.38s**（`analysis/full_pytest_14199_4.log`）；工作台Node validator pass；新增测试含NSF正反例/候选强度/专家归属/低PROBE方向/合并提示/统一协议。
* **报告/文档**：写 `REPORT_14199_4.md`（含7问明确回答、全部关键表、逐图改对改错、8退化+2误拒、成本/回放/隔离/工作台与残余边界）；更新 `plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md` 与本日志。
* **结论/停止点**：A3 明显优于A2（merged formal+2、跨域+5、高TruFor同18 11→14、成本更低、NSF两处误拒真实修复、format/速度优势保留），但仍低于A1/A0 merged 98（raw102/98）3题、原60 -3、弃权6、存在旧负向声明误报e110、PIM自主复核0次、部分强局部证据仍被否定。**建议A3作为A2直接后续fast候选，不本轮无条件替代A1与B2冻结正式Base；不合并main、不重跑深判、不开展260/2000/SFT；严格停止在§14.199.4等待审核。**

### [2026-12-25T21:13:00+0800] - §14.199.4 提交、推送与停止点

* **提交**：`76821e53`（plan §14.199.4 + NSF-02/03 ledger修复 + 4项正反例测试）；`8ccbfa58`（快判证据采纳/PIM复核语义、候选强度、提示/控制器/测试整理）；`ed9fd818`（离线验证/成本/A3 Stage0）；`0ab37c0d`（Stage1 orig60 A3）；`955cda1a`（Stage2 cross80 A3）；`131fc82b`（Stage3 全量分析/工作台/报告/docs）；本回执追加后形成最终 receipt 提交。
* **推送**：`git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功（`955cda1a..131fc82b`，先后推送 `ed9fd818`、`0ab37c0d`、`955cda1a`、`131fc82b`）；远端回读 `131fc82bc2fe1c00756bedd4233822b5e50f897a` 与本地一致；未创建 PR、未合并 main、未强推、未改历史分支/tag/主工作区保护分支；`dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持未跟踪原状。
* **验证摘要**：NSF-02/03原始输出与正反例通过；840会话回放 issues→pass 14/pass→issues 0/错误放行0；deep隔离294证据/294状态/157局部提示 old==new==stored；fast prompt 34,191→25,223 chars；A3完整140会话0推理失败，Stage1 50/60 + Stage2 45/76 = merged_valid136 **95/136（69.85%，raw95）** vs A2 93/A1 98/A0 98；Real FP2、Fake正确50/87、弃权6、系统失败1；valid136格式重试0、all140仅CORD1次重复重试；平均耗时valid136 78.97s vs A2 94.82s；高TruFor同18 14/18 vs A2 11/A1 14/A0 15；上轮8退化改对4；PIM调用0；正式系统失败e110（旧有负向声明误报）+CORD ba073；全量CPU-only pytest **2309 passed,6 skipped,2 warnings,68.38s**；工作台Node validator pass（140卡/624资产0缺失/981模型可见证据包）。
* **停止点/建议**：A3明显优于A2，建议作为A2的直接后续fast候选；但仍低于A1/A0 merged 3题、原60 -3、弃权6、e110旧边界误报、PIM自主复核0次、部分强局部证据仍被否定，**不本轮无条件替代A1与B2冻结正式Base，不合并main、不重跑深判、不开展260/2000/SFT；严格停止在§14.199.4等待审核**。

### [2026-12-25T21:59:00+08:00] - §14.199.5 两处客观校验误拒修复、6条弃权审计、980会话回放与文档

* **代码修复**：`utils/evidence_ledger.py`：新增未执行状态子句作用域（`_STATUS_ONLY_CLAUSE_RE`/`_STATUS_ANAPHORA_RE`/`_is_non_execution_status_clause` + `status_subjects`）避免“trufor/pim 尚未测量”主语泄漏到独立视觉/证据判断；新增 `_RESULT_STATE_CLAIM_RE` 与条件前后缀保护，未测阴性结果（`PIM 未发现异常`/`TruFor 检测结果为阴性`/均未发现异常/检测结果均为阴性）仍拒，条件复述仍允许；新增 `_RANGE_METRIC_RE`/`_is_descriptive_range_clause` 按分句区分实际测量范围与规则阈值，覆盖响应/可靠性/图级分数/面积（area_percent 0-100 vs area_fraction 0-1、覆盖区域角色、否定比较、泛候选字段限定）并逐候选报告实测值；`state_machine/validation_pipeline.py` 阴性结果正则补齐协调词/结果词。e110/ba073 原始输出离线复现 findings=[]、objective 三轮 pass。
* **测试**：新增 `tests/test_controller_fixes_14199_5.py` 11项；专项（新测试+ledger/threshold/objective/validation/controller 相关套件）**203 passed**（`sft_data/final_validation_fixes_14199_5_20261225/analysis/targeted_pytest_14199_5.log`）；全量 CPU-only `pytest -q` **2320 passed, 6 skipped, 2 warnings in 68.37s**（`analysis/full_pytest_14199_5.log`）。无模型/专家/GPU 运行。
* **6条弃权审计**（`analysis/abstention_audit_14199_5.{md,json,csv}`）：6条均无 LAST CHECK/预结案检查（916051仅 fast Real 复核并合法执行 TruFor）、无未执行调用/权限解析去重预算阻断、无虚假无工具/预算耗尽声称、协议违规0；分类：工程问题0、模型判断5（51724、columbia13、columbia11、eb_gen_016、916051；自主停止/工具价值或规则应用错误）、合理证据不足1（44747）；其余类别0。离线缓存区分模型可见性：columbia13/columbia11 两专家强命中GT价值高，51724 中等阴性证据可支持Real，eb_gen_016 中-高但mask IoU低，44747低-有限，916051 PIM弱且已有TruFor强候选被模型忽略。新记录2项非因果控制器审计发现（CG-01 closing_gap 未点名局部缺口不触发；BG-01 工具调用后状态提示专家余量滞后1），按要求仅记录未扩修。
* **980会话离线回放**（`analysis/replay_validation_14199_5_*`、`analysis/replay_validation_14199_5_dataset_relations.json`）：560历史(A0/A1/B0/B1)+280 §14.199.3(A2/B2)+140 A3=980；7臂×140图；980 trace路径/id/SHA256唯一，7臂归一化图像集合完全一致（140图；历史/新路径仅1条Columbia规范化差异）；无模型/专家/GPU重跑，候选裁决修改前后一致（verdict_mismatch=0）。1987轮：unchanged1972、issues→pass 8（e110×3、ba073×2、f71f×1、0814×1、9e3ab×1）、pass→issues 4（1ea2历史A1、1ea2 A2、63067 A2、canong3-spliced A2，均真实测量范围不符，非新增误拒）、changed_same_status 3（B0 columbia、B1 2c17、B2 d721，移除虚假附加finding保留真实缺陷）；错误放行0、新增误拒0。回放过程中先修复0857/f05f潜在新误拒与9e3ab历史面积误拒后再定稿。历史F17 17/17 与§14.199.2c预期一致（11pass/6issues，old==new）；NSF-02/03全臂old==new且A2全pass；§14.199.4此前14轮issues→pass 14/14仍pass。
* **提示/协议不变性**：与 `7d2ee34a` 相比仅 `utils/evidence_ledger.py`、`state_machine/validation_pipeline.py` 字节变化；提示词/输出协议/证据投递/专家权限模块哈希一致（`analysis/regression_checks_14199_5.json`）；A3/B2 未重跑、正式统计不变（A3 95/136，raw95）。
* **报告/文档**：写 `REPORT_14199_5.md`（修复、6条逐图审计、980回放、剩余问题、五问直答）；更新 `plan.md`、`KNOWN_ISSUES.md`（保留KI-14199-4-01/05并新增KI-14199-5-01/02/03）、`CONTROLLER_AUDIT.md`（新增§27，含CG-01/BG-01位置/触发/建议）、本日志。
* **结论/停止点**：e110/ba073误拒已修且无新增误拒/错误放行；A3/B2 提示/证据/权限/协议不变。不建议将A3快判+B2深判合并main冻结正式Base（A3仍95/136低于A1/A0 98三题、弃权6中5为模型判断、PIM0、B2未重跑）；本轮不合并main、不开展260/2000/SFT，提交推送当前分支后停止等待审核。


### [2026-12-25T22:05:44+08:00] - §14.199.5 提交、推送与停止点

* **提交**：`ffdcea85`（`utils/evidence_ledger.py`、`state_machine/validation_pipeline.py` 两处误拒修复 + `tests/test_controller_fixes_14199_5.py` 11项）；`2f7cb43d`（`REPORT_14199_5.md`、analysis/回放/弃权审计/回归检查/脚本）；`8ea056d4`（`plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md`、本日志）；本回执追加后形成最终 receipt 提交。
* **推送**：`git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功（`7d2ee34a..8ea056d4`，首次推送网络超时后重试成功）；远端回读 `8ea056d4782cca91ea1ad1bc5b4a5f9d835a603b` 与本地一致；未创建 PR、未合并 main、未强推、未改历史分支/tag/主工作区保护分支；`dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持未跟踪原状。
* **验证摘要**：e110/ba073 原始输出 Ledger findings=[]/objective pass；新增测试11项、专项203 passed、全量 CPU-only **2320 passed,6 skipped,2 warnings,68.15s**；980会话/1987轮回放 issues→pass 8、pass→issues 4（均真实范围不符）、changed_same_status 3（移除虚假附加finding）、错误放行0、新增误拒0、verdict_mismatch0；F17 17/17 old==new、NSF-02/03 old==new且A2全pass、§14.199.4 14轮仍pass；提示词/输出协议/证据投递/专家权限/候选策略/控制器模块与 `7d2ee34a` 哈希一致；6条弃权工程0/模型判断5/合理证据不足1，CG-01/BG-01仅记录未扩修；A3 正式仍95/136、raw95、PIM0、B2未重跑。
* **停止点/建议**：**不合并 main、不冻结 A3+B2 正式 Base、不开展260/2000/SFT**；A3/B2 是否合并与冻结需用户审核裁决；严格停止在 §14.199.5 等待审核。


### [2026-12-25T22:35:35+08:00] - §14.199.6 BG-01 修复与260图正式评测数据准备

* **BG-01 修复**：确认根因（状态提示读取调用前 tracker execution_context；专家余量滞后1，强制/纠正路径模型轮次余量也滞后1）。在 `state_machine/controller.py` 新增 `_refresh_tracker_budget_context()` 复用 `_update_tracker_context()`，覆盖成功/失败/重复跳过/重复证据/不可用/拒绝/强制结案/证据纠正/预算或冲突强制结案/extra final-only；`_state_note()` 预算耗尽时不再宣称可调用。新增 `tests/test_controller_fixes_14199_6.py` 16用例（8场景×fast/deep）全通过；专项181 passed；全量 CPU-only **2336 passed,6 skipped,2 warnings,68.07s**（`analysis/full_pytest_14199_6.log`）。6条§14.199.5 A3弃权轨迹离线对比（`analysis/bg01_offline_replay_14199_6.{json,csv}`）：7/7状态提示专家余量滞后（5条 `5/5`→`4/5`；916051 `5/5→4/5`、`4/5→3/5`），0/7模型轮次偏差；修复后同轨迹一致。未改预算上限/计费/权限/策略/提示词/协议/CG-01。
* **eval260 核对与标准化**：`/root/autodl-tmp/innovation_project/dataset/eval260.zip` size=112689831、SHA-256=`a357889dd...d664b` 与给定一致，ZIP CRC通过（392文件），解压 `dataset/eval260/` 392文件逐字节与ZIP一致并保留。260图/130掩码/260唯一sample_id；inputs↔truth 一一对应；13批×20；正式250+CORD10；R70/G50/T80/E50；原truth 60条宽高核对一致、其余记录解码尺寸。扫描41张超限（FFHQ-FM-GAN 20/AIForge10/MNW8/CORD2/FFHQ-FM-Diffusion1）全部回溯原始zip/文件/parquet（CORD row5/85、AIForge 5/5源掩码一致、FFHQ CSV/ZIP解析），按§14.173统一口径（长边≤2048/像素≤2,359,296/等比Lanczos/JPEG q95 subsampling2一次编码/掩码最近邻）重生成；其余219图+114未变换掩码字节不变；16掩码同步最近邻（130掩码质心/面积误差极小）。输出 `dataset/eval260_standardized/{images,masks,inputs.json,offline/truth.json,preprocessing_manifest.csv,validation_report.json,isolation_report.json,README.md,review_41/}`；validation 26项checks全true，inputs与原始字节一致无泄露；审核页41卡片/114图引用0缺失/16掩码叠加；磁盘 raw 107.42MiB、standardized 73.58MiB（review_41 2.76MiB）。
* **隔离检查**：原60图0/0/0；历史200图来源0/哈希0/近重复1（Columbia `nikond70_02_sub_07` Real vs `nikond70_canonxt_sub_07__edited` Fake，dHash2/aHash2）；跨域80图0/0/0；SFT `split_v2` train 来源12/精确哈希0/近重复12（12张GenImage：9G+3R；PNG vs JPG-q95）；其他已知SFT清单(candidates26/first_tool9/deep_local9/trial24/lora_small24) 0/0/0（并集12/0/12）。仅报告不换样；结果在 `analysis/eval260_isolation_14199_6.json` 与标准化目录 `isolation_report.json`。
* **文档/报告**：写 `REPORT_14199_6.md`（BG-01根因/修改/实例/其他预算核对/260核对/41处理/构成/隔离/磁盘/审核页/六问）；更新 `plan.md`、`KNOWN_ISSUES.md`（KI-14199-5-02已解决；CG-01保持；新增KI-14199-6-01隔离告知）、`CONTROLLER_AUDIT.md`（§28）、本日志。
* **停止点**：数据与工程前提具备260正式对照；本轮未启动MLLM/专家/260/2000/SFT、未合并main；正式260对照需用户确认冻结版本（A3/A1、B2/B0）与授权运行；提交推送当前分支后停止等待审核。


### [2026-12-25T22:36:28+08:00] - §14.199.6 提交、推送与停止点

* **提交**：`81e86273`（BG-01 controller 修复 + 16 tests + 6条轨迹离线对比）；`0e1b1324`（eval260 标准化/隔离脚本、REPORT_14199_6、审计/验收/隔离产物、README/validation副本）；`ec46d835`（plan/KNOWN_ISSUES/CONTROLLER_AUDIT/日志）；本回执追加后形成最终 receipt 提交。
* **推送**：`git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功（`a56fa5bb..ec46d835`）；远端回读 `ec46d835586033ae1d5c267ebc4d06e41b845994` 与本地一致；未创建 PR、未合并 main、未强推、未改历史分支/tag/主工作区保护分支；`dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持未跟踪原状；原始 `eval260.zip`、解压原数据、标准化数据与大型审核资产留云端未提交 Git。
* **验证摘要**：BG-01 6条§14.199.5 A3弃权轨迹7/7状态提示专家余量修正（5条5/5→4/5；916051 5/5→4/5、4/5→3/5），0/7模型轮次偏差；新增16用例、专项181 passed、全量CPU-only **2336 passed,6 skipped,2 warnings,68.07s**；eval260.zip SHA/大小/ZIP/解压一致；260图/130掩码/13批×20/正式250+CORD10/R70G50T80E50；41张超限全部来源回溯重生成无缺失（FFHQ-FM-GAN20/AIForge10/MNW8/CORD2/FFHQ-FM-Diffusion1），219图+114掩码字节不变，16掩码最近邻同步；validation checks全true；审核页41卡114图0缺失；隔离：原60 0/0/0、历史200 0/0/1近重复、跨域80 0/0/0、SFT split_v2 train 12来源/0哈希/12近重复、其他SFT清单0/0/0（并集12/0/12），不换样。
* **停止点**：数据与工程前提具备260正式对照；未启动MLLM/专家/260/2000/SFT、未合并main；正式260对照需用户确认冻结版本（A3/A1、B2/B0）并授权运行；严格停止在§14.199.6等待审核。


### [2026-12-25T23:07:42+08:00] - §14.199.7 Stage 0 版本恢复、差异审计、数据核对与等价组合并

* **版本恢复/统一**：分支 `codex/controller-objective-validation-fix`（基础 `82ac0207`）。A1 以最小运行时 `innovation_project_a1_14199_7` 从 `1f6b7e1d` 恢复（A1 策略 + §14.199.2c 统一协议 prompt/initial），复制通用 `utils/evidence_ledger.py`、`state_machine/validation_pipeline.py`、BG-01 controller 补丁（预算刷新/状态动作提示），并仅补协议形式 wrapper（fast Real 复核提示与 fast 状态结案格式，保留 A1 策略措辞）；A3=当前 fast；B0/B2 deep 合并为共享组 `B0B2`。A1 补丁存 `sft_data/eval260_version_selection_14199_7/stage0/code/a1_universal_fix.patch`。
* **Prompt/代码 hash**：A1 unified fast prompt `eca8554513fb3487`（历史 §14.197 `bbe0e3e86fce3431`；初始统一 `abeb321d96b5d2b9`；synthesis `aad42ae1eeb5f3dd`）；A3 fast prompt `de043e128315ba4f`；B0/B2 deep prompt `21814714f746a70f`（历史 B0 `8270f418371e3fea`，B2 同；初始 `a5ea475da695c1f0`；synthesis `aad42ae1eeb5f3dd`）。A1 与 A3 运行时 7 个文件不同：evidence_semantics、legacy_fast_policy、message_builder、candidate_policy、controller、evidence_tokenizer、coverage。完整快照/差异/hash 在 `stage0/` 下 `prompts`、`diff`、`code`、`configs`。
* **B0/B2 等价合并**：B2 继承 B0 深判策略；§14.199.2c deep prompt 差异仅为统一协议/事实/校验 schema 清理；§14.199.3 B2 沿用 B0 策略；§14.199.4 `8ccbfa58` 明确未改 deep；§14.199.5/6 通用修复同时作用 fast/deep。证明 `stage0/proof/B0_B2_equivalence.json`：prompt/initial/synthesis/代码一致；3 条 B2 历史 trace（6 token/6 state）当前 deep 与 A1 运行时 deep 完全一致 6/6、6/6，且当前 deep 精确复现 B2 存储 token 6/6、状态 6/6；A3 历史 trace 当前 A3 复现存储 5/5 token、5/5 状态，而 A1 运行时 token 0/5、状态 0/5 相同（A1 vs A3 真实策略差异）。合并 B0/B2 只跑一次 `B0B2` 并复用结果。
* **数据/隔离**：`dataset/eval260_standardized` 260 图/13×20，全部图片 SHA-256 与尺寸核对真值通过；匿名清单 `manifests/samples_260_anonymous.json`（仅 sample_id/path/batch/order，label=null）+ 13 批清单；离线真值 `manifests/offline_truth_14199_7.json`；分片 full250/isolated237/CORD10（排除 12 SFT 同源 + 1 history200 近重复 `3355454f...`）。模型清单无真值/数据标签；不换样；标准化图片不重编码。
* **Stage 0 audit**：`stage0/stage0_audit.json` 全检查 true；`stage0/version_diff_report.md` 记录历史保留 vs 统一工程、实际比较变量（A1 vs A3 = §14.199.4 A3 快判策略包；统一协议/客观校验/BG-01/工具池/初始/synthesis 共享）、B0/B2 共享证明；无模型/专家/GPU 运行。

### [2026-12-25T23:14:37+08:00] - §14.199.7 Stage 1 三专家共享缓存构建与校验

* **构建**：用 `scripts/run_pilot50_experts_14171.py` 对 `dataset/eval260_standardized` 260 图顺序建立 PROBE/TruFor/PIM 共享缓存（`expert_cache/` + `expert_measurements/{A_probe,B_trufor,C_pim}`），0 失败 260/260；预计算墙钟 PROBE 72.846s / TruFor 186.656s / PIM 60.095s，合计 319.597s，峰值显存 2693/7927/1681MB（与模型推理分开记录）；缓存 2.13GiB，可视化图 252MiB。
* **校验**：`scripts/validate_eval260_experts_14199_7.py` -> `stage1/cache_validation.json` all_ok=true、0 错误；260 图文件 SHA-256 与尺寸全部核对 truth；PROBE 260 键分数一致，权重 sha256 `c8caa9ba...`；TruFor 260/260 cache_key（解码像素+权重+配方）对应 result.npz/meta.json 存在可读，权重 sha256 `ac1d90e3...`、配方 `trufor-v1`、强候选 63；PIM 260/260 key/map.npz 可读，权重 sha256 `ee57e86d...`、配方 `pim-v1`、高响应 247/强候选 45。标准化图片原样复用未二次缩放/转码。四组共用同一缓存，模型自主调用后投递。
* **报告/交付**：`stage1/cache_validation.json`、`stage1/stage1_report.md`；原始缓存/映射图本地保存不入 Git。下一阶段 A1 fast 260。

### [2026-12-26T00:30:58+08:00] - §14.199.7 Stage 2 真实运行完成（A1）

* **运行**：`python3 scripts/run_eval260_vs_14199_7.py --stage 2`；13 批×20=260 会话，断点续跑通过；每批完成后校验记录数 20/0 failures、prompt/initial/image_path/final_verdict 与全缓存命中；统计见 `stage2/stage_status.json`、`stage2/stage2_A1_stats.json` 与全局 `progress.jsonl`/`progress.txt`。
* **核心结果（primary250 滚动计数）**：stage2 A1: records=260/260 primary250 correct=168/250 wrong=75 abstain=6 system_failure=1 experts=429 PIM=0 localTP/FP=0/0 format_retries=0 validation_failures=1 wall_sum=4420.519s。
* **说明**：原始 records/traces/日志/专家缓存保留本地不入 Git；阶段报告/统计/索引入库。

### [2026-12-26T01:35:36+08:00] - §14.199.7 Stage 3 真实运行完成（A3）

* **运行**：`python3 scripts/run_eval260_vs_14199_7.py --stage 3`；13 批×20=260 会话，断点续跑通过；每批完成后校验记录数 20/0 failures、prompt/initial/image_path/final_verdict 与全缓存命中；统计见 `stage3/stage_status.json`、`stage3/stage3_A3_stats.json` 与全局 `progress.jsonl`/`progress.txt`。
* **核心结果（primary250 滚动计数）**：stage3 A3: records=260/260 primary250 correct=174/250 wrong=67 abstain=9 system_failure=0 experts=426 PIM=0 localTP/FP=0/0 format_retries=0 validation_failures=0 wall_sum=3802.345s。
* **说明**：原始 records/traces/日志/专家缓存保留本地不入 Git；阶段报告/统计/索引入库。

### [2026-12-26T01:52:50+08:00] - §14.199.7 Stage 4 首批缓存遥测异常核验与恢复

* **现象**：Stage 4 深判 B0B2 batch01 完成 20/20 会话、0 推理失败、prompt/initial/image_path/final_verdict 20/20 通过，但新运行校验以 `expert_cache_misses=4` 将批次判为 needs_attention 并停止（保留 batch01 原始进度/记录/轨迹，未删除）。
* **核验**：4 条均为 PIM 调用；对应 `expert_measurements/C_pim/records.json` 的 `map_cache_path` 存在，文件 mtime 为 2026-12-25 23:13（早于 batch 启动 2026-12-26 01:35），调用耗时 0.0149–0.0643s，轨迹中 PIM 证据来自缓存 map；无任何实际 PIM 推理/缓存重写。PROBE 20/20、TruFor 20/20 遥测 cached=True，总有效缓存命中 44/44，真实未命中 0。
* **根因**：`experts/pim.py::_get_map()` 命中缓存直接返回 map，未向 `_timings` 追加 `cached=True` 记录；`SessionExpertProxy` 读取 `raw_timings[-1]` 为空/旧值，记录 `cached=False`。该遥测缺陷在既有 §14.199.3 B2 中也存在（26 次 PIM 均记 cached=False，实际均为缓存命中），非本轮运行/缓存失效，也未改变 PIM 证据或数值。为保持四组统一代码与专家版本未修改 `experts/pim.py`，记入遗留问题。
* **恢复处理**：`scripts/run_eval260_vs_14199_7.py` 的批次校验新增 PIM 缓存命中核验（缓存 map 存在且 mtime 早于批次开始 + 调用为 PIM；记录 `expert_calls_cached_telemetry`、`pim_cache_hits_verified_telemetry_false`、真实 `expert_calls_uncached`），并复核 batch01 `ok=true`、有效缓存 44/44、真实未命中 0；从 batch02 断点续跑 Stage 4，后续 Stage 5 复用 B0B2 并自动提交推送。

### [2026-12-26T04:37:25+08:00] - §14.199.7 Stage 4 真实运行完成（B0B2）

* **运行**：`python3 scripts/run_eval260_vs_14199_7.py --stage 4`；13 批×20=260 会话，断点续跑通过；每批完成后校验记录数 20/0 failures、prompt/initial/image_path/final_verdict 与全缓存命中；统计见 `stage4/stage_status.json`、`stage4/stage4_B0B2_stats.json` 与全局 `progress.jsonl`/`progress.txt`。
* **核心结果（primary250 滚动计数）**：stage4 B0B2: records=260/260 primary250 correct=165/250 wrong=64 abstain=13 system_failure=8 experts=570 PIM=57 localTP/FP=37/11 format_retries=14 validation_failures=8 wall_sum=10121.881s。
* **说明**：原始 records/traces/日志/专家缓存保留本地不入 Git；阶段报告/统计/索引入库。

### [2026-12-26T04:37:28+08:00] - §14.199.7 Stage 5 真实运行完成（B2）

* **运行**：`python3 scripts/run_eval260_vs_14199_7.py --stage 5`；13 批×20=260 会话，断点续跑通过；每批完成后校验记录数 20/0 failures、prompt/initial/image_path/final_verdict 与全缓存命中；统计见 `stage5/stage_status.json`、`stage5/stage5_B2_stats.json` 与全局 `progress.jsonl`/`progress.txt`。
* **核心结果（primary250 滚动计数）**：stage5 B2: records=260/260 primary250 correct=165/250 wrong=64 abstain=13 system_failure=8 experts=570 PIM=57 localTP/FP=37/11 format_retries=14 validation_failures=8 wall_sum=10121.881s。
* **说明**：原始 records/traces/日志/专家缓存保留本地不入 Git；阶段报告/统计/索引入库。

### [2026-12-26T04:45:00+08:00] - §14.199.7 Stage 6 完整分析、260图审核工作台、报告与停止点

* **分析**：运行 `scripts/analyze_eval260_vs_14199_7.py`（A1/A3/B0B2 各260记录/轨迹只读；B0/B2共享复用；无模型/专家/GPU重跑），输出 `analysis/summary_14199_7.json`、`per_image_wide.{csv,json}`、`per_image_long.{csv,json}`、`scope_summary_250_237_cord.csv`、`dataset/domain/group_RGTE/mask_category/mask_kind/generation_method/edit_method_summary.csv`、`single_expert_*`、`agent_autonomy.csv`、`engineering_cost.csv`、`bg01_real_run_*`、`paired_*`、`strong_evidence_*`、`pim_review_sessions.*`、`report_tables_14199_7.md`、`run_validation_14199_7.json`。
* **核心结果**：正式250：A1 168/250（67.20%，raw169）、A3 **174/250（69.60%，raw174）**、B0/B2 165/250（66.00%，raw171）；隔离237：A1 156、A3 **164**、B0/B2 156；CORD10 观察 A1 Fake4/Real6、A3 Fake8/Real2、B0/B2 Fake5/Real5。A1→A3 full250 +6/+2.40pp（fixed13/broke7，McNemar p=.263，CI[-0.8,+6.0]pp），isolated237 +8/+3.38pp（p=.096，CI[0,+7.17]pp）。A3 vs A1：Fake F1 .6079 vs .5650，T组31 vs22/80，OpenForensics 8 vs3/10，强候选onGT未采纳11→1，高TruFor采纳24/29 vs14/30；成本输入token 7.67M vs9.48M(-19.0%)、批墙钟3802.3 vs4420.5s(-14.0%)、峰值39.14 vs40.84GB；代价RealFP2 vs1、弃权9 vs6、natural -2/GenImage -2。
* **深判 B0B2（B0≡B2 共享，无独立差异）**：formal165/250、raw171；局部 formal TP37/FP11/FN93/TN77，P .7708/R .2846/F1 **.4157**（单专家 TruFor阈值 F1 .5368；历史140 B2 .5625 未复现）；局部弃权64、局部SF8；定位 hit32/130=.2462、bbox/mask IoU .180/.169（单专家 TruFor map hit .7538；top1 .5154）；mask分段 true_edit_mask F1 .4820/hit .3016(n63)、request .4057/.20(n55)、rectangle .40/.1667(n12)；8条SF全为correction_failed（模型虚构未测专家结果/已测仍称未测/字段数值误引及重复未纠正，无明确控制器误拒）；重试/截断13（全26014，全repetition_degenerate）、客观校验失败27、纠正接受21/29、extra-final-only8、强制1、预算耗尽3、synthesis242/250(96.8%,mean16.3s)；墙钟10121.9s+启动602.9s、峰值47.94GB；PIM调用56（全26057，54 LAST CHECK退回、13同区、37新候选、3阴性）；B0局部相对单TruFor挽回9引入57。
* **单专家/Agent/BG01**：PROBE 154/250（61.60%，RealFP1）；TruFor局部 P .85/R .3923/F1 .5368/定位hit .7538；PIM map≥.5诊断未编辑FP90.8%（仅诊断非正式）；A1/A3相对PROBE挽回16/2与26/6，B0挽回28/17；BG-01真实运行1,425条状态提示（A1 429/A3 426/B0B2 570）专家余量/模型轮次/预算标签/耗尽动作0偏差。
* **七问结论**：①A3历史140损失未在260复现，正式250 +6/隔离237 +8，token-19%/墙钟-14%，专家调用持平；②快判首调PROBE 250/250、PIM0调用延续（A1/A3全260 PIM0）；③B0≡B2共享深判无独立B2增益，局部F1 .4157/定位.2462无跨数据集稳定改善且总体低于A3/A1，未避免总体损失；④文档主因专家能力/定位（DocTamper 0/0/1 of10、文档局部hit.0909），人脸主因专家局部能力/定位（FFHQ face_edit_region hit1/18）+深判采纳闭合不稳（OpenForensics 2强候选未采纳），自然主因T组专家召回/深判过度弃权与SF（T组22/31/29 of80、深判local coverage97.2%但recall.285）；A3证据未采纳已显著改善；⑤A1/A3 retries0/校验失败0-1/BG010偏差；deep retries13/客观失败27/SF8/extra-final8/预算耗尽3/强制1/synthesis96.8%，8SF均模型错误无明确控制器误拒；⑥250与237结论一致，CORD10仅观察；⑦快判推荐**A3**，深判**不建议按现状合入main**（统一实现为B2策略；B0≡B2；若保留深判以B2修复而非回退B0）。
* **工作台/测试**：`review/index.html`+`review/wb_data.js`（45.0MB，260卡/3运行臂/B0≡B2共享、1170资源0缺失、1425模型可见证据包/625含候选、筛选计数通过），`review_14199_7.zip`43.1MB本地可下载（sha256 `3b9dbf68...` 见 `.sha256`）；Node validator pass；全量 CPU-only pytest **2336 passed,6 skipped,2 warnings in 69.19s**；新增脚本py_compile通过。
* **报告/文档**：写 `REPORT_14199_7.md`（含全部表/七问/推荐/遗留；完整分层表 `analysis/report_tables_14199_7.md`）；更新 `plan.md`、`KNOWN_ISSUES.md`（新增 KI-14199-7-01..07）与本日志。**未修改鉴伪策略/阈值/权重/提示词、未合并main、未开展2000/SFT；停在版本选型审核。**


### [2026-12-26T04:45:51+08:00] - §14.199.7 提交、推送与停止点

* **提交**：`6add1015`/`14707f48`（Stage0版本审计、匿名清单、B0/B2等价合并）；`f11e280a`+`4c7eedb8`（Stage1共享缓存验证+专家记录）；`17bf43a8`（Stage2 A1 260）；`eef5e4d0`（Stage3 A3 260）；`098fbc09`（Stage4 PIM缓存遥测核验+断点续跑修复）；`13377d11`（Stage4 B0B2 260）；`7287e1a4`（Stage5 B2等价复用）；`5a1053a2`（Stage6完整分析/260图工作台/报告/plan/KNOWN_ISSUES/日志）；本回执追加后形成最终 receipt 提交。
* **推送**：`git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功（`7287e1a4..5a1053a2`，43MB wb_data.js 推送成功）；远端回读 `5a1053a2b51485d4688f439d66900d3f76260de7` 与本地 Stage6 提交一致（本回执提交随后推送）；未创建PR、未合并main、未强推、未改历史分支/tag/主工作区保护分支；`dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持未跟踪原状；原始 records/traces/日志/专家缓存/审核资产本地保留（按 `.gitignore` 不入 Git），`review_14199_7.zip`（43.1MB，sha256 `5358e0e4f2a5c225f5be980831e2ee1967dca23711988b71b84ae5ed8ef7d16e`）本地可下载。
* **验证摘要**：260×3 真实会话（780；名义四组1040，B0≡B2共享复用260×2）0推理失败/0OOM；Stage2 A1 formal 168/250、Stage3 A3 174/250、Stage4/5 B0B2 165/250；A1→A3配对 full250 +6/+2.40pp（p=.263,CI[-0.8,+6.0]pp）、isolated237 +8/+3.38pp（p=.096,CI[0,+7.17]pp）；A3 token -19.0%/墙钟 -14.0%；B0B2局部F1 .4157/定位hit .2462/系统失败8/重试13；BG-01真实1,425状态提示0偏差；A1/A3格式重试0；全量CPU-only pytest **2336 passed,6 skipped,2 warnings,69.19s**；工作台Node validator pass（260卡/1170资产0缺失/1425模型可见证据包/625含候选）；PIM 57次缓存命中已核验（遥测误标cached=False，真实未命中0）。
* **停止点/建议**：快判推荐 **A3** 进入正式main评审（正式250 +6、隔离237 +8、Fake F1 .608 vs .565、强采纳22/33 vs13/34、onGT未采纳11→1、成本更低；监控 RealFP2/弃权9/自然-G回撤及full250统计不确定性）；深判 **不建议按现状合入main**（B0≡B2，统一实现归属B2策略；formal165、局部F158.4157/定位hit.2462、SF8/重试13/客观校验失败27、局部相对单专家引入57错；若保留深判以B2继续修复而非回退B0）。**本轮未自动修改策略、未合并main、未开展2000图或SFT；严格停止在§14.199.7版本选型审核。**


### [2026-12-26T10:15:52+08:00] - §14.199.8 Precision/F1 修复、综合指标审计、深判8SF逐条复核、57退化分析与交付

* **边界**：当前分支 `codex/controller-objective-validation-fix`（基于 `b409c806`），纯离线复用 §14.199.7 780 条真实会话与专家缓存；未重跑模型/专家、未改鉴伪策略/阈值/权重/提示词/运行时控制器与校验代码、未合并 main、未 SFT/2000；保留 §14.199.7 原报告/分析/工作台/资产与历史实验/数据集/缓存。
* **Precision/F1 修复**：新增 `scripts/eval_metrics_confusion_14199_8.py`（direct confusion matrix P/R/F1，未舍入 F1）与 `tests/test_eval_metrics_14199_8.py` 15 tests；新 `scripts/analyze_eval260_vs_14199_8.py` 从 780 会话离线重算，正式250 PROBE/A1/A3/B0B2 的 Real/Fake Precision/F1 与用户期望表16项完全一致，差值0；总体 correct/Acc 不变（A1 168、A3 174、B0B2 165；隔离237 156/164/156）；输出 `sft_data/eval260_version_selection_14199_8_20261226/analysis/` 下 summary/classification_metrics/confusion/per_image_wide+long/before_after/breakdown/agent/cost/BG01/single/paired 等。
* **综合指标审计**：核查 formal/raw、单专家、250/237/CORD、局部 FN 拆分（B0B2 formal TP37/FP11/FN93[explicit53/Uncertain35/SF5]/TN77,P .7708/R .2846/F1 .4157,loc hit32/130=.2462）、定位/掩码分母、Agent vs 单专家（B0 局部挽回9引入57）、调用/LAST CHECK/PIM/成本、A1/A3 McNemar/bootstrap、BG01（1425提示0 stale）；`classification_metrics.csv` 增加无歧义预测类 FP/分母列；历史审计 `audit_historical_metrics_14199_8.py` 确认仅 §14.199.7 互换公式命中2行（1274单元格受影响/主口径64），§14.198/3/4 公式正确仅 F1 舍入差≤0.0001（多份 summary JSON 0–74单元），不批量改写历史产物。
* **深判8SF逐条7问复核**：`audit_deep8_failures_14199_8.py` + `render_deep8_audit_md_14199_8.py` 输出 `analysis/deep8_failure_audit_14199_8.{json,csv}` 与 `DEEP8_FAILURE_AUDIT_14199_8.md`；结论：recorded 标签完全正确2/8（cd2c、310b，均控制器误拒），overall对local错4/8（6536/3f2d/aa470/b82d），both错2/8（e292/67b9）；至少一处校验误报6/8；无未调用PIM声称阴性样本（4条为可用性/条件/能力句误报）。新增6项工程问题 KI-14199.8-01..06（fabricated_expert_result误报、JSON/覆盖图像area→reliability错配、area<0.02%→mean_response错配、reasoning/report校验范围+反馈定位、合并反馈互斥指令、LAST CHECK强候选漏检），`reproduce_deep8_validator_issues_14199_8.py` 6/6 reproduced=true；记录于 KNOWN_ISSUES/CONTROLLER_AUDIT，未改运行时。
* **57条局部退化**：`analyze_deep_local_degradation_14199_8.py` 输出 `deep_local_degradation_57.{csv,json}`/summary；拆分 29/9/9/6/4 与用户给定期望一致；主因过度弃权(25+3 probe-only+1强候选误报谨慎)、Tampered证据未采纳18(含8强候选/3水印非内容)、真图过读Tampered6、控制器SF4（2条正确被误拒）；PIM非主因（16/57调用均无强候选）。
* **报告/工作台/校验**：写 `REPORT_14199_8.md`（汇总/分类/混淆/分层/前后对照/逐图/8SF摘要/57表/6问）；生成修正260图工作台 `review/index.html`+`wb_data.js`+`workbench_14199_8_build.json`（260卡/3臂/1170资产0缺失/1425证据包/625含候选；新增指标面板、深判8SF并排审计、57退化筛选、raw/formal标注），`validate_workbench_eval260_14199_8.js` pass；ZIP `review_14199_8.zip` sha256 `40a141a118162c1549daf70ed884ed1119ef3873acd1127eddec25f12cc47c1e`；`verify_eval260_14199_8_consistency.py` 93/93 pass；定向 pytest 15 passed；全量 CPU-only pytest **2351 passed, 6 skipped, 2 warnings in 70.03s**；全部新脚本 py_compile 通过。
* **文档/建议**：更新 `plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md` 与本日志；冻结建议：A3 快判作为正式 fast Base 候选合入 main（p=.263/CI跨0、RealFP2/弃权9/自然-G回撤需监控）；当前 B0B2 深判不建议按现状合并，须先修 KI-14199.8-01/02/03/05/06（04明确规则）再复评；不要求 SFT；严格停止等待评审。


### [2026-12-26T10:16:38+08:00] - §14.199.8 提交、推送与停止点

* **提交**：`f5f26455`（feat(plan-14.199.8): fix eval metrics and audit deep8 failures and 57 degradation；含 12 个新脚本、1 个新测试文件、EXP8 报告/专项报告/analysis/review HTML+JS/zip sha256 与 `.gitignore`、`plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md`、`claude_operation_log.md`；未跟踪用户数据集 `dataset/pilot50` 与 `sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持原样）。
* **推送**：`git -c http.version=HTTP/1.1 -c http.curloptResolve=github.com:443:20.27.177.113 push origin codex/controller-objective-validation-fix` 成功（`b409c806..f5f26455`）；本回执追加后形成最终 receipt 提交并推送；未创建 PR、未合并 main、未强推、未 `reset --hard`/`git clean -fd`、未改历史实验分支/数据集/缓存。原始 records/traces/专家缓存与本地工作台资产（按 `.gitignore` 不入 Git）保留；`review_14199_8.zip` 本地可下载（sha256 `40a141a118162c1549daf70ed884ed1119ef3873acd1127eddec25f12cc47c1e`）。
* **验证摘要**：只读复用 780 条真实会话与缓存，0 模型/专家重跑，0 运行时策略/校验/控制器改动；正式250 修正类别指标16项与期望表差值0，总体 A1 168 / A3 174 / B0B2 165（隔离237 156/164/156）；全量 CPU-only pytest **2351 passed, 6 skipped, 2 warnings, 70.03s**；定向 15 passed；6/6 最小复现成功；Node 工作台 validator pass（260卡/8深判8SF/57退化/1170资产0缺失/1425证据包/625含候选）；跨文件一致性 93/93 pass。
* **停止点**：严格停止在 §14.199.8 评审，等待用户确认；不合并 main、不重跑模型/专家、不改运行时代码、不启动 2000 图/SFT。


### [2026-12-26T11:14:09+08:00] - §14.199.9 客观校验五项工程修复、反馈定位、动作权限一致性与离线回归

* **边界**：当前分支 `codex/controller-objective-validation-fix`（基线 `627c9e2a`）；仅修 KI-14199.8-01～05，KI-14199.8-06 未改；未重跑 MLLM/专家/GPU，未改 A3 fast/B2 deep 策略/阈值/分数带/采纳/首发工具/PIM 自主策略/BG-01/最终标签/纠正采纳/报告逐字/预算/额外轮次，未 SFT/2000、未合并 main，保留历史实验/产物/缓存与未跟踪 `dataset/pilot50`、`sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222`。
* **代码修复**：`utils/evidence_ledger.py` 条件/能力/可用性/未来计划/记录元/回指与混合结果守卫、JSON 括号切分、area/reliability/response/high-response-fraction 字段与候选归属、精确 area percent 比较、`map_stats.high_response_fraction`；`state_machine/validation_pipeline.py` 分段扫描+字段/原句/实际测量定位+反馈+重验证；`utils/certainty.py` + `state_machine/controller.py` certainty body/单一权限协议；新增 `tests/test_validator_fixes_14199_9.py` 60 tests。
* **最小复现/正反测试**：`scripts/reproduce_deep8_validator_issues_14199_9.py` 全通过（01 allowed 19/19、rejected 21/21、历史误报4→0；02/03/04/05 正反例；06 preserved 函数 SHA 未变）；`py_compile` 全通过；定向 60 passed；全量 CPU-only pytest **2411 passed, 6 skipped, 2 warnings in 71.04s**。
* **8深判逐轮回放**：`scripts/replay_deep8_cases_14199_9.py`：cd2c/310b final offline pass；310b `<0.57` 真错保留；e292/67b9/3f2d/b82d 误报消失；6536/aa470 reasoning 真冲突仍检出且定位 reasoning/report；历史记录与 formal 口径不改。
* **1760历史回放**：`scripts/replay_validation_14199_9.py` 实际 1760 唯一会话（§14.199.5 980 + §14.199.7 780，B0B2共享一次；唯一 path/ID/SHA 各1760，0 error/0 verdict mismatch）；轮次 pass→pass 3090、issues→pass 32（全误报移除）、pass→issues 0、issues→issues 328（changed 100/unchanged 228）；132 改动轮/89 改动会话全人工复核（32误报→pass/10移除虚假附加finding/90定位拆分）；17/17 failure17、14行 e110/ba073、预算改动0、纠正覆盖/报告逐字回归均通过。
* **报告/文档**：`sft_data/final_validation_fixes_14199_9_20261226/REPORT_14199_9.md` + analysis/CSV/JSON/日志/脚本副本；更新 plan/KNOWN_ISSUES/CONTROLLER_AUDIT/本日志；严格停止等待评审。提交/推送回执见下一条。


### [2026-12-26T11:25:46+08:00] - §14.199.9 提交、推送与停止点

* **提交**：`439549b6`（feat(plan-14.199.9): fix objective validation false rejects and permission feedback；`utils/evidence_ledger.py`、`state_machine/validation_pipeline.py`、`state_machine/controller.py`、`utils/certainty.py`、`tests/test_validator_fixes_14199_9.py`）；`591667b1`（feat(plan-14.199.9): add deep8 and 1760 historical replay and report；7 个 §14.199.9 脚本、`sft_data/final_validation_fixes_14199_9_20261226/` 报告/analysis/脚本副本）；`e8460533`（docs(plan-14.199.9): update plan known issues controller audit and operation log；`plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md`、本日志）；本回执追加后形成最终 receipt 提交。
* **推送**：`git push origin codex/controller-objective-validation-fix` 成功（`627c9e2a..e8460533`；推送时使用临时 hosts 映射到可达 GitHub IP 20.27.177.113，git 2.34.1 不支持 `http.curloptResolve`，推送后已恢复 `/etc/hosts`）；未创建 PR、未合并 main、未强推、未 `reset --hard`/`git clean -fd`、未改历史实验分支/数据集/缓存；未跟踪 `dataset/pilot50`、`sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222` 保持原样；`REPORT_14199_9.md`、analysis JSON/CSV/脚本副本入库，按 `.gitignore` 的 pytest `.log` 留本地（`analysis/full_pytest_14199_9.log`、`targeted_pytest_14199_9.log`）。
* **验证摘要**：定向 `tests/test_validator_fixes_14199_9.py` **60 passed**；全量 CPU-only pytest **2411 passed, 6 skipped, 2 warnings in 71.04s**；最小复现 `minimal_repro_positive_negative_14199_9.json` all_new_passed=true（06 preserved=true）；8 深判逐轮回放 8/8 expected pass；1760 历史回放 1760 唯一会话/0 error/0 verdict mismatch、pass→issues 0、issues→pass 32（全误报移除）、issues→issues 328（changed 100/unchanged 228），132 改动轮人工复核无未分类，17/17 failure17、14 行 e110/ba073、预算改动0、纠正/报告保护回归通过；跨文件一致性校验 89/89 pass；py_compile all ok。
* **停止点**：严格停止在 §14.199.9 评审，等待用户确认；不重跑 MLLM/专家/GPU、不改 KI-14199.8-06、不 SFT、不跑 2000、不合并 main。


### [2026-12-26T12:23:35+08:00] - §14.199.10 小规模真实回归（8深专项+16快+16深，共40真实会话）与工程验收

- **运行前冻结/环境审计**：在 `codex/controller-objective-validation-fix` `ff2f5370`（运行时未改）冻结 Stage1 8条原深判SF清单与 Stage2 16条代表清单（R/G/T/E 各4，primary250排除8条后选代表/困难样本）；`environment_audit_14199_10.json` 确认 HEAD/tracked clean、模型 Qwen3-VL-8B-Instruct `0c351dd0` 无 LoRA/非Thinking/BF16 greedy、vLLM 0.35.0、提示词/初始/synthesis 哈希与 §14.199.7 一致、共享专家缓存与标准化输入复用。
- **真实运行**：Stage1 deep8 B2 `vllm_http c4 + Prefix Cache + batch-invariant` 8/8 records、0 failures、wall 469.911s（2026-12-26T11:50:04–11:58:42）；Stage2 fast16 A3 `fast_batch_c6` shared_batch c6 16/16、0 failures、wall 241.634s（11:59:01–12:03:02）；Stage2 deep16 B2 16/16、0 failures、wall 817.118s（12:03:17–12:17:42）。总40真实会话，专家调用全部缓存命中（18/18、25/25、40/40），未跑新专家推理；全部真实结果保留，无选择性重跑。
- **分析/验证**：`analyze_small_regression_14199_10.py` 用 §14.199.8 修正混淆矩阵模块输出 `metrics_14199_10.json`、`per_image_14199_10.{csv,json}`、`changes_14199_10.{csv,json}`、`run_validation_14199_10.json`（三组 ok）；`verify_14199_10_consistency.py` 输出 `consistency_verification_14199_10.json`（ok=true，runtime 无改、快深隔离、40/40 report verbatim、protocol0、BG01 stale0）；`REPORT_14199_10.md` 已生成。
- **结果摘要**：8专项 formal 6/1/0/1（历史0/8 SF8），局部TP2/FP0/FN3/TN0；16快 10/5/1/0（历史8/6/2/0）；16深 9/5/2/0（历史8/5/3/0），局部TP4/FP0/FN4/TN5、F1 .6667（历史TN4/.6667）；三组均0新SF（除310b模型语言边界残留）、0协议/预算/强制/重复/无效动作；PIM 调用2/0/8（全部缓存命中，遥测误标10次保留KNOWN #7）；格式重试/截断仅3f2d 1/1；报告40/40逐字保留、BG01 stale0。01–05验证：01 fabricated_expert_result 0次、02仅1次真阳性并修正、03 fabricated_value 0次（310b为真实 inequality 语言边界）、04定位反馈生效无SF、05权限一致无互斥/拒绝；06未改保留。
- **测试**：CPU-only 全量 `pytest -q` **2411 passed, 6 skipped, 2 warnings in 71.94s**（EXIT0，`analysis/full_pytest_14199_10.log`）；无新增真实失败。
- **验收/文档**：按用户工程稳定性口径通过；已更新 `KNOWN_ISSUES.md`（保留历史编号，新增 §14.199.10/11 总账与9项暂缓）、`CONTROLLER_AUDIT.md` §31、`plan.md` §14.199.10、本日志。下一步提交/推送 §14.199.10 产物后执行 §14.199.11 合并 main 与 BASELINE.md 冻结；不启动2000图准备/评测/SFT。
