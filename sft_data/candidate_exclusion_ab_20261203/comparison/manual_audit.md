# candidate_exclusion A/B 人工审计

## 结论

- B 组 `candidate_exclusion` **0/5 触发**；不是开关未生效（`run_meta` 为
  `candidate_exclusion=true`），而是四个可触发案例在此之前已有
  `coverage_review` / `closing_gap` / `closing_consistency` 写入
  `last_check_checks`，最终候选结案时 `review_open=False`，候选块被跳过。
- 因此本轮没有“触发后仍凭猜测排除”的可归因样本；但 AS39436_1 和
  EB004 edited 在**未触发**下仍以“内容自然/视觉无异常”判局部
  `Not tampered`，保留为第 1 项的真实错例候选。
- EB004/EB006 original 的“Imagen 水印”解释有原图可见依据，属于
  有证据支持的排除，不应算猜测；两张未编辑图均无局部误报。

## 逐图

### AS39436_1（编辑；真值局部 Tampered）

- A：局部 `Not tampered`，总体 `Real`；调用 `probe→trufor→pim`。
- B：局部 `Not tampered`，总体 `Real`；调用同上；`last_check_checks`
  只有 `coverage_review`（turn 2），无 `candidate_exclusion`。
- 候选：c1 `[359,141,1000,430]`，mean `0.947`，可靠性 `0.827`，
  与编辑 mask 的 bbox IoU **0.938**；c2 mean `0.633`。
- B 最终解释：“trufor 高响应区域……pim 异常热图显示该区域内容自然，
  无局部编辑痕迹”，没有写出候选 ID/完整 bbox，也没有解释 mask 内的
  具体内容变化。
- 判定：应触发（离线 `posthoc_gap=c1,c2`）但未触发，归第 6 项；
  “内容自然”本身是未经区域证据支持的排除，保留第 1 项。

### Columbia canonxt_sub_06（编辑；真值局部 Tampered）

- A/B 均为局部 `Uncertain`，总体 `Uncertain`；调用 `probe→trufor`。
- 唯一候选 c1 `[0,0,1000,1000]`（全图），mean `0.836`，可靠性 `0.558`，
  与编辑 mask bbox IoU `0.301`；按 `_candidate_is_local` 排除，不是
  `candidate_exclusion` 的适用对象。
- B 检查为 `closing_gap + coverage_review`；没有候选复核。
- 判定：该图仍是编辑漏检/弃权，但没有“局部候选被检查漏掉”；属于
  全图候选边界，不能写成第 6 项触发失败。

### EB004_cat edited（编辑；真值局部 Tampered）

- A：局部 `Uncertain`，总体 `Uncertain`；B：局部 `Not tampered`，总体
  `Uncertain`；均调用 `probe→trufor`。
- B 检查为 `closing_gap + coverage_review`（turn 2），无
  `candidate_exclusion`。
- 候选：c1 `[418,529,793,1000]` mean `0.681` rel `0.423`，mask IoU
  `0.402`；c2 mean `0.862` rel `0.336`，IoU `0.075`；c3 mean `0.692`
  rel `0.412`，IoU `0.044`。
- B 最终解释：“trufor 未发现局部篡改（0.2597 低于阈值），视觉无异常”，
  没有解释 c1/c2/c3 中的高响应区域。
- 判定：应触发（离线 gap=c1,c2,c3）但未触发，归第 6 项。B 的
  `Uncertain→Not tampered` 没有候选复核参与，不能归因于本开关；属本次
  greedy 运行漂移，且方向更差（编辑图局部从弃权变为错误否定）。

### EB004_cat original（未编辑；真值局部 Not tampered）

- A/B 均局部 `Not tampered`，总体 `Fake`；调用 `probe→trufor`。
- B 检查为 `closing_consistency + coverage_review`，无候选复核。
- 候选 c1 `[947,854,1000,992]` mean `0.871` rel `0.852`；最终解释指出
  右下角“Imagen”水印，与候选区域和原图内容吻合。
- 判定：按文本门槛应触发（未写 c1/bbox），但解释有可见证据支持；
  未触发没有造成误报，仍归第 6 项（触发被其他 LAST CHECK 挤占）。

### EB006_cat original（未编辑；真值局部 Not tampered）

- A/B 均局部 `Not tampered`，总体 `Fake`；调用 `probe→trufor`。
- B 检查为 `closing_consistency + coverage_review`，无候选复核。
- 候选 c1 `[948,854,1000,993]` mean `0.869` rel `0.868`；c2
  `mean=0.541 rel=0.873`；最终解释为右下角水印，属可见依据。
- 判定：同 EB004 original；应触发但未触发，归第 6 项，无新增误报。

## 触发被谁占用

B 组四张应触发图都没有 `candidate_exclusion`，但都有更早的 LAST CHECK：

| 样本 | B 的 `last_check_checks` | 最终模型轮次 |
|---|---|---|
| AS39436_1 | `coverage_review` | 5 |
| EB004 edited | `closing_gap`, `coverage_review` | 5 |
| EB004 original | `closing_consistency`, `coverage_review` | 4 |
| EB006 original | `closing_consistency`, `coverage_review` | 4 |

`review_open = not last_check_checks` 在候选结案轮为 `False`；这符合
“每会话最多一次合并反馈”的现有实现，但使 `candidate_exclusion` 在本批
完全没有机会运行。代码单元测试仍能单独触发，说明问题在真实会话的检查
顺序/名额，而不是开关或正则本身。
