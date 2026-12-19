#!/usr/bin/env python3
"""Render the §14.155 A/B/C/D report.md and README.md from analysis JSON."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14155_20261219"
ANALYSIS = EXP / "analysis"


def load(name: str):
    p = ANALYSIS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def fnum(v, nd=4):
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    return f"{float(v):.{nd}f}"


def pct(n, d):
    return f"{n}/{d}={n/d*100:.1f}%" if d else "N/A"


def pctv(v):
    return "N/A" if v is None else f"{float(v)*100:.1f}%"


def md_table(headers, rows):
    out = ["| " + " | ".join(str(x) for x in headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in row) + " |")
    return "\n".join(out)


def _det(summary, arm, stratum, key):
    return summary[arm][stratum]["detection"][key]


def _auto(summary, arm, stratum, key):
    return summary[arm][stratum]["autonomy"].get(key)


def _stop(summary, arm, stratum, key):
    return (summary[arm][stratum].get("stop_semantics") or {}).get(key)


def _spatial(S, key):
    return (S["D"]["full60"].get("spatial") or {}).get(key)


def _adp(summary, arm, stratum, key):
    return summary[arm][stratum]["adoption"].get(key)


def _cost(summary, arm, stratum, key):
    return summary[arm][stratum]["stability_cost"].get(key)


def build_report():
    summary = load("summary.json")
    if not summary:
        raise SystemExit("summary.json missing; run analyze_deep_dual_155.py first")
    per_image = load("per_image_60_four_arm.json") or []
    spatial_rows = load("spatial_citations.json") or []
    finish_rows = load("finish_semantics.csv") if False else None
    fp8 = load("fp8_changes.json") or {}
    key_cases = load("key_cases.json") or {}
    three = load("three_image_154_vs_155.json") or {}
    provenance = summary.get("provenance") or {}
    S = summary["summary"]
    L = []
    A = L.append
    A("# §14.155 深判调查结束语义与空间证据引用一致性——代表样本与完整60图四组对照")
    A("")
    A(f"- 生成时间：{summary.get('generated_at')}；分支 `codex/deep-investigation-state`；"
      "真值来自 §14.152 `combined_60/samples_60.json`（原始 60 图，Real24/Fake36、"
      "edited18/unedited42）。")
    A("- A=§14.141 正式 main 深判基线；B=§14.149 双调查目标版本；C=§14.152 "
      "首调/局部证据融合版本；D=§14.155 当前版本（含 §14.154 一致性/预算修复）。")
    A("- D 配置与 §14.152/§14.154 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，"
      "BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家/阈值/baseline60 缓存，"
      "分离阶段、FIRST LOOK、LAST CHECK、candidate exclusion、独立 synthesis，"
      "turn budget 9、expert limit 5、max_new_tokens 2048；只改 §14.155 调查结束提示、"
      "证据包区域角色/deep hint 与空间引用检查。")
    cov = provenance.get("coverage") or {}
    A(f"- 覆盖：A/B/C/D 各 {cov.get('n_a')}/{cov.get('n_b')}/{cov.get('n_c')}/"
      f"{cov.get('n_d')} records；D 缺失 {cov.get('missing_d')}，多余 "
      f"{cov.get('extra_d')}。")
    A(f"- D prompt/artifact 核验：不匹配数 {provenance.get('d_artifact_mismatch_n')}；"
      "调查系统提示 hash `f97df71b6efa5d2d`（§14.152 为 `59b81f8413427d85`），"
      "base/formal 提示保持 `eb2ffa1a5ff4169e`/`e8a1db02d24f8b73` 不变，"
      "LAST CHECK 返回模板更新为 `38c3cab14ecafb5b`。")
    gate = load("representative_gate.json") or {}
    if gate:
        gp = gate.get("protocol") or {}
        A(f"- 代表32门禁：{gate.get('representative_n')} 样本，failures="
          f"{gate.get('failures_n')}，artifact mismatch="
          f"{gate.get('artifact_mismatch_n')}；validation="
          f"`{gp.get('validation_status_counts')}`，synthesis 完成 "
          f"{gp.get('synthesis_completed_n')}/{gate.get('representative_n')}，"
          f"协议违规 {gp.get('protocol_violations_total')}，预算耗尽/强制结案 "
          f"{len(gp.get('session_budget_exhausted_samples') or [])}/"
          f"{len(gp.get('forced_conclusion_samples') or [])}。门禁后按用户授权"
          "继续补跑剩余28张；完整60对照如下。")
    A("")
    A("## 1. 判定与定位（完整60 A/B/C/D）")
    A("")
    rows = []
    for label, key in [
            ("总体正确率", "overall_accuracy"),
            ("总体 Balanced Accuracy", "overall_balanced_accuracy"),
            ("真图正确/FP/弃权", None),
            ("总体弃权数", "overall_abstain"),
            ("局部正确率", "local_accuracy"),
            ("局部 Balanced Accuracy", "local_balanced_accuracy"),
            ("编辑 Tampered 检出/漏检/弃权", None),
            ("未编辑正确/局部FP/弃权", None),
            ("总体与局部同时正确", "both_correct"),
            ("mask-bbox IoU", "iou_bbox_mean_edited"),
            ("mask-pixel IoU", "iou_pixel_mean_edited"),
            ("定位命中 pixel/bbox>=.1", None),
            ("局部 Tampered 且定位正确", "local_tampered_and_localization_hit_pixel_ge_0.1_n"),
            ("专家调用均值/模型轮次均值", None),
            ("校验失败", "verdict_validation_failed_n"),
            ("synthesis 完成", "synthesis_completed_n")]:
        vals = []
        for arm in "ABCD":
            d = S[arm]["full60"]["detection"]
            if key:
                v = d.get(key)
                if key == "overall_accuracy":
                    vals.append(f"{d['overall_correct']}/60={fnum(v)}")
                elif key == "local_accuracy":
                    vals.append(f"{d['local_correct']}/60={fnum(v)}")
                else:
                    vals.append(fnum(v))
            elif label.startswith("真图"):
                vals.append(f"{d['real_correct']}/{d['real_fp']}/{d['real_abstain']}")
            elif label.startswith("编辑"):
                vals.append(f"{d['edited_tampered_detected']}/{d['edited_missed']}/{d['edited_abstain']}")
            elif label.startswith("未编辑"):
                vals.append(f"{d['unedited_not_tampered_correct']}/{d['unedited_local_fp']}/{d['unedited_abstain']}")
            elif label.startswith("定位命中"):
                vals.append(f"{d['localization_hit_pixel_ge_0.1_n']}/{d['localization_hit_bbox_ge_0.1_n']}")
            elif label.startswith("专家"):
                vals.append(f"{fnum(_cost(S, arm, 'full60', 'expert_calls_mean'), 2)}/"
                            f"{fnum(_cost(S, arm, 'full60', 'model_turns_mean'), 2)}")
        rows.append([label, *vals])
    A(md_table(["指标", "A main", "B 14.149", "C 14.152", "D 14.155"], rows))
    A("")
    A("### 1.1 代表32 / 剩余28 与原16 / 剩余44")
    A("")
    rows = []
    for stratum in ("representative32", "remaining28", "old16", "rest44"):
        for arm in "ABCD":
            d = S[arm].get(stratum, {}).get("detection")
            if not d:
                continue
            rows.append([
                stratum, arm, f"{d['overall_correct']}/{d['n']}",
                f"{d['local_correct']}/{d['n']}",
                f"{d['both_correct']}/{d['n']}",
                f"{d['real_fp']}/{d['real_n']}",
                f"{d['edited_tampered_detected']}/{d['edited_n']}",
                f"{d['unedited_local_fp']}/{d['unedited_n']}",
                f"{d['local_abstain']}",
                fnum(d['iou_bbox_mean_edited']), fnum(d['iou_pixel_mean_edited']),
            ])
    A(md_table(["层", "组", "总体正确", "局部正确", "both", "真图FP",
                "编辑Tampered检出", "未编辑局部FP", "局部弃权",
                "bbox IoU", "pixel IoU"], rows))
    A("")
    A("### 1.2 五数据集（完整60，弃权计入分母）")
    A("")
    rows = []
    datasets = sorted((summary.get("by_dataset") or {}).get("A", {}))
    for arm in "ABCD":
        for ds in datasets:
            d = summary["by_dataset"][arm][ds]["detection"]
            rows.append([
                ds, arm, d["n"],
                f"{d['overall_correct']}/{d['n']}={fnum(d['overall_accuracy'])}",
                fnum(d["overall_balanced_accuracy"]),
                d["real_fp"], d["overall_abstain"],
                f"{d['local_correct']}/{d['n']}={fnum(d['local_accuracy'])}",
                fnum(d["local_balanced_accuracy"]),
                f"{d['edited_tampered_detected']}/{d['edited_n']}",
                f"{d['unedited_local_fp']}/{d['unedited_n']}",
                d["local_abstain"], d["both_correct"],
                fnum(d["iou_bbox_mean_edited"]),
                fnum(d["iou_pixel_mean_edited"]),
                d["localization_hit_pixel_ge_0.1_n"],
            ])
    A(md_table(["数据集", "组", "n", "总体正确", "总体BA", "真图FP",
                "总体弃权", "局部正确", "局部BA", "编辑Tampered检出",
                "未编辑局部FP", "局部弃权", "both", "bbox IoU",
                "pixel IoU", "定位命中(pixel≥.1)"], rows))
    A("")
    A("### 1.3 真值分组（Real/Fake、edited/unedited）")
    A("")
    rows = []
    for group, table in (("label", summary.get("by_label") or {}),
                         ("local", summary.get("by_local") or {})):
        for key in ("Real", "Fake") if group == "label" else ("Tampered", "Not tampered"):
            cells = []
            for arm in "ABCD":
                d = table[arm][key]["detection"]
                cells.append(f"总体{d['overall_correct']}/{d['n']}, "
                             f"局部{d['local_correct']}/{d['n']}, "
                             f"both {d['both_correct']}/{d['n']}")
            rows.append([f"{group}:{key}", *cells])
    A(md_table(["分组", "A", "B", "C", "D"], rows))
    A("")
    A("### 1.4 弃权拆分（完整60，分母含弃权；区分主动弃权/校验失败/系统执行失败/运行失败）")
    A("")
    rows = []
    for arm in "ABCD":
        ab = S[arm]["full60"].get("abstention_breakdown") or {}
        o, l = ab.get("overall") or {}, ab.get("local") or {}
        rows.append([
            arm,
            f"{o.get('abstain_total')}/{o.get('active_model_abstention_n')}/"
            f"{o.get('validation_failure_abstention_n')}/"
            f"{o.get('system_execution_failure_abstention_n')}/"
            f"{o.get('other_abstention_n')}/{ab.get('run_failed_n')}",
            f"{l.get('abstain_total')}/{l.get('active_model_abstention_n')}/"
            f"{l.get('validation_failure_abstention_n')}/"
            f"{l.get('system_execution_failure_abstention_n')}/"
            f"{l.get('other_abstention_n')}/{ab.get('run_failed_n')}",
            json.dumps(o.get("abstention_reason_distribution") or {}, ensure_ascii=False),
            json.dumps(l.get("abstention_reason_distribution") or {}, ensure_ascii=False),
        ])
    A(md_table(["组", "总体 弃权/主动/校验/系统/其他/运行失败",
                "局部 弃权/主动/校验/系统/其他/运行失败",
                "总体弃权原因", "局部弃权原因"], rows))
    A("")
    A("- 说明：A/B/C 的历史记录若无 `abstention_kind` 归档，拆分按缺省归入 other；"
      "运行失败指缺失记录，计入期望样本分母但不在 records 中。")
    A("")

    # 2. Autonomy & stop semantics
    A("## 2. 调查自主性、首次 finish 与 LAST CHECK 依赖")
    A("")
    rows = []
    for arm in "ABCD":
        bm = S[arm]["full60"]["basic_behavior"]
        am = S[arm]["full60"]["autonomy"]
        rows.append([
            arm,
            f"{bm['first_tool_distribution'].get('probe')}/"
            f"{bm['first_tool_distribution'].get('trufor')}/"
            f"{bm['first_tool_distribution'].get('pim')}",
            fnum(am.get("first_specific_local_suspicion_local_first_rate")),
            fnum(am.get("clear_local_suspicion_local_first_rate")),
            fnum(am.get("first_verdict_global_measured_n")),
            fnum(am.get("first_verdict_local_measured_n")),
            fnum(am.get("first_verdict_both_measured_n")),
            fnum(am.get("pim_call_rate")),
            fnum(am.get("active_retest_samples_n")),
            fnum(am.get("post_last_check_retest_samples_n")),
            fnum(am.get("last_check_returns_samples_n")),
        ])
    A(md_table(["组", "首调 probe/trufor/pim", "具体局部疑点局部首调率",
                "明确局部疑点局部首调率", "首裁前整体已测", "首裁前局部已测",
                "首裁前两维已测", "PIM调用率", "主动补测样本", "LC后补测样本",
                "LC返回样本"], rows))
    A("")
    rows = []
    for arm in "BCD":
        st = S[arm]["full60"].get("stop_semantics") or {}
        rows.append([
            arm,
            json.dumps(st.get("first_finish_pre_call_distribution"), ensure_ascii=False),
            f"{st.get('first_finish_after_1_call_n')}/{st.get('first_finish_after_2_calls_n')}/"
            f"{st.get('first_finish_after_3plus_calls_n')}",
            f"{st.get('first_finish_only_global_n')}/{st.get('first_finish_only_local_n')}/"
            f"{st.get('first_finish_both_n')}/{st.get('first_finish_neither_n')}",
            fnum(st.get("probe_first_proactive_local_rate")),
            fnum(st.get("local_first_direct_finish_n")),
            fnum(st.get("active_before_first_formal_samples_n")),
            fnum(st.get("active_before_first_formal_calls_total")),
            fnum(st.get("last_check_returns_total")),
            fnum(st.get("post_lc_retest_calls_total")),
        ])
    A(md_table(["组", "首finish前调用分布", "1/2/3+调用即finish",
                "仅整体/仅局部/两者/均未测", "probe首调后主动补局部率",
                "局部首调单专家直接结束", "首裁前主动补测样本", "主动补测次数",
                "LC返回次数", "LC后补测次数"], rows))
    A("")
    A("### 2.1 首次 finish 文本语义（D vs C）")
    A("")
    rows = []
    for arm in ("C", "D"):
        st = S[arm]["full60"].get("stop_semantics") or {}
        n = st.get("available_n") or 0
        rows.append([
            arm, n,
            pct(st.get("first_finish_mentions_both_targets_n", 0), n),
            pct(st.get("first_finish_mentions_sufficient_n", 0), n),
            pct(st.get("first_finish_mentions_ambiguous_n", 0), n),
            pct(st.get("first_finish_mentions_unmeasured_n", 0), n),
            pct(st.get("first_finish_mentions_unavailable_n", 0), n),
            st.get("first_finish_forbidden_unmeasured_local_n", 0),
        ])
    A(md_table(["组", "可用n", "同时提到两目标", "提到充分证据", "提到歧义/不确定",
                "提到未测", "提到不可用/失败", "未测局部却写成未发现局部编辑"],
               rows))
    A("")
    A("### 2.2 主动/被动补测与改判")
    A("")
    rows = []
    for arm in ("C", "D"):
        st = S[arm]["full60"].get("stop_semantics") or {}
        pr = st.get("passive_retest_delta") or {}
        ar = st.get("active_retest_outcome") or {}
        rows.append([
            arm, ar.get("samples_n"), ar.get("calls_total"),
            f"{ar.get('final_overall_correct_n')}/{ar.get('samples_n')}",
            f"{ar.get('final_local_correct_n')}/{ar.get('samples_n')}",
            pr.get("samples_n"),
            json.dumps(pr.get("overall") or {}, ensure_ascii=False),
            json.dumps(pr.get("local") or {}, ensure_ascii=False),
        ])
    A(md_table(["组", "主动补测样本", "主动补测次数", "主动样本总体最终正确",
                "主动样本局部最终正确", "被动(LC后)补测样本",
                "被动-总体改对/改错/不变", "被动-局部改对/改错/不变"], rows))
    A("")
    A("- 说明：主动补测发生在首次正式裁决之前，没有补测前正式标签，不能反事实推断"
      "“改对/改错”；上表主动列只报告样本/调用数与最终结果。被动补测按首次正式裁决→"
      "最终裁决的正确性变化统计。")
    A("")
    A("### 2.3 首调 PROBE 后直接 finish 与 LAST CHECK 拉回")
    A("")
    rows = []
    for arm in ("BCD"):
        st = S[arm]["full60"].get("stop_semantics") or {}
        rows.append([
            arm,
            st.get("probe_only_first_finish_samples_n"),
            st.get("probe_only_first_finish_lc_return_samples_n"),
            fnum(st.get("probe_only_first_finish_lc_return_rate")),
            st.get("first_finish_no_local_lc_return_samples_n"),
            st.get("last_check_returns_samples_n"),
            st.get("last_check_returns_total"),
        ])
    A(md_table(["组", "仅PROBE首finish样本", "其中被LC拉回样本",
                "拉回率", "局部未测且LC返回样本", "LC返回样本总数",
                "LC返回次数"], rows))
    A("")
    rows = []
    for arm in ("BCD"):
        st = S[arm]["full60"].get("stop_semantics") or {}
        rows.append([
            arm,
            st.get("post_lc_finish_stale_unmeasured_local_n"),
            st.get("finish_reason_identical_after_lc_n"),
            st.get("post_lc_finish_stale_unmeasured_local_samples"),
        ])
    A(md_table(["组", "LC后新finish仍称局部未测但实际已测",
                "LC前后finish理由文本完全相同", "样本"], rows))
    A("")

    # 3. Adoption/spatial
    A("## 3. 证据采纳与空间引用一致性")
    A("")
    rows = []
    for arm in "ABCD":
        ad = S[arm]["full60"]["adoption"]
        ev = S[arm]["full60"].get("evidence_adoption_155") or {}
        rows.append([
            arm,
            fnum(ad.get("strong_trufor_adopted_rate")),
            fnum(ad.get("dual_same_region_adoption_rate")),
            fnum(ev.get("strong_pim_adoption_rate")),
            ev.get("strong_pim_candidates_adopted"),
            fnum(ad.get("pim_localization_improved_not_adopted")),
            ad.get("misreference_suspect_samples"),
            ad.get("low_probe_local_tampered_conflict_samples"),
            ev.get("tampered_without_strong_trufor_adopted_samples_n"),
            ev.get("unedited_local_fp_without_strong_trufor_adopted_samples_n"),
        ])
    A(md_table(["组", "强 TruFor 采纳率", "双专家同区采纳率", "强 PIM 采纳率",
                "强PIM采纳候选", "PIM定位改善未采纳", "图级/峰值误引用样本",
                "低PROBE+局部Tampered冲突", "无强TruFor采纳的Tampered样本",
                "无强TruFor采纳的未编辑局部FP"], rows))
    A("")
    A("### 3.0 中低可靠性/非强候选采纳与误报")
    A("")
    rows = []
    for arm in "ABCD":
        ev = S[arm]["full60"].get("evidence_adoption_155") or {}
        rows.append([
            arm, ev.get("candidate_records_total"),
            f"{ev.get('strong_any_candidates_adopted')}/{ev.get('strong_any_candidates_total')}"
            f"={fnum(ev.get('strong_any_adoption_rate'))}",
            f"{ev.get('weak_non_strong_candidates_adopted')}/{ev.get('weak_non_strong_candidates_total')}"
            f"={fnum(ev.get('weak_non_strong_adoption_rate'))}",
            ev.get("weak_non_strong_adopted_edited_correct_candidates"),
            ev.get("weak_non_strong_adopted_edited_miss_candidates"),
            ev.get("weak_non_strong_adopted_unedited_fp_candidates"),
            ev.get("weak_non_strong_adopted_unedited_fp_samples"),
            ev.get("strong_any_adopted_unedited_local_fp_candidates"),
        ])
    A(md_table(["组", "候选总数", "强候选采纳(任意专家)", "非强候选采纳",
                "非强采纳-编辑图正确", "非强采纳-编辑图误检",
                "非强采纳-未编辑图FP候选", "非强采纳未编辑FP样本",
                "强候选采纳-未编辑图FP候选"], rows))
    A("")
    A("- 说明：非强候选指 `is_strong_candidate=false`（中低可靠性或响应未达强档），"
      "仍被最终局部 Tampered 区域引用；按候选计数，样本列表已去重。")
    A("")
    A("### 3.1 D 空间引用检查触发、修正与合理区域扩展")
    A("")
    sp = S["D"]["full60"].get("spatial") or {}
    A(f"- 触发空间引用一致性复核的样本：{sp.get('spatial_review_triggered_samples_n')}/{sp.get('n')}；"
      f"LAST CHECK spatial_citation 检查条数：{sp.get('spatial_review_last_check_checks_total')}；"
      f"触发代码：`{sp.get('spatial_review_trigger_codes')}`。")
    A(f"- 模型修正并最终通过：{sp.get('spatial_review_corrected_samples_n')} 样本 "
      f"`{sp.get('spatial_review_corrected_samples')}`；最终仍存在空间引用问题："
      f"{sp.get('spatial_final_unresolved_samples_n')} 样本 "
      f"`{sp.get('spatial_final_unresolved_samples')}`；最终代码："
      f"`{sp.get('spatial_final_finding_codes')}`。")
    A(f"- 最终可疑区域类别：`{sp.get('spatial_region_class_counts')}`；"
      f"请求区域低响应样本 {sp.get('spatial_requested_low_response_samples_n')} 个 "
      f"`{sp.get('spatial_requested_low_response_samples')}`；"
      f"最终区域与引用候选明显分离样本 {sp.get('spatial_final_region_disjoint_from_cited_samples_n')} 个 "
      f"`{sp.get('spatial_final_region_disjoint_from_cited_samples')}`；"
      f"合理语义扩展（含解释）样本 {sp.get('spatial_semantic_expansion_explained_samples_n')} 个 "
      f"`{sp.get('spatial_semantic_expansion_explained_samples')}`。")
    ad_d = S["D"]["full60"]["adoption"]
    A(f"- PIM 复核实际收益：新增候选事件 {ad_d.get('pim_new_candidate_events')}，"
      f"采纳 {ad_d.get('pim_new_candidate_adopted')}；PIM-only 事件 "
      f"{ad_d.get('pim_only_events')}，采纳 {ad_d.get('pim_only_adopted')}；"
      f"重新定位事件 {ad_d.get('pim_relocalized_events')}，采纳 "
      f"{ad_d.get('pim_relocalized_adopted')}；定位改善 "
      f"{ad_d.get('pim_localization_improved')}，其中未采纳 "
      f"{ad_d.get('pim_localization_improved_not_adopted')}；"
      f"PIM 未确认导致降级可疑 {ad_d.get('pim_nonconfirmation_downgrade_samples')} 样本。")
    A(f"- PIM 在强 TruFor 之后仍调用（低价值复核代理）："
      f"{sp.get('pim_after_strong_trufor_samples_n')} 样本 "
      f"`{sp.get('pim_after_strong_trufor_samples')}`；"
      f"主动 PIM 复核（非首调）{S['D']['full60']['autonomy'].get('pim_proactive_review_non_first_samples_n')} "
      f"样本/{S['D']['full60']['autonomy'].get('pim_proactive_review_non_first_calls_total')} 次。")
    A("")
    sp_rows = [x for x in spatial_rows
               if x.get("spatial_review_triggered")
               or x.get("spatial_final_unresolved")
               or x.get("spatial_requested_low_response_present")
               or x.get("spatial_semantic_expansion_explained")
               or x.get("spatial_final_region_disjoint_from_cited")]
    if sp_rows:
        A("#### 3.1.1 D 空间相关样本逐图")
        A("")
        A(md_table(
            ["sample_id", "GT 总体/局部", "D", "触发codes", "修正",
             "最终未解决", "最终codes", "区域类别", "请求区低响应",
             "合理扩展", "最终区域/引用分离"],
            [[x["sample_id"], f"{x.get('label')}/{x.get('local_truth')}",
              f"{x.get('verdict')}/{x.get('local_manipulation')}",
              x.get("spatial_review_last_check_codes"),
              x.get("spatial_review_corrected"),
              x.get("spatial_final_unresolved"),
              x.get("spatial_final_findings_codes"),
              x.get("spatial_region_classes"),
              x.get("spatial_requested_low_response_present"),
              x.get("spatial_semantic_expansion_explained"),
              x.get("spatial_final_region_disjoint_from_cited")] for x in sp_rows]))
        A("")
    A("### 3.2 §14.153 8 张局部 FP 逐图变化")
    A("")
    fp_rows = fp8.get("fp8_changes") or []
    A(md_table(
        ["sample_id", "GT", "A", "B", "C", "D", "C→D"],
        [[x["sample_id"], f"{x.get('label')}/{x.get('local_truth')}",
          f"{x.get('A_verdict')}/{x.get('A_local')}",
          f"{x.get('B_verdict')}/{x.get('B_local')}",
          f"{x.get('C_verdict')}/{x.get('C_local')}",
          f"{x.get('D_verdict')}/{x.get('D_local')}",
          x.get("C_to_D_local_change")] for x in fp_rows]))
    fc = fp8.get("fp_change") or {}
    A("")
    A(f"- C 未编辑局部 FP：{len(fc.get('C_local_fp_samples') or [])} → D："
      f"{len(fc.get('D_local_fp_samples') or [])}；C→D 解决 FP："
      f"`{fc.get('resolved_C_fp')}`；D 新增 FP：`{fc.get('new_D_fp')}`。")
    A(f"- C 编辑严格漏检（local=Not tampered）："
      f"{len(fc.get('C_edited_not_tampered_samples') or [])} → D："
      f"{len(fc.get('D_edited_not_tampered_samples') or [])}；解决："
      f"`{fc.get('resolved_C_miss')}`；新增严格漏检：`{fc.get('new_D_miss')}`。")
    A(f"- C 编辑局部弃权（local=Uncertain）："
      f"{len(fc.get('C_edited_abstain_samples') or [])} → D："
      f"{len(fc.get('D_edited_abstain_samples') or [])}；弃权→Tampered："
      f"`{fc.get('resolved_C_abstain_to_tampered')}`；Tampered→弃权："
      f"`{fc.get('new_D_abstain_from_tampered')}`。")
    A("")

    # 4. Stability/cost
    A("## 4. 工程稳定性与成本（完整60）")
    A("")
    rows = []
    for arm in "ABCD":
        cm = S[arm]["full60"]["stability_cost"]
        pc = S[arm]["full60"].get("phase_cost") or {}
        rows.append([
            arm,
            fnum(cm.get("expert_calls_mean"), 2),
            fnum(cm.get("model_turns_mean"), 2),
            fnum(cm.get("input_tokens_total"), 0),
            fnum(cm.get("generated_tokens_total"), 0),
            fnum(cm.get("investigation_elapsed_s_mean"), 1),
            fnum(cm.get("synthesis_elapsed_s_mean"), 1),
            fnum(cm.get("end_to_end_elapsed_s_mean"), 1),
            fnum(cm.get("format_retries_total"), 0),
            fnum(cm.get("truncated_calls_total"), 0),
            fnum(cm.get("protocol_violations_total"), 0),
            cm.get("verdict_validation_failed_n"),
            fnum(cm.get("synthesis_completion_rate")),
        ])
    A(md_table(["组", "专家调用均值", "模型轮次均值", "输入token", "输出token",
                "调查+裁决+复核耗时s", "synthesis耗时s", "端到端s",
                "格式重试", "截断", "协议违规", "校验失败", "synthesis完成率"], rows))
    A("")
    A("### 4.0.1 三位专家实际调用次数（完整60）")
    A("")
    rows = []
    for arm in "ABCD":
        eb = S[arm]["full60"].get("expert_breakdown") or {}
        rows.append([
            arm,
            f"{eb.get('probe_calls_total')}/{eb.get('probe_calls_mean_per_sample')}"
            f"/{fnum(eb.get('probe_call_rate'))}",
            f"{eb.get('trufor_calls_total')}/{eb.get('trufor_calls_mean_per_sample')}"
            f"/{fnum(eb.get('trufor_call_rate'))}",
            f"{eb.get('pim_calls_total')}/{eb.get('pim_calls_mean_per_sample')}"
            f"/{fnum(eb.get('pim_call_rate'))}",
            f"{eb.get('all_expert_calls_total')}/{fnum(eb.get('all_expert_calls_mean'),2)}",
        ])
    A(md_table(["组", "PROBE 次数/每样本均值/调用率",
                "TruFor 次数/每样本均值/调用率",
                "PIM 次数/每样本均值/调用率", "专家合计/每样本均值"], rows))
    A("")
    pc = S["D"]["full60"].get("phase_cost") or {}
    A("### 4.1 分阶段 token 与 synthesis 成本（B/C/D 可通过 phase_model_stats "
      "拆分；A 历史格式无 phase 字段为 N/A；synthesis 四组均可统计）")
    A("")
    rows = []
    for arm in "ABCD":
        p = S[arm]["full60"].get("phase_cost") or {}
        rows.append([
            arm, p.get("available_n"),
            fnum(p.get("phase_investigation_input_tokens_sum"), 0),
            fnum(p.get("phase_investigation_generated_tokens_sum"), 0),
            fnum(p.get("phase_verdict_formal_input_tokens_sum"), 0),
            fnum(p.get("phase_verdict_formal_generated_tokens_sum"), 0),
            fnum(p.get("phase_verdict_review_input_tokens_sum"), 0),
            fnum(p.get("phase_verdict_review_generated_tokens_sum"), 0),
            fnum(p.get("phase_verdict_extra_validation_input_tokens_sum"), 0),
            fnum(p.get("phase_verdict_extra_validation_generated_tokens_sum"), 0),
            fnum(p.get("synthesis_input_tokens_sum"), 0),
            fnum(p.get("synthesis_generated_tokens_sum"), 0),
            fnum(p.get("synthesis_elapsed_s_mean"), 2),
        ])
    A(md_table(["组", "可用n", "调查输入", "调查输出", "正式裁决输入", "正式裁决输出",
                "复核输入", "复核输出", "extra纠正输入", "extra纠正输出",
                "synthesis输入", "synthesis输出", "synthesis平均耗时s"], rows))
    A("")
    A("- 耗时字段：`investigation_elapsed_s` 是独立 synthesis 之前的合并耗时（调查+"
      "正式裁决+复核），`synthesis_elapsed_s` 单独；trace/record 仍未记录正式裁决与"
      "复核各自的独立 elapsed_s，按实际可获得数据标 N/A，不推测补齐。")
    A("")
    A("### 4.2 D 最终标签冲突、额外纠正与降级审计")
    A("")
    dd = S["D"]["full60"]["detection"]
    vb = S["D"]["full60"].get("validation_budget") or {}
    A(f"- 最终标签校验失败 D：{dd.get('verdict_validation_failed_n')}；"
      f"标签冲突 D：{dd.get('final_label_conflict_n')}；"
      f"synthesis 完成 D：{dd.get('synthesis_completed_n')}/60。")
    A(md_table(
        ["指标", "D 值"],
        [["validation 状态分布", json.dumps(vb.get("validation_status_counts") or {}, ensure_ascii=False)],
         ["校验纠正成功(pass_after_correction)", vb.get("validation_corrected_success_n")],
         ["校验失败样本", vb.get("validation_failed_samples")],
         ["触发原因分布", json.dumps(vb.get("validation_trigger_reason_counts") or {}, ensure_ascii=False)],
         ["正常模型轮次合计/均值", f"{vb.get('normal_model_turns_total')}/{fnum(vb.get('normal_model_turns_mean'))}"],
         ["extra final-only 轮次合计/样本", f"{vb.get('extra_final_validation_turns_total')}/{vb.get('extra_final_validation_turns_samples_n')}"],
         ["extra final-only 使用样本", vb.get("extra_final_only_samples")],
         ["extra 状态/原因", f"{vb.get('extra_final_only_status_counts')}/{vb.get('extra_final_only_trigger_reason_counts')}"],
         ["local_downgrade 样本/分类", f"{vb.get('local_downgrade_n')}/{vb.get('local_downgrade_classification_counts')}"]]))
    A("")
    A("- 逐样本 normal/extra 轮、触发原因、local_downgrade_audit 与 extra 状态见 "
      "`per_image_60_four_arm.json` / `spatial_citations.json` 与 "
      "`sft_data/deep_dual_investigation_14155_20261219/combined_60/records_60.json`。")
    A("")
    A("### 4.3 D 格式重试/截断/协议违规/重复/预算异常明细")
    A("")
    an = (S["D"]["full60"].get("anomalies") or {})
    A(md_table(
        ["项目", "样本数", "合计次数", "D 样本列表"],
        [["格式重试",
          len(an.get("format_retry_samples") or []),
          sum(int(x.get("count") or 0) for x in (an.get("format_retry_samples") or [])),
          an.get("format_retry_samples")],
         ["截断",
          len(an.get("truncated_samples") or []),
          sum(int(x.get("count") or 0) for x in (an.get("truncated_samples") or [])),
          an.get("truncated_samples")],
         ["协议违规",
          len(an.get("protocol_violation_samples") or []),
          sum(int(x.get("count") or 0) for x in (an.get("protocol_violation_samples") or [])),
          an.get("protocol_violation_samples")],
         ["重复跳过",
          len(an.get("duplicate_skipped_samples") or []),
          sum(int(x.get("count") or 0) for x in (an.get("duplicate_skipped_samples") or [])),
          an.get("duplicate_skipped_samples")],
         ["预算耗尽/强制结案", len(an.get("budget_exhausted_samples") or []),
          len(an.get("forced_conclusion_samples") or []),
          {"budget_exhausted": an.get("budget_exhausted_samples"),
           "forced_conclusion": an.get("forced_conclusion_samples")}]]))
    A("")

    # 5. key cases
    A("## 5. 关键案例（A/B/C/D 与 D 过程）")
    A("")
    rows = []
    for sid, item in key_cases.items():
        def lab(arm):
            x = item.get(arm) or {}
            return f"{x.get('verdict')}/{x.get('local')}"
        rows.append([
            sid, f"{item.get('label')}/{item.get('local_truth')}",
            lab("A"), lab("B"), lab("C"), lab("D"),
            (item.get("D") or {}).get("first_tool"),
            (item.get("D") or {}).get("experts"),
            (item.get("D") or {}).get("turns"),
            (item.get("D_detail") or {}).get("last_check_returns"),
            (item.get("D_detail") or {}).get("spatial_triggered"),
            (item.get("D_detail") or {}).get("spatial_corrected"),
        ])
    A(md_table(["sample_id", "GT 总体/局部", "A", "B", "C", "D", "D首调",
                "D专家", "D轮", "D LC返回", "D空间触发", "D空间修正"], rows))
    A("")
    for sid in key_cases:
        item = key_cases[sid]
        det = item.get("D_detail") or {}
        A(f"### `{sid}`")
        A(f"- A/B/C/D：{item.get('A',{}).get('verdict')}/{item.get('A',{}).get('local')} → "
          f"{item.get('B',{}).get('verdict')}/{item.get('B',{}).get('local')} → "
          f"{item.get('C',{}).get('verdict')}/{item.get('C',{}).get('local')} → "
          f"{item.get('D',{}).get('verdict')}/{item.get('D',{}).get('local')}；"
          f"D first_finish_pre_calls={det.get('first_finish_pre_calls')}，total_turns={item.get('D',{}).get('turns')}，"
          f"experts={item.get('D',{}).get('experts')}，iou_bbox={fnum(item.get('D',{}).get('iou_bbox'))}，"
          f"iou_pixel={fnum(item.get('D',{}).get('iou_pixel'))}。")
        A(f"- D 首次 finish：前调用 {det.get('first_finish_pre_calls')}，"
          f"global/local={det.get('first_finish_global_status')}/"
          f"{det.get('first_finish_local_status')}，双目标陈述="
          f"{det.get('first_finish_both_targets')}，LC 返回={det.get('last_check_returns')}，"
          f"LC后补测={det.get('post_lc_retests')}；validation={det.get('validation_status')}，"
          f"synthesis={det.get('synthesis_status')}；空间触发={det.get('spatial_triggered')}"
          f" codes={det.get('spatial_trigger_codes')} 修正={det.get('spatial_corrected')} "
          f"最终代码={det.get('spatial_final_codes')} 区域类别={det.get('spatial_region_classes')}。")
        if det.get("first_finish_reason"):
            A(f"- D 首次 finish 摘录：{str(det.get('first_finish_reason'))[:400]}")
        A("")

    A("## 6. §14.154 三图前后对照（旧 §14.154→§14.155 D）")
    A("")
    rows = []
    for sid, item in three.items():
        a, b = item["154"], item["155"]
        rows.append([
            sid, f"{a['verdict']}/{a['local']}",
            f"{b['verdict']}/{b['local']}",
            f"{a['turns']}→{b['turns']}",
            f"{a['experts']}→{b['experts']}",
            f"{a['validation_status']}→{b['validation_status']}",
            f"{a['synthesis_status']}→{b['synthesis_status']}",
            b.get("spatial_review_codes"),
        ])
    A(md_table(["sample_id", "§14.154", "D", "轮次", "专家",
                "validation", "synthesis", "D空间复核codes"], rows))
    A("")

    # 7. questions
    A("## 7. 七个问题的直接回答")
    A("")
    d_auto = S["D"]["full60"]["autonomy"]
    c_auto = S["C"]["full60"]["autonomy"]
    b_auto = S["B"]["full60"]["autonomy"]
    d_stop = S["D"]["full60"].get("stop_semantics") or {}
    c_stop = S["C"]["full60"].get("stop_semantics") or {}
    d_det = S["D"]["full60"]["detection"]
    c_det = S["C"]["full60"]["detection"]
    a_det = S["A"]["full60"]["detection"]
    b_det = S["B"]["full60"]["detection"]
    A("1. **首次裁决前主动补测是否增加？** "
      f"结论：文本语义明显改善，但行为上没有真正增加主动补测。证据：D 首裁前局部已测 "
      f"{d_auto.get('first_verdict_local_measured_n')}/60（C "
      f"{c_auto.get('first_verdict_local_measured_n')}，B "
      f"{b_auto.get('first_verdict_local_measured_n')}），两维均测 "
      f"{d_auto.get('first_verdict_both_measured_n')}/60（C "
      f"{c_auto.get('first_verdict_both_measured_n')}），首裁前≥2次调用 "
      f"{d_auto.get('first_verdict_ge2_experts_n')}/60（C "
      f"{c_auto.get('first_verdict_ge2_experts_n')}）；首次 finish 前专家调用 1/2/3+ "
      f"分布 D={d_stop.get('first_finish_pre_call_distribution')} vs C="
      f"{c_stop.get('first_finish_pre_call_distribution')}（1次即finish仍 "
      f"{d_stop.get('first_finish_after_1_call_n')}/60）；主动补测样本/次数 "
      f"{d_stop.get('active_before_first_formal_samples_n')}样本/"
      f"{d_stop.get('active_before_first_formal_calls_total')}次（C "
      f"{c_stop.get('active_before_first_formal_samples_n')}/"
      f"{c_stop.get('active_before_first_formal_calls_total')}）；PROBE首调后主动补局部率 "
      f"{fnum(d_stop.get('probe_first_proactive_local_rate'),3)}（C "
      f"{fnum(c_stop.get('probe_first_proactive_local_rate'),3)}），仅小幅波动。"
      "文本上 D 首次 finish 同时说明两目标 60/60、充分证据 58/60（C 11/60）、歧义 27/60"
      "（C 2/60）、不可用/失败 8/60（C 0/60）、未调查局部写成未发现局部编辑 0（C 5），"
      "说明提示语义生效但未转化为更多主动调用。")
    A("2. **是否降低对 LAST CHECK 的依赖？** "
      f"结论：未实质降低，仍高度依赖。D LAST CHECK 返回样本 "
      f"{d_auto.get('last_check_returns_samples_n')}/60、次数 "
      f"{d_auto.get('last_check_returns_total')}，LC 后补测 "
      f"{d_auto.get('post_last_check_retest_samples_n')}/60 样本、"
      f"{d_auto.get('post_last_check_retest_calls_total')} 次；C 返回 "
      f"{c_auto.get('last_check_returns_samples_n')}/60、{c_auto.get('last_check_returns_total')} 次，"
      f"后补测 {c_auto.get('post_last_check_retest_samples_n')}/60、"
      f"{c_auto.get('post_last_check_retest_calls_total')} 次（B 返回 "
      f"{b_auto.get('last_check_returns_samples_n')}/60、{b_auto.get('last_check_returns_total')} 次）。"
      f"D 仅PROBE首finish {d_stop.get('probe_only_first_finish_samples_n')}/60 例，"
      f"其中被 LAST CHECK 拉回 {d_stop.get('probe_only_first_finish_lc_return_samples_n')} 例"
      f"（拉回率 {fnum(d_stop.get('probe_only_first_finish_lc_return_rate'),3)}）；"
      f"LC 后出现旧 finish 理由重复/仍称局部未测的样本 "
      f"{d_stop.get('post_lc_finish_stale_unmeasured_local_n')} 例"
      f"（{d_stop.get('post_lc_finish_stale_unmeasured_local_samples')}）。")
    A("3. **§14.150 局部首调和 §14.151 证据采纳收益是否保留？** "
      f"结论：局部首调能力保留并略增，但 §14.151 强证据采纳收益未保留。"
      f"D 首调 probe/trufor/pim={S['D']['full60']['basic_behavior']['first_tool_distribution']}"
      f"（C {S['C']['full60']['basic_behavior']['first_tool_distribution']}），具体局部疑点局部首调率 "
      f"{fnum(d_auto.get('first_specific_local_suspicion_local_first_rate'))}（C "
      f"{fnum(c_auto.get('first_specific_local_suspicion_local_first_rate'))}），明确局部疑点 "
      f"{fnum(d_auto.get('clear_local_suspicion_local_first_rate'))}（C "
      f"{fnum(c_auto.get('clear_local_suspicion_local_first_rate'))}）；但 PIM 首调 3→0。"
      f"强 TruFor 采纳 {_adp(S,'D','full60','strong_trufor_candidates_adopted')}/"
      f"{_adp(S,'D','full60','strong_trufor_candidates_total')}="
      f"{fnum(_adp(S,'D','full60','strong_trufor_adopted_rate'))}（C "
      f"{fnum(_adp(S,'C','full60','strong_trufor_adopted_rate'))}），双专家同区采纳 "
      f"{_adp(S,'D','full60','dual_same_region_adopted')}/"
      f"{_adp(S,'D','full60','dual_same_region_candidates')}="
      f"{fnum(_adp(S,'D','full60','dual_same_region_adoption_rate'))}（C "
      f"{fnum(_adp(S,'C','full60','dual_same_region_adoption_rate'))}），强 PIM 采纳 "
      f"{(S['D']['full60'].get('evidence_adoption_155') or {}).get('strong_pim_candidates_adopted')}/"
      f"{(S['D']['full60'].get('evidence_adoption_155') or {}).get('strong_pim_candidates_total')}="
      f"{fnum((S['D']['full60'].get('evidence_adoption_155') or {}).get('strong_pim_adoption_rate'))}"
      f"（C {fnum((S['C']['full60'].get('evidence_adoption_155') or {}).get('strong_pim_adoption_rate'))}）；"
      f"强候选总采纳率 {fnum((S['D']['full60'].get('evidence_adoption_155') or {}).get('strong_any_adoption_rate'))}"
      f"（C {fnum((S['C']['full60'].get('evidence_adoption_155') or {}).get('strong_any_adoption_rate'))}）。"
      "强采纳率下降部分来自水印/弱候选 FP 减少，但编辑 Tampered 检出与局部正确率同时下降，"
      "不能视为保留收益。")
    A("4. **空间引用一致性是否改善、是否误伤合理扩展？** "
      f"结论：局部改善但覆盖有限、仍有未解决和误伤风险。D 触发空间复核 "
      f"{_spatial(S,'spatial_review_triggered_samples_n')}/60 样本/"
      f"{_spatial(S,'spatial_review_last_check_checks_total')} 条检查，修正 "
      f"{_spatial(S,'spatial_review_corrected_samples_n')}，最终未解决 "
      f"{_spatial(S,'spatial_final_unresolved_samples_n')}（"
      f"{_spatial(S,'spatial_final_unresolved_samples')}），最终区域与引用候选分离 "
      f"{_spatial(S,'spatial_final_region_disjoint_from_cited_samples_n')}，请求区低响应 "
      f"{_spatial(S,'spatial_requested_low_response_samples_n')} 例，合理语义扩展保留 "
      f"{_spatial(S,'spatial_semantic_expansion_explained_samples_n')} 例（"
      f"{_spatial(S,'spatial_semantic_expansion_explained_samples')}）；"
      f"触发代码 {_spatial(S,'spatial_review_trigger_codes')}，最终代码 "
      f"{_spatial(S,'spatial_final_finding_codes')}；误引用审计 D 0 样本（C "
      f"{_adp(S,'C','full60','misreference_suspect_samples')}）。"
      "改善案例：9e37 从引用他处 TruFor 改为仅引用 PIM 实际候选；67476 修正引用后由 Uncertain→Tampered。"
      "风险：026 edited 因 bbox/请求区低响应与 PIM 同区引用反馈由 Fake/Tampered 降至 Fake/Uncertain；"
      "026 original 不同区证据作同区支持、dfe5 文字与结构化同区冲突在复核后仍保留（2例未解决）。"
      "语义扩展锚点允许解释场景未出现被固定 IoU 否决，但样本仅1例，需继续观察。")
    A("5. **相比 main 和 §14.152 的准确率/局部FP/定位/成本如何？** "
      f"总体正确 A/B/C/D={a_det['overall_correct']}/{b_det['overall_correct']}/"
      f"{c_det['overall_correct']}/{d_det['overall_correct']}（准确率 "
      f"{fnum(a_det['overall_accuracy'])}/{fnum(b_det['overall_accuracy'])}/"
      f"{fnum(c_det['overall_accuracy'])}/{fnum(d_det['overall_accuracy'])}）；"
      f"局部正确 {a_det['local_correct']}/{b_det['local_correct']}/"
      f"{c_det['local_correct']}/{d_det['local_correct']}；"
      f"未编辑局部FP {a_det['unedited_local_fp']}/{b_det['unedited_local_fp']}/"
      f"{c_det['unedited_local_fp']}/{d_det['unedited_local_fp']}（D 较 C 少2但较 A 多3）；"
      f"真图总体FP {a_det['real_fp']}/{b_det['real_fp']}/{c_det['real_fp']}/{d_det['real_fp']}；"
      f"总体/局部弃权 {a_det['overall_abstain']}/{b_det['overall_abstain']}/"
      f"{c_det['overall_abstain']}/{d_det['overall_abstain']} 与 "
      f"{a_det['local_abstain']}/{b_det['local_abstain']}/"
      f"{c_det['local_abstain']}/{d_det['local_abstain']}（D 明显更保守）；"
      f"both {a_det['both_correct']}/{b_det['both_correct']}/"
      f"{c_det['both_correct']}/{d_det['both_correct']}；"
      f"bbox IoU {fnum(a_det['iou_bbox_mean_edited'])}/{fnum(b_det['iou_bbox_mean_edited'])}/"
      f"{fnum(c_det['iou_bbox_mean_edited'])}/{fnum(d_det['iou_bbox_mean_edited'])}；"
      f"pixel IoU {fnum(a_det['iou_pixel_mean_edited'])}/{fnum(b_det['iou_pixel_mean_edited'])}/"
      f"{fnum(c_det['iou_pixel_mean_edited'])}/{fnum(d_det['iou_pixel_mean_edited'])}；"
      f"定位命中 {a_det['localization_hit_pixel_ge_0.1_n']}/{b_det['localization_hit_pixel_ge_0.1_n']}/"
      f"{c_det['localization_hit_pixel_ge_0.1_n']}/{d_det['localization_hit_pixel_ge_0.1_n']}；"
      f"专家均值/轮次均值 D={fnum(_cost(S,'D','full60','expert_calls_mean'),2)}/"
      f"{fnum(_cost(S,'D','full60','model_turns_mean'),2)}（C "
      f"{fnum(_cost(S,'C','full60','expert_calls_mean'),2)}/"
      f"{fnum(_cost(S,'C','full60','model_turns_mean'),2)}），端到端均值 D="
      f"{fnum(_cost(S,'D','full60','end_to_end_elapsed_s_mean'),1)}s（C "
      f"{fnum(_cost(S,'C','full60','end_to_end_elapsed_s_mean'),1)}s，A "
      f"{fnum(_cost(S,'A','full60','end_to_end_elapsed_s_mean'),1)}s）；"
      f"输入 token {fnum(_cost(S,'A','full60','input_tokens_total'),0)}/"
      f"{fnum(_cost(S,'B','full60','input_tokens_total'),0)}/"
      f"{fnum(_cost(S,'C','full60','input_tokens_total'),0)}/"
      f"{fnum(_cost(S,'D','full60','input_tokens_total'),0)}，"
      f"格式重试 {fnum(_cost(S,'A','full60','format_retries_total'),0)}/"
      f"{fnum(_cost(S,'B','full60','format_retries_total'),0)}/"
      f"{fnum(_cost(S,'C','full60','format_retries_total'),0)}/"
      f"{fnum(_cost(S,'D','full60','format_retries_total'),0)}。"
      "结论：D 相比 C 总体正确 -2、局部正确 -8、both -5、定位 IoU 下降、弃权大增、成本 +27%；"
      "相对 main (A) 差距更大；仅未编辑局部FP较 C 改善2、理论协议校验失败0但格式重试/截断/协议违规上升。")
    A("6. **哪些问题已经解决，哪些仍适合 SFT？** "
      "已解决/工程闭环：I-02 标签冲突优先、反馈合并、extra final-only 预算与降级审计在本轮延续，"
      "D validation_failed=0、pass_after_correction=4、synthesis 60/60、无 extra 真实触发；"
      "I-06 的提示文本冲突已统一，首次 finish 60/60 说明两目标、0 例把未调查局部写成未发现局部编辑；"
      "I-03/§14.155 空间核对已接入 LAST CHECK 触发8样本/10条、修正4、最终区域与引用候选分离0、"
      "保持合理语义扩展1例；§14.153 CSV 导出保持修复；I-07 低 PROBE+Tampered 冲突样本由1降0。"
      "仍未解决或退化：主动补测未增加、LAST CHECK 依赖未降低（40样本返回）、"
      "强证据采纳率下降（强TruFor 47.1% vs C 64.7%、强PIM 55.6% vs C 100%）、"
      "局部正确30 vs C38、局部弃权23 vs C12、总体弃权10 vs C6、编辑Tampered检出10 vs C12、"
      "定位IoU下降、格式重试21/截断18/协议违规2 vs C6/4/1、2例空间未解决、"
      "2例 LC 后旧 finish 理由重复仍称局部未测（Firefly/63067），以及水印/自然结构/生成伪影误报"
      "（I-04/I-05/I-11）、跨区/选择性采纳与低价值 PIM（I-08/I-09/I-10）仍存在。"
      "适合 SFT 的核心：停止决策与主动补测（I-01/I-06 行为）、强/同区证据采纳与校准"
      "（I-05/I-09）、低 PROBE 规则遵循（I-07）、水印/非目标结构解释与空间引用（I-04/I-08）；"
      "工程已修复项不必重复训练。")
    A("7. **当前版本是否适合作为下一阶段 SFT 候选基线？** "
      "结论：**不适合直接作为下一阶段 SFT 唯一候选基线，建议不将 D 升级为基线**。"
      "理由：相对 C，完整60 总体正确50→48、局部正确38→30、both35→30、"
      "局部弃权12→23、总体弃权6→10、编辑Tampered 12→10、定位命中11→9、"
      "强证据采纳率明显下降、端到端均值178.6→227.0s、格式重试6→21、截断4→18、协议违规1→2；"
      "相对 main(A) 总体53/局部42/both40更远。D 的工程亮点（validation0、synthesis60/60、"
      "空间核对、错误拒答减少、文本语义改善、未编辑FP8→6）不足以抵消系统性保守化/弃权增加与"
      "采纳退化。建议：检测稳定性继续以 A（§14.141 main）为参照，或先针对 D 的弃权/采纳/停止"
      "做最小修复后再评估；若进入 SFT，以本报告的停止/采纳/空间一致正反例为目标能力数据，"
      "原60/200只作评测不入训练集，当前 D 不作为训练输出基线。")
    A("")
    A("## 8. 文件与说明")
    A("")
    A("- 汇总：`analysis/summary.json`；逐图：`per_image_60_four_arm.json/csv`；"
      "结束语义：`finish_semantics.csv`；空间：`spatial_citations.json/csv`；"
      "FP8：`fp8_changes.json/csv`；案例：`key_cases.json`；三图对照："
      "`three_image_154_vs_155.json`；provenance：`provenance.json`。")
    A("- D 组合60：`combined_60/records_60.json/jsonl`、`samples_60.json`、"
      "`trace_index.json`。原始运行：`runs/representative`、`runs/batch1`、"
      "`runs/batch2`。")
    A("- 历史缺失指标（A 无 phase/abstention/finish 字段）按 N/A 标记；"
      "不推测补齐。")
    (ANALYSIS / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    # README compact
    R = []
    R.append("# §14.155 深判调查结束语义与空间证据引用一致性（A/B/C/D）")
    R.append("")
    R.append("- 分支 `codex/deep-investigation-state`；D 沿用 §14.152/§14.154 配置，"
             "只改 §14.155 调查结束语义、空间证据引用一致性与 §14.154 验证/预算。")
    R.append(f"- 覆盖：A/B/C/D={cov.get('n_a')}/{cov.get('n_b')}/{cov.get('n_c')}/"
             f"{cov.get('n_d')}；D prompt mismatch="
             f"{provenance.get('d_artifact_mismatch_n')}。")
    R.append("- 完整对照见 `analysis/report.md`；原始 records/traces 见 `combined_60/`、"
             "`runs/representative/`、`runs/batch1/`、`runs/batch2/`。")
    R.append("")
    R.append("| 指标 | A main | B 14.149 | C 14.152 | D 14.155 |")
    R.append("|---|---:|---:|---:|---:|")
    for label, key in [("总体正确", "overall_correct"),
                       ("局部正确", "local_correct"),
                       ("both正确", "both_correct"),
                       ("真图FP", "real_fp"),
                       ("未编辑局部FP", "unedited_local_fp"),
                       ("bbox IoU", "iou_bbox_mean_edited"),
                       ("pixel IoU", "iou_pixel_mean_edited")]:
        R.append(f"| {label} | " + " | ".join(
            fnum(S[arm]["full60"]["detection"].get(key))
            for arm in "ABCD") + " |")
    R.append("")
    R.append("- 首调 probe/trufor/pim（D）："
             f"{S['D']['full60']['basic_behavior']['first_tool_distribution']}；"
             f"首裁前局部已测 D/C/B="
             f"{d_auto.get('first_verdict_local_measured_n')}/"
             f"{c_auto.get('first_verdict_local_measured_n')}/"
             f"{b_auto.get('first_verdict_local_measured_n')}；"
             f"LAST CHECK 返回样本 D/C="
             f"{d_auto.get('last_check_returns_samples_n')}/"
             f"{c_auto.get('last_check_returns_samples_n')}；"
             f"LC后补测次数 D/C="
             f"{d_stop.get('post_lc_retest_calls_total')}/"
             f"{c_stop.get('post_lc_retest_calls_total')}。")
    R.append("- D 空间复核触发/修正/最终未解决="
             f"{_spatial(S,'spatial_review_triggered_samples_n')}/"
             f"{_spatial(S,'spatial_review_corrected_samples_n')}/"
             f"{_spatial(S,'spatial_final_unresolved_samples_n')}；"
             f"合理扩展样本={_spatial(S,'spatial_semantic_expansion_explained_samples_n')}。")
    R.append(f"- 弃权/稳定：总体/局部弃权 D/C={d_det['overall_abstain']}/{d_det['local_abstain']}"
             f" vs {c_det['overall_abstain']}/{c_det['local_abstain']}；"
             f"validation_failed D/C={d_det['verdict_validation_failed_n']}/"
             f"{c_det['verdict_validation_failed_n']}；synthesis完成 D/C="
             f"{d_det['synthesis_completed_n']}/{c_det['synthesis_completed_n']}；"
             f"端到端均值 D/C={fnum(_cost(S,'D','full60','end_to_end_elapsed_s_mean'),1)}/"
             f"{fnum(_cost(S,'C','full60','end_to_end_elapsed_s_mean'),1)}s。")
    R.append("- 结论：协议与空间引用有改善（validation失败0、synthesis60/60、空间修正4/未解决2），"
             "但完整60相对C总体/局部正确下降、弃权与成本上升、强证据采纳率下降；"
             "暂不适合作为下一阶段SFT唯一候选基线，详见七问回答。")
    R.append("- 详细七问回答、FP8逐图变化、成本、关键案例见 `analysis/report.md`。")
    (EXP / "README.md").write_text("\n".join(R) + "\n", encoding="utf-8")
    print(f"wrote {ANALYSIS / 'report.md'} and {EXP / 'README.md'}")


if __name__ == "__main__":
    build_report()
