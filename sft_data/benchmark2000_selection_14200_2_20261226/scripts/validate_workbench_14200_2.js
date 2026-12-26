#!/usr/bin/env node
/* Offline validation of §14.200.2 static workbench logic (filter/search/review/storage/import-export). */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2] || '/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1_candidate/review/workbench';
const dataJs = fs.readFileSync(path.join(root, 'data.js'), 'utf8');
const appJs = fs.readFileSync(path.join(root, 'app.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

function makeCtx(localStorageStore) {
  const store = localStorageStore || {};
  const sandbox = {
    console, setTimeout, clearTimeout, Date, JSON, Math, String, Number, Boolean,
    Array, Object, Set, Map, isFinite, parseInt, parseFloat,
  };
  sandbox.window = sandbox;
  sandbox.__WB_NO_INIT__ = true;
  sandbox.localStorage = {
    getItem(k) { return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null; },
    setItem(k, v) { store[k] = String(v); },
    removeItem(k) { delete store[k]; },
  };
  sandbox._store = store;
  vm.createContext(sandbox);
  vm.runInContext(dataJs, sandbox);
  vm.runInContext(appJs, sandbox);
  return sandbox;
}
const ctx = makeCtx();
const D = ctx.WB_DATA;
const A = ctx.WB_APP;
const out = {};
function check(cond, msg) { if (!cond) throw new Error('CHECK FAIL: ' + msg); }
check(D.total_n === 2200 && D.formal_n === 2000 && D.reserve_n === 200, 'total 2200/2000/200');
check(D.cases.length === 2200, 'cases length');
const ids = new Set(D.cases.map(c => c.sample_id));
check(ids.size === 2200, 'unique sample ids');
const formal = D.cases.filter(c => c.role === 'formal');
const reserve = D.cases.filter(c => c.role === 'reserve');
out.counts = { formal: formal.length, reserve: reserve.length };
out.truth_formal = {};
for (const t of ['R','G','T','E']) out.truth_formal[t] = formal.filter(c => c.truth === t).length;
check(out.truth_formal.R === 800 && out.truth_formal.G === 400 && out.truth_formal.T === 650 && out.truth_formal.E === 150, 'formal truth quotas');
out.module_formal = {};
for (const m of ['M1_whole_400','M2_local_600','M3_cross_1000']) out.module_formal[m] = formal.filter(c => c.module === m).length;
check(out.module_formal.M1_whole_400 === 400 && out.module_formal.M2_local_600 === 600 && out.module_formal.M3_cross_1000 === 1000, 'module quotas');
// filters
const st0 = A.emptyState();
function fc(f) { return A.filterCases(D.cases, Object.assign({}, f, {sort: 'batch'}), st0); }
out.filters = {};
for (const role of ['formal','reserve']) {
  const n = fc({role}).length;
  check(n === (role === 'formal' ? 2000 : 200), 'role filter ' + role);
  out.filters['role_' + role] = n;
}
out.filters.truth_R_formal = fc({role:'formal', truth:'R'}).length;
check(out.filters.truth_R_formal === 800, 'truth R formal');
out.filters.dataset_GenImage = fc({dataset:'GenImage'}).length;
check(out.filters.dataset_GenImage === 47, 'dataset GenImage 47');
out.filters.unseen_true_formal = fc({role:'formal', unseen:'true'}).length;
check(out.filters.unseen_true_formal === 1153, 'unseen dataset formal 1153 expected?');
out.filters.needsHuman_all = fc({needsHuman:true}).length;
check(out.filters.needsHuman_all === 532 + 57, 'pending count 589');
out.filters.near_dup = fc({risk:'near_dup'}).length;
check(out.filters.near_dup === 3, 'near dup 3');
out.filters.mask_large = fc({risk:'mask_large'}).length;
check(out.filters.mask_large === 7, 'mask large 7');
out.filters.content_low = fc({risk:'content_low'}).length;
check(out.filters.content_low === formal.filter(c => c.content_source.startsWith('auto')).length + reserve.filter(c => c.content_source.startsWith('auto')).length, 'content_low auto count');
const sid0 = D.cases[0].sample_id;
out.filters.search_sid = fc({q: sid0}).length;
check(out.filters.search_sid >= 1 && fc({q: sid0}).every(c => c.sample_id === sid0), 'search sample_id');
const src0 = formal.find(c => c.dataset === 'CASIA').source_id;
check(fc({q: src0}).some(c => c.source_id === src0), 'search source_id');
check(fc({q: 'no_such_sid_xyz'}).length === 0, 'search no match');
// area min/max
const areaKnown = D.cases.filter(c => c.mask_area_pct != null);
const aMin = 2, aMax = 15;
const expectedArea = areaKnown.filter(c => c.mask_area_pct >= 2 && c.mask_area_pct <= 15).length;
out.filters.area_range = fc({areaMin: String(aMin), areaMax: String(aMax)}).length;
check(out.filters.area_range === expectedArea, 'area range');
// mask kind
const mk = D.cases.find(c => c.mask_kind === 'polygon_rasterized');
out.filters.mask_kind_polygon = fc({maskKind:'polygon_rasterized'}).length;
check(out.filters.mask_kind_polygon === D.cases.filter(c => c.mask_kind === 'polygon_rasterized').length, 'mask kind filter');
// sorting and pagination
const sorted = fc({role:'formal'});
check(sorted[0].batch === 1 && sorted[0].order === 1, 'batch sort starts 1/1');
const r1 = A.renderCards(sorted, st0, 1, 60);
const r2 = A.renderCards(sorted, st0, 2, 60);
check((r1.html.match(/<article class="card"/g) || []).length === 60, 'page1 60 cards');
check((r2.html.match(/<article class="card"/g) || []).length === 60, 'page2 60 cards');
check(r1.pages === 34 && r1.total === 2000, 'pages 34 total 2000');
const card0 = A.renderCard(D.cases[0], st0);
check(card0.includes(D.cases[0].sample_id) && card0.includes('assets/thumb/'), 'card html');
// review state + localStorage
const st = A.loadState();
A.setDecision(st, sid0, 'pass', '测试备注：正常', 'document_text');
const stored = ctx._store['benchmark2000_review_v1'];
check(typeof stored === 'string' && stored.includes(sid0) && stored.includes('测试备注'), 'localStorage persisted');
const ctx2 = makeCtx(ctx._store);
const st2 = ctx2.WB_APP.loadState();
check(st2.reviews[sid0].status === 'pass' && st2.reviews[sid0].note === '测试备注：正常' && st2.reviews[sid0].content_adjust === 'document_text', 'state reload from localStorage');
const sc = A.statusCounts(st);
check(sc.reviewed === 1 && sc.pass === 1, 'statusCounts');
A.setReplacement(st, sid0, reserve[0].sample_id);
check(st.replacements[sid0] === reserve[0].sample_id, 'replacement suggestion stored');
// export/import JSON
const jtxt = A.exportJSON(st);
const parsed = JSON.parse(jtxt);
check(parsed.reviews[sid0].status === 'pass' && parsed.replacements[sid0] === reserve[0].sample_id, 'JSON export content');
const st3 = A.emptyState();
const imp = A.parseJSONImport(st3, jtxt);
check(imp.imported_reviews === 1 && st3.reviews[sid0].status === 'pass' && st3.replacements[sid0] === reserve[0].sample_id, 'JSON import');
// export/import CSV
const csv = A.exportCSV(st);
const lines = csv.split('\n');
check(lines.length === 2201, 'CSV 2201 lines');
check(lines[0].startsWith('sample_id,role,dataset,truth,module,auto_check_status'), 'CSV header');
const lineFor = lines.find(l => l.startsWith(sid0 + ','));
check(lineFor.includes(',pass,测试备注：正常,document_text,'), 'CSV row contains review');
const st4 = A.emptyState();
const impc = A.importCSV(st4, csv);
check(impc.imported_reviews === 1 && st4.reviews[sid0].status === 'pass' && st4.reviews[sid0].note === '测试备注：正常' && st4.replacements[sid0] === reserve[0].sample_id, 'CSV import roundtrip');
A.clearDecision(st, sid0);
check(!st.reviews[sid0], 'clear decision');
// home stats
const hs = A.computeHomeStats(st);
check(hs.auto_pass_formal === 1468, 'auto pass formal 1468');
out.home = hs;
// HTML sanity: inline app mount and script tags
check(html.includes('id="app"') && html.includes('src="data.js"') && html.includes('src="app.js"'), 'HTML scripts/app mount');
check(!/https?:\/\//i.test(html), 'HTML has no external network URL');
out.result = 'PASS';
out.cases_checks = { cards_2200: D.total_n, assets_all_present_checked_by_python: true };
console.log(JSON.stringify(out, null, 1));
