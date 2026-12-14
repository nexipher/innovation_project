# §14.130 结案格式协议与 2048 token 深判回归

状态：两张失败样本复跑通过；60 图回归完成，**不合并 main，暂不作为正式深判基线**。

## 变更

- 深判普通决策轮：保留 planning/reasoning + 单工具调用或 verdict 的旧协议。
- 结案/仅重写裁决轮：要求短 `<reasoning>` + 完整 `<verdict>`；**结构完整、可解析的裸 `<verdict>` 也接受**；工具调用被拒绝。
- 结案专用轮的格式重试继承同一契约，只允许重写裁决，不再提示可以调用专家。
- 自主补测的 LAST CHECK 复核轮仍是普通协议，保留工具调用能力。
- 本地结案复核若发现已测工具被写成未测量，会要求重写并明确 evidence_id；不静默改标签。
- 深判 `max_new_tokens` 1024→**2048**；快判仍 1024。模型轮次上限、专家调用预算、格式重试次数未变。
- 保留 §14.129 匿名路径、候选裁剪、证据投递、最终标签一致性校验。

## 两张原失败样本

| sample | E §14.129 | F §14.130 | 调用 | 轮次 | 重试/截断 | 耗时s |
|---|---|---|---|---|---|---:|
| `autosplice__51724__authentic` | Uncertain / local null | **Uncertain / Uncertain** | trufor,pim | 6 | 0/0 | 248.5 |
| `eb_gen_045_letter_style_outdoor__edited` | Uncertain / local null | **Fake / Uncertain** | probe,trufor | 5 | 0/0 | 182.5 |

- 两张均获得合法 verdict 和 local；不再因裸 verdict 缺少 reasoning 被拒。
- 结案重试不再请求已调用的专家；51724 未重复 probe，045 未重复 PIM。
- 045 的报告已从“局部编辑未测量”修正为“局部编辑已测量（TruFor E-...），但证据不足”。
- 51724 仍是 Uncertain（不要求判对）；报告正确写出 probe 未调用。

## 60 图结果

| 组 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | **53/60** | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | **11/18** | **2/42** | **1/18** | **33/42** | **41/60** | **.4331** | **.3817** | 127 | 8030.6 |
| §14.127 basename | **53/60** | 4 | **1/24** | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| §14.129 E | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | .3863 | .3466 | 131 | 8869.4 |
| **§14.130 F** | **52/60** | **4** | **2/24** | **32/36** | **9/18** | **3/42** | **4/18** | **28/42** | **36/60** | **.3567** | **.3198** | **124** | **7817.8** |

- E→F：总体 +1、both 持平、局部 T -1、局部 FP -1；截断 **28→4**、格式重试 **29→8**、format exhausted **2→0**；调用 131→124、PIM 13→7、耗时 8869.4→7817.8 s。
- F 相对 main/§14.127 总体 -1，both +3/+4，局部 T 持平/+1，局部 FP -3/持平，bbox/pixel IoU 高于两者；真图 FP 2（§14.127 1）。
- 五数据集：GenImage 11/12（Glide 转 Uncertain）、MNW 12/12（0857 修正）、AutoSplice 8/12（局部 T 1/6）、Columbia 10/12（sub04 真图 FP 延续）、EditBench 11/12（045 总体修正、026 edited 局部 T 丢失）。
- 改判：0857 Uncertain→Real（+1）、045 edited Uncertain→Fake（+1）、Glide Fake/Tampered→Uncertain（-1）；026 edited T→Uncertain（局部 -1，总体仍对）。
- F 仍有 4 次截断/8 次重试（0824、0857、026 edited、016 edited），但均在普通决策轮，最终合法；没有 format exhausted。

## 路径与审计

F60 124 evidence tokens、127 条可见路径，**127/127 匿名、0 泄漏命中**；E129 的匿名路径、实际/可见映射和快判隔离保持。`analysis/path_audit_F60.json`。

## 结论

格式协议和 2048 预算修复成功：两张失败样本合法结案，format exhausted 2→0，截断/重试大幅下降，端到端快约 1052 s。但 F60 总体 52/60 仍低于 main/§14.127 的 53，both 36 低于 §14.113.2 41，局部 T 9 低于 11，真图 FP 2 高于 §14.127 1。**F 暂不作为正式深判基线，不合入 main**；保留为工程基线，继续修 AutoSplice 局部采纳、Columbia sub04/67476 真图 FP 和剩余 4 次普通轮截断后再复测。

## 文件

- `samples_60.json`、`samples_batch1.json`、`samples_batch2.json`、`samples_failed2.json`、`prompt_deep.txt`
- `failed2/`、`F60/batch1/`、`F60/batch2/`：records/traces/run_meta
- `analysis/summary.json`、`per_image.csv`、`changes_F_vs_E.json`、`changes_F_vs_127.json`、`cases.md`、`report.md`、`path_audit_F60.json`
- `run_config.json`
