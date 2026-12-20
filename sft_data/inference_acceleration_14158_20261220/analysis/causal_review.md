### 5.1 总体改判样本人工归因复核（结合实际对话、证据与调用序列）

> 说明：以下复核基于 A/B 同一共享专家缓存返回的实际证据、trace 中实际对话（conversation/model_calls）和最终结案文本。证据分数在 A/B 同工具间完全一致（证据一致性 60/60）；分歧来自批量数值路径导致的早期生成文本/动作差异及后续对同一证据的结案解释差异。四组口径：改对=错误→正确，改错=正确→错误，转为弃权=正确/错误→Uncertain，解除弃权=Uncertain→正确/错误。

| 样本 | 真值 | A→B | 细分类 | 首次raw分歧 (同prompt?) | 首次动作/决策分歧 | 证据差异 | 归因摘要 |
|---|---|---|---|---|---|---|---|
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real | Fake→Real | error_to_correct（改对） | call#1 turn2 char171（prompt_sha相同） | call#1 文字不同但都先给 Real 并触发复核，随后都调用 TruFor；首次裁决分歧在最终结案轮 | 共同 probe+TruFor，分数/support一致（无工具差异） | 同一 TruFor 高响应(0.634/热区可靠性0.858)被 A 解释为支持局部篡改→Fake，B 解释为自然背景无具体编辑证据→Real；B改对 |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#0 turn1 char66（同prompt） | call#1：A直接 Uncertain 结案（未调局部工具）；B直接 Real 触发复核后调用 TruFor | 共同 probe；B另有 TruFor（低分0.0183） | 同一 probe 低分(0.0063)下，A以“局部未测”弃权；B先结案Real并经复核调用TruFor低分后维持Real；B解除弃权 |
| `autosplice__51724__authentic` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#1 turn2 char56（prompt_sha相同） | call#1：A调用 TruFor；B直接输出 Real | 共同 probe+TruFor（一致）；仅A多调用PIM | A沿probe→TruFor(0.238未达阈值)→PIM→Uncertain；B在probe后先结案Real，复核触发TruFor（含1次27字符格式重试）后仍判Real；B解除弃权 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#0 turn1 char66（同prompt） | call#1：A输出截断（1024 token，invalid）后重试输出 Uncertain；B正常输出 Real | 共同 probe+TruFor（一致）；仅A多调用PIM | A首轮probe推理截断后重试弃权，触发结案前检查再调TruFor/PIM仍Uncertain；B首轮后Real，复核强制TruFor(0.486未达阈值)后维持Real；B解除弃权 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real | Real→Uncertain | correct_to_abstain（转为弃权） | call#0 turn1 char263（“痕迹/迹象”措辞，同prompt） | call#1：A输出 Real（复核后调用TruFor/PIM，仍Real）；B输出 Uncertain 并直接结案 | 共同 probe(0.0551)；仅A调用TruFor+PIM(均低分0.0862/热图无强响应) | B在相同probe低分后以“无局部测量，无法排除”弃权且未调用局部工具；A经复核补测局部证据无强响应仍判Real；B转为弃权 |
| `eb_gen_016_letter_style_real__original` | Fake | Fake→Uncertain | correct_to_abstain（转为弃权） | call#0 turn1 char58（视觉措辞，同prompt） | call#1：A先输出 Real（复核后补测TruFor+PIM→Fake）；B直接调用 TruFor 再 PIM→Uncertain | 共同 probe(0.335 Real)+TruFor(0.382未达阈值)+PIM，三证据分数/support一致 | 相同三项证据下，A把右下角“Imagen”水印区域/局部异常视为支持AI生成→Fake；B以局部响应未达强阈值且无具体反证、结合probe低分→Uncertain；B转为弃权 |

#### 逐样本细节

1. **`genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`（Real；A Fake→B Real；改对）**
   - 首轮 call#0 两端输出完全相同（均为 `<call_probe>`，prompt `cc58b2d1…`）；probe 返回同一个 `aigi_discriminator_score=0.057179`（方向 Real，E-5368ab4691）。call#1 prompt_sha `d634620f…` 相同，首次 raw 差异在 turn2 char171（A 侧重“无局部编辑证据”，B 侧重“无任何视觉异常、probe低分足够”），但两者都输出 `<verdict> Real`，因此都进入快判 Real 复核并调用 TruFor；A 在 call#2（turn3）多发生一次 27 字符的格式错误并重试（call#3），B 直接成功（call#2）。两端取得完全相同的 TruFor 证据 `manipulation_anomaly_score=0.634047`（E-539a0fbe4c；主要候选 c1 bbox `[964,0,1000,1000]`，平均响应0.773，同区可靠性0.858，高响应面积2.1%）。
   - 首次影响最终标签的分歧发生在 TruFor 证据后的结案轮：A（turn4）认为高响应+高可靠性且无可解释反证，支持局部篡改→`Fake`；B（turn4）结合原图判断该区域为企鹅脚部/自然地面背景，不构成具体编辑证据→`Real`。证据一致，无工具差异；属于对同一证据的结案阈值/内容解释分歧，B由错改对。

2. **`mnw__Real__DIV2K_valid_HR__0879__q95`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 两端 prompt `cc58b2d1…` 相同，首次 raw 差异在 turn1 char66（建筑 vs 教堂视觉措辞），但动作都是 `<call_probe>`。probe 证据一致（0.006336，方向 Real，E-cf1fc161c4）。
   - 首个动作/决策分歧在 call#1（turn2）：A 以“局部编辑未测、无法排除”输出 `Uncertain` 并直接结束（只调用 probe，2轮）；B 以“probe低分+无视觉异常”输出 `Real`，随后触发快判 Real 复核（turn3）并调用 TruFor，得到低分0.018266（热区可靠性仅0.410，E-e0422ff03b），最终维持 `Real`（4轮）。B的局部复核没有改变其结论，A的弃权因缺少局部复核而未能解除；B解除弃权并判对。

3. **`autosplice__51724__authentic`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 两端完全相同（512字符，`<call_probe>`），probe `0.418369`（方向 Real，E-0d3078e09e）相同。call#1 prompt_sha `b1a687bc…` 相同，首次 raw 差异 turn2 char56；动作首次分歧同在 call#1：A输出 `<call_trufor>`，B直接输出 `<verdict> Real`。之后 A 调用 TruFor（`0.238065`，低于阈值，E-ed6eec74f0）并继续调用 PIM（E-b97166161a），最终 `Uncertain`；B因 Real 复核被要求补测局部专家，先发生一次27字符格式错误重试，再成功调用同一 TruFor，最终依据“probe Real + 局部未达阈值/无具体反证”输出 `Real`。共同工具 probe/TruFor 证据完全一致，只有 A 多调用 PIM；B由弃权改为正确 Real（解除弃权类）。
   - 注：A/B 的 reasoning 都注意到镜片反射与真实环境的光学不匹配，但对“局部证据不足时能否给出总体 Real”采用不同结案；B的报告仍称局部异常响应“支持局部编辑”，但总体选了 Real，报告内部表述略不一致，需要作为行为差异记录。

4. **`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char66（无人机/峡谷视觉描述），但两端都调用 probe，probe `0.001505`（方向 Real，E-9b96ce9b45）一致。
   - 关键分歧在 call#1（turn2）：A的首次结案推理超过/截断于 max_new_tokens=1024（`truncated=True`、invalid，call#2重试才输出 `Uncertain`），B正常输出 `Real`。A弃权后触发结案前检查，经一次27字符格式错误重试后调用 TruFor（`0.486399`，低于阈值，E-2de0c29a49），再调用 PIM（E-7a7663bcdf），最终仍 `Uncertain`；B的 Real 复核触发一次 TruFor，最终 `Real`。共同工具 probe/TruFor 证据一致，仅A多调用PIM；A额外有1次截断与2次格式重试，B无重试/截断。B解除弃权。

5. **`columbia__canonxt_kodakdcs330_sub_11__authentic`（Real；A Real→B Uncertain；转为弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char263，仅为“局部编辑痕迹”vs“局部编辑迹象”的措辞差异，两端动作均为 `<call_probe>`。probe `0.055131`（方向 Real，E-3bf412f632）一致。
   - call#1（turn2）是首个决策分歧：A输出 `Real`，随后 Fast Real 复核强制调用 TruFor（`0.086211`，低分，热区可靠性0.534，E-3edf7bc8cf）和 PIM（E-48a18f286f），最终仍 `Real`（5轮）；B在相同 probe 证据后直接输出 `Uncertain`（理由“无局部编辑测量，无法排除局部篡改”），且未触发局部补测（仅2轮、只调用probe）。A正确、B弃权，属于正确→弃权（to_abstain）。

6. **`eb_gen_016_letter_style_real__original`（Fake；A Fake→B Uncertain；转为弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char58（红砖墙/字母视觉措辞），两端动作均为 `<call_probe>`。probe `0.335024`（方向 Real，E-f78671064e）一致（该图真实标签 Fake，但probe低分）。
   - call#1（turn2）决策分歧：A先输出 `Real`，复核触发后调用 TruFor 与 PIM；B直接调用 `<call_trufor>`，之后调用 PIM。两端最终获得完全相同的三项证据：TruFor `0.382195`（低于阈值；主候选 c1 bbox `[946,854,1000,991]`，平均响应0.896，同区可靠性0.655，高响应面积0.6%，E-fd5c372ea4）、PIM（主候选 c4 bbox `[710,558,845,1000]`，平均响应0.766，高响应面积4.8%，E-7730d40adf，与TruFor区域重叠）及同一 probe。
   - 结案轮分歧：A（turn5）把右下角“Imagen”水印/两局部工具重叠响应解释为支持AI生成→`Fake`（对）；B（turn4）认为局部响应未达到强编辑阈值且无具体反证，结合probe低分→`Uncertain`（弃权）。同证据下A对B弃权，属于正确→弃权（to_abstain）。

#### 改判分类汇总

- 改对（错误→正确）：1（`genimage__Real__eb70b946…`，Fake→Real）。
- 改错（正确→错误）：0。
- 转为弃权（正确→Uncertain）：2（`columbia__canonxt_kodakdcs330_sub_11__authentic` Real→Uncertain；`eb_gen_016_letter_style_real__original` Fake→Uncertain）；错误→Uncertain：0。
- 解除弃权（Uncertain→正确）：3（`mnw__Real__DIV2K_valid_HR__0879__q95`、`autosplice__51724__authentic`、`genimage__Real__3aac7d1b…`，均 Uncertain→Real）；Uncertain→错误：0。
- 合计6个总体改判；净正确数 51→53（+2），净弃权 3→2（-1），错误 6→5（-1），真图FP 4→3（-1），假图漏检2→2、假图弃权0→1。所有改判样本的 A/B 输入图像、系统快判 prompt（sha16 `7d4bfa117fab7a84`）和同工具专家证据一致，未发现会话/图像/证据缓存串用。
