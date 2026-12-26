#!/usr/bin/env node
/* DOM-stub validation of §14.199.3 workbench filters/search/render/assets. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2] || '/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/full_regression_14199_3_20261225/review';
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
if (results.initial_cards !== D.n || D.n !== 140) throw new Error(`initial cards ${results.initial_cards} != ${D.n}`);
qEl.value = '51724'; qEl._listeners.input();
results.search_51724_cards = cardCount();
if (results.search_51724_cards < 1 || !listEl.innerHTML.includes('51724')) throw new Error('search failed');
qEl.value = ''; qEl._listeners.input();
const checks = ['gain_any', 'regression_any', 'new_real_fp_A2', 'new_real_fp_B2',
  'abstain_any', 'system_failure_any', 'cord_observation', 'orig60', 'cross80',
  'controller_issue', 'engineering_validation_failed'];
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
const dsEl = getEl('ds');
const dsVal = D.datasets[0]; dsEl.value = dsVal; dsEl._listeners.input();
results.dataset_first = { name: dsVal, cards: cardCount() };
if (cardCount() !== D.cases.filter(c => c.dataset === dsVal).length) throw new Error('dataset filter failed');
dsEl.value = ''; dsEl._listeners.input();
const domEl = getEl('dom');
const domVal = (D.domains || ['natural'])[0]; domEl.value = domVal; domEl._listeners.input();
results.domain_first = { name: domVal, cards: cardCount() };
if (cardCount() !== D.cases.filter(c => c.content_class === domVal).length) throw new Error('domain filter failed');
domEl.value = ''; domEl._listeners.input();
const cbEl = getEl('callsB2');
cbEl.value = '3+'; cbEl._listeners.input();
results.callsB2_3plus = cardCount();
if (cardCount() !== D.cases.filter(c => c.arms.B2 && typeof c.arms.B2.expert_calls === 'number' && c.arms.B2.expert_calls >= 3).length) throw new Error('callsB2 filter failed');
cbEl.value = ''; cbEl._listeners.input();
const caEl = getEl('callsA2');
caEl.value = '3+'; caEl._listeners.input();
if (cardCount() !== D.cases.filter(c => c.arms.A2 && typeof c.arms.A2.expert_calls === 'number' && c.arms.A2.expert_calls >= 3).length) throw new Error('callsA2 filter failed');
caEl.value = ''; caEl._listeners.input();
const lbEl = getEl('layerB2');
lbEl.value = '7'; lbEl._listeners.input();
if (cardCount() !== D.cases.filter(c => String((c.arms.B2 && c.arms.B2.layer_primary_id) || '') === '7').length) throw new Error('layerB2 filter failed');
lbEl.value = ''; lbEl._listeners.input();
let imgMissing = [], armsMissing = [];
for (const c of D.cases) {
  for (const rel of Object.values(c.assets || {})) if (!fs.existsSync(path.join(root, rel))) imgMissing.push(rel);
  for (const arm of ['A0', 'A1', 'A2', 'B0', 'B1', 'B2']) {
    if (!c.arms || !c.arms[arm] || !c.arms[arm].mode) armsMissing.push(`${c.sample_id}:${arm}`);
  }
}
results.asset_refs_checked = D.cases.reduce((n, c) => n + Object.keys(c.assets || {}).length, 0);
results.asset_refs_missing = imgMissing.length;
results.arms_missing = armsMissing.length;
if (imgMissing.length) throw new Error('missing assets: ' + imgMissing.slice(0, 3).join(','));
if (armsMissing.length) throw new Error('missing arms: ' + armsMissing.slice(0, 3).join(','));
/* required UI text / arm blocks / features */
if (!html.includes('模型原始回复 / 格式重试 / 校验反馈')) throw new Error('raw reply section missing');
if (!html.includes('独立') && !html.includes('independent synthesis')) throw new Error('synthesis display missing');
if (!html.includes("armBlock('A2'") || !html.includes("armBlock('B2'") || !html.includes("armBlock('B0'")) throw new Error('six arm blocks missing');
results.modal_open_exists = typeof sandbox.openModal === 'function';
results.filter_counts = D.flags.reduce((o, k) => { o[k] = D.cases.filter(c => c.flags[k]).length; return o; }, {});
results.asset_types = {};
for (const key of ['orig.jpg', 'gt_overlay.jpg', 'trufor_map.jpg', 'trufor_conf.jpg', 'pim_map.jpg']) {
  results.asset_types[key] = D.cases.filter(c => c.assets && c.assets[key]).length;
}
results.status = 'pass';
console.log(JSON.stringify(results, null, 2));
