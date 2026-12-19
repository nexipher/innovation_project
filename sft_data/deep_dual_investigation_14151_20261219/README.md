# §14.151 局部专家证据采纳与融合实验（16张 A/B/C/D 对照）

## 范围与配置

- 分支：`codex/deep-investigation-state`；代码提交 `f1eaebd1/22f6b633/8f980689/5482abac/f873c539`；分析/结果提交 `本次结果提交（与本 README 同提交）`（本 README 与结果同提交）。
- 样本：复用 §14.147 `samples_16.json` 原16张（4 Real / 12 Fake；8 编辑 / 8 未编辑）；A=§14.141 正式 main（`baseline_16.json` 历史复用）；B=§14.147 双目标（`deep_dual_investigation_14147_20261218/records.json` 复用）；C=§14.150 首调/停止优化（`deep_dual_investigation_14150_20261219/records.json` 复用）；D=§14.151 新运行（pilot3+rest13，均纳入正式统计）。
- 推理/专家配置与 §14.150 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，三专家 probe/trufor/pim，baseline60 专家缓存，max_new_tokens=2048，专家预算5，轮次预算9（6+3），FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=true，调查/正式裁决分离，独立 synthesis。未改专家模型/阈值/缓存、候选区域提取算法、控制器执行/权限/去重/LAST CHECK 触发、最终标签一致性校验、快判及独立 synthesis；审计仅离线，不增加控制器拦截/重试/自动修正。
- D 分段 `runs/pilot3`：2026-12-19T15:01:28 → 2026-12-19T15:10:09，n=3，failed=0，slice={'start': 0, 'end': 3, 'selected': 3, 'total_source': 16}。
- D 分段 `runs/rest13`：2026-12-19T15:10:16 → 2026-12-19T15:44:00，n=13，failed=0，slice={'start': 3, 'end': 16, 'selected': 13, 'total_source': 16}。
- 环境：`NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；torch 2.5.1+cu124/CUDA 12.4/transformers 5.14.0；cgroup limit 96636764160，usage 4216950784；缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`；峰值显存 29.85 GB。

## 修改前后实际提示、证据包与 token 对比（C §14.150 → D §14.151）

- 用户请求（保持不变）：472/284/`1beb437b0d5975e9` → 472/284/`1beb437b0d5975e9` (Δ+0 chars, Δ+0 tokens)
- 基础深判 system prompt：44,569/9,526/`8270f418371e3fea` → 49,876/10,482/`eb2ffa1a5ff4169e` (Δ+5307 chars, Δ+956 tokens)
- 调查阶段 system prompt：46,309/9,785/`5a327d00aa1c9466` → 50,050/10,461/`59b81f8413427d85` (Δ+3741 chars, Δ+676 tokens)
- 正式裁决 system prompt：44,174/9,359/`2ceea5e43b445c2e` → 50,585/10,508/`e8a1db02d24f8b73` (Δ+6411 chars, Δ+1149 tokens)
- LAST CHECK 返回模板：292/153/`c6eb36c8f4bd0971` → 292/153/`c6eb36c8f4bd0971` (Δ+0 chars, Δ+0 tokens)
- 阶段切换模板：590/212/`a6eaafc2484b7648` → 590/212/`a6eaafc2484b7648` (Δ+0 chars, Δ+0 tokens)
- verdict schema：369/111/`57f93864bcf8f928` → 369/111/`57f93864bcf8f928` (Δ+0 chars, Δ+0 tokens)
- finish 结构：1,436/281/`00db8f18bbbb2d28` → 1,436/281/`00db8f18bbbb2d28` (Δ+0 chars, Δ+0 tokens)
- finish 指引：501/104/`d21cecb7eff9080a` → 501/104/`d21cecb7eff9080a` (Δ+0 chars, Δ+0 tokens)
- 保留项核验：首轮双目标用户请求、LAST CHECK 返回模板、阶段切换模板、verdict schema、finish 结构/指引均不变；fast 模式提示词不变（sha16 `7d4bfa117fab7a84`）。修改集中在 deep-only 的局部证据采纳/融合说明、正式裁决证据关系 header、深判 controller 证据提示/review 文案、证据包 deep reading/candidate note/artifact note；首调/停止/状态/LAST CHECK/权限/预算逻辑及文字保留。
- 实际证据包示例（从 C/D trace 真实对话提取，完整原文见 `analysis/evidence_*_before/after.txt`）：
  - TruFor：样本 `autosplice__51724__authentic`: chars 10684→13004, tokens 3006→3426 (Δ+420), reading 变化=True, note 变化=True, artifact_meaning 变化=True, pim_region_check 变化=False
  - PIM：样本 `autosplice__67476__edited`: chars 15469→17265, tokens 5425→5570 (Δ+145), reading 变化=True, note 变化=True, artifact_meaning 变化=True, pim_region_check 变化=False
  - 深判局部证据提示：样本 `mnw__Real__DIV2K_valid_HR__0858__q95`: chars 1823→1575, tokens 1155→981 (Δ-174), reading 变化=None, note 变化=None, artifact_meaning 变化=None, pim_region_check 变化=None
- 提示/证据包完整统计与原文：`analysis/prompt_comparison.json`、`analysis/evidence_pack_comparison.json`、`analysis/prompts/`。

## 运行时改动摘要

- `state_machine/candidate_policy.py`：重写 `CANDIDATE_EVIDENCE_POLICY_EN` 为统一深判证据采纳与融合策略（视觉观察 vs 专家证据、自然外观非反证、TruFor 三档、TruFor/PIM 区域融合 8 点、PROBE 与局部证据关系、不虚构痕迹/不把已测写未调用）；新增 `CANDIDATE_EVIDENCE_POLICY_CN_DEEP` 供深判 controller/review 反馈使用；旧 `CANDIDATE_EVIDENCE_POLICY_CN` 原文保留给 fast 提示；`strong_candidate`/`strength_basis` 与阈值（TruFor 响应≥0.75 且同区可靠性≥0.60；PIM 响应≥0.90）未改。
- `mllm/message_builder.py`：改写 deep-only 的 `JOINT_GUIDANCE`、`JOINT_RULE_10`、`DEEP_PIM_GUIDANCE/RULE`、`DEEP_LOCAL_EXPLANATION_GUIDANCE/RULE`、`DEEP_CANDIDATE_DECISION_GUIDANCE/RULE`、`DEEP_OVERALL_RULES`、`FORMAL_VERDICT_PHASE_HEADER`、`_INVESTIGATION_EVIDENCE_CONTEXT`；保留 §14.150 首调/停止/状态/动作一致性句子与共享替换锚点；未改 `PROMPT_TAIL_RULES`/fast 提示。
- `state_machine/controller.py`：deep 路径候选 follow-up/hint、LAST CHECK candidate_exclusion 反馈与 `_deep_local_evidence_note` 使用统一深判中文策略；加强 PIM 未确认不否定 TruFor、PIM 独立候选/更完整定位可更新 bbox、强 TruFor 无可见痕迹可采纳；fast 提示及所有触发/权限/去重/执行逻辑不变。
- `state_machine/evidence_tokenizer.py`：仅 deep 分支在 `reading`、`candidate_regions_note`、`artifact_meaning` 增加深判采纳/融合说明；fast 分支与候选数值/结构不变。
- `scripts/text_action_audit_14151.py`：新增离线五类审计模块（①明确无需调用却调用；②调查未完成/未继续/需补测却 finish；③证据充分却继续调用且无新增需求；④planning 目标工具与实际动作不同；⑤报告/推理称已测工具未调用），区分能力描述与明确决策、条件/否定/转折及中英文；`scripts/analyze_deep_dual_14150.py` 的 `_affirmative_need_call`/`_negated_tool_mentions`/`audit_text_action` 委托统一口径；仅离线分析。
- 测试：新增/更新 `tests/test_action_audit_14151.py`、`tests/test_deep_evidence_adoption_14151.py` 等；全量 `pytest -q`：**1991 passed, 6 skipped**。

## 核心结果（16张：4 Real / 12 Fake；8 编辑 / 8 未编辑）

| 指标 | A §14.141 | B §14.147 | C §14.150 | D §14.151 |
|---|---:|---:|---:|---:|
| 总体判对/16 | 14 | 13 | 14 | 13 |
| 真图 FP/4 | 0 | 1 | 0 | 0 |
| 总体弃权/16 | 2 | 2 | 2 | 3 |
| 局部正确/16 | 8 | 8 | 6 | 5 |
| 编辑局部 Tampered/8 | 4 | 4 | 2 | 4 |
| 未编辑局部 FP/8 | 1 | 1 | 2 | 2 |
| 编辑/未编辑局部弃权 | 1/3 | 2/3 | 4/2 | 4/5 |
| both 正确/16 | 8 | 7 | 6 | 5 |
| mask-bbox / mask-pixel IoU | 0.3256/0.2768 | 0.3097/0.2512 | 0.1288/0.1014 | 0.3005/0.241 |
| 首调 probe/trufor/pim | 14/2/0 | 15/1/0 | 11/2/3 | 7/7/2 |
| 最终单/双/三专家 | 1/11/4 | 0/0/16 | 1/4/11 | 1/6/9 |
| 首裁前两维均已测/16 | 0 | 11 | 3 | 6 |
| 首裁前≥2专家/16 | 0 | 11 | 6 | 11 |
| 主动补测 / LAST CHECK后补测 | 0/18 | 22/10 | 9/17 | 16/8 |
| LAST CHECK 返回调查次数 | 0 | 6 | 12 | 6 |
| PIM 调用/16 | 5 | 16 | 14 | 14 |
| 专家调用 / 模型轮次 | 35/80 | 48/110 | 42/112 | 40/97 |
| 输入/输出 token | 1,380,428/38,582 | 2,290,174/56,754 | 2,204,613/45,778 | 2,001,880/38,727 |
| 端到端均值/P95 (s) | 133.3622/225.453 | 212.5089/290.7022 | 183.7538/290.9 | 158.6137/244.3152 |
| 格式重试 / 截断调用 | 4/4 | 4/4 | 0/0 | 0/0 |
| 峰值显存(GB) | 29.72 | 29.57 | 29.11 | 29.85 |
| 最终标签冲突 / 校验失败 | 0/0 | 1/1 | 0/0 | 0/0 |
| synthesis 完成/16 | 16 | 15 | 16 | 16 |

### 新增重点：局部证据采纳与融合（B/C/D，D 详情见 `analysis/adoption_cases.json`）

| 指标 | B | C | D |
|---|---:|---:|---:|
| 存在 TruFor 强候选样本（编辑/未编辑） | 3/3 (总6) | 3/3 (总6) | 3/3 (总6) |
| 强 TruFor 候选被采纳样本（编辑/未编辑） | 2/0 (总2) | 1/1 (总2) | 2/2 (总4) |
| 强 TruFor 候选未采纳样本（编辑/未编辑） | 1/3 (总4) | 2/3 (总5) | 1/2 (总3) |
| 强 TruFor 候选采纳数 | 2 | 2 | 4 |
| 强 TruFor 候选未采纳数 | 5 | 5 | 3 |
| 双专家有效同区候选数 | 7 | 6 | 7 |
| 双专家同区候选采纳数 | 3 | 1 | 4 |
| PIM 新/重定位候选事件数 | 18 | 21 | 18 |
| PIM 新/重定位候选采纳数 | 1 | 2 | 2 |
| PIM 定位优于 TruFor 事件数 | 1 | 1 | 1 |
| PIM 未确认降级疑点样本数 | 1 | 1 | 0 |
| 不同区域/图级/峰值误引用疑点样本数 | 0 | 2 | 3 |
| 低 PROBE 冲突措辞样本数 | 1 | 0 | 0 |
| 低 PROBE 与局部 Tampered 被写为冲突样本数 | 1 | 0 | 0 |
- 强 TruFor 未采纳原因分类（`concrete_same_region_counterevidence` / `natural_or_no_visible_trace_only` / `other_or_unclear`）：B={'concrete_same_region_counterevidence': 2, 'other_or_unclear': 2, 'natural_or_no_visible_trace_only': 1}；C={'natural_or_no_visible_trace_only': 1, 'concrete_same_region_counterevidence': 2, 'other_or_unclear': 2}；D={'other_or_unclear': 2, 'concrete_same_region_counterevidence': 1}。

## 统一新口径文字-动作审计（B/C/D）

五类：①negated_called_tool；②continue_needed_but_finished；③sufficient_but_called_without_new_need；④planning_tool_mismatch；⑤measured_tool_reported_uncalled。
| 类别 | B §14.147 | C §14.150 | D §14.151 |
|---|---:|---:|---:|
| ① 明确无需调用却调用该专家 | 1 | 0 | 0 |
| ② 调查未完成/需继续/需补测却 finish | 2 | 8 | 5 |
| ③ 证据充分却继续调用且无新增需求 | 0 | 0 | 0 |
| ④ planning 目标工具与实际不同 | 0 | 1 | 0 |
| ⑤ 称已测工具未调用 | 4 | 0 | 0 |
| 严格合计（①②③⑤） | 7 | 8 | 5 |
| planning 不一致（④） | 0 | 1 | 0 |
- 口径说明：§14.150 旧报告口径为 B strict=2、C strict=0、B planning=0、C planning=1；新口径统一重算同一批 B/C 并统计 D，新增检出旧脚本漏掉的 finish 称“调查未完成/尚未测量/需继续”、finish/verdict 称已测 PIM 未调用等类别；同时排除“根据规则，即使整体…仍需完成局部编辑调查”这类规则引用和“需要进一步确认…”的残余不确定性表述，区分能力描述/否定/转折与明确继续决定。审计仅离线，不进入控制器。
- 审计完整事件明细：`analysis/summary.json` 的 `unified_text_action_audit`；真实案例 3aac/51724 edited/Columbia sub19/0824 回归测试见 `tests/test_action_audit_14151.py`。

## 关键发现与评价

- **采纳/融合改善**：按最终 bbox/候选ID 实际采纳口径（排除明确可见结构解释的候选），强 TruFor 候选采纳 B/C/D = 2/7、2/7、4/7；强 TruFor 仅因自然外观/无可见痕迹被否决 B/C/D = 1/1/0；双专家同区候选采纳 B/C/D = 3/7、1/6、4/7。`44747` C Fake/Uncertain→D Fake/Tampered（强 TruFor+高可靠+PIM 同区强响应被采纳）；`026 edited` C Fake/Uncertain→D Fake/Tampered（正确用 Imagen 水印作同区反证排除强候选 c2，并保留鸟形区域局部编辑判断）。局部 Tampered 检出 2→4/8，mask-bbox/pixel IoU 0.1288/0.1014→0.3005/0.241。
- **退化/遗留**：总体判对 14→13/16、局部正确 6→5/16、both 6→5/16；真图 FP 0/4、未编辑局部 FP 2/8 未改善。`0824` Real/Not tampered→Uncertain/Uncertain（首调 TruFor 无 PROBE，局部证据冲突并重复 PIM 跳过）；`024 original` Fake/Not tampered→Fake/Uncertain（未识别真实 Imagen 水印，强 TruFor c2 0.762/0.922 未采纳）；`Midjourney 303` Fake/Not tampered→Fake/Uncertain（仅 PROBE、两次 finish 未测局部，审计 continue-needed×2）；`026 original` 与 `SD15` 仍为未编辑局部 FP（水印/强候选误报未消除）。PIM 新/重定位候选采纳 2/18，定位改善事件 1（`67476` PIM c2 更准确定位仍未被采纳，最终 Uncertain）。
- **分数/峰值误用与审计**：严格离线误引用审计 D 3 样本/3 句（C 2/2，B 0）：`024 edited` 把 TruFor 图级 0.5006 当局部响应；`026 edited`/`55762` 把 PIM 峰值 0.9725/0.722 当区域响应（候选 mean 0.806/0.589）。PIM 未同区确认导致强 TruFor 降级 D 0（C 1），低 PROBE 冲突措辞 D 0（B 1）。统一新旧口径文字-动作审计：严格 B/C/D = 7/8/5，planning 不一致 B/C/D = 0/1/0；D 严格事件均为局部未测即 finish（44747、67476、SD15、Midjourney×2），无①/③/⑤类；旧报告仅 B2/C0，新口径重算同一 B/C 为 B7/C8，补出旧脚本漏检类别。
- **保留收益/成本**：明确局部疑点4张局部首调 C 3/4→D 4/4；首裁前两维均已测 3→6/16；主动补测 9→16；LAST CHECK 返回 12→6；单/双/三专家 C 1/4/11→D 1/6/9；PIM 调用 14→14；专家调用 42→40，轮次 112→97，输入/输出 token 2,204,613/45,778→2,001,880/38,727，端到端均值 183.7538→158.6137s。总体判断：本轮在采纳/融合与审计口径上有可验证改善，但正确率回退、水印与峰值误用仍存，不建议据此直接扩44或合main；完成16图停止等待审核。

## 文件入口

- `analysis/report.md`：完整报告（提示/证据包对比、四组指标、新增采纳/融合、统一审计、逐图路径/裁决、重点案例原始输出摘录与综合评价）；`analysis/summary.json`：机器可读汇总；`analysis/per_image_16.csv/json`：逐图四组与扩展字段；`analysis/cases.json/md`：重点案例完整原始对话/证据/LAST CHECK 反馈；`analysis/candidate_adoption_table.csv/json`：逐候选采纳表；`analysis/adoption_cases.json`：强候选/双专家/PIM/降级/误引用/低 PROBE 原始片段。
- `analysis/prompt_comparison.json`、`analysis/evidence_pack_comparison.json`、`analysis/prompts/`、`analysis/evidence_*_before/after.txt`：修改前后 actual prompts/请求/证据包/局部提示原文与 chars/tokens/sha16。
- `records.json/jsonl`、`run_meta.json`、`failures.json`、`run_status.json`、`batch_manifest.json`、`samples_16.json`、`scheduler.log`；原始分片 `runs/pilot3/`、`runs/rest13/`。
- 复现：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_dual_151.py`（自动 pilot3→rest13）；分析：`python scripts/analyze_deep_dual_151.py`。

## 状态

- 代码/测试、D 组 pilot3+rest13 16/16 真实运行、四组 A/B/C/D 分析（含逐图/候选采纳表/统一审计/提示与证据包 before-after）、文档更新已完成并推送当前分支。
- 完成16图后停止等待审核；不扩展剩余44、不合并 main、不开展 SFT 或200图复测。
