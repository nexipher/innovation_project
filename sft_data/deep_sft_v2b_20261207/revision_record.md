# Deep SFT v2b 修订记录

以 `49adc25` 的 v2 材料为基础，读取 `preliminary_review_v2.json` 按
sample_id 修订；原 `sft_data/deep_sft_v2_20261207/` 保留不变。

## 逐条修订

| sample_id | 复审 | 修订 |
|---|---|---|
| `autosplice__55310__1__q95` | pass | 保留 v2 目标；仅随本轮 prompt/tool 重跑。 |
| `autosplice__48152__0__q95` | needs_change | 删除 reasoning 中残留的“整图按 Real”；保留 Fake/Tampered 和 `[470,500,650,770]`；未调 PIM 的理由限定在本图局部证据已足够。 |
| `autosplice__56646__0__q95` | needs_change | 目标框改为 PIM c1 `[0,0,1000,716]`（原 `[0,0,745,1000]` 横跨全图）；写清 TruFor c1 `[0,237,855,662]` 只作低可靠参考，PIM 平均响应约 0.945、面积约 46.2% 是主要证据；不预设具体编辑过程。 |
| `autosplice__71090__1__q95` | needs_change | 首轮框改为原图可见的篷布上部 `[0,0,600,1000]`，不再与真值掩码一致；删除空统计句；最终定位引用已返回的 TruFor c1 `[0,0,758,982]`；说明 PIM 未调用只是本案已有覆盖主疑点的局部测量。 |
| `autosplice__55749__0__q95` | needs_change | 删除同区空统计模板；使用实际返回的全图统计（面积约 24.8%、可靠性均值约 0.911）；保留单 TruFor 结案。 |
| `autosplice__45722__1__q95` | needs_change | 删除同区空统计模板；使用实际返回的全图统计（面积约 8.4%、可靠性均值约 0.912）；保留单 TruFor 结案。 |
| `autosplice__60430__1__q95` | needs_change | 删除空统计模板；PIM 返回后的裁决保留为 verdict 目标。另新增独立 `autosplice__60430__1__q95__call_pim` 目标：输入截在 TruFor 返回后，只以手腕热点同区可靠性偏低（0.479）为理由调用 PIM，不含任何 PIM 输出。 |
| `autosplice__40745__1__q95` | needs_change | 区分首轮 TruFor 裁剪框 `[40,40,300,235]` 与全图候选 c1 `[444,355,591,629]`：裁剪框未圈到圆牌，c1 只作圆牌附近参考；PIM c2 `[139,180,794,922]` 为主要定位；最终框 `[91,141,821,961]`。 |
| `autosplice__54029__1__q95` | pass | 保留 v2 目标，仅随本轮 prompt/tool 重跑。 |
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | needs_change | 分开描述 TruFor 上方/左侧候选 c1/c2/c3 与 PIM 中部候选 c4/c5/c6；明确两组不是同区复核；总体 Fake、局部 Not tampered。 |
| `mnw__Fake__Google_Imagen4__8e423fb__q95` | needs_change | 单独说明 PIM c4 平均响应约 0.910、覆盖完整“Caution: Wet Paint”警示牌；牌面文字/黑边/矩形边框解释响应，没有内容变化边界，局部 Not tampered。 |
| `mnw__Fake__Midjourney_v7__b8114c6__q95` | needs_change | 写清 TruFor 上方左侧候选与 PIM c4/c5 中部/下方候选纵向不相交；PIM 高响应缺少内容变化边界，局部 Uncertain，总体 Fake。 |
| `wm_mnw_imagen_brick__original` | needs_change | 保留受控水印 Fake/Not tampered 和同源标记；TruFor c1 命中右下角水印；PIM 主要自有候选 c2 落在警示牌，单独说明牌面文字/边框可解释响应、不足以支持内容编辑。 |
| `wm_mnw_imagen_couple__original` | needs_change | 保留受控水印 Fake/Not tampered；明确 TruFor/PIM 都在水印 c1 响应，交集 IoU 约 0.638；PIM 另有 c2 `[94,257,289,477]` 单独说明；水印不是内容篡改。 |
| `autosplice__45883__1__q95` | needs_change | 保留 Fake/Uncertain；写清 TruFor 投递裁剪 `[10,50,360,220]` 没有覆盖主要面颈候选 c1/c2；PIM 只有 c2 与 TruFor c2 部分重叠，不能写成整个面颈同区核对。 |

## 新增总体 Real / Uncertain

| sample_id | 目标 | 目的 |
|---|---|---|
| `autosplice__60480__authentic__q95` | Real/Not tampered | 极低/低 PROBE + TruFor 低于阈值，右缘响应由自然毛发/草地边界解释。 |
| `autosplice__44608__authentic__q95` | Real/Not tampered | 低 PROBE + TruFor 低于阈值，机身/旋翼边缘由自然结构与天空边界解释。 |
| `autosplice__65547__authentic__q95` | Uncertain/Uncertain | TruFor 0.8972 高响应但肩部/衣领同区可靠性有差异，缺内容替换边界。 |
| `autosplice__52769__authentic__q95` | Uncertain/Uncertain | TruFor 0.5809 仅略高于阈值，面热区同区可靠性低，不能写成 Tampered/Not。 |

高 PROBE 真图没有新增：当前独立训练源中没有在作答前能取得可核对全局降权依据的样本；`41158` 继续 pending。

## 标签分布（20 个监督目标切片）

- 目标类型：verdict 19，call_pim 1。
- 总体：Fake 15，Real 2，Uncertain 2。
- 局部：Tampered 9，Not tampered 6，Uncertain 4。
- 变更类型：new 9，rewrite 10，reuse 1。
