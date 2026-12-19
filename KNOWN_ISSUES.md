# 当前问题与新专家组建设清单

## 2026-12-03 Agent 当前问题清单

每项验收后更新本表，保留编号，并记录验证范围。B7 实验和错例见 [plan.md §14.55](plan.md)。下方早期清单保留作历史记录。

| 编号 | 问题 | 当前状态与验收 |
| --- | --- | --- |
| 1 | 模型凭肉眼看不出编辑或给出自然解释，就排除专家异常 | **局部证据判读有改善。** §14.63 unseen24（`e57af01`）：编辑图局部 Tampered 5/12→7/12，平均定位 IoU 0.280→0.377。保留错例 EB `eb_gen_065` edited：模型用“书签字母 M 与书籍材质/阴影一致”解释 TruFor c1 高响应（可靠性 0.4426），把 main 的 Uncertain 降为 Not tampered。仍需逐区域核对原图、专家响应和可靠性，自然解释必须具体覆盖同区响应。§14.64 快判：modified 通过 PIM→TruFor 挽回 COL `canong3_canonxt_sub_09`（main probe-only Real），但 AS 55810/67038/55526 与 COL `kodakdcs330_sub_01` 仍 probe-only Real；提示只在模型实际调用局部专家后生效，EB065 错例保留。§14.65：Midjourney 165 在 PROBE 单调用后直接 Fake（37.55 s；此前 probe→trufor Uncertain 48.56 s），COL `canonxt_sub_12` 保留 PIM 单调用 Fake（45.89 s）；充分证据先结案生效。§14.66 12 图复跑：编辑 Fake 2/6→1/6；AS 55526 Real→Uncertain；COL sub_09 Fake→Uncertain（未补 TruFor）；AS 52926 authentic 新增误报。§14.67 结案门：12 图编辑 Fake 1/6（与 main 持平），总体 7/12；Midjourney/52926 均为单调用正确；COL sub_09 未补 TruFor；COL sub_12 PIM-only Fake 但连续 3 次缺 closing 块。§14.68 低 PROBE 检查在 8/12 触发；触发后无一张补测成功，4 张编辑漏检仍 Real、COL sub_09 变 Uncertain，总体 6/12。§14.69 调用/兜底修复后：8 张触发样本实际执行 TruFor，0 张编辑挽回；4 张编辑仍 Real、COL sub_09 变 Uncertain；总体仍 6/12。§14.70 门控/账本/结案修复后：编辑 Fake 2/6；COL sub_09 补测后判对，另外 3 张补测后 Uncertain、AS 55526 仍 Real；总体 6/12。§14.71 动作语义协议删除 closing 门控后：格式失败轮 23→0、总耗时 880.5→208.4 s；但 5 张编辑图 PROBE 单调用 Real 被低 PROBE 规则改为 Uncertain，编辑 Fake 2/6→1/6、总体 6/12→4/12，局部调用 9→1。§14.72 固定 Real 复核：7/12 触发；4 张编辑坚持 Real（AS 55810/67038/55526、COL kodak_sub_01），3 张调用 TruFor（COL sub_09 补测后 Fake，AS 39406/52926 判 Real）；5 张低 PROBE 编辑中实际补测 1/5、补测后判对 1/5、仍 Real 4/5；总体 4/12→7/12、编辑 Fake 1/6→2/6、弃权 8→1，真图误报仍 0/3。§14.73 提示对齐：删除“输出 Real 前必须先局部测量”的绝对要求，改为低 PROBE 只支持真实拍摄倾向、局部编辑可能肉眼难辨；sub_09 自主 `pim→trufor→Fake`，sub_12 `pim→Fake`，Midjourney `probe→Fake`，三例均判对、0 格式失败。§14.74 四张漏检复跑：四张均在复核后实际补调 TruFor（分数 0.9866–0.9999，高响应覆盖编辑掩码 58.2%–99.5%，可靠性 0.704–0.980），但模型仍以“画面自然、无明显内容变化、无法确认具体编辑内容”为由全部判 Real；实际调局部专家 4/4、判对 Fake 0/4、仍 Real 4/4、弃权 0/4。§14.75 候选提示：4 张编辑中挽回 2 张（67038 可靠性 0.800、kodak_sub_01 0.980），55810（0.704）、55526（0.718）仍 Real；编辑 Fake 2/4、真图 39406/52926 无新增误报。§14.76 10 对 A/B：A→B 编辑 Fake 6/10→9/10、总体 14/20→17/20、真图误报 2/10→2/10；挽回 P01 41242、P07 53560、P09 63103，P10 67916 因候选近全图仍 Real；B 对强证据的采纳理由明确引用候选区域与同区可靠性。§14.77 main vs B：main 编辑 Fake 6/10、总体 13/20、真图误报 1/10；B 编辑 9/10、总体 17/20、真图误报 2/10；B 挽回 P01/P04/P09，但新增 P08 61270 authentic 误报。本次合并按取舍接受；保留待解决问题：PROBE 高分单次结案误报真图（61270 未调局部专家），固定 Real 复核的 13 次额外调用中 9 次用在真图。§14.80 深判候选提示：编辑局部 Tampered 7/10→9/10（P03 43821、P08 61270 挽回），定位 IoU 0.487→0.689；P09 63103 仍以“无可见编辑、无具体反证”判 Not tampered；P02 42911 authentic 局部 Not→Uncertain（可靠性 0.393），真图局部 Tampered 误报仍 0/10。§14.81 合并提示 5 图：P03 43821 edited、P08 61270 edited 局部 Tampered 保住，P09 63103 edited 仍以“自然纹理或光照”解释高响应（0.921/可靠性 0.942）并判 Not tampered；P03/P09 authentic 无局部 Tampered 误报；合并提示未改变该判读。§14.82 20 图：合并版编辑局部 Tampered 9/10→8/10、IoU 0.689→0.637；唯一回退 P02 42911 edited（B 调 PIM 判 Tampered，v3 合并提示追加 c2 后未补 PIM，判 Uncertain）；P09 63103 仍漏检；真图局部 Tampered 误报仍 0/10。§14.83 合入 main：接受合并版 8/10、IoU 0.637（去重前 9/10、0.689）的取舍；保留两条错例：42911 编辑图去重后模型在 PIM 仍可用时选择局部 Uncertain、总体 Fake；63103 编辑图 TruFor 同区强响应且可靠性高（0.921/0.942），模型仍以自然纹理或光照解释，判局部 Not tampered、总体 Real。真图局部 Tampered 误报仍 0/10，总体判对 17/20。§14.84 五数据集 60 图：深判编辑局部 Tampered 9/18；AutoSplice 0/6（44747/67476/63067/55762 为 Uncertain，41587/51724 为 Not tampered），TruFor 高响应仍被“自然纹理/背景/无可见变化”解释；Columbia 5/6、IoU 0.816，EditBench 4/6、IoU 0.285。深判局部误报 9/42（3 张生成图、2 张 EditBench 生成底图、4 张 authentic 真图）。§14.85 固定三专家：AutoSplice 编辑图局部 0/6→3/6、IoU 0.253；44747/41587 同区强证据被采纳，55762 标签 Tampered 但热区 IoU 0.041（定位错），67476/63067 的 PIM 覆盖编辑区（IoU 0.845/0.963）却被模型排除，51724 热区未覆盖编辑区。固定深判局部 13/18，但局部误报 9/42→15/42。§14.87 复核 44747/55762/63067：44747 TruFor c1 0.903/可靠性 0.814，模型仍以红熊猫自然纹理/压缩边界判局部 Uncertain；55762 TruFor 0.854/0.546，模型以材质/纹理差异判 Uncertain；63067 PIM c4 0.941/无可靠性/覆盖 45%，TruFor c1 0.605/0.551，模型判 Uncertain。证据判读留后续任务。 |
| 2 | 多专家先后返回时，候选区域 ID 变动，导致同一 ID 引用错位 | **稳定候选 ID 已通过回归。** 同一区域在候选重排后沿用原 ID；后续专家返回按 bbox IoU>=0.20 一对一匹配，同一区域保留原 ID 并补充证据，新区域分配新 ID；全图候选与局部候选分开匹配。`scripts/regress_b7_followups.py` 的 Columbia `canong3_canonxt_sub_05` PIM → TruFor fixture（PIM bbox `[711,277,917,964]` 保持 c1，tiny 保持 c2，full-frame 新 c3）和局部框覆盖全图 36% 的回归通过；`tests/test_candidate_followups.py`、`tests/test_candidate_regions.py` 覆盖两类分配。 |
| 3 | 全图范围响应被当作具体局部候选 | 待处理。记录图像级响应与可定位区域的区别，用全图热区和真实大面积编辑分别验证。 |
| 4 | 图像级分数掩盖有效局部响应，响应强度和可靠性易被混用 | 待处理。分别传递全图分数、区域响应与区域可靠性，用低全图分但区域命中的错例验收。 |
| 5 | 深判已知总体 Fake 后，仍可影响局部结论的疑点提前停止调查 | 待处理。按所请求的分项评价是否需要补测，用总体已定、局部仍可求证的样本检查调用与结案理由。 |
| 6 | 结案检查分散，可能连续退回。排除高响应候选时缺少对应检查 | **复核时序和同区引用核对已接入。** §14.62/§14.63：39406 原图的“TruFor c1 + PIM 别处热区”双专家误引得到纠正（c1 只有 TruFor `E-941550c35a`，PIM 候选 c3 无实际交集），单专家 Tampered 误报仍在。24 图中 AS `72228_0` 收到纠正后仍写成双专家同区支持，`same_region_check=failed`；AS `60527_0` 实际交集 3400 px/IoU 0.844，但因纠正后未引用 PIM 证据 ID 被标 failed。纠正失败、重复规则和游离检查留待统一精修。§14.65 快判状态提示按请求模式分支：保留工具状态清单，只在剩余测量可能改变总体结论时提醒补测；去掉“局部工具尚未尝试且预算允许就先补测”的无条件措辞。深判提示沿用原实现。§14.66：条件化状态提示使 Midjourney 不再补测，但 COL sub_09 也未再补 TruFor，PIM-only 变 Uncertain，说明减少补测同时丢失可挽回样本。§14.67：快判证据返回后由控制器校验 `<closing>是/否</closing>`+`<closing_reason>` 再选动作；11/12 首轮通过，sub_12 连续 3 次 violation，最终 Fake 由纠正/强制路径采纳。§14.68：低 PROBE 单调用 Real 证据检查接入结案门，8/12 触发；模型尝试 TruFor 但缺 closing，调用被拒，实际没有补测。§14.69：缺 closing 的合法局部调用改为实际执行并记“否（由调用动作确认）”；兜底低 PROBE Real 被阻止。但局部返回后模型仍不写 closing，继续被格式拒绝。§14.70：每次专家返回后的合法单调用均可执行；账本按明确工具名/ID 归属；账本纠正只接受 verdict；低 PROBE Real 在正常/纠正/兜底统一拦截。COL sub_12 账本通过但实际 3 次调用。§14.71：删除 `<closing>` 门控/重试/缺失补救与 `fast_closing_checks`；每轮恰好一个动作，多动作或无合法动作（含埋在 prose 内的调用、无解析 verdict）统一走格式纠正；`Parser.protocol_action` 直接决定继续调用/结案/弃权。12 图协议违规 0、格式失败轮 0；sub_12 PIM 单次 Fake，无格式纠错。§14.72：把 fast_real_guard 与低 PROBE Real 限制合成固定流程（每会话最多一次），与 FIRST LOOK/LAST CHECK 无关；复核轮合法调用实际执行，坚持 Real 采纳，无合法动作采纳复核前 Real；删除正常/纠错/预算兜底自动改 Uncertain。12 图复核 7/12（4 坚持 Real、3 调 TruFor），协议违规/格式失败轮 0；sub_12 PIM 单次 Fake、Midjourney PROBE 单次 Fake 不变。§14.73：统一系统提示与复核提示的措辞；复核轮 `_fast_review_action_legal` 按能力注册表只接受 `local_manipulation`、已注册、未测量、未失败调用，误调全局专家按无合法动作采纳原 Real；普通轮不受限。三例均未触发 Real 复核，协议违规/格式失败轮 0；定向回归覆盖全局调用拒绝与合法局部调用执行。§14.74：四张漏检图全部触发固定 Real 复核（review_action=call），实际执行 TruFor；协议违规/格式失败轮 0，但最终全部 Real，说明复核与执行链路正常，瓶颈在证据判读。§14.75：在快判局部证据投递处加入引用实际候选的提示，不新增结案门控；6 图复核 6/6 触发，协议违规/格式失败轮 0；67038/kodak 在 TruFor 返回后直接 Fake，55810/55526 仍 Real，39406 额外调 PIM 后 Real。§14.76 A/B：B 候选提示使 P01/P07/P09 在 TruFor 返回后直接 Fake，P10 仍 Real；协议违规/格式失败轮均 0；B 的 P03/P09 authentic 因可靠性中等额外调 PIM，仍 Real。§14.80：深判局部证据提示只在返回后加候选说明，不改 LAST CHECK/引用校验/candidate_exclusion；P03/P08 局部 Tampered 挽回，P09 仍漏检，P02 authentic 局部 Not→Uncertain；真图局部 Tampered 误报仍 0/10。§14.81：深判不再单独发「复核后候选核对提示」，把复核后新增/更新候选并入「深判局部证据提示」；与主候选同 ID/bbox 的复核候选只写“主要候选同上”不重复；5 图均为每次局部返回 1 条提示、0 条单独核对提示，候选/复核轨迹仍保留；P03/P08 局部检出与 §14.80 B 一致，P09 仍漏检。§14.82 20 图：25 次局部返回中 22 次 1 条提示、0 次多条、0 条单独复核提示；P04/P05/P07 authentic 三次 TruFor 无局部候选（分数 0.154/0.123/0.079）故无提示；P02 42911 edited 因合并提示追加 c2 后未补 PIM 丢 Tampered，说明一条提示仍需保留强证据规则。§14.83 合入 main：接受合并版；42911 编辑图保留为候选复核错例（PIM 仍可用但未补测，局部 Uncertain、总体 Fake），后续修提示时优先验证该路径。§14.85/§14.86 MNW Real `0808` 深判解析缺陷：模型在 `<planning>` 文本中引用字面量 `<verdict>`，随后又给出完整的外层 Real `<verdict>`；客户端放行后，控制器从第一个标签错误匹配，正常轮和强制结案轮都未采纳 Real，最终落成 Uncertain/None。下一轮统一顶层动作解析，用原始轨迹做回归，沿用现有预算；本轮只记录，解析器留到下一轮修改。§14.87 已修复：`utils/parser.py` 的 `strip_prose` 统一移除成对及未闭合的 `<planning>`/`<reasoning>`，`parse_verdict`、`has_verdict`、`has_call` 只检查顶层文本；客户端格式校验、控制器动作识别和正常/强制结案共用同一口径。0808 第 5/6/7 轮原始输出均解析出外层 Real，正常结案和预算强制结案都采纳 Real；另覆盖 planning 引用标签、两个真实动作、未闭合 reasoning。定向 61 passed；全量 1817 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败。§14.88 边界补齐：`_scan_top_level` 把 planning/reasoning 与 verdict JSON 视为不透明区域，裁决 JSON 内的 `<reasoning>`/`<call_*>` 原样保留、不参与动作；同轮两个顶层 `<verdict>` 报 `multiple_verdicts`，客户端、正常结案、纠错和强制结案都不采纳第一条。0808 第 5/6/7 轮正常/强制结案仍采纳 Real；定向 65 passed；全量 1821 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败。§14.89 补齐：`_scan_top_level` 的 `</verdict>` 识别跟踪 JSON 字符串和转义引号，`report` 含字面量 `</verdict>`/转义引号仍保留原样；`parse_verdict` 只接受无顶层 call、无多裁决、无未闭合的单一裁决，客户端、正常结案、纠错和强制结案共用该校验。调用加裁决/多裁决/未闭合不再采纳其中 Real；0808 第 5/6/7 轮仍读外层 Real。定向 69 passed；全量 1825 passed, 4 skipped，1 项既有 `variants_g7_b1` 归档数据缺失失败。§14.90 已合入 main：最终解析修复 `8e8f179` 保留 JSON 内 `</verdict>`/转义引号，统一顶层动作校验；0808 第 5/6/7 轮正常/强制结案 Real；定向 69 passed、全量 1826 passed, 4 skipped。 |
| 7 | 初看漏掉可见局部疑点，工具首调与预期不一致 | **快判首调仍是主要瓶颈。** §14.64：6 张编辑强证据漏检图中，modified 有 4 张（AS 55810/67038/55526、COL `kodakdcs330_sub_01`）仍以 PROBE 首调并直接判 Real，全程未调用 TruFor/PIM；提示中“输出 Real 前必须有局部测量”未被模型执行，记为首调/补测问题。仅 COL `canong3_canonxt_sub_09` 改为 PIM 首调并挽回。§14.66 12 图：首调分布仍 probe10/pim2；AS 55810/67038、COL kodak_sub_01 仍 probe-only Real，AS 55526 变 probe-only Uncertain；四张编辑漏检均未挽回。§14.67：首调 probe11/pim1；COL sub_09 首调 probe，未补调 TruFor；AS 55810/67038/55526、COL kodak_sub_01 仍 probe-only Real。§14.68：触发后首调/补测仍未改变；5 张编辑图 0 张补测后判对。§14.69：8 张实际补调 TruFor，仍 0 张挽回；4 张编辑保持 Real，COL sub_09 变 Uncertain。§14.70：5 张 PROBE-only 编辑漏检中 sub_09 补测后判对，AS 55810/67038、COL kodak_sub_01 变 Uncertain，AS 55526 仍 Real；补测后判对 1/5。§14.71：首调仍 probe 11/pim 1；AS 55810/67038/55526、COL sub_09/kodak_sub_01 仍 PROBE 单调用，且模型直接给 Real 后被改为 Uncertain；12 图除 sub_12 外无第二次专家调用，补测未发生。§14.72：首调仍 probe 11/pim 1；固定复核后 3/12 实际补测（sub_09→TruFor 判 Fake；39406/52926→TruFor 后判 Real），其余 4 张低 PROBE 编辑（55810/67038/55526/kodak_sub_01）复核后仍坚持 Real；5 张目标编辑中仅 sub_09 补测并挽回。§14.73：sub_09 首调改为 PIM（未调 probe），PIM 无可靠性图后自主补调 TruFor 并判 Fake；sub_12 仍 PIM 首调单次 Fake，Midjourney 仍 PROBE 首调单次 Fake；仅三例，不能据此判断首调瓶颈整体改善。§14.74：四张漏检图首调仍全部 probe；固定复核后全部实际补调 TruFor，说明“补测谁/是否补测”已走通，首调仍是 probe，但不再是这四张的唯一瓶颈；最终全部 Real，问题转到证据判读。§14.75：候选提示后 4 张编辑仍首调 probe，复核后均调 TruFor；39406 额外调 PIM，其余 5 张两次调用内结案；编辑 Fake 2/4，真图无误报。§14.76：明显组与隐蔽组首调局部均为 0/5（A/B 合计 0/20），模型即使面对明显编辑仍先调 PROBE；候选提示只影响局部证据返回后的判读，明显组实际局部 2/5、隐蔽组 3/5。§14.77 main vs B：main 首调局部 0/20、实际局部 1/20；B 首调局部 0/20、实际局部 12/20；B 的补测主要来自复核与候选提示，不是首调改变。 |
| 8 | PIM 的净增益及适用场景未确认 | **PIM 有补测价值，调用与误报仍有优化空间。** §14.63 unseen24：PIM 调用 4/24→12/24；编辑局部 +2，但新增未编辑误报 +1。保留错例 EB `eb_gen_118` original：branch 多调 PIM 后把 PIM-only c4 `[464,386,741,660]` 判高置信度 Tampered（c4 无可靠性、无 TruFor 同区来源）。单专家证据充分时仍可独立结案。§14.64 快判：PIM 调用 0→2；COL `canong3_canonxt_sub_09` 经 PIM→TruFor 判 Fake 挽回，COL `canonxt_sub_12` 用 PIM-only 判 Fake（一次调用判对）；未编辑高响应三张未调 PIM，无误报。PIM 的补测价值在可见线索样本上成立，隐藏编辑仍受首调限制。§14.66：COL sub_12 PIM-only Fake 保留；COL sub_09 由 PIM→TruFor Fake 变为 PIM-only Uncertain（补测取消），PIM 单专家在无可靠性时可能低估。§14.71：sub_12 仍 PIM 单调用 Fake（18.55 s），其余 11 张未调 PIM；PIM 单专家在可见线索上的价值保留，但本批局部调用 9→1。§14.72：sub_12 仍 PIM 单调用 Fake（20.62 s），其余 11 张未调 PIM；局部调用 1→4（3 张 TruFor + sub_12 PIM），PIM 单专家价值保留。§14.73：sub_09 首调 PIM、再补 TruFor 后判 Fake；sub_12 PIM 单调用 Fake；PIM 的局部定位价值在 sub_09 上继续成立，复核轮只允许局部能力的限制已加入。§14.74：四张漏检图复核后均选 TruFor、未调 PIM；TruFor 高响应与编辑掩码高度重合但最终仍 Real，PIM 未被用于这四张。§14.75：39406 真图在 TruFor 后补调 PIM，PIM 与 TruFor 同区中等响应；该图最终 Real、未误报；其余三张编辑和 52926 未调 PIM。§14.76：B 组 P03 43821、P09 63103 两张 authentic 在 TruFor 可靠性中等（0.460、0.436）后额外调 PIM，仍 Real、未误报；A 组未调 PIM。§14.80 深判：P04/P05/P10 编辑图多调 PIM、P07 编辑图少调 PIM，P03 authentic 多调 PIM；总体标签不变；PIM 仍主要作为同区第二证据，未独立改判。§14.84：AutoSplice 67476 edited 已执行 trufor+pim，最终仍写“局部未测量/Uncertain”，PIM 未改变判读；AutoSplice 6 张 edited 局部全部未判 Tampered。§14.85：PIM 没有独立挽回任何 AutoSplice edited；44747/41587 的 TruFor 已命中、PIM 仅佐证；67476/63067 的 PIM 强响应因无图级分数/可靠性被模型排除；51724 PIM 也未覆盖编辑区。 |
| 9 | PROBE 跨数据集误报，并可能被错误用于解释局部标签 | **PROBE 跨域误报和整图证据判读仍待处理。** §14.63 unseen24：整图判对 14/24→18/24；branch 修正 AS `60810`、COL `g3_canonxt_sub_10/11` 等，但 EB `eb_gen_090` 仍把 AI-generated 判 Real，AS `48789` authentic 仍有 PROBE AI 误报。整图来源与局部编辑继续分开记录，不以局部标签改写 whole。§14.64 快判：生成图 PROBE 单次判对 3/3→2/3；GenImage Midjourney 由 main 的 probe-only Fake 变为 modified 的 probe→trufor Uncertain（丢失检出），说明额外局部测量可能引入弃权；其余两张仍 probe-only Fake。§14.65：Midjourney 165 恢复 probe-only Fake；整图 AI 生成证据可直接支持总体 Fake，局部未测不影响。§14.66：Midjourney 165 恢复 probe-only Fake；三张生成图均 probe 单调用 Fake；AS 52926 authentic 因 probe→trufor→pim 新增 1 张误报（95.42 s）。§14.67：Midjourney 恢复 probe 单调用 Fake；AS 52926 为 probe 单调用 Real，不再误报；三张生成图均 probe 单调用 Fake。§14.68：Midjourney 仍 probe Fake；AS 52926 仍 Real 未误报；未编辑 47131 变 Uncertain。§14.69：3 张未编辑真图均 probe→trufor 后 Real，无新增误报/弃权；COL sub_12 最终 Uncertain。§14.70：Midjourney 仍 probe Fake；未编辑 39406 Real，47131/52926 变 Uncertain，无新增误报。§14.71：Midjourney/ADM/SD15 均 probe 单调用 Fake；39406/52926 的 Real 被低 PROBE 规则改为 Uncertain，47131 模型自判 Uncertain；未编辑误报 0/3。§14.72：Midjourney/ADM/SD15 仍 probe 单调用 Fake；39406/52926 复核后补 TruFor 再判 Real（正确），47131 未触发复核、PROBE 单调用 Uncertain；未编辑误报 0/3。§14.73：Midjourney 165 仍 PROBE 单调用 Fake（36.77 s，2 轮），未触发 Real 复核。§14.75：未编辑真图 39406/52926 均 probe→trufor 后 Real，无新增误报；52926 以底部窗框/地面结构具体解释候选，未误报。§14.76 A/B：真图误报均为 2/10，且都是 PROBE 单调用——P02 42911 authentic（0.9936）、P08 61270 authentic（0.9921）；候选提示未参与，B 未新增误报。§14.77 main vs B：main 真图误报 1/10（P02 42911），B 2/10（P02 42911 + 新增 P08 61270 authentic，main 为 Uncertain、B 为 Fake）；两张均为 PROBE 单调用，未调局部专家。**本次合并按取舍接受，保留为待解决问题：PROBE 高分单次结案会误报真图，61270 原图从 main 的 Uncertain 变为 B 的 Fake，未调用局部专家。** §14.80 深判：整图判对 A/B 均 13/20，无变化；P02 42911 authentic 整图 AI-generated、P08 61270 authentic 整图 AI-generated，仍是 PROBE 跨域误读；局部提示没有改写整图来源。§14.84：深判整图来源 45/60；AutoSplice 仅 4/12，edited 多写成 AI-generated（真值为 Real）；深判真图误报 5/24（GenImage 2、MNW 1、AutoSplice 1、Columbia 1），均为整图/局部误读。 |
| 10 | 小样本 SFT 能拟合训练动作，泛化收益不稳定 | 待处理。等行为与证据协议稳定后补配对的停／补测轨迹，按源图隔离比较 Base 与 LoRA。 |
| 11 | 自主调用相对固定调用的效果与成本优势尚未稳定验证 | 待处理。对同一模型、工具池、数据和缓存条件下的自主、单专家与固定调用做配对比较，同时报告准确率、定位、弃权、调用和耗时。§14.64 快判：平均专家调用 1.08→1.17，平均耗时 20.46→23.78 s，总耗时 245.6→285.4 s；一次调用判对 6/12 不变，总体正确 7/12 不变；快判提示无净收益。§14.65：Midjourney 由 2 次调用/48.56 s 变为 1 次/37.55 s；COL `canonxt_sub_12` PIM 单调用 Fake 45.89 s（前次 24.9 s，单次运行波动）。§14.66：12 图平均调用 1.17 不变，平均耗时 23.78→28.93 s，总耗时 285.4→347.2 s；总体正确 7/12→6/12，一次调用判对 6/12 不变。§14.67 结案门：一次调用判对 7/12，平均调用 1.0，平均耗时 27.19 s，总耗时 326.3 s；总体正确 7/12。§14.68：平均调用 1.0 不变，平均耗时 27.19→50.12 s，总耗时 326.3→601.4 s；一次调用判对 6/12，总体 6/12。§14.69：平均调用 1.75，平均耗时 80.0 s，总耗时 960.0 s；一次调用判对 3/12，总体 6/12。§14.70：平均调用 2.25，平均耗时 73.37 s，总耗时 880.5 s；编辑 Fake 2/6、弃权 5/12、格式 violation 15 次。§14.71：平均调用 1.00、平均模型轮 2.00、平均耗时 17.37 s、总耗时 208.4 s；编辑 Fake 1/6、弃权 8/12、格式失败轮 0。§14.72：平均调用 1.25、平均耗时 25.27 s、总耗时 303.2 s；总体 7/12、编辑 Fake 2/6、弃权 1/12、真图误报 0/3；复核 7/12（4 坚持 Real、3 补测），格式失败轮 0。§14.75 六图：平均调用 2.17、平均耗时 36.89 s、总耗时 221.31 s；编辑 Fake 2/4、真图误报 0/2、弃权 0/6；复核 6/6 触发，格式失败轮 0。§14.76 20 图 A/B：A 调用 32/1.60、平均 33.36 s、总 667.3 s；B 调用 34/1.70、平均 29.26 s、总 585.2 s；B 编辑 Fake 9/10、总体 17/20、真图误报 2/10、弃权 0。§14.77 main vs B：main 调用 21/1.05、平均 17.48 s、总 349.6 s；B 调用 34/1.70、平均 29.26 s、总 585.2 s；调用 +13（+62%）、平均耗时 +67%。**本次合并按取舍接受，保留为待解决问题：固定 Real 复核提高了局部检出，也增加了真图补测；比 main 多出的 13 次调用中，9 次用在真图上（P03/P04/P05/P06/P07/P09/P10 真图复核）。** §14.80 深判：A 调用 45/2.25、平均 74.10 s、总 1481.96 s；B 调用 46/2.30、平均 83.13 s、总 1662.61 s；+1 次调用、平均 +9.03 s（+12.2%），局部 Tampered +2、IoU +0.202，整图/总体不变。§14.82 20 图：v3 调用 45/2.25、总 1399.5 s、平均 69.97 s；B 46/2.30、1662.6 s、83.13 s；A 45/2.25、1482.0 s、74.10 s；v3 比 B 少 1 次调用、总耗时少 263.1 s，但编辑局部 8/10 vs 9/10、IoU 0.637 vs 0.689。§14.84：快判 93 次调用/1693.4 s/平均 28.22 s；深判 146 次/5542.6 s/平均 92.38 s；快判总体 51/60、弃权 3、真图误报 4/24；深判总体 45/60、弃权 8、真图误报 5/24；深判局部 9/18、局部误报 9/42、IoU 0.367。§14.85：固定快判 44/60、真图误报 12/24、调用 180/3.00、总耗时 1091.1 s，自主快判 51/60、4/24、93/1.55、1693.4 s；固定深判 49/60、真图误报 10/24、调用 180/3.00、总耗时 2274.3 s，自主深判 45/60、5/24、146/2.43、5542.6 s。固定深判局部 13/18、局部误报 15/42、IoU 0.478，自主深判 9/18、9/42、0.367。 |

第 6 项代码回归现在覆盖合并反馈、开关关闭时的快判兼容、工具调用后的记录、现有结案分支，以及新增的 `candidate_exclusion` 逐区域否定检查。真实模型行为与检测收益仍需在云端验收。

### §14.63 合并取舍（2026-12-03）

本次以最新 `origin/main`（`a36f24b`）为基础，从 `exp/candidate-exclusion-ab` 的 `e57af01` 只迁入运行时代码和相关回归测试：`main.py`、`mllm/message_builder.py`、`state_machine/{candidate_policy,candidate_regions,controller,evidence_tokenizer}.py`、`utils/evidence_ledger.py`、`scripts/run_deep_eval7.py` 及对应 tests。实验分支、数据、批量结果、完整 trace 和实验脚本保留在原分支。

24 图对照（main `a36f24b8` → branch `e57af01`）：整图判对 14/24→18/24，总体判对 16/24→19/24；编辑图局部 Tampered 5/12→7/12，平均定位 IoU 0.280→0.377；未编辑图局部误报 0/12→1/12、局部弃权 2/12→4/12；平均专家调用 2.00→2.46 次。

原实验报告：`exp/candidate-exclusion-ab` @ `d8d6fa1` 的 `sft_data/unseen24_20261203/comparison/report.md`；轨迹：同分支 `sft_data/unseen24_20261203/{main,branch}/traces/`（不随本次合并进入 main）。

### §14.64 快判局部证据 A/B（2026-12-05）

分支 `exp/fast-local-evidence`，只改 `mllm/message_builder.py` 的 fast 证据判断，deep/LAST CHECK 未改。12 张小批（6 编辑强证据漏检、3 未编辑高响应真实图、3 PROBE 单次判对生成图），main `d6fea6d` vs modified；三专家、FIRST LOOK=false、LAST CHECK=false、同 cache。

结果：总体正确 7/12→7/12；弃权 0→1；一次调用判对 6/12→6/12；调用局部专家 1/12→3/12；平均专家调用 1.08→1.17；平均耗时 20.46→23.78 s。挽回 1 张（COL `canong3_canonxt_sub_09`），丢失 1 张（GenImage Midjourney，Fake→Uncertain），无新增误报。编辑强证据漏检 1/6→2/6；其余 4 张仍 PROBE 单调用 Real，记为首调/补测问题。

报告：`sft_data/fast_evidence_ab_20261205/comparison/{report.md,per_image.json}`；trace：同目录 `{main,modified}/traces/`；样本：`samples.json`。

### §14.65 快判充分证据先结案（2026-12-05）

以 `0a3da0b1` 为对照，只改快判：`FAST_GUIDANCE`/`FAST_RULE` 将充分证据直接结案放在补测规则之前；PROBE 强整图 AI 生成证据且无具体整图反证时直接 Fake，局部专家充分编辑证据也可直接 Fake；局部未测/未发现编辑/仍有工具不影响已成立的整图 Fake；Real 的局部补测要求只用于准备判 Real。`_state_note()` 增加请求模式，快判保留工具状态，只在剩余测量可能改变总体结论时提醒补测，去掉无条件的“局部未尝试先补测”；深判/`closing_gap`/结案器未改。

两图重跑（Base Qwen、non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false）：
- GenImage `165_midjourney_100`：`probe` 单调用 → Fake，37.55 s；此前 `0a3da0b1` 为 probe→trufor Uncertain，48.56 s。
- Columbia `canong3_canonxt_sub_12` 编辑图：`pim` 单调用 → Fake，45.89 s；此前同为零补测 PIM 单调用 Fake，24.9 s。

回归：快判 prompt/状态提示定向 33 passed；聚焦套件 87 passed；全量 1776 passed, 4 skipped，1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 归档失败，与本次改动无关。报告/轨迹：`sft_data/fast_evidence_fix_20261205/`。

### §14.66 快判 12 图三版本复跑（2026-12-05）

代码固定 `3c5d3fa9`，沿用 §14.64 的 12 图清单、Base Qwen、non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，从原图自主调用；复用 main `d6fea6d2` 与上一版 `0a3da0b1` 结果。

结果：总体正确 main/上一版/修复版 = 7/12、7/12、6/12；编辑图判 Fake 1/6、2/6、1/6；未编辑真实图误报 Fake 0/3、0/3、1/3；弃权 0、1、2；一次调用判对均 6/12；平均调用 1.08、1.17、1.17；平均耗时 20.46、23.78、28.93 s；首调 probe/pim 均 12/0→10/2→10/2。

重点：Midjourney 165 由 probe→trufor Uncertain 恢复为 probe 单调用 Fake；COL `canonxt_sub_09` 由 PIM→TruFor Fake 退为 PIM-only Uncertain；四张 PROBE-only Real 编辑漏检仍无一挽回，AS 55526 变 probe-only Uncertain；AS 52926 authentic 因 probe→trufor→pim 新增 Fake 误报。结论：两项目标样本达成，但 12 图整体退化，快判提示改动暂不值得扩批或合入。

报告：`sft_data/fast_evidence_ab_20261205/comparison_three/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/fixed_3c5d3fa/traces/`。

### §14.67 快判“先结案判断、再选动作”门控（2026-12-05）

以 `4940f598` 为对照，快判证据返回后的下一轮改为：先写 `<closing>是/否</closing>` 与一句 `<closing_reason>`，再输出一个动作。“是”只能直接给 Real/Fake，“否”只能调用一位专家或给 Uncertain；控制器在成功返回专家证据后的下一轮校验，遗漏或“是+调用”复用格式纠正。首轮仍自主选工具；深判/LAST CHECK 未改。

12 图（main / `3c5d3fa9` / gate）：总体正确 7/12、6/12、7/12；编辑图判 Fake 1/6、1/6、1/6；未编辑真实图误报 0/3、1/3、0/3；弃权 0、2、0；一次调用判对 6、6、7；平均调用 1.08、1.17、1.0；平均耗时 20.46、28.93、27.19 s。

重点：Midjourney 165 为 probe 单调用 Fake；COL `canonxt_sub_12` 为 PIM 单调用 Fake，但连续 3 次缺少 closing 块，最终 Fake 由纠正/强制路径采纳；COL `canonxt_sub_09` 首调 probe，未补调 TruFor；AS 52926 为 probe 单调用 Real，不再误报；四张编辑漏检仍未挽回。门控 11/12 首轮通过，sub_12 暴露模型不执行格式纠正的边界。

报告：`sft_data/fast_evidence_ab_20261205/comparison_gate_v4/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/closing_gate_v4/traces/`。

### §14.68 低 PROBE 单调用 Real 证据检查（2026-12-05）

以 `e907e807` 为对照，在快判结案门中加入：仅当 closing=是 + Real、唯一有效测量是 PROBE 低分、局部尚未有效测量时触发；复用 `_whole_measurement_low`，提示 PROBE 低分不能支持局部无编辑。要求重新回答能否结案，有局部专家时由模型自选一位补测，无法补测可 Uncertain；强 PROBE 或强局部 Fake 不受影响。

12 图（main / e907e80 / low-probe check）：总体正确 7/12、7/12、6/12；编辑 Fake 1/6、1/6、1/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、2；一次调用判对 6、7、6；平均调用 1.08、1.00、1.00；平均耗时 20.46、27.19、50.12 s；总耗时 245.6、326.3、601.4 s。

低 PROBE 检查在 8/12 触发（5 编辑漏检 + 3 未编辑真图）。触发后模型尝试调用 TruFor，但连续缺少 closing 块，调用被格式门控拒绝，实际没有补测；4 张编辑漏检仍 Real，COL sub_09 变 Uncertain，未编辑 47131 变 Uncertain，AS 52926 仍 Real、未新增误报。Midjourney 仍 probe 单调用 Fake；COL sub_12 仍 PIM 单调用 Fake 但 3 次 closing violation。结论：检查能触发，但模型不执行补测格式，12 图总体退化。

报告：`sft_data/fast_evidence_ab_20261205/comparison_probe_check_v2/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/closing_gate_probe_check_v2/traces/`。

### §14.69 低 PROBE 检查的调用执行与兜底修复（2026-12-05）

以 `e2fc04c5` 为对照：(1) 低 PROBE 纠正后，缺 `<closing>` 但发出一个合法可用的局部工具调用时，执行该调用，trace 记为“否（由调用动作确认）”；明确“是+调用”或多动作仍按原协议拒绝。(2) 正常结案与兜底共用低 PROBE 证据检查；只有 PROBE 低分、无有效局部测量时，兜底也不采纳 Real；无补测或预算耗尽走 Uncertain 并记录原因。强 PROBE/强局部单次 Fake 不变。

12 图（main / e907e80 / 本版）：总体正确 7/12、7/12、6/12；编辑 Fake 1/6、1/6、0/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、2；一次调用判对 6、7、3；平均调用 1.08、1.00、1.75；平均耗时 20.46、27.19、80.0 s；总耗时 245.6、326.3、960.0 s。

低 PROBE 检查触发 8/12，缺 closing 的 TruFor 调用实际执行（8 张变为 probe→trufor）。局部返回后模型仍不写 closing，继续被格式拒绝：5 张编辑漏检中 4 张补测后仍 Real、COL sub_09 变 Uncertain，0 张挽回；COL sub_12 仍 PIM 单调用但最终 Uncertain。3 张未编辑真图补测后仍 Real，无新增误报/弃权，每张多 1 次专家调用。兜底不再出现仅 PROBE 的 Real；但局部测量存在后模型仍可判 Real。

报告：`sft_data/fast_evidence_ab_20261205/comparison_probe_check_v3/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/closing_gate_probe_check_v3/traces/`。

### §14.70 快判门控/账本/结案执行修复（2026-12-05）

以 `b658ecef` 为对照修三处：(1) 快判每次专家返回后的下一轮，只缺 `<closing>` 但仅有一个合法、可用、未执行的工具调用时执行并记“否，由调用动作确认”；“是+调用”或多动作仍拒绝；纠正只给一个本轮示例。(2) 快判账本按明确工具名/证据 ID 归属，通用“局部编辑/局部篡改”不再等于 TruFor；PIM-only 通用局部描述放行，明确未调用 TruFor 却引用其分数仍拦截。(3) 账本纠正只接受结案 verdict；纠正输出需有可解析 verdict 且证据引用通过，仅返回工具调用记 `correction_incomplete`；低 PROBE 且无有效局部测量的 Real 在正常、纠正、兜底统一拦为 Uncertain。

12 图（main / e907e80 / 本版）：总体正确 7/12、7/12、6/12；编辑 Fake 1/6、1/6、2/6；未编辑误报 0/3、0/3、0/3；弃权 0、0、5；一次调用判对 6、7、3；平均调用 1.08、1.00、2.25；平均耗时 20.46、27.19、73.37 s；总耗时 245.6、326.3、880.5 s；格式 violation 15 次，format_failure_turns 23。

三条真实路径：COL sub_09 合法 PIM 补测执行（probe→trufor→pim）并判 Fake；COL sub_12 账本通过、最终 Fake，但实际调用 pim→trufor→probe 三次，不是 PIM 单次；Midjourney 165 仍 probe 单调用 Fake（20.5 s）。5 张 PROBE-only 编辑漏检中，sub_09 补测后判对，AS 55810/67038、COL kodak_sub_01 变 Uncertain，AS 55526 仍 Real；3 张未编辑真图 39406 Real、47131/52926 Uncertain，无新增误报、新增 2 张弃权、每张多 2 次调用。

报告：`sft_data/fast_evidence_ab_20261205/comparison_exec_fix/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/closing_gate_exec_fix/traces/`。

### §14.71 快判动作语义协议（2026-12-05）

以 `48ba2e9`（§14.70）为对照，只改快判：删除 `<closing>`/`<closing_reason>` 及门控校验、重试和缺失补救；每轮恰好一个动作，动作本身表达能否结案：`<call_*>`=证据不足，继续调用一位可用专家；`<verdict>` Real/Fake=可以结案，report 附一句依据；`<verdict>` Uncertain=证据不足且没有可用补测，report 附一句原因。控制器复用 `Parser.protocol_action`，按实际动作继续调用、结案或弃权；同轮多动作或无合法动作统一按格式错误处理（含埋在 `<planning>`/`<reasoning>` 内的调用和无解析 verdict 的输出）。保留单专家充分 Fake 直接结案，以及仅 PROBE 低分且无有效局部证据时不采纳 Real（正常提交、纠正、预算耗尽兜底同一规则）。deep/LAST CHECK 未改。

三诊断样本（Base Qwen、non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false）：
- COL `canonxt_sub_12`：PIM 单调用 Fake，29.51 s，2 模型轮，0 协议违规/0 格式失败。
- COL `canonxt_sub_09`：PROBE 单调用后模型给 Real；低 PROBE 规则在采纳时改为 Uncertain（`low_probe_real_blocked`），0 格式错误；本轮未发起后续调用。
- GenImage Midjourney 165：PROBE 单调用 Fake，15.33 s，2 模型轮，0 协议违规/0 格式失败。

12 图（§14.70 / 本版）：总体正确 6/12→4/12；编辑 Fake 2/6→1/6；未编辑误报 0/3→0/3；弃权 5→8；一次调用判对 3→4；调用局部专家 9→1；专家调用总数/平均 27/2.25→12/1.00；平均模型轮数 5.17→2.00；平均耗时 73.37→17.37 s；总耗时 880.5→208.4 s；协议违规 0→0，格式失败轮 23→0。

逐图：sub_12 保持 PIM 单调用 Fake；AS 55810/67038/55526、COL sub_09/kodak_sub_01 均为 PROBE 单调用 Real，被低 PROBE 规则改为 Uncertain；47131 为 PROBE 单调用 Uncertain；39406/52926 的 Real 同样被拦为 Uncertain；ADM 508、SD15 352、Midjourney 165 均 PROBE 单调用 Fake。无新增误报。

结论：动作协议消除了 closing 格式死循环（格式失败轮 23→0），调用/耗时大幅下降；但模型在 PROBE 低分后直接给 Real，不再发起局部补测，低 PROBE 规则把它改为 Uncertain，导致编辑 Fake 1/6、总体 4/12。12 图中除 sub_12 首调 PIM 外没有第二次专家调用，因此“后续合法调用执行”在本批模型轨迹中未被触发；该路径由单测覆盖（PIM→TruFor 执行、合法单调用、多动作/无动作格式错误）。协议本身按预期运行，但首调/补测行为没有改善，当前配置不扩批、不合 main。

回归：`tests/test_fast_real_guard.py` 20 passed（含正常提交、账本纠正、预算兜底三条低 PROBE Real 拦截路径）；全量 `pytest -q` 1792 passed, 4 skipped，1 项既有 batch 数据路径检查因 worktree 未链接 `variants_g7_b1` 失败，与本次改动无关。报告：`sft_data/fast_evidence_ab_20261205/comparison_action_protocol/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/action_protocol_12/traces/`、`action_protocol_three/traces/`。

### §14.72 快判固定 Real 复核（2026-12-05）

以 `32e4232`（§14.71）为基础，把 `fast_real_guard` 与低 PROBE Real 采纳限制合成一条固定流程，与 FIRST LOOK、LAST CHECK 开关无关：模型提交合法 Real、当前仅有低 PROBE、没有有效局部测量、仍有可用局部专家和预算时，退回复核一次；提示明确“PROBE 低分只支持真实拍摄倾向，不能回答局部编辑”，由模型选择调用一位局部专家，或说明依据后坚持 Real。合法调用实际执行；模型坚持 Real 则采纳，主动 Uncertain 按原协议处理；没有工具/预算或复核轮没有合法动作时，采纳复核前的合法 Real。同一会话最多复核一次。删除快判正常结案、账本纠正和预算兜底中把 Real 自动改为 Uncertain 的逻辑；保留每轮一个动作和强证据单专家 Fake 直接结案。`fast_real_guard` 参数保留但不再控制该流程；deep/LAST CHECK 未改。

12 图（§14.71 / 本版）：总体正确 4/12→7/12；编辑图判 Fake 1/6→2/6；未编辑真实图误报 0/3→0/3；弃权 8→1；一次调用判对 4→4；调用局部专家 1→4；专家调用总数/平均 12/1.00→15/1.25；平均耗时 17.37→25.27 s；总耗时 208.4→303.2 s；协议违规/格式失败轮 0→0。相对 §14.70（6/12、编辑 2/6、弃权 5、平均调用 2.25、平均耗时 73.37 s），本版总体 +1、弃权 -4、调用 -1.00、耗时 -48.10 s，编辑检出与误报持平。

复核在 7/12 触发：4 张编辑图直接坚持 Real（AS 55810/67038/55526、COL kodak_sub_01），3 张调用 TruFor（COL sub_09 判 Fake；AS 39406/52926 判 Real）。此前仅凭低 PROBE 提交 Real 的 5 张编辑图：实际补测 1/5（sub_09，probe→trufor，TruFor 0.998），补测后判对 1/5，仍判 Real 4/5（55810、67038、55526、kodak_sub_01）。sub_12 保持 PIM 单调用 Fake（20.62 s，2 轮，未触发复核）；Midjourney 165 保持 PROBE 单调用 Fake（15.25 s，2 轮，未触发复核）；ADM 508、SD15 352 也均 PROBE 单调用 Fake。47131 未触发复核，PROBE 单调用 Uncertain。未编辑真图 39406/52926 复核后补 TruFor 再判 Real，无新增误报。

回归：`tests/test_fast_real_guard.py` 25 passed，覆盖低 PROBE 后补测、坚持 Real、无可用局部工具、预算不足、复核轮无合法动作/多动作/非法调用、正常/纠正/预算兜底不再自动改 Uncertain；相关控制器套件 112 passed；全量 `pytest -q` 1797 passed, 4 skipped，1 项既有 batch 数据路径检查失败（worktree 未链接 `variants_g7_b1`，与本次无关）。报告：`sft_data/fast_evidence_ab_20261205/comparison_fixed_real_review/{report.md,per_image.json}`；trace：`sft_data/fast_evidence_ab_20261205/fixed_real_review_12/traces/`。

### §14.73 快判提示对齐与复核轮局部能力校验（2026-12-05）

以 `87b38b3`（§14.72）为基础，只做提示对齐和复核动作校验。统一 `FAST REAL CLOSING` 与固定 Real 复核提示：PROBE 低分只支持真实拍摄倾向，不能回答是否存在后续局部编辑；局部编辑可能肉眼难以察觉，画面看起来自然、找不到明显接缝都不能单独作为排除局部编辑的依据。仅有低 PROBE、尚无有效局部测量且还有可用局部专家和预算时，控制器把 Real 退回复核一次；模型判断一次局部测量是否可能改变总体结论，若可能则自主选择 TruFor 或 PIM；若仍坚持 Real，用一句结合本图和已有证据的理由结案。删除系统提示中“必须先有局部测量才能输出 Real”的绝对要求；保留每轮一个动作和单专家证据充分时直接判 Fake；模型坚持 Real、复核轮无合法动作、无工具/预算时沿用 §14.72 采纳行为，主动 Uncertain 照常处理。

`_fast_review_action_legal` 改为按能力注册表校验：复核轮调用必须是 `local_manipulation` 能力、已注册、未测量、未执行失败；误调其他能力（如未测量全局专家）按复核轮无合法动作处理，采纳复核前 Real。该限制仅作用于固定 Real 复核轮，普通快判轮仍由模型自主选择首调和后续工具。

定向回归：会话同时提供未测量全局专家 `npr` 与局部专家；复核轮调用 `npr` 被拒绝，仅保留 probe，最终 Real；同一结构下调用 `trufor` 正常执行并记录 `called`。`tests/test_fast_real_guard.py` 与 prompt 测试 32 passed；相关控制器套件 106 passed；全量 `pytest -q` 1798 passed, 4 skipped，1 项既有 batch 数据路径检查失败（worktree 未链接 `variants_g7_b1`，与本次无关）。

三个代表案例（§14.72 配置，`fast_real_guard=False`、FIRST LOOK=false、LAST CHECK=false）：
- COL `canonxt_sub_09`：`pim→trufor→Fake`，3 模型轮，34.91 s；未触发 Real 复核，模型自主先调 PIM、再调 TruFor 复核可靠性，最终 Fake。
- COL `canonxt_sub_12`：`pim→Fake`，2 模型轮，29.37 s；PIM 单次判 Fake。
- GenImage Midjourney 165：`probe→Fake`，2 模型轮，36.77 s；PROBE 单次判 Fake。
三例均判对，协议违规/格式失败轮均为 0。报告：`sft_data/fast_evidence_ab_20261205/prompt_aligned_three/report.md`；trace：同目录 `traces/`。

### §14.74 固定 Real 复核后四张漏检编辑图复跑（2026-12-05）

以 `2acd419`（§14.73）复跑 §14.72 仍漏判的 4 张编辑图：AutoSplice 55810/67038/55526、Columbia `canong3_kodakdcs330_sub_01`；原始 JPEG-q95、Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，从原图开始自主首调、补测和结案。仅复跑与分析，未改代码。

四张全部：首调 probe → 低分 Real → 触发固定 Real 复核 → 复核轮选择 TruFor 并实际执行 → 最终仍 Real。实际调局部专家 4/4，判对 Fake 0/4，仍判 Real 4/4，弃权 0/4；协议违规/格式失败轮均 0。与 §14.72 相比，四张从“复核轮坚持 Real、不调局部专家”变为“实际补调 TruFor”，工具选择改善。

TruFor 响应与编辑掩码（离线）对照：
| 样本 | 分数 | 高响应 bbox (norm1000) | 高响应在掩码内 | 掩码覆盖 | 高响应区可靠性 | 最终 |
|---|---:|---|---:|---:|---:|---|
| AS 55810 | 0.9873 | (523,332,844,563) | 91.4% | 75.5% | 0.704 | Real |
| AS 67038 | 0.9911 | (359,393,633,530) | 87.6% | 80.9% | 0.800 | Real |
| AS 55526 | 0.9866 | (0,776,312,997) | 58.2% | 98.1% | 0.718 | Real |
| COL kodak_sub_01 | 0.9999 | (199,86,900,560) | 99.5% | 97.8% | 0.980 | Real |

模型排除理由均为“画面自然、无明显内容变化、无法确认具体编辑内容”：55810 把桌面高响应解释为压缩/纹理伪影；67038 把动物头部高响应解释为自然交界；55526 把右上角派皮高响应解释为边缘纹理/光照；kodak 把几乎覆盖整个插入场景、可靠性约 0.98 的高响应解释为孔洞自然边缘/阴影。四张仍把“肉眼没看见具体编辑内容”当作排除局部编辑的理由。主要问题已从工具选择转为局部证据判读。

下一步建议：暂不加工具选择规则；下一轮做局部证据判读定向实验，明确“高 TruFor 分数 + 同区域高可靠性 + 响应落在具体内容区域”可作为支持 Fake 的强证据，“画面自然/无明显接缝/无法命名编辑方法”不能单独排除该响应。先只在这四张和少量对照上验证，不扩批、不改专家阈值、不启动 SFT。报告：`sft_data/fast_evidence_ab_20261205/real_review_followup_four/report.md`；trace：同目录 `traces/`。

### §14.75 快判局部证据候选提示（2026-12-05）

以 `b6439b1`（§14.74）为基础，在快判局部证据投递处加一条候选提示：引用本次 `candidate_regions` top 候选（ID、bbox、来源、平均响应、同区可靠性、高响应面积），要求模型下一轮说明热区对应原图什么内容、证据是否支持局部编辑，再按协议只输出一个调用或一个结论。提示写明：TruFor 强异常 + 同区高可靠 + 无具体同区反证时，一位专家足以支持总体 Fake；局部编辑可能肉眼难辨，不必指出改了什么或用何方法；低 PROBE 只支持拍摄来源；排除强响应必须指出能解释热区位置、形状和覆盖范围的具体结构，“画面自然”“没看见接缝”或仅猜测阴影/纹理/压缩不足以排除；PIM 按热图与内容判断，两位局部专家同区响应可作额外支持。只改快判投递，不新增结案门控，deep/LAST CHECK 未改。

6 图（4 编辑 + 2 未编辑真图，§14.74 配置）：
| 样本 | 调用 | 最终 | 正确 | 耗时 |
|---|---|---|---|---|
| AS 55810 | probe→trufor | Real | 否 | 51.79 s |
| AS 67038 | probe→trufor | Fake | 是 | 31.51 s |
| AS 55526 | probe→trufor | Real | 否 | 30.19 s |
| COL kodak_sub_01 | probe→trufor | Fake | 是 | 33.79 s |
| AS 39406 | probe→trufor→pim | Real | 是 | 39.93 s |
| AS 52926 | probe→trufor | Real | 是 | 34.10 s |

编辑 4 张：Fake 2/4（67038、kodak_sub_01），仍 Real 2/4（55810、55526），弃权 0/4。未编辑真图 2 张：Real 2/2，新增误报 0/2。总体正确 4/6；专家调用总数/平均 13/2.17；总耗时 221.31 s，平均 36.89 s；协议违规/格式失败轮均 0。候选：55810 c1 `[535,332,703,565]` 0.864/0.704 → Real；67038 c1 `[359,393,637,532]` 0.873/0.800 → Fake；55526 c1 `[0,776,316,1000]` 0.840/0.718 → Real；kodak c1 `[199,86,901,561]` 0.997/0.980 → Fake；39406 c1 `[145,861,523,1000]` 0.733/0.570 → Real；52926 c1 `[0,953,1000,1000]` 0.851/0.953 → Real。

结论：候选提示挽回 2/4 编辑图（均为高可靠性候选），真图无新增误报；55810/55526 仍以“自然纹理/边缘、可能是压缩”排除，未给出能解释热区位置、形状和覆盖范围的具体结构，提示规则尚未稳定执行。67038、kodak 在 TruFor 返回后直接结案；52926 直接结案；39406 额外调 PIM 后结案。报告：`sft_data/fast_evidence_ab_20261205/local_hint_six/report.md`；trace：同目录 `traces/`。

### §14.76 快判 A/B：候选提示（10 对 AutoSplice，2026-12-05）

从现有 AutoSplice 选 10 对未参与快判调规则的编辑前后图，5 对明显 + 5 对隐蔽，每对同源 authentic 对照，共 20 张 JPEG-q95。选源排除此前调试样本及变体（55810、67038、55526、39406、47131、52926、62070、39579、70091、54297、68471、51264、45269、69776、53969、41234、43680、42724、50949 等）。明显组：41242_1、42911_1、43821_1、44492_0、62791_0；隐蔽组：52626_1、53560_0、61270_2、63103_1、67916_2（prior TruFor 0.9867–0.9996）。A=`b6439b1`（无候选提示），B=`a5b99fe`（§14.75 候选提示）；Base Qwen non-thinking、greedy，三专家、同 cache、FIRST LOOK/LAST CHECK=false。

总体：A 正确 14/20、编辑 Fake 6/10、真图误报 2/10、弃权 1/20、首调局部 0/20、实际局部 12/20、调用 32/1.60、平均 33.36 s；B 正确 17/20、编辑 Fake 9/10、真图误报 2/10、弃权 0/20、首调局部 0/20、实际局部 12/20、调用 34/1.70、平均 29.26 s；协议违规/格式失败轮均 0。明显组 A/B：正确 8/10、9/10；编辑 Fake 4/5、5/5；真图误报 1/5、1/5；首调局部 0/5；实际局部编辑/真图 2/5、3/5；调用 15/1.50、16/1.60；平均 31.25、27.96 s。隐蔽组 A/B：正确 6/10、8/10；编辑 Fake 2/5、4/5；真图误报 1/5、1/5；弃权 1、0；首调局部 0/5；实际局部编辑/真图 3/5、4/5；调用 17/1.70、18/1.80；平均 35.48、30.56 s。

挽回：P01 41242（明显，A Real→B Fake）、P07 53560（隐蔽，A Real→B Fake）、P09 63103（隐蔽，A Uncertain→B Fake）；仍忽略：P10 67916（A/B 均 Real；B top 候选近全图 `[0,0,984,757]`，可靠性 0.689，无法落到具体内容）。新增误报：无；两组均有 P02 42911 authentic（PROBE 0.9936）与 P08 61270 authentic（PROBE 0.9921）两张真图误报，均为 PROBE 单调用，候选提示未参与。B 的 P03/P09 authentic 因可靠性中等额外调 PIM，仍 Real。B 对 P01/P07/P09 的强证据理由分别为“候选覆盖人物/自行车、可靠性 0.853、无原图结构解释”“巴士车头变形、可靠性 0.824、无具体反证”“鱼肉主体高响应、可靠性 0.942、无具体反证”，均在 TruFor 返回后直接 Fake；P10 仍以“近全图复杂纹理/压缩”排除。

结论：候选提示把编辑 Fake 6/10→9/10、总体 14/20→17/20，真图误报不增加；首调局部在两个组、两组代码下均为 0/20，提示只作用于局部证据返回后的判读。报告：`sft_data/fast_ab_pairs_20261205/report.md`；trace：同目录 `{A,B}/traces/`；逐图 JSON：`comparison/per_image.json`。

### §14.77 main 与快判 B 的合并判断（2026-12-05）

补跑 main `d6fea6d2` 同一批 20 张 AutoSplice JPEG-q95（5 对明显 + 5 对隐蔽及同源 authentic 对照），同 Base Qwen non-thinking、PROBE/TruFor/PIM、greedy、同 cache、FIRST LOOK/LAST CHECK=false；B=`a5b99fe` 结果直接复用。main：总体正确 13/20；编辑 Fake 6/10；真图误报 1/10；弃权 2/20；首调局部 0/20；实际局部 1/20；调用 21/1.05；平均 17.48 s；总 349.6 s。明显组：正确 7/10、编辑 Fake 3/5、真图误报 1/5、弃权 0、实际局部 0/10、调用 10/1.00、平均 17.62 s。隐蔽组：正确 6/10、编辑 Fake 3/5、真图误报 0/5、弃权 2、实际局部 1/10、调用 11/1.10、平均 17.34 s。B：总体 17/20、编辑 Fake 9/10、真图误报 2/10、弃权 0、实际局部 12/20、调用 34/1.70、平均 29.26 s；明显组正确 9/10、编辑 5/5、真图误报 1/5；隐蔽组正确 8/10、编辑 4/5、真图误报 1/5。

B 挽回 P01 41242、P04 44492、P09 63103；P10 67916 仍忽略；新增误报 P08 61270 authentic（main Uncertain → B Fake）。P02 42911 authentic 是 main/B 共有误报。B 比 main 多 13 次调用，主要用在 P01/P04/P09/P10 的 TruFor 及 P03/P04/P05/P06/P07/P09/P10 真图复核（P03/P09 各多一次 PIM）；平均耗时增加约 67%。

合并决定（2026-12-05，用户确认）：接受该取舍，将截至 `a5b99fec` 的快判运行时代码、相关回归测试和 §14.76/§14.77 结论合入 main；评测数据、批量轨迹和临时分析脚本留在实验分支。已知取舍：总体判对 13/20→17/20、编辑检出 6/10→9/10、真图误报 1/10→2/10、调用 21→34、平均耗时 17.48→29.26 s。

两项待解决问题保留：
1. PROBE 高分单次结案会误报真图：61270 原图从 main 的 Uncertain 变成 B 的 Fake，本案未调用局部专家。
2. 固定 Real 复核提高了局部检出，也增加了真图补测：比 main 多出的 13 次调用中，9 次用在真图上（P03/P04/P05/P06/P07/P09/P10 真图复核）。

报告：`sft_data/fast_ab_pairs_20261205/main_vs_B/report.md`；trace：`{main,B}/traces/`。

### §14.80 深判局部证据候选提示 A/B（2026-12-06）

从 main `de87114` 开 `exp/deep-local-hint`。A 为基线深判；B 只在深判局部证据投递处增加候选提示（top 候选 ID/bbox/来源/平均响应/同区可靠性/面积，同一次返回一次），要求下一轮结合原图说明是否支持局部编辑；提示写明 TruFor 强异常+同区高可靠+无具体同区反证即可支持局部 Tampered、总体 Fake，PIM 按热图/内容，肉眼难辨可如实写报告，整图独立、低 PROBE 不排除局部篡改，排除强响应须指出具体结构。LAST CHECK、引用校验、candidate_exclusion、工具选择未改。

10 对 AutoSplice（5 明显 + 5 隐蔽，同源 authentic 对照，20 张 JPEG-q95），Base Qwen non-thinking、三专家、同 cache，FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=on；整图真值均 Real，编辑局部 Tampered/总体 Fake。A/B：整图 13/20、13/20；编辑局部 Tampered 7/10、9/10；总体 17/20、17/20；未编辑局部 Tampered 误报 0/10、0/10；弃权 1/20、1/20；定位 IoU 0.487、0.689；调用 45/2.25、46/2.30；平均耗时 74.10、83.13 s。明显组 A/B：整图 6/10、6/10；编辑局部 4/5、5/5；总体 9/10、9/10；真图误报 0/5、0/5；IoU 0.528、0.761；调用 23/2.30、26/2.60；平均 69.37、90.93 s。隐蔽组 A/B：整图 7/10、7/10；编辑局部 3/5、4/5；总体 8/10、8/10；真图误报 0/5、0/5；IoU 0.446、0.616；调用 22/2.20、20/2.00；平均 78.83、75.33 s。

逐图：B 挽回 P03 43821（局部 Not→Tampered，IoU 0→0.803）和 P08 61270（局部 Uncertain→Tampered，IoU 0→0.828）；P09 63103 仍漏检（TruFor mean 0.921/可靠性 0.942，但模型仍以“无可见编辑、无具体反证”判 Not tampered）；P02 42911 authentic 局部 Not→Uncertain（可靠性 0.393，低可靠；不是 Tampered 误报）。整图、总体、弃权、真图局部 Tampered 误报均无变化；调用 +1，平均耗时 +9.03 s（+12.2%）。结论：提示改善局部 Tampered 与定位，但整图/总体无净提升，P09 类“肉眼无可见变化”判读仍未被稳定改变。报告：`sft_data/deep_local_hint_20261206/report.md`；trace：同目录 `{A,B}/traces/`。

> 当前分类更新：2026-10-14。以下第1–4节为当前执行清单；后面的旧编号明细仅作历史快照，不再作为并列待办。
> **归档不等于修复，已实现不等于真实效果已验证。**noise/jpeg/frequency_v2 已退出运行时工具箱
> （2026-11-05），但代码仍保留旧 trace 的 replay 映射，尚未删除。
>
> **2026-11-05 状态更正**：默认运行时只注册 `probe` / `npr` / `univfd`；全局线保留 PROBE、SPAI
> 不接入；定位线 TruFor 为初步候选、未接入 Agent，IML-ViT 已核实但未选中。以 `plan.md` §11
> 与 `docs/development/{GENIMAGE_GLOBAL_COMPARISON_20261105,LOCALIZATION_COMPARISON_20261105}.md` 为准。
>
> **2026-11-07 状态更新**：可选联合任务 `--tools probe,trufor` 已接入真实调用流程，
> 整图生成与局部篡改分别输出；TruFor 的 map/conf 进入模型图片输入，联合字段与
> `primary_evidence` 原样保留。24 会话人工验收材料已生成于
> `sft_data/g8_acceptance/dual_20261107/`，**待人工审阅**；不把自动检查当验收。
> 默认工具箱仍为 `probe/npr/univfd`；SFT 未启动。
>
> **2026-11-08 修订**：取消联合字段的机械总体推导（A9）；证据检查器补充中文称谓与
> TruFor 阈值，5 条真实误纠正已回归（A8）；证据包增加五分档、PROBE 分类语义、
> 标题/色条/content_box 和预测框 overlay；原 24 条作为对照保留，未重生成。
> 同一 24 输入的复验批次在 `sft_data/g8_acceptance/dual_20261108/`，**暂不扩新源图**；
> 自动统计与人工复核见其 `comparison/comparison.md` 与 `plan.md` §12.8。新批次暴露的
> 单专家停结、AI 生成图被判局部 Tampered、全图 bbox、planning 内重复 call 标签等
> 行为问题记为 A10；单专家停结已按 plan §12.9 改提示词/状态提示并加一次结案前
> 补测检查。复验批次 `dual_20261108_closing` 显示精确的“未调用专家所以 Uncertain”
> 模式消失，但 confidence、局部误报、单专家定论和跨任务措辞仍有问题（A11、plan §12.10）。
> 2026-11-08 后续已完成三图同位置布局、归一化坐标命名、框核验标记和分项证据覆盖
> 检查（A12、plan §12.11）。复验批次 `dual_20261108_peakcrop` 已完成：全图 bbox 0、
> 局部误报 2、覆盖纠正 4/0 失败；confidence、局部假阳性和框文剩余问题见 A13（plan §12.12）。
> 2026-11-08 后续已统一总体 verdict 语义并用 certainty 替代数值 confidence（A14、plan §12.13）；
> 旧批次保留原字段，需真实模型复验新提示词效果。

## 1. 当前必须解决（与具体专家无关）

这些问题不能随旧专家退出删除。真实模型验收可随新版小批一起进行，不必反复生成旧专家批次。

| 原编号 | 项目 | 当前状态与验收 |
|---|---|---|
| A1、A3 | 证据归属、字段/数值/概率方向、弱证据及幻觉 | 检查已实现，真实误报漏报待验证；复核命中项并抽查未命中项，报告分母；泛称「其他专家支持」也须有实际证据，通过不等于已证明忠实 |
| A2 | 一次纠正及failed拒收 | 已实现、部分验证；新版失败样本须在准入与转换拒收，人工核实纠正过程；不以必须低于旧批次2/56作为单独验收标准 |
| A4 | 客观描述与疑似异常分离 | 提示词已改、效果待验证；抽查20条（不足全查），目标至少15条有具体可见描述；不得强迫编造噪声、压缩块等异常 |
| A5 | 忠实转换及逐轮证据时间约束 | 时间顺序已修、真实效果待验证；核对最终实际监督文本与模型原文，所有插入/替换可追溯，不能用后来证据给早期输出背书 |
| A5补充（2026-10-14；2026-11-07 修复） | 转换器重建最终verdict，遗漏原始report与primary_evidence | **已修复（2026-11-07）**：`utils/final_v2.py::render_answer` 现在从 adopted closing turn 读取模型原始 JSON，原样保留合法的 `report`、`primary_evidence`、`whole_image_generation`、`local_manipulation`、`suspicious_regions`；缺失字段不补写，非法字段由 `utils/joint_verdict.py` 标记后进入审计/拒收路径。已在真实双专家 trace（`dual_check3_20261107` 及最终 24 会话批次 `dual_20261107`）上对照原始 trace 与最终监督文本，确认 report 与 primary_evidence 逐字保留；新增回归 `tests/test_final_v2.py::test_joint_fields_and_primary_evidence_are_preserved_verbatim`。历史 g7_b2 案例与冻结批次仅留证，不重生成。 |
| A8 | 证据检查器对专家称谓与阈值的误判 | **已修复（2026-11-08）**：`utils/evidence_ledger.py` 补充“局部篡改检测器/局部篡改检测/局部编辑检测”等中文称谓；TruFor token 记录 `threshold=0.5`，旧控制批次由 ledger 的固定阈值回退兼容。原 `dual_20261107` 的 5 条真实误纠正（0.655/0.382+阈值0.5/0.1989/0.904188/0.94143）已加入回归，5/5 不再触发缺陷；原 trace 不改。 |
| A9 | 联合字段机械推导 | **已取消（2026-11-08）**：不再从 `whole_image_generation`/`local_manipulation` 推 `overall_from_dimensions`，不再记 `joint_overall_mismatch`；总体 `verdict` 采用 MLLM 综合输出，分项结论与证据保留供审核。原 24 条作为旧规则对照，不重生成。 |
| A10 | 新批次暴露的调用/结案行为 | **部分修复（2026-11-08 后续；见 plan §12.9）**：①单专家停结：已改提示词规则 1/5 和 `JOINT_GUIDANCE`，状态提示对称显示整图/局部测量状态、把“尚未尝试”与“已尝试失败”分开；失败/重复/不可用提示不再给“直接结案”出口。②新增一次结案前补测检查：仅当模型以“某个仍可调用、未尝试专家未调用”作为 Uncertain 理由且预算允许时触发；只提醒补测或说明，不强制调用、不修改标签；每会话一次。③新增审计计数 `untried_experts`/`failed_experts`/`preclose_checks`/`abstention_cited_untried_expert`，工作台和比较脚本展示。④真实报告回归覆盖 `BigGAN`/`VQDM`/`58610`/`41187_0`/`Midjourney`，并测正当单专家结案不触发、反馈后补测、反馈后仍结案留痕、失败与未尝试分离。**复验批次 `dual_20261108_closing`（2026-11-08）**：call2 9→18、总体 Uncertain 10→1、结案前检查 3/3 后补测、`abstention_cited_untried_expert=0`，精确的“未调用专家所以 Uncertain”模式消失；但仍有 5 条单专家定论，且 confidence/局部误报/跨任务措辞出现新问题（见 A11）。不据此扩新源图、不训练。 |
| A11 | 结案前检查复验暴露的新问题 | **部分处理（2026-11-08 后续；plan §12.10/§12.11）**：①confidence 机械回升：0.95 从 10→18，其中 13 条至少一维错误；②局部误报 3→5：`51136`/`53059`/`58610` 把真实图高 TruFor 响应当篡改，`ADM`/`SD14` 仍把 AI 生成图判局部 Tampered；③5 条仍有未尝试专家但给出确定结论（`339e8fae`/`35b3b70e`/`42165`/`BigGAN`/`39890_0`），其中 `35b3b70e` 无 TruFor 测量却写 local `Not tampered`（`joint_verdict_issues=1`）；④`58610`/`SD14`/`57501` 仍写“相互支持”，`39890_0` 用 TruFor 局部证据推出整图 AI-generated；⑤全图 bbox 3 条，`ADM` bbox 在左上而文字说“下方”。下一轮先人工审阅，再处理单专家定论、confidence 校准、TruFor 假阳性与跨任务措辞。 |
| A12 | 三图同位置/坐标/证据覆盖 | **已实现并完成 24 输入复验（2026-11-08 后续；plan §12.11/§12.12）**：①TruFor 三图改为同一原图裁剪、同内容尺寸，标题/图例/色条在内容外；map/conf 先 resize 到源图再裁剪，`model_image_layout` 记录 `region_pixels`/`region_normalized_1000`/`source_size`/`map_size`/`crop_size`/`scale_map_to_source`，不重复运行 TruFor。②模型可见坐标只保留 normalized [0,1000] 名称，删除 pixel `image_size` 和图片 footer 像素数，避免 `[0,0,341,256]` 式照抄。③完整 map 仍供审核叠加；新增 `utils/bbox_review.py` 标记 `pixel_dimension_bbox`/`anomaly_peak_outside_bbox`/`location_text_mismatch`/`global_range`，不改写模型框。④新增 `utils/coverage.py`：无 PROBE 不得定 `whole_image_generation`，无 TruFor 不得定 `local_manipulation`；各维 Uncertain 合法，单专家总体结论可保留；一次覆盖纠正保留原文/反馈/重答，失败写入 `joint_verdict_issues`，`final_v2` 拒收。跨任务“相互支持”和具体编辑过程另行标记/纠正。⑤真实 `35b3b70e`/`39890_0` 已作为覆盖回归；`dual_20261108_peakcrop` 复验结果：全图 bbox 11→0、框标记 11→1、局部误报 5→2、joint issues 2→0、覆盖纠正 4/0 失败，`35b3b70e` 不再无 TruFor 写 Not tampered，`39890_0/1` 改为 whole Uncertain + local Tampered。⑥仍剩 confidence 17 条 0.95、`51136`/`ADM` 局部假阳性、`51136` local Tampered 无局部框、`ADM` 一条强相互验证措辞（本批早于否定句作用域修复）。 |
| A13 | 复验后的剩余问题 | **未修复（2026-11-08 记录；plan §12.12）**：①confidence 仍 17/24 为 0.95，报告依据不足以支撑；②局部假阳性 `51136`（真实图 PROBE/TruFor 双高）和 `ADM`（AI 生成图 local N/A→Tampered）；③`51136` local Tampered 但无局部框；④`ADM` 框文位置标记 1 条；⑤本批仍有一条强相互验证（ADM），因为生成早于“否定句按短句作用域”修复；⑥总体 Uncertain 从 closing 的 1 增至 3，需人工判断。先人工审阅；不扩样、不训练。 |
| A14 | 总体标签语义与 certainty_v1 | **已实现并完成第一轮真实复验（见 A15；2026-11-08 后续；plan §12.13/§12.14）**：统一 Real/Fake/Uncertain 定义；新版 v3 用定性 certainty（High/Medium/Low；Uncertain null）替代数值 confidence，旧批次保留原 confidence 不转换。新增 `utils/certainty.py`、controller/final_v2/工作台/比较统计、overall-dimension 一致性检查；admission/audit 用 High 判自信错误，G5/Qwen 历史排序对 certainty 记录明确报错而非按 0.0。提示词哈希默认 `0716b8c6595f32f6`、联合 `29a02f274f9189da`；core 811 passed（以上为实现时记录）。第一轮真实复验、暴露问题和修订见 A15。 |
| A15 | certainty_v1 第一轮复验与一致性修订 | **部分处理（2026-11-08 后续；plan §12.14）**：`dual_20261108_certainty` 24/24 完成，0 条 confidence，certainty High 14/Medium 3/Low 0/null 7；暴露 7 条 Uncertain 非 null、5 条总体 Uncertain + 确定 Fake 分项、1 条总体 Real 但整图未测、4 条局部误报、1 条覆盖失败；另有 5 条 TruFor 子进程未产出 npz（测量噪声）。已加一次 certainty 字段纠正（`certainty_check` 原文/反馈/重答，不静默改值）、把总体一致性问题改为可纠正、新增局部 Tampered 仅候选措辞检查、Not applicable 仅限整图 AI-generated 的检查、提示词硬性禁止 Uncertain 与确定 Fake 分项并存、禁止 reasoning/report 写“交叉验证/相互验证/共同支持/相互支持”、PROBE/TruFor 逻辑独立、未校准不等于无信息、High 不得与主要限制冲突；final_v2 对 failed certainty 拒收。`dual_20261108_consistency` 最终复验：24/24，总体正确 **20/24**、joint issues **0**、coverage/certainty 失败 **0**、局部误报 **1**、总体 Uncertain **1**；certainty High 21/Medium 2/Low 0/null 1；仍有 3 条真实图被 PROBE 高分带成 Fake（`339e8fae`/`51136`/`53059`）、`57501_0` 真实局部篡改但整体 Uncertain、局部召回 7/24，需人工审阅。历史兼容：旧 confidence 批次不重写、不转换。 |
| A16 | 200 张新源图开发评测的 TruFor 显存失败 | **已发现；修复与验证见 A17（2026-11-27）**：`g8_dev_eval_20261110` 200/200 完成，但 TruFor 发生 **131 次 CUDA OOM**（129 条会话，2 条重复失败）；17 条有效全部在 22:08 前且只覆盖 GenImage Real/ADM/BigGAN，AutoSplice **0/90** 有效。60 条真实篡改 0 条 Tampered（58 Uncertain、2 Not applicable），局部召回/定位不可评价；总体 125/200（62.5%），但局部篡改类的 37 个总体 Fake 全部由 PROBE 误报整图 AI 驱动。Qwen 常驻约 17.53 GB，TruFor 每次启动子进程，session 推进后显存不足；TruFor `test.py` 裸 `except` 吞异常并退出 0，外层只看到“未产出 npz”。原始记录/trace/页面保留。同时暴露：8 条无任何有效测量的弃权（只试 TruFor 失败后未试 PROBE）、泛称“整图未测量”不触发 preclose、2 条总体 Uncertain + whole AI 纠正失败、PROBE 在 AutoSplice 46/90 误报 AI、High 占已结案 75.5%。下一步先验证 `empty_cache`/常驻 worker/CPU 或第二 GPU，10–20 条连续 AutoSplice 100% 成功后再重跑；不训练、不碰 test。 |
| A17 | TruFor 同卡 OOM 的修复与验证 | **已实现并验证（2026-11-27）**：复现确认单图/单会话（仅 Qwen、生成后、PROBE 后、生成+PROBE）都不 OOM，历史成功/失败图的 TruFor 分数分别为 0.116657/0.400073，与记录一致；旧代码 12 条 AutoSplice 会话 reserved 从 19.292 涨到 22.070 GB、free 从 5.460 降到 2.681 GB，但小图仍成功。根因是 Qwen+PROBE 占用约 18.76 GB 后，会话多样性使父进程 reserved 缓存涨到 22–23 GB，TruFor 子进程 CUDA context 在 free 不足时 OOM，上游 `test.py` 裸 `except` 退出 0。修复：`experts/trufor.py` 在子进程前 `gc.collect()+torch.cuda.empty_cache()`，新增 `TruForCUDAOutOfMemory`/`_is_cuda_oom`；controller failed token 增加 `failure_kind`。验证：18 条连续 AutoSplice 会话，14 条实际调用 TruFor 且 **14/14 产出 score/map/conf，0 失败**；释放前最高 reserved 22.941 GB、free 1.811 GB，释放后 18.925 GB / 5.827 GB。core 831 passed, 1 skipped。未重跑 200 条，未迁移 CPU/GPU、未改精度/输入尺寸；原批次保留。 |
| B2、B3 | 状态摘要、重复请求及防循环 | 已实现、效果待验证；新专家组内做同源对照，分别统计请求/执行/重复；重复轮须明确排除或掩码，不能仅有徽章就声称不训练 |
| B4 | 单动作协议和格式纠错 | 已实现、真实效果待验证；调用与结案二选一，论述块内标签不执行，纠错指出正确位置；人工核查格式失败与协议违规 |
| D1 | 审核工作台批次隔离 | 已实现、浏览器验收待完成；用新版或临时批次查进度/导入/导出及指纹，不需要继续审核冻结b2 |
| D4 | 新版训练准入与冻结分析产物隔离 | 准入/转换已有门禁；**训练侧门禁已补（2026-10-15）**：`train_lora_g4.py` 拒绝读取已归档的 v1 数据（`--allow-archived` 才放行并打印横幅）、`finalize_sft_data.py` 拒绝在归档路径上重建；恢复训练前仍须核查 `frozen_batch_used=true` 材料，分析放行不等于训练许可 |

## 2. 新专家组建设（不是修补旧专家）

| 原编号 | 新版任务 | 验收条件 |
|---|---|---|
| C2 | 统一接口、候选专家独立评测 | 明确权重、许可、输入预处理、分数方向和任务边界；先离线评测后接Agent；保留PROBE对照，检查跨格式/生成器表现与错误互补，不预设必须凑三个替代品 |
| C3 | 退出jpeg/frequency_v2（**noise不预设退役**） | 已决定退出的是 jpeg 与 frequency_v2；**noise 是候选保留**，与 NPR/UnivFD 同标准评测，缺乏增益与互补性才退出（提案 §1）。新工具箱就绪后同步移除注册、导入、提示词、配置及旧专属测试；默认工具箱完整会话跑通；效果和成本如实比较，不预先保证准确率不降 |
| C4 | 各新专家重新校准及版本绑定 | 同源及全部变体不跨集合；拟合/选择/最终测试隔离；记录权重、预处理、划分、方法和校准摘要，不能套用旧专家映射 |
| C5 | 比较校准方法 | **池化分箱不是天然缺陷**；先比较统一映射与分格式候选，在验证集检查Brier/可靠性和样本量，再决定是否分档；保留PNG/q70/q85/q95分层评测，未知压缩历史须有回退 |
| 新增 | 统一新专家证据语义和参考融合 | raw score、校准概率、可靠性、参考后验和模型confidence分开；分类分数不是物理伪影或训练分布距离；旧融合权重/相关性不直接沿用，Qwen保有主要调用与结案权 |

数据纪律：旧A/B/C可供开发对照，但已经查看并用于选择方案的C组不再是新的未见最终测试集。记录开发使用历史，保留真正未参与选择的最终测试源。

## 3. 已完成或退役归档（退出活跃修复清单）

### 已完成，保留回归保障

| 原编号 | 事项 | 后续处理 |
|---|---|---|
| A6 | 观察尺寸与来源 | 保持未知如实记录，不补写观察 |
| B1 | 请求/执行/重复统计 | 保留回归，缺失不能当0 |
| B5 | v3按动作判停滞 | 保持不静默覆盖标签；v2仅历史复算 |
| C1、D3 | 版本和历史批次冻结 | 保留台账、版本、审核资料，历史数据不进入新版SFT；**v1 全部产物已于 2026-10-15 归档**到 `archive/legacy_v1_20261015/`（34 项、逐文件核对），冻结身份升级为 (代次, 批次) |
| D6 | 冻结批次CLI拒收 | 保留门禁测试；训练侧补查归入D4 |
| F1、F2 | 默认v3、文档同步、测试分层 | 已完成；专家实际退出时再退役专属测试 |

### 停止投入的历史任务

| 原编号/范围 | 归档决定 |
|---|---|
| D2 | b2的56条不再为训练补审，保留错误案例作回归 |
| D5 | b1的145条审核导出保留；写回旧处置不是新版前置，仅历史分析需要时再做 |
| 旧三专家专属缺陷 | 极性、阈值、旧校准分箱、格式适用性、解释文案和旧融合参数不再优化；**实际退出后按退役关闭，不标为已修复**；退出前仅作带已知局限的基线 |
| 旧批次补生成/转换修补 | 不继续投入，不为提高通过率改写原始对话；历史分析保留事实 |

历史出处：claude_operation_log.md、plan.md历史档案、sft_data/BATCH_INVENTORY.md及人工审核JSON。

### 阶段 1 准备件（2026-10-15，均已就绪）

| 件 | 位置 | 说明 |
|---|---|---|
| 归档预检清单 | `docs/archive/ARCHIVE_INVENTORY.md` + `docs/archive/archive_inventory.json`（`scripts/archive_inventory.py` 生成，只读） | 46 项：路径/大小/文件数/摘要/git 跟踪/角色（runtime 不可盲搬）；移动后 `--verify` 复核 |
| 代次命名与冻结升级方案 | `docs/archive/NEW_GENERATION_NAMING.md` | (代次, 批次) 身份、`FROZEN.json` 升级、`GENERATIONS.json`、`PATH_MAP.json` 与 `resolve_path`、阶段 1 动作清单 |

## 4. 推进顺序与运行条件

新专家评测方案 → 独立评测与选择 → 旧专家退出及新校准 → 小批Agent验收（第1节一起验证）→ 人工审核 → 新版SFT。

- 本次分类不自动解除plan中新增专家/大批生成/SFT暂停，实施另行确认。
- 局部篡改/分割、更多策略集、大批生成和训练暂缓。
- F3改为运行条件：GPU任务获授权并确认设备可用后执行；历史No devices不代表此刻状态。本次未探测GPU。
- 不要求修好所有旧专家问题，也不以测试数量替代真实验收。

---

# 历史清单快照（2026-10-13，以下不再作为当前指令）

> 每一项只有三种状态：**已实现待验证**（代码在、测试在，真实模型下未验证）、
> **尚未修复**（已知缺陷，未动手）、**暂缓**（明确不做，等前一阶段结束）。
> 每项都写清**验收条件**——什么算完成。最后核对：2026-10-13。

## 近期只聚焦三件事

1. **证据忠实性**（账本 / 方向 / 观察）
2. **重复调用与停止记录**（状态行、口径、防循环）
3. **专家更换与重新校准**（新神经网络专家；jpeg/noise/frequency 退出）

局部篡改、更多策略集、SFT 生成**暂缓**，不与此并列推进。

---

## A. 证据忠实性

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| A1 | 账本（专家→字段→数值绑定、跨专家借用、字段错位、P(Real)/P(Fake) 互换、按类别容差、分句否定） | 已实现待验证 | 在**真实模型**下跑一批：虚构类缺陷能被打上且纠正后比例下降；A1 审计的 45 句在此口径下可复现 |
| A2 | 一次纠正 + `failed` 硬门禁（准入与转换双处拒收） | 已实现，**部分验证**：g7_b2 56 条中 2 条 failed 被门禁拒收 | 新批次 `failed` 率显著低于 2/56；被判 failed 的样本逐条人工确认确属缺陷 |
| A3 | 方向一致性（`direction_conflict` defect / `direction_overread` candidate） | 已实现待验证 | 真实数据上人工复核命中项：**误报 ≤ 1/10**；若有系统性漏报，记录并给出规则增量 |
| A4 | 观察描述（`Visual Observation:` / `Suspected Anomalies:`；不得编造看不见的痕迹） | **尚未修复**（协议已改，未跑真实模型） | 新批次的观察段含**具体可见特征**（人工抽查 20 条，≥15 条有实质描述）；不再出现 56/56 同一个模板句 |
| A5 | 转换器的模型原文保留（`model_reasoning_verbatim`）与整对话审计 | 已实现待验证；**时间顺序漏洞已修**（2026-10-13）：每轮只用**当轮可见**的证据判定，不再用最终证据为早期输出背书 | 新批次样本 100% 带原文标记；早期轮"引用尚未返回的测量"能被抓出（g7_b2 上实测抓到 2 例真缺陷：把 probe 的 0.9985 写成"0.0015 得分非常低"、把 P(Fake)=0 读成"AI 生成可能性 0.939"）；人工确认无系统性误报 |
| A6 | 观察段尺寸/来源（`resolution: None` 已修） | 已实现，**已验证**（56/56 显示真实尺寸与来源） | 保持：任何样本不得出现 `None`，未知写“未记录” |

## B. 重复调用与停止记录

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| B1 | 口径统一（`requests`/`executions`/`repeat_requests`，缺失字段显示"未记录"） | 已实现，**已验证**（103/62/41 与人工计数一致） | 任何报告不得再把缺失字段当 0；`skipped_duplicate_calls` 恒等于重复请求数 |
| B2 | 每轮状态行（已执行 + 关键字段 + 尚可调用） | 已实现，**待验证效果** | **对照实验**：同批次同变体，加状态行前后的"会话含重复请求比例"下降（目标 < 41/56 的一半） |
| B3 | 重复轮 = 无进展动作（防循环 + 徽章 + 筛查标记 + 不作示范） | 已实现待验证 | 审核时重复轮徽章与事实一一对应；新批次 `repeat_request_no_progress` 比例下降 |
| B4 | 单动作协议（一次调用或一次结案；论述块内标签不算请求；纠正说出真正错在哪） | 已实现待验证 | 新批次 `protocol_violations` 与 `format_failure` 比率；BigGAN q95 那类"标签写错位置"三次的会话不再出现 |
| B5 | 停滞语义（v3 按动作；v2 措辞如实） | 已实现，**已验证**（v2 措辞测试 + v3 动作签名测试） | 保持；若改回"无新证据"口径需写明理由 |

## C. 专家更换与重新校准

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| C1 | 冻结旧版本（v2 策略、旧校准表、b1/b2 批次、提示词哈希链） | **已完成**（2026-10-13）：`VERSIONS.json` + 台账 + 归档批次 + `reliability_table_v1.json`；全部历史批次标记「冻结 · 历史实验」 | 台账可读、旧批次复算命令可用 —— 已满足 |
| C2 | 新神经网络专家接入评测 | **离线评测已完成（2026-11-05）**：全局 PROBE 保留、SPAI 不接入；定位 TruFor 初步候选、IML 未选中。**2026-11-07**：TruFor 已接入可选双专家闭环 `probe+trufor`，人工验收 pending | 在 A 组拟合、B/C 组评估：分离度、跨生成器、跨格式；与 PROBE 单独对照；**替换后的默认工具箱能跑通一次完整会话** |
| C3 | jpeg/noise/frequency 退出工具箱 | **运行时已完成（2026-11-05）**：默认 `probe/npr/univfd`；旧三专家仅 replay；代码与旧测试未删除 | 退出前后同源配对对照：准确率不下降且成本下降；退出有书面理由；旧专家的测试组按 `docs/development/TESTING.md` 退役 |
| C4 | 每次专家/权重更换后的**重新校准** | 尚未修复（流程缺失） | 校准表身份（`schema`/`fitting_group`/`digest`）随新表更新；`VERSIONS.json` 记录；旧表归档 |
| C5 | **概率映射仍是池化分位分箱**（只有权重按格式） | **尚未修复**（如实标注为 `mapping_scope=pooled_quantile_bins`） | 逐格式概率映射在 A 组拟合、B 组评估，Brier/可靠性不劣于池化；否则明确不做并写原因 |

## D. 审核与数据卫生

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| D1 | 工作台浏览器存储按批次隔离（键 = 批次+指纹；进度/导出/导入各自归属） | 已实现，**待人工确认** | 打开 g7_b2 页面进度为 0/56；导出文件只含本批；跨批导入被拒 |
| D2 | g7_b2 的 56 条人工审核 | **暂缓 · 已被冻结取代**：该批与所有历史批次一样冻结为历史实验，**不再与 SFT 流程挂钩** | 若日后要复用：逐条写回处置，重点 3 条"probe=1.0 却判 Real/Uncertain"、2 条 failed、9 条弃权理由 |
| D3 | 历史批次能否用于训练 | **已解决（冻结）**：2026-10-13 用户决定，**过去的所有批次全部冻结为历史实验**；更换专家后生成新版的再进入训练准备 | 冻结件齐备（`VERSIONS.json` + 台账 + 归档批次）；任何历史批次不得进入 SFT，除非另立口径并写明 |
| D6 | **冻结只写在文档里**，训练入口不拒收 | **已实现**（2026-10-13）：`sft_data/FROZEN.json` 登记 g4_trial / g7_b1 / g7_b2；`apply_review`、`build_final_v2`、`generate_trajectories_g4` 三个写入入口读取并**直接退出**；分析用途需显式 `--allow-frozen`，产物标注 `frozen_batch_used=true` | 三个入口在冻结批次上均拒绝（含 CLI 子进程测试）；新批次 id 正常通过；台账的"冻结"与代码行为一致 |
| D5 | g7_b1 的 145 条审核导出存在但**未写回仓库**（`record_review --import` 未执行过该文件） | 已记录，暂不处理（该批已冻结） | 若需要写回：`python scripts/record_review.py --import sft_data/review/g7_b1/review_decisions_g7_b1.json --reviewer hj`，之后台账"写回 145" |
| D4 | "自动检查通过 ≠ 允许训练"的执行 | 已实现（门禁 + 台账声明）；**但当前没有可训练的批次**（全部冻结） | 门禁保持有效；下一个**新版专家生成**的批次才是第一份候选材料，其审核与准入按新口径写进台账 |

## E. 暂缓（明确不展开）

- 局部篡改定位、伪造区域分割；
- 更多策略集/更多臂的批量生成；
- SFT 生成与训练 —— **前置已变**：不再等历史批次审核（D2/D3 已冻结），而是等
  **C2 新专家 + C4 重新校准 + 新版批次的人工审核**；
- 逐格式**概率**校准（C5）在 C2/C4 之前不动。

## F. 运行与验证条件（与环境相关）

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| F1 | 默认策略 = 当前版本（v3） | **已完成**：`config.HALTING_POLICY` 默认 v3；历史复算显式 `FORENSIC_HALTING_POLICY=v2` | 文档与代码一致；任何会话记录 `policy_version` |
| F2 | 测试分层（core / module / full） | **已完成**：`scripts/run_tests.sh`、`pytest.ini` 标记、`docs/development/TESTING.md` | core ≤ 1 分钟且覆盖全部不变量；换专家后的退役清单已写明 |
| F3 | GPU 依赖项（A4 观察协议、B2 状态行效果、C2 新专家评测） | **被环境阻塞**：`nvidia-smi` 当前报 No devices | GPU 可见后按各项验收条件补跑；在此之前不得把这些标为已验证 |

---

## 收口后的推进顺序（用户给定）

冻结旧版本 → 理清入口与数据 → 收口关键缺陷 → 评测替代专家 → 重新校准 →
小批 Agent 验收 → SFT。

每一步的完成以本清单的**验收条件**为准，不以"测试通过"为准。

---

## G. §14.100 Base 合入后的待处理问题（2026-12-08）

当前 main 的深判 Base 为 `41cb7b67`（§14.100，总体 53/60、弃权 3）。
2026-12-08 快判已恢复 §14.84（`7dc5f54c`）并合入 main（§14.111）：
快判 52/60、弃权 2、真图误报 4/24。2026-12-09 的 200 图基线
（§14.112）进一步给出：快判 160/200、自主深判 156/200、固定深判
166/200；固定深判局部检出 50/60，但局部误报 42/140。以下 G1–G4
保留原编号；G5–G7 来自 §14.112。所有项留待后续提示/结案策略和
SFT 调整，本轮不合入后续 PROBE 投递改写。

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| G1 | 低 PROBE 的表述仍可能被当成总体 Real | 待处理 | 深判 §14.100 的 41587 等低 PROBE 样本仍会出现"低分支持真实"的读法；低档只能写减弱整图 AI 生成嫌疑、不建立 Real，同时要给出局部证据支持 Real 的正向路径。快判已恢复 §14.84 的旧措辞，不在此项范围内。 |
| G2 | 补测后仍报告局部未测量 | 待处理 | §14.108 有 9 条记录在 probe/trufor/pim 已测量后仍写"局部未测量/无局部工具测量/局部编辑未验证"；最终 report 必须与当轮 tool_status 一致，不得复用补测前的理由。 |
| G3 | 如何结合已返回的局部证据支持 Real | 待处理 | 低 PROBE + TruFor/PIM 已测且无强响应时，如何稳定写成局部 Not tampered 并支持总体 Real，而不是落到 Uncertain；§14.108 有 9 张原先判对的真图转为弃权。 |
| G4 | 快判恢复 §14.84 后的已知代价 | 已记录 | 快判 52/60、弃权 2，但真图误报从恢复前 1/24 回到 4/24，`41587 edited` 从 Fake 退回 Real；这是 §14.84 低 PROBE 旧措辞的已知代价，不是新代码缺陷。若后续要同时降低误报和弃权，应在投递/SFT 层处理，不回退本轮快判默认。 |
| G5 | AutoSplice 自主深判未采纳已返回的局部证据 | 待处理 | §14.112 的 20 张 AutoSplice 编辑图中，自主深判 correct 7、专家没测到 2、Agent 没调用 0、**模型没采纳 11**；多张已经调用了 TruFor/PIM 仍写成局部 Uncertain/Not tampered 或总体 Real/Uncertain。固定深判 correct 19/20，唯一剩余 `autosplice__41734__edited` 是两位专家都没有强证据。验收：同区 TruFor≥0.5 或 PIM 候选 IoU≥0.1 已返回时，局部 Tampered 采纳率提升且总体不降。 |
| G6 | 固定深判在 GenImage/MNW 未编辑图上的局部误报 | 待处理 | §14.112 固定深判局部误报 42/140，其中 GenImage 14/40、MNW 13/40（两组相加新增 26/80）；局部召回虽从 28/60 提到 50/60，但这两组没有编辑真值。验收：降低未编辑图的局部 Tampered 误报，不牺牲 AutoSplice/Columbia 的局部召回。 |
| G7 | EditBench 生成底图总体判定与水印误报 | 待处理 | §14.112 固定深判 EditBench 25/40，其中 14 张 generated original 判 Real、1 张 Uncertain；20 张生成原图有 10 张局部误报。部分样本带 `Imagen` / `Parti ImagenSR` 水印：`eb_gen_111_sawfish__original` 把水印高响应写成局部 Tampered，`eb_gen_073_dog__edited` 又把水印当作局部编辑的自然解释。验收：generated original 总体判 Fake；水印不作为局部 Tampered 证据，也不被用来否定真实局部编辑。 |

## H. §14.127 深判新 Base 60 图回归（2026-12-12）

`codex/deep-base-integration` 完成 60/60，0 runtime failures；总体 53/60、弃权 4、真图 FP 1/24、局部 T 8/18、局部 FP 3/42、IoU 0.3432、同时判对 32/60、调用 133。相对 main 总体持平，但同时判对、局部 T、IoU 均低；相对 §14.113.2 总体 +2，但同时判对 41→32、局部 T 11→8、IoU 0.433→0.343。**本轮不合入 main**，保留分支与产物。

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| H1 | AutoSplice 局部 Tampered 0/6 | 待处理 | 6 张编辑图全部未写 Tampered：44747/41587 有满足强档的 TruFor 候选（0.9030/0.8142、0.8768/0.7765），但被模型用“红熊猫毛发”“出租车自然结构”解释掉；67476（0.7504/0.4145 + PIM 0.8503/0.7905 同区）、55762（0.8539/0.5455）、63067（0.6049/0.5512）、51724 均落到 Uncertain/Not tampered。验收：同区强 TruFor≥0.75 且可靠性≥0.60 或 PIM≥0.90 已返回时，局部 Tampered 采纳率提升，且不把整图生成图误写成局部编辑。 |
| H2 | 局部召回与总体 IoU 下降 | 待处理 | 当前 T 8/18，整体 IoU 0.3432；但已采纳的 8 张 bbox 平均 IoU 0.7723，高于 main 0.7032 和 §14.113.2 0.7087。10 张编辑图缺失预测按 0 计入，拉低总 IoU。验收：保持已检出 bbox 质量，提升 T 覆盖到 ≥11/18，且 AutoSplice 至少恢复 2 张。 |
| H3 | 生成图局部 FP / 未编辑局部弃权 | 待处理 | GenImage 总体 12/12，但 836、Glide 写成局部 Tampered（真值无编辑掩码）；EditBench 026 original 也是局部 FP；GenImage/MNW 未编辑图局部 Uncertain 分别为 2/12、5/12。Glide 用 PIM-only c1（16.4% 全图、0.8376、无 reliability）在第 7 轮采纳，局部结案复核因 `model_turn_count >= MAX_MODEL_TURNS` 未触发。验收：PIM-only 无 reliability 且响应 <0.90 时不支持局部 Tampered；7 轮边界仍能执行强候选复核。 |
| H4 | 真图 FP 与新弃权 | 待处理 | 唯一真图 FP 为 `autosplice__67476__authentic`（Fake/Not tampered；TruFor score 0.4056，PIM 大区域 0.8503），§14.113.2 同样 Fake；`mnw__Real__DIV2K_valid_HR__0857` 从 main/§14.113.2 的 Real 退为 Uncertain。验收：真图 FP 不高于 1/24，低 PROBE + 局部无强同区响应时优先给出局部 Not tampered 和总体 Real，而不是弃权。 |
| H5 | 7 轮预算边界 | 待处理 | 5/60 样本用到 7 轮；MAX_MODEL_TURNS=6，LAST CHECK/局部结案复核条件使用 `< MAX_MODEL_TURNS`，第 7 轮只接受结案，不再触发复核。Glide 的局部 FP 由此漏掉。验收：预算边界仍能拒绝/复核不合法局部候选，或明确记录“预算耗尽未复核”并在指标中单列。 |
| H6 | 截断、格式重试与耗时 | 待处理 | 157,694 generated tokens；18 次截断、20 次格式重试；5 张 7 轮、13 张 6 轮；总耗时 8190.7 s（136.5 s/图），高于 main 6262.3 s 和 §14.113.2 8030.6 s。验收：在不降总体/局部的前提下降低截断和重试；合入前给出单图 P95。 |
| H7 | 最终一致性门本轮未被实际触发 | 已记录，待冲突样本覆盖 | 60/60 中 final conflicts 0、local downgrade 0、validation failed 0、corrected 0；所有 local Tampered 都与总体 Fake 一致。5 个定向测试覆盖纠正、拒绝工具、预算耗尽；但本轮没有生产冲突样本，不能以 0 失败推断纠正路径已在真实分布验证。 |
| H8 | 快判隔离与记录口径 | 已完成 / 已记录 | fast prompt 仍为 27,754 chars / `7d4bfa117fab7a84`，fast 的 artifact 路径和 crop anchor 保持 main；全量 `pytest -q` 1865 passed、6 skipped。batch1 启动早于 `cde5813c`，records 无 `suspicious_regions`，分析从 trace 读取；batch1 与 batch2 的 deep 运行代码分别为 `d0484039`、`0dd290dc`（后者只隔离 fast），`run_meta.git_commit` 是批次结束时 HEAD，不是启动版本。 |

## I. §14.128 路径/裁剪差异诊断（2026-12-13）

13 张差异诊断集（11 退化 + 2 改善）；A=历史 §14.113.2，B=当前 GPU + 历史代码/路径，C=当前代码 + 历史路径，D=当前 §14.127。结果：A 11/13、both 11/13、IoU 0.5365；B 与 A 13/13 完全一致；C 12/13 一致（仅 eb110 裁剪变化）；D both 2/13、IoU 0、局部 T 0。**§14.127 暂不合入 main**。

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| I1 | basename 路径文本不是无害格式变化 | 待处理 | D 相对 A 13/13 出现首次分歧；其中 12 张只改 `visual_artifacts` 路径，`artifact_layout` 和图片哈希/尺寸完全不变，仍造成 10 张退化、2 张改善；局部 T 3→0、同时判对 11→2、IoU 0.5365→0。验收：正式深判不再投递裸 basename；改为稳定、样本作用域的逻辑路径（如 `evidence/{sample_id}/{evidence_id}/{role}.png`），并在 13 图 A/B/C/D 口径复测后再跑 60 图。 |
| I2 | §14.124 候选裁剪在 eb110 改变有效证据 | 待处理 | `eb_gen_110_gecko__original` 历史裁剪 307×233、`inspection_region_source=model_bbox`；当前 1229×1107、`anomaly_region`，三张 panel sha256 全不同；局部 Not tampered→Uncertain。这是 C 相对 A 的唯一分歧（1/13）。验收：查清大区域/水印覆盖，考虑面积上限或回退历史裁剪语义；修正后 13 图复测，不把裁剪当已整体验证。 |
| I3 | 历史 GPU/软件环境未记录 | 已记录，无法回填 | §14.113.2 run_meta/full60.log 没有 GPU、driver、CUDA、torch、transformers 记录；只能确认 model revision、BF16、greedy、non-thinking、1024 tokens。当前环境为 RTX 4080 SUPER、driver 580.105.08、CUDA 12.4、torch 2.5.1+cu124、transformers 5.14.0、cuDNN 90100、attention `sdpa`。由于 B 在当前环境 13/13 精确复现 A，GPU/环境不是本轮差异主因；但历史值仍标记未知。后续 run_meta 必须记录完整环境。 |
| I4 | 同环境稳定性已验证 3/3 | 已完成 | C 重复 3 张（44747/67476/eb024 edited）：prompt/raw/局部证据 3/3 完全一致，说明当前 greedy 解码稳定；B 13/13 精确复现 A。不能把本轮路径效应归因于采样随机性。 |
| I5 | 最终一致性门在本诊断中未实际触发 | 已记录，待生产冲突覆盖 | C 在 12/13 与 A 完全一致，eb110 仅裁剪差异；13 张中没有 `local Tampered + overall != Fake` 的最终冲突，校验门未改写/失败。可保留为防护与可观测性，但不能以本诊断证明其纠正效果。 |

## J. §14.129 匿名证据路径与新深判 Base（2026-12-13）

匿名路径投递完成并通过审计；E60 为 51/60、both 36/60、局部 T 10/18、局部 FP 4/42、真图 FP 2/24、bbox/pixel IoU 0.3863/0.3466、131 调用、8869.4 s。相对 main/§14.127 总体 -2；相对 §14.113.2 both -5、局部 T -1、局部 FP +2。**本轮不合入 main，E 暂不作为新深判基线。**

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| J1 | 历史完整路径可能含类别/生成器信息 | 部分解决：当前匿名路径已审计；历史版本待逐版本审计 | 历史 full `visual_artifacts` 路径可能含 edited/original/authentic/spliced、生成器名、sample/session 名。受影响版本至少：§14.100 main（41cb7b67/86972a32）、§14.113.1（fd6ed26b）、§14.113.2（9787587f/77a48d68）、§14.113.4（e3131957）、§14.115/§14.120（b4b1a02e）、§14.127（basename；无 sample 名但路径形态仍影响输出）。待核查范围包括上述 60 图与 §14.112 的 200 图系列及其他 full visual_artifacts 深判运行。历史结果保留，不直接认定模型利用了标签；不能作为“无路径信息”的干净基线。 |
| J2 | 匿名路径 E/F 未达到新基线/合入门槛 | 已解决：F60 53/60 与 main/§14.127 持平，both36，建议作为新基线 | E60 51/60，低于 main/§14.127 53；both 36 高于 main 33/§14.127 32，但低于 §14.113.2 41；局部 T 10 低于 §14.113.2 11，局部 FP 4 高于 2；真图 FP 2（67476 authentic 延续、sub04 authentic 新增）。验收：先修 J3–J5，再以匿名路径重跑 60；总体 ≥main/§14.127、both 明显高于 36、局部 T≥11、局部 FP≤2 后才讨论新基线和 main 合并。 |
| J3 | 1024-token 格式耗尽导致 local=null | 已解决（§14.130：两张均合法，F60 0 format exhausted） | `autosplice__51724__authentic`：9 次格式重试、9 次截断、684.5 s，最终 Uncertain/local null；`eb_gen_045_letter_style_outdoor__edited`：4/3、411.7 s，Uncertain/null。两者均按 Uncertain 计入指标；`failures.json` 为 0，但最终无 parseable conclusion。验收：降低截断/重试，或更早触发结案兜底；生产管线不得返回 local=null。 |
| J4 | 真图 FP 新增 | 待处理 | E 的真图 FP 为 67476 authentic（Fake/Uncertain，TruFor 0.4056 + PIM 大区域 0.8503）和 Columbia sub04 authentic（Fake/Tampered；A/C Real/Not，D Real/Uncertain）。验收：真图 FP ≤1/24，且匿名路径不产生新的整图或局部误报。 |
| J5 | AutoSplice 局部采纳仍差 | 待处理 | E 局部 T 仅 1/6（67476 edited）；44747（TruFor 0.9030/0.8142）、41587（0.8768/0.7765）、55762（0.8539/0.5455）、63067、51724 均未采纳/未检出；41587/sub15 总体仍 Real。验收：同区强 TruFor 已返回时局部 T 采纳率提升；区分定位问题、模型解释问题和结案问题。 |
| J6 | 最终一致性门在生产冲突上仍未验证 | 仍待处理（F60 冲突 0，门未触发） | E60 的 local T 均与 overall Fake 一致，未出现 `local Tampered + overall != Fake` 的最终冲突；校验门未改写/失败。定向测试覆盖纠正/拒绝工具/预算耗尽，但不能把本轮 0 失败当作真实分布验证。 |
| J7 | 匿名路径审计通过 | 已完成 | E60 131 个 evidence token、133 条可见路径，133/133 匿名、0 泄漏命中；prompt_text 无 sample_id/source_id、traces/evidence、session、.jpg、dataset 命中；`artifact_display_map` 保留 actual/visible。快判仍保留完整路径，fast prompt 未变。 |

## K. §14.130 结案协议与 2048 token（2026-12-14）

最终 F60：**53/60**、弃权 3、真图 FP 2/24、Fake 33/36、局部 T 9/18、局部 FP 4/42、both 36/60、bbox/pixel IoU 0.354/0.3169、126 调用、7509.5 s；0 runtime failures、0 format exhausted。**建议确立为正式深判基线，并建议合并 main（本轮不合并，等待用户确认/推送）。**

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| K1 | 末轮结案格式契约冲突 | **已解决** | Parser normal/final；final 接受 reasoning+verdict 或结构完整裸 verdict，拒绝工具调用；final 重试只要求重写裁决。两张原失败样本合法，F60 0 format exhausted。 |
| K2 | 1024 token 截断/重试 | **已解决（主要）** | E→F 截断 28→4、重试 29→7、exhausted 2→0；剩余 4 次截断在普通决策轮（0824/0857/026 edited/016 edited），均重试后合法，无 local=null。 |
| K3 | 两张原失败样本恢复正常结案 | **已完成** | 51724 auth：Uncertain/Uncertain，trufor,pim，6 轮，0/0，240.3 s；045 edited：Fake/Uncertain，probe,trufor，5 轮，0/0，180.2 s。均未重复已测专家；045 状态矛盾修正。 |
| K4 | F 是否适合作为正式深判基线 | **已解决（建议作为新基线）** | F60 53/60 = main/§14.127，both 36 > main33/§14.127 32，局部 FP 4 < main6，IoU 更高，调用 126 <157/133，匿名路径安全且 0 format exhausted。相对 §14.113.2 仍 both 41→36、局部 T 11→9。建议合入 main；本轮未执行。 |
| K5 | AutoSplice 局部采纳 | 仍待处理 | F 局部 T 仅 1/6（67476 edited）；44747/41587/55762/63067/51724 未采纳或未检出。 |
| K6 | 真图 FP | 仍待处理 | F 真图 FP 2：67476 authentic（Fake/Uncertain）、Columbia sub04 authentic（Fake/Tampered）；验收 ≤1/24。 |
| K7 | 026 edited 局部变化 | 仍待处理 | 026 edited E Tampered → F Uncertain（局部 T -1，总体仍对）；Glide 已通过收紧误判检查恢复 Fake/Tampered。 |
| K8 | 最终一致性门仍未在生产冲突上验证 | 仍待处理 | F60 冲突 0、`verdict_validation_failed` 0；门没有实际改写。 |
| K9 | 已测工具被写成未测量 | **已解决（收紧检测）** | 直接“局部编辑未测量/尚未测量”触发复核；`PIM 尚未测量` 不再误判为已测 TruFor 缺失；F60 审计命中 0，045 报告修正。 |

### K.10 原编号状态总表

| 编号 | 状态 | 最新依据 |
|---|---|---|
| H1 AutoSplice 局部 T 0/6 | 仍待处理 | F60 1/6（仅 67476） |
| H2 局部召回/IoU | 部分解决 | F60 T9、bbox .354、pixel .3169；低于 §14.113.2 T11/.4331 |
| H3 生成图局部 FP/未编辑弃权 | 部分解决 | F60 GenImage 局部 FP 2、MNW 0；未编辑局部对 28/42 |
| H4 真图 FP/新弃权 | 部分解决 | F60 真图 FP 2；0857 已改对，67476/sub04 仍在 |
| H5 7 轮预算边界 | 部分解决 | final 协议不再让结案重试请求工具；Glide 仍 7 轮 |
| H6 截断/格式重试 | 已解决（主要） | 28→4 截断、29→7 重试、2→0 exhausted；剩余 4 次普通轮 |
| H7 最终一致性门未触发 | 仍待处理 | F60 冲突 0，门未改写 |
| H8 快判隔离/记录口径 | 已完成 | fast 1024/full paths；全量测试通过 |
| I1 basename 信息路径 | 已解决（当前管线） | E/F 匿名路径审计 129/129，0 命中 |
| I2 eb110 裁剪变化 | 仍待处理 | F eb110 Not；C/D Uncertain；需单独裁剪复核 |
| I3 历史环境未知 | 部分解决 | B 精确复现 A；历史 GPU 版本仍未知 |
| I4 同环境稳定性 | 已完成 | C 重复 3/3 精确一致 |
| I5 最终门未实际触发 | 仍待处理 | 同 H7 |
| J1 历史路径泄露 | 部分解决 | 当前匿名路径已审计；历史版本待逐版本审计 |
| J2 匿名路径未达基线 | 已解决 | F60 53/60，both36，建议作为新基线 |
| J3 格式耗尽/local null | 已解决 | K3：两张合法，F60 0 exhausted |
| J4 真图 FP | 仍待处理 | F 2/24 |
| J5 AutoSplice 采纳 | 仍待处理 | F 1/6 |
| J6 最终门未验证 | 仍待处理 | F 冲突 0 |
| J7 匿名路径审计 | 已完成 | 129/129、0 命中 |
| K1 末轮格式冲突 | 已解决 | 0 format exhausted；两张合法 |
| K2 截断/重试 | 已解决（主要） | 28→4、29→7、2→0 |
| K3 两张失败样本 | 已完成 | 51724 Uncertain/Uncertain；045 Fake/Uncertain |
| K4 F 正式基线 | 已解决（建议作为基线） | 53/60、both36、T9、FP4、126 调用 |
| K5 AutoSplice 局部 T | 仍待处理 | 1/6 |
| K6 真图 FP | 仍待处理 | 2/24 |
| K7 026 局部 T 丢失 | 仍待处理 | 026 T→Uncertain；Glide 已恢复 |
| K8 一致性门未触发 | 仍待处理 | 0 冲突 |
| K9 已测工具误写 | 已解决（收紧检测） | 045 修正，F60 0 命中 |

## L. §14.134 正式双模式基线合并后的完整问题清单（2026-12-14）

> 注：§14.136 实验分支（`codex/deep-review-preserve-coverage`）的结果与按原编号更新的完整问题状态见本文末尾 **§N**；本节保留 §14.134 时点记录。

本节按 §14.130 深判正式 Base、§14.133 快判正式 Base、§14.131 历史复盘及 §14.132/§14.134 合并结果重新整理当前问题清单。**G–K 与更早的 H/I/J/K、A–F 条目原样保留为历史记录**；同类问题在此合并映射，不重复开新编号，原编号仍可追溯。§14.134 已将 `codex/fast-anonymous-evidence`（`0c9d982c`）合并入 main（合并提交 `f7cf5855`），确立 §14.133 为正式快判基线、§14.130 为正式深判基线。完整实验依据见 [`EXPERIMENT_REVIEW.md`](EXPERIMENT_REVIEW.md)、`plan.md` §14.130–§14.134、`sft_data/fast_anonymous_14133_20261214/analysis/report.md`。

### L.1 状态总览

| 编号/映射 | 问题 | 状态 | 原编号/依据 |
|---|---|---|---|
| L-A1 | 深判/快判匿名证据路径与真实/显示路径映射 | **已解决（deep + fast，均通过 60 图回归；§14.134 合入 main）** | J7、I1、§14.129/§14.130、§14.133/§14.134；deep F60 129/129 匿名 0 泄漏；fast §14.133 85/85 匿名 0 泄漏；合并提交 `f7cf5855` |
| L-A2 | 稳定候选 ID、候选归属与同区证据引用 | **已解决（工程修复）** | §14.55、§14.113.1、§14.113.2；F60 候选/归属/同区引用记录完整 |
| L-A3 | 最终标签一致性校验，不静默修改模型裁决 | **已解决（工程修复）** | §14.121、§14.130；F60 最终冲突 0、`verdict_validation_failed` 0；真实冲突纠正路径仍见 L-E1 |
| L-A4 | normal/final 协议分离及末轮格式冲突 | **已解决（工程修复）** | K1、K3、J3；F60 format exhausted 0，51724 authentic / 045 edited 合法 |
| L-A5 | 已测工具被错误描述为未测量 | **已解决（工程审计修复，本轮未复现）** | K9、G2；F60 最终审计 0 命中；正则仅作文本审计 |
| L-P1 | 快判路径匿名化 | **已解决（§14.133 通过 60 图回归；§14.134 合入 main）** | 新 L4-1；§14.133 60 图旧 29/60 样本 85 次完整路径、14 显式类别词 → 新 85/85 匿名 0 泄漏；fast 53/60、FP3/24、Fake33/36、弃权2、调用92；历史 200 图 106/46 仅旧记录风险，未重跑 |
| L-P2 | 深判复核动作权限冲突、强候选采纳与降级审计 | **待处理** | 新 L4-2；F60 四实例（MNW 0808、Columbia 15 authentic、EditBench 016 original、024 original） |
| L-P3 | 普通决策轮截断/格式重试与重复提示风险 | **部分解决/待处理** | K2、H6；deep F60 4 次截断/7 次重试、0 exhausted；fast §14.133 1 次截断（0824 重试后合法）/13 次重试 |
| L-P4 | AutoSplice 检出不足（深判局部 1/6；快判总体 8/12） | **待处理** | G5、H1、J5、K5；§14.130 deep 局部 T 1/6；§14.133 fast 8/12（2 弃权+2 判错，real_photo 2 FP/1 弃权） |
| L-P5 | 强候选采纳、证据降级及中低可靠性判断不稳定 | **待处理** | 新 L4-5；H2、K7、41587/55762/026e 等；deep §14.130 41587/55762 强候选被自然解释降级 |
| L-P6 | PIM 主动复核不足 | **待处理** | 新 L4-6；deep F60 PIM 9 次、首调 0、复核不足；§14.133 fast 实际 PIM 12 次但局部首调 3 张
| L-P7 | 局部误报 4/42、深判真图 FP 2/24、快判真图 FP 3/24 | **待处理** | G6/G7、H3/H4、J4、K6；deep §14.130 局部 FP（SD15、026 original、Glide、Columbia 04 authentic）与真图 FP 67476/Columbia 04；fast §14.133 真图 FP MNW 0857、AutoSplice 44747/67476 |
| L-P8 | 深判提示词/状态反馈冗长、规则重复（重复提示） | **待处理** | 新 L4-8；当前 deep prompt 41,654 chars vs §14.115 15,545；coverage/closing/candidate/local_closing 事件重复 |
| L-P9 | synthesis 尚未独立生成；SFT 轨迹未适配最新 Base | **待处理** | 新 L4-9；§14.126 基于 §14.115，未训练 |
| L-E1 | 最终一致性门在真实冲突样本上的纠正路径未验证 | **待实验验证** | H7、I5、J6、K8；F60 冲突 0 |
| L-E2 | eb110 候选裁剪差异 | **待实验验证** | I2；F eb110 与 C/D 不同，需单独裁剪复核 |
| L-E3 | 历史完整路径/历史版本审计与独立评测需求 | **部分解决** | J1；当前 main 的 deep+fast 均已匿名，但历史 §14.100/§14.113.x/§14.115/§14.127 与 200 图旧记录仍为 full/basename；历史 200 图快判 106 张完整路径/46 类别信息保留为旧风险，需后续独立评测/逐版本审查 |
| L-E4 | 200 图规模泛化与独立留出评测 | **待实验验证** | §14.112 旧 full-path 基线（fast160/deep156/fixed166）；历史 200 图快判 106/46 路径风险未重跑；正式 60 图快/深基线已匿名，但 200 图与独立留出评测仍需后续开展 |
| L-E5 | 历史 GPU/软件环境未记录 | **已记录，部分解决** | I3；后续 run_meta 必须记录完整环境 |

### L.2 已解决或已完成工程修复

- **深判/快判匿名证据路径及真实/显示路径映射（L-A1、L-P1）**：`state_machine/evidence_tokenizer.py` 的统一匿名 helper（`visible_artifact_path/Names`、`_visible_artifacts_with_map`）对 deep 与 fast 的本地/通用 artifact 投递均只输出 `evidence/{E-id}/{role}.png`，内部 `artifact_artifacts`/`artifact_display_map` 保存 actual↔visible 映射；`controller.py` 对两种模式都创建 `artifact_display_map`，实际读图仍走内部 `artifact_rels`。deep §14.130 F60：126 evidence tokens、129/129 匿名、0 泄漏；fast §14.133：旧 29/60 样本 85 次完整路径（含 session、14 显式类别词、14 生成器/数据集词）→ 新 29/60、85/85 匿名、0 泄漏；31 张仅 PROBE 无局部图样本无路径。evidence_id/顺序/`artifact_layout`/证据内容/裁剪/fast prompt（27,754 chars、`7d4bfa117fab7a84`）与 §14.84 legacy 开关保持不变；双模式候选合同隔离（fast 无 `own_evidence`，deep 保留）。**§14.133 已随 §14.134 合入 main（合并提交 `f7cf5855`，原分支 `codex/fast-anonymous-evidence` 保留于 `0c9d982c`）。** 验收：`tests/test_fast_anonymous_evidence.py` 3 项、`test_deepbase_integration.py`/`test_legacy_fast_policy.py` 等全量回归通过；历史 200 图快判 106/46 完整路径/类别信息仍为旧记录，不因本次合并回溯消失，保留后续独立评测/逐版本审计需求；不得回退完整/basename 路径。
- **稳定候选 ID、候选归属与同区证据引用（L-A2）**：`candidate_regions.py` 稳定候选 ID、`evidence_tokenizer.py` own/other 归属与响应/可靠性分档、`controller.py` `_deep_local_evidence_note`/同区引用检查在 F60 中持续生效（trace 可审计；未再把其他专家候选归为当前专家）。验收：跨专家/多区域样本的候选 ID 与 evidence_id 一致，不能声称无实际交叠的同区共同支持。
- **最终标签一致性校验，不静默修改模型裁决（L-A3）**：`controller.py` 最终门独立于 LAST CHECK，有预算只让模型重写、拒绝工具调用；预算耗尽记录失败并保留原标签。F60 最终 local T+overall 非 Fake 冲突 0、`verdict_validation_failed` 0；§14.115 曾有 3 个冲突，§14.129 有两个格式耗尽。验收：保留代码与定向测试；注意它只拦截门前冲突，不能阻止模型在门前把强候选降级（见 L-E1/L-P2）。
- **normal/final 协议分离及末轮格式冲突（L-A4）**：`utils/parser.py` `protocol_mode` normal/final、`mllm/qwen_client.py` final-only 重试、`controller.py::_request_conclusion`、`main.py` deep 2048 已合入；F60 截断 28→4、重试 29→7、format exhausted 2→0；原失败样本 51724 authentic 为 Uncertain/Uncertain、045 edited 为 Fake/Uncertain。验收：`tests/test_final_protocol_14_130.py` 随 main 保留，final 轮不得再邀请工具。
- **已测工具被错误描述为未测量（L-A5）**：`_local_tool_reported_missing`/`_LOCAL_MISSING_GENERIC` 收紧后 F60 最终审计命中 0，045 报告修正为“局部编辑已测量（TruFor），但证据不足”；`PIM 尚未测量` 不误判为已测 TruFor 缺失。验收：继续保持该回归；这是文本审计修复，不把正则通过当作语义正确。
- **其他已完成/已记录工程事项**：stable candidate ID 回归、同区引用、last-check 去重、解析器 JSON 字符串内标签修复、fast §14.84 legacy 隔离（F prompt 27,754/`7d4bfa117fab7a84`，deep 41,654/`c5236351e347a021`）、匿名路径审计、F60 0 runtime/0 exhausted。对应历史编号 H8、I4、J2、J7、K4、K9 的详细记录见下文。

### L.3 部分解决

| 编号 | 问题 | 现状与残余 | 后续方向 |
|---|---|---|---|
| L-P3 | 普通决策轮截断/格式重试 | deep F60 仍有 4 次截断、7 次重试（0824/0857/026 edited/016 edited 普通轮，均重试后合法；0 exhausted）；fast §14.133 有 1 次截断（MNW 0824 第 2 轮 1024 tokens invalid，重试后合法且判对）、13 次重试（13 样本） | 分析具体提示/输出长度与复述点，结合 L-P8 精简提示、检查 final/normal 切换时机；不得降低预算或静默吞错 |
| L-E3 | 历史完整路径/旧版本审计 | 当前 main 的 deep §14.130 与 fast §14.133 均已匿名并 60 图验收；历史 §14.100/§14.113.x/§14.115/§14.127 与 200 图旧记录仍为 full path/basename/旧路径（历史 200 快判 106/46 风险保留），不能当无路径干净基线 | 保留历史成绩作参考；200 图/独立留出与重点假设做匿名路径复跑；逐版本记录路径形态；不直接认定模型利用了标签 |
| L-E5 | 历史环境记录缺失 | §14.113.2/§14.111 等 run_meta 无完整 GPU/driver/torch/transformers；§14.133 新 run_meta 已记录 RTX4080 SUPER、torch2.5.1+cu124、transformers5.14.0、cuDNN90100、Python3.12.3 等；旧 §14.111 历史环境仍未知（plan 记 RTX4090），新旧耗时 1242.3→1741.4 s 含硬件/环境差异 | 后续 run_meta 继续统一记录完整环境；不伪造历史字段；若需拆分路径/硬件因果，须同环境重跑旧路径基线（§14.133 未做） |
| 旧 G1/G3 | 低 PROBE / 局部证据支持 Real | §14.130 仍存在低 PROBE（如 41587 等）与 Real/Not 边界摇摆；F60 真图正确率仍受 2 张真图 FP 影响 | 与 L-P5、L-P7 合并分析；低 PROBE 只作减弱生成嫌疑，不单独建立 Real；需 SFT/校准而非继续加绝对措辞 |

### L.4 待处理（按原编号；L-P1 已解决并合入 main）

1. **深判复核动作权限冲突（L-P2）**：当前 controller 已通过 `review_notes` 合并同一份裁决的多项复核意见，但 `status_rewrite_pending` 可能使下一轮进入 final 模式，同时 `candidate_exclusion` 等复核提示仍允许补测，导致提示词与 Parser 的动作权限不一致。§14.130 已发现 **MNW 0808、Columbia 15 authentic、EditBench 016 original、024 original** 四个真实案例。后续方向：根据全部复核意见统一确定本轮允许的动作（统一为 normal 可补测或统一 final 只重写裁决，不能在 final 轮发出允许工具调用的提示）；增加强候选采纳与**无证据降级审计**（先记录/反馈，不静默改标签）；与 L-P3/L-P8 合并验收。本轮未修复。
2. **普通决策轮截断/格式重试（L-P3）**：deep F60 数字 4/7/0；fast §14.133 1 次截断/13 次重试（1 次截断在 MNW 0824 普通轮重试后合法）。需定位 0824、0857、026 edited、016 edited 等输出触发点，与提示精简/状态反馈合并减少重复退出与超长输出；不得将截断样本静默当正确或丢弃。
3. **AutoSplice 检出不足（L-P4）**：deep §14.130 局部 T 仅 1/6（67476 edited；44747/41587/55762/63067/51724 未采纳/定位/检出）；fast §14.133 总体 8/12（real_photo 3/6：1 弃权 2 FP；real_base_edit 5/6：1 弃权）。专家定位与模型证据采纳需分开分析；优先构建候选级对照表、反例审计和 SFT 配对数据。
4. **强候选采纳、证据降级及中低可靠性证据判断不稳定（L-P5）**：deep F60 中 41587/55762 强 TruFor 候选被模型解释为自然内容而判 Not tampered（41587 总体 Real），026 edited 在强档软复核后 Tampered→Uncertain；同时 67476/024 edited/081/016 等中档真 T 在警告后仍保留，软复核行为不一致（6 张保留、1 张降级、部分忽略）。fast §14.133 仍出现 41587 edited Real→Uncertain、51724 authentic 判对→Uncertain 等不稳定。后续方向：将“强档阈值/硬软门”做成可校准开关，先做候选级离线表评估 T/FP 权衡；增加降级审计；用 SFT 训练反证边界，不继续堆叠无约束提示。
5. **PIM 主动复核不足（L-P6）**：deep §14.130 共调用 PIM **9 次**，首调 0 次，主要集中在 TruFor 后复核；Glide PIM-only .838 被误采纳成局部 FP，部分中低可靠样本未触发 PIM。fast §14.133 实际 PIM 12 次、局部优先首调 3 张（PIM-only 3/3 判对）。后续方向：按 §14.125 可靠性感知触发条件重测（匿名路径/2048 下），明确 PIM-only 需更强证据（当前软阈值 ≥.90），统计正向改判、FP 与定位变化；不要强制所有样本调 PIM。
6. **误报问题（L-P7）**：deep §14.130 局部 FP 4/42（SD15 836、026 original、Glide 00035、Columbia 04 authentic）、真图总体 FP 2/24（67476 authentic、Columbia 04 authentic）；fast §14.133 真图 FP 3/24（MNW 0857、AutoSplice 44747/67476 authentic）与 Fake 漏检 3/36（41587 edited、Columbia canonxt15 edited、EditBench eb_gen016 original）。后续方向：水印/镜面反射/自然结构反证检查、候选锚定与 PIM-only 约束、SFT 正反配对；验收目标 `deep 局部 FP ≤2/42`、`deep 真图 FP ≤1/24`（fast 另按快判基线跟踪）且不牺牲 both/局部 T。
7. **深判提示词及状态反馈偏冗长、规则重复（L-P8）**：当前 deep prompt 41,654 chars，显著长于 §14.115 的 15,545；`_state_note`、`_deep_local_evidence_note`、多路 coverage/closing/candidate/local_closing 提示重复复述 PROBE/局部/水印/强档语义。后续方向：选择性借鉴 §14.115 的紧凑提示、双调查目标、状态概览与合并 `closure_review`，先在匿名路径 13/16 图验证不降覆盖、再跑 60；不要重蹈 §14.114 局部召回塌缩。
8. **synthesis 尚未独立生成；SFT 候选未适配最新 Base（L-P9）**：当前 `synthesis` 只是 verdict 内文本，未做独立 synthesis 轮；§14.126 的 60 条 SFT 轨迹/审核工作台基于 §14.115（15,545 提示）与旧路径/协议，未按 §14.130/§14.133 匿名路径、final/2048、最终门、候选锚定与当前工具状态重做，也未训练 LoRA。后续方向：先冻结现有 §14.130/§14.133 双模式基线，重生成/审核 60 条（补同证据正反配对，监督完整决策轮），再做 LoRA 训练和独立留出对照；独立 synthesis 作为可选报告轮，不回流修改 verdict。

### L.5 待实验验证

- **L-E1 最终一致性门真实冲突纠正路径（H7/I5/J6/K8）**：F60 冲突 0、`verdict_validation_failed` 0，门未在生产分布触发；定向单测覆盖纠正/拒绝工具/预算耗尽，但不能以 0 冲突证明纠正行为已验证。后续用真实冲突样本（或人工构造合规冲突 feedback 固定前缀）验证重写后仍保留/纠正标签及不增调用。
- **L-E2 eb110 裁剪差异（I2）**：§14.128 C/D 中 eb110 因裁剪从 307×233→1229×1107 导致 Not→Uncertain；F60 eb110 为 Not tampered，尚未解释不同路径/预算/运行下差异。后续独立裁剪复核（面积上限/回退历史语义或记录候选锚定规则），不把候选裁剪视为全场景已稳定。
- **L-E4 200 图规模泛化与独立留出评测**：§14.112 200 图三组基线为旧 full-path/旧 Base 记录（fast 160/200、deep 156/200、fixed 166/200），历史 200 图快判 106 张完整路径、46 张含类别信息仍属旧记录风险；§14.130/§14.133 正式 Base 尚未在 200 图重跑。后续做正式双模式 Base 全面对照与独立留出综合评测，保持样本/路径/配置冻结，并按需求逐版本审计历史路径。

### L.6 后续实施顺序（仅记录，本轮不做）

1. ~~快判匿名证据路径修复及 60 图回归~~ **§14.133 已完成并通过 §14.134 合入 main（合并提交 `f7cf5855`）**。
2. 统一深判结案复核的动作权限；增加强候选采纳与无证据降级审计（先可观测/开关，不改默认标签）。
3. 选择性借鉴 §14.115 紧凑提示和状态概览（匿名路径 13/16 图先验，再 60 图）。
4. 独立生成 synthesis（可选报告轮，不回流改裁决）。
5. 正式 Base 全面对照（含 200 图规模）。
6. 更新 §14.126 的 60 条 SFT 候选轨迹和审核工作台（按 §14.130 匿名路径/final/2048/当前工具状态重做并补反例）。
7. LoRA SFT 训练及对照（完整决策轮监督、源图隔离 holdout，不默认启用）。
8. 独立留出数据综合评测。


## M. §14.133 快判匿名路径回归后的更新（2026-12-14，已随 §14.134 合入 main）

本节记录 `codex/fast-anonymous-evidence` 的 fast 匿名路径修复、原 60 图回归与残余问题；该分支已在 §14.134 合并入 main；完整数据/报告见 `sft_data/fast_anonymous_14133_20261214/analysis/{report.md,conclusion.md,per_image.md,changes.md}` 与 `plan.md` §14.133。

### M.1 已完成/已解决（已合入 main）

| 编号 | 项目 | 状态 | 结果与依据 |
|---|---|---|---|
| M-1 | fast 匿名证据路径与真实/显示映射 | **已完成并通过 §14.134 合入 main（`27a5afff`；合并提交 `f7cf5855`）** | 复用 §14.129 helper；旧 full path 29/60 样本 85 次 +14 显式类别词 → 新 29/60、85/85 匿名、0 泄漏；31 仅 PROBE 样本无路径；deep 匿名/候选合同/裁剪/读取不变 |
| M-2 | fast 配置/提示保持 §14.84 legacy | **已验证** | 两批 run_meta：fast、probe/trufor/pim、first_look/fast_first_look/fast_real_guard/last_check/candidate_exclusion 全 false、max_new_tokens 1024、BF16/greedy/non-thinking、prompt 27,754/`7d4bfa117fab7a84`；模型 revision `0c351dd0`、cache baseline60 相同 |
| M-3 | 原 60 图回归 | **已完成** | 60/60、0 failure；53/60 (88.33%)、判错5/弃权2；Real 20/24、真图 FP 3/24、Fake 33/36（Fake→Real2、Fake→Uncertain1）；四类别 real_photo 20/24、pure_ai 17/18、real_base_edit 10/12、ai_base_edit 6/6；五数据集 GenImage12/12、MNW11/12、AutoSplice8/12、Columbia11/12、EditBench11/12 |
| M-4 | 与旧 §14.111 差异审计 | **已完成** | 52→53、FP4→3、Fake33=33、弃权2=2、调用93→92、单/双/三36/15/9→37/14/9；10 张变化样本首次输出分歧 call0×9/call1×1（eb70b946），该 prompt 新旧逐字/sha 相同且路径 token=0/0；不能归因匿名路径，不把历史正确率直接归因标签泄漏 |
| M-5 | 证据/合同回归测试 | **已通过（合入 main 后复跑）** | 新增 `tests/test_fast_anonymous_evidence.py` 3 项；定向 126 + 9 passed；全量 `pytest -q` **1879 passed, 6 skipped**（见 plan/oplog） |

### M.2 残余问题（后续处理）

- **M-R1 fast 判定残余**：真图 FP 3/24（MNW 0857、AutoSplice 44747/67476 authentic）；Fake 漏检 3/36（AutoSplice 41587 edited Uncertain、Columbia canonxt 15 edited Real、EditBench eb_gen_016 original Real）；AutoSplice 8/12 最弱。属 fast 策略/模型既有问题，不在 §14.133 路径修复范围，未改 fast 策略。
- **M-R2 fast 截断/重试**：新版 1 次截断（MNW 0824 第 2 轮 attempt0 1024 tokens invalid，重试后合法且判对 Real）、13 次格式重试（13 样本）；历史无 generation_stats 不可比较，保留审计字段，不改预算。
- **M-R3 耗时/环境差异**：新版 1741.4 s（均29.02）vs 旧 1242.3 s（均20.71），+499.1 s/+40.2%；新 RTX4080 SUPER 32,760 MiB / torch2.5.1+cu124 / transformers5.14.0 / cuDNN90100 / Python3.12.3；旧 RTX4090（plan）且软件环境未记录；不能归因路径；未做同环境旧路径 A/B，若需精确拆分硬件/软件/路径需后续同环境重跑旧路径基线。
- **M-R4 历史路径与合并状态**：§14.134 已将 `codex/fast-anonymous-evidence`（`0c9d982c`）以 `--no-ff` 合入 main（合并提交 `f7cf5855`，原实验分支保留），main 当前正式快判为 §14.133 匿名路径、深判为 §14.130 匿名路径。历史 200 图快判 106/46 暴露面、历史 deep/fixed 路径记录均未重跑（保留作后续独立评测/逐版本审查需求）；§14.110 fixed deep trace 60/60 样本 180 条完整路径，metadata.model_calls 无 prompt_text 不能做同口径审计。不得把历史正确率直接归因标签泄漏。
- **M-R5 文档口径**：历史 §14.111 文字写首调 probe55/pim2/trufor3，但 `cbb2524b` 原始 records 为 probe55/trufor2/pim3（单专家 probe31/trufor2/pim3；总调用一致）；本 §14.133 分析与报告统一以原始 records 为准，后续引用旧文档时须注明差异。
- **M-R6 未开展项**：§14.133 未改 deep controller/复核权限、未跑 200 图、未做 synthesis/SFT/其他策略实验；§14.134 仅完成合并与文档更新，上述项目继续暂不开展。

> 历史编号与更早解决记录仍见上文 §A–§F、§G–§K；本节只汇总当前正式基线后仍需关注的事项。


## N. §14.136 深判复核权限修复与调查行为保持后的完整问题清单（2026-12-15，实验分支，未合 main）

本节按原编号（L-A1…L-E5）完整更新 §14.136 实验分支（`codex/deep-review-preserve-coverage`，自 `origin/main` `0fe9de2d`；运行提交 `989a0556`）后的状态。该分支选择性迁入 §14.135 统一复核权限与只读审计，保留 main 覆盖判断/文案/系统提示/阈值/工具策略；未改快判、未精简深判提示、未调阈值/专家策略/预算、未做独立 synthesis/SFT/200图、未合并 main。完整依据见 `sft_data/deep_review_preserve_coverage_14136_20261215/analysis/{report.md,conclusion.md,valid12_comparison.md,review_permission_audit.md,prompt_text_audit.md,candidate_adoption_audit.md,edited_miss_causes.md,unedited_fp_sources.md}`、`plan.md` §14.136、`EXPERIMENT_REVIEW.md` §8（§14.136）。

### N.1 状态总览（原编号完整清单）

| 编号 | 问题 | §14.136 后状态 | 本轮依据/结果 |
|---|---|---|---|
| L-A1 | 深判/快判匿名证据路径与真实/显示路径映射 | **已解决（工程，main 沿用）** | C 配置/提示/匿名路径沿用；60 图未改路径机制；fast 未改（§14.133 85/85 匿名） |
| L-A2 | 稳定候选 ID、候选归属与同区证据引用 | **已解决（工程，main 沿用）** | 候选审计 164 候选/58 样本完整记录 candidate_id/bbox/evidence/per_source/同区支持；原候选合同未改 |
| L-A3 | 最终标签一致性校验，不静默修改模型裁决 | **已解决（工程）；最终门独立运行** | C 60 图最终标签冲突 0、`verdict_validation_non_pass` 0、最终门降级 0；控制器不改标签；L-E1 真实冲突触发仍未验证 |
| L-A4 | normal/final 协议分离及权限一致性 | **已解决（工程）；§14.136 统一复核权限达成** | C 102 复核轮：允许补测96/只重写6、模型补测67轮/56样本、重写35、0 拒绝、0 protocol_permission_mismatch、0 权限冲突（A旧5→C0）；6 final 轮无调用提示/标签（`final_forbidden_violations=0`）；83 normal 主路径保留 main 措辞、13 local_closing 必要适配；格式重试继承权限测试通过；`format_exhausted=0` |
| L-A5 | 已测工具被错误描述为未测量 | **已解决（工程）** | C local_closing 反馈保留 main 修正句（measured_tool_reported_missing 状态修正轮均为 rewrite-only/final 或与实质复核合并保留全部修正）；normal 13 轮 local_closing 适配保留全部 main 修正与跳过理由要求；无已测误报残留 |
| L-P1 | 快判路径匿名化 | **已解决（§14.133；main）** | 本轮未改快判；fast 基线保持 53/60、FP3/24、Fake33/36、弃权2、调用92、路径 85/85 匿名；无新 fast 回归 |
| L-P2 | 深判复核动作权限冲突、强候选采纳与降级审计 | **工程冲突已修复并验证（实验分支未合 main；有条件建议合入）** | A旧5冲突轮（含045e）→C0；12 代表样本 12/12、0冲突、0仅PROBE、12/12局部覆盖，C与A 11/12同+026e改善；C 60图恢复局部覆盖60/60、局部T10/18(旧9)、both37/60(旧36)、IoU .3899/.3456(.354/.3169)，强候选审计/未完成局部调查审计完整且不改行为；但C overall52/60(旧53)、真图FP3/24(旧2)、局部FP6/42(旧4)，见N.2 |
| L-P3 | 普通决策轮截断/格式重试与重复提示风险 | **部分解决/保持基线** | C 截断4、格式重试7、protocol_violations0、exhausted0 与 A 相同（B 11/13/1）；未新增截断退化；MNW 0857 等长样本仍存在；fast §14.133 1截断/13重试未改 |
| L-P4 | AutoSplice 检出不足 | **仍待处理（C 与 A 同）** | C AutoSplice 8/12、局部T 1/6（67476e）、both4/12（与A同）；漏检 63067e 类别2（调用未命中）、51724e/55762e 类别2、41587e 类别4（强命中未采纳）；fast 8/12 未改；属专家定位/模型采纳混合 |
| L-P5 | 强候选采纳、证据降级及中低可靠性判断不稳定 | **部分改善/仍有残余；新增只读审计字段** | C 强候选18/17样本（A17/16），采纳11/18=61.1%、样本10/17=58.8%（A 52.94%/50%、B60%）；7候选/7真编辑正确采纳；4候选/3未编辑误采纳（SD15x2、Firefly20aff PIM-only .925、026orig水印）；强候选未采纳7（41587e/44747e 两真编辑仍被自然解释忽略 + 5未编辑）；无强候选仍Tampered6（3真T+3FP含新MNW0879）；复核无新证据降级事件1（026e 中间降级后经 retest 恢复，最终降级0；B最终2）；最终标签门0；未改阈值/候选强度定义，审计完整 |
| L-P6 | PIM 主动复核不足 | **部分改善（实验分支）** | C PIM 调用17（A9/B4）、双局部样本17（A9/B4）、实际补测67轮/56样本（B14/12）；local_closing+candidate_exclusion 统一 normal 允许补测 PIM（MNW0808 补PIM、016e 补PIM 保持Tampered等）；仍不强制PIM、fast PIM12/首调3未改；PIM-only 强档 Firefly20aff 新FP待校准 |
| L-P7 | 局部误报/深判真图 FP/快判真图 FP | **仍待处理（C 局部FP/真图FP 较 A 增）** | C 局部FP 6/42（A4/B0）、真图FP 3/24（A2/B1）、Fake检出33/36（与A同）；A原4FP（SD15、Glide、026orig、Columbia04auth）保留+新2（Firefly20aff PIM-only .925；MNW0879无强候选仍Tampered并致Real→Fake/Tampered）；验收目标 `deep局部FP≤2/42`,`deep真图FP≤1/24` 未达；fast 真图FP3/24未改 |
| L-P8 | 深判提示词/状态反馈冗长、规则重复 | **待处理（本轮按约束未精简提示）** | deep prompt 41,654 chars/`c5236351e347a021` 未变；C 保留 main 正常复核措辞（83轮主路径）+13轮 local_closing 必要适配，无通用弱化 footer；review触发分布与A几乎一致（129检查项）；未做提示精简 |
| L-P9 | synthesis 尚未独立生成；SFT 轨迹未适配最新 Base | **待处理（本轮未开展）** | 未做独立 synthesis/SFT/LoRA；本轮 18编辑漏检/42未编辑FP归因、候选级审计表可供后续配对/阶段 SFT |
| L-E1 | 最终一致性门在真实冲突样本上的纠正路径未验证 | **仍待实验验证** | C 60图 final_label_conflicts0、最终门降级0、`verdict_validation_non_pass`0；12代表样本验证的是 LAST CHECK 权限统一/解析一致性而非最终门触发；定向测试覆盖纠正/拒绝调用/预算耗尽；生产分布仍0触发 |
| L-E2 | eb110 候选裁剪差异 | **仍待实验验证** | 本轮未单独裁剪复核；C eb110 original Fake/Not tampered、edited Fake/Uncertain（局部漏）；未补充裁剪结论 |
| L-E3 | 历史完整路径/历史版本审计与独立评测需求 | **部分解决（历史风险保留）** | deep §14.130/§14.136 与 fast §14.133 60图匿名路径；历史 200图快判106张完整路径/46类别及旧 deep/fixed 记录未重跑，保留旧风险 |
| L-E4 | 200 图规模泛化与独立留出评测 | **待实验验证（本轮未开展）** | 旧 200 图 fast160/deep156/fixed166（旧路径/环境）未重跑；独立留出未做 |
| L-E5 | 历史 GPU/软件环境未记录 | **已记录，部分解决** | C valid12/batch1/2 run_meta 记录 RTX4080 SUPER 32,760 MiB、torch2.5.1+cu124、cuda12.4、transformers5.14.0、cuDNN90100、Python3.12.3、模型 revision/snapshot/shard sha；历史 §14.111 等仍缺失 |

### N.2 §14.136 残余问题与后续方向

- **N-R1 新增/既有局部与真图 FP（主要残余）**：C 局部FP6/42、真图FP3/24。新增两例：`mnw__Real__DIV2K_valid_HR__0879__q95`（Real/Not tampered）：TruFor 非强候选（c1 0.765/0.410 等）+ PIM 0.549，无强候选；local_closing normal 允许补测 PIM 后模型仍维持 Fake/Tampered，旧 A 为 Real/Uncertain；属模型未遵守候选强度复核（软复核/last_check 去重后接受）并造成总体 FP。`mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`（Fake/Not tampered）：PIM-only c4 0.924755 达 PIM-only 强档（≥.90）被模型采纳为 Tampered，构成局部 FP；属 PIM-only 强档误报（本轮按要求未调阈值/专家策略）。既有 FP：SD15 TruFor 强边界（太阳镜框）、Glide PIM-only 0.838 全物体响应、026 original 水印强候选、Columbia04auth 非强仍Tampered。后续：离线候选分级表评估 PIM-only 强档/同区支持条件、水印/边界反例交付、SFT 非强候选降级与 PIM-only 谨慎；不改基线阈值则至少记录并复核。
- **N-R2 强候选未采纳仍存在**：`41587 edited`（c1 0.877/0.777）、`44747 edited`（c1 0.903/0.814）仍被模型用自然车头/毛发解释（specific_rule_hit/exclusion_basis_only）；与 A 相同，属模型证据采纳/SFT 重点配对（强候选 vs 自然解释边界）。
- **N-R3 专家定位/弱证据漏检**：`63067e/51724e/55762e` 已调用 TruFor 但候选未命中真实编辑区（bbox/pixel IoU 最高.001–.048）；`canonxt15e/045e/110e` 命中但响应/可靠性不足或模型不采纳。分别对应专家热图覆盖、候选锚定/可靠性校准；非控制器权限问题。
- **N-R4 少量覆盖/措辞/certainty 残留**：C coverage failed 3/60、joint issues4/60（A 2/3）：`canonxt19 edited` edit_process_claim、`081 edited` cross_task_mutual_validation、`MNW0857` overall_real_with_whole_fake_evidence、`016 original` certainty must be null；均无未完成局部测量缺口（`unfinished_local_investigation_direct_close=0`、无仅PROBE结案）。未改覆盖语义；后续结合提示精简/SFT 处理文本一致性。
- **N-R5 成本与格式**：C 调用134（+8 vs A）、PIM17（+8）、turns310（+7）、tokens155,968（+1,704）、耗时7763.4 s（+253.9s/+3.4%），截断4/重试7/协议违规0 与 A 相同；增加来自真实补测收益（局部覆盖恢复、局部T+1/both+1/IoU提升），仅可接受小幅成本；MNW0857 等长样本仍需关注。
- **N-R6 未开展与合入状态**：`codex/deep-review-preserve-coverage`（`989a0556` + `c9f6f024` + 操作日志提交）为实验分支交付/推送，未合并 main；快判、深判系统提示、阈值/专家策略/预算均未改；独立 synthesis/SFT/200图未做。**合入建议：有条件建议合入 main**——权限冲突5→0、main覆盖/调查行为保持且局部T/both/IoU/强候选采纳改善；合并说明需记录 overall53→52、真图FP2→3、局部FP4→6（N-R1）；若团队要求总体不降，先复核 MNW0879/Firefly20aff 后再合。
- **N-R7 审计只读**：`candidate_adoption_audit`/`review_action_permission_audit` 不改变输入/决策/标签由 `test_audit_fields_present_and_do_not_change_decisions` 验证；`heuristic_note` 声明关键词/既有规则仅离线筛选，自然结构解释对错保留原文供人工判断。


## O. §14.137 局部证据采纳与 PIM 复核专项分析更新（2026-12-15，离线分析后状态，未改代码/未合 main）

本附录基于 §14.136 C 与 §14.130 A 已有 traces 与离线缓存 map 核对，不新增运行结果；对应报告 `sft_data/deep_review_analysis_14137_20261215/report.md`、HTML `.../index.html`、17 PIM 表 `.../pim_17_contributions.{md,csv,json}`、`plan.md` §14.137、`EXPERIMENT_REVIEW.md` §9。原编号状态更新如下：

| 编号 | §14.137 分析后更新 |
|---|---|
| L-A2/L-A4 | 权限统一实现无实现错误（冲突0/违规0，A/C 0879、Firefly 前 4 调用逐字同）；但新允许补测路径暴露并触发 `local_closing_check_sent` 一次性（补测后不复检强档）、`evidence_check` failed 不阻断、同区合并连通域 IoU≥.20 containment 漏判等控制流/归因缺陷；详见 O-R1/O-R4。 |
| L-P2/L-P5 | 强候选采纳主结论保持：C 相对 A 局部T+1、both+1、IoU 提升；但两新 FP 原因已定位到 A/C 首次分歧 call4（A rewrite-only 降级 Uncertain vs C normal 补测 PIM 后仍 Tampered）。44747e/41587e A/C 4 次模型输出逐字相同，非权限改动；TruFor 定位真值准确（bbox IoU .805/.660、mask 像素 IoU .607/.616、高响应 mask IoU .716/.687），主因模型“自然外观”否定强候选的语义/逻辑错误 + `candidate_exclusion` 未覆盖强 TruFor-only 拒绝。 |
| L-P4 | AutoSplice 仍待处理；44747e/41587e 强命中未采纳原因已细化为模型语义/逻辑+gate/缩略裁剪；专家本身命中。 |
| L-P6 | PIM 17 次实际贡献：0 纠正、3 补充有效证据（016e、045e、081e，045e 未采纳）、2 增强（e283、0808）、8 未提供有效增量、4 引入误导（Columbia04、026orig、Glide、Firefly）。6 个带请求框调用中 5 个框内 PIM 高响应为 0（仅 081 命中 80.4%），PIM 异地响应常被误用；当前净增量偏负。 |
| L-P7 | 原因细分：0879 新增 FP=模型自创 `>0.3` 阈值+忽略可靠性+PIM 阴性未改判+一次性 gate 接受无强候选 Tampered（A 在 rewrite-only 下可修正）；Firefly 新增 FP=请求 c1 零 PIM 响应，却把异地 c4 PIM-only 0.925 臂部热点当独立支持（`_candidate_is_strong` PIM-only≥.90 与 prompt rule 14 矛盾），evidence_check 已报 fabricated+same_region 但失败不阻断。既有 FP（SD15/Glide/026orig/Columbia04）与既有强候选误报边界保留。 |
| L-P8 | 提示未改；已确认 rule 14、POLICY、deep 局部证据提示、`_candidate_is_strong`/LAST CHECK 存在多套阈值/单专家 vs 双专家/PIM-only 语义冲突（具体行号见报告 §4.1）。 |
| L-P9 | 已产出 4 类 SFT 正负配对轨迹建议（报告 §0.6/§5.4）；SFT 本轮未开展。 |
| L-E1 | 最终标签门仍只查 local Tampered→overall Fake；不查强档要求与强候选被 Not tampered 拒绝；0879/44747/41587 均通过该门。 |

### O.1 本轮新增/确诊问题（工程优先）
- **O-R1 补测后强档不复检**：`state_machine/controller.py:1978,3311 local_closing_check_sent` 每会话一次；0879 C 补测 PIM 后仍 `Tampered` 且 `strong_candidate_count=0`，审计 `no_strong_candidate_but_final_tampered=true` 仍接受。建议取消一次性或补测后重跑 `_local_closing_gap`/强档门。
- **O-R2 PIM-only 强档与 prompt 矛盾**：`mllm/message_builder.py:556` rule 14 明确“PIM-only 无可靠性未解释热点→Uncertain”，POLICY 要求 TruFor 强+高可靠性+PIM 同区重叠；而 `controller.py:383` `_candidate_is_strong` 与 LAST CHECK 允许 PIM-only≥.90 计强候选。Firefly C 由此无降级复核直接 Tampered（真值 Not tampered）；Glide 0.838 PIM-only 亦被模型误升 Tampered。需统一阈值语义（建议 PIM-only 不得单独满足强档，除非有同区强 TruFor/可靠支持）。
- **O-R3 evidence_check 失败不阻断 + 误/漏检**：`controller.py:3849-3905` 只纠正一次，Firefly C `status=failed, correction_incomplete=evidence_reference_failed` 仍保留 `Fake/Tampered`；fabricated_value 将 `[0.6,0.8)` 误报却因“占全图 0.3%”漏掉 0879 `>0.3`。建议失败阻断/强制降级或标记不可收结，并修数值匹配（区分区间/百分号/中文规则表述）。
- **O-R4 candidate_exclusion 漏强 TruFor-only 拒绝与宽泛自然词**：`_EXCLUSION_BASIS`（`:696`）把纹理/边缘/阴影/光照/背景当排除；`_candidate_policy_gap`（`:801`）strong 需 TruFor/PIM overlap，故 44747e/41587e 强 TruFor-only 被 Not tampered 拒绝时 `related_review_rounds=[]`；`_candidate_has_specific_exclusion` 否定窗口漏“无任何可见”，41587 审计 `specific_rule_hit=true` 假阳性。建议强候选拒绝且无具体匹配结构时强制复核；修否定词窗口。
- **O-R5 同区归因/合并二值化**：`candidate_regions.py:24,327` 全局连通域 mask IoU≥0.20；大 PIM 连通域包含小 TruFor 连通域时未合并并提示无同区交叠（Imagen4 c2 90.7%/c3 99.1%、045 c1 23.2% 均为未合并但实际 containment 高）。建议增加 overlap/containment 比例判定并区分“无重叠/部分包含/同一区域”。
- **O-R6 PIM 请求框实测未投递**：`experts/pim.py:231 region_summary` 与 `controller.py:2683-2747 aligned_pim` 已有能力，C 未启用 `FORENSIC_EVIDENCE_PRESENTATION=aligned_pim`；Firefly 请求 c1 内 PIM 实测 0 未告知模型，模型仅看到异地 c4 0.925。建议默认投递请求框实际 mean/max/高响应像素、PIM 实际热点与交叉 TruFor 统计。
- **O-R7 候选裁剪投递低分辨率/无框**：`controller.py:2625 region_arg=None` 忽略模型 bbox；44747e/41587e 内容 71×75/70×92 px 缩在 280×171/297×170 画布，0879 近整栋建筑 1964×1648，Firefly 近全图；无候选框叠加，模型文本对 0879 c1 位置描述错误（称右侧穹顶下方，实际中央门扇）。建议候选居中放大+全图上下文 inset+框叠加。
- **O-R8 PIM 贡献现状**：17 次 0 纠正/3 有效补证/4 误导/6 请求框中 5 框内零高响应；在修复 O-R2/O-R5/O-R6 与 SFT 前，PIM 当前净贡献偏负，不建议继续扩大 PIM 调用覆盖作为主要改进手段。

## P. §14.138 局部证据投递与结案复核修复后的完整问题清单（2026-12-15，实验分支，未合 main）

本节按原编号（L-A1…L-E5）更新 §14.138 实验分支（`codex/deep-review-preserve-coverage`，最终运行提交 `986a6c3d`）后的状态。本轮完成五项修改：候选强度字段投递、统一 PIM 独立证据语义、移除 local_closing 会话级限制并按证据状态/单个问题去重、PIM 请求区域实测投递、数值引用校验修复；遵守约束未改快判/阈值/候选合并 IoU/裁剪、未精简整体提示、未做 SFT/独立 synthesis/200 图、未合并 main。完整依据见 `sft_data/deep_review_delivery_14138_20261215/analysis/{report.md,conclusion.md,summary.json,valid12_comparison.md,valid12_typical_evidence.json,valid12_typical_cases.md,candidate_adoption_audit.md,candidate_strength_delivery.md,local_closing_recheck_audit.md,numeric_validation_audit.md,pim_region_check_audit.md,pim_contribution_audit.md,edited_miss_causes.md,unedited_fp_sources.md,review_permission_audit.md}`、`plan.md` §14.138、`EXPERIMENT_REVIEW.md` §10。

### P.1 原编号状态总览

| 编号 | 问题 | §14.138 后状态 | 本轮依据/结果 |
|---|---|---|---|
| L-A1 | 深判/快判匿名证据路径与真实/显示路径映射 | **已解决（工程，main 沿用）** | 60+12 运行沿用匿名路径与相同 baseline60 缓存；fast 未改；deep prompt 44,752 chars/`bfe6923235173c17`，fast 保持 `7d4bfa117fab7a84` |
| L-A2 | 稳定候选 ID、候选归属与同区证据引用 | **已解决（工程，补充强度字段）；残余同区引用检查缺口** | C 57 样本投递 171 候选/177 per_source 条目，顶层与 per_source 的 source/response_band/strong_candidate/strength_basis 完整、strong 核对 0 不一致；同区否定词（无同区交叠/无同区支持/不能相互印证）误报已修；但 016orig suspicious_regions 借用异区 PIM evidence_id 且文本含“不重叠”规避检查，见 P-R2 |
| L-A3 | 最终标签一致性校验，不静默修改模型裁决 | **已解决（工程）；最终门独立运行** | C 60+12 最终标签冲突 0、verdict_validation 非 pass 0、最终门降级 0；控制器/Final gate 未改标签；真实冲突触发仍未验证（L-E1） |
| L-A4 | normal/final 协议分离及权限一致性 | **已解决（工程）；§14.136 统一权限保持** | C 103 复核轮：允许补测 93/仅重写 10；模型实际补测 55 轮/48 轮重写；0 旧式冲突、0 protocol_permission_mismatch、0 protocol violations、0 拒绝调用；local_closing 8 次/8 样本无同证据重复；最终标签校验独立于复核去重 |
| L-A5 | 已测工具被错误描述为未测量 | **持续修复并验证** | local_closing 反馈要求删除与 tool_status 冲突的“未调用/未测量”表述；C 8 例 local_closing 中 measured_tool_reported_missing 修正后未重复；coverage_check 仍有 3 failed（41587e/081orig/016e）需后续文本一致性处理 |
| L-P1 | 快判路径匿名化 | **已解决（§14.133；main）** | 本轮未改快判；fast prompt hash 未变，未重跑 fast 60；以 §14.133 基线为准 |
| L-P2 | 深判复核动作权限冲突、强候选采纳与降级审计 | **权限冲突已消除；强候选采纳/总体召回仍待处理** | 权限冲突 A5→C0；新增 strength_basis/per_source_strength/strong_candidate_per_source 只读审计；强候选 17/16 样本，采纳 7/17=41.2%（A 52.9%/B 61.1%），未采纳 10 含 41587e/44747e/081e；无新证据降级 0；总体 51/60 低于 A53/B52；C 与 A 变化：总体改善 3、退化 5 |
| L-P3 | 普通决策轮截断/格式重试与重复提示风险 | **部分解除/保持基线，略有截断增加** | C 截断 5（A/B 4）、格式重试 7（同 A/B）、format exhausted 0、协议违规 0、final 无调用提示违规；026orig 触发 loop_protection（重复 PIM 请求，guard 生效并最终结案）；仍有个别长样本 |
| L-P4 | AutoSplice 检出不足 | **总体改善但局部仍最弱** | C AutoSplice 9/12（A/B 8；51724 authentic Uncertain→Real/Uncertain 总体改善）；局部 T 0/6（A1/B1；67476e 由 Tampered→Uncertain、44747e Uncertain、63067e/51724e/55762e Not tampered、41587e Not tampered）；both3/12；局部召回与专家定位/模型采纳仍需处理 |
| L-P5 | 强候选采纳、证据降级及中低可靠性判断不稳定 | **结构化投递已完成；强候选采纳与局部召回未改善，非强局部 FP 减少** | 投递完整（171/171、177/177、strong mismatch0）；强候选采纳 7/17（41.2%）；44747e 有 PIM 同区强响应仍 Uncertain、41587e/081e 强候选被自然解释拒绝；非强候选仍 Tampered 3（016e/024e 正确，0857 局部 FP）；强采纳新增 016orig 局部 FP；局部 FP 4→2、未编辑局部对 28→32、局部 T 9→8、无证据降级0 |
| L-P6 | PIM 主动复核不足 | **请求区实测与语义已补齐；实际净贡献改善但仍有限** | PIM 调用 9（A9/B17）；9/9 投递 pim_region_check 且模型可见；4 次请求框（44747e/Columbia13e/045e/016orig）均匹配候选、有高响应、同区支持 true、raw map 4/4 无差异；5 次无 bbox 仅投递既有候选摘要；独立候选 5 样本有值。9 次贡献：2 纠正正确（026orig、024e）、1 确立正确（Columbia13e）、2 错误（016orig 局部 FP、045e 漏检）、1 未解决强候选（44747e）、3 维持正确；保留 PIM 首调独立候选能力，未强制调用 |
| L-P7 | 局部误报/深判真图 FP/快判真图 FP | **局部误报与未编辑局部对改善；总体/Fake/局部 T/IoU 退化；快判未改** | C 局部 FP 2/42（A4/B6），真图 FP 2/24（A2/B3），未编辑局部对 32/42（A/B28）；但总体 51/60（A53/B52）、Fake 检出 31/36（A/B33）、局部 T 8/18（A9/B10）、bbox/pixel IoU .3472/.2998（A .354/.3169；B .3899/.3465）；新局部 FP 0857（非强候选）与 016orig（强水印候选+异区 PIM id） |
| L-P8 | 深判提示词/状态反馈冗长、规则重复 | **语义统一，仍未精简长度** | deep prompt 由 41,654 增至 44,752 chars（`bfe6923235173c17`）；候选强度定义/PIM 独立语义/local_closing 反馈统一去冲突；未做系统提示整体精简/独立 synthesis |
| L-P9 | synthesis 尚未独立生成；SFT 轨迹未适配最新 Base | **未开展；新增结构化证据与典型案例可用于配对** | 未做独立 synthesis/SFT/LoRA；18 编辑漏检与 42 未编辑 FP 归因及 valid12 典型证据/输出/LAST CHECK 已保存，可供后续 SFT 配对 |
| L-E1 | 最终一致性门在真实冲突样本上的纠正路径未验证 | **仍待实验验证** | C 60+12 最终标签冲突 0、最终门降级 0、verdict_validation_failed 0；仍仅在定向测试覆盖抛出/拒绝调用/预算耗尽 |
| L-E2 | eb110 候选裁剪差异 | **仍待实验验证** | 本轮未单独裁剪复核；C 110e edited 为 Uncertain/Not tampered（A/B Fake/Uncertain），未补充裁剪结论 |
| L-E3 | 历史完整路径/历史版本审计与独立评测需求 | **部分解决（历史风险保留）** | 当前 deep §14.130/§14.136/§14.138 与 fast §14.133 已有匿名路径运行；历史旧路径/旧环境记录未重跑，保留风险 |
| L-E4 | 200 图规模泛化与独立留出评测 | **待实验验证（本轮未开展）** | 仅 60 图 + 12 样本专项；未做 200 图或独立留出 |
| L-E5 | 历史 GPU/软件环境未记录 | **已记录（本轮）** | 60+12 run_meta 记录 RTX4080 SUPER 32,760 MiB、torch2.5.1+cu124、cuda12.4、transformers5.14.0、cuDNN90100、Python3.12.3、模型 revision/snapshot、prompt chars/hash、git commit `986a6c3d`；历史旧记录仍缺 |

### P.2 §14.138 残余问题（后续优先）

- **P-R1 强候选采纳与总体召回退化（首要）**：C 总体 51<A53/B52、Fake 31<33、局部 T 8<9/10、IoU 下降；44747e（TruFor 0.903/0.814 + PIM 请求区 0.918、同区支持 true、IoU .897）仍 Fake/Uncertain，41587e（0.877/0.777）仍 Real/Not tampered，081e 强候选被水印解释后 Fake/Not tampered；结构字段投递正确但模型语义采纳未改善，需 SFT 正负配对或进一步提示/控制策略，不能靠改阈值/合并语义绕过。
- **P-R2 新增局部 FP 与同区引用检查缺口**：0857（Real/Not tampered）c1 0.791/0.391 非强，模型以“无自然结构解释”维持 Tampered（candidate_strength 复核 1 次仍维持）导致局部/总体 FP；016orig（Fake/Not tampered）强水印区 c1 0.896/0.655 被采纳且 suspicious_regions 把异区 PIM c4 evidence_id 写入 c1 证据，文本因含“不重叠”否定句未被同区检查捕获，形成新局部 FP；后续应补 suspicious_regions evidence-id 与 per_source 归属交叉检查，并处理水印/强候选边界。
- **P-R3 总体变化来源**：C 相对 A 总体退化 5（081orig、110e edited、Glide、062b0、0857）改善 3（51724a、Columbia04a、016orig）；其中 Glide/SD15 等局部 FP 消除以总体 Fake→Uncertain 为代价，081orig/062b0 模型对整体 Uncertain/自造阈值措辞变化造成丢判；需评估阈值/强档语义提示是否过度保守。
- **P-R4 PIM 净贡献仍有限**：9 次中 2 纠正+1 确立正确、2 错误、1 未解决强候选、3 维持；请求区投递正确但模型可能误用异区 c4/忽略强同区响应，不建议以扩大 PIM 调用覆盖代替 SFT/校准。
- **P-R5 数值校验残余与误报边界**：C 存储 evidence_check 58 pass+2 pass_after_correction、0 failed；合法区间误报 0；C 无自创阈值漏检（A/B 离线仍有 B 0879 >0.3）；离线仅 062b0 3 条 Probe 中间区间 direction_conflict candidate 级记录（非 defect）；016orig 类文本否定词遮蔽同区借用的边界仍需扩展检查（非数值本身）。
- **P-R6 coverage/joint/运行健康**：C coverage failed3（41587e local_manipulation_without_trufor、081orig/016e local_uncertain_without_trufor）、joint issues5（cross_task_mutual_validation/certainty 文本）；截断 5（A/B 4）、026orig loop_protection；无协议/权限/最终标签冲突；local_closing 新证据后重检 60 图自然触发 0（单元测试覆盖），后续需在真实补测轨迹中观察。
- **P-R7 合入结论**：**不建议直接合入 main**。§14.138 在局部精确率/未编辑局部对/both/权限/数值校验/PIM 请求区投递/审计完整性改善显著，但总体判对、Fake 检出、局部 T、IoU 与强候选采纳率退化，新增局部 FP 与强候选漏采纳未解决；建议保留实验分支，完成强候选采纳/引用检查修复及 SFT 或提示策略评估后再评估合入。未合并 main、未改快判/阈值/IoU/裁剪、未做系统提示整体精简/SFT/200 图。


## Q. §14.139 最终证据引用一致性修复后的完整问题清单（2026-12-15，实验分支，未合 main）

本节按原编号（L-A1…L-E5）更新 §14.139 实验分支（`codex/deep-review-preserve-coverage`，最终运行提交 `d8ebbb35`；main `0fe9de2d`）后的状态。本轮只修复结构化 `suspicious_regions` 证据引用一致性（候选 ID/bbox/evidence_id 与 per_source 归属、双专家同区实际 overlap、文字与结构化冲突、单专家/独立区域合法保留、一次纠错与失败保留），保留 §14.136/§14.138 全部 Base 策略与硬约束；未改快判/阈值/候选合并 IoU/裁剪/系统提示主体，未重跑 60 图，未做 synthesis/SFT/200 图，未合并 main。依据见 `sft_data/deep_review_evidence_citation_14139_20261215/analysis/{report.md,conclusion.md,focus8_comparison.json,md,trace_replay.json,md}`、`plan.md` §14.139、`EXPERIMENT_REVIEW.md` §11。

### Q.1 原编号状态总览

| 编号 | 问题 | §14.139 后状态 | 本轮依据/结果 |
|---|---|---|---|
| L-A1 | 深判/快判匿名证据路径与真实/显示路径映射 | **已解决（工程，main 沿用）** | 8 样本沿用 §14.138 匿名路径/同 baseline60 缓存；fast prompt 未改（27,754/`7d4bfa117fab7a84`）；未改快判 |
| L-A2 | 稳定候选 ID、候选归属与同区证据引用 | **已解决（工程，补齐结构化引用检查）** | 新增 `_structured_region_citation_findings`：suspicious_regions 候选 ID/bbox/evidence_id 对照最新候选快照与 per_source 归属；同区双专家需实际 overlap；未知/失败/非局部 token/候选缺失来源等错误码；016 original 结构化引用错误被捕获并纠正；仍存在模型不输出显式 candidate_id（按 bbox 匹配候选 ID，提示主体未改） |
| L-A3 | 最终标签一致性校验，不静默修改模型裁决 | **已解决（工程）；最终门独立运行** | 8 样本最终标签冲突 0、verdict_validation 失败 0；纠错流程不静默修改模型标签/bbox/evidence_id，失败时保留 `original_closing`/`original_verdict`；真实冲突触发仍未验证（L-E1） |
| L-A4 | normal/final 协议分离及权限一致性 | **已解决（工程）；§14.136 统一权限保持** | §14.139 未改权限规则；8 样本协议违规 0、0 失败；016orig 引用纠错走最终结论轮（不调用工具）；原 local_closing 证据状态去重与统一动作权限保留 |
| L-A5 | 已测工具被错误描述为未测量 | **保持** | §14.138 local_closing 状态修正保留；8 样本 coverage 无 failed；60 图既有 coverage failed3 仍未处理（见 Q-R5） |
| L-P1 | 快判路径匿名化 | **已解决（§14.133；main）** | 本轮未改快判；fast prompt hash 未变；仅全量既有回归通过 |
| L-P2 | 深判复核动作权限冲突、强候选采纳与降级审计 | **权限冲突已消除；强候选采纳/总体召回仍待处理** | §14.139 未改采纳策略/阈值/提示主体；§14.138 全60强候选采纳 41.2%、总体 51/60 等结果仍适用（本轮未重跑60）；016orig 引用已纠正但 Fake/Tampered 判断未变（真值 Not tampered，局部 FP 仍在） |
| L-P3 | 普通决策轮截断/格式重试与重复提示风险 | **保持基线（少量截断/重试）** | 8 样本：重试2、截断2、协议违规0、0失败；026orig 既有 loop_protection 1 例；016orig 引用纠错仅增 1 轮次（5→6），无新增循环 |
| L-P4 | AutoSplice 检出不足 | **仍待处理（本轮未重跑60；44747e 引用合法但未改判断）** | 44747e 真实双专家同区支持（merged c1 overlap .897）在 §14.139 中合法通过、无引用误报，但最终仍 Fake/Uncertain（强候选未采纳）；全60 AutoSplice 9/12、局部 T0/6 仍待后续处理 |
| L-P5 | 强候选采纳、证据降级及中低可靠性判断不稳定 | **工程引用 bug 修复；模型采纳语义残余** | 8 样本 verdict/local 与 §14.138 全一致；引用校验不改变强候选阈值/采纳策略；44747e/41587e/081e 强候选未采纳、0857/016orig 局部 FP 仍待提示/SFT；016orig 引用改正为 c1/TruFor + c4/PIM 两独立区域 |
| L-P6 | PIM 主动复核不足 | **请求区投递/引用归属保持；净贡献仍有限** | 8 样本 PIM 调用5（同§14.138对应样本）；024e 单专家合法、026orig 水印解释合法、Columbia13 双专家同区合法；PIM 全60贡献仍见 §14.138（2纠正+1确立正确/2错误/1未解决/3维持）；本轮未扩大调用 |
| L-P7 | 局部误报/深判真图 FP/快判真图 FP | **工程一致性改善；全60行为回退仍在** | §14.138 全60 C：总体51/60（A53/B52）、真图FP2/24（A2/B3）、Fake31/36（A/B33）、局部T8/18（A9/B10）、局部FP2/42（A4/B6）；§14.139 未重跑60，8样本仅016orig引用变化且局部FP未消除；是否改善全量行为未知 |
| L-P8 | 深判提示词/状态反馈冗长、规则重复 | **提示主体未改；新增纠错反馈文案** | deep prompt 保持 44,752 chars/`bfe6923235173c17`；§14.139 未改系统提示，仅新增 evidence_check 纠错反馈；未做整体精简 |
| L-P9 | synthesis 尚未独立生成；SFT 轨迹未适配最新 Base | **未开展；已列后续顺序** | 未做独立 synthesis/SFT；后续顺序见 plan.md §14.139：定 Base→拆 synthesis→冻结双模式 Base→复用 §14.112 200 张清单做 Base 对照（不进入训练集） |
| L-E1 | 最终一致性门在真实冲突样本上的纠正路径未验证 | **仍待实验验证** | 8+全60仍 0 最终标签冲突；仅定向测试覆盖冲突/拒绝调用/预算耗尽 |
| L-E2 | eb110 候选裁剪差异 | **仍待实验验证** | 本轮未做裁剪复核；未改裁剪策略 |
| L-E3 | 历史完整路径/历史版本审计与独立评测需求 | **部分解决（历史风险保留）** | 当前分支已有匿名路径及 60+12+8 运行记录；历史旧路径/环境未重跑；§14.112 200 图复用评测仍待后续 |
| L-E4 | 200 图规模泛化与独立留出评测 | **待实验验证（本轮未开展，已列工作顺序）** | 未做 200 图；下一步按 plan.md §14.139 复用 §14.112 同一批 200 张 JPEG-q95 与原始评测清单做 Base 对照（后续用于 SFT 前后对照，不进入训练集） |
| L-E5 | 历史 GPU/软件环境未记录 | **已记录（本轮）** | §14.139 `focus8/run_meta.json` 记录 commit `d8ebbb35`、模型 revision、BF16/greedy/non-thinking/2048、prompt 44,752 chars、RTX4080 SUPER 等；历史旧记录仍缺 |

### Q.2 §14.139 残余问题

- **Q-R1 016original 引用修复但判断未变**：结构化引用从 c1 双 ID 改为 c1/TruFor + c4/PIM 两独立区域，`evidence_check=pass_after_correction`；最终仍 Fake/Tampered，而样本真值 Fake/Not tampered（局部 FP 仍存在）；本轮只验证引用逻辑，不要求判对。
- **Q-R2 全60行为回退未在 §14.139 重跑验证**：§14.138 C 相对 main/A 的总体 51 vs 53、Fake 31 vs 33、局部 T 8 vs 9、IoU .3472/.2998 vs .354/.3169、强候选采纳率 41.2% 等仍为最新全量依据；§14.139 8 样本 verdict/local 全部不变，不能假设全60行为会改变/改善。
- **Q-R3 强候选采纳与局部 FP**：44747e/41587e/081e 强候选仍未采纳；0857/016orig 局部 FP 保留；需要后续 SFT 配对/提示策略或专家校准处理，不在本轮范围。
- **Q-R4 suspicious_regions 无显式 candidate_id**：模型目前只输出 bbox/reason/evidence；校验器兼容可选 candidate_id 并以 bbox 匹配候选，但提示 schema 未改（遵守“系统提示主体不改”）。
- **Q-R5 coverage/joint/运行健康**：§14.138 全60 coverage failed3、joint issues5、截断5、loop_protection1 保留；§14.139 8 样本 coverage 无 failed、重试2/截断2、协议违规0、0失败；未见新协议冲突。
- **Q-R6 合并状态**：§14.139 引用修复本身建议合入；整个实验分支不建议无条件直接合入 main（详见 §14.138/Q-R2 回退）；本轮未合并 main，未改快判/阈值/IoU/裁剪，未做提示整体精简/独立 synthesis/SFT/200 图。


## R. §14.140 正式双模式 Base 合并后的完整问题清单（2026-12-15，已合入 main）

本节为 §14.140 正式深判 Base 合入 main 后的最终状态快照：main 原 `0fe9de2d` → 合并提交 `d9ea5913`（合入 `codex/deep-review-preserve-coverage`，含 §14.139 离线回放真值读取修复 `54a3db93`）。正式配置：快判 §14.133（`max_new_tokens=1024`，prompt 27,754/`7d4bfa117fab7a84`）+ 深判 §14.139（`max_new_tokens=2048`，prompt 44,752/`bfe6923235173c17`，FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true，匿名证据路径，共用 PROBE/TruFor/PIM）。本轮接受总体准确率和局部召回的小幅回退以换取局部误报改善、证据协议一致性、权限修复与审计能力；后续步骤见 `plan.md` §14.140。

### R.1 原编号完整状态表

| 编号 | 问题 | 最终状态 | main 状态/后续 |
|---|---|---|---|
| L-A1 | 深判/快判匿名证据路径与真实/显示路径映射 | **已解决（已合 main）** | 双模式匿名路径保留；快判 §14.133、深判 prompt/hash 与配置未改 |
| L-A2 | 稳定候选 ID、候选归属与同区证据引用 | **已解决（已合 main）** | 候选强度/依据 per_source 投递、PIM 请求区域/独立候选投递、§14.139 结构化 suspicious_regions 引用一致性检查与一次纠错；合法独立区域/否定同区/单专家/真实双专家同区均不误伤 |
| L-A3 | 最终标签一致性校验，不静默修改模型裁决 | **已解决（已合 main）** | 最终标签门独立运行；引用纠错不静默改标签/bbox/evidence_id，失败保留原输出与未解决问题；真实冲突触发仍见 L-E1 |
| L-A4 | normal/final 协议分离及权限一致性 | **已解决（已合 main）** | 统一深判复核动作权限，权限冲突 full60 5→0，协议违规 0，local_closing 状态/逐问题去重；8 样本 0 协议冲突 |
| L-A5 | 已测工具被错误描述为未测量 | **已解决（工程，已合 main）** | local_closing 状态修正与 coverage_final_note 仅重写反馈；残余 coverage 文本问题归入 L-E3/R.3 |
| L-P1 | 快判路径匿名化 | **已解决（已合 main）** | §14.133 保留；快判 prompt/hash/配置/策略未改 |
| L-P2 | 深判复核动作权限冲突、强候选采纳与降级审计 | **部分解决（已合 main）** | 权限冲突与只读候选/复核审计已解决；强候选采纳/模型证据权衡仍见 R.4（SFT 重点） |
| L-P3 | 普通决策轮截断/格式重试与重复提示风险 | **部分解决（已合 main）** | 协议/耗尽/循环保护已有审计；§14.138 full60 截断 5、重试 7、1 例 loop_protection 仍存，提示词冗长见 L-P8/R.4 |
| L-P4 | AutoSplice 检出不足 | **后续研究** | §14.138 AutoSplice 9/12、局部 T 0/6（44747e/41587e 强证据仍未采纳；63067/51724/55762 未命中；67476e Uncertain）；后续 200 图对照与 SFT |
| L-P5 | 强候选采纳、证据降级及中低可靠性判断不稳定 | **部分解决（已合 main）** | 候选强度/依据投递与引用一致性、无新证据降级 0 已完成；44747e/41587e/081e 强候选未采纳、0857/016orig 局部 FP、采纳率 41.2% 仍待 SFT/证据权衡 |
| L-P6 | PIM 主动复核不足 | **部分解决（已合 main）** | PIM 请求区域统计/同区支持/独立候选投递 9/9 可见；全60 PIM 9 次贡献混合（2纠正+1确立正确、2错误、1未解决、3维持），自主复核收益与误响应见 R.4 |
| L-P7 | 局部误报/深判真图 FP/快判真图 FP | **部分解决（已合 main）** | 深判局部 FP 4/6→2/42、真图 FP 2/24、未编辑局部对 28→32/42；但总体 53→51/60、Fake 33→31/36、局部 T 9→8/18、IoU 下降已接受并记录；水印/自然结构/生成纹理局部 FP 与证据引用正确但判断错误见 R.4 |
| L-P8 | 深判提示词/状态反馈冗长、规则重复 | **后续研究（暂不调整）** | deep prompt 44,752 chars 未精简；§14.140 决定暂保持 Base 判定逻辑与提示词主体稳定，后续独立 synthesis 后再评估 |
| L-P9 | synthesis 尚未独立生成；SFT 轨迹未适配最新 Base | **后续研究（计划已定）** | 未独立 synthesis/SFT；按 plan §14.140 顺序：先拆出独立 synthesis，再冻结双模式 Base，再做 200 图统一对照，随后更新 §14.126 60 条 SFT 候选轨迹并 LoRA |
| L-E1 | 最终一致性门在真实冲突样本上的纠正路径未验证 | **后续研究/待验证** | 已有定向测试；生产/60+8 仍 0 最终标签冲突，真实自然触发未观察 |
| L-E2 | eb110 候选裁剪差异 | **后续研究/待验证** | 未改裁剪方式，未单独复核；后续保持当前 Base 稳定，暂不调裁剪 |
| L-E3 | 历史完整路径/历史版本审计与独立评测需求 | **部分解决（已合 main）** | 当前双模式匿名路径与 §14.130/§14.136/§14.138/§14.139 记录完整；历史旧路径/旧环境风险保留；coverage failed 3/joint issues 5 文本问题未清 |
| L-E4 | 200 图规模泛化与独立留出评测 | **后续研究（计划已定）** | 未开展；按 plan §14.140 复用 §14.112 原有 200 张 JPEG-q95、原样本清单及真值做单专家/固定调用/自主快判/自主深判统一对照；原200张作为 Base 与 SFT 对照评测集，不进入训练集 |
| L-E5 | 历史 GPU/软件环境未记录 | **部分解决** | 本轮 60/12/8 与离线回放记录 commit/模型 revision/BF16/greedy/non-thinking/2048/prompt hash/RTX4080 SUPER 等；历史旧运行仍缺 |

### R.2 已解决（工程并已合入 main）

- L-A1/L-A2/L-A3/L-A4/L-A5 与 L-P1：匿名路径、候选强度/依据与 PIM 请求区域/独立候选投递、结构化 suspicious_regions↔候选/per_source/evidence_id 一致性与一次纠错失败保留、最终标签门、统一 deep 复核权限/normal-final 协议、local_closing 证据状态/逐问题去重、快判 §14.133 原样保留。
- 离线回放真值读取修复已合 main（§14.139 `54a3db93`）：`scripts/replay_evidence_citation_14139.py` 按 `sample_id` 关联 `samples_60.json`，016 original=Fake/Not tampered、44747 edited=Fake/Tampered；60 图真值核对无缺失；发现统计与结论不变。

### R.3 部分解决（工程主体已合 main，仍有行为/文本残余）

- **L-P2/L-P5 强候选采纳与证据权衡**：候选强度/依据与引用审计已修，但模型采纳率 41.2%、44747e/41587e/081e 仍未采纳、局部 FP 0857/016orig 仍在，属模型语义与 SFT 重点。
- **L-P3 格式/截断**：协议违规/耗尽 0、有 loop_protection，但 §14.138 full60 trunc 5、retry 7、1 例 loop_protection 仍存。
- **L-P6 PIM**：请求区/独立候选投递完成，但 9 次 PIM 实际收益与误响应仍不平衡。
- **L-P7 局部/真图 FP**：局部 FP/未编辑局部判对改善，但总体/Fake/局部 T/IoU 回退已按 §14.140 接受并保留记录；水印/自然结构/生成纹理局部 FP 与“引用正确但最终判断错误”仍待后续 SFT/评审。
- **L-E3/L-E5**：历史路径/环境风险部分保留；当前运行环境已记录。

### R.4 后续研究问题（正式保留）

- **AutoSplice 局部检出不足**：§14.138 局部 T 0/6；44747e 双专家强证据同区高度重叠仍未采纳；41587e 单专家高响应、高可靠性被视觉判断否定；63067/51724/55762 专家未命中真实编辑区。
- **PIM 自主复核的实际收益和误响应问题**：9 次调用中 2 纠正+1 确立正确、2 错误（016orig 局部 FP、045e 漏检）、1 未解决强候选（44747e）、3 维持；请求区投递正确但模型可能误用/忽略。
- **水印、自然结构及生成纹理引起的局部误报**：0857（非强候选+无自然解释维持 Tampered）、016orig（强水印区+请求区 PIM 引用改正后仍 Fake/Tampered，真值 Not tampered）；016e/026e 等非强候选 Tampered、026orig/Glide 等水印/自然结构解释边界继续跟踪。
- **证据引用正确但模型最终判断错误**：如 44747e 真实双专家同区合法引用却仍 Uncertain；016orig 引用已改正为 c1/TruFor + c4/PIM 独立区域但最终仍局部 FP。
- **强候选采纳率、主动复核和证据权衡能力**：正式列为后续 SFT 重点（候选强度/依据、同区/异区 PIM、水印/自然结构反例、强候选采纳 vs 非强降级、单专家独立支持与纠错服从）。
- **深判提示词冗长及剩余格式重试问题**：deep prompt 44,752 chars，后续独立 synthesis 拆出后再评估精简；截断/格式重试/长样本仍需观察。
- **未验证/后续实验**：L-E1 最终门真实冲突触发、L-E2 eb110 裁剪差异、L-E4 200 张统一对照与独立留出、L-P9 独立 synthesis/SFT。

### R.5 后续计划（已确定，详见 plan.md §14.140）

1. 保持当前 Base 判定逻辑稳定，暂不继续调整专家阈值、结案规则和提示词主体。
2. 独立生成 synthesis，将其从最终裁决轮拆出。
3. 完成 synthesis 验证后冻结双模式 Base。
4. 复用 §14.112 原有 200 张 JPEG-q95、原样本清单及真值，在统一环境下开展单专家、固定调用、自主快判和自主深判完整对照。
5. 更新 §14.126 的 60 条 SFT 候选轨迹，开展后续 LoRA 微调。
6. 原 200 张继续作为 Base 与 SFT 的对照评测集，不进入训练集。

## S. §14.141 深判独立 synthesis 生成后的完整问题清单（2026-12-15，实验分支 codex/independent-synthesis，未合 main）

本节为 §14.141 独立 synthesis 实验分支验证后的状态快照（运行时代码提交 `40dbdc1b`，基线 main `f483c2ef`）。正式 main 的 Base 仍为快判 §14.133 + 深判 §14.139（§14.140），本分支不合并 main。12 张代表样本对照均为 JPEG-q95、baseline60 缓存、Qwen3-VL-8B-Instruct Base（`0c351dd0…`）、BF16、greedy、non-thinking；旧对照 8 张来自 focus8 §14.139、4 张来自 §14.138 batch1/2；真值按 `sample_id` 读取 `samples_60.json`。

### S.1 已解决 / 新增工程能力

| 编号 | 项 | 状态 |
|---|---|---|
| S-1 | 调查 verdict 与 synthesis 解耦 | **已实现（实验分支）**：`JOINT_VERDICT_JSON` 只保留 verdict/local_manipulation/certainty/primary_evidence/report/suspicious_regions；移除 synthesis guidance/rule 与缺失 synthesis 改写反馈及最终校验中的 synthesis 改写；未用专家解释保留在调查最终 reasoning/report；深判提示 44,569 chars / `8270f418371e3fea`，快判 27,754 / `7d4bfa117fab7a84` 未改。 |
| S-2 | 冻结裁决后独立多模态 synthesis | **已实现（实验分支）**：仅 deep+local 能力在全部检查/纠错/冻结后调用一次 `Qwen3VLClient.generate_independent_report`；`max_new_tokens=1024`、BF16/greedy/non-thinking、无 Parser/格式重试/工具协议；复用已加载模型；输入仅最终有效信息+原图+实际投递有效专家图（匿名路径映射），不重投历史对话/旧裁决/纠正；12/12 completed、0 截断/0 重试/0 协议违规、冻结字段与证据链保持 12/12。 |
| S-3 | 失败/无有效裁决处理与统计隔离 | **已实现（实验分支）**：无有效裁决（`no_parseable_conclusion`、`verdict_validation_failed`、非法标签）跳过并记录实际状态；异常/空输出保留原裁决并记录 failed 状态；Uncertain 有效裁决仍生成；快判永不触发；独立 `report_log`/`independent_synthesis_calls`/`counters.synthesis_stage` 与调查 `model_calls`/重试/截断统计分开；调查/合成/总 wall time 分字段记录；回归测试 13 项 + 全量 `pytest -q` 1925 passed/6 skipped。 |
| S-4 | 本地 HTML 审核工作台 | **已交付（实验分支）**：`sft_data/deep_review_independent_synthesis_14141_20261215/review/index.html`，覆盖 12 张（原图、实际输入专家证据图、测量/区域归属、真值/旧新标签、旧新路径、新 reasoning/report、旧/新 synthesis 并排全文、耗时、自动分析发现）；相对本地图片路径，页面与 65 个图片文件随分支提交，无 ZIP。 |

### S.2 12 张验证暴露的问题 / 剩余风险

| 编号 | 问题 | 本轮证据 | 影响/后续 |
|---|---|---|---|
| S-R1 | 调查阶段总体准确率波动 | 总体判对旧 10/12 → 新 9/12；④ 41587e 修对（Real/Not tampered→Fake/Tampered），⑤ 51724a（Real→Uncertain）⑧ 016orig（Fake→Real）退化；局部判对旧 8/12 → 新 9/12（③ 44747e、④ 41587e、⑧ 016orig 修对；⑦ 026e、⑫ Glide 退化）；both 7→8。 | 独立 synthesis 在冻结后调用且冻结字段保持全真，不参与调查；变化归因于调查提示移除旧 verdict synthesis 字段/指导及缺失改写反馈后的行为变化（叠加贪心随机性）。仅 12 张不能证明全量趋势；后续需按用户要求在审核后冻结 Base 并做 200 图统一对照。 |
| S-R2 | 026orig `evidence_check` 新旧回归 | ⑥ 026orig 新 `evidence_check` failed（旧 pass），触发器为同区引用核对误伤 PIM 独立候选 c4 的“自然结构可解释/排除”说明；不是 synthesis 影响。 | 调查阶段检查器/提示行为回归，需在合 main 前评估是否修复检查器误判或提示措辞；当前只作为已知问题保留，未在本轮改调查逻辑。 |
| S-R3 | 新独立 synthesis 内部字段/编号泄漏 | 自动检查 2 defect：⑥ 026orig 出现 `local_manipulation` 字段；⑦ 026e 出现内部候选编号 `c1/c2`。 | 虽提示明确禁止内部字段/编号，模型仍可能偶尔泄漏；建议后续在独立 synthesis 提示强化或增加轻量格式检查/重试策略（本轮按用户要求不重写原始输出、不静默改写）。 |
| S-R4 | 新独立 synthesis 表述/证据精度 warning | 7 warning：③ 44747e、⑧ 016orig 出现“重绘”等编辑过程推测；④ 41587e 末句“图像整体真实但局部被修改”与冻结总体 Fake 存在措辞张力；⑤ 51724a 将 TruFor 强候选阈值写成“0.8+”（实际 strong 规则为响应≥0.75 且可靠性≥0.60）；⑦ 026e（c2 0.8145/0.635 为强候选）与 ⑧ 016orig（c1 0.8955/0.6545 为强候选）却称未发现强候选/强信号；⑫ Glide 泄漏 `confidence_mean/anomaly_peak/high_response_fraction` 字段名。 | 新 synthesis 仍需提示/SFT 对齐：冻结裁决表述口径、强候选事实、原始分数/阈值非概率、内部字段禁用；旧 synthesis 对照 defect/warning 20/8，新 2/7，已无机械照搬/重复/过短问题。 |
| S-R5 | 旧 synthesis 口径问题（历史对照） | 旧 synthesis 20 defects/8 warnings：内部 `c1`/E-id/协议标签、照搬 report/reasoning（多例 6-gram 0.7–1.0）、长度过短（35–136 CJK 字）。 | 独立 synthesis 已消除机械照搬与过短；旧对照保留作质量对比。 |
| S-R6 | 调查阶段截断/重试与成本上升 | 新调查截断 2→4、格式重试 3→4（受路径/轮次变化与提示变更影响），调查 tokens 32,082→32,322、调用 67→65；独立 synthesis 额外 +166.20 s（+9.01% 全流程）/+3,518 output tokens/+102,136 input tokens/12 calls；新全流程 1844.88 s（旧 1712.65 s，+7.72%）。 | 独立报告成本可量化且独立记录；是否压缩输入图片/token、减少无谓截断待后续优化，本轮不调整调查 2048 或 prompt 主体。 |
| S-R7 | 既有深判/SFT 问题仍在 | §14.138/§14.139 既有剩余问题未变：AutoSplice 局部检出、强候选采纳/证据权衡、PIM 自主复核收益、水印/自然结构局部 FP、200 图独立留出未做、SFT 轨迹未更新等。 | 审核通过并冻结双模式 Base 后按 §14.112 原 200 张做完整对照，再更新 §14.126 60 条 SFT 轨迹与 LoRA；原 200 张不入训练集。 |

### S.3 合入建议

- 独立 synthesis 工程链路与测试/审核页已就绪，12/12 独立调用成功、冻结保持 12/12、无协议标签/机械照搬、成本与调查统计分离、快判未触发；**但 12 张总体判对 10→9、026orig 证据引用检查回退、新 synthesis 2 defect/7 warning 未清，且未跑完整 60/200 图**。
- **结论：本轮不合并 main，保留 `codex/independent-synthesis` 等待用户审核**；审核重点为是否接受移除 verdict synthesis 字段后的调查行为波动、是否先修复 026orig evidence_check 误报与独立 synthesis 内部字段/强候选口径提示，再进行双模式 Base 冻结与 200 图统一对照。交付与入口见 `plan.md` §14.141、`EXPERIMENT_REVIEW.md` §13、`sft_data/deep_review_independent_synthesis_14141_20261215/README.md`。

### S.4 §14.141 后续修复后的完整问题清单（2026-12-16，实验分支 codex/independent-synthesis，未合 main）

说明：S.1–S.3 保留首轮 §14.141 快照作历史记录；本节为后续修复后的当前状态。本轮未调整快判、深判调查策略、专家阈值与调用逻辑，未新增独立 synthesis 控制器检查/格式重试/文本截断，未开展 SFT 或完整 60/200 图评测。

| 编号 | 项 | 当前状态 / 证据 | 剩余风险 / 后续 |
|---|---|---|---|
| S-5 | 同区证据引用检查按候选作用域 | **已修复并回归**：`controller.py` 按句内子句切分，候选 ID/精确 bbox 绑定到子句，无候选子句仅同句继承且遇另一候选即停止，句首共享子句归属首个点名候选，相邻无候选句仅在回指/泛化同区断言且仅提目标候选时附接；`claim_cited` 为候选 claim 文本内证据 ID；`_region_text_negates_same_region` 同步作用域；新增 6 项 `tests/test_same_region_scope_14141.py`（026 original 原始输出无误报、正确双专家 c2 通过、独立候选 c4 通过不借邻句、c4/c1 错误双专家引用仍被标记、否定总结不误触发）。 | 仅覆盖已定义模式，非形式化忠实性证明；真实错误引用检查保留；既有深判调查策略/门未改。 |
| S-6 | 026 original 完整深判复跑 | **验证通过**：2026-12-15 23:57:35–2026-12-16 00:01:46 CST 正式深判配置 + baseline60 缓存 + 更新检查器，`evidence_check` 旧 `failed`（1 条把相邻 c2 的描述误绑定为 c4 双专家支持）→ 新 `pass`（0 findings）；冻结裁决 Fake/Not tampered/High 不变，证据链保持，synthesis completed（9.898s、195 tokens、冻结字段保持）；调查 232.85s/总 242.901s。 | 复跑新 synthesis 未写局部数值（模型生成波动，非检查器问题）；无法证明所有可能表述全覆盖。 |
| S-7 | 独立 synthesis 自然化与系统术语泄漏 | **大幅改善**：`natural_report_v2` 自然化上下文 + 重写提示（918 chars / `4d725fd63c2b5f83`）；12 张 synthesis-only 重生成 v2（12/12 completed，0 截断/0 重试/0 协议，冻结保持 12/12，总 112.269s/均 9.356s）；系统术语/内部编号/字段/bbox 泄漏 12/12→0/12，具体编辑操作推断 5/12→0/12，自动检查 defect 2→0、warning 7→1；12/12 有主要整图分数数字，局部响应数字 11/12、局部可靠性数字 10/12。 | 仅通过生成提示与上下文组织改善，未加控制器检查/重试/截断；模型仍可能偶发遗漏或措辞波动（026 完整复跑未写局部数字）。 |
| S-8 | v2 报告长度与焦点样本残留 | **部分改善/残留**：平均中文字符 321.8→194.9（范围 123–236；200–400 内 10/12→5/12，7/12 低于 200，无超 400）；v2 唯一 warning 为 Firefly ② 123 字过短；016 original ⑧ 保留 .335、水印解释 .896/.543/.522 且与冻结 Real/Not tampered 一致，但未写出同区可靠性 .655 数字；②“AI风格化”、⑤“后期处理”仍属轻微推测语气但未虚构添加/替换/重绘/拼接/合成操作。 | 后续可继续通过提示/上下文（非硬截断或检查器）稳定到 200–400 字并补齐关键同区可靠性数字；⑧ 重点核对。 |
| S-9 | 审核工作台与验证交付 | **已更新**：`review/index.html` 覆盖 12 张（原图、v2 专家证据图、冻结裁决/推理/report、专家测量/候选归属、v1/v2 synthesis 并排、自动检查/术语/操作对照、耗时、上下文/提示/原始输出），顶部含 026 original 完整深判复跑卡片；本地相对路径、65 图片、无 ZIP；新增 `analysis_v2/`、`synthesis_v2/`、`rerun_026_original/`、`scripts/rerun_independent_synthesis_14141.py`、`scripts/compare_synthesis_v2_14141.py`。 | 仅 12 张代表样本；未做完整 60/200 图或 SFT。 |
| S-10 | 首轮调查行为波动与整体问题（未改） | S-R1/S-R6/S-R7 对应的调查标签/路径波动（相对旧 §14.138/§14.139 来源，总体 10→9、局部 8→9 等）来自首轮移除 verdict synthesis 字段后的调查提示变化，本轮未再修改调查逻辑；本轮 12 张仅复用 `run12` 冻结结果重生成 synthesis，026 original 完整深判复跑保持 Fake/Not tampered/High。 | 仍需用户审核后再决定双模式 Base 冻结与 §14.112 原 200 张统一对照；SFT 未开展，200 张不入训练集。 |

**当前结论**：同区引用检查误报已修复并通过 026 original 完整深判复跑（failed→pass）验证；独立 synthesis v2 已消除系统术语/内部编号/具体编辑操作虚构，冻结字段与证据链保持 12/12，耗时 112.269s；剩余问题为平均长度 194.9 字偏低（7/12 <200）、016 original 未列同区可靠性 .655 数字、Firefly 过短/轻微“AI风格化”措辞、Glide 无局部响应数字，以及首轮调查行为波动尚待审核。**不合并 main，保留 `codex/independent-synthesis` 等待用户审核。**

### S.5 §14.141 报告层修复状态（2026-12-16，同分支 codex/independent-synthesis，未合 main）

| 编号 | 项 | 状态 / 证据 | 剩余风险 |
|---|---|---|---|
| S-11 | 标签语义与证据归属修复 | **已实现（V3，natural_report_v3）**：移除 Fake→“非真实拍摄”映射；统一总体真实/假/不确定与局部 Tampered/Not tampered 含义；上下文将结构化测量置于调查理由之前，区分图级异常分数/全图峰值/区域平均响应/区域峰值/同区可靠性；增加关键测量核对、条件化写作要点与写作检查；提示1865 chars / `aad42ae1eeb5f3dd`。V2→V3 12 张冻结证据重生成：V3 12/12 completed、冻结保持 12/12、0 术语泄漏、0 自动 defect/warning、0 语义检查命中；平均 266.6 中文字符（V2 194.9），总耗时 141.485s（V2 112.269s）。 | 仅 12 张冻结证据验证（已完成）；完整 60 图回归随后执行并在后续章节记录。 |
| S-12 | V3 仍保留的表述边界 | ③/⑦/⑩等高 PROBE 样本仍可能以“非真实拍摄”辅助描述整图 AI 生成倾向，但总体标签均自然表达为假/存在整图 AI 生成或局部编辑证据；未发现低 PROBE 局部编辑样本被写成非真实拍摄。024 edited 184 字略短但不影响证据；Glide 无局部候选故无局部可靠性数字（不编造）。 | 后续 SFT/提示可继续收敛固定措辞；不新增控制器检查/截断。 |

### S.6 §14.141 完整 60 图深判回归与正式 Base 定型状态（2026-12-16，合并 main）

| 编号 | 问题/项 | 本轮结果 | 后续 |
|---|---|---|---|
| S-13 | 正式 Base 定型与合并资格 | 完整 60 图（两批30，10:36:25–12:34:02 CST）60/60、0 failures/0 protocol/0 verdict_validation_failed/0 evidence_check failed；总体 53/60（弃权4、真图FP2/24、Fake34/36），局部 T12/18、局部 FP3/42、未编辑局部对30/42、both40/60、IoU .4578/.4079；较 §14.138 C60（51/60、T8/18、FP2/42、both37/60、IoU .3472/.2998）总体+2、局部T+4、both+3、IoU明显改善；较 §14.130 F60（53/60、T9/18、FP4/42、both36/60）总体持平、局部T+3、FP-1、both+4；无系统性退化/新增工程故障，已合并 main 建立正式 Base。 | 正式深判 Base 配置：调查 §14.138 配置（Base 0c351dd0、BF16/greedy/non-thinking、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM 匿名路径、调查 2048、deep prompt 44,569/`8270f418371e3fea`）+ 冻结后独立 synthesis `natural_report_v3`（prompt 1865/`aad42ae1eeb5f3dd`、1024、单次无 Parser/重试/截断）；快判保持 §14.133 未改。 |
| S-14 | 独立 synthesis 60 图质量 | 60/60 completed、冻结字段/证据链保持 60/60；自动检查 0 defect/0 warning、语义检查 0 命中（图级/区域数值相近样本人工核对无混用）；平均 257.5 中文字符（184–373）；7/60 出现“阈值”一词（无内部字段/编号/bbox/协议泄漏）。 | 后续 SFT/提示继续收敛“阈值”等参考阈值措辞；无新增控制器检查/重试/截断。 |
| S-15 | 剩余准确率/局部问题 | 总体 53/60：总体丢失 3（genimage Real 3aac7d1b、51724a、016 orig）；局部漏检 045e/63067e/51724e/110gecko e 及 026e 局部 T 丢失；真图 FP 2/24（0857、67476a）；局部 FP 3/42（新增 SD15 836、081 ostrich orig，另 1 例）；PIM 8 次调用仅 1 次局部改变且为 FP、同区支持仅 0 次；截断/重试 9/9（较 C60 5/7 增加但无失败/耗尽）；路径变化 16。 | 列入后续 SFT/研究：AutoSplice 局部检出与 026e、水印/自然结构 FP、PIM 主动复核收益、调查行为波动；按计划复用 §14.112 原 200 张做横向对照并更新 §14.126 SFT 轨迹/LoRA（200 张不入训练集）；本轮不启动 200 图评测或 SFT。 |
| S-16 | 历史/子集范围 | §14.139 focus8 仅 8 张（非全量）；本轮同8子集 7/8（仅 016orig Fake/Tampered→Real/Not tampered 退化，局部改对；局部FP0/4、IoU .6079/.5189），§14.138 同8子集 8/8；§14.130 F60 作为历史基线 60 张。 | 统一表与逐图对照保存在 `full60/analysis/{report.md,summary.json,per_image.csv,per_image_changes.json}`，明确各版本样本范围。 |

## T. §14.142 正式 Base 200 图七组横向评测完整问题清单（2026-12-17，实验分支 codex/base200-full-comparison，未合 main）

本节为 §14.142 完整 200 图七组评测结束后的状态快照。基线 main/正式 Base 提交 `5d8e603a`；实验分支 `codex/base200-full-comparison` 最新提交 `2a6f4ddf` 及本轮文档/分析提交；运行目录 `sft_data/base200_full_comparison_14142_20261216/`。本轮只评测分析，未改运行时策略/专家阈值/提示词/控制器，未做 SFT，未合并 main。真值与掩码仅离线使用。

### T.1 完成度与工程结果

| 编号 | 项 | 结果 |
|---|---|---|
| T-1 | 数据与清单 | 严格复用 §14.112 锁定 200 张 JPEG-q95（manifest sha256 `1801031b…`）：GenImage/MNW/AutoSplice/Columbia/EditBench 各 40，Real 80/Fake 120，纯生成 60/真实底图编辑 40/生成底图再编辑 20，局部编辑 60/未编辑 140；四批各 50；200/200 路径与掩码离线评估完整；未混入其他 200 清单。 |
| T-2 | 七组完成度 | A/B/C/D/E/F/G 各 200/200、0 运行时/记录 failures；四批均为先专家 fresh cache→F→G→D→E→分析；batch1–3 自动完成，batch4 中断于 G 47/50 后断点续跑完成；每批提交推送，最终汇总 `summary.json/per_image.csv/per_image.json/report.md/analysis.md/cases.md` 与 `analysis/final/` 已生成；`PROGRESS.md` 最终 200/200。 |
| T-3 | 专家缓存与计时 | 本轮新建 `cache/` 每图真实冷推理一次（batch1 `--fresh-cache` 且核验 cached=False，未复用历史 cache）；A/B/C 实测冷推理均值/中位/P95：PROBE .79/.22/.69s、TruFor 7.63/7.34/10.78s、PIM .33/.23/.65s；Agent 只读缓存，缓存调查/独立 synthesis/缓存全流程/无缓存估算分列记录；无缓存估算按实际调用专家路径的 fresh 冷推理耗时和计算，不把缓存读取时间冒充专家推理。 |
| T-4 | 固定/自主程序控制 | D 由 `FixedDualMLLM` 强制 probe→trufor（工具池仅 probe/trufor，200/200 路径精确，无额外专家/重复执行）；E 强制 probe→trufor→pim（200/200 路径精确）；F/G 保持 current main 自主调用逻辑，匿名路径、正式 fast/deep 配置与独立 synthesis 均未改。所有 MLLM 输出本轮新生成。 |
| T-5 | 独立 synthesis 完成度 | D 200/0/0、E 197/0/3、G 200/0/0（完成/失败/跳过）；完成样本冻结字段与证据链保持 100%（200/200、197/197、200/200）；证据引用准确率 D .9969/E 1.0/G 1.0；自动检查缺陷 D0/E0/G0、warning D12/E0/G6；内部术语泄漏样本 D15/E19/G30；语义提示样本 D3/E7/G11；E 的 3 例跳过均为 `skipped_invalid_verdict`（不生成 synthesis，保留原 verdict/local 并按正式口径计入分母）。 |
| T-6 | 成本与显存 | 缓存全流程均值/中位/P95（s）：D 57.8/54.9/101.6、E 91.8/72.6/201.6、F 30.7/23.2/59.2、G 110.4/102.6/185.7；无缓存估算均值：D 66.2、E 100.5、F 35.4、G 118.8；格式重试/截断/预算耗尽：D 3/3/0、E 39/37/1、F 35/1/0、G 22/17/1；标签一致性失败/证据检查失败：D 0/6、E 2/10、F 0/19、G 0/3；峰值显存 max D28.09/E31.99/F26.10/G29.54 GB。 |

### T.2 结果与问题清单（保留全部已知问题）

| 编号 | 问题/项 | 本轮证据 | 影响/后续 |
|---|---|---|---|
| T-R1 | 总体准确率与弃权权衡 | 200 总体：D 161（弃权9）、E 154（3）、F 160（16）、G 150（25）、A 147（0）；A Fake 检出仅75/120（召回.625），B/C无总体裁决；E 真图FP 28/80 明显高于 D13、F10、G9、A8；G 弃权率12.5%（25/200），F 8%。 | D/F 是当前总体最高两档；E 高召回（.850）伴随高真图FP；G 高精度（.913）但弃权最多、总体低于 D/F 且配对不显著（G vs A +3 p=.761；F vs G F+10 p=.121）；作为 SFT 对照基线保留，不据此直接改运行时策略。 |
| T-R2 | 局部召回/误报与定位 | B 局部阳性39/60、FP16/140、热图命中54/60；C 阳性59/60、FP121/140、热图命中49/60；D/E/G Tampered 34/44/33，局部FP 12/39/11，局部弃权（编辑）4/5/14；全部编辑 IoU：B .504/.445、C .514/.448、D .386/.345、E .499/.443、G .383/.345；最终Tampered子集 IoU：D .681/.608、E .680/.605、G .672/.604；最终Tampered+定位正确 D33/E40/G30。 | PIM 高召回但高假阳性；TruFor/PIM 互补 union57/60、common miss3；Agent 的 final Tampered 定位更准但召回受结案/Uncertain影响；D/E/G 的“专家热图命中57/60”与“已调命中54/57/54”及“区域命中33/40/31”已在 report 分开，专家证据未直接等于最终 Tampered。 |
| T-R3 | 按数据集不均衡 | 总体：A 在 Columbia Fake 0/20、总体16/40；D Columbia 32/40、AutoSplice32/40、EditBench23/40；E EditBench26/40但 GenImage真图FP7/20、Columbia真图FP9/20；G EditBench22/40且弃权9/40；局部：B EditBench4/20、D EditBench2/20、E GenImage局部FP16/40、G GenImage局部FP5/40。 | 真实底图编辑（AutoSplice/Columbia）总体/局部明显好于生成底图再编辑（EditBench），EditBench 是 D/E/G 局部召回主要短板；GenImage/MNW 纯生成/真实图的局部假响应是 E/G 局部FP主要来源；后续 SFT/评测需按数据集/编辑类型分层检查。 |
| T-R4 | B/C 响应强度与可靠性 | B 未编辑140中 map>=0.5 假响应132/140，但图级 score>=0.5 仅16/140；B 高响应可靠性均值（编辑/未编辑）AutoSplice .594/.546、Columbia .850/.443、EditBench .497/.501，GenImage/MNW 无编辑；C 编辑/未编辑高响应面积均值 .170/.064、峰值均值 .951/.813（未编辑峰值中位 .896、P95 .996，接近饱和）。 | B 图级分数阈值与局部热图响应需区分；C 峰值在未编辑图上已接近饱和，不能当作总体真伪分数或可靠局部决策依据（本轮按 §14.112 仅 map>=0.5 局部阳性，report 已声明）；响应强度/可靠性按数据集写入 `summary.json` `per_dataset.local` 与 report §3.1。 |
| T-R5 | 自主调用路径与工具选择 | F 首调 probe186/trufor12/pim2，路径 probe95、probe>trufor59、probe>trufor>pim32、trufor12、pim2；单/双/三 109/59/32，均1.615次；G 首调 probe193/trufor7，路径 probe>trufor169、probe>trufor>pim24、trufor7，均2.085次；PIM 在 F34次（主动复核32、同区支持16、独立发现0、前后verdict变化2、local0）、G24次（复核24、同区11、独立14、verdict0、local变化2）；LAST CHECK G 触发194样本/343检查、后追调214、结论变化93（其中自主追调仅2、控制器反馈触发215）。 | F 的 PIM 使用率10.5%且无独立发现；G 的 PIM 24次中同区11/独立14，但 PIM 同区样本最终Tampered率0/11；G LAST CHECK 结论变化93/194说明复核影响大，同时带来214次追调与长时间；工具选择收益低于调用成本，适合作为 SFT 重点。 |
| T-R6 | 证据采纳瓶颈 | D/E/G 专家自身漏检均3，未调用可命中专家0，编辑漏判分别26/16/27 = 已调命中未采纳23/13/24 + 专家漏检3；专家命中但未判Tampered 23/57、13/57、24/57；未编辑高响应过滤 D115/139、E88/139、G92/139（E仍局部FP39、真图FP28）；TruFor高响应+高可靠采纳（Tampered率）D .561、E .649、G .456；E PIM同区采纳 .596，G 0/11。 | 主要瓶颈是证据采纳与最终裁决校准，不是专家漏检或未调用；E 过度采纳/假阳性校准差，G 高弃权/同区支持未采纳，D 在总体与局部间折中；SFT 应优先训练同区强证据采纳、可靠性/阈值语义、未编辑反例过滤与 Uncertain 校准。 |
| T-R7 | 深判 vs 快判 | F 总体160/200、弃权16、调用323、耗时30.7s，无局部能力；G 总体150/200、弃权25、调用417、耗时110.4s（3.60x，调查99.8s+synth10.5s），提供局部 Tampered/定位与结构化报告，但局部T仅33/60、编辑弃权14；F vs G 配对本轮 F 净胜+10 p=.121。 | 当前深判相对快判的额外成本没有换回总体提升，局部也未优于单专家PIM/TruFor热图召回；若需要局部能力再优化深判，否则快判已具更低成本与更高确定准确率（F确定准确率 .870、覆盖率 .920）；不在本轮改配置。 |
| T-R8 | §14.112 历史对比与差异 | 历史 fast 160/200（弃权19、FP10、Fake94、调用329、总耗时4271.2s）↔本轮 F 160/200（弃权16、FP10、Fake95、调用323、缓存全流程均值30.7s）；F 逐图新挽回8/新丢失8；历史 auto_deep 156/200（弃权17、FP9、局部T28、局部FP12）↔本轮 G 150/200（25、9、33、11；新挽回11/丢失17、新真图FP3/移除3、局部新挽回10/丢失5、新局FP8/移除9）；历史 fixed_deep 166/200（弃权2、FP15、局部T50、FP42）↔本轮 E 154/200（3、28、44、39；新挽回6/丢失18、新真图FP13、局部新挽回5/丢失11、新局FP17/移除20）。历史 Base `176b0368`、RTX4090、fast prompt 27754、deep prompt 40758/1024、旧 `FixedThenQwen`、无冻结后独立 synthesis；本轮 Base `5d8e603a`、RTX4080 SUPER、3工具 deep 44569/2048+独立 synthesis/1024；证据路径同锁定 manifest/匿名映射但缓存分别历史/新 fresh cache；历史无 D 固定双专家臂。 | 历史与当前配置/报告层/控制器均不同，差异不能归因为单一机制；历史 auto_deep/fixed_deep 整体正确更高但局部召回/FP权衡不同，当前更严格 report/synthesis/LAST CHECK 行为与提示变化可能提高弃权与假阳性；保留逐图差异供评审，不把历史值当同口径冠军。 |
| T-R9 | 工程失败/格式预算异常 | E：`eb_gen_048_cat__original` budget_exhausted + synthesis skipped（no_parseable_conclusion）、`genimage__Real__c1fd7045-...-q95` 与 `eb_gen_057_ostrich__edited` verdict_validation_failed（synthesis skipped）；G：`eb_gen_073_dog__edited` budget_exhausted；E 格式重试39/截断37/预算1、标签一致性失败2/证据检查失败10；D/F/G 证据检查失败6/19/3；F重试35/截断1；G重试22/截断17/预算1；D重试3/截断3。峰值显存 E31.99GB/G29.54GB/D28.09GB（4080 SUPER 32.7GB 上限余量小）。 | 全部 800 条 Agent 运行均保留记录、0 终态 runtime failures；E budget/validation 异常导致 3 例无 synthesis（已单列并保留在总体/局部分母）；格式重试/截断集中在 E/F/G，后续可优化提示/长度/约束但本轮不改运行时；E 显存接近上限，后续若批量/多任务并发有 OOM 风险，需继续单任务单卡运行并监控。 |
| T-R10 | 独立 synthesis 质量残留 | D citation .9969、warning12（unmeasured_expert_as_measured10、unsupported_decimal_claims2）、术语泄漏15/200、语义提示3/200；E 完成197/197引用准确1.0、warning0、术语泄漏19、语义提示7；G 引用1.0、warning6（unmeasured3、possible_unsupported_edit_process3）、术语泄漏30、语义提示11；E skipped3例无synthesis（1 budget/no_parseable、2 validation）单列。 | 引用准确率高但内部术语/“未测量专家当已测量”/具体编辑过程推测仍有残留，尤其 G 术语泄漏30/200；作为后续 SFT/报告层提示优化项，不在本轮修改 `natural_report_v3` 或增加控制器硬检查。 |
| T-R11 | D 提示与工具池差异 | D 固定双专家工具池仅 probe/trufor，deep prompt 40,808 chars / `4822441f6425df4f`，E/G 三工具 44,569 / `8270f418371e3fea`；F fast 27,754 / `7d4bfa117fab7a84` 与历史一致。 | 这是按“固定双专家不得额外调用PIM”的评测实现（以 `FixedDualMLLM` 强制且工具池隔离）；D 与 E/G 的差异除 PIM 外还含提示文本长度/字段（2工具 vs 3工具），report/analysis/known issues 已注明；若未来评审要求完全同3工具提示+仅阻断调用，可新增对照小实验，不改变本轮结果。 |
| T-R12 | 范围/交付与未做事项 | 只做评测分析：未改 runtime、阈值、提示、控制器；未做 SFT/LoRA；未合并 main；200 张不入训练集；`analysis/` 保留各阶段进度快照，最终权威以根目录 `summary.json/report.md/analysis.md/cases.md/per_image.*` 与 `analysis/final/` 为准；历史 §14.112 参照为分支 `exp/base200-baseline-20261208` commit `3d684271` 的 `reference_14112/` 副本。 | 等待用户评审该实验分支与结果；评审通过后再按 §14.126 更新 60 条 SFT 轨迹/LoRA，并保持这 200 张为统一留出评测集；本轮不合并 main。 |

**当前结论**：§14.142 七组 200 图全量基线已完成并提交推送实验分支，运行时 0 failures；D/F 总体最高（161/160，F 更快且无局部能力），E 高召回但真图/局部假阳性与预算/校验异常最多，G 自主深判提供局部能力但弃权/成本最高且总体未超 D/F；主要瓶颈为证据采纳与裁决校准，PIM 互补需以更严格证据采纳与假阳性抑制为前提；历史 §14.112 对照已标注配置/提示/证据路径/口径差异与逐图得失；保留完整问题清单，不合并 main，等待评审。

## U. §14.142 统计口径修正（v2，2026-12-17，实验分支 codex/base200-full-comparison，未合 main）

本节为基于 §14.142 原始 records/traces/专家测量离线重算后的增补问题清单；未重新推理、未改运行时/提示/控制器/专家/阈值。旧版统计与脚本保留于 `sft_data/base200_full_comparison_14142_20261216/legacy_v1_14142/`（含 `legacy_final/` 与 `analyze_base200_14142_v1.py`）和 `scripts/analyze_base200_14142_v1.py`；§T保留为v1历史快照，其中E组与PIM/定位/自主旧口径以本节v2为准。

| 编号 | 项 | 修正结果 / 证据 | 剩余风险 / 后续 |
|---|---|---|---|
| U-1 | 无效裁决/无可解析/运行失败计分 | **已修正**：统一按correct/error/active_abstain/protocol_failure/runtime_failure拆分（总分母200）。E 3例协议失败：`eb_gen_048_cat__original`（no_parseable_conclusion，raw Uncertain/None）、`genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95`（verdict_validation_failed，raw Real/Tampered）、`eb_gen_057_ostrich__edited`（verdict_validation_failed，raw Real/Tampered；校验曾纠正local_tampered_overall_not_fake后budget_exhausted失败）；原始输出与raw候选保留于records/traces，不计正确/不计有效错误/不计主动弃权。E总体正确153/错误42/主动弃权2/协议失败3/运行失败0；E局部正确132/错误49/主动弃权16/协议失败3/运行失败0；其余A/D/F/G/B数值不变；运行失败0。 | 无效裁决的根因仍是2例verdict_validation_failed/预算耗尽与1例no_parseable_conclusion，本轮仅修正离线统计不修运行时；建议后续SFT/协议健壮性单独处理，不混入主动弃权率。 |
| U-2 | 报告列名/五数据集独立表 | **已修正**：原“总/局”混列删除；report §3 独立表1总体（正确/准确率/Fake检出/Real判对/真图误报/主动弃权/协议失败/运行失败，全部标分子分母，N/A如B/C无总体、EditBench无Real）、表2局部（检出/未编辑FP/编辑与全部局部弃权/局部F1含TP/FP/FN分母；GenImage/MNW编辑n=0为N/A；C正式局部裁决N/A）、表3总体+局部同时判对（D136/E116/G109，分母200，含五数据集）、表4五数据集定位命中与IoU；C PIM高响应单列2.3表，不与正式篡改裁决混同。 | 表结构已固定为修正版口径；旧版表继续保留在legacy_v1_14142/仅作对照，不用于新汇报。 |
| U-3 | 单专家与Agent口径 | **已修正**：A PROBE总体真假147/200（FP8/80、Fake75/120、AUROC .8142/AP .8905）与整图AI生成来源检测分列：来源TP61/80、FP22/120、准确率.7950、P/R/F1 .735/.762/.749、BA .7896、AUROC/AP .890/.8155，四子类pure_generated50/60、generated_base_edited11/20、real_base_edited14/40、real_original72/80；B TruFor图级score>=0.5判定TP39/FP16/FN21/TN124（正确163/200）与异常图定位命中54/60分列；C PIM map>=0.5改名“存在高响应区域”：编辑覆盖59/60、未编辑121/140、面积fraction均值.1703/.0642、峰值均值.9511/.8127、定位命中49/60、全编辑zero IoU .5054/.4405、非空n59 .5140/.4479；C正式局部裁决/F1/最终Tampered N/A。 | B未编辑map高响应132/140但图级score通阈仅16/140、C未编辑高响应比例86.4%且峰值接近饱和，仍仅作响应统计不作篡改裁决/总体分数；后续SFT/报告继续禁止等同解释。 |
| U-4 | 统一定位口径 | **已修正**：主分母全部60编辑图，无有效预测区域/无效裁决IoU=0，bbox IoU>=0.1命中；专家原始热图命中（B TruFor54/60；C PIM49/60；D/E/G TruFor54/PIM49/任一57）、Agent实际调用命中（D54/E57/G54）、Agent输出区域命中（D33/E39/G31）、最终Tampered+定位正确（D33/E39/G30）、全部编辑IoU（B .5037/.4445、C .5054/.4405、D .3861/.3447、E .4880/.4336、G .3833/.3446）、非空区域IoU（B n60 .5037/.4445、C n59 .5140/.4479、D n34 .6814/.6082、E n43 .6809/.6050、G n35 .6570/.5908）、最终Tampered子集IoU（D n34 .6814/.6082、E n43 .6809/.6050、G n33 .6717/.6039；B/C N/A）分列。Uncertain保留候选计入输出区域命中/全部与非空IoU但不计入最终Tampered+定位正确/最终子集；G另1例有效Not tampered保留候选命中（`eb_gen_018_letter_style_real__edited`, IoU bbox/mask .8320/.7485；计入输出区域命中31 vs 最终Tampered+定位30），无效裁决预测区域不计入定位指标。 | E无效裁决使E定位命中/最终Tampered+定位40→39、全编辑IoU由.4987/.4434→.4880/.4336、最终子集n44→43；C主口径由旧非空.514/.448改为全60zero.5054/.4405；B/D/G数值不变；定位得分仅在有效输出上评估，无效输出保留raw供追溯。 |
| U-5 | 自主调用统计复核 | **已修正**：按控制器事件+trace全量消息与Parser分类（非只据最后一条System）。D固定程序400请求/400执行；E固定程序600/600 + 1次协议纠错后probe重复请求（跳过，0执行），总请求601/执行600/重复跳过1；F自主首调200、自主补测3、控制器复核建议后模型自选120（fast_real_review86/local_review_hint31/preclose_closing_gap3）；G自主首调200、自主补测2、复核建议后自选214（LAST CHECK209+local_review_hint5）、协议纠错要求后动作1；不可用0/失败0/协议拒绝0/只写拒绝0/无法可靠区分0；malformed/未闭合协议轮E7/G2单列；逐样本事件与executed_order 0不匹配。控制器明确指定具体专家调用=0；F 120、G 215旧feedback计数已拆分（G 215=214复核建议后自选+1显式纠错要求）。 | 工具选择行为问题仍存在：F PIM使用率低/独立发现0；G LAST CHECK触发194样本343检查、后追调214、结论变化93；E纠错后重复请求白耗1轮；后续SFT重点为工具选择与复核效率，不改本轮自主统计。 |
| U-6 | 修正前后差异与结论影响 | **已生成** `v1_v2_diff.md/json`（最终45项数值/新增分类差异，含BA统一口径）。E总体154→153/主动弃权3→2/错误43→42/协议失败0→3；E局部TP44→43/FP39→38/主动弃权全部17→16/错误50→49/协议失败0→3/正确133→132；E相关定位与IoU变化；C全部编辑IoU主口径变化；E相关配对检验与历史逐图计数微调；其余A/B/D/F/G数值不变。核心结论不变：D/F总体最高；E高召回但高假阳性且协议失败3；G高弃权/高成本；PIM互补定位存在但净收益被假阳性/采纳抵消；主要瓶颈为证据采纳与最终裁决校准；F快判成本最低、深判相对快判成本收益不划算。 | 评审以v2根目录产物为准；legacy_v1_14142/保留旧口径用于审计对照。 |
| U-7 | 仍然保留的准确率/质量/工程问题（v2数值） | E：真图FP28/80、未编辑局部FP38/140、未编辑高响应过滤Not tampered88/139、局部TP43/60、3例协议失败、synthesis完成197/跳过3、重试39/截断37/预算1、显存峰值31.99GB；G：总体弃权25/200、局部弃权51/200（编辑14/60）、耗时110.4s(3.6x)、术语泄漏30/200、LAST CHECK后追调214/结论变化93；D：EditBench局部TP2/20、生成底图编辑局部TP2/20；三组专家自身漏检均3、未调用可命中0，漏判主体为已调用命中未采纳23/13/24；PIM同区采纳E63/109、G0/11（三组中PIM同区最终Tampered63/109/0）；B EditBench图级异常分数判定TP4/20、C未编辑高响应121/140；合成warning D12/G6、语义提示D3/E7/G11；B/C响应局限、D提示40808 vs E/G44569差异仍在。 | 作为后续SFT/运行时优化与评审问题清单；本轮未改运行时、提示、阈值、控制器、未做专项错例分析、未做SFT/千图、未合 main。 |
| U-8 | 交付/保留与验证 | 修正版：`summary.json`（schema v2_corrected_offline）、`per_image.csv/json`（新增raw/outcome/failure_reason/valid_output等）、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md/json`、`PROGRESS.md`、`analysis/final_corrected/`及更新`analysis/final/`、`batch*/comparison/`；旧版：`legacy_v1_14142/{summary.json,report.md,analysis.md,cases.md,per_image.*,PROGRESS.md,analyze_base200_14142_v1.py,legacy_final/}`；脚本 `scripts/analyze_base200_14142.py`（v2）与保留的 `scripts/analyze_base200_14142_v1.py`；原始records/traces/专家测量未改、200图未重跑；`pytest -q` 1933 passed/6 skipped/2 warnings（97.16s）；未合并main。 | 等待用户评审；评审通过后再决定是否更新 SFT/运行时，不把旧统计混入新汇报。 |


### U.1 Balanced Accuracy统一口径与正式Base 200图基线合入main（2026-12-17）

| 编号 | 项 | 结果/说明 | 后续 |
|---|---|---|---|
| U-9 | BA正负类分母统一 | **已修正**：TPR与TNR均以对应真值全部样本为分母，主动弃权/协议失败/运行失败留分母；确定答案准确率/覆盖率保持单列。总体BA：A .7625、D .8042（TPR .8083/TNR .80）、E .7437（.85/.6375）、F .8021（.7917/.8125）、G .7417（.7833/.70）；局部BA：B .7679、D .6976、E .6762、G .6036。`summary.json` schema升级 `base200_seven_group_14142_v2_1_ba_fixed/1`、stats_version `v2.1_corrected_ba`；`v1_v2_diff.md/json` 共45项差异；旧版 `legacy_v1_14142/` 与BA前V2快照 `legacy_v2_pre_ba_14142/` 保留。 | 统计口径以main中v2.1文件为准；未改变任何样本outcome/协议失败/定位/自主事件计数，仅BA/报告v1→v2差异更新。 |
| U-10 | 正式Base 200图基线与main合并 | **已完成**：评测脚本、最终修正statistics/逐图对照、report/analysis/cases/v1_v2_diff、小体积legacy统计与文档合入main并推送origin/main；大体积原始records/traces/阶段快照/图片/掩码/缓存保留在实验分支 `codex/base200-full-comparison`，main内 `sft_data/base200_full_comparison_14142_20261216/DATA_SOURCES.md` 记录原始分支、提交与数据路径；保留原实验分支与历史提交，无PR。 | 作为后续SFT/诊断的正式Base 200图开发评测基线；后续深判弃权诊断在 `codex/deep-abstention-diagnosis` 进行，暂不实施修复。 |


> 历史衔接说明（2026-12-18，当前分支 `codex/deep-investigation-state`）：以下 §V（§14.143）与 §W（§14.144）来自 `codex/deep-abstention-diagnosis`，为保留历史问题编号和完整清单而纳入当前分支文档；当前分支不继承 §14.144 的运行时代码与提示词修改，§14.145 的独立调查状态问题清单见下方 §X。

## V. §14.143 深判过度弃权专项诊断（2026-12-17，诊断分支 `codex/deep-abstention-diagnosis`，仅诊断未改运行时）

基于 main `5b32d5cd`（§14.142 v2.1 正式 Base 200 图基线）和原始数据分支 `codex/base200-full-comparison` commit `4a99d8f4`，离线复用已有 33 张（D 总体+局部正确、G 局部 Uncertain） traces/records/专家证据；未改 `main.py`/`state_machine/`/`mllm/`/专家/阈值/提示/控制器，未重新推理。交付 `sft_data/deep_abstention_diagnosis_14143_20261217/{diagnosis_report.md,per_image_comparison.md,per_image_comparison.csv,per_image_comparison.json,summary.json}` 与 `scripts/analyze_deep_abstention_14143.py`。

| 编号 | 项 | 诊断结果 / 证据 | 剩余风险 / 后续建议 |
|---|---|---|---|
| V-1 | 证据等效性与 PIM 不可比 | 33/33 PROBE 证据 JSON 相等；TruFor 证据 JSON 去掉 G 独有 `candidate_followup_hint` 后 33/33 相等，分数/候选/响应/可靠性/strong_candidate 与投递图片 SHA-256 全一致；D 工具池仅 probe,trufor；G 12 张额外 pim 证据不可与 D 同证据比较。 | 专家证据质量不是 33 张差异来源；后续 D/G 对照需注明 PIM 独有与提示差异，不能简单归为“自主性”效应。 |
| V-2 | 首裁与弃权阶段、无正确→Uncertain 退化 | G 33/33 首次 verdict 发生在仅 probe 后（零局部调用）：局部 Uncertain 32/33（未编辑 28/28 + 编辑 4/5），#33 首裁错误 Not tampered（编辑）；**0/33 首裁局部正确**。G 局部轨迹 32/33 全轮 Uncertain，仅 #33 错误 Not tampered→Uncertain（补测新证据后，不是复核改判）；总体 correct 23/active_abstain 8/error 2（#15/#33 总体 Real）；D 首裁=终裁 33/33 正确、标签变化 0/33。 | 原假设“原本判对、复核后退化”在 G 首裁数据中不成立（0/33）；应修过度过早弃权及补测后不收敛，而非仅修复核环节。 |
| V-3 | 主因分类（互斥 33） | A1 无 TruFor 高响应候选仍 Uncertain=4（#1,#11,#16,#25）；A2 TruFor 有候选但均非强候选“两不靠”Uncertain=26（未编辑 24 + 编辑 #05/#24；未编辑同路径14、PIM路径10=PIM无自有候选3/自有非强5/自有强2）；A3 TruFor 强候选被画面自然/无可见编辑否定=3（编辑 #15,#31,#33）。 | 优先级：先修共享规则冲突/G上下文（A1/A2），再以 SFT 修强候选采纳（A3）与非强/未编辑校准；勿过拟合 33 选择性样本。 |
| V-4 | 未编辑 Not tampered 门槛过高与提示冲突 | 28 未编辑：TruFor 候选数 0:4/1:6/2:2/3:16，strong=0，分数>=0.5 仅 #10；G 终裁 Not tampered 0/28 vs D 28/28。G 终裁 27/33 提证据不足/未达强、19/33 提无法排除/无法确认、4/33 明确不足以支持 Not tampered/不能证明未编辑、28/33 提画面自然/无可见痕迹、16/33 引用强候选阈值。共享 RULE 5（`mllm/message_builder.py:682`）支持低分/无高响应→Not tampered，但 `CANDIDATE_EVIDENCE_POLICY_CN`（`state_machine/candidate_policy.py:75-104`）与 G hint（`controller.py:828-834`）允许“证据不足/疑点未解决→Uncertain”并要求所有 material 候选被解释，形成冲突。 | 建议统一规则优先级与措辞：非强候选无具体支持编辑依据时按 Not tampered 定义落定；Uncertain 必须写具体缺失证据；D 16/28 同样说证据不足仍落 Not tampered 作为同证据反证。 |
| V-5 | 编辑图强候选被否定 | 5 编辑图：3 强候选（#15 .820/.724、#31 .935/.619、#33 .995/.986，strong=True）均被 G 以“原图自然/无可见编辑痕迹/可能生成纹理”拒绝并 Uncertain；#15/#33 总体判 Real（error），#33 首裁还错误 Not tampered。D 依据强候选规则均 Tampered/Fake。另 2 非强（#05 .752/.471、#24 .696/.496）D 接受 Tampered、G Uncertain。 | 违反共享强候选规则，属 SFT 重点（强候选一致性），须保留具体非内容结构（可见水印/logo）例外；非强编辑仅 2 例不可推为“非强一律 Tampered”。 |
| V-6 | G 上下文/控制器独有差异 | 系统提示 D 40808 chars/2工具 vs G 44569 chars/3工具（仅 PIM 说明 +3761 chars）；G 独有 `candidate_followup_hint` TruFor 29/33、PIM 9/12，`local_followup_hint` 33/33（建议可调 PIM），状态持续 `pim：尚未测量`；D 0 hint、无 PIM。G LAST CHECK 50轮/78检查（coverage_review 33、closing_consistency 23、closing_gap 12、local_closing 10），42轮 retest、6轮 rewrite；D 28轮/29检查（candidate_exclusion 26、local_closing 2、coverage_review 1）全部 final rewrite-only。G 首裁覆盖复核 33/33 后均补调 trufor；12 张 PIM 路径补调后 0 转确定。 | 非自主上下文差异混入 D/G 对照；建议评估限制/统一 hint、明确一位局部测量已覆盖局部问题、修正 `_LOCAL_MISSING_GENERIC` 负向前瞻 `(?!工具)`（`controller.py:691,918`）漏检“局部工具未测量”（G 4 例终裁仍出现）。 |
| V-7 | PIM 路径与假响应风险 | G 12 张 PIM 全为未编辑；PIM 无自有候选 3（#8,#14,#18）、自有非强 7（#11,#12,#13,#21,#23,#25,#30）、自有强 2（#20 0.915/#26 0.956≥0.90 strong=True）；合并同区候选 3（#12,#21,#30）；全部最终仍 Uncertain。 | PIM 在未编辑生成图可出现强响应；不可简单强制 PIM 强→Tampered（会新增 2 例 FP），需结合原图内容/空间/同区校准；也不应既不 Tampered 又不 Not tampered。 |
| V-8 | 诊断交付、限制与状态 | 交付诊断报告、33 张逐图对照（md/csv/json 完整保留 MLLM 与控制器原文）、summary.json；离线脚本可重跑；所有数据来自已有 traces/records，未重新推理；未修改运行时，未做新评测/SFT/千图；分支提交推送并停在诊断阶段。 | 等待用户确认后再决定修复；建议 P0 控制器/证据投递/提示一致性，P1 SFT（强候选、未编辑非强、工具状态、PIM 校准），P2 控制变量的专项回归验证。 |

## W. §14.144 深判局部裁决语义统一实验后的完整问题清单（2026-12-18，分支 `codex/deep-abstention-diagnosis`，未合 main）

基于 §14.143 诊断实施路线图第 1 项：只统一深判局部提示/证据/反馈措辞（提交 `9ad45aca`），不改控制器触发逻辑、阈值、调用策略、标签、快判与独立 synthesis 提示；原 60 图同条件对照（基线复用 §14.141 main 对应结果，运行时文件 `git diff` 为空；新版运行 60/60、0 failures）。交付见 `sft_data/deep_local_semantics_14144_20261218/` 与 `scripts/analyze_local_semantics_14144.py`。**本轮不合并 main，不实施第 2–10 项（独立调查状态/阶段分离/SFT/200 图/千图）。**

| 编号 | 项 | 实验结果 / 证据 | 剩余风险 / 后续建议 |
|---|---|---|---|
| W-1 | 总体结果回退 | 总体正确 53→49/60（−4，.8833→.8167），BA .868→.7917（−.0763；TPR .9444→.9167，TNR .7917→.6667）；真实图判对 19→16、真实图 FP 2→2/24、Fake 检出 34→33/36、Fake 主动漏检 1→2、总体弃权 4→7；both 40→40；定位 bbox/pixel IoU .4578/.4079→.3266/.2748。 | 语义统一未带来总体收益；不建议按当前形态合入 main。需审核后修强候选/总体一致性与非强候选边界，再进入第 2/3 项或 SFT。 |
| W-2 | 局部弃权减少与正确率/召回 trade-off | 局部弃权 10→2（−8）；原 10 张局部 Uncertain 全部转确定：7 正确（均未编辑 Uncertain→Not tampered：ADM 161、3aac、67476 authentic、51724 authentic、columbia canonxt19/11 authentic、024 cat original）、3 错误（026 bird edited→Not tampered 漏检；Glide、eb70b946→Tampered 未编辑 FP）；原正确 Tampered 退化 5（41587 edited、67476 edited、columbia canonxt15 edited、081 ostrich edited→Not tampered；024 cat edited→Uncertain）；原漏检编辑图仅 55762 edited→Tampered 修对；原 Not tampered 正确→Uncertain 1（44747 authentic）。局部正确（全 60）42→47（+5，新增判对 11/丢失判对 6），但编辑图 TPR .6667→.4444、漏检 5→9、局部 BA .6905→.6865、IoU 降 .1312/.1331。 | 局部正确数净增主要来自未编辑 specificity；不能视为“减少弃权真正提升了局部裁决能力”。后续若继续，应把编辑图召回/定位与未编辑弃权分开验收，并考虑第 2 项调查状态/第 3 项阶段分离或 SFT。 |
| W-3 | 强候选仍被自然外观/无痕否定 | 新版强候选存在但终裁非 Tampered 9 张（基线 6）；自然外观/无痕命中 2 张：41587 edited（TruFor c1 0.877/0.777 强候选，模型明确承认强候选后以低 PROBE、光照反射压缩等自然现象推翻 → Not tampered/Real，旧 T/Fake 正确→新漏检+总体错）；SD15 836（c1 0.776/0.650、c2 0.757/0.799，以镜框自然结构/无明显内容编辑否定 → Not tampered；真值 Not tampered，旧局部 FP→新对，但理由仍违反强候选优先级）。 | 语义已明确自然外观/无可见异常/低 PROBE 不能否定可靠局部证据，但模型仍未遵守；需在提示/阶段协议/训练中强化强候选采纳并处理“局部 Tampered 必须总体 Fake”与低 PROBE 冲突。 |
| W-4 | 强候选未讨论/误称非强/水印排除造成漏检与侧效应 | 结构/水印解释强候选 5 张：081 ostrich original/edited（Parti ImagenSR 水印；edited 旧 T→新 Not 漏检）、026 bird original（Imagen 水印；Not tampered 正确，但文字错误声称“三个候选均未达到强候选”，实际 c2 0.889/0.656 为强候选）、016 original（Imagen 水印；局部 Not tampered 正确，总体 Real→Uncertain）、SD15 836；强候选未讨论/引用 3 张：e283（忽略强 c1；Not tampered 正确）、026 edited（旧 Uncertain→新 Not tampered 漏检，忽略强 c2）、024 original（旧 Uncertain→新 Not tampered 正确，忽略强 c2）。 | 水印/非目标结构解释本身允许（需位置/形状/匹配），但“误称非强/漏读强候选/未讨论”是证据理解与审计缺口；可加入结构化候选引用强制或 SFT。 |
| W-5 | 非强候选阈值边界过宽导致编辑漏检 | 67476 edited（TruFor c1 0.750/0.414 非强；旧 T 正确→新 Not 漏检）、columbia canonxt15 edited（候选 0.566/0.605 等非强；旧 T 正确→新 Not 漏检，总体 Fake→Real）、024 cat edited（0.798/0.435 非强；旧 T 正确→新局部 Uncertain；总体 Fake 保持）均受“有效测量+证据不足+无实质疑点→Not tampered”影响；反例 55762 edited（0.854/0.546 非强→新 Tampered 修对）与 Glide（PIM 0.838 非强→Tampered 新局部 FP）显示非强边界执行不一致。 | “非强→Not tampered”使旧正确编辑图漏检+4；需审核非强候选/中等可靠性（尤其响应高但可靠性中等）与视觉/内容证据的裁决边界，不能仅靠删除弃权优化；避免为压弃权把编辑图推向 Not tampered。 |
| W-6 | 总体 Uncertain 副作用与低 PROBE Real 退化 | Real 真值 3 张 de2be2cc、62b0de4a、columbia canon18 authentic 由旧 Real 正确→新总体 Uncertain（局部均 Not tampered；模型称 PROBE 低分不单独建立 Real）；Real 真值 1 张 eb70b946 由 Real→Fake（强候选 c1 0.773/0.858 接受导致局部 Tampered；旧 Uncertain→新局部 FP+总体 FP）；Real 0857 旧 Fake→新 Uncertain（旧 FP 消除但未判对）；Fake 真值 016 original 旧 Real→新 Uncertain；columbia canon18a 经 PIM 后仍 Uncertain。 | 局部语义改动未隔离总体判定，导致 Real 正确 −3、总体弃权 +3；后续需检查总体语义与局部修改交互，收敛总体 Uncertain 条件，避免“低 PROBE+局部 Not tampered→总体 Uncertain”。 |
| W-7 | Fake 主动漏检与总体/局部强候选冲突 | 41587 edited、columbia canonxt15 edited 由 Fake 正确→新 Real（Fake 主动漏检 1→2）；eb70b946 强候选在 Real 图接受导致新 FP；Glide 旧 Uncertain→新 Fake/Tampered（总体正确但局部 FP，PIM 触发 Uncertain/Not→Fake/Tampered）；旧 FP 3 已移除（SD15 836、0857、081 ostrich original→Not tampered），但新增 FP 2（Glide、eb70b946）。 | 强候选采纳在编辑真图/真实图上校准不足：接受强候选可能救回/误伤，拒绝强候选可能漏检/修 FP；需分层校准（含 PROBE 低分强候选编辑图、真实图强响应）。 |
| W-8 | 调用结构变化、PIM 减少与重复跳过 | 实际专家调用 123→122；模型工具调用请求 123（含 Midjourney_v7 对已测 trufor 重复请求 1 次被控制器跳过：请求 probe>trufor>pim>trufor，实际 probe>trufor>pim）；首调 probe/trufor 55/5→58/2；单/双/三 4/49/7→2/54/4；LAST CHECK 后实际补测 60→59（trufor 55/pim 5→trufor 57/pim 2）；自主追调（首裁前）0→1（trufor）；自主补测（首裁后）实际 3→2（请求 3，含 1 跳过）；PIM 样本/调用 8→4（均后续复核：LAST CHECK 后 5→2、自主补测 3→2），指定区域 1→0、同区支持 0→0、独立候选 4→4；PIM 前后局部改变 1→2、总体改变 0→1；PIM 最终局部正确 1/8→2/4、总体正确 6/8→2/4。 | PIM 调用减少且收益不稳定（Glide 触发新 FP、Midjourney_v7 修正 Uncertain→Not tampered；44747、canon18 未改判）；重复 trufor 请求显示模型未遵循已测状态，后续需状态/阶段控制（第 2/3 项）。 |
| W-9 | 首裁、局部测量后首裁与终裁变化 | 首裁前未做局部测量 55→57/60；首裁局部 Uncertain 39→48、Not tampered 16→7、Tampered 5→5；首裁局部正确 18→10，首裁局部≠终裁 30→48；局部测量后首裁局部正确 42→48；局部测量后首裁≠终裁局部 0→1（Glide 经 PIM Uncertain/Not tampered→Fake/Tampered）、总体 0→3（Glide、columbia canonxt11 edited、columbia canon18 edited）；终裁局部正确 42→47。 | 新语义使模型更多在局部未测时先 Uncertain 而非草率 Not tampered（可能正向），但首裁正确下降、局部测量后仍有 PIM/复核引发总体或局部翻转（Glide 局部由对变错）；第 3 项阶段分离可减少早裁；需在后续实验控制。 |
| W-10 | 成本、硬件差异与 synthesis 新 warning | 轮次 292→304（+12）、model_call_attempts 301→313；LAST CHECK 样本 57→59、消息 105→115、检查 134→155；耗时 调查 6392.15→7355.49s、synthesis 624.54→692.36s、端到端 7020.64→8053.41s（+1032.77s，+14.7%；均值 117.01→134.22s；GPU 标签基线 RTX 4080 SUPER 32GB vs 新 NVIDIA vGPU-32GB，同为 32GB/torch 2.5.1+cu124/CUDA 12.4/transformers 5.14.0，耗时差不能全归因提示词）；格式重试/截断 9/9 不变，协议/validation/evidence_check 失败 0；独立 synthesis 60/60 completed、冻结/证据链保持 60/60、defect 0、warning 0→2（de2be2cc unmeasured_expert_as_measured；canon18 authentic repetitive_phrasing）、语义命中 0→2（081 edited、026 original“AI生成图像常”泛化）、jargon 7→6。 | 无额外专家调用但轮次/LAST CHECK 与时间上升；GPU 标签差异限制耗时归因，后续第 8 项固定环境后再做效率比较；synthesis warning 属生成文本波动/输入变化，后续 SFT/提示稳定化关注。 |
| W-11 | 交付、边界与状态 | 交付 `sft_data/deep_local_semantics_14144_20261218/{README.md,run_config.json,prompt_deep_before.txt,prompt_deep_after.txt,prompt_deep.diff,batch1/,batch2/,analysis/{report.md,summary.json,per_image.csv,per_image_comparison.json,per_image_comparison.md,runtime_correspondence.json,first_verdict_comparison.json}}` 与 `scripts/analyze_local_semantics_14144.py`；运行 60/60、0 failures、0 protocol/validation/evidence_check 失败；基线运行时对应验证通过（main `5b32d5cd` vs 基线 `f64db0a7` 运行时文件 diff 空）；新运行提交 `9ad45aca`；未修改运行时、未合并 main、未实施第 2–10 项/SFT/200 图/千图。 | 等待用户审核；建议优先修强候选采纳与总体一致性、非强候选阈值/召回边界，再决定是否进入第 2 项调查状态或第 3 项阶段分离。 |


## X. §14.145 独立调查状态实验问题清单（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

从最新 `origin/main`（`5b32d5cd`，§14.141 正式深判 Base）新建分支，不继承 §14.144 运行时代码/提示词；本轮实施路线图第 2 项，仅内部维护/记录/审计独立调查状态与弃权原因，不改模型可见提示词、裁决策略、专家阈值、LAST CHECK、独立 synthesis 或标签集合，不引入新动作标签、不限制 verdict 提交时机。见 `plan.md` §14.145、`state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`、`sft_data/investigation_state_14145_20261218/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| X-1 | 调查状态模块与转换 | 新模块 `state_machine/investigation_state.py` 按能力登记表维护 `global_investigation`（whole_image_origin）与 `local_investigation`（local_manipulation）；状态 `Unmeasured/Measured/Unavailable`；`record_measurement` 任一有效测量→Measured，已测量后失败不覆盖；一位局部失败另一位可用→Unmeasured；全部失败/无适用工具→Unavailable；`mark_tool_unavailable`、`record_budget_exhausted`、`record_termination` 独立；`can_retest = 剩余适用工具且未预算耗尽`；每次更新记录 `last_change`/`last_status_change`/`history`。 | 状态规则已覆盖测试 1–8；后续 §14.146 可复用；不允许把 Measured 自动当成证据支持或把 Unmeasured 自动判为 Uncertain。 |
| X-2 | 结构化字段与质量分离 | 每维度含 `status/measured_tools/measured_experts/measurements(evidence_id)/failed_tools/failed_experts/failures/available_tools/available_experts/served_tools/served_experts/last_change/last_status_change/can_retest/budget_exhausted/termination_reason/evidence_quality/history`；`evidence_quality` 保存 support/strength/reliability/候选原始值、conflict/low reliability 观察与“separate_from_status”标记，低可靠/低响应/冲突不改变 Measured。 | 质量字段只作描述，不代替模型判断；当前质量可靠性参考值仅描述性，未改专家阈值。 |
| X-3 | 控制器接线、trace与评测记录 | `controller.py` 仅在既有效证据入链处/失败分支调用 `record_measurement`/`record_failure`，复用同一 `evidence_token`/`measured_sources`/`failed_sources`；最终快照写入 `metadata`（`investigation_state`/`global_investigation`/`local_investigation`/`abstention_reasons`）及 `run()` 返回，不写入 `final_verdict` 标签字段；两个当前评测 runner（`run_independent_synthesis_14141.py`、`run_agent200_14142.py`）将同一字段复制到评测记录顶层。 | 未改提示词（deep 44569/`8270f418371e3fea`、fast 27754/`7d4bfa117fab7a84`、synthesis 1865/`aad42ae1eeb5f3dd`）；旧 runner 脚本（历史冻结实验）未逐一改，新评测使用当前两个 runner；需完整测试确认无回归。 |
| X-4 | 弃权原因分类与区分主动/系统失败 | `state_machine/abstention_reasons.py` 保持最终标签不变，新建 `abstention_reasons`（overall/local）；reason codes 覆盖 unmeasured/measurement_failure/tool_unavailable/low_reliability/conflicting_evidence/ambiguous_response/insufficient_coverage/budget_exhausted/format_failure/other；`abstention_kind` 区分 `model_active_abstention` 与 `system_execution_failure`/`none`；客观原因来自调查状态/执行/预算/终止记录，语义原因只从模型最终 reasoning/report 句级线索审计并保留 snippets，无法确定记 `other`+`no_auditable_reason_cue`。 | 语义线索为可审计启发式，不是模型意图真值；存在 `other`、多原因并存与漏检/误检可能；报告中保留原因样本与片段供人工复核；§14.146/SFT 前需检查典型 `other` 或误分。系统失败因离线两套 base/G 轨迹中均为 0，分类器仅由回归测试覆盖格式失败/验证失败路径。 |
| X-5 | 离线回放一致性与提示词核验 | 复用 §14.141 原60图（60）与 §14.143 33张 G 轨迹（33）；回放状态与真实 `evidence_chain`/`executed_order`/失败记录一致 **60/60、33/33**，0 mismatch；两套 prompt sha16 全部 `8270f418371e3fea`、chars 44569（确认提示词/裁决/调用权限未改）。 | 离线回放只依赖 conversation 解析工具调用/证据；格式重试失败/重复请求等旧轨迹已按实际 evidence token 对齐；新真运行需用 smoke 验证（见 X-9）。 |
| X-6 | 首次提交 verdict 时（§14.141 & §14.143） | §14.141：global Measured 55 / Unmeasured 5；local Unmeasured 55 / Measured 5；`Measured|Unmeasured` 55、`Unmeasured|Measured` 5；**55/60 首裁前未测局部**；未测量就提交确定标签：总体 4（4 张 columbia edited 首调 trufor 直接 Fake，global 未测），局部 17（16 Not tampered +1 Tampered 在 local 未测时提交，含 081 ostrich original）。§14.143：33/33 首裁为 `Measured|Unmeasured`（仅 probe 后），0 总体提前确定，1 局部提前确定（#33 columbia canonxt kodakdcs330 sub_01 edited 错误 Not tampered）。 | 直接支持“过早形成正式判断”的 §14.143/§14.144 观察；§14.146 阶段分离应显著降低该比例且不能只靠加长调用/增加强制专家调用。 |
| X-7 | 最终结案状态与 LAST CHECK 依赖 | §14.141 结案：global Measured 55/Unmeasured 5（5 张全程仅局部工具、从未 probe：51724 authentic + 4 张 columbia edited），local Measured 60/60；结案未测确定标签：总体 4（4 张 columbia edited 最终 Fake/Tampered、global 未测）、局部 0；工具分布 global probe55/none5，local trufor52/trufor+pim8，失败0。实际调用 123=首调60+LAST CHECK后补测60（56样本）+首裁后自主补测3（3样本），自主补测比例 **0.0476**、LAST CHECK后补测占比 **0.9524**；无首裁前自主追调/重复跳过。§14.143 结案：global 33 Measured、local 33 Measured（trufor21/trufor+pim12），无未测确定标签；实际调用 78=首调33+LAST CHECK后补测44（33样本）+首裁后自主补测1，自主比例 **0.0222**、LAST CHECK占比 **0.9778**。 | 现状高度依赖 LAST CHECK 补测；同时真实轨迹存在 5 例 global 从未测量仍结案、4 例总体确定标签发生于 global Unmeasured（仅在结论由局部 Tampered 推出 Fake 时）——§14.146 需明确 Unmeasured 下的正式裁决策略，不能无脑放行或强制调用；需区分“仅局部证据足够推 Fake”与“缺少必要整图测量”的审计记录。 |
| X-8 | 最终弃权原因分布（回放） | 均为模型主动弃权、系统执行失败 0。§14.141 总体 4：`low_reliability`1、`ambiguous_response`1、`unmeasured`1（51724 authentic，global probe 未测）、`other`1；局部 10：`low_reliability`5、`ambiguous_response`3、`insufficient_coverage`1、`other`1（全部原因 local：low5/ambiguous5/coverage3/other1；overall：low1/ambiguous2/coverage2/unmeasured1/other1）。§14.143 总体 8：`ambiguous_response`4、`low_reliability`3、`other`1；局部 33：`low_reliability`19、`ambiguous_response`8、`insufficient_coverage`4、`other`2（全部原因 local：low19/ambiguous19/coverage13/other2；overall：ambiguous5/low3/coverage3/other1）。 | 与 X-4 相同的启发式边界；该分布证明旧记录中确有大量“已测量但可靠性/性质/覆盖”未决与少量“未测量/other”，可作为 §14.146/SFT 原因审计基线；不得把本分布当作严格人工标注。 |
| X-9 | 真实运行记录验证（smoke3） | 2026-12-18 12:42–12:48 CST 选取 §14.141 原60图 3 张代表样本（`autosplice__44747__edited`、`genimage__SD15__836_sdv5_00039__q95`、`mnw__Real__DIV2K_valid_HR__0879__q95`）复用原正式 deep 配置/缓存真实运行（`sft_data/investigation_state_14145_20261218/smoke3/`，工作区 §14.145 修改运行于基础 commit `5b32d5cd` 之上；prompt 44569/`8270f418371e3fea` 与基线一致；模型 `0c351dd0`/NVIDIA vGPU-32GB）。3/3 完成、0 failures、0 protocol/validation/evidence_check 失败；trace metadata 与 records 顶层字段全部存在；3/3 `state_consistency.consistent=true`；3/3 最终标签、调用顺序、轮次与 §14.141 基线完全相同（`Fake/Tampered probe>trufor 4轮`、`Fake/Tampered probe>trufor>pim 5轮`、`Real/Not tampered probe>trufor 5轮`）；3/3 synthesis completed 且冻结字段/证据链保持；3 张弃权原因均 `none`。状态：样本1 `global Measured(probe); local Measured(trufor, available=[pim], can_retest=true)`；样本2 `global Measured(probe); local Measured(trufor+pim, available=[], can_retest=false)`；样本3 `global Measured(probe); local Measured(trufor, available=[pim], can_retest=true)`；`smoke_summary.json` 保存对照。 | 3 张仅验证运行时记录/状态一致性及提示词/标签/调用不变，不用于准确率结论；未重跑完整60图；run_meta 的 git_commit 记基础 `5b32d5cd`（运行时代码修改尚未提交），提交后代码即当前实验分支版本。 |
| X-10 | 获得局部证据前后裁决变化 | §14.141 55/60 首裁在局部测量前；首裁→局部测量后首裁：局部 Uncertain→Not tampered 20、Uncertain→Uncertain 9、Uncertain→Tampered 9、Not→Not 15、Not→Tampered1、Tampered→Tampered1；总体 Fake→Fake26、Real→Real17、Uncertain→Uncertain3、Uncertain→Real3、Uncertain→Fake5、Real→Fake1；局部测量后首裁→终裁 0 变化（35/10/15 锁定）。§14.143 33/33 首裁在局部测量前；首裁→局部测量后首裁局部 32 Uncertain→Uncertain、1 Not tampered→Uncertain（#33 补测新证据后纠正）；总体 33/33 不变；局部测量后首裁→终裁局部全 Uncertain、总体不变。 | 说明局部证据主要作用于“局部测量后首裁”之前的裁决，之后很少再改；§14.146 需让调查状态/充分性判断发生在正式 verdict 之前，并把补测后更新写入可审计轨迹，保留 LAST CHECK 而不让其成为主要补测入口。 |
| X-11 | 边界、交付与状态 | 新增/修改：`state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`、`state_machine/controller.py`、`scripts/run_independent_synthesis_14141.py`、`scripts/run_agent200_14142.py`、`scripts/analyze_investigation_state_14145.py`、`tests/test_investigation_state_14145.py`；产物 `sft_data/investigation_state_14145_20261218/{README.md,reference_14143_selection.json,analysis/*,smoke3/}`；测试 14 passed（§14.145 针对性）且全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 96.53s**；未改运行时提示词/策略；不继承 §14.144 运行时代码/提示词，不实施第 3–10 项/SFT/200 图/千图，不合并 main。 | 等待用户审核后再按 `plan.md` §14.145 第 6 条推进 §14.146 调查与正式裁决分离。 |


## Y. §14.146 深判调查与裁决分离实验问题清单（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.145（`a25f9640`）实施路线图第3项，增加深判调查/正式裁决阶段分离与 `finish_investigation` 动作、关键节点快照、权限/预算同步，并先以原16张代表样本做 A/B 对照。B 组 16/16 完成、0 failures；A 组为 §14.141 原16条记录。详见 `plan.md` §14.146、`EXPERIMENT_REVIEW.md` §19、`sft_data/deep_phased_investigation_14146_20261218/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| Y-1 | 独立开关与阶段协议 | `FORENSIC_DEEP_SEPARATED_PHASES=1` 仅深判 v3 生效，默认关闭保持 §14.145 行为与 44,569/`8270f418371e3fea`；新增 `<finish_investigation>` 顶层动作与 `protocol_mode=investigation`（parser/qwen 双校验）；调查阶段提前 verdict 拒绝且不触发 LAST CHECK；正式裁决阶段拒绝工具调用/重复 finish；未改标签集合/专家阈值/解码/单次生成/专家调用预算。16图真实运行 0 提前 verdict、0 正式阶段调用/finish 拒绝、0 协议违规。 | 真实模型目前几乎不提前输出 verdict（由客户端协议校验/提示约束）；后续若更换模型/模板需复核协议纠错文案与早裁拒绝日志。 |
| Y-2 | 阶段派生提示与状态投递 | 修改前 Base 44,569 chars/9,526 tokens/`8270f418371e3fea` 保持；调查阶段 46,026/9,696/`6e9917b4...`（+1,457 chars/+170 tokens）、正式裁决 44,174/9,359/`2ceea5e4...`（-395/-167）；阶段切换模板590/212、LAST CHECK 返回250/122；客观状态块含 status/measured/remaining/unused/阶段/允许动作/预算，注明 Measured 不代表充分/支持。原文保存 `analysis/prompts/` 与 trace `phase_protocol.prompt_artifacts`/`prompt_messages`。 | 提示派生依赖 base 标记字符串，基础提示再改需同步更新派生替换并跑测试；pilot3 初版 run_meta token 计数器把 BatchEncoding 键数当 token 数（2），已修复并于合并分析重算正确值（9,526/9,696/9,359）。 |
| Y-3 | 关键节点快照与权限同步 | 快照节点：initial16、expert_call_before/after各45、finish29/phase_switch29、formal_verdict43、last_check_feedback26、last_check_return13、final_closure16；写入 trace metadata/result/records；状态与真实 evidence/executed_order 对账一致16/16。`InvestigationTracker.update_execution_context` 同步 phase/tools_allowed/allowed_tools/剩余专家调用/模型轮次/强制结案/LAST CHECK retest 权限；区分 unused_tools 与 available_tools；正式裁决阶段未测维度保持 Unmeasured（不误记 Unavailable）；测试覆盖失败→PIM成功、双局部失败、无适用工具、预算耗尽/强制结案。 | 快照/记录包含完整 prompt 原文与重复字段导致 16 图产物约63MB（traces25MB+records等）；后续扩量时可考虑压缩/去重；阶段耗时未单独计时（已有 phase 轮次/token 分解与总调查耗时）。 |
| Y-4 | 16图判断能力 A→B | A（§14.141 Base）→B（§14.146）：总体判对14→13（.875→.8125）、弃权2→1、真图FP0/4→2/4、Fake检出12→11；局部Tampered4/8→4/8、未编辑局部FP1/8→2/8、编辑局部弃权1/8→3/8、未编辑局部弃权3/8→2/8、局部正确8→8、both8→8；IoU bbox .3256→.4011、pixel .2768→.3097（命中≥0.1均4/8）。 | 总体准确率未升且真图FP/局部FP增加；IoU提升来自已检出框更贴合而非新增检出；样本仅16张，不能代替60/200结论。 |
| Y-5 | 自主调查行为与 LAST CHECK 依赖 | B 16/16 finish 共29次；初始 finish 已测专家数分布 1:14、3:2（14/16仍首位专家后结束调查）；首正式裁决前两维均已测0→2/16、已测≥2专家0→2/16；调查阶段主动补测4次（仅0824、3aac各2）vs A0；LAST CHECK后补测25次（13样本）vs A18次（15样本），返回调查13次、rewrite-only13次、纯重写14次；最终单/双/三专家 B 1/1/14 vs A 1/11/4。 | **核心问题**：新流程未减少被动补测，LAST CHECK仍驱动大量追加专家调用；三专家比例上升主要是复核/覆盖返回补齐；首裁前局部未测确定标签 B3（A2），其中 0858/55762/026 bird original 为 local Not tampered 未测类。下一步需专门校准提前 finish 的激励/提示与覆盖检查，不能把接口打通等同于行为目标达成。 |
| Y-6 | PIM 与真实图局部过度采纳 | PIM调用样本5→15（次数5→15）；A 首裁前0/LAST CHECK后4/首裁后其他自主1；B 首正式裁前2（0824、3aac）/LAST CHECK后13/其他0。B PIM调用显著增加但多数在首裁后/复核返回；0824 Real/Not→Fake/Tampered（真图FP+局部FP）、51724 authentic Uncertain/Uncertain→Fake/Tampered（真图FP）、024 edited Fake/Tampered→Fake/Uncertain（局部漏判/退化）；同时026 edited等局部/定位改善。 | PIM 调用量增加不等于采纳质量改善；真实图局部TruFor/PIM误报和总体Fake联动仍是关键风险；需对PIM/TruFor采纳与总体Real保守性做校准后再扩量。 |
| Y-7 | 运行成本/稳定性 | 专家调用35→45（2.188→2.812）、模型轮次80→118（5.0→7.375，轮次预算6→9其中B模型轮次用至3–9）；B阶段轮次 investigation74/verdict44/review27（review_investigation13/review_verdict14）/forced0；输入token 1,380,428→2,472,188、输出38,582→60,820；端到端均值133.36→234.30s（P95 225.45→396.17s）、调查均值123.06→221.91s、synthesis均值10.24→12.29s；格式重试4→6、截断4→4、协议违规0、预算/强制结案0、失败0；synthesis完成/冻结保持/证据链16/16；峰值显存29.72→29.95GB。 | 成本显著增加（端到端+75.7%、token+58–79%）且未见准确率收益；pilot3/rest13运行环境GPU标签不同（RTX 4080 SUPER vs vGPU-32GB 同32GB）需注意历史对照差异；日志/traces体积大。 |
| Y-8 | 案例与逐图/交付状态 | 改善3（024 original、026 bird edited、3aac）；退化4（024 edited、0824、110 gecko、Midjourney303）；标签变化10；6个代表案例（含A/B原始输出、实际工具证据、阶段转换记录）已写入 `analysis/report.md`/`analysis/cases.json`；16图逐图CSV/JSON、summary.json、prompt_comparison.json、prompts/、records/runs/README/run_meta齐全；全量测试代码阶段 `pytest -q` **1963 passed, 6 skipped, 2 warnings in 96.73s**（运行时文件之后未改，分析脚本后续仅分析/报告修正）。 | 本轮严格停在16图，不扩60图/不合并main/不开展SFT/200图/千图；等待用户审核后再决定是否针对Y-5/Y-6开新一轮校准或扩量。 |


## Z. §14.147 深判双调查目标与结束调查策略实验问题清单（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

在 §14.146 调查/正式裁决分离架构上，将深判用户请求改为总体真实性与局部内容编辑两个独立调查目标，重写调查阶段结束依据，并统一 LAST CHECK 返回调查/纯重写反馈动作协议；同一批16张代表样本做 A（§14.141 Base）/B（§14.146）/C（§14.147）对照。C 组 16/16 完成、0 failures；详见 `plan.md` §14.147、`EXPERIMENT_REVIEW.md` §20、`sft_data/deep_dual_investigation_14147_20261218/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| Z-1 | 双目标用户请求与实际传递 | 深判实际首轮用户请求由 63 chars/38 tokens/`0b467349a8676bec` 改为 207/117/`88c5a93948f0fa6f`（+144/+79），明确分别回答总体造假（AI生成/局部篡改）与局部内容编辑（添加/删除/替换/重绘及定位依据）、两问题独立、总体Fake仍需局部调查、自主选专家分别给判断/证据/不确定性。`build_messages`/`QwenVLClient`/`Qwen3VLClient`/`main.build_pipeline`/`SessionLogger`/trace 同步；B/C 实际 trace 首轮 prompt_text 提取核验 before=True/after=True；快判请求与 trace 不变。 | 用户请求语义清楚但模型可能过度执行“两目标独立”为固定三位调用（见 Z-5）；后续若调提示应限制固定调用而不削弱局部独立性。 |
| Z-2 | 调查阶段提示与结束依据 | 调查 system 46,026/9,696/`6e9917b484025331`→51,127/10,617/`141d23d8da350928`（+5,101/+921 tokens）；finish 提示 1,781/346→2,344/441（+563/+95）；写入两目标关系、未测/已测判据（PROBE高分不能代替局部调查；整体AI图也可能有局部编辑；可靠局部证据可同时支持总体Fake/局部Tampered；TruFor充分可靠可直接采纳不调PIM；TruFor具体疑点可调PIM；PIM首调不足可调TruFor；无固定调用数/无最低调用数/控制器不强制两维或PIM）；finish 需分别说明总体/局部支持或限制及为何剩余工具不能实质改善判断/定位/解释。冻结base 44,569/`8270f418371e3fea`、formal 44,174/9,359/`2ceea5e43b445c2e`、phase switch 590/212、schema 369/111 保持不变。 | 提示从“单一judgment”改为两目标分别评估，仍保留完整基础深判规则；新增文字+5,101 chars/+921 tokens 增加推理输入，后续可精简重复规则。模型仍出现 finish 理由与实际动作不一致/错误预算陈述（如55762称预算耗尽但实际仍有预算）。 |
| Z-3 | LAST CHECK 动作一致性 | 分离阶段返回调查反馈只允许当前允许专家或 `<finish_investigation>`，保留具体缺失证据、删除“重新输出 `<verdict>`”冲突；rewrite-only 仅要求依据已有证据重交合法 `<verdict>`、无工具调用指令；多项复核共用单一动作头；修复 local_closing final 误用 note。反馈审计 B normal 13 条全部13冲突/rewrite13条0冲突；C normal 6 条0冲突且6/6含两目标+finish、rewrite-only10条0冲突；LAST CHECK 返回模板250/122→371/196（+121/+74）。触发/权限/去重/预算未改。 | 动作协议一致性已修复；仍出现模型反复提交非法标签关系（columbia sub19）导致 verdict 校验失败；LAST CHECK 正常返回仍有5样本（55762/026 orig/0824/Midjourney303/columbia）触发，未完全消除被动入口。 |
| Z-4 | 自主调查与被动依赖（B→C） | 首位专家后立即finish 14/16→5/16；首正式裁决前 local 已测4/16→12/16、两维均已测2/16→11/16、≥2专家2/16→11/16；首调 probe/trufor/pim 14/2/0→15/1/0；调查阶段主动补测4→22次；LAST CHECK后补测25→10次（13→5样本）、返回调查13→6次（13→5样本）、纯重写13→10、复核轮次26→16、finish29→22；LAST CHECK推动样本比例81.2%→31.2%；PIM首裁前2→11、LAST CHECK后13→5、复核返回后13→5。 | 自主性/被动依赖方向明显改善，但仍5/16首位后finish需LAST CHECK补齐，且11/16变为首次finish前固定调完三位；需校准何时证据足够自主结束。 |
| Z-5 | 机械三位与合理单/双结案保留 | 最终单/双/三专家：A=1/11/4、B=1/1/14、C=0/0/16；C 16/16最终三位、16/16前两位已覆盖整图+局部仍调用第三位（B14/16），11/16首次finish前调完probe→trufor→pim；5/16首位后finish（55762/026 orig/0824/Midjourney303/columbia sub19）后补齐。B合理单TruFor（columbia sub19）与双专家（51724 authentic）均未保留；C columbia sub19加probe+pim后final Uncertain/Tampered且校验失败。 | **核心新问题**：模型将“两目标独立”执行成机械调用全部三位，局部专家充分可靠仍调第二位局部工具/整图工具；与“不设固定调用数量/证据足够可自主结束”目标相悖，是暂不扩60的主要阻碍。需专门校准“单专家/双专家充分结束”的正反例与停止条件。 |
| Z-6 | 判断效果、IoU与重点样本 | A/B/C：总体判对14/13/13、弃权2/1/2、真图FP0/2/1、Fake检出12/11/11；局部T4/4/4、未编辑局部FP1/2/1、编辑局部弃权1/3/2、未编辑局部弃权3/2/3、局部正确8/8/8、both8/8/7；IoU bbox .3256/.4011/.3097、pixel .2768/.3097/.2512（检出子集 .8021→.6194/.6194→.5023）；B→C改善55762局部T（IoU0→.0407/.0423）、024 edited恢复（0→.6443/.5904）、0824真图修复Real/Not、51724 authentic去FP（Uncertain/Uncertain）、110总体改善；退化67476（Tampered→Uncertain，IoU .8456/.5917→0）、026 orig（Not→Uncertain）、026 edited（Tampered→Not，IoU .5702/.5095→0）、3aac新增真图FP（Real/Not→Fake/Tampered）、columbia sub19总体Fake→Uncertain（局部/IoU保持）。 | 质量净收益不明显：真图/局部FP下降但局部T未升、both与IoU回退，焦点样本喜忧参半；3aac新增真图局部误报提示双目标提示未解决真实图校准，需保留/回退相关案例对照。 |
| Z-7 | 成本、稳定性与校验失败 | 专家调用45→48（均值2.812→3.0）；模型轮次118→110（7.375→6.875）；阶段轮次 investigation74→72、verdict44→38、review27→20（review_inv13→6、review_ver14→14）；输入token2,472,188→2,290,174（−7.4%）、输出60,820→56,754（−6.7%）；端到端均值234.30→212.51s（−9.3%）、P95 396.17→290.70s（−26.6%）；调查221.91→200.77s、synthesis12.29→11.64s；峰值显存29.95→29.57GB；格式重试6→4、截断4→4、协议违规0、提前verdict0、阶段拒绝0、预算/强制0；重复调用跳过请求2（44747、0824）；**verdict校验失败1/16**（columbia sub19 edited，last_check rewrite-only后仍非法Uncertain/Tampered用尽9轮，synthesis skipped_invalid_verdict），synthesis完成15/16，frozen/evidence链保持16/16；快照 initial16/expert_call_before+after50/finish22/phase_switch22/formal_verdict35/last_check_feedback16/last_check_return6/final_closure16；状态一致16/16。 | 成本小幅下降但专家调用+3且出现1例标签校验失败/1例synthesis跳过；验证失败属模型标签一致性未收敛而非协议冲突，需在下一轮提示/重试/预算策略评估；当前保持控制器不静默改标签。 |
| Z-8 | 结论与交付状态 | 六问：①自主调查增加是；②被动LAST CHECK推动下降是；③保留单/双结案否（0/0/16）；④检测/局部/定位混合未整体提升（局部T4→4、both8→7、IoU下降、真图FP2→1）；⑤成本小幅下降（端到端−9.3%，专家+3）；⑥暂不建议直接扩原60图完整回归。产物 `sft_data/deep_dual_investigation_14147_20261218/`（README、samples_16、baseline_16、records/run_meta、runs/pilot3+rest13、analysis/{report.md,summary.json,per_image_16.csv/json,cases.json,prompt_comparison.json,prompts/}）；代码/分析脚本提交 `8ec469f5`/`b80fd6b8`；全量测试代码阶段 `pytest -q` **1973 passed, 6 skipped, 2 warnings in 97.53s**。 | 本轮停止等待审核；不扩60图、不合并main、不做SFT/200图复测；建议下一轮先针对机械三位/单双结案停止条件、真实图局部误报与定位、verdict标签关系失败做受控校准，再决定是否扩60。 |

## AA. §14.148 自主调查与 PIM 调用必要性离线分析问题清单（2026-12-18，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.147（`9af31122`）16 张 C traces/records 与 §14.141/§14.142 历史结果做纯离线分析；不修改运行时代码/提示/控制器，不重跑模型。详见 `plan.md` §14.148、`EXPERIMENT_REVIEW.md` §21、`sft_data/offline_analysis_14148_20261218/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AA-1 | 真值陷阱与离线口径 | 发现 §14.147 C records 与 §14.141 full60 records 的 `local_manipulation` 已被最终预测覆盖（不是真值）；全部真值改从 `samples_16.json`/`samples_60.json`/`samples_200.json` 的 `label`/`local_manipulation`/`mask_path` 读取；`bbox_normalized_1000` 约定为 `[y0,x0,y1,x1]`，IoU 沿用 §14.146/§14.147 helper 口径。 | 后续分析脚本/人工统计不得再把 records 的 local 字段当真值；本次产物已统一纠正并在 report §0 标注。 |
| AA-2 | 16 张轨迹还原与调用结构 | C 16/16 最终 probe+trufor+pim（48 次有效测量）；首调 15 PROBE/1 TruFor(columbia sub19)/0 PIM；16/16 首轮 `Suspected Region: none`；11/16 首裁前主动三位、5/16 LAST CHECK 返回后补 PIM（columbia/55762/026orig/0824/Midjourney）；格式重试 4（44747/026orig/0824/SD15）、重复跳过 2（44747/0824）、LAST CHECK 11/16 样本 19 条检查、返回 6 次/5 样本、rewrite-only 10 次/9 样本、verdict 校验失败1（columbia）。 | 逐图 7 步时间线见 `per_image_timelines.md`，原始输出见 `raw_excerpts.json`；5/16 仍由 LAST CHECK 推动局部补测，说明自主停止未解决。 |
| AA-3 | 首调选择合理性（仅首轮原图+输出） | `clear_local_suspicion` 4/16（51724 authentic、columbia sub19、024 edited、3aac），其中 3 张（51724 authentic/024 edited/3aac）模型已写明具体局部疑点仍首调 PROBE，仅 columbia 首调 TruFor 合理但无区域；`borderline_local_doubt` 4（55762、026 edited、SD15、110）；无具体局部疑点/整图语义异常 8（PROBE 合理）。评价 appropriate 9/appropriate_borderline 1/appropriate_with_minor_gap 1/suboptimal_borderline 2/suboptimal 3。 | 首调 PROBE 偏向有提示/顺序锚定（工具 order probe 10→trufor 40→pim 50、用户问题1总体先、prompt probe 首列）也有模型自身未遵循；仅据首轮判定，勿用真值/后续证据倒推。 |
| AA-4 | PIM 调用前必要性 A–E | A=5（51724 authentic、67476、55762、024 edited、3aac）、B=5（024 original、026 original、026 edited、0824、110）、C=5（0858、44747、SD15、Midjourney303、51724 edited）、D=1（columbia sub19：用 PIM 判断 AI 生成/后期来源，能力错配）、E=0；触发 concrete_doubt 10、absolute_certainty 3、capability_mismatch 1、last_check_pressure 1、tool_completion 1。 | **仅 5/16 明确复核必要**，10/16 可选/低价值、1/16 错配；边界样本（024orig/026edited/0824/110/51724auth/024edited）已在 `pim_necessity.md` 标注；提示/状态块对 remaining/unused 与解释成本的强调需收敛。 |
| AA-5 | PIM 调用后实际贡献 1–5 | 1 类有效增益 3（51724 authentic、0824、55762）；2 类合理无有效新增 4（024 original、024 edited、026 original、110）；3 类低必要无明显增益 6（0858、columbia、44747、SD15、Midjourney、51724 edited）；4 类新增证据致误判 1（026 edited：PIM c1 阴性 .023+水印同区→C 放弃 TruFor c1 判 Not tampered 错）；5 类有效未采纳 2（67476：PIM 合并 c2 IoU .8456/.5917 明显优于 TruFor .1675/.2473，B 采纳/C 丢框；3aac：PIM c1 零响应阴性未采纳且 LAST CHECK 强制 Real→Fake）。 | 无 PIM 反事实重跑；A/B/C 跨版本不可单因归 PIM（如 columbia 的总体弃权/校验失败、55762/026edited 的跨臂变化均与提示/LAST CHECK 交互）；需强化 PIM 请求区 vs 实际高响应区、正/负证据使用规则。 |
| AA-6 | 16 vs 44 vs 200 难度/选择偏差 | 16 张为 §14.114/§14.115/§14.124 人工挑选代表样本（obvious6/subtle2/mid3/Real3/SD15 1/Midjourney 1；无随机种子），非随机无偏。§14.141 同版本 16 vs 44：总体正确 14/16 vs 39/44 接近（16 编辑 8/8 总体判 Fake 正确、PROBE 均值 .923，但局部 4/8）；局部正确 8/16（50%）vs 34/44（77.3%，p≈.058）、IoU .3256/.2768 vs .5636/.5128、编辑 Tampered 4/8 vs 8/10；16 编辑 50% vs 44 22.7% vs 200 30%、PROBE 高档 9/16 vs 13/44 vs 66/200、临界 0/16 vs 4/44 vs 11/200、强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%。§14.141 A 16 仅 4/16 三专家/5/16 PIM；§14.142 200 G_auto_deep 三专家/PIM 均 24/200（12%）。 | 16/16 三专家主要非选样，而是 C 提示/状态/LAST CHECK 驱动；16 局部确实更挑战（编辑/强候选/高响应低可靠富集），但 overall 不难（编辑图全 Fake 高 PROBE）。200 无逐候选/PIM 明细，候选级指标仅代理且不可直接同口径。**不建议直接跑剩余44验证**，先修停止策略同批对照。 |
| AA-7 | 代码/提示调用倾向 | 无硬限制首调 PROBE/三专家/直调 PIM；但工具注册顺序 probe10/trufor40/pim50 + prompt 第7-30行 probe 首列、用户问题1总体先；`message_builder.py:887-940,985-1066,1103-1130,1181-1231` 反复 remaining/unused、finish 需解释剩余工具不能改善、PIM untried 必须决定/解释；`investigation_state.py:860-906` 每轮列出 remaining/unused 与允许动作；`controller.py:1843-1850,2018+,2225-2385,5831-5897` LAST CHECK coverage/candidate_exclusion 推动局部补测，只剩 PIM 时 allowed_tools=['pim']（Midjourney 第二次 LC 后调 PIM）。模型自身 16/16 Suspected Region none、15/16 首调 PROBE、51724edited 理由矛盾、55762 假称预算耗尽、110/024edited 误读外区峰值、3aac/67476 不采纳。 | 需要同时改提示/状态/LAST CHECK 规则与模型选择/采纳；单独加强提示（禁止机械/不强制全部）已被现有文本证明不足，因为解释成本与顺序锚定抵消。 |
| AA-8 | 建议、交付与状态 | 三选一建议**第 2 项：调整第三位专家价值判断与合理停止策略后同批 16 张 A/B/C 对照**；不建议直接扩 44（会放大机械三位/成本且不能检验合理停止），不先 SFT（系统提示/状态/LAST CHECK 有明确可修偏置，先低成本规则校准）。具体建议见 report §7（首调决策表/局部优先与 Suspected Region、显式停止门与 PIM 价值门、状态块 optional/降低解释成本、candidate_exclusion 限高响应强候选、PIM 能力/采纳规则）。交付 `sft_data/offline_analysis_14148_20261218/` 全产物与 3 个离线脚本（提交 `33c64674`/`f040905c`）；更新 plan §14.148、本 §AA、EXPERIMENT_REVIEW §21、oplog。 | 本轮严格离线，不改运行时/不重跑模型/不训练/不合并 main；等待用户审核后再实施规则/提示校准或后续扩量。 |

## AB. §14.149 补齐剩余44张与完整60图汇总问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

在 §14.147 双调查目标版本上仅运行原60图中剩余44张（batch1/batch2各22张），复用原16张并合并完整60图，与 §14.141 正式 main 逐图对照；未改运行时策略/控制器/提示词。44/44完成0 failures；prompt/请求哈希与 §14.147 一致；详见 `plan.md` §14.149、`EXPERIMENT_REVIEW.md` §22、`sft_data/deep_dual_investigation_14149_20261219/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AB-1 | 运行完成度与环境 | 剩余44张两批各22：batch1 2026-12-19 10:14:06–11:26:21（22/22、0 failures、rc0）正常完成后自动继续 batch2 11:26:28–12:47:12（22/22、0 failures、rc0）；44/44完成0 failures；HEAD a0e1bdad（运行时与 §14.147 8ec469f5 无代码差异）；model Qwen3-VL-8B Base `0c351dd0`/BF16/greedy/non-thinking/2048/分离阶段/轮次9/专家5/LAST CHECK+候选复核/独立synthesis/baseline60缓存；GPU NVIDIA vGPU-32GB 32760MiB（env free14143/used18216）、torch2.5.1+cu124/CUDA12.4/transformers5.14.0、cgroup 96636764160、峰值显存31.86GB；prompt哈希与60/60请求 `88c5a93948f0fa6f` 全部匹配。 | 运行无失败、无预算耗尽/协议违规；batch1/batch2 记录/traces/prompts/run_meta已保存并强制加入git（runs/被gitignore）。 |
| AB-2 | 完整60判断指标（dual vs main） | dual：总体48/60（80.0%）、BA .7847、真图FP3、总体弃权7；局部正确33、Tampered11/18、未编辑局部FP6/42、编辑/未编辑局部弃权3/18与14/42、both31、IoU .4074/.3554。main：总体53/60（88.3%）、BA .8681、FP2、弃权4；局部正确42、Tampered12/18、FP3/42、弃权1/18与9/42、both40、IoU .4578/.4079。分层：原16 dual 13/16、局部8、both7、IoU .3097/.2512 vs main 14/16、8、8、IoU .3256/.2768；剩余44 dual 35/44、局部25、both24、IoU .4855/.4389 vs main 39/44、34、32、IoU .5636/.5128。 | 双目标+阶段分离相对正式 main 无实际判断收益且总体/局部/定位/FP/弃权均退化；配对McNemar overall p=.0625（5/0）、local p=.0931（16/7）、both p=.0784（15/6），方向一致但未达.05（n=60有限）；净改善7 vs 退化18。 |
| AB-3 | 调用/机械三位 | 完整60 dual 首调 probe/trufor/pim 59/1/0；单/双/三专家0/6/54（main 4/49/7）；三专家率90.0% vs11.7%、PIM 54/60=90.0% vs8/60=13.3%；模型轮次均值6.83 vs4.87、专家调用2.90 vs2.05。剩余44：三专家38/44=86.4%、双专家6/44、单专家0；首次finish工具数1/2/3=15/9/20；首裁前已测3专家20/44（45.5%）；PIM38/44=86.4%；双专家仅6张（eb70b946、41587 auth、63067 auth、columbia sub11 edited、canong3 sub18 edited、canong3 sub04 edited，均probe>trufor）。 | **剩余44仍存在明显机械调用全部三位**（86.4%，无单专家，清晰Fake低TruFor桶C 9/9三专家+PIM 9/9；强候选桶A仅4/10双专家；高响应低可靠桶E 11/11三专家）；与§14.148一致，提示/状态块remaining-unused、finish解释成本、PIM untried条款及LAST CHECK推动仍是主因。 |
| AB-4 | 自主停止/简单样本 | 剩余44首裁前主动补测49次/29样本；LAST CHECK触发38样本59条、返回20次、rewrite-only32次、LAST CHECK后补测33次/18样本；finish总64。清晰Real低TruFor桶B（n=8）仅2/8双专家、6/8三专家、PIM6/8；清晰Fake高PROBE低TruFor桶C（n=9）0/9双专家、9/9三专家且PIM9/9（6/9首次finish仅probe，经LAST CHECK coverage返回后补TruFor+PIM）；强TruFor桶A（n=10）4/10双专家。全套60单专家0。 | **简单样本大多不能在证据充分时自主结束**；仅少数强TruFor（4/10）与清晰Real（2/8）以probe+trufor双专家结束，清晰Fake简单样本全部补满三位；模型仍依赖LAST CHECK/机械补齐，不能声称已具备可靠自主停止。 |
| AB-5 | PIM率与难度关系 | 同C版原16 PIM 16/16=100% vs 剩余44 38/44=86.4%；剩余44分层PIM：edited70% vs unedited91.2%、strong TruFor60% vs no-strong94.1%、TruFor<.3 92.9% vs ≥.5 60%、PROBE≥.8/中间100%；完整60 dual PIM90.0%，main13.3%。旧16强候选6/6全调PIM，新44强候选4/10跳过PIM；高响应低可靠层两批均100%（旧16 5张/新44 11张）。 | 原16高PIM率仅很小部分与难度/构成有关；剩余44在更简单/无强候选层PIM率反而更高（91-100%），主因是提示/状态/LAST CHECK机械推动而非难度；高响应低可靠层100%符合策略3可复核但不能解释简单样本也调PIM。 |
| AB-6 | 成本、稳定性与失败 | 完整60 dual vs main：专家调用174 vs123、轮次410 vs292、input tokens 8,621,115 vs4,869,473、generated209,578 vs123,111、调查耗时均值197.2 vs106.5s、端到端均值209.2 vs117.0s（P95310.8 vs215.4s）、synthesis11.88 vs10.41s；格式重试19（旧16 4+新44 15）vs9、截断19 vs9、协议违规0/预算0；**verdict校验失败3/60 vs0**（均为`Uncertain/Tampered`非法组合：columbia sub19、Glide 00035、016 original），synthesis完成57/60 vs60/60（skipped_invalid_verdict 3）；冻结字段/证据链保持60/60、状态一致60/60。 | 成本显著上升（专家+41%、轮次+40%、端到端+79%）且新增3例非法标签组合导致synthesis跳过；需要修复标签一致性/停止策略后再考虑扩量或部署。 |
| AB-7 | 分数据集与案例 | dual vs main 总体对：AutoSplice7/12 vs9/12、Columbia10 vs12、EditBench11 vs11、GenImage9 vs10、MNW11 vs11；局部对：AutoSplice4 vs7、Columbia9 vs10、EditBench7 vs7、GenImage5 vs7、MNW8 vs11。改善如55762 edited、024 original、045 edited、081 original、0857、columbia sub19/sub11 authentic；退化如67476 edited、columbia sub19 edited、026 original、eb70b946、41587 edited、canonxt sub15 edited、016 original、Glide等；15案例含原始输出与证据见`analysis/cases.md/json`。 | 改善集中于少量局部/总体修复，但18个净退化覆盖多数据集、多编辑/真图类型；需看案例修复方向后再决定是否继续/回退。 |
| AB-8 | 结论与交付状态 | 结论：完成44张/60图汇总，但§14.147 双目标+阶段分离在完整60上**无实际判断收益且退化**（总体-5、局部-9、both-9、IoU-0.0525、3校验失败/3 synthesis跳过、成本+79%）。建议等待用户审核后优先修复停止/PIM价值判断/标签一致性策略（先同批16/60受控对照）或回退；本轮不扩量/不训练/不合并main。产物 `sft_data/deep_dual_investigation_14149_20261219/`（README、samples_*/batch_manifest、runs/batch1+2 records/traces/prompts/logs/meta、records_44、combined_60、analysis/{report.md,summary.json,per_image_60_comparison.csv/json,cases.md/json,rows_*,run_provenance.json}）；脚本 `run_dual_rest44_14149.py`/`analyze_deep_dual_14149.py`/`analyze_deep_dual_14149_report.py`；提交`a0e1bdad`/`43351688`/`8cad6aef`及文档提交。 | 本轮严格只补44张并完成60汇总，未改运行时/未训练/未合并main；等待用户审核决定下一步。 |


## AC. §14.150 首调专家选择与停止调查策略优化实验问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

在 §14.149（`e514a34c`）基础上开展调查决策优化并完成原16张 A/B/C（A=§14.141 main、B=§14.147 dual、C=§14.150）：代码 `25577cf9`、脚本 `69e3cbce`、结果 `70b02908`；详见 `plan.md` §14.150、`EXPERIMENT_REVIEW.md` §23、`sft_data/deep_dual_investigation_14150_20261219/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AC-1 | 提示/请求/状态/动作一致性改动 | 用户请求 207/117→472/284 tokens（`1beb437b0d5975e9`）；调查系统提示 51,127/10,617→46,309/9,785（−4,818 chars/−832 tokens，`5a327d00aa1c9466`）；基础深判/正式裁决/阶段切换/schema hash 不变；调查 Structure A统一四字段、去 `e.g. probe`、5步继续停止+各6类典型情形+PIM边界；状态块 `Measured; measured: ...; available_for_review: ...`；LAST CHECK/返回模板精简（371/196→292/153），无新增拦截/强制动作/控制器检查；测试全量1976 passed/6 skipped。 | 调查处理后半段仍可进一步精简/统一；正式裁决证据采纳策略保持不变。 |
| AC-2 | 运行完成度与环境 | pilot3 3/3（13:45:00–13:54:16，555.33s）自动校验后自动续 rest13 13/13（13:54:16–14:34:22，2406.44s）；16/16完成0 failures、0预算耗尽、0协议违规、verdict校验失败0、synthesis完成16/16；16/16 prompt/请求哈希核验通过；GPU vGPU-32GB、torch2.5.1+cu124/CUDA12.4/transformers5.14.0、cgroup96636764160、峰值显存29.11GB；缓存/模型/参数同 §14.147。 | 后续若改提示需重跑同批16图保持对照；运行未扩44。 |
| AC-3 | 首调与 Suspected Region | 首调 B 15/1/0（probe/trufor/pim）→C 11/2/3；明确局部疑点4张局部专家首调 1/4→3/4（3aac仍漏，首轮写无明显异常→PROBE）；具体异常却 Region=none 8/16→0/16；首调理由与动作一致16/16；C 55762/026 edited 填整图 [0,0,1000,1000]（具体异常但区域粗）。 | 首调PROBE仍占11/16且3aac未识别具体局部疑点；整图bbox不应等同具体局部定位，下一阶段需继续观察。 |
| AC-4 | 停止/继续与 LAST CHECK 压力 | C 最终单/双/三专家1/4/11（B 0/0/16，A1/11/4），专家调用48→42；但首次finish在1位专家后5→10（9/10被LAST CHECK返回调查），首裁前两维已测11→3、首裁前≥2专家11→6、主动补测22→9、LAST CHECK返回调查6次/5样本→12次/9样本、LAST CHECK后补测10→17。 | “证据充分主动停止”尚未达成：早期finish多为局部未测被拉回，被动依赖上升；需下一阶段区分无有效测量时停止理由/进一步降低LAST CHECK推动（不改触发逻辑的前提讨论策略）。 |
| AC-5 | PIM 必要性与调用价值 | PIM总调用16/16→14/16；主动PIM样本11→6、被动5→8；§14.148 A 5/5→5/5、B 5/5→5/5、C 5/5→4/5（0858跳过）、D 1/1→0/1（columbia单TruFor）；51724 authentic/024 edited/026 original首调PIM；51724 edited B严格矛盾消失但C PIM转LAST CHECK后被动调用。 | C/D各减少1且A保留5/5，但B类未减少、总PIM仍87.5%，被动调用上升；不能以PIM率单项评价成功。 |
| AC-6 | 判断质量与重点案例 | 总体正确13→14（columbia修正）/16、真图FP1→0、both7→6、局部正确8→6、局部Tampered4→2/8、未编辑局部FP1→2/8、编辑/未编辑局部弃权2/3→4/2、bbox/pixel IoU .3097/.2512→.1288/.1014；变化：columbia改善，44747 Tampered→Uncertain，024 edited Tampered→Not tampered，026 original新增局部Tampered误报，026 edited Uncertain，3aac FP→Uncertain仍错，SD15新Tampered误报，110 gecko Not tampered，51724 edited Uncertain；最终标签冲突/校验失败1/1→0/0、synthesis15→16。 | 局部质量明显回退；44747/024 edited等涉及强局部证据最终采纳、PROBE-局部关系、PIM返回解释（本轮按要求未修改），需下一阶段处理后再评估扩量。 |
| AC-7 | 文字-动作一致性 | 严格矛盾（同一轮称某专家无需调用却调用，或finish称仍需调用）B 2次/2样本（columbia finish仍称需调PIM；51724 edited称无需调PIM却调用）→C 0；C 0824 turn4 planning目标名写PROBE却调用TruFor（planning mismatch 0→1）；首调理由与动作一致16/16。 | 严格矛盾消除，但仍存在 planning 目标名与实际调用不一致1例；离线继续记录，不加运行时关键词拦截。 |
| AC-8 | 成本、稳定性与范围 | 专家调用48→42、模型轮次110→112、输入token 2,290,174→2,204,613、输出56,754→45,778、端到端均值212.5→183.8s（P95 290.7→290.9s）、调查200.8→171.2s、synthesis11.64→12.49s；格式重试4→0、截断4→0、预算耗尽0；16/16状态/冻结字段/证据链保持。 | 本轮完成16图停止等待审核；不扩44、不合并main、不SFT/200，不修改强证据采纳等下一阶段范围。 |

## AD. §14.151 局部专家证据采纳与融合实验（含文字-动作审计修复）问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.150（`b9e9c1d7`），仅修改收到局部专家证据后的深判解读/正式裁决证据融合提示、deep 证据包提示、离线五类文字-动作审计及测试；保留 §14.150 首调/停止/状态/权限/LAST CHECK/轮次9/专家5/2048、专家模型/阈值/候选提取/快判/独立 synthesis/标签校验；原16张 A/B/C/D 四组对照仅运行 D（pilot3+rest13 16/16，0 failures）。详见 `plan.md` §14.151、`EXPERIMENT_REVIEW.md` §24、`sft_data/deep_dual_investigation_14151_20261219/analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AD-1 | 运行时提示、证据包与保留项 | 改 `candidate_policy.py`（统一 EN 策略+`CANDIDATE_EVIDENCE_POLICY_CN_DEEP`，旧 CN 保留 fast，阈值/强候选 helper 不变）、`message_builder.py`（deep-only 证据/融合/正式裁决 header/evidence context；用户请求/首调/停止/状态/LAST CHECK/finish 结构与指引、fast 提示未改）、`controller.py`（deep 提示/review 用统一 CN，执行/触发/权限/去重/预算不变）、`evidence_tokenizer.py`（deep-only reading/candidate note/artifact meaning 说明；数值/结构不变）；`text_action_audit_14151.py` 离线五类审计并让 `analyze_deep_dual_14150.py` 委托新口径。提示：基础深判 44,569/9,526/`8270f418371e3fea`→49,876/10,482/`eb2ffa1a5ff4169e`；调查 46,309/9,785/`5a327d00aa1c9466`→50,050/10,461/`59b81f8413427d85`；正式裁决 44,174/9,359/`2ceea5e43b445c2e`→50,585/10,508/`e8a1db02d24f8b73`；last_check 292/153、阶段切换590/212、schema369/111、finish结构1,436/281、finish指引501/104 均不变；fast `7d4bfa117fab7a84` 不变。实际 trace 证据包：TruFor 3,006→3,426 tokens（+420），PIM 5,425→5,570（+145），局部提示 1,155→981（−174）。全量 pytest **1991 passed, 6 skipped**；代码提交 `f1eaebd1/22f6b633/8f980689/5482abac/f873c539`。 | 提示净增约 +676/+1,149 tokens，输入 token 仍因调用/轮次减少而下降；后续若扩量需监控长提示对上下文/成本的影响。 |
| AD-2 | 判断质量四组指标 | A/B/C/D：总体判对14/13/14/13；真图FP0/1/0/0；总体弃权2/2/2/3；局部正确8/8/6/5；编辑局部Tampered4/4/2/4；未编辑局部FP1/1/2/2；编辑/未编辑局部弃权1/3、2/3、4/2、4/5；both8/7/6/5；bbox/pixel IoU A .3256/.2768、B .3097/.2512、C .1288/.1014、D .3005/.2410；最终标签冲突0/1/0/0，校验失败0/1/0/0，synthesis 16/15/16/16。 | 相对 C：局部 Tampered 检出 2→4/8、IoU 明显恢复，但总体/局部正确/both 回退（0824、024original、Midjourney303 损失，44747/026edited 收益）；未编辑局部 FP 2/8 未改善。 |
| AD-3 | 强候选/双专家/PIM 采纳与融合 | bbox/候选ID 实际采纳口径（排除明确可见结构解释的候选；不采用 controller shared-evidence_id 回退）：强 TruFor 候选采纳 B2/7、C2/7、D4/7；仅因自然外观/无可见痕迹否决 B1/C1/D0；明确同区反证排除 B2/C2/D1；其他/未讨论 B2/C2/D2。双专家有效同区候选采纳 B3/7、C1/6、D4/7。PIM 新/重定位事件 B18/C21/D18，采纳1/2/2，未采纳17/19/16，定位改善1/1/1。PIM 未同区确认导致强 TruFor 降级疑点 B1/C1/D0；不同区域/图级/峰值误引用疑点样本 B0/C2/D3（D：024edited 图级0.5006当局部响应；026edited/55762 PIM峰值0.9725/0.722当区域响应）；低PROBE与局部Tampered写冲突 B1/C0/D0。 | 44747/026edited 改善；但 67476 PIM c2 更完整定位（GT mask像素IoU .592 vs TruFor .247）仍未采纳；026original/SD15 未编辑局部FP仍在；水印实际结构检查不稳定（024original 漏识别、026edited 正确排除）；图级/峰值误写仍存。 |
| AD-4 | 统一新口径文字-动作审计 | 五类 B/C/D：B negated1/continue2/sufficient0/planning0/measured_uncalled4（严格7，总7）；C 0/8/0/1/0（严格8，planning1，总9）；D 0/5/0/0/0（严格5，planning0，总5）。D 严格事件均为局部调查尚未测量/未测量却 finish（44747、67476、SD15、Midjourney×2），无①③⑤；C planning mismatch 0824（写 using PROBE 实调 TruFor），D 51724edited planning 提 TruFor/PIM 背景未明确选工具按新口径不计。旧报告口径 B strict2/C strict0、B planning0/C planning1；新口径重算同一 B/C 得 B7/C8，补出旧脚本漏检的 continue-needed、已测 PIM 未调用等；排除规则引用/残余不确定性/能力描述误报。回归测试含真实 3aac（当前调查未完成）、51724edited（无需调用PIM却调用）、columbia（PIM未被调用+需进一步调查）、0824（planning PROBE vs TruFor）及合理结束/继续、能力描述、否定转折中英文反例。 | 审计为离线语义启发式，已人工校验关键案例与新旧口径差异；不进入控制器、不拦截/重试/自动改判。D 仍有 4 样本 5 次局部未测 finish，覆盖率/停止行为未解决。 |
| AD-5 | 重点案例（D） | 44747 C Fake/Uncertain→D Fake/Tampered；026edited C Uncertain→D Tampered（水印具体同区反证排除强候选 c2）；55762 保持 Fake/Tampered PIM同区采纳；columbia 保持 Fake/Tampered 单TruFor+双专家同区；67476 保持 Fake/Uncertain（PIM扩展c2定位改善未采纳）；024edited C Not tampered→D Uncertain（仍漏检，且图级0.5006勿作区域响应）；024original C Not tampered→D Uncertain（强候选c2未采纳且漏识Imagen水印）；026original C FP Tampered→D FP Tampered（水印区域强候选被误采纳）；SD15 C/D FP Tampered（强TruFor候选直接采纳FP）；0824 Real/Not tampered→Uncertain/Uncertain（首调TruFor无PROBE、重复PIM跳过）；3aac/51724auth/51724edited 仍 Uncertain；110 gecko Fake/Not tampered→Fake/Uncertain（GT局部Tampered均未检出）；Midjourney303 C Not tampered→D Uncertain（仅PROBE两次finish未测局部）；0858 保持 Real/Not tampered。 | 下一轮优先修：水印/logo 实际结构验证与排除一致性、禁止图级分数/峰值写成区域响应、非清晰样本首调退化（0824）与局部未测 finish 覆盖，以及 PIM 更准确定位的采纳策略；本轮不改阈值/提取/控制器权限。 |
| AD-6 | 保留收益与成本 | D 首调 probe/trufor/pim 7/7/2（C11/2/3），明确局部疑点4张局部首调 C3/4→D4/4，首调理由一致16/16；首裁前两维已测3→6/16、≥2专家6→11；主动补测9→16、LAST CHECK返回调查12→6、后补测17→8；单/双/三专家1/4/11→1/6/9；PIM总调用14→14（A类5/5、B类5/5、C类4/5→3/5、D类0/1→1/1）；专家调用42→40、轮次112→97、输入/输出token 2,204,613/45,778→2,001,880/38,727、端到端均值183.8→158.6s（P95 290.9→244.3s）、峰值显存29.85GB、格式重试/截断0/0、预算耗尽0、协议违规0、重复跳过1（0824）。 | 局部首调清晰样本4/4与停止成本有收益，但非清晰样本也更多首调局部专家，0824因此失去PROBE测量并退化；LAST CHECK覆盖率/局部未测finish仍需观察。 |
| AD-7 | 交付、提交与范围 | 结果 `sft_data/deep_dual_investigation_14151_20261219/`（README、records/traces/runs、analysis report/summary/per_image/cases/candidate_adoption_table/adoption_cases/prompt_comparison/evidence_pack_comparison/prompts/evidence_*）；提交代码 `f1eaebd1`/`22f6b633`/`8f980689`/`5482abac`/`f873c539`、结果 `0c8d37be` 及本文档提交；更新 plan §14.151、KNOWN_ISSUES §AD、EXPERIMENT_REVIEW §24、本日志；推送当前分支；main 未合并。 | 本轮完成16图后停止等待审核；不扩剩余44、不合并main、不开展SFT/200图复测；未改专家模型/阈值/候选提取/快判/独立synthesis/控制器拦截或自动改判。 |

## AE. §14.152 §14.151 版本剩余44张补齐与完整60图三组对照问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.151（`dac41618`）运行时保持不变，仅补齐原60图剩余44张（复用 §14.149 分批清单/顺序，batch1 22 + 自动 batch2 22，44/44、0 failures、prompt/artifact hash 0 mismatch），合并 §14.151 原16与完整60，与 A=§14.141 main、B=§14.149 双目标做三组/分层对照；离线修正审计否定上下文误报（+回归测试）。详见 `plan.md` §14.152、`EXPERIMENT_REVIEW.md` §25、`sft_data/deep_dual_investigation_14152_20261219/README.md` 与 `analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AE-1 | 运行范围、协议与可复现性 | 运行时未改（`dac41618`）；调度器 `366dbbf4`，分析/审计 `a2e5316e`，结果 `050973de`；batch1 16:48:06→17:55:55（22/22，4069.4s）、batch2 17:55:56→19:05:08（22/22，4152.57s），0 failures/0 protocol violations；GPU vGPU-32GB 32760MiB，cgroup 96636764160，C峰值显存32.18GB；prompt hashes 与 §14.151 全一致（0 mismatch），C60 trace 请求 `1beb437b0d5975e9`/system `e8a1db02d24f8b73`；全量 pytest 1991 passed/6 skipped。 | 分阶段正式裁决/复核单独 elapsed_s 三组均未记录，仅合并 investigation_elapsed_s 可用；A 历史无 phase/abstention 字段，统一审计不可比。 |
| AE-2 | 完整60检测与定位 | A/B/C：总体正确53/48/50（88.3/80.0/83.3%），BA .868/.7847/.8125，Real24 判对/FP/弃权19/2/3、17/3/4、17/3/4，Fake36 34/1/1、31/2/3、33/1/2，edited Tampered 12/5/1、11/4/3、12/2/4，unedited 30/3/9、22/6/14、26/8/8；局部正确42/33/38（70.0/55.0/63.3%），局部BA .6905/.5675/.6428，both 40/31/35；bbox/pixel IoU .4578/.4079、.4074/.3554、.4776/.4109；命中率66.7/55.6/61.1%，Tampered+定位正确12/10/11；C校验失败1、synthesis 59/60。 | C 相对 A 总体/局部/both 均回退（-3/-4/-5），未编辑局部FP升至8/42（A3/B6）、真图FP3（A2/B3）；C 相对 B 总体/局部/both 提升（+2/+5/+4）但未编辑FP+2；IoU C最高。 |
| AE-3 | 分组与五数据集 | Real/Fake/edited/unedited 与五数据集分表完成（报告§2.2/§2.3）；C 完整60 局部不足集中在 EditBench 5/12（未编辑FP3/6）与 GenImage 5/12（未编辑FP3/12）；AutoSplice C 局部8/12高于A/B但总体9/12；Columbia C 局部11/12=91.7%最高；原16样本小（Columbia1）比例需谨慎。 | 剩余44中未编辑局部弃权明显下降（C 3/34=8.8% vs old16 5/8=62.5%）但FP上升至6/34=17.6%，需提示词/融合降低水印/自然结构误报。 |
| AE-4 | 自主调查与首次裁决/停止 | C 首调42/15/3（A55/5/0、B59/1/0），代理明确局部疑点局部首调17/22 vs B1/21，人工4张C4/4；首次裁决前整体/局部已测C46/26 vs B59/41，两维均测C12/B40，无局部测量却给明确局部C24/B5、无整体测量却给明确总体C9/B0；首裁前≥2次调用C24/B40；主动/LC后补测C33/24 vs61/37（占比35.1:64.9%）vs B71/40 vs43/23；首次finish后LC返回C39/B23；单双三C3/20/37 vs B0/6/54 vs A4/49/7；PIM调用C46/B54/A8、PIM首调C3；无PROBE总体弃权C2（3aac/0824）、无局部专家局部弃权C1（Midjourney303）；调用顺序C8种。 | C 虽减少机械三专家与PIM调用，但首裁前局部未测/提前finish严重，依赖LAST CHECK退回与后补测（50次/39样本，后补测61次/37样本），审计C19条continue_needed_but_finished；停止策略与“两维测量后finish”一致性需优先修复。 |
| AE-5 |  Adoption/融合与误报/误引用 | 强TruFor样本采纳率C编辑77.8%/未编辑57.1%/总68.8%（B66.7/28.6/50.0，A77.8/28.6/56.2%）；候选C11/17=64.7%（A52.9/B47.1），否决C同区反证1/自然2/未讨论2/其他1；双专家同区C13/20=65.0%（B47.4/A0）；PIM新/重定位C64采纳10（独立4.0%/重定位57.1%），定位改善1未采纳1（67476 c2）；PIM未确认降级C0（B2/A1）；误引用C3（PIM峰值2、TruFor图级1），B0，A6（TruFor图级）；低PROBE+局部Tampered误判冲突C1（sub13 edited验证失败）/B1（sub19 edited）/A0，正确协调C2/B7/A3；自动正向结构FP C2/B3/A0，人工结构相关FP C4/8（水印3自然1）、B3/6、A2/3。 | 采纳与定位指标改善未转化为相对A的总体/局部净提升；水印区域FP仍3例（081/026/016 original，其中016正向、081/026否认水印仍判Tampered）；C 9e37自然视觉/阴影误报且工具候选未覆盖请求区域；PIM峰值/图级分数误引仍3句；PIM定位改善案例仍未采纳。 |
| AE-6 | 稳定性/成本/审计与案例问题 | 专家调用均值A/B/C 2.05/2.9/2.567，轮次4.867/6.833/7.033，端到端均值117.0/209.2/178.6s，token 4.87M/8.62M/9.02M，峰值显存29.72/31.86/32.18GB；格式重试9/19/6、截断9/19/4、重复跳过0/2/2；会话预算耗尽0/0/0，forced_conclusion 0/0/0；validation_failed 0/3/1（全部budget_exhausted，非会话预算耗尽），标签冲突0/3/1，synthesis 60/57/59。C sub13 edited：低PROBE+局部Tampered进入预算耗尽校验失败（synthesis skipped_invalid_verdict）。B sub04 edited：校验后JSON verdict改为Fake但reasoning仍写“整体判断Real”（仅校验JSON标签未校验文本）。统一审计B strict10（negated1/continue4/sufficient1/measured_uncalled4），C strict19（全continue）；A不可比。离线审计修正否定上下文1例（C20→19），新增回归测试。 | 需工程修复：分阶段耗时记录、文本-标签一致性校验/失败降级、统一审计与验证衔接；需提示词修复：低PROBE与局部Tampered关系不得导致校验失败、停止前两维测量、引用约束与结构匹配；成本上C输入token最高（9.02M）且轮次最高（7.03），LAST CHECK返工显著。 |
| AE-7 | 交付、提交与范围 | 新44原始records/traces/配置、完整60合并、三组逐图CSV/JSON、候选采纳表、统一审计、cases/report/README、provenance已保存；代码提交`366dbbf4`/`a2e5316e`，结果`050973de`，文档随本提交；更新plan §14.152、KNOWN_ISSUES §AE、EXPERIMENT_REVIEW §25、操作日志；推送当前分支（待推送后日志补记）。 | 当前C不宜直接作为后续SFT唯一候选Base（六问建议：①工程修复②提示词优化③稳定后再SFT）；本轮未合并main、未SFT/200图复测，完成60图后停止等待审核。 |

## AF. §14.153 §14.152 完整60图离线错例分析问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

仅复用 §14.152 完整60既有 records/traces/专家证据/候选/热图/原图与 A/B 历史结果，不重新运行模型/专家、不改运行时。详见 `plan.md` §14.153、`sft_data/offline_analysis_14153_20261219/README.md` 与 `analysis/report.md`。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AF-1 | 8张未编辑局部FP逐图与配对 | C FP 8/42（A/B/C 3/6/8）：水印3（eb081/026/016 original；TruFor 0.873-0.896、PIM同区/合并0.818-0.902；模型漏识/否认水印或把水印当后期添加）、生成伪影3（SD15 TruFor0.776/0.650近强档接受、Firefly PIM手臂0.925、dfe5 PIM人脸0.955+TruFor0.719/0.337 IoU0.412）、真实照片自然主体2（9e37 请求bbox白椅/PIM黄椅0.817/TruFor非强，最终bbox无工具高响应仍凭视觉Tampered；62b 鲸鲨双非强0.840/0.474+0.853 IoU0.722升级Tampered）。正例配对含单强sub04/sub11、双强44747/sub19/41587、PIM-only强63067、水印同源编辑版081/026/016 edited、非强真编辑eb016 edited。 | 简单把强档提高/拒非强会损失eb081/eb016 edited等真召回；需A/B/C/D组合处理：水印客观核验、bbox接地、非强无正证不升级、PIM-only内容门槛、SFT校准。 |
| AF-2 | 60图停止/补测统计 | 首调后1次调用即finish 36/60（probe34/trufor2/pim0）；probe-only 33/34后补局部，Midjourney303从未补；首裁前调用1/2/3=36/15/9（≥2=24）；首次finish目标未测48/60（仅整体34、仅局部14；两维均测12中4例首裁局部仍Uncertain）；首裁无局部测量却明确局部24、无整体测量却明确总体9；LAST CHECK返回39样本/50次，后补测37/61（trufor33/pim25/probe3），2例返回不补（Midjourney303/0808）；补测后局部改善4/退化1(SD15 FP)/不变29/仍错改写3；19条continue_needed_but_finished审计（18样本，全为局部未测/需验证却finish）。 | Midjourney303因issue去重静默接受+coverage failed仍completed；0824/3aac local-only无PROBE终止未拦；Wukong把TruFor已测写成未测；0808 LAST CHECK后不补PIM；11例强TruFor后仍调PIM（约7例低价值）；合理早停正例2 sub11/sub04及8例edited局部强。 |
| AF-3 | sub13 edited 标签冲突复盘 | 4次formal verdict Uncertain/Tampered（T4/T5/T8/T9），T9 model_turns9/9 budget_exhausted、verdict_validation_failed=true、synthesis skipped_invalid_verdict；TruFor0.946/0.924+PIM0.927 IoU0.878强同区，PROBE6.3e-05低；模型四次复述规则仍以低PROBE否决overall Fake；T4/T8 coverage_review rewrite、T5 closing_gap返回补probe耗2轮；final gate仅当turn<budget才纠正，T9无轮次；无feedback送达。其余59张成功修正2例：sub18 edited（1次LAST CHECK coverage→Fake/Tampered，5/9）、eb016 edited（T4冲突→T6 final validation correcting→T7 pass_after_correction，7/9）。C其他未解决覆盖：Midjourney303 local_uncertain_without_trufor、0857 overall_real_with_whole_fake_evidence、eb016 original edit_process_claim均completed；B 3失败3修正、A 0。 | 一致性检测正确但恢复/预算顺序缺陷；需P0工程：预留纠正轮/调整LAST CHECK与final gate优先级/安全降级或人工标记；模型规则遵循需SFT S-01。 |
| AF-4 | 代码/提示词归属与问题清单 | 12项问题（主A5→I-01/02/03/04/12；B2→I-05/06；C4→I-07/08/09/10；D1→I-11；多项兼类）：finish无门控+coverage去重（I-01,P0）、标签冲突预算边界（I-02,P0）、grounding仅evidence_id不验bbox（I-03,P0）、水印客观核验缺失（I-04,P1）、CN_DEEP非强同区/PIM独立强缺防线（I-05,P1）、提示停止/双目标冲突（I-06,P0）、低PROBE规则不执行（I-07,P0）、跨区/坐标错位（I-08,P1）、强TruFor选择性采纳（I-09,P2）、11例低价值PIM（I-10,P3）、专家局限/水印数据边界（I-11,P2）、分阶段耗时记录缺口（I-12,P2）。 | 历史§14.144/146/147/150/151已证大幅改提示/强制专家/只调语义效果有限或互相抵消，避免重复；下一轮先P0工程+P1最小提示，再SFT。 |
| AF-5 | SFT前优先级与基线建议 | P0：I-02、I-01/I-06、I-03；P1：I-04、I-05、I-07短提醒；SFT计划S-01~S-05（低PROBE冲突、证据采纳/跨区/校准、停止/补测、坐标引用、专家局限不入SFT）；原60/200只分析评测不入训练。基线：**暂不将§14.152(C)固定为下一阶段SFT唯一候选基线**；C总体50 vs A53/B48、局部38 vs A42/B33、both35 vs A40/B31、未编辑FP8 vs A3/B6、validation1/synthesis59、审计19 vs B10、首裁前局部已测26 vs B41；优势IoU0.4776/0.4109最高、强TruFor采纳64.7%/双专家65.0%最高、优于B总体/局部/both；建议先修P0/P1并复测原60，再评估C-fixed，当前若选检测稳定性参照优先A main。 | 需用户审核后再决定是否按此路线进入下一轮工程修复/最小提示/SFT数据准备；本轮未改运行时、未SFT/200图、未合main。 |
| AF-6 | 交付、提交与范围 | 脚本`scripts/analyze_offline_error_14153.py`/`_report.py`提交`b6b55edc`；结果`e7952310`（`sft_data/offline_analysis_14153_20261219/`：report.md、summary.json、fp8_*/positive_pairs/stop60/label_conflict/strong_before_pim/audit/issue_matrix/sft_plan/README）；文档随本次提交推送；未改运行时/未SFT/未200图/未合main。 | 已完成分析并停止等待审核。 |

## AG. §14.154 最终标签一致性检查与预算分配修复问题清单（2026-12-19，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.152 运行时与 §14.153 离线分析，修复最终标签一致性检查优先级/反馈合并/一次 extra final-only 纠正与 `fp8_per_image.csv` 导出；保留 §14.151 首调/融合/停止/PIM/区域引用与快判，不改专家/缓存/阈值/标签语义。详见 `plan.md` §14.154、`sft_data/deep_dual_investigation_14154_20261219/README.md` 与 `analysis/report.md`。原问题编号 I-01～I-12 保留如下。

| 编号 | 项 | 结果/证据 | 剩余风险/后续 |
|---|---|---|---|
| AG-1 | 已修复 I-02：标签冲突优先级、合并反馈与预算边界（主线） | 正式裁决接受后、LAST CHECK 反馈/返回调查前先检查 `local Tampered → overall Fake`，独立于 LAST CHECK 开关/`last_check_seen_issues` 去重/普通复核次数；过滤重复 `overall_not_fake_with_local_tampered` coverage 条目，把其他结案（coverage/local_closing/candidate_exclusion/closing_*）与 `certainty` 问题合并为 conflict-first 单条反馈（四要点+保留局部证据/定位+控制器不改标签）。常规预算余量用现有轮；最后一轮/强制结案走一次 extra final-only（不重开调查/不调专家/不重复普通 LAST CHECK，每会话最多一次，工具调用只记录不执行）。失败保留原始/纠正输出与 `verdict_validation_failed`+failure_reason，synthesis 走既有 skip；`local_downgrade_audit` 记录降级前后标签/证据/理由并给出 `reasonable_rejudgment`/`downgrade_merely_to_clear_conflict`/`unclear` 分类；`turn_accounting`/`extra_final_only`/phase turn counts 区分普通轮与 extra 轮。提交 `622ed0e5`。 | 降级分类为基于模型文本/引用的启发式审计，不代替人工复核；extra final-only 真实模型路径未在三图中触发（三图均由常规预算 T4→T5 修正），由合成回归覆盖；未改 LAST CHECK 非冲突路径/调查停止/证据融合。 |
| AG-2 | 已修复 §14.153 导出遗漏：`fp8_per_image.csv` 仅 1 行 | 修复 `scripts/analyze_offline_error_14153.py` 单元素列表字面量只导出最后 `sid` 的问题，新增 `write_fp8_per_image_csv()` 与 `--fp8-csv-only` 复用既有 `fp8_analysis.json`：重生成后 8 行（8/8 样本），`sample_id` 集合与 JSON 完全一致，逐行 `final_verdict/final_local/C_verdict_local` 校验通过；修复后 CSV 提交 `3200240e`。 | 其他离线分析 CSV 未发现同类遗漏；若后续重跑完整分析仍会调用同一 helper 保持一致。 |
| AG-3 | 部分修复 I-07（低 PROBE 与局部 Tampered 关系）：反馈规则明确 | 新一致性反馈明确写入四要点（总体 Fake=整图生成或局部篡改任一成立；PROBE 低分仅减弱整图 AI 生成嫌疑，不能否定局部编辑；真实底图+局部 Tampered 仍为 Fake；不得仅为一致性降级局部），三图真实运行均在同一反馈后修正；`sub13` 旧 `Uncertain/Tampered`（9轮/3专家/校验失败/synthesis跳过）→新 `Fake/Tampered`（5轮/2专家/`pass_after_correction`/synthesis完成），共享 TruFor/PIM 证据指标一致、bbox `[0,330,873,996]` 与两 evidence_id 保留。提交 `622ed0e5`。 | 仅三图验证，不能替代完整60分布结论；模型对复杂/相反证据的规则遵循仍需后续原60复测与 SFT S-01 正反例；未改整体提示词。 |
| AG-4 | 已修复项的回归覆盖 | `tests/test_final_validation_budget_14154.py` 11 项 + 更新 `test_last_check_dedup.py`/`test_shared_first_look_last_check.py`：正常裁决不额外耗轮；有剩余预算冲突走现有轮+合并反馈；最后一轮冲突 extra final-only；LAST CHECK 关闭仍校验；去重/措辞变化后仍校验；extra 后仍冲突保留两向输出/失败原因/synthesis 跳过；extra 注入工具调用不增加 expert calls；仅消除冲突降级 vs 有局部证据降级审计；phased 强制结案 extra 与 turn record/phase 核算。全量 pytest `2002 passed, 6 skipped`（98.56s）。 | 测试为确定性脚本，不代表真实模型在所有冲突样本上必然服从；三图结果仅作本次端到端冒烟。 |
| AG-5 | 三图真实运行对照（§14.152 C → §14.154） | 配置与 §14.152 相同（Qwen3-VL-8B Base `0c351dd0`，BF16/greedy/non-thinking，turn budget 9/expert 5/max_new_tokens 2048，LAST CHECK/candidate exclusion/分离阶段/独立 synthesis），20:25:27→20:31:59 CST，3/3、0 failures、prompt/artifact hash 0 mismatch。`sub18` 与 `eb016` 保持 `Fake/Tampered`/synthesis completed；`sub13` 由失败变 `Fake/Tampered`/completed；三图最终轮次均 5（sub13 9→5、sub18 5→5、eb016 7→5），专家调用均 2（sub13 3→2，去掉旧版 LAST CHECK 返回补 probe 返工）；eb016 原 T5/T6/T7 三次反馈合并为 T4 一次 1681 chars（冲突+局部非强候选+certainty）。三图均未触发 extra 轮（`extra_final_validation_turns=0`）。 | 仅三图验证，未复跑完整60或200图；不能由三图推断完整60指标变化；未改快判/首调/融合/停止/PIM/区域引用。 |
| AG-6 | 原问题清单剩余项（保留 I-01～I-12 编号） | 本轮未触及：I-01（finish 无目标门控+coverage 去重静默接受）、I-03（grounding 仅验 evidence_id 不验 bbox 高响应）、I-04（水印/非目标结构无客观核验）、I-05（CN_DEEP 非强同区/PIM 独立强缺防线）、I-06（停止/双目标提示冲突）、I-08（跨区/坐标错配/视觉幻觉）、I-09（强 TruFor 选择性采纳）、I-10（11例低价值 PIM）、I-11（专家局限/水印数据边界）、I-12（分阶段耗时/可观测性缺口）。I-07 的低 PROBE 规则反馈已补充但模型遵循仍需 SFT/复测（见 AG-3）；I-02 已修复（见 AG-1）；§14.153 的 CSV 导出缺陷已修复（AG-2）。 | 仍建议按 §14.153 优先级：先复测原60评估 P0/P1，再做最小提示/水印客观核验/停止闭环与 SFT；本轮不修改这些机制，避免范围扩张。 |
| AG-7 | 交付、提交与范围 | 新结果 `sft_data/deep_dual_investigation_14154_20261219/`（samples_3、run_summary、README、runs/three records/traces/prompts/run.log/run_meta/prompt_comparison、analysis comparison/report/turn_comparison）；脚本 `scripts/run_three_14154.py`/`compare_three_14154.py`/`make_readme_14154.py`；提交代码 `622ed0e5`、结果 `3200240e`、原始运行产物 `b9ab317f`，文档随本次提交；全量 pytest 2002 passed/6 skipped；未改 main、未 SFT、未完整60/200图。 | 等待用户确认下一步；推送当前分支结果见操作日志补记。 |

## AH. §14.155 深判调查结束语义与空间证据引用一致性修复问题清单（2026-12-19→2026-12-20，分支 `codex/deep-investigation-state`，未合 main）

基于 §14.154 最新代码，统一深判调查结束语义、完善空间证据引用一致性，完成原60图代表32+剩余28真实运行与 A/B/C/D 四组对照（D=§14.155，含 §14.154 一致性/预算修复；另对照 §14.154 三图）。保留 §14.150 首调、§14.151 局部证据融合、模型自主选择/补测/结束权限、不改快判/专家模型/阈值/缓存/未SFT/未200图/未合 main。详见 `plan.md` §14.155、`sft_data/deep_dual_investigation_14155_20261219/README.md` 与 `analysis/report.md`。原问题编号 I-01～I-12 全部保留，并新增 I-13/I-14。

| 编号 | 项 | §14.155 结果/证据 | 状态/后续 |
|---|---|---|---|
| I-01 | finish 无目标门控 + coverage 去重静默接受（P0） | 仅统一文本语义：首次 finish 同时说明两目标 60/60、充分 58（C11）、歧义 27（C2）、未测 48（C33）、不可用/失败 8（C0）、未测局部写成未发现局部编辑 0（C5）；但首次 finish 前调用 1/2/3+=33/17/10（C36/15/9），仅整体/仅局部/两者 32/16/12（C34/14/12），仅 PROBE 首 finish 32/60（C34）全部被 LAST CHECK 拉回，局部未测仍大量提前结束；未增加控制器门控。 | 提示层改善、行为未解决；仍适合 SFT/后续 stop 政策闭环，不作为本轮已修复。 |
| I-02 | 标签冲突预算边界（P0） | §14.154 机制保持：D validation 状态 pass56/pass_after_correction4、validation_failed=0、final_label_conflict=0、extra_final_only 使用0、local_downgrade=0、synthesis 60/60；4 例冲突均走常规余量纠正成功。相对 C validation_failed1/synthesis59 改善。 | 已验证保持；extra final-only 真实模型仍未触发（由合成回归覆盖）；继续观察预算边界。 |
| I-03 | grounding 仅验 evidence_id 不验 bbox 高响应（P0） | 新增/完善空间复核接入 LAST CHECK：触发 8/60 样本、10条，corrected4（9e37、67476edited、026edited、016original），最终未解决2（dfe5、026original），最终区域与引用候选分离0，requested low response7，合理语义扩展保留1（026original）；误引用审计 D0（C3）。9e37 引用改为实际 PIM c4 但标签仍 FP；026edited 复核后 Fake/Tampered→Fake/Uncertain；控制器未改标签/bbox。 | 部分修复；仅8触发、2未解决、1例编辑图降级需人工复核；空间核对规则/锚点覆盖与误伤边界需继续研究。 |
| I-04 | 水印/非目标结构客观核验缺失（P1） | 未新增客观水印检查；C FP8→D FP6（解决 eb081 original、62b、SD15、Firefly20aff；新增 ADM161、Google Imagen4；遗留 026orig/016orig/9e37/dfe5）。eb026/016 original 水印 FP 仍在；ADM161 weak TruFor 0.582/rel.695 已转 Tampered。 | 行为部分改善但问题未解决；仍适合 SFT/客观结构核验后续。 |
| I-05 | CN_DEEP 非强同区/PIM独立强缺防线（P1） | 强采纳全面下降：强 TruFor 8/17=47.1%（C11/17=64.7%）、双专家同区10/19=52.6%（C13/20=65%）、强 PIM5/9=55.6%（C7/7=100%）；非强候选采纳6/171=3.5%（C4/173=2.3%），未编辑FP非强采纳3；63067 edited PIM-only强0.941因 LC 后旧 finish 未采纳而丢检；ADM161/Google Imagen4 新增局部FP。 | 未解决且证据采纳退化；优先修复采纳/校准并纳入 SFT 正反例。 |
| I-06 | 停止/双目标提示冲突（P0） | 提示文本冲突已统一（删除 no requirement to measure both dimensions，四状态/证据关系/不把未测写未发现局部编辑/不以Overall Fake忽略局部）；首次 finish 文本指标显著改善（见 I-01），但行为主动补测未增、LAST CHECK 返回40样本/48次（C39/50）仅小幅变化。 | 文本已修；行为未解决（模型遵循问题），需 SFT/后续政策。 |
| I-07 | 低 PROBE 规则不执行（P0） | §14.154 冲突反馈保持；D low_probe_local_tampered_conflict_samples=0（C1）、validation_failed0；总体正确48 vs A53/C50，大量保守弃权，低 PROBE 与局部关系在模型推理层仍不稳定；本轮未改提示的该规则主体。 | 部分改善（审计冲突项0）/行为仍需复测与 SFT；不宣称彻底解决。 |
| I-08 | 跨区/坐标错配与视觉幻觉（P1） | 空间核对触发8、最终区域与引用候选分离0、误引用审计0（C3）为改善；但最终未解决2（dfe5 文字/结构化同区冲突、026original 不同区候选作同区支持）、9e37/dfe5/026orig/016orig 局部FP仍在、026edited因反馈降级。 | 部分修复；仍需处理未解决复核与合理区域/弱证据交互。 |
| I-09 | 强 TruFor 选择性采纳（P2） | 采纳率47.1%（C64.7%、A52.9%），强候选总采纳42.9%（C70%），编辑Tampered检出10（C12），未编辑FP6（C8）伴随局部弃权23（C12）；强证据未采纳/降级增多。 | 未解决且退化；强证据采纳与不确定度校准适合 SFT。 |
| I-10 | 低价值 PIM 调用（P3） | PIM调用率46/60=76.7%（同C），强TruFor之后仍调用PIM14样本，PIM首调0（C3）；PIM新候选事件60/采纳8（C64/10），定位改善1/未采纳0（C1/1）；PIM调用与收益不匹配仍存在。 | 未解决；仍为低价值调用/策略问题。 |
| I-11 | 专家局限/水印数据边界（P2） | 未改专家模型/阈值/缓存/数据边界；TruFor/PIM对水印、生成伪影与真实主体的响应局限仍在原案例中可见（026/016 original FP、9e37/dfe5 FP、eb081/ADM161等）； | 保留；不进入本轮代码范围。 |
| I-12 | 分阶段耗时/可观测性缺口（P2） | 已新增 B/C/D phase_model_stats 分阶段 token 与四组 synthesis token/耗时统计；A 无 phase_model_stats 标 N/A；formal/review 各自 elapsed_s 仍无记录（investigation_elapsed_s 为 synthesis 前合并耗时），按 N/A 标记不推测。 | 部分改善（token/synthesis 成本可拆分）；单独 elapsed 仍缺。 |
| I-13 | 新发现：LAST CHECK 后旧 finish 理由重复/仍称局部未测但实际已测 | D 2 样本（Firefly 20aff、63067edited；另有 Seedream 6f2 reason identical），C 3 样本；63067 在已调用 TruFor/PIM 且 PIM 强0.941 后仍输出旧“no local tool called/unmeasured”finish 并据此 formal Uncertain，丢 PIM 强编辑检出；LC 前后理由完全相同 3 样本。 | 新问题（模型状态遵循/复述退化），需后续最小修复/数据；本轮不修改策略重跑。 |
| I-14 | 新发现：格式重试/截断/协议违规/重复与成本上升 | D format_retries 21（13样本）vs C6、truncated 18（10样本）vs C4、protocol_violations2（eb70b946）vs C1、duplicate_skipped5 vs C2；eb70b946 单样本 format_retry6/truncated7/pv2/9轮/986.7s；D 端到端均值227.0s vs C178.6s（+27%），输入token10.35M vs C9.02M，轮次7.08 vs7.03；无预算耗尽/强制结案，validation/synthesis仍正常。 | 新工程稳定性/成本退化；优先排查长生成/格式约束与截断来源，不把它误判为预算失败。 |
| AH-1 | 代表32门禁与完整60运行 | 代表32 21:03:24→22:58:43（32/32、0 failures、artifact mismatch0、rc0）；门禁指标局部13→14、FP8→5、编辑Tampered11→9、IoU下降、LAST CHECK15→18；协议validation0/synthesis32/32/pv0，无系统性崩溃，按授权继续。剩余batch1 23:01:46→00:03:52（14/14、0 failures、3726.64s、rc0）→batch2 00:03:53→00:54:27（14/14、0 failures、3034.07s、rc0）；合并60/60。 | 已完成；未再改策略，最终结论见 report/plan。 |
| AH-2 | 交付、测试与范围 | 代码/测试已提交 `1d62e3d8`；新增分析脚本 `scripts/analyze_deep_dual_155.py`、`scripts/analyze_deep_dual_155_report.py`、`scripts/gate_representative_155.py`；结果目录含实际prompts/records/traces（representative/batch1/batch2）、combined_60、analysis（report/README/summary/per_image/spatial/finish/fp8/key_cases/three_image/provenance/representative_gate）；全量 pytest `2012 passed, 6 skipped, 2 warnings in 100.30s`；未改快判/专家/阈值/缓存、未200图/SFT/合main。 | 文档与结果提交随本次；完成60图后停止等待复核。 |

