# 首轮调用 SFT 小试候选

方案与审核说明见 `report.md`；已按审核后配置训练 9×2，adapter 在 `train_9x2/adapter/`（权重文件不入库）。

- `manifest.json`：9 条候选的来源、类别、可见线索、首调工具、离线 mask 核对信息。
- `candidate_scripts.json`：脚本化首轮 planning + call + 收束（fast schema）。
- `records.json` / `per_sample.csv`：真实 PROBE/TruFor 执行后的逐条结果。
- `traces/`：真实控制器 trace；首轮 assistant 含 planning 与首调，工具返回后才有分数/图。
- `dry_run.json`：12k 口径的 tokenization/loss-mask 检查。
- `trainer_dry_run.json`：官方训练器 `--request-mode fast --max-length 12000` 的 dry-run。
- `training_list.csv` / `selection.json` / `training_config.json`：训练清单与配置。
- `train_9x2/`：9 条 × 2 epoch 的 LoRA 训练结果；`adapter_model.safetensors` 超 100 MB，已加入 .gitignore。
- `report.md`：候选清单、代表轨迹、loss 说明、原 10 对的后续比较方案。

来源均为既有 train-split SFT 候选池；与 200 dev、30 图验证、盲评 10 对、43680/42724
不重叠；EditBench 为独立评测集，未使用。FIRST LOOK 关闭。
