#!/usr/bin/env python3
"""§14.200.8 build 2000-image seven-group review workbench + standalone ZIP.

Produces review/workbench/:
  index.html, app.js, style.css, data/samples_index.json, data/sample/<sid>.json,
  data/prompts.json, assets/{images,thumbs,masks,overlays,maps}/
Lazy-loading detail JSON and images; filters by dataset/content/era/truth/
false positives/negatives/abstention/system failure/strong evidence not adopted/
inter-group verdict change etc.; dense cards with pagination; full conversations
and actual call process per group. Writes integrity manifest + standalone ZIP
and SHA-256; never commits large assets/ZIP to Git.
"""
from __future__ import annotations
import argparse, collections, hashlib, json, os, shutil, sys, time, zipfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from utils.eval_metrics import project_prediction

GROUPS = list(C.GROUP_ORDER)


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256_file(p):
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def load_jsonl(p):
    if not Path(p).exists():
        return []
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def hardlink_or_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not src.exists():
        return False
    if dst.exists():
        return True
    try:
        os.link(str(src), str(dst))
    except Exception:
        shutil.copy2(str(src), str(dst))
    return True


def make_thumb(src: Path, dst: Path, max_side=360, quality=70):
    if dst.exists():
        return True
    try:
        with Image.open(src) as im:
            im = im.convert("RGB")
            im.thumbnail((max_side, max_side))
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, quality=quality, optimize=True)
        return True
    except Exception:
        return False


def make_overlay(img_path: Path, mask_path: Path, dst: Path, max_side=1000, quality=82):
    if dst.exists():
        return True
    try:
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            if im.width > max_side or im.height > max_side:
                im.thumbnail((max_side, max_side))
            arr = np.asarray(im).copy()
            with Image.open(mask_path) as mk:
                mk = mk.convert("L").resize((im.width, im.height), Image.NEAREST)
                m = np.asarray(mk) > 0
            arr[m] = (arr[m].astype(np.float32) * 0.45 + np.array([255, 0, 0], dtype=np.float32) * 0.55).astype(np.uint8)
            dst.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(arr).save(dst, quality=quality, optimize=True)
        return True
    except Exception:
        return False


def compact_model_calls(mcs):
    out = []
    for mc in mcs or []:
        if not isinstance(mc, dict):
            continue
        item = {}
        for k in ("turn", "attempt", "valid", "format_error", "format_error_code",
                  "repetition_detected", "protocol_mode", "raw_output",
                  "effective_output", "repaired_output", "repair_type", "repair",
                  "parsed_verdict", "prompt_sha256", "images_attached",
                  "input_stats", "generation_stats", "messages_len",
                  "correction_from_previous_attempt", "request_mode"):
            if k in mc:
                item[k] = mc.get(k)
        fd = mc.get("format_diagnosis")
        if isinstance(fd, dict):
            item["format_diagnosis"] = {k: fd.get(k) for k in (
                "code", "flags", "valid", "message", "unclosed_tag",
                "action_violation", "truncated", "protocol_mode", "repetition_flags")}
        out.append(item)
    return out


def compact_trace(trace):
    if not isinstance(trace, dict):
        return None
    md = trace.get("metadata") or {}
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    vv = fv.get("verdict_validation") if isinstance(fv.get("verdict_validation"), dict) else {}
    out = {
        "id": trace.get("id"),
        "image_path": trace.get("image_path"),
        "ground_truth": trace.get("ground_truth"),
        "source_model": trace.get("source_model"),
        "final_verdict": {k: fv.get(k) for k in (
            "verdict", "local_manipulation", "report", "verdict_status",
            "verdict_validation_failed", "conclusion", "turn_accounting",
            "final_status", "independent_synthesis", "synthesis_check") if k in fv},
        "conversations": trace.get("conversations") or [],
        "evidence_chain": trace.get("evidence_chain") or [],
        "metadata": {
            "request_mode": md.get("request_mode"),
            "task_type": md.get("task_type"),
            "evidence_scope": md.get("evidence_scope"),
            "region_semantics": md.get("region_semantics"),
            "available_tools": md.get("available_tools"),
            "available_experts": md.get("available_experts"),
            "last_check": md.get("last_check"),
            "fast_real_guard": md.get("fast_real_guard"),
            "preclose_checks": md.get("preclose_checks"),
            "fast_real_guard_checks": md.get("fast_real_guard_checks"),
            "halting_reason": md.get("halting_reason"),
            "verdict_status": md.get("verdict_status"),
            "model_label": md.get("model_label"),
            "evidence_check_status": md.get("evidence_check_status"),
            "protocol_violations": md.get("protocol_violations"),
            "model_turn_count": md.get("model_turn_count"),
            "expert_call_count": md.get("expert_call_count"),
            "system_prompt": {"sha256": (md.get("system_prompt") or {}).get("sha256") if isinstance(md.get("system_prompt"), dict) else None,
                              "chars": (md.get("system_prompt") or {}).get("chars") if isinstance(md.get("system_prompt"), dict) else None},
            "model_calls": compact_model_calls(md.get("model_calls")),
            "investigation_events": md.get("investigation_events") or [],
            "last_check_checks": md.get("last_check_checks") or [],
            "last_check_unresolved": md.get("last_check_unresolved"),
            "first_verdict_attempt": md.get("first_verdict_attempt"),
            "abstention_reasons": md.get("abstention_reasons"),
            "spatial_evidence_audit": md.get("spatial_evidence_audit"),
            "candidate_adoption_audit": md.get("candidate_adoption_audit"),
            "evidence_audit": md.get("evidence_audit"),
            "review_action_permission_audit": md.get("review_action_permission_audit"),
            "independent_synthesis_calls": md.get("independent_synthesis_calls"),
            "verdict_validation": {
                k: vv.get(k) for k in ("status", "request_mode", "checks", "original_output",
                                       "original_verdict", "final_output", "final_verdict",
                                       "failure_reason", "objective_failure_reason",
                                       "extra_final_only", "turn_accounting") if k in vv},
        },
    }
    return out


def compact_record(record, group):
    if not isinstance(record, dict):
        return None
    r = dict(record)
    if group in ("F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        # drop repeated large trace-derived metadata; keep trace_path for provenance
        for k in ("evidence_chain",):
            r.pop(k, None)
        if isinstance(r.get("model_calls"), list):
            r["model_calls"] = compact_model_calls(r["model_calls"])
    return r


def build_index_flags(w, adoption_by):
    flags = set()
    truth_o = w.get("truth_overall"); truth_l = w.get("truth_local")
    for g in GROUPS:
        fo = w.get(f"{g}__formal_overall"); fl = w.get(f"{g}__formal_local")
        if truth_o == "Real" and fo == "Fake":
            flags.add("overall_false_positive"); flags.add("false_positive")
        if truth_o == "Fake" and fo == "Real":
            flags.add("overall_false_negative"); flags.add("false_negative")
        if truth_l == "Not tampered" and fl == "Tampered":
            flags.add("local_false_positive"); flags.add("false_positive")
        if truth_l == "Tampered" and fl == "Not tampered":
            flags.add("local_false_negative"); flags.add("false_negative")
        if fo == "Uncertain" or fl == "Uncertain":
            flags.add("abstention")
        if w.get(f"{g}__system_failure") in ("True", True):
            flags.add("system_failure")
        if w.get(f"{g}__evidence_check_status") not in (None, "", "pass", "pass_after_correction"):
            flags.add("evidence_check_failed")
        if w.get(f"{g}__format_retries") not in (None, "", 0, "0"):
            flags.add("format_retry")
    # inter-group verdict change among F/G/D/E formal overall or local
    combo = []
    for g in ("F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        combo.append((w.get(f"{g}__formal_overall"), w.get(f"{g}__formal_local")))
    if len(set(combo)) > 1:
        flags.add("verdict_changed_between_groups")
    for g in GROUPS:
        a = adoption_by.get((g, w["sample_id"]))
        if not a:
            continue
        if str(a.get("strong_hit_not_adopted")) == "True":
            flags.add("strong_evidence_not_adopted")
        if str(a.get("weak_evidence_over_adoption")) == "True":
            flags.add("weak_evidence_over_adoption")
        if str(a.get("visual_expert_conflict")) == "True":
            flags.add("visual_expert_conflict")
        if str(a.get("strong_fp_wrongly_adopted")) == "True":
            flags.add("strong_fp_wrongly_adopted")
        if str(a.get("pim_increment")) == "True":
            flags.add("pim_increment_evidence")
    return sorted(flags)


APP_JS = r"""
'use strict';
const FLAG_LABELS = {
  false_positive: '假阳性(总体/局部)',
  false_negative: '假阴性(总体/局部)',
  overall_false_positive: '总体假阳性 Real→Fake',
  overall_false_negative: '总体假阴性 Fake→Real',
  local_false_positive: '局部假阳性 Not tampered→Tampered',
  local_false_negative: '局部假阴性 Tampered→Not tampered',
  abstention: '弃权 Uncertain',
  system_failure: '系统失败 SYSTEM_FAILURE',
  strong_evidence_not_adopted: '强证据未采纳',
  weak_evidence_over_adoption: '弱证据过度采纳',
  visual_expert_conflict: '视觉-专家冲突',
  verdict_changed_between_groups: '组间结论变化(F/G/D/E)',
  evidence_check_failed: '证据校验失败',
  format_retry: '格式重试',
  strong_fp_wrongly_adopted: '强FP误采纳',
  pim_increment_evidence: 'PIM带来证据增量'
};
const GROUPS = ['A_probe','B_trufor','C_pim','F_fast','G_auto_deep','D_fixed_dual','E_fixed_triple'];
const GROUP_LABELS = {
  A_probe:'A PROBE单专家', B_trufor:'B TruFor单专家', C_pim:'C PIM单专家',
  F_fast:'F 自主快判A3', G_auto_deep:'G 自主深判B2', D_fixed_dual:'D 固定双专家', E_fixed_triple:'E 固定三专家'
};

function sampleMatches(s, f) {
  f = f || {};
  if (f.search) {
    const q = String(f.search).trim().toLowerCase();
    if (q && !(String(s.sample_id).toLowerCase().includes(q) || String(s.dataset||'').toLowerCase().includes(q))) return false;
  }
  if (f.dataset && s.dataset !== f.dataset) return false;
  if (f.content && s.content_class !== f.content) return false;
  if (f.era && s.era_bin !== f.era) return false;
  if (f.truthOverall && s.truth_overall !== f.truthOverall) return false;
  if (f.truthLocal && s.truth_local !== f.truthLocal) return false;
  if (f.flag && (!Array.isArray(s.flags) || !s.flags.includes(f.flag))) return false;
  return true;
}
function applyFilters(samples, f) { return samples.filter(s => sampleMatches(s, f)); }
function paginate(list, page, pageSize) {
  page = Math.max(1, page|0); pageSize = Math.max(1, pageSize|0);
  const pages = Math.max(1, Math.ceil(list.length / pageSize));
  page = Math.min(page, pages);
  const start = (page - 1) * pageSize;
  return {page, pages, pageSize, total: list.length, items: list.slice(start, start + pageSize)};
}
function computeSummary(list) {
  const byTruth = {}, byDataset = {}, flags = {};
  for (const s of list) {
    byTruth[s.truth_overall] = (byTruth[s.truth_overall]||0)+1;
    byDataset[s.dataset] = (byDataset[s.dataset]||0)+1;
    for (const fl of (s.flags||[])) flags[fl] = (flags[fl]||0)+1;
  }
  return {n:list.length, byTruth, byDataset, flags};
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {sampleMatches, applyFilters, paginate, computeSummary, FLAG_LABELS, GROUPS, GROUP_LABELS};
}
if (typeof document !== 'undefined') {
  const state = {all: [], filtered: [], filters: {}, page: 1, pageSize: 24, detailCache: {}};
  let meta = {};
  function esc(v) {
    return String(v===null||v===undefined?'':v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }
  function verdictClass(g, w, kind) {
    if (g === 'B_trufor' && kind === 'overall') return 'na';
    if (g === 'C_pim' && (kind === 'overall' || kind === 'local')) return 'na';
    if ((g === 'A_probe' || g === 'F_fast') && kind === 'local') return 'na';
    const val = kind === 'overall' ? w[g+'__formal_overall'] : w[g+'__formal_local'];
    const truth = kind === 'overall' ? w.truth_overall : w.truth_local;
    if (val === 'SYSTEM_FAILURE' || w[g+'__system_failure'] === true || w[g+'__system_failure'] === 'True') return 'bad-sf';
    if (val === 'Uncertain' || val === null || val === undefined || val === '') return 'warn';
    return val === truth ? 'good' : 'bad';
  }
  function displayVal(g, w, kind) {
    if (g === 'B_trufor' && kind === 'overall') return 'N/A';
    if (g === 'C_pim') return kind === 'overall' ? '无图级分' : '仅图';
    if ((g === 'A_probe' || g === 'F_fast') && kind === 'local') return '—';
    const val = kind === 'overall' ? w[g+'__formal_overall'] : w[g+'__formal_local'];
    return val === null || val === undefined || val === '' ? '—' : val;
  }
  function populateFilters() {
    const uniq = key => [...new Set(state.all.map(s => s[key]).filter(Boolean))].sort();
    const fill = (id, arr, label) => {
      const el = document.getElementById(id);
      el.innerHTML = `<option value="">${label}：全部</option>` + arr.map(x => `<option value="${esc(x)}">${esc(x)}</option>`).join('');
    };
    fill('f_dataset', uniq('dataset'), '数据集');
    fill('f_content', uniq('content_class'), '内容域');
    fill('f_era', uniq('era_bin'), '年代');
    fill('f_truth_o', uniq('truth_overall'), '真值总体');
    fill('f_truth_l', uniq('truth_local'), '真值局部');
    const sel = document.getElementById('f_flag');
    sel.innerHTML = '<option value="">标记筛选：全部</option>' + Object.keys(FLAG_LABELS).map(k => `<option value="${k}">${esc(FLAG_LABELS[k])}</option>`).join('');
  }
  function readFilters() {
    return {
      search: document.getElementById('f_search').value,
      dataset: document.getElementById('f_dataset').value,
      content: document.getElementById('f_content').value,
      era: document.getElementById('f_era').value,
      truthOverall: document.getElementById('f_truth_o').value,
      truthLocal: document.getElementById('f_truth_l').value,
      flag: document.getElementById('f_flag').value
    };
  }
  function renderSummary() {
    const sm = computeSummary(state.filtered);
    const flagBits = Object.entries(sm.flags).sort((a,b)=>b[1]-a[1]).slice(0,10).map(([k,v]) => `${esc(FLAG_LABELS[k]||k)} ${v}`).join(' · ');
    document.getElementById('summary_bar').innerHTML = `筛选后 <b>${sm.n}</b> / ${state.all.length} 图 · 真值 ${Object.entries(sm.byTruth).map(([k,v])=>k+' '+v).join(' / ')}<br><span class="muted">${flagBits}</span>`;
  }
  function cardHtml(s) {
    const chips = GROUPS.map(g => {
      const o = displayVal(g, s, 'overall'); const l = displayVal(g, s, 'local');
      return `<span class="chip ${verdictClass(g,s,'overall')}" title="${GROUP_LABELS[g]} 总体">${g[0]}:${esc(o)}</span>` +
             (['B_trufor','G_auto_deep','D_fixed_dual','E_fixed_triple'].includes(g) ? `<span class="chip ${verdictClass(g,s,'local')}" title="${GROUP_LABELS[g]} 局部">${g[0]}局部:${esc(l)}</span>` : '');
    }).join('');
    const flagHtml = (s.flags||[]).slice(0,5).map(f => `<span class="flag">${esc(FLAG_LABELS[f]||f)}</span>`).join('');
    return `<article class="card" data-sid="${esc(s.sample_id)}">
      <div class="thumb-wrap"><img loading="lazy" decoding="async" src="${esc(s.thumb)}" alt="${esc(s.sample_id)}" onerror="this.style.opacity=.2"></div>
      <div class="card-body">
        <div class="sid">${esc(s.sample_id)} <span class="muted">b${esc(s.batch)}·#${esc(s.order)}</span></div>
        <div class="meta">${esc(s.dataset)} · ${esc(s.content_class)} · ${esc(s.era_bin)}</div>
        <div class="truth">真值 <b>${esc(s.truth_overall)}</b> / <b>${esc(s.truth_local)}</b> · ${esc(s.mask_kind)}</div>
        <div class="chips">${chips}</div>
        <div class="flags">${flagHtml}</div>
        <button class="detail-btn" data-sid="${esc(s.sample_id)}">查看七组详情</button>
      </div></article>`;
  }
  function renderGrid() {
    const pg = paginate(state.filtered, state.page, state.pageSize);
    state.page = pg.page;
    document.getElementById('grid').innerHTML = pg.items.map(cardHtml).join('');
    const pager = document.getElementById('pager');
    pager.innerHTML = `<button id="prev_page" ${pg.page<=1?'disabled':''}>上一页</button>
      <span>第 ${pg.page} / ${pg.pages} 页 · 共 ${pg.total} 图 · 每页 ${pg.pageSize}</span>
      <button id="next_page" ${pg.page>=pg.pages?'disabled':''}>下一页</button>`;
    document.getElementById('prev_page').onclick = () => { state.page--; renderGrid(); window.scrollTo(0,0); };
    document.getElementById('next_page').onclick = () => { state.page++; renderGrid(); window.scrollTo(0,0); };
    const pager2 = document.getElementById('pager_bottom');
    pager2.innerHTML = pager.innerHTML;
    document.getElementById('prev_page_b').onclick = () => { state.page--; renderGrid(); window.scrollTo(0,0); };
    document.getElementById('next_page_b').onclick = () => { state.page++; renderGrid(); window.scrollTo(0,0); };
    document.querySelectorAll('.detail-btn').forEach(b => b.onclick = () => openDetail(b.dataset.sid));
    document.querySelectorAll('.card .thumb-wrap').forEach(t => t.onclick = () => openDetail(t.parentElement.dataset.sid));
  }
  function applyAndRender(resetPage=true) {
    if (resetPage) state.page = 1;
    state.filters = readFilters();
    state.filtered = applyFilters(state.all, state.filters);
    renderSummary(); renderGrid();
  }
  function pretty(obj) { return esc(JSON.stringify(obj, null, 1)); }
  function ioUColor(v) { return v===null||v===undefined ? '' : (v>0 ? (v>=0.5?'good':(v>=0.1?'warn':'bad')) : 'bad'); }
  function renderDetail(d) {
    const t = d.truth; const s = d.index;
    let h = `<div class="modal-head"><div><b>${esc(d.sample_id)}</b> · ${esc(t.dataset)} · ${esc(t.module)} · 真值 ${esc(t.truth_overall)} / ${esc(t.truth_local)} · mask=${esc(t.mask_kind)} · content=${esc(t.content_class)} · era=${esc(t.era_bin)} · unseen=${esc(t.history_unseen_dataset)}</div><button id="close_modal">关闭 ✕</button></div>`;
    h += `<div class="asset-grid">`;
    const assets = d.assets || {};
    for (const [key, label] of [['original','原图'],['overlay','真值掩码叠加'],['mask','真值掩码'],['trufor_anomaly','TruFor响应图'],['trufor_reliability','TruFor可靠性'],['pim_response','PIM响应图']]) {
      if (assets[key]) h += `<figure><a href="${esc(assets[key])}" target="_blank"><img loading="lazy" decoding="async" src="${esc(assets[key])}" alt="${label}"></a><figcaption>${label}</figcaption></figure>`;
    }
    h += `</div>`;
    h += `<h3>专家原始输出/分数/候选</h3><div class="expert-grid">`;
    h += `<div class="panel"><b>A PROBE</b><pre>${pretty(d.experts && d.experts.A_probe)}</pre></div>`;
    h += `<div class="panel"><b>B TruFor</b><pre>${pretty(d.experts && d.experts.B_trufor)}</pre></div>`;
    h += `<div class="panel"><b>C PIM</b><pre>${pretty(d.experts && d.experts.C_pim)}</pre></div>`;
    h += `</div>`;
    h += `<h3>七组结论并排</h3><table class="cmp"><thead><tr><th>组</th><th>formal总体</th><th>raw总体</th><th>formal局部</th><th>raw局部</th><th>probe分</th><th>TruFor分</th><th>调用顺序</th><th>证据校验</th><th>synthesis</th><th>failure</th></tr></thead><tbody>`;
    for (const g of GROUPS) {
      const gg = (s || {});
      h += `<tr><td>${esc(GROUP_LABELS[g])}</td>`
        + `<td class="${verdictClass(g,gg,'overall')}">${esc(displayVal(g,gg,'overall'))}</td>`
        + `<td>${esc(gg[g+'__raw_overall'] ?? '—')}</td>`
        + `<td class="${verdictClass(g,gg,'local')}">${esc(displayVal(g,gg,'local'))}</td>`
        + `<td>${esc(gg[g+'__raw_local'] ?? '—')}</td>`
        + `<td>${esc(gg[g+'__score_probe'] ?? '—')}</td><td>${esc(gg[g+'__score_trufor'] ?? '—')}</td>`
        + `<td>${esc(gg[g+'__executed_order'] ?? '—')}</td><td>${esc(gg[g+'__evidence_check_status'] ?? '—')}</td>`
        + `<td>${esc(gg[g+'__synthesis_status'] ?? '—')}</td><td>${esc(gg[g+'__failure_category'] ?? '—')}</td></tr>`;
    }
    h += `</tbody></table>`;
    h += `<h3>各组详细记录 / 证据包 / 完整对话 / 实际调用过程</h3><div class="tabs">` + GROUPS.map(g => `<button class="g-tab" data-g="${g}">${g[0]} ${esc(GROUP_LABELS[g])}</button>`).join('') + `</div><div id="group_panel"></div>`;
    for (const g of GROUPS) {
      const gd = (d.groups && d.groups[g]) || {};
      let p = `<div class="g-detail" id="panel_${g}" style="display:none">`;
      p += `<div class="flags">${((d.index||{}).flags||[]).map(f=>`<span class="flag">${esc(FLAG_LABELS[f]||f)}</span>`).join('')}</div>`;
      p += `<h4>${esc(GROUP_LABELS[g])} 记录摘要</h4><pre>${pretty(gd.summary)}</pre>`;
      if (gd.candidates) p += `<h4>候选区域</h4><pre>${pretty(gd.candidates)}</pre>`;
      if (gd.trace) {
        p += `<details open><summary>完整对话（${ (gd.trace.conversations||[]).length }条消息）</summary>`;
        (gd.trace.conversations||[]).forEach((m,i) => {
          p += `<div class="msg"><div class="msg-role">#${i+1} ${esc(m.from)}</div><pre>${esc(m.value)}</pre></div>`;
        });
        p += `</details>`;
        p += `<details><summary>证据链 / 实际证据包（evidence_chain ${ (gd.trace.evidence_chain||[]).length }条）</summary><pre>${pretty(gd.trace.evidence_chain)}</pre></details>`;
        p += `<details><summary>实际调用过程 / 模型输入输出（model_calls ${ (gd.trace.metadata.model_calls||[]).length }条；含格式重试与有效输出）</summary><pre>${pretty(gd.trace.metadata.model_calls)}</pre></details>`;
        p += `<details><summary>调查事件 / LAST CHECK / 固定动作 / 校验详情</summary><pre>${pretty({forced_calls: gd.forced_calls, investigation_events: gd.trace.metadata.investigation_events, last_check_checks: gd.trace.metadata.last_check_checks, last_check_unresolved: gd.trace.metadata.last_check_unresolved, first_verdict_attempt: gd.trace.metadata.first_verdict_attempt, verdict_validation: gd.trace.metadata.verdict_validation, candidate_adoption_audit: gd.trace.metadata.candidate_adoption_audit, spatial_evidence_audit: gd.trace.metadata.spatial_evidence_audit})}</pre></details>`;
        p += `<details><summary>系统提示/元数据（sha16=${esc((gd.trace.metadata.system_prompt||{}).sha256)}，完整提示见 data/prompts.json）</summary><pre>${pretty(gd.trace.metadata.abstention_reasons)}</pre></details>`;
      }
      p += `<details><summary>完整记录（不含重复元数据）</summary><pre>${pretty(gd.record)}</pre></details>`;
      p += `</div>`;
      h += p;
    }
    document.getElementById('detail_body').innerHTML = h;
    document.getElementById('modal').style.display = 'flex';
    let cur = 'G_auto_deep';
    function selTab(g) {
      document.querySelectorAll('.g-tab').forEach(b => b.classList.toggle('active', b.dataset.g === g));
      document.querySelectorAll('.g-detail').forEach(el => el.style.display = el.id === 'panel_'+g ? 'block' : 'none');
    }
    document.querySelectorAll('.g-tab').forEach(b => b.onclick = () => selTab(b.dataset.g));
    selTab(cur);
    document.getElementById('close_modal').onclick = () => { document.getElementById('modal').style.display='none'; document.getElementById('detail_body').innerHTML=''; };
  }
  async function openDetail(sid) {
    const modal = document.getElementById('modal');
    document.getElementById('detail_body').innerHTML = '<div class="loading">加载样本明细中…</div>';
    modal.style.display = 'flex';
    try {
      if (!state.detailCache[sid]) {
        const resp = await fetch('data/sample/' + encodeURIComponent(sid) + '.json');
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        state.detailCache[sid] = await resp.json();
      }
      renderDetail(state.detailCache[sid]);
    } catch (err) {
      document.getElementById('detail_body').innerHTML = '<div class="loading">加载失败: ' + esc(err.message) + '</div>';
    }
  }
  async function initApp() {
    const resp = await fetch('data/samples_index.json');
    state.all = await resp.json();
    try { meta = await (await fetch('data/workbench_meta.json')).json(); } catch(e) { meta = {}; }
    populateFilters();
    ['f_search','f_dataset','f_content','f_era','f_truth_o','f_truth_l','f_flag'].forEach(id => {
      const el = document.getElementById(id);
      el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', () => applyAndRender(true));
    });
    document.getElementById('f_pagesize').onchange = (e) => { state.pageSize = parseInt(e.target.value,10)||24; applyAndRender(true); };
    document.getElementById('reset_filters').onclick = () => {
      ['f_search','f_dataset','f_content','f_era','f_truth_o','f_truth_l','f_flag'].forEach(id => document.getElementById(id).value='');
      applyAndRender(true);
    };
    document.getElementById('meta_line').textContent = meta.title ? (meta.title + ' · ' + (meta.n_samples||0) + '图 · ' + (meta.generated_at||'')) : '';
    applyAndRender(true);
  }
  window.addEventListener('DOMContentLoaded', initApp);
}
"""


CSS = """
*{box-sizing:border-box} body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;background:#f5f6f8;color:#1d2733}
header{position:sticky;top:0;z-index:20;background:#fff;border-bottom:1px solid #d9dee5;padding:10px 16px}
header h1{margin:0 0 4px;font-size:18px}.muted{color:#66717f;font-size:12px}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.filters input,.filters select,.filters button{font-size:12px;padding:5px 7px;border:1px solid #cfd6df;border-radius:5px;background:#fff}
#summary_bar{font-size:12px;margin-top:6px;line-height:1.5}
main{padding:12px 16px 40px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(255px,1fr));gap:10px}
.card{background:#fff;border:1px solid #d9dee5;border-radius:8px;overflow:hidden;display:flex;flex-direction:column}
.thumb-wrap{height:170px;background:#eef1f5;cursor:pointer;display:flex;align-items:center;justify-content:center}
.thumb-wrap img{max-width:100%;max-height:100%;object-fit:contain}
.card-body{padding:8px;font-size:12px;display:flex;flex-direction:column;gap:4px}
.sid{font-weight:600;font-size:12px}.meta,.truth{color:#4b5663}
.chips{display:flex;flex-wrap:wrap;gap:3px}.chip{font-size:10px;padding:1px 4px;border-radius:3px;border:1px solid #cfd6df;background:#f7f8fa}
.chip.good{background:#e8f6ec;border-color:#8cc79d;color:#145a2b}.chip.warn{background:#fff6df;border-color:#e5c16b;color:#7a5200}
.chip.bad{background:#fdeaea;border-color:#e19a9a;color:#8a1c1c}.chip.bad-sf{background:#f4e2f7;border-color:#b67bc4;color:#5a176a}.chip.na{opacity:.55}
.flags{display:flex;flex-wrap:wrap;gap:3px}.flag{font-size:10px;background:#f0f3f8;border:1px solid #d0d8e2;border-radius:3px;padding:1px 4px}
.detail-btn{font-size:12px;padding:4px;border:1px solid #9db3cc;background:#f3f7fc;border-radius:5px;cursor:pointer}
.pager{display:flex;align-items:center;justify-content:center;gap:10px;margin:10px 0;font-size:13px}
.pager button{padding:4px 10px;border:1px solid #cfd6df;border-radius:5px;background:#fff;cursor:pointer}
#modal{display:none;position:fixed;inset:0;z-index:50;background:rgba(15,20,28,.55);align-items:flex-start;justify-content:center;padding:16px}
.modal-box{background:#fff;width:min(1500px,98vw);max-height:94vh;overflow:auto;border-radius:10px;padding:12px 14px}
.modal-head{display:flex;justify-content:space-between;gap:10px;align-items:center;font-size:13px;border-bottom:1px solid #dfe4ea;padding-bottom:6px}
#close_modal{font-size:13px;padding:4px 10px;border:1px solid #cfd6df;border-radius:5px;background:#fff;cursor:pointer}
.asset-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px;margin:10px 0}
.asset-grid figure{margin:0;border:1px solid #dfe4ea;border-radius:6px;padding:4px;background:#fafbfc}
.asset-grid img{width:100%;height:190px;object-fit:contain;background:#f0f2f5}
.asset-grid figcaption{font-size:11px;color:#5a6572;text-align:center;margin-top:3px}
.expert-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:8px}
.panel{border:1px solid #dfe4ea;border-radius:6px;padding:6px;background:#fafbfc;font-size:11px}
pre{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f7f9fb;border:1px solid #e7ebf0;border-radius:4px;padding:6px;max-height:420px;overflow:auto}
table.cmp{border-collapse:collapse;width:100%;font-size:11px}table.cmp td,table.cmp th{border:1px solid #dfe4ea;padding:4px 5px}
td.good{background:#e8f6ec}td.warn{background:#fff6df}td.bad{background:#fdeaea}td.bad-sf{background:#f4e2f7}td.na{color:#8b98a8}
.tabs{display:flex;flex-wrap:wrap;gap:5px;margin:8px 0}.g-tab{font-size:12px;padding:5px 8px;border:1px solid #cfd6df;border-radius:5px;background:#fff;cursor:pointer}.g-tab.active{background:#284b7a;color:#fff;border-color:#284b7a}
.msg{border:1px solid #dfe4ea;border-radius:5px;margin:5px 0;padding:4px}.msg-role{font-size:11px;font-weight:600;color:#345}
.loading{padding:20px;color:#555}details{margin:6px 0;font-size:12px}summary{cursor:pointer;font-weight:600}
@media(max-width:700px){.grid{grid-template-columns:repeat(auto-fill,minmax(170px,1fr))}.thumb-wrap{height:120px}}
"""

INDEX_HTML = """<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>benchmark2000 七组正式评测审核工作台</title><link rel="stylesheet" href="style.css"></head>
<body>
<header>
  <h1>benchmark2000 七组正式评测审核工作台</h1>
  <div class="muted" id="meta_line">加载中…</div>
  <div class="filters">
    <input id="f_search" placeholder="sample_id / 数据集搜索">
    <select id="f_dataset"></select><select id="f_content"></select><select id="f_era"></select>
    <select id="f_truth_o"></select><select id="f_truth_l"></select><select id="f_flag"></select>
    <select id="f_pagesize"><option value="12">12/页</option><option value="24" selected>24/页</option><option value="48">48/页</option><option value="96">96/页</option></select>
    <button id="reset_filters">重置筛选</button>
    <a href="../benchmark2000_seven_group_workbench_20261226.zip" style="font-size:12px;margin-left:auto">独立ZIP下载（同目录上层，SHA256见 .sha256）</a>
  </div>
  <div id="summary_bar"></div>
</header>
<main>
  <div class="pager" id="pager"></div>
  <div class="grid" id="grid"></div>
  <div class="pager" id="pager_bottom"><button id="prev_page_b">上一页</button><span id="pager_b_text"></span><button id="next_page_b">下一页</button></div>
  <div class="muted" style="margin-top:12px">说明：B/C 无正式整体裁决（C 仅响应图，不转换峰值）；F 无正式局部裁决；A 无局部裁决/弃权；D/E 固定动作由程序注入，与真实MLLM调用分开记录。所有采纳/冲突/失败标签为客观规则或运行时自动归因，非人工审核。资源/完整指标/独立ZIP完整性见 data/workbench_meta.json 与 workbench_integrity.json。</div>
</main>
<div id="modal" role="dialog" aria-modal="true"><div class="modal-box"><div id="detail_body"></div></div></div>
<script src="app.js"></script>
</body></html>"""


def build_workbench(batch_start=1, batch_end=100, out_dir=None, make_zip=True):
    out = Path(out_dir) if out_dir else (C.REVIEW / "workbench")
    out.mkdir(parents=True, exist_ok=True)
    (out / "data/sample").mkdir(parents=True, exist_ok=True)
    for sub in ("images", "thumbs", "masks", "overlays", "maps"):
        (out / "assets" / sub).mkdir(parents=True, exist_ok=True)
    # load analysis artifacts if present
    summary = jload(C.EXP / "summary.json", {}) or {}
    wide = jload(C.ANALYSIS / "per_image_wide.json", []) or []
    wide_by = {r["sample_id"]: r for r in wide}
    adoption_by = {}
    import csv as _csv
    ap = C.ANALYSIS / "expert_adoption_analysis.csv"
    if ap.exists():
        with ap.open(encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                adoption_by[(r["group"], r["sample_id"])] = r
    truth_all = jload(C.MANIFESTS / "offline_truth_benchmark2000.json")["truth"]
    samples = jload(C.MANIFESTS / "samples_2000_anonymous.json")["samples"]
    samples = [s for s in samples if batch_start <= int(s.get("batch", 1)) <= batch_end]
    prompts = jload(C.CONFIG / "prompt_snapshot.json", {}) or {}
    jwrite(out / "data/prompts.json", prompts)
    index = []
    n_missing_assets = 0
    t0 = time.time()
    for batch in range(batch_start, batch_end + 1):
        b_samples = [s for s in samples if int(s.get("batch", 1)) == batch]
        if not b_samples:
            continue
        # load records for this batch per group
        batch_recs = {}
        for g in GROUPS:
            d = C.group_out_dir(g, batch)
            rows = jload(d / "records.json", None)
            if not isinstance(rows, list):
                rows = load_jsonl(d / "records.jsonl")
            batch_recs[g] = {r["sample_id"]: r for r in rows if isinstance(r, dict) and r.get("sample_id")}
        for s in b_samples:
            sid = s["sample_id"]; t = truth_all.get(sid) or {}
            if sid not in wide_by:
                # minimal fallback index if analysis wide missing
                wide_by[sid] = {"sample_id": sid, "batch": t.get("batch"), "order": t.get("order"),
                                "dataset": t.get("dataset"), "truth_overall": t.get("truth_overall"),
                                "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
                                "era_bin": t.get("era_bin"), "mask_kind": t.get("mask_kind")}
            w = wide_by[sid]
            # assets
            img_field = str(t.get("image") or f"images/{sid}.jpg")
            src_img = (ROOT / img_field) if img_field.startswith("dataset/") else (C.DATA / img_field)
            rel_img = f"assets/images/{sid}.jpg"
            ok_img = hardlink_or_copy(src_img, out / rel_img)
            rel_thumb = f"assets/thumbs/{sid}.jpg"
            make_thumb(src_img, out / rel_thumb, 360, 70)
            assets = {"original": rel_img if ok_img else None,
                      "thumb": rel_thumb if (out / rel_thumb).exists() else (rel_img if ok_img else None)}
            if t.get("mask_rel"):
                src_mask = C.DATA / t["mask_rel"]
                rel_mask = f"assets/masks/{sid}.png"
                if hardlink_or_copy(src_mask, out / rel_mask): assets["mask"] = rel_mask
                rel_over = f"assets/overlays/{sid}.jpg"
                if make_overlay(src_img, src_mask, out / rel_over): assets["overlay"] = rel_over
            # maps from B/C records
            brec = batch_recs["B_trufor"].get(sid) or {}
            btf = brec.get("trufor") or {}
            for key, fld, dstname in (("trufor_anomaly", "anomaly_map_png", f"{sid}__trufor_anomaly.png"),
                                      ("trufor_reliability", "reliability_map_png", f"{sid}__trufor_reliability.png")):
                p = btf.get(fld)
                if p:
                    src = ROOT / p if not Path(p).is_absolute() else Path(p)
                    rel = f"assets/maps/{dstname}"
                    if hardlink_or_copy(src, out / rel): assets[key] = rel
            crec = batch_recs["C_pim"].get(sid) or {}
            pm = crec.get("pim") or {}
            p = pm.get("response_map_png")
            if p:
                src = ROOT / p if not Path(p).is_absolute() else Path(p)
                rel = f"assets/maps/{sid}__pim_response.png"
                if hardlink_or_copy(src, out / rel): assets["pim_response"] = rel
            # expert detail objects
            experts = {
                "A_probe": {k: (batch_recs["A_probe"].get(sid) or {}).get(k) for k in ("probe", "group", "sample_id", "image_sha256", "image_size")},
                "B_trufor": {k: (batch_recs["B_trufor"].get(sid) or {}).get(k) for k in ("trufor", "group", "sample_id", "image_sha256", "image_size")},
                "C_pim": {k: (batch_recs["C_pim"].get(sid) or {}).get(k) for k in ("pim", "group", "sample_id", "image_sha256", "image_size")},
            }
            groups_detail = {}
            for g in GROUPS:
                r = batch_recs[g].get(sid) or {}
                if g == "A_probe":
                    groups_detail[g] = {"summary": {"probe": r.get("probe")}, "record": compact_record(r, g)}
                elif g == "B_trufor":
                    tf = r.get("trufor") or {}
                    groups_detail[g] = {"summary": {"trufor": {k: tf.get(k) for k in ("score", "threshold", "local_decision", "strong_candidate", "strength_basis", "stats", "region_summary")}},
                                        "candidates": tf.get("candidates"), "record": compact_record(r, g)}
                elif g == "C_pim":
                    pmr = r.get("pim") or {}
                    groups_detail[g] = {"summary": {"pim": {k: pmr.get(k) for k in ("has_image_level_score", "raw_metric", "has_high_response", "strong_candidate", "stats", "region_summary", "threshold_diagnostics")}},
                                        "candidates": pmr.get("candidates"), "record": compact_record(r, g)}
                else:
                    trace = {}
                    tp = r.get("trace_path")
                    if tp:
                        p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
                        trace = jload(p, {}) or {}
                    proj = project_prediction(r, trace)
                    groups_detail[g] = {
                        "summary": {
                            "verdict": r.get("verdict"), "local_manipulation": r.get("local_manipulation"),
                            "formal_overall": proj.get("valid_overall"), "raw_overall": proj.get("raw_overall"),
                            "formal_local": proj.get("valid_local"), "raw_local": proj.get("raw_local"),
                            "verdict_status": r.get("verdict_status"), "failure_category": proj.get("failure_category"),
                            "failure_reason": (proj.get("final_status") or {}).get("failure_reason"),
                            "evidence_check_status": r.get("evidence_check_status"),
                            "synthesis_status": r.get("synthesis_status"),
                            "synthesis_failure_reason": r.get("synthesis_failure_reason"),
                            "executed_order": r.get("executed_order"), "expert_calls": r.get("expert_calls"),
                            "score_probe": r.get("probe_score"), "score_trufor": r.get("trufor_score"),
                            "report": r.get("report"), "reasoning": r.get("reasoning"),
                            "synthesis": r.get("synthesis"), "suspicious_regions": r.get("suspicious_regions"),
                            "evidence_audit": r.get("evidence_audit"),
                            "candidate_adoption_audit_summary": r.get("candidate_adoption_audit_summary"),
                            "last_check_checks": r.get("last_check_checks"),
                            "forced_call_sequence": r.get("forced_call_sequence"),
                            "fixed_calls_verified": r.get("fixed_calls_verified"),
                            "group_config": r.get("group_config"),
                            "model_turns": r.get("model_turns"), "model_calls_n": len(r.get("model_calls") or []),
                            "input_tokens": r.get("input_tokens"), "generated_tokens": r.get("generated_tokens"),
                            "format_retries": r.get("format_retries"), "protocol_violations": r.get("protocol_violations"),
                            "peak_vram_gb": r.get("peak_vram_gb"),
                            "trace_path": r.get("trace_path"),
                        },
                        "forced_calls": r.get("forced_calls"),
                        "record": compact_record(r, g),
                        "trace": compact_trace(trace),
                    }
            flags = build_index_flags(w, adoption_by)
            st = os.stat(out / rel_img).st_size if (out / rel_img).exists() else 0
            idx = {
                "sample_id": sid, "batch": t.get("batch", batch), "order": t.get("order"),
                "dataset": t.get("dataset"), "module": t.get("module"),
                "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
                "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
                "content_label": t.get("content_label"), "era_bin": t.get("era_bin"),
                "era_year": t.get("era_year"), "mask_kind": t.get("mask_kind"),
                "mask_area_ratio": t.get("mask_area_ratio"), "localization_scope": t.get("localization_scope"),
                "primary_metric_eligible": t.get("localization_primary_metric_eligible"),
                "history_unseen_dataset": t.get("history_unseen_dataset"),
                "thumb": rel_thumb if (out / rel_thumb).exists() else rel_img,
                "flags": flags,
                "strong_evidence_not_adopted": "strong_evidence_not_adopted" in flags,
                "verdict_changed_between_groups": "verdict_changed_between_groups" in flags,
            }
            for g in GROUPS:
                for k in ("formal_overall", "raw_overall", "formal_local", "raw_local",
                          "overall_state", "local_state", "system_failure", "failure_category",
                          "score_probe", "score_trufor", "expert_calls", "first_tool",
                          "executed_order", "strong_candidate_n", "evidence_check_status",
                          "synthesis_status", "model_turns", "input_tokens", "generated_tokens",
                          "format_retries", "protocol_violations", "elapsed_s",
                          "end_to_end_elapsed_s", "peak_vram_gb", "loc_iou_bbox",
                          "loc_iou_mask", "loc_hit_bbox", "fixed_calls_n", "fixed_calls_verified",
                          "last_check_retests", "pim_review_calls"):
                    idx[g + "__" + k] = w.get(g + "__" + k)
            detail = {"sample_id": sid, "truth": {k: t.get(k) for k in (
                "sample_id", "batch", "order", "dataset", "module", "truth_group", "truth_overall",
                "truth_local", "content_class", "content_label", "edit_method", "edit_detail",
                "generator", "era_bin", "era_year", "mask_kind", "mask_rel", "mask_area_ratio",
                "mask_subsets", "localization_scope", "localization_primary_metric_eligible",
                "imd2020_localization_ambiguous", "history_unseen_dataset", "source_id",
                "base_group", "donor_group", "candidate_id")},
                "index": idx, "assets": assets, "experts": experts, "groups": groups_detail}
            jwrite(out / "data/sample" / f"{sid}.json", detail)
            index.append(idx)
        print(f"[workbench] batch{batch:03d} -> index={len(index)} elapsed={round(time.time()-t0,1)}s", flush=True)
    index.sort(key=lambda x: (int(x.get("batch") or 0), int(x.get("order") or 0)))
    jwrite(out / "data/samples_index.json", index)
    meta = {"schema": "benchmark2000_workbench_meta_14200/1", "title": "benchmark2000 七组正式评测审核工作台",
            "generated_at": C.ts(), "n_samples": len(index), "groups": GROUPS,
            "datasets": dict(collections.Counter(x["dataset"] for x in index)),
            "flags": dict(collections.Counter(f for x in index for f in x.get("flags") or [])),
            "zip_name": "benchmark2000_seven_group_workbench_20261226.zip",
            "prompt_hashes": {"A3": C.A3_PROMPT_SHA16, "B2": C.B2_PROMPT_SHA16,
                              "synthesis": C.SYNTH_PROMPT_SHA16, "D_fixed_dual": "d27816b5b249486c"},
            "note": "完整对话为冻结轨迹原样；model_calls仅去除重复system prompt文本/context_audit以控制体积，保留有效/无效输出、格式重试与修正字段；系统提示快照见data/prompts.json。"}
    jwrite(out / "data/workbench_meta.json", meta)
    (out / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (out / "app.js").write_text(APP_JS, encoding="utf-8")
    (out / "style.css").write_text(CSS, encoding="utf-8")
    (out / "README.md").write_text(
        "# benchmark2000 七组正式评测审核工作台\n\n"
        "- 打开 `index.html`（需通过本地HTTP服务器或解压后HTTP访问，浏览器 file:// 下 fetch 可能受限）。\n"
        "- 2000图卡片分页/懒加载缩略图；点击卡片查看原图、真值掩码/叠加、TruFor响应+可靠性、PIM响应、七组结论并排、专家分数/候选、实际证据包、完整对话与实际调用过程。\n"
        "- 筛选：数据集/内容/年代/真值/各类假阳性假阴性/弃权/系统失败/强证据未采纳/组间结论变化等。\n"
        "- 所有标签为自动规则/统计，不是人工审核。\n", encoding="utf-8")
    # integrity check of all referenced assets/details
    missing = []
    for rec in index:
        sid = rec["sample_id"]
        if not (out / "data/sample" / f"{sid}.json").exists():
            missing.append(f"detail:{sid}")
        for k in ("thumb",):
            p = rec.get(k)
            if p and not (out / p).exists():
                missing.append(p)
    # check asset references in sample details
    valid_assets = collections.Counter()
    for rec in index:
        d = jload(out / "data/sample" / f"{rec['sample_id']}.json", {})
        for k, v in (d.get("assets") or {}).items():
            if v:
                valid_assets[k] += 1
                if not (out / v).exists():
                    missing.append(v)
    manifest = {
        "schema": "benchmark2000_workbench_integrity_14200/1", "generated_at": C.ts(),
        "n_samples": len(index), "missing_n": len(missing), "missing": missing[:50],
        "asset_counts": dict(valid_assets),
        "n_files": sum(1 for p in out.rglob("*") if p.is_file()),
        "bytes": sum(p.stat().st_size for p in out.rglob("*") if p.is_file()),
        "core_files_sha256": {f: sha256_file(out / f) for f in ("index.html", "app.js", "style.css", "data/samples_index.json", "data/workbench_meta.json")},
        "all_assets_verified": len(missing) == 0,
    }
    jwrite(out.parent / "workbench_integrity.json", manifest)
    zip_info = None
    if make_zip:
        zpath = out.parent / "benchmark2000_seven_group_workbench_20261226.zip"
        manifest_path = out.parent / "benchmark2000_seven_group_workbench_20261226.files_sha256.txt"
        all_files = sorted(p for p in out.rglob("*") if p.is_file())
        # hashes for all files
        with manifest_path.open("w", encoding="utf-8") as fh:
            for p in all_files:
                fh.write(f"{sha256_file(p)}  {p.relative_to(out)}\n")
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
            for p in all_files:
                zf.write(p, arcname=str(p.relative_to(out)))
        zsha = sha256_file(zpath)
        (out.parent / "benchmark2000_seven_group_workbench_20261226.zip.sha256").write_text(f"{zsha}  {zpath.name}\n", encoding="utf-8")
        zip_info = {"path": str(zpath), "bytes": zpath.stat().st_size, "sha256": zsha,
                    "files_manifest": str(manifest_path), "n_files": len(all_files)}
        manifest["zip"] = zip_info
        jwrite(out.parent / "workbench_integrity.json", manifest)
    print(json.dumps({"out": str(out), "n_samples": len(index), "missing": len(missing),
                      "asset_counts": dict(valid_assets), "zip": zip_info}, ensure_ascii=False, indent=1), flush=True)
    return {"out": str(out), "manifest": manifest, "zip": zip_info, "index_n": len(index)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--no-zip", action="store_true")
    args = ap.parse_args(argv)
    C.ensure_dirs()
    build_workbench(args.batch_start, args.batch_end, args.out_dir, make_zip=not args.no_zip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
