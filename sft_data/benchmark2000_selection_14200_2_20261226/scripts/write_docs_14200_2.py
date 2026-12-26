#!/usr/bin/env python3
"""Generate BENCHMARK2000_SELECTION_REPORT.md and append §14.200.2 updates to
BENCHMARK2000_INVENTORY.md, BENCHMARK2000_PLAN.md, plan.md, KNOWN_ISSUES.md."""
from __future__ import annotations

import collections
import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/benchmark2000_selection_14200_2_20261226"
OUT = ROOT / "dataset/benchmark2000_v1_candidate"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")


def J(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main() -> int:
    s0 = J(EXP / "analysis/stage0_summary.json")
    casia = J(EXP / "analysis/casia_audit.json")
    s2 = J(EXP / "analysis/stage2_selection_summary.json")
    s5 = J(EXP / "analysis/stage5a_summary.json")
    iso = J(EXP / "analysis/isolation_report.json")
    maskrep = J(OUT / "manifests/mask_validation_report.json")
    review = J(OUT / "manifests/review_status.json")
    wbs = J(EXP / "analysis/workbench_summary.json")
    wbv = J(EXP / "analysis/workbench_validation.json")
    asc = J(EXP / "analysis/autosplice_strict_audit.json")
    bl = J(EXP / "work/selection_blacklist.json")
    dist_rows = list(csv.DictReader(open(OUT / "manifests/distribution_summary.csv",
                                         encoding="utf-8-sig")))
    ext = J(EXP / "work/extracted_records.json")
    formal, reserve = ext["formal"], ext["reserve"]

    def drows(section, dim):
        return [r for r in dist_rows if r["section"] == section and r["dimension"] == dim]

    # formal content truth table
    content_tbl = []
    for t in ("R", "G", "T", "E"):
        for cl in ("person_face", "document_text", "nature_animals_plants",
                   "architecture_city_transport", "products_food_indoor",
                   "activity_sports_news_complex"):
            a = sum(1 for x in formal if x["truth_group"] == t and x["content_class"] == cl)
            tgt = s2["targets"][t][cl]
            content_tbl.append(f"| {t} | {cl} | {a} | {tgt} | {a-tgt:+d} |")
    era_tbl = []
    et = J(OUT / "manifests/distribution_summary.json")["targets"]["era_formal"]
    for e in ("2000-2009", "2010-2016", "2017-2021", "2022-2023", "2024-2026"):
        a = sum(1 for x in formal if x["era_bin"] == e)
        t = et[e]
        era_tbl.append(f"| {e} | {a} | {t} | {a-t:+d} |")
    ds_rows = []
    dsf = collections.Counter(x["dataset"] for x in formal)
    dsr = collections.Counter(x["dataset"] for x in reserve)
    for d in sorted(dsf):
        tr = "/".join(str(sum(1 for x in formal if x["dataset"] == d and x["truth_group"] == t))
                      for t in ("R", "G", "T", "E"))
        ds_rows.append(f"| {d} | {dsf[d]} | {dsr.get(d,0)} | {tr} |")
    # quota row actual vs planned
    quota_rows = []
    for sec, key, label in (("formal", "dataset_truth", "formal")  ,):
        pass
    # module/truth summary
    mod_tbl = []
    for m, ml in (("M1_whole_400", "400 整图生成标准"), ("M2_local_600", "600 局部篡改标准"),
                  ("M3_cross_1000", "1000 跨领域泛化")):
        row = [ml]
        for t in ("R", "G", "T", "E"):
            row.append(str(sum(1 for x in formal if x["module"] == m and x["truth_group"] == t)))
        row.append(str(sum(1 for x in formal if x["module"] == m)))
        mod_tbl.append("| " + " | ".join(row) + " |")
    # edit method table
    em_counts = collections.Counter(x["edit_method"] for x in formal)
    edit_tbl = "\n".join(f"| {k} | {v} |" for k, v in sorted(em_counts.items(), key=lambda kv: (-kv[1], kv[0])))
    # generator key table
    gen_counts = collections.Counter(x["generator"] for x in formal)
    gen_tbl = "\n".join(f"| {k} | {v} |" for k, v in sorted(gen_counts.items(), key=lambda kv: (-kv[1], kv[0])))
    # reserve table
    res_truth = collections.Counter(x["truth_group"] for x in reserve)
    res_mod = collections.Counter((x["module"], x["truth_group"]) for x in reserve)
    # masks
    mf = maskrep["formal"]
    mr = maskrep["reserve"]
    # blacklist categories
    bl_reasons = collections.Counter(bl["reasons"].values())
    # content exact/auto
    exact_n = sum(1 for x in formal if not x["content_source"].startswith("auto"))
    auto_n = len(formal) - exact_n
    # disk
    dfout = subprocess.check_output(["df", "-B1", "/root/autodl-tmp"], text=True).splitlines()
    parts = dfout[1].split()
    free_gb = round(int(parts[3]) / (1024 ** 3), 2)
    ds_mb = round(sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / (1024 ** 2), 1)
    # report
    rep = f"""# BENCHMARK2000_SELECTION_REPORT — §14.200.2 2000图正式候选+200候补选样、隔离、质量与审核报告

- 生成时间：{NOW}；分支 `codex/benchmark2000-inventory`（基于 main `a6138164`）；正式 Base 运行时 `ff2f5370` **未改**。
- **状态**：正式候选 2000 + 独立候补 200 已全部完成离线选样、标准化和审核工作台构建；**未冻结测试集、未运行任何鉴伪模型/专家/模型推理、未开展 SFT、未合并 main**。本报告与工作台等待用户审核。
- 固定种子：`20261226`。本轮仅做数据准备；所有真值来自原数据集定义/生成过程，不依据专家分数或检测结果筛选。
- 交付：`dataset/benchmark2000_v1_candidate/`（正式+候补+manifest+离线元数据+工作台）；轻量脚本/统计 `sft_data/benchmark2000_selection_14200_2_20261226/`；轻量统计与文档入 Git，原始图片/掩码/完整工作台/大型ZIP保留云端不入 Git。

## 1. Stage 0：CASIA v1.0 核对与环境

- 上传位置：`dataset/CASIA/CASIAv1.zip`（95,106,074 B，SHA-256 `{s0['casia_files'] and casia['checks']['outer_sha256'][:16]}…`）内含 `数据集文件夹/CASIAv1/{{Au.zip, Modified Tp.zip, Original Tp.zip}}`；独立 `dataset/CASIA/CASIA 1.0 groundtruth.zip`（941,027 B，SHA-256 `{casia['checks']['gt_sha256'][:16]}…`）。
- **CRC/解码**：外层 ZIP、3 个嵌套 ZIP、GT ZIP 的 `testzip()` 均为 None（无坏成员）；全部图片解码 0 错误：Au 800 张（800 unique SHA）、Modified Tp 921 张（921 unique）、Original Tp 921 张（921 unique）。
- **Original Tp vs Modified Tp**：888 个同 basename 文件字节完全相同；`FileNameCorrection.xlsx` 的 33 条改名/移动映射全部核对：旧名存在、新名存在、字节一致；因此 Original Tp 与 Modified Tp 是同一批 921 张篡改图的重复拷贝（仅 33 个文件名/文件夹修正），**不重复计数**，最终唯一篡改内容 921 张。
- **配对与掩码**：GT 920 PNG + 2 个列表 + 1 xlsx；920/920 解码成功、0 空掩码、0 尺寸不匹配；1 张篡改图 `Tp/Sp/Sp_D_NRN_A_cha0011_sec0011_0542.jpg` 缺对应掩码，**排除**；其余 920 张可用（copy_move 459 + splicing 461）。掩码尺寸 384×256(819)/256×384(99)/384×246(1)/334×500(1)，均与对应 Modified Tp 图像尺寸一致；EXIF orientation 仅 None/1，无方向翻转风险。1 张掩码 `Sp_D_NNN_R_cha0084_sec0061_0369_gt.png` 有 3 个中间像素（0/52/64/76/255，33034 前景），按 >127 归一为二值并记录 minor flag，保留可用。
- **操作类型识别**：使用 Modified Tp 的 `Tp/CM`（copy-move，459）与 `Tp/Sp`（splicing，461）目录，结合 GT 同目录及 `CopyMove_groundtruth_list.txt`(459)/`Splicing_groundtruth_list.txt`(461) 核验一一对应；filename correction 的 9 张 Sp→CM 与 20 张 CM→Sp 映射全部生效。
- **空间对齐核验**：对每张 Tp 以其文件名主 base id 对应 `Au` 原图做差异富集（changed_region enrichment, threshold diff>18）验证：enrichment 最小值 1.381、1%分位 6.174、中位 300.749、最大 995536.714；显著高于1说明掩码前景与真实改动区域对齐；无 weak_changed_region/weak_edge 标记。Au 800 张与 Tp 921 张的 base 关系：226 个主 base 被多张篡改图复用、206 个 base 同时出现为主/供体；选样按 base 组与 donor 组双重唯一隔离（见 §4）。
- **CASIA 选样**：正式 80 = R30 + T50（copy-move 25 / splicing 25）；候补 8 = R3 + T5（CM3/Sp2）；所有 R/T 的 base/donor 组互斥（R 不使用任何 T 主/供体 base）；无重复计数 Original Tp。
- 环境：分支 `codex/benchmark2000-inventory`；磁盘当前 `/root/autodl-tmp` 250GB，可用 **{free_gb}GB**；数据集根约52GB；未提取大型归档，按需 read zip/tar/LMDB/parquet；仅导出2200入选标准化图片与掩码。

## 2. 主配额、实际数据集贡献与替补

### 2.1 模块×真值（正式候选 2000）

| 模块 | R | G | T | E | 合计 | 目标 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(mod_tbl)}
| **合计** | **800** | **400** | **650** | **150** | **2000** | **2000** |

候补 200：M1 40（R20/G20）、M2 60（R25/T35）、M3 100（R35/G20/T30/E15），合计 R80/G40/T65/E15，与正式集 source/base/page_group 完全互斥。

### 2.2 数据集实际贡献（正式 / 候补 / 正式 R-G-T-E）

| 数据集 | 正式 | 候补 | 正式 R/G/T/E |
|---|---:|---:|---|
{chr(10).join(ds_rows)}
| **合计** | **2000** | **200** | **800/400/650/150** |

实际使用 **18 个数据集组**（`Synthbuster/RAISE-1k` 按配额表合并计1组；若拆分 Synthbuster fake 与 RAISE-1k real 为19个底层来源）。AutoSplice=0（严格隔离后替换）；CORD/MNW 未用于正式计分；DSO-1/NIST16/TGIF/TGIF2/SynthWildX 按用户要求放弃/未下载。

### 2.3 与用户配额表的差异及替补（全部记录）

1. **AutoSplice 新闻编辑 50 → 实际 0**：按“所有已知SFT训练、验证、候选、教师轨迹及LoRA实验数据”严格口径，AutoSplice 直接历史229 + SFT候选池全部2173 base 的并集覆盖 2272/2273 base，**仅剩1个 base**（`{asc['strict_remaining_bases']}`）；即使只算 direct+train 也仅193 base。无法满足 R20+T30=50；为保证隔离，整源排除，M3 同模块同真值替补为 **FakeFlickr R20/T30=50**（unseen source groups，真实/生成底图局部编辑，记录 `quota_row=AutoSplice`、`substitution=true`、`planned_dataset=AutoSplice`、`actual_dataset=FakeFlickr`）。FakeFlickr 实际正式贡献 244（原150综合+40E专项+50替补+4 EditBench替补）。
2. **EditBench E 60→56 + FakeFlickr E 40→44**：`editbench_verification_20261128` 对 5 个生成样本（`eb_gen_015_sawfish,025_dog,029_pig,064_triangle,114_three`）做过 TruFor/agent 核验；其中4个（除064已在历史direct外）落入剩余池并被选中，按严格历史隔离排除；EditBench 剩余可用恰为56，全部用于正式 E 专项；缺少的4张 E 由 FakeFlickr E 替补（E 专项仍100=EditBench56+FakeFlickr44；E总150不变）。
3. **GenImage 47**：严格排除直接历史使用+旧 SFT train 后恰剩47（19R+28G），全部使用；所有47张 audit `no_known_use=true, old_split=test, usage_flags=[]`，**未放宽旧 SFT split**。候补无法从 GenImage 取（47已全部在正式），候补 R3+G2 替补为 WildRF（同模块整图真值，记录 substitution）。
4. **OpenForensics R9**：Val 全库仅9张 Real-only，全部用于正式 M2 R9；候补 R1 替补为 IMD2020 R1（`quota_row=OpenForensics`，记录 substitution）；OpenForensics 正式合计100（M2 80 + 人脸专项T20），候补9（T）。
5. **其他配额保持**：Columbia 60（31R/29T）、CASIA 80、COVERAGE 60、Korus 90+hardR20+extT30=140、IMD 110+hardR20=130、CoCoGlide 120+hardR20+extT30=170、FakeFlickr（244含替补）、FFHQ-FM-GAN 110（R60/T50）、FFHQ-FM-Diffusion T20、AIForge 120、DocTamper 30、WildRF 251（M1 101 +未见G30 +网络100 +困难R10 +扩展R10）、Chameleon 172（M1 92+未见G50+扩展R20+困难R10）、AIGI 90（M1 80+未见G10）、Synthbuster/RAISE 120（M1 80+未见G10+困难RAISE R20+扩展RAISE R10）。
6. **候补构成（200）**：WildRF26、Chameleon19、FakeFlickr30、CoCoGlide17、Korus14、IMD2020 14、Synthbuster/RAISE-1k 13、AIForge12、FFHQ-FM-GAN11、OpenForensics9、AIGI-Bench9、CASIA8、COVERAGE6、Columbia6、DocTamper4、FFHQ-FM-Diffusion2；合计200，R80/G40/T65/E15。
7. **历史未见来源**：跨域 M3 中来自历史未使用数据集（Chameleon/WildRF/Synthbuster·RAISE/AIGI/CoCoGlide/Korus/IMD2020）的样本精确 **400/1000**；另外600为已见数据集中的未见样本（FakeFlickr 新 source groups、EditBench 新 source ids、FFHQ/AIForge/DocTamper/OpenForensics 新 base/page groups）；两类在 truth/工作台 `history_unseen_dataset` 与 `isolation_class` 分开记录。全正式集合计历史未见数据集源 1153。

## 3. 内容、编辑类型、年代、生成器、篡改面积分布

### 3.1 内容类别 × 真值（正式实际 / 目标；差值）

| 真值 | 内容类别 | 实际 | 目标 | 差 |
|---|---|---|---:|---:|
{chr(10).join(content_tbl)}

- 总计：人物、人脸 580/400（+180）；文档、票据、海报、场景文字 370/350（+20）；风景、动物、植物 436/350（+86）；建筑、城市、交通 223/300（-77）；商品、食物、室内物品 368/300（+68）；活动、体育、新闻、复杂合成 23/300（-277）。
- **精确元数据 vs 自动估计**：仅 **{exact_n}/2000** 的内容标签来自可靠元数据（CoCoGlide 73类170、EditBench prompt/object 56、AIForge+DocTamper 文档域150、OpenForensics+FFHQ 人脸域230、CASIA 文件名类别80）；其余 **{auto_n}/2000** 为离线经典特征自动预分类（ExtraTrees，5折OOF=66.74%，activity召回0、architecture召回0.2）并多数标记低置信度/待人工确认，**不是鉴伪证据、也不能当作精确人工标注**。
- **结构性偏差与解释**：T 人物231 vs 目标130 超额主要来自配额强制的精确人脸源（OpenForensics T91 + FFHQ-FM-GAN T50 + Diffusion T20 = 161 已超过 T 人物目标130），另加自动人脸预测；R/T 人物与文档精确来源充足，但 G 文档23/40、G 建筑36/70、G 活动1/60、E 建筑3/25、E 活动0/30 明显不足；活动类因自动分类器训练样本仅17且无专用元数据，自动识别不足，不能强行改标签凑配额。
- **纯AI人脸/纯AI文档与E人脸/E文档核对（按现有内容标签，自动类需人工确认）**：G 人物110（目标80，含 GenImage G 人脸检测/Chameleon/WildRF/AIGI等自动类；无专用纯AI人脸生成源，不能保证全部为纯人脸）、G 文档23（目标40，缺17；无专用纯AI文档生成器，Chameleon/WildRF/AIGI 的自动文档类需人工确认）；E 人物43（目标30）、E 文档27（目标10）均为自动/元数据组合（EditBench writing 类部分 + FakeFlickr 自动类），须人工在工作台确认数量与质量。CORD 未纳入正式计分。
- 以上按任务要求优先保持模块/RGTE/隔离约束，记录偏差，不擅自改配额。

### 3.2 年代分布（按数据集首次公开/版本年份；二级目标）

| 年代 | 正式实际 | 目标 | 差 |
|---|---:|---:|---:|
{chr(10).join(era_tbl)}

- 偏差由固定数据集配额的结构性年份分布导致：2000–2009（Columbia60+CASIA80=140）超出40；2010–2016（COVERAGE60+Korus140=200）缺100；2017–2021（IMD2020 130+OpenForensics100=230）缺120；2022–2023 553（+53）；2024–2026 877（+127）。候补年代：2000–2009 14、2010–2016 20、2017–2021 23、2022–2023 47、2024–2026 96。年代为二级目标，不破坏主配额；若后续需严格年代，需要调整数据集配额或获取 CASIA v1(2009)/DSO/NIST 等。

### 3.3 编辑方式与生成器分布（正式 2000）

| 编辑方式 edit_method | 数量 |
|---|---:|
{edit_tbl}

关键生成器/变体细分：
- **GenImage G 28**：BigGAN6、VQDM5、ADM5、Wukong4、Midjourney3、SD14 2、SD15 2、Glide1（严格隔离47池中全部28张G，容量受严格隔离限制）。
- **Synthbuster G（含未见G+reserve）**：9生成器全部覆盖：stable-diffusion-xl 7、dalle2 6、dalle3 6、firefly 6、midjourney-v5 6、stable-diffusion-2 6、glide 5、stable-diffusion-1-3 4、stable-diffusion-1-4 4（正式50；候补5另覆盖SD1-3/SD1-4/SD2）。RAISE-1k 真实70（正式）+8（候补）。
- **WildRF 平台**：正式 reddit 107、twitter 76、facebook 68（含网络传播 row 明确覆盖 facebook R8/G10、twitter R10/G16、reddit R22/G34）；共251正式+26候补。
- **FakeFlickr 变体**：正式 R50（Flickr real original）、G40（flux_1_dev20 / sd_3_5_large20）、T60（real_rescaled × flux_fill30 / sdxl_inpaint30）、E94（flux_1_dev×flux_fill24, flux_1_dev×sdxl_inpaint24, sd_3_5_large×flux_fill23, sd_3_5_large×sdxl_inpaint23）；同一 source group 全局唯一。
- **FFHQ-FM-GAN 编辑属性**（T50）：not_smile7、female7、young6、not_surprised6、smile6、old6、male6、surprised6；Diffusion T20；FFHQ GAN pristine R60。
- **Korus 相机**：Nikon_D7000 35、Sony_A57 35、Nikon_D90 35、Canon_60D 35（正式140）。
- **AIForge 文档**（120正式=60R+60T）：xfund94、cord13、wildreceipt9、sroie4；语言 zh14、de14、ja14、fr13、it13、pt13、en13、es13、id13；doc_type receipt/form；生成器 openai-gpt-image-2。
- **DocTamper**：Testing15、SCD10、FCD5（按 mask 面积三分位轮换）；**CASIA T50**：copy-move25 / splicing25。
- **其余完整生成器分布**（正式）：
{gen_tbl}

### 3.4 掩码类型、面积、单/多区域、分辨率与格式

| 项目 | 正式 | 候补 | 目标/备注 |
|---|---:|---:|---|
| 总图像 | 2000 | 200 | R/G 1200/120 无掩码；T/E 800/80 有掩码 |
| exact_pixel_binary | {mf['exact_binary_pixel_masks']} | {mr['exact_binary_pixel_masks']} | CASIA/COVERAGE/FFHQ/AIForge/DocTamper/IMD/CoCo |
| exact_pixel_3level | {mf['exact_3level_pixel_masks']} | {mr['exact_3level_pixel_masks']} | Korus 0/128/255 原样保留，未二值化 |
| exact_pixel_request_region | {mf['request_region_pixel_masks']} | {mr['request_region_pixel_masks']} | FakeFlickr/EditBench 请求编辑区域 |
| polygon_rasterized | {mf['polygon_rasterized_masks']} | {mr['polygon_rasterized_masks']} | OpenForensics 人脸多边形栅格化（face-region，非精确edit mask） |
| weak_boundary_edgemask_rgb | {mf['weak_boundary_edgemask_rgb']} | {mr['weak_boundary_edgemask_rgb']} | Columbia 4色边界/区域图（弱标注，不声称精确mask/bbox IoU） |
| 小目标 <2% | {mf['area_bins'].get('small_lt_0.02',0)} | {mr['area_bins'].get('small_lt_0.02',0)} | 含 AIForge/DocTamper 小文字字段 |
| 中目标 2–15% | {mf['area_bins'].get('medium_0.02_to_0.15',0)} | {mr['area_bins'].get('medium_0.02_to_0.15',0)} | |
| 大范围 >15% | {mf['area_bins'].get('large_gt_0.15',0)} | {mr['area_bins'].get('large_gt_0.15',0)} | 含7张≥80%已标记待人工；无≥95% full/near-full |
| 弱标注/无面积 | {mf['area_bins'].get('not_applicable_weak_or_none',0)} | {mr['area_bins'].get('not_applicable_weak_or_none',0)} | Columbia 29/3 |
| 多区域掩码 | {mf['multi_region_masks']} | {mr['multi_region_masks']} | 显著连通域>1 |
| 单区域掩码 | {mf['single_region_masks']} | {mr['single_region_masks']} | 显著连通域≤1 |
| bbox IoU / mask IoU适用 | {mf['bbox_iou_applicable']} / {mf['mask_iou_applicable']} | {mr['bbox_iou_applicable']} / {mr['mask_iou_applicable']} | 排除 Columbia weak 29/3；均含 polygon rasterized91/9 |
| 原始格式 JPEG/PNG/TIFF/WEBP | 928/769/260/43 | — | 长边>2048 273张；resized正式321张/候补29张 |
| 标准化尺寸 | 长边≤2048, pixels≤2,359,296 | 同 | EXIF方向已处理（selected EXIF orientation 仅 None/1，方向变换0例；pixel consistency max MAE 3.9147） |

- 正式掩码面积分位：min0.0075%、5%=0.0977%、25%=2.975%、中位7.976%、75%=17.738%、95%=53.74%、max94.456%；reserve max60.4%。
- 正式大区域≥80%共7张（EditBench 1、FakeFlickr 2、IMD1、CoCoGlide3，最大94.46%），已列入待人工决策；无≥95% full-image mask（FakeFlickr 52 + CoCoGlide 5 全库近满掩码候选均已黑名单排除）。
- **定位真值计数回答**：T/E共800有掩码。直接像素级掩码 470 = exact_pixel_binary 380 + exact_pixel_3level 90；另有 request-region pixel mask 210（像素级请求区域）；polygon rasterized 91（OpenForensics face-region，向量转栅格）；weak boundary edgemask 29（Columbia，不可作精确像素真值）。若按“可用于 mask/bbox IoU 的定位真值”计为 **771/800**（含 polygon rasterized，不含弱边界）；严格直接像素掩码470（+请求区域210）。

## 4. 严格隔离、去重与近重复

### 4.1 选样前黑名单排除（348个候选，原因分类）

| 原因 | 排除候选数 |
|---|---:|
| Chameleon real 与 GenImage Real 1000 UUID 完全相同（跨数据集底图复用） | 95 |
| FakeFlickr 掩码面积≥95%（全图/近满掩码，非局部） | 52 |
| IMD2020 重复 original 文件夹合并/重复原始图簇 | 51（50 folder merge + 1 原始图簇） |
| WildRF raw-byte 重复簇（reddit/twitter 相邻重复文件） | 75 |
| Columbia 历史衍生开发集（columbia_uncompressed_20261201 / columbia_b7_20261202） | 25 |
| Columbia 正式内部疑似同源对（canonxt T 替换） | 1 |
| FFHQ-FM GAN/Diffusion 历史使用 ID 并集（跨变体底图复用） | 22 |
| OpenForensics Val 与历史 eval/pilot50 视觉重复（不同文件名） | 15 |
| EditBench verification-5 已 TruFor/agent 处理 | 4 |
| Synthbuster/RAISE-1k raw-byte 重复簇 | 3 |
| CoCoGlide 掩码面积≥95%（全图/近满） | 5 |

- 另：CASIA 1张缺 mask 篡改图排除；Original Tp 921张重复拷贝不计数；AutoSplice 2272 base 历史/SFT候选覆盖后整源排除；§14.200.1 历史直接重叠源（GenImage 1198、MNW155、AutoSplice229、Columbia70、EditBench60、FakeFlickr85、COVERAGE30、OpenForensics18、DocTamper18、CORD14、FFHQ-Diffusion24、FFHQ-GAN30、AIForge18）均已排除/隔离。
- **§14.200.1 遗漏的新发现**：① Chameleon real 14864 含 GenImage Real 1000 全部 UUID（精确同图）；②Columbia 两个开发目录33个 stem（其中25个不在原direct70）；③ EditBench verification-5 中4张原被划为剩余池；④ FFHQ GAN/Diffusion 历史使用ID并集54，跨变体1张被选中；⑤ OpenForensics Val 存在15张与历史 eval/pilot50 近似重复（不同文件名，dHash0-2/phash0-6）；⑥ FakeFlickr/CoCoGlide 有全图掩码。以上全部已加入黑名单并重新选样，已写入 KNOW_ISSUES。

### 4.2 全量检查结果（2200正式+候补）

- **标准化一致性**：2200/2200 通过；raw source SHA 重读全部一致；standardized SHA 全部一致；尺寸限制全部通过；方向全部一致；解码像素一致性 MAE_128 mean **{iso['standardization_consistency']['mae_128_mean']}**、max **{iso['standardization_consistency']['mae_128_max']}**（阈值8.0），0失败。
- **掩码文件校验**：0失败（文件存在、SHA、尺寸、binary mask 非空/面积漂移≤0.01）。
- **精确哈希重复**：正式+候补内 raw SHA 重复组 **0**，standardized SHA 重复组 **0**；对历史 18,405 张参考图精确重叠：意外 **0**；同源参考 **47条**（GenImage 47 张严格隔离样本与旧 split_v2 参考同源；全部 audit no_known_use=true/old_split=test/usage_flags=[]，属于配额明确保留的严格隔离集合，非历史模型使用）。历史库包括 orig60/history200/pilot50/eval30/eval260 raw+std、SFT split_v2 全部、GenImage audit known_use 967、AutoSplice q95 5842、Columbia dev50、EditBench verification10、SFT trial/LoRA/候选清单扫描630等。
- **正式 vs 候补**：source/base/page_group 全互斥；near-dup formal-reserve 对 **0**；exact hash 重复0。
- **候补内部**：near-dup 对0。
- **正式内部疑似近重复**：1对（AIForge-Doc-v2 `000003975:T` vs `000003968:T`，xfund_01075 vs xfund_01059；dHash2/aHash0/pHash2，幅面一致，不同 XFUND 表单源，像素MAE 7.23/差异>10像素6.68%）；已标记待人工，**未自动认定为重复/未自动替换**。
- **正式 vs 历史疑似近重复**：6条记录=1张样本（AIForge `000004039:T`/xfund_01273 vs 历史 xfund_00662，pHash14、dHash4、aHash3；不同 XFUND 模板/字段页，模板相似），已标记待人工，非精确重复。
- **跨模块/跨数据集**：选样时强制同一 source/base/page_group 仅一样本；Korus/RAISE 12个共享 RAISE stem 通过 Korus 先排除；FFHQ 354共享ID经 union 黑名单与统一 source_key；FakeFlickr 同源多版本跨 R/G/T/E 唯一；AutoSplice 0；AIForge page_group 唯一；IMD 同 folder 唯一；CoCoGlide 同 ID 唯一；GenImage Real 与 Chameleon 重叠已排除。
- **残留风险**：① 未对全部数十万原始池做全局 pHash，仅对入选2200做了完整两两筛查与历史18405参考筛查；② AIForge xfund 模板文档视觉相似，哈希近似可能误报（已留人工）；③ Columbia 无官方 auth/spliced 同源映射，除已发现近重复对外，仍可能存在底图组件级弱关联；④ Chameleon/WildRF 无内容标签和源ID，内容分类为自动；⑤ GenImage 47 在旧 test split 参考中（audit无使用）；⑥ 未运行鉴伪模型，不评估“检测难易”筛选。

## 5. 自动检查、待人工决策与工作台

- 自动检查（与人工审核分开记录）：正式 pass **{review['summary']['formal'].get('pass',0)}**、pass_with_notes **{review['summary']['formal'].get('pass_with_notes',0)}**、needs_human **{review['summary']['formal'].get('needs_human',0)}**；候补 pass {review['summary']['reserve'].get('pass',0)}、pass_with_notes {review['summary']['reserve'].get('pass_with_notes',0)}、needs_human {review['summary']['reserve'].get('needs_human',0)}。
- **自动待人工决策**：正式 **{review['summary']['formal_needs_human']}** 张 + 候补 **{review['summary']['reserve_needs_human']}** 张 = **{review['summary']['formal_needs_human']+review['summary']['reserve_needs_human']}** 张（工作台“待人工决策”页集中浏览，全部2200仍可浏览）。原因（可多重）：
  - 正式：`content_class_auto_very_low_confidence` 520、`mask_large_or_full_region_ge80pct` 7、`near_duplicate_suspected` 3、`image_very_dark` 2、`image_very_bright_non_document` 1（532唯一）。
  - 候补：`content_class_auto_very_low_confidence` 57。
  - 提示但非待人工：mask_multi_region（正式203/候补22）、mask_very_small（信息性小目标，主要AIForge/DocTamper文字字段）、AIForge白底文档 very_bright 18+2（正常票据/表单）、Columbia弱边界29/3。
- 工作台功能：静态离线 HTML+JS（file://双击可用，无外网/CDN）；首页总览（数量、数据集、模块R/G/T/E、内容、年代、配额差、隔离、掩码质量、待人工与审核进度）；高密度卡片（desktop默认缩略图200px一行6-8张，可160–420px调节，分页40/60/100/200，支持虚拟滚动不依赖）；点击查看1024px大图、GT掩码、半透明叠加、编辑区域裁剪；有参考图时并排（参考图标注“不进入模型输入”，仅T/E可用530+52张）；筛选/搜索：角色/模块/数据集/RGTE/内容/年代/编辑方式/掩码类型/面积分档与min-max百分比/历史未见/风险异常/人工状态/sample_id·source_id·dataset·编辑方式·备注；审核操作：通过/需替换/真值存疑/掩码存疑/内容分类调整/待进一步确认/备注；localStorage保存、JSON/CSV导入导出；正式样本可选同类候补并记录建议替换关系，不自动改正式清单。
- 工作台验证：`{wbv['pure_js_result']}`（Node纯逻辑：筛选/搜索/分页/存储/导入导出/替换建议）、`{wbv['dom_js_result']}`（DOM stub：初始化/总览/切页/60卡/打开详情/状态保存），ZIP CRC无坏成员、7594文件与目录一致、asset refs 7590全部存在。人工审核初始全未审（human_reviewed=0），等待用户审核。
- 工作台位置/大小/SHA-256：
  - 目录：`{wbs['workbench_dir']}`（{wbs['workbench_dir_mb']}MB，assets {wbs['assets_n']}个文件，{wbs['assets_total_mb']}MB）
  - 独立ZIP：`{wbs['zip_path']}`
  - ZIP大小：**{wbs['zip_bytes']} B（{wbs['zip_mb']} MB）**；SHA-256：**{wbs['zip_sha256']}**（校验文件 `{wbs['zip_path']}.sha256`）
  - 目录含 `index.html`(8,460B)、`app.js`(40,395B)、`data.js`(4,622,366B)、`README.txt`、`assets/`（thumb2200、large2200、mask880、overlay880、crop848、ref582）。

## 6. 数据目录、可复现性与磁盘

- 候选目录结构：`dataset/benchmark2000_v1_candidate/{{README.md,inputs.json,truth.json,images/,masks/,reserve/{{images,masks,inputs.json,truth.json}},manifests/{{candidate_manifest.csv/json,reserve_manifest.csv/json,preprocessing_manifest.csv,isolation_report.json,distribution_summary.csv/json,mask_validation_report.json,review_status.json,batches.json,workbench_summary.json}},offline/source_provenance.json,review/,analysis/}}`。
- 模型可见 `inputs.json` 仅含 `sample_id,image,batch,order`（正式2000，100批×20；`reserve/inputs.json` 仅 sample_id,image,reserve_order）；数据集/真值/来源/掩码/编辑类型全部仅存放在离线 `truth.json`/manifest/offline，不得作为模型输入。
- 分批次优：100批每批精确4 M1+6 M2+10 M3；每批R8/G4固定，50批T7E1+50批T6E2；A/B×P1/P2四组合各25批；各(模块,真值)样本按数据集round-robin再批内shuffle。每批20张且各模块/真值精确匹配。
- 复现脚本（固定seed 20261226）在 `sft_data/benchmark2000_selection_14200_2_20261226/scripts/`：stage0_casia…、source_providers…、stage2_select…、build_blacklist…、stage3_standardize…、stage4a_collect_history…、stage4b_isolation…、stage5a_manifests…、stage5b_workbench…、validate_workbench*.js；运行日志在 analysis/*.log；工作缓存 `work/` 不入 Git。
- 数据大小：正式images 2000=587.5MB、masks800=4.0MB；reserve images200=59.0MB、masks80=0.4MB；整个candidate目录约{ds_mb}MB（1.4GB级，含工作台assets/zip）。**当前 `/root/autodl-tmp` 可用 {free_gb}GB**（250GB盘，已用约188GB）。
- **七组评测容量结论**：此前按260图实测推算的2000图七组（A–G）+三专家缓存+工作台/分析：现实约 **31.7GB**、保守约 **50.0GB**（标准化输入约0.73GB已在候选images中；专家缓存+测量约17.6GB；七组现实12.4GB/保守30.4GB；审核分析1.7GB）。当前可用 **{free_gb}GB** 可覆盖现实与保守估计（保守余量约{round(free_gb-50.0,1)}GB），但低于此前建议的65GB安全余量；若同时保留其他大型缓存/结果，仍建议清理或扩容后再启动七组评测。本轮未运行任何模型/专家，未实际生成专家缓存或七组轨迹。

## 7. 停止点与待用户审核事项

1. 本轮完成 §14.200.2 数据准备并停止；**不冻结测试集、不启动鉴伪模型/专家推理、不根据检测结果筛选、不做SFT、不合并main**。
2. 请用户审核：① 是否接受 AutoSplice 整源排除及 FakeFlickr R20/T30 替补（或改为允许使用候选池剩余193/1 base）；② 是否接受 EditBench 60→56 与 FakeFlickr E+4、GenImage/OpenForensics 候补跨数据集替补；③ 工作台内需人工决策的正式532+候补57张（重点是内容低置信度、7张≥80%大区域掩码、3张AIForge疑似模板近重复）；④ 内容二级目标的偏差（人物/文档/人脸与活动/建筑等自动分类）；⑤ 年代偏差及是否调整配额/补获取；⑥ 审核完成并导出审核结果后，另立步骤冻结正式测试集与进入七组评测。
3. 所有标注（含自动内容分类、掩码精度、polygon/weak边界差异、历史未见类别、替补记录）已在每张样本的 `truth.json`、manifest、review_status.json 与工作台中可追溯。

"""
    (ROOT / "BENCHMARK2000_SELECTION_REPORT.md").write_text(rep, encoding="utf-8")

    # ---- append updates to INVENTORY / PLAN ----
    inv_update = f"""

## §14.200.2 更新（{NOW}）：CASIA 到位、库存更正与隔离新发现

- **CASIA v1.0 已上传并核验**：`dataset/CASIA/CASIAv1.zip` + `CASIA 1.0 groundtruth.zip` 完整：Au 800、Modified Tp 921、Original Tp 921（与 Modified 为同一批篡改内容的重复拷贝：888同basename字节一致+33改名/移动映射字节一致）、GT 920掩码（全解码/无空/尺寸全匹配）；1张缺掩码排除，1张非二元掩码(3个中间像素)按>127归一；实际可用 R800 / T920（CM459/Splicing461），不再列为缺失数据集；选样正式80（R30/T50）+候补8（R3/T5）。
- **WildRF 库存更正**：云端当前实际只有 `WildRF_test_only.zip`（2503张：1251R/1252G；facebook/reddit/twitter）。§14.200.1记录的full `WildRF.zip`（5613张）当前不在盘上（全worktree/autodl-pub搜索无）；test-only容量仍足够本轮所有WildRF配额（正式251+候补26）。
- **§14.200.1 隔离分析补充发现**：① Chameleon real 14864 中包含 GenImage Real 1000 的全部 UUID（精确同图，real∩GenImage Real=1000，fake=0）；② Columbia 历史开发目录 `columbia_uncompressed_20261201`(25) 与 `columbia_b7_20261202`(8/33 stems) 中25个stem未被原direct70覆盖；③ `editbench_verification_20261128` 对5个EditBench样本做过TruFor/agent核验（4个仍在剩余池）；④ FFHQ-FM GAN/Diffusion历史使用ID union=54（交叉变体历史底图复用）；⑤ OpenForensics Val存在15张与历史eval/pilot50近似重复（不同文件名）；⑥ FakeFlickr 2745 unique masks中52条候选掩码≥95%、CoCoGlide 512 masks中5条≥95%（全图/近满，非局部）。以上均已黑名单排除并重新选样；详见 `BENCHMARK2000_SELECTION_REPORT.md` 与 `selection_blacklist.json`。
- **AutoSplice 严格隔离**：按“所有已知SFT训练、验证、候选、教师轨迹及LoRA实验数据”口径，direct229+SFT候选池2173的并集覆盖2272/2273 base，仅剩1 base；正式整源排除并用FakeFlickr R20/T30替补（记录substitution）。
- **新产出**：`dataset/benchmark2000_v1_candidate/` 正式2000+候补200标准化数据、manifests、offline、静态审核工作台与ZIP（详见 SELECTION_REPORT、workbench_summary/validation）。未冻结。
"""
    invp = ROOT / "BENCHMARK2000_INVENTORY.md"
    if "## §14.200.2 更新" not in invp.read_text(encoding="utf-8"):
        with open(invp, "a", encoding="utf-8") as fh:
            fh.write(inv_update)
    plan_update = f"""

## §14.200.2 实际选样执行更新（{NOW}）

- **结果**：正式候选 2000 精确满足 400/600/1000 与 R800/G400/T650/E150；候补200满足 40/60/100 与 R80/G40/T65/E15；全部标准化与质量核验0失败；未冻结。
- **实际来源调整**（均已记录 substitution）：① AutoSplice 严格候选池排除后仅剩1 base → 整源0，M3同模块替补 FakeFlickr R20/T30=50；② EditBench verification-5 排除4个剩余样本 → EditBench E 60→56，FakeFlickr E专项40→44（E总150不变，FakeFlickr正式合计244）；③ GenImage 严格47不变（19R+28G全用；audit no_known_use=true/old_split=test）；候补无法取GenImage → WildRF R3+G2替补5；④ OpenForensics仅9张Real-only全部正式R9，候补R1→IMD R1；⑤ 其他原配额保持。实际正式使用18个数据集组（Synthbuster/RAISE-1k合并计1组；拆分则19个底层来源）；AutoSplice=0；CORD/MNW不用于正式计分。
- **跨域历史未见来源**：M3中来自历史未使用数据集共400（Chameleon/WildRF/Synthbuster·RAISE/AIGI/CoCoGlide/Korus/IMD2020）；另600为已见数据集的新样本，分开记录；全正式集历史未见数据集源1153。
- **内容/年代二级目标**：内容实际总分布 人物580/400、文档370/350、自然436/350、建筑223/300、商品368/300、活动23/300；仅686/2000来自可靠元数据，其余自动预分类且多数待人工；不得为凑配额错误归类。年代 140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127），为固定配额结构性偏差；调整需用户决定。T人物超目标部分源于精确人脸源强制配额（OpenForensics91+FFHQ70=161>130）；G文档/活动、E建筑/活动为已知缺口。
- **隔离/质量**：黑名单排除348候选；选后2200 raw/std重复0、像素一致性0失败、掩码文件0失败、formal-reserve近重复0；历史18405参考精确意外0；同源47条为GenImage严格隔离test参考；疑似近重复3张AIForge模板文档待人工（pHash14历史1张/pHash2内部对），未自动判重；7张≥80%大掩码待人工；全图/近满掩码已全库扫描排除（FakeFlickr52+CoCo5）。
- **工作台**：`dataset/benchmark2000_v1_candidate/review/workbench/index.html` + ZIP（385,904,007 B，SHA-256 `{wbs['zip_sha256']}`），7590 assets/logic/DOM验证通过；自动待人工正式532+候补57（主要content低置信度520/57 + mask大区域7 + near_dup3 + dark2 + bright1）。
- **磁盘**：当前可用 {free_gb}GB；候选目录约{ds_mb}MB；七组评测现实31.7GB/保守50GB，当前空间可覆盖但保守余量约13GB，建议保持≥65GB后启动。
- **停止点**：§14.200.2 准备完成，等待用户审核；不冻结、不运行模型/专家/SFT、不合并main。
"""
    planp = ROOT / "BENCHMARK2000_PLAN.md"
    if "## §14.200.2 实际选样执行更新" not in planp.read_text(encoding="utf-8"):
        with open(planp, "a", encoding="utf-8") as fh:
            fh.write(plan_update)

    # ---- plan.md append ----
    plan_section = f"""

### §14.200.2 2000图正式评测集分层选样、候补准备与审核工作台（{NOW}，基于 `codex/benchmark2000-inventory`，Base 运行时 `ff2f5370` 未改）

- **范围/边界**：仅数据准备；保留正式 Base/鉴伪管线/提示词/专家/指标不变；未冻结测试集、未运行任何鉴伪模型/专家推理、未开展SFT、未合并main。正式候选2000+候补200全部完成，等待用户审核。
- **Stage0 CASIA/环境**：`dataset/CASIA/CASIAv1.zip`（Au800/Modified Tp921/Original Tp921）+ `CASIA 1.0 groundtruth.zip`；外/内ZIP CRC无坏成员、全图/全掩码解码0错误；Original Tp与Modified Tp同一批内容（888同basename字节一致+33文件名修正映射字节一致，不重复计）；GT 920掩码（1张缺掩码篡改图排除，1张3个中间像素掩码按>127归一），可用R800/T920（CM459/Splicing461）；对Au base差异富集验证空间对齐（min1.381/median300.749）；选样按base/donor双唯一隔离（正式R30/T50 CM25/Sp25；候补R3/T5 CM3/Sp2）。WildRF云上实际仅test_only 2503（更正§14.200.1 full5613）；磁盘当前可用{free_gb}GB。
- **选样结果**：正式 400（R200/G200）+600（R250/T350）+1000（R350/G200/T300/E150）=2000（R800/G400/T650/E150）；候补40/60/100=R80/G40/T65/E15。实际18个数据集组（Synthbuster/RAISE-1k合并计；拆Sync/RAISE为19底层来源）：GenImage47、Synthbuster/RAISE-1k120、CASIA80、COVERAGE60、FFHQ-FM-Diffusion20、FFHQ-FM-GAN110、AIForge-Doc-v2 120、DocTamper30、OpenForensics100、EditBench56、FakeFlickr244、Korus140、IMD2020 130、CoCoGlide170、WildRF251、AIGI-Bench90、Chameleon172、Columbia60。候补16源：WildRF26/Chameleon19/FakeFlickr30/CoCo17/IMD14/Korus14/SynthRAISE13/AIForge12/FFHQ-GAN11/OpenForensics9/AIGI9/CASIA8/COVERAGE6/Columbia6/DocTamper4/FFHQ-Diff2。
- **替补/调整**：AutoSplice按“所有已知SFT训练/验证/候选/教师/LoRA”严格口径direct229∪候选池2173覆盖2272/2273 base仅剩1，整源排除，50配额由FakeFlickr R20/T30替补；EditBench verification-5排除4剩余样本（EditBench60→56，FakeFlickr E专项40→44，E总150不变）；GenImage严格47全用（old_split=test,no_known_use=true,usage_flags=[]），GenImage候补R3G2由WildRF替补；OpenForensics仅9 Real-only全正式，候补R1由IMD替补；其余用户配额保持。M3历史未见数据集来源精确400（另600为已见数据集新样本，分开记录）。
- **黑名单/隔离**：排除348候选：Chameleon real含GenImage Real全部1000 UUID（样本池95）、FakeFlickr52全图/近满mask、CoCoGlide5全图mask、IMD重复original文件夹50+原始图簇1、WildRF raw重复簇75、Synth RAISE3、Columbia历史dev新增25+正式近源对1、FFHQ跨变体历史union22、OpenForensics历史近重复15、EditBench verification4。选后2200：一致性0失败（MAE mean0.3272/max3.9147）、掩码文件0失败、raw/std重复组0、formal-reserve近重复0、历史18405参考精确意外0、同源47条为GenImage严格隔离test参考；疑似近重复3张AIForge XFUND模板文档待人工（历史pHash14/内部pHash2，MAE7.23），未自动判重。
- **内容/年代/分布**：内容实际对目标：人物580/400、文档370/350、自然436/350、建筑223/300、商品368/300、活动23/300；仅686/2000元数据确认，1314自动预分类（ExtraTrees OOF66.74%，活动召回0），多数低置信度待人工，不强行凑配额。年代140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127）为固定配额结构性偏差。掩码正式800：exact binary380、3level90、request-region210、polygon rasterized91、weak boundary29（Columbia弱边界，非精确）；bbox/mask IoU适用771；面积小142/中395/大234/weak29，多区域203/单597；无≥95%掩码，≥80%的7张待人工。候补80掩码：binary40/3level8/request20/polygon9/weak3；适用77。
- **自动化待人工**：正式532（内容低置信520、≥80%大掩码7、疑似近重复3、very_dark2、非文档very_bright1）；候补57（内容低置信57）；自动pass/notes/needs_human=正式746/722/532、候补68/75/57。人工审核初始0，由工作台localStorage保存；自动与人工分别记录。
- **产物**：`dataset/benchmark2000_v1_candidate/` 含 README、inputs.json(仅sample_id/image/batch/order，100批×20平衡4M1+6M2+10M3且R8/G4+T/E 50批T7E1+50批T6E2)、truth.json、images2000、masks800、reserve(200/80+inputs/truth)、manifests(candidate/reserve manifest.csv/json、preprocessing_manifest.csv、isolation_report.json、distribution_summary.csv/json、mask_validation_report.json、review_status.json、batches.json、workbench_summary.json)、offline/source_provenance.json、analysis、review；静态离线工作台 `review/workbench/index.html`（7590 assets，2200卡，筛选/搜索/大图/mask/overlay/crop/参考并排；localStorage+JSON/CSV导入导出；同类候补建议替换）与ZIP `review/benchmark2000_review_workbench_20261226.zip`（385,904,007 B，SHA-256 `{wbs['zip_sha256']}`），Node逻辑+DOM stub验证PASS。轻量脚本/统计在 `sft_data/benchmark2000_selection_14200_2_20261226/`（原始图片/掩码/工作台assets/ZIP不入Git）；根报告 `BENCHMARK2000_SELECTION_REPORT.md`；更新 INVENTORY/PLAN/KNOWN_ISSUES/operation_log。
- **磁盘**：当前可用{free_gb}GB；候选目录约{ds_mb}MB；七组评测现实31.7GB/保守50GB，可覆盖但保守余量约{round(free_gb-50.0,1)}GB，建议保持≥65GB。
- **停止点**：§14.200.2 数据准备完成，等待用户审核；不冻结测试集、不运行模型/专家/SFT、不合并main。
"""
    pl = ROOT / "plan.md"
    if "### §14.200.2 2000图正式评测集分层选样" not in pl.read_text(encoding="utf-8"):
        with open(pl, "a", encoding="utf-8") as fh:
            fh.write(plan_section)

    ki = f"""

## §14.200.2 数据准备新发现问题与处理（{NOW}，保留全部历史编号；不修改 Base）

1. **KI-14200.2-01 Chameleon 与 GenImage Real 精确重叠（跨数据集底图复用）**：Chameleon real 14864 个文件包含 GenImage `dataset/Real` 全部1000个 UUID（精确同图；fake无重叠）。处理：Chameleon 样本池95个重叠候选全部黑名单；正式Chameleon R70/候补R8均改用非重叠源；报告与选样manifest记录。风险：未在全部 Chameleon 26133 中扫描除 UUID 外的感知近似；已由选后与历史近重复筛查覆盖。
2. **KI-14200.2-02 §14.200.1 历史隔离遗漏（已补隔离并替换）**：Columbia `columbia_uncompressed_20261201`+`columbia_b7_20261202` 开发集33 stems中25个不在原direct70（影响选样11张）；EditBench verification-5（`eb_gen_015_sawfish,025_dog,029_pig,064_triangle,114_three`）有4张在剩余池被选中（EditBench 60→56，FakeFlickr E +4替补）；FFHQ-FM GAN/Diffusion历史使用ID union=54（跨变体底图1张被选中，22 pool候选黑名单）；OpenForensics Val 15张与历史eval/pilot50视觉重复（2张被选中，全部15黑名单）；AutoSplice按“所有已知SFT训练/验证/候选/教师/LoRA”口径 direct229∪候选池2173覆盖2272/2273 base仅剩1→整源排除并FakeFlickr R20/T30替补。选后精确意外重叠0、formal-reserve近重复0。
3. **KI-14200.2-03 全图/近满掩码标注异常（已全库扫描排除）**：FakeFlickr 2745 unique masks中52条候选掩码≥95%（含多条1.0全白），CoCoGlide 512 masks中5条≥95%（含0.9977）→全部黑名单排除；选后无≥95%掩码；仍需人工复核≥80%的7张（EditBench1/FakeFlickr2/IMD1/CoCo3）。Columbia edgemask为弱边界RGB非精确掩码；OpenForensics polygon栅格化face-region非精确编辑掩码；Korus保留0/128/255三级GT；AIForge/DocTamper小目标mask normal。
4. **KI-14200.2-04 WildRF 归档实际状态与§14.200.1不一致**：云端当前只有 `WildRF_test_only.zip`（2503图），§14.200.1记录的full 5613不存在；本轮全部WildRF配额（正式251+候补26）由test-only满足；WildRF raw重复75对（reddit/twitter相邻文件）已去重。
5. **KI-14200.2-05 自动内容预分类能力有限（非鉴伪模型；待人工）**：离线 ExtraTrees OOF 66.74%，活动召回0、建筑0.2；正式仅686/2000来自可靠元数据，1314为自动预分类（大量低置信度）。因此正式532张/候补57张自动列入待人工（内容低置信度520/57为主）；内容目标偏差（人物580/400、活动23/300等）不强行改标签凑配额。后续必须人工审核确认内容类别，不得将自动分类当精确真值。
6. **KI-14200.2-06 疑似近重复模板文档未自动判重**：AIForge xfund `000003975:T` vs `000003968:T`（pHash2/dHash2/aHash0，MAE7.23，不同XFUND form）与 `000004039:T` vs 历史 `xfund_00662`（pHash14/dHash4/aHash3）为模板相似；按要求单独标记待人工，不自动删除/替换；workbench near_duplicate_suspected=3 formal。
7. **KI-14200.2-07 年代/内容二级目标结构性偏差**：固定数据集配额下年代140/200/230/553/877 vs 100/300/350/500/750（+40/-100/-120/+53/+127）；内容/年代为二级目标，主配额/RGTE/隔离优先；若需严格分布需调整数据集配额或获取CASIA v1/DSO/NIST等（本轮未下载、不擅改）。
8. **KI-14200.2-08 工作台/自动化边界**：自动检查（pass/notes/needs_human）与人工审核分开存储；localStorage为浏览器本地存储（file://下 Chrome/Edge 通常可用，失败代码回退内存并可用JSON/CSV导出）；审核工作台assets为压缩/中等分辨率展示资源，正式评测必须使用 candidate/images 与 inputs.json；参考图不得进入模型输入。工作台与ZIP未入Git；未冻结，等待用户审核后另立冻结步骤。
"""
    kp = ROOT / "KNOWN_ISSUES.md"
    if "## §14.200.2 数据准备新发现问题与处理" not in kp.read_text(encoding="utf-8"):
        with open(kp, "a", encoding="utf-8") as fh:
            fh.write(ki)
    print("docs written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
