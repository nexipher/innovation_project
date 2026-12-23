#!/usr/bin/env python3
"""Render REPORT.md for §14.172 CAT-Net vs TruFor/PIM on pilot50."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/catnet_pilot50_14172_20261222"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"


def f(x, d=3):
    if x is None:
        return "N/A"
    if isinstance(x, bool):
        return "是" if x else "否"
    if isinstance(x, float):
        return f"{x:.{d}f}"
    return str(x)


def pct(x, d=1):
    if x is None:
        return "N/A"
    return f"{100 * x:.{d}f}%"


def table(headers, rows):
    out = ["| " + " | ".join(str(h) for h in headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    return "\n".join(out)


def main() -> int:
    m = json.loads((EXP / "analysis/metrics.json").read_text(encoding="utf-8"))
    comp = m["complementarity"]
    special = m["special"]
    cost = m["cost"]
    cord = m["cord_observation"]
    with open(EXP / "analysis/per_image.csv", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    by_id = {r["sample_id"]: r for r in rows}
    methods = ("TruFor", "PIM", "CAT-Net")
    lines = []
    A = lines.append
    A("# §14.172 CAT-Net 独立部署与 Pilot50 对照报告（2026-12-22）\n")
    A("- 分支：`codex/deep-investigation-audit`；复用 §14.171 Pilot50 匿名输入与原始 JPEG-q95（2×25 顺序），不重编码、不改动原数据/真值。")
    A("- 目标：部署作者官方 CAT-Net（IJCV 通用模型 `CAT_full_v2.pth.tar`）作为独立第三位局部专家，与 §14.171 的 TruFor/PIM 原始测量缓存逐图对照；不接入 Agent，不修改现有专家策略/权重，不开展 SFT，不合并 main。")
    A("- 结论前置（详见 §8）：CAT-Net 编辑图定位 hit **10/31 (32.3%)**、像素 macro IoU/F1 **0.224/0.242**；与 TruFor (21/31, 0.339/0.399) 相比明显低召回，与 PIM (21/31, 0.217/0.284) 互有高低；仅新增 1 张现有双专家均漏检的定位命中（OpenForensics 49e74a2806，现有并集 23/31→24/31，+3.2pp）。FakeFlickr request 编辑 0/10、DocTamper 1/8；COVERAGE forged（3/5、像素 F1 0.549）与部分 OpenForensics 人脸（6/8、像素 F1 0.582）有局部精度/互补价值。**明确回答：暂不宜作为通用第四专家接入 Agent；更适合作为特定场景（传统复制移动/部分人脸）的高精度复核/补充候选；文档专用专家仍明确需要；人脸专用专家建议在后续 FFHQ-FM 数据继续验证（优先级低于文档）。**\n")

    A("## 1. 部署配置与预处理\n")
    A(table(["项", "配置"], [
        ["官方仓库", "https://github.com/mjkwon2021/CAT-Net（本地 `/root/autodl-tmp/third_party/CAT-Net`，HEAD `5eb85900b0e72423c95a8d41bc835b86c8671f8a`）"],
        ["模型/权重", "`experiments/CAT_full.yaml` / `output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar`（IJCV v2 通用篡改检测模型，RGB+DCT 双流 114.26M 参数）"],
        ["权重来源", "官方 README Google Drive 在本实例不可达（连接被拒）；用户已上传官方 `CAT_full_v2.pth.tar` 到目标路径；SHA-256 `f82aaafdd1142775231feedcea0bb7027f7370561d9e8d107465454001865989`，大小 915,503,873 bytes，checkpoint epoch=196（详见 `run_meta.json`）"],
        ["输入预处理", "官方 `Splicing.data.dataset_arbitrary.arbitrary` + `AbstractDataset._create_tensor`：`blocks=('RGB','DCTvol','qtable')`、`DCT_channels=1`、`grid_crop=True`、`read_from_jpeg=True`；直接读取现有 JPEG 的真实 DCT 系数与量化表（jpegio），RGB 归一化 [-1,1]、21ch DCT 直方图、1ch 8×8 qtable；不重编码"],
        ["推理输出", "官方 `tools/infer.py`：模型 logits→softmax class1（native 1/4 分辨率）为原始浮点响应；对齐响应采用官方 `validate` 口径：logits 双线性上采样到 padded 输入网格再 softmax 后裁回原图 H×W；保存 raw/aligned float32 npy、对齐热图 PNG、0.5 二值掩码 PNG"],
        ["运行环境", "现有 Python 3.12 / torch 2.5.1+cu124 / torchvision 0.20.1 / jpegio / torch_dct；RTX 4090 48GB；未修改官方模型结构/权重；仅做推理兼容适配（不调用训练/DataLoader，直接调用官方 CAT_Net 与官方预处理）"],
        ["执行方式", "`scripts/run_pilot50_catnet_14172.py`：两批各 25，按 manifest 顺序，推理仅读取匿名图像路径；输出 `CAT_net/batch{1,2}/{records.json,records.jsonl,run_meta.json,progress.*,batch_done.json,maps/}`"],
    ]) + "\n")
    cat_meta = {}
    rm_path = EXP / "CAT_net/batch1/run_meta.json"
    if rm_path.exists():
        cat_meta = json.loads(rm_path.read_text(encoding="utf-8")).get("catnet") or {}
    if cat_meta:
        A(f"- 权重文件：`{cat_meta.get('weights_path')}`；大小 {cat_meta.get('weights_size_bytes')} bytes（{f(cat_meta.get('weights_size_bytes',0)/1e6,2)} MB）；SHA-256 `{cat_meta.get('weights_sha256')}`；repo commit `{cat_meta.get('repo_commit')}`。")
    A("- CAT-Net 没有官方图级篡改概率/分类阈值；本轮沿用 PIM 的评测方式，仅报告像素级响应图/候选/定位诊断，不把像素最大响应当作图级篡改概率。真值与掩码仅在离线分析阶段使用。\n")

    A("## 2. 统一评测口径\n")
    A("- 主指标 46 张（Real 10 / Fake 36；局部 Tampered 31 / Not tampered 15）；4 张 CORD 仅作隐私打码区域响应观察，不计入主指标。")
    A("- 所有方法使用同一阈值 0.5/0.75/0.9 定义像素高响应：像素级 TP/FP/FN 按原图 H×W 与 GT 掩码比较；编辑图 31 张报告 macro（逐图均值）与 micro（TP/FP/FN 汇总）像素 IoU/F1；`all46 micro` 将 15 张未编辑图视为空 GT 掩码，把其所有高响应像素计入 FP，用于体现跨域误响应代价。")
    A("- 定位命中沿用 §14.112/§14.171 B/C 口径：`map>=阈值` 像素并集 bbox 与 GT 掩码 bbox 的 IoU≥0.1；同时报告未编辑图“任一高响应像素”率与高响应面积占比。CAT-Net 与 PIM 均无图级分数；TruFor 记录其既有 score/决策作参考，但横向主表不混用图级分类指标。")
    A("- 逐图统一数据见 `analysis/per_image.csv`；三档阈值与分数据集指标见 `analysis/metrics_thresholds.csv`、`metrics_by_dataset.csv`。\n")

    A("## 3. 三专家横向总览（主阈值 0.5）\n")
    tr = []
    for method in methods:
        x = m["methods"][method]["0.5"]
        e, u = x["edited"], x["unedited"]
        tr.append([method, f"{e['hit_n']}/{e['n']} ({pct(e['hit_rate'])})",
                   f(e["macro_pixel_iou"]), f(e["macro_pixel_f1"]),
                   f(e["micro_pixel_iou"]), f(e["micro_pixel_f1"]),
                   f(e["mean_bbox_iou"]), f"{e['miss_hit_n']}/{e['n']}",
                   f"{e['miss_no_high_n']}/{e['n']}",
                   f"{u['any_high_n']}/{u['n']} ({pct(u['any_high_rate'])})",
                   pct(u["mean_high_fraction"]), f(u["mean_peak"]),
                   f(x["all46_pixel_micro"]["iou"]), f(x["all46_pixel_micro"]["f1"])])
    A(table(["方法", "编辑图 hit", "像素IoU(macro)", "像素F1(macro)", "像素IoU(micro)",
             "像素F1(micro)", "bbox IoU", "编辑漏检(hit)", "编辑无高响应",
             "未编辑高响应", "未编辑高响应面积", "未编辑峰值均值", "全46像素IoU(micro)", "全46像素F1(micro)"], tr) + "\n")
    A("### 3.1 阈值敏感性（0.5 / 0.75 / 0.9）\n")
    tr = []
    for method in methods:
        for th in ("0.5", "0.75", "0.9"):
            x = m["methods"][method][th]
            e, u = x["edited"], x["unedited"]
            tr.append([method, th, f"{e['hit_n']}/{e['n']} ({pct(e['hit_rate'])})",
                       f(e["macro_pixel_iou"]), f(e["macro_pixel_f1"]),
                       f(e["micro_pixel_iou"]), f(e["micro_pixel_f1"]),
                       f"{e['miss_hit_n']}/{e['n']}", f"{e['miss_no_high_n']}/{e['n']}",
                       f"{u['any_high_n']}/{u['n']} ({pct(u['any_high_rate'])})",
                       pct(u["mean_high_fraction"]), f(u["mean_peak"]),
                       f(x["all46_pixel_micro"]["iou"]), f(x["all46_pixel_micro"]["f1"])])
    A(table(["方法", "阈值", "编辑 hit", "像素IoU(macro)", "像素F1(macro)", "像素IoU(micro)",
             "像素F1(micro)", "编辑漏检(hit)", "编辑无高响应", "未编辑高响应",
             "未编辑高响应面积", "未编辑峰值均值", "全46 IoU(micro)", "全46 F1(micro)"], tr) + "\n")

    A("## 4. 分数据集结果（主阈值 0.5）\n")
    for method in methods:
        A(f"### 4.{methods.index(method)+1} {method} 分数据集\n")
        bd = m["methods"][method]["by_dataset_all_thresholds"]
        tr = []
        for ds in sorted(bd):
            x = bd[ds]["0.5"]
            tr.append([ds, x["n"], f"{x['edited_n']}/{x['unedited_n']}",
                       f"{x['edited_hit_n']}/{x['edited_n']} ({pct(x['edited_hit_rate'])})",
                       f(x["edited_any_high_n"]), f(x["edited_macro_pixel_iou"]),
                       f(x["edited_macro_pixel_f1"]), f(x["edited_mean_bbox_iou"]),
                       f"{x['unedited_any_high_n']}/{x['unedited_n']}",
                       pct(x["unedited_mean_high_fraction"]), f(x["unedited_mean_peak"])])
        A(table(["数据集", "n", "编辑/未编辑", "编辑 hit", "编辑 any_high", "像素IoU(macro)",
                 "像素F1(macro)", "bbox IoU", "未编辑 any_high", "未编辑高响应面积", "未编辑峰值均值"], tr) + "\n")
    A("### 4.4 按 mask_kind（编辑图 31 张，主阈值 0.5）\n")
    tr = []
    for kind in ("request", "forged", "face_region", "text"):
        vals = [kind]
        for method in methods:
            x = m["methods"][method]["by_mask_kind"].get(kind) or {}
            vals.append(f"{x.get('hit_n','N/A')}/{x.get('n','N/A')} | IoU {f(x.get('macro_pixel_iou'))} | F1 {f(x.get('macro_pixel_f1'))}")
        tr.append(vals)
    A(table(["mask_kind"] + list(methods), tr) + "\n")

    A("## 5. 单图耗时、峰值显存与权重占用\n")
    tr = []
    for method in methods:
        c = cost.get(method) or {}
        tr.append([method,
                   f(c.get("weights_size_mb"), 1),
                   f(c.get("total_wall_s"), 1),
                   f(c.get("per_image_wall_s"), 3),
                   f(c.get("inference_s_mean", c.get("elapsed_mean_s")), 3),
                   f(c.get("inference_s_p50", c.get("elapsed_p50_s")), 3),
                   f(c.get("inference_s_p95", c.get("elapsed_p95_s")), 3),
                   f(c.get("throughput_images_per_hour"), 1),
                   f(c.get("peak_vram_mb", c.get("nvidia_smi_peak_used_mb")), 1),
                   f(c.get("cuda_peak_allocated_mb_max"), 1) if method == "CAT-Net" else "N/A"])
    A(table(["方法", "权重MB", "总墙钟s(50图)", "单图摊销s", "单图推理均值s", "P50s", "P95s",
             "图/h", "峰值显存MB", "CAT torch峰值allocMB"], tr) + "\n")
    A("- TruFor/PIM 数据直接读取 §14.171 既有 records/run_meta（不重跑）；CAT-Net 为两批各自加载模型、按图前向；`nvidia_smi_peak_used_mb` 为批次级 nvidia-smi 峰值，CAT torch alloc/reserved 为逐图 CUDA 峰值最大值；CAT 预处理（jpegio DCT+qtable 读取）与推理/postprocess 分别记录在 `records.json`。")
    A("- CAT 权重 915.5MB 大于 TruFor 281.5MB 与 PIM 667.5MB（636.6MiB）文件大小；CAT 在官方 `CUDNN.BENCHMARK=true` 配置下实测 nvidia-smi 批次峰值约 26.7GB、torch 逐图峰值 alloc 27.35GB（cuDNN 算法 workspace 为主），远高于 TruFor 7.5GB 与 PIM 1.7GB；单图推理均值 0.718s、P50 0.524s、P95 1.959s，吞吐 4056.7 图/h（两批各加载模型约 1.4s）。单图响应输出 native 1/4 分辨率、对齐回原图保存。\n")

    A("## 6. 专家互补性与潜在覆盖\n")
    e31 = comp["edited_31"]
    cov = e31["coverage_overall"]
    A("### 6.1 定位覆盖上限（编辑图 31 张，阈值 0.5，bbox IoU≥0.1；专家能力上限非 Agent 实际）\n")
    tr = [["全编辑图31", cov["n"], cov["trufor_hit_n"], cov["pim_hit_n"],
           cov["catnet_hit_n"], cov["existing_union_hit_n"],
           pct(cov["existing_union_hit_rate"]), cov["all_union_hit_n"],
           pct(cov["all_union_hit_rate"]),
           cov["incremental_cat_hits_over_existing_miss_n"]]]
    for ds, x in sorted(e31["coverage_by_dataset"].items()):
        tr.append([ds, x["n"], x["trufor_hit_n"], x["pim_hit_n"], x["catnet_hit_n"],
                   x["existing_union_hit_n"], pct(x["existing_union_hit_rate"]),
                   x["all_union_hit_n"], pct(x["all_union_hit_rate"]),
                   x["incremental_cat_hits_over_existing_miss_n"]])
    A(table(["子集", "n", "TruFor hit", "PIM hit", "CAT hit", "现有并集 hit",
             "现有覆盖率", "三专家并集 hit", "加入CAT覆盖率", "CAT新增命中"], tr) + "\n")
    A("- 说明：这里统计的是三个专家**原始响应图在固定阈值下的离线能力上限**（专家都输出高响应且定位命中），不是 Agent 实际调用/采纳结果。")
    ctx = comp.get("agent_actual_context") or {}
    if ctx and "E_deep_local_metrics" in ctx:
        em = ctx["E_deep_local_metrics"]
        bm = ctx["B_trufor_local_metrics"]
        loc = ctx["E_deep_localization_all_edited"]
        A(f"- §14.171 Agent 实际对照：E 深判最终局部标签 TP={em.get('edited_detected')}/31、FP={em.get('unedited_fp')}/15、局部弃权={em.get('active_abstain')}、局部F1={f(em.get('f1'))}；E 深判 suspicious_regions 定位 hit={loc.get('hit_n')}/{loc.get('n')}（{pct(loc.get('hit_rate'))}）。B 单 TruFor 定位 hit={cov['trufor_hit_n']}/31、局部决策 TP={bm.get('edited_detected')}/31、FP={bm.get('unedited_fp')}/15。D 快判无局部输出。现有双专家能力上限（并集）{cov['existing_union_hit_n']}/31={pct(cov['existing_union_hit_rate'])}，加入 CAT 后能力上限 {cov['all_union_hit_n']}/31={pct(cov['all_union_hit_rate'])}；Agent E 实际命中 {loc.get('hit_n')}/31，体现了能力上限与 Agent 实际表现之间的差距。")
    A("### 6.2 逐图样本分类（编辑图 31 张，阈值 0.5）\n")
    def ids(lst):
        return ", ".join(f"{x['sample_id']}({x['dataset']}:{x['source_id']})" for x in lst) or "无"
    tr = [
        ["TruFor、PIM 均漏检，CAT-Net 正确定位", f"{e31['existing_both_miss_cat_hit_n']}", ids(e31["existing_both_miss_cat_hit"])],
        ["现有专家（TruFor 或 PIM）至少一位正确定位，CAT-Net 漏检", f"{e31['existing_at_least_one_hit_cat_miss_n']}", ids(e31["existing_at_least_one_hit_cat_miss"])],
        ["其中：TruFor 与 PIM 均正确定位，CAT-Net 漏检", f"{e31['existing_both_hit_cat_miss_n']}", ids(e31["existing_both_hit_cat_miss"])],
        ["三者均正确定位（均命中）", f"{e31['all_three_hit_n']}", ids(e31["all_three_hit"])],
        ["三者均失败（均未命中）", f"{e31['all_three_miss_n']}", ids(e31["all_three_miss"])],
    ]
    A(table(["互补性类别", "数量", "样本 ID（dataset:source_id）"], tr) + "\n")
    A("**命中组合矩阵（T=TruFor，P=PIM，C=CAT-Net；- 表示漏检）**\n")
    tr = [[k, v["n"], ", ".join(v["sample_ids"])] for k, v in e31["hit_patterns"].items()]
    A(table(["组合", "数量", "样本列表"], tr) + "\n")
    A("### 6.3 未编辑图新增误响应（阈值 0.5 / 0.75 / 0.9）\n")
    tr = []
    for th in ("0.5", "0.75", "0.9"):
        x = comp["unedited_15"]["thresholds"][th]
        tr.append([th, f"{x['trufor_any_high_n']}/15", f"{x['pim_any_high_n']}/15",
                   f"{x['catnet_any_high_n']}/15", f"{x['existing_union_any_high_n']}/15",
                   f"{x['catnet_unique_any_high_n']} {x['catnet_unique_any_high_ids']}",
                   f"{x['catnet_added_false_images_n']}",
                   pct(x["mean_catnet_high_fraction"]),
                   pct(x["mean_existing_union_high_fraction"]),
                   pct(x["mean_catnet_added_false_fraction"]),
                   f(x["mean_catnet_high_outside_existing_ratio"], 3)])
    A(table(["阈值", "TruFor any high", "PIM any high", "CAT any high", "现有并集 any high",
             "CAT独有高响应图(IDs)", "CAT额外FP像素图数", "CAT高响应面积均值", "现有并集高响应面积均值",
             "CAT新增FP面积均值", "CAT高响应落在现有并集外比例"], tr) + "\n")
    A("- 解读：未编辑图“any high”按任一像素≥阈值；CAT独有高响应指 CAT 有高响应而 TruFor/PIM 均无高响应；CAT 额外 FP 像素指 CAT 高响应像素减去现有并集后的新增区域（按图像面积归一化）。原始逐图在 `analysis/complementarity.json`。\n")

    A("## 7. 新增数据集专项逐图分析\n")
    ff = special["FakeFlickr_by_group"]
    A("### 7.1 FakeFlickr（20：R/G/T/E 各5）\n")
    tr = []
    for g in ("R", "G", "T", "E"):
        for method in methods:
            x = ff[g]["methods"][method]
            tr.append([g, method, f(x["peak_mean"], 3), pct(x["high_fraction_mean"]),
                       f"{x['any_high_n']}/{ff[g]['n']}",
                       f"{x['edited_hit_n']}/{x['edited_n']}",
                       f(x["edited_macro_pixel_iou"]), f(x["edited_macro_pixel_f1"])])
    A(table(["组", "方法", "峰值均值", "高响应面积均值", "any_high", "编辑hit", "像素IoU", "像素F1"], tr) + "\n")
    A("- 说明：R=真实未编辑，G=纯AI生成（无局部编辑），T=真实底图编辑，E=生成底图再编辑；G 与 R 的 GT 局部为 Not tampered，无掩码；T/E 有 request 掩码。")
    A("- FakeFlickr 结论：CAT-Net 对 FakeFlickr 的生成式局部编辑基本不响应：T 组 0/5、E 组 0/5 hit，10 张编辑图仅 2 张有极微小高响应（2691641332 占0.02%、1196746186 占0.09%，均未命中）；R/G 组峰值均值仅0.355/0.335、高响应面积均值0.08%/0.003%，虽显著低于 TruFor/PIM，但同样无法区分纯生成 G 与后续局部编辑 T/E，不能用于生成图/编辑图判别。\n")
    A("#### FakeFlickr 逐图\n")
    tr = []
    for r in special["FakeFlickr_rows"]:
        tr.append([r["sample_id"], r["source_id"], r["group"], r.get("notes"),
                   f(r.get("mask_ratio"), 4),
                   f(r.get("TruFor_peak")), f(r.get("TruFor_high_fraction"), 4), f(r.get("TruFor_hit")),
                   f(r.get("PIM_peak")), f(r.get("PIM_high_fraction"), 4), f(r.get("PIM_hit")),
                   f(r.get("CAT-Net_peak")), f(r.get("CAT-Net_high_fraction"), 4),
                   f(r.get("CAT-Net_hit")), f(r.get("CAT-Net_pixel_iou")), f(r.get("CAT-Net_pixel_f1"))])
    A(table(["sample_id", "source", "组", "notes", "mask_ratio", "TruFor peak", "TF高响应面积", "TF hit",
             "PIM peak", "PIM高响应面积", "PIM hit", "CAT peak", "CAT高响应面积", "CAT hit",
             "CAT像素IoU", "CAT像素F1"], tr) + "\n")

    cov_s = special["COVERAGE"]
    A("### 7.2 COVERAGE（10：R5/T5）\n")
    tr = []
    for r in cov_s["rows"]:
        if r["group"] != "T":
            continue
        dist = r.get("high_response_distribution") or {}
        catd = (dist.get("CAT-Net") or {})
        bd = (dist.get("TruFor") or {})
        cd = (dist.get("PIM") or {})
        tr.append([r["source_id"], r.get("notes"), f(r["mask_ratio"], 4),
                   f"{r['methods']['TruFor']['hit']}/{f(r['methods']['TruFor']['pixel_iou'])}/{f(r['methods']['TruFor']['pixel_f1'])}",
                   f"{r['methods']['PIM']['hit']}/{f(r['methods']['PIM']['pixel_iou'])}/{f(r['methods']['PIM']['pixel_f1'])}",
                   f"{r['methods']['CAT-Net']['hit']}/{f(r['methods']['CAT-Net']['pixel_iou'])}/{f(r['methods']['CAT-Net']['pixel_f1'])}",
                   f(catd.get("high_frac_in_copy")), f(catd.get("high_frac_in_paste")),
                   f(catd.get("high_frac_in_forged")), f(catd.get("high_frac_outside_forged")),
                   f(bd.get("high_frac_in_forged")), f(cd.get("high_frac_in_forged")),
                   f(r["methods"]["CAT-Net"]["high_fraction"], 4), f(r["methods"]["CAT-Net"]["peak"])])
    A(table(["source", "变换", "mask_ratio", "TruFor hit/IoU/F1", "PIM hit/IoU/F1", "CAT hit/IoU/F1",
             "CAT→copy", "CAT→paste", "CAT→forged", "CAT→外", "TF→forged", "PIM→forged",
             "CAT高响应面积", "CAT peak"], tr) + "\n")
    tr = []
    for r in cov_s["rows"]:
        if r["group"] != "R":
            continue
        tr.append([r["source_id"], r.get("notes")] + [
            f"{r['methods'][mm]['high_fraction']:.4f}/{r['methods'][mm]['peak']:.3f}/{r['methods'][mm]['has_high']}"
            for mm in methods])
    A(table(["R原图 source", "notes", "TruFor 高响应面积/峰值/any_high", "PIM 高响应面积/峰值/any_high", "CAT 高响应面积/峰值/any_high"], tr) + "\n")
    A("- COVERAGE 结论：CAT-Net 命中 45(缩放)、30(平移)、87(复合变换)，像素 IoU/F1 分别 0.800/0.889、0.858/0.923、0.871/0.931，均高于 TruFor/PIM 同图；高响应集中在 paste/forged（CAT→forged 0.827/0.858/0.871，outside 0.13–0.17），未在 copy 源区响应（0.000）。但它对旋转89与自由变形17完全无高响应（0/5），现有并集已覆盖这两张（TruFor 命中17、PIM 命中89），因此 CAT 对编辑图的**新增命中为0**。未编辑 R 原图中 CAT 在 2/5 有高响应（R24峰值0.925、面积4.67%；R91峰值0.685、面积0.87%），说明自然相似结构仍会引发 CAT 误响应；在阈值0.9时仅 R24 仍有0.42%面积高响应。CAT 更适合“复制移动目标区域像素级复核”，不能解决旋转/非刚性复制移动，也不能单独消除原图误响应。\n")

    of = special["OpenForensics"]
    A("### 7.3 OpenForensics（8，人脸篡改）\n")
    tr = []
    for r in of["rows"]:
        tr.append([r["source_id"], r.get("notes"), f(r["mask_ratio"], 4),
                   f"{r['methods']['TruFor']['hit']}/{f(r['methods']['TruFor']['pixel_iou'])}/{f(r['methods']['TruFor']['pixel_f1'])}",
                   f"{r['methods']['PIM']['hit']}/{f(r['methods']['PIM']['pixel_iou'])}/{f(r['methods']['PIM']['pixel_f1'])}",
                   f"{r['methods']['CAT-Net']['hit']}/{f(r['methods']['CAT-Net']['pixel_iou'])}/{f(r['methods']['CAT-Net']['pixel_f1'])}",
                   f(r['methods']['CAT-Net']['peak']), pct(r['methods']['CAT-Net']['high_fraction']),
                   r["CAT_top_candidate_bbox_1000"]])
    A(table(["source", "notes(脸数)", "mask_ratio", "TruFor hit/IoU/F1", "PIM hit/IoU/F1",
             "CAT hit/IoU/F1", "CAT peak", "CAT高响应面积", "CAT top候选bbox"], tr) + "\n")
    A("- OpenForensics 结论：CAT-Net hit 6/8，macro 像素 IoU/F1 0.544/0.582，介于 TruFor（7/8, 0.819/0.898）与 PIM（7/8, 0.464/0.573）之间并略高于 PIM。逐图看：ff2553752e(0.938/0.968)、cb5677f53f(0.717/0.835)、6fb0940e81(0.942/0.970，但高响应面积31.2%、bbox覆盖近全图)、dfc1b7511c(0.819/0.901)定位准确；49e74a2806 是 CAT 独有的现有双专家均漏检命中（0.926/0.961，bbox [365,405,583,539]），但 b84e7b9ff8 虽 bbox hit 而像素 IoU 仅0.012（高响应面积0.1%），3df15cfa0e 与 ff59b99687 完全无高响应（峰值0.115/0.491，漏检）。因此 CAT 对部分人脸篡改有高精度补充/复核价值，尤其在多脸与局部边界定位上可补 PIM 的粗定位，但仍漏2/8且整体不如 TruFor，不能替代现有专家。\n")

    dt = special["DocTamper"]
    A("### 7.4 DocTamper（8，文字/数字篡改）\n")
    tr = []
    for r in dt["rows"]:
        tr.append([r["source_id"], r.get("notes"), f(r["mask_ratio"], 4),
                   f"{r['methods']['TruFor']['hit']}/{f(r['methods']['TruFor']['pixel_iou'])}/{f(r['methods']['TruFor']['pixel_f1'])}",
                   f"{r['methods']['PIM']['hit']}/{f(r['methods']['PIM']['pixel_iou'])}/{f(r['methods']['PIM']['pixel_f1'])}",
                   f"{r['methods']['CAT-Net']['hit']}/{f(r['methods']['CAT-Net']['pixel_iou'])}/{f(r['methods']['CAT-Net']['pixel_f1'])}",
                   f(r['methods']['CAT-Net']['peak']), pct(r['methods']['CAT-Net']['high_fraction']),
                   r.get("CAT_candidates"), r.get("CAT_top_candidate_bbox_1000")])
    A(table(["source", "split", "mask_ratio", "TruFor hit/IoU/F1", "PIM hit/IoU/F1",
             "CAT hit/IoU/F1", "CAT peak", "CAT高响应面积", "CAT候选数", "CAT top候选bbox"], tr) + "\n")
    A("- DocTamper 结论：CAT-Net 仅命中 SCD_000006618（hit=True，像素 IoU 0.060、F1 0.113，bbox [549,90,936,793] 很粗，高响应面积11.5%，峰值0.959），而该图 TruFor 与 PIM 也都命中，**没有新增任何 TruFor/PIM 漏检的 DocTamper 样本**；其余7张 CAT 峰值均<0.5且无高响应（Testing 4张0.167–0.473；SCD_16343/6825、FCD_1820 0.080–0.476）。对0.56%–6.4%小文字/数字掩码，CAT-Net 的像素定位（macro IoU 0.007、F1 0.014）不足以胜任；文档小文字专家仍是明确缺口。\n")

    A("### 7.5 CORD（4，隐私打码/遮挡观察，不计入主指标）\n")
    tr = []
    for r in cord:
        tr.append([r["source_id"], r.get("notes"), f(r["TruFor_score"]), r.get("TruFor_local_decision"),
                   f(r["PIM_peak"]), pct(r["PIM_high_fraction_0.5"]),
                   f(r["CAT_peak"]), pct(r["CAT_high_fraction_0.5"]),
                   pct(r["CAT_high_fraction_0.75"]), pct(r["CAT_high_fraction_0.9"]),
                   r["CAT_has_high_0.5"], r.get("CAT_bbox_1000"), r.get("CAT_candidate_count")])
    A(table(["source", "notes", "TruFor score", "TruFor判", "PIM peak", "PIM高响应面积0.5",
             "CAT peak", "CAT高响应面积0.5", "0.75", "0.9", "CAT any_high0.5",
             "CAT高响应bbox", "CAT候选数"], tr) + "\n")
    A("- CORD 无篡改真值/掩码，不构造真值；仅按逐图响应统计观察 CAT-Net 是否对打码/票据文字结构产生高响应（详见 §8 与工作台热图）。")
    A("- CORD 逐图观察：CAT-Net 在4/4均有≥0.5高响应，峰值 cord_099=0.993、cord_013=0.756、cord_033=0.698、cord_082=1.000；高响应面积0.5阈值0.5%–4.1%，阈值0.9时仅 cord_099(0.65%)与 cord_082(2.62%)仍保留，cord_013/033降为0。候选空间上：cord_082 的 top候选 c1–c3 位于顶部 y≈137–185、x≈113–819 的商户/地址区，c4–c5 位于底部 y≈934–984；cord_099 top候选 c1 位于底部 y≈882–933、x≈216–441；cord_033 c1 位于上半部 y≈155–337、x≈177–750；cord_013 候选位于下半部 y≈640–734。与 §14.171 人工观察的打码/模糊位置大体对应，说明 CAT-Net 同样对隐私打码/模糊和票据文字结构产生高响应，不能单凭高响应区分隐私遮挡与恶意篡改。\n")

    A("## 8. 结论与明确回答\n")
    A("### 8.1 三个明确回答\n")
    A("1. **CAT-Net 是否值得作为第四位专家接入 Agent？** **暂不值得作为通用第四位专家直接接入。** 证据：编辑图 31 张上 CAT-Net hit 10/31（32.3%）、macro 像素 IoU/F1 0.224/0.242，micro F1 0.310；TruFor 为 21/31（0.339/0.399，micro F1 0.504），PIM 为 21/31（0.217/0.284，micro F1 0.414）。CAT 相对现有双专家并集只在 OpenForensics 49e74a2806 增加 1 张定位命中（23→24/31，+3.2pp），却有 14 张现有至少一位专家命中的编辑图被 CAT 漏检（其中 10 张 TruFor/PIM 均命中）；FakeFlickr request 编辑 0/10、DocTamper 1/8（且该1张 TruFor/PIM 也都命中）。代价上 CAT 权重 915.5MB、实测峰值显存约 26.7–27.35GB、单图摊销 0.887s（比 TruFor 0.623s、PIM 0.310s 慢），而图像级又无官方分数。除非后续在特定子任务证明条件性收益，否则不建议接入第四专家或默认调用。")
    A("2. **CAT-Net 适合作为通用局部专家，还是特定场景复核专家？** **更适合特定场景的高精度复核/补充候选专家，不是通用局部专家。** 它的价值集中在传统 JPEG 压缩痕迹/部分复制移动目标区与部分人脸：COVERAGE T5 中缩放45/平移30/复合变换87的 CAT 像素 IoU/F1 为 0.800/0.889、0.858/0.923、0.871/0.931，forged 高响应占比 0.827–0.871（outside 0.13–0.17），COVERAGE T5 macro F1 0.549 高于 TruFor 0.523 与 PIM 0.370；OpenForensics 8 张 hit 6/8、macro 像素 IoU/F1 0.544/0.582（高于 PIM 0.464/0.573，低于 TruFor 0.819/0.898），并在 49e74a2806 补出双专家漏检。但它对旋转89/自由变形17无高响应、对 FakeFlickr request 编辑 0/10、DocTamper 1/8，且 COVERAGE 原图 R24 出现4.67%面积高响应（峰值0.925）。因此只适合离线/条件性复核（例如传统复制移动候选的第二意见、或人脸局部边界的补充定位），需配合阈值/场景门控和原图误响应检查，不能当通用局部检测器或 Agent 默认调用专家。")
    A("3. **文档和人脸检测是否仍需引入专用专家？** **文档明确仍然需要专用专家；人脸专用专家仍有验证价值但优先级低一档，CAT-Net 不能替代。** 文档：DocTamper 8 张 CAT 仅 1/8 hit（SCD_000006618，像素 IoU 0.060、F1 0.113，且该图 TruFor/PIM 都已命中），其余 7 张无高响应，未补回任何 TruFor/PIM 漏检；TruFor 3/8、PIM 4/8、三者均失败包含 FakeFlickr 3 张与 DocTamper Testing 全部4张（SCD_000006618 三者均命中，SCD_16343/6825 与 FCD_1820 至少一位现有专家命中），说明 0.56%–6.4% 小文字/数字编辑仍需要文档小文字专用专家（可结合高分辨率裁剪/OCR/版式一致性）。人脸：OpenForensics 上 CAT 6/8 hit 且有 49e 独有命中和多张高像素 IoU，可作为补充，但仍漏 3df15cfa0e、ff59b99687 两张，且 6fb0940e81 的 bbox 近全图、b84e7b9ff8 像素 IoU 仅0.012；TruFor 7/8（像素 F1 0.898）仍是最强，PIM 7/8（0.573）；因此 CAT 可作人脸复核候选，但若目标是多人脸逐脸或跨 GAN/Diffusion 泛化，后续 AIForge-Doc v2 与 FFHQ-FM 数据上的专用文档/人脸专家对照仍有必要，优先顺序仍是文档 > 人脸。\n")
    A("### 8.2 专家互补性与能力上限摘要\n")
    A("- **TruFor、PIM 均漏检，CAT-Net 正确定位**：1 张 —— `f8a7288a50d142989b93`（OpenForensics `Val/49e74a2806.jpg`，像素 IoU 0.926/F1 0.961）。")
    A("- **现有专家正确定位，CAT-Net 漏检**：14 张（详见 §6.2 表）：其中 10 张为 TruFor 与 PIM 均命中而 CAT 漏检，另 4 张为至少一位现有专家命中而 CAT 漏检。")
    A("- **CAT-Net 独有误报**：按图像级 any-high 口径为 **0/15**（因 TruFor/PIM 在15张未编辑图上均已有高响应）；但按像素级新增误响应，CAT 在 5 张未编辑图上产生现有并集之外的高响应像素（`e4b585043958b8eff1a9` FakeFlickr 1558753996 R、`3a0c3df5995babd37357` FakeFlickr 2313598755 R、`b705aa632ad2f04c3d70` FakeFlickr 516360813 G、`f1cb0849858f1f0b17c2` COVERAGE 24 R、`1feeab705e89f06968c9` COVERAGE 91 R），平均新增FP面积0.37%，最大 COVERAGE R24 为4.67%图像面积；0.75/0.9阈值下分别为3/1张、最大4.15%/0.42%。因此 CAT 不是“零误报”，其较低 any-high 率（5/15 vs 15/15）伴随少量局部新增误响应。")
    A("- **三者均正确/均失败（编辑图31，主阈值0.5）**：三者均命中（均正确定位）9/31；三者均失败（均漏检）7/31（FakeFlickr 3 + DocTamper 4）；其余为 BC- 10、B--2、-C-2、--K1。")
    A("- **潜在定位覆盖上限 vs Agent 实际**：专家能力上限（离线响应图）现有 TruFor∪PIM 23/31=74.2%，加入 CAT 后 24/31=77.4%（OpenForensics 7→8/8=100%，其余数据集无新增）；§14.171 Agent E 深判最终 suspicious_regions hit 仅 8/31=25.8%、局部标签 TP=8/31、FP=0/15、弃权10；D 快判无局部输出。双方差距说明：即使 CAT 有局部像素价值，若不改变 Agent 的调用/采纳/时机，也不能转化为 Agent 收益；本轮不接入 Agent，因此只报告专家能力上限。\n")

    A("### 8.3 限制与复核点\n")
    A("- 小样本：Pilot50 仅46主指标（R/G/T/E=10/5/26/5），各数据集 8–20 张；CORD 4 张无 GT；所有结论为方向性，不能外推为官方全量。")
    A("- CAT-Net 无官方图级分数；本报告只做像素/候选/定位诊断，不把峰值当图级概率；阈值0.5/0.75/0.9为实验诊断（官方无图像级阈值）。")
    A("- 运行显存：CAT 在官方配置 `CUDNN.BENCHMARK=true` 下 CUDA peak alloc 27.35GB、nvidia-smi peak 26.7GB（主要来自 cuDNN workspace），虽然 RTX4090 48GB 未 OOM，但比 TruFor/PIM 高很多，若并发/更大批量需重新评估；模型加载每批约1.4s计入总墙钟。")
    A("- 证据边界：CAT-Net 与 TruFor/PIM 均以离线缓存/原始响应图比较，未接入 Agent；TruFor/PIM 结果直接复用 §14.171 缓存，未重跑；B/C 的未编辑高响应与 CAT 的对齐口径已统一为原图 H×W。")
    A("- 后续：等待用户上传的 AIForge-Doc v2 与 FFHQ-FM GAN/Diffusion 数据后再做文档/人脸三局部专家专项；本轮完成后停止，不改 Agent/专家策略/权重，不 SFT，不合并 main。\n")
    A("## 9. 限制、交付与验证\n")
    A("- 限制：Pilot50 为小样本（46 主指标 + 4 CORD 观察），各数据集 8–20 张，结论仅作方向性；CAT-Net 为官方 IJCV 通用模型，未在本任务微调；无官方图级分数，峰值/高响应不能当作图级篡改概率；PIM 无可靠性图；定位沿用 bbox IoU≥0.1 口径，像素级指标按原图分辨率与 GT 掩码计算；CORD 无 GT；未重复运行多 seed/方差估计。")
    A("- 审核工作台（本地查看，含原图/GT掩码/热图，单独打包）：`sft_data/catnet_pilot50_14172_20261222/workbench/index.html` 与 `sft_data/catnet_pilot50_14172_20261222/catnet_pilot50_workbench_14172.zip`；含数据集/真值类型/阈值/命中组合/互补性标签筛选，逐图并排展示原图、GT 掩码、TruFor 异常/可靠性图、PIM 响应图、CAT-Net 热图/0.5掩码/候选及三方法定位指标。")
    A("- 原始测量：`CAT_net/batch{1,2}/records.json`、`records.jsonl`、`run_meta.json`、`progress.*`、`maps/`（对齐/原始 float32 npy 本地保存并按 `.gitignore` 不入 Git；热图 PNG、0.5 掩码 PNG 保留）。逐图 CSV、汇总 JSON 在 `analysis/`；报告 `REPORT.md`。")
    A("- 本轮未修改 Agent、TruFor/PIM 策略或权重，未接入 CAT-Net 到 Agent，未开展 SFT，未合并 main；等待用户复核。\n")
    text = "\n".join(lines) + "\n"
    out = EXP / "REPORT.md"
    out.write_text(text, encoding="utf-8")
    print(out, len(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
