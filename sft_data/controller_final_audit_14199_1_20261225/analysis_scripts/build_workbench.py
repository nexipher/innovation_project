#!/usr/bin/env python3
"""Build compact local review workbench for 17 formal system failures."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

AUDIT = A.AUDIT
REVIEW = AUDIT / "review"
ASSETS = REVIEW / "assets/cases"
SRC_ASSETS = A.EXP14198 / "review/assets/cases"
FAIL = json.loads((AUDIT / "failure17_summary.json").read_text(encoding="utf-8"))
ATTR = json.loads((AUDIT / "analysis/failure17_primary_attribution.json").read_text(encoding="utf-8"))


def href_from_review(path: Path):
    try:
        return str(Path(path).relative_to(REVIEW))
    except Exception:
        try:
            rel = Path(path).relative_to(A.ROOT)
            return "../../../" + str(rel)
        except Exception:
            return str(path)


def build():
    REVIEW.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    cases = []
    missing_assets = []
    copied = 0
    for c in FAIL["cases"]:
        fid = c["failure_id"]
        cf_path = AUDIT / "failure17_cases" / Path(c["case_file"]).name
        d = json.loads(cf_path.read_text(encoding="utf-8"))
        attr = ATTR.get(c["failure_id_key"], {})
        key = f"{c['arm']}|{c['sample_id']}"
        # find shared assets directory
        dir_candidates = []
        sg = d.get("set_group") or ""
        ts = d.get("task_set") or ""
        for g in [sg, ts, "orig_remaining44", "orig16", "cross12", "cross_remaining68"]:
            if not g:
                continue
            p = SRC_ASSETS / f"{g}__{c['sample_id']}"
            if p.exists() and p not in dir_candidates:
                dir_candidates.append(p)
        # also search suffix match if exact not found
        if not dir_candidates:
            for p in SRC_ASSETS.iterdir():
                if p.name.endswith("__" + c["sample_id"]):
                    dir_candidates.append(p)
                    break
        asset_names = []
        if dir_candidates:
            src_dir = dir_candidates[0]
            dst = ASSETS / f"{sg or ts}__{c['sample_id']}"
            dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(src_dir.iterdir()):
                if f.is_file():
                    target = dst / f.name
                    if not target.exists():
                        shutil.copyfile(f, target)
                        copied += 1
                    asset_names.append(f.name)
        else:
            missing_assets.append(fid)
        assets_rel = f"assets/cases/{sg or ts}__{c['sample_id']}" if asset_names else None
        # compact tool events
        events = []
        for ev in (d.get("tools") or {}).get("events") or []:
            if not isinstance(ev, dict):
                continue
            events.append({k: ev.get(k) for k in ("seq", "kind", "turn", "model_turn", "action", "tool", "source",
                                                   "requested_bbox", "verdict", "local_manipulation", "label_conflict",
                                                   "calls", "trigger", "reason", "trigger_feedback_kinds",
                                                   "evidence_ids_before", "status") if ev.get(k) is not None})
        # conversation keep all (already compact)
        conv = []
        for m in d.get("conversation") or []:
            conv.append({k: m.get(k) for k in ("index", "from", "kind", "chars", "images", "text", "text_excerpt", "text_chars") if m.get(k) is not None})
        # failure issues compact
        def compact_issues(lst):
            out = []
            for it in lst or []:
                if not isinstance(it, dict):
                    continue
                find = it.get("finding") if isinstance(it.get("finding"), dict) else {}
                out.append({
                    "layer": it.get("layer"), "category": it.get("category"), "code": it.get("code"),
                    "severity": it.get("severity"), "message": it.get("message"), "feedback": it.get("feedback"),
                    "why": find.get("why") or it.get("why"), "sentence": find.get("sentence") or it.get("sentence"),
                    "candidate_id": find.get("candidate_id"), "bbox": find.get("bbox"),
                    "cited_evidence_ids": find.get("cited_evidence_ids"),
                })
            return out
        fail = d.get("failure") or {}
        fvc = d.get("final_verdict_core") or {}
        case_obj = {
            "failure_id": fid, "arm": c["arm"], "mode": "fast" if c["arm"].startswith("A") else "deep",
            "version": "V0(§14.196)" if c["arm"] in ("A0", "B0") else "V1(§14.197)",
            "sample_id": c["sample_id"], "dataset": d.get("dataset") or "", "task_set": ts, "set_group": sg,
            "truth": c["truth"], "raw": c["raw"], "formal": c["formal"], "final_status": c["final_status"],
            "failure_codes": c["failure_codes"], "first_codes": c["first_codes"],
            "primary_category": c["primary_category"], "primary_name": c["primary_name"],
            "secondary_categories": c["secondary_categories"], "flags": c["flags"], "answers": c["answers"],
            "classification": d.get("classification") or attr,
            "primary_attribution": attr,
            "report": d.get("report") or "", "reasoning": d.get("reasoning") or "",
            "synthesis": d.get("synthesis") or "", "synthesis_status": d.get("synthesis_status") if "synthesis_status" in d else (d.get("synthesis") or {}).get("status") if isinstance(d.get("synthesis"), dict) else "",
            "report_check": d.get("report_check") or fvc.get("report_check"),
            "inputs": d.get("inputs") or {}, "tools": {k: (d.get("tools") or {}).get(k) for k in ("executed_order", "expert_calls", "first_tool", "pim_called", "failed_tool_calls", "unavailable_tool_calls")},
            "tool_events": events,
            "budget": d.get("budget") or {},
            "model_calls": d.get("model_calls") or [],
            "conversation": conv,
            "feedback_events": d.get("feedback_events") or [],
            "candidate_chain": d.get("candidate_chain") or {},
            "failure_detail": {
                "first_candidate_id": fail.get("first_candidate_id"), "first_entry": fail.get("first_entry"),
                "first_issue_codes": fail.get("first_issue_codes"), "final_issue_codes": fail.get("final_issue_codes"),
                "objective_latest": fail.get("objective_latest"), "evidence_check_status": fail.get("evidence_check_status"),
                "correction_incomplete": fail.get("correction_incomplete"),
                "final_issues": compact_issues(fail.get("final_issues")),
                "evidence_check_findings": compact_issues(fail.get("evidence_check_findings") or []),
                "evidence_check_after_correction": compact_issues(fail.get("evidence_check_after_correction") or []),
                "verdict_validation_checks": fail.get("verdict_validation_checks") or [],
                "rule_locations": fail.get("rule_locations") or [],
            },
            "source": {k: d.get("source", {}).get(k) for k in ("source_label", "record_file", "record_file_href", "trace_file", "trace_file_href", "case_file")},
            "assets_dir": assets_rel, "asset_names": asset_names,
            "case_json_rel": "../failure17_cases/" + cf_path.name,
            "case_md_rel": "../failure17_cases/" + cf_path.with_suffix(".md").name,
        }
        cases.append(case_obj)
    data = {
        "schema": "workbench_14199_1/1",
        "title": "§14.199.1 控制器最终审计 — 17 正式系统失败工作台",
        "note": ("本工作台仅展示17个正式系统失败（validation_failed）arm-sample；每个样本单独卡片。"
                 "图片资产为§14.198按样本共享审核资产，可能包含非本会话实际调用专家的离线/共享图；实际调用时序以 tool timeline 为准。"
                 "GT仅用于正确性标注，不参与运行期规则。"),
        "counts": {"n": len(cases), "by_arm": dict(Counter(c["arm"] for c in cases)),
                   "by_primary": dict(Counter(c["primary_category"] for c in cases)),
                   "false_reject": sum(1 for c in cases if c["flags"].get("false_reject_confirmed")),
                   "true_model_error": sum(1 for c in cases if c["flags"].get("true_model_error_in_rejected_output")),
                   "manual_review": sum(1 for c in cases if c["flags"].get("manual_review_needed")),
                   "raw_overall_correct": sum(1 for c in cases if c["raw"].get("overall_correct"))},
        "cases": cases,
    }
    (REVIEW / "wb_data.js").write_text("window.WB_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    html = HTML_TEMPLATE
    (REVIEW / "index.html").write_text(html, encoding="utf-8")
    build_info = {
        "schema": "workbench_14199_1_build/1", "n_cases": len(cases),
        "assets_copied": copied, "missing_asset_cases": missing_assets,
        "by_arm": data["counts"]["by_arm"], "by_primary": data["counts"]["by_primary"],
        "html_chars": len(html), "data_js_chars": (REVIEW / "wb_data.js").stat().st_size,
        "relative_paths": True, "asset_policy": "shared §14.198 per-sample review assets, not per-arm delivered evidence proof",
    }
    (REVIEW / "workbench_14199_1_build.json").write_text(json.dumps(build_info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("workbench cases", len(cases), "assets copied", copied, "missing", missing_assets)


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>§14.199.1 控制器最终审计 — 17 正式系统失败工作台</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#17212b;--muted:#5c6b7a;--line:#d8dee6;--accent:#14539a;--warn:#a55b00;--bad:#a61b1b;--good:#17643b;--chip:#eef2f7}
*{box-sizing:border-box}body{margin:0;font:13px/1.45 system-ui,-apple-system,"Segoe UI","Noto Sans SC",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line);padding:10px 14px}
h1{font-size:16px;margin:0 0 4px} .sub{color:var(--muted);font-size:12px;margin:0 0 8px}
.stats{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}.stat{background:var(--chip);border:1px solid var(--line);border-radius:5px;padding:3px 7px;font-size:12px}
.filters{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.filters select,.filters input{font:inherit;padding:4px 6px;border:1px solid var(--line);border-radius:4px;background:#fff}
.filters label{font-size:12px;color:var(--muted);display:flex;align-items:center;gap:3px}
main{padding:12px 14px 40px;max-width:1500px;margin:0 auto}
.case{background:var(--card);border:1px solid var(--line);border-radius:7px;margin:0 0 8px;overflow:hidden}
summary{cursor:pointer;padding:8px 10px;display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;list-style:none}
summary::-webkit-details-marker{display:none}.fid{font-weight:700;color:var(--accent)}.badge{display:inline-block;border-radius:4px;padding:1px 6px;font-size:11px;background:var(--chip);border:1px solid var(--line)}
.bad{color:var(--bad);border-color:#e7b3b3;background:#fdf0f0}.warn{color:var(--warn);border-color:#ecd3a5;background:#fff7e8}.good{color:var(--good);border-color:#b7ddc6;background:#eef9f2}
.meta{color:var(--muted);font-size:12px}.body{padding:8px 10px 12px;border-top:1px solid var(--line);display:grid;grid-template-columns:minmax(250px, .9fr) minmax(340px, 1.4fr);gap:10px}
@media(max-width:900px){.body{grid-template-columns:1fr}}
.box{border:1px solid var(--line);border-radius:5px;padding:7px 8px;background:#fff;min-width:0}
.box h3{font-size:12px;margin:0 0 4px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}
pre{white-space:pre-wrap;word-break:break-word;margin:3px 0;font:11.5px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:#f8fafc;border:1px solid #e7ebf0;border-radius:4px;padding:5px;max-height:240px;overflow:auto}
.kv{display:grid;grid-template-columns:120px 1fr;gap:2px 6px;font-size:12px}.kv dt{color:var(--muted)}.kv dd{margin:0;word-break:break-word}
.imgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:5px}.imgs figure{margin:0}.imgs img{width:100%;height:90px;object-fit:contain;background:#f1f3f6;border:1px solid var(--line);border-radius:3px}.imgs figcaption{font-size:10.5px;color:var(--muted);word-break:break-all}
.timeline{max-height:260px;overflow:auto}.ev{border-left:3px solid var(--line);padding:2px 0 2px 6px;margin:3px 0;font-size:12px}.ev.tool{border-color:var(--accent)}.ev.verdict{border-color:var(--good)}.ev.format{border-color:var(--warn)}
.links a{color:var(--accent);margin-right:10px;font-size:12px}table{border-collapse:collapse;width:100%;font-size:11.5px}td,th{border:1px solid var(--line);padding:3px 4px;vertical-align:top;text-align:left}
.none{color:var(--muted);font-size:12px;padding:8px}#empty{display:none;padding:16px;color:var(--muted)}
</style>
</head>
<body>
<header>
  <h1 id="title"></h1>
  <p class="sub" id="subnote"></p>
  <div class="stats" id="stats"></div>
  <div class="filters">
    <label>arm <select id="f_arm"><option value="">全部</option></select></label>
    <label>主类 <select id="f_cat"><option value="">全部</option></select></label>
    <label>假拒绝 <select id="f_fr"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
    <label>raw总体正确 <select id="f_rawc"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
    <label>人工复核 <select id="f_man"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
    <label>数据集 <select id="f_ds"><option value="">全部</option></select></label>
    <label>真实模型错误 <select id="f_tme"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
    <label>PIM <select id="f_pim"><option value="">全部</option><option value="yes">是</option><option value="no">否</option></select></label>
    <label>搜索 <input id="f_q" placeholder="sample/failure_id/rule"></label>
    <span class="meta" id="shown"></span>
  </div>
</header>
<main><div id="empty">没有匹配的样本。</div><div id="list"></div></main>
<script src="wb_data.js"></script>
<script>
(function(){
  var D = window.WB_DATA || {cases:[]};
  var $ = function(id){return document.getElementById(id);};
  $('title').textContent = D.title || '17 失败工作台';
  $('subnote').textContent = D.note || '';
  var counts = D.counts || {};
  var statBits = ['n='+counts.n,'A0='+(counts.by_arm||{}).A0,'A1='+(counts.by_arm||{}).A1,'B0='+(counts.by_arm||{}).B0,'B1='+(counts.by_arm||{}).B1,'false_reject='+counts.false_reject,'raw_correct='+counts.raw_overall_correct,'manual_review='+counts.manual_review];
  statBits.forEach(function(t){var s=document.createElement('span');s.className='stat';s.textContent=t;$('stats').appendChild(s);});
  function fill(sel, vals){vals.forEach(function(v){var o=document.createElement('option');o.value=v;o.textContent=v;$(sel).appendChild(o);});}
  function uniq(arr){return arr.filter(function(v,i){return v && arr.indexOf(v)===i;}).sort();}
  fill('f_arm', uniq(D.cases.map(function(c){return c.arm;})));
  fill('f_cat', uniq(D.cases.map(function(c){return c.primary_category;})));
  fill('f_ds', uniq(D.cases.map(function(c){return c.dataset;})));
  function esc(x){return String(x===undefined||x===null?'':x).replace(/[&<>"]/g,function(ch){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch];});}
  function jsonPre(x){return '<pre>'+esc(typeof x==='string'?x:JSON.stringify(x,null,1))+'</pre>';}
  function kv(obj){var h='<dl class="kv">';Object.keys(obj).forEach(function(k){h+='<dt>'+esc(k)+'</dt><dd>'+esc(obj[k])+'</dd>';});return h+'</dl>';}
  function badge(t,cls){return '<span class="badge '+(cls||'')+'">'+esc(t)+'</span>';}
  function imgBox(c){
    var dir=c.assets_dir; if(!dir){return '<div class="box"><h3>图像与专家证据</h3><div class="none">无共享资产</div></div>';}
    var labels={orig:'原图（共享审核资产）',gt_overlay:'GT叠加（离线正确性参考，运行期不可见）',trufor_map:'TruFor异常图（共享资产）',trufor_conf:'TruFor可靠性图（共享资产）',pim_map:'PIM异常图（共享资产）',cand_B0:'候选crop B0（共享资产）',cand_B1:'候选crop B1（共享资产）'};
    var h='<div class="box"><h3>图像与专家证据 <span class="meta">（共享 per-sample 资产；调用状态见时间线）</span></h3><div class="imgs">';
    (c.asset_names||[]).forEach(function(fn){
      var nm=fn.replace(/\.[^.]+$/,''); var lbl=labels[nm]||fn;
      h+='<figure><a href="'+esc(dir+'/'+fn)+'" target="_blank"><img loading="lazy" src="'+esc(dir+'/'+fn)+'" alt="'+esc(lbl)+'"></a><figcaption>'+esc(lbl)+'</figcaption></figure>';
    });
    h+='</div><div class="meta">实际执行顺序：'+esc((c.tools||{}).executed_order||'')+'；PIM called='+esc((c.tools||{}).pim_called)+'；first_tool='+esc((c.tools||{}).first_tool)+'</div></div>';
    return h;
  }
  function timelineBox(c){
    var h='<div class="box"><h3>工具/输出时序（tool events）</h3><div class="timeline">';
    (c.tool_events||[]).forEach(function(ev){
      var cls=ev.kind==='expert_request'||ev.kind==='expert_measurement'?'tool':(ev.kind==='model_turn'?'':'format');
      var bits=[ev.seq,ev.kind,'turn='+ev.turn];
      if(ev.action)bits.push('action='+ev.action);
      if(ev.tool)bits.push('tool='+ev.tool);
      if(ev.requested_bbox)bits.push('bbox='+JSON.stringify(ev.requested_bbox));
      if(ev.calls)bits.push('calls='+JSON.stringify(ev.calls));
      if(ev.verdict)bits.push('verdict='+ev.verdict+'/'+(ev.local_manipulation||''));
      if(ev.trigger)bits.push('trigger='+ev.trigger);
      if(ev.reason)bits.push('reason='+ev.reason);
      h+='<div class="ev '+cls+'">'+esc(bits.join(' · '))+'</div>';
    });
    return h+'</div></div>';
  }
  function caseHtml(c){
    var f=c.flags||{};
    var badges='';
    badges+=badge(c.arm+' · '+c.primary_category+' '+c.primary_name, c.primary_category==='F1'||c.primary_category==='F6'?'warn':'bad');
    if(f.false_reject_confirmed)badges+=badge('假拒绝','bad');
    if(f.true_model_error_in_rejected_output)badges+=badge('被拒输出含真实模型错误','warn');
    if(f.protocol_or_budget_issue)badges+=badge('协议/预算','warn');
    if(f.manual_review_needed)badges+=badge('需要人工复核','warn');
    if(c.raw.overall_correct)badges+=badge('raw总体正确','good');
    var head='<summary><span class="fid">'+esc(c.failure_id)+'</span><span>'+esc(c.arm)+'</span><span>'+esc(c.sample_id)+'</span>'+badges+'<span class="meta">truth '+esc(c.truth.overall)+'/'+esc(c.truth.local)+' · raw '+esc(c.raw.overall)+'/'+esc(c.raw.local)+' · formal '+esc(c.formal.overall)+'/'+esc(c.formal.local)+'</span></summary>';
    var left=imgBox(c)+timelineBox(c)+'<div class="box"><h3>预算/权限/工具</h3>'+kv({
      'model_turns':(c.budget||{}).model_turns,'model_call_attempts':(c.budget||{}).model_call_attempts,'format_retries':(c.budget||{}).format_retries,
      'expert_calls':(c.budget||{}).expert_calls,'model_turn_limit':(c.budget||{}).model_turn_limit,'expert_limit':(c.budget||{}).domain_expert_limit,
      'budget_exhausted':(c.budget||{}).budget_exhausted_flag,'halting_reason':(c.budget||{}).halting_reason,
      'final_exec':JSON.stringify((c.budget||{}).final_execution_context||{}),
      'permissions':JSON.stringify((c.budget||{}).permissions_timeline||[]).slice(0,900)})+'</div>'+'<div class="box links"><h3>原始记录/分析链接</h3>'+
      '<a href="'+esc(c.source.case_file?('../'+c.source.case_file):c.case_json_rel)+'" target="_blank">case JSON</a>'+
      '<a href="'+esc(c.case_md_rel)+'" target="_blank">case MD</a>'+
      '<a href="'+esc(c.source.record_file_href||'')+'" target="_blank">records.json</a>'+
      '<a href="'+esc(c.source.trace_file_href||'')+'" target="_blank">trace JSON</a>'+
      '<a href="../failure17_summary.csv" target="_blank">failure17_summary.csv</a>'+
      '<a href="../failure17_summary.json" target="_blank">failure17_summary.json</a>'+
      '<a href="../evidence_citation_audit.csv" target="_blank">evidence_citation_audit.csv</a></div>';
    var right='<div class="box"><h3>主归因/修复/人工复核</h3>'+kv({
      'primary':c.primary_category+' '+c.primary_name,'secondary':(c.secondary_categories||[]).join(', '),
      'false_reject':f.false_reject_confirmed,'true_model_error_in_rejected':f.true_model_error_in_rejected_output,
      'protocol_or_budget':f.protocol_or_budget_issue,'manual_review_needed':f.manual_review_needed,
      'recoverability':f.recoverability,'must_fix_before_freeze':f.must_fix_before_freeze,
      'raw_wrong_note':f.raw_wrong_note,'recommended_fix':(c.classification||{}).recommended_fix,
      'direct_failure_cause':(c.classification||{}).direct_failure_cause,
      'affects_A1_B0':(c.classification||{}).affects_A1_B0})+
      '<h3>控制器/模型直答</h3>'+kv({
        'initial_model_error':(c.classification||{}).initial_model_error,
        'controller_correctly_detected':(c.classification||{}).controller_correctly_detected,
        'worth_blocking':(c.classification||{}).worth_blocking,
        'feedback_accurate_actionable':(c.classification||{}).feedback_accurate_actionable,
        'model_had_repair_opportunity':(c.classification||{}).model_had_repair_opportunity})+'</div>'+
      '<div class="box"><h3>raw / formal / 报告</h3>'+kv({
      'truth':c.truth.overall+' / '+c.truth.local,'raw':c.raw.overall+' / '+c.raw.local,
      'raw correct':c.raw.overall_correct+' / '+c.raw.local_correct,
      'formal':c.formal.overall+' / '+c.formal.local,'accepted':c.formal.accepted,
      'failure_reason':(c.final_status||{}).failure_reason,'failure_category':(c.final_status||{}).failure_category,
      'correction_attempted':(c.final_status||{}).correction_attempted,'correction_adopted':(c.final_status||{}).correction_adopted,
      'budget_exhausted':(c.final_status||{}).budget_exhausted,'synthesis_status':(c.final_status||{}).synthesis_status,
      'report_check':JSON.stringify(c.report_check||{})})+
      '<div class="meta">report</div>'+jsonPre(c.report||'')+'<div class="meta">reasoning</div>'+jsonPre(c.reasoning||'')+
      (c.synthesis?'<div class="meta">synthesis</div>'+jsonPre(c.synthesis):'')+'</div>'+
      '<div class="box"><h3>校验命中 / 规则 / 反馈</h3>'+kv({
      'failure_codes':(c.failure_codes||[]).join('; '),'first_codes':(c.first_codes||[]).join('; '),
      'objective_latest':(c.failure_detail||{}).objective_latest,'evidence_check_status':(c.failure_detail||{}).evidence_check_status,
      'correction_incomplete':(c.failure_detail||{}).correction_incomplete,
      'rule_locations':JSON.stringify((c.failure_detail||{}).rule_locations||[])})+
      '<div class="meta">final_issues</div>'+jsonPre((c.failure_detail||{}).final_issues||[])+
      '<div class="meta">evidence_check findings</div>'+jsonPre((c.failure_detail||{}).evidence_check_findings||[])+
      '<div class="meta">after correction</div>'+jsonPre((c.failure_detail||{}).evidence_check_after_correction||[])+
      '<div class="meta">verdict_validation_checks</div>'+jsonPre((c.failure_detail||{}).verdict_validation_checks||[])+'</div>'+
      '<div class="box"><h3>模型调用与纠正</h3>'+jsonPre((c.model_calls||[]).map(function(m){return {index:m.index,turn:m.turn,attempt:m.attempt,valid:m.valid,format_error_code:m.format_error_code,protocol_mode:m.protocol_mode,repair_type:m.repair_type,raw_chars:m.raw_chars,input_tokens:m.input_tokens,generated_tokens:m.generated_tokens,truncated:m.truncated,output_excerpt:m.output_excerpt||m.raw_output};}))+'</div>'+
      '<div class="box"><h3>会话/反馈节选（完整见trace）</h3>'+'<div class="timeline">'+(c.conversation||[]).map(function(m){return '<div class="ev '+(m.from==='gpt'?'verdict':'')+'"><b>#'+esc(m.index)+' '+esc(m.from)+' '+esc(m.kind||'')+'</b> '+esc((m.text||m.text_excerpt||'').slice(0,1800))+'</div>';}).join('')+'</div></div>';
    return '<details class="case" data-id="'+esc(c.failure_id)+'">'+head+'<div class="body"><div>'+left+'</div><div>'+right+'</div></div></details>';
  }
  var list=$('list');
  D.cases.forEach(function(c){list.insertAdjacentHTML('beforeend', caseHtml(c));});
  function apply(){
    var arm=$('f_arm').value,cat=$('f_cat').value,fr=$('f_fr').value,rawc=$('f_rawc').value,man=$('f_man').value,ds=$('f_ds').value,tme=$('f_tme').value,pim=$('f_pim').value,q=$('f_q').value.trim().toLowerCase();
    var n=0;
    Array.prototype.forEach.call(document.querySelectorAll('details.case'),function(el){
      var c=D.cases.filter(function(x){return x.failure_id===el.getAttribute('data-id');})[0];
      var ok=true;
      if(arm && c.arm!==arm)ok=false;
      if(cat && c.primary_category!==cat)ok=false;
      if(fr && String(!!(c.flags||{}).false_reject_confirmed)!==(fr==='yes'?'true':'false'))ok=false;
      if(rawc && String(!!(c.raw||{}).overall_correct)!==(rawc==='yes'?'true':'false'))ok=false;
      if(man && String(!!(c.flags||{}).manual_review_needed)!==(man==='yes'?'true':'false'))ok=false;
      if(ds && c.dataset!==ds)ok=false;
      if(tme && String(!!(c.flags||{}).true_model_error_in_rejected_output)!==(tme==='yes'?'true':'false'))ok=false;
      if(pim && String(!!((c.tools||{}).pim_called))!==(pim==='yes'?'true':'false'))ok=false;
      if(q && JSON.stringify(c).toLowerCase().indexOf(q)<0)ok=false;
      el.style.display=ok?'':'none'; if(ok)n++;
    });
    $('shown').textContent='显示 '+n+'/'+D.cases.length;
    $('empty').style.display=n?'none':'block';
  }
  ['f_arm','f_cat','f_fr','f_rawc','f_man','f_ds','f_tme','f_pim'].forEach(function(id){$(id).addEventListener('change',apply);});
  $('f_q').addEventListener('input',apply);
  window.__WB_APPLY__=apply; window.__WB_CASES__=D.cases;
  apply();
})();
</script>
</body>
</html>
'''

if __name__ == "__main__":
    build()
