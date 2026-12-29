#!/usr/bin/env python3
"""§14.203 build full J FakeShield review workbench (review_j/index.html),
J overlays, integrity file and independent ZIP (page/data + J masks/overlays;
original images/GT reused via relative path to original seven-group workbench)."""
from __future__ import annotations
import collections, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J

SEVEN_REL = "../../benchmark2000_formal_14200/review/workbench"
GROUPS10 = J.GROUPS10


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()


def make_overlay(img_path, mask_path, out_path, max_side=768):
    base = Image.open(img_path).convert("RGB")
    mask = Image.open(mask_path).convert("L")
    if mask.size != base.size:
        mask = mask.resize(base.size, Image.NEAREST)
    arr = np.asarray(base).astype(np.float32)
    m = np.asarray(mask) > 0
    red = np.array([255.0, 32.0, 32.0], dtype=np.float32)
    arr[m] = arr[m] * 0.45 + red * 0.55
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    w, h = out.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        out = out.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, format="JPEG", quality=80)


APP_JS = r"""
'use strict';
const FLAG_LABELS = {
  j_false_positive_real: '真实照片误报(J Fake)',
  j_miss_fake_overall: 'Fake漏检(J Real/UNPARSEABLE)',
  j_false_positive_local: '局部误报(非篡改产生掩码)',
  j_miss_local_text: '局部漏检(DTE文字未篡改)',
  j_miss_local_mask: '局部漏检(掩码非Tampered)',
  j_unparseable: 'J UNPARSEABLE',
  j_route_mismatch: '路由不一致',
  j_skip_but_text_positive: '跳过但文字阳性',
  j_enter_but_text_negative: '进入定位但文字阴性',
  j_loc_valid_nonempty_mask: '定位有效非空掩码',
  j_loc_empty_mask: '空掩码',
  j_loc_no_seg: '无有效[SEG]',
  j_loc_inference_failed: '定位推理失败',
  j_loc_postprocess_failed: '后处理失败',
  j_loc_skipped_official: '官方跳过定位',
  j_loc_failure: '定位失败/空/无SEG',
  j_expl_valid: '解释有效(代理)',
  j_expl_label_only: '仅标签(代理)',
  j_expl_missing_object: '缺对象(代理)',
  j_expl_missing_spatial: '缺位置(代理)',
  j_expl_missing_evidence: '缺依据(代理)',
  j_expl_abnormal: '异常字符',
  j_expl_repetition: '重复文本',
  j_expl_truncated: '达1024上限',
  j_expl_contradiction: '结论-解释矛盾',
  j_expl_mask_inconsistent: '解释-掩码不一致(代理)',
  j_expl_any_anomaly: '解释异常任一',
  j_vs_G_disagree: 'J与G分歧',
  j_correct_G_wrong: 'J对G错',
  j_wrong_G_correct: 'J错G对',
  j_correct_I_wrong: 'J对I错',
  j_wrong_I_correct: 'J错I对',
  j_iou_lt_0_1: 'mask IoU<0.1',
  j_iou_ge_0_1: 'mask IoU>=0.1',
  j_iou_ge_0_5: 'mask IoU>=0.5'
};
function sampleMatches(s, f) {
  f = f || {};
  if (f.search) { const q = String(f.search).trim().toLowerCase(); if (q && !String(s.sample_id).toLowerCase().includes(q)) return false; }
  if (f.dataset && s.dataset !== f.dataset) return false;
  if (f.module && s.module !== f.module) return false;
  if (f.truthGroup && s.truth_group !== f.truthGroup) return false;
  if (f.content && s.content_class !== f.content) return false;
  if (f.era && s.era_bin !== f.era) return false;
  if (f.truthOverall && s.truth_overall !== f.truthOverall) return false;
  if (f.truthLocal && s.truth_local !== f.truthLocal) return false;
  if (f.jOverall && s.J_formal_overall !== f.jOverall) return false;
  if (f.jLocStatus && s.J_loc_status !== f.jLocStatus) return false;
  if (f.jRoute && s.J_route_mismatch_type !== f.jRoute) return false;
  if (f.jDtg && s.J_dtg_name !== f.jDtg) return false;
  if (f.hOverall && s.H_formal_overall !== f.hOverall) return false;
  if (f.gOverall && s.G_formal_overall !== f.gOverall) return false;
  if (f.fOverall && s.F_formal_overall !== f.fOverall) return false;
  if (f.flag && (!Array.isArray(s.flags) || !s.flags.includes(f.flag))) return false;
  if (f.iou) {
    const raw = s.J_iou_mask;
    const has = raw !== null && raw !== undefined && raw !== '' && !Number.isNaN(Number(raw));
    if (f.iou === 'no_gt') { if (has) return false; }
    else {
      if (!has) return false;
      const x = Number(raw);
      if (f.iou === 'hit_mask' && !(x >= 0.1)) return false;
      if (f.iou === 'miss_mask' && !(x < 0.1)) return false;
      if (f.iou === 'ge0_5' && !(x >= 0.5)) return false;
      if (f.iou === 'lt0_1' && !(x < 0.1)) return false;
    }
  }
  if (f.expl) {
    const r = s.J_explanation_row;
    if (f.expl === 'valid' && !(r && r.valid)) return false;
    if (f.expl === 'label_only' && !(r && r.label_only)) return false;
    if (f.expl === 'missing_object' && !(r && !r.object)) return false;
    if (f.expl === 'missing_spatial' && !(r && !r.spatial)) return false;
    if (f.expl === 'missing_evidence' && !(r && !r.evidence)) return false;
    if (f.expl === 'abnormal' && !(r && r.abnormal)) return false;
    if (f.expl === 'repetition' && !(r && r.repetition)) return false;
    if (f.expl === 'contradiction' && !(r && r.contradiction)) return false;
  }
  return true;
}
function applyFilters(list, f) { return list.filter(s => sampleMatches(s, f)); }
function paginate(list, page, pageSize) {
  page = Math.max(1, page|0); pageSize = Math.max(1, pageSize|0);
  const pages = Math.max(1, Math.ceil(list.length / pageSize)); page = Math.min(page, pages);
  const start = (page - 1) * pageSize;
  return {page, pages, pageSize, total: list.length, items: list.slice(start, start + pageSize)};
}
function computeSummary(list) {
  const byTruth = {}, byJ = {}, byLoc = {}, flags = {};
  for (const s of list) {
    byTruth[s.truth_overall] = (byTruth[s.truth_overall]||0)+1;
    byJ[s.J_formal_overall] = (byJ[s.J_formal_overall]||0)+1;
    byLoc[s.J_loc_status] = (byLoc[s.J_loc_status]||0)+1;
    for (const fl of (s.flags||[])) flags[fl] = (flags[fl]||0)+1;
  }
  return {n:list.length, byTruth, byJ, byLoc, flags};
}
if (typeof module !== 'undefined' && module.exports) module.exports = {sampleMatches, applyFilters, paginate, computeSummary, FLAG_LABELS};
if (typeof document !== 'undefined') {
  const state = {all: [], filtered: [], page: 1, pageSize: 24, base: '../../benchmark2000_formal_14200/review/workbench', cache: {}};
  function esc(v) { return String(v===null||v===undefined?'':v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function cls(v) { if (!v) return 'na'; if (v === 'SYSTEM_FAILURE' || v === 'UNPARSEABLE') return 'sf'; if (v === 'Uncertain') return 'warn'; return 'ok'; }
  function fill(id, arr, label) { const el = document.getElementById(id); el.innerHTML = `<option value="">${label}：全部</option>` + arr.map(x => `<option value="${esc(x)}">${esc(x)}</option>`).join(''); }
  function init() {
    fetch('data/samples_index.json').then(r => r.json()).then(list => {
      state.all = list;
      fetch('data/meta.json').then(r => r.json()).then(m => { if (m.seven_group_workbench_base) state.base = m.seven_group_workbench_base; }).catch(()=>{}).finally(() => {
        const uniq = k => [...new Set(state.all.map(s => s[k]).filter(x => x !== null && x !== undefined && x !== '')).sort()];
        fill('f_dataset', uniq('dataset'), '数据集'); fill('f_module', uniq('module'), '模块');
        fill('f_truth_g', uniq('truth_group'), '真值组'); fill('f_content', uniq('content_class'), '内容');
        fill('f_era', uniq('era_bin'), '年代'); fill('f_truth_o', uniq('truth_overall'), '真值总体');
        fill('f_truth_l', uniq('truth_local'), '真值局部'); fill('f_j_o', uniq('J_formal_overall'), 'J总体');
        fill('f_j_loc', uniq('J_loc_status'), 'J定位状态'); fill('f_j_route', uniq('J_route_mismatch_type'), 'J路由');
        fill('f_j_dtg', uniq('J_dtg_name'), 'DTG'); fill('f_h_o', uniq('H_formal_overall'), 'H总体');
        fill('f_g_o', uniq('G_formal_overall'), 'G总体'); fill('f_f_o', uniq('F_formal_overall'), 'F总体');
        const fl = document.getElementById('f_flag');
        fl.innerHTML = '<option value="">标记：全部</option>' + Object.keys(FLAG_LABELS).map(k => `<option value="${k}">${esc(FLAG_LABELS[k])}</option>`).join('');
        ['f_search','f_dataset','f_module','f_truth_g','f_content','f_era','f_truth_o','f_truth_l','f_j_o','f_j_loc','f_j_route','f_j_dtg','f_h_o','f_g_o','f_f_o','f_flag','f_iou','f_expl'].forEach(id => {
          const el = document.getElementById(id); if (!el) return;
          el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', () => { state.page = 1; render(); });
        });
        document.getElementById('f_pagesize').onchange = e => { state.pageSize = parseInt(e.target.value, 10)||24; state.page = 1; render(); };
        render();
      });
    });
  }
  function readFilters() {
    return {search: document.getElementById('f_search').value, dataset: document.getElementById('f_dataset').value,
      module: document.getElementById('f_module').value, truthGroup: document.getElementById('f_truth_g').value,
      content: document.getElementById('f_content').value, era: document.getElementById('f_era').value,
      truthOverall: document.getElementById('f_truth_o').value, truthLocal: document.getElementById('f_truth_l').value,
      jOverall: document.getElementById('f_j_o').value, jLocStatus: document.getElementById('f_j_loc').value,
      jRoute: document.getElementById('f_j_route').value, jDtg: document.getElementById('f_j_dtg').value,
      hOverall: document.getElementById('f_h_o').value, gOverall: document.getElementById('f_g_o').value,
      fOverall: document.getElementById('f_f_o').value, flag: document.getElementById('f_flag').value,
      iou: document.getElementById('f_iou').value, expl: document.getElementById('f_expl').value};
  }
  function card(s) {
    const base = state.base;
    const chip = (n, v) => `<span class="chip ${cls(v)}">${n}:${esc(v||'—')}</span>`;
    const chips = chip('J总', s.J_formal_overall) + chip('J局', s.J_loc_status) + chip('H', s.H_formal_overall) + chip('F', s.F_formal_overall) + chip('G', s.G_formal_overall) + chip('I', s.I_formal_overall);
    const flags = (s.flags||[]).slice(0,5).map(f => `<span class="flag">${esc(FLAG_LABELS[f]||f)}</span>`).join('');
    const iou = (s.J_iou_mask !== null && s.J_iou_mask !== undefined && s.J_iou_mask !== '') ? `IoU ${esc(s.J_iou_mask)}` : '';
    return `<article class="card" data-sid="${esc(s.sample_id)}">
      <div class="thumb" data-sid="${esc(s.sample_id)}"><img loading="lazy" decoding="async" src="${esc(base)}/assets/thumbs/${esc(s.sample_id)}.jpg" onerror="this.style.opacity=.15"></div>
      <div class="body"><div class="sid">${esc(s.sample_id)} <span class="muted">b${esc(s.batch)}·#${esc(s.order)} ${iou}</span></div>
      <div class="meta">${esc(s.dataset)} · ${esc(s.module)} · ${esc(s.content_class)}</div>
      <div class="truth">真值 <b>${esc(s.truth_overall)}</b> / <b>${esc(s.truth_local)}</b> · 组${esc(s.truth_group)} · DTG:${esc(s.J_dtg_name)}</div>
      <div class="chips">${chips}</div><div class="flags">${flags}</div>
      <button class="detail-btn" data-sid="${esc(s.sample_id)}">查看 J FakeShield + 对照</button></div></article>`;
  }
  function render() {
    const f = readFilters(); state.filtered = applyFilters(state.all, f);
    const pg = paginate(state.filtered, state.page, state.pageSize); state.page = pg.page;
    const sm = computeSummary(state.filtered);
    document.getElementById('summary').innerHTML = `筛选后 <b>${sm.n}</b>/${state.all.length} · 真值 ${Object.entries(sm.byTruth).map(([k,v])=>k+' '+v).join('/')} · J总体 ${Object.entries(sm.byJ).map(([k,v])=>k+' '+v).join('/')}<br><span class="muted">${Object.entries(sm.flags).sort((a,b)=>b[1]-a[1]).slice(0,10).map(([k,v])=>esc(FLAG_LABELS[k]||k)+' '+v).join(' · ')}</span>`;
    document.getElementById('grid').innerHTML = pg.items.map(card).join('');
    document.getElementById('pager').innerHTML = `<button id="prev">上一页</button> 第 ${pg.page}/${pg.pages} 页 · ${pg.total} 图 <button id="next">下一页</button>`;
    document.getElementById('prev').onclick = () => { if (state.page > 1) { state.page--; render(); } };
    document.getElementById('next').onclick = () => { if (state.page < pg.pages) { state.page++; render(); } };
    document.querySelectorAll('.detail-btn').forEach(b => b.onclick = () => openDetail(b.dataset.sid));
    document.querySelectorAll('.thumb').forEach(t => t.onclick = () => openDetail(t.dataset.sid));
  }
  function pretty(o) { return esc(JSON.stringify(o, null, 1)); }
  async function openDetail(sid) {
    const modal = document.getElementById('modal'); modal.style.display = 'flex';
    document.getElementById('detail').innerHTML = '<p class="loading">加载 FakeShield 原始记录与 A–J 对照…</p>';
    try {
      if (!state.cache[sid]) {
        const [j, ag] = await Promise.all([
          fetch('data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()),
          fetch(state.base + '/data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()).catch(() => null)
        ]);
        state.cache[sid] = {j, ag};
      }
      const {j, ag} = state.cache[sid]; const base = state.base; const t = j.truth;
      let x = `<div class="modal-head"><div><b>${esc(sid)}</b> · ${esc(t.dataset)} · 真值 ${esc(t.truth_overall)}/${esc(t.truth_local)} · 组${esc(t.truth_group)} · ${esc(t.content_class)} · ${esc(t.edit_method)} · mask=${esc(t.mask_kind)}</div><button id="close">关闭 ✕</button></div>`;
      x += `<div class="gallery">`;
      x += `<figure><a href="${base}/assets/images/${sid}.jpg" target="_blank"><img loading="lazy" src="${base}/assets/images/${sid}.jpg"></a><figcaption>原图（复用原七组工作台）</figcaption></figure>`;
      if (j.gt_overlay_rel) x += `<figure><a href="${j.gt_overlay_rel}" target="_blank"><img loading="lazy" src="${j.gt_overlay_rel}"></a><figcaption>GT掩码叠加</figcaption></figure>`;
      if (j.gt_mask_rel) x += `<figure><a href="${j.gt_mask_rel}" target="_blank"><img loading="lazy" src="${j.gt_mask_rel}"></a><figcaption>GT掩码</figcaption></figure>`;
      if (j.J_mask_rel) x += `<figure><a href="${j.J_mask_rel}" target="_blank"><img loading="lazy" src="${j.J_mask_rel}"></a><figcaption>J FakeShield预测掩码</figcaption></figure>`;
      if (j.J_overlay_rel) x += `<figure><a href="${j.J_overlay_rel}" target="_blank"><img loading="lazy" src="${j.J_overlay_rel}"></a><figcaption>J预测掩码叠加</figcaption></figure>`;
      x += `</div>`;
      const jd = j.J;
      x += `<h3>J FakeShield 检测与解释（DTE-FDM + DTG）</h3><div class="panel"><p><b>DTG：</b>${esc(jd.dtg && jd.dtg.label_name)} label=${esc(jd.dtg && jd.dtg.label)} probs=${esc(JSON.stringify(jd.dtg && jd.dtg.probs))} · seed=${esc(jd.seed)} · tokens=${esc(jd.generated_token_count)} · elapsed=${esc(jd.elapsed_s)}s · peakVRAM=${esc(jd.peak_vram_reserved_gb)}GB</p><p><b>实际输入问题：</b><code>${esc(jd.actual_question)}</code></p><p><b>解析：</b>${esc((jd.parsed||{}).unified_overall)} / ${esc((jd.parsed||{}).dte_tamper_status)} rule=${esc((jd.parsed||{}).parse_rule)} status=${esc((jd.parsed||{}).parse_status)} contradiction=${esc((jd.parsed||{}).contradiction_flag)} route=${esc((jd.route||{}).route_action)}/${esc((jd.route||{}).route_mismatch_type)}</p><p><b>解释代理：</b>valid=${esc((jd.explanation_proxy||{}).valid_explanation_rule)} label_only=${esc((jd.explanation_proxy||{}).label_only_rule)} object=${esc(JSON.stringify((jd.explanation_proxy||{}).object_terms_proxy))} spatial=${esc(JSON.stringify((jd.explanation_proxy||{}).spatial_terms_proxy))} evidence=${esc(JSON.stringify((jd.explanation_proxy||{}).evidence_terms_proxy))}</p><pre>${esc(jd.raw_output)}</pre></div>`;
      const lo = jd.loc || {};
      x += `<h3>J MFLM 局部定位（官方无框路径）</h3><div class="panel"><p><b>状态：</b>${esc(lo.status)} · question_seed=${esc(lo.question_seed)} · seg_count=${esc(lo.seg_count)} pred_masks_n=${esc(lo.pred_masks_n)} · input_size=${esc(JSON.stringify(lo.input_size_wh))} mask_size=${esc(JSON.stringify(lo.mask_size_wh))} area_ratio=${esc(lo.pred_area_ratio)} bbox1000=${esc(JSON.stringify(lo.pred_bbox_norm_1000))} · elapsed=${esc(lo.elapsed_s)}s peakVRAM=${esc(lo.peak_vram_reserved_gb)}GB error=${esc(lo.error)}</p><p><b>定位问题：</b><code>${esc(lo.question)}</code></p><p><b>输入DTE原始描述：</b><code>${esc(lo.input_description)}</code></p><pre>${esc(lo.raw_output)}</pre><p><b>冻结GT比对指标：</b>${esc(JSON.stringify(j.localization_metrics||{}))}</p></div>`;
      x += `<h3>G 自主深判 / I FakeVLM / H 裸Qwen / F 自主快判 并列</h3><div class="panel"><p><b>G：</b>${esc((j.G||{}).formal_overall)}/${esc((j.G||{}).formal_local)}</p><pre>${esc((j.G||{}).report_text)}</pre><details><summary>G synthesis</summary><pre>${esc((j.G||{}).synthesis_text)}</pre></details><p><b>I FakeVLM：</b>${esc((j.I||{}).formal_overall)} · sens=${esc((j.I||{}).sens_label)} · outcome=${esc((j.I||{}).outcome_category)}</p><pre>${esc((j.I||{}).response_official || (j.I||{}).generated_text)}</pre><p><b>H 裸Qwen：</b>${esc((j.H||{}).formal_overall)}/${esc((j.H||{}).formal_local)}</p><pre>${esc((j.H||{}).report)}</pre><details><summary>H raw</summary><pre>${esc((j.H||{}).output_raw)}</pre></details><p><b>F：</b>${esc((j.F||{}).formal_overall)}</p><pre>${esc((j.F||{}).report_text)}</pre></div>`;
      x += `<h3>A–J 结论并排</h3><table><thead><tr><th>组</th><th>formal总体</th><th>raw总体</th><th>formal局部</th><th>raw局部</th></tr></thead><tbody>`;
      for (const g of Object.keys(j.groups||{})) {
        const r = (j.groups||{})[g] || {};
        x += `<tr><td>${esc(g)}</td><td class="${cls(r.formal_overall)}">${esc(r.formal_overall ?? '—')}</td><td>${esc(r.raw_overall ?? '—')}</td><td class="${cls(r.formal_local)}">${esc(r.formal_local ?? '—')}</td><td>${esc(r.raw_local ?? '—')}</td></tr>`;
      }
      x += `</tbody></table>`;
      if (ag) {
        x += `<h3>原七组工作台完整详情（复用原工作台数据）</h3><details><summary>展开原七组完整对话/证据/记录</summary><pre>${pretty({sample_id: sid, groups: Object.keys(ag.groups||{})})}</pre>${Object.keys(ag.groups||{}).map(g => `<details><summary>${esc(g)}</summary><pre>${pretty(ag.groups[g])}</pre></details>`).join('')}</details>`;
      } else x += `<p class="warn">未读取原七组工作台详情（需保持相对路径 ${esc(base)}）。</p>`;
      document.getElementById('detail').innerHTML = x;
      document.getElementById('close').onclick = () => { modal.style.display = 'none'; document.getElementById('detail').innerHTML = ''; };
    } catch (err) { document.getElementById('detail').innerHTML = '<p class="loading">加载失败: ' + esc(err.message) + '</p>'; }
  }
  window.addEventListener('DOMContentLoaded', init);
}
"""

CSS = """body{margin:0;font-family:system-ui,sans-serif;background:#f5f6f8;color:#1d2733}header{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid #d9dee5;padding:10px 16px;max-height:44vh;overflow:auto}h1{margin:0 0 4px;font-size:18px}.muted,.loading{color:#66717f;font-size:12px}.filters{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.filters input,.filters select,.filters button{font-size:11px;padding:3px 5px;border:1px solid #cfd6df;border-radius:4px;background:#fff}#summary{font-size:12px;margin-top:6px;line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;padding:12px 16px}.card{background:#fff;border:1px solid #d9dee5;border-radius:8px;overflow:hidden}.thumb{height:160px;background:#eef1f5;display:flex;align-items:center;justify-content:center;cursor:pointer}.thumb img{max-width:100%;max-height:100%;object-fit:contain}.body{padding:8px;font-size:12px;display:flex;flex-direction:column;gap:4px}.sid{font-weight:600}.chips{display:flex;flex-wrap:wrap;gap:3px}.chip{font-size:10px;padding:1px 4px;border:1px solid #cfd6df;border-radius:3px}.chip.ok{background:#e8f6ec}.chip.warn{background:#fff6df}.chip.sf{background:#e7e2f7}.chip.na{opacity:.55}.flags{display:flex;flex-wrap:wrap;gap:3px}.flag{font-size:10px;background:#f0f3f8;border:1px solid #d0d8e2;border-radius:3px;padding:1px 4px}.detail-btn{font-size:12px;padding:4px;border:1px solid #9db3cc;background:#f3f7fc;border-radius:5px;cursor:pointer}.pager{display:flex;justify-content:center;gap:10px;align-items:center;padding:8px;font-size:13px}#modal{display:none;position:fixed;inset:0;z-index:50;background:rgba(15,20,28,.55);align-items:flex-start;justify-content:center;padding:16px}.modal-box{background:#fff;width:min(1500px,98vw);max-height:94vh;overflow:auto;border-radius:10px;padding:12px 14px}.modal-head{display:flex;justify-content:space-between;align-items:center;font-size:13px;border-bottom:1px solid #dfe4ea;padding-bottom:5px}.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px;margin:8px 0}.gallery figure{margin:0;border:1px solid #dfe4ea;padding:4px;border-radius:6px}.gallery img{width:100%;height:170px;object-fit:contain;background:#f0f2f5}.gallery figcaption{font-size:11px;text-align:center;color:#5a6572}.panel{border:1px solid #dfe4ea;border-radius:6px;padding:6px;margin:6px 0}pre{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f7f9fb;border:1px solid #e7ebf0;border-radius:4px;padding:6px;max-height:320px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:11px}td,th{border:1px solid #dfe4ea;padding:4px}td.ok{background:#e8f6ec}td.warn{background:#fff6df}td.sf{background:#e7e2f7}td.na{color:#8b98a8}"""

INDEX = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>§14.203 J FakeShield vs A–I 对照审核工作台</title><link rel="stylesheet" href="style.css"></head><body>
<header><h1>§14.203 J 组 FakeShield 检测/解释/定位 vs A–I 对照审核工作台</h1>
<div class="muted">原图/GT/原七组详情复用原工作台相对路径；J预测掩码/叠加位于localization/；支持数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧筛选；自动结果非人工审核；FakeShield仅原生无框兼容实现。</div>
<div class="filters"><input id="f_search" placeholder="sample_id搜索"><select id="f_dataset"></select><select id="f_module"></select><select id="f_truth_g"></select><select id="f_content"></select><select id="f_era"></select><select id="f_truth_o"></select><select id="f_truth_l"></select><select id="f_j_o"></select><select id="f_j_loc"></select><select id="f_j_route"></select><select id="f_j_dtg"></select><select id="f_h_o"></select><select id="f_g_o"></select><select id="f_f_o"></select><select id="f_flag"></select><select id="f_iou"><option value="">IoU:全部</option><option value="hit_mask">IoU>=0.1</option><option value="miss_mask">IoU&lt;0.1</option><option value="ge0_5">IoU>=0.5</option><option value="lt0_1">IoU&lt;0.1(同miss)</option><option value="no_gt">无GT/Not tampered</option></select><select id="f_expl"><option value="">解释:全部</option><option value="valid">有效解释(代理)</option><option value="label_only">仅标签(代理)</option><option value="missing_object">缺对象(代理)</option><option value="missing_spatial">缺位置(代理)</option><option value="missing_evidence">缺依据(代理)</option><option value="abnormal">异常字符</option><option value="repetition">重复</option><option value="contradiction">矛盾</option></select><select id="f_pagesize"><option value="12">12/页</option><option value="24" selected>24/页</option><option value="48">48/页</option><option value="96">96/页</option></select><a href="batch001.html" style="font-size:11px;margin-left:6px">batch001验收页</a><a href="../benchmark2000_j_review_14203.zip" style="font-size:11px;margin-left:6px">J审核ZIP</a></div><div id="summary"></div></header>
<main><div class="pager" id="pager"></div><div class="grid" id="grid"></div></main>
<div id="modal"><div class="modal-box"><div id="detail"></div></div></div><script src="app.js"></script></body></html>"""


def main():
    J.ensure_dirs()
    OUT = J.REVIEW
    (OUT / "data/sample").mkdir(parents=True, exist_ok=True)
    per = J.jload(J.ANALYSIS / "per_image_comparison.json", [])
    if len(per) != 2000: raise SystemExit(f"need 2000 J comparison rows, got {len(per)}")
    loc_per = {r["sample_id"]: r for r in (J.jload(J.ANALYSIS / "localization_per_image.json", []) or [])}
    truth = J.load_truth_dict()
    det_by, _ = J.load_records("detection")
    loc_by, _ = J.load_records("localization")
    ag_long = {}
    for r in (J.jload(J.AG_ANALYSIS / "per_image_long.json", []) or []):
        if r.get("group") in ("F_fast", "G_auto_deep"):
            ag_long[(r["group"], r["sample_id"])] = r
    old_wb = J.AG_REVIEW
    index = []
    missing = []
    overlay_built = 0
    for p in per:
        sid = p["sample_id"]; t = truth.get(sid) or {}
        dr = det_by.get(sid) or {}; lr = loc_by.get(sid) or {}
        ip = dr.get("parsed") or {}; ep = dr.get("explanation_proxy") or {}; dg = dr.get("diagnostics") or {}
        route = dr.get("route") or {}
        lm = loc_per.get(sid) or {}
        mask_path = lr.get("pred_mask_path")
        mask_exists = bool(mask_path and (J.ROOT / mask_path).exists())
        overlay_path = J.OVERLAYS / f"{sid}.jpg"
        if mask_exists and (lr.get("status") == "valid_nonempty_mask"):
            try:
                make_overlay(J.DATA / t["image"], J.ROOT / mask_path, overlay_path)
                overlay_built += 1
            except Exception as exc:
                missing.append(f"overlay_build:{sid}:{exc}")
        j_overall = p.get("J_formal_overall"); j_loc = p.get("J_loc_status")
        j_text = p.get("J_dte_local_text")
        flags = []
        if t.get("truth_overall") == "Real" and j_overall == "Fake": flags.append("j_false_positive_real")
        if t.get("truth_overall") == "Fake" and j_overall != "Fake": flags.append("j_miss_fake_overall")
        if t.get("truth_local") == "Not tampered" and j_loc == "valid_nonempty_mask": flags.append("j_false_positive_local")
        if t.get("truth_local") == "Tampered" and j_text == "Not tampered": flags.append("j_miss_local_text")
        if t.get("truth_local") == "Tampered" and p.get("J_local_mask_strict_pred") != "Tampered": flags.append("j_miss_local_mask")
        if j_overall == "UNPARSEABLE": flags.append("j_unparseable")
        rmt = p.get("J_route_mismatch_type")
        if rmt in ("entered_but_text_negative", "skip_but_text_positive", "entered_unparseable", "skip_unparseable"):
            flags.append("j_route_mismatch")
        if rmt == "skip_but_text_positive": flags.append("j_skip_but_text_positive")
        if rmt == "entered_but_text_negative": flags.append("j_enter_but_text_negative")
        if j_loc == "valid_nonempty_mask": flags.append("j_loc_valid_nonempty_mask")
        if j_loc == "empty_mask": flags.append("j_loc_empty_mask")
        if j_loc == "no_seg_no_valid_seg": flags.append("j_loc_no_seg")
        if j_loc == "localization_inference_failed": flags.append("j_loc_inference_failed")
        if j_loc == "postprocess_failed": flags.append("j_loc_postprocess_failed")
        if j_loc == "skipped_official_not_tampered": flags.append("j_loc_skipped_official")
        if j_loc in ("empty_mask", "no_seg_no_valid_seg", "localization_inference_failed", "postprocess_failed"):
            flags.append("j_loc_failure")
        if ep.get("valid_explanation_rule"): flags.append("j_expl_valid")
        if ep.get("label_only_rule"): flags.append("j_expl_label_only")
        if not ep.get("object_mention_proxy"): flags.append("j_expl_missing_object")
        if not ep.get("spatial_location_proxy"): flags.append("j_expl_missing_spatial")
        if not ep.get("specific_evidence_proxy"): flags.append("j_expl_missing_evidence")
        if dg.get("abnormal_char_flag"): flags.append("j_expl_abnormal")
        if dg.get("repetition_flag"): flags.append("j_expl_repetition")
        if p.get("J_truncated"): flags.append("j_expl_truncated")
        if ip.get("contradiction_flag") or ep.get("detection_explanation_contradiction"): flags.append("j_expl_contradiction")
        pos_no_mask = (j_overall == "Fake" and j_loc != "valid_nonempty_mask")
        neg_with_mask = (j_overall == "Real" and j_loc == "valid_nonempty_mask")
        if pos_no_mask or neg_with_mask: flags.append("j_expl_mask_inconsistent")
        expl_anomaly = any(f in flags for f in ("j_expl_label_only", "j_expl_missing_object", "j_expl_missing_spatial",
                                                "j_expl_missing_evidence", "j_expl_abnormal", "j_expl_repetition",
                                                "j_expl_truncated", "j_expl_contradiction", "j_expl_mask_inconsistent"))
        if expl_anomaly: flags.append("j_expl_any_anomaly")
        if p.get("J_vs_G_disagreement"): flags.append("j_vs_G_disagree")
        g_lab = p.get("G_auto_deep__formal_overall")
        if (j_overall or "UNPARSEABLE") == t.get("truth_overall") and g_lab != t.get("truth_overall"): flags.append("j_correct_G_wrong")
        if (j_overall or "UNPARSEABLE") != t.get("truth_overall") and g_lab == t.get("truth_overall"): flags.append("j_wrong_G_correct")
        i_lab = p.get("I_fakevlm__formal_overall")
        if (j_overall or "UNPARSEABLE") == t.get("truth_overall") and i_lab != t.get("truth_overall"): flags.append("j_correct_I_wrong")
        if (j_overall or "UNPARSEABLE") != t.get("truth_overall") and i_lab == t.get("truth_overall"): flags.append("j_wrong_I_correct")
        iou = p.get("J_iou_mask")
        if iou is not None and iou != "":
            x = float(iou)
            if x < 0.1: flags.append("j_iou_lt_0_1")
            else: flags.append("j_iou_ge_0_1")
            if x >= 0.5: flags.append("j_iou_ge_0_5")
        # detail
        groups = {}
        for g in GROUPS10:
            if g == "J_fakeshield":
                groups[g] = {"formal_overall": j_overall, "raw_overall": j_overall,
                             "formal_local": p.get("J_local_mask_strict_pred"), "raw_local": p.get("J_local_mask_strict_pred")}
            else:
                groups[g] = {"formal_overall": p.get(f"{g}__formal_overall"), "raw_overall": p.get(f"{g}__raw_overall"),
                             "formal_local": p.get(f"{g}__formal_local"), "raw_local": p.get(f"{g}__raw_local")}
        frow = ag_long.get(("F_fast", sid), {}); grow = ag_long.get(("G_auto_deep", sid), {})
        # build relative refs
        img_rel = f"{SEVEN_REL}/assets/images/{sid}.jpg"
        thumb_rel = f"{SEVEN_REL}/assets/thumbs/{sid}.jpg"
        gt_mask_rel = f"{SEVEN_REL}/assets/masks/{sid}.png" if t.get("mask_rel") else None
        gt_ov_rel = f"{SEVEN_REL}/assets/overlays/{sid}.jpg" if t.get("mask_rel") else None
        J_mask_rel = ("../" + "/".join(Path(mask_path).parts[-3:])) if mask_exists else None
        J_ov_rel = f"../localization/overlays/{sid}.jpg" if (mask_exists and overlay_path.exists()) else None
        if not (old_wb / f"assets/images/{sid}.jpg").exists(): missing.append(f"image:{sid}")
        if not (old_wb / f"assets/thumbs/{sid}.jpg").exists(): missing.append(f"thumb:{sid}")
        if t.get("mask_rel"):
            if not (old_wb / f"assets/masks/{sid}.png").exists(): missing.append(f"gt_mask:{sid}")
            if not (old_wb / f"assets/overlays/{sid}.jpg").exists(): missing.append(f"gt_overlay:{sid}")
        if mask_exists and not (J.ROOT / mask_path).exists(): missing.append(f"jmask:{sid}")
        detail = {
            "sample_id": sid, "truth": {k: t.get(k) for k in ("sample_id", "dataset", "module", "truth_group",
                                                             "truth_overall", "truth_local", "content_class", "content_label",
                                                             "era_bin", "edit_method", "generator", "mask_kind",
                                                             "mask_area_ratio", "mask_subsets", "localization_primary_metric_eligible",
                                                             "history_unseen_dataset")},
            "gt_mask_rel": gt_mask_rel, "gt_overlay_rel": gt_ov_rel, "J_mask_rel": J_mask_rel, "J_overlay_rel": J_ov_rel,
            "J": {"dtg": dr.get("dtg"), "actual_question": dr.get("actual_question"),
                  "raw_output": dr.get("raw_output"), "parsed": ip, "explanation_proxy": ep,
                  "diagnostics": dg, "route": route, "seed": dr.get("seed"),
                  "generated_token_count": dr.get("generated_token_count"), "elapsed_s": dr.get("elapsed_s"),
                  "peak_vram_reserved_gb": dr.get("peak_vram_reserved_gb"),
                  "loc": {"status": lr.get("status"), "inference_run": lr.get("inference_run"),
                          "question": lr.get("question"), "question_seed": lr.get("question_seed"),
                          "input_description": lr.get("localization_input_description"),
                          "raw_output": lr.get("raw_output"), "seg_count": lr.get("seg_count"),
                          "pred_masks_n": lr.get("pred_masks_n"), "error": lr.get("error"),
                          "input_size_wh": lr.get("input_image_size_wh"), "mask_size_wh": lr.get("pred_mask_size_wh"),
                          "pred_area_px": lr.get("pred_area_px"), "pred_area_ratio": lr.get("pred_area_ratio"),
                          "pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"),
                          "elapsed_s": lr.get("elapsed_s"), "peak_vram_reserved_gb": lr.get("peak_vram_reserved_gb")}},
            "localization_metrics": {k: lm.get(k) for k in ("iou_bbox", "iou_mask", "hit_bbox", "hit_mask",
                                                             "pixel_precision", "pixel_recall", "pixel_f1",
                                                             "predicted_any", "valid_nonempty_mask", "pred_area_ratio",
                                                             "pred_bbox_norm_1000", "entered_localization",
                                                             "official_skip_substring_present")} if lm else None,
            "H": {"formal_overall": p.get("H_qwen__formal_overall"), "formal_local": p.get("H_qwen__formal_local"),
                  "raw_overall": p.get("H_qwen__raw_overall"), "raw_local": p.get("H_qwen__raw_local"),
                  "parse_status": p.get("H_parse_status"), "failure_type": p.get("H_failure_type"),
                  "report": p.get("H_report"), "output_raw": p.get("H_output_raw"),
                  "elapsed_s": p.get("H_elapsed_s")},
            "I": {"formal_overall": p.get("I_fakevlm__formal_overall"), "sens_label": p.get("I_sens_label"),
                  "outcome_category": p.get("I_outcome_category"), "response_official": p.get("I_response_official"),
                  "generated_text": p.get("I_generated_text"), "explanation_present": p.get("I_explanation_present"),
                  "abnormal_char_flag": p.get("I_abnormal_char_flag"), "repetition_flag": p.get("I_repetition_flag"),
                  "reached_256_limit": p.get("I_reached_256_limit")},
            "G": {"formal_overall": p.get("G_auto_deep__formal_overall"), "formal_local": p.get("G_auto_deep__formal_local"),
                  "report_text": grow.get("report_text"), "synthesis_text": grow.get("synthesis_text")},
            "F": {"formal_overall": p.get("F_fast__formal_overall"), "report_text": frow.get("report_text")},
            "A": {"formal_overall": p.get("A_probe__formal_overall")},
            "B": {"formal_local": p.get("B_trufor__formal_local")},
            "C": {"formal_local": p.get("C_pim__formal_local"), "formal_overall": p.get("C_pim__formal_overall")},
            "D": {"formal_overall": p.get("D_fixed_dual__formal_overall"), "formal_local": p.get("D_fixed_dual__formal_local")},
            "E": {"formal_overall": p.get("E_fixed_triple__formal_overall"), "formal_local": p.get("E_fixed_triple__formal_local")},
            "groups": groups,
        }
        J.jwrite(OUT / "data/sample" / f"{sid}.json", detail)
        expl_row = {"valid": bool(ep.get("valid_explanation_rule")), "label_only": bool(ep.get("label_only_rule")),
                    "object": bool(ep.get("object_mention_proxy")), "spatial": bool(ep.get("spatial_location_proxy")),
                    "evidence": bool(ep.get("specific_evidence_proxy")), "abnormal": bool(dg.get("abnormal_char_flag")),
                    "repetition": bool(dg.get("repetition_flag")), "contradiction": bool(ip.get("contradiction_flag") or ep.get("detection_explanation_contradiction"))}
        idx = {
            "sample_id": sid, "batch": p.get("batch"), "order": p.get("order"),
            "dataset": p.get("dataset"), "module": p.get("module"), "truth_group": p.get("truth_group"),
            "truth_overall": p.get("truth_overall"), "truth_local": p.get("truth_local"),
            "content_class": p.get("content_class"), "content_label": p.get("content_label"),
            "era_bin": p.get("era_bin"), "edit_method": p.get("edit_method"), "generator": p.get("generator"),
            "mask_kind": p.get("mask_kind"), "mask_area_ratio": p.get("mask_area_ratio"),
            "localization_primary_metric_eligible": bool(p.get("localization_primary_metric_eligible")),
            "J_formal_overall": j_overall, "J_dte_tamper_status": p.get("J_dte_tamper_status"),
            "J_dte_local_text": j_text, "J_parse_rule": p.get("J_parse_rule"),
            "J_parse_status": p.get("J_parse_status"), "J_dtg_name": p.get("J_dtg_name"),
            "J_route_action": p.get("J_route_action"), "J_route_mismatch_type": rmt,
            "J_loc_status": j_loc, "J_iou_bbox": p.get("J_iou_bbox"), "J_iou_mask": p.get("J_iou_mask"),
            "J_hit_bbox": p.get("J_hit_bbox"), "J_hit_mask": p.get("J_hit_mask"),
            "J_pred_area_ratio": p.get("J_pred_area_ratio"),
            "J_valid_explanation_proxy": bool(ep.get("valid_explanation_rule")),
            "J_label_only_proxy": bool(ep.get("label_only_rule")),
            "J_explanation_row": expl_row,
            "H_formal_overall": p.get("H_qwen__formal_overall"), "F_formal_overall": p.get("F_fast__formal_overall"),
            "G_formal_overall": p.get("G_auto_deep__formal_overall"), "I_formal_overall": p.get("I_fakevlm__formal_overall"),
            "flags": sorted(set(flags)),
        }
        for g in J.AG_GROUPS:
            idx[g + "__formal_overall"] = p.get(f"{g}__formal_overall")
            idx[g + "__formal_local"] = p.get(f"{g}__formal_local")
        index.append(idx)
    J.jwrite(OUT / "data/samples_index.json", index)
    J.jwrite(OUT / "data/meta.json", {
        "schema": "benchmark2000_j_workbench_meta_14203/1", "generated_at": J.ts(),
        "n_samples": len(index), "seven_group_workbench_base": SEVEN_REL,
        "note": "独立J FakeShield工作台；原图/GT/原七组详情经相对路径复用原七组工作台；J预测掩码/叠加位于localization/；自动标记非人工审核；所有原始统计/规则代理字段明确标记。",
        "require_original_workbench_at": "sft_data/benchmark2000_formal_14200/review/workbench/",
        "assets_reused_not_duplicated": ["original images/thumbs", "GT masks/overlays", "original seven-group detail JSON"],
        "J_mask_dir": "localization/masks/", "J_overlay_dir": "localization/overlays/",
    })
    (OUT / "index.html").write_text(INDEX, encoding="utf-8")
    (OUT / "app.js").write_text(APP_JS, encoding="utf-8")
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "README.md").write_text(
        "# §14.203 J FakeShield 对照审核工作台\n\n"
        "- 独立页面 `index.html`；原图/GT掩码/叠加/原七组详情通过相对路径复用原七组工作台 `sft_data/benchmark2000_formal_14200/review/workbench/`（未复制图片、未修改原工作台）。J 预测掩码与叠加位于 `../localization/masks/` 与 `../localization/overlays/`（相对本页）。\n"
        "- 展示：原图、GT掩码/叠加、J预测掩码/叠加、DTG、FakeShield原始检测回答、定位问题/原始回答/状态、G深判报告、I FakeVLM回答、H/F及其他组结果并排、A–J标签表。\n"
        "- 筛选：数据集/模块/真值组/内容/年代/真值总体/真值局部/J总体/J定位状态/J路由/DTG/H/F/G总体/标记（真实误报、Fake漏检、局部误报/漏检、UNPARSEABLE、路由不一致、定位失败/空掩码/无SEG/跳过、解释有效/仅标签/缺对象/缺位置/缺依据/异常字符/重复/截断/矛盾/解释掩码不一致、J-G分歧、J对G/I挽回等）/IoU（hit>=0.1,miss<0.1,>=0.5,无GT）/解释质量。\n"
        "- 部署：保持 `review_j/` 位于 `sft_data/benchmark2000_j_fakeshield_14203/`，`localization/` 同目录，原七组工作台在相对路径 `../../benchmark2000_formal_14200/review/workbench/`；通过本地HTTP服务打开 `index.html`。\n"
        "- ZIP `../benchmark2000_j_review_14203.zip` 含 `review_j/` 页面/data 与 J `localization/masks`、`localization/overlays`（不含原图/GT，复用原七组工作台）；解压到 `sft_data/benchmark2000_j_fakeshield_14203/` 层级即可配合原工作台使用。\n"
        "- 自动统计/规则代理不等同人工解释审核；batch001轻量页见 `batch001.html`。\n", encoding="utf-8")
    integrity = {"schema": "benchmark2000_j_workbench_integrity_14203/1", "generated_at": J.ts(),
                 "n_samples": len(index), "missing_n": len(missing), "missing": missing[:200],
                 "reused_existing_workbench": str(old_wb),
                 "original_workbench_untouched": not (old_wb / "review_j").exists(),
                 "overlays_built": overlay_built,
                 "all_refs_verified": len(missing) == 0}
    J.jwrite(J.EXP / "workbench_j_integrity.json", integrity)
    # ZIP: review_j + localization/masks + localization/overlays, arcnames relative to EXP
    zpath = J.EXP / "benchmark2000_j_review_14203.zip"
    zfiles = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file(): zfiles.append((p, str(p.relative_to(J.EXP))))
    for p in sorted(J.MASKS.glob("*.png")):
        zfiles.append((p, str(p.relative_to(J.EXP))))
    for p in sorted(J.OVERLAYS.glob("*.jpg")):
        zfiles.append((p, str(p.relative_to(J.EXP))))
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p, arc in zfiles:
            zf.write(p, arcname=arc)
    zsha = sha256(zpath)
    (J.EXP / "benchmark2000_j_review_14203.zip.sha256").write_text(f"{zsha}  {zpath.name}\n", encoding="utf-8")
    integrity["zip"] = {"path": str(zpath), "bytes": zpath.stat().st_size, "sha256": zsha, "n_files": len(zfiles),
                        "includes": ["review_j/", "localization/masks/", "localization/overlays/"],
                        "note": "original images/GT not duplicated; reused via relative path to original seven-group workbench"}
    J.jwrite(J.EXP / "workbench_j_integrity.json", integrity)
    print(json.dumps({"n_samples": len(index), "missing": len(missing), "missing_sample": missing[:10],
                      "overlays_built": overlay_built, "zip_bytes": zpath.stat().st_size,
                      "zip_sha256": zsha, "n_zip_files": len(zfiles)}, ensure_ascii=False, indent=1))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
