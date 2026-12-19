#!/usr/bin/env python3
"""Render §14.153 offline error-analysis report from extracted JSON."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "offline_analysis_14153_20261219"
A = OUT / "analysis"


def lj(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def cell(s: Any, n: int = 0) -> str:
    t = "" if s is None else str(s)
    t = t.replace("|", "\\|").replace("\n", " ").replace("\r", " ")
    if n and len(t) > n:
        t = t[:n - 1] + "…"
    return t


def num(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        t = f"{v:.{nd}f}".rstrip("0").rstrip(".")
        return t or "0"
    return str(v)


def table(headers: List[str], rows: List[List[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(cell(x) for x in r) + " |")
    return "\n".join(out) + "\n"


def fmt_bbox(b):
    return str(b) if b else "—"


def candidate_line(c: dict) -> str:
    parts = [f"{c.get('candidate_id')} bbox={c.get('bbox')}",
             f"来源={'/'.join(c.get('sources') or [])}"]
    if c.get("trufor_response") is not None:
        parts.append(f"TruFor响应={num(c.get('trufor_response'),3)}/可靠性={num(c.get('trufor_reliability'),3)}")
    if c.get("pim_response") is not None:
        parts.append(f"PIM响应={num(c.get('pim_response'),3)}")
    parts.append(f"strong={num(c.get('is_strong'))}(TruFor={num(c.get('trufor_strong'))},PIM={num(c.get('pim_strong'))})")
    if c.get("dual_same_region"):
        parts.append(f"双专家同区IoU={num(c.get('overlap_iou'),3)}")
    if c.get("overlap_bbox"):
        parts.append(f"交叠bbox={c.get('overlap_bbox')}")
    if c.get("iou_with_final_bbox") is not None:
        parts.append(f"与最终bbox IoU={num(c.get('iou_with_final_bbox'),3)}")
    if c.get("cited_in_final") is not None:
        parts.append(f"cited_in_final={num(c.get('cited_in_final'))}")
    return "；".join(parts)


def main():
    S = lj(A / "summary.json")
    FP = lj(OUT / "fp8_analysis.json")
    POS = lj(OUT / "positive_pairs.json")
    STOP = lj(OUT / "stop60_analysis.json")
    CONF = lj(OUT / "label_conflict_analysis.json")
    STRONG = lj(OUT / "strong_before_pim.json")
    AUDIT = lj(OUT / "audit_continue_needed_events.json")
    ISSUES = lj(OUT / "issue_matrix.json")["issues"]
    PRIOR = lj(OUT / "issue_matrix.json")["prior_attempts"]
    SFT = lj(OUT / "issue_matrix.json")["sft_plan"]
    BASE = S["baseline_metrics_14152"]
    REC = S["baseline_recommendation"]
    L: List[str] = []
    L.append("# §14.153 §14.152 完整60图离线错例分析报告\n")
    L.append(f"- 生成时间：{S.get('generated_at', '—')}；离线分析不重新运行模型/专家。")
    L.append("- 数据来源：§14.152 `sft_data/deep_dual_investigation_14152_20261219/combined_60/records_60.json`（C=§14.151 运行时完整60）、§14.149 B 完整60、§14.141 A 正式 main 完整60、原始 `samples_60.json`；全部为离线复用已有 records/traces/证据 token/候选/原图/热图，不重新运行模型或专家。")
    L.append("- 边界：未修改任何运行时提示词/控制器/专家/阈值/缓存，未开展 SFT/200图复测，未合并 main；分析脚本与产物在 `sft_data/offline_analysis_14153_20261219/`。")
    L.append("- 坐标口径统一为 `[ymin, xmin, ymax, xmax]`（归一化 0-1000，原图坐标系）；本报告所有专家候选/最终区域均按此解释。已人工查看 8 张原图、TruFor 异常图/可靠性图/PIM 异常图及局部裁剪（artifact 路径见逐图卡）。\n")

    # ------------------------------------------------------------------ 1
    L.append("## 1. 8张局部误报逐图分析及正反例对照\n")
    L.append(f"- C 未编辑但判局部 Tampered 共 **8/42** 张（2 张真实照片 + 6 张未编辑生成图）：" + "、".join(f"`{s}`" for s in S["fp8_ids"]) + "。")
    L.append(f"- A/B/C 历史误报集合：A {len(S['fp8_summary']['fp_by_arm_a_b_c']['A'])} 张、B {len(S['fp8_summary']['fp_by_arm_a_b_c']['B'])} 张、C {len(S['fp8_summary']['fp_by_arm_a_b_c']['C'])} 张；集合差异见逐图第 6 点与 §1.4。\n")
    L.append("### 1.1 8张误报总览\n")
    rows = []
    for sid in S["fp8_ids"]:
        c = FP[sid]
        strong_tf = [x for x in c["candidates"] if x.get("trufor_strong")]
        strong_pim = [x for x in c["candidates"] if x.get("pim_strong")]
        dual = [x for x in c["candidates"] if x.get("dual_same_region")]
        rows.append([
            sid, f"{c['label']}/{c['local_truth']}", c.get("first_tool"),
            "→".join(c.get("order") or []), f"{c['final_verdict']}/{c['final_local']}",
            len([x for x in c["candidates"] if x.get("trufor_response") is not None]),
            len(strong_tf), strong_pim[0].get("candidate_id") if strong_pim else "无",
            dual[0].get("candidate_id") + f"(IoU={num(dual[0].get('overlap_iou'),3)})" if dual else "无",
            fmt_bbox(c.get("final_bbox")),
            f"{c['arms']['A']['verdict']}/{c['arms']['A']['local']} | {c['arms']['B']['verdict']}/{c['arms']['B']['local']}",
            c["curated"]["response_source"],
        ])
    L.append(table(["样本", "GT(总体/局部)", "首调", "实际顺序", "C最终", "TruFor候选数", "强TruFor", "强PIM", "双专家同区", "最终bbox", "A结果 / B结果", "来源归类"], rows))
    L.append("\n### 1.2 逐图完整分析\n")
    for idx, sid in enumerate(S["fp8_ids"], 1):
        c = FP[sid]
        cu = c["curated"]
        L.append(f"\n#### 1.2.{idx} `{sid}`\n")
        L.append(f"- 数据/真值：{c.get('dataset')}/{c.get('group')}；GT **{c['label']}/{c['local_truth']}**；C 输出 **{c['final_verdict']}/{c['final_local']}**；顺序 `{'→'.join(c.get('order') or [])}`；专家调用 {c.get('expert_calls')}，模型轮次 {c.get('model_turns')}；图像 `{c.get('image_path')}`（尺寸 {c.get('image_size')}）。")
        L.append(f"- 产物：原图 `{c['artifacts'].get('original_image')}`；TruFor/PIM artifact 路径：`{json.dumps({k: v.get('paths') for k, v in (c.get('artifacts') or {}).items() if k != 'original_image'}, ensure_ascii=False)}`。\n")
        # 1
        pf = c.get("first_planning") or {}
        L.append("**1) 模型最初观察与首调专家理由**\n")
        L.append(f"- 首轮 Visual Observation：{cell(pf.get('Visual Observation'), 900)}")
        L.append(f"- 首轮 Suspected Anomalies：{cell(pf.get('Suspected Anomalies'), 500)}")
        L.append(f"- 首轮 Suspected Region：{cell(pf.get('Suspected Region'), 300)}")
        L.append(f"- 首轮 Tool Target & Hypothesis：{cell(pf.get('Tool Target & Hypothesis'), 600)}")
        L.append(f"- 实际首调：`{c.get('first_tool')}`，模型首轮输出 call：{json.dumps(c.get('first_call_in_output'), ensure_ascii=False)}。\n")
        # 2
        L.append("**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**\n")
        L.append(f"- 画面内容：{cu['visual_scene']}")
        L.append(f"- 专家返回概括：{cu['candidate_content']}")
        erows = []
        for cand in c["candidates"]:
            erows.append([
                cand.get("candidate_id"), cand.get("bbox"),
                "/".join(cand.get("sources") or []),
                num(cand.get("trufor_response"), 3),
                num(cand.get("trufor_reliability"), 3),
                num(cand.get("pim_response"), 3),
                num(cand.get("is_strong")),
                num(cand.get("dual_same_region")),
                num(cand.get("overlap_iou"), 3),
                num(cand.get("iou_with_final_bbox"), 3),
                "是" if (cand.get("iou_with_final_bbox") or 0) >= 0.5 else "否",
                "是" if cand.get("cited_in_final") else "否",
            ])
        L.append(table(["候选", "bbox [ymin,xmin,ymax,xmax]", "来源", "TruFor均值", "TruFor可靠性", "PIM均值", "强候选", "同区", "同区IoU", "与最终bbox IoU", "实际对应最终bbox(IoU≥0.5)", "controller cited_in_final(宽口径)"], erows))
        pim_rc = c.get("pim_region_check")
        if pim_rc:
            req = pim_rc.get("requested_region")
            if req:
                L.append(f"- PIM 请求区域：bbox={req.get('bbox')}，mean={num(req.get('mean_response'),4)}，peak={num(req.get('peak_response'),4)}，高响应占比={num(req.get('high_response_fraction'),3)}，高响应像素={req.get('high_response_pixels')}，same_region_support={req.get('same_region_support')}（{cell(req.get('same_region_support_basis'),200)}）。")
            else:
                prior = pim_rc.get("prior_candidate_regions") or []
                L.append(f"- PIM 请求区域：未提供 bbox；prior_candidate_regions={json.dumps(prior, ensure_ascii=False)[:500]}。")
            L.append(f"- PIM 独立候选：{json.dumps(pim_rc.get('independent_candidate_details'), ensure_ascii=False)}")
            L.append(f"- PIM 全图实际高响应：{json.dumps(pim_rc.get('actual_high_response'), ensure_ascii=False)}\n")
        else:
            L.append("- PIM：本样本未调用（无 `pim_region_check`）。\n")
        # 3
        L.append("**3) 是否真正同区 / 是否混用不同候选区域**\n")
        L.append(f"- 结论：{cu['same_region_verdict']}\n")
        # 4
        L.append("**4) 模型解释、采纳轮次与关键原始输出**\n")
        L.append(f"- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn {c.get('adoption_turn')}；关键原始输出：{cell(c.get('adoption_quote'), 1200)}")
        if c.get("finish_quotes"):
            fq = c["finish_quotes"]
            L.append(f"- finish_investigation 理由（共 {len(fq)} 次）：" + " || ".join(f"T{x['turn']}: {cell(x['text'],450)}" for x in fq))
        L.append(f"- 最终 reasoning：{cell(c.get('final_reasoning'), 1000)}")
        L.append(f"- 模型如何解释/问题：{cu['model_issue']}\n")
        # 5
        L.append("**5) 响应来源与现有证据能否支持解释**\n")
        L.append(f"- 来源判断：{cu['response_source']}")
        L.append(f"- 证据支持度：{cu['evidence_support']}\n")
        # 6
        L.append("**6) 对照正式 main（A）与 §14.149（B）**\n")
        arm_rows = []
        for arm in "ABC":
            a = c["arms"][arm]
            arm_rows.append([arm, f"{a.get('verdict')}/{a.get('local')}", "→".join(a.get("order") or []) or "—",
                             json.dumps(a.get("regions")), num(a.get("expert_calls")),
                             num(a.get("verdict_validation_failed")), cell(a.get("reasoning_excerpt"),500)])
        L.append(table(["组", "结果", "顺序", "最终区域", "专家调用", "校验失败", "Reasoning 摘录"], arm_rows))
        L.append(f"- A/B 对照结论：{cu['ab_summary']}\n")
        # 7
        L.append("**7) 正反例配对与如何在减误报同时保留隐性编辑检出**\n")
        prs = []
        for pair in cu["positive_pairs"]:
            ps = POS[pair["sample_id"]]
            bc = ps.get("best_candidate") or {}
            prs.append([
                pair["sample_id"], f"{ps.get('final_verdict')}/{ps.get('final_local')}",
                "→".join(ps.get("order") or []), fmt_bbox(ps.get("final_bbox")),
                f"{bc.get('candidate_id')}:{bc.get('bbox')}",
                f"TruFor {num(bc.get('trufor_response'),3)}/{num(bc.get('trufor_reliability'),3)}",
                f"PIM {num(bc.get('pim_response'),3)}",
                f"strong={num(bc.get('is_strong'))} dual={num(bc.get('dual_same_region'))} IoU={num(bc.get('overlap_iou'),3)}",
                pair["why"],
            ])
        L.append(table(["正例样本", "结果(真值Tampered)", "顺序", "最终bbox", "采纳候选/bbox", "TruFor响应/可靠性", "PIM响应", "强度/同区", "配对说明"], prs))
        L.append(f"- 减少误报同时保留检出的建议：{cu['mitigation']}\n")

    L.append("\n### 1.3 全部正例配对汇总（证据特征相似、真实编辑且成功检出）\n")
    prows = []
    for sid, ps in POS.items():
        bc = ps.get("best_candidate") or {}
        prows.append([
            sid, "→".join(ps.get("order") or []), fmt_bbox(ps.get("final_bbox")),
            f"{bc.get('candidate_id')} bbox={bc.get('bbox')}",
            f"{num(bc.get('trufor_response'),3)}/{num(bc.get('trufor_reliability'),3)}",
            num(bc.get("pim_response"),3), num(bc.get("is_strong")),
            num(bc.get("dual_same_region")), num(bc.get("overlap_iou"),3),
            num(bc.get("iou_with_final_bbox"),3),
            cell(ps.get("reasoning_excerpt"), 220),
        ])
    L.append(table(["正例", "顺序", "最终bbox", "最终对应候选", "TruFor响应/可靠性", "PIM响应", "strong", "dual", "同区IoU", "候选-最终IoU", "Reasoning 摘录"], prows))
    L.append("\n### 1.4 A/B/C 8张误报集合与变化\n")
    L.append(table(["组", "未编辑局部FP数", "样本列表"], [
        [arm, len(S["fp8_summary"]["fp_by_arm_a_b_c"][arm]),
         "、".join(S["fp8_summary"]["fp_by_arm_a_b_c"][arm])]
        for arm in "ABC"]))
    L.append("- 交集/差异：C 的 8 张中，`SD15` 与 `eb081 original` 也是 A 的 FP（A 无水位/水印排除），`dfe5` 与 `eb016 original` 也是 B 的 FP；`9e37`、`62b`、`Firefly 20af`、`eb026 original` 为 C 新增 FP（B 未 FP，A 未 FP）；B 的 `Glide`、`eb70`、`3aac`、`eb045 original` 在 C 中不再是局部 FP。说明 C 没有简单继承 A/B 的误差集合：§14.150/§14.151 的首调局部、强 TruFor 独立支持、同区非强互证、PIM 独立强支持规则在提升采纳/局部召回的同时引入了新的 FP 类型。")
    L.append("\n### 1.5 误报机制归因矩阵\n")
    mech = [
        ["局部专家自身产生高响应（水印/自然主体/生成伪影）", "SD15（TruFor镜框0.776/0.650）、62b（TruFor 0.840/0.474 + PIM0.853）、Firefly（PIM手臂0.925）、dfe5（PIM人脸0.955）、eb081/026/016 original（水印TruFor0.873-0.896/PIM0.818-0.902）、9e37（PIM黄椅0.817/TruFor弱）"],
        ["模型误读响应强度/可靠性", "eb016 original（PIM请求区域均值0.400/高响应占比0.409被描述为支持；PIM强档需≥0.90）；其余多数样本模型引用了数值本身，问题是对非强/弱重叠的充分性误判（62b/dfe5）或同区定义误用（dfe5 IoU0.412称同区支持）"],
        ["模型错误融合不同区域证据", "9e37（请求区域PIM零响应，PIM c1在区外黄椅，TruFor c4/c5区外；最终bbox与两专家均不重叠仍用两证据）；dfe5（弱重叠IoU0.412被当同区强支持）；Firefly/eb081/eb026/016（PIM与TruFor不同/同区但实质是独立候选或水印，模型表述边界需区分）"],
        ["模型将整图生成伪影误认为后续局部编辑", "SD15（AI生成太阳镜边缘）、Firefly（生成自拍手臂）、dfe5（生成人脸/上身）、eb016 original（生成器水印误当后期添加）；62b为真实照片自然主体高响应（非生成伪影）"],
        ["模型知道存在其他合理解释仍过度采纳", "eb081 original（PIM planning已写右下角Parti ImagenSR水印仍采纳）、eb016 original（明确看到Imagen水印但称可能后期添加）、Firefly（B正确指出手臂自然无编辑；C忽略）、9e37（模型自己承认两工具均不覆盖请求区域仍凭视觉判Tampered）"],
        ["模型视觉/空间坐标错误", "9e37（Suspected Region标黄椅但bbox落白椅；PIM实际在黄椅却称区外；最终bbox无工具支持）；eb026 original（最终称无水印，实际右下角Imagen清晰可见）"],
    ]
    L.append(table(["机制", "8张案例与证据"], mech))
    L.append("- 小结：8 张中没有一张能由真实局部编辑解释；专家高响应分布在 **水印3张（081/026/016 original）**、**生成人物/前景伪影3张（SD15/Firefly/dfe5）**、**真实照片自然显著物体2张（9e37/62b）**。模型侧的核心放大器是 §14.151 深判 CN_DEEP 对强 TruFor/非强同区/PIM 独立强的宽泛采纳规则、模型对水印的视觉漏识/误读，以及最后区域 grounding 只验证 evidence_id 不验证 bbox 高响应。\n")

    # ------------------------------------------------------------------ 2
    L.append("## 2. 完整60图提前停止调查与主动补测统计\n")
    L.append("**统计口径：** 基于 C 完整60 `phase_turn_records`/`phase_transitions`/`finish_investigation`/`investigation_snapshots`，仅统计 `call_outcome=measured`（排除 duplicate_skipped 重复调用）；“首次 finish”为首个 `finish_investigation` 动作；“首裁前”为首个 `formal_verdict` 之前；“LAST CHECK 返回后补测”为首个 `last_check_return_to_investigation` 之后的实际专家调用；结论改善/退化按相对真值的首次正式裁决→最终结果正确性判断。\n")
    sc = S["stop60"]
    L.append("### 2.1 首调后直接结束调查（首次 finish 前仅 1 次专家调用）\n")
    L.append(table(["首调专家", "首次 finish 前只有 1 次调用（即首调后直接 finish）", "备注"], [
        ["PROBE", f"{sc['first_finish_immediate_one_call_by_first_tool']['probe']}/60",
         f"其中 33 例随后被 LAST CHECK/复核拉回补测局部专家，仅 1 例最终从未测局部：{sc['probe_only_first_finish_never_local_samples']}"],
        ["TruFor", f"{sc['first_finish_immediate_one_call_by_first_tool']['trufor']}/60",
         "`columbia__canonxt_kodakdcs330_sub_11__edited`、`columbia__canong3_kodakdcs330_sub_04__edited`；强 TruFor 0.99+ 且最终正确 Tampered（合理提前结束）"],
        ["PIM", f"{sc['first_finish_immediate_one_call_by_first_tool']['pim']}/60",
         "无；3 例 PIM 首调均先补调 TruFor（其中 1 例还补 PROBE）才 finish"],
        ["合计", f"{sc['first_finish_immediate_after_one_call_n']}/60", "首调后立即 finish 共36例；其中34例为 PROBE-only"],
    ]))
    L.append(f"- 首次 finish 全部 60 例的调用数分布：" + json.dumps(sc["pre_first_formal_call_distribution"], ensure_ascii=False) +
             "（注：首裁前调用分布为 `pre_first_formal_call_distribution`，见下）。")
    L.append(f"- 首调 PROBE 的 42 例中，34 例（81.0%）首次 finish 仅测 PROBE；首调 TruFor 的 15 例中 2 例（13.3%）首次 finish 仅测 TruFor（0.99+ 强候选合理）；首调 PIM 的 3 例中 0 例仅测 PIM。\n")

    L.append("### 2.2 首次正式裁决前的自主第2/第3次专家调用\n")
    L.append(table(["首裁前有效专家调用次数", "样本数"], [
        [k, v] for k, v in sorted(sc["pre_first_formal_call_distribution"].items(), key=lambda x: int(x[0]))]))
    L.append(f"- 首裁前 ≥2 次调用共 **{sc['pre_first_formal_ge2_n']}** 例，≥3 次共 {sc['pre_first_formal_ge3_n']} 例。")
    L.append(f"- 首裁前 2 次调用样本（{len([r for r in STOP['rows'] if r['first_formal_pre_call_count']==2])}）：" + "、".join(
        f"`{r['sample_id']}`:{'→'.join(r['first_formal_pre_tools'])}" for r in STOP["rows"] if r["first_formal_pre_call_count"] == 2))
    L.append(f"- 首裁前 3 次调用样本（{len([r for r in STOP['rows'] if r['first_formal_pre_call_count']>=3])}）：" + "、".join(
        f"`{r['sample_id']}`:{'→'.join(r['first_formal_pre_tools'])}" for r in STOP["rows"] if r["first_formal_pre_call_count"] >= 3) + "\n")

    L.append("### 2.3 首次 finish/首次正式裁决时的目标测量缺口与疑点\n")
    L.append(table(["首次 finish 状态", "样本数", "说明"], [
        ["整体 Measured / 局部 Unmeasured（仅全局证据）", sc["first_finish_unmeasured_target_counts"].get("local", 0),
         "其中 24/60 在首裁前无局部测量却输出明确局部标签（definite Not tampered；不含 Uncertain）；33 例后被 LAST CHECK 返回补局部"],
        ["整体 Unmeasured / 局部 Measured（仅局部证据）", sc["first_finish_unmeasured_target_counts"].get("global", 0),
         "首裁前无 PROBE；其中 8 例为 edited 强局部 Tampered 最终正确，9e37/3aac/0824 全程未调用 PROBE，sub13 后经 LAST CHECK 调用 PROBE，Firefly150/Google 后调用 PROBE"],
        ["两维均 Measured", sc["first_finish_unmeasured_target_counts"].get("none", 0),
         f"其中首次正式裁决局部仍 Uncertain 的 {sc['first_finish_both_measured_local_uncertain_n']} 例：" +
         "、".join(sc['first_finish_both_measured_local_uncertain_samples'])],
    ]))
    L.append(f"- 首次正式裁决时两维均已测 {sc['first_formal_both_measured_n']}/60；无局部测量却给明确局部标签 {sc['first_formal_definite_local_without_local_n']}/60；无整体测量却给明确总体标签 {sc['first_formal_definite_overall_without_global_n']}/60。")
    L.append(f"- 仅局部证据（首次 finish 时整体未测）的 14 例与最终结果：\n")
    lrows = []
    for r in STOP["rows"]:
        if r["first_finish_unmeasured_targets"] == ["global"]:
            lrows.append([r["sample_id"], "→".join(r["first_finish_pre_tools"]), "是" if "probe" in (r["executed_order"] or []) else "否",
                          f"{r['final_overall']}/{r['final_local']}", r["final_overall_outcome"] + "/" + r["final_local_outcome"],
                          r["executed_order"]])
    L.append(table(["样本", "首裁前局部工具", "后来调用 PROBE？", "最终标签", "最终对/错", "最终顺序"], lrows))

    L.append("\n### 2.4 LAST CHECK 返回调查与补测后的结论变化\n")
    L.append(table(["指标", "数值", "说明"], [
        ["LAST CHECK 返回调查", f"{sc['last_check_returns_samples_n']} 样本 / {sc['last_check_returns_total']} 次",
         f"无补测的返回样本：{sc['last_check_return_no_retest_samples']}"],
        ["返回后实际补测", f"{sc['post_lc_retest_samples_n']} 样本 / {sc['post_lc_retest_calls_total']} 次",
         f"按工具：{sc['post_lc_retest_tools_total']}；样本间可多次补测"],
        ["补测后首次→最终（37样本）总体", str(sc["retest_delta_counts"]["overall"]),
         f"改善：{sc['retest_improved_samples']['overall']}"],
        ["补测后局部", str(sc["retest_delta_counts"]["local"]),
         f"改善：{sc['retest_improved_samples']['local']}；退化：{sc['retest_worsened_samples']['local']}；非正确改写：{sc['retest_changed_noncorrect_samples']['local']}"],
        ["补测后 both", str(sc["retest_delta_counts"]["both"]),
         f"改善：{sc['retest_improved_samples']['both']}；退化：{sc['retest_worsened_samples']['both']}"],
        ["全部60首裁→最终（含未补测）", json.dumps(sc["all60_delta_counts"], ensure_ascii=False), "仅 1 例局部退化（SD15 FP），4 例局部改善"],
    ]))
    L.append("- 解读：LAST CHECK 补测把多个 edited 的局部漏检/不确定修正为正确 Tampered（44747 edited、41587 edited、63067 edited 局部由错→对；Google Imagen4 局部 Uncertain→Not tampered；Firefly 150 总体 Real→Fake）；但 SD15 在补测 TruFor 后由 Not tampered→Tampered（局部由对→错），62b/dfe5/eb081 original 则由 Uncertain 变成错误 Tampered（changed_noncorrect）。补测是双刃剑：在提升编辑召回的同时，§14.151 的强/同区/PIM 采纳规则把这些误报正式化。\n")

    L.append("### 2.5 重点停止案例与实际对话分析\n")
    focus = S.get("focus_cases") or {}
    def focus_row(sid, title, notes):
        L.append(f"\n#### {title} — `{sid}`\n")
        fr = focus.get(sid) or {}
        sr = fr.get("stop_row") or next((r for r in STOP["rows"] if r["sample_id"] == sid), {})
        L.append(f"- 结果：GT {sr.get('gt_overall')}/{sr.get('gt_local')} → 最终 {sr.get('final_overall')}/{sr.get('final_local')}；顺序 `{'→'.join(sr.get('executed_order') or []) or '—'}`；首调 {sr.get('first_tool')}；首 finish turn {sr.get('first_finish_turn')}（此前调用 `{sr.get('first_finish_pre_tools')}`）；首裁前调用 `{'→'.join(sr.get('first_formal_pre_tools') or [])}`；LC返回 {sr.get('last_check_returns_count')}，后补测 {sr.get('post_lc_retest_calls')}；首裁 {sr.get('first_formal_overall')}/{sr.get('first_formal_local')} → 最终 {sr.get('final_overall')}/{sr.get('final_local')}。")
        L.append(f"- 分析：{notes}")
        turns = fr.get("turns") or []
        if turns:
            ex = []
            for t in turns:
                if t.get("finish_text") or t.get("verdict_json"):
                    ex.append(f"T{t.get('turn')} {t.get('action_type')}: " + (f"verdict={t['verdict_json'].get('verdict')}/{t['verdict_json'].get('local_manipulation')}; " if t.get('verdict_json') else "") + cell((t.get('reasoning') or t.get('finish_text') or '')[:500],500))
                elif t.get("action_type") == "expert_call":
                    ex.append(f"T{t.get('turn')} call_{t.get('tool')}: {cell((t.get('planning_fields') or {}).get('Tool Target & Hypothesis') or '', 250)}")
            L.append("- 对话要点：" + " || ".join(ex))
        if fr.get("last_check_checks"):
            L.append("- LAST CHECK checks：" + json.dumps([{k: c.get(k) for k in ('turn','kind','issues','after_check','allows_retest')} for c in fr['last_check_checks']], ensure_ascii=False))
        if fr.get("reasoning"):
            L.append(f"- 最终 reasoning：{cell(fr.get('reasoning'), 900)}\n")

    focus_row("mnw__Real__DIV2K_valid_HR__0824__q95", "仅有局部证据就结束调查，整图证据缺失（题述 0824）",
              "首轮视觉称船舵中心金属/木质过渡略不自然，首调 TruFor（bbox [330,280,670,780]，y330-670,x280-780）；TruFor c1 [413,198,459,325] 0.832/0.519（响应明显但可靠性中等，非强），其余候选弱；模型随后调 PIM 请求同区域，PIM 请求区 mean≈0.019/高响应0（不支持），独立 c4 [427,143,993,664] 0.596（接近阈值）；模型试图再次调 PIM 复核 c4，被控制器 repeat-tool 规则 skipped（工具重复不产生新测量）；turn4 直接 finish（整体明确写 No valid measurement...；局部写证据不确定），首裁 Uncertain/Uncertain；LAST CHECK 没有 coverage issue（overall=Uncertain 且无 PROBE 未被覆盖检查拦截），无返回；certainty 字段被校验一次后改 null，最终 Uncertain/Uncertain，synthesis 完整。问题归属：停止条件/双目标理解（B 提示“no requirement to measure both dimensions”+ C 模型把局限当结案理由）+ 覆盖检查缺口（A：未检查 Uncertain+未测整图）。")
    focus_row("genimage__Midjourney__303_midjourney_198__q95", "仅全局证据结束调查、局部未确认（重复 finish 绕过 LAST CHECK）",
              "首轮视觉自然、无具体异常，首调 PROBE 得 0.9998 支持整体 Fake；turn2 模型自述“局部调查尚未测量…需验证。当前无明确局部疑点…局部调查可结束”却直接 finish；首裁 Fake/Uncertain；LAST CHECK coverage_review 指出 local_uncertain_without_trufor，允许返回调查并建议 call_trufor/pim；模型 turn4 不调用任何局部工具，重复相同 finish 理由（仍写“局部调查未测量”），因 coverage issue_key 依据 evidence_key 去重，LAST CHECK 不再反馈；turn5 最终仍 Fake/Uncertain，coverage_check.status=failed、last_check_unresolved 记录 local_uncertain_without_trufor(not_repeated_same_evidence)，但 synthesis completed。问题归属：动作协议/停止条件（A：finish 无目标状态门控、去重导致未解决项被接受）+ 模型选择（C：拒绝补测且文本转述未测状态为最终结论）+ B 提示允许目标未测停止。")
    focus_row("genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95", "局部-only且视觉幻觉/坐标错配（9e37）",
              "首轮视觉将右上黄椅描述为悬浮/无支撑，却把 Suspected Region 写成 [580,130,900,550]（对应左下白椅区域）；首调 PIM 在请求区无响应（mean0.0019/0），PIM independent c1 [141,634,628,892] 0.817 实际落在黄椅；模型接着调 TruFor 同一请求 bbox，c4 0.615/0.743、c5 0.530/0.814 均非强且不在请求区；turn3 finish 明确承认两工具均未覆盖请求区域，却以视觉“悬浮”作为明显编辑迹象，且称 PIM c1 与视觉异常内容相关；首裁 Fake/Tampered，LAST CHECK local_closing 发 tampered_without_strong_candidate（rewrite_only），turn5 维持 Fake/Tampered，最终 FP。问题归属：C 模型视觉/空间理解与跨区证据融合失败 + B 提示“不同区分别评价/无证据支持可视觉结合”边界不清 + A grounding 仅 evidence_id 回填使请求区无高响应仍通过。")
    focus_row("genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "局部-only无 PROBE，两局部专家矛盾后 Uncertain",
              "首调 TruFor→PIM（都未调 PROBE），首 finish 时整体 Unmeasured/local Measured；局部两专家响应非强且不一致，最终 Uncertain/Uncertain；未调用可用的 PROBE 补足总体目标。覆盖检查未因 overall=Uncertain 且整图未测触发。属于过早停止（A 覆盖缺口 + B 提示允许无测量两维）而非合理早停。")
    focus_row("genimage__Wukong__425_wukong_image188__q95", "TruFor 返回后局部状态被误写为未测量、PIM 未调用",
              "首调 PROBE 高分；首 finish（局部未测）；LAST CHECK coverage_review 要求补局部，返回后模型调 TruFor（低分0.0315、无高响应候选）；finish#2 理由却写“局部编辑状态为未测量”，最终 reasoning 再次写“局部编辑状态为未测量…无其他专家可提供补充证据”（实际上 PIM 仍可调用且 local_investigation=Measured(trufor)），final local Uncertain。未调用 PIM，TruFor 低分本可支持 Not tampered（提示 RULES 也说明低分无高响应支持 Not tampered）。问题归属：C 模型对状态/低分语义误读 + B 停止文本；非合理早停。")
    focus_row("mnw__Real__DIV2K_valid_HR__0808__q95", "TruFor 高响应但低可靠性、未主动调 PIM（LAST CHECK 后仍不调）",
              "首调 PROBE 低分支持 Real；TruFor c1 [478,58,574,188] 响应0.732/可靠性0.363（非强，可靠性偏低）；首 finish 判 Real/Not tampered；LAST CHECK candidate_exclusion 指出 TruFor c1/c2/c3 未得到排除依据且允许 PIM 补测（allows_retest=true，applicable_tools=['pim']）；模型返回调查后不调用 PIM，重复同一 finish 理由（“PIM 未被调用，但其非必要，因 TruFor 响应可靠性低…”），因同一证据状态 issue 去重最终接受 Real/Not tampered。GT Real/Not tampered 正确，但过程忽略 LAST CHECK 建议且未解决中等响应低可靠候选；归为边界/可接受的保守提前结束还是缺陷需区分：PIM 未调使不确定性未消除，但最终标签正确，且非强候选；建议不强制，仅当命中强/高响应或明确疑点才要求补测。")
    focus_row("genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95", "强 TruFor 被‘画面自然’否决、未调 PIM（与 SD15 选择性采纳对照）",
              "首调 PROBE 低分支持 Real；补调 TruFor（在 LAST CHECK 返回后）得强候选 c1 [964,0,1000,1000] 响应0.773/可靠性0.858（满足强档），模型以“企鹅主体、视觉无异常、无具体结构解释”判 Real/Not tampered，未调用 PIM。提示明确规定画面自然/无可见痕迹不是具体同区反证、强 TruFor+高可靠且无具体反证可支持 Tampered；模型对 eb70/e283 用自然性否决，却对 SD15/水印接受强档→选择性合规。最终 GT 正确（Real/Not tampered），但推理与提示冲突；归为 C 校准不一致（SFT 目标）而非专家错误。")
    focus_row("genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95", "强 TruFor 被自然岩石纹理否决、未调 PIM",
              "与 eb70 同型：TruFor c1 [927,0,1000,1000] 响应0.780/可靠性0.857 强档，模型称原图该区域为自然岩石纹理/无可见编辑痕迹 → Real/Not tampered，未调 PIM。同属 C 选择性采纳/校准不一致；GT 正确。")
    focus_row("genimage__SD15__836_sdv5_00039__q95", "强 TruFor 近阈值接受→FP（补测后局部由 Not tampered→Tampered）",
              "首调 PROBE 高分；首 finish 局部未测；LAST CHECK 返回 call TruFor；TruFor c1 0.776/0.650（刚过强档）、c2 0.757/0.799 等；模型以强档规则直接采纳 c1，跳过 PIM，最终 Tampered（FP），GT Fake/Not tampered；首裁原为 Fake/Not tampered，补测后局部退化。问题归属：D专家对生成太阳镜边缘高响应 + B强档独立支持规则 + C无额外核验。")
    focus_row("autosplice__67476__edited", "真实编辑漏检/Uncertain（PIM 定位改善未采纳）",
              "首调 PROBE 后局部未测；最终 local Uncertain（GT Tampered）。TruFor c1/c2 响应0.750/可靠性0.414 非强；PIM c2 [43,127,930,889] 响应0.850/非强但与 TruFor 低 IoU0.228；PIM c2 覆盖真实编辑更广但模型仍 Uncertain（PIM 定位改善未采纳）。这是保留编辑召回需要处理的另一面：过严拒绝非强会漏检，提示/PIM 定位采纳需谨慎（§14.151 已有案例）。")
    focus_row("columbia__canonxt_kodakdcs330_sub_11__edited", "合理提前结束正例（强 TruFor 单专家足够）",
              "首调 TruFor（无 PROBE/PIM），c1 [264,692,630,973] 响应0.993/可靠性0.988，强档极高，原图明显橡皮鸭/拼接异常；模型直接 finish（仅1次调用）→ final Fake/Tampered，GT Fake/Tampered。说明“首调后直接 finish”并非一律错误：强局部证据充分时可以无需 PROBE/PIM，不能把调全专家当完成标准。")
    focus_row("columbia__canong3_kodakdcs330_sub_04__edited", "合理提前结束正例（强 TruFor 单专家足够）",
              "首调 TruFor，c1 [0,0,620,535] 响应0.989/可靠性0.923，圆形拼接/遮挡明显；直接 finish→Fake/Tampered 正确。与 sub11 一起构成合理提前结束 2 例。")

    L.append("\n#### 2.5.1 已有充分证据仍低价值补测：强 TruFor 后仍调用 PIM 的 11 例\n")
    sb_rows = []
    for x in STRONG:
        stf = x["strong_tf_candidate"]
        sb_rows.append([
            x["sample_id"], x["order"], f"{x['final'][0]}/{x['final'][1]}",
            f"{stf.get('candidate_id')}:{stf.get('bbox')} {num(stf.get('trufor_response'),3)}/{num(stf.get('trufor_reliability'),3)}",
            f"PIM候选={num(x.get('pim_candidate_response'),3)}", num(x.get("same_region_confirm")),
            num(x.get("final_bbox_iou_with_strong_tf"),3),
            cell(str((x.get("pim_planning_fields") or {}).get("Tool Target & Hypothesis") or ""), 260),
            cell(x.get("final_reasoning_excerpt"), 250),
        ])
    L.append(table(["样本", "顺序", "最终", "强 TruFor候选/响应/可靠性", "PIM响应", "同区", "最终bbox与强候选IoU", "PIM调用计划", "最终理由摘录"], sb_rows))
    L.append("- 分析：11 例中 44747/41587/sub19/sub18/sub13/eb081 original/eb016 original 的 PIM 只是同区确认或强化原结论（其中 sub19 请求 bbox 还误写为坐标交换 [710,460,999,760]，请求区 mean0.018 无响应，PIM 仍因全局自有候选合并到正确 c1；eb081 original/eb016 original 的 PIM 同区强化水印 FP）；eb081 edited/eb026 edited/024 original 则把 PIM 用于非强/其他区域（前者转移到真实中央编辑区/后者未采纳强水印 c2），属于可能有价值的补充；026 original 的 PIM 请求中央非确认但最终仍采纳强水印 c2。总体看，提示并未强制 PIM，强 TruFor 充分时直接结束是允许的；C 在 7/11 左右仍出于确认完整性调用，属于 SFT 可改善的成本价值判断，而非控制器强制。\n")

    L.append("#### 2.5.2 文字明确需要补测却 finish/verdict 的 19 条审计事件\n")
    au_rows = []
    for e in AUDIT:
        au_rows.append([e["sample_id"], e["turn"], e["action_type"], e["category"], e["match"], cell(e["excerpt"], 320), f"{e['final'][0]}/{e['final'][1]}", e.get("last_check_returns"), e.get("post_lc_retests")])
    L.append(table(["样本", "turn", "动作", "类别", "匹配词", "原文摘录", "最终", "LC返回", "后补测"], au_rows))
    L.append("- 解释：19 条全部为 `continue_needed_but_finished`（18 个样本，Midjourney303 两次），匹配词全部是“局部调查尚未测量/未测量/需验证/仍需确认”；无 negated_called_tool/planning_mismatch/measured_tool_reported_uncalled。绝大多数发生在首调 PROBE 后 turn2 的第一轮 finish（被 LAST CHECK 拉回），少数发生在重复 finish。它们证明模型文字承认局部未测却仍选择结束；控制器随后是否拉回取决于 coverage 检查/去重：Midjourney303 重复后最终未拉回，是唯一造成最终 local Uncertain 未补测的事件。\n")

    L.append("#### 2.5.3 合理提前结束 vs 过早停止（结论表）\n")
    L.append(table(["类别", "样本/数量", "判断依据"], [
        ["合理提前结束（强局部证据充分，无需 PIM/PROBE）", "columbia sub11 edited、sub04 edited（2例，单 TruFor 0.993/0.988、0.989/0.923，最终正确 Tampered）；其余 8 例 edited 局部-only 无 PROBE 但强 Tampered 正确（55762/sub19/sub18/eb081/eb026/eb016 edited 等）",
         "局部 Tampered 强证据已足以支撑总体 Fake；GT 均真编辑且定位命中/最终正确；不应把未调 PROBE/PIM 机械判为错误"],
        ["过早停止但被 LAST CHECK 拉回（多数）", "34 例 PROBE-only 首 finish（33/34 拉回补局部）；14 例 local-only 中 3 例后来补 PROBE（Firefly150/Google Imagen4/sub13）",
         "首 finish 时目标未测；但模型在返工后补齐，最终多数正确；成本浪费在 LAST CHECK 返回/重写"],
        ["最终过早停止（实质性）", "Midjourney303（probe-only 两次 finish，local Uncertain 无局部测量，coverage failed 仍 completed）；0824（local-only，PROBE 从未调用，final Uncertain/Uncertain）；3aac（local-only 矛盾，PROBE 未调用，final Uncertain/Uncertain）；9e37（local-only 视觉误判 FP）",
         "这些最终状态仍有可调用且可改变结论的工具未测/错误采纳；无合理早停依据"],
        ["边界合理但过程可疑", "0808（LAST CHECK 建议 PIM 未调，但 TruFor 低可靠非强，最终 Real/Not tampered 正确）；eb70/e283（强 TruFor 被自然性否决，未调 PIM，最终正确但违反提示‘自然不是反证’）",
         "标签正确但过程与规则/证据校准不一致，不能作为一致策略验证；需在 SFT 中统一行为"],
        ["已有充分证据仍低价值补测", f"{len(STRONG)} 例强 TruFor 后调 PIM（其中约7例为同区确认/水印强化，少数用于其他区域/纠正水印）",
         "提示允许强 TruFor 单工具结束；模型仍以确认完整性调用，增加成本，属 C 类自主决策优化空间"],
    ]))

    L.append("\n### 2.6 提前停止问题归属（目标理解/专家选择/证据解读/停止条件/动作协议/控制器限制）\n")
    L.append(table(["问题归属", "表现", "案例", "类别"], [
        ["调查目标理解", "把 overall Uncertain+局部未测/局部 Uncertain 当作可结案；忘记两个目标均需独立回答", "0824、3aac、Midjourney303", "B 提示冲突 + C 模型 + A 覆盖缺口"],
        ["专家选择/首调", "首调 PROBE 后大量直接结束（34/42 probe-first）；PIM 首调只 3 例；局部-only 时未补 PROBE（0824/3aac）", "Midjourney303、0824、3aac；TruFor-only 2 例合理", "B 提示（no requirement...）+ C"],
        ["证据解读", "TruFor 低分/无高响应被写成‘局部未测量’（Wukong）；强 TruFor 自然性否决（eb70/e283）与强档接受（SD15/水印）不一致", "Wukong、eb70、e283、SD15、eb081", "C + B 提示语义"],
        ["停止条件", "文字称局部未测/需验证却 finish（19 条）；强 TruFor 充分仍 PIM 确认（11 例）；强证据充分时正确直接结束（2+8 例）", "Midjourney303、0824、19 audit events、11 strong-before-PIM", "C + B"],
        ["动作协议", "finish_investigation 无目标状态门控直接切换 verdict；返回调查后模型可无代价重复 finish", "Midjourney303；33/34 probe-only 首 finish", "A 工程/协议 + B"],
        ["控制器限制/覆盖", "coverage issue_key 去重使同一未解决项可静默接受（Midjourney）；overall=Uncertain+未测整图不在 coverage；grounding 不验 bbox；LAST CHECK candidate_exclusion 仅提示不跟踪", "Midjourney303、0824、3aac、0808", "A 工程"],
    ]))

    # ------------------------------------------------------------------ 3
    L.append("\n## 3. 最终标签冲突完整复盘（Columbia sub13 edited）与其余59张对比\n")
    focus_id = CONF["focus_sample"]
    fd = CONF["conflict_records"][focus_id]
    L.append("### 3.1 焦点案例基本信息与专家证据\n")
    L.append(f"- 样本：`{focus_id}`；GT {fd.get('gt_overall')}/{fd.get('gt_local')}；实际顺序 `{'→'.join(fd.get('order') or [])}`；最终 {fd.get('final')[0]}/{fd.get('final')[1]}；模型轮次 {fd.get('model_turns')}/{((fd.get('turn_budget') or {}).get('adjusted') if isinstance(fd.get('turn_budget'), dict) else fd.get('turn_budget'))}，专家调用 {fd.get('expert_calls')}/5；formal verdict 次数 {fd.get('phase_formal_verdict_count')}，pure verdict rewrites {fd.get('phase_pure_verdict_rewrites')}，finish 次数 {fd.get('phase_finish_count')}，LAST CHECK 返回 {fd.get('phase_last_check_returns')}，返回后补测 {fd.get('phase_post_last_check_retests')}；verdict_validation={fd.get('verdict_validation_status')}（failed={fd.get('verdict_validation_failed')}），synthesis={fd.get('synthesis_status')}/{fd.get('synthesis_failure_reason')}；probe_score={fd.get('probe_score')}。")
    L.append("- 专家候选（全部候选与强度）：")
    crows = []
    for c in fd.get("expert_candidates") or []:
        crows.append([c.get("candidate_id"), c.get("bbox"), "/".join(c.get("sources") or []),
                      num(c.get("trufor_response"),3), num(c.get("trufor_reliability"),3),
                      num(c.get("pim_response"),3), num(c.get("is_strong")),
                      num(c.get("dual_same_region")), num(c.get("overlap_iou"),3),
                      cell(c.get("strength_basis"),150)])
    L.append(table(["候选", "bbox", "来源", "TruFor响应", "TruFor可靠性", "PIM响应", "强候选", "同区", "IoU", "强度依据"], crows))
    L.append("- 证据摘要：TruFor c1（bbox [0,321,873,996] 左右，图像植物主体大区域）响应 **0.946**、同区可靠性 **0.924（强档）**；PIM c1（bbox [0,330,875,1000]）响应 **0.927（PIM强档≥0.90）**，两热区实际相交 mask IoU **0.878**，PIM 请求区域 mean 0.757/peak 0.996/高响应占比0.795、same_region=true；PROBE 原始分数 **约 6.3e-05（[0.0,0.2) 极低档）**。GT 为编辑图（Fake/Tampered），局部 Tampered 方向正确，唯一冲突是 overall 未写 Fake。\n")
    L.append("### 3.2 按时间顺序列出每轮模型输出、工具执行与反馈\n")
    tl = fd.get("timeline") or []
    tl_rows = []
    for e in tl:
        if e.get("kind") == "model":
            if e.get("action") == "expert_call":
                detail = f"call={e.get('calls')}; planning={cell(json.dumps(e.get('planning'), ensure_ascii=False),700)}"
            elif e.get("action") == "finish_investigation":
                detail = f"finish: {cell(e.get('finish_text'),900)}"
            elif e.get("action") == "formal_verdict":
                detail = f"verdict={e.get('label')}; reasoning={cell(e.get('raw_excerpt'),900)}"
            else:
                detail = cell(e.get("raw_excerpt"),600)
            tl_rows.append([e.get("msg_index"), f"T{e.get('turn')}", "gpt", e.get("action"), e.get("label"), detail])
        else:
            detail = cell(e.get("raw_excerpt"), 800)
            tl_rows.append([e.get("msg_index"), "—", e.get("from"),
                            e.get("kind"), e.get("label"), detail])
    L.append(table(["msg", "turn", "from", "类型/动作", "标签", "内容摘录（原始输出/反馈）"], tl_rows))
    L.append("\n**关键过程叙述（精确引用）：**\n")
    L.append("1. **T1（首调 TruFor）**：模型首轮视觉观察植物/显示器边缘异常，输出 `<call_trufor>[300,100,800,800]</call_trufor>`；TruFor 返回强候选 c1 0.946/0.924；T2（turn2）模型调用 PIM 复核同一区域并写“验证 TruFor 候选区域是否在 PIM 中得到独立高响应支持，以确认局部编辑的可靠性”；PIM 返回同区 c1 0.927，IoU 0.878。")
    L.append("2. **T3（turn3 finish_investigation）**：局部证据充分，但模型在 finish 理由明确写 “Overall Truth: 无有效测量，无法判断整体真伪…Local Content Editing: TruFor 与 PIM 均在 [0,330,873,996] 检测到强局部异常…无需继续调查”，即在整体 PROBE 未测时结束调查。")
    L.append("3. **T4（turn4 首次正式裁决，首次标签冲突）**：输出 `{\"verdict\":\"Uncertain\",\"local_manipulation\":\"Tampered\",...}`，reasoning 写 “根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但当前无有效全局测量，无法支持整体 Fake。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。” ← 首次出现标签冲突（local Tampered + overall uncertain）。")
    L.append("4. **T4 LAST CHECK 反馈（coverage_review，rewrite_only）**：系统原文 “局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。”")
    L.append("5. **T5（turn5）**：模型输出几乎相同的 Uncertain/Tampered，写 “当前无有效全局测量（probe 未调用），无法支持整体 Fake…无法将整体 verdict 改为 Fake，因为无有效全局测量支持。” 未接受反馈。")
    L.append("6. **T5 LAST CHECK 二次反馈（closing_gap，return_to_investigation）**：系统原文 “你的结案以‘probe 尚未调用/未测量’作为 Uncertain 的主要原因…若能，输出一个当前允许的对应 <call_x>…若认为不适用…说明理由”；`substantive_evidence_review_with_callable_tool`，允许 probe，模型轮次剩余4/9。")
    L.append("7. **T6（turn6）调用 PROBE**：planning 写 `<call_probe></call_probe> — 调用 probe 以获取整体真伪证据，补足总体真实性目标的缺口。`；PROBE 返回约6.3e-05（极低档，不支持整体 Fake）。")
    L.append("8. **T7（turn7 finish_investigation）**：模型写 “Overall Truth: PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑…Concrete unresolved issue: PROBE 低分…局部 Tampered 成立。整体真伪无法确定，但局部编辑已确认。” 仍将整体视为不确定。")
    L.append("9. **T8（turn8 第二次正式裁决）**：再次输出 Uncertain/Tampered，reasoning 续写 “根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。因此，整体 verdict 为 Uncertain…”；此时系统再次发 LAST CHECK coverage_review（rewrite_only）同文：“局部拟判 Tampered 但总体 verdict 不是 Fake；请…把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。”")
    L.append("10. **T9（turn9 最后一次正式裁决）**：模型仍输出 Uncertain/Tampered 并加写 “无法将整体 verdict 改为 Fake，因为 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。” 此时模型轮次 9/9、专家调用 3/5；最终一致性校验在 `state_machine/controller.py:6428` 检查到 `model_turn_count < turn_budget` 为假（9<9 False），直接记 `verdict_validation.checks=[{turn:9,status:failed,candidate_verdict:Uncertain,candidate_local:Tampered,reason:budget_exhausted,feedback:null}]`，不再给纠正轮，`synthesis_status=skipped_invalid_verdict`，`synthesis_failure_reason=verdict_validation_failed`。")
    L.append("\n### 3.3 重点判断\n")
    L.append("- **是否仍将极低 PROBE 分数理解为对总体 Fake 的否定？** **是，且反复明确表达。** 模型四次（T4/T5/T8/T9）都引用“局部 Tampered 时总体必须为 Fake”的规则，却紧接着用“PROBE 低分不支持整体 Fake / 无其他全局测量”得出不能改 Fake，最终把低 PROBE 当成 overall 的否决项。")
    L.append("- **是否理解局部 Tampered 足以支持总体 Fake？** 能复述规则但**未执行**：它把总体看成独立于局部的“整图证据”投票，忽略提示多处明确“局部 Tampered 足以使总体 Fake（即使整图来源 Uncertain，PROBE 低分与真实拍摄后局部编辑兼容）”。属于 C 类规则组合/指令遵循缺陷，而非信息不足；提示正文已有相关内容（message_builder:765/781、candidate_policy:85-88、message_builder:1523），但篇幅很长且反复冲突表述可能降低关键硬约束显著性（B 次要）。")
    L.append("- **是否存在重复反馈/无效重写消耗裁决预算？** **是。** 4 次 formal verdict（T4/T5/T8/T9）中 2 次 pure verdict rewrite；同一 coverage_review 冲突反馈在 T4、T8 各发一次（意义相同但 evidence_key 因 T6 probe 变化未去重）；T5 因 closing_gap 触发返回调查并调用 probe，占用了 T6/T7 两轮；最终 gate 在 T9 到达时已无轮次。模型 T4/T5/T8/T9 文本近乎复制粘贴，未产生新论证。")
    L.append("- **当前一致性检查是否正确执行？** **检测本身正确**：最终 gate 和 coverage_review 都准确识别 `local Tampered + overall != Fake`；`verdict_validation_failed=true`、`synthesis_status=skipped_invalid_verdict` 如实记录，没有伪造/篡改标签。**但恢复机制有工程改进空间**：最终 gate 仅在 `model_turn_count < turn_budget` 时重写一次（controller.py:6428），预算边界直接 failed；LAST CHECK coverage rewrite 在最终 gate 前消耗了最后可用轮次；没有为 hard consistency 保留纠错轮或安全降级；上一次 `closing_gap` 返回补测 probe 是合理诊断但需计入预算；建议 P0 级修复见 I-02（预留纠正轮/调整 LAST CHECK 与 final gate 优先级/失败降级策略）。")
    L.append("\n### 3.4 其余59张：曾经出现并成功修正的标签冲突，以及跨版本对照\n")
    oth = CONF.get("other_c_conflicts") or {}
    orows = []
    for sid, d in oth.items():
        orows.append([sid, f"{d.get('final')[0]}/{d.get('final')[1]}",
                      d.get("model_turns"), d.get("phase_formal_verdict_count"),
                      d.get("phase_pure_verdict_rewrites"),
                      d.get("phase_last_check_returns"), d.get("phase_post_last_check_retests"),
                      d.get("verdict_validation_status"), d.get("synthesis_status"),
                      json.dumps(d.get("formal_conflicts"), ensure_ascii=False),
                      cell(json.dumps(d.get("verdict_validation_checks"), ensure_ascii=False), 500)])
    L.append(table(["样本", "最终", "轮次", "formal次数", "纯重写", "LC返回", "后补测", "validation", "synthesis", "formal冲突历史", "validation checks"], orows))
    L.append("- **`columbia__canong3_kodakdcs330_sub_18__edited`（成功）**：TruFor 0.986/0.954 强 → PIM 同区0.861 → finish → T4 首次 formal verdict `Uncertain/Tampered`（首次冲突）→ LAST CHECK `coverage_review` 反馈“把总体改为 Fake 或降级局部” → T5 下一轮即改为 `Fake/Tampered`，`verdict_validation.status=pass`，synthesis completed；轮次5/9、formal2、纯重写1，预算余量充足，模型一次反馈即服从。")
    L.append("- **`eb_gen_016_letter_style_real__edited`（成功）**：TruFor/PIM 双非强同区（c2 0.786/0.432 + PIM 0.810，IoU 0.884）真实黄花插入 → T4 formal `Uncertain/Tampered` → LAST CHECK `local_closing`（tampered_without_strong_candidate）+ `coverage_review` 反馈 → T5/T6 模型仍写 Uncertain/Tampered，未服从纯重写 → T6 最终一致性校验触发 `correcting`（reason `local_tampered_overall_not_fake`，feedback 明确“项目规则要求…本轮不要调用新专家”）→ T7 模型改为 `Fake/Tampered`，`pass_after_correction`，synthesis completed；轮次7/9、formal4、纯重写3，仍有2轮余量抵达最终 validation feedback。")
    L.append("- **失败 vs 成功根因对比**：三者首次冲突模式相同（局部 Tampered、overall 非 Fake），差异在：(a) 模型是否服从第一次 coverage_review（sub18 是；eb016 edited 否但最终在校验反馈后服从；sub13 四次都否）；(b) 是否被 LAST CHECK `closing_gap` 拉去补 PROBE（sub13 是，消耗 T6/T7 两轮；sub18 否；eb016 edited 否）；(c) 到达最终一致性 gate 时是否仍有 `model_turn_count < turn_budget` 余量（sub18 T5<9、eb016 T6<9 有余量；sub13 T9=9 无余量）；(d) 最终 gate 反馈是否真正送达模型：eb016 edited 收到 `correcting` 用户反馈并改正，sub13 只得到 failed budget_exhausted。**结论：一致性检测对三者均正确；sub13 失败是模型持续拒绝 + 返工/重写耗尽预算 + 控制器未预留 final 纠正轮共同导致。**")
    L.append("- **其余 C 记录的未解决覆盖/校验记录（非全部为标签冲突）**：" + json.dumps(CONF.get("c_unresolved_coverage_or_validation_records"), ensure_ascii=False)[:1500])
    L.append("- **跨版本参考（B 组）**：" + json.dumps(CONF.get("cross_arm_nonpass_validation", {}).get("B"), ensure_ascii=False)[:1800])
    L.append("- **跨版本参考（A 组）**：" + json.dumps(CONF.get("cross_arm_nonpass_validation", {}).get("A"), ensure_ascii=False)[:500] + "\n")

    # ------------------------------------------------------------------ 4
    L.append("\n## 4. 代码/提示词归属分析（A 工程 / B 提示 / C 模型 / D 专家局限）\n")
    L.append("### 4.1 当前分支实际使用的关键代码位置（只读检查，未修改）\n")
    L.append(table(["组件", "代码位置", "关键行为/与错例的关系"], [
        ["首调/用户请求", "mllm/message_builder.py:467-480, 1026-1034", "要求先观察原图、有具体局部疑点时优先局部专家；部分样本（eb081/026 original 等）首调局部后未补 PROBE 或先做局部；9e37 视觉坐标错配被局部优先放大"],
        ["调查停止结构", "mllm/message_builder.py:1037-1059", "_INVESTIGATION_STRUCTURE_B 允许 target 无有效测量仍停止（写理由）；Midjourney303/0824 类可据此直接 finish"],
        ["调查决策规则", "mllm/message_builder.py:1068-1077", "_INVESTIGATION_RULE_1 明写“no minimum call count and no requirement to measure both dimensions or call PIM”，与用户请求“两个问题均需独立调查”存在张力；34 probe-only finish 的提示根源"],
        ["深判证据采纳 CN_DEEP", "state_machine/candidate_policy.py:128-157", "强 TruFor 可独立支持 Tampered（141-143）；PIM 独立强响应可独立支持（143-146）；同区有效响应可相互加强不要求最高分档（147-149）；画面自然/无痕迹非反证；PROBE 低分兼容局部编辑（155-157）；无“非强不能仅凭无反证升级”的句子（legacy CN 101-124 曾有）"],
        ["正式裁决硬约束", "mllm/message_builder.py:765-782, 1520-1525; state_machine/candidate_policy.py:85-88", "多处明确 local Tampered → overall MUST Fake；PROBE 低分+局部编辑证据时总体为假依据是局部；sub13 模型能复述却拒绝执行"],
        ["候选/证据投递", "state_machine/evidence_tokenizer.py:108-188, 819-838, 873-874; state_machine/controller.py:4945-4953", "deep candidate pack 已提供 own/other、band、strong_candidate、per_source、overlap、pim_region_check；9e37 的 requested_region mean≈0/high0 与区外 c1 已投递但模型误用；016 original PIM mean0.400 已投递但模型以 peak/高比例称支持"],
        ["候选 bbox/强档定义", "state_machine/candidate_regions.py:39-46, 60-88; state_machine/candidate_policy.py:100-105", "bbox_normalized_1000 为 [ymin,xmin,ymax,xmax]；TruFor 强档≥0.75响应且≥0.60可靠性；PIM 强档≥0.90；这些字段本身正确，错例多为模型未按字段/内容融合"],
        ["finish_investigation 协议", "state_machine/controller.py:4040-4090", "收到 finish_investigation 即写 finish_record 并 immediate phase=verdict、切正式裁决提示；不校验两维是否 Measured/是否有 unresolved doubt，也未阻止局部未测直接进入裁决"],
        ["候选 grounding", "state_machine/controller.py:391-405（_cited_local_candidates）, 650-744（_local_closing_gap）", "cited 匹配先 bbox IoU≥0.5/候选ID，再以 region evidence_id 回退匹配全部同证据候选；9e37 最终 bbox 与任何候选不重叠仍凭 evidence_id 通过；非强候选只触发 rewrite 提示（5586-5610），模型视觉叙述重写即通过"],
        ["LAST CHECK 覆盖/去重", "state_machine/controller.py:5440-5473, 5773-5785; utils/coverage.py:155-306", "coverage overall schema 检查 local Tampered→Fake、overall Real+未测整图、overall Fake无支持、local definite/uncertain无局部；不检查 overall Uncertain+未测整图，不检查 bbox/高响应；issue_key 以 evidence_key 去重，Midjourney303 重复 finish 后不再重发 local_uncertain_without_trufor"],
        ["LAST CHECK 权限/返回", "state_machine/controller.py:1856-1920（_review_permission_decision）, 5930-5970", "实质 issue+可调用工具+预算→normal 返回调查；否则 rewrite_only；sub13 的 closing_gap 合法允许 probe，但占用了预算；coverage rewrite 与 final gate 的先后/计费造成 T9 无纠正轮"],
        ["最终一致性校验/预算", "state_machine/controller.py:6415-6465（尤其 6428）, 6740-6760（fallback audit）", "local Tampered+overall!=Fake 若 model_turn_count<turn_budget 发一次纠正反馈并 continue；否则记 failed reason=budget_exhausted 且不改标签；无预留轮/安全降级/人工转交"],
        ["synthesis skip", "state_machine/controller.py:7810-7834", "verdict_validation_failed -> skipped_invalid_verdict / verdict_validation_failed，不生成 synthesis；sub13 结果如实记录，避免伪造输出"],
    ]))

    L.append("\n### 4.2 问题清单（按 A/B/C/D 分类，允许一项多类；完整字段见 issue_matrix.json/csv）\n")
    cat_map = {"A": "A 工程实现/协议缺陷", "B": "B 提示词/证据投递冲突", "C": "C 模型证据理解/融合/自主决策（SFT）", "D": "D 专家能力/数据局限"}
    for issue in ISSUES:
        sec = "、".join(cat_map.get(x, x) for x in [issue["category"]] + list(issue.get("secondary_categories") or []))
        L.append(f"\n#### {issue['issue_id']}（主 {cat_map.get(issue['category'], issue['category'])}；兼 {sec}；优先级 {issue.get('priority')}）\n")
        L.append(f"- **问题**：{issue['problem']}")
        L.append(f"- **实际案例**：" + "；".join(issue["cases"]))
        L.append(f"- **代码位置**：" + "；".join(f"`{x}`" for x in issue["code_refs"]))
        L.append(f"- **原因**：{issue['reason']}")
        L.append(f"- **建议处理**：{issue['suggestion']}")
    cat_counts = {k: [] for k in "ABCD"}
    for issue in ISSUES:
        cat_counts[issue["category"]].append(issue["issue_id"])
        for x in issue.get("secondary_categories") or []:
            if x in cat_counts:
                cat_counts[x].append(issue["issue_id"] + "(兼)")
    L.append("\n**类别统计（主/兼）：** " + "；".join(f"{k} {cat_map[k]}：{len(cat_counts[k])}项（{', '.join(cat_counts[k])}）" for k in "ABCD") + "\n")
    L.append("### 4.3 此前已尝试但效果有限的方法（避免重复实验）\n")
    L.append(table(["历史实验", "已尝试内容与效果/教训"], [[a, b] for a, b in PRIOR]))
    L.append("- 结论：不要再次只靠“整体重写深判提示/加强 LAST CHECK 文案/强制更多专家调用”来试图解决当前问题。§14.144/§14.146/§14.147/§14.150/§14.151 已显示这些方法会在降弃权/提采纳/降机械调用之间互相抵消，甚至引入新 FP 与预算失败。下一步应做**小范围工程修复+最小提示修正**，然后以 SFT 解决模型证据融合/校准/停止决策，而非继续堆叠规则。\n")

    # ------------------------------------------------------------------ 5
    L.append("\n## 5. 交付、优先修复与 SFT 建议\n")
    L.append("### 5.1 当前问题清单（按处理类别/优先级）\n")
    L.append("- **A 工程修复（本轮不改，建议下一轮先做）**：I-01（finish 门控/coverage 去重后静默接受，P0）、I-02（标签冲突 validation 预算边界/预留纠正轮/安全降级，P0）、I-03（最终区域 grounding 不验 bbox 高响应/evidence_id 回退过宽，P0）、I-04（缺可见水印/结构客观核验，P1）、I-12（分阶段耗时/可观测性字段缺口，P2）。")
    L.append("- **B 提示词/证据投递小幅调整**：I-05（CN_DEEP 非强同区互证 & PIM 独立强规则缺“非强无正证不升级”约束，P1）、I-06（停止/双目标提示内部冲突：no requirement to measure both dimensions vs 独立调查，P0）、I-04 提示侧水印语义明确（水印=非内容结构，不是局部编辑；P1）、I-07 提示末尾简短硬规则提醒（次要，P1）。")
    L.append("- **C 模型理解/融合/自主决策（SFT 目标）**：I-07（低 PROBE vs 局部 Tampered→Fake 指令遵循，P0）、I-08（跨区混用/坐标错配/视觉幻觉，P1）、I-09（强 TruFor 选择性采纳/自然性否决不一致，P2）、I-10（强证据充分仍低价值 PIM 补测，P3）。")
    L.append("- **D 专家/数据局限（不可仅靠提示/SFT 解决）**：I-11（水印、生成人脸/手臂、自然显著主体高响应；EditBench original 自带水印；需要专家校准/水印抑制或保持 abstain，P2）。")
    L.append("\n### 5.2 SFT 前必须解决的具体问题与优先顺序\n")
    L.append("1. **P0 工程：I-02 标签冲突预算/纠正轮**——为最终一致性校验预留专用轮或先结算 hard consistency 再决定是否 LAST CHECK 返回；预算耗尽时给出合法安全降级/明确失败与人工复核标记，避免非法组合被静默保留或 synthesis 无提示跳过。")
    L.append("2. **P0 工程：I-01/I-06 停止与覆盖闭环**——finish_investigation 至少记录/校验目标覆盖；修复 LAST CHECK issue 去重后允许同一未解决项被接受（Midjourney303）；覆盖检查补上 overall=Uncertain 且整图未测（0824/3aac）；统一提示中“两个目标均需独立调查”与“no requirement to measure both dimensions”的冲突。")
    L.append("3. **P0 工程：I-03 候选区域 grounding**——最终 Tampered 区域必须与 cited candidate/实际高响应区域重叠；禁止仅凭 evidence_id 回退或视觉叙述通过无同区高响应的 Tampered（9e37）。")
    L.append("4. **P1 工程+提示：I-04 水印/非目标结构核验**——加入可见水印/logo/时间戳核查与明确排除语义，修复 081/026/016 original 的 3 例水印 FP，同时用 081/026/016 edited 正例确保不损失真实编辑。")
    L.append("5. **P1 最小提示：I-05 非强证据不能仅凭无反证升级 + PIM-only 强候选内容门槛**——限定 CN_DEEP 的“不要求最高分档/独立强支持”，明确双非强或 PIM-only 强在生成图正常主体/无具体内容正证时应 Uncertain/Not tampered；保留强同区/真实内容正例。")
    L.append("6. **P1 提示/SFT：I-07 低 PROBE 与局部 Tampered→Fake 的硬约束**——先可用短提示/反馈降低；SFT 必须针对此推理链做正反例训练（S-01）。")
    L.append("7. **P2/P3**：I-12 可观测性；I-09/I-10 校准与成本价值判断（SFT）；I-11 专家局限/数据边界另行评估，不重复通过提示堆叠/强制专家尝试解决。")
    L.append("\n### 5.3 §14.141/§14.152 基线数据与是否适合固定为 SFT 候选基线\n")
    L.append(table(["完整60指标", "A §14.141 main", "B §14.149", "C §14.152"], [
        ["总体正确/准确率", f"{BASE['A']['overall_correct']}/60={num(BASE['A']['overall_accuracy'],4)}", f"{BASE['B']['overall_correct']}/60={num(BASE['B']['overall_accuracy'],4)}", f"{BASE['C']['overall_correct']}/60={num(BASE['C']['overall_accuracy'],4)}"],
        ["总体 BA", num(BASE['A']['overall_balanced_accuracy'],4), num(BASE['B']['overall_balanced_accuracy'],4), num(BASE['C']['overall_balanced_accuracy'],4)],
        ["局部正确/准确率", f"{BASE['A']['local_correct']}/60={num(BASE['A']['local_accuracy'],4)}", f"{BASE['B']['local_correct']}/60={num(BASE['B']['local_accuracy'],4)}", f"{BASE['C']['local_correct']}/60={num(BASE['C']['local_accuracy'],4)}"],
        ["both", BASE['A']['both_correct'], BASE['B']['both_correct'], BASE['C']['both_correct']],
        ["未编辑局部FP", BASE['A']['unedited_local_fp'], BASE['B']['unedited_local_fp'], BASE['C']['unedited_local_fp']],
        ["编辑Tampered检出", BASE['A']['edited_tampered_detected'], BASE['B']['edited_tampered_detected'], BASE['C']['edited_tampered_detected']],
        ["bbox/pixel IoU", f"{num(BASE['A']['iou_bbox_mean_edited'],4)}/{num(BASE['A']['iou_pixel_mean_edited'],4)}", f"{num(BASE['B']['iou_bbox_mean_edited'],4)}/{num(BASE['B']['iou_pixel_mean_edited'],4)}", f"{num(BASE['C']['iou_bbox_mean_edited'],4)}/{num(BASE['C']['iou_pixel_mean_edited'],4)}"],
        ["强 TruFor 采纳率", num(BASE['A']['strong_trufor_adopted_rate'],4), num(BASE['B']['strong_trufor_adopted_rate'],4), num(BASE['C']['strong_trufor_adopted_rate'],4)],
        ["双专家同区采纳率", num(BASE['A']['dual_same_region_adoption_rate'],4), num(BASE['B']['dual_same_region_adoption_rate'],4), num(BASE['C']['dual_same_region_adoption_rate'],4)],
        ["validation_failed / synthesis完成", f"{BASE['A']['verdict_validation_failed_n']} / {BASE['A']['synthesis_completed_n']}", f"{BASE['B']['verdict_validation_failed_n']} / {BASE['B']['synthesis_completed_n']}", f"{BASE['C']['verdict_validation_failed_n']} / {BASE['C']['synthesis_completed_n']}"],
        ["统一审计 strict", "不可比", BASE['B']['audit_strict_total'], BASE['C']['audit_strict_total']],
        ["首裁前局部已测 / 无局部测量却明确局部", f"不可比", f"{BASE['B']['first_verdict_local_measured_n']} / {BASE['B']['first_verdict_definite_local_without_local_n']}", f"{BASE['C']['first_verdict_local_measured_n']} / {BASE['C']['first_verdict_definite_local_without_local_n']}"],
    ]))
    L.append(f"- **判断**：{REC['decision']}")
    for ev in REC["evidence"]:
        L.append(f"  - {ev}")
    L.append("\n### 5.4 留给 SFT 的问题：正反例、监督轮次与目标行为\n")
    L.append("> 数据边界：原60图和200图仅用于分析与评测，**不进入训练集**；SFT 正反例应来自独立采集/授权的图像与教师轨迹或离线纠错样本，并做去重/防泄漏。监督只针对公开输出（planning/reasoning/finish_investigation/verdict JSON/validation 纠正轮），不建议模仿隐藏思维链或逐字复述长规则。\n")
    for sft in SFT:
        L.append(f"\n#### {sft['sft_id']}（{sft['priority']}）目标问题：{sft['target_issue']}\n")
        L.append(f"- **准备什么正例**：{sft['positive_examples']}")
        L.append(f"- **准备什么反例**：{sft['negative_examples']}")
        L.append(f"- **监督哪一轮输出**：{sft['supervise_turns']}")
        L.append(f"- **希望学会的行为**：{sft['desired_behavior']}")
        L.append(f"- **避免学到的偏差**：{sft['do_not_learn']}")
    L.append("\n**建议的数据构造/评价方式**：先用 P0-P1 工程+最小提示修复重新跑原60图形成干净基线；再以独立训练集构造 S-01~S-04 的成对样本（同一证据状态下正确采纳 vs 误采纳的 chosen/rejected）做 SFT/偏好优化，重点监督 expert 证据返回后的第一轮证据解释、finish 决策、formal verdict 与 validation 纠正轮；保留原60/200作为只看不训练的 held-out 评测，按 FP 类型（水印/生成伪影/自然主体/PIM-only/非强同区）与停止错误分项验收。\n")
    L.append("### 5.5 产物与边界\n")
    L.append("- 脚本：`scripts/analyze_offline_error_14153.py`（提取与统计）、`scripts/analyze_offline_error_14153_report.py`（本报告渲染）。")
    L.append("- 产物：`sft_data/offline_analysis_14153_20261219/`：`analysis/report.md`、`analysis/summary.json`；`fp8_analysis.json`、`fp8_per_image.csv`、`fp8_candidates.csv`、`fp8_timeline_turns.csv`；`positive_pairs.json/csv`；`stop60_analysis.json`、`stop60_per_image.csv`；`label_conflict_analysis.json`、`label_conflict_sub13_timeline.csv`；`strong_before_pim.json/csv`；`audit_continue_needed_events.json/csv`；`issue_matrix.json/csv`、`sft_plan.csv`；`README.md`。")
    L.append("- 本轮范围：只做离线错例分析，未重新运行模型/专家，未改运行时代码/提示词/控制器/专家配置，未开展 SFT/200图复测，未合 main；完成后停止等待审核。")

    (A / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    # compact README
    R = []
    R.append("# §14.153 §14.152 完整60图离线错例分析\n")
    R.append("- 报告：`analysis/report.md`；汇总数据：`analysis/summary.json`。")
    R.append("- 文件：`fp8_analysis.json` / `fp8_per_image.csv` / `fp8_candidates.csv` / `fp8_timeline_turns.csv`（8张局部误报逐图）；`positive_pairs.json/csv`（正例配对）；`stop60_analysis.json` / `stop60_per_image.csv`（60图停止/补测）；`label_conflict_analysis.json` / `label_conflict_sub13_timeline.csv`（标签冲突时间线）；`strong_before_pim.json/csv`；`audit_continue_needed_events.json/csv`；`issue_matrix.json/csv`、`sft_plan.csv`。")
    R.append("- 核心结论：8张未编辑局部FP为水印3（081/026/016 original）、生成伪影/人脸/手臂3（SD15/Firefly 20af/dfe5）、真实照片自然主体2（9e37/62b）；A/B/C FP数3/6/8。完整60：首调后1次调用即finish 36/60（probe34、trufor2、pim0）；首裁前≥2调用24/60；首次finish目标未测48/60；LAST CHECK返回39样本/50次，后补测37样本/61次；19条文字-动作矛盾（全为局部未测却finish）。标签冲突：sub13 edited 4次formal verdict后turn9 budget_exhausted validation_failed、synthesis skipped；其余59张成功修正2张（sub18 edited、eb016 edited）。")
    R.append("- 分类结论：A 工程 P0（标签冲突预算/纠正轮、finish/覆盖去重、bbox grounding）；B 最小提示（非强同区/PIM独立强约束、停止双目标冲突、水印语义）；C SFT（低PROBE与局部Tampered规则、证据校准/跨区/选择性采纳/停止）；D 专家/数据局限（水印/生成伪影/自然主体）；不建议把 §14.152 直接固定为 SFT 唯一候选基线，先修 P0/P1 后复测60再评估。")
    R.append("- 边界：只离线分析，不改运行时、不SFT/200图、不合并main。")
    (OUT / "README.md").write_text("\n".join(R) + "\n", encoding="utf-8")
    print("wrote", A / "report.md", "chars", sum(len(x) for x in L))


if __name__ == "__main__":
    main()
