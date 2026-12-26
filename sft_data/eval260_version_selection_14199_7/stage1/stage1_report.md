# §14.199.7 Stage 1 三专家共享缓存报告

- 数据：`/root/autodl-tmp/innovation_project/dataset/eval260_standardized` 260 张标准化图片（不再次缩放/转码；全部文件 SHA-256 与尺寸已核对 truth）。
- 共享缓存目录：`/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/eval260_version_selection_14199_7/expert_cache`；PROBE 缓存：`/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/eval260_version_selection_14199_7/expert_measurements/probe_cache.json`。
- 四组（A1/A3/B0B2，后者复用给 B0/B2）使用同一份缓存；模型自主调用工具，证据仅在真实调用后投递；未调用不注入。

## 1. 缓存有效性核对

| 专家 | 记录数 | 有效260 | 缓存键/文件校验 | 专家版本/权重 | 预处理/配方 |
|---|---:|---|---|---|---|
| PROBE | 260 | True | probe_cache 260键，分数与记录一致；权重 sha256 `c8caa9bad54c029e...` | PROBE-DINOv2 | 见 metadata.preprocess（336 pad/tile/sigmoid） |
| TruFor | 260 | True | 260/260 cache_key(解码像素+权重+配方) 与 result.npz/meta.json 存在可读；强候选 63 | `ac1d90e329a72e0d...` / `trufor-v1` | 标准化图原样输入，专家内部配方；未二次缩放/转码文件 |
| PIM | 260 | True | 260/260 cache_key 与 map.npz 存在可读；高响应当前 247，强候选 45 | `ee57e86d542f8555...` / `pim-v1` | 标准化图原样输入；PIM 仅 map，无图级分数/可靠性 |

- 校验错误数：**0**；`all_ok=true`。缓存文件使用实际标准化图片解码像素计算专家 cache_key（同时核对文件 SHA-256 与 truth），专家权重/配方版本记录于 `cache_validation.json`。

## 2. 预计算耗时（单独记录，不计入模型推理耗时）

| 专家 | 预计算墙钟(s) | 峰值显存(MB) | 备注 |
|---|---:|---:|---|
| PROBE | 72.846 | 2693 | 260 张预计算；与模型推理分开记账 |
| TruFor | 186.656 | 7927 | 260 张预计算；与模型推理分开记账 |
| PIM | 60.095 | 1681 | 260 张预计算；与模型推理分开记账 |
| **合计** | **319.597** | — | 三个独立进程顺序执行，合计约 5.3 分钟 |

- 缓存磁盘占用：`1.99 GiB`；专家可视化图（本地供工作台）`240.4 MiB`。
- 逻辑调用次数/缓存命中：在 Stage 2–5 真实会话记录中按实际 expert call 统计（`expert_timings.cached` 应为 True；任何缓存未命中或专家错误将如实记录并报告）。

## 3. 结论

Stage 1 通过：260 图 PROBE/TruFor/PIM 共享缓存完整、按标准化图片+专家版本+配方校验一致，可供 A1/A3/B0B2 真实运行共用。
