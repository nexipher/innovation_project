# §14.147 深判双调查目标与结束调查策略实验（原16张代表样本 A/B/C 对照）

## 范围与边界
- 分支：`codex/deep-investigation-state`；代码提交：`8ec469f5`（双目标用户请求、调查阶段提示、LAST CHECK 动作一致性反馈、回归测试）；分析脚本 `scripts/analyze_deep_dual_14147.py`；实验运行复用 §14.146 相同的 `scripts/run_deep_phased_14146.py` 配置（仅 arm 不同）。
- 样本：沿用 §14.114/§14.115/§14.124 原16张代表样本清单 `samples_16.json`；A=§14.141 Base（复用 §14.146 `baseline_16.json`，未重跑）；B=§14.146（复用 §14.146 records，未重跑）；C=§14.147 新运行（pilot3 + rest13，均纳入正式统计）。
- 配置：Qwen3-VL-8B-Instruct Base `0c351dd0`、BF16、greedy、non-thinking、JPEG-q95、三专家 PROBE/TruFor/PIM、baseline60 专家缓存；单次生成 `max_new_tokens=2048`、专家预算5、轮次预算9（6+3）、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、分离阶段开启、独立 synthesis `natural_report_v3`/1024 均不变；未改专家分数阈值/候选区域策略/局部裁决语义/schema，未继承 §14.144 修改；未扩60图、未做 SFT/200图、未合并 main。
- 实际运行时间：pilot3 `2026-12-18 15:09:26 → 15:19:53 CST`（3/3，0 failures）；rest13 `15:20:19 → 16:06:39 CST`（13/13，0 failures）。环境 NVIDIA vGPU-32GB（32760MiB）/torch 2.5.1+cu124/CUDA12.4/transformers5.14.0；基线与历史 A/B 环境见 run_meta.json。

## 修改内容（实际投递已核验）
- 用户请求：实际首轮用户请求由旧请求（63 chars/38 tokens/`0b467349a8676bec`）改为 §14.147 双目标请求（207 chars/117 tokens/`88c5a93948f0fa6f`，+144/+79），明确分别回答总体造假与局部内容编辑定位两个问题、两问题独立调查、即使总体 Fake 仍需判断局部编辑、自主选择专家并分别给出判断/证据/不确定性。`build_messages`/`QwenVLClient`/`Qwen3VLClient`/`main.build_pipeline`/`SessionLogger`/trace 全部同步；B 与 C 实际 trace 首轮 prompt_text 提取核验均分别精确等于旧/新请求（before=True, after=True）；快判请求保持旧版不变。
- 调查阶段 system：46,026→51,127 chars、9,696→10,617 tokens（+5,101/+921），sha16 `6e9917b484025331`→`141d23d8da350928`；写入两独立调查目标、整体 AI 生成图也可能有后续局部编辑、PROBE 高分不能代替局部调查、可靠局部证据可同时支持局部 Tampered/总体 Fake、独立性不等于固定调用数、未测目标/已测目标的继续或结束依据（TruFor 充分可靠可直接采纳无需 PIM；具体疑点可调 PIM；PIM 首调不足可调 TruFor；可靠局部测量无异常可结束；无最低调用数/控制器不强制两维或 PIM）；`finish_investigation` 要求分别说明总体/局部目标的证据与限制及为何剩余工具无法改善判断/定位/解释。
- `finish_investigation` 提示块：1,781→2,344 chars、346→441 tokens（+563/+95），sha16 `49557806432fa29c`→`e1bcd97e69a40649`；LAST CHECK 返回模板 250→371 chars、122→196 tokens（+121/+74），sha16 `007b80041340e8fc`→`a04bceeb22bd0362`；正式裁决 system（44,174/9,359/`2ceea5e43b445c2e`）、阶段切换模板（590/212/`a6eaafc2484b7648`）、verdict schema（369/111/`57f93864bcf8f928`）、冻结深判基础提示（44,569/`8270f418371e3fea`）保持不变。
- LAST CHECK 动作一致性：分离阶段统一按权限动作生成/合并反馈；允许补测返回调查时只允许调用当前允许专家或 `<finish_investigation>`、保留具体缺失证据并删除“重新输出 `<verdict>`”等冲突指令；rewrite-only 只要求依据已有证据重交合法 `<verdict>` 且无工具调用指令；多项复核合并共用单一动作头。审计结果：B normal 13 条中 13 条含冲突/缺 finish 指令，rewrite-only 13 条 0 冲突；C normal 6 条全部 0 冲突且含两目标与 finish 指引，rewrite-only 10 条 0 冲突。修复 `local_closing` final 误用 normal note 的问题；保留 LAST CHECK 触发、权限决定、去重与预算逻辑。

## 核心结果（16张：4 Real / 12 Fake；8 编辑 / 8 未编辑）
| 指标 | A §14.141 Base | B §14.146 分离 | C §14.147 双目标 |
|---|---:|---:|---:|
| 总体判对 /16 | 14 | 13 | 13 |
| 总体弃权 | 2 | 1 | 2 |
| 真图 FP /4 | 0 | 2 | 1 |
| Fake 检出 /12 | 12 | 11 | 11 |
| 局部 Tampered 检出 /8 | 4 | 4 | 4 |
| 未编辑局部 FP /8 | 1 | 2 | 1 |
| 编辑局部弃权 /8 | 1 | 3 | 2 |
| 未编辑局部弃权 /8 | 3 | 2 | 3 |
| 局部正确 /16 | 8 | 8 | 8 |
| 总体+局部同时判对 /16 | 8 | 8 | 7 |
| mask-bbox IoU（编辑8，缺失=0） | 0.3256 | 0.4011 | 0.3097 |
| mask-pixel IoU（编辑8，缺失=0） | 0.2768 | 0.3097 | 0.2512 |
| 最终单/双/三专家 | 1/11/4 | 1/1/14 | 0/0/16 |
| 专家调用总数（实际测量） | 35 | 45 | 48 |
| 模型轮次总数 | 80 | 118 | 110 |
| 输入/输出 token 合计 | 1,380,428 / 38,582 | 2,472,188 / 60,820 | 2,290,174 / 56,754 |
| 端到端均值 / P95 (s) | 133.36 / 225.45 | 234.30 / 396.17 | 212.51 / 290.70 |
| synthesis 完成 /16 | 16 | 16 | 15（1 skipped_invalid_verdict） |

- **自主调查（B→C）**：首位专家返回后立即 finish 14/16→5/16；首正式裁决前局部已测 4/16→12/16、两维均已测 2/16→11/16、已测≥2专家 2/16→11/16；调查阶段主动补测 4→22 次；首调 probe/trufor/pim：B 14/2/0→C 15/1/0。
- **被动复核（B→C）**：LAST CHECK 后补测 25 次（13 样本）→10 次（5 样本）；返回调查 13→6 次（13→5 样本）；rewrite-only 13→10 次；复核轮次 26→16；纯裁决重写 14→13；finish 次数 29→22。LAST CHECK 推动调查的样本比例 81.2%→31.2%。
- **结案结构**：C 16/16 最终均调用三位专家（0 单专家/0 双专家），且 16/16 前两位专家已覆盖整图+局部两维后仍调用第三位；11/16 在首次 finish 前已自主调完三位（`probe→trufor→pim`），5/16 首位专家后 finish（55762/026 bird original/0824/Midjourney303/columbia sub19），后续经 LAST CHECK 返回补齐。说明 C 从 B 的“机械提前 finish”转为“机械调用三位”，未保留 A/B 的合理单/双专家结案（B 单 TruFor：columbia sub19；双专家：51724 authentic）。
- **PIM**：调用样本 5→15→16，次数 5→15→16；首裁前 0→2→11，LAST CHECK 后/首裁后 4→13→5，复核返回后调用 0→13→5；C PIM 几乎成为三位固定调用的一员（其中 11 次在首正式裁决前）。
- **成本（B→C）**：专家调用 45→48（均值 2.812→3.0，受 16/16 三位影响）；模型轮次 118→110（均值 7.375→6.875）；阶段轮次 investigation 74→72、verdict 44→38、review 27→20（review_investigation 13→6、review_verdict 14→14）；输入 token −7.4%、输出 −6.7%、端到端均值 −9.3%、P95 −26.6%；调查均值 221.91→200.77s、synthesis 均值 12.29→11.64s；格式重试 6→4、截断 4→4、协议违规/提前 verdict/阶段拒绝/预算耗尽均 0；重复调用跳过请求 2（44747、0824）；**verdict 校验失败 1/16**（columbia sub19 edited：LAST CHECK rewrite-only 后仍提交非法 `Uncertain/Tampered`，用尽 9 轮，synthesis skipped_invalid_verdict；不是协议/工具调用错误）。
- **稳定性/状态**：C 16/16 完成、0 failures、状态与真实证据对账一致 16/16、frozen/evidence_chain preserved 16/16、synthesis 完成 15/16；快照节点 initial16、expert_call_before/after 各50、finish22、phase_switch22、formal_verdict35、last_check_feedback16、last_check_return6、final_closure16。

## 重点样本与逐图
- AutoSplice 44747：A/B/C `Fake/Tampered`，C 首次 finish 前三位全调、无 LAST CHECK、IoU 保持 0.8034/0.6073；67476：A/B `Fake/Tampered`→C `Fake/Uncertain`（局部退化，IoU 0.8456/0.5917→0/0，C 首次 finish 前三位全调）；55762：A/B `Fake/Not tampered`→C `Fake/Tampered`（改善，IoU 0→0.0407/0.0423；C 仍首位 probe 后 finish，LAST CHECK 返回后补齐局部）。
- EditBench 024 original：A `Fake/Uncertain`→B/C `Fake/Not tampered`（保持）；024 edited：A `Fake/Tampered`→B `Fake/Uncertain`→C `Fake/Tampered`（恢复，IoU 0→0.6443/0.5904）；026 bird original：A/B `Fake/Not tampered`→C `Fake/Uncertain`（退化；C 首位 probe 后 finish，LAST CHECK 返回后调局部仍 Uncertain）；026 bird edited：A `Fake/Uncertain`→B `Fake/Tampered`→C `Fake/Not tampered`（退化，IoU 0.5702/0.5095→0）；110 gecko edited：A `Fake/Not`、B `Uncertain/Uncertain`→C `Fake/Uncertain`（总体改善、局部仍 Uncertain，IoU 0）。
- MNW 0824：A `Real/Not`、B `Fake/Tampered`→C `Real/Not`（修复真图/局部 FP）；GenImage 3aac：A `Uncertain/Uncertain`、B `Real/Not`→C `Fake/Tampered`（新增真图FP+局部FP，退化）；AutoSplice 51724 authentic：A `Uncertain/Uncertain`、B `Fake/Tampered`→C `Uncertain/Uncertain`（去除 FP，仍弃权）；Columbia sub19 edited：A/B `Fake/Tampered`（B 单 TruFor）→C `Uncertain/Tampered`（局部保持且 IoU 0.9894/0.7693 保持，但失去单专家结案、总体转弃权并出现 verdict 校验失败）。
- 逐图三组表/案例原文：`analysis/report.md`（§5 三组表、§6 重点样本简评+首次 finish 原文/调用依据/LAST CHECK 反馈原文）、`analysis/per_image_16.csv/json`、`analysis/cases.json`。

## 六问结论（详见 report §7）
1. **增加首裁前自主调查？是。** 局部已测 4→12/16、两维已测 2→11/16、≥2专家 2→11/16、首位后立即 finish 14→5/16、调查阶段主动补测 4→22 次。
2. **降低 LAST CHECK 被动推动？是。** 后补测 25→10 次、返回调查 13→6 次、样本 13→5/16（81.2%→31.2%）、复核轮次 26→16。
3. **保留合理单/双专家结案？否。** C 单/双/三=0/0/16（A 1/11/4、B 1/1/14）；16/16 前两位已覆盖两维仍调第三位；合理单 TruFor（columbia sub19）与双专家（51724 authentic）均未保留，转成固定三位调用。
4. **改善检测/局部检出/定位？部分改善但整体未提升。** 真图FP 2→1、局部FP 2→1、编辑局部弃权 3→2、局部 Tampered 4→4、总体判对 13→13；但 both 8→7，bbox IoU 0.4011→0.3097、pixel IoU 0.3097→0.2512；新增 3aac 真图FP并丢失 67476/026 edited 等局部检出，024 edited/55762 获改善；焦点样本混合。
5. **减少 §14.146 额外轮次与推理成本？小幅是。** 模型轮次 118→110、阶段 review 27→20、输入 token −7.4%、输出 −6.7%、端到端均值 −9.3%、P95 −26.6%；但专家调用 45→48 且出现 1 例 verdict 校验失败/15 完成 synthesis。
6. **值得扩原60图完整回归？暂不建议。** 自主性与被动依赖明显改善且成本略降，但“机械三位/无单双结案”“both/IoU 回退”“1/16 verdict 校验失败”“局部T未提升”均未满足扩量前提；建议先校准两目标独立下的停止/避免机械第三位与真实图/定位校准，再评估60图。

## 文件入口
- `analysis/report.md`：完整报告；`analysis/summary.json`：机器可读汇总；`analysis/per_image_16.csv/json`：逐图三组对照；`analysis/cases.json`：重点/变化样本完整原始 MLLM 输出、调用依据、LAST CHECK 反馈原文；`analysis/prompt_comparison.json` 与 `analysis/prompts/`：修改前后用户请求、system、finish 提示、LAST CHECK 模板/反馈原文及 chars/tokens/sha16 变化。
- `records.json/jsonl`、`run_meta.json`、`failures.json`、`samples_16.json`、`baseline_16.json`；原始分片 `runs/pilot3/`、`runs/rest13/`（records、traces、run_meta、run.log）。
- 复现运行：`FORENSIC_ALLOW_GPU=1 python scripts/run_deep_phased_14146.py --samples sft_data/deep_dual_investigation_14147_20261218/samples_16.json --out sft_data/deep_dual_investigation_14147_20261218/runs/rest13 --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache --arm deep_dual_14147 --start 3 --limit 13`（pilot3 用 start0/limit3）；分析：`python scripts/analyze_deep_dual_14147.py`。

## 状态
代码/测试、pilot3+rest13 16/16 真实运行、三组统计/逐图/案例/提示对照与文档已完成；本轮停止等待审核，暂不扩60图、不合并 main、不开展 SFT 或200图复测。
