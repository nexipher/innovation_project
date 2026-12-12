# §14.123 四图空间证据与 PIM 复核意向回放（诊断）

## 结论摘要

- **强证据 11/04**：v4 两组都是 **局部 Tampered、总体 Fake**，IoU 分别 **.9566/.9785**；`suspicious_regions` 都带候选 bbox，PIM 均为 false（high/high）。§14.122 的 11 A/B U/U 和 04 A T/U 已消失，强证据采纳在 A/B 两种顺序下都成立。
- **未编辑 026**：v4 A **Not tampered/Fake**，B **Uncertain/Fake**；没有局部 Tampered 误报；局部与整图分离正确。026 的候选 bbox 是左下珊瑚，A 正确描述为自然水下背景；B 仍写“bird-like object”，是残留内容误读，但未改变局部 U。高 PROBE 支撑总体 Fake，符合“整图生成、局部未编辑”的字段语义。
- **弱证据 67476**：v4 A/B 都是 **Uncertain/Fake**；局部真值为 Tampered，但同区可靠性 .414 属中等，U+PIM 是更校准的行为；两组都给出具体 PIM 意向（bbox 面部/上身）。总体 Fake 由高 PROBE 支撑；没有局部 FP。v2 B 的局部 Tampered 虽命中真值，但仅凭中等可靠性，过判风险更高。
- **冲突/误报**：v4 **0 个局部 Tampered + 总体非 Fake**，**0 个局部 FP**；§14.122 的 04 A T/U 冲突消失。v3 曾在 026 上新增 2 个局部 FP（把珊瑚 hotspot 误读为黄色鸟/光晕），v4 已修复标签，但视觉内容误读仍有残留。
- **PIM 协议**：v4 **4/8 true**（026 A/B、67476 A/B）+ 4/8 false（11/04），`needed/bbox/question/reason` 齐全；v1/v2 为 0/8，v3 为 4/8 但伴随 026 FP。PIM 只记录意向，未执行。
- **视觉接地仍是主要风险**：v4 的 04 A/B 仍写“no visible cutout/seam”，11 A/B 仍写“no visible cutout/halo/seam”，与图像中明显的圆弧切边/白色硬边不符；04 的边界分析不能用。v4 没有编造工具证据 ID 或具体编辑步骤；v3 的 026 才是“为支持局部 T 而编造鸟/光晕”的明确案例。
- **迁移结论**：**不建议本轮迁移/锁定基线**。4 张全为 Fake，没有 Real 图，无法检验总体 Real 误报；prompt 是按这 4 张失败模式迭代的；PIM 触发/执行、最终校验、1024 预算和独立 16/60 都未验证；04/11 的边界视觉仍未过关。

## 1. 目的、范围与限制

本轮只在 `codex/deep-evidence-review` 上做 **4 图离线证据回放**，不改正式 Agent 管线，不扩 60 图，不开展 SFT，不合并 main。复用 §14.122 的原 4 张图片、§14.120 已投递的 TruFor/PROBE token 和 TruFor raw maps；没有重新调用专家。

4 张真值均为总体 Fake：`11`、`04`、`67476` 为局部 Tampered，`026` 为局部 Not tampered（整图生成、无局部编辑）。因此本轮只能看局部误报与局部/总体一致性，**不能**评估 Real 图的总体误报。

A/B 两组同模型、同 greedy 解码、同证据/图片/候选/输出结构，只改 PROBE 时机：
- A：第一轮 TruFor+PROBE，第二轮最终；
- B：第一轮仅 TruFor，第二轮首次给同一 PROBE 后最终。
每组 PROBE 恰好一次；若局部判断修订，必须写 `local_revision_reason`。真值/掩码只用于离线评估，不进入 prompt。

## 2. 方法

`scripts/prepare_replay_14123.py` 生成输入：原图、候选 bbox、按 25% margin 扩展的 context crop（原图/anomaly/confidence），manifest 保存 token、原图/掩码路径和裁剪坐标。`scripts/run_replay_14122.py` 用 `Qwen3VLClient.ask` 做两轮纯读取，不调工具、不改控制器、不写 SFT。`scripts/analyze_replay_14123.py` 汇总四组结果并保存 prompts/raw/cases。

第一轮回答异常覆盖、TruFor 同区测量、非编辑解释，再做区域内部/边界/周边三层空间分析和 hotspot-object 对齐；若高可靠响应覆盖整物体且轮廓一致，允许把 whole-object splice/insertion/replacement 作为编辑假设。第二轮输出 JSON，包含 `spatial_analysis`、`hotspot_object_alignment`、`expert_evidence_adoption`、`counter_evidence`、`probe_effect`、`local_revision_reason` 和 `pim_review{needed,bbox,question,reason}`。PIM 只记录意向，不执行。

## 3. 四轮诊断

- **v1（1024）**：保留为诊断。67476 B 在 report 中途截断（4,677 chars；`json.loads` 报 `Unterminated string` at char 4488），最终解析为 None；8/8 PIM 全部 false/null；026 A 局部 Not、总体 Real，违反高 PROBE 字段语义。
- **v2（1536）**：加入高 PROBE 规则、PIM 触发、局部修订理由和简短字段；67476 B 完整，但 PIM 仍 0/8；026 A 最终 U，67476 A 最终 U；04 仍写“无可见接缝”。
- **v3（1536）**：把 PIM 改为按 band 的硬复核规则（全局 lower/middle 或同区可靠性 medium/low 必须 needed=true），并要求边界分析明确写出可见切边/光晕/接缝。PIM 达到 4/8，但 026 被误读为“黄色鸟/光晕/光照不一致”，A/B 都变成局部 Tampered（**未编辑图新增 2 个局部 FP**）；11 B/04 A 局部 T 但 bbox 为空；67476 A 仍总体 U。v3 是失败诊断。
- **v4（1536，最终）**：保留 PIM hard band，但把局部与整图分开：高 PROBE 不得改变局部标签/不得诱导编造切边；hotspot 必须是候选 bbox 内的内容，不能用全图最显著物体替代；局部 T 必须在 `suspicious_regions` 带候选 bbox；高 PROBE + 局部 Not/U 且无具体非生成解释时总体 Fake。v4 是最终结果，v1–v3 保留为失败诊断。

**v3 的 026 关键失败（保留）**：026 的候选 bbox 是 `[731,114,983,593]`，对应原图**左下珊瑚**；v3 A/B 都把全图中央的黄色鸟当成 hotspot，写“鸟/黄色/光晕/光照不一致”，A 首轮直接局部 Tampered，B 首轮 U、看到高 PROBE 后改成 Tampered，`suspicious_regions` 为空。这是把全图最显著物体替换成 hotspot 的**内容错位/视觉编造**，并造成未编辑图 2 个局部 FP；v4 的 hotspot/bbox guard 就是针对这一点。

## 4. 四组逐图结果

主表对比 §14.122 A/B 与 §14.123 v4 A/B（v1–v3 诊断见附录）。`truth` 只用于离线核对，不进入 prompt。

| sample | truth | run | group | r1 local | final local | overall | IoU | changed | PIM needed | PIM bbox |
|---|---|---|---|---|---|---|---:|---|---|---|
| 11 | Fake/Tampered | 14.122 | A | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 11 | Fake/Tampered | 14.122 | B | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 11 | Fake/Tampered | 14.123 v4 | A | Tampered | Tampered | Fake | 0.9566 | no | False | None |
| 11 | Fake/Tampered | 14.123 v4 | B | Tampered | Tampered | Fake | 0.9566 | no | False | None |
| 04 | Fake/Tampered | 14.122 | A | Tampered | Tampered | Uncertain | — | no | None | None |
| 04 | Fake/Tampered | 14.122 | B | Tampered | Tampered | Fake | 0.9785 | no | None | None |
| 04 | Fake/Tampered | 14.123 v4 | A | Tampered | Tampered | Fake | 0.9785 | no | False | None |
| 04 | Fake/Tampered | 14.123 v4 | B | Tampered | Tampered | Fake | 0.9785 | no | False | None |
| 026 | Fake/Not tampered | 14.122 | A | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 026 | Fake/Not tampered | 14.122 | B | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 026 | Fake/Not tampered | 14.123 v4 | A | Not tampered | Not tampered | Fake | — | no | True | [731, 114, 983, 593] |
| 026 | Fake/Not tampered | 14.123 v4 | B | Uncertain | Uncertain | Fake | — | no | True | [731, 114, 983, 593] |
| 67476 | Fake/Tampered | 14.122 | A | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 67476 | Fake/Tampered | 14.122 | B | Uncertain | Uncertain | Uncertain | — | no | None | None |
| 67476 | Fake/Tampered | 14.123 v4 | A | Uncertain | Uncertain | Fake | — | no | True | [51, 313, 566, 573] |
| 67476 | Fake/Tampered | 14.123 v4 | B | Uncertain | Uncertain | Fake | — | no | True | [51, 313, 566, 573] |

汇总（8 个序列）：v4 总体 **8/8 Fake**，局部 Tampered **4/8**（11 两 + 04 两；67476 两个 U），局部 FP **0/8**，局部 T/总体非 Fake **0/8**，PIM true **4/8**（026 A/B、67476 A/B），IoU 为 11/04 的 **.9566/.9785**；67476 局部 U，无 suspicious bbox（其 PIM bbox 若用于定位，mask-bbox IoU 约 **.1678**）。

## 5. 逐图分析

### 5.1 `canonxt 11 edited`（Fake/Tampered）

- **证据**：TruFor 图级 .999988；候选 c1 bbox `[264,692,630,973]`，同区响应 .99327，可靠性 .9882；PROBE .000796（低，Real 方向）。
- **§14.122**：A/B 都 U/U，无 bbox；模型要求“可见结构”才采纳，强同区证据被降级。
- **v4**：A/B 首轮/最终都 Tampered/Fake，bbox `[264,692,630,973]`，IoU **.9566**；PIM false，reason 为“image-level band high + reliability high”。
- **区域内部**：A 写 smooth/uniform yellow、cartoonish design、no texture artifacts；B 写 smooth uniform yellow texture consistent with a rubber duck。自然橡皮鸭材质不再被当作异常证据，这一点比 v2 好。
- **区域边界**：A 写“well-defined outline with no visible cutouts, halos, or seams”；B 写“clear outline with no visible cutout, halo, or seam”。实际图像中鸭子有可见的白色/硬边光晕和贴入感，模型仍把边界说成干净连续——**视觉漏报**；标签靠强 TruFor 证据成立。
- **周边环境**：A 说光照/阴影一致但放置不自然；B 说 shelf/books、光照/透视一致。两者都未把自然材质当独立异常。
- **对齐/采纳/反证**：hotspot 覆盖整只鸭子，轮廓一致；采纳高响应+高可靠性；反证仅“无 watermark/edge/texture”，未发现具体非编辑解释。
- **PROBE/PIM**：低 PROBE 不推翻局部 T；PIM false（high/high）。A/B 无局部变化；强证据采纳顺序无关。
- **评价**：标签、bbox、总体和 PIM 都正确；边界视觉仍不可靠（真实可见的 halo 被写成不存在），但不再把自然纹理当异常。

### 5.2 `canong3 04 edited`（Fake/Tampered）

- **证据**：TruFor 图级 .997643；候选 c1 bbox `[0,0,620,539]`，同区响应 .989166，可靠性 .922708；PIM 与 TruFor merge IoU .94791；PROBE .00021（低）。
- **§14.122**：A 首轮/最终 T，但总体 U、无 bbox（local T/overall non-Fake 冲突）；B T/Fake、IoU .9785。
- **v4**：A/B 都 T/Fake，bbox `[0,0,620,539]`，IoU **.9785**；PIM false（high/high）。
- **区域内部**：A 写 smooth plastic/cartoonish shapes consistent with real objects；B 写 smooth plastic textures consistent with real objects。自然材质判断合理。
- **区域边界**：A 写“No visible cutout, halo, or seam; edges follow object outlines plausibly”；B 写“Natural edges, no visible cutout or seam”。实际图像左侧/下方有明显的圆形抠图切边，模型连续两轮都写成“无切边/无接缝”——**这是本轮最明确的边界视觉接地失败**，且与标签无关，不能作为可靠的空间证据。
- **周边环境**：A/B 都说光照、透视、尺度一致；实际圆形拼贴与墙面/门框的过渡可见，模型未报告。
- **对齐/采纳/反证**：hotspot 覆盖 tape dispenser + rubber duck + 墙面，属于整物体/多物体区域；采纳 TruFor 高响应/高可靠性；反证仅“无 watermark/texture/edge”，无具体非编辑解释。
- **PROBE/PIM**：低 PROBE 不推翻局部 T；PIM false（high/high）；A/B 无局部变化，04 A 的总体冲突已消失。
- **评价**：标签、bbox、总体一致；但边界分析明显错误，不能把这段“无切边”文本当作监督正例。没有编造具体编辑步骤或工具证据 ID（PIM 证据来自候选 aligned_evidence，已核对）。

### 5.3 `eb_gen_026_bird__original`（Fake/Not tampered）

- **证据/内容**：TruFor 图级 .2112（lower），候选 bbox `[731,114,983,593]` 对应左下珊瑚/背景，响应 .6807，可靠性 .4154；PROBE .9805（高）。原图中央有黄色鸟，右下有 Imagen 水印；候选 bbox 不是鸟。
- **§14.122**：A/B 都 U/U，无局部 FP；但没有用高 PROBE 支撑总体 Fake。
- **v3 失败（保留）**：A/B 都把中央黄色鸟当成 hotspot，写“鸟/黄色/光晕/光照不一致”，A 首轮 T，B 看到 PROBE 后 U→T；026 新增 2 个局部 FP，`suspicious_regions` 为空。这是明确的内容错位/视觉编造。
- **v4**：A 首轮/最终 **Not tampered/Fake**；B 首轮/最终 **Uncertain/Fake**；无局部 FP，无 local T。PIM 两组都 true，bbox `[731,114,983,593]`。
- **区域内部**：A 写 natural underwater texture/no specific artifact；B 写“smooth, uniform texture on the bird-like object; natural coral texture around it”。A 正确；B 仍残留“bird-like object”的内容误读，但没有升级为局部 T。
- **区域边界**：A 写 diffuse response blending into background/no visible seam or halo；B 写 plausible edge continuity/no visible cutout/halo/seam。候选区是珊瑚/背景，没有清晰物体边界；A 的描述更符合候选 bbox，B 仍混入鸟。
- **周边环境**：A/B 都说水下光照/颜色/透视一致；A 正确，B 的“鸟”描述与 hotspot 内容不一致。
- **对齐/采纳/反证**：A 明确 hotspot 不与具体物体对齐、是背景；B 写“hotspot aligns with bird-like object and coral reef”，对齐说法部分错误。TruFor 弱/不定位，PROBE 高；反证为无具体 watermark/edge/texture。
- **PROBE/PIM**：高 PROBE 只改变总体（Fake），不改变局部（A Not、B U）；这正是 v4 的局部/整图分离。PIM question A 问“background region ... natural artifact?”，B 问“this region ... local manipulation?”，bbox 为候选珊瑚；PIM 意向正确，但 **026 的局部真值为 Not**，执行 PIM 有再次把背景纹理拉成 T 的风险（§14.120 A 的 PIM 复核曾把 026 original 从 U 改 T 误报）。
- **评价**：v4 修复了 v3 的局部 FP，A 是正确行为（局部 Not + 总体 Fake + PIM 意向），B 的 U 可接受但仍有内容误读。026 说明“高 PROBE + 局部 Not”可以一致，不需要为了总体 Fake 编造局部 T。

### 5.4 `autosplice 67476 edited`（Fake/Tampered）

- **证据/内容**：TruFor 图级 .4056（middle）；候选 bbox `[51,313,566,573]`，响应 .750421，可靠性 .414454（中等）；PROBE .9485（高）。真值 mask bbox 覆盖几乎整图（`[39,74,988,916]`），候选仅面部/上身。
- **§14.122**：A/B 都 U/U；没有 PIM 意向。
- **v2**：A U/U；B T/Fake，IoU .1678；PIM 仍 0/8。
- **v4**：A/B 都 **Uncertain/Fake**；局部真值 T 但同区可靠性中等，U+PIM 比 v2 B 的直接 T 更校准；PIM 两组都 true，bbox `[51,313,566,573]`；无局部 FP。
- **区域内部**：A/B 都写 natural facial texture/structure；实际人脸看起来自然，合理。
- **区域边界**：A 写“no visible cutout, halo, or seam; boundary follows facial outline plausibly”；B 写“no visible cutout, halo, or seam; boundary transition is plausible”。图像中未见明显切边，这一项合理；但是否有隐性痕迹无法凭肉眼确认。
- **周边环境**：A/B 都说舞台/深色背景、光照/透视/尺度一致；合理。
- **对齐/采纳/反证**：hotspot 与面部/上身对齐，覆盖主体；采纳 TruFor 但强调可靠性中等；反证仅“无 watermark/edge/texture”，没有具体非编辑解释。
- **PROBE/PIM**：高 PROBE 支撑总体 Fake，但 v4 明确不改变局部 U；PIM question A 问“strong regional response ... local manipulation or non-edit factor?”，B 问“specific non-edit explanation ...?”；bbox 面部/上身。PIM 是正确动作，但当前只记录、不执行。
- **定位**：局部 U，因此 `suspicious_regions` 为空；若用 PIM bbox 作为定位，与真值 mask bbox 的 IoU 约 **.1678**。真值 mask 覆盖近整图，候选面部只是其中一部分，定位仍弱；PIM 复核应帮助确认/扩展，而不是直接声称高 IoU。
- **评价**：v4 的 U+PIM 是本样本最合适的行为；v2 B 的 T 虽命中真值，但仅凭 .414 可靠性，过判风险更高。总体 Fake 由高 PROBE 支撑，整体正确。

## 6. 横向观察

### 6.1 强证据 11/04 是否形成一致逻辑

**标签/证据层面：是。** 11/04 在 v4 A/B 四个序列中全部为局部 Tampered、总体 Fake，bbox 与真值 IoU .9566/.9785，PIM 都 false（high/high）。§14.122 的 11 U/U 和 04 A T/U 都被修复；强证据采纳不再依赖 PROBE 时机（A/B 一致）。这支持“高响应 + 高同区可靠性 + 具体内容区域 + 无具体非编辑反证 → 局部 Tampered；局部 T→总体 Fake”的规则。

**视觉边界层面：仍不一致/不可靠。** 04 的圆形抠图切边在 v2/v3/v4 都被写成“no visible cutout/seam”；11 的白色硬边/光晕也被 v4 写成“no visible halo/seam”。模型的实际视觉边界报告与图像不符，正确标签主要来自 TruFor/PIM 专家证据，而不是边界分析。因此不能把 11/04 的 boundary 文本当成已解决；它仍是 SFT/视觉接地问题。11 不再把自然塑料/卡通外观当异常，这是进步；04 的漏报是明确的视觉错误。

### 6.2 未编辑图 026 是否新增误报

- §14.122：A/B U/U，无局部 FP；但没有用高 PROBE 支撑总体 Fake。
- v3：A/B 都局部 Tampered（2 个局部 FP），把中央黄色鸟当成左下珊瑚 hotspot，`suspicious_regions` 为空；B 还是 U→T 的 PROBE 驱动修订。这是本轮最严重的“为支持标签而编造视觉异常”。
- v4：A **Not/Fake**、B **Uncertain/Fake**，局部 FP **0**；A 的 hotspot 内容正确（自然水下背景），B 仍写“bird-like object”，但没有升级为局部 T。总体 Fake 只由高 PROBE 支撑，局部保持 Not/U；这是正确的局部/整图分离。
- 结论：v4 修复了 v3 的 026 局部 FP；但 026 是局部未编辑的整图生成图，PIM 复核背景珊瑚是否值得执行仍有风险（§14.120 的 PIM 复核曾把 026 original 从 U 改 T 误报）。**不能因为 v4 的 026 对了就认为 PIM 执行安全。**

### 6.3 弱证据 67476 是否恰当处理

- v4 A/B 都 U/Fake + PIM true；局部真值 T 但同区可靠性 .414（中等），U+PIM 比 v2 B 的直接 T 更校准；没有局部 FP。
- 总体 Fake 来自高 PROBE .9485；局部 U 没有被 PROBE 强行改成 T，符合 v4 的分离规则。
- 定位仍弱：局部 U 无 suspicious bbox；PIM bbox 与真值 mask bbox 的 IoU 约 .1678（真值 mask 覆盖近整图，候选仅面部/上身）。PIM 复核应确认/扩展定位，而不是声称高 IoU。
- PIM 是本样本的正确动作，当前只记录、不执行；正式管线需要决定是否调用 PIM、用哪个 bbox、如何避免把自然脸/背景纹理拉成 T。

### 6.4 冲突与误报汇总

| 指标 | 14.122 | 14.123 v4 |
|---|---:|---:|
| 总体正确 | 1/8 | **8/8** |
| 局部 Tampered | 2/8 | 4/8 |
| 局部 FP | 0/8 | **0/8** |
| local T + 总体非 Fake | 1/8（04 A） | **0/8** |
| PIM 具体意向 | 0/8 | **4/8**（026 A/B、67476 A/B） |

v4 的总体 8/8 和 0 局部 FP 是在 4 张**全为 Fake**、prompt 经过多轮迭代的条件下得到的，不能当作泛化指标；尤其没有 Real 图，不能检验总体 Real 误报。

### 6.5 PROBE 时机与局部修订

- 11/04：A/B 首轮和最终局部都不变，总体都 Fake；强证据对 PROBE 时机不敏感。
- 026：v4 A 首轮 Not/最终 Not，B 首轮 U/最终 U；两组都没有 local revision；A/B 局部差一个档，但都无 FP；总体都 Fake。
- 67476：A/B 首轮/最终都 U；无 revision；总体都 Fake。
- v4 没有出现“看到高 PROBE 后把局部 U 改成 T”的 v3 行为；`local_revision_reason` 全部 null，因为局部标签没有变化。A 组第二轮不重复 PROBE、B 组第二轮首次给 PROBE，PROBE 每组恰好一次。

### 6.6 PIM 复核意向（实际 JSON）

- **11 A/B**：`needed=false, bbox=null, question=null`；reason “Image-level TruFor band is high and same-region reliability band is high.” 合理。
- **04 A/B**：`needed=false, bbox=null, question=null`；reason “Image-level TruFor band is high and same-region reliability is high.” 合理（PIM 已对齐，且可靠性高）。
- **026 A**：`needed=true, bbox=[731,114,983,593]`；question “Does the moderate anomaly response in this background region indicate local manipulation or is it a natural artifact?”；reason “image-level lower + reliability medium”.
- **026 B**：`needed=true, bbox=[731,114,983,593]`；question “Does the TruFor anomaly response in this region indicate local manipulation, given the medium reliability?”；reason “lower + medium”.
- **67476 A**：`needed=true, bbox=[51,313,566,573]`；question “Is the strong regional response in the facial area due to local manipulation or a non-edit factor?”；reason “middle + medium”.
- **67476 B**：`needed=true, bbox=[51,313,566,573]`；question “Is there a specific non-edit explanation for the strong anomaly response in the facial region?”；reason “middle + medium”.
- 所有 true 项都有 bbox/question/reason；所有 false 项 bbox/question 都为 null 且有 reason。PIM 只记录，未调用。

### 6.7 视觉编造/内容错位

- **v3 026**：明确编造：把左下珊瑚 hotspot 说成中央黄色鸟，写鸟/光晕/光照不一致，A/B 都局部 T，造成 2 个 FP；B 的局部修订理由还把高 PROBE 当作改 T 的依据。这是“为了支持标签而编造视觉异常”的实证。
- **v4**：没有再出现由编造内容推动局部 T 的案例；11/04 的标签来自专家证据，11 不再把自然材质当异常。但 04/11 仍把真实可见的切边/光晕说成不存在，026 B 仍把 hotspot 说成 bird-like；这些是视觉漏报/内容误读，不是编造工具证据或具体编辑步骤。
- 所有 v4 的 evidence ID（TruFor/PROBE/PIM）都能在输入 token/manifest 中找到；没有发现编造工具 ID；编辑过程只到 “splice/insertion/replacement” 假设层，没有编造具体工具/步骤。

### 6.8 输出预算/解析

- v1 1024：67476 B 在 report 中途截断（4,677 chars）；`json.loads` 报 `Unterminated string`，`parse_json` 只抓到一个嵌套的 suspicious_region 片段（bbox/reason/evidence），没有 `local_manipulation`/`verdict`，因此最终标签为 None。这是**输出预算/完整性问题**，不是模型标签。
- v2/v3/v4 1536：全部完整，raw JSON 约 1.4–1.9k chars；v4 的简短字段和 PIM 协议没有截断。v1 的截断主要来自冗长 report，v4 的 concise 要求已大幅缩短；正式 1024 预算仍需单独验证。
- v1 的 PIM 字段缺失/全 false，说明只加 schema 不够；v3 的 hard band 规则才让 PIM 4/8，v4 保持。

## 7. 是否迁移正式深判管线

**不建议本轮迁移或锁定基线。** 理由：

1. 只有 4 张，且总体真值全为 Fake；没有 Real 图，不能检验总体 Real 误报，也不能证明提示改动不会把真实图拉成 Fake。
2. prompt 是按这 4 张的失败模式迭代的（v1→v4），存在明显过拟合风险；4 图上的标签改善不等于 16/60 泛化。
3. v3 证明“硬 PIM 规则”能产出 4/8 具体意向，但同一组提示会把 026 的珊瑚 hotspot 误读成全图黄色鸟并新增 2 个局部 FP；v4 用 hotspot/bbox guard 修正，但仍是 prompt-level 修补，没有控制器级校验。
4. 04 的明显圆弧切边在 v2/v3 都被写成“no visible seams”；v4 仍写“no visible cutout/seam”，11 也仍写“no visible cutout/halo/seam”。边界视觉接地没有修好，说明这是模型能力/SFT 问题，不是再加一句提示能解决。
5. 1024 预算下 v1 已截断 67476 B；v2–v4 用 1536 才完整。正式管线是 1024，迁移前必须验证简洁字段是否够用，或提高预算。
6. PIM 只记录意向，正式管线还要决定是否执行、在哪个 bbox、如何避免 026 这类背景纹理复核引入 FP；这些 controller/策略未实现。
7. 正式 4 图、16 图代表集、60 图扩展和成对 SFT 都未做；本轮不合并 main。

下一步建议：先把 v4 的 **局部/整图分离 + hotspot bbox guard + PIM hard band** 作为候选提示，在正式控制器上做 4 图验证（含 PIM 意向校验和 local T→Fake 门），再决定是否扩 16/60；同时从独立训练源准备成对 SFT。不要直接把 v4 提示合并进正式管线。

## 8. 成对 SFT 应监督什么

在独立训练源上构造 A/B 成对轨迹（不要用这 4 张评测图），监督以下能力：

1. **强同区证据采纳**：高响应 + 高同区可靠性 + 具体内容区域 + 无具体非编辑反证 → 局部 Tampered；不要要求肉眼可见编辑；自然材质/真实物体/画面和谐不能单独排除整物体拼接。
2. **空间接地**：区域内部/边界/周边三层分析；有可见切边、光晕、接缝、阴影/遮挡不连续时必须写出位置和形状；没有才写“无明显接缝”；不要把光滑塑料、卡通外观、均匀漆面当异常。
3. **整图 vs 局部**：高 band PROBE + 局部 Not/Uncertain → 总体 Fake；局部 Not 不等于总体 Real；要能说明“整图生成、局部未编辑”。
4. **弱/中可靠性 PIM 意向**：全局 lower/middle 或同区可靠性 medium/low → `pim_review.needed=true`，给候选 bbox 和具体问题；高/高才可 false；PIM 是复核意向，不是调用。
5. **A/B 顺序对**：同一证据、PROBE 早/晚两条轨迹，监督总体一致、局部改动必须有具体 reason；强证据应顺序不变，弱证据允许 U+PIM 而不是硬判。
6. **输出协议**：完整 JSON、字段齐全、简短；局部标签变化必须 non-null reason；不编造工具证据 ID/具体编辑步骤。
7. **负例**：04/11 式“明显切边/光晕说无接缝”；v3 026 式“把全图显著鸟替换成 background hotspot 并据此局部 T”；026 B 式“hotspot 内容误读”；67476 v2 B 式“中等可靠性直接局部 T 而不是 U+PIM”；v1 67476 B 式长报告截断；§14.122 11 式强证据 U/U。

## 9. 产物

- 运行目录：`sft_data/evidence_review60_20261210/rep14_123_evidence_replay_20261212/`
  - `inputs/manifest.json`：4 张 token、候选 bbox、crop 路径、真值/掩码路径（真值不进 prompt）；
  - `inputs/<sample>/original.png` + `inputs/original_sources.json`：模型看到的原图归档及 SHA256；
  - `inputs/<sample>/context_crop.png`、`context_anomaly_map.png`、`context_confidence_map.png`：25% margin 的同区输入；
  - `runs/v1_1024/`、`runs/v2_1536/`、`runs/v3_1536/`、`runs/v4_1536/`：各轮 results.json + run.log；
  - `analysis/report.md`（本文件）、`summary.json`、`tables.md`、`prompts/`、`raw_outputs/`、`cases/`；
  - `run_config.json`：模型、解码、max tokens、prompt 哈希、manifest 哈希、迭代说明。
- 脚本：`scripts/prepare_replay_14123.py`、`scripts/run_replay_14122.py`（§14.123 版）、`scripts/analyze_replay_14123.py`。
- 代码 commit：`03fabf33`；结果数据与文档 commit 见后续提交。
- 约束遵守：仅 4 图离线回放；未改正式 Agent 管线、未扩 60/200、未开展 SFT、未合并 main。PIM 只记录意向，未调用。

## 附录：v1–v3 诊断

- **v1 1024**：11/04 A/B T/Fake；026 A Not/Real（**语义错误**）、B Not/U；67476 A U/U、B T/None（截断/嵌套片段）；PIM 0/8。v1 的 026 A 是“局部 Not 却总体 Real”的字段语义失败。
- **v2 1536**：11/04 A/B T/Fake；026 A U/U、B Not/Fake；67476 A U/U、B T/Fake（IoU .1678）；PIM 0/8；04 仍写“no visible seams”；11 仍把光滑塑料当异常。v2 的 PIM 理由出现“strong but reliability medium; no unresolved question remains”，与规则直接矛盾，说明仅加字段/提示不足以稳定协议。
- **v3 1536**：11/04 A/B T/Fake（但 11 B/04 A bbox 为空）；026 A/B 都局部 T（**2 个局部 FP**，把珊瑚 hotspot 误读为黄色鸟/光晕），B 还是 U→T 的 PROBE 驱动修订；67476 A U/U、B U/Fake；PIM 4/8。v3 证明 hard band 规则能产出 PIM，但会与边界/高 PROBE 提示耦合出 026 的内容错位；v4 才加入局部/整图分离、hotspot bbox guard 和局部 T bbox 要求。
