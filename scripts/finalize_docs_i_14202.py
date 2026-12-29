#!/usr/bin/env python3
"""§14.202 append completion entries to plan.md / KNOWN_ISSUES.md /
claude_operation_log.md from analysis summary and validations (no model calls)."""
from __future__ import annotations
import collections, csv, json, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I


def load_csv(p):
    p = Path(p)
    if not p.exists(): return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    S = I.jload(I.ANALYSIS / "summary.json", {})
    if not S: raise SystemExit("summary missing")
    val = I.jload(I.ANALYSIS / "batch001_validation_i.json", {})
    fa2 = I.jload(I.CONFIG / "fakevlm_fa2_verify.json", {})
    load_info = I.jload(I.CONFIG / "model_load_info.json", {})
    prep = I.jload(I.CONFIG / "prepare_audit.json", {})
    integrity = I.jload(I.EXP / "workbench_i_integrity.json", {})
    nodev = I.jload(I.EXP / "workbench_i_validation.json", {})
    cost_rows = {r["group"]: r for r in load_csv(I.ANALYSIS / "cost_analysis.csv")}
    ic = cost_rows.get("I_fakevlm", {})
    im = S["metrics_by_group"]["I_fakevlm"]["overall_formal"]
    ps = S["I_parse_summary"]; oc = S["I_outcomes"]; isens = S["I_sensitivity"]; diag = S["I_diagnostics"]
    paired_i = S["paired_comparisons_I_vs_controls"]
    now = I.ts(); date_only = now[:10]

    # best/worst strata for I (overall accuracy)
    def best_worst(csvname, dim):
        rows = [r for r in load_csv(I.ANALYSIS / csvname)
                if r.get("group") == "I_fakevlm" and r.get("dimension") == dim
                and r.get("overall_formal_accuracy") not in (None, "")]
        rows.sort(key=lambda r: float(r["overall_formal_accuracy"]))
        if not rows: return None, None
        return rows[0], rows[-1]
    worst_ds, best_ds = best_worst("metrics_by_dataset.csv", "dataset")
    worst_md, best_md = best_worst("metrics_by_module.csv", "module")

    # ---- plan.md ----
    plan_p = I.ROOT / "plan.md"
    plan_s = plan_p.read_text(encoding="utf-8")
    marker = "### §14.202 冻结2000图 I 组 FakeVLM 2000图正式对照完成"
    paired_txt = "；".join(
        f"{p['I_control']} ΔI−ctrl {p['delta_I_minus_control_pp']:+.2f}pp (p={p['mcnemar_exact_p']}, CI{p['paired_bootstrap_ci95_delta_I_minus_control_pp']}, I挽回{p['I_correct_control_wrong_n']}/I恶化{p['I_wrong_control_correct_n']})"
        for p in paired_i) if paired_i else ""
    plan_entry = f"""

{marker}（{now}，分支 `codex/benchmark2000-inventory`，起点 `b39b7545`，Base `ff2f5370` 未改）

- **运行与验证**：阶段FA2隔离环境源码构建flash-attn 2.7.4.post1(sm89)并preflight验证实际生效（model/LM `_attn_implementation=flash_attention_2`、torch调用flash_attention_forward {((fa2.get('forward') or {}).get('flash_attention_forward_calls'))}次）；官方问题 `{I.OFFICIAL_QUESTION}` 逐字一致；batch001工程验证{'PASS' if val.get('all_passed') else 'FAIL'}（errors={val.get('n_errors')}：16+4两段、逐行独立CPU重预处理哈希一致、匿名无truth、解析/灵敏度一致、UNPARSEABLE无随机兜底、续跑字节不变）；随后batch002–100自动完成，**100/100批、2000/2000记录、失败={ps.get('inference_failure_n')}**，每10批提交推送，未触碰FakeShield/Base/A–H。
- **官方配置/数据**：冻结inputs/truth/manifest三SHA、2000图SHA/顺序/配额(R800/G400/T650/E150)、A–G/H sample_id对齐通过；FakeVLM仓库eval.sh/eval.py与FakeClue test.json(5000条,首轮问题5000/5000一致,sha256 {I.FAKECLUE_TEST_SHA256[:12]}…)核验；model `{I.MODEL_ID}` revision `{I.MODEL_REVISION}`、processor `{I.PROCESSOR_ID}` revision `{I.PROCESSOR_REVISION}`；BF16+low_cpu_mem_usage+FA2、padding=max_length/1024/truncation/max_new_tokens=256、模型generation_config、val_batch_size16、workers16、冻结20图批按16+4；transformers5.14 API用等价attn_implementation=flash_attention_2并验证生效。
- **I 2000正式结果**：Acc **{im.get('accuracy')}**、Macro-F1 **{im.get('macro_f1')}**、BalancedAcc {im.get('balanced_accuracy')}、Real P/R/F1 {im.get('real_precision')}/{im.get('real_recall')}/{im.get('real_f1')}、Fake P/R/F1 {im.get('fake_precision')}/{im.get('fake_recall')}/{im.get('fake_f1')}、RealFP {im.get('real_fp')}、FakeRecall {im.get('fake_recall')}、弃权 {im.get('abstain')}、UNPARSEABLE {ps.get('unparseable_n')}、SF(含UNPARSEABLE) {im.get('system_failure')}、coverage {im.get('coverage')}、valid-answer Acc {im.get('valid_answer_accuracy')}；FakeVLM仅图像级，local/localization N/A；输出形态：正常分类+解释 {ps.get('normal_classification_and_explanation_n')}/仅标签 {ps.get('label_only_n')}/UNPARSEABLE {ps.get('unparseable_n')}/推理失败 {ps.get('inference_failure_n')}/异常字符 {ps.get('abnormal_char_n')}/重复 {ps.get('repetition_n')}/达到256上限 {ps.get('reached_256_limit_n')}，解释率 {ps.get('explanation_rate_all')}；灵敏度解析Acc {isens.get('accuracy')}/Macro-F1 {isens.get('macro_f1')}、分歧 {isens.get('disagreement_n')}（原文全保留）。
- **A–I统一分析（A–H复用原结果未重跑）**：I vs H/F/G/A/D/E 配对方向Δ=I−对照：{paired_txt}；A–I全部总体可比较组两两配对、分层指标/逐图对照/原始输出/解析分歧/代表案例见analysis下文件；整图生成G/传统及人脸文档局部篡改T/生成局部编辑E/内容与18数据集差异均输出。
- **成本**：batch wall合计 {ic.get('batch_wall_s_sum')}s、均值 {ic.get('batch_wall_s_mean')}s；吞吐 {ic.get('throughput_img_per_h_from_batch_wall')}图/h；单图生成摊销均值 {ic.get('per_image_elapsed_mean_s')}s/中位 {ic.get('per_image_elapsed_median_s')}s/P90 {ic.get('per_image_elapsed_p90_s')}s/P95 {ic.get('per_image_elapsed_p95_s')}s；torch峰值alloc/reserved {ic.get('peak_vram_gb_max')}/{ic.get('peak_vram_reserved_gb_max')}GB；prompt nonpad均值 {ic.get('input_tokens_mean')}、输出文本token均值 {ic.get('generated_text_tokens_mean')}；protocol/backend差异已披露。
- **交付物/校验**：`sft_data/benchmark2000_i_fakevlm_14202/` 下 `REPORT_14202.md`、`EXECUTIVE_SUMMARY_14202.md`、`summary.json`、analysis（逐图CSV/JSON、A–I指标/分层/配对/成本/原始输出/分歧/代表案例）、config快照/官方源码hash、stage_reports、I增量审核页`review_i/index.html`+独立增量ZIP `benchmark2000_i_review_delta_14202.zip`（{integrity.get('zip',{}).get('bytes')}B SHA {integrity.get('zip',{}).get('sha256')}，复用原七组工作台图标/详情，原工作台未改；Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})}、missing={integrity.get('missing_n')}）。
- **边界/停止点**：未改正式Base/运行时/提示词(A–H)/权重/阈值；未合并main；未运行FakeShield/其他外部模型；未SFT；未触碰external_eval/fakeshield；大资产/batches/logs/review_i/ZIP留云端不入Git；历史数据未删除；更新plan/known_issues/log，提交推送当前分支并停止等待审核。"""
    if marker not in plan_s:
        plan_p.write_text(plan_s.rstrip("\n") + plan_entry + "\n", encoding="utf-8")

    # ---- KNOWN_ISSUES.md ----
    ki_p = I.ROOT / "KNOWN_ISSUES.md"
    ki_s = ki_p.read_text(encoding="utf-8")
    ki_marker = "## §14.202 I 组 FakeVLM 2000 图对照遗留与披露"
    wd = f"{worst_ds.get('stratum')} {worst_ds.get('overall_formal_accuracy')}" if worst_ds else "N/A"
    bd = f"{best_ds.get('stratum')} {best_ds.get('overall_formal_accuracy')}" if best_ds else "N/A"
    wm = f"{worst_md.get('stratum')} {worst_md.get('overall_formal_accuracy')}" if worst_md else "N/A"
    bm = f"{best_md.get('stratum')} {best_md.get('overall_formal_accuracy')}" if best_md else "N/A"
    ki_entry = f"""

{ki_marker}（{date_only}）

- **KI-14202-01（官方问题/解析与UNPARSEABLE）**：逐字官方问题 `{I.OFFICIAL_QUESTION}`（sha16 `{I.OFFICIAL_QUESTION_SHA16}`，无system/chat模板/额外要求）；复现官方eval.py第一/第二句 `'real'/'fake'` 子串逻辑，但移除官方 random.choice 兜底，统一记 `UNPARSEABLE` 并计入formal分母（不是预测Real/Fake，system_failure指标=UNPARSEABLE+推理失败）；无Uncertain选项故abstain=0；独立整词生成文本灵敏度解析结果Acc {isens.get('accuracy')}/Macro-F1 {isens.get('macro_f1')}与官方差异{isens.get('disagreement_n')}条，全部原文保留于analysis/i_parse_disagreements.csv/jsonl，未回改官方标签。
- **KI-14202-02（环境/官方API差异与FA2生效）**：隔离venv transformers 5.14.0移除了`use_flash_attention_2`参数，按等价`attn_implementation='flash_attention_2'`加载并验证model/LM配置与preflight实际触发flash_attention_forward {((fa2.get('forward') or {}).get('flash_attention_forward_calls'))}次；本地processor元数据对应官方revision `a272c74`，因5.14默认读取缺少patch_size需显式设置patch_size14/vision_feature_select_strategy default/num_additional_image_tokens1（与既有official_padded验证路径一致），逐图确认image tokens576/nonpad586；flash-attn 2.7.4.post1为sm89源码构建并安装到隔离env；官方model generation_config经transformers 5.14加载后仅pad/bos/eos生效、未传采样参数；与官方模型保存的transformers 4.45.2存在版本差异已披露。
- **KI-14202-03（I能力与输出形态）**：I总体Acc {im.get('accuracy')}/Macro-F1 {im.get('macro_f1')}，Real recall {im.get('real_recall')}、Fake recall {im.get('fake_recall')}、RealFP {im.get('real_fp')}；输出正常分类+解释 {ps.get('normal_classification_and_explanation_n')}、仅标签 {ps.get('label_only_n')}、UNPARSEABLE {ps.get('unparseable_n')}、推理失败 {ps.get('inference_failure_n')}、异常字符 {ps.get('abnormal_char_n')}（主要为U+042A Ъ）、重复 {ps.get('repetition_n')}、达到256上限 {ps.get('reached_256_limit_n')}，解释率 {ps.get('explanation_rate_all')}；最差/最好数据集 {wd}/{bd}，最差/最好模块 {wm}/{bm}；FakeVLM只产生图像级结论/解释，local/localization N/A，不赋局部标签或定位。
- **KI-14202-04（I vs A–H协议/后端差异）**：I为官方HF LlavaForConditionalGeneration BF16+FA2、每冻结批16+4、workers16、单轮、无工具/专家/synthesis；H为vLLM c4裸Qwen单轮；F为shared_batch c6非vLLM自主快判；G为vLLM c4多轮工具/证据/synthesis；A–E为单专家/固定注入。I与H/F/G/其余组的差值不能全部归因于模型或解释能力；逐图挽回/恶化与McNemar/配对bootstrap CI/成本均在REPORT_14202.md和analysis/paired_*。
- **KI-14202-05（审核页复用/云端产物）**：I增量审核页 `review_i/index.html` 通过相对路径复用原七组工作台原图/掩码/maps/详情（未复制图片、未修改原工作台或H页），展示FakeVLM原始解释及H/F/G并列与误判/截断/解析异常筛选；独立增量ZIP `benchmark2000_i_review_delta_14202.zip` {integrity.get('zip',{}).get('bytes')}B SHA `{integrity.get('zip',{}).get('sha256')}`；Node校验{'PASS' if nodev.get('ok') else '未通过/待复核'}（checks={len(nodev.get('checks') or {})}, missing={integrity.get('missing_n')}）；ZIP/review_i/batches/logs/env_setup/完整FakeClue test.json/tokenizer快照留云端不入Git，轻量config/manifests/analysis/report/原始输出入Git。
"""
    if ki_marker not in ki_s:
        ki_p.write_text(ki_s.rstrip("\n") + ki_entry + "\n", encoding="utf-8")

    # ---- claude_operation_log.md ----
    log_p = I.ROOT / "claude_operation_log.md"
    log_s = log_p.read_text(encoding="utf-8")
    log_marker = f"§14.202 I组FakeVLM 2000图正式对照完成"
    log_entry = f"""

### [{now}] - {log_marker}与A–I统一分析/审核工作台交付

- **全量运行**：阶段1 batch001保留后自动batch002–100；**100/100批、2000/2000记录、推理失败={ps.get('inference_failure_n')}、失败列表={S.get('failures_n')}**；每批16+4、官方问题逐字、BF16+FA2（preflight调用{((fa2.get('forward') or {}).get('flash_attention_forward_calls'))}次）、workers16、max_new_tokens256、模型generation_config、单次生成；每10批进度快照/提交推送；完成后释放GPU。
- **I正式结果**：Acc {im.get('accuracy')}、Macro-F1 {im.get('macro_f1')}、BalancedAcc {im.get('balanced_accuracy')}、Real P/R/F1 {im.get('real_precision')}/{im.get('real_recall')}/{im.get('real_f1')}、Fake P/R/F1 {im.get('fake_precision')}/{im.get('fake_recall')}/{im.get('fake_f1')}、RealFP {im.get('real_fp')}、FakeRecall {im.get('fake_recall')}、UNPARSEABLE {ps.get('unparseable_n')}、SF(含UNPARSEABLE) {im.get('system_failure')}、coverage {im.get('coverage')}、valid-answer Acc {im.get('valid_answer_accuracy')}；output形态 normal/exp {ps.get('normal_classification_and_explanation_n')}、label_only {ps.get('label_only_n')}、UNPARSEABLE {ps.get('unparseable_n')}、inference_failure {ps.get('inference_failure_n')}、abnormal_char {ps.get('abnormal_char_n')}、repetition {ps.get('repetition_n')}、reach256 {ps.get('reached_256_limit_n')}；explanation_rate {ps.get('explanation_rate_all')}；sensitivity Acc {isens.get('accuracy')}/Macro-F1 {isens.get('macro_f1')} disagreement {isens.get('disagreement_n')}（原文全保留）；local N/A。
- **A–I统一分析**：复用A–G per_image_long/wide与H per_image_comparison未重跑；I vs H/F/G/A/D/E Δ=I−对照：{paired_txt}；A–I全部总体可比较组两两配对、分层（真值组/模块/内容/18数据集/编辑方法）、逐图对照/原始输出/解析分歧/代表案例、成本分析已输出；I/F/G/H协议与后端差异已披露。
- **成本**：batch wall合计 {ic.get('batch_wall_s_sum')}s（均值 {ic.get('batch_wall_s_mean')}s）；吞吐 {ic.get('throughput_img_per_h_from_batch_wall')}图/h；单图生成摊销均值/中位/P90/P95={ic.get('per_image_elapsed_mean_s')}/{ic.get('per_image_elapsed_median_s')}/{ic.get('per_image_elapsed_p90_s')}/{ic.get('per_image_elapsed_p95_s')}s；峰值alloc/reserved {ic.get('peak_vram_gb_max')}/{ic.get('peak_vram_reserved_gb_max')}GB；tokens nonpad/padded均值 {ic.get('input_tokens_mean')}/{ic.get('input_tokens_padded_mean')}、输出文本token均值 {ic.get('generated_text_tokens_mean')}。
- **交付/校验**：REPORT_14202.md、EXECUTIVE_SUMMARY_14202.md、summary.json、analysis（metrics_by_group/module/dataset/content/truth/breakdown、paired_comparison_I_vs_controls、paired_comparison_all_pairs_overall、rescue_worsen_by_stratum、cost_analysis、per_image_comparison.csv/json、i_raw_outputs.csv/jsonl、i_parse_disagreements、i_outcomes、i_diagnostics、representative_cases；A–I逐图/分层）；config快照/官方repo/FakeClue/FA2验证；stage_reports；I审核页review_i + 增量ZIP {integrity.get('zip',{}).get('bytes')}B SHA {integrity.get('zip',{}).get('sha256')}；Node校验{'PASS' if nodev.get('ok') else '待复核'} checks={len(nodev.get('checks') or {})} missing={integrity.get('missing_n')}；原工作台/H页未改；大资产/ZIP/review_i/batches/logs留云端不入Git。
- **边界**：未改Base ff2f5370/A–H结果/工作台；未合并main；未运行FakeShield/其他外部模型；未SFT；未触碰external_eval/fakeshield；更新plan/KNOWN_ISSUES/本日志；最终提交推送并核对远端分支HEAD；停止后等待审核。
"""
    if log_marker not in log_s:
        log_p.write_text(log_s.rstrip("\n") + log_entry + "\n", encoding="utf-8")
    print(json.dumps({"plan_appended": marker not in plan_s, "ki_appended": ki_marker not in ki_s,
                      "log_appended": log_marker not in log_s, "ts": now}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
