# §14.157 48GB GPU 批量推理优化与12图并发对照

分支：`codex/inference-acceleration`（在 §14.156 基础上继续，未合 main）；不合并其它实验分支、不改正式 main 鉴伪策略/提示词/专家配置/图像与证据内容/生成预算/调查裁决/独立 synthesis 逻辑；本轮仅 48GB 性能优化与12图对照，不做60/200/1000图正式评测、SFT、量化或合 main。

## 1. 代码改动（相对 §14.156）

- `mllm/inference_runtime.py`
  - `SharedBackend` 新增 `memory_profile=auto|legacy32|dynamic48`（auto：显存≥40GiB用 dynamic48，否则 legacy32 保持 §14.156 稳定配置不变）、`length_similarity_ratio`（默认2.0）、`expert_reserve_gb`、`preprocess_cache`。
  - 新增动态显存模型 `_estimate_batch_memory` / `_memory_budget` / `_batch_fits`（dynamic48）：计入含 padding 的 KV Cache（`B*(max_len+max_new_tokens)`）、prefill 与 padding 激活、视觉编码/像素、decode 激活、固定开销，按当前可用显存与安全余量（`max(2GiB,4%总显存)+expert_reserve`）及1.05安全系数判定；取消 deep 固定 `max_input>20000` 硬限制（仅保留于 legacy32）。长上下文显存允许时可合批。
  - `_select_batch_ex`（dynamic48）：同 `max_new_tokens` 内按输入长度排序并按 `length_similarity_ratio` 聚簇，优先最大可容纳相似簇，减少 padding 与长短请求等待；记录每个候选窗口尝试、估算/预算、deferred 原因（memory_limit/length_spread/max_batch/...）。
  - 协调线程：活跃会话感知 batch 等待（尾部长等待消除）；`perf_selection_14157/1` 选择日志；`perf_batch_14156/1` 扩展每批 input_tokens/padding/estimate/measured/error/selection_reason/deferred；`perf_call_14156/1` 增加 prompt/input_ids/pixel_values/image_grid/mm_token 哈希、图像指纹、preprocess cache 统计；OOM 无 traceback 回退保留。
  - `SessionExpertProxy` 记录 `wait_s`（共享锁等待）与 `total_wall_s=wait+execute`；真实专家实例/模型跨会话共享常驻复用。
  - `--preprocess-cache`：按 PIL 图像指纹（path+mtime_ns+size）缓存 Qwen3VLProcessor `_process_images` 单图输出并按图像顺序拼接，文本 tokenization/生成不变；已用 `scripts/verify_preprocess_cache_14157.py` 验证与原始 processor bit-exact。
- `scripts/run_perf_14156.py`：新增 `--memory-profile {auto,legacy32,dynamic48}`、`--length-similarity-ratio`、`--expert-reserve-gb`、`--preprocess-cache`；会话 enter/exit 登记用于活跃会话感知；run_meta 记录新配置。
- `scripts/analyze_accel_14157.py`：汇总48GB基线/优化实验、32GB对照、准确率/定位IoU、行为分类（总体标签/局部标签/bbox/专家顺序/专家次数/轮次/首工具/synthesis/首次raw文本分歧）、批决策/拒绝原因/显存估算误差、输入哈希一致性与重复运行验证；输出 `analysis/{summary.json,runs_summary.csv,batch_details.json,per_image_comparison.json/csv}`。
- `scripts/analyze_accel_14157_report.py`：生成 `analysis/report.md` 与推荐配置/200/1000图成本估算。
- `scripts/verify_preprocess_cache_14157.py`：验证预处理器缓存 bit-exact。
- 测试：`tests/test_inference_runtime_14156.py` 增加动态合批相似长度聚类/拒绝原因记录、显存估算含padding分量、预处理缓存拼接测试。

## 2. 12 图样本与专家缓存

- `samples_12.json` 与 §14.156 完全一致（五数据集/真实与生成/局部编辑/单双三专家路径）。
- 缓存命中口径：TruFor/PIM 复用既有 baseline60 cache；PROBE 复用 §14.156 真实落盘 `probe_cache.json`。
- 真实在线口径：`--real-experts` + 新空 `--cache-dir`，在线真实执行 PROBE/TruFor/PIM，记录等待/执行/峰值显存/吞吐。

## 3. 推荐实验运行命令

```bash
cd /root/autodl-tmp/innovation_project
export FORENSIC_ALLOW_GPU=1
NEW=sft_data/inference_acceleration_14157_20261220
OLD=sft_data/inference_acceleration_14156_20261220

# 48GB 串行基线（原版 main 路径）
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --probe-cache $OLD/expert_measurements/probe_cache.json \
  --out $NEW/baseline48/fast --mode fast --runtime baseline
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --probe-cache $OLD/expert_measurements/probe_cache.json \
  --out $NEW/baseline48/deep --mode deep --runtime baseline

# 优化后并发 2/4/6/8（fast/deep；缓存命中；deep c8 在本次探索中被主动停止，见 stopped_runs）
for c in 2 4 6 8; do
  for mode in fast deep; do
    python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
      --probe-cache $OLD/expert_measurements/probe_cache.json \
      --out $NEW/optimized/${mode}_c$c --mode $mode --runtime shared_batch \
      --concurrency $c --max-batch $c --batch-window-ms 500 \
      --memory-profile auto --length-similarity-ratio 2.0 \
      --memory-safe --image-cache --preprocess-cache --release-mode none \
      --arm opt48_${mode}_c$c
  done
done

# 真实在线专家（快判取 c6、深判取 c4，空cache目录；临时 cache 不提交）
mkdir -p /tmp/online_real_cache_14157/fast/trufor_raw /tmp/online_real_cache_14157/fast/pim_raw
mkdir -p /tmp/online_real_cache_14157/deep/trufor_raw /tmp/online_real_cache_14157/deep/pim_raw
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --out $NEW/optimized/fast_c6_real_experts --mode fast --runtime shared_batch \
  --concurrency 6 --max-batch 6 --batch-window-ms 500 \
  --memory-profile auto --length-similarity-ratio 2.0 --memory-safe \
  --image-cache --preprocess-cache --release-mode none --real-experts \
  --expert-reserve-gb 4.0 --cache-dir /tmp/online_real_cache_14157/fast \
  --arm opt48_fast_c6_real_experts
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --out $NEW/optimized/deep_c4_real_experts --mode deep --runtime shared_batch \
  --concurrency 4 --max-batch 4 --batch-window-ms 500 \
  --memory-profile auto --length-similarity-ratio 2.0 --memory-safe \
  --image-cache --preprocess-cache --release-mode none --real-experts \
  --expert-reserve-gb 4.0 --cache-dir /tmp/online_real_cache_14157/deep \
  --arm opt48_deep_c4_real_experts

# 重复验证（快判 c6 / 深判 c4，同12图再跑一次）
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --probe-cache $OLD/expert_measurements/probe_cache.json \
  --out $NEW/repro/fast_c6_r2 --mode fast --runtime shared_batch \
  --concurrency 6 --max-batch 6 --batch-window-ms 500 \
  --memory-profile auto --length-similarity-ratio 2.0 --memory-safe \
  --image-cache --preprocess-cache --release-mode none --arm opt48_fast_c6_r2
python scripts/run_perf_14156.py --samples $NEW/samples_12.json \
  --probe-cache $OLD/expert_measurements/probe_cache.json \
  --out $NEW/repro/deep_c4_r2 --mode deep --runtime shared_batch \
  --concurrency 4 --max-batch 4 --batch-window-ms 500 \
  --memory-profile auto --length-similarity-ratio 2.0 --memory-safe \
  --image-cache --preprocess-cache --release-mode none --arm opt48_deep_c4_r2

# 48GB fresh 专家计时（独立串行，非在线并发）
python scripts/benchmark_experts_14156.py --samples $NEW/samples_12.json \
  --out $NEW/expert_measurements --fresh

# 分析/报告
python scripts/verify_preprocess_cache_14157.py
python scripts/analyze_accel_14157.py
python scripts/analyze_accel_14157_report.py
```

## 4. 结果文件

- `baseline48/{fast,deep}/`：48GB 原版串行基线逐调用/批量/GPU采样/records/traces/run_meta。
- `optimized/`：48GB 动态批量并发运行（`fast_c2/c4/c6/c8`、`deep_c2/c4/c6`、`fast_c6_real_experts`、`deep_c4_real_experts`）。
- `repro/`：最佳配置重复运行（`fast_c6_r2`、`deep_c4_r2`）。
- `stopped_runs/deep_c8_stopped/`：深判 c8 探索被主动停止时的部分日志（无完整 records）。
- `expert_measurements/`：48GB 真实专家 fresh 测量（`expert_timings.json`、`probe_cache.json`、`run_meta.json`；大缓存 `fresh_cache` 不提交）。
- `analysis/`：`summary.json`、`runs_summary.csv`、`batch_details.json`、`per_image_comparison.json/csv`、`report.md`、`hardware_estimates.json`、`preprocess_cache_verification.json`。
- 真实在线专家临时 `online_real_cache/` 已清理、不提交，可由命令重现。

## 5. 结果与结论

完整表格与逐样本分析见 `analysis/report.md`；结构化汇总见 `analysis/summary.json`、`analysis/hardware_estimates.json`。关键结果：

- **48GB 环境**：RTX 4090 48GB（49140 MiB，SM128，CUDA12.4/PyTorch2.5.1+cu124/Transformers5.14.0，flash_attn/vllm未安装）；与 §14.156 完全相同12图、权重、缓存与生成参数。
- **48GB 原版串行基线**：fast 294.0s（23.27s/图，147.0图/h，decode 36.41 tok/s，峰值23.34GB，0失败）；deep 916.3s（75.30s/图，47.1图/h，decode 31.43 tok/s，峰值27.58GB，0失败）。相对32GB串行：fast 1.444x、deep 1.834x，但GPU数值路径导致raw 0/12一致（deep局部标签变化6/12等），故所有优化/行为对照以48GB同GPU基线为准。
- **fast 优化（相对48GB串行基线）**：c2 195.6s/1.50x，c4 176.6s/1.66x，**c6 167.7s/1.75x**（decode 57.70 tok/s=1.58x，平均batch 3.00，峰值36.77GB，输出token为基线的0.783，行为字段变化3/12、总体标签0、raw一致1/12），c8 167.9s/1.75x持平且峰值39.88GB（停止探索）。
- **deep 优化**：c2 984.5s/0.93x（token +22%），**c4 828.3s/1.11x**（decode 35.24 tok/s=1.12x，平均batch 1.94，峰值39.22GB，输出token 24417≈基线24520，行为字段变化7/12、总体正确11→10、局部正确9→7），c6 1136.8s/0.81x（token +40%、峰值41.32GB、出现memory_limit缩批）；deep c8 主动停止。
- **真实专家在线**：fast c6 217.6s（相对48基线1.35x；峰值37.29GB；专家执行53.61s、等锁112.68s、总wall166.28s；0失败），较缓存 c6 多约49.9s；deep c4 1048.8s（相对48基线0.87x，慢于串行；峰值38.77GB；专家执行128.44s、等锁123.98s、总wall252.42s；0失败），较缓存 c4 多约220.5s。专家常驻/共享可行，但共享锁串行化与4GB显存预留明显限制在线高并发。
- **可重复性**：fast c6 第二次167.3s（-0.2%），batch分组0变化、raw 12/12一致、行为0变化、配对输入hash 36/36一致；deep c4 第二次896.1s（+8.2%），合批顺序变化7/12、行为变化4/12（局部标签/bbox/顺序/次数/轮次，raw一致5/12），说明深判批量结果受合批时序影响不稳定。
- **输入一致性/预处理缓存**：所有优化run相对单样本基线首调 prompt/input_tokens/image_tokens 12/12一致、pixel hash 12/12存在且唯一、无跨样本碰撞/路径错误、同prompt匹配token不一致0；预处理缓存验证 bit-exact。
- **估算与吞吐目标**：相对48GB同GPU串行基线的优化增益（fast 1.75x、deep 1.11x）**未达到2–4x**；相对32GB串行总墙钟为fast 2.53x、deep 2.03x（含GPU换卡收益）。计算瓶颈与行为漂移表明值得继续评估vLLM/连续批处理/paged KV/prefix caching；正式采用批量配置前需完整60图行为回归（本轮不做）。
- **推荐配置**：快判批量 `fast_c6`（auto/dynamic48、length_similarity_ratio 2.0、window 500ms、memory-safe、image-cache、preprocess-cache、release none）；深判批量 `deep_c4`（同动态配置）；真实在线 fast c6/deep c4 + `--real-experts --expert-reserve-gb 4.0` + 空cache；单图交互式用原版 `--runtime baseline --release-mode per_sample`（行为参考）。
- **成本估算（估算，非新跑实测）**：200图七组(A–G) 689.4min（基线外推）/599.4min（优化外推），纯MLLM快19.0/10.8min、纯MLLM深24.5/22.2min；1000图七组3447.0/2997.1min，纯MLLM快95.0/54.2min、纯MLLM深122.6/110.9min。口径见 `analysis/report.md` §7 与 `hardware_estimates.json`（三专家取48GB fresh测量6.22s/图；固定双/三按历史值缩放；纯MLLM未实测）。
