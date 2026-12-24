# §14.191–§14.193 A1-Fix 工程修复、完整 60 图回归与跨领域 80 图泛化对照报告

- **分支/基线**：`codex/deep-a1-validation-fix`（从 §14.189 A1 完整提交 `c71881e2` 新建；旧分支 `codex/unified-investigation-state` 与 §14.190 历史保留；未合并 main；未运行原200/新260/SFT）。
- **版本与提交**：A1-Fix；§14.191 工程/离线 `9b9f8227`，hotfix2 `7fc5e05b`；节点2(16图) `2a17320c`；节点3(60图) `bb35bc9e`；节点4 配对：pair1 `a907d1c7`、pair2+hotfix重跑 `3c74e7af`、pair3 `a332a062`、pair4 `e980f7e3`；节点5最终报告/工作台见文末提交。未 `git push`（按项目约定本地提交；远程不稳定，推送命令见文末）。
- **固定推理配置**：Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b；vLLM **0.35.0**，每次显式 `--vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm`；BF16、并发4、Prefix Cache on、Batch Invariance on、FLASH_ATTN、seed0、max-model-len 65536、max-num-seqs 4、max-num-batched-tokens 8192、limit-mm 16、mm-processor-cache 4GB；原图持久携带 + 独立 synthesis；同 JPEG-q95 输入/专家缓存/probe缓存；无 LoRA。
- **边界声明**：A1-Fix 运行时代码相对 `d1d347cf` 仅 §14.191 EvidenceLedger 数值/来源绑定、同区空间文字/括号识别、`final_status` 派生投影；**未改**系统提示/初始用户任务/动态状态提示/专家返回提示/专家权重阈值/候选策略/证据采纳策略。§14.192/193 的 A0/B0 是正式 main `fbe1c65b`（其运行时等价于 §14.186 A1 修复合并版）；与 A1-Fix 的差异因此包含 §14.188 统一调查态 + §14.189 客观校验/结案 + §14.191 修复的合并效应，不能单独归因于本轮 ledger 修复（16 图 A1 与 A1-Fix 逐字一致可用于隔离本轮修复本身）。

## 1. §14.191 工程修复与离线验收

- **EvidenceLedger**：移除整句未来候选回退，候选上下文顺序继承；`field_owners` 标注 `per_source`、顶层响应/可靠性（`__multiple__`/`reliability_source`）、空间关系统计、`cross_expert_trufor`、`region_summary`、`pim_region_check` 的真实专家来源并支持跨 token 合并候选归主专家；括号/方括号感知分句、裸专家数值检查、`iou` 词边界、`覆盖全图/area` 面积角色、引号长整数忽略、括号列表共享 cue、多专家同分句歧义记录（candidate 非 defect）；保留 §14.178–179 实测 vs 规则阈值机制，并在 hotfix2 中修复“概率 0.251（低于其诊断阈值 0.5）”被误判 threshold 的旧 bug。
- **状态与双口径**：`state_machine/final_status.py`（`final_status_14191/1`）只读投影 model_submitted/model_verdict_legal/model_active_uncertain/validation_status/validation_failed/verdict_accepted/failure_reason/failure_category/correction_attempted/adopted/budget_exhausted/synthesis_status/synthesis_completed/report_generation_failed，**不改 verdict/local/reason/report**；`utils/eval_metrics.py`（`dual_metrics_14191/1`）输出 raw_model_verdict 与 system_formally_valid，失败/弃权进分母单列，loc_hit=bbox IoU≥0.1（与 regions_iou 对齐），local_fn=编辑图全部非 TP（弃权/失败另单列，recall 分母 edited_n）。
- **024 original**：4 断言全 true——PROBE 0.7546 不再误归属 c1；TruFor c1 响应0.830 干净；真实空间错误仍检出 `same_region_citation`/`evidence_candidate_mismatch`；stored report 数值归属干净。`final_status`：model_submitted=true、validation_status=failed、verdict_accepted=false、failure_category=correction_failed、failure_reason=extra_final_correction_objective_validation_failed、correction_attempted=true/adopted=false、synthesis_status=skipped_invalid_verdict。
- **离线历史回放（只读，重叠集合不累加）**：1340 会话/3042 轮 0 错误；22 轮/13 会话变化——移除 `misattributed_value` 15 次、`misattributed_field` 8 次（hotfix2 增加清理6次历史括号阈值误报），唯一新增为 malformed JSON 026_bird 的真实 `region_citation`（同时 structured `evidence_candidate_mismatch`），无新增合法引用/阈值/fabricated 误报。core556 通过 1190→**1192/1382**（issues 192→190）；extended1340 通过 2499→**2515/3042**（issues 543→527）；新检出仍 2 会话/2 轮与 6 会话/8 轮，全部真实矛盾。1111 轮子集（§14.178–179）仅 2 轮 `misattributed_value` 修复（issue_to_pass=2/pass_to_issue=0），阈值/fabricated/region 无新增误报。57 历史纠正案例（46 failed/11 pass_after）0 标签翻转。
- **A0/A1/A2 16 统一口径**：A0 main 16（13/16 overall,6/16 local）与 A1 original 16（13/16,9/16）全部 accepted，raw==valid；A2 16 accepted15/correction_failed1，raw overall 11→**formal 10/16(.625)**、system failure1；local correct 3/16不变，FP 4→3+系统失败1；raw local P=3/7=.4286/F1=.400 → formal P=3/6=.50/F1=.4286；024 raw Fake 不再计为有效判对。
- **测试**：新增 `tests/test_evidence_ledger_binding_14191.py` 17项（含 hotfix2）、`tests/test_final_status_metrics_14191.py` 10项、controller集成2项；最终全量 pytest `pytest_full_14193.log`：**2186 passed, 6 skipped, 2 warnings in 87.97s**（hotfix后 targeted 140 passed），详见 §5。

## 2. §14.192 A1-Fix 完整 60 图回归

### 2.1 运行与 16 图一致性
- 三批 16 + remaining22 + remaining22 = **60/60 完成，0 失败/0 OOM/0 protocol/validation failure，synthesis 60/60 completed**；runner累计 wall 2357.5s（16 642.48s、batch1 960.67s、batch2 754.35s；纯推理 wall 2194.03s）。
- A1 original `d1d347cf` 16图 vs A1-Fix 16：初始 user、首个 assistant、完整 conversation、verdict/local/report **16/16 逐字一致**，divergence_cause `identical` 16/16，0 校验/纠正差异，token/成本逐项相同。说明 §14.191 不改变无客观错误的干净轨迹。

### 2.2 检测指标（A0 = §14.186 A1 formal main 60，runtime==fbe1c65b；A1-Fix 60/60 accepted，raw=formal）
| 阶段 | arm | overall 正确 | local 正确 | TP | FP | FN | local Uncertain | P | R | F1 | both | loc_hit | bbox IoU | mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | main | 13/16 | 6/16 | 2/8 | 2 | 6 | 8 | .5000 | .2500 | .3333 | 6 | 2/8 | .2246 | .1721 |
| 16 | A1-Fix | 13/16 | 9/16 | 6/8 | 3 | 2 | 2 | .6667 | .7500 | .7059 | 9 | 4/8 | .4159 | .3251 |
| remaining44 | main | 37/44 | 32/44 | 7/10 | 0 | 3 | 10 | 1.0000 | .7000 | .8235 | 30 | 7/10 | .4980 | .4511 |
| remaining44 | A1-Fix | 38/44 | 27/44 | 7/10 | 2 | 3 | 13 | .7778 | .7000 | .7369 | 25 | 7/10 | .5223 | .4684 |
| **60** | **main** | **50/60 (.8333)** | **38/60 (.6333)** | **9/18** | **2/42** | **9** | **18(edited7/unedited11)** | **.8182** | **.5000** | **.6207** | **36** | **9/18** | **.3765** | **.3271** |
| **60** | **A1-Fix** | **51/60 (.8500)** | **36/60 (.6000)** | **13/18** | **5/42** | **5** | **15(edited1/unedited14)** | **.7222** | **.7222** | **.7222** | **34** | **11/18** | **.4750** | **.4047** |

- 分母说明：FN=编辑图全部非 TP（含 Uncertain1；另外 4 张明确 Not tampered），recall 分母 edited_n=18，precision 分母预测 Tampered，F1 用 P/R；未编辑 FP 分母42；local 正确 = TP + 未编辑 TN。总体细节：main 50/60（wrong5/abstain5, real_fp3/real_abstain3, fake_missed2/fake_abstain2）；A1-Fix 51/60（wrong4/abstain5, real_fp3/real_abstain3, fake_missed1/fake_abstain2）。
- main→A1-Fix（`analysis_60/changes_main_to_fix.json`、`view60/analysis_view60/label_changes_60.json`）：26 个样本的 verdict/local 文本变化（verdict_changed 9、local_changed 23）。overall 正确 gain 4（autosplice__44747__authentic Uncertain→Real、genimage Glide Uncertain→Fake、genimage 62b0de4a Uncertain→Real、autosplice__41587__edited Real→Fake/Tampered）、loss 3（genimage 9e37e39 Real→Uncertain、autosplice__63067__authentic Real→Uncertain、columbia canonxt_sub_15__edited Fake/Tampered→Uncertain），净+1；local 正确 gain 8（autosplice__67476__authentic 与 __edited、columbia kodakdcs330_sub_18__authentic、eb_gen_026_bird__edited、eb_gen_024_cat__edited、genimage 3aac7d1b__q95、autosplice__41587__edited、autosplice__55762__edited）、loss 10（genimage de2be2cc__q95、eb_gen_026_bird__original、eb_gen_024_cat__original、genimage 161_adm_85__q95、genimage Glide__q95、genimage 9e37e39__q95、mnw Firefly__q95、mnw Seedream__q95、autosplice__63067__authentic、columbia canonxt_sub_15__edited；其中除 Glide 的 Not tampered→Tampered 与 columbia15 的 Tampered→Uncertain 外多为 Not tampered→Uncertain），净−2。A1-Fix 局部 FP 共5例：autosplice__51724__authentic（Real→Fake/Tampered，新增）、genimage Glide__q95（新增）、eb_gen_081_ostrich__original（Fake 未编辑→Tampered，新增）、genimage SD15__836_sdv5_00039__q95（Fake 未编辑→Tampered，A0 已 FP）、mnw DIV2K_valid_HR__0824__q95（Real→Fake/Tampered，A0 已 FP）。定位：label_right_loc_right 9→11，label_right_loc_wrong 0→2，loc_hit 9→11。

### 2.3 调查行为、采纳与成本（view60 `full60_summary.json`）
- 行为：first_tool probe56/trufor4 不变；首裁前已局部测量 19→**31**；首裁仅 PROBE 41→**29**（uncertain31→22/not tampered8→6）；首裁前主动补测 calls15→**28**（samples15→27）；post-verdict自主2→3（总17→31）；LAST CHECK反馈85→**67**事件（samples52→50）、checks111→**77**、retest calls47→**30**（samples44→28）；PIM measurements 8→6（A0 trigger last_check_retest6+post_verdict_autonomous2；A1 last_check_retest2+post_verdict_autonomous3+proactive_investigation1；call attribution A0 review6/model_auto2，A1 review2/model_auto4），dual_local8→6，pim_before_trufor0；format retries/truncated2→6；duplicate/invalid/unavailable/unexecuted/budget/forced/protocol全0。
- 严格候选采纳：A0 候选152严格采纳11（旧审计26过计15），strong18/样本16采纳7/7；on-GT strong 7采6=**85.71%**，非编辑区strong11采1=9.09%（off-target edited2采0，unedited9采1=11.11%）；中低可靠高响应25/17采2（onGT5采1/offGT20采1）；PIM高响应3采0。A1-Fix 候选149严格采纳18（旧审计40过计22），strong17/样本16采纳10/10；**on-GT strong 7采7=100%**，非编辑区strong10采3=**30%**（off-target edited2采1=50%，unedited8采2=25%）；中低可靠高响应26/17采5（onGT6采3/offGT20采2）；PIM高响应4采4。强证据采纳提高同时非编辑区误采升高。
- 上下文/工程：60图 context integrity 257 calls/0 violations；prompt render 257 calls/524 attachments/0 bad；A0 paired 60 首轮 prompt/output逐字相同（差异从 call2）；0 silent report rewrite、0 validation failure、synthesis60/60。
- 成本：investigation input 4,790,606→**4,180,041**(−12.75%)，visual 850,800→**693,731**(−18.46%)，generated 108,116→**97,206**(−10.09%)；synthesis input531,515→525,393、gen13,219→13,336；model_call_attempts 281→**257**（−8.54%），all perf calls 341→317；model turns mean 4.65→4.18、expert calls124→121(2.07→2.02)；elapsed total8875.2→**7810.7s**(−12.0%，mean147.9→130.2/median130.5→119.4/P90 207.0→222.8)；wall2402.2→**2194.0s**(−8.66%)，吞吐89.92→**98.45 records/h**(+9.48%)；prefix hit inv .8297→.8153/all .7599→.7390；GPU peak49,092.1MB不变、util 96.95→96.65；TTFT mean1.0368→0.9959s。

## 3. §14.193 跨域 80 图 B0(main fbe1c65b) vs B1(A1-Fix) 配对

### 3.1 数据组成与运行
- 80图冻结集合（`cross_domain80/composition.json`）：原 Pilot50（FakeFlickr20、COVERAGE10、OpenForensics8、DocTamper8、CORD4观察）+ 标准化 supplement30（AIForge-Doc-v2 12、FFHQ-FM-GAN10、FFHQ-FM-Diffusion8）。主指标76（排除CORD4）：Real25/Fake51，局部Tampered46/Not tampered30，冻结分组 R25/G5/T41/E5，mask非空46。eval30 使用 §14.173 标准输入：14张重缩放→JPEG-q95（掩码最近邻同步）、16张字节一致，使用匹配 `cache/` 与 `probe_cache.json`；pilot50 复用原冻结输入/cache/probe_cache（未改）。
- 四批配对：pilot50 batch1 25、pilot50 batch2 25、eval30 batch1 15、eval30 batch2 15；B0=main `fbe1c65b` worktree `/root/autodl-tmp/innovation_project_a0_14189`；B1=A1-Fix（`7fc5e05b` 运行时）当前分支；每批单独启动 vLLM0.35.0；B0 80/80、B1 80/80，**0失败、0 OOM**；wall（批 wrapper）：B0 3526.44s、B1 3280.29s（另 B1 1002 hotfix 单样本重跑77.71s）。
- **B1 hotfix2 单样本**：1002b0012ba52394e29a（DocTamper，truth Fake/Tampered）在旧版因合法引用被误报 correction_failed；用 `7fc5e05b` 重跑得 Real/Not tampered（与旧 raw 输出相同）、accepted/pass/synthesis completed；旧失败 trace/record 归档 `B1_A1Fix/pilot50/archive_pre_hotfix_1002/`。其余 B1 pilot50 49条与 A1-Fix 60 图均无 validation-trigger 路径（检查 0 其他 ledger 缺陷），提示/策略不变，未重跑。

### 3.2 80图检测（主指标76，raw=formal，B0/B1 全部 accepted，0 system failure）
| 指标 | B0 main | B1 A1-Fix | 变化 |
|---|---:|---:|---:|
| overall 正确/准确率 | 40/76 (.5263) | **43/76 (.5658)** | +3 (+3.95pp) |
| overall abstain / error | 4 / 32 | 2 / 31 | −2 / −1 |
| Real FP / Real abstain | 0 / 3 | 0 / 2 | 0 / −1 |
| local 正确 | 37/76 | 36/76 | −1 |
| local TP / FP / FN / uncertain | 11 / 0 / 35 / 11 | 10 / 0 / 36 / 11 | −1 / 0 / +1 / 0 |
| edited abstain / unedited abstain | 7 / 4 | 7 / 4 | 0 / 0 |
| Precision / Recall / F1 | 1.0 / .2391 / .3859 | 1.0 / .2174 / .3572 | 0 / −.0217 / −.0287 |
| edited detection / unedited FP rate | .2391 / 0.0 | .2174 / 0.0 | −.0217 / 0 |
| loc_hit / bbox IoU / mask IoU | 9/46(.1957) / .1432 / .1200 | 9/46(.1957) / .1262 / .1124 | 0 / −.0170 / −.0076 |
| both correct | 33 | 33 | 0 |

- B0/B1 变化（`extras.json`）：24样本标签变化；overall gain5/loss2（净+3），local gain7/loss8（净−1）。
  - overall gain：779d011a AIForge Fake/Tampered、46335ce8 FFHQ-FM-GAN Fake/Tampered、26d2a7d1 FFHQ-FM-GAN Fake/Tampered、b0b0e12a/8f4d24a2 FFHQ-FM-Diffusion Real/Not tampered；overall loss：a0ed14a3 FakeFlickr Real/Not→Uncertain/Uncertain、d079f9cf COVERAGE Fake/Tampered→Real/Not tampered。
  - local gain 7：b705aa63（FakeFlickr，Fake/Not tampered 的 local Uncertain→Not tampered）、46335ce8 与 26d2a7d1（FFHQ-FM-GAN，Real/Not→Fake/Tampered）、8f4d24a2（Diffusion，Uncertain/Uncertain→Real/Not tampered）、779d011a（AIForge-Doc-v2，Real/Not→Fake/Tampered）、a9135747（AIForge-Doc-v2，Real/Uncertain→Real/Not tampered）、9b01b82a（Diffusion，Real/Uncertain→Real/Not tampered）。local loss 8：a0ed14a3、3a0c3df5（FakeFlickr 的 real Not tampered→Uncertain）、4cbee47a、70706d64（FakeFlickr Tampered→Uncertain）、d079f9cf（COVERAGE Tampered→Not tampered）、11875088（COVERAGE Tampered→Not tampered）、bce101d0（Diffusion Real Not tampered→Uncertain）、8fa83521（AIForge Real Not tampered→Uncertain）。其余标签变化（36afe023、b2ca7469、c1fb228d、7f1614ff、81a965c7、b0b0e12a、035e251a、9d623479、d63c8cc7 等）未改变对应正确性类别；具体见 `analysis/extras.json` 的 24条 changes 列表。

### 3.3 分数据集/内容类型（主指标76；格式：overall 正确、local 正确、TP/local Uncertain）
| 数据集 | n | B0 overall/local/TP/unc | B1 overall/local/TP/unc |
|---|---:|---|---|
| FakeFlickr | 20 | 12 / 11 / 2 / 4 | 11 / 8 / 0 / 6 |
| COVERAGE | 10 | 7 / 7 / 2 / 1 | 6 / 5 / 0 / 0 |
| OpenForensics | 8 | 5 / 5 / 5 / 2 | 5 / 5 / 5 / 1 |
| DocTamper | 8 | 1 / 1 / 1 / 0 | 1 / 1 / 1 / 0 |
| AIForge-Doc-v2 | 12 | 7 / 6 / 1 / 1 | 8 / 7 / 2 / 2 |
| FFHQ-FM-GAN | 10 | 5 / 5 / 0 / 0 | 7 / 7 / 2 / 0 |
| FFHQ-FM-Diffusion | 8 | 3 / 2 / 0 / 3 | 5 / 3 / 0 / 2 |
| CORD(观察,不计76) | 4 | — | — |

- 内容类汇总（主指标76；CORD4观察记录不计入这三类）：natural(30=FakeFlickr20+COVERAGE10) B0 overall19/local18/TP4/unc5 → B1 17/13/0/6；face(26=FFHQ-FM-GAN10+Diffusion8+OpenForensics8) B0 13/12/TP5/unc5 → B1 **17/15/TP7/unc3**；document(20=DocTamper8+AIForge12) B0 8/7/TP2/unc1 → B1 **9/8/TP3/unc2**。**收益集中在 face 与部分 AIForge 文档，自然/COVERAGE/FakeFlickr 受损；DocTamper 仍极弱（1/8）**。
- 人脸关键样例：FFHQ-FM-Diffusion `21781`(d65c4d28) B0/B1 均 Real/Not tampered（truth Fake/Tampered，TruFor/PIM 候选均命中但未采纳）；`41624`(1a4ee05b, resized) B0/B1 均 Real/Not tampered（无专家命中）；`10454`(9d623479) B0 Fake/Uncertain→B1 Fake/Not tampered（漏）；`48896`(035e251a) Real/Not→Real/Uncertain；Real `54652`(b0b0e12a)/`60442`(8f4d24a2)/`1373`(9b01b82a) B1 改善为 Real/Not tampered；FFHQ-FM-GAN `3108`(46335ce8) 与 `39674`(26d2a7d1) B1 新增 Fake/Tampered；`24564`/`9442`/`41624` 仍漏。人脸类 overall+4、local+3、TP+2，无新增 FP。
- 文档关键样例：DocTamper 仅 `SCD_000006618`(d721a0f0) 两臂正确 Fake/Tampered（TruFor/PIM/CAT 命中），其余7/8漏（多数专家/模型 Real/Not tampered；`SCD_000016343`(3ff4b93e) TruFor/PIM 命中仍未采纳；`SCD_000006825`(163d58d9) 与 `FCD_000001820`(fa1c3daa) PIM 命中未采纳；CAT 命中1/8）；AIForge-Doc-v2 B1 新增 `wildreceipt_9823...`(779d011a) Fake/Tampered 正确（B0 Real/Not；TruFor 命中），`7a272a22` 两臂正确 Fake/Tampered（TruFor/PIM/CAT 命中）；`xfund_00720`(18fcfac2，resized) 与 `xfund_00011`(93dbae41，resized) 仍漏且无专家命中，`sroie_X51005757353`(3c8f31eb) TruFor 命中仍未采纳；AIForge overall7→8、local6→7、TP1→2。DocTamper vs AIForge 分开看均存在专家/采纳双瓶颈，CAT-Net 对文档帮助有限（见 §3.5）。

### 3.4 专家能力 vs 模型采纳归因（主指标76）
编辑46图 7 类穷尽归因（B0 → B1）：`expert_localized_adopted_correct` 8→8；`expert_localized_label_right_location_miss` 2→1；`expert_localized_not_adopted` 25→26；`expert_high_mislocalized_model_correct` 1→1；`expert_high_mislocalized_model_miss` 10→10；`expert_no_detection_model_correct` 0→0；`expert_no_detection_model_miss` 0→0。→ TruFor/PIM 至少一个 map-high 命中 35/46（76.1%），但模型仅 TP10（B1）/11（B0），**26 张“专家定位正确但模型未采纳”**是局部主瓶颈；另有 10 张专家高响应但定位错误（模型仅1张仍判对）；专家完全无响应 0（全图/候选 map high 存在），不是“无信号”。
未编辑30图 4 类（B0 → B1）：`correct_rejection_expert_hotspot` 26→26；`correct_rejection_no_expert_hotspot` 0→0；`false_positive_tampered` 0→0；`abstention_or_system_failure` 4→4。→ B1 未新增编辑图 FP/未编辑 Tampered；4 张未编辑图存在主动 Uncertain（B0：b705/8f4d 的 local Uncertain + a913/9b01 的 local Uncertain，其中 a913/9b01 总体 Real 正确；B1：a0ed/3a0c 总体 Uncertain + bce/8fa 总体 Real/local Uncertain；实际为 B0 2张Real+2张Fake/Not tampered，B1 2张Real+2张Fake/Not tampered且总体Uncertain），仍是可校准的过度弃权；B0/B1 均正确拒绝26张存在专家热区的未编辑图。
配对工具变化（`paired_effects`）：3样本增加工具、4样本减少工具、PIM 调用变化5样本：移除 TruFor 使 a0ed14a3/3a0c3df5 局部降级（a0ed 同时 overall Real→Uncertain）；移除 PIM 使 8f4d24a2 从 Uncertain/Uncertain→Real/Not tampered（改善）、7f1614ff 从 Uncertain→Not tampered（仍错）；增加 PIM 的 b0b0e12a 改善 overall Uncertain→Real，3f79aa1d/9680e51c 无标签收益。

### 3.5 CAT-Net 互补性、缩放效应与调查行为
- CAT-Net（独立历史测量，不接入 Agent 工具）：全80编辑46中 TruFor∪PIM hit 35/46、双专家均漏11、CAT hit11/46、**双专家均漏且 CAT 命中仅1例**（`f8a7288a50d142989b93` OpenForensics），三者均命中10、三者均漏10；现有命中+C(miss)=25。分库：OpenForensics CAT6/8、COVERAGE3/5、DocTamper1/8、AIForge-Doc-v2 1/6、FakeFlickr/FFHQ-GAN/Diffusion 0；CAT若被采纳在 B0/B1 最多各增加1张 local 正确。**结论/DTD建议**：CAT-Net 无图级分、依赖真实 JPEG DCT/量化表，对文档/人脸局部生成命中有限且与 TruFor/PIM 高重叠；不建议默认作为第四专家接入 Agent；仅可配置为文档/复制粘贴/人脸特定区域的门控复核或在离线人工审查中作 DTD 域补充，且需独立阈值/成本控制（历史成本 50+30 图均 .9–1.7s/图、峰值约26–27GB、权重915.5MB）。
- 缩放效应（eval30 subset14 resized / 16 unchanged；两臂）：B0 resized overall7/14、local6/14、TP0/7、专家hit4、CAT hit0；unchanged overall8/16、local7/16、TP1/8、专家hit8、CAT hit1。B1 resized overall9/14、local9/14、TP2/7、专家hit4、CAT hit0；unchanged overall11/16、local8/16、TP2/8、专家hit8、CAT hit1。→ B1 在 resized 组改善明显（overall+2/local+3/TP+2），但 resized 14张全部来自 FFHQ-FM-GAN/AIForge xfund，与 unchanged 的数据集/内容分布不同，**不能作纯因果缩放效应**；仅可确认标准化输入与缓存一致、resized 上 CAT/专家仍受 JPEG/DCT 影响，后续需保留 `resized` 标记分层汇报。
- 调查行为（主指标76，B0→B1）：first_tool 均 probe76；executed_order B0 74 probe+trufor/2三专家 vs B1 71 probe+trufor/3三专家/2 probe-only；首裁前已局部测量 13→**18**；首裁仅 PROBE/在局部测量前首裁 63→**58**（Probe-only uncertain30→31，not tampered33→27）；首裁前主动补测 calls 13→**18**（samples13→18）；post-verdict自主0→2（总13→20）；PIM调用 samples2→3（B0 last_check_retest2；B1 last_check1+post_autonomous2）；dual_local2→3；LAST CHECK反馈132→**120**事件（samples73→72）、checks158→**134**、retest calls65→**57**（samples63→56）；feedback turns287→274；format retries/truncated 9→7。
- 80工程/验证：B0/B1 均 80/80 accepted、0 system failure、synthesis80/80（主指标76：B0 validation pass74/pass_after2，B1 pass75/pass_after1）。input audit B0 376 calls / B1 357 calls：initial task 376/357、original loaded 376/357、**0 violations/0 load failures**。B0 主指标76报告 **76/76 带“工具状态：”自动前缀**（全80记录亦80/80均含此前缀），B1 **0/76**（全80亦0/80）前缀（主指标 report_check verbatim_preserved true）。B0 evidence_check findings 为旧 ledger 误报：bce101d0 2个 fabricated_value（把规则阈值0.75/0.60当会话不存在数值）经纠正后 pass_after_correction；7a272a22 1个 misattributed_value（probe raw 0.0861 被误绑到候选 c1），纠正反馈后仍 failed/correction_incomplete=evidence_reference_failed，但 B0 旧运行时未以此阻断最终接受（最终仍 Fake/Tampered、accepted、synthesis completed）；另有 formal verdict 标签冲突纠正 f71fdad7（主指标，local_tampered_overall_not_fake，pass_after_correction）及 CORD 记录 de90d02a。B1 A1Fix 无 ledger 数值/归属误报，仅 1 个 objective measurement_state finding（b705aa63，measured_tool_claimed_unmeasured，纠正后 pass_after_correction，最终 accepted），0 validation_failed、0 extra_final_only。主指标76中 B1 objective_facts 中间校验共197次/32个带issue的check/30个session（issue 计数 local_judgment_without_measurement27、fabricated_expert_result2、measured_tool_claimed_unmeasured2、local_measured_claimed_unmeasured1、unsupported_rule_threshold1；均为中间候选，最终 objective status pass76/76，0 adopted issue）。hotfix2 1002 重跑后 accepted（输出与旧 raw 相同 Real/Not tampered，truth Fake/Tampered，计入正式错误而非 system failure；旧失败trace/record已归档）。

### 3.6 80图成本（主指标76；all80见括号）
| 指标 | B0 main | B1 A1-Fix | 变化 |
|---|---:|---:|---:|
| investigation input tokens | 6,236,311 (all80 6,556,366) | 5,919,023 (6,243,457) | −5.09% (−4.77%) |
| generated tokens | 147,267 (154,125) | 126,667 (135,197) | −13.99% (−12.28%) |
| synthesis input / gen | 653,185 / 16,904 | 652,220 / 17,225 | −0.15% / +1.90% |
| model call attempts / turns mean | 376 / 4.829 | 357 / 4.605 | −5.05% |
| expert calls total/mean | 154 / 2.026 | 153 / 2.013 | −0.65% |
| format retries / truncated | 9 / 9 | 7 / 7 | −2 / −2 |
| elapsed total / mean / median / P90 | 11,369.5s /149.6/133.2/219.2 | 10,061.7s /132.4/125.4/200.2 | −11.5% / −11.5% / −5.9% / −8.7% |
| batch wall sum (4批 wrapper) | 3,526.44s | 3,280.29s (+77.71 hotfix rerun) | −6.98% (−4.78%含重跑) |
| throughput (80图) | 81.67 图/h | 87.80 图/h (含重跑85.77) | +7.50% (+5.02%) |
| prefix cache hit (perf calls) | .7653 | .7585 | −0.68pp |
| GPU util weighted / peak VRAM | 97.13% / 49,092.1MB | 96.68% / 49,092.1MB | −0.45pp / 0 |

## 4. 统一审阅工作台（§9）

- `sft_data/deep_a1_validation_fix_14191_20261224/workbench_14191.html`（13MB，内含 140 卡片：60图 A0 main vs A1-Fix + 80图 B0 main vs B1 A1-Fix；资源均相对路径 `workbench_assets_14191/`，869 个缩略图/占位文件；HTML 内 **980 src 引用 / 795 唯一资源，0 missing**）。
- 每案例并排展示：原图+GT mask+每版本 suspicious_regions 覆盖（蓝/红框，可点击放大）、GT mask、TruFor anomaly、TruFor reliability、PIM response、CAT-Net heatmap（80图存在时；60图与缺失为占位）；下方两版本各自工具顺序/首裁/最终 verdict/local/certainty/objective issues/validation-adoption报告生成状态/完整 report/synthesis/reasoning/suspicious_regions/candidates（含 per_source 响应/可靠性）/可展开完整对话（逐条 role+原文）。
- 筛选/标签：范围60/80、数据集、内容类(natural/face/document)、真值、变化/问题标签、专家调用模式、关键字；优先级标签覆盖 newly_correct(19)、new_miss_or_degraded(18)、local_improved(15)、local_degraded(18)、Real_FP(3)、label_correct_location_wrong(3)、expert_localized_model_rejected(29)、catnet_supplement(1)、document(20)、face(26)、objective_issue(44)、both_wrong_or_failed(41)。工作台自检脚本可复现：`scripts/build_workbench_14191.py`。

## 5. 测试、产物与停止点

- **测试**：新增 binding 17项、final_status/metrics 10项、controller集成2项；最终全量 pytest：`sft_data/deep_a1_validation_fix_14191_20261224/pytest_full_14193.log` → **2186 passed, 6 skipped, 2 warnings in 87.97s**；hotfix后 targeted 140 passed。
- **产物**：`REPORT_14191.md`、`REPORT_14192_14193.md`（本文件）、`offline_validation.json`、`offline_replay_14189/`、`analysis_60/`、`view60/analysis_view60/`、`A1Fix_60/`（16+remaining44两批）、`cross_domain80/`（B0_main/B1_A1Fix各4批、manifests、logs、analysis/summary.json+extras.json+attribution csv、rerun_1002_hotfix、archive_pre_hotfix_1002）、`workbench_14191.html`+`workbench_assets_14191/`、`progress.jsonl`/`progress.txt`、`PROGRESS_{16,60,PAIR1..4}.md`。
- **阶段提交**：`9b9f8227`（工程+离线）、`2a17320c`（16）、`bb35bc9e`（60）、`7fc5e05b`（hotfix2）、`a907d1c7`（pair1）、`3c74e7af`（pair2+hotfix重跑）、`a332a062`（pair3）、`e980f7e3`（pair4）；节点5报告/工作台/文档最终提交见 HEAD。按约定未执行 `git push`；推送命令：`git push origin codex/deep-a1-validation-fix`。
- **停止点**：60+80已完整完成；**不合并 main、不运行原200/新260/千图、不开展 SFT**，等待用户复核。

## 6. 关键限制

- 60/80 均小样本（60：Real24/Fake36、edited18；80主指标76：Real25/Fake51、edited46；CORD4仅观察）；Resized confound、Crowd/域外未覆盖；显著性未做统计检验。
- §14.193 B0/B1 差异来自主基线 fbe1c65b → A1-Fix（含§14.188/14.189/14.191）；不能单独把性能差全归因于 ledger 修复；16图 A1 original vs A1-Fix 逐字一致仅证明干净轨迹不受本轮修复影响。
- A1-Fix 60图运行于 `9b9f8227`，B1 pilot50 运行于 `9b9f8227`/`a907d1c7`（仅文档/脚本差异），B1 1002 在 `7fc5e05b` 重跑；其余 B1 pilot50 与 60 无 validation-trigger 路径，推理提示/策略代码未变；1002 真实标签仍错误（Real/Not tampered vs Fake/Tampered），修复只消除错误校验失败并保留其正式错误计入。
- 历史 1340 回放只校验判定逻辑，不是新推理结果；历史 57 纠正案例、1111 轮子集有重叠，按来源分别报告，未累加为独立样本。
- 运行中 CAT-Net 仅复用历史独立测量，不进入 Agent 工具；PIM 无可靠性图、图级分缺失；部分 expert map 源与记录来自旧缓存，跨域复用按数据集隔离。

## 7. 最终 10 问

1. **数值归属修复是否生效，真实错误值与空间错误是否保留？** 是。024 original PROBE 0.7546 不再被后置候选 c1 误绑，TruFor c1 0.830 正确读取；原真实空间错误 `same_region_citation`/`evidence_candidate_mismatch` 仍触发；历史1340/3042回放（见§1）净移除15 misattributed_value+8 misattributed_field（含6条hotfix2括号阈值误报），唯一新增是 malformed JSON 026_bird 的真实 region_citation，无新增合法引用误报；真错误值/候选不存在/错误专家/阈值测试仍触发。hotfix2 修复了 B1 1002 的合法“概率0.251（低于其诊断阈值0.5）”误报，且原输出错误标签仍保留/正式计错。
2. **原始模型口径与系统正式有效口径是否分开？** 是。`final_status_14191/1` 区分模型提交/合法/主动Uncertain/校验通过/接受/failure_category/correction/budget/synthesis；`dual_metrics_14191/1` 同分母输出 raw 与 formal valid；A2 16 从 raw overall11 更正为 formal10、system failure1；60/80 全部 accepted 且工程失败0，因此本轮60/80 raw=formal，但口径模块已具统一能力；synthesis 单列 report_generation_failed，接受但 synthesis 失败保留检测指标。
3. **§14.189 局部/主动改进是否在完整60保持？** 部分保持并出现权衡：相对 main A0，A1-Fix overall 50→51、TP9→13、FN9→5、Recall .50→.7222、F1 .6207→.7222、bbox IoU .3765→.4750、mask IoU .3271→.4047、loc_hit9→11；但 local 正确38→36（FP2→5；局部正确性变化18张=8 gain/10 loss，loss含9张未编辑/whole-gen转Uncertain或错标及columbia15 edited Tampered→Uncertain），精确率 .818→.722；主动行为显著增加（首裁前局部测量19→31、仅PROBE41→29、首裁前主动补测15→28、LAST CHECK retest47→30、PIM measurements8→6）；强证据onGT采纳85.7%→100%但非编辑区strong误采9.1%→30%。检测收益并非单调。
4. **A1-Fix与main在60图的具体变化？** 26样本标签变化（9 verdict +23 local；正确性变化为18局部/7总体）：overall +4 gain（44747 authentic Uncertain→Real、Glide Uncertain→Fake、62b0de4a Uncertain→Real、41587 edited Real→Fake/Tampered）−3 loss（9e37/63067 authentic Real→Uncertain、columbia15 edited Fake/Tampered→Uncertain）；local +8 gain（67476 authentic/edited、columbia kodakdcs330_sub_18 authentic、026 bird edited、024 cat edited、genimage 3aac、41587 edited、55762 edited）−10 loss（de2be2cc、026 original、024 original、161_adm_85、Glide、9e37、Firefly、Seedream、63067 authentic 转Uncertain或Tampered；columbia15 Tampered→Uncertain）；新增local FP（A1共5例：51724 authentic、Glide、081 ostrich original为A1新增；836 SD15、DIV2K 0824为A0已有）。详表见 `PROGRESS_60_14192.md`/`view60/analysis_view60/label_changes_60.json`。
5. **文档、人脸与跨域泛化是否获得收益？** 80图总体 overall +3（40→43/76）、abstain4→2、Real FP0；face 13→17、local TP5→7（FFHQ-FM-GAN 3108/39674新增正确、Diffusion多张Real改善；21781/41624仍漏）；document 8→9、local TP2→3（AIForge 779d新增正确；DocTamper仍1/8）；natural 19→17、FakeFlickr/COVERAGE局部TP下降，local IoU .143/.120→.126/.112；因此泛化收益集中部分人脸/AIForge文档，但自然域及DocTamper/部分人脸仍明显不足，不能称全面泛化提升。
6. **主要瓶颈是专家、调查、采纳还是弃权？** 编辑46中专家定位 hit35（76.1%），专家完全无响应0；专家高响应定位错误10（模型仅1对）；专家定位正确但模型未采纳26（+1 label right location miss），模型TP仅10/11；调查：首裁前已局部测量仅13→18/76、仅PROBE首裁63→58、PIM仅2→3、LAST CHECK retest65→57；弃权：local Uncertain11（edited7/unedited4）两臂相同。最大可修复瓶颈是**模型证据采纳/视觉解释与过度弃权**，其次是**专家定位（尤其DocTamper/FFHQ-GAN/Diffusion）与调查时序/PIM价值门控**；不是“缺测量信号”或单纯增加工具调用；CAT-Net仅补1例，不支持作为万能第四专家。
7. **CAT-Net 是否能补足缺失定位/给DTD建议？** 历史独立CAT-Net在46编辑命中11/46，但与TruFor/PIM重叠25+10=35/46中仅补双专家都漏的1例（f8a... OpenForensics）；按数据集 OpenForensics6/8、COVERAGE3/5、DocTamper1/8、AIForge1/6、FakeFlickr/FFHQ-GAN/Diffusion0；若采纳最多+1 local correct。无图级分、依赖真实JPEG DCT/量化表；结论：不应默认作为Agent第四工具，仅在文档/复制粘贴/人脸高不确定门控复核或离线审查作DTD补充，需控制阈值/成本/显存（915.5MB权重、峰值~26–27GB、单图0.9–1.7s）。
8. **尚存工程问题？** A1-Fix 60/80全部 accepted/0 validation failure/0 system failure、0 silent report rewrite、0 input-context violations；B0旧代码仍见2个样本的旧ledger误报（2 fabricated+1 misattr）、7a272 legacy evidence_check failed仍被接受、报告工具状态前缀76/76，B1已0前缀、仅1次measurement_state纠正（b705 pass_after）；主指标76中 B1 objective_facts 中间校验197次/32个issue check/30 sessions（issue 数 local_judgment_without_measurement27等；最终objective pass76/76、0 adopted issue），B0旧evidence_check 7a272因legacy误报failed但未阻断接受也说明旧校验口径不一致；hotfix2表明ledger role启发式仍有边界；PIM/本地专家缓存/旧兼容规则/ReviewPlanner等长期条目未迁；60图local正确−2与format retry 2→6、80图local TP−1与9→7；局部精确率/非编辑区强候选误采较main升高；这些应在后续工程清理与提示/策略阶段继续跟踪，但不能用控制器硬改标签掩盖。
9. **是否推荐 A1-Fix 作为下一步 200/260 的 Base？** **有条件推荐**：A1-Fix 在工程/状态/指标口径上更可审计（统一final_status、双口径、无静默改写、保留原图/任务0违规），60图 overall/F1/召回/定位/效率提升，80图 overall/face/AIForge改善且无Validation/系统失败；但80图local TP−1、自然域下降、DocTamper仍弱、60图local正确−2/FP+3/非编辑区强候选误采升高，说明并非全面优于main。建议以A1-Fix作为下一轮200/260的候选Base并保留main对照、以双口径统计和人工工作台复核；若只允许单一Base且目标偏局部精确率，则需先针对非编辑区强候选误采与过度弃权做提示/采纳校准；无论如何不把本轮工程修复等同检测能力跃升，SFT/额外数据仍需独立hold-out。
10. **哪些留给SFT，哪些留给提示修复？** 留提示/策略/工程：证据采纳与拒绝的校准（强/中低候选、非编辑区热区、水印/自然解释、不同专家冲突）、PIM路由/价值门控、过度弃权与主动调查规则、文档/人名/水印知识的可解释规则、CAT-Net gated使用说明、客观事实/状态校验与度量口径持续自动化；这些主要通过提示统一、少量确定性校验和候选/调查策略迭代可改进。留SFT：模型系统性视觉/领域先验（DocTamper文字篡改、FFHQ-Diffusion/GAN人脸编辑定位、自然图与生成图边界）、复杂多专家采纳/反证/拒答轨迹、JSON坐标/证据引用与少样本推理风格；需独立验证集防泄漏，且SFT前先固定A1-Fix+统一评测与工作台审核。
