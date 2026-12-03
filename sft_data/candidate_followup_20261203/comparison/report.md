# 复核后候选提示 A/B：3 图

## 配置

- 修复前对照：1d64fa24 的 `A_off`（同图、同 cache）。
- A：当前分支 `candidate_exclusion=off`；B：`on`（新证据返回提示）。
- 同 Base Qwen、probe/trufor/pim、FIRST LOOK=false、LAST CHECK=true、aligned_pim、同 cache。

## 汇总

- B 提示送达：3/3（AS 39436_1, EB 004 edited, EB 006 original）。
- 提示后又有局部补测：2（AS 39436_1, EB 004 edited）。
- A→B 局部改变：EB 004 edited, EB 006 original。
- 局部挽回编辑检出：无。
- 改为局部弃权：无。
- 新增未编辑局部误报：无。
- 总体改变：EB 004 edited；总体编辑挽回：EB 004 edited；新增总体弃权：无。
- 提示送达但所有候选都未解释：EB 004 edited；部分候选未解释：AS 39436_1, EB 006 original。

## 逐图

| 样本 | 真值局部 | 1d64fa24 局部/总体 | A 局部/总体 | B 局部/总体 | B 提示 | B 提示后调用 | B 检查 |
|---|---|---|---|---|---|---|---|
| AS 39436_1 | Tampered | Not tampered/Real | Not tampered/Real | Not tampered/Real | 是 c1,c2 | pim | coverage_review:called |
| EB 004 edited | Tampered | Uncertain/Uncertain | Uncertain/Uncertain | Not tampered/Fake | 是 c1,c2,c3 | pim | closing_gap:called,coverage_review:called |
| EB 006 original | Not tampered | Not tampered/Fake | Uncertain/Fake | Not tampered/Fake | 是 c1,c2 | — | closing_consistency:called,coverage_review:called |

## B 提示与解释

### AS 39436_1
- 提示候选：c1, c2
- 提示后调用：pim
- 最终局部：Not tampered；总体：Real
- c1 bbox=[359, 141, 1000, 430] mean=0.946533 rel=0.827101 explained=True
- c2 bbox=[359, 143, 469, 245] mean=0.63298 rel=None explained=False
- 报告：图像整体为真实拍摄，无局部编辑痕迹。

### EB 004 edited
- 提示候选：c1, c2, c3
- 提示后调用：pim
- 最终局部：Not tampered；总体：Fake
- c1 bbox=[418, 529, 793, 1000] mean=0.681249 rel=0.423445 explained=False
- c2 bbox=[117, 837, 319, 1000] mean=0.86243 rel=0.336117 explained=False
- c3 bbox=[401, 569, 516, 738] mean=0.692221 rel=0.411688 explained=False
- 报告：probe 高分支持 AI 生成，局部未发现篡改，故整体 Fake。

### EB 006 original
- 提示候选：c1, c2
- 提示后调用：—
- 最终局部：Not tampered；总体：Fake
- c1 bbox=[948, 854, 1000, 993] mean=0.869105 rel=0.86782 explained=True
- c2 bbox=[930, 986, 944, 994] mean=0.540906 rel=0.872594 explained=False
- 报告：图像被 probe 工具判定为 AI 生成，支持整体 Fake 判定；局部编辑未检测到，故为 Not tampered。


## 说明

- `explained` 只检查最终文本是否在同一句/同一行写出候选 ID 或完整 bbox
  与排除依据；是否为真实可见证据仍需人工核对。
- 提示属于局部证据返回的一部分，不写入 `last_check_checks`；
  每会话独立 LAST CHECK 仍最多一次。
