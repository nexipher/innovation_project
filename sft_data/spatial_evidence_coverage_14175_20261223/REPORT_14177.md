# §14.177 主候选与全部候选空间关系表述作用域修复及代表样本验证报告

日期：2026-12-23（CST）  
分支：`codex/spatial-evidence-coverage`（基于 §14.176，代码提交 `27a7fd48`；验证后合并 main）  
范围：仅修复主候选/全部候选空间关系提示的作用域冲突；不改变实际掩码关系计算、IoU 合并、候选排序/稳定ID/归属、专家阈值、调查/结案策略、模型配置；未新增控制器规则，未改 synthesis tokenizer 结构，未扩展大规模评测。

## 1. 问题与修复

### 1.1 问题定位（`state_machine/controller.py`）
- `_spatial_relation_note_hint()` 原实现只接收 relations 列表，文字出现“本次存在…/本组跨专家实际掩码无交集”等未限定候选/专家的表述。
- 深判 `_deep_local_evidence_note()`（约7343–7349行）用 `top_relations or token_relations` 生成提示：当主候选（如 bb29 PIM c4）只与 TruFor c1/c2/c3 disjoint，而次候选 PIM c5 与 TruFor c2 为 partial_overlap 时，只把 top_relations 传入，输出“本组跨专家实际掩码无交集”，与同一轮 `spatial_evidence` 中的 partial_overlap 事实冲突。
- 快判 `_fast_local_evidence_note()` 也只传主候选过滤后的 relations，且沿用了同一全局措辞。

### 1.2 修复实现
- 新增 `_spatial_relation_pair_phrase()`（仅ID/专家/方向，不含数值）并重写 `_spatial_relation_note_hint(relations, *, current_expert=None, main_candidate_id=None)`：
  1. 当 `current_expert` 和 `main_candidate_id` 存在时，按当前专家侧候选ID筛选主候选关系，明确写出 **主候选专家名+候选ID+对方专家及候选ID**；
  2. 同时检查完整 `token_relations`，对不属于主候选的有交集关系（如 PIM c5–TruFor c2 partial_overlap）简短列出候选对与关系类型；
  3. 只有完整关系列表的所有候选对均为 disjoint 时，才使用“本次全部跨专家候选对均为实际掩码无交集”；混合情况只限定主候选与明确 peer 的 disjoint，不输出全局无交集声明；
  4. 所有详细 IoU/覆盖率/响应/可靠性/合并状态仍只指向 `spatial_evidence`，不重复数值数组；
  5. 保持 overlap/containment/partial/weak 的原有语义提醒，并保留“主候选与次候选关系”显式作用域。
- 调用点同步：`_deep_local_evidence_note()` 与 `_fast_local_evidence_note()` 均传入完整 `token_relations`、`current_expert` 与 `main_candidate_id`；深判无 relation hint 分支改用 `if relation_sentence` 避免在完整 token 有跨专家关系时误报“缺少关系”。删除深判不再使用的 top_relations 局部变量。
- 反向顺序（PIM→TruFor）复用同一 helper：按 `trufor_candidate_id` 过滤主候选关系；测试覆盖 PIM 先调、TruFor 后调；证据摘要（`Ledger.summary` 仅保留关系组数/候选对指针，无作用域冲突）、状态提示和独立 synthesis 上下文（复用 `spatial_evidence` compact 关系逐条+disjoint 归组，无“全部无交集”措辞）经代码审计与测试确认，不需改变其数据结构/计算。
- 例：bb29 A3 PIM 提示原文：
  `PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集。另有 PIM c5 与 TruFor c2 存在部分交叠（partial_overlap），具体覆盖率及区域响应见本证据 spatial_evidence。未合并不等于无交集，存在交集也不直接等于确认同一编辑事实。`
- 例：21781 A3 PIM 提示原文：
  `PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）存在实际响应掩码空间包含关系（containment；方向、覆盖率、双向掩码响应/可靠性与是否合并见本证据 spatial_evidence）；包含关系可作为补充证据，但不能写成已合并为同一候选或相同编辑事实确认，大范围也可能来自完整对象或背景/弥散/低特异性。`

### 1.3 针对性回归
- 新增 `tests/test_spatial_relation_scope_14177.py` 8项：bb29主候选disjoint+次候选partial作用域、仅全部disjoint才说全部、21781三peer containment作用域、41624/1dcc overlap+disjoint peers、深判bb29 note、PIM→TruFor反序+混合关系（deep/fast）、快判bb29 note、synthesis/ledger无全局无交集冲突。
- 全量 `pytest -q` = **2078 passed, 6 skipped, 2 warnings in 79.55s**（exit0，代码提交 `27a7fd48`）。
- 离线80图复用回放 `scripts/verify_spatial_offline_14176.py` 结果 `mismatch_count=0`（80/80候选/关系/反序与§14.175一致，16案例62关系一致），确认空间关系计算、合并、候选归属未变。

## 2. 代表样本真实深判对照（A2 §14.176 vs A3 §14.177）

### 2.1 配置与运行
- 代表样本6张（按§14.176 16图manifest顺序抽取）：21781、41624、784c（仅调用单局部专家）、1dcc、1002、bb29；同 shared cache/probe_cache、同 Qwen3-VL-8B-Instruct `0c351dd0…`、同 deep_vllm_d（vLLM0.35 HTTP、c4、PrefixCache on、BatchInvariance on、FLASH_ATTN、65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking）。
- A2=§14.176 @`6b08f932`（复用16图结果）；A3=本轮 @`27a7fd48` 新跑：6/6 records、0 failures，开始 2026-12-23 13:12:48 CST、结束 13:19:29 CST，墙钟 **347.588s**。

### 2.2 逐图对比（A2 → A3）

| 样本 | 调用序列相同 | Verdict/Local（A2=A3） | A2输入token→A3 | A2末轮→A3末轮 | A2生成→A3生成 | A2 synthesis输入→A3 | 轮次A2→A3 | 专家调用A2→A3 | A2 elapsed→A3(s) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 21781 | 是 | Real/Not tampered | 110,569→80,721（−29,848） | 29,872→27,989 | 2,447→1,735 | 8,518→8,517 | 6→5 | 3→3 | 205.511→152.740 |
| 41624 | 是 | Uncertain/Uncertain | 133,054→133,116（+62） | 37,432→37,494 | 1,970→1,953 | 18,795→18,795 | 6→6 | 3→3 | 181.236→180.782 |
| 784c（单局部） | 是 | Real/Not tampered | 97,031→97,031（0） | 30,035→30,035 | 1,318→1,318 | 17,259→17,259 | 5→5 | 2→2 | 129.758→125.139 |
| 1dcc | 是 | Uncertain/Not tampered | 121,353→121,415（+62） | 34,025→34,087 | 2,740→2,748 | 12,979→12,980 | 6→6 | 3→3 | 220.805→243.581 |
| 1002 | 是 | Uncertain/Uncertain | 127,371→127,560（+189） | 28,415→28,570 | 2,559→2,715 | 6,837→6,905 | 7→7 | 3→3 | 204.535→218.631 |
| bb29 | 是 | Real/Not tampered | 114,104→113,947（−157） | 30,765→30,551 | 2,344→1,763 | 9,260→9,287 | 6→6 | 3→3 | 192.217→158.254 |
| **6图合计** | **6/6** | **6/6 相同** | **703,482→673,790（−29,692，−4.22%）** | **190,544→188,726（−1,818，−0.95%）** | **13,378→12,232（−1,146，−8.57%）** | **73,648→73,743（+95，+0.13%）** | **36→35** | **17→17** | **1,134.062→1,079.127（−54.935，−4.84%）** |

- **模型可见证据一致性**：6/6 `evidence_json_equal=true`（实际投递的 `spatial_evidence`/候选证据 JSON 文本完全一致）；6/6 `relation_digest_equal=true`、`candidate_digest_equal=true`（完整后端空间关系、候选归属/合并结果一致）；6/6 调用序列/最终 verdict/local 一致。
- **提示变化范围**：仅5张双专家 PIM 深判提示随作用域措辞变化（hints_equal=false；其余 note 未变）；单局部专家784c `hints_equal/prompt_summary_equal/synthesis_prompt_equal/synthesis_text_equal/report_equal/verdict_local_equal` 全为 true，输入/输出/报告逐字相同（新增提示完全不影响单专家）。
- **逐图模型行为与验收点**：
  - **bb29**：A2 PIM note 有“本组跨专家实际掩码无交集”旧全局句；A3 为“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集；另有 PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）…”。A3中间轮明确提及 c5 与 c2 部分交叠；最终推理与 synthesis 未再出现无交集矛盾表述（最终仍省略 c5 partial，属模型报告遗漏，单独记录），最终 Real/Not tampered。`bb29_checks`: old global phrase A2=true/A3=false；scoped main c4=true；secondary partial=true；all-disjoint claim=false。
  - **21781**：A3 note 明确“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）存在实际响应掩码空间包含关系（containment）”；`evidence_json_equal=true`（三条 containment 及实际掩码响应/覆盖率/可靠性完整保留）。A3 最终 Reasoning 明确写出 c4 与 c1/c2/c3 的 containment 关系并保留“不能写成已合并/相同编辑事实确认”，轮次由6→5，synthesis 仍未复述 containment，最终仍 Real/Not tampered（模型采纳未变，不作为验收失败）。
  - **41624 / 1dcc**：A3 notes 均明确主候选与同ID专家 overlap、并限定主候选对其它 TruFor 候选的 disjoint；最终推理/ synthesis 继续准确描述 overlap（41624 “实际响应掩码存在重叠（重叠度0.638）”；1dcc “实际掩码重叠度达0.745”），最终标签不变。
  - **1002**：全部6对关系均 disjoint，A3 note 输出“本次全部跨专家候选对均为实际掩码无交集；PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集”。模型最终仍 Uncertain/Uncertain；A3 `evidence_check_status=failed`（**【§14.178 更正】**系旧校验器将 PIM 强候选规则阈值 0.90 及原句 TruFor 规则阈值 0.75 误判为实际测量值，并非模型虚构数值；原始 A3 trace/records 保留未改，§14.178 修复后离线回放该 trace 全轮通过；A2 原记录为 pass_after_correction）——不涉及本轮作用域提示错误；最终标签不变。
  - **784c（仅调用 TruFor）**：与 A2 全等（证据JSON/提示/报告/输入输出/轮次/调用），无新增提示影响。
- **synthesis 与状态上下文**：本轮未改 `synthesis_report.py`/`evidence_tokenizer.py`/`evidence_ledger.py` 结构；5张双专家 synthesis 输出随 A2→A3 模型最终 Reasoning/报告变化而变，单专家 synthesis prompt/文本/sha 全等；独立synthesis上下文仍以 compact `spatial_evidence`（逐条 relations + disjoint 归组）为准，无“全部候选无交集”错误作用域（由 `test_synthesis_and_ledger_scope_do_not_claim_all_disjoint_for_mixed` 及真实A2/A3 synthesis prompt审计覆盖）。A3 synthesis 输入 6图合计 +95 tokens（+0.13%）来自模型报告文本变化，非新增模板/重复数组。
- **产物**：`real_compare/A3_scope_14177/{records.json,records.jsonl,traces/,run_meta.json}`；`analysis_14177/{summary_14177.json,per_image_compare_14177.csv,detail_14177.json,prompts/<sid>/{A2,A3}_{deep_notes,evidence_tokens,synthesis_prompt,last_prompt,final_report}}`；`manifests/samples_6_14177.json`；脚本 `scripts/analyze_spatial_scope_compare_14177.py`。

## 3. 残余问题与结论
1. **验收通过**：bb29 提示冲突已消除且与 spatial_evidence 一致；21781 三个小区域 containment 事实仍完整投递且提示显式作用域；41624/1dcc 正常 overlap 与 1002 全 disjoint 表述准确；单局部专家完全不受影响；空间关系计算/候选归属/合并结果 digest 完全一致。
2. **仍需后续处理（不在本轮范围）**：模型最终采纳仍不稳（21781 识别 containment 仍 Real/Not tampered；41624/1002 弃权）；bb29/21781 synthesis 仍可能省略重要关系；1002 A3 evidence_check 原记录 failed 已由 §14.178 复现确认是旧校验器误判合法规则阈值 0.90/0.75（非模型虚构，原始记录保留；修复后回放全轮通过，详见 REPORT_14178）；11/16 场景 PIM 未调用与调查/裁决分离、证据采纳优化、SFT/大规模评测仍未开展。
3. **合并**：验证通过后将 §14.175、§14.176、§14.177 一起直接合并到最新 main 并推送 origin/main；不创建 PR。
