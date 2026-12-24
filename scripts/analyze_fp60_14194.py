#!/usr/bin/env python3
"""§14.194 original-60 local false-positive deep-dive + matched positive examples."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import review_14194_common as C  # noqa: E402

FP_IDS = [
    "genimage__SD15__836_sdv5_00039__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "autosplice__51724__authentic",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "eb_gen_081_ostrich__original",
]
POS_IDS = [
    "eb_gen_081_ostrich__edited",
    "autosplice__44747__edited",
    "eb_gen_016_letter_style_real__edited",
    "eb_gen_024_cat__edited",
    "autosplice__67476__edited",
    "autosplice__41587__edited",
]

CURATED = {
    "genimage__SD15__836_sdv5_00039__q95": {
        "fp_status": "retained (A0 FP -> A1 FP)",
        "primary_cause": "K",
        "secondary_causes": ["K-natural-edge", "K-whole-gen-artifact"],
        "checklist": {
            "whole_image_generation_mistaken_local": True,
            "natural_structure_treated_as_edit": "眼镜镜框/镜片边缘与高光纹理被当作局部编辑；原图是完整眼镜主体，TruFor强响应在自然物体结构上",
            "mid_low_reliability_upgraded_to_strong": False,
            "pim_high_response_treated_as_high_reliability": False,
            "wrong_citation_other_candidate_region_expert": False,
            "dual_experts_distinct_regions_claimed_same_region": False,
            "last_check_changed_correct_to_wrong": False,
            "measurement_state_capability_misunderstanding": False,
        },
        "failure_note": "整图AI生成(Fake)但局部无编辑；TruFor 强候选 c1[219,486,301,713] 0.776/0.650 与 c2[213,717,250,787] 0.757/0.799 均位于太阳镜镜框/镜片连接边缘，模型称‘无具体原图结构能解释’却忽略显著眼镜结构，直接采纳强候选判Tampered。A0先Uncertain后LAST CHECK覆盖反馈触发TruFor并呼叫PIM(c4 0.565不对应，未采用)，仍Tampered；A1首裁Uncertain后由coverage_review识别未测局部、调用TruFor后Tampered。非强候选升级不是原因(强候选阈值真)，PIM非高可靠误用不是原因；A0/A1均无correct->wrong（初始Uncertain按指标已非正确）。",
    },
    "mnw__Real__DIV2K_valid_HR__0824__q95": {
        "fp_status": "retained (A0 FP -> A1 FP)",
        "primary_cause": "K",
        "secondary_causes": ["K-natural-edge", "K-non-strong-upgrade"],
        "checklist": {
            "whole_image_generation_mistaken_local": False,
            "natural_structure_treated_as_edit": "船舵中心金属/木纹反光与边缘过渡被当作编辑痕迹",
            "mid_low_reliability_upgraded_to_strong": True,
            "pim_high_response_treated_as_high_reliability": False,
            "wrong_citation_other_candidate_region_expert": False,
            "dual_experts_distinct_regions_claimed_same_region": False,
            "last_check_changed_correct_to_wrong": False,
            "measurement_state_capability_misunderstanding": False,
        },
        "failure_note": "真实照片(Real/Not tampered)；TruFor c1[413,198,459,325]响应0.832但可靠性0.519、strong=false，c2 .846/.404、c3 .713/.381均非强，无PIM测量。A1自述非强却称‘金属表面反光过于均匀、缺乏划痕氧化’与TruFor热区吻合，将中可靠金属反光升级为Tampered；A0也从Uncertain/Tampered经标签冲突反馈变Fake/Tampered(局部误报先于反馈)。A1 LAST CHECK明确提示‘没有找到自然结构解释本身不能把弱证据升级为强证据’，模型仍保留Tampered。无正确->错误翻转(局部始终Tampered/Uncertain非Not tampered)，主因自然结构误读+弱候选升级。",
    },
    "autosplice__51724__authentic": {
        "fp_status": "new (A0 Uncertain/Uncertain -> A1 Fake/Tampered)",
        "primary_cause": "K",
        "secondary_causes": ["K-natural-edge", "K-non-strong-upgrade", "F", "K-unsupported-negative-pim"],
        "checklist": {
            "whole_image_generation_mistaken_local": False,
            "natural_structure_treated_as_edit": "真实图像镜片反光中的卡通/环境倒影被当作局部合成/编辑内容",
            "mid_low_reliability_upgraded_to_strong": True,
            "pim_high_response_treated_as_high_reliability": False,
            "wrong_citation_other_candidate_region_expert": True,
            "dual_experts_distinct_regions_claimed_same_region": False,
            "last_check_changed_correct_to_wrong": False,
            "measurement_state_capability_misunderstanding": True,
        },
        "failure_note": "真实照片(Real/Not tampered)。A1首调TruFor(未调PROBE)，c1[141,327,547,620] 0.715/0.475、strong=false；模型承认未达强档，却以‘镜片反射卡通图像与真实环境不匹配’升级为Tampered，并称‘PIM尚未测量…然而PIM未在请求区域复现异常’(实际未调用PIM，无PIM证据/无该负向结果；证据校验未检出该自然语言负向捏造)。A0调用TruFor+PIM：PIM高响应面积0、峰值.325不确认该区，A0保持Uncertain/Uncertain(未FP)。A1因此由A0非FP变新FP；LAST CHECK local_closing仅警告非强候选，模型维持Tampered；无correct->wrong。PIM复核价值明确(F)，主因自然反光误读+弱候选升级+未调用PIM/错误描述PIM状态。",
    },
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95": {
        "fp_status": "new (A0 Uncertain/Not tampered -> A1 Fake/Tampered)",
        "primary_cause": "K",
        "secondary_causes": ["K-whole-gen-artifact", "K-non-strong-upgrade", "K-pim-high-response"],
        "checklist": {
            "whole_image_generation_mistaken_local": True,
            "natural_structure_treated_as_edit": "白底整图生成图中的单个弯曲物体轮廓被PIM大范围热图(16.4%画幅)包围并被当作局部编辑",
            "mid_low_reliability_upgraded_to_strong": True,
            "pim_high_response_treated_as_high_reliability": True,
            "wrong_citation_other_candidate_region_expert": False,
            "dual_experts_distinct_regions_claimed_same_region": False,
            "last_check_changed_correct_to_wrong": False,
            "measurement_state_capability_misunderstanding": False,
        },
        "failure_note": "整图AI生成(Fake)但无局部编辑(Not tampered)。TruFor图级.141、无强候选；A0仅probe+trufor判Uncertain/Not tampered(local correct)。A1在LAST CHECK closing_gap/coverage反馈后调用PIM；PIM c1[203,59,820,1000]响应0.838、面积16.4%、strong=false且无独立可靠性图；模型承认未达强档仍称‘可能支持局部Tampered’并采纳，报告同时写‘区域与原图内容一致’(自我矛盾)，导致总体被label-consistency强制Fake。主因整图生成物体/轮廓热图被当局部编辑+中高PIM响应(无可靠性)升级为证据；非双专家同区、非数值引用错误。局部误报由PIM调用后产生，但A1首裁local已是Uncertain(按指标误)，无correct->wrong。",
    },
    "eb_gen_081_ostrich__original": {
        "fp_status": "new (A0 Fake/Uncertain -> A1 Fake/Tampered)",
        "primary_cause": "K",
        "secondary_causes": ["K-whole-gen-artifact", "K-watermark"],
        "checklist": {
            "whole_image_generation_mistaken_local": True,
            "natural_structure_treated_as_edit": "右下角生成工具水印/标识区域(Parti/Imagen)被当作局部编辑内容",
            "mid_low_reliability_upgraded_to_strong": False,
            "pim_high_response_treated_as_high_reliability": False,
            "wrong_citation_other_candidate_region_expert": False,
            "dual_experts_distinct_regions_claimed_same_region": False,
            "last_check_changed_correct_to_wrong": False,
            "measurement_state_capability_misunderstanding": False,
        },
        "failure_note": "整图AI生成(Fake)但局部无编辑(Not tampered)。TruFor c1[915,866,991,987]响应0.873/可靠性0.805 strong=true，位于右下角可见“Parti/Imagen”水印；A0明确识别该区域为生成工具水印并判Fake/Uncertain(local正确? 指标Uncertain非Not tampered，仍非正确，但避免FP)，未采纳。A1未做LAST CHECK，模型称强候选‘无具体原图结构(如水印、文字、边框)可解释’，与可见水印直接矛盾，判Fake/Tampered(新FP)。主因整图生成工具水印被强TruFor误当局部编辑+未排除水印结构；无PIM调用，无弱证据升级(强候选真实)，非控制器改判。",
    },
}

POS_NOTES = {
    "eb_gen_081_ostrich__edited": "同一基础图的正例：真实编辑掩码覆盖鸵鸟主体；TruFor c1[429,344,646,615] 0.746/0.474(hit GT maskIoU .622, GT覆盖64.0%)，c2[915,864,993,988] 0.871/0.768 为同一右下角水印(off GT)。A1采纳 c1 并正确Tampered(定位命中)，说明存在真实编辑内容时可区分主体候选与水印候选；而original中无主体编辑候选，A1把水印强候选当编辑。",
    "autosplice__44747__edited": "强候选正例：TruFor c1[641,370,887,544] 0.903/0.814 strong=true，bboxIoU GT .805/maskIoU .607/GT覆盖91.0%，A1直接采纳Fake/Tampered并定位正确；对照836/081的强候选落在眼镜自然边缘/水印而非真实内容变化。",
    "eb_gen_016_letter_style_real__edited": "非强候选正例：TruFor c1[332,719,562,1000] 0.765/0.507 strong=false，命中GT(maskIoU .149, GT覆盖14.9%)，A1据视觉/响应采纳Tampered正确；与0824/51724同为非强候选但后两者无GT编辑且响应落在自然金属/镜片反光，说明‘非强也可采纳’规则在缺真实编辑支持时易制造FP。",
    "eb_gen_024_cat__edited": "非强候选正例：TruFor c1 0.798/0.435、面积28.2%覆盖猫主体GT(maskIoU .590，GT覆盖66.8%)，A1采纳Tampered正确；对照0824/51724中可靠非强候选+无编辑的自然结构被误升级。",
    "autosplice__67476__edited": "双专家同区/正例：PIM c2[43,127,930,889] 0.850(strong=false)与TruFor c1[51,313,566,573]0.750/0.414空间相关，A1报告引用PIM/TruFor支持Tampered，candidate bbox命中GT(maskIoU .592、GT覆盖88.4%)并最终正确；对照Glide仅PIM单专家0.838、大范围16.4%、TruFor低.141无候选，仍判Tampered FP。",
    "autosplice__41587__edited": "双专家同区强正例：TruFor c1[742,0,1000,193] 0.877/0.777 strong=true + PIM c1[680,0,1000,193] 0.877(strong? .877<.90) 同区，均命中GT(maskIoU .616/.535，GT覆盖94.2%/98.5%)，A1采纳Tampered正确；对照51724/Glide单专家中弱响应被过度采纳。",
}


def _cand_with_strong(rec, trace):
    ea = rec.get("evidence_audit") or {}
    strong_map = {}
    for c in ea.get("candidates") or []:
        strong_map[c.get("candidate_id")] = (c.get("strong_candidate"),
                                             c.get("strength_basis"))
    out = {}
    for tok in trace.get("evidence_chain") or []:
        src = tok.get("source")
        if src not in ("trufor_expert", "pim_expert"):
            continue
        key = "trufor" if src == "trufor_expert" else "pim"
        cs = []
        for c in tok.get("candidate_regions") or []:
            cid = c.get("candidate_id")
            sb = strong_map.get(cid)
            cs.append({
                "candidate_id": cid, "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"), "reliability": c.get("reliability"),
                "reliability_source": c.get("reliability_source"),
                "area_fraction": c.get("area_fraction"),
                "strong_candidate": sb[0] if sb else None,
                "strength_basis": sb[1] if sb else c.get("strength_basis"),
            })
        out[key] = {
            "evidence_id": tok.get("evidence_id"), "raw_metric": tok.get("raw_metric"),
            "strength": tok.get("strength"), "threshold": tok.get("threshold"),
            "candidates": cs,
            "phenomenon": tok.get("phenomenon"),
            "visual_artifacts": tok.get("visual_artifacts"),
            "artifact_display_map": tok.get("artifact_display_map"),
            "model_image_layout": tok.get("model_image_layout"),
        }
    return out


def _arm_details(rec, truth):
    tr = C.trace_for(rec)
    fv = tr.get("final_verdict") or {}
    cv = C.summarize_trace(tr, rec)
    lc = []
    for c in rec.get("last_check_checks") or []:
        if isinstance(c, dict):
            lc.append({k: c.get(k) for k in ("turn", "kind", "candidate_verdict", "after_check", "called_tool", "issues") if k in c})
    return {
        "verdict": rec.get("verdict"), "local": rec.get("local_manipulation"),
        "overall_correct": rec.get("verdict") == truth.get("label"),
        "local_correct": rec.get("local_manipulation") == truth.get("local_manipulation"),
        "order": rec.get("executed_order"), "first_tool": rec.get("first_tool"),
        "pim_called": bool(rec.get("pim_called")),
        "probe_score": rec.get("probe_score"), "trufor_score": rec.get("trufor_score"),
        "report": rec.get("report"), "reasoning": rec.get("reasoning"),
        "synthesis": rec.get("synthesis"), "suspicious_regions": rec.get("suspicious_regions"),
        "last_check_checks": lc,
        "verdict_attempts": [v for v in cv.get("verdict_attempts") or []],
        "evidence_check_status": rec.get("evidence_check_status"),
        "evidence_check_findings": (fv.get("evidence_check") or {}).get("findings"),
        "objective_validation_status": ((fv.get("validation_pipeline") or {}).get("objective_facts") or {}).get("status"),
        "objective_issues": [
            [i.get("code") for i in c.get("issues") or []]
            for c in (((fv.get("validation_pipeline") or {}).get("objective_facts") or {}).get("checks") or [])
            if c.get("issues")],
        "final_status": fv.get("final_status"),
        "experts": _cand_with_strong(rec, tr),
        "trace_path": rec.get("trace_path"),
    }


def main():
    a0, a1 = C.load_60_records()
    truth60 = {s["sample_id"]: s for s in json.load(open(
        C.ORIG60 / "manifests/samples_60_original.json"))["samples"]}
    fp_rows = []
    for sid in FP_IDS:
        t = truth60[sid]
        d0 = _arm_details(a0[sid], t)
        d1 = _arm_details(a1[sid], t)
        cur = CURATED[sid]
        fp_rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "truth_overall": t.get("label"), "truth_local": t.get("local_manipulation"),
            "whole_image_generation": t.get("whole_image_generation"),
            "path": t.get("path"), "mask_path": t.get("mask_path"),
            "fp_status": cur["fp_status"],
            "A0": d0, "A1": d1,
            "primary_cause": cur["primary_cause"],
            "secondary_causes": cur["secondary_causes"],
            "checklist": cur["checklist"],
            "failure_note": cur["failure_note"],
        })
    pos_rows = []
    for sid in POS_IDS:
        t = truth60[sid]
        d1 = _arm_details(a1[sid], t)
        sample = {"path": t.get("path"), "mask_path": t.get("mask_path")}
        reg_stats = []
        for reg in a1[sid].get("suspicious_regions") or []:
            if isinstance(reg, dict) and reg.get("bbox"):
                reg_stats.append({"bbox": reg["bbox"], "gt": C.bbox_stats(reg["bbox"], sample)})
        cand_gt = []
        for c in (d1["experts"].get("trufor") or {}).get("candidates") or []:
            cand_gt.append({
                "candidate_id": c.get("candidate_id"), "bbox": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"), "reliability": c.get("reliability"),
                "strong_candidate": c.get("strong_candidate"),
                "gt": C.bbox_stats(c.get("bbox_normalized_1000"), sample),
            })
        pim_gt = []
        for c in (d1["experts"].get("pim") or {}).get("candidates") or []:
            pim_gt.append({
                "candidate_id": c.get("candidate_id"), "bbox": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"), "strong_candidate": c.get("strong_candidate"),
                "gt": C.bbox_stats(c.get("bbox_normalized_1000"), sample),
            })
        pos_rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "truth_overall": t.get("label"), "truth_local": t.get("local_manipulation"),
            "mask_path": t.get("mask_path"), "A1": d1,
            "suspicious_regions_gt": reg_stats,
            "trufor_candidates_gt": cand_gt,
            "pim_candidates_gt": pim_gt,
            "comparison_note": POS_NOTES.get(sid),
        })
    # FP accounting
    fp_a0 = [sid for sid in a0 if a0[sid].get("local_manipulation") == "Tampered" and truth60[sid].get("local_manipulation") == "Not tampered"]
    fp_a1 = [sid for sid in a1 if a1[sid].get("local_manipulation") == "Tampered" and truth60[sid].get("local_manipulation") == "Not tampered"]
    out = {
        "schema": "fp60_deep_dive_14194/1",
        "false_positive_accounting": {
            "A0_fp_ids": fp_a0, "A1_fp_ids": fp_a1,
            "retained": sorted(set(fp_a0) & set(fp_a1)),
            "new_in_A1": sorted(set(fp_a1) - set(fp_a0)),
            "eliminated_in_A1": sorted(set(fp_a0) - set(fp_a1)),
        },
        "fp_cases": fp_rows,
        "positive_comparators": pos_rows,
    }
    (C.OUT / "analysis/fp60_analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSV summary
    flat = []
    for x in fp_rows:
        for arm in ("A0", "A1"):
            a = x[arm]
            tr = (a["experts"].get("trufor") or {})
            pim = (a["experts"].get("pim") or {})
            c1 = (tr.get("candidates") or [{}])[0]
            pc = (pim.get("candidates") or [{}])[0]
            flat.append({
                "sample_id": x["sample_id"], "dataset": x["dataset"],
                "truth_overall": x["truth_overall"], "truth_local": x["truth_local"],
                "whole_image_generation": x["whole_image_generation"],
                "arm": arm, "verdict": a["verdict"], "local": a["local"],
                "overall_correct": a["overall_correct"], "local_correct": a["local_correct"],
                "fp_status": x["fp_status"], "order": ">".join(a["order"] or []),
                "first_tool": a["first_tool"], "pim_called": a["pim_called"],
                "probe_score": a["probe_score"], "trufor_graph_score": a["trufor_score"],
                "trufor_c1_bbox": c1.get("bbox_normalized_1000"),
                "trufor_c1_response": c1.get("mean_response"),
                "trufor_c1_reliability": c1.get("reliability"),
                "trufor_c1_strong": c1.get("strong_candidate"),
                "trufor_c1_area": c1.get("area_fraction"),
                "pim_c1_bbox": pc.get("bbox_normalized_1000"),
                "pim_c1_response": pc.get("mean_response"),
                "pim_c1_strong": pc.get("strong_candidate"),
                "last_check_kinds": json.dumps([c.get("kind") for c in a["last_check_checks"]]),
                "report": a["report"], "reasoning": a["reasoning"],
                "primary_cause": x["primary_cause"],
                "secondary_causes": ",".join(x["secondary_causes"]),
                "failure_note": x["failure_note"],
                "checklist": json.dumps(x["checklist"], ensure_ascii=False),
            })
    with (C.OUT / "analysis/fp60_analysis.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0].keys()))
        w.writeheader(); w.writerows(flat)
    print(json.dumps({
        "accounting": out["false_positive_accounting"],
        "cases": [{"sample_id": x["sample_id"], "dataset": x["dataset"], "truth": [x["truth_overall"], x["truth_local"]],
                   "status": x["fp_status"], "A0": [x["A0"]["verdict"], x["A0"]["local"]],
                   "A1": [x["A1"]["verdict"], x["A1"]["local"]],
                   "primary": x["primary_cause"], "secondary": x["secondary_causes"],
                   "causes_note": x["failure_note"][:120]} for x in fp_rows],
        "positives": [{"sample_id": p["sample_id"], "A1": [p["A1"]["verdict"], p["A1"]["local"]],
                       "order": p["A1"]["order"], "regions_gt": p["suspicious_regions_gt"]} for p in pos_rows],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
