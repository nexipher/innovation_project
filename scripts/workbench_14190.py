#!/usr/bin/env python3
"""§14.190 compact HTML audit workbench (CPU only).

Shows selected 16/60/200 comparison cases with original/GT/TruFor anomaly/
reliability/PIM panels, A0/A1/A2 (or B0/B1) answers and candidate facts.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from PIL import Image  # noqa: E402
import workbench_14186 as wb  # noqa: E402

EXP = ROOT / "sft_data/prompt_unification_14190_20261224"


def _load(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def _slug(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s))[:120]


def _artifact_path(actual, roots):
    if not actual:
        return None
    p = Path(actual)
    if p.is_absolute():
        return p if p.exists() else None
    for root in roots:
        q = root / actual
        if q.exists():
            return q
    # basename fallback in traces/evidence
    name = Path(actual).name
    for root in roots:
        candidates = list((root / "traces/evidence").glob(f"*/{name}"))
        if candidates:
            return candidates[0]
    return None


def _trace_artifacts(trace, roots):
    out = {}
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        src = str(tok.get("source") or "").lower()
        if "trufor" in src:
            anomaly = conf = None
            lay = tok.get("artifact_layout") or {}
            if isinstance(lay, dict):
                if isinstance(lay.get("anomaly_map"), dict):
                    anomaly = lay["anomaly_map"].get("path")
                if isinstance(lay.get("confidence_map"), dict):
                    conf = lay["confidence_map"].get("path")
            for item in tok.get("artifact_display_map") or []:
                vis = str(item.get("visible") or "")
                if vis.endswith("anomaly_map.png"):
                    anomaly = anomaly or item.get("actual")
                if vis.endswith(("reliability_map.png", "confidence_map.png")):
                    conf = conf or item.get("actual")
            out["trufor"] = {
                "evidence_id": tok.get("evidence_id"),
                "anomaly": _artifact_path(anomaly, roots),
                "reliability": _artifact_path(conf, roots),
                "raw_metric": tok.get("raw_metric"),
                "candidates": tok.get("candidate_regions") or [],
            }
        elif "pim" in src:
            anomaly = None
            lay = tok.get("model_image_layout") or {}
            if isinstance(lay, dict) and isinstance(lay.get("anomaly_map"), dict):
                anomaly = lay["anomaly_map"].get("path")
            for item in tok.get("artifact_display_map") or []:
                vis = str(item.get("visible") or "")
                if vis.endswith("anomaly_map.png"):
                    anomaly = anomaly or item.get("actual")
            out["pim"] = {
                "evidence_id": tok.get("evidence_id"),
                "response": _artifact_path(anomaly, roots),
                "candidates": tok.get("candidate_regions") or [],
            }
    return out


def _tags(row, arms):
    tags = []
    t = row.get("truth_overall")
    v0, v1, v2 = row.get("a0_verdict"), row.get("a1_verdict"), row.get("a2_verdict")
    l0, l1, l2 = row.get("a0_local"), row.get("a1_local"), row.get("a2_local")
    if t == "Real" and v2 == "Fake" and v1 != "Fake":
        tags.append("新增真图误报")
    if t == "Real" and v2 == "Fake":
        tags.append("真图误报")
    if row.get("truth_local") == "Tampered" and l2 == "Tampered" and l1 != "Tampered":
        tags.append("挽回/新增局部检出")
    if row.get("truth_local") == "Tampered" and l1 == "Tampered" and l2 != "Tampered":
        tags.append("局部检出退化")
    if row.get("truth_local") == "Not tampered" and l2 == "Tampered":
        tags.append("局部误报")
    if row.get("overall_correct_a2") and not row.get("local_correct_a2"):
        tags.append("标签正确但定位/局部错误")
    for key in ("loc_bbox_iou", "loc_mask_iou"):
        x, y = row.get(f"{key}_a1"), row.get(f"{key}_a2")
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(y - x) >= 0.1:
            tags.append("定位明显变化")
            break
    if row.get("loc_hit_a1") != row.get("loc_hit_a2"):
        tags.append("定位命中变化")
    if row.get("feedback_turns_a1") != row.get("feedback_turns_a2"):
        tags.append("反馈/结案轮次变化")
    if row.get("validation_failed_a2"):
        tags.append("纠正/校验失败")
    if row.get("a2_local") == "Uncertain" and row.get("truth_local") != "Uncertain":
        tags.append("局部弃权")
    if row.get("a2_verdict") != row.get("a1_verdict") or row.get("a2_local") != row.get("a1_local"):
        tags.append("最终标签变化")
    return tags


def _candidate_rows(trace, arm):
    rows = []
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        for c in tok.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            rows.append({
                "arm": arm, "expert": tok.get("source"),
                "evidence_id": tok.get("evidence_id"),
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "sources": c.get("sources"),
                "mean": c.get("mean_response"),
                "rel": c.get("reliability"),
                "strong": c.get("strong_candidate"),
                "basis": c.get("strength_basis"),
            })
    # unique by (expert, candidate id) preserving
    seen = set(); out = []
    for r in rows:
        key = (r["expert"], r["candidate_id"], tuple(r["bbox"] or []))
        if key in seen:
            continue
        seen.add(key); out.append(r)
    return out[:18]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("16", "60", "200"), default="60")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    stage = args.stage
    out_html = args.out or (EXP / f"workbench_14190_{stage}.html")
    assets = out_html.parent / f"workbench_assets_14190_{stage}"
    assets.mkdir(parents=True, exist_ok=True)
    if stage == "200":
        rows = _load(EXP / "analysis/per_image_200.json", [])
        arms = ("B0", "B1")
    else:
        rows = _load(EXP / f"analysis/per_image_{stage}.json", [])
        arms = ("A0", "A1", "A2")
    manifest_name = {"16": "samples_16_original.json", "60": "samples_60_original.json",
                     "200": "samples_200_abs.json"}[stage]
    if stage == "16":
        manifest_path = ROOT / "sft_data/original_image_context_14185_20261223/manifests" / manifest_name
    elif stage == "60":
        manifest_path = ROOT / "sft_data/original_image_context_14185_20261223/manifests" / manifest_name
    else:
        manifest_path = EXP / "manifests" / manifest_name
    samples = {s["sample_id"]: s for s in (_load(manifest_path, {}).get("samples") or [])}
    # trace/record lookup from merged or arm dirs
    rec_dirs = {}
    if stage == "16":
        rec_dirs = {
            "A0": ROOT / "sft_data/validation_pipeline_14189_20261223/real_compare/A0_16",
            "A1": ROOT / "sft_data/validation_pipeline_14189_20261223/real_compare/A1_16",
            "A2": EXP / "real_compare/A2_16",
        }
    elif stage == "60":
        rec_dirs = {
            "A0": EXP / "analysis/merged/A0_60",
            "A1": EXP / "analysis/merged/A1_60",
            "A2": EXP / "analysis/merged/A2_60",
        }
    else:
        rec_dirs = {
            "B0": EXP / "analysis/merged/B0_200",
            "B1": EXP / "analysis/merged/B1_200",
        }
    records = {}
    for arm, d in rec_dirs.items():
        for r in _load(d / "records.json", []) or []:
            records[(arm, r["sample_id"])] = r
    roots = [ROOT, Path("/root/autodl-tmp/innovation_project_a0_14189"),
             Path("/root/autodl-tmp/innovation_project_a1_14190")]
    placeholder = assets / "_placeholder.jpg"
    wb._placeholder("无可用图片 / 未调用", placeholder)

    selected = []
    for r in rows:
        sid = r["sample_id"]
        tags = _tags(r, arms)
        if not tags and r.get("truth_local") == "Tampered":
            # include all edited cases for localization review
            tags = ["编辑样本定位对照"]
        if not tags:
            continue
        selected.append((r, tags))
    # priority order
    def prio(item):
        r, tags = item
        pri = 0 if any("新增" in t or "退化" in t or "失败" in t for t in tags) else 1
        return (pri, r.get("dataset") or "", r["sample_id"])
    selected.sort(key=prio)
    selected = selected[:120]
    cards = []
    for idx, (r, tags) in enumerate(selected):
        sid = r["sample_id"]
        s = samples.get(sid, {})
        cand_html = []
        ans_html = []
        img_html = []
        for arm in arms:
            rec = records.get((arm, sid)) or {}
            tp = rec.get("trace_path")
            trace = _load(ROOT / tp, {}) if tp and not Path(tp).is_absolute() else _load(tp, {})
            fv = trace.get("final_verdict") or {}
            report = fv.get("report") or rec.get("report") or ""
            verdict = r.get({"A0": "a0_verdict", "A1": "a1_verdict", "A2": "a2_verdict",
                             "B0": "b0_verdict", "B1": "b1_verdict"}.get(arm, "a2_verdict")) or fv.get("verdict")
            local = r.get({"A0": "a0_local", "A1": "a1_local", "A2": "a2_local",
                           "B0": "b0_local", "B1": "b1_local"}.get(arm, "a2_local")) or fv.get("local_manipulation")
            ans_html.append(f'<div class="ans arm-col" data-arm="{arm}"><b>{arm}</b> '
                            f'<span class="v">{html.escape(str(verdict))}</span>/'
                            f'<span class="l">{html.escape(str(local))}</span>'
                            f'<p>{html.escape(str(report)[:520])}</p></div>')
            # candidate table rows per arm (limit for size)
            for c in _candidate_rows(trace, arm):
                cand_html.append(
                    "<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in (
                        c["arm"], c["expert"], c["candidate_id"], c["bbox"],
                        c["sources"], c["mean"], c["rel"], c["strong"])) + "</tr>")
            if arm in ("A1", "A2", "B1") or stage == "16":
                arts = _trace_artifacts(trace, roots)
                # original overlay
                orig_path = s.get("path") or trace.get("image_path")
                orig = wb._load_img(Path(orig_path) if orig_path and Path(orig_path).exists()
                                    else (ROOT / orig_path if orig_path else None))
                mask = None
                if s.get("mask_path"):
                    mask = wb._load_img(Path(s["mask_path"]) if Path(s["mask_path"]).exists()
                                        else ROOT / s["mask_path"])
                regions = fv.get("suspicious_regions") or []
                if orig is not None:
                    color = {"A0": (40, 110, 255), "A1": (255, 80, 40),
                             "A2": (30, 180, 80), "B0": (40, 110, 255),
                             "B1": (255, 80, 40)}.get(arm, (30, 180, 80))
                    ov = wb.render_original_overlay(orig, mask, regions, color, f"{arm} regions")
                    fn = f"{_slug(sid)}_{arm}_orig.jpg"
                    wb._save_thumb(ov, assets / fn)
                    img_html.append(f'<figure class="arm-col" data-arm="{arm}"><img loading="lazy" src="{assets.name}/{fn}"><figcaption>{arm} 原图+GT+可疑区域</figcaption></figure>')
                tf = arts.get("trufor") or {}
                for role, label in (("anomaly", "TruFor 异常图"), ("reliability", "TruFor 可靠性图")):
                    img = wb._load_img(tf.get(role))
                    fn = f"{_slug(sid)}_{arm}_{role}.jpg"
                    if img is not None:
                        wb._save_thumb(img, assets / fn)
                    else:
                        wb._save_thumb(Image.open(placeholder), assets / fn)
                    img_html.append(f'<figure class="arm-col" data-arm="{arm}"><img loading="lazy" src="{assets.name}/{fn}"><figcaption>{arm} {label} {html.escape(str(tf.get("evidence_id") or ""))}</figcaption></figure>')
                pim = arts.get("pim") or {}
                img = wb._load_img(pim.get("response"))
                fn = f"{_slug(sid)}_{arm}_pim.jpg"
                if img is not None:
                    wb._save_thumb(img, assets / fn)
                else:
                    wb._save_thumb(Image.open(placeholder), assets / fn)
                img_html.append(f'<figure class="arm-col" data-arm="{arm}"><img loading="lazy" src="{assets.name}/{fn}"><figcaption>{arm} PIM 响应图 {html.escape(str(pim.get("evidence_id") or "未调用/无"))}</figcaption></figure>')
        tag_html = " ".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
        cards.append(f'''<section class="case" id="{_slug(sid)}" data-dataset="{html.escape(str(r.get("dataset") or ""))}" data-class="{html.escape(str(r.get("class") or r.get("group") or ""))}" data-tags="{html.escape(" ".join(tags))}">
<h2>{idx+1}. {html.escape(sid)} {tag_html}</h2>
<div class="meta">dataset={html.escape(str(r.get("dataset")))} | group/class={html.escape(str(r.get("group") or ""))}/{html.escape(str(r.get("class") or ""))} | truth={html.escape(str(r.get("truth_overall")))}/{html.escape(str(r.get("truth_local")))}</div>
<div class="answers">{''.join(ans_html)}</div>
<div class="figs">{''.join(img_html)}</div>
<details><summary>候选/测量事实（各版本）</summary><table><thead><tr><th>版本</th><th>专家</th><th>候选</th><th>bbox</th><th>来源</th><th>响应</th><th>可靠性</th><th>strong</th></tr></thead><tbody>{''.join(cand_html)}</tbody></table></details>
</section>''')
    datasets = sorted({str(r.get("dataset") or "") for r, _ in selected})
    classes = sorted({str(r.get("class") or r.get("group") or "") for r, _ in selected})
    tags_all = sorted({t for _, ts in selected for t in ts})
    doc = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>§14.190 审核工作台 {stage}</title>
<style>body{{font-family:system-ui,sans-serif;margin:12px;background:#f7f8fa}} .case{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin:12px 0}} h2{{font-size:16px;margin:0 0 6px}} .meta{{color:#555;font-size:12px;margin-bottom:8px}} .tag{{display:inline-block;background:#eef3ff;border:1px solid #bcd; border-radius:4px;padding:1px 6px;font-size:12px;margin-right:4px}} .answers{{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}} .ans{{flex:1;min-width:260px;background:#fafafa;border:1px solid #eee;padding:6px;font-size:13px}} .figs{{display:flex;gap:8px;flex-wrap:wrap}} figure{{margin:0;width:220px;font-size:11px;color:#555}} figure img{{width:100%;border:1px solid #ddd}} table{{border-collapse:collapse;font-size:12px;width:100%}} td,th{{border:1px solid #ddd;padding:3px 5px;text-align:left}} .toolbar{{position:sticky;top:0;background:#fff;padding:8px;border:1px solid #ddd;z-index:10;margin-bottom:10px}} select{{margin-right:10px}} .arm-col.hide{{display:none}}</style></head><body>
<h1>§14.190 审核工作台（stage {stage}，{len(selected)} cases）</h1>
<div class="toolbar">数据集 <select id="ds"><option value="">全部</option>{''.join(f'<option>{html.escape(d)}</option>' for d in datasets)}</select>
类别 <select id="cls"><option value="">全部</option>{''.join(f'<option>{html.escape(c)}</option>' for c in classes)}</select>
类型 <select id="tag"><option value="">全部</option>{''.join(f'<option>{html.escape(t)}</option>' for t in tags_all)}</select>
版本 <select id="ver"><option value="">全部列显示</option>{''.join(f'<option>{a}</option>' for a in arms)}</select>
<span id="count"></span></div>
<main>{''.join(cards)}</main>
<script>
function apply(){{const ds=dsEl.value,cl=clsEl.value,tg=tagEl.value,ver=verEl.value;let n=0;
 for(const c of document.querySelectorAll('.case')){{
  const ok=(!ds||c.dataset.dataset===ds)&&(!cl||c.dataset.class===cl)&&(!tg||c.dataset.tags.split(' ').includes(tg));
  c.style.display=ok?'':'none'; if(ok)n++;
  for(const el of c.querySelectorAll('.arm-col')){{
   el.classList.toggle('hide', !!ver && el.dataset.arm!==ver);
  }}
 }}
 countEl.textContent='显示 '+n+' 条';}}
const dsEl=document.getElementById('ds'),clsEl=document.getElementById('cls'),tagEl=document.getElementById('tag'),verEl=document.getElementById('ver'),countEl=document.getElementById('count');
for(const el of [dsEl,clsEl,tagEl,verEl]) el.addEventListener('change',apply); apply();
</script></body></html>'''
    out_html.write_text(doc, encoding="utf-8")
    print(f"workbench {out_html} cases={len(selected)} assets={assets}")


if __name__ == "__main__":
    main()
