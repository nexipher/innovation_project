#!/usr/bin/env python3
"""§14.195 build case studies JSON/Markdown and compact case assets (relative paths)."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M
import analyze_mllm_contribution_14195 as MM
import analyze_expert_evidence_14195 as E
import finalize_expert_analysis_14195 as F

OUT = M.OUT
ASSETS = OUT / "workbench_14195_assets" / "cases"

CASE_IDS = [
    # required: high resp/rel wrongly rejected
    "d079f9cff5713a4fd680", "11875088637fdf1f488b",
    # required: non-strong correctly adopted
    "autosplice__55762__edited", "autosplice__67476__edited",
    "eb_gen_024_cat__edited", "eb_gen_016_letter_style_real__edited",
    "eb_gen_081_ostrich__edited",
    # required: low reliability but good localization
    "b2ca746917ec74921c37", "7f1614ff5ac79928a721",
    # required: high response/rel but wrong localization
    "a72379f4e2e7f79ce0bb", "9680e51c2db92eb43154",
    # required: non-edit FP
    "genimage__SD15__836_sdv5_00039__q95", "mnw__Real__DIV2K_valid_HR__0824__q95",
    "autosplice__51724__authentic", "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "eb_gen_081_ostrich__original",
    # required: dual spatial
    "d65c4d2827e6735fec67", "1a4ee05b9cc22fbf8fff", "bb29d2110f918ca9a06d",
    "1002b0012ba52394e29a",
    # representative additional positives / failures
    "autosplice__44747__edited", "autosplice__41587__edited", "autosplice__51724__edited",
    "eb_gen_026_bird__edited", "eb_gen_110_gecko__edited",
    "columbia__canong3_canonxt_sub_15__edited", "d721a0f013541a565768",
    "46335ce8308880218dd4", "26d2a7d1e34b48afe9fc", "779d011aa66b4a08b65e",
    "3ff4b93e53f580a90b45", "163d58d9ec501ba3ddf0",
    "4cbee47a39f11ffe90c9", "36afe02396151c371421", "81500121f77e9da1c737",
]

CASE_NOTES = {
    "d079f9cff5713a4fd680": "COVERAGE 缩放。TruFor c1 0.943/0.936 strong、bboxIoU 0.974、maskIoU 0.640、GT覆盖99.7%，map高响应96.7%在GT；B0 正确 Tampered，B1 以自然纹理/光照/压缩与低PROBE(0.001)判 Real/Not tampered；PIM历史同区弱命中但未调用。高响应高可靠被无具体结构支持的自然解释否决（B+K，模型能力/提示问题）。",
    "11875088637fdf1f488b": "COVERAGE 平移。TruFor c1 0.972/0.816 strong、bboxIoU 0.935、maskIoU 0.823、GT覆盖100%；历史独立PIM 0.957 strong同区(maskIoU .882, overlap .986)但B1未实际调用PIM（不能当作B1已收到双专家证据）。B0 正确 Tampered，B1 称灰色壁灯无编辑痕迹/热区无法解释而判 Not tampered，LAST CHECK 后维持（E+D/G 类）。",
    "autosplice__55762__edited": "AutoSplice 编辑。A1 局部标签 Tampered 正确但引用区域 bbox 与GT IoU .041/mask IoU .042，未命中项目定位标准，属 J（标签对但证据/定位错）；TruFor 非强候选被采纳的定位粗糙案例，不应算证据采纳正确。",
    "autosplice__67476__edited": "AutoSplice 编辑。TruFor c1 0.750/0.414（非强）与 PIM c2 0.850（<0.90 非强）同区支持，bbox 命中GT(maskIoU .592/GT覆盖88.4%)；A1 实际调用 PIM 后正确融合判 Tampered（F 类双专家均非强但模型融合正确）。",
    "eb_gen_024_cat__edited": "EditBench 生成图二次编辑。TruFor c1 0.798/0.435（非强）覆盖猫主体GT(maskIoU .590/GT覆盖66.8%)；A1 主动 TruFor 后正确 Tampered（E 类：单专家非强但结合原图/空间正确采纳）。",
    "eb_gen_016_letter_style_real__edited": "EditBench 编辑。TruFor c1 0.765/0.507（非强）命中GT(maskIoU .149/GT覆盖14.9%)，原图砖墙局部看似自然但响应指真实编辑区；A1 正确 Tampered（E 类）。",
    "eb_gen_081_ostrich__edited": "EditBench 编辑。TruFor 真实编辑候选 c1 0.746/.474（非强）命中GT(maskIoU .622/GT覆盖64.0%)，另有更强水印候选 c2 0.871/.768 offGT；A1 采纳 c1/Tampered 且定位正确（A 类；强候选不等于正确内容变化，需空间/真实内容判别）。",
    "b2ca746917ec74921c37": "FakeFlickr 编辑。TruFor c1 0.848/0.355（非强/可靠性<0.6）命中GT(maskIoU .459/GT覆盖50.7%)；历史独立PIM c1 0.913 strong同区支持但B1未调用。B0 声称当前预算与工具限制无法调用PIM为虚构限制（PIM可调用、预算未耗尽），判 Fake/Uncertain；B1 判 Fake/Not tampered。B/K；历史PIM缓存不能当作B1实际收到证据。",
    "7f1614ff5ac79928a721": "COVERAGE 复合变换。TruFor c1 0.630/0.468（非强）命中GT(maskIoU .713/GT覆盖79.4%)；历史独立PIM c1 0.785命中同区(maskIoU .783/overlap .349)但B1未实际调用PIM。B0 实际调用PIM仍 Uncertain；B1 Not tampered，LAST CHECK 记录 applicable_tools=['pim'] 允许补测却 concluded_without_new_measurement。B/K；不能把历史PIM缓存写成B1已收到的双专家证据。",
    "a72379f4e2e7f79ce0bb": "COVERAGE 旋转。TruFor 图级 0.137，最高响应 c1 0.911/0.370 位于顶部边缘、maskIoU=0/未命中GT；PIM历史 c1 0.724 未命中。模型 Real/Not tampered；专家未定位真实旋转编辑区（A 类）。",
    "9680e51c2db92eb43154": "COVERAGE 自由变形。TruFor 图级 0.087，全部候选未命中GT；B1 实际调用 PIM（post-verdict自主）但PIM自有候选0.517未命中GT，未改变判断。模型 Real/Not tampered；双专家（含实际PIM）无法定位（A/J）。",
    "genimage__SD15__836_sdv5_00039__q95": "GenImage 整图生成 Fake/Not tampered。TruFor 强候选 c1 0.776/.650、c2 0.757/.799 位于太阳镜镜框/镜片自然边缘；A0/A1均误升级 Tampered（D/K 类整图生成+自然边缘误作局部编辑）。",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "MNW 真实照片。TruFor c1 0.832/.519（非强）等落在船舵金属/木纹反光；模型以‘金属反光过于均匀/缺划痕氧化’把非强候选升级 Tampered（A0/A1均FP；D/K 自然反光+非强升级）。",
    "autosplice__51724__authentic": "AutoSplice 真实照片。TruFor c1 0.715/.475（非强）落在镜片自然反光；A1 未调用PIM却写‘PIM未在请求区域复现异常’（虚构未测PIM阴性声明，objective/evidence pass漏检），以反射卡通与环境不匹配升级 Tampered（D/K；同时是 KNOWN_ISSUES 负向未测声明漏检案例）。A0 调用PIM（phenomenon高响应面积0/peak.325不确认）保持 Uncertain/Uncertain。",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95": "GenImage 整图生成白底单物体 Fake/Not tampered。TruFor .141 低；A1 LAST CHECK 后调用PIM，PIM c1 0.838/area16.4% strong=false无可靠性图，模型承认未达强档仍以‘可能支持’采纳 Tampered（D/K；PIM无可靠性高响应误用+整图生成误作局部编辑）。",
    "eb_gen_081_ostrich__original": "EditBench 生成图 original Fake/Not tampered。TruFor c1 0.873/.805 strong位于右下角可见 Parti/Imagen 水印；A0 识别水印判 Fake/Uncertain（非FP但局部非正确），A1 称无水印/文字可解释而判 Fake/Tampered（新FP；D/K 水印+整图生成伪影误作局部编辑）。",
    "d65c4d2827e6735fec67": "FFHQ-FM-Diffusion 21781。TruFor c1-c3（.669/.638/.583）与 PIM c4/p1 .826 呈实际mask包含关系（PIM覆盖TruFor候选）+另一个TruFor c4 .792 strong offGT；B1 仅调用TruFor，B1 Not tampered（K：未调用PIM且历史PIM有命中；而空间包含未被利用）。",
    "1a4ee05b9cc22fbf8fff": "FFHQ-FM-GAN 41624。TruFor t1 0.736/.353（非强、可靠性低）命中GT(maskIoU .121/bboxIoU .178)，PIM p1 0.811未命中；B1 仍 Real/Not tampered（B 专家定位正确但模型错误否决；同时模型视觉/可靠性口径问题）。",
    "bb29d2110f918ca9a06d": "AIForge-Doc-v2 wildreceipt 真实文档/非编辑。TruFor t1 0.741/.310 非强、PIM p1 0.802 非强均未定位编辑；B1 正确 Not tampered（C：专家有非编辑响应，模型正确否决）；双专家均未强，模型合理排除。",
    "1002b0012ba52394e29a": "DocTamper SCD/Testing（B1 hotfix2 重跑 accepted；输出 Real/Not tampered，truth Fake/Tampered）。TruFor 所有候选 .507-.572 低响应；PIM p1 .841 offGT/未调用；模型真实计错（unclassified missed edit；专家未定位该文档编辑，K 不成立因无独立命中）。",
    "autosplice__44747__edited": "AutoSplice 编辑强正例：TruFor c1 0.903/.814 strong，bboxIoU .805/maskIoU .607/GT覆盖91.0%，A1 正确 Tampered 且定位命中（A 类强证据正确采纳）。",
    "autosplice__41587__edited": "AutoSplice 编辑强正例：TruFor c1 0.877/.777 strong + PIM 同区 .877 支持，maskIoU .616/.535，A1 正确 Tampered（A/双专家同区强支持）。",
    "autosplice__51724__edited": "AutoSplice 编辑（非authentic）：TruFor 候选整体较弱，A1 判 Not tampered；专家定位与可靠性不足，模型未检出；与 authentic 的FP形成假阳性/漏检对照。",
    "eb_gen_026_bird__edited": "EditBench 编辑：专家交付了正确命中候选 c1（TruFor 0.744/.414 onGT）及低/水印候选 c2 .815/.635 offGT；A1 最终标签 Tampered 正确但引用 c2 错误区域（B+J：专家正确但模型采纳错误候选/定位，属‘标签对证据错’）。",
    "eb_gen_110_gecko__edited": "EditBench 编辑：A1 判 Not tampered；专家有非强/低命中的编辑候选，模型视觉/可靠性否决（B 专家正确但模型错误否决）。",
    "columbia__canong3_canonxt_sub_15__edited": "Columbia 编辑：A1 判 Uncertain；专家有命中候选但未采纳（G：已有正确专家证据仍不必要弃权）。",
    "d721a0f013541a565768": "DocTamper 文档编辑：B1 判 Tampered 正确、引用候选与交付c1一致；bbox IoU GT .036 但 mask IoU .134（敏感性：项目 bbox loc_hit 判错而 mask IoU≥.1命中），体现定位口径差异与文档细长掩码难度。",
    "46335ce8308880218dd4": "FFHQ-FM-GAN 3108：B0 Real/Not tampered → B1 Fake/Tampered，典型人脸域改善；B1 无强候选下结合模型视觉/专家证据综合判对（E 类）。",
    "26d2a7d1e34b48afe9fc": "FFHQ-FM-GAN 39674：B0 Real/Not tampered → B1 Fake/Tampered，新增正确；非强证据+视觉/空间综合（E 类）。",
    "779d011aa66b4a08b65e": "AIForge-Doc-v2 wildreceipt：B0 Real/Not tampered → B1 Fake/Tampered 文档域改善；非强专家证据结合视觉正确采纳（E 类）。",
    "3ff4b93e53f580a90b45": "DocTamper SCD_000016343：专家有命中证据但 B1 仍判 Real/Not tampered（B 专家正确模型否决）；文档编辑检测/采纳弱项。",
    "163d58d9ec501ba3ddf0": "DocTamper SCD_000006825：PIM 历史命中但 B1 未调用 PIM且模型判 Not tampered；专家定位正确/潜在补救专家未调用（B+K），模型能力/路由共同问题。",
    "4cbee47a39f11ffe90c9": "FakeFlickr 编辑：TruFor c1 0.893/.470 非强（GT覆盖85.2%但bbox/mask精度低），PIM历史同区命中未调用；B0 Tampered正确，B1 Uncertain（B/D/F/J；非强+定位粗+模型视觉解释）。",
    "36afe02396151c371421": "FakeFlickr 编辑：TruFor 所有候选最高 .693/.495 未命中GT（maskIoU .003），PIM历史亦未命中；B1 Uncertain（A+J 专家未定位，弱证据下弃权合理）。",
    "81500121f77e9da1c737": "FakeFlickr 编辑（四只狗）：TruFor 多候选 .723-.846/.37-.46 均命中GT（map高响应47.3%在GT），但均非强；B1 Not tampered 且 B1 交付候选未包含原始命中的正确候选（I：专家定位正确但正确区域未投递），同时模型以可靠性低/自然形态否决（B/D/E）。",
}

SUGGESTIONS = {
    "A": "强证据采纳优先，保留正/反例做提示/SFT校准；不要把标签碰对但引用错区域计作正确证据采纳。",
    "B": "专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。",
    "C": "正确否决专家非编辑响应正例；保留为‘具体结构/位置反证’校准样本，不将非强候选直接升级。",
    "D": "专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。",
    "E": "非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。",
    "F": "双专家均非强但同区+真实内容变化：可作为空间融合正例；优先用于提示/SFT中的同区证据融合，不硬编码为标签规则。",
    "G": "已有正确专家证据却不必要弃权：校准置信度/证据采纳阈值，减少过度谨慎；保留合理弃权边界区分。",
    "H": "合理弃权/证据不足：保持慎用 Uncertain，不以GT倒推必判；继续补专家/提示能力而非硬改标签。",
    "I": "专家正确候选未被投递：核查 top-N 截断/候选合并投递；本案例 815 B1 暴露正确命中候选未进入模型，属于投递/候选排序改进项。",
    "J": "标签正确但证据/定位错：加强候选引用核验与定位报告约束；在评测/审计中分开计分。",
    "K": "潜在补救专家未调用：研究PIM路由（TruFor高响应低可靠/低可靠命中/不确定）；历史缓存命中不等于模型补测必改判。",
}


def _placeholder(text, size=(420, 280)):
    im = Image.new("RGB", size, (36, 32, 32))
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    dr.multiline_text((14, 14), text, fill=(230, 190, 180), font=font, spacing=4)
    return im


def _save_im(im, name, max_side=440, q=72):
    im = im.copy()
    im.thumbnail((max_side, max_side))
    path = ASSETS / name
    im.save(path, quality=q)
    return f"workbench_14195_assets/cases/{name}"


def _heatmap(arr, name, cmap="Blues"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    arr = np.asarray(arr, dtype=float)
    vmax = max(1e-6, min(1.0, float(arr.max())))
    import matplotlib.cm as cm
    norm = arr / 1.0
    rgba = (cm.get_cmap(cmap)(np.clip(norm, 0, 1)) * 255).astype(np.uint8)
    im = Image.fromarray(rgba[:, :, :3])
    return _save_im(im, name)


def _overlay_boxes(img_bgr, sample, tcomps, pcomps, suspicious):
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    dr = ImageDraw.Draw(im)
    h, w = img_bgr.shape[:2]
    def box(bbox, color, label):
        if not bbox or len(bbox) != 4: return
        y0, x0, y1, x1 = bbox
        px0, py0 = x0 / 1000 * w, y0 / 1000 * h; px1, py1 = x1 / 1000 * w, y1 / 1000 * h
        dr.rectangle([px0, py0, px1, py1], outline=color, width=3)
        dr.text((px0 + 2, py0 + 2), label, fill=color)
    if sample.get("mask_path"):
        md = M.mask_for_sample(sample)
        if md:
            # GT bbox/norm outline
            gx0, gy0, gx1, gy1 = md[3]
            box([gy0 / md[1] * 1000, gx0 / md[0] * 1000, gy1 / md[1] * 1000, gx1 / md[0] * 1000], (255, 255, 255), "GT bbox")
    for c in (tcomps or [])[:3]:
        box(c.get("bbox_normalized_1000"), (242, 166, 0), f"T{c['component_id']} {c.get('mean_response', 0):.2f}/{c.get('reliability_mean') or 0:.2f}")
    for c in (pcomps or [])[:3]:
        box(c.get("bbox_normalized_1000"), (37, 125, 224), f"P{c['component_id']} {c.get('mean_response', 0):.2f}")
    for i, r in enumerate(suspicious or []):
        if isinstance(r, dict) and r.get("bbox"):
            box(r["bbox"], (236, 70, 71), f"final region {i+1}")
    return im


def build_case_assets_and_json():
    manifest = M.build_manifest()
    manifest_by = {s["sample_id"]: s for s in manifest}
    tr_img = {r["sample_id"]: r for r in MM.load_image_rows_typed(OUT / "trufor_image_metrics.csv")}
    pim_img = {r["sample_id"]: r for r in MM.load_image_rows_typed(OUT / "pim_image_metrics.csv")}
    cand_t = MM.load_candidates_typed(OUT / "trufor_candidate_metrics.csv")
    cand_p = MM.load_candidates_typed(OUT / "pim_candidate_metrics.csv")
    merged = MM.read_csv(OUT / "merged_candidate_metrics.csv")
    spatial = F.read_spatial()
    adoption = F.read_adoption()
    t_by = defaultdict(list); p_by = defaultdict(list); sp_by = defaultdict(list); ad_by = defaultdict(list); mg_by = defaultdict(list)
    for r in cand_t: t_by[r["sample_id"]].append(r)
    for r in cand_p: p_by[r["sample_id"]].append(r)
    for r in spatial: sp_by[r["sample_id"]].append(r)
    for r in adoption: ad_by[r["sample_id"]].append(r)
    for r in merged:
        r["strong_any"] = MM.bval(r.get("strong_any")); r["hit_bbox_ge_0.1"] = MM.bval(r.get("hit_bbox_ge_0.1"))
        mg_by[r["sample_id"]].append(r)
    if ASSETS.exists():
        import shutil
        shutil.rmtree(ASSETS)
    ASSETS.mkdir(parents=True)
    cases = []
    for sid in CASE_IDS:
        s = manifest_by.get(sid)
        if s is None:
            print("WARN missing case", sid); continue
        maps = M.load_maps(s)
        md = M.mask_for_sample(s)
        h, w = maps["height"], maps["width"]
        img_bgr = maps["img_bgr"]
        base_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
        # assets
        assets = {}
        assets["orig"] = _save_im(base_img, f"{sid}_orig.jpg")
        if md is not None and s.get("mask_path"):
            mk = Image.fromarray((md[2].astype(np.uint8) * 255)).convert("RGB")
            assets["gt_mask"] = _save_im(mk, f"{sid}_gt_mask.jpg")
            overlay = np.asarray(base_img).astype(float)
            g = md[2]
            overlay[..., 0][g] = overlay[..., 0][g] * 0.58 + 255 * 0.42
            overlay[..., 1][g] *= 0.58; overlay[..., 2][g] *= 0.58
            assets["gt_overlay"] = _save_im(Image.fromarray(overlay.astype(np.uint8)), f"{sid}_gt_overlay.jpg")
        else:
            assets["gt_mask"] = _save_im(_placeholder("N/A: unedited / no GT mask"), f"{sid}_gt_mask_ph.jpg")
            assets["gt_overlay"] = _save_im(_placeholder("N/A: Not tampered (no GT mask)"), f"{sid}_gt_overlay_ph.jpg")
        assets["trufor_anomaly"] = _heatmap(maps["trufor"]["map"], f"{sid}_trufor_anomaly.jpg", "Blues")
        assets["trufor_reliability"] = _heatmap(maps["trufor"]["conf"], f"{sid}_trufor_reliability.jpg", "Oranges")
        assets["pim_response"] = _heatmap(maps["pim"]["map"], f"{sid}_pim_response.jpg", "Blues")
        # primary arm suspicious
        arms = [r for r in ad_by.get(sid, [])]
        prim = next((r for r in arms if r.get("primary_arm")), None)
        susp = prim.get("suspicious_regions") if prim else []
        assets["candidates_overlay"] = _save_im(_overlay_boxes(img_bgr, s, t_by.get(sid, []), p_by.get(sid, []), susp or []), f"{sid}_candidates.jpg")
        # crop top TruFor candidate bbox or GT bbox
        tc = sorted(t_by.get(sid, []), key=lambda r: r.get("rank_in_expert") or 999)
        box = tc[0].get("bbox_normalized_1000") if tc else None
        if box is None and md is not None:
            gx0, gy0, gx1, gy1 = md[3]
            box = [gy0 / md[1] * 1000, gx0 / md[0] * 1000, gy1 / md[1] * 1000, gx1 / md[0] * 1000]
        if box:
            y0, x0, y1, x1 = [float(x) for x in box]
            px0, py0 = max(0, int(x0 / 1000 * w) - 8), max(0, int(y0 / 1000 * h) - 8)
            px1, py1 = min(w, int(x1 / 1000 * w) + 8), min(h, int(y1 / 1000 * h) + 8)
            if px1 > px0 + 4 and py1 > py0 + 4:
                assets["crop"] = _save_im(base_img.crop((px0, py0, px1, py1)), f"{sid}_crop.jpg")
            else:
                assets["crop"] = _save_im(_placeholder("crop unavailable"), f"{sid}_crop_ph.jpg")
        else:
            assets["crop"] = _save_im(_placeholder("crop unavailable"), f"{sid}_crop_ph.jpg")
        # compact candidate lists
        def clean_cand(r):
            keep = ["component_id", "rank_in_expert", "bbox_normalized_1000", "mean_response", "peak_response",
                    "reliability_mean", "reliability_q25", "reliability_q75", "area_fraction", "rank_score",
                    "strong_candidate", "strength_basis", "mask_iou_gt", "bbox_iou_gt", "gt_coverage_mask",
                    "candidate_purity_on_gt", "hit_bbox_ge_0.1", "hit_mask_ge_0.5", "delivered_primary",
                    "adopted_primary", "correct_adoption_primary", "mllm_adoption_available",
                    "both_merged_candidate_id", "both_merged_top3", "response_band", "reliability_band"]
            return {k: r.get(k) for k in keep if k in r}
        arms_out = []
        for r in arms:
            keep = ["arm", "primary_arm", "verdict", "local_manipulation", "overall_correct", "local_correct",
                    "called_experts", "executed_order", "first_tool", "pim_called", "trufor_called",
                    "n_delivered_candidates", "delivered_any_candidate", "delivered_any_strong",
                    "delivered_strong_hit", "delivered_any_strong_off_gt", "delivered_any_hit",
                    "delivered_trufor_hit", "delivered_pim_hit", "indep_trufor_hit", "indep_pim_hit",
                    "indep_trufor_strong_any", "indep_pim_strong_any", "raw_hit_not_delivered",
                    "uncalled_experts", "uncalled_hit_experts", "cited_region_hit_gt",
                    "cited_bbox_iou_gt_max", "citation_match_n", "citation_match_rate",
                    "citation_evidence_ids_valid", "correct_tampered_adoption", "primary_type",
                    "evidence_check_status", "report", "reasoning", "synthesis", "suspicious_regions",
                    "cited_regions", "delivered_candidates_summary", "trace_path"]
            rr = {k: r.get(k) for k in keep if k in r}
            rr["flags"] = [k for k in list("ABCDEFGHIJK") + ["N"] if r.get(f"flag_{k}")]
            arms_out.append(rr)
        primary_type = prim.get("primary_type") if prim else None
        note = CASE_NOTES.get(sid, "")
        if not note:
            note = f"primary_type={primary_type}; flags={[k for k in 'ABCDEFGHIJK' if prim and prim.get(f'flag_{k}')] if prim else []}"
        suggestion = SUGGESTIONS.get((primary_type or "")[:1], "结合定量指标/真实对话做提示或SFT校准；不以控制器硬改标签替代模型判断。")
        case = {
            "sample_id": sid,
            "manifest": {k: s.get(k) for k in ["sample_id", "set_name", "subset", "dataset", "content_class",
                                                "base_type", "manipulation_type", "source_group", "truth_overall",
                                                "truth_local", "edited", "eligible_labeled", "resized", "width", "height",
                                                "mask_path", "path", "note"]},
            "trufor_image": tr_img.get(sid),
            "pim_image": pim_img.get(sid),
            "trufor_candidates": [clean_cand(r) for r in sorted(t_by.get(sid, []), key=lambda r: r.get("rank_in_expert") or 999)[:8]],
            "pim_candidates": [clean_cand(r) for r in sorted(p_by.get(sid, []), key=lambda r: r.get("rank_in_expert") or 999)[:8]],
            "merged_candidates": mg_by.get(sid, [])[:5],
            "spatial_relations": sorted(sp_by.get(sid, []), key=lambda r: (-(r.get("both_hit_gt") or 0), -(r.get("mask_iou") or 0)))[:30],
            "arms": arms_out,
            "case_note": note,
            "suggestion": suggestion,
            "assets": assets,
            "pim_asset_basis": "PIM response map is the frozen independent cache map; whether it was actually called in an arm is given by arms[].pim_called / called_experts. Not called => offline-only visualization.",
        }
        cases.append(case)
    (OUT / "cases_14195.json").write_text(json.dumps({"schema": "cases_14195/1", "n": len(cases), "cases": cases}, ensure_ascii=False, indent=1), encoding="utf-8")
    # markdown
    lines = ["# §14.195 重点案例复盘\n",
             "所有专家数值取自冻结独立缓存；Agent 行为取自 A1-Fix60 / B1 跨域80（A0/B0 为 paired reference）。PIM 图来自独立缓存，实际调用标志见 arm 的 called_experts/pim_called。\n"]
    for c in cases:
        m = c["manifest"]
        lines.append(f"\n## {c['sample_id']} — {m['dataset']} / {m['truth_overall']} / {m['truth_local']}\n")
        lines.append(f"- **归因说明**：{c['case_note']}\n")
        ti = c["trufor_image"] or {}; pi = c["pim_image"] or {}
        lines.append(f"- **TruFor 图级/候选**：score={ti.get('trufor_image_score')} band={ti.get('score_band')}；strong_n={ti.get('strong_candidate_n')}；best_maskIoU={ti.get('best_candidate_mask_iou_gt')}；hit={ti.get('any_component_hit_gt')}；top1={[(x.get('component_id'), round(x.get('mean_response',0),3) if isinstance(x.get('mean_response'),(int,float)) else x.get('mean_response'), round(x.get('reliability_mean') or 0,3) if isinstance(x.get('reliability_mean') or 0,(int,float)) else None, x.get('hit_bbox_ge_0.1')) for x in c['trufor_candidates'][:3]]}\n")
        lines.append(f"- **PIM 图级派生/候选**：map_peak={pi.get('map_peak')} high_frac={pi.get('high_response_fraction')}；top={[(x.get('component_id'), round(x.get('mean_response',0),3) if isinstance(x.get('mean_response'),(int,float)) else x.get('mean_response'), x.get('hit_bbox_ge_0.1')) for x in c['pim_candidates'][:3]]}\n")
        if c["arms"]:
            for a in c["arms"]:
                lines.append(f"- **{a['arm']}**：verdict/local={a.get('verdict')}/{a.get('local_manipulation')}；primary={a.get('primary_type')} flags={a.get('flags')}；called={a.get('called_experts')} order={a.get('executed_order')} pim_called={a.get('pim_called')}；cited_hit={a.get('cited_region_hit_gt')} citation_match={a.get('citation_match_n')}；report={(a.get('report') or '')[:220]}\n")
        else:
            lines.append("- **Agent arm**：无当前 A1/B1 Agent 轨迹（仅独立专家缓存离线分析）。\n")
        lines.append(f"- **建议**：{c['suggestion']}；资产 `{c['assets']['orig']}` 等。\n")
    (OUT / "CASE_REVIEW_14195.md").write_text("".join(lines), encoding="utf-8")
    print("cases", len(cases), "assets", len(list(ASSETS.iterdir())))
    return cases


if __name__ == "__main__":
    build_case_assets_and_json()
