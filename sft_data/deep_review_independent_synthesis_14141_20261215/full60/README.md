# §14.141 报告层修复 + 完整 60 图深判回归

## 配置
- 分支 `codex/independent-synthesis`，运行时代码提交 `f64db0a7`（报告层修复，快判/深判调查提示、专家调用策略、阈值、结案检查与裁决冻结机制未改）。
- 模型 Qwen3-VL-8B-Instruct Base（revision 0c351dd0）、无 LoRA、BF16、greedy、non-thinking。
- 调查：FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM 自主调用、匿名证据路径、max_new_tokens=2048；deep prompt 44,569 chars / sha16 `8270f418371e3fea`。
- 独立 synthesis：裁决冻结后单次调用，max_new_tokens=1024、无 Parser/重试/截断；`natural_report_v3`，prompt 1,865 chars / sha16 `aad42ae1eeb5f3dd`。
- 样本/真值：原 §14.138 `samples_60.json` 完整 60 张 JPEG-q95，按 `sample_id` 读真值；专家缓存 baseline60。
- 两批各 30 张：batch1 2026-12-16 10:36:25–11:36:01 CST，batch2 11:36:01–12:34:02 CST；60/60 完成、0 failures。

## 结果摘要（60/60，失败与弃权计入分母）
- 总体：正确 53/60（88.3%），弃权 4，真图 FP 2/24，Fake 检出 34/36；Real 判对 22/24。
- 局部：编辑图 Tampered 12/18；未编辑图局部 FP 3/42、Not tampered 判对 30/42；编辑局部弃权 1/18、未编辑局部弃权 9/42；局部测量覆盖 60/60（编辑 18/18、未编辑 42/42）；总体与局部同时判对 40/60。
- 定位：mask-bbox IoU 0.4578，mask-pixel IoU 0.4079（仅 18 编辑图）。
- 自主调用：首调 probe 55 / trufor 5；单/双/三专家 4/49/7；专家调用 123（均值 2.05）；模型轮次 292（均值 4.87）。
- PIM：调用 8 样本（均非首调、均为后续复核），指定复核区域 1 次、同区支持 0、独立候选 4；PIM 前后局部改变 1（SD15 836 局部 Uncertain→Tampered，真值 Not tampered，属局部 FP）、总体改变 0；PIM 样本最终局部正确 1/8、总体正确 6/8。
- LAST CHECK：57 样本触发，共 105 次，触发后补测 60 次（trufor 55、pim 5）；检查记录 134 条。
- 工程稳定性：调查截断 9、格式重试 9、protocol violations 0、verdict_validation_failed 0、evidence_check failed 0、halting_reason 全部 model_concluded；独立 synthesis 60/60 completed、冻结字段与证据链保持 60/60；报告自动检查 0 defect/0 warning、语义检查 0 命中；平均 257.5 中文字符（184–373）；术语检查 7/60 出现“阈值”一词（仅措辞残留），无内部字段/候选编号/bbox/协议泄漏。
- 耗时/token：调查 6,392.15s + 独立 synthesis 624.54s = 端到端 7,020.64s；调查 generated/input 123,111 / 4,869,473；synthesis generated/input 13,236 / 528,456；总 generated/input 136,347 / 5,397,929。

## 历史对照（统一表见 `analysis/report.md`）
| 版本（范围） | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调查调用 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| §14.130 F60（60） | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 4/42 | 28/42 | 36/60 | .3540 | .3169 | 126 |
| §14.138 C60（60，当前 main 深判基线） | 51/60 | 5 | 2/24 | 31/36 | 8/18 | 2/42 | 32/42 | 37/60 | .3472 | .2998 | 126 |
| §14.139 focus8（8） | 8/8 | 0 | 0/1 | 7/7 | 3/4 | 1/4 | 3/4 | 6/8 | .5496 | .4944 | 21 |
| 本轮 V3（60） | 53/60 | 4 | 2/24 | 34/36 | 12/18 | 3/42 | 30/42 | 40/60 | .4578 | .4079 | 123 |
| 本轮 V3 同8子集（8） | 7/8 | 0 | 0/1 | 6/7 | 3/4 | 0/4 | 4/4 | 6/8 | .6079 | .5189 | 18 |

- 相对 §14.138 C60：总体 +2（51→53），Fake 检出 +3（31→34），局部 T +4（8→12），局部 FP +1（2→3），未编辑局部对 -2（32→30），both +3（37→40），IoU 显著提升，调查调用 -3（126→123）；相对 §14.130 F60：总体持平 53，局部 T +3、局部 FP -1、both +4、IoU 提升。
- 主要新增判对：41587 edited、columbia canonxt15 edited、081 ostrich original、110 gecko edited、genimage Real 62b0de4a；退化：genimage Real 3aac7d1b（Real→Uncertain）、51724 authentic（Real→Uncertain，真值 Real）、016 original（Fake/Tampered→Real/Not tampered，局部改对但总体退化）；局部新增 T：44747 edited、41587 edited、67476 edited、columbia canonxt15 edited、081 ostrich edited；局部丢失 T：026 edited；局部新增 FP：SD15 836、081 ostrich original；移除 FP：016 original。
- 五数据集：Columbia 12/12（局部 T 6/6），EditBench 11/12（局部 T 3/6、FP 1/6），MNW 11/12，GenImage 10/12（局部 FP 1/12），AutoSplice 9/12（局部 T 3/6、FP 0/6，弃权 2）。

## 文件入口
- `batch1/`、`batch2/`：records.json/jsonl、traces/、run_meta.json、failures、prompt_deep.txt、system_prompt.json、synthesis_system_prompt.*
- `run_config.json`、`analysis/summary.json`、`analysis/report.md`、`analysis/per_image.csv`、`analysis/per_image_changes.json`、`analysis/pim_audit.json`、`analysis/last_check_audit.json`
- 12 张 V1/V2/V3 对照与审核工作台：`../synthesis_v2/`、`../synthesis_v3/`、`../analysis_v2/`、`../analysis_v3/`、`../review/index.html`
- 脚本：`scripts/run_independent_synthesis_14141.py`、`scripts/rerun_independent_synthesis_14141.py`、`scripts/compare_synthesis_v3_14141.py`、`scripts/analyze_full60_14141.py`、`scripts/render_14141_review.py`
