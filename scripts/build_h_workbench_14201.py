#!/usr/bin/env python3
"""§14.201 build independent H vs seven-group review page + delta ZIP.
Reuses existing seven-group workbench images/data via relative path; preserves
original seven-group workbench untouched; no duplicate image storage."""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, shutil, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H

SEVEN_REL = "../../benchmark2000_formal_14200/review/workbench"
AG_GROUPS = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
GROUPS8 = AG_GROUPS + ["H_qwen"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""): h.update(ch)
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
  h_abstain: 'H弃权(总体/局部)',
  h_system_failure: 'H格式/系统失败',
  h_conflict: 'H标签冲突',
  H_correct_agent_wrong_overall: 'H总体正确·Agent错',
  H_wrong_agent_correct_overall: 'H总体错·Agent对',
  H_correct_G_wrong_local: 'H局部正确·G错',
  H_wrong_D_correct_local: 'H局部错·D对',
  H_wrong_control_correct_local: 'H局部错·对照对',
  h_correct_F_wrong: 'H总体对·F错',
  h_wrong_F_correct: 'H总体错·F对',
  h_correct_G_wrong: 'H总体对·G错',
  h_wrong_G_correct: 'H总体错·G对',
  h_correct_D_wrong: 'H总体对·D错',
  h_wrong_D_correct: 'H总体错·D对',
  h_correct_E_wrong: 'H总体对·E错',
  h_wrong_E_correct: 'H总体错·E对'
};
function sampleMatches(s, f) {
  f = f || {};
  if (f.search) { const q = String(f.search).trim().toLowerCase(); if (q && !String(s.sample_id).toLowerCase().includes(q)) return false; }
  if (f.dataset && s.dataset !== f.dataset) return false;
  if (f.content && s.content_class !== f.content) return false;
  if (f.era && s.era_bin !== f.era) return false;
  if (f.truthOverall && s.truth_overall !== f.truthOverall) return false;
  if (f.truthLocal && s.truth_local !== f.truthLocal) return false;
  if (f.hOverall && s.H_formal_overall !== f.hOverall) return false;
  if (f.hLocal && s.H_formal_local !== f.hLocal) return false;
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
  const byTruth = {}, flags = {}, h = {};
  for (const s of list) { byTruth[s.truth_overall] = (byTruth[s.truth_overall]||0)+1; h[s.H_formal_overall] = (h[s.H_formal_overall]||0)+1; for (const fl of (s.flags||[])) flags[fl] = (flags[fl]||0)+1; }
  return {n:list.length, byTruth, h, flags};
}
if (typeof module !== 'undefined' && module.exports) module.exports = {sampleMatches, applyFilters, paginate, computeSummary, FLAG_LABELS};
if (typeof document !== 'undefined') {
  const state = {all: [], filtered: [], page: 1, pageSize: 24, base: '../../benchmark2000_formal_14200/review/workbench', cache: {}};
  function esc(v) { return String(v===null||v===undefined?'':v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function cls(v) { if (!v) return 'na'; if (v === 'SYSTEM_FAILURE') return 'sf'; if (v === 'Uncertain') return 'warn'; return 'ok'; }
  function fill(id, arr, label) { const el = document.getElementById(id); el.innerHTML = `<option value="">${label}：全部</option>` + arr.map(x => `<option value="${esc(x)}">${esc(x)}</option>`).join(''); }
  function init() {
    fetch('data/samples_index.json').then(r => r.json()).then(list => {
      state.all = list;
      fetch('data/meta.json').then(r => r.json()).then(m => { if (m.seven_group_workbench_base) state.base = m.seven_group_workbench_base; }).catch(()=>{}).finally(() => {
        const uniq = k => [...new Set(state.all.map(s => s[k]).filter(Boolean))].sort();
        fill('f_dataset', uniq('dataset'), '数据集'); fill('f_content', uniq('content_class'), '内容');
        fill('f_era', uniq('era_bin'), '年代'); fill('f_truth_o', uniq('truth_overall'), '真值总体');
        fill('f_truth_l', uniq('truth_local'), '真值局部'); fill('f_h_o', uniq('H_formal_overall'), 'H总体');
        fill('f_h_l', uniq('H_formal_local'), 'H局部');
        const fl = document.getElementById('f_flag');
        fl.innerHTML = '<option value="">标记：全部</option>' + Object.keys(FLAG_LABELS).map(k => `<option value="${k}">${esc(FLAG_LABELS[k])}</option>`).join('');
        ['f_search','f_dataset','f_content','f_era','f_truth_o','f_truth_l','f_h_o','f_h_l','f_flag'].forEach(id => {
          const el = document.getElementById(id); el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', () => { state.page = 1; render(); });
        });
        document.getElementById('f_pagesize').onchange = e => { state.pageSize = parseInt(e.target.value, 10)||24; state.page = 1; render(); };
        render();
      });
    });
  }
  function readFilters() {
    return {search: document.getElementById('f_search').value, dataset: document.getElementById('f_dataset').value,
      content: document.getElementById('f_content').value, era: document.getElementById('f_era').value,
      truthOverall: document.getElementById('f_truth_o').value, truthLocal: document.getElementById('f_truth_l').value,
      hOverall: document.getElementById('f_h_o').value, hLocal: document.getElementById('f_h_l').value,
      flag: document.getElementById('f_flag').value};
  }
  function card(s) {
    const base = state.base;
    const chips = [['H总', s.H_formal_overall], ['H局', s.H_formal_local]]
      .map(([n,v]) => `<span class="chip ${cls(v)}">${n}:${esc(v||'—')}</span>`).join('');
    const ag = AG_GROUPS.map(g => `<span class="chip ${cls(s[g+'__formal_overall'])}">${g[0]}:${esc(s[g+'__formal_overall'] || s[g+'__formal_local'] || '—')}</span>`).join('');
    const flags = (s.flags||[]).slice(0,4).map(f => `<span class="flag">${esc(FLAG_LABELS[f]||f)}</span>`).join('');
    return `<article class="card" data-sid="${esc(s.sample_id)}">
      <div class="thumb" data-sid="${esc(s.sample_id)}"><img loading="lazy" decoding="async" src="${esc(base)}/assets/thumbs/${esc(s.sample_id)}.jpg" onerror="this.style.opacity=.15"></div>
      <div class="body"><div class="sid">${esc(s.sample_id)} <span class="muted">b${esc(s.batch)}·#${esc(s.order)}</span></div>
      <div class="meta">${esc(s.dataset)} · ${esc(s.content_class)} · ${esc(s.era_bin)}</div>
      <div class="truth">真值 <b>${esc(s.truth_overall)}</b> / <b>${esc(s.truth_local)}</b> · ${esc(s.mask_kind)}</div>
      <div class="chips">${chips}${ag}</div><div class="flags">${flags}</div>
      <button class="detail-btn" data-sid="${esc(s.sample_id)}">查看 H + 七组对照</button></div></article>`;
  }
  function render() {
    const f = readFilters(); state.filtered = applyFilters(state.all, f);
    const pg = paginate(state.filtered, state.page, state.pageSize); state.page = pg.page;
    const sm = computeSummary(state.filtered);
    document.getElementById('summary').innerHTML = `筛选后 <b>${sm.n}</b>/${state.all.length} · 真值 ${Object.entries(sm.byTruth).map(([k,v])=>k+' '+v).join('/')} · H总体 ${Object.entries(sm.h).map(([k,v])=>k+' '+v).join('/')}<br><span class="muted">${Object.entries(sm.flags).sort((a,b)=>b[1]-a[1]).slice(0,8).map(([k,v])=>esc(FLAG_LABELS[k]||k)+' '+v).join(' · ')}</span>`;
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
    document.getElementById('detail').innerHTML = '<p class="loading">加载 H 与七组对照…</p>';
    try {
      if (!state.cache[sid]) {
        const [h, ag] = await Promise.all([
          fetch('data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()),
          fetch(state.base + '/data/sample/' + encodeURIComponent(sid) + '.json').then(r => r.json()).catch(() => null)
        ]);
        state.cache[sid] = {h, ag};
      }
      const {h, ag} = state.cache[sid]; const base = state.base;
      const t = h.truth; let x = `<div class="modal-head"><div><b>${esc(sid)}</b> · ${esc(t.dataset)} · 真值 ${esc(t.truth_overall)}/${esc(t.truth_local)} · ${esc(t.content_class)} · ${esc(t.era_bin)} · mask=${esc(t.mask_kind)}</div><button id="close">关闭 ✕</button></div>`;
      x += `<div class="gallery">`;
      x += `<figure><a href="${base}/assets/images/${sid}.jpg" target="_blank"><img loading="lazy" src="${base}/assets/images/${sid}.jpg"></a><figcaption>原图（复用原工作台）</figcaption></figure>`;
      if (h.mask_exists) {
        x += `<figure><a href="${base}/assets/overlays/${sid}.jpg" target="_blank"><img loading="lazy" src="${base}/assets/overlays/${sid}.jpg"></a><figcaption>GT掩码叠加</figcaption></figure>`;
        x += `<figure><a href="${base}/assets/masks/${sid}.png" target="_blank"><img loading="lazy" src="${base}/assets/masks/${sid}.png"></a><figcaption>GT掩码</figcaption></figure>`;
      }
      x += `<figure><a href="${base}/assets/maps/${sid}__trufor_anomaly.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__trufor_anomaly.png"></a><figcaption>TruFor响应</figcaption></figure>`;
      x += `<figure><a href="${base}/assets/maps/${sid}__trufor_reliability.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__trufor_reliability.png"></a><figcaption>TruFor可靠性</figcaption></figure>`;
      x += `<figure><a href="${base}/assets/maps/${sid}__pim_response.png" target="_blank"><img loading="lazy" src="${base}/assets/maps/${sid}__pim_response.png"></a><figcaption>PIM响应</figcaption></figure></div>`;
      x += `<h3>H 裸Qwen3-VL单轮</h3><div class="panel"><p>formal=${esc(h.formal_overall)}/${esc(h.formal_local)} · raw=${esc(h.raw_overall)}/${esc(h.raw_local)} · status=${esc(h.parse_status)} · failure=${esc(h.failure_type)} · conflict=${esc(h.label_conflict)} · tokens ${esc(h.input_tokens)}/${esc(h.generated_tokens)} · elapsed=${esc(h.elapsed_s)}s</p><pre>${esc(h.output_raw)}</pre></div>`;
      x += `<h3>八组结论并排</h3><table><thead><tr><th>组</th><th>formal总体</th><th>raw总体</th><th>formal局部</th><th>raw局部</th></tr></thead><tbody>`;
      for (const g of ['H_qwen'].concat(AG_GROUPS)) {
        const r = g === 'H_qwen' ? {fo:h.formal_overall, ro:h.raw_overall, fl:h.formal_local, rl:h.raw_local} : (h.groups[g]||{});
        const fld = g === 'H_qwen' ? ['formal_overall','raw_overall','formal_local','raw_local'] : ['formal_overall','raw_overall','formal_local','raw_local'];
        const vals = g === 'H_qwen' ? [h.formal_overall, h.raw_overall, h.formal_local, h.raw_local] : [r.formal_overall, r.raw_overall, r.formal_local, r.raw_local];
        x += `<tr><td>${esc(g)}</td>${vals.map(v=>`<td class="${cls(v)}">${esc(v??'—')}</td>`).join('')}</tr>`;
      }
      x += `</tbody></table>`;
      if (ag) {
        x += `<h3>七组原始详情（复用原工作台数据与完整对话）</h3>`;
        for (const g of AG_GROUPS) {
          const gd = (ag.groups||{})[g] || {};
          x += `<details><summary>${esc(g)} 报告/推理/综合/记录</summary><pre>${pretty({summary: gd.summary, record: gd.record})}</pre>`;
          if (gd.trace) {
            x += `<details><summary>完整对话 (${(gd.trace.conversations||[]).length}条)</summary>${(gd.trace.conversations||[]).map((m,i)=>`<div class="msg"><b>#${i+1} ${esc(m.from)}</b><pre>${esc(m.value)}</pre></div>`).join('')}</details>`;
            x += `<details><summary>证据链/调用过程</summary><pre>${pretty({evidence_chain: gd.trace.evidence_chain, model_calls: (gd.trace.metadata||{}).model_calls})}</pre></details>`;
          }
          x += `</details>`;
        }
      } else x += `<p class="warn">未能读取原七组工作台示例详情（请保持原七组工作台目录在相对路径 ${esc(base)}）。</p>`;
      document.getElementById('detail').innerHTML = x;
      document.getElementById('close').onclick = () => { modal.style.display = 'none'; document.getElementById('detail').innerHTML = ''; };
    } catch (err) { document.getElementById('detail').innerHTML = '<p class="loading">加载失败: ' + esc(err.message) + '</p>'; }
  }
  window.addEventListener('DOMContentLoaded', init);
}
"""

CSS = """body{margin:0;font-family:system-ui,sans-serif;background:#f5f6f8;color:#1d2733}header{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid #d9dee5;padding:10px 16px}h1{margin:0 0 4px;font-size:18px}.muted,.loading{color:#66717f;font-size:12px}.filters{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}.filters input,.filters select,.filters button{font-size:12px;padding:4px 6px;border:1px solid #cfd6df;border-radius:5px;background:#fff}#summary{font-size:12px;margin-top:6px;line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;padding:12px 16px}.card{background:#fff;border:1px solid #d9dee5;border-radius:8px;overflow:hidden}.thumb{height:160px;background:#eef1f5;display:flex;align-items:center;justify-content:center;cursor:pointer}.thumb img{max-width:100%;max-height:100%;object-fit:contain}.body{padding:8px;font-size:12px;display:flex;flex-direction:column;gap:4px}.sid{font-weight:600}.chips{display:flex;flex-wrap:wrap;gap:3px}.chip{font-size:10px;padding:1px 4px;border:1px solid #cfd6df;border-radius:3px}.chip.ok{background:#e8f6ec}.chip.warn{background:#fff6df}.chip.sf{background:#f4e2f7}.chip.na{opacity:.55}.flags{display:flex;flex-wrap:wrap;gap:3px}.flag{font-size:10px;background:#f0f3f8;border:1px solid #d0d8e2;border-radius:3px;padding:1px 4px}.detail-btn{font-size:12px;padding:4px;border:1px solid #9db3cc;background:#f3f7fc;border-radius:5px;cursor:pointer}.pager{display:flex;justify-content:center;gap:10px;align-items:center;padding:8px;font-size:13px}#modal{display:none;position:fixed;inset:0;z-index:50;background:rgba(15,20,28,.55);align-items:flex-start;justify-content:center;padding:16px}.modal-box{background:#fff;width:min(1500px,98vw);max-height:94vh;overflow:auto;border-radius:10px;padding:12px 14px}.modal-head{display:flex;justify-content:space-between;align-items:center;font-size:13px;border-bottom:1px solid #dfe4ea;padding-bottom:5px}.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px;margin:8px 0}.gallery figure{margin:0;border:1px solid #dfe4ea;padding:4px;border-radius:6px}.gallery img{width:100%;height:180px;object-fit:contain;background:#f0f2f5}.gallery figcaption{font-size:11px;text-align:center;color:#5a6572}pre{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f7f9fb;border:1px solid #e7ebf0;border-radius:4px;padding:6px;max-height:400px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:11px}td,th{border:1px solid #dfe4ea;padding:4px}td.ok{background:#e8f6ec}td.warn{background:#fff6df}td.sf{background:#f4e2f7}td.na{color:#8b98a8}.msg{border:1px solid #dfe4ea;border-radius:5px;margin:5px 0;padding:4px}"""

INDEX = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>§14.201 H 裸Qwen vs 七组对照审核页</title><link rel="stylesheet" href="style.css"></head><body>
<header><h1>§14.201 H 裸 Qwen3-VL-8B-Instruct 单轮 vs 七组对照审核页</h1>
<div class="muted">独立H对照页：复用原七组工作台图片/掩码/maps/完整详情数据，原七组工作台未改动。定位指标H为N/A；自动归因非人工审核。</div>
<div class="filters"><input id="f_search" placeholder="sample_id搜索"><select id="f_dataset"></select><select id="f_content"></select><select id="f_era"></select><select id="f_truth_o"></select><select id="f_truth_l"></select><select id="f_h_o"></select><select id="f_h_l"></select><select id="f_flag"></select><select id="f_pagesize"><option value="12">12/页</option><option value="24" selected>24/页</option><option value="48">48/页</option><option value="96">96/页</option></select><a href="../benchmark2000_h_compare_delta_14201.zip" style="font-size:12px;margin-left:auto">H对照增量ZIP</a></div><div id="summary"></div></header>
<main><div class="pager" id="pager"></div><div class="grid" id="grid"></div></main>
<div id="modal"><div class="modal-box"><div id="detail"></div></div></div><script src="app.js"></script></body></html>"""


def main():
    H.ensure_dirs()
    OUT = H.REVIEW
    (OUT / "data/sample").mkdir(parents=True, exist_ok=True)
    per = jload(H.ANALYSIS / "per_image_comparison.json", [])
    if len(per) != 2000:
        raise SystemExit(f"need 2000 H comparison rows, got {len(per)}")
    truth = H.load_truth_dict()
    h_recs = {}
    for b in range(1, 101):
        d = H.batch_dir(b)
        rows = jload(d / "records.json", None)
        if not isinstance(rows, list): rows = H._read_jsonl(d / "records.jsonl")
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"): h_recs[r["sample_id"]] = r
    # read existing A-G per_image_long to derive flags for review
    ag_long = jload(H.AG_ANALYSIS / "per_image_long.json", [])
    ag_by = {}
    for r in ag_long:
        ag_by[(r.get("group"), r.get("sample_id"))] = r
    index = []
    for p in per:
        sid = p["sample_id"]; t = truth.get(sid) or {}; hr = h_recs.get(sid) or {}; hp = hr.get("parsed") or {}
        flags = []
        Hfo, Hfl = hp.get("formal_overall"), hp.get("formal_local")
        if Hfo == "Uncertain" or Hfl == "Uncertain": flags.append("h_abstain")
        if not hp.get("formal_accepted"): flags.append("h_system_failure")
        if hp.get("label_conflict"): flags.append("h_conflict")
        ag = {}
        for g in AG_GROUPS:
            row = ag_by.get((g, sid)) or {}
            ag[g] = {"formal_overall": row.get("formal_overall"), "raw_overall": row.get("raw_overall"),
                     "formal_local": row.get("formal_local"), "raw_local": row.get("raw_local")}
        def corr(truthv, pred): return truthv in ("Real", "Fake", "Tampered", "Not tampered") and pred == truthv
        def wrong(truthv, pred): return truthv in ("Real", "Fake", "Tampered", "Not tampered") and pred != truthv and pred in ("Real", "Fake", "Tampered", "Not tampered", "Uncertain", H.SYSTEM_FAILURE)
        for g, pref in (("F_fast", "F"), ("G_auto_deep", "G"), ("D_fixed_dual", "D"), ("E_fixed_triple", "E")):
            pc = ag[g].get("formal_overall")
            if Hfo == "correct": pass
            if Hfo == p["truth_overall"] and pc != p["truth_overall"]:
                flags.append(f"H_correct_agent_wrong_overall"); flags.append(f"h_correct_{pref}_wrong")
                break
            if Hfo != p["truth_overall"] and pc == p["truth_overall"]:
                flags.append(f"H_wrong_agent_correct_overall"); flags.append(f"h_wrong_{pref}_correct")
                break
        for g, pref in (("B_trufor", "B"), ("G_auto_deep", "G"), ("D_fixed_dual", "D"), ("E_fixed_triple", "E")):
            pc = ag[g].get("formal_local")
            if Hfl == p["truth_local"] and pc != p["truth_local"]:
                flags.append("H_correct_G_wrong_local" if g == "G_auto_deep" else "H_wrong_control_correct_local")
            if Hfl != p["truth_local"] and pc == p["truth_local"]:
                flags.append("H_wrong_D_correct_local" if g == "D_fixed_dual" else "H_wrong_control_correct_local")
                break
        # save detail sample
        detail = {
            "sample_id": sid, "truth": t,
            "formal_overall": Hfo, "formal_local": Hfl,
            "raw_overall": hp.get("raw_overall"), "raw_local": hp.get("raw_local"),
            "parse_status": hp.get("parse_status"), "failure_type": hp.get("failure_type"),
            "label_conflict": hp.get("label_conflict"), "formal_accepted": hp.get("formal_accepted"),
            "report": hp.get("report"), "output_raw": hr.get("output_raw"),
            "input_tokens": hr.get("input_tokens"), "generated_tokens": hr.get("generated_tokens"),
            "elapsed_s": (hr.get("request") or {}).get("elapsed_s"),
            "mask_exists": bool(t.get("mask_rel")),
            "groups": ag,
            "H_report": hp.get("report"),
        }
        jwrite(OUT / "data/sample" / f"{sid}.json", detail)
        idx = {"sample_id": sid, "batch": p.get("batch"), "order": p.get("order"),
               "dataset": p.get("dataset"), "truth_overall": p.get("truth_overall"), "truth_local": p.get("truth_local"),
               "content_class": p.get("content_class"), "era_bin": p.get("era_bin"), "mask_kind": p.get("mask_kind"),
               "H_formal_overall": Hfo, "H_formal_local": Hfl,
               "H_parse_status": hp.get("parse_status"), "H_failure_type": hp.get("failure_type"),
               "flags": sorted(set(flags))}
        for g in AG_GROUPS:
            idx[g + "__formal_overall"] = ag[g]["formal_overall"]
            idx[g + "__formal_local"] = ag[g]["formal_local"]
            idx[g + "__raw_overall"] = ag[g]["raw_overall"]
            idx[g + "__raw_local"] = ag[g]["raw_local"]
        index.append(idx)
    jwrite(OUT / "data/samples_index.json", index)
    jwrite(OUT / "data/meta.json", {
        "schema": "benchmark2000_h_workbench_meta_14201/1", "generated_at": H.ts(),
        "n_samples": len(index), "seven_group_workbench_base": SEVEN_REL,
        "note": "独立H对照页；图片/掩码/maps/七组完整详情通过相对路径复用原七组工作台，原工作台保持不变；原始模型输出与解析结果在data/sample和analysis/h_raw_outputs.jsonl。",
        "require_original_workbench_at": "sft_data/benchmark2000_formal_14200/review/workbench/",
        "assets_reused_not_duplicated": True,
    })
    (OUT / "index.html").write_text(INDEX, encoding="utf-8")
    (OUT / "app.js").write_text(APP_JS, encoding="utf-8")
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "README.md").write_text(
        "# §14.201 H 裸Qwen对照审核页\n\n"
        "- 独立页面 `index.html`；图片、GT掩码/叠加、TruFor响应/可靠性、PIM响应及七组完整详情通过相对路径复用原七组工作台 `sft_data/benchmark2000_formal_14200/review/workbench/`，未复制图片资产、未修改原工作台。\n"
        "- 部署：保持本目录位于 `sft_data/benchmark2000_h_qwen_14201/review_h/` 且原七组工作台在相对路径 `../../benchmark2000_formal_14200/review/workbench/`；通过本地HTTP服务打开 `index.html`。\n"
        "- 增量ZIP `../benchmark2000_h_compare_delta_14201.zip` 仅包含本页HTML/JS/CSS/data与说明，不含重复图片；解压到相同相对位置即可配合原七组工作台使用。\n"
        "- H定位指标N/A；所有标记为自动规则统计，非人工审核。\n", encoding="utf-8")
    # integrity check relative references
    old_wb = H.AG_REVIEW
    missing = []
    for idx in index:
        sid = idx["sample_id"]
        if not (old_wb / f"assets/thumbs/{sid}.jpg").exists(): missing.append(f"thumb:{sid}")
        if not (old_wb / f"assets/images/{sid}.jpg").exists(): missing.append(f"image:{sid}")
        if not (old_wb / f"assets/maps/{sid}__trufor_anomaly.png").exists(): missing.append(f"map:{sid}")
        if not (OUT / f"data/sample/{sid}.json").exists(): missing.append(f"hdetail:{sid}")
    integrity = {"schema": "benchmark2000_h_workbench_integrity_14201/1", "generated_at": H.ts(),
                 "n_samples": len(index), "missing_n": len(missing), "missing": missing[:50],
                 "reused_existing_workbench": str(old_wb),
                 "original_workbench_untouched": not (old_wb / "review_h").exists(),
                 "all_refs_verified": len(missing) == 0}
    jwrite(H.EXP / "workbench_h_integrity.json", integrity)
    # delta zip (page/data only, no images)
    zpath = H.EXP / "benchmark2000_h_compare_delta_14201.zip"
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in files:
            zf.write(p, arcname=str(p.relative_to(OUT)))
    zsha = sha256(zpath)
    (H.EXP / "benchmark2000_h_compare_delta_14201.zip.sha256").write_text(f"{zsha}  {zpath.name}\n", encoding="utf-8")
    integ = jload(H.EXP / "workbench_h_integrity.json", {})
    integ["zip"] = {"path": str(zpath), "bytes": zpath.stat().st_size, "sha256": zsha, "n_files": len(files)}
    jwrite(H.EXP / "workbench_h_integrity.json", integ)
    print(json.dumps({"n_samples": len(index), "missing": len(missing), "reused_base": str(old_wb),
                      "zip_bytes": zpath.stat().st_size, "zip_sha256": zsha,
                      "page": str(OUT / "index.html")}, ensure_ascii=False, indent=1))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
