#!/usr/bin/env python3
"""Render REPORT.md for §14.173 standardized eval30 + merged 80-image comparison."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STD = ROOT / "sft_data/eval30_standardized_14173_20261222"
A80 = STD / "analysis80"


def f(x, d=3):
    if x is None or x == "":
        return "N/A"
    if isinstance(x, bool):
        return "是" if x else "否"
    if isinstance(x, float):
        return f"{x:.{d}f}"
    try:
        if isinstance(x, str) and x not in ("N/A",):
            return f"{float(x):.{d}f}"
    except Exception:  # noqa: BLE001
        pass
    return str(x)


def pct(x, d=1):
    if x is None or x == "":
        return "N/A"
    try:
        return f"{100 * float(x):.{d}f}%"
    except Exception:  # noqa: BLE001
        return str(x)


def table(headers, rows):
    out = ["| " + " | ".join(str(h) for h in headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    return "\n".join(out)


def read_csv(p):
    with open(p, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    s80 = json.loads((A80 / "summary.json").read_text(encoding="utf-8"))
    ov = read_csv(A80 / "overall_metrics_by_cohort.csv")
    ovsub = read_csv(A80 / "overall_metrics_by_subset.csv")
    loc = read_csv(A80 / "local_metrics_by_cohort.csv")
    locsub = read_csv(A80 / "local_metrics_by_subset.csv")
    mapm = read_csv(A80 / "map_metrics_by_cohort_threshold.csv")
    mapsub = read_csv(A80 / "map_metrics_by_subset.csv")
    cost = read_csv(A80 / "cost_metrics_by_cohort.csv")
    pairs = read_csv(A80 / "aiforge_pairs.csv") if (A80 / "aiforge_pairs.csv").exists() else []
    scaling = read_csv(A80 / "probe_scaling_comparison.csv") if (A80 / "probe_scaling_comparison.csv").exists() else []
    scaling_sum = json.loads((A80 / "probe_scaling_summary.json").read_text(encoding="utf-8"))
    scaling_strat = read_csv(A80 / "scaling_stratified_metrics.csv") if (A80 / "scaling_stratified_metrics.csv").exists() else []
    agent = json.loads((A80 / "agent_behavior.json").read_text(encoding="utf-8"))
    catcomp = json.loads((A80 / "catnet_complementarity_summary.json").read_text(encoding="utf-8"))
    loc80 = json.loads((A80 / "localization_deep_80.json").read_text(encoding="utf-8"))
    preflight = {}
    for name in ("trufor_4", "catnet_4"):
        p = STD / "preflight" / name / "run_meta.json"
        if p.exists():
            preflight[name] = json.loads(p.read_text(encoding="utf-8"))
    lines = []
    A = lines.append
    A("# §14.173 新增30图六组独立评测与完整80图横向对照报告（2026-12-22）\n")
    A("- 分支：`codex/deep-investigation-audit`，未合并 main。复用 §14.171 Pilot50 与 §14.172 CAT-Net 结果，不重复推理原50图；新30图按统一标准输入执行六组 A PROBE → B TruFor → C PIM → F CAT-Net → D Agent 快判 → E Agent 深判。")
    A("- 本轮只做评测与分析，未接入新专家、未修改鉴伪策略/提示词/控制器/专家阈值/模型权重、未 SFT、未运行260/2000图、未合并 main。")
    A(f"- 完整80：主指标76张（Real 25 / Fake 51；局部 Tampered 46 / Not tampered 30）、CORD 4张仅观察；R25/G5/T41/E5。\n")

    A("## 1. 统一评测输入规范与超大图 OOM 修复\n")
    A("- 处理顺序：原始数据集图片 → 仅超限图片等比例缩放 → JPEG-q95 → 标准评测输入 → 所有专家与 MLLM；所有模型复用同一份标准输入，不再为 TruFor/CAT-Net 单独缩放。")
    A("- 参数：最大长边 2048；最大像素 2,359,296（2048×1152）；`scale=min(1, 2048/max(W,H), sqrt(2359296/(W*H)))`；仅缩小不放大；LANCZOS；JPEG quality=95、subsampling=2；超限图 GT 掩码最近邻同步缩放并保持二值 0/255 与 mask_kind。")
    A("- 可复用模块：`utils/standard_eval_input.py`（`standard_size`、`standardize_image_bytes`、`standardize_mask`、`resolve_diffusion_member`、`validate_standard_jpeg`、`sample_id_from_bytes`=SHA-256前20位）；重建脚本 `scripts/rebuild_eval30_standardized_14173.py`。后续260/2000图直接沿用。")
    A(f"- eval30 标准化：30张中确认 **{scaling_sum.get('n_resized')} 张超限**、{scaling_sum.get('n_unchanged')} 张未超限。超限图从 AIForge-Doc-v2.0.2.zip / FFHQ-FM test_jpg.zip 等原始档案按 `source_file/source_id` 重新读取，只缩放后编码一次 JPEG-q95（避免对已有 q95 二次压缩）；未超限16张直接复用原 JPEG 字节完全一致。标准化数据在 `dataset/eval30_standardized/`，原 `dataset/eval30/` 和旧运行结果保留。")
    A("- sample_id 映射：14张重缩放获得新 SHA-256 前20位 sample_id；16张未变保持原 ID；映射与缩放前后尺寸/掩码面积见 `dataset/eval30_standardized/standardization_manifest.csv`、`standardization_map.json`、实验目录 `manifests/standardization_map.json`。")
    A("- **OOM 修复**：首轮 B TruFor 批次在 6000×4000/6144×4096/5667×4534/4212×3649 等超大图上 CUDA OOM（4/15缺失导致整个批次异常无记录）；统一标准输入后所有图像长边≤2048、总像素≤2,359,296（新30实际最大长边1904、最大像素2,359,158）。预验证4张映射样本（f67a…→9e3ab…、e362…→1a4ee…、0807…→c5f20…、aca…→46335…）TruFor 4/4、CAT-Net 4/4 通过，峰值/耗时见本节下表。")
    A("- **批量异常处理**：未修改 TruFor/CAT-Net 官方模型/推理接口/阈值/鉴伪逻辑；通过统一预处理避免单图超限。现有批量协议：TruFor adapter 对批量中缺失 npz 抛 `TruForCUDAOutOfMemory`/RuntimeError；单专家 runner 已支持按 sample_id 续跑和成功样本的 `records.jsonl` 逐条落盘、每批失败记录 `failures.json`/`batch_error.json`；CAT-Net 逐图持久化 records/maps，重启自动跳过已完成 sample_id；缓存按图像哈希/输入文件匹配，标准输入哈希与缩放前不同，不复用旧缓存。")
    manifest = json.loads((STD / "manifests/standardization_manifest.json").read_text(encoding="utf-8"))
    A("- 14张重缩放样本逐图记录（旧 sample_id → 新 sample_id；尺寸；缩放；掩码面积保持）：")
    mtr = []
    for rec in manifest:
        if not rec.get("resized"):
            continue
        mtr.append([f"{rec.get('original_sample_id')}→{rec.get('new_sample_id')}", rec.get("dataset"),
                    rec.get("source_id") or "",
                    f"{rec.get('original_width')}×{rec.get('original_height')} → {rec.get('width')}×{rec.get('height')}",
                    f(rec.get("scale"), 4),
                    (f"{rec.get('mask_pixels_before')}→{rec.get('mask_pixels_after')}（{f(rec.get('mask_area_ratio_before'),4)}→{f(rec.get('mask_area_ratio_after'),4)}）"
                     if rec.get("mask_pixels_before") is not None else "—")])
    A(table(["旧→新 sample_id", "数据集", "source_id", "原始→标准尺寸", "scale", "GT掩码像素/面积比前→后"], mtr) + "\n")
    pf_rows = []
    for pname, model in (("trufor_4", "TruFor"), ("catnet_4", "CAT-Net")):
        rp = STD / "preflight" / pname / "records.json"
        if not rp.exists():
            continue
        rs = json.loads(rp.read_text(encoding="utf-8"))
        for r in rs:
            x = r.get("trufor") or r.get("catnet") or {}
            sz = r.get("image_size") or [None, None]
            h, w = sz[0], sz[1]
            if model == "CAT-Net":
                det = (f"infer {f(x.get('inference_s'), 3)}s / total {f(x.get('elapsed_s'), 3)}s; "
                       f"alloc {f(x.get('cuda_peak_allocated_mb'), 1)}MB")
            else:
                det = (f"batch {f(x.get('batch_elapsed_s'), 2)}s / mean {f(x.get('per_image_mean_s'), 3)}s/img; "
                       f"decision {x.get('local_decision')}")
            pf_rows.append([model, r.get("sample_id"), f"{w}×{h}", det])
    if pf_rows:
        A("- 预验证4张实际标准分辨率/耗时/显存：")
        A(table(["模型", "sample_id", "标准分辨率(W×H)", "实测耗时/显存"], pf_rows) + "\n")
    A("- 预验证结果：")
    A(table(["模型", "n", "批次总耗时s", "模型加载s", "per-image均值s", "nvidia-smi峰值MB", "成功"], [
        ["TruFor", 4, f((preflight.get("trufor_4") or {}).get("elapsed_s"), 2),
         f(((preflight.get("trufor_4") or {}).get("timings") or {}).get("model_load_s"), 2),
         f(((preflight.get("trufor_4") or {}).get("timings") or {}).get("per_image_mean_s"), 3),
         f(((preflight.get("trufor_4") or {}).get("gpu_summary") or {}).get("peak_used_mb"), 1), "4/4"],
        ["CAT-Net", 4, f((preflight.get("catnet_4") or {}).get("elapsed_s"), 2),
         f(((preflight.get("catnet_4") or {}).get("timings") or {}).get("model_load_s"), 2),
         "逐图0.49–2.56（见 records）",
         f(((preflight.get("catnet_4") or {}).get("gpu_summary") or {}).get("peak_used_mb"), 1), "4/4"],
    ]) + "\n")
    A("- 预验证4张实际标准分辨率/峰值显存/耗时详见 `preflight/{trufor_4,catnet_4}/records.json`、`run_meta.json`；正式评测复用其 records/cache。\n")

    A("## 2. 总体真假判断（原50 / 新30 / 完整80）\n")
    rows_tbl = []
    for r in ov:
        rows_tbl.append([r.get("cohort"), r.get("group"), r.get("n"),
                         r.get("correct"), r.get("error"), r.get("active_abstain"),
                         r.get("system_failure"), pct(r.get("accuracy")),
                         pct(r.get("non_abstain_accuracy")), pct(r.get("fake_recall")),
                         r.get("fake_detected"), r.get("fake_missed_n"),
                         pct(r.get("real_correct_rate")), r.get("real_fp"),
                         f(r.get("precision"), 3), f(r.get("f1"), 3),
                         f(r.get("balanced_accuracy"), 3)])
    A(table(["队列", "组", "n", "正确", "错误", "主动弃权", "系统失败", "Acc", "非弃权Acc",
             "Fake召回", "Fake检出", "Fake漏检(含弃权)", "Real正确率", "Real FP", "Fake P", "Fake F1", "BA"], rows_tbl) + "\n")
    A("- 注：always_fake 行在该表中无 abstain/error，作为基线；Accuracy=正确/n（弃权留分母），非弃权Acc=正确/(正确+错误)，Fake Recall=TP/全部Fake，Real正确率=TN/全部Real，BA=(Recall+TNR)/2，Precision行在 TP+FP 口径。")
    A("- 按数据集/任务类型/RGTE 的总体结果见 `analysis80/overall_metrics_by_subset.csv`；关键行摘要如下。\n")

    A("## 3. 局部编辑判断与定位\n")
    tr = []
    for r in loc:
        tr.append([r.get("cohort"), r.get("group"), r.get("n"), r.get("edited_n"), r.get("unedited_n"),
                   r.get("correct"), r.get("error"), r.get("active_abstain"),
                   pct(r.get("accuracy")), f(r.get("precision"), 3), f(r.get("recall"), 3),
                   f(r.get("f1"), 3), r.get("edited_detected"), r.get("unedited_fp"),
                   r.get("edited_abstain"), r.get("unedited_abstain"),
                   r.get("both_overall_and_local_correct")])
    A("### 3.1 B TruFor 官方决策 vs E 深判最终 local_manipulation\n")
    A(table(["队列", "组", "n", "编辑/未编辑", "正确", "错误", "主动弃权", "Acc", "P", "R", "F1",
             "编辑检出", "未编辑FP", "编辑弃权", "未编辑弃权", "总体&局部同对"], tr) + "\n")
    tr = []
    for r in mapm:
        if r.get("threshold") != "0.5":
            continue
        tr.append([r.get("cohort"), r.get("method"), r.get("edited_n"), r.get("unedited_n"),
                   f"{r.get('hit_n')}/{r.get('edited_n')} ({pct(r.get('hit_rate'))})",
                   f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                   f(r.get("micro_pixel_iou"), 3), f(r.get("micro_pixel_f1"), 3),
                   f(r.get("mean_bbox_iou"), 3),
                   f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')} ({pct(r.get('unedited_any_high_rate'))})",
                   pct(r.get("unedited_mean_high_fraction")), f(r.get("unedited_mean_peak"), 3)])
    A("### 3.2 局部专家响应图/定位（TruFor/PIM/CAT-Net，阈值0.5；无图级分数不构造分类）\n")
    A(table(["队列", "方法", "编辑n", "未编辑n", "编辑hit", "像素IoU macro", "像素F1 macro",
             "像素IoU micro", "像素F1 micro", "bbox IoU", "未编辑any-high", "未编辑高响应面积", "未编辑峰值均值"], tr) + "\n")
    tr = []
    for r in mapm:
        tr.append([r.get("cohort"), r.get("method"), r.get("threshold"),
                   f"{r.get('hit_n')}/{r.get('edited_n')} ({pct(r.get('hit_rate'))})",
                   f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                   f"{r.get('miss_hit_n')}/{r.get('edited_n')}", f"{r.get('miss_no_high_n')}/{r.get('edited_n')}",
                   f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')}",
                   pct(r.get("unedited_mean_high_fraction")), f(r.get("unedited_mean_peak"), 3)])
    A("### 3.3 阈值敏感性（0.5/0.75/0.9）\n")
    A(table(["队列", "方法", "阈值", "编辑hit", "macro IoU", "macro F1", "编辑漏检hit", "编辑无高响应",
             "未编辑any-high", "未编辑高响应面积", "未编辑峰值均值"], tr) + "\n")
    A(f"- E 深判 suspicious_regions 定位（全80编辑46）：hit={loc80.get('E_deep',{}).get('hit_n')}/{loc80.get('E_deep',{}).get('n')}（{pct(loc80.get('E_deep',{}).get('hit_rate'))}），非空率 {pct(loc80.get('E_deep',{}).get('nonempty_rate'))}，bbox/mask IoU 非空 {f(loc80.get('E_deep',{}).get('iou_bbox_mean_nonempty'))}/{f(loc80.get('E_deep',{}).get('iou_mask_mean_nonempty'))}。\n")

    A("## 4. 分数据集、任务类型与真实性类别结果\n")
    # top-level summary rows from overall subset full80 dataset + local/map full80 dataset
    tr = []
    seen = set()
    for r in ovsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "dataset" and r.get("group") in ("A", "D", "E"):
            key = (r.get("subset_value"), r.get("group"))
            if key in seen: continue
            seen.add(key)
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), pct(r.get("fake_recall")), r.get("real_fp"),
                       r.get("active_abstain"), f(r.get("f1"), 3)])
    A("### 4.1 全80按数据集总体（A/D/E）\n")
    A(table(["数据集", "组", "n", "正确", "Acc", "Fake召回", "Real FP", "主动弃权", "F1"], tr) + "\n")
    tr = []
    for r in locsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "dataset" and r.get("group") in ("B", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), pct(r.get("accuracy")),
                       f(r.get("precision"), 3), f(r.get("recall"), 3), f(r.get("f1"), 3),
                       r.get("edited_detected"), r.get("unedited_fp"), r.get("active_abstain")])
    A("### 4.2 全80按数据集局部（B/E）\n")
    A(table(["数据集", "组", "n", "Acc", "P", "R", "F1", "编辑检出", "未编辑FP", "弃权"], tr) + "\n")
    tr = []
    for r in mapsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "dataset" and r.get("threshold") == "0.5":
            tr.append([r.get("subset_value"), r.get("method"), f"{r.get('hit_n')}/{r.get('edited_n')}",
                       f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                       f(r.get("mean_bbox_iou"), 3),
                       f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')}"])
    A("### 4.3 全80按数据集局部专家响应/定位（阈值0.5）\n")
    A(table(["数据集", "方法", "编辑hit", "像素IoU", "像素F1", "bbox IoU", "未编辑any-high"], tr) + "\n")
    tr = []
    for r in ovsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "task_type" and r.get("group") in ("A", "D", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), pct(r.get("fake_recall")), r.get("real_fp"),
                       r.get("active_abstain")])
    A("### 4.4 全80按任务类型（document/face/natural_image_edit/privacy_observation）\n")
    A(table(["任务类型", "组", "n", "正确", "Acc", "Fake召回", "Real FP", "弃权"], tr) + "\n")
    tr = []
    for r in ovsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "truth_group" and r.get("group") in ("A", "D", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), pct(r.get("fake_recall")), r.get("real_fp"),
                       r.get("active_abstain")])
    A("### 4.5 全80按真实性类别 R/G/T/E\n")
    A(table(["类别", "组", "n", "正确", "Acc", "Fake召回", "Real FP", "弃权"], tr) + "\n")
    tr = []
    for r in locsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "task_type" and r.get("group") in ("B", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), pct(r.get("accuracy")),
                       f(r.get("precision"), 3), f(r.get("recall"), 3), f(r.get("f1"), 3),
                       r.get("edited_detected"), r.get("unedited_fp"), r.get("active_abstain")])
    A("### 4.4b 全80按任务类型局部（B/E）\n")
    A(table(["任务类型", "组", "n", "Acc", "P", "R", "F1", "编辑检出", "未编辑FP", "弃权"], tr) + "\n")
    tr = []
    for r in mapsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "task_type" and r.get("threshold") == "0.5":
            tr.append([r.get("subset_value"), r.get("method"), f"{r.get('hit_n')}/{r.get('edited_n')}",
                       f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                       f(r.get("mean_bbox_iou"), 3), f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')}"])
    A("### 4.4c 全80按任务类型局部专家（阈值0.5）\n")
    A(table(["任务类型", "方法", "编辑hit", "像素IoU", "像素F1", "bbox IoU", "未编辑any-high"], tr) + "\n")
    tr = []
    for r in locsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "truth_group" and r.get("group") in ("B", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), pct(r.get("accuracy")),
                       f(r.get("precision"), 3), f(r.get("recall"), 3), f(r.get("f1"), 3),
                       r.get("edited_detected"), r.get("unedited_fp"), r.get("active_abstain")])
    A("### 4.5b 全80按真实性类别局部（B/E）\n")
    A(table(["类别", "组", "n", "Acc", "P", "R", "F1", "编辑检出", "未编辑FP", "弃权"], tr) + "\n")
    tr = []
    for r in mapsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "truth_group" and r.get("threshold") == "0.5":
            tr.append([r.get("subset_value"), r.get("method"), f"{r.get('hit_n')}/{r.get('edited_n')}",
                       f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                       f(r.get("mean_bbox_iou"), 3), f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')}"])
    A("### 4.5c 全80按真实性类别局部专家（阈值0.5）\n")
    A(table(["类别", "方法", "编辑hit", "像素IoU", "像素F1", "bbox IoU", "未编辑any-high"], tr) + "\n")
    # extension30 dataset details
    tr = []
    for r in ovsub:
        if r.get("cohort") == "extension30" and r.get("subset_type") == "dataset" and r.get("group") in ("A", "D", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), pct(r.get("fake_recall")),
                       pct(r.get("real_correct_rate")), r.get("real_fp"), r.get("active_abstain"),
                       r.get("fake_detected"), r.get("fake_missed_n")])
    A("### 4.6 新增30图按三个数据集总体（A/D/E）\n")
    A(table(["数据集", "组", "n", "正确", "Acc", "Fake召回", "Real正确率", "Real FP", "弃权", "Fake检出", "Fake漏检"], tr) + "\n")
    tr = []
    for r in locsub:
        if r.get("cohort") == "extension30" and r.get("subset_type") == "dataset" and r.get("group") in ("B", "E"):
            tr.append([r.get("subset_value"), r.get("group"), r.get("n"), pct(r.get("accuracy")),
                       f(r.get("precision"), 3), f(r.get("recall"), 3), f(r.get("f1"), 3),
                       r.get("edited_detected"), r.get("unedited_fp"), r.get("edited_abstain"), r.get("unedited_abstain")])
    A("### 4.7 新增30图按数据集局部（B/E）\n")
    A(table(["数据集", "组", "n", "Acc", "P", "R", "F1", "编辑检出", "未编辑FP", "编辑弃权", "未编辑弃权"], tr) + "\n")
    tr = []
    for r in mapsub:
        if r.get("cohort") == "extension30" and r.get("subset_type") == "dataset" and r.get("threshold") == "0.5":
            tr.append([r.get("subset_value"), r.get("method"), f"{r.get('hit_n')}/{r.get('edited_n')}",
                       f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                       f(r.get("mean_bbox_iou"), 3),
                       f"{r.get('unedited_any_high_n')}/{r.get('unedited_n')}",
                       pct(r.get("unedited_mean_high_fraction"))])
    A("### 4.8 新增30图按数据集局部专家响应/定位（阈值0.5）\n")
    A(table(["数据集", "方法", "编辑hit", "像素IoU", "像素F1", "bbox IoU", "未编辑any-high", "未编辑高响应面积"], tr) + "\n")
    tr = []
    for r in mapsub:
        if r.get("cohort") == "full80" and r.get("subset_type") == "mask_kind" and r.get("threshold") == "0.5":
            tr.append([r.get("subset_value"), r.get("method"), f"{r.get('hit_n')}/{r.get('edited_n')}",
                       f(r.get("macro_pixel_iou"), 3), f(r.get("macro_pixel_f1"), 3),
                       f(r.get("mean_bbox_iou"), 3)])
    A("### 4.9 按 mask_kind（矩形编辑/人脸区域/request/forged/text；全80编辑图，阈值0.5）\n")
    A(table(["mask_kind", "方法", "hit", "像素IoU", "像素F1", "bbox IoU"], tr) + "\n")

    A("## 5. 审核工作台与标准数据包\n")
    A("- 新版30图标准评测数据包：`sft_data/eval30_standardized_14173_20261222/eval30_standardized_14173.zip`（对应目录 `dataset/eval30_standardized/`）。")
    A("- 完整80图标准评测数据包：`sft_data/eval30_standardized_14173_20261222/eval80_standardized_14173.zip`（目录 `dataset/eval80_standardized/`）。")
    A("- 完整80图审核工作台：`sft_data/eval30_standardized_14173_20261222/workbench80/index.html`；zip `eval80_workbench_14173.zip`。")
    A("- 工作台逐图展示：标准输入图片/GT掩码/叠加、原始与标准分辨率及缩放标记、PROBE分数及旧→新变化、TruFor异常/可靠性图、PIM/CAT-Net响应图与候选、快判/深判实际调用顺序/事件/trace证据/关键报告与独立synthesis、弃权原因和空间审计；支持按数据集、真假(Real/Fake)、真实性类别(R/G/T/E)、来源队列、专家漏检、Agent误判、弃权与阈值筛选。")
    A("- 保存完整 records/traces/缓存（可复现）/逐图CSV/运行配置/统计报告；原始新增数据集/标准输入/zip/工作台按 gitignore 保留云端不入 Git。\n")

    A("## 6. 新增30图专项分析\n")
    A("### 6.1 AIForge-Doc-v2（6对真实/编辑文档）逐对响应变化\n")
    if pairs:
        tr = []
        for p in pairs:
            tr.append([p.get("source_id"), p.get("notes"),
                       f"{p.get('real_sample_id')}→{p.get('edit_sample_id')}",
                       f"{p.get('PROBE_real_score')}→{p.get('PROBE_edit_score')} ({f(p.get('PROBE_delta'),3)})",
                       f"{p.get('TruFor_real_score')}→{p.get('TruFor_edit_score')} ({f(p.get('TruFor_delta'),3)})",
                       f"{p.get('TruFor_edit_decision')}/{p.get('TruFor_edit_hit')}",
                       f"{p.get('PIM_real_peak')}→{p.get('PIM_edit_peak')} ({f(p.get('PIM_peak_delta'),3)})",
                       f"{p.get('CAT_real_peak')}→{p.get('CAT_edit_peak')} ({f(p.get('CAT_peak_delta'),3)})",
                       f"{p.get('D_real_verdict')}→{p.get('D_edit_verdict')}",
                       f"{p.get('E_real_verdict')}/{p.get('E_real_local')}→{p.get('E_edit_verdict')}/{p.get('E_edit_local')}"])
        A(table(["source_id", "notes", "real→edit sample_id", "PROBE real→edit(Δ)", "TruFor real→edit(Δ)",
                 "TruFor编辑判/命中", "PIM peak real→edit(Δ)", "CAT peak real→edit(Δ)",
                 "D快判 real→edit", "E深判 real→edit"], tr) + "\n")
    A("- 文档任务合计20张（AIForge-Doc-v2 12 + DocTamper 8；6 Real / 14 Fake+edit）：总体 A 6/20(30.0%，Fake召回0/14)、D 7/20(35.0%，Fake召回1/14=7.1%)、E 6/20(30.0%，Fake召回0/14)；局部 B TP5/FP2/14编辑（P .714/R .357/F1 .476），E 局部 TP0/14、编辑主动弃权4/14；专家定位 TruFor 7/14、PIM 5/14、CAT-Net 2/14，TruFor 文档像素F1 .269。文档域整体远低于自然图像编辑域，是当前最明显的泛化短板。\n")
    A("- **AIForge-Doc-v2 vs DocTamper 检测差异**：")
    A("  - AIForge-Doc-v2 12张（6对 real/edit）：A 6/12（全部判Real）、D 7/12（仅1/6编辑判Fake）、E 总体6/12（0/6编辑检出）；B 局部 TP4/FP2（F1 .667）；专家定位 TruFor 4/6（像素macro IoU .412/F1 .500）、PIM 1/6（.046/.081）、CAT 1/6（.310/.366）；E 局部 TP0/6（编辑2张主动弃权：wildreceipt_9823b1 779d、xfund_00011 93db；另4张判 Real/Not tampered）。AIForge相对DocTamper更容易出现可检测的TruFor编辑信号。")
    A("  - DocTamper 8张（全部编辑，无未编辑对照）：A/D/E 总体全部0/8命中；B 仅1/8判 Tampered（F1 .222）；专家定位 TruFor 3/8（macro IoU .056/F1 .095）、PIM 4/8（.012/.024）、CAT 1/8（.007/.014，仅SCD_618且B/P亦命中）；E 局部 TP0/8、编辑主动弃权2/8；小文字/细微编辑在B/C/F和Agent端均未转化为有效检出。")
    A("  - 6对变化：xfund_00720（a913→18fc）与 xfund_00011（e080→93db）两对均为重缩放文档（2480×3508→1291×1827），PROBE/TruFor/PIM/CAT 编辑前后几乎完全不变（TruFor .066→.066、.062→.062；CAT .121→.121、.172→.172），所有专家对 xfund 均失败；wildreceipt_9823（e84a→779d）TruFor .125→.753（Δ+.628，B判Tampered且hit），D由Real→Fake，但E未采纳（局部Uncertain）；wildreceipt_b1feb（bb29→7a27）TruFor .336→.999（Δ+.663，B hit，像素F1 .877），PIM 亦 hit，CAT .719→1.000（Δ+.281，像素IoU .885/F1 .939），但D/E均判 Real/Not tampered（强证据未采纳）；sroie_X51007339（8fa8→d63c）TruFor .618→.915（真实图已误报Tampered，编辑判Tampered/hit，像素F1 .634），D/E均Real/Not tampered；sroie_X51005757（ba15→3c8f）TruFor .761→.991（同样真实图已Tampered，编辑hit，像素F1 .878），CAT 编辑像素F1 .835但bbox未命中，D/E均Real/Not tampered。PIM 对6对的 real→edit 峰值几乎不变（Δ0至+.063），无法靠峰值区分编辑；CAT仅b1feb bbox命中，sroie高像素响应但bbox过粗未命中。")
    A("  - 结论：文档检测差异主要是“AIForge的TruFor局部强信号可被B捕获但D/E不采纳，DocTamper连专家定位都极弱”；文档域需要专用文档/文字篡改专家与OCR/版式一致性校验，现有人脸/自然图导向模型和CAT-Net不足。\n")
    A("### 6.2 人脸专项：OpenForensics / FFHQ-FM-GAN / FFHQ-FM-Diffusion\n")
    A("- 人脸任务合计26张（OpenForensics 8 + FFHQ-FM-GAN 10 + FFHQ-FM-Diffusion 8；局部编辑17/未编辑9）：总体 A 10/26(38.5%，Fake召回1/17=5.9%)、D 16/26(61.5%，Fake召回8/17=47.1%)、E 14/26(53.8%，Fake召回6/17=35.3%)；局部 B TP11/FP1（P .917/R .647/F1 .759），E 局部 TP5/FP0/编辑弃权5/17（R .294/F1 .455）；专家定位 TruFor 12/17（像素F1 .611）、PIM 15/17（.529）、CAT 6/17（.274）。三类人脸数据差异显著：")
    A("  - **OpenForensics（原50，8张全为编辑人脸）**：A 0/8（全部Real）；D 6/8、E 4/8；B 局部 8/8（TP8/FP0）；E 局部 TP4/8、2张主动弃权、2张错误；专家定位 TruFor 7/8（像素macro IoU .819/F1 .898）、PIM 7/8（.464/.573）、CAT 6/8（.544/.582）。这是人脸中专家最强的一组，但E仍只采纳4/8，说明即使用户目标清晰、专家信号强，MLLM采纳/弃权仍是瓶颈。")
    A("  - **FFHQ-FM-GAN（新30，5 Real/5编辑，10张全部重缩放6000×4000/6144×4096等→1252~1881px）**：A 5/10（全部Real，编辑0/5检出）；D 6/10、E 6/10（均只检出1/5编辑）；B 局部 TP2/FP0（F1 .571）；E 局部 TP1/5、编辑主动弃权2/5、错误2/5；专家定位 TruFor 3/5（像素macro F1 .481）、PIM 4/5（.500）、CAT 0/5（0/0，未编辑any-high 2/5）。GAN人脸整体弱，且全组经过统一重缩放/q95重编码，DCT/高频生成痕迹可能受影响，不能与未缩放组直接等价比。")
    A("  - **FFHQ-FM-Diffusion（新30，4 Real/4编辑，8张未缩放）**：A 5/8（4 Real全对 + 1/4编辑9d6得Fake .913）；D 4/8、E 4/8（均1/4编辑检出；E另有3张Real对+1张Real弃权）；B 局部 TP1/FP1（F1 .333）；E 局部 TP0/4（4张编辑均未判对，未编辑1张弃权）；专家定位 TruFor 2/4（像素macro F1 .199）、PIM 4/4（.475）、CAT 0/4（0/0，未编辑any-high 1/4）。Diffusion上PIM局部响应覆盖4/4但精度/bbox有限，B仅1/4；Agent未调用PIM（C uncalled potential 8）导致线索浪费。")
    A("  - 结论：人脸泛化呈“OpenForensics可用但采纳不足；FFHQ GAN/Diffusion弱且依赖内容/预处理”；PROBE对人脸编辑几乎无图级检出（face任务A仅1/17），TruFor/PIM各有局部覆盖但未稳定转化为D/E结果。不能称为稳健跨域人脸泛化。\n")

    A("## 7. 统一预处理影响（14张重缩放）\n")
    A(f"- PROBE 缩放前后（14张）：均值绝对变化 {f(scaling_sum.get('resized_mean_abs_delta'),4)}，中位数 {f(scaling_sum.get('resized_median_abs_delta'),4)}，最大 {f(scaling_sum.get('resized_max_abs_delta'),4)}；升高 {scaling_sum.get('n_score_increased')} 张、降低 {scaling_sum.get('n_score_decreased')} 张；分档改变 {scaling_sum.get('n_band_changed')} 张；跨真假阈值/决策改变 {scaling_sum.get('n_decision_changed')} 张；未缩放16张分数完全一致={scaling_sum.get('unchanged_score_identical')}。")
    if scaling_sum.get("decision_changed_ids"):
        A(f"- 决策改变样本ID：{scaling_sum.get('decision_changed_ids')}")
    A("- 逐图对比见 `analysis80/probe_scaling_comparison.csv`；新版标准输入下 resized/unchanged 分层指标见 `analysis80/scaling_stratified_metrics.csv`。")
    tr = []
    for r in scaling_strat:
        if r.get("table") == "overall":
            tr.append([r.get("strata"), "overall", r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), pct(r.get("fake_recall")), r.get("real_fp"), r.get("active_abstain")])
    for r in scaling_strat:
        if r.get("table") == "local":
            tr.append([r.get("strata"), "local", r.get("group"), r.get("n"), r.get("correct"),
                       pct(r.get("accuracy")), f(r.get("f1"), 3), r.get("edited_detected"),
                       r.get("unedited_fp"), r.get("active_abstain")])
    for r in scaling_strat:
        if r.get("table") == "map":
            tr.append([r.get("strata"), "map", r.get("method"), r.get("edited_n"),
                       r.get("hit_n"), pct(r.get("hit_rate")), f(r.get("macro_pixel_f1"), 3),
                       r.get("unedited_any_high_n"), ""])
    A(table(["分层", "表", "组/方法", "n", "正确/hit", "Acc/hit率", "Fake召回/F1/像素F1", "RealFP/编辑检出/未编辑any-high", "弃权"], tr) + "\n")
    A("- 预处理影响解读：14张重缩放样本全部来自 FFHQ-FM-GAN（10张）与 AIForge-Doc-v2（4张 xfund），没有未缩放同源对照（其余16张为AIForge 8张、FFHQ-Diffusion 8张），因此 resized/unchanged 分层结果混杂数据集/内容差异，不能当作纯因果处理效应。可确认的是：PROBE 对缩放敏感（13/14分数下降，均值|Δ|=.0618，最大 .3158，ACA 从 .6269/Fake 降到 .3110/Real，少判对1张）；重编码会改变 JPEG DCT/量化表与重采样边缘，CAT-Net（真实 DCT 输入）在 resized 上 0/7 命中、未缩放 1/8（唯一命中为AIForge b1feb编辑，像素IoU .885/F1 .939），TruFor/PIM 在 resized 的 hit 3/7、4/7 低于未缩放 6/8、5/8；图级 A/D/E 在 resized 为 50.0%/57.1%/57.1%，未缩放为 56.2%/56.2%/50.0%。故后续解释跨队列差异必须保留“是否缩放”标记，不将差异全部归因于数据域。\n")

    A("## 8. CAT-Net 补充能力与 Agent 行为\n")
    A("### 8.1 CAT-Net 相对 TruFor/PIM 的互补性\n")
    c_old = (catcomp.get("original50") or {}).get("edited_31") or {}
    c_new = (catcomp.get("extension30") or {}).get("edited_15") or {}
    tr = []
    for label, c in (("原50编辑31", c_old), ("新30编辑15", c_new)):
        tr.append([label, c.get("existing_both_miss_cat_hit_n"), c.get("existing_at_least_one_hit_cat_miss_n"),
                   c.get("all_three_hit_n"), c.get("all_three_miss_n"),
                   (c.get("coverage_overall") or {}).get("existing_union_hit_n"),
                   (c.get("coverage_overall") or {}).get("all_union_hit_n")])
    A(table(["子集", "双专家均漏CAT命中", "现有命中CAT漏", "三者均命中", "三者均失败",
             "现有并集hit", "加CAT并集hit"], tr) + "\n")
    A("- 全80编辑46：TruFor∪PIM hit 35/46（76.1%），加入CAT 36/46（仅+1，仍为原50 OpenForensics f8a7288a50d142989b93）；新30编辑15 CAT仅1/15且不增加现有并集（12→12）；三者均失败10/46。CAT像素 macro IoU/F1 .191/.211，未编辑 any-high 12/30（高响应面积 .49%，峰值均值 .433），不是零误报；DOC/GAN/Diffusion 域 hit 0-1/6~8，COVERAGE forged 3/5、OpenForensics 6/8。成本方面权重915.5MB、峰值显存约26-27GB、单图0.887-1.690s，均高于TruFor/PIM且无图级分。结论：不适合作为默认第四专家接入Agent，仅考虑特定场景（复制移动/部分人脸目标区）门控复核。\n")
    A("### 8.2 Agent 首调/调用/补测/采纳与弃权\n")
    ts = agent["tool_summary"].get("full80", {})
    tr = []
    for group in ("D_fast", "E_deep"):
        x = ts.get(group) or {}
        tr.append([group, json.dumps(x.get("first_tool"), ensure_ascii=False),
                   json.dumps(x.get("expert_tool_executions"), ensure_ascii=False),
                   x.get("expert_calls_total"), x.get("pim_called_n"),
                   json.dumps(x.get("request_trigger_counts"), ensure_ascii=False),
                   x.get("autonomous_addition_n"), x.get("last_check_retest_n"),
                   x.get("format_retries_total"), x.get("synthesis_completed_n")])
    A(table(["组", "首调", "工具执行", "总调用", "PIM调用", "触发来源", "自主追加", "LAST CHECK补测",
             "格式重试", "独立synthesis完成"], tr) + "\n")
    A("- 证据采纳/归因计数（合并原50+新30）：")
    errc = agent.get("error_attribution_counts") or {}
    A(table(["归因计数项", "全80数值"], [[k, errc[k]] for k in sorted(errc)]) + "\n")
    A(f"- 证据采纳/归因计数（JSON）：`{json.dumps(errc, ensure_ascii=False)}`")
    A("#### 8.2.1 三类关键瓶颈拆分（编辑46张口径；多标签，同一图可能同时计入）")
    gaps = errc
    A(table(["瓶颈类别", "指标", "全80数值", "口径"], [
        ["专家未定位/定位错误", "expert_issue:no_expert_detection", gaps.get("expert_issue:no_expert_detection", 0), "编辑图 TruFor/PIM 候选均未命中且无高响应"],
        ["专家未定位/定位错误", "expert_issue:high_response_but_localization_wrong", gaps.get("expert_issue:high_response_but_localization_wrong", 0), "TruFor/PIM 有高响应但候选 bbox 未命中真值"],
        ["专家定位正确但 MLLM 未采纳", "E_delivered_expert_hit_not_adopted", gaps.get("E_delivered_expert_hit_not_adopted", 0), "E 实际投递候选命中真值但最终局部未形成空间采纳"],
        ["专家定位正确但 MLLM 未采纳", "strong_hit_not_adopted_E", gaps.get("strong_hit_not_adopted_E", 0), "存在命中真值的强候选但 E 未判局部 Tampered/未采纳"],
        ["专家定位正确但 MLLM 未采纳", "E_delivered_strong_not_adopted", gaps.get("E_delivered_strong_not_adopted", 0), "E 可见强证据图数中未采纳（分子）"],
        ["未调用合适专家", "E_uncalled_trufor_would_hit", gaps.get("E_uncalled_trufor_would_hit", 0), "TruFor 离线候选命中但 E 全程未调用 trufor"],
        ["未调用合适专家", "E_uncalled_pim_would_hit", gaps.get("E_uncalled_pim_would_hit", 0), "PIM 离线候选命中但 E 全程未调用 pim"],
        ["未调用合适专家", "D_uncalled_trufor_would_hit", gaps.get("D_uncalled_trufor_would_hit", 0), "D 快判未调用 TruFor 但离线候选命中"],
        ["未调用合适专家", "D_uncalled_pim_would_hit", gaps.get("D_uncalled_pim_would_hit", 0), "D 快判未调用 PIM 但离线候选命中"],
    ]) + "\n")
    A(f"- 编辑46张中 TruFor/PIM 至少一候选命中：{json.dumps(agent.get('evidence'), ensure_ascii=False)}")
    A(f"- 逐图专家命中/采纳（全80编辑46）：现有 TruFor或PIM命中 {agent['evidence'].get('existing_trufor_or_pim_hit_n')}/46，双专家均漏 {agent['evidence'].get('existing_both_miss_n')}/46；双专家均漏且CAT命中 {agent['evidence'].get('existing_both_miss_cat_hit_n')}；现有命中但E深判局部未判对 {agent['evidence'].get('existing_hit_but_e_local_not_correct_n')}；E深判局部正确 {agent['evidence'].get('e_local_correct_n')}/76，局部主动弃权 {agent['evidence'].get('e_local_active_abstain_n')}/76。")
    A(f"- 总体 Uncertain：{agent['abstention']['overall'].get('total_abstain')}（主动{agent['abstention']['overall'].get('active_abstain')}/系统{agent['abstention']['overall'].get('system_failure')}）；primary={json.dumps(agent['abstention']['overall'].get('primary_reason_counts'), ensure_ascii=False)}；sub={json.dumps(agent['abstention']['overall'].get('subreason_counts'), ensure_ascii=False)}；upper={json.dumps(agent['abstention']['overall'].get('upper_category_counts'), ensure_ascii=False)}。")
    A(f"- 局部 Uncertain：{agent['abstention']['local'].get('total_abstain')}（主动{agent['abstention']['local'].get('active_abstain')}/系统{agent['abstention']['local'].get('system_failure')}）；primary={json.dumps(agent['abstention']['local'].get('primary_reason_counts'), ensure_ascii=False)}；sub={json.dumps(agent['abstention']['local'].get('subreason_counts'), ensure_ascii=False)}；assessment={json.dumps(agent['abstention']['local'].get('assessment_counts'), ensure_ascii=False)}。")
    A("### 8.3 成本对照\n")
    tr = []
    for r in cost:
        if r.get("group") not in ("A", "B", "C", "F", "D", "E"):
            continue
        tr.append([r.get("cohort"), r.get("group"), r.get("n"), f(r.get("total_wall_s"), 2),
                   f(r.get("per_image_wall_s"), 3), f(r.get("throughput_images_per_hour"), 1),
                   f(r.get("peak_vram_mb"), 1), f(r.get("weights_size_mb"), 1),
                   r.get("expert_calls_total"), r.get("pim_called_n"),
                   r.get("format_retries_total"), r.get("synthesis_completed_n")])
    A(table(["队列", "组", "n", "总墙钟s", "单图摊销s", "图/h", "峰值显存MB", "权重MB",
             "总调用", "PIM调用", "格式重试", "synthesis"], tr) + "\n")
    A("- 分队列/分批次耗时与配置见 `analysis80/cost_metrics_by_cohort.csv`；原50使用 §14.171/§14.172 原配置与缓存；新30使用标准输入、A/B/C建立的新缓存、D/E复用；B/F含预验证4张复用（预验证耗时见§1）。\n")

    A("## 9. 限制与交付\n")
    A("- 小样本：新增30（AIForge-Doc-v2 12、FFHQ-FM-GAN 10、FFHQ-FM-Diffusion 8；Real15/Fake15；局部Tampered15/Not15），汇总80/76主指标亦为有限样本；结论为方向性，不将局部结果外推为官方全量。")
    A("- 预处理影响：14张超限图经过 LANCZOS 缩放与 JPEG-q95 重编码，会改变原始 JPEG DCT/量化痕迹；取证专家（尤其 CAT-Net/依赖压缩痕迹的方法）响应可能变化；未超限16张字节不变，原50图未变。")
    A("- PIM/CAT-Net 无官方图级分数，响应图统计与图级分类分开；PIM 的 512 输入缩放为模型内部固定行为；CAT-Net 仅独立评测、不接入 Agent；D 快判无局部输出。")
    A("- 原50与新30评测日期/缓存不同但模型、权重、阈值、提示词、控制器与鉴伪策略一致；新30 D/E 运行于标准输入；完整80各项按相同口径离线汇总。")
    A("- 文件与路径见 §5；测试、提交与推送记录见操作日志及最终回复；本轮完成后停止，等待复核。\n")
    A("## 10. 最终结论（待填入最终核对）\n")
    A("### 10.1 五个问题的明确回答\n")
    A("1. **OOM 是否解决、统一输入规范能否用于后续260/2000图？** 已解决。首轮未标准化时30张中14张超限（最大6000×4000/6144×4096/5667×4534/4212×3649等），旧 B TruFor batch1 15张中4张缺失npz，adapter报 `TruForCUDAOutOfMemory`（0 records；缺失4/15）。统一标准输入后30张实际最大长边1904、最大像素2,359,158（限制2048/2,359,296），预验证4张 TruFor 4/4（batch 12.26s/均值2.596s每图/nvidia-smi峰值7618MB）、CAT 4/4（9.51s、加载1.58s、逐图0.49-2.56s、峰值27138MB），正式 A→B→C→F→D→E 全部30/30、0失败、0 OOM；D新30峰值显存41499MB、E新30峰值49091MB（接近48GB上限但未OOM）。`utils/standard_eval_input.py` 已模块化并测试，可用于后续260/2000；但必须从原始档案读取、保留sample_id映射/哈希/缩放标记，若某模型仍OOM先报告具体样本尺寸/峰值显存/已完成进度，不擅自继续降分辨率。注意重编码会改变DCT/压缩痕迹，旧50图未重编码，跨队列解释需注明。")
    A("2. **文档/人脸实际泛化能力？** 有限且不均衡。文档任务全80（20张）总体 A/D/E 仅30.0%/35.0%/30.0%，局部B F1 .476、E局部TP0/14；DocTamper 8/8在所有组几乎全灭（专家hit TruFor3/PIM4/CAT1，B TP1，D/E0），AIForge局部TruFor可达4/6且配对有强响应（Δ+.23~+.66），但xfund2对全失败、sroie真实图有TruFor误报，D/E几乎不产出局部Tampered。人脸任务（26张）总体A/D/E 38.5%/61.5%/53.8%，OpenForensics B局部8/8、TruFor像素F1 .898但E仅4/8；FFHQ-FM-GAN与Diffusion的A几乎全判Real，B局部各2/5与1/4、E局部各1/5与0/4，TruFor/PIM局部有响应但精度/采纳不足（GAN全组重缩放需考虑预处理影响）。因此现状不能视为稳健跨域泛化：文档弱项最突出，人脸仅OpenForensics较可用，GAN/Diffusion泛化弱。")
    A("3. **CAT-Net 是否值得接入，是否继续测试 DTD/人脸专用专家？** CAT-Net 不建议作为默认第四位专家接入Agent：全80编辑46 hit 11/46（23.9%，新30仅1/15；旧50 10/31），现有TruFor∪PIM已命中35/46，CAT只新增1/46（原50 OpenForensics f8a7288a50d142989b93；新30并集12→12无新增），三者均失败10/46；像素macro F1 .211、未编辑any-high 12/30（.49%面积，不是零误报）；权重915.5MB、峰值显存26-27GB、单图0.887~1.690s，成本高且无图级分。仅适合特定场景（COVERAGE forged/部分OpenForensics目标区）门控复核，不接入主流程。文档专用/DTD类专家明确值得继续测试（DocTamper8/8总体0命中、TruFor/PIM定位3/8与4/8、局部B仅1/8，最需要专用文字/版式/OCR一致性专家）；人脸专用专家也值得在FFHQ-FM GAN/Diffusion（当前弱于OpenForensics）继续验证，优先级文档>人脸。")
    A("4. **瓶颈是专家检测、MLLM采纳、主动调查还是过度弃权？** 最大可修复瓶颈是MLLM证据采纳与调查时序/路由，其次才是专家定位与过度弃权。(a) 采纳：编辑46中TruFor/PIM至少一候选命中35/46（76.1%），但E深判局部仅TP9/46，`existing_hit_but_e_local_not_correct=27`；E可见强证据14张中采纳6、未采纳8；已投递命中但未空间采纳`E_delivered_expert_hit_not_adopted=18`；新增30编辑15中E仅TP1但专家hit12/15、强证据3张全未采纳（如AIForge 7a27 TruFor .999、3c8f .991、GAN 784c；DocTamper/B仍弱点），甚至出现“专家强响应但判Real/Not tampered”。(b) 主动调查/路由：E 75/76张在首次局部测量前已产生首verdict，靠LAST CHECK补测75/76（82次retest），D 75/76同样过早；E全程80/80调用TruFor但只5/80调用PIM，未调用PIM的编辑43张中29张离线候选本可命中（67.4%）；D未调用PIM的39张编辑潜在命中27（69.2%），D未调用TruFor潜在命中7。说明不是没信号而是调用时机/价值门控差。(c) 专家定位：编辑46中11/46为高响应但候选bbox未命中（`expert_issue:high_response_but_localization_wrong=11`，无任何响应0），三者均漏10/46，集中在DocTamper、FFHQ GAN/Diffusion、部分AIForge xfund；文档专用能力是真缺口。(d) 过度弃权：全80总体Uncertain 11（D4/E7，全主动，reasonable3/worth8），局部Uncertain 15全在E（编辑12、未编辑3；worth_further_investigation10、strong_evidence_not_adopted2、reasonable3），precision保持1.0、FP0但把许多可修复编辑留给弃权；它放大了漏检，却伴随低采纳/低调用，并非独立主因。综上：最优先修MLLM采纳+调查时序/PIM价值门控，同时补文档专家定位；过度弃权是次级可校准项。")
    A("5. **下一步优先什么？** 建议顺序：① 下一轮先用离线回放/窄规则改控制器与提示（本轮不改）：强制关键局部证据在首verdict前或明确触发、定义强候选反证门槛与空间采纳、PIM价值门控/路由、局部Uncertain校准，目标是把现有35/46专家命中与14强证据转化为局部Tampered并减少12张编辑弃权，而非先加SFT；② 文档域专用专家/OCR版式一致性校验（DocTamper+AIForge差异验证，优先级最高）；③ 在FFHQ-FM GAN/Diffusion上评估/验证人脸专用专家（与TruFor/PIM对照，注意重缩放预处理影响）；CAT-Net仅在场景门控下作复核候选，不默认接入；④ 用统一标准输入模块+预验证（TruFor/CAT 4张先跑）扩展到260/2000图，冻结版本/哈希/映射，若再OOM即停止报告；⑤ 等控制器/采纳与跨域数据质量稳定后再考虑SFT（当前轨迹小且偏差集中，易过拟合）。本轮仍未接新专家、未改策略/提示词/阈值/权重、未SFT、未跑260/2000、未合main。\n")
    text = "\n".join(lines) + "\n"
    out = STD / "REPORT.md"
    out.write_text(text, encoding="utf-8")
    print(out, len(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
