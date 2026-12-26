#!/usr/bin/env node
/* DOM-stub smoke test of §14.200.3 frozen workbench init/tabs/modal/replacement tab. */
const fs=require('fs'),path=require('path'),vm=require('vm');
const root=process.argv[2]||'/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1/review/workbench';
const dataJs=fs.readFileSync(path.join(root,'data.js'),'utf8');
const appJs=fs.readFileSync(path.join(root,'app.js'),'utf8');
function El(id){this.id=id||'';this._html='';this.textContent='';this.value='';this.style={};this.dataset={};this.files=[];this.classList={add(){},remove(){},toggle(){}};this.onclick=null;this.onchange=null;this.oninput=null;}
Object.defineProperty(El.prototype,'innerHTML',{get(){return this._html;},set(v){this._html=String(v);}});
El.prototype.appendChild=function(){}; El.prototype.click=function(){};
const els={}; function getEl(id){if(!(id in els)) els[id]=new El(id); return els[id];}
let tabEls=[]; const store={};
const sandbox={console,setTimeout:()=>1,clearTimeout:()=>{},Date,JSON,Math,String,Number,Boolean,Array,Object,Set,Map,isFinite,parseInt,parseFloat,Blob:function(){},URL:{createObjectURL(){return 'blob:x';},revokeObjectURL(){}},document:{getElementById:getEl,documentElement:{style:{setProperty(){}}},querySelectorAll:sel=>sel==='[data-tab]'?tabEls:[],createElement:()=>new El('a'),addEventListener:()=>{},body:{appendChild(){}}},localStorage:{getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{store[k]=String(v);},removeItem:k=>{delete store[k];}}};
sandbox.window=sandbox; sandbox.__WB_NO_INIT__=true; vm.createContext(sandbox); vm.runInContext(dataJs,sandbox); vm.runInContext(appJs,sandbox);
const origQS=sandbox.document.querySelectorAll;
sandbox.document.querySelectorAll=sel=>{if(sel==='[data-tab]'){const h=getEl('app').innerHTML; const out=[]; const re=/data-tab="([^"]+)"/g; let m; while((m=re.exec(h))){const e=new El('');e.dataset.tab=m[1];out.push(e);} tabEls=out; return out;} return origQS(sel);};
sandbox.WB_APP.initUI();
const home=getEl('app').innerHTML;
if(!home.includes('正式冻结状态')||!home.includes('定位计分适用范围')||!home.includes('替换/候补补齐')) throw new Error('home missing frozen/localization/replacement panels');
const tabs=home.match(/data-tab="[^"]+"/g)||[];
if(!tabs.includes('data-tab="replace"')) throw new Error('missing replace tab');
// all tab
const allBtn=tabEls.find(b=>b.dataset.tab==='all'); if(!allBtn||!allBtn.onclick) throw new Error('all tab missing');
allBtn.onclick(); const rh=getEl('app').innerHTML;
if(!rh.includes('class="grid"')||(rh.match(/<article class="card"/g)||[]).length!==60) throw new Error('review grid render');
// replace tab
const repBtn=tabEls.find(b=>b.dataset.tab==='replace'); if(!repBtn) throw new Error('replace tab missing');
repBtn.onclick(); const repHtml=getEl('app').innerHTML;
if(!repHtml.includes('pairgrid')||(repHtml.match(/class="pairbox"/g)||[]).length!==59) throw new Error('replacement tab render count='+((repHtml.match(/class="pairbox"/g)||[]).length));
// modal on replacement new sample
const sid='a1814d445d9697560b7f'; // formal raw replacement
sandbox.WB_UI.open(sid); const mh=getEl('modalbox').innerHTML;
if(!mh.includes(sid)||!mh.includes('人工审核')||!mh.includes('替换/补齐前后对照')||!mh.includes('定位计分适用范围')||!mh.includes('视觉预审依据')) throw new Error('modal missing new sections');
// save review
sandbox.WB_UI.pickStatus('pass'); getEl('rv_note').value='dom frozen test'; getEl('rv_adjust').value=''; getEl('rv_save').onclick();
const saved=JSON.parse(store['benchmark2000_review_v1_frozen']||'{}');
if(!saved.reviews||!saved.reviews[sid]||saved.reviews[sid].status!=='pass') throw new Error('DOM save failed');
console.log(JSON.stringify({result:'PASS',tabs:tabs.length,replacement_pairs:59,modal_new_sections:true,saved_status:saved.reviews[sid].status},null,1));
