# §14.203 J FakeShield batch001工程验收报告

- 时间：2026-12-29T21:44:16+08:00
- 结论：**PASS**（errors=0, warnings=0）
- 环境/权重：runtime312；DTE `LlavaLlamaForCausalLM` torch.float16 training=False vision_tower=openai/clip-vit-large-patch14-336 load=8.52s；MFLM `GLaMMForCausalLM` torch.bfloat16 training=False tokenizer=LlamaTokenizer use_fast=False vendored_transformers=4.28.0 region_encoder=None load=16.674s
- 权重/官方代码：26文件哈希全通过=True；官方repo 490文件vs tar差异=0；兼容修改=['model/llava/llava_with_region_arch.py', 'test.py']；mflm无框路径无region_encoder/external bbox
- 冻结输入：20/20 sample_id/批次/顺序/global_index/图像SHA对应；匿名输入仅冻结JPEG+DTG域前缀+官方eval_jsonl完整问题（sha256 86b2e3b7c7c52611…）；无dataset/truth/GT/其他组信息；seed=14203+global_index
- DTE-FDM+DTG：20/20执行；DTG预测分布={'AIGC_inpainting': 11, 'Photoshop': 9}; 官方解析={'Real': 8, 'Fake': 12} rules={'neg_has_not_been_tampered': 6, 'pos_picture_has_been': 12, 'neg_appears_not_to_have_been': 1, 'neg_appears_real': 1} unparseable/inferfail={'ok': 20}; 截断=0 异常字符=0 重复=1 valid_explanation_proxy=20 label_only_proxy=0
- 路由：official skip=6/20；route mismatch={'consistent_skip_negative': 6, 'consistent_enter_positive': 12, 'entered_but_text_negative': 2}
- MFLM定位状态：{'skipped_official_not_tampered': 6, 'valid_nonempty_mask': 13, 'empty_mask': 1}（正常跳过 / 有效非空掩码 / 空掩码 / 无有效SEG / 推理失败 / 后处理失败 分别记录，不混为Not tampered）
- 定位链路：MFLM输入描述逐条==本轮DTE原始输出；官方解释问题列表+固定seed可复现；bboxes=None/region_encoder未调用；掩码原始尺寸无损0/255 PNG并逐张核对尺寸/二值/面积/bbox；正例样本数=13；部署smoke正例=[{'name': 'Sp_D_CND_A_pla0005_pla0023_0281.jpg.png', 'size': [384, 256], 'positive_frac': 0.08373}, {'name': 'Sp_D_CND_A_sec0056_sec0015_0282.jpg.png', 'size': [384, 256], 'positive_frac': 0.10245}, {'name': 'Sp_D_CNN_A_ani0049_ani0084_0266.jpg.png', 'size': [384, 256], 'positive_frac': 0.03889}]
- batch001诊断指标（非验收门槛）：DTE总体Acc=0.5 macroF1未列；local_text F1=0.5 TP/FP/FN/TN=5/7/3/5；local_mask F1=0.4762
- 性能：DTE batch wall=203.594s（单图均值10.178s；load 8.52s）；LOC batch wall=14.705s（进入定位样本单图均值1.049s；load 16.674s）；DTE GPU={'n': 376, 'mem_used_mb_mean': 29274.4, 'mem_used_mb_max': 29359.0, 'mem_total_mb': 49140.0, 'gpu_util_mean': 97.89, 'gpu_util_max': 100.0}；LOC GPU={'n': 27, 'mem_used_mb_mean': 16290.5, 'mem_used_mb_max': 17333.0, 'mem_total_mb': 49140.0, 'gpu_util_mean': 95.96, 'gpu_util_max': 100.0}；磁盘剩余=24.75GB
- 断点续跑：DTE unchanged=True explicit_skip=True rc=0；LOC unchanged=True explicit_skip=True rc=0
