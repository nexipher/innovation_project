#!/usr/bin/env python3
"""Build the blind review page for the AutoSplice visible-local-edit batch.

The page has two parts:
  1. shuffled single images (edited candidates + a few unedited controls),
     with anonymous IDs and no labels/original/mask; the reviewer clicks a
     suspicious point and writes the reason;
  2. per-source original / edited / mask panels for later verification,
     plus 43680/42724 as separately marked known cases.

No expert scores are read.  Selection used caption/edit type, mask size and
visual contact sheets; the exclusion list is recorded in the manifest.
"""

from __future__ import annotations

import csv
import json
import random
import shutil
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201"
REVIEW = OUT / "review"
ASSETS = REVIEW / "assets"
PAIRING = ROOT / "dataset/AutoSplice_q95/pairing_manifest.json"
SPLIT = ROOT / "dataset/AutoSplice_q95/split_manifest.json"

# One variant per base; chosen for a specific visible local anomaly, not for an
# expert score.  Mask area is recorded but was only used to ensure variety.
SELECTED = [
    ("51264", "0", "truck on an icy riverbank; object/context and grounding look implausible"),
    ("47980", "0", "castle tower inserted on a shrine roof; scale and perspective mismatch"),
    ("53969", "2", "rocket inserted on a classical building; scale and perspective mismatch"),
    ("39579", "0", "train car in a crowded market; scale, context and boundary mismatch"),
    ("65929", "0", "person replacing a car on the road; pose/scale looks inconsistent"),
    ("41234", "0", "large white dog replacing a wet vacuum on a street; boundary/scale"),
    ("54046", "0", "Snoopy head/body boundary on an Elmo mascot; abrupt seam"),
    ("54541", "1", "dog inserted into a tiger enclosure; context and boundary"),
    ("70091", "0", "tank among travellers; scale, context and grounding"),
    ("54297", "0", "car on a dock among yachts; floating/perspective mismatch"),
    ("62070", "0", "panda on ice where a polar bear was; context and coat boundary"),
    ("46661", "0", "young boy inserted into a flag scene; scale and boundary"),
    ("40218", "0", "Chinese flag on a row of Israeli flags; pattern/boundary"),
    ("62380", "1", "beer cans on water where candles were; grounding/context"),
    ("69031", "0", "drone replacing a helicopter in the sky; silhouette/scale"),
    ("55413", "1", "bear in a penguin colony; context and scale"),
    ("53567", "0", "school bus in a disaster scene; context/scale"),
    ("68471", "1", "dolphins among sea lions; shape/context"),
    ("69776", "0", "fish replacing a jellyfish; silhouette/boundary"),
    ("45269", "0", "school bus replacing a police vehicle; scale/context"),
]
CONTROLS = ["72123", "54662", "66856", "68034", "55450"]
KNOWN = [("43680", "1"), ("42724", "0")]
SEED = 20261201


def _load(path):
    return json.loads(Path(path).read_text())


def _exclusions():
    sft = set()
    for r in _load(ROOT / "sft_data/sft_trial_20261130/manifest.json")["rows"]:
        if "autosplice" in r.get("sample_id", ""):
            sft.add(str(r.get("source_id")))
    for s in _load(ROOT / "sft_data/sft_candidates_20261127/manifest.json")["samples"]:
        if "autosplice" in s.get("kind", ""):
            sft.add(str(s.get("source_id")))
    dev200 = {str(r.get("source_id")) for r in
              _load(ROOT / "sft_data/g8_dev_eval_20261110/records.json")
              if "autosplice" in r.get("variant_id", "")}
    val30 = {str(r.get("source_id")) for r in
             _load(ROOT / "sft_data/sft_trial_20261130/validation_independent/base/records.json")
             if "autosplice" in r.get("sample_id", "")}
    known = {sid for sid, _ in KNOWN}
    used20 = {"72394", "55810", "53693", "41145", "67038", "54540", "59071", "55526"}
    return {
        "sft": sorted(sft),
        "dev200": sorted(dev200),
        "validation30": sorted(val30),
        "known_cases": sorted(known),
        "prior_20_matrix": sorted(used20),
        "union": sorted(sft | dev200 | val30 | known | used20),
    }


def _overlay(edited_path: Path, mask_path: Path, out_path: Path) -> None:
    image = np.asarray(Image.open(edited_path).convert("RGB")).copy()
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    if mask.shape != image.shape[:2]:
        mask = np.asarray(Image.fromarray(mask.astype(np.uint8)).resize(
            (image.shape[1], image.shape[0]), Image.NEAREST)) > 0
    image[mask] = (0.55 * image[mask] + 0.45 * np.array([220, 20, 20])).astype(np.uint8)
    Image.fromarray(image, "RGB").save(out_path)


def _caption(caption_path: Path) -> dict:
    data = _load(caption_path)
    return {"original": data.get("oriCaptionTerm", ""),
            "replacement": data.get("userInputTerm", ""),
            "original_caption": data.get("ori_caption", "")}


def _build_pairs(pairing):
    by_id = {s["source_id"]: s for s in pairing["sources"]}
    records = []
    for sid, variant, note in SELECTED:
        src = by_id[sid]
        forged = next((f for f in src["forged"] if f["variant"] == variant), None)
        if forged is None:
            raise SystemExit(f"variant missing: {sid}_{variant}")
        cap_path = ROOT / src["caption"]["path"]
        records.append({
            "source_id": sid, "variant": variant,
            "variant_id": f"autosplice__{sid}__{variant}__q95",
            "original_path": src["authentic"]["q95_path"],
            "edited_path": forged["q95_path"],
            "mask_path": src["mask"]["path"],
            "mask_fraction": round(float(src["mask"]["area_fraction"]), 6),
            "mask_bbox_xyxy": src["mask"]["bbox"],
            "caption": _caption(cap_path),
            "edit_type": "object_replacement",
            "selection_note": note,
            "mask_bin": ("small" if src["mask"]["area_fraction"] < 0.10 else
                         "mid" if src["mask"]["area_fraction"] < 0.25 else "large"),
        })
    return records


def _copy_rel(rel: str, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / rel, dst)


def _html(part1_items, pairs, controls, known, manifest_path):
    item_html = []
    for item in part1_items:
        rid = item["review_id"]
        item_html.append(f'''<div class="card" data-id="{rid}">
  <div class="rid">{rid}</div>
  <div class="imgwrap">
    <img src="assets/part1/{rid}.jpg" alt="候选 {rid}" draggable="false">
    <span class="marker" hidden></span>
  </div>
  <div class="verdict">
    <label><input type="radio" name="{rid}" value="suspicious"> 可疑</label>
    <label><input type="radio" name="{rid}" value="not_suspicious"> 不可疑</label>
    <label><input type="radio" name="{rid}" value="uncertain"> 不确定</label>
    <button type="button" data-clear="{rid}">清除标记</button>
  </div>
  <textarea data-note="{rid}" placeholder="依据：物体悬浮、透视不合、边界突兀、光影/比例不一致……"></textarea>
  <div class="coord" data-coord="{rid}">未标记位置</div>
</div>''')
    pair_html = []
    for p in sorted(pairs, key=lambda x: x["source_id"]):
        sid = p["source_id"]
        pair_html.append(f'''<div class="pair" id="pair-{sid}">
  <h3>{sid}_{p["variant"]} <span class="tag">{p["mask_bin"]} mask {p["mask_fraction"]:.3f}</span></h3>
  <p class="meta">编辑：{p["caption"]["original"]} → {p["caption"]["replacement"]}；mask bbox {p["mask_bbox_xyxy"]}；盲评编号 {p["review_id"]}</p>
  <p class="note">视觉疑点：{p["selection_note"]}</p>
  <div class="panels">
    <figure><img src="assets/pairs/{sid}/original.jpg"><figcaption>编辑前</figcaption></figure>
    <figure><img src="assets/pairs/{sid}/edited.jpg"><figcaption>编辑后</figcaption></figure>
    <figure><img src="assets/pairs/{sid}/mask.png"><figcaption>掩码</figcaption></figure>
    <figure><img src="assets/pairs/{sid}/overlay.jpg"><figcaption>掩码叠加</figcaption></figure>
  </div>
</div>''')
    known_html = []
    for k in known:
        sid = k["source_id"]
        known_html.append(f'''<div class="pair known" id="known-{sid}">
  <h3>{sid}_{k["variant"]} <span class="tag">已知案例</span></h3>
  <p class="meta">{k["note"]}</p>
  <div class="panels">
    <figure><img src="assets/known/{sid}/original.jpg"><figcaption>编辑前</figcaption></figure>
    <figure><img src="assets/known/{sid}/edited.jpg"><figcaption>编辑后</figcaption></figure>
    <figure><img src="assets/known/{sid}/mask.png"><figcaption>掩码</figcaption></figure>
    <figure><img src="assets/known/{sid}/overlay.jpg"><figcaption>掩码叠加</figcaption></figure>
  </div>
</div>''')
    controls_html = "".join(
        f'<figure><img src="assets/controls/{c}.jpg"><figcaption>{c}</figcaption></figure>'
        for c in controls)
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>AutoSplice 可见局部疑点 — 盲评</title>
<style>
body {{ font-family: -apple-system, "Segoe UI", "Noto Sans CJK SC", sans-serif; margin: 24px; color:#1c1c1c; background:#fafafa; }}
h1 {{ margin: 0 0 6px; font-size: 26px; }}
h2 {{ margin-top: 34px; border-top: 1px solid #ddd; padding-top: 18px; }}
.lead {{ color:#555; max-width: 980px; line-height:1.55; }}
.toolbar {{ position: sticky; top:0; z-index:10; background:#fafafa; padding:10px 0; border-bottom:1px solid #ddd; margin-bottom:14px; }}
button {{ border:1px solid #888; background:#fff; border-radius:6px; padding:6px 10px; cursor:pointer; }}
button:hover {{ background:#eee; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(285px,1fr)); gap:14px; }}
.card {{ background:#fff; border:1px solid #ddd; border-radius:9px; padding:10px; box-shadow:0 1px 2px #0001; }}
.rid {{ font-weight:700; margin-bottom:6px; letter-spacing:.5px; }}
.imgwrap {{ position:relative; width:100%; background:#eee; line-height:0; cursor:crosshair; }}
.imgwrap img {{ width:100%; height:auto; display:block; }}
.marker {{ position:absolute; width:18px; height:18px; border:3px solid #e00; border-radius:50%; transform:translate(-50%,-50%); box-shadow:0 0 0 2px #fff,0 0 5px #0008; pointer-events:none; }}
.verdict {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:9px 0 6px; font-size:13px; }}
.verdict label {{ white-space:nowrap; }}
textarea {{ width:100%; box-sizing:border-box; min-height:58px; resize:vertical; font-size:13px; }}
.coord {{ color:#777; font-size:12px; margin-top:4px; min-height:15px; }}
.pair {{ background:#fff; border:1px solid #ddd; border-radius:9px; padding:12px; margin:14px 0; }}
.pair.known {{ border-color:#c9a227; background:#fffdf2; }}
.pair h3 {{ margin:0 0 4px; font-size:17px; }}
.meta,.note {{ color:#555; font-size:13px; margin:5px 0; line-height:1.45; }}
.tag {{ font-size:11px; font-weight:500; background:#eee; padding:2px 6px; border-radius:9px; }}
.known .tag {{ background:#f3df99; }}
.panels {{ display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-top:9px; }}
.panels figure {{ margin:0; }}
.panels img {{ width:100%; height:auto; display:block; border:1px solid #ddd; }}
figcaption {{ font-size:12px; color:#666; margin-top:3px; }}
.controls {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:8px; }}
details {{ margin-top:8px; }}
</style></head><body>
<h1>AutoSplice 可见局部疑点 — 盲评</h1>
<p class="lead">第一部分是打乱后的单张候选图，混入了少量未编辑真图；页面不显示标签、原图或掩码。请点击图中可疑位置，填写依据并选择判断。标注自动保存在本机浏览器，完成后点“导出标注 JSON”。第二部分按样本 ID 给出编辑前、编辑后和掩码，供核对；建议先完成第一部分再展开。</p>
<div class="toolbar"><strong>进度：<span id="progress">0</span></strong> &nbsp; <button id="export">导出标注 JSON</button> <button id="clear-storage">清空本机标注</button></div>
<h2>第一部分：单张盲评（{len(part1_items)} 张）</h2>
<div class="grid" id="grid">{''.join(item_html)}</div>
<h2>第二部分：按样本 ID 核对</h2>
<p class="lead">每个样本给出编辑前、编辑后、掩码和掩码叠加。mask bbox 为原图像素 [x0,y0,x1,y1]。已知案例单列在最后。</p>
{''.join(pair_html)}
<h2>已知案例（单列）</h2>
{''.join(known_html)}
<h2>未编辑对照（会揭示盲评中的对照图，完成第一部分后再展开）</h2>
<details><summary>展开真图对照</summary><div class="controls">{controls_html}</div></details>
<h2>清单</h2>
<p><a href="manifest.json">manifest.json</a> · <a href="samples.csv">samples.csv</a> · <a href="README.md">README.md</a></p>
<script>
const KEY='autosplice_visible_review_v1';
function loadState(){{try{{return JSON.parse(localStorage.getItem(KEY)||'{{}}')||{{}};}}catch(e){{return {{}};}}}}
let state=loadState();
function save(){{try{{localStorage.setItem(KEY,JSON.stringify(state));}}catch(e){{}}updateProgress();}}
function updateProgress(){{
  const n=document.querySelectorAll('.card').length;
  const done=[...document.querySelectorAll('.card')].filter(c=>state[c.dataset.id]&&state[c.dataset.id].verdict).length;
  document.getElementById('progress').textContent=done+' / '+n;
}}
document.querySelectorAll('.imgwrap').forEach(wrap=>{{
  const rid=wrap.closest('.card').dataset.id;
  const marker=wrap.querySelector('.marker');
  const coord=wrap.parentElement.querySelector('[data-coord]');
  function restore(){{
    const s=state[rid];
    if(s&&s.x!=null&&s.y!=null){{marker.hidden=false;marker.style.left=(s.x*100)+'%';marker.style.top=(s.y*100)+'%';coord.textContent='可疑位置：x='+s.x.toFixed(3)+', y='+s.y.toFixed(3);}}
  }}
  wrap.addEventListener('click',ev=>{{
    const r=wrap.querySelector('img').getBoundingClientRect();
    const x=(ev.clientX-r.left)/r.width, y=(ev.clientY-r.top)/r.height;
    if(x<0||x>1||y<0||y>1) return;
    state[rid]=state[rid]||{{}}; state[rid].x=x; state[rid].y=y;
    marker.hidden=false;marker.style.left=(x*100)+'%';marker.style.top=(y*100)+'%';
    coord.textContent='可疑位置：x='+x.toFixed(3)+', y='+y.toFixed(3);
    save();
  }});
  document.querySelector(`[data-clear="${{rid}}"]`).addEventListener('click',()=>{{
    if(state[rid]){{delete state[rid].x;delete state[rid].y;}}
    marker.hidden=true;coord.textContent='未标记位置';save();
  }});
  document.querySelectorAll(`input[name="${{rid}}"]`).forEach(inp=>inp.addEventListener('change',()=>{{
    state[rid]=state[rid]||{{}};state[rid].verdict=inp.value;save();
  }}));
  document.querySelector(`[data-note="${{rid}}"]`).addEventListener('input',ev=>{{
    state[rid]=state[rid]||{{}};state[rid].note=ev.target.value;save();
  }});
  restore();
}});
document.querySelectorAll('textarea[data-note]').forEach(t=>{{const rid=t.dataset.note;if(state[rid]&&state[rid].note)t.value=state[rid].note;}});
document.querySelectorAll('input[type=radio]').forEach(inp=>{{if(state[inp.name]&&state[inp.name].verdict===inp.value)inp.checked=true;}});
updateProgress();
document.getElementById('export').addEventListener('click',()=>{{
  const items=[...document.querySelectorAll('.card')].map(c=>{{
    const rid=c.dataset.id,s=state[rid]||{{}};
    return {{review_id:rid,x:s.x??null,y:s.y??null,verdict:s.verdict||null,note:s.note||''}};
  }});
  const payload={{schema:'autosplice_visible_blind_review/1',exported_at:new Date().toISOString(),items}};
  const blob=new Blob([JSON.stringify(payload,null,2)],{{type:'application/json'}});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='autosplice_visible_review_annotations.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}});
document.getElementById('clear-storage').addEventListener('click',()=>{{
  if(confirm('清空本机标注？')){{try{{localStorage.removeItem(KEY);}}catch(e){{}}location.reload();}}
}});
</script>
</body></html>'''


def main():
    if OUT.exists():
        # Keep a rerunnable builder: only replace generated assets/page/manifest.
        pass
    REVIEW.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    pairing = _load(PAIRING)
    split = _load(SPLIT)["sources"]
    exclusions = _exclusions()
    pairs = _build_pairs(pairing)
    if len(pairs) != 20:
        raise SystemExit(f"expected 20 selected, got {len(pairs)}")
    # Verify selection stays outside every exclusion list and in the dev split.
    for p in pairs:
        if p["source_id"] in exclusions["union"]:
            raise SystemExit(f"selected source is excluded: {p['source_id']}")
        if split.get(p["source_id"]) != "dev":
            raise SystemExit(f"selected source not dev: {p['source_id']}")
    # controls: authentic-only, dev, and outside every exclusion/selection.
    control_records = []
    selected_ids = {p["source_id"] for p in pairs}
    authentic_only = set(pairing["authentic_only"])
    for sid in CONTROLS:
        path = ROOT / "dataset/AutoSplice_q95/Authentic" / f"{sid}.jpg"
        if not path.exists():
            raise SystemExit(f"control missing: {path}")
        if sid not in authentic_only:
            raise SystemExit(f"control is not authentic-only: {sid}")
        if sid in exclusions["union"] or sid in selected_ids:
            raise SystemExit(f"control overlaps exclusion/selection: {sid}")
        if split.get(sid) != "dev":
            raise SystemExit(f"control not dev: {sid}")
        control_records.append({"source_id": sid, "original_path": str(path.relative_to(ROOT))})
    # shuffled part 1 order
    part1 = ([{"kind": "candidate", "source_id": p["source_id"], "variant": p["variant"],
               "image_source": p["edited_path"]} for p in pairs] +
             [{"kind": "control", "source_id": c["source_id"],
               "image_source": c["original_path"]} for c in control_records])
    random.Random(SEED).shuffle(part1)
    for i, item in enumerate(part1, 1):
        item["review_id"] = f"A{i:02d}"
    # copy assets
    for p in pairs:
        sid = p["source_id"]
        p["review_id"] = next(i["review_id"] for i in part1
                              if i["kind"] == "candidate" and i["source_id"] == sid)
        _copy_rel(p["original_path"], ASSETS / "pairs" / sid / "original.jpg")
        _copy_rel(p["edited_path"], ASSETS / "pairs" / sid / "edited.jpg")
        _copy_rel(p["mask_path"], ASSETS / "pairs" / sid / "mask.png")
        _overlay(ROOT / p["edited_path"], ROOT / p["mask_path"],
                 ASSETS / "pairs" / sid / "overlay.jpg")
    for item in part1:
        _copy_rel(item["image_source"], ASSETS / "part1" / f"{item['review_id']}.jpg")
    for c in control_records:
        _copy_rel(c["original_path"], ASSETS / "controls" / f"{c['source_id']}.jpg")
    # known cases
    known_records = []
    for sid, variant in KNOWN:
        auth = f"dataset/AutoSplice_q95/Authentic/{sid}.jpg"
        edited = f"dataset/AutoSplice_q95/Forged_JPEG100/{sid}_{variant}.jpg"
        mask = f"dataset/AutoSplice/Mask/{sid}_mask.png"
        for rel in (auth, edited, mask):
            if not (ROOT / rel).exists():
                raise SystemExit(f"known case missing: {rel}")
        _copy_rel(auth, ASSETS / "known" / sid / "original.jpg")
        _copy_rel(edited, ASSETS / "known" / sid / "edited.jpg")
        _copy_rel(mask, ASSETS / "known" / sid / "mask.png")
        _overlay(ROOT / edited, ROOT / mask, ASSETS / "known" / sid / "overlay.jpg")
        known_records.append({
            "source_id": sid, "variant": variant,
            "original_path": auth, "edited_path": edited, "mask_path": mask,
            "note": ("known fast/TruFor case from the earlier dual-mode batch; "
                     "kept separate from blind candidates"),
        })
    manifest = {
        "schema": "autosplice_visible_fast_review/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "seed": SEED,
        "scope": "AutoSplice q95 dev split; 20 edited candidates + 5 unedited controls; masks offline only",
        "selection_policy": {
            "source": "AutoSplice q95 dev split, one forged variant per base",
            "criteria": ["visible local anomaly after object addition/replacement",
                         "caption/edit type", "mask size variety"],
            "no_expert_scores": True,
            "screened_shortlist": 60,
            "visually_reviewed_contact_sheets": 5,
            "pool_after_exclusions": 713,
            "selected_mask_bins": {
                "small_lt_0_10": sum(p["mask_bin"] == "small" for p in pairs),
                "mid_0_10_to_0_25": sum(p["mask_bin"] == "mid" for p in pairs),
                "large_ge_0_25": sum(p["mask_bin"] == "large" for p in pairs),
            },
        },
        "exclusions": exclusions,
        "candidates": pairs,
        "controls": control_records,
        "known_cases": known_records,
        "part1_order": [{"review_id": i["review_id"], "kind": i["kind"],
                         "source_id": i["source_id"],
                         "blind_image": f"assets/part1/{i['review_id']}.jpg"}
                        for i in part1],
    }
    (REVIEW / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Label-free machine copy for the blind part; no kind/source fields.
    (REVIEW / "part1_blind.json").write_text(json.dumps(
        [{"review_id": i["review_id"], "image": f"assets/part1/{i['review_id']}.jpg"}
         for i in part1], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSV
    with (REVIEW / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "review_id", "source_id", "variant", "kind", "edit_type", "mask_fraction",
            "mask_bbox_xyxy", "caption_original", "caption_replacement",
            "selection_note", "original_path", "edited_path", "mask_path"],
            lineterminator="\n")
        writer.writeheader()
        for p in sorted(pairs, key=lambda x: x["source_id"]):
            writer.writerow({
                "review_id": p["review_id"], "source_id": p["source_id"],
                "variant": p["variant"], "kind": "edited_candidate",
                "edit_type": p["edit_type"],
                "mask_fraction": p["mask_fraction"], "mask_bbox_xyxy": p["mask_bbox_xyxy"],
                "caption_original": p["caption"]["original"],
                "caption_replacement": p["caption"]["replacement"],
                "selection_note": p["selection_note"],
                "original_path": p["original_path"], "edited_path": p["edited_path"],
                "mask_path": p["mask_path"]})
        for c in control_records:
            writer.writerow({
                "review_id": next(i["review_id"] for i in part1
                                  if i["kind"] == "control" and i["source_id"] == c["source_id"]),
                "source_id": c["source_id"], "variant": "authentic",
                "kind": "unedited_control", "edit_type": "", "mask_fraction": "",
                "mask_bbox_xyxy": "", "caption_original": "", "caption_replacement": "",
                "selection_note": "unedited control", "original_path": c["original_path"],
                "edited_path": "", "mask_path": ""})
    (REVIEW / "index.html").write_text(
        _html(part1, pairs, CONTROLS, known_records, REVIEW / "manifest.json"),
        encoding="utf-8")
    (REVIEW / "README.md").write_text(
        "# AutoSplice 可见局部疑点盲评\n\n"
        "## 本地入口\n\n"
        "直接双击/打开本目录的 `index.html` 即可，不需要联网或服务器：\n\n"
        "```\n"
        "sft_data/autosplice_visible_fast_20261201/review/index.html\n"
        "```\n\n"
        "如果浏览器不允许 `file://` 页面保存 localStorage，可在项目根目录运行\n"
        "`python -m http.server 8000`，再打开\n"
        "`http://localhost:8000/sft_data/autosplice_visible_fast_20261201/review/`。\n\n"
        "- 第一部分：25 张打乱单图（20 张局部编辑候选 + 5 张未编辑真图），"
        "不显示标签、原图、掩码；点击图中位置并填写依据。标注保存在浏览器 "
        "localStorage，可导出 JSON。\n"
        "- 第二部分：按样本 ID 展示编辑前、编辑后、掩码和掩码叠加；"
        "43680/42724 作为已知案例单列。\n"
        "- 数据：`manifest.json`、`samples.csv`、`part1_blind.json`；"
        "图片在 `assets/`。\n"
        "- 选样只使用 dev split、caption/编辑类型、mask 大小和目视异常；"
        "未读取 PROBE/TruFor/PIM 分数。\n"
        "- 排除：SFT 训练源、200 图 dev、30 图验证、43680/42724、"
        "此前 20 图对照的 8 个源。\n",
        encoding="utf-8")
    print(json.dumps({"review": str(REVIEW / "index.html"),
                      "pairs": len(pairs), "controls": len(control_records),
                      "known": len(known_records), "part1": len(part1)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
