# §14.141 深判独立 synthesis 生成（12 张代表样本验证）

- 分支：`codex/independent-synthesis`，基线 main `f483c2ef`，运行时代码提交 `40dbdc1b`（未合 main）。
- 正式深判配置：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking；调查 `max_new_tokens=2048`；deep prompt 44,569 chars / sha16 `8270f418371e3fea`；`first_look=false`、`last_check=true`、`candidate_exclusion=true`；PROBE/TruFor/PIM；匿名证据路径；baseline60 专家缓存。
- 独立 synthesis：裁决全部检查并冻结后调用一次；`max_new_tokens=1024`；无 verdict/planning 解析协议、无格式重试；使用独立 `report_log` 与统计；系统提示 823 chars / sha16 `9dc3deb87b2b5de1`。
- 运行：12/12 成功，0 failures；全部 `synthesis_status=completed`，全部 `frozen_fields_preserved=true`、`evidence_chain_preserved=true`；synthesis 无截断/无重试/0 协议违规；12 次独立调用，input 102,136 tokens / generated 3,518 tokens / 166.20 s。
- 主要对照（旧来源：8 张 focus8 §14.139 + 4 张 §14.138 batch1/2；真值按 `sample_id` 读取 `sft_data/deep_review_delivery_14138_20261215/samples_60.json`）：
  - 总体判对 10/12 → 9/12；局部判对 8/12 → 9/12；两项同时判对 7/12 → 8/12。
  - 总体变化 3 张（41587e 修对；51724a / 016orig 退化），局部变化 5 张（44747e / 41587e / 016orig 修对；026e / Glide 退化），路径变化 6 张。
  - 成本：旧全程 1712.65 s / 调查 32,082 tokens / 67 次调用；新调查 1677.52 s（-35.13 s）/ 32,322 tokens / 65 次调用；独立 synthesis 166.20 s（占总耗时 9.01%）/ 3,518 tokens / 12 次调用；新全流程 1844.88 s（+7.72%）。
  - 自动检查：旧 synthesis defect/warning 20/8 → 新 2/7；新缺陷为 026orig 出现 `local_manipulation` 字段、026e 出现 `c1/c2` 内部编号；其余为措辞/强候选表述/字段名等 warning。
  - 新调查阶段 `evidence_check` 仅 026orig 失败（旧为 pass；触发器为同区引用核对对 PIM 独立 c4 的误判，合成阶段无关）。
- 入口：
  - 本地审核工作台：`review/index.html`（相对图片路径 `review/assets/...`，覆盖 12 张；另见 `review/README.md`）
  - 对照报告：`analysis/report.md`、`analysis/summary.json`、`analysis/comparison.json`、`analysis/per_image_comparison.csv`
  - 新运行：`run12/{records.json,records.jsonl,traces/,run_meta.json,failures.json,prompt_deep.txt,system_prompt.json,synthesis_system_prompt.*}`
  - 配置/样本：`run_config.json`、`samples_12.json`
- 说明：`review/assets/originals/` 为原图副本；`review/assets/evidence/` 为独立 synthesis 实际输入专家证据图的本地显示副本（JPEG q88，最长边 1600），页面与图片使用相对路径随分支提交，未打包 ZIP。所有旧对照与原始运行 trace 保留在原目录，未修改。
