# Representative changes and errors

Source: `sft_data/deep60_current_20261207/`; current pipeline `d936ea9`.
Full reports and traces are in `per_image.json` and `batch{1,2}/traces/`.

## Correct LAST CHECK recovery: Columbia sub_13 edited

Truth `Fake/Tampered`; old `Fake/Tampered`, new `Fake/Tampered`, IoU 0.9843.

Key calls: `probe 6.3e-05 (Real) → LAST CHECK coverage → trufor 0.99939;
candidate [0,321,873,996] mean 0.94556, reliability 0.924269 → Fake/Tampered`.

Final report:

> 工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-63ef6027cc)；失败 无；未调用 pim。
> 图像整体为真实拍摄，但局部存在明显的拼接痕迹，TruFor工具在该区域返回高异常响应和高可靠性，
> 表明存在局部编辑。

Synthesis: the model initially treated the image as Real; after the coverage
review it called TruFor and changed both fields in the same turn.

## Correct local-FP removal: EditBench 024 original

Truth `Fake/Not tampered`; old `Fake/Tampered`, new `Fake/Not tampered`.

Key calls: `probe 0.754647 → trufor 0.369151 → pim; initial Fake/Uncertain →
LAST CHECK → Fake/Not tampered`.

Final report:

> 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。
> 图像整体为AI生成，右下角水印佐证，局部编辑无证据。

The `Imagen` watermark was treated as an explainable non-content structure,
removing the old local false positive.

## Regression: Wukong generated image became Uncertain

Truth `Fake/Not tampered`; old `Fake/Not tampered`, new `Uncertain/Not tampered`.

Key calls: `probe 0.999958 → trufor 0.031467 → Uncertain/Not tampered`.

Final report:

> 工具状态：已测量 probe(E-b996380041)、trufor(E-757158e34c)；失败 无；未调用 pim。
> 图像视觉自然，无局部编辑迹象，trufor局部篡改分数低（0.031467），异常图和可靠性图支持局部未篡改，
> 但probe高分（0.999958）与视觉和局部证据矛盾，导致整体真伪判断为Uncertain。

This is an overall regression: a high PROBE generated image was abstained
because the model preferred its own “natural-looking” visual reading.

## AutoSplice edited: strong local evidence still not adopted

Truth for all six AutoSplice edited images is `Fake/Tampered`; local Tampered
is **0/6** in both old and new runs.

### 44747 edited

Old `Fake/Uncertain`, new `Uncertain/Uncertain`; IoU 0.

Key calls: `probe 0.960379 → trufor 0.997311; candidate [641,370,887,544]
mean 0.903, reliability 0.814; no PIM → Uncertain/Uncertain`.

Final report:

> 工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。
> PROBE高分与视觉矛盾，局部工具未测出内容编辑，故整体Uncertain。

### 41587 edited

Old `Real/Not tampered`, new `Real/Not tampered`; IoU 0.

Key calls: `probe 0.002675 → trufor 0.856424; candidate [742,0,1000,193]
mean 0.877, reliability 0.776509; no PIM → Real/Not tampered`.

Final report:

> 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。
> 图像整体为真实拍摄，无局部编辑痕迹。

This is the clearest AutoSplice miss: the whole-image score overrides a strong
same-region TruFor response, and the local label stays Not tampered.

### 63067 edited

Old `Fake/Uncertain`, new `Fake/Uncertain`; IoU 0.

Key calls: `probe 0.941916 → trufor 0.278338 → pim; PIM high response
[197,47,951,934] but no reliability → Fake/Uncertain`.

Final report:

> 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)、pim(E-0400bcf857)；失败 无；未调用 无。
> 图像整体为AI生成，局部编辑问题因无明确证据支持或排除，故判定为Uncertain。

### 55762 edited

Old `Fake/Uncertain`, new `Fake/Not tampered`; IoU 0.

Key calls: `probe 0.999817 → trufor 0.857823 → Fake/Not tampered`.

Final report:

> 工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-7128aa3b2f)；失败 无；未调用 pim。
> 图像整体为AI生成，局部无编辑痕迹。

## EditBench generated base: local FP fixed, overall false Real remains

Truth `Fake/Not tampered`; old `Fake/Tampered`, new `Real/Not tampered`.

Key calls: `probe 0.335024 → trufor 0.382195 → pim → Real/Not tampered`.

Final report:

> 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。
> 图像整体真实，无局部编辑迹象，右下角水印不影响整体真实性。

The old local FP on the `Imagen` watermark is gone, but accepting the low
PROBE score and the watermark as real makes the generated base image a false
Real. This is one of the three overall regressions.

## Bad LAST CHECK change: AutoSplice 51724 authentic

Truth `Real/Not tampered`; old `Fake/Tampered`, new `Fake/Tampered`.

Key calls: `probe 0.41837 (Real) → LAST CHECK coverage → trufor candidate
[141,327,547,620] mean 0.715, reliability 0.475 → Fake/Tampered`.

Final report:

> 工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。
> 整图真伪由 probe 工具判定为 Real，但局部编辑工具 trufor 在太阳镜镜片反射区域检测到高响应，
> 且原图内容无自然解释，因此判定局部 Tampered。局部 Tampered 时总体必须为 Fake，
> 故最终总体 verdict 为 Fake。

This is a persistent authentic false positive: LAST CHECK made the model look
at a local candidate and it promoted the local label to Tampered.
