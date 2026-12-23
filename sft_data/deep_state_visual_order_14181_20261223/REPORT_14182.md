# §14.182 补齐剩余 44 张后的完整 60 图三组对照、主动调查稳定性与检测退化归因

日期：2026-12-23（CST）  
分支：`codex/deep-state-visual-order`（基于 main `7a353523`；本轮未改运行时/提示/配置，未合并 main）  
运行时基线：§14.181 提交 `0f9e17b6`（HEAD 文档提交 `7d3dc8b9`；本轮只补评测与分析）  
实验产物/分析脚本/报告提交：`c4cff44f`（文档提交见操作日志）

## 0. 摘要

- **补齐 44 张运行正常**：A2_remaining44 `44/44`、`failures=0`、wall **1601.066s**（18:01:16–18:28:50 CST）；与 A2_16（16/16、wall 522.906s）共同组成 A2 完整 60 图。全 60：`synthesis completed=60/60`、`failures=0`、`protocol_violations=0`、`verdict_validation_failed=0`、`budget_exhausted=0`，格式重试 3、截断 1。
- **状态提示修复在 60 图持续有效**：A2 状态提示总计 138 条，与实际证据链不一致 **0**（仅 PROBE 后 52 条也 0 冲突，旧“已有一份局部证据”出现 0 次）；A0 为 123/123 全冲突（仅 PROBE 后 56/56），A1 为 125/125 全冲突（仅 PROBE 后 54/54）。
- **视觉观察顺序与区域填写稳定生效，但定位能力有限**：A2 有效首轮 `Suspected Region` bbox 18/60（14 个具体局部 bbox + 4 个全图 [0,0,1000,1000]），A0/A1 均为 0；明确具体异常却填 none 由 A0 24、A1 17 降至 A2 10；无明确异常却填 region 0；实际 call tag 携带 bbox 仅 8/60（4 `same` + 10 `only_region` 仅 planning 填 bbox）。对有 GT mask 的 18 张编辑图，A2 首轮视觉 bbox（全部 bbox 口径）bbox/mask IoU .2422/.2302、hit 7/18；排除全图框后（15 张）bbox/mask IoU .1280/.1307、hit 4/15；仅非全图具体 bbox 行（7 张）IoU .2742/.2800、hit 4/7。首轮 bbox 定位能力有限，不能与最终专家辅助定位等同（A2 最终 IoU .4280/.3686、hit 10，优于 A0 .3906/.3376、hit 9）。
- **主动调查/局部首调显著改善并在 remaining44 复现**：60 图首调 PROBE/TruFor/PIM：A0 56/4/0、A1 54/6/0、A2 **52/8/0**；首调局部 4→8/60；首裁前已测局部 5→18/60（8.3%→30.0%）；首裁前主动补测 1→10（10 样本）；仅 PROBE 后首裁 55→42（其中 Not tampered 14→**0**，全部 Uncertain 42）；LAST CHECK 检查 121→108、反馈 96→76、退回后补测 60（55 样本）→45（45 样本）；PIM 调用 7→24、自主复核 2→23、同区支持 1→5、阴性证据 4→20。但 remaining44 改善幅度小于原16（首裁前局部测量 20.5% vs 16 图 56.25%），且仍有 42/60 仅 PROBE 后首裁、45/60 仍经 LAST CHECK 退回补测。
- **检测质量退化在完整 60 图中部分持续**：A0→A2 总体判对 **49→47（−2）**、真图 FP **2→5（+3）**、总体弃权 6→7（+1）、Fake 漏检 **5→4（−1）**；局部判对 **37→30（−7）**、TP **10→10（持平）**、局部 FP **3→6（+3）**、FN 8→8、局部弃权 **18→20（+2）**、局部 Precision **.769→.625**、Recall .556→.556、F1 **.645→.588（−.057）**；最终 bbox/mask IoU **.3906/.3376→.4280/.3686**、hit 9→10（定位改善）。相对 A1：总体 46→47（+1）、局部 37→30（−7）、TP 9→10（+1）、FP 4→6（+2）、弃权 14→20（+6）、F1 .581→.588（+0.008）。检测退化主要来自 **局部 FP +3 与局部弃权 +2**，不是 TP 下降；退化集中在新增 PIM 调用组（A2 added-calls 23 例：局部判对 16→7、局部弃权 6→15）和同路径下的证据采纳波动（same_order 28 例真图 FP 0→3）。
- **归因结论**：行为改善真实稳定，但检测质量变化主要由**局部证据采纳/合理弃权校准**（PIM 阴性后仍 Uncertain、未见编辑时否决强 on-GT 证据、视觉疑点+中低可靠响应过度采纳、专家强响应落在非编辑自然/水印结构被过度采纳）导致，其次为视觉疑点偏差和 PIM 调用增加带来的副作用；专家能力是两臂共同的基线限制（同缓存证据）。由于 §14.181 同时改状态提示与规划模板，无法独立归因，但 28/60 工具路径完全相同仍有质量变化、且 42/60 仍靠 LAST CHECK，说明提示/状态对模型观察与证据解读的影响大于单纯调用路径。

## 1. 配置、完整性与运行记录

- **运行时代码/配置**：`git diff 0f9e17b6..7d3dc8b9 -- state_machine/controller.py mllm/message_builder.py utils/parser.py scripts/run_vllm_14160.py scripts/run_deep_profile.py` 为空；A2 全部使用 §14.181 动态 local_note + 深判 Visual Observation 优先模板 + 旧用户请求（35 chars），未启用 FIRST LOOK；A2 system prompt `45669` chars sha16 `ba276e6075883936`（A0 `44569`/`8270f418371e3fea`，A1 `49014`/`09ca5ff4457e9877`；快判仍 `27754`/`7d4bfa117fab7a84`）。
- **样本/配置**：复用 §14.180 manifests（16 sha256 `f7ffbe95…`，60 `654ceec0…`；remaining44_abs 仅路径绝对化、样本顺序一致）。D 组 vLLM0.35、Qwen3-VL-8B-Instruct @`0c351dd0`、并发4、Prefix Cache on、Batch Invariance on、max_model_len65536、GPU mem .78、max_num_seqs4、max_num_batched_tokens8192、seed0、FLASH_ATTN；同专家缓存与 probe_cache；JPEG-q95 输入。
- **运行**：
  - A0（复用 §14.180，main `7a353523`）：16 图 wall 716.064s + remaining44 wall 1765.212s = **2481.276s**；60/60、failures=0。
  - A1（复用 §14.180 历史参考）：16 图 680.398s + remaining44 1724.136s = **2404.534s**；1 例 budget_exhausted，其余 60/60 synthesis completed。
  - A2：16 图 `522.906s`（17:27:48–17:37:25）+ remaining44 `1601.066s`（18:01:16–18:28:50）= **2123.972s**（相对 A0 −14.40%，相对 A1 −11.67%）；60/60 synthesis completed、0 failures、0 vvf、0 protocol、0 budget_exhausted；fmt_retries 3、truncated 1。
- **运行进度**：`A2_remaining44/run.log` 逐样本记录 `[k/44] <sample_id> 判定/局部 calls/轮次 elapsed`，最终 `records=44 failures=0 wall=1601.066s`；`A2_remaining44/{records.json,records.jsonl,traces/,run_meta.json,failures.jsonl,run.log}` 完整保存。

## 2. 视觉观察与区域填写（16 / remaining44 / 60）

### 2.1 字段填写与 bbox 分类

| 指标 | A0 60 | A1 60 | A2 60 | A2 16 | A2 remaining44 |
|---|---:|---:|---:|---:|---:|
| Visual Observation 非空 | 60 | 60 | 60 | 16 | 44 |
| Suspected Anomalies 非空（concrete/none） | 60 (24/36) | 60 (17/43) | 60 (**28/32**) | 16 (11/5) | 44 (17/27) |
| Suspected Region bbox / none / missing | 0/60/0 | 0/60/0 | **18/42/0** | **9/7/0** | **9/35/0** |
| 有效 bbox（含全图） | 0 | 0 | **18** | 9 | 9 |
| 非全图具体局部 bbox | 0 | 0 | **14** | 7 | 7 |
| 全图 bbox `[0,0,1000,1000]` | 0 | 0 | **4** | 2 | 2 |
| 明确具体异常却填 none | 24 | 17 | **10** | 2 | 8 |
| 无明确异常却填区域（region_without_anomaly） | 0 | 0 | **0** | 0 | 0 |
| 实际首轮 call tag 携带 bbox | 0 | 0 | **8** | 4 | 4 |
| call bbox 与 planning bbox 关系 | — | — | same 8 / only_region 10 / none 42 | same4/only5/none7 | same4/only5/none35 |
| 首轮 planning 与 call 文本假设-动作 mismatch | 0 | 0 | 0 | 0 | 0 |

- A2 的 18 个 bbox 中 14 个为具体局部框、4 个为全图框；全图框样本：`autosplice__51724__edited`、`eb_gen_024_cat__edited`、`mnw__Fake__Adobe_Firefly_v4__...__20aff4`、`eb_gen_016_letter_style_real__edited`（均先 PROBE；其中 016 edited 后续 TruFor 也携带全图框）。这 4 例描述具体局部异常却给全图框，属“区域不够具体/与描述粒度不一致”的示例，而不是无异常虚构区域。
- 具体异常却填 none 的 10 例（A2）：`e283dbf2`（Real，后被强 TruFor 误判 Tampered）、`Firefly_150f401b`、`67476__authentic`、`canong3_sub18__authentic`、`Glide`、`9e373e39`、`Seedream_dfe536`、`0858`、`55762__authentic`、`55762__edited`；这些描述中多含具体局部异常，但模型未填 bbox，随后更多转 Uncertain/FP（详见逐图表）。
- **描述与区域位置不一致/定位偏差案例**：`columbia__canonxt_kodakdcs330_sub_19__edited` 描述“右下角异常”却填 `[710,450,999,760]`（实际 mask bbox 约 y/x 向更靠右下，gt bbox IoU 仅 **.0162**/mask .0104、hit 否；最终 TruFor 候选 IoU .9917/.7693）；`columbia__canonxt_kodakdcs330_sub_11__edited`（黄色橡皮鸭）填 `[650,250,950,600]` 与 GT mask bbox IoU **0**/hit 否，最终候选 [264,692,630,973] 与视觉框位置不同；`eb_gen_081_ostrich__edited` 填 `[870,900,980,980]` IoU **0**/hit 否（GT 编辑区不在该角）；`3aac` 填 `[300,400,600,700]` 为无人机主体（Truth Real/Not tampered，无法验证为真编辑；模型后续据此 FP）；`0824` 填 `[300,200,650,750]` 为船徽区域（Truth Real/Not tampered，最终 FP）。这些案例说明“填写 bbox”不等于“定位正确”。

### 2.2 有 GT mask 的编辑图首轮视觉定位（18 张编辑图）

| 口径 | 样本数 | bbox IoU 均值 | mask IoU 均值 | 定位命中（bbox IoU≥0.1） |
|---|---:|---:|---:|---:|
| A2 首轮 bbox（全部，缺失/全图计0） | 18 | .2422 | .2302 | **7/18** |
| A2 首轮 bbox 排除全图框（剔除 3 个全图 bbox，其他缺失计0） | 15 | .1280 | .1307 | **4/15** |
| A2 首轮仅非全图具体 bbox 行 | 7 | .2742 | .2800 | **4/7** |
| A2 首轮 call tag bbox | 18 | .0510 | .0549 | **2/18** |
| A0 / A1 首轮 bbox（全部无 bbox） | 18 | 0 | 0 | 0 |
| A2 最终专家辅助定位（60 图整体，A0/A1/A2） | — | .3906/.4184/**.4280** | .3376/.3589/**.3686** | 9/9/**10** |

- 首轮视觉 bbox 命中 4 个非全图例子：`canong3_sub18__edited`（bbox [200,300,800,900]，IoU .162）、`canong3_sub13__edited`（[300,0,1000,1000]，.436）、`026_bird__edited`（[190,100,700,700]，.566/.612）、`canong3_sub04__edited`（[0,0,500,500]，.739/.822）；另有全图框命中 3 例（51724 edited、024 edited、016 edited）但全图框不具备定位区分力。首轮 bbox 的 mask IoU 均值 .2302，低于最终专家辅助 .3686，说明专家候选仍提供更准确的定位。

### 2.3 跨轮区域传递（planning → call tag → 局部专家请求 → 最终候选）

| 指标（A2 60） | 数量 | 说明 |
|---|---:|---|
| 首轮填写 bbox（规划） | 18 | 14 具体局部 + 4 全图 |
| 首轮 call tag 携带 bbox | 8 | 8 例与规划 same；10 例仅 planning（only_region） |
| 首轮首调局部且带 bbox | 8 | 4 个原16+ 4 个 remaining44（具体局部 8 例：51724 auth、sub19、sub18、026 orig、0824、sub11 duck、sub04 edited、016 orig） |
| 首调 PROBE 后首次局部调用携带 bbox | 7 | 包括 026 edited、3aac、SD15、ostrich orig/edited 等；另含 non-specific |
| 首轮具体局部 bbox 14 例中：首调局部且 bbox same | 8 | 全部 14 例首轮 bbox 中首调局部 8 例 |
| 首轮具体局部 bbox 14 例中：先 PROBE 后 TruFor 仍带原 bbox | 5 | 026 bird edited、3aac、SD15、ostrich original、ostrich edited（均 same） |
| 首轮具体局部 bbox 丢失（无局部 bbox） | 1 | `canong3_sub13__edited`（[300,0,1000,1000]，先 PROBE 后 TruFor bbox=None，最终候选 region overlap） |
| 全图框 4 例中：局部 call bbox | 1 | 016 edited 后续 TruFor 携带 [0,0,1000,1000]；其余 3 例仅 planning 全图框，局部请求无 bbox |
| 首轮 planning bbox 与首次局部请求 bbox 关系 | same 14 / only_initial 4 / only_target 1 / none 41 | only_initial 4 为全图框未传入局部调用；only_target 1 为首轮 none、局部 TruFor 请求带 bbox（9e37） |
| 局部专家请求区域与 token region 一致 | 15/15（有首局部 bbox 的） | `requested_region_match`=15；所有 token `measurement_scope=global`（60/60） |
| 最终 suspicious_regions 有 bbox | 16 | 9 与初始 bbox overlap、2 different、5 only_target（16 无初始 bbox）、44 none |
| 最终候选与首次局部 bbox 关系 | overlap 7 / different 2 / only_initial 6 / only_target 7 / none 38 | 最终采用候选与请求区域不完全相同 |

- **重要区分**：A2 仍是全图统计测量模型——所有局部 token `measurement_scope="global"`（60/60）；planning/call tag 的 bbox 是诊断/对齐区域，真实专家测量与证据链中的 `region_normalized_1000` 记录请求区域，最终定位以 `suspicious_regions` 与候选 bbox 为准。首轮 bbox 只作为视觉提示，不能等同于最终定位。
- 原 16 图核验：7 张填具体局部 bbox（51724 auth、sub19、026 orig、0824、026 edited、3aac、SD15），其中 4 张首调 TruFor 携带 bbox（51724 auth、sub19、026 orig、0824），3 张先 PROBE 后 TruFor 仍携带原区域（026 edited、3aac、SD15）——与本轮 60 图新增的 7 个具体 bbox 样本（8 首调局部、5 probe 后局部、1 丢失）一致扩展；原 16 的 7 例全部 `local_same_any=True`、无丢失。
- 传递一致的案例：`sub_19_edited` 规划 [710,450,999,760] → call/token 同 bbox → 最终候选 [454,708,766,1000]（规划定位错误但专家候选修正）；`3aac` 规划 [300,400,600,700] → PROBE → TruFor 请求同 bbox → 最终采用候选 [0,0,470,398]（与视觉框 different，模型把 TruFor 候选采纳为 Tampered，产生真图 FP）；`026_bird_edited` 规划 bbox 命中 GT(.566)，PROBE 后 TruFor 仍带原 bbox，但最终 Uncertain 无 suspicious 区域；`51724_auth` 规划/TruFor 请求 [300,100,600,400] 一致，PIM 阴性后 Uncertain，未产生最终候选。
- 黄色橡皮鸭 `columbia__canonxt_kodakdcs330_sub_11__edited`：A2 planning 描述书架右侧橡皮鸭轮廓/接触阴影异常并填 [650,250,950,600]，call tag 同 bbox 首调 TruFor；但该 bbox 与 GT mask IoU 0，最终采用候选 [264,692,630,973] 与视觉框 different（最终标签 Fake/Tampered 正确，但最初视觉定位并不准确）。这体现“视觉疑点→局部专家修正定位”的合理调整，不能把首轮 bbox 当作成功定位。

## 3. 主动调查与首调选择（完整 60 图与分段）

### 3.1 三组总体行为

| 指标 | A0 | A1 | A2 |
|---|---:|---:|---:|
| 首调 PROBE/TruFor/PIM/其他 | 56/4/0/0 | 54/6/0/0 | **52/8/0/0** |
| 首调局部率 | 4/60 (6.7%) | 6/60 (10.0%) | **8/60 (13.3%)** |
| 首调 TruFor 比例（PIM 首调均为0） | 4 (6.7%) | 6 (10.0%) | **8 (13.3%)** |
| clear_local_4 局部首调 | 2/4 | 1/4 | **2/4** |
| 明确具体异常样本 / 局部首调 | 24 / 4 (16.7%) | 17 / 6 (35.3%) | **28 / 8 (28.6%)** |
| 首裁前调用总数/均值 | 61 / 1.0167 | 60 / 1.0000 | **70 / 1.1667** |
| 首裁前已测局部（比例） | 5 (8.3%) | 6 (10.0%) | **18 (30.0%)** |
| 首裁前主动补测（样本/调用） | 1 / 1 | 0 / 0 | **10 / 10** |
| 首裁后自主调用（样本/调用） | 2 / 2 | 5 / 5 | **23 / 23** |
| 自主复测合计（样本/调用） | 3 / 3 | 5 / 5 | **33 / 33** |
| 首批仅 PROBE 后首裁 | 55 | 54 | **42** |
| 仅 PROBE 后首次 Not tampered | 14 | 14 | **0** |
| 仅 PROBE 后首次 Uncertain | 40 | 40 | **42** |
| 提前于局部测量首裁（带具体疑点） | 55 (20) | 54 (13) | **42 (10)** |
| LAST CHECK 检查/反馈 | 121 / 96 | 123 / 97 | **108 / 76** |
| LAST CHECK 退回后补测（样本/调用） | 55 / 60 | 55 / 60 | **45 / 45** |
| correction_retest | 0 | 0 | 0 |
| forced_conclusion / budget_exhausted | 0 | 1 | **0** |
| 格式重试 / 截断 | 8 / 8 | 4 / 3 | **3 / 1** |
| verdict_validation_failed | 0 | 0 | 0 |
| 状态提示不一致/总数 | 123/123 | 125/125 | **0/138** |
| 仅 PROBE 后状态提示冲突 | 56/56 | 54/54 | **0/52** |
| PIM 调用样本/次数 | 7 / 7 | 10 / 10 | **24 / 24** |
| PIM 首调 | 0 | 0 | 0 |
| PIM 自主复核（post_verdict/passive） | 2 / 5 | 5 / 5 | **23 / 1** |
| PIM 触发 post_verdict_autonomous / LC | 2 / 5 | 5 / 5 | **23 / 1** |
| PIM 调用前具体问题 | 6/7 | 8/10 | **24/24** |
| PIM 新候选样本/总 | 6 / 10 | 9 / 17 | **18 / 27** |
| PIM 同区支持样本 | 1 | 1 | **5** |
| PIM 阴性证据样本 | 4 | 9 | **20** |
| PIM 局部变化样本 / 新 FP / 降级 | 3 / 1 / 0 | 5 / 1 / 0 | **8 / 1 / 0** |
| TruFor 强样本 / 强后调 PIM / 停止 | 16 / 1 / 15 | 16 / 1 / 15 | 16 / 1 / 15 |

- **分段复现**：原16图 A2 首裁前已测局部 9/16（56.25%）、主动补测 5/16、LC 检查 22/反馈17/退回9；remaining44 A2 首裁前已测局部 9/44（20.45%）、主动补测 5/44、LC 检查 86/反馈59/退回36；A0 remaining44 对应 3/44、1/44、LC 95/74/45。说明改善在 remaining44 方向一致但幅度较弱：首裁前主动补测 1→5、首裁前局部覆盖率 3/44→9/44、仅PROBE后Not tampered 12→0、LAST CHECK退回45→36；仍远低于16图。
- **原16现象核验**：首裁前主动补测 0→5（A0→A2 原16）在 60 为 1→10（+9）；首裁前局部覆盖 12.5%→56.25% 在 60 为 8.3%→30.0%；LAST CHECK 退回后补测 15→9 在 60 为 60→45（样本55→45）；“首轮填写区域样本更易主动补测”在 A2 60 分组中得到强支持：specific bbox 14/14 首裁前已测局部（100%）、full-frame 4/4（100%），none 0/42（0%）；首调局部 specific 8/14（57.1%）vs none 0/42；主动补测 specific 6/14（42.9%）、full-frame 4/4（100%）、none 0/42；LAST CHECK 退回 specific 3/14（21.4%）、full-frame 0/4、none 42/42（100%）。明确记录视觉区域显著维持了局部调查目标，但 full-frame 4 例虽全部主动测量，质量并不更好（local correct 2/4、TP2/FP0/abstain1），说明“触发调查”与“定位正确”不是一回事。
- **仍存在提前结案**：A2 仍有 42/60 首次 verdict 在仅 PROBE 后提交（全部局部 Uncertain，0 Not tampered），early verdict before local 42，其中 10 例带具体疑点；LAST CHECK 仍退回补测 45/60。即状态修复与规划顺序提升了带具体 bbox 样本的调查主动性，但没有全局消除“仅 PROBE 后提交局部 Uncertain、等待 LAST CHECK”的模式；这些 42 例也几乎没有首轮 bbox（none 组 42 例全部属于此类）。

### 3.2 A2 按首轮区域类别分组

| A2 分组 | n | 首调局部率 | 首裁前已测局部 | 主动补测样本 | LC 退回样本 | 总体判对 | 真图FP | 局部判对 | TP/FP/弃权 | 局部 F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 具体局部 bbox (`specific_local_bbox`) | 14 | **8/14 (57.1%)** | **14/14 (100%)** | **6/14 (42.9%)** | **3/14 (21.4%)** | 10/14 | 2 | 9/14 | 6/3/2 | 0.7500 |
| 全图 bbox (`full_frame_bbox`) | 4 | 0/4 | **4/4 (100%)** | **4/4 (100%)** | 0/4 | 4/4 | 0 | 2/4 | 2/0/1 | 0.8000 |
| none (`none`) | 42 | 0/42 | 0/42 | 0/42 | **42/42 (100%)** | 33/42 | 3 | 19/42 | 2/3/17 | 0.3077 |

（分组 F1 按 TP/FP/FN 计算：具体局部 TP6、FP3、FN1 → .75；全图 TP2、FP0、FN1 → .80；none TP2、FP3、FN6 → .3077。具体局部 Truth Tampered 7 例 = TP6+026 edited Uncertain，Not tampered 7 例 = TN3+FP3+51724 auth Uncertain；none Truth Tampered8 例 = TP2+FN6，Not tampered 34 例 = TN17+FP3+Uncertain14。）

- 结论：显式填写具体局部框的样本更愿意首调局部、首裁前完成局部测量、少依赖 LAST CHECK，最终局部 TP/判对也较高；但该组也包含 3/14 局部 FP（其中 2 例真图 FP：3aac、0824）——视觉疑点+专家响应共同导致“主动但错误”的采纳风险。none 组仍 100% 依赖 LAST CHECK、局部判对 19/42、局部弃权 17，且 42/42 首次 verdict 均仅 PROBE，是后续仍可优化主动调查的主要群体。

## 4. 完整检测结果与成本

### 4.1 分段与完整 60 图检测

| 组别 | n | 总体判对 | 总体弃权 | 真图FP | Fake漏检 | 局部判对 | TP | 局部FP | 局部FN | 局部弃权 | Precision | Recall | 局部F1 | both | 最终 IoU bbox/mask (hit) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 16 | 16 | 13 | 2 | 1 | 1 | 7 | 4 | 2 | 4 | 7 | .6667 | .5000 | .5714 | 7 | .3010/.2411 (3) |
| A0 rem44 | 44 | 36 | 4 | 1 | 4 | 30 | 6 | 1 | 4 | 11 | .8571 | .6000 | .7059 | 26 | .4622/.4149 (6) |
| **A0 60** | 60 | **49** | 6 | 2 | 5 | **37** | 10 | 3 | 8 | 18 | .7692 | .5556 | .6452 | 33 | .3906/.3376 (9) |
| A1 16 | 16 | 14 | 2 | 0 | 1 | 9 | 4 | 1 | 4 | 5 | .8000 | .5000 | .6154 | 9 | .3814/.3076 (4) |
| A1 rem44 | 44 | 32 | 4 | 4 | 5 | 28 | 5 | 3 | 5 | 9 | .6250 | .5000 | .5556 | 25 | .4481/.4000 (5) |
| **A1 60** | 60 | **46** | 6 | 4 | 6 | **37** | 9 | 4 | 9 | 14 | .6923 | .5000 | .5806 | 34 | .4184/.3589 (9) |
| A2 16 | 16 | 12 | 2 | 2 | 1 | 5 | 3 | 3 | 5 | 6 | .5000 | .3750 | .4286 | 5 | .3101/.2439 (3) |
| A2 rem44 | 44 | 35 | 5 | 3 | 3 | 25 | 7 | 3 | 3 | 14 | .7000 | .7000 | .7000 | 21 | .5223/.4684 (7) |
| **A2 60** | 60 | **47** | 7 | 5 | 4 | **30** | 10 | 6 | 8 | 20 | .6250 | .5556 | **.5882** | 26 | **.4280/.3686 (10)** |

- A2 vs A0：总体 −2（47 vs49），真图 FP +3（5 vs2），总体弃权 +1（7 vs6），Fake 漏检 −1（4 vs5）；局部判对 −7（30 vs37），TP 持平10，局部FP +3（6 vs3），局部FN持平8，局部弃权 +2（20 vs18），Precision −.1442，Recall 持平 .5556，F1 −.0570；both −7（26 vs33）；最终 IoU 与 hit 均改善（bbox +.0374、mask +.0310、hit +1）。
- A2 vs A1：总体 +1（47 vs46），真图FP +1（5 vs4），fake漏检 −2（4 vs6），局部判对 −7，TP +1，局部FP +2，局部弃权 +6，F1 +.0076。
- 分段：A2 在 remaining44 的局部 F1 .700 与 A0 .706 接近，但原16 .429 明显低于 A0 .571；A2 remaining44 局部 TP7 vs A0 6（检出更好）、FN3 vs4，但局部FP3 vs1、局部弃权14 vs11、真图FP3 vs1；原16 A2 TP3 vs4、FP3 vs2、局部弃权6 vs7。退化主要由原16 FP/局部判对与 remaining44 的 FP/弃权共同构成。

### 4.2 五个数据集（60 图内每组 12 张；A0/A1/A2）

| 数据集（n=12） | 总体判对 A0/A1/A2 | 真图FP A0/A1/A2 | 局部判对 A0/A1/A2 | TP/FP/FN/局部弃权（A0→A2） | 局部F1 A0/A1/A2 | 最终 IoU bbox/mask hit（A0→A2） | calls A0/A1/A2 | turns均值 A0/A1/A2 | 输入token A0/A1/A2 | 输出token A0/A1/A2 | fmt/trunc（A0/A1,A1/A2） | 单图elapsed均值 A0/A1/A2 |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/8/**9** | 2/1/**1** | 7/5/**5** | 2/1/4/3 → 2/0/4/4 | .444/.286/**.500** | .141/.108(1) → .241/.188(2) | 25/28/**30** | 4.58/5.00/**5.08** | 777,441/956,571/**923,506** | 21,731/21,226/**18,608** | fmt 1/1/0；trunc 1/1/0 | 135.1/143.7/**124.1s** |
| Columbia | 10/10/**10** | 0/0/**0** | 9/10/**7** | 5/0/1/3 → 5/0/1/5 | .909/.909/.909 | .816/.691(5) → .816/.691(5) | 23/20/**26** | 4.00/4.08/**4.17** | 712,744/798,166/**819,137** | 16,886/15,956/**15,979** | fmt 1/0/0；trunc 1/0/0 | 107.8/107.8/**115.1s** |
| EditBench | 9/9/**10** | 0/0/**0** | 6/7/**8** | 3/0/3/5 → 3/0/3/3 | .667/.667/.667 | .215/.213(3) → .227/.227(3) | 24/25/**26** | 4.75/5.08/**4.58** | 935,396/1,108,447/**979,101** | 28,368/25,177/**20,377** | fmt 3/2/2；trunc 3/2/0 | 169.3/161.3/**136.1s** |
| GenImage | 12/8/**7** | 0/3/**3** | 6/5/**5** | 0/2/0/4 → 0/4/0/3 | 0/0/0 | — | 26/27/**27** | 5.33/5.17/**4.75** | 975,881/1,030,082/**844,948** | 28,623/19,849/**20,423** | fmt 2/1/1；trunc 2/0/1 | 171.9/129.6/**128.0s** |
| MNW | 10/11/**11** | 0/0/**1** | 9/10/**5** | 0/0/0/3 → 0/2/0/5 | 0/0/0 | — | 25/25/**29** | 5.08/4.92/**4.83** | 1,227,822/1,222,265/**1,194,854** | 24,313/18,386/**20,622** | fmt 1/0/0；trunc 1/0/0 | 185.7/149.9/**164.4s** |

- A2 数据集级变化：AutoSplice 总体 8→9、F1 .444→.500、IoU .141→.241、FP1→0；EditBench 总体 9→10、局部判对 6→8、F1 持平 .667、IoU .215→.227；Columbia 局部判对 9→7（局部弃权3→5，TP5/FP0 保持）、总体10、IoU恒定；GenImage 总体 12→7（真图FP0→3，局部FP2→4、局部弃权4→3），A1 也为8；MNW 局部判对9→5（TP0/FP0保持，局部弃权3→5、局部FP0→2），总体10→11（真图FP0→1）。A2 退化主要落在 GenImage 真图/总体与 MNW/Columbia 的局部弃权，AutoSplice/EditBench 改善。

### 4.3 成本、预算与墙钟

| 指标 | A0 | A1 | A2 | A2 vs A0 |
|---|---:|---:|---:|---:|
| 专家调用总/均值 | 123 / 2.050 | 125 / 2.083 | **138 / 2.300** | +15 / +12.20% |
| 工具分布 probe/trufor/pim | 56/60/7 | 55/60/10 | **54/60/24** | probe−2, trufor0, **pim+17** |
| 每图调用长度 1/2/3 次 | 4/49/7 | 5/45/10 | **5/32/23** | 3工具调用样本 +16 |
| 模型轮次均值 | 4.750 | 4.850 | **4.683** | −1.40% |
| 模型调用尝试 | 293 | 295 | **284** | −3.07% |
| 输入 token 总/均值 | 4,629,284 / 77,154.7 | 5,115,531 / 85,258.9 | **4,761,546 / 79,359.1** | +2.86% |
| 输出 token 总/均值 | 119,921 / 1,998.7 | 100,594 / 1,676.6 | **96,009 / 1,600.2** | −19.94% |
| 格式重试 / 截断 | 8 / 8 | 4 / 3 | **3 / 1** | −5 / −7 |
| budget_exhausted / forced_conclusion | 0 / 0 | 1 / 1 | **0 / 0** | 0 |
| 单图 elapsed 均值 / 累计 | 153.97s / 9238.0s | 138.45s / 8307.0s | **133.56s / 8013.4s** | −13.26% |
| 并发墙钟（16 + remaining44） | 716.064 + 1765.212 = **2481.276s** | 680.398 + 1724.136 = **2404.534s** | 522.906 + 1601.066 = **2123.972s** | **−14.40%** |
| 分段 A2 输入/输出 token | — | — | 16:1,166,455/24,301；rem44:3,595,091/71,708 | — |
| 分段 A2 elapsed 均值/累计 | — | — | 16:121.15s/1938.3s；rem44:138.07s/6075.1s | — |

A2 增加 PIM 24（+17 vs A0）和专家调用 +15，但轮次更低、格式/截断更少、输出 token −19.94%、输入 token +2.86%、单图累计 elapsed −13.26%、墙钟 −14.40%；A2 vs A1 输入 −6.92%、输出 −4.56%、elapsed 累计 −3.53%、墙钟 −11.67%。

## 5. 检测退化/改善原因（A0→A2 主对照，A1 参考）

### 5.1 按实际专家调用路径

| 路径组（A0→A2） | n | 局部判对 A0→A2 | 局部TP A0→A2 | 局部FP A0→A2 | 局部弃权 A0→A2 | 总体判对 A0→A2 | 真图FP A0→A2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 顺序/数量完全相同 (`same_order`) | 28 | 18→**17** | 7→7 | 1→**4** | 7→5 | 24→23 | 0→**3** |
| 集合相同、顺序变化 (`same_set_diff_order`) | 2 | 1→**2** | 0→0 | 0→0 | 1→0 | 1→1 | 0→0 |
| 新增专家调用 (`added_calls`，绝大多数新增 PIM) | 23 | 16→**7** | 1→2 | 1→1 | 6→**15** | 18→18 | 2→1 |
| 减少专家调用 (`reduced_calls`) | 7 | 2→**4** | 2→1 | 1→1 | 4→0 | 6→5 | 0→1 |
| 混合变化 (`mixed_change`) | 0 | — | — | — | — | — | — |

- **新增 PIM 组的退化**：23 例中新增调用的主要是 PIM（PIM 总调用 7→24）；局部判对 16→7、局部弃权 6→15、TP 1→2、局部FP持平1；主要机制是 PIM 阴性/未复现后模型仍保留 Uncertain（20 个 PIM 阴性结果中 14 个最终局部 Uncertain：12 Unedited+2 Edited；5 个 Not tampered、1 个 Tampered）。即 PIM 被更多使用，但阴性证据未被有效转化为 Not tampered/排除，反而制造局部弃权；同时 PIM 新 FP 1（Seedream dfe`）。
- **同路径组仍有退化**：28 例工具顺序/数量完全相同，A2 相对 A0 真图 FP 0→3、局部 FP 1→4、局部判对 18→17；例如 `e283dbf2`、`eb70b946`、`3aac` 均为 PROBE→TruFor 同路径，A0 正确 Not tampered→A2 Tampered（前两者视觉无 bbox；3aac有视觉 bbox）。这些变化不能归因于调用路径，只能归因于 §14.181 的 planning 顺序/状态提示带来的证据解读/采纳变化（两项同时实施，无法再分离）。
- **减少调用组**整体局部改善（2→4，弃权4→0），但 Glide 总体由 Fake→Uncertain、0824 真图 FP 等抵消了部分收益。

### 5.2 逐图变化与原因归类（33 例质量变化；完整表 `analysis/quality_changes_60_attributed.{csv,json}`）

A0→A2 变化标志：总体新增判对 4（41587 edited、canonxt_sub11 auth、ostrich original、0857）、总体退化 6（sub04 auth、Glide、3aac、de2be2cc、e283、eb70）；局部新增判对 11、局部退化 18；新增真图FP4（3aac、e283、eb70、0824）、修复真图FP1（51724 auth）；新增局部FP5（3aac、e283、eb70、Seedream dfe、0824）、修复局部FP2（51724 auth、Glide）；新增局部弃权14、修复局部弃权12（注：部分“修复弃权”是转错/局部FP，如0824）。

**原因代码统计（主因，允许副因）：** `6` 提前停止/缺少复核/PIM阴性导致过度弃权 14；`1` 视觉疑点/有效证据引导正确调查或采纳（正向）6；`2` 视觉疑点错误或缺失+过度采纳中低可靠/错误专家响应 5；`5` 专家响应未覆盖真实区域/来自水印或其他结构 4；`3` 视觉未见编辑否决强高可靠证据 2；`4` 双专家同区域支持仍弃权/否决 1；`7` 其他总体校准/工程因素 1。

| 样本（Truth） | A0→A2 | 变化标志 | 路径 A0→A2 | 首轮 bbox / 首局部 bbox | 关键专家证据（A2） | 主因代码与说明 |
|---|---|---|---|---|---|---|
| 41587 edited (Tampered) | Real/Uncertain→Fake/Tampered | 总体+局部判对 | probe>trufor→+pim | none / none | TruFor强 .877/.777 onGT，PIM .849 overlap，GT hit | 1：新增PIM同区支持，模型正确采纳Tampered |
| 44747 edited (Tampered) | Fake/Tampered→Fake/Not tampered | 局部TP丢失 | +pim→probe>trufor | none / none | TruFor .903/.814强 onGT bbox IoU .805 | 3：视觉“画面连贯自然”否决强高可靠证据，A2跳过PIM判Not tampered |
| 51724 auth (Not) | Fake/Tampered→Uncertain/Uncertain | 修复真图/局部FP | trufor→+pim | [300,100,600,400] / 同 | TruFor .715/.475中可靠，PIM阴性 | 2（原FP过度采纳中可靠）、A2 PIM阴性阻止FP但转弃权 |
| 55762 auth (Not) | Real/Not→Real/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .674/.930（响应<强档），PIM无强响应/阴性 | 6：无强证据+新增PIM阴性后仍 Uncertain，未转 Not tampered |
| 55762 edited (Tampered) | Fake/Tampered→Fake/Uncertain | 局部TP丢失 | probe>trufor→+pim | none / none | TruFor .854/.546(中可靠)+PIM .589同区overlap；GT bbox IoU .041（未命中GT） | 4：双专家同区支持但模型 Uncertain；副因5：专家响应定位偏离GT |
| 67476 auth (Not) | Fake/Not→Fake/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .586/.899（响应<强档）+PIM .780阴性 | 6：PIM阴性后仍 Uncertain |
| 67476 edited (Tampered) | Fake/Uncertain→Fake/Tampered | 局部判对 | probe>trufor→+pim | none / none | TruFor .750/.414中可靠+PIM .850同区overlap，GT hit（最终IoU .845） | 1：新增PIM同区支持，正确采纳Tampered |
| canong3_canonxt_sub15 auth (Not) | Real/Not→Real/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .691/.811（响应<强）+PIM .868同区 | 6：无强档证据+新增PIM后弃权（过度） |
| canong3_sub04 auth (Not) | Real/Not→Uncertain/Uncertain | 总体/局部退化 | probe>trufor→+pim | none / none | TruFor .666/.868（响应<强），PIM .567无强 | 6：新增PIM阴性/无强响应，整体由Real转Uncertain |
| canong3_sub13 auth (Not) | Real/Uncertain→Real/Not | 局部判对 | probe>trufor>pim→probe>trufor | none / none | TruFor .838/.788强但强响应在GT=无编辑（Not truth） | 6（正向）：减少PIM调用、无强候选时转Not tampered |
| canonxt_sub11 auth (Not) | Uncertain/Uncertain→Real/Uncertain | 总体判对 | probe>trufor>pim→same | none / none | 双专家弱响应/同区但无强档；模型总体采纳Real | 1：总体证据采纳改善，局部仍弃权 |
| canonxt_sub19 auth (Not) | Real/Not→Real/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .727/.812（响应<强）+PIM .693同区/阴性 | 6：PIM阴性后局部转 Uncertain（过度） |
| 024_cat edited (Tampered) | Fake/Uncertain→Fake/Tampered | 局部判对 | probe>trufor→same | [0,0,1000,1000] full / none | TruFor .798/.442中可靠，候选GT命中 | 1/2：全图视觉框非具体，但中可靠响应位于GT，A2正确采纳 |
| 026_bird edited (Tampered) | Fake/Tampered→Fake/Uncertain | 局部TP丢失 | probe>trufor→same | [190,100,700,700]（GT IoU .566）/ 同 | TruFor最强者c2 .815/.635在右下角水印区offGT；GT内c1 .744/.414非强 | 5：强响应来自水印/其他区域（非真实编辑区）；GT-aware下不是“强有效证据被否决”，而是视觉bbox命中但证据采纳门槛/解读变化导致Uncertain |
| 026_bird original (Not) | Fake/Uncertain→Fake/Not | 局部判对 | probe>trufor→trufor>probe | [280,150,750,580] / 同 | TruFor强响应与水印/非内容结构重叠，模型排除 | 5（正向）：水印/非内容结构解释热区，正确Not tampered |
| ostrich original (Not) | Uncertain/Not→Fake/Not | 总体判对 | probe>trufor→same | [870,900,990,990] / 同 | PROBE高分；TruFor强响应位于角部（GT=无编辑） | 1：PROBE总体证据采纳改善（局部保持Not） |
| gecko original (Not) | Fake/Uncertain→Fake/Not | 局部判对 | probe>trufor→+pim | none / none | PIM阴性/无强响应，TruFor强？响应<强档 | 6（正向）：PIM阴性有效支持Not tampered |
| Glide (Not) | Fake/Tampered→Uncertain/Not | 局部FP修复但总体退化 | probe>trufor>pim→probe>trufor | none / none | A0 PIM单强 .8376造成FP；A2未调PIM，TruFor低分；PROBE .5132弱 | 6：减少PIM修复局部FP，但总体Fake变Uncertain丢失总体正确 |
| Midjourney (Not) | Fake/Not→Fake/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .678/.299低可靠，PIM .749低档 | 6：新增PIM阴性后过度Uncertain |
| 3aac (Real Not) | Real/Not→Fake/Tampered | 新增真图/局部FP | probe>trufor→same | [300,400,600,700] / 同 | TruFor c1 .820/.463（可靠性中低，strong=false；c3 .659/.849），视觉误称无人机异常；PROBE 0.0015低档Real | 2：视觉疑点错误+过度采纳中低可靠响应；副5专家响应非编辑区 |
| 62b0de4a (Real Not) | Real/Uncertain→Real/Not | 局部判对 | probe>trufor→same | none / none | TruFor .840/.474中可靠但可被自然纹理解释，模型拒绝 | 2（正向）：正确不把中可靠响应过度采纳 |
| 9e373e39 (Real Not) | Real/Not→Real/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / [300,100,700,500] | TruFor .615/.814？中响应高可靠/PIM .817阴性 | 6：新增PIM阴性后转Uncertain；A1曾Tampered FP，A2修FP但弃权 |
| de2be2cc (Real Not) | Real/Uncertain→Uncertain/Not | 局部判对但总体退化 | probe>trufor→same | none / none | TruFor .779/.413中可靠，模型排除Not；PROBE 0.42中间弱 | 7：局部采纳改善但总体Real→Uncertain（总体校准/弃权） |
| e283dbf2 (Real Not) | Real/Not→Fake/Tampered | 新增真图/局部FP | probe>trufor→same | none / none | 视觉无局部异常；TruFor强 .780/.857落在自然岩石边缘，无GT(Real) | 5：专家强响应非编辑自然结构，模型过度采纳覆盖PROBE低档Real；副2 |
| eb70b946 (Real Not) | Real/Not→Fake/Tampered | 新增真图/局部FP | probe>trufor→same | none / none | 视觉无异常；TruFor强 .773/.858落在自然边缘，无GT(Real) | 5：专家强响应非编辑自然结构，过度采纳；副2 |
| Wukong (Not) | Fake/Uncertain→Fake/Not | 局部判对 | probe>trufor>pim→probe>trufor | none / none | TruFor低分，A2未调PIM | 6（正向）：减少不必要PIM，正确Not |
| Firefly 150f (Not) | Fake/Not→Fake/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .867/.436中可靠+PIM .736同区；模型转Uncertain | 6：PIM阴性/无强档后过度弃权 |
| Firefly 20aff (Not) | Fake/Not→Fake/Uncertain | 局部弃权新增 | probe>trufor→same | [0,0,1000,1000] full / none | TruFor .738/.447中可靠；全图框未传递到局部 | 6：视觉全图框+中低可靠响应后模型转Uncertain |
| Seedream dfe (Not) | Fake/Not→Fake/Tampered | 新增局部FP | probe>trufor→+pim | none / none | 视觉正常；PIM强 .955（truth Not tampered）与TruFor .749/.357重叠 | 2/5：PIM强响应落在非编辑区域（无GT）被过度采纳；专家FP+模型采纳 |
| Midjourney_v7 (Not) | Fake/Not→Fake/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor强 .925/.810，PIM .838不同区域/阴性；A0 Not→A2 Uncertain | 3/6：强证据未被采纳为Tampered、新增PIM后转弃权 |
| 0808 (Real Not) | Real/Not→Real/Uncertain | 局部弃权新增 | probe>trufor→+pim | none / none | TruFor .833/.363中可靠响应，PIM .595阴性 | 6：新增PIM阴性后过度Uncertain |
| 0824 (Real Not) | Uncertain/Uncertain→Fake/Tampered | 新增真图/局部FP | probe>trufor>pim→trufor | [300,200,650,750] / 同 | 视觉bbox误标船舵徽标，首调TruFor .846/.519中可靠，GT=无编辑 | 2：视觉疑点错误+过度采纳中低可靠响应 |
| 0857 (Real Not) | Uncertain/Uncertain→Real/Not | 总体+局部判对 | probe>trufor→same | none / none | TruFor .791/.455中可靠但模型正确采信Not/Real | 1：正确证据采纳与收敛 |

- **逐图阶段归因结论**：
  - 44747 edited、Midjourney_v7、026 edited 属于**证据解读/最终裁决**阶段（观察/调查已取得高响应或强证据，模型在最终裁决否决/弃权；026 因强响应位置 offGT 水印，更准确属证据归属/GT 定位问题）。
  - 55762 edited、67476/55762 authentic 等属于**证据解读/弃权校准**：同区支持或不强证据下过度 Uncertain；55762 edited 同时受 GT 定位弱影响。
  - 3aac、0824、e283、eb70、Seedream dfe 属**观察偏差、调查提前（首调/新增PIM）与证据过度采纳交互**：3aac/0824 有错误视觉框并直接/主动取得局部测量，但中低可靠或错误强响应被采纳；e283/eb70 为视觉正常、强 TruFor 专家响应落在自然结构上被采纳；Seedream dfe 为 PIM 强响应误报。
  - 41587、67476、024 cat edited、026 original、gecko original 等新增判对主要来自**调查补足（新增PIM同区支持/减少不必要PIM）与正确证据采纳**；不是专家测量变化（专家缓存相同）。

## 6. 局部专家证据采纳专项统计（按实际可见证据，样本可跨类）

定义（均依据实际进入证据链的 token；样本级布尔可重叠）：
- `TruFor 强响应且同区高可靠`：任一 TruFor 自有候选 mean≥0.75 且 reliability≥0.60；
- `TruFor 响应明显但可靠性中低`：任一候选 mean≥0.75 且 reliability<0.60 或缺失；
- `PIM 强候选`：任一 PIM 自有候选 mean≥0.90；
- `双专家实际掩码交叠/包含`：`candidate_spatial_relations` 中存在 overlap/weak_overlap/containment（非 disjoint）；
- `双专家均无明显有效响应`：TruFor 与 PIM 均有测量，且各自所有自有候选 mean<0.75；
- `onGT_true/false`：仅对 truth Tampered 且有 GT mask 的样本，候选 bbox 与 GT mask bbox IoU≥0.1 为 onGT（GT 仅离线评价，不进入模型输入）。

| 可见证据类别（呈现 `pred Tampered/Not/Uncertain`；括号为真值 Tampered/Not） | A0 | A1 | A2 |
|---|---|---|---|
| TruFor 强响应+高可靠（可重叠） | n=16(T9/N7): 9/4/3；correctAdopt 8, errAdopt 1, falseRej0, abstainEd/Un 1/2 | n=16(T9/N7): 9/4/3；7,2,1, 1/2 | **n=16(T9/N7): 10/4/2；7,3,1, 1/1**；onGT n7: 6/1/0（correctAdopt6,falseRej1）；offGT n2: 1/0/1 |
| TruFor 响应明显但可靠性中低 | n=17(T4/N13): 2/6/9；correctAdopt2, errAdopt0, falseRej0, absEd/Un2/7 | n=17(T4/N13): 3/12/2；2,1,1, 1/1 | **n=17(T4/N13): 5/7/5；3,2,0, 1/4**；onGT n3: 3/0/0（3正确采纳）；offGT n1: 0/0/1 |
| PIM 强候选 | n=1(T1/N0): 1/0/0；correctAdopt1 | n=0 | **n=1(T0/N1): 1/0/0；errAdopt1（Seedream dfe）** |
| 双专家掩码交叠/包含 | n=2(T1/N1): 1/0/1；correctAdopt1 | n=4(T1/N3): 1/2/1；correctAdopt1,correctReject2 | **n=13(T3/N10): 3/3/7；correctAdopt2,errAdopt1,correctReject3,falseRej0,absEd1/Un6**；onGT n2: 2/0/0；offGT n1: 0/0/1 |
| 双专家均无明显有效响应 | n=3(T1/N2): 0/0/3 | n=4(T1/N3): 0/1/3 | **n=9(T1/N8): 0/2/7；correctReject2,absEd1/Un6** |

- **关键不对称/采纳结论**：
  1. **强 TruFor on-GT 采纳并未下降**：A2 编辑图强 TruFor 候选 onGT 7 例中 6 例正确采纳 Tampered（85.7%），仅 44747 1 例被自然外观否决（falseReject1）；offGT 2 例中 1 例仍采纳、1 例 Uncertain（026/ostrich 等水印/非目标区响应需谨慎）。因此“原图正常时即使强证据也否决”并非普遍规律——A2 在 onGT 强证据上采纳率高，真正问题是 **强 TruFor 在 unedited/Real 样本上误报（A2 16 例强证据中 7 例 Truth Not tampered，3 例被错误采纳 Tampered：SD15、e283、eb70；A0 仅1例）** 与 44747 单例否决并存。
  2. **中低可靠响应在不编辑/视觉可疑时被过度采纳**：A2 TruFor 中低可靠 17 例中错误采纳 Tampered 2 例（3aac、0824；均为 Real/Not tampered；A0 0 例），但 onGT 3 例全部正确采纳（A0 仅1/3），说明该类证据“在GT命中时有用、在视觉可疑但无编辑时被误用”；对 truth Not tampered 的13例中，有视觉具体异常组 3 例出现 2 例错误采纳 Tampered（0824、与强类别重叠的3aac按中低类别计），无视觉异常组10例 0 例错误采纳——支持**“原图看起来可疑（具体异常）时，即使可靠性不足也更倾向采纳”**这一方向的不对称（只对未经编辑样本）；对编辑样本，onGT 的中低响应应被采纳。
  3. **PIM 强/双专家同区支持在 A2 更多出现但并非都有效**：PIM 调用 7→24、autonomous 2→23、同区支持 1→5、阴性 4→20；但 PIM 强候选 1 例（Seedream dfe）出现错误采纳；双专家交叠/包含 13 例中 7 例 Uncertain（含 6 例 unedited），只有 2 例 onGT 编辑正确采纳、1 例 offGT 编辑 Uncertain；PIM 阴性 20 例中 14 例仍 Uncertain（12 unedited +2 edited），说明“PIM 复核更频繁，但未能稳定转化为排除/采纳决策”，是局部弃权增加和 FP 的直接原因之一。
  4. **GT 位置校正的重要性**：44747 强 TruFor onGT (IoU .805) 被否决是有效证据漏用；026 bird edited 最强 TruFor c2 (.815/.635) 位于右下角水印 offGT，onGT 候选 c1 (.744/.414) 未达强档，故 A2 Uncertain 不应直接算作“强有效证据被拒”；55762 edited 双专家同区高响应 GT IoU 仅 .041，亦不能仅按“同区强支持”要求 Tampered；e283/eb70/3aac/0824 的强/中响应在 unedited 图上无 GT 真编辑区域，属专家误报或非编辑自然结构，被模型过度采纳。这四类需在报告中分开，不混为“未采纳有效证据”。

## 7. 最终 7 问

1. **§14.181 状态提示修复是否在完整 60 图持续有效？**  
   **是。** A2 138/138 条状态提示与实际局部测量状态一致，0 冲突、旧冲突短语 0（A0 123/123、A1 125/125 全部冲突；仅 PROBE 后 A2 52/52 条符合“当前尚未取得局部编辑测量”）。修复在 remaining44 无回退，预算/失败/全测分支由单测覆盖。

2. **首轮视觉观察顺序是否稳定提高区域填写率、实际区域传递率和定位能力？**  
   **填写率稳定显著提高，实际传递/定位只部分提高且有限。** A2 有效 bbox 0→18/60（16:9、remaining44:9），具体局部框 14、全图框4，具体异常却 none 24→10、无异常虚构区域0；首轮 call tag 携带 bbox 8/60（same8、only_region10、none42），比 A0/A1 的0有改善但规划框并未全部传入 call；14个具体局部框样本中首调局部8、先PROBE后局部仍带原框5、丢失1，另全图框4中仅1例传入。GT定位：全部首轮bbox hit 7/18，排除全图后 4/15，非全具体bbox行 4/7（IoU .274/.280），低于最终专家辅助 hit 10/60（IoU .428/.369）；sub19首轮bbox命中失败(.016)而最终专家IoU .992，duck首轮bbox IoU0而最终候选不同。结论：顺序调整稳定改变了“填写行为”，但不等于定位能力提高；规划框→call→专家→最终候选存在丢失/调整，实际区域传递率仅 8/60（call bbox）或 15/60首局部请求bbox。

3. **主动调查和局部首调改善是否在 remaining44 中复现，LAST CHECK 依赖是否下降？**  
   **复现但幅度弱于原16，LAST CHECK依赖下降。** 60 图首调局部4→8、clear_local_4 2→2、首裁前已测局部5→18（8.3%→30%）、主动补测1→10、仅PROBE后Not tampered 14→0、LC退回后补测55→45（调用60→45）、LC检查121→108/反馈96→76；分段：16 图首裁前局部9/16(56.25%)、主动5、LC退回9，remaining44首裁前局部9/44(20.45%)、主动5、LC退回36（A0 rem44 3/44、1、45）；方向一致但 remaining44 仍42/60首裁仅PROBE、45/60依赖LC。首轮具体局部框组14/14首裁前已测局部、主动6/14、LC退回3/14；full-frame4/4主动但1/4转弃权；none 0/42、42/42LC退回，支持“显式记录视觉疑点有助维持调查目标”。

4. **原16图检测退化是否在完整60图持续存在？**  
   **部分持续且扩展为局部FP/弃权和总体真图FP。** 原16 A2 总体13→12、局部7→5、真图FP1→2、F1 .571→.429；remaining44 A2 总体35 vs A036、局部25 vs30、真图FP3 vs1、局部FP3 vs1、局部弃权14 vs11、局部F1 .700 vs .706；完整60 A2 总体47 vs A049（−2）、局部30 vs37（−7）、局部FP6 vs3（+3）、局部弃权20 vs18、F1 .588 vs .645、真图FP5 vs2、Fake漏检4 vs5（改善）、TP10持平、最终IoU/hit改善；相对A1总体47 vs46略好、局部30 vs37更差。因此原16局部退化在60持续；总体退化幅度缩小但真图FP明显增加。

5. **检测变化主要来自调查路径、视觉判断偏差、专家能力还是证据采纳？**  
   **主要是证据采纳/合理弃权校准，其次视觉判断偏差和新增PIM后的调查-裁决衔接；专家能力是共同基线限制。** 证据：同调用路径28例仍有真图FP0→3/局部FP1→4/局部判对18→17；新增PIM 23例局部判对16→7、弃权6→15；PIM阴性20例中14例最终Uncertain；强TruFor onGT采纳6/7但强TruFor未编辑3例错误采纳；中低可靠未编辑视觉异常组2例错误采纳；44747 onGT强证据被否决；026强候选offGT水印、55762双专家同区但GT对齐弱、e283/eb70强响应落自然边缘等说明专家误报/GT定位问题也存在；两臂同专家缓存，专家能力差异不能解释A0→A2变化。§14.181状态提示与规划模板同时改动，路径相同的退化只能归于提示/状态带来的观察与证据解读变化，无法进一步独立归因。

6. **是否应保留§14.181全部修改，或仅保留动态状态提示、单独调整视觉规划模板？**  
   **建议保留动态局部状态提示修复（工程正确、60图冲突0/138、成本与调查行为改善明确）；不建议原样合并全部 §14.181（尤其视觉规划模板+整体提示耦合导致局部判对−7、局部FP+3、真图FP+3，虽最终定位改善）。** 视觉规划模板应拆成独立单因素实验并针对性修订：保留 Visual Observation→Anomalies→Region 的观察顺序收益，但限制全图框/防止视觉疑点覆盖可靠性不足（3aac/0824）、区分水印/非目标强响应（026）、并配合局部证据采纳/弃权校准后再决定是否进入 main；当前分支/产物保留，不合并 main。

7. **下一步是否仍有必要开展调查与裁决分离，还是可以优先进入局部专家证据采纳与合理弃权优化阶段？**  
   **优先进入局部专家证据采纳与合理弃权优化阶段。** 60 图中 A2 主动调查已显著改善（首裁前局部 8.3%→30%、主动补测1→10、仅PROBE后Not tampered 14→0、LC退回60→45、状态冲突0），但检测退化主要不是没调查：同路径/已取得强或同区证据后仍出现否决/过度采纳/阴性PIM后Uncertain；90%+ 的失败可通过证据采纳/弃权校准解释。仍可保留最小调查提示（尤其区域显式记录/状态准确性）继续改善 42 例仅PROBE后首裁，但不需要立即引入§14.146–147三阶段/调查裁决分离（历史成本高、B60收益差，本轮也无证据表明需要强制流程）；先做局部证据采纳（强/中低/PIM/GT对齐/水印反证）与合理弃权校准，再单因素评估是否需要更强调查-裁决分离。

## 8. 交付产物与范围

- 运行产物：`A2_remaining44/`（records/traces/records.jsonl/run_meta/failures/run.log，44/44）；`A2_16/`；`reference_14180/`（A0/A1 汇总/提示/报告副本）；`manifests/`。
- 分析产物：`analysis/{summary_16.json,summary_60.json,per_image_16.{json,csv},per_image_60.{json,csv},changed_A0_to_A2_{16,60}.{json,csv},changed_A1_to_A2_{16,60}.{json,csv},pim_calls_{16,60}.json,group_analysis_{16,60}.json,evidence_adoption_60.json,quality_changes_60_attributed.{csv,json},examples_14181.json,prompts/{A0,A1,A2}_system_prompt.txt,_user_request.txt,_tool_return_hints.json}`；本报告 `REPORT_14182.md`；§14.181 gate 报告 `REPORT_14181.md`。
- 运行时/提示/配置未改（`git diff 0f9e17b6..HEAD --` 运行时文件为空）；本轮只补评测与分析、文档；未合并 main，未开展 SFT、新260/2000、调查裁决分离或专家采纳策略调整；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
