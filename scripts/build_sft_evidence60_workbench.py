#!/usr/bin/env python3
"""Build the §14.126 static review workbench and local image assets.

The page is self-contained HTML + relative JPEG assets.  It embeds the review
payload rather than fetching JSON, so it opens correctly from a local checkout
without a server.  Ground truth and masks are in a separate review-only block;
the model-visible conversation is shown exactly as delivered.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "sft_data/sft_evidence60_20261212"
CALL_RE = re.compile(r"<call_(probe|trufor|pim)>\s*(?:\[[^\]]*\])?\s*</call_\1>")
VERDICT_RE = re.compile(r"<verdict>(.*?)</verdict>", re.S)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_image(src: Path, dest: Path, max_side=920, quality=88):
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return False
    im.thumbnail((max_side, max_side))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=quality, optimize=True)
    return True


def draw_bbox_overlay(src: Path, dest: Path, bbox, label: str):
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return False
    width, height = im.size
    if bbox:
        y0, x0, y1, x1 = [float(v) for v in bbox]
        # normalized [0,1000]
        left = x0 / 1000 * width
        top = y0 / 1000 * height
        right = x1 / 1000 * width
        bottom = y1 / 1000 * height
        draw = ImageDraw.Draw(im)
        line = max(2, int(round(min(width, height) / 250)))
        draw.rectangle([left, top, right, bottom], outline=(220, 30, 30),
                       width=line)
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            max(12, int(min(width, height) / 32)))
        draw.rectangle([left, max(0, top - 20), left + max(110, len(label) * 7),
                        top], fill=(220, 30, 30))
        draw.text((left + 4, max(0, top - 19)), label, fill="white", font=font)
    im.thumbnail((920, 920))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=88, optimize=True)
    return True


def draw_mask_overlay(src: Path, mask_path: Path, dest: Path):
    try:
        im = Image.open(src).convert("RGB")
        mask = Image.open(mask_path).convert("L").resize(im.size)
    except Exception:
        return False
    red = Image.new("RGB", im.size, (220, 30, 30))
    im = Image.composite(red, im, mask.point(lambda p: 90 if p > 0 else 0))
    im.thumbnail((920, 920))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=86, optimize=True)
    return True


def evidence_images(row, asset_dir: Path, out: Path, _unused: dict):
    sid = row["sample_id"]
    artifacts = row.get("artifacts") or {}
    mapping = {
        "trufor_original_crop": "trufor_crop",
        "trufor_anomaly_map": "trufor_anomaly",
        "trufor_confidence_map": "trufor_confidence",
        "pim_original_crop": "pim_crop",
        "pim_anomaly_map": "pim_map",
    }
    paths = {}
    for source_key, output_key in mapping.items():
        source = artifacts.get(source_key)
        if not source:
            continue
        target = asset_dir / f"{sid}_{output_key}.jpg"
        if save_image(ROOT / source, target):
            paths[output_key] = str(target.relative_to(out))
    return paths


def compact_candidates(token):
    out = []
    for item in (token.get("candidate_regions") or [])[:3]:
        per_source = item.get("per_source") or {}
        sources = item.get("sources") or []
        per = {}
        for source in sources:
            data = per_source.get(source) or {}
            per[source] = {
                "bbox": data.get("bbox_normalized_1000") or item.get(
                    "bbox_normalized_1000"),
                "mean_response": data.get("mean_response", item.get("mean_response")),
                "reliability": data.get("reliability", item.get("reliability")),
                "area_fraction": data.get("area_fraction", item.get("area_fraction")),
            }
        out.append({
            "candidate_id": item.get("candidate_id"),
            "bbox": item.get("bbox_normalized_1000"),
            "sources": sources,
            "mean_response": item.get("mean_response"),
            "reliability": item.get("reliability"),
            "area_fraction": item.get("area_fraction"),
            "per_source": per,
        })
    return out


def build_sample(row, record, plan, trace, dry):
    sid = row["sample_id"]
    assistant = [t for t in trace.get("conversations") or []
                 if t.get("from") == "gpt"]
    rounds = []
    call_i = 0
    for index, turn in enumerate(assistant):
        text = turn.get("value") or ""
        calls = CALL_RE.findall(text)
        if calls:
            rounds.append({
                "index": index,
                "kind": "tool_call",
                "tool": calls[0],
                "text": text,
            })
            call_i += 1
        elif VERDICT_RE.search(text):
            rounds.append({
                "index": index,
                "kind": "final_verdict",
                "tool": None,
                "text": text,
            })
        else:
            rounds.append({
                "index": index,
                "kind": "other",
                "tool": None,
                "text": text,
            })
    tokens = record.get("evidence") or []
    for i, loop in enumerate(rounds):
        if loop["kind"] == "tool_call" and i < len(tokens):
            token = tokens[i]
            loop["evidence_id"] = token.get("evidence_id")
            loop["score"] = (token.get("score") or {}).get("value")
            loop["band"] = ((token.get("score") or {}).get("raw_band") or {}).get("label")
            loop["map_stats"] = token.get("map_stats")
            loop["candidates"] = compact_candidates(token)
    final = record.get("verdict")
    focus = []
    primary = plan.get("primary_capability")
    if primary == "A":
        focus.append("专家证据是否被正确解读；不得因为肉眼没有明显编辑就虚构或反向编造视觉异常。")
    elif primary == "B":
        focus.append("需要复核时是否真的输出了调用标签并由控制器执行；复核后是否说明新证据如何改变判断。")
    else:
        focus.append("总体/局部标签与证据是否一致；局部 Tampered 时总体必须 Fake；不得静默改判。")
    if any(tag.startswith("A5") for tag in plan.get("capabilities") or []):
        focus.append("PIM 只有热图和候选，没有图级分数与可靠性图；检查是否把 PIM 当成图级分数或补造可靠性。")
    if any(tag.startswith("A6") for tag in plan.get("capabilities") or []):
        focus.append("自然纹理/反射/边缘/压缩误响应：排除理由必须指向同一热区的具体结构。")
    if final != record.get("ground_truth"):
        focus.append("该样本最终标签与真值不一致：确认这是有意保留的 Uncertain/错误案例还是需排除。")
    return {
        "sample_id": sid,
        "dataset": row["dataset"],
        "group": row["group"],
        "source_id": row["source_id"],
        "provenance": plan.get("provenance") or {},
        "primary": primary,
        "capabilities": plan.get("capabilities") or [],
        "ground_truth": record["ground_truth"],
        "task_truth": record.get("task_truth"),
        "target": record.get("target"),
        "final_verdict": record.get("verdict"),
        "final_local": record.get("local_manipulation"),
        "certainty": record.get("certainty"),
        "first_tool": record.get("first_tool"),
        "call_order": record.get("call_order") or [],
        "expert_calls": record.get("expert_calls"),
        "model_turns": record.get("model_turns"),
        "elapsed_s": record.get("elapsed_s"),
        "scene": plan.get("observation"),
        "first_suspicion": plan.get("first_suspicion"),
        "first_reason": plan.get("first_reason"),
        "region_content": plan.get("region_content"),
        "visual_note": plan.get("visual_note"),
        "rounds": rounds,
        "report": record.get("report"),
        "synthesis": record.get("synthesis"),
        "suspicious_regions": record.get("suspicious_regions") or [],
        "evidence_ids": record.get("evidence_ids") or [],
        "last_check_checks": record.get("last_check_checks") or [],
        "verdict_validation": record.get("verdict_validation"),
        "dry_run": {
            "input_tokens": dry.get("input_tokens") if dry else None,
            "image_count": dry.get("image_count") if dry else None,
            "supervised_tokens": dry.get("supervised_tokens") if dry else None,
            "supervised_turns": dry.get("supervised_turns") if dry else None,
        },
        "assistant_source": record.get("assistant_source"),
        "raw_model_output": record.get("raw_model_output"),
        "raw_model_note": record.get("raw_model_note"),
        "review_focus": focus,
        "remaining_uncertainty": plan.get("remaining_uncertainty"),
        "trace_path": record.get("trace_path"),
        "mask_path": record.get("mask_path"),
        "images": {},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=BASE / "review")
    args = parser.parse_args()
    out = args.out.resolve()
    assets = out / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    (assets / "original").mkdir(parents=True)
    (assets / "overlay").mkdir()
    (assets / "mask").mkdir()
    (assets / "evidence").mkdir()

    selected = {row["sample_id"]: row for row in load(BASE / "selected.json")["samples"]}
    records = {row["sample_id"]: row for row in load(BASE / "trajectories/records.json")}
    plans = {row["sample_id"]: row for row in load(BASE / "plans.json")["samples"]}
    dry = load(BASE / "trajectories/dry_run.json")
    dry_by = {row["sample_id"]: row for row in dry["samples"]}
    samples = []
    for sid, row in selected.items():
        if sid not in records or sid not in plans:
            raise SystemExit(f"missing record/plan for {sid}")
        trace = load(ROOT / records[sid]["trace_path"])
        sample = build_sample(row, records[sid], plans[sid], trace,
                              dry_by.get(sid))
        # Compress the original and draw review overlays.  The overlay is
        # review-only and never enters any model input.
        original = ROOT / row["path"]
        original_out = assets / "original" / f"{sid}.jpg"
        if not save_image(original, original_out):
            raise SystemExit(f"cannot read original {original}")
        sample["images"]["original"] = str(
            original_out.relative_to(out)).replace("\\", "/")
        target_bbox = None
        label = "target region"
        if sample["suspicious_regions"]:
            target_bbox = sample["suspicious_regions"][0].get("bbox")
        elif row.get("top_candidate"):
            target_bbox = row["top_candidate"].get("bbox_normalized_1000")
            label = "top candidate (not a label)"
        if target_bbox:
            overlay = assets / "overlay" / f"{sid}.jpg"
            draw_bbox_overlay(original, overlay, target_bbox, label)
            sample["images"]["overlay"] = str(
                overlay.relative_to(out)).replace("\\", "/")
        if row.get("mask_path"):
            mask_out = assets / "mask" / f"{sid}.jpg"
            if draw_mask_overlay(original, ROOT / row["mask_path"], mask_out):
                sample["images"]["mask"] = str(
                    mask_out.relative_to(out)).replace("\\", "/")
        ev_images = evidence_images(row, assets / "evidence", out, {})
        sample["all_evidence_images"] = ev_images
        sample["images"]["trufor_crop"] = ev_images.get("trufor_crop")
        sample["images"]["trufor_anomaly"] = ev_images.get("trufor_anomaly")
        sample["images"]["trufor_confidence"] = ev_images.get("trufor_confidence")
        sample["images"]["pim_crop"] = ev_images.get("pim_crop")
        sample["images"]["pim_map"] = ev_images.get("pim_map")
        samples.append(sample)

    samples.sort(key=lambda item: (item["dataset"], item["sample_id"]))
    summary = {
        "n": len(samples),
        "datasets": dict(Counter(s["dataset"] for s in samples)),
        "primary": dict(Counter(s["primary"] for s in samples)),
        "first_tool": dict(Counter(s["first_tool"] for s in samples)),
        "calls": dict(Counter(len(s["call_order"]) for s in samples)),
        "final": dict(Counter(s["final_verdict"] for s in samples)),
        "local": dict(Counter(s["final_local"] for s in samples)),
        "provenance": dict(Counter(
            (s["provenance"].get("reuse_status") or "unknown") for s in samples)),
    }
    payload = {
        "schema": "sft_evidence60_review/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "samples": samples,
    }
    (out / "samples.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    embedded = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>§14.126 SFT 证据采纳 / 复核 / 结案审核</title>
<style>
:root{{color-scheme:light dark;--line:#8884;--bg:#8881;--card:#fff;--ink:#17202a;--muted:#65717c;--accent:#1f6f8b}}
@media(prefers-color-scheme:dark){{:root{{--card:#151a20;--ink:#e7edf3;--muted:#a7b3bd;}}}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans CJK SC",sans-serif}}
header{{background:linear-gradient(135deg,#0f3444,#1f6f8b);color:#fff;padding:24px 30px 18px}} header h1{{margin:0 0 4px;font-size:24px}} header p{{margin:3px 0;color:#d7e8ef;font-size:13.5px}}
main{{max-width:1480px;margin:0 auto;padding:18px 22px 70px}}
.summary{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:14px 0 10px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}} .kpi b{{display:block;font-size:20px}} .kpi span{{color:var(--muted);font-size:12.5px}}
.filters{{position:sticky;top:0;z-index:15;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:14px 0}}
.filters .row{{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}} select,input,textarea{{font:inherit;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:7px;padding:5px 7px}} button{{font:inherit;border:1px solid var(--line);border-radius:7px;padding:5px 10px;background:var(--card);color:var(--ink);cursor:pointer}} button.primary{{background:#1f6f8b;color:#fff;border-color:#1f6f8b}} button.ok{{background:#1e8449;color:#fff}} button.warn{{background:#b9770e;color:#fff}} button.bad{{background:#a93226;color:#fff}}
.bar{{height:9px;background:#8883;border-radius:7px;overflow:hidden;min-width:180px}} .bar>span{{display:block;height:100%;background:#1e8449;width:0}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:14px 0;box-shadow:0 1px 3px #0001}} .card.hidden{{display:none}}
.cardhead{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}} .cardhead h2{{margin:0;font-size:18px}} .sub{{color:var(--muted);font-size:13px;margin:4px 0 10px}}
.badge{{display:inline-block;border-radius:999px;padding:2px 8px;font-size:12px;font-weight:650;margin:0 4px 3px 0;background:#8883}} .badge.good{{background:#1e8449;color:#fff}} .badge.bad{{background:#a93226;color:#fff}} .badge.warn{{background:#b9770e;color:#fff}} .badge.info{{background:#1f6f8b;color:#fff}} .badge.muted{{background:#8883;color:var(--ink)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:10px;margin:10px 0}} figure{{margin:0;background:#8881;border:1px solid var(--line);border-radius:8px;padding:6px}} figure img{{width:100%;max-height:330px;object-fit:contain;display:block;border-radius:4px;background:#fff}} figcaption{{font-size:11.5px;color:var(--muted);text-align:center;margin-top:4px}}
.cols{{display:grid;grid-template-columns:1.05fr 1fr;gap:14px}} @media(max-width:900px){{.cols{{grid-template-columns:1fr}}}}
.block{{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0;background:color-mix(in srgb,var(--card) 92%,var(--bg))}} .block h3{{margin:0 0 6px;font-size:14px;color:var(--accent)}}
pre{{white-space:pre-wrap;word-break:break-word;background:#8881;border-radius:6px;padding:9px;max-height:360px;overflow:auto;font-size:12.5px;line-height:1.5}}
.turn{{border-left:3px solid #8884;padding:2px 10px;margin:7px 0}} .turn.gpt{{border-color:#1f6f8b}} .turn.user{{border-color:#b9770e}} .turnhead{{font-size:12px;color:var(--muted);margin-bottom:3px}}
.kv{{display:grid;grid-template-columns:115px 1fr;gap:2px 8px;font-size:13px;margin:4px 0}} .kv span{{color:var(--muted)}} code{{font-size:12px;word-break:break-all}}
.truth{{border-left:4px solid #a93226;background:#a9322610}} .visible{{border-left:4px solid #1f6f8b}} .focus{{border-left:4px solid #b9770e;background:#b9770e10}}
.reviewbox{{display:grid;grid-template-columns:135px 1fr;gap:8px;margin-top:10px}} .reviewbox textarea{{min-height:56px;width:100%}}
.actions{{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}}
.muted{{color:var(--muted)}} .tiny{{font-size:12px}} .statusline{{font-size:12.5px;color:var(--muted)}}
details summary{{cursor:pointer;color:var(--accent);font-size:13px}} table{{border-collapse:collapse;width:100%;font-size:12.5px;margin:5px 0}} th,td{{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}} th{{color:var(--muted);font-weight:600}}
</style></head><body>
<header><h1>§14.126 SFT 训练候选审核工作台</h1>
<p>证据采纳 · 主动复核 · 正确结案 | 60 条真实专家/教师轨迹 | 未训练、非正式评测</p>
<p>工具：PROBE / TruFor / PIM · §14.115 系统提示 · FIRST LOOK off · LAST CHECK on · 上下文外扩 0</p></header>
<main>
<div class="summary">
<div class="kpi"><span>候选轨迹</span><b id="k-n">—</b></div>
<div class="kpi"><span>独立源图</span><b id="k-sources">—</b></div>
<div class="kpi"><span>数据集</span><b id="k-datasets">—</b></div>
<div class="kpi"><span>主要能力 A/B/C</span><b id="k-primary">—</b></div>
<div class="kpi"><span>最终标签 Fake/Real/U</span><b id="k-final">—</b></div>
<div class="kpi"><span>局部标签 T/N/U</span><b id="k-local">—</b></div>
</div>
<div class="filters"><div class="row">
<label>能力 <select id="f-primary"><option value="">全部</option><option>A</option><option>B</option><option>C</option></select></label>
<label>数据集 <select id="f-dataset"><option value="">全部</option></select></label>
<label>首调 <select id="f-first"><option value="">全部</option><option>probe</option><option>trufor</option><option>pim</option></select></label>
<label>复核 <select id="f-review"><option value="">全部</option><option value="yes">有第二位专家</option><option value="no">单专家</option></select></label>
<label>最终 <select id="f-final"><option value="">全部</option><option>Fake</option><option>Real</option><option>Uncertain</option></select></label>
<label>局部 <select id="f-local"><option value="">全部</option><option>Tampered</option><option>Not tampered</option><option>Uncertain</option></select></label>
<label>审核 <select id="f-status"><option value="">全部</option><option value="pending">待审核</option><option value="pass">通过</option><option value="revise">需修改</option><option value="exclude">排除</option><option value="modified">已修改</option></select></label>
<label>搜索 <input id="f-search" placeholder="sample id / source" size="18"></label>
<span class="statusline" id="progress-text"></span><div class="bar"><span id="progress"></span></div>
<button id="btn-export" class="primary">导出审核 JSON</button>
<label class="tiny">导入 <input id="import-file" type="file" accept="application/json"></label>
</div></div>
<div id="cards"></div>
</main>
<script>
const DATA = {embedded};
const KEY = "sft_evidence60_review_v1";
const $ = (s, r=document) => r.querySelector(s);
const $$ = (s, r=document) => Array.from(r.querySelectorAll(s));
function esc(v) {{ return String(v ?? "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}}[c])); }}
function loadDraft() {{ try {{ return JSON.parse(localStorage.getItem(KEY) || "{{}}"); }} catch(e) {{ return {{}}; }} }}
function saveDraft(d) {{ try {{ localStorage.setItem(KEY, JSON.stringify(d)); }} catch(e) {{ console.warn("localStorage unavailable; export JSON to keep decisions", e); }} }}
function statusOf(id) {{ return (loadDraft()[id] || {{status:"pending", note:""}}); }}
function badge(v) {{ return `<span class="badge ${{v==="Tampered"||v==="Fake"?"bad":v==="Real"||v==="Not tampered"?"good":v==="Uncertain"?"warn":"muted"}}">${{esc(v)}}</span>`; }}
function img(path, cap, missing="未提供") {{
  if (!path) return `<figure><figcaption>${{esc(cap)}}（${{esc(missing)}}）</figcaption></figure>`;
  return `<figure><a href="${{esc(path)}}" target="_blank"><img loading="lazy" src="${{esc(path)}}" alt="${{esc(cap)}}"></a><figcaption>${{esc(cap)}}</figcaption></figure>`;
}}
function candidatesTable(cands) {{
  if (!cands || !cands.length) return '<p class="muted tiny">没有候选区域。</p>';
  return '<table><tr><th>候选</th><th>来源</th><th>bbox</th><th>响应</th><th>同区可靠性</th><th>面积</th></tr>' +
    cands.map(c => `<tr><td>${{esc(c.candidate_id)}}</td><td>${{esc((c.sources||[]).join("/"))}}</td><td><code>${{esc(JSON.stringify(c.bbox))}}</code></td><td>${{c.mean_response == null ? "—" : Number(c.mean_response).toFixed(4)}}</td><td>${{c.reliability == null ? "—" : Number(c.reliability).toFixed(4)}}</td><td>${{c.area_fraction == null ? "—" : (Number(c.area_fraction)*100).toFixed(1)+"%"}}</td></tr>`).join('') + '</table>';
}}
function roundHtml(r) {{
  const tool = r.tool ? `<span class="badge info">${{esc(r.tool)}}</span>` : (r.kind === "final_verdict" ? '<span class="badge good">最终结案</span>' : '<span class="badge muted">其他</span>');
  let extra = "";
  if (r.kind === "tool_call") {{
    const score = (r.score == null) ? "—（PIM 无图级分数）" : Number(r.score).toFixed(4) + (r.band ? "（" + r.band + "）" : "");
    extra += `<p class="tiny muted">evidence_id=${{esc(r.evidence_id || "—")}} · 原始分数=${{esc(score)}} · 本轮工具返回不参与 loss</p>`;
  }}
  if (r.kind === "tool_call" && r.candidates) extra += `<details><summary>本轮候选/统计</summary>${{candidatesTable(r.candidates)}}</details>`;
  if (r.map_stats) extra += `<p class="tiny muted">map: peak=${{Number(r.map_stats.anomaly_peak||0).toFixed(4)}} · high=${{(Number(r.map_stats.high_response_fraction||0)*100).toFixed(2)}}% · conf_mean=${{r.map_stats.confidence_mean == null ? "—" : Number(r.map_stats.confidence_mean).toFixed(3)}}</p>`;
  return `<div class="turn gpt"><div class="turnhead">assistant · ${{tool}} · 参与监督</div><pre>${{esc(r.text)}}</pre>${{extra}}</div>`;
}}
function truthHtml(s) {{
  return `<div class="block truth"><h3>审核用真值（模型未收到）</h3>
  <div class="kv"><span>真值</span><b>${{badge(s.ground_truth)}}</b></div>
  <div class="kv"><span>任务真值</span><code>${{esc(JSON.stringify(s.task_truth))}}</code></div>
  <div class="kv"><span>拟训练</span><b>${{badge(s.target?.verdict)}} / ${{badge(s.target?.local_manipulation)}}</b></div>
  <div class="kv"><span>mask</span><code>${{esc(s.mask_path || "无（真实图）")}}</code></div>
  ${{img(s.images.mask, "真值 mask 红色叠加（仅审核）", "无 mask")}}</div>`;
}}
function cardHtml(s) {{
  const prov = s.provenance?.reuse_status === "old_candidate_reuse" ? "旧候选复用（监督文本重写）" : "本轮新增";
  const imgs = [];
  imgs.push(img(s.images.original, "原始待检图"));
  if (s.images.overlay) imgs.push(img(s.images.overlay, "目标/候选 bbox 叠加（审核辅助）"));
  if (s.call_order.includes("trufor")) {{
    imgs.push(img(s.images.trufor_crop, "TruFor 同区裁剪"));
    imgs.push(img(s.images.trufor_anomaly, "TruFor 异常图"));
    imgs.push(img(s.images.trufor_confidence, "TruFor 可靠性图"));
  }}
  if (s.call_order.includes("pim")) {{
    imgs.push(img(s.images.pim_crop, "PIM 同区裁剪"));
    imgs.push(img(s.images.pim_map, "PIM 异常热图（无可靠性图）"));
  }}
  const status = statusOf(s.sample_id);
  return `<section class="card" data-id="${{esc(s.sample_id)}}" data-primary="${{esc(s.primary)}}" data-dataset="${{esc(s.dataset)}}" data-first="${{esc(s.first_tool)}}" data-review="${{s.call_order.length>=2?"yes":"no"}}" data-final="${{esc(s.final_verdict)}}" data-local="${{esc(s.final_local)}}" data-status="${{esc(status.status)}}">
  <div class="cardhead"><div><h2>${{esc(s.sample_id)}}</h2>
    <div class="sub">${{esc(s.dataset)}} · ${{esc(s.group)}} · ${{esc(s.source_id)}} · 主要能力 ${{esc(s.primary)}} · ${{esc((s.capabilities||[]).join(", "))}}</div>
    <div>${{badge(s.final_verdict)}} ${{badge(s.final_local)}} <span class="badge info">${{esc((s.call_order||[]).join(" → "))}}</span> <span class="badge muted">${{esc(prov)}}</span> <span class="badge muted" data-status-badge>待审核</span></div>
  </div><div class="tiny muted">${{s.expert_calls}} 次专家调用 · ${{s.model_turns}} 个模型轮 · ${{s.elapsed_s}} s<br>监督：${{s.dry_run?.supervised_tokens ?? "—"}} tokens / 输入 ${{s.dry_run?.input_tokens ?? "—"}} · 图片 ${{s.dry_run?.image_count ?? "—"}}</div></div>
  <div class="cols"><div>
    <div class="block visible"><h3>首轮观察与首调</h3><p><b>画面：</b>${{esc(s.scene)}}</p><p><b>可见疑点：</b>${{esc(s.first_suspicion)}}</p><p><b>首调理由：</b>${{esc(s.first_reason)}}</p><p class="tiny muted">监督：首轮工具选择实际执行；工具返回与状态反馈不属于 loss。</p></div>
    <div class="block"><h3>多轮决策与真实证据</h3>${{(s.rounds||[]).map(roundHtml).join("")}}</div>
    <div class="block"><h3>最终监督答案</h3><div class="kv"><span>verdict</span><b>${{badge(s.final_verdict)}}</b></div><div class="kv"><span>local</span><b>${{badge(s.final_local)}}</b></div><div class="kv"><span>certainty</span><b>${{esc(s.certainty)}}</b></div><div class="kv"><span>suspicious_regions</span><code>${{esc(JSON.stringify(s.suspicious_regions))}}</code></div><p><b>report：</b>${{esc(s.report)}}</p><p><b>synthesis：</b>${{esc(s.synthesis)}}</p></div>
  </div><div>
    <div class="block"><h3>图片证据（按实际调用）</h3><div class="grid">${{imgs.join("")}}</div></div>
    ${{truthHtml(s)}}
    <div class="block focus"><h3>审核重点</h3><ul>${{(s.review_focus||[]).map(x => `<li>${{esc(x)}}</li>`).join("")}}</ul><p class="tiny"><b>选择理由：</b>${{esc((s.capabilities||[]).join(", "))}} · <b>视觉备注：</b>${{esc(s.visual_note)}}</p><p class="tiny"><b>剩余不确定性：</b>${{esc(s.remaining_uncertainty)}}</p></div>
    <div class="block"><h3>数据来源与监督边界</h3><div class="kv"><span>assistant</span><code>${{esc(s.assistant_source)}}</code></div><div class="kv"><span>原始模型输出</span><code>${{esc(s.raw_model_output ?? "无（未作为监督）")}}</code></div><p class="tiny muted">${{esc(s.raw_model_note)}}</p><div class="kv"><span>trace</span><code>${{esc(s.trace_path)}}</code></div><div class="kv"><span>last check</span><code>${{esc(JSON.stringify(s.last_check_checks))}}</code></div><div class="kv"><span>validation</span><code>${{esc(s.verdict_validation?.status || "—")}}</code></div></div>
    <div class="block"><h3>人工审核</h3><div class="reviewbox"><div><label>审核人 <input id="rev-${{esc(s.sample_id)}}" placeholder="姓名" size="10"></label></div><textarea id="note-${{esc(s.sample_id)}}" placeholder="备注；需修改/排除必须填写原因"></textarea></div>
    <div class="actions"><button data-act="pass" class="ok">通过</button><button data-act="revise" class="warn">需修改</button><button data-act="exclude" class="bad">排除</button><button data-act="modified" class="primary">已修改</button><button data-act="pending">待审核</button></div><p class="statusline" id="status-${{esc(s.sample_id)}}">当前：待审核</p></div>
  </div></div>
</section>`;
}}
function render() {{
  $("#cards").innerHTML = DATA.samples.map(cardHtml).join("");
  const counts = DATA.summary;
  $("#k-n").textContent = counts.n; $("#k-sources").textContent = counts.n;
  $("#k-datasets").textContent = Object.entries(counts.datasets).map(([k,v])=>`${{k}} ${{v}}`).join(" / ");
  $("#k-primary").textContent = Object.entries(counts.primary).map(([k,v])=>`${{k}} ${{v}}`).join(" / ");
  $("#k-final").textContent = Object.entries(counts.final).map(([k,v])=>`${{k}} ${{v}}`).join(" / ");
  $("#k-local").textContent = Object.entries(counts.local).map(([k,v])=>`${{k}} ${{v}}`).join(" / ");
  const ds = $("#f-dataset"); [...new Set(DATA.samples.map(s=>s.dataset))].sort().forEach(x=>{{const o=document.createElement("option");o.value=x;o.textContent=x;ds.appendChild(o);}});
  $$(".card").forEach(card => {{ restore(card); card.querySelectorAll("[data-act]").forEach(btn => btn.onclick = () => setStatus(card, btn.dataset.act)); }});
  updateProgress(); applyFilters();
}}
function setStatus(card, status) {{
  const id = card.dataset.id; const note = ($("#note-"+id)?.value || "").trim();
  if ((status === "revise" || status === "exclude") && !note) {{ alert("需修改/排除必须填写备注原因。"); return; }}
  const reviewer = ($("#rev-"+id)?.value || "").trim();
  const d = loadDraft(); d[id] = {{status, note, reviewer, updated_at: new Date().toISOString().slice(0,19)}}; saveDraft(d);
  card.dataset.status = status; paint(card); updateProgress(); applyFilters();
}}
function paint(card) {{
  const s = card.dataset.status || "pending";
  const label = {{pending:"待审核",pass:"通过",revise:"需修改",exclude:"排除",modified:"已修改"}}[s] || s;
  const b = card.querySelector("[data-status-badge]"); if (b) {{ b.textContent = label; b.className = "badge " + (s==="pass"?"good":s==="exclude"?"bad":s==="revise"?"warn":s==="modified"?"info":"muted"); }}
  const p = card.querySelector('[id^="status-"]'); if (p) p.textContent = "当前：" + label + (statusOf(card.dataset.id).note ? " · 备注已保存" : "");
}}
function restore(card) {{
  const rec = statusOf(card.dataset.id); card.dataset.status = rec.status || "pending";
  const n = card.querySelector("#note-"+card.dataset.id); if (n) n.value = rec.note || "";
  const r = card.querySelector("#rev-"+card.dataset.id); if (r) r.value = rec.reviewer || "";
  paint(card);
}}
function updateProgress() {{
  const total = DATA.samples.length; let done=0; const by={{pass:0,revise:0,exclude:0,modified:0,pending:0}};
  DATA.samples.forEach(s => {{const st=statusOf(s.sample_id).status||"pending"; by[st]=(by[st]||0)+1; if(st!=="pending") done++;}});
  $("#progress-text").textContent = `已审核 ${{done}}/${{total}} · 通过 ${{by.pass}} · 需修改 ${{by.revise}} · 排除 ${{by.exclude}} · 已修改 ${{by.modified}}`;
  $("#progress").style.width = `${{Math.round(100*done/total)}}%`;
}}
function applyFilters() {{
  const f = {{primary:$("#f-primary").value,dataset:$("#f-dataset").value,first:$("#f-first").value,review:$("#f-review").value,final:$("#f-final").value,local:$("#f-local").value,status:$("#f-status").value,search:$("#f-search").value.toLowerCase().trim()}};
  $$(".card").forEach(c => {{
    let show = true;
    if(f.primary && c.dataset.primary!==f.primary) show=false;
    if(f.dataset && c.dataset.dataset!==f.dataset) show=false;
    if(f.first && c.dataset.first!==f.first) show=false;
    if(f.review && c.dataset.review!==f.review) show=false;
    if(f.final && c.dataset.final!==f.final) show=false;
    if(f.local && c.dataset.local!==f.local) show=false;
    if(f.status && c.dataset.status!==f.status) show=false;
    if(f.search && !c.textContent.toLowerCase().includes(f.search)) show=false;
    c.classList.toggle("hidden", !show);
  }});
}}
function exportJson() {{
  const payload={{schema:"sft_evidence60_review_decisions/1",exported_at:new Date().toISOString().slice(0,19),decisions:loadDraft()}};
  const blob=new Blob([JSON.stringify(payload,null,2)],{{type:"application/json"}});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="review_sft_evidence60.json";a.click();
}}
function importJson(file) {{
  const r=new FileReader(); r.onload=()=>{{ try {{const p=JSON.parse(r.result); const d=loadDraft(); Object.assign(d,p.decisions||{{}}); saveDraft(d); render(); alert("导入完成。");}} catch(e){{alert("导入失败："+e.message);}} }}; r.readAsText(file);
}}
document.addEventListener("DOMContentLoaded", ()=>{{ render(); ["#f-primary","#f-dataset","#f-first","#f-review","#f-final","#f-local","#f-status"].forEach(s=>$(s).onchange=applyFilters); $("#f-search").oninput=applyFilters; $("#btn-export").onclick=exportJson; $("#import-file").onchange=e=>{{if(e.target.files[0])importJson(e.target.files[0]);}}; }});
</script></body></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")
    lines = [
        "# §14.126 SFT 审核工作台",
        "",
        "入口：`review/index.html`（直接双击/浏览器打开，无需服务器）。",
        "全部图片使用相对路径；页面内嵌 `samples.json` 数据，便于从 GitHub 拉取后本地打开。",
        "",
        "## 内容",
        "",
        f"- {summary['n']} 条候选轨迹；数据集 {summary['datasets']}；主要能力 {summary['primary']}。",
        f"- 首调 {summary['first_tool']}；调用数 {summary['calls']}；最终 {summary['final']}；局部 {summary['local']}。",
        f"- 来源：{summary['provenance']}。",
        "",
        "## 审核",
        "",
        "逐条可选通过/需修改/排除/已修改/待审核并写备注；草稿存浏览器 localStorage，",
        "导出 JSON 后即可交给后续脚本/人工汇总。真值、mask 与模型可见内容分开显示。",
    ]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "samples": len(samples),
                      "summary": summary}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
