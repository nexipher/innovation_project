# §14.125 证据可靠性分档与 PIM 自主复核（16+4 图）

## 0. 结论摘要

- C（§14.125）16 图：总体 **14/16**、总体弃权 **1**、真图误报 **1**、Fake 检出 **11/12**、局部 Tampered **1/8**、局部 FP **1/8**、局部弃权 **6/8**、局部 Not **1/8**、IoU **0.1291**、总体+局部同时判对 **3**、PIM 调用 **2**。
- B（§14.115）15/16、局部 T3、局部 FP0、IoU .2085、26 次调用、同时判对7、PIM1；D（§14.124）14/16、局部 T3、局部 FP1、IoU .2193、27 次调用、同时判对5、PIM0。C 相对 D **局部 T 3→1、Fake 检出 12→11、IoU .2193→.1291、同时判对 5→3、PIM0→2、截断0→1**；相对 B 总体 -1、真图 FP1 vs0、局部 T1 vs3、IoU .1291 vs .2085。
- **51724 authentic 仍为 Fake/Tampered 真图误报**：模型已同时写出“编辑解释（插入/替换）”与“非编辑解释（镜面反射）”，但以“反射图像与真实背景透视/光照/景深不一致”为由选择编辑，未调用 PIM；反射反证仍未消除误报。
- **024 cat edited 调用 PIM 后总体反而 U**：PROBE .8938 高分段、TruFor 局部 .5006/可靠性 .435、PIM 无同区响应；模型输出总体 Uncertain，违反“高 PROBE 仍支持总体 Fake”的字段语义，也丢失 Fake 检出。
- **67476 未调 PIM，且 truncated=1/format_retry=1**：TruFor 面部 .750/可靠性 .414 中等；模型最终局部 U，未用 PIM；输出截断/重试是新的运行问题。
- **44747/024 original 仍只调 PROBE**；44747 没有局部测量；024 edited 虽调 PIM 但最终 U；**55762 局部 U（D/B 为 T）**，IoU 仍 .0409；110 也由 T 退回 U。
- **19 调用 TruFor→PIM，PIM 同区支持，最终 T/Fake，IoU .9917**；3aac 由 D 的 U/U 改为 Real/U；026 original 由 D 的 U 改为 Not；这是少数收益。
- **补充集 4/4 Fake/Tampered**：11/18/04/016 全部保留；18/04 为 PIM-only T/Fake，PIM 首调/单专家能力在强样本上可用，但 16 图的 PIM 复核没有正向改判。
- **结论**：本轮可靠性分档没有改善整体，反而让局部判断过度保守；PIM 调用增至 2 次但没有产生正向改判，51724 真图误报和 024 总体字段语义问题仍阻塞。**不值得扩到 60 图，不建议迁移正式管线/锁基线。**

## 1. 基线修复与配置

- **基线修复**：`scripts/analyze_rep14_124.py` 原先从 §14.115 三臂报告的中间列读 B，但该列是 §14.114；§14.115 是第三列。现已改为从 `rep14_115_v1_20261211/records.json` 按 sample_id 读取 B，并重生成 §14.124 对照报告与文档。正确 B：总体15/16、局部T3、局部FP0、IoU .2085、26 次调用、同时判对7、PIM1。
- A=§14.113.4（13/16、局部 T4、FP3、IoU .4015、38 调用）；B=§14.115；D=§14.124（14/16、局部 T3、FP1、IoU .2193、27 调用、PIM0）；C=§14.125。
- C 配置与 §14.124 相同：Instruct `0c351dd0`、greedy、1536 tokens、专家缓存、FIRST LOOK off、LAST CHECK on、候选区域+25% 上下文、basename 证据路径。
- C prompt：**18,957 chars / 19,261 bytes**，SHA256 前16位 `2faeb2c2df41a842`；D 17,510 chars；B 15,545；A 41,654。C 相对 D +1,447 chars（+8.3%）。

## 2. 提示词修改

- `DEEP_COMPACT_LOCAL_EXPLANATION` 替换为可靠性感知版本：每次 TruFor/PIM 返回后，先在当前 `<reasoning>/<planning>` 完成内容、响应/覆盖、同区可靠性、支持/限制的简短解读，再补测/结案；图像级分数、候选响应、可靠性分开，不合成新分数。
- 四种证据状态：强响应+高可靠性→优先专家、允许隐性编辑/整物体；可见响应+中低可靠性→同时比较编辑解释（插入/拼接/替换/填补/重绘）与非编辑解释（自然纹理、镜面/玻璃反射、透明材质、阴影、遮挡、水印、压缩、正常成像），按位置/形状/范围/内容比较；低响应+高可靠性→减弱该区嫌疑；低响应+低可靠性→支持/排除均有限，决定是否复核。
- PIM 复核触发：强响应但可靠性不足、编辑/自然解释均合理、热区是具体物体但替换不确定、定位不清/覆盖不完整、准备因局部不足判 U 且另一局部专家可用；能解决具体疑点/改善定位/影响结论则优先实际调用，否则说明原因结案。PIM 后同样先写内容/响应/覆盖及其影响；PIM 无可靠性图。
- 两位局部专家：同区明确响应可相互印证；PIM 可补低可靠 TruFor；分歧比较位置/覆盖/内容；同时响应水印/反射/玻璃等考虑共同误响应；总体 Fake 不完成局部调查。
- 删除 `DEEP_COMPACT_GUIDANCE` 中重复的“无可见伪影不能拒绝强证据”“水印/自然边缘排除”两段；未新增标签、模型轮次、控制器拦截、强制调用、自动改判或新 LAST CHECK 规则；PROBE 策略、最终标签校验、专家预算/缓存未改。

## 3. 16 图 A/B/C/D 指标

| 指标 | A §14.113.4 | B §14.115 | D §14.124 | C §14.125 |
|---|---:|---:|---:|---:|
| 总体判对 /16 | 13 | **15** | 14 | 14 |
| 总体弃权 | 2 | 1 | 1 | 1 |
| 真图判对 /4 | 2 | 3 | 2 | 3 |
| 真图误报 | 1 | 0 | 1 | **1** |
| Fake 检出 /12 | 11 | 12 | 12 | **11** |
| 局部 Tampered /8 | 4 | 3 | 3 | **1** |
| 局部 Not /8 | 2 | 1 | 1 | 1 |
| 局部弃权 /8 | 2 | 4 | 4 | **6** |
| 局部误报 /8 | 3 | 0 | 1 | **1** |
| IoU /8 | 0.4015 | 0.2085 | 0.2193 | **0.1291** |
| 总体+局部同时判对 | 6 | 7 | 5 | **3** |
| 专家调用 | 38 | 26 | 27 | 29 |
| 1/2/3 专家样本 | 0/10/6 | 6/10/0 | 5/11/0 | 4/11/1 |
| 局部覆盖 /16 | 16 | 11 | 12 | 12 |
| 模型轮次 | 92 | 61 | 59 | 63 |
| 总耗时 s | 2418.4 | 992.4 | 953.0 | 1216.3 |
| PIM 调用 | — | 1 | 0 | **2** |
| PIM 复核（TruFor后） | — | 0 | 0 | **2** |
| PIM 采纳 | — | 1 | 0 | 1 |
| 截断/格式重试 | — | 0/0 | 0/0 | **1/1** |

C 的总体与 D 相同（14），真图判断 3/4（D 2/4），但 Fake 检出 11（D12）、局部 T1（D3）、IoU .1291（D .2193）、同时判对3（D5）；PIM 从0增至2但没有正向改判，且 67476 出现截断/格式重试。

## 4. 16 图逐图

| sample | truth | B §14.115 | D §14.124 | C §14.125 | C calls | C IoU | C PIM |
|---|---|---|---|---|---|---|---:|---|
| 0858 | Real/Not | U/U | Real/Not | **Real/Not** | probe→trufor | — | 0 |
| 51724 authentic | Real/Not | Real/U | Fake/T | **Fake/T** | probe→trufor | — | 0 |
| 19 edited | Fake/T | Fake/T | Fake/T | **Fake/T** | trufor→pim | .9917 | 1 |
| 44747 edited | Fake/T | Fake/U | Fake/U | **Fake/U** | probe | — | 0 |
| 67476 edited | Fake/T | Fake/U | Fake/U | **Fake/U** | probe→trufor | — | 0 |
| 55762 edited | Fake/T | Fake/T | Fake/T | **Fake/U** | probe→trufor | .0409 | 0 |
| 024 original | Fake/Not | Fake/Not | Fake/U | **Fake/U** | probe | — | 0 |
| 024 edited | Fake/T | Fake/T | Fake/U | **U/U** | probe→trufor→pim | 0 | 1 |
| 026 original | Fake/Not | Fake/Not | Fake/U | **Fake/Not** | probe→trufor | — | 0 |
| 026 edited | Fake/T | Fake/Not | Fake/U | **Fake/U** | probe→trufor | 0 | 0 |
| 0824 | Real/Not | Real/Not | Real/U | **Real/U** | probe→trufor | — | 0 |
| 3aac | Real/Not | Real/U | U/U | **Real/U** | probe | — | 0 |
| SD15 | Fake/Not | Fake/Not | Fake/Not | **Fake/U** | probe→trufor | — | 0 |
| 110 edited | Fake/T | Fake/U | Fake/T | **Fake/U** | probe→trufor | 0 | 0 |
| 303 | Fake/Not | Fake/U | Fake/U | **Fake/U** | probe | — | 0 |
| 51724 edited | Fake/T | Fake/U | Fake/Not | **Fake/Not** | probe→trufor | 0 | 0 |

## 5. 关键案例与实际解读

### 5.1 51724 authentic（仍为真图误报）

TruFor 候选 [141,327,547,620] 响应 .715、可靠性 .475（中等）。模型 reasoning 明确写出“编辑解释（插入/替换）与非编辑解释（镜面反射）均可能”，但结论仍以“镜面反射图像与真实背景的透视/光照/景深不一致”为由选择 Tampered，未调用 PIM。`last_check_total=0`。**可靠性分档提示没有让模型把“镜片反射/遮挡”当作足够的具体反证**；真图 FP 未消除。

### 5.2 67476（未调 PIM，截断/重试）

TruFor 面部 c1 响应 .750/可靠性 .414（中等）；模型最终 U，没有调用 PIM；`truncated_calls=1`、`format_retries=1`、tokens 3572、elapsed 159.1 s。最终 report 称 TruFor 有中等可靠性、自然纹理/光影可作为非编辑解释，但未复核。PIM 复核对本样本仍未发生，且输出协议出现截断。

### 5.3 024 cat edited（PIM 调用但总体字段语义错误）

probe→TruFor→PIM；TruFor c1 覆盖猫/蛋糕，响应 .798、可靠性 .435；PIM 没有同区响应，模型最终局部 U，并输出总体 **Uncertain**。PROBE .8938 属高分段，按 §14.121 字段语义应支持总体 Fake；模型以局部不足把总体拉成 U，是字段语义/一致性失败。PIM 调用没有带来正向改判。

### 5.4 19（PIM 复核有效支持）

TruFor→PIM，PIM 与 TruFor 热区 IoU .973、响应 .964；模型 T/Fake，IoU .9917，PIM evidence 被采纳。PIM 复核增加了支持，但没有改变局部标签（T 已在 TruFor 后成立）；这是本轮唯一正向的 PIM 使用案例。

### 5.5 44747 / 55762 / 024 original / 110

- 44747：仅 probe，局部 U；没有局部测量，closure_review 解释而非补测。
- 55762：probe→TruFor，TruFor .854/可靠性 .546 中等；模型以“纹理自然、阴影过渡正常”判 U（B/D 为 T/Fake），未调用 PIM；IoU .0409 与 B/D 持平，无改善。
- 024 original：仅 probe，局部 U（B 为 Not）。
- 110：probe→TruFor，TruFor .509/可靠性偏低，模型 U（D 为 T）；局部 T 丢失。

### 5.6 026 / 024 配对

- 026 original：probe→TruFor，局部 Not（B Not、D U）；026 edited：probe→TruFor，局部 U（B Not、D U）。pair 仍不对称，edited 未确认 T。
- 024 original U、024 edited U；PIM 调用在 024 edited 未提供同区支持，pair 没有区分内容编辑与水印/背景。

### 5.7 0858 / 0824 / 3aac / SD15 / 303 / 51724 edited

- 0858 Real/Not；0824 Real/U；3aac Real/U（总体由 D 的 U 修正为 Real）；真图 3/4 正确，但 51724 authentic 仍是 FP。
- SD15 Fake/U（D Not）；303 Fake/U；51724 edited Fake/Not；局部 Not/U 未确认 T。

## 6. 补充验证（§14.121 四张，单独统计）

四张均不在 16 图清单内，单独运行、不混入 16 图。

- **总体/局部**：4/4 **Fake/Tampered**；局部 FP0；4/4 局部覆盖；IoU 均值 **.7285**。
- **PIM**：2 次首调、0 次 TruFor 后复核、2 次采纳；18/04 都是 **PIM-only** 并成功 T/Fake，说明 PIM 首调/单专家能力在强样本上可用。
- **运行**：5 次专家调用；1 专家 3 张、2 专家 1 张；12 轮；5,058 tokens；262.2 s；无截断/格式失败；LAST CHECK 3（全部解释结案，0 补测）；最终校验全 pass。
- **逐图**：
  - `canonxt 11`：TruFor only，T/Fake，IoU **.9566**；正确识别黄色橡皮鸭。
  - `canong3 18`：**PIM only**，T/Fake，IoU **.8374**；PIM 首调并采纳，定位略低于 D 的 .9825，但标签保留。
  - `canong3 04`：**PIM only**，T/Fake，IoU **.9785**；PIM 首调并采纳，保留圆孔判断。
  - `eb_gen_016`：probe→TruFor，T/Fake，IoU **.1415**；强局部证据保留，定位仍弱。

补充集与 §14.124 的 4/4 一致；18/04 的 PIM-only 成功说明 PIM 自主能力有提升，但 16 图中的 PIM 复核仍没有正向改判。

## 7. 运行与校验

- LAST CHECK 16 次（closure16；补测10/解释6）；无标签冲突、无重写、无 `verdict_validation_failed`、无 ungrounded 局部降级；最终校验全部 pass。
- PIM：2 次调用（19、024 edited），均为 TruFor 后复核；PIM 采纳 1（19）；无正向改判，024 edited 总体 U 是负向。
- 专家：probe15、TruFor12、PIM2；首调 probe15、TruFor1、PIM0；1/2/3 专家 4/11/1；局部覆盖12/16（编辑7/8、未编辑5/8）。
- 生成：24,962 tokens；63 轮；截断1、格式重试1；总耗时1216.3 s；无 timeout/推理失败。
- 提示词：C 18,957 chars（D 17,510；+1,447，+8.3%）。

## 8. 结论

**可靠性分档提示没有改善整体，反而使局部判断过度保守；PIM 调用增加到 2 次，但没有正向改判，51724 真图 FP 与 024 总体字段语义错误仍阻塞。** C 总体与 D 同为14，但 Fake 检出 11<12、局部 T1<3、IoU .1291<.2193、同时判对3<5，且新增截断/重试。**不值得扩到 60 图，不建议迁移正式管线或锁定基线。** 下一步应优先修：高 PROBE + 局部 U 的总体字段一致性、镜面反射/遮挡反证、44747/024 的局部测量触发、67476 的 PIM 复核与输出预算；然后重跑 16 图。本轮不扩60/200、不SFT、不合并main。

## 9. 产物

- 16 图：`sft_data/evidence_review60_20261210/rep14_125_rep16_20261212/`（records/traces/run.log/run_meta/samples/analysis/run_config）。
- 补充：`.../rep14_125_supp4_20261212/`。
- Prompt：`analysis/prompt_deep.txt`；报告：`analysis/report.md`；配置：`run_config.json`。
- 代码：`1a137d19`（§14.125 提示）；基线修复 `49df6862`；数据/文档提交见后续。
- 本轮未扩60/200、未SFT、未合并main。
