# §14.180 深判主动调查、首调专家选择与 PIM 自主复核迁移及 A0/A1 同环境对照

日期：2026-12-23（CST）  
分支：`codex/deep-active-investigation`（基于最新 main `7a353523`；本轮不合并 main）  
代码/测试提交：`90b12818`；实验产物/分析脚本/本报告提交：`48f72c0e`（文档提交见操作日志）

## 1. 历史机制分析与当前 main 逐项比较

依据 `DEEP_STRATEGY_REVIEW.md`、`plan.md §14.145–§14.155 / §14.168–§14.179` 与历史分支实现/轨迹：

| 历史机制 | 历史证据（要点） | 当前 main（§14.179 基线） | 本轮处理 |
|---|---|---|---|
| §14.145 独立调查状态 | 只读 tracker 无行为收益；后续调查状态/审计工程保留 | 已有 `investigation_state.py`/`investigation_audit.py` 只读状态与事件审计，不强制动作 | **复用不重写**，未引入新控制器/强状态机 |
| §14.146–§14.147 调查/裁决分离、双目标、主动补测 | 三阶段+9轮+`finish_investigation`+全工具强制成本高；B60 48/60 低于 A 53/60 | 单层 deep loop，`MAX_MODEL_TURNS=6`，无阶段切换；首轮仍是旧单目标请求 | 只迁移**双目标表述、每次返回三问、主动继续/自主停止语义**；不迁三阶段/finish_investigation |
| §14.148–§14.149 PIM 必要性 | PIM 有阴性排除、同区弱支持、定位价值，但易重复/无目的；C/D60 PIM 46/60，新候选仅少数采纳（8–10/60） | 已有 PIM 独立证据、空间关系、候选归属、实际掩码覆盖率与工具状态 | 迁移**价值门控与自主复核**：TruFor 强响应+高同区可靠性+定位清晰可直接结束；疑问未解时再考虑 PIM；保留停止权 |
| §14.150–§14.152 首调/具体疑点/区域/停止 | 首调确实改变（原16图 PROBE/TruFor/PIM 15/1/0→7/7/2，clear_local_4 1/4→4/4），但无检测准确率直接收益；宽泛规则致 C60 局部 FP 8/42；C60 主动33/LC61 | 现有首轮请求/提示无首调选择；PROBE 首调占绝大多数 | 迁移**最小首调提示**（视觉观察→具体局部异常填区域并优先局部；通用局部→TruFor；生成式填补/重绘/替换→PIM；无定位疑点/整图来源→PROBE；视觉-区域-动作一致；不虚构）；**不迁移**证据采纳宽松规则/阈值 |
| §14.153–§14.155 早停、局部误报、弃权膨胀、负面结果 | §14.155 严格停止+返回调查+SR 后 D60 总体48、局部30、局部弃权23、格式重试21、强证据采纳42.9% | 保留现有事实审计、LAST CHECK 触发策略、标签定义与预算 | **不迁**严格停止/三阶段返回机制；LAST CHECK 触发/复核逻辑保持原样；局部采纳与合理弃权留到下一阶段 |

## 2. 本轮迁移内容与边界

### 2.1 实际迁移（最小提示）
1. **双目标首轮请求**：新增 `user_requests.py` 的 `DEEP_DUAL_INVESTIGATION_USER_REQUEST`，由 `message_builder.build_messages(request_mode="deep")` 传入真实模型首轮；`utils/logger.py` deep trace 记录同一请求；fast/default 仍用 legacy 请求（fast prompt hash 严格不变）。
2. **每次专家返回后的调查决策**：在 `mllm/message_builder.py` 现有 `JOINT_GUIDANCE`/`DEEP_REPORT_GUIDANCE`/`DEEP_PIM_GUIDANCE`/`DEEP_LOCAL_EXPLANATION_GUIDANCE` 中替换/增补精简提示：分别评估总体与局部目标、已解决/仍存具体疑点/剩余专家价值；可解的重要疑点先主动补测，避免先交不足 verdict 再等 LAST CHECK；无具体疑点可自主停止，不要求所有专家或绝对确定性；第二位局部前说明具体疑点，返回后复用空间关系/候选归属/实际掩码覆盖率/区域响应判断；无 `finish_investigation`、无三阶段、无最低调用次数。
3. **首调选择与视觉-区域-动作一致**：先观察原图；具体局部异常在 `Suspected Anomalies` 说明并在 `Suspected Region` 填写 bbox，优先局部专家；通用局部检查/异常图+可靠性可首调 TruFor；疑似生成式填补/重绘/移除/替换可首调 PIM（TruFor/PIM 均可首调）；无定位局部疑点或主要整图生成可首调 PROBE；已明确描述具体区域异常时不得 `Suspected Region: none`；不虚构视觉疑点；无明显异常不能排除局部编辑；沿用现有专家解耦、能力描述与工具标识。
4. **PIM 自主复核与停止门控**：TruFor 后仅在原图具体疑点未覆盖/定位不清、高响应但同区可靠性不足、疑似生成式填补/重绘/替换、或结果与视觉观察冲突时考虑 PIM；TruFor 高响应+高可靠性+定位明确且足够时可直接完成局部调查；PIM 先返回且弥散/定位不清/可信度不足或仍需通用异常+可靠性时可自主调 TruFor；不强制补齐工具列表。
5. **状态提示精简**：`state_machine/controller.py` 的 `_state_note` 只在 deep 模式补一句“只有该测量能解决具体疑点时才需补测；现有证据足够或该工具无法解决具体疑点时可结案说明”，并在 `check_text` 加入双目标/三问/主动停止提示；未改 LAST CHECK 触发/反馈/退回逻辑，fast 路径未改。
6. **请求模式工程传递**：`request_mode` 默认 `"fast"`，经 `mllm/qwen_client.py`、`qwen3_client.py`、`vllm_client.py`、`inference_runtime.py`、`main.py`、`scripts/run_vllm_14160.py` 传入；deep 跟踪记录使用 deep 首轮请求，fast trace 保持 `FAST_TRACE_INSTRUCTION`。

### 2.2 未改/不迁移
- 未改专家强弱阈值、局部证据采纳标准、标签定义、LAST CHECK 触发策略、模型权重/推理预算、`evidence_ledger.py`、空间证据计算/投递、独立 synthesis/匿名路径/加速。
- 未迁三阶段控制器、`finish_investigation`、§14.155 严格停止/返回调查规则；未开展 SFT、新 260/2000 图。
- FIRST LOOK 保持当前默认配置，快判 prompt/行为不变；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改。
- 本轮只记录不修改的 §14.179 引用校验边界问题（3 条 PIM 0.826→0.90 虚报句仍 `findings=[]`）见 `KNOWN_ISSUES.md §AT.1`。

### 2.3 实际保存的提示与哈希
- 系统提示：`analysis/prompts/A0_system_prompt.txt`（44569 chars，sha16 `8270f418371e3fea`）、`A1_system_prompt.txt`（49014 chars，sha16 `09ca5ff4457e9877`）。
- 首轮请求：`analysis/prompts/A0_user_request.txt`（35 chars，旧 legacy 请求）、`A1_user_request.txt`（1295 chars，双目标请求）。
- 工具返回提示：`analysis/prompts/A0_tool_return_hints.json`、`A1_tool_return_hints.json`。
- fast prompt 哈希保持 `7d4bfa117fab7a84`（27754 chars），由 `tests/test_legacy_fast_policy.py` 锁定。

## 3. 实验配置（A0/A1 同环境）

- **环境**：D 组配置：vLLM 0.35，`Qwen/Qwen3-VL-8B-Instruct` @ `0c351dd0`，concurrency 4，Prefix Cache 开，Batch Invariance 开，max_model_len 65536，GPU memory 0.78，max_num_seqs 4，max_num_batched_tokens 8192，seed 0，FLASH_ATTN；单卡 RTX 4090。
- **A0**：latest main `7a353523`，detached worktree `/root/autodl-tmp/innovation_project_a0_14180`；实际运行要求同输入/同缓存。
- **A1**：当前分支 `90b12818`，工作区 `/root/autodl-tmp/innovation_project`。
- **样本顺序**：16 图复用 §14.146–§14.151 原 16 代表样本（`manifests/samples_16_original.json`，sha256 `f7ffbe95…`）；60 图完整 manifest `manifests/samples_60_original.json`（sha256 `654ceec0…`）；remaining44 为 60 减去 16 的补集（`manifests/samples_remaining44_abs.json`，仅将原相对图像/mask 路径解析到主工作区绝对路径以适配无大数据的 detached A0 worktree，样本 ID/顺序/内容一致；sha256 `edb4e81b…`）。
- **缓存**：专家缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`；PROBE 缓存 `sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json`（覆盖 60）。
- **记录**：`A0_16`、`A1_16`、`A0_remaining44`、`A1_remaining44` 各自 `records.json`、`traces/`、`run_meta.json`、`failures.jsonl`、`run.log`；分析脚本 `scripts/analyze_deep_active_investigation_14180.py` 生成 `analysis/` 下逐图 JSON/CSV、summary、changed、pim_calls、prompts。

## 4. 第一阶段：原 16 图 A0/A1 对照

运行：A0_16 `records=16 failures=0 wall=716.064s`（15:17:39–15:30:27 CST）；A1_16 `records=16 failures=0 wall=680.398s`（15:30:45–15:42:57 CST）。两臂均 0 verdict_validation_failed、0 protocol violation、16/16 synthesis completed。

### 4.1 质量与定位

| 指标 | A0（main 7a353523） | A1（§14.180） | 变化 |
|---|---:|---:|---:|
| 总体判对 | 13/16 (81.25%) | 14/16 (87.50%) | +1 |
| 总体弃权 | 2 | 2 | 0 |
| 真图误报 Real→Fake | 1/4 | 0/4 | −1 |
| 总体错判 | 1 | 0 | −1 |
| 局部判对 | 7/16 (43.75%) | 9/16 (56.25%) | +2 |
| 编辑检出 TP | 4/8 | 4/8 | 0 |
| 未编辑局部误报 FP | 2/8 | 1/8 | −1 |
| 编辑漏检 FN | 4 | 4 | 0 |
| 局部弃权（编辑/未编辑） | 7 (4/3) | 5 (3/2) | −2 |
| both 总体+局部均对 | 7 | 9 | +2 |
| 局部 F1 | 0.5714 | 0.6154 | +0.0440 |
| bbox IoU 均值 / mask IoU 均值 | 0.3010 / 0.2411 | 0.3814 / 0.3076 | +0.0804 / +0.0665 |
| IoU hit | 3 | 4 | +1 |

逐图质量变化 7 例（其余 9 例仅工具/成本/轮次差异或完全一致）：
- **新增判对/修复**：`eb_gen_024_cat__edited`（Fake/Uncertain→Fake/Tampered，local_good）、`autosplice__67476__edited`（Fake/Uncertain→Fake/Tampered，local_good，LAST CHECK 返回 TruFor 后自主再调 PIM 获同区支持+3 新候选）、`eb_gen_026_bird__original`（Fake/Uncertain→Fake/Not tampered，修复局部弃权）、`mnw__Real__DIV2K_valid_HR__0824__q95`（Uncertain/Uncertain→Real/Not tampered，总体+局部均修复且 fmt 1→0）。
- **新增退化**：`autosplice__44747__edited`（A0 Fake/Tampered→A1 Fake/Not tampered）：TruFor 强候选（响应0.903/可靠性0.814）已足够，A1 按提示未调 PIM；但模型 reasoning 自相矛盾地把强证据以“原图自然、无可见编辑痕迹”排除，属**模型未采纳强证据**，不是专家能力或调查不足。`autosplice__55762__edited`（A0 Fake/Tampered→A1 Fake/Uncertain）：TruFor 同一高响应（0.854）/中等同区可靠性（0.546）下，A1 转为保守弃权（local adoption 标准未改，属模型采纳波动），新增局部弃权；PIM 两臂均未调用。
- **真图误报修复但转弃权**：`autosplice__51724__authentic`（A0 Fake/Tampered→A1 Uncertain/Uncertain，fixed_real_fp/fixed_local_fp + new_local_abstain），A1 TruFor 后调用 PIM 得到阴性证据，但总体/局部均保守化。

### 4.2 首调、区域一致性与 early verdict / 自主调查

| 指标 | A0 | A1 |
|---|---:|---:|
| 首调 PROBE/TruFor/PIM/其他 | 14/2/0/0 | 15/1/0/0 |
| 局部专家首调率 | 2/16 (12.5%) | 1/16 (6.25%) |
| clear_local_4 局部优先 | 2/4 (50%) | 1/4 (25%) |
| 首轮明确具体异常（解析口径） | 9/16 | 5/16 |
| 其中局部首调 | 2/9 (22.2%) | 1/5 (20.0%) |
| 无异常且 Region:none | 7 | 11 |
| 具体异常却 Region:none | 9 | 5 |
| 首轮文本-动作工具 mismatch | 0 | 0 |
| 首裁前调用次数（总/均值） | 16 / 1.000 | 16 / 1.000 |
| 首裁前已测局部 | 2 (12.5%) | 1 (6.25%) |
| 先于局部测量提交首裁 | 14 | 15 |
| 其中带具体疑点提前结案 | 8 | 6 |
| 首裁前主动补测调用 | 0 | 0 |
| 首裁后自主调用（样本/总） | 2 / 2 | 2 / 2 |
| LAST CHECK 检查/反馈 | 26 / 22 | 35 / 27 |
| LAST CHECK 退回后补测调用（样本） | 15 (14) | 17 (15) |
| forced_conclusion | 0 | 0 |
| 格式重试 / 截断 | 4 / 4 | 1 / 1 |
| verdict_validation_failed | 0 | 0 |

`clear_local_4` 逐图：A0 为 sub19（trufor 首调，判对）、51724 authentic（trufor 首调，误报）、024 edited（probe 首调，局部弃权）、3aac（probe 首调，判对）→ 局部优先 2/4；A1 仅 sub19（trufor 首调，判对）→ 局部优先 1/4。A1 虽然绝对“具体异常却 Region:none”从 9 降到 5、文本假设与实际工具调用 0 mismatch，但**首调局部优先率未提高反而略降**；A1 仍把 5 个具体描述异常的样本在 `Suspected Region` 写成 none（51724 authentic、sub19、55762 edited、026 bird original、51724 edited）。所有 16 图首裁前仍只调用 1 次专家（主要是 PROBE），**未出现首裁前主动补测**；A1 的 LAST CHECK 检查/反馈/退回后补测反而略增加，说明本轮提示未减少对 LAST CHECK 的被动依赖（部分原因是模型在首裁仍以“局部未测量”填 Uncertain，随后被 LAST CHECK 退回）。

### 4.3 PIM 自主复核与停止

| 指标 | A0 | A1 |
|---|---:|---:|
| PIM 调用样本/总次数 | 3 / 3 | 4 / 4 |
| PIM 首调 | 0 | 0 |
| PIM role: post_verdict_review / passive_review | 2 / 1 | 2 / 2 |
| PIM trigger: post_verdict_autonomous / last_check_retest | 2 / 1 | 2 / 2 |
| 调用前有具体问题 | 3/3 | 3/4 |
| 新候选样本/总数 | 2 / 4 | 3 / 8 |
| 同区支持样本 | 1 | 1 |
| 有效阴性证据样本 | 2 | 3 |
| 最终结论引用 PIM | 1 | 1 |
| PIM 导致局部结论变化 | 1 | 2 |
| PIM 新增局部 FP | 0 | 0 |
| PIM 无依据降级 | 0 | 0 |
| TruFor 强候选样本 | 6 | 6 |
| 强 TruFor 后仍调 PIM | 1（44747） | 0 |
| 强 TruFor 后自主停止不调 PIM | 5 | 6 |

A1 的 PIM 4 次：51724 authentic（TruFor 中等/低响应后针对镜片反射请求 PIM，阴性证据，修 FP 转弃权）、67476 edited（TruFor 响应明显但可靠性中等，后续 PIM 同区支持+3 候选，修复局部分类）、Midjourney（TruFor 中响应低可靠性后请求 PIM，阴性证据，局部保持 Not tampered）、51724 edited（TruFor 极低响应后针对电视边框/过曝请求 PIM，阴性证据，局部 Uncertain）。无重复同一工具调用、无新增误报、无无依据降级；TruFor 强证据时 6/6 自主停止不调 PIM（A0 为 5/6）。但 44747 表明“强 TruFor 充分时停止”在模型**不采纳强证据**的样本上会失去 PIM 同区佐证，需下一阶段校准模型采纳；当前不能把该损失归因于 PIM 调用策略本身。调用前具体问题比例 3/4（Midjourney 的具体结构疑点解析口径未记为 concrete_doubt，但文本提出候选 c1/c2/c3 低可靠性复核），总体针对性不弱于 A0。

### 4.4 成本

| 指标 | A0 | A1 | 变化 |
|---|---:|---:|---:|
| 专家调用总/均值 | 33 / 2.0625 | 35 / 2.1875 | +2 / +0.125 |
| 模型轮次均值 | 4.5625 | 5.0000 | +0.4375 |
| 模型调用尝试 | 77 | 81 | +4 |
| 格式重试 / 截断 | 4 / 4 | 1 / 1 | −3 / −3 |
| 输入 token 总/均值 | 1,202,415 / 75,150.9 | 1,404,201 / 87,762.6 | +16.78% |
| 输出 token 总/均值 | 35,557 / 2,222.3 | 29,842 / 1,865.1 | −16.07% |
| 单图 elapsed 均值 | 165.18s | 148.81s | −9.91% |
| wall（16 图串行运行） | 716.064s | 680.398s | −4.98% |

A1 输入 token 上升（提示更长+轮次略多），输出/格式重试/耗时下降；专家调用仅增加 2 次（PIM 4 vs 3，TruFor 调用数未增加）。

**16 图阶段结论**：运行正常（0 失败/0 校验失败，格式重试、局部 FP、局部弃权均未显著增加，且总体/局部准确率、IoU、F1 均改善），无新增上述固定调用倾向；按用户要求直接补齐剩余 44 张完成完整 60 图对照。**补充说明**：16 图质量改善在剩余 44 图未复现并部分反转（见第 5 节），说明 16 图小样本波动较大，不能据 16 图单独下结论。

## 5. 第二阶段：完整 60 图 A0/A1 同环境对照

运行：A0_remaining44 `records=44 failures=0 wall=1765.212s`（15:46:35–16:16:53 CST）；A1_remaining44 `records=44 failures=0 wall=1724.136s`（16:17:08–16:46:47 CST）。全部 60 图：两臂均 60/60 synthesis completed、0 failures、0 verdict_validation_failed、0 protocol violations；A1 有 1 例 `halting_reason=budget_exhausted`（`eb_gen_081_ostrich__original`，turn 7，forced conclusion，局部仍正确 Not tampered/总体由 Uncertain→Fake 判对）。

### 5.1 质量与定位（60 图）

| 指标 | A0（main `7a353523`） | A1（§14.180） | 变化 |
|---|---:|---:|---:|
| 总体判对 | 49/60 (81.67%) | 46/60 (76.67%) | **−3** |
| 总体弃权 | 6 | 6 | 0 |
| 真图误报 Real→Fake | 2/24 | 4/24 | **+2** |
| 总体错判（非弃权非真值） | 5 | 8 | +3 |
| 局部判对 | 37/60 (61.67%) | 37/60 (61.67%) | 0 |
| 编辑检出 TP | 10/18 | 9/18 | −1 |
| 未编辑局部误报 FP | 3/42 | 4/42 | +1 |
| 编辑漏检/未检出 FN | 8 | 9 | +1 |
| 局部弃权（编辑/未编辑） | 18 (6/12) | 14 (4/10) | −4 |
| both 总体+局部均对 | 33 | 34 | +1 |
| 局部 F1 | 0.6452 | 0.5806 | **−0.0646** |
| bbox IoU / mask IoU 均值 | 0.3906 / 0.3376 | 0.4184 / 0.3589 | +0.0278 / +0.0213 |
| IoU hit | 9 | 9 | 0 |

分段复核（说明 16 图结论不稳健）：16 图子集 A0 13/7（总体/局部）→ A1 14/9；remaining44 子集 A0 36/30→ A1 32/28（真图 FP 1→4，TP 6→5，局部 FP 1→3，局部 F1 0.7059→0.5556）。**A1 在剩余 44 图出现总体正确率、真图 FP、局部 F1、局部 TP 的退化；局部正确总数持平来自局部弃权减少（18→14）与 12 例“弃权→判对”被 12 例“判对→非判对”抵消，新增局部 FP 3 例。**

60 图 27 例判决/局部标签变化逐图归类（完整逐图 JSON/CSV 见 `analysis/per_image_60.{json,csv}`、`analysis/changed_60.{json,csv}`）：
- **总体新增判对 3**：`genimage__canonxt_sub_11__authentic`（Uncertain/Uncertain→Real/Not，A1 不调 PIM 并正确收敛）、`eb_gen_081_ostrich__original`（Uncertain/Not→Fake/Not，靠 budget_exhausted 强制结案但总体判对，属成本/停止边界事件）、`mnw__Real__0824`（Uncertain/Uncertain→Real/Not，fmt 1→0）。
- **总体新增退化 6**：
  - 3 例真图→Fake/Tampered（新增真图误报 3、局部误报 3）：`genimage__Real__62b0de4a`（A0 Real/Uncertain→A1 Fake/Tampered；TruFor c1 响应 0.840、可靠性 0.474 中等，A1 将“无具体结构解释”直接判局部 Tampered，PROBE 低分 0.4219 被局部 Tampered→总体 Fake 规则覆盖，未调 PIM）、`genimage__Real__9e373e39`（Real/Not→Fake/Tampered；A1 首调 TruFor，随后 PIM 区域响应 0.817 未达强候选阈值 0.90，却被报告写成“强异常响应”并独立支持 Tampered，PROBE 0.0002 低分被覆盖；PIM 相关新 FP）、`genimage__Real__eb70b946`（Real/Not→Fake/Tampered；TruFor c1 响应 0.773/可靠性 0.858 判为强候选，A0 用“自然模糊/压缩”解释、A1 以“无具体结构解释”改判 Tampered，未调 PIM）；三例均为 **模型局部证据采纳/校准变化**，不是专家测量变化（缓存证据相同）。
  - 2 例总体由正确转弃权：`columbia__canong3_sub_18__authentic`（Real/Not→Uncertain/Uncertain；A1 增加 PIM，PIM c2 0.867<0.90 且与 TruFor 候选 disjoint，模型仍因“局部无强证据”把总体拉至 Uncertain，过度弃权）、`genimage__Glide`（Fake/Tampered→Uncertain/Uncertain；A1 强 TruFor 后自主停止不调 PIM，修掉 A0 由 PIM 0.8376 造成的局部 FP，但总体由 Fake 转 Uncertain 失去总体正确；体现 PIM 双刃与停止门控副作用）。
  - 1 例严重判错：`eb_gen_016_letter_style_real__edited`（Fake/Tampered→Real/Not；A0 首裁前主动调 TruFor 且非强候选 0.765/0.507 结合多候选判 Tampered；A1 仅在 LAST CHECK 退回后调 TruFor，以可靠性不足否定并判 Not tampered/Real，总体与局部均退化；A0 唯一的 pre-verdict 主动调用在此例产生收益）。
- **局部新增判对 12（均为弃权→判对，而非新增检出）**：`67476__edited`（Uncertain→Tampered，PIM 同区支持）、`canon3_sub13_authentic`、`canonxt_sub11_authentic`、`024_cat_edited`、`026_bird_original`、`gecko_original`、`ADM_161_adm_85`、`de2be2cc_Real`、`Wukong_425`、`Seedream_6f2a9bff`、`0824`、`0857`（其余为 Uncertain→Not tampered）；其中 `gecko_original`/`0857` A1 调 PIM 得阴性证据，`Wukong`/`sub13`/`sub11`/`0824` A1 不调 PIM，均为同一专家证据下的模型收敛变化。另有 `canonxt_sub15_edited` Uncertain→Not tampered（真实为 Tampered，仍错，仅离开弃权）。
- **局部新增退化 12**：
  - 强/非强证据未采纳/降级 3：`44747_edited`（Tampered→Not tampered；强 TruFor 0.903/0.814 下按提示未调 PIM，但模型自相矛盾地以“自然、无可见痕迹”否定强证据，A0 曾用 PIM 同区佐证判对）、`55762_edited`（Tampered→Uncertain；TruFor 0.854/0.546 非强档，A1 保守弃权）、`016_letter_style_real_edited`（Tampered→Not tampered，见上）。
  - 新增局部 FP 3：`62b0de4a`、`9e373e39`、`eb70b946` 三例真图被 A1 判 Tampered（见上）。
  - 正确 Not tampered→Uncertain 7：`44747_authentic`（A1 增调 PIM 阴性后反弃权）、`canon3_sub18_authentic`、`045_letter_style_outdoor_original`、`e283dbf2_Real`（A1 强 TruFor 后仍调 PIM 阴性）、`SD14_977_sdv4`、`Firefly_v4_20aff4`、`Seedream_v4_dfe536`。
  - 局部 FP 修复但转弃权 2（不计入局部正确）：`51724_authentic`（Fake/Tampered→Uncertain/Uncertain，A1 PIM 阴性修掉 A0 真图+局部 FP，但仍为弃权）、`Glide`（Tampered→Uncertain，修掉 A0 PIM 相关局部 FP，但总体失去正确）。

### 5.2 首调、区域一致性、主动调查与 LAST CHECK（60 图）

| 指标 | A0 | A1 |
|---|---:|---:|
| 首调 PROBE/TruFor/PIM/其他 | 56/4/0/0 | 54/6/0/0 |
| 局部专家首调率 | 4/60 (6.67%) | 6/60 (10.00%) |
| clear_local_4 局部优先 | 2/4 (50%) | 1/4 (25%) |
| 首轮明确具体异常（解析口径） | 24 | 17 |
| 其中局部首调 | 4/24 (16.67%) | 6/17 (35.29%) |
| 无异常且 Region:none | 36 | 43 |
| 具体异常却 Region:none | 24 | 17 |
| 首轮文本-动作工具 mismatch | 0 | 0 |
| 首裁前调用次数（总/均值） | 61 / 1.0167 | 60 / 1.0000 |
| 首裁前已测局部 | 5 (8.33%) | 6 (10.00%) |
| 先于局部测量提交首裁 | 55 | 54 |
| 其中带具体疑点提前结案 | 20 | 13 |
| 首裁前主动补测调用（样本） | 1 (1) | 0 (0) |
| 首裁后自主调用（样本） | 2 (2) | 5 (5) |
| 自主复测合计（含首裁前，样本） | 3 (3) | 5 (5) |
| LAST CHECK 检查 / 反馈 | 121 / 96 | 123 / 97 |
| LAST CHECK 退回后补测（样本） | 60 (55) | 60 (55) |
| correction 复测 / unknown trigger | 0 / 0 | 0 / 0 |
| forced_conclusion（budget_exhausted） | 0 | 1 |
| 格式重试 / 截断 | 8 / 8 | 4 / 3 |
| verdict_validation_failed | 0 | 0 |

- A1 将局部专家首调从 4/60 提到 6/60，且“首轮解析到具体异常时的局部优先率”由 16.67% 升到 35.29%、具体异常却填 Region:none 由 24 降到 17；但总体仍 54/60 首调 PROBE，clear_local_4 由 2/4 降至 1/4，历史 §14.152/§14.155 的 15/20 例局部首调（60 图）远未达到。文本假设与工具调用 mismatch 两臂均为 0；仍有 17 例描述具体异常同时写 Region:none。
- 主动调查：A1 首裁前主动补测由 1 次降为 0；首裁均值仍 1.0000 次专家；首裁后自主调用由 2 升到 5（多为 PIM）；但 LAST CHECK 检查 121→123、反馈 96→97、退回后补测 60→60（55 样本）均未下降，说明**未减少对 LAST CHECK 的被动依赖**。首裁带具体疑点提前结案 20→13 是改善信号，但同期总体/局部准确率下降，且出现 1 例 budget_exhausted 强制结案（`081_ostrich_original`）。
- 格式稳定性：格式重试 8→4、截断 8→3，A1 更好；verdict_validation 均 0 失败。

### 5.3 PIM 自主复核与停止（60 图）

| 指标 | A0 | A1 |
|---|---:|---:|
| PIM 调用样本/总次数 | 7 / 7 | 10 / 10 |
| PIM 首调 | 0 | 0 |
| PIM 自主复核角色（proactive/post_verdict，样本） | 2 | 5 |
| PIM 首裁前调用样本 | 0 | 0 |
| PIM role：passive_review / post_verdict_review | 5 / 2 | 5 / 5 |
| PIM trigger：last_check_retest / post_verdict_autonomous | 5 / 2 | 5 / 5 |
| 调用前有具体问题 | 6/7 | 8/10 |
| 新候选样本/总数 | 6 / 10 | 9 / 17 |
| 同区支持样本 | 1 | 1 |
| 有效阴性证据样本 | 4 | 9 |
| 最终结论文本引用 PIM | 2 | 2 |
| PIM 导致局部结论变化 | 3 | 5 |
| PIM 新增局部 FP | 1（Glide 0.8376） | 1（9e373e39 0.817） |
| PIM 无依据降级 | 0 | 0 |
| TruFor 强候选样本 | 16 | 16 |
| 强 TruFor 后调用 PIM | 1 | 1 |
| 强 TruFor 后停止不调 PIM | 15 | 15 |
| 重复调用被跳过 | 0 | 2 |

A1 PIM 调用从 7 增至 10，阴性证据 4→9、新候选 10→17、首裁后自主 PIM 2→5，说明模型更愿意用 PIM 复核；但“具体问题前置”比例 85.7%→80.0% 未提高，仍有 2 例调用前非具体疑点（`67476__edited` 的 PIM 同区支持成功；`9e373e39` 的 PIM 0.817 被误当强支持并造成新真图/局部 FP，A1 另有 2 次重复调用被控制器跳过）。`TruFor` 强候选 16 例中两臂均只有 1 例仍调 PIM、15 例自主停止，说明“强 TruFor 可直接结束”未导致额外 PIM 调用，保留了停止权；同区支持样本仍为 1（`67476__edited`，PIM 帮助局部由 Uncertain→Tampered），但 PIM 未带来净检测收益，且需要下一阶段解决“非强 PIM 响应（<0.90）被模型当作独立强证据”的采纳/校准问题。

### 5.4 成本（60 图）

| 指标 | A0 | A1 | 变化 |
|---|---:|---:|---:|
| 专家调用总/均值 | 123 / 2.050 | 125 / 2.083 | +2 / +0.033 |
| 模型轮次均值 | 4.750 | 4.850 | +0.100 |
| 模型调用尝试 | 293 | 295 | +2 |
| 格式重试 / 截断 | 8 / 8 | 4 / 3 | −4 / −5 |
| 输入 token 总/均值 | 4,629,284 / 77,154.7 | 5,115,531 / 85,258.9 | +10.50% |
| 输出 token 总/均值 | 119,921 / 1,998.7 | 100,594 / 1,676.6 | −16.12% |
| 单图 elapsed 均值 | 153.97s | 138.45s | −10.08% |
| investigation elapsed 均值 | 137.82s | 122.30s | −11.26% |
| synthesis elapsed 均值 | 15.94s | 15.94s | ≈0 |
| remaining44 wall | 1765.212s | 1724.136s | −2.33% |

（A1 输入 token 增加主要来自更长的系统提示与更多 PIM/自主轮次，输出 token、耗时、格式重试下降；专家调用仅 +2，说明成本增加不是专家推理量本身。）

### 5.5 60 图历史参考指标对照（区分环境）

历史数据来自 `DEEP_STRATEGY_REVIEW.md §4.2` / `analysis/summary_60.json` 内嵌 `historical_reference_60`；历史四组使用旧 runtime/prompt/阶段协议，与 D 组同一 vLLM 环境不同，**不作为本轮 A1 优劣的主判据**；本轮主结论以同环境 A0/A1 为准。

| 组别 | 总体判对 | 总体弃权 | 真图FP | 局部判对 | TP | 局部FP | 局部弃权(编/未) | 局部F1 | both | IoU bbox/mask (hit) | 首调 P/T/P | calls均值 | PIM样本 | turns | fmt/trunc | vvf | synth | 主动/LC复测 | clear_local_4 | 具体局部疑点首调代理 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 历史正式 main §14.141 A60 | 53/60 | 4 | 2/24 | 42/60 | 12/18 | 3/42 | 10 (1/9) | .7273 | 40 | .4583/.4079 (12) | 55/5/0 | 2.050 | 8 | 4.867 | 9/9 | 0 | 60 | 主动3/60(历史口径)/其余约95.2%LC | 2/4 | — |
| 历史 §14.149 B60 | 48/60 | 7 | 3/24 | 33/60 | 11/18 | 6/42 | 17 (3/14) | .6286 | 31 | .4896/.4294 (12) | 59/1/0 | 2.900 | 54 | 6.833 | 19/19 | 3 | 57 | 主动71 / LC43 | 1/4 | — |
| 历史 §14.152 C60 | 50/60 | 6 | 3/24 | 38/60 | 12/18 | 8/42 | 12 (4/8) | .6316 | 35 | .4874/.4246 (12) | 42/15/3 | 2.567 | 46 | 7.033 | 6/4 | 1 | 59 | 主动33 / LC61 | 4/4 | 17/22 (77.3%) |
| 历史 §14.155 D60 | 48/60 | 10 | 2/24 | 30/60 | 10/18 | 6/42 | 23 (7/16) | .5883 | 30 | .4580/.3901 (10) | 40/20/0 | 2.583 | 46 | 7.083 | 21/18 | 0 | 60 | 主动37 / LC58 | 4/4 | 18/20 (90.0%) |
| **本轮同环境 A0（main `7a353523`）** | **49/60** | **6** | **2/24** | **37/60** | **10/18** | **3/42** | **18 (6/12)** | **.6452** | **33** | **.3906/.3376 (9)** | **56/4/0** | **2.050** | **7** | **4.750** | **8/8** | **0** | **60** | 首裁前主动1 / LC退回60 | **2/4** | **4/24 (16.7%)** |
| **本轮同环境 A1（§14.180）** | **46/60** | **6** | **4/24** | **37/60** | **9/18** | **4/42** | **14 (4/10)** | **.5806** | **34** | **.4184/.3589 (9)** | **54/6/0** | **2.083** | **10** | **4.850** | **4/3** | **0** | **60** | 首裁前主动0 / LC退回60 | **1/4** | **6/17 (35.3%)** |

注：历史 A/B/C/D 的“主动/LC复测”采用历史阶段字段口径，本轮使用 `investigation_events` 的 `trigger`（首裁前 `proactive_investigation`/首裁后 `post_verdict_autonomous`/`last_check_retest`），不可机械横比；历史 A 的 3/60 主动口径与 main 事件口径不同，故未强行归一。历史正式 main 53/60 与本轮同环境 A0 49/60 的差异也说明旧环境/采样差异，主要结论只看同环境 A0/A1。

## 6. 逐图原因总结与问题归因

1. **调查不足/提示跟随不足**：A1 仍 54/60 首调 PROBE；首裁平均 1.000 次专家调用；首裁前主动补测 0（A0 1）；LAST CHECK 退回 60 次/55 样本，无减少；`016_letter_style_real_edited` 失去 A0 的首裁前 TruFor 主动调用后由局部 Tampered 退化为 Not tampered；`clear_local_4` 局部优先从 2/4 降至 1/4。首调/主动提示在 16→60 不稳定，模型仍高度依赖 PROBE 首选与 LAST CHECK 被动补测。
2. **专家能力不足（基线共同限制）**：两臂使用同一专家缓存与同一模型/配置，专家输出相同；编辑检出仍只有 10/18（A0）/9/18（A1），`024_cat/026_bird` 等生成/编辑样本局部召回、文档域/小字编辑、定位 IoU 低（IoU hit 9/60）在 A0/A1 都受专家能力限制，不应归因于本轮提示。但 A0/A1 差异本身来自模型对同一专家证据的采纳/编排，不是专家能力变化。
3. **模型未采纳/误采纳已有证据（60 图差异主因）**：
   - 未采纳强证据：`44747_edited` 在 TruFor 0.903/0.814 强候选下被模型以“原图自然”否决（A0 有 PIM 同区支持判对，A1 停止 PIM 后判 Not tampered）；`016_letter_style_real_edited` 在非强 TruFor 0.765/0.507 下 A0 结合多候选判 Tampered、A1 判可靠性不足而丢弃；`55762_edited` 同一 TruFor 0.854/0.546 由 Tampered 转 Uncertain。
   - 误采纳/过度自信：`62b0de4a`（TruFor 0.840/0.474 中等可靠性被直接作为 Tampered）、`9e373e39`（PIM 0.817 非强却被写成“强异常响应”独立支持 Tampered，并推翻 PROBE 0.0002 的真实证据）、`eb70b946`（TruFor 0.773/0.858 强候选被 A1 以“无具体结构解释”判 Tampered，而 A0 结合原图自然模糊解释判 Not tampered）。这三例同时造成总体 Fake 误报和局部 Tampered 误报。
   - 过度弃权与弃权校准：`sub18_authentic`、`51724_authentic`、`Glide`、`44747_authentic`、`e283dbf2`、`045_original`、`SD14`、`Firefly`、`Seedream_dfe` 等由 Not tampered/Real 转 Uncertain，A1 局部弃权虽从 18 降至 14，但仍有 7 例正确局部 Not tampered→Uncertain（另有 2 例修 FP 转弃权），总体弃权仍 6 例、真图 FP 增至 4 例。
4. **PIM 复核作用**：A1 PIM 调用/阴性证据/新候选均增加，且 `67476_edited` 同区支持把局部 Uncertain 修为 Tampered；`gecko_original`/`0857` 阴性证据使局部转 Not tampered；但 PIM 也被 `9e373e39` 误用产生新 FP，且 `A0 Glide` 的 PIM 曾造成 FP（A1 不调 PIM 后修掉局部 FP但总体转弃权）。说明 PIM 价值门控保留有用复核，但必须配合下一阶段的“非强 PIM 证据采纳边界/可靠性校准”。

## 7. 最终回答（7 问）

1. **实际迁移哪些历史设计？** 仅迁移最小提示与请求层：§14.146/§14.147 的双目标独立调查与每次返回后的“已解决/具体疑点/剩余专家价值”三问；§14.150–§14.152 的“先观察原图→具体局部异常填 Suspected Region 并优先局部专家；通用局部→TruFor；生成式填补/重绘/替换→PIM；无定位疑点/整图来源→PROBE；视觉-区域-动作一致、不虚构”首调提示；§14.148–§14.150 的 PIM 价值门控、TruFor 充分时自主停止、PIM 失败/弥散时可复核 TruFor、第二位局部前说明具体疑点、返回后复用 §14.175–§14.177 空间关系/候选归属/实际掩码覆盖率/区域响应。复用 §14.145/§14.170 既有只读调查状态/审计与事件，不迁三阶段、`finish_investigation`、§14.155 严格停止/返回动作，不改 LAST CHECK 触发、阈值、采纳标准、标签、权重/预算、fast/FIRST LOOK。
2. **是否提高具体局部疑点局部专家首调率？** **有限/不稳定，未形成稳健改善**。60 图首调局部专家 4/60→6/60（6.7%→10%），解析到具体异常时的局部首调 4/24（16.7%）→6/17（35.3%），具体异常却 Region:none 24→17，mismatch 两臂均 0；但 clear_local_4 局部优先 2/4→1/4，整体仍 54/60 首调 PROBE（远低于历史 §14.152 的 15/60 与 §14.155 的 20/60），16 图子集甚至 2/16→1/16。故不能宣称已提高具体局部疑点局部首调率。
3. **是否真正增加自主调查、减少 LAST CHECK 依赖？** **否（60 图）**。首裁前主动补测 1→0，首裁前平均调用 1.017→1.000，首裁后才调用（post_verdict_autonomous）2→5，但 LAST CHECK 检查 121→123、反馈 96→97、退回后补测 60→60（55 样本无变化）；A1 还出现 1 例 budget_exhausted forced conclusion。仅在首裁前“带具体疑点提前结案”20→13与格式重试8→4有改善，调查主动性未转化、LAST CHECK 被动依赖未减少。
4. **PIM 复核是否更有针对性、是否保留有效复核？** 部分：PIM 调用 7→10、首裁后自主 PIM 2→5、阴性证据 4→9、新候选 10→17，强 TruFor 后停止 15/16 两臂一致、无 PIM 无依据降级（0）、仅有 1 例 PIM 新 FP/臂；有效复核保留（`67476_edited` 同区支持修复、`51724_authentic`/`gecko_original`/`0857` 等阴性证据有帮助）。但调用前具体疑点比例 85.7%→80% 未提高，仍有非目的化 PIM 调用（`9e373e39` 0.817 被误当强证据造成新 FP），重复调用被跳过 0→2；PIM 复核更频繁但未带来净准确率收益，需下一阶段校准非强 PIM 采纳。
5. **准确率/局部检出/误报/弃权/推理成本如何变化？** 同环境 60 图：总体判对 49→46（−3），真图 FP 2→4（+2），总体弃权 6→6；局部判对 37→37，TP 10→9（−1），局部 FP 3→4（+1），局部弃权 18→14（−4），F1 .6452→.5806（−.0646），bbox/mask IoU .3906/.3376→.4184/.3589（+），IoU hit 9→9。16 图子集改善（13→14/7→9）但 remaining44 反转（36→32/30→28，真图 FP1→4，局部 FP1→3，F1 .7059→.5556）。成本：专家调用 123→125（+2），turns 4.75→4.85，格式重试 8→4、截断 8→3，输入 token +10.50%，输出 token −16.12%，单图 elapsed −10.08%；1 例 budget_exhausted。结论：A1 不稳定且完整 60 图总体准确率、真图/局部误报控制与局部 F1 退化，不能用于替换 main。
6. **剩余问题主要来自调查不足、专家能力不足还是未采纳已有证据？** 对 A0→A1 60 图差异，主要是**模型未采纳/误采纳已有专家证据与弃权校准**（44747_edited、016_letter_style_real_edited、55762_edited、62b0de4a、9e373e39、eb70b946 等，专家缓存输出相同），其次才是**调查/提示跟随不足**（仍 54/60 首调 PROBE、首裁前主动 0、LAST CHECK 未减、clear_local_4 下降）；**专家能力不足**是两臂共同的基线限制（局部 TP 仅 9–10/18、IoU hit 9/60，生成/编辑难例与定位），不是本轮 A0/A1 差异的原因。下一阶段应优先做局部证据采纳/合理弃权校准（而非继续堆叠首调/停止提示）。
7. **是否值得保留本轮修改并合并 main？** **不合并 main**（按用户要求本轮也暂不合并）。建议保留当前分支、实验记录与可复用组件（双目标/PIM 门控提示文本与 `request_mode` 工程传递、分析/报告/提示快照），但完整 60 图同环境证据显示总体判对 −3、真图 FP +2、局部 F1 −0.065、TP −1、局部 FP +1，而首调局部优先与 LAST CHECK 依赖未稳定改善，PIM 净收益不明显，因此**本轮 A1 提示版本不应合并 main**；可保留为下一阶段局部采纳/弃权校准的对照分支与最小提示素材，待局部证据采纳校准后再决定是否重做单因素实验。

## 8. 交付产物与范围确认

- 代码/测试：`user_requests.py`、`mllm/message_builder.py`、`mllm/qwen_client.py`、`mllm/qwen3_client.py`、`mllm/vllm_client.py`、`mllm/inference_runtime.py`、`main.py`、`scripts/run_vllm_14160.py`、`utils/logger.py`、`state_machine/controller.py`；`tests/test_deep_active_investigation_14180.py`（5 项）、`tests/test_legacy_fast_policy.py`；全量测试此前 2096 passed/6 skipped（commit `90b12818` 验证）。未改 `utils/evidence_ledger.py`/阈值/采纳/标签/LAST CHECK 触发/权重/预算/fast/FIRST LOOK。
- 分析脚本：`scripts/analyze_deep_active_investigation_14180.py`（逐图/行为/PIM/IoU/历史参考/提示提取）。
- 实验目录：`A0_16/`、`A1_16/`、`A0_remaining44/`、`A1_remaining44/` 的 `records.json`、`traces/`、`run_meta.json`、`failures.jsonl`、`run.log`；`manifests/` 16/60/remaining44(_abs) 与 `manifest_meta.json`；`analysis/{per_image_16,per_image_60}.{json,csv}`、`{changed_16,changed_60}.{json,csv}`、`summary_16.json`、`summary_60.json`、`pim_calls_16.json`、`pim_calls_60.json`、`prompts/{A0,A1}_system_prompt.txt`、`_user_request.txt`、`_tool_return_hints.json`、`boundary_14179_false_pass.json`。
- `KNOWN_ISSUES.md §AT`：新增 §14.179 三个 PIM 0.826→0.90 边界放行记录（仅记录不修改低优先级）及 §14.180 完整问题清单；`plan.md §14.180`、`claude_operation_log.md` 同步记录。未开展 SFT、新 260/2000 图评测、未合并 main；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。

