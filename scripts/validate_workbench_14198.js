#!/usr/bin/env node
/* Concrete DOM-stub validation of §14.198 workbench filters/search/render. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = process.argv[2] || '/root/autodl-tmp/innovation_project/sft_data/trufor_full_regression_14198_20261224/review';
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const dataJs = fs.readFileSync(path.join(root, 'wb_data.js'), 'utf8');
const m = html.match(/<script src="wb_data\.js"><\/script><script>([\s\S]*?)<\/script>/);
if (!m) throw new Error('inline script not found');
const inline = m[1];

function El(id) {
  this.id = id || ''; this.innerHTML = ''; this.textContent = ''; this.value = '';
  this.children = []; this.dataset = {}; this.style = {}; this._listeners = {};
  this.tagName = ''; this.src = '';
  const self = this;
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
const listEl = getEl('list');
const qEl = getEl('q');
const fEl = getEl('filters');
function cardCount() { return (listEl.innerHTML.match(/<section class="card"/g) || []).length; }
const results = {};
results.initial_cards = cardCount();
if (results.initial_cards !== D.n) throw new Error(`initial cards ${results.initial_cards} != ${D.n}`);
// search check
qEl.value = '51724';
qEl._listeners.input();
results.search_51724_cards = cardCount();
if (results.search_51724_cards < 1 || !listEl.innerHTML.includes('51724')) throw new Error('search failed');
qEl.value = '';
qEl._listeners.input();
// filter chip checks
const checks = ['remaining44', 'cross_remaining68', 'orig16', 'cross12', 'controller_issue'];
results.filter_cards = {};
for (const k of checks) {
  const btn = fEl.children.find(b => b.dataset.k === k);
  if (!btn) throw new Error(`missing chip ${k}`);
  btn.onclick();
  results.filter_cards[k] = cardCount();
  if (results.filter_cards[k] <= 0) throw new Error(`filter ${k} returned 0`);
}
// reset all chip
fEl.children.find(b => b.dataset.k === 'all').onclick();
if (cardCount() !== D.n) throw new Error('reset all failed');
// dataset select check
const dsEl = getEl('ds');
const dsVal = D.datasets[0];
dsEl.value = dsVal;
dsEl._listeners.input();
results.dataset_first = { name: dsVal, cards: cardCount() };
const expectDs = D.cases.filter(c => c.dataset === dsVal).length;
if (results.dataset_first.cards !== expectDs) throw new Error(`dataset filter ${dsVal} failed`);
dsEl.value = '';
dsEl._listeners.input();
// strength select check
const stEl = getEl('strength');
const stOpts = D.strength_options || [];
results.strength_checks = {};
for (const s of stOpts.slice(0, 4)) {
  stEl.value = s; stEl._listeners.input();
  const expect = D.cases.filter(c => (c.strength_flags || []).includes(s)).length;
  results.strength_checks[s] = cardCount();
  if (results.strength_checks[s] !== expect) throw new Error(`strength filter ${s} failed`);
}
stEl.value = ''; stEl._listeners.input();
// score band select
const bandEl = getEl('band');
results.band_checks = {};
for (const b of D.score_bands.slice(0, 3)) {
  bandEl.value = b; bandEl._listeners.input();
  const expect = D.cases.filter(c => c.trufor_band === b).length;
  results.band_checks[b] = cardCount();
  if (results.band_checks[b] !== expect) throw new Error(`band filter ${b} failed`);
}
bandEl.value = ''; bandEl._listeners.input();
// expert calls select
const cbEl = getEl('callsB1');
cbEl.value = '3+'; cbEl._listeners.input();
results.callsB1_3plus = cardCount();
if (results.callsB1_3plus !== D.cases.filter(c => c.arms.B1 && typeof c.arms.B1.expert_calls === 'number' && c.arms.B1.expert_calls >= 3).length) throw new Error('callsB1 filter failed');
cbEl.value = ''; cbEl._listeners.input();
// relative image references exist
let imgMissing = [];
for (const c of D.cases) {
  for (const rel of Object.values(c.assets || {})) {
    if (!fs.existsSync(path.join(root, rel))) imgMissing.push(rel);
  }
}
results.asset_refs_checked = D.cases.reduce((n, c) => n + Object.keys(c.assets || {}).length, 0);
results.asset_refs_missing = imgMissing.length;
if (imgMissing.length) throw new Error('missing assets: ' + imgMissing.slice(0, 3).join(','));
results.modal_open_exists = typeof sandbox.openModal === 'function';
results.status = 'pass';
console.log(JSON.stringify(results, null, 2));
