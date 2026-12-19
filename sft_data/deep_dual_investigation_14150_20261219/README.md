# §14.150 首调专家选择与停止调查策略优化实验（16张 A/B/C 对照）

## 范围与配置
- 分支：`codex/deep-investigation-state`；运行时修改提交 `25577cf9`（调查首调/停止/状态/动作一致性提示与测试）；分析脚本 `scripts/run_dual_14150.py`、`scripts/analyze_deep_dual_14150.py`、`scripts/analyze_deep_dual_14150_report.py`。
- 样本：复用 §14.147 `samples_16.json` 原16张；A=§14.141 正式 main（`deep_phased_investigation_14146_20261218/baseline_16.json`，历史复用）；B=§14.147 双目标版本（`deep_dual_investigation_14147_20261218/records.json`，历史复用）；C=§14.150 新运行（pilot3+rest13，均纳入统计）。
- 推理/专家配置不变：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，三专家 probe/trufor/pim，baseline60 专家缓存，max_new_tokens=2048，专家预算5，轮次预算9（6+3），FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=true，调查/正式裁决分离，独立 synthesis。未改专家阈值/缓存、控制器权限/工具去重/LAST CHECK 触发、候选区域提取/标签校验、正式裁决证据采纳策略；未新增关键词拦截或控制器检查。
- 运行时间：pilot3 `2026-12-19 13:45:00 → 13:54:16 CST`（3/3，0 failures，555.33s）；pilot3 自动校验通过后 scheduler 自动续跑 rest13 `13:54:16 → 14:34:22 CST`（13/13，0 failures，2406.44s）。环境：`NVIDIA vGPU-32GB, 32760 MiB`，torch 2.5.1+cu124/CUDA12.4/transformers5.14.0，cgroup limit 96636764160，峰值显存 29.11GB。
- 提示/请求核验（16/16 records prompt_artifacts 与 traces 实际首轮请求）：
  - 用户请求 before 207/117/`88c5a93948f0fa6f` → after 472/284/`1beb437b0d5975e9`；
  - 调查系统提示 before 51,127/10,617/`141d23d8da350928` → after 46,309/9,785/`5a327d00aa1c9466`（−4,818 chars/−832 tokens，约 −9.4%/−7.8%）；
  - 基础深判 44,569/9,526/`8270f418371e3fea`、正式裁决 44,174/9,359/`2ceea5e43b445c2e`、阶段切换 590/212/`a6eaafc2484b7648`、schema 369/111/`57f93864bcf8f928` 均保持不变；
  - LAST CHECK 返回模板 371/196/`a04bceeb22bd0362` → 292/153/`c6eb36c8f4bd0971`；finish 结构 1,451/270/`abfae00dc6a199ef` → 1,436/281/`00db8f18bbbb2d28`；finish 指引 492/97/`a54b743e6fa64e6a` → 501/104/`d21cecb7eff9080a`。

## 运行时改动摘要
- `user_requests.py`：新版深判双目标请求；明确两目标无固定调查顺序、工具列出顺序不代表优先级；首轮先观察原图，具体局部疑点优先局部专家（通用局部检查/异常图/可靠性可首调 TruFor；具体区域疑似填补/重绘/替换/生成式编辑可首调 PIM），无明确局部疑点或主要怀疑整图生成/全局纹理/语义异常可首调 PROBE；三位专家均保留自主首调权限。
- `mllm/message_builder.py`：
  - 重写调查阶段 header 与 Structure A/B：统一 `Visual Observation / Suspected Anomalies / Suspected Region / Tool Target & Hypothesis` 含义；具体局部异常不得同时写 `Suspected Region: none`，无具体疑点允许 none、不虚构；去掉 `e.g. probe` 固定示例与默认 probe 动作表述；明确五步继续/停止判断、6 类可停止/6 类值得继续典型情形、低可靠性不自动触发补测、PIM 能力边界与调用前说明、`PIM→TruFor` 路径、简洁 finish 说明与动作一致性。
  - 调查 prompt 中用简短 `EVIDENCE CONTEXT` 替换与尾部规则重复的长 `DEEP TASK` 段；基础深判与正式裁决提示 hash 完全不变；未修改正式裁决证据采纳规则。
- `state_machine/investigation_state.py`：状态改为区分 `Measured; measured: ...; available_for_review: ...`（已测量后剩余同类专家作为可选复核工具，不是待办任务）与 `Unmeasured; measured: none; available: ...`；不可调用时保留 `unused:` 记录、预算与允许动作同步，`prompt_state_lines` 同步。
- `state_machine/controller.py`：精简 LAST CHECK 返回/复核提示、状态注记与证据返回提示的解释义务（简要说明两目标有效证据、具体疑点与结束理由即可），动作契约、权限决定、触发逻辑、去重与预算不变。
- 测试：新增 `tests/test_deep_dual_investigation_14150.py`（3 项）并更新旧提示/状态断言；全量 `pytest -q`：1976 passed, 6 skipped。

## 核心结果（16张：4 Real / 12 Fake；8 编辑 / 8 未编辑）
| 指标 | A §14.141 main | B §14.147 dual | C §14.150 |
|---|---:|---:|---:|
| 总体正确 /16 | 14 | 13 | 14 |
| 真图 FP /4 | 0 | 1 | 0 |
| 总体弃权 /16 | 2 | 2 | 2 |
| 局部正确 /16 | 8 | 8 | 6 |
| 编辑局部 Tampered /8 | 4 | 4 | 2 |
| 未编辑局部 FP /8 | 1 | 1 | 2 |
| 编辑/未编辑局部弃权 | 1/8, 3/8 | 2/8, 3/8 | 4/8, 2/8 |
| both 正确 /16 | 8 | 7 | 6 |
| mask-bbox / mask-pixel IoU | .3256/.2768 | .3097/.2512 | .1288/.1014 |
| 首调 probe/trufor/pim | 14/2/0 | 15/1/0 | 11/2/3 |
| 最终单/双/三专家 | 1/11/4 | 0/0/16 | 1/4/11 |
| 首裁前两维均已测 /16 | 0 | 11 | 3 |
| 调查主动补测 / LAST CHECK后补测 | 0/18 | 22/10 | 9/17 |
| PIM 调用 /16 | 5 | 16 | 14 |
| 专家调用 / 模型轮次 | 35/80 | 48/110 | 42/112 |
| 输入/输出 token | 1,380,428/38,582 | 2,290,174/56,754 | 2,204,613/45,778 |
| 端到端均值/P95 (s) | 133.4/225.5 | 212.5/290.7 | 183.8/290.9 |
| 最终标签冲突/校验失败 | 0/0 | 1/1 | 0/0 |
| synthesis 完成 /16 | 16 | 15 | 16 |

- **首调与字段**：明确局部疑点4张中局部专家首调 1/4→3/4（仍漏 `3aac`：C 首轮写无明显异常→首调 PROBE）；具体异常却 `Suspected Region=none` 8/16→0/16；首调理由与动作一致 16/16；C 有 2 张具体异常但填写整图 `[0,0,1000,1000]`（55762、026 edited）。
- **停止与 PIM**：最终三专家 16→11、单/双 0/0→1/4、专家调用 48→42；PIM 总调用 16→14；§14.148 必要性 D 类 1/1→0/1、C 类 5/5→4/5（0858 跳过 PIM）、A 类保留 5/5，但 B 类 5/5 未降。首轮 finish 在1位专家后 5→10；其中 9/10 被 LAST CHECK 返回调查，故 LAST CHECK 返回调查 6→12 次、LAST CHECK 后补测 10→17 次、主动补测 22→9 次，早期 finish 并非都证据充分。
- **文字-动作一致性**：严格矛盾 2→0（B：`columbia sub19` finish 仍称需调用 PIM；`51724 edited` 称无需调用 PIM 却调用 PIM；C 均消失，`51724 edited` PIM 改为 LAST CHECK 返回后调用且无矛盾）；C 新增 planning 目标名不一致 1 例（`0824` turn4 写 PROBE 却调用 TruFor）。
- **重点案例**：`44747` B Fake/Tampered→C Fake/Uncertain（同调三位、TruFor/PIM 同区强响应仍未被采纳；证据采纳策略本轮未改）；`67476` 保持 Fake/Uncertain（首轮仅 PROBE 后提前 finish，LAST CHECK 返回后补 TruFor/PIM，A 类 PIM 保留但转被动）；`0858` 保持 Real/Not tampered 且 PIM 从调用变跳过（但触发 3 次 LAST CHECK，仍仅 probe+trufor）；`columbia sub19` 保持单 TruFor 结案，B Uncertain/Tampered→C Fake/Tampered 且校验失败消失；`51724 authentic` 首调 PIM+TruFor（仍 Uncertain/Uncertain）；`024 edited` 首调 PIM 后由 Tampered→Not tampered（局部退化）；`3aac` 仍首调 PROBE、整体由 Fake/FP→Uncertain 仍非正确；`0824` 保持 Real/Not tampered；`026` original 新增局部 Tampered 误报、edited 保持局部未检出。
- **总体评价**：首调选择、Suspected Region 一致性、严格文字-动作矛盾与最终标签稳定性改善；但局部检出/FP/IoU 明显退化，且早期 finish 大量依赖 LAST CHECK 拉回、B 类 PIM 未减、总 PIM 仍 87.5%。局部回退涉及本轮按要求未改的强局部证据最终采纳/PROBE-局部关系/PIM 返回解释，需下一阶段处理；本轮不建议扩剩余44或合并 main。

## 文件入口
- `analysis/report.md`：完整报告（提示对比、三组指标、16张逐图表、11个重点案例原始输出摘录与综合判断）；`analysis/summary.json`：机器可读汇总；`analysis/per_image_16.csv/json`：逐图三组与非标字段/停止/PIM/动作审计；`analysis/cases.json`：重点+变化样本完整原始对话/证据/LAST CHECK 反馈；`analysis/prompt_comparison.json` 与 `analysis/prompts/`：修改前后 actual prompts/请求/finish/LAST CHECK 模板与 chars/tokens/sha16。
- `records.json/jsonl`、`run_meta.json`、`failures.json`、`run_status.json`、`batch_manifest.json`、`samples_16.json`、`scheduler.log`；原始分片 `runs/pilot3/`、`runs/rest13/`（records/traces/run_meta/prompt_comparison/prompts/run.log）。
- 复现：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_dual_14150.py`（自动 pilot3→rest13）；分析：`python scripts/analyze_deep_dual_14150.py`。

## 状态
代码/测试、pilot3+rest13 16/16 真实运行、三组分析/逐图/案例/提示对照与文档已完成；本轮完成16图后停止等待审核，暂不扩剩余44、不合并 main、不开展 SFT 或200图复测。
