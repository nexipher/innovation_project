# §14.198 当前进度

- 更新时间：2026-12-24T21:57:01+08:00
- 分支：`codex/trufor-evidence-adoption` @ `5e81ccbe1e`
- 正式基线：`baseline-14.196` = `e2ee3d4f81`（main `e2ee3d4f81` 未变）
- 当前阶段：Stage 0 完成（基线、数据、输入 SHA、复用审计、配置、进度文件）
- 数据：原60 = 60（24 Real / 36 Fake；18 局部编辑 / 42 未编辑）；跨域80 = 80（有效标签76：46 编辑 / 30 未编辑；CORD 4 观察）；合并有效标签 136
- 复用审计：560 个位置 = 复用 **224** + 新运行 **336**（A0 新112、A1 新112、B0 新0、B1 新112）
- 历史复用：§14.197 原16+跨域12 四组 112 条 + §14.192 A1-Fix60 remaining44 44 条（B0） + §14.193 B1_A1Fix 跨域 remaining68 68 条（B0）
- 复用核验：提示 hash/初始请求/模型与 vLLM/快判 profile/缓存/输入 SHA/上下文审计全部通过；hotfix2 离线回放 A1Fix60 remaining44 changed=0、pilot50 prehotfix remaining changed=0、1002 采用 post-hotfix 重跑、eval30 c5f20 实跑即 post-hotfix；§14.197 fresh B0 28 条与历史 B0 对应 28 条 10 字段+首轮原文 0 差异
- 预计新运行耗时：约 135.8 分钟（范围 110–165 分钟）；预计新增磁盘：原始输出约 520MB，分析/工作台约 100–200MB；当前剩余磁盘 29.2GB
- 下一阶段：Stage 1 原60 remaining44 快判 A0/A1（88 个新会话）
- 异常：无
