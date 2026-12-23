# §14.181 深判局部状态提示冲突修复与视觉观察优先规划顺序（16 图 gate 报告）

> 注：§14.182 已补齐 remaining44 并生成完整60图报告 `REPORT_14182.md`；本文件保留 §14.181 16图gate历史记录与暂停决定。

日期：2026-12-23（CST）  
分支：`codex/deep-state-visual-order`（从 main `7a353523` 新建；本轮未合并 main）  
代码提交：`a79a6506`（动态 local_note + 深判规划顺序 + 测试）、`0f9e17b6`（工具返回后的局部复核说明按剩余局部专家条件化）；实验产物/分析脚本/报告提交：`b13973c6`

> **执行状态**：在 16 图第一阶段 gate 发现**局部检测质量明显退化**（见第 5 节），按用户要求“出现实际运行错误或明显退化时先报告已完成进度及具体原因”**暂停剩余 44 张扩展**，未生成完整 60 图 A0/A1/A2 结果；等待下一步决定是否在 16 图退化情况下继续跑完 remaining44。工程修复本身已生效（状态冲突 0/34，首轮 bbox 0→9，主动补测 0→5）。

## 1. 本轮实现

### 1.1 动态局部测量状态提示（`state_machine/controller.py::_state_note`）
- 旧问题：只要 served 含 `local_manipulation`，deep 就静态拼接“已有一份局部证据……若局部工具尚未尝试且预算允许，先补测……”。即使仅 PROBE 已测（TruFor/PIM 均未测）也会出现与证据链冲突的文字。
- 改为基于 `groups` / `measured_sources` / `failed_sources` / `remaining` / `evidence_chain` 动态生成 deep local_note：
  1. **无局部有效测量**：输出“当前尚未取得局部编辑测量。整图证据可以支持总体真假判断，但不能确认或排除局部编辑。部分局部编辑在视觉上可能没有明显痕迹。请根据尚未解决的局部问题，选择合适的局部专家继续调查。若决定直接结案，应说明为什么现有可用工具无法实质改善判断；未取得有效局部测量时，局部分项只能保持 Uncertain。”；不再出现“已有一份局部证据”“另一位局部专家”“若局部工具尚未尝试且预算允许，先补测”。
  2. **一位局部专家已有效测量、另一位仍可调用**：输出“当前已取得[实际工具名]的局部测量……如果仍存在可能影响判断或定位的具体疑点，考虑使用[剩余工具名]复核；已有证据充分时可以直接结案。”并按剩余工具补充能力说明（TruFor 后 PIM：疑似生成式填补/重绘/移除/替换区域补充定位与复核；PIM 后 TruFor：通用局部异常检测及同区域可靠性分析）。
  3. **全部可用局部专家已测量**：输出“当前可用的局部专家均已完成测量……综合判断局部编辑问题；若证据仍不足，可以保留 Uncertain 并说明具体原因。”不再提示其他局部工具，仍保留全局专家正常调用权限。
  4. **部分失败/全部失败**：明确成功取得哪些工具、哪些失败及仍可用的局部工具；失败明确写“缺失的测量，不能当作阴性证据”，失败记录不计入有效局部测量；全部失败且无可用工具时明确局部测量缺失且局部分项保持 Uncertain。
  5. **预算耗尽/阶段禁止调用**：仅描述已有证据与不确定性，不提示调用不可用工具；`尚可调用（尚未尝试）`改为 `尚未尝试（当前预算耗尽或阶段不允许调用）`，check_text 改为只基于已有测量与缺失结案。
- `check_text` 也按状态动态化（有剩余可调用工具/无剩余/禁止调用三支），不再静态写“第二个测量”；fast 分支保持原样。
- 调用点把 `calls_allowed=(model_turn_count < MAX_MODEL_TURNS and expert_call_count < MAX_EXPERT_CALLS)` 传入 `_state_note`。
- 检查工具返回后拼接的说明：`_deep_local_evidence_note` 的“另一位局部专家……补测”改为仅当 `other_local_available` 存在时出现，否则改为“当前没有其他可调用的局部专家，请结合已有证据判断……若仍有具体疑点……判 Uncertain 并说明原因”；`local_followup_hint` 原有条件（仅其他局部未测/未失败时触发）保留。
- 保留共用规则：总体 verdict 定义、PROBE 强/低档含义、局部合法标签、局部 Tampered→总体 Fake。

### 1.2 深判视觉观察优先的 Structure A 规划模板（`mllm/message_builder.py`）
- 快判保持原 `LEGACY_STRUCTURE_A_BLOCK` 与原 prompt 哈希 `7d4bfa117fab7a84`（27754 chars）。
- 深判单独替换为 `DEEP_STRUCTURE_A_BLOCK`，字段顺序：
  `<planning> -> Visual Observation -> Suspected Anomalies -> Suspected Region -> Tool Target & Hypothesis -> </planning> -> <call_EXPERT_NAME>`
  含首轮仅凭原图观察/后续区分已有证据、具体异常须填对应 0–1000 bbox、多个疑点选最值得调查者、不得为调用局部专家虚构区域、两位局部专家均可首调/无定位疑点可用整图专家；实际 call 标签仍是唯一动作且 bbox 传递机制不变。
- `utils/parser.py` 新增 `Parser.parse_planning_fields()`：按字段标签提取（兼容中英文），不依赖字段顺序；`Parser.parse_planning`/`_scan_top_level`/call bbox 提取本就不依赖 planning 字段顺序。旧版 Region-first 轨迹仍可解析；新 call tag bbox 仍进入 evidence_chain 的 `region_normalized_1000`（新增脚本化端到端测试覆盖）。
- 未改用户请求模板（A2 user_request 与 A0 同为 35 chars 旧请求）；未启用 FIRST LOOK；未恢复 §14.180 提示；未改阈值/采纳标准/标签/LAST CHECK 触发/权重/预算/独立 synthesis/匿名路径/加速。

### 1.3 提示哈希与测试
- 深判 system prompt：A0 `44569` chars sha16 `8270f418371e3fea`；A1（§14.180 历史参考）`49014` chars sha16 `09ca5ff4457e9877`；A2 `45669` chars sha16 `ba276e6075883936`（+1100 chars，主要来自新规划模板字段说明）。
- 快判 prompt 仍 `27754` chars sha16 `7d4bfa117fab7a84`。
- 新增 `tests/test_deep_state_visual_order_14181.py`（9 项：PROBE-only/TruFor-only/PIM-only/both/failed/all-failed/served-subset/budget+stage/深判新模板与快判旧模板不变/新旧 planning 字段解析/call bbox 进入 evidence_chain）；更新旧测试的 deep 哈希与新状态提示断言。
- 全量 `pytest -q` = **2100 passed, 6 skipped, 2 warnings in 84.35s**（2026-12-23 17:39 CST，commit `0f9e17b6` 后）。

## 2. 实验配置（复用 §14.180）

- A0：§14.180 正式 main `7a353523` 16 图真实结果（reference `sft_data/deep_active_investigation_14180_20261223/A0_16`，detached worktree 副本 `/root/autodl-tmp/innovation_project_14180/...`，commit 48f72c0e）。
- A1：§14.180 主动调查提示版本 16 图结果（同上 `A1_16`），仅作历史参考。
- A2：本轮 `0f9e17b6`，相同 D 组配置：vLLM 0.35、Qwen3-VL-8B-Instruct @`0c351dd0`、并发 4、Prefix Cache on、Batch Invariance on、max_model_len 65536、GPU mem .78、max_num_seqs 4、max_num_batched_tokens 8192、seed 0、FLASH_ATTN；同专家缓存 `.../five_dataset_baseline60_20261206/cache`、同 probe_cache；同 `samples_16_original.json`（sha256 `f7ffbe95…`）与顺序。
- A2_16：`records=16`、`failures=0`、wall **522.906s**（17:27:48–17:37:25 CST），仅16图完成；16/16 synthesis completed、0 verdict_validation_failed、0 protocol violations、format_retries 1、truncated 0。

## 3. 第一阶段 16 图 A0/A1/A2 结果

### 3.1 检测质量与定位

| 指标 | A0 main 7a353523 | A1 §14.180 历史参考 | A2 §14.181 | A2 vs A0 |
|---|---:|---:|---:|---:|
| 总体判对 | 13/16 (81.25%) | 14/16 (87.50%) | **12/16 (75.00%)** | −1 |
| 总体弃权 | 2 | 2 | 2 | 0 |
| 真图误报 Real→Fake | 1/4 | 0/4 | **2/4** | +1 |
| 总体错判（非弃权非真值） | 1 | 0 | 2 | +1 |
| 局部判对 | 7/16 (43.75%) | 9/16 (56.25%) | **5/16 (31.25%)** | **−2** |
| 编辑检出 TP | 4/8 | 4/8 | **3/8** | −1 |
| 未编辑局部误报 FP | 2/8 | 1/8 | **3/8** | +1 |
| 编辑漏检/未检出 FN | 4 | 4 | 5 | +1 |
| 局部弃权（编辑/未编辑） | 7 (4/3) | 5 (3/2) | 6 (3/3) | −1 |
| both 总体+局部均对 | 7 | 9 | 5 | −2 |
| 局部 F1 | 0.5714 | 0.6154 | **0.4286** | **−0.1428** |
| bbox IoU / mask IoU 均值（最终专家辅助定位） | 0.3010 / 0.2411 | 0.3814 / 0.3076 | 0.3101 / 0.2439 | +0.009 / +0.003 |
| 最终 IoU hit | 3 | 4 | 3 | 0 |

### 3.2 首轮视觉观察与定位

| 指标 | A0 | A1 | A2 |
|---|---:|---:|---:|
| Visual Observation 非空 | 16 | 16 | 16 |
| Suspected Region 有效 bbox（含 full-frame） | 0 | 0 | **9**（非 full 7，full-frame [0,0,1000,1000] 2） |
| Suspected Region none / missing | 16 / 0 | 16 / 0 | 7 / 0 |
| 明确具体异常却填写 none | 9 | 5 | **2** |
| 具体异常+有效 region（含 full-frame） | 0 | 0 | 9（7 普通 bbox + 2 full-frame） |
| 无异常却填 region（疑似为格式虚构区域） | 0 | 0 | **0** |
| 实际首个 call tag 携带 bbox | 0 | 0 | **4**（4 same；5 only_region；7 none） |
| 首轮 planning region 与首轮 call bbox 关系 | none 16 | none 16 | same 4 / only_region 5 / none 7 |
| 有编辑掩码样本数 | 8 | 8 | 8 |
| 首轮视觉 bbox IoU（bbox 均值 / mask 均值 / hit） | 0 / 0 / 0 | 0 / 0 / 0 | **0.3208 / 0.2967 / 3** |
| 首轮 call bbox IoU（bbox / mask / hit） | 0 / 0 / 0 | 0 / 0 / 0 | 0.0020 / 0.0013 / 0 |
| 文本假设-工具动作 mismatch | 0 | 0 | 0 |

- **首轮实际填写的 bbox**（A2）：`51724__authentic` [300,100,600,400]（call同）→ 首调 TruFor；`sub_19__edited` [710,450,999,760]（call同）→ TruFor；`026_bird__original` [280,150,750,580]（call同）→ TruFor；`0824` [300,200,650,750]（call同）→ TruFor；`026_bird__edited` [190,100,700,700]（call无bbox）→ PROBE；`51724__edited` 与 `024_cat__edited` 为 [0,0,1000,1000] full-frame（call无bbox）→ PROBE；`3aac` [300,400,600,700]（call无bbox）→ PROBE；`SD15` [200,150,800,500]（call无bbox）→ PROBE。
- 首轮 bbox 定位命中 3 个 mask 样本：`51724__edited`（full-frame，bbox IoU .990/mask .952）、`024_cat__edited`（full-frame，.994/.800）、`026_bird__edited`（.566/.612）；但 `sub_19__edited` 的首轮 bbox 仅 IoU .016/mask .010（最终专家候选定位 IoU .992/.769），说明**填了 bbox 不等于定位准确**；5 个填 bbox 但 call tag 无 bbox 的样本首轮 call 定位 hit 0。未出现“无异常却编造 bbox”（region_without_anomaly=0），但有 2 个 full-frame 区域（非具体定位）和 7 个 only_region（call未携带）。

### 3.3 主动调查与状态提示一致性

| 指标 | A0 | A1 | A2 |
|---|---:|---:|---:|
| 首调 PROBE/TruFor/PIM | 14/2/0 | 15/1/0 | **12/4/0** |
| 首调局部专家率 | 2/16 (12.5%) | 1/16 (6.25%) | **4/16 (25.0%)** |
| clear_local_4 局部优先 | 2/4 | 1/4 | 2/4 |
| 解析具体异常样本 / 其中局部首调 | 9 / 2 (22.2%) | 5 / 1 (20.0%) | 11 / 4 (36.4%) |
| 仅 PROBE 后首次 verdict | 14 | 15 | **7** |
| 仅 PROBE 后首次提交 Not tampered | 2 | 4 | **0** |
| 仅 PROBE 后首次提交局部 Uncertain | 12 | 11 | 7 |
| 首裁前调用次数（总/均值） | 16 / 1.000 | 16 / 1.000 | **21 / 1.3125** |
| 首裁前已测局部（比例） | 2 (12.5%) | 1 (6.25%) | **9 (56.25%)** |
| 先于局部测量提交首裁 | 14 | 15 | **7** |
| 其中带具体疑点提前结案 | 8 | 6 | 2 |
| 首裁前主动补测（样本/调用） | 0 / 0 | 0 / 0 | **5 / 5** |
| 首裁后自主调用（样本/调用） | 2 / 2 | 2 / 2 | 4 / 4 |
| 自主复测合计（样本/调用） | 2 / 2 | 2 / 2 | **9 / 9** |
| LAST CHECK 检查 / 反馈 | 26 / 22 | 35 / 27 | **22 / 17** |
| LAST CHECK 退回后补测（样本/调用） | 14 / 15 | 15 / 17 | **9 / 9** |
| forced_conclusion | 0 | 0 | 0 |
| 格式重试 / 截断 | 4 / 4 | 1 / 1 | **1 / 0** |
| verdict_validation_failed | 0 | 0 | 0 |
| 状态提示总数 / 与本地状态不一致次数 | 33 / **33** | 35 / **35** | **34 / 0** |
| 仅 PROBE 后状态提示 / 冲突次数 | 14 / **14** | 15 / **15** | **12 / 0** |
| 旧冲突短语“已有一份局部证据”出现次数 | 33 | 35 | **0** |

- A2 状态提示冲突彻底消除（34/34 条与当前局部测量状态一致；A0/A1 全部旧静态文案均命中冲突）；仅 PROBE 后首裁 14→7、首裁前主动补测 0→5、首裁前局部完成率 12.5%→56.25%、仅 PROBE 提交 Not tampered 2→0、LAST CHECK 检查/反馈/退回后补测均下降，说明两项修改确实推动主动调查。
- 同时 A2 仍出现 7 例“仅 PROBE 后首裁 Uncertain”（都未提交 Not tampered），以及 7 例仍先于局部测量提交首裁；其中带具体疑点提前结案仅 2 例。说明仍有提前结案空间，但较 A0/A1 明显改善。

### 3.4 PIM 复核

| 指标 | A0 | A1 | A2 |
|---|---:|---:|---:|
| PIM 调用样本/次数 | 3 / 3 | 4 / 4 | **5 / 5** |
| PIM 首调 | 0 | 0 | 0 |
| PIM 自主复核（post_verdict_review / passive_review） | 2 / 1 | 2 / 2 | **4 / 1** |
| PIM trigger post_verdict_autonomous / last_check_retest | 2 / 1 | 2 / 2 | 4 / 1 |
| 调用前具体问题 | 3/3 | 3/4 | 5/5 |
| 新候选样本/总数 | 2 / 4 | 3 / 8 | 3 / 7 |
| 同区支持样本 | 1 | 1 | 2 |
| 有效阴性证据样本 | 2 | 3 | 4 |
| 最终引用 PIM | 1 | 1 | 1 |
| PIM 导致局部变化 | 1 | 2 | 1 |
| PIM 新增 FP / 无依据降级 | 0 / 0 | 0 / 0 | 0 / 0 |
| TruFor 强候选样本 | 6 | 6 | 6 |
| 强 TruFor 后调 PIM / 停止 | 1 / 5 | 1 / 5 | **0 / 6** |

### 3.5 成本

| 指标 | A0 | A1 | A2 | A2 vs A0 |
|---|---:|---:|---:|---:|
| 专家调用总/均值 | 33 / 2.0625 | 35 / 2.1875 | 34 / 2.125 | +1 / +0.0625 |
| 模型轮次均值 | 4.5625 | 5.000 | **4.375** | −4.11% |
| 模型调用尝试 | 77 | 81 | 71 | −6 |
| 格式重试 / 截断 | 4 / 4 | 1 / 1 | 1 / 0 | −3 / −4 |
| 输入 token 总/均值 | 1,202,415 / 75,150.9 | 1,404,201 / 87,762.6 | 1,166,455 / 72,903.4 | −2.99% |
| 输出 token 总/均值 | 35,557 / 2,222.3 | 29,842 / 1,865.1 | 24,301 / 1,518.8 | −31.66% |
| 单图 elapsed 均值 | 165.18s | 148.81s | **121.15s** | −26.66% |
| investigation elapsed 均值 | 149.62s | 132.89s | 105.67s | −29.37% |
| synthesis elapsed 均值 | 15.35s | 15.71s | 15.24s | −0.68% |
| wall | 716.064s | 680.398s | **522.906s** | −26.97% |

## 4. 逐图变化与代表案例（16 图）

- **新增局部正确 3**：`autosplice__67476__edited`（A0 Uncertain→A2 Tampered；PIM 同区支持+2个新候选；首次 verdict 前已主动本地调查）；`eb_gen_024_cat__edited`（Uncertain→Tampered；首轮已填 bbox，probe→trufor）；`eb_gen_026_bird__original`（Uncertain→Not tampered；首调 TruFor+bbox，最终局部正确）。
- **新增退化/误报 6 个质量点**：
  - `genimage__Real__3aac7d1b...`（A0 Real/Not→A2 Fake/Tampered，新增真图+局部 FP）：新模板首轮描述无人机边缘/阴影异常并填 [300,400,600,700]，但仍先调 PROBE；后续 TruFor c1 0.820/高响应被模型采纳为 Tampered，覆盖 PROBE 0.0015 低档真实证据。属模型过度采纳中等/局部响应（而非状态/区域工程 bug）。
  - `mnw__Real__0824`（A0 Uncertain/Uncertain，A1 Real/Not→A2 Fake/Tampered，新增真图+局部 FP）：A2 首轮即填 bbox [300,200,650,750] 并首调 TruFor，TruFor c1 响应 0.832/可靠性 0.519 中等，模型将“物体边界/纹理不协调”采纳为 Tampered；A1 曾以 PIM 阴性/直接收敛为 Real/Not。新增视觉优先使首调提前，但模型在中等可靠性下过度判定。
  - `autosplice__44747__edited`（A0 Tampered→A1/A2 Not tampered，局部 TP 丢失）：强 TruFor 0.903/0.814 未调 PIM，模型仍以“原图内容连贯、无具体结构解释”自相矛盾地判 Not tampered（与 §14.180 A1 同源）。
  - `eb_gen_026_bird__edited`（A0 Tampered→A2 Uncertain，局部 TP 丢失）：A2 planning 填 bbox [190,100,700,700]，但 Tool Target 仍选 PROBE；TruFor 响应不足强档，最终 Uncertain；首轮视觉定位 bbox IoU .566 命中但模型未采纳为 Tampered。
  - `autosplice__55762__edited`（A0 Tampered→A2 Uncertain）与 `genimage__Midjourney`（A0 Not tampered→A2 Uncertain）：TruFor/PIM 非强档/低可靠性导致保守弃权增加。
  - `autosplice__51724__authentic`（A0 Fake/Tampered 真图+局部 FP→A2 Uncertain/Uncertain）：首轮 bbox + 首调 TruFor，后续 PIM 阴性，修掉 FP 但总体/局部转弃权，仍不计正确。
- **未变/修复弃权**：`eb_gen_026_bird__original`、`67476`、`024 edited` 已列；`44747__authentic` 等未列出者仅工具/成本变化或结果相同。
- 详细逐图：`analysis/per_image_16.{json,csv}`；A0→A2 变化：`analysis/changed_A0_to_A2_16.{json,csv}`；A1→A2：`analysis/changed_A1_to_A2_16.{json,csv}`；分组：`analysis/group_analysis_16.json`。

## 5. 16 图 gate 判定与暂停原因

- **工程修复正确**：状态提示冲突 34/34 一致（旧冲突 0）；规划新顺序与字段解析兼容旧轨迹；快判 hash 不变；call bbox 传递证据链测试通过；无运行/格式/预算错误（16/16、failures=0、fmt=1、trunc=0、vvf=0、forced=0）。
- **行为改善显著**：首轮有效 bbox 0→9（7 非 full-frame）；具体异常却 none 9→2；首调局部 2→4/16；首裁前主动补测 0→5；首裁前局部已完成 2→9；仅 PROBE 后首裁 14→7；仅 PROBE 后提交 Not tampered 2→0；LAST CHECK 检查 26/35→22，反馈 22/27→17，退回后补测 15/17→9；PIM 3→5 且强 TruFor 后 6/6 停止；成本和耗时明显下降（wall −27%，elapsed −27%，输出 token −32%）。
- **但检测质量退化（gate 失败）**：相对 A0 同环境 16 图，A2 总体判对 13→**12**，真图 FP 1→**2**，局部判对 7→**5**，TP 4→**3**，局部 FP 2→**3**，F1 .5714→**.4286**（−0.1428），最终 IoU hit 3→3；相对 A1 历史参考 14/9 退化为 12/5。新增 2 例真图→Fake/Tampered（3aac、0824），局部 TP 丢失 3 例（44747、026_bird_edited、55762）等。
- **暂停决定**：按指令“若 16 张验证正常……直接继续；出现实际运行错误或明显退化时先报告已完成进度及具体原因”，本轮**未运行 remaining44**，未形成 60 图三组比较；未开展 SFT/260/2000，未合并 main。
- **原因分析**：A0→A2 质量差异主要来自模型对已有局部证据的采纳/弃权波动与视觉优先后首调提前（0824 首调 TruFor 中等可靠性直接 Tampered；3aac 先填视觉异常→PROBE→TruFor c1 过度采纳为 Tampered；44747/026 edited 强/非强证据未采纳），不是状态提示文本冲突或 bbox 传递失效（状态审计与证据链测试均通过）；两项改动同时实施，无法独立归因，但规划顺序使模型更敢描述局部异常并提前调用局部工具，同时放大了强/中等响应下的局部 FP 风险；状态提示修复主要改善行为/长度/一致性，对检测质量本身无直接提升。

## 6. 实际提示/规划/状态消息示例（修改前后）

- 系统提示快照：`analysis/prompts/{A0,A1,A2}_system_prompt.txt`（hash 见表）；首轮请求均 35 chars 旧请求（`analysis/prompts/A2_user_request.txt`）；工具返回提示：`analysis/prompts/{A0,A1,A2}_tool_return_hints.json`。
- 实际案例摘要（完整文本见 `analysis/examples_14181.json`）：
  - **44747_edited**：A0 planning 为 `Suspected Region: none` 开头、首调 PROBE；A2 planning 改为 `Visual Observation... Suspected Anomalies... Suspected Region: none... Tool Target...`（仍选 PROBE，无虚构区域）；A0/A1 POST-PROBE 状态含“已有一份局部证据……另一位局部工具……先补测”，A2 POST-PROBE 明确“当前尚未取得局部编辑测量……未取得有效局部测量时局部分项只能保持 Uncertain”。
  - **67476_edited**：A0 首裁 Uncertain、A1 靠 LAST CHECK 后 PIM 修 Tampered；A2 首裁前主动完成局部流程（PROBE→TruFor→PIM）并正确判 Tampered；A2 状态提示无旧冲突句，首裁前已测局部。
  - **51724_authentic**：A0 无 bbox 且首调 TruFor（误报）；A2 planning 先写镜片反射异常并填 `Suspected Region: [300,100,600,400]`，call tag 同 bbox 首调 TruFor，随后 PIM 阴性证据，最终 Uncertain（修掉真图/局部 FP 但转弃权）。
  - **sub_19_edited**：A0 planning 写明右下角叶片异常但 `Suspected Region: none`、call 无 bbox；A2 planning 先观察后异常再填 `[710,450,999,760]` 且 call 同 bbox，首调 TruFor，最终 Fake/Tampered 正确。
  - **黄色橡皮鸭 `columbia__canonxt_kodakdcs330_sub_11__edited`**（位于 remaining44，A2 未跑因 gate 暂停）：A0/A1 实际 planning 均已能描述橡皮鸭白色轮廓/接触阴影异常但填 `Suspected Region: none`（A1 首调 TruFor 无 bbox、A0 首调 PROBE 无 bbox）；新模板把 Visual Observation/Suspected Anomalies 前置并允许完整物体框选，A2 侧尚未实际运行验证，不能声称已在该例生效。

## 7. 部分回答用户 7 问（基于完成的 16 图 gate；60 图未跑，已注明）

1. **是否彻底消除局部测量状态与实际证据链不一致？** 是（在 16 图与单测范围内）：A2 34/34 状态提示与当时局部测量一致，旧“已有一份局部证据”出现 0 次（A0 33/33、A1 35/35 冲突）；仅 PROBE 后 12 条提示均为“当前尚未取得局部编辑测量”，失败/禁止调用/全部测量分支经回归测试覆盖。remaining44/60 未跑，尚不能外推 60。
2. **新字段顺序是否让模型真正开始填写具体疑点区域，定位是否合理？** 是明显开始填写：有效 bbox 0→9/16（非 full-frame 7），具体异常却 none 9→2，无异常却编造 region 0；但 2 例为 full-frame、5 例仅 planning 填 bbox 而 call tag 未带 bbox，首轮 bbox 定位 hit 3/8 且含 2 个 full-frame；sub19 首轮 bbox 与真实 mask IoU 仅 .016（最终 TruFor 候选 .992），说明填写动作已改变、定位合理性仍有限，不能把“填了 bbox”当作定位正确。
3. **明显局部异常图像是否更多优先调用局部专家？** 16 图中是温和改善：首调局部 2→4/16，首调 PROBE 14→12，clear_local_4 2/4 持平，具体异常样本局部首调 2/9→4/11；但 51724/026 edited 等仍先 PROBE，整体仍 12/16 首选 PROBE，且 4 个带 bbox 的首调局部中 2 例（0824、3aac）产生新真图 FP，行为改变未转化为质量收益。
4. **是否减少仅调 PROBE 提交局部裁决/LAST CHECK 被动补测？** 是显著减少：仅 PROBE 后首裁 14→7，首次仅 PROBE 提交 Not tampered 2→0，仅 PROBE 后 Uncertain 12→7，首裁前主动补测 0→5，首裁前已测局部 2→9/16，LAST CHECK 检查 26→22、反馈22→17、退回补测15→9。但仍有 7 例首裁在仅 PROBE 后发生（其中 7 例 Uncertain），且首裁后自主调用 2→4、自主复测合计9；improvement 明显但尚未消除提前结案。
5. **检测准确率、局部检出、误报、弃权、成本变化？** A0→A2（16 图）：总体判对 13→12（−1），真图FP 1→2（+1），总体弃权 2→2；局部判对 7→5（−2），TP 4→3（−1），局部FP 2→3（+1），局部弃权 7→6（−1），F1 .5714→.4286（−.1428），IoU .301/.241→.310/.244（hit3→3）；成本输入 token −2.99%、输出 −31.66%、elapsed −26.66%、wall −26.97%、轮次 −4.11%、专家调用 33→34、格式重试4→1/截断4→0。即**行为/成本改善但检测质量退化**，这也是暂停剩余44的原因。
6. **如果仍存在提前结案，是否有必要进一步引入历史调查与裁决分离机制？** 16 图仍有 7 例首裁在局部测量前提交（均仅 PROBE，局部 Uncertain），但本轮已把首裁前主动局部测量从 2/16 提升到 9/16、LAST CHECK 退回补测从15降到9；尚不足以证明必须引入三阶段/调查裁决分离（§14.146–147 历史成本高、收益有限），应先查清本次 16 图质量退化与局部采纳问题，再以单因素实验评估是否需要更强分离，而不是直接迁三阶段。
7. **分别评价状态提示修复与规划顺序调整是否值得保留，是否建议合并 main？** 状态提示修复：工程正确、冲突彻底消除、行为与成本改善，**值得保留**；规划顺序调整：明显改善首轮 bbox 填写、主动补测与首调局部，但同时 16 图出现真图/局部 FP 增加与局部 TP 下降，**暂不宜单独作为已验证收益合并**；两者同时实施无法独立归因。综合“本轮暂不合并 main”：建议保留分支与实验记录，不合并 main；若用户决定继续剩余44，需在明确接受局部质量风险/进一步定位原因后执行；本轮停止，不开展 SFT、新260/2000、调查与裁决分离或专家采纳策略调整。

## 8. 产物与范围

- 代码：`state_machine/controller.py`、`mllm/message_builder.py`、`utils/parser.py`、测试 `tests/test_deep_state_visual_order_14181.py` 等；提交 `a79a6506`、`0f9e17b6`。
- 脚本：`scripts/analyze_deep_state_visual_order_14181.py`（三臂 A0/A1/A2 分析、状态审计、首轮视觉/IoU、分组、prompts）、`scripts/capture_14181_prompt_examples.py`。
- 实验产物：`sft_data/deep_state_visual_order_14181_20261223/{A2_16,manifests,reference_14180,analysis}`；`analysis/{summary_16.json,per_image_16.{json,csv},changed_A0_to_A2_16.{json,csv},changed_A1_to_A2_16.{json,csv},pim_calls_16.json,group_analysis_16.json,examples_14181.json,prompts/}`；`REPORT_14181.md`。A0/A1 原始 records/traces 保留于 §14.180 分支提交 `48f72c0e` 与 reference worktree；本目录 `reference_14180/` 保存其 summary/per_image/changed/prompts/REPORT 副本。
- 未运行：A2_remaining44、完整 60 图 A0/A1/A2、SFT、新 260/2000；未合并 main；fast/FIRST LOOK/阈值/采纳/标签/LAST CHECK 触发/权重/预算/evidence_ledger 未改；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改。
