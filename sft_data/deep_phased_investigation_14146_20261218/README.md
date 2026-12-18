# §14.146 深判调查与裁决分离实验（原16张代表样本 A/B 对照）

## 范围与边界
- 分支：`codex/deep-investigation-state`；代码提交：`57532697`（阶段分离/快照/权限同步/提示/测试）、`f2ddd7d0`（token 计数修复）、`0c4cc18f`（16样本清单与§14.141基线）、`3f2a4d11`/`128022d4`/`bb0adfea`（分析脚本与报告修正）。
- 样本：沿用 §14.114/§14.115/§14.124 原16张代表样本清单（`samples_16.json`）；A 组从 §14.141 正式60图结果按 `sample_id` 提取（`baseline_16.json`，未重跑）；B 组 2026-12-18 真实运行（pilot3 + rest13，均纳入正式统计）。
- 配置：Qwen3-VL-8B-Instruct Base `0c351dd0`、BF16、greedy、non-thinking、JPEG-q95、三专家 PROBE/TruFor/PIM、baseline60 专家缓存；单次生成 `max_new_tokens=2048`、专家调用预算 5、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、独立 synthesis `natural_report_v3`/1024 均不变。仅实验组开启 `FORENSIC_DEEP_SEPARATED_PHASES=1` 并将模型轮次预算 6→9（+3，为 finish/正式裁决/LAST CHECK 返回预留空间）。关闭开关保持 §14.145 行为与冻结提示（44,569 chars/`8270f418371e3fea`）。
- 未改快判/专家阈值/解码/独立 synthesis/标签集合；未扩60图、未做 SFT/200图/千图、未合并 main。

## 阶段与提示变化（实际投递，详见 analysis/prompts/ 与 analysis/prompt_comparison.json）
- 调查阶段 system：46,026 chars / 9,696 tokens / `6e9917b484025331`（较 Base +1,457 chars / +170 tokens），将动作结构替换为 `<call_x>` 或 `<finish_investigation>`，不含正式 verdict schema。
- 正式裁决阶段 system：44,174 chars / 9,359 tokens / `2ceea5e43b445c2e`（-395 chars / -167 tokens），保留当前深判裁决语义/schema 并禁用工具调用结构。
- 阶段切换模板 590 chars/212 tokens/`a6eaafc2484b7648`；LAST CHECK 返回调查模板 250 chars/122 tokens/`007b80041340e8fc`；verdict schema 行 369 chars/111 tokens/`57f93864bcf8f928`。
- 注：pilot3 初版 run_meta/prompt_comparison.json 的 token 计数函数把 BatchEncoding 的键数 2 误当 token 数；已在 rest13 前修复，合并分析 `analysis/prompt_comparison.json` 与 `run_meta.json` 使用重算后的正确 token 数（逐字原文不变），pilot3 原始 run_meta 保留并已在此注明。
- 每次证据返回与阶段切换投递客观状态块（status/measured/remaining/unused、当前阶段、当前允许动作、预算；注明 Measured 不代表证据充分/支持标签）；原文示例保存在 `analysis/prompts/example_*`。

## 核心结果（16张：4 Real / 12 Fake；8 编辑 / 8 未编辑）
| 指标 | A §14.141 Base | B §14.146 分离 |
|---|---:|---:|
| 总体判对 /16 | 14 | 13 |
| 总体弃权 | 2 | 1 |
| 真图 FP /4 | 0 | 2 |
| Fake 检出 /12 | 12 | 11 |
| 局部 Tampered 检出 /8 | 4 | 4 |
| 未编辑局部 FP /8 | 1 | 2 |
| 编辑局部弃权 /8 | 1 | 3 |
| 未编辑局部弃权 /8 | 3 | 2 |
| 总体+局部同时判对 /16 | 8 | 8 |
| mask-bbox IoU（编辑8，缺失=0） | 0.3256 | 0.4011 |
| mask-pixel IoU（编辑8，缺失=0） | 0.2768 | 0.3097 |
| 最终单/双/三专家 | 1/11/4 | 1/1/14 |
| 专家调用总数 | 35 | 45 |
| 模型轮次总数 | 80 | 118 |
| 端到端均值 s | 133.36 | 234.30 |

- 自主行为：B 16/16 finish（共29次）；初始 finish 时已测专家数分布 1:14、3:2（即 14/16 仍在首位专家后结束调查）；首正式裁决前两维均已测 2/16（A 0/16），首裁前≥2位专家 2/16（A 0/16）；调查阶段主动补测 4 次（仅 0824、3aac 两张真实图）vs A 0；LAST CHECK 后补测 25 次（13样本）vs A 18 次（15样本），LAST CHECK 返回调查 13 次、rewrite-only 13 次、纯裁决重写 14 次。
- PIM：B 调用 15/16 样本（A 5/16），其中首正式裁前 2 次、LAST CHECK 后 13 次（A 首裁前 0、LAST CHECK 后 4、首裁后其他自主 1）；PIM 增加但未转化为首裁前主动复核。
- 稳定性：B 16/16 完成、0 failures、状态与证据对账一致 16/16、协议违规 0、提前 verdict 0、正式阶段调用/重复 finish 拒绝 0、预算/强制结案 0、格式重试 6、截断 4、synthesis 完成/冻结保持/证据链保持 16/16；快照节点：initial 16、expert_call_before/after 各45、finish 29、phase switch 29、formal_verdict 43、last_check_feedback 26、last_check_return 13、final_closure 16。
- 变化样本：改善 3（eb_gen_024_cat__original、eb_gen_026_bird__edited、genimage__Real__3aac7d1b...）；退化 4（eb_gen_024_cat__edited、mnw__Real__DIV2K_valid_HR__0824__q95、eb_gen_110_gecko__edited、genimage__Midjourney__303_midjourney_198__q95）；标签变化 10。
- 结论：阶段协议/提示切换/快照/权限同步工程正常，但本轮 Base 模型仍普遍在首位专家后立即 finish，未减少 LAST CHECK 被动补测（18→25），最终三专家调用升至14/16；总体判对 14→13、真图FP 0→2、局部FP 1→2、IoU略升，成本显著增加（端到端 +75.7%）。不建议直接扩60图或合并 main；需先针对“过早 finish”与“真实图局部过度采纳”做受控提示/决策校准。

## 文件入口
- `analysis/report.md`：完整报告（配置/提示对照、判断/自主/成本指标、16图逐图对照、6个代表性案例含原始输出/工具证据/阶段转换、重点问题回答、结论限制）。
- `analysis/summary.json`：机器可读汇总；`analysis/per_image_16.csv/json`：逐图对照；`analysis/cases.json`：案例原文；`analysis/prompt_comparison.json` 与 `analysis/prompts/`：前后提示、状态提示、阶段切换/返回原文及 chars/token 统计。
- `records.json/jsonl`、`run_meta.json`、`failures.json`：合并16图记录/元数据（pilot3+rest13）；原始分片 `runs/pilot3/`、`runs/rest13/`（records、traces、prompt files、run_meta、run.log）。
- `samples_16.json`、`baseline_16.json`：样本清单与 A 组基线。
- 复现分析：`python scripts/analyze_deep_phased_14146.py`；运行：`FORENSIC_ALLOW_GPU=1 python scripts/run_deep_phased_14146.py --samples ... --out ... --cache-dir ... --start ... --limit ...`。

## 状态
本轮完成代码实现/测试、pilot3+rest13 共16张真实运行、离线统计/逐图/案例与文档后停止；等待审核，不扩完整60图、不合并 main、不开展 SFT 或200图复测。
