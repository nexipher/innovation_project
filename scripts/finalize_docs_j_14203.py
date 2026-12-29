#!/usr/bin/env python3
"""§14.203 append completion entries to plan.md / KNOWN_ISSUES.md /
claude_operation_log.md from analysis summary and validations."""
from __future__ import annotations
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J


def load_csv(p):
    p = Path(p)
    if not p.exists(): return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    S = J.jload(J.ANALYSIS / "summary.json", {})
    if not S: raise SystemExit("summary missing")
    val = J.jload(J.ANALYSIS / "batch001_validation_j.json", {})
    prep = J.jload(J.CONFIG / "prepare_audit.json", {})
    wv = J.jload(J.CONFIG / "model_weight_verification.json", {})
    compat = J.jload(J.CONFIG / "compat_summary.json", {})
    integ = J.jload(J.EXP / "workbench_j_integrity.json", {})
    nodev = J.jload(J.EXP / "workbench_j_validation.json", {})
    httpv = J.jload(J.EXP / "workbench_j_http_validation.json", {})
    cost_rows = {r["group"]: r for r in load_csv(J.ANALYSIS / "cost_analysis.csv")}
    ic = cost_rows.get("J_fakeshield", {})
    jb = S["metrics_by_group"]["J_fakeshield"]
    of = jb["overall_formal"]; lt = jb["local_formal_text"]; lm = jb["local_formal"]; lb = jb["local_formal_mask_binary"]
    ps = S["J_parse_summary"]; expl = S["J_explanation_quality"]
    loc_j = load_csv(J.ANALYSIS / "localization_analysis_j.csv")
    lp = next((r for r in loc_j if r.get("subset") == "primary_783_end_to_end"), {})
    lpe = next((r for r in loc_j if r.get("subset") == "primary_783_entered_localization"), {})
    lpv = next((r for r in loc_j if r.get("subset") == "primary_783_valid_nonempty_mask"), {})
    paired_j = S["paired_overall_J_vs_controls"]
    loc_pairs = S["paired_localization_J_vs_controls"]
    lp_ent_den = lpe.get("denominator_n")
    paired_txt = "；".join(
        f"{p['J_control']} ΔJ−ctrl {p['delta_J_minus_control_pp']:+.2f}pp(p={p['mcnemar_exact_p']}, CI{p['paired_bootstrap_ci95_delta_J_minus_control_pp']}, J挽回{p['J_correct_control_wrong_n']}/J恶化{p['J_wrong_control_correct_n']})"
        for p in paired_j)
    loc_pair_txt = "；".join(
        f"{p['pair']} bboxIoU J/ctrl {p['J_iou_bbox_mean']}/{p['control_iou_bbox_mean']} maskIoU {p['J_iou_mask_mean']}/{p['control_iou_mask_mean']} hit_bbox J/ctrl {p['J_hit_bbox_rate']}/{p['control_hit_bbox_rate']} Mcp={p['hit_bbox_mcnemar_exact_p']}"
        for p in loc_pairs)
    now = J.ts(); date_only = now[:10]

    # plan.md
    plan_p = J.ROOT / "plan.md"; plan_s = plan_p.read_text(encoding="utf-8")
    marker = "### §14.203 冻结2000图 J 组 FakeShield 2000图检测+解释+定位正式对照完成"
    plan_entry = f"""

{marker}（{now}，分支 `codex/benchmark2000-inventory`，起点 `af124b4b`，Base `ff2f5370` 未改）

- **Stage0/兼容核验**：复用部署 `/root/autodl-tmp/external_eval/fakeshield` 与 runtime312（Python3.12.3/torch2.5.1+cu124/DTE transformers4.37.2/MFLM vendored4.28.0+tokenizers0.15.2）；26权重/CLIP文件哈希全通过={wv.get('all_ok')}；官方repo tar(commit {J.OFFICIAL_REPO_COMMIT})490文件与FakeShield-main差异0；仅MFLM兼容副本 smoke/loc 修改 {compat.get('modified_or_added_compat_files')}（无gradio、PNG后缀、NO_SEG、assert bboxes None、region_encoder=None+非空bbox拒绝、tokenizer约束放宽），无框路径不调用region_encoder；配置/代码/权重哈希/兼容diff快照入库config。
- **Stage1验收**：batch001 20张 DTE+DTG→释放→MFLM定位 验收{'PASS' if val.get('all_passed') else 'FAIL'}（errors={val.get('n_errors')}，warnings={len(val.get('warnings') or [])}）：DTE 20/20解析ok，DTG自动预测/官方问题逐字/固定seed；MFLM输入==本轮DTE原始输出、官方问题列表+seed可复现、bboxes=None；状态跳过/有效掩码/空掩码/无SEG/失败严格分开；轻量审核页 `review_j/batch001.html` missing=0；断点续跑records字节不变；验收通过保留计入正式成绩。
- **全量运行**：DTE 100/100批2000/2000记录、推理失败{ps.get('inference_failure_n')}、UNPARSEABLE {ps.get('unparseable_n')}；MFLM定位记录2000/2000状态{ps.get('loc_status_counts')}；每10批提交推送；磁盘>8GiB、未OOM、未触碰FakeShield源码/权重。
- **J 正式结果**：统一总体Acc **{of.get('accuracy')}**/Macro-F1 **{of.get('macro_f1')}**/BalancedAcc {of.get('balanced_accuracy')}，Real P/R/F1 {of.get('real_precision')}/{of.get('real_recall')}/{of.get('real_f1')}，Fake P/R/F1 {of.get('fake_precision')}/{of.get('fake_recall')}/{of.get('fake_f1')}，RealFP {of.get('real_fp')}/FakeFN {of.get('fake_fn_as_real')}，SF/UNPARSEABLE {of.get('system_failure')}；局部DTE文字Acc/F1 {lt.get('accuracy')}/{lt.get('f1')}，掩码严格Acc/F1 {lm.get('accuracy')}/{lm.get('f1')}，掩码二值Acc/F1 {lb.get('accuracy')}/{lb.get('f1')}；定位primary783端到端bbox/mask IoU {lp.get('iou_bbox_mean')}/{lp.get('iou_mask_mean')}、hit bbox/mask {lp.get('hit_bbox_rate')}/{lp.get('hit_mask_rate')}、pixel P/R/F1(宏) {lp.get('pixel_precision_mean')}/{lp.get('pixel_recall_mean')}/{lp.get('pixel_f1_mean')}；条件进入{lp_ent_den} IoU {lpe.get('iou_bbox_mean')}/{lpe.get('iou_mask_mean')}、有效掩码{lpv.get('denominator_n')} IoU {lpv.get('iou_bbox_mean')}/{lpv.get('iou_mask_mean')}；R/G/RT/GE/TE/RG无编辑误报子集已报告；原任务迁移口径已在报告披露。
- **解释专项（自动/规则代理，非人工）**：有效解释{expl.get('valid_explanation_proxy_rate')}、仅标签{expl.get('label_only_proxy_rate')}、对象/位置/依据代理{expl.get('object_mention_proxy_rate')}/{expl.get('spatial_location_proxy_rate')}/{expl.get('specific_evidence_proxy_rate')}、异常字符{expl.get('abnormal_char_rate')}、重复{expl.get('repetition_rate')}、截断{expl.get('truncated_rate')}、归一化模板重复{expl.get('normalized_template_duplicate_rate')}、矛盾{expl.get('detection_explanation_contradiction_parse_rate')}、阳性无有效掩码{expl.get('dte_positive_without_valid_mask_n')}/{expl.get('dte_positive_n')}；I vs J对照与人工审核pending sheet分列。
- **A–J对照/配对**：{paired_txt}；局部J text/mask vs B/G/E/D/H与定位J vs B/C/D/E/G配对：{loc_pair_txt}；A–J总体/分层/子集/定位/成本/逐图/原始输出/代表案例全部输出。
- **成本/交付/校验**：DTE batch wall合计{ic.get('batch_wall_s_sum')}s、吞吐{ic.get('throughput_img_per_h_from_batch_wall')}图/h、单图DTE均值{ic.get('per_image_elapsed_mean_s')}s、DTE峰值显存{ic.get('peak_vram_gb_max')}GB；MFLM仅按官方路由条件运行；REPORT_14203.md/EXECUTIVE_SUMMARY_14203.md/summary.json/analysis/config/stage_reports；审核页review_j/index.html+独立ZIP benchmark2000_j_review_14203.zip {integ.get('zip',{}).get('bytes')}B SHA {integ.get('zip',{}).get('sha256')}；Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})} missing={integ.get('missing_n')}，HTTP校验{'PASS' if httpv.get('ok') else '待复核'}；原七组工作台未改。
- **边界/停止点**：未改Base ff2f5370/A–I结果/工作台、未合并main、未SFT、未运行其他外部模型、未修改FakeShield部署源码权重；大资产/batches/logs/masks/overlays/review_j/ZIP留云端；更新plan/KNOWN_ISSUES/log，提交推送并回读远端HEAD后停止等待审核。"""
    if marker not in plan_s:
        plan_p.write_text(plan_s.rstrip("\n") + plan_entry + "\n", encoding="utf-8")

    # KNOWN_ISSUES.md
    ki_p = J.ROOT / "KNOWN_ISSUES.md"; ki_s = ki_p.read_text(encoding="utf-8")
    ki_marker = "## §14.203 J 组 FakeShield 2000 图对照遗留与披露"
    ki_entry = f"""

{ki_marker}（{date_only}）

- **KI-14203-01（官方兼容环境与无框路径）**：复用部署 runtime312（Python3.12.3/torch2.5.1+cu124/DTE transformers4.37.2/MFLM vendored transformers4.28.0/tokenizers0.15.2）与26文件全哈希通过权重；官方repo 490文件diff0；仅 smoke/loc 修改 `{compat.get('modified_or_added_compat_files')}`（去gradio/PNG后缀/NO_SEG/assert bboxes None/random.seed0；region_encoder=None且仅非空bbox抛错；vendored transformers版本约束放宽）；2000正式样本均 bboxes=None，不调用region_encoder，官方无框推理路径不变；与作者原 Docker(Python3.9/PyTorch1.13/CUDA11.6/MMCV) 环境差异已如实披露，未证明逐值等价。
- **KI-14203-02（统一迁移口径 vs 原生任务）**：统一总体将DTE明确篡改阳性→Fake、明确未篡改→Real，并按R→Real、G/T/E→Fake计分；FakeShield原任务是篡改检测+定位，G整图生成在原生语义可能为未篡改，因此统一口径不是原论文成绩；已同时报告完整2000/RG1200/RT1450/GE550/TE800/RG无局部编辑误报，以及局部DTE文字与最终非空掩码两种检测口径；解析采用明确最终结论+否定/条件/矛盾处理，UNPARSEABLE计入formal分母（本轮0）；官方字符串 `has not been tampered with` 跳过机制未改动，自然语言/路由不一致 {ps.get('route_mismatch_counts')} 已逐条记录。
- **KI-14203-03（J能力/解释/定位结果与失败传播）**：统一总体Acc {of.get('accuracy')}/Macro-F1 {of.get('macro_f1')}；局部文字Acc/F1 {lt.get('accuracy')}/{lt.get('f1')}，掩码严格 {lm.get('accuracy')}/{lm.get('f1')}，状态分布 {ps.get('loc_status_counts')}；定位primary783端到端bbox/mask IoU {lp.get('iou_bbox_mean')}/{lp.get('iou_mask_mean')}，进入条件{lp_ent_den}/{lpe.get('denominator_n')}，有效掩码条件Den={lpv.get('denominator_n')} IoU {lpv.get('iou_bbox_mean')}/{lpv.get('iou_mask_mean')}；解释有效/仅标签/对象/位置/依据代理 {expl.get('valid_explanation_proxy_rate')}/{expl.get('label_only_proxy_rate')}/{expl.get('object_mention_proxy_rate')}/{expl.get('spatial_location_proxy_rate')}/{expl.get('specific_evidence_proxy_rate')}，异常字符{expl.get('abnormal_char_rate')}/重复{expl.get('repetition_rate')}/截断{expl.get('truncated_rate')}/模板重复{expl.get('normalized_template_duplicate_rate')}/矛盾{expl.get('detection_explanation_contradiction_parse_rate')}/阳性无有效掩码{expl.get('dte_positive_without_valid_mask_n')}；所有解释指标明确为自动/规则代理，人工视觉审核sheet pending未伪造。
- **KI-14203-04（A–J协议/后端差异与配对）**：J为DTG resnet50+DTE-FDM fp16单图采样(temperature0.2/do_sample/top_p=None/beams1/max1024)+按官方路由条件MFLM bf16(无框/512)；I为FakeVLM HF batch16+4 FA2；H/G vLLM c4；F非vLLM c6；D/E固定专家注入；横向差异不能全部归因模型能力；J vs I/H/F/G/D/E与J局部/定位配对结果、McNemar/bootstrap CI、逐图挽回/恶化均在REPORT_14203.md与analysis。
- **KI-14203-05（审核页/ZIP/云端边界）**：J独立审核页 `review_j/index.html` 复用原七组工作台原图/GT/详情（未改原工作台），展示J预测掩码/叠加、DTG、原始检测/定位回答、G/I/H/F等其他组并排，支持数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧筛选；独立ZIP `benchmark2000_j_review_14203.zip` {integ.get('zip',{}).get('bytes')}B SHA `{integ.get('zip',{}).get('sha256')}`含review_j与J masks/overlays（不含原图/GT复用原工作台）；Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})}、missing={integ.get('missing_n')}，HTTP校验{'PASS' if httpv.get('ok') else '待复核'}；ZIP/review_j/batches/logs/masks/overlays留云端不入Git。
"""
    if ki_marker not in ki_s:
        ki_p.write_text(ki_s.rstrip("\n") + ki_entry + "\n", encoding="utf-8")

    # claude_operation_log.md
    log_p = J.ROOT / "claude_operation_log.md"; log_s = log_p.read_text(encoding="utf-8")
    log_marker = "§14.203 J组FakeShield 2000图检测+解释+定位正式对照完成"
    log_entry = f"""

### [{now}] - {log_marker}与A–J统一分析/审核工作台交付

- **全量运行**：Stage1 batch001验收PASS（DTE+DTG→释放→MFLM，双阶段轻量审核页）后自动Stage2剩余1980张DTE检测解释+Stage3按官方路由常驻MFLM定位；DTE 100/100批2000/2000记录失败{ps.get('inference_failure_n')}/UNPARSEABLE {ps.get('unparseable_n')}；定位记录2000/2000状态{ps.get('loc_status_counts')}；每10批提交推送；无OOM/磁盘暂停；未触碰FakeShield源码权重。
- **J正式结果**：统一总体Acc {of.get('accuracy')}/Macro-F1 {of.get('macro_f1')}/BalancedAcc {of.get('balanced_accuracy')}，Real P/R/F1 {of.get('real_precision')}/{of.get('real_recall')}/{of.get('real_f1')}，Fake P/R/F1 {of.get('fake_precision')}/{of.get('fake_recall')}/{of.get('fake_f1')}，RealFP {of.get('real_fp')}/FakeFN {of.get('fake_fn_as_real')}/SF {of.get('system_failure')}；局部DTE文字Acc/F1 {lt.get('accuracy')}/{lt.get('f1')}，掩码严格Acc/F1 {lm.get('accuracy')}/{lm.get('f1')}，二值指示 {lb.get('accuracy')}/{lb.get('f1')}；定位primary783端到端bbox/mask IoU {lp.get('iou_bbox_mean')}/{lp.get('iou_mask_mean')} hit bbox/mask {lp.get('hit_bbox_rate')}/{lp.get('hit_mask_rate')} pixel P/R/F1 {lp.get('pixel_precision_mean')}/{lp.get('pixel_recall_mean')}/{lp.get('pixel_f1_mean')}；进入条件{lp_ent_den} IoU {lpe.get('iou_bbox_mean')}/{lpe.get('iou_mask_mean')}；有效掩码条件{lpv.get('denominator_n')} IoU {lpv.get('iou_bbox_mean')}/{lpv.get('iou_mask_mean')}。
- **解释质量（自动/规则代理，非人工）**：有效解释{expl.get('valid_explanation_proxy_rate')}/仅标签{expl.get('label_only_proxy_rate')}/对象{expl.get('object_mention_proxy_rate')}/位置{expl.get('spatial_location_proxy_rate')}/依据{expl.get('specific_evidence_proxy_rate')}/异常{expl.get('abnormal_char_rate')}/重复{expl.get('repetition_rate')}/截断{expl.get('truncated_rate')}/模板重复{expl.get('normalized_template_duplicate_rate')}/矛盾{expl.get('detection_explanation_contradiction_parse_rate')}/阳性无有效掩码{expl.get('dte_positive_without_valid_mask_n')}；I vs J对照表、分层、人工审核pending sheet与代表案例已输出。
- **A–J对照**：{paired_txt}；定位配对：{loc_pair_txt}；A–J总体/局部/定位/分层（数据集/内容/模块/年代/生成方式/编辑方式/面积/历史未见）/子集/配对/成本/逐图/原始输出/代表案例均输出。
- **交付/校验**：REPORT_14203.md、EXECUTIVE_SUMMARY_14203.md、summary.json、config环境/权重/官方repo/兼容diff/模型加载协议快照、stage_reports/batch001验收、review_j/batch001.html、review_j/index.html、workbench_j_integrity.json、Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})}/missing={integ.get('missing_n')}、HTTP校验{'PASS' if httpv.get('ok') else '待复核'}、ZIP benchmark2000_j_review_14203.zip {integ.get('zip',{}).get('bytes')}B SHA {integ.get('zip',{}).get('sha256')}。
- **成本**：DTE batch wall合计{ic.get('batch_wall_s_sum')}s（均值{ic.get('batch_wall_s_mean')}s），吞吐{ic.get('throughput_img_per_h_from_batch_wall')}图/h，单图DTE均值/中位/P90/P95={ic.get('per_image_elapsed_mean_s')}/{ic.get('per_image_elapsed_median_s')}/{ic.get('per_image_elapsed_p90_s')}/{ic.get('per_image_elapsed_p95_s')}s，峰值显存{ic.get('peak_vram_gb_max')}GB；MFLM条件运行（见cost_analysis.csv）。
- **边界**：未改Base ff2f5370/A–I结果/工作台；未合并main；未SFT；未运行其他外部模型；未修改FakeShield部署源码权重；更新plan/KNOWN_ISSUES/本日志；最终提交推送并回读远端分支HEAD；停止等待审核。
"""
    if log_marker not in log_s:
        log_p.write_text(log_s.rstrip("\n") + log_entry + "\n", encoding="utf-8")
    print(json.dumps({"plan_appended": marker not in plan_s, "ki_appended": ki_marker not in ki_s,
                      "log_appended": log_marker not in log_s, "ts": now}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
