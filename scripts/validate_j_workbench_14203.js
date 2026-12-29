#!/usr/bin/env node
'use strict';
const fs = require('fs'), path = require('path'), crypto = require('crypto'), cp = require('child_process');
const root = path.resolve(__dirname, '..');
const wb = path.resolve(process.argv[2] || path.join(root, 'sft_data/benchmark2000_j_fakeshield_14203/review_j'));
const oldWb = path.resolve(process.argv[3] || path.join(root, 'sft_data/benchmark2000_formal_14200/review/workbench'));
const App = require(path.join(wb, 'app.js'));
const samples = JSON.parse(fs.readFileSync(path.join(wb, 'data/samples_index.json'), 'utf8'));
const meta = JSON.parse(fs.readFileSync(path.join(wb, 'data/meta.json'), 'utf8'));
const errors = []; const checks = {};
function check(n, c, d) { checks[n] = {ok: !!c, detail: d || ''}; if (!c) errors.push(n + (d ? ': ' + d : '')); }
check('n_samples_2000', samples.length === 2000, 'n=' + samples.length);
check('sample_ids_unique', new Set(samples.map(s => s.sample_id)).size === 2000, '');
check('meta_n_match', meta.n_samples === samples.length, `${meta.n_samples} vs ${samples.length}`);
check('required_fields', samples.every(s => s.sample_id && s.dataset && s.truth_overall && s.J_formal_overall !== undefined && s.J_loc_status !== undefined && s.H_formal_overall !== undefined && s.G_formal_overall !== undefined), '');
const first = samples[0];
check('search_logic', App.sampleMatches(first, {search: first.sample_id.slice(0,6)}) && !App.sampleMatches(first, {search: 'zzzz_no_such'}), '');
check('dataset_logic', samples.every(s => App.sampleMatches(s, {dataset: first.dataset}) === (s.dataset === first.dataset)), '');
check('module_logic', samples.every(s => App.sampleMatches(s, {module: first.module}) === (s.module === first.module)), '');
check('truth_logic', samples.every(s => App.sampleMatches(s, {truthOverall: first.truth_overall}) === (s.truth_overall === first.truth_overall)), '');
check('j_overall_logic', samples.every(s => App.sampleMatches(s, {jOverall: first.J_formal_overall}) === (s.J_formal_overall === first.J_formal_overall)), '');
check('j_loc_logic', samples.every(s => App.sampleMatches(s, {jLocStatus: first.J_loc_status}) === (s.J_loc_status === first.J_loc_status)), '');
check('flag_logic', samples.every(s => { const fl = (s.flags||[])[0]; return !fl || App.sampleMatches(s, {flag: fl}) === ((s.flags||[]).includes(fl)); }), '');
check('flag_labels_required', ['j_false_positive_real','j_miss_fake_overall','j_loc_failure','j_expl_any_anomaly','j_vs_G_disagree','j_route_mismatch','j_iou_lt_0_1','j_iou_ge_0_5'].every(k => App.FLAG_LABELS[k]), '');
check('iou_filter_logic', samples.every(s => {
  const has = s.J_iou_mask !== null && s.J_iou_mask !== undefined && s.J_iou_mask !== '' && !Number.isNaN(Number(s.J_iou_mask));
  const a = App.sampleMatches(s, {iou: 'no_gt'}) === !has;
  const b = App.sampleMatches(s, {iou: 'hit_mask'}) === (has && Number(s.J_iou_mask) >= 0.1);
  const c = App.sampleMatches(s, {iou: 'miss_mask'}) === (has && Number(s.J_iou_mask) < 0.1);
  const d = App.sampleMatches(s, {iou: 'ge0_5'}) === (has && Number(s.J_iou_mask) >= 0.5);
  return a && b && c && d;
}), '');
const synHit = {J_iou_mask: 0.5, J_explanation_row: {valid:true, label_only:false, object:true, spatial:true, evidence:true}};
const synMiss = {J_iou_mask: 0.05, J_explanation_row: {valid:false, label_only:true, object:false, spatial:false, evidence:false, abnormal:true, repetition:true, contradiction:true}};
check('iou_boundary_synthetic', App.sampleMatches(synHit, {iou:'hit_mask'}) && App.sampleMatches(synHit, {iou:'ge0_5'}) && !App.sampleMatches(synHit, {iou:'miss_mask'}) && App.sampleMatches(synMiss, {iou:'miss_mask'}) && !App.sampleMatches(synMiss, {iou:'hit_mask'}), '');
check('expl_filter_logic', App.sampleMatches(synHit, {expl:'valid'}) && !App.sampleMatches(synMiss, {expl:'valid'}) && App.sampleMatches(synMiss, {expl:'label_only'}) && App.sampleMatches(synMiss, {expl:'missing_object'}) && App.sampleMatches(synMiss, {expl:'abnormal'}) && App.sampleMatches(synMiss, {expl:'contradiction'}), '');
const pg = App.paginate(samples, 1, 24);
check('paginate', pg.page === 1 && pg.items.length === 24 && pg.total === 2000, JSON.stringify({page:pg.page,n:pg.items.length,pages:pg.pages}));
const sm = App.computeSummary(samples);
check('summary', sm.n === 2000 && Object.values(sm.byTruth).reduce((a,b)=>a+b,0) === 2000 && Object.values(sm.byJ).reduce((a,b)=>a+b,0) === 2000, '');
let missing = 0, checked = 0, oldDetails = 0, detailOk = 0, assetRefs = 0, jMaskRefs = 0, gtRefs = 0;
for (const s of samples) {
  const dp = path.join(wb, 'data/sample', s.sample_id + '.json');
  if (!fs.existsSync(dp)) { missing++; continue; }
  checked++;
  const d = JSON.parse(fs.readFileSync(dp, 'utf8'));
  if (d.J && d.H && d.I && d.F && d.G && d.groups && Object.keys(d.groups).length === 10 && d.sample_id === s.sample_id) detailOk++; else missing++;
  for (const rel of [`assets/thumbs/${s.sample_id}.jpg`, `assets/images/${s.sample_id}.jpg`]) {
    assetRefs++; if (!fs.existsSync(path.join(oldWb, rel))) missing++;
  }
  if (d.truth && d.truth.mask_kind && d.truth.mask_kind !== 'none') {
    gtRefs += 2;
    if (!fs.existsSync(path.join(oldWb, `assets/masks/${s.sample_id}.png`))) missing++;
    if (!fs.existsSync(path.join(oldWb, `assets/overlays/${s.sample_id}.jpg`))) missing++;
  }
  if (d.J_mask_rel) {
    jMaskRefs++;
    if (!fs.existsSync(path.resolve(wb, d.J_mask_rel))) missing++;
    const st = d.J && d.J.loc && d.J.loc.status;
    if (!(st === 'valid_nonempty_mask' || st === 'empty_mask')) missing++;
  }
  if (d.J_overlay_rel) {
    if (!fs.existsSync(path.resolve(wb, d.J_overlay_rel))) missing++;
  }
  if (fs.existsSync(path.join(oldWb, 'data/sample', s.sample_id + '.json'))) oldDetails++;
}
check('all_details_complete_2000', detailOk === 2000, 'detailOk=' + detailOk);
check('all_assets_and_masks_exist', missing === 0, `checked=${checked} missing=${missing} assetRefs=${assetRefs} gtRefs=${gtRefs} jMaskRefs=${jMaskRefs}`);
check('old_workbench_details_reused_2000', oldDetails === 2000, 'n=' + oldDetails);
check('batch001_review_page_exists', fs.existsSync(path.join(wb, 'batch001.html')) && fs.existsSync(path.join(wb, 'data/batch001_detail.json')), '');
const html = fs.readFileSync(path.join(wb, 'index.html'), 'utf8');
for (const id of ['f_search','f_dataset','f_module','f_truth_g','f_content','f_era','f_truth_o','f_truth_l','f_j_o','f_j_loc','f_j_route','f_j_dtg','f_h_o','f_g_o','f_f_o','f_flag','f_iou','f_expl','f_pagesize','summary','pager','grid','modal','detail']) check('html_' + id, html.includes(`id="${id}"`), '');
check('html_script_css_refs', html.includes('src="app.js"') && html.includes('href="style.css"') && html.includes('batch001.html'), '');
const appTxt = fs.readFileSync(path.join(wb, 'app.js'), 'utf8');
check('app_js_fetch_data', appTxt.includes("fetch('data/samples_index.json')") && appTxt.includes("fetch('data/sample/'") && appTxt.includes('fetch(state.base + \'/data/sample/'), '');
// ZIP SHA256 + listing
const exp = path.dirname(wb);
const zipPath = path.join(exp, 'benchmark2000_j_review_14203.zip');
const shaPath = zipPath + '.sha256';
let zipOk = false, zipSha = null, zipBytes = 0, zipEntries = 0;
if (fs.existsSync(zipPath) && fs.existsSync(shaPath)) {
  const buf = fs.readFileSync(zipPath); zipBytes = buf.length;
  zipSha = crypto.createHash('sha256').update(buf).digest('hex');
  const expected = fs.readFileSync(shaPath, 'utf8').trim().split(/\s+/)[0];
  zipOk = zipSha === expected && zipBytes > 0;
  try {
    const out = cp.execFileSync('unzip', ['-l', zipPath], {encoding:'utf8', maxBuffer: 64*1024*1024});
    zipEntries = out.split('\n').filter(l => l.includes('review_j/') || l.includes('localization/')).length;
    if (!out.includes('review_j/index.html') || !out.includes('review_j/data/samples_index.json')) zipOk = false;
  } catch (e) { errors.push('zip_list_failed:' + e.message); }
} else errors.push('zip_or_sha_missing');
check('zip_sha256_and_entries', zipOk && zipEntries >= 2000, `bytes=${zipBytes} entries=${zipEntries} sha=${zipSha}`);
const result = {workbench_dir: wb, old_workbench: oldWb, n_samples: samples.length, checked_samples: checked,
  old_details: oldDetails, detail_ok_n: detailOk, asset_refs_checked: assetRefs, gt_refs_checked: gtRefs, j_mask_refs: jMaskRefs,
  zip: {path: zipPath, bytes: zipBytes, sha256: zipSha, entries: zipEntries},
  errors, checks, ok: errors.length === 0, generated_at: new Date().toISOString()};
const outPath = process.env.J_WORKBENCH_VALIDATION_OUT || path.join(exp, 'workbench_j_validation.json');
fs.writeFileSync(outPath, JSON.stringify(result, null, 1) + '\n');
console.log(JSON.stringify({ok: result.ok, n_samples: samples.length, checked_samples: checked, old_details: oldDetails,
  detail_ok_n: detailOk, asset_refs_checked: assetRefs, j_mask_refs: jMaskRefs, zip_bytes: zipBytes, errors: errors.slice(0,20)}, null, 1));
process.exit(result.ok ? 0 : 1);
