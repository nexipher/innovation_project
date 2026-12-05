# §14.73 快判提示对齐与复核能力校验：三个代表案例

## 配置

- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM；
  `request_mode=fast`，`fast_real_guard=False`，FIRST LOOK=false，
  LAST CHECK=false；同 cache，从原图自主调用。
- 代码：`87b38b3` 之上的 §14.73 改动（提示对齐 + 复核轮局部能力校验）。
- 每个会话最多触发一次固定 Real 复核；本批三例均未触发复核。

## 结果

| 样本 | 真实调用顺序 | 最终标签 | 正确 | 模型轮 | 耗时 | 协议违规/格式失败 |
|---|---|---|---|---|---|---|
| COL `canonxt_sub_09`（编辑） | pim → trufor | Fake | 是 | 3 | 34.91 s | 0 / 0 |
| COL `canonxt_sub_12`（编辑） | pim | Fake | 是 | 2 | 29.37 s | 0 / 0 |
| GenImage Midjourney 165（生成） | probe | Fake | 是 | 2 | 36.77 s | 0 / 0 |

## 逐条轨迹

### COL `canonxt_sub_09`

- 首轮：模型看到孔洞边缘锯齿状、不自然，选择 PIM 定位局部编辑。
- PIM 返回高响应区域但无可靠性图；模型认为证据不足以直接定论，主动调用
  TruFor 复核可靠性。
- TruFor 返回 0.9982，模型据此判定局部编辑证据强，整图未测不影响总体
  Fake，最终输出 Fake。
- 未出现 Real，因此没有触发固定 Real 复核；实际自主补测顺序为
  PIM → TruFor。

### COL `canonxt_sub_12`

- 首轮：模型看到左右景深/光照不一致和拼接痕迹，选择 PIM。
- PIM 返回高响应热图；模型认为局部编辑嫌疑足以支持总体 Fake，整图来源
  未测不影响结论，PIM 单次调用后直接判 Fake。
- 与 §14.72 的 PIM 单次 Fake 路径一致。

### GenImage Midjourney 165

- 首轮：模型选择 PROBE 判断整图来源。
- PROBE 返回 0.9999；模型认为整图 AI 生成证据强，局部未测不影响总体
  结论，PROBE 单次调用后直接判 Fake。
- 与 §14.72 的 PROBE 单次 Fake 路径一致。

## 说明

- 本批三例都没有提交 Real，因此 §14.72 的固定 Real 复核未被触发；
  复核轮局部能力校验由定向回归覆盖（见 `tests/test_fast_real_guard.py`）。
- 格式失败轮与协议违规均从 trace metadata counters 读取。
