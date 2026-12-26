#!/usr/bin/env python3
"""Generate BENCHMARK2000_INVENTORY.md and BENCHMARK2000_PLAN.md from artifacts."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/benchmark2000_inventory_14200_1_20261226"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")


def J(name):
    return json.loads((EXP / name).read_text(encoding="utf-8"))


def short(s, n=120):
    s = str(s or "").replace("|", "/").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def build_inventory_doc():
    inv = J("inventory.json")
    iso = J("isolation_summary.json")
    store = J("storage_estimate.json")
    content = J("content_era_summary.json")
    rows = inv["rows"]
    present = [r for r in rows if r["status"] != "missing"]
    missing = [r for r in rows if r["status"] == "missing"]
    raw_total = sum(r["image_files"] for r in present)
    disk_total = sum(r["disk_size_mb"] for r in present)
    lines = [
        "# BENCHMARK2000_INVENTORY — §14.200.1 云端数据全面盘点与2000图可行性库存报告",
        "",
        f"- 生成时间：{NOW}；分支 `codex/benchmark2000-inventory`（基于最新 origin/main `a6138164`）；正式 Base/运行时未改（`ff2f5370`）。",
        "- 范围：只做磁盘/归档/LMDB/Parquet/元数据离线盘点与隔离分析；**未下载新数据、未解压转码、未正式选样、未运行任何模型/专家/SFT、未合并 main**。",
        "- 数据根：`/root/autodl-tmp/innovation_project/dataset/`（含 `sft_data/editbench_generated_20261130` 的 EditBench 生成子集）；另检查 `/root/autodl-tmp` 各 worktree、`/root/autodl-pub`、`/root/.cache`、镜像/history 等位置；未发现其他隐藏的 CASIA/DSO-1/NIST16/TGIF/TGIF2/SynthWildX 实体。",
        f"- 盘点结果：**20 个可读取的独立数据集/资产**（含 CORD 观察集、EditBench 生成子集，FFHQ-FM GAN/Diffusion 分开计）；**6 个目标数据集缺失**（CASIA v1+、DSO-1、NIST16、TGIF、TGIF2、SynthWildX）。原始图像/图像资产文件合计 **{raw_total:,}**（含配对编辑/参考图/变体；不含掩码文件）；原始+派生数据盘占用约 **{disk_total/1024:.1f} GB**（du口径含部分派生 q95/重复归档；不重复计工作树副本）。",
        f"- 当前磁盘：`/root/autodl-tmp` 总 {store['current_disk']['total_gb']}GB，已用 {store['current_disk']['used_gb']}GB，**可用仅 {store['current_disk']['free_gb']}GB**；`dataset/` 约 {store['current_disk']['dataset_dir_mb']/1024:.1f}GB。2000图七组评测+缓存现实估计约 {store['projection_2000']['total_realistic_gb']}GB（保守 {store['projection_2000']['total_conservative_gb']}GB），**当前空间明显不足**（详见 §5）。",
        "- 产物：`inventory.csv/json`、`quota_feasibility.csv/json`、`quota_summary.csv`、`missing_datasets.csv/json`、`isolation_summary.json`、`storage_estimate.json`、`content_era_summary.json`、`doctamper_mask_scan.json`、`preview/index.html`、`preview/manifest.json`、`scripts/`、`inventory_run.log`。预览ZIP本地 `BENCHMARK2000_INVENTORY_PREVIEW_14200_1.zip`（sha256 `541f132b…2a9b1`，约0.96MB，未提交Git）；抽样非正式选样。",
        "",
        "## 1. 核心表1：云端数据集完整库存表",
        "",
        "> 口径：raw R/G/T/E 为原始目录/元数据可数类别（如FFHQ-Diffusion含200 pristine+200 edited；OpenForensics 9 real-only/7299 fake-face；EditBench 240=120 reference+120 edited）。`历史直接重叠` = 历史评测/开发/manifest与GenImage官方audit实际known_use并集；`SFT训练划分` = GenImage split_v2 train + AutoSplice sft_candidates train（独立列）。`初步隔离可用`为库存源组减直接重叠减SFT训练划分；缺失/共享底图见隔离说明与 `isolation_summary.json`。",
        "",
        "| 数据集 | 状态/存储 | 版本/子集 | 磁盘MB | 图像/资产 | 独立源组 | 原始R/G/T/E | 有效配对 | 掩码数/类型 | 历史直接重叠 | SFT训练划分 | 初步隔离可用 | 隔离/来源风险 | 建议用途 |",
        "|---|---|---|---:|---:|---:|---|---:|---|---:|---:|---:|---|---|",
    ]
    for r in rows:
        mt = short(r["mask_type"], 55)
        lines.append(
            f"| {r['dataset_id']} | {short(r['status'],32)} | {short(r['version_subset'],54)} | {r['disk_size_mb']:.0f} | "
            f"{r['image_files']} | {r['unique_source_groups']} | {r['real_R']}/{r['fake_G']}/{r['tamper_T']}/{r['edit_E']} | "
            f"{r['paired_cases']} | {r['mask_count']}; {mt} | {r['history_direct_overlap']} | {r['sft_train_partition']} | "
            f"{r['isolated_remaining']} | {short(r['isolation_note'],130)} | {short(r['recommended_use'],95)} |")
    lines += [
        "",
        "### 1.1 盘点细节与质量说明",
        "- **GenImage/Real**：GenImage_Test 8生成器×1000=8000 PNG + Real 1000 JPG（供8组共享；ImageNet类来源）；q95 9000张为同源派生副本，另有 Real_q95 重复；1个SD15重复源在split manifest中排除。split_v2旧划分8902+98 calibration holdout=9000；历史直接使用1198（audit known_use 976 + eval/manifest并集），SFT train划分8529，严格剩余47（28fake+19real）。若仅排除实际已知使用，no_known_use仍有8024（7399fake+625real，多位于旧split train），需用户确认是否接受该隔离口径。",
        "- **Synthbuster/RAISE-1k**：本地 `synthbuster_candidates.zip` 仅63 fake（9生成器×7）不是完整Synthbuster全量；`real_RAISE_1k.zip` 1000真实PNG SHA256匹配；63 fake stem全部在RAISE真实集中；与Korus pristine共享12个RAISE stem；63 fake与Korus无重叠。目标40G+40R可满足（避开12共享底图）。",
        "- **Chameleon**：本地 `Chameleon.zip` 26,033 JPG = 14,863 real +11,170 fake（test-only；归档内部日期2024-12-24）；zip中央目录可读、未解压；无内容标签/源ID/SHA清单；无mask；历史未使用。",
        "- **WildRF/SynthWildX**：`WildRF.zip` 5,613图（R2806/G2807；train2712/val398/test2503；test含facebook/reddit/twitter）；`WildRF_test_only.zip` 2,503图经核验是full test精确子集副本（不重复计数）；原生社交压缩/格式混合；无mask；历史未使用。SynthWildX本地缺失（URL CSV分发，可选替补，WildRF已够配额）。",
        "- **AIGI-Bench**：本地仅4个zip共112图（GLIDE/FLUX1-dev/DALLE-3/Midjourney各14 real+14 fake；SOURCE.json含逐文件哈希）；为官方大数据集的本地子集，40R+40G可满足但G余量仅16；未解压。",
        "- **AutoSplice**：raw 2,273 authentic +3,621 forged variants（1,710 base，1–3 variants/base）+1,710 masks +1,710 captions；Forged_JPEG75/90/100为同3,621图的三种压缩副本，不重复计数；q95仅标准派生；mask为每base共享、请求区域二值pixel mask；split dev1591/val340/test342 base。历史直接229、SFT candidate train1956、val217；减direct+train剩193 bases（146 forged）；若连candidate val也算保留，仅剩1 base；所有2,273 base均出现在历史SFT候选/开发/评测记录中（非未见数据集）。",
        "- **COVERAGE**：200 TIF=100 original+100 tampered；300 masks（每pair copy/paste/forged 3个二值pixel mask）；4 MAT标签（旋转/缩放/平移/光照/free-form/组合）；100 pairs，历史用30，剩70。",
        "- **Columbia**：4cam_auth 183 TIF + 4cam_splc 180 TIF；edgemask JPG 366 auth+362 splc（每图2个变体；4色边界/区区域，非精确二值mask）；历史用70（auth35/splc35），剩auth148/splc145；spliced与auth可能共享原图组件但无mapping；tar.bz2为重复归档。",
        "- **Korus**：`Korus.zip` SHA256与`SHA256SUMS.txt` **匹配（c86e6640…）**；历史resume.log显示先前中断、resume_v2.log最终VERIFIED；220 pairs（4相机×55：Nikon_D90/Nikon_D7000/Canon_60D/Sony_A57）pristine/tampered-realistic TIF 1920×1080 +220 ground-truth PNG（3级0/128/255）；另有4 MAT PRNU+readme。历史未使用，剩220；12个RAISE stem与Synthbuster真实集重叠（均非Synthbuster 63 fake stem）。",
        "- **IMD2020**：`IMD2020.zip`（565MB）414 `_orig.jpg` +2,010 edits（1,972 `*_0.*` +38 `*_fake.jpg`）+2,010 masks；1972+38 edit与2010 masks一一配对（0缺失）；414原始folder；mask为RGBA PNG 0/255。历史未使用；未解压。未见额外的“训练用途缩放版本”独立目录，本地zip为414 originals/2010 masks真实网络篡改结构；如后需区分缩放训练版，需另核来源。",
        "- **CoCoGlide**：提取512 real PNG +512 fake PNG +512 mask PNG +pairs.csv（512行完整）+SOURCE.txt；`CocoGlide.zip`为重复归档；mask为L二值pixel/请求区域；真实底图为COCO val2017，fake为GLIDE inpaint → **T类**（不是E）；73个COCO类别可从文件名精确解析（动物/食物/车辆/室内物品等）。",
        "- **TGIF/TGIF2**：本地缺失。TGIF(2024)/TGIF2(2026)官方 `github.com/IDLabMedia/tgif-dataset`，以MS-COCO val2017真实图为底图，text-guided inpainting；TGIF2 ~271k fake，含SD2/SDXL/Firefly/FLUX1及SP/FR变体+mask；CoCoGlide是COCO val2017+GLIDE inpaint的已存在T类本地替代。",
        "- **OpenForensics**：仅Val.zip 7,308 JPG + Val_poly.json；位图全在zip，poly文件7,308文件名与zip完全匹配；15,345 annotations（category1 Fake10,563面，category0 Real4,782面）；7,299张含至少一fake脸，仅**9张Real-only**；需从polygons栅格化生成face-region mask（非精确edit mask），bbox也提供；Val only，无train/test本地。",
        "- **FFHQ-FM-GAN**：`test_jpg.zip` 1,402 JPG=652 GAN manipulated（有652 PNG RGB binary masks，编辑属性female/male/smile/not_smile/surprised/not_surprised/young/old等）+750 pristine（无mask文件）；CSV 1,402行；无train。历史用30（T15/R15），剩T637/R735。",
        "- **FFHQ-FM-Diffusion**：`test_jpg_dm.zip` 400 JPG=200 Diffusion manipulated（非空mask）+200 pristine（mask文件全0）共400 masks；CSV 400行；REF_FILENAME为FFHQ源id（需去前导0）；历史用24（T12/R12），剩T188/R188；与GAN共享354个FFHQ源id（跨variant需去重）。Diffusion pristine掩码全零已验证。",
        "- **CORD**：`CORD/test-...parquet` 100行，每行含PNG bytes+OCR ground_truth；无tamper标签/无mask；仅观察候选，**不进入正式真假计分**；历史observation用14，剩86。",
        "- **DocTamper**：FCD 2,000 + SCD 18,000 + Testing 30,000 = **50,000 image-mask pairs**（LMDB `num-samples`一致）；全量扫描50,000/50,000 masks为512×512 uint8 0/255且全部非零（error=0）；**没有authentic类/无真实底图存储**，全部归T；无文字编辑工具元数据；历史用18，剩49,982。",
        "- **AIForge-Doc-v2**：`AIForge-Doc-v2.0.2.zip` 9,208 files，metadata.jsonl 3,066行：3,066 forged PNG +3,066 authentic PNG +3,066 mask PNG；TrainingSet2,453 / TestingSet613；源头 CORD983/WildReceipt1336/SROIE329/xfund418；doc_type receipt2648/form418；语言en1665/id983等；6个test页标记duplicate_of_training_page；page_group3035；mask二值PNG；历史用18页，剩3,048页（R/T配对可用不同页）。",
        "- **FakeFlickr**：本地23个TAR分片，13,000 members：real1000 JPG、real_rescaled1000 PNG（T底图）、flux_1_dev1000 WebP +sd_3_5_large1000 WebP（G2000）、flux_fill_real_rescaled1000+sdxl_inpaint_real_rescaled1000（T2000）、flux_fill/sdxl_inpaint × flux_1_dev/sd_3_5_large =4000 E；masks 3,000 PNG（real_rescaled/flux_1_dev/sd_3_5_large各1000；同一base的2个editor共享同一mask）；6000 CSV行全部引用存在（0 missing）。1,000 source groups；历史用85组，剩915组（可提供 E 3660 variants 或每模块选不同组）；E多样性：2生成底图×2inpaint编辑器；G为完整生成底图；**E类重要来源**。",
        "- **EditBench生成子集**：`sft_data/editbench_generated_20261130`（不在dataset/）：120对 reference_generated PNG + im_generated_mask-rich_1 PNG + mask PNG；dev20+holdout100；object_type common40/uncommon40/writing40；scene real29/indoor30/outdoor30/painting31；40个letter_style；历史用60 source ids（orig/hist/eval260），剩60对。reference_generated可作G但同source不能兼作E；仅本地生成子集，非官方全部EditBench自然/COCO子集；raw PNG在git外保留。",
        "- **MNW**：1,100图=1,000 fake（Firefly_v4/Seedream_v4/Imagen4/Midjourney_v7各250）+100 DIV2K_valid_HR real；100张q95 inputs为派生副本；无mask；无官方配对真值（composite benchmark）；历史用155（real45），剩945（real55/fake890）；真实底图DIV2K共享/公共库重叠。",
        "- **工作树重复/派生资产**：多个worktree含 AutoSplice_q95/GenImage_q95/mnw_div2k 重复目录或指向canonical的symlink；`pilot50`(50)、`eval30`/`eval30_standardized`(30)、`eval80_standardized`(80)、`eval260`/`eval260_standardized`(260)、`benchmark200_v2_preview.zip`(200，eval260子集)为历史派生评估资产，不计为新的独立原始数据集；`eval30_standardized` 等与历史清单重复，仅用于隔离。",
        "",
        "## 2. 核心表3：缺失数据获取与替补建议（A–E）",
        "",
        "| 类 | 数据集/包 | 状态 | 官方/参考地址 | 预计容量 | 缺口/用途 | 替补 | 替补影响 | 建议 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    miss = J("missing_datasets.json")["rows"]
    for r in miss:
        lines.append(
            f"| {r['class']} | {short(r['dataset_or_package'],55)} | {short(r['current_status'],35)} | {short(r['official_or_reference_url'],110)} | "
            f"{short(r['estimated_size'],75)} | {short(r['needed_gap_or_use'],80)} | {short(r['existing_substitute'],90)} | "
            f"{short(r['substitute_impact'],110)} | {short(r['recommended_action'],110)} |")
    lines += [
        "",
        "- **A（直接可用，7项）**：AutoSplice、COVERAGE、Columbia、CoCoGlide、GenImage+Real、MNW、EditBench-generated；进入§14.200.2前只需按隔离表排除历史源/去重，无需下载解压。",
        "- **B（已存在需解压/流式/转码，13项）**：AIForge-Doc-v2、Chameleon、WildRF、AIGI-Bench、Korus、IMD2020、Synthbuster、OpenForensics、FFHQ-FM-GAN、FFHQ-FM-Diffusion、DocTamper、CORD（观察）、FakeFlickr（TAR流式）；均为本地内容，未发现损坏/截断。",
        "- **C（云端公开可下载，2项，非必需）**：TGIF（约75k fake，COCO inpaint）、TGIF2（约271k fake，COCO inpaint，SP/FR）；repo `https://github.com/IDLabMedia/tgif-dataset`（TGIF2 arXiv 2603.28613）。完整包巨大，当前5.8GB磁盘无法整包解压；推荐先用本地替补，若需增强text-guided inpainting再流式下子集。",
        "- **D（需手动下载/授权/申请或URL抓取，4项）**：CASIA v1+（官方站下线，需镜像+第三方mask；缺80）、DSO-1（无独立官网，需HiFi-IFDL/GitHub聚合包；缺60）、NIST16/NC2016（`mfc.nist.gov`注册/license；缺40）、SynthWildX（GRIP GitHub URL CSV，链接/许可需人工；非必需）。",
        "- **E（不建议等待下载时的本地替补包，4项）**：CASIA+DSO+NIST以IMD/CoCo/Korus补180；TGIF/TGIF2以本地未见G/T+CoCoGlide/FakeFlickr替补；GenImage严格隔离33缺口以WildRF+Chameleon替补；可选把跨域未见400升至500（替换FakeFlickr非E R/G/T100，E90保留）。",
        "",
        "## 3. 重点数据集核实结论（对应任务三 1–8）",
        "1. **Synthbuster 与 RAISE-1k**：本地63 fake全部有对应RAISE真实stem（63/63），real_RAISE_1k 1,000张SHA256与SHA256SUMS匹配；与Korus pristine共享12个RAISE stem（0个与Synthbuster fake重叠）；完整Synthbuster远大于本地63候选，但40R+40G目标可由当前63 fake/1000 real满足（避开12共享base），剩余23 fake不能支持更大Synthbuster配额。",
        "2. **Chameleon、WildRF、IMD2020**：三套近期上传/申请数据集均在云端有实际zip和可读中央目录；Chameleon 26,033 JPG（test only；2024归档），WildRF full 5,613（test2503+train/val；test_only 2,503为副本），IMD2020.zip 414 originals+2,010 edits+2,010 masks（真实网络篡改结构）；三者都未解压，但压缩包结构完整、无缺件迹象；均无本地官方SHA（Chameleon/WildRF/IMD），建议§14.200.2前抽样CRC/解压校验。未发现额外缩放训练版IMD副本。",
        "3. **CASIA**：本地不存在任何v1/v2或索引文件；v1(2009, 800/921)与v2(2013, 7491/5123)需区分，官方站不可用且原版常无0-1掩码，需社区mask（namtpham/casia1groundtruth、casia2groundtruth或SunnyHaze corrected）；归D类，建议不把“只有索引文件”当完整数据；目标80可由本地替补或用户获取后替换。",
        "4. **Korus**：历史后台下载中断日志存在（resume.log），但最终resume_v2.log显示VERIFIED，当前`Korus.zip` SHA256与`SHA256SUMS.txt`完全匹配；220 pristine/tampered/GT三件套完整（4cam×55），mask 3-level PNG 1920×1080，含4 MAT PRNU；下载完成、无损坏。",
        "5. **CoCoGlide、TGIF、TGIF2**：CoCoGlide 512 real/fake/mask完整，real为COCO val2017照片、fake为GLIDE生成式局部inpainting，mask为pixel request mask → **T类**，不是E；TGIF/TGIF2本地缺失（C类公开repo），真实底图同为COCO val2017，TGIF2有SD2/SDXL/Firefly/FLUX1的SP/FR变体+mask；两者不下载时可用CoCoGlide/FakeFlickr/未见来源替补。",
        "6. **FakeFlickr、EditBench E150可行性**：FakeFlickr有1,000 source groups，每源最多4个E变体（flux_1_dev/sd_3_5_large × flux_fill/sdxl_inpaint），3,000 masks，6000 CSV引用全有效；915 groups未被历史使用→E容量充足且多编辑器/底图来源；EditBench生成子集120对，历史用60 source IDs，剩60对（参考图G与编辑E共享source，只能二选一）。E150可行方案=EditBench60 E + FakeFlickr90 E（其中40计入E专项、50计入其他跨域类别），来源跨2个数据集/5类base-editor组合；**E内容（人脸30/文档10）无元数据保证**，需预览/人工确认。",
        "7. **文档与人脸**：文档exact库存=AIForge 3,066 pairs + DocTamper 50,000 T masks + CORD100观察（CORD不进计分）；AIForge为真实文档+Gpt-Image-2局部编辑+二值mask，DocTamper全T无R，CORD无tamper truth；编辑/真实性配对充足但纯AI G文档来源不足（EditBench writing仅40对总体且部分历史用）；人脸exact=OpenForensics Val 7,299T+9R（polygon需栅格化）+FFHQ-FM GAN652T/750R+Diffusion200T/200R；隔离后R932/T8106，R/T充足，G80纯AI人脸与E30人脸无标签保证；文档与人脸内容风险需§14.200.2预览复核。来源不明样本（无source_id/无SHA）已标注：Chameleon/WildRF全量、FakeFlickr source_id shared、AIGI local subset、IMD/Columbia无原图公开映射。",
        "8. **网络传播与困难真实对照**：WildRF test为原生facebook/reddit/twitter图像（R1251/G1252；含原生压缩/分辨率混合；未做人为派生）；FakeFlickr real原图来自Flickr原始JPG，real_rescaled为既有缩放版本（非本轮新派生）；AutoSplice JPEG75/90/100为数据集既有压缩副本同源，不能当独立样本；低照度/水印/反光/截图/模糊等困难属性无统一标签，只能从WildRF/FakeFlickr/Korus/IMD/Chameleon等池中在§14.200.2用预览/人工审核筛选，当前不能精确保证“困难真实100”全部达标（池规模足够但属性未标注）。本轮未派生新图片。",
        "",
        "## 4. 隔离与来源关系（详见 isolation_summary.json）",
        f"- 扫描历史清单文件 {iso['manifest_files_scanned']} 个（orig60/history200/pilot50/eval30/eval260 + sft_data manifest/truth/samples/inputs/plan + MNW eval_plan + GenImage官方g8 audit）；历史直接重叠源组："
        + "、".join(f"{k} {v}" for k, v in sorted(iso["direct_overlap_sources"].items())) + "。",
        "- GenImage特别说明：官方audit known_use=976，no_known_use=8024；旧SFT split_v2 train8332/val284/test286/holdout98；加上sft_candidates train后排除并集8529 + 直接使用1198后的严格剩余=47（28fake+19real）；若把全部旧partition视为保留只剩0；若仅排除实际已知使用（audit+eval/manifest）则有8024 no_known_use可用但属于旧SFT训练/测试划分，需用户确认。",
        "- AutoSplice特别说明：直接历史/开发/评测使用229 bases；sft_candidates train1956 + val217；直接+train后剩193 bases（146 forged）；若连candidate val也视为保留则只剩1；全部2,273 base都在历史SFT候选/dev/eval记录内，**不属于完全未见来源**。",
        "- 跨数据集共享底图：Synthbuster×Korus RAISE 12 stems；FFHQ-FM GAN×Diffusion共享354 FFHQ IDs；FakeFlickr 1000 groups共享R/G/T/E变体；GenImage共享1000 Real池（8 generators复用）；AIForge 3,066 pairs共享page_group（3,035 groups，6 test重复training页）；CoCoGlide对应COCO val2017 512个ID（与autodl-pub COCO2017同源）；MNW Real=DIV2K_valid_HR 100张（与autodl-pub DIV2K同源）；Korus pristine/tampered/GT同stem 220；AutoSplice 1–3 variants共享1 mask；EditBench reference_generated与edited共享source；worktree副本重复AutoSplice_q95/GenImage_q95/mnw_div2k（只计一次）。",
        "- 近重复/来源风险：Chameleon/WildRF无source/hash索引，跨库网页/社交近重复未重算pHASH；AIGI本地112张真实/生成配对关系未明；Columbia spliced/auth组件映射未知；IMD 2010 edits共享414原folder；FakeFlickr同source跨模块禁止复用；FFHQ 354共享需去重；本轮未对数十万图重算感知哈希（按任务边界）。",
        "",
        "## 5. 内容与年代覆盖摘要（详见 content_era_summary.json 与 preview/）",
        "- **精确元数据池**：人脸隔离后 exact R≈932/T≈8106（FFHQ-FM GAN/Diffusion+OpenForensics）；文档 exact R≈3048+T≈53030（AIForge+DocTamper；CORD86观察）；CoCoGlide 512对应73 COCO类别（动物 elephant17/zebra12/giraffe15/…、食物 broccoli15/pizza12/donut12、车辆/街道 fire hydrant14/stop sign11/train13/boat13等、室内电子 tv13/toilet13/microwave7等）；EditBench writing40/common40/uncommon40，scene29real/30indoor/30outdoor/31painting；WildRF test facebook320/reddit1500/twitter683；AIForge receipt2648/form418。",
        "- **精确 vs 估计**：上述R/T人脸/文档与CoCoGlide/EditBench/AIForge为精确元数据统计；Chameleon、WildRF、FakeFlickr、GenImage、Synthbuster、Korus、IMD2020、Columbia、COVERAGE、AutoSplice、MNW的内容分布未统一标注，表内为基于数据源/元数据/抽样预览的**估计**，需§14.200.2人工或审核工作台核验。",
        "- **内容风险**：G人物/人脸80与G文档40没有无争议纯AI专用数据源（Chameleon/WildRF/AIGI/FakeFlickr无内容标签，EditBench writing仅40对且部分历史用）；E人物30/E文档10来自EditBench60+FakeFlickr90，FakeFlickr无标签，无法仅凭元数据保证；其余自然/动物/建筑/商品/室内/活动新闻池规模大，估计可覆盖，但活动/复杂G60需预览复核。",
        "- **年代**：原始库存各年代桶均远超目标（见JSON按数据集年份统计）。按严格来源配额且不下载缺失数据集时：2000–2009仅Columbia60<100（缺约40；若CASIA v1 2009获取可补80）；2010–2016 COVERAGE60+Korus120(含替补)≈180<300（缺约120，需CASIA v2/DSO/NIST获取或把更多Hard/Ext给Korus至220容量）；2017–2021 IMD140+OpenForensics100≈240<350（缺约110，需把未见Hard/Ext/Face更多分配给IMD2020/OpenForensics，容量足够）；2022–2023（GenImage/Synthbuster/CoCo/EditBench/DocTamper/AutoSplice/FFHQ-FM）与2024–2026（Chameleon/WildRF/AIGI/AIForge/FakeFlickr/MNW）本地容量充足，按建议分配约可满足500/750。年代为二级平衡目标，优先保证模块与R/G/T/E配额。",
        "",
        "## 6. 磁盘与存储估算（详见 storage_estimate.json）",
        f"- 当前 `/root/autodl-tmp`：可用 **{store['current_disk']['free_gb']}GB** / 总 {store['current_disk']['total_gb']}GB（{store['current_disk']['use_percent']}%已用）；`dataset/`约 {store['current_disk']['dataset_dir_mb']/1024:.1f}GB，未清理任何历史数据。",
        f"- 实测260图产物：标准化images {store['measured_260_artifacts']['eval260_standardized_images_mb']:.0f}MB（~{store['per_image_mb']['standardized_input']}MB/图），expert_cache {store['measured_260_artifacts']['expert_cache_mb']:.0f}MB + 测量map {store['measured_260_artifacts']['expert_measurements_mb']:.0f}MB（~{store['per_image_mb']['expert_cache_plus_measurements']}MB/图），fast A3 {store['measured_260_artifacts']['fast_A3_260_mb']:.0f}MB、deep B0B2 {store['measured_260_artifacts']['deep_B0B2_260_mb']:.0f}MB，review {store['measured_260_artifacts']['review_260_mb']:.0f}MB+zip {store['measured_260_artifacts']['review_zip_mb']:.0f}MB。",
        f"- 2000图×七组（A/B/C单专家 + D/E/F/G Agent）估算：标准化输入 {store['projection_2000']['standardized_input_mb']:.0f}MB；三专家缓存+测量 {store['projection_2000']['expert_cache_plus_measurements_mb']:.0f}MB；七组运行 现实 {store['projection_2000']['seven_groups_A_to_G_realistic_mb']:.0f}MB / 保守 {store['projection_2000']['seven_groups_A_to_G_conservative_mb']:.0f}MB；工作台 {store['projection_2000']['review_workbench_plus_zip_mb']:.0f}MB；分析 {store['projection_2000']['analysis_outputs_mb']:.0f}MB；**合计现实约 {store['projection_2000']['total_realistic_gb']}GB、保守约 {store['projection_2000']['total_conservative_gb']}GB**（建议预留≥65GB可用）。当前仅5.79GB，不足以支撑后续2000图标准化+缓存+七组评测+审核；需先扩容/释放至少约50–60GB（本轮未删除/迁移任何数据）。",
        "",
        "## 7. 预览工作台与复现",
        "- 本地预览：`preview/index.html`（21张卡片：20个可读数据集抽样的原图/编辑图/掩码/叠加/注释，另有缺失卡片；87张JPEG缩略图，assets本地未提交）；`preview/manifest.json`；可下载本地ZIP `BENCHMARK2000_INVENTORY_PREVIEW_14200_1.zip`（0.96MB，sha256 `541f132bc43370d6ff34110d853e973e4e8423e21bee34747f7c879fa2f2a9b1`，链接在HTML头部；**不提交Git**）。抽样不是正式选样结果，不代表正式配额；预览用样本随机/首条，不代表内容分布。",
        "- 脚本：`scripts/inventory_benchmark2000_14200_1.py`（库存/隔离）、`scripts/build_plan_estimates_14200_1.py`（配额/缺失/存储/内容年代）、`scripts/build_preview_benchmark2000_14200_1.py`（预览HTML+本地assets+ZIP）、`scripts/write_benchmark2000_docs_14200_1.py`（本文档与PLAN）。运行日志 `inventory_run.log`。所有原始数据集未修改；未运行任何模型/专家。",
    ]
    (ROOT / "BENCHMARK2000_INVENTORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_plan_doc():
    q = J("quota_feasibility.json")
    store = J("storage_estimate.json")
    content = J("content_era_summary.json")
    lines = [
        "# BENCHMARK2000_PLAN — §14.200.1 2000图正式评测配额可行性与建议分配方案",
        "",
        f"- 生成时间：{NOW}；本文件为**盘点可行性与建议方案**，不冻结样本、不修改Base/配额原则、不运行模型/专家/SFT、不下载数据、不合并main。",
        "- 设计目标（不变）：整图生成标准400（R200/G200） + 局部篡改标准600（R250/T350） + 跨领域泛化1000（R350/G200/T300/E150） = **2000（R800/G400/T650/E150）**。",
        "- 原始来源/模块缺口（严格隔离、未替补）：**M1缺33（GenImage严格隔离仅47/80）；M2缺180（CASIA80+DSO-1 60+NIST16 40）；M3缺100（TGIF2等100；AutoSplice可覆盖原150但被建议下调）**；原始总缺口 **313**。",
        "- 建议分配（经本地替补/调整）可达到 **2000（R800/G400/T650/E150）**，并且跨域完全未使用数据来源 **400张**（达到“至少400”）；可选升级方案可达500张（替换FakeFlickr非E100）。所有调整不改变模块总数与R/G/T/E真值总量。",
        "",
        "## 1. 核心表2：2000图计划配额与缺口表（按模块/来源桶）",
        "",
        "> 目标R/G/T/E拆分是对用户来源配额的**建议拆分**（用户原配额未逐源指定R/G/T/E）；`建议`为实现总量与未使用来源目标的推荐分配；`行缺口`为原目标未由本桶本地库存满足的部分（不含下一行替补）；`置换前原始缺口`为总体盘点缺口。完整24行含替补行见 `quota_feasibility.csv` / `quota_feasibility.json`。",
        "",
        "| 模块 | 来源/桶 | 目标合计 | 目标R/G/T/E | 建议R/G/T/E | 建议合计 | 行缺口 | 原始缺口 | 状态 | 建议处理 |",
        "|---|---|---:|---|---|---:|---:|---:|---|---|",
    ]
    for r in q["rows"]:
        lines.append(
            f"| {r['module']} | {r['source_bucket']} | {r['target_total']} | "
            f"{r['target_R']}/{r['target_G']}/{r['target_T']}/{r['target_E']} | "
            f"{r['recommended_R']}/{r['recommended_G']}/{r['recommended_T']}/{r['recommended_E']} | "
            f"{r['recommended_total']} | {r['gap_in_row_after_recommendation']} | "
            f"{r['raw_inventory_gap_before_substitute']} | {r['status']} | {short(r['suggested_action'],150)} |")
    lines += [
        "",
        "### 1.1 模块汇总（替代后）",
        "",
        "| 模块 | 目标合计 | 目标 R/G/T/E | 建议合计 | 建议 R/G/T/E | 原始缺口(未替补) | 替补后残余缺口 |",
        "|---|---:|---|---:|---|---:|---:|",
    ]
    for s in q["module_summaries"]:
        lines.append(
            f"| {s['module']} | {s['target_total']} | {'/'.join(map(str,s['target_R/G/T/E']))} | "
            f"{s['recommended_total']} | {'/'.join(map(str,s['recommended_R/G/T/E']))} | "
            f"{s['raw_inventory_gaps_before_substitutes']} | {s['residual_gap_after_recommended_substitutes']} |")
    lines += [
        f"| **TOTAL** | **{q['overall']['target_total']}** | **{'/'.join(map(str,q['overall']['target_R/G/T/E']))}** | **{q['overall']['recommended_total']}** | **{'/'.join(map(str,q['overall']['recommended_R/G/T/E']))}** | **{q['overall']['raw_inventory_gaps']}** | **{q['overall']['residual_gap_after_substitutes']}** |",
        "",
        "## 2. 必要调整、替补与“完全未见来源”",
        "1. **GenImage（80→47+33替补）**：严格排除直接历史使用1198+SFT训练划分8529后只余47（19R+28G），缺21R+12G；建议用WildRF 21R + Chameleon 12G替补（均为历史未见数据集，source-id与主桶不重叠）。若用户确认旧split no_known_use 8024可接受（其中许多源仅被划入旧train而非实际运行/训练），可放宽GenImage回80并取消33替补，但存在SFT划分污染风险，需用户明确决定。",
        "2. **标准局部600（缺180）**：CASIA v1+缺80、DSO-1缺60、NIST16缺40；建议替补180=IMD2020 +40R+20T、CoCoGlide +20R+40T、Korus +60T（均历史未见、与主桶base不重复；容量：IMD用140/414原始base、CoCo 140/512、Korus120/220）；替补后标准模块R250/T350仍满足。若能由用户获取CASIA/DSO/NIST（D类），可替换替补提升传统copy-move/真实拼接/高分辨率与2009–2016年代覆盖。",
        "3. **AutoSplice/TGIF 150→50**：AutoSplice严格剩193 bases（146 forged；若candidate val也保留仅1）且所有源均属历史SFT候选/dev/eval，不是未见来源；建议降为R20/T30=50（足够），释放100配额给“未见来源扩展100”（R40来自Chameleon/WildRF/Synthbuster，T60来自CoCoGlide/Korus，均未见、base不重复）。若用户坚持原150且要求跨域未见≥400，则只能从其他已见来源压缩更多或下载TGIF（C类）。",
        "4. **TGIF2等100→本地未见G100替补**：TGIF2缺失（C类，github IDLabMedia/tgif-dataset，~271k fake，COCO val2017真实底图、SD2/SDXL/Firefly/FLUX1 SP+FR+mask）；建议替补G100=Chameleon50+WildRF30+Synthbuster10+AIGI10（避开各标准模块source-id；AIGI/Synthbuster G容量余量小，分别余6/13）。如未来下载TGIF2可替换此替补，增加text-guided inpainting与商业/FLUX生成器多样性。",
        "5. **E150与EditBench/FakeFlickr**：E专项100=EditBench剩余60对(E)+FakeFlickr 40 E；FakeFlickr bucket内另E50 → 总E=50+100=150（EditBench60+FakeFlickr90；FakeFlickr source usage=150 bucket+40 E专项=190，其中E90、R30、G40、T30；所有source group不同、避免重复）。E来源跨2数据集、FakeFlickr 2基座×2编辑器；避免E集中于单一来源。",
        "6. **人脸150/文档150**：人脸=FFHQ-FM-GAN R60 + T50、FFHQ-FM-Diffusion T20、OpenForensics T20（R60/T90；FFHQ GAN×Diffusion 354共享ID去重；OpenForensics polygon栅格化；排除历史已用）；文档=R60 AIForge authentic + T60 AIForge forged（不同page_group）+ T30 DocTamper Testing/SCD（R60/T90）；CORD不纳入计分，仅观察。",
        "7. **网络传播100/困难真实100**：WildRF test（历史未见）R40+G60原生社交传播，不做新后处理派生；困难真实100从未见数据集base不重复选R100=Korus20+IMD20+CoCoGlide20+Synthbuster(RAISE)20+WildRF10+Chameleon10；**困难属性（低照度/水印/反光/截图/模糊）无标签，需§14.200.2预览/人工复核**。",
        "8. **完全未见来源**：按推荐基线，跨域未见来源=TGIF2替补100+网络传播100+困难真实100+未见扩展100=**400**（来自Chameleon/WildRF/Synthbuster/AIGI/CoCoGlide/Korus/IMD共7个从未用于历史开发的独立数据集，source-id与标准模块不重复）；若需争取500，见 §2.1。",
        "",
        "### 2.1 可选升级到跨域未见500（不下载、不改R/G/T/E总量）",
        "- 将FakeFlickr主桶非E的R30/G40/T30（共100）替换为未见来源：G40来自Chameleon/WildRF/Synthbuster/AIGI，R30+T30来自CoCoGlide/Korus/IMD/WildRF；FakeFlickr保留E90（bucket E50+E专项40），E总量150不变；总跨域仍1000/R350/G200/T300/E150，未见来源从400升至**500**。代价：FakeFlickr不再提供R/G/T（仍提供E90），跨域活动的R/G/T多样性略降；若用户更重视未见比例采用此方案。",
        "",
        "## 3. 内容与年代二级目标判断",
        "- **内容可行性与风险**（精确/估计详见 `content_era_summary.json`）：\n  - 人物/人脸：exact R≈932、T≈8106（FFHQ-FM + OpenForensics隔离后），R160/T130目标充足；**G80纯AI人脸与E30人脸无元数据保证**（Chameleon/WildRF/FakeFlickr内容未标注），需预览确认，若不足需补充/调整来源。\n  - 文档：exact AIForge 3048 pairs + DocTamper 49982 T（+CORD86观察），R160/T140充足；**G40纯AI文档缺少专用来源**（EditBench writing仅40对总体、隔离后部分共享且历史用过）；**E10文档**需看FakeFlickr/EditBench文字类实际内容；否则需调整内容配额或补源。\n  - 风景/动物/植物、建筑/城市/交通、商品/食物/室内物品：CoCoGlide 73类精确统计（elephant17/zebra12/giraffe15/broccoli15/pizza12/fire hydrant14/stop sign11/train13/tv13等）+ GenImage/Synthbuster/Chameleon/WildRF/Korus/IMD/FakeFlickr/EditBench；池规模大且E由FakeFlickr/EditBench覆盖，估计可满足（需预览确认）。\n  - 活动/体育/新闻/复杂合成：AutoSplice Visual News提供R/T；FakeFlickr/WildRF/MNW/GenImage/MNW提供混合；估计可满足T/R/E，但**G60复杂活动**需预览确认。",
        "- **年代**：原始库存全部年代远超目标；按严格来源配额且未获取缺失数据时：2000–2009仅Columbia60<100（缺约40；CASIA v1 2009获取得80）；2010–2016 COVERAGE60+Korus120(含替补)≈180<300（缺约120，需CASIA v2/DSO/NIST或把更多Hard/Ext分配给Korus至220容量）；2017–2021 IMD140+OpenForensics100≈240<350（缺约110，可把未见Hard/Ext/Face更多分配给IMD2020/OpenForensics，容量足够）；2022–2023与2024–2026本地容量充足（约可≥500/750）。年代为二级目标，不擅自改主配额；需§14.200.2按source年份制定明确分配表并报告差距。",
        "",
        "## 4. 下载/替补必要性结论与对覆盖面影响",
        "- **不下载新数据能否完成2000张？** **可以**：按本建议本地替补/配额调整后三模块=400/600/1000，R/G/T/E=800/400/650/150，跨域未见400（可升级500）；但需接受CASIA/DSO/NIST/TGIF/TGIF2缺失带来的类型/年代/文本引导inpainting覆盖面下降及对GenImage/AutoSplice隔离的披露。",
        "- **明显改善跨域/内容/年代多样性的数据**：TGIF/TGIF2（COCO val2017 text-guided inpainting，70k–271k fake，SD2/SDXL/Firefly/FLUX1；跨域与E/T/2022-26）；CASIA v1/v2（2009/2013，splice/copy-move/retouch）；NIST16（高清真实篡改）；DSO-1（光照一致拼接）；SynthWildX（第二社交wild源，仅可选）。",
        "- **缺少可靠真值/独立真实对照**：CORD无tamper truth（仅观察）；Columbia edgemask为lossy 4色区域/边界而非精确mask；OpenForensics仅polygon/bbox face区域且Val-only；FFHQ-FM GAN pristine无mask文件（manipulated有pixel mask），Diffusion pristine mask为全0（需过滤）；DocTamper无authentic类/无底图；AutoSplice同base variants共享mask且全部源在历史SFT pool；Synthbuster本地仅63 fake（非全量）；AIGI-Bench本地112为子集；Chameleon/WildRF无内容标签/源ID；FakeFlickr source groups跨R/G/T/E共享（需按group分隔）。",
        "- **来源数量调整必要性**：必要（若要确保跨域≥400未见）——AutoSplice/TGIF 150→50 + 未见扩展100；TGIF2 100→本地未见G100；GenImage 80→47+未见33；OpenForensics 80内部R/T改9R+71T；FakeFlickr bucket外E专项另用40（总source usage190）；其他原配额可保留。不调整时最大跨域完全未见约300<400。",
        "",
        "## 5. 磁盘空间结论与后续建议",
        f"- `/root/autodl-tmp` 当前仅 **{store['current_disk']['free_gb']}GB**可用；2000图标准化输入+三专家缓存+七组（A–G）评测+工作台+分析现实约 **{store['projection_2000']['total_realistic_gb']}GB**、保守 **{store['projection_2000']['total_conservative_gb']}GB**（建议预留≥65GB）。**当前空间不足**，无法直接开始2000图准备/七组评测；需扩容或释放至少约50–60GB（不得删除原始数据集/历史实验；可清理旧临时/重复worktree但本轮未执行）。",
        "- 若只做Base A3/B2两组最终评测而非七组，空间需求显著更低（约输入0.7+缓存17.6+fast/deep各~1.7/4.3GB+工作台1.4GB≈26GB），但仍超5.8GB；七组按§14.142 A–G估计需上述31.7–50GB。",
        "",
        "## 6. 进入 §14.200.2 的条件与建议",
        "1. 用户确认两个隔离口径决策：①GenImage是否允许使用old split no_known_use（若允许可少替补33，否则用WildRF/Chameleon替补33）；②AutoSplice/TGIF是否接受降至50并使用未见扩展（若保持150，需接受跨域完全未见仅~300或下载TGIF）。",
        "2. 用户确认是否获取D类（CASIA/DSO-1/NIST16）或接受本地替补180；如希望2009/2013/2016年代更完整，建议获取CASIA v1/v2与NIST16；如希望text-guided inpainting覆盖，建议后续流式下载TGIF/TGIF2子集（先扩盘）。",
        "3. 用户确认内容目标：G人脸/文档/E人脸/文档无元数据保证，§14.200.2需先做预览内容抽检；若不足需调整来源或接受内容差距（不擅自改配额）。",
        "4. 磁盘扩容/释放到至少65GB可用后再开始2000图解压/标准化/缓存与评测；未确认前不冻结样本、不运行模型。",
        "5. 完成以上确认后，可进入 §14.200.2 正式分层选样；当前§14.200.1停止在库存盘点/可行性建议，等待审核。",
    ]
    (ROOT / "BENCHMARK2000_PLAN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_inventory_doc()
    build_plan_doc()
    print("docs written")
