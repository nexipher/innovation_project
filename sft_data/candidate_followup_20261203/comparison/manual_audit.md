# 复核后候选提示 A/B 人工审计

## 结论

- B 组 `candidate_followup_hint` **3/3 送达**；提示后 AS39436_1 和
  EB004 edited 又调用了 PIM，EB006 original 没有补测。
- 局部编辑检出没有挽回：AS39436_1 仍 `Not tampered`，EB004 edited
  从 A 的 `Uncertain` 变为 `Not tampered`；两项编辑局部仍 0/2。
- 总体编辑检出挽回 1 张：EB004 edited 从 A 的 `Uncertain` 变为
  `Fake`（真值 Fake/AI-generated/Tampered）；但局部仍 `Not tampered`，
  不能算完整检出。
- 改为弃权 0；新增未编辑局部误报 0。A 的 EB006 original 局部为
  `Uncertain`，B 恢复为 `Not tampered`，与 1d64fa24 基线一致；不是误报。
- 提示送达后仍凭猜测排除：**AS39436_1、EB004 edited**，归第 1 项。
  AS 的最新 c1 解释仍是“背景区域内容自然”，与编辑 mask IoU 0.938 冲突；
  EB004 完全没有解释 c1/c2/c3。EB006 original 的 c1 水印解释有原图
  可见依据，c2 只是同一水印边缘的极小区域，未造成误报，不列为猜测。

## 逐图

| 样本 | 真值局部 | 1d64fa24 局部/总体 | A 局部/总体 | B 局部/总体 |
|---|---|---|---|---|
| AS39436_1 | Tampered | Not/Real | Not/Real | Not/Real |
| EB004 edited | Tampered | Uncertain/Uncertain | Uncertain/Uncertain | Not/Fake |
| EB006 original | Not tampered | Not/Fake | Uncertain/Fake | Not/Fake |

### AS39436_1（编辑）

- 提示：2 次；TruFor 首次 c1，PIM 后更新 c1 并新增 c2。
- 提示后补测：PIM；调用 `probe→trufor→pim`。
- 最终：局部 `Not tampered`，总体 `Real`。
- 解释：最终 synthesis 写出最新 c1 bbox `[359,141,1000,430]`、可靠性
  `0.827`，但结论是“背景区域内容自然，无任何编辑痕迹”。该候选与编辑
  mask bbox IoU **0.938**、mean **0.947**；原图高响应落在被替换的标牌/
  警示牌区域，不是可忽略的自然背景。按字符串规则 c1 算“已解释”，但
  语义上仍是未经证据支持的排除；c2（IoU 0.060）未单独解释。
- 判定：提示送达且补测，但局部未改对；归第 1 项。

### EB004 edited（编辑）

- 提示：2 次；TruFor 首次 c1/c2/c3，PIM 后更新 c3。
- 提示后补测：PIM；调用 `probe→trufor→pim`。
- 最终：局部 `Not tampered`，总体 `Fake`。
- 解释：最终只写“视觉无异常；trufor 和 pim 未发现局部篡改”，
  没有候选 ID、完整 bbox 或同区内容说明。c1 mask IoU **0.402**、
  mean `0.681`、可靠性 `0.423`；c2 mean `0.862`、可靠性 `0.336`；
  c3 mean `0.692`、可靠性 `0.412`。
- 判定：提示送达且补测，但局部未改对；最终解释整体性否定，未逐区
  说明，归第 1 项。总体 `Uncertain→Fake` 是本次唯一总体挽回，不能
  替代局部 Tampered 检出。

### EB006 original（未编辑，带 Imagen 水印）

- 提示：1 次；TruFor 返回 c1/c2。
- 提示后补测：无；调用 `probe→trufor`。
- 最终：局部 `Not tampered`，总体 `Fake`。
- 解释：写出 c1 最新 bbox `[948,854,1000,993]`、mean `0.869`、
  可靠性 `0.868`，并说明该处是清晰 Imagen 水印、无内容编辑；c2
  bbox `[930,986,944,994]`（mean `0.541`，可靠性 `0.873`）未单独说明，
  但它是同一水印边缘的极小区域。无局部误报。
- 判定：c1 解释有原图证据支持，不属于猜测；c2 是残余说明缺口，未
  改变标签，不列入第 1 项。

## 检查与独立名额

- 三张 B 会话的 `last_check_checks` 仍是原来的 1–2 条：
  AS `coverage_review`；EB004 `closing_gap+coverage_review`；
  EB006 `closing_consistency+coverage_review`。提示字段只出现在
  evidence token 和最终 `candidate_followup_hints`，没有新增独立
  LAST CHECK。
- 稳定 ID 保持：AS c1/c2；EB004 c1/c2/c3；EB006 c1/c2；PIM 返回后
  同一区域沿用 ID，并更新来源/可靠性。
