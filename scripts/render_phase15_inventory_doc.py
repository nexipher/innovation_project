#!/usr/bin/env python3
"""Render docs/development/PHASE15_DATA_INVENTORY.md from §15.1 outputs."""
from __future__ import annotations

import collections
import csv
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"
DOC = ROOT / "docs" / "development" / "PHASE15_DATA_INVENTORY.md"


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join("" if x is None else str(x) for x in r) + " |")
    return "\n".join(out)


def main():
    inv = json.loads((OUT / "inventory_raw.json").read_text())
    iso = inv["isolation"]
    summ = json.loads((OUT / "summary.json").read_text())
    rows = json.loads((OUT / "dataset_inventory.json").read_text())
    by = {r["dataset"]: r for r in rows}
    dom = json.loads((OUT / "domain_availability.json").read_text())
    dom_by = {d["domain"]: d for d in dom}
    lic = json.loads((OUT / "license_availability.json").read_text())
    hist = json.loads((OUT / "historical_usage.json").read_text())
    cost = json.loads((OUT / "cost_estimates_500_5000.json").read_text())
    m = json.loads((OUT / "g_cost_baseline_measured.json").read_text())
    schema = json.loads((OUT / "final_input_schema.json").read_text())
    ex = json.loads((OUT / "anonymized_input_examples.json").read_text())
    pilot = json.loads((OUT / "near_dup_pilot.json").read_text())
    # duplicate group summary
    dup_summary = collections.Counter()
    for g in inv["duplicate_groups"]:
        key = tuple(sorted(collections.Counter(x["dataset"] for x in g["members"]).items()))
        dup_summary[key] += 1
    dup_rows = []
    for key, n in dup_summary.most_common():
        label = "+".join(f"{ds}×{cnt}" for ds, cnt in key)
        extra = sum(cnt - 1 for _, cnt in key) if len(key) > 1 else next(cnt for _, cnt in key) - 1
        # exact extra is sum(cnt-1) for group; for n groups:
        extras = sum((sum(c for _, c in key) - 1) * n for _ in [0])
        dup_rows.append([label, n, extras])
    # dataset raw table
    raw_tbl = []
    for r in rows:
        raw_tbl.append([
            r["dataset"], r["raw_rows"], r["raw_groups"],
            f"{r['raw_R']}/{r['raw_G']}/{r['raw_T']}/{r['raw_E']}", r["raw_masks"],
            r["license_status"],
        ])
    rem_tbl = []
    for r in rows:
        rem_tbl.append([
            r["dataset"], r["frozen_rows"], r["remaining_rows"],
            f"{r['remaining_R']}/{r['remaining_G']}/{r['remaining_T']}/{r['remaining_E']}",
            r["remaining_exact_unique"], r["remaining_groups"], r["remaining_masks"],
        ])
    # license table
    lic_tbl = []
    for x in lic:
        lic_tbl.append([x["license_class"], x["datasets"], x["remaining_rows"], x["remaining_exact_unique"],
                        x["remaining_groups"], f"{x['remaining_R']}/{x['remaining_G']}/{x['remaining_T']}/{x['remaining_E']}"])
    # hist condensed
    hist_tbl = []
    for h in hist:
        if "manifest" in h:
            hist_tbl.append([h["set"], h["n_entries"], h["composition"], h["reentry_policy"]])
    hist_refs = [h for h in hist if "manifest" not in h]
    hist_ref_tbl = [[h["set"], h["n_entries"], h["composition"]] for h in hist_refs]
    # cost table
    cost_tbl = []
    for c in cost:
        cost_tbl.append([
            c["target_valid_trajectories"], c["attempts_with_measured_9815pct_success"],
            c["b2_gpu_hours_cold"], c["expert_gpu_hours_cold"], c["total_gpu_hours_cold_serialized"],
            c["total_gpu_hours_if_all_expert_cache_hit"],
            c["wall_with_measured_pause_multiplier_h"],
            f"{c['expert_requests_probe']}/{c['expert_requests_trufor']}/{c['expert_requests_pim']}",
            c["b2_deep_artifacts_gb"], c["b2_evidence_images_gb"], c["expert_cache_gb"],
            c["training_json_gb"], c["total_trace_cache_training_gb"],
            f"{c['small_llm_lora_cv_gpu_h_est_range'][0]}-{c['small_llm_lora_cv_gpu_h_est_range'][1]}h",
        ])
    rec_rows = [
        [500, "180 / 110 / 160 / 50", "AIForge(文档R/T, CC-BY-NC-SA)+AutoSplice(自然R/T)+GenImage(整图R/G)+FFHQ-FM-GAN(人脸R/T)+FakeFlickr(T/E)+Korus/COVERAGE(小规模精确掩码)", "结构无缺口；E须先确认FakeFlickr/EditBench许可，否则E=0重分配；人脸R仅875、文档R2935"],
        [1000, "350 / 220 / 330 / 100", "上述 + Chameleon(R/G学术)+FFHQ-FM-Diffusion(R/T)+FakeFlickr更多E+T", "结构无缺口；E100可从FakeFlickr 726个剩余源各取≤1张满足独立来源；许可未确认项须先冻结"],
        [2000, "700 / 450 / 650 / 200", "上述 + WildRF(R/G社交媒体)+IMD2020(R/T)+CoCoGlide(R/T逐图许可)+CASIA(R/T)+DocTamper(T,需配文档R)", "结构无缺口；人脸R上限875、文档R上限2935；E200≤790来源组；未核验许可占高比例"],
        [3000, "1050 / 700 / 950 / 300", "扩大上述来源 + Synthbuster(RAISE R非商业)+更多Chameleon/WildRF/GenImage/AutoSplice/FakeFlickr", "结构无缺口；E300≤790来源组；须先完成许可清理；磁盘约31GB(GiB29)可容纳但余量下降"],
        [5000, "1700 / 1200 / 1600 / 500", "全池扩展；新增量主要来自AutoSplice/AIForge/GenImage/Chameleon/WildRF/DocTamper/FakeFlickr/FFHQ-FM", "结构可支持5000(120,743去重独立图)；E500≤790来源组且E全部位于许可未核实数据集；磁盘约52GB超出当前47.5GiB空闲，须扩容"],
    ]
    ex_tbl = []
    for e in ex["examples"]:
        p = e["input"]["prior_mllm_output"]
        st = e["input"]["measurement_status"]
        ex_tbl.append([e["case_id"], e["example_kind"], f"{p['verdict']}/{p['local_manipulation']}",
                       f"probe={st['probe']},trufor={st['trufor']},pim={st['pim']}",
                       len(e["input"]["experts"].get("trufor", {}).get("candidate_regions", [])),
                       len(e["input"]["experts"].get("pim", {}).get("candidate_regions", [])),
                       len(e["input"]["cross_expert_candidate_relations"]),
                       p["system_failure"]])
    doc = f"""# §15.1 训练数据资源、深判轨迹接口与算力成本盘点

- 生成时间：{time.strftime('%Y-%m-%dT%H:%M:%S%z')}
- 分支：`codex/final-decision-model`；基于 `origin/main` 提交 `8282b59ec43fefec9cf41aef4c8c32ff495c8fb4`；正式 Base `ff2f5370` 未改；main `a6138164` 未合并且未改。
- 性质：**只读盘点/离线分析/方案设计**。未正式选样、未运行 MLLM/专家、未训练、未改任何运行时代码/权重/阈值/提示词、未改冻结 benchmark2000 或历史产物。
- 输出目录：`sft_data/phase15_data_inventory_20270102/`（CSV/JSON/脚本见第 11 节）；数据隔离与可用量脚本：`scripts/phase15_inventory_common.py`、`scripts/phase15_build_summary.py`、`scripts/phase15_near_dup_audit.py`、`scripts/phase15_build_schema_examples.py`、`scripts/phase15_cost_model.py`、`scripts/test_phase15_inventory.py`（7/7 通过）。

> **重要口径**：下文的“可用量”除非特别说明，指**结构隔离后上界**：已排除冻结 formal2000+reserve200 的整条来源组（含同源编辑/变体/同页/同 auth-tile 组件）和**全量精确字节重复**；尚未执行全池感知近重复（dHash/aHash）穷举扫描（当前 0.5 CPU / 2 GiB cgroup 下成本过高，脚本已提供供 §15.2 候选筛选；已做 113 张快速试点=0 命中）。许可未核实的 12 个数据集（83,537 行）在获得上游确认前**不得直接计入可训练量**。

## 1. 冻结测试集隔离口径与重算方法

1. **基准隔离**：`dataset/benchmark2000_v1/truth.json`（formal 2000）与 `reserve/truth.json`（reserve 200）按 `sample_id` 关联 `offline/source_provenance.json`，完整继承 2200 条真实来源、原图成员/路径、掩码与 `source_id/source_key/base_group/donor_group`。
2. **来源组规则**（与冻结阶段口径一致并扩展到全量原始池）：
   - AIForge-Doc-v2 用 `page_group`（同一页面可有多条 authentic/forged specs；一组内全部同源）；
   - CASIA 用 `base_primary`（Au 真图与同一底图下所有 CM/Sp 篡改变体归同组；1 个底图最多 1 真 +4 篡改）；
   - IMD2020 用原始文件夹（1 张 orig 与全部 edited 变体同组）；
   - FakeFlickr 用 Flickr `source_id`（每源 3 基图 +6 编辑变体 + 原始图共 10 行同组）；
   - Synthbuster/RAISE-1k 用 RAISE `stem`（真图与同 stem 合成图同组）；
   - FFHQ-FM-GAN/Diffusion 用 FFHQ 身份 ID（跨 GAN/Diffusion 共享同一 ID 合并，354 个跨子集重叠身份组）；
   - AutoSplice 用 base source_id；CoCoGlide/Korus/COVERAGE 用原图/篡改配对；EditBench 用 `eb_gen_<idx>`（reference 原文与 edited 成对）；
   - Columbia 用 auth-tile 二部图连通分量：每个 `4cam_splc` 连接背景 auth tile 与 SIFT 判定的 camera2 patch auth tile；`4cam_auth` 连接自身 tile。**180 个 splc 的 79 个背景 tile 与 60 个 patch tile 连成 1 个含 96 个 auth tile + 180 个 splc 的巨型同源组件**（另 87 个孤立 auth tile 各为单点组件），与冻结 truth 的 base/donor 字段逐条核对一致（14/14 frozen T 映射零不符）。
3. **精确重复**：对 130,469 个规范原始图像行先以 `(CRC32, 解压后字节数)` 分组；对所有碰撞组解压/读取后重算 SHA-256 验证，共确认 **{len(inv['duplicate_groups'])} 个精确重复组**，多出 **{summ['headline']['exact_duplicates_extra_rows_raw']} 行**（原始精确唯一图 {summ['headline']['raw_rows_exact_unique']} 张）。跨数据集精确重复仅发现 Chameleon real ↔ GenImage Real **1000 对**（UUID 与文件字节均一致），其余全部为数据集内部重复。
4. **冻结移除**：任何与冻结样本处于同一“结构来源组”或同一“精确 SHA 重复连通分量”的原始行全部移出开发池（包括跨数据集重复与同组未冻结变体）；共移除 **{iso['excluded_rows_total']} 行 / {iso['frozen_components_global']} 个冻结组件**。2200 条冻结样本全部成功映射（`frozen_mapping_missing=0`）。
5. **历史使用**：只记录、不排除（第 5 节）；满足上述隔离且许可允许的历史图片可重新进入开发候选池。

## 2. 原始数据资源盘点（云端 `dataset/`；不重复计入派生副本）

原始图像行口径说明：GenImage 计原始 `GenImage_Test` 8000 PNG + `Real` 1000 JPG（`GenImage_q95/Real_q95` 是派生副本不重复计）；AutoSplice 计 `Authentic`+`Forged_JPEG100`（`Forged_JPEG90/75` 是派生压缩副本不重复计）；FakeFlickr 计 1000 来源×10 成员（original/real_rescaled/2生成基图/6编辑；含 3000 个基图共享 mask 不另计图像）；CASIA 以 `Modified Tp` 921 + `Au` 800 计（`Original Tp` 另有 921 文件，其中 888 与 Modified 同名同字节、33 个替代命名，来源身份待上游澄清，未计）；DocTamper 计 LMDB 3 分片 50,000；CORD 100 张无篡改真值单独列于第 4 节。衍生评测集（eval260/eval80/eval30/pilot50/benchmark200_v2_preview/benchmark2000_v1）不重复计原始行。

{md_table(["数据集","原始图像行","原始来源组(合并后)","R/G/T/E","mask行/文件","许可状态(本地证据)"], raw_tbl)}

- 原始合计：**{iso['raw_rows_total']:,} 图像行**，标签 R {iso['raw_rows_total_label_counts'].get('R'):,} / G {iso['raw_rows_total_label_counts'].get('G'):,} / T {iso['raw_rows_total_label_counts'].get('T'):,} / E {iso['raw_rows_total_label_counts'].get('E'):,}；结构来源组 **{iso['raw_components_total']:,}**（全局合并跨数据集精确重复和 FFHQ 跨子集身份后）。
- 其他云端资产：`dataset/CORD/` 100 张收据（无真值、无 mask，仅观察）；`dataset/mnw_div2k/` 已计入上表但**许可仅评测，不可训练**；`dataset/eval260*`、`eval30*`、`eval80_standardized`、`pilot50`、`benchmark200_v2_preview.zip`、`benchmark2000_v1*` 为历史评测/冻结测试的派生标准化副本，不增加独立原始图像（详见第 5 节）。
- 许可证据摘要（本地可核）：
  - AIForge-Doc-v2：zip 内 LICENSE/README 明示 CC BY-NC-SA 4.0、学术非商业、gated；
  - AutoSplice：README 学术研究、非商业；COVERAGE：readme 仅非商业研究；Korus：readme 教育/研究用途；Chameleon：本地 phase14 记录注明“仅学术”（上游原文仍需留档）；Synthbuster：RAISE 部分含 RAISE_License.pdf 非商业条款，Synthbuster 合成部分上游条款需确认；
  - CoCoGlide：COCO 标注 CC BY 4.0，但 Flickr 图像为逐图混合许可（含 CC BY-NC/ND），需逐图审核；
  - MNW：manifest 与本地项目记录明确“仅外部评测，不得用于 SFT/训练”；DIV2K 仅学术；
  - 其余 12 个数据集（AIGI-Bench、CASIA、Columbia、DocTamper、EditBench、FakeFlickr、FFHQ-FM×2、GenImage、IMD2020、OpenForensics、WildRF）本地未见明确许可文件/条款，统一标记 `unverified_local_license`，在 §15.2 入选开发池前必须补齐上游许可或由负责人书面确认。

## 3. 原始池重复、同源变体与组件规模

**精确重复组**（SHA-256 验证；共 {len(inv['duplicate_groups'])} 组）：

{md_table(["数据集组合","重复组数","多出行数"], dup_rows)}

关键发现：
- **Chameleon real ⇄ GenImage Real 1000 对跨数据集完全同图**（UUID+字节均同）。冻结阶段已避开互相重复的样本；本轮 19 张冻结 GenImage Real 同源组件因此额外排除了 19 张 Chameleon real（冻结移除 Chameleon 共 191+19=210 行）。两数据集合并后共享同一组真实来源，§15.2 必须同一折/只取一处。
- **WildRF 原始 5,613 行中有 445 个精确重复对**（跨 train/val/test 与社会平台；多出的 445 行），冻结后仍有 418 对重复留在开发池；按精确去重/组件合并后可用的独立图像为 4,891（见第 4 节）。
- **DocTamper 50,000 行中 1,722 行为其他样本的精确重复**（904 对 + 193 三连 + … 最大 15 连；同一文档/图像复用；去重后 48,278 组，冻结后 48,243 独立图）。在大规模使用 DocTamper 前必须按图像哈希聚类，且这些重复若跨图像来源应在同一折。
- AIForge：3,035 个唯一 page_group；3,066 个 forged specs +3,066 authentic 文件中 authentic 去重后 3,035 张（31 组多 spec 共享同一 authentic 页图）；冻结 131 groups 移除了 262 行（含同组多 spec）。
- CASIA：920 个带 mask 的 T +800 个 R，归属 800 个 base（527 个 base 有 T 变体，273 个仅 R）；冻结 96 个 base 组件移除了 218 行（其中 121 个 T，包含 60 个未直接入选但同底图的 T 变体）。
- Columbia：**严格 auth-tile 同源隔离后，冻结 42 个样本触及 19 个组件（含 276 行巨型组件 +18 个单点），剩余仅 69 张孤立真实 auth 图（全为 R，T=0，0 mask）**。若后续要利用 Columbia T，只能在明确记录共享 auth-tile 风险后由负责人单独决定，不能当独立来源组。
- FFHQ-FM：GAN 1,402 + Diffusion 400 =1,802 行，1448 个 FFHQ 身份组（354 个跨子集共享）；GAN/Diffusion 冻结身份集合互不相交但原始跨子集身份重叠导致移除：GAN 139 行、Diffusion 43 行，共移除 143 组（其中 GAN/Diffusion 交叉行被同组连带移除）；剩余 1,620 行（R875/T745，T mask745）。
- FakeFlickr：1,000 个 Flickr source_id 组；每组 10 行天然同源；冻结 274 个源组移除整组 2,740 行；剩余 726 组 =7,260 行（R1,452/G1,452/T1,452/E2,904），每组 3 张基图 mask 共享给 2 个 editor（剩余 2,178 个 mask 文件，覆盖全部 4,356 个 T/E 行）；同源相关性高，禁止按行随机切分，必须按 source_id 分组。
- Synthbuster：63 张合成图全部与同名 RAISE real 共享 source stem；冻结 133 个 stem 移除了 189 行（含 56 张 G），剩余 867 个 stem/874 行，其中 G 仅剩 7 张、R 867 张；RAISE 另有 6 对精确重复（已合并）。
- GenImage：8,000 G +1,000 R（共享 Real 池不构成一一配对；SD15 有 1 对精确重复，原始去重后 8,999 行）；冻结 47 张后剩余 8,953 行（R981/G7,972，去重独立 8,952）。
- AIGI-Bench：112 张（56R/56G）冻结 99 张后仅剩 13 张（R12/G1）。
- 其余同源变体：AutoSplice 1–3 forged/base（3,621 forged 归 1,710 基图+563 仅 authentic）；IMD2020 414 文件夹含 2,010 编辑变体（1–11 变体/组）；CoCoGlide/Korus/COVERAGE 每源成对；EditBench 120 对（reference G + edited E）；OpenForensics 单图组；AIForge 见上。

**近重复审计范围**：全池感知近重复（dHash≤4、aHash≤6、aspect log|diff|≤0.05）需解码 13 万张图，当前 cgroup CPU 配额 0.5、内存 2 GiB 下耗时数小时（AIForge PNG 仅 3.4 张/s、FakeFlickr PNG 8.6 张/s），本轮不强行全扫；已实现 `phase15_near_dup_audit.py`（去重后候选与冻结 2200 hashes 对比），快速试点 AIGI-Bench+COVERAGE+EditBench 剩余 113 张 **0 命中**；历史冻结审计记录（BENCHMARK2000_FROZEN.md）显示冻结 2200 内部近重复 0、与历史 18,405 参考有 1 个 AIForge 模板疑似与若干历史近重复（已单列）。因此第 4 节数字是**未做全池感知近重复排除的上界**，§15.2 选样池必须运行近重复筛选并环比扣减（预计主要风险：OpenForensics 连续帧、AIForge 同模板、FakeFlickr/GenImage 重编码近邻）。

## 4. 冻结隔离后实际可用量（结构+精确重复已排除；上界）

**总体**（原始 130,469 行 / 106,983 组 → 冻结移除 {iso['excluded_rows_total']:,} 行 → 剩余 **{iso['remaining_rows_total']:,} 行**）：
- 剩余标签行：R {iso['remaining_rows_total_label_counts'].get('R'):,} / G {iso['remaining_rows_total_label_counts'].get('G'):,} / T {iso['remaining_rows_total_label_counts'].get('T'):,} / E {iso['remaining_rows_total_label_counts'].get('E'):,}；
- **全局精确去重独立图像：{iso['remaining_rows_exact_unique_global']:,} 张**（R {iso['remaining_rows_exact_unique_global_labels'].get('R'):,} / G {iso['remaining_rows_exact_unique_global_labels'].get('G'):,} / T {iso['remaining_rows_exact_unique_global_labels'].get('T'):,} / E {iso['remaining_rows_exact_unique_global_labels'].get('E'):,}）；
- **全局独立来源组件：{iso['remaining_components_global_unique']:,} 个**（含 FFHQ 跨子集合并 315 个剩余共享身份组、Chameleon/GenImage 剩余跨数据集重复 981 对合并等；按来源组做交叉验证/分组划分应以此为准）。

{md_table(["数据集","冻结移除行","剩余行","剩余 R/G/T/E","剩余精确唯一行","剩余来源组","剩余mask行"], rem_tbl)}

- 注：`remaining_rows_exact_unique` 为数据集内去重数；跨数据集 Chameleon/GenImage 的 981 对重复分别计入两者，故各数据集列之和(121,724) > 全局去重独立图(120,743)。mask 列是“行级可用 mask 数”（共享 mask 会按行重复计数）：AutoSplice 3,621 行共用 1,710 个 base mask；FakeFlickr 4,356 行共用 2,178 个 mask 文件（3 张/源）；FFHQ-FM-Diffusion 的 191 张 R 的 mask 文件是 0 值占位，不计入有效 T mask。

**领域可用量**（非重叠主域 + 标签维度）：

{md_table(["领域","目标标签","数据集数","剩余行(全标签)","目标标签计数","剩余精确唯一(全标签)","剩余来源组(全标签)","剩余R/G/T/E","剩余mask行"], [
    [d["domain"], d["target_label"], d["n_datasets"], d["remaining_rows"], d["remaining_rows_target_label"], d["remaining_exact_unique"], d["remaining_groups"],
     f"{d['remaining_R']}/{d['remaining_G']}/{d['remaining_T']}/{d['remaining_E']}", d["remaining_masks"]] for d in dom
])}

注：单一标签行（G/E/T/R）请读取“目标标签计数”。`all_labeled_raw_pool` 的剩余来源组为各数据集组件数之和(106,102)，因 FFHQ 跨子集共享组 315 与 Chameleon/GenImage 跨数据集重复 981 对已全局合并，全局独立来源组件为 104,806（见第 4 节总体）。

特别说明：
- **自然/通用类**（非人脸/文档专用 15 个数据集）剩余 59,265 行（R24,572/G24,191/T7,534/E2,968；精确唯一 58,823；mask 10,502）。
- **人脸专用** 3 个数据集剩余 8,819 行（R875/T7,944，G=0，E=0；T mask 7,944 全为 polygon/face_regions，非逐像素编辑 mask；OpenForensics 在冻结隔离后已无 R 真图，且 7,199 T 中有大量多脸/真实+伪造混合脸）。
- **文档专用** 2 个数据集剩余 55,832 行（R2,935 全部来自 AIForge；T52,897，其中 DocTamper 49,962 + AIForge 2,935；mask 52,897，DocTamper/AIForge 均为精确像素二值）；CORD 100 张无真值不能直接监督。
- **整图生成 G** 剩余 24,191 行（精确唯一 23,828；GenImage 7,972、Chameleon 11,057、WildRF 2,638、FakeFlickr 1,452、EditBench reference 64、Synthbuster 7、AIGI 1；MNW 1,000 属评测专用不计入）。G 的独立来源组受 FakeFlickr（726组）、EditBench（64组）等限制，但整体远远足够。
- **生成底图局部编辑 E** 剩余 **2,968 行**，仅来自 FakeFlickr（2,904，726 个 source_id 组）与 EditBench（64，64 组），**可独立分组来源仅 790 组**；且两个数据集本地许可均未核实；这是 E 类的硬瓶颈（16.7% 行/源占比受限于 FakeFlickr 每源 4 个 E 编辑）。
- **真实底图局部编辑 T** 剩余 68,375 行（精确唯一 66,656），主要来自 DocTamper 49,962、OpenForensics 7,199、AutoSplice 3,621、AIForge 2,935、FakeFlickr 1,452、IMD2020 1,253、CASIA 799、FFHQ-FM 745、CoCoGlide 309 等；但 DocTamper/OpenForensics 的 T 无对应同域 R，且 mask 语义（文字/人脸 polygon）与一般编辑不同。
- **真实未编辑 R** 剩余 28,382 行（精确唯一 27,291）；其中文档 R 仅 2,935（AIForge）、人脸 R 仅 875（FFHQ-FM）；其余分布在自然/通用数据集与 FakeFlickr/GenImage/Chameleon/WildRF 等。
- **来源组内部多行相关性**：FakeFlickr 10 行/源、CASIA 最多 5 行/基图、AIForge 平均 2.0 行/页、IMD2020 平均 5.9 行/文件夹、AutoSplice 平均 2.6 行/源、FFHQ 身份组跨 GAN/Diffusion、WildRF 精确重复跨 split；§15.2 必须按来源组件整体入同一折，不能随机按行切分。

**许可分类可用量**（训练许可必须单独过关）：

{md_table(["许可类别","数据集数","剩余行","剩余精确唯一","剩余来源组","剩余R/G/T/E"], lic_tbl)}

- `documented_research_noncommercial_or_academic`：6 个数据集 38,661 行（精确唯一 38,608；含 AIForge、AutoSplice、COVERAGE、Korus、Chameleon、Synthbuster/RAISE；注意 Synthbuster 仅 RAISE 真实部分条款明确，合成部分待确认；非商业/学术用途仍须遵守各自条款与署名）。
- `component_licenses_need_per_image_review`：CoCoGlide 618 行（309 对，逐图 Flickr/CC 许可核查后方可训练）。
- `unverified_local_license`：12 个数据集 83,537 行（精确唯一 81,398，含几乎全部 E 与全部 DocTamper/OpenForensics/FakeFlickr/FFHQ-FM/WildRF/GenImage 等）——**必须补齐许可后才能算“可训练”**；这是当前最大合规缺口。
- `eval_only_no_training`：MNW 1,100 行（R100/G1,000，包括 DIV2K 真实 100 与 4 生成器 1,000 假图）——明确禁止用于训练/SFT，仅可外部评测观察。
- 无标注观察：CORD 100 张（无真值/mask；仅可作观察或另行标注背景）。

## 5. 历史使用情况（只记录、不排除；满足隔离与许可即可重新入池）

历史引用账本（`history_refs.json`，扫描 195 个历史 manifest，18,405 条路径引用）：

{md_table(["历史引用组","条目数","组成"], hist_ref_tbl)}

命名历史评测/旧 SFT 候选：

{md_table(["历史集合","样本数","组成","重入规则"], hist_tbl)}

- **可重入原则**：上述历史集合的底层图片大多已在原始数据集中计数；§15.1 未因历史使用而排除任何图片。§15.2 允许其重新进入开发候选池，但必须同时满足：(a) 不在冻结 formal/reserve 的同源/精确重复/感知近重复组件内；(b) 训练许可核实；(c) 若曾用于旧 SFT/LoRA 训练或用作旧评测，建议在元数据中保留 `historical_use` 标记，必要时用于另设盲测的分层/独立性说明，而不是直接删除。
- **旧 SFT 轨迹/答案**：`sft_candidates_20261127`、`sft_trial_20261130`、`sft_deep_local_20261202` 的旧回答/轨迹只用于接口/成本参考，不直接作训练数据；图片本身可按上述规则重新入池。
- **与冻结测试重叠**：eval260/eval80/历史200 等历史集合与冻结 benchmark2000 均可能有同源/近邻关系；本轮未逐条做旧集合 × 冻结重叠表，§15.2 隔离脚本会基于同一来源组件库对候选清单再次逐条核销（冻结集合本身沿用原冻结口径，不回改）。

## 6. 深判轨迹接口盘点、泄露防护与最终 LLM 输入 Schema

### 6.1 冻结 G 组真实 trace 结构（2000 条 formal 实测核对）
- 2000/2000 条 `records.jsonl` 的 `label=null`，未把真值写入记录；`trace.ground_truth` 在抽查与 §14.204 审计中均为 null；本轮 schema 示例抽取时也逐个断言为 None。
- 实际调用顺序分布：`probe+trufor` 1597、`probe+trufor+pim` 383、仅 `trufor` 14、`probe+pim` 3、`trufor+pim` 2、`probe+pim+trufor` 1；总计 PROBE 1984、TruFor 1997、PIM 389 次实际调用；`executed_order` 与 `evidence_audit.*_measured` 在 2000/2000 一致；`failures.jsonl` 0 行。
- 终止状态：`synthesis_status=completed` 1963、`skipped_invalid_verdict` 37；`verdict_validation_failed=true` 37；`evidence_check_status=pass` 1877 / `pass_after_correction` 86 / `failed` 37；原始 verdict：Real 1132 / Fake 785 / Uncertain 83；局部 Not tampered 1145 / Tampered 364 / Uncertain 490 / None 1。**系统失败 37（36 验证失败+1 无法解析结论）与主动弃权 83（Uncertain）必须分开**；第一版训练排除系统失败，评测端到端保留。
- 文本长度（字符）：report 均值80/中位74/P95 151；reasoning 均值512/中位476/P95 884；synthesis 均值338/中位337/P95 429（1963 条）。最终 LLM 输入文本规模很小，主要长度来自结构化候选与可见决策说明。

### 6.2 各专家实际可提取字段
- **PROBE（`probe_dino_expert`，能力 whole_image_origin）**：`evidence_id`、`raw_metric`(如 0.014231，原始未校准 AI 生成倾向分数)、`strength`、`support`/`direction`（模型可见方向）、`phenomenon`、五档阅读区间 `[0,.2)/[.2,.4)/[.4,.6)/[.6,.8)/[.8,1]`、阈值 0.5（诊断）；**无局部区域、无候选、无 mask**。
- **TruFor（`trufor_expert`，能力 local_manipulation）**：图级 `raw_metric`（异常分，范围 0–1，阈值 0.5）、`map_stats`（anomaly_peak、anomaly_peak_normalized_1000、high_response_fraction、confidence_mean、low_confidence_fraction 等）、`candidate_regions[]`：candidate_id、`bbox_normalized_1000` [y0,x0,y1,x1]、`sources`、`mean_response`、`reliability`（同区可靠性，非编辑概率）、`reliability_source`、`area_fraction`、`high_response_pixels`、`strong_candidate`（该工具自有均值≥0.75 且同区可靠性≥0.60）、`strength_basis`、对齐证据 ID；`per_source` 保持专家量纲不混合。
- **PIM（`pim_expert`，能力 local_manipulation）**：**无图级分数、无可靠性图**（`score_available=false`, `raw_metric=null`）、`map_stats`（anomaly_peak/坐标/high_response_fraction）、`high_response_bbox_1000`、`candidate_regions[]`：candidate_id、bbox、`mean_response`、`reliability=null`、`area_fraction`、`high_response_pixels`、`strong_candidate`（自有均值≥0.90）、`strength_basis`；`pim_region_check`（若对先前 TruFor 区域复核，保留 actual-mask/bbox 响应与空间关系）。
- **跨专家候选空间关系**：`evidence_audit.candidates[].spatial_relations` / `candidate_spatial_relations`，字段含 `relation_id`、`spatial_relation`/`relation_type`（containment/weak_overlap/disjoint/overlap 等）、`containment` 方向、`mask_basis=actual_response_mask`、`mask_iou`、`trufor_covered_by_pim`、`pim_covered_by_trufor`、`merged_by_existing_rule`、peer candidate/expert/evidence ID，及 PIM 对先前区域的 `pim_region_check`（actual mask 与 bbox 分开）。
- **前级 MLLM 输出**：原始 `verdict` / `local_manipulation` / `certainty` / `suspicious_regions`、`reasoning`、`report`、`synthesis`（仅 synthesis 作为最终解释；`synthesis_status` 与 `verdict_status` 保留）、`visible_decision_notes`（来自 `investigation_events` 的 model_turn：turn/action/calls/verdict_stated/local_stated/planning_excerpt/reasoning_excerpt）、`evidence_ids_visible_to_prior_mllm`（实际交付给前级的 E-证据 ID）。

### 6.3 未测量/失败/弃权/系统失败与泄露排除
- 状态机（schema 顶层 `measurement_status`）：`measured`（实际 exec + evidence_audit measured + evidence_chain token 三向匹配）、`not_called`（不在 executed_order；**禁止读取该工具任何缓存/证据**，不得填零）、`failed`（调用失败/无有效测量，仅状态不给数值）、`unavailable`（窗口/工具不可用）；`system_failure` 与 `active_abstention` 在前级输出层面分开。本 2000 条 formal 中所有实测调用均成功，示例覆盖 not_called 与 system_failure。
- **允许字段白名单抽取**：仅从 `executed_order`/`evidence_audit`/`evidence_chain`/`verdict`/`investigation_events` 抽取；剔除 `label/ground_truth/dataset/source_id/source_key/base_group/donor_group/sample_id/image_path/trace_path/mask/mask_path/reference/content_class/meta/provenance` 等；`case_id` 由 §15.2 分配全新不透明 ID（如 `dev_000001`），不得复用 sample_id 哈希或文件名；文本中禁止出现绝对/仓库路径与数据集名（示例脚本用递归 deny-list + 数据集名/路径字符串扫描强制校验）；模型输入不读取原图、热图、mask、诊断区域图片路径；诊断图仅留离线审计。

### 6.4 建议 Schema（`final_input_schema.json`）与匿名示例
顶层字段：`schema=phase15_final_input_v1`、`case_id`、`measurement_status`、`experts`（仅 measured 工具）、`cross_expert_candidate_relations`、`evidence_ids_visible_to_prior_mllm`、`prior_mllm_output`、`visible_decision_notes`、`input_policy`。消融视图预定义：structured_only / prior_labels_only / structured_plus_prior_labels / text_joint / full_proposed（对应 §15.4–§15.7）；`system_failure` 样本可保留在记录但 v1 不进入训练。
匿名示例文件：`sft_data/phase15_data_inventory_20270102/anonymized_input_examples.json`（5 个匿名示例，取自现有冻结 G 真实 record/trace，仅作接口格式示意，**不是训练数据、不是开发选样**；全部通过泄露检查）：

{md_table(["case_id","示例类型","前级 verdict/local","measurement_status","TruFor候选","PIM候选","跨专家关系","system_failure"], ex_tbl)}

完整字段定义、每次调用状态语义、示例 JSON 见 `final_input_schema.json` / `anonymized_input_examples.json`。示例 01 为真实/未篡改双工具（PIM未调用），02 为整图生成（三工具、有候选但未采纳），03 为局部篡改（三工具、多候选+多空间关系），04 为主动弃权（仅 TruFor），05 为系统失败（verdict 校验失败、无 synthesis，仅用于说明排除机制）。

## 7. 专家缓存可复用条件与实测

**复用条件（全部满足才允许）**：① 与冻结 Base 完全相同的输入图字节（标准输入 SHA-256 与尺寸一致）；② 专家权重 SHA-256、官方代码/recipe 版本一致（PROBE `c8caa9bad54c…`、TruFor `ac1d90e329a7…` trufor-v1、PIM `ee57e86d542f…` pim-v1）；③ 预处理参数一致（PROBE pad≥336 + 336² 滑窗；TruFor 原图直入；PIM 原图预处理）；④ 阈值/输出语义一致（PROBE 0.5 诊断与五档；TruFor score 0.5/高响应0.5/强候选≥0.75且reliability≥0.60；PIM 高响应0.5/强候选≥0.90）；⑤ 缓存键含原图 SHA+recipe+版式，并有可核验命中记录；无法验证时重算。**只有 B2 实际调用（executed_order）的专家结果可以进入末级 LLM 输入；未调用专家的缓存即使命中也不得投递/读取。**
- 冻结 formal 2000 的专家缓存/测量目录（A_probe 5.8MB、B_trufor 1.45GB、C_pim 358MB；`expert_cache` 当前为空，测量结果留于 `expert_measurements/`）全部对应冻结测试图；**开发池已排除这 2200 张及其同源组，因此正式评测缓存在开发轨迹生成中可复用数为 0**（除非未来仅做测试端末级推理，§15.9 直接复用原冻结证据，不重跑 B2/专家）。
- 历史缓存：`eval260_version_selection_14199_7/expert_measurements` 有 260 样本 × (A/B/C) 记录（PIM/C 记录约1.4MB；B_trufor run_meta 260张；probe_cache 260）；`five_dataset_200_20261208/cache` 有约 200 样本 TruFor/PIM raw maps；但这些图片若进入开发池仍需验证 JPEG 字节/标准化预处理/recipe 完全一致且 B2 实际调用该工具，**本轮未确认任何可复用条目，计 0**；即使按最乐观 260 张全部命中（且全被 B2 请求），也只节省约 0.074 GPU·h（500~5000 档均相同上限），对总成本几乎无影响。
- 实测 G formal 2000 的缓存表现：PROBE 1984/1984 `cached=True`、TruFor 1997/1997 `cached=True`、PIM 389 次显示 `cached=False`（KNOWN_ISSUES KI-14199-7-01 已知 PIM 遥测漏报；实际 G 运行 mean 0.039 s/次、总 15.16s，符合缓存命中/轻量路径，不能按遥测判为全量重算）；`expert_inference_s` 总163s/2000=0.08s/样本。因此 §15.1 对**新开发池默认采用冷启动估算**，并把“全部命中”作为下界敏感性（见第 8 节）。
- 证据图片/缓存磁盘：G 轨迹 evidence 目录（区域裁剪、map 诊断图等）平均 7.19MB/样本（中位6.15，P95 19.42，最大30.44）；B_trufor 测量目录 1.45GB/2000=0.73MB/样本（全量）；C_pim 358MB/2000=0.18MB/样本；A_probe 5.8MB/2000 可忽略。

## 8. 数据规模、GPU 时间与存储成本（500–5000）

### 8.1 实测基线（不是推算）
来源：`sft_data/benchmark2000_formal_14200/deep/G_auto_deep/batch*` 与 `expert_measurements/A_probe、B_trufor、C_pim`；设备为 NVIDIA RTX 4090 49,140 MiB（约48 GiB）。
- 2000 条 attempts：synthesis 完成 1963（有效轨迹率 98.15%，系统失败37=1.85%；主动弃权 Uncertain 83=4.15%）；`label` 全为 null。
- 批处理墙钟（100批 ×20，concurrency=4，vLLM c4）批次 wall 合计 **{m['batch_wall_sum_h']} h**；首条 start→末条 finish 跨 **{m['span_h']} h**（含约 {m['pause_multiplier_span_over_batch_wall']}× 的停顿/恢复系数，来自批次间断/重启）；有效吞吐 **{m['throughput_images_per_hour_batch_wall']} 图/h**，单次尝试有效 GPU 时间 **{m['effective_s_per_attempt']} s**（每记录端到端均值 {m['per_record_end_to_end_mean_s']} s，并发4）。
- 显存：GPU `mem_used_mb_max` 峰值 **{m['gpu_peak_used_gib_max']} GiB**（{m['gpu_peak_used_mib_max']} MiB / 49,140 MiB，峰值余量仅 **{m['gpu_headroom_mib_at_peak']:.0f} MiB**）；各批最大值均值约 {m['gpu_mean_of_batch_max_mib']} MiB；vLLM 配置 `max_model_len=65536,max_num_seqs=4,gpu_memory_utilization=0.78,mm_processor_cache_gb=4.0,enable_prefix_caching=True,batch_invariant=True`。
- 专家调用：PROBE 1984(99.2%)、TruFor 1997(99.85%)、PIM 389(19.45%)，合计 4370 次/2000=2.185 次/样本；冷启动实测专家耗时（A/B/C 各 2000 张、含批次启动均摊）：PROBE **{m['expert_cold_compute_measured_A_B_C']['A_probe']['s_per_image_including_batch_overhead']} s/张**（总349s）、TruFor **{m['expert_cold_compute_measured_A_B_C']['B_trufor']['s_per_image_including_batch_overhead']} s/张**（总1633s）、PIM **{m['expert_cold_compute_measured_A_B_C']['C_pim']['s_per_image_including_batch_overhead']} s/张**（总432s，稳态单张约0.08–0.1s，首张冷启约5s/批）；按 G 调用率加权冷启动专家成本 **{m['expert_cold_s_per_attempt_weighted']} s/尝试**。
- 磁盘（实测 G_auto_deep 4.49GB 含 records.json/jsonl/traces/logs/metrics + 匹配2000个 evidence 目录 14.39GB =18.82GB/2000 ≈ **9.41 MB/尝试**；专家测量 A/B/C 合计1.82GB/2000，按 G 调用率摊约0.75MB/尝试；训练 JSON 从5个匿名示例紧凑编码均值约11.3KB/样本）。当前数据盘 250GiB 已用 {m['disk']['used_pct']}%，**剩余 {m['disk']['free_gib']} GiB**（{m['disk']['free_bytes']/1e9:.1f} GB）；guard 要求始终保留 ≥8GiB。

### 8.2 分档估算表（冷启动为默认；全部为单卡 48GB 串行调度估算，未把专家与 vLLM 并发放进墙钟）
{md_table([
    "目标有效轨迹","需运行尝试(按98.15%)","B2 GPU·h(冷)","专家新增 GPU·h(冷)","合计 GPU·h(冷)","合计 GPU·h(专家缓存全命中)","墙钟(含实测停顿系数×"+str(m['pause_multiplier_span_over_batch_wall'])+")","专家调用 P/T/PIM","B2轨迹/records GB","evidence图 GB","专家缓存 GB","训练JSON GB","磁盘合计 GB","小LLM 5折LoRA估算 GPU·h"
], cost_tbl)}

说明：
- **GPU 小时**：B2 冷启动与缓存命中场景的 B2 GPU 时间相同（缓存只省专家）；冷启动合计比全命中仅多 **0.15 / 0.29 / 0.58 / 0.87 / 1.46 GPU·h**（500→5000）。所有档均基于冻结 G 实测 38.75s/尝试与专家实测耗时线性外推；未计失败重试的额外专家/人工干预（已用98.15%计入尝试数）。
- **墙钟时间**：连续批处理单卡墙钟≈合计 GPU·h；若复现历史约 {m['pause_multiplier_span_over_batch_wall']}× 的批次间断/重启系数，则 500≈8.3h、1000≈16.7h、2000≈33.4h、3000≈50.0h、5000≈83.4h。若 GPU 与专家不能并发（当前 vLLM 峰值几乎占满显存，推荐按串行/分批校验），墙钟取串行合计；若未来验证可并发专家可缩短但显存风险高。
- **缓存命中场景**：新原始池默认可复用已验证缓存=0；260 条历史 eval260 缓存上限仅在完全验证后可带来 ≤0.074 GPU·h 节省（表中未扣除）。若开发池复用已有标准化历史样本并核验，应逐样本记 `cache_hit` 依据；不可读取未调用专家缓存。
- **显存**：B2 峰值 {m['gpu_peak_used_gib_max']} GiB / 48 GiB（余量47.9 MiB）——**48G 够 B2 单服务运行但没有余量，冷启动专家与 vLLM 同时常驻有 OOM 风险**；建议 §15.3 首批小规模验证冷启动专家调用方式（专家与 vLLM 串行/降 gpu_memory_utilization 的兼容性需单独验证，不改冻结输出语义），或分批停止/重启服务；更多样本不增加单样本峰值显存。小型 LLM 训练/推理与 B2 分阶段串行，不并发占卡。
- **磁盘**：500 5.2GB、1000 10.4GB、2000 20.8GB、3000 31.2GB、5000 **52.0GB**（含 B2 artifacts/evidence/专家缓存/训练JSON，未含小 LLM checkpoint/工作副本约5–30GB，也未含输入标准化图~0.1GB/1000）。当前空闲47.5GiB≈51.0GB：**500/1000/2000/3000 可容纳**（3000 后剩约20GiB）；**5000 会放满且不足guard，必须扩容或裁剪证据图/只保留records.jsonl与必要maps**。建议：若确定推进到5000，将数据盘扩容 **+70~100GiB（当前250GiB→320~350GiB，或至少保证可用≥100GiB）**；若先做2000，可暂不扩容但需留≥8GiB guard。
- **后续小型 LLM 微调/CV 初步需求（全部为推算，尚未运行 §15.5/15.6 验收）**：
  - 首选非 Thinking Qwen3-1.7B LoRA（r16/32, bf16, 序列长度≤2048, 梯度检查点）：估计训练显存 **8–16GiB**、5折×3 epochs、平均1536 tokens/样本、1k–2k tokens/s 下单卡 GPU **1.3–2.6h（500）→12.8–25.6h（5000）**；全参微调估计24–36GiB（需在§15.5实测）；0.6B fallback 约减半；4B LoRA估计14–24GiB，4B全参很可能超过48GB不合适。
  - 低成本 sklearn 逻辑回归/XGBoost/MLP：N≤5000 CPU 估计合计 **<0.5h**（不含特征工程）；小 LLM 推理2000测试样本预计数十分钟量级（结构化输入实测将决定截断/长度）；B2 测试阶段§15.9直接复用原冻结证据，不新增 B2/专家 GPU，只需末级 LLM 推理。

### 8.3 各档推荐数据来源、R/G/T/E 分布与缺口
（仅为容量/预算规划，不正式选样；实际抽样由 §15.2 决定。分布按有效轨迹目标 N，已考虑类不平衡与 E/来源组上限；T/E 均为联合类别 Fake/Tampered，但 T/E 真值分组保留。）

{md_table(["目标N","建议 R/G/T/E 行数","推荐优先来源池","可用量与缺口"], rec_rows)}

- 结构可用上限（排除冻结同源与精确重复）：R 27,291 / G 23,828 / T 66,656 / E 2,968（全局精确唯一）；其中 E 独立来源组仅790；5000 档的 E500 可落在≤790独立组内（每源至多一张 E 可满足独立来源，若多取同源需同折）。其余 R/G/T 远大于5000需求；**真正的主要缺口不是图像总量，而是：(1) E 来源数量有限且 FakeFlickr/EditBench 许可未核实；(2) 人脸 R 仅875、文档 R 仅2,935 且 DocTamper/OpenForensics 无同域 R；(3) 12 个数据集本地许可未核实；(4) 全池感知近重复尚未穷举。**

## 9. 主要风险与限制
1. **许可**：12 个数据集 83,537 行（含全部 E、DocTamper、OpenForensics、FakeFlickr、FFHQ-FM、GenImage、WildRF、IMD2020、CASIA 等）本地无明确许可文件；在这些数据集入池前必须补齐上游条款/负责人确认，否则可训练量将从 38,661 行（documented research）+618（CoCoGlide逐图审核）缩水，尤其 E 将变为 0。
2. **近重复**：全量精确重复已按 SHA-256 验证；同源变体按组件合并；感知近重复（OpenForensics 序列帧、AIForge 模板、重编码近邻等）尚未全池穷举，结构上界可能进一步下降；§15.2 必须对候选池运行 `phase15_near_dup_audit.py` 并与冻结/彼此隔离。
3. **Columbia 严格同源隔离**使 T 清零、仅余69张 R；若需 Columbia T 须显式接受共享 auth-tile 的同一来源风险或放弃。
4. **AIGI-Bench / Synthbuster / OpenForensics** 剩余量很小或标签单一（AIGI 13、Synth R867/G7、OpenForensics R0/T7199）；不能承担主分布。
5. **缓存**：formal 2000 专家缓存属于冻结测试不可用于开发池；历史缓存仅 eval260(260样本)等小规模且需字节/recipe验证；PIM 缓存遥测存在已知漏报，复用必须按内容哈希/输出语义核验；未调用专家严格禁止读缓存。
6. **显存**：B2 峰值47.94GiB 距48GiB设备仅约48MiB，冷专家并发存在 OOM 风险；必须先做小规模冷启动验收，不修改冻结推理语义。
7. **磁盘**：当前剩余47.5GiB，5000 全档案约52.0GB 不足；需扩至可用≥100GiB或裁剪冗余 records/metrics/证据图片后再评估。
8. **接口/泄露**：旧 G trace 的 `ground_truth=null` 且有可见决策文本含图像视觉描述；schema 只保留白名单字段并禁止数据集/路径/真值；最终 LLM 不读取原图/mask/热图；训练-验证按来源组件分组，不能随机按行切分。

## 10. 对七个重点问题的回答
1. **排除冻结测试集后实际有多少独立图片可用于训练？**
   排除 formal2000+reserve200 的来源组与精确重复后：结构上剩余 **123,916 行 → 全局精确去重独立图像 120,743 张（R27,291/G23,828/T66,656/E2,968）→ 全局独立来源组件 104,806 组**；其中 MNW 1,100 行（R100/G1,000）为许可禁用训练，扣除后 119,643 张；本地有明确研究/非商业/学术许可的仅 **38,661行/38,608独立图**（6个数据集），CoCoGlide 618行需逐图审，其余 81,398独立图许可未核实。感知近重复全扫未做，120,743 是结构+精确重复上界，§15.2 还需扣除感知近重复。
2. **哪些数据集最值得优先采用？**
   按“可核验许可+质量/量级”优先级：
   - **第一梯队（优先）**：AutoSplice（R2,273/T3,621，2,273组，学术非商业明确，1710 mask共享）、AIForge-Doc-v2（R2,935/T2,935，2,904组，CC BY-NC-SA明确，精确像素mask；文档主力）、Chameleon（R14,766/G11,057，学术用途明确，整图G/R大池；注意与GenImage 1000张real完全重合已隔离/合并）、Korus（R66/T66，教育研究明确，3level mask，小而干净）、COVERAGE（R34/T34，非商业研究明确，exact mask，小而干净）。
   - **第二梯队（先确认许可/核对来源组）**：FakeFlickr（剩余726源7,260行，是唯一有规模的E来源，request mask共享；许可未核实、每源10行强相关，须按源分组）、GenImage（R981/G7,972，许可未核实；Real与Chameleon重叠已处理）、FFHQ-FM-GAN/Diffusion（R875/T745人脸+精确像素mask，须确认FFHQ/FFHQ-FM条款）、AIForge已在一梯；WildRF（R2,671/G2,638行但精确去重后R/G独立图4,891，许可未核实，社交域；跨split重复多）。
   - **第三梯队（补齐/专项）**：IMD2020（R268/T1,253，掩码2010→剩余1253，license未核实）、CASIA（R704/T799，license未核实）、DocTamper（T49,962/Mask精确但无R，license未核实；仅作文档T扩展并须与AIForge/外部文档R配对）、OpenForensics（T7,199但R=0，polygon非像素mask，license未核实，仅人脸专项）、CoCoGlide（R309/T309，逐图许可审核）、Synthbuster（R867/G7，RAISE非商业条款，G剩极少）、AIGI-Bench（剩13，不优先）、Columbia（仅R69，无T）、MNW（仅评测禁止训练）。
3. **是否能支持5000张高质量开发样本？**
   **结构上可以**（120,743精确去重独立图、104,806来源组件，远大于5,000；R/G/T可从容满足5,000档 R1700/G1200/T1600/E500）。但“高质量可训练”仍有三项前提：① 每源去重/分组后选样并做感知近重复过滤；② 12个高价值数据集许可落实——尤其 E 全部集中在 FakeFlickr/EditBench（许可未核实），若这两个不能训练则 E 最大为0、无法覆盖生成底图局部编辑；③ 当前47.5GiB空闲磁盘装不下5000全档案（约52GB+checkpoint），需扩容或裁剪证据产物；同时需接受约56.3 GPU·h冷启动（含停顿约83h）。因此推荐**先做500–2000验证闭环，再扩到5000**。
4. **重新生成这些深判轨迹分别需要多长时间？**
   按实测 38.75s/尝试、有效轨迹率98.15%、冷专家加权1.03s/尝试：500≈**5.6 GPU·h**（连续5.6h，历史停顿系数下约8.3h）；1000≈**11.3 GPU·h**（约16.7h）；2000≈**22.5 GPU·h**（约33.4h）；3000≈**33.8 GPU·h**（约50.0h）；5000≈**56.3 GPU·h**（约83.4h）。其中专家冷启动仅占0.15/0.29/0.58/0.87/1.46 GPU·h；缓存全命中只省这部分。另需小 LLM 5折CV估算1.3–25.6 GPU·h（N=500→5000，粗估，待§15.5实测）。
5. **当前48G显存和数据盘是否足够？**
   - **显存**：B2 实测峰值 **47.94 GiB / 48 GiB（49,140 MiB）**，可运行但仅余约48MiB，没有并发余量；冷启动专家若与 vLLM 同时加载有 OOM 风险，需先小批验证串行/显存配置。小型1.7B LoRA训练（估8–16GiB）和推理可在B2停止后单独使用48GB；4B全参不适合48GB。**够但不宽裕，不能同时跑专家+大模型+训练。**
   - **数据盘**：剩余 **47.5 GiB**（81%已用），500/1000/2000/3000 全档案分别约5.2/10.4/20.8/31.2GB，可放下（≥8GiB guard，但3000余量约20GB）；**5000全档案约52GB会超出当前空闲**，加上清理/checkpoint/输入缓存更紧。建议若推进到5000，将数据盘扩容 **+70~100GiB（总容量约320~350GiB，或保证可用≥100GiB）**；只做2000档可暂不扩容。
6. **推荐第一轮使用多少张，如何划分交叉验证？**
   推荐**第一轮500张有效轨迹**（需运行约510次，按状态失败率2%预留；候选目标 R180/G110/T160/E50，约36/22/32/10%；从第一梯队 AutoSplice/AIForge/GenImage/FFHQ-FM-GAN/FakeFlickr(E，许可确认后)/Korus+COVERAGE 抽样；DocTamper/OpenForensics暂缓）。**分层分组五折**：先按来源组件（同一 base/编辑变体/同源重复/同源页面/跨子集同FFHQ/Chameleon-GenImage重复等）作为一个 group，禁止跨折；在 group 层按 R/G/T/E、数据集、内容域分层，固定 seed，5折尽量近似数量（每折约100验证：R36/G22/T32/E10）；每次4折训练、1折验证；归一化/早停/阈值只用训练折，训练折内再分组留出早停集；先跑冻结B2/简单消歧/逻辑回归/XGBoost/MLP对照，再评估小LLM；若必须固定留出，应与5折结果分开标注。首批完成后按收益决定扩到1000/2000。
7. **下一阶段需要新增哪些数据处理和接口代码？**
   ① **§15.2 选取/隔离/许可脚本**：基于本轮 source-component 库（结构性组+精确重复+感知近重复）输出候选清单、冻结交集核销、许可台账/逐图许可（CoCoGlide/Flickr）、分层分组5折折号、每档预算与抽样权重、人工审核工作台；② **原始图标准化与匿名化**：复现冻结预处理（长边≤2048、像素≤2,359,136、JPEG-q95 subsampling=2、EXIF/缩放/mask最近邻），生成开发 inputs 与离线 truth 分离清单，泄漏测试（输入无 dataset/truth/path/source）；③ **冻结 B2 原始轨迹运行适配器**：用冻结 `ff2f5370` 从原图重新跑 full B2（vLLM c4 + real experts），分批调度/断点续跑/失败与系统失败单列；专家缓存管理器按“图像SHA+recipe+权重+预处理+输出语义”校验、只对实际调用工具写入/读取、记录命中依据（修/核对 PIM 遥测）；④ **最终 LLM 输入抽取器**：实现 schema `phase15_final_input_v1` 的白名单抽取、状态机（measured/not_called/failed/unavailable/system_failure/active_abstention）、匿名 case_id、递归泄露校验与单元测试（基于本轮 `phase15_build_schema_examples.py` 扩展）；⑤ **训练数据构建与评估代码**：JSONL/tokenizer/截断策略、联合三类标签映射（R→0/G→1/T,E→2）、分组5折与嵌套早停、逻辑回归/XGBoost/MLP基线、Qwen3-1.7B/0.6B/4B LoRA SFT（普通CE→代价敏感）、三联合概率解码与输出协议、逐图/逐折预测与配对统计、资源/失败记账；⑥ **§15.9/15.10 评测与复现**：冻结末级后复用原冻结G证据只跑末级，输出2000端到端/前级成功1963双分母、配对McNemar/bootstrap、改判挽回/恶化表、原始记录与工作台增量；⑦ **配置/权限/审计**：固定代码提交、提示模板哈希、权重/环境指纹、运行预算与GPU审批闸门（§3.2）。

## 11. 交付物与验证
- 文档：本文件 `docs/development/PHASE15_DATA_INVENTORY.md`。
- 数据表（`sft_data/phase15_data_inventory_20270102/`）：`dataset_inventory.csv/json`（20个标注数据集逐项原始与隔离后量）、`summary.json`、`frozen_exclusion_audit.csv/json`、`exact_duplicate_groups.json`、`inventory_raw.json`、`domain_availability.csv/json`、`license_availability.csv/json`、`historical_usage.csv/json`、`unlabeled_and_restricted_assets.csv/json`、`g_cost_baseline_measured.json`、`cost_estimates_500_5000.csv/json`、`final_input_schema.json`、`anonymized_input_examples.json`、`near_dup_pilot.json`。
- 脚本：`scripts/phase15_inventory_common.py`（原始盘点+来源组/精确重复/冻结隔离，支持 `--reuse` 复用 checkpoint）、`scripts/phase15_build_summary.py`、`scripts/phase15_near_dup_audit.py`（dHash/aHash 近重复筛选工具）、`scripts/phase15_build_schema_examples.py`、`scripts/phase15_cost_model.py`、`scripts/test_phase15_inventory.py`。
- 验证：7/7 单元测试通过；2200 条冻结样本映射无遗漏；精确重复全部 CRC32+size→SHA-256 复核；示例泄露扫描（禁键/数据集名/路径）通过；未运行任何模型/专家/GPU；未修改 Base/运行时/数据。

## 12. 边界与停止点
本轮完成 §15.1 只读盘点、离线分析、schema/匿名示例、成本估算和文档/脚本；**未正式选样、未运行 B2/专家、未训练、未修改冻结 Base ff2f5370 或 main a6138164/A–J 历史结果**。下一步等待审核 §15.1 盘点结果及许可/扩容决策；获准后再进入 §15.2 建立独立开发池。
"""
    DOC.write_text(doc, encoding="utf-8")
    print(json.dumps({"doc": str(DOC), "chars": len(doc)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
