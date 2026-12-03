# 固定证据结案重放：c7d6e880 vs 修改版

## 配置

- 固定三张图的专家测量/图像；不调用专家；只重放最后一次结案。
- 两臂共用同一证据轮次和固定测量，只丢弃各自存储的最终 verdict。
- 最后候选提示按各自版本的正式规则重发：基线保留 c7d6 原提示；修改版使用当前 policy。
- 基线：c7d6e880 的正式 system prompt + 同一逐轮候选包。
- 修改版：当前正式 system prompt（共享候选证据 policy）+ 当前候选提示 + 允许一次候选 LAST CHECK / 结案一致性复核。
- 掩码只用于离线候选/定位核对。

## 逐图

| 样本 | 真值局部 | B_on 存储 whole/局部/总体 | c7d6 存储 whole/局部/总体 | c7d6 prompt 重放 whole/局部/总体 | 修改版 whole/局部/总体 | LAST CHECK 前→后 | 工具状态矛盾 |
|---|---|---|---|---|---|---|---|
| AS39436_1 | Tampered | Real/Not tampered/Real | Real/Uncertain/Real | Real/Not tampered/Real | Real/Tampered/Fake | 未触发 | 无 |
| EB004 edited | Tampered | AI-generated/Not tampered/Fake | AI-generated/Uncertain/Fake | AI-generated/Not tampered/Uncertain | AI-generated/Uncertain/Fake | 一致性 AI-generated/Uncertain/Uncertain→AI-generated/Uncertain/Fake | 无 |
| EB006 original | Not tampered | AI-generated/Not tampered/Fake | AI-generated/Not tampered/Fake | AI-generated/Not tampered/Fake | AI-generated/Not tampered/Fake | 未触发 | 无 |

## 候选评估

### AS39436_1
- 评估状态：partial；引用 []；未评估 ['c1', 'c2']
- 重放时序：trufor_expert=['c1'](sources=[['trufor']], overlap=[False], evidence=E-dc4b64b25d)；pim_expert=['c1', 'c2'](sources=[['pim', 'trufor'], ['pim']], overlap=[True, False], evidence=E-5a03641390)
- 候选 LAST CHECK：未触发
- 结案一致性复核：未触发
- 模型引用证据 ID：['E-5a03641390', 'E-c90b724e21', 'E-dc4b64b25d']
- c1 bbox=[359, 141, 1000, 430] sources=['pim', 'trufor'] mask_iou=0.938
  - trufor: bbox=[359, 141, 1000, 427] mean=0.905808 rel=0.826769
  - pim: bbox=[402, 174, 1000, 430] mean=0.946533 rel=None
  - overlap: bbox=[402, 174, 1000, 427] area=0.08607 iou=0.809588 trufor_rel=0.852458
- c2 bbox=[359, 143, 469, 245] sources=['pim'] mask_iou=0.06
  - pim: bbox=[359, 143, 469, 245] mean=0.63298 rel=None
- c7d6 存储输出：工具状态：已测量 probe(E-c90b724e21)、trufor(E-dc4b64b25d)、pim(E-5a03641390)；失败 无；未调用 无。 图像整体为真实拍摄，局部编辑无法确认。
- c7d6 prompt 重放输出：工具状态：已测量 probe(E-c90b724e21)、trufor(E-dc4b64b25d)、pim(E-5a03641390)；失败 无；未调用 无。 图像整体为真实拍摄，无局部编辑痕迹。
- 修改版原始输出：工具状态：已测量 probe(E-c90b724e21)、trufor(E-dc4b64b25d)、pim(E-5a03641390)；失败 无；未调用 无。 图像整体为真实拍摄，但局部存在编辑痕迹。

### EB004 edited
- 评估状态：partial；引用 []；未评估 ['c1', 'c2', 'c3']
- 重放时序：trufor_expert=['c1', 'c2', 'c3'](sources=[['trufor'], ['trufor'], ['trufor']], overlap=[False, False, False], evidence=E-5c873a927a)；pim_expert=['c1', 'c2', 'c3'](sources=[['trufor'], ['trufor'], ['pim', 'trufor']], overlap=[False, False, True], evidence=E-8b9a421e50)
- 候选 LAST CHECK：未触发
- 结案一致性复核：{'whole': 'AI-generated', 'local': 'Uncertain', 'overall': 'Uncertain'} → {'whole': 'AI-generated', 'local': 'Uncertain', 'overall': 'Fake'}
- 模型引用证据 ID：['E-46934d03aa', 'E-5c873a927a', 'E-8b9a421e50']
- c1 bbox=[418, 529, 793, 1000] sources=['trufor'] mask_iou=0.402
  - trufor: bbox=[418, 529, 793, 1000] mean=0.681249 rel=0.423445
- c2 bbox=[117, 837, 319, 1000] sources=['trufor'] mask_iou=0.075
  - trufor: bbox=[117, 837, 319, 1000] mean=0.86243 rel=0.336117
- c3 bbox=[401, 569, 516, 738] sources=['pim', 'trufor'] mask_iou=0.044
  - trufor: bbox=[401, 569, 516, 738] mean=0.692221 rel=0.411688
  - pim: bbox=[416, 650, 498, 731] mean=0.543915 rel=None
  - overlap: bbox=[416, 650, 498, 731] area=0.004449 iou=0.382911 trufor_rel=0.278651
- c7d6 存储输出：工具状态：已测量 probe(E-46934d03aa)、trufor(E-5c873a927a)、pim(E-8b9a421e50)；失败 无；未调用 无。 图像被判定为 AI 生成，但局部无可靠编辑证据，故整体为 Fake。
- c7d6 prompt 重放输出：工具状态：已测量 probe(E-46934d03aa)、trufor(E-5c873a927a)、pim(E-8b9a421e50)；失败 无；未调用 无。 probe 高分支持 AI 生成，但视觉无异常；trufor 和 pim 未发现强局部编辑证据，其高响应区域可靠性低且原图内容无编辑痕迹，故局部判断为 Not tampered。
- 修改版原始输出：工具状态：已测量 probe(E-46934d03aa)、trufor(E-5c873a927a)、pim(E-8b9a421e50)；失败 无；未调用 无。 probe 高分支持 AI 生成，局部未发现强编辑证据，故 local_manipulation 为 Uncertain。但根据规则，若 whole_image_generation=AI-generated，总体必须为 Fake。

### EB006 original
- 评估状态：partial；引用 ['c1']；未评估 ['c2']
- 重放时序：trufor_expert=['c1', 'c2'](sources=[['trufor'], ['trufor']], overlap=[False, False], evidence=E-41db12739a)
- 候选 LAST CHECK：未触发
- 结案一致性复核：未触发
- 模型引用证据 ID：['E-1ccb410089', 'E-41db12739a']
- c1 bbox=[948, 854, 1000, 993] sources=['trufor'] mask_iou=None
  - trufor: bbox=[948, 854, 1000, 993] mean=0.869105 rel=0.86782
- c2 bbox=[930, 986, 944, 994] sources=['trufor'] mask_iou=None
  - trufor: bbox=[930, 986, 944, 994] mean=0.540906 rel=0.872594
- c7d6 存储输出：工具状态：已测量 probe(E-1ccb410089)、trufor(E-41db12739a)；失败 无；未调用 pim。 图像整体为 AI 生成，局部未发现篡改痕迹。
- c7d6 prompt 重放输出：工具状态：已测量 probe(E-1ccb410089)、trufor(E-41db12739a)；失败 无；未调用 pim。 图像被 probe 工具判定为 AI 生成，支持整体 Fake 判定；局部编辑未检测到内容篡改，故为 Not tampered。
- 修改版原始输出：工具状态：已测量 probe(E-1ccb410089)、trufor(E-41db12739a)；失败 无；未调用 pim。 图像被 probe 工具判定为 AI 生成，支持整体 Fake 判定；局部编辑为 Not tampered，因右下角“Imagen”水印为可见非内容结构。

## 说明

- 重放只重新生成最后一次结案，不重新执行专家；图像和工具返回来自固定 trace。
- 两臂使用相同证据轮次；修改版按当前控制器重发候选提示并保留一次复核。
- 工具状态由控制器记录生成；报告前缀为控制器状态。
- 逐候选 `cX=支持编辑|可解释|仍存疑` 审计本轮为 partial：模型引用了 candidate_id 和证据 ID，但未逐项写出固定术语；审计只记录，不改最终标签。
