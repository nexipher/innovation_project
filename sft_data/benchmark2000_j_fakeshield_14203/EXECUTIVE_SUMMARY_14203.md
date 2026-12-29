# §14.203 J 组 FakeShield 2000 图正式对照执行摘要

- 完成：Stage0环境/权重/官方代码/兼容核验通过（26文件哈希全通过、官方repo490文件差异0）；Stage1 batch001验收PASS；完整2000检测（100/100批，失败0、UNPARSEABLE 0）+定位记录2000（状态{'skipped_official_not_tampered': 1080, 'valid_nonempty_mask': 906, 'empty_mask': 14}）；兼容无框路径未调用region_encoder。
- J统一总体（DTE文字）：Acc **0.587**，Macro-F1 **0.587**，BalancedAcc 0.6088，Real P/R/F1 0.4889/0.7175/0.5816，Fake P/R/F1 0.7264/0.5/0.5923，RealFP 226，FakeRecall 0.5，SF/UNPARSEABLE 0。
- J局部检测：DTE文字 Acc 0.573/F1 0.4748；最终非空掩码严格 Acc 0.548/F1 0.4771（空/无SEG/失败计SF）；二值指示 Acc 0.554/F1 0.4771。
- J定位（冻结primary783端到端）：bbox IoU 0.1912，mask IoU 0.1583，hit_bbox 0.3346，hit_mask 0.2682，pixel P/R/F1(宏) 0.2637/0.2066/0.1909；进入393条件IoU 0.3809/0.3153，有效掩码391条件IoU 0.3829/0.3169。
- 解释质量（自动/规则代理，非人工）：有效解释 1、仅标签 0、对象/位置/依据代理 0.9595/0.9975/0.9995；异常字符 0.0005、重复 0.0045、截断 0.0005、模板重复 0；人工审核 sheet pending 未伪造。
- J vs I_fakevlm：ΔAcc -1.65pp（CI [-4.85, 1.65]，p=0.32862041），J挽回520/恶化553，ΔMacroF1 -0.0151。
- J vs H_qwen：ΔAcc +4.10pp（CI [1.55, 6.75]，p=0.00221196），J挽回392/恶化310，ΔMacroF1 0.0599。
- J vs F_fast：ΔAcc -12.40pp（CI [-15.1, -9.65]，p=0.0），J挽回270/恶化518，ΔMacroF1 -0.1374。
- J vs G_auto_deep：ΔAcc -11.10pp（CI [-13.8, -8.4]，p=0.0），J挽回279/恶化501，ΔMacroF1 -0.1316。
- J vs D_fixed_dual：ΔAcc -12.20pp（CI [-14.95, -9.5]，p=0.0），J挽回269/恶化513，ΔMacroF1 -0.142。
- J vs E_fixed_triple：ΔAcc -8.80pp（CI [-11.75, -5.85]，p=0.0），J挽回342/恶化518，ΔMacroF1 -0.1142。
- 成本：DTE batch wall合计 19759.09s，吞吐 364.39图/h，单图DTE均值 9.8773s，DTE峰值显存 31.82GB；MFLM条件定位约1s/图且仅按官方路由运行。
- 交付物：REPORT_14203.md、逐图CSV/JSON、A–J指标/定位/解释/成本/配对/子集/原始输出/掩码清单/代表案例、config与兼容快照、batch001验收与轻量页、J审核工作台review_j+独立ZIP；更新plan/KNOWN_ISSUES/log并推送当前分支。
