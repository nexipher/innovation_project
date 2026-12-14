# §14.130 结案格式协议与 2048 token 深判回归

状态：两张失败样本复跑通过；最终版 60 图完成（60/60、0 runtime failures、0 format exhausted）。**建议确立为正式深判基线，并建议合入 main（本轮未合并，等你确认/推送）。**

## 变更

- 深判普通决策轮：保留 planning/reasoning + 单工具调用或 verdict 的旧协议。
- 结案/仅重写裁决轮：要求短 `<reasoning>` + 完整 `<verdict>`；结构完整、可解析的裸 `<verdict>` 也接受；工具调用被拒绝。
- 结案专用格式重试继承同一契约，不再提示可以调用专家。
- 自主补测的 LAST CHECK 复核轮仍是普通协议，保留工具调用能力。
- 局部结案复核修正“已测工具被写成未测量”，但收紧为只匹配直接的“局部编辑未测量/尚未测量”，避免把 `PIM 尚未测量` 误判成已测 TruFor 缺失。
- 深判 `max_new_tokens` 1024→**2048**；快判仍 1024。轮次上限、专家调用预算、格式重试次数未变。
- 保留 §14.129 匿名路径、候选裁剪、证据投递、最终标签一致性校验。

## 两张原失败样本

| sample | E §14.129 | F §14.130 | 调用 | 轮次 | 重试/截断 | 耗时s |
|---|---|---|---|---|---|---:|
| `autosplice__51724__authentic` | Uncertain / local null | **Uncertain / Uncertain** | trufor,pim | 6 | 0/0 | 240.3 |
| `eb_gen_045_letter_style_outdoor__edited` | Uncertain / local null | **Fake / Uncertain** | probe,trufor | 5 | 0/0 | 180.2 |

两张均合法输出 verdict/local；045 报告已从“局部编辑未测量”修正为“局部编辑已测量（TruFor E-...），但证据不足”；51724 未重复 probe，045 未重复 PIM；51724 仍判 Uncertain（不要求判对）。

## 最终 60 图结果

| 组 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | **53/60** | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | **11/18** | **2/42** | **1/18** | **33/42** | **41/60** | **.4331** | **.3817** | 127 | 8030.6 |
| §14.127 basename | **53/60** | 4 | **1/24** | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| §14.129 E | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | .3863 | .3466 | 131 | 8869.4 |
| **§14.130 F** | **53/60** | **3** | **2/24** | **33/36** | **9/18** | **4/42** | **4/18** | **28/42** | **36/60** | **.354** | **.3169** | **126** | **7509.5** |

- E→F：总体 51→53（+2），弃权 5→3，both 36=36；局部 T 10→9（-1），局部 FP 4=4；截断 **28→4**、格式重试 **29→7**、format exhausted **2→0**；调用 131→126，PIM 13→9，耗时 8869.4→7509.5 s（-1359.9 s）。
- F 相对 main：总体 53=53、弃权 3=3、真图 FP 2=2、局部 T 9=9、局部 FP 6→4（-2）、both 33→36（+3）、bbox/pixel IoU .3516→.354/.3104→.3169、调用 157→126；耗时 6262.3→7509.5 s（较慢，但 F 无 full-path 泄露且 0 format exhausted）。
- F 相对 §14.127：总体 53=53、both 32→36（+4）、局部 T 8→9（+1）、局部 FP 3→4（+1）、真图 FP 1→2（+1）、IoU 上升、调用 133→126、耗时 8190.7→7509.5 s。
- 五数据集：GenImage 12/12、MNW 12/12、AutoSplice 8/12（局部 T 1/6）、Columbia 10/12（局部 T 5/6，sub04 真图 FP）、EditBench 11/12（局部 T 3/6，026 edited 局部 T 丢失）。
- E→F 仅 3 张变化：0857 Uncertain→Real（+1 总体）、045 edited Uncertain/null→Fake/Uncertain（+1 总体，格式修复）、026 edited T→Uncertain（局部 -1，总体仍对）。Glide 在修正误判后恢复 Fake/T。
- F60 最终冲突 0、`verdict_validation_failed` 0、未出现已测工具被报告为未测量；剩余 4 次截断/7 次重试在普通轮（0824、0857、026 edited、016 edited）。
- 路径审计：F60 126 evidence tokens、129 条可见路径，**129/129 匿名、0 泄漏命中**。

## 结论

结案格式与 2048 预算修复成功，且最终 F60 与 main 总体持平（53/60），both 33→36、局部 FP 6→4、IoU 上升、调用 157→126，并保留匿名路径和 0 format exhausted。**建议把 F 确立为正式深判基线，并建议合并 main**（本轮不合并，等待用户确认/推送）。遗留问题：AutoSplice 局部 T 1/6、真图 FP 2/24、4 次普通轮截断/7 次重试、026 edited 局部 T 丢失、Columbia sub04/67476 真图 FP。

## 文件

- `samples_60.json`、`samples_batch1.json`、`samples_batch2.json`、`samples_failed2.json`、`prompt_deep.txt`
- `failed2/`、`F60/batch1/`、`F60/batch2/`：records/traces/run_meta
- `analysis/summary.json`、`per_image.csv`、`changes_F_vs_E.json`、`changes_F_vs_127.json`、`cases.md`、`report.md`、`path_audit_F60.json`、`conclusion.md`
- `run_config.json`
