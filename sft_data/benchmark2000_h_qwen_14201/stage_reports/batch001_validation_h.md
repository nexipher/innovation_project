# §14.201 H 裸Qwen3-VL单轮 batch001工程验证报告

- 时间：2026-12-29T16:56:21+08:00
- 结论：**PASS**（errors=0, warnings=0）
- 样本：20/20；记录=20；解析ok=20/20；accepted=20/20；格式/SF=Counter({'None': 20})
- 配置：prompt `h_bare_qwen3vl_zh_v1_20261229` sha16=`fb9d7ef8b033e343`；model revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；vLLM `0.35.0`；模板sha16 `3636d0f0bd6bef02`；c4/prefix/batch-invariant config_ok=True
- 输入/匿名：每图仅1条user消息（image+固定prompt）；无system/历史/tools/truth；实际图片送达 image_tokens>0 & server_prompt_tokens==local；全部20/20单次生成 attempts=1 infra_retries=0
- 总体batch001（仅报告，不作验收门槛）：Acc=0.5 MacroF1未在此表；abstain_overall=2 SF=0
- 局部batch001：TP/FP/FN/TN=2/0/6/10 F1=0.4 abstain=2 SF=0
- 性能：batch wall=15.659s；单图均值=3.0324s；吞吐=4597.99图/h；tokens in/out均值=807.05/61.45；GPU summary={'n': 30, 'mem_used_mb_mean': 36592.9, 'mem_used_mb_max': 36715.0, 'mem_total_mb': 49140.0, 'gpu_util_mean': 96.67, 'gpu_util_max': 100.0}；剩余99批ETA≈0.43h
- 断点续跑：records字节不变=True，runner rc=0
- 真值只离线关联；定位指标N/A（H不要求bbox/坐标/mask）
