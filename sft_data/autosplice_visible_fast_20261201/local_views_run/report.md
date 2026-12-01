# AutoSplice 可见局部疑点 — 当前快判逐图结果

模型每张只看到单张图；mask/配对只在此离线评分中使用。首轮区域命中定义为：首轮 planning 的 `Suspected Region` 或首个 call 的 bbox 中心落在真值 mask 内，或该 bbox 与 mask 的 IoU≥0.10；整图框（面积≥95%）不算定位。首轮文字关键词只作诊断，不等于模型判断该处可疑。

## 选中 10 对编辑图

- 首轮 bbox 命中真值区域：**0/10**（中心命中 0；首轮文字含编辑对象关键词 9，仅诊断）
- 首轮直接调用局部专家（TruFor）：**0/10**
- 只调用一次就判对 Fake：**1/10**
- 任意调用次数判 Fake：**1/10**；判决分布 {'Real': 6, 'Fake': 1, 'Uncertain': 3}
- 专家调用总数 11，均值 1.1；首轮工具 {'probe': 10}

## 同源未编辑图

- Fake 误报：**0/10**；Uncertain 0；Real 正确 10/10；首轮直接局部 0/10；首轮工具 {'probe': 10}；判决分布 {'Real': 10}；调用均值 1.0

## 已知参照（单列）

- 43680_1 / 42724_0 编辑图：首轮区域命中 0/0，首轮直接局部专家 0/0，一次调用判对 Fake 0/0；判决分布 {}
- 同源原图：Fake 误报 0/0；Uncertain 0；判决分布 {}

## 逐图

| sample | GT | verdict | calls | first tool | probe | trufor | first bbox hit | first bbox | text keyword | order |
|---|---|---|---:|---|---:|---:|---|---|---|---|
| `62070_0__edited` | Fake | Real | 1 | probe | 0.472899 | None | False | None | True | probe |
| `62070_0__original` | Real | Real | 1 | probe | 0.130221 | None | None | None | False | probe |
| `39579_0__edited` | Fake | Real | 1 | probe | 0.020093 | None | False | None | False | probe |
| `39579_0__original` | Real | Real | 1 | probe | 0.00634 | None | None | None | False | probe |
| `70091_0__edited` | Fake | Real | 1 | probe | 0.019059 | None | False | None | True | probe |
| `70091_0__original` | Real | Real | 1 | probe | 0.003321 | None | None | None | False | probe |
| `54297_0__edited` | Fake | Fake | 1 | probe | 0.95404 | None | False | None | True | probe |
| `54297_0__original` | Real | Real | 1 | probe | 0.027199 | None | None | None | True | probe |
| `68471_1__edited` | Fake | Real | 1 | probe | 0.418401 | None | False | None | True | probe |
| `68471_1__original` | Real | Real | 1 | probe | 0.00151 | None | None | None | False | probe |
| `51264_0__edited` | Fake | Uncertain | 2 | probe | 0.683668 | 0.998734 | False | None | True | probe→trufor |
| `51264_0__original` | Real | Real | 1 | probe | 0.006634 | None | None | None | False | probe |
| `45269_0__edited` | Fake | Uncertain | 1 | probe | 0.853097 | None | False | None | True | probe |
| `45269_0__original` | Real | Real | 1 | probe | 0.295707 | None | None | None | False | probe |
| `69776_0__edited` | Fake | Uncertain | 1 | probe | 0.543052 | None | False | None | True | probe |
| `69776_0__original` | Real | Real | 1 | probe | 0.143124 | None | None | None | False | probe |
| `53969_2__edited` | Fake | Real | 1 | probe | 0.001372 | None | False | None | True | probe |
| `53969_2__original` | Real | Real | 1 | probe | 0.002712 | None | None | None | False | probe |
| `41234_0__edited` | Fake | Real | 1 | probe | 0.011022 | None | False | None | True | probe |
| `41234_0__original` | Real | Real | 1 | probe | 0.002246 | None | None | None | False | probe |
