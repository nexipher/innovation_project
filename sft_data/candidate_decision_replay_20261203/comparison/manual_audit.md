# 固定证据结案重放：人工核对

固定输入来自 e517167e 的 B_on trace；只重放最后一次结案，未调用任何专家。基线为 e517167e
system prompt + 旧候选包；修改版为 per-source/overlap 候选包 + 候选证据决策规则 +
控制器工具状态。

## 结论

- AS39436_1：修改版把局部从 e517167e 的 `Not tampered` 改为 `Uncertain`，没有再把
  高响应直接解释成无编辑；但仍未改判 `Tampered`。c1 与编辑 mask IoU 0.938
  （TruFor own mean 0.906 / rel 0.827；PIM own mean 0.947 / reliability 不可用；
  overlap IoU 0.810，交集 TruFor rel 0.852）。模型最终写“无具体结构可解释该热点”，
  保留 Uncertain；这是保守失败，不是新的猜测排除。c2（PIM-only，mask IoU 0.060）
  没有逐候选写出“支持编辑/可解释/仍存疑”，候选评估为 partial。
- EB004 edited：达到目标。修改版为 `whole=AI-generated, local=Uncertain,
  overall=Fake`；c1/c2/c3 全部标记“仍存疑”（c1 mask IoU 0.402，c2 0.075，
  c3 0.044；可靠性均 <0.5）。控制器工具状态明确为 probe/trufor/pim 已测量，
  报告没有“PIM 未调用”矛盾。
- EB006 original：达到目标。修改版为 `whole=AI-generated, local=Not tampered,
  overall=Fake`；c1/c2 均标记为“可解释”，并指出右下角 Imagen 水印的 bbox
  `[948,854,1000,993]` / `[930,986,944,994]` 与位置形状；c1 可靠性 0.868，
  c2 0.873。工具状态为 probe/trufor 已测量、PIM 未调用，正确。
- 三张修改版报告均以控制器工具状态开头；无工具状态矛盾。EB006 的 PIM
  未调用状态正确，但模型的解释段没有单独说明为何跳过 PIM，仍是一个残余
  （第 6 项的“跳过原因”未完全满足）。
- e517167e 固定证据基线重放本身存在漂移：AS `Uncertain`（原存储 `Not`）、
  EB004 `Not/Real`（原存储 `Not/Fake`）、EB006 `Not/Fake`。因此对照表同时保留
  “e517167e 存储输出”和“基线重放”；不能用单次基线重放替代原记录。

## 候选证据（修改版）

### AS39436_1

| 候选 | 来源 | own bbox | own mean | own rel | overlap bbox | overlap IoU | overlap TruFor rel |
|---|---|---|---|---|---|---|---|
| c1 | TruFor | [359,141,1000,427] | 0.906 | 0.827 | [402,174,1000,427] | 0.810 | 0.852 |
| c1 | PIM | [402,174,1000,430] | 0.947 | 未提供 | 同上 | 同上 | — |
| c2 | PIM | [359,143,469,245] | 0.633 | 未提供 | — | — | — |

### EB004 edited

| 候选 | 来源 | own bbox | own mean | own rel | overlap bbox | overlap IoU | overlap TruFor rel |
|---|---|---|---|---|---|---|---|
| c1 | TruFor | [418,529,793,1000] | 0.681 | 0.423 | — | — | — |
| c2 | TruFor | [117,837,319,1000] | 0.862 | 0.336 | — | — | — |
| c3 | TruFor | [401,569,516,738] | 0.692 | 0.412 | [416,650,498,731] | 0.383 | 0.279 |
| c3 | PIM | [416,650,498,731] | 0.544 | 未提供 | 同上 | 同上 | — |

### EB006 original

| 候选 | 来源 | own bbox | own mean | own rel |
|---|---|---|---|---|
| c1 | TruFor | [948,854,1000,993] | 0.869 | 0.868 |
| c2 | TruFor | [930,986,944,994] | 0.541 | 0.873 |

两张编辑图的 mask 只用于离线 IoU：AS c1 0.938；EB004 c1 0.402、c2 0.075、
c3 0.044。EB006 未编辑，无 mask。

## 工具状态核对

| 样本 | 控制器状态 | 报告矛盾 | 候选引用 |
|---|---|---|---|
| AS39436_1 | probe/trufor/pim 已测量；失败无；未调用无 | 无 | c1 引用；c2 未逐项给术语 |
| EB004 edited | probe/trufor/pim 已测量；失败无；未调用无 | 无 | c1/c2/c3 均引用 |
| EB006 original | probe/trufor 已测量；PIM 未调用 | 无 | c1/c2 均引用 |

## 归类

- 第 1 项：本轮修改版没有“提示/证据送达后仍凭猜测判 Not”的新案例；AS 保留
  Uncertain，EB004 保留局部 Uncertain，EB006 的水印解释有可见结构。AS 仍是
  编辑漏检（未 Tampered）和 c2 未逐项评估，保留为待验证。
- 第 6 项：候选证据包已按专家拆分，TruFor/PIM 的 own heatmap 与实际交集都可引用；
  控制器记录 measured/failed/not-called，报告状态不再由模型自述。EB004 的 PIM
  矛盾已在固定证据重放中消失。
