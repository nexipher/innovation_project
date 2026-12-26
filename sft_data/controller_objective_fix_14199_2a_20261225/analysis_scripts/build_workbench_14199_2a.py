#!/usr/bin/env python3
"""Build local before/after review workbench (17 failures + pass->fail cases)."""
from __future__ import annotations

import csv
import importlib.util
import json
import shutil
from collections import Counter
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
OUT = FIX / "sft_data/controller_objective_fix_14199_2a_20261225"
V1DIR = OUT / "replay_versions/V1_c896c724"
AUDIT = MAIN / "sft_data/controller_final_audit_14199_1_20261225"
EXP = MAIN / "sft_data/trufor_full_regression_14198_20261224"
REVIEW = OUT / "review"
ASSETS = REVIEW / "assets/cases"
SRC_ASSETS = EXP / "review/assets/cases"
spec = importlib.util.spec_from_file_location("rp", OUT / "analysis_scripts/replay_objective_14199_2a.py")
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)


def issue_details(res):
    out = []
    for d in res.get("defects") or []:
        det = d.get("details") or {}
        out.append({"code": d.get("code"), "message": d.get("message"),
                    "sentence": det.get("sentence") or det.get("phrase"),
                    "why": det.get("why"), "feedback": d.get("feedback")})
    return out


def main():
    REVIEW.mkdir(parents=True, exist_ok=True); ASSETS.mkdir(parents=True, exist_ok=True)
    idx = rp.load_arm_indexes()
    by = {(arm, e["sample_id"]): e for arm in rp.ARMS for e in idx[arm]["samples"]}
    pim = {}
    for r in csv.DictReader(open(EXP / "analysis/per_image.csv")):
        pim[(r["arm"], r["sample_id"])] = r
    rows = list(csv.DictReader(open(OUT / "replay560_per_session.csv")))
    row_by = {(r["arm"], r["sample_id"]): r for r in rows}
    f17 = json.loads((OUT / "failure17_before_after.json").read_text())["cases"]
    f17_by = {(c["arm"], c["sample_id"]): c for c in f17.values()}
    review = { (r["arm"], r["sample_id"]): r for r in csv.DictReader(open(OUT / "new_rejections_review.csv"))}
    released = { (r["arm"], r["sample_id"]): r for r in csv.DictReader(open(OUT / "released_false_rejections.csv"))}
    v1_review = { (r["arm"], r["sample_id"]): r for r in csv.DictReader(open(V1DIR / "new_rejections_review.csv"))}
    # include all F17 + all current pass->fail + the six V1-pass->fail/V2-released rule restatements
    keys = [(c["arm"], c["sample_id"]) for c in f17.values()]
    for r in rows:
        if r["change_category"] == "pass->fail" and (r["arm"], r["sample_id"]) not in keys:
            keys.append((r["arm"], r["sample_id"]))
    for k in released:
        if k not in keys:
            keys.append(k)
    cases = []
    copied = 0; missing_assets = []
    for arm, sid in keys:
        e = by[(arm, sid)]
        tr = rp.trace_of(e); fv = tr["final_verdict"]
        tb, tn, served = rp._tool_maps(tr)
        cands = fv["validation_pipeline"]["candidates"]["candidates"]
        rr = row_by.get((arm, sid), {})
        adopted_id = rr.get("original_adopted_candidate")
        cand = next((x for x in cands if x.get("candidate_id") == adopted_id), cands[-1])
        raw = cand.get("raw_output") or ""
        vis, snap, T = rp._state_at_turn(
            tr, cand.get("check_turn") or tr["metadata"].get("model_turn_count") or 0,
            str(cand.get("entry") or ""))
        res = rp.validate_candidate(raw, cand.get("parsed_verdict") or {}, vis, snap,
                                    rp.MODE[arm], served, tn, tb)
        ds = issue_details(res)
        f = f17_by.get((arm, sid))
        pi = pim.get((arm, sid), {})
        # assets: find matching set_group directory
        asset_rel = None; asset_names = []
        if pi:
            sg = pi.get("set_group") or ""
            for d in sorted(SRC_ASSETS.iterdir()):
                if d.name.endswith("__" + sid):
                    dst = ASSETS / d.name
                    dst.mkdir(parents=True, exist_ok=True)
                    for fn in sorted(d.iterdir()):
                        if fn.is_file():
                            tgt = dst / fn.name
                            if not tgt.exists():
                                shutil.copyfile(fn, tgt); copied += 1
                            asset_names.append(fn.name)
                    asset_rel = "assets/cases/" + d.name
                    break
        if not asset_names:
            missing_assets.append(sid)
        rev = review.get((arm, sid), {})
        rel = released.get((arm, sid), {})
        if f:
            repair_type = ("F17误拒消除"
                           if f.get("session_change_category") == "fail->pass"
                           else "F17系统失败")
        elif rel:
            repair_type = "规则复述误拒（V2已放行）"
        elif "certainty_invalid" in (rr.get("new_defect_codes") or ""):
            repair_type = "certainty旧漏洞"
        elif (rev.get("review_category") == "语义歧义"):
            repair_type = "未调用工具负向声明（语义歧义）"
        else:
            repair_type = "未调用工具负向声明漏检"
        if f:
            manual_review = bool((f.get("flags") or {}).get("manual_review_needed"))
            false_reject = bool((f.get("flags") or {}).get("false_reject_confirmed"))
            review_note = (f.get("flags") or {}).get("v2_review_note") or ""
        elif rel:
            manual_review = rel.get("manual_review_needed") == "True"
            false_reject = True
            review_note = rel.get("reason", "")
        else:
            manual_review = rev.get("manual_review_needed") == "True"
            false_reject = False  # ambiguous/uncertain is not a confirmed false reject
            review_note = rev.get("reason", "")
        after_codes = (f["after_codes"] if f else
                       [] if rel else
                       sorted({x for x in (rr.get("new_defect_codes") or "").split(";") if x}))
        before_codes = (f["before_codes"] if f else
                        (["unmeasured_tool_claimed_negative_result"] if rel else []))
        requires_rerun = (f.get("requires_model_rerun") if f else
                          (rel.get("requires_model_correction_or_rerun") == "True" if rel else True))
        cases.append({
            "id": (f["failure_id"] if f else ("PF-" + arm + "-" + sid)),
            "arm": arm, "mode": rp.MODE[arm], "sample_id": sid,
            "dataset": pi.get("dataset") or "", "set_group": pi.get("set_group") or "",
            "truth_overall": pi.get("truth_overall") or "",
            "truth_local": pi.get("truth_local") or "",
            "original_verdict": fv.get("verdict"), "original_local": fv.get("local_manipulation"),
            "original_formal_status": rr.get("original_formal_status"),
            "original_adopted_candidate": adopted_id,
            "before_codes": before_codes,
            "after_codes": after_codes,
            "change_category": ("pass->pass (V1 pass->fail)"
                                if rel else rr.get("change_category")),
            "primary_category": (f.get("primary_category") if f else ""),
            "primary_name": (f.get("primary_name") if f else repair_type),
            "flags": (f.get("flags") if f else {}),
            "repair_type": repair_type,
            "review_category": (rev.get("review_category") or
                                (rel.get("review_category") if rel else "")),
            "false_reject": false_reject,
            "manual_review": manual_review,
            "raw_overall_correct": (f.get("raw_overall_correct") if f else (pi.get("raw_overall") == pi.get("truth_overall"))),
            "raw_local_correct": (f.get("raw_local_correct") if f else (pi.get("raw_local") == pi.get("truth_local") if pi.get("mode") == "deep" else "N/A")),
            "requires_model_rerun": requires_rerun,
            "first_path_divergence": (f.get("first_path_divergence_candidate") if f else ""),
            "old_findings": (f.get("classification") if f else
                             ((v1_review.get((arm, sid), {}) or {}).get("classification") if rel else None)),
            "new_findings": ds,
            "raw_output": raw,
            "report": (cand.get("parsed_verdict") or {}).get("report") or "",
            "evidence": [{
                "evidence_id": t.get("evidence_id"), "source": t.get("source"),
                "call_id": t.get("call_id"), "raw_metric": t.get("raw_metric"),
                "reliability": t.get("reliability"),
                "candidates": [{
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "area_fraction": c.get("area_fraction"),
                    "strong_candidate": c.get("strong_candidate"),
                } for c in (t.get("candidate_regions") or []) if isinstance(c, dict)],
            } for t in vis],
            "assets_dir": asset_rel, "asset_names": asset_names,
            "review_note": review_note,
            "false_reject_review": (rel.get("false_reject") if rel else
                                    (rev.get("false_reject") if rev else "")),
        })
    counts = {
        "total": len(cases), "by_arm": dict(Counter(c["arm"] for c in cases)),
        "by_repair": dict(Counter(c["repair_type"] for c in cases)),
        "false_reject": sum(1 for c in cases if c["false_reject"]),
        "manual_review": sum(1 for c in cases if c["manual_review"]),
        "requires_rerun": sum(1 for c in cases if c["requires_model_rerun"]),
    }
    data = {"schema": "workbench_14199_2a/1",
            "title": "§14.199.2a 控制器客观校验修复前后审核工作台",
            "note": ("V2 补修：45 卡 = 17 个 §14.198 正式系统失败（11 误拒消除 + 6 仍失败）"
                     "+ V2 当前 22 条 pass→fail（6 certainty 旧漏洞 + 15 未调用工具真实错误"
                     " + 1 语义歧义待人工）+ 6 条 V1 误拒/V2 已放行的条件规则复述。"
                     "所有 after 结果为离线 verdict-layer 校验，不是重新运行模型的正式成绩；"
                     "图片为 §14.198 共享审核资产，实际调用状态以证据链/timeline 为准。"),
            "counts": counts, "cases": cases}
    (REVIEW / "wb_data.js").write_text("window.WB_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    html = HTML
    (REVIEW / "index.html").write_text(html, encoding="utf-8")
    info = {"schema": "workbench_14199_2a_build/1", "n_cases": len(cases),
            "assets_copied": copied, "missing_assets": missing_assets,
            "counts": counts, "html_chars": len(html),
            "data_chars": (REVIEW / "wb_data.js").stat().st_size}
    (REVIEW / "workbench_build.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))


HTML = r'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.199.2a 修复前后审核工作台</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#17212b;--muted:#5b6b7b;--line:#d7dee7;--accent:#14539a;--bad:#a61b1b;--good:#17643b;--warn:#9a5a00}
*{box-sizing:border-box}body{margin:0;font:13px/1.42 system-ui,-apple-system,"Segoe UI","Noto Sans SC",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:9px 13px;z-index:4}
h1{font-size:16px;margin:0 0 3px}.sub{margin:0 0 7px;color:var(--muted);font-size:12px}
.stats{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:7px}.stat{background:#eef2f7;border:1px solid var(--line);border-radius:4px;padding:2px 7px;font-size:12px}
.filters{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.filters label{font-size:12px;color:var(--muted);display:flex;align-items:center;gap:3px}
select,input{font:inherit;padding:3px 6px;border:1px solid var(--line);border-radius:4px;background:#fff}
main{padding:10px 13px 36px;max-width:1550px;margin:0 auto}.case{background:#fff;border:1px solid var(--line);border-radius:6px;margin-bottom:7px}
summary{cursor:pointer;padding:7px 9px;display:flex;flex-wrap:wrap;gap:5px 9px;align-items:center;list-style:none}
summary::-webkit-details-marker{display:none}.id{font-weight:700;color:var(--accent)}.badge{border:1px solid var(--line);border-radius:4px;padding:1px 6px;font-size:11px;background:#eef2f7}
.bad{background:#fdf0f0;border-color:#e7b3b3;color:var(--bad)}.good{background:#eef9f2;border-color:#b7ddc6;color:var(--good)}.warn{background:#fff7e8;border-color:#ecd3a5;color:var(--warn)}
.meta{font-size:12px;color:var(--muted)}.body{border-top:1px solid var(--line);padding:8px 9px;display:grid;grid-template-columns:minmax(260px,1fr) minmax(360px,1.5fr);gap:8px}
@media(max-width:900px){.body{grid-template-columns:1fr}}.box{border:1px solid var(--line);border-radius:5px;padding:6px 8px;min-width:0}.box h3{font-size:12px;margin:0 0 4px;color:var(--muted)}
pre{white-space:pre-wrap;word-break:break-word;font:11px/1.38 ui-monospace,Menlo,Consolas,monospace;background:#f8fafc;border:1px solid #e6ebf0;border-radius:4px;padding:5px;margin:3px 0;max-height:240px;overflow:auto}
.kv{display:grid;grid-template-columns:112px 1fr;gap:2px 6px;font-size:12px}.kv dt{color:var(--muted)}.kv dd{margin:0;word-break:break-word}
.imgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(115px,1fr));gap:5px}.imgs figure{margin:0}.imgs img{width:100%;height:86px;object-fit:contain;background:#f1f3f6;border:1px solid var(--line);border-radius:3px}.imgs figcaption{font-size:10px;color:var(--muted);word-break:break-all}
.links a{color:var(--accent);margin-right:9px;font-size:12px}.none{color:var(--muted);font-size:12px}
</style></head><body>
<header><h1 id="title"></h1><p class="sub" id="subnote"></p><div class="stats" id="stats"></div>
<div class="filters">
<label>arm <select id="f_arm"><option value="">全部</option></select></label>
<label>修复类型 <select id="f_repair"><option value="">全部</option></select></label>
<label>实验组 <select id="f_group"><option value="">全部</option></select></label>
<label>误拒 <select id="f_fr"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
<label>人工复核 <select id="f_man"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
<label>raw正确 <select id="f_raw"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
<label>需重跑 <select id="f_rerun"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
<label>搜索 <input id="f_q" placeholder="sample/id/code"></label><span class="meta" id="shown"></span>
</div></header><main><div id="empty" class="none">没有匹配案例。</div><div id="list"></div></main>
<script src="wb_data.js"></script><script>
(function(){
 var D=window.WB_DATA||{cases:[]}, $=function(id){return document.getElementById(id);};
 $('title').textContent=D.title||'';$('subnote').textContent=D.note||'';
 var c=D.counts||{}; [['total',c.total],['A0',(c.by_arm||{}).A0],['A1',(c.by_arm||{}).A1],['B0',(c.by_arm||{}).B0],['B1',(c.by_arm||{}).B1],['false_reject',c.false_reject],['manual',c.manual_review],['rerun',c.requires_rerun]].forEach(function(p){var s=document.createElement('span');s.className='stat';s.textContent=p[0]+'='+p[1];$('stats').appendChild(s);});
 function uniq(a){return a.filter(function(v,i){return v&&a.indexOf(v)===i;}).sort();}
 function fill(id,vals){vals.forEach(function(v){var o=document.createElement('option');o.value=v;o.textContent=v;$(id).appendChild(o);});}
 fill('f_arm',uniq(D.cases.map(function(x){return x.arm;})));fill('f_repair',uniq(D.cases.map(function(x){return x.repair_type;})));fill('f_group',uniq(D.cases.map(function(x){return x.set_group;})));
 function esc(x){return String(x==null?'':x).replace(/[&<>"]/g,function(ch){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch];});}
 function pre(x){return '<pre>'+esc(typeof x==='string'?x:JSON.stringify(x,null,1))+'</pre>';}
 function kv(o){var h='<dl class="kv">';Object.keys(o).forEach(function(k){h+='<dt>'+esc(k)+'</dt><dd>'+esc(o[k])+'</dd>';});return h+'</dl>';}
 function badge(t,cls){return '<span class="badge '+(cls||'')+'">'+esc(t)+'</span>';}
 function imgs(x){if(!x.assets_dir)return '<div class="none">无共享图片资产</div>';var map={orig:'原图（共享审核资产）',gt_overlay:'GT叠加（离线参考）',trufor_map:'TruFor异常图',trufor_conf:'TruFor可靠性图',pim_map:'PIM异常图',cand_B0:'候选crop B0',cand_B1:'候选crop B1'};var h='<div class="imgs">';x.asset_names.forEach(function(fn){var nm=fn.replace(/\.[^.]+$/,'');var lbl=map[nm]||fn;h+='<figure><a href="'+esc(x.assets_dir+'/'+fn)+'" target="_blank"><img loading="lazy" src="'+esc(x.assets_dir+'/'+fn)+'"></a><figcaption>'+esc(lbl)+'</figcaption></figure>';});return h+'</div>';}
 function caseHtml(x){var f=x.flags||{};var b=badge(x.id)+badge(x.arm+' '+x.repair_type,x.false_reject?'bad':'warn');
  if(x.false_reject)b+=badge('误拒','bad'); if(x.manual_review)b+=badge('需要人工复核','warn'); if(x.requires_model_rerun)b+=badge('需真实重跑验证','warn');
  if(x.raw_overall_correct===true)b+=badge('raw总体正确','good'); if(x.raw_overall_correct===false)b+=badge('raw总体错误','bad');
  if(x.change_category)b+=badge(x.change_category);
  var sum='<summary>'+b+'<span>'+esc(x.sample_id)+'</span><span class="meta">truth '+esc(x.truth_overall)+'/'+esc(x.truth_local)+' · raw '+esc(x.original_verdict)+'/'+esc(x.original_local)+' · old issues '+esc(x.before_codes.join(','))+' → new '+esc(x.after_codes.join(','))+'</span></summary>';
  var left='<div class="box"><h3>图像与专家证据（共享资产）</h3>'+imgs(x)+'<h3 style="margin-top:6px">当轮可见证据</h3>'+pre(x.evidence)+'</div>';
  var right='<div class="box"><h3>修复前后对照 / 为什么接受、拒绝或继续纠正</h3>'+kv({'repair_type':x.repair_type,'review_category':x.review_category,'false_reject_review':x.false_reject_review,'primary':x.primary_category+' '+x.primary_name,'change':x.change_category,'before_codes':x.before_codes.join('; '),'after_codes':x.after_codes.join('; '),'raw_overall_correct':x.raw_overall_correct,'raw_local_correct':x.raw_local_correct,'requires_model_rerun':x.requires_model_rerun,'first_path_divergence':x.first_path_divergence})+
   (x.review_note?'<div class="meta">review note</div>'+pre(x.review_note):'')+
   '<div class="meta">new findings (fixed validator)</div>'+pre(x.new_findings)+
   '<div class="meta">original model raw output (adopted candidate)</div>'+pre(x.raw_output)+
   '<div class="meta">report</div>'+pre(x.report)+'</div>';
  var links='<div class="box links"><h3>记录与分析链接</h3><a href="../replay560_per_session.csv" target="_blank">replay560_per_session.csv</a><a href="../failure17_before_after.csv" target="_blank">failure17_before_after.csv</a><a href="../new_rejections_review.md" target="_blank">new_rejections_review.md</a><a href="../new_rejections_review.csv" target="_blank">new_rejections_review.csv</a><a href="../original28_review.csv" target="_blank">original28_review.csv</a><a href="../released_false_rejections.csv" target="_blank">released_false_rejections.csv</a><a href="../three_version_comparison.md" target="_blank">three_version_comparison.md</a><a href="../certainty_review.csv" target="_blank">certainty_review.csv</a><a href="../fast_status_audit.csv" target="_blank">fast_status_audit.csv</a></div>';
  return '<details class="case" data-id="'+esc(x.id)+'" data-arm="'+esc(x.arm)+'">'+sum+'<div class="body"><div>'+left+links+'</div><div>'+right+'</div></div></details>';}
 var list=$('list');D.cases.forEach(function(x){list.insertAdjacentHTML('beforeend',caseHtml(x));});
 function apply(){var arm=$('f_arm').value,rep=$('f_repair').value,grp=$('f_group').value,fr=$('f_fr').value,man=$('f_man').value,raw=$('f_raw').value,rer=$('f_rerun').value,q=$('f_q').value.trim().toLowerCase();var n=0;
  Array.prototype.forEach.call(document.querySelectorAll('details.case'),function(el){var x=D.cases.filter(function(c){return c.id===el.getAttribute('data-id');})[0];var ok=true;
   if(arm&&x.arm!==arm)ok=false;if(rep&&x.repair_type!==rep)ok=false;if(grp&&x.set_group!==grp)ok=false;
   if(fr&&String(!!x.false_reject)!==(fr==='yes'?'true':'false'))ok=false;
   if(man&&String(!!x.manual_review)!==(man==='yes'?'true':'false'))ok=false;
   if(raw&&String(!!x.raw_overall_correct)!==(raw==='yes'?'true':'false'))ok=false;
   if(rer&&String(!!x.requires_model_rerun)!==(rer==='yes'?'true':'false'))ok=false;
   if(q&&JSON.stringify(x).toLowerCase().indexOf(q)<0)ok=false;
   el.style.display=ok?'':'none';if(ok)n++;});
  $('shown').textContent='显示 '+n+'/'+D.cases.length;$('empty').style.display=n?'none':'block';}
 ['f_arm','f_repair','f_group','f_fr','f_man','f_raw','f_rerun'].forEach(function(id){$(id).addEventListener('change',apply);});$('f_q').addEventListener('input',apply);
 window.__WB_APPLY__=apply;window.__WB_CASES__=D.cases;apply();})();
</script></body></html>'''


if __name__ == "__main__":
    main()
