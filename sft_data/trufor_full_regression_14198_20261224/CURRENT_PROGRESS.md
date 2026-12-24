# §14.198 当前进度

- 更新时间：2026-12-25T01:04:26+08:00
- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变，未合并）
- 当前阶段：**Stage 0–5 全部完成**（完整140图×4组=560位置：复用224，新运行336；336/336新会话完成，0推理失败/0 OOM/0非缺失校验失败）
- 数据：原60（24 Real/36 Fake，18局部编辑/42未编辑）；跨域80（有效标签76：46编辑/30未编辑；CORD4观察）；合并有效136；输入SHA-256/提示hash冻结一致
- 核心结果（合并有效136，正式valid；括号raw）：
  - Fast A0/A1：正式均98/136（72.06%）；raw 98→102；Real FP 4→3；弃权2→1；calls262→233；PIM33→1；retries270→192；系统失败3→6；单专家43/40→40/37；高PROBE直接39→40
  - Deep B0/B1：总体94→85（69.12%→62.50%；raw94→89）；系统失败0→8；local F1 .5000→.4949；local FP5→9；loc_hit20→22/64；bbox .2243→.2487；synthesis136→128/136；强onGT候选采纳15/21→17/19（仅cross80图片率CI排除0）
  - 剩余未观察子集：fast orig remaining44 formal持平/raw+2、cross remaining68 valid64 formal37→36/raw37→37；deep orig remaining44 38→33、cross remaining68 valid64 37→31（CI[-.1875,-.0156]排除0）/F1 .4167→.3404/SF0→4
- 版本建议：**方案二：快判保留§14.197（附§14.199修复校验系统失败/引用边界门禁），深判回到§14.196**；安全分离方案见 `analysis/recommendation.md`；未合并main、未进入§14.199、未运行新260/2000、未SFT
- 审核工作台：`review/index.html` + `review/wb_data.js` + 本地 `review/assets/`；独立ZIP `review_14198.zip`（34,784,085 bytes），SHA-256 `54ed017b5403f40b7928af3a42817d7ec99d4769b672a4ae66a92045a99713c8`；Node DOM-stub验证通过（140卡/搜索/筛选/894图片引用0缺失）
- 产物：`REPORT_14198.md`、`reuse_audit.json/csv`、`manifests/`、`configs/`、`analysis/`（summary*.json、per_image.csv、paired_changes.csv、evidence_adoption.csv、pim_contribution.csv、pim_invocations.csv、pim_paired_lists.json、engineering_issues.csv、stratified_summary.csv、cost_comparison.csv、remaining_errors.md、recommendation.md、stage1..4_*.json、run_validation_14198.json、workbench_validation_14198.json）
- 原始新records/traces、case_features.json、review/assets、review_14198.zip保留本地未入Git；历史原始输出未改写；无异常待处理
