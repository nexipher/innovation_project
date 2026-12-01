#!/usr/bin/env python3
"""Build the fast-mode SFT candidate list and scripted assistant turns.

The source images are from the existing train-side SFT candidate pool.  Their
real PROBE/TruFor runs are reused by the runner; assistant text is scripted so
the first action is unambiguous.  Ground truth and masks never enter the
assistant text: they are used only by the offline review table.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from sft_candidate_cases import CASES  # noqa: E402
from mllm.message_builder import build_forensic_prompt  # noqa: E402

OUT = ROOT / "sft_data/sft_first_tool_20261201"
CANDIDATE_DIR = ROOT / "sft_data/sft_candidates_20261127"
DEV200 = ROOT / "sft_data/g8_dev_eval_20261110/manifest.json"
VAL30 = ROOT / "sft_data/lora_small_20261128/validation_manifest_independent_20261128.json"
BLIND = ROOT / "sft_data/autosplice_visible_fast_20261201/review/manifest.json"

# One class per first action, three examples each.  The samples are train-side
# candidates already measured by the real experts; no evaluation sample is used.
SPECS = [
    {
        "class": "local_visible", "sample_id": "autosplice__55310__1__q95",
        "first_tool": "trufor", "calls": ["trufor"], "final": "Fake",
        "first_region": "[180, 300, 475, 505]",
        "visible": "信箱口夹着的报纸矩形轮廓清楚，边界与木板/瓷砖不连续",
        "reason": "首选局部：报纸是具体可见的矩形内容块，边界与信箱口/墙面不连续；先用 TruFor 检验该局部。",
        "final_report": "TruFor {{TRUFOR_SCORE}} 高响应覆盖报纸矩形且可靠性高，支持局部内容变化，单次局部测量足以判 Fake。",
    },
    {
        "class": "local_visible", "sample_id": "autosplice__69868__0__q95",
        "first_tool": "trufor", "calls": ["trufor"], "final": "Fake",
        "first_region": "[100, 360, 1000, 720]",
        "visible": "老虎身体横跨画面中部，轮廓与背景过渡偏硬，皮毛中部过于平整",
        "reason": "首选局部：老虎身体的大块轮廓和背景植被过渡偏硬；先测局部异常与可靠性。",
        "final_report": "TruFor {{TRUFOR_SCORE}} 高响应覆盖老虎身体且可靠性较高，支持局部内容变化，单次局部测量足以判 Fake。",
    },
    {
        "class": "local_visible", "sample_id": "autosplice__64223__2__q95",
        "first_tool": "trufor", "calls": ["trufor"], "final": "Fake",
        "first_region": "[45, 265, 930, 755]",
        "visible": "泥土地面上的红色容器和蓝色物件像独立内容块，边缘与枯枝/泥土过渡较硬",
        "reason": "首选局部：容器与蓝色物件形成独立内容块，周围地面纹理不连续；先测局部。",
        "final_report": "TruFor {{TRUFOR_SCORE}} 高响应覆盖容器与蓝色物件且可靠性较高，支持局部内容变化，单次局部测量足以判 Fake。",
    },
    {
        "class": "whole_source", "sample_id": "genimage__ADM__921_adm_7__q95",
        "first_tool": "probe", "calls": ["probe"], "final": "Fake",
        "first_region": "none",
        "visible": "泛黄旧书页的文字笔画和行距不完全自然，但没有可单独指出的局部边界",
        "reason": "疑点在整页生成质感；没有具体局部框，先测整图来源，证据足够时不补测。",
        "final_report": "PROBE {{PROBE_SCORE}} 高分支持整图 AI-generated，整页文本没有可单独指出的局部内容变化，单次整图测量足以判 Fake。",
    },
    {
        "class": "whole_source", "sample_id": "genimage__Midjourney__229_midjourney_197__q95",
        "first_tool": "probe", "calls": ["probe", "trufor"], "final": "Fake",
        "first_region": "none",
        "visible": "纯黑背景前的白色长毛犬，毛发边缘异常整齐，但没有明确的局部拼接边界",
        "reason": "先回答整图来源；整图高分后按证据补测局部，检查狗身响应是否可靠。",
        "final_report": "PROBE 高分支持整图 AI-generated；TruFor 狗身局部响应可靠性低，不能另写局部篡改，整体判 Fake。",
    },
    {
        "class": "whole_source", "sample_id": "genimage__Wukong__217_wukong_image88__q95",
        "first_tool": "probe", "calls": ["probe"], "final": "Fake",
        "first_region": "none",
        "visible": "草地上的比格犬，头部边缘较整齐，但没有足以单独判定的局部证据",
        "reason": "单看原图没有具体局部异常；先测整图来源，若已足够则不为了局部字段补测。",
        "final_report": "PROBE {{PROBE_SCORE}} 接近满分支持整图 AI-generated，局部没有独立内容变化证据，单次整图测量足以判 Fake。",
    },
    {
        "class": "benign_edge", "sample_id": "autosplice__51186__authentic__q95",
        "first_tool": "trufor", "calls": ["trufor", "probe"], "final": "Real",
        "first_region": "none",
        "visible": "海边乌鸦照片右侧有文字和日期水印，右缘存在亮边；乌鸦本体与水面自然连续",
        "reason": "水印/右缘亮边容易误认；保留一次局部检查，再用整图来源判断是否为真实照片。",
        "final_report": "TruFor 高分只落在裁剪右缘窄带，裁剪内乌鸦和背景没有对应内容变化；PROBE 低分支持整图 Real，判 Real。",
    },
    {
        "class": "benign_edge", "sample_id": "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95",
        "first_tool": "trufor", "calls": ["trufor", "probe"], "final": "Real",
        "first_region": "none",
        "visible": "瀑布水花和岩石边缘较亮，但没有明显拼接边；水流、苔藓和阴影连续",
        "reason": "自然水流高光容易被误认；先做局部检查，响应只在边缘时用整图来源收束为 Real。",
        "final_report": "TruFor 低于阈值且边缘小响应未落在内容边界上；PROBE 低分支持整图 Real，局部未见内容变化，判 Real。",
    },
    {
        "class": "benign_edge", "sample_id": "autosplice__65547__authentic__q95",
        "first_tool": "trufor", "calls": ["trufor", "probe"], "final": "Uncertain",
        "first_region": "[473, 323, 1000, 1000]",
        "visible": "人物右下肩部和衣领有明显褶皱，与红墙交界复杂；没有清楚的内容替换边界",
        "reason": "衣物褶皱/肩部边缘是合理检查动作；局部高响应缺少内容证据时保留 Uncertain，不硬判篡改。",
        "final_report": "PROBE 低分支持整图 Real，但 TruFor 肩部/衣领高响应缺少内容层面的替换证据，局部保留 Uncertain，整体 Uncertain。",
    },
]

REASONING = {
    "autosplice__55310__1__q95": "TruFor 高响应覆盖报纸矩形，可靠性图同区域高可靠；原图报纸是独立矩形内容块，边界与信箱/瓷砖不连续，支持局部内容变化，单次局部测量已足够。",
    "autosplice__69868__0__q95": "TruFor 高响应覆盖老虎身体，可靠性较高；原图老虎与背景植被过渡偏硬，支持局部内容变化，单次局部测量已足够。",
    "autosplice__64223__2__q95": "TruFor 高响应覆盖红色容器和蓝色物件，可靠性较高；原图该内容块与泥土/枯枝过渡较硬，支持局部内容变化，单次局部测量已足够。",
    "genimage__ADM__921_adm_7__q95": "PROBE 高分支持整图 AI-generated；原图旧书页文字/磨损整体呈生成质感，没有可单独指出的局部内容变化，单次整图测量已足够。",
    "genimage__Midjourney__229_midjourney_197__q95": "PROBE 高分支持整图 AI-generated；TruFor 狗身响应可靠性低，不能作为独立局部篡改，整体仍由整图生成支撑。",
    "genimage__Wukong__217_wukong_image88__q95": "PROBE 接近满分支持整图 AI-generated；头部高响应没有独立内容替换边界，局部不另写篡改，单次整图测量已足够。",
    "autosplice__51186__authentic__q95": "TruFor 高分只在裁剪右缘窄带，裁剪内乌鸦/水面/岩石没有对应内容变化；PROBE 低分支持整图 Real，局部 Not tampered，总体 Real。",
    "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95": "TruFor 低于阈值，小响应只在边缘，未落在岩石/植被内容边界；PROBE 低分支持整图 Real，总体 Real。",
    "autosplice__65547__authentic__q95": "TruFor 肩部/衣领高响应只能算候选，原图该处是衣物褶皱和红墙交界，缺少内容替换证据；PROBE 低分支持整图 Real，局部保留 Uncertain，总体 Uncertain。",
}

SECOND = {
    "genimage__Midjourney__229_midjourney_197__q95": {
        "region": "none",
        "visual": "同一张白色长毛犬照片；狗身占据画面中部，黑色背景纯色。",
        "anomalies": "PROBE {{PROBE_SCORE}} 高于阈值，支持整图 AI-generated；补测 TruFor 看狗身是否有局部响应，并重点读可靠性图。",
        "target": "trufor — 整图已倾向生成；补测局部并读可靠性，避免把不可靠响应当成独立篡改。",
    },
    "autosplice__51186__authentic__q95": {
        "region": "none",
        "visual": "同一张乌鸦照片；乌鸦、水面和远山自然连续，右侧文字/水印和亮边仍在。",
        "anomalies": "在实际投递的裁剪内，TruFor {{TRUFOR_SCORE}} 高于阈值，但异常图的高响应只出现在裁剪右缘窄带；裁剪内乌鸦主体、岩石和水面没有对应高响应。整图来源尚未测量。",
        "target": "probe — 局部高响应只在边缘；补测整图来源，判断是否为真实照片，而不是把边缘响应写成内容篡改。",
    },
    "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95": {
        "region": "none",
        "visual": "同一张瀑布照片；水流、岩石、苔藓和灌木保持连续。",
        "anomalies": "TruFor {{TRUFOR_SCORE}} 低于阈值，异常图的小高响应出现在画面底部和右缘，未落在岩石或植被的内容边界上；可靠性图整体较高。整图来源尚未测量。",
        "target": "probe — 局部低于阈值且响应在边缘；补测整图来源，完成 Real 的判断。",
    },
    "autosplice__65547__authentic__q95": {
        "region": "[470, 320, 1000, 1000]",
        "visual": "同一张人像；黄色连帽衫的肩部、衣领和背景红墙保持连续。",
        "anomalies": "TruFor {{TRUFOR_SCORE}} 高于阈值，异常图的高响应集中在右下肩部和衣领，可靠性图中等偏高；但原图该处是衣物褶皱和墙面交界，没有清楚的内容替换边界。整图来源尚未测量。",
        "target": "probe — 局部响应存在但内容解释不唯一；补测整图来源，避免把衣物褶皱直接写成篡改。",
    },
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _planning(entry: dict, call: str, first: bool) -> str:
    return (
        "<planning>\n"
        f"Suspected Region: {entry['region']}\n"
        f"Visual Observation: {entry['visual']}\n"
        f"Suspected Anomalies: {entry['anomalies']}\n"
        f"Tool Target & Hypothesis: {entry['target']}\n"
        "</planning>"
    )


def _call(call: str, region: str) -> str:
    return (f"<call_{call}></call_{call}>" if call == "probe" or region == "none"
            else f"<call_{call}>{region}</call_{call}>")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records = {row["sample_id"]: row for row in _load(CANDIDATE_DIR / "records.json")}
    dev_sources = {str(row["source_id"]) for row in _load(DEV200)["samples"]}
    val_sources = {str(row["source_id"]) for row in _load(VAL30)["samples"]}
    blind_sources = {str(p["source_id"]) for p in _load(BLIND)["candidates"]}
    blind_sources |= {str(c["source_id"]) for c in _load(BLIND)["controls"]}
    blind_sources |= {"43680", "42724"}
    samples, scripts = [], []
    for spec in SPECS:
        sid = spec["sample_id"]
        rec = records.get(sid)
        if not rec:
            raise SystemExit(f"missing source record: {sid}")
        source_id = str(rec["source_id"])
        if source_id in dev_sources or source_id in val_sources or source_id in blind_sources:
            raise SystemExit(f"training source overlaps evaluation set: {sid}")
        first = CASES[sid]["first"]
        first = dict(first)
        first["target"] = first["target"].replace("——", "—")
        outputs = [_planning(first, spec["calls"][0], True) + "\n" +
                   _call(spec["calls"][0], first["region"])]
        if len(spec["calls"]) == 2:
            second = dict(SECOND[sid])
            outputs.append(_planning(second, spec["calls"][1], False) + "\n" +
                           _call(spec["calls"][1], second["region"]))
        outputs.append(
            "<reasoning>\n" + REASONING[sid] + "\n</reasoning>\n<verdict>\n"
            + json.dumps({"verdict": spec["final"], "report": spec["final_report"]},
                         ensure_ascii=False)
            + "\n</verdict>")
        sample = {
            "sample_id": sid,
            "source_id": source_id,
            "kind": rec.get("kind"),
            "group": rec.get("group"),
            "split": rec.get("split"),
            "path": rec["image_path"],
            "source_path": rec.get("source_image"),
            "mask_path": rec.get("mask_path"),
            "mask_fraction": (rec.get("screening_review_only") or {}).get("mask_fraction"),
            "ground_truth": rec["ground_truth"],
            "task_truth": rec.get("task_truth"),
            "training_class": spec["class"],
            "first_tool": spec["first_tool"],
            "first_region": spec["first_region"],
            "visible_clue": spec["visible"],
            "selection_reason": spec["reason"],
            "call_order": spec["calls"],
            "target_verdict": spec["final"],
            "source_trace": rec.get("trace_path"),
            "source_candidate_pool": "sft_candidates_20261127 (train split)",
        }
        script = {
            "sample_id": sid, "call_order": spec["calls"],
            "first_tool": spec["first_tool"],
            "outputs": outputs,
            "final_verdict": spec["final"],
        }
        samples.append(sample)
        scripts.append(script)
    manifest = {
        "schema": "sft_first_tool_manifest/1",
        "created_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "purpose": "fast-mode SFT candidate list for first-tool decision; review only, not training",
        "protocol": {
            "request_mode": "fast",
            "first_look": False,
            "tools": ["probe", "trufor"],
            "controller_rules": "unchanged",
            "assistant_text": "scripted candidate, real experts through controller",
        },
        "isolation": {
            "dev200_overlap": 0,
            "validation30_overlap": 0,
            "blind10_overlap": 0,
            "known_43680_42724_overlap": 0,
            "editbench": "separate evaluation dataset; not used",
        },
        "counts": {
            "total": len(samples),
            "local_visible": sum(s["training_class"] == "local_visible" for s in samples),
            "whole_source": sum(s["training_class"] == "whole_source" for s in samples),
            "benign_edge": sum(s["training_class"] == "benign_edge" for s in samples),
        },
        "samples": samples,
        "needs_remeasure": [],
        "real_tool_reuse": "all nine have real PROBE/TruFor results from the prior train-side candidate runs; the fast trace runner re-executes the same experts",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prompt = build_forensic_prompt(("probe", "trufor"), request_mode="fast",
                                   fast_first_look=False)
    (OUT / "candidate_scripts.json").write_text(
        json.dumps({"schema": "sft_first_tool_scripts/1",
                    "system_prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                    "system_prompt_chars": len(prompt),
                    "samples": scripts},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "samples": len(samples),
                      "classes": manifest["counts"],
                      "first_tools": {s["sample_id"]: s["first_tool"] for s in samples}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
