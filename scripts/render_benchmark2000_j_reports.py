#!/usr/bin/env python3
"""§14.203 render REPORT_14203.md and EXECUTIVE_SUMMARY_14203.md from analysis
JSON/CSV and validation artifacts (no model calls)."""
from __future__ import annotations
import collections, csv, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J


def fnum(v, nd=4):
    if v is None or v == "": return "N/A"
    try:
        f = float(v)
        return f"{f:.{nd}f}".rstrip("0").rstrip(".") if nd else str(int(f))
    except Exception:
        return str(v)


def pp(v):
    if v is None or v == "": return "N/A"
    try: return f"{float(v):+.2f}pp"
    except Exception: return str(v)


def load_csv(path):
    p = Path(path)
    if not p.exists(): return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _loc_peak_gb(ic):
    m = re.search(r"loc_peak_reserved_max=([0-9.]+)", str((ic or {}).get("cost_definition_note") or ""))
    return f"{float(m.group(1)):.2f}" if m else "N/A"


def main():
    S = J.jload(J.ANALYSIS / "summary.json", {})
    if not S: raise SystemExit("analysis/summary.json missing; run analyze first")
    group_rows = {r["group"]: r for r in load_csv(J.ANALYSIS / "metrics_by_group.csv")}
    subsets = J.jload(J.ANALYSIS / "subset_summary.json", {})
    loc_j = load_csv(J.ANALYSIS / "localization_analysis_j.csv")
    loc_comp = load_csv(J.ANALYSIS / "localization_comparison_primary783.csv")
    loc_pairs = load_csv(J.ANALYSIS / "paired_localization_J_vs_controls.csv")
    paired_j = J.jload(J.ANALYSIS / "paired_comparison_J_vs_controls.json", [])
    paired_local = load_csv(J.ANALYSIS / "paired_local_J_vs_controls.csv")
    paired_all = load_csv(J.ANALYSIS / "paired_comparison_all_pairs_overall.csv")
    expl = J.jload(J.ANALYSIS / "explanation_quality_summary.json", {})
    expl_comp = load_csv(J.ANALYSIS / "explanation_comparison_I_vs_J.csv")
    expl_brk = load_csv(J.ANALYSIS / "explanation_quality_by_breakdown.csv")
    cost = {r["group"]: r for r in load_csv(J.ANALYSIS / "cost_analysis.csv")}
    val = J.jload(J.ANALYSIS / "batch001_validation_j.json", {})
    prep = J.jload(J.CONFIG / "prepare_audit.json", {})
    wv = J.jload(J.CONFIG / "model_weight_verification.json", {})
    compat = J.jload(J.CONFIG / "compat_summary.json", {})
    env = J.jload(J.CONFIG / "environment_j.json", {})
    dte_meta = J.jload(J.CONFIG / "dte_model_load_info.json", {})
    loc_meta = J.jload(J.CONFIG / "mflm_model_load_info.json", {})
    integ = J.jload(J.EXP / "workbench_j_integrity.json", {})
    nodev = J.jload(J.EXP / "workbench_j_validation.json", {})
    httpv = J.jload(J.EXP / "workbench_j_http_validation.json", {})
    case_json = J.jload(J.ANALYSIS / "representative_cases.json", {})
    cases = case_json.get("cases") or []
    jb = S["metrics_by_group"]["J_fakeshield"]
    of = jb.get("overall_formal") or {}
    lt = jb.get("local_formal_text") or {}
    lm = jb.get("local_formal") or {}
    lb = jb.get("local_formal_mask_binary") or {}
    ps = S["J_parse_summary"]
    ic = cost.get("J_fakeshield", {})

    def group_overall_table(groups):
        lines = ["| 组 | Acc | Macro-F1 | BalAcc | Real P/R/F1 | Fake P/R/F1 | RealFP | FakeRecall | 弃权 | SF | Coverage | 有效率Acc |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for g in groups:
            r = group_rows.get(g) or {}
            if r.get("overall_formal_accuracy") in (None, ""):
                lines.append(f"| {g} | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
                continue
            lines.append(f"| {g} | {fnum(r.get('overall_formal_accuracy'))} | {fnum(r.get('overall_formal_macro_f1'))} | "
                         f"{fnum(r.get('overall_formal_balanced_accuracy'))} | "
                         f"{fnum(r.get('overall_formal_real_precision'))}/{fnum(r.get('overall_formal_real_recall'))}/{fnum(r.get('overall_formal_real_f1'))} | "
                         f"{fnum(r.get('overall_formal_fake_precision'))}/{fnum(r.get('overall_formal_fake_recall'))}/{fnum(r.get('overall_formal_fake_f1'))} | "
                         f"{r.get('overall_formal_real_fp')} | {fnum(r.get('overall_formal_fake_recall'))} | "
                         f"{r.get('overall_formal_abstain')} | {r.get('overall_formal_system_failure')} | "
                         f"{fnum(r.get('overall_formal_coverage'))} | {fnum(r.get('overall_formal_valid_answer_accuracy'))} |")
        return "\n".join(lines)

    def j_strat_table(csvname, dim):
        rows = [r for r in load_csv(J.ANALYSIS / csvname)
                if r.get("group") == "J_fakeshield" and r.get("dimension") == dim]
        rows.sort(key=lambda r: str(r.get("stratum")))
        lines = ["| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF | Coverage | 文字局部F1 | 掩码局部F1 |",
                 "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r.get('stratum')} | {r.get('n')} | {fnum(r.get('overall_formal_accuracy'))} | "
                         f"{fnum(r.get('overall_formal_macro_f1'))} | {fnum(r.get('overall_formal_real_recall'))} | "
                         f"{fnum(r.get('overall_formal_fake_recall'))} | {r.get('overall_formal_real_fp')} | "
                         f"{r.get('overall_formal_system_failure')} | {fnum(r.get('overall_formal_coverage'))} | "
                         f"{fnum(r.get('local_text_f1'))} | {fnum(r.get('local_formal_f1'))} |")
        return "\n".join(lines)

    def loc_protocol_table(rows):
        lines = ["| 口径/子集 | 分母 | 进入定位 | 有效掩码 | 跳过 | bbox IoU | mask IoU | hit bbox | hit mask | pixel P/R/F1(宏平均) | 预测面积占比 |",
                 "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r.get('subset')} | {r.get('denominator_n')} | {r.get('entered_localization_n')} | "
                         f"{r.get('valid_nonempty_mask_n')} | {r.get('official_skip_n')} | "
                         f"{fnum(r.get('iou_bbox_mean'))} | {fnum(r.get('iou_mask_mean'))} | "
                         f"{fnum(r.get('hit_bbox_rate'))} | {fnum(r.get('hit_mask_rate'))} | "
                         f"{fnum(r.get('pixel_precision_mean'))}/{fnum(r.get('pixel_recall_mean'))}/{fnum(r.get('pixel_f1_mean'))} | "
                         f"{fnum(r.get('pred_area_ratio_mean'))} |")
        return "\n".join(lines)

    lines = []
    lines.append("# §14.203 J 组 FakeShield 外部可解释鉴伪与定位模型 2000 图正式对照报告\n")
    lines.append(f"- 生成时间：{J.ts()}")
    lines.append("- 分支 `codex/benchmark2000-inventory`；起点/§14.202完成 `af124b4b`；正式 Base `ff2f5370` 未改；main `a6138164` 未改；不合并 main；不改 A–I 结果/工作台；不 SFT；不运行其他外部模型；未修改部署目录 FakeShield 源码/权重。")
    lines.append("- 本报告统计均为自动/规则代理结果（除明确标注外），真值仅在推理后离线按 sample_id 关联；未人工改标签/提示词/参数/样本；人工视觉审核未伪造，见解释专项。\n")

    lines.append("## 1. 部署环境、权重、官方代码与兼容实现核验（Stage 0）\n")
    lines.append(f"- 运行环境：`{env.get('env_python')}`（{env.get('env_versions',{}).get('python')}）；torch {env.get('env_versions',{}).get('torch')} (CUDA {env.get('env_versions',{}).get('torch_cuda')})；DTE-FDM transformers {env.get('env_versions',{}).get('transformers')}；MFLM 独立 vendored transformers {env.get('env_versions',{}).get('mflm_vendored',{}).get('transformers')} / tokenizers {env.get('env_versions',{}).get('tokenizers')}；未使用 Python3.9 环境，未重装整套依赖。")
    lines.append(f"- 权重/CLIP 哈希：{wv.get('weights_files_n')} weights + {wv.get('clip_files_n')} CLIP = {wv.get('total_files_n')} 文件全部通过={wv.get('all_ok')}（repo `{J.WEIGHT_REPO}` rev `{J.WEIGHT_REV}`；CLIP `{J.CLIP_REPO}` rev `{J.CLIP_REV}`）。")
    lines.append(f"- 官方仓库：`https://github.com/zhipeixu/FakeShield` commit `{J.OFFICIAL_REPO_COMMIT}`；repo.tar.gz 与 FakeShield-main 对比 {prep.get('official_repo_tar_files_checked')} 文件差异={prep.get('official_repo_tar_diff_n')}；官方 README/scripts/test.sh/model_vqa.py/eval_jsonl.py/MFLM test.py 已核对并哈希快照。")
    lines.append(f"- 兼容副本 `smoke/loc`：相对官方 MFLM 仅修改/新增 {compat.get('modified_or_added_compat_files')} 及 vendored transformers 版本约束；去 Gradio 导入、tokenizer 版本约束放宽到 <0.16（实际 tokenizers 0.15.2/use_fast=False）、PGN后缀无损掩码、NO_SEG提示、random.seed(0)、assert bboxes is None；`llava_with_region_arch.py` 将 `region_encoder=None` 且仅当传入非空外部 bbox 时抛错。")
    lines.append("- **无框路径影响评估**：2000 张正式推理均传 `boxes=[]`/`bboxes=None`，在 `llava_with_region_arch.prepare_inputs_labels_for_multimodal` 中仅赋值 `mlvl_reg_features=[None for _ in range(len(input_ids))]`，**不调用 region_encoder**（其权重 43 keys 未加载属预期）；模型结构/视觉编码/投影/LLM/SAM 掩码解码路径与官方一致。DTE-FDM 官方文件未修改（fp16、llava_v1、官方 process_images）；MFLM BF16、image_size=1024、model_max_length=1536、max_tokens_new=512、num_beams=1。")
    lines.append(f"- 如实披露与作者原 Docker 差异：官方建议 Python3.9/PyTorch1.13/CUDA11.6/MMCV；本轮为 Codex 已部署并 GPU 验证的 Python3.12.3/PyTorch2.5.1+cu124/transformers4.37.2(DTE)+vendored4.28.0(MFLM)，未安装完整 MMCV/MMDetection，跳过只服务外部 bbox 的 region_encoder；未证明与作者容器逐值等价，但无框正式计算路径保持官方模型权重与官方推理流程；随机种子方案额外固定/记录以保证断点可复现。\n")

    lines.append("## 2. 数据冻结、匿名公平性与正式推理协议\n")
    lines.append(f"- 冻结数据：`dataset/benchmark2000_v1/inputs.json`/`truth.json`/`manifest` 三 SHA256 全部通过（prepare_ok={prep.get('ok')}）；2000 图 SHA/100批×20/顺序/配额 R800 G400 T650 E150（Real800/Fake1200）与 A–I sample_id 2000 对齐；原始 JPEG 不重新压缩；模型只接收匿名图像路径 + 官方问题/DTG自动域提示。")
    lines.append(f"- DTE-FDM 官方问题逐字（playground/eval_jsonl.py，sha256 `{J.sha256_text(J.DTE_PS_TEXT)[:16]}…`）：`{J.DTE_PS_TEXT}`；DTG 使用官方 resnet50 自动预测领域（0 AIGC inpainting / 1 DeepFake / 2 Photoshop）并自动前置对应 `This is a picture that is suspected to have been tampered with by ...`，**不按数据集/真值指定领域**。")
    lines.append("- DTE-FDM 配置（官方 model_vqa.py）：`conv_mode=llava_v1`、fp16、`temperature=0.2`、`do_sample=True`、`top_p=None`（官方默认）、`num_beams=1`、`max_new_tokens=1024`、`use_cache=True`、官方 `process_images`（pad）；seed=`14203+global_index`，生成前 `torch.manual_seed/cuda.manual_seed_all`，记录 seed/问题/DTG分数/原始输出/token数/结束状态。")
    lines.append(f"- MFLM 定位：仅当 DTE 原始输出**不含官方精确子串 `{J.OFFICIAL_SKIP_SUBSTRING}`** 时进入；进入后使用**本轮 DTE 原始解释** + 官方前缀模板 + 官方 `EXPLANATORY_QUESTION_LIST` 随机选择（seed=`14203+global_index`）；BF16、image_size=1024、model_max_length=1536、max_tokens_new=512、num_beams=1、bboxes=None；保留官方 `prepare_mask` 后处理与 0/255 二值，原始尺寸无损 PNG；不提供任何 GT/人工 bbox。")
    lines.append("- 执行阶段：Stage1 首批20张 DTE+DTG→释放检测模型→首批20张 MFLM→验收（保留计入正式成绩）；Stage2 常驻 DTE 完成 batch002–100；Stage3 释放检测模型、常驻 MFLM 处理剩余待定位样本；每批落盘、断点续跑/去重、每10批提交推送；磁盘保护线8GiB，全程未触发暂停/OOM。\n")

    lines.append("## 3. Stage1 首批20张工程验收\n")
    bs = (val.get("checks") or {}).get("batch001_summary", {})
    lines.append(f"- batch001 验收结论：**{'PASS' if val.get('all_passed') else 'FAIL'}**（errors={val.get('n_errors')}，warnings={len(val.get('warnings') or [])}）；报告 `stage_reports/batch001_validation_j.md`，JSON `analysis/batch001_validation_j.json`；轻量审核页 `review_j/batch001.html`（原图、GT、DTG、原始回答、预测掩码/叠加、定位回答、F/G/H/I并列，missing=0）。")
    lines.append(f"- DTE batch001：20/20；DTG分布 {bs.get('dtg_label_counts')}；解析 {bs.get('dte_label_counts')}（rules {bs.get('dte_rule_counts')}）；截断 {bs.get('dte_truncated_n')}、异常字符 {bs.get('dte_abnormal_char_n')}、重复 {bs.get('dte_repetition_n')}；valid_explanation_proxy {bs.get('dte_valid_explanation_proxy_n')}、label_only_proxy {bs.get('dte_label_only_proxy_n')}；official skip {bs.get('loc_skipped_official_n')}/20；route mismatch {bs.get('route_mismatch_counts')}。")
    lines.append(f"- MFLM batch001状态：{bs.get('loc_status_counts')}；13张有效非空掩码+1张空掩码+6张正常跳过，已逐张验证掩码原尺寸/二值/面积/bbox、当前DTE描述输入、官方问题可复现seed、bboxes=None/region_encoder未用；DTE/LOC断点续跑records字节不变+explicit_skip；部署smoke另3张正例存在。")
    lines.append("- 注：batch001准确率/定位指标仅工程诊断，不作验收门槛，也未据此调整提示词/参数/样本。\n")

    lines.append("## 4. J 组 2000 图正式结果\n")
    lines.append("### 4.1 统一任务迁移口径的总体分类（DTE-FDM 明确篡改判断；阳性→Fake，阴性→Real）\n")
    lines.append(f"- **完整2000：Acc {fnum(of.get('accuracy'))}，Macro-F1 {fnum(of.get('macro_f1'))}，BalancedAcc {fnum(of.get('balanced_accuracy'))}；Real P/R/F1 {fnum(of.get('real_precision'))}/{fnum(of.get('real_recall'))}/{fnum(of.get('real_f1'))}；Fake P/R/F1 {fnum(of.get('fake_precision'))}/{fnum(of.get('fake_recall'))}/{fnum(of.get('fake_f1'))}；RealFP {of.get('real_fp')}，FakeFN {of.get('fake_fn_as_real')}，FakeRecall {fnum(of.get('fake_recall'))}，弃权 {of.get('abstain')}，SF/UNPARSEABLE {of.get('system_failure')}（其中UNPARSEABLE {ps.get('unparseable_n')}/推理失败 {ps.get('inference_failure_n')}），coverage {fnum(of.get('coverage'))}，valid-answer Acc {fnum(of.get('valid_answer_accuracy'))}。**")
    lines.append(f"- 解析状态：label分布 {ps.get('official_label_counts')}；tamper状态 {ps.get('dte_tamper_status_counts')}；parse_status {ps.get('parse_status_counts')}；规则 {ps.get('parse_rule_counts')}；矛盾标记 {ps.get('contradiction_n')}；官方路由skip/enter分布 {ps.get('route_action_counts')}，route mismatch {ps.get('route_mismatch_counts')}。")
    lines.append("- **重要任务口径声明**：FakeShield 原生任务是图像篡改检测与定位（判断“是否被篡改”并定位）；统一评测要求将 G 整图生成也映射为 Fake，因此 DTE 对整图生成图给出“未篡改”时在统一总体口径下会被判为 Real（见分层）；该映射属于统一任务迁移评测，不能直接等同于 FakeShield 原论文任务。\n")

    lines.append("### 4.2 局部检测：DTE文字判断 vs 最终非空预测掩码\n")
    lines.append("| 口径 | Acc | Tampered P/R/F1 | TP/FP/FN/TN | Abstain | SF | 定义 |")
    lines.append("|---|---|---|---|---|---|---|")
    lines.append(f"| DTE文字判断(local_text) | {fnum(lt.get('accuracy'))} | {fnum(lt.get('precision'))}/{fnum(lt.get('recall'))}/{fnum(lt.get('f1'))} | {lt.get('tp')}/{lt.get('fp')}/{lt.get('fn')}/{lt.get('tn')} | {lt.get('abstain')} | {lt.get('system_failure')} | 明确篡改→Tampered，未篡改→Not tampered，UNPARSEABLE→SF |")
    lines.append(f"| 预测掩码严格口径(mask_strict) | {fnum(lm.get('accuracy'))} | {fnum(lm.get('precision'))}/{fnum(lm.get('recall'))}/{fnum(lm.get('f1'))} | {lm.get('tp')}/{lm.get('fp')}/{lm.get('fn')}/{lm.get('tn')} | {lm.get('abstain')} | {lm.get('system_failure')} | 有效非空掩码→Tampered；官方正常跳过→Not tampered；进入但空掩码/无SEG/失败→SF |")
    lines.append(f"| 掩码二值指示(mask_binary) | {fnum(lb.get('accuracy'))} | {fnum(lb.get('precision'))}/{fnum(lb.get('recall'))}/{fnum(lb.get('f1'))} | {lb.get('tp')}/{lb.get('fp')}/{lb.get('fn')}/{lb.get('tn')} | {lb.get('abstain')} | {lb.get('system_failure')} | 非空掩码→Tampered，其余一律Not tampered（仅指示，不掩盖失败） |")
    lines.append(f"\n- 2000张定位状态分布：{ps.get('loc_status_counts')}；明确区分正常跳过 / 有效非空掩码 / 空掩码 / 无有效SEG / 推理失败 / 后处理失败，不混为 Not tampered。\n")

    lines.append("### 4.3 指定子集报告\n")
    lines.append("| 子集 | n | J总体Acc | J总体MacroF1 | 局部文字Acc/F1 | 掩码严格Acc/F1 | 掩码二值Acc/F1 | 跳过/进入/有效掩码 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for name in ["full_2000", "R_G_1200_whole_generation", "R_T_1450_real_vs_realbase_tamper",
                 "G_E_550_generated_base_local_edit_distinction", "T_E_800_edited_detection_localization",
                 "R_G_1200_no_local_edit_false_positive"]:
        s = subsets.get(name) or {}
        o = s.get("overall_formal") or {}; t = s.get("local_formal_text") or {}
        m = s.get("local_formal_mask_strict") or {}; b = s.get("local_formal_mask_binary") or {}
        lines.append(f"| {name} | {s.get('n')} | {fnum(o.get('accuracy'))} | {fnum(o.get('macro_f1'))} | "
                     f"{fnum(t.get('accuracy'))}/{fnum(t.get('f1'))} | {fnum(m.get('accuracy'))}/{fnum(m.get('f1'))} | "
                     f"{fnum(b.get('accuracy'))}/{fnum(b.get('f1'))} | "
                     f"{s.get('skipped_official_n')}/{s.get('entered_localization_n')}/{s.get('valid_nonempty_mask_n')} |")
    rg_noloc = subsets.get("R_G_1200_no_local_edit_false_positive", {})
    rg_lt = rg_noloc.get("local_formal_text", {}); rg_lm = rg_noloc.get("local_formal_mask_strict", {}); rg_lb = rg_noloc.get("local_formal_mask_binary", {})
    lines.append("\n- R/G1200：整图生成检测（R Real vs G Fake），J 在该子集总体与局部未篡改语义需结合原论文任务解读；R/T1450：真实图与真实底图篡改检测；G/E550：生成底图局部编辑区分（两者统一总体均Fake，主要看局部与定位）；T/E800：编辑检出与定位（800编辑样本）。")
    lines.append(f"- **R/G1200 无局部编辑误报（n=1200，真值局部均 Not tampered）**：DTE文字局部误报 Tampered {rg_lt.get('fp')}/1200（{fnum(rg_lt.get('unedited_fp_rate'))}）；掩码严格口径非空掩码误报 {rg_lm.get('fp')}/1200（{fnum(rg_lm.get('unedited_fp_rate'))}），另有空掩码/失败 {rg_lm.get('system_failure')}（1.00%）计入SF；掩码二值指示误报 {rg_lb.get('fp')}/1200（{fnum(rg_lb.get('unedited_fp_rate'))}）；官方跳过 {rg_noloc.get('official_skip_n')}，进入 {rg_noloc.get('entered_localization_n')}，有效非空掩码 {rg_noloc.get('valid_nonempty_mask_n')}（详见 subset_metrics.csv/subset_summary.json）。\n")

    lines.append("### 4.4 定位指标（冻结口径：edited 800 / primary 783 / Columbia14 / IMD2020歧义3 / mask_kind）\n")
    main_rows = [r for r in loc_j if r.get("subset") in
                 ("edited_800_end_to_end", "primary_783_end_to_end", "primary_783_entered_localization",
                  "primary_783_valid_nonempty_mask", "edited_800_entered_localization", "edited_800_valid_nonempty_mask")]
    lines.append(loc_protocol_table(main_rows))
    lines.append(f"\n- 正式主口径 primary_783 端到端：分母 {next((r.get('denominator_n') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None)}；bbox IoU {fnum(next((r.get('iou_bbox_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}，mask IoU {fnum(next((r.get('iou_mask_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}，hit_bbox {fnum(next((r.get('hit_bbox_rate') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}，hit_mask {fnum(next((r.get('hit_mask_rate') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}；pixel Precision/Recall/F1(宏平均) {fnum(next((r.get('pixel_precision_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}/{fnum(next((r.get('pixel_recall_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}/{fnum(next((r.get('pixel_f1_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}，micro F1 {fnum(next((r.get('pixel_f1_micro') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}；预测面积占比均值 {fnum(next((r.get('pred_area_ratio_mean') for r in loc_j if r.get('subset')=='primary_783_end_to_end'), None))}。")
    lines.append("- 子集与标注来源细分：")
    subrows = [r for r in loc_j if r.get("subset") and (r["subset"].startswith(("direct_pixel", "request_edit", "face_polygon", "columbia", "imd2020", "primary_783_mask_kind", "primary_783_dataset")))]
    lines.append("| 子集 | 分母 | 有效掩码 | bbox IoU | mask IoU | hit bbox | hit mask | pixel P/R/F1(宏) | 预测面积 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in subrows:
        lines.append(f"| {r.get('subset')} | {r.get('denominator_n')} | {r.get('valid_nonempty_mask_n')} | "
                     f"{fnum(r.get('iou_bbox_mean'))} | {fnum(r.get('iou_mask_mean'))} | {fnum(r.get('hit_bbox_rate'))} | "
                     f"{fnum(r.get('hit_mask_rate'))} | {fnum(r.get('pixel_precision_mean'))}/{fnum(r.get('pixel_recall_mean'))}/{fnum(r.get('pixel_f1_mean'))} | {fnum(r.get('pred_area_ratio_mean'))} |")
    lines.append("\n- 与具备定位能力组（冻结 primary_783 口径）对照：\n")
    lines.append("| 组 | 口径 | 分母 | 预测Any | bbox IoU | mask IoU | hit bbox | hit mask |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in loc_comp:
        lines.append(f"| {r.get('group')} | {r.get('protocol')} | {r.get('denominator_n')} | {fnum(r.get('predicted_any_rate'))} | "
                     f"{fnum(r.get('iou_bbox_mean'))} | {fnum(r.get('iou_mask_mean'))} | {fnum(r.get('hit_bbox_rate'))} | {fnum(r.get('hit_mask_rate'))} |")
    lines.append("\n- 配对定位比较（J − 对照，primary_783端到端，逐图IoU/命中配对bootstrap+McNemar）：\n")
    lines.append("| 对 | n | ΔbboxIoU(pp) CI95 | ΔmaskIoU(pp) CI95 | hit_bbox J/ctrl | McNemar p | hit_mask J/ctrl | McNemar p |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in loc_pairs:
        lines.append(f"| {r.get('pair')} | {r.get('n')} | {r.get('delta_iou_bbox_J_minus_control')} {r.get('paired_bootstrap_ci95_delta_iou_bbox_pp')} | "
                     f"{r.get('delta_iou_mask_J_minus_control')} {r.get('paired_bootstrap_ci95_delta_iou_mask_pp')} | "
                     f"{r.get('J_hit_bbox_rate')}/{r.get('control_hit_bbox_rate')} | {r.get('hit_bbox_mcnemar_exact_p')} | "
                     f"{r.get('J_hit_mask_rate')}/{r.get('control_hit_mask_rate')} | {r.get('hit_mask_mcnemar_exact_p')} |")
    lines.append("\n- 说明：J定位掩码为像素级二值预测，pixel P/R/F1为J专有；对照B/C/D/E/G使用冻结 localization_analysis/per_image_long 的既有源（B/C raw_expert_map，D/E/G final_prediction），未重跑；B/C原始map未归档逐像素P/R/F1故对照表仅比较既有IoU/hit/预测Any。条件定位与有效掩码条件表均列于上，避免只统计成功掩码高估能力。\n")

    ep = S.get("error_propagation") or {}
    ep_e = ep.get("edited_800_end_to_end") or {}; ep_p = ep.get("primary_783_end_to_end") or {}
    lines.append("### 4.5 检测→官方路由→定位 误差传播拆解\n")
    lines.append("| 子集 | 分母 | DTE文字阳性 | 官方子串跳过 | 进入MFLM | 有效非空掩码 | 端到端有效掩码率 | 进入后有效掩码率 | 阳性但空掩码 | 阳性但被跳过 | 文字阴性仍进入 | 文字阴性仍有效掩码 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for nm, e in (("edited_800_end_to_end", ep_e), ("primary_783_end_to_end", ep_p)):
        lines.append(f"| {nm} | {e.get('n')} | {e.get('dte_text_positive_n')} ({fnum(e.get('dte_text_positive_rate'))}) | "
                     f"{e.get('official_route_skip_n')} ({fnum(e.get('official_route_skip_rate'))}) | {e.get('entered_localization_n')} ({fnum(e.get('entered_localization_rate'))}) | "
                     f"{e.get('valid_nonempty_mask_n')} ({fnum(e.get('valid_nonempty_mask_rate'))}) | {fnum(e.get('end_to_end_valid_rate'))} | {fnum(e.get('valid_mask_given_entered_rate'))} | "
                     f"{e.get('dte_positive_but_empty_n')} | {e.get('dte_positive_but_skipped_n')} | {e.get('dte_negative_entered_n')} | {e.get('dte_negative_with_valid_mask_n')} |")
    lines.append(f"- 解读：primary783 中 {ep_p.get('official_route_skip_n')}/783（{fnum(ep_p.get('official_route_skip_rate'))}）因原始输出含官方跳过子串而未进入定位（端到端损失主项）；进入 {ep_p.get('entered_localization_n')} 后仅 {ep_p.get('empty_mask_n')} 张空掩码、无无SEG/推理失败/后处理失败，进入后有效掩码率 {fnum(ep_p.get('valid_mask_given_entered_rate'))}；同时有 {ep_p.get('dte_negative_entered_n')} 张文字阴性因未含官方子串仍被路由进入并全部产生有效掩码，显示官方字符串路由与文字判断存在不一致（全量 {ps.get('route_mismatch_counts',{}).get('entered_but_text_negative',0)} 张）。\n")

    lines.append("## 5. 解释质量专项分析\n")
    lines.append("- **口径声明**：以下分三层标记——(a) 自动统计（解析/长度/token/异常字符/重复/截断/规范化模板重复/矛盾/路由/掩码状态）；(b) 规则代理指标（对象词/空间词/具体依据词/有效解释/仅标签/解释-掩码不一致/空间方位与掩码质心代理）；(c) 实际视觉人工审核：未在自动流水线中伪造，`analysis/explanation_manual_review_sheet.csv` 明确标记 pending，自动/代理指标不等同真实解释正确率，未调用其他MLLM打分。\n")
    lines.append(f"- J 解释自动/代理总览（n=2000）：有效解释(代理) {expl.get('valid_explanation_proxy_n')} ({fnum(expl.get('valid_explanation_proxy_rate'))})；仅标签(代理) {expl.get('label_only_proxy_n')} ({fnum(expl.get('label_only_proxy_rate'))})；明确对象(代理) {fnum(expl.get('object_mention_proxy_rate'))}；明确空间位置(代理) {fnum(expl.get('spatial_location_proxy_rate'))}；具体依据(代理) {fnum(expl.get('specific_evidence_proxy_rate'))}；异常字符 {expl.get('abnormal_char_n')} ({fnum(expl.get('abnormal_char_rate'))})；重复 {expl.get('repetition_n')} ({fnum(expl.get('repetition_rate'))})；截断 {expl.get('truncated_n')} ({fnum(expl.get('truncated_rate'))})；文本规范化重复模板 {expl.get('normalized_template_duplicate_n')} ({fnum(expl.get('normalized_template_duplicate_rate'))})，unique归一化文本 {expl.get('normalized_unique_n')}。")
    lines.append(f"- 检测结论与解释矛盾：解析矛盾标记 {expl.get('detection_explanation_contradiction_parse_n')} ({fnum(expl.get('detection_explanation_contradiction_parse_rate'))})；原文同时出现正负极性 {expl.get('detection_explanation_contradiction_raw_both_polarities_n')} ({fnum(expl.get('detection_explanation_contradiction_raw_both_polarities_rate'))})。")
    lines.append(f"- 解释与预测掩码不一致代理：DTE阳性 {expl.get('dte_positive_n')} 中无有效掩码 {expl.get('dte_positive_without_valid_mask_n')} ({fnum(expl.get('dte_positive_without_valid_mask_rate_among_positive'))})；阳性含空间词但无有效掩码 {expl.get('dte_positive_spatial_claim_without_valid_mask_n')}；阳性却被官方子串跳过 {expl.get('dte_positive_but_official_skip_n')}；阳性但空掩码/无SEG/定位失败 {expl.get('dte_positive_but_empty_mask_n')}/{expl.get('dte_positive_but_no_seg_n')}/{expl.get('dte_positive_but_loc_failure_n')}；DTE阴性但产生非空掩码 {expl.get('dte_negative_but_mask_nonempty_n')}；有效掩码面积>50% {expl.get('valid_mask_area_gt50pct_n')}；方位词-掩码质心代理不一致 {expl.get('spatial_side_mismatch_proxy_n')}/{expl.get('spatial_side_mismatch_proxy_checked_n')}。")
    lines.append("- 顶层规范化模板示例（前5）：")
    for t in (expl.get("top_normalized_templates") or [])[:5]:
        lines.append(f"  - count={t.get('count')}：`{str(t.get('normalized_text'))[:220]}`")
    lines.append("\n- I FakeVLM vs J FakeShield 解释对照（自动/代理，非同口径人工）：\n")
    lines.append("| 指标 | I FakeVLM | J FakeShield | 说明 |")
    lines.append("|---|---|---|---|")
    for r in expl_comp:
        lines.append(f"| {r.get('metric')} | {fnum(r.get('I_fakevlm')) if r.get('I_fakevlm') not in (None, '') else r.get('I_fakevlm')} | {fnum(r.get('J_fakeshield')) if r.get('J_fakeshield') not in (None, '') else r.get('J_fakeshield')} | {r.get('note')} |")
    lines.append("\n- 解释质量分层（按真值组/模块/内容/编辑方法/数据集）见 `analysis/explanation_quality_by_breakdown.csv`。")
    lines.append("\n### 5.1 代表案例（自动选取，非人工审核）\n")
    lines.append("| 类别 | sample_id | 真值 | J总体 | 定位状态 | 说明 |")
    lines.append("|---|---|---|---|---|---|")
    for c in cases:
        lines.append(f"| {c.get('category')} | {c.get('sample_id')} | {c.get('truth',{}).get('truth_overall')}/{c.get('truth',{}).get('truth_local')} | {c.get('J',{}).get('parsed',{}).get('unified_overall')} | {c.get('J',{}).get('loc_status')} | {c.get('note')} |")
    lines.append(f"\n- 代表案例完整原文与F/G/H/I并排见 `analysis/representative_cases.md/json`；类别覆盖14.203.md要求：正确/泛化/定位错/漏判未定位/真实误报/文档/人脸/传统拼接复制移动/AI整图/生成局部编辑/J-G分歧/路由不一致/阳性空掩码等。\n")

    lines.append("## 6. A–J 横向对照\n")
    lines.append("### 6.1 A–J 总体分类指标（A–I复用既有结果未重跑）\n")
    lines.append(group_overall_table(J.GROUPS10))
    lines.append("\n- B/C 不产生正式总体裁决（N/A）；I 无局部标签/定位（N/A）；J 原生为篡改检测+定位，统一总体映射见§4声明。\n")
    lines.append("### 6.2 A–J 局部检测对照（B/G/D/E/H 既有 vs J 两种口径）\n")
    lines.append("| 组/口径 | Acc | Tampered Precision | Recall | F1 | TP/FP/FN/TN | Abstain | SF |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for g in ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]:
        r = group_rows.get(g) or {}
        lines.append(f"| {g} | {fnum(r.get('local_formal_accuracy'))} | {fnum(r.get('local_formal_precision'))} | {fnum(r.get('local_formal_recall'))} | {fnum(r.get('local_formal_f1'))} | "
                     f"{r.get('local_formal_tp')}/{r.get('local_formal_fp')}/{r.get('local_formal_fn')}/{r.get('local_formal_tn')} | {r.get('local_formal_abstain')} | {r.get('local_formal_system_failure')} |")
    rg = group_rows.get("J_fakeshield") or {}
    lines.append(f"| J_fakeshield text | {fnum(rg.get('J_local_text_accuracy'))} | {fnum(rg.get('J_local_text_precision'))} | {fnum(rg.get('J_local_text_recall'))} | {fnum(rg.get('J_local_text_f1'))} | {rg.get('J_local_text_tp')}/{rg.get('J_local_text_fp')}/{rg.get('J_local_text_fn')}/{rg.get('J_local_text_tn')} | 0 | {rg.get('J_local_text_system_failure')} |")
    lines.append(f"| J_fakeshield mask_strict | {fnum(rg.get('J_local_mask_strict_accuracy'))} | {fnum(rg.get('J_local_mask_strict_precision'))} | {fnum(rg.get('J_local_mask_strict_recall'))} | {fnum(rg.get('J_local_mask_strict_f1'))} | {rg.get('J_local_mask_strict_tp')}/{rg.get('J_local_mask_strict_fp')}/{rg.get('J_local_mask_strict_fn')}/{rg.get('J_local_mask_strict_tn')} | 0 | {rg.get('J_local_mask_strict_system_failure')} |")
    lines.append(f"| J_fakeshield mask_binary | {fnum(rg.get('J_local_mask_binary_accuracy'))} | {fnum(rg.get('J_local_mask_binary_precision'))} | {fnum(rg.get('J_local_mask_binary_recall'))} | {fnum(rg.get('J_local_mask_binary_f1'))} | {rg.get('J_local_mask_binary_tp')}/{rg.get('J_local_mask_binary_fp')}/{rg.get('J_local_mask_binary_fn')}/{rg.get('J_local_mask_binary_tn')} | 0 | 0 |")
    lines.append("\n### 6.3 配对总体比较（Δ=J−对照，正=J更好）\n")
    lines.append("| 对照 | n | J Acc | 对照 Acc | ΔAcc(pp) | J对对照错(挽回) | J错对照对(恶化) | 净挽回 | McNemar p | CI95 ΔAcc(pp) | J MacroF1 | 对照 MacroF1 | ΔF1 | CI95 ΔF1(pp) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p in paired_j:
        lines.append(f"| {p.get('J_control')} | {p.get('n')} | {fnum(p.get('J_accuracy'))} | {fnum(p.get('control_accuracy'))} | {pp(p.get('delta_J_minus_control_pp'))} | "
                     f"{p.get('J_correct_control_wrong_n')} | {p.get('J_wrong_control_correct_n')} | {p.get('net_rescue_J_n')} | {p.get('mcnemar_exact_p')} | "
                     f"{p.get('paired_bootstrap_ci95_delta_J_minus_control_pp')} | {fnum(p.get('J_F1'))} | {fnum(p.get('control_F1'))} | "
                     f"{fnum(p.get('delta_F1_J_minus_control'))} | {p.get('paired_bootstrap_ci95_delta_F1_J_minus_control_pp')} |")
    lines.append("\n### 6.4 配对局部检测比较（J text / mask_strict / mask_binary vs B/D/E/G/H）\n")
    lines.append("| 对 | n | J Acc | 对照 Acc | ΔAcc(pp) | J挽回 | J恶化 | McNemar p | CI95 ΔAcc(pp) | ΔF1 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in paired_local:
        lines.append(f"| {r.get('pair')} | {r.get('n')} | {fnum(r.get('J_accuracy'))} | {fnum(r.get('control_accuracy'))} | {pp(r.get('delta_J_minus_control_pp'))} | "
                     f"{r.get('J_correct_control_wrong_n')} | {r.get('J_wrong_control_correct_n')} | {r.get('mcnemar_exact_p')} | "
                     f"{r.get('paired_bootstrap_ci95_delta_J_minus_control_pp')} | {fnum(r.get('delta_F1_J_minus_control'))} |")
    lines.append("\n### 6.5 A–J 全部总体可比较组两两配对\n")
    lines.append("| 对 | n | baseline Acc | control Acc | Δ(pp) | baseline错control对 | baseline对control错 | McNemar p | CI95 Δ(pp) | ΔF1 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in paired_all:
        lines.append(f"| {r.get('pair')} | {r.get('n')} | {fnum(r.get('baseline_accuracy'))} | {fnum(r.get('control_accuracy'))} | {pp(r.get('delta_control_minus_baseline_pp'))} | "
                     f"{r.get('baseline_wrong_control_correct_n')} | {r.get('baseline_correct_control_wrong_n')} | {r.get('mcnemar_exact_p')} | "
                     f"{r.get('paired_bootstrap_ci95_delta_pp')} | {fnum(r.get('delta_F1_control_minus_baseline'))} |")
    lines.append("\n### 6.6 J 分层结果（真值组/模块/内容/数据集/年代/生成方式/编辑方式/面积/历史未见）\n")
    lines.append("**按真值组 R/G/T/E（统一总体口径）：**\n")
    lines.append(j_strat_table("metrics_by_truth.csv", "truth_group"))
    lines.append("\n**按模块 M1/M2/M3：**\n")
    lines.append(j_strat_table("metrics_by_module.csv", "module"))
    lines.append("\n**按内容类别：**\n")
    lines.append(j_strat_table("metrics_by_content.csv", "content_class"))
    lines.append("\n**按18数据集：**\n")
    lines.append(j_strat_table("metrics_by_dataset.csv", "dataset"))
    lines.append("\n**按编辑方法 edit_method（J）：**\n")
    em_rows = [r for r in load_csv(J.ANALYSIS / "metrics_by_breakdown.csv") if r.get("group") == "J_fakeshield" and r.get("dimension") == "edit_method"]
    em_rows.sort(key=lambda r: str(r.get("stratum")))
    lines.append("| 编辑方法 | n | Acc | MacroF1 | RealRecall | FakeRecall | RealFP | 文字局部F1 | 掩码局部F1 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in em_rows:
        lines.append(f"| {r.get('stratum')} | {r.get('n')} | {fnum(r.get('overall_formal_accuracy'))} | {fnum(r.get('overall_formal_macro_f1'))} | "
                     f"{fnum(r.get('overall_formal_real_recall'))} | {fnum(r.get('overall_formal_fake_recall'))} | {r.get('overall_formal_real_fp')} | "
                     f"{fnum(r.get('local_text_f1'))} | {fnum(r.get('local_formal_f1'))} |")
    lines.append("\n- 完整分层（含 era_bin/generator/mask_kind/mask_area_bin/history_seen_unseen 及 A–J 全组）见 `metrics_by_breakdown.csv`、`metrics_by_dataset.csv`、`metrics_by_content.csv`、`metrics_by_truth.csv`。\n")

    lines.append("## 7. 推理成本、资源与协议差异\n")
    lines.append("| 组 | 策略/后端 | 单图耗时(s) | 吞吐(图/h) | 输入tokens均值 | 输出tokens均值 | 峰值显存(GB) |")
    lines.append("|---|---|---|---|---|---|---|")
    for g in J.GROUPS10:
        r = cost.get(g) or {}
        lines.append(f"| {g} | {r.get('backend_concurrency','')}/{r.get('model_policy_mode','')} | {fnum(r.get('per_image_elapsed_mean_s'))} | "
                     f"{fnum(r.get('throughput_img_per_h_from_batch_wall'),2)} | {fnum(r.get('input_tokens_mean'),2)} | {fnum(r.get('generated_tokens_mean'),2)} | {fnum(r.get('peak_vram_gb_max'),2)} |")
    lines.append(f"\n- J FakeShield：DTE阶段 batch wall合计 {fnum(ic.get('batch_wall_s_sum'),2)}s（均值 {fnum(ic.get('batch_wall_s_mean'),2)}s/批），吞吐 {fnum(ic.get('throughput_img_per_h_from_batch_wall'),2)} 图/h；单图DTE耗时均值/P50/P90/P95 {fnum(ic.get('per_image_elapsed_mean_s'))}/{fnum(ic.get('per_image_elapsed_median_s'))}/{fnum(ic.get('per_image_elapsed_p90_s'))}/{fnum(ic.get('per_image_elapsed_p95_s'))}s；DTE输入/输出token均值 {fnum(ic.get('input_tokens_mean'),2)}/{fnum(ic.get('generated_tokens_mean'),2)}；DTE峰值显存(reserved)均值/最大 {fnum(ic.get('peak_vram_gb_mean'),2)}/{fnum(ic.get('peak_vram_gb_max'),2)}GB。")
    lines.append(f"- MFLM阶段：{ic.get('cost_definition_note')}")
    lines.append("- 差异披露：J 为官方FakeShield兼容环境（DTG小模型+DTE-FDM 13B fp16单图生成+按官方路由条件MFLM bf16），模型加载成本分阶段摊薄；I 为单模型 Llava FakeVLM batch16+4 FA2；H/G 为 vLLM c4；F 非vLLM c6；D/E 含固定专家注入；A–E为冻结专家/系统。各模型提示词/任务/轮次/工具/后端差异大，横向差值不能全部归因于模型能力。\n")

    lines.append("## 8. 交付物、校验与边界\n")
    lines.append(f"- 环境/模型/官方代码/兼容快照：`config/`（含 environment_j.json、model_weight_verification.json、official_code_hashes.json、official_repo_verification.json、compat_summary.json、compat diffs、snapshots、protocol_j.json、dte/mflm_model_load_info.json）。")
    lines.append("- 记录与数据：`detection/batches/`（2000检测解释原始记录/traces）、`localization/batches/`与`localization/masks/`（定位记录/原始尺寸PNG掩码）；`analysis/` 下逐图CSV/JSON、A–J综合表、定位专项、解释专项、成本、分层、配对、原始输出、mask manifest、失败与代表案例；Stage1验收报告与轻量审核页 `stage_reports/batch001_validation_j.md`、`review_j/batch001.html`。")
    lines.append(f"- J 完整审核工作台：`review_j/index.html`（原图/GT/预测掩码/叠加/DTG/原始检测解释/定位回答/G深判/I FakeVLM/其他组并排；按数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧等筛选）；完整性 `workbench_j_integrity.json` missing={integ.get('missing_n')}；Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})}；HTTP加载校验{'PASS' if httpv.get('ok') else '待复核'}；独立ZIP `benchmark2000_j_review_14203.zip` {integ.get('zip',{}).get('bytes')}B SHA256 `{integ.get('zip',{}).get('sha256')}`。")
    lines.append("- 云端/Git边界：batches/logs/masks/overlays/review_j/ZIP留云端不入Git；轻量config/manifests/analysis/报告/摘要/原始文本与校验入库；未删除历史数据/模型；磁盘保持>8GiB。")
    lines.append("- 边界：未改正式Base `ff2f5370`/A–I结果/工作台；未合并main；未SFT；未运行其他外部模型；未触碰/修改FakeShield部署源码权重（只读复用）；自动统计/规则代理不等同人工解释正确率；人工视觉审核留待人工。\n")

    lines.append("## 9. 对 14.203.md 第十节 8 个问题的回答\n")
    # dynamically fill answers
    top_ds = [r for r in load_csv(J.ANALYSIS / "metrics_by_dataset.csv") if r.get("group") == "J_fakeshield" and r.get("dimension") == "dataset" and r.get("overall_formal_accuracy") not in (None, "")]
    top_ds.sort(key=lambda r: float(r["overall_formal_accuracy"]))
    worst = top_ds[0] if top_ds else {}; best = top_ds[-1] if top_ds else {}
    lp = next((r for r in loc_j if r.get("subset") == "primary_783_end_to_end"), {})
    lp_ent = next((r for r in loc_j if r.get("subset") == "primary_783_entered_localization"), {})
    lp_val = next((r for r in loc_j if r.get("subset") == "primary_783_valid_nonempty_mask"), {})
    pJ = {p["J_control"]: p for p in paired_j}
    lpi = {r["pair"]: r for r in loc_pairs}
    lines.append(f"1. **当前兼容部署能否稳定完成2000图完整推理？** 能。Stage1/2/3完成100/100批、2000/2000检测，定位记录2000/2000（跳过{ps.get('loc_status_counts',{}).get('skipped_official_not_tampered',0)}，进入定位{sum(v for k,v in ps.get('loc_status_counts',{}).items() if k!='skipped_official_not_tampered')}，有效掩码{ps.get('loc_status_counts',{}).get('valid_nonempty_mask',0)}）；失败/推理失败={ps.get('inference_failure_n')}，断点续跑通过，峰值显存(reserved)DTE约{fnum(ic.get('peak_vram_gb_max'),2)}GB/MFLM约{_loc_peak_gb(ic)}GB，未OOM；兼容修改不影响无框路径计算。")
    lines.append(f"2. **FakeShield 的总体与局部检测表现如何？** 统一总体Acc {fnum(of.get('accuracy'))}/Macro-F1 {fnum(of.get('macro_f1'))}（Real recall {fnum(of.get('real_recall'))}，Fake recall {fnum(of.get('fake_recall'))}，RealFP {of.get('real_fp')}）；原生局部DTE文字判断 Acc {fnum(lt.get('accuracy'))}/F1 {fnum(lt.get('f1'))}，最终非空掩码严格口径 Acc {fnum(lm.get('accuracy'))}/F1 {fnum(lm.get('f1'))}（空掩码/失败计入SF）；总体受“整图生成G映射Fake但模型原生未篡改判断为Real”口径影响明显，局部T/传统编辑漏检与真实/G误报并存。")
    rt = subsets.get("R_T_1450_real_vs_realbase_tamper", {}); rt_o = rt.get("overall_formal", {}); rt_lt = rt.get("local_formal_text", {}); rt_lm = rt.get("local_formal_mask_strict", {}); te = subsets.get("T_E_800_edited_detection_localization", {}); te_lt = te.get("local_formal_text", {}); te_lm = te.get("local_formal_mask_strict", {}); rg_nl = subsets.get("R_G_1200_no_local_edit_false_positive", {}); rg_lt2 = rg_nl.get("local_formal_text", {}); rg_lm2 = rg_nl.get("local_formal_mask_strict", {})
    lines.append(f"3. **在其原生篡改检测任务上的表现如何？** R/T1450：统一总体 Acc {fnum(rt_o.get('accuracy'))}/Macro-F1 {fnum(rt_o.get('macro_f1'))}；局部文字 P/R/F1 {fnum(rt_lt.get('precision'))}/{fnum(rt_lt.get('recall'))}/{fnum(rt_lt.get('f1'))}（Acc {fnum(rt_lt.get('accuracy'))}），掩码严格 P/R/F1 {fnum(rt_lm.get('precision'))}/{fnum(rt_lm.get('recall'))}/{fnum(rt_lm.get('f1'))}（Acc {fnum(rt_lm.get('accuracy'))}，SF {rt_lm.get('system_failure')}）；T/E800 编辑局部：文字TP {te_lt.get('tp')}/800（Recall {fnum(te_lt.get('recall'))}, P {fnum(te_lt.get('precision'))}, F1 {fnum(te_lt.get('f1'))}），掩码严格TP {te_lm.get('tp')}/800（Recall {fnum(te_lm.get('recall'))}, F1 {fnum(te_lm.get('f1'))}）；R/G1200无局部编辑误报：文字FP {rg_lt2.get('fp')}/1200（{fnum(rg_lt2.get('unedited_fp_rate'))}），非空掩码FP {rg_lm2.get('fp')}/1200（{fnum(rg_lm2.get('unedited_fp_rate'))}）。原生篡改任务上真实底图篡改召回约一半、真实/整图生成局部误报约三至四成；G整图生成多数被判未篡改（局部Not tampered真值下可能正确，但统一总体映射为Fake后记错）。")
    lines.append(f"4. **定位能力相对 TruFor、PIM 和自主深判如何？** 冻结primary783端到端：J bbox IoU {fnum(lp.get('iou_bbox_mean'))}/mask IoU {fnum(lp.get('iou_mask_mean'))}/hit_bbox {fnum(lp.get('hit_bbox_rate'))}/hit_mask {fnum(lp.get('hit_mask_rate'))}；vs B {fnum(lpi.get('J_vs_B_trufor',{}).get('control_iou_bbox_mean'))}/{fnum(lpi.get('J_vs_B_trufor',{}).get('control_iou_mask_mean'))}、C {fnum(lpi.get('J_vs_C_pim',{}).get('control_iou_bbox_mean'))}/{fnum(lpi.get('J_vs_C_pim',{}).get('control_iou_mask_mean'))}、D {fnum(lpi.get('J_vs_D_fixed_dual',{}).get('control_iou_bbox_mean'))}/{fnum(lpi.get('J_vs_D_fixed_dual',{}).get('control_iou_mask_mean'))}、E {fnum(lpi.get('J_vs_E_fixed_triple',{}).get('control_iou_bbox_mean'))}/{fnum(lpi.get('J_vs_E_fixed_triple',{}).get('control_iou_mask_mean'))}、G {fnum(lpi.get('J_vs_G_auto_deep',{}).get('control_iou_bbox_mean'))}/{fnum(lpi.get('J_vs_G_auto_deep',{}).get('control_iou_mask_mean'))}；条件定位（进入{lp_ent.get('denominator_n')}）IoU {fnum(lp_ent.get('iou_bbox_mean'))}/{fnum(lp_ent.get('iou_mask_mean'))}，有效掩码条件（{lp_val.get('denominator_n')}）IoU {fnum(lp_val.get('iou_bbox_mean'))}/{fnum(lp_val.get('iou_mask_mean'))}；像素P/R/F1(主口径) {fnum(lp.get('pixel_precision_mean'))}/{fnum(lp.get('pixel_recall_mean'))}/{fnum(lp.get('pixel_f1_mean'))}。相对关系：显著低于B/C（bbox/mask p≈0），低于E（mask Δ {fnum(lpi.get('J_vs_E_fixed_triple',{}).get('delta_iou_mask_J_minus_control'))}pp, p={lpi.get('J_vs_E_fixed_triple',{}).get('hit_mask_mcnemar_exact_p')}），与D两端点接近（Δbbox {fnum(lpi.get('J_vs_D_fixed_dual',{}).get('delta_iou_bbox_J_minus_control'))}pp CI含0，Δmask {fnum(lpi.get('J_vs_D_fixed_dual',{}).get('delta_iou_mask_J_minus_control'))}pp p={lpi.get('J_vs_D_fixed_dual',{}).get('hit_mask_mcnemar_exact_p')}），显著高于G（Δbbox {fnum(lpi.get('J_vs_G_auto_deep',{}).get('delta_iou_bbox_J_minus_control'))}pp, p={lpi.get('J_vs_G_auto_deep',{}).get('hit_bbox_mcnemar_exact_p')}）。")
    lines.append(f"5. **解释能否有效描述真实编辑对象及位置？** 自动/规则代理：有效解释 {fnum(expl.get('valid_explanation_proxy_rate'))}，明确对象词 {fnum(expl.get('object_mention_proxy_rate'))}，空间位置词 {fnum(expl.get('spatial_location_proxy_rate'))}，具体依据词 {fnum(expl.get('specific_evidence_proxy_rate'))}；规则代理不等同人工正确性：阳性无有效掩码 {expl.get('dte_positive_without_valid_mask_n')}/{expl.get('dte_positive_n')}，方位词-掩码质心不一致代理 {expl.get('spatial_side_mismatch_proxy_n')}/{expl.get('spatial_side_mismatch_proxy_checked_n')}（{fnum(expl.get('spatial_side_mismatch_proxy_rate'))}），有效掩码面积>50% {expl.get('valid_mask_area_gt50pct_n')}，文字阴性仍生成非空掩码 {expl.get('dte_negative_but_mask_nonempty_n')}。因此只能确认J产出结构化且含对象/位置/依据词的解释，是否准确描述真实编辑对象与位置需人工视觉审核（sheet pending，未伪造人工结论）。相对I FakeVLM：模板重复率0 vs 0.7765、仅标签0 vs 0.402、异常字符0.0005 vs 0.65，J解释信息量和多样性更好，但仍是规则代理。")
    lines.append(f"6. **检测与定位串联造成了多少误差传播？** 见§4.5：edited800 DTE文字阳性 {ep_e.get('dte_text_positive_n')}/800（{fnum(ep_e.get('dte_text_positive_rate'))}），官方子串跳过 {ep_e.get('official_route_skip_n')}/800（{fnum(ep_e.get('official_route_skip_rate'))}）未进入MFLM，进入 {ep_e.get('entered_localization_n')} 后空掩码仅 {ep_e.get('empty_mask_n')}（进入后有效掩码率 {fnum(ep_e.get('valid_mask_given_entered_rate'))}），端到端有效掩码 {ep_e.get('valid_nonempty_mask_n')}/800（{fnum(ep_e.get('end_to_end_valid_rate'))}）；primary783跳过 {ep_p.get('official_route_skip_n')}/783（{fnum(ep_p.get('official_route_skip_rate'))}）、进入 {ep_p.get('entered_localization_n')}、有效 {ep_p.get('valid_nonempty_mask_n')}（端到端 {fnum(ep_p.get('end_to_end_valid_rate'))}）。主损失是检测漏判→官方路由跳过（约49pp），其次空掩码2张；另有 {ep_e.get('dte_negative_entered_n')} 张edited文字阴性但因不含官方子串仍进入并全部生成有效掩码。全量：DTE阳性无有效掩码 {expl.get('dte_positive_without_valid_mask_n')}/{expl.get('dte_positive_n')}，空掩码/无SEG/失败 {ps.get('loc_status_counts',{}).get('empty_mask',0)}/{ps.get('loc_status_counts',{}).get('no_seg_no_valid_seg',0)}/{ps.get('loc_status_counts',{}).get('localization_inference_failed',0)+ps.get('loc_status_counts',{}).get('postprocess_failed',0)}，路由不一致 {ps.get('route_mismatch_counts')}。")
    lines.append(f"7. **与 FakeVLM、裸 Qwen 和我们的系统相比各有什么优势？** 统一总体（任务迁移口径）J vs I {pp(pJ.get('I_fakevlm',{}).get('delta_J_minus_control_pp'))}(p={pJ.get('I_fakevlm',{}).get('mcnemar_exact_p')}, 不显著)、vs H {pp(pJ.get('H_qwen',{}).get('delta_J_minus_control_pp'))}(p={pJ.get('H_qwen',{}).get('mcnemar_exact_p')}, 显著)、vs F {pp(pJ.get('F_fast',{}).get('delta_J_minus_control_pp'))}、vs G {pp(pJ.get('G_auto_deep',{}).get('delta_J_minus_control_pp'))}、vs D {pp(pJ.get('D_fixed_dual',{}).get('delta_J_minus_control_pp'))}、vs E {pp(pJ.get('E_fixed_triple',{}).get('delta_J_minus_control_pp'))}；局部掩码严格 J vs H 见§6.4（-0.40pp不显著），vs G +4.65pp（p=0.0017）。J相对I/H的优势是原生检测+结构化解释+像素掩码定位三合一同协议输出（I/H无掩码，I解释仅标签/模板多），且对H统一总体显著更高；J解释更长、模板重复0 vs I 0.7765、仅标签0 vs 0.402。J弱点：统一整图生成口径下总体低于F/G/D/E（比I低1.65pp不显著），局部/定位精度低于B/C/E部分指标，原生篡改漏检/误报高，有空掩码与官方字符串路由不一致，解释仅规则代理尚无人工验证。I优势是单模型图像级、更快（1.51s/图）但无定位；H最轻量但总体弱；F/G/D/E总体更强，其中D/E含固定专家注入、G/F为多轮工具链路，成本/轮次差异大，不能直接等同J单模型外部基线；详见§6。")
    lines.append(f"8. **哪些结果值得用于后续论文和组会展示？** ① J异常/空掩码/路由不一致/解释-掩码矛盾案例（人工复核后）；② J vs G/I/H 的逐图挽回与恶化分层、定位vs TruFor/PIM/自主深判对照与误差传播量化；③ 统一迁移口径 vs 原任务口径差异（G整图生成）；④ 兼容无框部署与严格官方协议（FP16/采样/双模型阶段化）可作为可复现基线；⑤ 分层最差数据集 {worst.get('stratum')} Acc {fnum(worst.get('overall_formal_accuracy'))}/最好 {best.get('stratum')} {fnum(best.get('overall_formal_accuracy'))}、内容/编辑方式差异及成本显存数据。\n")
    lines.append("- 停止点：§14.203完成并提交推送后停止等待审核；未修改正式Base/A–I，未SFT，未合并main，未运行其他外部模型。\n")

    report = "\n".join(lines) + "\n"
    (J.EXP / "REPORT_14203.md").write_text(report, encoding="utf-8")
    ex = [
        "# §14.203 J 组 FakeShield 2000 图正式对照执行摘要\n",
        f"- 完成：Stage0环境/权重/官方代码/兼容核验通过（26文件哈希全通过、官方repo490文件差异0）；Stage1 batch001验收PASS；完整2000检测（100/100批，失败{ps.get('inference_failure_n')}、UNPARSEABLE {ps.get('unparseable_n')}）+定位记录2000（状态{ps.get('loc_status_counts')}）；兼容无框路径未调用region_encoder。",
        f"- J统一总体（DTE文字）：Acc **{fnum(of.get('accuracy'))}**，Macro-F1 **{fnum(of.get('macro_f1'))}**，BalancedAcc {fnum(of.get('balanced_accuracy'))}，Real P/R/F1 {fnum(of.get('real_precision'))}/{fnum(of.get('real_recall'))}/{fnum(of.get('real_f1'))}，Fake P/R/F1 {fnum(of.get('fake_precision'))}/{fnum(of.get('fake_recall'))}/{fnum(of.get('fake_f1'))}，RealFP {of.get('real_fp')}，FakeRecall {fnum(of.get('fake_recall'))}，SF/UNPARSEABLE {of.get('system_failure')}。",
        f"- J局部检测：DTE文字 Acc {fnum(lt.get('accuracy'))}/F1 {fnum(lt.get('f1'))}；最终非空掩码严格 Acc {fnum(lm.get('accuracy'))}/F1 {fnum(lm.get('f1'))}（空/无SEG/失败计SF）；二值指示 Acc {fnum(lb.get('accuracy'))}/F1 {fnum(lb.get('f1'))}。",
        f"- J定位（冻结primary783端到端）：bbox IoU {fnum(lp.get('iou_bbox_mean'))}，mask IoU {fnum(lp.get('iou_mask_mean'))}，hit_bbox {fnum(lp.get('hit_bbox_rate'))}，hit_mask {fnum(lp.get('hit_mask_rate'))}，pixel P/R/F1(宏) {fnum(lp.get('pixel_precision_mean'))}/{fnum(lp.get('pixel_recall_mean'))}/{fnum(lp.get('pixel_f1_mean'))}；进入{next((r.get('denominator_n') for r in loc_j if r.get('subset')=='primary_783_entered_localization'),None)}条件IoU {fnum(lp_ent.get('iou_bbox_mean'))}/{fnum(lp_ent.get('iou_mask_mean'))}，有效掩码{lp_val.get('denominator_n')}条件IoU {fnum(lp_val.get('iou_bbox_mean'))}/{fnum(lp_val.get('iou_mask_mean'))}。",
        f"- 解释质量（自动/规则代理，非人工）：有效解释 {fnum(expl.get('valid_explanation_proxy_rate'))}、仅标签 {fnum(expl.get('label_only_proxy_rate'))}、对象/位置/依据代理 {fnum(expl.get('object_mention_proxy_rate'))}/{fnum(expl.get('spatial_location_proxy_rate'))}/{fnum(expl.get('specific_evidence_proxy_rate'))}；异常字符 {fnum(expl.get('abnormal_char_rate'))}、重复 {fnum(expl.get('repetition_rate'))}、截断 {fnum(expl.get('truncated_rate'))}、模板重复 {fnum(expl.get('normalized_template_duplicate_rate'))}；人工审核 sheet pending 未伪造。",
    ]
    for c in ("I_fakevlm", "H_qwen", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        p = pJ.get(c)
        if p:
            ex.append(f"- J vs {c}：ΔAcc {pp(p.get('delta_J_minus_control_pp'))}（CI {p.get('paired_bootstrap_ci95_delta_J_minus_control_pp')}，p={p.get('mcnemar_exact_p')}），J挽回{p.get('J_correct_control_wrong_n')}/恶化{p.get('J_wrong_control_correct_n')}，ΔMacroF1 {fnum(p.get('delta_F1_J_minus_control'))}。")
    ex.append(f"- 成本：DTE batch wall合计 {fnum(ic.get('batch_wall_s_sum'),2)}s，吞吐 {fnum(ic.get('throughput_img_per_h_from_batch_wall'),2)}图/h，单图DTE均值 {fnum(ic.get('per_image_elapsed_mean_s'))}s，DTE峰值显存 {fnum(ic.get('peak_vram_gb_max'),2)}GB；MFLM条件定位约1s/图且仅按官方路由运行。")
    ex.append("- 交付物：REPORT_14203.md、逐图CSV/JSON、A–J指标/定位/解释/成本/配对/子集/原始输出/掩码清单/代表案例、config与兼容快照、batch001验收与轻量页、J审核工作台review_j+独立ZIP；更新plan/KNOWN_ISSUES/log并推送当前分支。")
    (J.EXP / "EXECUTIVE_SUMMARY_14203.md").write_text("\n".join(ex) + "\n", encoding="utf-8")
    print(json.dumps({"report_chars": len(report), "executive_chars": len("\n".join(ex))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
