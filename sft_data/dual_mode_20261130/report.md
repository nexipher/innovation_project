# 双模式原型与 43686 回归（2026-11-30）

## 43686 回归（LoRA adapter，deep）

| 版本 | 轮次 | 实际调用 | 重复跳过 | 格式尝试/非法 | 结案 | 判定 |
|---|---:|---:|---:|---:|---|---|
| 修复前 | 7 | 2 | 1 | 10 / 2 | budget_exhausted | Uncertain |
| 修复后 | 3 | 2 | 0 | 3 / 0 | model_concluded | Fake |

- 修复后 whole/local：AI-generated / Uncertain；synthesis：PROBE 显示整图生成概率高（0.7215），支持 AI 生成；TruFor 显示局部异常但可靠性低，无法确认编辑，故局部判断为 Uncertain。两者独立，整体结论为 Fake。未使用其他专家，因 TruFor 已覆盖局部问题，且 PROBE 已覆盖整图问题。
- trace：`sft_data/dual_mode_20261130/regression_20261130_221807/traces/forensic_sft_session_20261130_221811_43686_1.json`

## 10 条小批（final suite）

| 类别 | sample | 模式 | 调用顺序 | 判定 | 轮次/调用 | 输出 |
|---|---|---|---|---|---:|---|
| single_probe | `genimage__ADM__422_adm_85__q95` | fast | probe | Fake | 2/1 | PROBE高分支持整图AI生成，但局部编辑未测量 |
| single_probe | `genimage__BigGAN__258_biggan_00143__q95` | fast | probe | Fake | 2/1 | PROBE 高分支持整图AI生成，局部未测但整体必为Fake |
| single_trufor | `autosplice__43680__1__q95` | fast | trufor | Fake | 2/1 | 局部篡改证据强烈（TruFor 分数 0.9975），但整图生成状态未测量 |
| single_trufor | `autosplice__42724__0__q95` | fast | trufor | Fake | 2/1 | 局部篡改证据强烈（TruFor 分数 0.97），但整图生成未测，无法排除 AI 生成 |
| ambiguous_second_call | `autosplice__45359__2__q95` | fast | probe→trufor | Fake | 3/2 | AI生成整体图像且局部存在篡改，但TruFor检测为候选区域，PROBE未校准 |
| ambiguous_second_call | `autosplice__50536__0__q95` | fast | probe→trufor | Uncertain | 4/2 | PROBE 得分略高支持AI生成，TruFor 高响应区域可靠性低且未明确篡改内容，证据不足支持整体Fake |
| same_image_fast | `genimage__ADM__422_adm_85__q95` | fast | probe | Fake | 2/1 | PROBE高分支持整图AI生成，但局部编辑未测量 |
| same_image_fast | `genimage__BigGAN__258_biggan_00143__q95` | fast | probe | Fake | 2/1 | PROBE 高分支持整图AI生成，局部未测但整体必为Fake |
| same_image_deep | `genimage__ADM__422_adm_85__q95` | deep | probe→trufor | Fake | 4/2 | 整图生成证据充分，局部无篡改，整体判定为 Fake。 / synthesis: PROBE 显示图像为 AI 生成（分数 0.9998），TruFor 显示无局部篡改（分数 0.2071，低于阈值）。两者独立证据一致，支持整体 Fake 判定。未调用其他专家因两者均已测量且结论一致。 |
| same_image_deep | `genimage__BigGAN__258_biggan_00143__q95` | deep | probe→trufor | Fake | 4/2 | 主要支持：PROBE高分确认AI生成；主要限制：TruFor低分确认无局部编辑，但整图生成已足够支持Fake。 / synthesis: PROBE高分（0.9913）确认整图AI生成，TruFor低分（0.1177）且无高响应区域，确认无局部编辑。整图生成已足够支持Fake，局部Not tampered与之兼容。未调用其他专家因两者已覆盖全部问题，且测量结果无冲突。 |

## 读法

- fast 只输出总体 verdict + 一句 report；不输出 whole/local/synthesis。
- fast 保留工具执行、去重、预算和结案前补测；deep 额外要求 whole/local、coverage/certainty 和 synthesis。
- 快判首轮曾出现 PROBE 低分直接判 Real、以及有局部疑点仍只调 PROBE；收紧 fast 提示后才得到单 TruFor 和补测路径，需在小批之外继续验证。
- deep 的 coverage 会在“只调 PROBE 就判 Fake”时强制补 TruFor；ADM/BigGAN 因此都是 4 轮、2 次调用。
