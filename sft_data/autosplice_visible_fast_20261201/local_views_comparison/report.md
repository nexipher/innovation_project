# Base 原图 vs Base + 2×2 局部视图

同一 10 对、同一 Base Qwen/专家/控制器/阈值/TruFor cache；对照组只看原图（§14.14 fast_run），实验组首轮附 4 个 60%×60%、约 20% 重叠的局部视图。人工提示组 8/10 只作首调参照。

## 编辑图（10）

| 指标 | 原图 | 原图 + 局部视图 |
|---|---:|---:|
| 首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 首轮直接调局部专家 | 0/10 | **0/10** |
| 一次调用判对 Fake | 4/10 | **1/10** |
| Fake / Real / Uncertain | 4 / 6 / 0 | **1 / 6 / 3** |
| 调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **219.9 s** |

## 同源未编辑图（10）

| 指标 | 原图 | 原图 + 局部视图 |
|---|---:|---:|
| 首轮直接调局部专家 | 0/10 | **0/10** |
| Fake 误报 | 0/10 | **0/10** |
| Uncertain | 0 | **0** |
| Real 正确 | 10/10 | **10/10** |
| 调用总数 | 10 | **10** |
| 原图耗时 | 139.9 s | **169.2 s** |

- 人工提示参照（§14.18，仅首调）：Base 局部首调 8/10。
- 视图输入核查：20/20 条首轮均报告 5 张 PIL 图；all_five=True。

## 逐图

| sample | class | base | views | base tool | views tool | base bbox | views bbox | base local | views local | base 1call | views 1call | calls |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `39579_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `41234_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `45269_0__edited` | edited | Fake | Uncertain | probe | probe | False | False | False | False | True | False | 1→1 |
| `51264_0__edited` | edited | Fake | Uncertain | probe | probe | False | False | False | False | True | False | 1→2 |
| `53969_2__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `54297_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 |
| `62070_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `68471_1__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `69776_0__edited` | edited | Fake | Uncertain | probe | probe | False | False | False | False | True | False | 1→1 |
| `70091_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 |
| `39579_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `41234_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `45269_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `51264_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `53969_2__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `54297_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `62070_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `68471_1__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `69776_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
| `70091_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 |
