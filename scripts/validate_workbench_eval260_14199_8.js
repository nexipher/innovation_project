#!/usr/bin/env node
/* DOM-stub validation of §14.199.8 260-case workbench: corrected metrics panel,
   deep8 special audit, 57-degradation filters, assets and cross-file consistency. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2] || '/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/eval260_version_selection_14199_8_20261226/review';
const analysis = path.resolve(root, '..', 'analysis');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const dataJs = fs.readFileSync(path.join(root, 'wb_data.js'), 'utf8');
const m = html.match(/<script src="wb_data\.js"><\/script><script>([\s\S]*?)<\/script>/);
if (!m) throw new Error('inline script not found');
const inline = m[1];
function El(id) {
  this.id = id || ''; this.innerHTML = ''; this.textContent = ''; this.value = '';
  this.children = []; this.dataset = {}; this.style = {}; this._listeners = {};
  this.tagName = ''; this.src = '';
  this.classList = { add() {}, remove() {}, toggle() {} };
}
El.prototype.appendChild = function (c) { this.children.push(c); return c; };
El.prototype.addEventListener = function (ev, fn) { this._listeners[ev] = fn; };
const els = {};
function getEl(id) { if (!els[id]) els[id] = new El(id); return els[id]; }
const document = {
  getElementById: getEl,
  createElement: function (tag) { const e = new El(''); e.tagName = String(tag).toUpperCase(); return e; },
  addEventListener: function () {},
};
const sandbox = { console, document };
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(dataJs, sandbox);
vm.runInContext(inline, sandbox);
const D = sandbox.WB_DATA;
const listEl = getEl('list'), qEl = getEl('q'), fEl = getEl('filters');
function cardCount() { return (listEl.innerHTML.match(/<section class="card"/g) || []).length; }
const results = {};
results.initial_cards = cardCount();
if (results.initial_cards !== D.n || D.n !== 260) throw new Error(`initial cards ${results.initial_cards} != D.n=${D.n}`);
if (D.n !== 260) throw new Error('expected 260 cases');
const searchId = D.cases[0].sample_id;
qEl.value = searchId; qEl._listeners.input();
results.search_cards = cardCount();
if (results.search_cards < 1 || !listEl.innerHTML.includes(searchId)) throw new Error('search failed');
qEl.value = ''; qEl._listeners.input();
const checks = ['A3_fixed_vs_A1', 'A3_broke_vs_A1', 'version_diff_any',
  'fast_deep_diff', 'abstain_any', 'real_fp_any', 'system_failure_any',
  'strong_not_adopted_any', 'high_trufor_any', 'pim_called_any',
  'pim_review_any', 'deep8_system_failure', 'degradation57',
  'isolated237', 'cord10', 'sft_overlap', 'history_near'];
results.filter_cards = {};
for (const k of checks) {
  const btn = fEl.children.find(b => b.dataset.k === k);
  if (!btn) throw new Error(`missing chip ${k}`);
  btn.onclick();
  const expect = D.cases.filter(c => c.flags[k]).length;
  results.filter_cards[k] = cardCount();
  if (cardCount() !== expect) throw new Error(`filter ${k} count ${cardCount()} != ${expect}`);
}
fEl.children.find(b => b.dataset.k === 'all').onclick();
if (cardCount() !== D.n) throw new Error('reset all failed');
results.deep8_chip_count = results.filter_cards.deep8_system_failure;
results.degradation57_chip_count = results.filter_cards.degradation57;
if (results.deep8_chip_count !== 8) throw new Error('deep8 chip count != 8');
if (results.degradation57_chip_count !== 57) throw new Error('degradation57 chip count != 57');
function selectFilter(id, val, pred) {
  const el = getEl(id); el.value = val; el._listeners.input();
  const expect = D.cases.filter(pred).length;
  if (cardCount() !== expect) throw new Error(`select ${id}=${val} count ${cardCount()} != ${expect}`);
  el.value = ''; el._listeners.input();
  return expect;
}
results.deep8_select_only = selectFilter('deep8', 'only', c => c.flags.deep8_system_failure);
if (results.deep8_select_only !== 8) throw new Error('deep8 select count != 8');
results.deg_select = {};
for (const o of (D.degradation_options || [])) {
  const val = o.kind + '|' + o.key;
  const n = selectFilter('deg', val, c => {
    const r = c.degradation57_row; if (!r) return false;
    const v = o.kind === 'transition' ? r.transition : o.kind === 'root' ? r.root_cause : r.subcategory;
    return v === o.key;
  });
  if (n !== o.count) throw new Error(`deg option ${val} count ${n} != ${o.count}`);
  results.deg_select[val] = n;
}
results.dataset_first = { name: D.datasets[0], cards: selectFilter('ds', D.datasets[0], c => c.dataset === D.datasets[0]) };
results.domain_first = { name: D.domains[0], cards: selectFilter('dom', D.domains[0], c => c.content_class === D.domains[0]) };
results.truth_real = selectFilter('truth', 'Real', c => c.truth_overall === 'Real');
results.truth_fake = selectFilter('truth', 'Fake', c => c.truth_overall === 'Fake');
results.group_T = selectFilter('group', 'T', c => c.group === 'T');
results.group_CORD = selectFilter('group', 'CORD', c => c.group === 'CORD');
results.change_fixed = selectFilter('change', 'A3_fixed_vs_A1', c => c.flags.A3_fixed_vs_A1);
results.change_broke = selectFilter('change', 'A3_broke_vs_A1', c => c.flags.A3_broke_vs_A1);
results.change_no_diff = selectFilter('change', 'no_diff', c => !c.flags.version_diff_any);
// deep8 side-by-side content check
getEl('deep8').value = 'only'; getEl('deep8')._listeners.input();
const d8html = listEl.innerHTML;
for (const needle of ['原始首轮裁决', '校验错误原文', '纠正反馈', '纠正结果', 'Q1', 'Q7', '深判8SF专项审计'])
  if (!d8html.includes(needle)) throw new Error('deep8 panel missing: ' + needle);
getEl('deep8').value = ''; getEl('deep8')._listeners.input();
// degradation panel content check
getEl('deg').value = 'transition|correct_NotTampered_to_Uncertain'; getEl('deg')._listeners.input();
if (!listEl.innerHTML.includes('57退化') || cardCount() !== 29) throw new Error('degradation panel/filter failed');
getEl('deg').value = ''; getEl('deg')._listeners.input();
// assets and arms
let imgMissing = [], armsMissing = [], convMissing = [];
let packCount = 0, candidatePackCount = 0;
for (const c of D.cases) {
  for (const rel of Object.values(c.assets || {})) if (!fs.existsSync(path.join(root, rel))) imgMissing.push(rel);
  for (const arm of ['A1', 'A3', 'B0B2']) {
    if (!c.arms || !c.arms[arm] || !c.arms[arm].mode) armsMissing.push(`${c.sample_id}:${arm}`);
    const packs = (c.arms && c.arms[arm] && c.arms[arm].model_visible_evidence_packs) || [];
    packCount += packs.length;
    candidatePackCount += packs.filter(p => (p.candidate_regions || []).length).length;
    if (!Array.isArray(c.arms[arm].conversations)) convMissing.push(`${c.sample_id}:${arm}:conversations`);
  }
  if (!c.report_metric_row || c.report_metric_row.B0_formal !== c.report_metric_row.B2_formal) throw new Error('B0/B2 verdict mismatch');
  if (!c.assets['orig.jpg']) throw new Error('missing orig asset ref ' + c.sample_id);
  if (c.flags.deep8_system_failure && !c.deep8_audit) throw new Error('missing deep8 audit ' + c.sample_id);
  if (c.flags.degradation57 && !c.degradation57_row) throw new Error('missing deg row ' + c.sample_id);
}
results.asset_refs_checked = D.cases.reduce((n, c) => n + Object.keys(c.assets || {}).length, 0);
results.asset_refs_missing = imgMissing.length;
results.arms_missing = armsMissing.length;
results.conversations_missing = convMissing.length;
results.model_visible_evidence_packs_total = packCount;
results.model_visible_packs_with_candidates = candidatePackCount;
if (imgMissing.length) throw new Error('missing assets: ' + imgMissing.slice(0, 3).join(','));
if (armsMissing.length) throw new Error('missing arms: ' + armsMissing.slice(0, 3).join(','));
if (convMissing.length) throw new Error('missing conversation blocks');
for (const needle of ['模型原始回复 / 格式重试 / 校验反馈', '模型可见证据包',
  '失败/校验', '深判 synthesis', 'B0 ≡ B2 深判共享', "armBlock('A1'", "armBlock('A3'", "armBlock('B0B2'", 'raw', 'formal'])
  if (!html.includes(needle)) throw new Error('missing html section: ' + needle);
// metrics panel and cross-file consistency
const mt = getEl('metricTables').innerHTML;
results.metrics_panel_chars = mt.length;
for (const needle of ['0.4789', '0.6415', '0.9901', '0.7117', '0.4157', '深判8SF 总览', '57 条局部退化分类汇总', '历史影响审计'])
  if (!mt.includes(needle)) throw new Error('metrics panel missing: ' + needle);
const summary = JSON.parse(fs.readFileSync(path.join(analysis, 'summary_14199_8.json'), 'utf8'));
const a1 = D.metrics.scopes.full250.A1.formal;
if (a1.real_precision !== summary.groups.A1.scopes.full250.formal.real_precision) throw new Error('A1 real_precision mismatch');
if (a1.fake_f1 !== summary.groups.A1.scopes.full250.formal.fake_f1) throw new Error('A1 fake_f1 mismatch');
const b0 = D.metrics.scopes.full250.B0B2.formal;
if (b0.real_precision !== summary.groups.B0.scopes.full250.formal.real_precision) throw new Error('B0 real_precision mismatch');
if (D.metrics.scopes.full250.B0B2.local_formal.f1 !== 0.4157) throw new Error('B0 local f1 mismatch');
const degSum = JSON.parse(fs.readFileSync(path.join(analysis, 'deep_local_degradation_summary.json'), 'utf8'));
if (degSum.introduced_total !== 57 || D.degradation_options.filter(o => o.kind === 'transition').reduce((a, o) => a + o.count, 0) !== 57) throw new Error('degradation sum mismatch');
const deep8Json = JSON.parse(fs.readFileSync(path.join(analysis, 'deep8_failure_audit_14199_8.json'), 'utf8'));
if (deep8Json.n !== 8 || D.metrics.deep8.length !== 8) throw new Error('deep8 count mismatch');
const hist = JSON.parse(fs.readFileSync(path.join(analysis, 'historical_metrics_audit_14199_8.json'), 'utf8'));
if (D.metrics.historical.eval260_7_vs_8_changed_metrics.changed_metric_cells_n !== hist.eval260_7_vs_8_changed_metrics.changed_metric_cells_n) throw new Error('historical changed cells mismatch');
results.modal_open_exists = typeof sandbox.openModal === 'function';
results.filter_counts = D.flags.reduce((o, k) => { o[k] = D.cases.filter(c => c.flags[k]).length; return o; }, {});
results.status = 'pass';
console.log(JSON.stringify(results, null, 2));
