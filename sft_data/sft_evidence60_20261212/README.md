# §14.126 训练数据候选（SFT evidence / review / close）

**状态：候选数据与审核工作台，未训练。** 详细报告见 `report.md`；审核入口
`review/index.html`（无需服务器，图片使用相对路径）。

## 目录

| 路径 | 内容 |
|---|---|
| `pool_manifest.json` | 115 张 dev 候选池（50 forged / 25 authentic / 25 GenImage Fake / 15 Real） |
| `exclusion_audit.json` | 排除的评测 source id / 路径清单与零交集核对 |
| `selected.json` | 最终 60 个独立源图及真实专家测量摘要 |
| `plans.json` | 每条轨迹的教师计划：场景、首调、序列、目标、区域与审核重点 |
| `evidence/measurements.json` | 115 张候选池的真实 PROBE/TruFor/PIM 测量、候选区域和 artifact 路径 |
| `evidence_reuse/measurements.json` | 6 条旧候选复用的真实测量 |
| `trajectories/records.json` | 60 条完成轨迹的标签、调用、证据、区域与来源 |
| `trajectories/traces/` | 真实 runtime 多轮 trace（系统提示、工具图片、证据 token、控制器反馈） |
| `trajectories/dry_run.json/.md` | processor dry-run、序列长度、图片数和逐轮监督统计 |
| `trajectories/prompt_deep.txt` | §14.115 系统提示原文（15,545 chars，`b261f28f526fad42`） |
| `review/index.html` | 人工审核工作台（60 条，筛选/状态/备注/导入导出） |
| `PROVENANCE.json` | 构建时代码 HEAD、脚本哈希、输入/输出哈希 |

## 快速检查

```bash
pytest -q tests/test_sft_evidence60.py
python - <<'PY'
import json
d=json.load(open('sft_data/sft_evidence60_20261212/trajectories/records.json'))
print(len(d), d[0]['verdict'], d[0]['local_manipulation'])
PY
```

不要在本目录运行训练；训练配置与评测方案见 `report.md` §11，需人工审核确认。
