#!/usr/bin/env node
/* Minimal DOM-stub smoke test of §14.200.2 workbench init/render/tabs/modal. */
const fs=require('fs'),path=require('path'),vm=require('vm');
const root=process.argv[2]||'/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1_candidate/review/workbench';
const dataJs=fs.readFileSync(path.join(root,'data.js'),'utf8');
const appJs=fs.readFileSync(path.join(root,'app.js'),'utf8');
function El(id){this.id=id||'';this._html='';this.textContent='';this.value='';this.style={};this.dataset={};this.files=[];this.classList={add(){},remove(){},toggle(){}};this.onclick=null;this.onchange=null;this.oninput=null;}
Object.defineProperty(El.prototype,'innerHTML',{get(){return this._html;},set(v){this._html=String(v);}});
El.prototype.appendChild=function(){};
El.prototype.click=function(){};
const els={};
function getEl(id){ if(!(id in els)) els[id]=new El(id); return els[id]; }
let tabEls=[];
const store={};
const sandbox={console,setTimeout:(f)=>{return 1;},clearTimeout:()=>{},Date,JSON,Math,String,Number,Boolean,Array,Object,Set,Map,isFinite,parseInt,parseFloat,Blob:function(){},URL:{createObjectURL(){return 'blob:x';},revokeObjectURL(){}},document:{
 getElementById:getEl, documentElement:{style:{setProperty(){}}},
 querySelectorAll:(sel)=>{ if(sel==='[data-tab]') return tabEls; return []; },
 createElement:()=>new El('a'),
 addEventListener:()=>{}, body:{appendChild(){}},
},localStorage:{getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{store[k]=String(v);},removeItem:k=>{delete store[k];}}};
sandbox.window=sandbox; sandbox.__WB_NO_INIT__=true;
vm.createContext(sandbox); vm.runInContext(dataJs,sandbox); vm.runInContext(appJs,sandbox);
// patch querySelectorAll to parse tabs from current app html; then init
const origQS=sandbox.document.querySelectorAll;
sandbox.document.querySelectorAll=(sel)=>{
 if(sel==='[data-tab]'){const h=getEl('app').innerHTML; const out=[]; const re=/data-tab="([^"]+)"/g; let m; while((m=re.exec(h))){const e=new El('');e.dataset.tab=m[1];out.push(e);} tabEls=out; return out;}
 return origQS(sel);
};
sandbox.WB_APP.initUI();
if(!getEl('app').innerHTML.includes('总览')) throw new Error('overview not rendered');
const tabs=getEl('app').innerHTML.match(/data-tab="[^"]+"/g)||[];
if(!tabs.includes('data-tab="all"')) throw new Error('missing all tab');
// switch to 'all' tab via its onclick (bound in bind)
const allBtn=tabEls.find(b=>b.dataset.tab==='all');
if(!allBtn||typeof allBtn.onclick!=='function') throw new Error('tab onclick not bound');
allBtn.onclick();
const rh=getEl('app').innerHTML;
if(!rh.includes('class="grid"')||!rh.includes('class="card"')) throw new Error('review grid not rendered; html='+rh.slice(0,300));
if((rh.match(/<article class="card"/g)||[]).length!==60) throw new Error('expected 60 cards on page1');
// open modal for first case
const sid=sandbox.WB_DATA.cases[0].sample_id;
sandbox.WB_UI.open(sid);
const mh=getEl('modalbox').innerHTML;
if(!mh.includes(sid)||!mh.includes('人工审核')) throw new Error('modal not rendered');
// click status pass and save using stubbed elements
sandbox.WB_UI.pickStatus('pass');
getEl('rv_note').value='dom test note';
getEl('rv_adjust').value='';
getEl('rv_save').onclick();
const saved=JSON.parse(store['benchmark2000_review_v1']||'{}');
if(!saved.reviews||!saved.reviews[sid]||saved.reviews[sid].status!=='pass') throw new Error('DOM save failed');
console.log(JSON.stringify({result:'PASS',tabs:tabs.length,cards_page1:60,modal_ok:true,saved_status:saved.reviews[sid].status},null,1));
