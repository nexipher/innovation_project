# AutoSplice 可见局部疑点 — 当前快判逐图结果

模型每张只看到单张图；mask/配对只在此离线评分中使用。首轮区域命中定义为：首轮 planning 的 `Suspected Region` 或首个 call 的 bbox 中心落在真值 mask 内，或该 bbox 与 mask 的 IoU≥0.10；整图框（面积≥95%）不算定位。首轮文字关键词只作诊断，不等于模型判断该处可疑。

## 选中 10 对编辑图

- 首轮 bbox 命中真值区域：**0/10**（中心命中 0；首轮文字含编辑对象关键词 8，仅诊断）
- 首轮直接调用局部专家（TruFor）：**0/10**
- 只调用一次就判对 Fake：**4/10**
- 任意调用次数判 Fake：**5/10**；判决分布 {'Uncertain': 1, 'Real': 4, 'Fake': 5}
- 专家调用总数 11，均值 1.1；首轮工具 {'probe': 10}

## 同源未编辑图

- Fake 误报：**0/10**；Uncertain 0；Real 正确 10/10；首轮直接局部 0/10；首轮工具 {'probe': 10}；判决分布 {'Real': 10}；调用均值 1.0

## 已知参照（单列）

- 43680_1 / 42724_0 编辑图：首轮区域命中 0/2，首轮直接局部专家 1/2，一次调用判对 Fake 1/2；判决分布 {'Fake': 1, 'Uncertain': 1}
- 同源原图：Fake 误报 0/2；Uncertain 0；判决分布 {'Real': 2}

## 逐图

| sample | GT | verdict | calls | first tool | probe | trufor | first bbox hit | first bbox | text keyword | order |
|---|---|---|---:|---|---:|---:|---|---|---|---|
| `62070_0__edited` | Fake | Uncertain | 1 | probe | 0.472899 | None | False | None | True | probe |
| `62070_0__original` | Real | Real | 1 | probe | 0.130221 | None | None | None | False | probe |
| `39579_0__edited` | Fake | Real | 1 | probe | 0.020093 | None | False | None | False | probe |
| `39579_0__original` | Real | Real | 1 | probe | 0.00634 | None | None | None | False | probe |
| `70091_0__edited` | Fake | Fake | 2 | probe | 0.019059 | 0.992275 | False | None | True | probe→trufor |
| `70091_0__original` | Real | Real | 1 | probe | 0.003321 | None | None | None | False | probe |
| `54297_0__edited` | Fake | Fake | 1 | probe | 0.95404 | None | False | None | True | probe |
| `54297_0__original` | Real | Real | 1 | probe | 0.027199 | None | None | None | True | probe |
| `68471_1__edited` | Fake | Real | 1 | probe | 0.418401 | None | False | None | True | probe |
| `68471_1__original` | Real | Real | 1 | probe | 0.00151 | None | None | None | False | probe |
| `51264_0__edited` | Fake | Fake | 1 | probe | 0.683668 | None | False | None | True | probe |
| `51264_0__original` | Real | Real | 1 | probe | 0.006634 | None | None | None | False | probe |
| `45269_0__edited` | Fake | Fake | 1 | probe | 0.853097 | None | False | None | True | probe |
| `45269_0__original` | Real | Real | 1 | probe | 0.295707 | None | None | None | False | probe |
| `69776_0__edited` | Fake | Fake | 1 | probe | 0.543052 | None | False | None | True | probe |
| `69776_0__original` | Real | Real | 1 | probe | 0.143124 | None | None | None | False | probe |
| `53969_2__edited` | Fake | Real | 1 | probe | 0.001372 | None | False | None | True | probe |
| `53969_2__original` | Real | Real | 1 | probe | 0.002712 | None | None | None | False | probe |
| `41234_0__edited` | Fake | Real | 1 | probe | 0.011022 | None | False | None | False | probe |
| `41234_0__original` | Real | Real | 1 | probe | 0.002246 | None | None | None | False | probe |
| `43680_1__known_edited` | Fake | Fake | 1 | trufor | None | 0.997455 | False | None | True | trufor |
| `43680__known_original` | Real | Real | 1 | probe | 0.000106 | None | None | None | True | probe |
| `42724_0__known_edited` | Fake | Uncertain | 2 | probe | 0.461166 | 0.972663 | False | None | True | probe→trufor |
| `42724__known_original` | Real | Real | 1 | probe | 0.365632 | None | None | None | True | probe |
