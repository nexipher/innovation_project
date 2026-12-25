const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = process.argv[2];
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const wbjs = fs.readFileSync(path.join(root, 'wb_data.js'), 'utf8');
// minimal DOM stub
const ids = {};
function El(id){ this.id=id; this.value=''; this.textContent=''; this.innerHTML=''; this.style={}; this.children=[]; this.listeners={}; }
El.prototype.appendChild=function(c){this.children.push(c);};
El.prototype.insertAdjacentHTML=function(pos,h){ this.innerHTML+=h; };
El.prototype.addEventListener=function(ev,fn){this.listeners[ev]=fn;};
El.prototype.getAttribute=function(k){ if(k==='data-id') return this._id; return null; };
function getEl(id){ if(!ids[id]) ids[id]=new El(id); return ids[id]; }
const details = [];
const doc = {
  getElementById:getEl,
  createElement:function(tag){return new El(tag);},
  querySelectorAll:function(sel){ if(sel==='details.case') return details; return []; }
};
// capture case elements when list.insertAdjacentHTML called by scanning html later is hard;
// run data script, parse case ids from data, pre-create fake details nodes.
const ctx = { window:{}, document:doc, console };
vm.createContext(ctx);
vm.runInContext(wbjs, ctx);
const data = ctx.window.WB_DATA;
data.cases.forEach(c=>{ const e=new El('details'); e._id=c.failure_id; details.push(e); });
// extract last inline script
const m = [...html.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)];
const inline = m[m.length-1][1];
vm.runInContext(inline, ctx);
// test filters
function countVisible(){ return details.filter(d=>d.style.display!=='none').length; }
const results = {};
results.total = data.cases.length;
results.initial_visible = countVisible();
getEl('f_arm').value='B1'; getEl('f_fr').value='no'; ctx.window.__WB_APPLY__(); results.filter_B1_noFR = countVisible();
getEl('f_arm').value=''; getEl('f_fr').value='yes'; ctx.window.__WB_APPLY__(); results.filter_false_reject = countVisible();
getEl('f_fr').value=''; getEl('f_rawc').value='yes'; ctx.window.__WB_APPLY__(); results.filter_raw_correct = countVisible();
getEl('f_rawc').value=''; getEl('f_cat').value='F3'; ctx.window.__WB_APPLY__(); results.filter_F3 = countVisible();
getEl('f_cat').value=''; getEl('f_pim').value='yes'; ctx.window.__WB_APPLY__(); results.filter_pim_yes = countVisible();
getEl('f_pim').value=''; getEl('f_q').value='51724'; ctx.window.__WB_APPLY__(); results.search_51724 = countVisible();
const out = {
  schema:'workbench_validation_14199_1/1', js_ok:true,
  cases: results.total, details_rendered: details.length,
  inline_script_chars: inline.length,
  checks: results,
  expected: {total:data.cases.length, initial_visible:data.cases.length, filter_B1_noFR:data.cases.filter(c=>c.arm==='B1'&&!c.flags.false_reject_confirmed).length, filter_false_reject:data.cases.filter(c=>c.flags.false_reject_confirmed).length, filter_raw_correct:data.cases.filter(c=>c.raw.overall_correct).length, filter_F3:data.cases.filter(c=>c.primary_category==='F3').length, filter_pim_yes:data.cases.filter(c=>c.tools.pim_called).length, search_51724:data.cases.filter(c=>JSON.stringify(c).includes('51724')).length}
};
// compute actual expected dynamically with Python later; print json
console.log(JSON.stringify(out, null, 1));
