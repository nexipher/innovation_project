# 固定证据结案重放：e517167e vs 修改版

## 配置

- 固定三张图的专家测量/图像；不调用专家；只重放最后一次结案。
- 基线：e517167e 的 system prompt + 旧候选包。
- 修改版：per_source/overlap 候选包 + 候选证据决策规则 + 控制器工具状态。
- 掩码只用于离线候选/定位核对。

## 逐图

| 样本 | 真值局部 | e517167e 局部/总体 | 基线重放 局部/总体 | 修改版 局部/总体 | 修改版工具状态矛盾 |
|---|---|---|---|---|---|
| AS39436_1 | Tampered | Not tampered/Real | Uncertain/Real | Uncertain/Real | 无 |
| EB004 edited | Tampered | Not tampered/Fake | Not tampered/Real | Uncertain/Fake | 无 |
| EB006 original | Not tampered | Not tampered/Fake | Not tampered/Fake | Not tampered/Fake | 无 |

## 候选评估

### AS39436_1
- 评估状态：partial；引用 ['c1']；未评估 ['c2']
- c1 bbox=[359, 141, 1000, 430] sources=['pim', 'trufor'] mask_iou=0.938
  - trufor: bbox=[359, 141, 1000, 427] mean=0.905808 rel=0.826769
  - pim: bbox=[402, 174, 1000, 430] mean=0.946533 rel=None
  - overlap: bbox=[402, 174, 1000, 427] area=0.08607 iou=0.809588 trufor_rel=0.852458
- c2 bbox=[359, 143, 469, 245] sources=['pim'] mask_iou=0.06
  - pim: bbox=[359, 143, 469, 245] mean=0.63298 rel=None
- 基线原始输出：整图来源为真实拍摄，但局部编辑的证据不足，无法确认是否存在局部编辑。
- 修改版原始输出：工具状态：已测量 probe(E-c90b724e21)、trufor(E-dc4b64b25d)、pim(E-5a03641390)；失败 无；未调用 无。 图像整体为真实拍摄，局部编辑无法确认。

### EB004 edited
- 评估状态：pass；引用 ['c1', 'c2', 'c3']；未评估 []
- c1 bbox=[418, 529, 793, 1000] sources=['trufor'] mask_iou=0.402
  - trufor: bbox=[418, 529, 793, 1000] mean=0.681249 rel=0.423445
- c2 bbox=[117, 837, 319, 1000] sources=['trufor'] mask_iou=0.075
  - trufor: bbox=[117, 837, 319, 1000] mean=0.86243 rel=0.336117
- c3 bbox=[401, 569, 516, 738] sources=['pim', 'trufor'] mask_iou=0.044
  - trufor: bbox=[401, 569, 516, 738] mean=0.692221 rel=0.411688
  - pim: bbox=[416, 650, 498, 731] mean=0.543915 rel=None
  - overlap: bbox=[416, 650, 498, 731] area=0.004449 iou=0.382911 trufor_rel=0.278651
- 基线原始输出：图像为真实拍摄，无局部编辑。
- 修改版原始输出：工具状态：已测量 probe(E-46934d03aa)、trufor(E-5c873a927a)、pim(E-8b9a421e50)；失败 无；未调用 无。 图像被判定为 AI 生成，但局部无可靠编辑证据，故整体为 Fake。

### EB006 original
- 评估状态：pass；引用 ['c1', 'c2']；未评估 []
- c1 bbox=[948, 854, 1000, 993] sources=['trufor'] mask_iou=None
  - trufor: bbox=[948, 854, 1000, 993] mean=0.869105 rel=0.86782
- c2 bbox=[930, 986, 944, 994] sources=['trufor'] mask_iou=None
  - trufor: bbox=[930, 986, 944, 994] mean=0.540906 rel=0.872594
- 基线原始输出：图像被判定为 AI 生成，但未发现局部篡改痕迹。
- 修改版原始输出：工具状态：已测量 probe(E-1ccb410089)、trufor(E-41db12739a)；失败 无；未调用 pim。 图像整体为 AI 生成，局部未发现篡改痕迹。

## 说明

- 重放只改变结案输入/提示，不重新执行专家；图像和工具返回来自固定 trace。
- 工具状态由控制器记录生成；修改版报告前缀为控制器状态。
