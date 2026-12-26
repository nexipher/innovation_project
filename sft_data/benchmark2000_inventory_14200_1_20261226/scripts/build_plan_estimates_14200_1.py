#!/usr/bin/env python3
"""§14.200.1 quota feasibility, missing-data actions, storage & content/era summary."""
from __future__ import annotations

import csv
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/benchmark2000_inventory_14200_1_20261226"
DS = ROOT / "dataset"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")


def J(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def jwrite(name, obj):
    (EXP / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")


def du_mb(p):
    p = Path(p)
    if not p.exists():
        return 0.0
    import subprocess
    return float(subprocess.check_output(["du", "-sm", str(p)], text=True).split()[0])


def main():
    inv = J(EXP / "inventory.json")
    iso = J(EXP / "isolation_summary.json")
    rows = inv["rows"]
    by = {r["dataset_id"]: r for r in rows}

    # ------------------------------------------------------------------
    # Quota feasibility (recommended allocation)
    # target_* = proposed split of original source/bucket quota;
    # recommended_* = actual planned counts using local inventory/substitutes.
    # Substitute rows have target=0 and fill gaps; totals stay exact.
    # ------------------------------------------------------------------
    qrows = []

    def q(module, bucket, target_total, targetR, targetG, targetT, targetE,
          recR, recG, recT, recE, status, action, detail="", raw_gap=None,
          isolated_total=None):
        rec_total = recR + recG + recT + recE
        gap = max(0, target_total - rec_total) if target_total else 0
        if raw_gap is None:
            raw_gap = gap
        qrows.append({
            "module": module, "source_bucket": bucket,
            "target_total": target_total,
            "target_R": targetR, "target_G": targetG,
            "target_T": targetT, "target_E": targetE,
            "recommended_R": recR, "recommended_G": recG,
            "recommended_T": recT, "recommended_E": recE,
            "recommended_total": rec_total,
            "gap_in_row_after_recommendation": gap,
            "raw_inventory_gap_before_substitute": raw_gap,
            "isolated_available_images_estimate": (
                isolated_total if isolated_total is not None else ""),
            "status": status, "suggested_action": action,
            "substitute_or_source_detail": detail,
        })

    # Module 1: whole-generation 400 (R200/G200)
    q("M1_whole_generation_400", "GenImage", 80, 40, 40, 0, 0,
      19, 28, 0, 0, "strict_isolated_short",
      "严格隔离（排除直接历史使用1198 + SFT训练划分8529）后仅剩47（19R+28G）；缺33，见替补行。若用户确认可使用旧split no_known_use 8024（其中含大量未直接使用的train/test源），可放宽，但需声明SFT划分风险。",
      "raw inventory 9000=8000fake+1000Real; direct overlap1198; SFT train partition8529; strict remaining47; full old partition exclusion 0; no_known_use8024",
      raw_gap=33, isolated_total=47)
    q("M1_whole_generation_400", "substitute_unseen_whole", 0, 0, 0, 0, 0,
      21, 12, 0, 0, "substitute_for_GenImage_gap",
      "用未见来源补足GenImage缺口33：21R来自WildRF（未见历史）、12G来自Chameleon（未见历史，source-id与主桶不重复）",
      "WildRF real 21; Chameleon fake 12; total33; all unseen datasets",
      raw_gap=0, isolated_total="large")
    q("M1_whole_generation_400", "Synthbuster", 80, 40, 40, 0, 0,
      40, 40, 0, 0, "feasible",
      "40G之一来自63候选（9生成器，每类约4-5张）；40R取自RAISE-1k（避开12个与Korus重叠stem）",
      "63 fake all paired with RAISE real; 1000 real; korus overlap12 stems", isolated_total=1063)
    q("M1_whole_generation_400", "Chameleon", 80, 40, 40, 0, 0,
      40, 40, 0, 0, "feasible",
      "40R+40G，从26033未使用图像中按内容预览平衡选择；无mask/无内容标签",
      "14863R+11170G; unseen historically", isolated_total=26033)
    q("M1_whole_generation_400", "AIGI-Bench", 80, 40, 40, 0, 0,
      40, 40, 0, 0, "feasible_near_capacity",
      "本地仅56R+56G（4生成器x14对）；40R+40G可满足，G余量16",
      "GLIDE/FLUX1-dev/DALLE-3/Midjourney; 4 local zips; unseen historically",
      isolated_total=112)
    q("M1_whole_generation_400", "WildRF/SynthWildX", 80, 40, 40, 0, 0,
      40, 40, 0, 0, "feasible_WildRF_only",
      "WildRF alone满足80（R40+G40；另替补行用WildRF 21R用于GenImage缺口）；SynthWildX未本地，影响小（可选D类补）",
      "WildRF full 5613 (R2806/G2807); test_only 2503 duplicate; no SynthWildX",
      isolated_total=5613)

    # Module 2: local tampering 600 (R250/T350)
    q("M2_local_tamper_600", "Columbia", 60, 31, 0, 29, 0,
      31, 0, 29, 0, "feasible_with_mask_caveat",
      "31R+29T从不同文件名/避免spliced与auth同源风险；使用edgemask仅作弱区域/边界mask，不当作精确二值mask",
      "auth183 used35 rem148; splc180 used35 rem145; 85% indoor; edgemask JPEG 4-color",
      isolated_total=293)
    q("M2_local_tamper_600", "CASIA-v1plus", 80, 30, 0, 50, 0,
      0, 0, 0, 0, "missing",
      "本地缺失；官方站不可用，需D类手动/授权获取（见missing_datasets.csv）；或用替补行180中的60R+120T替代",
      "CASIA v1/v2; third-party masks; target80 gap80", raw_gap=80, isolated_total=0)
    q("M2_local_tamper_600", "COVERAGE", 60, 25, 0, 35, 0,
      25, 0, 35, 0, "feasible",
      "从70个未用base中各选不同base的25R+35T（60个不同base<=70）；每对3种mask",
      "100 pairs used30 rem70; copy/paste/forged mask", isolated_total=140)
    q("M2_local_tamper_600", "DSO-1", 60, 20, 0, 40, 0,
      0, 0, 0, 0, "missing",
      "本地缺失，需D类（无独立官网，HiFi-IFDL/聚合包）；或以替补行替代",
      "DSO-1 100 fake/100 real+GT; target60 gap60", raw_gap=60, isolated_total=0)
    q("M2_local_tamper_600", "Korus", 60, 30, 0, 30, 0,
      30, 0, 30, 0, "feasible",
      "从220 pair中取60个不同base（30R+30T）；4相机各约15；验证SHA256；注意12个RAISE与Synthbuster重叠",
      "220 pristine/tampered/GT 3-level PNG; 1920x1080; unseen", isolated_total=440)
    q("M2_local_tamper_600", "IMD2020", 80, 45, 0, 35, 0,
      45, 0, 35, 0, "feasible",
      "414原始底图中选80个不同folder（45R+35T），避免同folder多edit共享底图；2010 mask像素级",
      "414 orig +2010 edits/masks; unseen; real web tampered", isolated_total=2424)
    q("M2_local_tamper_600", "CoCoGlide", 80, 50, 0, 30, 0,
      50, 0, 30, 0, "feasible",
      "512 complete pairs中选80个不同COCO id（50R+30T）；mask像素级；内容类别来自COCO文件名",
      "512 pairs; COCO val2017 base; GLIDE inpaint; unseen", isolated_total=1024)
    q("M2_local_tamper_600", "OpenForensics", 80, 9, 0, 71, 0,
      9, 0, 71, 0, "feasible_adjusted_split",
      "原配额若按R/T比例需~33R但Val仅9张Real-only；调整为9R+71T（保留80）；T从7281未用fake图选，polygon mask需栅格化",
      "7308 images:7299 fake+9 Real-only; 15345 face polygons; rem T7281/R9",
      isolated_total=7308)
    q("M2_local_tamper_600", "NIST16", 40, 10, 0, 30, 0,
      0, 0, 0, 0, "missing",
      "本地缺失，NIST OpenMFC注册/许可获取（D类）；或以替补行替代；高分辨率mask",
      "NC2016 ~560 fake+564 real; target40 gap40", raw_gap=40, isolated_total=0)
    q("M2_local_tamper_600", "substitute_local_unseen", 0, 0, 0, 0, 0,
      60, 0, 120, 0, "substitute_for_missing_CASIA_DSO_NIST",
      "用未见本地数据补缺180：IMD2020 +40R+20T（新增60 base）、CoCoGlide +20R+40T（新增60 base）、Korus +60T（新增60 base），均与主桶及彼此base不重复；替补后仍满足R250/T350",
      "IMD total used140/414 bases; CoCo total used140/512; Korus total used120/220",
      raw_gap=0, isolated_total="large")

    # Module 3: cross-domain 1000 (R350/G200/T300/E150); recommended baseline unseen=400
    q("M3_cross_domain_1000", "FakeFlickr", 150, 30, 40, 30, 50,
      30, 40, 30, 50, "feasible",
      "915未用source groups：bucket内R30/G40/T30/E50；E专项另用40个不同FakeFlickr source groups（合计源使用190，E共90，全部不同source_id）；T/E使用pixel mask；G/T/E按base/editor均衡",
      "1000 groups used85 rem915; 6 variants/base; mask shared2 editors; 6000 rows verified",
      isolated_total=915)
    q("M3_cross_domain_1000", "AutoSplice/TGIF", 150, 60, 0, 90, 0,
      20, 0, 30, 0, "adjusted_down_for_unseen",
      "推荐配额由150降至50（R20+T30）：AutoSplice未用base193（146 forged）可支持；全部AutoSplice base位于历史SFT候选池/dev/eval，若严格把全部candidate val也计为保留仅1 base；释放100用于未见来源扩展行（见下）；TGIF本地缺失（C类）",
      "AutoSplice rem after direct+train=193 (146 forged); full candidate+val rem=1; TGIF missing",
      raw_gap=0, isolated_total=193)
    q("M3_cross_domain_1000", "TGIF2等", 100, 0, 100, 0, 0,
      0, 0, 0, 0, "missing_substituted",
      "TGIF2本地缺失（C类public GitHub，271k fake COCO/FLUX等）；不下载时由下一行未见来源G100替补；若下载可替换替补并增加text-guided inpainting多样性",
      "missing; raw gap100 G; public repo github.com/IDLabMedia/tgif-dataset",
      raw_gap=100, isolated_total=0)
    q("M3_cross_domain_1000", "substitute_TGIF2_unseen_G", 0, 0, 0, 0, 0,
      0, 100, 0, 0, "substitute_for_TGIF2",
      "未见来源G100：Chameleon50 + WildRF30 + Synthbuster10 + AIGI10（与各自标准模块source-id不重复）；均历史未使用数据集；注意AIGI/Synthbuster G容量紧张(分别余6/13)",
      "Chameleon pool11170G; WildRF2807G; Synthbuster63G(std40+10=50); AIGI56G(std40+10=50)",
      raw_gap=0, isolated_total="large")
    q("M3_cross_domain_1000", "E专项(生成底图再编辑)", 100, 0, 0, 0, 100,
      0, 0, 0, 100, "feasible_partial_EditBench+FakeFlickr",
      "EditBench isolated仅60 source pairs（原120，历史用60）→取60 E；另40 E取FakeFlickr不同source groups（补足100）；总E=专项100+FakeFlickr bucket E50=150，E来源分EditBench60(Imagen Editor)+FakeFlickr90(flux_fill/sdxl_inpaint x flux/SD bases)，多来源多编辑器；EditBench另60对可作G reference候选但本方案不在G用",
      "EditBench rem60 pairs; FakeFlickr E 4x915; E total150; no single source/editor concentration",
      isolated_total=60 + 3660)
    q("M3_cross_domain_1000", "人脸专项", 150, 60, 0, 90, 0,
      60, 0, 90, 0, "feasible",
      "R60取FFHQ-FM-GAN pristine（未用id）；T90取FFHQ-FM-GAN50+Diffusion20+OpenForensics20（均未用且FFHQ id跨variants去重）；OpenForensics polygon栅格化；FFHQ GAN/Diffusion共享354源id需去重",
      "FFHQ-GAN rem T637/R735; Diff rem T188/R188; OpenForensics rem T7281/R9; shared FFHQ ids354",
      isolated_total=1372 + 376 + 7290)
    q("M3_cross_domain_1000", "文档专项", 150, 60, 0, 90, 0,
      60, 0, 90, 0, "feasible",
      "R60=AIForge authentic + T60=AIForge forged（不同page_group，共120/3048）；T30=DocTamper Testing/SCD像素mask（不同id）；文档R/T充足，注意CORD不纳入计分",
      "AIForge rem3048 pairs; DocTamper rem49982; masks像素级; CORD86 observation",
      isolated_total=3048 + 49982)
    q("M3_cross_domain_1000", "网络传播与后处理", 100, 40, 60, 0, 0,
      40, 60, 0, 0, "feasible_unseen",
      "全部来自WildRF（未使用数据集）：test facebook/reddit/twitter原生社交传播图R40+G60；保持原生压缩/截图，不派生新后处理图；避开train/val/test重复源",
      "WildRF test 2503 (R1251/G1252)+train/val; unseen; native social media",
      isolated_total=5613)
    q("M3_cross_domain_1000", "困难真实对照", 100, 100, 0, 0, 0,
      100, 0, 0, 0, "feasible_unseen_mix",
      "从未使用数据集真实图中选base不重复100R：Korus20+IMD20+CoCoGlide20+Synthbuster(RAISE)20+WildRF10+Chameleon10；含相机原生/社交/票据场景/自然图，具体困难类型(低照度/水印/反光等)需内容预览复核，当前库存无统一困难标签",
      "all unseen datasets; base-disjoint with standard/cross allocations; difficulty label unverified",
      isolated_total="large")
    q("M3_cross_domain_1000", "未见来源跨域扩展(替补AutoSplice缩减)", 0, 0, 0, 0, 0,
      40, 0, 60, 0, "substitute_unseen_for_unseen_quota",
      "补足跨域未见来源400目标中的100：R40来自Chameleon20+WildRF10+Synthbuster10；T60来自CoCoGlide30+Korus30（base不重复）；来源仍全部未见数据集。若AutoSplice保持150，则跨域完全未见仅300，不满足≥400；故建议缩减AutoSplice至50并用本行替补",
      "unseen R/T capacity large; base-disjoint; achieves exactly 400 unseen in cross-domain",
      raw_gap=0, isolated_total="large")

    # module summary rows
    def total_rows(prefix):
        rs = [r for r in qrows if r["module"] == prefix]
        return {k: sum(r[k] for r in rs) for k in (
            "target_total", "target_R", "target_G", "target_T", "target_E",
            "recommended_R", "recommended_G", "recommended_T", "recommended_E",
            "recommended_total")}

    summary_map = [
        ("M1_whole_generation_400", "SUMMARY_M1", 400, 200, 200, 0, 0,
         "whole_generation_module"),
        ("M2_local_tamper_600", "SUMMARY_M2", 600, 250, 0, 350, 0,
         "local_tamper_module"),
        ("M3_cross_domain_1000", "SUMMARY_M3", 1000, 350, 200, 300, 150,
         "cross_domain_module"),
    ]
    summaries = []
    for mod, name, tt, tr, tg, tt2, te, status in summary_map:
        t = total_rows(mod)
        assert t["recommended_total"] == t["target_total"], (mod, t)
        assert (t["recommended_R"], t["recommended_G"], t["recommended_T"], t["recommended_E"]) == (tr, tg, tt2, te), (mod, t)
        summaries.append({
            "module": name,
            "target_total": t["target_total"],
            "target_R/G/T/E": [tr, tg, tt2, te],
            "recommended_total": t["recommended_total"],
            "recommended_R/G/T/E": [t["recommended_R"], t["recommended_G"], t["recommended_T"], t["recommended_E"]],
            "raw_inventory_gaps_before_substitutes": {
                "M1": 33, "M2": 180, "M3": 100}.get(mod.split("_")[0], 0),
            "residual_gap_after_recommended_substitutes": 0,
            "status": "FEASIBLE_WITH_SUBSTITUTES; strict-only gaps listed",
        })
    # overall summary
    overall = {
        "target_total": sum(s["target_total"] for s in summaries),
        "target_R/G/T/E": [sum(s["target_R/G/T/E"][i] for s in summaries) for i in range(4)],
        "recommended_total": sum(s["recommended_total"] for s in summaries),
        "recommended_R/G/T/E": [sum(s["recommended_R/G/T/E"][i] for s in summaries) for i in range(4)],
        "raw_inventory_gaps": 33 + 180 + 100,
        "residual_gap_after_substitutes": 0,
        "unseen_datasets_used_in_total_plan": ["Chameleon", "WildRF", "Synthbuster", "AIGI-Bench", "CoCoGlide", "Korus", "IMD2020"],
        "completely_unseen_cross_domain": 400,
        "note": "Recommended baseline reaches cross-domain completely-unseen=400 by trimming AutoSplice/TGIF 150->50 + unseen extension100 and substituting TGIF2 100; FakeFlickr quota150 plus 40 extra E in E专项 => source usage190 (all E except bucket R/G/T); no double counting rows.",
    }
    # optional path to 500 unseen
    optional500 = {
        "description": "To reach争取500 completely unseen in cross-domain: additionally trim FakeFlickr main bucket non-E R30/G40/T30 (=100) and move them into the unseen extension row (e.g Chameleon/WildRF/Synthbuster/AIGI G/R + CoCoGlide/Korus T); FakeFlickr remains E90 (bucket E50 + E专项40) and E total stays150. Totals remain 1000/R350/G200/T300/E150.",
        "additional_unseen_sources": "Chameleon/WildRF/Synthbuster/AIGI/CoCoGlide/Korus/IMD (all base-disjoint; capacities sufficient)",
        "impact": "Loses some FakeFlickr R/G/T variants (source still used for E90); increases unseen share to500; E unaffected; cross content still covered by MNW/Chameleon/WildRF/FakeFlickr E; recommend if user prioritizes unseen≥500 over FakeFlickr R/G/T coverage.",
    }

    with open(EXP / "quota_feasibility.csv", "w", newline="", encoding="utf-8") as fh:
        fields = list(qrows[0].keys())
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(qrows)
    with open(EXP / "quota_summary.csv", "w", newline="", encoding="utf-8") as fh:
        fields = ["module", "target_total", "target_R", "target_G", "target_T",
                  "target_E", "recommended_total", "recommended_R",
                  "recommended_G", "recommended_T", "recommended_E", "status"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for s in summaries:
            w.writerow({"module": s["module"], "target_total": s["target_total"],
                        "target_R": s["target_R/G/T/E"][0], "target_G": s["target_R/G/T/E"][1],
                        "target_T": s["target_R/G/T/E"][2], "target_E": s["target_R/G/T/E"][3],
                        "recommended_total": s["recommended_total"],
                        "recommended_R": s["recommended_R/G/T/E"][0],
                        "recommended_G": s["recommended_R/G/T/E"][1],
                        "recommended_T": s["recommended_R/G/T/E"][2],
                        "recommended_E": s["recommended_R/G/T/E"][3],
                        "status": s["status"]})
    jwrite("quota_feasibility.json", {
        "schema": "benchmark2000_quota_feasibility_14200_1/1",
        "created_at": NOW,
        "rows": qrows, "module_summaries": summaries,
        "overall": overall, "optional_500_unseen": optional500,
        "assumptions": [
            "Target source quotas interpreted as total image slots including R and T where paired; per-source R/G/T/E split is a recommendation (not fixed by user), chosen to meet R800/G400/T650/E150 and availability.",
            "Strict isolation excludes direct historical eval/dev/SFT manifest uses and SFT train partition; relaxed no_known_use counts reported separately; user must confirm whether old SFT split partition is considered contaminated.",
            "Substitution rows preserve module totals and R/G/T/E targets; absent CASIA/DSO-1/NIST16/TGIF2 identified separately in missing_datasets.csv.",
            "All counts are offline estimates; final selection/content verification deferred to §14.200.2.",
        ],
    })

    # ------------------------------------------------------------------
    # Missing / acquisition table A-E
    # ------------------------------------------------------------------
    miss = []

    def m(cls, name, status, url, size, gap, sub, impact, action, notes=""):
        miss.append({
            "class": cls, "dataset_or_package": name, "current_status": status,
            "official_or_reference_url": url, "estimated_size": size,
            "needed_gap_or_use": gap, "existing_substitute": sub,
            "substitute_impact": impact, "recommended_action": action,
            "notes": notes,
        })

    # A ready direct
    for nm, note in [
        ("AutoSplice", "raw+masks+captions extracted; base/shared variants; no unpack needed"),
        ("COVERAGE", "100 pairs +300 masks +4 MAT extracted"),
        ("Columbia", "raw TIFF + edgemask extracted; tar.bz2 duplicates"),
        ("CoCoGlide", "512 PNG real/fake/mask pairs extracted; zip duplicate"),
        ("GenImage + Real", "GenImage_Test PNG + Real JPG + q95 extracted (q95 derived duplicate)"),
        ("MNW", "1000 fake +100 DIV2K real extracted + q95 inputs"),
        ("EditBench-generated", "120 pairs raw PNG+q95+mask extracted (dev20+holdout100; raw outside git)"),
    ]:
        m("A", nm, "ready_direct", "local", "already on disk", "0 (except isolation caveat)",
          "none", "none",
          "可直接进入 §14.200.2 选样；按隔离表排除历史重叠/SFT保留源", note)

    # B existing but unzip/convert/pair
    for nm, note in [
        ("AIForge-Doc-v2", "6.3GB zip; 3066 pairs; needs streaming/unpack+metadata parse"),
        ("Chameleon", "2.5GB zip; 26033 JPG; needs unpack/sample"),
        ("WildRF", "6.4GB zip + 2.4GB test_only duplicate; needs unpack/sample; test_only not extra"),
        ("AIGI-Bench", "4 zips 104MB; needs unpack; 56R+56G"),
        ("Korus", "1.6GB zip verified SHA; needs unpack TIFF/PNG"),
        ("IMD2020", "0.57GB zip; 414 originals+2010 edits+masks; needs unpack"),
        ("Synthbuster", "1.7GB zips; 63 fake+1000 RAISE real; needs unpack"),
        ("OpenForensics", "3.1GB Val.zip +121MB Val_poly.json; needs polygon rasterize + pair"),
        ("FFHQ-FM-GAN", "2.0GB zip; needs unpack/resize/mask pairing (pristine no mask)"),
        ("FFHQ-FM-Diffusion", "79MB zip; needs unpack; pristine zero masks; normalize leading-zero IDs"),
        ("DocTamper", "6.4GB LMDB; needs LMDB stream decode; 512x512 masks"),
        ("CORD", "224MB parquet; observation only; no masks; needs OCR decode only"),
        ("FakeFlickr", "13GB 23 TAR shards; needs streaming extraction pairing; source groups shared"),
    ]:
        m("B", nm, "present_needs_unpack_or_convert", "local",
          "on disk", "0 missing images; conversion required", "none needed for quota; local B processing",
          "conversion/first-pack cost only; no download",
          "使用流式/按需解压与统一标准化规范；不重复计数重复zip/derived_q95", note)

    # C public download
    m("C", "TGIF (Text-Guided Inpainting Forgery, WIFS 2024)",
      "missing_public_repo", "https://github.com/IDLabMedia/tgif-dataset",
      "约75k fake + COCO真实图，完整约数十–100GB（估计）",
      "原AutoSplice/TGIF配额中TGIF新源0；若需同数据集未见/增加text-guided inpainting多样性",
      "AutoSplice isolated193 bases(146 forged)可覆盖50-150 T/R；CoCoGlide512 pairs(GLIDE); FakeFlickr E/T",
      "失去TGIF原始SD/Firefly等文本引导inpainting覆盖面；已有CoCoGlide GLIDE与FakeFlickr FLUX/SD部分替代",
      "当前可不下载；若要求严格扩展TGIF或跨域500+未见，可云端按子集下载（需先释放磁盘）",
      "MS-COCO val2017真实底图；不下载不阻塞2000替补方案")
    m("C", "TGIF2 (Extended Text-Guided Inpainting Forgery, 2026)",
      "missing_public_repo", "https://github.com/IDLabMedia/tgif-dataset ; https://arxiv.org/abs/2603.28613",
      "约271k fake + COCO真实图，完整约100GB+（估计）",
      "原跨域TGIF2等100；本地短缺100 G/T",
      "未见来源替补G100：Chameleon/WildRF/Synthbuster/AIGI；T可由CoCoGlide/Korus/IMD",
      "失去TGIF2的SD2/SDXL/Firefly/FLUX.1 SP/FR双模式与随机mask；用FakeFlickr(FLUX/SD/XL editors)+CoCoGlide(GLIDE)部分替代",
      "推荐先用本地替补，不必下载；若后续需text-guided inpainting专项再流式下载子集（需先清≥50GB）",
      "公共repo，但本轮不下载；不能直接全量解压到剩余5.8GB磁盘")

    # D manual/register/authorization
    m("D", "CASIA v1+ (CASIA v1.0/v2.0)",
      "missing_official_portal_down", "http://forensics.idealtest.org/ ; masks: https://github.com/namtpham/casia1groundtruth ; https://github.com/namtpham/casia2groundtruth ; corrected: https://github.com/SunnyHaze/CASIA2.0-Corrected-Groundtruth",
      "v1: 800 orig/921 tampered(384x256); v2:7491/5123(320-800px); 约2–4GB含掩码（估计）",
      "本地标准模块缺80（建议30R+50T）",
      "未见本地替补：IMD2020/CoCoGlide/Korus额外60R+120T（见M2替补）",
      "失去CASIA经典splice/copy-move/retouch混合来源与2009年代覆盖；本地替补覆盖splicing但年代/编辑类型略变",
      "需要手动从镜像/授权渠道下载或申请；下载前确认v1/v2版本与mask正确性，避免只拿到索引文件",
      "官方站已下线/维护；第三方groundtruth mask为社区标注；v1+命名需明确是v1+masks还是v1+v2")
    m("D", "DSO-1 (De Carvalho et al. 2013)",
      "missing_no_standalone_official", "https://github.com/CHELSEA234/HiFi_IFDL (聚合包) ; https://scu-zjz.github.io/IMDLBenCo-doc/imdl_data_model_hub/data/IMDLdatasets.html",
      "100 tampered+100 authentic,高分辨率~1–2GB（估计）",
      "本地标准模块缺60（建议20R+40T）",
      "未见本地替补：IMD2020/CoCoGlide/Korus额外（替补行）",
      "失去DSO-1光照一致拼接特性；Korus/IMD提供真实拼接/移除，但光照剖面/相机条件不同",
      "需手动获取（无独立官网，第三方Google Drive/benchmark bundle）；若难获取可使用本地替补",
      "DSO-1与DSO-2常混合；下载需筛选100对及GT")
    m("D", "NIST16 / NC2016",
      "missing_registration_gated", "https://mfc.nist.gov/ ; https://data.nist.gov/od/id/mds2-2410",
      "~560 tampered+564 authentic高分辨率；约10–30GB（估计，门户为准）",
      "本地标准模块缺40（建议10R+30T）",
      "未见本地替补：IMD2020/CoCoGlide/Korus额外；Korus/IMD可近似高清拼接",
      "失去NIST16高分辨率真实拼接/复制移动/移除与官方mask；MOD/真实法证基准覆盖下降",
      "需用户注册NIST OpenMFC/接受license后手动下载；本轮无授权文件不可下载",
      "官方注册/许可门槛；估算容量以门户为准")

    # D/optional SynthWildX
    m("D", "SynthWildX (GRIP-UNINA)",
      "missing_url_csv", "https://github.com/grip-unina/ClipBased-SyntheticImageDetection/tree/main/data/synthwildx",
      "~500 real+~1.5k fake；URL CSV清单，抓取后约1–2GB（估计）",
      "WildRF/SynthWildX配额80由WildRF单独满足；SynthWildX缺口0（非必需）",
      "WildRF 5613张本地社交图完全覆盖80配额与网络传播100",
      "失去第二个wild social基准与3 commercial生成器对比；不影响模块总数",
      "可不下载；若要增加跨域wild多样性可手动抓取URL清单并核验链接",
      "以社交URL清单分发，链接可能失效；抓取需图像下载与许可复核")

    # E substitutes packages
    m("E", "CASIA+DSO-1+NIST16 本地替补包",
      "substitute_no_download", "local: IMD2020, CoCoGlide, Korus（unseen historically）",
      "180张来自现有数据", "覆盖M2缺180（60R+120T）",
      "IMD2020 +40R+20T; CoCoGlide +20R+40T; Korus +60T（base-disjoint）",
      "保留splice/copy-move/realistic-tamper/pixel mask覆盖；失去CASIA经典混合集、DSO光照一致、NIST官方高分辨率mask与2009/2013/2016年代样本（2010-16年代需额外Korus/RAISE补足）",
      "优先执行本替补以满足2000；若用户后续提供CASIA/DSO/NIST，可在§14.200.2替换并提升年代/类型覆盖",
      "替补后标准模块600、R250/T350仍满足")
    m("E", "TGIF/TGIF2 本地替补包",
      "substitute_no_download", "local: CoCoGlide(COCO GLIDE inpaint), FakeFlickr(E/T), Chameleon/WildRF/Synthbuster/AIGI(G/R), Korus/IMD(T)",
      "G100+T/R等", "覆盖跨域TGIF2 100及跨域未见400目标中的G/T/R",
      "TGIF2等→G100(Chameleon50/WildRF30/Synthbuster10/AIGI10)；未见扩展→R40+T60（Chameleon/WildRF/Synthbuster/CoCo/Korus）",
      "失去TGIF/TGIF2 271k/text-guided SP+FR与商业+FLUX生成器；FakeFlickr提供FLUX/SDXL递归inpaint，CoCoGlide提供COCO GLIDE inpaint，仍覆盖生成式局部编辑与E/T；年代2022-23/2024+更宽",
      "接受本地替补即可满足跨域1000/未见400；若预算允许下载TGIF/TGIF2子集可显著增强text-guided inpainting；下载前需释放磁盘",
      "TGIF2完整数据远超剩余磁盘，不建议本轮整包下载")
    m("E", "GenImage严格隔离缺口33替补包",
      "substitute_no_download", "local: WildRF(real21)+Chameleon(fake12)",
      "33张", "补GenImage target80 strict isolated47缺口33",
      "WildRF R21 + Chameleon G12（source-id与标准桶不重叠）",
      "保持400整图基准与R200/G200；增加未见来源份额；GenImage生成器覆盖由80降至47（8生成器仍可选约6/生成器），略减ImageNet类真实对照比例",
      "执行替补；若用户确认no_known_use旧split可用则也可放宽GenImage至80并减少替补",
      "GenImage old split no_known_use=8024但位于历史SFT partition；需用户确认")
    m("E", "跨域未见500可选升级包",
      "optional_upgrade_no_download", "local: Chameleon/WildRF/Synthbuster/AIGI/CoCoGlide/Korus/IMD",
      "额外100未使用来源替换", "把跨域未见400升级到500（替换FakeFlickr R/G/T非E 100）",
      "FakeFlickr主桶R30/G40/T30改为未见来源：G40 Chameleon/WildRF/Synthbuster/AIGI，R30+T30 CoCo/Korus/IMD/WildRF；FakeFlickr保留E90",
      "失去FakeFlickr部分R/G/T（E90保留），G/R/T内容由未见来源补位；总R/G/T/E不变，T/E集中在FakeFlickr/EditBench/CoCo/Korus/IMD",
      "若目标争取500则采用；否则400已达标",
      "详见quota_feasibility.json optional_500_unseen")

    with open(EXP / "missing_datasets.csv", "w", newline="", encoding="utf-8") as fh:
        fields = list(miss[0].keys())
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(miss)
    jwrite("missing_datasets.json", {
        "schema": "benchmark2000_missing_14200_1/1", "created_at": NOW,
        "rows": miss,
        "summary": {
            "A_ready": [x["dataset_or_package"] for x in miss if x["class"] == "A"],
            "B_present_needs_unpack_or_convert": [x["dataset_or_package"] for x in miss if x["class"] == "B"],
            "C_public_download": [x["dataset_or_package"] for x in miss if x["class"] == "C"],
            "D_manual_or_apply": [x["dataset_or_package"] for x in miss if x["class"] == "D"],
            "E_substitute_packages": [x["dataset_or_package"] for x in miss if x["class"] == "E"],
        },
    })

    # ------------------------------------------------------------------
    # Storage estimate from actual 260 artifacts
    # ------------------------------------------------------------------
    ctrl = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
    exp7 = ctrl / "sft_data/eval260_version_selection_14199_7"
    std260 = DS / "eval260_standardized"
    img260_mb = du_mb(std260 / "images")
    mask260_mb = du_mb(std260 / "masks")
    cache_mb = du_mb(exp7 / "expert_cache")
    meas_mb = du_mb(exp7 / "expert_measurements")
    fast_mb = du_mb(exp7 / "fast/A3")
    deep_mb = du_mb(exp7 / "deep/B0B2")
    review_mb = du_mb(exp7 / "review")
    review_zip_mb = du_mb(exp7 / "review_14199_7.zip")
    exp10_mb = du_mb(ctrl / "sft_data/final_base_freeze_14199_10_20261226")
    n260 = 260
    per_img_input = img260_mb / n260
    per_img_cache = (cache_mb + meas_mb) / n260
    per_img_fast = fast_mb / n260
    per_img_deep = deep_mb / n260
    per_img_review = (review_mb + review_zip_mb) / n260
    n2000 = 2000
    input_2000 = round(per_img_input * n2000 + 150 + du_mb(std260 / "review_41") * 10, 1)
    cache_2000 = round(per_img_cache * n2000, 1)
    fast_2000 = round(per_img_fast * n2000, 1)
    deep_2000 = round(per_img_deep * n2000, 1)
    # seven groups A-G: A/B/C single-expert scores small; D/E/F/G agent-like (use conservative avg of fast/deep)
    agent_mb = round((per_img_fast + per_img_deep) / 2 * n2000, 1)
    seven_agent = round(agent_mb * 4 + 300.0, 1)  # 4 agent groups + single-expert overhead
    seven_full_conservative = round(max(per_img_fast, per_img_deep) * n2000 * 7, 1)
    review_2000 = round(per_img_review * n2000 * 1.5, 1)
    analysis_2000 = 300.0
    realistic_total = round(input_2000 + cache_2000 + seven_agent + review_2000 + analysis_2000, 1)
    conservative_total = round(input_2000 + cache_2000 + seven_full_conservative + review_2000 * 1.5 + analysis_2000, 1)
    disk = shutil.disk_usage("/root/autodl-tmp")
    disk_avail_gb = round(disk.free / 1024 ** 3, 2)
    disk_total_gb = round(disk.total / 1024 ** 3, 2)
    disk_used_gb = round(disk.used / 1024 ** 3, 2)
    storage = {
        "schema": "benchmark2000_storage_estimate_14200_1/1",
        "created_at": NOW,
        "method": "Linear scaling from actual §14.199.7 260-image artifacts on /root/autodl-tmp; no model/expert run performed this round.",
        "current_disk": {
            "mount": "/root/autodl-tmp",
            "total_gb": disk_total_gb, "used_gb": disk_used_gb,
            "free_gb": disk_avail_gb, "use_percent": round(100 * disk.used / disk.total, 2),
            "dataset_dir_mb": du_mb(DS),
            "note": "/root filesystem overlay also has ~2.7GB free; /root/autodl-tmp is nearly full (5.8GB free).",
        },
        "measured_260_artifacts": {
            "eval260_standardized_images_mb": img260_mb,
            "eval260_standardized_masks_mb": mask260_mb,
            "review_41_mb": du_mb(std260 / "review_41"),
            "expert_cache_mb": cache_mb,
            "expert_measurements_mb": meas_mb,
            "fast_A3_260_mb": fast_mb,
            "deep_B0B2_260_mb": deep_mb,
            "review_260_mb": review_mb,
            "review_zip_mb": review_zip_mb,
            "exp10_40session_mb": exp10_mb,
        },
        "per_image_mb": {
            "standardized_input": round(per_img_input, 4),
            "expert_cache_plus_measurements": round(per_img_cache, 4),
            "fast_run": round(per_img_fast, 4),
            "deep_run": round(per_img_deep, 4),
            "review_workbench_plus_zip": round(per_img_review, 4),
        },
        "projection_2000": {
            "standardized_input_mb": input_2000,
            "expert_cache_plus_measurements_mb": cache_2000,
            "one_fast_group_mb": fast_2000,
            "one_deep_group_mb": deep_2000,
            "seven_groups_A_to_G_realistic_mb": seven_agent,
            "seven_groups_A_to_G_conservative_mb": seven_full_conservative,
            "review_workbench_plus_zip_mb": review_2000,
            "analysis_outputs_mb": analysis_2000,
            "total_realistic_mb": realistic_total,
            "total_conservative_mb": conservative_total,
            "total_realistic_gb": round(realistic_total / 1024, 1),
            "total_conservative_gb": round(conservative_total / 1024, 1),
            "suggested_free_space_gb": 65,
        },
        "assumptions": [
            "Seven groups = A/B/C single-expert (probe/trufor/pim) + D/E fixed dual/triple + F fast + G deep as in §14.142 seven-group evaluation; only A/B/C tiny metadata, D/E/F/G agent traces dominate.",
            "Expert cache estimate assumes regenerating full 3-expert maps for 2000 new images (~2.0GB cache +251MB measurements per260 linear); if existing260 cache reused partially, subtract proportional.",
            "Review/workbench estimate includes ~1.5x per-image HTML/JS/thumbnail overhead vs 260 review; raw preview assets not committed to git.",
            "Fast/deep per-image trace size from §14.199.7 A3/B0B2 260 runs; seven-group conservative assumes all 7 groups store full agent-sized traces.",
            "No data download, extraction duplicates, model weights, or SFT artifacts included; raw dataset storage already 52GB and should be preserved.",
        ],
        "verdict": f"当前 /root/autodl-tmp 仅剩 {disk_avail_gb}GB；2000图输入+三专家缓存+七组评测+工作台现实估计约 {round(realistic_total/1024,1)}GB（保守 {round(conservative_total/1024,1)}GB），明显不足。需先释放/扩展至少约 50–60GB（建议至少65GB可用空间）再准备2000图标准化与七组评测；本轮未删除/清理任何数据。",
    }
    jwrite("storage_estimate.json", storage)

    # ------------------------------------------------------------------
    # Content / era coverage summary (exact vs estimated)
    # ------------------------------------------------------------------
    # Exact dedicated face/doc metadata after isolation
    ff_gan = iso["per_dataset"]["FFHQ-FM-GAN"]["isolated_breakdown"]
    ff_dm = iso["per_dataset"]["FFHQ-FM-Diffusion"]["isolated_breakdown"]
    of = iso["per_dataset"]["OpenForensics"]["isolated_breakdown"]
    exact_face = {
        "R": ff_gan.get("remaining_R", 0) + ff_dm.get("remaining_R", 0) + of.get("remaining_real_only", 0),
        "T": ff_gan.get("remaining_T", 0) + ff_dm.get("remaining_T", 0) + of.get("remaining_tampered", 0),
        "G": 0, "E": 0,
        "note": "exact dedicated face datasets after isolation; G/E face counts not metadata-labeled; Chameleon/WildRF/FakeFlickr may contain faces but unverified.",
    }
    af = iso["per_dataset"]["AIForge-Doc-v2"]
    dt = iso["per_dataset"]["DocTamper"]
    cord = iso["per_dataset"]["CORD"]
    eb = iso["per_dataset"]["EditBench-generated"]["isolated_breakdown"]
    writing = by["EditBench-generated"]["isolated_breakdown"].get("letter_style", 0)
    exact_doc = {
        "R_scored": af["isolated_remaining"],
        "T": af["isolated_remaining"] + dt["isolated_remaining"],
        "R_observation": cord["isolated_remaining"],
        "G_labeled_generated_base": f"EditBench writing reference_generated approx {writing}/120 pairs; isolated subset <=60 pairs; not full 40 target verified",
        "E_labeled_generated_base": f"EditBench writing edited pairs; isolated subset <=60; exact writing/{writing} overall; need verify >=10 E doc",
        "note": "AIForge pairs give R/T documents; DocTamper all T; CORD observation only. No dedicated pure-AI G document generator dataset locally except EditBench writing letter_style (40 total, some historical-used).",
    }
    # CoCoGlide exact content mapping to 6 target buckets (exact per filename)
    coco_cats = by["CoCoGlide"]["isolated_breakdown"]["coco_categories"]

    def bucket_of(c):
        c = c.lower()
        if any(k in c for k in ["elephant", "giraffe", "zebra", "cow", "sheep", "bear", "bird", "horse", "dog", "cat", "potted plant", "carrot"]):
            return "nature_animals_plants"
        if any(k in c for k in ["bus", "train", "truck", "car", "airplane", "boat", "bicycle", "motorcycle", "traffic light", "stop sign", "fire hydrant", "parking meter", "bench", "kite", "surfboard", "skateboard", "snowboard"]):
            return "architecture_city_traffic"
        if any(k in c for k in ["broccoli", "orange", "banana", "apple", "pizza", "donut", "cake", "sandwich", "hot dog", "wine glass", "bottle", "bowl", "fork", "spoon", "knife", "microwave", "oven", "toaster", "refrigerator", "sink", "toilet", "bed", "couch", "chair", "dining table", "vase", "tv", "laptop", "mouse", "keyboard", "cell phone", "remote", "clock", "teddy bear", "backpack", "suitcase", "umbrella", "tie", "handbag", "scissors", "baseball bat", "baseball glove", "frisbee", "toothbrush"]):
            return "products_food_indoor"
        return "activity_sports_news_complex"

    coco_bucket = {}
    for c, n in coco_cats.items():
        b = bucket_of(c)
        coco_bucket[b] = coco_bucket.get(b, 0) + n
    content = {
        "schema": "benchmark2000_content_era_14200_1/1",
        "created_at": NOW,
        "content_targets": {
            "人物/人脸": {"R": 160, "G": 80, "T": 130, "E": 30},
            "文档/票据/海报/场景文字": {"R": 160, "G": 40, "T": 140, "E": 10},
            "风景/动物/植物": {"R": 130, "G": 80, "T": 110, "E": 30},
            "建筑/城市/交通": {"R": 110, "G": 70, "T": 95, "E": 25},
            "商品/食物/室内物品": {"R": 120, "G": 70, "T": 85, "E": 25},
            "活动/体育/新闻/复杂合成": {"R": 120, "G": 60, "T": 90, "E": 30},
        },
        "exact_metadata_pools": {
            "faces_after_isolation": exact_face,
            "documents_after_isolation": exact_doc,
            "coco_glide_exact_bucket_counts": coco_bucket,
            "coco_glide_note": "Each of 512 CoCoGlide pairs provides a real/fake/mask; bucket counts computed from COCO category in filename (exact category, proxy for six content buckets).",
            "editbench_exact": {"object_type": by["EditBench-generated"]["isolated_breakdown"]["object_type"],
                                "scene_type": by["EditBench-generated"]["isolated_breakdown"]["scene_type"],
                                "letter_style": writing,
                                "isolated_pairs": eb.get("remaining_source_ids")},
            "aiForge_exact": {"by_doc_type": by["AIForge-Doc-v2"]["isolated_breakdown"]["by_doc_type"],
                              "by_source": by["AIForge-Doc-v2"]["isolated_breakdown"]["by_source"]},
            "wildrf_exact": {"real": by["WildRF"]["real_R"], "fake": by["WildRF"]["fake_G"],
                             "platforms_test": {"facebook": 320, "reddit": 1500, "twitter": 683}},
        },
        "estimated_unlabeled_pools": {
            "general_R_G_T_E": "Chameleon/WildRF/FakeFlickr/MNW/GenImage/Synthbuster/Korus/IMD/Columbia/COVERAGE/AutoSplice lack normalized content labels; pool size thousands, sample preview only.",
            "assessment": {
                "人物/人脸": "R/T：exact人脸专用库存充足（after isolation R约932、T约8106）；G80纯AI人脸与E30人脸未由元数据保证（Chameleon/WildRF/FakeFlickr中可能有，需内容预览人工确认）。",
                "文档/票据/海报/场景文字": "R/T：exact AIForge3048 pairs + DocTamper49982 T + CORD86观察足够R160/T140；G40纯AI文档本地无专用数据集（EditBench letter_style 40对总体，隔离后<=60对共享G/E且部分历史用过，仅约20余对可作G?需核对）及E10文档需核验；CORD不计分。",
                "风景/动物/植物": "R/G/T/E均有大池：GenImage/Synthbuster/Chameleon/WildRF/MNW/CoCoGlide(animal/food exact)/Korus/IMD/FakeFlickr/EditBench；估计充足，需预览确认。",
                "建筑/城市/交通": "CoCoGlide exact有bus/train/car/boat/airplane/stop sign等大量；FakeFlickr/WildRF/Chameleon/RAISE/IMD/Korus补充；E由FakeFlickr/EditBench；估计充足，需预览确认。",
                "商品/食物/室内物品": "CoCoGlide exact食物/室内/电子/餐具；Columbia 85%室内；EditBench common objects；FakeFlickr/E；估计充足，需预览确认。",
                "活动/体育/新闻/复杂合成": "AutoSplice Visual News captions(人物/事件/新闻)提供R/T；FakeFlickr/WildRF/MNW/GenImage提供R/G/E混合；估计T/R可覆盖，G60与E30的复杂活动场景需预览确认。",
            },
            "main_content_risks": [
                "G人物/人脸80 与 G文档40：缺无争议的纯AI人脸/文档专用生成来源（Chameleon/WildRF/AIGI/FakeFlickr内容未标注；EditBench writing仅40对且部分历史用）→需预览后确认或补源。",
                "E人物30 / E文档10：E150来自EditBench60+FakeFlickr90；FakeFlickr无内容标签，EditBench以动物/物体/letter_style为主；无法仅凭元数据保证E face30/doc10覆盖→需内容审查，可能调整E分配或补充来源。",
                "AutoSplice/R/G/T内容标签与新闻事件分布需用caption检索；Unlabeled池的内容覆盖为估计而非精确计数。",
            ],
        },
        "era_targets": {"2000-2009": 100, "2010-2016": 300, "2017-2021": 350,
                        "2022-2023": 500, "2024-2026_freeze": 750},
        "dataset_release_years": {r["dataset_id"]: r["release_year"] for r in rows if r["status"] != "missing"},
        "era_raw_inventory_by_dataset": {
            "2000-2009": {"Columbia": 363},
            "2010-2016": {"COVERAGE": 200, "Korus": 440},
            "2017-2021": {"CORD(obs)": 100, "IMD2020": 2424, "OpenForensics": 7308},
            "2022-2023": {"AutoSplice": 5894, "CoCoGlide": 1024, "EditBench-generated": 240,
                          "GenImage": 9000, "Synthbuster": 1063, "DocTamper": 50000,
                          "FFHQ-FM-GAN": 1402, "FFHQ-FM-Diffusion": 400},
            "2024-2026_freeze": {"AIForge-Doc-v2": 6132, "AIGI-Bench": 112,
                                  "Chameleon": 26033, "FakeFlickr": 10000,
                                  "MNW": 1100, "WildRF": 5613},
            "note": "Raw inventory counts include images/variants, not isolated source groups; Synthbuster real component originates RAISE (2015/2016 camera dataset) but package release 2023; Korus release 2016 (orig images from RAISE for Nikon).",
        },
        "era_assessment": {
            "raw_pool": "全部五个年代桶原始库存均远超目标（2000-09 Columbia363；2010-16 COVERAGE200+Korus440；2017-21 IMD2424+OpenForensics7308；2022-23 GenImage9000+DocTamper50000+AutoSplice5894等；2024+ Chameleon26033+FakeFlickr10000+WildRF5613+AIForge6132+MNW1100等）。",
            "quota_aligned_recommended_plan_gaps": {
                "2000-2009": "若CASIA v1(2009)获取：Columbia60+CASIA80=140>=100；若CASIA缺失：仅Columbia60<100，缺约40（本地可补只有Columbia超配/其他无2000-09数据集）",
                "2010-2016": "若CASIA v2(2013)/DSO(2013)/NIST(2016)获取：COVERAGE60+Korus60+DSO60+NIST40(+CASIA? v2 2013)可达220-300；若三者缺失且仅用本地替补：COVERAGE60+Korus(标准60+替补60)=180，加Hard/Ext若偏置Korus可到300（Korus总220可提供最多220，需在跨域Hard/Ext再分配约120给Korus）→本地可补齐但需将跨域Hard/Ext更多给Korus(2016)；否则缺约120",
                "2017-2021": "本地IMD2020(2020)+OpenForensics(2021)足够：标准160 + 跨域Hard/Ext/Face若偏置IMD/OpenForensics可补至350；基线分配仅约240-270，需把未见Hard/扩展中的80-110分配到IMD/OpenForensics(容量足够)或补充CASIA v2；否则短约80-110",
                "2022-2023": "本地充足：GenImage+Synthbuster+CoCoGlide+EditBench+DocTamper+AutoSplice+FFHQ-FM可达500，但需把扩展T/R部分偏置CoCoGlide/DocTamper/FFHQ；基线约400-500，略偏置可满足500",
                "2024-2026_freeze": "本地充足且最容易满足：Chameleon/WildRF/AIGI/AIForge/FakeFlickr/MNW约可达700-800+；需注意AIGI/Synthbuster G容量紧，G200中Chameleon/WildRF承担大部分；750目标可达（保持FakeFlickr E90+AIForge Doc120+Chameleon/WildRF/AIGI G/R等）",
            },
            "note": "内容与年代均为同一2000张的二级平衡目标；优先保证模块及R/G/T/E配额。上述年代为按数据集首次公开年份的初步分层估计；需在§14.200.2按source年份/版本锁定，不擅自修改配额。",
        },
    }
    jwrite("content_era_summary.json", content)
    print("quota rows", len(qrows), "summaries", summaries, "overall", overall)
    print("storage", storage["projection_2000"], "disk_free_gb", disk_avail_gb)
    print("missing rows", len(miss))


if __name__ == "__main__":
    main()
