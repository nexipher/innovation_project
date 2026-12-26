#!/usr/bin/env node
/* DOM-stub validation of §14.199.4 A0-A3 workbench filters/search/render/assets. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2] || '/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/fast_evidence_adoption_14199_4_20261225/review';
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
const searchId = D.cases[0].sample_id;
qEl.value = searchId; qEl._listeners.input();
results.search_first_sample = searchId;
results.search_cards = cardCount();
if (results.search_cards < 1 || !listEl.innerHTML.includes(searchId)) throw new Error('search failed');
qEl.value = ''; qEl._listeners.input();
const checks = ['gain_any', 'regression_any', 'changed_any', 'A3_gain_vs_A2',
  'A3_worse_vs_A2', 'A3_gain_vs_A1', 'A3_worse_vs_A1', 'new_real_fp_A3',
  'real_fp_any', 'fn_any', 'abstain_any', 'system_failure_any',
  'new_system_failure_A3', 'engineering_validation_failed',
  'controller_false_reject_fixed', 'focus_degraded', 'high_trufor_A2_18',
  'pim_called_A3', 'pim_added_A3', 'pim_removed_A3', 'orig60', 'cross80',
  'cord_observation'];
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
const caEl = getEl('callsA3');
caEl.value = '2'; caEl._listeners.input();
if (cardCount() !== D.cases.filter(c => c.arms.A3 && String(c.arms.A3.expert_calls) === '2').length) throw new Error('callsA3 filter failed');
caEl.value = '3+'; caEl._listeners.input();
if (cardCount() !== D.cases.filter(c => c.arms.A3 && typeof c.arms.A3.expert_calls === 'number' && c.arms.A3.expert_calls >= 3).length) throw new Error('callsA3 3+ filter failed');
caEl.value = ''; caEl._listeners.input();
let imgMissing = [], armsMissing = [], packsMissing = [];
let packCount = 0, candidatePackCount = 0;
for (const c of D.cases) {
  for (const rel of Object.values(c.assets || {})) if (!fs.existsSync(path.join(root, rel))) imgMissing.push(rel);
  for (const arm of ['A0', 'A1', 'A2', 'A3']) {
    if (!c.arms || !c.arms[arm] || !c.arms[arm].mode) armsMissing.push(`${c.sample_id}:${arm}`);
    const packs = (c.arms && c.arms[arm] && c.arms[arm].model_visible_evidence_packs) || [];
    packCount += packs.length;
    candidatePackCount += packs.filter(p => (p.candidate_regions || []).length).length;
    if (!Array.isArray(c.arms[arm].conversations)) packsMissing.push(`${c.sample_id}:${arm}:conversations`);
  }
}
results.asset_refs_checked = D.cases.reduce((n, c) => n + Object.keys(c.assets || {}).length, 0);
results.asset_refs_missing = imgMissing.length;
results.arms_missing = armsMissing.length;
results.conversation_blocks_missing = packsMissing.length;
results.model_visible_evidence_packs_total = packCount;
results.model_visible_packs_with_candidates = candidatePackCount;
if (imgMissing.length) throw new Error('missing assets: ' + imgMissing.slice(0, 3).join(','));
if (armsMissing.length) throw new Error('missing arms: ' + armsMissing.slice(0, 3).join(','));
if (packsMissing.length) throw new Error('missing conversation blocks');
if (!html.includes('模型原始回复 / 格式重试 / 校验反馈')) throw new Error('raw reply section missing');
if (!html.includes('模型可见证据包')) throw new Error('model-visible evidence pack section missing');
if (!html.includes('失败原因/校验')) throw new Error('failure reason section missing');
if (!html.includes("armBlock('A3'") || !html.includes("armBlock('A2'") || !html.includes("armBlock('A1'")) throw new Error('fast arm blocks missing');
results.modal_open_exists = typeof sandbox.openModal === 'function';
results.filter_counts = D.flags.reduce((o, k) => { o[k] = D.cases.filter(c => c.flags[k]).length; return o; }, {});
results.high_trufor_A2_n = results.filter_counts.high_trufor_A2_18;
results.status = 'pass';
console.log(JSON.stringify(results, null, 2));
