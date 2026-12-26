# BENCHMARK2000_PLAN — §14.200.1 2000图正式评测配额可行性与建议分配方案

- 生成时间：2026-12-26T15:24:37+08:00；本文件为**盘点可行性与建议方案**，不冻结样本、不修改Base/配额原则、不运行模型/专家/SFT、不下载数据、不合并main。
- 设计目标（不变）：整图生成标准400（R200/G200） + 局部篡改标准600（R250/T350） + 跨领域泛化1000（R350/G200/T300/E150） = **2000（R800/G400/T650/E150）**。
- 原始来源/模块缺口（严格隔离、未替补）：**M1缺33（GenImage严格隔离仅47/80）；M2缺180（CASIA80+DSO-1 60+NIST16 40）；M3缺100（TGIF2等100；AutoSplice可覆盖原150但被建议下调）**；原始总缺口 **313**。
- 建议分配（经本地替补/调整）可达到 **2000（R800/G400/T650/E150）**，并且跨域完全未使用数据来源 **400张**（达到“至少400”）；可选升级方案可达500张（替换FakeFlickr非E100）。所有调整不改变模块总数与R/G/T/E真值总量。

## 1. 核心表2：2000图计划配额与缺口表（按模块/来源桶）

> 目标R/G/T/E拆分是对用户来源配额的**建议拆分**（用户原配额未逐源指定R/G/T/E）；`建议`为实现总量与未使用来源目标的推荐分配；`行缺口`为原目标未由本桶本地库存满足的部分（不含下一行替补）；`置换前原始缺口`为总体盘点缺口。完整24行含替补行见 `quota_feasibility.csv` / `quota_feasibility.json`。

| 模块 | 来源/桶 | 目标合计 | 目标R/G/T/E | 建议R/G/T/E | 建议合计 | 行缺口 | 原始缺口 | 状态 | 建议处理 |
|---|---|---:|---|---|---:|---:|---:|---|---|
| M1_whole_generation_400 | GenImage | 80 | 40/40/0/0 | 19/28/0/0 | 47 | 33 | 33 | strict_isolated_short | 严格隔离（排除直接历史使用1198 + SFT训练划分8529）后仅剩47（19R+28G）；缺33，见替补行。若用户确认可使用旧split no_known_use 8024（其中含大量未直接使用的train/test源），可放宽，但需声明SFT划分风险。 |
| M1_whole_generation_400 | substitute_unseen_whole | 0 | 0/0/0/0 | 21/12/0/0 | 33 | 0 | 0 | substitute_for_GenImage_gap | 用未见来源补足GenImage缺口33：21R来自WildRF（未见历史）、12G来自Chameleon（未见历史，source-id与主桶不重复） |
| M1_whole_generation_400 | Synthbuster | 80 | 40/40/0/0 | 40/40/0/0 | 80 | 0 | 0 | feasible | 40G之一来自63候选（9生成器，每类约4-5张）；40R取自RAISE-1k（避开12个与Korus重叠stem） |
| M1_whole_generation_400 | Chameleon | 80 | 40/40/0/0 | 40/40/0/0 | 80 | 0 | 0 | feasible | 40R+40G，从26033未使用图像中按内容预览平衡选择；无mask/无内容标签 |
| M1_whole_generation_400 | AIGI-Bench | 80 | 40/40/0/0 | 40/40/0/0 | 80 | 0 | 0 | feasible_near_capacity | 本地仅56R+56G（4生成器x14对）；40R+40G可满足，G余量16 |
| M1_whole_generation_400 | WildRF/SynthWildX | 80 | 40/40/0/0 | 40/40/0/0 | 80 | 0 | 0 | feasible_WildRF_only | WildRF alone满足80（R40+G40；另替补行用WildRF 21R用于GenImage缺口）；SynthWildX未本地，影响小（可选D类补） |
| M2_local_tamper_600 | Columbia | 60 | 31/0/29/0 | 31/0/29/0 | 60 | 0 | 0 | feasible_with_mask_caveat | 31R+29T从不同文件名/避免spliced与auth同源风险；使用edgemask仅作弱区域/边界mask，不当作精确二值mask |
| M2_local_tamper_600 | CASIA-v1plus | 80 | 30/0/50/0 | 0/0/0/0 | 0 | 80 | 80 | missing | 本地缺失；官方站不可用，需D类手动/授权获取（见missing_datasets.csv）；或用替补行180中的60R+120T替代 |
| M2_local_tamper_600 | COVERAGE | 60 | 25/0/35/0 | 25/0/35/0 | 60 | 0 | 0 | feasible | 从70个未用base中各选不同base的25R+35T（60个不同base<=70）；每对3种mask |
| M2_local_tamper_600 | DSO-1 | 60 | 20/0/40/0 | 0/0/0/0 | 0 | 60 | 60 | missing | 本地缺失，需D类（无独立官网，HiFi-IFDL/聚合包）；或以替补行替代 |
| M2_local_tamper_600 | Korus | 60 | 30/0/30/0 | 30/0/30/0 | 60 | 0 | 0 | feasible | 从220 pair中取60个不同base（30R+30T）；4相机各约15；验证SHA256；注意12个RAISE与Synthbuster重叠 |
| M2_local_tamper_600 | IMD2020 | 80 | 45/0/35/0 | 45/0/35/0 | 80 | 0 | 0 | feasible | 414原始底图中选80个不同folder（45R+35T），避免同folder多edit共享底图；2010 mask像素级 |
| M2_local_tamper_600 | CoCoGlide | 80 | 50/0/30/0 | 50/0/30/0 | 80 | 0 | 0 | feasible | 512 complete pairs中选80个不同COCO id（50R+30T）；mask像素级；内容类别来自COCO文件名 |
| M2_local_tamper_600 | OpenForensics | 80 | 9/0/71/0 | 9/0/71/0 | 80 | 0 | 0 | feasible_adjusted_split | 原配额若按R/T比例需~33R但Val仅9张Real-only；调整为9R+71T（保留80）；T从7281未用fake图选，polygon mask需栅格化 |
| M2_local_tamper_600 | NIST16 | 40 | 10/0/30/0 | 0/0/0/0 | 0 | 40 | 40 | missing | 本地缺失，NIST OpenMFC注册/许可获取（D类）；或以替补行替代；高分辨率mask |
| M2_local_tamper_600 | substitute_local_unseen | 0 | 0/0/0/0 | 60/0/120/0 | 180 | 0 | 0 | substitute_for_missing_CASIA_DSO_NIST | 用未见本地数据补缺180：IMD2020 +40R+20T（新增60 base）、CoCoGlide +20R+40T（新增60 base）、Korus +60T（新增60 base），均与主桶及彼此base不重复；替补后仍满足R250/T350 |
| M3_cross_domain_1000 | FakeFlickr | 150 | 30/40/30/50 | 30/40/30/50 | 150 | 0 | 0 | feasible | 915未用source groups：bucket内R30/G40/T30/E50；E专项另用40个不同FakeFlickr source groups（合计源使用190，E共90，全部不同source_id）；T/E使用pixel mask；G/T/E按base/editor均衡 |
| M3_cross_domain_1000 | AutoSplice/TGIF | 150 | 60/0/90/0 | 20/0/30/0 | 50 | 100 | 0 | adjusted_down_for_unseen | 推荐配额由150降至50（R20+T30）：AutoSplice未用base193（146 forged）可支持；全部AutoSplice base位于历史SFT候选池/dev/eval，若严格把全部candidate val也计为保留仅1 base；释放100用于未见来源扩展行（见下）；TGIF… |
| M3_cross_domain_1000 | TGIF2等 | 100 | 0/100/0/0 | 0/0/0/0 | 0 | 100 | 100 | missing_substituted | TGIF2本地缺失（C类public GitHub，271k fake COCO/FLUX等）；不下载时由下一行未见来源G100替补；若下载可替换替补并增加text-guided inpainting多样性 |
| M3_cross_domain_1000 | substitute_TGIF2_unseen_G | 0 | 0/0/0/0 | 0/100/0/0 | 100 | 0 | 0 | substitute_for_TGIF2 | 未见来源G100：Chameleon50 + WildRF30 + Synthbuster10 + AIGI10（与各自标准模块source-id不重复）；均历史未使用数据集；注意AIGI/Synthbuster G容量紧张(分别余6/13) |
| M3_cross_domain_1000 | E专项(生成底图再编辑) | 100 | 0/0/0/100 | 0/0/0/100 | 100 | 0 | 0 | feasible_partial_EditBench+FakeFlickr | EditBench isolated仅60 source pairs（原120，历史用60）→取60 E；另40 E取FakeFlickr不同source groups（补足100）；总E=专项100+FakeFlickr bucket E50=150，E来源分EditBench60(Imagen… |
| M3_cross_domain_1000 | 人脸专项 | 150 | 60/0/90/0 | 60/0/90/0 | 150 | 0 | 0 | feasible | R60取FFHQ-FM-GAN pristine（未用id）；T90取FFHQ-FM-GAN50+Diffusion20+OpenForensics20（均未用且FFHQ id跨variants去重）；OpenForensics polygon栅格化；FFHQ GAN/Diffusion共享354… |
| M3_cross_domain_1000 | 文档专项 | 150 | 60/0/90/0 | 60/0/90/0 | 150 | 0 | 0 | feasible | R60=AIForge authentic + T60=AIForge forged（不同page_group，共120/3048）；T30=DocTamper Testing/SCD像素mask（不同id）；文档R/T充足，注意CORD不纳入计分 |
| M3_cross_domain_1000 | 网络传播与后处理 | 100 | 40/60/0/0 | 40/60/0/0 | 100 | 0 | 0 | feasible_unseen | 全部来自WildRF（未使用数据集）：test facebook/reddit/twitter原生社交传播图R40+G60；保持原生压缩/截图，不派生新后处理图；避开train/val/test重复源 |
| M3_cross_domain_1000 | 困难真实对照 | 100 | 100/0/0/0 | 100/0/0/0 | 100 | 0 | 0 | feasible_unseen_mix | 从未使用数据集真实图中选base不重复100R：Korus20+IMD20+CoCoGlide20+Synthbuster(RAISE)20+WildRF10+Chameleon10；含相机原生/社交/票据场景/自然图，具体困难类型(低照度/水印/反光等)需内容预览复核，当前库存无统一困难标签 |
| M3_cross_domain_1000 | 未见来源跨域扩展(替补AutoSplice缩减) | 0 | 0/0/0/0 | 40/0/60/0 | 100 | 0 | 0 | substitute_unseen_for_unseen_quota | 补足跨域未见来源400目标中的100：R40来自Chameleon20+WildRF10+Synthbuster10；T60来自CoCoGlide30+Korus30（base不重复）；来源仍全部未见数据集。若AutoSplice保持150，则跨域完全未见仅300，不满足≥400；故建议缩减Aut… |

### 1.1 模块汇总（替代后）

| 模块 | 目标合计 | 目标 R/G/T/E | 建议合计 | 建议 R/G/T/E | 原始缺口(未替补) | 替补后残余缺口 |
|---|---:|---|---:|---|---:|---:|
| SUMMARY_M1 | 400 | 200/200/0/0 | 400 | 200/200/0/0 | 33 | 0 |
| SUMMARY_M2 | 600 | 250/0/350/0 | 600 | 250/0/350/0 | 180 | 0 |
| SUMMARY_M3 | 1000 | 350/200/300/150 | 1000 | 350/200/300/150 | 100 | 0 |
| **TOTAL** | **2000** | **800/400/650/150** | **2000** | **800/400/650/150** | **313** | **0** |

## 2. 必要调整、替补与“完全未见来源”
1. **GenImage（80→47+33替补）**：严格排除直接历史使用1198+SFT训练划分8529后只余47（19R+28G），缺21R+12G；建议用WildRF 21R + Chameleon 12G替补（均为历史未见数据集，source-id与主桶不重叠）。若用户确认旧split no_known_use 8024可接受（其中许多源仅被划入旧train而非实际运行/训练），可放宽GenImage回80并取消33替补，但存在SFT划分污染风险，需用户明确决定。
2. **标准局部600（缺180）**：CASIA v1+缺80、DSO-1缺60、NIST16缺40；建议替补180=IMD2020 +40R+20T、CoCoGlide +20R+40T、Korus +60T（均历史未见、与主桶base不重复；容量：IMD用140/414原始base、CoCo 140/512、Korus120/220）；替补后标准模块R250/T350仍满足。若能由用户获取CASIA/DSO/NIST（D类），可替换替补提升传统copy-move/真实拼接/高分辨率与2009–2016年代覆盖。
3. **AutoSplice/TGIF 150→50**：AutoSplice严格剩193 bases（146 forged；若candidate val也保留仅1）且所有源均属历史SFT候选/dev/eval，不是未见来源；建议降为R20/T30=50（足够），释放100配额给“未见来源扩展100”（R40来自Chameleon/WildRF/Synthbuster，T60来自CoCoGlide/Korus，均未见、base不重复）。若用户坚持原150且要求跨域未见≥400，则只能从其他已见来源压缩更多或下载TGIF（C类）。
4. **TGIF2等100→本地未见G100替补**：TGIF2缺失（C类，github IDLabMedia/tgif-dataset，~271k fake，COCO val2017真实底图、SD2/SDXL/Firefly/FLUX1 SP+FR+mask）；建议替补G100=Chameleon50+WildRF30+Synthbuster10+AIGI10（避开各标准模块source-id；AIGI/Synthbuster G容量余量小，分别余6/13）。如未来下载TGIF2可替换此替补，增加text-guided inpainting与商业/FLUX生成器多样性。
5. **E150与EditBench/FakeFlickr**：E专项100=EditBench剩余60对(E)+FakeFlickr 40 E；FakeFlickr bucket内另E50 → 总E=50+100=150（EditBench60+FakeFlickr90；FakeFlickr source usage=150 bucket+40 E专项=190，其中E90、R30、G40、T30；所有source group不同、避免重复）。E来源跨2数据集、FakeFlickr 2基座×2编辑器；避免E集中于单一来源。
6. **人脸150/文档150**：人脸=FFHQ-FM-GAN R60 + T50、FFHQ-FM-Diffusion T20、OpenForensics T20（R60/T90；FFHQ GAN×Diffusion 354共享ID去重；OpenForensics polygon栅格化；排除历史已用）；文档=R60 AIForge authentic + T60 AIForge forged（不同page_group）+ T30 DocTamper Testing/SCD（R60/T90）；CORD不纳入计分，仅观察。
7. **网络传播100/困难真实100**：WildRF test（历史未见）R40+G60原生社交传播，不做新后处理派生；困难真实100从未见数据集base不重复选R100=Korus20+IMD20+CoCoGlide20+Synthbuster(RAISE)20+WildRF10+Chameleon10；**困难属性（低照度/水印/反光/截图/模糊）无标签，需§14.200.2预览/人工复核**。
8. **完全未见来源**：按推荐基线，跨域未见来源=TGIF2替补100+网络传播100+困难真实100+未见扩展100=**400**（来自Chameleon/WildRF/Synthbuster/AIGI/CoCoGlide/Korus/IMD共7个从未用于历史开发的独立数据集，source-id与标准模块不重复）；若需争取500，见 §2.1。

### 2.1 可选升级到跨域未见500（不下载、不改R/G/T/E总量）
- 将FakeFlickr主桶非E的R30/G40/T30（共100）替换为未见来源：G40来自Chameleon/WildRF/Synthbuster/AIGI，R30+T30来自CoCoGlide/Korus/IMD/WildRF；FakeFlickr保留E90（bucket E50+E专项40），E总量150不变；总跨域仍1000/R350/G200/T300/E150，未见来源从400升至**500**。代价：FakeFlickr不再提供R/G/T（仍提供E90），跨域活动的R/G/T多样性略降；若用户更重视未见比例采用此方案。

## 3. 内容与年代二级目标判断
- **内容可行性与风险**（精确/估计详见 `content_era_summary.json`）：
  - 人物/人脸：exact R≈932、T≈8106（FFHQ-FM + OpenForensics隔离后），R160/T130目标充足；**G80纯AI人脸与E30人脸无元数据保证**（Chameleon/WildRF/FakeFlickr内容未标注），需预览确认，若不足需补充/调整来源。
  - 文档：exact AIForge 3048 pairs + DocTamper 49982 T（+CORD86观察），R160/T140充足；**G40纯AI文档缺少专用来源**（EditBench writing仅40对总体、隔离后部分共享且历史用过）；**E10文档**需看FakeFlickr/EditBench文字类实际内容；否则需调整内容配额或补源。
  - 风景/动物/植物、建筑/城市/交通、商品/食物/室内物品：CoCoGlide 73类精确统计（elephant17/zebra12/giraffe15/broccoli15/pizza12/fire hydrant14/stop sign11/train13/tv13等）+ GenImage/Synthbuster/Chameleon/WildRF/Korus/IMD/FakeFlickr/EditBench；池规模大且E由FakeFlickr/EditBench覆盖，估计可满足（需预览确认）。
  - 活动/体育/新闻/复杂合成：AutoSplice Visual News提供R/T；FakeFlickr/WildRF/MNW/GenImage/MNW提供混合；估计可满足T/R/E，但**G60复杂活动**需预览确认。
- **年代**：原始库存全部年代远超目标；按严格来源配额且未获取缺失数据时：2000–2009仅Columbia60<100（缺约40；CASIA v1 2009获取得80）；2010–2016 COVERAGE60+Korus120(含替补)≈180<300（缺约120，需CASIA v2/DSO/NIST或把更多Hard/Ext分配给Korus至220容量）；2017–2021 IMD140+OpenForensics100≈240<350（缺约110，可把未见Hard/Ext/Face更多分配给IMD2020/OpenForensics，容量足够）；2022–2023与2024–2026本地容量充足（约可≥500/750）。年代为二级目标，不擅自改主配额；需§14.200.2按source年份制定明确分配表并报告差距。

## 4. 下载/替补必要性结论与对覆盖面影响
- **不下载新数据能否完成2000张？** **可以**：按本建议本地替补/配额调整后三模块=400/600/1000，R/G/T/E=800/400/650/150，跨域未见400（可升级500）；但需接受CASIA/DSO/NIST/TGIF/TGIF2缺失带来的类型/年代/文本引导inpainting覆盖面下降及对GenImage/AutoSplice隔离的披露。
- **明显改善跨域/内容/年代多样性的数据**：TGIF/TGIF2（COCO val2017 text-guided inpainting，70k–271k fake，SD2/SDXL/Firefly/FLUX1；跨域与E/T/2022-26）；CASIA v1/v2（2009/2013，splice/copy-move/retouch）；NIST16（高清真实篡改）；DSO-1（光照一致拼接）；SynthWildX（第二社交wild源，仅可选）。
- **缺少可靠真值/独立真实对照**：CORD无tamper truth（仅观察）；Columbia edgemask为lossy 4色区域/边界而非精确mask；OpenForensics仅polygon/bbox face区域且Val-only；FFHQ-FM GAN pristine无mask文件（manipulated有pixel mask），Diffusion pristine mask为全0（需过滤）；DocTamper无authentic类/无底图；AutoSplice同base variants共享mask且全部源在历史SFT pool；Synthbuster本地仅63 fake（非全量）；AIGI-Bench本地112为子集；Chameleon/WildRF无内容标签/源ID；FakeFlickr source groups跨R/G/T/E共享（需按group分隔）。
- **来源数量调整必要性**：必要（若要确保跨域≥400未见）——AutoSplice/TGIF 150→50 + 未见扩展100；TGIF2 100→本地未见G100；GenImage 80→47+未见33；OpenForensics 80内部R/T改9R+71T；FakeFlickr bucket外E专项另用40（总source usage190）；其他原配额可保留。不调整时最大跨域完全未见约300<400。

## 5. 磁盘空间结论与后续建议
- `/root/autodl-tmp` 当前仅 **5.79GB**可用；2000图标准化输入+三专家缓存+七组（A–G）评测+工作台+分析现实约 **31.7GB**、保守 **50.0GB**（建议预留≥65GB）。**当前空间不足**，无法直接开始2000图准备/七组评测；需扩容或释放至少约50–60GB（不得删除原始数据集/历史实验；可清理旧临时/重复worktree但本轮未执行）。
- 若只做Base A3/B2两组最终评测而非七组，空间需求显著更低（约输入0.7+缓存17.6+fast/deep各~1.7/4.3GB+工作台1.4GB≈26GB），但仍超5.8GB；七组按§14.142 A–G估计需上述31.7–50GB。

## 6. 进入 §14.200.2 的条件与建议
1. 用户确认两个隔离口径决策：①GenImage是否允许使用old split no_known_use（若允许可少替补33，否则用WildRF/Chameleon替补33）；②AutoSplice/TGIF是否接受降至50并使用未见扩展（若保持150，需接受跨域完全未见仅~300或下载TGIF）。
2. 用户确认是否获取D类（CASIA/DSO-1/NIST16）或接受本地替补180；如希望2009/2013/2016年代更完整，建议获取CASIA v1/v2与NIST16；如希望text-guided inpainting覆盖，建议后续流式下载TGIF/TGIF2子集（先扩盘）。
3. 用户确认内容目标：G人脸/文档/E人脸/文档无元数据保证，§14.200.2需先做预览内容抽检；若不足需调整来源或接受内容差距（不擅自改配额）。
4. 磁盘扩容/释放到至少65GB可用后再开始2000图解压/标准化/缓存与评测；未确认前不冻结样本、不运行模型。
5. 完成以上确认后，可进入 §14.200.2 正式分层选样；当前§14.200.1停止在库存盘点/可行性建议，等待审核。


## §14.200.2 实际选样执行更新（2026-12-26T17:48:52+08:00）

- **结果**：正式候选 2000 精确满足 400/600/1000 与 R800/G400/T650/E150；候补200满足 40/60/100 与 R80/G40/T65/E15；全部标准化与质量核验0失败；未冻结。
- **实际来源调整**（均已记录 substitution）：① AutoSplice 严格候选池排除后仅剩1 base → 整源0，M3同模块替补 FakeFlickr R20/T30=50；② EditBench verification-5 排除4个剩余样本 → EditBench E 60→56，FakeFlickr E专项40→44（E总150不变，FakeFlickr正式合计244）；③ GenImage 严格47不变（19R+28G全用；audit no_known_use=true/old_split=test）；候补无法取GenImage → WildRF R3+G2替补5；④ OpenForensics仅9张Real-only全部正式R9，候补R1→IMD R1；⑤ 其他原配额保持。实际正式使用18个数据集组（Synthbuster/RAISE-1k合并计1组；拆分则19个底层来源）；AutoSplice=0；CORD/MNW不用于正式计分。
- **跨域历史未见来源**：M3中来自历史未使用数据集共400（Chameleon/WildRF/Synthbuster·RAISE/AIGI/CoCoGlide/Korus/IMD2020）；另600为已见数据集的新样本，分开记录；全正式集历史未见数据集源1153。
- **内容/年代二级目标**：内容实际总分布 人物580/400、文档370/350、自然436/350、建筑223/300、商品368/300、活动23/300；仅686/2000来自可靠元数据，其余自动预分类且多数待人工；不得为凑配额错误归类。年代 140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127），为固定配额结构性偏差；调整需用户决定。T人物超目标部分源于精确人脸源强制配额（OpenForensics91+FFHQ70=161>130）；G文档/活动、E建筑/活动为已知缺口。
- **隔离/质量**：黑名单排除348候选；选后2200 raw/std重复0、像素一致性0失败、掩码文件0失败、formal-reserve近重复0；历史18405参考精确意外0；同源47条为GenImage严格隔离test参考；疑似近重复3张AIForge模板文档待人工（pHash14历史1张/pHash2内部对），未自动判重；7张≥80%大掩码待人工；全图/近满掩码已全库扫描排除（FakeFlickr52+CoCo5）。
- **工作台**：`dataset/benchmark2000_v1_candidate/review/workbench/index.html` + ZIP（385,904,007 B，SHA-256 `021c5aef67a88ada1f15044d831e10e56fa0c6b0abb0ad2ccfba9f98794b5787`），7590 assets/logic/DOM验证通过；自动待人工正式532+候补57（主要content低置信度520/57 + mask大区域7 + near_dup3 + dark2 + bright1）。
- **磁盘**：当前可用 62.11GB；候选目录约1382.4MB；七组评测现实31.7GB/保守50GB，当前空间可覆盖但保守余量约13GB，建议保持≥65GB后启动。
- **停止点**：§14.200.2 准备完成，等待用户审核；不冻结、不运行模型/专家/SFT、不合并main。


## §14.200.3 本地视觉预审同步、补充去重与正式冻结更新（2026-12-26T19:03:15+08:00）

- **冻结结果**：`dataset/benchmark2000_v1/` 正式 2000 + 独立候补 200 已冻结（`FROZEN`）；原候选目录 `dataset/benchmark2000_v1_candidate/` 保留；正式 Base/runtime `ff2f5370` 与 main `a6138164` 未改；未启动 MLLM/专家/七组评测/SFT、未改鉴伪策略、未合并 main。
- **视觉预审同步**：核对本地决策包 ZIP CRC/manifest SHA/sample_id/图片SHA（20决策全匹配）；2200条全部按 `sample_id` 同步本地视觉预审分类（原自动分类保留于 `auto_content_*`，视觉预审于 `content_*`/`visual_pre_review`，委托决策于 `delegated_decision`）；正式最终视觉分布严格为人物468/文档218/自然332/建筑336/商品311/活动335；auto→visual 变化1184张。
- **20项决策落实**：16正式替换（AIForge1、DocTamper2、Columbia 9R+4T）、3张IMD2020保留分类并单列定位歧义观察子集（原图/原GT/分类真值保留；主bbox/mask IoU排除）、1候补停用并补齐；全部 applied=true。3个decision preferred（#1988/#1995/#1990）因自身属于额外Columbia donor复用被严格去重覆盖，已记录理由。
- **额外同源复核**：建立 Columbia 180 splc→auth-tile 组件映射（背景180/180直接像素精确匹配；patch 175/180 SIFT映射，5张未入选低纹理未映射）；最终入选Columbia42张使用56个auth-tile全部唯一、T两两SIFT≥40对=0。额外移除13张正式（12T+1R：地砖两组背景复用、camera2 donor复用组、R原图与T patch donor同源）并停用3张候补；AIForge模板对6对保留披露、DocTamper最终近重对0（筛除候选FCD_000000002同版面后改用SCD_000016841）。
- **替换/候补**：正式29替换（22原候补升正式+7新增raw）；候补停用4、升正式22、补齐26原始raw，保持200与模块/真值配额；新增raw共33（正式7+候补26；T21全部视觉掩码对齐检查）；正式替换优先同数据集同内容，最终正式内容分布保持用户认可值；正式/候补来源分布见 FROZEN 文档。
- **验收**：2200一致性0失败（MAE mean0.3367/max3.9147）、mask文件0失败、raw/std重复0、内部近重复0、formal-reserve近重复0、历史18405精确意外0（同源47 GenImage严格隔离test口径不变）、历史疑似近重复6行=1张AIForge模板待人工；source/base/donor重复组0；匿名输入标签泄露0；GenImage47不变；全文件 SHA256SUMS 校验通过（10838 文件）。
- **定位口径**：正式800掩码=binary393+3level92+request210+polygon91+weak14；直接像素485、请求区域210、polygon91、Columbia弱边界14、IMD观察3；主bbox/mask IoU分母均为783（候补80/80）；IMD3仅观察子集分数，不进主定位指标。
- **冻结工作台**：`dataset/benchmark2000_v1/review/benchmark2000_frozen_review_workbench_20261226.zip`（388,187,797 B，SHA-256 `a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`），保留视觉预审/决策、新增替换前后对照/变更筛选/冻结状态/最终分布/定位口径视图；Node逻辑+DOM验证PASS；旧候选工作台/ZIP保留。详 `BENCHMARK2000_FROZEN.md`（根及冻结目录）与 `sft_data/benchmark2000_freeze_14200_3_20261226/`。
- **停止点**：§14.200.3 冻结完成；后续所有评测固定使用同一 inputs/truth/sample_id/批次/掩码；候补不计正式成绩；等待下一步安排，不启动模型/专家/SFT/七组/合并main。
