## 8. 人工复核与因果分析（§14.160）

### 8.1 环境、启动与可复现性里程碑

- 正式系统环境未修改（Python 3.12.3 / torch 2.5.1+cu124 / transformers 5.14.0）；vLLM 独立安装于 `/root/autodl-tmp/vllm_env_14160`（vllm 0.13.0，torch 2.9.0+cu128，transformers 4.57.6，约11GB）。安装曾因数据盘临时空间不足中断，改用 root 分区 TMPDIR 续装成功，临时 wheel/目录已清理；`vllm/model_executor/models/qwen3_vl.py` 存在，`vllm serve --help=all` 确认支持 `--enable/--no-enable-prefix-caching`、`--max-num-seqs`、`--max-num-batched-tokens`、`--limit-mm-per-prompt`、`--mm-processor-cache-gb`、`--gpu-memory-utilization`、`--max-model-len`、`--generation-config`、`--enable-prompt-tokens-details` 等。
- vLLM 服务端使用本地快照目录 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`（与正式 Qwen3-VL-8B-Instruct `0c351dd0` 同一权重），避免 venv 中 transformers 4.57 以 repo id 访问 huggingface.co；`HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`、`VLLM_NO_USAGE_STATS=1`。
- CPU 对比验证：正式环境 transformers 5.14.0 与 vLLM venv transformers 4.57.6 对同一提示+原图生成完全相同的 `input_ids` SHA（`e408689480242faa`，长度9771，192个图像token，grid `[[1,24,32]]`）与 `pixel_values` SHA（`4051a4ab71b00d55`，shape `[768,1536]`，mean -0.367161，std 0.558656）。vLLM 服务端逐请求 `prompt_tokens` 与客户端本地 processor 完全一致（D组全部 68/75/79/77 次请求 match=True，0 false，0 unknown）。
- vLLM 服务启动约40–44s（模型加载3.4s/16.77GiB，torch.compile/捕获约25–33s）；本机 RTX4090（sm89）实际使用 FLASH_ATTN backend，Qwen3VLForConditionalGeneration。
- 统一服务参数（D组）：BF16，`--dtype bfloat16`，`temperature=0`/greedy（请求 top_p=1.0，服务端 `--generation-config vllm` 避免 HF generation_config 默认值覆盖；原模型 generation_config 的 temperature/top_p/top_k 不用于温度0贪心），`max_new_tokens=2048`（synthesis `max_tokens=1024`），`max_model_len=65536`，`max_num_batched_tokens=8192`，`limit-mm-per-prompt={"image":16}`，`mm_processor_cache_gb=4.0`，`gpu_memory_utilization=0.78`（真实在线专家运行降为0.70），`enable-prompt-tokens-details`；服务默认日志显示 block_size=16、prefix_caching_hash_algo=sha256。
- Smoke（`smoke/D_smoke_vllm_c1/`，最终带 prompt-token-details/generation-config vllm 的复测）：长多专家样本 `autosplice__51724__authentic`（3专家、基线6轮）+ 短样本 `autosplice__44747__edited`（4轮）。2/2、0失败，服务启动42.120s、服务墙钟77.203s、总墙钟119.323s，GPU峰值37,737MB；9次请求成功，prefix cache hits 68,320/98,940 tokens（69.05%），mm cache 15/23，preemptions 0；首次请求TTFT 4.57s（含冷启动/图编译预热），后续调用0.14–0.92s。长样本 vLLM 输出 Fake/Tampered、trufor/3轮（基线 Uncertain/Uncertain、trufor→pim→probe/6轮）；短样本 Fake/Tampered、probe→trufor/4轮（与基线同路径但文本不同），说明后端可用但数值轨迹敏感，因此按计划继续12图对照。
- 评测过程中发现 `max_model_len=40960` 会被并发数值漂移导致的合法更长轨迹拒绝（HTTP 400：`decoder prompt (length 42137) is longer than the maximum model length of 40960`）；模型原生 `text_config.max_position_embeddings=262144`，因此将 D 组统一提高到 `65536`（不改变提示/图像/token预算，只放开上下文上限；KV池仍为17.95GiB/130,720 tokens）。40960 的尝试（含1次400失败与重跑）保留在 `attempts/`，最终报告只使用统一65536的12/12完整组。

### 8.2 瓶颈与精确 token 复用结论

- A组（§14.157 原始串行，墙钟916.274s）精确重建60次调查调用（共975,135 tokens，均值16,252 tokens，最大35,131；processor 校验0错误）：相邻 safe prefix 复用677,835 tokens（69.51%；排除12冷启动80.03%）；total safe prefix与naive LCP相同（未遇图像半块）。跨会话首调公共安全系统前缀9,535 tokens；naive LCP 9,631因错误跨过不同图像但同image placeholder id的边界，不能直接复用。
- 图像附件139次、唯一图62张（77次冗余=55.4%）；图像token总数129,460，其中前缀内可复用66,643、新后缀62,817。视觉编码合计15.43s（1.68%墙钟），processor 12.01s（1.31%）。
- 墙钟分解：调查decode 702.37s+调查TTFT/prefill 83.47s+独立synthesis阶段92.99s（decode77.86s+prefill13.03s）+控制器/专家残差26.54s；总decode 780.23s（85.15%）、总prefill/TTFT96.50s（10.53%）、synthesis阶段10.15%。单流即使消除全部prefill理论加速上限仅1.118×；消除91.33%文本重复估算下也仅1.106×。因此加速核心必须是多会话decode并行/连续批处理，前缀缓存用于削减prefill/TTFT和显存重复视觉KV（可观测但不是主加速来源）。
- 旧“91.33%重复前缀”是估算口径错误继承：synthesis 72次调用的一次性计数把调查prev计算进去（synthesis repeat_est 289,244 > 其实际输入116,380），不能代表可安全复用的token比例；调查实际token前缀命中率69.51%（非首调80.03%）。

### 8.3 C组（Transformers 前缀缓存单流）复核

- 实现 `mllm/prefix_cache.py`：严格校验input_ids公共前缀、image block起止/grid_thw/pixel_values slice `torch.equal`，不允许跨过变化的图像或切半图像；suffix forward显式传位置编码/完整attention_mask，DynamicCache裁剪；每会话独立缓存；KV估算约144KiB/token（36层、8 KV头、128 head_dim、FP16/BF16 K+V）。
- C组12/12成功0失败，wall 1007.254s（0.91× A，慢9.9%），72次调用复用740,345/1,155,508 tokens（64.07%；非首调72.06%），重算415,163，新视觉块126，裁剪322,256 tokens，KV估算峰值6.522GB；视觉编码调用49次/10.43s（基线A 15.43s，C有缓存内已编码块不重编码）；总输入1,155,508 tokens、输出28,862（A 24,520），1次截断2048，1次格式重试，0失败；平均TTFT 1.44s（A 1.34s），decode均值35.95 tok/s。
- 行为：C整体总体10/12（A 11/12），局部9/12（同A），bbox IoU0.6184（同A），但局部FP2/8（SDV5、autosplice51724）vs A 0/8；总体改判2：Adobe Fake→Uncertain（correct→abstain）、autosplice51724 Uncertain→Fake（abstain→error）；局部改判5。所有首调输入哈希/证据与A完全一致，PIM额外调用为模型路径变化；失败在于数值路径差异（SDPA前缀K/V重新计算与缓存路径对齐差异，BF16下会改变greedy token；此前调试显示全量vs缓存suffix logits最大差约1.31），不是token/图像/位置编码错误。C说明：单流只做前缀缓存无法带来2–4×吞吐，且数值漂移会造成行为变化；不能把“缓存复用正确性”与“后端数值等价性”混为一谈。

### 8.4 D组（vLLM 连续批处理）复核与逐图因果

- 所有D组输入协议与证据无差异：首调prompt文本SHA、input_tokens、image_tokens、附图数、input_ids/pixel_values/image_grid_thw/mm_token_type_ids SHA 全部12/12与A一致；vLLM服务端prompt_tokens逐调用完全等于本地processor；12/12可比样本的同工具证据值（support/raw_metric）0不一致。差异只在模型自主调用集合（额外PIM/省略PROBE）和模型输出文本/轨迹。
- 关键样本逐一核对（A vs C/D；证据值见 trace）：
  - `genimage__Real__3aac7d1b...`（真Real/Not tampered）：probe=Real 0.001505、trufor=Uncertain 0.486399 在所有组完全相同。A/C/c4off/c4on/c6/real 得 Real/Not tampered；D c2 因额外调PIM且结案文字不同得 Real/Uncertain（局部correct→abstain）。不是缓存错误。
  - `genimage__SD15__836_sdv5_00039__q95`（真Fake/Not tampered）：probe=AI-generated 0.99997、trufor=Uncertain 0.111649 全部一致。A/c2/c4off Fake/Not tampered；C Fake/Tampered（局部correct→error）；D c4on Fake/Uncertain（局部correct→abstain）；D real/c6 Fake/Tampered（局部FP，且c6见bbox候选c1 [219,486,301,713]）；各组总体 verdict 均为 Fake，局部标签存在差异（C/real/c6 的局部 Tampered 为FP）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`（真Real/Not tampered）：probe=Real 0.000425、trufor=Uncertain 0.015751 全部一致。A局部Uncertain、B错误Fake/Tampered；C及所有D均纠正为Real/Not tampered（局部abstain→correct），B的误差来自Transformers并发批量数值路径。
  - `mnw__Fake__Adobe_Firefly_v4...`（真Fake/Not tampered）：probe=AI-generated 0.710623、trufor=Uncertain 0.140542 公共一致。A Fake/Not tampered；C Uncertain/Uncertain（整体abstain；多调PIM）；D c2 Fake/Tampered（PIM后局部FP）；D c4off Fake/Not tampered；D c4on Fake/Uncertain（局部abstain）；D real Fake/Uncertain（多调PIM，局部abstain）；D c6 Fake/Not tampered但发生2次截断、7轮、263.6s长尾（轨迹漂移使c4/c6墙钟受此样本拖累）。该样本也是c6/旧c4 40960 HTTP400的来源（长轨迹prompt42137）。
  - `autosplice__51724__authentic`（真Real/Not tampered；基线A Uncertain/Uncertain，严格总体算错）：证据 trufor=Uncertain 0.238065、probe=Real 0.41837、pim=Uncertain。A Uncertain/Uncertain（abstain→严格错）；C Fake/Tampered（abstain→error，且只调trufor）；D c2/c4off/c4on/c6 Uncertain/Uncertain（路径不同但总体仍严格错）；D real Fake/Tampered（局部/总体FP错误，只调trufor，evidence_check报告引用未执行PIM的假设结果失败）。说明同一输入在并发vLLM不同运行会走向不同标签，且C的Fake/Tampered不是缓存复用内容错误（首调输入/证据一致）。
  - `autosplice__44747__edited`（真Fake/Tampered）：证据probe=AI-generated 0.960379、trufor=Uncertain 0.997311。A/C/c2/c4on/c6/real Fake/Tampered（C/c6各有1次截断2048但最终正确，bbox相同）；D c4off Fake/Uncertain且丢bbox（局部correct→abstain，直接拉低c4off IoU）。
  - `eb_gen_026_bird__edited`（真Fake/Tampered）：证据probe=AI-generated 0.984098、trufor=Uncertain 0.377142。A/C Fake/Tampered并有bbox [63,0,1000,823]；D c2 Fake/Uncertain（无bbox）、D c4off/c4on Fake/Not tampered（局部漏检、无bbox）、D real/c6 Fake/Tampered且保留同bbox。该项是c4on局部TP3而非4、bbox IoU下降的主因。
  - `eb_gen_026_bird__original`（真Fake/Not tampered）：A/ B局部Uncertain；D组多改Not tampered（正确消歧），c4on额外调PIM（7轮）但总体Fake正确。
  - `columbia_sub_11_edited`（真Fake/Tampered）：A调probe→trufor，D各配置均只调trufor、2轮但结论Fake/Tampered、bbox完全一致；证据trufor相同（probe在A存在、D省略）；属于模型路径简化，非证据值差异。
  - 其余 `eb_gen_045_original`、`columbia_sub_19`、`eb_gen_016_edited` 总体/局部基本保持正确；D c2在eb045局部变Uncertain（correct→abstain），D c4off在eb016总体/局部仍正确但1次截断；输入/证据值一致。
- 汇总：A总体11/12、局部9/12、bbox .6184、mask .4936；C 10/9/.6184；B 10/7/.4759（复用§14.157）；D c2 11/7/.4759；D c4off 11/9/.2745（丢失两个真编辑bbox）；D c4on 11/8/.4759；D c4real 11/9/.6184；D c6 11/10/.6184（局部最优但1个未编辑FP SDV5、且轨迹/截断变长）。总体11/12的组仍把autosplice51724 Real判为Uncertain或Fake（严格口径计错），因此“总体正确相同”不代表逐图完全一致。
- vLLM greedy 非确定性：跨5个最终D配置（c2/c4off/c4on/c4real/c6on，temperature=0、同输入/证据/缓存口径），11/12样本出现至少一个行为字段变化：局部标签7、调用顺序5、轮次9、调用数5、bbox文本/坐标7（仅坐标变化5）、截断5、总体标签1。相同并发4的c4on与c4real（仅专家缓存/显存util不同）也出现局部/顺序差异（例如SDV5、autosplice51724等），说明连续批处理组批形状、prefix cache块由哪个请求填充以及FLASH_ATTN/SDPA数值差异会让极少token argmax翻转并沿协议放大；这不是prompt/图像/证据协议差异（首调哈希与证据值全一致），但意味着**正式策略若切换vLLM，必须把数值非确定性当作行为变化纳入回归**，不能只按单次12图判定。
- vLLM evidence_check失败（共6个样本-组：c2 Adobe、c2 columbia_sub19；c4off columbia_sub19；real autosplice51724；c6 Adobe、c6 columbia_sub19）：全部是模型结案文字引用瑕疵（TruFor候选reliability误归候选、把证据数值0.53/0.35%写成规则阈值、提及未执行的PIM假设结果），不是专家测量/工具输入/证据链值变化；所有组synthesis_status=completed 12/12、synthesis_check=pass 12/12、冻结字段保持12/12、证据链保持12/12、verdict_validation_failed=0、预算耗尽0、推理失败0。Protocol/format重试与截断主要出现在c2/c4off/c6与C（c4on/real为0），进一步体现模型轨迹漂移。

### 8.5 性能与资源复核

- 总墙钟/服务墙钟（A=916.274s）：B 828.341s（1.11×）；C 1007.254s（0.91×）；D c2 507.283/463.146s（1.81×/1.98×）；D c4off 513.758/469.644s（1.78×/1.95×）；D c4on 301.954/257.819s（**3.03×/3.55×**）；D c4real 364.564/322.439s（2.51×/2.84×）；D c6on 327.811/285.708s（2.80×/3.21×）。图/h(总墙钟)：A47.1，C42.9，c2 85.2，c4off84.1，c4on143.1，c4real118.5，c6on131.8；摊销s/图：c4on 25.16s（A76.36s）。
- Prefix Cache独立收益（同vLLM后端同并发4）：c4on vs c4off：命中72.73%（服务端769,200/1,057,587 tokens；首调跨会话复用104,720，非首调71.49%），prefill总和57.6s vs181.5s，服务端prefill速度18,349 vs6,875 tok/s，client TTFT均值1.33 vs2.77s（P95 5.04 vs6.56s），KV峰值56.7% vs80.6%，墙钟257.8 vs469.6s（1.82×）；但c4off轨迹更长（63轮/3截断/4重试/79请求 vs c4on 56轮/0截断/0重试/68请求），故墙钟差含轨迹差异，TTFT/prefill时间是更纯粹的缓存收益证据。Vllm首调跨会话复用（104,720 tokens）来自共享9,535 token系统前缀；mm_processor cache击中率约70–77%（如c4on 144/196）。
- 显存/KV：0.78 util时模型16.77GiB+KV17.95GiB（130,720 tokens），其余框架/图捕获约1–2GiB；运行峰值NVIDIA显存39.2–39.3GB。KV周期性日志峰值：c2 40.3%、c4on 56.7%、c6on 56.2%、c4off 80.6%（等待峰2）；运行并发最大分别2/4/6，等待在c2/c4on/c6均0；抢占0。真实在线专家运行降至0.70 util：KV14.16GiB/103,120 tokens，峰值KV使用73.6%、运行并发最大4、等待峰1–2（服务端queue均值0.108s），NVIDIA显存峰值**48,748MB**（仅比49,140MB总显存余约392MB），平均35,951MB，GPU util均值76.0%。真实专家23次调用全部cached=False（probe10/trufor12/pim1），专家累计耗时130.59s、锁等待106.37s；证明推理服务与全部真实专家可在48GB共存，但0.70仍需进一步降低/util余量或串行专家化以留安全边界，生产不宜按0.78直接跑真实专家。
- 200/1000图线性估算（总墙钟摊销，未实测）：c4on 200图≈83.9分钟/1.40h、1000图≈419.4分钟/6.99h；c6on 200≈91.1分钟/7.59h；c4real 200≈101.3分钟/8.44h；c4off 200≈142.7分钟/11.89h；A 200≈254.5分钟/21.2h、1000≈1273分钟/21.2h；C 200≈279.8分钟、1000≈23.3h。大规模下服务启动（40–44s）被摊薄，更接近服务墙钟口径；真实专家在线耗时与长尾会主导方差。

### 8.6 结论与建议/限制

- 最佳速度配置：`D_vllm_c4_pc_on`（并发4+Prefix Cache开，max_model_len65536，gpu util0.78，BF16/greedy）达到同卡原始串行的约3.03×总墙钟/3.55×服务墙钟，143图/h；但12图局部指标较A下降（局部正确8 vs9、bbox IoU .4759 vs .6184），且存在并发greedy轨迹非确定性。
- 质量更稳的候选：`D_vllm_c6_pc_on`局部10/12、bbox IoU .6184，但总墙钟285.7s（2.80×）且Adobe长尾263.6s；`D_vllm_c4_pc_on_real_experts`局部9/12、bbox .6184、总墙钟364.6s（2.51×）、显存峰值48.7GB，适合做在线专家共存验证而非当前速度首选。
- 建议进入**原60图完整行为回归**（先不改main/正式默认配置）：候选 c4on 为主，c6on/real c4 作质量与内存对照；固定max_model_len65536、同缓存口径，逐图审查标签/局部/bbox/调用路径/evidence_check/synthesis一致性，并至少重复一次并发运行以量化非确定性。60图通过前不建议把vLLM设为正式深判默认，也不建议直接扩大到200/1000图或合并到main。
- 限制：12图样本量小；每组主要单次运行（失败/旧尝试保留attempts）；vLLM服务端未暴露逐请求视觉编码耗时，只能用mm cache/vision-attach与客户端processor时间补充；VLLM prefix cache与连续批处理在48GB上对长上下文/并发组合敏感（显存/KV约130k tokens，真实专家需更低util）；当前仅完成12图阶段，按用户要求停止等待确认。
