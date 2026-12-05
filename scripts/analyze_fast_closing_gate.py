#!/usr/bin/env python3
"""Compare main, 3c5d3fa9, and the closing-gate arm on the 12-image set."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _calls(row):
    out=[]
    for t in row.get("executed_order") or []:
        out.append({"probe_dino_expert":"probe","trufor_expert":"trufor",
                    "pim_expert":"pim"}.get(t,t))
    return out


def _parse(path):
    rows={}
    for r in _load(path):
        calls=_calls(r)
        rows[r["sample_id"]]={
            "verdict":r.get("verdict"),"report":r.get("report"),
            "calls":calls,"first":calls[0] if calls else None,
            "expert_calls":r.get("expert_calls"),"elapsed":r.get("elapsed_s"),
            "correct":r.get("correct"),"one_call":r.get("one_call_correct"),
            "trace_path":r.get("trace_path"),
        }
    return rows


def _metrics(rows, side):
    edited=[r for r in rows if r["edited"]]
    real=[r for r in rows if not r["edited"] and r["ground_truth"]=="Real"]
    return {
        "correct":sum(r[side]["correct"] for r in rows),
        "edited_fake":sum(r[side]["verdict"]=="Fake" for r in edited),
        "edited_n":len(edited),
        "real_fp":sum(r[side]["verdict"]=="Fake" for r in real),
        "real_n":len(real),
        "abstain":sum(r[side]["verdict"]=="Uncertain" for r in rows),
        "one_call":sum(r[side]["one_call"] for r in rows),
        "calls_mean":round(sum(r[side]["expert_calls"] or 0 for r in rows)/len(rows),2),
        "time_mean":round(sum(r[side]["elapsed"] or 0 for r in rows)/len(rows),2),
        "time_total":round(sum(r[side]["elapsed"] or 0 for r in rows),1),
        "first":dict(Counter(r[side]["first"] for r in rows)),
        "tools":dict(Counter(t for r in rows for t in r[side]["calls"])),
    }


def _gate_checks(trace_path):
    trace=_load(Path(trace_path))
    return (trace.get("metadata") or {}).get("fast_closing_checks") or []


def _gate_summary(checks):
    if not checks:
        return "无（首轮直接调用）"
    parts=[]
    for c in checks:
        decision=c.get("closing") or "缺"
        action="call:"+",".join(c.get("calls") or []) if c.get("calls") else (
            "verdict:"+str(c.get("verdict")))
        parts.append(f"{decision}/{action}/{c.get('status')}")
    return "；".join(parts)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--samples",type=Path,required=True)
    ap.add_argument("--main-records",type=Path,required=True)
    ap.add_argument("--prev-records",type=Path,required=True)
    ap.add_argument("--gate-records",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    samples=_load(a.samples)["samples"]
    mr,pr,gr=_parse(a.main_records),_parse(a.prev_records),_parse(a.gate_records)
    rows=[]
    for s in samples:
        sid=s["sample_id"]
        rows.append({**s,"main":mr[sid],"prev":pr[sid],"gate":gr[sid],
                     "gate_checks":_gate_checks(gr[sid]["trace_path"])})
    m,p,g=_metrics(rows,"main"),_metrics(rows,"prev"),_metrics(rows,"gate")
    out=a.out; out.mkdir(parents=True,exist_ok=True)
    (out/"per_image.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=[
        "# 快判结案门 A/B（main / 3c5d3fa9 / closing gate）","",
        "## 配置","",
        "- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；"
        "Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。",
        "- main：`d6fea6d2`；上一版：`3c5d3fa9`；门控版：`closing_gate`（未提交代码）。","",
        "## 总览","",
        "| 指标 | main | 3c5d3fa9 | gate |","|---|---|---|---|",
        f"| 总体正确 | {m['correct']}/12 | {p['correct']}/12 | {g['correct']}/12 |",
        f"| 编辑图判 Fake | {m['edited_fake']}/6 | {p['edited_fake']}/6 | {g['edited_fake']}/6 |",
        f"| 未编辑真实图误报 Fake | {m['real_fp']}/3 | {p['real_fp']}/3 | {g['real_fp']}/3 |",
        f"| 弃权 | {m['abstain']}/12 | {p['abstain']}/12 | {g['abstain']}/12 |",
        f"| 一次调用判对 | {m['one_call']}/12 | {p['one_call']}/12 | {g['one_call']}/12 |",
        f"| 平均专家调用 | {m['calls_mean']} | {p['calls_mean']} | {g['calls_mean']} |",
        f"| 平均耗时 s | {m['time_mean']} | {p['time_mean']} | {g['time_mean']} |",
        f"| 总耗时 s | {m['time_total']} | {p['time_total']} | {g['time_total']} |",
        f"| 首调 probe/pim | {m['first'].get('probe',0)}/{m['first'].get('pim',0)} | "
        f"{p['first'].get('probe',0)}/{p['first'].get('pim',0)} | {g['first'].get('probe',0)}/{g['first'].get('pim',0)} |",
        f"| probe/trufor/pim 调用 | {m['tools'].get('probe',0)}/{m['tools'].get('trufor',0)}/{m['tools'].get('pim',0)} | "
        f"{p['tools'].get('probe',0)}/{p['tools'].get('trufor',0)}/{p['tools'].get('pim',0)} | "
        f"{g['tools'].get('probe',0)}/{g['tools'].get('trufor',0)}/{g['tools'].get('pim',0)} |",
        "","## 逐图","",
        "| 样本 | 真值 | main | 3c5d3fa9 | gate | gate 逐轮结案判断 |","|---|---|---|---|---|---|",
    ]
    for r in rows:
        def f(side):
            x=r[side]; return f"{x['verdict']} ({'→'.join(x['calls']) or '无'}, {x['elapsed']}s)"
        lines.append(f"| {r['sample_id']} | {r['ground_truth']} | {f('main')} | {f('prev')} | {f('gate')} | {_gate_summary(r['gate_checks'])} |")
    lines+=["","## 重点","",
            "- Midjourney 165：gate 为 probe 单调用 Fake，一次调用判对。",
            "- COL `canonxt_sub_12`：gate 仍 PIM 单调用 Fake；首轮 PIM 返回后连续 3 次缺少 closing 块，最终 Fake 由纠正/强制路径采纳，非一次格式通过。",
            "- COL `canonxt_sub_09`：gate 首调 probe，未调用 PIM/TruFor；PIM 证据不足后补调 TruFor 的目标未发生。",
            "- AS 52926：gate 为 probe 单调用 Real，不再误报；其他两张未编辑真实图也未调局部。",
            "- 四张 PROBE-only Real 编辑漏检均未挽回，gate 统一接受“是”+Real。",""]
    (out/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps({"schema":"fast_closing_gate/1","cases":len(rows),
                      "main":m,"prev":p,"gate":g,"output":str(out)},ensure_ascii=False,indent=2))

if __name__=="__main__":
    raise SystemExit(main())
