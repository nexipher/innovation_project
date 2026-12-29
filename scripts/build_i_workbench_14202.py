#!/usr/bin/env python3
"""§14.202 build independent I FakeVLM review page + delta ZIP.

Reuses existing seven-group workbench original images/masks/maps via relative
path; preserves original workbench and H page untouched; no duplicate image
storage. Shows I raw FakeVLM explanation + H/F/G results side-by-side and
provides filters for misclassification/truncation/parse anomaly and outcomes."""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, shutil, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I

SEVEN_REL = "../../benchmark2000_formal_14200/review/workbench"
AG_GROUPS = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
GROUPS9 = AG_GROUPS + ["H_qwen", "I_fakevlm"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def jload(p, default=None):
    p = Path(p)
    if not p.exists(): return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False) + "\n", encoding="utf-8")


APP_JS = r"""
'use strict';
const FLAG_LABELS = {
  i_misclassified_overall: 'I总体误判(Real/Fake错)',
  i_unparseable: 'I UNPARSEABLE',
  i_parse_disagreement: 'I解析分歧(官方vs整词)',
  i_label_only: 'I仅标签无解释',
  i_truncated_256: 'I达到256 token上限',
  i_abnormal_char: 'I异常字符',
  i_repetition: 'I重复文本',
  i_inference_failure: 'I推理失败',
  i_correct_H_wrong: 'I对·H错',
  i_wrong_H_correct: 'I错·H对',
  i_correct_F_wrong: 'I对·F错',
  i_wrong_F_correct: 'I错·F对',
  i_correct_G_wrong: 'I对·G错',
  i_wrong_G_correct: 'I错·G对'
};
function sampleMatches(s, f) {
  f = f || {};
  if (f.search) { const q = String(f.search).trim().toLowerCase(); if (q && !String(s.sample_id).toLowerCase().includes(q)) return false; }
  if (f.dataset && s.dataset !== f.dataset) return false;
  if (f.module && s.module !== f.module) return false;
  if (f.truthGroup && s.truth_group !== f.truthGroup) return false;
  if (f.content && s.content_class !== f.content) return false;
  if (f.truthOverall && s.truth_overall !== f.truthOverall) return false;
  if (f.iLabel && s.I_formal_overall !== f.iLabel) return false;
  if (f.iOutcome && s.I_outcome_category !== f.iOutcome) return false;
  if (f.hLabel && s.H_formal_overall !== f.hLabel) return false;
  if (f.fLabel && s.F_formal_overall !== f.fLabel) return false;
  if (f.gLabel && s.G_formal_overall !== f.gLabel) return false;
  if (f.flag && (!Array.isArray(s.flags) || !s.flags.includes(f.flag))) return false;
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
  const byTruth = {}, byI = {}, byOutcome = {}, flags = {};
  for (const s of list) {
    byTruth[s.truth_overall] = (byTruth[s.truth_overall]||0)+1;
    byI[s.I_formal_overall] = (byI[s.I_formal_overall]||0)+1;
    byOutcome[s.I_outcome_category] = (byOutcome[s.I_outcome_category]||0)+1;
    for (const fl of (s.flags||[])) flags[fl] = (flags[fl]||0)+1;
  }
  return {n:list.length, byTruth, byI, byOutcome, flags};
}
if (typeof module !== 'undefined' && module.exports) module.exports = {sampleMatches, applyFilters, paginate, computeSummary, FLAG_LABELS};
if (typeof document !== 'undefined') {
  const state = {all: [], filtered: [], page: 1, pageSize: 24, base: '../../benchmark2000_formal_14200/review/workbench', cache: {}};
  function esc(v) { return String(v===null||v===undefined?'':v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function cls(v) { if (!v) return 'na'; if (v === 'SYSTEM_FAILURE' || v === 'UNPARSEABLE') return 'sf'; if (v === 'Uncertain') return 'warn'; if (v === 'Real' || v === 'Fake' || v === 'Tampered' || v === 'Not tampered') return 'ok'; return ''; }
  function fill(id, arr, label) { const el = document.getElementById(id); el.innerHTML = `<option value="">${label}：全部</option>` + arr.map(x => `<option value="${esc(x)}">${esc(x)}</option>`).join(''); }
  function init() {
    fetch('data/samples_index.json').then(r => r.json()).then(list => {
      state.all = list;
      fetch('data/meta.json').then(r => r.json()).then(m => { if (m.seven_group_workbench_base) state.base = m.seven_group_workbench_base; }).catch(()=>{}).finally(() => {
        const uniq = k => [...new Set(state.all.map(s => s[k]).filter(Boolean))].sort();
        fill('f_dataset', uniq('dataset'), '数据集'); fill('f_module', uniq('module'), '模块');
        fill('f_truth_g', uniq('truth_group'), '真值组'); fill('f_content', uniq('content_class'), '内容');
        fill('f_truth_o', uniq('truth_overall'), '真值总体');
        fill('f_i_label', uniq('I_formal_overall'), 'I标签');
        fill('f_i_outcome', uniq('I_outcome_category'), 'I输出形态');
        fill('f_h_label', uniq('H_formal_overall'), 'H总体');
        fill('f_f_label', uniq('F_formal_overall'), 'F总体');
        fill('f_g_label', uniq('G_formal_overall'), 'G总体');
        const fl = document.getElementById('f_flag');
        fl.innerHTML = '<option value="">标记：全部</option>' + Object.keys(FLAG_LABELS).map(k => `<option value="${k}">${esc(FLAG_LABELS[k])}</option>`).join('');
        ['f_search','f_dataset','f_module','f_truth_g','f_content','f_truth_o','f_i_label','f_i_outcome','f_h_label','f_f_label','f_g_label','f_flag'].forEach(id => {
          const el = document.getElementById(id); el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', () => { state.page = 1; render(); });
        });
        document.getElementById('f_pagesize').onchange = e => { state.pageSize = parseInt(e.target.value, 10)||24; state.page = 1; render(); };
        render();
      });
    });
  }
  function readFilters() {
    return {search: document.getElementById('f_search').value, dataset: document.getElementById('f_dataset').value,
      module: document.getElementById('f_module').value, truthGroup: document.getElementById('f_truth_g').value,
      content: document.getElementById('f_content').value, truthOverall: document.getElementById('f_truth_o').value,
      iLabel: document.getElementById('f_i_label').value, iOutcome: document.getElementById('f_i_outcome').value,
      hLabel: document.getElementById('f_h_label').value, fLabel: document.getElementById('f_f_label').value,
      gLabel: document.getElementById('f_g_label').value, flag: document.getElementById('f_flag').value};
  }
  function card(s) {
    const base = state.base;
    const chip = (n, v) => `<span class="chip ${cls(v)}">${n}:${esc(v||'—')}</span>`;
    const chips = chip('I总', s.I_formal_overall) + chip('H总', s.H_formal_overall) + chip('F总', s.F_formal_overall) + chip('G总', s.G_formal_overall);
    const flags = (s.flags||[]).slice(0,5).map(f => `<span class="flag">${esc(FLAG_LABELS[f]||f)}</span>`).join('');
    return `<article class="card" data-sid="${esc(s.sample_id)}">
      <div class="thumb" data-sid="${esc(s.sample_id)}"><img loading="lazy" decoding="async" src="${esc(base)}/assets/thumbs/${esc(s.sample_id)}.jpg" onerror="this.style.opacity=.15"></div>
      <div class="body"><div class="sid">${esc(s.sample_id)} <span class="muted">b${esc(s.batch)}·#${esc(s.order)}</span></div>
      <div class="meta">${esc(s.dataset)} · ${esc(s.module)} · ${esc(s.content_class)}</div>
      <div class="truth">真值 <b>${esc(s.truth_overall)}</b> / <b>${esc(s.truth_local)}</b> · 组${esc(s.truth_group)}</div>
      <div class="chips">${chips}</div><div class="flags">${flags}</div>
      <button class="detail-btn" data-sid="${esc(s.sample_id)}">查看 FakeVLM + H/F/G 对照</button></div></article>`;
  }
  function render() {
    const f = readFilters(); state.filtered = applyFilters(state.all, f);
    const pg = paginate(state.filtered, state.page, state.pageSize); state.page = pg.page;
    const sm = computeSummary(state.filtered);
    document.getElementById('summary').innerHTML = `筛选后 <b>${sm.n}</b>/${state.all.length} · I标签 ${Object.entries(sm.byI).map(([k,v])=>k+' '+v).join('/')} · 形态 ${Object.entries(sm.byOutcome).map(([k,v])=>k+' '+v).join('/')}<br><span class="muted">${Object.entries(sm.flags).sort((a,b)=>b[1]-a[1]).slice(0,10).map(([k,v])=>esc(FLAG_LABELS[k]||k)+' '+v).join(' · ')}</span>`;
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
    document.getElementById('detail').innerHTML = '<p class="loading">加载 FakeVLM 与 H/F/G 对照…</p>';
    try {
      if (!state.cache[sid]) {
        const [i, ag] = await Promise.all([
          fetch('data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()),
          fetch(state.base + '/data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()).catch(() => null)
        ]);
        state.cache[sid] = {i, ag};
      }
      const {i, ag} = state.cache[sid]; const base = state.base; const t = i.truth; const d = i.I_detail;
      let x = `<div class="modal-head"><div><b>${esc(sid)}</b> · ${esc(t.dataset)} · 真值 ${esc(t.truth_overall)}/${esc(t.truth_local)} · 组${esc(t.truth_group)} · ${esc(t.content_class)} · ${esc(t.era_bin)} · mask=${esc(t.mask_kind)}</div><button id="close">关闭 ✕</button></div>`;
      x += `<div class="gallery">`;
      x += `<figure><a href="${base}/assets/images/${sid}.jpg" target="_blank"><img loading="lazy" src="${base}/assets/images/${sid}.jpg"></a><figcaption>原图（复用原七组工作台）</figcaption></figure>`;
      if (i.mask_exists) {
        x += `<figure><a href="${base}/assets/overlays/${sid}.jpg" target="_blank"><img loading="lazy" src="${base}/assets/overlays/${sid}.jpg"></a><figcaption>GT掩码叠加</figcaption></figure>`;
        x += `<figure><a href="${base}/assets/masks/${sid}.png" target="_blank"><img loading="lazy" src="${base}/assets/masks/${sid}.png"></a><figcaption>GT掩码</figcaption></figure>`;
      }
      x += `<figure><a href="${base}/assets/maps/${sid}__trufor_anomaly.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__trufor_anomaly.png"></a><figcaption>TruFor响应</figcaption></figure>`;
      x += `<figure><a href="${base}/assets/maps/${sid}__trufor_reliability.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__trufor_reliability.png"></a><figcaption>TruFor可靠性</figcaption></figure>`;
      x += `<figure><a href="${base}/assets/maps/${sid}__pim_response.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__pim_response.png"></a><figcaption>PIM响应</figcaption></figure></div>`;
      x += `<h3>I FakeVLM 原始解释与解析</h3><div class="panel"><p>官方问题：${esc(i.official_question)} · official=${esc(d.official_label)} (${esc(d.official_rule)}) · sens=${esc(d.sens_label)} (${esc(d.sens_rule)}) · 分歧=${esc(d.parse_disagreement)} · 形态=${esc(d.outcome_category)} · 解释存在=${esc(d.explanation_present)} · 异常字符=${esc(d.abnormal_char_flag)} · 重复=${esc(d.repetition_flag)} · 达256上限=${esc(d.reached_256_limit)} · 结束=${esc(d.finish_reason)} · tokens文本/含EOS=${esc(d.generated_token_count_text)}/${esc(d.generated_token_count_including_eos)} · elapsed=${esc(d.elapsed_s)}s</p><div class="muted">response_official（官方 decode.split('?')[-1] 原文）</div><pre>${esc(d.response_official)}</pre><div class="muted">generated_text（生成段 decode）</div><pre>${esc(d.generated_text)}</pre><details><summary>完整 full_decode</summary><pre>${esc(d.full_decode)}</pre></details></div>`;
      x += `<h3>H / F / G 并列</h3><table><thead><tr><th>组</th><th>formal总体</th><th>raw总体</th><th>formal局部</th><th>raw局部</th><th>状态/备注</th></tr></thead><tbody>`;
      for (const g of ['I_fakevlm','H_qwen','F_fast','G_auto_deep','D_fixed_dual','E_fixed_triple','A_probe','B_trufor','C_pim']) {
        const r = (i.groups||{})[g] || {};
        const stat = g === 'I_fakevlm' ? `${d.outcome_category}${d.parse_disagreement?'/分歧':''}` : (g === 'H_qwen' ? `${r.parse_status||''}/${r.failure_type||''}` : '');
        x += `<tr><td>${esc(g)}</td><td class="${cls(r.formal_overall)}">${esc(r.formal_overall??'—')}</td><td>${esc(r.raw_overall??'—')}</td><td class="${cls(r.formal_local)}">${esc(r.formal_local??'—')}</td><td>${esc(r.raw_local??'—')}</td><td>${esc(stat)}</td></tr>`;
      }
      x += `</tbody></table>`;
      x += `<h3>H 裸Qwen3-VL单轮</h3><div class="panel"><p>formal=${esc(i.H.formal_overall)}/${esc(i.H.formal_local)} · raw=${esc(i.H.raw_overall)}/${esc(i.H.raw_local)} · status=${esc(i.H.parse_status)} · failure=${esc(i.H.failure_type)} · tokens=${esc(i.H.input_tokens)}/${esc(i.H.generated_tokens)} · elapsed=${esc(i.H.elapsed_s)}s</p><pre>${esc(i.H.report)}</pre><details><summary>H 原始输出</summary><pre>${esc(i.H.output_raw)}</pre></details></div>`;
      x += `<h3>F 自主快判 / G 自主深判</h3><div class="panel"><p><b>F_fast</b>：formal=${esc(i.F_fast.formal_overall)} raw=${esc(i.F_fast.raw_overall)} · elapsed=${esc(i.F_fast.elapsed_s)}s</p><pre>${esc(i.F_fast.report_text)}</pre><p><b>G_auto_deep</b>：formal=${esc(i.G_auto_deep.formal_overall)}/${esc(i.G_auto_deep.formal_local)} raw=${esc(i.G_auto_deep.raw_overall)}/${esc(i.G_auto_deep.raw_local)} · elapsed=${esc(i.G_auto_deep.elapsed_s)}s</p><pre>${esc(i.G_auto_deep.report_text)}</pre><details><summary>G synthesis</summary><pre>${esc(i.G_auto_deep.synthesis_text)}</pre></details></div>`;
      if (ag) {
        x += `<h3>原七组工作台完整详情（复用原工作台数据）</h3><details><summary>展开原七组详情/对话/证据</summary><pre>${pretty({groups: Object.keys(ag.groups||{}), sample_id: sid})}</pre>${Object.keys(ag.groups||{}).map(g => `<details><summary>${esc(g)}</summary><pre>${pretty(ag.groups[g])}</pre></details>`).join('')}</details>`;
      } else x += `<p class="warn">未读取原七组工作台示例详情（需保持相对路径 ${esc(base)}）。</p>`;
      document.getElementById('detail').innerHTML = x;
      document.getElementById('close').onclick = () => { modal.style.display = 'none'; document.getElementById('detail').innerHTML = ''; };
    } catch (err) { document.getElementById('detail').innerHTML = '<p class="loading">加载失败: ' + esc(err.message) + '</p>'; }
  }
  window.addEventListener('DOMContentLoaded', init);
}
"""

CSS = """body{margin:0;font-family:system-ui,sans-serif;background:#f5f6f8;color:#1d2733}header{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid #d9dee5;padding:10px 16px}h1{margin:0 0 4px;font-size:18px}.muted,.loading{color:#66717f;font-size:12px}.filters{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}.filters input,.filters select,.filters button{font-size:12px;padding:4px 6px;border:1px solid #cfd6df;border-radius:5px;background:#fff}#summary{font-size:12px;margin-top:6px;line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;padding:12px 16px}.card{background:#fff;border:1px solid #d9dee5;border-radius:8px;overflow:hidden}.thumb{height:160px;background:#eef1f5;display:flex;align-items:center;justify-content:center;cursor:pointer}.thumb img{max-width:100%;max-height:100%;object-fit:contain}.body{padding:8px;font-size:12px;display:flex;flex-direction:column;gap:4px}.sid{font-weight:600}.chips{display:flex;flex-wrap:wrap;gap:3px}.chip{font-size:10px;padding:1px 4px;border:1px solid #cfd6df;border-radius:3px}.chip.ok{background:#e8f6ec}.chip.warn{background:#fff6df}.chip.sf{background:#e7e2f7}.chip.na{opacity:.55}.flags{display:flex;flex-wrap:wrap;gap:3px}.flag{font-size:10px;background:#f0f3f8;border:1px solid #d0d8e2;border-radius:3px;padding:1px 4px}.detail-btn{font-size:12px;padding:4px;border:1px solid #9db3cc;background:#f3f7fc;border-radius:5px;cursor:pointer}.pager{display:flex;justify-content:center;gap:10px;align-items:center;padding:8px;font-size:13px}#modal{display:none;position:fixed;inset:0;z-index:50;background:rgba(15,20,28,.55);align-items:flex-start;justify-content:center;padding:16px}.modal-box{background:#fff;width:min(1500px,98vw);max-height:94vh;overflow:auto;border-radius:10px;padding:12px 14px}.modal-head{display:flex;justify-content:space-between;align-items:center;font-size:13px;border-bottom:1px solid #dfe4ea;padding-bottom:5px}.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px;margin:8px 0}.gallery figure{margin:0;border:1px solid #dfe4ea;padding:4px;border-radius:6px}.gallery img{width:100%;height:180px;object-fit:contain;background:#f0f2f5}.gallery figcaption{font-size:11px;text-align:center;color:#5a6572}.panel{border:1px solid #dfe4ea;border-radius:6px;padding:6px;margin:6px 0}pre{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f7f9fb;border:1px solid #e7ebf0;border-radius:4px;padding:6px;max-height:400px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:11px}td,th{border:1px solid #dfe4ea;padding:4px}td.ok{background:#e8f6ec}td.warn{background:#fff6df}td.sf{background:#e7e2f7}td.na{color:#8b98a8}"""

INDEX = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>§14.202 I FakeVLM vs H/F/G/A–I 对照审核页</title><link rel="stylesheet" href="style.css"></head><body>
<header><h1>§14.202 I 组 FakeVLM 外部可解释鉴伪模型 vs H/F/G/A–I 对照审核页</h1>
<div class="muted">独立I对照页：原图/掩码/maps/原七组详情复用原工作台相对路径；显示 FakeVLM 原始解释、H/F/G 并列、误判/截断/解析异常筛选；自动标记非人工审核；FakeVLM定位N/A。</div>
<div class="filters"><input id="f_search" placeholder="sample_id搜索"><select id="f_dataset"></select><select id="f_module"></select><select id="f_truth_g"></select><select id="f_content"></select><select id="f_truth_o"></select><select id="f_i_label"></select><select id="f_i_outcome"></select><select id="f_h_label"></select><select id="f_f_label"></select><select id="f_g_label"></select><select id="f_flag"></select><select id="f_pagesize"><option value="12">12/页</option><option value="24" selected>24/页</option><option value="48">48/页</option><option value="96">96/页</option></select><a href="../benchmark2000_i_review_delta_14202.zip" style="font-size:12px;margin-left:auto">I审核增量ZIP</a></div><div id="summary"></div></header>
<main><div class="pager" id="pager"></div><div class="grid" id="grid"></div></main>
<div id="modal"><div class="modal-box"><div id="detail"></div></div></div><script src="app.js"></script></body></html>"""


def main():
    I.ensure_dirs()
    OUT = I.REVIEW
    (OUT / "data/sample").mkdir(parents=True, exist_ok=True)
    per = jload(I.ANALYSIS / "per_image_comparison.json", [])
    if len(per) != 2000:
        raise SystemExit(f"need 2000 I comparison rows, got {len(per)}")
    truth = I.load_truth_dict()
    i_recs = I.load_completed_records("records")[0]
    ag_long = {}
    for r in (jload(I.AG_ANALYSIS / "per_image_long.json", []) or []):
        ag_long[(r.get("group"), r.get("sample_id"))] = r
    index = []
    for p in per:
        sid = p["sample_id"]; t = truth.get(sid) or {}; r = i_recs.get(sid) or {}; ip = r.get("parsed") or {}
        flags = []
        ilab = p.get("I_formal_overall") or ip.get("official_label")
        if ilab in ("Real", "Fake") and ilab != p.get("truth_overall"):
            flags.append("i_misclassified_overall")
        if ilab == I.UNPARSEABLE:
            flags.append("i_unparseable")
        if r.get("inference_failed"):
            flags.append("i_inference_failure")
        if p.get("I_parse_disagreement") or ip.get("parse_disagreement"):
            flags.append("i_parse_disagreement")
        if p.get("I_outcome_category") == "label_only":
            flags.append("i_label_only")
        if p.get("I_reached_256_limit"):
            flags.append("i_truncated_256")
        if p.get("I_abnormal_char_flag"):
            flags.append("i_abnormal_char")
        if p.get("I_repetition_flag"):
            flags.append("i_repetition")
        # comparison flags vs H/F/G
        def corr(truthv, pred): return truthv in ("Real", "Fake") and pred == truthv
        def wrong(truthv, pred): return truthv in ("Real", "Fake") and pred in ("Real", "Fake") and pred != truthv
        for g, pref in (("H_qwen", "H"), ("F_fast", "F"), ("G_auto_deep", "G")):
            gp = p.get(f"{g}__formal_overall")
            if corr(p.get("truth_overall"), ilab) and not corr(p.get("truth_overall"), gp):
                flags.append(f"i_correct_{pref}_wrong")
            if not corr(p.get("truth_overall"), ilab) and corr(p.get("truth_overall"), gp):
                flags.append(f"i_wrong_{pref}_correct")
        groups = {}
        for g in GROUPS9:
            if g == "I_fakevlm":
                groups[g] = {"formal_overall": ilab, "raw_overall": p.get("I_fakevlm__raw_overall"),
                             "formal_local": None, "raw_local": None, "local_applicable": False}
            else:
                groups[g] = {"formal_overall": p.get(f"{g}__formal_overall"),
                             "raw_overall": p.get(f"{g}__raw_overall"),
                             "formal_local": p.get(f"{g}__formal_local"),
                             "raw_local": p.get(f"{g}__raw_local")}
        frow = ag_long.get(("F_fast", sid)) or {}
        grow = ag_long.get(("G_auto_deep", sid)) or {}
        detail = {
            "sample_id": sid, "truth": t,
            "mask_exists": bool(t.get("mask_rel")),
            "official_question": p.get("I_question_sha256") and r.get("official_question") or r.get("official_question"),
            "I_detail": {
                "official_label": ilab, "official_rule": p.get("I_official_rule"),
                "sens_label": p.get("I_sens_label"), "sens_rule": p.get("I_sens_rule"),
                "parse_disagreement": p.get("I_parse_disagreement"),
                "outcome_category": p.get("I_outcome_category"),
                "explanation_present": p.get("I_explanation_present"),
                "abnormal_char_flag": p.get("I_abnormal_char_flag"),
                "repetition_flag": p.get("I_repetition_flag"),
                "reached_256_limit": p.get("I_reached_256_limit"),
                "finish_reason": p.get("I_generation_finish_reason"),
                "generated_token_count_text": p.get("I_generated_token_count_text"),
                "generated_token_count_including_eos": p.get("I_generated_token_count_including_eos"),
                "elapsed_s": p.get("I_elapsed_s"),
                "batch_segment_size": p.get("I_batch_segment_size"),
                "response_official": r.get("response_official"),
                "generated_text": r.get("generated_text"),
                "full_decode": r.get("full_decode"),
                "abnormal_chars": ip.get("abnormal_chars"),
                "repetition_max_8gram_count": ip.get("repetition_max_8gram_count"),
                "trace_path": r.get("trace_path"),
            },
            "H": {"formal_overall": p.get("H_qwen__formal_overall"), "formal_local": p.get("H_qwen__formal_local"),
                  "raw_overall": p.get("H_qwen__raw_overall"), "raw_local": p.get("H_qwen__raw_local"),
                  "parse_status": p.get("H_parse_status"), "failure_type": p.get("H_failure_type"),
                  "report": p.get("H_report"), "output_raw": p.get("H_output_raw"),
                  "elapsed_s": p.get("H_elapsed_s"), "input_tokens": p.get("H_input_tokens"),
                  "generated_tokens": p.get("H_generated_tokens")},
            "F_fast": {"formal_overall": p.get("F_fast__formal_overall"), "raw_overall": p.get("F_fast__raw_overall"),
                       "report_text": frow.get("report_text"), "elapsed_s": frow.get("elapsed_s")},
            "G_auto_deep": {"formal_overall": p.get("G_auto_deep__formal_overall"),
                            "formal_local": p.get("G_auto_deep__formal_local"),
                            "raw_overall": p.get("G_auto_deep__raw_overall"),
                            "raw_local": p.get("G_auto_deep__raw_local"),
                            "report_text": grow.get("report_text"), "synthesis_text": grow.get("synthesis_text"),
                            "elapsed_s": grow.get("elapsed_s")},
            "groups": groups,
        }
        jwrite(OUT / "data/sample" / f"{sid}.json", detail)
        idx = {
            "sample_id": sid, "batch": p.get("batch"), "order": p.get("order"),
            "dataset": p.get("dataset"), "module": p.get("module"),
            "truth_group": p.get("truth_group"), "truth_overall": p.get("truth_overall"),
            "truth_local": p.get("truth_local"), "content_class": p.get("content_class"),
            "content_label": p.get("content_label"), "era_bin": p.get("era_bin"),
            "edit_method": p.get("edit_method"), "generator": p.get("generator"),
            "mask_kind": p.get("mask_kind"),
            "I_formal_overall": ilab, "I_sens_label": p.get("I_sens_label"),
            "I_official_rule": p.get("I_official_rule"), "I_sens_rule": p.get("I_sens_rule"),
            "I_outcome_category": p.get("I_outcome_category"),
            "I_parse_disagreement": bool(p.get("I_parse_disagreement")),
            "I_explanation_present": bool(p.get("I_explanation_present")),
            "I_abnormal_char_flag": bool(p.get("I_abnormal_char_flag")),
            "I_repetition_flag": bool(p.get("I_repetition_flag")),
            "I_reached_256_limit": bool(p.get("I_reached_256_limit")),
            "H_formal_overall": p.get("H_qwen__formal_overall"),
            "H_formal_local": p.get("H_qwen__formal_local"),
            "F_formal_overall": p.get("F_fast__formal_overall"),
            "G_formal_overall": p.get("G_auto_deep__formal_overall"),
            "G_formal_local": p.get("G_auto_deep__formal_local"),
            "flags": sorted(set(flags)),
        }
        for g in AG_GROUPS:
            idx[g + "__formal_overall"] = p.get(f"{g}__formal_overall")
            idx[g + "__formal_local"] = p.get(f"{g}__formal_local")
            idx[g + "__raw_overall"] = p.get(f"{g}__raw_overall")
            idx[g + "__raw_local"] = p.get(f"{g}__raw_local")
        index.append(idx)
    jwrite(OUT / "data/samples_index.json", index)
    jwrite(OUT / "data/meta.json", {
        "schema": "benchmark2000_i_workbench_meta_14202/1", "generated_at": I.ts(),
        "n_samples": len(index), "seven_group_workbench_base": SEVEN_REL,
        "note": "独立I FakeVLM对照页；原图/掩码/maps/原七组详情通过相对路径复用原七组工作台，原工作台未修改；FakeVLM原始解释及H/F/G/A-I结果在data/sample与analysis/i_raw_outputs.jsonl。",
        "require_original_workbench_at": "sft_data/benchmark2000_formal_14200/review/workbench/",
        "assets_reused_not_duplicated": True,
        "localization": "FakeVLM 仅图像级，local N/A",
    })
    (OUT / "index.html").write_text(INDEX, encoding="utf-8")
    (OUT / "app.js").write_text(APP_JS, encoding="utf-8")
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "README.md").write_text(
        "# §14.202 I FakeVLM 对照审核页\n\n"
        "- 独立页面 `index.html`；原图/GT掩码/叠加/TruFor/PIM响应及原七组详情通过相对路径复用原七组工作台 `sft_data/benchmark2000_formal_14200/review/workbench/`，未复制图片资产、未修改原工作台/H页面。\n"
        "- 展示 FakeVLM 官方问题与原始解释、官方/灵敏度解析标签及规则、输出形态/异常字符/重复/256截断/解析分歧标记、H/F/G/A–I 并列结果。\n"
        "- 筛选：sample_id/数据集/模块/真值组/内容/真值总体/I标签/I输出形态/H/F/G总体/标记（误判、UNPARSEABLE、解析分歧、仅标签、256截断、异常字符、重复、推理失败、I对H/F/G错等）。\n"
        "- 部署：保持目录位于 `sft_data/benchmark2000_i_fakevlm_14202/review_i/` 且原工作台在相对路径 `../../benchmark2000_formal_14200/review/workbench/`；通过本地HTTP服务打开 `index.html`。\n"
        "- 增量ZIP `../benchmark2000_i_review_delta_14202.zip` 仅包含本页HTML/JS/CSS/data与说明，不含重复图片；解压到相同相对位置即可配合原七组工作台使用。\n"
        "- FakeVLM 定位指标 N/A；所有标记为自动规则统计，非人工审核。\n", encoding="utf-8")
    old_wb = I.AG_REVIEW
    missing = []
    for idx in index:
        sid = idx["sample_id"]
        if not (old_wb / f"assets/thumbs/{sid}.jpg").exists(): missing.append(f"thumb:{sid}")
        if not (old_wb / f"assets/images/{sid}.jpg").exists(): missing.append(f"image:{sid}")
        if not (old_wb / f"assets/maps/{sid}__trufor_anomaly.png").exists(): missing.append(f"map:{sid}")
        detail_p = OUT / f"data/sample/{sid}.json"
        if not detail_p.exists():
            missing.append(f"idetail:{sid}")
        else:
            d = jload(detail_p, {})
            if not d.get("I_detail") or d.get("I_detail", {}).get("response_official") is None and d.get("I_detail", {}).get("outcome_category") != "inference_failure":
                missing.append(f"I_raw_missing:{sid}")
            if not d.get("H") or not d.get("F_fast") or not d.get("G_auto_deep"):
                missing.append(f"HFG_missing:{sid}")
    integrity = {"schema": "benchmark2000_i_workbench_integrity_14202/1", "generated_at": I.ts(),
                 "n_samples": len(index), "missing_n": len(missing), "missing": missing[:100],
                 "reused_existing_workbench": str(old_wb),
                 "original_workbench_untouched": not (old_wb / "review_i").exists(),
                 "h_review_untouched": not (I.H_EXP / "review_i").exists(),
                 "all_refs_verified": len(missing) == 0}
    jwrite(I.EXP / "workbench_i_integrity.json", integrity)
    zpath = I.EXP / "benchmark2000_i_review_delta_14202.zip"
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in files:
            zf.write(p, arcname=str(p.relative_to(OUT)))
    zsha = sha256(zpath)
    (I.EXP / "benchmark2000_i_review_delta_14202.zip.sha256").write_text(f"{zsha}  {zpath.name}\n", encoding="utf-8")
    integ = jload(I.EXP / "workbench_i_integrity.json", {})
    integ["zip"] = {"path": str(zpath), "bytes": zpath.stat().st_size, "sha256": zsha, "n_files": len(files)}
    jwrite(I.EXP / "workbench_i_integrity.json", integ)
    print(json.dumps({"n_samples": len(index), "missing": len(missing), "reused_base": str(old_wb),
                      "zip_bytes": zpath.stat().st_size, "zip_sha256": zsha,
                      "page": str(OUT / "index.html")}, ensure_ascii=False, indent=1))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
