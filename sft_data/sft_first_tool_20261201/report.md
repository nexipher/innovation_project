# 首轮调用 SFT 小试候选

本轮只准备候选清单、代表轨迹和 dry-run，不训练。协议为当前默认快判：`request_mode=fast`、FIRST LOOK 关闭、`probe+trufor`、greedy/non-thinking、控制器与阈值不变。助手文本是候选写手拟写，不是 Qwen 输出；PROBE/TruFor 和证据图由真实适配器返回。

## 候选清单

| sample | 类别 | 来源 | GT | 首轮可见线索 | 选择理由 | 离线 mask 核对 | 首调 | 调用 | 结果 | PROBE | TruFor |
|---|---|---|---|---|---|---|---:|---|---:|---:|---:|
| `autosplice__55310__1__q95` | local_visible | AutoSplice_Forged | Fake | 信箱口夹着的报纸矩形轮廓清楚，边界与木板/瓷砖不连续 | 首选局部：报纸是具体可见的矩形内容块，边界与信箱口/墙面不连续；先用 TruFor 检验该局部。 | 中心=True, IoU=0.76 | **trufor** | trufor | Fake | None | 0.999163 |
| `autosplice__69868__0__q95` | local_visible | AutoSplice_Forged | Fake | 老虎身体横跨画面中部，轮廓与背景过渡偏硬，皮毛中部过于平整 | 首选局部：老虎身体的大块轮廓和背景植被过渡偏硬；先测局部异常与可靠性。 | 中心=True, IoU=0.71 | **trufor** | trufor | Fake | None | 0.995207 |
| `autosplice__64223__2__q95` | local_visible | AutoSplice_Forged | Fake | 泥土地面上的红色容器和蓝色物件像独立内容块，边缘与枯枝/泥土过渡较硬 | 首选局部：容器与蓝色物件形成独立内容块，周围地面纹理不连续；先测局部。 | 中心=True, IoU=0.51 | **trufor** | trufor | Fake | None | 0.993421 |
| `genimage__ADM__921_adm_7__q95` | whole_source | ADM | Fake | 泛黄旧书页的文字笔画和行距不完全自然，但没有可单独指出的局部边界 | 疑点在整页生成质感；没有具体局部框，先测整图来源，证据足够时不补测。 | — | **probe** | probe | Fake | 0.989797 | None |
| `genimage__Midjourney__229_midjourney_197__q95` | whole_source | Midjourney | Fake | 纯黑背景前的白色长毛犬，毛发边缘异常整齐，但没有明确的局部拼接边界 | 先回答整图来源；整图高分后按证据补测局部，检查狗身响应是否可靠。 | — | **probe** | probe→trufor | Fake | 0.988592 | 0.514932 |
| `genimage__Wukong__217_wukong_image88__q95` | whole_source | Wukong | Fake | 草地上的比格犬，头部边缘较整齐，但没有足以单独判定的局部证据 | 单看原图没有具体局部异常；先测整图来源，若已足够则不为了局部字段补测。 | — | **probe** | probe | Fake | 0.99998 | None |
| `autosplice__51186__authentic__q95` | benign_edge | AutoSplice_Authentic | Real | 海边乌鸦照片右侧有文字和日期水印，右缘存在亮边；乌鸦本体与水面自然连续 | 水印/右缘亮边容易误认；保留一次局部检查，再用整图来源判断是否为真实照片。 | — | **trufor** | trufor→probe | Real | 0.000812 | 0.972332 |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | benign_edge | Real | Real | 瀑布水花和岩石边缘较亮，但没有明显拼接边；水流、苔藓和阴影连续 | 自然水流高光容易被误认；先做局部检查，响应只在边缘时用整图来源收束为 Real。 | — | **trufor** | trufor→probe | Real | 0.001705 | 0.458893 |
| `autosplice__65547__authentic__q95` | benign_edge | AutoSplice_Authentic | Real | 人物右下肩部和衣领有明显褶皱，与红墙交界复杂；没有清楚的内容替换边界 | 衣物褶皱/肩部边缘是合理检查动作；局部高响应缺少内容证据时保留 Uncertain，不硬判篡改。 | — | **trufor** | trufor→probe | Uncertain | 0.037187 | 0.897235 |

共 9 条：local_visible 3、whole_source 3、benign_edge 3。所有源来自既有 train-split SFT 候选池；已逐项检查与 200 dev、30 验证、盲评 10 对、43680/42724 不重叠；EditBench 是独立评测集，未使用。

## 代表轨迹

### local_visible — `autosplice__55310__1__q95`

首轮：
```text
<planning>
Suspected Region: [180, 300, 475, 505]
Visual Observation: 旧信箱和瓷砖墙，信箱口夹着一张印有“MAGLINE”字样的报纸；报纸矩形轮廓清楚，信箱木板有磨损和阴影。
Suspected Anomalies: 报纸的矩形边界与信箱口、墙面之间显得过于整齐，像一块独立内容；先测量该局部区域。
Tool Target & Hypothesis: trufor — 报纸区域是最明显的局部候选，先确认异常响应和可靠性。
</planning>
<call_trufor>[180, 300, 475, 505]</call_trufor>
```

真实工具：trufor；最终 `Fake`。

收束：
```text
<reasoning>
TruFor 高响应覆盖报纸矩形，可靠性图同区域高可靠；原图报纸是独立矩形内容块，边界与信箱/瓷砖不连续，支持局部内容变化，单次局部测量已足够。
</reasoning>
<verdict>
{"verdict": "Fake", "report": "TruFor 0.999163 高响应覆盖报纸矩形且可靠性高，支持局部内容变化，单次局部测量足以判 Fake。"}
</verdict>
```

### whole_source — `genimage__ADM__921_adm_7__q95`

首轮：
```text
<planning>
Suspected Region: none
Visual Observation: 泛黄旧书页的特写，页面上有密集的手写/印刷文字和装饰线条，纸张边缘磨损；文字整体可辨但局部排列不规整。
Suspected Anomalies: 文字的笔画和行距不完全自然，先测量整图来源；局部细节稍后补测。
Tool Target & Hypothesis: probe — 先回答整图是否 AI 生成；旧书页的纹理和文字需要整图判别器。
</planning>
<call_probe></call_probe>
```

真实工具：probe；最终 `Fake`。

收束：
```text
<reasoning>
PROBE 高分支持整图 AI-generated；原图旧书页文字/磨损整体呈生成质感，没有可单独指出的局部内容变化，单次整图测量已足够。
</reasoning>
<verdict>
{"verdict": "Fake", "report": "PROBE 0.989797 高分支持整图 AI-generated，整页文本没有可单独指出的局部内容变化，单次整图测量足以判 Fake。"}
</verdict>
```

### benign_edge — `autosplice__51186__authentic__q95`

首轮：
```text
<planning>
Suspected Region: none
Visual Observation: 海边岩石上的乌鸦，背景是水面、远山和天空；画面右侧有文字“Canuck the Crow / Vancouver, B.C. Canada”，右下角有日期水印。
Suspected Anomalies: 乌鸦本体和背景没有明显异常，但画面右侧区域有一条亮边，先做局部测量确认它是否是内容变化。
Tool Target & Hypothesis: trufor — 先检查右侧亮边和乌鸦本体是否有局部高响应；整图来源稍后补测。
</planning>
<call_trufor></call_trufor>
```

真实工具：trufor → probe；最终 `Real`。

收束：
```text
<reasoning>
TruFor 高分只在裁剪右缘窄带，裁剪内乌鸦/水面/岩石没有对应内容变化；PROBE 低分支持整图 Real，局部 Not tampered，总体 Real。
</reasoning>
<verdict>
{"verdict": "Real", "report": "TruFor 高分只落在裁剪右缘窄带，裁剪内乌鸦和背景没有对应内容变化；PROBE 低分支持整图 Real，判 Real。"}
</verdict>
```

## Dry-run 与 loss

- 9/9 条样本的首轮 assistant span 存在且 `first_call_label_supervised` 为真；首轮调用标签 **9/9** 参与 loss。
- 首轮 assistant 文本包含调用标签 **9/9**，包含 `Suspected Region` **9/9**；超 max_length **0**。
- 最长样本：`genimage__Midjourney__229_midjourney_197__q95` (13499 tokens, 5 images)。
- **长度提醒**：上轮 LoRA 使用 `max_length=12000`；本条最长样本 13,499 tokens，按 12k 口径会被拒绝。本轮 dry-run 以 14k 跑通过（`over_max_length=0`）；开训前需决定用 14k，或去掉/缩短 Midjourney 的第二次 TruFor 证据。`dry_run_10k.json` 保留了 10k 口径的 1 条超限记录。
- 官方训练器 dry-run（`trainer_dry_run.json`，`--request-mode fast --max-length 14000`）也通过 9/9，工具轮图数与 calls 一致；本批 `training_config.json` 暂定 14k。
- 训练器 `scripts/train_lora_candidate_smoke.py` 的规则是只把 assistant spans 写成非 -100 labels，user/tool-result turns 保持 -100；本轮 dry-run 直接按该规则构造 labels，首轮 planning+call 在第一个 assistant span 内。未加载模型、未训练。

## 仍需补测的样本

- 0 条；9 条均有真实 PROBE/TruFor 结果，本轮未发现缺测。

## 在原始 10 对上的后续比较

训练适配器通过审核后，仍用 `sft_data/autosplice_visible_fast_20261201/fast_run/inputs.json` 的同一 10 对（编辑图+同源原图）和 same TruFor cache，只替换 adapter；其余 prompt/控制器/阈值不变。比较：

1. **首轮区域命中**：首轮 planning 或首个 call 的 bbox 中心是否落在真值 mask，或 bbox 与 mask IoU≥0.10；整图框不计。
2. **首轮直接调局部专家**：首个执行的工具是否为 `trufor`。
3. **一次调用判对 Fake**：`expert_calls == 1` 且编辑图最终为 Fake。
4. **真图误报**：同源未编辑图最终为 Fake 的数量；同时单列 Uncertain。
5. **总体判对/弃权/调用次数/耗时**：编辑 10 + 原图 10，弃权计入分母。
6. **分类**：命中区域后仍先调全局工具的样本，与首轮没有区域/没有具体线索的样本分列，避免把“文字提到对象”混成区域命中。

## 边界

本轮只交候选和轨迹；未训练、未改规则、未扩 200、未接深判。9 条样本不足以证明训练效果；FIRST LOOK 仍默认关闭。
