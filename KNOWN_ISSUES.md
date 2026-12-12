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

## H. §14.114 深判控制器/提示词精简（2026-12-11）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| H1 | 深判控制器反馈过多 | **已精简，待完整回归确认** | 将 `closing_consistency`、`local_closing`、`whole_image_closing`、`closing_gap`、`coverage_review`、`candidate_exclusion` 的深判强制反馈合并为单个 `closure_review`；候选强度/自然结构关键词检查改为 `candidate_strength_audit`/`candidate_exclusion_audit`。同一 evidence state 只反馈一次。快判不变。 |
| H2 | 提示词重复和冲突 | **已压缩，待完整回归确认** | 深判三专家系统提示 41,654→14,410 字符（-65.4%），局部提示均值 1,367→425，状态提示 950→435；保留角色、七条原则、统一 schema、证据读法和工具协议；每轮工具返回不再重复整套原则。 |
| H3 | 强局部证据采纳仍不稳定 | **§14.115 部分验证（16 图）** | 16 张代表样本中总体 13→15、真图误报 1→0，但局部 Tampered 4→1、IoU 0.4015→0.1229、局部弃权 2→7。`columbia 19 edited` 的 PIM 0.964 被采纳；`44747` 的 TruFor 0.903/rel 0.814 在只调 PROBE 后直接结案；`67476` 同样未调局部工具。§14.115 复测后局部 1→3/8、IoU 0.1229→0.2085、总体仍 15/16、真图误报 0，但 `44747` 仍无局部测量，`67476`/`026 edited` 只测弱 TruFor（.406/.377）且不调 PIM；详见 I3/I4。 |
| H4 | 旧深判检查仍留在代码中 | **待清理** | 为保持快判/历史兼容，`closing_consistency`、`local_closing`、`whole_image_closing`、`closing_gap`、`coverage_review`、`candidate_exclusion` 的旧实现仍存在但深判不再触发；下一步应删除死路径或标为 legacy，避免误读控制器职责。 |
| H5 | 完整 60 图尚未运行 | **等待用户确认** | §14.114 只完成 16 张代表对照；按用户要求先确认，再扩到完整 60 图。快判、200 图、独立 synthesis、SFT 均未启动。 |


## I. §14.115 深判调查目标修正（2026-12-11）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| I1 | 深判提示词把“总体已判”当成“局部调查完成” | **16 图已修正，完整 60 待确认** | `mllm/message_builder.py:256` 的 `DEEP_COMPACT_GUIDANCE` 明示两个独立调查目标、总体已判不完成局部、总体与局部双向独立；`:337` 的 `DEEP_COMPACT_RULES` 删除“A single-tool conclusion is allowed when its evidence is sufficient”，改为单专家结论只回答其证据覆盖的目标；区分“未调查”与“调查后证据不足”。提示词 14,410→15,545 字符（B→C，+7.9%），仍比 §14.113.4 的 41,654 字符少 62.7%。 |
| I2 | 局部未测量只靠模型文字触发复核 | **已改为状态触发** | `state_machine/controller.py:383` 的 `_deep_closure_gap()` 在“无有效局部测量 + 仍有可调用局部专家 + 预算允许”时直接生成 `missing_evidence(local_investigation=true)`，不依赖模型是否提到“局部未测”；同一 evidence state 去重；反馈要求调用或说明具体理由，控制器不改标签。状态提示 `:4342` 增加总体/局部测量概览和“局部未测不要求总体改为 Uncertain”。 |
| I3 | 强病例的局部采纳仍未恢复 | **新发现（16 图）** | C 的局部 Tampered 3/8，仍低于 A 的 4/8，IoU 0.2085 低于 A 的 0.4015。`44747` 复核后以“整体证据已回答、局部未测”结案，无局部测量；`67476` 只调 TruFor（.406，c1 .750/rel .414）不调 PIM，局部 Uncertain；`026 edited` 同样只调 TruFor（.377）并写成局部 Not tampered，PIM 未调。C 的 11 张局部覆盖全部只调一位局部专家（10 TruFor + 1 PIM），没有一张三专家；A 的 `67476`/`026 edited` 恰是靠 PIM 才 Tampered。 |
| I4 | 局部调查与 §14.114 总体/效率的取舍 | **16 图部分共存** | 总体 15/16（与 B 同）、真图误报 0、Fake 检出 12/12；局部 Tampered 1→3/8、局部弃权 7→4、IoU .1229→.2085、局部覆盖 5→11，局部误报仍 0；调用 20→26（+30%）、轮次 52→61（+17%）、耗时 791.6→992.4 s（+25.4%）。`0858` 从 Real/Not 变 Uncertain/Uncertain，`51724 authentic` 从 Uncertain 变 Real/Uncertain；其余 14 张总体不变。closure 17 次中 9 次补测、8 次解释结案（B 13 次 3/10）。 |
| I5 | 完整 60 图尚未运行 | **等待用户确认** | 本轮只做 16 张代表对照；快判、Thinking、SFT、200 图、main 合并均未启动。若继续，应先针对“TruFor 弱/定位不足时是否补第二位局部专家”做证据感知的最小提示或 SFT，而不是恢复固定分数/关键词强制复核。 |

## J. §14.116 Thinking 推理诊断（2026-12-11）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| J1 | 8192 预算对 Thinking 不足 | **诊断已确认** | 8192 诊断组 14/16：65 次调用中 13 次在 8192 截止，10/14 样本受影响；截断调用正式回答为 0，靠格式纠正重试。该组仅作诊断，不是正式 D。 |
| J2 | 32768 仍可能出现超长/重复思考 | **诊断已确认** | 32768 组完成 2/16；`Columbia 19 edited` 超过 72 分钟无 trace，GPU 96–100%、显存约 24/32.8 GB、无 OOM，主动停止。说明单纯放大预算不能可靠收敛。 |
| J3 | 证据文件路径导致 Thinking 输入不可复现 | **§14.117 修复** | 0858/51724 前两轮 prompt 完全一致；第三轮唯一差异是 `visual_artifacts` 的 session 时间戳目录，替换后文本一致，artifact 图片 SHA256 也一致。§14.117 只投递 basename，内部保留完整路径。 |
| J4 | 正式 Thinking 对照组未完成 | **等待 §14.117** | §14.116 的 8192/32768 均不是完整正式对照；不要将诊断组混入四组主表。 |

## K. §14.117 Thinking 推理稳定性修复（2026-12-11）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| K1 | 模型输入跨会话不可复现 | **已修复** | `EvidenceTokenizer.model_visible` 只投递 `visual_artifacts` 的稳定 basename，移除绝对路径、session 目录和时间戳；内部 token/trace 保留完整路径。0858/51724 在 8192/32768/117 三次运行的 prompt 去旧 session 前缀后完全一致，artifact 图片 SHA256 一致。 |
| K2 | Thinking 16384 仍持续重复和超时 | **16 图已确认** | 正式 D 组 16 图：3 次 timeout（Columbia 19、024 original、SD15）、1 次 inference_failed（303）；60 次调用中 9 次在 16384 截止，9 个样本受影响，16 次调用重复疑似；Columbia 的单片段重复最多 67 次、重复字符约 30k。1200 s 超时机制能实际终止并继续下一张。 |
| K3 | Thinking greedy 总体/局部指标 | **不如 C** | D 总体 11/16（C 15/16），Fake 检出 7/12，局部 Tampered 2/8，局部误报 1/8，IoU 0.1932，总耗时 9793 s；真图 4/4、真图误报 0。D 的局部覆盖 14/16、PIM 10 次、双局部 4 次，但未转化为稳定采纳；不能用 D 替代 C。 |
| K4 | 截断重试的格式要求 | **已修复（51724 验证）** | 16384 截断后仅允许一次针对性重试，并要求 `<reasoning>`+`<verdict>`；4 图验证中 51724 曾因只输出 `<verdict>` 记 inference_failed，正式 D 中同一路径已成功结案。 |
| K5 | 官方采样参数是否缓解重复 | **§14.118 待验证** | 下一轮使用 greedy=False / temperature 0.6 / top_p 0.95 / top_k 20 / repetition_penalty 1.0 / presence_penalty 0.0 / seed 1234 / max_new_tokens 16384，需与 D 比较重复、截断、超时和准确率。 |

## L. §14.118 Thinking 官方采样解码（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| L1 | 采样解码参数可配置 | **已实现** | `scripts/run_deep_eval7.py --decoding sampling` 使用 greedy=False、temperature 0.6、top_p 0.95、top_k 20、repetition_penalty 1.0、presence_penalty 0.0、seed 1234、max_new_tokens 16384；每样本开始前固定 seed，参数写入 run_config/run_meta；`--decoding greedy` 保留 §14.117 行为。代码 `cea87a8b`。 |
| L2 | 采样是否缓解重复/截断/超时 | **部分有效** | D→E：重复疑似 16→7，截断调用 9→5，timeout 3→1，推理失败 1→0，token 235,380→164,021，总耗时 9,793→6,769 s，正常均值 459.5→371.3 s；但 E 新增 1 次格式失败，Columbia 仍 timeout，说明采样只降低长尾，不消除持续循环。 |
| L3 | 采样对总体/局部的影响 | **总体改善，局部仍差** | E 总体 14/16（D 11、C 15）、真图 4/4、真图误报 0、Fake 10/12；局部 Tampered 1/8、局部弃权 7、局部误报 1、IoU 0.1289，仍低于 C 的 3/8、0.2085、0。E 的 9 次 PIM、3 次双局部仍未转化为局部采纳。 |
| L4 | 推荐深判 Base | **C（§14.115 Instruct）** | Thinking greedy/sampling 均未超过 C 的总体 15/16、局部 3/8、IoU 0.2085、总耗时 992 s；D/E 的高真图正确率和 0 真图误报是收益，但不足以覆盖总体/局部/时间成本。 |
| L5 | 证据路径修复的归因边界 | **已注明** | D/E 使用 §14.117 的 basename 投递，C 仍为旧 session 路径；0858/51724 的 prompt 去旧前缀后跨 8192/32768/117/118 一致，artifact 图片 SHA256 一致。D/E 与 C 的差异不能全部归因于 Thinking。 |
| L6 | 完整 60/200 图与 SFT | **未启动** | 本轮只做 16 图；快判、SFT、200 图、main 合并均未做。 |

## M. §14.119 Instruct 局部证据采纳与复核提示改写（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| M1 | 提示词改写范围 | **已实现** | 只改 `mllm/message_builder.py` 的深判局部证据读法/采纳/复核条目，以及 `state_machine/controller.py` 的局部返回 hint 和 `_deep_local_evidence_note`；`closure_review`、候选、工具池、输出字段未改，未新增规则/阈值/强制调用/模型轮次。代码 `9d559f6c`；实验后 `4d6cafe4` 恢复 C 提示词，全量 `pytest` 1873 passed / 6 skipped。 |
| M2 | 证据投递可比性 | **已控制** | 运行设置 `FORENSIC_VISIBLE_ARTIFACT_PATHS=full`，复用 §14.115 C 的 session 相对证据图路径；分支默认仍为 §14.117 basename。实际值写入 run_config/run_meta。 |
| M3 | 总体/局部是否超过 C | **没有** | R 总体 14/16（C 15）、Fake 11/12（C 12）、局部 T 2/8（C 3）、IoU 0.1291（C 0.2085）、PIM 0（C 1）、耗时 1127.0 s（C 992.4）；局部总覆盖 13/16 反而高于 C 的 11，但编辑图覆盖同为 5/8，增量全在未编辑图（8/8 vs C 6/8），属于覆盖错位。v1 诊断为 15/16、局部 T2、IoU 0.2003、PIM0，正式 v2 比 v1 还差。 |
| M4 | 强局部证据是否被采纳 | **部分/测量触发失败** | 已测强证据可采纳：Columbia TruFor .988/.981 判局部 T（IoU≈.99），55762 .854/.546 判 T。但 `44747`、`024 edited`、`026 edited` 三张编辑图只调 PROBE、未做局部测量；v1 的 44747 强证据（.997/.903/.814、候选 IoU≈.81）在 v2 没有复现。026 edited 的 reasoning 甚至声称“预算只允许一次工具调用”，与实际工具池不符。 |
| M5 | PIM 复核是否发生/有效 | **未发生** | v2 PIM 调用 0。67476 以“可靠性中等、未达强响应”为由拒绝 PIM；110 的 c1 可靠性 .396（偏低）本应满足复核条件，模型仍直接保留 U，没有调用 PIM；026 edited/024 edited/44747 甚至未测局部。PIM 没有带来改判或定位收益；C 的 Columbia 单 PIM 在本轮被 TruFor 单专家替代，但总体映射成 U。 |
| M6 | 局部 T 与总体一致性 | **新回归** | `Columbia 19 edited` 在 TruFor 强证据下判 local T，随后又调 PROBE（0.012，Real），以“局部 T 与整图 Real 矛盾”判总体 Uncertain，违反 local T→overall Fake。closure_review 三次检测 `local_tampered_overall_not_fake`，只促成 PROBE 调用，未纠正标签；C/v1 均未出现该组合。这是最严重的单点错误，单靠提示词和现有软复核无法保证硬规则。 |
| M7 | 未编辑原图的水印/高响应 | **更保守且不一致** | `024 original` 测 TruFor .830/.406，但把 Imagen 水印仅作口头说明，保留 U（C 为 Not）；`026 original` 三候选未指向明确编辑，U（C 为 Not）；`0824` TruFor .0158 仍 U（C 为 Not），而 `303` TruFor .0227 却判 Not。未编辑图局部 Not 3/8（C 4），U 5/8（C 4）；无局部误报。 |
| M8 | 完整 60/200 图与 SFT | **未启动** | 本轮只做 16 图；快判、Thinking、SFT、200 图、main 合并均未做。 |

## N. §14.115 C 完整 60 图深判基线评测（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| N1 | 60 图配置与可复现性 | **已执行，非逐样本复现** | 使用 §14.113.4 的 `/tmp/samples_60_abs.json`，C 的 Instruct 权重/提示词（`b261f28f`）/控制器/缓存/预算；`FORENSIC_VISIBLE_ARTIFACT_PATHS=full` 与 §14.115 证据投递一致；FIRST LOOK 关闭，LAST CHECK/candidate_exclusion 开启。60/60 完成，0 timeout/0 failed/0 format。新 16 子集总体仍 15/16、局部 T3，但 4 张局部标签与旧 C16 不同（024e T→U、026e Not→T、026 original Not→U、SD15 Not→U），说明 full session 路径投递不能逐样本复现。 |
| N2 | 总体指标是否延续 | **没有超过 A** | C 总体 47/60（A 48）、弃权 10（7）、真图误报 1（3）、Fake 29（30）、局部 T 9/18（10）、局部 FP 0/42（4）、IoU 0.3912（0.4719）。C 的精度/成本更好：调用 106（132）、耗时 3788.3 s（8037.9）、无异常；但总体、Fake、局部 T、IoU、弃权都更差。 |
| N3 | 16 张代表图与其余 44 张 | **16 提升，44 退步** | 16 张：C 15/16（A 13）、局部 T3（4）、局部 FP0（3）、IoU .2202（.4015）、调用26（38）；44 张：C 32/44（A 35）、Fake17（19）、弃权9（5）、局部 T6（6）、IoU .528（.528）、调用80（94）。16 的 +2 没有延续到 44，44 净 -3，主要损失是 Columbia canong3 11/18/04、016 edited 和若干 Real 转 U。 |
| N4 | 局部漏检分类 | **测量触发为主** | 18 张编辑图：已采纳局部 T9（其中 3 张最终总体非 Fake）；未调用局部专家 3（44747、51724e、110）；专家未定位 1（63067，TruFor IoU .048，A 的 PIM 候选 .963）；已定位但弱 4（67476、canong3 15、045、024e）；已定位强证据未采纳 1（canong3 04，PIM/TruFor IoU .9785，最终 U/U）。强证据“未采纳”只有 1 例，主要瓶颈仍是调用/复核与总体映射。 |
| N5 | PIM 首调/复核 | **首调 2，复核 0** | C PIM 2 次，全部首调：Columbia 19 首调成功 Fake/T（IoU .983），canong3 04 首调+PROBE+TruFor 仍 U/U（强证据未采纳）。复核 0 次；A 有 13 次复核（67476e/081e U→T 正确，026 original U→T 误报）。C 的“单专家可结案”抑制了复核，失去 67476e 等收益，但避免了 026 original 的 PIM 误报。 |
| N6 | 局部 T、总体非 Fake | **3 例，0 例修正** | `Columbia canonxt 11 edited` U/T（turn2 触发补 PROBE，turn4 无新测量结案）、`canong3 18 edited` Real/T（turn3 触发后直接结案）、`016 edited` U/T（turn4 触发后直接结案）。另有 `canong3 04 edited` U/U（turn2 触发后把局部 T 退回 U，强证据丢失）。A 只有 1 例（Columbia 19）且未触发复核；C 的总体一致性更差。 |
| N7 | 超时/格式失败/模型主动弃权 | **0/0/10** | 0 timeout、0 inference failed、0 format failure；模型主动弃权 10（A 7），包括 Glide、e283、0858、0857、44747 authentic、Columbia 11 authentic、Columbia 11 edited、canong3 04 edited、016 original、016 edited。弃权增加主要来自 Real 图和 local T 与 PROBE Real 冲突。 |
| N8 | 是否锁定为深判开发基线 | **不适合直接锁定** | C 的 precision/efficiency 明显更好（真图 FP 3→1、局部 FP 4→0、调用 -20%、耗时 -53%、无异常），但总体 47<48、44 子集 32<35、局部 T 9<10、IoU .391<.472、弃权 10>7、最终冲突 3>1、局部覆盖 46<60、PIM 复核 0<13。建议先修硬规则 local T→Fake、恢复覆盖/PIM 复核，再重跑 60；当前 A 更接近总体/局部召回基线，但 A 也有 1 个未修正冲突和 4 个局部误报。 |
| N9 | 200 图、快判、Thinking、SFT、main | **未启动** | 本轮只做 60 图评测和归档。 |

## O. §14.121 深判字段语义与最终裁决校验（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| O1 | 三个字段语义集中说明 | **已实现** | 深判提示新增 `FIELD SEMANTICS`，明确总体 `verdict`、`local_manipulation`、PROBE 低分方向 `Real` 的关系；删除重复的 PROBE/局部 T 表述。PROBE 低分方向、五档、阈值、证据包文案未改，PIM/专家调用策略沿用 §14.115。代码 `5df7b2cc`，提示词哈希 `be36c334559c1d53`。 |
| O2 | 最终裁决校验 | **已实现** | 每次接受最终裁决前检查 `local Tampered → overall Fake`，独立于 LAST CHECK/反馈去重；覆盖正常、复核后、预算/冲突兜底。有轮次时只发一条合并反馈，要求重写且不触发额外专家调用；预算耗尽仍冲突则记录 `verdict_validation_failed`，保留原始标签。校验轮工具调用被拒绝。 |
| O3 | 定向单元回归 | **通过** | 全量 `pytest -q` **1880 passed, 6 skipped**。`tests/test_final_verdict_validation.py` 覆盖 LAST CHECK off 纠正、校验轮拒绝工具调用、相同冲突重复提交、预算边界失败、无证据降级拒绝、有证据降级接受；`test_last_check_dedup.py` 更新为重复冲突仍重新校验。 |
| O4 | 4 图验证 | **3/4 通过** | 18 edited、canong3 04、016 edited 均为 Fake/Tampered；04 采纳 TruFor .998/.989/.923 强同区证据，未调 PIM。canonxt 11 edited 未通过：LAST CHECK on 为 U/U，off 为 Real/Not tampered，TruFor .999988/响应 .993/可靠性 .988 被直接降级，从未提交局部 T。 |
| O5 | 降级绕过校验 | **未解决** | 当前最终校验只拦“局部 T + 总体非 Fake”；模型在进入校验前把强局部证据直接写成 U/Not，门看到的是无冲突标签，无法纠正。11 的原始输出保留在 `rep14_121_validation4_20261212/analysis/validation4.md` 和 no-last-check 目录。 |
| O6 | 60 图扩展 | **按用户要求暂停** | 4 图未全部通过，未启动 60 图；未扩到 200 图。 |
| O7 | 深判基线 | **未锁定** | 当前不能把 §14.115/§14.121 锁定为基线；需先增加强局部证据降级的审计/反证要求，再重跑 4 图和 60 图。 |
| O8 | 快判、Thinking、SFT、main | **未启动** | 本轮只做字段/校验和 4 图验证。 |

## P. §14.122 四图离线证据顺序回放（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| P1 | 诊断范围与输入复用 | **已完成** | 只做 4 图离线回放，不改正式 Agent 管线；复用 §14.120 已有 TruFor/PROBE token、原图和同区 anomaly/confidence 图，无新专家调用。两组同模型、greedy 1024、同证据，仅 PROBE 时机不同。 |
| P2 | A/B 两轮结构 | **已完成** | A 第一轮 TruFor+PROBE，B 第一轮仅 TruFor；两组第二轮都提交总体/局部裁决，B 第二轮首次给 PROBE。第一轮都回答热区内容、TruFor 同区测量、具体结构解释。 |
| P3 | 强证据采纳 | **部分/顺序不足以修复** | `canong3 04` 两组首轮都 Tampered；A 最终 Tampered/Uncertain 且无 bbox，B 最终 Tampered/Fake、IoU .9785。`canonxt 11` 两组都 Uncertain；TruFor 响应 .993、可靠性 .988 仍未采纳。 |
| P4 | 未编辑图误报 | **未新增** | `026 bird original` A/B 都 Uncertain/Uncertain；没有把右侧珊瑚/水面热区判为 Tampered。两组都没有明确用水印/边缘解释热区，但也没有新增局部 FP。 |
| P5 | 弱证据与 PIM 意向 | **弱证据保守，PIM 意向缺失** | `67476 edited` A/B 都 Uncertain，说明面部/上身响应 .750、可靠性 .414、无具体结构；两组都没有给出 PIM 复核 bbox/问题，原始 JSON 省略 `pim_review`，A 报告称不需要 PIM。 |
| P6 | 局部判断是否随 PROBE 改变 | **没有** | A/B 首轮到最终的局部标签均未改变；B 的收益是 04 的总体/定位映射，不是局部标签采纳。A 在 04 上出现 local T + overall U（回放诊断，不是 Agent 最终校验）。 |
| P7 | 下一步 | **成对 SFT** | 证据顺序本身不足以修复 11；应优先从独立训练源准备成对 SFT 轨迹，教强同区证据的隐性编辑采纳和弱 TruFor 的 PIM 复核区域/问题。B 可作为输入顺序模板，但不能替代训练。 |
| P8 | 60/200 图、快判、Thinking、SFT、main | **未启动** | 本轮只到 4 图回放；未改 Agent 管线，未锁基线。 |

## Q. §14.123 四图空间证据与 PIM 复核意向回放（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| Q1 | 范围与输入复用 | **已完成** | 只做 4 图离线回放，不改正式 Agent 管线；复用 §14.122 原图和 §14.120 TruFor/PROBE token/raw maps，无新专家调用；真值/掩码只离线核对，不进入 prompt。 |
| Q2 | A/B 与 PROBE 一次 | **已完成** | A 第一轮 TruFor+PROBE，B 第一轮仅 TruFor、第二轮首次给同一 PROBE；两组同模型/greedy/证据/图片/候选/输出结构；每组 PROBE 恰好一次，PIM 只记录不执行。 |
| Q3 | 强证据 11/04 | **标签一致，边界视觉仍错** | v4 11 A/B 都 T/Fake、IoU .9566；04 A/B 都 T/Fake、IoU .9785；PIM 均 false（high/high）。§14.122 的 11 U/U、04 A T/U 冲突消失。但 04 的明显圆形切边、11 的白色硬边/光晕仍被写成“no visible cutout/halo/seam”，边界文本不能作为监督正例。 |
| Q4 | 未编辑 026 | **v4 无局部 FP，v3 曾 2 FP** | v4 A Not/Fake、B U/Fake，均无局部 T；A 正确识别左下珊瑚背景，B 仍写“bird-like object”但保持 U。高 PROBE 只支撑总体 Fake，不改变局部。v3 曾把中央黄色鸟当成珊瑚 hotspot，A/B 都局部 T，造成 2 个 FP，是明确内容错位/视觉编造。 |
| Q5 | 弱证据 67476 | **U+PIM，比 v2 B T 更校准** | v4 A/B 都 U/Fake + PIM true，bbox `[51,313,566,573]`；真值局部 T，但可靠性 .414 中等，U+PIM 比 v2 B 的直接 T 更合理；无局部 FP。总体 Fake 由高 PROBE .9485 支撑。PIM bbox 若用于定位，IoU≈.1678，定位仍弱。 |
| Q6 | local T / 总体非 Fake | **v4 0/8** | §14.122 有 1 例（04 A T/U）；v4 11/04 T/Fake、026/67476 非 T+Fake，冲突 0；v4 局部 FP 0/8。 |
| Q7 | 视觉编造/内容错位 | **v3 明确；v4 仍有漏报** | v3 026 把左下珊瑚 hotspot 误读为中央黄色鸟并写光晕/光照不一致，B 由 U→T，属于为支持标签而编造视觉异常；v4 不再由编造内容推 T，但 04/11 漏报真实切边/光晕、026 B 仍有 bird-like 误读。未发现编造工具证据 ID 或具体编辑步骤；编辑假设仅到 splice/insertion/replacement。 |
| Q8 | PIM 协议与输出预算 | **v4 4/8；1536 完整** | v4 PIM true 4/8（026 A/B、67476 A/B），false 4/8（11/04）；true 项有 bbox/question/reason，false 项 bbox/question=null 且有 reason。v1 1024 时 67476 B 截断（4,677 chars；嵌套片段，无 local/verdict）；v2–v4 1536 完整，v4 JSON 约 1.4–1.9k chars。正式 1024 预算仍需验证。 |
| Q9 | 迁移/60/SFT/main | **不迁移，不扩跑** | 4 张全为 Fake，无 Real，不能检验总体 Real 误报；prompt 按 4 张失败模式迭代，存在过拟合；04/11 边界视觉、026 B 内容误读、PIM 执行/gating、controller 校验、1024 预算和独立 16/60 均未完成。本轮未改正式管线、未扩 60、未 SFT、未合并 main；下一步正式 4 图验证 + 独立成对 SFT。 |

## R. §14.124 空间分析与专家证据采纳迁入正式深判（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| R1 | 范围与配置 | **已完成** | 以 §14.121 正式管线为基础，16 图自主调用 + §14.121 4 图补充；C 用 Instruct `0c351dd0`、greedy 1536、25% 上下文、basename 证据路径、LAST CHECK on；未改快判/未扩 60/未 SFT/未合并 main。 |
| R2 | 提示词与裁剪 | **已实现** | `DEEP_COMPACT_LOCAL_EXPLANATION` 增加整物体假设、三层空间分析、候选 bbox 内容、专家采纳/反证、无可见编辑时如实报告、PIM 复核思考（不强制）；TruFor/PIM 裁剪围绕候选外扩 25%，布局区分 actual region 与 context crop；模型预调用 bbox 不再决定视觉裁剪。 |
| R3 | 16 图总体 | **14/16，低于 B** | 正确 B=§14.115（从原始 records 读取）：总体 15/弃权1/真图FP0/局部T3/局部FP0/局部U4/Not1/IoU .2085/总体+局部7/calls26。C：14/1/1/3/1/4/1/.2193/5/27；A：13/2/1/4/3/2/2/.4015/6/38。C 局部 T 与 B 持平、IoU 略高 .0108，但总体 -1、真图 FP1 vs0、同时判对 5 vs7、PIM0 vs1。此前误把 §14.114 当 B，已修正。 |
| R4 | 51724 authentic | **新增真图误报（阻塞）** | 真值 Real/Not，C 判 Fake/Tampered；probe→TruFor，墨镜反射区域响应 .715/可靠性 .475；模型把镜片中的游戏画面反射误读为“局部替换/添加”，未采纳具体反证（镜片反射/遮挡），PIM 未调用。 |
| R5 | 19/44747/67476/55762 | **部分/失败** | 19 单 TruFor T/Fake、IoU .9917，但不是单 PIM；44747 仅 probe、局部 U，未获取局部证据；67476 probe→TruFor 局部 U，未调 PIM；55762 T/Fake、IoU .0409（B §14.115 .0409），定位无改善。 |
| R6 | 024/026 配对 | **区分失败/不稳定** | B=§14.115：024 original Not、024 edited T（IoU .6443），C 为 U/U；026 original Not、026 edited Not，C 为 U/U。C 的 024 edited 仅 probe 且报告错误称“预算只允许一次工具调用”；配对未形成“内容编辑 vs 水印/背景”的稳定区分，且 024 edited 是明确回归。 |
| R7 | 真图 0858/0824/3aac | **未优于 B** | 0858 Real/Not 正确；0824 Real/U（局部不必要弃权）；3aac U/U（新增总体弃权）；真图 2/4、FP1、弃权1，B 为 3/4、FP0、弃权1。 |
| R8 | PIM/LAST CHECK/校验/生成 | **PIM 0，校验全 pass** | PIM 0 次（首调0/复核0/采纳0）；probe15、TruFor12；LAST CHECK 16（补测10/解释6）；无标签冲突/重写/最终校验失败/ungrounded 降级；21,149 tokens、59 轮、格式重试0、截断0、总耗时953.0 s、均值59.6 s、峰值25.74 GB；无 timeout/失败。 |
| R9 | 补充验证 | **4/4 T/Fake** | 11/18/04/016 均 Fake/Tampered，IoU .9566/.9825/.9808/.1415，均值 .7653；PIM0；5 次调用、9 轮、212 s、无失败/截断；11 修复 §14.121 U/U，04 正确描述圆形孔洞。 |
| R10 | 60/200、快判、SFT、main | **未启动/不建议扩** | 16 图总体低于 B、真图 FP1、PIM0、44747/024/67476/024-026 失败；本轮不扩 60/200、不 SFT、不合并 main，先修反射反证、局部测量触发、中可靠性 PIM 复核，再复验 16 图。 |

## S. §14.125 证据可靠性分档与 PIM 自主复核（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| S1 | 基线引用修复 | **已完成** | `analyze_rep14_124.py` 改为从 `rep14_115_v1_20261211/records.json` 按 sample_id 读取 §14.115 B；正确 B=总体15/16、局部T3、FP0、IoU .2085、26调用、同时判对7、PIM1。已重生成 §14.124 report/plan/KNOWN/log；旧中间列 §14.114 数值不再使用。 |
| S2 | 可靠性分档提示 | **已实现** | 局部返回后先在当前 reasoning/planning 完成内容、响应/覆盖、同区可靠性、支持/限制解读；强+高、可见+中低、低+高、低+低四态；编辑 vs 非编辑解释；不合成新分数；PIM 复核触发与两专家规则；删除重复 guidance 段；无硬阈值/新标签/新轮次/控制器拦截。Prompt 18,957 chars（D 17,510；+1,447，+8.3%）。 |
| S3 | 16 图总体 | **14/16，局部退化** | C=14/16、弃权1、真图FP1、Fake检出11、局部T1、局部FP1、局部U6、局部Not1、IoU .1291、同时判对3、调用29、PIM2、截断1/格式1、1216.3 s。B=15/16、局部T3、FP0、IoU .2085、26调用、同时7、PIM1；D=14/16、局部T3、FP1、IoU .2193、27调用、同时5、PIM0。C 相对 D Fake 12→11、局部T3→1、IoU .2193→.1291、同时5→3。 |
| S4 | 51724 authentic | **真图 FP 未消除** | 仍 Fake/T；TruFor [141,327,547,620] .715/.475；模型写出编辑/镜面反射两种解释，却以“反射与真实背景透视/光照/景深不一致”选编辑，未调 PIM；last_check0。 |
| S5 | 024 edited / PIM | **负向** | probe→TruFor→PIM；TruFor .798/.435，PIM 无同区响应；模型输出总体 U，PROBE .8938 高分段应支持 Fake，字段语义失败；PIM 无正向改判。 |
| S6 | 67476 | **未调 PIM + 截断** | probe→TruFor，局部 U；未调 PIM；truncated=1、format_retry=1，tokens3572、159.1s。 |
| S7 | 44747/55762/110/024原始/19 | **多数失败，19 支持** | 44747 仅 probe、U；55762 TruFor .854/.546 后以自然纹理判 U（B/D T）、IoU .0409 无改善；110 U（D T）；024 original 仅 probe、U（B Not）；19 TruFor→PIM 同区 IoU .973、T/Fake、IoU .9917，PIM 采纳但未改标签。 |
| S8 | 补充验证 | **4/4 T/Fake，PIM-only 成功** | 11 TruFor T .9566；18 PIM-only T .8374；04 PIM-only T .9785；016 probe→TruFor T .1415；IoU 均值 .7285；PIM2首调/2采纳；5调用、12轮、5058 tokens、262.2s；无截断/格式失败；LAST CHECK3解释0补测；校验全pass。 |
| S9 | LAST CHECK/校验/运行 | **全部 pass，PIM无正向** | LAST CHECK16（补测10/解释6）；无标签冲突/重写/最终校验失败/ungrounded 降级；PIM2（19、024 edited，均TruFor后），采纳1，无正向改判；probe15/TruFor12/PIM2；首调probe15/TruFor1/PIM0；局部覆盖12/16（编辑7/8、未编辑5/8）；截断1、格式重试1；无timeout/推理失败。 |
| S10 | 60/SFT/main | **不扩，不迁移** | C 总体与D同14，但 Fake 11<12、局部T1<3、IoU .1291<.2193、同时3<5，且51724 FP、024字段语义、67476截断未解；本轮不扩60/200、不SFT、不合并main。 |

## T. §14.126 证据采纳 / 主动复核 / 正确结案 SFT 数据准备（2026-12-12）

| # | 项 | 状态 | 说明 / 验收条件 |
|---|----|------|----------------|
| T1 | 训练数据基线与隔离 | **已准备 60 条，未训练** | 基于 §14.115 prompt `b261f28f526fad42`（15,545 chars），PROBE/TruFor/PIM，FIRST LOOK off、LAST CHECK on、candidate exclusion on、context margin 0；保留 §14.121 最终一致性校验/§14.117 basename/§14.123-124 candidate-anchored crop，未迁入 §14.124/125 实验提示。60 个独立 dev 源：AutoSplice 43（28 forged/15 authentic）、GenImage 17（10 Fake/7 Real）、MNW 0（无独立训练划分）；与保留评测 source_id/路径交集 0。 |
| T2 | 真实证据与教师轨迹 | **60/60 完成，0 failure** | 全部专家调用、证据 token、工具图和控制器反馈为真实 runtime；教师文本人工/脚本构建，`raw_model_output=null`。旧候选复用 6（重新测量并重写监督文本），直接沿用旧轨迹 0，新增源 54。primary A/B/C 各 20；首调 PROBE 22 / TruFor 25 / PIM 13；单/双/三次 11/41/8；双局部 25（T→P 20、P→T 5）；调用 117。标签总体 Fake 37/Real 19/U 4，局部 Tampered 28/Not 19/U 13；28 个 T 区域 mask IoU 均值 .8406、最小 .5647（仅离线）。 |
| T3 | Dry-run 监督 | **60/60 通过** | 输入 token max 19,465、P50 9,318；图片 3–7；监督 token 56,859；超 20,000 0 条；必需调用/最终 verdict/local 字段均 60/60 被监督。监督占比：PROBE 7.3%、TruFor 10.6%、PIM 11.0%、最终 71.1%。最终结案文本占主导；若首轮 LoRA 动作学习不足，建议按 assistant 轮归一化/动作轮 1.5–2×，不要复制样本或截断报告；本轮不训练。 |
| T4 | 审核工作台 | **已生成** | `sft_data/sft_evidence60_20261212/review/index.html`：60 条、相对路径、无外部资源；按能力/数据集/首调/复核/最终/局部/状态筛选；通过/需修改/排除/已修改/待审核、备注、导入导出；真值/mask 与模型可见区分开；压缩资源 13 MB、447 文件；原始 66 MB artifacts、180 MB TruFor cache 本地保留不提交。 |
| T5 | 真实图误响应与冲突样本 | **有意保留，需人工审核** | 51588 热狗、56338 刀刃、46645 画框等真实图高响应按具体自然结构排除；44154/41158/62579 高 PROBE 与局部中等证据冲突，总体保留 Uncertain；GenImage Fake 44–52 局部保留 Uncertain，不写成 Not tampered。审核需确认这些教师解释是否过宽或过保守。 |
| T6 | MNW 与旧候选 | **限制已记录** | MNW 只有 dev/extension/final，无独立训练划分，本轮 0；6 条旧候选来自旧 train-side 审核，但本轮全部重新测量/重写，未直接沿用旧模型输出；报告明确标注。 |
| T7 | 训练/正式评测/main | **未启动** | 本轮只准备候选、dry-run 和审核工作台；不训练、不改正式推理、不扩 60/200、不合 main。等待审核通过后再谈 LoRA 配置与 16+4 对照。 |

