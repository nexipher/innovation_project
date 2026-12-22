# §14.163 证据检查误报、格式解析/重试工程修复与12张代表样本验证（2026-12-21）

分支：`codex/deep-inference-acceleration`（基于 `8bca1660`，未合并 main）。本轮仅修复原始串行与 vLLM 共用的工程问题；**未修改**鉴伪策略、专家调用权限、证据采纳标准、模型权重（Qwen3-VL-8B-Instruct `0c351dd0`）、提示词、生成参数（调查 2048 / synthesis 1024、greedy/temperature0/非thinking、无采样或重复惩罚改动，未提高至 4096），未开展真实在线专家/SFT/新200图；分支等待复核，main 未动。

## 1. 修改文件与修复逻辑

| 文件 | 修复内容 |
|---|---|
| `utils/evidence_ledger.py` | ① 数值角色绑定改为按数字所在子句与直接关联字段判断：处理并列子句（且/并且/同时/而/但）、括号、否定、面积百分比；阈值词直邻数字才绑定 threshold；支持“异常响应0.85，且可靠性0.92”“高响应区域约占画面12%”“局部异常分数0.73，未发现其他高响应区域”“判定阈值（0.5）”。② 条件/假设/未测说明（`CONDITIONAL_HYPOTHESIS`、扩展 `NON_EXECUTION_*`）不当作已执行结果；仅实际断言专家返回结果才检查。③ 修复规则阈值上下文：中文比较词仅在本子句有规则/阈值语境时生效，合法阈值比较（0.75/0.6等）不判 invent；`ENUMERATOR` 覆盖冒号后/全角括号列表序号；候选计数/量词不是测量；`_matches` 同时允许按展示精度的四舍五入与（>=2位小数）截断，仍拒绝明显错误/虚构值；处理比较标准句“响应未达强候选标准（0.533418）”（数值为实测响应，非阈值）；合并候选的 `overlap.*`/mask IoU 跨测量来源共享；否定方向短语“非真实/未支持/未达到”等不误判方向冲突。 |
| `utils/format_quality.py`（新增） | `detect_degenerate_repetition` 检测重复段落、周期性尾部循环、尾部大量重复句子；保守阈值避免正常长文本误报。 |
| `utils/parser.py` | ① 新增统一 `diagnose_format`：区分 `unclosed_output`、`multiple_actions`（多调用/多裁决/调用+裁决）、`missing_required_block`（缺失 planning/reasoning 或 verdict/call 等必要结构）、`invalid_json`、`truncated_generation`、`repetition_degenerate`；同时可带多个 flags 并给出针对性中文纠正。② 新增确定性结构修复 `repair_structural_output`：仅当唯一完整合法动作/verdict 只缺少闭合标签（如缺 `</reasoning>` 后接完整 `<verdict>...</verdict>`，或完整 verdict JSON 缺 `</verdict>`），JSON 合法且六个核心字段完整、无冲突时插入闭合标签；插入后逐字节验证删除插入标签可还原原始输出，不修改模型标签/分数/理由/候选/工具选择；不完整、歧义、多动作不修复。③ `validate_tag_structure` 委托 `diagnose_format`，客户端/Parser 接受条件一致。 |
| `mllm/qwen_client.py` | 重试循环内先尝试结构修复再诊断；保留每次尝试原始 `raw_output`，另存 `effective_output`/`repaired_output`/`repair_type`/`repair`/`parsed_verdict`/诊断代码与重复标记；normal/final 契约统一；对截断/退化重复给出停止重复、基于已有证据输出简洁完整合法动作/裁决、不重复调用已执行专家、保留执行状态的针对性纠正；预算/采样参数不变。 |
| `state_machine/controller.py` | ① 主循环应用与客户端/Parser 相同格式契约（真实 Qwen/vLLM 客户端以 `_last_attempt_valid` 及同一诊断判定）；旧脚本测试替身仅对 normal 缺失块保留兼容；多动作仍走原协议拒绝分支，未闭合输出给出准确格式错误而非“同时多个动作”。② 记录 `metadata.format_diagnoses` 与 `controller_format_repairs`（原始输出、修复类型、插入标签、解析结果）。③ 保留 final-only/LAST CHECK 纠正/强制结案轮中禁止工具调用的既有拒绝审计（`tool_call_refused`/权限拒绝记录），非法调用不执行不采纳。④ `_same_region_citation_findings`：PIM/TruFor 未测说明与条件假设（尚未测量/未调用/当前无/若…）不再误报双专家同区支持；真实双专家同区引用、单来源候选错称同区仍检查。 |
| `tests/test_engineering_fixes_14163.py`（新增） | 19 项回归与反例测试：角色/面积/条件假设/阈值/截断容忍/序号计数、同区假设与真实错误、格式分类、缺闭合修复与拒绝不完整/歧义/多动作、重复检测、客户端修复日志与 normal/final 契约、截断定向纠正、控制器未闭合不误记协议违规、比较标准句新回归。 |
| `scripts/validate_14163_offline.py`（新增） | §14.161/§14.162 保存输出与证据链离线回放，生成逐条修改前后结果与统计。 |
| `scripts/run_14163_validation.py`（新增） | 12 张代表样本真实推理 A（Transformers串行）/B（vLLM c4+Prefix Cache开，fresh server/seed0）。 |
| `scripts/analyze_validation_14163.py`（新增） | 新 A/B 与 §14.161 A0/B0、§14.162 B1–B3 同图对照分析。 |

## 2. 离线回归验证

产物：`offline/offline_regression.json`、`offline/offline_regression.md`（逐条结果）。

### 2.1 证据引用检查（复用 §14.161/§14.162 原始输出与证据链）
- §14.162 发现的 **16 个证据检查异常会话**：修改前 30 行运行时 findings（11 failed + 5 pass_after_correction）；修改后对 `original_closing` 与 `last_closing` 重跑新 ledger + 同区/结构化区域检查均为 **0 defect**。
- **消除误报 30/30 行，16/16 会话**；仍未解决误报 **0**；ledger candidate findings 残余 **0**。
- 覆盖指定案例：B0 51724 edited 条件假设；Wukong、Glide、MNW0858（及 MNW0857/0824、40747 等）字段绑定；B0 62b0、B1 026_bird 同区引用（2/2 消除）；columbia sub19 / Midjourney / ADM / 44747 / eb70b946 等阈值、计数、序号、截断舍入、方向误判。
- 真实错误反例 7/7 仍识别：真实虚构未调用专家结果、错误数值（fabricated_value）、错误专家/字段归属、错误区域归属/单来源同区双专家声明、非法 JSON、多动作冲突、不完整裁决字段拒绝修复。
- 额外真实运行发现并修复：“响应未达强候选标准（0.533418）”被误当规则阈值；修复后实测响应引用不误报，`强候选标准（0.533418）即强候选`等真正虚构阈值仍报 `unsupported_rule_threshold`，错误响应值（如 `TruFor 的 c1 响应未达强候选标准（0.999）`）仍报 `fabricated_value`。

### 2.2 格式解析/结构修复
- B2 3aac 与 B2/B3 EditBench016 edited 失败尝试 14 条：`repetition_degenerate` 8、`missing_required_block` 4（裸 verdict normal 契约）、`unclosed_output` 2。
- **可直接恢复完整裁决 2 条**：B2/B3 eb016 edited turn4 仅缺 `</reasoning>` 的 515-token 完整 Fake/Tampered verdict，`repair_type=insert_closing_reasoning_before_verdict`，原输出保留、内容逐字节保留（`content_preserved=true`）、解析结果 `Fake/Tampered/suspicious_regions_n=1`、修复前后决策内容相等；**决策内容改变 0**。
- 仍需模型重试：12 条/3 个样本（3aac 截断循环与 normal 裸 verdict；eb016 turn2 截断循环）。
- 反例：缺字段/歧义/多动作/非法 JSON 均失败不修复。

### 2.3 重复生成/截断
- §14.162 审计 66 条格式/截断问题（56 条真截断 + 10 条仅格式）；56/56 截断全部检出退化重复并产生针对性纠正；56 条真截断无确定性结构修复恢复（0/56），仍需模型重试 56/56；全部 66 条中仅 eb016 两条 format-only 完整裁决可修复（2/66），共 64 条需重试。
- 截断生成预算均保持 `2048/2048`（56条）；format-only 条目 max_new_tokens 均 2048；**0/1682 条已成功保存调用被误报为退化重复**。
- 未改变 temperature/采样/重复惩罚，未提高预算至 4096。

## 3. 真实推理验证（12 张代表样本）

清单：`validation_manifest.json`（从 §14.162 固定诊断集选取12张，覆盖证据误报、截断/重复、未闭合、局部证据冲突、正常对照；原诊断顺序）；缓存 `expert_cache/probe_cache.json` 与 §14.161/§14.162 相同（sha256 `b539b2a2...`），TruFor/PIM 缓存目录相同。A=Transformers 原始串行；B=vLLM 并发4+Prefix Cache开 fresh server/seed0，参数与 §14.161/§14.162 B 相同。

产物：`A_serial/`、`B_vllm_c4_pc_on/`、`analysis/validation_comparison.{json,md}`、`analysis/validation_per_sample.csv`。

| 指标 | A 新（修复后串行） | B 新（修复后vLLM c4） | 参照 |
|---|---:|---:|---|
| 完成/失败 | 12/12, 0失败 | 12/12, 0失败 | — |
| 墙钟/耗时 | wall 921.75s；样本elapsed均值75.953s(sum 911.436) | 批处理297.876s + 冷启动46.127s = total 344.1s；elapsed均值79.163s(sum 949.961) | A0 76.521s/918.255；B0 95.19s；B1–B3 92.341/104.843/74.202 |
| evidence_check | pass 12；failed 0；误报0 | pass 11；failed 1；误报0 | B0 3 nonpass(7行)；B1 2(4)；B2 1(1)；B3 1(2) |
| 格式重试/截断 | 1 / 1（51724 repetition_degenerate→定向纠正后恢复；recovery） | 3 / 3（51724、3aac、eb016 均 repetition_degenerate→定向纠正1次恢复） | B0 3/3；B1 4/4；B2 9/7；B3 2/1 |
| protocol violations / repairs | 0 / 0 | 0 / 0（本轮模型未出现缺闭合完整裁决，修复由离线B2/B3案例验证） | B2旧2次误判已消除 |
| verdict_validation_failed / budget_exhausted | 1（Glide 既有 Uncertain/Tampered 模型组合问题）/0 | 0 / 1（67476 edited 7轮达预算，最终Fake/Uncertain，synthesis完成） | A0 vvf1；B1-B3 vvf0/0/1 |
| synthesis完成 | 11/12（Glide invalid verdict skip） | 12/12 | A0 11/12；B0 12/12；B1 12；B2 11；B3 11 |
| 总体正确 | 11/12 | 10/12 | A0 11/12；B0 10；B1 9；B2 10；B3 10 |
| 局部正确 | 8/12 | 8/12 | A0 8；B0 5；B1 8；B2 8；B3 8 |
| 联合正确 | 8/12 | 7/12 | A0 8；B0 5；B1 7；B2 7；B3 7 |
| 定位 bbox IoU / hit | 0.2743 / 0.600 | 0.2682 / 0.600 | A0 .2743/.6；B0 .0283/.2；B1 .1423/.4；B2 .1506/.2；B3 .2646/.4 |
| 专家调用均值 | 2.083（probe→trufor 11，probe→trufor→pim 1） | 2.083（probe→trufor 9，probe→trufor→pim 2，probe 1） | B0 2.167；B1 2.167；B2 2.25；B3 2.083 |

- **B 新唯一 evidence_check 失败为真实错误，不是检查器误报**：`genimage__Wukong__425` 模型输出 `suspicious_regions bbox [200,300,400,500]` 引用 probe（整图）与 TruFor低分(0.0315，无候选)，`structured_region_citation` 判其未匹配已投递局部候选、非局部专家token不能作为局部支持；纠正后仍保留，属模型自身证据判断/区域归属问题。原有检查器误报未复现；旧 B0/B1–B3 在其余样本上的 field/阈值/同区FP在新B中未再出现。
- **格式/重试**：4 次截断（A 1、B 3）均为调查 2048 退化循环，客户端定向纠正后各 1 次重试恢复合法动作/裁决；无旧式“未闭合被当作同时多动作”协议违规；新 A/B 调查预算全部 `2048`、synthesis 预算全部 `1024`，generation参数未改。
- **A/B一致性与旧结果**：新A vs 新B verdict同10/12、local同8/12、联合同8/12、顺序同8/12、bbox同9/12，说明修复工程问题后 vLLM c4 并发运行间/后端差异仍在。新A vs A0 verdict同12/12、local同11/12、顺序12/12、bbox12/12，准确率指标完全相同（11/8/8）；唯一local差异为51724 edited（A0 Not tampered→新A Uncertain，局部均错；该样本新A遇到1次重复截断并经定向重试，属模型后续生成变化，不是结构修复篡改内容）。新B vs B0：overall 10→10不变，local 5→8、joint 5→7、bbox .0283→.2682、hit .2→.6；vs B1–B3（overall 9/10/10，local8/8/8，joint7/7/7，bbox .1423/.1506/.2646，hit .4/.2/.4）新B处于同轮重复波动范围，**单次准确率变化不能归因于本轮工程修复**；且新B evidence failed 1为模型真实错误，仍低于A（11/8/8）。新B耗时较 B0/B1/B2 均值低16.8%/14.3%/24.5%（较B3高6.7%），B新批处理297.9s/含冷启动344.1s相对新A 921.8s为3.09×批处理/2.68×含冷启动；Prefix Cache服务端命中 816,224/1,041,519=78.37%。
- 过程中首次A预跑在51724发现新FP“响应未达强候选标准（0.533418）”后停止修正并重跑完整A/B；预跑存档于 `logs/A_pre_fix_partial_run/`。

## 4. 测试

- 新增专项：`pytest -q tests/test_engineering_fixes_14163.py` → **19 passed**。
- 相关定向回归（parser/protocol/controller/evidence/delivery/fast/v3等）：**244 passed**。
- 全量：`pytest -q` → **1989 passed, 6 skipped, 2 warnings in 74.47s**（退出码0）。

## 5. 复现命令

```bash
cd /root/autodl-tmp/innovation_project
python scripts/validate_14163_offline.py
python scripts/run_14163_validation.py --stage A
python scripts/run_14163_validation.py --stage B
python scripts/analyze_validation_14163.py
pytest -q tests/test_engineering_fixes_14163.py
pytest -q
```

## 6. 结论与后续

- 证据检查器指定误报已消除（离线30/30、16/16；同区2/2），真实虚构/错值/错归属/非法JSON/多动作反例7/7仍识别；格式分类准确、unclosed不再误报多动作、客户端/控制器契约统一、结构修复保持内容零改变（B2/B3 eb016完整裁决可直接恢复）；截断/重复检测56/56且定向纠正有效（真实A/B 4/4退化循环1次重试恢复），预算/采样未改。
- 仍待处理（详见 `plan.md` §14.163 与 `KNOWN_ISSUES.md` §AC）：vLLM Batch Invariance/确定性推理；原200图扩大对照；整合 §14.145–§14.155 有效深判策略；新200图独立泛化评测；SFT及后续消融。正式评测仍建议保留 A Transformers 串行，不将 vLLM c4 单次结果作为权威结论，不合并 main。
