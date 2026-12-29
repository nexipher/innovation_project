#!/usr/bin/env python3
"""§14.201 generate REPORT_14201.md and EXECUTIVE_SUMMARY_14201.md from H eight-group analysis."""
from __future__ import annotations
import collections, csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H

OUT = H.ANALYSIS


def jload(p, default=None):
    p = Path(p)
    if not p.exists(): return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_csv(p):
    p = Path(p)
    if not p.exists(): return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fmt(v, nd=4):
    if v is None or v == "": return "—"
    if isinstance(v, bool): return "是" if v else "否"
    if isinstance(v, float): return f"{v:.{nd}f}"
    try:
        f = float(v)
        if str(v).strip() != "" and ("." in str(v) or "e" in str(v).lower()):
            return f"{f:.{nd}f}"
    except Exception:
        pass
    return str(v)


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") if x is not None else "—" for x in r) + " |")
    return "\n".join(out)


def main():
    s = jload(H.EXP / "summary.json") or jload(OUT / "summary.json")
    if not s:
        raise SystemExit("summary.json missing; run analyze_benchmark2000_h_14201.py first")
    groups = H.GROUPS8
    mb = s["metrics_by_group"]
    h_of = mb["H_qwen"]["overall_formal"]; h_or = mb["H_qwen"]["overall_raw"]
    h_lf = mb["H_qwen"]["local_formal"]; h_lr = mb["H_qwen"]["local_raw"]; h_j = mb["H_qwen"]["joint"]
    parse = s["H_parse_summary"]
    paired = s["paired_comparisons"]
    cost = {r["group"]: r for r in s["cost_rows"]}
    mg = {r["group"]: r for r in load_csv(OUT / "metrics_by_group.csv")}
    ds_rows = load_csv(OUT / "metrics_by_dataset.csv")
    content_rows = load_csv(OUT / "metrics_by_content.csv")
    truth_rows = load_csv(OUT / "metrics_by_truth.csv")
    module_rows = load_csv(OUT / "metrics_by_module.csv")
    brk_rows = load_csv(OUT / "metrics_by_breakdown.csv")
    cases = (jload(OUT / "representative_cases.json") or {}).get("cases", [])
    raw_outputs = load_csv(OUT / "h_raw_outputs.csv")
    # helpers
    def pget(ctrl, dim):
        return next((p for p in paired if p["control"] == ctrl and p["dimension"] == dim), None)
    def p_text(p):
        if not p: return "无数据"
        return (f"{p['control']}: H={fmt(p['H_accuracy'])} → 对照={fmt(p['control_accuracy'])} "
                f"Δ(对照−H)={p['delta_control_minus_H_pp']}pp；H错对照对={p['H_wrong_control_correct_n']}，"
                f"H对对照错={p['H_correct_control_wrong_n']}，净挽回={p['net_rescue_n']}；"
                f"弃权{p['H_abstain_n']}→{p['control_abstain_n']}，SF {p['H_system_failure_n']}→{p['control_system_failure_n']}；"
                f"McNemar p={p['mcnemar_exact_p']}，95%CI={p['paired_bootstrap_ci95_delta_pp']}；"
                f"F1 H={fmt(p['H_F1'])}→对照={fmt(p['control_F1'])} ΔF1={p['delta_F1_control_minus_H']} CI={p['paired_bootstrap_ci95_delta_F1_pp']}")
    # stratified helpers
    def strata(rows, g, field="overall_formal_accuracy"):
        out = []
        for r in rows:
            if r.get("group") == g and r.get("stratum") not in (None, ""):
                v = r.get(field)
                if v not in (None, ""):
                    out.append((r["stratum"], float(v)))
        out.sort(key=lambda x: -x[1])
        return out
    def best_worst(rows, g, field):
        xs = strata(rows, g, field)
        return (xs[0], xs[-1]) if xs else (None, None)
    def delta_by_stratum(rows, control, field_h="overall_formal_accuracy", field_c="overall_formal_accuracy"):
        hmap = {r["stratum"]: r for r in rows if r.get("group") == "H_qwen" and r.get("stratum") not in (None, "")}
        cmap = {r["stratum"]: r for r in rows if r.get("group") == control and r.get("stratum") not in (None, "")}
        out = []
        for k in set(hmap) & set(cmap):
            hv, cv = hmap[k].get(field_h), cmap[k].get(field_c)
            if hv not in (None, "") and cv not in (None, ""):
                out.append((k, (float(cv) - float(hv)) * 100.0, float(hv), float(cv)))
        out.sort(key=lambda x: -x[1])
        return out
    # report
    lines = []
    lines.append("# §14.201 benchmark2000 H 组裸 Qwen3-VL-8B-Instruct 单轮对照评测报告（八组统一分析）\n")
    lines.append(f"- 生成时间：{s['generated_at']}")
    lines.append("- 数据：冻结 `dataset/benchmark2000_v1/` 正式2000张（100批×20；R800/G400/T650/E150；候补200排除）；H与A–G按sample_id对齐；A–G复用既有正式结果，未重跑。")
    lines.append(f"- 起点/基线：分支 `{s['config']['branch']}`，H评测起始提交 `aa168494`（运行时 `{H.BASE_RUNTIME_COMMIT}` 未改，Base未改，main未合并）；外部 `external_eval/` 未触碰。")
    lines.append(f"- H模型/配置：`{H.MODEL_ID}` revision `{H.MODEL_REVISION}`，Base无LoRA，BF16 greedy、seed=0、Thinking关闭，vLLM 0.35.0 `{H.VLLM_BIN}`，concurrency=4、Prefix Cache、batch-invariant、max_model_len=65536、max_new_tokens=2048；原图处理/聊天模板与G一致（模板sha16 `3636d0f0bd6bef02`，具体见config快照）。")
    lines.append(f"- H固定提示版本 `{H.PROMPT_VERSION}`，sha256 `{H.PROMPT_SHA256}`（原文 `config/prompt.txt`），全程未改；单轮直接问答：仅1张原图+固定任务，无系统提示/历史/专家/工具/证据/LAST CHECK/纠正/synthesis；每图一次生成，不做纠错重试。")
    lines.append(f"- H解析/formal协议（预先冻结于 `config/protocol_h.json`）：允许剥离外围空白和单层代码围栏；严格JSON对象、三字段类型/标签校验；不从report猜标签；不改写标签；标签冲突规则=`local==Tampered 且 verdict!=Fake`；formal SYSTEM_FAILURE=推理失败/截断/格式失败/缺字段或非法字段/标签冲突；raw保留可解析合法字段值；逐字段可解析率与有效覆盖率另报；定位指标N/A（不要求bbox/热图/坐标/mask）。\n")

    lines.append("## 1. H 组总体结果（2000分母；raw与formal并排）\n")
    hdr = ["口径", "Acc", "Macro-F1", "Balanced Acc", "Real P/R/F1", "Fake P/R/F1", "Real TP/FP", "Fake TP/FN", "Uncertain", "SYSTEM_FAILURE", "Coverage", "valid-answer Acc"]
    rows = []
    for name, m in (("formal", h_of), ("raw", h_or)):
        rows.append([name, fmt(m.get("accuracy")), fmt(m.get("macro_f1")), fmt(m.get("balanced_accuracy")),
                     f"{fmt(m.get('real_precision'))}/{fmt(m.get('real_recall'))}/{fmt(m.get('real_f1'))}",
                     f"{fmt(m.get('fake_precision'))}/{fmt(m.get('fake_recall'))}/{fmt(m.get('fake_f1'))}",
                     f"{m.get('real_tp')}/{m.get('real_fp')}", f"{m.get('fake_tp')}/{m.get('fake_fn_as_real')}",
                     m.get("abstain"), m.get("system_failure"), fmt(m.get("coverage")), fmt(m.get("valid_answer_accuracy"))])
    lines.append(md_table(hdr, rows))
    cf = h_of["confusion"]
    lines.append(f"\nH formal混淆矩阵：truth Real → pred Real/Fake/Uncertain/SF = {cf['truth_real']['pred_real']}/{cf['truth_real']['pred_fake']}/{cf['truth_real']['pred_uncertain']}/{cf['truth_real']['pred_system_failure']}；truth Fake → Real/Fake/Uncertain/SF = {cf['truth_fake']['pred_real']}/{cf['truth_fake']['pred_fake']}/{cf['truth_fake']['pred_uncertain']}/{cf['truth_fake']['pred_system_failure']}。")
    lines.append(f"- H解析状态：{parse['parse_status_counts']}；失败类型：{parse['failure_type_counts']}；字段可解析率 verdict/local/report={parse['field_parseable_rate']}；有效覆盖率(accepted/2000)={parse['accepted_rate_coverage']}；标签冲突={parse['label_conflict_n']}；截断={parse['truncated_n']}；推理失败={parse['inference_failure_n']}。")
    lines.append(f"- 与A–G不同，H没有工具/证据ID/坐标要求，缺失bbox/坐标不计错；定位指标N/A。\n")

    lines.append("## 2. H 组局部结果\n")
    lines.append(md_table(["口径", "TP/FP/FN/TN", "Precision", "Recall", "F1", "局部弃权", "局部SF", "局部Accuracy", "FN(显式/弃权/SF)"],
                          [["formal", f"{h_lf.get('tp')}/{h_lf.get('fp')}/{h_lf.get('fn')}/{h_lf.get('tn')}",
                            fmt(h_lf.get("precision")), fmt(h_lf.get("recall")), fmt(h_lf.get("f1")),
                            h_lf.get("abstain"), h_lf.get("system_failure"), fmt(h_lf.get("accuracy")),
                            f"{h_lf.get('fn_explicit_not_tampered')}/{h_lf.get('fn_uncertain')}/{h_lf.get('fn_system_failure')}"],
                           ["raw", f"{h_lr.get('tp')}/{h_lr.get('fp')}/{h_lr.get('fn')}/{h_lr.get('tn')}",
                            fmt(h_lr.get("precision")), fmt(h_lr.get("recall")), fmt(h_lr.get("f1")),
                            "—", "—", fmt(h_lr.get("accuracy")),
                            f"{h_lr.get('fn_explicit_not_tampered')}/{h_lr.get('fn_uncertain')}/{h_lr.get('fn_system_failure')}"]]))
    lines.append(f"\n- 总体与局部同时正确率：{h_j.get('both_correct')}/2000 = {fmt(h_j.get('both_correct_rate'))}；总体对局部错/弃权={h_j.get('overall_correct_local_wrong_or_abstain')}，总体错/弃权局部对={h_j.get('overall_wrong_or_abstain_local_correct')}，总体对局部错(显式错误)={h_j.get('overall_correct_local_wrong')}，总体错局部对={h_j.get('overall_wrong_local_correct')}。")
    lines.append(f"- 标签冲突（local=Tampered且verdict!=Fake）共 {parse['label_conflict_n']} 条，原文见 `analysis/h_conflicts.json`；全部按formal协议记SYSTEM_FAILURE，原始字段保留。\n")

    lines.append("## 3. 分层分析\n")
    for title, rows_src, field in (("模块 (H formal overall Acc / local F1)", module_rows, "overall_formal_accuracy"),
                                   ("真值组 R/G/T/E (H formal overall Acc / local F1)", [r for r in truth_rows if r.get("dimension") == "truth_group"], "overall_formal_accuracy")):
        xs = strata(rows_src, "H_qwen", field)
        lmap = {r["stratum"]: r.get("local_formal_f1") for r in rows_src if r.get("group") == "H_qwen"}
        lines.append(f"### {title}\n" + md_table(["stratum", "H overall Acc", "H local F1"], [[k, fmt(v), fmt(lmap.get(k))] for k, v in xs]) + "\n")
    lines.append("### 18数据集（H vs F/G overall Acc；H vs B/D/E/G local F1）\n")
    hdr = ["dataset", "n", "H Acc", "F Acc", "G Acc", "D Acc", "E Acc", "H local F1", "B local F1", "G local F1", "D local F1", "E local F1"]
    rows = []
    ds_names = sorted({r["stratum"] for r in ds_rows if r.get("stratum") not in (None, "")})
    def getv(src, g, st, field):
        for r in src:
            if r.get("group") == g and r.get("stratum") == st:
                return r.get(field)
        return None
    for ds in ds_names:
        rows.append([ds, getv(ds_rows, "H_qwen", ds, "n"),
                     fmt(getv(ds_rows, "H_qwen", ds, "overall_formal_accuracy")),
                     fmt(getv(ds_rows, "F_fast", ds, "overall_formal_accuracy")),
                     fmt(getv(ds_rows, "G_auto_deep", ds, "overall_formal_accuracy")),
                     fmt(getv(ds_rows, "D_fixed_dual", ds, "overall_formal_accuracy")),
                     fmt(getv(ds_rows, "E_fixed_triple", ds, "overall_formal_accuracy")),
                     fmt(getv(ds_rows, "H_qwen", ds, "local_formal_f1")),
                     fmt(getv(ds_rows, "B_trufor", ds, "local_formal_f1")),
                     fmt(getv(ds_rows, "G_auto_deep", ds, "local_formal_f1")),
                     fmt(getv(ds_rows, "D_fixed_dual", ds, "local_formal_f1")),
                     fmt(getv(ds_rows, "E_fixed_triple", ds, "local_formal_f1"))])
    lines.append(md_table(hdr, rows))
    lines.append("\n### 六种视觉内容（H vs F/G overall Acc；local F1）\n")
    rows = []
    for st in sorted({r["stratum"] for r in content_rows if r.get("stratum") not in (None, "")}):
        rows.append([st, getv(content_rows, "H_qwen", st, "n"),
                     fmt(getv(content_rows, "H_qwen", st, "overall_formal_accuracy")),
                     fmt(getv(content_rows, "F_fast", st, "overall_formal_accuracy")),
                     fmt(getv(content_rows, "G_auto_deep", st, "overall_formal_accuracy")),
                     fmt(getv(content_rows, "H_qwen", st, "local_formal_f1")),
                     fmt(getv(content_rows, "G_auto_deep", st, "local_formal_f1"))])
    lines.append(md_table(["content", "n", "H Acc", "F Acc", "G Acc", "H local F1", "G local F1"], rows))
    lines.append("\n### 年代/编辑方式/生成器/掩码面积/历史未见（H关键指标，完整八组见 metrics_by_breakdown.csv）\n")
    rows = []
    for dim in ("era_bin", "edit_method", "generator", "mask_area_bin", "history_seen_unseen"):
        for r in brk_rows:
            if r.get("group") == "H_qwen" and r.get("dimension") == dim and r.get("stratum") not in (None, ""):
                rows.append([dim, r["stratum"], r.get("n"), fmt(r.get("overall_formal_accuracy")),
                             fmt(r.get("overall_formal_macro_f1")), fmt(r.get("local_formal_f1")),
                             r.get("overall_formal_abstain"), r.get("overall_formal_system_failure")])
    lines.append(md_table(["dim", "stratum", "n", "H overall Acc", "H MacroF1", "H local F1", "H overall abstain", "H overall SF"], rows))
    lines.append("")

    lines.append("## 4. 配对比较（统一方向：baseline=H，control∈对照；Δ=control−H，正=对照更好）\n")
    lines.append("### 总体（H vs A/F/G/D/E）\n")
    hdr = ["对照", "n", "H Acc", "对照 Acc", "Δpp", "H错对照对", "H对对照错", "净挽回", "弃权H→对照", "SF H→对照", "McNemar p", "paired bootstrap 95%CI(Δpp)", "F1 H→对照 (ΔF1, CI)"]
    rows = []
    for c in ("A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        p = pget(c, "overall")
        if p:
            rows.append([c, p["n"], fmt(p["H_accuracy"]), fmt(p["control_accuracy"]), p["delta_control_minus_H_pp"],
                         p["H_wrong_control_correct_n"], p["H_correct_control_wrong_n"], p["net_rescue_n"],
                         f"{p['H_abstain_n']}→{p['control_abstain_n']}", f"{p['H_system_failure_n']}→{p['control_system_failure_n']}",
                         p["mcnemar_exact_p"], str(p["paired_bootstrap_ci95_delta_pp"]),
                         f"{fmt(p['H_F1'])}→{fmt(p['control_F1'])} ({p['delta_F1_control_minus_H']}, {p['paired_bootstrap_ci95_delta_F1_pp']})"])
    lines.append(md_table(hdr, rows))
    lines.append("\n### 局部（H vs B/G/D/E）\n")
    rows = []
    for c in ("B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        p = pget(c, "local")
        if p:
            rows.append([c, p["n"], fmt(p["H_accuracy"]), fmt(p["control_accuracy"]), p["delta_control_minus_H_pp"],
                         p["H_wrong_control_correct_n"], p["H_correct_control_wrong_n"], p["net_rescue_n"],
                         f"{p['H_abstain_n']}→{p['control_abstain_n']}", f"{p['H_system_failure_n']}→{p['control_system_failure_n']}",
                         p["mcnemar_exact_p"], str(p["paired_bootstrap_ci95_delta_pp"]),
                         f"{fmt(p['H_F1'])}→{fmt(p['control_F1'])} ({p['delta_F1_control_minus_H']}, {p['paired_bootstrap_ci95_delta_F1_pp']})"])
    lines.append(md_table(hdr, rows))
    lines.append("\n- 统计方向与定义：`H_wrong_control_correct_n` = H错/弃权/SF而对照正确（对照挽回），`H_correct_control_wrong_n` = H正确而对照错/弃权/SF（对照引入错误）；净挽回=对照正确数−H正确数；McNemar为配对准确率精确双侧检验；bootstrap为配对1000/2000次重采样95%CI；raw对照值见paired_comparison.csv。}\n")

    lines.append("## 5. 成本与协议差异\n")
    hdr = ["组", "后端/模式", "单图均值s", "单图中位/P90/P95 s", "batch wall均值s", "吞吐图/h", "token in/out均值", "峰值显存GB", "专家调用均值", "真实LLM轮次均值", "synthesis均值s"]
    rows = []
    for g in ("A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"):
        c = cost.get(g) or {}
        if not c: continue
        rows.append([g, f"{c.get('backend_concurrency')}/{c.get('model_policy_mode')}",
                     fmt(c.get("per_image_elapsed_mean_s"), 3),
                     f"{fmt(c.get('per_image_elapsed_median_s'),3)}/{fmt(c.get('per_image_elapsed_p90_s'),3)}/{fmt(c.get('per_image_elapsed_p95_s'),3)}",
                     fmt(c.get("batch_wall_s_mean"), 2), fmt(c.get("throughput_img_per_h_from_batch_wall"), 2),
                     f"{fmt(c.get('input_tokens_mean'),1)}/{fmt(c.get('generated_tokens_mean'),1)}",
                     fmt(c.get("peak_vram_gb_max"), 2), fmt(c.get("expert_calls_mean"), 2),
                     fmt(c.get("real_mllm_turns_mean_after_fixed"), 2), fmt(c.get("synthesis_elapsed_mean_s"), 3)])
    lines.append(md_table(hdr, rows))
    lines.append("\n- 协议/成本不可完全归因说明：H为单轮纯问答（无system/history/tools/evidence/LAST CHECK/correction/synthesis）；G为vLLM c4多轮自主深判（system prompt+工具+证据+校验+synthesis）；F为shared_batch c6（非vLLM后端）自主快判；D/E为固定专家注入深判。H vs F/G/D/E 的差异包含任务、提示、轮次、工具/证据策略与后端差异，不能将全部差值直接归因给专家证据。H与G均使用vLLM 0.35.0 c4 Prefix Cache+batch-invariant，但任务/提示/轮次不同。\n")

    lines.append("## 6. 重点研究问题回答（基于本次2000自动统计，非人工审核）\n")
    # compute helper numbers
    h_acc = h_of.get("accuracy"); h_f1 = h_of.get("f1") or h_lf.get("f1")
    p_f = pget("F_fast", "overall"); p_g = pget("G_auto_deep", "overall"); p_d = pget("D_fixed_dual", "overall"); p_e = pget("E_fixed_triple", "overall")
    pl_f = pget("F_fast", "local") if False else None
    pl_g = pget("G_auto_deep", "local"); pl_d = pget("D_fixed_dual", "local"); pl_e = pget("E_fixed_triple", "local"); pl_b = pget("B_trufor", "local")
    hb_mod = best_worst(module_rows, "H_qwen", "overall_formal_accuracy")
    hb_ds = best_worst(ds_rows, "H_qwen", "overall_formal_accuracy")
    hb_ct = best_worst(content_rows, "H_qwen", "overall_formal_accuracy")
    # truth groups H vs F/G
    tg = {}
    for g in ("H_qwen", "F_fast", "G_auto_deep", "B_trufor", "D_fixed_dual", "E_fixed_triple"):
        tg[g] = {r["stratum"]: r for r in truth_rows if r.get("group") == g and r.get("dimension") == "truth_group"}
    lines.append(f"1. **裸Qwen是否具备真假识别能力**：具备有限能力但明显不均衡。H formal总体Acc={fmt(h_of.get('accuracy'))}、Macro-F1={fmt(h_of.get('macro_f1'))}、BalancedAcc={fmt(h_of.get('balanced_accuracy'))}；Real P/R/F1={fmt(h_of.get('real_precision'))}/{fmt(h_of.get('real_recall'))}/{fmt(h_of.get('real_f1'))}，Fake P/R/F1={fmt(h_of.get('fake_precision'))}/{fmt(h_of.get('fake_recall'))}/{fmt(h_of.get('fake_f1'))}；Uncertain={h_of.get('abstain')}、SF={h_of.get('system_failure')}、valid-answer Acc={fmt(h_of.get('valid_answer_accuracy'))}。局部TP/FP/FN/TN={h_lf.get('tp')}/{h_lf.get('fp')}/{h_lf.get('fn')}/{h_lf.get('tn')}，局部F1={fmt(h_lf.get('f1'))}、Recall={fmt(h_lf.get('recall'))}，局部弃权={h_lf.get('abstain')}。可见裸模型对真实类偏保守，对局部篡改识别较弱；定位N/A。")
    lines.append(f"2. **F/G相对裸模型提升多少**：总体——{'；'.join([p_text(p_f), p_text(p_g), p_text(p_d), p_text(p_e)])}。局部——{'；'.join([p_text(pl_b), p_text(pl_g), p_text(pl_d), p_text(pl_e)])}。总体与局部方向、显著性及弃权/SF变化均已列出，净收益并非单一数字可概括。")
    top_f_gain = delta_by_stratum(ds_rows, "F_fast", "overall_formal_accuracy", "overall_formal_accuracy")[:3]
    top_f_loss = sorted(delta_by_stratum(ds_rows, "F_fast", "overall_formal_accuracy", "overall_formal_accuracy"), key=lambda x: x[1])[:3]
    top_g_gain = delta_by_stratum(ds_rows, "G_auto_deep", "overall_formal_accuracy", "overall_formal_accuracy")[:3]
    top_g_loss = sorted(delta_by_stratum(ds_rows, "G_auto_deep", "overall_formal_accuracy", "overall_formal_accuracy"), key=lambda x: x[1])[:3]
    def fmtd(xs): return "；".join(f"{k}: H={fmt(h)}→对照={fmt(c)} (Δ={d:+.1f}pp)" for k, d, h, c in xs) or "无"
    # local domain F1 gains/losses per control
    def local_delta(ctrl):
        out = []
        for k, _, _, _ in delta_by_stratum(ds_rows, ctrl, "local_formal_f1", "local_formal_f1"):
            out.append((k, (float(getv(ds_rows, ctrl, k, "local_formal_f1")) - float(getv(ds_rows, "H_qwen", k, "local_formal_f1"))) * 100.0,
                        float(getv(ds_rows, "H_qwen", k, "local_formal_f1")), float(getv(ds_rows, ctrl, k, "local_formal_f1"))))
        out.sort(key=lambda x: -x[1])
        return out
    def fmtd_l(xs): return "；".join(f"{k}: H={fmt(h)}→对照={fmt(c)} (ΔF1={d:+.1f}pp)" for k, d, h, c in xs) or "无"
    ld = {c: local_delta(c) for c in ("B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple")}
    lines.append(f"3. **总体与局部检测在哪些领域获益/受损**：F−H总体Top增益数据集：{fmtd(top_f_gain)}；Top退化：{fmtd(top_f_loss)}。G−H总体Top增益：{fmtd(top_g_gain)}；Top退化：{fmtd(top_g_loss)}。局部F1按数据集——B−H Top增益：{fmtd_l(ld['B_trufor'][:3])}；Top退化：{fmtd_l(ld['B_trufor'][-3:])}。G−H Top增益：{fmtd_l(ld['G_auto_deep'][:3])}；Top退化：{fmtd_l(ld['G_auto_deep'][-3:])}。D−H Top增益：{fmtd_l(ld['D_fixed_dual'][:3])}；Top退化：{fmtd_l(ld['D_fixed_dual'][-3:])}。E−H Top增益：{fmtd_l(ld['E_fixed_triple'][:3])}；Top退化：{fmtd_l(ld['E_fixed_triple'][-3:])}。H最佳/最差数据集={hb_ds[0]} / {hb_ds[1]}；内容域最佳/最差={hb_ct[0]} / {hb_ct[1]}；模块={hb_mod[0]} / {hb_mod[1]}。完整数据集/内容/模块/真值组八组表见第3节CSV。")
    def tgcell(g, key, field="overall_formal_accuracy"):
        return fmt((tg.get(g, {}).get(key) or {}).get(field))
    lines.append(f"4. **高质量生成 vs 隐性局部编辑**：按真值组H/F/G formal overall Acc：R H={tgcell('H_qwen','R')} vs F={tgcell('F_fast','R')} vs G={tgcell('G_auto_deep','R')}；G(整图生成) H={tgcell('H_qwen','G')} vs F={tgcell('F_fast','G')} vs G={tgcell('G_auto_deep','G')}；T(局部篡改) H={tgcell('H_qwen','T')} vs F={tgcell('F_fast','T')} vs G={tgcell('G_auto_deep','T')}；E H={tgcell('H_qwen','E')} vs F={tgcell('F_fast','E')} vs G={tgcell('G_auto_deep','E')}。局部F1（真值组T/E表中local_formal_f1）：H/T={fmt((tg.get('H_qwen',{}).get('T') or {}).get('local_formal_f1'))} vs G/T={fmt((tg.get('G_auto_deep',{}).get('T') or {}).get('local_formal_f1'))}；H/E={fmt((tg.get('H_qwen',{}).get('E') or {}).get('local_formal_f1'))} vs G/E={fmt((tg.get('G_auto_deep',{}).get('E') or {}).get('local_formal_f1'))}。需注意H与F/G任务/协议不同；高生成/隐性编辑的分层差异应结合第3节全表与案例。")
    n_hf = (p_f or {}).get("H_correct_control_wrong_n"); n_hg = (p_g or {}).get("H_correct_control_wrong_n"); n_hd = (p_d or {}).get("H_correct_control_wrong_n")
    lines.append(f"5. **哪些情况下裸模型正确而Agent错误**：Overall H正确而对照错误/弃权/SF：F={n_hf}、G={n_hg}、D={n_hd}；局部H正确而对照错误：B={ (pl_b or {}).get('H_correct_control_wrong_n') }、G={ (pl_g or {}).get('H_correct_control_wrong_n') }、D={ (pl_d or {}).get('H_correct_control_wrong_n') }、E={ (pl_e or {}).get('H_correct_control_wrong_n') }。代表案例自动选取（`representative_cases.json/md`）含H_correct_F/G_wrong_overall、H_correct_G/E_wrong_local等；模式来自数据集/真值组/案例文本，自动统计不等同人工审核。")
    lines.append(f"6. **专家加入是否减少视觉幻觉**：不能简单断言。H单轮纯视觉输出虽无工具/证据，但存在Uncertain={h_of.get('abstain')}、格式/SF={h_of.get('system_failure')}及Fake漏检；F/G/D/E通过专家/校验降低部分总体与局部错误（见配对表挽回数），同时G/D/E仍存在强证据未采纳、弱证据过度采纳及合法SYSTEM_FAILURE（既有七组结果：G SF37/D SF45/E SF128；H SF={h_of.get('system_failure')}），且出现H正确Agent错误案例。自动指标表明专家提升存在领域/任务异质性，不能称全面消除视觉幻觉；无人工标注幻觉率。")
    lines.append(f"7. **深判成本增加是否有对应检测价值**：成本上H单图均值={fmt(cost.get('H_qwen',{}).get('per_image_elapsed_mean_s'),3)}s、batch吞吐={fmt(cost.get('H_qwen',{}).get('throughput_img_per_h_from_batch_wall'),1)}图/h、tokens in/out均值={fmt(cost.get('H_qwen',{}).get('input_tokens_mean'),1)}/{fmt(cost.get('H_qwen',{}).get('generated_tokens_mean'),1)}；G单图均值={fmt(cost.get('G_auto_deep',{}).get('per_image_elapsed_mean_s'),3)}s、吞吐={fmt(cost.get('G_auto_deep',{}).get('throughput_img_per_h_from_batch_wall'),1)}图/h、tokens={fmt(cost.get('G_auto_deep',{}).get('input_tokens_mean'),1)}/{fmt(cost.get('G_auto_deep',{}).get('generated_tokens_mean'),1)}；D/E/F见成本表。检测价值：G−H总体Δ={ (p_g or {}).get('delta_control_minus_H_pp') }pp(p={(p_g or {}).get('mcnemar_exact_p')})、局部Δ={ (pl_g or {}).get('delta_control_minus_H_pp') }pp(p={(pl_g or {}).get('mcnemar_exact_p')})；D−H总体Δ={ (p_d or {}).get('delta_control_minus_H_pp') }pp、E−H={ (p_e or {}).get('delta_control_minus_H_pp') }pp。深判成本高，收益依总体且尤其局部配对显著性与F1差判断，不是全局必然提升。")
    lines.append(f"8. **哪些能力仍受专家或MLLM本身限制**：H局部F1={fmt(h_lf.get('f1'))}、Recall={fmt(h_lf.get('recall'))}、总体Uncertain/SF={h_of.get('abstain')}/{h_of.get('system_failure')}；专家单BASELINE：B局部F1={fmt(mb['B_trufor']['local_formal']['f1'])}、G局部F1={fmt(mb['G_auto_deep']['local_formal']['f1'])}、D={fmt(mb['D_fixed_dual']['local_formal']['f1'])}、E={fmt(mb['E_fixed_triple']['local_formal']['f1'])}；B/G/D/E局部精度/召回与合法SF见统一表，定位能力A–G已有表而H为N/A。结论：裸MLLM局部检测与定位能力明显受限；专家系统在部分域挽回总体/局部错误，但MLLM证据采纳/校验失败（E SF128、G/D SF等）与专家本身能力仍共同限制上限。\n")

    lines.append("## 7. 代表性案例与原始输出\n")
    lines.append(f"- 自动选取 {len(cases)} 个代表案例（类别：{collections.Counter(c['category'] for c in cases)}），详细内容见 `analysis/representative_cases.md/json`；每条包含真值、H原报告/原输出、七组结论、专家分数/调用/报告；原图/掩码/专家maps可经H审核对照页复用原七组工作台资产查看。")
    lines.append(f"- 原始模型输出全量保存：`analysis/h_raw_outputs.jsonl` 与 `h_raw_outputs.csv`（{len(raw_outputs)}条）；每条记录原始文本、解析值、formal/raw标签、失败类型、tokens/耗时，逐图trace在 `batches/batchNNN/traces/<sample_id>.json`，配置/提示/协议在 `config/`。\n")
    lines.append("## 8. 复现约定、边界与已知事项\n")
    lines.append("- 指标定义沿用 §14.199.8修正口径：正式分母2000；Uncertain与SYSTEM_FAILURE留在分母和truth类召回；F1由未舍入P/R计算；valid-answer Acc另报；局部FN=edited−TP拆显式/弃权/SF。")
    lines.append("- H raw口径：解析JSON对象中的合法verdict/local字段即使存在标签冲突或截断也保留于raw_overall/raw_local（否则None计入raw SF），详见 `config/protocol_h.json` 与 `H_parse_summary`。")
    lines.append("- H定位指标N/A；不因无bbox/热图/坐标/证据ID扣分或判错。")
    lines.append("- H与F/G/D/E差异含任务/提示/轮次/后端差异；F使用shared_batch c6非vLLM，H/G均vLLM c4但H单轮无工具无synthesis；不可将全部差异归因给专家证据。")
    lines.append("- 自动分析/规则归因与人工审核分开标明；本轮无人工逐案标注。")
    lines.append("- 数据披露保留：GenImage47历史旧test严格隔离来源；AIForge模板风险；候补200未计入；未按模型结果换样；未改Base、未合并main、未SFT、未运行外部模型、未触碰external_eval。")
    lines.append("- 已知遗留：PIM缓存命中遥测KI-14199-7-01（H无专家调用不涉及）；E固定三专家合法SYSTEM_FAILURE128；G/D强证据未采纳/弱证据过度采纳/视觉冲突等既有七组局限见KNOWN_ISSUES.md/SECTION§14.200.8。")
    (H.EXP / "REPORT_14201.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # executive summary
    ex = []
    ex.append("# §14.201 H组裸Qwen3-VL 2000图对照执行摘要\n")
    ex.append(f"- 时间：{s['generated_at']}；数据：冻结2000（100批×20，R800/G400/T650/E150）；H为单轮直接问答，仅原图+固定提示（sha256 `{H.PROMPT_SHA256}`），无system/历史/工具/专家/证据/LAST CHECK/纠正/synthesis；与A–G按sample_id对齐，A–G未重跑。")
    ex.append(f"- H解析：parse_status={parse['parse_status_counts']}，failure_type={parse['failure_type_counts']}，字段可解析率={parse['field_parseable_rate']}，有效覆盖率={parse['accepted_rate_coverage']}，冲突={parse['label_conflict_n']}，定位N/A。\n")
    hdr = ["组", "总体formal Acc", "Macro-F1", "总体raw Acc", "局部formal F1", "总体Uncertain", "总体SF", "局部弃权", "定位"]
    rows = []
    for g in groups:
        b = mb[g]; of = b.get("overall_formal") or {}; ow = b.get("overall_raw") or {}; lf = b.get("local_formal") or {}
        rows.append([g, fmt(of.get("accuracy")), fmt(of.get("macro_f1")), fmt(ow.get("accuracy")),
                     fmt(lf.get("f1")), of.get("abstain") if of else "—", of.get("system_failure") if of else "—",
                     lf.get("abstain") if lf else "—",
                     "N/A" if g == "H_qwen" else ("见七组报告/CSV" if g in ("B_trufor", "C_pim", "G_auto_deep", "D_fixed_dual", "E_fixed_triple") else "—")])
    ex.append(md_table(hdr, rows))
    ex.append("\n## 关键结论（自动统计；非人工审核）\n")
    ex.append(f"- **裸模型能力**：H formal总体Acc={fmt(h_of.get('accuracy'))}，Macro-F1={fmt(h_of.get('macro_f1'))}，局部F1={fmt(h_lf.get('f1'))}；Fake recall={fmt(h_of.get('fake_recall'))}、局部Recall={fmt(h_lf.get('recall'))}，对整图真实类偏保守且局部编辑漏检明显；Uncertain={h_of.get('abstain')}、SF={h_of.get('system_failure')}、标签冲突={parse['label_conflict_n']}。")
    ex.append(f"- **F/G相对H**：总体F−H Δ={ (p_f or {}).get('delta_control_minus_H_pp') }pp（p={(p_f or {}).get('mcnemar_exact_p')}，挽回{(p_f or {}).get('H_wrong_control_correct_n')}/引入{(p_f or {}).get('H_correct_control_wrong_n')}）；G−H Δ={ (p_g or {}).get('delta_control_minus_H_pp') }pp（p={(p_g or {}).get('mcnemar_exact_p')}，挽回{(p_g or {}).get('H_wrong_control_correct_n')}/引入{(p_g or {}).get('H_correct_control_wrong_n')}）；D−H Δ={ (p_d or {}).get('delta_control_minus_H_pp') }pp（p={(p_d or {}).get('mcnemar_exact_p')}）；E−H Δ={ (p_e or {}).get('delta_control_minus_H_pp') }pp（p={(p_e or {}).get('mcnemar_exact_p')}）。")
    ex.append(f"- **局部相对H（F1差；p为局部准确率McNemar精确检验，非F1检验）**：B−H局部F1 Δ={ (pl_b or {}).get('delta_F1_control_minus_H') }（accuracy p={(pl_b or {}).get('mcnemar_exact_p')}，局部Acc H={fmt((pl_b or {}).get('H_accuracy'))}→B={fmt((pl_b or {}).get('control_accuracy'))}）；G−H Δ={ (pl_g or {}).get('delta_F1_control_minus_H') }（accuracy p={(pl_g or {}).get('mcnemar_exact_p')}，局部Acc H={fmt((pl_g or {}).get('H_accuracy'))}→G={fmt((pl_g or {}).get('control_accuracy'))}，G局部弃权{(pl_g or {}).get('control_abstain_n')}/SF{(pl_g or {}).get('control_system_failure_n')}）；D−H Δ={ (pl_d or {}).get('delta_F1_control_minus_H') }（p={(pl_d or {}).get('mcnemar_exact_p')}）；E−H Δ={ (pl_e or {}).get('delta_F1_control_minus_H') }（p={(pl_e or {}).get('mcnemar_exact_p')}，E局部弃权{(pl_e or {}).get('control_abstain_n')}/SF{(pl_e or {}).get('control_system_failure_n')}）。")
    ex.append(f"- **成本**：H单图均值={fmt(cost.get('H_qwen',{}).get('per_image_elapsed_mean_s'),3)}s、吞吐={fmt(cost.get('H_qwen',{}).get('throughput_img_per_h_from_batch_wall'),1)}图/h、tokens in/out均值={fmt(cost.get('H_qwen',{}).get('input_tokens_mean'),1)}/{fmt(cost.get('H_qwen',{}).get('generated_tokens_mean'),1)}、峰值显存={fmt(cost.get('H_qwen',{}).get('peak_vram_gb_max'),2)}GB；G单图均值={fmt(cost.get('G_auto_deep',{}).get('per_image_elapsed_mean_s'),3)}s、吞吐={fmt(cost.get('G_auto_deep',{}).get('throughput_img_per_h_from_batch_wall'),1)}图/h。H与F/G差异包含任务/提示/轮次/后端差异，不能全归因专家证据。")
    ex.append(f"- **分层**：H最佳/最差数据集={hb_ds[0]} / {hb_ds[1]}；内容域={hb_ct[0]} / {hb_ct[1]}；模块={hb_mod[0]} / {hb_mod[1]}；真值组H/G/F总体Acc见报告第3/6节；局部T/E与隐性编辑详见报告。")
    ex.append(f"- **案例**：自动选取{len(cases)}类案例（含H正确F/G错、H错F/G挽回、H局部对D/E/G错、隐性局部编辑B/G对H错、H格式/冲突等），见 `analysis/representative_cases.md/json`；原始输出 `analysis/h_raw_outputs.jsonl/csv`。")
    ex.append("- **交付/边界**：`REPORT_14201.md`、`summary.json`、八组指标/分层/逐图/配对/成本CSV、代表案例、原始输出与配置快照、H审核对照页（复用原七组工作台图片资产，原七组工作台原样保留）；未合并main、未SFT、未运行外部模型、未触碰external_eval。")
    (H.EXP / "EXECUTIVE_SUMMARY_14201.md").write_text("\n".join(ex) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(H.EXP / "REPORT_14201.md"), "executive": str(H.EXP / "EXECUTIVE_SUMMARY_14201.md"),
                      "n_cases": len(cases)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
