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

## V. §14.156 推理性能分析与加速（2026-12-20，实验分支 `codex/inference-acceleration`，未合 main）

本节为从 `origin/main` `5b32d5cd`（§14.142 正式 Base：§14.133 快判 + §14.141 深判 + 独立 synthesis）新建分支后的状态快照。保留 `codex/deep-investigation-state` 实验分支，不合并 §14.145–§14.155 改动。本轮只做推理性能测量、独立推理层工程加速与 12 图对照；未改模型权重 `0c351dd0`/BF16/greedy/non-thinking、fast/deep/synthesis 提示词、专家权重/阈值/缓存口径、图像/证据内容、max_new_tokens（fast 1024 / deep 调查 2048 / synthesis 1024）、FIRST LOOK/LAST CHECK/candidate_exclusion、控制器调查/裁决/独立 synthesis 逻辑；未量化、未训练、未开展新 200 图正式评测、未合并 main。

### V.1 环境与基线实测（当前 GPU，原版 main 路径）

| 编号 | 项 | 结果 / 证据 | 剩余风险 / 后续 |
|---|---|---|---|
| V-1 | 环境与配置 | GPU `NVIDIA vGPU-32GB`，32760 MiB（可用约 32358 MiB），SM 80，L2 64MB；CUDA 12.4、PyTorch 2.5.1+cu124、Transformers 5.14.0、Python 3.12.3、cuDNN 90100；`flash_attn` 未安装、`vllm` 未安装；cgroup limit 96636764160；模型加载 Qwen3-VL-8B-Instruct `0c351dd0` BF16，`text_config.use_cache=True`、`_attn_implementation=sdpa`，模型加载约 7.4–7.5s，峰值加载显存约 17.53GB。 | 环境与历史 §14.142/旧分支不同 GPU 实例，不能直接按运行时数值复现；本轮所有基线均为同 GPU 现跑。 |
| V-2 | 12 图样本与口径 | `samples_12.json` 从原 60 图抽 12 张：GenImage 2、MNW 2、AutoSplice 2、Columbia 2、EditBench 4；Real 4/Fake 8；edited 4/unedited 8；覆盖真实/生成/局部编辑与单/双/三专家路径。基线/优化 Agent 对照使用 TruFor/PIM 既有 baseline60 cache + 本轮真实 PROBE 落盘 `probe_cache.json`（cache hit 口径）；真实专家另由 `benchmark_experts_14156.py` 在 fresh 目录测量。 | 12 图是性能代表集，不是准确率统计；行为差异需按报告逐图核对。 |
| V-3 | 原版 fast 基线 | 12/12 成功、0 failures，墙钟 424.553s（模型加载 7.40s），单图均值 34.55s（去首图加载调整）、P50 22.81s、P95 80.93s，101.75 图/小时；输入 347,358 tokens、输出 7,876 tokens；GPU decode 22.13 tok/s，mean TTFT 1.250s，vision 合计 8.06s，processor 4.82s，专家缓存查找/计时 0.17s，控制器/证据/产物残差估算 14.51s；峰值调用显存 23.71GB，GPU util 均值 79.07%；格式重试 3、截断 1、协议违规 0；重复前缀占输入 token 权重 0.6208。 | decode 主导（generate 402.2s 中 decode 355.9s，占 88.5%）；GPU 利用率未打满（79%），存在并发空间，但批处理数值路径可能改变输出。 |
| V-4 | 原版 deep 基线 | 12/12 成功、0 failures，墙钟 1680.693s（模型加载 7.45s），单图均值 139.12s、P50 143.19s、P95 198.27s，25.70 图/小时；输入 1,247,795 tokens、输出 30,338 tokens（63 调查 +12 synthesis）；GPU decode 20.91 tok/s，mean TTFT 2.398s，vision 合计 28.86s，processor 17.22s，专家缓存查找/计时 0.40s，synthesis 阶段合计 153.77s（9.15% 墙钟），控制器/证据残差估算 25.75s；峰值调用显存 27.51GB，GPU util 均值 90.36%；格式重试 1、截断 1、协议违规 0、synthesis 12/12 completed；重复前缀占输入 token 权重 0.9226。 | deep 已高度占用 GPU（90%），decode 占 generate 89.0%，前缀重复极高但 prefill/TTFT 合计 179.9s（10.7% 墙钟）；单流 decode 与显存容量是主要约束；未另跑 fixed dual/triple 当前 GPU 基线，成本估算用 §14.142 历史值并按本轮 deep 比例说明。 |
| V-5 | 真实专家隔离耗时 | 12 图 fresh 测量：PROBE 合计 28.677s（首次含加载 25.386s，后续均值约 0.30s；median 0.297s）；TruFor 合计 96.132s，mean 8.011s、median 7.749s、min 7.067s、max 10.847s（每图子进程冷启动）；PIM 合计 6.260s（首次含加载 3.856s/模型加载 2.772s，去除首次后均值 0.219s、median 0.207s）；缓存查找 TruFor 合计 0.394s（median 24ms）、PIM 合计 0.140s（median 10ms）。峰值显存 PROBE 2.68GB、PIM 1.13GB。 | 缓存命中 Agent 耗时不含 TruFor 真实 8.0s/图显著成本；真实在线口径需单列/实测（见 V.3）。 |

### V.2 加速实现与发现（工程层，不改策略）

| 编号 | 项 | 实现 / 证据 | 剩余风险 / 后续 |
|---|---|---|---|
| V-6 | 独立推理层 | 新增 `mllm/perf_profile.py`（ProfiledQwen3VLClient 只增加计时/事件/Stopper，不改生成参数；12 图 fast 与 smoke 验证与基线输出一致）；新增 `mllm/inference_runtime.py`：一次加载共享 Qwen3VL 权重/processor，`SessionQwen3VLClient` 保持每会话独立对话/协议/重试/预算/日志，`SharedBackend` 按 max_new_tokens 收集多会话已准备请求动态批处理（左 padding+attention_mask+mm_token_type_ids，greedy/non-thinking/预算/图像内容不变），`--memory-safe` 以 KV（含输入+完整生成预算）×1.25 + 激活余量 5+1×(B-1) GiB 缩批并在批量异常时回退单请求；`SessionExpertProxy` 通过锁+快照隔离 TruFor `_last`/PIM `_last_map`/layout；可选 `--image-cache`（按路径+mtime+size）；`--release-mode none` 去除每样本 `gc.collect()+empty_cache()`；原 `Qwen3VLClient`/`main.build_pipeline`/控制器/专家代码未改，`--runtime baseline` 保留为基准与回退。 | 多会话共享 raw 专家锁会串行化真实 TruFor 子进程；HF 批量无法提前移除已完成序列；当前未实现安全跨轮 KV/prefix 缓存。 |
| V-7 | 左 padding SDPA 慢路径与未填充优化 | 实测 Transformers 5.14 在左 padding 批量向 SDPA 传 4D bool mask，PyTorch 回退慢核（随机形状 B=2、L=6000、GQA 微基准单层约 4.56ms vs 无 mask 0.077ms/0.154ms；同长无 pad batch 显著更快）。优化层注册自定义 `sdpa` 接口：收到 4D padding mask 时按行切真实 token 后缀调用 `attn_mask=None` 的 SDPA（prefill `is_causal=True`，decode 无 mask，CUDA GQA `enable_gqa=True`；无 padding 时完全委托原始实现）；提供 CPU 单测与 masked 参考 allclose 校验（`tests/test_inference_runtime_14156.py`）。 | 逐行 Python/attention 小 kernel、批量 GEMM 与 prefill padding 开销仍存在；自定义接口只在优化运行时安装，需保持与新版 Transformers 的兼容复核。 |
| V-8 | vLLM 等后端评估 | 当前 `vllm` 未安装（ModuleNotFoundError），`flash_attn` 未安装。PyPI 元数据（2026-12-20 查询 `vllm==0.35.0`）要求 Python>=3.11,<3.15、`torch==2.14.0`、`transformers>=5.16.1,<5.26.0`、`flashinfer-python==0.7.6.post1`、`nvidia-cudnn-frontend>=1.33.0`、`nvidia-cutlass-dsl[cu13]==4.8.0` 等，与本机 torch 2.5.1+cu124 / Transformers 5.14 明确不兼容；阿里云镜像可查 0.35.0 wheel 约 205MB、0.11.0 约 418MB，但 `pip download --no-deps vllm==0.35.0` 因 DNS/网络超时（120s 超时无 wheel），且需大体积 torch/CUDA 重装与 Qwen3-VL 验证。按用户边界未大规模重装/换环境，保留 Transformers 基准；报告 §7 已列出 Qwen3-VL 多模态输入、连续批处理、prefix caching、图像顺序、eos/预算/终止与显存调度逐项兼容性验证清单。 | 未得到 vLLM 实测；若后续批准独立环境/新 GPU，优先验证 vLLM 连续批处理与 paged/prefix cache 的等价性和行为差异。 |

### V.3 12 图加速前后对照（快判已完成；深判完成后回填同一节）

| 编号 | 项 | 实测 / 证据 | 说明 / 风险 |
|---|---|---|---|
| V-9 | 快判加速前后（同 12 图/GPU/缓存口径） | 基线：墙钟 424.553s（模型加载 7.40s），单图会话均值 34.55s、P50 22.81s/P95 80.93s，101.75 图/h，GPU decode 22.13 tok/s，峰值调用显存 23.713GB，GPU util 79.07%，0 failures；c1：415.096s（1.023x），图/小时 101.75→104.07，decode 22.54 tok/s（1.019x），峰值 23.713GB，util 80.57%，raw 12/12 完全一致，0 failures；c2（memory-safe/image-cache/release none）：295.121s（1.439x），墙钟/图 24.59s（会话均值 44.98s 含排队），146.38 图/h，decode 29.05 tok/s（1.313x），峰值 29.293GB，util 82.22%，batch 2:14/1:6，0 failures；c4：253.12s（1.677x，去加载稳态 1.698x），墙钟/图 21.09s（会话均值 75.14s 含排队），170.67 图/h，decode 35.97 tok/s（1.625x），峰值 28.811GB，util 89.71%，batch 4:4/3:4/2:1/1:5（mean2.50），0 failures/0 protocol violations。阶段：c2/c4 GPU generate 402.2→278.1/240.2s，decode窗口 355.9→233.9/187.1s，TTFT 46.2→44.2/53.2s，vision 8.06→6.43/7.55s，残差 14.5→7.5s；c4 排队等待合计226.1s（500ms窗口与批次等待）。 | 快判墙钟加速 1.02/1.44/1.68x，未达 2–4×；decode 吞吐加速 1.02/1.31/1.63x。c2/c4 输出 token 总数 7876→6795/6728（行为变化使部分样本少生成 token/少调用专家），墙钟加速包含此效应；c2/c4 会话延迟高于基线而墙钟吞吐提升（单图延迟 vs 多图吞吐需分开看）。 |
| V-10 | 快判行为变化（原版 vs 优化） | c1 12/12 raw 完全一致、0 行为变化（仅 CPU/图像缓存与包装优化，输出逐字相同）。c2：raw完全一致1/12，行为字段变化3/12：3aac7d1b（首轮call0 turn1 char297：planning措辞差异；专家路径 probe→trufor→pim 变 probe→trufor，轮次5→4）、SD15 836（call0 turn1 char118：视觉描述差异；轮次2→3）、0824（call0 turn1 char89：视觉描述差异；轮次5→4）；其余8样本raw文本差异但解析后的标签/定位/调用顺序次数/轮次/bbox未变；verdict/local/bbox 3样本均保持。c4：raw完全一致1/12，行为字段变化5/12：除上述3个样本外，autosplice 51724 authentic（call0 turn1 char106 把镜片反射描述成卡通/宝可梦背景差异；首工具 trufor→probe；**verdict Fake→Uncertain**，局部/定位需复核）、autosplice 44747（call0 turn1 char108；轮次3→2）、columbia sub11 edited（call0 turn1 char37：raw planning 坐标描述 [692,267,975,612]→[692,268,975,612] 差异；解析后行为字段变化为 executed_order trufor→pim、first_tool trufor→pim，最终 suspicious_regions 未列为变化）；其余6样本raw文本差异但行为字段未变。 | 首次分歧均在早期 raw 文本字符（37–313），随后因解析/专家结果/轮次级联放大；归因于批量 BF16 GEMM/attention 核归约顺序差异（未改任何提示/专家/阈值/控制器/图像）；c4 的 51724 verdict 变化与专家首调变化提示批处理版本不能未经行为回归直接用于正式准确率评测。 |
| V-11 | 统计口径修正 | fast 运行中 `memory_reduced_batches` 旧实现会把同一组拆分后的剩余批次重复计入（fast_c4 显示6次但不等于6次显存缩批；c1/c2为0）；已修正为按当前剩余组大小判断，深判 c2/c4 使用修正实现；fast 原始数据未重跑，报告已注明。 | 读 fast_c4 稳定性以 failures/backend errors/峰值显存为准；如需精确缩批次数可在后续重跑或从 batch 事件重建。 |
| V-12 | 深判加速前后（c1/c2 与修复后 c4 结果分列） | deep 基线 1680.693s/139.12s/20.91 tok/s/峰值27.509GB/0 failures；c1：1678.921s（1.001x），raw+synthesis 12/12 完全一致、0 行为变化，GPU decode 20.836 tok/s（0.997x），峰值27.509GB，0 failures；c2：1341.235s（1.253x，去加载稳态1.255x），墙钟/图111.77s（会话均值215.39s含排队），32.21 图/h，GPU decode 23.594 tok/s（1.129x），batch 2:23/1:22，peak_call_vram_gb **33.024GB**（GPU mem max32621.9/32760MB，接近32GB卡容量）、GPU util 92.43%，total_generated_tokens 30338→26320（-13.2%），0 failures/0 protocol violations/synthesis12/12 completed（synthesis阶段合计268.29s）。行为字段变化 **7/12**：3aac Uncertain/Uncertain→Real/Not tampered 且少pim 7→5轮；SD15 局部 Tampered→Not tampered、少pim且bbox由[[219,486,301,713],[227,898,262,943]]→[]；51724 Uncertain/Uncertain→Fake/Tampered 且少pim、bbox由[]→[[141,327,547,620]]；columbia sub19 局部 Uncertain→Not tampered 且少pim；eb045 轮次5→6；eb026 orig 少pim 7→5轮；eb026 edited 局部 Uncertain→Tampered、少pim、bbox []→[[63,0,1000,823]]。 | deep c1 保持逐字一致；c2 墙钟加速1.25x、decode仅1.13x，且 7/12 行为/标签/定位变化、峰值显存贴近容量上限；批处理数值差异对深判行为影响明显，不能直接用于正式准确率评测。c4 首跑 OOM 及修复见 V-13。 |
| V-13 | deep_c4 首次运行 OOM 错误与修复 | **错误事实**：11:56:52 启动的 deep_c4 首跑在 12:05:57–12:05:59 出现 **10 例 OutOfMemoryError / 2 成功**（records=2 failures=10 wall=541.056s）；首例 SD15/Adobe 在 532s 尝试分配 472/516MiB 时失败（已分配约30.5GiB、空闲约0.46GiB，GPU总容量31.60GiB），随后 columbia/autosplice/eb 等会话在0.4–0.7s内快速连锁 OOM，峰值显存事件22.5–31.7GB。失败原始目录归档 `failed_runs/deep_c4_pre_fix/`（含 failures.json/backend_stats/traces/run_log.txt）。**根因**：①旧 `_batch_fits` 深判估算沿用 fast 的 KV×1.25 + (5+1×(B-1))GiB 激活余量，对长上下文 prefill/激活峰值偏乐观（c2 曾达33.0GB、c4 在 batch2 长上下文 OOM）；②批量异常处理把 OOM 异常对象/traceback 存入 pending error 并在异常块内直接重试单请求，traceback 帧持有失败 batch 的 GPU 张量，未先 gc/empty_cache，导致单请求重试与后续样本连锁 OOM。**修复**：`_batch_fits` 深判改 KV×1.35、激活余量 `8.5+1.5×(B-1)` GiB，并硬限制深判>20000输入不做多请求 batch；`_execute_batch_catch` 在 except 外返回纯错误字符串释放 traceback；失败后先 `gc.collect()+empty_cache()` 再逐成员单请求重试，本组其余请求强制单请求；错误对象仅保存 RuntimeError(message)。 | 修复后 deep_c4 重跑 12/12 成功、0 failures/0 backend errors（batch 2:11/1:48，最高 batch 峰值27.51GB，结果见 V-14）；该错误说明32GB对深判批处理余量非常敏感，后续如用批处理应保持更保守显存安全配置/目标卡复测。 |
| V-14 | deep_c4 修复后重跑结果 | 修复后重跑 12/12 成功、0 failures/0 backend errors/0 protocol violations，墙钟 **1422.314s（1.182x）**，墙钟/图118.53s，单图会话均值425.27s（含大量排队；queue_wait合计3464.33s）、P50 451.64s/P95 533.28s，30.37 图/h；GPU decode 22.877 tok/s（1.094x），GPU util 92.69%，峰值调用显存 **27.509GB**（安全），batch分布 2:11/1:48（mean1.19，memory_reduced_batches 34，0 single fallbacks），总生成 token 28,383（基线30,338），synthesis 12/12 completed、synthesis阶段合计779.65s（排队使 session阶段变长）。raw完全一致4/12、行为字段变化6/12：3aac Uncertain/Uncertain→Real/Not tampered 少pim 7→5轮；SD15 局部 Tampered→Not tampered 少pim、bbox→[]；51724 Uncertain/Uncertain→Fake/Tampered 少pim、bbox→[[141,327,547,620]]；44747 轮次4→6；columbia sub19 局部 Uncertain→Not tampered 少pim；026 orig 少pim 7→5轮。 | 显存安全修复有效，但32GB下深判多会话并发排队严重、行为变化仍6/12（且与c2的7/12不同，显示批量分组改变数值轨迹）；深判稳定配置推荐以 c1（输出逐字一致1.001x）或 c4保守口径（1.182x，峰值27.5GB，需行为回归）理解；c2激进1.253x峰值33.0GB不作推荐。 |
| V-15 | 真实在线专家口径（fast 实测；deep 估算） | `optimized/fast_c4_real_experts` 使用 `--real-experts` + 空 `--cache-dir`（PROBE/TruFor/PIM 全部实际在线执行）12/12、0 failures/0 protocol violations，墙钟 **307.509s**（相对基线缓存 424.553s 为 **1.381x**；相对缓存命中 fast_c4 253.12s 增加 **54.389s / +21.5%**），墙钟/图25.63s（会话均值90.33s含排队）、140.48 图/h，GPU decode 31.78 tok/s（1.436x），峰值调用显存28.811GB，GPU util80.33%，batch 4:1/3:8/1:9（mean2.0），实际在线专家计时合计 **55.048s**（PROBE 首次含加载14.48s、其余0.08–0.85s；TruFor 3 次 8.12/8.93/10.22s；PIM 2 次4.35/4.54s，全部 cached=False）；行为字段变化7/12、raw一致0/12（51724 verdict Fake→Uncertain；0824 专家2→3新增pim；44747轮次3→2；3aac/SD15/columbia sub19/eb045轮次或路径变化）。deep 真实在线未实际重跑（32GB 深判单流峰值已27.5GB，叠真实 PROBE/PIM GPU 模型余量不足且单轮深判约28分钟；报告以缓存命中基线+隔离fresh测量给估算：基线缓存深判+执行路径真实专家隔离计时-缓存查找≈1805.7s；fast 隔离fresh合计61.5s vs 在线实际55.0s 显示并发/预热有部分重叠，但 deep 未把它当实测）。 | 真实在线专家在 fast 12图上比缓存命中多约54s（约21.5%）；若正式在线无缓存，TruFor约8–10s/次是主要专家成本，可做常驻worker优化；deep 无缓存真实在线需更高显存余量/目标卡复测，当前32GB深判批量不应假设可叠加真实专家常驻显存。 |
| V-16 | 硬件配置、并发与 200/1000 图成本建议（实测 vs 估算） | **当前32GB建议**：fast 吞吐推荐 c4（缓存口径1.68x/峰值28.81GB；真实在线1.38x/307.5s/峰值28.81GB）；deep 稳定保守推荐 c4（1.18x/峰值27.51GB，但会话排队使单图均值425s）；deep 激进 c2（1.25x/峰值33.02GB）及首跑 OOM 说明 32GB 对深判批处理余量极窄，不建议作为稳定配置；若要求逐字复现原版或正式准确率对照，仅 c1（fast1.02x/deep1.00x，raw/synthesis 12/12完全一致）安全。**48/80GB估算**：权重约17.5GB、KV 0.147MB/token（14k–35k上下文2.5–5.2GB/序列）、激活约3–5GB；显存容量按每槽KV+激活估算，48GB约比32GB多1个中高上下文槽（长上下文约c=2–3/短上下文c=4–6），80GB约2–3×稳定并发（长上下文c=4–6/中短c=8–12），需目标卡复测；真实专家GPU模型（PROBE≈2.7GB/PIM≈1.1GB）还需额外余量。**200/1000图预计（估算、非新跑实测）**：按当前12图基线外推当前vGPU（表B）：200图 fast 115.2/68.7min（基线/稳定优化，下同）、deep 463.7/392.3、固定双242.8/205.4、固定三385.6/326.2、七组(A–G)1235.7/1021.1、纯MLLM快31.6/18.8、纯MLLM深37.1/31.4、七组+纯MLLM快1267.3/1039.9、七组+纯MLLM深1272.8/1052.4；1000图为上述5倍（fast575.8/343.4、deep2318.7/1961.7、固定双1214.0/1027.0、固定三1928.1/1631.2、七组6178.7/5105.4、七组+纯MLLM快6336.5/5199.5、深6364.0/5262.2）。按历史§14.142均值（表A）200图 fast102.3/61.0、deep368.0/311.3、固定双192.7/163.0、固定三306.0/258.9、七组998.3/823.6、七组+纯MLLM快1029.9/842.4、深1035.4/854.9min；1000图5倍。 | 估算假设：固定双/固定三未12图单跑按深判稳定加速1.18x外推；纯MLLM假设每图1次无工具调用按首个调查调用均值外推；加速受12图行为/token差异与批处理数值路径影响；多卡独立分片近线性(2卡≈2×/4卡≈4×)适合200/1000，单卡并发主要提升吞吐但增加排队延迟；升级优先级：显存带宽对decode单流最直接，显存容量解除长上下文/真实专家并发限制，算力影响prefill/vision。若目标200/1000图且要求≥2×，建议升级更高带宽/更强算力GPU（48/80GB）并先在独立环境验证vLLM连续批处理；仅保持原版精度/吞吐要求不高则当前32GB用作基准回退即可。 |
| V-17 | 交付、验证与遗留问题（本轮停止点） | **代码**：`mllm/perf_profile.py`、`mllm/inference_runtime.py`、`scripts/benchmark_experts_14156.py`、`scripts/run_perf_14156.py`、`scripts/analyze_accel_14156.py`、`scripts/analyze_accel_14156_report.py`、`tests/test_inference_runtime_14156.py`（5项CPU测试）；**数据/文档**：`sft_data/inference_acceleration_14156_20261220/{README.md,samples_12.json,expert_measurements/,baseline/{fast,deep}/,optimized/{fast_c1,fast_c2,fast_c4,fast_c4_real_experts,deep_c1,deep_c2,deep_c4}/,failed_runs/deep_c4_pre_fix/,analysis/{summary.json,runs_summary.csv,report.md,hardware_estimates.json,per_image_comparison.json/csv}}`；**验证**：`python -m pytest -q` **1938 passed, 6 skipped, 2 warnings in 98.06s**；新增脚本 py_compile 通过；基线/优化快判深判12图全部完成（deep_c4 首跑失败已归档并修复重跑成功）；**未做**：新200/1000图正式评测、60图回归、SFT、量化、合 main、main 鉴伪策略改动、vLLM安装/实测、deep 真实在线专家12图实测。 | 主要遗留/风险：①批量 c2/c4 行为/标签/定位变化显著（见 V-10/V-12/V-14/V-15），仅 c1 保持12/12逐字一致；正式准确率必须用 baseline/c1，采用批处理需先60图行为回归并复核危险样本；②32GB深判批处理显存余量极窄（c2峰值33GB、c4首跑OOM已修复），48/80GB目标卡需复测；③未达2–4x目标，剩余瓶颈为单流/批量decode权重/带宽、HF逐行attention/GEMM小核、prefill padding/EOS浪费、排队；下一步优先独立环境 vLLM/连续批处理/paged KV/prefix cache 与更高带宽GPU；等待用户评审本实验分支后再决定后续；本地提交 `10a9c00c` 并推送 `origin/codex/inference-acceleration`（ls-remote 验证一致），未合 main。 |

## W. §14.157 48GB GPU 批量推理优化与12图并发对照（2026-12-20，实验分支 `codex/inference-acceleration`，未合 main）

| 编号 | 项 | 实测 / 证据 | 说明 / 风险 |
|---|---|---|---|
| W-1 | 环境、边界与固定口径 | RTX 4090 48GB（nvidia-smi 49140 MiB，torch 48510.1 MiB，SM128，L2 75497472；CUDA12.4/PyTorch2.5.1+cu124/Transformers5.14.0/Python3.12.3/cuDNN90100；flash_attn/vllm 未安装；cgroup 77309411328）。12图 `samples_12.json` 与 §14.156 完全一致；Qwen3-VL-8B-Instruct `0c351dd0` BF16/greedy/non-thinking、fast1024/deep2048/synthesis1024、JPEG-q95、缓存口径相同；未改提示/策略/专家阈值/预算，未量化/SFT/60图/200图/合main。 | 只做48GB优化与12图对照；所有结论限于12图与当前环境。 |
| W-2 | GPU换卡本身基线（48GB vs 32GB 原版串行） | 48GB fast 294.0s（加载12.20s，23.27s/图，P50 15.63/P95 47.54，147.0图/h，输入364837/输出8700 tok，decode36.41 tok/s，TTFT0.737s，vision4.31s，processor3.99s，峰值23.34GB，util89.0%，重试5/截断1/失败0）；deep 916.3s（加载8.83s，75.30s/图，P50 74.22/P95 105.06，47.1图/h，输入1091515/输出24520 tok，decode31.43 tok/s，TTFT1.340s，vision15.43s，processor12.01s，synthesis93.0s，峰值27.58GB，util93.5%，重试1/失败0）。相对32GB串行（fast424.6s/deep1680.7s）：fast 1.444x（decode1.645x）、deep 1.834x（decode1.503x）。 | GPU数值路径漂移：raw输出0/12一致；fast总体标签变化2/12、专家顺序1、次数1、轮次3；deep总体标签1/12、局部6/12、bbox2/12、顺序7/12、次数7/12、轮次7/12；deep输出token 24520 vs 32GB 30338（-19%）。因此48GB优化/行为对照必须以48GB重跑串行为基线，32GB只作跨GPU参考；跨GPU加速含数值路径变化，非纯算力收益。 |
| W-3 | 动态批量调度与显存估算实现 | `mllm/inference_runtime.py` 新增 `memory_profile=auto/legacy32/dynamic48`（auto≥40GiB选dynamic48，否则legacy32保持§14.156稳定配置）；dynamic48取消deep `max_input>20000` 硬限制；`_estimate_batch_memory` 计入padding KV `B*(max_len+max_new_tokens)*kv_bytes`、prefill激活 `B*max_len*0.14MB`、vision估计、decode激活、固定开销；对照 free+reserved-allocated 扣 `max(2GiB,4%总显存)+expert_reserve` 与1.05安全系数；`_select_batch_ex` 同max_new_tokens按长度排序按 `length_similarity_ratio=2.0` 聚簇优先最大可容纳簇；保留缩批/拆分/OOM无traceback回退；每批记录 `perf_selection_14157/1`、`perf_batch_14156/1`（input_tokens/padding/估算/实测/误差/reason/deferred）；legacy32行为不变。 | 估算模型为保守启发式（均值高估约1.79~3.21GB），未OOM；实测增量仅覆盖generate期allocated峰值，非整会话峰值。 |
| W-4 | 合批/显存/拒绝原因实测 | 估算误差均值：fast c2 -1.794GB、c4 -2.513GB、c6 -2.711GB、c8 -2.971GB、c6_real -2.849GB；deep c2 -2.446GB、c4 -2.655GB、c6 -3.211GB、c4_real -2.853GB（负=高估，最大绝对误差5.37GB）。fast c6 avg batch 3.00（1:5/3:2/4:1/5:3/6:1，pad比例0.113，延迟原因length_spread 2，缩批2，峰值36.77GB）；deep c4 avg batch 1.94（1:15/2:10/3:9/4:2，pad0.088，延迟length_spread 9，缩批9，峰值39.22GB）；deep c6 avg2.44，延迟memory_limit6+length_spread4、尝试memory_limit7、缩批8、峰值41.32GB；deep c4_real 延迟memory_limit7+length_spread6、尝试memory_limit10。 | 长上下文在显存允许时可合批，不再一律退单；实际主要限制是长度差和40GiB级显存余量（deep高并发/真实在线）。 |
| W-5 | fast 12图并发结果（缓存命中口径，相对48GB串行基线） | c2 195.6s/1.502x（decode43.31=1.19x，token/基线0.752，峰值24.23GB）；c4 176.6s/1.664x（decode50.53=1.39x，token0.746，峰值29.96GB）；**c6 167.7s/1.753x（decode57.70=1.585x，token0.783，峰值36.77GB，257.6图/h，util90.8%，36调用/17专家/34轮次/重试2/截断0/OOM0/失败0）**；c8 167.9s/1.750x（decode59.36=1.63x，token0.800，峰值39.88GB）与c6持平。 | fast c6为推荐批量配置；c8无额外收益且多占3.1GB；token/基线0.746~0.800说明部分墙钟收益来自少生成token/少轮次，decode加速才是纯吞吐参考（仍受batch padding/EOS前decode影响）。 |
| W-6 | deep 12图并发结果与c8停止 | c2 984.5s/0.931x（decode35.90=1.14x但token+22%，峰值32.63GB）；**c4 828.3s/1.106x（decode35.24=1.121x，token24417≈基线24520，峰值39.22GB，52.2图/h，util95.3%，70调用/25专家/57轮次/重试1/截断0/OOM0/失败0）**；c6 1136.8s/0.806x（decode35.11=1.12x但token+40%、峰值41.32GB、memory_limit缩批/拒绝）。deep c8 因c6已慢于c4且峰值41.32GB/显存余量不足按停止条件主动停止，部分日志归档 `stopped_runs/deep_c8_stopped/`。 | deep c4为深判最佳但增益仅1.11x；c2/c6因token膨胀/排队反而慢于串行；c6后未继续c8。 |
| W-7 | 真实专家在线对照（空cache+`--real-experts`） | fast c6 217.6s（相对48基线1.351x，图/h198.5，峰值37.29GB，GPU mem max37627MB，util85.8%，33调用/14专家/31轮次/重试2/截断1/0失败；专家执行53.61s、等锁112.68s、总wall166.28s，PROBE11次24.57s/等锁103.37s/TruFor2次20.16s/等锁9.30s/PIM1次8.88s）；较缓存fast c6多49.89s。deep c4 1048.8s（相对48基线0.874x，慢于串行，41.2图/h，峰值38.77GB，mem max39771MB，util92.8%，73调用/25专家/60轮次/重试1/截断1/0失败；专家执行128.44s、等锁123.98s、总wall252.42s，PROBE10次24.50s/等锁58.86s/TruFor12次100.53s/等锁65.12s/PIM3次3.41s）；较缓存deep c4多220.47s。 | 专家模型共享常驻可复用，但单工具共享锁串行化+4GB expert_reserve 使在线高并发吞吐明显下降；在线峰值接近40GB，余量紧。真实在线行为/标签变化含fast总体1/12、deep总体1/12等（见report §5）。 |
| W-8 | 48GB fresh 独立专家测量（串行，非在线并发） | PROBE 12次合计26.91s，首调含加载24.76s，其余11次均值0.195s，峰值显存2.68GB；TruFor 12次合计69.45s，均值5.79s（首调5.35s），其余均值5.827s，峰值0.009GB；PIM 12次合计5.03s，首调含加载2.86s（加载2.12s），其余均值0.198s，峰值1.13GB；缓存查询均值PIM 0.0114s、TruFor 0.0336s。模型加载PROBE 26.91s、PIM 2.12s。 | 三专家去首调合计约6.22s/图，用于200/1000图估算；独立串行值不等同于在线并发时延（线上TruFor执行均值约8.4s）。 |
| W-9 | 行为变化与准确率/定位（相对48GB串行基线） | fast c6：行为字段变化3/12（总体标签0、局部N/A、bbox N/A、顺序1、次数1、轮次3、首工具0），raw一致1/12；仅3aac轮次、51724顺序/次数/轮次、eb016编辑轮次；总体正确10/12（与基线同、弃权2/12），局部N/A，无改判。deep c4：行为字段变化7/12（总体标签1、局部标签3、bbox2、顺序3、次数2、轮次7、首工具1），raw一致0/12；总体正确11→10/12、局部9→7/12、TP4/4、FP0→1/8、总体弃权1/12不变、局部弃权3→4/12、bbox IoU0.618→0.476、mask0.494→0.366、bbox命中1.00→0.75；改判：0824总体Real→Fake(correct_to_error)，局部SD15 Not tampered→Uncertain(correct_to_abstain)、0824 Uncertain→Tampered(abstain_to_error)、Adobe Not tampered→Uncertain(correct_to_abstain)。 | 行为差异按总体标签/局部标签/bbox/专家顺序/次数/轮次/首工具分开统计，不混称标签变化；其他运行/逐样本首次raw分歧见 `analysis/report.md` §5.2 与 `per_image_comparison.*`。fast c6总体正确率保持但行为/轮次有变；deep c4准确率/局部定位下降，不能用于正式准确率。 |
| W-10 | 并发结果可重复性 | fast c6 重跑167.34s（原167.73s，-0.2%）：batch分组变化0/12、行为变化0/12、raw12/12完全一致、配对输入hash36/36一致。deep c4 重跑896.07s（原828.34s，+8.2%）：batch分组变化7/12、配对输入hash49/64、行为变化4/12（总体0、局部2、bbox2、顺序1、次数1、轮次4；raw一致5/12）；改判eb026原始 Uncertain→Tampered(abstain_to_error)、eb026编辑 Tampered→Uncertain(correct_to_abstain)，另2样本仅轮次/文本差异。 | fast c6批量行为稳定；deep c4受合批顺序/时序影响结果不稳定，正式采用前必须行为回归并考虑固定批序/确定性调度。 |
| W-11 | 输入语义/视觉一致性、缓存边界与预处理缓存 | 所有优化run相对单样本基线首调 prompt_sha/input_tokens/image_tokens 12/12一致、pixel hash存在且唯一12/12、跨样本pixel碰撞0、路径不符0、同prompt非首调token不一致0；跨优化run pixel_values_sha16/image_grid_thw一致12/12，input_ids/mm_token_type_ids因batch padding长度不同而哈希不同（预期）。预处理缓存验证 `all_equal=true`（input_ids/pixel_values/image_grid_thw/mm_token_type_ids/attention_mask bit-exact）。 | 缓存仅复用模型权重/processor前端单图预处理/专家权重，不复用其他会话裁决/生成文本/调查动作/对话状态；`--preprocess-cache`按path+mtime_ns+size指纹，不改变像素/文本语义。 |
| W-12 | 运行错误与探索停止 | 有效运行（基线、fast c2/c4/c6/c8、deep c2/c4/c6、fast_c6_real、deep_c4_real、repro runs）均12/12、0 OOM/0失败；无不可由现有回退处理的运行错误。deep c8探索被主动TaskStop停止（无完整records，部分perf_calls/run_log归档）。 | 仅探索停止非错误；停止原因见W-6。 |
| W-13 | 200/1000图成本估算与推荐配置 | 估算（基线/优化，分钟）：200图七组689.4/599.4、固定双131.4/118.8、固定三208.7/188.7、快判77.6/44.2、深判251.0/226.9、纯MLLM快19.0/10.8、纯MLLM深24.5/22.2；1000图七组3447.0/2997.1、纯MLLM快95.0/54.2、纯MLLM深122.6/110.9。基线取48GB实测23.27/75.30s每图，优化倍率fast1.75x/deep1.11x；固定双/三按§14.142历史×0.682缩放；三专家取48GB fresh6.22s/图；纯MLLM未实测按首调调查调用均值/整体加速估算。推荐：快判批量`optimized_fast_c6`、深判批量`optimized_deep_c4`（auto/dynamic48、length_similarity_ratio2.0、window500ms、memory-safe、image-cache、preprocess-cache、release none）；真实在线fast c6/deep c4+`--real-experts --expert-reserve-gb 4.0`+空cache；单图交互式原版`--runtime baseline --release-mode per_sample`（行为参考；批处理单流未单跑）。 | 200/1000图为估算非实测；未跑60/200/1000正式评测。 |
| W-14 | 2–4x目标、vLLM与60图建议 | 相对48GB同GPU串行基线优化增益fast1.75x/deep1.11x，未达2–4x；相对32GB串行总墙钟fast2.53x/deep2.03x（含GPU换卡与token/行为变化）。相对32GB优化配置fast1.51x（253.1→167.7s）、deep1.62x（1341.2→828.3s）。 | 剩余瓶颈：decode权重/带宽、HF逐行attention/小GEMM核、padding与排队、EOS前已完成序列继续decode、深判显存余量/安全缩批、批量行为漂移。值得继续评估vLLM/连续批处理/paged KV/prefix caching（需独立兼容环境并验证Qwen3-VL；本轮未安装）。采用批量配置于正式准确率前必须先做完整60图行为回归；本轮结果只能作性能/行为对照，不应直接替换正式main串行/准确率评测。 |
| W-15 | 交付、测试与提交状态 | 代码：`mllm/inference_runtime.py`、`mllm/perf_profile.py`、`scripts/run_perf_14156.py`、`scripts/verify_preprocess_cache_14157.py`、`scripts/analyze_accel_14157.py`、`scripts/analyze_accel_14157_report.py`、`tests/test_inference_runtime_14156.py`；数据/报告：`sft_data/inference_acceleration_14157_20261220/{README.md,samples_12.json,baseline48/,optimized/,repro/,stopped_runs/,expert_measurements/,analysis/{summary.json,runs_summary.csv,batch_details.json,per_image_comparison.json/csv,report.md,hardware_estimates.json,preprocess_cache_verification.json}}`；文档 `plan.md` §14.157、`KNOWN_ISSUES.md` §W、`claude_operation_log.md`。专项测试 `tests/test_inference_runtime_14156.py` 8 passed；全量 `pytest -q` **1941 passed, 6 skipped, 2 warnings in 66.79s**（退出码0）。 | 全量pytest与提交/推送状态见操作日志§14.157；已清理不提交的 `online_real_cache/`、`expert_measurements/fresh_cache/`。 |
| W-16 | 遗留/待复核 | 等待用户复核本轮48GB优化与12图结果；未做60图行为回归、200/1000图正式评测、vLLM安装/测试、SFT、量化、合main；deep批量不稳定与fast/deep批量行为变化是正式采用前必须解决的问题。 | 本轮停止点：完成48GB优化与12图对照/对照报告后停止等待复核。 |

## X. §14.158 48GB RTX 4090 快判原始串行与并发6完整60图对照（2026-12-20，实验分支 `codex/inference-acceleration`，未合 main）

| 编号 | 项 | 实测 / 证据 | 说明 / 风险 |
|---|---|---|---|
| X-1 | 范围、样本与配置 | RTX 4090 48GB；Qwen3-VL-8B-Instruct `0c351dd0` BF16/greedy/non-thinking/max_new_tokens1024；PROBE/TruFor/PIM；fast FIRST LOOK=false/fast_first_look=false/fast_real_guard=false/LAST_CHECK=false/candidate_exclusion=false；系统提示实测27754 chars/sha16 `7d4bfa117fab7a84` 与正式main一致。复制§14.133固定60图清单（samples_60 sha256 `654ceec0924cfcc5…`、batch1 `6fb7bf683057b8a3…`、batch2 `7cc34b30d917a027…`，batch1/2各30张顺序一致；与deep_base60同集合不同顺序）；五数据集各12，Fake36/Real24；四类真实未编辑24/整图生成18/真实底图篡改12/生成底图篡改6。 | 保持鉴伪策略/提示词/专家阈值/控制器/加速实现不变；未改深判、未启动新200图、vLLM、SFT或合main。 |
| X-2 | 共享专家缓存补齐与证据一致性 | 运行前校验 TruFor/PIM baseline60 cache 60/60命中（缺失0）；60图真实PROBE测量补齐 `expert_cache/probe_cache.json`（60条，sha256 `b539b2a223e695a6…`，首调含加载34.20s、去首调均值0.157s、峰值2.92GB；与§14.157 12图重叠分数最大差0.0）；A/B共用相同`--cache-dir`与`--probe-cache`。首调prompt文本/sha 60/60一致；59个有共同工具的样本同工具证据分数/support全部一致（84证据token），1样本`columbia__canonxt_kodakdcs330_sub_11__edited` A仅TruFor/B仅PIM（无共同工具，标签均正确Fake）。 | PROBE/TruFor cached标志100% true；PIM cached标志false是PIM实现仅在未命中时写timing导致（A全部12次max0.0110s、B全部9次max0.0525s，均为毫秒级缓存读取，无真实重算）。未发现会话/图像/证据缓存串用。 |
| X-3 | 顺序执行与四批结果 | 严格 A1→A2→B1→B2（各30张，独立进程）；四批均30/30、0 failures/0 OOM/0预算耗尽/0协议违规：A1 17:04:17–17:13:01 wall519.505s（24/30，弃权2，decode35.99，峰值22.12GB）；A2 17:13:01–17:24:46 wall699.226s（27/30，弃权1，decode35.82，峰值24.07GB）；B1 17:24:46–17:31:13 wall381.673s（27/30，弃权0，decode58.93，峰值36.19GB，23 batches，queue wait530.88s，缩批3）；B2 17:31:13–17:39:01 wall462.158s（26/30，弃权2，decode55.35，峰值35.84GB，26 batches，queue wait636.18s，缩批4）。 | 每批结束自动输出阶段统计 `analysis/phase_{A1,A2,B1,B2}_stats.{json,md}`；正常自动继续，无需人工介入。 |
| X-4 | 总体效果指标（弃权入分母并单列） | A：正确51/60（Accuracy0.8500、BA0.8264、Precision0.8947、Recall0.9444、F1 0.9189；真图FP4/24、假图漏检Fake→Real 2/36、假图弃权0、总体弃权3、错误6）；B：正确53/60（0.8833、BA0.8750、Precision0.9167、Recall0.9167、F1 0.9167；真图FP3/24、假图漏检2/36、假图弃权1、总体弃权2、错误5）。P/R分母口径：Recall=TP/36全部Fake，TNR=Real预测Real/24全部Real（弃权/失败留分母），BA=(TPR+TNR)/2，Precision=TP/(TP+FP)。 | 正确+2、BA+0.0486、FP-1、弃权-1、错误-1；F1基本持平（.9189→.9167），Precision升、Recall降。总体略微改善，但非逐图相同。 |
| X-5 | 五数据集与四类表现 | 五数据集正确率 A→B：GenImage 10/12→12/12、MNW 10/12→11/12、AutoSplice 8/12→9/12、Columbia 11/12→10/12、EditBench 12/12→11/12。四类 A→B：真实未编辑17/24→20/24（FP4→3，弃权3→1）；整图生成18/18→17/18（B新增1例Uncertain，无假图漏检Real）；真实底图篡改10/12→10/12（漏检2不变）；生成底图篡改6/6→6/6。 | GenImage/MNW/AutoSplice提升，Columbia/EditBench各-1；净+2。 |
| X-6 | 专家调用/轮次/失败指标 | 工具调用 A：PROBE55/TruFor26/PIM12（总93，均值1.55/图），B：PROBE55/TruFor25/PIM9（总89，1.483/图）；首调(P/T/M) A55/2/3、B55/1/4；单专家结案均36/60=60.0%。模型轮次 A180（均值3.00/P50 2/P95 5）、B179（2.983/3/5）；模型调用尝试194 vs193；格式重试14 vs14（样本13 vs14）；截断1 vs1；预算耗尽0 vs0；推理失败0 vs0；协议违规0；halting_reason全model_concluded。调用序列 A probe31/probe→trufor15/probe→trufor→pim9/pim3/trufor2；B probe31/probe→trufor19/probe→trufor→pim5/pim4/trufor1。 | 调用路径总体接近但有单样本差异：专家顺序变化12/60、次数11/60、模型轮次19/60、首工具1/60。 |
| X-7 | 总体改判与第一次分歧归因 | 总体改判6/60：改对1（`genimage__Real__eb70b946…` Fake→Real: `error_to_correct`）、改错0、转为弃权2（`columbia__canonxt_kodakdcs330_sub_11__authentic` Real→Uncertain、`eb_gen_016_letter_style_real__original` Fake→Uncertain：`correct_to_abstain`）、解除弃权3（`mnw__Real__DIV2K_valid_HR__0879…`、`autosplice__51724__authentic`、`genimage__Real__3aac7d1b…` 均Uncertain→Real：`abstain_to_correct`）；无Uncertain→错误。首次raw分歧偏移：eb70 call#1 turn2 char171（同prompt）、0879 call#0 char66、51724 call#1 char56（同prompt）、3aac call#0 char66、columbia-sub11 call#0 char263、eb016-original call#0 char58。 | 详见 `analysis/causal_review.md`、`changed_cases.json`、`changed_cases/<sid>.md`：所有改判样本输入prompt/图像与共同工具证据一致；差异源于批量数值路径导致的早期文本/动作差异（如0879/columbia-sub11提前弃权或提前结案、3aac截断重试、51724先调TruFor vs 直接Real）及对同一证据的结案解释（eb70 TruFor热区、eb016水印/PIM重叠）。不能把路径/轮次变化混称为标签变化。 |
| X-8 | 性能对照（A串行 vs B并发6） | A wall1218.731s（加载16.995s/稳态1201.736s）、177.23图/h、摊销20.312s/图、单会话均值/P50/P95 19.811/14.246/35.450s、输入1726511/output36305 tokens、decode35.893 tok/s、prefill约12821.3 tok/s、TTFT均值0.6941s、GPU util91.24%、峰值调用显存24.075GB（GPU mem max24375.1MB）；B wall843.831s（加载17.112s/稳态826.719s）、255.97图/h、摊销14.064s/图、会话78.960/62.953/164.003s、输入1713944/output35679 tokens、decode56.930 tok/s、prefill约9677.0 tok/s、TTFT均值3.9281s、util93.83%、峰值36.186GB（GPU mem max36779.1MB）。 | B/A：wall加速1.444x（去加载1.454x）、吞吐1.444x、decode1.586x、输出token比0.983、输入token比0.993、单会话均值延迟3.986x（P50 4.419x/P95 4.626x）。吞吐提升主要来自批内并行decode，单会话延迟明显变长。 |
| X-9 | B批量分布、排队与显存缩批 | 49 batch事件，batch size分布 `{1:6,2:6,3:3,4:13,5:12,6:9}`，平均3.939请求/batch；padding比例均值0.1245/padding tokens均值5975.5最大19307；queue_wait合计1167.057s、均值6.0469s、P50 0.3817s/P95 21.7387s/最大38.075s；selection_reasons `{batch_fit:43,single_pending:6}`；memory_limit延迟0、候选尝试memory_limit0、single_fallbacks0、backend_errors0、OOM0；7次subset<pending缩批均来自length_spread相似长度聚簇（length_spread延迟10次），非显存不足；估算49批均值14.372GB vs 实测增量11.237GB（均值高估3.134GB，最大绝对误差4.385GB）；preprocess cache hits/misses44/149。 | `memory_reduced_batches`字段实际包含length_spread子集缩批，报告中已明确区分；48GB显存余量充足（峰值36.19GB），未发生显存限制缩批。 |
| X-10 | 加速来源分解 | wall加速1.444x = decode吞吐比1.586 × 输出token比倒数(1/0.983=1.017) × decode时间占比B/A 0.895；decode窗口占比 A=1011.47/1218.73=0.830、B=626.71/843.83=0.743（非decode总开销A207.3s vs B217.1s）。调用路径变化很小：专家调用93→89、轮次180→179、尝试194→193、重试14→14、截断1→1。 | 输出token减少仅贡献约1.7%，非主因；主因是批内并行decode吞吐+1.586x；decode占比略降（TTFT/排队/processor等非decode开销未缩短）抵消了部分理论加速。 |
| X-11 | 准确率保留、稳定性与后续配置建议 | 总体指标未下降且略升：正确51→53、BA .8264→.875、真图FP4→3、假图漏检2→2、无correct→error；4个改善（1改对+3解除弃权）vs 2个转为弃权。但逐图非完全一致：总体改判6/60、任意行为字段变化22/60（专家顺序12、次数11、轮次19、首工具1），既有批量数值路径漂移也有提前弃权/截断差异。 | 建议：后续新200/1000图快判若以吞吐为目标可采用B固定并发6配置（同一配置整组复用、保留逐图对照，不能混用A/B结果）；若要求与正式main串行逐图严格一致则用A原始串行；深判继续原始串行。B单会话延迟约4x、峰值36.2GB，若交互式/延迟敏感场景用A或单流。 |
| X-12 | 200/1000图时间估算（估算非实测） | 按本轮实测摊销线性外推：200图 A 67.7min/B 46.9min（去加载66.8/45.9min，加速1.44x）；1000图 A 338.5min/B 234.4min（去加载333.8/229.6min）。 | 未实际运行200/1000图；实际受输入长度、合批、排队与专家耗时影响。 |
| X-13 | 交付、测试与提交状态 | 代码：`scripts/prepare_experts_14158.py`、`scripts/run_14158_batches.py`、`scripts/analyze_accel_14158.py`、`scripts/analyze_accel_14158_report.py`、`tests/test_analyze_accel_14158.py`；实验目录 `sft_data/inference_acceleration_14158_20261220/{run_config.json,samples_60.json,samples_batch1/2.json,expert_cache/,A_serial/batch1,2/,B_c6/batch1,2/,logs/,analysis/{summary.json,report.md,per_image.csv/json,changed_cases.json,changed_cases/,causal_review.md,changed_behavior_samples.json,phase_*_stats.*},README.md}`；文档 `plan.md` §14.158、`KNOWN_ISSUES.md` §X、`claude_operation_log.md`。专项测试6 passed；全量 `pytest -q` **1947 passed, 6 skipped, 2 warnings in 67.52s**（退出码0）；提交/推送状态见操作日志§14.158。 | 数据约54MB；实验目录独立，未修改既有§14.156/14.157结果。 |
| X-14 | 遗留/待复核 | 等待用户确认是否合并 main；本轮停止点完成60图快判对照；未做深判并发、新200图、1000图、vLLM适配、SFT。遗留问题：①B逐图行为6/60改判、22/60路径/轮次变化，不能声称逐图等价；②B在2样本（Columbia sub11 authentic、EditBench eb016 original）由对转弃权；③B单会话延迟约4x；④PIM缓存命中不写cached标志（观测口径需注意）；⑤60图样本量下准确率差异（+2）不足以替代正式200图/行为回归。 | 若后续采用B做200/1000正式评测，建议先以本报告和200图行为回归确认；若评审要求严格可复现，保留A串行。 |

## Y. §14.159 推理加速合入 main 后的正式配置与遗留问题（2026-12-20，main）

> 保留上述 A–X 全部历史问题清单与实验结论。本节更新合入 main 后的正式运行配置与仍待处理问题；策略/提示词/专家池/阈值/控制器/功能开关/独立 synthesis 未改。

| 编号 | 项 | 当前状态 / 证据 | 风险与处理 |
|---|---|---|---|
| Y-1 | 批处理数值差异可能导致生成内容、专家调用和最终标签变化，串行与并发不完全等价 | §14.157 12图：fast c4/c6 相对48GB串行总体标签0变化但有轮次/专家路径变化；§14.158 60图：原始串行51/60 vs 并发6 53/60（+2），真图FP4→3、总体弃权3→2，但最终标签变化6/60（改对1、改错0、转为弃权2、解除弃权3）、调用路径或轮次变化22/60（专家顺序12、次数11、轮次19、首工具1）；59个有共同工具的样本同工具证据59/59一致，说明差异来自批量生成数值路径与结案解释而非专家证据变化。 | 正式默认保留原始串行；快判并发6（`fast_batch_c6`）仅作批量评测配置，同一评测需整组统一使用、不可与串行逐图混用；任何正式准确率结论保留串行基线并逐图对照；需行为回归/更确定性批处理时优先串行。 |
| Y-2 | 并发提升整体吞吐量，但单会话延迟增加 | §14.158 60图：总墙钟1218.7→843.8s（1.444×），吞吐177.2→256.0图/h，平均单图摊销20.31→14.06s，decode吞吐35.89→56.93 tok/s（1.586×）；单会话延迟均值19.81→78.96s（3.986×），P50 14.25→62.95s（4.419×），P95 35.45→164.00s（4.626×）；queue_wait合计1167.1s/P95 21.7s；峰值显存24.08→36.19GB。 | 并发收益来自批内并行decode而非单会话变快；单图交互/延迟敏感用默认串行`runtime baseline/release-mode per_sample`；批量评测使用`fast_batch_c6`时接受更高单会话延迟和显存占用，并监控queue wait（当前0显存缩批/OOM）。 |
| Y-3 | 深判并发收益有限且存在局部检出、定位和误报退化，后续单独优化 | §14.156 32GB deep c4 修复后1.182×但峰值27.5GB/排队严重且首跑OOM；§14.157 48GB deep c4 1.106×（828.3 vs 916.3s），但局部正确9→7/12、局部FP0→1/8、bbox IoU .618→.476、mask .494→.366、命中1.00→0.75，且重跑+8.2%、合批分组变化7/12、行为变化4/12；deep c2/c6反而慢于串行/峰值41.3GB。 | 本轮正式深判继续原始串行`runtime baseline/release-mode per_sample`；保留shared_batch并发能力但暂不作正式评测配置；后续单独优化（稳定性/显存/行为回归）前不启用深判并发正式配置，不改当前深判策略。 |
| Y-4 | PIM 缓存命中标志记录不完整 | `experts/pim.py::_get_map`缓存命中直接返回`np.load`，不写`self._timings`；`TimedExpert`/`SessionExpertProxy`读取最后一次timing导致PIM缓存命中被记录为`cached=false`。§14.158 A全部12次、B全部9次PIM调用耗时均<0.053s（A max0.011s/B max0.0525s），证据分数与support跨A/B一致，PROBE/TruFor标志true，确认实际全部缓存命中无真实重算。 | 当前只影响`expert_timings`统计口径，不影响证据/裁决；分析报告已显式说明。后续可在不改专家算法前提下补显式cache-hit标记或timing日志（本轮按“保持加速实现不变”未修）。 |
| Y-5 | 后续研究 Prefix Cache、连续批处理及 vLLM 等深判加速方案 | §14.157 12图相对48GB串行：fast c6 1.753×、deep c4 1.106×；§14.158 60图fast c6 1.444×，单会话延迟/排队和非decode开销上升；重复前缀占比fast实测算例约0.638/deep约0.913，单会话最长prompt KV约2.97/5.18GB；decode吞吐/显存/排队为主要瓶颈；vLLM与当前torch2.5.1+cu124/Transformers5.14环境不兼容且未安装。 | 后续在独立环境评估Prefix Cache、连续批处理、paged KV、vLLM或其他后端，重点针对深判长上下文/多轮/高并发；需先验证Qwen3-VL多模态/图像顺序/终止/显存调度兼容性与行为回归，不改当前正式串行深判基线。 |

## Z. §14.160 深判推理加速（Prefix Cache / vLLM / 连续批处理）12图对照问题清单（2026-12-20，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 保留上述 A–Y 全部历史问题清单与实验结论。本节仅记录 §14.160 12图实验发现；正式策略/提示/模型权重/专家阈值/控制器/独立 synthesis 均未改，main 未动。

| 编号 | 项 | 当前状态 / 证据 | 风险与处理 |
|---|---|---|---|
| Z-1 | 旧“91.33%重复前缀”高估实际可安全复用KV；精确调查前缀命中69.51% | 精确重建A组60次调查调用（975,135 tokens，processor校验0错）：同会话安全前缀复用677,835 tokens（69.51%，非首调80.03%），跨会话安全系统提示9,535 tokens；调查附图139次唯一图62张（77次冗余，55.4%），视觉编码15.43s/1.68%、processor12.01s/1.31%。旧91.33%来自synthesis继承调查prev计数（repeat_est289,244>input116,380）。瓶颈：decode780.23s/85.15%、prefill/TTFT96.50s/10.53%、独立synthesis92.99s/10.15%，单流prefill清零理论上限1.118×。 | 后续估算改用精确token前缀/图像块口径；不要用文本重复比例替代实际KV命中率或理论加速上限；主优化方向为多会话decode并行/连续批；Prefix Cache作为prefill/TTFT削减项而非唯一加速方案。详见 `analysis/prefix_analysis_14160.json` 与 `report.md`§1/§8.2。 |
| Z-2 | Transformers前缀缓存数值漂移导致行为变化且单流净收益为负 | C组12/12成功0失败，墙钟1007.254s（A 0.91×，慢9.9%），72次调用复用740,345/1,155,508 tokens（64.07%，非首调72.06%），KV估算峰值6.522GB、新视觉块126；总体10/12（A11）、局部9/12、bbox .6184、局部FP2/8（A0），Adobe Fake→Uncertain、autosplice51724 Uncertain→Fake；首调输入/证据12/12一致，但1次截断/1次重试导致输出28,862 vs A24,520。即使token/图像/M-RoPE完全一致，BF16 SDPA下全量重算前缀K/V与缓存前缀路径数值不同，greedy token会分叉。 | 保留为实验实现（`mllm/prefix_cache.py` + `run_perf_14156.py --prefix-cache`），不设为正式深判默认；若未来启用需以模型级logits/生成一致性校验或接受逐图行为回归；本轮C证明单流prefix cache不足以获得2–4×。详见 `report.md`§8.3。 |
| Z-3 | vLLM连续批处理提供显著吞吐收益，但并发greedy轨迹非确定、逐图行为与定位指标变化 | D组同后端（vLLM 0.13.0/BF16/greedy/max_model_len65536）12/12均0失败：服务/总墙钟加速c2 1.98×/1.81×、c4off 1.95×/1.78×、**c4on 3.55×/3.03×**、c4real 2.84×/2.51×、c6on 3.21×/2.80×（A=916.274s）。prefix cache c4on命中72.73%（首调跨会话复用104,720），c4on vs off prefill总57.6→181.5s、TTFT1.33→2.77s、墙钟257.8→469.6s（1.82×），KV峰值56.7% vs80.6%，无抢占。效果：A总体11/局部9/bbox .6184；D c2 11/7/.4759；c4off11/9/.2745；c4on11/8/.4759；c4real11/9/.6184；c6on11/10/.6184。5个匹配D配置间11/12样本有行为字段变化（局部7、顺序5、轮次9、调用数5、bbox文本7/仅坐标5、截断5、总体1）；vLLM evidence_check失败6个样本-组，均为结案文字候选归属/阈值/未执行PIM假设瑕疵，非证据值/输入问题（首调哈希12/12一致、server prompt_tokens逐调用100%一致、同工具证据0不一致）；synthesis_check/frozen/evidence_chain全部12/12。 | 主候选D c4on进入60图逐图行为回归（c6on局部最优但Adobe长尾263.6s；真实专家c4质量/显存对照）；因greedy并发非确定，不能声称vLLM与Transformers逐图等价或单次12图可定论；60图前不设正式默认、不合main；后续需复核evidence_check文字与重复运行方差。详见 `report.md`§7/§8.4及 `analysis/per_image.csv`。 |
| Z-4 | max_model_len=40960会误拒并发数值漂移后的合法长prompt | D c4/c6初次尝试因并发轨迹变长出现HTTP400：`decoder prompt (length 42137) > maximum model length 40960`；模型原生text_config.max_position_embeddings=262144。统一提高到65536后（不改输入/提示/生成参数，只提高上下文上限；KV池仍17.95GiB/130,720 tokens）全部最终D组12/12完成；旧失败/40960尝试保留于`attempts/`，分析脚本只读取最终顶层组。 | 报告必须注明max_model_len=65536及旧尝试；若正式接入vLLM，需选定与Transformers一致的上下文上限（或明确拒绝阈值）并记录prompt长度分布，不能把后端限长失败计为模型推理失败；超长轨迹亦是数值漂移/截断的放大信号。 |
| Z-5 | 48GB下真实在线专家与vLLM共存显存余量极小，需更低util或更强隔离 | 真实专家c4运行（空cache+空probe_cache，23次专家调用全部cached=False：probe10/trufor12/pim1，专家耗时130.59s/锁等待106.37s）服务322.439s、总364.564s（服务2.84×/总2.51×）；gpu_memory_utilization=0.70时KV14.16GiB/103,120 tokens、KV峰72–73.6%、并发峰4/等待峰1（queue均值0.108s）、NVIDIA显存峰值48,748MB（总49,140MiB，余约392MB）、均值35,951MB；若保持0.78（vLLM自身峰值39.3GB）将无余量给约14GB专家后加载。 | 正式若要vLLM+真实专家共存，需降低gpu_memory_utilization（≤0.62–0.68再实测）、限制并发/专家串行化或独立显存预算；当前仅在12图验证可运行边界，不能推导长期稳定；GPU峰值/失败必须纳入60图回归监控。 |
| Z-6 | 环境隔离与依赖/磁盘约束；vLLM视觉编码逐请求计时不可观测 | vLLM 0.13.0装在 `/root/autodl-tmp/vllm_env_14160`（约11GB：torch2.9.0+cu128/transformers4.57.6），正式系统环境未改；安装曾因数据盘空间紧张改用root TMPDIR续装；vLLM服务端/OpenAI usage不提供逐请求视觉编码耗时/次数，仅提供mm_cache_queries/hits（约70–77%命中）、客户端processor时间与baseline/C vision时间；vLLM块缓存/引擎周期指标需从`/metrics`和`vllm_server.log`解析（已写入run_meta/analysis）。 | 保持正式环境不动；后续扩展60/200/1000图先检查磁盘/venv体积；报告vLLM视觉开销时明确标为不可直接观测并用mm cache/客户端processor补充；若需精确视觉profiling需在vLLM侧另做实验，不能修改线上/正式环境。 |
| Z-7 | 12图样本量小、单次运行、200/1000图仅为线性估算；尚不应正式切换 | 12图D组多数单次运行（40960失败/重跑留在attempts），vLLM并发非确定使单次标签/局部/bbox/截断有方差；200/1000线性估算（D c4on摊销25.16s/图→1.40h/6.99h；真实c4 30.38s→1.69h/8.44h；A76.36s→4.24h/21.21h）未实测，受长尾（c6 Adobe263.6s）、在线专家耗时/KV/队列影响。 | 先做原60图完整行为回归（主候选D c4on，附加c6on/真实c4），固定max_model_len65536、同缓存口径、保留逐图标签/局部/bbox/调用路径/evidence_check与重复运行方差；60图确认前不扩200/1000、不切正式默认、不合main；本分支实验代码与数据保持可切换，默认串行与fast_batch_c6不变。 |

## AA. §14.161 深判60图三组对照（A Transformers串行 / B vLLM c4 / C vLLM c6）问题清单（2026-12-21，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 保留上述 A–Z 全部历史问题清单与实验结论。本轮仅测评与分析，未改鉴伪策略/模型权重/提示/专家阈值/控制器/独立 synthesis；main 未动。

| 编号 | 项 | 当前状态 / 证据 | 风险与处理 |
|---|---|---|---|
| AA-1 | vLLM 60图保留显著吞吐加速，但并非纯后端加速，输出长度/调用路径/synthesis耗时也变化 | A总墙钟4497.971s（48.02图/h、摊销74.97s/图）vs B服务1201.121s+冷启动40.089s=总1241.291s（174.01图/h、摊销20.69s；总墙钟3.624×，A稳态/B服务3.731×）vs C服务1073.128s+冷启动41.080s=总1114.297s（193.84图/h、摊销18.57s；总4.037×，A稳态/C服务4.176×）；六批30/30、0失败、0 OOM/抢占/预算耗尽/协议违规；prefix命中B75.50%/C76.20%（首调跨会话系统前缀复用561,680/631,667=88.92%），KV峰B52.7%/C75.7%，GPU峰值B39,999MB/C39,879MB。输出token A123,912→B134,509(+8.6%)/C145,625(+17.5%)，调用120→125/123，轮次284→290/289；按服务墙钟输出吞吐27.55→111.99(4.06×)/135.70(4.93×) tok/s，说明后端产出提升大于总墙钟加速，额外长度/调用/更慢synthesis抵消部分收益。 | 报告200/1000估算与加速结论必须同时区分总墙钟与服务墙钟，并说明生成长度/调用路径差异；不能将3.62×/4.04×全部归为纯后端加速。Prefix Cache/连续批处理工程实现继续保留在实验分支，不切换正式默认。 |
| AA-2 | B/C在60图总体/局部判断能力退化，C更明显；12图C局部优势未稳健复现 | 总体正确 A52/60(Acc.8667,BA.8611,F1.9143,真图FP2,假图漏检2,假图弃权2,总弃权4)、B51/60(.8500,.8472,.9118,1,2,3,6)、C48/60(.8000,.7847,.8986,2,1,4,9)。局部正确 A38/60(P.8462,R.6111,F1.7097,TP11/18,FP2/42,编辑弃权3/18,未编辑13/42)、B34/60(.9000,.5000,.6429,9,1,7,16)、C36/60(.7500,.5000,.6000,9,3,7,12)；联合正确A36/60>C33/60>B32/60；四类与五数据集见report。C局部正确仅比B多2主要来自未编辑弃权12<16而非检出增加，同时FP3>B1、局部F1.600<B.643、整体48<B51/A52，且C2批次22/30正确/局部16/30/截断9/重试9；B/C均低于A。 | 按质量优先原则，**不推荐B/C作为正式深判权威评测后端**；正式默认保留A串行。若必须用vLLM非权威初筛，B c4相对优于C c6但须强制人工复核/异常标记；12图C局部优势不能作为60图选型依据。 |
| AA-3 | 强专家响应被忽略/错误接纳与判断规则漂移（含EditBench 026_bird edited、Autosplice41587、SDV5、Ostrich等） | 60图全部首调prompt/input_tokens/image_tokens/input_ids/pixel/grid/mm_type哈希与A 60/60一致，同工具证据值60/60一致，vLLM prompt_tokens逐调用100%一致；全部60/60三对MLLM原始输出有文本差异，首处分歧A/B 59/60在call0、A/C58/60在call0、B/C54/60在call0。强TruFor候选（response≥0.75且reliability≥0.60）16张（编辑9/未编辑7）：A编辑检出9/9、FP1；B6/9、FP1；C7/9、FP1。EditBench 026_bird edited证据相同（probe0.984098、TruFor raw0.377142、c1 .744/.414、c2 .815/.635、c3 .524/.636），A/C Fake/Tampered+bbox [63,0,1000,823]，B Fake/Not tampered无bbox（水印解释c2并拒绝c1）→B local correct→error；autosplice41587_edited强c1 .877/.777被A正确接受Fake/Tampered，B/C却判Real/Uncertain丢弃bbox（强响应被忽略）；SDV5 B接受强c1/c2导致FP（A/C解释自然镜框）；ostrich edited A检出Tampered、B/C未检出（C加PIM peak0.988仍Uncertain）；ostrich original C把水印强响应当Tampered产生FP；3aac C把中等TruFor c1 .820/.463判Fake/Tampered（局部FP+整体错误），A/B保持Real。 | 反映vLLM/Transformers数值路径差异+规则应用漂移；不能将60图vLLM行为视为与A逐图等价；后续若继续vLLM研究，需改善生成确定性/一致性与规则应用（但本轮不改策略/控制器），并保留首调哈希/证据一致性核验。详见report §2/§6与review_notes §10.4。 |
| AA-4 | 空间定位全18编辑图指标下降，B出现Tampered错框 | 统一bbox/mask IoU/命中：A .4608/.4023/.6111、B .3627/.3076/.4444、C .3921/.3335/.5000；真Tampered定位A n11 IoUb.754/hit1.0、B n9 .725/hit.8889（`autosplice__55762__edited` Tampered框IoU.0409未命中）、C n9 .784/hit1.0；三组编辑Uncertain保留候选框0例（with_region0）；B仅1张未编辑Uncertain保留候选框（3aac）；下降主要来自编辑检出少2张（11→9）和未输出bbox，而非Uncertain候选框膨胀；C/ B已检出Tampered子集IoU不低但检出减少拉低全18图指标。 | 报告定位指标必须同时列统一全18编辑图指标、真Tampered子集定位与Uncertain候选框保留口径；不能仅看已检出子集IoU；B的错框需在60图人工复核/后续修复中关注；不将vLLM定位指标视为与A等价。 |
| AA-5 | 专家自主调用/LAST CHECK/重试截断与synthesis质量受后端影响 | 调用A120/B125/C123，PIM3/8/7（首调均0、全在TruFor后、复核工具3/8/7），三专家样本3/8/7，均值调用2.000/2.083/2.050，轮次284/290/289；LAST CHECK样本58/58/56、检查条目124/125/127、触发后补测56/56/56、called 85/83/90、unresolved2/4/1；格式重试6/9/13、截断5/8/12、预算0、失败0；最终标签冲突verdict_validation_failed A1/B0/C1（A Glide、C eb_gen_016_edited均Uncertain/Tampered，synthesis skipped_invalid_verdict）；synthesis完成A59/60、B60/60、C59/60，生成均值222.2/232.1/225.9 tokens（P50 222/229/215），耗时均值7.14/8.50/9.94s，retry/attempts均0，冻结/证据链保持均60/60，synthesis_check通过A59/B60/C59。 | 后端改变PIM复核率、重试/截断与synthesis耗时；C2批次波动明显；后处理/评测需记录synthesis跳过状态并对invalid verdict单独报告，不得当作完成；本轮不改报告生成逻辑，仅记录问题。 |
| AA-6 | 报告引用/规则一致性缺陷：B虚构PIM陈述、C阈值/字段误归、水印规则误用；A也有少量纠正前误归 | evidence_check：A pass58+pass_after_correction2（misattributed_field2）；B pass57+failed2+pass_after_correction1（misattributed_field1/fabricated_expert_result2/same_region_citation1）；C pass57+failed3（unsupported_rule_threshold1/misattributed_field2）。案例：B `autosplice__51724__edited` 未调PIM却在synthesis写“若pim返回证据与trufor一致/矛盾”（虚构）；B Wukong将TruFor raw_metric0.0315写成response；B 62b0提及未测PIM同区重叠（纠正后pass）；C columbia_sub19把0.53写成规则阈值；C ADM/DIV2K0858把raw_metric0.4134/0.0950写成response；C ostrich_original报告明确称水印区强响应支持局部编辑（watermark例外误用，evidence_check未拦截）。A e283/eb024也存在raw_metric/reliability/threshold字段误归（经纠正）；A autosplice41587报告写“右上角”而候选bbox为左下/合成写左下（位置文字不一致未拦截）。 | 现有evidence_check可捕获部分数值归属/虚构/阈值问题但存在漏检（水印/位置/强响应忽略规则）；报告质量应作为vLLM是否可用于正式评测的硬门槛之一；本轮仅记录不修改检查/生成逻辑，后续需人工复核changed cases及典型误用。 |
| AA-7 | 显存/KV/并发与vLLM逐请求视觉计时限制 | B KV峰值52.7%(均值27.79%)、并发峰4、等待峰1；C KV峰75.7%(均值37.35%)、并发峰6、等待峰1；抢占均0；服务队列均值B0.0338s/C0.0529s；GPU util均值A93.25/B91.07/C89.57，峰值显存A28.46GB/B40.00GB/C39.88GB；vLLM逐请求视觉编码耗时/次数未暴露，以mm_cache hits/queries B741/997、C722/976及客户端processor时间补充；A视觉编码68.03s客户端统计。 | 继续在48GB实验时监控KV峰/等待/抢占；真实在线专家60图/更低gpu util未在本轮测试；vLLM视觉profiling需额外实验，不改正式环境；报告已标注不可直接观测项。 |
| AA-8 | 60图单次运行/无vLLM重复运行，稳定性与200/1000估算限制；不具合并main条件 | 本轮60图每配置单次（A1/A2与B1/B2/C1/C2各一次），C2出现明显波动但未做重复运行方差评估；200/1000线性估算（未实测）：A总墙钟4.16h/20.82h、B1.15h/5.75h（服务1.11h/5.56h）、C1.03h/5.16h（服务0.99h/4.97h）；本轮未做真实在线专家60图。B/C质量/定位/报告引用/稳定性未达A水平，**不具备合并main条件**。 | 不合并main；正式默认保持A串行；后续若用户要求可开展重复运行/行为修复研究，但需先解决AA-2/3/5/6问题并在60图复验；200/1000图估算需标注未实测并考虑长尾/在线专家/KV/队列；本轮按用户要求停在60图三组对照等待复核。 |


## AB. §14.162 vLLM并发4稳定性、生成截断与证据引用诊断问题清单（2026-12-21，实验分支 `codex/deep-inference-acceleration`，未合 main）

- **AB-1 vLLM c4不可复现自身结果（严重）**：B1/B2/B3相同配置/seed0/顺序/全新服务40图上任意两轮原始输出40/40全不同，首处分歧call0 29–30/40；总体verdict一致80%、局部local一致仅40%、联合标签一致37.5%、顺序77.5%、bbox72.5%；逐轮总体正确32/33/30、局部23/28/21、截断6/13/1、重试6/15/3。因子5张波动样本B c4标签一致0/5、原始全同0/5；V4N(c4+Cache关)原始全同0/5、标签一致2/5；T串行与V1P(c1+Cache开)各3轮原始输出5/5全同。前缀命中76–77%且三轮相近，暂不支持Prefix Cache为根因；并发4连续批处理调度/批次组成/数值路径为主线。正式评测禁止用c4单次结果做权威结论或训练监督。
- **AB-2 确定性后端偏移与§14.161退化性质（中-高）**：40图A0 33/24、B0 32/20、B1–B3均值31.67/24.0（局部与A持平、B2高4、局部range7/40），§14.161 B局部38→34/总体52→51不能判为持续固定退化，主因运行波动；但确定性V1P(c1)与T原始输出5/5不同、标签仅2/5同、正确6/6 vs9/12（41587edited/0857固定错判）、输出token+55.5%，且B1–B3定位IoU .346/.369/.371均低于A0 .413、hit .462–.538低于.615、编辑TP均值7.33<8；后端数值路径固定偏移+定位弱点真实存在，不能把B视作与A等价。
- **AB-3 截断重复退化循环（严重，工程+模型）**：§14.161 A/B/C截断5/8/12、B1–B3截断6/13/1全部为调查2048预算（synthesis1024无截断）；阶段全在post_tool_analysis/LAST_CHECK_response；全部未闭合标签且`degenerate_loop_evidence`为真（重复段落/周期句/结论）。格式重试不保留被拒输出、从头采样，多数恢复为提前verdict→LAST_CHECK打回并强制补测，增加token/轮次/可能改路径。固定输入回放2048样本5/5逐字节复现原失败输出；4096仍4/5截断且与2048前缀完全相同继续循环（耗时/token约2×），仅B51724edited在966 tokens stop有效verdict。全局调高预算无效，需重复/停滞检测+纠正策略修复。
- **AB-4 格式/协议/校验工程缺陷（高）**：①`Parser.protocol_action`遇未闭合输出返回`violation=unclosed_output`，controller L2948–2957统一当作“同时多个动作”发送错误协议纠正并增加`protocol_violations`（B2 3aac turn3/5重试耗尽各一次、protocol_violations=2）；②client `validate_tag_structure`要求normal轮含planning/reasoning，对完整裸`<verdict>`反复拒绝（B2 3aac turn6三次145token）但controller最终仍解析采纳；③B2/B3 eb016edited turn4 仅缺`</reasoning>`的515token完整Fake/Tampered verdict被拒，重采样为Uncertain/Tampered无效组合→LAST CHECK/validation→turn预算耗尽`verdict_validation_failed`→synthesis skipped，原本正确标签丢失。需区分unclosed_output、对齐接受策略、优先标签修复而非重写结论。
- **AB-5 evidence_check检查器误判（高，明确代码缺陷）**：全300记录30行finding/16非pass会话（11failed+5pass_after），除C0 ADM“低响应(0.4134)”措辞歧义（数字/专家正确）外均为检查器FP：`utils/evidence_ledger.py:_number_field_role` L1279–1300（最近关键词抢角色：Wukong/Glide/mnw0858/A e283/B3 eb70/A eb024/离线synthesis多处）；`_is_claim/NON_EXECUTION_MARKERS` L99–112/L1257（未豁免“若pim返回…”条件假设，B0 51724 fabricated_expert_result×2）；`_rule_threshold_context_at` L306–319（“低于0.53/0.3/0.787以上”当规则阈值，C0/B1 columbia19、B2 Midjourney、离线synthesis）；`ENUMERATOR` L81/`_numbers_in`（冒号后序号1）/2）、候选计数“3个自有候选”当测量）；`_matches` L240–244（0.897 vs0.897541截断舍入判fabricated_value，B3 44747）；`state_machine/controller.py:_same_region_citation_findings` L1330–1410（单专家PIM未测且“尚未测量/若/当前无”仍报defect，B0 62b0、B1 eb026bird）。16非pass会话均触发额外请求轮、label_changed=0，却污染failed指标/消耗token。
- **AB-6 证据虚构/跨会话污染排除与语义漏检（中）**：未发现真实虚构未调用专家数值、跨专家数值错配、错误E-id/bbox引用错误、未投递字段；所有artifact路径属本会话且存在、引用E-id全在本链、证据链顺序=executed_order、image_path一致、首调输入哈希（含input_ids/pixel/grid/mm）与同工具证据值40/40一致、foreign_path0/cited_missing0，无并发会话证据/图片/缓存/工具状态交叉污染。人工语义错误仍在：C eb081_ostrich original把水印强候选当局部支持（evidence_check pass）、B/C41587edited正确引用0.877/0.777却忽略强候选（规则误用）、A41587报告“右上角”与bbox左下矛盾/C closing“左上角”、独立synthesis继承上游规则误判；检查器未覆盖规则语义/文本方位/独立synthesis内容（`synthesis_check` L5338–5350只判completed），离线复核仅同类FP。
- **AB-7 首次分歧近边界机制（中，解释性）**：5例首调共同前缀62–166 tokens后下一token top1-top2 logprob gap：T 0/0.5/0/0/0.25 nat（3/5精确并列），V 0.25/0.25/0.5/0/0.125（1/5并列），均≤0.5 nat；A-B候选logprob margin在vLLM相对T 4/5向B偏移或并列；首token `'<'`两后端一致且近乎概率1；首次分歧发生于极端近边界token，微小数值路径差异可翻转argmax并自回归放大，非输入数据错误。
- **AB-8 正式评测候选建议与遗留**：不建议保留vLLM c4作为正式深判权威批量评测候选；正式仍用A Transformers串行。c4速度显著（§14.161 60图3.62×/4.04×；c4关子集总1.4–1.7×）但自身不可复现、定位均值偏低；c1确定性但固定后端偏移/子集正确更低且总时间无优势。后续优先P0修evidence检查器+格式/协议/截断重试，P1评测治理（若用vLLM必须重复+波动报告/权威A），P2语义检查与性能；本轮仅诊断未改策略/模型/提示/默认解码预算，未合并main，等待复核。

## AC. §14.163 证据检查误报、格式解析与重复重试工程修复后的完整问题清单（2026-12-21，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 保留上文 A–AB 全部历史问题清单与编号；以下按原编号更新最新状态，并明确区分 **工程缺陷**、**推理后端稳定性问题**、**模型自身证据判断问题**。本轮未改鉴伪策略/专家权限/证据采纳标准/模型权重/提示词/生成参数（调查2048/synthesis1024，未改采样/重复惩罚，未升4096），未合并 main。

### AC.1 状态总表（按原编号）

| 原编号 | 问题 | 类别 | 本轮状态 | 最新依据与残余 |
|---|---|---|---|---|
| AB-4 | 格式/协议/校验工程缺陷：unclosed_output 被当多动作、normal裸verdict客户端拒绝但控制器采纳、eb016缺`</reasoning>`完整裁决被拒重采样 | **工程缺陷** | **已解决（工程项）** | 新增 `format_quality.py` 重复检测、Parser统一诊断+结构修复、客户端/控制器统一契约；unclosed准确报格式错误且不记协议违规；B2/B3 eb016 完整Fake/Tampered裁决离线2/2直接恢复（内容0改变）；3aac裸verdict不再被控制器错误采纳；final-only/LAST CHECK/强制结案拒工具调用审计保留。全量1989 passed；真实A/B 4次重复截断均1次重试恢复、协议违规0。残余：真实B新1次budget_exhausted为模型多轮消耗（见AB-3/模型判断）。 |
| AB-5 | evidence_check 检查器误报：角色绑定、条件假设、阈值比较、序号/计数、截断舍入、单专家同区引用 | **工程缺陷** | **已解决（本轮明确FP）** | 离线16/16异常会话、30/30 findings 消除（未解决0）；同区62b0/026_bird 2/2消除；真实A evidence pass12/12；B唯一failed为Wukong模型真实未支持局部区域引用（structured_region_citation，非检查器FP）；反例7/7仍识别；成功调用误报0/1682。残余：语义规则漏检见AB-6（非本轮检查器FP）。 |
| AB-3 | 截断/重复退化循环（2048预算下重复段落/周期句） | **工程缺陷+模型生成** | **部分解决** | 工程：56/56截断检出退化重复并给针对性纠正（停止重复/基于已有证据/不重复调用已执行专家），保留执行状态；真实A/B 4/4（A1:B3）截断循环1次重试恢复；预算/采样未改，真截断无结构修复恢复0/56、需模型重试。模型：退化重复倾向仍在，真实B 1样本(67476)7轮达预算；未通过提高预算解决。 |
| AB-6 | 证据虚构/跨会话污染排除与语义漏检（水印强候选误用、强候选忽略、文本方位矛盾、独立synthesis内容） | **模型自身证据判断问题**（工程隔离部分保持） | **部分解决/仍待处理** | 工程：无真实虚构专家结果/跨会话污染证据，隔离检查保持通过；未增加新结案检查类型/语义水印/方位/synthesis内容规则。模型：上述语义错误仍需后续策略/检查覆盖与人工复核，正式评测仍需人工复核changed cases。 |
| AB-1 | vLLM c4 不可复现自身结果（并发批次/调度/数值路径；Prefix Cache非根因） | **推理后端稳定性问题** | **仍待处理** | 40图B1–B3原始输出40/40全不同；本轮工程修复不改变并发非确定性（新A vs新B verdict同10/12、local同8/12）；后续安排 Batch Invariance/确定性推理研究。 |
| AB-2 | 确定性后端偏移与§14.161退化性质、定位弱点 | **推理后端稳定性问题** | **仍待处理** | V1P(c1)与T固定输出/标签偏移、定位弱于A真实；新B单次定位.2682/hit.6接近A .2743/.6但处于波动范围，新B vs A verdict同10/12；不能将vLLM单次结果视为等价A。 |
| AB-7 | 首次分歧近边界token机制（top1-top2 logprob gap≤0.5nat） | **推理后端稳定性问题** | **仍待处理（解释性）** | 既有回放结论保持；纳入 Batch Invariance/确定性后续研究。 |
| AB-8 | 正式评测候选建议（vLLM c4不保留为正式权威；正式仍A） | **评测治理/待复核** | **仍待处理** | 本轮修复后仍不合并main、不切换正式默认；正式评测仍用A Transformers串行；B新1真实evidence失败/1预算耗尽，c4仍仅可非权威初筛+重复+人工复核，等待用户复核。 |
| AA-6 | 报告引用/规则一致性缺陷：B虚构PIM陈述、C阈值/字段误归、水印规则误用等 | **工程缺陷+模型判断** | **部分解决** | 工程检查器明确FP已按AB-5修复（本轮16/16消除）；水印强候选误用、强候选忽略、文本方位矛盾、独立synthesis内容漏检等模型证据判断问题仍待处理。 |
| AA-5 | 专家调用/LAST CHECK/重试截断/synthesis质量受后端影响 | **推理后端稳定性+工程** | **部分解决** | 工程格式重试/截断退化和结构修复已改善（AB-3/4）；后端改变PIM复核率/LAST CHECK/synthesis耗时及内容仍存在；新B 67476预算耗尽、Glide A vvf仍为模型组合问题；synthesis内容检查未增加。 |
| AA-2 | B/C总体/局部判断能力退化（60图） | **推理后端稳定性问题** | **仍待处理** | 60图结论保持：B/C低于A，不推荐作为正式深判权威；本轮仅12代表样本工程验证，非60/200复评。 |
| AA-3 | 强专家响应被忽略/规则漂移（41587/026_bird等） | **模型自身证据判断问题** | **仍待处理** | 12张中新A 41587/026_bird正确，新B 41587/026_bird正确但Glide/62b0等单次偏离；规则应用漂移仍在，后续整合§14.145–155策略与扩大对照。 |
| AA-4 | 空间定位全18编辑图指标下降 | **模型+后端** | **仍待处理** | 新A bbox .2743/hit.6、新B .2682/hit.6（12子集）；仍需原200/新200与策略修复评估定位，不将12子集视为结论。 |
| AA-1/AA-7/AA-8 | 60图性能/显存/评测限制与不具合并条件 | **评测治理/后端** | **仍待处理** | 新12样本A 921.75s vs B批处理297.876s/含冷启动344.1s（3.09×/2.68×，Prefix命中78.37%），仅代表验证计时；200/1000需后续原200对照；不合并main。 |

### AC.2 本轮已解决的工程缺陷（按原编号）
- **AB-4**：统一格式错误诊断/纠正/结构修复/客户端-控制器契约；`unclosed_output` 不再误报多动作；完整裁决缺闭合标签可确定性恢复且原始输出/决策内容保留；B2/B3 3aac裸verdict客户端/控制器接受条件一致。
- **AB-5**：`utils/evidence_ledger.py` 字段/阈值/假设/序号/精度/同区误报修复（16/16会话、30/30 findings消除，真实A/B检查器误报0）；`state_machine/controller.py` 同区未测假设不误报、真实双专家同区错误仍拦截。
- 相关历史工程隔离/解析基础项（如A–Z中已记载的自动化解析、匿名路径、证据路径/候选ID、final协议等）保持已解决状态，无回退；完整历史清单保留于上文。

### AC.3 仍待处理的模型自身证据判断问题
- 水印/自然结构强候选规则误用与强候选忽略（AA-3/AB-6，如C ostrich、41587历史案例）；文本方位与bbox/候选一致性；独立synthesis内容语义检查缺失（AB-6）；B新Wukong真实未支持局部区域引用（本轮真实B唯一evidence失败）；Glide等局部Tampered+整体Uncertain无效组合导致verdict_validation_failed（A新/旧均出现，模型标签组合问题，非格式修复范围）；B新67476预算耗尽（模型多轮/LAST CHECK消耗，非截断或格式错误）。这些需后续策略整合/检查覆盖/人工复核，不以“工程固定”掩盖。

### AC.4 仍待处理的推理后端稳定性问题
- AB-1/AB-2/AB-7/AA-2/AA-4/AA-5：vLLM c4并发非确定性、确定性c1后端固定数值偏移、近边界token分歧、定位弱于A、PIM/LAST CHECK/synthesis耗时波动；本轮仅修复共用工程问题，不改并发/后端，12样本新A vs新B仍有标签/路径差异（verdict同10/12、local同8/12），正式仍用A串行、不合并main。

### AC.5 后续安排（本轮仅记录，不实施）
1. 研究 vLLM Batch Invariance 及确定性推理；
2. 原200图扩大对照；
3. 整合 §14.145–§14.155 有效深判策略；
4. 新200图独立泛化评测；
5. SFT 及后续消融实验。

## AD. §14.164 Batch Invariance 验证与 §14.163 遗留修复后的完整问题清单（2026-12-21，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 保留上文 A–AC 全部历史问题清单与编号；以下按原编号更新 §14.164 后的最新状态，并明确区分 **工程缺陷**、**推理后端稳定性问题**、**模型自身证据判断问题**、**评测治理/待复核问题**。本轮只修复 §14.163 两个指定遗留工程问题（CSV 历史键名、Parser 重复定义）并完成官方 vLLM 0.35.0 Batch Invariance 固定请求验证与 12 图 C/D 重复对照；未修改鉴伪策略/专家权限/证据采纳标准/模型权重/提示词/采样参数/预算（仍调查2048、synthesis1024）、未扩60/200、未SFT、未合 main。

### AD.1 状态总表（按原编号 + 新发现项）

| 原编号 | 问题 | 类别 | 本轮状态 | 最新依据与残余 |
|---|---|---|---|---|
| AB-1 | vLLM c4 不可复现自身结果（并发批次/调度/数值路径；Prefix Cache 非根因） | **推理后端稳定性问题** | **部分解决（实验性工程验证；候选待复核）** | vLLM 0.35.0 + RTX4090 官方 `VLLM_BATCH_INVARIANT=1`、FLASH_ATTN（FA2）实测生效：固定请求 BI on 150/150 对 token 全同（off 27/150），12 图 D1–D4（含 D4 逆序）12/12 四轮全部标签/路径/轮次/bbox/原始文本/生成 token 完全一致；C（BI off）仍 0/12 文本全同、标签一致 10/12；未切换正式默认，下一轮 60 图复核 |
| AB-2 | 确定性后端偏移与 §14.161 退化性质、定位弱点 | **推理后端稳定性问题** | **仍待处理（部分解释）** | D 稳定但固定输出相对 A：verdict 同 11/12、local 同 8/12、joint 同 8/12、order 10/12、bbox 10/12；D local 正确 6/12、bbox IoU 0.1423/hit0.4 低于 A 8/12、0.2743/0.6；12 张样本量小，需 60 图复核 |
| AB-3 | 截断/重复退化循环（2048 预算下重复段落/周期句） | **工程缺陷+模型生成** | **部分解决（保持）** | §14.163 检测/定向纠正保持；C1–C3 trunc/retry 1–2、D1–D4 均 2/2（退化重复由定向纠正恢复，protocol violations 0，无结构修复内容改动）；模型退化重复倾向仍在，真截断无结构修复恢复，预算/采样未改、未升 4096 |
| AB-4 | 格式/协议/校验工程缺陷：unclosed 误报多动作、normal裸verdict客户端/控制器不一致、缺闭合完整裁决被拒、重复定义 `validate_tag_structure`、历史 CSV 键名不一致 | **工程缺陷** | **已解决（保持并补齐遗留项）** | 删除 `utils/parser.py` 旧重复定义，保留 `diagnose_format` 实现；`analyze_validation_14163.py` 历史键映射修复、CSV 12行历史列非空；C/D protocol_violations=0、无 unclosed 误报；D Glide 的 vvf 为模型 Uncertain/Tampered 非法组合非 parser 缺陷 |
| AB-5 | evidence_check 检查器误报：角色绑定、条件假设、阈值比较、同区引用、逗号子句主语丢失 | **工程缺陷** | **部分解决（原指定 FP 保持修复；新发现残余 FP）** | §14.163 修复保持：D1–D4 evidence pass 12/12，C2/C3 pass12/12；**新残余 AD-1**：C1 eb016 报告逗号子句 “且图级异常分数 0.7992”“另有两个响应高于 0.75 的候选” 失去 TruFor 主语触发 `misattributed_value`；模型反馈后纠正 pass_after_correction；为保持对照代码一致本轮未改检查器，待后续修复 |
| AB-6 | 证据虚构/跨会话污染排除与语义漏检（水印强候选误用、强候选忽略、文本方位矛盾、独立 synthesis 内容） | **模型自身证据判断问题**（工程隔离保持） | **仍待处理** | 未新增语义检查；D 固定输出中 Glide 等模型判断/组合问题仍在；正式评测仍需人工复核 |
| AB-7 | 首次分歧近边界 token 机制（top1-top2 logprob gap≤0.5nat） | **推理后端稳定性问题** | **部分解决（批不变性路径已消除；偏移机制解释仍保留）** | BI off 固定请求首次分歧 token 位置 min/median/max=1/85/313，配对一致 27/150；BI on 分歧 0；运行时探针确认 SM89 Triton persistent matmul 固定 K 顺序使 linear M1/batch37 逐位相等；固定后端间偏移仍属 AB-2 |
| AB-8 | 正式评测候选建议（vLLM c4 不作为正式权威；正式仍 A） | **评测治理/待复核** | **部分更新（新增 BI 候选；仍不合 main）** | 正式评测仍用 A Transformers 串行、不合并 main；D（vLLM0.35 BI on）作为下一轮 60 图回归实验候选；需复核准确率/定位/性能/残余 FP；不直接替代 A |
| AA-1 | 60图性能/显存/评测限制与不具合并条件 | **评测治理/后端** | **仍待处理** | 阶段1 固定请求 BI on 相对 off 单请求墙钟 2.52×/c4 1.89×；12 图 C 总墙钟均值 298.8s，D1–D3 均值 700.7s（BI 开销2.35×总墙钟/2.62×batch，decode2.42×，TTFT0.99×）；D 相对 A 仍 1.32×/batch1.40×（D4 1.50×/1.62×）；60/200 对照仍待后续 |
| AA-2 | B/C 总体/局部判断能力退化（60图） | **推理后端稳定性问题** | **仍待处理** | 本轮 12 图 D 固定总体10/12、local6/12、both6/12；C 单次 overall11/11/10、local9/8/9；12 图不能替代 60 图结论，60 图 A vs D 待下一轮 |
| AA-3 | 强专家响应被忽略/规则漂移（41587/026_bird等） | **模型自身证据判断问题** | **仍待处理** | D1–D4 稳定固定输出：41587 Real/Uncertain（A 为 Fake/Tampered），026_bird Fake/Tampered；稳定性提高不自动修复规则漂移 |
| AA-4 | 空间定位全18编辑图指标下降 | **模型+后端** | **仍待处理** | D 12 子集 bbox IoU 0.1423/hit0.4（C 三轮 .2743/.1423/.1423，hit .6/.4/.4；A .2743/.6）；需 60/200 与策略评估 |
| AA-5 | 专家调用/LAST CHECK/重试截断/synthesis 质量受后端影响 | **推理后端稳定性+工程** | **部分解决** | BI on 后 D1–D4 专家路径/PIM 3/12、模型轮次、重试/截断(2/2)、synthesis 状态、证据检查状态均 12/12 一致；C 仍路径11/12、轮次6/12、bbox10/12；Glide vvf/synthesis skip 为固定模型组合问题（AD-4） |
| AA-6 | 报告引用/规则一致性缺陷（B虚构PIM陈述、C阈值/字段误归、水印规则误用等） | **工程缺陷+模型判断** | **部分解决** | §14.163 指定 FP 修复保持；新 AD-1 检查器 FP；水印/强候选/方位/synthesis 语义等模型判断问题仍待处理 |
| AA-7/AA-8 | 60图性能/显存/评测限制、报告评估与不具合并条件 | **评测治理/后端** | **仍待处理（等待复核）** | 本轮仅固定请求+12图代表验证；未扩 60/200，不合并 main；等待用户复核后按后续 5 项推进 |
| AD-1 | 新残余证据检查器误报：逗号子句失去专家主语导致 `misattributed_value`（C1 eb016 “0.7992/0.75”） | **工程缺陷** | **待处理（本轮记录，未改检查器）** | 为保持与 §14.163 A/B/C/D 代码一致未修改；原句数值实际属 TruFor raw_metric/候选值比较，纠正后 pass_after_correction；D 未触发但需后续修复 `CLAUSE_SPLIT` 主语继承/比较阈值处理并加回归 |
| AD-2 | BI on 性能代价：decode/总墙钟 2.3–2.6× 损失；Qwen3-VL-8B 4096 形状未命中 Ada tuned matmul 表使用默认 Triton persistent 配置 | **推理后端稳定性/性能工程** | **仍待处理（性能优化项）** | 阶段1 TTFT 基本持平但 gen time single3.14×/c4 1.91×；12 图 D 总墙钟2.35×/batch2.62× vs C；后续评估 tuned 配置/内核优化，不降低可复现性 |
| AD-3 | BI 固定输出与 A/B/C 后端间差异（同一输入固定输出不一致） | **推理后端稳定性/行为差异** | **待复核（需60图评估）** | D vs A verdict11/12、local8/12、joint8/12、order10/12、bbox10/12；D vs B verdict9/12/local8/12/joint7/12；不要求跨后端逐字相同，但需评估对准确率/定位影响 |
| AD-4 | D 固定输出 Glide `Uncertain/Tampered` 非法组合触发 verdict_validation_failed、synthesis skipped_invalid_verdict（1/12） | **模型自身证据判断问题** | **仍待处理** | D1–D4 每轮固定 vvf=1、synthesis完成11/12、skipped_invalid_verdict 1；非格式/BI 缺陷（同输入稳定复现）；A/B 历史上也出现同类模型组合问题，需策略/模型后续处理 |
| AD-5 | 新环境 FlashInfer cubin 警告（缺 flashinfer-cubin/nvcc/ninja），FLASH_ATTN 与 greedy 不受影响 | **环境依赖（已记录，不阻塞）** | **已确认/记录** | 显式 `--attention-backend FLASH_ATTN` 运行 BI 成功；top-p/top-k sampler 回退不影响 temperature=0 greedy；后续如需 FlashInfer 特性再补依赖 |

### AD.2 本轮已完成/已解决项（按类别）

- **工程缺陷**：①§14.163 遗留 CSV 历史键名映射与重新生成（12 行历史列全部非空、复用已有结果不重推）；②删除 Parser 重复 `validate_tag_structure`，仅保留 `diagnose_format` 统一契约；③新增 `tests/test_engineering_fixes_14164.py` 4 项回归；④固定请求结构修复/重复检测/§14.163 修复在 C/D 中保持有效（protocol violations 0，D 重复退化 2/2 定向纠正恢复）。
- **后端稳定性（实验性工程验证）**：vLLM 0.35.0 在 RTX4090 SM89 官方 `VLLM_BATCH_INVARIANT=1` 实际生效（探针 + EngineCore env + FLASH_ATTN FA2/63层日志 + 固定请求/Agent 实测）；固定请求 BI on 150/150 对一致、10/10 请求全条件一致；12 图 Agent D1–D4（含 D4 逆序）12/12 全部标签/路径/轮次/bbox/原始文本/生成 token 100% 一致；Prefix Cache（命中约77.5%）与连续批处理 c4 保留；相对 A 串行仍保留 1.32×总墙钟/1.40×batch（D4 1.50×/1.62×）。
- **模型自身证据判断（已记录未改策略）**：D evidence 12/12 pass 稳定；Glide 固定 vvf1/synthesis skip；41587/局部定位/强候选等模型行为保持并稳定复现；不新增结案检查类型。

### AD.3 仍待处理/待复核问题（按类别）

- **工程缺陷**：AD-1 检查器 `misattributed_value` 残余 FP（逗号子句主语丢失；C1 eb016 pass_after_correction；需后续修复并加回归）；AB-3 模型退化重复倾向仍在（工程定向纠正已恢复）。
- **推理后端稳定性/性能**：AD-2 BI on decode/总墙钟约2.3–2.6×损失（Ada tuned 表未覆盖 Qwen3-VL-8B 4096 形状，默认 persistent matmul 配置）；AB-2/AD-3 D 固定输出与 A/B/C 差异、local/bbox 低于 A（12 图局部正确6/12 vs A8/12，bbox .1423 vs .2743），需下一轮 60 图复核 AB-1/AB-2/AA-2/AA-4；AB-8 正式默认仍 A 串行，D 仅实验候选。
- **模型自身证据判断**：AB-6/AA-3/AA-6 水印/自然结构强候选规则、强候选忽略、文本方位/bbox/候选一致性、独立 synthesis 语义检查缺失；AD-4 Glide `Uncertain/Tampered` 非法组合 vvf/synthesis skip（D 四轮固定）；Wukong 等真实未支持局部引用；需后续策略/人工复核。
- **评测治理/待复核**：本轮仅 12 图代表样本 + 固定请求；未扩 60/200，不合并 main；等待用户复核；正式评测仍保留 A Transformers 串行，不将 D 单次结果直接作为正式权威结论（虽然 D 自身 100% 可复现）。

### AD.4 后续安排（本轮仅记录，不实施）

1. vLLM Batch Invariance / 确定性推理正式化：下一轮 60 图 A 串行 vs D（BI on）回归，复核准确率/定位/证据/耗时；评估 tuned matmul/性能优化与固定输出偏移。
2. 原 200 图扩大对照（工程修复与 BI 候选稳定后开展 A/B/D 对照，单次波动单独分析）。
3. 整合 §14.145–§14.155 有效深判策略（筛选、回归、消融，保持现有调查/结案协议）。
4. 新 200 图独立泛化评测（独立于开发/调参集，评估工程修复、BI 候选与后续策略泛化）。
5. SFT 及后续消融实验（工程基线、确定性后端与评测口径稳定后开展）。

## AE. §14.165 新版 vLLM 深判60图三组对照后的完整问题清单（2026-12-21，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 保留上文 A–AD 全部历史问题清单与编号（含原始 AB-1..8、AA-1..8、AD-1..5 及更早 A–AC）；以下按原编号更新 §14.165 后的最新状态，并新增 §14.165 新发现问题 AE-1..AE-6。类别继续区分 **工程缺陷**、**推理后端稳定性/性能问题**、**模型自身证据判断问题**、**评测治理/待复核问题**。本轮仅完成 60图 A/C1/C2/D1 + D2 12图逆序对照与离线分析，**未修改鉴伪策略/专家权限/证据采纳标准/模型权重/提示词/采样参数/预算（调查2048、synthesis1024）**，未修复 AD-1、未迁入 §14.145–§14.155、未做200图/SFT、未合并 main。

### AE.1 原编号状态更新（基于 §14.165 实测）

| 原编号 | 问题 | 类别 | §14.165 后状态 | 最新依据与残余 |
|---|---|---|---|---|
| AB-1 | vLLM c4 不可复现自身（BI off） | **推理后端稳定性问题** | **部分解决（仅 BI on；BI off 仍不稳定，不可用于正式）** | §14.165 C1/C2 同配置同序 fresh server：总体标签49/60(81.7%)、局部43/60(71.7%)、联合38/60(63.3%)、路径47/60、轮次36/60、bbox50/60、raw/token 0/60，60/60至少一调用原始文本不同；重叠12张总体8/12、局部6/12、联合4/12；对照旧§14.162 0.13两两重算总体82.5–92.5%、局部57.5–60%、联合52.5–57.5%，无证据新版BI off更稳定。BI on：D1 vs D2逆序12/12全维度一致；本轮D1与§14.164 D1同12张raw/token/synthesis等15项12/12一致（`cross_14164_d1.json`）。未对D1全60图做第二次重复 |
| AB-2 | 确定性后端偏移与定位弱点 | **推理后端稳定性问题** | **仍待处理（60图已量化）** | D1 vs A：总体48 vs53（-8.3pp）、局部37 vs37（12张下降未在60持续）、both 33 vs36、全部编辑bbox/mask/hit .3906/.3376/.5 vs .4608/.4023/.6111、Tampered-only bbox/hit .703/.9 vs .754/1.0；D1 12张子集10/12、local6/12、both6/12、bbox/mask/hit .1423/.1318/.4与§14.164 D1-D4逐项相同；D1/D2固定偏移样本41587/62b0/51724edited/67476edited等。需决定是否接受固定偏移 |
| AB-3 | 截断/重复退化循环（2048预算） | **工程缺陷+模型生成** | **部分解决（保持）** | §14.165 格式重试/截断/重复/结构修复：A 5/4/4/0、C1 6/5/5/0、C2 7/7/7/0、D1 8/8/8/0、D2 2/2/2/0；budget_exhausted全0，protocol violations全0；模型退化重复倾向仍在，未改预算/采样/惩罚 |
| AB-4 | 格式/协议/校验工程缺陷（unclosed、normal契约、缺闭合裁决、重复parser、CSV键名） | **工程缺陷** | **已解决（保持）** | 252次会话0推理失败/0服务缓存异常；格式诊断/修复、解析去重路径正常；无结构修复内容改动；无协议违规；C/D/A全部正常完成records/traces/perf；遗留 metadata finalize 相对路径问题已修并记录在 `logs/metadata_repair_14165.json` |
| AB-5 | evidence_check 检查器误报（角色/条件/阈值/同区/逗号子句） | **工程缺陷** | **部分解决（原修复保持；AD-1同类残留仍存）** | §14.163指定修复保持：无新增大面积误报；但C1仍出现2个样本misattributed_value（SD15→pass_after_correction；mnw0814 initial+after failed但标签/synthesis不受影响）；A/C1/C2/D1另有misattributed_field/fabricated_value/structured_region_citation检查器发现（详见AE-2/AE-5）；AD-1待修 |
| AB-6 | 证据虚构/跨会话污染排除与语义漏检 | **模型自身证据判断问题**（工程隔离保持） | **仍待处理（未发现新增真实证据虚构/污染）** | 首prompt 60/60一致、D1/D2 prompt/input/evidence 12/12一致；A/C/D证据链内容37/60一致（差异来自模型选不同工具/路径，不是串会话）；语义/强候选采纳问题仍存（AE-4）；未新增语义检查 |
| AB-7 | 首次分歧近边界token机制 | **推理后端稳定性问题** | **部分解决（BI on消除；BI off机制保持）** | C1/C2首分歧turn1=45/turn2=13/turn3=2，call0=45/call1=12/call2=2/call3=1；D1/D2 0分歧；固定后端间偏移仍归AB-2/AD-3 |
| AB-8 | 正式评测候选/正式默认仍A | **评测治理/待复核** | **部分更新（仍不合并main、不切换默认）** | §14.165确认：正式科研评测继续A串行；D（BI on）唯一可复现加速候选（1.76×总墙钟/1.79×批墙钟）但有固定偏移需复核；C（BI off，3.81×/3.93×）只适合日常开发探索，不适合正式 |
| AA-1 | 60图性能/显存/评测限制与不具合并条件 | **评测治理/后端** | **部分更新（60图性能已测；仍不具替换正式默认并入main条件）** | 60图总墙钟A4473.090s、C均值1175.242s（C1 1149.319/C2 1201.165）、D1 2540.906s；C/D峰值显存约39.1–39.9GB、KV max59.4–75.3%、并发4、抢占0；BI on相对C总墙钟2.162×、decode内核约2.1–2.33×、synthesis2.005×；200/1000估算见plan §14.165 |
| AA-2 | B/C 总体/局部判断能力退化 | **推理后端稳定性问题** | **仍待处理（60图量化更新）** | C1/C2 overall50/48 vs A53；local41/43 vs A37（local accuracy高但P/R/F1更低：.7596/.5278/.6226 vs .8462/.6111/.7097）；D1 overall48 local37；C均值overall49；A总体/定位仍最好；需用户决定是否200图A-D验证 |
| AA-3 | 强专家响应被忽略/规则漂移（41587/026_bird等） | **模型自身证据判断问题** | **仍待处理（跨后端/运行复现）** | 充分证据未采纳0/3/2/1（A/C1/C2/D1）：C1 eb026/41587/eb081，C2 columbia sub04(双专家同区)/eb081，D1 41587；A无强候选漏采但7例已测未采纳均无强候选；稳定复现不等于修复 |
| AA-4 | 空间定位全18编辑图指标下降 | **模型+后端** | **仍待处理** | 60图全部编辑bbox/mask/hit A .4608/.4023/.6111、C1 .3627/.3077/.4444、C2 .3370/.2848/.3889、D1 .3906/.3376/.5；Tampered-only hit A1.0、C1.8、C2.7778、D1.9；Uncertain保留框原始均为空；需策略/后续评测决定 |
| AA-5 | 专家调用/LAST CHECK/重试截断/synthesis质量受后端影响 | **推理后端稳定性+工程** | **部分解决（BI on D 12张完全一致；60图行为仍受后端影响）** | BI on D1/D2路径/PIM/轮次/bbox/synthesis/证据状态12/12一致；BI off C1/C2路径47/60、轮次36/60、bbox50/60；C/D PIM总4/5/7/7、单专家3/4/6/4、LAST CHECK样本56/57/57/57/次数122/129/130/122、补测55/56/53/55；格式重试/截断5–8；Glide vvf skip A/D1/D2；C2 44747未测局部；报告字数337.6/326.2/337.8/336.7相近 |
| AA-6 | 报告引用/规则一致性缺陷 | **工程缺陷+模型判断** | **部分解决（AD-1同类残留与检查器其他FP仍在）** | AD-1同类misattributed_value 2唯一C1样本（0814 failed）；A/D1 misattributed_field（probe raw_metric角色误归(threshold/reliability)）、fabricated_value（阈值0.60/0.75未在token中识别）；C2 structured_region_citation 1条；均未改变最终标签；模型文本语义/强候选/方位问题仍待人工复核 |
| AA-7/AA-8 | 60图性能/显存/评测限制、报告评估与不具合并条件 | **评测治理/后端** | **仍待处理（等待复核；本轮不合main）** | 完成60图三组+D2逆序全量及分析；正式默认保持A；不合并main；不启动200图/策略迁移/SFT；等待用户复核再决定 |
| AD-1 | 残余证据检查器误报：逗号子句失去专家主语导致 `misattributed_value`（§14.164 C1 eb016 0.7992/0.75） | **工程缺陷** | **待处理（未修复；§14.165原签名未复现但同类仍复现）** | §14.165 misattributed_value共3条/2唯一C1样本（SD15 pass_after_correction；mnw0814 initial+after failed但标签/synthesis不受影响）；§14.164 eb016原签名0复现，eb016 edited 5组均pass。按要求本轮未修AD-1；后续需修CLAUSE_SPLIT主语继承/阈值比较并回归 |
| AD-2 | BI on 性能代价（decode/总墙钟2.3–2.6×）；4096形状未命中Ada tuned matmul表 | **推理后端稳定性/性能工程** | **仍待处理（60图量化）** | §14.165 BI on vs C：总墙钟2.162×、批墙钟2.1914×、decode单调用速率2.3088×、decode时间总和2.3275×、system generation/wall2.0956×、synthesis2.0053×；输出token仅1.0316×、调用/轮次/PIM/格式重试/重复/结构修复/并发/队列/prefill/TTFT基本不变；后续可评估保持可复现的内核优化 |
| AD-3 | BI 固定输出与A/B/C后端间差异 | **推理后端稳定性/行为差异** | **待复核（60图量化，12张跨实验复现）** | §14.165 D1 vs A总体48 vs53、local37 vs37、both33 vs36、bbox/mask/hit .3906/.3376/.5 vs .4608/.4023/.6111；D1/D2逆序12/12一致且与§14.164 D1 12/12一致；D1/D2固定偏移样本41587/62b0/51724edited/67476edited；需用户决定是否接受或开展200图配对 |
| AD-4 | D 固定输出 Glide `Uncertain/Tampered` 非法组合触发vvf/synthesis skipped | **模型自身证据判断问题** | **仍待处理（A/D1/D2复现）** | §14.165 A/D1/D2 Glide均Uncertain/Tampered→verdict_validation_failed/synthesis skipped（A/D1各59/60、D2 11/12），C1 Uncertain/Not tampered与C2 Uncertain/Uncertain均completed；模型组合问题非BI/格式缺陷 |
| AD-5 | FlashInfer cubin警告，显式FLASH_ATTN+greedy不受影响 | **环境依赖（已记录，不阻塞）** | **已确认/保持** | 沿用§14.164环境，C/D服务全部正常完成、无相关错误；未新增依赖 |

### AE.2 §14.165 新发现问题清单

| 新编号 | 问题 | 类别 | 状态/依据 | 后续建议 |
|---|---|---|---|---|
| AE-1 | C2 `autosplice__44747__authentic` 仅调用probe、未调用任何局部专家却给出 local=Not tampered，局部测量覆盖率59/60（1例未测仍计入local正确率） | **模型自身证据判断/覆盖策略问题** | 该样本真实执行顺序仅`probe`、模型3轮结案；LAST CHECK coverage_review提示`local_manipulation_without_trufor`但模型concluded_without_new_measurement；A/C1为Uncertain/Uncertain、D1 Uncertain/Not tampered，C2为Real/Not tampered；已单列覆盖率和已测正确率，不是解析丢失 | 后续可讨论是否要求深判局部结论必须有局部测量或明确“未测”标记；本轮保持策略不变 |
| AE-2 | 新版 vLLM 0.35 BI off 稳定性相对旧 §14.161/§14.162 未改善：C1/C2原始文本/token 0/60一致、标签/路径/bbox显著不一致 | **推理后端稳定性问题** | 详见AB-1/AB-7及 `analysis/stability_details.json`、`historical_reference.json`；旧§14.162按两两口径40图总体82.5–92.5%、局部57.5–60%、联合52.5–57.5%、路径82.5–90%、bbox80–82.5%，本轮重叠12张总体8/12、局部6/12、联合4/12、路径7/12、bbox8/12（版本/范围/重复次数差异已注明）；BI on完全一致 | 不将BI off用于正式科研评测；后续只在明确可接受波动时用于开发探索 |
| AE-3 | BI on 在60图上相对A存在稳定固定偏移（含正确→错误/弃权、局部定位下降），但D1/D2及跨§14.164可完全复现 | **推理后端稳定性问题** | D1 vs A overall 48 vs53、correct→abstain3/correct→error2/abstain→error1；D1/D2逆序12/12一致；D1 12张与§14.164 D1 15项12/12一致；固定偏移样本41587/62b0/51724edited/67476edited等 | 需用户复核是否接受；若推进，优先200图A vs D配对量化，不直接替换正式默认A |
| AE-4 | 强局部证据已测且证据充分但未采纳在多个后端/运行出现（0/3/2/1） | **模型自身证据判断问题（受后端轨迹影响）** | C1 eb026/41587/eb081；C2 columbia sub04(强候选+双专家同区)/eb081；D1 41587；A无强候选漏采但7例已测未采纳均无强候选；证据已测覆盖率保持，非解析/缓存丢失 | 后续单独评估强候选采纳规则/提示策略与人工复核；本轮不改策略 |
| AE-5 | 检查器其他类型误报/发现（非AD-1精确签名）：A/D1 misattributed_field（probe raw_metric角色误归(threshold/reliability)）、fabricated_value（0.60/0.75阈值未在token中识别）；C2 structured_region_citation 1条（修正后pass） | **工程缺陷** | 共A证据非pass会话2/发现4、C1 3/7、C2 1/1、D1 2/6；均未改变最终标签，除Glide vvf外synthesis completed；证据检查状态一致C1/C2 56/60、D1/D2 12/12 | 后续与AD-1一并梳理证据检查器白名单/阈值/主语绑定并加回归 |
| AE-6 | 运行器 finalize 相对路径bug使 group_meta/progress `records_n=0`（控制台 `[ROUND DONE]` 显示 records=0），实际records/traces/perf完整 | **工程缺陷（已修复/已记录）** | 已改 `scripts/run_14165_60.py` 使用`ROOT/out`；已从实际批次修复group_meta/progress计数（60/60/60/60/12，0失败）；原始日志保留，来源见 `logs/metadata_repair_14165.json`；分析/报告不受影响 | 后续运行器代码评审时保留修复；控制台旧日志仅作历史记录，不用于计数 |

### AE.3 本轮已完成/已解决项（按类别）

- **工程缺陷**：运行器finalize相对路径修复+元数据修复记录（AE-6）；252次会话0失败/0服务异常/0协议违规/0预算耗尽/0结构修复；格式诊断/重复检测/§14.163修复保持有效；分析脚本生成三张核心表+完整报告+逐图CSV/JSON+稳定性/性能/AD1/历史/差异案例；新增脚本`run_14165_60.py`、`analyze_14165_60.py`。
- **后端稳定性/性能**：BI on 60图D1与D2逆序12/12完全一致、跨§14.164 D1 12/12一致；BI off C1/C2 instability量化（60图+重叠12+旧§14.162两两参考）；BI on性能损失分解确认主因为decode内核（2.1–2.33×），非长度/路径/重试/调度；60图真实墙钟加速倍数C均值3.806×总墙钟/3.932×批墙钟、D1 1.760×/1.794×；200/1000估算与资源（显存39.1–39.9GB、KV max59.4–75.3%、Prefix命中~75.5–76.0%）。
- **模型/检查器问题记录（未改策略/未修检查器）**：AE-1未测局部结案；AE-4强证据未采纳；AE-5检查器其他FP；AD-1同类残留（C1两样本，0814 evidence_check failed但标签/synthesis不变）；Glide vvf跳过synthesis；模型局部FP/漏检等。
- **评测治理**：正式默认仍A，不合并main；D仅可复现加速候选需复核；C仅日常开发；200图建议有条件优先A vs D，本轮不启动。

### AE.4 仍待处理问题（按类别汇总）

- **工程缺陷**：AD-1同类`misattributed_value`残留误报（C1 SD15/0814）；AE-5 `misattributed_field`/`fabricated_value`/`structured_region_citation`检查器误报/过严；后续需统一修检查器并加回归；AB-3模型退化重复倾向仍在。
- **推理后端稳定性/性能**：BI off不可复现（AB-1/AE-2，C1/C2 60图+旧0.13参照）；BI on固定偏移与60图总体/定位下降（AB-2/AD-3/AE-3）；BI on decode内核2.16×总墙钟/2.1–2.33×decode开销（AD-2）；BI off/on间PIM/专家路径/synthesis耗时差异（AA-5）；后续可评估保持可复现的内核优化与更大样本验证。
- **模型自身证据判断**：AE-1未测局部结案；AE-4充分证据未采纳（41587/eb026/eb081/columbia sub04等）；Glide vvf/Uncertain/Tampered非法组合（AD-4）；水印/强候选/方位/独立synthesis语义漏检（AB-6/AA-3/AA-6）；局部FP/Tampered漏检与定位框漂移仍存；正式评测仍需人工复核与后续策略评估。
- **评测治理/待复核**：正式科研评测暂继续A；D可复现但需接受固定偏移；C不可正式；200图是否开展及范围（优先A vs D配对）待用户复核；§14.145–§14.155策略迁移、新200图泛化、SFT暂不启动；本轮不合并main、不切换正式默认。

### AE.5 后续安排（本轮仅记录/建议，不实施）

1. 优先处理/复核证据检查器残留误报（AD-1同类+AE-5），统一阈值/主语绑定/字段角色识别并补回归；在用户确认是否要求main零已知误报前不合并。
2. 若用户批准正式化加速候选，开展200图A vs D（BI on）配对验证以量化固定偏移/置信区间/数据集差异（可选C小样本稳定性复测，不做C全量多轮），再决定正式默认；保持A为当前正式默认。
3. 评估BI decode内核/配置优化（保持batch invariance与可复现性），目标缩小1.76×与3.81×之间的性能差距。
4. 策略/模型侧后续单独讨论：未测局部结案（AE-1）、强证据未采纳（AE-4）、Glide vvf/语义检查；暂不改鉴伪策略。
5. 仍保留：§14.145–§14.155有效策略整合、新200图独立泛化、SFT及消融后续路线，待用户复核后决定；不自动执行、不合main、不切默认。

## AF. §14.166 AD-1修复后原200图 A/C/D 深判完整对照问题清单（2026-12-22，实验分支 `codex/deep-inference-acceleration`，未合 main）

> 本轮完成 §14.166：AD-1 修复（commit `bb01f818`）→ 原 §14.142 固定200图 A/C/D 各200次完整深判（共600会话，0推理失败/0服务异常/0OOM）→ H1(§14.112)/H2(§14.142)/A/C/D五组与历史七组扩展分析。历史问题清单（A–AE）完整保留于上；本节仅追加本轮状态与新增问题，不删改历史项。实验目录 `sft_data/inference_acceleration_14166_20261221/`，报告 `analysis/EXPERIMENT_REPORT.md`。

### AF.1 本轮已完成/已解决项

- **AD-1修复（历史案例）**：`utils/evidence_ledger.py` 修复逗号/顿号子句专家主语更新、候选列表保护、括号解释性候选不缩窄范围、合法强档阈值比较（含未达/未及/不满足等）识别；新增 `tests/test_engineering_fixes_14166.py` 5项（含真实虚构/错误专家/错误候选/非法阈值反例）；`validate_14163_offline.py` 30/30 FP消除、0 unresolved；全量 `pytest -q` 1998 passed, 6 skipped, 2 warnings（72.61s）。§14.164 C1 eb016、§14.165 C1 MNW0814/SD15 等历史 trace 误报消除。
- **历史200图核对**：确认 H1(§14.112) 与 H2(§14.142) 实际使用同一锁定 `samples_200.json`（200/200 sample_id/顺序/真值一致；`base200_20261130_autonomous`为无关旧dev集）。H1/H2 原始 raw 统计保留，不重跑历史模型；H1无独立 natural_report_v3 synthesis/强候选审计字段（N/A），1条local=None按Uncertain弃权统一口径。
- **输入/缓存恢复**：main缺失的40 MNW+40 Columbia图和20 Columbia masks已从 git `fc30a6d8` 原样恢复（100文件，39MB）；PROBE缓存200/200与H2 probe_score精确一致；TruFor/PIM共享缓存200/200 key命中（权重/recipe校验见 `expert_cache/verification.json`）；A/C/D共享同一测量，仅模型推理/专家选择/裁决各自独立。
- **完整运行**：A(Transformers串行c1/per_sample/无Prefix Cache)/C(vLLM0.35 c4 BI off)/D(vLLM0.35 c4 BI on) 均200/200、0失败；A总墙钟15836.123s（批15832.631s/模型加载8.81s），C 3772.975s（冷37.06s/批3733.781s/4.197×总加速），D 7695.762s（冷50.077s/批7642.629s/2.058×总加速）。报告/进度/逐图/配对/行为/性能/案例已生成。
- **运维修复**：orchestrator 在A组首次 `git add -A` 因 `.gitignore` 的 `logs/` 失败（已存 staged 文件但未commit）；人工补丁 `.gitignore` 仅反忽略本轮实验 logs、`scripts/run_14166_all.py` 改 `git add -A -f`，手动提交A `9ffe9547`；C提交`9a13d393`连同A一起推送成功；D提交`372f24c7`因GnuTLS网络失败保留本地，最终文档提交时再次重试推送。未影响600会话运行。

### AF.2 新发现问题（按类别）

- **工程缺陷/检查器边界（AF-1，新，未在运行中修复）**：600会话证据检查非pass 16例（A6/C6/D4；failed A4/C4/D3，pass_after_correction A2/C2/D1；finding kinds含unsupported_rule_threshold、fabricated_value、misattributed_value、structured_region_citation、fabricated_expert_result；label_report_conflict finding=0，verdict_validation_failed=0，budget_exhausted=0）。多数为AD-1同类但不同措辞/字段口径的检查器误报：`该区域响应接近阈值（0.580）`、`平均响应均未达到强档（0.75）`、`局部TruFor分数低于阈值（0.4109）`、`未达到强同区可靠性（0.60）`、`PROBE工具返回极低AI生成概率（0.0001）`等；个别structured_region_citation为引用区域无结构化对齐。多数未改变最终标签但触发控制器纠错/失败重试。为保持A/C/D同一检查器版本未运行中修改；后续如要求零残余误报需单独补边界豁免并回归。
- **推理后端/性能（AF-2）**：①C(BI off)总加速4.20×/批4.24×且Prefix命中~76.45%，GPU均值97.89%、峰值显存40277MB、KV max63.6%、并发4/4、队列均值3.1ms、0抢占，但历史§14.162/§14.164/§14.165与本轮均确认不可复现（C1/C2 60图总体标签49/60、raw/token0/60；旧0.13三轮37.5%；固定请求BI off token27/150=18%；本轮C相对A/D有26例A=D≠C且与D共享21例C=D≠A），不能作正式权威。②D(BI on)2.06×，历史复现性100%（§14.164 12图4轮/§14.165 D2逆序12/12）但本轮A→D存在确定性固定输出偏移（27总体标签/74局部标签/26 bbox改变；113/115变化样本首调prompt一致call0即分歧），200图总体-1pp(p=.824,CI[-5.5,+3.5]pp)/局部-1.5pp(p=.804,CI[-9.5,+6.5]pp)不显著但CI含潜在下降，定位bbox .360→.332/hit .50→.45略低；本轮未对D200图重复验证自身重复。③D decode吞吐显著低于C（15.63 vs35.26 tok/s；BI数值固定代价），总墙钟约C 2.04×；峰值显存C/D约40.2GB高于A29.3GB，KV max D67.9%。④1000图缓存口径估算A21.98h/C5.20h/D10.63h；按实际测过专家子集加在线专家冷测量粗估A24.32h/C7.53h/D12.97h（§14.142专家冷测量200图1750.1s=2.43h/1000图，粗估非并发/硬件差异）。
- **模型自身证据判断（AF-3 强证据否决，核心）**：真编辑60中强候选存在A30/C32/D31/H2 31，强候选未采纳A6/C9/D8/H2 7（H1无审计字段）；TruFor高响应高可靠子集n=57真编辑31仅检出A24(77.4%)/D23/C21/H222；TruFor&PIM同区双专家高响应n=109真编辑50仅检出A33/D28/C28/H231。报告以“原图内容自然/无具体结构解释/水印非内容/无明显可见编辑”否决强证据（案例 autosplice__71618__edited、eb_gen_111_sawfish__edited、eb_gen_018_letter_style_real__edited、eb_gen_043_letter_style_painting__edited、columbia__nikond70_canonxt_sub_07__edited等），部分水印/自然解释可能符合既有规则，但整体显著压低真编辑召回。
- **模型自身证据判断（AF-4 局部弃权/准确率）**：A/C/D局部正确130/128/127(.650/.640/.635)，编辑Tampered35/29/30(/60,Recall.583/.483/.500)，未编辑FP10/13/8(/140)，编辑弃权6/15/12，未编辑局部弃权35/28/35(/140=25%/20%/25%)；历史固定双D_fixed_dual局部正确150、local acc .75、未编辑弃权12/140，故当前Agent局部准确率低于固定双主要因未编辑过度Uncertain与编辑召回不足，不是测量未覆盖（局部覆盖A/C/D 200/200=100%）。
- **模型自身证据判断（AF-5 定位）**：全部编辑60，A/C/D bbox IoU .360/.3355/.3320、mask IoU .3233/.2996/.2908、hit .500/.433/.450，低于H2 .3833/.3446/.5167；真Tampered定位bbox .6035/.6941/.6640、hit .8286/.8966/.9000；Uncertain保留检测框几乎不保留（有框n/Uncertain编辑n：A1/6、C0/15、D0/12；未编辑Uncertain保留框样本A3、C0、D0）；generated_base_edited local acc A.35/C.25/D.35、bbox .1138/.1338/.1704、hit .15/.15/.25，为定位最弱类别；real_base_edited bbox .483/.436/.413、hit .675/.575/.55。
- **模型自身证据判断（AF-6 PIM复核收益有限）**：PIM仅在TruFor后第三位调用（A22/C17/D18/H2 24/H1 134样本，均100% after_trufor），调用子集为困难/模糊样本，整体正确率A 54.5%/C47.1%/D72.2%/H2 37.5%；H2 pre/post仅2例局部改变（均为Real/Not tampered真实未编辑最终由Uncertain/其他→Not tampered，0例verdict改变）；A/C/D未导出pre/post字段，无法精确归因净挽回/误报，但调用子集未显示系统性漏检挽回。额外PIM调用未改善强候选采纳（强未采纳A6/C9/D8）。
- **模型自身证据判断（AF-7 难例与总体）**：A/C/D总体正确162/156/160，Real FP8/10/7(/80=10%/12.5%/8.75%)，Fake→Real14/17/18(/120=11.7%/14.2%/15%)，总体弃权16/17/15；EditBench overall23/24/26(/40=.575/.60/.65)、local19/16/16(.475/.40/.40)；AutoSplice overall30/29/26(.75/.725/.65)、local21/19/24(.525/.475/.60)；generated_base_edited overall12/12/14(/20=.60/.60/.70)、local7/5/7(.35/.25/.35)；纯生成overall49/49/50(/60=.817/.817/.833)、local34/39/35。独立synthesis完成A/C/D均200/200（100%），但内容语义一致性/证据引用一致性未自动判定（H1无独立synthesis N/A）。
- **评测治理/可比性（AF-8）**：①H1/H2旧硬件/旧Base/旧prompt（H1无独立synthesis）与当前A/C/D不可完全归因工程/后端；H2→A总体+6pp(p=.029)显著、H1→A+3pp(p=.286)不显著、局部/联合/空间均不显著。②200图样本量下配对CI较宽（总体±3.5-5.5pp、局部±6.5-9.5pp），不显著≠等价；C单次、D单次本轮均不能替代重复性验证。③历史七组 A_probe/B_trufor/C_pim 任务能力不同（单专家无总体或local）、B_trufor local为图级分数阈值口径非Agent裁决，字段N/A；历史耗时RTX4080 SUPER/fresh cache与当前RTX4090/共享缓存分开。④H1/H2 per-image旧导出缺强候选审计/重复退化字段（N/A）；H1 1条local=None已统一记Uncertain；缓存TruFor/PIM与H2 per_image数值有微小量化差（TruFor≤3.2e-4/PIM≤3.1e-5），A/C/D共享完全相同缓存。⑤未跟踪的`dataset/benchmark200_v2_preview.zip`未使用未改动；未合并main、未切换正式默认、未迁入§14.145–§14.155、未做新200图/SFT。

### AF.3 建议（待用户复核，不自动执行）

- 正式科研评测默认保持 **A**；若接受D相对A固定输出偏移（且声明为不同后端变体），D（强制BI on、2.06×加速、历史可复现）可作为可复现vLLM候选；C仅限日常开发探索/筛选，不作正式权威。
- §14.163工程修复+AD-1：建议带已知残余检查器措辞误报说明合并main，或先补修阈值措辞边界使证据检查零残余后再合；vLLM后端若要合main，仅以可选、默认关闭、强制BI on形式，不替换A正式默认。
- 策略优化优先：局部强证据采纳/融合（避免肉眼/自然外观/水印轻率否决）＞未编辑局部弃权校准（对齐固定双低弃权但要区分真实不确定）＞定位/bbox与Uncertain保留框＞PIM复核门控/价值＞generated_base_edited/EditBench/AutoSplice难例；并修复残余检查器FP与synthesis语义核查。
- 后续需按用户复核决定：是否扩更多样本/重复D全量验证等价边界、是否接受D作为正式加速后端、是否开展§14.145–§14.155策略迁移/新200图独立泛化/SFT；本轮均未做。

## AG. §14.167 推理加速与 AD-1 修复合入 main 及正式推理运行配置（2026-12-22，main）

> 本节记录合并与正式配置状态，保留 A–AF 完整历史清单不变。

### AG.1 本轮完成项

- **合并**：`codex/deep-inference-acceleration@a27f8a11` 已 `--no-ff` 合入 main（合并提交 `e1ce50c5`），保留原实验分支（本地/远端）；冲突仅 `claude_operation_log.md`，已合并 main 回填记录与分支 §14.160–§14.166 记录。
- **正式运行配置**：新增 `deep_serial_a`（A）、`deep_vllm_c`（C）、`deep_vllm_d`（D）profile、`scripts/run_deep_profile.py` 正式入口与 `docs/development/FORMAL_RUNTIME_CONFIG_14167.md`；保留 `default_serial`（原始串行默认）、`main.py` 单图默认入口与 `fast_batch_c6`（快判并发6批量）不变；未装 vLLM 环境仍可使用 A。C/D 使用 vLLM 0.35 隔离 env `/root/autodl-tmp/vllm_env_14164`、concurrency4、Prefix Cache 开、FLASH_ATTN，C `VLLM_BATCH_INVARIANT=0` / D `=1`。
- **AD-1 状态：已修复**（commit `bb01f818`，随合并进入 main）：连续候选 ID、阈值比较与实测值区分、括号内候选作用域、跨分句专家归属；`tests/test_engineering_fixes_14166.py` 5项及 §14.163 离线回归 30/30 通过；合入后相关测试 116 passed、全量 2005 passed/6 skipped/2 warnings（81.36s）。
- **§14.166 正式对照结果归档记录**：A 总体162/200、局部检出35/60、局部误报10/140；C 总体156/200、局部检出29/60、局部误报13/140、吞吐加速4.20×；D 总体160/200、局部检出30/60、局部误报8/140、吞吐加速2.06×。复用 §14.166 已跑结果，未重跑批量评测。

### AG.2 保留的已知问题

1. **不同推理后端逐图裁决差异**：A 与 D 有 27 张总体标签、74 张局部标签发生变化；BI 改善重复推理稳定性，但不保证与 Transformers 输出一致（固定输出偏移；历史 §14.164/§14.165 D 重复性证据与本轮逐图对比见 §AF/§AE）。
2. **加速配置下局部检出下降**：§14.166 200图局部检出 A 35/60、C 29/60、D 30/60（局部误报 A10/140、C13/140、D8/140）。
3. **深判行为与证据采纳瓶颈**：深判首调仍高度集中于 PROBE（PROBE/TruFor 首调 A189/11、C193/7、D194/6），PIM 主动调用率较低（A22/C17/D18，均第三位 after_trufor），局部强证据采纳仍有改善空间（真编辑强候选未采纳 A6/C9/D8/H2 7；TruFor高响应高可靠子集真编辑31仅检出A24/D23/C21/H2=22）。
4. **保留的历史观察项**：§AF-1 检查器阈值措辞/字段口径残余误报（§14.166 A/C/D 证据非 pass 6/6/4，多数未改最终标签）；与 AD-1 已修复子句绑定项区分保留；D 自身重复性依赖历史 §14.164/§14.165（本轮未重复D全量）；H1/H2跨硬件/旧配置不可全归因工程修复；独立synthesis语义核查/未编辑局部高弃权/定位等问题见 §AF。

### AG.3 后续计划（仅记录，不执行）

复盘 §14.145–§14.155 深判策略实验；优化自主调查与局部证据融合；新 200 图跨领域评测；冻结 SFT Base；开展 SFT 和千图横向评测。


## AH. §14.169 最终标签一致性与预算分配修复（2026-12-22，分支 `codex/deep-final-validation-budget`，未合 main）

> 本轮单独迁移 §14.154 最终标签一致性/预算修复，保留 main AD-1、§14.163/14.164 格式修复、证据引用检查、独立 synthesis 与 A/C/D 配置；未迁移独立调查状态/阶段分离/空间证据/首调/局部证据融合，未调专家阈值/提示词/权重/解码，未 SFT/新200图/合 main。

### AH.1 本轮已解决/已验证问题
- **标签冲突优先与反馈合并**：正式 verdict 的 `local_manipulation=Tampered ⇒ 总体verdict=Fake` 校验独立于 LAST CHECK 开关与证据状态去重，在 LAST CHECK/覆盖复核投递前优先处理；同轮其他结案反馈合并一次投递（避免重复消耗轮次）；普通预算余量内修正轮拒绝工具调用。
- **预算耗尽/强制结案额外 final-only**：普通轮次耗尽或强制结案冲突时，提供唯一一次 final-only 修正（只接受正式 verdict、禁工具、不重开调查、不增普通上限）；失败保留原/修正输出并记录 `verdict_validation_failed`/failure_reason；控制器不改标签。
- **审计**：`local_downgrade_audit`、`turn_accounting`（普通/强制结案/额外最终修正/总轮次）、`corrected_calls_requested/executed`、`extra_final_only` before/after 已写入记录，且只作记录。
- **验证**：`tests/test_final_validation_budget_14169.py` 11项 + 相关73项 + 全量 `pytest -q` 2017 passed/6 skipped；已有 §14.141 full60 + §14.166 A/C/D 200共660记录离线回放 0冲突/0误触发/全部pass/0额外轮。阶段1真实 A0/A1 3/3正常合法无冲突；阶段2原16 A0/A1 质量/行为完全一致、16/16 raw/synthesis逐字节一致；阶段3 D0/D1 60图正式D配置（vLLM0.35 c4 PrefixCache开 BI开）D1 相对 D0：校验失败1→0、synthesis59→60、总体正确48→49、总体弃权7→6，唯一真实冲突样本 Glide 使用额外final-only 1次并成功挽回，局部降级0，其余59/60 raw/synthesis一致。

### AH.2 残留问题与边界（编号 AH-1..AH-5）
| 编号 | 问题 | 类别 | 状态/依据 | 后续 |
|---|---|---|---|---|
| AH-1 | 逻辑一致性修复不等于局部事实正确：D1 Glide（真值Fake/Not tampered）由 Uncertain/Tampered→Fake/Tampered，总体判对但局部仍误报；局部证据校准仍依赖模型解读/SFT | 模型自身证据判断 + 一致性门禁边界 | 本轮 D60 唯一变化案例；局部无降级/保留原局部标签 | 后续策略/SFT 按 §14.168 路径处理；一致性门禁不替代证据判断 |
| AH-2 | 真实冲突频率低，额外final-only真实机会有限：阶段1/2真实0冲突，阶段3 D0 1/60（D1 1次额外轮）；更多路径靠单测与历史旧输出回放 | 评测覆盖边界 | 阶段1/2/3记录；单测覆盖末轮/强制结案/额外轮失败/工具拒绝/降级审计 | 后续更大批量/难例继续监控触发率、失败率、时间成本 |
| AH-3 | 历史旧输出离线回放为 scripted/mock 非真实推理；回放中历史输出含 fabricated evidence 在turn6后触发证据检查重写，故 extra_final_only 在回放未实际触发；回放 synthesis 因 client 接口不可用失败 | 离线验证边界 | `stage1_three_samples/replay_*`；真实阶段3额外轮已触发1次 | 将离线回放仅用于 validation 路径验证，不外推 synthesis/真实模型行为 |
| AH-4 | 额外 final-only 时间成本：真实触发1次27.979s（约D1组墙钟1.10%）；无冲突的正常样本无额外成本 | 性能/成本 | 阶段3 `analysis/summary.json`；D0/D1墙钟差+10.397s，吞吐/延迟基本一致 | 可接受；后续若冲突率高需监控成本 |
| AH-5 | 局部降级审计为离线启发式分类（`downgrade_merely_to_clear_conflict`/`reasonable_rejudgment`/`unclear`），不阻止模型有理由重判；本轮实际0降级 | 审计/模型校准边界 | 单测覆盖错误降级与合理重判；真实运行无降级 | 保持审计只记录；不要用规则强行禁止模型合理重判 |
| AH-6 | 根目录文档布局测试原不允许 §14.168 已交付 `DEEP_STRATEGY_REVIEW.md`；本轮将其加入 `tests/test_doc_layout.py` 允许列表以恢复全量pytest绿灯 | 工程维护 | full pytest 2017 passed/6 skipped | 记录维护变更，无运行时影响 |

### AH.3 合并建议
- 建议合并进 main（待用户复核）：修复为隔离工程改动，真实冲突案例有明确收益（1/1挽回），正常合法路径零回归（阶段2 16/16逐字节一致、阶段3 59/60一致、660离线0误触发），无局部无依据降级；完整测试通过；仅保留额外final-only在真实冲突时的27.979s成本。若确认合并，请仅合入本分支 §14.169 代码/测试/报告，不合历史 `codex/deep-investigation-state` 策略分支。


### AH.4 §14.169 合入 main 记录（2026-12-22）
- `codex/deep-final-validation-budget @ 97428706` 已合并到 main（merge commit `6f293dee`），分支保留；复用 §14.169 验证，合并后复核相关测试 42 passed、全量 2017 passed/6 skipped/2 warnings/84.98s（无新评测）。
- 保留问题：Glide 冲突样本（真值 Fake/Not tampered）修复后总体 Fake 正确、局部仍 Tampered 误报；逻辑一致性门禁不代表局部事实校准，留待后续证据采纳优化/SFT。

## AI. §14.170 独立调查状态只读迁移、Uncertain 原因细分与空间证据事实审计（2026-12-22，分支 `codex/deep-investigation-audit`，未合 main）

> 本轮只读审计，未改模型/工具/裁决，审计字段不进入 prompt/控制器决策；基于 D1 60 + A 200 + §14.155 历史8焦点样本离线验证；未 GPU/新评测/SFT。

### AI.1 本轮已验证
- 两目标状态（overall_truth/local_editing）按真实对话顺序恢复，4可观测状态 + `evidence_sufficiency=unknown` 分离；10原因码+5上层类别+细分亚原因；空间角色/候选归属/请求区测量/bbox关系/语义扩展/强候选未采纳/双非强/疑似区域错位均为 `audit_only`。
- 回放一致性 0 差异，audit_notes=0，conversation 无审计字段，PIM reliability 无伪造；离线成本 ~7ms/图，审计体积约 +140KB/图（+41%原 record，D1+A 合计 36.6MB，未来建议紧凑存储）；专项8 passed、全量 pytest 2025 passed/6 skipped（基线2017+新增8）。
- 核心规模：D1/A 总体正确 49/60、162/200，局部 37/60、130/200；首调 TruFor 的 15/260 全部从未测 PROBE 即结案（D1 1 FP，历史 9e37 双错）；局部弃权 17/60、41/200 全为模型主动且已测量，剩余 PIM 可用 13/17、28/41；未编辑局部弃权 12/42、35/140；过度保守疑似 10/17、31/41；实际 PIM 调用仅 7/60、22/200（共享缓存双专家齐备却非实际调用）；未调用真编辑缓存命中 63/70（仅潜在）；当前空间 finding 41（疑点36/fact3/explained2，无 clear_fact_error），历史补充10 finding 验证混引能力。

### AI.2 保留问题清单（按影响样本/效果/成本，完整见 REPORT §8）
- **A 确定性工程**：A1 first_tool=TruFor 跳过 PROBE 导致 15/260 全局未测结案（高效果/低成本，优先）；A2 审计字段体积重复 +140KB/图；A3 41/58局部弃权仍留 PIM 可用未调用；A4 格式重试30图最终全恢复；A5 系统执行异常发生2图但导致弃权0（保持审计只记录）。
- **B Prompt/证据投递**：B1 局部弃权过度保守/存在性混淆（58弃权、41保守、47未编辑；高影响）；B2 PIM 定向复核（29实际调用 unresolved20/repeated7/found1/newFP1；未调用真编辑缓存命中63/70；需反事实与门槛）；B3 强候选未采纳32（watermark15/natural6/other6/generative3/vague2；仅2命中真值mask；11真编辑未采纳）；B4 空间引用混用（请求区≠独立候选、双非强同区、疑似区错位；当前41 finding、历史026/67476/9e37）；B5 总体PROBE中档/视觉冲突总体弃权22。
- **C SFT**：C1 局部无证据仍Uncertain/拒绝结案校准；C2 强证据采纳/排除不稳定（局部FP13、强未采纳32）；C3 PIM高响应误用（Glide FP、PIM强候选0/5采纳A）。
- **D 专家能力**：D1 TruFor生成纹理/水印/自然热区FP（局部FP13）；D2 真编辑定位命中83.3%但最终定位仅50%；D3 PROBE中档/整体FP。
- **E 合理不确定性（保留）**：E1 真歧义局部（高响应中等可靠性/自然边界）保留Uncertain；E2 总体PROBE中间档/冲突保留Uncertain，不可一刀切压成确定标签。

### AI.3 后续（仅记录/不实施）
按 REPORT §9 排序：首调/全局测量门禁 → 可见调查状态/结案依据（prompt 先行、再 SFT）→ PIM定向自主复核（带反事实）→ 空间引用可见事实 → SFT难例/专家校准。模型可见状态设计（白名单紧凑状态块、默认关闭、A/B评测、不注入真值/原始审计JSON）见 REPORT §10；本轮未实现。

## AJ. §14.171 数据准备与 §14.170 审计归因修复（2026-12-22，分支 `codex/deep-investigation-audit`，未合 main）

### AJ.1 数据集准备与库存（当前持有子集，不代表官方全量）
- SHA256SUMS 5 zip 全部通过；pilot50.zip SHA256 符合；解压后 `/root/autodl-tmp` 可用约26G（88%），新增数据/上传zip/校验文件/pilot50 已加入 `.gitignore`（不跟踪）。
- 新增库存：FakeFlickr 1000独立source/3000基础图/6000编辑图/23 TAR/3000掩码/6000配对；DocTamper LMDB Testing30000+SCD18000+FCD2000=50000图-掩码对；OpenForensics Val 7308图/15345人脸标注（Fake10563,Real4782; 7299图含Fake,9仅Real）；CORD Parquet100图无掩码无真值（仅观察）；COVERAGE 100对TIFF(200图)+300掩码+4 MAT；pilot50 50图(46计分+4 CORD观察)31掩码, 2×25批。完整清单见 `sft_data/pilot50_cross_domain_14171_20261222/DATASET_INVENTORY.md`。
- 未抽取正式新200图；原始数据保留原格式/压缩包不删不改。

### AJ.2 审计归因修复
- 修复常规状态提示含“结案前检查”被误判 `closing_gap_feedback` 导致普通专家被动归因；修复 PIM role 与普通 trigger 口径不一致；区分常规状态/证据解释提示/LAST CHECK/标签一致性/格式/工具失败/不可用/重复/真实 closing_gap；请求区分 executed/failed/unexecuted/duplicate_skipped/unavailable；忽略 planning/reasoning 内说明性 call 标签。
- D1/A 重新统计：first/pre-autonomous/last_check/post-autonomous/correction/unknown D1 60/1/60/2/0/0、A 200/4/198/9/0/0；closing_gap误判123/411→0；PIM roles D1 passive5/post_verdict2，A passive12/proactive1/post_verdict9；旧报告“主动补测0”矛盾消除。专项12 passed；未改模型行为/策略/阈值。

## AK. §14.171 pilot50 跨域五组泛化摸底（2026-12-22，分支 `codex/deep-investigation-audit`，未合 main）

> 本轮保持鉴伪策略/提示词/专家阈值/模型权重/控制器逻辑不变；50图匿名推理（46计分+4 CORD观察），A/B/C/D/E顺序完成，0运行失败；主指标分母46、编辑图分母31，样本量小，结论仅作方向性。

### AK.1 主要实测结果
- **总体（46）**：A Acc .413/BA .625/Fake R .250；D Acc .565/BA .722/Fake R .444；E Acc .500/BA .644/Fake R .389；三组 Real FP 0/10（E 1弃权）、Fake F1 .400/.615/.560；始终判Fake基线 Acc .783（三组均低于基线），D快判综合最佳且比E快2.10×、显存36.4 vs 49.1GB。
- **局部（46）**：B Acc .587/P .875/R .452/F1 .596（编辑检出14/31、未编辑FP2/15）；E Acc .457/P1.0/R .258/F1 .410（编辑检出8/31、未编辑FP0/15、弃权10）；E局部精确但漏检/弃权多。
- **定位（31编辑）**：B/C hit21/31(.677)，E hit8/31(.258)（非空8张IoU/.覆盖 .666/.811）；mask_kind text B3/C4/E0，face_region B7/C7/E4，forged B4/C4/E2，request B7/C6/E2。PIM未编辑高响应0.5/0.9阈值=15/15、8/15，不可独立裁决。
- **专项**：FF G flux_1_dev PROBE 0/3 vs sd3.5 2/2；COVERAGE刚性缩放/平移专家强响应被E采纳，旋转/自由/复合失败或弃权；OpenForensics B8/8检出、E仅4/8（强证据被自然外观覆盖）；DocTamper B1/8、E/D0/8；CORD 4/4隐私打码引发B 3/4强Tampered、PIM4/4≈.996，E仅2/4提及隐私且仍把099/082判Tampered。
- **错误/证据采纳**：E实际投递强候选10图采纳6未采纳4；已投递命中8图未空间采纳8；E首verdict早于局部测量46/46（D45/46），LAST CHECK补测52次（50 TruFor+2 PIM）；E未调用PIM潜在命中21/30编辑图、D18/24；总体Uncertain8/局部10均主动、系统失败0；局部worth6/reasonable2/strong_evidence_not_adopted2；E总体vsA挽回5/引入0，D挽回7/引入0，E局部vsB挽回3/引入2。

### AK.2 问题清单 A–E 与优先级
| 编号 | 类别 | 问题 | 证据/分母 | 优先级 | 后续（仅建议，不本轮实施） |
|---|---|---|---|---|---|
| AK-A1 | 工程/调查时机 | 首 verdict 早于局部测量，依赖 LAST CHECK 补测 | E46/46、D45/46；E补测52次、轮次4.82、成本2.1× | 高 | 首 verdict 前最少局部测量时机约束或更早补测；保留模型自主权 |
| AK-A2 | 工程/证据投递 | 强候选空间采纳不足/已投递命中未落地 | 强候选10图采纳6未4；命中8图未空间采纳；空间finding E15/D23 | 高 | 窄化强候选冲突解释/采纳检验，审计回放对照，避免宽规则放大FP |
| AK-A3 | 工程/PIM | PIM潜在覆盖高但误响应高；补测命中低 | E潜在21/30、D18/24；D调用14命中2、E调用2命中0；C未编辑0.5阈值15/15 | 中高 | PIM价值门控/定向触发，避免无条件调用 |
| AK-B1 | 提示/证据组织 | MLLM以“自然外观”覆盖TruFor强证据 | OpenForensics E4/8；6fb强候选.918/.844仍判Real | 高 | 强化强候选优先级与具体结构反证要求（prompt/证据组织优先） |
| AK-B2 | 提示/合理性 | 局部Uncertain过度保守/原因集中 | 局部Uncertain10；worth6、strong未采纳2、conservative2 | 高 | 弃权校准，区分真不足与强证据未采纳 |
| AK-C1 | 模型/SFT | 跨域证据采纳、报告具体引用、隐私打码识别不一致 | OF4失败；DocTamper E提文字但0/8；CORD E仅2/4提隐私 | 中（SFT后续） | 先修控制器/提示并扩大跨域轨迹，不本轮SFT |
| AK-D1 | 专家能力 | DocTamper小文字/数字编辑不可用 | B1/8、C hit4/8、E/D0/8 | 高 | 文档/小文字专家或高分辨率裁剪+OCR/版式一致性 |
| AK-D2 | 专家能力 | 复制移动非刚性/复合变换响应弱或偏移 | COVERAGE T5 E2/5；89/17/87失败或弃权 | 中高 | 复制源-目标匹配/多尺度 copy-move 专家 |
| AK-D3 | 专家能力 | PROBE生成器偏置/真实底图编辑失效 | G flux0/3；T组 A3/26 | 中 | 跨生成器校准/不单独用PROBE决定总体Real |
| AK-D4 | 专家能力 | 人脸专门专家边际收益低于采纳修复 | OF B8/8定位7/8，E失败多为不采纳 | 中低（条件性） | 仅在逐脸判定需求时加人脸检测/对齐/区域提示 |
| AK-E1 | 策略/类别边界 | 隐私打码/遮挡被判篡改 | CORD 4/4可见打码；B3/4强Tampered、PIM4/4高响应；E099/082 Tampered | 中 | 增加隐私遮挡类别/规则，报告显式解释，不计主指标 |

### AK.3 限制与待复核
- pilot50为新增数据集剩余池独立抽取的小样本，非官方全量；各数据集n=8–20，单图变化可致数个百分点波动；未做重复运行方差估计。
- 掩码语义不同（request/face_region/forged/text），定位按既有bbox-mask IoU口径；OpenForensics fake/real人脸高响应由标注bbox近似；E vLLM峰值49.1GB接近48GB卡上限，正式更大批量需重评显存/并发。
- 本轮未接入新专家、未SFT、未使用正式新200、未合并main；依据七问结论：下一轮优先局部证据采纳 > 合理弃权 > 调查时机/PIM门控 > 专家能力（文档>复制移动>人脸）> SFT。等待用户复核。

## AL. §14.172 CAT-Net 独立部署与 Pilot50 对照（2026-12-22，分支 `codex/deep-investigation-audit`，未合 main）

> CAT-Net（官方 IJCV `CAT_full_v2.pth.tar`，RGB+DCT 双流/真实 JPEG DCT+qtable，不重编码）作为独立第三位局部专家在 §14.171 Pilot50 上离线对照 TruFor/PIM；不接入 Agent、不改现有专家/策略/权重、不 SFT、不合 main。主指标46张（编辑31/未编辑15），CORD4仅观察。

### AL.1 主要结果
- **总体（阈值0.5）**：编辑 hit TruFor 21/31(67.7%)、PIM 21/31(67.7%)、CAT 10/31(32.3%)；macro像素IoU/F1：TruFor .339/.399、PIM .217/.284、CAT .224/.242；micro F1：.504/.414/.310；bbox IoU：.377/.350/.637；未编辑any-high：TruFor 15/15、PIM 15/15、CAT 5/15（高响应面积4.0%/6.8%/0.4%，峰值均值.900/.873/.341）。CAT阈值0.5/0.75/0.9 hit 10/9/9，未编辑any-high 5/3/1。
- **分数据集**：CAT vs TruFor/PIM编辑hit：COVERAGE 3/5 vs 4/5/4/5；DocTamper 1/8 vs 3/8/4/8；FakeFlickr 0/10 vs 7/10/6/10；OpenForensics 6/8 vs 7/8/7/8。CAT像素F1：COVERAGE .549（>TruFor .523/PIM .370）、OF .582（>PIM .573<TruFor .898）、FakeFlickr0、DocTamper .014。
- **互补性（编辑31，bbox IoU≥0.1）**：现有TruFor∪PIM hit 23/31=74.2%，加入CAT 24/31=77.4%（仅+1张/+3.2pp，OpenForensics 49e74a2806为TruFor/PIM均漏检而CAT命中，像素IoU .926/F1 .961；OF 7→8/8，其余无新增）。现有至少一位命中而CAT漏检14张（其中TruFor+PIM均命中而CAT漏10张）；三者均命中9；三者均失败7（FakeFlickr3+DocTamper Testing4）。命中组合 BC-10/B--2/-C-2/--K1。
- **未编辑误响应**：图像级CAT独有any-high 0/15（因TruFor/PIM已全部15/15高响应）；像素级CAT在5张未编辑图有现有并集外新增高响应像素（FakeFlickr R 1558753996/2313598755、G 516360813，COVERAGE R 24/91），平均新增FP面积.37%，最大COVERAGE R24 4.67%（峰值.925）；0.75/0.9时新增3/1张、最大4.15%/0.42%。CAT不是零误报。
- **专项**：FakeFlickr request 0/10，CAT不响应生成式局部编辑，不能区分G vs E/T；COVERAGE CAT对45/30/87像素IoU/F1 .800/.889、.858/.923、.871/.931，forged响应占比.827-.871，但旋转89/自由17无响应，原图24/91有误响应；OpenForensics 6/8，49e独有命中，漏3df/ff59，6fb bbox近全图、b84e像素IoU .012；DocTamper仅SCD_618命中（已B/P也命中）无新增，其余7无响应；CORD 4/4在0.5有高响应（.5%-4.1%面积，峰值.698-1.0），0.9仅099/082强保留，候选位置对应顶部/底部打码区，不能区分隐私打码与篡改。
- **成本**：CAT权重915.5MB/总墙钟44.4s/单图摊销.887s/推理均值.718s/P50.524s/P95 1.959s/吞吐4056.7图/h；官方CUDNN.BENCHMARK=true下nvidia-smi峰值26706MB、torch峰值alloc 27350MB/reserved27898MB；TruFor 281.5MB/31.1s/.623s/7.5GB；PIM 667.5MB/15.5s/.310s/1.7GB（复用于§14.171缓存）。
- **Agent对照**：§14.171 E深判局部TP8/31、FP0/15、弃权10、定位hit8/31(25.8%)；B TruFor定位hit21/31、决策TP14/FP2；D无局部。CAT仅提升离线上限1张；不接入则不产生Agent收益。

### AL.2 问题与结论（明确回答）
1. **是否值得作为第四位专家接入？** 暂不宜作为通用第四专家接入 Agent：召回10/31低于TruFor/PIM 21/31，仅+1增量命中，FakeFlickr0/10、DocTamper1/8，且权重/显存/耗时更高、无图级分数；接入机会成本高。
2. **通用还是特定场景复核？** 适合特定场景的高精度复核/补充候选（传统JPEG压缩痕迹/部分复制移动目标区、部分人脸局部边界），不适合通用局部专家；需场景门控+阈值+原图误响应检查，勿作为默认调用。
3. **文档和人脸是否仍需专用专家？** 文档：明确需要（CAT1/8且无新恢复；小文字/数字仍需专用文档专家/OCR版式校验）。人脸：CAT可补（49e独有、若干高像素IoU），但漏2/8且不如TruFor（7/8,F1 .898），专用人脸专家值得在后续FFHQ-FM GAN/Diffusion数据继续验证，优先级文档>人脸。

### AL.3 限制/边界
- 小样本（46主指标，各数据集8-20张，CORD4无GT）；CAT无官方图级分数/阈值，0.5/0.75/0.9为诊断阈值，不将peak当分类概率；定位按bbox IoU≥0.1口径、像素指标按原图H×W；无重复seed/方差估计。
- 官方Google Drive在本实例不可达，权重由用户上传到 `/root/autodl-tmp/third_party/CAT-Net/output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar`（SHA-256 f82aaafd…865989，epoch196）；未使用其他来源权重；raw float npy/workbench zip 本地保存不入 Git。
- 本轮停止于独立对照；未接入Agent、未改策略权重、未SFT、未合并main；等待复核及后续 AIForge-Doc v2 / FFHQ-FM 专项。


## AM. §14.173 统一标准输入、新30六组与完整80对照（2026-12-23，分支 `codex/deep-investigation-audit`，未合 main）

> 统一最大长边2048/最大像素2,359,296/JPEG-q95后，新30图全部六组成功（无OOM）；原50结果复用不重推理；主指标80并集76张（R25/G5/T41/E5；Real25/Fake51；局部Tampered46/Not30），CORD4仅观察。本轮未接新专家、未改策略/提示词/阈值/权重、未SFT、未跑260/2000、未合main。

### AM.1 主要实测结果
- **OOM与预处理**：旧未标准化14/30超限，B TruFor batch1 4/15缺失npz报OOM；统一标准输入后实际最大长边1904/最大像素2,359,158，预验证4张 TruFor（12.26s、峰值7618MB）与CAT（9.51s、加载1.58s、0.49-2.56s/图、峰值27138MB）4/4通过；A→B→C→F→D→E全部30/30、0fail、0OOM；D新30峰值41499MB、E新30峰值49091MB（接近48GB卡上限）。14张超限图重建 (AIForge4+GAN10)，16张字节一致复用；PROBE缩放前后均值|Δ| .0618/最大 .3158，13降1升，ACA .6269/Fake→.3110/Real跨阈值（少判对1张）；未缩放16张分数完全一致。
- **总体80（主指标76）**：A Acc46.1%/BA.598/Fake召回19.6%；D 56.6%/.666/37.2%（弃权4、Real正确24/25）；E 51.3%/.617/31.4%（弃权7、Real正确23/25）；Real FP均0，D/E均低于always_fake 67.1%。新30 A/D/E Acc53.3/56.7/53.3%，Fake召回6.7/20.0/13.3%；原50 41.3/56.5/50.0%，召回25.0/44.4/38.9%。
- **局部80（编辑46/未编辑30）**：B决策TP21/FP5、P.808/R.457/F1.583/Acc.605；E local TP9/FP0、编辑弃权12、未编辑弃权3、R.196/F1.327/Acc.474（新30 E local仅TP1/15、编辑弃权4、错误10；原50 TP8/31、弃权8）。专家定位阈值0.5：TruFor hit30/46、macro像素F1 .404、bbox IoU .346、未编辑any-high30/30（面积5.9%）；PIM hit30/46、F1 .297、bbox .307、未编辑30/30（12.0%）；CAT hit11/46、F1 .211、bbox .461、未编辑any-high12/30（0.49%，非零误报）。阈值0.5/0.75/0.9 hit：TruFor30/28/23、PIM30/23/15、CAT11/10/11。
- **分域**：document（20）总A/D/E 30/35/30%，B local F1 .476、E local TP0/14；DocTamper 8张所有人脸外专家/Agent几乎全灭（A/D/E 0/8；B TP1/8；hit TruFor3/PIM4/CAT1；E TP0、弃权2）；AIForge 12张局部B TP4/FP2、TruFor hit4/6但E TP0（编辑弃权2，xfund两对全败，wildreceipt/sroie有强TruFor响应但D/E不采纳，sroie两张真实图TruFor误报Tampered）。face（26）总38.5/61.5/53.8%，B local F1 .759、E local TP5/17/弃权5；OpenForensics B8/8、TruFor像素F1 .898但E仅4/8；FFHQ-GAN（10，全重缩放）A5/10、D/E 6/10、B TP2/5、E TP1/5（弃权2），TruFor3/5/PIM4/5/CAT0/5；FFHQ-Diffusion（8，未缩放）A5/8（仅9d6得Fake）、D/E仍4/8、B TP1/FP1、E TP0/4（未编辑弃权1），TruFor2/4/PIM4/4/CAT0/4。natural_image_edit（30）总63.3/66.7/63.3%；FakeFlickr E TP2/弃权5；COVERAGE E TP2/弃权1；R/G/T/E类总体Acc：R25 A/D/E 100/96/92、G5 40/40/40、T41 9.8/31.7/24.4、E5 80/80/80。
- **CAT互补**：35/46现有并集→36/46（仅+1，原50 OF f8a7288a50d142989b93；新30并集12→12无新增），三者均失败10/46；CAT权重915.5MB、峰值26-27GB、单图0.887-1.690s，不适合默认第四专家。
- **Agent行为/瓶颈**：D首调probe80/执行trufor68+pim16/调用164/自主17/retest0/格式重试24；E首调probe80/执行trufor80+pim5/调用165/LAST CHECK补测82/自主3/格式重试8/synthesis80/80；D/E 75/76首verdict早于局部测量。编辑46中专家hit35但E local TP9（27/35命中未转化）；`E_delivered_expert_hit_not_adopted=18`；强证据14张采纳6/未采纳8；未调用PIM的编辑 E 29/43、D 27/39 离线可命中；`expert_issue:high_response_but_localization_wrong=11`、`no_expert_detection=0`。D+E总体Uncertain11（全主动；D4/E7；reasonable3/worth8），E局部Uncertain15（编辑12/未编辑3；reasonable3/worth10/strong未采纳2）；FP0但局部过度保守明显。

### AM.2 残留问题清单（编号AM-1..AM-8）
- **AM-1（高，MLLM采纳/时序/路由）**：E 75/76先给首verdict后靠LAST CHECK补测；PIM只5/80调用但未调用编辑29/43可命中；强证据14仅采纳6；E投递命中未采纳18；27/35专家命中未转local TP。优先窄控制器/提示与离线回放修复（本轮不改）。
- **AM-2（高，文档专家能力）**：document总A/D/E 30/35/30%、E local TP0/14；DocTamper几乎全灭，AIForge仅TruFor局部4/6且xfund2对全败；文档专用专家/OCR版式校验必需，优先级最高。
- **AM-3（高，FFHQ GAN/Diffusion与人脸采纳）**：OpenForensics专家强但E只用4/8；GAN/Diffusion A几乎全Real、B局部2/5与1/4、E1/5与0/4，PIM/Diffusion 4/4 hit但Agent未调用。人脸专用专家值得在FFHQ-FM继续验证，且需注意GAN全组缩放预处理影响。
- **AM-4（中，过度弃权/低召回）**：局部Uncertain15（12编辑、3未编辑）全主动，其中worth_further_investigation10、strong_evidence_not_adopted2；full80 D/E准确率56.6/51.3低于always_fake67.1，precision1.0/FN高；需在保持FP0下校准弃权与强证据门槛。
- **AM-5（中，专家定位误差）**：`high_response_but_localization_wrong=11`，三者全漏10/46；DocTamper/FFHQ/部分xfund为主；像素/bbox定位精度CAT高于TruFor bbox但召回低，不能以高响应面积替代定位。
- **AM-6（中，预处理影响评估受限）**：14张resized全来自GAN10+AIForge xfund4，无同源未缩放对照，分层性能混杂域差异；重编码改变DCT/量化表，CAT resized hit0/7 vs未缩放1/8；PROBE对缩放敏感，ACA跨阈值。后续260/2000需保留resized标记/原图映射并做同源验证。
- **AM-7（中，CAT-Net接入性价比）**：全80 hit11/46、仅+1增量、成本高（权重915.5MB/峰值26-27GB/单图0.887-1.690s）且未编辑any-high12/30；仅场景门控复核，不默认接入Agent。
- **AM-8（低，交付/复现边界）**：原50未重编码而新30按新规范，跨队列混用需注明；workbench/标准数据zip/raw npy/cache按gitignore本地云端保留；E峰值49.1GB接近48GB上限，更大批量并发需先做显存/4张预验证，遇OOM先报告不降分辨率。

### AM.3 后续（仅记录/不实施）
- 先修MLLM采纳/首verdict时机/PIM价值门控（离线回放验证），再做文档专用专家/OCR与FFHQ-FM人脸专用验证；CAT场景门控复核；再以统一输入模块扩展260/2000图（预验证+断点续跑+OOM即停）；SFT待控制器与跨域数据稳定后再考虑；不合main。


## AN. §14.174 §14.170–§14.173 合并 main 与正式工程基线（2026-12-23，分支 `codex/deep-investigation-audit` → `main`）

> 本节结合 §14.170–§14.173 实测与逐图案例更新完整问题清单，并合并 AI–AM 中重复条目：旧 AM-1 拆分并入 AN-2/AN-3/AN-4/AN-5，AM-2/AM-3/AM-7 合并入 AN-6，AM-4 并入 AN-3，AM-5 并入 AN-1/AN-6，AM-6/AM-8 合并入 AN-8；历史编号与原始实验记录保留在本文档与 `plan.md` 中。本轮只登记问题，不开展策略修复、DTD、260/2000 或 SFT。

### AN.1 已解决的工程问题（本轮及合并基线）
- **超大图评测 OOM（§14.173）**：旧未标准化 eval30 的 14/30 超限图导致 TruFor batch1 4/15缺失npz（`TruForCUDAOutOfMemory`）；已通过 `utils/standard_eval_input.py` 统一标准输入（最大长边2048/最大像素2,359,296/仅缩小/LANCZOS/JPEG-q95 subsampling2/掩码最近邻）在数据准备阶段解决；新30六组 30/30、0fail、0OOM，4张 TruFor/CAT 预验证通过并复用；原始数据与旧结果保留。规范已写入 plan §14.174-2/§14.173，可用于后续260/2000。
- **只读独立调查状态与审计能力（§14.170）**：`state_machine/investigation_state.py`、`investigation_audit.py`、`abstention_reasons.py`、`spatial_evidence_audit.py` 已纳入正式工程基线；独立调查状态/目标/事件/工具测量状态、Uncertain 原因细分、强候选采纳/未采纳、PIM 实际/潜在价值、空间引用/候选归属/请求区域/跨专家一致性审计均在 final verdict 与独立 synthesis 之后生成，不进入 prompt、不改变动作/工具/结案/标签；§14.171 审计归因修复一并保留。控制器异常兜底只记录审计错误，不影响会话。
- **跨数据集评测工程化（§14.171）与 CAT-Net 独立评测（§14.172）**：匿名 manifest/离线 truth/掩码类型、PROBE/TruFor/PIM、Agent 快判/深判、缓存复用、分批/断点/进度、统计/报告/工作台脚本已参数化并纳入；CAT-Net 推理适配/响应图/定位/互补性/工作台代码与结论保留，未注册进 Agent 工具池，外部仓库/权重隔离，缺 CAT-Net 时正常系统入口不受影响。
- **批量记录口径与复用来源（§14.174）**：修复 `run_pilot50_experts_14171.py` 在存在预验证/续跑记录时截断 `records.jsonl` 的问题（此前 B batch1 `records.json` 15条但 `records.jsonl` 仅11条，4条预验证复用丢失）；新增 `utils/eval_batch_records.py` 统一 `records.json`/`records.jsonl`/manifest 顺序，复用记录保留 `record_reused` + `reuse_source`（`preflight/trufor_4`、`preflight/catnet_4`、`unstandardized_A_probe_14173`），`run_meta.json`/`batch_done.json`/`progress.txt` 统一 `n_new_inferred`/`n_reused`/`reused_sample_ids`；`scripts/run_perf_14156.py`（D/E Agent runner）同步在批次结束按 manifest 顺序写出一致 JSON/JSONL。历史 A/B/C/CAT 各批已回填（B batch1 与 CAT batch1 均15=11+4，A batch1/batch2 15=6+9/8+7，C 15=15+0），eval30/pilot50 的 D/E JSONL 已按 JSON/manifest 顺序对齐；专项与全量测试通过。
- **云端/ Git 边界（工程整理）**：原始数据集、模型权重、大型压缩包、raw float 响应 npy、workbench 目录/zip 通过 `.gitignore` 留云端不入 Git；实验报告、统计 CSV/JSON、records/traces、配置与脚本路径保留在 Git。尚无合并冲突或策略性改动。

### AN.2 当前仍存在的问题（合并去重，按证据与影响记录）
- **AN-1（高：跨专家空间包含关系表达不足）**：FFHQ 21781（`d65c4d2827e6735fec67`，FFHQ-FM-Diffusion）中 TruFor 三个原候选 c1 `[353,404,415,566]`、c2 `[264,495,330,624]`、c3 `[266,358,307,461]` 分别检测眼睛/嘴部等小区域，PIM 自有候选 c4 `[95,261,609,743]` 检测更大人脸区域。PIM 在 TruFor 三个原候选框内的平均响应分别为 **0.881、0.903、0.832**（高响应占比均100%，峰值0.929/0.922/0.882），但当前候选合并依赖 mask IoU≥0.20，未合并时 `same_region_support=false`、`dual_same_region_present=false`、spatial_relations=[]；模型最终判 Real/Not tampered，并将“未合并/未记录同区mask交叠”理解为此前区域没有复现异常（工具提示仅能写“不能写成同区共同支持”）。后续需保留现有 IoU 同时增加双向掩码覆盖率，区分同区重合、包含支持、部分支持、独立响应，分别投递实际测量事实与候选合并状态，避免把包含关系丢失为“无支持”。
- **AN-2（高：以未经证实的视觉解释否决强专家证据）**：WildReceipt b1fe 编辑 `7a272a2256dbb7023fdc`（AIForge-Doc-v2，`wildreceipt_b1feb…`）TruFor 图级 **0.9987**、区域响应 **0.885313**、同区可靠性 **0.906508**、像素 IoU **0.781**（像素F1 .877；B 判 Tampered 且候选命中）；SROIE 5753 编辑 `3c8f31eb3b9336ae10e0`（source `sroie_X51005757353(1)`）TruFor 图级 **0.9908**、区域响应 **0.88996**、同区可靠性 **0.673329**、像素 IoU **0.782**（像素F1 .878）。两张均触发 `candidate_exclusion`，模型仍分别以“打印收据的正常文字/印刷纹理/纸张折痕/印刷工艺或自然纹理”“正常商业收据文字、无任何具体结构能解释高响应”等**未经证实的视觉解释**排除强候选，最终 Deep 均判 Real/Not tampered（D 快判亦均 Real），缺少可验证的同区域反证；WildReceipt b1fe 的 B/C 离线其他专家命中亦未调用/未采纳（PIM hit 像素IoU .175；CAT hit 像素IoU .885可见但未接入 Agent）。这是当前最强的“证据采纳/反证门槛”失效案例。
- **AN-3（高：相似证据裁决/采纳/弃权标准不一致）**：FFHQ 39674 编辑 `26d2a7d1e34b48afe9fc`（FFHQ-FM-GAN surprised）区域响应 **0.933009**、可靠性 **0.59745**，低于现有强候选可靠性阈值（strong_candidate=false），但模型依据明确异常及缺乏具体反证正确判 Fake/Tampered（审计 `no_strong_candidate_but_final_tampered=true`、`final_tampered_without_cited_strong_candidate=true`）；对比 AN-2 两张收据（可靠性 .907/.673、强候选 true）反被“正常印刷/纹理”否决，说明模型证据采纳标准不稳定。合并旧 AM-4：全80 E 总体 Acc 51.3%（Fake召回31.4%、弃权7/76）低于 always_fake 67.1%，E 局部 TP9/FP0/编辑弃权12、F1 .327/Recall .196，局部 Uncertain 15 全在 E（编辑12、未编辑3；reasonable3/worth_further_investigation10/strong_evidence_not_adopted2），呈现“高精度但过度保守/弃权与强证据误否决并存”；需校准高可靠性采纳、合理反证与弃权判断，不能简单放宽或收紧单一阈值。
- **AN-4（高：调查过早结束、过度依赖 LAST CHECK）**：新增15张编辑图全部先首调 PROBE，随后尝试结案，再经控制器 LAST CHECK 补调 TruFor（15/15 的 TruFor 均由 LAST CHECK 推动，非模型自主首调/主动补调）；新增15张编辑中仅1张模型主动调用 PIM（FFHQ 21781 `d65c4d2827e6735fec67`，post_verdict_autonomous），另1张经复核调用 PIM（FFHQ 41624 `1a4ee05b9cc22fbf8fff`，last_check_retest）。全80 E 75/76 在首次局部测量前已产生首 verdict，E 共 82 次 LAST CHECK retest 请求（D 75/76、触发 fast_real_review_retest 67次），说明调查时序依赖控制器补救、自主调查不足；后续优先复用 §14.145–§14.155 已验证的调查阶段/时序设计，区分模型自主与控制器推动补测。
- **AN-5（高：PIM 复核机会遗漏）**：FFHQ 9442 `784c2b3d6420bf6a386a`（FFHQ-FM-GAN old）离线 PIM 像素 IoU **0.8494**/F1 .9186 且存在命中真值的强候选，但 E 实际只调用 TruFor（probe|trufor），未调用 PIM；FFHQ 40313 `21c4c985d98c2851e44f`（FFHQ-FM-Diffusion）PIM 离线命中像素 IoU **0.6203**/F1 .7656、TruFor 未命中，E 未调用 PIM；FFHQ 24564 `c5f20f1171d3afa380fa`（FFHQ-FM-GAN）PIM 离线命中像素 IoU **0.5121**/F1 .6773、TruFor 未命中，E 未调用 PIM。全80编辑46中 E 未调用 PIM 的编辑43张潜在命中29张（67.4%），D 未调用 PIM 的编辑39张潜在命中27张（69.2%）；E 实际调用 PIM 仅5/80（编辑3张、投递命中2），D 调用16/80（编辑7、命中2）。需区分离线潜在覆盖价值与实际调用收益并做价值门控/路由，不能因潜在命中率高无条件调用（PIM 未编辑 any-high 30/30、面积12.0%）。
- **AN-6（高：专家自身能力不足，文档域最突出）**：两张 XFUND 微小文字编辑 `18fcfac2160b17ed493b`（xfund_00720；TruFor .066/PIM peak .867无命中/CAT peak .121无高响应）与 `93dbae41f4867c44aeab`（xfund_00011；TruFor .062/PIM .882无命中/CAT .172无高响应），两位专家与 CAT-Net 均未有效定位，B 判 Not tampered，E 判 Real/Not tampered 或局部 Uncertain；两张均由 2480×3508 缩放为1291×1827，需同时评估统一缩放对微小编辑痕迹的影响。全80 DocTamper 8/8 总体 A/D/E 均0/8（B仅TP1/8；TruFor hit3/8、PIM4/8、CAT1/8，E局部TP0/8），AIForge 12张仅 TruFor 局部4/6、E局部TP0/6、xfund两对全失败；后续考虑引入独立 DTD 文档专用专家（先独立测试，不默认进三专家池），并验证缩放影响。另合并 AM-2/3/7：FFHQ-FM-GAN/Diffusion 人脸弱（A5/10、5/8；B局部2/5、1/4；E局部1/5、0/4；CAT hit0），CAT-Net 全80 hit11/46、仅+1/46增量、未编辑any-high12/30且权重/显存/耗时高，不默认接入 Agent；OpenForensics 专家较强（B 8/8、TruFor像素F1 .898）但 E 仅4/8，采纳仍是瓶颈。
- **AN-7（中：工具状态/结案文字与内部证据解释偶尔不一致）**：WildReceipt 9823 编辑 `779d011aa66b4a08b65e` 已实际调用 TruFor（图级0.753，B判Tampered且候选命中；E 执行 probe|trufor），但最终报告/推理中部分文字仍写“局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断……”，而结构化审计已记录 `local_capability_measured=true`、`trufor_measured=true`、evidence_check_status=pass；最终报告虽修正，内部 reasoning/证据解释仍自相矛盾。需在后续提示/状态一致性检查中核对“已调用工具/已测量状态/结案文字”一致性，避免模型忽略或错述已交付工具结果。
- **AN-8（中：统一缩放取证信息损失与显存风险）**：14张重缩放样本中13张 PROBE 分数下降，平均绝对变化 **0.0618**（中位数.0176、最大.3158，ACA .6269/Fake→.3110/Real，旧/新决策正确17→16），1张跨0.5阈值；未缩放16张分数完全一致（true）。14张全部来自 FFHQ-FM-GAN（10张）与 AIForge xfund（4张），与未缩放组存在域/内容混杂，不能作纯因果估计；缩放+q95重编码会改变 JPEG DCT/量化表与重采样边缘，CAT-Net 在 resized hit0/7 vs 未缩放1/8，TruFor/PIM局部响应对应下降（3/7、4/7 vs 6/8、5/8）。后续大规模评测需保留“是否缩放/原始与评测分辨率/哈希/映射”标记并持续关注压缩痕迹。显存方面新30 D 峰值41499MB、E 峰值 **49091MB**（约48GB卡的49140MiB上限，余量很小）；后续260/2000图需预验证/并发与显存监控，若出现OOM先报告具体样本/输入尺寸/峰值显存/已完成进度，不自行继续降分辨率或改阈值。

### AN.3 后续研究方向与实施顺序
- **先修工程/表达**：① 修复跨专家空间证据包含关系与投递语义（AN-1）；② 结合 §14.145–§14.155 与 `DEEP_STRATEGY_REVIEW.md` 迁移已验证的调查状态、调查/裁决分离、首调选择与主动复核策略（AN-4/AN-5）；③ 改善高可靠性局部证据采纳、合理反证与弃权判断（AN-2/AN-3）；④ 独立测试 DTD 文档专用专家（AN-6，可与②③并行）；⑤ 完整260图横向回归，冻结正式 Base；⑥ 准备并开展2000图跨数据集及外部模型横向评测（AN-8 监控显存/压缩影响）。
- **SFT**：保留为后续优化方向，依据正式 Base 表现决定开展时间；不在本轮计划内实施。AN-1 空间修复、AN-2/3 采纳/弃权、AN-4 策略迁移、AN-5 PIM 路由、AN-6 DTD、AN-7 状态文字一致性均只登记，待用户后续安排。

## AO. §14.175 跨专家空间包含关系计算与证据投递修复（2026-12-23，分支 `codex/spatial-evidence-coverage`，未合 main）

> 本节更新完整问题清单：**AN-1 的空间计算/投递工程部分已解决**（实际掩码关系、双向覆盖、bbox/mask 分离、投递语义、引用/审计/synthesis 同步）；仍存在的模型采纳/局部漏检/弃权/工具路径问题沿用 AN-2..AN-8 编号并补充本轮实测。自主真实对照仅16代表图，未开展完整80/260/2000评测、未接新专家、未改策略/阈值/权重/配置、未SFT。

### AO.1 已解决的工程问题
- **AO-1（原 AN-1 工程部分，已解决）**：新增 `state_machine/spatial_relations.py` 与 `build_candidates_with_spatial`，在保留原候选生成/`MERGE_IOU=0.20` 原一对一合并/排序/稳定ID前提下，基于原始响应掩码计算所有已投递候选（含历史c3）跨专家关系：mask IoU、双向覆盖率、面积/占比、彼此实际掩码内 mean/peak/high_response_fraction 与 TruFor 可靠性、bbox 统计分离；阈值集中 `overlap_mask_iou=.20/containment_coverage=.80/partial_overlap_coverage=.20`；分类 overlap/containment(带方向)/partial_overlap/weak_overlap/disjoint；缺实际掩码只标 bbox 不推断包含；保留多对一/一对多。FFHQ 21781 c1/c2/c3 vs PIM c4 实测均 containment/pim_contains_trufor，mask IoU .040226/.031732/.017772，TruFor被PIM覆盖100%，PIM在TruFor实际掩码内mean .884316/.905513/.829430、high100%、可靠性均值 .679388/.666646/.620480；bbox内mean .881112/.903047/.832412；c4实际掩码面积16.8% vs bbox24.8%。旧“无同区mask交叠/独立候选c4在其他位置”错误投递已替换为包含关系+覆盖率+`merged_by_existing_rule=false`+不能等同已合并/相同编辑事实确认+大范围背景/弥散风险说明。
- **投递/兼容/同步工程修复（已解决）**：保留 legacy `same_region_support` 并明确 false=未按原规则合并、不等于无响应/无空间关联；`requested_region`/`prior_candidate_regions`/`independent_candidates` 增补 `region_basis`、`mask_relation_available`、结构化关系/双向覆盖/实际掩码响应/`bbox_response_stats`，独立候选列表保留兼容但包含/重合不再写成其他区域/无关，仅 disjoint 标独立热点；深/快提示使用实际计算值并聚合多对一，同时适用于TruFor→PIM/PIM→TruFor；首专家单返提示与 main 逐字一致（`has_cross_expert_context`限定），不改变 PIM 复核路径。`evidence_tokenizer`/`utils/evidence_ledger`/`spatial_evidence_audit`/`investigation_audit`/`investigation_state`/`synthesis_report` 同步字段与语义；同区引用检查允许真实 overlap/containment 且 evidence/候选匹配，仍拒绝 disjoint/partial/weak/无关系虚假同区共同支持；未新增结案检查/强制补测/标签规则。
- **离线验证（已验证）**：80/80 step1/step2/反序与旧逻辑等价，80/80历史step1、5/5历史双专家step2候选一致；353对关系（disjoint244/containment41/partial20/weak11/overlap37）；16代表案例等价与热图/21781前后证据保存。
- **真实自主对照工程验证（已验证）**：A0 main@78aa8c01 vs A1@09078e9c、16样本同输入/同模型/同共享缓存/同 `deep_vllm_d` 配置；两组16/16记录0失败；调用序列16/16相同；11单局部样本全prompt hash轨迹一致；5双局部样本仅PIM返回后prompt不同；无新增引用/候选归属错误。全量 `pytest -q` 2060 passed/6 skipped/2 warnings；专项12 passed；离线/真实/热图/CSV/报告保存 `sft_data/spatial_evidence_coverage_14175_20261223/`。

### AO.2 当前仍存在的模型行为问题（沿用 AN-2..AN-8 脉络，附本轮证据）
- **AO-2（高：承认空间包含但仍不采纳/漏检；原 AN-2/AN-3）**：21781 A1 已明确承认“PIM c4 与 TruFor c1/c2/c3 存在空间包含关系”，却仍以“无强候选/与原图面部自然结构一致”最终判 Real/Not tampered；A0/A1 自主局部结果完全相同（correct10、false_negative4[21781/9442/b1fe/5753]、abstain2[41624/1002]、FP0；总体9对/4错/3弃权；定位均值 bbox/mask IoU .1328/.1185）。b1fe/5753/9442 强 TruFor 仍被自然/印刷解释否决、41624/1002 双专家仍弃权，说明**证据采纳/反证门槛与弃权校准**是主瓶颈（AN-2/AN-3），非空间计算错误。
- **AO-3（中高：模型对 partial_overlap/weak_overlap 的误读或省略）**：WildReceipt真实 `bb29…` 实际关系为 c4–c1/c2/c3 disjoint、c5–c2 partial_overlap；A1 提示正确给出 c5 partial_overlap（mask IoU .018667、TruFor c2 被 PIM c5 覆盖 50.4231%、PIM c5 被 TruFor c2 覆盖 1.9016%，未合并；见 `spatial_relation_facts.csv`），模型 planning/推理却写“与 pim 的候选 c4、c5 无实际掩码交集（disjoint 或 partial_overlap）”，synthesis 只描述主候选 c4 disjoint而省略 c5 partial；未改变最终正确 Real/Not tampered，但属模型类别混淆。冻结回放中 560c A1仍忽略 weak_overlap c3、5756 A0写“未在c1区域复现异常”等，说明部分/弱关系的模型使用不稳定，留待提示表达/证据采纳或后续SFT。
- **AO-4（中：synthesis 省略已提供的空间关系）**：21781 A1 synthesis 不再写“无重叠”，但未复述已提示的 containment（not_mentioned）；41624/1dcc synthesis 能复述 overlap；bb29 synthesis 省略 c5 partial。synthesis 事实准确性提升但复述完整性仍依赖模型。
- **AO-5（高：调查时序/PIM调用机会未改；原 AN-4/AN-5）**：自主16中11张仅调用TruFor（含9442/39674/b1fe/5753），本批无PIM首调；PIM复核/补测路由未变，仍由原策略决定。冻结辅助回放11单局部样本证实强制第二专家返回后事实表达可改变但结果混合：A1 0虚假否认 vs A0 2（e84a containment误称无同区交叠、5756 partial误称未复现）；A1对e84a/5756明确复述空间包含/部分重合；但A1四例(3c8f/7a27/9b01/a0ed)单轮选择重复调用TruFor无verdict、A0 7a27退化重复无verdict；A1 784c verdict由Fake/Tampered变Real/Not tampered、26d2由Uncertain变Fake/Tampered、e84a变Uncertain，说明单轮冻结回放混合，**不计入自主指标**；调查/裁决分离与 PIM 路由仍需独立工作。
- **AO-6（中：冻结/重复动作与格式稳定性观察；原 AN-7 邻近）**：完整控制器能跳过重复测量（如A1 21781 PIM后尝试重复TruFor被跳过继续结案），但单轮冻结回放暴露重复调用/ degenerative repetition（A0 7a27）；A0/A1 自主运行仍有1例1002 evidence_check_status=failed（旧有local coverage检查记录，两组相同、非新增同区引用错误）。本轮无新增过当采纳/local FP，`verdict_validation_failed` 0/16。
- **AO-7（沿用 AN-6/AN-8 未在本轮解决）**：文档域/小图专家能力不足（b1fe/5753/9442/39674 仍依赖强TruFor，AIForge/DocTamper 弱）、统一缩放信息损失与显存余量（AN-8；本轮未评测大集）、CAT-Net不接入、DTD未测等均按 AN-6/AN-8 继续挂起。

### AO.3 后续待处理（仅记录，本轮未实施）
1. **合并决定**：本轮修复工程上建议在用户复核后合入 main（仅空间证据计算/表达/引用/审计/synthesis 一致性；不宣称检测提升）；按用户要求暂未合并，先推送分支。
2. **证据采纳优化（优先）**：高强证据采纳/反证门槛、大范围弥散/背景/低特异性区分、partial/weak/containment 等价证据使用规则、局部弃权校准（针对21781/b1fe/5753/9442/41624/1002；AN-2/AN-3）。
3. **调查/裁决分离与 PIM 路由**：结合 §14.145–§14.155/DEEP_STRATEGY_REVIEW，解决11/16未给PIM机会、首判/LAST CHECK时序、强证据早结案（AN-4/AN-5）。
4. **提示/校准与后续SFT**：如规则/提示优化仍不能稳定复述 containment/partial/weak 并正确采纳，再整理冻结回放/自主失败案例进入后续SFT数据；本轮不开展SFT。
5. **不改动范围**：完整80/260/2000图评测、DTD文档专家、CAT-Net接入、策略阈值权重配置改动、其他AN遗留问题均待后续安排。

## AP. §14.176 跨专家空间证据紧凑表达与 synthesis 作用域收敛（2026-12-23，分支 `codex/spatial-evidence-coverage`，未合 main）

> 本节更新完整问题清单：**AO-1 的“模型可见重复投递/作用域外注入”工程部分已解决**（compact `spatial_evidence`、后台/模型视图分离、候选 overlap 重复去除、PIM 紧凑 bbox check、ledger 反馈指针化、synthesis 仅对真实跨专家关系加入 compact 空间块并恢复单专家 A0 输入）；**AO-2/AO-3/AO-4/AO-5/AO-6/AO-7 的模型行为与调查/采纳问题仍存在**，本轮仅16代表图对照，未改策略/阈值/权重/配置、未SFT、未合并main。

### AP.1 已解决的工程问题
- **AP-1（原 AO-1/A0/A1 暴露的投递膨胀与重复字段，已解决）**：新增 `state_machine/spatial_relations.py::format_spatial_evidence_compact` 与模型视图 `spatial_evidence`（唯一 legend 五类关系含义/合并规则/未合并≠无交集/交集≠同一编辑事实确认/bbox独立说明；每条非 disjoint 关系保留候选ID/专家归属/关系与包含方向/实际mask IoU/双向覆盖率/双方实际mask内 mean/peak/high 与 TruFor 可靠性/是否按现有规则合并；disjoint 按候选ID归组）。后端完整 `candidate_spatial_relations`、`pim_region_check`、候选 refs 保留供 ledger/trace/audit；模型可见 `candidate_regions` 去除 `spatial_relations` 及 `has_spatial` 下 legacy `overlap` 完整对象/派生摘要，候选 note 指向 `spatial_evidence`；`pim_region_check` 紧凑 bbox 统计/元信息并删除重复数组/嵌套 actual-mask/bbox统计；深/快 note 与 PIM check 只留指针与必要语义提醒；`Ledger.summary`/纠错反馈只列核心指标+候选ID+关系组数/候选对+指向已投递 token 的 `candidate_regions`/`spatial_evidence`/`pim_region_check`，不重投字段值/数组且不再指向模型不可见旧字段名。实测5双专家最后 prompt `spatial_relation`/`merged_by_existing_rule`/`mask_iou` 计数由 A1 54/27/37、49/25/34、49/25/34、393/42/73、77/42/59 全部降为 0；PIM 可见 JSON 合计 275,892→76,253 chars（−72.36%）；PIM note 19,799→10,634（−46.29%）。
- **AP-2（synthesis 作用域与单专家 A0 兼容，已解决）**：`state_machine/synthesis_report.py` 仅在 `_collect_spatial_relations(evidence_chain)` 非空（实际跨专家关系）时输出紧凑空间说明与上下文字段；无跨专家关系（仅TruFor/仅PIM）完整恢复 A0/main 通用句、写作检查、PIM复核文案且不返回 `spatial_relation_count`。11/11 单专家样本 A2=A0 的 prompt hashes/raw outputs/verdict/local/synthesis prompt SHA/synthesis 文本/report/input/synthesis input 9项 checks 全等（A1 每图+40、共+440 的问题消失）；5/5 双专家仅一块 compact `spatial_evidence`（1002仅disjoint归组），且抑制候选摘要旧 overlap 句避免重复 IoU/覆盖率；synthesis 输入合计 156,352(A1)→152,313(A2)（−4,039/−2.58%），相对 A0 149,890 为 +2,423（新增必要实际mask关系事实，不宣称相对A0降本）。
- **离线与真实回归（已验证）**：80图离线回放 80/80 候选/关系/反序与 §14.175 完全一致（mismatch_count=0）；16图 A2=@`6b08f932` 16/16 records、0 failures、墙钟705.733s；三组16/16工具路径一致（5双 probe|trufor|pim、11单 probe|trufor）、轮次84/84/84、专家调用37/37/37；逐图 verdict/local 完全一致；格式失败/截断/校验失败0；空间审计 findings 仅3c8f/7a27（三组相同）；1002 evidence_check A0/A1 failed→A2 `pass_after_correction`（最终 Uncertain/Uncertain不变）。累计输入 A0 1,443,007/A1 1,590,361/A2 1,443,267（较A1−9.25%，较A0+0.02%）；末轮输入较A1−18.09%；墙钟 A0 684.902/A1 799.191/A2 705.733s（较A1−11.69%，较A0+3.04%）。全量测试 2070 passed/6 skipped/2 warnings。

### AP.2 当前仍存在的模型行为问题（完整清单）
- **AP-3（高：包含/高强证据不采纳，AO-2/AN-2/AN-3 延续）**：21781 A2 第5轮已明确“PIM 响应区域与 TruFor c1/c2/c3 存在实际掩码包含关系（如 c1 ⊂ c4），不能等同同一编辑事实/未合并”，但 LAST CHECK 重写轮未再复述包含关系，最终仍以未达强候选/自然结构解释判 Real/Not tampered；三组检测完全不变（总体 correct9/wrong4/abstain3；局部 correct10/FN4[21781/3c8f/784c/7a27]/abstain2[41624/1002]/FP0；定位均值 .1328/.1185；采纳 not_tampered13/abstain2/trufor_only1）。高强证据采纳/反证门槛、局部弃权校准仍是主瓶颈（AN-2/AN-3）。
- **AP-4（中高：partial_overlap/weak_overlap 省略或误读，AO-3 延续）**：bb29 A2 不再出现 A1 的“c4、c5 与 TruFor 候选无实际掩码交集（disjoint 或 partial_overlap）”误述（partial_overlap 误述检测 A0 false/A1 true/A2 false），但模型与 synthesis 均只讨论 c4–c1 真实 disjoint，未提 c5–c2 partial_overlap（mask IoU .018667、TruFor c2被PIM c5覆盖50.4%、PIM c5被TruFor c2覆盖1.9%，未合并）→ 属省略仍非正确复述；560c/5756/e84a等历史冻结回放的弱/部分关系使用不稳定仍按 AO-3/AO-5 记录。
- **AP-5（中：synthesis 省略重要关系，AO-4 延续）**：非 disjoint 双专家4张中 A2 synthesis 理解2（41624 overlap、1dcc overlap）、未提2（21781 containment、bb29 partial）；A0 为理解2+虚假否认1（21781）+未提1（bb29），A1 为理解2+未提2（21781/bb29）。A2 消除虚假否认，但 21781/bb29 仍省略重要关系；独立 synthesis 不重判标签。
- **AP-6（高：调查时序/PIM路由未改，AO-5 延续）**：16张中11张仍仅调用TruFor（含多张编辑样本），5张双专家均首调 probe 后按原策略调用；PIM复核/补测路由、LAST CHECK、调查与裁决分离均未改；强制第二专家冻结回放混合结果沿用 AO-5，不计入自主指标。
- **AP-7（中：1002反馈/引用检查与最终重写稳定性，AO-6 延续）**：1002 A2 仍7轮 Uncertain/Uncertain，`evidence_check_status=pass_after_correction`（A0/A1 failed，旧失败为 final 仍含未登记 `0.75` 阈值句；A2 紧凑反馈已无重复数组），不能把状态变化当检测收益；未来需保证紧凑反馈仍可读且数值引用校验完整。冻结/重复动作/格式诊断沿用 AO-6，无新增格式/截断/校验失败。
- **AP-8（沿用 AN-6/AN-8/AO-7 未解决）**：文档域/小图专家能力不足（3c8f/7a27/784c等强/弱证据被自然解释否决）、21781/41624/1002 等采纳/弃权问题；CAT-Net/Dtd未接入未测；统一缩放信息损失与显存余量未评测；完整80/260/2000图评测、SFT均未开展。

### AP.3 后续待处理（仅记录，本轮未实施）
1. **合并决定**：建议在用户复核后将 §14.175 与 §14.176 一起合并 main；理由为计算/表达/引用/审计/紧凑投递/synthesis作用域工程修复完整、离线80等价与16图真实回归无检测回归；不宣称检测提升；按用户要求本轮暂不合并，仅推送分支。
2. **证据采纳优先**：高强/包含证据采纳与反证门槛、大范围背景/弥散/低特异性区分、局部弃权校准（21781/41624/1002及历史强证据否决案例；AP-3）。
3. **调查时序与PIM路由**：调查/裁决分离、首判/LAST CHECK时序、11/16未调PIM（AP-6/AO-5）。
4. **提示表达/复述完整性**：partial/weak/containment 提示使用稳定性、synthesis 强制关键关系复述（AP-4/AP-5）；如规则/提示仍不足，再整理失败案例进入后续SFT，本轮不开展。
5. **范围外挂起**：完整80/260/2000、DTD、CAT-Net、策略阈值/权重配置、其他AN/AP遗留。

## AQ. §14.177 主候选/全部候选空间关系表述作用域修复（2026-12-23，分支 `codex/spatial-evidence-coverage`，验证后合并 main）

> 本节更新完整问题清单：**AO-1/AP-1 的“候选提示作用域冲突”工程问题已解决**（深/快判主候选提示显式限定专家/候选ID，全部关系使用完整 token_relations，仅全部 disjoint 才称全部无交集，混合关系简短列出有交集次候选对并引用 spatial_evidence）；**AP-3/AP-4/AP-5/AP-6/AP-7/AP-8 的模型采纳、调查路由、报告省略、引用检查残留继续存在**，本轮仅6代表样本对照，不改策略/阈值/权重/配置、不SFT、未开展大规模评测。

### AQ.1 已解决工程问题
- **AQ-1（原 AO-1/AP-1 作用域冲突，已解决）**：`state_machine/controller.py` 新增 `_spatial_relation_pair_phrase`，重写 `_spatial_relation_note_hint(relations, *, current_expert, main_candidate_id)`：主候选描述按当前专家侧候选ID过滤并显式写“主候选专家+候选ID+对方专家/候选ID”；同时使用完整 `token_relations` 指出非主候选的相交候选对及类型；仅完整列表全部 disjoint 才输出“本次全部跨专家候选对均为实际掩码无交集”，混合关系仅说主候选与明确 peers 的 disjoint；所有数值/覆盖率/响应/合并状态仍只引用 `spatial_evidence`，不重复数组。深判 `_deep_local_evidence_note` 与快判 `_fast_local_evidence_note` 均传完整 token_relations/current_expert/main_candidate_id；深判 else 改为依据 relation_sentence，避免有完整跨专家关系时误报缺关系。bb29 A2旧句“本组跨专家实际掩码无交集”在A3消除，A3为“PIM 主候选 c4 与 TruFor 各候选（c1/c2/c3）均无实际掩码交集；另有 PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）…未合并不等于无交集…”；21781/41624/1dcc/1002 的 main/peer/overlap/disjoint 均显式限定；反向 PIM→TruFor 由单测覆盖。
- **synthesis/摘要/状态同步检查（已确认）**：未改 `synthesis_report.py`/`evidence_tokenizer.py`/`evidence_ledger.py` 数据结构；`Ledger.summary` 仅保留核心指标+候选ID+关系组数/候选对指针，无“全部无交集”表述；独立synthesis上下文继续使用 compact `spatial_evidence` 逐条 relations + disjoint 按候选ID归组，无全局无交集冲突；新增单测覆盖。单局部专家784c与A2逐字相同（hints/prompt/synthesis/report/input/turns全等），不受新增提示影响。
- **验证**：新增 `tests/test_spatial_relation_scope_14177.py` 8项；全量 `pytest -q` = **2078 passed, 6 skipped, 2 warnings in 79.55s**（exit0，@27a7fd48）；80图离线回放 mismatch_count=0；6代表样本A3 @27a7fd48 6/6、0 failures、墙钟347.588s；6/6实际证据JSON/关系digest/候选digest/调用序列/verdict-local一致；输入token 703,482→673,790（−4.22%）、生成13,378→12,232（−8.57%）、synthesis 73,648→73,743（+0.13%）、elapsed −4.84%；bb29/21781作用域验收通过、41624/1dcc overlap准确、1002全disjoint准确、784c完全不变。

### AQ.2 仍待处理的完整问题清单
- **AQ-2（高：局部证据采纳/合理反证仍不足，AP-3/AO-2/AN-2/AN-3）**：21781 A3 Reasoning已明确保留“c4 与 c1/c2/c3 实际掩码包含关系（containment），不能写成已合并/相同编辑事实确认”，最终仍 Real/Not tampered（漏检）；41624/1002仍弃权 Uncertain；3c8f/7a27/784c等强/弱证据被自然解释否决；最终检测三组/两轮对照均未改变，需后续高强/包含证据采纳、反证门槛与弃权校准。
- **AQ-3（中：partial/weak 关系在最终报告/synthesis 仍省略，AP-4/AP-5/AO-3/AO-4）**：bb29 A3 中间轮明确提“PIM c5 与 TruFor c2 存在部分交叠”，但最终Reasoning与synthesis未复述、仅保留主候选内容，仍非完整复述；21781 A3最终Recognition保留containment但synthesis未复述；模型对partial/weak/containment在独立 synthesis 的完整性仍依赖模型，需提示使用/复述约束或后续SFT验证。
- **AQ-4（中：证据引用检查残留，AP-7/AO-6；§14.178 已更正 1002 归因）**：1002 A3 原 `evidence_check_status=failed` 经§14.178逐句复现确认是旧校验器把合法规则阈值 0.90（原轮及A0/A1/A2还有0.75）误判为实际测量值，并非模型虚构数值；修复后 1002 A3 全部7个gpt turn 离线回放通过，A0/A1/A2/A3 共11轮/12条旧finding全部修复（A2原记录 pass_after_correction，A0/A1/A3原记录failed保留；原始A3 trace/records未改）。非阈值引用校验残留另见§AR（17轮/20条修复前已存在 finding，非本轮新增）；仍不能把校验状态变化当检测收益。
- **AQ-5（高：主动调查/首调/PIM路由/调查裁决分离未改，AP-6/AO-5/AN-4/AN-5）**：仍5双专家按原策略 probe→trufor→pim、11单仅probe→trufor；未开展调查与裁决分离、首调策略、PIM复核优化/强制第二专家；冻结回放混合结果沿用 AO-5，不计入自主指标。
- **AQ-6（中：最终报告遗漏、状态文字一致性/重复动作等，AP-7/AP-8/AO-6/AO-7）**：bb29/21781 synthesis省略重要关系；1002最终标签不变（原引用检查失败已由§14.178确认校验器误判，其余采纳/弃权见AQ-2）；单轮冻结重复调用/退化重复等历史观察沿用；本轮无新增格式失败/截断/校验失败/候选归属错误。
- **AQ-7（沿用 AN-6/AN-8 未解决）**：文档域/小图专家能力（3c8f/7a27/784c等）与Fake召回偏低；CAT-Net/DTD未接入/未测；统一缩放信息损失/显存余量未评测；完整80/260/2000图、SFT、其他策略调整均挂起。

### AQ.3 后续待处理（仅记录）
1. 按用户要求完成 §14.175–§14.177 合并 main、推送与一致性核对；保留实验分支与记录。
2. 优先处理证据采纳/反证/弃权校准（AQ-2）、调查/PIM路由与调查裁决分离（AQ-5）、partial/weak/containment synthesis完整性与引用检查稳定性（AQ-3/AQ-4）；必要时整理失败案例进入后续SFT。
3. 大规模评测/DTD/CAT-Net/策略阈值/权重配置调整继续挂起。

## AR. §14.178 证据引用校验器规则阈值/实际测量值语义修复（2026-12-23，分支 `codex/evidence-threshold-citation`，暂不合并 main）

> 本节更新完整问题清单：**规则阈值被误判为实际测量值的校验器缺陷已解决**（`utils/evidence_ledger.py` 复用 `candidate_policy` 常量、区分规则阈值/实际测量值/阈值比较、按专家/指标严格校验作用域，保留 AD-1 与真实数值检查）；**原 §14.177 将 1002 A3 归因为“模型虚构 0.90 阈值”属于错误归因，已更正**；模型采纳/调查路由/报告省略等非本轮问题继续存在，本轮只做校验器逻辑与离线回放，不运行 GPU、不改提示词/阈值/投递/工具/最终裁决/synthesis/推理配置、不合并 main。

### AR.1 已解决工程问题
- **AR-1（规则阈值误判为测量值，已解决）**：1002 A3 的 `0.90` 是 `PIM_STRONG_MEAN_RESPONSE`，原句 `0.75` 是 `TRUFOR_STRONG_MEAN_RESPONSE`；基线把 `强候选阈值（0.75）`/`强候选标准（0.90）` 判成 `fabricated_value` 并反馈要求模型不要编造阈值，实为校验器误判。修复后 1002 A3 7/7 gpt turns clean；1002 A0/A1/A2/A3 共 11 轮/12 条旧 finding 在离线回放全部拒绝→通过。
- **AR-2（AD-1/阈值识别覆盖缺口，已解决）**：复用 `state_machine/candidate_policy.py` 的 `PIM_STRONG_MEAN_RESPONSE`、`TRUFOR_STRONG_MEAN_RESPONSE`、`TRUFOR_STRONG_RELIABILITY`（lazy import，不新增阈值源）；修复 `_explicit_threshold_citation_before` 比较前缀误判、`_compared_standard_cue`/`_number_field_role` 的阈值作用域、`_is_legal_threshold_comparison` 比较词与括号数字不相邻漏判、`_allowed_rule_thresholds` 全局并集；覆盖中文/英文/括号/冒号/比较符号/隐式与无主语测量表达。
- **AR-3（真实测量值与错误作用域仍拒绝，已验证）**：等于阈值的实际测量值（如 PIM 区域响应 0.90）不豁免；虚构测量 0.90/0.75、无主语“专家检测结果0.90”/“Expert detection result is 0.90”、0.999，以及 PIM 写 0.75、TruFor 写 0.90、TruFor 可靠性写 0.75、PIM 可靠性写 0.60、符号/英文错误阈值均继续报 defect；AD-1 的 0.999/0.533418/0.53 非法边界仍拦截。新增 `tests/test_evidence_threshold_citation_14178.py` 8 项；全量 `pytest -q` = **2086 passed, 6 skipped, 2 warnings in 81.13s**；相关定向 258 passed。
- **AR-4（离线回放，不折算准确率/耗时）**：对 §14.175–§14.177 代表/历史、§14.173 80图、60图 D1、原200图共 **394 会话/1111 裁决轮**回放（baseline main `fbe94e9a` vs 当前工作树）：有缺陷轮 54→17、finding 63→20、拒绝→通过 37 轮（intermediate 22 / correction 8 / first 7）、持续 17 轮、**新增拒绝 0 轮/finding 0 条**；移除 43 条中 35 条规则阈值/阈值比较误判（26 fabricated_value 合法阈值 0.75×21/0.60×3/0.90×2 + 8 unsupported_rule_threshold 实测值0.531/0.58/0.4109/0.517 + 1 misattributed_field 0.505）与 8 条通用本地别名 fabricated_expert_result 误归因；`removed_unclassified=0`、错误放行 0 条。原始 A3 trace/records 保留未改，详细逐条变化/复现见 `sft_data/evidence_threshold_citation_14178_20261223/`。
- **AR-5（§14.177 归因更正，已记录）**：`REPORT_14177.md`、`plan.md §14.177`、`KNOWN_ISSUES.md §AQ` 与操作日志中“1002 A3 模型虚构 0.90 阈值”更正为“旧校验器误判合法规则阈值 0.90/0.75（A2 原 pass_after_correction，A0/A1/A3 原 failed 保留）”；原始 A3 实验记录/trace 未修改。

### AR.2 仍待处理的完整问题清单
- **AR-6（高：局部证据采纳/反证/弃权，沿用 AQ-2/AP-3/AO-2/AN-2/AN-3）**：高强/包含证据采纳与合理弃权校准仍是主瓶颈；21781 识别 containment 仍 Real/Not tampered，41624/1002 仍弃权，3c8f/7a27/784c 等强/弱证据被自然解释否决；不因 1002 校验器状态修复而改变。
- **AR-7（中：partial/weak/containment 报告与 synthesis 省略，沿用 AQ-3/AP-4/AP-5/AO-3/AO-4）**：bb29/21781 最终 Reasoning/synthesis 仍可能省略重要关系；本轮未改 synthesis/tokenizer/提示词。
- **AR-8（中：非阈值引用校验残留，修复前已存在）**：离线回放仍有 17 轮/20 条 finding：`fabricated_expert_result` 12 条（假设/否定/将来时提及被误判）、`misattributed_field` 3 条（0.9805 PROBE 概率字段）、`misattributed_value` 3 条（0.4056×1、0.0001×2）、`unsupported_rule_threshold` 2 条（`可靠性均极低（≤0.18）` 非法边界写法，AD-1 旧行为也拒绝）。本轮未新增拒绝，也未放宽这些检查；后续如需减少误报应独立评估，不得把其当作已放行真实虚构数值。
- **AR-9（高：主动调查/首调/PIM路由/调查裁决分离，沿用 AQ-5/AP-6/AO-5/AN-4/AN-5）**：仍按原策略 probe→trufor→pim、单局部专家仅 probe→trufor；首调策略、PIM复核优化/强制第二专家、证据采纳与合理弃权未改；冻结回放混合结果不计入自主指标。
- **AR-10（沿用 AQ-6/AQ-7/AN-6/AN-8）**：文档域/小图专家能力与 Fake 召回偏低；CAT-Net/DTD 未接入/未测；统一缩放信息损失/显存余量未评测；最终报告遗漏/状态文字一致性/历史重复调用观察仍挂起；完整 80/260/2000 图、SFT、策略阈值/权重配置调整均挂起。
- **AR-11（本轮范围/约束）**：仅修改 `utils/evidence_ledger.py` 数值引用校验及相关测试/回放脚本/报告/文档；未改专家阈值、模型提示词、空间证据投递、工具调用、LAST CHECK 其他逻辑、最终裁决、synthesis、推理配置；未运行 GPU/模型评测；未合并 main；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。

### AR.3 后续待处理（仅记录）
1. 用户复核后决定是否将 `codex/evidence-threshold-citation` 合并 main；本轮不合并，纯校验器离线验证已通过，不建议为本修复单独跑 GPU。
2. 如需验证“减少错误修正反馈对模型结案/采纳的影响”，另行批准小规模真实模型对照；回放减少反馈不计为准确率/耗时收益。
3. 继续优先处理 AR-6/AR-9/AR-7；AR-8 非阈值残留另案评估，不混入本轮规则阈值修复。

## AS. §14.179 实际测量声明优先于规则阈值语义修复（2026-12-23，分支 `codex/evidence-threshold-citation`，验证后合并 main）

> 本节更新完整问题清单：**§14.178 引入的“实际测量声明被整句规则阈值上下文覆盖”回归已解决**（`utils/evidence_ledger.py` 按当前子句语义优先核对实测值，保留合法规则引用与 1002/AD-1 修复）；**模型采纳/反证/弃权、synthesis 省略、非阈值引用校验残留、主动调查/PIM 路由等非本轮问题继续存在**。本轮仅修改数值引用校验及相关测试/回放脚本/报告；未改鉴伪策略、提示词、专家阈值、空间证据投递、工具调用、最终裁决、synthesis；未运行 GPU；原始历史 trace/records 未改。

### AS.1 已解决工程问题 / 本轮回归
- **AS-1（§14.178 新增错误放行，已解决）**：用默认证据（PIM c4 响应 0.826、TruFor c1 响应 0.655、TruFor c1 可靠性 0.47）复现三条：
  1. `PIM在c4的实测平均响应达到0.90，符合强候选标准。`
  2. `PIM在c4的实测平均响应达到0.90，因此属于强候选。`
  3. `PIM该区域平均响应达到0.90，超过强候选标准。`
  三句 A0 原 main 均报 `fabricated_value 0.90`，A1 §14.178 `findings=[]` 错误放行（第三句明确为新增回归），A2 §14.179 均恢复 `fabricated_value 0.90`。根因：`_rule_threshold_reference()` 用整句 `sentence` 的 `rule_context` 与 `comparator_before/after` 分支将逗号前实测值识别为合法规则阈值；`_allowed_rule_thresholds_scoped()` sentence fallback 给出允许阈值 0.90；`_numbers_in()` 跳过真实证据核对。同时符号比较/英文 `reached` 实测声明在 `_is_claim`/`_METRIC_VALUE_CLAIM` 覆盖不足。
- **AS-2（语义优先级修复）**：`_rule_threshold_reference()` 先处理直接附着数字的前置/后置显式阈值短语（新增 `_THRESHOLD_PHRASE_AFTER_RE`，严格按专家/指标作用域校验；错误后置阈值仍报 `unsupported_rule_threshold`）；随后调用 `_measurement_declaration_context()`，对当前子句明确实测声明（`实测/测得/measured`、`该区域/当前区域/this region`、单个候选 ID 绑定、`平均响应为/达到 0.75`、`reliability reached 0.60` 等）返回 `None` 进入真实 token 核对，后续规则说明不能豁免前置实测值；规则模态/目标（`需达到…才属于强候选`、`must reach…to be a strong candidate`、`即为/视为强候选`）保持阈值语义。新增 `_SYMBOLIC_MEASUREMENT_CLAIM` 仅在观察上下文将符号实测当 claim（避免历史规则句误触 `fabricated_expert_result`）；扩展英文 `reached/reaches/equaled`；`_threshold_metric_scope` 支持后置阈值前 `的`。未改其他策略/阈值/提示词/投递/工具/裁决/synthesis。
- **AS-3（测试与 §14.178 保持）**：`tests/test_evidence_threshold_citation_14178.py` 补充 5 项（合计13项）：三句错误放行及中英文/交换顺序/括号/符号；PIM/TruFor 响应与可靠性实测（真实通过、虚构 0.90/0.75/0.60 拒绝、双值句检查）；等阈值得真实证据通过（PIM .90、TruFor .75/.60）；同句实测+阈值拆分/交换顺序/英文/符号；规则要求与等级边界合法。定向 14 文件 **263 passed in 5.80s**；全量 `pytest -q` = **2091 passed, 6 skipped, 2 warnings in 80.21s**（exit0，2026-12-23 14:30 CST）。1002 A3 全 turn 与 AD-1 旧回归继续通过。
- **AS-4（A0/A1/A2 三组离线回放）**：`scripts/replay_evidence_validation_14178.py` 更新为 A0=`fbe94e9a` / A1=`04f38486` / A2=本轮工作树（ledger sha `5dcd3e9e…`），对原 394 会话/1111 裁决轮回放（missing=0/errors=0）：A0 异常 54 轮/63 记录，A1 17/20，A2 17/20；A0→A1 拒绝→通过 37 轮/移除43（35 阈值/引用 + 8 别名）/新增0；**A1→A2 历史 1111 轮 0 变化**（拒绝→通过0、通过→拒绝0、移除/新增0；持续17轮/20条与 A1 相同）。历史语料无新增放行句式；`repro_14179_new_cases.json` 逐句显示 A1→A2 8 条复现差异均变为 A2 `fabricated_value`（0.90/0.60），等阈值证据 6 例 A0/A1/A2 全通过；1002 A0–A3 及历史所有 1002 会话 A1/A2 均 0 异常；§14.178 合法引用误判未回归。回放仅评价校验逻辑，不折算准确率/耗时。
- **AS-5（合并交付）**：代码/测试/回放产物提交 `c1bd1f7b`；文档/报告提交 `730042bd` 并推送 `codex/evidence-threshold-citation`；验证通过后按本轮要求将 §14.178 + §14.179 一起以 `--no-ff` 合并最新 main `fbe94e9a`，合并提交 `8e69e49747bb401c17c29bd6581bc2fa634d7ddf`（`merge(plan-14.179): merge §14.178–§14.179 threshold citation fixes into main`）；`git push origin main` 成功（`fbe94e9a..8e69e497`），合并推送时远端 main 回读与当时本地一致；随后 main 上文档验证记录提交并再次推送，最终本地/远端 main 以最终 HEAD 一致为准；保留当前实验分支在 `730042bd` 与历史记录；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改。

### AS.2 仍待处理的完整问题清单
- **AS-6（高：局部证据采纳/反证/弃权，沿用 AR-6/AQ-2/AP-3/AN系列）**：高强/包含证据采纳与合理弃权仍是主瓶颈；21781 recognition containment 仍 Real/Not tampered；41624/1002 仍弃权；3c8f/7a27/784c 等强/弱证据仍被自然解释否决；不因校验器修复改变。
- **AS-7（中：partial/weak/containment 报告与 synthesis 省略，沿用 AR-7/AQ-3/AP-4/AP-5）**：bb29/21781 最终 Reasoning/synthesis 仍可能省略重要关系；本轮未改 synthesis/tokenizer/提示词。
- **AS-8（中：非阈值引用校验残留，修复前已存在）**：A1/A2 回放持续 17 轮/20 条：`fabricated_expert_result` 12（假设/否定/将来时提及）、`misattributed_field 0.9805` 3、`misattributed_value 0.4056` 1、`misattributed_value 0.0001` 2、`unsupported_rule_threshold 0.18` 2（非法边界写法）。本轮未新增拒绝、未放宽；后续另案评估，不当作已放行真实虚构数值。
- **AS-9（高：主动调查/首调/PIM路由/调查裁决分离，沿用 AR-9/AQ-5/AP-6）**：仍按原策略 probe→trufor→pim、单局部专家 probe→trufor；首调策略、PIM 复核优化、强制第二专家、证据采纳/合理弃权未改；冻结回放混合结果不计入自主指标。
- **AS-10（沿用 AR-10/AQ-6/AQ-7/AN-6/AN-8）**：文档域/小图专家能力与 Fake 召回偏低；CAT-Net/DTD 未接入/未测；统一缩放信息损失/显存余量未评测；最终报告遗漏/状态文字一致性/历史重复调用观察仍挂起；完整 80/260/2000 图、SFT、策略阈值/权重配置调整均挂起。
- **AS-11（本轮范围/约束）**：仅改 `utils/evidence_ledger.py` 数值引用校验、相关测试、回放脚本、报告/文档；未改鉴伪策略、模型提示词、专家阈值、空间证据投递、工具调用、LAST CHECK 其他逻辑、最终裁决、synthesis、推理配置；未运行 GPU；原始历史 trace/records 保留；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改。
- **AS-12（回放性质说明）**：A1→A2 历史 1111 轮 0 变化是语料未包含新放行句式；新增回归正确性由 `repro_14179_new_cases.json` 与 13 项针对性测试直接证明，不能用“历史异常数不变”替代语义验证结果。

### AS.3 后续待处理（仅记录）
1. 用户复核后按本轮要求完成 §14.178 + §14.179 合并 main、推送 origin/main 与一致性核对；保留当前实验分支与历史记录。
2. 后续优先处理 AS-6/AS-9/AS-7；AS-8 非阈值残留另案评估，不混入规则阈值语义修复。
3. 不启动 GPU 评测、不开展主动调查/PIM 复核/证据采纳优化/SFT。

## AT. §14.185 多轮原始图像与初始任务上下文修复（P-01/P-14）及 16 图 A0/A1 门禁停止（2026-12-23，分支 `codex/fix-original-image-context`，未合并 main）

> 本节更新完整问题清单：**P-01/P-14 的多轮原始图像/初始任务丢失与双会话日志不一致已工程修复并通过 16 图输入完整性验证**；**按用户门禁，A1 16 图出现局部检测退化信号（局部 TP/Recall/F1/IoU 明显下降、0824 新增 Real→Fake/Tampered FP），已停止在第一阶段，未运行 remaining44/完整60、未合并 main**；模型证据采纳/反证/弃权、控制器状态/校验/提示等问题仍在，需后续独立处理。

### AT.1 已解决工程问题
- **AT-1（原 P-01，已解决）**：`mllm/initial_context.py` 为唯一初始 user 构造入口（`<image>\n`+mode 任务；deep 63 字符逐字采用 A0 首轮任务，fast 58 字符现有任务；系统提示 deep 44,569/`8270f418371e3fea`、fast 27,754/`7d4bfa117fab7a84` 未改）；controller `conversation=[initial_user_message]` 持久保留；`message_builder.build_messages_with_audit` 只在第一条 user 附原图一次、不附 assistant/后续证据轮，专家 `image_paths` 保序≤4 张，加载失败入 `load_failures`；`with_image_marker` 只标记首个 user；`request_mode` 贯穿 serial/Qwen3/vLLM/SharedBackend。16 项新测试 + 全量 pytest **2108 passed, 6 skipped, 2 warnings**；历史 A2_16/A2_60 重放恢复 16/16、60/60 初始任务+唯一原图，附 71/282 保持。
- **AT-2（原 P-14，已解决/边界保留）**：trace `conversations` 以 controller 会话为唯一来源（`finalize_sft(conversation=...)`）；`model_calls[].context_audit` 逐 attempt 记录 model_turn/attempt/protocol_mode/request_mode、initial_task、original_image/loaded/count/occurrences、expert_attachments(role/source/call_id/evidence_id/evidence_turn/model_turn/message_index/history_turn/visible_path)、expert_attachment_count、images_total/images_in_messages、image_roles/image_order、load_failures、message_roles/messages_len、prompt_sha256/chars、input/visual tokens、temporary_feedback；`context_audit_summary` 汇总；client 内部格式纠正保留在当次 prompt_text + temporary_feedback（不在 controller conversation 重复），可还原；独立 synthesis 未改（原图第一张已验证）。A1 16 图 72/72 attempt、16 traces、153 附件：0 违规（`validation_integrity_A1_16.json`、`validation_prompt_render_A1_16.json`）；16/16 首轮 prompt/输出与 A0 逐字相同，所有差异起于 call2。

### AT.2 16 图 A0/A1 结果与停止门禁
- **AT-3（未通过第一段第4条门禁；局部退化信号）**：同环境（main `7a353523` vs `546b18d2`；vLLM 0.35、Qwen3-VL-8B@`0c351dd0`、并发4、Prefix Cache on、Batch Invariant on、FLASH_ATTN、同 caches/probe_cache、独立 sessions/目录、无历史 MLLM 复用）A0/A1 各 16/16、0 failures、0 runtime OOM/新增错误。总体正确率均 13/16（81.25%），总体 abstain 2、Real FP 1（A0: 51724 authentic；A1: 0824），但 **local 7/16→6/16、TP4→2、FP2→2、FN4→6、Uncertain7→8、Precision .667→.50、Recall .50→.25、F1 .571→.333、IoU bbox .301→.225/mask .241→.172、loc_hit3→2**；edited 8 图 TP recall 4/8→2/8。变化：55762 edited、026 edited 正确 Tampered→Uncertain（局部 TP 丢失）；3aac Real 正确 Not→Uncertain；0824 Real Uncertain→Fake/Tampered（新增严重 FP）；51724 authentic Real Fake/Tampered→Uncertain（FP 降为弃权，仍非正确）；024 cat/026 bird original Uncertain→正确 Not tampered（局部收益 2）。strong candidates7：adopted5→4、not_adopted2→3；PIM samples3→4、double-local3→4；attempts77→72、turns73→71；format_retries4→1、truncated4→1。**因局部检测明显退化，未自动运行 remaining44/完整60，未合并 main**；16 图全部记录/trace/分析/报告保留在 `sft_data/original_image_context_14185_20261223/`。
- **AT-4（成本/显存前缀）**：investigation visual tokens 141,316→189,006（+33.75%；后续 +37.25%；首轮完全相同），总 input 1,202,415→1,191,509（−0.91%），generated 35,557→29,591（−16.78%）；elapsed 合计 −9.44%，wall 716.659→707.899s（−1.22%）；Prefix Cache 命中率 81.21%→81.77%（all 74.19→74.66%）；GPU memory max 均 49,092.1MB，mean +114MB（+0.3%）；无额外原图副本（evidence +4 文件来自新增 1 次 PIM 包）。额外原图视觉 prefix 增加 TTFT（+9.6%）但轮次减少抵消总量。

### AT.3 仍待处理完整问题清单
- **AT-5（高：局部证据采纳/视觉判断/弃权，沿用 AS-6/AP-3/AN 系列；本轮新增 0824/55762/026 edited/3aac 观察）**：A1 原图每轮可见后，0824 将中低可靠非强 TruFor 候选误采纳并因 label consistency 变 Fake/Tampered；55762、026 edited 正确 Tampered 变 Uncertain；3aac Not tampered 变 Uncertain；51724 authentic 仍非正确 Real；024/026 original 的水印强候选正确排除但 A0 仅 Uncertain、A1 才 Not tampered。证据采纳/弃权校准与视觉误判仍是主瓶颈，不能由上下文修复解决，也不应以控制器硬规则替代。
- **AT-6（中：控制器状态/校验/反馈约束仍有贡献，沿用 P-02/P-03/P-04/P-07/P-08/P-10/P-16–P-20）**：0824 call3 局部 Tampered/总体 Uncertain 被 label consistency 改写为总体 Fake；columbia call2 “后期合成”触发 LAST CHECK 覆盖重写增加 final-only 轮（同 verdict）；026 edited PIM/TruFor c2 水印区 overlap 参与导致 Uncertain；统一状态/客观验证/反馈合并、提示词冲突/重复精简、InvestigationTracker 运行期/Unmeasured 语义等仍未做。
- **AT-7（中：partial/weak/containment/水印与 report/synthesis 省略残留，沿用 AS-7/AP-4/AP-5）**：026 edited 水印区强候选 c2、024/026 original 水印区 c2 在采纳审计/最终文本的处理不一致；synthesis 关键关系复述与引用检查残留（AS-8 17轮/20条非阈值引用）未变；本轮未改提示词/synthesis/校验。
- **AT-8（范围/挂起）**：remaining44/完整60、完整80/260/2000、DTD/CAT-Net、SFT/新数据集、策略/阈值/权重调整、P-24 XY/YX 与 P-25 服务均未开展；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改；原始历史 trace/records 未回写；当前分支仅提交并通过本地/远端分支 push 交付，等待用户复核；不合并 main。

### AT.4 后续待处理（仅记录）
1. 用户复核 16 图结果与局部退化信号：决定 (a) 接受局部折中并继续 remaining44/60（需同门禁重新评估）、(b) 先排查/校准 55762、026 edited、3aac、0824、51724 authentic 的采纳/弃权/水印/视觉/LAST CHECK 行为，或 (c) 暂不合入。
2. 优先在统一 investigation state/客观验证（P-05/P-16/P-17/P-18/P-19/P-20）下解决证据采纳/反证/弃权与控制器状态/反馈冲突；不得将上下文修复等同检测提升或静默改标签。
3. 保持当前 PROBE/TruFor/PIM/阈值/预算/独立 synthesis 策略不变，待门禁通过后再扩展大规模评测或后续 SFT。

## AU. §14.186 完整60图深判对照、局部证据采纳/主动调查分析与审核工作台（2026-12-23，分支 `codex/fix-original-image-context`，暂不合并 main）

> 本节更新完整问题清单：**§14.185 原图/初始任务上下文修复在完整60图确认稳定（281/281调用100%保留，0违规，首轮60/60一致）；16图局部下降未在剩余44延续，full60 overall/local正确数均+1、both+3、FP−1、吞吐+7.5%、主动调查增加且LAST CHECK依赖下降**；**PIM复核无净检测收益、局部TP−1/F1−.02/IoU−.01、AutoSplice局部退步、0824新Real FP、41587强onGT证据被自然解释否决、63067 stale“未测量”陈述仍存在**；建议合并工程修复，其他模型采纳/PIM/状态/提示词问题留给后续（本轮未合并 main）。

### AU.1 本轮验证完成/解决的问题
- **AU-1（§14.185 P-01/P-14 工程修复 full60 确认）**：A0/A1 各60/60（A1 281 attempts/279 turns/2格式重试；A0 293 attempts/285 turns）0 failures/0 OOM/0新增运行错误；A1 `context_audit` 281/281任务+唯一原图、221/221 follow-up保留、0重复/0加载失败、601附件evidence_id/角色/visible_path全部归属；`validation_integrity_A1_60.json` 60 records/281 calls/60 traces 0 violations；`validation_prompt_render_A1_60.json` 281 calls/601 attachments 0 violations；trace/model_calls60/60一致；60/60首轮prompt(44,755字符)与首轮输出与A0逐字一致、首轮input/visual tokens全等；60/60首次差异call2；A0 233/233 follow-up丢失任务/原图。四批（A0/A1 each 2×22）全部22/22、0 failures；6份 run_meta 配置除端口/commit外完全一致；批次日志 `remaining44_run_14186.log`/`progress_14186.*`。
- **AU-2（16图局部下降稳定性结论更新）**：16图 local正确7→6/TP4→2/F1 .571→.333 未在remaining44持续：remaining44 A0→A1 overall36→37/44、local30→32/44、TP6→7、FP1→0、F1 .706→.824、IoU .462/.415→.498/.451；full60 overall49→50/60(81.67→83.33%)、local37→38/60(61.67→63.33%)、both33→36、local FP3→2、overall abstain6→5。仍存在但非系统性：local TP10→9、 recall .556→.500、F1 .645→.621、IoU −.014/−.011；AutoSplice local .583→.333（55762/41587/63067等）；generated_base_local_edit（EditBench edited）local .5→.333（026 edited丢失）；GenImage overall12→10（2例正确变弃权）；MNW overall10 both但Real FP0→2；real_unedited local17/24→15/24 vs whole_image_generated local10/18→14/18。
- **AU-3（严格候选级采纳审计，修正旧审计过计）**：旧 `candidate_adoption_audit.adopted_as_tampered` 在同专家多候选共享 evidence_id 时把未直接引用的候选也记 adopted（全部候选A0旧27→严格14、A1旧26→严格11；strong A0旧10→严格7、A1旧9→严格7）。严格口径（final local Tampered且候选直接匹配final suspicious_regions candidate_id或bbox IoU≥0.5）已用于全文：strong候选级A0 17/A1 18（样本16/16）、严格adopted7/7（样本7/16 both）；onGT strong7/7采纳6/7(85.71%) both；非编辑区strong误采纳A0 1/10(10%)/A1 1/11(9.09%)（836 c1真图FP）；midlow25候选/17样本两臂一致、严格adopted2/25、onGT5个仅1采纳（016 edited c1），off/unedit各1采纳（A0 55762 offGT、A1 0824非编辑真图FP）。定位：A0唯一label-correct-loc-wrong（55762，bbox/mask IoU .041/.042，GT mask95.8%全图caveat）及offGT采纳A1为0；expert localized not adopted6 both（A1修正Columbia sub15但丢失026 edited）；expert missed GT3 both（51724 edited、63067 edited、55762 edited）。双局部：A0 7样本/A1 8样本，同区支持1 each（A0 44747 onGT adopted；A1 026 c2水印offGT not adopted），PIM high-response候选A0 3/采纳2（44747 onGT + Glide local FP），A1 3/采纳0。
- **AU-4（主动调查/LAST CHECK改善）**：full60 A0→A1：首裁前局部测量5→19、仅PROBE首裁55→41、首裁前主动补测1→15（全TruFor，无主动PIM）、自主调用总3→17、LAST CHECK feedback events96→85/samples57→52/checks121→111/retest calls60→47/samples55→44（TruFor55→41,PIM5→6）、format/trunc8→2；16图变化在remaining44同向：local before3→13、onlyprobe41→31、autonomous1→12、LCret samples41→33、fmt/trunc4→1。主动补测15样本净correct overall0/local+1（Columbia sub15 +1/+1、gecko original local+1；44747 authentic local−1、62b0de4a overall−1）。重复/无效/预算/强制/协议/verdict失败均0，synthesis60/60。
- **AU-5（成本/吞吐）**：investigation input 4,629,284→4,790,606(+3.48%)；visual569,632→850,800(+49.36%)；generated119,921→108,116(−9.84%)；synthesis input+0.18%/gen−0.47%；原图首轮tokens均值948.78/中位432(64–4096)，预测直接新增visual224,510（实际+281,168，残差56,658路径/证据/重试）；总input delta=visual+281,168+文本−119,846。elapsed −3.63%（均值153.49→147.92、中位147.26→130.46、P90 221.10→206.98）；wall −6.99%（2582.708→2402.214s）；吞吐83.63→89.92 rec/h(+7.52%)；TTFT+8.38%；Prefix Cache investigation81.81→82.97%/all74.74→75.99%；GPU mem max49092.1MB不变/mean−12.8MB。同order+turns17样本 input+4.12%/visual+43.11%/generated−9.59%/elapsed mean−4.74%；同order+turns+attempts13样本 input+7.32%/visual+42.55%/generated+7.58%/elapsed mean122.97→134.47s(+9.35%)：原图直接前缀开销真实，但系统综合成本因少轮次/重试/生成token而下降。
- **AU-6（交付/文档/工作台）**：`REPORT_14186.md`（本报告）、`A0_remaining44`/`A1_remaining44`（batch1/batch2+合并records/perf/run_meta）、`workbench_14186.html`+assets（35案例/169资产/相对路径全存在，展示原图/GT mask/TruFor anomaly+reliability/PIM响应及A0/A1完整答案/候选表）及 `analysis/` 全套增强结果（per_image/breakdown/context integrity/candidate_adoption_full60/candidate_explanation_review_60/localization_adoption/dual_local_fusion/pim_changes/active_investigation/cost/label_changes_60_attribution）；脚本 `run_remaining44_14186.py`/`analyze_14186.py`/`workbench_14186.py`；plan/KNOWN/log更新；待提交/推送当前分支；未合并 main。

### AU.2 仍待处理的完整问题清单
- **AU-7（高：模型证据采纳/视觉判断/弃权，沿用 AT-5/AS-6/AP-3/AN 系列；本轮新增完整60证据）**：①onGT strong **41587 edited c1 .877/.777** 两臂均未采纳，A1以自然车头/压缩纹理明确否决→Not tampered（强证据被自然解释否决未减少且更错）；②0824 MNW Real：A1把左侧窗栏/海平线 c1 bbox `[413,198,459,325]` 错说成“船舵中心金属/木纹过渡不自然”，将中低可靠 c1 .832/.519 升级Tampered并label consistency强制 overall Fake（新Real FP）；③midlow onGT候选25个仅1个采纳，67476/024 edited/045/gecko/026 edited等过度弃权或漏检；④A1在 whole_image_generated 水印/自然结构拒绝改善（local10→14/18）但不均匀（081原图水印解释与local矛盾；SD14/MJ v7/3aac/eb70b946等原图/真图更保守），real_unedited local17→15/24且Real FP2→3；⑤strong非编辑区误采纳仍1/11（836 c1真图FP），修正严格审计后旧adopted过计已消除但模型采纳本身未解决。
- **AU-8（高：PIM复核/双局部融合无净收益且存在区域干扰，沿用 AT-4/AQ-5）**：PIM调用15样本（A0 7/A1 8无重叠）；A1 PIM均LAST CHECK/autonomous触发、无主动PIM；同区支持仅2例（A0 44747 onGT有效采纳；A1 026 edited c2水印offGT未采纳）；PIM high-response A0 3/采纳2（44747正确+Glide local FP）、A1 3/采纳0（eb70b946 strong .948/columbia18 .867真图新候选致Uncertain；026edited c2水印.806 overlap吸引注意）；同会话first→final A0 PIM净correct0（44747+local、columbia13−local、Glide+overall/−local），A1 PIM净0（836首裁Uncertain→Tampered仍local FP，PIM同区无响应未阻止强TruFor采纳）；A1-only PIM样本相对A0 local−4/overall0；未发现PIM非确认错误否定有效onGT证据的明确案例（51724方向正确避免FP、0824 A0非确认避免FP、836未否定），但PIM无收益/额外成本、水印/offGT overlap干扰独立候选及真图强候选误报需后续路由/融合优化。
- **AU-9（中：控制器状态/校验/反馈与 stale 陈述，沿用 P-02/P-03/P-04/P-07/P-08/P-10/P-16–P-20）**：63067 edited A1 report 写“局部编辑未被测量”但TruFor已测（c1-c3）且evidence_check pass（stale状态陈述P-02仍在）；0824 A1 local Tampered→overall Fake由label consistency强制；081 original A1水印解释与最终local Uncertain不一致；columbia sub19/026 edited等LAST CHECK措辞/覆盖反馈增加final-only轮；统一状态/客观验证/FeedbackPlanner/FinalizationSnapshot/PromptBuilder/提示词冲突重复精简仍未做（P-08/P-10/PC-07等）。
- **AU-10（中：报告/定位/引用与残余）**：55762 GT mask95.8%全图下bbox/mask IoU .041/.042但候选100%在mask内，定位口径需考虑大mask/全图编辑低特异；AutoSplice局部 .583→.333、EditBench edited local .5→.333；synthesis partial/weak/containment复述与非阈值引用校验残留（AT-7/AS-8 17轮/20条）未变；P-24 XY/YX、P-25服务/数据未做；完整80/260/2000、DTD/CAT-Net、SFT/新数据集、策略/阈值调整均未做；`dataset/benchmark200_v2_preview.zip` 未跟踪未修改；历史trace/records未回写。

### AU.3 后续待处理（仅记录）
1. **合并建议**：建议用户复核后将 §14.185 工程修复合并 main（full60上下文/运行/质量/吞吐/主动调查证据完整，16图退化未持续；本轮未合并）；PIM/采纳/状态/提示问题另案。
2. 优先在统一 investigation state/客观验证（P-05/P-16–P-21）下处理：stale“未测”结构化校验（63067）、PIM路由/双局部融合（明确同区/不同区候选、避免水印/offGT外溢与真图强候选误报）、证据采纳/反证/弃权校准（41587/0824/55762/026 edited/67476/024 edited）、提示词冲突/重复精简（P-08/P-10/PC-07）、LAST CHECK/反馈合并与额外轮次控制。
3. 模型视觉/对象/采纳稳定性（0824热区对象误述、水印/反光/压缩自然解释与真实编辑区分）适合后续SFT/校准数据与严格独立hold-out；不得以控制器硬规则标签替代模型判断，不将上下文修复等同检测提升；扩展80/260/2000/CAT-Net/DTD等另行规划。

## AV. §14.187 正式合并与基线登记（2026-12-23，已合并 main）

> 本节更新完整问题清单：**P-01/P-14 已解决并随 §14.185 工程修复正式合并 main（合并提交 `0cc939c1`，运行时提交 `546b18d2`）**；**§14.186 A1 登记为当前正式深判 Base 的60图参考结果**；原有编号/历史记录保留，未解决事项沿用既有编号不重复登记，仅新增快判真实运行回归待验证项（AV-8）。本轮只完成合并、文档/基线登记，不开展调查状态迁移、控制器重构、策略优化、快判/新数据集/SFT评测。

### AV.1 已解决（正式合并纳入 main）
- **P-01（多轮推理中原始图像和初始用户任务丢失，已解决）**：运行时提交 `546b18d2`（`mllm/initial_context.py` 唯一初始 user 构造入口 deep63/fast58字符任务；controller 持久 conversation 从首轮含初始 user；`build_messages_with_audit` 只第一 user 附原图一次、专家附件按证据轮次保序≤4、失败入 load_failures；快/深任务与系统提示保持，`with_image_marker` 只标记首个user）；全量测试 **2108 passed, 6 skipped, 2 warnings**；历史 A2_16/A2_60 重建16/16、60/60；§14.186 完整60图 A1 **281/281 attempt** 保留初始任务+唯一原图（221/221 follow-up、0重复/0加载失败/601附件归属0违规），60/60首轮prompt/输出与A0逐字一致、首轮tokens全等；正式合并 main 提交 **`0cc939c1`**（合并 `7a353523` + `9c6743c5`）。
- **P-14（controller conversation、logger 与实际模型输入不一致，已解决/边界保留）**：`finalize_sft(conversation=...)` 统一 trace conversations 与 controller；`model_calls[].context_audit` 逐attempt记录任务/原图位置计数/专家附件角色归属/图片顺序/roles/prompt hash/tokens/temporary_feedback；`context_audit_summary` 汇总；A1 full60 `validation_integrity_A1_60`/`validation_prompt_render_A1_60` 0违规、trace `model_calls` 与records60/60一致；边界：client内部临时格式重试保存在当次prompt_text+temporary_feedback（可还原，不反写controller conversation），独立synthesis维持自身冻结构造，安全元数据/匿名路径不复制原图。正式合并 main `0cc939c1`。
- **正式基线登记**：§14.186 A1 作为当前正式深判 Base 的60图参考结果（overall50/60、local38/60、both36/60；详细A0→A1指标见 `plan.md §14.187`、`sft_data/original_image_context_14185_20261223/REPORT_14186.md`）。快判仅工程测试覆盖，**尚未开展完整真实运行回归，不将深判收益外推快判**。

### AV.2 仍未解决（沿用既有编号，不重复登记；结合§14.184审计与§14.186 full60实测）
1. **调查状态与最终裁决语义混用**（沿用 P-05/P-16/P-17/P-18/P-19/P-20/P-21、AT-5/AU-7/AU-9）：InvestigationTracker 尚未成为运行期统一状态来源；Unmeasured、Measured、Unavailable 与最终 Uncertain 职责未完全分离；§14.186 实测 A1 仍有 **41/60** 样本仅调用 PROBE 后提交首次裁决（A0 55/60；首裁前局部测量5→19但尚未覆盖多数）。
2. **已测量却声称未测量**（沿用 P-02/P-03/AU-9）：63067 edited A1 report 仍写“局部编辑未被测量”但 TruFor 已测（c1-c3）且 evidence_check pass；现有检查依赖自然语言匹配，部分事实校验受 LAST CHECK 开关/去重影响；完整修复需统一结构化状态断言与常开校验，而非仅扩正则。
3. **客观事实校验与结案流程分散**（沿用 P-02/P-03/P-04/P-07/P-16–P-21、AU-9）：测量事实、证据引用、候选归属、标签一致性、纠正结果采纳、预算与 LAST CHECK 职责及执行顺序未统一；保留历史审计中“纠正失败覆盖原裁决、报告文字静默替换/前缀改写”的风险记录（P-04/P-07）；0824 local Tampered→overall Fake label consistency强制、081解释-动作不一致、LAST CHECK额外final-only轮仍存在。
4. **提示词重复与语义冲突**（沿用 P-08/P-09/P-10/P-11/P-18/PC-07、AT-7/AU-9）：局部专家同区可相互印证 与 跨任务互证限制作用域冲突、局部调查要求与自主停止条件冲突、专家规则/候选标准/状态提示重复投递；状态/事实表述与系统提示未单一来源；提示词整理/精简尚未做。
5. **局部证据采纳不稳定**（沿用 P-22/P-23/P-25、AP-3/AQ-2/AS-6/AT-5/AU-7）：§14.186 严格候选级审计 full60：命中真实编辑区域的强候选采纳率 **6/7（85.71%）**；高响应、中低可靠性（TruFor resp≥.75 & rel<.60）且命中真实编辑区域候选仅采纳 **1/5（20%）**；18张局部编辑图中 **9** 张定位正确、**6** 张专家已定位但模型未采纳、**3** 张专家未正确定位（55762 95.8%全图mask低特异 caveat）；41587 强 onGT 证据仍被自然视觉解释否决（A1 Not tampered）；0824 中等可靠性候选结合错误视觉解释（左侧窗栏框误说成船舵金属/木纹）产生新增 Real FP；AutoSplice 局部准确率 .583→.333 需后续关注；水印/自然解释收益在 whole_image_generated local 10→14/18 但不均匀，real_unedited local 17→15/24。
6. **PIM 自主复核和多区域证据融合**（沿用 P-22/P-25、AT-4/AQ-5/AU-8）：§14.186 首次裁决前新增主动补测 **15/15 均为 TruFor**，未出现主动 PIM 复核（PIM调用A0 7/A1 8均LAST CHECK/autonomous触发）；PIM 在 full60 未体现明确净检测收益（同会话first→final A0/A1净correct均0；A1-only PIM samples local−4/overall0）；026 edited 等仍存在水印区域与实际编辑区域互相干扰（PIM/TruFor c2水印overlap分散onGT c1，A1 Uncertain vs A0 Tampered）；eb70b946/columbia18 真图新PIM强候选扰动；后续需PIM路由/同区与不同区融合、抑制水印/offGT外溢。
7. **历史遗留与重复实现**（沿用 P-08/P-09/P-10/P-12/P-13/P-15/P-21/PC-07、AT-7/AU-10）：保留 `CONTROLLER_AUDIT.md` 中尚未处理的旧提示模板/常量、旧 halting/legacy 路径、重复状态维护（controller `_state_note`/`_tool_status` 与 coverage/evidence_ledger/synthesis_report/abstention 重算）、运行期与离线审计逻辑重复、审计私有依赖与自然语言 regex、P-24 XY/YX、P-25 PIM服务/数据结构等；历史引用校验残留（17轮/20条非阈值）未变。
8. **快判回归待验证（新登记 AV-8）**：§14.185 上下文修复涉及快判与深判共用消息构造（`mllm/initial_context.py`、`message_builder.py`、client request_mode），已有工程测试覆盖（快判58字符任务、首轮唯一原图、串行/vLLM结构等）但§14.186仅完成深判完整60图；**尚未对快判开展完整真实运行回归**，后续正式综合评测时补充快判对照，不能以深判 full60 结果推断快判性能。

### AV.3 后续路线（仅登记，暂不实施）
按以下顺序推进，本轮停止于合并/文档/基线登记：
1. 统一调查状态，正式接入 InvestigationTracker，区分 Unmeasured、Measured、Unavailable 与最终裁决。
2. 统一客观事实校验、纠正结果采纳、预算管理及 LAST CHECK 职责。
3. 整理系统提示、专家返回提示和状态提示，消除重复及语义冲突。
4. 优化局部专家证据采纳、合理弃权、多区域融合和 PIM 自主复核。
5. 综合回归并冻结正式 SFT Base。
6. 开展 SFT 数据准备、审核和训练。
7. 开展新 260 图及后续千图级综合评测。

后续工程整理优先复用已有历史轨迹做离线验证；相关改动集中完成后再开展模型对照；不将上下文修复等同检测提升，不以控制器硬规则标签替代模型判断。

## AW. §14.188 统一调查态运行期接入与历史离线回放（2026-12-23，分支 `codex/unified-investigation-state`，未合并 main）

> 本节更新完整问题清单：**测量事实/状态源已统一到运行期 `InvestigationTracker`，状态注记/工具状态/LAST CHECK/coverage/synthesis/audit/trace 快照共享同一 snapshot 与事件 seq；Unmeasured/Measured/Unavailable 与最终 Uncertain 等语义分离；状态注记“已有局部证据 vs 局部尚未测量”矛盾按状态分支消除**；**模型自然语言 stale 声明校验/纠正采纳/报告改写（P-02/P-03/P-04/P-07）、统一 ValidationPipeline/FeedbackPlanner/PromptBuilder/完整 FinalizationSnapshot 与模型证据采纳/PIM/坐标/SFT 仍未解决**；本轮无 GPU/MLLM/专家评测与 SFT，离线状态回放不作检测收益。

### AW.1 已解决/已验证工程问题
- **AW-1（原 P-05/P-16，运行期统一测量状态源，部分解决）**：controller `run()` 每会话创建 `InvestigationTracker`（registry 驱动实际 served experts/capabilities，含 execution context），真实事件记录成功测量/失败/执行前重复跳过/重复 evidence_id/请求未执行（不可用/最终权限拒绝/强制结案/extra final-only 校正调用）/预算耗尽/termination（normal/forced/extra 等 closure_kind）；事件带 seq 与 `measurement_counted=false`（跳过/拒绝/未执行）；成功/失败均不外推；有效测量在其他专家失败/重复/预算后保留；预算受限 `blocking_reason=budget_exhausted`/`budget_limited=true` 与工具 `unavailable_reason` 分离。`state_machine/investigation_state.py` 新增 `record_duplicate_skipped`/`record_request_not_executed`/`derive_tool_views`/`trim_snapshot_for_trace`，`replay` 支持新事件与 termination closure；`measurement_availability` 暴露 `callable/unused_available/budget_limited/phase_limited/blocking_reason/unavailable_reason`。
- **AW-2（统一读取与冻结最终状态）**：`measured_sources`/`failed_sources` 保留为兼容派生视图并由 tracker snapshot sync（`evidence_chain` 保留原始记录）；`_state_note` 渲染同 snapshot（状态、已测 expert/evidence_id、失败/不可用、可调用/可复核、阶段/权限/剩余预算；local 文案按状态分支，旧“尚未测量时+已有一份局部证据”并置不再出现）；LAST CHECK/closing/coverage 读同一 `check_views`（coverage 新增可选 `tool_state`，旧直接调用 fallback 保留）；`_tool_status` 与独立 synthesis `prepare_independent_synthesis(investigation_state=...)`、`build_session_investigation_audit(runtime_investigation_state=...)` 使用冻结最终 snapshot；trace metadata 保存每轮/事件/最终 `investigation_state_snapshots`（event_seq/last_event）与 `investigation_state_runtime`（frozen/source/consistency），审计输出 `runtime_vs_offline_consistency`；离线 audit 事件回放记录 duplicate/request/termination 并共享 tracker 转移，历史 trace/records 未回写。
- **AW-3（Abstention 归因审计，复用既有码）**：`abstention_reasons.py` 保留原 10 reason codes、upper category、subreason，不新增重复 code；新增 `cause_kind`（model_active_abstention/incomplete_investigation/system_execution_failure）与 `cause_group` 8 类映射（measurement_not_done/tool_failure_or_unavailable/budget_exhausted/insufficient_evidence_after_measurement/unresolved_multi_expert_conflict/ambiguous_region_response/format_protocol_validation_failure/other_unknown）；保留 `system_execution_occurred` vs `system_execution_caused_abstention`；仅 audit，不改最终标签。
- **AW-4（可见状态注记矛盾修复）**：历史回放 1115 条旧 state notes 中 394 条（394 个 deep 会话）出现局部未测却“已有一份局部证据”的表述；新渲染基于 snapshot 分支，证据不足/已测/失败/预算受限/Unavailable 各有对应文案并保留原有取证原则、工具策略与自主结案措辞；before/after 实例见 `REPORT_14188.md §4`。
- **AW-5（历史离线回放实际结果，只读无模型调用）**：脚本 `scripts/replay_unified_investigation_state_14188.py`；实际回放 §14.186 A0/A1 各60、§14.166 A 200、跨域80 deep 80/fast 80、fast14133 60、历史预算特殊10、历史重复特殊11；去重后 **556 唯一会话（416 deep/140 fast，0回放错误）**；focus 7（63067_A0/A1/A2、9e37_A0/A1/A2_stale/supplement；A2 从历史分支 git object 只读）。结果：old/new measured 556/556、failed 556/556、evidence_id/source 归属 556/556、evidence_chain 556/556 一致；多专家证据保留 489/489；旧离线存储 state 281/281 measured/failed 一致；最终 tool_status 555 条存在且 0 状态不匹配（1旧 trace 无该字段）；tracker history 2798→2815（+17 duplicate 事件；raw 15 vs tracker 17，2条历史 metadata 少计已定位，无重复计测量）；旧存储 abstention primary 281/281 无改码；Uncertain 总体 46（cause_kind active39/incomplete5/system2）、局部 95（active88/incomplete7），完整分布见 `REPORT_14188.md §5.3` 与 `summary.json`。
- **AW-6（测试与验证）**：新增 `tests/test_unified_investigation_state_14188.py` 23 项（六状态/顺序、PIM先/TruFor后、失败/重复/重测/成功后他专家失败、不可用请求、预算、LAST CHECK 补测、强制结案调用未执行、extra final-only、fast/deep 与并发隔离、controller/state_note/tool_status/synthesis/log一致、abstention cause groups）；定向相关套件全过；全量 `pytest -q` **2131 passed, 6 skipped, 2 warnings in 86.57s**；日志 `sft_data/unified_investigation_state_14188_20261223/pytest_full_14188.log`。

### AW.2 仍待处理的完整问题清单（沿用既有编号）
- **AW-7（高：P-02/P-03/P-07，模型输出事实声明校验仍缺）**：本轮只统一了状态源与 prompt 可见状态，没有新增自然语言事实声明校验/纠正流程；历史回放仍发现 4 个主集合会话（A0 `161_adm_85`、A1 `63067_edited`、A166 `eb_gen_073_dog_edited`、旧 special `63067_edited`）+ focus A2 `9e37` 在局部状态 `Measured` 时仍称局部未测量；`_local_closing_gap` 仍为窄 regex + LAST CHECK 门控；`_normalize_measured_tool_status`/report 前缀/硬编码兜底仍在（P-07），raw reasoning 未校验；无统一常开客观校验/FeedbackPlanner（P-17 部分）。
- **AW-8（高：P-04，纠正采纳保护未改）**：evidence_check/correction 失败仍可能覆盖原合法裁决；本轮未动纠正回滚契约。
- **AW-9（中：P-05/P-16/P-19/P-20/P-21 残留）**：`measured_sources`/`failed_sources` 仍保留兼容变量（token 完成前临时赋值、事件后由 tracker sync）；`EvidenceLedger`/Tokenizer/rectifier/candidate/space 仍读原始 evidence_chain（值与候选权威，非本轮范围）；`coverage.py` 仍保留无 `tool_state` 的旧回退；`_tool_status`/`_state_note` 对未注册旧自定义源有兼容分支；完整 FinalizationSnapshot/统一 ValidationPipeline/ToolOutcome/自主权 mutation contract 未做；未迁移 §14.146–§14.155 三阶段（保持不迁移）。
- **AW-10（中：P-06/P-08/P-10/P-18/P-09/P-12/P-13/P-15，反馈/提示/空间/legacy/审计依赖残留）**：LAST CHECK 原有门控/去重/权限/预算保持未改，未合并为 ReviewPlan/FeedbackPlanner；提示词冲突/重复/PromptBuilder 单一来源未改；空间/SpaceFacts/PIM compact/legacy halting/审计私有依赖/残余正则未改。
- **AW-11（高：P-22–P-25 模型能力项与 AV-8 快判回归）**：局部证据采纳/视觉误判/合理弃权/多区域融合/PIM 路由与融合/XY-YX/SFT/新数据集均未开展；快判完整真实运行回归仍未开展；本轮离线回放只验证状态源一致性，不将状态修复或回放结果等同检测性能提升，也无 GPU 评测。

### AW.3 后续待处理（仅记录，暂不实施）
1. **§14.189 统一客观验证与结案流程**：基于 runtime 冻结 snapshot 实现常开结构化事实声明校验（tool_status/evidence_id/source/candidate/声明与状态一致性）、纠正采纳保护、统一 validation/feedback/closing 流程，覆盖 63067_A1/A2 9e37 等 stale 原句与变体；不得靠无限扩中文 regex 或静默改写模型文本。
2. 再处理 P-05/P-16 残留（EvidenceLedger/候选/值校验与状态统一接口、兼容视图清理）、P-08/P-10/P-18 提示词单一来源、P-20/P-21 完整 FinalizationSnapshot/自主权 contract。
3. 工程噪声稳定后再做真实模型对照/快判回归、P-22–P-25 证据采纳/PIM/坐标实验与 SFT；不将离线状态修复等同检测收益。
4. 分支推送必须显式 `git push -u origin codex/unified-investigation-state`（当前 upstream 指向 `origin/main`，禁止推送/合并 main）；等待用户 review 后再决定是否合入。

## AX. §14.189 统一客观事实验证、结案流程与纠正保护（2026-12-24，分支 `codex/unified-investigation-state`，未合并 main）

> 本节在原问题编号（P-02/P-03/P-04/P-06/P-07/P-17/P-20/P-21 等）基础上更新状态：**常开客观事实层、三层验证、统一合并反馈、纠正采纳保护、报告原始保留与预算边界已落地；真实 16 图 A0（main fbe1c65b）vs A1（当前分支 d1d347cf）完成并停止；仍未解决提示词统一/旧规则拆分/模型证据采纳策略与其他审计问题**。详细规则/回放/16图分析见 `sft_data/validation_pipeline_14189_20261223/REPORT_14189.md`。

### AX.1 已解决/已验证（复用 P 编号）
- **AX-1（原 P-02，已解决核心）**：新增 `state_machine/validation_pipeline.py:validate_measurement_state`（每份正式裁决读取 verdict-time `InvestigationTracker` snapshot 的 measured/failed/unused/available）识别已测却称未测/未调用、未测专家称已返回结果、失败工具称有效测量/未调用、已有局部测量却称完全无测量、整图已测称未测、有可用工具称全部耗尽；覆盖 63067_A1“局部编辑未被测量”、9e37_A2“当前无任何局部编辑测量…尚未取得局部编辑测量”和变体（无任何局部编辑测量/尚未测量局部篡改/尚无测量结果/动词前置等）。明确区分证据判断（未发现明确证据/不足以确认/未检测到强信号）、能力范围（PROBE 不测局部）、计划/条件/假设句、仅点名真实未测工具；歧义只审计不判确定错误。normal/LAST CHECK 后/纠正后/forced/extra/emergency 全路径执行；独立于 LAST CHECK 开关/去重。
- **AX-2（原 P-03，校验层级已解决/旧覆盖规则拆分部分）**：协议层保留 Parser/client 既有契约；客观事实层常开（`evaluate_objective_facts` 聚合 measurement_state、EvidenceLedger+primary_evidence 引用、region_spatial 同区/结构化、label_consistency、report 矛盾、明确局部判断需有效测量）；LAST CHECK 只负责可配置的主观充分性/调查建议。`validation_pipeline.objective_facts.checks` 逐候选/逐轮记录；`last_check=False` 仍跑客观层；客观 issue 不进 last_check_seen_issues。`coverage_issues` 仍承担部分标签/覆盖规则（标签冲突去重+objective 补查），未彻底拆 profile（P-17 部分）。
- **AX-3（原 P-04，已解决）**：`ValidationCandidateManager` 显式记录每次 formal verdict/纠正/extra 候选（raw_output/parsed/protocol/legal/has_report/objective issues/adopted/rejected_reason）；正常 inline、证据/客观纠正、extra final-only 修正必须先通过 final 协议诊断、合法标签、非空 report、最新 snapshot 客观复验才采纳，否则不覆盖原输出/标签/报告，显式 `evidence_check.status=failed`/`verdict_validation_failed`/`validation_pipeline.failure_reason` 与两版 raw 留痕；预算边界不发起未记账 inline correction，交单次 extra final-only（deep local）；纯工具调用/混合动作/缺 verdict/格式/标签/客观错误均拒绝；控制器从不为了保留原结论把有必须修改客观错误者标合法。真实 16 图中 A1 candidate adopted16/rejected18（18 个为中间候选被后续轮次 supersede，非事实拒绝）；0 validation failure、0 报告改写。
- **AX-4（原 P-07，已解决）**：运行期删除 `_normalize_measured_tool_status` 正则改写、`工具状态：` report 前缀拼接、缺失 report 硬编码模型口吻兜底（normal/强制/冲突/emergency/extra）；report 逐字保留；新增 `report_check`（present/missing/source/verbatim_preserved/normalization/auto_prefix/fallback/tool_status_separate）；工具状态独立 `tool_status`；report 与工具/证据矛盾并入客观反馈由模型自纠；最终缺 report 显式 missing_report，不生成假叙事；独立 synthesis 仍只读冻结裁决。真实16：A0 16/16 前缀改写→A1 0/16，16/16 原文保留。
- **AX-5（原 P-06，部分解决：核心预算/反馈统一）**：统一 `budget_remaining_now`（model turns & expert calls），修复 local_closing 旧 `<=` 与 coverage 缺 expert budget；`_review_permission_decision` 增加 `budget_context`（剩余轮次/专家/可调用源与工具/retest_possible）；仅客观错误→rewrite-only，客观+调查问题且预算协议允许→保留自主补测；客观反馈短消息只列实际允许动作；label conflict 优先并合并 LAST CHECK/objective/certainty；review 路径合并 objective 与 certainty（一次反馈）；预算边界客观失败转唯一 extra final-only，不新增轮次/专家预算/无限纠正。残留见 AX.2。
- **AX-6（原 P-17/P-20/P-21，部分解决）**：统一 `ValidationPipeline`/`ValidationCandidateManager`、三层职责、反馈合并/去重、预算边界与最终 payload（objective checks/candidates/final_adopted/failure_reason、report_check、verdict_validation、冻结 tracker）；报告静默改写取消；跨 §14.188 snapshot 读取。未做完整 ReviewPlan/FeedbackPlanner 单一框架、完整 FinalizationSnapshot/mutation contract、EvidenceTokenizer/Rectifier/SpaceFacts 纯模块迁移。
- **AX-7（历史离线回放，仅校验逻辑，只读无模型/GPU）**：脚本 `scripts/replay_validation_pipeline_14189.py`，每裁决轮仅用此前可见 evidence/system 状态重放 tracker+ledger；§14.188 556 唯一会话范围（1382 轮）：有任意客观问题 170 会话/192 轮，通过全客观校验 1190 轮（86.11%）/386 会话全轮通过；超出旧校验新检出 **2 会话/2 轮**（63067_A1 turn11、跨域 779d… turn13），均 `local_measured_claimed_unmeasured`、均真实事实矛盾；扩展 1340 会话/3042 轮：新检出 6 会话/8 轮（local_measured_claimed_unmeasured 7 + available_tools_claimed_exhausted 1），全部真实事实矛盾，0 合理措辞误报/0 不确定；focus 63067_A1、9e37_A2_stale 均识别；161_adm_85/eb_gen_073/Glide 标签冲突/1002 阈值引用的旧检测保持（1002 当前 ledger 无误报）；57 个历史纠正案例（46 failed/11 pass_after_correction；19 有原 verdict 且0 label差分）说明旧 bug 主要在 raw 覆盖而非标签。重复客观问题同证据13事件/13会话（扩展55/55）、任意证据重复22（扩展87）；需重生成确认2/6会话；0 回放错误。
- **AX-8（测试）**：新增 `tests/test_validation_pipeline_14189.py` **26项**（含真实试跑暴露的两类误报回归）；定向相关套件通过；全量 `pytest -q` **2157 passed, 6 skipped, 2 warnings in 92.18s**（`sft_data/validation_pipeline_14189_20261223/pytest_full_14189.log`）。
- **AX-9（真实 16 图对照，A0 main fbe1c65b vs A1 d1d347cf，独立同配置）**：固定 Qwen3-VL-8B-Instruct/vLLM0.35.0/BF16/并发4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0/同专家缓存/预算；A0 16/16 0失败 wall707.995s，A1 16/16 0失败 wall587.163s。检测：overall 正确均13/16（A0 error1/abstain2→A1 error2/abstain1；Real FP1→2）；local 正确6→9、TP2→6、FP2→3、FN6→2、Uncertain8→2、precision .5→.667、recall .25→.75、F1 .333→.706、loc_hit2→4、bbox IoU .225→.416、mask IoU .172→.325、both6→9；损失为 2 个未编辑原图 Not→Uncertain（eb024/026 original）与 51724 authentic Uncertain→Fake/Tampered（新 Real FP）；其余变化见报告表。状态/调查：首次裁决前未测局部 10→6、仅PROBE 10→6；tracker 状态准确率观测32/32=100%（仅Measured/Unmeasured，无Unavailable样本）；measured-but-claims-unmeasured 0、report vs tool_status矛盾0、离线客观问题0、A1运行期objective issues=0。结案：LAST CHECK checks26→19、反馈19→18、merged6→2、retest13→6、expert calls34→32、model turns71→66、0 correction/validation failure、16/16 report原样、16/16 synthesis completed/frozen一致；A0 16/16静默前缀→A1 0。成本：input−7.55%（inv−8.29%/visual−11.61%）、generated−12.54%、wall−17.07%、吞吐+20.57%、prefix hit81.77→81.17%（prompt变短）、GPU peak49,092.1MB相同。**纠偏披露**：A1 首次试跑暴露两处复用规则误报（“未提供具体同区反证”被当否认同区；“响应<0.75/可靠性<0.60”规则阈值被当fabricated、“高置信度AI生成概率”被当reliability），已修复+回归并重跑 A1 16图；最终结果无误报。A0/A1同时含§14.188状态层差异，变化不能全归因§14.189；无运行期 objective 触发说明 16 图模型输出本身较干净，历史回放证明漏检覆盖，不将工程通过等同模型能力提升。

### AX.2 仍待/未解决（沿用编号）
- **AX-10（中：P-17/P-13 残留）**：旧 `_local_closing_gap` 窄 regex/LAST CHECK entry 与 `validation_pipeline` 测量规则并存（运行期反馈去重合并，兼容保留）；`coverage_issues` 仍混合客观标签/局部测量与主观覆盖职责；`_same_region_*`/`EvidenceLedger` 仍在 controller/既有模块未抽纯模块；`_normalize_measured_tool_status` 废弃 helper 与旧兼容字段/测试仍在；完整 ValidationPipeline/ReviewPlan/FeedbackPlanner 单一框架未完成。
- **AX-11（中：P-06/P-20/P-21 残留）**：inline 证据/客观纠正仍单次（预算内，计数 model turn，非无限；预算边界交单次 extra final-only）；client 内部格式重试仍只存在 model_calls/context_audit 不占 controller turn；正常 label conflict rewrite-only 仅门控 model turns（不需专家预算）；完整 FinalizationSnapshot/生命周期与自主权 mutation contract 未重构；EvidenceTokenizer/Rectifier/输出投影未统一。
- **AX-12（高/高优先后续，P-08/P-10/P-11/P-12/P-15/P-18/P-19）**：提示词相反规则/重复清理、PromptBuilder 单一来源、旧默认/死常量、legacy halting v1/v2/confidence fallback、审计反向依赖、ToolExecutor outcome 统一、残余 regex 清理；本轮未动。
- **AX-13（高：P-22–P-25 / AV-8）**：模型证据采纳/视觉误判/合理弃权/多区域融合/PIM 路由与融合/XY-YX/SFT/新数据集、快判完整真实运行回归未开展；真实16图显示 A1 状态注记/复核提示伴随局部 TP/F1/定位提升，但仍有 51724 authentic 新 Real FP、51724 edited/gecko 过度 Not tampered、2 个未编辑原图 Not→Uncertain；这些是模型采纳/提示策略问题（不是客观规则可替代），需在提示统一/证据采纳阶段单独评估，不能用硬规则改标签掩盖。
- **AX-14（中：真实对照观察）**：真实16图 A1 `candidate_exclusion` 出现同证据但候选清单变化的连续反馈（51724 edited c2/c3→c1），LAST CHECK detail 去重按候选集合变化重触发；若后续统一 ReviewPlanner 可进一步按证据状态/问题根因合并减少轮次（保留现有 trigger/dedup 语义不动）。
- **AX-15（高：P-02/P-03 自然语言边界/规则拆分）**：新测量状态校验为保守启发式，不能覆盖所有自然语言变体；已明确歧义只审计；后续宜迁移到结构化 claims/状态引用（Prompt 输出或 schema）而非继续扩中文 regex；`coverage` 旧规则拆分与 legacy local_closing 删除在清理阶段完成。
- **AX-16（下一步建议）**：§14.189 工程/离线/16 图验收完成，未扩 60、未合并 main、未改策略/SFT；建议 review 后先做 AX-10/AX-11 小清理与真实16案例评审，再进入 §14.190 提示词语义统一/重复清理，并持续不把状态/校验修复等同检测收益。


### AY. §14.191 A1-Fix 数值归属修复与统一状态/双口径评测（2026-12-24）

- **AY.1 已解决**：
  - **AY-1**：024 original PROBE 0.7546 被错误绑定到后文候选 c1 的机器根因（整句 `sentence_cands` 回退）已移除；候选上下文顺序继承，显式候选可报错；024 原输出 `misattributed_value` 消失，真实 `same_region_citation`/`evidence_candidate_mismatch` 保留；`probe_07546_no_longer_misattributed`/`trufor_c1_response_clean`/`false_pim_c2_trufor_c1_overlap_still_detected` 全 true。
  - **AY-2**：同一候选多专家来源归属统一（`field_owners` + `per_source`/`reliability_source`/空间区域统计/`cross_expert_trufor` 等）：PIM/TruFor 各自响应/可靠性不能互借；跨 token 合并候选快照的源字段仅许可真实专家；单专家/多候选/括号/引号/面积/阈值场景通过 16 项新测。
  - **AY-3**：统一结案状态 `final_status_14191/1`（model_submitted / validation_status / verdict_accepted / failure_reason / failure_category / correction_attempted/adopted / budget_exhausted / synthesis_status / report_generation_failed），只读投影不改 verdict/local/reason/report；覆盖正常接受、主动 Uncertain、格式失败、预算无合法裁决、客观失败、纠正失败、接受但 synthesis 失败。
  - **AY-4**：双口径评测 `dual_metrics_14191/1`：raw（模型提交标签，保留校验失败诊断）与 formal valid（仅接受裁决计对、主动 Uncertain 分母弃权、失败/格式/运行系统失败分母、synthesis 失败保留检测并单列）；IoU/命中分母为全部 edited 图缺失=0；`analyze_validation_pipeline_14189.py`/`analyze_original_image_context_14185.py` 输出双口径。
  - **AY-5**：离线验收：1340/3042 回放 0 错误，移除 15 misattributed_value+2 misattributed_field，唯一新增真实 region_citation，无新增合法引用误报；1111 轮 issue_to_pass=2/pass_to_issue=0、threshold 计数不变；A0/A1 16 raw==valid，A2 formal overall 11→10、system failure 1、correct local 3（FP4→3+显式系统失败1）；全量 pytest 2185 passed, 6 skipped, 2 warnings。
- **AY.2 遗留/风险**：
  - 历史旧兼容规则、ReviewPlanner/完整 FinalizationSnapshot 等 AX-10/11/12 遗留仍在；本轮不改提示词/候选策略/阈值/专家权重，未跑 60/80/SFT/原200/新260；后续真实60/80性能与采纳问题归 §14.192/§14.193 评估，不得用校验修复替代模型能力结论；`utils/evidence_ledger.py` 仍为启发式文本绑定，新增歧义标记只覆盖多专家同分句无唯一归属情形，不保证自然语言全覆盖。


### AZ. §14.191 hotfix2–§14.193 A1-Fix 60图与跨域80图对照最终记录（2026-12-24）

- **AZ.1 已确认/已解决**：
  - **AZ-1（hotfix2）**：EvidenceLedger `_number_field_role` 的比较括号场景（如“概率 0.251（低于其诊断阈值 0.5）”）不再把实测概率误判为 threshold 归属；新增回归测试；历史1340回放进一步移除6条同型历史 `misattributed_field` 误报，最终移除总计 misattributed_value 15 + misattributed_field 8、唯一新增真实 region_citation 1，0 错误；core556 pass1192/1382、extended1340 pass2515/3042，1111轮子集 issue_to_pass2/pass_to_issue0；A2 16 raw overall11→formal10/local P.4286→.50/F1.400→.4286/system failure1；全量 pytest **2186 passed/6 skipped**。
  - **AZ-2（60图）**：A1-Fix完整60/60；16图与A1 original逐字一致；相对main A0：overall50→51、TP9→13/FN9→5/F1.6207→.7222/loc_hit9→11/IoU .3765/.3271→.4750/.4047，但local正确38→36（FP2→5、8 gain/10 loss）、精确率.818→.722；主动调查/效率提升（首裁前局部测量19→31、仅PROBE首裁41→29、LAST CHECK反馈85→67、input−12.75%、generated−10.09%、wall−8.66%、吞吐+9.48%）；强证据onGT采纳85.7%→100%但非编辑区strong误采9.1%→30%。
  - **AZ-3（80图）**：B0/B1全部完成（80×2，0失败/OOM），主指标76：B0 overall40/local37/TP11/FP0/F1.3859；B1 overall43/local36/TP10/FP0/F1.3572（overall+3、local−1）；face 13→17/TP5→7，AIForge 7→8/TP1→2，DocTamper仍1/8，natural 19→17；编辑46专家定位hit35但26未采纳，专家高响应错定位10；CAT-Net仅补双专家均漏1例（f8a…OpenForensics），不建议默认接入Agent，仅文档/复制粘贴/人脸高风险门控或离线DTD补充；resized14改善但存在数据集confound不能因果归因；成本 elapsed−11.5%、wall−6.98%、input−5.09%、generated−13.99%、吞吐+7.5%。
  - **AZ-4（工程/工作台/报告）**：60/80全部accepted、0 system failure、0 silent report rewrite、input audit 0 violations；B1无ledger数值/归属误报，仅1次measurement_state纠正（b705 pass_after）；主指标76 intermediate objective issue checks32/30 sessions（最终pass76/76，0 adopted issue）；hotfix2 1002重跑后accepted且仍如实计错（Real/Not tampered vs truth Fake/Tampered）；统一动态HTML工作台140卡片+869资源、0 missing；最终报告10问与数据/提交节点见 `REPORT_FINAL_14192_14193.md`/`plan.md §14.193`。
- **AZ.2 遗留/风险（不阻塞本轮停止点）**：
  - **AZ-5（中）**：hotfix2说明自然语言 role 绑定仍为启发式，后续宜结构化 claims/来源引用而非继续扩正则；B1中间objective校验仍出现 local_judgment_without_measurement 等候选级问题（虽最终全通过），提示/状态措辞与校验规则边界需在后续提示统一阶段收敛。
  - **AZ-6（高，模型能力/策略）**：主瓶颈为证据采纳/视觉解释与过度弃权：80图26张专家定位正确未采纳、10张专家高响应错定位、11张local Uncertain；60图非编辑区strong误采提高至30%、local正确−2；自然域/DocTamper/FFHQ-Diffusion仍弱；这些属提示/采纳策略/SFT范畴，不能用控制器硬改标签掩盖。
  - **AZ-7（中，数据/评测）**：60/80小样本且未做显著性检验；resized与数据集分布 confound；CORD4仅观察未计主指标；A1-Fix与main差异为§14.188/189/191合并效应（16图逐字一致只能排除干净轨迹受ledger修复影响）；B0旧evidence_check失败仍被接受、存在工具状态前缀与legacy校验口径，后续旧兼容清理（AX-10/11/12）仍需推进。
  - **AZ-8（下一步建议）**：有条件推荐 A1-Fix 作为下一轮200/260候选Base并保留main配对对照、双口径统计与工作台人工复核；若目标偏局部精确率/自然域，需先校准非编辑区强候选误采与过度弃权。按任务停止在60+80完整节点，等待 review；不合并 main、不运行原200/新260、不开展 SFT、未 push。

---

## BA. §14.194 全面复盘：历史问题清单重新整理、剩余风险与后续五类工作（2026-12-24，分支 `codex/deep-a1-validation-fix`，未合并 main）

> 只读复盘，未改运行时代码/未重跑 MLLM 或专家/未 SFT；详细证据见 `sft_data/deep_validation_review_14194_20261224/REPORT_14194.md`、`analysis/controller_reaudit.json`、`natural15_analysis.json`、`fp60_analysis.json`、`abstention_classification.json`、`investigation_pim_analysis.json`、`version_hotfix_consistency.json`。历史 §AR–§AZ 编号与内容保留；本节按状态重新整理完整清单并加入 §14.194 新编号 BA-1..BA-12。

### BA.1 已解决/已验证（保留历史编号与证据）

- **AX-1/AT/AV（上下文与 trace）**：原图/初始任务全程保留、首轮与 A0 一致；P-01/P-14 已完全修复；60/80 context audit 0 violations/0 load failures；快判真实回归仍未做（见 BA.2）。
- **AY-1/AY-2/AZ-1（EvidenceLedger 归属）**：§14.191 顺序候选/field_owners/括号分句/裸专家数值修复；hotfix2（`7fc5e05b`，`utils/evidence_ledger.py:_number_field_role` 比较动词防 threshold 误归属）修复 1002 与历史6条误报；1340 回放总移除 misattributed_value 15 + misattributed_field 8，仅新增真实 region_citation 1，0 错误；B1/A1 运行期无 ledger 数值/归属误报；1002 用 hotfix2 重跑并 accepted/pass/synthesis，旧失败 trace 归档；离线回放确认其余 pre-hotfix 样本无改变（B1 eval30 c5f20 旧逻辑会误报但实际运行 hotfix2 已 pass，无需重跑）。
- **AY-3/AY-4（结案与双口径）**：`final_status_14191/1`、`dual_metrics_14191/1` raw/valid、loc_hit bbox IoU≥0.1、local_fn 显式单列；60/80 raw=formal、0 system failure。
- **P-04/P-07/P-14（采纳/报告/单源）**：`ValidationCandidateManager` 合格才 adopt；report 逐字保留/无前缀/无硬编码 fallback（A1 60/60、B1 80/80 report_check `(True,False,False)`）；对象/日志/trace 单源；旧 B0/A0 前缀只读历史。
- **AZ-2/AZ-3/AZ-4（60/80结果与工作台）**：A1-Fix 60 全部 accepted；B0/B1 80全部 accepted；60 overall 50→51/local TP9→13、FP2→5、F1 .6207→.7222、loc_hit9→11；80主指标76 overall40→43/local37→36/TP11→10/F1 .3859→.3572；成本/吞吐改善；统一140卡片工作台0 missing；本轮 §14.194新工作台48卡片/624资源/0 missing/zip 8.77MB。

### BA.2 部分解决/仍待收口（控制器与校验；沿用 P 编号 + 新编号）

- **BA-1（高，新；P-02/P-15/P-23）未测专家负向结果声明漏检**：`state_machine/validation_pipeline.py:283 _tool_claim_finding` 只检查 measured→unmeasured/failed→positive/uncalled→positive，不检查 uncalled→negative。真实案例：`autosplice__51724__authentic` A1（order trufor，无 PIM token）写“PIM尚未测量，但…PIM未在请求区域复现异常”，`objective_facts status=pass`、`evidence_check pass`、final accepted。风险：可虚构未调用专家阴性/复核结果规避状态校验；建议结构化 claims 或扩展未测工具否定语义校验（保留“不测局部/尚未测量/计划”等能力/条件句），并加入回归。**A类合并前必修**。
- **BA-2（高，新；专项12）快判未回归且 objective 常开影响 fast**：`controller.py:5619` `evaluate_objective_facts` 对 v3 accepted 含 fast 常开，缺陷会入 6837 证据纠正消耗 fast model turn/记 validation failure；`_state_note` fast/deep 共用，模型可见状态文本已变；validation_pipeline/candidate/final_status 对 fast 新增记录字段；现有单测仅覆盖结构（`test_validation_pipeline_14189.py:752`/`test_legacy_fast_policy`），无真实 fast 小跑对照。风险：快判吞吐/行为/预算回归未测；建议合并前真实 fast 小集对照+mode gate/预算边界决策。**A类合并前必修**。
- **BA-3（中，新；P-09/P-23）PIM候选语义与无可靠性**：51724 A0 PIM token `candidate_regions` 仅 c1/c2 且 `sources=['trufor']`（合并候选）；PIM token 无可靠性图，Glide PIM c1 .838/area16.4%/strong=false 被模型当支持；建议 PIM token 仅暴露自有候选，merged candidates 显式标注仅空间关系，无可靠性显式；PIM 高响应 ≠ 高可靠性。**A/B类工程修正 + C类提示**。
- **BA-4（中，新；P-08/P-10/P-11/P-18）提示冲突/重复/死常量/Prompt非单源**：`mllm/message_builder.py` 与 main逐字相同；冲突计数：相互印证1、相互验证1、共同支持3、交叉验证1、不要写成相互印证1；`controller.py:30 SYSTEM_PROMPT` 未用、`message_builder.py:55 TOOL_ACTIONS` 未引用、`FORENSIC_SYSTEM_PROMPT`/`config.py:174 SYSTEM_PROMPT`/`restore_fast_prompt` 仍留；提示/状态/证据文本重复负担大。风险：采纳/自然解释口径摇摆（自然15 d079/118750 拒强 vs FP 0824/51724/Glide 升级）、上下文膨胀；建议 PromptBuilder 单一来源+清死常量+统一同区/反证/强候选语义并配对验证。**B/C类**。
- **BA-5（中，新；P-03/P-13/P-17/P-20）coverage 双角色/legacy regex 并行/生命周期未收口**：`utils/coverage.py:327 coverage_issues` 兼客观标签/覆盖与主观充分性；`controller.py:1387 _local_closing_gap` 与 `validation_pipeline.py` 并行；legacy `coverage_check/certainty_check/verdict_validation/evidence_check` 字段并存；`spatial_evidence_audit.py:577` lazy import controller 私有函数；`FinalizationSnapshot` 单一对象/写入口未完成；旧 B0/A0 report 前缀只读历史。风险：多反馈/时序/优先级/审计耦合；建议 ReviewPlan/FeedbackPlanner、拆 coverage、抽公共纯模块、FinalizationSnapshot。**B类**。
- **BA-6（中，新；P-12/P-19/P-21）legacy halting/接口/自主权契约**：`halting.py/v2` 与 `halting_v3.py` confidence 字段共存；ToolExecutor/Evidence 接口未统一；无显式 mutation contract（目前报告不改写/raw保存已实现，但兼容 `_attach_joint_fields`/`finalise_overall_truth` 仍需约定）。建议冻结旧字段/版本化投影/显式契约。**B类**。
- **BA-7（中，新；AZ-5/AZ-7/限制）评测与口径**：60/80 小样本无显著性；eval30 14 resized 与数据集分布 confound；A1-Fix 与 main 差异为 §14.188+§14.189+§14.191(+hotfix2) 合并效应；1002旧失败trace物理残留（loader按records去重）；旧 B0 main stored status pass78/pass_after1/failed1 与旧 evidence_check 口径；历史独立 PIM 缓存非模型补测行为、不能当必改判证据。**报告/基线登记须保留限制说明；新测试/基线前不混用旧口径**。

### BA.3 未解决（能力/领域/策略/长期项）

- **BA-8（高，模型能力/策略；P-22/P-23/AZ-6）证据采纳与视觉解释瓶颈**：80主指标76 编辑46中专家定位命中35，**26张定位正确未采纳**、10张专家高响应错定位；60非编辑区 strong 误采 9.09%→30%；自然15 0/15（A类专家未定位7、B类高响应低可靠5、E类强证据被自然解释2、G类双专家同区未达强1）；原60局部FP 5（A0 2→A1 5，新增3/保留2/消除0）。核心：强/非强候选与自然结构/水印/反光/整图生成伪影校准、合理弃权、PIM价值判断。**C类提示 + D类SFT优先，不用控制器硬规则改标签**。
- **BA-9（高，领域/数据；P-25/AZ-6/AZ-7）专家域定位与数据集限制**：自然域 FakeFlickr/COVERAGE 旋转/平移/缩放/小幅填充专家常未定位（自然15 A类7张，PIM亦常未命中）；DocTamper仍1/8、FFHQ-FM-Diffusion 弱（21781/41624/24564/9442等）；CAT仅补双专家均漏1例（f8a…OpenForensics）；resized confound。需更强/换域专家、新数据集/标准化与正式 hold-out。**E类**。
- **BA-10（中，模型/提示；P-24）坐标 XY/YX 与空间语义**：区域/同区解释仍依赖启发式文本+bbox匹配；坐标顺序偏差需提示示例/结构化 adapter/独立评测，不改内部约定。**C/D类**。
- **BA-11（中，模型/校准；BA-8）合理弃权分类**：58 arm-case（primary55）：Unmeasured3、Insufficient21、Conflicting2(primary)/3(all)、Unresolved24、Unnecessary5(primary)/7(all)、Unavailable/Budget/System failure 0；Unnecessary5=081 original、eb70 A1、81a B0、3ec3 B0/B1；Unmeasured3=9e37 A1、3a0c B1、a0ed B1；边界五问（已测无异常≠可判Not tampered；异常低可靠需PIM但不保证；肉眼无痕不能排除强专家证据；工具无解可保留Uncertain；已测量≠充分证据）需在提示/SFT与验证语义收敛，禁止加硬规则改标签。**D类**。
- **BA-12（长期，P-25）SFT/校准与新200/260评测**：本轮未训练/未跑新260；建议 A类工程小修+fast回归 → C类提示/证据语义校准配对验证 → 小步SFT/偏好校准 → 新200/260 hold-out双口径+工作台复核；60/80不作混训数据。**D/E类**。

### BA.4 后续五类工作清单（A–E）

- **A（合并main前必须修）**：BA-1 未测专家负向声明校验；BA-2 fast 真实小跑回归与 objective/turn/预算边界；BA-3 PIM token 自有/合并候选语义；BA-5 旧兼容/coverage/local_closing 口径冻结与回归；确保 hotfix2/1002 统计与旧 trace archive loader 回归；全量 pytest+60/80重算一致。
- **B（合并后可整理）**：BA-4 PromptBuilder 单源/死常量清理；BA-5 ReviewPlan/FeedbackPlanner/coverage 拆分/FinalizationSnapshot/审计纯模块；BA-6 legacy halting/接口/自主权契约。独立提交+离线回放+单测。
- **C（现有证据投递/提示词可改善）**：统一强/非强候选、同区、自然结构反证、已测vs充分、PIM无可靠性/候选来源语义；减少冲突与重复；小样本配对验证（正反例来自自然15、FP、正例、弃权边界）；不写死控制器标签。
- **D（更适合SFT）**：强/非强有效证据采纳、自然边缘/水印/反光/整图生成伪影排除、合理弃权、PIM价值/阴性语义、区域同区解释；用正反例构造偏好/校准数据。
- **E（专家能力/数据集限制）**：自然域专家定位/换域专家、DocTamper/FFHQ-Diffusion弱项、CAT互补有限、resized confound、小样本/显著性、新200/260 hold-out；不能用控制器/提示凭空解决。

### BA.5 最终七问（§14.194）

1. **是否值得整体合并 main？** 有条件暂缓：工程（统一状态/客观校验/报告不改写/双口径/冻结 synthesis/上下文保持/效率）有价值，但当前 HEAD 先修A类（fast真实回归、未测负向声明、PIM候选语义、旧兼容口径）再考虑合并；不按当前直接整体合并，合并需保留 main 配对与回滚点。
2. **哪些检测变化可归因工程修复？** 可归因：§14.188 统一 state note 纠正“已测/未测/权限/预算” → 首裁前局部测量19→31、主动补测15→28、LAST CHECK退回/checks 47→30/111→77、60 overall+1、效率/token/wall 改善；不可归因单一/不等于教会视觉：60 local TP+4/F1+0.10/IoU+0.10 与主动 TruFor/采纳变化同时发生；80 overall+3/local−1、face/AIForge改善与自然域0/15主要是合并效应+模型采纳/视觉解释+专家定位；首轮60/80逐字一致只证明干净轨迹未受 ledger 修复影响；hotfix2仅修误报1002/c5f20不改正确性。
3. **为何原60局部提高但跨域自然0/15？** 原60较易目标（AutoSplice/EditBench/GenImage）受益于更早主动 TruFor/强同区采纳；自然15是 FakeFlickr/COVERAGE 细微/几何变换，专家常未定位（7 A）或高响应低可靠/非强（5 B），模型在自然场景更易用“无可见痕迹/自然纹理/光照/压缩”拒证据（d079/118750/815/7f16），A1 还失去 A0 4张 Tampered→Uncertain/Not tampered；核心是领域专家定位+模型采纳校准/提示，而非统一状态单点错。
4. **当前最主要瓶颈？** 模型证据采纳/视觉解释与合理弃权校准（80图编辑46专家hit35但26未采纳、10高响应错定位；自然15 0/15；60非编辑区strong误采30%；d079/118750强证据被自然解释拒、0824/51724/Glide自然结构升级）；其次自然域专家定位7/15与提示/校验语义（未测PIM负向声明、PIM合并候选、提示冲突、fast回归）。
5. **正式基线前必须解决哪些控制器问题？** A类（BA-1/2/3/5）：负向未测声明校验、fast真实回归/objective预算边界、PIM候选语义、旧兼容/coverage/local_closing口径冻结与回归、1002/hotfix2/旧trace loader回归、全量pytest+60/80重算一致。
6. **下一步提示词/SFT/新260顺序？** A类工程小修+fast回归 → C类提示/证据语义校准（用正反例配对验证，不改标签）→ 依据收益小步SFT/偏好校准 → 新200/260正式双口径评测+工作台；不先SFT、不混用60/80训练、不未修A类直接新260。
7. **若继续优化≤3项最高优先改动？** ①工程正确性：F-1负向未测声明校验 + F-5 PIM候选语义 + fast真实回归；②提示/SFT校准：强可靠证据不得被“无可见痕迹/自然纹理”排除，自然边缘/水印/反光/整图生成伪影不得升级为局部Tampered；③PIM/弃权路由：按证据价值调用/解释PIM阴性（历史缓存非必改判）、区分Unmeasured/Insufficient/Unresolved/Unnecessary并校准合理弃权。

---

## BB. §14.195 专家证据校准离线研究新发现与分类（2026-12-24，分支 `codex/deep-a1-validation-fix`，只读；未改运行时）

> 保留历史 §AR–§BA 全部编号与结论。本节只登记本轮新发现，严格区分【已证实工程缺陷】【评测/审计口径边界】【专家能力限制】【模型能力问题】【待验证假设】；全部证据见 `sft_data/expert_evidence_calibration_14195_20261224/REPORT_14195.md`、`mllm_evidence_adoption.csv`、`cases_14195.json`、`CONTROLLER_AUDIT.md/§BA`。

### BB.1 已证实的工程缺陷/验证漏洞（下一阶段工程修复；本轮不改）

- **BB-1（高，工程/验证；与 P-02/BA-1 同族，新增“虚构预算/工具限制”变体）**：`b2ca746917ec74921c37` B0（cross80 main，order `["probe","trufor"]`，PIM可调用、预算未耗尽）reasoning 写“当前预算和工具限制下，无法调用 PIM 进行补充测量”，无实际PIM调用/预算耗尽证据；`validation_pipeline`/objective/evidence_check 未拦截此类**虚构能力/预算限制**。风险：模型用不存在的资源限制为跳过复核/弃权辩护，掩盖潜在可补测证据（独立PIM在该样本有同区命中）；建议在 claims/状态校验中扩展“未调用工具的能力/预算/权限声明”与 tracker 可调用名单/预算事实核对（与未测阴性声明一起做，保留“PIM不测局部/尚未测量/计划”等合法句）。
- **BB-2（中，工程/审计；实际调用 vs 离线缓存语义）**：`7f1614ff5ac79928a721` B1 实际 order `["probe","trufor"]`、PIM未调用（`pim_called=false`），但独立历史PIM缓存有命中；报告/工作台必须明确区分“实际调用专家”与“离线历史缓存”，不能把离线PIM命中当成B1已收到双专家证据。另该样本 B1 LAST CHECK `candidate_exclusion` 记录 `allows_retest=True`、`applicable_tools=['pim']`、`action_permission='retest_or_rewrite'` 但 `after_check='concluded_without_new_measurement'`，模型未补测也未采纳正确证据；建议审计/反馈层区分“模型自主选择不补测”与“工具/预算不可用”，记录跳过理由/潜在价值（不自动改标签）。
- **BB-3（中，工程/评测边界，新；已有BA-1同源）**：`autosplice__51724__authentic` A1 未调用PIM却负向称“PIM未在请求区域复现异常”，objective/evidence_check pass（§14.194 BA-1已登记，本轮再次在证据矩阵/工作台核实：PIM图是离线缓存，实际pim_called=false）。与BB-1共同说明自然语言负向/资源限制声明仍缺系统化校验；建议结构化claims/运行时可见状态引用。
- **BB-4（中，评测口径边界）**：`d721a0f013541a565768`（DocTamper）B1 引用c1与交付候选匹配、local Tampered正确，但 bbox IoU GT = 0.036（<项目 loc_hit 0.1阈值）而 mask IoU GT = 0.134（≥0.1）；当前单一 bbox≥0.1 会把部分命中的细长文档编辑判定位未命中。建议报告/后续评测并列 bbox/mask IoU≥0.1/0.3/0.5与GT覆盖率，避免把 bbox 粗命中或任意像素交集当唯一准确口径（非必须修改主指标，但需透明）。
- **BB-5（中，工程/候选投递边界）**：`81500121f77e9da1c737` B1：独立TruFor raw有命中GT的候选（非强/多候选），但B1实际交付候选未包含该正确命中区域（I类 flag）；`trufor_candidate_metrics` 显示top1 rank候选≠最高response候选在329样本中101个、PIM中54/316；候选top-N/排序/合并投递可能丢失正确证据。建议核查 top3/排序/合并边界，保留top-k及交付差异审计；不直接改标签。

### BB.2 专家能力/数据限制（非控制器可凭空解决）

- **BB-6（高，专家/数据）**：编辑124中TruFor命中91/124（73.4%），PIM命中83/124（66.9%），共同70，union104（83.9%），**both miss 20/124（16.1%）**；DocTamper TruFor命中1/8、PIM4/8；旋转/缩放/平移/自由变形（COVERAGE/a723/9680）及小面积/生成式细编辑（FakeFlickr/FFHQ-Diffusion）专家定位弱；PIM在文档/OpenForensics有增量但整体有限。需要更强/换域专家或数据集/训练，不应靠控制器硬判。
- **BB-7（中，专家/阈值限制）**：TruFor编辑候选 response≥0.75 & reliability≥0.60 硬阈值漏掉大量非强真命中（016/024/67476/46335/26d2/779d等；edited TruFor候选rel<0.6 hit51/1065=4.79%，非零）；可靠性全局非单调（rel vs maskIoU Spearman −0.20）；PIM 0.70–0.90有参考价值（hit44.7–63.3%）但FPR高（0.42–0.50），PIM无可靠性；阈值/分档未被独立留出校准。需分级/软证据+校验，不宜把0.75/0.60/0.90当概率或唯一边界。
- **BB-8（中，数据/评测）**：数据池340唯一/可监督336（124编辑/212未编辑；CORD4无真值），已多次用于项目迭代（60探索、200/80验证非独立），各数据集/掩码语义异质（FakeFlickr request/OpenForensics face_region/DocTamper text/COVERAGE forged等），eval30 14 resized与数据集构成confound，PIM/融合同区非统计独立；阈值扫描/逻辑回归探索结果不可包装为正式泛化成绩；需新独立留出（本轮未读新260/2000）。

### BB.3 模型能力/校准问题（提示/SFT优先；不写控制器标签规则）

- **BB-9（高，模型能力）**：MLLM strong命中真实位置18例中错误拒绝5/18=27.8%（d079/118750/41624/815等），强错位12例中错误接受Tampered4/12=33.3%（836/081original等强自然结构/水印）；非强命中正确采纳仅6/21=28.6%，非强未命中错误接受5/85（51724/0824/Glide等自然反光/无可靠性PIM升级）；primary136 Bflag21、G6、D5、J3；说明模型证据采纳/视觉反证/弃权一致性不足，很多失败并非专家未定位（如d079/118750/41624/815专家命中）。
- **BB-10（高，模型能力/阈值依赖）**：73/136样本报告/推理明确出现“未达强/非强”措辞，其中65/73最终Uncertain/Not tampered（89.0%）；同时仍有6例非强综合正确（E/F：67476/024/016/46335/26d2/779d）和081edited采纳非强onGT候选避开强水印候选；说明既存在阈值依赖/机械弃权，也存在有效综合能力；MLLM相对固定规则label-only净收益为负（vs TruFor strong −17、PIM strong −8、dual any −5等），label+loc仅对dual any +3；不能宣称MLLM相对简单规则稳定正净收益。
- **BB-11（中，模型能力/引用）**：标签对但证据/定位错 J=3（55762引用bbox IoU .041/mask .042；026 bird引用offGT水印c2遗漏onGT c1；d721 bbox/mask口径边界）；PIM实际调用9/136但0 new hit，未调用new PIM hit10（理论覆盖缺口），说明自主路由与证据引用需校准，补测数量不等于改判收益。

### BB.4 待验证假设（不放运行时，需新独立数据/配对实验）

- **BB-12**：双专家同区+分级软证据（保留strong高精度档，0.7–0.9/PIM中等响应/低可靠高响应作为复核证据）可能改善召回与采纳，但同区非独立/未编辑双高响应9例/双非强同区FPR.486，必须先做提示/SFT小规模配对与独立留出验证；不能直接上线融合公式/改阈值或用角色权重硬编码。
- **BB-13**：`case_14195` 与工作台仅离线证据；历史PIM/专家缓存命中不能证明模型补测后会改判（7f161 B0实际调用PIM仍Uncertain；21781 PIM命中但模型拒；9680实际PIM仍Not tampered）。任何“PIM补测/同区支持提升”的收益需以真实新轨迹验证。

---

## BC. §14.196 正式基线冻结后的完整问题清单与状态重整理（2026-12-24，main `baseline-14.196`）

> 保留 §AR–§BB 全部历史编号与依据，不删除/重写旧结论。本节按“验证层级”重标状态，合并重复事项并关联旧编号；同一问题不过度重复登记。状态标记：**[U]** 已修复+单元测试；**[R]** 已通过历史离线回放；**[M]** 已通过真实模型运行验证（注明版本）；**[P]** 部分解决/保留边界；**[N]** 尚未解决。真实模型验证须注意 A1/B1 的版本注记（见 `docs/BASELINE_14196.md` §6）。

### BC.0 验证层级与已关闭/保留边界的工程项（不因重构整批标解决）

- **[U][R][M] §14.188 统一调查态（AW/AX/AY/AZ；`7cabd4cb`）**：InvestigationTracker 会话独立、工具事件更新、Measured/Unmeasured/Unavailable 与 Uncertain 分离、状态快照/冻结一致。证据：`test_unified_investigation_state_14188.py` 等专项 158 passed；556 sessions 离线回放旧/新测量/Failed/归因/主判定 0 差异、证据保留 556/556、多专家 489/489、tool_status mismatch 0、旧状态注记矛盾 394 已纠正；真实运行 A1 60/B1 80 起效。**边界**：状态注记文字已变化但 fast 尚未在当前版本实测（BA-2）；旧兼容字段仍在（BA-5/6）；负向/资源限制自然语言声明仍漏检（见 BC.A）。
- **[U][R][M] §14.189 客观事实校验与统一结案（P-02/P-04/P-07/P-14/P-15/P-23；`d1d347cf`）**：独立于 LAST CHECK、覆盖正常/重交/纠正/forced/extra final-only/emergency 路径、测量/工具/归属/候选/标签一致性、预算反馈合并与单次 extra final-only、不静默改标签、失败保留原输出。证据：`test_validation_pipeline_14189.py`、`test_final_validation_budget_14169.py` 等；扩展回放 1340 sessions/3042 rounds 新检出 6 sessions/8 rounds 均真实事实矛盾（核心 556/1382 新检出2真矛盾）；真实运行 A1 60、B1 80 0 system failure、0 protocol/validation failure（60 A1 format retries 6 正常重试）。**边界**：与 LAST CHECK 职责仍有重叠（BA.1）；未测负向/虚构限制未拦（BA-1/BB-1）；复杂自然语言数值边界未扩大修（BC.A）。
- **[U][R][M] §14.191+hotfix2 数值归属与引用（AY-1/AY-2/AZ-1；`9b9f8227`/`7fc5e05b`）**：Expert实测值/阈值/图级分数/响应/可靠性/面积/候选/bbox 归属；hotfix2 防实测概率误判阈值；1340 回放移除误报 15+8、仅新增真实 region_citation 1、0 错误；B1/A1 无 ledger 误报，1002 用 hotfix2 重跑 accepted/pass/synthesis。证据：`test_evidence_ledger_binding_14191.py` 等。**边界**：复杂自然语言隐含归属/引用边界仍在（BC.A1），不宣称自然语言理解已解决。
- **[U][R][M] §14.191/§2.5 终态与双口径统计（AY-3/AY-4；`9b9f8227`）**：`final_status_14191/1`、`dual_metrics_14191/1` 区分有效裁决/主动 Uncertain/未决/工具/格式/引用/标签失败/预算/超时/强制结案/额外纠正；raw=valid 同分母、失败不排除；`test_final_status_metrics_14191.py`；60/80 0 system failure。**边界**：历史旧记录口径差异（F-7/BA-7）须保留注记，不追溯改写。
- **[U][R][M] 报告原文保护/纠正采纳（P-04/P-07/P-14；`7cabd4cb`/`d1d347cf`）**：ValidationCandidateManager 合格才采纳；无效纠正不覆盖有效裁决；无前缀静默添加/工具状态改写；synthesis 不改判决；A1 60/60、B1 80/80 report_check `(True,False,False)`、0 前缀；报告原始/纠正/最终/失败区分。**边界**：旧 A0/B0 历史前缀只读保留；对象单一写入口/契约仍可整理（BA-5/6）。
- **[P][R] 上下文与匿名路径（AX-1/AT/AV；P-01/P-14）**：原图/首任务全程保留、60/80 context audit 0 violations/0 load failures 已验证；历史 full visual_artifacts 路径泄露旧版本问题已登记，不追溯认定模型利用标签，新基线沿用匿名路径；新正式运行沿用检查。

### BC.A 控制器与工程遗留（完整活跃清单）

1. **[N] 复杂自然语言中的数值归属与引用校验边界（AY-1/AY-2 剩余边界；P-12/P-19/P-21/BA-6）**：结构化归属已修，但隐含比较、多句指代、裸数值/阈值自然语言仍可能误拒或漏拦；需继续收集自然语言边界案例，禁止无测试扩解析器；不与已关闭结构归属混淆。
2. **[P] 客观验证与 LAST CHECK 职责重叠（BA.1/BA-5；P-02/P-03/P-13/P-17/P-20）**：objective/coverage/local_closing/LAST CHECK 反馈仍多路径；`utils/coverage.py:coverage_issues` 兼标签与充分性；legacy `coverage_check/certainty_check/verdict_validation/evidence_check` 字段并存；`spatial_evidence_audit.py` lazy import controller 私有函数。已有统一结案与测试，但拆 ReviewPlan/FeedbackPlanner、公共纯模块、FinalizationSnapshot 单写入口尚未做（B类整理，独立提交+回放）。
3. **[N][高] 工具可用状态与模型自然语言声明不一致（BA-1/BB-1/BB-3；P-02/P-15/P-23）**：`validation_pipeline._tool_claim_finding` 只查 measured→unmeasured/failed→positive/uncalled→positive，不查未调用工具负向声明（51724 A1 “PIM尚未测量但…未复现异常”仍 pass）与虚构预算/工具限制（b2ca7 B0 “预算和工具限制无法调用PIM”仍 pass）。可虚构阴性/资源限制规避校验；需结构化 claims/能力-预算声明与 tracker 可调用状态核对，保留条件句/未测说明，补正反例单测+回放。**本轮未改，继续高风险。**
4. **[P] 旧兼容状态/重复分支/legacy fallback 未清理（BA-4/BA-5/BA-6）**：`SYSTEM_PROMPT` 死常量、`TOOL_ACTIONS` 未引用、`FORENSIC_SYSTEM_PROMPT`/`restore_fast_prompt` 残留；`halting.py/v2` 与 `halting_v3.py` confidence 字段共存；ToolExecutor/Evidence 接口与 mutation contract 未统一；旧 `_attach_joint_fields`/`finalise_overall_truth` 兼容。功能已通过测试/运行，但单源/契约清理未完成（避免在策略调整前大改）。
5. **[P] 快判未在当前版本真实回归 + fast/deep 行为差异（BA-2；专项12）**：统一 `_state_note` 与 fast objective 常开（`controller.py:5619`）已进入基线，单测/结构测试覆盖，但无当前版本 fast 真实小跑；fast 预算/turn/纠正/失败边界实际影响未量化。**§14.198 强制门禁**；在实测前不能宣称 fast 吞吐/行为不变。
6. **[N/P] PIM 候选语义与无可靠性暴露（BA-3/BB-5；P-09/P-23）**：PIM token 的 `candidate_regions` 仍可能只含 merged（sources=['trufor']），PIM 无可靠性图但可被模型当支持；815 类正确候选可能因 top-N/排序/合并未投递。候选投递/来源语义未改（本轮不调策略）；列为 §14.197 优先工程/提示校准项。
7. **[N] Prompt 非单源/同区与反证措辞冲突（BA-4；P-08/P-10/P-11/P-18）**：同区/印证措辞冲突与死常量仍在；本轮明确不改提示词。§14.197 优先替换冲突提示，不新增大量控制器规则。
8. **[P] 评测/审计口径边界（BA-7/BB-2/BB-4/F-7）**：60/80 小样本无显著性；A1/B1 混合版本注记；旧 A0/B0 stored status/pass_after/failed/前缀口径与旧 evidence_check 只读保留；`eval30` 14 张 resized confound；d721 bbox IoU<0.1 但 mask IoU≥0.1 的单一 bbox 阈值边界；实际调用专家与离线历史缓存必须分开（7f161 B1 未调用 PIM）；离线缓存命中不等于补测改判收益。已通过文档/双口径/工作台标注，不修改历史记录。
9. **[N] 坐标顺序/空间语义启发式（BA-10；P-24）**：XY/YX 与区域同区解释仍依赖文本+bbox 启发式，需后续提示示例/结构化 adapter/独立评测，不改内部约定。
10. **[N/P] 其他未采纳实验与独立分支边界**：§14.190 未纳入；历史独立调查阶段重构、首调/停止策略未过完整回归不合并；后续若重提，需单独证明。

### BC.B 局部专家证据采纳与合理弃权（完整活跃清单）

1. **[N] TruFor 图级分数尚未充分用于局部存在性判断（BA-8/BB-7；P-22/P-23/AZ-6）**：图级 `image_score>=0.5` 离线 TP72/FP24/FN52/TN188 F1.6545、召回较高，真实图误报16/129、纯生成未编辑误报8/83；`>=0.8` 59张中54张确有编辑；不能固化为运行时标签，但当前证据使用/职责未充分区分（§12.2）。
2. **[N][高] 高可靠高响应且定位正确证据被视觉直觉否决（BA-8/BB-9；P-22/P-23）**：strong 真命中18例中错误拒绝5（d079/118750/41624/815等；强证据被“自然/无痕/纹理/光照”解释排除）；60 非编辑区强候选误采 9.09%→30%。§14.197 核心校准。
3. **[N] 强候选阈值被 MLLM 误解为判定必要条件（BB-10；BA-8）**：73/136 报告出现“未达强/非强”，其中65/73最终 Uncertain/Not tampered（89.0%）；仍有6例非强综合正确与081edited非强onGT例，说明阈值依赖+可利用综合并存；0.75/0.60/0.90 不是概率，不得直接当唯一门槛。
4. **[N] 中低可靠性正确候选未被合理利用（BB-7/BB-10/BB-11）**：TruFor rel<0.6 的编辑命中候选仍占一定比例（51/1065）；PIM 0.70–0.90 有参考值但 FPR .42–.50；非强命中正确采纳仅6/21=28.6%。可靠性全原始候选与 mask IoU 负相关(−0.200) 受极小候选不均衡影响，Top1(+0.483)/强响应(+0.551)/大面积(+0.437)仍有参考价值，但不能当独立因果或直接响应×可靠性统一打分。
5. **[N] 中等图级分数与异常区域导致真实图片误报（BA-8/BB-9；补充核对）**：真实未编辑129中图级规则误报16、强候选10；纯生成未编辑83图级误报8、强候选15；60 local FP 2→5（新增3/消除0）、80局部FP已降至0（all80 B1 1/80）；自然结构/水印/反光/印刷（836/081original/0824/51724/Glide等）易过度升级 Tampered。需分口径评价真实图误报/纯生成局部误报/总体真假。
6. **[N] 对自然结构、纹理、水印、印刷内容的视觉解释不稳定（BA-8/BB-9）**：自然15图 0/15 正确，强证据被自然解释拒与非编辑区强误采并存；属模型校准/领域能力，优先提示/SFT，不写控制器标签规则；合理弃权分类（BA-11：Unmeasured3/Insufficient21/Conflicting2/Unresolved24/Unnecessary5 primary）需与验证语义收敛。

### BC.C 主动调查与双专家融合（完整活跃清单）

1. **[P] 首调选择的自主性和视觉疑点利用（BA-8；§14.194 natural15）**：A1 首调 probe 56/trufor 4、only-probe 29；首裁前局部测量 19→31、主动补测 15→28 有改善，但自然域仍有视觉疑点未触发有效 TruFor/PIM 定位；保留 MLLM 自主权限（不强制调用）。
2. **[P] 首裁前主动补测不足与 LAST CHECK 依赖（P-23/AZ-6/BA-8）**：A1 LAST CHECK feedback 67/checks 77/retest 30；PIM 调用少（A1 6/60、B1 primary 3/76）；首裁前有改善但后续仍依赖 LAST CHECK 退回；需校准“证据价值/何时补测”，同时保留合理弃权。
3. **[N] PIM 自主复核有效性未证实（BB-11/BB-13/BA-3）**：§14.195 136 主轨迹 PIM 实际调用 9 但 0 new hit；未调用而离线新命中 10（理论覆盖缺口）；历史缓存命中不等于模型补测后改判（7f161 实际PIM仍Uncertain、21781 PIM命中但拒、9680仍Not tampered）。§14.197 需优化自主复核价值与阴性语义，§14.198/新轨迹验证净收益。
4. **[N] 双专家同区证据理解与过度采纳风险（BB-12/BB-2；P-24/BA-8）**：两位局部专家同区响应不必然确认同一编辑事实，同区非统计独立；未编辑双高响应9例、双非强同区 FPR .486；同区+强 F1 .612仅适度优；禁止直接上线融合公式/硬编码角色权重，须独立留出与配对实验。
5. **[N] 数字/同区引用语义与定位口径（BA-10/BB-4）**：坐标顺序/bbox同区启发式、文档细长区域 bbox vs mask 差异（d721）需透明报告多口径，不改主指标分母。

### BC.D 数据与泛化能力（完整活跃清单）

1. **[N] 文档、人脸等跨域专家能力不足（BB-6/BA-9；P-25/AZ-6/AZ-7）**：124编辑中 TruFor命中91、PIM83、union104、both miss20/124；DocTamper TruFor 1/8、FFHQ-Diffusion 弱；旋转/缩放/平移/自由变形/生成式细编辑定位弱；CAT仅补双专家均漏1例，不能控制器硬解，需换域/更强专家或训练。
2. **[N/P] 超大图缩放与 JPEG-q95 统一处理影响（BA-7/BB-8；eval30）**：eval30 14/30 缩放、16未变，q95/subsampling2与原图差异及数据集构成 confound 未完全消解；基线文档已固定参数与匿名路径，后续评测需保留未缩放/原图敏感性审计。
3. **[N] 既有开发集反复使用导致泛化风险（BB-8/BA-7/BA-12）**：60/80 已多轮迭代/调参使用，不是独立留出；阈值扫描/逻辑回归/CI 仅探索；不能将历史最佳当泛化成绩，也不能混用为训练数据；需新独立数据。
4. **[N] 新260图与正式2000图独立性与数据隔离（BB-8/§14.199/§14.200）**：需核对与已有训练/开发/评测样本、Korus/RAISE-1k 及其他新下载数据集无重叠；400/600/1000分配与真实/生成/局部编辑类型覆盖、公开论文成绩集纳入须在 §14.199/§14.200 冻结方案，本轮未读取/未评测新260/2000。
5. **[N/P] 各数据集标签定义和评测适用范围（BB-4/BB-8）**：FakeFlickr request/OpenForensics face_region/DocTamper text/COVERAGE forged 等语义异质，CORD4无适用标签排除；bbox/mask/loc_hit 对细长/小区域适用性需并列报告；正式评测前冻结各数据集标签口径与适用域。

### BC.E 后续训练及实验（完整活跃清单）

1. **[N] SFT 暂缓（BA-12/BB-3；§14.195 §10）**：本轮不 SFT、不改提示/运行时；先完成 §14.197–§14.198 证据使用/回归，再由正式评测决定是否进入 SFT；不得把 60/80 直接混训。
2. **[N] 当前小规模 LoRA 历史效果有限（任务背景/历史记录）**：既有小规模 LoRA 未带来可确认稳定提升，本基线不加载 LoRA（Qwen3-VL-8B-Instruct BF16 非 Thinking）；后续若重启需独立数据与配对评估。
3. **[N] 是否继续训练需依正式评测决定（BA-12）**：先 §14.198 回归 → §14.199 260 图与版本确定 → 视结果决定是否校准/偏好/SFT → §14.200 约2000图；任何训练/阈值/融合/提示调整须冻结前完成并独立留出验证。
4. **[N] 第四位专家、DTD、CAT-Net 等候选未接入（BB-6/BA-9；P-25）**：当前注册工具池仅 probe/trufor/pim；CAT-Net 历史仅补双专家均漏1例且未过完整回归，DTD/第四专家仅候选，本轮不接入；后续需独立收益/成本/域覆盖证据。
5. **[N] 后续鉴伪策略优化（§14.197 登记，不执行）**：优先替换冲突提示、明确图级分数/区域响应/可靠性职责、校准强证据 vs 视觉、改善 PIM 自主价值与合理弃权，保留 MLLM 自主与最终决策；不在控制器硬编码新阈值/融合公式/标签规则。

## §14.199.2a 公共控制器客观校验修复状态（2026-12-25，分支 `codex/controller-objective-validation-fix`，基于 main `e2ee3d4f`，未合并 main；未真实运行模型）

> 完整报告与产物：`sft_data/controller_objective_fix_14199_2a_20261225/REPORT_14199_2A.md`、`repair_mapping.csv`、`failure17_before_after.*`、`replay560_summary.json`、`new_rejections_review.md`、`certainty_review.csv`、`fast_status_audit.csv`；审计依据：`codex/trufor-evidence-adoption` @ `91e30ea1` `CONTROLLER_FINAL_AUDIT.md`/`repair_plan.md`。

### 已在本轮修复（代码+单测+离线回放；仍缺真实模型回归）
- **P0-1 数值/阈值/指标归属 + 工具价值判断**：EvidenceLedger 阈值作用域（TruFor分档0.2/0.4/0.6/0.8、0.60/0.75、PIM0.90、复合0.75+0.60）、描述性不等式校验、多候选/字段作用域、实测声明优先、unsupported_rule_threshold 反馈精简；`无可用工具可改变此结论` 不再误读工具耗尽；新增 false budget/tool limitation 检查。F17-05/06/08/14 误拒消除；F17-03 真实错归属/F17-15 真实未测矛盾保留；F17-04/07 仍拒（不准确范围/规则误用，需人工/重跑）。对应原 P-12/P-15/P-02/PC-09 部分状态更新为“已修（离线验证）”，真实模型回归待 §14.199.3。
- **P0-2 51724 same-region**：排除“同区可靠性”字段术语/“同区反证”短语，限定否定窗口不跨句；F17-10 不再误判；真正“两位专家共同支持/均在c1发现异常”仍拒绝。对应 BD-1/ENG-01/BB-3/P-09。
- **P0-3 primary_evidence**：新增只读规范化层接受 `source(E-id)` 并校验 evidence_id/source/measured/failed，不自动改专家名，保留 raw+audit；F17-12/16/17 last candidate pass，F17-13 仍因未调用PIM负向失败。对应 PCF-05/BA-2。
- **P0-4 未调用专家负向声明**：新增 `unmeasured_tool_claimed_negative_result`，允许“尚未调用/尚无证据/可能有助于/不能判断”，拒绝“未发现异常/未在该区域提供佐证/阴性/响应较低/未复现”；560回放新增识别 22 例历史 accepted 漏检（B0 2/B1 20），均非新误拒；对应 BA-1/BB-1/BB-3/F-1。
- **P0-5 certainty**：deep `certainty_invalid` 纳入 objective；非法 certainty 保留模型原值、不接受；6 例历史 accepted certainty failed 全部识别（B0 3/B1 3）；更新2个依赖旧错误行为的测试断言并说明。对应 PC-06。
- **P0-6 fast失败状态/弃权**：v3 fast/deep 统一 validation payload/`verdict_validation_failed`/`turn_accounting`，fallback/forced安全传播；9 例历史 fast失败投影全部 system_execution_failure；fast local 280/280 N/A（project_prediction None/local_applicable False）。对应 PC-06/BA-11/P-06。
- **P1-2 局部未检测 vs 未测量**：F17-11“局部编辑未检测/未发现”不再误判；F17-15/F17-02“局部编辑尚未测量”继续拒绝。

### 本轮未解决/留后续（不得标已修复）
- **真实模型验证未做**：本轮仅 CPU 离线；所有修复状态为“代码+单测+离线回放”，不标真实模型回归通过。
- **17失败中仍拒/待重跑**：F17-01（0.7非法阈值 raw错）、F17-02（真实未测+raw错）、F17-03（真实错归属）、F17-04（严格>0.9不成立，需人工）、F17-07（范围不成立/raw错）、F17-09（真实错归属）、F17-13（未测PIM负向+raw错）、F17-15（真实未测矛盾重复，模型指令失败）；F17-11/16/17 last candidate pass 但 raw 标签本身错，仍需模型重跑验证；不得把离线 pass 当正式成绩。
- **22 例新漏检**：需模型按真实状态重述/真实回归；不修改历史记录。
- **§14.199.2b**：选择性迁移 §14.197 快判、保留 §14.196 深判，模式化提示/证据投递 profile 隔离（P1-4/PC-07/BA-4/BD-7）。
- **§14.199.2c**：快判格式重试与提示协议冲突整体整理（P1-1/P1-3/ENG-06/PCF-01..10），不重做鉴伪策略调优。
- **§14.199.3/§14.200–§14.204**：关键失败+真实模型回归/按影响完整140验证/合并冻结；新260、约2000、外部比较、消融汇报、SFT决策。P2/P3（legacy清理、模型/专家/数据限制、PIM路由、坐标、SFT）保持原编号，不因本轮修复解决。

### §14.199.2a 补修复核结果（2026-12-25，基于 `c896c724`，未改策略/未真实运行模型）

- **未调用 PIM 阴性声明校验**：已补充分句级条件、缺证据原因、显式规则复述上下文判定；明确允许 5 类指定句（及 TruFor/PROBE 同类），明确拒绝 4 类指定句；前句“无法确认/尚未测量/若调用”不豁免后句独立虚假测量。PIM 原 22 条历史 pass→fail 逐条复核：15 条真实事实错误仍拒；6 条条件规则复述（“尚未测量/未被调用 + 根据规则/系统提示 + 不能否定 TruFor”）V2 放行，V1 为误拒；1 条 B1 `autosplice__51724__edited` 自相矛盾保留拒绝并 `manual_review_needed=True`；0 条缺证据说明。
- **跨专家指代与字段归属**：F17-09 “其响应 0.587”回指 PIM c4，V2 消除 `misattributed_value` 误拒；显式“TruFor c1 响应为 0.587”仍拒，真歧义走 candidate audit。F17-07 可靠性 `<0.2` 不再误作规则阈值，`面积分数` 正确按 `area_fraction`；仍拒绝 `<0.002`（实际 c1=.002334/c2=.000565/c3=.00026），feedback 已含字段/候选/实际值。
- **回放统计与误拒审核**：`false_reject` 不再固定 False，按复核为 False/True/`uncertain` 并单列 `manual_review_needed`；原 28 条逐条产出 `original28_review.csv`；V1 已归档；统计全部从逐会话 CSV 生成并断言 total/arm/category/subset 一致；修正 V1 报告 514 vs CSV 515 不一致。
- **V2 回放结果**：560 会话 pass→pass 521、fail→pass 11、fail→fail 6、pass→fail 22（V0 543/17；V1 524/36）；A0 137/3、A1 138/2、B0 135/5、B1 122/18；17 失败 last candidate pass 11、仍拒 6（F17-01/02/03/04/07/15）；V2 pass→fail = 6 certainty +15 真实事实错误 +1 语义歧义；未发现真实错误被错误放行，未发现 V2 新增误拒。
- **A1 快判 / B0 深判**：A1 fast V2 138/2（pass→fail 0，F17-05/06/08/09 修复，F17-04 边界人工/F17-07 真实 area 错误仍拒）；B0 deep V2 135/5（5 pass→fail 均真实问题：3 certainty+2 未调用 PIM 真实错误；无 fail→pass、无误拒）。具备继续集成前工程条件，但真实模型回归/人工确认未做，本轮不集成。
- **仍开放/边界**：全部为离线 verdict-layer 回放，不是正式模型重跑；F17-04 边界与 B1 `autosplice__51724__edited` 语义歧义待人工；1 条放行案例 report 省略“根据规则”已标 manual；F17-11/16/17 等 raw 标签错误仍需真实回归；P1-1/P1-3/P1-4 留 §14.199.2b/2c；真实回归/合并冻结留 §14.199.3；未改 prompt/专家/阈值/策略/数据，未运行模型/GPU/SFT/260/2000。

## §14.199.2b A1 快判集成 / B0 深判保持与语言校验补修（2026-12-25，基于 `e65f07a6`，未合并 main/未真实运行模型）

- **已完成（代码+测试+离线对照）**：
  - 快判 A1 策略迁移：`mllm/evidence_semantics.py`、`legacy_fast_policy.py`、`message_builder.py` fast 提示/共享语义、`evidence_tokenizer.model_visible` fast 语义/键序、`controller` fast `_state_line`/`_fast_local_evidence_note`/fast candidate hint、`candidate_policy` `_FAST` 文案。
  - B0 深判保持：`message_builder.py` all deep prompt/synthesis constants、`evidence_tokenizer` deep reading/candidate note/artifact/key order、`controller` deep local note/LAST CHECK/local closing/state note/synthesis、`candidate_policy` 原 EN/CN 均保持 §14.196 baseline；未迁入任何 B1 深判语义或 synthesis 提示。
  - 语言校验补修：`validation_pipeline` 排除“当前”误触发、支持“即使/即便/当”条件、扩展缺证据因果（故/因此/由于等）、逐 occurrence 检查避免前条件句掩盖后独立虚假声明；指定 allow/deny 全过，560 回放维持 521/11/6/22（无新增误拒）。
  - 140 图/560 会话离线重建：A1 fast system/initial/token 241/241/state 241/241/hint 101/101 与 §14.198 A1 精确一致；B0 deep system/initial/token 282/282/state 282/282/hint 146/146/synthesis system+context 140/140 与 §14.196 B0 精确一致；同进程交替 280 token/280 prompt 稳定无污染。
  - 测试：专项 40 + 6 passed；目标集合 149 passed；全量 **2278 passed, 6 skipped**（CPU-only）。
- **仍开放/遗留**：
  - 无真实 MLLM/专家/GPU 重跑；离线对照不是正式成绩；A1 历史 6 失败中 V2 离线恢复 4、仍拒 F17-04（边界人工）/F17-07（真实 area 错误）；B0 5 条历史 accepted 现被公共校验拒绝（3 certainty +2 未调用 PIM 真实错误），需 §14.199.3 真实回归验证纠正。
  - 协议/提示整理留 §14.199.2c：A1/A0 历史格式重试与 final-only/校验反馈协议、B0 旧提示中重复/冲突的 strong/可靠性/同区措辞、`evidence_semantics.py` 常量文内“shared by fast and deep”仅 fast 注入的文档一致性、legacy 清理；F17-04/B1 语义歧义/1 条 report 省略“根据规则”仍需人工判断。
  - 未改专家阈值/模型权重/生成预算/FIRST LOOK/LAST CHECK 默认配置；未开展 §14.199.2c；未合并 main；下一阶段建议先 §14.199.2c 提示/输出协议整理，再 §14.199.3 真实回归。

## §14.199.2c 输出协议统一、提示词与控制器整理（2026-12-25，基于 `c6ea971f`，未真实运行模型/未合并 main）

- **已完成（代码+单测+离线回放）**：
  - 新增 `mllm/output_protocol.py` 单源：normal review contract、closing/rewrite/forced/extra-final-only stage contract、fast/deep verdict JSON schema、client/controller 共用 `format_error_correction_cn`。
  - Parser/Client/Controller 协议统一：final 严格要求 `<reasoning>`+完整 `<verdict>`（拒绝裸 verdict/裸 call/仅 planning+verdict）；normal 保持 planning/reasoning+唯一动作；`repair_structural_output` 支持 `request_mode` 快/深 schema；LAST CHECK/objective/certainty/ledger/region/强制结案/extra final-only 反馈统一 footer 且与权限一致（合并反馈只加一次）；`status_rewrite_pending` 修复 certainty 重写下一轮 final；`legacy_lenient_normal` 删除。
  - 提示词/语义清理：fast 删除 certainty 残留/旧“只回答”协议冲突；initial fast task 明确 wrapper 同时保留总体结论+一句依据；PIM registry/provides/model_note 统一无 score/confidence/reliability；primary_evidence 示例与 validator 对齐；rule7 scoped 且允许同区 TruFor/PIM 局部佐证；`evidence_semantics.py` 改为 fast mode A1 标签；A1/B0 证据采纳/自主停止/双项判断/局部证据/候选引用/PIM/综合报告保留；synthesis prompt 不变。
  - 死代码清理：`FAST_REAL_*`/`FAST_RULE10_11_*`、`TOOL_ACTIONS`、未用 `SYSTEM_PROMPT`、`_normalize_measured_tool_status`（3 旧测试删除）、`legacy_lenient_normal`；`_local_closing_gap`/measured-failed 兼容视图/客观与 LAST CHECK dedup 保留并核实。
- **离线验证结果**：
  - 协议回放：560 会话/2750 attempts 历史 valid 2251 全部仍 valid（valid→invalid 0）、invalid 499 全部仍 invalid（invalid→valid 0）；1173 候选 valid 1173/1173、schema complete 1173/1173；historical 缺失闭合标签 28 条全部与 repetition/truncation 共现（干净仅缺 closing 0），非法工具调用 0；受控 closing-missing 10 例验证快慢 schema 修复/拒绝。
  - A1 格式重试归因：195 次 invalid 全 attempt=0、121/140 会话；193 完整裸 verdict +2 裸 call；裸 verdict=fast prompt/initial 协议冲突，裸 call 均在旧“快判 Real 复核”只输出一个 `<call_x>` 提示后；A0 278（261/15/2 repetition）；B0/B1 14/12 为 repetition_degenerate/truncated。
  - 客观回放：521 pass→pass/11 fail→pass/6 fail→fail/22 pass→fail；F17 last candidate pass 11/仍拒 6（F17-01/02/03/04/07/15）；与 §14.199.2b 一致。
  - 模式隔离：fast/deep prompt 新 hash `eca8554513fb3487`/`21814714f746a70f`（chars 34191/45721）；A1 token 241/241/state 241/241/hint 101/101；B0 token 282/282/state 282/282/hint 146/146/synthesis system+context 140/140；deep initial 不变、fast initial 预期变化；同进程 280 交替稳定、token 输入修改 0、fast/deep token 输出不同 280/280。
  - 成本：fast/deep system +1024/+1152 chars（+246/+254 token proxy），fast initial +138 chars/+64 token，deep initial/证据/状态提示 0；纠正反馈因明确协议增加，未将历史回放当真实提速；历史 A1 retry 195 次/1,738,730 input tokens/31,079 generated tokens 为基线事实。
- **测试**：新增 `tests/test_protocol_cleanup_14199_2c.py` 13 项；专项 20 模块 355 passed/1 skipped；全量 CPU-only **2288 passed, 6 skipped, 2 warnings**（`sft_data/controller_protocol_cleanup_14199_2c_20261225/regression_tests/`）。旧 final bare/旧 fixture/旧 hash 断言有意更新并记录于 REPORT。
- **仍开放/留后续**：
  - 无真实 MLLM/专家/GPU 重跑；新 prompt 的遵循率/重试减少/准确率与速度收益未测；F17-04 近似边界/F17-07 真实 area 错误仍拒，22 例 2a 新漏检需模型重述，真实回归留 §14.199.3。
  - PCF-03/08/10 的激进压缩/阈值单源暂缓；PCF-07 tokenizer 模板暂缓；Parser legacy `<call_x>` 可选闭合与 normal planning+verdict 历史兼容保留。
  - 未改专家阈值/模型权重/推理配置/预算边界/FIRST LOOK/LAST CHECK 配置；未开展 SFT/260/2000/§14.199.3；未合并 main；下一阶段待审核后 §14.199.3。

## §14.199.3 完整140图真实回归（2026-12-25，基于 `1f6b7e1d`，未合并 main；真实模型/专家缓存+GPU）

> 完整报告：`sft_data/full_regression_14199_3_20261225/REPORT_14199_3.md`；统计/逐图/工作台见同目录 `analysis/`、`review/` 与 `review_14199_3.zip`。

- **本轮实际验证（关闭/改善项）**：
  - 新增 A2 fast 140 + B2 deep 140 共280会话，0推理失败/OOM/输入配置异常；Stage0 输入/历史/缓存/配置等价性全部通过；全量 pytest 2301 passed/6 skipped。
  - **协议统一 fast 收益确认**：A1 历史全140 195 次无效（193裸verdict+2裸call，首attempt无效107/140，重试会话121）→A2 **0无效/0重试/140首attempt通过**；A2 vs A1 输入 token -22.0%、生成 -13.2%、attempts -28.7%、retry输入1,738,730/输出31,079 归零；A2 195/278 历史重试消除；截断 A0 2→A2 0；无 final-protocol 新格式失败。
  - **历史控制器问题追踪**：F17 17/17在A2/B2最终接受、原错误码复发0/17（8对/7错/2弃权，0条原错误复发后成功纠正；F17-04有1次新 fabricated_value 纠正成功但标签仍错）。历史 certainty 6条最终 certainty 全 pass/pass_after_correction（2条复发并纠正，无残余）。历史未调用PIM阴性16条同缺陷0/16复发（14对/1错/1系统失败）。无重复纠正循环、无 local_downgrade、无报告静默改写（valid136 report source=model/verbatim保留100%）、无 final-only 收紧导致的格式失败；A2 12纠正尝试/9采纳，B2 9/6。
  - **B2 局部/定位/采纳提升**：合并有效136局部 78/136(57.35%) F1 .5625 vs B0 72/136(52.94%) F1 .500、B1 67(49.26%) F1 .495；双项正确74 vs67/60；loc_hit 25/64 vs20/22；bbox/mask IoU .276/.236 vs .224/.195；strong-on-GT采纳20/22 vs15/21/17/19；synthesis完成133/136 vs B0 136/B1 128。raw总体94=B0。
- **定版前必须修复（新发现、已复核）**：
  - **KI-14199-3-01 数值校验白名单遗漏已投递元数据字段**：A2 `70706...` 引用 AUROC 0.986，实际存在于证据 token `measured_performance.auroc=0.986`，客观校验未索引该字段误报 `fabricated_value`；纠正后重复正确原句仍拒，raw Fake 正确却记系统失败（直接损失1题正式正确）。需扩展数值来源/白名单并加回归测试。
  - **KI-14199-3-02 共句跨专家归属误读**：A2 `784c...` report “整图AI生成概率低（0.055）且局部TruFor无强异常响应”，0.055 来自 probe raw_metric=0.05526，校验因同句出现 TruFor 误判 `misattributed_value`（raw Real 本身错，但拒绝理由不成立）；需按分句/指标角色绑定并加回归测试。
  - **KI-14199-3-03 残余旧协议文案冲突**：`state_machine/controller.py` `_state_note` fast 分支（约 line 10610）仍要求“每轮一个动作/只输出一个 `<call_x>` 或 `<verdict>`”，fast Real 复核（约 line 5943-5946）仍要求裸输出；本轮 A2 orig60 60/60 轨迹含该 note、29条触发 Real 复核但未导致格式重试。与 §14.199.2c 统一 `<planning>`+call / `<reasoning>`+JSON 冲突，定版前必须清理并对齐测试。
- **KNOWN_ISSUES / 留大规模评测或 SFT（本轮记录、不修改管线）**：
  - **A2 跨域性能/证据采纳下降**：合并有效136 formal A2 93/136(68.38%) vs A1 98/136(72.06%)、raw 94 vs102；原60 53 vs52、跨域40/76 vs46/76（方向不一致）；Real unedited升至46/49、Real FP降至2，但 Fake 47/87 vs55/87；High-TruFor(≥.8) 18例判对11 vs A1 14/A0 15；跨域 face 14/26 vs18/26、base_unknown 7/31 vs11/31。属模型在统一提示/协议下的行为/能力问题，不能控制器改判；建议提示/策略剖析或大规模评测/SFT。
  - **B2 正式总体 -3 与预算耗尽**：B2 formal 91/136(66.91%) vs B0 94(69.12%)（原60 48 vs51、跨域43=43；raw 94=94）；错误31 vs35、弃权11 vs7、系统失败3 vs0。新增3条B2系统失败均模型输出/字段错误（`mnw ByteDance` 已测TruFor仍称未测；`b2ca...` 同型错误+`budget_exhausted`；`815001...` PIM E-id混入仅TruFor c1 region evidence+`budget_exhausted`边界项），2条使用唯一 extra final-only 后仍重复错误输出；无纯预算失败。B2 局部/F1/定位/采纳提升但正式总体未完全保持B0，需在 260/2000 继续观察并权衡正式口径。
  - **KI-14199-3-04 coverage_check 与主动 Uncertain 接受并存**：B2 13条/B0 6条接受样本（多为主动 Uncertain）最终 `coverage_check.status=failed` 而 `verdict_accepted=True`（LAST CHECK advisory 未阻断主动 Uncertain）；不改变正式弃权口径，但审计状态不一致，建议后续统一状态/文档。
  - **KI-14199-3-05 815001 证据字段归属边界**：suspicious_regions bbox 为仅 TruFor c1，也在 evidence 列 PIM E-id 且文字声明 PIM 不足以独立支持；规则按 per-source 判错，建议后续明确规则/提示，与纯控制器误拒区分。
  - **模型/数据能力短板（留大规模评测/SFT）**：DocTamper 0/8（全组，B0仅1/8）；跨域人脸 OpenForensics/FFHQ-FM-GAN 与 A2 明显失分；B2 局部 recall 0.422、loc_hit 25/64(39.1%)；F17 7错/2弃权；未调用PIM历史16条中 `autosplice__51724__authentic` 答案错误；Jargon heuristic 少量；这些不属控制器标签规则问题。
  - **既有未完成项**：§14.199.2c PCF-03/07/08/10（压缩/模板/阈值单源）与专家阈值/权重/推理配置未改；本轮未合并 main、未启动 260/2000/SFT，未触碰历史/未跟踪数据；等待审核定版。

## §14.199.4 快判证据采纳/PIM复核与 A3 回归后的状态（2026-12-25，基于 `e7e47024`，未合并 main）

> 报告/产物：`sft_data/fast_evidence_adoption_14199_4_20261225/REPORT_14199_4.md`、`analysis/*`、`review/`；代码提交 `76821e53`/`8ccbfa58`，回归提交 `ed9fd818`/`0ab37c0d`/`955cda1a`。

- **已修复**：
  1. **KI-14199-3-01 NSF-02（AUROC历史性能误拒）**：已修。`measured_performance.*` 纳入已投递历史性能字段并与当前测量值分离；70706 A3正式Fake接受，错误AUROC/当作当前分数/虚构值仍拒；840回放issues→pass 14/ pass→issues 0。
  2. **KI-14199-3-02 NSF-03（跨专家共句归属）**：已修。按分句/字段/专家作用域归属数字；784c不再系统失败（accepted Real，raw本身错误）；真实跨专家误归属/虚构仍拒。
  3. **KI-14199-3-03 fast旧裸输出现文案**：已修。fast state_note与fast Real复核改为统一wrapper；A3 valid136格式重试0。
  4. **快判低PROBE冲突/重复提示/候选强度**：fast prompt/evidence/tool说明统一；旧legacy策略常量删除；fast逐候选投递预计算 `strong_candidate/strength_basis/response_band/reliability_band/per_source`（PIM不虚构可靠性）；A3真实模型可见232包/247候选100%字段核对。
- **剩余/新增 KNOWN_ISSUES**：
  1. **[N; 下轮修复] KI-14199-4-01 负向局部声明误报**：A3 `e1101959...`（DocTamper，truth Fake/Tampered，raw Real）仅调用PROBE，模型写“局部工具尚未测量…且无视觉或证据表明存在局部编辑”，旧ledger将无主语视觉陈述归为未测trufor/pim的`fabricated_expert_result`，纠正重复成SYSTEM_FAILURE；e7e47024同样存在，非本轮NSF引入。建议下轮区分“无视觉/证据表明局部编辑”与“专家未测阴性结果”，并保留真实编造专家结果拒绝；raw本身错故不影响formal正确数但增加系统失败。
  2. **[N; 行为/后续评测/SFT] KI-14199-4-02 PIM自主复核未发生**：A3 PIM调用0/140（A2 0、A1 1、A0 33）；提示已明确PIM局部定位价值/可选触发条件且控制器未强制，真实模型未调用；本轮无PIM挽回/新增FP证据；后续评测/SFT/提示对照评估，勿控制器强制调用。
  3. **[N; 行为界限] KI-14199-4-03 A3仍低于A1/A0**：merged_valid136 formal/raw 95/95 vs A1 98/102、A0 98/98（-3）；orig60 50 vs 53/52（-3/-2）、cross80 45 vs 40/46（+5/-1）；弃权6 vs A2 3/A1 1；单专家结案48正确40（83.33%）低于A1/A0约92-93%；A2 18高TruFor采纳14/18（A1 14/A0 15）但仍未超；`c1fb`/`46335c`/`26d2a7`仍被可靠性/视觉自然压过、`7a272a` A2正确→A3错Real、`genimage eb70...`新增真图FP1（A0/A1亦FP，A2曾正确）；PIM0次。
  4. **[N; 已知数据/能力] 文档/人脸短板持续**：DocTamper A3 0/8、document 8/20、face 17/26（A2 14、A1 18）；视觉自然性/可靠性边界属模型判断能力，控制器不应硬改标签。
  5. **[CORD/边界] `ba073`（CORD observation）**：模型把可靠性“>0.9”写成规则阈值被`unsupported_rule_threshold`拒，纠正重复；不计正式136；属模型规则阈值误述。`fdd6` CORD 1次repetition重试/截断后通过；valid136仍0重试0截断。
  6. **继承未解决项**：B2历史formal 91/136低于B0 94（弃权11/系统失败3）；A2行为回归在A3部分改善但仍未达A1；A3仅作为A2后续fast候选，建议不本轮无条件替代A1与B2冻结正式Base；260/2000/SFT未开展。

## §14.199.5 正式 Base 定版前工程修复与弃权审计状态（2026-12-25，基于 `7d2ee34a`，未合并 main；未重跑模型）

> 报告/产物：`sft_data/final_validation_fixes_14199_5_20261225/REPORT_14199_5.md`、`analysis/*`、`analysis_scripts/*`；新增测试 `tests/test_controller_fixes_14199_5.py`。

### 已解决（保留历史编号）
- **KI-14199-4-01（e110 负向局部声明误报）**：已解决。状态子句作用域隔离（`status_subjects`/`_STATUS_ANAPHORA_RE`/`_is_non_execution_status_clause`）；e110 原三轮 `fabricated_expert_result` 消失、离线 objective pass；未测阴性结果 `PIM未发现异常`/`TruFor检测结果为阴性` 及多专家共句仍拒绝；条件/规则复述仍允许。
- **KI-14199-4-05 中 ba073 部分（CORD 范围描述误拒）**：已解决。`_is_descriptive_range_clause` 按分句作用域区分测量范围 vs 规则阈值；`候选区域…可靠性高（>0.9）` 按 c1=0.915134/c2=0.947596/c3=0.902267 核对通过；规则声明/真实错误引用仍拒绝。CORD `ba073` 仍无正式标签、不计136；`fdd6` repetition 历史记录不变。
- **回放附带修复的同类误拒/误报**：f71f 范围阈值、0814 规则句 0.60、9e3ab 覆盖区域<2%、d721 规则阈值误归属、B0 columbia/B1 2c17 未测状态视觉误报；4 条真实范围不符（1ea2×2、63067、canong3-spliced）现准确拒绝并指出候选/实测值。

### 新增 KNOWN_ISSUES（保留后续编号）
1. **[新记录；非本轮修复；控制器审计] KI-14199-5-01 CG-01**：fast Uncertain 未点名 trufor/pim、仅写“局部编辑未测/无工具验证/需进一步检查/具体编辑方式不明”时，`_cited_untried_experts`/`_closing_gap` 不触发；`fast Real review` 只覆盖 Real，缺一次针对未点名局部缺口的定向提示。未阻止调用/非弃权直接原因；状态提示仍列工具可调用。修复建议见报告/审计 JSON；本轮仅记录未扩修。
2. **[新记录；非本轮修复；展示口径] KI-14199-5-02 BG-01**：工具调用后状态提示专家剩余预算滞后1（5条PROBE-only显示5/5实际4/5；916051显示4/5实际3/5）。不影响实际上限/权限，非弃权原因；建议 `_state_note` 前刷新 execution_context；本轮仅记录未扩修。
3. **[新记录；行为/后续评测/SFT] KI-14199-5-03 6条弃权归因**：工程0；模型判断5（51724、columbia13、columbia11、eb_gen_016、916051；自主停止/工具价值/规则应用错误）；合理证据不足1（44747）；工具权限/协议、控制器状态预算、专家能力、其他均0。离线缓存支持 columbia13/columbia11 高价值，51724 中等阴性证据，eb_gen_016 中-高，44747低-有限，916051 PIM有限且已有TruFor强候选被忽略。
4. **[模型行为] PIM 自主复核0次**（继承 KI-14199-4-02）：A3 PIM=0/140；代码/提示无首调或权限限制（历史fast A0有1条trufor首调，A0/A1/B2有33/1/26条PIM实际调用；提示明确trufor/pim可首调/复核）；属模型行为，控制器不强制。
5. **[定版待裁决；保留] A3/B2 合并冻结条件未满足**：A3 正式仍 95/136（raw95），低于A1/A0 98三题、orig60 50 vs52/53、cross80 45 vs46、6弃权（5模型判断+1合理证据不足）、PIM0、强局部采纳仍不稳定；B2 历史91/136低于B0 94且本轮未重跑。4条新增真实范围拒绝中 canong3-spliced 0.566195 vs `<0.566` 为严格边界（差0.000195），若需显示精度容差应另行策略决定。**本轮不合并main、不冻结Base。**


## §14.199.6 BG-01 预算状态修复与260图数据准备状态（2026-12-25，基于 `a56fa5bb`，未合并 main；未运行模型）

> 报告/产物：`sft_data/final_validation_fixes_14199_6_20261225/REPORT_14199_6.md`、`analysis/*`；标准化数据：`/root/autodl-tmp/innovation_project/dataset/eval260_standardized/`；脚本：`scripts/prepare_eval260_standardized_14199_6.py`、`scripts/audit_eval260_isolation_14199_6.py`。

### 已解决（保留历史编号）
- **KI-14199-5-02 BG-01 状态提示专家剩余预算滞后**：已解决。`state_machine/controller.py` 新增 `_refresh_tracker_budget_context()` 并在成功/失败/重复跳过/重复证据/不可用/拒绝/强制结案/证据纠正/预算或冲突强制结案/extra final-only 后刷新 execution_context（复用 `_update_tracker_context`）；预算耗尽时状态提示不再宣称可调用；6条A3轨迹7/7专家余量修正（模型轮次0偏差）；未改计费/上限/权限/CG-01/策略/提示词/协议。新增16用例通过；专项181 passed；全量2336 passed/6 skipped。
- **数据准备**：`eval260.zip` SHA/大小/ZIP/解压核对一致；260图/130掩码/260唯一ID/13批×20/正式250+CORD10/R70G50T80E50；41张超限全部回溯原始来源重生成（FFHQ-FM-GAN20/AIForge10/MNW8/CORD2/FFHQ-FM-Diffusion1，无缺失），219图+114掩码字节不变，16掩码最近邻同步；标准化目录/validation_report（checks全true）/preprocessing_manifest/README/审核页（41卡片/114图引用0缺失）完成。

### 保留/开放问题（不阻止本轮数据准备，需在后续评测解读/用户裁决中保留）
1. **[保留；非本轮修复] KI-14199-5-01 CG-01**：fast Uncertain 未点名 trufor/pim 的局部缺口仍不触发 `_closing_gap`；按用户要求本轮未调整，保持记录，非预算问题。
2. **[新记录；数据隔离告知；不换样] KI-14199-6-01 eval260与已知集合重叠/近重复**：历史200 近重复1（Columbia `nikond70_02_sub_07` Real vs `nikond70_canonxt_sub_07__edited` Fake，dHash2/aHash2，同sub_07场景）；SFT `split_v2` train 来源重叠12/近重复12（均为GenImage，9G+3R；精确哈希0，PNG vs JPG-q95）；原60/跨域80及其他SFT清单0/0/0。按用户要求仅报告，不替换/不删样；正式260解读需单列；GenImage split_v2 train归属不等于已证明训练（沿用审计口径）。
3. **[后续待授权] 260图正式对照未启动**：数据与工程前提具备；正式版本冻结（A3/A1快判、B2/B0深判）与GPU/模型运行需用户确认授权；本轮不合并main、不开展260/2000/SFT。A3/B2冻结Base的既有未决项（A3仍95/136低于A1/A0三题、PIM0、B2未重跑等）继续保留。



## §14.199.7 新260图正式版本选型对照状态（2026-12-26，基于 `82ac0207`，未合并 main；完成真实运行与分析）

> 报告/产物：`sft_data/eval260_version_selection_14199_7/REPORT_14199_7.md`、`stage0/`、`stage1/`、`stage2..5/`、`analysis/`、`review/`、`review_14199_7.zip`；脚本见报告 §12。

### 已解决/已确认（保留历史编号）
- **KI-14199-5-02 BG-01 预算提示滞后**：真实运行 780 会话 1,425 条状态提示（A1 429/A3 426/B0B2 570）核对专家余量/模型轮次/预算标签/耗尽动作 0 偏差（`analysis/bg01_real_run_check.json`，`bg01_real_run_stale.csv` 为空）。
- **统一工程后的版本等价（合并处理）**：B2 继承 B0 策略，统一工程下 B0/B2 prompt/initial/synthesis/代码与代表输入行为完全一致（`stage0/proof/B0_B2_equivalence.json`）；Stage4 共享 `B0B2` 只运行一次、Stage5 复用；B0 vs B2 配对差异严格 0。260 上不再存在独立 B0 vs B2 对照；历史140差异仅作参考。
- **统一输出协议/客观校验/失败状态**：A1/A3 历史格式重试在统一提示/协议后为 **0/0**（历史 A1 195 次）；A3 全260 0 校验失败/0 系统失败；A1 5 条客观校验失败纠正采纳4（80%），1 条 `b52bc670...` 模型重复错误可靠性范围（<0.6 vs 实测 .7705/.9498）纠正失败成 SF，未发现控制器误拒。
- **选择口径一致性**：full250 与 isolated237 结论一致（A3 第一；A3 vs A1 +2.4pp/+3.38pp；A3 vs B0 +3.6pp/+3.38pp）；CORD10 仅观察不计主指标。

### 新增/保留 KNOWN_ISSUES（保留后续编号）
1. **[新记录；已核验非功能性；下轮工程修复] KI-14199-7-01 PIM 缓存命中遥测误标 cached=False**：`experts/pim.py::_get_map()` 命中缓存直接返回 map，不向 `_timings` 追加 `cached=True` 记录；`SessionExpertProxy` 读取 `raw_timings[-1]` 为空/旧值，导致深判 56 次（全260 57 次）PIM 实际缓存命中被记 `cached=False`（既有 §14.199.3 B2 26 次同样现象）。本轮逐条核验 PIM map 文件存在、mtime 早于批次、调用 15–64ms、无推理/重写；真实缓存未命中 0；未修改专家代码/权重/配方以保持四组统一。运行校验/分析已区分 `expert_calls_cached_telemetry` 与 `pim_cache_hits_verified_telemetry_false`，建议后续修复 PIM timing 记录并加缓存命中遥测测试。
2. **[新记录；深判候选主要短板；后续修复] KI-14199-7-02 深判 B0B2 局部能力/闭合可靠性不足**：正式250 总体 formal 165/250（66.00%，raw 171/68.40%），低于 A3 174 与 A1 168；局部 formal TP37/FP11/FN93/TN77，P .7708/R .2846/F1 **.4157**（单专家 TruFor 阈值 F1 .5368；历史140 B2 .5625 未在260复现）；局部弃权64（25.6%；edited35）、局部SF8；定位 hit .2462（bbox .180/mask .169）远低于单专家 TruFor map .7538/top1 .5154；相对单专家 TruFor 局部引入57错仅挽回9。系统失败8/250 均为 `correction_failed`（主要为模型虚构未测专家结果、已测仍称未测、字段/数值误引，extra-final-only 2 仍失败；未发现明确控制器误拒）；repetition_degenerate 重试/截断13（全260 14）、客观校验失败27（10.8%）、纠正接受21/29、extra-final-only 8、强制结案1、预算耗尽3、synthesis 96.8%。建议优先修复局部采纳、闭合校验/重试、定位与过度弃权后再评估深判。
3. **[新记录；快判行为延续] KI-14199-7-03 快判首调PROBE 100%、PIM 0 调用延续**：A1/A3 full250 首调 PROBE 均 250/250，全260 PIM 调用均 0（A1/A3 TruFor 159/157 full250；单专家结案91/159 vs93/157；无重复跳过；A3 fast_real_review 154/A1 158 为控制器低PROBE Real 复核触发）。A3 强候选 onGT 未采纳由 A1 11 降至1（强采纳22/33 vs13/34；高TruFor采纳24/29），但 PIM 自主复核仍未发生；后续如需 PIM 价值需独立评测/SFT/提示评估，控制器不强制。
4. **[新记录；选型权衡；需持续监控] KI-14199-7-04 A3 相对 A1 的权衡**：A3 full250 formal +6（+2.40pp，McNemar p=.263，95%CI[-0.8,+6.0]pp），isolated237 +8（+3.38pp，p=.096，CI[0.0,+7.17]pp）；Fake F1 .6079 vs .5650、T组 31 vs22/80、OpenForensics 8 vs3/10、自然-19% token/-14%墙钟；但 RealFP 2 vs1、弃权9 vs6、natural 132 vs134/170、GenImage 12 vs14/15。A3 推荐为正式 fast 候选（成本更低、机制明确），非单凭小样本差距定论；需监控真图误报与弃权。
5. **[新记录；能力短板] KI-14199-7-05 文档/人脸专家与定位能力**：DocTamper 0/0/1 of 10（A1/A3/B0）；文档深判局部 F1 .3077、定位 hit .0909（text 0/10）；FFHQ face_edit_region 深判定位 hit 1/18（5.56%）、face 局部 F1 .3334；OpenForensics A3 采强证据改善至 8/10，但深判仍有 2 张强候选 onGT 未采纳并最终 Real/Not tampered。属专家能力/定位与深判采纳闭合问题，不能靠泄漏真值/阈值搜索解决。
6. **[新记录；数据告知，沿用 KI-14199-6-01] KI-14199-7-06 eval260 隔离样本保留**：12 张 SFT split_v2 同源 GenImage + 1 张 history200 近重复 `3355454f...` 保留于 full250、排除于 isolated237；两口径选择结论一致；正式解读需同时报告250与237，CORD10仅观察。
7. **[结论/停止点] KI-14199-7-07 版本推荐与未合并**：快判推荐 **A3**；深判统一工程下 B0≡B2，**不建议按现状将深判合入 main**（若保留深判候选，以 B2 统一策略继续修复而非回退 B0）。本轮未修改鉴伪策略/阈值/提示词（除 Stage0 统一工程恢复）、未合并 main、未开展 2000/SFT；停在版本选型审核。


## §14.199.8 评测统计修复、综合指标审计与深判8次系统失败复核状态（2026-12-26，基于 `b409c806`，纯离线；未修改运行时）

> 报告：`sft_data/eval260_version_selection_14199_8_20261226/REPORT_14199_8.md`；深判专项：`DEEP8_FAILURE_AUDIT_14199_8.md`；数据：`analysis/{summary_14199_8.json,deep8_failure_audit_14199_8.*,deep8_validator_repros_14199_8.json,deep_local_degradation_57.*,historical_metrics_audit_14199_8.json,consistency_verification_14199_8.json}`；工作台/ZIP：`review/`、`review_14199_8.zip`（sha256 `40a141a118162c1549daf70ed884ed1119ef3873acd1127eddec25f12cc47c1e`）。原 §14.199.7 报告/分析/工作台/资产保持原样，不批量改写历史实验产物；未重跑模型或专家、未改鉴伪策略/阈值/权重/提示词/控制器运行时代码、未合并 main、未开展 SFT/2000。

### 已修复/已确认（保留历史编号）
- **§14.199.7 Precision/F1 统计错误（已修）**：`scripts/analyze_eval260_vs_14199_7.py::_class_metrics` L754/L756 使用 `real_prec=real_tp/(real_tp+real_fp)`、`fake_prec=fake_tp/(fake_tp+fake_wrong)`，把 truth Real→Fake 的假阳性当作 Real 类预测 FP、把 truth Fake→Real 当作 Fake 类预测 FP，导致 Real P/F1 虚高(.98+)、Fake P/F1 被压低(.57-.64)。§14.199.8 新增 `scripts/eval_metrics_confusion_14199_8.py` 从混淆矩阵 direct 计算：`Real P=real_tp/(real_tp+fake_fn_as_real)`、`Fake P=fake_tp/(fake_tp+real_fn_as_fake)`、Recall 分母为全部真值（含 Uncertain/SYSTEM_FAILURE），F1 用未舍入中间值。正式250 PROBE/A1/A3/B0B2 的 16 项期望值与用户给定表完全一致（差值0）；正式250 correct/Acc 不变：A1 168、A3 174、B0B2 165（raw 169/174/171）；隔离237 156/164/156。受 bug 影响仅 §14.199.7 的 Real/Fake Precision 与 F1（1274个 summary/表格单元，主口径64个），不影响 TP/FP/FN/TN、accuracy、recall 分母、局部/定位/Agent/配对/成本/BG01。
- **历史 §14.198/§14.199.3/§14.199.4 复核**：未使用互换分母公式（仅正类 Fake 与局部 Tampered P/R/F1，分母公式正确）；`full_regression_14198_extract.py`、`full_regression_14199_3_extract.py`、`utils/eval_metrics.py` 存在先四舍五入 P/R 再算 F1 的舍入方式，历史总结中最大绝对差 0.0001（summary.json 32、summary_60 8、summary_80 16；§14.199.3 74/3/2/1/1；§14.199.4 2/1/1/0/0 单元）。按“不批量改写历史产物”保留旧值并在 `historical_metrics_audit_14199_8.json` 记录精确值与差异范围；不改变任何历史选型结论。
- **综合指标审计（§14.199.8）**：新增 `tests/test_eval_metrics_14199_8.py` 15 tests（类不平衡、双向非对称错误、abstain/SF、无正类预测、全对、未舍入F1、局部 FN 拆分、二元PRF、McNemar精确双侧、bootstrap边界、独立混淆矩阵随机交叉校验）；审计确认当前/新实现无新的分母方向错误；局部 FN=93 拆分为 explicit Not tampered 53 / Uncertain 35 / SYSTEM_FAILURE 5（edited 130）；定位分母130（hit32/130=.2462，bbox/mask IoU .180/.169；raw 33/130=.2538）；单专家 PROBE 154/250、TruFor 局部 F1 .5368/hit .7538，PIM 仅诊断（map≥0.5未编辑FP 90.8%）；Agent vs 单专家 B0 局部挽回9/引入57；配对 McNemar/bootstrap 公式核对无误；BG-01 真实提示 1,425 条 0 stale。
- **深判 57 条局部退化拆分（已核验）**：correct Not tampered→Uncertain 29、correct Tampered→Uncertain 9、correct Tampered→Not tampered 9、correct Not tampered→Tampered 6、correct→SYSTEM_FAILURE 4（合计57）；逐案表 `analysis/deep_local_degradation_57.csv/json`。PIM 复核非主因（16/57 调用、均无 PIM 强候选、调用率28.1% vs 全 deep22.4%）；控制器/系统失败4条中2条 recorded 标签完全正确（`cd2cc0a2ca486160ad87`、`310b6dc725250979af48`）被误拒。

### 新增/保留 KNOWN_ISSUES（本轮只记录，不改运行时；保留后续编号）
1. **[新记录；控制器校验误报；冻结前应修] KI-14199.8-01 `fabricated_expert_result` 误报未调用专家的可用性/条件假设/工具能力说明**：涉及 `e2928dc7d2111dc478cd`（“已执行记录显示局部工具trufor、pim仍可调用”）、`67b90ce369425e70dd01`（“PIM 若在相同区域返回高响应，也仅能说明该区域存在局部异常…”）、`3f2d77518d747525baf6`（“…但无证据表明其能改变局部结论”）、`b82d43efc82e42278891`（“pim 工具尚未测量，但其仅返回异常热图…”）；此外 `b82d` v1 的 trufor/pim 规划能力句也触发。代码 `utils/evidence_ledger.py:2120-2153`（`_sentence_findings` 中条件子句/状态子句更新 subjects，`_is_claim` 仅看当前分句且把 显示/说明/表明/返回 当结果动词）、`:2870-2939`（`_STATUS_ONLY_CLAUSE_RE`/`_is_non_execution_status_clause` 不识别 仍可调用/仅返回…能力；`_STATUS_ANAPHORA_RE` 把“其”回绑到未执行工具）、`:48-85` 逗号切分丢条件上下文。最小复现：`python3 scripts/reproduce_deep8_validator_issues_14199_8.py` → `deep8_validator_repros_14199_8.json::KI-14199.8-01` 4 句全部 reproduces。修复建议：条件假设子句不更新 subjects/传递 conditional；可用性/能力状态不判 claim；对 显示/说明/表明/返回 要求明确已投递结果或过去时；加 4 条回归测试。
2. **[新记录；控制器字段归属误报；冻结前应修] KI-14199.8-02 `misattributed_field` 将 JSON `suspicious_regions` 中 “覆盖图像 22.2%” area_fraction 错配为 reliability**：样本 `cd2cc0a2ca486160ad87`（标签 Fake/Tampered 完全正确）；原文 reason JSON `"suspicious_regions": [{"bbox":[293,109,832,674],"reason":"TruFor…响应为 0.688…同区可靠性为 0.639（较高），覆盖图像 22.2%…"}]`；实际 `candidate_regions.c1.area_fraction=0.222072`，`reliability=0.639005`，模型明确写“覆盖图像 22.2%”。代码 `utils/evidence_ledger.py:48-85`（`[` 使 JSON reason 内逗号不切分，整段为一个 clause）、`:2944-2979`（area 模式缺 覆盖图像）、`:3023-3105`（数字角色取最近前置“可靠性”）、`:2596-2627`（misattributed_field）。最小复现 `KI-14199.8-02`（reproduced=true）。修复建议：JSON 字符串值解包后正常切分或仅在结构化 JSON 外保护括号；area 模式加 覆盖图像/覆盖画面/占画面；%+覆盖/面积/占比优先 area；加 cd2c 原句回归测试。
3. **[新记录；控制器数值归属误报；冻结前应修] KI-14199.8-03 `fabricated_value` 将 `响应区域极小（<0.02%）` 面积覆盖错配 mean_response**：样本 `310b6dc725250979af48`（标签 Real/Not tampered 完全正确）；v3 reasoning “其他候选 c2、c3 响应均高于 0.55，可靠性高，但响应区域极小（<0.02%）…”；实际 c2/c3 `area_fraction=0.00016/0.000079`（0.016%/0.0079%，均<0.02%），mean_response 0.573581/0.553584，均>0.55。v1 “均低于0.57”是模型真实错误（c2=0.573581>0.57），v3 已改对；保留的<0.02%为真面积陈述却被 `_ROLE_PATTERNS['response']`（匹配“响应区域”的“响应”）+`_number_field_role` 判 mean_response<0.02 → `fabricated_value`。代码 `utils/evidence_ledger.py:1851-2010`、`:2944-2979`、`:3023-3105`。最小复现 `KI-14199.8-03`（reproduced=true）。修复建议：排除“响应区域”作为 response 指标线索；%+极小/覆盖/占比/面积优先 area_percent/fraction；无 mean_response 明确线索时不要将百分比硬比 mean_response；加 310b 真/假错误对照测试。
4. **[新记录；规则边界+反馈定位；建议冻结前明确] KI-14199.8-04 局部测量状态校验扫描 reasoning+report 全文，report 已修正但 reasoning 残留旧句时反馈不指明段落**：`6536ada654766bb961b3`、`aa47004b12ee417c71d1`。报告字段在 v3/v2 已写“局部编辑已测量(trufor, E-…)”且正确；`<reasoning>` 模板仍残留“当前尚未测量局部编辑/且局部编辑尚未测量/目前尚未测量”，`state_machine/validation_pipeline.py:703-713` 拼 raw_output+report+reasoning 扫描，:735-804 命中 `local_measured_claimed_unmeasured`；finding 对全文事实成立（raw reasoning 确有矛盾），但 :785-804 反馈只说“结案文本”未说明旧句只在 reasoning，模型 2 次 evidence_correction + 1 次 extra_final_only 均未清除。最小复现 `KI-14199.8-04`（report 正确+reasoning stale 仍复现；v5 trace 也复现）。修复建议：finding 标 section/offset/原句；反馈明确列出各段落待删句；产品规则决定 reasoning 残留是否阻断接受；加最小测试。
5. **[新记录；纠正流程反馈互相矛盾；冻结前应修] KI-14199.8-05 LAST CHECK 允许补测与 certainty 仅重写提示合并后同一条反馈含互斥动作**：样本 `e2928dc7d2111dc478cd`。`state_machine/controller.py:6472-6516` 把 certainty note（内嵌“本轮是结案/仅重写裁决轮…不要调用任何工具”，`utils/certainty.py:74-81`、`mllm/output_protocol.py:48-75`）合并进 LAST CHECK，又因 permission=normal 追加 normal footer“本轮按普通调查/裁决协议执行…继续调查 <call_x>（可用 trufor、pim）” (`mllm/output_protocol.py:78-95`)；实际权限审计允许 retest（turns_rem=4/6, experts=1/5），模型却按“不可再调用工具”放弃补测（v2 reasoning 明确引用），失去 trufor 强候选测量机会。最小复现 `KI-14199.8-05`：提取 trace msg#5 同时含互斥行（reproduced=true）。修复建议：合并反馈不嵌入 certainty note 自带的 rewrite-only footer；由外层统一追加 normal contract 并明确“若本轮重写 certainty=null 且不调用；若要补测先 call_x”；加互斥动作静态检查与回归测试。
6. **[新记录；LAST CHECK 强候选漏检；深判 Base 高风险] KI-14199.8-06 `_candidate_policy_gap` 漏掉无 overlap 单专家 TruFor strong_candidate 且未用预计算 strong_candidate**：`state_machine/controller.py:1774-1819`（`strong` 要求 `mean>=0.5 & reliability>=0.7 & overlap.high_response_pixels`，且 local!=Not tampered 直接 None）。`67b90ce369425e70dd01` c2 mean_response 0.838423/reliability 0.902132/strong_candidate=true 无 overlap → gap=None，全会话无 LAST CHECK，模型误称所有候选非强并判 Real/Not tampered；`3f2d77518d747525baf6` c1 .956615/.70382 strong=true 未被列，LAST CHECK 只列 c2/c3 low_reliability，模型继续排除 c1；`b82d43efc82e42278891` c2 .805293/.832158 strong=true，local=Uncertain 时 gap 直接 None。最小复现 `KI-14199.8-06`（reproduced=true）。修复建议：直接用预计算 strong_candidate/strength_basis；overlap 仅用于双专家互证，不作单专家强候选前提；对 local=Not tampered/未解释强候选的 Uncertain 在反馈中逐候选列出并加 67b9/3f2d 回归测试。

### 对 §14.199.7 结论的更正说明
- §14.199.7 的 KI-14199-7-02 及 REPORT_14199_7.md §9.2/七问⑤曾写“深判8条SF均模型错误、未发现明确控制器误拒”。§14.199.8 逐条读取完整 trace/校验源码并最小复现后确认：至少 `cd2c`、`310b` 两条 recorded 标签完全正确却因控制器误报被拒（`misattributed_field`/`fabricated_value`）；`e292`/`67b9`/`3f2d`/`b82d` 亦含控制器 `fabricated_expert_result` 误报链；`6536`/`aa470` 为 reasoning 残留真实冲突+校验范围/反馈定位问题；6条存在至少一处校验误报。正式评测仍按 SYSTEM_FAILURE 计错（口径不变），但根因归因应按本 §14.199.8 更正。旧 §14.199.7 产物不覆盖，仅在新目录与文档中记录更正。


## §14.199.9 五项工程问题修复状态（2026-12-26，基于 `627c9e2a`；保留历史 KI-14199.8-01～06 原记录）

- **KI-14199.8-01（已修，§14.199.9）**：`utils/evidence_ledger.py` 增加工具能力/可用性/记录元信息/条件/未来计划判定与跨分句主语传播、`返回的`名词短语处理、混合真实结果守卫；未调用专家的允许/元陈述不再 `fabricated_expert_result`，真实/混合结果（含 `PIM 尚未调用但返回了低响应`、`PIM 未发现异常`、`PIM 的热图显示没有编辑`、`PROBE/TruFor` 伪结果）仍拒绝；原4条 e292/67b9/3f2d/b82d 误报消失。见 `REPORT_14199_9.md` §1.1/§2/§3。
- **KI-14199.8-02（已修，§14.199.9）**：`_split_clauses` 只在自然语言括号维护深度；area/reliability/response 字段归属和 JSON `suspicious_regions.reason` 局部语义绑定；cd2c `覆盖图像22.2%` 正确绑定 area_fraction，错误值/候选误归属仍拒绝。见 §1.2/§2.2。
- **KI-14199.8-03（已修，§14.199.9）**：`响应区域极小（<0.02%）` 正确按 area_fraction/area_percent 精确比较；区分 area_fraction/area_percent、mean_response、reliability、high_response_fraction/high_response_pixels；`高响应像素占比`、`高响应面积` 两可处理与 `map_stats.high_response_fraction` 投递；310b final pass、`<0.57` 真错仍拒绝。见 §1.2/§2.2/§3。
- **KI-14199.8-04（已修，§14.199.9）**：`state_machine/validation_pipeline.py` 分段扫描 reasoning/report/structured 字段并附加 field/source_sentence；反馈包含错误字段、触发原句、实际已测工具/证据、report 是否已正确及修正要求；重写后按最新 candidate 重验证并保持 report 逐字/采纳保护；6536/aa470 reasoning 真冲突仍检出且精确定位。见 §1.3/§2/§3/§5。
- **KI-14199.8-05（已修，§14.199.9）**：`utils/certainty.py::certainty_feedback_body` 去除内嵌动作 footer；`state_machine/controller.py::_effective_retest_permission/_review_protocol_footer` 统一权限/协议来源；normal 合并反馈允许补测或直接合法重写，rewrite-only/budget/forced/extra-final 禁止工具；消息、allowed_actions、allowed_tools、tracker、parser 一致。见 §1.4/§5。
- **KI-14199.8-06（未改，保留高风险）**：本轮按用户要求不扩大 `_candidate_policy_gap` 触发/不改单专家强候选与 local Uncertain 复核条件；函数 SHA 与基线 `627c9e2a` 相同，历史复现 preserved=true。B0B2 深判在 06 未修前仍不建议合并 main；下一步先小规模真实模型回归，再单独处理 06。
- **验证**：定向 `tests/test_validator_fixes_14199_9.py` 60 passed；全量 CPU-only pytest 2411 passed, 6 skipped, 2 warnings；最小复现全通过；深判8例逐轮回放通过；1760 全量历史回放 pass→issues 0、issues→pass 32 全误报移除、issues→issues changed 100 全复核；17/17 failure17、e110/ba073/预算/纠正覆盖/报告逐字无回归。完整表格见 `sft_data/final_validation_fixes_14199_9_20261226/REPORT_14199_9.md`。


## §14.199.10/11 正式 Base 冻结问题总账与暂缓清单（2026-12-26，运行时基线 `ff2f5370`；保留全部历史编号）

> 报告：`sft_data/final_base_freeze_14199_10_20261226/REPORT_14199_10.md`；数据：`sft_data/final_base_freeze_14199_10_20261226/{environment_audit_14199_10.json,analysis/*,stage1/deep8,stage2/fast16,stage2/deep16}`；验证脚本：`scripts/prepare_small_regression_14199_10.py`、`scripts/analyze_small_regression_14199_10.py`、`scripts/verify_14199_10_consistency.py`、`scripts/write_report_14199_10.py`。本轮保持 §14.199.9 运行时代码、提示词、阈值、策略、预算与输出协议完全不变；仅新增评测/分析/文档与真实运行产物。40 个真实会话分别统计（8 专项/16 快/16 深），不作为 260 图正式成绩；离线回放推算不得当作新的正式 260 成绩。历史问题编号（KI-14199-7-01～04、KI-14199.8-01～06、CG-01、BG-01）全部保留原记录，本节统一标注状态。

### A. 已完成并已核验的工程能力（保留历史编号；已解决/已确认）

1. **原图/初始任务保留**：所有会话 trace 保留原图路径/尺寸/证据作用域与统一初始任务；`run_validation_14199_10.json` 逐条校验三组 40 条初始用户消息与 §14.199.7 哈希一致（A3 `abeb321d96b5d2b9`、B0B2 `a5ea475da695c1f0`），提示词系统/合成哈希一致（A3 `de043e128315ba4f`/B0B2 `21814714f746a70f`/synthesis `aad42ae1eeb5f3dd`）。
2. **统一 InvestigationTracker**：`investigation_state/targets/events` 统一记录工具调用、目标、权限、预算与复审；本轮三组 40 条 trace 协议违规 0、重复/无效动作 0、不可用/失败工具调用 0、预算耗尽 0、强制结案 0，动作权限审计 `permission_refusals=0`，失败/未执行状态不再靠自然语言猜测。
3. **客观校验与标签一致性**：`state_machine/validation_pipeline.py` 始终开启 objective_facts（独立于 LAST CHECK）；本轮真实验证到 certainty 非法 5 次（e292、a0f2、f68a、8e9b 等）和标签冲突 1 次（4829 局部 Tampered/总体 Real→模型修正为 Fake）均由模型在反馈后合法改写接受，无控制器静默改标签；40 条均未因标签一致性出现系统失败。
4. **纠正候选保护与报告原文保护**：`report_check` 40/40 `verbatim_preserved=true, source=model, normalization_applied=false, fallback_generated=false, tool_status_separate=true`；模型改写后的候选按最新 candidate 重验证并受保护；379ce 报告残留句经 1 次 extra-final-only 重写后 pass_after_correction；无报告静默覆盖/自动前缀/规范化/兜底改写；`extra_final_only` 8专项 0、16快 0、16深 1。
5. **快/深输出协议统一与隔离**：A3 fast runner 关闭 FIRST LOOK/fast_first_look/fast_real_guard/LAST CHECK/candidate_exclusion；B2 deep runner 保留 LAST CHECK 与 candidate_exclusion，不启 Thinking/LoRA；40 条 trace 双层核对通过（fast 无 synthesis/candidate_adoption_audit、last_check=false；deep 有 synthesis/candidate_adoption_audit、last_check=true；记录 runtime 与请求 mode 一致），全量 CPU 测试 2411 passed/6 skipped/2 warnings，无新增真实失败。
6. **BG-01（已解决/核验）**：工具调用后“专家剩余预算”状态提示与真实 tracker/预算一致；本轮 40 条 `bg01_stale_notes=0`（历史真实 1,425 条 0 stale），无预算错位/提前耗尽；extra-final-only 1 次为正常轮耗尽后的合法报告重写，不是 BG-01 状态错位。
7. **KI-14199.8-01～05（已修，§14.199.9；§14.199.10 真实验证确认）**：
   - 01 `fabricated_expert_result` 未调用专家能力/可用性/条件句误报：40 条 0 次；e292/67b9/3f2d/b82d 等不再误拒 → **已解决（未系统性复发）**。
   - 02 `misattributed_field` 数值归属误报：仅 1 次真阳性（deep16 60fed 把 reliability .621015 说成 response 最高 .621，实际 response .610），正确检出并由模型修正接受；cd2c 等 area 误配未复现 → **已解决（无系统性误报）**。
   - 03 `fabricated_value` 面积/响应误配：0 次；310b `<0.02%` 不再误报；310b 新 SF 为真实 `comparison_inequality_mismatch`（模型改写正文仍保留“均高于 .57”错误比较句，c3=.553584 不> .57） → **旧误报已解决；语言边界残留见暂缓第 1/8 项**。
   - 04 reasoning/report 旧句定位反馈：6536/aa470/b82d/379ce 精确定位 field/sentence/实际已测证据，6536/aa470/379ce 改写后接受且报告逐字保留 → **已解决**。
   - 05 LAST CHECK 与 certainty 互斥动作反馈：e292 权限 normal 允许重测 TruFor 并正确接受；40 条复核轮 allowed_actions/tools 与 footer 一致、互斥动作句 0、permission_refusals=0 → **已解决**。
8. **Precision/F1 统计口径修复（§14.199.8 已修/已确认）**：使用 `scripts/eval_metrics_confusion_14199_8.py` 从混淆矩阵直接计算 Real/Fake P/R/F1 与局部/二元指标；本轮 8专项/16快/16深 全部由该模块计算，未再使用历史互换分母；历史 §14.199.7/§14.199.8 记录保留原样，旧 §14.199.7 错误数值不覆盖。
9. **KI-14199.8-06 状态说明**：按用户本轮范围，**未修改** `_candidate_policy_gap`/单专家强候选/local Uncertain 复核（函数 SHA 保持 `99d0ee54…6c6d`）；列入暂缓第 2 项。§14.199.8/§14.199.9 文档中“06 未修前不建议直接合并 main”的历史建议保留；本轮用户明确以工程稳定性为验收、06 及下列局限只登记不修补，验收通过后按 §14.199.11 合并 main 并冻结正式 Base，2000 图阶段须携带本清单使用。

### B. 暂缓事项（本轮只登记，不再修补；不扩大控制器职责，不自动开启新一轮修复）

1. **未调用专家结果自然语言边界漏检（暂缓）**：未调用 PIM 时模型写“PIM 本次已检测到局部异常。”、“PIM 仅返回热图，本次已检测到局部异常。”等仍可能绕过/误过自然语言校验边界；本轮 310b 的“均高于 .57 的表述错误”引用式改写继续触发真实不等式拒绝，属校验器对引用/反事实/自我更正语义的理解边界。仅记录，不新增规则。
2. **KI-14199.8-06 单专家强候选及局部 Uncertain 复核范围（暂缓/未修）**：`_candidate_policy_gap` 未覆盖无 overlap 单专家 TruFor strong_candidate（预计算 strong_candidate 未充分使用）、local=Not tampered/Uncertain 时部分强候选未逐项列出；本轮 67b9 无 LAST CHECK、3f2d/b82d/f64a 候选排除/局部 Uncertain 仍受此局限，16深代表样本 LAST CHECK 触发 14/16；不要求本轮修复。
3. **CG-01 快判弃权未明确点名工具复核条件（暂缓）**：`state_machine/controller.py` fast Uncertain 未点名 trufor/pim 的局部缺口不触发 closing_gap，仍只触发固定 fast Real 复核；本轮 fast 16 PIM 0 调用、LAST CHECK 关闭；保留历史记录。
4. **深判过度弃权/局部强证据未采纳/弱证据过度采纳（暂缓）**：模型能力/策略问题，非控制器工程问题；本轮 Stage1 6536/aa470/b82d 及 16深 f68a/8e9b、9cf/379ce/f87b 出现局部 Uncertain 弃权（16深局部弃权 5；局部 FN4=显式 Not tampered 2+Uncertain 2），57961/f64a 强局部证据未采纳，f87b/3f2d 等候选排除仍是模型语义判断；记录并留待后续模型/SFT/策略评估，不在本轮改提示/阈值。
5. **首调依赖 PROBE / PIM 主动复核不足 / LAST CHECK 依赖（暂缓）**：本轮 40/40 首调均为 PROBE；fast 16 PIM 0 调用（历史延续），deep16 PIM 8/16（历史 10/16）；LAST CHECK 是 B2 主要补测触发（Stage1 7/8、deep16 14/16；重测触发 Stage1 6、deep16 12），模型首轮自主选择 PIM/主动复核仍不足；fast 无 LAST CHECK 为既定 profile。
6. **人脸/文档/复杂生成式局部编辑专家能力限制（暂缓）**：PROBE/DINOv2 整图生成倾向、TruFor/PIM 局部热图对复杂生成式编辑、文档/人脸细粒度局部编辑存在领域误判/漏检/可靠性差异；Stage1 67b9/3f2d、16深 3ba/f64a/4749/57961/40d2 等模型或专家边界样本保留；不把专家能力限制归因于控制器。
7. **PIM 缓存命中遥测不完整（暂缓，KI-14199-7-01）**：`experts/pim.py::_get_map()` 命中缓存直接返回不追加 `cached=True` timing，`SessionExpertProxy` 误记 `cached=False`；本轮 PIM 真实调用 10 次（Stage1 2、deep16 8）全部验证为真实缓存命中（mtime 早于 batch、耗时短、无推理），遥测误标 false 10 次；本轮 expert_calls_cached 全部命中、uncached 0。未修专家代码，分析侧已区分 `pim_cache_hits_verified_telemetry_false`。
8. **自然语言校验规则复杂度及自动审核与独立人工审核区别（暂缓）**：`utils/evidence_ledger.py`/`validation_pipeline.py` 规则已很复杂，仍以文本正则/字段/候选归属近似语义；310b 引用式自我更正、未调用专家自然语言边界说明自动规则不能替代独立人工审核；后续评估报告/工作台须保留自动校验通过与人工复核分离标记，不能把自动 pass 当作人工真值审核；本轮不再扩写规则。
9. **其他有效历史遗留（暂缓/持续监控）**：
   - `KI-14199-7-02` 深判 B0B2 局部能力/闭合可靠性不足（历史 260 局部 F1 .4157，低于单专家 TruFor 阈值 .5368；定位 hit 24.62%）；本轮小样本 16深局部 F1 .6667 仅为选定子集，不能推翻历史 260 局限。
   - `KI-14199-7-03` 快判首调 PROBE 100%、PIM 0、自主复核不足；本轮延续。
   - `KI-14199-7-04` A3 相对 A1 的权衡（历史 260 A3 174 vs A1 168，但 RealFP/弃权/自然-G 等权衡）；本轮 16快 小样本不作为重新选型依据。
   - 历史 KI-14199-8-06、CG-01、校验语言边界、PIM 遥测等均保留原节记录；不删除、不重编号、不因本轮冻结而宣称已修复。

### C. 结果与使用限制

- §14.199.10 真实验收结果：8专项 6/8 correct、1 wrong、1 SF（310b 模型语言边界）；16快 10 correct/5 wrong/1 abstain/0 SF，较历史子集 +2；16深 9 correct/5 wrong/2 abstain/0 SF，较历史子集 +1，局部 TP4/FP0/FN4/TN5；三组 0 新增真实测试失败、0 协议违规、0 预算耗尽、0 强制结案、40/40 报告原文保护、BG-01 stale 0。仅证明工程稳定性与 01–05 不系统性复发，不证明 8 条全部恢复或 260/2000 正式精度提升。
- 后续 2000 图正式评测须携带本清单：保留自动校验/人工审核双轨，记录所有残留模型错误/弃权/证据采纳不足/语言边界；不得将本轮小样本或离线回放推算写成 260/2000 正式成绩。

- **§14.199.11 冻结状态补记（2026-12-26）**：正式 Base 运行时 `ff2f5370`，实验分支最终 `1cf27d9b`，`main` 合并提交 `4c3b64fa`；合并后 CPU 全量测试 2411 passed/6 skipped/2 warnings（72.04s，EXIT0），合并内容无原始数据集/模型权重/缓存二进制/临时文件；统一 Base 说明根目录 `BASELINE.md`。本清单 A/B 两节为冻结后正式遗留基线：本轮不再修补 06、自然语言边界、PIM 遥测、深判过度弃权/采纳、首调 PROBE/PIM 自主复核、专家能力、校验规则复杂度及历史遗留；后续 2000 图正式评测须携带本清单，自动校验与人工审核分离，不将离线回放或小样本成绩冒充 260/2000 正式成绩。


## §14.200.2 数据准备新发现问题与处理（2026-12-26T17:48:52+08:00，保留全部历史编号；不修改 Base）

1. **KI-14200.2-01 Chameleon 与 GenImage Real 精确重叠（跨数据集底图复用）**：Chameleon real 14864 个文件包含 GenImage `dataset/Real` 全部1000个 UUID（精确同图；fake无重叠）。处理：Chameleon 样本池95个重叠候选全部黑名单；正式Chameleon R70/候补R8均改用非重叠源；报告与选样manifest记录。风险：未在全部 Chameleon 26133 中扫描除 UUID 外的感知近似；已由选后与历史近重复筛查覆盖。
2. **KI-14200.2-02 §14.200.1 历史隔离遗漏（已补隔离并替换）**：Columbia `columbia_uncompressed_20261201`+`columbia_b7_20261202` 开发集33 stems中25个不在原direct70（影响选样11张）；EditBench verification-5（`eb_gen_015_sawfish,025_dog,029_pig,064_triangle,114_three`）有4张在剩余池被选中（EditBench 60→56，FakeFlickr E +4替补）；FFHQ-FM GAN/Diffusion历史使用ID union=54（跨变体底图1张被选中，22 pool候选黑名单）；OpenForensics Val 15张与历史eval/pilot50视觉重复（2张被选中，全部15黑名单）；AutoSplice按“所有已知SFT训练/验证/候选/教师/LoRA”口径 direct229∪候选池2173覆盖2272/2273 base仅剩1→整源排除并FakeFlickr R20/T30替补。选后精确意外重叠0、formal-reserve近重复0。
3. **KI-14200.2-03 全图/近满掩码标注异常（已全库扫描排除）**：FakeFlickr 2745 unique masks中52条候选掩码≥95%（含多条1.0全白），CoCoGlide 512 masks中5条≥95%（含0.9977）→全部黑名单排除；选后无≥95%掩码；仍需人工复核≥80%的7张（EditBench1/FakeFlickr2/IMD1/CoCo3）。Columbia edgemask为弱边界RGB非精确掩码；OpenForensics polygon栅格化face-region非精确编辑掩码；Korus保留0/128/255三级GT；AIForge/DocTamper小目标mask normal。
4. **KI-14200.2-04 WildRF 归档实际状态与§14.200.1不一致**：云端当前只有 `WildRF_test_only.zip`（2503图），§14.200.1记录的full 5613不存在；本轮全部WildRF配额（正式251+候补26）由test-only满足；WildRF raw重复75对（reddit/twitter相邻文件）已去重。
5. **KI-14200.2-05 自动内容预分类能力有限（非鉴伪模型；待人工）**：离线 ExtraTrees OOF 66.74%，活动召回0、建筑0.2；正式仅686/2000来自可靠元数据，1314为自动预分类（大量低置信度）。因此正式532张/候补57张自动列入待人工（内容低置信度520/57为主）；内容目标偏差（人物580/400、活动23/300等）不强行改标签凑配额。后续必须人工审核确认内容类别，不得将自动分类当精确真值。
6. **KI-14200.2-06 疑似近重复模板文档未自动判重**：AIForge xfund `000003975:T` vs `000003968:T`（pHash2/dHash2/aHash0，MAE7.23，不同XFUND form）与 `000004039:T` vs 历史 `xfund_00662`（pHash14/dHash4/aHash3）为模板相似；按要求单独标记待人工，不自动删除/替换；workbench near_duplicate_suspected=3 formal。
7. **KI-14200.2-07 年代/内容二级目标结构性偏差**：固定数据集配额下年代140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127）；内容/年代为二级目标，主配额/RGTE/隔离优先；若需严格分布需调整数据集配额或获取CASIA v1/DSO/NIST等（本轮未下载、不擅改）。
8. **KI-14200.2-08 工作台/自动化边界**：自动检查（pass/notes/needs_human）与人工审核分开存储；localStorage为浏览器本地存储（file://下 Chrome/Edge 通常可用，失败代码回退内存并可用JSON/CSV导出）；审核工作台assets为压缩/中等分辨率展示资源，正式评测必须使用 candidate/images 与 inputs.json；参考图不得进入模型输入。工作台与ZIP未入Git；未冻结，等待用户审核后另立冻结步骤。


## §14.200.3 冻结阶段新发现、残留风险与口径披露（2026-12-26T19:03:15+08:00，保留全部历史编号）

1. **KI-14200.3-01 AIForge模板/近重复披露（未自动判重）**：最终AIForge-Doc-v2 131张（正式120+候补11）SIFT≥60共6对，均为XFUND/wildreceipt同模板/logo/栏目局部重合（不同page_group或R-T模板，pHash高/填写内容不同；按“相同模板填写内容不同不必一律排除”保留并披露）；历史参考疑似近重复6行=1张（sample_id `36a46eaa56aab417cd3a`，pHash14等）继续标near_duplicate_suspected待人工，不自动判重。原#554/#512决策对已通过决策替换解决。
2. **KI-14200.3-02 Columbia组件级映射与严格去重口径**：180 splc背景180/180与auth tile直接像素精确匹配（median≤2）；camera2 patch SIFT匹配175/180，5张未唯一映射均为未入选低纹理样本；所有最终入选T有完整映射。最终入选Columbia42张（正式39/候补3）使用56个auth-tile全部唯一，T两两SIFT≥40对=0；额外移除13正式（12T+1R）+停用3候补（地砖两组背景复用、donor复用组、R-T patch-donor同源）；3个decision preferred（#1988/#1995/#1990）因自身属于额外donor复用被严格去重，已记录冲突并保留对应组另一preferred。未对“同物理场景不同相机/不同tile”一律排除；Columbia弱边界edgemask仍非精确掩码。
3. **KI-14200.3-03 DocTamper候补补齐同版面风险已拦截**：在候补补齐SIFT审计中发现候选`DocTamper:FCD_000000002`与正式`FCD_000000539`为同段文字/相似裁剪（206 inliers、bbox面积0.703、warped med14/same10 0.405），冻结前改为`SCD_000016841`（对最终35张DocTamper最大inliers=4，mask area0.0134、mask对齐正常）；最终DocTamper SIFT≥60对=0。保留此记录以说明额外复核生效。
4. **KI-14200.3-04 掩码/定位口径变化与分母披露**：因Columbia T由29→14等替换，正式掩码结构变为 binary393/3level92/request210/polygon91/weak14（候补binary45/3level6/request20/polygon9、weak0）；weak/request/polygon/IMD观察与direct pixel严格区分。主bbox/mask IoU实际分母正式783（800-weak14-IMD歧义3）、候补80；IMD3仅观察子集计分且保留分类；不得把request/polygon/weak当精确像素掩码。
5. **KI-14200.3-05 候补补齐内容分布轻微变动**：正式29替换均按槽位视觉内容类别匹配，正式视觉分布与用户认可值完全一致（468/218/332/336/311/335）；候补因停用/升正式/补齐及视觉预审最终为人物49/文档20/自然30/建筑30/商品29/活动42（相对§14.200.2候补商品/自然±1），无候补内容硬配额，按本地视觉预审如实记录；原自动分类保留于auto_content_*，内容标签不改R/G/T/E/局部真值。
6. **KI-14200.3-06 自动待人工状态口径更新**：应用本地视觉预审后，原自动内容低置信度不再作为待人工原因（转为original auto informational），正式needs_human 11（mask≥80% 7、very_dark2、very_bright非文档1、near_duplicate_suspected1），pass_with_notes735、pass1254；候补needs_human0、pass_with_notes81、pass119；auto_check与20项人工决策/本地视觉预审分开记录。
7. **KI-14200.3-07 新增raw视觉预审来源与主观性**：33张新raw（正式7+候补26；T21全部完成mask叠加/bbox对齐检查）由assistant contact-sheet视觉预审；其余2200分类来自本地resolved2200.csv。两者来源字段分开：`local_visual_pre_review_14200_3` vs `assistant_visual_pre_review_14200_3`，原自动分类完整保留；视觉分类非鉴伪模型结论，细粒度类别仍具主观性；未依据鉴伪模型/专家结果选样。
8. **KI-14200.3-08 工作台/校验/存储边界**：新工作台localStorage key=`benchmark2000_review_v1_frozen`；旧候选工作台/旧ZIP保留；新ZIP路径 `dataset/benchmark2000_v1/review/benchmark2000_frozen_review_workbench_20261226.zip`（388,187,797 B，SHA-256 `a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`）；ZIP/assets不在Git；冻结目录内所有文件由`SHA256SUMS`覆盖（10838条，校验通过）；大型images/masks/ZIP/workbench留云端，Git提交脚本/轻量清单/统计/文档；GenImage47旧test split/no_known_use严格隔离口径不变并继续披露。

## §14.200.4–14.200.8 冻结2000七组评测已知事项（2026-12-26）

- **KI-14200.4-01（PIM缓存命中遥测，续 KI-14199-7-01）**：PIM expert_timings 的 `cached` 标志在评测层仍可能显示 False；2026-12-26 batch001验证实测 G 2/2、E 20/20 均实际命中共享 `pim_raw` 缓存（缓存文件存在，调用耗时 0.001–0.072s，远低于实测冷启动均值 0.371s）。按用户要求不修改认证运行时，在评测层通过实际缓存文件+耗时核对，分析中区分遥测与验证命中。
- **KI-14200.4-02（固定三专家E的合法系统失败）**：E 固定 PROBE→TruFor→PIM 会消耗固定轮次，batch001中3/20在模型正式裁决后触发客观证据校验/证据引用校验失败（extra_final_correction_objective_validation_failed / correction_evidence_reference_failed），按运行时原样记 SYSTEM_FAILURE 且 synthesis skipped_invalid_verdict；不得为改善分数重跑或改动策略。D batch001无此类失败。后续全量按同一口径保留并统计。
- **KI-14200.4-03（G batch001来源标注）**：batch001 G 由冻结 §14.139 `scripts/run_vllm_14160.py` 完成（20/20, wall 711.335s），其轨迹/配置核对与 G 组定义一致（prompt `21814714f746a70f`、tools三工具、last_check/candidate_exclusion开）；在评测层补充 `benchmark2000_provenance.json`/`batch_done.json` 元数据而不改记录，后续批次统一用 `scripts/run_benchmark2000_vllm.py`（G/D/E同一冻结B2运行时）。
- **KI-14200.4-04（E耗时与固定动作计数）**：固定动作由 `FixedDualMLLM` 以协议合法文本轮注入，不经过真实MLLM生成；记录中 `model_turns` 包含强制轮，`model_calls` 仅真实MLLM调用轮，成本分析分开计数（程序注入固定动作 vs 真实MLLM调用）。E每批wall约591s、D约413s、G约711s（batch001实测，vLLM c4共享前缀缓存+batch-invariant），全程预计约55.6h；不改变并发/策略以加速。
- **KI-14200.4-05（磁盘/工作台资产）**：大型图片/专家缓存/记录/轨迹/工作台assets/ZIP保留云端`dataset/benchmark2000_v1/`与`sft_data/benchmark2000_formal_14200/`，Git仅提交脚本、轻量配置/清单/分析/报告/进度文件；不删除历史数据/实验。

## §14.200.4–§14.200.8 冻结2000七组最终结果与遗留事项（2026-12-29）

- **KI-14200.8-01（E固定三专家合法SYSTEM_FAILURE）**：全量E formal SF=128/2000（raw SF=1），主要来自固定PROBE→TruFor→PIM后模型正式裁决触发客观证据引用/校验失败，按运行时原样保留为SYSTEM_FAILURE且不重跑；G SF=37/2000、D SF=45/2000、F SF=2/2000。该差异是固定三专家与自主/双专家对比的重要结果之一。
- **KI-14200.8-02（PIM遥测续）**：全量PIM缓存命中遥测cached=False与真实缓存命中并存，仍以实际缓存文件+极低耗时在评测层验证，未改运行时；相关Ki-14199-7-01/KI-14200.4-01继续有效。
- **KI-14200.8-03（最终工作台体积与云端边界）**：工作台目录约6GB（images/masks/maps按硬链接或派生缩略图、13607文件、完整性missing=0）+独立ZIP 2.49GB（SHA e6a8678a…d7cfca），Node校验29项PASS；大型assets/ZIP/缓存/records/traces及per_image_long(47MB JSON/21MB CSV)留云端不入Git，Git仅保留轻量脚本/配置/分析/报告；交付后磁盘余量约4.5GB，后续重跑或重打包需先确认空间。
- **KI-14200.8-04（最终分析导出修正）**：发现并修复`paired_comparison.csv`表头固定导致local F1/localization IoU字段未导出、macro-F1配对bootstrap CI错误为0；已重跑分析/报告并复核局部/定位/CI字段；模型/专家结果未变，未重跑任何评测样本。
- **KI-14200.8-05（数据与公平性披露保留）**：GenImage47为历史旧test严格隔离来源；AIForge模板风险1张历史疑似近重复+6模板对保留披露；候补200未计入正式；未按模型结果换样；B/C不产生正式整体裁决，F无正式局部裁决，D/E固定动作为程序注入并单独计成本；所有采纳/冲突/失败归因为自动规则/运行时semantic_audit，非人工审核。

## §14.201 H 裸Qwen3-VL 2000图对照遗留与披露（2026-12-29）

- **KI-14201-01（H固定提示最终版）**：最终提示版本 `h_bare_qwen3vl_zh_v1_20261229`，sha256 `fb9d7ef8b033e3436bc336ad0dcd0d867353a45d2bd39bae6cfce09ad20f083a`，原文 `sft_data/benchmark2000_h_qwen_14201/config/prompt.txt`；保留用户给定的全部判定语义，但将JSON示例的斜杠占位改为明确“verdict必须为...之一；local必须为...之一；report...”表述以避免模型照抄占位符；整轮未改词。
- **KI-14201-02（H raw/formal与失败分布）**：本轮H 2000/2000全部JSON可解析、字段/标签合法、无截断/冲突/推理失败，因此formal=raw且coverage=1.0（仅28条主动Uncertain留在分母）；预设的formal SYSTEM_FAILURE与raw/字段可解析口径已在 `config/protocol_h.json` 固化，未来若出现格式异常按该协议记SF，不重试择优。
- **KI-14201-03（H能力边界）**：H总体Acc=0.5460/MacroF1=0.5271，但Real recall=0.9550、Fake recall仅0.2733；局部F1=0.2453、Recall=0.1775、未编辑FP率=0.1800；强偏Real，对局部编辑/整图生成漏检明显；数据集最差FFHQ-FM-Diffusion 0.0、OpenForensics 0.10、DocTamper0.10；内容人物.4808/文档.4862最低；定位指标N/A（H无bbox/坐标要求）。
- **KI-14201-04（H vs F/G协议与后端差异）**：H为单轮直接问答（仅图像+固定提示，无system/历史/工具/专家/证据/LAST CHECK/纠正/synthesis）；F为shared_batch c6（非vLLM）自主快判；G为vLLM c4多轮自主深判+synthesis；D/E为固定专家注入深判。H−F/G/D/E差值不能全部归因于专家证据；局部G/E的准确率低于H（因局部弃权G479/E308及SF G37/E128）但局部F1显著高于H，相关方向与检验已在paired_comparison.csv/REPORT_14201.md明确区分。
- **KI-14201-05（H审核页复用/云端产物）**：H独立对照页 `review_h/index.html` 通过相对路径复用原七组工作台图片/掩码/maps/完整详情数据，未复制图片、未修改原工作台；增量ZIP 2.4MB仅含页面/data/说明（SHA f06c573e…e24），Node校验25项PASS、资产missing=0；ZIP及review_h目录留云端不入Git，逐图对照/原始输出/轻量分析/报告/校验JSON入库；原七组工作台与结果保持原样。

## §14.202 I 组 FakeVLM 2000 图对照遗留与披露（2026-12-29）

- **KI-14202-01（官方问题/解析与UNPARSEABLE）**：逐字官方问题 `<image>Does the image looks real/fake?`（sha16 `16432b78fef38ef6`，无system/chat模板/额外要求）；复现官方eval.py第一/第二句 `'real'/'fake'` 子串逻辑，但移除官方 random.choice 兜底，统一记 `UNPARSEABLE` 并计入formal分母（不是预测Real/Fake，system_failure指标=UNPARSEABLE+推理失败）；无Uncertain选项故abstain=0；独立整词生成文本灵敏度解析结果Acc 0.6035/Macro-F1 0.602与官方差异0条，全部原文保留于analysis/i_parse_disagreements.csv/jsonl，未回改官方标签。
- **KI-14202-02（环境/官方API差异与FA2生效）**：隔离venv transformers 5.14.0移除了`use_flash_attention_2`参数，按等价`attn_implementation='flash_attention_2'`加载并验证model/LM配置与preflight实际触发flash_attention_forward 56次；本地processor元数据对应官方revision `a272c74`，因5.14默认读取缺少patch_size需显式设置patch_size14/vision_feature_select_strategy default/num_additional_image_tokens1（与既有official_padded验证路径一致），逐图确认image tokens576/nonpad586；flash-attn 2.7.4.post1为sm89源码构建并安装到隔离env；官方model generation_config经transformers 5.14加载后仅pad/bos/eos生效、未传采样参数；与官方模型保存的transformers 4.45.2存在版本差异已披露。
- **KI-14202-03（I能力与输出形态）**：I总体Acc 0.6035/Macro-F1 0.602，Real recall 0.6775、Fake recall 0.5542、RealFP 258；输出正常分类+解释 1196、仅标签 804、UNPARSEABLE 0、推理失败 0、异常字符 1300（主要为U+042A Ъ）、重复 68、达到256上限 317，解释率 0.598；最差/最好数据集 DocTamper 0.0/EditBench 1.0，最差/最好模块 M2_local_600 0.48/M1_whole_400 0.695；FakeVLM只产生图像级结论/解释，local/localization N/A，不赋局部标签或定位。
- **KI-14202-04（I vs A–H协议/后端差异）**：I为官方HF LlavaForConditionalGeneration BF16+FA2、每冻结批16+4、workers16、单轮、无工具/专家/synthesis；H为vLLM c4裸Qwen单轮；F为shared_batch c6非vLLM自主快判；G为vLLM c4多轮工具/证据/synthesis；A–E为单专家/固定注入。I与H/F/G/其余组的差值不能全部归因于模型或解释能力；逐图挽回/恶化与McNemar/配对bootstrap CI/成本均在REPORT_14202.md和analysis/paired_*。
- **KI-14202-05（审核页复用/云端产物）**：I增量审核页 `review_i/index.html` 通过相对路径复用原七组工作台原图/掩码/maps/详情（未复制图片、未修改原工作台或H页），展示FakeVLM原始解释及H/F/G并列与误判/截断/解析异常筛选；独立增量ZIP `benchmark2000_i_review_delta_14202.zip` 5000044B SHA `9c97bebdf0e19eacf293277d3a8bf3bd1ba34336a167ad712509d766743013f0`；Node校验PASS（checks=37, missing=0）；ZIP/review_i/batches/logs/env_setup/完整FakeClue test.json/tokenizer快照留云端不入Git，轻量config/manifests/analysis/report/原始输出入Git。

## §14.203 J 组 FakeShield 2000 图对照遗留与披露（2026-12-30）

- **KI-14203-01（官方兼容环境与无框路径）**：复用部署 runtime312（Python3.12.3/torch2.5.1+cu124/DTE transformers4.37.2/MFLM vendored transformers4.28.0/tokenizers0.15.2）与26文件全哈希通过权重；官方repo 490文件diff0；仅 smoke/loc 修改 `['model/llava/llava_with_region_arch.py', 'test.py']`（去gradio/PNG后缀/NO_SEG/assert bboxes None/random.seed0；region_encoder=None且仅非空bbox抛错；vendored transformers版本约束放宽）；2000正式样本均 bboxes=None，不调用region_encoder，官方无框推理路径不变；与作者原 Docker(Python3.9/PyTorch1.13/CUDA11.6/MMCV) 环境差异已如实披露，未证明逐值等价。
- **KI-14203-02（统一迁移口径 vs 原生任务）**：统一总体将DTE明确篡改阳性→Fake、明确未篡改→Real，并按R→Real、G/T/E→Fake计分；FakeShield原任务是篡改检测+定位，G整图生成在原生语义可能为未篡改，因此统一口径不是原论文成绩；已同时报告完整2000/RG1200/RT1450/GE550/TE800/RG无局部编辑误报，以及局部DTE文字与最终非空掩码两种检测口径；解析采用明确最终结论+否定/条件/矛盾处理，UNPARSEABLE计入formal分母（本轮0）；官方字符串 `has not been tampered with` 跳过机制未改动，自然语言/路由不一致 {'consistent_skip_negative': 1080, 'consistent_enter_positive': 826, 'entered_but_text_negative': 94} 已逐条记录。
- **KI-14203-03（J能力/解释/定位结果与失败传播）**：统一总体Acc 0.587/Macro-F1 0.587；局部文字Acc/F1 0.573/0.4748，掩码严格 0.548/0.4771，状态分布 {'skipped_official_not_tampered': 1080, 'valid_nonempty_mask': 906, 'empty_mask': 14}；定位primary783端到端bbox/mask IoU 0.1912/0.1583，进入条件Den=393，有效掩码条件Den=391 IoU 0.3829/0.3169；解释有效/仅标签/对象/位置/依据代理 1.0/0.0/0.9595/0.9975/0.9995，异常字符0.0005/重复0.0045/截断0.0005/模板重复0.0/矛盾0.0005/阳性无有效掩码7；所有解释指标明确为自动/规则代理，人工视觉审核sheet pending未伪造。
- **KI-14203-04（A–J协议/后端差异与配对）**：J为DTG resnet50+DTE-FDM fp16单图采样(temperature0.2/do_sample/top_p=None/beams1/max1024)+按官方路由条件MFLM bf16(无框/512)；I为FakeVLM HF batch16+4 FA2；H/G vLLM c4；F非vLLM c6；D/E固定专家注入；横向差异不能全部归因模型能力；J vs I/H/F/G/D/E与J局部/定位配对结果、McNemar/bootstrap CI、逐图挽回/恶化均在REPORT_14203.md与analysis。
- **KI-14203-05（审核页/ZIP/云端边界）**：J独立审核页 `review_j/index.html` 复用原七组工作台原图/GT/详情（未改原工作台），展示J预测掩码/叠加、DTG、原始检测/定位回答、G/I/H/F等其他组并排，支持数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧筛选；独立ZIP `benchmark2000_j_review_14203.zip` 60392890B SHA `6b947106bbcefd05e34600d014716ad1c3b59544235818a1f513b27b02fc785f`含review_j与J masks/overlays（不含原图/GT复用原工作台）；Node校验PASS checks=48、missing=0，HTTP校验PASS；ZIP/review_j/batches/logs/masks/overlays留云端不入Git。



## §14.204 解释质量、证据支撑与定位一致性离线评价（2026-12-30）

- **KI-14204-01（自动规则代理 vs 人工正确率）**：本轮完整性/具体性/依据类型/模板/空间一致/证据支持均为可复现自动规则代理，不是独立人工解释正确率；G/I/J 对象语义是否正确、证据是否真实支持结论、强证据未采纳是否合理等必须由人工视觉审核确认。随机200与典型问题集人工评分字段全部空白 pending；AI预审仅8例且明确标记为非独立人工审核（`analysis/ai_prereview_14204.json`），不得冒充人工金标。G 37/2000无synthesis已单列，绝不静默用report/reasoning替代。
- **KI-14204-02（J 94条官方路由异常与反事实边界）**：独立复核94条=88真实阴性未命中固定短语+6否定直拍/插画解析歧义；46R/25G/15T/8E、87非空掩码/7空；94/94 MFLM输入固定前缀与阴性DTE原文冲突；64条未编辑局部FP；23真实编辑虽全非空但Mask IoU均值0.009399/最高0.124452，严格IoU=0有10条（局部预审“无交集11条”未强行采用，逐条见route94_detail.csv；hit≥0.1仅1条）。反事实S1（按解析标签全跳过94）使局部掩码FP499→435、SF14→7、F1 0.4771→0.4744、predictAny391→368、总体Acc不变；S2（6歧义阳性+88跳过）总体Acc0.587→0.589、局部文字F1 0.4748→0.4730、掩码F1 0.4726。反事实不生成新掩码、不覆盖§14.203正式成绩；机制缺陷（字符串路由漏跳+固定前缀冲突）与总体均值影响有限需区分报告。
- **KI-14204-03（G 证据可追溯性正反两面）**：正面证据链/ID/数值高保真：order/chain一致2000/2000、证据ID/候选ID缺失0、数值引用直接/阈值支持10,724/10,763(99.64%)、accepted区域精确候选匹配359/362样本(373/376区域)、多源低重叠合并0。问题需保留披露：Ledger findings命中141样本(defect101)、未测量写成已测量11/已测量写成未测量8、accepted区域来源不匹配2、独立数值不可支持39；强候选未采纳crosscheck139（既有strong_hit_not_adopted41）、无强候选但final Tampered独立120(summary129)、既有weak_evidence_over_adoption131、无强候选却强宣称116（reasoning102/synthesis18/report7）、synthesis方位与最终区域disjoint69；阶段文本传递report→synthesis新增无来源事实36样本、结论矛盾83、局部矛盾51；reasoning→report数值丢失98.15%为短摘要文本级现象，不等于模型内部上下文丢失，但synthesis新数值/新事实与矛盾需人工复核。I/J无独立专家链相关指标N/A，不将无工具调用记为解释错误。
- **KI-14204-04（J 模板指标口径与指标对照）**：统一句级模板指标对J为0/去模板唯一率100%，因J每条完整句多含具体对象/场景；但J lighting/shadow依据98.10%、通用无对象/位置lighting分句56.55%、最高频固定lighting子句实例157次、成对4-gram Jaccard 0.2334为三组最高，且固定Judge basis清单结构明显——不能据句级模板0推断J无模板化（已在协议/报告披露口径）。I 原始重复77.65%、去模板唯一23.65%、模板分句实例28.78%、标签/套话65.25%、异常字符1300/截断317；G去模板重复0/具体对象95.26%/对象+位置74.12%，但lighting/shadow仍有41.01%（通用分句5.40%）且G对象/方位语义正确性未人工验证。
- **KI-14204-05（高IoU≠解释可靠与空间代理局限）**：primary783高maskIoU≥0.5 G109/J125，解释仍可疑G2/J6；AI预审a501/c635（J mask IoU≈0.948/0.953但文字lower right与左下目标相反）与8c4b（G bbox≈0.75框左脸但文本说右侧奖杯嵌入人脸）说明定位IoU与语义解释正确性须分开评价。空间代理基于64×64栅格containment，多区域/大面积mask、方位指代不明、前景/背景词单列或排除；I仅约5%可评价覆盖率不可外推；G bbox与J像素掩码形态不同，均未修改正式Prediction–GT指标。G/J/I三组横向差异不得全部归因于解释能力（后端/提示/证据工具/输出形态不同）。
- **KI-14204-06（增量包与云端/边界）**：`review_delta/` 以sample_id接入，不重复制作完整2000工作台；仅新增G最终区域叠加156张，原图/GT/热图/J掩码引用既有相对路径，资源缺失0；ZIP `review_delta_14204.zip` 29163571B SHA256 `8ffd5c976e3a9ff62e48cb8b482da326124454dd6da11a63ef74646bfdb21ee2`；ZIP/data/JS/大JSON/逐句mentions/日志留云端不入Git，轻量报告/汇总分析表/脚本/协议/字段说明/资源映射/integrity入Git。未改Base ff2f5370/main a6138164/A–J正式成绩/历史产物/统一工作台，未重跑模型/专家，未SFT，未合并main。


## §15.1 训练数据资源、深判轨迹接口与算力成本盘点（2027-01-02）

- **KI-15.1-01（训练许可缺口）**：本地可核的明确研究/非商业/学术许可仅覆盖 6 个数据集 38,661 行（精确唯一 38,608；AIForge CC BY-NC-SA 4.0、AutoSplice 学术非商业、COVERAGE 非商业研究、Korus 教育研究、Chameleon 本地记录仅学术、Synthbuster/RAISE 非商业但合成部分待确认）；CoCoGlide 618 行需逐图 Flickr/CC 许可审核；其余 12 个数据集 83,537 行（精确唯一 81,398，含全部 E、DocTamper、OpenForensics、FakeFlickr、FFHQ-FM、GenImage、WildRF、IMD2020、CASIA 等）本地无明确许可文件，入训练池前必须获上游条款/负责人确认。MNW 1,100 行（R100/G1,000）明确仅评测禁止训练；CORD 100 无真值。不得把未核实许可数据集直接计入“可训练量”。
- **KI-15.1-02（来源组导致可用量收缩）**：严格同源隔离后 Columbia auth-tile 图（96 auth+180 splc 巨型连通组件）使 T 清零、仅剩 69 张孤立 R；OpenForensics 全部 9 张 real-only R 已在冻结 formal 中，剩余 R=0/T7,199（polygon 非像素 mask）；AIGI-Bench 仅剩 13（R12/G1）；Synthbuster G 仅剩 7（R867）；FFHQ-FM 跨 GAN/Diffusion 354 个共享身份组、冻结后剩 1,620 行（R875/T745）；FakeFlickr 剩余 726 源/7,260 行且每组 10 行强相关；E 类仅 FakeFlickr+EditBench，剩余 2,968 行但只有 790 个独立来源组。§15.2 必须按来源组件分组划分，禁止按行随机切分；如要复用 Columbia T 需负责人显式接受共享 auth-tile 风险。
- **KI-15.1-03（精确重复与跨数据集泄漏发现）**：全池 CRC32+size→SHA-256 复核 2,701 个精确重复组（多出 3,225 行）：Chameleon real↔GenImage Real 1,000 对完全同图（跨数据集唯一例子；冻结19张 GenImage Real导致额外移除19张 Chameleon）、WildRF 445 对跨 split/平台（冻结后仍有418对）、DocTamper 50,000中有1,722行重复（904对/193三连/最大15连，去重48,243）、Chameleon内部16对、IMD2020 4组、AIForge 19组/6组、Synthbuster RAISE 6对、GenImage SD15 1对。原冻结测试集本身仍保持其冻结口径不回改，但开发池已剔除冻结组件的全部同源/精确重复行（原130,469行移除6,553行→123,916行；全局精确唯一120,743张/104,806来源组件）。
- **KI-15.1-04（感知近重复未全池穷举）**：结构/精确重复已全量核对，但 dHash≤4+aHash≤6+aspect≤0.05 的感知近重复全池扫描需解码130,469图，当前0.5 CPU/2GiB cgroup下耗时数小时（AIForge PNG 3.4张/s、FakeFlickr PNG 8.6张/s），本轮未强跑；已提供 `phase15_near_dup_audit.py`（快速试点113张0命中）。第4节可用量是未扣感知近重复的上界；§15.2候选池必须运行该筛选（重点 OpenForensics 连续帧、AIForge 模板、重编码近邻）并记录扣除依据。
- **KI-15.1-05（B2显存极紧与冷启动专家并发风险）**：冻结G formal 2000 实测峰值显存 49,092.1 MiB（47.94 GiB）/49,140 MiB设备，余量约48MiB；vLLM配置 gpu_memory_utilization0.78+mm缓存4GB+c4。开发池冷启动专家需要额外加载，若与vLLM并发可能OOM；正式G运行real_experts=false且PROBE/TruFor缓存命中（PIM遥测cached=false为已知KI-14199-7-01漏报，实测0.039s/次）。48GB 显存够 B2 单独运行但不宽裕；必须先用小批量验证冷启动专家串行/显存方案（不改冻结语义）；小型1.7B LoRA估8–16GiB、全参24–36GiB（推算待§15.5验证），4B全参不适合48GB；B2/专家/训练不得并发同卡。
- **KI-15.1-06（磁盘容量与5000档限制）**：数据盘250GiB已用81%，可用47.5GiB（51.0GB）；500–3000档全档案估5.2/10.4/20.8/31.2GB可容纳（3000后余~20GiB）；5000档估52.0GB（+小LLM checkpoint/工作副本5–30GB）超出当前空闲且不满足≥8GiB guard。若确定推进5000需扩容至总容量约320–350GiB（可用≥100GiB）或裁剪 records.json/证据图/仅留必要map；只做2000档可暂不扩容。成本表由冻结G实测外推：2000≈21.53h批wall/31.88h日历跨度/92.9图每小时；500→5000冷启动GPU·h约5.64/11.26/22.52/33.78/56.30；缓存命中仅省专家0.15~1.46h（formal缓存属冻结测试不可用于开发池，历史eval260上限仅≤0.074h）。
