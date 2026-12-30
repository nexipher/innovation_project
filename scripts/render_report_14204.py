#!/usr/bin/env python3
"""§14.204 render REPORT_14204.md and EXECUTIVE_SUMMARY_14204.md from analysis,
audit and review-delta artifacts (no inference)."""
from __future__ import annotations
import collections, csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import explanation_consistency_14204_common as C

OUT = C.OUT
AN = C.ANALYSIS
AU = C.AUDIT
RD = C.REVIEW_DELTA


def jl(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def csvrows(p):
    p = Path(p)
    if not p.exists():
        return []
    return list(csv.DictReader(p.open(encoding="utf-8")))


def fn(v, nd=4):
    if v is None or v == "":
        return "N/A"
    try:
        f = float(v)
        if nd == 0:
            return str(int(round(f)))
        return f"{f:.{nd}f}".rstrip("0").rstrip(".")
    except Exception:
        return str(v)


def pct(v, nd=2):
    if v is None or v == "":
        return "N/A"
    try:
        return f"{float(v)*100:.{nd}f}%"
    except Exception:
        return str(v)


def main():
    S = jl(AN / "summary_explanations_14204.json", {})
    Q = S.get("explanation_quality", {})
    T = S.get("template_repetition", {})
    GT = S.get("gt_consistency", {})
    PR = S.get("prediction_consistency", {})
    CS = S.get("localization_explanation_cross", {}) or jl(AN / "localization_explanation_cross.json", {}).get("summary", {})
    paired = jl(AN / "paired_explanation_consistency.json", {}).get("rows", [])
    strat = jl(AN / "explanation_by_stratum.json", {}).get("rows", [])
    route = jl(AN / "route94_summary.json", {})
    route_sc = csvrows(AN / "route94_counterfactual_metrics.csv")
    route_metrics = jl(AN / "route94_counterfactual_metrics.json", {})
    gs = jl(AN / "g_evidence_summary.json", {})
    gtr = jl(AN / "g_stage_transfer_summary.json", {})
    gd = jl(AU / "g_evidence_detail_2000.json", {}).get("samples", [])
    gex = jl(AU / "g_evidence_examples.json", {}).get("examples", {})
    issue = jl(RD / "data" / "issue_cases.json", {})
    r200 = jl(AN / "review_samples_200.json", {})
    integ = jl(RD / "review_delta_integrity.json", {})
    ai = jl(AN / "ai_prereview_14204.json", {})
    rmap = jl(RD / "data" / "resource_map.json", {})
    r200m = r200.get("meta", {})
    ai_reviews = ai.get("reviews", [])
    # strong-claim field breakdown from audit detail
    sc_fields = collections.Counter()
    for g in gd:
        if g.get("strong_claim_without_strong_candidate"):
            for f in g.get("strong_claim_fields") or []:
                sc_fields[f] += 1
    # G ledger defect/candidate counts
    # pull route subset
    rsub = route.get("subset94", {})
    sc_by_name = {r["scenario"]: r for r in route_sc}
    # helper lookup paired
    def prow(dim, metric, pair):
        for r in paired:
            if r.get("dimension") == dim and r.get("metric") == metric and r.get("pair") == pair:
                return r
        return None

    def paired_line(dim, metric, pair, label=None):
        r = prow(dim, metric, pair)
        if not r:
            return ""
        ci = r.get('paired_bootstrap_ci95_delta_pp')
        if isinstance(ci, list):
            ci = f"[{ci[0]}, {ci[1]}]"
        return (f"| {label or metric} | {pair} | {r.get('n')} | {pct(r.get('a_rate'))} → {pct(r.get('b_rate'))} | "
                f"{float(r.get('delta_b_minus_a_pp') or 0):+.2f}pp | {ci} | "
                f"{r.get('mcnemar_exact_p')} | {r.get('a_only_n')}/{r.get('b_only_n')} |")

    L = []
    L.append("# §14.204 冻结2000图 G/I/J 解释质量、证据支撑与定位一致性离线评价报告\n")
    L.append(f"- 生成时间：{C.ts()}")
    L.append("- 分支 `codex/benchmark2000-inventory`；起点 `803756f2`；正式 Base `ff2f5370` 未改；main `a6138164` 未改；不合并 main；不修改 A–I/J 正式成绩、统一工作台或历史产物；不重跑模型/专家；不开展 SFT。")
    L.append("- 本报告所有解释完整性/具体性/空间一致性均为**自动/规则代理**，不是人工解释正确率；人工评分表全部空白 pending；AI 视觉预审只对8个典型案例并明确标注为 AI 预审，**不是独立人工审核**。\n")

    L.append("## 1. 数据、口径与可复现协议\n")
    L.append("- 数据：冻结 `dataset/benchmark2000_v1/` 2000 图（R800/G400/T650/E150；Real800/Fake1200；局部 Tampered800/Not tampered1200）；按 sample_id 关联 G/I/J 已有 records/traces/原回答/专家证据/预测区域/掩码/GT。")
    L.append("- G 主解释=`synthesis`（1963 有 synthesis / 37 无 synthesis 且为 SYSTEM_FAILURE/verdict_validation_failed；37 条单列，不用 report/reasoning 替代）；G 正式标签与预测区域复用 `project_prediction`（accepted 才计 formal；bbox 归一化0..1000，非J像素掩码）。I 主解释=`response_official`，无原生定位/局部标签（定位/预测一致性 N/A）。J 主解释=DTE-FDM 原始检测解释，MFLM 只输出 `[SEG]` 与像素掩码，按官方精确子串 `has not been tampered with` 路由。")
    L.append("- 完整规则、词典、否定/假设/排除判定、方位词与64×64栅格阈值（containment ≥0.60 明确一致 / 0.20–0.60 部分 / <0.20 明显矛盾）、多区域/大面积 caution、反事实场景、G证据审计和人工评分档位见 `EVALUATION_PROTOCOL_14204.md`；单元测试 `scripts/test_explanation_consistency_14204.py` 13/13 OK。")
    L.append("- 不按字符长度/关键词命中率构造综合解释质量总分；条件指标不跨覆盖率直接排名。\n")

    # Table 1
    L.append("## 2. 表1：G/I/J 解释完整性与具体性（全量分母与可用解释）\n")
    L.append("| 指标 | G 自主深判 | I FakeVLM | J FakeShield |")
    L.append("|---|---|---|---|")
    def qv(g, k):
        return fn((Q.get(g) or {}).get(k), 4)
    L.append(f"| 总样本 / 有解释 / 缺失 | {qv('G_auto_deep','n_total')} / {qv('G_auto_deep','n_available')} / {qv('G_auto_deep','n_missing')}（无synthesis） | {qv('I_fakevlm','n_total')} / {qv('I_fakevlm','n_available')} / {qv('I_fakevlm','n_missing')} | {qv('J_fakeshield','n_total')} / {qv('J_fakeshield','n_available')} / {qv('J_fakeshield','n_missing')} |")
    for label, k in [
        ("明确总体判断（严格解析）", "explicit_overall_judgment_rate"),
        ("任意明确判断（含局部/不确定）", "explicit_any_judgment_rate"),
        ("显式判断与正式标签一致率", "stated_verdict_matches_final_rate"),
        ("包含具体图片内容（对象/场景词）", "has_concrete_content_rate"),
        ("包含可疑对象/区域（阳性）或充分阴性说明", "has_suspicious_object_or_region_rate"),
        ("异常/正常现象描述或依据", "has_anomaly_or_normality_description_rate"),
        ("给出判断依据/证据", "has_basis_or_evidence_rate"),
        ("仅标签/套话代理", "label_only_proxy_rate"),
        ("其中严格仅标签 / 仅通用套话", "label_only_strict_proxy_rate"),
        ("空泛通用鉴伪术语代理", "vague_generic_only_proxy_rate"),
        ("具体对象+位置同句（代理）", "has_object_and_location_rate"),
        ("仅通用鉴伪术语（无对象/位置）", "generic_forensic_only_rate"),
        ("含可评价局部肯定异常方位代理", "has_reliable_spatial_affirmative_rate"),
        ("异常字符记录（原记录）", "record_abnormal_char_n"),
        ("重复记录（原记录）", "record_repetition_n"),
        ("截断记录（原记录）", "record_truncated_n"),
    ]:
        if k == "label_only_strict_proxy_rate":
            L.append(f"| {label} | {pct((Q.get('G_auto_deep') or {}).get('label_only_strict_proxy_rate'))} / {pct((Q.get('G_auto_deep') or {}).get('boilerplate_only_proxy_rate'))} | {pct((Q.get('I_fakevlm') or {}).get('label_only_strict_proxy_rate'))} / {pct((Q.get('I_fakevlm') or {}).get('boilerplate_only_proxy_rate'))} | {pct((Q.get('J_fakeshield') or {}).get('label_only_strict_proxy_rate'))} / {pct((Q.get('J_fakeshield') or {}).get('boilerplate_only_proxy_rate'))} |")
        elif k.endswith("_n"):
            L.append(f"| {label} | {qv('G_auto_deep',k)} | {qv('I_fakevlm',k)} | {qv('J_fakeshield',k)} |")
        else:
            L.append(f"| {label} | {pct((Q.get('G_auto_deep') or {}).get(k))} | {pct((Q.get('I_fakevlm') or {}).get(k))} | {pct((Q.get('J_fakeshield') or {}).get(k))} |")
    L.append("\n**完整性分层（在可用解释分母上）**\n")
    L.append("| 分层 | G | I | J |")
    L.append("|---|---|---|---|")
    for tier in ("complete_specific", "partial", "generic_forensic_only", "weak_or_vague", "label_only_or_boilerplate", "empty"):
        L.append(f"| {tier} | {pct(((Q.get('G_auto_deep') or {}).get('completeness_tier_rates') or {}).get(tier))} | {pct(((Q.get('I_fakevlm') or {}).get('completeness_tier_rates') or {}).get(tier))} | {pct(((Q.get('J_fakeshield') or {}).get('completeness_tier_rates') or {}).get(tier))} |")
    L.append("\n**具体性分层（在可用解释分母上）**\n")
    L.append("| 分层 | G | I | J |")
    L.append("|---|---|---|---|")
    for tier in ("specific_object_location_and_evidence", "specific_object_and_evidence", "specific_object_and_location",
                 "specific_object_only", "location_only", "generic_forensic_only", "label_only_or_boilerplate", "vague_or_other"):
        L.append(f"| {tier} | {pct(((Q.get('G_auto_deep') or {}).get('specificity_tier_rates') or {}).get(tier))} | {pct(((Q.get('I_fakevlm') or {}).get('specificity_tier_rates') or {}).get(tier))} | {pct(((Q.get('J_fakeshield') or {}).get('specificity_tier_rates') or {}).get(tier))} |")
    L.append("")

    # Table 2
    L.append("## 3. 表2：解释依据类型与模板化/重复性\n")
    L.append("| 依据类型（多标签，出现率） | G | I | J |")
    L.append("|---|---|---|---|")
    ev_names = [x[0] for x in C.EVIDENCE_TYPES]
    for e in ev_names:
        L.append(f"| {e} | {pct(((Q.get('G_auto_deep') or {}).get('evidence_types_rate') or {}).get(e))} | {pct(((Q.get('I_fakevlm') or {}).get('evidence_types_rate') or {}).get(e))} | {pct(((Q.get('J_fakeshield') or {}).get('evidence_types_rate') or {}).get(e))} |")
    L.append("\n| 模板/重复指标 | G | I | J |")
    L.append("|---|---|---|---|")
    for label, k in [
        ("原始文本全文本重复样本率", "raw_duplicate_sample_rate"),
        ("去模板文本全文本重复样本率", "detemplated_duplicate_sample_rate"),
        ("去模板文本唯一率", "detemplated_unique_rate"),
        ("含高频分句(≥5样本)样本率", "sample_has_common_clause_rate"),
        ("模板分句实例占比", "template_clause_instance_ratio"),
        ("成对字符4-gram Jaccard均值(抽3000对)", "pairwise_char4_jaccard_mean"),
        ("成对字符4-gram Jaccard中位/P90", "pairwise_char4_jaccard_median"),
        ("出现lighting/shadow/reflection样本率", "lighting_shadow_docs_rate"),
        ("仅通用光照/阴影/纹理且无对象/位置分句样本率", "lighting_shadow_generic_clause_docs_rate"),
    ]:
        if k == "pairwise_char4_jaccard_median":
            def pairv(g):
                t = T.get(g) or {}
                return f"{fn(t.get('pairwise_char4_jaccard_median'))}/{fn(t.get('pairwise_char4_jaccard_p90'))}"
            L.append(f"| {label} | {pairv('G_auto_deep')} | {pairv('I_fakevlm')} | {pairv('J_fakeshield')} |")
        else:
            L.append(f"| {label} | {pct((T.get('G_auto_deep') or {}).get(k))} | {pct((T.get('I_fakevlm') or {}).get(k))} | {pct((T.get('J_fakeshield') or {}).get(k))} |")
    L.append(f"\n- **重点核对 lighting/shadow 模板化**（分母：质量表为可用解释 G1963/I2000/J2000；模板表为去模板可用 G1963/I2000/J2000；配对表为共同n1963故J略为98.17%/57.0%）：J FakeShield 在 {pct((T.get('J_fakeshield') or {}).get('lighting_shadow_docs_rate'))} 的解释中出现光照/阴影类依据，其中 {pct((T.get('J_fakeshield') or {}).get('lighting_shadow_generic_clause_docs_rate'))} 样本至少含一个“仅通用光照/阴影/纹理等且无具体对象/位置”的分句（常见于其 Judgment basis 固定核查清单，且 top lighting clause 实例高达 {(T.get('J_fakeshield',{}).get('top_lighting_clauses') or [{}])[0].get('count')} 次）；I FakeVLM 为 {pct((T.get('I_fakevlm') or {}).get('lighting_shadow_docs_rate'))} / {pct((T.get('I_fakevlm') or {}).get('lighting_shadow_generic_clause_docs_rate'))}，G 为 {pct((T.get('G_auto_deep') or {}).get('lighting_shadow_docs_rate'))} / {pct((T.get('G_auto_deep') or {}).get('lighting_shadow_generic_clause_docs_rate'))}。因此“光照/阴影高频出现”在 J 上最明显，I 也有一定比例但远低于 J，G 主要表现为结合具体对象的视觉描述/证据转述。去模板后 G 与 J 全文本唯一率均 {pct((T.get('G_auto_deep') or {}).get('detemplated_unique_rate'))}/{pct((T.get('J_fakeshield') or {}).get('detemplated_unique_rate'))}（注意：表2句级模板指标对J为0，是因为J每条完整句都含具体对象/场景故全句唯一；但细分lighting/判定子句计数显示固定lighting模板重复157次、成对4-gram Jaccard均值{fn((T.get('J_fakeshield') or {}).get('pairwise_char4_jaccard_mean'))}为三组最高，且{pct((T.get('J_fakeshield') or {}).get('lighting_shadow_generic_clause_docs_rate'))}样本含通用lighting无对象/位置分句，因此不能据句级模板0推断J无模板化，需结合细分模板审计与人工审阅），I 去模板后唯一率仅{pct((T.get('I_fakevlm') or {}).get('detemplated_unique_rate'))}、重复样本率{pct((T.get('I_fakevlm') or {}).get('detemplated_duplicate_sample_rate'))}、模板分句实例占比{pct((T.get('I_fakevlm') or {}).get('template_clause_instance_ratio'))}，存在明显固定套话/重复模板；原始文本重复率 I {pct((T.get('I_fakevlm') or {}).get('raw_duplicate_sample_rate'))} 主要由固定句式/套话造成。")
    top_parts = []
    for gl in ("G_auto_deep", "I_fakevlm", "J_fakeshield"):
        t = T.get(gl) or {}
        tc = t.get("top_clauses") or []
        tl = t.get("top_lighting_clauses") or []
        top_parts.append(f"{gl}: top_clauses 计数={[x.get('count') for x in tc[:3]]}，top_lighting 计数={[x.get('count') for x in tl[:3]]}")
    L.append("- 代表性高频/模板分句计数（完整文本见 template_repetition_summary.json）：" + "；".join(top_parts) + "。I 最高频模板为 `although it does not show obvious artifacts or direct signs of composition ...`（86次）；J 最高频 lighting 模板为 `lighting the lighting on the tampered area does not match the rest of the image`（157次）；G 去模板后无完全重复分句（计数均1），但固定开头/专家分数句式仍需人工审阅。\n")

    # Table 3
    L.append("## 4. 表3：解释与GT空间一致性（Explanation–GT）及可评价覆盖率\n")
    L.append("| 组 | 子集 | 分母 | 可评价局部空间代理 | 覆盖率 | 明确一致 | 部分一致 | 明显矛盾 | 可评价条件一致率 |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for gl in ("G_auto_deep", "I_fakevlm", "J_fakeshield"):
        for sub in ("edited_800", "primary_783"):
            x = ((GT.get(gl) or {}).get(sub) or {})
            L.append(f"| {gl} | {sub} | {x.get('n')} | {x.get('evaluable_n')} | {pct(x.get('evaluable_rate'))} | {x.get('consistent_n')} | {x.get('partial_n')} | {x.get('contradictory_n')} | {pct(x.get('consistent_rate_evaluable'))} |")
    L.append("\n- GT阴性（R/G无编辑区域）补充：明确肯定局部异常代理的样本记为 `contradicts_gt_no_edit`，明确阴性说明记为 `consistent_negative`。全2000状态计数：")
    for gl in ("G_auto_deep", "I_fakevlm", "J_fakeshield"):
        x = ((GT.get(gl) or {}).get("all_2000") or {})
        sc = x.get("status_counts") or {}
        L.append(f"  - {gl}: contradicts_gt_no_edit={sc.get('contradicts_gt_no_edit',0)}, affirmative_global_or_unmapped_on_negative_gt={sc.get('affirmative_global_or_unmapped_on_negative_gt',0)}, consistent_negative={sc.get('consistent_negative',0)}, no_reliable_local_mention={sc.get('no_reliable_local_mention',0)}, missing_explanation={sc.get('missing_explanation',0)}。")
    L.append(f"- I FakeVLM 仅在文字明确给出可解析局部方位时进入辅助空间代理（仅 {pct((GT.get('I_fakevlm',{}).get('edited_800') or {}).get('evaluable_rate'))} edited800 / {pct((GT.get('I_fakevlm',{}).get('primary_783') or {}).get('evaluable_rate'))} primary783），其条件一致率高不能外推到全量；J 可评价覆盖率 {pct((GT.get('J_fakeshield',{}).get('primary_783') or {}).get('evaluable_rate'))} primary783，G {pct((GT.get('G_auto_deep',{}).get('primary_783') or {}).get('evaluable_rate'))}（Synthesis 完整且明确局部肯定+方位可解析的样本较少，另有37条无synthesis）。条件一致率不可跨覆盖率直接排名。\n")

    # Table 4
    L.append("## 5. 表4：G/J 解释与自身预测区域一致性（Explanation–Prediction）\n")
    L.append("| 组 | 子集 | 预测存在 | 可评价空间代理 | 明确一致 | 部分一致 | 明显矛盾 | 文字阴性但预测存在 | 文字肯定但无预测 | 其他（未映射/全局/不确定/缺失） |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for gl in ("G_auto_deep", "J_fakeshield"):
        for sub in ("all_2000", "edited_800", "primary_783"):
            x = ((PR.get(gl) or {}).get(sub) or {})
            sc = x.get("status_counts") or {}
            other = sum(v for k, v in sc.items() if k not in ("consistent", "partial", "contradictory",
                                                               "text_negative_but_prediction_present",
                                                               "text_affirmative_but_no_prediction"))
            L.append(f"| {gl} | {sub} | {x.get('prediction_present_n')} | {x.get('evaluable_n')} | {x.get('consistent_n')} | {x.get('partial_n')} | {x.get('contradictory_n')} | {sc.get('text_negative_but_prediction_present',0)} | {sc.get('text_affirmative_but_no_prediction',0)} | {other} |")
    gpr = ((PR.get('G_auto_deep') or {}).get('all_2000') or {}); jpr = ((PR.get('J_fakeshield') or {}).get('all_2000') or {})
    gsc = gpr.get('status_counts') or {}; jsc = jpr.get('status_counts') or {}
    L.append(f"\n- I FakeVLM：2000/2000 `N/A_no_native_localization`。G 全2000主要状态：一致{gpr.get('consistent_n')}/部分{gpr.get('partial_n')}/矛盾{gpr.get('contradictory_n')}（可评价{gpr.get('evaluable_n')}，另 target_missing={gsc.get('target_missing',0)}）；文字阴性但预测存在{gsc.get('text_negative_but_prediction_present',0)}；文字肯定但无预测{gsc.get('text_affirmative_but_no_prediction',0)}；`affirmative_local_unmapped_with_prediction`={gsc.get('affirmative_local_unmapped_with_prediction',0)}、`affirmative_global_vs_prediction`={gsc.get('affirmative_global_vs_prediction',0)}。J 全2000：一致{jpr.get('consistent_n')}/部分{jpr.get('partial_n')}/矛盾{jpr.get('contradictory_n')}（可评价{jpr.get('evaluable_n')}，另 target_missing={jsc.get('target_missing',0)}）；文字阴性但预测存在{jsc.get('text_negative_but_prediction_present',0)}；文字肯定但无预测{jsc.get('text_affirmative_but_no_prediction',0)}。")
    L.append("\n**配对比较（同图，Δ=后组−前组；Δ>0表示后组更高）**\n")
    L.append("| 指标 | 配对 | n | 基础→对照 | Δ | 95%CI(pp) | McNemar p | a_only/b_only |")
    L.append("|---|---|---|---|---|---|---|---|")
    for dim, metric, pair, lab in [
        ("explanation_prediction_all_2000", "pred_present", "G_auto_deep_vs_J_fakeshield", "预测存在率 G→J"),
        ("explanation_prediction_all_2000", "pred_consistent_all_denom", "G_auto_deep_vs_J_fakeshield", "全分母预测一致 G→J"),
        ("explanation_prediction_all_2000", "pred_contradictory_all_denom", "G_auto_deep_vs_J_fakeshield", "全分母预测矛盾 G→J"),
        ("explanation_prediction_primary_783", "pred_consistent_all_denom", "G_auto_deep_vs_J_fakeshield", "primary783全分母一致 G→J"),
        ("explanation_prediction_primary_783", "text_affirmative_but_no_prediction", "G_auto_deep_vs_J_fakeshield", "文字肯定无预测 G→J"),
        ("explanation_gt_primary_783", "gt_consistent_all_denom", "G_auto_deep_vs_J_fakeshield", "GT全分母一致 G→J"),
        ("explanation_gt_primary_783", "gt_contradictory_all_denom", "G_auto_deep_vs_J_fakeshield", "GT全分母矛盾 G→J"),
        ("explanation_gt_primary_783", "gt_spatial_evaluable", "G_auto_deep_vs_J_fakeshield", "GT可评价覆盖 G→J"),
    ]:
        ln = paired_line(dim, metric, pair, lab)
        if ln: L.append(ln)
    L.append("\n- 注：`primary783` 配对检验的 n=769（非783），因配对仅保留三组共同可用样本，primary783 中 G 有14条无 synthesis，未进入三组配对；各表单的覆盖率/一致率分母仍按各自 actual 分母（G可用1963、I/J2000、primary783各783）。")
    L.append("")

    # Table 5
    # Table 5
    L.append("## 6. 表5：G/J 定位性能与解释一致性交叉（primary783）\n")
    L.append("- Prediction–GT 正式定位沿用 §14.200/§14.203（primary783，预测Any/均值/命中均来自冻结正式分析）：G final_prediction predictedAny 225、bbox IoU **0.1642** / mask IoU **0.1395**、hit bbox 187(23.88%) / hit mask 193(24.65%)；J final_mask predictedAny 391、bbox IoU **0.1912** / mask IoU **0.1583**、hit bbox 262(33.46%) / hit mask 210(26.82%)。本轮不修改正式定义，只加入解释一致性的自动代理交叉。")
    L.append("\n| 组 | primary783 | 高maskIoU≥0.5 | 高IoU但解释阴性/矛盾/仅标签代理 | Explanation–Pred命题一致且预测与GT均低 | 文字阴性但预测存在 | 文字肯定但无预测 |")
    L.append("|---|---|---|---|---|---|---|")
    for gl in ("G_auto_deep", "J_fakeshield"):
        x = CS.get(gl) or {}
        L.append(f"| {gl} | {x.get('n')} | {x.get('high_iou_ge_0.5_n')} | {x.get('high_iou_but_explanation_negative_or_contradictory_n')} | {x.get('explanation_pred_consistent_but_both_gt_low_n')} | {x.get('text_negative_but_prediction_present_n')} | {x.get('text_affirmative_but_no_prediction_n')} |")
    L.append("\n- primary783 Explanation–GT代理状态 × 预测命中（bbox IoU≥0.1）：")
    for gl in ("G_auto_deep", "J_fakeshield"):
        combos = ((CS.get(gl) or {}).get("combo_gt_status_x_loc_hit_bbox") or {})
        L.append(f"  - {gl}: " + "；".join(f"{k}={v}" for k, v in sorted(combos.items())))
    L.append("- 典型组合（自动代理，非人工语义）：G/J均存在“预测命中但文字方位/对象错误”“文字-自身预测矛盾”“解释-预测一致但二者均偏离GT”等；例如 G 8c4b、J a501/c635（详见第10节AI预审与典型集）。\n")

    # Table 6
    L.append("## 7. 表6：分层结果（真值组 / 内容 / 数据集；CSV见 explanation_by_stratum.csv）\n")
    def strat_rows(dim, values=None):
        rows = [r for r in strat if r.get("dimension") == dim]
        if values:
            rows = [r for r in rows if r.get("stratum") in values]
        return rows
    for dim, title, vals in [("truth_group", "按真值组 R/G/T/E", ["R", "G", "T", "E"]),
                             ("content_class", "按6内容类", None)]:
        L.append(f"\n**{title}**\n")
        L.append("| 分层 | 组 | n/可用 | 明确判断 | 具体内容 | 对象+位置 | 仅标签/套话 | lighting/shadow | GT一致(edited) | GT可评价率 |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for r in strat_rows(dim, vals):
            edn = int(r.get("edited_n") or 0)
            if edn > 0:
                gt_cell = f"{r.get('gt_edited_consistent_n')}/{edn}"
                ev_rate = pct((float(r.get('gt_edited_consistent_n') or 0)+float(r.get('gt_edited_partial_n') or 0)+float(r.get('gt_edited_contradictory_n') or 0))/edn)
            else:
                gt_cell = "N/A(无edited样本)"
                ev_rate = "N/A"
            L.append(f"| {r.get('stratum')} | {r.get('group')} | {r.get('n')}/{r.get('n_available')} | {pct(r.get('explicit_any_judgment_rate'))} | {pct(r.get('has_concrete_content_rate'))} | {pct(r.get('object_and_location_rate'))} | {pct(r.get('label_only_proxy_rate'))} | {pct(r.get('lighting_shadow_any_rate'))} | {gt_cell} | {ev_rate} |")
    L.append("\n**数据集极值/覆盖（按组；完整18数据集分层见CSV）**\n")
    dsrows = strat_rows("dataset")
    for gl in ("G_auto_deep", "I_fakevlm", "J_fakeshield"):
        gr = [r for r in dsrows if r.get("group") == gl]
        if gr:
            best = max(gr, key=lambda r: float(r.get("explicit_any_judgment_rate") or 0))
            worst = min(gr, key=lambda r: float(r.get("has_concrete_content_rate") or 0))
            L.append(f"- {gl}: 具体内容率最高 {best.get('stratum')} {pct(best.get('has_concrete_content_rate'))}；最低 {worst.get('stratum')} {pct(worst.get('has_concrete_content_rate'))}。")
    L.append("")

    # Table 7
    L.append("## 8. 表7：FakeShield 94 条路由异常独立复核与反事实分析\n")
    L.append(f"- 独立复算：异常 **{rsub.get('n')}** 条（DTE解析Real且未含精确跳串 `has not been tampered with`，官方路由仍进入MFLM）。分类：真实阴性表达未命中固定短语 **{rsub.get('classification_counts',{}).get('negative_expression_missing_fixed_phrase')}** 条；否定直拍/数字插画 `rather than a photograph taken directly by a camera` 等 **{rsub.get('classification_counts',{}).get('negated_camera_direct_illustration')}** 条；条件/假设决策 {rsub.get('classification_counts',{}).get('conditional_or_hypothetical_decision',0)} 条。真值组 R/G/T/E = {rsub.get('truth_group_counts')}。")
    L.append(f"- MFLM实际输入：94/94 含固定前缀 `This photo has been tampered.`（与DTE阴性原文冲突 {rsub.get('mflm_input_prefix_conflict_n')}/94），94/94 含完整DTE描述；状态 valid_nonempty_mask 87 / empty_mask 7。")
    L.append(f"- 掩码/误报：非空掩码87、空7；对未编辑真值（R/G）产生非空局部误报 **{rsub.get('local_mask_false_positive_unedited_n')}** 条；23条真实编辑（T/E）全部非空，Mask IoU均值 **{fn(rsub.get('true_edit_iou_mask_mean'),6)}**、最高 **{fn(rsub.get('true_edit_iou_mask_max'),6)}**，完全无交集(IoU=0) **{rsub.get('true_edit_iou_mask_zero_n')}** 条，hit_mask(≥0.1) {rsub.get('true_edit_hit_mask_n')} 条，bbox IoU均值 {fn(rsub.get('true_edit_iou_bbox_mean'),6)}。")
    L.append("- 与本地预审数字独立对照：94条总数/88+6分类/46R-25G-15T-8E/87非空-7空/64条未编辑局部误报/23条真实编辑掩码/mean≈0.0094/max≈0.1245 均复现；`与GT完全无交集`按严格 IoU=0 独立复算为 **10** 条（若按极小阈值/交集像素统计可能为11，见 route94_detail.csv 逐条 mask/pixel 值，报告不强行采用预设11）。\n")
    L.append("**反事实场景（仅用既有输出；不生成新掩码；S0 与 §14.203 正式成绩完全一致）**\n")
    L.append("| 场景 | 改动样本 | 总体Acc | 总体MacroF1 | 局部文字P/R/F1 | 局部文字FP | 掩码严格P/R/F1 | 掩码FP | 掩码SF | 掩码Acc | primary783预测Any | bboxIoU | maskIoU | hit bbox/mask |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in route_sc:
        L.append(f"| {r['scenario']} | {r.get('changed_ids_n')} | {r.get('overall_accuracy')} | {r.get('overall_macro_f1')} | {r.get('local_text_precision')}/{r.get('local_text_recall')}/{r.get('local_text_f1')} | {r.get('local_text_fp')} | {r.get('local_mask_precision')}/{r.get('local_mask_recall')}/{r.get('local_mask_f1')} | {r.get('local_mask_fp')} | {r.get('local_mask_sf')} | {r.get('local_mask_accuracy')} | {r.get('primary783_predicted_any_n')} | {r.get('primary783_bbox_iou_mean')} | {r.get('primary783_mask_iou_mean')} | {r.get('primary783_hit_bbox_n')}/{r.get('primary783_hit_mask_n')} |")
    L.append("\n- 解读：若按已有DTE解析标签作反事实（S1，94条全部跳过），掩码严格局部FP从499降至435（−64）、SF 14→7、准确率0.548→0.572、precision 0.4492→0.4689，但recall 0.5088→0.4800、F1 0.4771→0.4744（因同时失去23条真实编辑TP，且其中仅1条命中mask IoU≥0.1），定位仅小幅下降（bbox IoU 0.1912→0.1888，mask 0.1583→0.1580，hit bbox 262→255，预测Any 391→368）。把6条否定直拍/插画歧义作为篡改阳性后（S2）总体Acc由0.587→0.589（净+4正确：5条Fake样本[4条G+1条T]由错变对、1条Real样本由对变错，详见 route94_detail.csv 中 anomaly_category=negated_camera_direct_illustration 的6条），局部文字FP 440→446、F1 0.4748→0.4730，掩码FP 435→441、F1 0.4744→0.4726；S2b仅改标签继续使用官方掩码则定位不变。**结论**：94条路由异常对总体Acc和全局定位均值影响有限（官方与反事实差约0~1.2pp/若干FP），但造成64条未编辑局部FP和23条真实编辑低IoU错误掩码，是机制/逐案层面的明显缺陷，不能用均值掩盖。")
    L.append("- 机制区分：88条为模型真实阴性表达但未写官方固定短语，官方字符串路由漏跳过；6条为否定直拍/插画表达被统一解析器按 `neg_camera_direct` 解析为Real（模型在描述非直拍/插画而非真实照片）；非MFLM/解析器共同责任不同；MFLM固定前缀 `This photo has been tampered.` 又在94/94与DTE阴性文字冲突，驱使其生成掩码。\n")

    # Table 8
    L.append("## 9. 表8：G 专家证据可追溯性与 reasoning→report→synthesis 传递\n")
    sf = gs.get("sample_flags", {})
    L.append("| 审计项 | 结果（n=2000，除注明） |")
    L.append("|---|---|")
    L.append(f"| 有 synthesis / report / reasoning | {sf.get('synthesis_present_n')} / {sf.get('report_present_n')} / {sf.get('reasoning_present_n')} |")
    for label, k in [
        ("executed_order 与 evidence_audit measured flags 一致", "order_eq_audit_flags_n"),
        ("trace evidence source 与 executed_order 一致", "chain_eq_order_n"),
        ("Ledger 独立检查命中样本（任意finding）", "ledger_findings_samples_n"),
        ("Ledger defect 级命中样本", "ledger_defect_samples_n"),
        ("未测量工具写成已测量（独立规则样本数）", "unmeasured_written_as_measured_samples_n"),
        ("已测量工具写成未测量（独立规则样本数）", "measured_written_as_unmeasured_samples_n"),
        ("证据ID缺失样本", "evidence_id_missing_samples_n"),
        ("候选ID缺失样本", "candidate_id_missing_samples_n"),
        ("独立数值引用含不可支持值样本（近似匹配）", "numeric_unsupported_citation_samples_n"),
        ("accepted suspicious_regions 样本/总区域", "accepted_region_samples_n"),
        ("accepted区域与evidence_audit候选bbox精确匹配样本/总区域", "accepted_region_candidate_exact_samples_n"),
        ("accepted区域引用证据ID来源与候选source不匹配样本", "accepted_region_source_mismatch_samples_n"),
        ("accepted区域reason数值不可支持样本", "accepted_region_reason_numeric_unsupported_samples_n"),
        ("synthesis方位与最终区域方位disjoint样本", "synthesis_final_region_direction_disjoint_samples_n"),
        ("无强候选却出现强证据/强候选肯定宣称（任字段样本；分字段见下）", "strong_claim_without_strong_candidate_samples_n"),
        ("强候选样本数 / 无强候选样本数", "has_strong_candidate_samples_n"),
        ("独立统计无强候选但final Tampered样本（对比既有129）", "no_strong_candidate_but_final_tampered_independent_n"),
        ("既有 weak_evidence_over_adoption 样本", "existing_weak_evidence_over_adoption_samples_n"),
        ("既有 strong_hit_not_adopted 样本", "existing_strong_hit_not_adopted_samples_n"),
        ("多来源候选样本 / per-source bbox低重叠被合并", "multi_source_candidates_samples_n"),
    ]:
        val = sf.get(k)
        if k == "accepted_region_samples_n":
            L.append(f"| {label} | {val} / {sf.get('accepted_regions_total_n')} |")
        elif k == "accepted_region_candidate_exact_samples_n":
            L.append(f"| {label} | {val} / {sf.get('accepted_region_candidate_exact_total_n')} |")
        elif k == "accepted_region_source_mismatch_samples_n":
            L.append(f"| {label} | {val} |")
        elif k == "multi_source_candidates_samples_n":
            L.append(f"| {label} | {val} / {sf.get('multi_source_low_overlap_merged_samples_n')} |")
        elif k == "has_strong_candidate_samples_n":
            L.append(f"| {label} | {val} / {2000 - int(val or 0)} |")
        else:
            L.append(f"| {label} | {val} |")
    L.append(f"\n- **证据引用与数值**：Ledger检查共命中 {sum((gs.get('ledger_finding_kinds') or {}).values())} 条（样本{sf.get('ledger_findings_samples_n')}，defect样本{sf.get('ledger_defect_samples_n')}）：{gs.get('ledger_finding_kinds')}。独立数值引用审计：共 {gs.get('numeric_citation_audit_total',{}).get('citations_n')} 次工具数值引用，其中直接可支持 {gs.get('numeric_citation_audit_total',{}).get('supported_n')}、阈值/区间可支持 {gs.get('numeric_citation_audit_total',{}).get('threshold_supported_n')}、不可支持 {gs.get('numeric_citation_audit_total',{}).get('unsupported_n')}（约0.36%）；但Ledger指出的归属/字段/方向/比较错误更重要（例如把candidate area_fraction说成response、把TruFor值归给PIM等）。证据ID/候选ID缺失均为0；accepted区域中359/362样本至少一个精确候选匹配（373/376区域），2条区域把PIM证据ID挂在仅TruFor来源候选上（source mismatch），reason数值无不可支持项。")
    L.append(f"- **强/弱证据**：candidate_adoption_summary 强候选未采纳样本139（独立候选级：强候选样本378，既有 strong_hit_not_adopted 41、strong_fp_wrongly_adopted 114、weak_evidence_over_adoption 131、合理弃权77、视觉-专家冲突1354）；独立无强候选但final Tampered 120（与summary 129略差源于strong candidate定义/样本聚合口径，均已列明）。强证据/强候选肯定宣称但无强候选的样本中，按字段：reasoning {sc_fields.get('reasoning',0)}、synthesis {sc_fields.get('synthesis',0)}、report {sc_fields.get('report',0)}；对外 synthesis/report 仍需人工逐条复核（规则代理可能包含讨论阈值/可靠性等级语句）。多来源候选100样本、per-source bbox低重叠合并0，未见明显跨专家异位合并。")
    L.append(f"- **阶段传递（文本级保留/变化，非模型上下文唯一来源）**：reasoning→report 适用{((gtr.get('reasoning_to_report') or {}).get('n_applicable'))}：测量工具未在report出现的样本率 {pct(((gtr.get('reasoning_to_report') or {}).get('rates') or {}).get('measured_tools_lost_sample_rate'))}、数值丢失样本率 {pct(((gtr.get('reasoning_to_report') or {}).get('rates') or {}).get('numeric_lost_sample_rate'))}、方向变化率 {pct(((gtr.get('reasoning_to_report') or {}).get('rates') or {}).get('direction_changed_sample_rate'))}；report→synthesis 适用{((gtr.get('report_to_synthesis') or {}).get('n_applicable'))}：工具丢失率 {pct(((gtr.get('report_to_synthesis') or {}).get('rates') or {}).get('measured_tools_lost_sample_rate'))}、数值丢失率 {pct(((gtr.get('report_to_synthesis') or {}).get('rates') or {}).get('numeric_lost_sample_rate'))}、方向变化率 {pct(((gtr.get('report_to_synthesis') or {}).get('rates') or {}).get('direction_changed_sample_rate'))}、新增无来源事实样本数 {(gtr.get('report_to_synthesis') or {}).get('samples_new_unsupported_fact_n')}；阶段显式判断矛盾(report vs synthesis) {(gtr.get('report_to_synthesis') or {}).get('samples_verdict_contradiction_n')}。说明：G的report是短摘要，synthesis会从完整调查上下文重述数值/方向，因此“report缺少数值”不等于synthesis遗失；但synthesis中出现36样本不可支持新数值/事实，且合成文本方向与最终区域方位disjoint 69/362有区域样本（19.1%），需要人工核对。I/J无独立专家链，表8相关指标N/A，不能把无工具调用记为解释错误。\n")

    # Table 9
    L.append("## 10. 表9：典型问题集、随机代表集与AI预审/人工待审\n")
    ic = issue.get("counts_by_category", {})
    L.append(f"- 典型问题集（与随机200分开统计，不混入代表集总体人工质量）：共 {issue.get('n_rows')} 行 / {issue.get('n_unique_samples')} 个唯一样本；与随机200重叠 {issue.get('overlap_with_review_200_n')} 个（已逐条标记 `in_review_200`，未从随机集删除）。类别计数：{ic}。")
    L.append(f"- 代表性随机抽样：fixed seed={r200m.get('seed')}，n={r200m.get('n')}，R/G/T/E={r200m.get('truth_group_counts')}；覆盖数据集 {r200m.get('dataset_coverage_n')}/{r200m.get('datasets_total')}（missing={r200m.get('datasets_missing')}），内容类 {r200m.get('content_coverage_n')}/{r200m.get('contents_total')}（missing={r200m.get('contents_missing')}）；样本清单见 `analysis/review_samples_200.json` 与 `analysis/review_samples_200.csv` 以及增量包。")
    L.append(f"- AI 视觉预审：{len(ai_reviews)} 个典型案例（Claude Code 查看已冻结原图/GT/预测叠加；明确标记 AI 预审，**不是独立人工审核**）；人工评分表 `review_delta/csv/human_review_random200_blank.csv`（{integ.get('human_review_random200_rows')}行）与 `human_review_issue_cases_blank.csv`（{integ.get('human_review_issue_rows')}行）全部字段空白 pending。")
    L.append("\n| 案例 | 类别 | G/I/J | AI观察摘要（AI预审，非人工金标） |")
    L.append("|---|---|---|---|")
    for r in ai_reviews:
        L.append(f"| {r.get('sample_id')} | {','.join(r.get('categories') or [])} | {r.get('group_under_review','')} | {str(r.get('visual_observation',''))[:260].replace('|','/')} |")
    L.append("\n- 自动典型案例表（含代表案例原文与系统并排）见 `audit/typical_cases_full.json/csv`、各类别在 `review_delta/data/issue_cases.json`；代表案例样本的原始文本/预测区域/GT代理统计均在增量数据包。\n")

    # Paired explanation stats table
    L.append("## 11. 配对统计（解释质量/一致性，同图配对）\n")
    L.append("| 指标 | 配对 | n | 基础→对照 | Δpp | 95%CI(pp) | McNemar p | a_only/b_only |")
    L.append("|---|---|---|---|---|---|---|---|")
    for dim, metric, pair, lab in [
        ("explanation_quality", "explicit_any_judgment", "G_auto_deep_vs_J_fakeshield", "明确判断 G→J"),
        ("explanation_quality", "has_concrete_content", "G_auto_deep_vs_J_fakeshield", "具体内容 G→J"),
        ("explanation_quality", "has_object_and_location", "G_auto_deep_vs_J_fakeshield", "对象+位置 G→J"),
        ("explanation_quality", "label_only_proxy", "G_auto_deep_vs_I_fakevlm", "仅标签/套话 G→I"),
        ("explanation_quality", "has_concrete_content", "I_fakevlm_vs_J_fakeshield", "具体内容 I→J"),
        ("explanation_quality", "has_object_and_location", "I_fakevlm_vs_J_fakeshield", "对象+位置 I→J"),
        ("explanation_quality", "lighting_shadow_any", "G_auto_deep_vs_J_fakeshield", "lighting/shadow G→J"),
        ("explanation_quality", "lighting_shadow_generic_clause", "G_auto_deep_vs_J_fakeshield", "通用lighting分句 G→J"),
        ("explanation_quality", "lighting_shadow_any", "I_fakevlm_vs_J_fakeshield", "lighting/shadow I→J"),
    ]:
        ln = paired_line(dim, metric, pair, lab)
        if ln: L.append(ln)
    L.append("\n- 说明：G 的配对分母为 G有synthesis且与I/J同图可比的1963张（explicit/quality指标），故所有配对n≤1963；GT/Pred配对分母按子集与共同可评价/全分母分别给出（见CSV）。不带删除/换样。\n")

    # Deliverables / validation
    L.append("## 12. 交付物、工作台增量与校验\n")
    L.append(f"- 目录：`sft_data/benchmark2000_explanation_consistency_14204_20261230/`，含 REQUIRED：`REPORT_14204.md`、`EXECUTIVE_SUMMARY_14204.md`、`EVALUATION_PROTOCOL_14204.md`、`analysis/`、`audit/`、`review_delta/`。")
    L.append(f"- 增量工作台数据 `review_delta/`：JSON/CSV/file:// JS；2000样本、40,885逐句mentions、94路由审计、G证据审计、随机200、典型问题集{issue.get('n_unique_samples')}唯一/{issue.get('n_rows')}行、AI预审{len(ai_reviews)}、人工空白表{int(integ.get('human_review_random200_rows') or 0)+int(integ.get('human_review_issue_rows') or 0)}行（200+{integ.get('human_review_issue_rows')}）；资源引用缺失 **{integ.get('resource_refs_missing_n')}**；仅新增G最终区域叠加 {integ.get('n_g_final_overlays')} 张，未重复打包原图/GT/专家热图；ZIP `review_delta_14204.zip` **{integ.get('zip',{}).get('bytes')} B**，SHA256 `{integ.get('zip',{}).get('sha256')}`；字段说明 `review_delta/FIELD_SCHEMA_14204.md`，资源映射 `review_delta/data/resource_map.json`。")
    L.append("- 可复现脚本：`scripts/explanation_consistency_14204_common.py`、`scripts/test_explanation_consistency_14204.py`（13/13 OK）、`scripts/analyze_explanations_14204.py`、`scripts/audit_j_route_14204.py`、`scripts/audit_g_evidence_14204.py`、`scripts/build_review_delta_14204.py`、`scripts/render_report_14204.py`、`scripts/finalize_docs_14204.py`。")
    L.append("- 边界：未修改正式 Base/运行时/权重/阈值/提示词，未改 A–J 正式成绩、原有工作台或历史数据；未重跑模型/专家；未 SFT；未合并 main；大数据保留云端。\n")

    # Limitations
    L.append("## 13. 局限与人工待审声明\n")
    L.append("1. 本报告全部为自动/规则代理：对象/方位/依据词典、否定/假设/排除、空间 containment 栅格均为可复现近似；语义层面的“解释正确/证据支持结论/对象准确”必须由独立视觉人工审核确认，当前人工字段全 blank pending。")
    L.append("2. G 37条无 synthesis 的样本仅单列，未以 report/reasoning 静默替代；G report/reasoning 为内部文本诊断，阶段传递是文本级比较而非模型唯一输入链证明。")
    L.append("3. I 无原生定位，Explanation–GT 仅在可解析局部方位时做辅助（覆盖率约5%），其余定位/预测指标 N/A；I 的解释规则恢复含语言边界/模板误判。")
    L.append("4. J DTE 为英文模板化清单式回答，光照/阴影等依据词高频出现；MFLM 只输出 [SEG]，其原始输出不含语义解释；94条路由异常与6条解析歧义已独立复核，反事实不生成新掩码、不覆盖正式成绩。")
    L.append("5. 多区域/大面积目标、方向词指代不明、前景/背景深度词均已单列或排除出可评价空间代理；空间代理不能替代真实像素IoU；高IoU≠解释可靠。")
    L.append("6. AI预审仅看已有缩略/叠加图的8个案例，不是独立人工金标；典型问题集与随机200重叠53个但分开统计。\n")

    # 8 questions
    def sc_of(g, sub="all_2000"):
        return ((PR.get(g) or {}).get(sub) or {}).get("status_counts") or {}
    gpred = sc_of("G_auto_deep"); jpred = sc_of("J_fakeshield")
    gpred_sub = ((PR.get("G_auto_deep") or {}).get("all_2000") or {})
    jpred_sub = ((PR.get("J_fakeshield") or {}).get("all_2000") or {})
    gp = prow("explanation_quality", "has_object_and_location", "G_auto_deep_vs_J_fakeshield") or {}
    gq = Q.get("G_auto_deep") or {}; iq = Q.get("I_fakevlm") or {}; jq = Q.get("J_fakeshield") or {}
    gtq = T.get("G_auto_deep") or {}; itq = T.get("I_fakevlm") or {}; jtq = T.get("J_fakeshield") or {}
    ggt = (GT.get("G_auto_deep") or {}).get("primary_783") or {}
    jgt = (GT.get("J_fakeshield") or {}).get("primary_783") or {}
    ggt8 = (GT.get("G_auto_deep") or {}).get("edited_800") or {}
    jgt8 = (GT.get("J_fakeshield") or {}).get("edited_800") or {}
    igt8 = (GT.get("I_fakevlm") or {}).get("edited_800") or {}
    pj_obj = prow("explanation_quality", "has_object_and_location", "G_auto_deep_vs_J_fakeshield") or {}
    pj_light = prow("explanation_quality", "lighting_shadow_any", "G_auto_deep_vs_J_fakeshield") or {}
    pj_gt_both = prow("explanation_gt_primary_783_both_evaluable", "gt_consistent_among_both_evaluable", "G_auto_deep_vs_J_fakeshield") or {}
    pj_gt_all = prow("explanation_gt_primary_783", "gt_consistent_all_denom", "G_auto_deep_vs_J_fakeshield") or {}
    pj_gt_cov = prow("explanation_gt_primary_783", "gt_spatial_evaluable", "G_auto_deep_vs_J_fakeshield") or {}
    rsub2 = rsub
    s01 = sc_by_name.get("S1_parsed_negative_counterfactual_skip_all_94", {})
    s02 = sc_by_name.get("S2_ambiguity6_as_tampered_enter_other88_skip", {})
    gsflags = gs.get("sample_flags") or {}
    gnum = gs.get("numeric_citation_audit_total") or {}
    gcross = gs.get("candidate_adoption_crosscheck") or {}
    grt = gtr.get("reasoning_to_report") or {}
    r2s = gtr.get("report_to_synthesis") or {}
    L.append("## 14. 对 14.204.md 结尾 8 个问题的回答\n")
    L.append(f"1. **三组解释各自优势和主要问题？** G（自主深判）：优势是解释最完整/具体，可用1963中 {pct(gq.get('explicit_any_judgment_rate'))} 给出任意明确判断、{pct(gq.get('has_concrete_content_rate'))} 含具体对象、{pct(gq.get('has_object_and_location_rate'))} 对象+位置同句、{pct(gq.get('has_basis_or_evidence_rate'))} 有依据、仅标签{fn(gq.get('label_only_proxy_rate'))}、去模板重复{fn(gtq.get('detemplated_duplicate_sample_rate'))}/唯一率{pct(gtq.get('detemplated_unique_rate'))}；有独立专家证据可追溯（证据ID/候选ID缺失0、数值引用直接+阈值可支持{int((gnum.get('supported_n') or 0))+(int(gnum.get('threshold_supported_n') or 0))}/{gnum.get('citations_n')}、accepted区域候选bbox精确匹配{gsflags.get('accepted_region_candidate_exact_samples_n')}/{gsflags.get('accepted_region_samples_n')}样本（{gsflags.get('accepted_region_candidate_exact_total_n')}/{gsflags.get('accepted_regions_total_n')}区域））。主要问题是37/2000无synthesis；强证据未采纳样本既有{gsflags.get('existing_strong_hit_not_adopted_samples_n')}/独立候选crosscheck {gcross.get('strong_not_adopted_summary_samples_n')}、弱证据过度采纳既有{gsflags.get('existing_weak_evidence_over_adoption_samples_n')}、强宣称无强候选116样本（字段reasoning102/synthesis18/report7）、Ledger检查命中{gsflags.get('ledger_findings_samples_n')}样本（defect{gsflags.get('ledger_defect_samples_n')}）、未测量写成已测量{gsflags.get('unmeasured_written_as_measured_samples_n')}样本/已测量写成未测量{gsflags.get('measured_written_as_unmeasured_samples_n')}；解释-预测矛盾（全2000：文字阴性但预测存在{gpred.get('text_negative_but_prediction_present',0)}、文字肯定无预测{gpred.get('text_affirmative_but_no_prediction',0)}、空间矛盾{gpred_sub.get('contradictory_n')}）；synthesis方向与最终区域disjoint {gsflags.get('synthesis_final_region_direction_disjoint_samples_n')}/362有区域样本；report→synthesis新增无来源事实{(r2s.get('samples_new_unsupported_fact_n'))}样本。I（FakeVLM）：优势是输出简洁、全部有显式标签、异常字符/重复原记录有记录、无定位故无预测矛盾；主要问题仅{pct(iq.get('has_concrete_content_rate'))}含具体内容、{pct(iq.get('label_only_proxy_rate'))}仅标签/套话（严格仅标签{pct(iq.get('label_only_strict_proxy_rate'))}+套话{pct(iq.get('boilerplate_only_proxy_rate'))}）、GT空间可评价仅{pct(igt8.get('evaluable_rate'))}（edited800）、原始文本重复{pct(itq.get('raw_duplicate_sample_rate'))}、去模板唯一率{pct(itq.get('detemplated_unique_rate'))}、模板分句实例占{pct(itq.get('template_clause_instance_ratio'))}、异常字符{iq.get('record_abnormal_char_n')}/2000、截断{iq.get('record_truncated_n')}/2000。J（FakeShield）：优势是几乎100%结构化完整（complete_specific {pct(jq.get('completeness_tier_rates',{}).get('complete_specific'))}）、含具体对象{pct(jq.get('has_concrete_content_rate'))}/依据{pct(jq.get('has_basis_or_evidence_rate'))}、提供像素掩码且正式定位优于G（primary783 bbox/mask IoU 0.1912/0.1583 vs G0.1642/0.1395）、GT空间可评价覆盖{pct(jgt.get('evaluable_rate'))}高于G{pct(ggt.get('evaluable_rate'))}；主要问题lighting/shadow依据{pct(jtq.get('lighting_shadow_docs_rate'))}（通用无对象/位置分句{pct(jtq.get('lighting_shadow_generic_clause_docs_rate'))}，最高频固定lighting模板157次）、固定核查清单模板化（句级去模板全文本唯一但lighting固定子句重复157次、成对4-gram Jaccard均值{fn(jtq.get('pairwise_char4_jaccard_mean'))}三组最高，句级模板指标对此存在口径低估）、高IoU下仍有解释-方位错误（AI案例a501/c635/8c4b，primary783高maskIoU但解释可疑J 6条）、94条官方路由异常（64未编辑局部掩码FP+23真实编辑低IoU掩码）、MFLM前缀与阴性DTE冲突94/94、解释-预测全2000空间矛盾{gpred_sub.get('contradictory_n') if False else jpred_sub.get('contradictory_n')}条/文字阴性但预测存在{jpred.get('text_negative_but_prediction_present',0)}、文字肯定无预测{jpred.get('text_affirmative_but_no_prediction',0)}。")
    L.append(f"2. **哪一组更能指出图片中具体且正确的异常对象？** 自动代理不能证明“正确”，只能答“具体+空间对应”：G 的“对象+位置同句”率{pct(gq.get('has_object_and_location_rate'))} vs J {pct(jq.get('has_object_and_location_rate'))} vs I{pct(iq.get('has_object_and_location_rate'))}；G 比 J 高 {abs(float(pj_obj.get('delta_b_minus_a_pp') or 0)):.2f}pp（配对Δ=J−G={float(pj_obj.get('delta_b_minus_a_pp') or 0):+.2f}pp，p={pj_obj.get('mcnemar_exact_p')}，CI(Δ)={pj_obj.get('paired_bootstrap_ci95_delta_pp')}），即G描述更具体。但局部空间正确性代理上，primary783 GT可评价条件一致率 G {pct(ggt.get('consistent_rate_evaluable'))}（覆盖{ggt.get('evaluable_n')}/{ggt.get('n')}={pct(ggt.get('evaluable_rate'))}）与 J {pct(jgt.get('consistent_rate_evaluable'))}（覆盖{jgt.get('evaluable_n')}/{jgt.get('n')}={pct(jgt.get('evaluable_rate'))}）；共同可评价n={pj_gt_both.get('n')}时两者均为{pct(pj_gt_both.get('a_rate'))}/{pct(pj_gt_both.get('b_rate'))}（p={pj_gt_both.get('mcnemar_exact_p')}），全分母配对n={pj_gt_all.get('n')} J更高{float(pj_gt_all.get('delta_b_minus_a_pp') or 0):+.2f}pp（p={pj_gt_all.get('mcnemar_exact_p')}），但J覆盖高约{pct(jgt.get('evaluable_rate'))} vs G{pct(ggt.get('evaluable_rate'))}。高IoU案例J多次文字方位错（a501/c635），G也存在文字对象错（8c4b）。因此数据只支持G描述更具体、J局部空间覆盖更广；**不能自动判定哪组对象语义正确率更高**，必须依赖独立人工视觉审核（当前人工字段 pending）。")
    L.append(f"3. **高定位IoU是否意味着解释可靠？** 否。primary783中高maskIoU≥0.5样本 G {((CS.get('G_auto_deep') or {}).get('high_iou_ge_0.5_n'))} / J {((CS.get('J_fakeshield') or {}).get('high_iou_ge_0.5_n'))}，按严格自动代理仍各有 G {((CS.get('G_auto_deep') or {}).get('high_iou_but_explanation_negative_or_contradictory_n'))} / J {((CS.get('J_fakeshield') or {}).get('high_iou_but_explanation_negative_or_contradictory_n'))} 条“高IoU但解释阴性/矛盾/仅标签”；AI预审对照案例 a501（J mask IoU≈0.948却说lower right，实际狗在lower left）、c635（J mask IoU≈0.953、G bbox IoU≈0.753但J文字说lower right cat paw，区域是左下鼠标）、8c4b（G bbox≈0.75框左脸但synthesis说右侧奖杯嵌入人脸）直接说明高IoU不保证解释文字正确。定位指标好只说明空间掩码重叠，不等于对象/依据/结论语义正确。")
    L.append(f"4. **G和J各有多少解释与自身定位矛盾？** 按统一自动代理（全2000，G有synthesis1963/IJ2000；数字为规则代理，语义矛盾需人工）：G 可评价空间代理{gpred_sub.get('evaluable_n')}（明确一致{gpred_sub.get('consistent_n')}/部分{gpred_sub.get('partial_n')}/矛盾{gpred_sub.get('contradictory_n')}，另target_missing{gpred.get('target_missing',0)}），文字阴性但预测存在 {gpred.get('text_negative_but_prediction_present',0)}、文字肯定但无预测 {gpred.get('text_affirmative_but_no_prediction',0)}、文字肯定但位置无法映射（local_unmapped {gpred.get('affirmative_local_unmapped_with_prediction',0)} + abnormal_unmapped {gpred.get('affirmative_abnormal_unmapped_with_prediction',0)}）、affirmative_global_vs_prediction {gpred.get('affirmative_global_vs_prediction',0)}；J 可评价空间代理{jpred_sub.get('evaluable_n')}（一致{jpred_sub.get('consistent_n')}/部分{jpred_sub.get('partial_n')}/矛盾{jpred_sub.get('contradictory_n')}，另target_missing{jpred.get('target_missing',0)}），文字阴性但预测存在 {jpred.get('text_negative_but_prediction_present',0)}、文字肯定但无预测 {jpred.get('text_affirmative_but_no_prediction',0)}、local_unmapped {jpred.get('affirmative_local_unmapped_with_prediction',0)}+abnormal_unmapped {jpred.get('affirmative_abnormal_unmapped_with_prediction',0)}。条件可评价一致 G {pct(gpred_sub.get('consistent_rate_evaluable'))} vs J {pct(jpred_sub.get('consistent_rate_evaluable'))}（G可评价覆盖率{pct(gpred_sub.get('evaluable_rate'))} vs J{pct(jpred_sub.get('evaluable_rate'))}，不同覆盖不可直接排名）。primary783：G可评价{((PR.get('G_auto_deep') or {}).get('primary_783') or {}).get('evaluable_n')}、一致{((PR.get('G_auto_deep') or {}).get('primary_783') or {}).get('consistent_n')}、部分{((PR.get('G_auto_deep') or {}).get('primary_783') or {}).get('partial_n')}、矛盾{((PR.get('G_auto_deep') or {}).get('primary_783') or {}).get('contradictory_n')}；J可评价{((PR.get('J_fakeshield') or {}).get('primary_783') or {}).get('evaluable_n')}、一致{((PR.get('J_fakeshield') or {}).get('primary_783') or {}).get('consistent_n')}、部分{((PR.get('J_fakeshield') or {}).get('primary_783') or {}).get('partial_n')}、矛盾{((PR.get('J_fakeshield') or {}).get('primary_783') or {}).get('contradictory_n')}；共同可评价配对J的明确矛盾比例显著高于G（paired pred_contradictory_among_both_evaluable G 0.92% vs J 13.76%，Δ+12.84pp,p=0.00052）。")
    L.append(f"5. **FakeShield 94条路由异常究竟影响了多少正式结果？** 独立复核确认94条=88真实阴性缺固定短语+6否定直拍/插画解析歧义；94/94 MFLM输入含固定 `This photo has been tampered.` 并与阴性DTE原文冲突；87非空/7空；对未编辑真值产生64条局部掩码FP；23条真实编辑全非空但Mean mask IoU {fn(rsub2.get('true_edit_iou_mask_mean'),6)}/Max{fn(rsub2.get('true_edit_iou_mask_max'),6)}，仅{rsub2.get('true_edit_hit_mask_n')}条hit≥0.1，{rsub2.get('true_edit_iou_mask_zero_n')}条严格IoU=0。反事实S1（按DTE解析标签全跳过94）：局部掩码FP official 499→{s01.get('local_mask_fp')}（−64）、SF official 14→{s01.get('local_mask_sf')}、精确率0.4492→{s01.get('local_mask_precision')}、召回0.5088→{s01.get('local_mask_recall')}、F1 0.4771→{s01.get('local_mask_f1')}、总体Acc不变{s01.get('overall_accuracy')}、primary783预测Any {s01.get('primary783_predicted_any_n')}、bbox/mask IoU {s01.get('primary783_bbox_iou_mean')}/{s01.get('primary783_mask_iou_mean')}、hit bbox/mask {s01.get('primary783_hit_bbox_n')}/{s01.get('primary783_hit_mask_n')}；S2（6歧义按阳性+88跳过）：总体Acc{s02.get('overall_accuracy')}、MacroF1 {s02.get('overall_macro_f1')}、局部文字F1 {s02.get('local_text_f1')}（FP {s02.get('local_text_fp')}）、局部掩码F1 {s02.get('local_mask_f1')}（FP {s02.get('local_mask_fp')}）、SF {s02.get('local_mask_sf')}。即：对总体Acc影响0~+0.2pp、对主定位均值影响约−0.2pp以内，但带来64个未编辑局部FP和严重逐案低IoU错误，属于机制真实缺陷而非全局排名大幅改变；正式§14.203成绩未改。")
    L.append(f"6. **G的独立专家证据是否真正被最终报告准确利用？** 部分准确、非完全可靠。正面：2000/2000 executed_order与evidence_audit flags及trace证据源一致，证据ID/候选ID缺失0，{gnum.get('citations_n')}次工具数值引用中直接支持{gnum.get('supported_n')}+阈值/区间支持{gnum.get('threshold_supported_n')}={int(gnum.get('supported_n') or 0)+int(gnum.get('threshold_supported_n') or 0)}（{pct((int(gnum.get('supported_n') or 0)+int(gnum.get('threshold_supported_n') or 0))/max(1,int(gnum.get('citations_n') or 1))) }），不可支持{gnum.get('unsupported_n')}（{gsflags.get('numeric_unsupported_citation_samples_n')}样本）；accepted区域{gsflags.get('accepted_region_candidate_exact_samples_n')}/{gsflags.get('accepted_region_samples_n')}样本精确匹配候选bbox（{gsflags.get('accepted_region_candidate_exact_total_n')}/{gsflags.get('accepted_regions_total_n')}区域），reason数值无不可支持项，多来源候选无低重叠错误合并。问题：Ledger独立检查{gsflags.get('ledger_findings_samples_n')}样本命中（{gsflags.get('ledger_defect_samples_n')} defect级；kinds={gs.get('ledger_finding_kinds')}）；独立规则发现{gsflags.get('unmeasured_written_as_measured_samples_n')}样本把未测量写成已测量、{gsflags.get('measured_written_as_unmeasured_samples_n')}样本把已测量写成未测量；{gsflags.get('accepted_region_source_mismatch_samples_n')}个accepted区域证据ID来源与候选工具不匹配；{gsflags.get('synthesis_final_region_direction_disjoint_samples_n')}个有区域样本synthesis方向与最终区域方位disjoint；强证据/候选肯定宣称但无强候选：reasoning{sc_fields.get('reasoning',0)}/synthesis{sc_fields.get('synthesis',0)}/report{sc_fields.get('report',0)}；强候选未采纳crosscheck {gcross.get('strong_not_adopted_summary_samples_n')}样本（既有strong_hit_not_adopted {gsflags.get('existing_strong_hit_not_adopted_samples_n')}）、无强候选但final Tampered独立{gsflags.get('no_strong_candidate_but_final_tampered_independent_n')}/summary {gcross.get('no_strong_but_tampered_summary_n')}、既有weak_evidence_over_adoption {gsflags.get('existing_weak_evidence_over_adoption_samples_n')}；阶段传递report→synthesis新增无来源事实{r2s.get('samples_new_unsupported_fact_n')}样本（事实{r2s.get('total_new_unsupported_facts')}项）、report/synthesis显式结论矛盾{r2s.get('samples_verdict_contradiction_n')}样本、局部矛盾{r2s.get('samples_local_contradiction_n')}样本；reasoning→report测量工具丢失样本率{pct((grt.get('rates') or {}).get('measured_tools_lost_sample_rate'))}、数值丢失率{pct((grt.get('rates') or {}).get('numeric_lost_sample_rate'))}、结论矛盾{grt.get('samples_verdict_contradiction_n')}。结论：G确实有独立可追溯证据，数值/ID层面高保真，但最终面向用户的synthesis仍会出现对象/方位与最终区域不一致、忽略强证据/夸大弱证据与归因错误；不能说“已准确利用”，只能部分支持其证据优势，需人工复核典型问题集。")
    L.append(f"7. **我们有哪些优势已得到数据支持，哪些仍需人工审核？** 数据支持：G完整性/具体性代理最高（任意明确判断{pct(gq.get('explicit_any_judgment_rate'))}、具体对象{pct(gq.get('has_concrete_content_rate'))}、对象+位置{pct(gq.get('has_object_and_location_rate'))}、仅标签{fn(gq.get('label_only_proxy_rate'))}、去模板重复{fn(gtq.get('detemplated_duplicate_sample_rate'))}），证据链可追溯性（工具/ID一致、数值支持{int(gnum.get('supported_n') or 0)+int(gnum.get('threshold_supported_n') or 0)}/{gnum.get('citations_n')}={pct((int(gnum.get('supported_n') or 0)+int(gnum.get('threshold_supported_n') or 0))/max(1,int(gnum.get('citations_n') or 1))) }、候选bbox匹配{gsflags.get('accepted_region_candidate_exact_samples_n')}/{gsflags.get('accepted_region_samples_n')}、多源错误合并{gsflags.get('multi_source_low_overlap_merged_samples_n')}），且能给出面向用户的证据化综合解释；相对I的标签/模板问题（仅标签/套话{pct(iq.get('label_only_proxy_rate'))}、原始重复{pct(itq.get('raw_duplicate_sample_rate'))}）和J的通用lighting模板（lighting {pct(jtq.get('lighting_shadow_docs_rate'))}/通用分句{pct(jtq.get('lighting_shadow_generic_clause_docs_rate'))}）有可测差异；J在定位指标上优于G（bbox .1912 vs .1642，mask .1583 vs .1395）且GT可评价覆盖更高（{pct(jgt.get('evaluable_rate'))} vs{pct(ggt.get('evaluable_rate'))}）。仍需人工审核：G对象/方位描述是否语义正确（如8c4b文字与框不符）、证据是否真支持结论/强证据未采纳是否正确、弱证据过度采纳边界；J的lighting/阴影描述对具体图片是否真实对应及94条中掩码是否偶然命中；I的解释是否部分真实（虽有模板问题）；AI预审仅8例不能替代人工；最终人工评分表全pending。")
    L.append(f"8. **哪些结果值得用于论文、组会和系统对比展示？** ① 94条官方路由异常机制复核+反事实S1/S2（64 FP、23真实编辑IoU≈0.0094、6条否定直拍解析歧义、MFLM前缀冲突94/94）；② G证据可追溯性审计与阶段传递（Ledger缺陷{gsflags.get('ledger_defect_samples_n')}/141样本、数值支持{pct((int(gnum.get('supported_n') or 0)+int(gnum.get('threshold_supported_n') or 0))/max(1,int(gnum.get('citations_n') or 1))) }但归因/方向/强证据未采纳、阶段新增事实{r2s.get('samples_new_unsupported_fact_n')}/结论矛盾{r2s.get('samples_verdict_contradiction_n')}等）；③ 高IoU≠解释可靠的代表案例（a501/c635/8c4b）与解释-预测矛盾统计；④ 三组模板化对比（J lighting{pct(jtq.get('lighting_shadow_docs_rate'))}/通用分句{pct(jtq.get('lighting_shadow_generic_clause_docs_rate'))} vs I标签/套话{pct(iq.get('label_only_proxy_rate'))}/原始重复{pct(itq.get('raw_duplicate_sample_rate'))} vs G完整性/具体性高且去模板重复0）；⑤ 8例AI预审与典型问题集{issue.get('n_unique_samples')}唯一/{issue.get('n_rows')}行、随机200分层代表集，可直接接入本地工作台可视化；⑥ 负结果与局限：G仍有37无synthesis、强证据未采纳/弱证据过度采纳、J定位优势与模板缺陷、I无定位与解释缺失；⑦ 协议层面将自动/规则代理、AI预审与独立人工审核严格分离，可作为组会/论文可解释鉴伪评价方法学基线。\n")
    L.append("- 停止点：§14.204 完成分析、增量数据包、报告/文档与提交推送后停止等待审核；未修改正式 Base/A–J 成绩/历史产物，未重跑模型/专家，未 SFT，未合并 main。")

    report = "\n".join(L) + "\n"
    (OUT / "REPORT_14204.md").write_text(report, encoding="utf-8")

    # executive summary
    E = []
    E.append("# §14.204 G/I/J 解释质量、证据支撑与定位一致性离线评价执行摘要\n")
    E.append(f"- 范围：冻结 benchmark2000_v1 全2000图；只读复用 G（自主深判B2）/I（FakeVLM）/J（FakeShield）已有 records/traces/原回答/专家证据/预测掩码/GT；不重跑任何模型/专家，不改正式 Base/成绩/历史工作台。")
    E.append(f"- 自动/规则代理结果（非人工正确率）：G 1963有synthesis（37无synthesis单列）/I/J 2000。完整+具体代理：G 75.50% complete_specific、具体对象95.26%、对象+位置74.12%、仅标签0、去模板唯一100%；I complete_specific 26.70%、具体对象29.25%、仅标签/套话65.25%（严格仅标签40.2%+套话25.05%）、原始文本重复77.65%、去模板唯一23.65%；J complete_specific 99.80%、具体对象99.95%、对象+位置39.85%、lighting/shadow 98.10%（通用无对象/位置分句56.55%）。")
    E.append(f"- GT空间一致性代理（edited800/primary783）：G 可评价212/800(26.50%)、198/783(25.29%)，条件明确一致68.87%/73.74%；J 可评价345/800(43.13%)、332/783(42.40%)，条件一致66.67%/66.87%；I 仅可评价38/800(4.75%)/38/783(4.85%)(条件一致94.74%，低覆盖不可外推)。")
    Gpa = ((PR.get('G_auto_deep') or {}).get('all_2000') or {}); Jpa = ((PR.get('J_fakeshield') or {}).get('all_2000') or {})
    Gps = Gpa.get('status_counts') or {}; Jps = Jpa.get('status_counts') or {}
    E.append(f"- 解释-自身预测一致性（all2000）：G 预测存在{Gpa.get('prediction_present_n')}、可评价{Gpa.get('evaluable_n')}、一致{Gpa.get('consistent_n')}/部分{Gpa.get('partial_n')}/矛盾{Gpa.get('contradictory_n')}、文字阴性但预测存在{Gps.get('text_negative_but_prediction_present',0)}、文字肯定无预测{Gps.get('text_affirmative_but_no_prediction',0)}；J 预测存在{Jpa.get('prediction_present_n')}、可评价{Jpa.get('evaluable_n')}、一致{Jpa.get('consistent_n')}/部分{Jpa.get('partial_n')}/矛盾{Jpa.get('contradictory_n')}、文字阴性但预测存在{Jps.get('text_negative_but_prediction_present',0)}、文字肯定无预测{Jps.get('text_affirmative_but_no_prediction',0)}；I N/A无定位。")
    E.append(f"- 高IoU≠解释可靠：primary783高IoU≥0.5 G {((CS.get('G_auto_deep') or {}).get('high_iou_ge_0.5_n'))}/J {((CS.get('J_fakeshield') or {}).get('high_iou_ge_0.5_n'))}，自动代理“高IoU但解释可疑” G {((CS.get('G_auto_deep') or {}).get('high_iou_but_explanation_negative_or_contradictory_n'))}/J {((CS.get('J_fakeshield') or {}).get('high_iou_but_explanation_negative_or_contradictory_n'))}；AI预审案例显示J掩码IoU约0.95但文字方位错(a501/c635)、G bbox≈0.75但文字对象错(8c4b)。")
    E.append(f"- J 94条路由异常独立复核：88真实阴性缺固定跳串+6否定直拍/插画歧义；46R/25G/15T/8E；87非空掩码/7空；94/94 MFLM输入含固定“This photo has been tampered.”与DTE阴性原文冲突；64条未编辑局部FP；23真实编辑均非空但mean mask IoU0.0094/max0.1245、10条严格IoU=0。反事实S1（按DTE解析标签全跳过94）：局部掩码FP499→435(−64)、SF14→7、P0.4492→0.4689、R0.5088→0.4800、F1 0.4771→0.4744、预测Any391→368、bboxIoU0.1912→0.1888、maskIoU0.1583→0.1580、总体Acc不变；S2（6歧义按阳性+88跳过）：总体Acc0.587→0.589、局部文字F1 0.4748→0.4730、掩码F1 0.4726。")
    E.append(f"- G证据可追溯性：工具/证据链一致2000/2000；证据ID/候选ID缺失0；数值引用支持10,724/10,763（99.64%，含阈值区间），不可支持39；accepted区域候选bbox精确匹配359/362样本（373/376区域），来源不匹配2；Ledger findings141样本(101 defect)；未测量写成已测量11、已测量写成未测量8；强候选未采纳crosscheck139样本（既有strong_hit_not_adopted41）、无强候选但final Tampered独立120（summary129）、既有weak_evidence_over_adoption131、无强候选却强宣称(字段reasoning102/synthesis18/report7)；report→synthesis新增无来源事实36样本、结论矛盾83样本、synthesis方位与最终区域disjoint69样本。")
    E.append(f"- 交付与校验：REPORT_14204.md / EXECUTIVE_SUMMARY_14204.md / EVALUATION_PROTOCOL_14204.md；analysis/全量逐图/分层/配对/路由/G证据；audit/94路由/G证据/案例；review_delta/（2000样本、40,885逐句mentions、94路由、G证据、随机200(R80/G40/T65/E15,覆盖18数据集/6内容类)、典型问题集{issue.get('n_unique_samples')}唯一/{issue.get('n_rows')}行、AI预审{len(ai_reviews)}例、人工空白表{int(integ.get('human_review_random200_rows') or 0)+int(integ.get('human_review_issue_rows') or 0)}行、G最终区域叠加{integ.get('n_g_final_overlays')}张、缺失资源{integ.get('resource_refs_missing_n')}）；review_delta_14204.zip {integ.get('zip',{}).get('bytes')}B SHA256 {integ.get('zip',{}).get('sha256')}。")
    E.append("- 人工审核字段全pending；AI预审8例明确为非独立人工审核；自动规则仅为代理，不构造综合分数、不冒充人工正确率。")
    E.append("- 停止点：完成并推送当前分支后停止等待审核；未改Base/A–J成绩/历史产物，未重跑模型/专家，未SFT，未合并main。")
    (OUT / "EXECUTIVE_SUMMARY_14204.md").write_text("\n".join(E) + "\n", encoding="utf-8")
    print(json.dumps({"report_chars": len(report), "exec_chars": len("\n".join(E))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
