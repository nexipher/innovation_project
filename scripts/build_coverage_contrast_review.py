#!/usr/bin/env python3
"""Render one review page for the coverage-contrast candidate batch."""

from __future__ import annotations

import html
import json
import os
import shutil
from pathlib import Path

import cv2
import numpy as np

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/sft_deep_local_20261202/coverage_contrast"
NORMALIZED = BASE / "train_normalized"
REVIEW = BASE / "review"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _copy(src_rel: str, dest: Path) -> str:
    src = ROOT / src_rel
    if not src.is_file():
        raise SystemExit(f"missing asset: {src}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return str(dest.relative_to(REVIEW))


def _overlay(image_rel: str, mask_rel: str, dest: Path) -> str:
    image = cv2.imread(str(ROOT / image_rel))
    mask = cv2.imread(str(ROOT / mask_rel), cv2.IMREAD_GRAYSCALE)
    if image is None or mask is None:
        raise SystemExit(f"cannot read overlay inputs: {image_rel} {mask_rel}")
    if mask.shape != image.shape[:2]:
        mask = cv2.resize(mask, (image.shape[1], image.shape[0]),
                          interpolation=cv2.INTER_NEAREST)
    red = np.zeros_like(image)
    red[:, :, 2] = 255
    overlay = np.where((mask > 0)[..., None], red, image)
    out = cv2.addWeighted(image, 0.62, overlay, 0.38, 0)
    ys, xs = np.where(mask > 0)
    if len(xs):
        cv2.rectangle(out, (int(xs.min()), int(ys.min())),
                      (int(xs.max()), int(ys.max())), (0, 255, 255), 2)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest), out)
    return str(dest.relative_to(REVIEW))


def _assistant_turns(trace: dict) -> list[str]:
    return [turn.get("value", "") for turn in trace["conversations"]
            if turn.get("from") == "gpt"]


def _final_verdict(text: str) -> dict:
    marker = "<verdict>"
    if marker not in text:
        return {}
    rest = text.split(marker, 1)[1]
    if "</verdict>" in rest:
        rest = rest.split("</verdict>", 1)[0]
    start = rest.find("{")
    if start < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(rest[start:])
    except ValueError:
        return {}
    return obj if isinstance(obj, dict) else {}


def main() -> int:
    if REVIEW.exists():
        shutil.rmtree(REVIEW)
    (REVIEW / "assets").mkdir(parents=True)
    manifest = _load(BASE / "manifest.json")["samples"]
    records = {row["sample_id"]: row for row in _load(BASE / "records.json")}
    audit = {row["sample_id"]: row for row in _load(BASE / "mask_audit.json")["samples"]}
    cards = []
    for sample in manifest:
        sid = sample["sample_id"]
        short = sample["short_id"]
        normalized_trace_path = NORMALIZED / "traces" / f"{sid}.json"
        trace_path = (normalized_trace_path if normalized_trace_path.is_file()
                      else ROOT / records[sid]["trace_path"])
        trace = _load(trace_path)
        turns = _assistant_turns(trace)
        has_pim = "pim" in records[sid]["call_order"]
        decision = turns[1] if has_pim else turns[1]
        verdict = _final_verdict(turns[-1])
        dest = REVIEW / "assets" / f"{short}_{sid}"
        assets = {
            "input": _copy(sample["path"], dest / "input.jpg"),
            "mask_overlay": _overlay(sample["path"], sample["mask_path"],
                                     dest / "mask_overlay.png"),
        }
        tool_turns = [turn for turn in trace["conversations"]
                      if turn.get("from") == "user" and turn.get("image_paths")]
        # First tool turn = TruFor, second (when present) = PIM.
        for turn in tool_turns:
            names = [os.path.basename(p) for p in turn["image_paths"]]
            if any("model_anomaly_map" in n for n in names):
                if "trufor_anomaly" not in assets:
                    assets["trufor_original"] = _copy(
                        next(p for p in turn["image_paths"]
                             if "model_original_crop" in p),
                        dest / "trufor_original.png")
                    assets["trufor_anomaly"] = _copy(
                        next(p for p in turn["image_paths"]
                             if "model_anomaly_map" in p),
                        dest / "trufor_anomaly.png")
                    assets["trufor_confidence"] = _copy(
                        next(p for p in turn["image_paths"]
                             if "model_confidence_map" in p),
                        dest / "trufor_confidence.png")
                else:
                    assets["pim_anomaly"] = _copy(
                        next(p for p in turn["image_paths"]
                             if "model_anomaly_map" in p),
                        dest / "pim_anomaly.png")
        a = audit[sid]
        cards.append({
            "sample": sample,
            "record": records[sid],
            "trace": os.path.relpath(trace_path, REVIEW),
            "assets": assets,
            "decision": decision,
            "verdict": verdict,
            "audit": a,
            "has_pim": has_pim,
        })

    rows = []
    for card in cards:
        s = card["sample"]
        a = card["audit"]
        pim = a.get("pim")
        pim_high = f"{pim['high_fraction']:.1%}" if pim else "—"
        pim_recall = f"{pim['mask_recall']:.1%}" if pim else "—"
        rows.append(
            "<tr>"
            f"<td><b>{html.escape(s['short_id'])}</b></td>"
            f"<td><code>{html.escape(s['sample_id'])}</code></td>"
            f"<td>{'调用 PIM' if card['has_pim'] else '结案不调 PIM'}</td>"
            f"<td>{a['trufor']['score']:.4f}</td>"
            f"<td>{a['trufor']['high_fraction']:.1%}</td>"
            f"<td>{a['trufor']['confidence_mean']:.3f}</td>"
            f"<td>{a['trufor']['mask_recall']:.1%}</td>"
            f"<td>{pim_high}</td>"
            f"<td>{pim_recall}</td>"
            f"<td>{'Tampered' if card['verdict'].get('local_manipulation') == 'Tampered' else '—'}</td>"
            "</tr>")

    blocks = []
    for card in cards:
        s = card["sample"]
        a = card["audit"]
        pim = a.get("pim")
        images = [
            ("原图（q95）", card["assets"]["input"]),
            ("TruFor 原图裁剪", card["assets"]["trufor_original"]),
            ("TruFor 异常图", card["assets"]["trufor_anomaly"]),
            ("TruFor 可靠性图", card["assets"]["trufor_confidence"]),
        ]
        if "pim_anomaly" in card["assets"]:
            images.append(("PIM 异常图", card["assets"]["pim_anomaly"]))
        images.append(("掩码叠加（仅审核）", card["assets"]["mask_overlay"]))
        image_html = "".join(
            f'<figure><a href="{html.escape(path)}"><img src="{html.escape(path)}" '
            f'alt="{html.escape(label)}"></a><figcaption>{html.escape(label)}</figcaption></figure>'
            for label, path in images)
        verdict_text = json.dumps(card["verdict"], ensure_ascii=False, indent=2)
        blocks.append(f"""
<section class="card">
  <div class="card-head">
    <div><span class="badge">{html.escape(s['short_id'])}</span>
      <code>{html.escape(s['sample_id'])}</code></div>
    <div class="tag">{'调用 PIM' if card['has_pim'] else '结案不调 PIM'} · 待审核</div>
  </div>
  <div class="metrics">
    <span>TruFor score <b>{a['trufor']['score']:.4f}</b></span>
    <span>高响应 <b>{a['trufor']['high_fraction']:.1%}</b></span>
    <span>可靠性均值 <b>{a['trufor']['confidence_mean']:.3f}</b></span>
    <span>低可靠 <b>{a['trufor']['low_confidence_fraction']:.1%}</b></span>
    <span>掩码 recall <b>{a['trufor']['mask_recall']:.1%}</b></span>
    {f"<span>PIM 高响应 <b>{pim['high_fraction']:.1%}</b></span><span>PIM 掩码 recall <b>{pim['mask_recall']:.1%}</b></span>" if pim else ""}
  </div>
  <div class="gallery">{image_html}</div>
  <div class="textgrid">
    <div><h3>候选理由 / 动作</h3><pre>{html.escape(card['decision'])}</pre></div>
    <div><h3>最终分项</h3><pre>{html.escape(verdict_text)}</pre></div>
  </div>
  <p class="note">掩码与 IoU 只用于离线核对位置，不进入对话或训练文本。轨迹：
    <a href="{html.escape(card['trace'])}">{html.escape(os.path.basename(card['trace']))}</a>
  </p>
</section>""")

    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>深判覆盖对照轨迹审核</title>
<style>
:root {{ --ink:#1d2733; --muted:#5b6b7c; --line:#d8e0ea; --accent:#0b6bcb; --bg:#f6f8fb; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans SC",sans-serif; }}
main {{ max-width:1180px; margin:0 auto; padding:28px 20px 60px; }}
h1 {{ font-size:26px; margin:0 0 6px; }}
h2 {{ font-size:19px; margin:28px 0 10px; }}
p.lead {{ color:var(--muted); margin:0 0 18px; }}
table {{ width:100%; border-collapse:collapse; background:white; border:1px solid var(--line); }}
th,td {{ padding:8px 9px; border-bottom:1px solid var(--line); text-align:left; font-size:13px; }}
th {{ background:#eef3f9; white-space:nowrap; }}
.card {{ background:white; border:1px solid var(--line); border-radius:10px; padding:16px; margin:16px 0; }}
.card-head {{ display:flex; justify-content:space-between; gap:12px; align-items:center; flex-wrap:wrap; }}
.badge {{ display:inline-block; background:var(--accent); color:white; border-radius:5px; padding:2px 7px; font-weight:700; margin-right:8px; }}
.tag {{ color:#8a5a00; background:#fff3d6; border:1px solid #f0d28c; padding:3px 8px; border-radius:999px; font-size:12px; }}
.metrics {{ display:flex; flex-wrap:wrap; gap:8px 16px; margin:12px 0; color:var(--muted); font-size:13px; }}
.metrics b {{ color:var(--ink); }}
.gallery {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; }}
figure {{ margin:0; background:#fbfcfe; border:1px solid var(--line); border-radius:6px; padding:6px; }}
figure img {{ width:100%; height:150px; object-fit:contain; display:block; }}
figcaption {{ font-size:12px; color:var(--muted); margin-top:4px; }}
.textgrid {{ display:grid; grid-template-columns:1.1fr .9fr; gap:14px; margin-top:12px; }}
@media (max-width:800px) {{ .textgrid {{ grid-template-columns:1fr; }} }}
h3 {{ font-size:14px; margin:0 0 6px; }}
pre {{ white-space:pre-wrap; word-break:break-word; background:#f7f9fc; border:1px solid var(--line); border-radius:6px; padding:10px; max-height:420px; overflow:auto; font-size:12.5px; }}
.note {{ color:var(--muted); font-size:12px; margin:10px 0 0; }}
code {{ font-size:12px; }}
</style></head><body><main>
<h1>深判覆盖对照轨迹审核</h1>
<p class="lead">5 条训练源案例：3 条 TruFor 只覆盖部分疑点 → 调用 PIM；2 条 TruFor 覆盖关键疑点且可靠性充分 → 结案不调 PIM。B2 保留为已训练的单样本诊断样例，不在本批。页面为审核材料，尚未开训。</p>
<h2>候选清单</h2>
<table><thead><tr><th>short</th><th>sample</th><th>动作</th><th>TruFor score</th><th>高响应</th><th>可靠性均值</th><th>掩码 recall</th><th>PIM 高响应</th><th>PIM 掩码 recall</th><th>局部分项</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<h2>逐条材料</h2>
{''.join(blocks)}
</main></body></html>"""
    (REVIEW / "index.html").write_text(page, encoding="utf-8")
    srcs = set()
    for card in cards:
        srcs.update(card["assets"].values())
    missing = [src for src in srcs if not (REVIEW / src).is_file()]
    if missing:
        raise SystemExit(f"missing packaged assets: {missing[:5]}")
    print(json.dumps({"review": str(REVIEW / "index.html"),
                      "cases": len(cards),
                      "assets": len(srcs)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
