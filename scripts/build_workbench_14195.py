#!/usr/bin/env python3
"""§14.195 standalone offline HTML workbench (relative paths, no CDN)."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M
import analyze_mllm_contribution_14195 as MM
import finalize_expert_analysis_14195 as F

OUT = M.OUT
ASSETS = OUT / "workbench_14195_assets"
DATA_DIR = ASSETS / "data"


def read_csv(path):
    if not path.exists(): return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def compact_case(c):
    # keep full case structure for cards; assets are relative
    return c


def build_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    manifest = M.build_manifest()
    manifest_pub = M.sample_manifest_public(manifest)
    full_by = {s["sample_id"]: s for s in manifest}
    tr_img = MM.load_image_rows_typed(OUT / "trufor_image_metrics.csv")
    pim_img = MM.load_image_rows_typed(OUT / "pim_image_metrics.csv")
    tr_by = {r["sample_id"]: r for r in tr_img}
    pim_by = {r["sample_id"]: r for r in pim_img}
    cand_t = MM.load_candidates_typed(OUT / "trufor_candidate_metrics.csv")
    cand_p = MM.load_candidates_typed(OUT / "pim_candidate_metrics.csv")
    adoption = F.read_adoption()
    # primary adoption map
    prim_map = {}
    for r in adoption:
        if r["arm"] == "orig60_A1Fix" and r["set_name"] == "orig60" and r.get("eligible_labeled"):
            prim_map[r["sample_id"]] = r
        elif r["arm"] == "cross80_B1_A1Fix" and r["set_name"] == "cross80" and r.get("in_cross80_primary") and r.get("eligible_labeled"):
            prim_map[r["sample_id"]] = r
    samples = []
    for s in manifest_pub:
        sid = s["sample_id"]
        tr = tr_by.get(sid, {}); pi = pim_by.get(sid, {}); ad = prim_map.get(sid, {})
        samples.append({
            "sample_id": sid, "set_name": s["set_name"], "subset": s["subset"], "dataset": s["dataset"],
            "content_class": s["content_class"], "base_type": s["base_type"],
            "manipulation_type": s["manipulation_type"], "truth_overall": s["truth_overall"],
            "truth_local": s["truth_local"], "edited": s["edited"], "eligible_labeled": s["eligible_labeled"],
            "resized": s.get("resized"), "width": s.get("width"), "height": s.get("height"),
            "trufor_score": tr.get("trufor_image_score"), "trufor_score_band": tr.get("score_band"),
            "trufor_strong_n": tr.get("strong_candidate_n"), "trufor_hit": tr.get("any_component_hit_gt"),
            "trufor_best_mask_iou": tr.get("best_candidate_mask_iou_gt"),
            "pim_map_peak": pi.get("map_peak"), "pim_high_fraction": pi.get("high_response_fraction"),
            "pim_strong_n": pi.get("strong_candidate_n"), "pim_hit": pi.get("any_component_hit_gt"),
            "pim_best_mask_iou": pi.get("best_candidate_mask_iou_gt"),
            "primary_arm": ad.get("arm"), "verdict": ad.get("verdict"), "local": ad.get("local_manipulation"),
            "local_correct": ad.get("local_correct"), "overall_correct": ad.get("overall_correct"),
            "primary_type": ad.get("primary_type"),
            "flags": [k for k in list("ABCDEFGHIJK") + ["N"] if ad.get(f"flag_{k}")],
            "called_experts": ad.get("called_experts"), "executed_order": ad.get("executed_order"),
            "pim_called": ad.get("pim_called"), "delivered_any_strong": ad.get("delivered_any_strong"),
            "delivered_any_hit": ad.get("delivered_any_hit"), "cited_region_hit_gt": ad.get("cited_region_hit_gt"),
            "correct_tampered_adoption": ad.get("correct_tampered_adoption"),
        })
    cand_rows = []
    for r in cand_t + cand_p:
        def _round(v, d=4):
            return round(v, d) if isinstance(v, (int, float)) else v
        cand_rows.append({
            "sample_id": r["sample_id"], "dataset": r.get("dataset"), "content_class": r.get("content_class"),
            "truth_local": r.get("truth_local"),
            "expert": r.get("expert"), "component_id": r.get("component_id"),
            "response_band": r.get("response_band"), "reliability_band": r.get("reliability_band"),
            "mean_response": _round(r.get("mean_response")), "reliability_mean": _round(r.get("reliability_mean")),
            "strong_candidate": bool(r.get("strong_candidate")), "hit_bbox_ge_0.1": bool(r.get("hit_bbox_ge_0.1")),
            "mask_iou_gt": _round(r.get("mask_iou_gt")), "top1": r.get("rank_in_expert") == 1,
            "highest_response": bool(r.get("is_highest_response_component")),
            "delivered_primary": bool(r.get("delivered_primary")), "adopted_primary": bool(r.get("adopted_primary")),
            "correct_adoption_primary": bool(r.get("correct_adoption_primary")),
            "mllm_adoption_available": bool(r.get("mllm_adoption_available")),
            "primary_arm": r.get("primary_arm") or "",
        })
    matrix = read_csv(OUT / "trufor_response_reliability_matrix.csv")
    for r in matrix:
        for k in ["n_images", "n_candidates", "n_edited_images", "n_unedited_images", "n_candidates_edited",
                  "n_candidates_unedited", "candidate_hit_k", "candidate_hit_n", "mllm_available_candidates",
                  "mllm_adopted_k", "mllm_correct_adoption_k"]:
            if k in r: r[k] = MM.fval(r.get(k))
        for k in ["candidate_hit_rate_edited", "mean_mask_iou_gt", "mean_gt_coverage", "mean_candidate_purity",
                  "unedited_candidate_fraction", "unedited_image_false_response_rate", "mllm_adoption_rate",
                  "mllm_correct_adoption_rate"]:
            if k in r: r[k] = MM.fval(r.get(k))
    def load_csv_clean(name):
        rr = read_csv(OUT / name)
        return rr
    cases = json.load(open(OUT / "cases_14195.json"))["cases"]
    data = {
        "schema": "workbench_data_14195/1",
        "audit": json.load(open(OUT / "data_overlap_and_cache_audit.json")),
        "expert_summary": json.load(open(OUT / "expert_analysis_summary.json")),
        "mllm_summary": json.load(open(OUT / "mllm_contribution_summary.json")),
        "pim_features": json.load(open(OUT / "pim_feature_analysis.json")),
        "generalization": json.load(open(OUT / "threshold_generalization.json")),
        "ci": json.load(open(OUT / "statistical_ci_summary.json")),
        "samples": samples,
        "candidates": cand_rows,
        "matrix": matrix,
        "trufor_bands": load_csv_clean("trufor_image_band_summary.csv"),
        "pim_bands": load_csv_clean("pim_response_band_summary.csv"),
        "trufor_sweep": load_csv_clean("trufor_threshold_sweep.csv"),
        "pim_sweep": load_csv_clean("pim_threshold_sweep.csv"),
        "dual_fusion": load_csv_clean("dual_expert_fusion_comparison.csv"),
        "pim_routing": load_csv_clean("pim_routing_analysis.csv"),
        "pim_incremental": load_csv_clean("pim_incremental_value.csv"),
        "baselines": load_csv_clean("simple_algorithm_baselines.csv"),
        "domain_summary": load_csv_clean("domain_summary.csv"),
        "cases": cases,
    }
    # split candidate rows into small relative JS chunks for reliable offline load / push
    cand_all = data.get("candidates", [])
    core = {k: v for k, v in data.items() if k != "candidates"}
    (DATA_DIR / "wb_data.js").write_text(
        "window.WB_DATA = " + json.dumps(core, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    for oldf in DATA_DIR.glob("wb_candidates_*.js"):
        oldf.unlink()
    n_chunks = 3
    chunk_size = max(1, (len(cand_all) + n_chunks - 1) // n_chunks)
    for ci in range(n_chunks):
        chunk = cand_all[ci * chunk_size:(ci + 1) * chunk_size]
        txt = "window.WB_CANDIDATES = (window.WB_CANDIDATES || []).concat(" + json.dumps(chunk, ensure_ascii=False, separators=(",", ":")) + ");\n"
        (DATA_DIR / f"wb_candidates_{ci}.js").write_text(txt, encoding="utf-8")
    return data


HTML = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.195 专家证据校准与 MLLM 贡献审核工作台</title>
<style>
:root{--surface:#ffffff;--bg:#f4f6f8;--ink:#191919;--sub:#666666;--line:#dddddd;--blue:#257de0;--orange:#f47230;--aqua:#00b894;--yellow:#f2a600;--red:#dc3c3d;}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,"Segoe UI","Microsoft YaHei",Arial,sans-serif;font-size:14px;line-height:1.55}
header{position:sticky;top:0;z-index:30;background:#fff;border-bottom:1px solid var(--line);padding:10px 18px}
header h1{font-size:18px;margin:0 0 4px} nav a{color:var(--blue);text-decoration:none;margin-right:14px;font-size:13px;font-weight:600}
.wrap{max-width:1480px;margin:14px auto;padding:0 14px}
section{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:14px 0}
h2{font-size:17px;margin:2px 0 10px} h3{font-size:14px;margin:14px 0 6px}
.muted{color:var(--sub);font-size:12px} .grid{display:grid;gap:10px}
.cards{grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}
.stat{border:1px solid var(--line);border-radius:6px;padding:9px 10px;background:#fafbfd}
.stat b{display:block;font-size:20px;color:var(--blue)} .stat span{font-size:12px;color:var(--sub)}
table{border-collapse:collapse;width:100%;font-size:12px} th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
th{background:#f1f5fa;position:sticky;top:0;z-index:1} .scroll{max-height:440px;overflow:auto;border:1px solid var(--line);border-radius:6px}
.btn{display:inline-block;border:1px solid var(--line);background:#fff;border-radius:5px;padding:4px 9px;margin:2px;cursor:pointer;font-size:12px}
.btn.on{background:var(--blue);color:#fff;border-color:var(--blue)}
select,input{padding:5px;border:1px solid #bbb;border-radius:5px;background:#fff;color:var(--ink);font-size:12px}
.controls{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0}
.cell{cursor:pointer} .cell:hover{outline:2px solid var(--orange)} .cell.empty{background:#fafafa;color:#999}
.badge{display:inline-block;border-radius:9px;padding:1px 7px;font-size:11px;background:#eef4fc;color:#1757ac;margin:1px}
.badge.orange{background:#fff1e8;color:#b24a16}.badge.aqua{background:#e6f8f4;color:#00755f}.badge.red{background:#fdeaea;color:#a11a1b}
.fig{max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;background:#fff;margin:6px 0}
figure{margin:8px 0} figcaption{font-size:12px;color:var(--sub);margin-top:3px}
.case{border:1px solid var(--line);border-radius:8px;padding:12px;margin:12px 0}
.case h3{margin:2px 0 4px;font-size:15px} .case .imgs{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.case figure{margin:0;background:#fafafa;border:1px solid var(--line);padding:4px;width:250px}
.case figure img{max-width:100%;max-height:220px;display:block;margin:auto;cursor:zoom-in}
.case .armsbox{display:flex;flex-wrap:wrap;gap:8px}.arm{flex:1 1 560px;border:1px solid var(--line);border-radius:6px;padding:8px;background:#fbfcfe}
pre{white-space:pre-wrap;word-break:break-word;background:#f7f8fa;border:1px solid var(--line);padding:7px;max-height:260px;overflow:auto;font-size:12px;margin:5px 0}
details summary{cursor:pointer;color:var(--blue);font-size:12px;font-weight:600;margin:5px 0}
#lightbox{display:none;position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:99;padding:22px;text-align:center}
#lightbox.on{display:block}#lightbox img{max-width:96vw;max-height:91vh}#lightbox .cap{color:#ddd;font-size:12px;margin-top:6px}
.legend{font-size:12px;color:var(--sub);margin:4px 0 8px}
.hidden{display:none!important}
</style></head>
<body>
<header><h1>§14.195 局部专家证据有效性 / 阈值合理性 / 双专家融合 / MLLM 实际贡献审核工作台</h1>
<nav><a href="#overview">总览</a><a href="#trufor">TruFor</a><a href="#pim">PIM</a><a href="#dual">双专家融合</a><a href="#mllm">MLLM 贡献</a><a href="#explorer">候选/热力图筛选</a><a href="#cases">案例审核</a><a href="#limits">数据与限制</a></nav>
<div class="legend">离线本地相对路径（无 CDN）；GT 仅离线评分，不是运行时输入；PIM 图均来自冻结独立缓存，实际是否调用看各 arm 的 pim_called/called_experts；离线 PIM/缓存命中 ≠ MLLM 补测后必改判。点击图片放大；点击热力表格子可跳到候选/样本筛选。</div>
</header>
<div class="wrap">

<section id="overview"><h2>0. 总览：数据池、缓存完整性与能力对照</h2><div id="overview_stats" class="grid cards"></div>
<figure><img class="fig" src="figures/fig01_dataset_composition.png"><figcaption>图1：labeled 336 样本按数据集 edited/unedited 构成；60+200+80 按文件 SHA-256 与 BGR SHA-256 无重复，source_group 跨集合无交集。</figcaption></figure>
<figure><img class="fig" src="figures/fig10_mllm_contribution.png"><figcaption>图10：MLLM 在 A1Fix60+B1 primary76 的 A–K 主分类与 paired A0/B0 标签正确率对照。</figcaption></figure>
<h3>当前阈值实际表现（combined336，固定独立缓存离线规则）</h3><div id="overview_baselines"><div class="scroll"></div></div>
</section>

<section id="trufor"><h2>1. TruFor 专项</h2>
<div class="legend">响应=map≥0.5 连通域内均值；可靠性=同区 conf 均值；候选提取阈值0.5使响应<0.5档结构性为空。点击热力表格子会设置下方候选筛选。</div>
<div class="controls"><b>矩阵视图：</b><span id="matrix_views"></span><b>指标：</b><span id="matrix_metrics"></span></div>
<div id="matrix_table"></div>
<figure><img class="fig" src="figures/fig02_trufor_response_reliability_matrix.png"><figcaption>图2：all raw components 响应×可靠性（计数对数色、编辑候选命中率、平均 mask IoU）。</figcaption></figure>
<figure><img class="fig" src="figures/fig03_trufor_mllm_adoption_matrix.png"><figcaption>图3：当前主臂实际交付 TruFor 候选的 MLLM 采纳/正确采纳（稀疏；仅当交付样本可用）。</figcaption></figure>
<div class="controls"><b>图级 score 分档 scope：</b><select id="score_scope"><option>combined336</option><option>orig60</option><option>hist200</option><option>cross80_primary76</option></select></div>
<div id="trufor_bands"></div>
<figure><img class="fig" src="figures/fig04_trufor_score_bands.png"><figcaption>图4：TruFor 图级 score 分档 vs 编辑比例/top1 bbox命中/平均 mask IoU。</figcaption></figure>
<figure><img class="fig" src="figures/fig05_threshold_pr.png"><figcaption>图5：离线 image-level 阈值规则 PR 曲线（combined336；含正式 0.75/0.60 与 PIM 0.90 工作点）。</figcaption></figure>
<figure><img class="fig" src="figures/fig06_threshold_scan.png"><figcaption>图6：TruFor 响应×可靠性联合 F1 扫描与 PIM 阈值/精确率/召回率（仅现有≥0.5候选，不外推）。</figcaption></figure>
<figure><img class="fig" src="figures/fig12_domain_localization.png"><figcaption>图12：按数据集专家定位覆盖率（仅含编辑图的数据集；PIM-only为相对TruFor新增命中）。</figcaption></figure>
</section>

<section id="pim"><h2>2. PIM 专项</h2>
<div class="legend">PIM 无官方图级分数/无可靠性图；以下指标/派生分数均为本项目离线构造。点击分档表可设置 PIM 响应区间筛选。</div>
<div id="pim_bands"></div>
<figure><img class="fig" src="figures/fig07_pim_response_bins.png"><figcaption>图7：PIM 响应分档的候选数、编辑命中率、mask IoU 与未编辑误响应率。</figcaption></figure>
<figure><img class="fig" src="figures/fig08_pim_features_incremental.png"><figcaption>图8：PIM 派生特征与候选命中关联 AUROC（候选级探索性）及相对 TruFor 的增量价值分类。</figcaption></figure>
<h3>PIM 补测路由离线比较（理论证据覆盖，不是 MLLM 改判）</h3><div id="pim_routing"></div>
</section>

<section id="dual"><h2>3. 双专家空间关系与融合</h2>
<div class="legend">复用 §14.175–177 实际 mask 关系（IoU≥0.20 overlap；coverage≥0.80 containment；max coverage≥0.20 partial_overlap；其余 weak/disjoint；bbox 重叠但 mask 无交集单列）。同区证据不是统计独立证据。</div>
<div id="dual_table"></div>
<figure><img class="fig" src="figures/fig09_dual_expert_spatial.png"><figcaption>图9：关系对数量与场景的编辑命中/未编辑强响应率对照。</figcaption></figure>
</section>

<section id="mllm"><h2>4. MLLM 实际贡献、采纳矩阵与阈值依赖</h2>
<div class="legend">主行为统计=A1Fix60 + B1跨域80(primary76)；A0/B0 paired reference 单列；历史200 legacy A/C/D 单列不混入。</div>
<div id="mllm_summary"></div>
<figure><img class="fig" src="figures/fig11_mllm_threshold_dependence.png"><figcaption>图11：强候选存在/缺失、强命中/错位、非强命中/未命中的采纳与拒绝率（描述性，含 GT 离线标注）。</figcaption></figure>
<h3>简单算法基线与 Agent 对照（全部 scope）</h3><div id="baseline_table"></div>
<h3>阈值泛化探索（leave-one-dataset-out / grouped CV；仅探索，不导出模型）</h3><div id="gen_box"></div>
</section>

<section id="explorer"><h2>5. 候选/样本筛选（由热力图格子跳转）</h2>
<div class="controls">
<label>视图 <select id="f_view"><option value="all">all raw</option><option value="top1">top1 rank c1</option><option value="highest">highest response</option><option value="strong">strong only</option><option value="delivered">delivered primary</option><option value="notdelivered">raw not delivered primary</option></select></label>
<label>专家 <select id="f_expert"><option value="">全部</option><option>trufor</option><option>pim</option></select></label>
<label>数据集 <select id="f_dataset"><option value="">全部</option></select></label>
<label>内容 <select id="f_content"><option value="">全部</option><option>natural</option><option>face</option><option>document</option><option>unknown</option></select></label>
<label>响应档 <select id="f_rband"><option value="">全部</option></select></label>
<label>可靠性档 <select id="f_lband"><option value="">全部</option></select></label>
<label>强候选 <select id="f_strong"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>命中GT <select id="f_hit"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>实际交付 <select id="f_deliv"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>被采纳 <select id="f_adopt"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>搜索 <input id="f_q" size="18" placeholder="sample id / dataset"></label>
<button class="btn" id="f_reset">重置</button></div>
<div id="explorer_stats" class="muted"></div><div id="explorer_table" class="scroll"></div>
</section>

<section id="cases"><h2>6. 案例审核（筛选 + 展开完整报告）</h2>
<div class="controls">
<label>数据集 <select id="c_dataset"><option value="">全部</option></select></label>
<label>内容 <select id="c_content"><option value="">全部</option><option>natural</option><option>face</option><option>document</option><option>unknown</option></select></label>
<label>真值 <select id="c_truth"><option value="">全部</option><option value="edited">edited/Tampered</option><option value="unedited">unedited/Not tampered</option></select></label>
<label>主类型 <select id="c_type"><option value="">全部</option></select></label>
<label>响应档 <select id="c_rband"><option value="">全部</option></select></label>
<label>可靠性档 <select id="c_lband"><option value="">全部</option></select></label>
<label>强候选 <select id="c_strong"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>命中GT <select id="c_hit"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>采纳 <select id="c_adopt"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>搜索 <input id="c_q" size="16" placeholder="sample id / note"></label>
</div>
<div id="cases_stats" class="muted"></div><div id="cases_list"></div>
</section>

<section id="limits"><h2>7. 数据、审计与限制</h2><div id="audit_box"></div></section>
</div>
<div id="lightbox" onclick="this.classList.remove('on')"><img id="lb_img" src=""><div class="cap" id="lb_cap"></div></div>
<script src="workbench_14195_assets/data/wb_data.js"></script>
<script src="workbench_14195_assets/data/wb_candidates_0.js"></script>
<script src="workbench_14195_assets/data/wb_candidates_1.js"></script>
<script src="workbench_14195_assets/data/wb_candidates_2.js"></script>
<script>
const D = window.WB_DATA;
D.candidates = window.WB_CANDIDATES || [];
const $ = id => document.getElementById(id);
const esc = s => String(s===null||s===undefined?'':s).replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt = (v,d=3)=> (v===null||v===undefined||v===''||isNaN(Number(v))) ? '—' : Number(v).toFixed(d);
const pct = (k,n)=> n ? (100*k/n).toFixed(1)+'%' : '—';
const sampleMap = new Map(D.samples.map(s=>[s.sample_id,s]));
const caseMap = new Map(D.cases.map(c=>[c.sample_id,c]));
const RB = ["[0,0.5)","[0.5,0.6)","[0.6,0.75)","[0.75,0.9)","[0.9,1)"];
const LB = ["[0,0.3)","[0.3,0.5)","[0.5,0.6)","[0.6,0.8)","[0.8,1)"];
const PRB = ["[0,0.5)","[0.5,0.6)","[0.6,0.7)","[0.7,0.8)","[0.8,0.9)","[0.9,0.95)","[0.95,1)"];
(function initOverview(){
  const a=D.audit; const ss=a.by_set;
  const items=[
    ['原始清单 60+200+80','340','unique file SHA=340; unique BGR SHA=340; intersection=0'],
    ['可监督 labeled','336','edited 124 / unedited 212; CORD observation 4 (无真值)'],
    ['有效 GT mask','124 / 124 edited','orig60 18/18; hist200 60/60; cross80 46/46'],
    ['TruFor/PIM 缓存','340 / 340','meta image SHA match 340/340; key recomputed from actual input; missing=0'],
    ['主 Agent 统计','A1Fix60 + B1 primary76 = 136','A0/B0 paired reference; historical200 legacy single-listed'],
    ['规范口径','只读离线','不改运行时代码/阈值/提示词，不重跑 MLLM/专家，不 SFT/不合并 main'],
  ];
  $('overview_stats').innerHTML = items.map(x=>`<div class="stat"><span>${esc(x[0])}</span><b>${esc(x[1])}</b><span>${esc(x[2])}</span></div>`).join('');
  const bl = D.baselines.filter(r=>r.scope==='combined336' && ['trufor_image_score_ge_0.5','trufor_strong','pim_strong','trufor_or_pim_strong','trufor_and_pim_strong_anywhere','dual_same_region_any','dual_same_region_with_strong','dual_same_region_both_nonstrong'].includes(r.rule));
  $('overview_baselines').innerHTML = `<table><tr><th>rule</th><th>n</th><th>TP/FP/FN/TN</th><th>Precision</th><th>Recall</th><th>F1</th><th>FPR</th><th>loc hit (pred)</th></tr>`+bl.map(r=>`<tr><td>${esc(r.rule)}</td><td>${esc(r.n)}</td><td>${esc(r.tp)}/${esc(r.fp)}/${esc(r.fn)}/${esc(r.tn)}</td><td>${fmt(r.precision)}</td><td>${fmt(r.recall)}</td><td>${fmt(r.f1)}</td><td>${fmt(r.fpr)}</td><td>${fmt(r.localization_hit_rate_among_predicted)}</td></tr>`).join('')+`</table>`;
})();
// Matrix interactive
let matrixView='all_raw_components', matrixMetric='hit';
function renderMatrix(){
  const views=[['all_raw_components','all raw components'],['top1_rank_c1','top1 rank c1'],['highest_response_component','highest response'],['strong_candidates_only','strong only'],['delivered_primary','delivered primary'],['raw_not_delivered_primary','raw not delivered']];
  const metrics=[['hit','命中率(edited)'],['miou','平均 mask IoU'],['count','候选数'],['adopt','MLLM采纳率'],['correct_adopt','MLLM正确采纳率']];
  $('matrix_views').innerHTML=views.map(v=>`<button class="btn ${matrixView===v[0]?'on':''}" onclick="setMatrixView('${v[0]}')">${v[1]}</button>`).join('');
  $('matrix_metrics').innerHTML=metrics.map(v=>`<button class="btn ${matrixMetric===v[0]?'on':''}" onclick="setMatrixMetric('${v[0]}')">${v[1]}</button>`).join('');
  const rows=D.matrix.filter(r=>r.view===matrixView);
  let html='<table><tr><th>response \\ reliability</th>'+LB.map(x=>`<th>${x}</th>`).join('')+'</tr>';
  RB.forEach(rb=>{
    html+=`<tr><th>${rb}</th>`;
    LB.forEach(lb=>{
      const r=rows.find(x=>x.response_band===rb&&x.reliability_band===lb);
      let txt='—', cellCls='cell empty';
      if(r){
        if(matrixMetric==='hit') txt=`${fmt(r.candidate_hit_rate_edited,2)}<br><small>${r.candidate_hit_k}/${r.candidate_hit_n} cand · n=${r.n_candidates}</small>`;
        else if(matrixMetric==='miou') txt=`${fmt(r.mean_mask_iou_gt,2)}<br><small>n=${r.n_candidates}</small>`;
        else if(matrixMetric==='count') txt=`${r.n_candidates}<br><small>imgs=${r.n_images}</small>`;
        else if(matrixMetric==='adopt') txt=(r.mllm_available_candidates?`${fmt(r.mllm_adoption_rate,2)}<br><small>avail=${r.mllm_available_candidates}</small>`:'no delivered');
        else txt=(r.mllm_available_candidates?`${fmt(r.mllm_correct_adoption_rate,2)}<br><small>avail=${r.mllm_available_candidates}</small>`:'no delivered');
        if(r.n_candidates>0) cellCls='cell';
      }
      html+=`<td class="${cellCls}" onclick="clickCell('${rb}','${lb}')">${txt}</td>`;
    });
    html+='</tr>';
  });
  html+='</table>';
  $('matrix_table').innerHTML=html;
}
function setMatrixView(v){matrixView=v;renderMatrix();}
function setMatrixMetric(m){matrixMetric=m;renderMatrix();}
function clickCell(rb,lb){const _vm={all_raw_components:'all',top1_rank_c1:'top1',highest_response_component:'highest',strong_candidates_only:'strong',delivered_primary:'delivered',raw_not_delivered_primary:'notdelivered'};$('f_expert').value='trufor';$('f_view').value=_vm[matrixView]||'all';$('f_rband').value=rb;$('f_lband').value=lb;$('f_strong').value='';$('f_hit').value='';$('f_deliv').value='';$('f_adopt').value='';applyExplorer();document.getElementById('explorer').scrollIntoView({behavior:'smooth'});}
renderMatrix();
// TruFor score bands
function renderScoreBands(){
  const scope=$('score_scope').value;
  const rr=D.trufor_bands.filter(r=>r.scope===scope);
  let h='<div class="scroll"><table><tr><th>score band</th><th>n (ed/un)</th><th>edited frac</th><th>top1 hit (ed)</th><th>mean best mask IoU</th><th>unedited strong resp</th><th>Agent avail</th><th>Agent Tampered</th><th>Agent correct adopt</th></tr>';
  rr.forEach(r=>{h+=`<tr><td>${esc(r.score_band)}</td><td>${r.n} (${r.edited_n}/${r.unedited_n})</td><td>${fmt(r.edited_fraction)}</td><td>${r.top1_candidate_hit_k||''}/${r.top1_candidate_hit_n||''} ${fmt(r.top1_candidate_hit_rate_edited)}</td><td>${fmt(r.mean_best_candidate_mask_iou_edited)}</td><td>${fmt(r.unedited_strong_candidate_rate)}</td><td>${r.agent_available_n}</td><td>${fmt(r.agent_local_tampered_rate)}</td><td>${fmt(r.agent_correct_adoption_rate)}</td></tr>`;});
  h+='</table></div>'; $('trufor_bands').innerHTML=h;
}
$('score_scope').addEventListener('change',renderScoreBands); renderScoreBands();
// PIM bands
(function renderPimBands(){
  const rr=D.pim_bands.filter(r=>r.scope==='combined336');
  let h='<div class="scroll"><table><tr><th>PIM response band</th><th>cand</th><th>edited cand hit (k/n)</th><th>mean mask IoU</th><th>GT coverage</th><th>purity</th><th>unedited false resp image rate</th><th>MLLM avail / adopt / correct</th></tr>';
  rr.forEach(r=>{h+=`<tr class="cell" onclick="clickPimBand('${r.response_band}')"><td>${esc(r.response_band)}</td><td>${r.n_candidates}</td><td>${r.candidate_hit_k}/${r.candidate_hit_n} (${fmt(r.candidate_hit_rate_edited)})</td><td>${fmt(r.mean_mask_iou_gt_edited)}</td><td>${fmt(r.mean_gt_coverage_edited)}</td><td>${fmt(r.mean_candidate_purity_edited)}</td><td>${r.unedited_false_response_image_k||''}/${r.unedited_total_n||''} ${fmt(r.unedited_false_response_image_rate)}</td><td>${r.mllm_available_delivered_n} / ${fmt(r.mllm_adoption_rate)} / ${fmt(r.mllm_correct_adoption_rate)}</td></tr>`;});
  h+='</table></div><div class="muted">注：响应&lt;0.5档因候选提取map≥0.5结构性为空；PIM无官方图级分数/可靠性图，本表全部为项目离线统计。</div>';
  $('pim_bands').innerHTML=h;
})();
function clickPimBand(b){$('f_expert').value='pim';$('f_view').value='all';$('f_rband').value=b;$('f_lband').value='';$('f_strong').value='';$('f_hit').value='';$('f_deliv').value='';$('f_adopt').value='';applyExplorer();document.getElementById('explorer').scrollIntoView({behavior:'smooth'});}
// PIM routing
(function renderRouting(){
  let h='<div class="scroll"><table><tr><th>scope</th><th>route</th><th>called/total</th><th>new PIM hit (no TruFor hit)</th><th>edited PIM hit missed (uncalled)</th><th>combined edited evidence coverage</th><th>unedited strong false called</th><th>called without PIM hit</th></tr>';
  D.pim_routing.forEach(r=>{h+=`<tr><td>${esc(r.scope)}</td><td>${esc(r.route)}</td><td>${r.n_called}/${r.n_samples_total} (${fmt(r.call_rate_vs_all)})</td><td>${esc(r.pim_new_hit_without_trufor_hit_n)}</td><td>${esc(r.uncalled_edited_pim_hit_missed_n)}</td><td>${r.combined_evidence_localization_coverage_edited_n||''}/${r.edited_called_n||''} ${fmt(r.combined_evidence_localization_coverage_edited_rate)}</td><td>${esc(r.unedited_pim_strong_false_n)}</td><td>${esc(r.called_without_any_pim_hit_n)}</td></tr>`;});
  h+='</table></div><div class="muted">路由表仅衡量历史缓存可获得性/覆盖/成本代理；不生成新 MLLM 裁决，也不把“理论获得候选”当作“模型实际改判”。</div>';
  $('pim_routing').innerHTML=h;
})();
// dual table
(function renderDual(){
  let h='<div class="scroll"><table><tr><th>section</th><th>name</th><th>n samples/pairs</th><th>edited/un</th><th>any_hit_ed / both_hit_ed</th><th>unedited strong</th><th>mean mask IoU</th><th>P/R/F1</th><th>loc hit</th></tr>';
  D.dual_fusion.forEach(r=>{h+=`<tr><td>${esc(r.section)}</td><td>${esc(r.name)}</td><td>${esc(r.n_samples||'')}${r.n_pairs?' / '+esc(r.n_pairs):''}</td><td>${esc(r.edited_n||'')}/${esc(r.unedited_n||'')}</td><td>${fmt(r.any_hit_rate_edited)} / ${fmt(r.both_experts_hit_same_sample_rate_edited)}</td><td>${fmt(r.unedited_strong_response_rate)}</td><td>${fmt(r.mean_best_mask_iou_edited||r.mean_pair_mask_iou)}</td><td>${fmt(r.precision)}/${fmt(r.recall)}/${fmt(r.f1)}</td><td>${fmt(r.localization_hit_rate_among_predicted)}</td></tr>`;});
  h+='</table></div>'; $('dual_table').innerHTML=h;
})();
// MLLM summary
(function renderMllm(){
  const s=D.mllm_summary; const p=s.primary_combined_A1Fix60_plus_B1primary76; const td=s.threshold_dependence;
  let h=`<div class="grid cards"><div class="stat"><span>主统计样本</span><b>${p.n}</b><span>edited ${p.edited_n} / unedited ${p.unedited_n}</span></div><div class="stat"><span>local 正确</span><b>${p.local_label_correct_n}/${p.n}</b><span>overall ${p.overall_correct_n}/${p.n} = ${fmt(p.overall_correct_rate)}</span></div><div class="stat"><span>正确 Tampered 采纳</span><b>${p.correct_tampered_adoption_n}</b><span>Uncertain ${p.local_uncertain_n}; PIM called ${p.pim_called_n}</span></div><div class="stat"><span>专家正确但模型否决/未采纳</span><b>${p.flag_counts.B}</b><span>专家命中且正确采纳 A=${p.flag_counts.A}；不必要弃权 G=${p.flag_counts.G}</span></div></div>`;
  h+='<h3>主分类（primary type；多标签 flag 计数见 JSON）</h3><table><tr><th>类型</th><th>n</th><th>含义</th></tr>';
  const meaning={A:'专家正确，MLLM正确采纳',B:'专家正确，MLLM错误否决/未正确采纳',C:'专家非编辑响应，MLLM正确否决',D:'专家假响应，MLLM错误采纳(FP)',E:'单专家证据未达强档，MLLM综合正确',F:'双专家均未达强档，MLLM融合后正确',G:'已有正确专家证据，MLLM不必要弃权(Uncertain)',H:'错误/不足证据下合理弃权',I:'专家定位正确但正确区域未投递',J:'模型标签正确但证据/定位错误',K:'实际未调用具有潜在补救价值专家',N:'专家无候选且模型正确拒绝(补充中性)',unclassified_missed_edit:'编辑图无专家命中、模型也未判Tampered(漏检，补充)'};
  Object.entries(p.primary_type_counts).forEach(([k,v])=>{h+=`<tr><td>${esc(k)}</td><td>${v}</td><td>${esc(meaning[k]||'')}</td></tr>`;});
  h+='</table><h3>阈值依赖 / 采纳混淆关键数字</h3><table><tr><th>指标</th><th>数值</th><th>n</th></tr>';
  const rowsT=[
    ['强候选存在时 local Tampered 率', td.strong_candidate_exists.local_tampered_rate, td.strong_candidate_exists.n],
    ['无强候选时 local Tampered 率', td.no_strong_candidate.local_tampered_rate, td.no_strong_candidate.n],
    ['强候选命中GT：正确采纳率', td.strong_candidate_hit_true_location.correct_adoption_rate, td.strong_candidate_hit_true_location.n],
    ['强候选命中GT：错误拒绝(Not/Uncertain)率', td.strong_candidate_hit_true_location.wrong_reject_rate_not_tampered_or_uncertain, td.strong_candidate_hit_true_location.n],
    ['强候选错位：正确拒绝(Not)率', td.strong_candidate_not_hit_gt.correct_reject_not_tampered_rate, td.strong_candidate_not_hit_gt.n],
    ['强候选错位：错误接受量(n)', td.strong_candidate_not_hit_gt.local_tampered_wrong_accept_n, td.strong_candidate_not_hit_gt.n],
    ['非强命中GT：正确采纳率', td.nonstrong_delivered_hit_gt.correct_adoption_rate, td.nonstrong_delivered_hit_gt.n],
    ['非强未命中：错误接受率', td.nonstrong_delivered_no_hit_gt.wrong_accept_rate, td.nonstrong_delivered_no_hit_gt.n],
    ['文本明确“未达强”后 Uncertain/Not 率', td.explicit_not_strong_text.then_uncertain_or_not_tampered_rate, td.explicit_not_strong_text.samples_mentioning_n],
  ];
  rowsT.forEach(x=>h+=`<tr><td>${esc(x[0])}</td><td>${fmt(x[1])}</td><td>${esc(x[2])}</td></tr>`);
  h+='</table>'; $('mllm_summary').innerHTML=h;
})();
// baselines
(function renderBaselines(){
  let h='<div class="scroll"><table><tr><th>scope</th><th>method/rule</th><th>n</th><th>P</th><th>R</th><th>F1</th><th>FPR</th><th>loc hit(pred)</th><th>both correct</th><th>pred positive</th></tr>';
  D.baselines.forEach(r=>{h+=`<tr><td>${esc(r.scope)}</td><td>${esc(r.rule)}</td><td>${esc(r.n)}</td><td>${fmt(r.precision)}</td><td>${fmt(r.recall)}</td><td>${fmt(r.f1)}</td><td>${fmt(r.fpr)}</td><td>${fmt(r.localization_hit_rate_among_predicted)}</td><td>${fmt(r.both_label_and_loc_correct_rate)}</td><td>${esc(r.predicted_positive_n)}</td></tr>`;});
  h+='</table></div>'; $('baseline_table').innerHTML=h;
})();
(function renderGen(){
  const g=D.generalization.candidate_level_trufor_hit_model; const im=D.generalization.image_level_dual_edited_detection_model;
  let h=`<p>candidate-level TruFor hit model: n=${g.n_candidates}, positives=${g.positive_hits}, grouped-CV AUROC=${fmt(g.grouped_cv.auroc_oof)}, AUPRC=${fmt(g.grouped_cv.auprc_oof)}；image-level dual model: n=${im.n_images}, edited=${im.edited_n}, grouped-CV AUROC=${fmt(im.grouped_cv.auroc_oof)}, AUPRC=${fmt(im.grouped_cv.auprc_oof)}。</p><div class="scroll"><table><tr><th>leave-one-dataset-out</th><th>n_test</th><th>positives</th><th>AUROC</th><th>AUPRC</th></tr>`;
  Object.entries(g.leave_one_dataset_out).forEach(([k,v])=>{h+=`<tr><td>${esc(k)}</td><td>${esc(v.n_test)}</td><td>${esc(v.positives)}</td><td>${fmt(v.auroc)}</td><td>${fmt(v.auprc)}</td></tr>`;});
  h+='</table></div><div class="legend">'+esc(g.note)+'</div>'; $('gen_box').innerHTML=h;
})();
// explorer
const datasetList=[...new Set(D.samples.map(s=>s.dataset))].sort();
$('f_dataset').innerHTML='<option value="">全部</option>'+datasetList.map(x=>`<option>${esc(x)}</option>`).join('');
$('f_rband').innerHTML='<option value="">全部</option>'+RB.concat(PRB.slice(3)).map(x=>`<option>${esc(x)}</option>`).join('');
$('f_lband').innerHTML='<option value="">全部</option>'+LB.map(x=>`<option>${esc(x)}</option>`).join('');
function passView(v,r){
  if(v==='top1') return r.top1; if(v==='highest') return r.highest_response; if(v==='strong') return r.strong_candidate;
  if(v==='delivered') return r.delivered_primary; if(v==='notdelivered') return r.primary_arm && !r.delivered_primary; return true;
}
function applyExplorer(){
  const view=$('f_view').value, ex=$('f_expert').value, ds=$('f_dataset').value, cc=$('f_content').value, rb=$('f_rband').value, lb=$('f_lband').value;
  const st=$('f_strong').value, hi=$('f_hit').value, dl=$('f_deliv').value, ad=$('f_adopt').value, q=$('f_q').value.toLowerCase();
  const rows=D.candidates.filter(r=>{
    if(!passView(view,r)) return false; if(ex&&r.expert!==ex) return false; if(ds&&r.dataset!==ds) return false; if(cc&&r.content_class!==cc) return false;
    if(rb&&r.response_band!==rb) return false; if(lb&&(r.expert!=='trufor'||r.reliability_band!==lb)) return false;
    if(st&&String(!!r.strong_candidate)!==(st==='1'?'true':'false')) return false;
    if(hi&&String(!!r["hit_bbox_ge_0.1"])!==(hi==='1'?'true':'false')) return false;
    if(dl&&String(!!r.delivered_primary)!==(dl==='1'?'true':'false')) return false;
    if(ad&&String(!!r.adopted_primary)!==(ad==='1'?'true':'false')) return false;
    if(q&&!(String(r.sample_id)+' '+r.dataset).toLowerCase().includes(q)) return false;
    return true;
  });
  const sids=[...new Set(rows.map(r=>r.sample_id))];
  $('explorer_stats').textContent=`匹配 ${rows.length} 候选 / ${sids.length} 样本（例：${sids.slice(0,25).join(', ')}${sids.length>25?' …':''}）`;
  let h='<table><tr><th>sample</th><th>dataset</th><th>truth local</th><th>expert</th><th>cid</th><th>response</th><th>rel</th><th>strong</th><th>hitGT</th><th>maskIoU</th><th>delivered/adopted/correct</th><th>case</th></tr>';
  rows.slice(0,350).forEach(r=>{h+=`<tr><td>${esc(r.sample_id)}</td><td>${esc(r.dataset)}</td><td>${esc(r.truth_local)}</td><td>${esc(r.expert)}</td><td>${esc(r.component_id)}</td><td>${fmt(r.mean_response)}</td><td>${fmt(r.reliability_mean)}</td><td>${r.strong_candidate?'Y':''}</td><td>${r["hit_bbox_ge_0.1"]?'Y':''}</td><td>${fmt(r.mask_iou_gt)}</td><td>${r.delivered_primary?'D':'-'} / ${r.adopted_primary?'A':'-'} / ${r.correct_adoption_primary?'C':'-'}</td><td>${caseMap.has(r.sample_id)?'<a href="#case_'+esc(r.sample_id)+'" onclick="focusCase(\''+esc(r.sample_id)+'\')">case</a>':''}</td></tr>`;});
  h+='</table>'; $('explorer_table').innerHTML=h;
}
['f_view','f_expert','f_dataset','f_content','f_rband','f_lband','f_strong','f_hit','f_deliv','f_adopt','f_q'].forEach(id=>$(id).addEventListener('input',applyExplorer));
$('f_reset').addEventListener('click',()=>{['f_view','f_expert','f_dataset','f_content','f_rband','f_lband','f_strong','f_hit','f_deliv','f_adopt','f_q'].forEach(id=>$(id).value='');$('f_view').value='all';applyExplorer();});
// cases filters
const caseDatasets=[...new Set(D.cases.map(c=>c.manifest.dataset))].sort();
$('c_dataset').innerHTML='<option value="">全部</option>'+caseDatasets.map(x=>`<option>${esc(x)}</option>`).join('');
$('c_type').innerHTML='<option value="">全部</option>'+[...new Set(D.cases.flatMap(c=>c.arms.map(a=>a.primary_type)).filter(Boolean))].sort().map(x=>`<option>${esc(x)}</option>`).join('');
$('c_rband').innerHTML='<option value="">全部</option>'+RB.concat(PRB.slice(3)).map(x=>`<option>${esc(x)}</option>`).join('');
$('c_lband').innerHTML='<option value="">全部</option>'+LB.map(x=>`<option>${esc(x)}</option>`).join('');
function caseMatches(c){
  const ds=$('c_dataset').value, cc=$('c_content').value, tr=$('c_truth').value, ty=$('c_type').value, rb=$('c_rband').value, lb=$('c_lband').value, st=$('c_strong').value, hi=$('c_hit').value, ad=$('c_adopt').value, q=$('c_q').value.toLowerCase();
  if(ds&&c.manifest.dataset!==ds) return false; if(cc&&c.manifest.content_class!==cc) return false;
  if(tr&&((tr==='edited')!==!!c.manifest.edited)) return false;
  if(ty&&!c.arms.some(a=>a.primary_type===ty)) return false;
  const cs=c.trufor_candidates.concat(c.pim_candidates);
  if(rb&&!cs.some(x=>x.response_band===rb)) return false;
  if(lb&&!c.trufor_candidates.some(x=>x.reliability_band===lb)) return false;
  if(st&&!cs.some(x=>String(!!x.strong_candidate)===(st==='1'?'true':'false'))) return false;
  if(hi&&!cs.some(x=>String(!!x["hit_bbox_ge_0.1"])===(hi==='1'?'true':'false'))) return false;
  if(ad&&!c.arms.some(a=>String(!!a.correct_tampered_adoption)===(ad==='1'?'true':'false'))) return false;
  if(q&&!(String(c.sample_id)+' '+c.manifest.dataset+' '+c.case_note).toLowerCase().includes(q)) return false;
  return true;
}
function renderCases(){
  const cs=D.cases.filter(caseMatches);
  $('cases_stats').textContent=`显示 ${cs.length} / ${D.cases.length} 案例；图片/数值/报告均可离线查看；PIM 图来自独立缓存，实际调用见 arm。`;
  let html='';
  cs.forEach(c=>{
    const m=c.manifest, ti=c.trufor_image||{}, pi=c.pim_image||{};
    let armHtml='<div class="muted">无当前 A1-Fix60 / B1 跨域80 Agent 轨迹（该案例仅存在于独立专家缓存池，如历史200图）；PIM 图为离线独立缓存。</div>';
    if(c.arms.length){
      armHtml='<div class="armsbox">'+c.arms.map(a=>`<div class="arm"><b>${esc(a.arm)}</b> <span class="badge">${esc(a.verdict)} / ${esc(a.local_manipulation)}</span> <span class="badge orange">${esc(a.primary_type)}</span> ${a.correct_tampered_adoption?'<span class="badge aqua">correct adoption</span>':''}
      <div class="muted">called: ${esc((a.called_experts||[]).join(','))} · order: ${esc((a.executed_order||[]).join('>'))} · PIM actual called: <b>${a.pim_called?'YES':'NO'}</b> · citation hit GT: ${a.cited_region_hit_gt} · citation match: ${esc(a.citation_match_n)} · flags: ${esc((a.flags||[]).join(','))}</div>
      <details><summary>最终报告 / reasoning / synthesis</summary><pre>REPORT:\n${esc(a.report)}</pre><pre>REASONING:\n${esc(a.reasoning)}</pre><pre>SYNTHESIS:\n${esc(a.synthesis)}</pre></details>
      <details><summary>交付候选 / 引用区域</summary><pre>${esc(JSON.stringify(a.delivered_candidates_summary||[],null,1).slice(0,5000))}</pre><pre>${esc(JSON.stringify(a.cited_regions||[],null,1))}</pre></details></div>`).join('')+'</div>';
    }
    const ttab=(c.trufor_candidates||[]).slice(0,5).map(x=>`<tr><td>${esc(x.component_id)}</td><td>${esc(x.response_band)}</td><td>${esc(x.reliability_band)}</td><td>${fmt(x.mean_response)}</td><td>${fmt(x.reliability_mean)}</td><td>${x.strong_candidate?'Y':''}</td><td>${x["hit_bbox_ge_0.1"]?'Y':''}</td><td>${fmt(x.mask_iou_gt)}</td><td>${x.delivered_primary?`D/${x.adopted_primary?'A':'-'}/${x.correct_adoption_primary?'C':'-'}`:'-'}</td></tr>`).join('');
    const ptab=(c.pim_candidates||[]).slice(0,5).map(x=>`<tr><td>${esc(x.component_id)}</td><td>${esc(x.response_band)}</td><td>—</td><td>${fmt(x.mean_response)}</td><td>—</td><td>${x.strong_candidate?'Y':''}</td><td>${x["hit_bbox_ge_0.1"]?'Y':''}</td><td>${fmt(x.mask_iou_gt)}</td><td>${x.delivered_primary?`D/${x.adopted_primary?'A':'-'}/${x.correct_adoption_primary?'C':'-'}`:'-'}</td></tr>`).join('');
    const sp=(c.spatial_relations||[]).slice(0,8).map(x=>`<tr><td>${esc(x.trufor_component_id)}×${esc(x.pim_component_id)}</td><td>${esc(x.spatial_relation)}${x.containment?' ('+esc(x.containment)+')':''}</td><td>${fmt(x.mask_iou)}</td><td>${fmt(x.trufor_covered_by_pim)}/${fmt(x.pim_covered_by_trufor)}</td><td>${x.bbox_overlap_but_mask_disjoint?'bbox-only':''}</td><td>${x.merged_by_rule?'merged':''}</td></tr>`).join('');
    const imgs=[['orig','原图'],['gt_mask','GT mask（仅离线）'],['gt_overlay','GT overlay'],['trufor_anomaly','TruFor anomaly map'],['trufor_reliability','TruFor reliability map'],['pim_response','PIM response（离线独立缓存；实际调用见arm）'],['candidates_overlay','候选/引用框（橙=TruFor 蓝=PIM 红=final region 白=GT bbox）'],['crop','top candidate / GT crop']];
    html+=`<article class="case" id="case_${esc(c.sample_id)}"><h3>${esc(c.sample_id)} <span class="badge">${esc(m.dataset)}</span> <span class="badge ${m.edited?'red':'aqua'}">${esc(m.truth_overall)} / ${esc(m.truth_local)}</span> <span class="badge">${esc(m.set_name)}·${esc(m.subset)}</span></h3>
    <div class="muted">content=${esc(m.content_class)} base=${esc(m.base_type)} edit=${esc(m.manipulation_type)} resized=${esc(m.resized)}；TruFor score=${fmt(ti.trufor_image_score)} (${esc(ti.score_band)}) strong_n=${esc(ti.strong_candidate_n)} top1hit=${ti.any_component_hit_gt}；PIM peak=${fmt(pi.map_peak)} high_frac=${fmt(pi.high_response_fraction)}；PIM图始终为离线独立缓存，实际调用看 arm.</div>
    <div class="note"><b>归因/说明：</b>${esc(c.case_note)}<br><b>建议：</b>${esc(c.suggestion)}</div>
    <div class="imgs">${imgs.map(([k,cap])=>`<figure><img src="${esc(c.assets[k]||'')}" loading="lazy" onclick="openLb(this)"><figcaption>${esc(cap)}</figcaption></figure>`).join('')}</div>
    <div class="grid" style="grid-template-columns:1fr 1fr;gap:8px"><div><b>TruFor top candidates</b><table><tr><th>id</th><th>resp band</th><th>rel band</th><th>resp</th><th>rel</th><th>strong</th><th>hit</th><th>maskIoU</th><th>deliv/adopt/correct</th></tr>${ttab}</table></div>
    <div><b>PIM top candidates</b><table><tr><th>id</th><th>resp band</th><th>rel band</th><th>resp</th><th>rel</th><th>strong</th><th>hit</th><th>maskIoU</th><th>deliv/adopt/correct</th></tr>${ptab}</table></div></div>
    <details><summary>空间关系（前8；同区/包含/部分/bbox-only）</summary><table><tr><th>pair</th><th>relation</th><th>maskIoU</th><th>cov T/P</th><th>flag</th><th>merge</th></tr>${sp}</table></details>
    ${armHtml}</article>`;
  });
  $('cases_list').innerHTML=html||'<div class="muted">无匹配案例</div>';
}
['c_dataset','c_content','c_truth','c_type','c_rband','c_lband','c_strong','c_hit','c_adopt','c_q'].forEach(id=>$(id).addEventListener('input',renderCases));
renderCases();
function focusCase(sid){const el=document.getElementById('case_'+sid); if(el) el.scrollIntoView({behavior:'smooth'});}
function openLb(img){$('lb_img').src=img.src; $('lb_cap').textContent=img.closest('figure').querySelector('figcaption')?.textContent||''; $('lightbox').classList.add('on');}
// audit box
(function renderAudit(){
  const a=D.audit; let h='<div class="scroll"><table><tr><th>set</th><th>n</th><th>edited/un</th><th>mask valid</th><th>TruFor cache</th><th>PIM cache</th><th>meta sha match</th><th>datasets</th></tr>';
  Object.entries(a.by_set).forEach(([k,v])=>{h+=`<tr><td>${k}</td><td>${v.raw_n}</td><td>${v.edited_n}/${v.unedited_n}</td><td>${v.mask_valid_n}/${v.mask_expected_n}</td><td>${v.trufor_cache_n}/${v.raw_n}</td><td>${v.pim_cache_n}/${v.raw_n}</td><td>${v.trufor_meta_sha_match_n}/${v.raw_n}</td><td>${esc(JSON.stringify(v.datasets))}</td></tr>`;});
  h+='</table></div><p class="muted">'+esc(JSON.stringify({pairwise_overlap:a.pairwise_overlap,labels_and_eligibility:a.labels_and_eligibility,source_group_summary:a.source_group_summary},null,1))+'</p>';
  $('audit_box').innerHTML=h;
})();
</script></body></html>'''


def main():
    # use existing cases/assets; data build
    data = build_data()
    html_path = OUT / "workbench_14195.html"
    html_path.write_text(HTML, encoding="utf-8")
    # validate static src + dynamic case assets exists
    srcs = re.findall(r'src="([^"]+)"', HTML)
    missing = [s for s in srcs if s and not s.startswith("data:") and not s.startswith("${") and not (OUT / s).exists()]
    missing += [s for s in re.findall(r'src="(workbench_14195_assets/[^"]+)"', HTML) if not (OUT / s).exists()]
    case_assets = []
    for c in data["cases"]:
        for k, p in c["assets"].items():
            case_assets.append(p)
            if not (OUT / p).exists(): missing.append(p)
    # zip: html + assets + figures
    zpath = OUT / "workbench_14195.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(html_path, "workbench_14195.html")
        for fp in sorted((OUT / "workbench_14195_assets").rglob("*")):
            if fp.is_file(): z.write(fp, str(fp.relative_to(OUT)))
        for fp in sorted((OUT / "figures").glob("*.png")):
            z.write(fp, str(fp.relative_to(OUT)))
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (OUT / "workbench_14195.zip.sha256").write_text(f"{sha}  workbench_14195.zip\n", encoding="utf-8")
    info = {
        "html": str(html_path), "html_bytes": html_path.stat().st_size,
        "zip_bytes": zpath.stat().st_size, "zip_sha256": sha,
        "static_src_refs": len(srcs), "case_assets": len(case_assets),
        "missing": sorted(set(missing)),
        "data_js_bytes": sum((DATA_DIR / f).stat().st_size for f in ["wb_data.js", "wb_candidates_0.js", "wb_candidates_1.js", "wb_candidates_2.js"]),
        "data_js_files": ["wb_data.js", "wb_candidates_0.js", "wb_candidates_1.js", "wb_candidates_2.js"],
        "n_cases": len(data["cases"]), "n_candidates": len(data["candidates"]), "n_samples": len(data["samples"]),
    }
    (OUT / "workbench_14195_build.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
