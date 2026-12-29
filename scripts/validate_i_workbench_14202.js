#!/usr/bin/env node
'use strict';
const fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '..');
const wb = path.resolve(process.argv[2] || path.join(root, 'sft_data/benchmark2000_i_fakevlm_14202/review_i'));
const oldWb = path.resolve(process.argv[3] || path.join(root, 'sft_data/benchmark2000_formal_14200/review/workbench'));
const App = require(path.join(wb, 'app.js'));
const samples = JSON.parse(fs.readFileSync(path.join(wb, 'data/samples_index.json'), 'utf8'));
const meta = JSON.parse(fs.readFileSync(path.join(wb, 'data/meta.json'), 'utf8'));
const errors = []; const checks = {};
function check(n, c, d) { checks[n] = {ok: !!c, detail: d || ''}; if (!c) errors.push(n + (d ? ': ' + d : '')); }
check('n_samples_2000', samples.length === 2000, 'n=' + samples.length);
check('sample_ids_unique', new Set(samples.map(s => s.sample_id)).size === 2000, '');
check('meta_n_match', meta.n_samples === samples.length, `${meta.n_samples} vs ${samples.length}`);
check('required_fields', samples.every(s => s.sample_id && s.dataset && s.truth_overall && s.I_formal_overall !== undefined && s.H_formal_overall !== undefined && s.F_formal_overall !== undefined && s.G_formal_overall !== undefined), '');
const first = samples[0];
check('search_logic', App.sampleMatches(first, {search: first.sample_id.slice(0,6)}) && !App.sampleMatches(first, {search: 'zzzz_no_such'}), '');
check('dataset_logic', samples.every(s => App.sampleMatches(s, {dataset: first.dataset}) === (s.dataset === first.dataset)), '');
check('i_label_logic', samples.every(s => App.sampleMatches(s, {iLabel: first.I_formal_overall}) === (s.I_formal_overall === first.I_formal_overall)), '');
check('i_outcome_logic', samples.every(s => App.sampleMatches(s, {iOutcome: first.I_outcome_category}) === (s.I_outcome_category === first.I_outcome_category)), '');
check('flag_logic', samples.every(s => { const fl = (s.flags||[])[0]; return !fl || App.sampleMatches(s, {flag: fl}) === ((s.flags||[]).includes(fl)); }), '');
check('flag_labels_required', ['i_misclassified_overall','i_unparseable','i_parse_disagreement','i_label_only','i_truncated_256','i_abnormal_char','i_repetition'].every(k => App.FLAG_LABELS[k]), '');
const pg = App.paginate(samples, 1, 24);
check('paginate', pg.page === 1 && pg.items.length === 24 && pg.total === 2000, JSON.stringify({page:pg.page,n:pg.items.length,pages:pg.pages}));
const sm = App.computeSummary(samples);
check('summary', sm.n === 2000 && Object.values(sm.byTruth).reduce((a,b)=>a+b,0) === 2000 && Object.values(sm.byI).reduce((a,b)=>a+b,0) === 2000, '');
let missing = 0, checked = 0, oldDetails = 0, hfgOk = 0, iRawOk = 0, idxSet = new Set(samples.map(s => s.sample_id));
for (const s of samples) {
  const dp = path.join(wb, 'data/sample', s.sample_id + '.json');
  if (!fs.existsSync(dp)) { missing++; continue; }
  checked++;
  const d = JSON.parse(fs.readFileSync(dp, 'utf8'));
  if (!d.groups || !d.groups.H_qwen || !d.groups.F_fast || !d.groups.G_auto_deep || !d.groups.I_fakevlm) missing++;
  else hfgOk++;
  if (!d.I_detail || !(typeof d.I_detail.response_official === 'string' || d.I_detail.outcome_category === 'inference_failure') || typeof d.I_detail.full_decode !== 'string') missing++;
  else iRawOk++;
  if (!d.H || typeof d.H.output_raw !== 'string' || !d.F_fast || !d.G_auto_deep) missing++;
  for (const rel of [`assets/thumbs/${s.sample_id}.jpg`, `assets/images/${s.sample_id}.jpg`, `assets/maps/${s.sample_id}__trufor_anomaly.png`, `assets/maps/${s.sample_id}__trufor_reliability.png`, `assets/maps/${s.sample_id}__pim_response.png`]) {
    if (!fs.existsSync(path.join(oldWb, rel))) missing++;
  }
  if (d.mask_exists) {
    for (const rel of [`assets/masks/${s.sample_id}.png`, `assets/overlays/${s.sample_id}.jpg`]) if (!fs.existsSync(path.join(oldWb, rel))) missing++;
  }
  if (fs.existsSync(path.join(oldWb, 'data/sample', s.sample_id + '.json'))) oldDetails++;
}
const sampleDir = path.join(wb, 'data/sample');
const detailFiles = fs.readdirSync(sampleDir).filter(f => f.endsWith('.json'));
check('all_details_and_reused_assets_exist', missing === 0, `checked=${checked} missing=${missing}`);
check('detail_file_count_2000', detailFiles.length === 2000, 'n=' + detailFiles.length);
check('hfg_fields_all_samples', hfgOk === 2000, 'n=' + hfgOk);
check('i_raw_all_samples', iRawOk === 2000, 'n=' + iRawOk);
check('old_workbench_details_reused_2000', oldDetails === 2000, 'n=' + oldDetails);
const html = fs.readFileSync(path.join(wb, 'index.html'), 'utf8');
for (const id of ['f_search','f_dataset','f_module','f_truth_g','f_content','f_truth_o','f_i_label','f_i_outcome','f_h_label','f_f_label','f_g_label','f_flag','f_pagesize','summary','pager','grid','modal','detail']) check('html_' + id, html.includes(`id="${id}"`), '');
check('html_script_css_refs', html.includes('src="app.js"') && html.includes('href="style.css"'), '');
check('app_js_fetch_data', fs.readFileSync(path.join(wb, 'app.js'), 'utf8').includes("fetch('data/samples_index.json')") && fs.readFileSync(path.join(wb, 'app.js'), 'utf8').includes("fetch('data/sample/'"), '');
const result = {workbench_dir: wb, old_workbench: oldWb, n_samples: samples.length, checked_samples: checked, old_details: oldDetails,
  hfg_fields_n: hfgOk, i_raw_n: iRawOk, detail_files_n: detailFiles.length, errors, checks, ok: errors.length === 0, generated_at: new Date().toISOString()};
const outPath = process.env.I_WORKBENCH_VALIDATION_OUT || path.join(root, 'sft_data/benchmark2000_i_fakevlm_14202/workbench_i_validation.json');
fs.writeFileSync(outPath, JSON.stringify(result, null, 1) + '\n');
console.log(JSON.stringify({ok: result.ok, n_samples: samples.length, checked_samples: checked, old_details: oldDetails, errors: errors.slice(0,20)}, null, 1));
process.exit(result.ok ? 0 : 1);
