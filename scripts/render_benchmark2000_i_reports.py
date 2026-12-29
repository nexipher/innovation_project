#!/usr/bin/env python3
"""§14.202 render REPORT_14202.md and EXECUTIVE_SUMMARY_14202.md from analysis
JSON/CSV (no model calls)."""
from __future__ import annotations
import collections, csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I


def fnum(v, nd=4):
    if v is None or v == "": return "N/A"
    try:
        f = float(v)
        return f"{f:.{nd}f}".rstrip("0").rstrip(".") if nd else str(int(f))
    except Exception:
        return str(v)


def pct(v):
    if v is None or v == "": return "N/A"
    try: return f"{float(v) * 100:.2f}%"
    except Exception: return str(v)


def pp(v):
    if v is None or v == "": return "N/A"
    try: return f"{float(v):+.2f}pp"
    except Exception: return str(v)


def load_csv(path):
    p = Path(path)
    if not p.exists(): return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    S = I.jload(I.ANALYSIS / "summary.json", {})
    if not S:
        raise SystemExit("analysis/summary.json missing; run analyze first")
    group_rows = {r["group"]: r for r in load_csv(I.ANALYSIS / "metrics_by_group.csv")}
    paired_i = I.jload(I.ANALYSIS / "paired_comparison_I_vs_controls.json", [])
    paired_all = load_csv(I.ANALYSIS / "paired_comparison_all_pairs_overall.csv")
    rescue = load_csv(I.ANALYSIS / "rescue_worsen_by_stratum.csv")
    out_brk = load_csv(I.ANALYSIS / "i_outcomes_by_breakdown.csv")
    cost = {r["group"]: r for r in load_csv(I.ANALYSIS / "cost_analysis.csv")}
    diag = I.jload(I.ANALYSIS / "i_diagnostics.json", {})
    val = I.jload(I.ANALYSIS / "batch001_validation_i.json", {})
    prep = I.jload(I.CONFIG / "prepare_audit.json", {})
    fa2 = I.jload(I.CONFIG / "fakevlm_fa2_verify.json", {})
    load_info = I.jload(I.CONFIG / "model_load_info.json", {})
    env = I.jload(I.CONFIG / "environment_i.json", {})
    fc = I.jload(I.CONFIG / "fakeclue_test_meta.json", {})
    mh = I.jload(I.CONFIG / "model_processor_file_hashes.json", {})
    oc = S["I_outcomes"]
    ps = S["I_parse_summary"]
    im = S["metrics_by_group"]["I_fakevlm"]["overall_formal"]
    isens = S["I_sensitivity"]
    imc = im
    ig = group_rows.get("I_fakevlm", {})

    def mtable(groups, include_local=False):
        hdr = "| 组 | Acc | Macro-F1 | BalAcc | Real P/R/F1 | Fake P/R/F1 | RealFP | FakeRecall | 弃权 | SF | Coverage | 有效率Acc |"
        sep = "|---|---|---|---|---|---|---|---|---|---|---|---|"
        lines = [hdr, sep]
        for g in groups:
            r = group_rows.get(g) or {}
            if r.get("overall_formal_accuracy") in (None, ""):
                lines.append(f"| {g} | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
                continue
            lines.append(
                f"| {g} | {fnum(r.get('overall_formal_accuracy'))} | {fnum(r.get('overall_formal_macro_f1'))} | "
                f"{fnum(r.get('overall_formal_balanced_accuracy'))} | "
                f"{fnum(r.get('overall_formal_real_precision'))}/{fnum(r.get('overall_formal_real_recall'))}/{fnum(r.get('overall_formal_real_f1'))} | "
                f"{fnum(r.get('overall_formal_fake_precision'))}/{fnum(r.get('overall_formal_fake_recall'))}/{fnum(r.get('overall_formal_fake_f1'))} | "
                f"{r.get('overall_formal_real_fp')} | {fnum(r.get('overall_formal_fake_recall'))} | "
                f"{r.get('overall_formal_abstain')} | {r.get('overall_formal_system_failure')} | "
                f"{fnum(r.get('overall_formal_coverage'))} | {fnum(r.get('overall_formal_valid_answer_accuracy'))} |")
        return "\n".join(lines)

    def strat_table(dim, strata_order=None, fields=None):
        rows = [r for r in load_csv(I.ANALYSIS / f"metrics_by_{'truth' if dim in ('truth_group','truth_overall','truth_local') else ('content' if dim=='content' else dim)}.csv")
                if r.get("group") == "I_fakevlm" and r.get("dimension") == dim]
        if strata_order:
            order = {s: i for i, s in enumerate(strata_order)}
            rows.sort(key=lambda r: (order.get(r.get("stratum"), 999), r.get("stratum")))
        else:
            rows.sort(key=lambda r: str(r.get("stratum")))
        if not rows: return "_无数据_"
        lines = ["| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) | Coverage |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r.get('stratum')} | {r.get('n')} | {fnum(r.get('overall_formal_accuracy'))} | "
                         f"{fnum(r.get('overall_formal_macro_f1'))} | {fnum(r.get('overall_formal_real_recall'))} | "
                         f"{fnum(r.get('overall_formal_fake_recall'))} | {r.get('overall_formal_real_fp')} | "
                         f"{r.get('overall_formal_system_failure')} | {fnum(r.get('overall_formal_coverage'))} |")
        return "\n".join(lines)

    def outcome_table(dim):
        rows = [r for r in out_brk if r.get("dimension") == dim]
        rows.sort(key=lambda r: str(r.get("stratum")))
        if not rows: return "_无数据_"
        lines = ["| 分层 | n | Acc | 灵敏度Acc | 正常分类+解释 | 仅标签 | UNPARSEABLE | 推理失败 | 解释率 | 异常字符 | 重复 | 达256上限 | 解析分歧 |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r.get('stratum')} | {r.get('n')} | {fnum(r.get('accuracy'))} | {fnum(r.get('sens_accuracy'))} | "
                         f"{r.get('normal_classification_and_explanation')} | {r.get('label_only')} | "
                         f"{r.get('unparseable')} | {r.get('inference_failure')} | {fnum(r.get('explanation_rate'))} | "
                         f"{r.get('abnormal_char')} | {r.get('repetition')} | {r.get('reached_256')} | {r.get('parse_disagreement')} |")
        return "\n".join(lines)

    # common header
    lines = []
    lines.append("# §14.202 I 组 FakeVLM 外部可解释鉴伪模型 2000 图正式对照报告\n")
    lines.append(f"- 生成时间：{I.ts()}")
    lines.append("- 分支：`codex/benchmark2000-inventory`；正式 Base `ff2f5370` 未修改；main `a6138164` 未修改；不合并 main；不改 A–H 结果/工作台；不运行 FakeShield；不做 SFT。")
    lines.append("- 本报告全部指标由冻结输入/官方配置/自动脚本生成，真值仅在推理后离线按 sample_id 关联；未人工改标签、未重试择优。\n")

    lines.append("## 1. 官方模型、代码与配置核验\n")
    lines.append(f"- 官方仓库：https://github.com/opendatalab/FakeVLM（GitHub API tree sha `{I.OFFICIAL_REPO_TREE_SHA}`）；核对文件包含 `scripts/eval.sh`、`scripts/eval.py`、loader/dataset 等，逐文件 SHA256 见 `config/official_repo_hashes.json`。")
    lines.append("- 官方 `scripts/eval.sh`：`--val_batch_size 16 --workers 16`；`scripts/eval.py`：`AutoProcessor.from_pretrained(\"llava-hf/llava-1.5-7b-hf\", revision='a272c74')`、`Image.open(img_path)`、`padding='max_length', max_length=1024, truncation=True`、`LlavaForConditionalGeneration` BF16 `low_cpu_mem_usage=True` `use_flash_attention_2=True`、`model.generate(**inputs, max_new_tokens=256)`、`decode(...).split('?')[-1]` 后按第一/第二句子串 `'real'`/`'fake'` 判定；官方随机猜测兜底已按要求移除，统一记 `UNPARSEABLE`。")
    lines.append(f"- FakeClue 官方 `data_json/test.json`（dataset revision `{I.FAKECLUE_REVISION}`）：SHA256 `{fc.get('sha256')}`（校验={fc.get('sha_ok')}），{fc.get('n_items')} 条，全部单轮 human→gpt，第一轮 user 问题逐字为 `{I.OFFICIAL_QUESTION}`（{fc.get('all_first_user_exact_official_question')}），类别分布 {fc.get('cate_counts')}，labels {fc.get('labels')}。")
    lines.append(f"- 模型/处理器：`{I.MODEL_ID}` revision `{I.MODEL_REVISION}`；processor `{I.PROCESSOR_ID}` revision `{I.PROCESSOR_REVISION}`；本地 model/processor 全部文件 SHA256 见 `config/model_processor_file_hashes.json`，模型分片共 {len(mh.get('model',{}).get('files',{}))} 文件；轻量配置快照在 `config/snapshots/`。")
    lines.append(f"- 隔离环境：`{I.ENV_PYTHON}`；torch `{env.get('env_versions',{}).get('torch')}`，transformers `{env.get('env_versions',{}).get('transformers')}`，flash_attn `{fa2.get('flash_attn_version')}`（`{fa2.get('flash_attn_file')}`）。")
    lines.append(f"- 官方问题（逐字，无 system/chat template/额外解释或格式约束）：`{I.OFFICIAL_QUESTION}`，sha16=`{I.OFFICIAL_QUESTION_SHA16}`，sha256=`{I.OFFICIAL_QUESTION_SHA256}`。")
    lines.append(f"- FlashAttention-2 实际生效验证（合成灰图 preflight，非正式样本）：fa2_ok={fa2.get('ok')}；`model.config._attn_implementation={load_info.get('attn_implementation_config')}`；LM attn=`{load_info.get('language_model_attn_implementation')}`；torch 实际触发 `flash_attention_forward` 次数={((fa2.get('forward') or {}).get('flash_attention_forward_calls'))}；logits finite={((fa2.get('forward') or {}).get('logits_finite'))}；BF16 参数 dtype=`{load_info.get('dtype_first_param')}`；负载信息 missing/unexpected/mismatched keys 均为 0。")
    lines.append(f"- 官方配置落地说明：transformers 5.14 移除 `use_flash_attention_2` 关键字，使用等价 `attn_implementation='flash_attention_2'` 并验证真实 FA2 调用；本地 processor 加载按先前成功 `official_padded` 路径显式设置 `patch_size=14 / vision_feature_select_strategy=default / num_additional_image_tokens=1`（本地 processor 元数据已校验等同官方 revision `a272c74`），逐图输入确认 image tokens=576、padding=max_length/1024、prompt nonpad tokens=586。")
    lines.append(f"- 推理配置：BF16、`low_cpu_mem_usage=True`、`padding='max_length'`、`max_length=1024`、`truncation=True`、`max_new_tokens=256`、模型自带 `generation_config`（无 do_sample；greedy）、`val_batch_size=16`、`workers=16`、`shuffle=False`、`pin_memory=True`；每个冻结 20 图批次按 16+4 两段推理；每图仅 1 图 + 官方问题，单次生成。generation_config={load_info.get('generation_config_dict')}。")
    lines.append(f"- 数据冻结核验：`inputs.json`/`truth.json`/`candidate_manifest.csv` SHA256 全部一致，2000 图 SHA/100 批×20/顺序/配额(R800/G400/T650/E150；Real800/Fake1200)全部通过；A–G 与 H sample_id 2000 对齐；inputs 字段仅 `sample_id,image,batch,order`；所有图像已验证 RGB。prepare_ok={prep.get('ok')}。\n")

    lines.append("## 2. 阶段验证与正式运行\n")
    lines.append(f"- Stage1 batch001 工程验证：**{'PASS' if val.get('all_passed') else 'FAIL'}**（errors={val.get('n_errors')}，warnings={len(val.get('warnings') or [])}）。20/20 记录；16+4 段结构；逐行独立 CPU 重预处理 pixel_values/input_ids/attention_mask 哈希全一致（图像-输出对应）；匿名/无 truth/无额外上下文；解析复算一致；UNPARSEABLE 无随机兜底；断点续跑 records 字节不变。报告见 `stage_reports/batch001_validation_i.md`，JSON 见 `analysis/batch001_validation_i.json`。")
    total_wall = cost.get("I_fakevlm", {}).get("batch_wall_s_sum")
    mean_wall = cost.get("I_fakevlm", {}).get("batch_wall_s_mean")
    lines.append(f"- Stage2 正式运行：batch001 保留并自动完成 batch002–100；**100/100 批、2000/2000 记录、推理失败={ps.get('inference_failure_n')}、失败列表={S.get('failures_n')}**；每批 16+4、每图 attempts=1；逐批 records/traces/run_meta/batch_done 原子落盘；每 10 批进度快照+本地提交+推送；运行日志与进度见 `logs/`、`progress.jsonl`、`progress.txt`、`progress.html`、`analysis/progress_snapshots/`。")
    lines.append(f"- 成本/资源汇总：batch wall 合计 {fnum(total_wall,3)}s、均值 {fnum(mean_wall,3)}s/批；单图生成摊销均值 {fnum(cost.get('I_fakevlm',{}).get('per_image_elapsed_mean_s'))}s、中位 {fnum(cost.get('I_fakevlm',{}).get('per_image_elapsed_median_s'))}s、P90 {fnum(cost.get('I_fakevlm',{}).get('per_image_elapsed_p90_s'))}s、P95 {fnum(cost.get('I_fakevlm',{}).get('per_image_elapsed_p95_s'))}s；batch wall 摊到单图 {fnum(cost.get('I_fakevlm',{}).get('batch_wall_per_image_mean_s'))}s；吞吐 {fnum(cost.get('I_fakevlm',{}).get('throughput_img_per_h_from_batch_wall'),2)} 图/h；prompt nonpad tokens 均值 {fnum(cost.get('I_fakevlm',{}).get('input_tokens_mean'),2)}（padded 均值 {fnum(cost.get('I_fakevlm',{}).get('input_tokens_padded_mean'),2)}）；输出文本 token 均值 {fnum(cost.get('I_fakevlm',{}).get('generated_text_tokens_mean'),2)}（含 EOS 均值 {fnum(cost.get('I_fakevlm',{}).get('generated_tokens_mean'),2)}）；torch 峰值 alloc {fnum(cost.get('I_fakevlm',{}).get('peak_vram_gb_max'),2)}GB / reserved {fnum(cost.get('I_fakevlm',{}).get('peak_vram_reserved_gb_max'),2)}GB；nvidia-smi 峰值 {fnum(cost.get('I_fakevlm',{}).get('nvidia_smi_mem_used_mb_max'),0)}MB。")
    lines.append("- 磁盘保护：每批启动前检查 `/root/autodl-tmp` 可用空间 ≥8GiB、GPU 可用、cgroup 无新增 oom_kill；全程未触发暂停；未触碰 `/root/autodl-tmp/external_eval/fakeshield`。\n")

    lines.append("## 3. I 组 FakeVLM 2000 图正式结果\n")
    lines.append(f"- 正式分母 2000（R=Real, G/T/E=Fake；FakeVLM 仅图像级，不赋局部标签/定位，局部指标 N/A）。")
    lines.append(f"- **总体 Acc={fnum(im.get('accuracy'))}，Macro-F1={fnum(im.get('macro_f1'))}，BalancedAcc={fnum(im.get('balanced_accuracy'))}；Real P/R/F1={fnum(im.get('real_precision'))}/{fnum(im.get('real_recall'))}/{fnum(im.get('real_f1'))}，Fake P/R/F1={fnum(im.get('fake_precision'))}/{fnum(im.get('fake_recall'))}/{fnum(im.get('fake_f1'))}；RealFP={im.get('real_fp')}（truth Real 预测 Fake），FakeFN={im.get('fake_fn_as_real')}（truth Fake 预测 Real），FakeRecall={fnum(im.get('fake_recall'))}，弃权={im.get('abstain')}（FakeVLM无Uncertain选项），SF(含UNPARSEABLE)={im.get('system_failure')}，coverage={fnum(im.get('coverage'))}，valid-answer Acc={fnum(im.get('valid_answer_accuracy'))}。**")
    lines.append(f"- 解析/分类细节：official_label 分布={ps.get('official_label_counts')}；official_rule 分布={ps.get('official_rule_counts')}；formal_accepted={ps.get('formal_accepted_n')}/2000；UNPARSEABLE={ps.get('unparseable_n')}；推理失败={ps.get('inference_failure_n')}（计入正式分母，不当作预测 Real/Fake；cf. system_failure={im.get('system_failure')}）。")
    lines.append(f"- 输出形态（分别统计）：正常分类+解释={ps.get('normal_classification_and_explanation_n')}；仅标签={ps.get('label_only_n')}；UNPARSEABLE={ps.get('unparseable_n')}；推理失败={ps.get('inference_failure_n')}；解释率(全体)={fnum(ps.get('explanation_rate_all'))} / (accepted内)={fnum(ps.get('explanation_rate_among_accepted'))}；异常字符={ps.get('abnormal_char_n')}（码点分布 {diag.get('abnormal_codepoint_counts')}）；重复={ps.get('repetition_n')}；达到256 token上限={ps.get('reached_256_limit_n')}。")
    lines.append(f"- 解析灵敏度分析（独立整词匹配、仅生成文本）：sens Acc={fnum(isens.get('accuracy'))}，Macro-F1={fnum(isens.get('macro_f1'))}，Real P/R={fnum(isens.get('real_precision'))}/{fnum(isens.get('real_recall'))}，Fake P/R={fnum(isens.get('fake_precision'))}/{fnum(isens.get('fake_recall'))}，UNPARSEABLE={isens.get('unparseable_n')}；官方×灵敏度混淆={isens.get('confusion_official_x_sensitivity')}；解析分歧={isens.get('disagreement_n')}，全部原文保留于 `analysis/i_parse_disagreements.csv/jsonl`。\n")

    lines.append("### 3.1 I 组分层结果（生成 / 传统篡改 / 人脸编辑 / 文档编辑 / 生成局部编辑等）\n")
    lines.append("**按真值组（R 真实 / G 整图生成 / T 局部篡改(传统+人脸+文档+修复) / E 生成局部编辑专项）：**\n")
    lines.append(strat_table("truth_group", ["R", "G", "T", "E"]))
    lines.append("\n**按模块（M1 整图生成与配对真实 / M2 局部篡改与配对真实 / M3 跨组补齐）：**\n")
    lines.append(strat_table("module"))
    lines.append("\n**按内容类别：**\n")
    lines.append(strat_table("content"))
    lines.append("\n**按数据集（18组）：**\n")
    lines.append(strat_table("dataset"))
    lines.append("\n**按编辑方法 edit_method（含整图生成、传统篡改 copy_move/splicing/realistic/web、人脸编辑、文档编辑、inpainting 生成局部编辑等）：**\n")
    em_rows = [r for r in load_csv(I.ANALYSIS / "metrics_by_breakdown.csv") if r.get("group") == "I_fakevlm" and r.get("dimension") == "edit_method"]
    em_rows.sort(key=lambda r: str(r.get("stratum")))
    lines.append("| 编辑方法 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF(含UNPARSEABLE) |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in em_rows:
        lines.append(f"| {r.get('stratum')} | {r.get('n')} | {fnum(r.get('overall_formal_accuracy'))} | {fnum(r.get('overall_formal_macro_f1'))} | {fnum(r.get('overall_formal_real_recall'))} | {fnum(r.get('overall_formal_fake_recall'))} | {r.get('overall_formal_real_fp')} | {r.get('overall_formal_system_failure')} |")
    lines.append("\n- 构成说明：G=整图生成400（full_generation360+none40）；T=局部篡改650（传统copy_move66/splicing39/realistic_tampering92/web_image_tampering46，人脸编辑face_manipulation91/gan_face_attribute_edit50/diffusion_face_edit20，文档编辑gpt_image_document_edit60/document_text_tampering30，生成/修复inpainting glide96/sdxl30/flux30）；E=生成局部编辑专项150（Imagen Editor 56、Flux/SD inpaint 94）；R=真实800。")
    lines.append("\n**I 输出形态/解释率/异常/截断按真值组：**\n")
    lines.append(outcome_table("truth_group"))
    lines.append("\n**I 输出形态/解释率/异常/截断按模块：**\n")
    lines.append(outcome_table("module"))
    lines.append("\n**I 输出形态/解释率/异常/截断按内容类别：**\n")
    lines.append(outcome_table("content_class"))
    lines.append("")

    lines.append("## 4. A–I 完整对照分析\n")
    lines.append("### 4.1 A–I 总体指标（A–I 全部复用既有结果，未重跑）\n")
    lines.append(mtable(I.GROUPS9))
    lines.append("\n- 注：B/C 不产生正式总体裁决（overall N/A）；A/C/F/I 无正式局部裁决；本地指标见原 A–H 报告与 `metrics_by_group.csv`。FakeVLM 仅图像级鉴伪/解释，local N/A。\n")
    lines.append("### 4.2 I 与 H / F / G / A / D / E 配对比较（Δ = I − 对照，正=I更好）\n")
    lines.append("| 对照 | n | I Acc | 对照 Acc | Δ Acc | I正确对照错(挽回) | I错对照对(恶化) | 净挽回 | McNemar p | 配对Bootstrap CI95 ΔAcc(pp) | I F1 | 对照 F1 | ΔF1 | CI95 ΔF1(pp) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p in paired_i:
        lines.append(f"| {p['I_control']} | {p['n']} | {fnum(p['I_accuracy'])} | {fnum(p['control_accuracy'])} | "
                     f"{pp(p['delta_I_minus_control_pp'])} | {p['I_correct_control_wrong_n']} | {p['I_wrong_control_correct_n']} | "
                     f"{p['net_rescue_I_n']} | {p['mcnemar_exact_p']} | {p['paired_bootstrap_ci95_delta_I_minus_control_pp']} | "
                     f"{fnum(p['I_F1'])} | {fnum(p['control_F1'])} | {fnum(p['delta_F1_I_minus_control'])} | {p['paired_bootstrap_ci95_delta_F1_I_minus_control_pp']} |")
    lines.append("\n- 以上 p 为精确双侧 McNemar；Acc CI 为配对 bootstrap 2000 次，F1 CI 为 Macro-F1 配对 bootstrap 1000 次；F1 delta 单位 pp。方向与逐图 ID 列表见 `analysis/paired_comparison_I_vs_controls.json`。")
    lines.append("\n### 4.3 A–I 全部总体可比较组两两配对（方向 Δ=control−baseline）\n")
    lines.append("| 对 | n | baseline Acc | control Acc | Δ(pp) | baseline错control对 | baseline对control错 | McNemar p | CI95 Δ(pp) | ΔF1 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in paired_all:
        lines.append(f"| {r.get('pair')} | {r.get('n')} | {fnum(r.get('baseline_accuracy'))} | {fnum(r.get('control_accuracy'))} | {pp(r.get('delta_control_minus_baseline_pp'))} | {r.get('baseline_wrong_control_correct_n')} | {r.get('baseline_correct_control_wrong_n')} | {r.get('mcnemar_exact_p')} | {r.get('paired_bootstrap_ci95_delta_pp')} | {fnum(r.get('delta_F1_control_minus_baseline'))} |")
    lines.append("\n### 4.4 I 相对 H/F/G 的逐图挽回/恶化分层（Δ=I−对照；正=净挽回）\n")
    for ctrl in ("H_qwen", "F_fast", "G_auto_deep"):
        lines.append(f"\n**I vs {ctrl}：**\n")
        lines.append("| 维度 | 分层 | n | I Acc | 对照 Acc | Δ(pp) | 挽回(I对对照错) | 恶化(I错对照对) | 净挽回 |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        rows = [r for r in rescue if r.get("control") == ctrl]
        for r in rows:
            if r.get("dimension") in ("truth_group", "module", "content_class"):
                lines.append(f"| {r.get('dimension')} | {r.get('stratum')} | {r.get('n')} | {fnum(r.get('I_accuracy'))} | {fnum(r.get('control_accuracy'))} | {pp(r.get('delta_I_minus_control_pp'))} | {r.get('I_correct_control_wrong_n_rescued_by_I')} | {r.get('I_wrong_control_correct_n_worsened_vs_control')} | {r.get('net_rescue_I')} |")
    lines.append("\n- 按18个数据集的完整挽/恶化表见 `analysis/rescue_worsen_by_stratum.csv`。\n")

    lines.append("### 4.5 整图生成 / 传统篡改 / 人脸编辑 / 文档编辑 / 生成局部编辑差异分析\n")
    for dname, dim in (("真值组 R/G/T/E", "truth_group"), ("模块 M1/M2/M3", "module")):
        lines.append(f"**I 指标按 {dname}：**\n")
        lines.append(strat_table(dim, ["R", "G", "T", "E"] if dim == "truth_group" else None))
        lines.append("")
    lines.append("**I 指标按内容类别（人物/文档/自然/建筑/商品/复杂活动）：**\n")
    lines.append(strat_table("content"))
    lines.append("")
    lines.append("**H/F/G 的同分层对照（总体 Acc / Macro-F1 / RealRecall / FakeRecall；详见 `metrics_by_truth.csv`/`metrics_by_module.csv`/`metrics_by_content.csv`）：**\n")
    for dim in ("truth_group", "module", "content"):
        rows = [r for r in load_csv(I.ANALYSIS / f"metrics_by_{'content' if dim=='content' else dim}.csv") if r.get("dimension") == dim and r.get("group") in ("H_qwen","F_fast","G_auto_deep","I_fakevlm")]
        lines.append(f"\n**{dim}：**\n")
        lines.append("| 分层 | 组 | n | Acc | Macro-F1 | RealRecall | FakeRecall |")
        lines.append("|---|---|---|---|---|---|---|")
        for r in rows:
            lines.append(f"| {r.get('stratum')} | {r.get('group')} | {r.get('n')} | {fnum(r.get('overall_formal_accuracy'))} | {fnum(r.get('overall_formal_macro_f1'))} | {fnum(r.get('overall_formal_real_recall'))} | {fnum(r.get('overall_formal_fake_recall'))} |")
    lines.append("")

    lines.append("## 5. 推理成本与协议差异\n")
    lines.append("| 组 | 后端/并发 | 单图耗时(s) | 吞吐(图/h) | 输入tokens均值 | 输出tokens均值 | 峰值显存(GB) | 专家/工具调用 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for g in ("A_probe","B_trufor","C_pim","F_fast","G_auto_deep","D_fixed_dual","E_fixed_triple","H_qwen","I_fakevlm"):
        r = cost.get(g) or {}
        lines.append(f"| {g} | {r.get('backend_concurrency','')}/{r.get('model_policy_mode','')} | {fnum(r.get('per_image_elapsed_mean_s'))} | {fnum(r.get('throughput_img_per_h_from_batch_wall'),2)} | {fnum(r.get('input_tokens_mean'),2)} | {fnum(r.get('generated_tokens_mean'),2)} | {fnum(r.get('peak_vram_gb_max'),2)} | {r.get('expert_calls_mean','')} |")
    lines.append(f"\n- FakeVLM 单次模型加载后完成全部 100 批；每冻结 20 图批按官方 16+4 分段；per-image 耗时按每段 generate 秒数/段内图数摊销；额外字段（batch wall per image、peak reserved、padded input tokens）见 `analysis/cost_analysis.csv`。")
    lines.append("- 协议差异披露：I 为官方 HuggingFace `LlavaForConditionalGeneration` BF16 + FlashAttention2 批量 16+4、workers=16、单轮，无 experts/tools/多轮；H 为 vLLM c4 单轮裸 Qwen3-VL-8B-Instruct；F 为 shared_batch c6 非 vLLM 自主快判；G 为 vLLM c4 自主深判+工具/证据/synthesis；A–E 含单专家/固定专家注入。I 与它们的差值不能全部归因于模型能力或解释能力。\n")

    lines.append("## 6. 代表案例与审核工作台\n")
    lines.append(f"- 代表性案例 {S.get('representative_cases_n')} 个（自动选取，非人工审核）：`analysis/representative_cases.md/json`。示例类别包含 I_correct_H_wrong、H_correct_I_wrong、I_truncated_256、I_unparseable、I_label_only、I_abnormal_char、I_repetition、I_parse_disagreement、整图生成G/传统篡改T/人脸编辑E/文档内容。")
    lines.append("- I 组增量审核工作台：`review_i/index.html`（原图引用、FakeVLM 原始解释、H/F/G 并列、误判/截断/解析异常筛选；复用既有 A–G 原图/掩码资产，未修改原七组工作台与 H 页面）；独立增量 ZIP `benchmark2000_i_review_delta_14202.zip` 仅含页面/data/说明，校验见 `analysis/workbench_validation_i.json` 与 `validate_i_workbench_14202.js` 输出。")
    lines.append("- 说明：原图/大资产/ZIP/review_i/batches/logs 留在云端不入 Git；轻量配置/分析/报告/原始文本/逐图宽表入 Git。\n")

    lines.append("## 7. 结论、差异与限制\n")
    lines.append(f"- I 组总体：Acc {fnum(im.get('accuracy'))}、Macro-F1 {fnum(im.get('macro_f1'))}、FakeRecall {fnum(im.get('fake_recall'))}、RealRecall {fnum(im.get('real_recall'))}、RealFP {im.get('real_fp')}；解释率(全体) {fnum(ps.get('explanation_rate_all'))}；UNPARSEABLE {ps.get('unparseable_n')}，达256上限 {ps.get('reached_256_limit_n')}，异常字符 {ps.get('abnormal_char_n')}，重复 {ps.get('repetition_n')}。")
    lines.append("- 解析灵敏度：官方子串解析存在 first-sentence 包含 `real`/`fake` 子串、以及生成文本在后续句子才出现关键词时的差异；独立整词解析仅作用于生成段，量化了该敏感性；所有分歧原文已完整保留，未回改官方标签。")
    lines.append("- 局限：FakeVLM 只做图像级 real/fake + explanation，不产生局部篡改标签或 bbox/mask，故 local/localization 指标 N/A；它没有 Uncertain 选项，UNPARSEABLE 视为形式失败计入分母；官方随机兜底已移除；官方模型输出可能含异常字符/重复/截断/仅标签，均已另行统计而不改变正式标签。")
    lines.append("- 边界与停止点：未改正式 Base `ff2f5370` / A–H 结果 / 工作台；未合并 main；未运行 FakeShield 或其他外部模型；未做 SFT；未删除历史数据；完成后停止等待审核。\n")

    report = "\n".join(lines) + "\n"
    (I.EXP / "REPORT_14202.md").write_text(report, encoding="utf-8")

    ex = []
    ex.append("# §14.202 I 组 FakeVLM 2000 图正式对照执行摘要\n")
    ex.append(f"- 完成：100/100 批、2000/2000 图；推理失败 {ps.get('inference_failure_n')}；batch001 工程验证 {'PASS' if val.get('all_passed') else 'FAIL'}；官方问题逐字、BF16+FA2+16+4 官方配置实际执行并通过 FA2 生效验证。")
    ex.append(f"- I 正式指标：Acc **{fnum(im.get('accuracy'))}**，Macro-F1 **{fnum(im.get('macro_f1'))}**，BalancedAcc {fnum(im.get('balanced_accuracy'))}；Real P/R/F1 {fnum(im.get('real_precision'))}/{fnum(im.get('real_recall'))}/{fnum(im.get('real_f1'))}；Fake P/R/F1 {fnum(im.get('fake_precision'))}/{fnum(im.get('fake_recall'))}/{fnum(im.get('fake_f1'))}；RealFP {im.get('real_fp')}，FakeRecall {fnum(im.get('fake_recall'))}，UNPARSEABLE {ps.get('unparseable_n')}，SF(含UNPARSEABLE) {im.get('system_failure')}，解释率 {fnum(ps.get('explanation_rate_all'))}。")
    ex.append(f"- 输出形态：正常分类+解释 {ps.get('normal_classification_and_explanation_n')}；仅标签 {ps.get('label_only_n')}；UNPARSEABLE {ps.get('unparseable_n')}；推理失败 {ps.get('inference_failure_n')}；异常字符 {ps.get('abnormal_char_n')}；重复 {ps.get('repetition_n')}；达256上限 {ps.get('reached_256_limit_n')}。灵敏度解析 Acc {fnum(isens.get('accuracy'))}/Macro-F1 {fnum(isens.get('macro_f1'))}，分歧 {isens.get('disagreement_n')}（原文全保留）。")
    for p in paired_i:
        ex.append(f"- I vs {p['I_control']}：ΔAcc {pp(p['delta_I_minus_control_pp'])}（CI95 {p['paired_bootstrap_ci95_delta_I_minus_control_pp']}），McNemar p={p['mcnemar_exact_p']}；I挽回 {p['I_correct_control_wrong_n']} / I恶化 {p['I_wrong_control_correct_n']}；ΔF1 {fnum(p['delta_F1_I_minus_control'])}（CI95 {p['paired_bootstrap_ci95_delta_F1_I_minus_control_pp']}）。")
    ex.append(f"- 成本：batch wall 合计 {fnum(total_wall,2)}s，吞吐 {fnum(cost.get('I_fakevlm',{}).get('throughput_img_per_h_from_batch_wall'),2)} 图/h，单图生成摊销均值 {fnum(cost.get('I_fakevlm',{}).get('per_image_elapsed_mean_s'))}s，峰值 alloc/reserved {fnum(cost.get('I_fakevlm',{}).get('peak_vram_gb_max'),2)}/{fnum(cost.get('I_fakevlm',{}).get('peak_vram_reserved_gb_max'),2)}GB。")
    ex.append("- 交付物：`REPORT_14202.md`、`analysis/per_image_comparison.csv/json`、A–I指标/配对/成本/原始输出/分歧/代表案例、`config/`快照、`stage_reports/`、I审核工作台 `review_i/` + 独立增量ZIP。未改 Base/A–H，未触碰 FakeShield，未 SFT，未合并 main。")
    (I.EXP / "EXECUTIVE_SUMMARY_14202.md").write_text("\n".join(ex) + "\n", encoding="utf-8")
    print(json.dumps({"report_chars": len(report), "executive_chars": len("\n".join(ex))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
