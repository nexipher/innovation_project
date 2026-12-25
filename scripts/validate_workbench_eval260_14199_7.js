#!/usr/bin/env node
/* DOM-stub validation of §14.199.7 260-case workbench filters/search/render/assets. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2] || '/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/eval260_version_selection_14199_7/review';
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
  'pim_review_any', 'isolated237', 'cord10', 'sft_overlap', 'history_near'];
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
function selectFilter(id, val, pred) {
  const el = getEl(id); el.value = val; el._listeners.input();
  const expect = D.cases.filter(pred).length;
  if (cardCount() !== expect) throw new Error(`select ${id}=${val} count ${cardCount()} != ${expect}`);
  el.value = ''; el._listeners.input();
  return expect;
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
  '失败/校验', '深判 synthesis', 'B0 ≡ B2 深判共享', "armBlock('A1'", "armBlock('A3'", "armBlock('B0B2'"])
  if (!html.includes(needle)) throw new Error('missing html section: ' + needle);
results.modal_open_exists = typeof sandbox.openModal === 'function';
results.filter_counts = D.flags.reduce((o, k) => { o[k] = D.cases.filter(c => c.flags[k]).length; return o; }, {});
results.status = 'pass';
console.log(JSON.stringify(results, null, 2));
