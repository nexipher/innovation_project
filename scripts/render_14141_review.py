#!/usr/bin/env python3
"""§14.141 follow-up: render local HTML review workbench for v1 → v2
independent synthesis comparison (frozen verdict, original image, expert
evidence, v1 vs v2 synthesis, checks), using relative assets only."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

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
    return p if p.is_absolute() else ROOT / p


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _safe_part(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value or "x"))[:80]


def _tool_label(token: dict) -> str:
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
    seen, order = {}, []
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
        strength = candidate_strength_assessment(cand).get("per_source") or {}
        rows = []
        for source in sources:
            data = per.get(source) if isinstance(per.get(source), dict) else {}
            if not data and sources == [source]:
                data = cand
            mean = data.get("mean_response")
            rel = data.get("reliability")
            rows.append({
                "source": source,
                "label": {"trufor": "TruFor", "pim": "PIM"}.get(source, source),
                "bbox": data.get("bbox_normalized_1000"),
                "mean_response": mean,
                "response_band": local_response_band(mean),
                "reliability": rel,
                "reliability_band": reliability_band(rel) if source == "trufor" else None,
                "strong_candidate": (strength.get(source) or {}).get("strong_candidate"),
                "strength_basis": (strength.get(source) or {}).get("strength_basis"),
            })
        out.append({
            "candidate_id": cand.get("candidate_id"),
            "bbox": cand.get("bbox_normalized_1000"),
            "sources": sources,
            "area_fraction": cand.get("area_fraction"),
            "per_source": rows,
            "overlap": cand.get("overlap"),
        })
    return out


def _copy_assets(idx: int, record: dict, trace: dict, review_dir: Path) -> dict:
    assets = review_dir / "assets"
    originals = assets / "originals"
    evidence_dir = assets / "evidence" / f"{idx:02d}"
    originals.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    raw_src = _resolve_actual(record.get("path") or "")
    raw_rel = None
    if raw_src.exists():
        suffix = raw_src.suffix.lower() or ".jpg"
        raw_dst = originals / f"{idx:02d}{suffix}"
        shutil.copyfile(raw_src, raw_dst)
        raw_rel = raw_dst.relative_to(review_dir).as_posix()
    visible_to_actual = {}
    for token in trace.get("evidence_chain") or []:
        for disp in token.get("artifact_display_map") or []:
            if isinstance(disp, dict) and disp.get("visible"):
                visible_to_actual[disp["visible"]] = disp.get("actual")
    images = []
    for order, spec in enumerate(record.get("synthesis_images") or [], 1):
        visible = spec.get("visible_path")
        if spec.get("role") == "original" or visible == "original_image":
            images.append({**spec, "local_path": raw_rel, "copied": bool(raw_rel)})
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


def _findings_html(findings: List[dict], jargon: dict, ops: list, label: str,
                   semantic: dict | None = None) -> str:
    parts = [f"<h4>{label}</h4>"]
    relevant = [f for f in findings if f.get("kind") != "summary_signal"]
    if relevant:
        items = []
        for f in relevant:
            sev = f.get("severity", "info")
            matches = f.get("matches")
            extra = (f"<div class='muted'>匹配：<code>{_esc(json.dumps(matches, ensure_ascii=False))}</code></div>"
                     if matches else "")
            items.append(
                f"<li class='finding {_esc(sev)}'><span class='badge {_esc(sev)}'>{_esc(sev)}</span> "
                f"<code>{_esc(f.get('kind'))}</code>：{_esc(f.get('message'))}{extra}</li>")
        parts.append(f"<ul class='findings'>{''.join(items)}</ul>")
    else:
        parts.append("<p class='ok'>自动检查缺陷/警告：无（仅记录级摘要）</p>")
    if jargon:
        chunks = "；".join(
            f"<code>{_esc(k)}</code>: {_esc(json.dumps(v, ensure_ascii=False))}"
            for k, v in sorted(jargon.items()))
        parts.append(f"<p class='finding'><span class='badge warning'>术语</span> {chunks}</p>")
    else:
        parts.append("<p class='ok'>内部编号/坐标/控制器字段/系统口径术语：0</p>")
    if ops:
        ctx = "；".join(_esc(x.get("context")) for x in ops[:4])
        parts.append(f"<p class='finding'><span class='badge warning'>操作推断</span> {ctx}</p>")
    else:
        parts.append("<p class='ok'>具体编辑操作推断（添加/替换/重绘/拼接/微调等）：0</p>")
    if semantic:
        parts.append("<p class='finding'><span class='badge warning'>语义提示</span> "
                     + _esc(json.dumps(semantic, ensure_ascii=False)) + "</p>")
    else:
        parts.append("<p class='ok'>标签/证据语义自动检查：无异常</p>")
    return "\n".join(parts)


def _metrics_text(rec: dict) -> str:
    return (
        f"状态 {rec.get('synthesis_status')} · {rec.get('synthesis_elapsed_s')}s · "
        f"input {rec.get('synthesis_input_tokens')} / generated {rec.get('synthesis_generated_tokens')} tokens · "
        f"truncated={rec.get('synthesis_truncated')} · 调用 {rec.get('synthesis_call_attempts')} 次 · "
        f"冻结字段保持={rec.get('synthesis_frozen_fields_preserved')} · "
        f"证据链保持={rec.get('synthesis_evidence_chain_preserved')}")


def _render_measurements(record: dict, trace: dict, frozen: dict) -> str:
    rows = []
    rows.append(("冻结总体 / 局部", f"{frozen.get('verdict')} / {frozen.get('local_manipulation')}"))
    rows.append(("把握程度 certainty", frozen.get("certainty")))
    rows.append(("PROBE 原始分数", record.get("probe_score")))
    rows.append(("TruFor 图级原始分数", record.get("trufor_score")))
    rows.append(("PIM 已调用", "是" if record.get("pim_called") else "否"))
    rows.append(("PIM map_stats", record.get("pim_map_stats")))
    rows.append(("PIM 请求区检查", record.get("pim_region_check")))
    rows.append(("evidence_check", frozen.get("evidence_check_status")))
    kv = []
    for k, v in rows:
        if isinstance(v, (dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        kv.append(f"<tr><th>{_esc(k)}</th><td><code>{_esc(v)}</code></td></tr>")
    parts = ["<table class='kv'>" + "".join(kv) + "</table>"]

    ev_rows = []
    for token in trace.get("evidence_chain") or []:
        stats = token.get("map_stats") or {}
        ev_rows.append(
            f"<tr><td>{_esc(_tool_label(token))}</td>"
            f"<td><code>{_esc(token.get('evidence_id'))}</code></td>"
            f"<td>{_esc(token.get('raw_metric'))}</td>"
            f"<td><code>{_esc(json.dumps(stats, ensure_ascii=False))}</code></td>"
            f"<td>{_esc(token.get('phenomenon'))}</td></tr>")
    if ev_rows:
        parts.append(
            "<h4>专家实际测量</h4><table class='grid'><thead><tr>"
            "<th>工具</th><th>证据</th><th>raw_metric</th><th>map_stats</th><th>现象</th>"
            "</tr></thead><tbody>" + "".join(ev_rows) + "</tbody></table>")

    cands = _candidate_summary(trace)
    if cands:
        blocks = []
        for c in cands:
            ps = []
            for row in c["per_source"]:
                rel = row.get("reliability")
                rel_txt = (
                    f"可靠性 {rel}（{row.get('reliability_band') or '—'}）"
                    if row.get("source") == "trufor" else "无独立可靠性图")
                ps.append(
                    f"<li>{_esc(row['label'])} 自有区域：bbox <code>{_esc(row['bbox'])}</code>，"
                    f"响应 {_esc(row['mean_response'])}（{_esc(row['response_band'])}），"
                    f"{_esc(rel_txt)}，强候选={'是' if row['strong_candidate'] else '否'}"
                    f"；依据：{_esc(row['strength_basis'])}</li>")
            overlap = c.get("overlap") or {}
            ov = ""
            if isinstance(overlap, dict) and overlap:
                ov = (
                    f"<br><span class='muted'>重叠：bbox "
                    f"{_esc(overlap.get('bbox_normalized_1000'))}，mask_iou "
                    f"{_esc(overlap.get('mask_iou'))}，TruFor 均可靠性 "
                    f"{_esc(overlap.get('trufor_reliability_mean'))}</span>")
            blocks.append(
                f"<li><b>{_esc(c.get('candidate_id'))}</b> bbox "
                f"<code>{_esc(c.get('bbox'))}</code>，来源 "
                f"{_esc('、'.join(c.get('sources') or []))}，面积占比 "
                f"{_esc(c.get('area_fraction'))}<ul>{''.join(ps)}</ul>{ov}</li>")
        parts.append("<h4>冻结调查的候选区域（内部归属核对）</h4>"
                     "<ul class='tight'>" + "".join(blocks) + "</ul>")

    regions = frozen.get("suspicious_regions") or []
    if regions:
        rr = []
        for idx, reg in enumerate(regions, 1):
            if isinstance(reg, dict):
                rr.append(
                    f"<tr><td>区域{idx}</td><td><code>{_esc(reg.get('bbox'))}</code></td>"
                    f"<td>{_esc(reg.get('reason') or reg.get('description'))}</td>"
                    f"<td><code>{_esc(reg.get('evidence'))}</code></td></tr>")
        parts.append("<h4>冻结 suspicious_regions</h4>"
                     "<table class='grid'><thead><tr><th>区域</th><th>bbox</th>"
                     "<th>reason</th><th>证据归属</th></tr></thead><tbody>"
                     + "".join(rr) + "</tbody></table>")
    else:
        parts.append("<h4>冻结 suspicious_regions</h4><p class='muted'>无</p>")
    return "\n".join(parts)


def _render_panel(idx: int, item: dict, r1: dict, r2: dict, trace: dict,
                  assets: dict) -> str:
    frozen = item["frozen"]
    b, a = item["before"], item["after"]
    comp = item["comparison"]
    raw_html = (f"<img class='raw' src='{_esc(assets['raw_image'])}' alt='原图'>"
                if assets["raw_image"] else "<p class='muted'>原图不存在</p>")
    cards = []
    for img in assets["images"]:
        local = img.get("local_path")
        if not local:
            continue
        caption = img.get("caption") or img.get("role") or "证据图"
        cards.append(
            f"<figure class='evidence-img'><img src='{_esc(local)}' alt='{_esc(caption)}'>"
            f"<figcaption><b>{_esc(caption)}</b></figcaption></figure>")
    evidence_html = ("<div class='img-grid'>" + "".join(cards) + "</div>"
                     if cards else "<p class='muted'>未复制到专家证据图</p>")
    residual = []
    if not a["within_200_400_cjk"]:
        residual.append(f"v2 中文字符 {a['cjk_chars']}（目标 200–400）")
    if not a["numeric_coverage"]["local_reliability_numeric_present"]:
        residual.append("v2 未见局部可靠性数字")
    if not a["numeric_coverage"]["local_response_numeric_present"]:
        residual.append("v2 未见局部响应数字")
    flags_html = "".join(
        f"<span class='chip warn'>{_esc(x)}</span>" for x in residual)
    context_text = r2.get("synthesis_context_text") or ""
    prompt_text = r2.get("synthesis_prompt_text") or ""
    raw_out = r2.get("synthesis_raw_output") or ""
    return f"""
<section class='sample-panel' id='sample-{idx}' data-idx='{idx}'>
  <header class='sample-head'>
    <div><span class='idx'>#{idx:02d}</span> <code>{_esc(item['sample_id'])}</code>
      <span class='chips'>
        <span class='chip'>{_esc(item['dataset'])}</span>
        <span class='chip'>feature: {_esc(item.get('variant'))}</span>
        {flags_html}
      </span>
    </div>
    <div class='label-row'>
      <span class='label-box truth'>真值：<b>{_esc(item['truth'].get('label'))} / {_esc(item['truth'].get('local_manipulation'))}</b></span>
      <span class='label-box frozen'>冻结裁决：<b>{_esc(frozen.get('verdict'))} / {_esc(frozen.get('local_manipulation'))}</b> · certainty={_esc(frozen.get('certainty'))}</span>
      <span class='label-box {'right' if frozen.get('evidence_check_status') == 'pass' else 'wrong'}'>evidence_check={_esc(frozen.get('evidence_check_status'))}</span>
      <span class='label-box right'>冻结字段保持={_esc(item.get('frozen_preserved'))}</span>
    </div>
  </header>

  <div class='synthesis-compare'>
    <div class='synth-col old'>
      <h3>V2 独立 synthesis（上一版）</h3>
      <div class='synth-text'>{_esc(b.get('synthesis') or '（空）')}</div>
      <p class='muted'>{_esc(b.get('cjk_chars'))} 中文字符 / {_esc(b.get('chars'))} chars · {_esc(_metrics_text(r1))}</p>
    </div>
    <div class='synth-col new'>
      <h3>V3 独立 synthesis（报告层修复后）</h3>
      <div class='synth-text'>{_esc(a.get('synthesis') or '（空）')}</div>
      <p class='muted'>{_esc(a.get('cjk_chars'))} 中文字符 / {_esc(a.get('chars'))} chars · {_esc(_metrics_text(r2))}</p>
    </div>
  </div>

  <div class='two-col'>
    <div class='card'>
      <h3>原图</h3>
      {raw_html}
    </div>
    <div class='card'>
      <h3>专家证据图（v2 独立 synthesis 实际输入的图片）</h3>
      {evidence_html}
    </div>
  </div>

  <div class='card'>
    <h3>冻结裁决 / reason / report</h3>
    <p><b>最终 reasoning：</b>{_esc(frozen.get('reasoning') or '（未提供）')}</p>
    <p><b>report：</b>{_esc(frozen.get('report') or '（空）')}</p>
  </div>

  <div class='card'>
    <h3>专家测量 / 候选区域归属 / 冻结 suspicious_regions</h3>
    {_render_measurements(r2, trace, frozen)}
  </div>

  <div class='findings-two'>
    <div class='card'>{_findings_html(a.get('findings') or [], a.get('jargon_hits') or {}, a.get('positive_operation_claims') or [], 'V3 自动检查', a.get('semantic_checks') or {})}</div>
    <div class='card'>{_findings_html(b.get('findings') or [], b.get('jargon_hits') or {}, b.get('positive_operation_claims') or [], 'V2 自动检查（对照）', b.get('semantic_checks') or {})}</div>
  </div>

  <div class='card'>
    <h3>V3 实际输入上下文、提示词、原始输出</h3>
    <details><summary>context_text（自然化后的最终有效信息上下文）</summary><pre class='raw-text'>{_esc(context_text)}</pre></details>
    <details><summary>prompt_text（聊天模板后完整输入）</summary><pre class='raw-text'>{_esc(prompt_text)}</pre></details>
    <details><summary>raw_output / 状态</summary><pre class='raw-text'>{_esc(raw_out)}</pre></details>
  </div>
</section>"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis-dir", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/analysis_v3"))
    parser.add_argument("--v1", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v2/records.json"))
    parser.add_argument("--v2", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v3/records.json"))
    parser.add_argument("--review-dir", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/review"))
    args = parser.parse_args()
    analysis_dir = args.analysis_dir.resolve()
    review_dir = args.review_dir.resolve()
    review_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("originals", "evidence"):
        target = review_dir / "assets" / sub
        if target.exists():
            shutil.rmtree(target)
    comparison = _read_json(analysis_dir / "comparison.json")
    summary = _read_json(analysis_dir / "summary.json")
    r1_by = {r["sample_id"]: r for r in _read_json(args.v1)}
    r2_by = {r["sample_id"]: r for r in _read_json(args.v2)}

    sidebar, panels = [], []
    for loop_idx, item in enumerate(comparison, 1):
        idx = int(item.get("representative_index") or loop_idx)
        sid = item["sample_id"]
        r1, r2 = r1_by.get(sid, {}), r2_by.get(sid, {})
        trace = _trace_for(r1)
        assets = _copy_assets(idx, r2, trace, review_dir)
        a = item["after"]
        residual = (not a["within_200_400_cjk"]
                    or not a["numeric_coverage"]["local_reliability_numeric_present"]
                    or not a["numeric_coverage"]["local_response_numeric_present"])
        sidebar.append(
            f"<button class='nav-item' data-target='sample-{idx}' "
            f"data-flagged='{1 if residual else 0}'>"
            f"<span class='nav-idx'>{idx:02d}</span>"
            f"<span class='nav-main'><span class='nav-ds'>{_esc(item['dataset'])}</span>"
            f"<code class='nav-sid'>{_esc(sid)}</code>"
            f"<span class='nav-labels'>冻结 {_esc(item['frozen'].get('verdict'))}/"
            f"{_esc(item['frozen'].get('local_manipulation'))} · V3 {a['cjk_chars']} 字 · "
            f"defect {a['finding_counts'].get('defect', 0)}/warning {a['finding_counts'].get('warning', 0)}</span></span>"
            f"{('<span class=dot></span>' if residual else '')}</button>")
        panels.append(_render_panel(idx, item, r1, r2, trace, assets))

    sv1 = summary.get("v2") or summary.get("before_v1") or {}
    sv2 = summary.get("v3") or summary.get("after_v2") or {}
    rr = summary.get("rerun_026_original_full_deep") or {}
    if not rr:
        prev_summary = analysis_dir.parent / "analysis_v2" / "summary.json"
        if prev_summary.exists():
            rr = _read_json(prev_summary).get("rerun_026_original_full_deep") or {}
    cards = [
        ("样本 / 架构", "12 张冻结裁决复用；调查不重跑 · 冻结后单次独立 synthesis（1024 tokens，无 Parser/重试/截断）"),
        ("中文字符均值", f"V2 {sv1['avg_cjk']}（{sv1['min_cjk']}–{sv1['max_cjk']}） → V3 {sv2['avg_cjk']}（{sv2['min_cjk']}–{sv2['max_cjk']}，200–400 内 {sv2['within_200_400_cjk']}/12）"),
        ("系统术语/内部编号泄漏", f"V2 {sv1['jargon_affected_samples']}/12 → V3 {sv2['jargon_affected_samples']}/12"),
        ("具体编辑操作推断", f"V2 {len(sv1.get('positive_operation_claim_samples', []))}/12 → V3 {len(sv2.get('positive_operation_claim_samples', []))}/12"),
        ("自动检查 defect / warning", f"V2 {sv1['defect_total']} / {sv1['warning_total']} → V3 {sv2['defect_total']} / {sv2['warning_total']}"),
        ("语义检查命中样本", f"V2 {sv1.get('semantic_issue_samples', [])} → V3 {sv2.get('semantic_issue_samples', [])}"),
        ("synthesis 生成耗时", f"V2 {sv1['elapsed_total_s']}s（均 {sv1['elapsed_avg_s']}s）→ V3 {sv2['elapsed_total_s']}s（均 {sv2['elapsed_avg_s']}s）"),
        ("冻结字段保持", f"{sv2['frozen_preserved']}（12/12 冻结裁决/证据复用）"),
        ("026 original 完整深判复跑", f"evidence_check {rr.get('old_evidence_check_status')} → {rr.get('new_evidence_check_status')}；冻结裁决 "
                                    f"{rr.get('new_verdict')}/{rr.get('new_local')} 不变"),
    ]
    cards_html = "".join(
        f"<div class='stat'><div class='stat-k'>{_esc(k)}</div><div class='stat-v'>{_esc(v)}</div></div>"
        for k, v in cards)

    rerun_html = ""
    if rr:
        old_f = rr.get("old_findings") or []
        new_f = rr.get("new_findings") or []
        old_f_txt = json.dumps(old_f, ensure_ascii=False, indent=2)
        rerun_html = f"""
<div class='card rerun'>
  <h3>026 original 完整深判复跑：同区证据引用检查修复验证</h3>
  <p>旧记录 evidence_check=<b>{_esc(rr.get('old_evidence_check_status'))}</b>
     （findings {len(old_f)}：把相邻 PIM 独立候选误绑定为 TruFor+PIM 同区共同支持）→
     新记录 evidence_check=<b>{_esc(rr.get('new_evidence_check_status'))}</b>
     （findings {len(new_f)}）。冻结裁决与调查路径未变：
     {_esc(rr.get('old_verdict'))}/{_esc(rr.get('old_local'))}（certainty={_esc(rr.get('old_certainty'))}）→
     {_esc(rr.get('new_verdict'))}/{_esc(rr.get('new_local'))}（certainty={_esc(rr.get('new_certainty'))}）。</p>
  <p class='muted'>调查 {_esc(rr.get('investigation_elapsed_s'))}s + 独立 synthesis {_esc(rr.get('synthesis_elapsed_s'))}s
     = 总 {_esc(rr.get('total_elapsed_s'))}s；synthesis {_esc(rr.get('synthesis_status'))}，
     generated_tokens={_esc(rr.get('synthesis_generated_tokens'))}，
     冻结字段保持={_esc(rr.get('frozen_fields_preserved'))}，证据链保持={_esc(rr.get('evidence_chain_preserved'))}。</p>
  <details><summary>旧 evidence_check findings（已修复的误报）</summary><pre class='raw-text'>{_esc(old_f_txt)}</pre></details>
  <div class='synth-col new'><h4>复跑的新独立 synthesis</h4><div class='synth-text'>{_esc(rr.get('synthesis') or '')}</div></div>
</div>"""

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>§14.141 报告层修复：独立 synthesis V2 → V3 审核工作台</title>
<style>
:root {{ --bg:#f5f7fb; --card:#fff; --ink:#1d2433; --muted:#667085; --line:#dde3ec;
  --accent:#3157d8; --ok:#0f7b4b; --warn:#b25e09; --bad:#b42318; --chip:#eef2ff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.55 -apple-system,
  BlinkMacSystemFont,"Segoe UI","Noto Sans CJK SC","Microsoft YaHei",sans-serif; }}
.top {{ padding:18px 24px 10px; background:linear-gradient(120deg,#16213e,#24407a); color:#fff; }}
.top h1 {{ margin:0 0 6px; font-size:20px; }}
.top p {{ margin:0; color:#cfd8ef; font-size:12px; }}
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:8px;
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
.dot {{ width:9px; height:9px; border-radius:50%; display:inline-block; background:var(--warn); }}
main {{ padding:16px 20px 60px; min-width:0; }}
.sample-panel {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
  padding:16px; margin-bottom:18px; display:none; }}
.sample-panel.active {{ display:block; }}
.sample-head {{ display:flex; flex-direction:column; gap:8px; margin-bottom:12px; }}
.sample-head code {{ font-size:12px; word-break:break-all; }}
.idx {{ font-size:18px; font-weight:800; color:var(--accent); }}
.chips {{ display:inline-flex; gap:5px; flex-wrap:wrap; margin-left:8px; }}
.chip {{ font-size:11px; background:var(--chip); padding:1px 6px; border-radius:999px; }}
.chip.warn {{ background:#fff3e0; color:var(--warn); }} .chip.bad {{ background:#fdecea; color:var(--bad); }}
.label-row {{ display:flex; gap:8px; flex-wrap:wrap; }}
.label-box {{ padding:5px 9px; border-radius:8px; border:1px solid var(--line); font-size:13px; }}
.label-box.truth {{ background:#f8fafc; }}
.label-box.frozen {{ background:#f3f6ff; border-color:#b9cff5; }}
.label-box.right {{ background:#eaf8f0; border-color:#abdcbf; }}
.label-box.wrong {{ background:#fdecea; border-color:#f0b4ae; }}
.two-col {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
.card {{ border:1px solid var(--line); border-radius:10px; padding:12px; margin:12px 0; overflow:auto; }}
.card.rerun {{ border-color:#b9cff5; background:#f7faff; }}
.card h3 {{ margin:0 0 8px; font-size:15px; }}
.card h4 {{ margin:12px 0 5px; font-size:13px; }}
img.raw {{ max-width:100%; max-height:420px; border:1px solid var(--line); border-radius:6px;
  display:block; }}
.img-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:10px; }}
.evidence-img {{ margin:0; border:1px solid var(--line); border-radius:8px; padding:6px; background:#fbfdff; }}
.evidence-img img {{ width:100%; max-height:260px; object-fit:contain; display:block; background:#f2f4f7; }}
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
  <h1>§14.141 报告层修复审核工作台：独立 synthesis V2 → V3</h1>
  <p>12 张冻结裁决/原图/专家证据复用；仅重生成 V3 独立 synthesis（Qwen3-VL-8B-Instruct Base · BF16 · greedy · non-thinking ·
  1024 tokens · 无 Parser/重试/截断）。页面展示原图、专家证据图、冻结裁决、V2/V3 独立 synthesis 并排全文、自动检查/语义提示与耗时；所有资源相对路径。</p>
</div>
<div class="stats">{cards_html}</div>
<div class="layout">
  <aside>
    <div class="filters">
      <button data-filter="all" class="active">全部 12</button>
      <button data-filter="flagged">V3 残留问题</button>
    </div>
    {''.join(sidebar)}
  </aside>
  <main>
    {rerun_html}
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
    readme = [
        "# §14.141 报告层修复审核工作台（V2 → V3 独立 synthesis）",
        "",
        "- 入口：`review/index.html`（浏览器直接打开；图片均使用相对路径 `assets/...`，无外部依赖）。",
        "- 覆盖 12 张样本；上一版 V2 synthesis 来自 `synthesis_v2/records.json`，本阶段 V3 来自 `synthesis_v3/records.json`，冻结裁决/证据未重跑。",
        "- 页面内容：原图、专家证据图、冻结裁决与 reasoning/report、专家测量与候选区域归属、",
        "  V2/V3 独立 synthesis 并排全文、自动检查/术语/操作推断/语义检查对照、耗时，以及 026 original 完整深判复跑验证。",
        "- 重新生成：`python scripts/compare_synthesis_v3_14141.py && python scripts/render_14141_review.py`。",
    ]
    (review_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(f"wrote {review_dir/'index.html'} and assets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
