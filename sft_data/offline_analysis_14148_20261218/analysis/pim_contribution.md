# §14.148 PIM 实际贡献汇总（调用后观测）

区分：实际观测（traces/records 的 PIM 返回、模型引用、最终裁决、真值）与离线推断（未做反事实重跑；A/B/C 为不同提示/流程版本的既有结果，不能把跨版本改判直接归因于 PIM）。

## 贡献分类（1–5）

- **1**：调用合理且有效增益：PIM 提供有效证据并被正确采纳，对局部判断/排除误响应有实际正贡献
- **2**：调用合理但无有效新增证据：PIM 未提供新的有效候选/同区支持或定位增益；结果未因 PIM 改善
- **3**：必要性较低且无明显增益：调用不必要/低必要，未改变裁决或定位，无实际增益
- **4**：新增证据导致模型误判/弃权：新 PIM 测量被用于放弃有效 TruFor 疑点或导致弃权/错误（注明跨版本因果边界）
- **5**：PIM 提供有效证据但模型未正确采纳：有效同区支持/定位或有效阴性证据未被正确使用，导致漏判/误判

## 汇总

- 分类计数：1=3，2=4，3=6，4=1，5=2（共 16 次 PIM 调用）
- 实际正向增益（1 类）仅 3/16（51724 authentic、0824、55762）；合理但无有效新增 4/16（024 original、024 edited、026 original、110 gecko）；必要性低/无明显增益 6/16（0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited）；新增证据导致误判 1/16（026 edited，C 轨迹）；有效证据未被正确采纳 2/16（67476、3aac）。
- 必要性 A 的 5 张（51724 authentic、67476、55762、024 edited、3aac）中：有效增益 2（51724 authentic、55762）、合理但无有效新增 1（024 edited）、有效未采纳 2（67476、3aac）——说明“需要复核”并不保证模型会正确使用 PIM。

## 逐图贡献表

| 样本 | 真值局部 | 贡献类 | A/B/C 裁决 | PIM 关键返回 | 依据（观测/推断） |
|---|---|---|---|---|---|
| 0858 | Not tampered | **3** | A Real/Not tampered \| B Real/Not tampered \| C Real/Not tampered | PIM req: —/peak —；same_region=False；indep=1 | PIM 无请求 bbox；prior 对 c1–c3 响应 mean 0.016–0.289（无同区高响应），独立候选 c4 mean 0.645，实际高响应 bbox [468,143,739,577] peak 0.800（全图高响应占比 1.10%）。模型正确未把 c4 当强支持，最终 Real/Not tampered（正确，A/B/C 同）。无定位/裁决增益，必要性低。 |
| 51724 authentic | Not tampered | **1** | A Uncertain/Uncertain \| B Fake/Tampered \| C Uncertain/Uncertain | PIM req: 0.122242/peak 0.32549；same_region=False；indep=0 | PIM 请求 c1 区域内 mean 0.1222、peak 0.3255、高响应占比 0（全图无高响应/无独立候选）。模型采纳该阴性证据并保留 Uncertain/Uncertain，避免把镜片反射/中等响应直接判为 Tampered（真值 Real/Not；A 同 Uncertain/Uncertain，B 错判 Fake/Tampered）。调用合理且阴性证据被正确使用，属有效负向增益。 |
| columbia sub19 edited | Tampered | **3** | A Fake/Tampered \| B Fake/Tampered \| C Uncertain/Tampered | PIM req: —/peak —；same_region=True；indep=0 | PIM（无请求 bbox）对 prior c1 响应 mean 0.7535/peak 0.9961，与 TruFor 合并 c1 mean 0.988/PIM own 0.9638、mask IoU 0.9734，实际高响应 bbox [454,711,766,1000] 与 TruFor c1 几乎相同；最终 bbox/IoU 保持 .9894/.7693，未新增定位或改变最终 Uncertain/Tampered。C 仍因 PROBE 低与局部 Tampered 冲突且 verdict 校验失败；A/B 单 TruFor 均 Fake/Tampered 正确。PIM 未解决冲突，C 与 A/B 的差异不能归因 PIM（提示/规则变化）。 |
| 44747 edited | Tampered | **3** | A Fake/Tampered \| B Fake/Tampered \| C Fake/Tampered | PIM req: 0.513774/peak 0.996078；same_region=True；indep=0 | PIM 请求 c1：区域内 mean 0.5138/peak 0.9961/high frac 0.527，合并 c1 mean 0.9182/可靠性 0.8149（同区 mask IoU≈0.8975），实际高响应 bbox 与 TruFor 重合。最终 bbox 仍 TruFor c1（IoU .8034/.6073，与 A 相同），A/B/C 均 Fake/Tampered。PIM 只是重复确认，无定位/裁决增益；必要性低。 |
| 67476 edited | Tampered | **5** | A Fake/Tampered \| B Fake/Tampered \| C Fake/Uncertain | PIM req: 0.760207/peak 0.996078；same_region=False；indep=3 | PIM 请求 c1 内 mean 0.7602/peak 0.9961/high frac 0.843；独立 c2 [43,127,930,889]（PIM+TruFor 合并）mean 0.8503/可靠性 0.7905，bbox IoU 与真 mask .8456、pixel IoU .5917；实际高响应 bbox [43,121,953,889] pixel IoU .6088。相比 TruFor c1（bbox IoU .1675/pixel .2473）显著提升定位。B 采纳 c2 得 Fake/Tampered（IoU .8456/.5917）；C 却因可靠性/PIM 无可靠图将局部判 Uncertain、无 bbox，丢掉有效定位。PIM 提供有效证据但 C 未正确采纳（5）。 |
| 55762 edited | Tampered | **1** | A Fake/Not tampered \| B Fake/Not tampered \| C Fake/Tampered | PIM req: 0.267501/peak 0.721569；same_region=True；indep=2 | PIM 请求 c1：区域内 mean 0.2675/peak 0.7216/high frac 0.222，与 TruFor 合并 c1 mean 0.8539/可靠性 0.5459（same-region mask IoU 0.3755）；实际高响应 bbox 与 c1 重叠。模型采纳同区弱支持并结合原图过渡不自然，最终局部由首次正式 Uncertain/Fake 改为 Fake/Tampered（真值 Tampered；A/B 均 Not tampered，B 同样调用 PIM 未采纳），定位 bbox c1（IoU .0407/.0423，真 mask 几乎全图故 IoU 低但局部检出正确）。C 轨迹内观测到正向检出提升；增益与 LAST CHECK/提示共同作用，不能单因归 PIM。 |
| 024 original | Not tampered | **2** | A Fake/Uncertain \| B Fake/Not tampered \| C Fake/Not tampered | PIM req: —/peak —；same_region=True；indep=0 | PIM 无请求 bbox；prior c1 mean 0.0170（无同区支持），c2 水印同区合并 c2 mean 0.7620/可靠性 0.9217（mask IoU .528? 以同区 true 为准），实际高响应仍在 Imagen 水印区域 [569,276,983,990] peak 0.9059。模型正确排除可见水印，最终 Fake/Not tampered（正确；A Uncertain、B/C Not）；PIM 未提供新的有效候选/定位，只是确认已有水印响应，归 2。 |
| 024 edited | Tampered | **2** | A Fake/Tampered \| B Fake/Uncertain \| C Fake/Tampered | PIM req: 0.028138/peak 0.870588；same_region=False；indep=0 | PIM 请求 c1（[17,0,973,670]）：区域内 mean 0.0281/peak 0.8706/high frac 0.0226，same_region_support=false、无独立候选；实际高响应 bbox [490,245,983,990] 主要落右下/水印区，未与 c1 形成同区合并。模型 t4 一度误称 PIM 高响应与 c1 部分重叠并用作 Tampered 支持，LAST CHECK local_closing 后 t7 最终 suspicious_regions reason/evidence 删除 PIM 支持（仅保留 TruFor 证据 E-1193…；reasoning 文本仍提及 PIM 邻区峰值作为背景），最终 bbox c1（IoU .6443/.5904，同 A），Fake/Tampered 正确。PIM 无有效新增同区证据且曾短暂误读（已纠正），归 2。 |
| 026 original | Not tampered | **2** | A Fake/Not tampered \| B Fake/Not tampered \| C Fake/Uncertain | PIM req: —/peak —；same_region=True；indep=1 | PIM 无请求 bbox；prior c1 PIM mean 0.0056/高响应 0（阴性），c2 水印同区合并 mean 0.8888/可靠性 0.6569（mask IoU .851），独立 c4 mean 0.677；实际高响应主要落水印/c4 区域。C 模型以水印位置/形状不完全吻合+其他区域无解释判 Fake/Uncertain（A/B Not tampered；真值 Not tampered）；PIM 未形成新的强候选/定位，local 首次正式即 Uncertain 并保持，归 2。 |
| 026 edited | Tampered | **4** | A Fake/Uncertain \| B Fake/Tampered \| C Fake/Not tampered | PIM req: 0.023047/peak 0.588235；same_region=False；indep=0 | PIM 请求 c1：区域内 mean 0.0230/peak 0.5882/high frac 0.00023（明确阴性），same_region_support=false；合并 c2 水印 0.8145/可靠性 0.635，actual high 主要水印区 [667,379,992,991] peak 0.9725。C 最终结合 PIM 阴性/水印将 c1 视为不足并判 Fake/Not tampered（错，真值 Tampered；A Uncertain、B Tampered 正确）。C 轨迹中新增 PIM 阴性测量被用于放弃 TruFor c1 局部疑点，导致误判，归 4（新增证据导致误判）；但同 PIM 在 B 为 Tampered，跨版本/提示差异说明非 PIM 必然因果。 |
| 0824 | Not tampered | **1** | A Real/Not tampered \| B Fake/Tampered \| C Real/Not tampered | PIM req: —/peak —；same_region=False；indep=1 | PIM 无请求 bbox；prior c1/c2/c3 的 PIM 响应 mean 0.0191/0.1975/0（高响应像素 0，明确未复现），独立 c4 mean 0.5962；实际高响应 bbox [398,143,993,664] peak 0.7333。模型明确“PIM 未在 c1 区域复现异常”并维持 Real/Not tampered（正确；A 同、B Fake/Tampered 错）。PIM 阴性复核有效排除了 TruFor 高响应低可靠候选，属合理调用+有效负证据被正确采纳（1）；A 无 PIM 也正确，跨臂非唯一因果。 |
| 3aac Real | Not tampered | **5** | A Uncertain/Uncertain \| B Real/Not tampered \| C Fake/Tampered | PIM req: 0.000817/peak 0.101961；same_region=False；indep=0 | PIM 请求 c1：区域内 mean 0.0008/peak 0.102/高响应 0（强阴性）；actual high 仅在别处 [465,434,598,568] peak 0.6431（中等偏弱），无独立候选。模型承认 PIM 未复现但称不能否定 TruFor 独立证据，维持 Tampered；且 LAST CHECK local_closing/coverage rewrite-only 将总体 Real 强制改为 Fake（最终 Fake/Tampered 错；真值 Real/Not；A Uncertain、B Real/Not 正确）。PIM 有效的阴性复核证据未被正确采纳（5），错误还叠加了标签一致性重写。 |
| SD15 836 | Not tampered | **3** | A Fake/Tampered \| B Fake/Uncertain \| C Fake/Uncertain | PIM req: 0.032897/peak 0.152941；same_region=False；indep=1 | PIM 请求 c1：区域内 mean 0.0329/peak 0.153/高响应 0（阴性），独立 c4 mean 0.5654，实际高响应 [227,854,271,943] peak 0.7608。模型未将 PIM 阴性转为 Not tampered，最终 Fake/Uncertain（真值 Fake/Not；A Fake/Tampered 错、B/C Uncertain）。必要性低且未带来正增益，归 3（PIM 阴性客观不支持 Tampered，但调用按策略1本不必要）。 |
| 110 gecko | Tampered | **2** | A Fake/Not tampered \| B Uncertain/Uncertain \| C Fake/Uncertain | PIM req: 0.109818/peak 0.588235；same_region=False；indep=0 | PIM 请求 c1：区域内 mean 0.1098/peak 0.5882/high frac 0.0143（弱/阴性），same_region_support=false，无独立候选；actual high 主峰 .9098 在外区 bbox [0,118,771,805]（全图高响应占比 2.63%，非 c1 同区支持）。模型 t4 先误称“PIM 在该区域高响应 0.9098”，t6 正式裁决纠正为未提供同区支持，最终 Fake/Uncertain（A Fake/Not、B Uncertain、C Uncertain；真值 Tampered）。候选层面无有效同区新增证据/未形成 PIM 候选，归 2；PIM 全图高响应 bbox 与真 mask 框 IoU .487/pixel .514 属宽框几何重合，不能当作已采纳定位。 |
| Midjourney 303 | Not tampered | **3** | A Fake/Not tampered \| B Fake/Uncertain \| C Fake/Not tampered | PIM req: —/peak —；same_region=False；indep=2 | PIM 无请求 bbox；prior c1 mean 0.6739/peak 0.9686/high frac 0.717（same_region_support=false、无合并）、c2 0.2076、c3 0.6628；独立 c4 mean 0.749 [75,275,601,575]、c5 0.5488；actual high 峰值 0.9686。模型拒绝 c4 未达 .90 强档，维持 Fake/Not tampered（正确；A 同、B Uncertain）。调用被 LAST CHECK 推动、必要性低、未改变裁决/定位，归 3。注：模型称“PIM 未在原请求区域复现异常”不准确——无请求 bbox 且 prior c1 内有高响应峰值 .969/占比 .717，只是均值 .674 未成强候选/未合并。 |
| 51724 edited | Tampered | **3** | A Fake/Not tampered \| B Fake/Uncertain \| C Fake/Not tampered | PIM req: —/peak —；same_region=False；indep=3 | PIM 无请求 bbox；prior c1/c2/c3 PIM 响应 mean 0/0/0；独立 c4 [699,631,859,989] 0.6868、c5 [430,380,531,509] 0.6375、c6 [555,351,609,462] 0.594（均 <.90 非强）；actual high bbox [430,296,859,989] peak 0.898。模型正确未采纳（未达强档/无同区）→Fake/Not tampered（错，真值 Tampered；A Fake/Not、B Fake/Uncertain 也错；真 mask .952 几乎全图，bbox 几何重合 .313 无实质定位意义）。必要性低/机械调用、无明显增益，归 3。 |

## 因果边界备注

- **0858**：真实观测：PIM 未改变最终判断；跨臂无新增正确率证据。模型正确忽略独立弱候选 c4。
- **51724 authentic**：实际观测：C 轨迹明确引用 PIM 阴性；但 A 不调 PIM 也得到 Uncertain/Uncertain，跨臂无唯一因果/准确率提升证明。
- **columbia sub19 edited**：实际观测：PIM 同区高响应与 TruFor 重合、最终裁决未变；离线推断仅说明冗余，不能把 C 的总体弃权/校验失败归因于 PIM。
- **44747 edited**：实际观测：PIM 同区强响应但未改变 bbox/裁决；无负作用。
- **67476 edited**：实际观测：PIM 合并候选坐标/响应及 B/C 轨迹均可见；C 未采纳属模型判断/提示差异，B 同证据采纳，说明非 PIM 证据本身无效。
- **55762 edited**：实际观测：A/B 无/同 PIM 均未判 Tampered，C 判 Tampered；跨臂差异说明 PIM+提示/LAST CHECK 交互，非 PIM 单独必然导致。
- **024 original**：实际观测：PIM 高响应与水印重合、最终未采纳为 Tampered；无新增有效证据。
- **024 edited**：实际观测：PIM 同区阴性/非合并；模型误读被 LAST CHECK 纠正。B 因提示/PIM 改 Uncertain；不能把 C 正确归因 PIM。
- **026 original**：实际观测：PIM 阴性 c1、水印同区、独立 c4 .677；C 弃权与解释/提示差异有关，非 PIM 单独导致。
- **026 edited**：实际观测：C 从无可比 pre-PIM 正式裁决（PIM 主动调用），最终错误；离线对照 A/B 说明 PIM 与提示交互，不能宣称 PIM 单独致错。
- **0824**：实际观测：prior c1/c2/c3 零响应与模型采纳；A 同正确说明 PIM 非必需因果。
- **3aac Real**：实际观测：PIM 阴性到模型仍 Tampered；A/B 无/不同提示结果不同，不能将错误全归 PIM；LAST CHECK 标签一致性重写明确造成最终总体 Fake。
- **SD15 836**：实际观测：PIM 阴性被记录但模型仍 Uncertain；B 同 Uncertain，C 无恶化。
- **110 gecko**：实际观测：PIM 请求区弱/阴性、模型先误读后纠正；B/C 同为 Uncertain，A 不同提示错 Not tampered。
- **Midjourney 303**：实际观测：PIM prior c1 有高响应但未合并；最终裁决保持 Not tampered（A 同、B 变 Uncertain），无新增正确性增益。
- **51724 edited**：实际观测：PIM 新增 c4–c6 中低候选但未达强档；模型未采纳；最终错误源于全图替换不可见与策略/提示，非 PIM 造成。
