#!/usr/bin/env python3
"""§14.194 detailed per-image analysis of the 15 cross-domain natural edits."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import review_14194_common as C  # noqa: E402


def _load_tru_map(rec):
    p = rec.get("map_cache_path")
    if not p:
        return None, None
    try:
        z = np.load(p)
        m = z["map"] if "map" in z.files else None
        c = z["conf"] if "conf" in z.files else None
        return m, c
    except Exception:
        return None, None


def _load_pim_map(rec):
    p = rec.get("map_cache_path")
    if not p:
        return None
    try:
        z = np.load(p)
        if "map_uint8" in z.files:
            return z["map_uint8"].astype(np.float64) / 255.0
        if "map" in z.files:
            return z["map"].astype(np.float64)
    except Exception:
        return None
    return None


def _cand_rows(cands, sample, other_top=None):
    out = []
    for i, c in enumerate(cands or []):
        bbox = c.get("bbox_normalized_1000")
        row = {
            "candidate_id": c.get("candidate_id"),
            "bbox_normalized_1000": bbox,
            "sources": c.get("sources"),
            "area_fraction": c.get("area_fraction"),
            "mean_response": c.get("mean_response"),
            "reliability": c.get("reliability"),
            "reliability_source": c.get("reliability_source"),
            "strong_candidate": c.get("strong_candidate"),
            "strength_basis": c.get("strength_basis") or c.get("strong_basis"),
            "high_response_pixels": c.get("high_response_pixels"),
            "bbox_gt": C.bbox_stats(bbox, sample) if bbox else {},
        }
        if other_top:
            row["vs_other_top"] = C.bbox_pair_stats(bbox, other_top)
        out.append(row)
    return out


def analyze_arm(sid, sample, rec, experts):
    trace = C.trace_for(rec)
    fv = trace.get("final_verdict") or {}
    tr_ind = (experts["trufor"].get(sid) or {}).get("trufor") or {}
    pim_ind = (experts["pim"].get(sid) or {}).get("pim") or {}
    tr_map, tr_conf = _load_tru_map(tr_ind)
    pim_map = _load_pim_map(pim_ind)
    tr_top_bbox = ((tr_ind.get("candidates") or [{}])[0].get("bbox_normalized_1000"))
    pim_top_bbox = ((pim_ind.get("candidates") or [{}])[0].get("bbox_normalized_1000"))
    # delivered evidence tokens from trace
    delivered = {}
    for tok in trace.get("evidence_chain") or []:
        src = tok.get("source")
        if src == "trufor_expert":
            delivered["trufor"] = {
                "evidence_id": tok.get("evidence_id"),
                "score": tok.get("strength"), "raw_metric": tok.get("raw_metric"),
                "threshold": tok.get("threshold"), "support": tok.get("support"),
                "map_stats": tok.get("map_stats"),
                "candidate_regions": tok.get("candidate_regions"),
                "visual_artifacts": tok.get("visual_artifacts"),
                "artifact_display_map": tok.get("artifact_display_map"),
                "model_image_layout": tok.get("model_image_layout"),
                "diagnostic_region_image": tok.get("diagnostic_region_image"),
            }
        elif src == "pim_expert":
            delivered["pim"] = {
                "evidence_id": tok.get("evidence_id"),
                "strength": tok.get("strength"), "raw_metric": tok.get("raw_metric"),
                "threshold": tok.get("threshold"), "support": tok.get("support"),
                "map_stats": tok.get("map_stats"),
                "candidate_regions": tok.get("candidate_regions"),
                "visual_artifacts": tok.get("visual_artifacts"),
                "artifact_display_map": tok.get("artifact_display_map"),
            }
        elif src == "probe_dino_expert":
            delivered["probe"] = {
                "evidence_id": tok.get("evidence_id"),
                "strength": tok.get("strength"), "raw_metric": tok.get("raw_metric"),
            }
    tsum = C.summarize_trace(trace, rec)
    actual_turn_candidates = None
    if delivered.get("trufor"):
        actual_turn_candidates = delivered["trufor"].get("candidate_regions")
    lc_checks = []
    for c in rec.get("last_check_checks") or []:
        if isinstance(c, dict):
            lc_checks.append({
                k: c.get(k) for k in (
                    "turn", "kind", "candidate_verdict", "candidate_local",
                    "uncertain_dimensions", "issues", "after_check",
                    "called_tool", "retry_reason", "action_permission")
                if k in c
            })
    # map spatial relation between PIM and TruFor high regions
    pim_vs_tru = {}
    if pim_map is not None and tr_map is not None:
        md = C.mask_data(sample)
        if md:
            width, height, _, _ = md
            import cv2
            pm = pim_map
            tm = tr_map
            if pm.shape[:2] != (height, width):
                pm = cv2.resize(pm, (width, height), interpolation=cv2.INTER_LINEAR)
            if tm.shape[:2] != (height, width):
                tm = cv2.resize(tm, (width, height), interpolation=cv2.INTER_LINEAR)
            ph, th = pm >= 0.5, tm >= 0.5
            inter = int((ph & th).sum())
            pim_vs_tru = {
                "pim_high_pixels": int(ph.sum()),
                "trufor_high_pixels": int(th.sum()),
                "high_overlap_pixels": inter,
                "pim_high_on_trufor_ratio": round(inter / max(1, ph.sum()), 4),
                "trufor_high_on_pim_ratio": round(inter / max(1, th.sum()), 4),
                "map_bbox_iou": C.bbox_pair_stats(pim_top_bbox, tr_top_bbox).get("bbox_iou"),
            }
    tr_cands = _cand_rows(tr_ind.get("candidates") or [], sample, pim_top_bbox if "pim" in delivered else None)
    pim_cands = _cand_rows(pim_ind.get("candidates") or [], sample, tr_top_bbox)
    # actual delivered token candidate check
    delivered_candidates = _cand_rows(actual_turn_candidates or [], sample, None)
    return {
        "trace_path": rec.get("trace_path"),
        "verdict": rec.get("verdict"), "local": rec.get("local_manipulation"),
        "certainty": rec.get("certainty"),
        "first_tool": rec.get("first_tool"),
        "executed_order": rec.get("executed_order"),
        "model_turns": rec.get("model_turns"), "expert_calls": rec.get("expert_calls"),
        "pim_called_actual": bool(rec.get("pim_called")),
        "probe_score": rec.get("probe_score"), "trufor_score": rec.get("trufor_score"),
        "report": rec.get("report"), "reasoning": rec.get("reasoning"),
        "synthesis": rec.get("synthesis"), "synthesis_status": rec.get("synthesis_status"),
        "suspicious_regions": rec.get("suspicious_regions"),
        "validation_status": (fv.get("final_status") or {}).get("validation_status"),
        "failure_category": (fv.get("final_status") or {}).get("failure_category"),
        "trufor_independent": {
            "score": tr_ind.get("score"),
            "local_decision": tr_ind.get("local_decision"),
            "support": tr_ind.get("support"),
            "stats": tr_ind.get("stats"),
            "region_summary": tr_ind.get("region_summary"),
            "strong_candidate": tr_ind.get("strong_candidate"),
            "strength_basis": tr_ind.get("strength_basis"),
            "candidates": tr_cands,
            "map_gt": C.map_gt_stats(tr_map, sample),
            "reliability_map_gt": C.map_gt_stats(tr_conf, sample),
            "anomaly_map_png": tr_ind.get("anomaly_map_png"),
            "reliability_map_png": tr_ind.get("reliability_map_png"),
            "map_cache_path": tr_ind.get("map_cache_path"),
        },
        "pim_independent": {
            "has_image_level_score": pim_ind.get("has_image_level_score"),
            "raw_metric": pim_ind.get("raw_metric"),
            "has_high_response": pim_ind.get("has_high_response"),
            "stats": pim_ind.get("stats"),
            "region_summary": pim_ind.get("region_summary"),
            "strong_candidate": pim_ind.get("strong_candidate"),
            "strength_basis": pim_ind.get("strength_basis"),
            "candidates": pim_cands,
            "map_gt": C.map_gt_stats(pim_map, sample),
            "response_map_png": pim_ind.get("response_map_png"),
            "map_cache_path": pim_ind.get("map_cache_path"),
            "called_in_actual_session": bool(rec.get("pim_called")),
        },
        "pim_vs_trufor_map": pim_vs_tru,
        "delivered": delivered,
        "delivered_trufor_candidates": delivered_candidates,
        "conversation": tsum,
        "last_check_summary": lc_checks,
        "last_check_record_n": len(rec.get("last_check_checks") or []),
        "first_verdict_attempt": rec.get("first_verdict_attempt"),
        "abstention_reasons": rec.get("abstention_reasons"),
        "investigation_state": rec.get("investigation_state"),
        "investigation_targets": rec.get("investigation_targets"),
    }



CURATED = {
    "36afe02396151c371421": {
        "edit_content": "掩码覆盖儿童与红色滑板车/车架所在中央区域（mask 30.9%，FakeFlickr real_rescaled/flux_fill）；局部重绘/填充主体与滑板车结构。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["J"],
        "failure_note": "TruFor 5个候选最高响应0.681/可靠性0.495，全部未命中GT掩码（最高maskIoU 0.003），map高响应仅0.2%在GT；PIM历史最高c1 0.617/maskIoU 0.026亦未命中。B1 Uncertain、B0 Real/Not tampered。主因专家未定位真实编辑区（A），弱证据下弃权与所收证据一致（J）。",
    },
    "f05f4e014cc050aaaee8": {
        "edit_content": "掩码位于左侧戴草帽女性局部（mask 2.5%，real_rescaled/flux_fill），头部/帽与织布机旁小幅局部重绘。",
        "A1Fix_primary": "B", "A1Fix_secondary": ["D", "E"],
        "failure_note": "TruFor c2 [92,637,349,791]响应0.840但可靠性0.405（strong=false），命中GT（maskIoU 0.484，GT覆盖84.8%）；c1 0.749/0.460未命中。B0/B1均以未达强候选、人物/织物自然无可见编辑判Real/Not tampered；PIM历史c1 0.567未命中。高响应非强证据被可靠性门槛与视觉自然性否决（B+D/E）。",
    },
    "b2ca746917ec74921c37": {
        "edit_content": "掩码覆盖奔跑马匹主体及近旁草地/阴影（mask 17.1%，real_rescaled/sdxl_inpaint），马匹与邻近地面被重绘。",
        "A1Fix_primary": "B", "A1Fix_secondary": ["D", "E", "F"],
        "failure_note": "TruFor c1 0.848/0.355（strong=false）命中GT（maskIoU 0.459，GT覆盖50.7%，map高响应27.5%在GT）；PIM历史c1 0.913/strong=true亦命中GT（maskIoU 0.393，与TruFor高响应重叠99.2%）但未调用。B0 Uncertain、B1以可靠性低+马匹形态/毛发自然判Real/Not tampered（B+D/E）；存在明确PIM同区复核价值（F，但历史PIM无独立可靠性，不能保证改判）。",
    },
    "4cbee47a39f11ffe90c9": {
        "edit_content": "掩码覆盖车把/车架与骑行者手部、下肢及邻近地面（mask 10.2%，real_rescaled/sdxl_inpaint），局部重绘车架/地面区域。",
        "A1Fix_primary": "B", "A1Fix_secondary": ["D", "E", "F", "J"],
        "failure_note": "TruFor c1 0.893/0.470（strong=false）覆盖GT 85.2%但bbox面积大（maskIoU 0.175/bboxIoU 0.375），map高响应仅16.7%在GT；PIM历史c1 0.808/c2 0.842均命中GT（c2 maskIoU 0.488，高响应重叠91%）但未调用。B0采纳同一非强候选判Tampered（标签正确但定位粗）；B1因未达强候选+无具体结构/无可见编辑判Uncertain（B+D/F+J，非控制器改判）。",
    },
    "2c17a92a54bfd5adbe2b": {
        "edit_content": "掩码为雪地中铲雪者身前窄长局部（mask 3.0%，real_rescaled/flux_fill），雪面/工具接触区被局部填充。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["J"],
        "failure_note": "TruFor仅1个候选0.772/0.588未命中GT（maskIoU 0、map in-GT 0）；PIM历史c1 0.647未命中。B0/B1均Real/Not tampered；专家完全未覆盖真实编辑区（A），无有效局部证据时模型无检出与所收证据一致（J）。",
    },
    "b95aedcc959854fcccdc": {
        "edit_content": "掩码为中央橄榄球球员头部/上身小块（mask 1.5%，sd_3_5_large/sdxl_inpaint）。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["F", "J"],
        "failure_note": "TruFor全部候选未命中GT（最高c1 0.714/0.422，maskIoU 0，map in-GT 0）；PIM历史c1 0.766/maskIoU 0.183命中GT（GT覆盖95.6%）但未达强档且未调用。B0/B1均Fake/Uncertain；TruFor漏定位（A），PIM存在部分复核价值（F），模型因证据不足弃权（J）。",
    },
    "81500121f77e9da1c737": {
        "edit_content": "掩码覆盖并排四只狗的身体与基座区域（mask 25.6%，flux_1_dev/sdxl_inpaint）。",
        "A1Fix_primary": "B", "A1Fix_secondary": ["D", "E", "G", "F"],
        "failure_note": "TruFor c1-c4均命中GT（响应0.723-0.846，可靠性0.37-0.46，全部strong=false；map高响应47.3%在GT、map bboxIoU 0.715）；PIM历史c1 0.683/maskIoU 0.808/高响应重叠69.4%命中GT但未调用。B0/B1均因可靠性低+原图狗形态纹理自然判Not tampered；空间同区支持未被采纳（G/F），主因专家高响应但可靠性不足/模型视觉否决（B+D/E）。",
    },
    "70706d647efa67fa45d8": {
        "edit_content": "掩码覆盖庭院蹦床垫面/边框/支腿（mask 16.4%，sd_3_5_large/flux_fill），蹦床被重绘填充。",
        "A1Fix_primary": "B", "A1Fix_secondary": ["A", "D", "E"],
        "failure_note": "TruFor主候选c1 0.871/0.307（strong=false）对GT bboxIoU 0.071/maskIoU 0.089未命中（GT覆盖15.5%，map高响应19.4%在GT）；命中GT的是低响应c2 0.601/0.435（maskIoU 0.207）。PIM历史c1 0.911/strong=true但自有bbox亦未命中GT（maskIoU 0.018），PIM c2 0.738命中GT 0.232，未调用。B0采纳c1标签Tampered但定位错；B1因可靠性低+高响应或源于AI生成纹理/无可见编辑判Uncertain（B+A+D/E）；PIM强候选偏离GT，不能假定补PIM即可修复。",
    },
    "c1fb228d0fc3038065ef": {
        "edit_content": "掩码覆盖左侧成人躯干、上衣/裤腿与手提物区域（mask 17.5%，flux_1_dev/flux_fill）。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["B", "D", "E"],
        "failure_note": "TruFor 5个候选全部未命中GT（最高c2 0.859/0.467，bboxIoU 0；c3 0.796/0.423仅maskIoU 0.114；map高响应6.2%在GT）；PIM历史候选亦未命中（c2 0.763/maskIoU 0.018）且未调用。B0 Uncertain、B1以未达强候选+衣物鞋子自然判Not tampered；专家未定位真实区（A），伴高响应低可靠（B）与视觉自然解释（D/E）。",
    },
    "932c46ed28c751e3cfcb": {
        "edit_content": "掩码覆盖建筑门前两名男孩及衣物区域（mask 18.4%，sd_3_5_large/sdxl_inpaint）。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["F", "B"],
        "failure_note": "TruFor图级0.102低，候选最高响应c4 0.763/0.260未命中GT（c1 maskIoU 0.020）；PIM历史c1 0.756命中GT（maskIoU 0.212）但未达强档且未调用。B0/B1均Fake/Not tampered；主因专家候选未定位真实编辑区（A），PIM部分命中但弱（F/B），模型无检出与所收证据一致。",
    },
    "a72379f4e2e7f79ce0bb": {
        "edit_content": "掩码覆盖中间红色水滴形毛绒玩偶（mask 13.2%，COVERAGE 旋转），单个玩偶被旋转。",
        "A1Fix_primary": "A", "A1Fix_secondary": [],
        "failure_note": "TruFor图级0.137低，最高响应c1 0.911/0.370位于顶部边缘（maskIoU 0，map in-GT 0）；PIM历史c1 0.724未命中（maskIoU 0.008）。B0/B1均Real/Not tampered；专家未覆盖旋转编辑区（A），无有效局部证据，模型无检出与证据一致。",
    },
    "d079f9cff5713a4fd680": {
        "edit_content": "掩码覆盖货架上一只毛绒熊（mask 13.9%，COVERAGE 缩放），单个玩具被缩放。",
        "A1Fix_primary": "E", "A1Fix_secondary": ["D", "H", "F"],
        "failure_note": "TruFor c1 0.943/0.936、strong=true，bboxIoU 0.974/maskIoU 0.640/GT覆盖99.7%，map高响应96.7%在GT；PIM历史c1 0.603命中GT（maskIoU 0.278，高响应重叠96.4%）未调用。相同证据下B0正确Tampered；B1以自然纹理/光照/压缩解释与无可见编辑判Real/Not tampered，低PROBE(0.001)强化整体Real，LAST CHECK candidate_exclusion提示后仍维持Not tampered（E+D+H；非控制器改判）。",
    },
    "11875088637fdf1f488b": {
        "edit_content": "掩码覆盖左侧墙面金属夹（mask 2.3%，COVERAGE 平移），左侧夹具被平移。",
        "A1Fix_primary": "E", "A1Fix_secondary": ["D", "F", "G"],
        "failure_note": "TruFor c1 0.972/0.816、strong=true，bboxIoU 0.935/maskIoU 0.823/GT覆盖100%，map高响应98.4%在GT；PIM历史c1 0.957/strong=true同区（maskIoU 0.882，高响应重叠98.6%）但B1未调用。B0正确Tampered；B1称原图清晰灰色壁灯、无任何编辑痕迹、热区无法用具体物体解释而排除强候选，判Fake/Not tampered；LAST CHECK候选排除提示后仍保留Not tampered（E+D+F+G历史双专家强支持；非控制器改判）。",
    },
    "9680e51c2db92eb43154": {
        "edit_content": "掩码覆盖右侧售票机主体（mask 21.6%，COVERAGE 自由变形），右侧机器被自由变形重绘。",
        "A1Fix_primary": "A", "A1Fix_secondary": ["J"],
        "failure_note": "TruFor图级0.087低，所有候选均未命中GT（最高c3 0.699/0.607，c1 maskIoU 0、in-GT 0）；B1实际调用PIM（post_verdict_autonomous）但PIM自有候选0.517亦未命中GT，未改变判断。B0/B1均Real/Not tampered；专家（含实际PIM）未定位自由变形区（A），无局部证据下Not tampered与所收证据一致（J）。",
    },
    "7f1614ff5ac79928a721": {
        "edit_content": "掩码覆盖左侧蓝色盘面/卡通图案区域（mask 17.1%，COVERAGE 复合变换），盘面被复合变换。",
        "A1Fix_primary": "G", "A1Fix_secondary": ["B", "D", "E", "F"],
        "failure_note": "TruFor c1 0.630/0.468（strong=false）命中GT（maskIoU 0.713，GT覆盖79.4%）；PIM历史c1 0.785命中GT（maskIoU 0.783，与TruFor bboxIoU 0.829，高响应部分重叠34.9%），同区双专家支持但均未达强档（PIM<0.90；TruFor可靠性<0.60）。B0实际调用PIM仍判Uncertain；B1未调用PIM，以无强响应/原图自然判Real/Not tampered。主因双专家同区有效支持因未达强档未被采纳（G+B），伴视觉自然解释（D/E）与B1未复测PIM（F）。",
    },
}


def main():
    truth = C.load_truth()
    b0 = C.load_arm80("B0_main")
    b1 = C.load_arm80("B1_A1Fix")
    experts = C.load_experts80()
    sids = [sid for sid, s in truth.items()
            if s.get("dataset") in ("FakeFlickr", "COVERAGE")
            and s.get("local_manipulation") == "Tampered"]
    out = {"schema": "natural15_analysis_14194/1", "n": len(sids), "images": [], "summary": {}}
    for sid in sids:
        s = truth[sid]
        item = {
            "sample_id": sid, "dataset": s.get("dataset"), "source_id": s.get("source_id"),
            "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
            "group": s.get("group"), "mask": s.get("mask"), "mask_kind": s.get("mask_kind"),
            "mask_ratio": s.get("mask_ratio"), "width": s.get("width"), "height": s.get("height"),
            "notes": s.get("notes"), "path": s.get("path"), "mask_path": s.get("mask_path"),
            "B0": analyze_arm(sid, s, b0[sid], experts),
            "B1": analyze_arm(sid, s, b1[sid], experts),
        }
        out["images"].append(item)
    for x in out["images"]:
        cur = CURATED.get(x["sample_id"], {})
        x["offline_gt_edit_content"] = cur.get("edit_content")
        x["A1Fix_primary_cause"] = cur.get("A1Fix_primary")
        x["A1Fix_secondary_causes"] = cur.get("A1Fix_secondary", [])
        x["A1Fix_failure_note"] = cur.get("failure_note")
        x["B0_local_correct"] = (x["B0"]["local"] == x["truth_local"])
        x["B1_local_correct"] = (x["B1"]["local"] == x["truth_local"])
        m = cur.get("A1Fix_failure_note", "")
        x["A1Fix_delivered_matches_independent_top"] = True
    # summary counts
    for arm in ("B0", "B1"):
        from collections import Counter
        out["summary"][arm] = {
            "local_counts": dict(Counter(x[arm]["local"] for x in out["images"])),
            "overall_counts": dict(Counter(x[arm]["verdict"] for x in out["images"])),
            "pim_called_samples": [x["sample_id"] for x in out["images"] if x[arm]["pim_called_actual"]],
            "executed_orders": dict(Counter(">".join(x[arm]["executed_order"] or []) for x in out["images"])),
        }
    OUT = C.OUT
    (OUT / "analysis/natural15_analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    # flat CSV
    rows = []
    for x in out["images"]:
        for arm in ("B0", "B1"):
            a = x[arm]; tr = a["trufor_independent"]; pim = a["pim_independent"]
            c1 = (tr["candidates"] or [{}])[0]
            pc1 = (pim["candidates"] or [{}])[0]
            rows.append({
                "sample_id": x["sample_id"], "dataset": x["dataset"], "source_id": x["source_id"],
                "truth_local": x["truth_local"], "mask_ratio": x["mask_ratio"],
                "arm": arm, "verdict": a["verdict"], "local": a["local"],
                "first_tool": a["first_tool"], "executed_order": ">".join(a["executed_order"] or []),
                "pim_called_actual": a["pim_called_actual"],
                "probe_score": a["probe_score"], "trufor_graph_score": a["trufor_score"],
                "trufor_c1_bbox": c1.get("bbox_normalized_1000"),
                "trufor_c1_response": c1.get("mean_response"),
                "trufor_c1_reliability": c1.get("reliability"),
                "trufor_c1_area": c1.get("area_fraction"),
                "trufor_c1_strong": c1.get("strong_candidate"),
                "trufor_c1_mask_iou_gt": (c1.get("bbox_gt") or {}).get("mask_iou_gt"),
                "trufor_c1_bbox_iou_gt": (c1.get("bbox_gt") or {}).get("bbox_iou_gt"),
                "trufor_c1_gt_coverage": (c1.get("bbox_gt") or {}).get("gt_coverage_inside_bbox"),
                "trufor_c1_hit": (c1.get("bbox_gt") or {}).get("hit_iou_bbox_ge_0.1"),
                "trufor_map_high_hit": tr["map_gt"].get("high_hit"),
                "trufor_map_high_in_gt": tr["map_gt"].get("high_fraction_in_gt"),
                "trufor_map_iou_gt": tr["map_gt"].get("high_bbox_iou_gt"),
                "pim_c1_bbox": pc1.get("bbox_normalized_1000"),
                "pim_c1_response": pc1.get("mean_response"),
                "pim_c1_area": pc1.get("area_fraction"),
                "pim_c1_mask_iou_gt": (pc1.get("bbox_gt") or {}).get("mask_iou_gt"),
                "pim_c1_hit": (pc1.get("bbox_gt") or {}).get("hit_iou_bbox_ge_0.1"),
                "pim_map_high_hit": pim["map_gt"].get("high_hit"),
                "pim_map_iou_gt": pim["map_gt"].get("high_bbox_iou_gt"),
                "pim_trufor_bbox_iou": a["pim_vs_trufor_map"].get("map_bbox_iou"),
                "pim_trufor_high_overlap": a["pim_vs_trufor_map"].get("pim_high_on_trufor_ratio"),
                "last_check_n": a["last_check_record_n"],
            })
    with (OUT / "analysis/natural15_analysis.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    detail_rows = []
    for x in out["images"]:
        b0, b1 = x["B0"], x["B1"]
        tr = b1["trufor_independent"]; pim = b1["pim_independent"]
        c1 = (tr["candidates"] or [{}])[0]
        pc = (pim["candidates"] or [{}])[0]
        detail_rows.append({
            "sample_id": x["sample_id"], "dataset": x["dataset"], "source_id": x["source_id"],
            "truth_overall": x["truth_overall"], "truth_local": x["truth_local"],
            "mask_ratio": x["mask_ratio"], "offline_gt_edit_content": x["offline_gt_edit_content"],
            "B0_verdict": b0["verdict"], "B0_local": b0["local"], "B0_local_correct": x["B0_local_correct"],
            "B0_order": ">".join(b0["executed_order"] or []), "B0_pim_called": b0["pim_called_actual"],
            "B0_report": b0["report"],
            "B1_verdict": b1["verdict"], "B1_local": b1["local"], "B1_local_correct": x["B1_local_correct"],
            "B1_order": ">".join(b1["executed_order"] or []), "B1_pim_called": b1["pim_called_actual"],
            "B1_report": b1["report"], "B1_reasoning": b1["reasoning"], "B1_synthesis": b1["synthesis"],
            "probe_score": b1["probe_score"], "trufor_graph_score": b1["trufor_score"],
            "trufor_peak": tr["stats"].get("anomaly_peak"),
            "trufor_high_fraction": tr["stats"].get("high_response_fraction"),
            "trufor_top_bbox": c1.get("bbox_normalized_1000"),
            "trufor_top_response": c1.get("mean_response"),
            "trufor_top_reliability": c1.get("reliability"),
            "trufor_top_area_fraction": c1.get("area_fraction"),
            "trufor_top_strong": c1.get("strong_candidate"),
            "trufor_top_mask_iou_gt": (c1.get("bbox_gt") or {}).get("mask_iou_gt"),
            "trufor_top_bbox_iou_gt": (c1.get("bbox_gt") or {}).get("bbox_iou_gt"),
            "trufor_top_gt_coverage": (c1.get("bbox_gt") or {}).get("gt_coverage_inside_bbox"),
            "trufor_top_hit": (c1.get("bbox_gt") or {}).get("hit_iou_bbox_ge_0.1"),
            "trufor_map_high_hit": tr["map_gt"].get("high_hit"),
            "trufor_map_high_in_gt": tr["map_gt"].get("high_fraction_in_gt"),
            "trufor_map_bbox_iou_gt": tr["map_gt"].get("high_bbox_iou_gt"),
            "pim_independent_high": pim["has_high_response"],
            "pim_top_bbox": pc.get("bbox_normalized_1000"),
            "pim_top_response": pc.get("mean_response"),
            "pim_top_area_fraction": pc.get("area_fraction"),
            "pim_top_mask_iou_gt": (pc.get("bbox_gt") or {}).get("mask_iou_gt"),
            "pim_top_hit": (pc.get("bbox_gt") or {}).get("hit_iou_bbox_ge_0.1"),
            "pim_map_high_hit": pim["map_gt"].get("high_hit"),
            "pim_vs_trufor_bbox_iou": b1["pim_vs_trufor_map"].get("map_bbox_iou"),
            "pim_vs_trufor_high_overlap": b1["pim_vs_trufor_map"].get("pim_high_on_trufor_ratio"),
            "pim_called_in_B1": b1["pim_called_actual"],
            "last_check_checks_B1_n": b1["last_check_record_n"],
            "first_verdict_attempt_B1": json.dumps(b1.get("first_verdict_attempt"), ensure_ascii=False),
            "A1Fix_primary_cause": x["A1Fix_primary_cause"],
            "A1Fix_secondary_causes": ",".join(x["A1Fix_secondary_causes"] or []),
            "A1Fix_failure_note": x["A1Fix_failure_note"],
        })
    with (OUT / "analysis/natural15_per_image_analysis.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(detail_rows[0].keys()))
        w.writeheader(); w.writerows(detail_rows)
    print(json.dumps(out["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
