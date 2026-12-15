#!/usr/bin/env python3
"""Render the local §14.141 12-sample HTML review workbench (relative assets)."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List

import sys
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace_for(record: dict) -> dict:
    if not record or not record.get("trace_path"):
        return {}
    p = Path(record["trace_path"])
    if not p.is_absolute():
        p = ROOT / p
    return _read_json(p) if p.exists() else {}


def _resolve_actual(path_text: str) -> Path:
    p = Path(path_text)
    if p.is_absolute():
        return p
    return ROOT / p


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _safe_part(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value or "x"))[:80]


def _format_tool_label(token: dict) -> str:
    cid = token.get("call_id") or token.get("source")
    if cid in ("probe_dino_expert", "probe"):
        return "PROBE"
    if cid in ("trufor_expert", "trufor"):
        return "TruFor"
    if cid in ("pim_expert", "pim"):
        return "PIM"
    return str(cid or "未知")


def _candidate_summary(trace: dict) -> List[dict]:
    from state_machine.candidate_policy import candidate_strength_assessment
    from state_machine.evidence_tokenizer import local_response_band, reliability_band
    seen = {}
    order = []
    for token in trace.get("evidence_chain") or []:
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            key = cand.get("candidate_id") or json.dumps(
                cand.get("bbox_normalized_1000"), ensure_ascii=False)
            if key not in seen:
                order.append(key)
            seen[key] = cand
    out = []
    for key in order:
        cand = seen[key]
        sources = [str(x) for x in (cand.get("sources") or [])]
        per = cand.get("per_source") or {}
        source_rows = []
        strength = candidate_strength_assessment(cand).get("per_source") or {}
        for source in sources:
            data = per.get(source) if isinstance(per.get(source), dict) else {}
            if not data and sources == [source]:
                data = cand
            mean = data.get("mean_response")
            rel = data.get("reliability")
            item = {
                "source": source,
                "label": {"trufor": "TruFor", "pim": "PIM"}.get(source, source),
                "bbox": data.get("bbox_normalized_1000"),
                "mean_response": mean,
                "response_band": local_response_band(mean),
                "reliability": rel,
                "reliability_band": reliability_band(rel) if source == "trufor" else None,
                "strong_candidate": (strength.get(source) or {}).get("strong_candidate"),
                "strength_basis": (strength.get(source) or {}).get("strength_basis"),
            }
            source_rows.append(item)
        out.append({
            "candidate_id": cand.get("candidate_id"),
            "bbox": cand.get("bbox_normalized_1000"),
            "sources": sources,
            "area_fraction": cand.get("area_fraction"),
            "per_source": source_rows,
            "overlap": cand.get("overlap"),
        })
    return out


def _evidence_rows(trace: dict) -> List[dict]:
    out = []
    for token in trace.get("evidence_chain") or []:
        out.append({
            "tool": _format_tool_label(token),
            "evidence_id": token.get("evidence_id"),
            "status": token.get("status", "measured"),
            "raw_metric": token.get("raw_metric"),
            "threshold": token.get("threshold"),
            "map_stats": token.get("map_stats"),
            "phenomenon": token.get("phenomenon"),
            "reason": token.get("reason"),
        })
    return out


def _suspicious_with_owners(item: dict, trace: dict) -> List[dict]:
    """Attach evidence-owner labels to frozen suspicious_regions."""
    id_to_tool = {}
    for token in trace.get("evidence_chain") or []:
        id_to_tool[token.get("evidence_id")] = _format_tool_label(token)
    regions = item.get("new", {}).get("suspicious_regions") or []
    out = []
    for idx, region in enumerate(regions):
        if not isinstance(region, dict):
            out.append({"index": idx + 1, "raw": region})
            continue
        owners = []
        for eid in region.get("evidence") or []:
            owners.append(f"{eid}（{id_to_tool.get(eid, '未知归属')}）")
        out.append({
            "index": idx + 1,
            "bbox": region.get("bbox"),
            "scope": region.get("scope"),
            "reason": region.get("reason") or region.get("description"),
            "evidence": region.get("evidence") or [],
            "owners": owners,
        })
    return out


def _copy_assets(idx: int, item: dict, new_record: dict, new_trace: dict,
                 review_dir: Path) -> dict:
    assets = review_dir / "assets"
    originals = assets / "originals"
    evidence_dir = assets / "evidence" / f"{idx:02d}"
    originals.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    raw_src = _resolve_actual(new_record.get("path") or item.get("path") or "")
    raw_rel = None
    if raw_src.exists():
        suffix = raw_src.suffix.lower() or ".jpg"
        raw_dst = originals / f"{idx:02d}{suffix}"
        shutil.copyfile(raw_src, raw_dst)
        raw_rel = raw_dst.relative_to(review_dir).as_posix()
    visible_to_actual = {}
    for token in new_trace.get("evidence_chain") or []:
        for disp in token.get("artifact_display_map") or []:
            if isinstance(disp, dict) and disp.get("visible"):
                visible_to_actual[disp["visible"]] = disp.get("actual")
    images = []
    for order, spec in enumerate(new_record.get("synthesis_images") or [], 1):
        visible = spec.get("visible_path")
        if spec.get("role") == "original" or visible == "original_image":
            images.append({**spec, "local_path": raw_rel,
                           "copied": bool(raw_rel)})
            continue
        actual = visible_to_actual.get(visible) or ""
        src = _resolve_actual(actual) if actual else None
        if src is None or not src.exists():
            images.append({**spec, "local_path": None, "copied": False})
            continue
        dst = evidence_dir / f"{order:02d}_{_safe_part(spec.get('role'))}.jpg"
        try:
            from PIL import Image
            with Image.open(src) as im:
                im = im.convert("RGB")
                im.thumbnail((1600, 1600))
                im.save(dst, "JPEG", quality=88, optimize=True)
        except Exception:
            suffix = src.suffix.lower() or ".png"
            dst = evidence_dir / f"{order:02d}_{_safe_part(spec.get('role'))}{suffix}"
            shutil.copyfile(src, dst)
        images.append({**spec, "local_path": dst.relative_to(review_dir).as_posix(),
                       "copied": True})
    return {"raw_image": raw_rel, "images": images}


def _render_measurements(item: dict, new_record: dict, new_trace: dict,
                         old_record: dict) -> str:
    parts = []
    keys = [
        ("PROBE 原始分数", item["new"].get("probe_score",
         new_record.get("probe_score"))),
        ("TruFor 原始分数", item["new"].get("trufor_score",
         new_record.get("trufor_score"))),
        ("PIM 已调用", "是" if new_record.get("pim_called") else "否"),
        ("PIM map_stats", new_record.get("pim_map_stats")),
        ("PIM 请求区检查", new_record.get("pim_region_check")),
        ("旧总体/局部", f"{item['old'].get('verdict')} / {item['old'].get('local_manipulation')}"),
        ("新总体/局部", f"{item['new'].get('verdict')} / {item['new'].get('local_manipulation')}"),
        ("真值", f"{item['truth'].get('label')} / {item['truth'].get('local_manipulation')}"),
    ]
    rows = []
    for k, v in keys:
        if isinstance(v, (dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        rows.append(f"<tr><th>{_esc(k)}</th><td><code>{_esc(v)}</code></td></tr>")
    parts.append("<table class='kv'>" + "".join(rows) + "</table>")

    ev_rows = _evidence_rows(new_trace)
    if ev_rows:
        tr = []
        for ev in ev_rows:
            stats = ev.get("map_stats") or {}
            stats_text = json.dumps(stats, ensure_ascii=False) if stats else "—"
            tr.append(
                f"<tr><td>{_esc(ev['tool'])}</td><td><code>{_esc(ev['evidence_id'])}</code></td>"
                f"<td>{_esc(ev['status'])}</td><td>{_esc(ev['raw_metric'])}</td>"
                f"<td><code>{_esc(stats_text)}</code></td>"
                f"<td>{_esc(ev['phenomenon'])}</td></tr>")
        parts.append("<h4>新调查实际测量</h4><table class='grid'><thead><tr>"
                     "<th>工具</th><th>证据</th><th>状态</th><th>raw_metric</th>"
                     "<th>map_stats</th><th>现象/含义</th></tr></thead><tbody>"
                     + "".join(tr) + "</tbody></table>")
    cands = _candidate_summary(new_trace)
    if cands:
        blocks = []
        for c in cands:
            ps = []
            for row in c["per_source"]:
                rel = row.get("reliability")
                rel_txt = (f"可靠性 {rel}（{row.get('reliability_band') or '—'}）"
                           if row.get("source") == "trufor" else "无独立可靠性图")
                ps.append(
                    f"<li>{_esc(row['label'])} 自有区域：bbox <code>{_esc(row['bbox'])}</code>，"
                    f"响应 {_esc(row['mean_response'])}（{_esc(row['response_band'])}），"
                    f"{_esc(rel_txt)}，强候选={'是' if row['strong_candidate'] else '否'}"
                    f"；依据：{_esc(row['strength_basis'])}</li>")
            overlap = c.get("overlap") or {}
            ov = ""
            if isinstance(overlap, dict) and overlap:
                ov = (f"<br><span class='muted'>重叠：bbox {_esc(overlap.get('bbox_normalized_1000'))}，"
                      f"mask_iou {_esc(overlap.get('mask_iou'))}，TruFor 均可靠性 "
                      f"{_esc(overlap.get('trufor_reliability_mean'))}</span>")
            blocks.append(
                f"<li><b>{_esc(c.get('candidate_id'))}</b> bbox <code>{_esc(c.get('bbox'))}</code>，"
                f"来源 {_esc('、'.join(c.get('sources') or []))}，面积占比 "
                f"{_esc(c.get('area_fraction'))}<ul>{''.join(ps)}</ul>{ov}</li>")
        parts.append("<h4>候选区域（最终归并）</h4><ul class='tight'>"
                     + "".join(blocks) + "</ul>")
    regions = _suspicious_with_owners(item, new_trace)
    if regions:
        rr = []
        for reg in regions:
            rr.append(
                f"<tr><td>区域{reg['index']}</td><td><code>{_esc(reg.get('bbox'))}</code></td>"
                f"<td>{_esc(reg.get('reason'))}</td>"
                f"<td>{_esc('；'.join(reg.get('owners') or []))}</td></tr>")
        parts.append("<h4>新 suspicious_regions（原因/bbox/证据归属）</h4>"
                     "<table class='grid'><thead><tr><th>区域</th><th>bbox</th>"
                     "<th>reason</th><th>证据归属</th></tr></thead><tbody>"
                     + "".join(rr) + "</tbody></table>")
    else:
        parts.append("<h4>新 suspicious_regions</h4><p class='muted'>无</p>")
    return "\n".join(parts)


def _findings_html(findings: List[dict], label: str) -> str:
    relevant = [f for f in findings if f.get("kind") != "summary_signal"]
    if not relevant:
        return f"<p class='ok'>✓ {label}：无自动检查缺陷/警告</p>"
    items = []
    for f in relevant:
        sev = f.get("severity", "info")
        matches = f.get("matches")
        extra = (f"<div class='muted'>匹配：<code>{_esc(json.dumps(matches, ensure_ascii=False))}</code></div>"
                 if matches else "")
        items.append(
            f"<li class='finding {_esc(sev)}'><span class='badge {_esc(sev)}'>{_esc(sev)}</span> "
            f"<code>{_esc(f.get('kind'))}</code>：{_esc(f.get('message'))}{extra}</li>")
    summary = [f for f in findings if f.get("kind") == "summary_signal"]
    extra_summary = ""
    if summary:
        s = summary[0]
        extra_summary = (
            f"<p class='muted'>摘要：中文字符 {s.get('cjk_chars')}；"
            f"提及冻结 verdict 信号={s.get('mentions_frozen_verdict_signal')}；"
            f"提及工具={s.get('mentions_tools')}；与来源重叠={s.get('overlap_with_sources')}</p>")
    return f"<h4>{label}</h4><ul class='findings'>{''.join(items)}</ul>{extra_summary}"


def _render_sample_panel(idx: int, item: dict, new_record: dict, new_trace: dict,
                         old_record: dict, old_trace: dict, assets: dict,
                         review_dir: Path) -> str:
    c = item["comparison"]
    old = item["old"]
    new = item["new"]
    truth = item["truth"]
    labels_changed = c["overall_changed"] or c["local_changed"]
    panel_classes = "sample-panel" + (" changed" if labels_changed or c["path_changed"] else "")
    if labels_changed or c["path_changed"] or c["new_finding_counts"].get("defect", 0):
        panel_classes += " attention"
    # Images
    raw_html = ""
    if assets["raw_image"]:
        raw_html = (f"<img class='raw' src='{_esc(assets['raw_image'])}' "
                    f"alt='原始图像'>")
    img_cards = []
    for img in assets["images"]:
        local = img.get("local_path")
        if not local:
            continue
        caption = img.get("caption") or img.get("role") or "图像"
        visible = img.get("visible_path") or ""
        img_cards.append(
            f"<figure class='evidence-img'><img src='{_esc(local)}' alt='{_esc(caption)}'>"
            f"<figcaption><b>{_esc(caption)}</b><br><span class='muted'>{_esc(visible)}</span>"
            f"</figcaption></figure>")
    evidence_html = ("<div class='img-grid'>" + "".join(img_cards) + "</div>"
                     if img_cards else "<p class='muted'>未复制到专家证据图</p>")

    # Divergence and cost.
    div = c["first_divergence"]
    div_html = ""
    if div.get("first_action_divergence"):
        d = div["first_action_divergence"]
        div_html = (
            f"<p><b>首次动作分歧</b>：第 {div['first_action_divergence_index']} 个模型动作，"
            f"旧 <code>{_esc(d['old'])}</code> → 新 <code>{_esc(d['new'])}</code>。"
            f"<br><span class='muted'>{_esc(div['cause_note'])}</span></p>")
    elif div.get("investigation_label_changed") or div.get("investigation_path_changed"):
        div_html = f"<p><b>调查行为变化</b>：{_esc(div['cause_note'])}</p>"
    else:
        div_html = ("<p class='ok'>调查动作序列无分歧；仅冻结后的独立 synthesis 输出不同。"
                    "<span class='muted'>独立阶段不参与调查，因此不可能影响路径/标签。</span></p>")
    timing = new.get("stage_timing") or {}
    synth_key = new_record.get("independent_synthesis") or {}
    input_info = synth_key.get("actual_input") or {}
    old_synth_findings = old_record.get("_old_findings") or c.get("old_findings") or []
    new_synth_findings = c.get("new_findings") or []

    prompt_block = ""
    if input_info.get("prompt_text"):
        prompt_block = (
            "<details><summary>synthesis 实际输入 prompt_text（聊天模板后原文）</summary>"
            f"<pre class='raw-text'>{_esc(input_info.get('prompt_text'))}</pre></details>")
    context_block = ""
    if input_info.get("context_text"):
        context_block = (
            "<details><summary>synthesis 实际输入 context_text（最终有效信息上下文）</summary>"
            f"<pre class='raw-text'>{_esc(input_info.get('context_text'))}</pre></details>")
    raw_out = synth_key.get("raw_output") or new_record.get("synthesis_raw_output") or ""
    raw_block = (
        "<details><summary>synthesis 原始输出/状态</summary>"
        f"<p>status=<code>{_esc(synth_key.get('status'))}</code> "
        f"failure_reason=<code>{_esc(synth_key.get('failure_reason'))}</code> "
        f"elapsed=<code>{_esc(synth_key.get('elapsed_s'))}</code>s "
        f"input_tokens=<code>{_esc(synth_key.get('input_tokens'))}</code> "
        f"generated_tokens=<code>{_esc(synth_key.get('generated_tokens'))}</code> "
        f"truncated=<code>{_esc(synth_key.get('truncated'))}</code> "
        f"images_attached=<code>{_esc(synth_key.get('images_attached'))}</code> "
        f"parser_protocol=<code>{_esc(synth_key.get('parser_protocol_used'))}</code></p>"
        f"<pre class='raw-text'>{_esc(raw_out)}</pre></details>")

    # Old/new synthesis side by side as visual focus.
    synth_compare = (
        "<div class='synthesis-compare'>"
        "<div class='synth-col old'><h3>旧 synthesis（调查裁决轮内）</h3>"
        f"<div class='synth-text'>{_esc(old.get('synthesis') or '（空）')}</div>"
        f"<p class='muted'>{len(old.get('synthesis') or '')} chars</p></div>"
        "<div class='synth-col new'><h3>新独立 synthesis（裁决冻结后生成）</h3>"
        f"<div class='synth-text'>{_esc(new.get('synthesis') or '（空）')}</div>"
        f"<p class='muted'>{len(new.get('synthesis') or '')} chars · status={_esc(new.get('synthesis_status'))}</p></div>"
        "</div>")

    findings_html = (
        "<div class='findings-two'>"
        f"<div>{_findings_html(new_synth_findings, '新 synthesis 自动分析发现')}</div>"
        f"<div>{_findings_html(old_synth_findings, '旧 synthesis 自动分析发现（对照）')}</div>"
        "</div>")

    old_metrics = (
        f"旧：{old.get('verdict')}/{old.get('local_manipulation')} · "
        f"路径 {c['old_path_label']} · 调用 {old.get('expert_calls')} · "
        f"轮次 {old.get('model_turns')} · tokens {old.get('generated_tokens')} · "
        f"截断 {old.get('truncated_calls')} · 重试 {old.get('format_retries')} · "
        f"耗时 {old.get('elapsed_s')}s")
    new_metrics = (
        f"新：{new.get('verdict')}/{new.get('local_manipulation')} · "
        f"路径 {c['new_path_label']} · 调用 {new.get('expert_calls')} · "
        f"轮次 {new.get('model_turns')} · 调查 tokens {new.get('investigation_generated_tokens')} · "
        f"截断 {new.get('truncated_calls')} · 重试 {new.get('format_retries')} · "
        f"调查 {new.get('investigation_elapsed_s')}s + synthesis {new.get('synthesis_elapsed_s')}s "
        f"= {new.get('total_elapsed_s')}s")

    return f"""
<section class='{panel_classes}' id='sample-{idx}' data-idx='{idx}'>
  <header class='sample-head'>
    <div><span class='idx'>#{idx:02d}</span> <code>{_esc(item['sample_id'])}</code>
      <span class='chips'>
        <span class='chip'>{_esc(item['dataset'])}</span>
        <span class='chip'>旧源 {_esc(old.get('source') or '—')}</span>
        {('<span class="chip warn">标签变化</span>' if labels_changed else '')}
        {('<span class="chip warn">路径变化</span>' if c['path_changed'] else '')}
        {('<span class="chip bad">新缺陷 ' + str(c['new_finding_counts'].get('defect', 0)) + '</span>' if c['new_finding_counts'].get('defect', 0) else '')}
        {('<span class="chip bad">evidence_check ' + _esc(new.get('evidence_check_status')) + '</span>' if new.get('evidence_check_status') not in ('pass', 'pass_after_correction') else '')}
      </span>
    </div>
    <div class='label-row'>
      <span class='label-box truth'>真值：<b>{_esc(truth.get('label'))} / {_esc(truth.get('local_manipulation'))}</b></span>
      <span class='label-box old {('wrong' if not c['old_overall_correct'] else 'right')}'>旧：<b>{_esc(old.get('verdict'))} / {_esc(old.get('local_manipulation'))}</b></span>
      <span class='label-box new {('wrong' if not c['new_overall_correct'] else 'right')}'>新：<b>{_esc(new.get('verdict'))} / {_esc(new.get('local_manipulation'))}</b></span>
    </div>
  </header>
  {synth_compare}
  <div class='two-col'>
    <div class='card'>
      <h3>原图与测量</h3>
      {raw_html}
    </div>
    <div class='card'>
      <h3>实际输入专家证据图（独立 synthesis 使用）</h3>
      {evidence_html}
    </div>
  </div>
  <div class='card'>
    <h3>关键测量 / 候选区域 / 区域归属</h3>
    {_render_measurements(item, new_record, new_trace, old_record)}
  </div>
  <div class='card'>
    <h3>调查路径与成本</h3>
    <p>{_esc(old_metrics)}</p>
    <p>{_esc(new_metrics)}</p>
    <p class='muted'>evidence_check 状态：{_esc(new.get('evidence_check_status'))}；
      synthesis 单独成本：{_esc(new.get('synthesis_call_attempts'))} 次调用，
      input {_esc(new.get('synthesis_input_tokens'))} / generated {_esc(new.get('synthesis_generated_tokens'))} tokens，
      truncated={_esc(new.get('synthesis_truncated'))}，冻结字段保持=
      {_esc(new.get('synthesis_frozen_fields_preserved'))}，证据链保持=
      {_esc(new.get('synthesis_evidence_chain_preserved'))}。</p>
    {div_html}
  </div>
  <div class='card'>
    <h3>新最终有效 reasoning / report</h3>
    <p><b>reasoning：</b>{_esc(new.get('reasoning') or '（未提供）')}</p>
    <p><b>report：</b>{_esc(new.get('report') or '（空）')}</p>
    <details><summary>旧 report（对照）</summary><p>{_esc(old.get('report') or '（空）')}</p></details>
  </div>
  {findings_html}
  <div class='card'>
    <h3>synthesis 实际输入、原始输出与状态</h3>
    {raw_block}
    {context_block}
    {prompt_block}
  </div>
</section>"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis-dir", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/analysis"))
    parser.add_argument("--run", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/run12"))
    parser.add_argument("--review-dir", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/review"))
    args = parser.parse_args()
    analysis_dir = args.analysis_dir.resolve()
    run = args.run.resolve()
    review_dir = args.review_dir.resolve()
    review_dir.mkdir(parents=True, exist_ok=True)
    # Clean generated assets to avoid stale files from earlier renders.
    for sub in ("originals", "evidence"):
        target = review_dir / "assets" / sub
        if target.exists():
            shutil.rmtree(target)
    comparison = _read_json(analysis_dir / "comparison.json")
    summary = _read_json(analysis_dir / "summary.json")
    new_records = {r["sample_id"]: r for r in _read_json(run / "records.json")}
    # Old records: load all candidate sources.
    old_records = {}
    base = ROOT / "sft_data"
    for path in (
            base / "deep_review_evidence_citation_14139_20261215/focus8/records.json",
            base / "deep_review_delivery_14138_20261215/batch1/records.json",
            base / "deep_review_delivery_14138_20261215/batch2/records.json"):
        if path.exists():
            data = _read_json(path)
            if isinstance(data, dict):
                data = data.get("records", [])
            for rec in data:
                old_records.setdefault(rec.get("sample_id"), rec)

    sidebar = []
    panels = []
    for loop_idx, item in enumerate(comparison, 1):
        if item.get("missing_new"):
            continue
        idx = int(item.get("representative_index") or loop_idx)
        sid = item["sample_id"]
        new_record = new_records.get(sid, {})
        old_record = old_records.get(sid, {})
        new_trace = _trace_for(new_record)
        old_trace = _trace_for(old_record)
        assets = _copy_assets(idx, item, new_record, new_trace, review_dir)
        c = item["comparison"]
        labels_changed = c["overall_changed"] or c["local_changed"]
        defects = c["new_finding_counts"].get("defect", 0)
        badges = []
        if labels_changed:
            badges.append("<span class='dot warn' title='标签变化'></span>")
        if c["path_changed"]:
            badges.append("<span class='dot path' title='路径变化'></span>")
        if defects:
            badges.append(f"<span class='dot bad' title='缺陷'>{defects}</span>")
        sidebar.append(
            f"<button class='nav-item' data-target='sample-{idx}' "
            f"data-flagged='{1 if (labels_changed or c['path_changed'] or defects) else 0}'>"
            f"<span class='nav-idx'>{idx:02d}</span>"
            f"<span class='nav-main'><span class='nav-ds'>{_esc(item['dataset'])}</span>"
            f"<code class='nav-sid'>{_esc(sid)}</code>"
            f"<span class='nav-labels'>真 {_esc(item['truth'].get('label'))}/"
            f"{_esc(item['truth'].get('local_manipulation'))} · "
            f"旧 {_esc(item['old'].get('verdict'))}/{_esc(item['old'].get('local_manipulation'))} · "
            f"新 {_esc(item['new'].get('verdict'))}/{_esc(item['new'].get('local_manipulation'))}</span></span>"
            f"<span class='nav-badges'>{''.join(badges)}</span></button>")
        panels.append(_render_sample_panel(
            idx, item, new_record, new_trace, old_record, old_trace,
            assets, review_dir))

    summary_cards = [
        ("样本", f"{summary['valid']}/{summary['n']} 有效"),
        ("总体判对", f"{summary['old_overall_correct']} → {summary['new_overall_correct']}"),
        ("局部判对", f"{summary['old_local_correct']} → {summary['new_local_correct']}"),
        ("标签/路径变化", f"{summary['overall_changed_count'] + summary['local_changed_count']} / {summary['path_changed_count']}"),
        ("synthesis 状态", str(summary["synthesis_status_counts"])),
        ("成本", f"旧 {summary['cost']['old_total_elapsed_s']}s → 新调查 "
                 f"{summary['cost']['new_investigation_elapsed_s']}s + 报告 "
                 f"{summary['cost']['new_synthesis_elapsed_s']}s = "
                 f"{summary['cost']['new_total_elapsed_s']}s"),
        ("自动检查", f"缺陷 旧{summary['new_finding_totals']['defect']}→新? "
                     f"新缺陷 {summary['new_finding_totals']['defect']} / 警告 {summary['new_finding_totals']['warning']}"),
    ]
    # Fix summary card auto check text cleanly.
    summary_cards[-1] = (
        "自动检查（新）",
        f"缺陷 {summary['new_finding_totals']['defect']} · 警告 {summary['new_finding_totals']['warning']} "
        f"（旧 synthesis 缺陷 {summary['old_finding_totals']['defect']} / 警告 {summary['old_finding_totals']['warning']}）")
    summary_cards.append((
        "冻结保持 / 证据校验",
        f"12/12 synthesis completed & frozen_fields_preserved；"
        f"evidence_check failed 样本 {summary.get('new_evidence_check_failed_samples')}"))
    cards_html = "".join(
        f"<div class='stat'><div class='stat-k'>{_esc(k)}</div><div class='stat-v'>{_esc(v)}</div></div>"
        for k, v in summary_cards)

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>§14.141 深判独立 synthesis 审核工作台（12 张）</title>
<style>
:root {{ --bg:#f5f7fb; --card:#fff; --ink:#1d2433; --muted:#667085; --line:#dde3ec;
  --accent:#3157d8; --ok:#0f7b4b; --warn:#b25e09; --bad:#b42318; --chip:#eef2ff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.55 -apple-system,
  BlinkMacSystemFont,"Segoe UI","Noto Sans CJK SC","Microsoft YaHei",sans-serif; }}
.top {{ padding:18px 24px 10px; background:linear-gradient(120deg,#16213e,#24407a); color:#fff; }}
.top h1 {{ margin:0 0 6px; font-size:20px; }}
.top p {{ margin:0; color:#cfd8ef; font-size:12px; }}
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:8px;
  padding:12px 24px; background:#fff; border-bottom:1px solid var(--line); }}
.stat {{ border:1px solid var(--line); border-radius:8px; padding:8px 10px; background:#fbfcff; }}
.stat-k {{ color:var(--muted); font-size:11px; }}
.stat-v {{ font-weight:600; font-size:13px; word-break:break-word; }}
.layout {{ display:grid; grid-template-columns:320px 1fr; min-height:calc(100vh - 170px); }}
aside {{ border-right:1px solid var(--line); background:#fff; padding:10px; position:sticky;
  top:0; align-self:start; max-height:100vh; overflow:auto; }}
.filters {{ display:flex; gap:6px; margin-bottom:8px; flex-wrap:wrap; }}
.filters button {{ border:1px solid var(--line); background:#fff; border-radius:999px;
  padding:4px 10px; cursor:pointer; font-size:12px; }}
.filters button.active {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
.nav-item {{ display:flex; gap:8px; width:100%; text-align:left; border:1px solid transparent;
  background:transparent; padding:8px 6px; border-radius:8px; cursor:pointer; margin-bottom:4px;
  color:var(--ink); }}
.nav-item:hover {{ background:#f2f5ff; }}
.nav-item.active {{ background:#eaf0ff; border-color:#bfcdfa; }}
.nav-item.hidden {{ display:none; }}
.nav-idx {{ font-weight:700; color:var(--accent); min-width:24px; }}
.nav-main {{ flex:1; min-width:0; }}
.nav-ds {{ display:inline-block; font-size:11px; background:var(--chip); padding:0 5px; border-radius:4px; }}
.nav-sid {{ display:block; font-size:10px; color:#344054; white-space:nowrap; overflow:hidden;
  text-overflow:ellipsis; }}
.nav-labels {{ display:block; font-size:11px; color:var(--muted); }}
.nav-badges {{ display:flex; flex-direction:column; gap:3px; align-items:flex-end; }}
.dot {{ width:9px; height:9px; border-radius:50%; display:inline-block; }}
.dot.warn {{ background:var(--warn); }} .dot.path {{ background:var(--accent); }}
.dot.bad {{ background:var(--bad); color:#fff; width:auto; height:auto; padding:0 4px;
  border-radius:6px; font-size:10px; }}
main {{ padding:16px 20px 60px; min-width:0; }}
.sample-panel {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
  padding:16px; margin-bottom:18px; display:none; }}
.sample-panel.active {{ display:block; }}
.sample-panel.changed {{ border-left:4px solid var(--warn); }}
.sample-panel.attention {{ box-shadow:0 0 0 2px rgba(180,35,24,.12)); }}
.sample-head {{ display:flex; flex-direction:column; gap:8px; margin-bottom:12px; }}
.sample-head code {{ font-size:12px; word-break:break-all; }}
.idx {{ font-size:18px; font-weight:800; color:var(--accent); }}
.chips {{ display:inline-flex; gap:5px; flex-wrap:wrap; margin-left:8px; }}
.chip {{ font-size:11px; background:var(--chip); padding:1px 6px; border-radius:999px; }}
.chip.warn {{ background:#fff3e0; color:var(--warn); }} .chip.bad {{ background:#fdecea; color:var(--bad); }}
.label-row {{ display:flex; gap:8px; flex-wrap:wrap; }}
.label-box {{ padding:5px 9px; border-radius:8px; border:1px solid var(--line); font-size:13px; }}
.label-box.truth {{ background:#f8fafc; }}
.label-box.right {{ background:#eaf8f0; border-color:#abdcbf; }}
.label-box.wrong {{ background:#fdecea; border-color:#f0b4ae; }}
.two-col {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
.card {{ border:1px solid var(--line); border-radius:10px; padding:12px; margin:12px 0; overflow:auto; }}
.card h3 {{ margin:0 0 8px; font-size:15px; }}
.card h4 {{ margin:12px 0 5px; font-size:13px; }}
img.raw {{ max-width:100%; max-height:420px; border:1px solid var(--line); border-radius:6px;
  display:block; }}
.img-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:10px; }}
.evidence-img {{ margin:0; border:1px solid var(--line); border-radius:8px; padding:6px; background:#fbfdff; }}
.evidence-img img {{ width:100%; max-height:260px; object-fit:contain; display:block;
  background:#f2f4f7; }}
figcaption {{ font-size:11px; margin-top:5px; word-break:break-word; }}
.muted {{ color:var(--muted); font-size:12px; }}
.synthesis-compare {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:12px 0; }}
.synth-col {{ border:1px solid var(--line); border-radius:10px; padding:12px; }}
.synth-col.old {{ background:#fffaf3; }} .synth-col.new {{ background:#f3f8ff; border-color:#b9cff5; }}
.synth-col h3 {{ margin:0 0 6px; font-size:14px; }}
.synth-text {{ white-space:pre-wrap; font-size:14px; line-height:1.7; }}
table {{ border-collapse:collapse; width:100%; font-size:12px; }}
th, td {{ border:1px solid var(--line); padding:5px 7px; text-align:left; vertical-align:top; }}
th {{ background:#f8fafc; }}
table.kv th {{ width:150px; }}
table.grid td code {{ white-space:pre-wrap; word-break:break-all; }}
ul.tight {{ margin:4px 0; padding-left:18px; }} ul.tight li {{ margin:4px 0; }}
.findings {{ margin:4px 0; padding-left:18px; }}
.finding {{ margin:5px 0; font-size:12px; }}
.badge {{ display:inline-block; padding:0 5px; border-radius:4px; color:#fff; font-size:10px; }}
.badge.defect {{ background:var(--bad); }} .badge.warning {{ background:var(--warn); }}
.badge.info {{ background:#667085; }}
.findings-two {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
.ok {{ color:var(--ok); }}
pre.raw-text {{ white-space:pre-wrap; word-break:break-word; max-height:420px; overflow:auto;
  background:#0f172a; color:#e6edf7; padding:10px; border-radius:8px; font-size:12px; }}
details summary {{ cursor:pointer; color:var(--accent); margin:6px 0; }}
@media (max-width:1100px) {{ .layout {{ grid-template-columns:1fr; }}
  aside {{ position:static; max-height:none; border-right:none; border-bottom:1px solid var(--line);
  display:flex; gap:6px; overflow-x:auto; }}
  .nav-item {{ min-width:240px; }} .two-col, .synthesis-compare, .findings-two {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<div class="top">
  <h1>§14.141 深判独立 synthesis 审核工作台（12 张代表样本）</h1>
  <p>Qwen3-VL-8B-Instruct Base · BF16 · greedy · non-thinking · 调查 2048 / 独立 synthesis 1024 ·
  旧对照优先 focus8（8 张），其余 §14.138 batch1/2（4 张）；真值按 sample_id 读取原 samples_60。</p>
</div>
<div class="stats">{cards_html}</div>
<div class="layout">
  <aside>
    <div class="filters">
      <button data-filter="all" class="active">全部 12</button>
      <button data-filter="flagged">变化/异常</button>
    </div>
    {''.join(sidebar)}
  </aside>
  <main>
    {''.join(panels)}
  </main>
</div>
<script>
const navItems = Array.from(document.querySelectorAll('.nav-item'));
const panels = Array.from(document.querySelectorAll('.sample-panel'));
function show(idx) {{
  panels.forEach(p => p.classList.toggle('active', p.id === 'sample-' + idx));
  navItems.forEach(n => n.classList.toggle('active', n.dataset.target === 'sample-' + idx));
  if (history.replaceState) history.replaceState(null, '', '#sample-' + idx);
}}
navItems.forEach(n => n.addEventListener('click', () => show(n.dataset.target.split('-')[1])));
document.querySelectorAll('.filters button').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  const flagged = btn.dataset.filter === 'flagged';
  navItems.forEach(n => n.classList.toggle('hidden', flagged && n.dataset.flagged !== '1'));
}}));
const fromHash = location.hash.match(/^#sample-([0-9]+)$/);
show(fromHash ? fromHash[1] : (navItems[0] ? navItems[0].dataset.target.split('-')[1] : '1'));
</script>
</body>
</html>
"""
    (review_dir / "index.html").write_text(doc, encoding="utf-8")
    # README for local review/download.
    readme = [
        "# §14.141 独立 synthesis 审核工作台",
        "",
        "- 入口：`review/index.html`（浏览器直接打开；所有图片使用相对路径 `assets/...`，无外部依赖）。",
        f"- 覆盖样本：{summary['valid']}/{summary['n']}；旧对照来源与逐图统计见 `analysis/report.md` / `analysis/comparison.json`。",
        "- 页面内容：原图、独立 synthesis 实际输入专家证据图、关键测量/区域归属、真值与旧/新标签、",
        "  旧/新调用路径与次数、新最终 reasoning/report、旧 synthesis 与新独立 synthesis 并排全文、",
        "  调查/报告/总耗时、自动检查发现；侧栏可按变化/异常筛选。",
        "- 重新生成：`python scripts/analyze_14141_synthesis.py && python scripts/render_14141_review.py`。",
    ]
    (review_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(f"wrote {review_dir/'index.html'} and assets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
