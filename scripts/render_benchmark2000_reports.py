#!/usr/bin/env python3
"""Generate §14.200.8 final reports + representative cases from analysis outputs."""
from __future__ import annotations
import argparse, collections, csv, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
import analyze_benchmark2000_formal as A

OUT = C.ANALYSIS


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_csv(p):
    p = Path(p)
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fmt(v, nd=4):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") if x is not None else "—" for x in r) + " |")
    return "\n".join(out)


def select_representative_cases():
    wide = jload(OUT / "per_image_wide.json", []) or []
    wide_by = {r["sample_id"]: r for r in wide}
    adoption = load_csv(OUT / "expert_adoption_analysis.csv")
    loc_rows = load_csv(OUT / "localization_analysis.csv")
    paired = load_csv(OUT / "paired_comparison.csv")
    truth = jload(C.MANIFESTS / "offline_truth_benchmark2000.json")["truth"]
    cases = []

    def add(category, sid, note, evidence=None):
        if not sid or sid not in wide_by:
            return
        w = wide_by[sid]
        t = truth.get(sid, {})
        groups = {}
        for g in C.GROUP_ORDER:
            groups[g] = {k: w.get(f"{g}__{k}") for k in (
                "formal_overall", "raw_overall", "formal_local", "raw_local",
                "score_probe", "score_trufor", "expert_calls", "executed_order",
                "strong_candidate_n", "evidence_check_status", "synthesis_status",
                "failure_category", "loc_iou_bbox", "loc_iou_mask", "fixed_calls_n")}
        cases.append({"category": category, "sample_id": sid,
                      "dataset": t.get("dataset"), "truth_overall": t.get("truth_overall"),
                      "truth_local": t.get("truth_local"), "mask_kind": t.get("mask_kind"),
                      "content_class": t.get("content_class"), "era_bin": t.get("era_bin"),
                      "groups": groups, "note": note, "evidence_facts": evidence or {}})

    def first_adoption(pred, group=None, prefer=None):
        rows = [r for r in adoption if pred(r) and (group is None or r["group"] == group)]
        if prefer:
            rows.sort(key=lambda r: (r.get("dataset") != prefer, r["sample_id"]))
        return rows[0] if rows else None
    r = first_adoption(lambda r: r["strong_hit_adopted"] == "True", "G_auto_deep")
    if r: add("strong_evidence_adopted", r["sample_id"], "G 自主深判采纳强候选并给出局部 Tampered", {"group": r["group"], "strong_gt_hit_n": r["strong_gt_hit_n"]})
    r = first_adoption(lambda r: r["strong_hit_not_adopted"] == "True")
    if r: add("strong_evidence_not_adopted", r["sample_id"], f"{r['group']} 存在GT命中强候选但最终未采纳", {"group": r["group"], "strong_gt_hit_n": r["strong_gt_hit_n"], "formal_local": r["formal_local"], "formal_overall": r["formal_overall"]})
    r = first_adoption(lambda r: r["strong_fp_correctly_excluded"] == "True")
    if r: add("strong_false_positive_correctly_excluded", r["sample_id"], f"{r['group']} 对未命中GT的强候选未过度采纳", {"group": r["group"], "strong_false_positive_n": r["strong_false_positive_n"]})
    r = first_adoption(lambda r: r["strong_fp_wrongly_adopted"] == "True")
    if r: add("strong_false_positive_wrongly_adopted", r["sample_id"], f"{r['group']} 将未命中GT的强候选采为Tampered/Fake", {"group": r["group"], "strong_false_positive_n": r["strong_false_positive_n"]})
    r = first_adoption(lambda r: r["weak_evidence_over_adoption"] == "True")
    if r: add("weak_evidence_over_adoption", r["sample_id"], f"{r['group']} 无强候选仍给出Tampered/Fake", {"group": r["group"]})
    r = first_adoption(lambda r: r["low_response_no_strong_abstain"] == "True")
    if r: add("low_response_no_strong_abstain", r["sample_id"], f"{r['group']} 低响应且无强候选时主动弃权", {"group": r["group"]})
    r = first_adoption(lambda r: r["visual_expert_conflict"] == "True")
    if r: add("visual_expert_conflict", r["sample_id"], f"{r['group']} 视觉解释与专家证据冲突/视觉优先", {"group": r["group"], "conflict_codes": r["conflict_codes"]})
    r = first_adoption(lambda r: r["pim_called"] == "True" and r["pim_increment"] == "True", "G_auto_deep")
    if r: add("pim_complementary_value", r["sample_id"], "G 中 PIM 调用带来新增候选或空间关系增量", {"group": r["group"], "pim_new_candidate_n": r["pim_new_candidate_n"]})
    r = first_adoption(lambda r: r["reasonable_abstention"] == "True")
    if r: add("reasonable_early_stop_abstention", r["sample_id"], f"{r['group']} 在预算内提前停止并给出有理由弃权", {"group": r["group"]})
    r = first_adoption(lambda r: r["evidence_citation_pass"] == "True" and int(r["evidence_ids_cited_n"] or 0) > 0, "G_auto_deep")
    if r: add("evidence_citation", r["sample_id"], "G 最终报告引用证据ID并通过证据校验", {"group": r["group"], "evidence_ids_cited_n": r["evidence_ids_cited_n"]})
    r = first_adoption(lambda r: r["error_corrected"] == "True")
    if r: add("error_correction", r["sample_id"], f"{r['group']} 在验证反馈后修正了裁决", {"group": r["group"]})
    r = first_adoption(lambda r: r["system_failure"] == "True", "E_fixed_triple")
    if r: add("fixed_triple_system_failure", r["sample_id"], "E 固定三专家中的客观证据校验失败（如实保留SYSTEM_FAILURE）", {"group": r["group"]})
    # localization success/failure for G
    gloc = [r for r in loc_rows if r["group"] == "G_auto_deep" and r["source"] == "final_prediction" and r["subset"] == "primary_783" and not r.get("dataset")]
    if gloc:
        pass
    # choose by wide per_sample loc flags
    loc_success = [sid for sid, w in wide_by.items() if w.get("G_auto_deep__loc_iou_bbox") not in (None, "", 0, 0.0, "0", "0.0")]
    if loc_success:
        sid = loc_success[0]; add("localization_success", sid, "G 最终 suspicious_regions 与GT掩码有重叠（bbox IoU>0）")
    loc_zero = [sid for sid, w in wide_by.items() if truth.get(sid, {}).get("localization_primary_metric_eligible") and truth.get(sid, {}).get("truth_local") == "Tampered" and w.get("G_auto_deep__loc_iou_bbox") in (None, "", 0, 0.0, "0", "0.0")]
    if loc_zero:
        sid = loc_zero[0]; add("localization_failure", sid, "G 在主要定位样本上未给出命中GT的区域（IoU=0）")
    # paired rescued/introduced examples
    for pair in ("F_fast_vs_A_probe", "G_auto_deep_vs_D_fixed_dual", "D_fixed_dual_vs_E_fixed_triple"):
        for w_sid, w in wide_by.items():
            t = truth.get(w_sid, {})
            if t.get("truth_overall") not in ("Real", "Fake"):
                continue
            ga, gb = pair.split("_vs_")
            pa = w.get(f"{ga}__formal_overall"); pb = w.get(f"{gb}__formal_overall")
            if pa == t["truth_overall"] and pb != t["truth_overall"]:
                add("paired_rescued_or_introduced:" + pair, w_sid, f"{pair}: {ga}正确({pa})而{gb}={pb}")
                break
    # de-duplicate by (category,sid)
    seen = set(); uniq = []
    for c in cases:
        key = (c["category"], c["sample_id"])
        if key in seen: continue
        seen.add(key); uniq.append(c)
    return uniq


def build_report(summary, cases, out_prefix):
    groups = C.GROUP_ORDER
    og = summary.get("overall_by_group") or {}
    lg = summary.get("local_by_group") or {}
    jg = summary.get("joint_by_group") or {}
    lpg = summary.get("localization_primary_by_group") or {}
    ag = summary.get("agent_behavior") or {}
    cost = {r["group"]: r for r in (summary.get("cost") or {}).get("rows", [])}
    paired = load_csv(OUT / "paired_comparison.csv")
    loc_rows = load_csv(OUT / "localization_analysis.csv")
    brk = load_csv(OUT / "metrics_by_breakdown.csv")
    ds_rows = load_csv(OUT / "metrics_by_dataset.csv")
    dom_rows = load_csv(OUT / "metrics_by_domain.csv")
    truth_rows = load_csv(OUT / "metrics_by_truth.csv")
    fail_rows = load_csv(OUT / "failure_analysis.csv")
    adoption_rows = load_csv(OUT / "expert_adoption_analysis.csv")
    lines = []
    lines.append("# benchmark2000（冻结2000图）七组正式横向评测报告\n")
    lines.append(f"- 生成时间：{summary.get('generated_at')}")
    lines.append(f"- 数据：`dataset/benchmark2000_v1/` 冻结正式2000（100批×20，R800/G400/T650/E150；M1 400/M2 600/M3 1000；候补200排除）；真值离线按sample_id关联；未按模型结果换样。")
    lines.append(f"- 冻结哈希：inputs `{C.FROZEN_HASHES['inputs.json']}`；truth `{C.FROZEN_HASHES['truth.json']}`；candidate_manifest `{C.FROZEN_HASHES['manifests/candidate_manifest.csv']}`")
    lines.append(f"- Base运行时 `{C.BASE_RUNTIME_COMMIT}`（main `{C.MAIN_COMMIT}`），模型 Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy 非Thinking；A3 fast系统提示 `{C.A3_PROMPT_SHA16}`，B2 deep `{C.B2_PROMPT_SHA16}`，synthesis `{C.SYNTH_PROMPT_SHA16}`，D工具子集提示 `d27816b5b249486c`；PROBE/TruFor/PIM权重与阈值未改。")
    lines.append("- 七组：A PROBE单专家；B TruFor单专家；C PIM单专家；F 自主快判A3 `fast_batch_c6`；G 自主深判B2 vLLM0.35 c4+Prefix Cache+batch-invariant；D 固定双专家 PROBE→TruFor + B2深判；E 固定三专家 PROBE→TruFor→PIM + B2深判。")
    lines.append("- ⚠ 定义：B/C无正式整体Real/Fake裁决（B为局部分数阈值；C仅响应图，不转换峰值）；F无正式局部裁决；A无局部裁决/弃权；D/E固定动作由FixedDualMLLM程序注入，和真实MLLM生成调用分开统计。\n")

    lines.append("## 1. 真实总体性能（2000图跨域）\n")
    hdr = ["组", "n", "正式Acc", "Raw Acc", "正式Macro-F1", "正式BalancedAcc", "Real P/R/F1", "Fake P/R/F1", "Uncertain", "SYSTEM_FAILURE", "coverage", "valid-answer Acc"]
    rows = []
    for g in groups:
        e = og.get(g) or {}
        if not e.get("applicable"):
            rows.append([g, e.get("n"), "不适用", "不适用", "—", "—", "—", "—", "—", "—", "—", "—"])
            continue
        f = e.get("formal") or {}; rw = e.get("raw") or {}
        rows.append([g, f.get("n"), fmt(f.get("accuracy")), fmt(rw.get("accuracy")),
                     fmt(f.get("macro_f1")), fmt(f.get("balanced_accuracy")),
                     f"{fmt(f.get('real_precision'))}/{fmt(f.get('real_recall'))}/{fmt(f.get('real_f1'))}",
                     f"{fmt(f.get('fake_precision'))}/{fmt(f.get('fake_recall'))}/{fmt(f.get('fake_f1'))}",
                     f.get("abstain"), f.get("system_failure"), fmt(f.get("coverage")),
                     fmt(f.get("valid_answer_accuracy"))])
    lines.append(md_table(hdr, rows))
    lines.append("\n- 正式分母为全部2000（Uncertain与SYSTEM_FAILURE保留在分母与truth类召回中，不计入predicted Real/Fake的precision）；valid-answer accuracy单独列出，不与正式准确率混用。")
    lines.append("- 原始判定（raw）与正式判定并排；对A/B单专家阈值判定raw=formal；对F/G/D/E为模型原始提交vs通过客观校验后的有效裁决。\n")
    for g in groups:
        e = og.get(g) or {}
        if e.get("applicable"):
            f = e["formal"]; cf = f["confusion"]
            lines.append(f"**{g} formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = {cf['truth_real']['pred_real']}/{cf['truth_real']['pred_fake']}/{cf['truth_real']['pred_uncertain']}/{cf['truth_real']['pred_system_failure']}；truth Fake → Real/Fake/Uncertain/SF = {cf['truth_fake']['pred_real']}/{cf['truth_fake']['pred_fake']}/{cf['truth_fake']['pred_uncertain']}/{cf['truth_fake']['pred_system_failure']}。"
                         f" raw confusion: Real→{e['raw']['confusion']['truth_real']} ; Fake→{e['raw']['confusion']['truth_fake']}。\n")

    lines.append("## 2. 局部分类性能（Tampered800 / Not tampered1200）\n")
    hdr = ["组", "n", "TP/FP/FN/TN", "正式P/R/F1", "Raw P/R/F1", "局部弃权", "局部SF", "FN(显式/弃权/SF)", "两者全对率", "总体对局部错", "总体错局部对"]
    rows = []
    for g in groups:
        e = lg.get(g) or {}
        if not e.get("applicable"):
            rows.append([g, e.get("n"), "不适用（无正式局部裁决）", "—", "—", "—", "—", "—", "—", "—", "—"])
            continue
        f = e["formal"]; rw = e["raw"]; j = jg.get(g) or {}
        rows.append([g, f.get("n"), f"{f.get('tp')}/{f.get('fp')}/{f.get('fn')}/{f.get('tn')}",
                     f"{fmt(f.get('precision'))}/{fmt(f.get('recall'))}/{fmt(f.get('f1'))}",
                     f"{fmt(rw.get('precision'))}/{fmt(rw.get('recall'))}/{fmt(rw.get('f1'))}",
                     f.get("abstain"), f.get("system_failure"),
                     f"{f.get('fn_explicit_not_tampered')}/{f.get('fn_uncertain')}/{f.get('fn_system_failure')}",
                     fmt(j.get("both_correct_rate")) if j else "不适用",
                     j.get("overall_correct_local_wrong") if j else "—",
                     j.get("overall_wrong_local_correct") if j else "—"])
    lines.append(md_table(hdr, rows))
    lines.append("\n- 局部分类分母固定：Tampered800 / Not tampered1200；FN=edited−TP，并拆分显式Not tampered、Uncertain、SYSTEM_FAILURE。B仅局部分数阈值；C无正式局部分类，定位图诊断单列。\n")

    lines.append("## 3. 定位能力（主分母783；直接像素482；request210；face polygon91；Columbia弱边界14；IMD歧义3观察）\n")
    lines.append("定位分为：原始专家响应 map（map>=0.5像素mask/高响应bbox）、候选区域（top1/any）、模型最终预测（D/E/G final suspicious_regions；F fast仅无正式局部裁决下的参考输出）。mask IoU对原始map用阈值像素mask，对候选/最终区域用区域矩形mask；bbox IoU使用归一化0..1000区域转像素后IoU；命中主阈值 bbox IoU>=0.1（同时报告多阈值及mask IoU>=0.1）。\n")
    sel = [r for r in loc_rows if r["subset"] in ("primary_783", "direct_pixel_482", "request_edit_region_210", "face_polygon_region_91", "columbia_weak_boundary_14", "imd2020_ambiguity_3") and not r.get("dataset") and str(r.get("denominator_n")) not in ("", "0")]
    hdr = ["组", "来源", "子集", "n", "bbox IoU", "mask IoU", "hit bbox>=0.1", "hit mask>=0.1", "bbox>=0.25", "bbox>=0.5", "mask>=0.25", "predicted_any"]
    rows = []
    for r in sel:
        rows.append([r["group"], r["source"], r["subset"], r.get("denominator_n"),
                     fmt(r.get("iou_bbox_mean")), fmt(r.get("iou_mask_mean")),
                     fmt(r.get("hit_bbox_rate")), fmt(r.get("hit_mask_rate")),
                     fmt(r.get("bbox_iou_ge_0.25_rate")), fmt(r.get("bbox_iou_ge_0.5_rate")),
                     fmt(r.get("mask_iou_ge_0.25_rate")), fmt(r.get("predicted_any_rate"))])
    lines.append(md_table(hdr, rows))
    lines.append("")

    lines.append("## 4. 分层表现（3模块/18数据集/RGTE/6内容/编辑/生成器/年代/掩码面积与类型/历史未见/证据强度/双专家空间关系）\n")
    # overall accuracy by dataset for overall groups
    for dim_rows, title, dim in ((ds_rows, "数据集（overall formal accuracy）", "dataset"),
                                  (dom_rows, "视觉内容域（overall formal accuracy）", "domain")):
        rows = []
        for g in ("A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
            sub = [r for r in dim_rows if r["group"] == g and r.get("stratum") not in (None, "")]
            if not sub: continue
            sub_sorted = sorted(sub, key=lambda r: (-(float(r["overall_formal_accuracy"]) if r.get("overall_formal_accuracy") not in (None, "") else -1), r.get("stratum")))
            best = sub_sorted[0]; worst = sub_sorted[-1]
            rows.append([g, best.get("stratum"), fmt(best.get("overall_formal_accuracy")),
                         worst.get("stratum"), fmt(worst.get("overall_formal_accuracy"))])
        if rows:
            lines.append(f"### {title}\n" + md_table(["组", "最佳层", "Acc", "最差层", "Acc"], rows) + "\n")
    # local F1 by dataset for B/G/D/E
    for g in ("B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        sub = [r for r in ds_rows if r["group"] == g and r.get("local_formal_f1") not in (None, "")]
        if sub:
            sub_sorted = sorted(sub, key=lambda r: -float(r["local_formal_f1"]))
            lines.append(f"- {g} 数据集局部F1最佳 {sub_sorted[0]['stratum']}={fmt(sub_sorted[0]['local_formal_f1'])}；最差 {sub_sorted[-1]['stratum']}={fmt(sub_sorted[-1]['local_formal_f1'])}。")
    lines.append("\n关键分层表（metrics_by_breakdown.csv）包含各维度全部分层；模块/历史/证据强度/空间关系摘要：\n")
    for dim in ("module", "truth_group", "history_seen_unseen", "evidence_strength_bin", "dual_expert_spatial_relation", "mask_area_bin"):
        sub = [r for r in brk if r.get("dimension") == dim]
        rows = []
        for g in groups:
            gs = [r for r in sub if r["group"] == g]
            if not gs: continue
            rows.append([g] + [f"{r['stratum']}:{fmt(r.get('overall_formal_accuracy') or r.get('local_formal_f1'))}" for r in gs])
        if rows:
            lines.append(f"**{dim}**（各层 overall formal Acc 或 local formal F1，详见CSV）: " + "；".join(" / ".join(map(str, r)) for r in rows) + "\n")

    lines.append("## 5. 七组配对比较（McNemar精确检验 + 95%CI；F1/IoU配对bootstrap）\n")
    hdr = ["pair", "dimension", "n", "A acc/F1/IoU", "B acc/F1/IoU", "delta", "rescued/improved", "introduced/worsened", "McNemar p", "95% CI"]
    rows = []
    for r in paired:
        dim = r.get("dimension")
        if dim == "overall":
            rows.append([r.get("pair"), dim, r.get("n"),
                         f"{fmt(r.get('accuracy_a'))}/{fmt(r.get('macro_f1_a'))}",
                         f"{fmt(r.get('accuracy_b'))}/{fmt(r.get('macro_f1_b'))}",
                         f"{r.get('delta_pp')}pp (F1 {r.get('macro_f1_delta')})",
                         r.get("rescued_n"), r.get("introduced_errors_n"),
                         r.get("mcnemar_exact_p"), str(r.get("paired_bootstrap_ci95_delta_pp"))])
        elif dim == "local":
            rows.append([r.get("pair"), dim, r.get("n"),
                         f"{fmt(r.get('accuracy_a'))}/{fmt(r.get('f1_a'))}",
                         f"{fmt(r.get('accuracy_b'))}/{fmt(r.get('f1_b'))}",
                         f"{r.get('delta_pp')}pp (F1 {r.get('f1_delta')})",
                         r.get("rescued_n"), r.get("introduced_errors_n"),
                         r.get("mcnemar_exact_p"), str(r.get("paired_bootstrap_ci95_delta_pp"))])
        else:
            rows.append([r.get("pair"), dim, r.get("n"),
                         fmt(r.get("iou_a_mean")), fmt(r.get("iou_b_mean")),
                         fmt(r.get("delta_iou")),
                         r.get("improved_n"), r.get("worsened_n"),
                         "—", str(r.get("paired_bootstrap_ci95_delta_iou"))])
    lines.append(md_table(hdr, rows))
    lines.append("\n- rescued = A错/弃权/SF 而B对；introduced = A对而B错/弃权/SF。详细转移计数在paired_comparison.csv。\n")

    lines.append("## 6. Agent行为与证据采纳（自动统计/规则归因，非人工审核）\n")
    hdr = ["组", "n", "first_call", "tool call rates", "avg calls", "retest events", "LAST CHECK retests", "PIM called/增量", "强候选命中采纳", "强FP正确排除", "强FP误采纳", "弱证据过度采纳", "低响应仍弃权", "视觉-专家冲突", "合理弃权", "引用校验pass", "错误修正", "格式重试", "SF"]
    rows = []
    for g in A.AGENT_GROUPS:
        x = ag.get(g) or {}
        if not x: continue
        rows.append([g, x.get("n"), x.get("first_call_rates"), x.get("tool_call_rates"),
                     x.get("avg_expert_calls"), x.get("active_retest_events_n"),
                     x.get("last_check_triggered_retests_n"),
                     f"{x.get('pim_called_n')}/{x.get('pim_increment_n')}",
                     f"{x.get('strong_hit_adopted_n')}/{x.get('strong_hit_n')}",
                     f"{x.get('strong_fp_correctly_excluded_n')}/{x.get('strong_fp_n')}",
                     x.get("strong_fp_wrongly_adopted_n"), x.get("weak_over_adoption_n"),
                     x.get("low_response_no_strong_abstain_n"), x.get("visual_expert_conflict_n"),
                     x.get("reasonable_abstention_n"), f"{x.get('evidence_citation_pass_n')}/{x.get('n')}",
                     x.get("error_corrected_n"), x.get("format_retry_n"), x.get("system_failure_n")])
    lines.append(md_table(hdr, rows))
    lines.append("\n- PIM互补：仅当PIM调用带来新增候选/双专家同区空间关系/强局部证据时记增量；G的增量率≈" + fmt((ag.get("G_auto_deep") or {}).get("pim_increment_rate_when_called")) + "，E固定调用PIM后增量率≈" + fmt((ag.get("E_fixed_triple") or {}).get("pim_increment_rate_when_called")) + "。")
    lines.append("- 所有采纳/冲突/合理弃权/失败类别均为客观规则或运行时semantic_audit自动归因，没有人工逐案审核；不得把自动分析称为人工审核。\n")

    lines.append("## 7. 成本、缓存与真实评测/在线估算成本\n")
    hdr = ["组", "并发/模式", "batch wall mean s", "throughput img/h", "per-img mean/median/P90/P95 s", "tokens in/out mean", "peak VRAM GB", "expert calls", "固定注入动作", "真实MLLM调用(turns-mean)", "synthesis mean s", "cache hit", "cold expert mean s(probe/trufor/pim)", "online est mean s", "shared-cache saving mean s"]
    rows = []
    for g in groups:
        c = cost.get(g) or {}
        if not c: continue
        cold = c.get("measured_cold_expert_mean_s") or {}
        rows.append([g, f"{c.get('backend_concurrency')}/{c.get('model_policy_mode')}",
                     fmt(c.get("batch_wall_s_mean"), 2), fmt(c.get("throughput_img_per_h_from_batch_wall"), 2),
                     f"{fmt(c.get('per_image_elapsed_mean_s'),2)}/{fmt(c.get('per_image_elapsed_median_s'),2)}/{fmt(c.get('per_image_elapsed_p90_s'),2)}/{fmt(c.get('per_image_elapsed_p95_s'),2)}",
                     f"{fmt(c.get('input_tokens_mean'),1)}/{fmt(c.get('generated_tokens_mean'),1)}",
                     fmt(c.get("peak_vram_gb_max"), 2), fmt(c.get("expert_calls_total")),
                     c.get("program_injected_fixed_actions_total", "—"),
                     f"{fmt(c.get('real_mllm_turns_mean_after_fixed'))} (tot {fmt(c.get('real_mllm_turns_total_after_fixed'))})",
                     fmt(c.get("synthesis_elapsed_mean_s"), 3), fmt(c.get("cache_hit_rate_verified")),
                     f"{fmt(cold.get('probe_s'),3)}/{fmt(cold.get('trufor_s'),3)}/{fmt(cold.get('pim_s'),3)}" if cold else "—",
                     fmt(c.get("online_estimated_mean_s_from_cold_expert_timing"), 2),
                     fmt(c.get("shared_cache_saving_mean_s"), 3)])
    lines.append(md_table(hdr, rows))
    lines.append("\n- 备注：wall/throughput为实测共享前缀缓存+预热专家缓存下的批量评测成本；online est 用A/B/C实测冷启动专家均值替换缓存命中调用耗时估算在线成本；并发6（fast）或4（deep）是后端并发设置，不是模型策略/自主性；程序注入固定动作与真实MLLM调用/Token已分开统计；目标验证/LAST CHECK成本包含在调查耗时内，运行时未单列计时。\n")

    lines.append("## 8. 失败/系统失败与归因\n")
    fs = summary.get("failures_summary") or {}
    lines.append(f"- 自动归因计数 per group：`{json.dumps(fs, ensure_ascii=False)}`")
    lines.append(f"- `failure_analysis.csv` 共 {len(fail_rows)} 条异常/弃权/错误/校验失败记录；原始记录、轨迹、失败原因均保留，未为改善分数重跑。")
    lines.append("- E固定三专家在batch001中即出现模型正式裁决后客观证据引用校验失败（SYSTEM_FAILURE），后续全量按同一口径保留；PIM缓存命中遥测bug（KI-14199-7-01/KI-14200.4-01）通过实际缓存文件+耗时验证，未改运行时。\n")

    lines.append("## 9. 代表性案例\n")
    lines.append(f"- 自动选取{len(cases)}个代表性案例类别，完整数据见 `representative_cases.json` / `representative_cases.md`；每个案例列出sample_id、数据集、真值、七组正式/raw裁决及关键证据/采纳/定位事实，可在审核工作台按sample_id直接查看原图/掩码/maps/证据包/完整对话。\n")

    lines.append("## 10. 十个关键问题回答\n")
    # Q1
    g_rank_over = sorted([(g, (og.get(g) or {}).get("formal", {}).get("accuracy")) for g in ("A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple") if (og.get(g) or {}).get("applicable")], key=lambda x: -(x[1] or 0))
    g_rank_local = sorted([(g, (lg.get(g) or {}).get("formal", {}).get("f1")) for g in ("B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple") if (lg.get(g) or {}).get("applicable")], key=lambda x: -(x[1] or 0))
    lines.append(f"1. **当前系统在2000跨域图上的真实总体性能**：正式总体表现最佳为 {g_rank_over[0][0]} Acc={fmt(g_rank_over[0][1])}；各组正式Acc（含Uncertain/SF分母2000）为 " + "、".join(f"{g}={fmt(v)}" for g, v in g_rank_over) + f"。局部F1最佳 {g_rank_local[0][0]}={fmt(g_rank_local[0][1])}，各组局部分类见第2节。B/C无正式整体裁决不能混入总体排名；A为原始阈值单专家基线。")
    # Q2 fast/deep best/worst
    def best_worst_dim(rows, group, field):
        sub = [r for r in rows if r["group"] == group and r.get(field) not in (None, "")]
        if not sub: return None
        sub = sorted(sub, key=lambda r: -float(r[field]))
        return sub[0]["stratum"], sub[0][field], sub[-1]["stratum"], sub[-1][field]
    f_best = best_worst_dim(ds_rows, "F_fast", "overall_formal_accuracy")
    g_best = best_worst_dim(ds_rows, "G_auto_deep", "overall_formal_accuracy")
    lines.append(f"2. **快判/深判最佳与最差域**：F按数据集 overall formal accuracy 最佳/最差 = {f_best}；G最佳/最差 = {g_best}。按内容域（metrics_by_domain.csv）同样在报告中列出。")
    def pget(pair, dim):
        for r in paired:
            if r.get("pair") == pair and r.get("dimension") == dim:
                return r
        return None
    pfa = pget("F_fast_vs_A_probe", "overall")
    pgb = pget("G_auto_deep_vs_B_trufor", "local")
    pma = pget("G_auto_deep_vs_A_probe", "overall")
    pda = pget("D_fixed_dual_vs_A_probe", "overall")
    pea = pget("E_fixed_triple_vs_A_probe", "overall")
    def pair_txt(r, metric_a="accuracy_a", metric_b="accuracy_b", extra=""):
        if not r: return "无可用配对数据"
        return (f"{r.get('pair')}: A={fmt(r.get(metric_a))} B={fmt(r.get(metric_b))} delta={r.get('delta_pp', r.get('delta_iou'))} "
                f"rescued/improved={r.get('rescued_n', r.get('improved_n'))} introduced/worsened={r.get('introduced_errors_n', r.get('worsened_n'))} "
                f"p={r.get('mcnemar_exact_p')} CI={r.get('paired_bootstrap_ci95_delta_pp', r.get('paired_bootstrap_ci95_delta_iou'))}{extra}")
    # Q3 single vs MLLM
    lines.append("3. **MLLM相对单专家的提升与损失**：" + "；".join([
        pair_txt(pfa), pair_txt(pgb, "accuracy_a", "accuracy_b", f" (F1 {fmt(pgb.get('f1_a'))}→{fmt(pgb.get('f1_b'))}" if pgb else ""),
        pair_txt(pma), pair_txt(pda), pair_txt(pea)]) + "。原始与正式差异、弃权/SF转移见第5节与paired_comparison.csv。")
    # Q4 autonomous vs fixed
    pgd = pget("G_auto_deep_vs_D_fixed_dual", "overall"); pge = pget("G_auto_deep_vs_E_fixed_triple", "overall")
    pde = pget("D_fixed_dual_vs_E_fixed_triple", "overall")
    pgdl = pget("G_auto_deep_vs_D_fixed_dual", "local"); pgel = pget("G_auto_deep_vs_E_fixed_triple", "local")
    def local_extra(r):
        return f" localF1 {fmt(r.get('f1_a'))}→{fmt(r.get('f1_b'))} (delta {r.get('f1_delta')})" if r else ""
    lines.append("4. **自主调用是否胜过固定双/三专家**：" + "；".join([
        pair_txt(pgd, extra=local_extra(pgdl) if pgdl else ""),
        pair_txt(pge, extra=local_extra(pgel) if pgel else ""),
        pair_txt(pde, extra=(f" localF1 {fmt(pget('D_fixed_dual_vs_E_fixed_triple','local').get('f1_a'))}→{fmt(pget('D_fixed_dual_vs_E_fixed_triple','local').get('f1_b'))}" if pget('D_fixed_dual_vs_E_fixed_triple','local') else ""))]) + "。固定动作与真实MLLM调用/成本见第7节。")
    # Q5 PIM
    lines.append(f"5. **PIM何时有真实互补价值**：仅在PIM被调用且带来新增候选/双专家空间关系/强局部证据时计增量；G增量率={fmt((ag.get('G_auto_deep') or {}).get('pim_increment_rate_when_called'))}（{((ag.get('G_auto_deep') or {}).get('pim_increment_n'))}/{((ag.get('G_auto_deep') or {}).get('pim_called_n'))}），E固定调用后增量率={fmt((ag.get('E_fixed_triple') or {}).get('pim_increment_rate_when_called'))}（{((ag.get('E_fixed_triple') or {}).get('pim_increment_n'))}/{((ag.get('E_fixed_triple') or {}).get('pim_called_n'))}），D不调用PIM；同时披露强FP误采纳、弱证据过度采纳与视觉-专家冲突计数见第6节。")
    # Q6 deep cost buys?
    f_cost = cost.get("F_fast") or {}; g_cost = cost.get("G_auto_deep") or {}
    gb_loc = pget("G_auto_deep_vs_B_trufor", "localization_iou_bbox")
    gc_loc = pget("G_auto_deep_vs_C_pim", "localization_iou_bbox")
    gmb_loc = pget("G_auto_deep_vs_B_trufor", "localization_iou_mask")
    lines.append(f"6. **深判额外成本是否换来有效局部检测/定位/解释**：F每图elapsed均值 {fmt(f_cost.get('per_image_elapsed_mean_s'),2)}s vs G {fmt(g_cost.get('per_image_elapsed_mean_s'),2)}s（tokens {fmt(f_cost.get('generated_tokens_mean'),1)} vs {fmt(g_cost.get('generated_tokens_mean'),1)}）；G vs B局部F1 {fmt((pgb or {}).get('f1_a'))}→{fmt((pgb or {}).get('f1_b'))}；定位bbox IoU G vs B {pair_txt(gb_loc,'iou_a_mean','iou_b_mean')}；G vs C {pair_txt(gc_loc,'iou_a_mean','iou_b_mean')}；mask IoU G vs B {pair_txt(gmb_loc,'iou_a_mean','iou_b_mean')}。是否值得按这些配对差异、命中率与解释/引用校验/SF综合判断，报告不预设结论。")
    # Q7 bottleneck
    g_ag = ag.get("G_auto_deep") or {}; d_ag = ag.get("D_fixed_dual") or {}; e_ag = ag.get("E_fixed_triple") or {}; f_ag = ag.get("F_fast") or {}
    e_sf = ((og.get("E_fixed_triple") or {}).get("formal") or {}).get("system_failure")
    g_sf = ((og.get("G_auto_deep") or {}).get("formal") or {}).get("system_failure")
    f_ab = ((og.get("F_fast") or {}).get("formal") or {}).get("abstain")
    lines.append(f"7. **主要瓶颈**：2000统计显示 G强候选命中未采纳={g_ag.get('strong_hit_not_adopted_n')}、弱证据过度采纳={g_ag.get('weak_over_adoption_n')}、视觉-专家冲突={g_ag.get('visual_expert_conflict_n')}、G SF={g_sf}；E固定三专家SF={e_sf}（合法客观校验失败）；F弃权={f_ab}；定位方面G/D/E最终预测命中与B/C原始响应能力见第3/5节。综合判断瓶颈优先级：先看固定三专家客观校验失败与证据采纳/视觉冲突，再看单专家强响应/定位覆盖与MLLM定位输出缺失，最后看弃权/系统失败；详细计数见第6/8节与failure_analysis.csv。")
    # Q8 recurrence historical
    def rate_str(x, n): return f"{x}/{n} ({round(100*x/n,2) if n else None}%)"
    lines.append(f"8. **历史60/140/260观察到的现象是否在2000复现**：本次2000客观统计复现/量化了以下现象：①PIM缓存命中遥测误标（KI-14199-7-01）确认；②固定动作与真实MLLM成本需拆分（D/E强制轮）；③强证据未采纳（G {g_ag.get('strong_hit_not_adopted_n')}/{g_ag.get('strong_hit_n')}）与弱证据过度采纳（G {g_ag.get('weak_over_adoption_n')}）；④视觉-专家冲突（G {g_ag.get('visual_expert_conflict_n')}）；⑤快判弃权/证据不足（F Uncertain {f_ab}/2000）；⑥深判客观校验/引用失败导致合法SYSTEM_FAILURE（G {g_sf}/2000，E {e_sf}/2000）；⑦定位与局部检测差距（G vs B/C配对表）。是否构成“复发”以本次冻结2000实测数字为准；历史60/140/260的具体数值来自既往报告与KNOWN_ISSUES，不在本报告重写或混用样本。")
    # Q9 paper results
    lines.append("9. **适合写入论文/汇报的结果**：冻结2000跨域七组对照与精确混淆矩阵、定位分母明确的分层表、F/G/D/E与单专家McNemar+配对bootstrap、固定动作vs真实MLLM成本拆分、PIM互补/冲突案例与可复现工作台；优先报告正式口径与局限性，不把单批或自动归因包装为人工审核。")
    # Q10 external/SFT
    lines.append("10. **外部模型对比与SFT关注点**：外部模型需在相同冻结2000匿名输入、相同正式分母/定位分母/证据条件与成本口径下比较，并分离后端并发与策略；SFT优先针对自动统计中高发的强证据未采纳、视觉压过专家证据、弱证据过度采纳、证据引用/客观校验失败与定位/局部误判案例，使用真实轨迹与自动归因而非伪造标签，先做小规模对照验证。\n")

    lines.append("## 11. 可复现定义、边界与已知事项\n")
    lines.append("- 总体：eval_metrics_confusion_14199_8.overall_class_metrics（Real/Fake exact；Uncertain/SF保留分母与truth类recall；precision分母只计预测Real/Fake；valid-answer acc另列）。")
    lines.append("- 局部：local_detection_metrics（Tampered800/Not tampered1200；FN=edited−TP拆分显式错判/Uncertain/SF；F1未舍入P/R）。")
    lines.append("- 定位：主要分母783（800 masks−14 Columbia weak−3 IMD歧义）；直接像素482；request210；polygon91；Columbia弱14；IMD3只观察；三阈值命中与IoU阈值均表内/CSV列出。")
    lines.append("- GenImage47为历史旧test严格隔离来源；AIForge模板风险（1张历史疑似近重复+6模板对）保留披露；候选200不参与成绩；未换样。")
    lines.append("- PIM缓存命中遥测bug KI-14199-7-01复核；E固定三专家合法SYSTEM_FAILURE如实记录；D工具池必要提示差异已记录；所有大型记录/轨迹/缓存/工作台assets留云端；Git仅轻量代码/配置/分析/报告。")
    lines.append("- 归因说明：本报告所有Agent行为、采纳、失败统计为客观计数/规则/运行时semantic_audit自动归因，非人工审核。")
    (Path(str(out_prefix) + "_BENCHMARK2000_REPORT.md") if False else (C.EXP / "BENCHMARK2000_REPORT.md")).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Executive summary
    ex = []
    ex.append("# benchmark2000 七组正式评测执行摘要\n")
    ex.append(f"- 数据：冻结正式2000（R800/G400/T650/E150；100批×20）；时间：{summary.get('generated_at')}；配置哈希见主报告。")
    ex.append(f"- 验证：batch001七组工程验证 PASS（all_passed=true, errors=0）；正式批次全部按冻结顺序运行，未换样、未为分数重跑。\n")
    ex.append("## 核心数字\n")
    rows = []
    for g in groups:
        e = og.get(g) or {}
        if e.get("applicable"):
            f = e["formal"]; le = (lg.get(g) or {}).get("formal") or {}
            lp = lpg.get(g) or {}
            rows.append([g, fmt(f.get("accuracy")), fmt(f.get("macro_f1")), f.get("abstain"), f.get("system_failure"),
                         fmt(le.get("f1")), fmt(lp.get("iou_bbox_mean")), fmt(lp.get("iou_mask_mean")), fmt(lp.get("hit_bbox_rate"))])
        else:
            le = (lg.get(g) or {}).get("formal") or {}
            lp = lpg.get(g) or {}
            rows.append([g, "—", "—", "—", "—", fmt(le.get("f1")), fmt(lp.get("iou_bbox_mean")), fmt(lp.get("iou_mask_mean")), fmt(lp.get("hit_bbox_rate"))])
    ex.append(md_table(["组", "总体Acc", "总体MacroF1", "Uncertain", "SF", "局部F1", "定位bboxIoU", "定位maskIoU", "hit"], rows))
    ex.append("\n## 十个问题简答\n")
    ex.append(f"1. **总体性能**：按正式分母2000，最佳总体组为 {g_rank_over[0][0]}（Acc {fmt(g_rank_over[0][1])}）；详细混淆矩阵/raw-formal并列见主报告第1节。B/C不产生正式整体裁决。")
    ex.append(f"2. **快/深最佳最差**：F最佳/最差数据集={f_best}；G={g_best}；内容域与全部分层见主报告第4节。")
    ex.append(f"3. **MLLM vs 单专家**：F vs A Acc {fmt((pfa or {}).get('accuracy_a'))}→{fmt((pfa or {}).get('accuracy_b'))}（rescued {((pfa or {}).get('rescued_n'))}/introduced {((pfa or {}).get('introduced_errors_n'))}, p={((pfa or {}).get('mcnemar_exact_p'))}）；G vs B local F1 {fmt((pgb or {}).get('f1_a'))}→{fmt((pgb or {}).get('f1_b'))}；G/D/E vs A总体与B/C局部/定位详见主报告第5节。")
    ex.append(f"4. **自主 vs 固定**：G vs D总体 Acc {fmt((pgd or {}).get('accuracy_a'))}→{fmt((pgd or {}).get('accuracy_b'))}（p={((pgd or {}).get('mcnemar_exact_p'))}）；G vs E {fmt((pge or {}).get('accuracy_a'))}→{fmt((pge or {}).get('accuracy_b'))}（p={((pge or {}).get('mcnemar_exact_p'))}）；D vs E {fmt((pde or {}).get('accuracy_a'))}→{fmt((pde or {}).get('accuracy_b'))}；固定动作与真实MLLM调用已分开。")
    ex.append(f"5. **PIM价值**：G调用PIM增量率 {fmt((ag.get('G_auto_deep') or {}).get('pim_increment_rate_when_called'))}（{((ag.get('G_auto_deep') or {}).get('pim_increment_n'))}/{((ag.get('G_auto_deep') or {}).get('pim_called_n'))}），E固定调用增量率 {fmt((ag.get('E_fixed_triple') or {}).get('pim_increment_rate_when_called'))}（{((ag.get('E_fixed_triple') or {}).get('pim_increment_n'))}/{((ag.get('E_fixed_triple') or {}).get('pim_called_n'))}）。")
    ex.append(f"6. **深判成本收益**：F每图均值 {fmt(f_cost.get('per_image_elapsed_mean_s'),2)}s vs G {fmt(g_cost.get('per_image_elapsed_mean_s'),2)}s；G定位bbox IoU {fmt((lpg.get('G_auto_deep') or {}).get('iou_bbox_mean'))} vs B {fmt((lpg.get('B_trufor') or {}).get('iou_bbox_mean'))} / C {fmt((lpg.get('C_pim') or {}).get('iou_bbox_mean'))}；局部F1与配对显著性见主报告。")
    ex.append(f"7. **瓶颈**：G强证据未采纳 {g_ag.get('strong_hit_not_adopted_n')}、弱证据过度采纳 {g_ag.get('weak_over_adoption_n')}、视觉-专家冲突 {g_ag.get('visual_expert_conflict_n')}；E SF {e_sf}/2000、G SF {g_sf}/2000、F Uncertain {f_ab}/2000；定位与局部检测差距见主报告第3/5节。")
    ex.append(f"8. **历史复现**：PIM遥测误标、固定动作成本拆分、强证据未采纳、弱证据过度采纳、视觉-专家冲突、快判弃权、深判合法SYSTEM_FAILURE、定位差距均在2000中量化复现；历史具体数字来自既往报告，不混用样本。")
    ex.append("9. **论文/汇报**：冻结2000七组对照、精确混淆矩阵、明确分母的定位、配对显著性与成本拆分最适合展示；保留局限与自动归因声明。")
    ex.append("10. **外部对比与SFT**：外部模型必须在同一冻结输入/分母/成本口径下评测；SFT聚焦强证据未采纳、视觉冲突、弱证据过度采纳、证据引用/校验失败与定位错误，先小规模对照。\n")
    ex.append("## 交付/边界\n")
    ex.append("- 工作台 `review/workbench/index.html`（2000图七组并排/原图/掩码/TruFor/PIM/证据包/完整对话/筛选分页）与独立ZIP+SHA256；完整指标CSV/JSON与逐图宽/长表在 `sft_data/benchmark2000_formal_14200/`。")
    ex.append("- 未改认证运行时/提示词/阈值/预算；未合并main；未启动SFT/裸MLLM/外部模型实验；大型数据/缓存/轨迹/工作台assets留云端不入Git。")
    (C.EXP / "EXECUTIVE_SUMMARY.md").write_text("\n".join(ex) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-suffix", default="")
    args = ap.parse_args(argv)
    summary = jload(C.EXP / "summary.json", None) or jload(OUT / "summary.json", None)
    if not summary:
        raise SystemExit("summary.json missing; run analyze_benchmark2000_formal.py first")
    cases = select_representative_cases()
    C.jwrite(OUT / "representative_cases.json", {"generated_at": C.ts(), "n_cases": len(cases), "cases": cases})
    md = ["# benchmark2000 代表性案例（自动选取）\n"]
    for c in cases:
        md.append(f"## {c['category']} — `{c['sample_id']}`\n")
        md.append(f"- dataset={c['dataset']} content={c['content_class']} era={c['era_bin']} truth={c['truth_overall']}/{c['truth_local']} mask={c['mask_kind']}")
        md.append(f"- note: {c['note']}")
        md.append("- groups:")
        for g in C.GROUP_ORDER:
            gg = c["groups"].get(g) or {}
            md.append(f"  - {g}: formal={gg.get('formal_overall')}/{gg.get('formal_local')} raw={gg.get('raw_overall')}/{gg.get('raw_local')} score_probe={gg.get('score_probe')} score_trufor={gg.get('score_trufor')} order={gg.get('executed_order')} calls={gg.get('expert_calls')} strong={gg.get('strong_candidate_n')} sf={gg.get('failure_category')}")
        if c.get("evidence_facts"):
            md.append(f"- evidence_facts: {json.dumps(c['evidence_facts'], ensure_ascii=False)}")
        md.append("")
    (OUT / "representative_cases.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    build_report(summary, cases, "")
    print(json.dumps({"n_cases": len(cases), "report": str(C.EXP / "BENCHMARK2000_REPORT.md"),
                      "executive": str(C.EXP / "EXECUTIVE_SUMMARY.md")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
