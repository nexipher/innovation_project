#!/usr/bin/env python3
"""Render the six representative audit pages for the revised SFT material.

Each class page contains its two representatives.  Images are committed next
to the page under `audit_assets/`, so GitHub renders them through relative
links; the target answer is the same text stored in `candidates.json`.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/deep_evidence_sft_20261206"
AUDIT = OUT / "audit"
REPS = {
    "strong": ["autosplice__40745__1__q95", "autosplice__54029__1__q95"],
    "counter": ["autosplice__67006__authentic__q95",
                "autosplice__65547__authentic__q95"],
    "ambiguous": ["autosplice__60430__1__q95", "autosplice__55749__0__q95"],
}
TITLES = {
    "strong": "强证据支持局部编辑",
    "counter": "具体同区反证",
    "ambiguous": "证据仍有歧义 / 补测与直接结案",
}
ASSET = {
    "autosplice__40745__1__q95": "40745",
    "autosplice__54029__1__q95": "54029",
    "autosplice__67006__authentic__q95": "67006",
    "autosplice__65547__authentic__q95": "65547",
    "autosplice__60430__1__q95": "60430",
    "autosplice__55749__0__q95": "55749",
}
NOTES = {
    "autosplice__40745__1__q95": (
        "修订点：模型目标改为总体 Fake、局部 Tampered，保留定位 bbox "
        "[91,141,821,961]；PROBE 0.9988 作为总体 Fake 的额外证据，不再写成独立的"
        "“整图 AI-generated”分项。原始来源真值仍为 Real；控制器整图字段同步 Fake。"
    ),
    "autosplice__54029__1__q95": (
        "修订点：模型目标改为总体 Fake、局部 Tampered；PROBE 0.7219 支持总体 Fake，"
        "但不能再写成独立的“整图 AI-generated”分项。原始来源真值仍为 Real；"
        "控制器整图字段同步 Fake。"
    ),
    "autosplice__67006__authentic__q95": (
        "替换图：原先的孔雀图 SD14/084_sdv4_00020 已移除。67006 是 AutoSplice "
        "Authentic 真值、train split；TruFor 峰值 0.812 落在眼镜框/镜片边缘和帽檐"
        "阴影，和真实肖像细结构对齐，局部 Not tampered；不是编辑边界。"
    ),
    "autosplice__65547__authentic__q95": (
        "第二张反证：TruFor 0.8972 的肩部/衣领高响应可落到衣物褶皱和墙面交界，"
        "但可靠性只算中等、没有内容替换边界，因此局部保留 Uncertain，而不是硬写 Not。"
    ),
    "autosplice__60430__1__q95": (
        "真实补测控制：TruFor 只在右手腕/手表附近有高响应，手掌、报纸边缘和前臂"
        "未覆盖；目标轮只引用已收到的 TruFor token，PIM 当时仍可调用。"
    ),
    "autosplice__55749__0__q95": (
        "直接结案控制：原拟写 PIM 调用被撤销，因为该轮 TruFor 已经给出 0.9713、"
        "高响应面积约 24.8%、可靠性均值约 0.911；原拟写理由反而说覆盖/可靠性不足，"
        "与已收到证据相反。这里使用同一真实轨迹的 final 直接结案目标。"
    ),
}


def fmt_stats(item: dict) -> str:
    def pct(value):
        return "—" if value is None else f"{float(value) * 100:.2f}%"
    return (f"score `{item.get('score')}`; bbox `{item.get('bbox')}`; "
            f"peak `{item.get('anomaly_peak')}`; high `{pct(item.get('high_response_fraction'))}`; "
            f"conf `{item.get('confidence_mean')}`; low `{pct(item.get('low_confidence_fraction'))}`")


def render_sample(record: dict) -> list[str]:
    sid = record["sample_id"]
    slug = ASSET[sid]
    base = f"../audit_assets/{slug}"
    lines = [f"## `{sid}`", ""]
    lines += [f"- 来源轨迹：`{record['source_trace']}`",
              f"- 待检图：`{record['image_path']}`",
              f"- 原始来源真值：`{record.get('source_whole_truth')}`；新总体真值：`{record.get('overall_truth')}`；局部真值：`{record['local_truth']}`",
              f"- 目标动作：`{record['target_action']}`；目标来源：`{record['target_provenance']}`",
              (f"- 控制器整图字段：`{record.get('controller_whole_image_generation')}`（= 新总体 verdict）"
               if record.get('target_action') == "verdict"
               else "- 控制器整图字段：—（目标为 call PIM，尚无最终 verdict）"),
              f"- evidence: {json.dumps(record.get('evidence'), ensure_ascii=False)}",
              "", "### 图像", "",
              "| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |",
              "|---|---|---|---|",
              f"| ![{sid} original]({base}/original.jpg) | "
              f"![{sid} trufor anomaly]({base}/trufor_anomaly.png) | "
              f"![{sid} trufor confidence]({base}/trufor_confidence.png) | "
              + (f"![{sid} pim anomaly]({base}/pim_anomaly.png) |"
                 if (OUT / f"audit_assets/{slug}/pim_anomaly.png").exists() else "— |"),
              "", "### 修订后目标答复（模型只写总体/局部/依据；整图字段由控制器同步）", "", "```text", record["target_text"], "```", ""]
    if sid in NOTES:
        lines += [f"> {NOTES[sid]}", ""]
    review = record.get("scripted_call_review")
    if review:
        lines += ["> 原拟写调用（已撤销，仅审核）：", ">", "> ```text",
                  *[f"> {line}" for line in review["scripted_target_text"].splitlines()],
                  "> ```", ""]
    return lines


def main() -> int:
    records = {row["sample_id"]: row for row in json.loads(
        (OUT / "candidates.json").read_text(encoding="utf-8"))}
    AUDIT.mkdir(parents=True, exist_ok=True)
    index = ["# Deep evidence SFT 审核页", "",
             "六条代表轨迹：每类两条。图像与目标答复在同一页，图片用仓库内相对路径。", "",
             "| 类别 | 代表 1 | 代表 2 |", "|---|---|---|"]
    for cls, ids in REPS.items():
        page = AUDIT / f"{cls}.md"
        lines = [f"# {TITLES[cls]}（{cls}）", "",
                 "图片均为该条轨迹实际专家返回的 artifact；目标答复取自 "
                 "`candidates.json` 的修订目标。", ""]
        for sid in ids:
            lines += render_sample(records[sid])
        page.write_text("\n".join(lines), encoding="utf-8")
        index.append(f"| {TITLES[cls]} (`{cls}`) | "
                     f"[{ids[0]}]({cls}.md) | [{ids[1]}]({cls}.md) |")
    index += ["", "## 快速入口", "",
              "- [强证据](strong.md)", "- [同区反证](counter.md)",
              "- [歧义 / 补测与直接结案](ambiguous.md)",
              "- [新版总体真伪逐条修订表](../overall_truth_revision_audit.md)", ""]
    (AUDIT / "README.md").write_text("\n".join(index), encoding="utf-8")
    print(json.dumps({"pages": [f"audit_assets/{ASSET[s]}" for s in ASSET],
                      "index": str(AUDIT / "README.md")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
