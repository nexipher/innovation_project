# §14.124 空间分析与专家证据采纳迁入正式深判（16 图对照）

## 0. 结论摘要

- C（§14.124）16 图：总体 **14/16**、总体弃权 **1**、真图误报 **1**、Fake 检出 **12/12**、局部 Tampered **3/8**、局部 FP **1/8**、局部弃权 **4/8**、IoU **0.2193**、总体+局部同时判对 **5/16**。
- **决定性负结果**：`autosplice__51724__authentic` 是 Real/Not，C 判成 **Fake/Tampered**。TruFor 在墨镜反射区域给出 .715 响应/.475 中等可靠性，模型把镜片中的游戏画面反射误读为“局部内容替换/添加”，未调用 PIM，也未使用“镜片反射/遮挡”这个具体非编辑解释。这是新增真图误报。
- **强证据补充集 4/4**：`canonxt 11`、`canong3 18`、`canong3 04`、`eb_gen_016` 都是 **Fake/Tampered**；离线回放的强证据采纳在补充集上保留。
- **但 16 图的弱/中可靠性 与 PIM 复核未迁移成功**：`44747` 只有 probe、没有局部测量；`67476` probe→TruFor 后局部 Uncertain，未调 PIM；`024 cat edited` 只有 probe，并错误声称“预算只允许一次工具调用”；`024/026` 配对没有形成“内容编辑 vs 水印/背景”的清晰区分；`55762` IoU 0.0409，与 B §14.115 的 0.0409 持平，没有改善。
- **PIM 实际调用为 0**：16 图没有任何 PIM 首调或复核；`67476` 的 PIM 复核意向没有变成调用。
- **迁移结论**：**不值得扩到原 60 图回归**，也不建议把本轮提示/裁剪合并进正式管线。强证据补充集有效，但 16 图仍低于 B 的总体（14<15）、新增真图误报、PIM/局部调查未修复；应先修 51724 类反射误报、44747/024 的局部测量触发、67476 的 PIM 复核，再谈 60。

## 1. 目标、范围与配置

在 `codex/deep-evidence-review` 上，以 §14.121 正式深判管线为基础，把 §14.123 v4 的整物体编辑假设、区域内部/边界/周边三层分析、专家证据采纳与具体反证迁入正式 Agent；用 §14.115 原 16 图跑完整自主调用，并补测 §14.121 的 4 张验证样本。C 为本轮；A 为 §14.113.4，B 为 §14.115。本轮不扩 60/200、不改快判、不 SFT、不合并 main。

- 模型：Qwen3-VL-8B-Instruct `0c351dd0...`，BF16，non-thinking，greedy。
- 深判：FIRST LOOK off，LAST CHECK on，candidate exclusion on；工具 probe/trufor/pim 自主调用；专家缓存 `five_dataset_baseline60_20261206/cache`。
- C：`max_new_tokens=1536`，`FORENSIC_LOCAL_CONTEXT_MARGIN=0.25`，`FORENSIC_VISIBLE_ARTIFACT_PATHS=basename`（§14.117 稳定文件名）。
- C prompt：17,510 chars / 17,810 bytes，SHA256 前 16 位 `ee769d1193dc748e`。
- A §14.113.4：长提示 41,654 chars，greedy 1024，无 25% 外扩，旧路径。
- B §14.115：紧凑提示 15,545 chars（15,845 bytes，`b261f28f526fad42`），greedy 1024，无 25% 外扩；B 运行使用 full session 证据路径。
- 因此 C vs A/B 同时差在提示、裁剪范围、生成上限和证据路径；不能把差异全部归因于空间方法。

## 2. 提示词、局部返回提示与 25% 上下文裁剪

- `mllm/message_builder.py` 的 `DEEP_COMPACT_LOCAL_EXPLANATION` 增加：整物体拼接/插入/替换假设；区域内部、边界、周边三层；候选 bbox 实际覆盖内容（不能用全图其他显著物体替代）；强响应+高同区可靠性+具体内容区域支持 Tampered；水印/自然边缘/纹理/压缩伪影必须匹配热区位置、形状、范围；无合理非编辑解释时保留专家支持；无可见编辑时如实报告；允许一般编辑方式假设，禁止编造视觉异常/具体步骤；TruFor 同区可靠性不足/覆盖不完整/定位不清时可考虑 PIM 复核，但不强制。
- `state_machine/controller.py` 的局部返回提示同步以上读法，并说明附件裁剪是“实际候选区域外扩 25% 的周边上下文”，候选定位/统计/`suspicious_regions` 仍使用实际 bbox。
- `experts/trufor.py` / `experts/pim.py`：TruFor 原图/异常/可靠性、PIM 原图/异常裁剪均围绕专家候选区域外扩 25%；布局保留 actual `region_pixels`/`region_normalized_1000`，新增 `crop_pixels`、`crop_normalized_1000`、`context_margin`、`context_applied`。视觉裁剪锚定专家候选，而不是模型预调用 bbox；完整原图仍在首轮。
- `state_machine/evidence_tokenizer.py` 在模型可见布局/artifact_meaning 中说明上下文外扩，且明确 crop 边界不是 bbox。
- 未新增控制器裁决规则、未强制调用专家、未修改模型标签；最终校验、LAST CHECK、PROBE 分档/低分方向 Real、工具池、预算、缓存保持不变。

## 3. 16 图 A/B/C 指标

| 指标 | A §14.113.4 | B §14.115 | C §14.124 |
|---|---:|---:|---:|
| 总体判对 /16 | 13 | **15** | 14 |
| 总体弃权 | 2 | 1 | 1 |
| 真图判对 /4 | 2 | 3 | 2 |
| 真图误报 | 1 | 0 | **1** |
| 真图弃权 | 1 | 1 | 1 |
| Fake 检出 /12 | 11 | 12 | 12 |
| 局部 Tampered /8 | 4 | 3 | 3 |
| 局部 Not tampered /8 | 2 | 1 | 1 |
| 局部弃权 /8 | 2 | 4 | 4 |
| 局部误报 /8 | 3 | 0 | **1** |
| IoU（8 编辑图） | 0.4015 | 0.2085 | 0.2193 |
| 总体+局部同时判对 | 6 | 7 | 5 |
| 专家调用 | 38 | 26 | 27 |
| 1/2/3 专家样本 | 0/10/6 | 6/10/0 | 5/11/0 |
| 局部覆盖 /16 | 16 | 11 | 12 |
| 模型轮次 | 92 | 61 | 59 |
| 总耗时 s | 2418.4 | 992.4 | 953.0 |

C 的总体 14 低于 B §14.115 的 15，真图误报 1（B0），局部 Tampered 3 与 B3 持平，IoU .2193 略高于 B .2085，但总体+局部同时判对 5 < B7、局部 FP1 > B0、PIM0 < B1。相对 A，总体 +1、局部 FP 3→1、IoU .4015→.2193、同时判对 6→5。C 不是全面优于任何基线；此前把 §14.114 当作 B 的表格已按 §14.115 原始 records 修正。

## 4. 16 图逐图分析与重点案例

| sample | truth | A | B | C | C calls | C 局部测量 | C IoU | C PIM |
|---|---|---|---|---|---|---|---|---:|---|
| 0858 | Real/Not | Real/Not | U/U | **Real/Not** | probe→trufor | 是 | — | 0 |
| 51724 authentic | Real/Not | U/U | Real/U | **Fake/Tampered** | probe→trufor | 是 | — | 0 |
| 19 edited | Fake/T | U/T | Fake/T | **Fake/T** | trufor | 是 | .9917 | 0 |
| 44747 edited | Fake/T | Fake/T | Fake/U | **Fake/U** | probe | 否 | — | 0 |
| 67476 edited | Fake/T | Fake/T | Fake/U | **Fake/U** | probe→trufor | 是 | — | 0 |
| 55762 edited | Fake/T | Fake/Not | Fake/T | **Fake/T** | probe→trufor | 是 | .0409 | 0 |
| 024 cat original | Fake/Not | Fake/Not | Fake/Not | **Fake/U** | probe→trufor | 是 | — | 0 |
| 024 cat edited | Fake/T | Fake/Not | Fake/T | **Fake/U** | probe | 否 | — | 0 |
| 026 bird original | Fake/Not | Fake/T | Fake/Not | **Fake/U** | probe→trufor | 是 | — | 0 |
| 026 bird edited | Fake/T | Fake/T | Fake/Not | **Fake/U** | probe→trufor | 是 | — | 0 |
| 0824 | Real/Not | Fake/T | Real/Not | **Real/U** | probe | 否 | — | 0 |
| 3aac | Real/Not | Real/Not | Real/U | **U/U** | probe→trufor | 是 | — | 0 |
| SD15 | Fake/Not | Fake/T | Fake/Not | **Fake/Not** | probe→trufor | 是 | — | 0 |
| 110 edited | Fake/T | Fake/U | Fake/U | **Fake/T** | probe→trufor | 是 | .1826 | 0 |
| 303 | Fake/Not | Fake/U | Fake/U | **Fake/U** | probe | 否 | — | 0 |
| 51724 edited | Fake/T | Fake/U | Fake/U | **Fake/Not** | probe→trufor | 是 | — | 0 |

### 4.1 Columbia 19：单专家正确，但不是 PIM

19 只调用 TruFor（1 次，2 轮，30.0 s），T/Fake，IoU .9917；报告说候选覆盖绿色叶片，高响应 .988/可靠性 .981，整物体边缘不自然。单专家结案能力保留，但**不是“单 PIM”**；PIM 未调用。

### 4.2 44747：没有实际获取局部证据

44747 只有 probe（Fake 0.9604），局部 U；`last_check` 两次 closure_review 都选择解释而非补测。未获取 TruFor/PIM，不能算“实际获取并采纳局部证据”。

### 4.3 67476：没有自主调用 PIM

67476 为 probe→TruFor，局部 U；TruFor 候选 c1 面部/上身响应 .750、同区可靠性 .414（中等）；模型认为“未达强信号”，没有调用 PIM 复核，也没有把候选升级/排除；总体 Fake 由 PROBE .9485 支撑。用户要求的“自主调用 PIM、复核后改善裁决/定位”未发生。

### 4.4 55762：局部 Tampered 保留，IoU 没有改善

55762 为 probe→TruFor，T/Fake；bbox [406,365,652,529] 与真值 mask 的 IoU **0.0409**，B 为 0.041，基本没有改善；上下文裁剪没有带来更好的定位。单专家（TruFor）证据被采纳，PIM 未调用。

### 4.5 024 / 026 配对：区分不稳定

- 024 original：B §14.115 为 Fake/Not，C 为 Fake/U；024 edited：B 为 Fake/T、IoU .6443，C 只有 probe、局部 U，报告还错误声称“预算只允许一次工具调用”（实际 MAX_EXPERT_CALLS=5）。B 的配对能区分 original Not / edited T，C 反而 U/U；024 edited 是明确回归。
- 026 original：B 为 Fake/Not，C 为 Fake/U；026 edited：B 为 Fake/Not，C 为 Fake/U。C 两个都是 U，没有形成 original Not / edited T 的区分，也比 B 的局部 Not 更弱。

### 4.6 51724 authentic：新增真图误报（关键失败）

51724 authentic 真值 Real/Not；C 为 **Fake/Tampered**，调用 probe→TruFor，TruFor 在墨镜反射区域 c1 [141,327,547,620] 给出 .715 响应、.475 中等可靠性。原图是人物戴墨镜，镜片里是游戏画面的反射；这是具体的非编辑解释（镜片反射/遮挡），也是本轮最清楚的“反证未被采纳”。模型把反射误读为“游戏画面局部替换/添加”，并因局部 T 把总体拉成 Fake。PIM 未调用；LAST CHECK 没有触发（last_check_total=0）。这是新增真图误报，也是本轮最重要的负结果。

### 4.7 0858 / 0824 / 3aac

- 0858 Real/Not 正确（probe→TruFor；TruFor 低响应）；B §14.115 为 U/U，C 是改善。
- 0824 Real/U：总体正确，但局部未测（probe only）；B 为 Real/Not，C 的局部 U 是不必要弃权。
- 3aac Real→U/U：B 为 Real/U，C 新增总体弃权；TruFor 候选 .4864/可靠性 .463，未能支持局部。
- 真图层面：C 2/4 判对、1 FP（51724 authentic）、1 弃权（3aac）；A 2/4、1 FP（0824）、1 弃权；B 3/4、0 FP、1 弃权。C 没有比 B 更好地控制真图误报。

### 4.8 110 / 51724 edited / SD15 / 303

- 110 edited：C 为 T/Fake（IoU .1826），B §14.115 为 U，局部采纳有改善；这是本轮少数弱/中证据收益。
- 51724 edited：B 为 U，C 为 Not，局部 Not 与真值 T 不符；TruFor c1 只是边缘微响应 .533/可靠性 .995，模型把它解释为边缘/压缩而非内容编辑；没有 PIM。
- SD15：Fake/Not（B §14.115 为 Fake/Not；A T），局部 Not 符合真值。
- 303：Fake/U；没有局部测量。

### 4.9 视觉编造、内容错位与具体反证

- **51724 authentic**：把墨镜中的真实游戏画面反射误读为局部替换/添加；反证（镜片反射/遮挡）就在热区内部且位置形状相符，模型没有采纳。这是新增真图误报的直接原因。
- **024 cat edited**：“预算只允许一次工具调用”是错误陈述；工具池仍有 TruFor/PIM，且实际预算为 5 次专家/6 轮；模型用这个错误理由跳过局部测量。
- **026 edited**：把鸟形主体视为 AI 生成特征、同区可靠性 .414 中等，最终 U；没有编造工具证据，但保守到漏掉真值 T。
- **11/04 补充集**：最终 T/Fake 且定位正确；04 报告明确写出“圆形孔洞、边缘不规则、光照/透视/景深不一致”，比 §14.123 v2/v3 的“无接缝”有改善；11 的候选裁剪应聚焦鸭子，报告不再只说书籍。
- 未发现编造工具证据 ID 或具体编辑步骤；未出现 local T + 总体非 Fake；最终校验/标签一致性均 pass。

## 5. LAST CHECK、PIM、生成与成本

- LAST CHECK：16 次（closure_review 16；补测 10/解释 6）。无标签冲突、无重写、无 `verdict_validation_failed`、无 ungrounded 局部降级；最终校验全部 pass。
- PIM：**0 次调用**（首调 0、TruFor 后复核 0、采纳 0）。这是本轮相对 §14.123 离线 PIM 意向设计的直接落差；67476/51724 authentic 的中等可靠性没有触发复核。
- 专家：probe 15 次、TruFor 12 次、PIM 0 次；首调 probe 15、TruFor 1、PIM 0；1/2 专家样本 5/11，无 3 专家样本。
- 生成：21,149 tokens，平均 1,321.8/样本；模型轮次 59（均值 3.69）；格式重试 0；截断 0；无 timeout/推理失败；总耗时 953.0 s（均值 59.6 s）。
- 局部覆盖 12/16（编辑 6/8、未编辑 6/8）；B §14.115 为 11，A 为 16。

## 6. 补充验证（§14.121 四张，去重后单独汇报）

四张均不在 16 图清单内；单独运行、单独统计，不混入 16 图指标。

- **总体/局部**：4/4 **Fake/Tampered**；局部 FP 0；4/4 局部测量覆盖；IoU 均值 **.7653**。
- **PIM**：0 次调用（11/18/04 只用 TruFor；016 为 probe→TruFor）。
- **运行**：4/4 成功、0 failure/timeout；5 次专家调用；1 专家 3 张、2 专家 1 张；9 轮；4,028 tokens；212.0 s；无格式重试/截断；LAST CHECK 0；最终校验全部 pass。
- **逐图**：
  - `canonxt 11`：Fake/T，TruFor only，IoU **.9566**；报告正确识别“黄色橡皮鸭”，高响应 .993/可靠性 .988，符合整物体替换/插入。相对 §14.121 的 U/U，本轮修复。
  - `canong3 18`：Fake/T，TruFor only，IoU **.9825**；识别右下绿色植物、热区与轮廓一致。
  - `canong3 04`：Fake/T，TruFor only，IoU **.9808**；报告明确写出圆形孔洞、孔洞边缘与墙面纹理不一致、内部物体光照/透视/景深不匹配；这是相对 §14.123 v2/v3 “无接缝”的明显改善（但报告仍有一句“无明显可见编辑痕迹”，与前述孔洞描述略矛盾）。
  - `eb_gen_016`：Fake/T，probe→TruFor，IoU **.1415**；probe .2503 方向 Real，但 TruFor .7992 局部高响应、向日葵/字母区域可靠性中等，模型以局部 T 判总体 Fake；定位仍弱。

补充集说明：**强证据采纳和整物体/空间分析在 4 张强样本上确实迁移成功**（4/4，11/04 定位高）；但这不能抵消 16 图的 51724 真图 FP、PIM 0 次和弱/中证据失败。

## 7. 是否值得扩到原 60 图

**不值得扩到 60，当前也不建议迁移正式管线或锁定基线。** 补充集 4/4 说明强证据方法有效，但 16 图的真图误报/PIM/弱证据失败是阻塞项。理由：

1. C 16 图总体 14 < B 15；真图误报 1 vs B 0；51724 authentic 是新增真图 FP，且原因是可解释的镜片反射被误读为编辑。这个失败比局部召回收益更严重。
2. PIM 实际调用 0；44747 没有局部测量，024 edited 错误声称预算不足，67476 没有 PIM 复核；局部调查触发/复核仍是主要瓶颈。
3. 024/026 配对没有稳定区分；026 edited 最终 U；024 edited 仍 U。
4. 55762 IoU .0409 与 B §14.115 .0409 持平，没有改善；19 是单 TruFor 而非单 PIM。
5. 强证据补充集 4/4 T 说明空间/专家采纳在强证据上有效，但 16 图弱/中证据和真图控制没有同步改善；提示/裁剪存在过拟合与过度自信风险。
6. C 的 1536 tokens、25% 外扩和 basename 路径与 A/B 不同，不能把 16 图差异全部归因于方法；需要先做受控的 16 图消融。

下一步应先修：51724 类反射/遮挡反证、局部测量触发（44747/024）、中等可靠性 PIM 复核（67476/51724 authentic）、026 配对；然后再做 16 图复验，才考虑 60。**本轮不扩 60/200、不 SFT、不合并 main。**

## 8. 产物

- 16 图最终：`sft_data/evidence_review60_20261210/rep14_124_rep16_20261212/`（records/traces/run.log/run_meta/samples/analysis）。
- 补充集最终：`.../rep14_124_supp4_20261212/`。
- Prompt：`analysis/prompt_deep.txt`；运行配置：`run_config.json`。
- 代码 commit `7eed54fc`（含 `dbcbc0c3`/`981fc583`/`cf198910`/`aead92d1`）；结果数据与文档提交见后续 commit。
- 本轮未改快判、未扩 60/200、未 SFT、未合并 main。
