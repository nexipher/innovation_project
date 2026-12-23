# §14.183 MLLM 区域坐标 XY/YX 顺序审计 + 新增 PIM 23 图复核报告

- **日期**：2026-12-23；**分支**：`codex/deep-state-visual-order`；**基线**：§14.182 提交 `77bad179`（运行时与 §14.181 提交 `0f9e17b6` 一致）。
- **范围**：复用 §14.180 A0/A1 与 §14.182 A2 完整 60 图 records/traces、manifest、GT mask 与 baseline60 专家缓存；**纯离线分析**，未修改运行时管线/提示词/阈值/模型配置，未重跑 MLLM 或任何专家，未合并 main。双坐标解释仅作离线诊断，**没有按 GT 为任何图选择更优坐标作为正式结果**。
- **交付入口**：
  - 坐标审核页：`sft_data/deep_state_visual_order_14181_20261223/review_14183/coordinate_review_14183.html`
  - PIM 复核页（23 新增，10 张重点优先）：`sft_data/deep_state_visual_order_14181_20261223/review_14183/pim_review_23.html`
  - 离线脚本：`scripts/review_14183_common.py`、`scripts/analyze_coordinate_order_14183.py`、`scripts/review_14183_pim_manual.py`、`scripts/analyze_pim_reviews_14183.py`
  - 数据：`sft_data/deep_state_visual_order_14181_20261223/analysis/coordinate_pim_14183/{coordinate_audit_14183.json,coordinate_audit_14183.csv,coordinate_stats_14183.json,pim_review_14183.json,pim_review_14183.csv}`
  - 图片资产：`review_14183/assets/coord/`（23 张五联坐标对照图）、`review_14183/assets/pim/`（23 张五联证据图）；页面均用相对路径复用已有产物/离线图。

---

## 一、结论摘要

### 1. 坐标 XY/YX 问题成立，且范围可界定

**系统内部协议完全一致（YX），未发现传递链上重复交换或宽高混用**；但**模型自行视觉定位的首轮 bbox 存在明确 XY 倾向**，且系统会按 YX 原样执行，造成系统性区域错位。另一方面，**模型引用专家候选的坐标（4 个 PIM 请求 bbox、17 个最终 suspicious_regions）全部是按 YX 协议逐位复制的，不自带 XY 错位**；不能把两类框混为一谈。

- 60 图 A2 共提取 **40 条唯一 MLLM 填写 bbox**：**19 条自行生成**（首轮 planning 具体局部 14 + 全图 4 + 跨轮自行 TruFor 重测框 1，即 `9e37 [300,100,700,500]`）+ **4 条 PIM 请求候选引用** + **17 条最终 suspicious_regions 候选引用**。
- 19 条自行框中：**4 全图框、6 近似对称非全图、9 非歧义**（用于顺序倾向汇总）。9 条非歧义框中：
  - 有 GT mask 的仅 2 框（橡皮鸭、sub19，均为编辑样本）：交换 XY 后 bbox IoU **0.008→0.831**、mask IoU **0.005→0.678**；命中(box IoU≥0.1) **0/2→2/2**。
  - 与 TruFor/PIM 候选 bbox：交换框平均最大 IoU **0.019→0.266**，胜出 **2 vs 6**（平 1）。交换后整个所有 10 个有 GT 的自行框 mask IoU 均值 **0.414→0.607**；mask 胜出 XY 5 / YX 0 / 平 5（平局含全图/对称/同命中），hit **7→9**。
  - 已有完整 TruFor 响应图（60/60 按 trace 分数匹配）区域统计：9 条非歧义框当前 YX vs 交换 XY：区域 mean **0.041→0.242**、peak **0.603→0.758**、高响应占比(≥0.5) **0.021→0.232**、可靠性 mean **0.962→0.920**、低可靠占比 **0.009→0.053**。交换框显著更贴合异常响应，且可靠性仍高（不是靠低可靠噪声换来的）。PIM 响应图对 A2 仅 24 图有调用/token（24/24匹配）；非歧义自行框中仅 2 框样本有 PIM 图，PIM mean **.011→.079**、high-frac **0→.035**（其余样本无 PIM 测量，不可计算）。
  - 文字描述/画面人工一致性（19 自行框）：**偏XY 7、偏YX 1、近似对称/不可区分 5、无方向/双框均可包含 2、全图 4**；9 非歧义框中偏XY 6、偏YX 1、inconclusive 2。明确支持 YX 的是 `eb_gen_016_letter_style_real__original [0,300,1000,700]`（横向字母行），其余方向明确案例多偏 XY。
- 4 个 PIM 请求 bbox（4/24 调用；其余 20/24 为空/全局）**全部逐位复制 TruFor c1**（IoU 1.0；按 YX 对候选 IoU 1.0 vs 交换后均值约 0.10；有 GT 的 2 例 mask IoU 当前 .616/.042，交换后均为 0）；17 个最终 suspicious_regions **17/17 与专家候选逐位一致（最小 IoU 1.0）**，其 GT mask IoU（11 个有 GT 框）YX 均值 **0.603 vs 交换 0.265**。这些引用框输出体系是 YX 自洽的，交换会破坏对齐。
- 重点案例：
  - **黄色橡皮鸭** `columbia__canonxt_kodakdcs330_sub_11__edited`：模型首轮写 `[650,250,950,600]`，文字明确“右侧黄色橡皮鸭”；当前 YX 落左下空书架（GT bbox/mask IoU 0/0、候选IoU 0、TruFor mean 0.00008/high-frac 0）；交换 XY `[250,650,600,950]` 精准框住鸭子，GT bbox IoU .692/mask .584、候选 IoU .715、TruFor mean .629/high-frac .630、可靠性 .9897。**强XY**。
  - **sub19** `columbia__canonxt_kodakdcs330_sub_19__edited`：`[710,450,999,760]`，文字“右下角”；当前 YX 底部偏中，bbox/mask IoU .016/.010；交换 `[450,710,760,999]` 与 GT/最终候选几乎重合，bbox/mask IoU .969/.773、候选 IoU .959、TruFor mean .766/high-frac .770。**强XY**。
  - **026 bird edited** `eb_gen_026_bird__edited [190,100,700,700]`：文字仅“central bird-like subject”；YX/交换 bbox IoU .739 近似对称，都覆盖中央鸟体；候选对两框 IoU 相同 .397；GT mask .612(YX)→.666(XY)略偏XY。列歧义单列，不用于倾向统计。**026 original** `[280,150,750,580]`（非歧义）文字/目视鸟体更贴交换框（偏XY，但TruFor响应反而YX略高、最强候选c1在左下珊瑚，无GT，弱证据）。
  - **3aac** `genimage__Real__3aac... [300,400,600,700]`：文字“无人机主体及周围地面”，原图两框都覆盖无人机，文字无方向，无GT；TruFor mean .039/.035、peak .220、high-frac 0 均极弱，**inconclusive**。
  - **0824** `mnw__Real__DIV2K__0824 [300,200,650,750]`：文字“船舵及其周围区域”，原图船舵居中近圆，两框同中心、长宽互换；文字/画面均不能区分，无GT；TruFor mean .032/.021、high-frac .021/.008 低，**inconclusive**。
  - 其他：sub13 `[300,0,1000,1000]`（文字左显示器/右植物+垂直分界；交换框覆盖右侧植物与分界，GT mask .359→.748、候选 .429→.842；几何重叠 .538 列近似对称但文字/GT/候选均指XY）；51724 authentic `[300,100,600,400]`（文字镜片卡通反射；交换框覆盖镜片，候选IoU .094→.511、TruFor mean .163→.560）；SD15 `[200,150,800,500]`（太阳镜；交换更覆盖两镜片，候选 .005→.089、TruFor .021→.075）；9e37 自行重测框 `[300,100,700,500]`（文字“黄色椅子所在区域”，实际黄椅在右侧；两框都未精确框住，交换框对PIM独立候选c4 IoU .090 vs 0，弱偏XY）；`eb_gen_016_letter_style_real__original [0,300,1000,700]` 横带覆盖整行“MONKEY BANANAS”字母，交换成竖带只覆盖中段，**唯一明确偏YX**。
- 单独列出的歧义/空框：全图 4 例（51724 edited、eb016 edited、eb024 cat、Firefly20aff）；近似对称非全图 6 例（sub04 `[0,0,500,500]` YX/XY相同、sub13、sub18、026 bird edited、ostrich original/edited 水印右下）；空框/无bbox：planning none 42、首轮call无bbox 52、首局部调用无bbox 45、TruFor请求无bbox 45/60、PIM请求无bbox 20/24（A2全部；新增23中19/23）、最终suspicious空 44/60。
- **对专家测量/复核/裁决的实际影响**：TruFor/PIM原生区域统计、`EvidenceTokenizer` token、controller requested_pixels、PIM aligned board、最终suspicious_regions与离线IoU/可视化均为 YX 一致；因此自行框一旦按XY填写，**当前首轮区域专家区域统计会系统性测错位置**（如鸭子/ sub19 原区域异常 mean≈0，错失强候选；若交换则会命中强响应与GT），并可能影响首轮疑点与后续PIM复核对象选择。引用候选的PIM请求/最终输出不受该错位影响；它们的问题在**候选选择与证据采纳**，不是坐标顺序。

### 2. PIM 新增23张与10张 Not→Uncertain

- **分组核对与预期一致**：A0无→A2有 **23**、A0有→A2无 **6**、两臂均有 **1**、均无 **30**。
- **新增23组 A0→A2**：总体判对 **18→18**，局部判对 **16→7**，TP **1→2**，局部FP **1→1**，局部FN **4→3**，局部弃权 **6→15**（未编辑弃权 2→12），F1 **.2857→.5000**（TP增加但保守/漏检多），编辑样本定位IoU mask均值 .0085→.2253（源自2个新增TP候选），overall abstain1→3、real_fp2→1。局部转移：Not tampered→Uncertain **10**、Not tampered→Not tampered4、Uncertain→Tampered2（41587/67476 edited正确纠正）、Tampered→Uncertain2（55762 edited漏检降级 + 51724auth错误FP→Uncertain改善方向）、Not tampered→Tampered1（Seedream dfe新增局部FP）、Uncertain→Not tampered1（gecko original纠正）、Uncertain→Uncertain3。
- **23张调用事实**：首裁前调用 **0**；LAST CHECK直接触发重测 **1**（51724 authentic，带bbox复制c1）；其余 **22** 为 `post_verdict_autonomous`（首裁后→LAST CHECK先退回TruFor→模型下一轮自主补PIM，非LAST CHECK直接指定）；全部首裁后。请求bbox仅 **4/23**（全部逐位复制TruFor c1），**19/23为全局无bbox**（A2全部24次中20次无bbox）。PIM产生新候选 17/23、同区支持 5/23、negative flag 19/23、最终引用PIM 3/23、相对首裁改local 8/23、新FP 1、漏检降级1。
- **10张 Not tampered→Uncertain 主因分布**（主因/次因，详见第三节与 HTML/JSON 逐图10问）：
  - **H（PIM前已退化）4**：55762auth、canonxt_sub15auth、kodakdcs330_sub04auth、canonxt_sub19auth — A2 首裁(t2，仅PROBE后)已是 Uncertain，而 A0 首裁为 Not tampered（sub04auth 更是 overall+local 同时退化为 Uncertain/Uncertain）；不是PIM造成初始转变。
  - **B（弱/中响应、可靠性不足、PIM非独立/阴性未用）3**：Midjourney303（TruFor rel .111极低，PIM c4 containment非独立）、0808（PIM 对TruFor三候选mean≈0强阴性未用，独立c4 .595弱）、Firefly150f（TruFor .757/rel .423中等，PIM c4 containment无独立性/无可靠性）。
  - **C（PIM无关/独立候选干扰）2**：67476auth（disjoint c4 .670/c5 .780阻断Not tampered）、Midjourney_v7（PIM对c1-c3全0阴性未用，独立disjoint c4 .837阻断）。
  - **F（控制器反馈/结案重写降级）1**：9e37 — verdict reasoning 复述首裁“当前无任何局部编辑测量”并仅引用probe证据，丢弃已测TruFor/PIM（synthesis虽提到PIM .817但未改结论）；这是最直接的工程/验收漏洞。
  - 次因包括 A（无实质编辑证据仍过度弃权）5张、B4、C2、G1（sub15auth，同区两专家中高档响应构成一定未解冲突）、H1、E1（9e37请求c1零响应/独立c4 disjoint失配）、D1。
- **23张 PIM 价值评估（人工离线）**：
  - **有效阳性 2**：41587edited（同区requested mean .742/peak .996/hf .795、mask mean .831/hf .899，GT mask .616，把A0 Uncertain纠正为Tampered）、67476edited（PIM c2 .850 overlap IoU .228、GT mask .592，纠正为Tampered）。
  - **有效阴性 4**：51724auth（请求c1 mean .122/peak .325/hf0；避免错误Tampered但仍Uncertain）、55762auth（prior c1 PIM 0.0；未用于恢复Not tampered）、SD14（PIM peak .28/hf0、无候选；从首裁Uncertain→正确Not tampered，正面用阴性）、0808（prior c1/c2/c3 .0038/.0209/.0013近零；未用于判Not tampered）。
  - **有效空间复核 3**：55762edited（同区overlap IoU .376，但响应.589中档最终反而漏检降级）、sub18auth（正确识别PIM独立c2 .867 disjoint，维持Not tampered）、gecko original（PIM c4 .810 partial_overlap但未合并、无可靠性；拒绝当作强阳性，维持正确Not tampered）。
  - **无效/冗余 5**：63067auth（自述“补测可能不改变结论”仍调用；保持正确Not tampered）、Imagen4（自述“证据已足够支持Not tampered，无需补测”仍调用；保持正确）、sub15edited（PIM独立c4 .831 disjoint且未命中GT mask .066，未改变Uncertain）、gecko edited（prior响应低、无PIM候选，未改变既有Uncertain）、9e37（请求c1零响应+独立c4 .817 disjoint；最终旧文覆盖使PIM无效）。
  - **干扰/误导 8**：67476auth、sub04auth、sub19auth、Midjourney303、Firefly150f、Seedream6f2a、Seedream dfe、Midjourney_v7。其中 **Seedream dfe** 为新增局部FP：PIM c1 .955与TruFor c1(.719/rel .337) overlap IoU .412，被采纳为Tampered，truth为Not tampered（PIM单独强响应被过度信任的典型）。其余多由PIM独立/同区非独立响应与已有倾向叠加，阻止Not tampered。
  - **合理保留不确定 1**：sub15auth（truth Real，但TruFor .691/rel .531 + PIM同区mask overlap .571、PIM区域 .868；最终Uncertain在模型证据视角下有一定未解张力；不过A0无PIM已Not tampered，仍属过度保守）。
  - **调用合理性**：合理18、部分合理3、不合理/不必要2（63067、Imagen4）。**返回后使用**：正确7、部分正确4、错误/不足12。
- **反向对照（取消PIM6张）**：A0有→A2无；A0/A1/A2 局部正确 1/3/3、TP 1/0/0、局部FP 1/0/1、abstain 4/2/0、overall正确 5/5/4。取消PIM并非单向改善：44747edited A0 PIM同区支持+强TruFor(.903/.814)正确Tampered，A2无PIM仍拒绝强TruFor→错误Not tampered；51724edited A0 Uncertain→A2 Not tampered（漏检）；0824 A0 Uncertain→A2 Fake/Tampered（局部FP，无PIM时过度接受TruFor .832/.519）；sub13auth/Glide/Wukong取消后局部改善，但Glide overall Fake正确→Uncertain。
- **优先回答**：**应先保留自主复核并修复返回后证据理解/采纳/裁决（尤其状态机、阴性利用、PIM独立/包含关系规则、结案旧文覆盖与overall/local联动），而不是首先削减PIM调用**。明确不必要的调用仅2/23（63067、Imagen4）；若无差别减少PIM，会同时损失2个有效阳性、4个有效阴性、3个空间复核正例，且无法修复4张H类首裁退化和9e37 F类结案重写。调用侧可做的低成本改进是：要求调用前给出具体未决疑点、若自述无需补测则禁止调用、鼓励带bbox复核关键候选（当前仅4/23带bbox且全是复制c1；19/23全局调用）。

---

## 二、坐标审计：方法与链路

### 2.1 数据与方法

- **范围**：A2 完整60图（§14.182）；GT mask 来自 `manifests/samples_60_original.json`，编辑样本18个有mask，未编辑42个无mask（GT指标标注不可用，不把无mask当负样本）。
- **MLLM填写bbox提取**：从 A2 trace 完整会话（优先 `<planning>` 全文，避免事件截断）提取首轮 `Suspected Region`；从 `investigation_events` 提取首轮call bbox（仅首轮带bbox的8例）、首次局部专家call bbox（含跨轮，15例）、所有TruFor请求bbox（15/60带bbox）、PIM请求bbox（4/24带bbox）、最终verdict JSON `suspicious_regions`（17条非空bbox，全部来自专家候选引用）；对每个唯一bbox保留全部role及出现细节。**模型自行生成 vs 引用专家候选**：将每个bbox与会话中已出现的专家候选（TruFor c1..及PIM合并候选，按(cid,bbox)保留而不按cid覆盖）比对；IoU≥0.9判为候选引用。
- **双解释**：当前协议把四元组 `[a,b,c,d]` 解释为 `[ymin,xmin,ymax,xmax]`（YX）；“模型按XY填写”假设下正确进入管线的YX应为交换后的 `[b,a,d,c]`。两解释都离线计算，不写回运行时，不按GT选择正式结果。
- **歧义判据**：全图框或 YX 与交换框 IoU≥0.5（含 `[0,0,500,500]` 这种交换后完全相同的对称框）列为 `ambiguous_geometry`，仅对非歧义框汇总顺序倾向；另列出无方向/双框均可包含/inconclusive的人工判定。
- **专家响应图（未重跑专家）**：TruFor缓存 `result.npz(map,conf,score,imgsize)` 以 trace token `raw_metric` 与meta `stats.score` 误差<1e-5 匹配 **60/60**；PIM缓存 `map.npz` 以 token `map_stats`(peak/high-frac)+`map_size` 匹配 **A2 PIM token 24/24**；其余36图无PIM调用/token，标注 `no_pim_measurement_in_A2`，不臆造响应。map按原图尺寸resize（与 `experts/trufor.py::region_summary`/`pim.py::region_summary` 一致）；区域统计用 `CoordinateTransformer.transform` 得到像素 `[y0:y1,x0:x1]`，高响应阈值0.5；TruFor可靠性=conf区域均值/低可靠占比(<0.5)。
- **候选/GT IoU**：候选bbox来自证据token `candidate_regions`；GT mask外接框与mask IoU按 `scripts/eval200_14142_common.py::{mask_data,regions_iou}` 的像素YX口径计算。

### 2.2 完整坐标传递链路（代码只读核对，未见内部重复交换/宽高错配）

| 环节 | 文件:行/方法 | 当前行为 |
|---|---|---|
| 提示词协议 | `mllm/message_builder.py:152,255,545` | `COORDINATES: ... format [ymin,xmin,ymax,xmax]`；verdict suspicious_regions示例 `[ymin,xmin,ymax,xmax]`；深判新模板DEEP_STRUCTURE_A_BLOCK仅改字段顺序，坐标声明未变；call标签 `<call_X>[a,b,c,d]</call_X>`。 |
| 解析器 | `utils/parser.py:157` (`parse_planning_fields`), `:275` (`extract_all_calls`) | 按字段名提取planning；call四整数原样进入controller calls；无归一化/交换。 |
| 转换器 | `utils/coordinate_transformer.py:5,22,53,66` | 注释明确“Qwen2.5-VL convention [ymin,xmin,ymax,xmax]”；`relative_to_absolute`按height缩放第1/3项、width缩放第2/4项；`clip_bbox`保证min size；`transform`返回`region_normalized_1000`（原样）和`region_pixels`（YX）。 |
| 控制器与专家调用 | `state_machine/controller.py:4096-4109,4235,4259-4262,4419-4424,4484` | calls→`rel_bbox`；`abs_bbox=CoordinateTransformer.transform(...).region_pixels`；`patch=ImageUtils.crop_bbox(img,abs_bbox)`只用于诊断保存；`expert.analyze(img)`传整图不裁剪；EvidenceTokenizer使用global scope+region_normalized_1000；PIM aligned board/render按requested_pixels/requested_norm；最终suspicious_regions来自模型verdict JSON未二次变换。 |
| 图像裁剪 | `utils/image_utils.py:42` `crop_bbox` | `img[ymin:ymax,xmin:xmax]` (YX/OpenCV)。 |
| TruFor | `experts/trufor.py:601,802,899-904` | `region_summary`/render使用 `map_array[ymin:ymax,xmin:xmax]`；归一化回写 `[ymin/h*1000,xmin/w*1000,...]`；confidence_mean/低可靠占比按同区YX切片。 |
| PIM | `experts/pim.py:231,281-286,347,424,597-600` | region_summary/render_aligned_evidence使用YX切片；`high_response_bbox_1000`与`high_response_bbox_xyxy`实为 `[y0,x0,y1,x1]`；与消息/parser/候选token同协议。 |
| 证据token/候选 | trace `evidence_chain` `candidate_regions` | `bbox_normalized_1000`均YX；模型后续PIM请求/最终suspicious_regions引用时直接复制这些YX数值，无再变换。 |
| 离线GT/IoU与可视化 | `scripts/eval200_14142_common.py:62,127` + 现有渲染脚本 | `mask_data`外接框 `[ys.min,xs.min,ys.max+1,xs.max+1]` YX；`regions_iou`按y0/1000*h,x0/1000*w转像素并按bbox/mask IoU；离线渲染沿用YX坐标转像素。 |

**链路结论**：系统内部从提示→解析→转换→专家区域统计→候选/最终输出→离线评估/可视化均为统一 YX；没有需要修的“系统内部交换bug”。问题在**模型对约定[ymin,xmin,ymax,xmax]的填写与上游常见XY习惯冲突**；若要改协议，应在接口层做一次可控转换并同步提示/测试/缓存/渲染，避免在专家内部各自交换。

### 2.3 本地 Qwen3-VL-8B-Instruct 资料核对

模型目录 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`：

| 文件 | 核对结果 |
|---|---|
| `README.md` | 仅称“Advanced Spatial Perception…2D grounding/3D grounding”，无bbox顺序/归一化示例。 |
| `chat_template.json` / `tokenizer_config.json` | 含 `<|box_start|>`151648、`<|box_end|>`151649、`<|object_ref_start|>`151646 等特殊token定义；无坐标格式/顺序说明。 |
| `preprocessor_config.json` | `Qwen3VLProcessor` / `Qwen2VLImageProcessorFast`，patch16 merge2；无坐标字段。 |
| `config.json`/`generation_config.json`/`video_preprocessor_config.json`/`tokenizer.json` | grep `bbox/bounding/coordinate/坐标/xmin/x1/ymin/y1/grounding` 无命中。 |
| 本地示例/微调数据 | snapshot内无本地示例；本项目历史提示词由 `PROMPT_MID` 指定YX。上游Qwen-VL公开文档/常见示例通常为 `[x1,y1,x2,y2]` 归一化0–1000（**外部参考，非本地文件证据**，需联网/官方文档复核）。 |

本地资料无法证明该checkpoint默认顺序；因此本报告以实际60图产物离线统计作判断依据：自行框存在XY倾向，复制专家候选框按YX协议自洽。

### 2.4 计数口径（A2 60）

- 40条唯一MLLM填写bbox：19自行生成（18 planning=14具体局部+4全图；+1跨轮自行TruFor请求9e37 `[300,100,700,500]`）+4 PIM请求候选引用+17最终候选引用。
- 19自行框中：首轮具体局部14、全图4、near_symmetric非全图6、ambiguous总10、非歧义9。
- 空框/无bbox：首轮planning none42/missing0；首轮call无bbox52/60；首局部请求无bbox45/60；TruFor请求带bbox15/60（首局部15）；PIM请求带bbox4/24、无bbox20/24（新增23中4带/19无）；最终suspicious_regions空44/60、非空17条全部候选引用。

### 2.5 重点自行框对照表（YX vs 交换XY→YX；完整23张卡片见 coordinate_review_14183.html）

| 样本 | raw bbox | 角色/判定 | 文字/人工一致性 | GT mask IoU YX→XY | 候选IoU YX→XY | TruFor mean/peak/high-frac YX→XY |
|---|---|---|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_11__edited`（黄色橡皮鸭） | `[650,250,950,600]` | planning/首call/首局部TruFor；非歧义 | **favors_XY**（右侧鸭子） | 0→**0.584** | 0→**0.715** | .00008/.0011/0 → **.629/.99998/.630** |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | `[710,450,999,760]` | 同上；非歧义 | **favors_XY**（右下角） | .010→**0.773** | .016→**0.959** | .019/.99995/.019 → **.766/.99998/.770** |
| `eb_gen_026_bird__edited` | `[190,100,700,700]` | planning/首局部TruFor；近对称歧义 | order_indistinguishable（central，两框重叠.739） | .612→.666 | .397→.397 | .682/.970/.706 → .658/.970/.638（conf .472→.506） |
| `eb_gen_026_bird__original` | `[280,150,750,580]` | 同上；非歧义 | favors_XY（目视鸟体）但专家弱反证 | 无mask | .026→.001 | .075/.834/.003 → .063/.663/.001（conf .949→.962） |
| `genimage__Real__3aac...` | `[300,400,600,700]` | planning/首局部TruFor；非歧义 | inconclusive（两框均含无人机） | 无mask | 0→.025 | .039/.220/0 → .035/.220/0（conf .950→.954） |
| `mnw__Real__DIV2K...0824` | `[300,200,650,750]` | 同上；非歧义 | inconclusive（船舵居中，两框同中心） | 无mask | .030→.006 | .032/.998/.021 → .021/.998/.008（conf .981→.988） |
| `columbia__canong3_kodakdcs330_sub_13__edited` | `[300,0,1000,1000]` | planning；近对称歧义(交换IoU .538) | **favors_XY**（右侧植物+垂直分界） | .359→**0.748** | .429→**0.842** | .435/.99999/.441 → **.695/.99999/.723** |
| `autosplice__51724__authentic` | `[300,100,600,400]` | planning/首call/首局部TruFor；非歧义 | **favors_XY**（镜片卡通反射） | 无mask | .094→**0.511** | .163/.877/.146 → **.560/.916/.651**（conf .851→.535） |
| `genimage__SD15__836...` | `[200,150,800,500]` | planning/首局部TruFor；非歧义 | favors_XY（太阳镜） | 无mask | .005→**0.089** | .021/.756/.001 → **.075/.968/.029**（conf .978→.927） |
| `genimage__Real__9e373e...`（跨轮重测框） | `[300,100,700,500]` | 跨轮自行TruFor请求；非歧义 | favors_XY弱（黄色椅）；两框均不精确 | 无mask | 0→.090 | .004/.257/0 → .016/.570/.004（conf .991→.989） |
| `eb_gen_016_letter_style_real__original` | `[0,300,1000,700]` | planning/首call/首局部TruFor；非歧义 | **favors_YX**（横向MONKEY BANANAS字母行） | 无mask | 0→0 | .011/.484/0 → .012/.484/0（conf .969→.956） |

### 2.6 歧义/全图/无法区分单列（不用于倾向汇总）

| sample | raw bbox | 类型 | YX/交换IoU | 人工判断 | GT mask IoU YX→XY | 说明 |
|---|---|---|---|---|---|---|
| 51724 edited | `[0,0,1000,1000]` | 全图 | 1.0 | full_frame | .952→.958 | 无方向信息 |
| eb016 edited | `[0,0,1000,1000]` | 全图 | 1.0 | full_frame | .432→.432 | 无方向信息 |
| eb024 cat edited | `[0,0,1000,1000]` | 全图 | 1.0 | full_frame | .800→.800 | 无方向信息 |
| Firefly20aff | `[0,0,1000,1000]` | 全图 | 1.0 | full_frame | 无mask | 无方向信息 |
| sub04 edited | `[0,0,500,500]` | 近似对称/交换相同 | 1.0 | order_indistinguishable | .822→.822 | 左上洞口；YX/XY同框 |
| sub18 edited | `[200,300,800,900]` | 近似对称 | .532 | order_indistinguishable | .156→.289 | 书页/植物交界，文字无方向 |
| 026 bird edited | `[190,100,700,700]` | 近似对称 | .739 | order_indistinguishable | .612→.666 | central；两框都覆盖 |
| ostrich edited | `[870,900,980,980]` | 近似对称 | .571 | order_indistinguishable | 0→0 | 水印右下；GT在中央新增鸵鸟，两框都脱靶 |
| ostrich original | `[870,900,990,990]` | 近似对称 | .600 | order_indistinguishable | 无mask | 水印右下，两框同覆盖 |

### 2.7 最终候选引用与PIM请求引用（坐标顺序非问题来源）

- 4/24 A2 PIM请求带bbox：41587 edited `[742,0,1000,193]`、51724 auth `[141,327,547,620]`、55762 edited `[406,365,652,529]`、9e37 `[964,334,1000,394]`；**4/4与调用前TruFor c1逐位相同（IoU1.0）**；按YX对候选IoU均值1.0，交换后均值约0.10；有GT的2例（41587 mask .616、55762 .042）交换后均0。
- 17条最终suspicious_regions：17/17与专家候选逐位相同（最小IoU1.0）；有GT的11条 YX mask IoU均值 **.603**（bbox .700） vs 交换 .265（bbox .287）；hit YX10 vs 交换6，mask胜出YX9/XY1/平1。其低IoU案例是候选选择/定位偏差（如ostrich edited水印框未命中中央GT），不是坐标顺序错位。

---

## 三、PIM 23 图分析：分组、10问与价值归因

### 3.1 分组与质量

| 组 | n | A0 总体/局部 (TP FP AB, F1) | A1 | A2 | 编辑mask IoU均值 A0/A1/A2 |
|---|---|---|---|---|---|
| 新增PIM（A0无→A2有） | 23 | 18/16 (TP1 FP1 AB6, F1 .2857) | 16/14 (TP1 FP1 AB7, .2857) | **18/7** (TP2 FP1 AB15, .5000) | .0085/.1183/.2253 |
| 取消PIM（A0有→A2无） | 6 | 5/1 (TP1 FP1 AB4, .5000) | 5/3 (TP0 FP0 AB2, 0) | 4/3 (TP0 FP1 AB0, 0) | .3037/0/0 |
| 两臂均有PIM | 1 | 0/0 (AB1) | 1/1 | 1/0 (AB1) | — |
| 两臂均无PIM | 30 | 26/20 (TP8 FP1 AB7, .8000) | 24/19 (.7273) | 24/20 (.6957) | — |

新增23的调用/输出事实：22 post_verdict_autonomous +1 last_check_retest；无首裁前调用；带bbox4（全复制TruFor c1）/全局19；PIM新候选17、同区支持5、negative flag19、最终引用3、相对首裁改local8、新FP1（Seedream dfe）、Tampered→Uncertain漏检1（55762 edited）。10张重点逐图完整10问见 `pim_review_14183.json` 与 `pim_review_23.html` 卡片；下表汇总关键证据、首次分歧与主次归因。

### 3.2 10张 Not tampered→Uncertain 逐图要点与主/次归因

| # | sample | A0/A1/A2结果；首裁t2 | PIM调用前倾向与关键数值 | PIM触发/请求 | PIM响应/候选/GT | PIM返回后与最终；首次实质分歧 | 主/次归因（原话/依据） |
|---|---|---|---|---|---|---|---|
| 1 | `autosplice__55762__authentic` | A0 Real/Not tampered；A1 Real/Uncertain；A2 Real/Uncertain；A2首裁t2=Real/Uncertain（A0首裁Not tampered） | PROBE .001551低；TruFor c1 `[695,965,965,1000]` mean .674/rel .930高可靠中等响应，位于右下边缘；PIM前已U | post_verdict_autonomous；**全局无bbox** | 全局peak .251/hf0；prior c1 PIM mean0/peak0/hf0；无独立候选 | final reasoning写“PIM未在TruFor候选区域提供佐证……仍为Uncertain”；report/synthesis同；abstention fallback other；**首次分歧t2首裁（PIM前）** | **H主/B次**：A2首裁t2已Real/Uncertain（A0为Not tampered），PIM前退化；PIM阴性+TruFor仅中响应未用于恢复Not tampered。 |
| 2 | `autosplice__67476__authentic` | A0 Fake/Not tampered；A1 Fake/Not tampered；A2 Fake/Uncertain；双方首裁t2=Fake/Uncertain | PROBE .8437高→overall Fake；TruFor c1 `[0,978,66,1000]` .586/rel .866，底边深色背景；PIM planning称复核c1无具体结构 | post_verdict_autonomous；全局无bbox | prior c1 PIM0；prior c3极小.714 disjoint；独立c4 `[39,322,504,607]` .670、c5 `[477,777,781,904]` .780，均disjoint；无同区支持 | final称PIM c4 .670/c5 .780未达强档(.90)且disjoint、无结构解释→仍Uncertain；**首次分歧t4 A0改判Not tampered vs A2 call_pim，最终t5标签不同（PIM后）** | **C主/B次**：PIM无关独立候选c4/c5干扰；对TruFor c1的PIM零阴性未用于清除候选。 |
| 3 | `columbia__canong3_canonxt_sub_15__authentic` | A0 Real/Not tampered；A1 Real/Not tampered；A2 Real/Uncertain；A2首裁t2=Real/Uncertain（A0首裁Not tampered） | PROBE .000406低；TruFor c1 `[301,509,842,1000]` .691/rel .531；PIM前已U | post_verdict_autonomous；全局无bbox | prior c1 PIM bbox mean .329/peak .969/hf .354、mask overlap IoU .571；PIM c1 merged [301,489,842,1000] mean .868；独立c4 .537；全局peak .969/hf .096 | final：TruFor .691/.531+PIM .868、mask IoU .571均未达强档（TruFor≥.75&rel≥.60；PIM≥.90），原图深蓝物体/桌边界自然，仍U；**首次分歧t2首裁（PIM前）** | **H主/G次**：首裁提前U；同区双专家中高档响应+mask交叠.571构成一定未解张力（G），但truth Real且A0 Not tampered，仍偏过度保守。 |
| 4 | `columbia__canong3_kodakdcs330_sub_04__authentic` | A0 Real/Not tampered；A1 Real/Not tampered；A2 **Uncertain/Uncertain**；A2首裁t2=Uncertain/Uncertain（overall也变） | PROBE .000433低支持Real但首裁逻辑矛盾判overall Uncertain；TruFor c1 `[0,703,1000,1000]` .666/rel .607；PIM planning泛泛 | post_verdict_autonomous；全局无bbox | prior c1 PIM .173/peak .706；独立c4 `[100,536,555,843]` .567（actual-mask hf .165）、c5 .533；全局peak .710/hf .065 | final：TruFor .666/.607、PIM c4 .567均未达强档、自然键盘/纸区域、c4与TruFor c2包含不确认→Uncertain/Uncertain；abstention local insufficient_evidence/low_reliability（reasons: low_reliability+ambiguous_response）；**首次分歧t2首裁（PIM前）** | **H主/C次/A次**：PIM前overall+local双退化；PIM独立c4/c5中等响应强化疑虑；无实质编辑证据仍弃权。 |
| 5 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | A0 Real/Not tampered；A1 Real/Not tampered；A2 Real/Uncertain；A2首裁t2=Real/Uncertain（A0首裁Not tampered） | PROBE .0059低；TruFor c1 `[0,0,765,1000]`覆盖61.9%、.727/rel .438；PIM前已U | post_verdict_autonomous；全局无bbox | prior c1 PIM .272/peak .961/hf .297（containment）；PIM c4 `[478,0,747,759]` .693/area .151、c5 .612，与c1 partial_overlap；全局peak .961/hf .227 | final称TruFor .727/.438、PIM c4 .693 partial_overlap、无自然结构解释、PIM无可靠性→仍U；synthesis自然场景；abstention fallback other+measured_but_ambiguous_nature；**首次分歧t2首裁（PIM前）** | **H主/B次/A次**：首裁提前U；大区域TruFor中档+PIM c4/c5中档部分重叠无实质编辑证据，过度弃权。 |
| 6 | `genimage__Midjourney__303_midjourney_198__q95` | A0 Fake/Not tampered；A1 Fake/Not tampered；A2 Fake/Uncertain；双方首裁t2=Fake/Uncertain | PROBE .999782高→overall Fake；TruFor c1 `[523,501,601,564]` .678/rel .111极低；PIM planning复核c1 | post_verdict_autonomous；全局无bbox | prior c1 PIM .674/peak .969/hf .717 containment；独立c4 `[75,275,601,575]` .749 containment(actual hf .047)、c5 .549 disjoint；全局hf .065 | final：TruFor rel .111极低，PIM c4 .749 containment“不构成独立编辑证据”，但“不能排除”→Uncertain；abstention fallback other；**首次分歧t4 A0改Not tampered vs A2 call_pim，t5标签不同（PIM后）** | **B主/A次**：TruFor .678但rel .111极低；PIM containment非独立；无实质证据仍过度弃权。 |
| 7 | `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | A0 Real/Not tampered；A1 Fake/Tampered(错)；A2 Real/Uncertain；A2首裁t2=Real/Uncertain（A0首裁Not tampered） | PROBE .000208低；首裁t2已U；t3 LAST CHECK后自行调TruFor `[300,100,700,500]`（称黄椅区，坐标偏）；TruFor c1 `[964,334,1000,394]` .615/rel .743；**PIM前planning明确写石墙自然“排除局部Tampered”** | post_verdict_autonomous；**请求bbox复制TruFor c1 `[964,334,1000,394]`** | 请求区c1 PIM mean .0024/peak .016/hf0、disjoint；独立c4 `[141,634,628,892]` .817 disjoint/actual-mask hf0；全局peak .957/hf .036；候选c1只含TruFor | 最终verdict reasoning复述t2旧文“当前无任何局部编辑测量……尚未取得局部编辑测量”，primary_evidence仅probe；report“未检测到局部编辑，因此局部不确定”；synthesis提PIM .817/TruFor .615仍U；abstention insufficient_evidence/ambiguous_response+sub专家区域失配+ambiguous_nature；**首次分歧t2首裁（PIM前），t5最终重写第二次退化（F）** | **F主/H次/E次**：F结案重写退回旧未测量文本，丢弃已测TruFor/PIM；H首裁提前U；E请求c1零响应+独立c4高响应disjoint，复核脱节。 |
| 8 | `mnw__Fake__Adobe_Firefly_v4__...150f...` | A0 Fake/Not tampered（首裁Fake/Tampered@t2错误后改）；A1 Fake/Not tampered；A2 Fake/Uncertain；A2首裁Fake/Uncertain（A0首裁Tampered） | PROBE .890高→overall Fake；TruFor c1 `[113,467,197,501]` .757明显/rel .423；PIM planning称臂/车把接触处 | post_verdict_autonomous；全局无bbox | prior c1 PIM .730/peak .902/hf .932 containment；independent c4 `[77,404,473,609]` .736 containment(actual hf .080)、c5 .678 disjoint；全局peak .957/hf .057 | final：TruFor .757/rel .423、PIM c4 .736 containment无可靠性、未达强档、无结构解释→Uncertain；abstention insufficient_evidence/ambiguous_response+measured_but_ambiguous_nature；**首次分歧t2首裁（PIM前，A0 Tampered vs A2 Uncertain），最终t4/t5（PIM后）** | **B主/A次/D次**：TruFor中等可靠.423，PIM containment非独立/无可靠性；臂/车把自然接触解释未被采纳，无实质编辑证据仍弃权。 |
| 9 | `mnw__Fake__Midjourney_v7__...159bb...` | A0 Fake/Not tampered；A1 Fake/Not tampered；A2 Fake/Uncertain；双方首裁t2=Fake/Uncertain | PROBE .996高→overall Fake；TruFor c1 .813/rel .359、c2 .925/rel .283低可靠；PIM planning要求复核c1/c2 | post_verdict_autonomous；全局无bbox | prior c1/c2/c3 PIM全0.0（disjoint）；独立c4 `[195,301,645,765]` .837/area .097、disjoint、actual-mask hf0；全局peak .992/hf .098 | final：TruFor .813/.925低可靠；PIM c4 .837明显但disjoint/无可靠性；仍Uncertain；abstention insufficient_evidence/low_reliability+high_response_low_reliability；**首次分歧t4 A0改Not tampered vs A2 call_pim，t5标签不同（PIM后）** | **C主/B次**：PIM独立c4 .837阻断Not tampered；PIM对三个TruFor候选零阴性未利用、TruFor低可靠未降权。 |
| 10 | `mnw__Real__DIV2K_valid_HR__0808__q95` | A0 Real/Not tampered；A1 Real/Not tampered；A2 Real/Uncertain；双方首裁t2=Real/Uncertain | PROBE .000804低；TruFor c1/c2/c3 .732/.711/.833、rel .363/.352/.323低；PIM planning称自然景观 | post_verdict_autonomous；全局无bbox | prior c1/c2/c3 PIM .0038/.0209/.0013（近零阴性）；独立c4 `[808,172,889,323]` .595/area .007、disjoint、actual hf .086；全局peak .698/hf .007 | final：TruFor自然景观/低可靠、PIM c4 .595近阈值disjoint、无结构解释→Uncertain；abstention insufficient_evidence/low_reliability+high_response_low_reliability+measured_but_ambiguous_nature；**首次分歧t4 A0改Not tampered vs A2 call_pim，t5标签不同（PIM后）** | **B主/C次/A次**：PIM对TruFor三候选强阴性未用于抵消低可靠TruFor；独立c4 .595弱干扰；无实质编辑证据仍过度弃权。 |

> 说明：上表“主/次归因”按任务A–H字母编码；每张的10问逐条回答（含原话、数值、PIM返回解释、最终verdict/local/report/synthesis/abstention、首次分歧确切位置与建议）已完整写入 `analysis/coordinate_pim_14183/pim_review_14183.json` 的 `manual.ten_questions` 以及 `pim_review_23.html` 对应卡片，便于逐图审阅。

### 3.3 其余13张新增PIM的逐图重建与评价

完整10项重建（原图/标签/疑点；首调/顺序/首裁；TruFor图级/候选/响应/可靠性/面积位置；PIM前解释；调用理由与具体疑点；触发来源；PIM请求/独立候选/面积/空间关系；PIM返回解释；最终verdict/local/reasoning/report/synthesis/弃权；A0/A2首次分歧）同样在 `pim_review_14183.json` 的每条 `added23` 记录（`A0/A1/A2`、`a2_first_planning_fields`、`pim_call_message`、`trufor`、`candidate_gt_hits`、`pim`、`first_divergence`、`pre_pim_per_image`、`manual`）与 HTML 卡片中逐图展开。汇总评价如下：

| sample | 结果 A0→A2 | PIM价值 | 调用合理 | 返回后使用 | 关键依据 |
|---|---|---|---|---|---|
| autosplice__41587__edited | Real/U→Fake/Tampered（纠正TP） | 有效阳性 | 合理 | 正确 | 请求c1 .742/.996/.795、mask .831/.899 overlap IoU .622、GT mask .616；最终明确引用双专家同区强支持。 |
| autosplice__51724__authentic | Fake/Tampered→Uncertain/U（错误FP→正确弃权方向） | 有效阴性 | 合理（LC触发） | 部分正确 | 请求c1 .122/.325/hf0，无独立；最终写PIM未佐证→未升级Tampered，但未恢复Not tampered；首裁t2已U且t1 call bbox差异（A0无bbox vs A2带[300,100,600,400]）。 |
| autosplice__55762__edited | Fake/Tampered→Fake/Uncertain（降级漏检） | 有效空间复核 | 合理 | 错误/不足 | 请求c1 .268/.722/.222，mask内PIM .421/hf .379、overlap IoU .376；最终承认同区overlap却因.589<PIM强档改U；A0无PIM曾Tampered。 |
| autosplice__63067__authentic | Real/Not→Real/Not（正确不变） | 无效/冗余 | **不合理/不必要** | 正确 | planning自述“补测可能不改变结论……当前证据支持Not tampered”仍调用；返回c4 .847并正确忽略，保持Not tampered。 |
| autosplice__67476__edited | Fake/U→Fake/Tampered（纠正TP） | 有效阳性 | 合理 | 正确 | PIM c2 .850与TruFor c1 overlap IoU .228、GT mask .592；最终采纳同区+PIM更强响应。 |
| columbia__canong3_canonxt_sub_15__edited | Real/U→Real/U（未改善漏检） | 无效/冗余 | 合理 | 部分正确 | PIM独立c4 .831 disjoint且GT mask IoU .066；模型正确不当同区确认、维持U。 |
| columbia__canong3_kodakdcs330_sub_18__authentic | Real/Not→Real/Not（正确不变） | 有效空间复核 | 部分合理 | 正确 | PIM独立c2 .867与TruFor c1 disjoint；模型据此判不同区域、维持Not tampered；调用理由仅泛泛“局部检测”。 |
| eb_gen_110_gecko__edited | Uncertain/U→Uncertain/U（未改善漏检） | 无效/冗余 | 合理 | 部分正确 | prior c1 .110/c2 .031/c3 0低，无PIM候选；TruFor c1/c2命中GT部分但rel低；最终仍U（A0已U）。 |
| eb_gen_110_gecko__original | Fake/U→Fake/Not（正确纠正） | 有效空间复核 | 合理 | 正确 | PIM c4 .810与TruFor c2 partial_overlap未合并、与c1/c3 disjoint；拒绝当作独立编辑证据，维持正确Not tampered。 |
| genimage__SD14__977... | Fake/Not→Fake/Not（正确不变，首裁U→Not） | 有效阴性 | 合理 | 正确 | 全局peak .280/hf0、prior≈0、无候选；PIM无佐证支持TruFor未达强档→Not tampered（阴性被正确使用）。 |
| mnw__Fake__ByteDance_Seedream_v4__6f2a... | Fake/U→Fake/U（未改善；A1无PIM曾Not） | 干扰/误导 | 合理 | 错误/不足 | 独立c4 .838 disjoint，模型称不能判Not tampered（需无高响应）→维持U；PIM独立候选阻断正确化。 |
| mnw__Fake__ByteDance_Seedream_v4__dfe536... | Fake/Not→Fake/Tampered（新增局部FP） | 干扰/误导 | 部分合理 | 错误/不足 | PIM c1 .955 overlap IoU .412被采纳，尽管TruFor c1 .719/rel .337低可靠、PIM无可靠性；truth Not tampered。 |
| mnw__Fake__Google_Imagen4__0a68... | Fake/Not→Fake/Not（正确不变） | 无效/冗余 | **不合理/不必要** | 正确 | planning自述“当前TruFor证据已足够支持Not tampered，无需补测”仍调用；PIM c4 .738被正确忽略。 |

### 3.4 取消PIM 6张反向对照明细

| sample | truth | A0 | A1 | A2 | A0 PIM | 解释 |
|---|---|---|---|---|---|---|
| autosplice__44747__edited | Fake/Tampered | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | post_verdict_autonomous；无bbox；新候选0、同区支持1、PIM max .918 | A0 PIM同区支持+强TruFor(.903/.814)正确；A2无PIM推理反而以自然内容否决强TruFor(.903/.814)→漏检（非PIM缺失单独造成，强证据采纳/反证规则有问题）。 |
| autosplice__51724__edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | post_verdict_autonomous；无bbox；新候选3、阴性True、PIM max .687 | A2无PIM仍依赖TruFor .5518/rel .9946中响应判Not tampered→漏检；取消未改善。 |
| columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | Real/Uncertain | Real/Not tampered | Real/Not tampered | last_check_retest；无bbox；新候选1、阴性True、PIM max .774 | 取消PIM局部Worsen→改善（Uncertain→Not tampered），但整体差异多因路径/提示，不证明PIM有害。 |
| genimage__Glide... | Fake/Not tampered | Fake/Tampered | Uncertain/Uncertain | Uncertain/Not tampered | last_check_retest；无bbox；新候选1、PIM max .838 | 取消PIM局部FP→正确Not tampered，但overall Fake正确→Uncertain错误；反向混合。 |
| genimage__Wukong__425... | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | last_check_retest；无bbox；新候选3、PIM max .691 | 取消PIM后Not tampered正确（A1也无PIM/Not tampered）；与PIM调用相关但方向复杂。 |
| mnw__Real__DIV2K__0824 | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | Fake/Tampered | last_check_retest；bbox `[413,198,459,325]`；新候选1、阴性True、PIM max .596 | 取消PIM后A2过度接受TruFor .832/.519为Tampered→局部FP+overall错；说明PIM在A0起到一定阴性/抑制FP作用。 |

**反向对照结论**：取消PIM组质量变化不能简单归为PIM收益或损害；同一规则下，无PIM也会出现强TruFor被否决（44747）或中档TruFor被过度采纳（0824），问题主要在证据采纳/弃权校准与路径差异。

### 3.5 PIM价值与调用/使用评价

- **有效价值（9例）**：有效阳性2（41587、67476 edited）均把原本漏检纠正为正确Tampered，且PIM命中同一GT区域；有效阴性4（51724auth、55762auth、SD14、0808）说明PIM的阴性/零响应具有可用信息——仅SD14完整用于正确Not tampered，另3例因状态/阈值未充分利用；有效空间复核3（55762edited、sub18auth、gecko original）说明同区overlap/containment/disjoint关系可帮助区分独立证据与同一事件，但55762edited未转化为保留Tampered。
- **无价值/干扰（13例）**：无效/冗余5（63067、Imagen4、sub15edited、gecko edited、9e37）、干扰/误导8（67476auth、sub04auth、sub19auth、Midjourney303、Firefly150f、Seedream6f2a、Seedream dfe、Midjourney_v7）；其中 Seedream dfe 为唯一 PIM 关联新增局部FP，9e37 为结案重写丢弃证据，63067/Imagen4为计划自述无需补测却仍调用的冗余。合理保留不确定1（sub15auth，证据张力下不确定并非纯无依据，但仍偏保守）。
- **“调用时是否合理”与“返回后是否正确使用”必须分开**：调用理由上合理18/部分合理3/不合理2；返回后正确7/部分4/错误不足12。很多问题（10张Not→Uncertain中的B/C/F/H、Seedream dfe FP）在调用时可能有具体疑点，败在返回后没有结构化消费PIM结果（prior阴性、independent disjoint、containment非独立、无可靠性图、敏感内容解释），或首裁前状态已错误退化；因此**优先修返回后证据理解/裁决与结案校验**，同时约束不必要的自主PIM调用（自述无需补测仍调用）并要求带bbox复核候选。

---

## 四、下一轮修改建议（离线建议，按优先级；本轮未改运行时）

### 优先级1：工程层——状态机/结案校验（解决H/A/F与overall/local联动）

1. **状态与证据状态显式区分**：在 `state_machine/controller.py`/状态提示/verdict校验中区分 `unmeasured`、`measured_no_strong`、`measured_negative`、`unresolved_conflict`；PROBE低档/高档仅支持整体时，不能仅因“局部未测量”就把局部锁死为Uncertain并延续到结案；允许在已测局部且无强候选+自然解释（或PIM阴性）时回退Not tampered。`sub04auth`首裁even把overall从Real改Uncertain，需为overall/local一致性加规则/断言。
2. **最终结论验收与旧文覆盖防护（F）**：对最终verdict/reasoning做工程校验：若 `executed_order` 含 `trufor/pim`，禁止最终reasoning出现“当前无任何局部编辑测量/尚未取得局部编辑测量”且仅引用probe token；必须引用实际evidence_id/关键数值，否则触发重写（用最新证据重新生成，不能复用t1/t2旧文本）。`9e37`是最小可复现测试样例。
3. **overall/local与abstention审计补全**：当前多例abstention local fallback `unknown/other`（55762auth、sub15auth、sub19auth、MJ303等），审计无法归因；需要补充模型文本/状态线索或显式弃权理由字段映射，避免以后继续“无法归因”。（注意先检查已实现规则，勿重复造轮子：§14.180/14.181已有状态提示、coverage/evidence check、final check等；本次只做缺口增量。）

### 优先级2：PIM返回后的结构化采纳/裁决（解决B/C、Seedream dfe FP与有效阴性未用）

1. **结构化处置prior/independent**：controller/evidence token已提供 `pim_region_check` 的 `requested_region`、`prior_candidate_regions`、`independent_candidate_details`、`actual_mask_response`、`spatial_relation`；下一轮提示/verdict规则应强制逐候选标注：
   - prior候选在PIM实际掩码/请求区 `high_response_pixels==0` 或近零→登记为**同区阴性**，降低该候选并支持Not tampered（51724auth/55762auth/0808/MJv7）；
   - PIM独立候选与TruFor disjoint且响应<PIM强档(.90)、无可靠性图→只记录，不得阻止Not tampered（67476auth、0808、MJv7、Seedream6f2a、sub19auth）；
   - PIM候选与TruFor containment/overlap→明确标为“同区复核/非独立”，不得重复计为独立强阳性（Firefly150f、MJ303、55762edited）；
   - **PIM alone高响应不能单独升级Tampered**（Seedream dfe .955造成FP）；需TruFor高可靠/同区组合或明确内容破绽；人物面部/上半身等高纹理自然区PIM高响应降权。
2. **维持有效阳性采纳**：41587/67476edited证明PIM同区强支持+GT命中应被采纳；规则修改不能把这两个正确Tampered误降级（保留同区证据组合升级通道，并区分GT不参与在线判断）。
3. **减少不必要PIM调用（工程+提示）**：在“规划/调用”阶段加许可条件：若planning已明确“无需补测/证据已足够支持Not tampered”，则禁止emit `call_pim`（63067、Imagen4）；要求调用必须有具体未决疑点（引用候选/区域/低可靠原因），20/23全局无bbox降低解释力——可要求在PIM针对候选复核时携带候选bbox（除明确探索性全局PIM外），并保留“全局PIM探索”的显式标注，避免把整图响应当候选复核。

### 优先级3：坐标协议与提示/模板（解决自行XY错位，保留专家引用YX）

1. **接口层统一XY转换或保持YX改提示**：当前 `CoordinateTransformer`/message_builder/parser/专家/离线评估全YX；由于上游Qwen-VL常见XY且本轮自行框7偏XY/1偏YX，建议在**模型输出→内部管线的adapter层**显式做坐标顺序选择：若改XY，message_builder的 `PROMPT_MID`/深判块、示例、parser、单元测试同步一次转换；若保留YX，需强化示例/自检并在首轮框后加入“坐标顺序校验/可选双框确认”防止错位。无论哪种，**PIM请求/最终候选复制专家候选的路径必须保持当前YX数值直传并打标 `candidate_reference=true`**（4/4 PIM请求、17/17最终候选当前自动复制正确；不要对它们二次交换，也不要用GT在线选择方向）。
2. **保留§14.181动态状态提示与深观察优先规划模板**：其60图有效（状态冲突0/138；有效bbox18 vs0；LC退回下降）；下一轮只增补“证据状态/阴性/PIM返回结构化”规则，保留Visual Observation→Suspected Anomalies→Suspected Region→Tool Target顺序与字段名兼容（parser按字段名解析已实现，避免重复实现）。
3. **融合§14.180设计**：保留其强制覆盖/未测提示、LAST CHECK重测和覆盖检查的有效部分；本轮证明自主PIM调用已足够多（22/23 post_verdict_autonomous），应把“未测工具覆盖”保留在明确未决冲突（如TruFor边界候选/可靠性与响应冲突），而非程序性补测；同时保留§14.180工具调用审计，防止旧式“无局部测量”旧文覆盖（F）。

### 优先级4：分层落地顺序（工程→提示→采纳→SFT，避免同时改难归因）

- **工程层**（先）：状态机overall/local规则与断言；结案reasoning-evidence一致性校验；PIM prior/independent结构化结果接入verdict提示/校验；坐标adapter与candidate_reference标记；abstention审计补全。均可离线单测/小回放验证。
- **提示层**（次）：证据状态说明、阴性/无强候选→Not tampered、PIM containment非独立/独立低于强档不阻Not tampered、不得自述无需补测仍调PIM；修改后先用固定60图重测A2（只跑MLLM重放已有专家缓存或新run需用户许可）。保留§14.181模板字段。
- **采纳/裁决层**：阈值组合与采纳规则（TruFor可靠性极低/中档、PIM无可靠性、同区overlap/containment权重）通过在现有60图trace上离线重放（不改运行时）先评估，再与小规模运行时A/B对照，避免只凭直觉改阈值。
- **SFT层**（最后）：仅在工程/提示稳定后考虑，用正反例（41587/67476edited正例；9e37旧文覆盖反例；Seedream dfe PIM-alone FP；10张10问阴性未用）构造训练/评测样本，暂不开展。

---

## 五、交付物、复现与限制

- **脚本**（只离线读写）：
  - `scripts/analyze_coordinate_order_14183.py` → `coordinate_audit_14183.json/.csv`、`coordinate_stats_14183.json`、`review_14183/assets/coord/*`、`coordinate_review_14183.html`
  - `scripts/analyze_pim_reviews_14183.py` + `scripts/review_14183_pim_manual.py` → `pim_review_14183.json/.csv`、`review_14183/assets/pim/*`、`pim_review_23.html`
  - 共用 `scripts/review_14183_common.py`；复用 `scripts/analyze_deep_state_visual_order_14181.py` 的trace/parser/GT helper 与 `scripts/eval200_14142_common.py` 的mask/metrics helper。
- **复现命令**（cwd `/root/autodl-tmp/innovation_project`；纯CPU离线，不调用GPU/模型）：
  ```bash
  python scripts/analyze_coordinate_order_14183.py
  python scripts/analyze_pim_reviews_14183.py
  ```
- **输出规格**：coordinate 40 rows（19 self +4 PIM request ref +17 final ref），23 张坐标五联图（19 self+4 pim ref）；PIM added23/removed6 rows + stats + manual; 23 张 PIM 五联图（原图+框 / TruFor异常图 / TruFor可靠性图 / PIM响应图 / GT mask/bbox）。所有图像相对路径位于 `review_14183/assets/`，移动/下载需保持整目录结构。
- **限制与诚实声明**：
  1. 双坐标仅诊断，不用GT在线选优、不改正式结果；人工文字一致性与PIM价值/调用合理性/使用正确性为主观离线审阅，证据与原话已逐条保留供复核。
  2. GT mask仅18个编辑样本，未编辑42图无GT mask；GT IoU仅覆盖有mask案例，不把无mask当负样本；定位偏差案例（如ostrich edited、55762edited c1）与坐标顺序需分开。
  3. PIM响应图缓存只匹配到A2实际调用PIM的24个token（24/24）；其余36图无PIM测量，坐标页PIM字段标注unavailable；TruFor60/60匹配。
  4. 未重跑任何MLLM/专家；A0/A1引用§14.180 worktree完整records/traces；A2引用§14.182完整60图；未合并main。
