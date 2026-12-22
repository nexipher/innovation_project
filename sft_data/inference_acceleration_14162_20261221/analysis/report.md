# §14.162 vLLM并发4稳定性、生成截断与证据引用诊断报告（2026-12-21 进行中草稿）

> 本文件由诊断结果汇总；完整逐条数据见 `stability/`、`truncation/`、`evidence/`、`factor/`、`replays/` 子目录。草稿中 §3/§4 与七问中的因子/回放部分待运行结束后回填。

## 1. 范围、固定清单与执行完整性

- 分支 `codex/deep-inference-acceleration`（基于 §14.161 `5a318912`），不合 main；仅诊断，不修改鉴权/提示词/专家/控制器/报告策略；专家缓存、图像、系统提示、结案策略与 §14.161 完全一致。
- 固定诊断清单 `diagnostic_manifest.json` 共 40 张：按 §14.161 A/B/C 的严格条件（总体/局部标签变化、调用路径变化影响结论、B 截断/重试/证据失败、A/C 最终标签冲突）+ C 证据失败复核补充 + 7 张稳定参照取并集并保持原 60 图顺序；入选原因见 `diagnostic_reasons.csv`，原 A/B/C 结果见 `B0_reference_14161.json`。用户指定重点样本（AutoSplice 41587/55762/67476 edited、EditBench 026_bird/081_ostrich/045 edited、Columbia sub15 edited）全部在清单内。
- B1/B2/B3：每次全新启动 vLLM 服务（Qwen3-VL-8B-Instruct `0c351dd0`，BF16，greedy temperature0/non-thinking，并发4，Prefix Cache 开，gpu-memory-utilization0.78，max-model-len65536，max-num-batched-tokens8192，max_num_seqs4，limit-images16，mm-processor-cache-gb4.0，seed0，调查2048/synthesis1024，相同样本顺序/共享专家缓存）。三轮全部 **40/40、0失败、0 OOM/抢占/推理失败**，order 与 manifest 完全一致。
- 轮次时间与调度（`stability/stability_summary.json`）：
  | 轮次 | cold s | service s | total s | calls | generated tokens | session mean/max s | max req/sess | time-weighted mean req | waiting max | KV peak | GPU util mean | GPU mem peak GB |
  |---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
  | B1 | 43.136 | 878.796 | 922.029 | 245 | 97,298 | 84.40 / 287.48 | 4 / 4 | 3.71 | 0 | 65.6% | 90.31% | 40.14 |
  | B2 | 41.080 | 1008.644 | 1049.806 | 251 | 111,162 | 92.48 / 440.57 | 4 / 4 | 3.57 | 1 | 64.8% | 91.01% | 40.27 |
  | B3 | 41.118 | 833.304 | 874.507 | 240 | 86,655 | 75.87 / 134.42 | 4 / 4 | 3.53 | 2 | 69.7% | 90.03% | 40.27 |
- 实际提交顺序/批次构成（逐请求 CSV 在 `stability/submissions/B{1,2,3}_submissions.csv`）：三轮前4个会话及首调顺序完全相同（SD15→Wukong→eb70→Midjourney；首4首调提交跨度 0.632/0.776/0.856s）；随后各轮按会话完成时间动态补位，活跃请求峰值均4、活跃会话峰值均4，但批次重叠/到达时刻不同：时间加权平均活跃请求 3.71/3.57/3.53，请求提交时已有其他活跃请求 242/245、245/251、233/240；B1/B2/B3 的 submission n=245/251/240，submit事件与 perf_call 100% 配对。注意 B1 第5次提交时活跃2，B2/B3 为3；第3批开始活跃会话集合/到达顺序即分叉，后续 prompt 长度/证据文本随前序输出差异进一步变化。
- Prefix Cache（逐请求 `vllm_cached_prompt_tokens` 与服务端计数器 delta 完全一致）：B1 2,816,320/3,697,866=76.16%（首调 371,280/422,416=87.89%，非首调74.65%）；B2 2,951,824/3,832,948=77.01%（首调87.89%，非首调75.66%）；B3 2,751,504/3,609,665=76.23%（首调87.89%，非首调74.68%）。服务端日志87/99/82条统计，error/ traceback/OOM/抢占均0；prompt_tokens 与本地 processor 逐调用一致（match_false=0）。
- 输入/证据一致性（40张 vs A0）：B0/C0/B1/B2/B3 首调 prompt_sha、input_tokens/image_tokens/images **40/40 一致**；B0/C0/B1/B2/B3 首调 `input_hashes`（prompt_sha16/input_ids_sha16/pixel_values_sha16/image_grid_thw_sha16/mm_token_type_ids_sha16）**40/40 完全一致**；同工具证据值（raw_metric、support、threshold、候选响应/可靠性/面积/bbox、PIM stats 等）**40/40 一致**；工具集合差异 B0 5、C0 4、B1 4、B2 5、B3 5 张（模型自主调用路径不同，非缓存/输入错误）。

## 2. 稳定性与 §14.161 B 组退化性质

### 2.1 重复指标（诊断40图；A0/B0/C0 为 §14.161 同清单参照）

| 组/轮 | 总体正确 | 总体Acc/BA | 局部正确 | 局部P/R/F1 | 编辑TP/18 | 未编辑FP/42 | bboxIoU/maskIoU/hit | PIM样本 | 轮次 | 重试/截断 | evidence_check | synthesis完成 |
|---|---:|---|---:|---|---:|---:|---|---:|---:|---|---|---:|
| A0 | 33 | .825/.7995 | 24 | .800/.615/.696 | 8 | 2 | .413/.365/.615 | 3 | 195 | 6/5 | pass39+corr1 | 39/40 |
| B0 | 32 | .800/.7802 | 20 | .857/.462/.600 | 6 | 1 | .278/.234/.385 | 4 | 196 | 9/8 | pass37+failed2+corr1 | 40/40 |
| C0 | 30 | .750/.7088 | 25 | .750/.462/.571 | 6 | 2 | .318/.270/.462 | 4 | 197 | 11/10 | pass37+failed3 | 39/40 |
| B1 | 32 | .800/.764 | 23 | 1.000/.538/.700 | 7 | 0 | .346/.297/.538 | 5 | 199 | 6/6 | pass36+corr1+failed3 | 40/40 |
| B2 | 33 | .825/.816 | 28 | .889/.615/.727 | 8 | 1 | .369/.325/.462 | 6 | 197 | 15/13 | pass39+corr1 | 39/40 |
| B3 | 30 | .750/.709 | 21 | .636/.538/.583 | 7 | 4 | .371/.318/.462 | 4 | 198 | 3/1 | pass37+failed3 | 39/40 |

- B1–B3 均值/范围：总体正确 31.67（30–33，range3；A0=33、B0=32）；局部正确 24.0（21–28，range7；A0=24、B0=20）；编辑TP 7.33（7–8，A0=8、B0=6）；未编辑FP 1.67（0–4）；bboxIoU .362（.346–.371；A0 .413、B0 .278）；bbox hit .487（.462–.538；A0 .615、B0 .385）；轮次 198（197–199）；重试 8（3–15）；截断 6.67（1–13）；PIM 5（4–6）；synthesis完成39.33/40（B2/B3各1例 invalid verdict skip，B1全完成）。
- 逐图一致率（B1–B3）：总体 verdict 一致 **32/40=80%**；局部 local 一致仅 **16/40=40%**（22张两值、2张三值）；总体+局部标签联合一致 **15/40=37.5%**；调用顺序一致31/40=77.5%；bbox一致29/40=72.5%。B0–B3四轮：verdict 75%、local 35%、联合标签30%、顺序72.5%、bbox70%。
- 原始输出一致性：B1/B2/B3 任意两轮 **40/40 样本的全部 model_calls 原始文本均不同**；B0 vs B1 也40/40不同。成对首处分歧：B1-B2 call0 29/40、call1 10/40、call3 1/40；B1-B3 call0 30、call1 9、call2 1；B2-B3 call0 30、call1 9、call2 1；A0-B1 call0 39/40、call1 1；所有首处分歧处 prompt_sha 均相同（40/40）。说明同一后端同一seed下即使首调提交顺序相同，greedy 原始输出仍从首个token附近就开始不同。
- 四类稳定性（按 B1–B3 工程事件优先→标签/顺序/bbox波动→稳定偏离A→稳定正确）：工程异常 **19**（format_retries/truncation/evidence_check/verdict_validation/synthesis skip 等事件；其中很多标签仍稳定）、运行间波动 **13**、稳定但固定偏离A **2**、稳定正确 **6**。纯标签结果类：稳定正确12、运行间标签波动25、稳定偏离A 2、与A同错0。即“严格无工程事件且三轮标签/路径/bbox全稳定正确”仅6/40。
- 关键波动样本：`mnw 0857` B1 Uncertain/Uncertain→B2/B3 Fake/Tampered；`columbia sub15 edited` B1 Fake/Tampered→B2/B3 Uncertain/Uncertain（且有截断）；`3aac` B1 Uncertain/Uncertain→B2/B3 Real/Not tampered（B2重试7/截断6/协议违规2，单样本440.6s）；`eb016 edited` B1 Fake/Tampered→B2/B3 Uncertain/Tampered（B2/B3均 verdict_validation_failed，synthesis skipped）；`autosplice41587 edited` B0 Real/Uncertain、B1 Real/Not tampered→B2/B3 Fake/Tampered。

### 2.2 §14.161 B 相对 A 的准确率下降：持续退化还是运行波动？

- §14.161 全60图 B0 相对 A0 总体52→51（-1）、局部38→34（-4）。固定40图诊断清单上：A0总体33/局部24；B0总体32/局部20（恰好复现-1/-4）；B1–B3总体32/33/30（均值31.67，-1.33 vs A0），局部23/28/21（均值24.0，**与 A0 持平**，B2比A0高4）。
- 结论：**总体/局部正确数下降主要是单次运行的运行间波动，不能判定为 vLLM c4 的持续退化**。三轮局部正确数落差达7/40（17.5pp，1SD≈3.6张），总体落差3/40；B1–B3 标签联合一致仅37.5%，其波动幅度已覆盖或超过 §14.161 的 -1/-4 差距；局部退化在 B2 反向消失甚至优于 A0。需注意两项持续性信号：①所有 vLLM 输出与 A 从首调即不同，且 B1–B3 三轮均出现相对 A 更低的 bbox 定位均值（IoU .346/.369/.371 均低于 A0 .413；hit .462–.538 低于 A0 .615）和略低编辑 TP均值7.33 vs A0 8，说明**定位/局部判定稳定性存在持续弱点**；但本轮小样本、且受随机路径分叉方向影响，不能等价为稳定准确率退化。②专家调用/轮次/截断/重试/证据检查的均值变化同样混入单轮长尾（B2 3aac），必须用重复分布而非单次结果评价。

## 3. 波动子集四配置因子重复（5张×4配置×3重复）

### 3.1 配置与重复稳定性（5张波动样本：0857、columbia sub15 edited、3aac、41587 edited、eb016 edited）

| 配置 | 每轮/重复 | 标签一致 | 顺序一致 | bbox一致 | 3轮原始输出全同 | overall/local/joint正确(总15次) | 时间口径 |
|---|---|---:|---:|---:|---:|---|---|
| T Transformers 原始串行（T1–T3） | 3轮 fresh进程 | 5/5 | 5/5 | 5/5 | **5/5** | 9/12/9 | batch墙钟393.4/393.5/393.1s（含加载~8.5s；77s/图） |
| V1P vLLM c1 + Prefix Cache 开 | 3轮 fresh服务 | 5/5 | 5/5 | 5/5 | **5/5** | 6/6/6 | 冷启动42.2/40.1/41.1s；服务364.7/366.5/369.3s；总407.0/406.7/410.5s |
| B vLLM c4 + Prefix Cache 开（复用B1–B3） | 3轮 fresh服务 | **0/5** | 1/5 | 1/5 | **0/5** | 6/8/6 | 服务878.8/1008.6/833.3s（40图全清单） |
| V4N vLLM c4 + Prefix Cache 关 | 3轮 fresh服务 | 2/5 | 3/5 | 4/5 | **0/5** | 9/8/8 | 冷启动42.1/41.1/41.1s；服务189.0/241.5/204.0s；总231.2/282.7/245.2s |

- **确定性对照**：T 与 V1P 三轮的所有模型调用原始输出均逐字节相同（5/5 样本）；说明在 vLLM 单请求(c1)下本身是可复现的，Transformers 串行也可复现。B/V4N 在 c4 连续批处理下没有任何一对重复原始输出全同（0/5），即使 seed0、同样本顺序、同前缀缓存/同gpu配置；**并发4的批组成/调度时序是运行间非确定性的主要来源**。
- **后端差异（T→V1P）**：同为确定性串行，V1P 与 T 在全部5张首调(call0)即产生不同原始输出（raw全同0/5，首处分歧call0 5/5，prompt_sha 5/5相同）；标签相同仅2/5（3aac、eb016），顺序4/5、bbox3/5。即 V1P 在 0857（T Uncertain/Not tampered→V1P Fake/Tampered）、columbia sub15 edited（T Real/Not tampered→V1P Real/Uncertain）、41587 edited（T Fake/Tampered→V1P Real/Not tampered）上产生**确定性但不同的判断**，overall/local正确 6/6 vs T 9/12；因此 vLLM 数值/实现路径本身有固定后端偏移（不是Prefix Cache导致，因为V1P本身可复现）。V1P输出token15,267/5图 vs T9,815/5图（+55.5%），使其服务墙钟366.8s仅略低于T batch393s，但加上冷启动后总时间407s≈T393s（未显示 c4 那样的吞吐优势；5图小样本、V1P调用33 vs T31）。
- **Prefix Cache 影响（B on vs V4N off）**：B 与 V4N 首处分歧call0 4/5、call1 1/5，标签相同2/5、顺序4/5、bbox3/5；两者 c4 都不稳定（V4N raw全同0/5，标签2/5一致；B标签0/5一致）。关闭Prefix Cache**不能消除**运行间波动，且两者差异还混入B复用40图调度而V4N只跑5图子集（批次构成不同，report已注明）。V1P(c1)开Cache三轮100%一致，说明**Prefix Cache不是非确定性根因**；非确定性在并发4连续批处理调度/批次数值路径，Prefix Cache只影响速度/复用（B命中76–77%）。
- **并发调度影响（V1P c1→B c4 on）**：V1P 5/5完全可复现，B c4 0/5可复现；相同首调prompt_sha 5/5相同但首调即分歧5/5。服务时间V4N(关Cache c4) 189–242s/5图 vs V1P(c1)365–369s/5图，c4并发带来约1.5–2×（不同路径长度）服务加速但以非确定性为代价；V1P相对T的额外输出token也说明后端路径变化会改变生成长度/轮次（V1P调用33 vs T31，V4N调用29–33）。
- **结论（Q3）**：① **后端差异**：vLLM单流确定性路径已与Transformers不同（5/5原始输出不同，2/5标签相同，局部样例固定错判），可造成固定样本错误；② **并发调度**：c4连续批处理批次组成/时序导致同一配置三轮原始输出全部不同、标签局部剧烈波动（B 0/5标签一致，V4N仍3/5标签变化）；③ **Prefix Cache**：开启时c1可完全复现、关闭时c4仍非确定，Cache不是波动根因；其速度收益伴随调度风险但非质量差异主因。

## 4. 首次分歧固定前缀回放与 token logprob（5例）

### 4.1 代表性首调分歧的固定前缀回放（A/B 原始输出共同前缀末尾的下一 token）

5 个案例均为用户重点/高影响样本；输入由 §14.161 A/B trace 重建（prompt_sha256 5/5 一致、同图同系统提示；首调prompt_tokens本地与vLLM服务端 5/5一致；固定前缀prompt_tokens含前缀5/5一致）。原始A/B输出在 62–166 个共同token后才首次不同，选择的分歧token及固定前缀logprob如下（logprob自然对数，gap=top1−top2，margin=logp(A)−logp(B)）：

| case | 共同前缀tok/chars | A下一token(原A) | B下一token(原B) | T logp(A)/logp(B)/gap/margin | V logp(A)/logp(B)/gap/margin | T top1 | V top1 | T greedy32分支匹配A/B | V greedy32分支匹配A/B |
|---|---:|---|---|---|---|---|---|---|---|
| autosplice41587_edited | 66/140 | 未(38342) | 无(42192) | -1.1911/-1.1911/**0.00**/0.00（精确并列） | -1.1931/-0.9431/0.25/-0.25 | A 未 | B 无 | 62/0 (A) | 62/0 (A)* |
| eb026_bird_edited | 62/124 | 在(18493) | 或(57191) | -0.6537/-1.1537/0.50/+0.50 | -1.1404/-0.8904/0.25/-0.25 | A 在 | B 或 | 48/0 (A) | 0/50 (B) |
| eb081_ostrich_edited | 112/222 | 足球(102096) | 草坪(114826) | -1.2528/-1.2528/**0.00**/0.00（并列） | -1.5542/-1.0542/0.50/-0.50 | B 草坪(并列) | B 草坪 | 34/0 (A) | 0/46 (B) |
| autosplice55762_edited | 166/278 | 物理(102462) | 场景(102122) | -1.2970/-1.2970/**0.00**/0.00（并列） | -1.2721/-1.2721/**0.00**/0.00（并列） | B 场景(并列) | B 场景(并列) | 0/45 (B) | 6/0 (A前6字后分叉)* |
| autosplice67476_edited | 113/212 | 局部(106304) | 编辑(57019) | -0.8611/-1.1111/0.25/+0.25 | -1.0706/-0.9456/0.125/-0.125 | A 局部 | B 编辑 | 82/0 (A) | 81/0 (A)* |

\* 注：vLLM 在同一回放服务上，`max_tokens=1+logprobs` 请求的 top1 与随后 `max_tokens=32` 普通贪心请求的首 token 在 41587/55762/67476 三例不完全一致（提示即使单请求后端，不同请求参数/前缀缓存状态下的执行路径在近似并列logit处仍可翻转首token；32-token分支匹配仅作参考，主要证据是固定前缀条件下的logprob分布）。

- **核心发现：首次分歧都发生在极端接近决策边界的token上**。Transformers 固定前缀的 top1−top2 logprob gap 分别为0、0.50、0、0、0.25 nat（3/5为精确并列，5/5≤0.5 nat，即top1/top2概率比≤1.65）；vLLM 对应为0.25、0.25、0.50、0、0.125 nat（1/5精确并列，5/5≤0.5）。在此条件下，BF16/注意力kernel/批处理/前缀缓存/请求路径造成的极微小logit差异即可把argmax从一个候选token翻到另一个；A-B候选的logprob差在 Transformers 为0、+0.5、0、0、+0.25，在 vLLM 为−0.25、−0.25、−0.50、0、−0.125——**4/5案例 vLLM 相对 Transformers 向 B 分支偏移或保持并列**，与原始A/B输出首处分歧方向一致（eb026、eb081、67476；41587/55762的并列本身即边界）。
- 这与稳定性/因子结果互相印证：首调prompt/input_ids/图像/视觉token哈希完全一致且首token `'<'` 两个后端都几乎概率1（prompt-only top1 `<` logp≈0，在共同生成几十到上百token后才到达这个近并列决策点）；因此 **vLLM 输出差异不是输入/缓存数据不同，而是相同输入下数值路径差异在近边界token处被放大**；随后逐步自回归放大为完整结论/工具路径差异。

## 5. 截断、格式失败与预算回放

### 5.1 全量审计（§14.161 A/B/C 60图 + B1–B3 40图）

| run | rejected attempts | truncated | format-only | truncated samples | retry samples | multi-retry turns | rejected tokens | recovered verdict | LAST CHECK rejected recovered | degenerate loop | synthesis bad/checked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A0(60) | 6 | 5 | 1 | 4 | 5 | 1 | 10,248 | 5 | 4 | 5 | 1/60（skipped invalid verdict，非截断） |
| B0(60) | 9 | 8 | 1 | 8 | 8 | 0 | 16,392 | 6 | 4 | 8 | 0/60 |
| C0(60) | 13 | 12 | 1 | 10 | 11 | 2 | 24,584 | 11 | 11 | 12 | 1/60（skipped invalid verdict） |
| B1(40) | 6 | 6 | 0 | 4 | 4 | 1 | 12,288 | 5 | 5 | 6 | 0/40 |
| B2(40) | 18 | 13 | 5 | 8 | 8 | 3 | 27,663 | 7 | 7 | 13 | 1/40（skipped invalid verdict） |
| B3(40) | 3 | 1 | 2 | 1 | 2 | 0 | 2,575 | 1 | 1 | 1 | 1/40（skipped invalid verdict） |

- 阶段与预算：全部截断均为调查调用 `max_new_tokens=2048`（synthesis 1024 截断0）；阶段为 post_tool_analysis（A5/B0 5/C0 11/B1 5/B2 18/B3 2）与 LAST_CHECK_response（A1/B0 4/C0 2/B1 1/B2 0/B3 1）；无初始调查/最终裁决/synthesis截断。所有 A 截断 finish_reason 缺失但 generated=2048 且 last_token 非EOS；所有 vLLM 截断 `finish_reason=length`；8-token/12-token等 format-only 为 stop/EOS。所有截断输出均未闭合 `<reasoning>/<planning>` 且无完整 `<verdict>` 标签；`degenerate_loop_evidence` 对全部截断尝试为真（重复段落/周期句/重复结论），常见结尾如“因为局部编辑工具的测量结果是必要的…”重复50次、“这些候选的响应区域…不能…”等。
- 重试恢复与副作用：截断/格式失败后客户端注入格式纠正并**从头重新生成**（不保留被拒输出作为 assistant 历史），多数重试在300–500 tokens输出一个**提前 verdict**（A5/6、B0 6/9、C0 11/13、B1 5/6、B2 7/18、B3 1/3 的 rejected attempt 同 turn 内恢复为 verdict），随后被 LAST CHECK 以 `local_uncertain_without_trufor`/`local_manipulation_without_trufor` 等打回并强制补测工具，导致额外模型轮次/LAST CHECK条目；另一些正确补回原工具调用（如67476edited LAST_CHECK补trufor、SD14补pim）。重试最多2次（3次尝试），多轮重复截断见 A columbia13、C columbia15/eb016edited、B1/B2 3aac。
- 典型工程异常：
  - **B2 `3aac`**：turn3三连截断（3×2048）→ client返回最后未闭合原文；controller `Parser.protocol_action` 返回 `violation=unclosed_output`，但 controller 把所有 violation 统一当作“同时出现多个动作”的协议违规（`state_machine/controller.py:2948-2957`），使 `protocol_violations=2` 并发送错误纠正；turn5再次三连截断；turn6三次只输出裸 `<verdict>`（145 tokens，无 planning/reasoning）被 client 判格式失败但仍被 controller 解析采纳，最终 Real/Not tampered；该样本耗时440.6s、重试7/截断6，占B2大量token与最长尾。
  - **B2/B3 `eb_gen_016_edited`**：turn2截断1次后恢复；turn4 attempt0 输出515 tokens（stop）为完整 `<verdict>`（Fake/Tampered）但缺 `</reasoning>` 闭合标签，被 `validate_tag_structure` 整体拒收并重试；重试改写为 Uncertain/Tampered（违反“局部Tampered必须总体Fake”），触发LAST CHECK/verdict validation；turn5/6重复无效组合，最终 `verdict_validation_failed`（reason=budget_exhausted，达到MAX_MODEL_TURNS=6），synthesis skipped_invalid_verdict。一次仅缺闭合标签的格式拒收把原本正确的结论推入无效组合与预算耗尽，说明格式重试/校验存在工程风险。
- 是否早先已有有效裁决后解析失败：所有截断尝试均无闭合 verdict；唯一“完整 verdict 缺闭合标签”是上述 B2/B3 eb016edited 515-token案例；8/12/89/145-token格式失败为无 planning/reasoning 的裸 verdict或过短call。
- 预算回放 2048 vs 4096（固定原失败输入，独立回放）：

- 回放验证：5 个代表失败调用的原始输入由 trace 精确重建（prompt_sha256 与原记录100%一致）；在各自原后端单独回放时，2048 预算输出与原始失败输出 **5/5 逐字节完全一致**，说明固定输入的失败可稳定复现。
- 2048→4096 结果：**4/5 样本在4096仍截断（finish=length/非EOS）且退化为同一重复循环**——A eb70、A eb016original、B 67476edited、C eb016edited 的4096输出均与2048前缀完全一致（分别3499/2982/3719/3705 chars相同）并继续重复到4096；这些样本仅把生成耗时/输出token翻倍（如 Transformers 55.7→111.2s、63.6→126.5s；vLLM 44.8→81.1s、40.6→81.0s），未产生合法动作或闭合标签。**仅 B 51724edited（LAST_CHECK turn4）在4096下于966 tokens自然stop并输出结构有效的 `Fake/Not tampered` verdict**（2048时重复循环无动作；4096与2048共同前缀427 chars后脱出循环），与原始最终结案一致；说明极少数循环可由更大预算解出，但非普遍规律。
- 结论：不代表应全局把调查预算加到4096；对4/5样本只是双倍浪费且仍失败，可能延长长尾；优先应修复重复退化/格式重试处理（检测重复段/停滞、纠正续写而非重采样、保留/修复标签等），预算提高只能作为需要更长重复诊断时的选择性备选（仅诊断验证）。

## 6. 证据引用错误审计、六类归因与代码缺陷

### 6.1 运行时 evidence_check 汇总（全60 A/B/C + B1–B3 40图）

| run | evidence_check状态 | non-pass session | finding rows | 归因 | checker FP rows |
|---|---|---|---:|---|---:|
| A0 | pass58+pass_after_correction2 | 2 | 2 | 均为 checker FP（角色绑定/已投递threshold） | 2 |
| B0 | pass57+failed2+pass_after1 | 3 | 7 | 全部 checker FP（Wukong低分角色绑定2行；51724编辑条件假设4行；62b0同区假设1行） | 7 |
| C0 | pass57+failed3 | 3 | 6 | 4行 checker FP（columbia19比较句2；mnw0858局部检测分数2）；ADM 2行为“低响应(0.4134)”措辞歧义但数值正确 | 4 |
| B1 | pass36+pass_after1+failed3 | 4 | 8 | 全部 checker FP（0857列表序号2；columbia19比较2；eb026bird同区假设2；0824候选数量3 2） | 8 |
| B2 | pass39+pass_after1 | 1 | 1 | checker FP（Midjourney可靠性均低于0.3比较句） | 1 |
| B3 | pass37+failed3 | 3 | 6 | 全部 checker FP（eb70并列响应/可靠性2；44747 mask IoU截断舍入2；Glide返回低分2） | 6 |

- 合计 300 条记录中 16 个非pass会话（A2/B0 3/C0 3/B1 4/B2 1/B3 3），11个最终failed（B0 2/C0 3/B1 3/B3 3），5个pass_after_correction；对应30行 finding；**未发现真实虚构未调用专家数值、跨专家数值张冠李戴、错误证据ID或未投递字段**；29/30行可归因于检查器规则误判/过严，ADM 2行为把图级 raw_metric 简述“低响应”的措辞歧义（数值0.41337正确、同轮closing其后已正确引用candidate c1响应0.582）。
- 16个非pass会话均触发额外一次 `_request_conclusion` 纠正模型调用；所有16个会话最终 verdict/local 与原始裁决相同（label_changed=0），只改写报告/数值精度/措辞，或仍无法消除FP而failed；synthesis_check仅看独立synthesis是否completed，不检查synthesis内容。

### 6.2 六类归因与逐条还原（详见 `evidence/evidence_audit.json`、`evidence/evidence_report.md`）

1. **虚构未调用专家**：仅 B0 `autosplice__51724__edited` 被报 `fabricated_expert_result`×2（纠正前后各2行）。实际为调查 closing reasoning 中“若 pim 返回的证据与 trufor 一致…；若 pim 返回的证据与 trufor 矛盾…”的显式条件假设；报告 tool_status 写“未调用 pim”，**独立 synthesis 也未出现该条件句/未虚构PIM结果**（此前§14.161复核笔记把它笼统记为synthesis瑕疵，本轮逐字段还原应更正为“closing条件假设被检查器误判”）。模块docstring明确“hypothesising a result…must not be flagged”，但实现只豁免“若调用/如果调用/假设…”，漏掉“若 <expert> 返回…”。
2. **跨专家/字段分数可靠性区域混淆**：7个运行时模式 + 离线synthesis复核模式均为检查器 `_number_field_role` 用“全句最近关键词”绑定数值角色导致：Wukong/Glide“返回低分（0.0315/0.1414）且无高响应候选”（0.0315/0.1414是raw_metric，正确称为低分，但后文“高响应/响应”抢角色判为response）；mnw0858“局部检测分数0.0950且响应区域…”（“响应区域”抢角色）；A e283与B3 eb70“响应…（x）且可靠性…（y）”并列短语中“可靠性”抢前一数字角色；A eb024“局部检测分数0.3692低于其诊断阈值（0.5）”把已投递 threshold 0.5 错判为score字段；离线synthesis中“约占画面8.3%）检测到区域平均响应0.750”等同样把area_fraction/mean_response角色错配；以及“非真实”未进否定表导致direction_conflict误报。ADM“低响应（0.4134）”是唯一真实措辞歧义（把图级raw_metric说成低响应；数字/专家均正确）；无跨专家数值错配（misattributed_value只命中列表序号“1）”）。
3. **区域ID/坐标错误**：未发现证据ID/bbox引用与token不一致（所有引用E-id∈本会话evidence_chain、chain source/tool顺序=executed_order、40/40输入一致）。人工发现：A 41587edited report写“右上角”而bbox=[742,0,1000,193]为左下、synthesis写左下；C同一case closing写“左上角”、synthesis写左下——属文字方位与bbox/候选不一致，结构化区域检查未覆盖文本方位。B0 55762edited 局部Tampered bbox IoU仅.0409是其采纳了TruFor c1候选（ID/bbox与token一致）但相对真值mask定位错，属候选选择/定位错误而非引用ID错误。
4. **上下文遗漏/投递错误**：未发现。prompt/input_ids/图片/视觉token哈希40/40一致（vs A0），vLLM prompt_tokens逐请求一致，同工具证据值40/40一致，artifact路径均属本会话，缺失引用E-id=0，顺序错配=0，无undelivered_field_reference；各工具集合差异是模型自主调用路径差异。
5. **独立synthesis引入新错误**：运行时无内容检查（`state_machine/controller.py:5338-5350` 仅 completed→pass）；离线用同一ledger复核A/B/C+B1–B3 synthesis仅得到同类角色绑定/比较/否定误报，**无 fabricated_expert_result/fabricated_value 等真实新引用错误**。但独立synthesis会继承上游规则误判（如C `eb_gen_081_ostrich__original` 水印强响应被写成支持局部编辑，数值引用本身真实；B/C 41587edited语义上忽略强候选），且无运行时检查拦截。
6. **检查器误判/漏检**：运行时30行+离线synthesis复核均以检查器FP为主；漏检人工规则错误：C eb081_ostrich original（水印例外违反，evidence_check pass）、B/C 41587edited（强候选被忽略/无第二专家借口，pass）、A41587方位矛盾、独立synthesis规则传递。检查器caveat本身声明“只覆盖已定义模式”，但上述误报属于实现与声明的边界不符。

### 6.3 代码缺陷、根因与建议修复（本轮未改代码）

| # | 代码位置 | 缺陷/根因 | 触发实据 | 建议修复 |
|---|---|---|---|---|
| 1 | `utils/evidence_ledger.py:_number_field_role` L1279–1300（及`_ROLE_PATTERNS`/`_field_matches_role`） | 用子句内最近关键词决定数字角色，忽略语法附着、否定短语（无高响应）、并列结构（响应…且可靠性…）、阈值括号（阈值（0.5））和“约占画面”等面积表达 | Wukong/Glide/mnw0858/A e283/B3 eb70/A eb024及离线synthesis多条 | 改为语法/邻接绑定：数字前紧邻短语优先、识别“阈值（X）”绑定threshold、按“且/而”切分并列、屏蔽否定/泛指短语；显式分数cue优先于后文“响应区域”；增加这些回归用例 |
| 2 | `utils/evidence_ledger.py:99-112,1257` `_is_claim`/`NON_EXECUTION_MARKERS` | 未按模块契约排除“若/如果 + expert + 返回/给出 + 一致/矛盾”等条件假设句 | B0 51724edited fabricated_expert_result×2 | 增加条件/假设子句识别（尤其未执行专家+条件连词+结果名词），或仅当完成时态/实际数值断言时判虚构 |
| 3 | `utils/evidence_ledger.py:_rule_threshold_context_at` L306–319 | 任意比较词“低于/高于/以上/以下”即触发阈值上下文，把测量值比较当规则阈值 | columbia19 (C0/B1) “低于0.53”、Midjourney B2“低于0.3”、离线synthesis“0.787以上” | 要求同一子句在数字近邻出现阈值/强档/规则等明确规则词（或“>0.75即强候选”等句式），比较词单独不触发；对真实测量值的近似上界可按测量值容忍处理 |
| 4 | `utils/evidence_ledger.py:ENUMERATOR` L81；`_numbers_in`；`_matches` L240–244 | ①冒号后列表序号“1）/2）”未剥离；②“返回3个自有候选”被当测量数值；③严格半ULP四舍五入容差把0.897541的截断写法0.897判fabricated_value | B1 0857；B1 0824；B3 44747 | 扩展ENUMERATOR覆盖冒号/中文括号后序号；过滤量词“个/项/张/次”数量；对真实字段的截断/四舍五入差异改用容差报告候选而非虚构（同时保留精确性告警字段） |
| 5 | `state_machine/controller.py:_same_region_citation_findings` L1312–1410 | 单专家未测PIM（overlap为空）也会触发same_region_citation，且未排除“尚未测量/若/可能/当前无”假设否定句 | B0 62b0、B1 eb026bird | 仅当实际存在PIM测量且文本断言两位专家同区共同支持时检查；将否定/条件/未测语句排除；若PIM未测则跳过而非报defect |
| 6 | `state_machine/controller.py:2948-2957` + `utils/parser.py:407,458` | `protocol_action` 的 `unclosed_output` 被统一当作“多动作”协议违规并计数/发错误纠正；client `validate_tag_structure` 对完整`<verdict>`缺`</reasoning>`/裸verdict反复重试但不阻止controller最终采纳，重试从头生成可能改变结论 | B2 3aac协议违规2/裸verdict重试；B2/B3 eb016edited 515token缺闭合标签→重试变Uncertain/Tampered→validation failed | 区分 `unclosed_output` 与多动作：对未闭合发格式/截断续写纠正且不增加protocol_violations；对齐client与controller对裸verdict/缺闭合标签的接受策略；格式纠正优先修复标签而不是重采样重写结论 |
| 7 | `state_machine/controller.py:5338-5350` | synthesis_check仅检查completed，不对独立synthesis做证据/规则复核 | 全部synthesis；离线复核发现同类FP但无真实虚构 | 将修复后的ledger/同区/规则检查离线或运行时应用于synthesis输出，并与冻结report/verdict做一致性审计（仅记录/警告优先，避免改变冻结标签） |

## 7. 七问回答

1. **vLLM并发4能否稳定复现自身结果？不能。** B1/B2/B3在相同配置/seed0/样本顺序/全新服务/40张固定清单上：任意两轮40/40样本的所有模型原始输出均不同，首处分歧主要在第1次调用（call0 29–30/40）；总体verdict一致32/40（80%）、局部local一致仅16/40（40%）、总体+局部联合标签一致仅15/40（37.5%）、顺序一致31/40（77.5%）、bbox一致29/40（72.5%）。逐轮总体正确32/33/30、局部23/28/21、编辑TP7/8/7、未编辑FP0/1/4、截断6/13/1、重试6/15/3。因子子集上B(c4+Cache开)标签一致0/5、原始输出全同0/5；V4N(c4+Cache关)原始输出全同0/5、标签一致仅2/5；而Transformers串行T与vLLM c1(Cache开)V1P各3轮原始输出5/5全同。因此c4连续批处理本身不可靠复现；非确定性来自并发批处理调度/数值路径，不是Prefix Cache（关Cache仍波动；c1开Cache可复现）也不是输入/缓存数据（首调prompt/input_ids/图像哈希40/40一致）。
2. **§14.161 B相对A的准确率下降是持续退化还是运行波动？以运行间波动为主，不能判定为持续固定退化；但存在真实且可复现的后端数值路径差异与定位弱点。** 固定40图上A0总体33/局部24、B0 32/20（恰好复现全60的-1/-4）；B1–B3总体32/33/30（均值31.67，仅比A0低1.33）且局部23/28/21（均值24.0，与A0持平，B2比A0高4）。三轮局部范围7/40=17.5pp、总体3/40，波动幅度覆盖全60的-1/-4差距；25/40样本标签随轮变化。另一方面：V1P(c1确定性vLLM)在5张波动子集上与Transformers原始输出5/5不同、标签仅2/5相同、正确数6/6 vs T 9/12，说明vLLM数值路径有确定性后端偏移（可复现地在41587edited、0857等案例上给出不同/错误结论）；诊断40上B1–B3三轮bbox IoU .346/.369/.371均低于A0 .413、hit .462–.538低于A0 .615，编辑TP均值7.33略低于A0 8，定位稳定性存在持续弱项。因此§14.161单次B结果不能当作“稳定退化”，但也不能认为vLLM与A等价；应用重复分布/确定性后端评估。
3. **Prefix Cache / 后端差异 / 批处理调度分别的影响：** ①批处理调度（并发4连续批处理）是运行间波动的主因：V1P(c1+Cache开)和T三轮原始输出全同（5/5样本），B(c4+Cache开)0/5标签一致、原始0/5全同，V4N(c4+Cache关)原始0/5全同、标签2/5一致，且服务日志显示三轮峰值并发4、时间加权活跃3.53–3.71、活跃重叠/到达时刻不同；②后端差异：同配置单请求/c1，vLLM与Transformers首调原始输出5/5不同（共同前缀后首个token即分歧），标签2/5相同、正确6/6 vs 9/12；V1P生成15,267 tokens/5图 vs T9,815（+55.5%），总墙钟407s≈T393s（无加速）；③Prefix Cache：开Cache的c1仍100%可复现，关Cache的c4仍不可复现，Cache不是非确定性根因；B c4命中76–77%，主要影响速度/复用，B on与V4N off间标签同2/5、顺序4/5、bbox3/5但还混入B复用40图与子集调度差异；按固定子集速度，V4N(c4关)总231–283s/5图（41–52s/图服务）相对T393s/5图约1.4–1.7×总墙钟加速（服务约1.8×），但以波动为代价。
4. **格式/截断是否需增预算或改解码配置？不应全局增预算；应先修格式重试/解析/重复循环工程问题，解码参数调整需后续受控实验。** 25次§14.161截断+20次B1–B3截断均为调查2048预算（synthesis1024无截断），全部发生在工具返回分析/LAST_CHECK响应阶段，均为未闭合标签且输出呈现重复段落/周期句退化循环；多数重试从头重生成并输出提前verdict，随后被LAST_CHECK强制补测，增加轮次/token且可能改变路径。固定输入回放2048全部5/5逐字节复现原失败输出；4096下4/5仍截断且与2048前缀完全相同并继续重复（耗时/token翻倍），仅1/5(B 51724edited)在966 tokens自然结束为有效verdict。另B2 3aac暴露`unclosed_output`被controller误当多动作协议违规、裸verdict被client反复拒绝却被controller最终采纳；B2/B3 eb016edited因仅缺`</reasoning>`的515-token完整verdict被拒重采样后转成无效Uncertain/Tampered并耗尽turn预算，synthesis skipped。建议优先修复重复/截断检测与纠正策略、区分unclosed_output、对齐client/controller接受策略；不要未经验证全局加到4096（4/5白耗2×预算且仍失败）；若后续试重复惩罚/停止序列/选择性更大预算，应固定输入回放并重新测质量/稳定性，本轮保持默认不变。
5. **证据引用错误是否存在明确代码缺陷？是，明确缺陷在evidence_check检查器及协议处理，而非模型虚构证据或并发污染。** 全60 A/B/C + B1–B3共300条记录产生30行runtime finding、16个非pass会话（11 failed、5 pass_after），全部归因于检查器模式误判/过严（29/30行可确定FP；C0 ADM两行为把raw_metric 0.41337说成“低响应”的措辞歧义，数字与专家正确、非虚构）。具体代码：`utils/evidence_ledger.py`角色绑定`_number_field_role`(L1279-1300)按最近关键词导致Wukong/Glide/mnw0858/A e283/B3 eb70/A eb024等错配；`_is_claim`/`NON_EXECUTION_MARKERS`(L99-112,L1257)未豁免“若pim返回…”条件假设（B0 51724）；`_rule_threshold_context_at`(L306-319)把“低于0.53/0.3/0.787以上”测量比较当规则阈值（C0/B1 columbia19、B2 Midjourney、offline synthesis）；`ENUMERATOR`(L81)漏冒号后序号、“3个自有候选”当测量、`_matches`(L240-244)把0.897 vs实际0.897541的截断舍入判fabricated_value（B1 0857/0824、B3 44747）；`state_machine/controller.py:_same_region_citation_findings`(L1330-1410)在PIM未测且文本为“尚未测量/若/当前无”时仍报defect（B0 62b0、B1 eb026bird）；`state_machine/controller.py:2948-2957`把`unclosed_output`误当多动作协议违规；`synthesis_check`只在`controller.py:5338-5350`检查completed，不做内容/证据检查。独立synthesis离线复核只出现同类检查器FP，未发现真实新造专家结果/数值；人工发现的真实问题（C ostrich水印强响应支持Tampered、B/C 41587忽视强候选、A 41587报告方位右上与bbox左下矛盾、B/C closing方位错）属于规则应用/语义检查覆盖缺口（检查器pass）。并发隔离检查：所有evidence路径均属本会话、artifact存在、引用E-id全在本链、证据链顺序=executed_order、image_path一致、cited_missing=0、foreign_path=0、首调输入哈希40/40一致，无跨会话证据/图片/缓存/工具状态污染证据。
6. **优先修复项（本轮未改，按优先级）：** P0 修复evidence_check检查器（角色绑定/条件假设/阈值比较/序号计数/舍入容差/单专家same_region；用上述16会话作回归测试），避免FP触发额外纠正轮与错误failed指标；P0/P1 修复格式/协议/截断处理（`unclosed_output`分类与提示、client/controller verdict接受对齐、缺闭合标签的修复而非采样重写、重复退化检测/格式纠正、选择性预算策略），并针对B2/B3 eb016/B2 3aac回归；P1 评测治理：正式评测不使用c4单次结果，若要vLLM需先解决确定性或强制重复+报告波动，保留A作为正式权威后端；P1/P2 可选语义检查（水印例外、强候选采纳、文本方位与bbox一致性、独立synthesis证据/规则复核），但需策略复核后再动；P2 再谈性能优化，不先以速度换不可复现质量。
7. **是否值得继续保留vLLM c4作为正式批量评测候选？不建议作为正式深判批量评测/权威结论后端保留；正式仍用A（Transformers原始串行）。** c4速度优势显著（§14.161 60图总3.62×/4.04×；本子集V4N c4关约1.4–1.7×总墙钟），但自身重复联合标签一致仅37.5%、局部40%、原始输出任意两轮全不同；后端偏移在确定性c1即存在（原始输出5/5不同、标签3/5不同、正确低于T）；在修复检查器/格式工程问题前，也不应把c4单轮结果作为训练/评测监督。仅可在明确非权威初筛场景保留vLLM c4并强制人工复核/多轮重复不确定性报告，且需先完成上述P0/P1并对重复稳定性达标后再评估是否升级为正式候选。
