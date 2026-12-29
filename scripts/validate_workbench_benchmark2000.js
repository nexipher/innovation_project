#!/usr/bin/env node
'use strict';
// Node logic + DOM-stub validation for benchmark2000 workbench.
// Usage: node scripts/validate_workbench_benchmark2000.js [workbench_dir]
const fs = require('fs');
const path = require('path');
const wb = path.resolve(process.argv[2] || path.resolve(__dirname, '../sft_data/benchmark2000_formal_14200/review/workbench'));
const appPath = path.join(wb, 'app.js');
if (!fs.existsSync(path.join(wb, 'index.html'))) throw new Error('index.html missing');
if (!fs.existsSync(appPath)) throw new Error('app.js missing');
const App = require(appPath);
const samples = JSON.parse(fs.readFileSync(path.join(wb, 'data/samples_index.json'), 'utf8'));
const meta = JSON.parse(fs.readFileSync(path.join(wb, 'data/workbench_meta.json'), 'utf8'));
const errors = [];
const checks = {};
function check(name, cond, detail) { checks[name] = {ok: !!cond, detail: detail || ''}; if (!cond) errors.push(name + (detail ? ': ' + detail : '')); }
check('index_nonempty', samples.length > 0, 'n=' + samples.length);
check('meta_n_samples_match', meta.n_samples === samples.length, `${meta.n_samples} vs ${samples.length}`);
check('required_fields', samples.every(s => s.sample_id && s.truth_overall && s.truth_local && s.dataset && Array.isArray(s.flags)), '');
// filter tests
const first = samples[0];
check('search_match', App.sampleMatches(first, {search: first.sample_id.slice(0,6)}), '');
check('search_nomatch', !App.sampleMatches(first, {search: 'zzzz_no_such_id'}), '');
check('dataset_filter', samples.every(s => App.sampleMatches(s, {dataset: first.dataset}) === (s.dataset === first.dataset)));
check('truth_filter', samples.every(s => App.sampleMatches(s, {truthOverall: first.truth_overall}) === (s.truth_overall === first.truth_overall)));
const flagged = samples.find(s => (s.flags || []).length > 0);
if (flagged) {
  const fl = flagged.flags[0];
  check('flag_filter_includes', App.sampleMatches(flagged, {flag: fl}), fl);
  check('flag_filter_logic', samples.every(s => App.sampleMatches(s, {flag: fl}) === ((s.flags||[]).includes(fl))), fl);
} else {
  check('flag_filter_includes', true, 'no flags in this subset');
}
const page1 = App.paginate(samples, 1, 12);
check('paginate_page1', page1.page === 1 && page1.items.length === Math.min(12, samples.length) && page1.total === samples.length, JSON.stringify({p:page1.page, n:page1.items.length, pages:page1.pages}));
if (samples.length > 12) {
  const page2 = App.paginate(samples, 2, 12);
  check('paginate_page2_no_overlap', page2.page === 2 && page2.items.length > 0 && !page2.items.some(x => page1.items.includes(x)), '');
}
const sm = App.computeSummary(samples);
check('summary_counts', sm.n === samples.length && Object.values(sm.byTruth).reduce((a,b)=>a+b,0) === samples.length, '');
// verify lazy detail JSON and assets referenced exist
let missingDetails = 0, missingAssets = 0, checkedSamples = 0;
for (const s of samples) {
  const dp = path.join(wb, 'data/sample', s.sample_id + '.json');
  if (!fs.existsSync(dp)) { missingDetails++; continue; }
  const d = JSON.parse(fs.readFileSync(dp, 'utf8'));
  checkedSamples++;
  for (const [k, rel] of Object.entries(d.assets || {})) {
    if (rel && !fs.existsSync(path.join(wb, rel))) missingAssets++;
  }
  if (!d.groups || !d.groups.G_auto_deep || !d.groups.A_probe) missingDetails++;
  if (s.thumb && !fs.existsSync(path.join(wb, s.thumb))) missingAssets++;
}
check('all_details_exist', missingDetails === 0, 'checked=' + checkedSamples + ' missing=' + missingDetails);
check('all_referenced_assets_exist', missingAssets === 0, 'missing=' + missingAssets);
// verify per-group trace complete for agent groups where trace present
let traceChecked = 0, traceNoConv = 0;
for (const s of samples) {
  const dp = path.join(wb, 'data/sample', s.sample_id + '.json');
  if (!fs.existsSync(dp)) continue;
  const d = JSON.parse(fs.readFileSync(dp, 'utf8'));
  for (const g of ['F_fast','G_auto_deep','D_fixed_dual','E_fixed_triple']) {
    const gd = (d.groups || {})[g] || {};
    if (gd.trace) {
      traceChecked++;
      if (!Array.isArray(gd.trace.conversations) || gd.trace.conversations.length === 0) traceNoConv++;
    }
  }
}
check('agent_traces_have_conversations', traceNoConv === 0, `traceChecked=${traceChecked} noConv=${traceNoConv}`);
// DOM stub test: emulate minimal document for app.js? app.js only registers listener when document exists;
// here we verify HTML has required controls and modal containers
const html = fs.readFileSync(path.join(wb, 'index.html'), 'utf8');
for (const id of ['f_search','f_dataset','f_content','f_era','f_truth_o','f_truth_l','f_flag','f_pagesize','grid','pager','pager_bottom','modal','detail_body','summary_bar']) {
  check('html_has_' + id, html.includes(`id="${id}"`), '');
}
const result = {workbench_dir: wb, n_samples: samples.length, checked_samples: checkedSamples, errors, checks,
                ok: errors.length === 0, generated_at: new Date().toISOString()};
const outPath = process.env.WORKBENCH_VALIDATION_OUT || path.join(path.dirname(wb), 'workbench_validation.json');
fs.writeFileSync(outPath, JSON.stringify(result, null, 1) + '\n');
console.log(JSON.stringify({ok: result.ok, n_samples: samples.length, checked_samples: checkedSamples, errors: errors.slice(0,20)}, null, 1));
process.exit(result.ok ? 0 : 1);
