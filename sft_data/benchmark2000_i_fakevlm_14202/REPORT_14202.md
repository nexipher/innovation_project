# §14.202 I 组 FakeVLM 外部可解释鉴伪模型 2000 图正式对照报告

- 生成时间：2026-12-29T20:12:52+08:00
- 分支：`codex/benchmark2000-inventory`；正式 Base `ff2f5370` 未修改；main `a6138164` 未修改；不合并 main；不改 A–H 结果/工作台；不运行 FakeShield；不做 SFT。
- 本报告全部指标由冻结输入/官方配置/自动脚本生成，真值仅在推理后离线按 sample_id 关联；未人工改标签、未重试择优。

## 1. 官方模型、代码与配置核验

- 官方仓库：https://github.com/opendatalab/FakeVLM（GitHub API tree sha `fdcdcf111ecaff13ded65e32ce34d04cf876bc6f`）；核对文件包含 `scripts/eval.sh`、`scripts/eval.py`、loader/dataset 等，逐文件 SHA256 见 `config/official_repo_hashes.json`。
- 官方 `scripts/eval.sh`：`--val_batch_size 16 --workers 16`；`scripts/eval.py`：`AutoProcessor.from_pretrained("llava-hf/llava-1.5-7b-hf", revision='a272c74')`、`Image.open(img_path)`、`padding='max_length', max_length=1024, truncation=True`、`LlavaForConditionalGeneration` BF16 `low_cpu_mem_usage=True` `use_flash_attention_2=True`、`model.generate(**inputs, max_new_tokens=256)`、`decode(...).split('?')[-1]` 后按第一/第二句子串 `'real'`/`'fake'` 判定；官方随机猜测兜底已按要求移除，统一记 `UNPARSEABLE`。
- FakeClue 官方 `data_json/test.json`（dataset revision `f191249424986bded7e1d62fa7cab3a0c01d927f`）：SHA256 `d6a698b2cbcd015494070739fe9072733b2e21624804f08dc54f4fea56a5fbd8`（校验=True），5000 条，全部单轮 human→gpt，第一轮 user 问题逐字为 `<image>Does the image looks real/fake?`（True），类别分布 {'deepfake': 1168, 'satellite': 875, 'doc': 576, 'human': 403, 'animal': 749, 'object': 867, 'scene': 362}，labels {'0': 3192, '1': 1808}。
- 模型/处理器：`lingcco/fakeVLM` revision `dce9e88df7d1053e72af197c1bd3c61c94089e96`；processor `llava-hf/llava-1.5-7b-hf` revision `a272c74b2481d8aff3aa6fc2c4bf891fe57334fb`；本地 model/processor 全部文件 SHA256 见 `config/model_processor_file_hashes.json`，模型分片共 13 文件；轻量配置快照在 `config/snapshots/`。
- 隔离环境：`/root/autodl-tmp/external_eval/fakevlm/env/bin/python`；torch `2.5.1+cu124`，transformers `5.14.0`，flash_attn `2.7.4.post1`（`/root/autodl-tmp/external_eval/fakevlm/env/lib/python3.12/site-packages/flash_attn/__init__.py`）。
- 官方问题（逐字，无 system/chat template/额外解释或格式约束）：`<image>Does the image looks real/fake?`，sha16=`16432b78fef38ef6`，sha256=`16432b78fef38ef6523c81225cc857a7041fd76fbaec7688b97d9c413b0511f0`。
- FlashAttention-2 实际生效验证（合成灰图 preflight，非正式样本）：fa2_ok=True；`model.config._attn_implementation=flash_attention_2`；LM attn=`flash_attention_2`；torch 实际触发 `flash_attention_forward` 次数=56；logits finite=True；BF16 参数 dtype=`torch.bfloat16`；负载信息 missing/unexpected/mismatched keys 均为 0。
- 官方配置落地说明：transformers 5.14 移除 `use_flash_attention_2` 关键字，使用等价 `attn_implementation='flash_attention_2'` 并验证真实 FA2 调用；本地 processor 加载按先前成功 `official_padded` 路径显式设置 `patch_size=14 / vision_feature_select_strategy=default / num_additional_image_tokens=1`（本地 processor 元数据已校验等同官方 revision `a272c74`），逐图输入确认 image tokens=576、padding=max_length/1024、prompt nonpad tokens=586。
- 推理配置：BF16、`low_cpu_mem_usage=True`、`padding='max_length'`、`max_length=1024`、`truncation=True`、`max_new_tokens=256`、模型自带 `generation_config`（无 do_sample；greedy）、`val_batch_size=16`、`workers=16`、`shuffle=False`、`pin_memory=True`；每个冻结 20 图批次按 16+4 两段推理；每图仅 1 图 + 官方问题，单次生成。generation_config={'max_length': None, 'max_new_tokens': None, 'min_length': None, 'min_new_tokens': None, 'early_stopping': None, 'max_time': None, 'stop_strings': None, 'do_sample': None, 'num_beams': None, 'use_mtp': None, 'use_cache': None, 'cache_implementation': None, 'cache_config': None, 'max_cache_len': None, 'temperature': None, 'top_k': None, 'top_p': None, 'min_p': None, 'top_h': None, 'typical_p': None, 'epsilon_cutoff': None, 'eta_cutoff': None, 'repetition_penalty': None, 'encoder_repetition_penalty': None, 'length_penalty': None, 'no_repeat_ngram_size': None, 'bad_words_ids': None, 'renormalize_logits': None, 'forced_bos_token_id': None, 'forced_eos_token_id': None, 'remove_invalid_values': None, 'exponential_decay_length_penalty': None, 'suppress_tokens': None, 'begin_suppress_tokens': None, 'sequence_bias': None, 'token_healing': None, 'guidance_scale': None, 'watermarking_config': None, 'num_return_sequences': None, 'output_attentions': None, 'output_hidden_states': None, 'output_scores': None, 'output_logits': None, 'return_dict_in_generate': None, 'pad_token_id': 32001, 'bos_token_id': 1, 'eos_token_id': 2, 'encoder_no_repeat_ngram_size': None, 'decoder_start_token_id': None, 'is_assistant': None, 'num_assistant_tokens': None, 'num_assistant_tokens_schedule': None, 'assistant_confidence_threshold': None, 'prompt_lookup_num_tokens': None, 'max_matching_ngram_size': None, 'assistant_early_exit': None, 'assistant_lookbehind': None, 'target_lookbehind': None, 'assistant_ensemble_weight': None, 'compile_config': None, 'disable_compile': None, 'continuous_batching_config': None, 'low_memory': None, 'penalty_alpha': None, 'dola_layers': None, 'diversity_penalty': None, 'num_beam_groups': None, 'constraints': None, 'force_words_ids': None, 'prefill_chunk_size': None, '_from_model_config': True, 'transformers_version': '5.14.0'}。
- 数据冻结核验：`inputs.json`/`truth.json`/`candidate_manifest.csv` SHA256 全部一致，2000 图 SHA/100 批×20/顺序/配额(R800/G400/T650/E150；Real800/Fake1200)全部通过；A–G 与 H sample_id 2000 对齐；inputs 字段仅 `sample_id,image,batch,order`；所有图像已验证 RGB。prepare_ok=True。

## 2. 阶段验证与正式运行

- Stage1 batch001 工程验证：**PASS**（errors=0，warnings=0）。20/20 记录；16+4 段结构；逐行独立 CPU 重预处理 pixel_values/input_ids/attention_mask 哈希全一致（图像-输出对应）；匿名/无 truth/无额外上下文；解析复算一致；UNPARSEABLE 无随机兜底；断点续跑 records 字节不变。报告见 `stage_reports/batch001_validation_i.md`，JSON 见 `analysis/batch001_validation_i.json`。
- Stage2 正式运行：batch001 保留并自动完成 batch002–100；**100/100 批、2000/2000 记录、推理失败=0、失败列表=0**；每批 16+4、每图 attempts=1；逐批 records/traces/run_meta/batch_done 原子落盘；每 10 批进度快照+本地提交+推送；运行日志与进度见 `logs/`、`progress.jsonl`、`progress.txt`、`progress.html`、`analysis/progress_snapshots/`。
- 成本/资源汇总：batch wall 合计 3118s、均值 31.18s/批；单图生成摊销均值 1.5132s、中位 1.4705s、P90 2.1774s、P95 2.5494s；batch wall 摊到单图 1.559s；吞吐 2309.17 图/h；prompt nonpad tokens 均值 586（padded 均值 1024）；输出文本 token 均值 79.11（含 EOS 均值 79.96）；torch 峰值 alloc 23.54GB / reserved 26.5GB；nvidia-smi 峰值 27613MB。
- 磁盘保护：每批启动前检查 `/root/autodl-tmp` 可用空间 ≥8GiB、GPU 可用、cgroup 无新增 oom_kill；全程未触发暂停；未触碰 `/root/autodl-tmp/external_eval/fakeshield`。

## 3. I 组 FakeVLM 2000 图正式结果

- 正式分母 2000（R=Real, G/T/E=Fake；FakeVLM 仅图像级，不赋局部标签/定位，局部指标 N/A）。
- **总体 Acc=0.6035，Macro-F1=0.602，BalancedAcc=0.6159；Real P/R/F1=0.5032/0.6775/0.5775，Fake P/R/F1=0.7205/0.5542/0.6265；RealFP=258（truth Real 预测 Fake），FakeFN=535（truth Fake 预测 Real），FakeRecall=0.5542，弃权=0（FakeVLM无Uncertain选项），SF(含UNPARSEABLE)=0，coverage=1，valid-answer Acc=0.6035。**
- 解析/分类细节：official_label 分布={'Fake': 923, 'Real': 1077}；official_rule 分布={'first_sentence_fake': 923, 'first_sentence_real': 1077}；formal_accepted=2000/2000；UNPARSEABLE=0；推理失败=0（计入正式分母，不当作预测 Real/Fake；cf. system_failure=0）。
- 输出形态（分别统计）：正常分类+解释=1196；仅标签=804；UNPARSEABLE=0；推理失败=0；解释率(全体)=0.598 / (accepted内)=0.598；异常字符=1300（码点分布 {'U+042A': 1299, 'U+00F3': 3}）；重复=68；达到256 token上限=317。
- 解析灵敏度分析（独立整词匹配、仅生成文本）：sens Acc=0.6035，Macro-F1=0.602，Real P/R=0.5032/0.6775，Fake P/R=0.7205/0.5542，UNPARSEABLE=0；官方×灵敏度混淆={'Fake->Fake': 923, 'Real->Real': 1077}；解析分歧=0，全部原文保留于 `analysis/i_parse_disagreements.csv/jsonl`。

### 3.1 I 组分层结果（生成 / 传统篡改 / 人脸编辑 / 文档编辑 / 生成局部编辑等）

**按真值组（R 真实 / G 整图生成 / T 局部篡改(传统+人脸+文档+修复) / E 生成局部编辑专项）：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| R | 800 | 0.6775 | 0.8077 | 0.6775 | N/A | 258 | 0 | 1 |
| G | 400 | 0.91 | 0.9529 | N/A | 0.91 | 0 | 0 | 1 |
| T | 650 | 0.2569 | 0.4088 | N/A | 0.2569 | 0 | 0 | 1 |
| E | 150 | 0.8933 | 0.9437 | N/A | 0.8933 | 0 | 0 | 1 |

**按模块（M1 整图生成与配对真实 / M2 局部篡改与配对真实 / M3 跨组补齐）：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| M1_whole_400 | 400 | 0.695 | 0.6847 | 0.515 | 0.875 | 97 | 0 | 1 |
| M2_local_600 | 600 | 0.48 | 0.4536 | 0.84 | 0.2229 | 40 | 0 | 1 |
| M3_cross_1000 | 1000 | 0.641 | 0.6285 | 0.6543 | 0.6338 | 121 | 0 | 1 |

**按内容类别：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| activity_sports_news_complex | 335 | 0.6597 | 0.6437 | 0.8152 | 0.6008 | 17 | 0 | 1 |
| architecture_city_transport | 336 | 0.5357 | 0.5357 | 0.5687 | 0.5057 | 69 | 0 | 1 |
| document_text | 218 | 0.4725 | 0.4099 | 0.9667 | 0.125 | 3 | 0 | 1 |
| nature_animals_plants | 332 | 0.6235 | 0.6228 | 0.6271 | 0.6194 | 66 | 0 | 1 |
| person_face | 468 | 0.6453 | 0.6254 | 0.6025 | 0.6678 | 64 | 0 | 1 |
| products_food_indoor | 311 | 0.6238 | 0.6198 | 0.675 | 0.5916 | 39 | 0 | 1 |

**按数据集（18组）：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | 120 | 0.5 | 0.6667 | 1 | 0 | 0 | 0 | 1 |
| AIGI-Bench | 90 | 0.8222 | 0.819 | 0.775 | 0.86 | 9 | 0 | 1 |
| CASIA | 83 | 0.3735 | 0.5439 | 1 | 0 | 0 | 0 | 1 |
| COVERAGE | 66 | 0.4242 | 0.366 | 0.8889 | 0.1026 | 3 | 0 | 1 |
| Chameleon | 172 | 0.7907 | 0.7519 | 0.4857 | 1 | 36 | 0 | 1 |
| CoCoGlide | 178 | 0.4719 | 0.3464 | 0.9878 | 0.0312 | 1 | 0 | 1 |
| Columbia | 39 | 0.5128 | 0.4785 | 0.6 | 0.3571 | 10 | 0 | 1 |
| DocTamper | 30 | 0 | N/A | N/A | 0 | 0 | 0 | 1 |
| EditBench | 56 | 1 | 1 | N/A | 1 | 0 | 0 | 1 |
| FFHQ-FM-Diffusion | 20 | 0.65 | 0.7879 | N/A | 0.65 | 0 | 0 | 1 |
| FFHQ-FM-GAN | 110 | 0.5818 | 0.5796 | 0.4667 | 0.72 | 32 | 0 | 1 |
| FakeFlickr | 244 | 0.7377 | 0.7062 | 1 | 0.6701 | 0 | 0 | 1 |
| GenImage | 47 | 0.4894 | 0.4778 | 0.4211 | 0.5357 | 11 | 0 | 1 |
| IMD2020 | 132 | 0.6439 | 0.5101 | 0.8953 | 0.1739 | 9 | 0 | 1 |
| Korus | 142 | 0.5282 | 0.5154 | 0.52 | 0.5326 | 24 | 0 | 1 |
| OpenForensics | 100 | 0.38 | 0.3351 | 0.6667 | 0.3516 | 3 | 0 | 1 |
| Synthbuster/RAISE-1k | 120 | 0.625 | 0.619 | 0.4286 | 0.9 | 40 | 0 | 1 |
| WildRF | 251 | 0.6574 | 0.6153 | 0.3388 | 0.9538 | 80 | 0 | 1 |

**按编辑方法 edit_method（含整图生成、传统篡改 copy_move/splicing/realistic/web、人脸编辑、文档编辑、inpainting 生成局部编辑等）：**

| 编辑方法 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) |
|---|---|---|---|---|---|---|---|
| copy_move | 66 | 0.0606 | 0.1143 | N/A | 0.0606 | 0 | 0 |
| diffusion_face_edit | 20 | 0.65 | 0.7879 | N/A | 0.65 | 0 | 0 |
| document_text_tampering | 30 | 0 | N/A | N/A | 0 | 0 | 0 |
| face_manipulation | 91 | 0.3516 | 0.5203 | N/A | 0.3516 | 0 | 0 |
| flux_1_dev+flux_fill | 24 | 0.7917 | 0.8837 | N/A | 0.7917 | 0 | 0 |
| flux_1_dev+sdxl_inpaint | 24 | 0.9583 | 0.9787 | N/A | 0.9583 | 0 | 0 |
| flux_fill | 30 | 0.0667 | 0.125 | N/A | 0.0667 | 0 | 0 |
| full_generation | 360 | 0.9139 | 0.955 | N/A | 0.9139 | 0 | 0 |
| gan_face_attribute_edit | 50 | 0.72 | 0.8372 | N/A | 0.72 | 0 | 0 |
| glide_inpainting | 96 | 0.0312 | 0.0606 | N/A | 0.0312 | 0 | 0 |
| gpt_image_document_edit | 60 | 0 | N/A | N/A | 0 | 0 | 0 |
| imagen_editor_inpaint | 56 | 1 | 1 | N/A | 1 | 0 | 0 |
| none | 840 | 0.6869 | 0.5075 | 0.6775 | 0.875 | 258 | 0 |
| realistic_tampering | 92 | 0.5326 | 0.695 | N/A | 0.5326 | 0 | 0 |
| sd_3_5_large+flux_fill | 23 | 0.7826 | 0.878 | N/A | 0.7826 | 0 | 0 |
| sd_3_5_large+sdxl_inpaint | 23 | 0.7826 | 0.878 | N/A | 0.7826 | 0 | 0 |
| sdxl_inpaint | 30 | 0.5 | 0.6667 | N/A | 0.5 | 0 | 0 |
| splicing | 39 | 0.1282 | 0.2273 | N/A | 0.1282 | 0 | 0 |
| web_image_tampering | 46 | 0.1739 | 0.2963 | N/A | 0.1739 | 0 | 0 |

- 构成说明：G=整图生成400（full_generation360+none40）；T=局部篡改650（传统copy_move66/splicing39/realistic_tampering92/web_image_tampering46，人脸编辑face_manipulation91/gan_face_attribute_edit50/diffusion_face_edit20，文档编辑gpt_image_document_edit60/document_text_tampering30，生成/修复inpainting glide96/sdxl30/flux30）；E=生成局部编辑专项150（Imagen Editor 56、Flux/SD inpaint 94）；R=真实800。

**I 输出形态/解释率/异常/截断按真值组：**

| 分层 | n | Acc | 灵敏度Acc | 正常分类+解释 | 仅标签 | UNPARSEABLE | 推理失败 | 解释率 | 异常字符 | 重复 | 达256上限 | 解析分歧 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E | 150 | 0.8933 | 0.8933 | 129 | 21 | 0 | 0 | 0.86 | 109 | 7 | 23 | 0 |
| G | 400 | 0.91 | 0.91 | 339 | 61 | 0 | 0 | 0.8475 | 237 | 10 | 26 | 0 |
| R | 800 | 0.6775 | 0.6775 | 402 | 398 | 0 | 0 | 0.5025 | 535 | 24 | 125 | 0 |
| T | 650 | 0.2569 | 0.2569 | 326 | 324 | 0 | 0 | 0.5015 | 419 | 27 | 143 | 0 |

**I 输出形态/解释率/异常/截断按模块：**

| 分层 | n | Acc | 灵敏度Acc | 正常分类+解释 | 仅标签 | UNPARSEABLE | 推理失败 | 解释率 | 异常字符 | 重复 | 达256上限 | 解析分歧 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1_whole_400 | 400 | 0.695 | 0.695 | 285 | 115 | 0 | 0 | 0.7125 | 236 | 10 | 46 | 0 |
| M2_local_600 | 600 | 0.48 | 0.48 | 241 | 359 | 0 | 0 | 0.4017 | 447 | 14 | 117 | 0 |
| M3_cross_1000 | 1000 | 0.641 | 0.641 | 670 | 330 | 0 | 0 | 0.67 | 617 | 44 | 154 | 0 |

**I 输出形态/解释率/异常/截断按内容类别：**

| 分层 | n | Acc | 灵敏度Acc | 正常分类+解释 | 仅标签 | UNPARSEABLE | 推理失败 | 解释率 | 异常字符 | 重复 | 达256上限 | 解析分歧 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| activity_sports_news_complex | 335 | 0.6597 | 0.6597 | 202 | 133 | 0 | 0 | 0.603 | 224 | 5 | 49 | 0 |
| architecture_city_transport | 336 | 0.5357 | 0.5357 | 231 | 105 | 0 | 0 | 0.6875 | 169 | 6 | 75 | 0 |
| document_text | 218 | 0.4725 | 0.4725 | 101 | 117 | 0 | 0 | 0.4633 | 132 | 26 | 59 | 0 |
| nature_animals_plants | 332 | 0.6235 | 0.6235 | 187 | 145 | 0 | 0 | 0.5633 | 260 | 7 | 47 | 0 |
| person_face | 468 | 0.6453 | 0.6453 | 315 | 153 | 0 | 0 | 0.6731 | 270 | 9 | 44 | 0 |
| products_food_indoor | 311 | 0.6238 | 0.6238 | 160 | 151 | 0 | 0 | 0.5145 | 245 | 15 | 43 | 0 |

## 4. A–I 完整对照分析

### 4.1 A–I 总体指标（A–I 全部复用既有结果，未重跑）

| 组 | Acc | Macro-F1 | BalAcc | Real P/R/F1 | Fake P/R/F1 | RealFP | FakeRecall | 弃权 | SF | Coverage | 有效率Acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 0.662 | 0.6573 | 0.714 | 0.5432/0.9738/0.6974 | 0.9629/0.4542/0.6172 | 21 | 0.4542 | 0 | 0 | 1 | 0.662 |
| B_trufor | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| C_pim | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| F_fast | 0.711 | 0.7244 | 0.7459 | 0.6144/0.92/0.7367 | 0.9436/0.5717/0.712 | 41 | 0.5717 | 73 | 2 | 0.9625 | 0.7387 |
| G_auto_deep | 0.698 | 0.7185 | 0.726 | 0.6176/0.8662/0.7211 | 0.9202/0.5858/0.7159 | 61 | 0.5858 | 77 | 37 | 0.943 | 0.7402 |
| D_fixed_dual | 0.709 | 0.7289 | 0.7341 | 0.6335/0.86/0.7296 | 0.9068/0.6083/0.7282 | 75 | 0.6083 | 64 | 45 | 0.9455 | 0.7499 |
| E_fixed_triple | 0.675 | 0.7011 | 0.6727 | 0.6571/0.6613/0.6592 | 0.8129/0.6842/0.743 | 189 | 0.6842 | 57 | 128 | 0.9075 | 0.7438 |
| H_qwen | 0.546 | 0.5271 | 0.6141 | 0.4734/0.955/0.633 | 0.9162/0.2733/0.4211 | 30 | 0.2733 | 28 | 0 | 0.986 | 0.5538 |
| I_fakevlm | 0.6035 | 0.602 | 0.6159 | 0.5032/0.6775/0.5775 | 0.7205/0.5542/0.6265 | 258 | 0.5542 | 0 | 0 | 1 | 0.6035 |

- 注：B/C 不产生正式总体裁决（overall N/A）；A/C/F/I 无正式局部裁决；本地指标见原 A–H 报告与 `metrics_by_group.csv`。FakeVLM 仅图像级鉴伪/解释，local N/A。

### 4.2 I 与 H / F / G / A / D / E 配对比较（Δ = I − 对照，正=I更好）

| 对照 | n | I Acc | 对照 Acc | Δ Acc | I正确对照错(挽回) | I错对照对(恶化) | 净挽回 | McNemar p | 配对Bootstrap CI95 ΔAcc(pp) | I F1 | 对照 F1 | ΔF1 | CI95 ΔF1(pp) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H_qwen | 2000 | 0.6035 | 0.546 | +5.75pp | 442 | 327 | 115 | 3.82e-05 | [3.05, 8.4] | 0.602 | 0.527 | 0.075 | [4.76, 10.3] |
| F_fast | 2000 | 0.6035 | 0.711 | -10.75pp | 223 | 438 | -215 | 0.0 | [-13.05, -8.4] | 0.602 | 0.7244 | -0.1224 | [-14.62, -9.98] |
| G_auto_deep | 2000 | 0.6035 | 0.698 | -9.45pp | 260 | 449 | -189 | 0.0 | [-12.05, -6.9] | 0.602 | 0.7185 | -0.1165 | [-14.27, -9.17] |
| A_probe | 2000 | 0.6035 | 0.662 | -5.85pp | 226 | 343 | -117 | 1.06e-06 | [-8.1, -3.5] | 0.602 | 0.6573 | -0.0553 | [-7.7, -3.27] |
| D_fixed_dual | 2000 | 0.6035 | 0.709 | -10.55pp | 260 | 471 | -211 | 0.0 | [-13.15, -8.05] | 0.602 | 0.7289 | -0.1269 | [-15.13, -10.29] |
| E_fixed_triple | 2000 | 0.6035 | 0.675 | -7.15pp | 330 | 473 | -143 | 5.1e-07 | [-10.0, -4.55] | 0.602 | 0.7011 | -0.0991 | [-12.78, -7.37] |

- 以上 p 为精确双侧 McNemar；Acc CI 为配对 bootstrap 2000 次，F1 CI 为 Macro-F1 配对 bootstrap 1000 次；F1 delta 单位 pp。方向与逐图 ID 列表见 `analysis/paired_comparison_I_vs_controls.json`。

### 4.3 A–I 全部总体可比较组两两配对（方向 Δ=control−baseline）

| 对 | n | baseline Acc | control Acc | Δ(pp) | baseline错control对 | baseline对control错 | McNemar p | CI95 Δ(pp) | ΔF1 |
|---|---|---|---|---|---|---|---|---|---|
| F_fast_vs_A_probe | 2000 | 0.662 | 0.711 | +4.90pp | 166 | 68 | 0.0 | [3.5, 6.35] | 0.0671 |
| G_auto_deep_vs_A_probe | 2000 | 0.662 | 0.698 | +3.60pp | 205 | 133 | 0.00010647 | [1.8, 5.4] | 0.0612 |
| D_fixed_dual_vs_A_probe | 2000 | 0.662 | 0.709 | +4.70pp | 237 | 143 | 1.63e-06 | [2.85, 6.55] | 0.0716 |
| E_fixed_triple_vs_A_probe | 2000 | 0.662 | 0.675 | +1.30pp | 316 | 290 | 0.30983912 | [-1.1, 3.85] | 0.0438 |
| H_qwen_vs_A_probe | 2000 | 0.662 | 0.546 | -11.60pp | 110 | 342 | 0.0 | [-13.6, -9.6] | -0.1303 |
| I_fakevlm_vs_A_probe | 2000 | 0.662 | 0.6035 | -5.85pp | 226 | 343 | 1.06e-06 | [-8.1, -3.5] | -0.0553 |
| G_auto_deep_vs_F_fast | 2000 | 0.711 | 0.698 | -1.30pp | 110 | 136 | 0.11076272 | [-2.85, 0.25] | -0.0059 |
| D_fixed_dual_vs_F_fast | 2000 | 0.711 | 0.709 | -0.20pp | 111 | 115 | 0.84188266 | [-1.65, 1.25] | 0.0045 |
| E_fixed_triple_vs_F_fast | 2000 | 0.711 | 0.675 | -3.60pp | 203 | 275 | 0.00114229 | [-5.65, -1.4] | -0.0233 |
| H_qwen_vs_F_fast | 2000 | 0.711 | 0.546 | -16.50pp | 111 | 441 | 0.0 | [-18.55, -14.35] | -0.1973 |
| I_fakevlm_vs_F_fast | 2000 | 0.711 | 0.6035 | -10.75pp | 223 | 438 | 0.0 | [-13.05, -8.4] | -0.1224 |
| D_fixed_dual_vs_G_auto_deep | 2000 | 0.698 | 0.709 | +1.10pp | 136 | 114 | 0.18401511 | [-0.45, 2.65] | 0.0104 |
| E_fixed_triple_vs_G_auto_deep | 2000 | 0.698 | 0.675 | -2.30pp | 218 | 264 | 0.04028339 | [-4.35, -0.1] | -0.0174 |
| H_qwen_vs_G_auto_deep | 2000 | 0.698 | 0.546 | -15.20pp | 126 | 430 | 0.0 | [-17.4, -12.95] | -0.1915 |
| I_fakevlm_vs_G_auto_deep | 2000 | 0.698 | 0.6035 | -9.45pp | 260 | 449 | 0.0 | [-12.05, -6.9] | -0.1165 |
| E_fixed_triple_vs_D_fixed_dual | 2000 | 0.709 | 0.675 | -3.40pp | 184 | 252 | 0.00130687 | [-5.4, -1.35] | -0.0278 |
| H_qwen_vs_D_fixed_dual | 2000 | 0.709 | 0.546 | -16.30pp | 151 | 477 | 0.0 | [-18.6, -14.0] | -0.2019 |
| I_fakevlm_vs_D_fixed_dual | 2000 | 0.709 | 0.6035 | -10.55pp | 260 | 471 | 0.0 | [-13.15, -8.05] | -0.1269 |
| H_qwen_vs_E_fixed_triple | 2000 | 0.675 | 0.546 | -12.90pp | 289 | 547 | 0.0 | [-15.55, -10.25] | -0.1741 |
| I_fakevlm_vs_E_fixed_triple | 2000 | 0.675 | 0.6035 | -7.15pp | 330 | 473 | 5.1e-07 | [-10.0, -4.55] | -0.0991 |
| I_fakevlm_vs_H_qwen | 2000 | 0.546 | 0.6035 | +5.75pp | 442 | 327 | 3.82e-05 | [3.05, 8.4] | 0.075 |

### 4.4 I 相对 H/F/G 的逐图挽回/恶化分层（Δ=I−对照；正=净挽回）


**I vs H_qwen：**

| 维度 | 分层 | n | I Acc | 对照 Acc | Δ(pp) | 挽回(I对对照错) | 恶化(I错对照对) | 净挽回 |
|---|---|---|---|---|---|---|---|---|
| truth_group | E | 150 | 0.8933 | 0.3667 | +52.67pp | 83 | 4 | 79 |
| truth_group | G | 400 | 0.91 | 0.465 | +44.50pp | 185 | 7 | 178 |
| truth_group | R | 800 | 0.6775 | 0.955 | -27.75pp | 27 | 249 | -222 |
| truth_group | T | 650 | 0.2569 | 0.1338 | +12.31pp | 147 | 67 | 80 |
| module | M1_whole_400 | 400 | 0.695 | 0.6525 | +4.25pp | 116 | 99 | 17 |
| module | M2_local_600 | 600 | 0.48 | 0.5083 | -2.83pp | 76 | 93 | -17 |
| module | M3_cross_1000 | 1000 | 0.641 | 0.526 | +11.50pp | 250 | 135 | 115 |
| content_class | activity_sports_news_complex | 335 | 0.6597 | 0.5761 | +8.36pp | 80 | 52 | 28 |
| content_class | architecture_city_transport | 336 | 0.5357 | 0.5476 | -1.19pp | 69 | 73 | -4 |
| content_class | document_text | 218 | 0.4725 | 0.4862 | -1.38pp | 12 | 15 | -3 |
| content_class | nature_animals_plants | 332 | 0.6235 | 0.6506 | -2.71pp | 63 | 72 | -9 |
| content_class | person_face | 468 | 0.6453 | 0.4808 | +16.45pp | 148 | 71 | 77 |
| content_class | products_food_indoor | 311 | 0.6238 | 0.5402 | +8.36pp | 70 | 44 | 26 |

**I vs F_fast：**

| 维度 | 分层 | n | I Acc | 对照 Acc | Δ(pp) | 挽回(I对对照错) | 恶化(I错对照对) | 净挽回 |
|---|---|---|---|---|---|---|---|---|
| truth_group | E | 150 | 0.8933 | 0.84 | +5.33pp | 20 | 12 | 8 |
| truth_group | G | 400 | 0.91 | 0.855 | +5.50pp | 52 | 30 | 22 |
| truth_group | R | 800 | 0.6775 | 0.92 | -24.25pp | 44 | 238 | -194 |
| truth_group | T | 650 | 0.2569 | 0.3354 | -7.85pp | 107 | 158 | -51 |
| module | M1_whole_400 | 400 | 0.695 | 0.9075 | -21.25pp | 26 | 111 | -85 |
| module | M2_local_600 | 600 | 0.48 | 0.6167 | -13.67pp | 62 | 144 | -82 |
| module | M3_cross_1000 | 1000 | 0.641 | 0.689 | -4.80pp | 135 | 183 | -48 |
| content_class | activity_sports_news_complex | 335 | 0.6597 | 0.7194 | -5.97pp | 43 | 63 | -20 |
| content_class | architecture_city_transport | 336 | 0.5357 | 0.7173 | -18.15pp | 32 | 93 | -61 |
| content_class | document_text | 218 | 0.4725 | 0.5183 | -4.59pp | 11 | 21 | -10 |
| content_class | nature_animals_plants | 332 | 0.6235 | 0.7982 | -17.47pp | 28 | 86 | -58 |
| content_class | person_face | 468 | 0.6453 | 0.6944 | -4.91pp | 84 | 107 | -23 |
| content_class | products_food_indoor | 311 | 0.6238 | 0.7621 | -13.83pp | 25 | 68 | -43 |

**I vs G_auto_deep：**

| 维度 | 分层 | n | I Acc | 对照 Acc | Δ(pp) | 挽回(I对对照错) | 恶化(I错对照对) | 净挽回 |
|---|---|---|---|---|---|---|---|---|
| truth_group | E | 150 | 0.8933 | 0.8 | +9.33pp | 26 | 12 | 14 |
| truth_group | G | 400 | 0.91 | 0.845 | +6.50pp | 55 | 29 | 26 |
| truth_group | R | 800 | 0.6775 | 0.8662 | -18.88pp | 79 | 230 | -151 |
| truth_group | T | 650 | 0.2569 | 0.3769 | -12.00pp | 100 | 178 | -78 |
| module | M1_whole_400 | 400 | 0.695 | 0.89 | -19.50pp | 30 | 108 | -78 |
| module | M2_local_600 | 600 | 0.48 | 0.6217 | -14.17pp | 75 | 160 | -85 |
| module | M3_cross_1000 | 1000 | 0.641 | 0.667 | -2.60pp | 155 | 181 | -26 |
| content_class | activity_sports_news_complex | 335 | 0.6597 | 0.7343 | -7.46pp | 49 | 74 | -25 |
| content_class | architecture_city_transport | 336 | 0.5357 | 0.6905 | -15.48pp | 38 | 90 | -52 |
| content_class | document_text | 218 | 0.4725 | 0.4908 | -1.83pp | 15 | 19 | -4 |
| content_class | nature_animals_plants | 332 | 0.6235 | 0.7741 | -15.06pp | 37 | 87 | -50 |
| content_class | person_face | 468 | 0.6453 | 0.7051 | -5.98pp | 85 | 113 | -28 |
| content_class | products_food_indoor | 311 | 0.6238 | 0.7203 | -9.65pp | 36 | 66 | -30 |

- 按18个数据集的完整挽/恶化表见 `analysis/rescue_worsen_by_stratum.csv`。

### 4.5 整图生成 / 传统篡改 / 人脸编辑 / 文档编辑 / 生成局部编辑差异分析

**I 指标按 真值组 R/G/T/E：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| R | 800 | 0.6775 | 0.8077 | 0.6775 | N/A | 258 | 0 | 1 |
| G | 400 | 0.91 | 0.9529 | N/A | 0.91 | 0 | 0 | 1 |
| T | 650 | 0.2569 | 0.4088 | N/A | 0.2569 | 0 | 0 | 1 |
| E | 150 | 0.8933 | 0.9437 | N/A | 0.8933 | 0 | 0 | 1 |

**I 指标按 模块 M1/M2/M3：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| M1_whole_400 | 400 | 0.695 | 0.6847 | 0.515 | 0.875 | 97 | 0 | 1 |
| M2_local_600 | 600 | 0.48 | 0.4536 | 0.84 | 0.2229 | 40 | 0 | 1 |
| M3_cross_1000 | 1000 | 0.641 | 0.6285 | 0.6543 | 0.6338 | 121 | 0 | 1 |

**I 指标按内容类别（人物/文档/自然/建筑/商品/复杂活动）：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |
|---|---|---|---|---|---|---|---|---|
| activity_sports_news_complex | 335 | 0.6597 | 0.6437 | 0.8152 | 0.6008 | 17 | 0 | 1 |
| architecture_city_transport | 336 | 0.5357 | 0.5357 | 0.5687 | 0.5057 | 69 | 0 | 1 |
| document_text | 218 | 0.4725 | 0.4099 | 0.9667 | 0.125 | 3 | 0 | 1 |
| nature_animals_plants | 332 | 0.6235 | 0.6228 | 0.6271 | 0.6194 | 66 | 0 | 1 |
| person_face | 468 | 0.6453 | 0.6254 | 0.6025 | 0.6678 | 64 | 0 | 1 |
| products_food_indoor | 311 | 0.6238 | 0.6198 | 0.675 | 0.5916 | 39 | 0 | 1 |

**H/F/G 的同分层对照（总体 Acc / Macro-F1 / RealRecall / FakeRecall；详见 `metrics_by_truth.csv`/`metrics_by_module.csv`/`metrics_by_content.csv`）：**


**truth_group：**

| 分层 | 组 | n | Acc | Macro-F1 | RealRecall | FakeRecall |
|---|---|---|---|---|---|---|

**module：**

| 分层 | 组 | n | Acc | Macro-F1 | RealRecall | FakeRecall |
|---|---|---|---|---|---|---|
| M1_whole_400 | F_fast | 400 | 0.9075 | 0.9166 | 0.905 | 0.91 |
| M2_local_600 | F_fast | 600 | 0.6167 | 0.6306 | 0.92 | 0.4 |
| M3_cross_1000 | F_fast | 1000 | 0.689 | 0.6966 | 0.9286 | 0.56 |
| M1_whole_400 | G_auto_deep | 400 | 0.89 | 0.9127 | 0.87 | 0.91 |
| M2_local_600 | G_auto_deep | 600 | 0.6217 | 0.6406 | 0.84 | 0.4657 |
| M3_cross_1000 | G_auto_deep | 1000 | 0.667 | 0.685 | 0.8829 | 0.5508 |
| M1_whole_400 | H_qwen | 400 | 0.6525 | 0.6292 | 0.96 | 0.345 |
| M2_local_600 | H_qwen | 600 | 0.5083 | 0.471 | 0.932 | 0.2057 |
| M3_cross_1000 | H_qwen | 1000 | 0.526 | 0.5171 | 0.9686 | 0.2877 |
| M1_whole_400 | I_fakevlm | 400 | 0.695 | 0.6847 | 0.515 | 0.875 |
| M2_local_600 | I_fakevlm | 600 | 0.48 | 0.4536 | 0.84 | 0.2229 |
| M3_cross_1000 | I_fakevlm | 1000 | 0.641 | 0.6285 | 0.6543 | 0.6338 |

**content：**

| 分层 | 组 | n | Acc | Macro-F1 | RealRecall | FakeRecall |
|---|---|---|---|---|---|---|
| activity_sports_news_complex | F_fast | 335 | 0.7194 | 0.7344 | 0.9457 | 0.6337 |
| architecture_city_transport | F_fast | 336 | 0.7173 | 0.7183 | 0.9437 | 0.5114 |
| document_text | F_fast | 218 | 0.5183 | 0.4962 | 0.9111 | 0.2422 |
| nature_animals_plants | F_fast | 332 | 0.7982 | 0.804 | 0.9209 | 0.6581 |
| person_face | F_fast | 468 | 0.6944 | 0.7036 | 0.8882 | 0.5928 |
| products_food_indoor | F_fast | 311 | 0.7621 | 0.7777 | 0.9167 | 0.6649 |
| activity_sports_news_complex | G_auto_deep | 335 | 0.7343 | 0.7366 | 0.8696 | 0.6831 |
| architecture_city_transport | G_auto_deep | 336 | 0.6905 | 0.7041 | 0.8875 | 0.5114 |
| document_text | G_auto_deep | 218 | 0.4908 | 0.4714 | 0.8778 | 0.2188 |
| nature_animals_plants | G_auto_deep | 332 | 0.7741 | 0.8001 | 0.8418 | 0.6968 |
| person_face | G_auto_deep | 468 | 0.7051 | 0.7202 | 0.8944 | 0.6059 |
| products_food_indoor | G_auto_deep | 311 | 0.7203 | 0.7449 | 0.825 | 0.6545 |
| activity_sports_news_complex | H_qwen | 335 | 0.5761 | 0.5737 | 0.913 | 0.4486 |
| architecture_city_transport | H_qwen | 336 | 0.5476 | 0.4729 | 0.975 | 0.1591 |
| document_text | H_qwen | 218 | 0.4862 | 0.4363 | 0.9667 | 0.1484 |
| nature_animals_plants | H_qwen | 332 | 0.6506 | 0.6023 | 0.9661 | 0.2903 |
| person_face | H_qwen | 468 | 0.4808 | 0.4678 | 0.9379 | 0.241 |
| products_food_indoor | H_qwen | 311 | 0.5402 | 0.5253 | 0.9583 | 0.2775 |
| activity_sports_news_complex | I_fakevlm | 335 | 0.6597 | 0.6437 | 0.8152 | 0.6008 |
| architecture_city_transport | I_fakevlm | 336 | 0.5357 | 0.5357 | 0.5687 | 0.5057 |
| document_text | I_fakevlm | 218 | 0.4725 | 0.4099 | 0.9667 | 0.125 |
| nature_animals_plants | I_fakevlm | 332 | 0.6235 | 0.6228 | 0.6271 | 0.6194 |
| person_face | I_fakevlm | 468 | 0.6453 | 0.6254 | 0.6025 | 0.6678 |
| products_food_indoor | I_fakevlm | 311 | 0.6238 | 0.6198 | 0.675 | 0.5916 |

## 5. 推理成本与协议差异

| 组 | 后端/并发 | 单图耗时(s) | 吞吐(图/h) | 输入tokens均值 | 输出tokens均值 | 峰值显存(GB) | 专家/工具调用 |
|---|---|---|---|---|---|---|---|
| A_probe | 1/single_expert_A | 0.1561 | 20648.06 | N/A | N/A | 2.59 | 1.0 |
| B_trufor | 1/single_expert_B | 0.8159 | 4409.19 | N/A | N/A | 7.25 | 1.0 |
| C_pim | 1/single_expert_C | 0.1686 | 16655.06 | N/A | N/A | 1.64 | 1.0 |
| F_fast | 6/fast_autonomous_A3 | 79.3227 | 241.76 | 31865 | 551.65 | 41.41 | 1.6715 |
| G_auto_deep | 4/deep_autonomous_B2 | 139.2361 | 92.9 | 80097.6 | 1648.45 | 47.94 | 2.185 |
| D_fixed_dual | 4/fixed_dual_deep_B2 | 87.4225 | 150.99 | 38204.48 | 946.52 | 38.49 | 2.0 |
| E_fixed_triple | 4/fixed_triple_deep_B2 | 124.2868 | 103.7 | 54761.03 | 1194.51 | 38.49 | 3.0 |
| H_qwen | 4/bare_qwen_single_turn_no_tools | 3.4488 | 3920.47 | 1223.12 | 60.7 | 37.37 | 0.0 |
| I_fakevlm | 1/external_fakevlm_official_hf_llava_16plus4 | 1.5132 | 2309.17 | 586 | 79.96 | 23.54 | 0.0 |

- FakeVLM 单次模型加载后完成全部 100 批；每冻结 20 图批按官方 16+4 分段；per-image 耗时按每段 generate 秒数/段内图数摊销；额外字段（batch wall per image、peak reserved、padded input tokens）见 `analysis/cost_analysis.csv`。
- 协议差异披露：I 为官方 HuggingFace `LlavaForConditionalGeneration` BF16 + FlashAttention2 批量 16+4、workers=16、单轮，无 experts/tools/多轮；H 为 vLLM c4 单轮裸 Qwen3-VL-8B-Instruct；F 为 shared_batch c6 非 vLLM 自主快判；G 为 vLLM c4 自主深判+工具/证据/synthesis；A–E 含单专家/固定专家注入。I 与它们的差值不能全部归因于模型能力或解释能力。

## 6. 代表案例与审核工作台

- 代表性案例 13 个（自动选取，非人工审核）：`analysis/representative_cases.md/json`。示例类别包含 I_correct_H_wrong、H_correct_I_wrong、I_truncated_256、I_unparseable、I_label_only、I_abnormal_char、I_repetition、I_parse_disagreement、整图生成G/传统篡改T/人脸编辑E/文档内容。
- I 组增量审核工作台：`review_i/index.html`（原图引用、FakeVLM 原始解释、H/F/G 并列、误判/截断/解析异常筛选；复用既有 A–G 原图/掩码资产，未修改原七组工作台与 H 页面）；独立增量 ZIP `benchmark2000_i_review_delta_14202.zip` 仅含页面/data/说明，校验见 `analysis/workbench_validation_i.json` 与 `validate_i_workbench_14202.js` 输出。
- 说明：原图/大资产/ZIP/review_i/batches/logs 留在云端不入 Git；轻量配置/分析/报告/原始文本/逐图宽表入 Git。

## 7. 结论、差异与限制

- I 组总体：Acc 0.6035、Macro-F1 0.602、FakeRecall 0.5542、RealRecall 0.6775、RealFP 258；解释率(全体) 0.598；UNPARSEABLE 0，达256上限 317，异常字符 1300，重复 68。
- 解析灵敏度：官方子串解析存在 first-sentence 包含 `real`/`fake` 子串、以及生成文本在后续句子才出现关键词时的差异；独立整词解析仅作用于生成段，量化了该敏感性；所有分歧原文已完整保留，未回改官方标签。
- 局限：FakeVLM 只做图像级 real/fake + explanation，不产生局部篡改标签或 bbox/mask，故 local/localization 指标 N/A；它没有 Uncertain 选项，UNPARSEABLE 视为形式失败计入分母；官方随机兜底已移除；官方模型输出可能含异常字符/重复/截断/仅标签，均已另行统计而不改变正式标签。
- 边界与停止点：未改正式 Base `ff2f5370` / A–H 结果 / 工作台；未合并 main；未运行 FakeShield 或其他外部模型；未做 SFT；未删除历史数据；完成后停止等待审核。

