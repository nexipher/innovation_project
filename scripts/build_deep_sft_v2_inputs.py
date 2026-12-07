#!/usr/bin/env python3
"""Assemble the §14.101 deep-judgement SFT v2 candidate inputs.

The run itself is executed by ``scripts/run_deep_sft_v2.py``: real PROBE /
TruFor / PIM, the fixed five-band prompt, and scripted assistant turns only
for the target dialogue.  This builder writes the manifest and the target
scripts; it does not run any expert.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/deep_sft_v2_20261207"

CAND = ROOT / "sft_data/sft_candidates_20261127"
DEEP = ROOT / "sft_data/sft_deep_local_20261202"
COV = DEEP / "coverage_contrast"
REG = DEEP / "trufor_region_20261202"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _replace_all(text: str, pairs) -> str:
    for old, new in pairs:
        text = text.replace(old, new)
    return text


def sample_index(path: Path) -> dict:
    data = load(path)
    return {item["sample_id"]: item for item in data["samples"]}


def script_index(path: Path) -> dict:
    data = load(path)
    return {item["sample_id"]: item for item in data["samples"]}


SAMPLES = {
    **sample_index(CAND / "manifest.json"),
    **sample_index(DEEP / "manifest.json"),
    **sample_index(COV / "manifest.json"),
    **sample_index(REG / "manifest.json"),
}

SCRIPTS = {
    **script_index(CAND / "candidate_scripts.json"),
    **script_index(DEEP / "candidate_scripts.json"),
    **script_index(COV / "candidate_scripts.json"),
    **script_index(REG / "candidate_scripts.json"),
}


def strip_legacy_field(text: str) -> str:
    for value in ("Real", "Uncertain", "AI-generated", "Fake"):
        text = text.replace(f'"whole_image_generation": "{value}", ', "")
        text = text.replace(f', "whole_image_generation": "{value}"', "")
    return text


def ensure_synthesis(script: dict) -> dict:
    """Fill a missing synthesis so the current verdict schema accepts it."""
    import re
    outputs = []
    for text in script["outputs"]:
        match = re.search(r"<verdict>\s*(\{.*\})\s*</verdict>", text, re.S)
        if match:
            payload = json.loads(match.group(1))
            if not payload.get("synthesis"):
                payload["synthesis"] = payload.get("report") or payload.get(
                    "verdict", "")
                replacement = json.dumps(payload, ensure_ascii=False)
                text = text[:match.start(1)] + replacement + text[match.end(1):]
        outputs.append(text)
    script["outputs"] = outputs
    return script


def rewrite_script(sample_id: str, replacements=()) -> dict:
    script = json.loads(json.dumps(SCRIPTS[sample_id]))
    script["outputs"] = [strip_legacy_field(item) for item in script["outputs"]]
    for old, new in replacements:
        script["outputs"] = [item.replace(old, new) for item in script["outputs"]]
    return ensure_synthesis(script)


def make_sample(sample_id: str, *, category: str, short_id: str, role: str,
                path: str, truth: tuple[str, str], note: str,
                mask_path: str | None = None, split: str = "train",
                kind: str = "autosplice_forged", group: str = "AutoSplice_Forged",
                source_path: str | None = None, extra: dict | None = None,
                whole: str | None = None) -> dict:
    row = {
        "sample_id": sample_id,
        "category": category,
        "short_id": short_id,
        "role": role,
        "split": split,
        "kind": kind,
        "group": group,
        "path": path,
        "source_path": source_path or path,
        "mask_path": mask_path,
        "ground_truth": truth[0],
        "task_truth": {
            "whole_image_generation": whole or truth[0],
            "local_manipulation": truth[1],
        },
        "selection_note": note,
        "screening_review_only": {},
    }
    if extra:
        row.update(extra)
    return row


def verdict(text: str) -> str:
    return f"<verdict>\n{text}\n</verdict>"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    scripts = []

    def add_existing(sample_id: str, category: str, short_id: str,
                     note: str, replacements=()):
        base = SAMPLES[sample_id]
        row = dict(base)
        row.update({
            "sample_id": sample_id,
            "category": category,
            "short_id": short_id,
            "role": "candidate",
            "selection_note": note,
        })
        manifest.append(row)
        script = rewrite_script(sample_id, replacements)
        scripts.append(script)

    # --- category 2: very low PROBE + reliable local strong evidence -----
    add_existing(
        "autosplice__55310__1__q95", "low_probe_reliable_local", "C2-1",
        "PROBE 0.0782 is low; TruFor 0.9992 on the newspaper rectangle is the "
        "local evidence. Rewrite the old 'low PROBE supports Real' sentence.",
        [("PROBE 0.0782 低于阈值，说明整图判别器倾向 Real；低 PROBE 不能清除局部高响应，二者回答不同问题。整图判 Real，局部判 Tampered，总体 Fake。",
          "PROBE 0.0782 位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，不建立 Real，也不排除局部编辑。TruFor 0.9992 的高响应覆盖报纸矩形且同区可靠性高；原图报纸矩形与信箱/瓷砖不连续，局部 Tampered；总体因局部篡改判 Fake。"),
         ('"report": "TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低分只说明整图倾向 Real，不能清除局部证据。"',
          '"report": "TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。"')])
    add_existing(
        "autosplice__48152__0__q95", "low_probe_reliable_local", "C2-2",
        "Corrected delivery box: the original [110,230,240,385] did not cover "
        "the boat; use [470,500,650,770] around the boat/truth region. Rewrite "
        "the old low-PROBE-Real sentence.",
        [("[110, 230, 240, 385]", "[470, 500, 650, 770]"),
         ("PROBE 的整图来源分数为 {{PROBE_SCORE}}，低于阈值，支持整图为 Real。",
          "PROBE 的整图来源分数为 {{PROBE_SCORE}}，位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，不建立 Real，也不排除局部编辑。")])

    # --- coordinate / PIM-primary rewrites --------------------------------
    add_existing(
        "autosplice__56646__0__q95", "coordinate_pim_primary", "C3-1",
        "Corrected box [0,0,745,1000] covers the PIM head/shoulder response; "
        "PIM is the primary local evidence, TruFor is reference.",
        [("[10, 70, 250, 370]", "[0, 0, 745, 1000]")])
    add_existing(
        "autosplice__71090__1__q95", "coordinate_fix", "C3-2",
        "The old [0,0,992,742] was yxyx-swapped; corrected [0,0,746,995] "
        "matches the upper tarp/truth region.",
        [("[0, 0, 992, 742]", "[0, 0, 746, 995]")])
    add_existing(
        "autosplice__55749__0__q95", "direct_close_after_coordinate_fix", "C4-1",
        "The old [406,105,859,988] was swapped; corrected [105,406,992,862] "
        "contains the full-image peak. Keep the single-TruFor close.",
        [("[406, 105, 859, 988]", "[105, 406, 992, 862]")])
    add_existing(
        "autosplice__45722__1__q95", "direct_close_after_coordinate_fix", "C4-2",
        "The old [70,568,863,853] only covered the right band; corrected "
        "[568,70,857,867] follows the lower boat body.",
        [("[70, 568, 863, 853]", "[568, 70, 857, 867]")])
    add_existing(
        "autosplice__60430__1__q95", "pim_call_for_reliability", "C4-3",
        "Keep the PIM call, but the reason is the low reliability at the "
        "wrist hotspot, not missing palm/newspaper coverage. Corrected box "
        "[0,466,988,1000].",
        [("[466, 0, 997, 984]", "[0, 466, 988, 1000]")])

    # --- content-edit contrast -------------------------------------------
    add_existing(
        "autosplice__40745__1__q95", "watermark_content_contrast", "C3-3",
        "Keep the whole sign group; PIM is the primary localisation, TruFor "
        "only the round-arrow reference. Final box [91,141,821,961].",
        [('"bbox": [40, 40, 300, 235]', '"bbox": [91, 141, 821, 961]')])
    add_existing(
        "autosplice__54029__1__q95", "watermark_content_contrast", "C3-4",
        "PASS counter-example: TruFor 0.9995 on the white clothing; keep the "
        "content-edit contrast and update the PROBE wording.",
        [("PROBE 0.7219 高于 0.5，但它是整图判别器的原始分数，不定位、也不是校准概率；原图其余场景的照片连续性只是视觉观察，不能替代独立的整图来源测量。整图来源因此保留 Uncertain，不写成 Real；局部 Tampered 支撑总体 Fake。",
          "PROBE 0.7219 位于 [0.6,0.8) 较高档，增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake；本案的总体 Fake 主要由局部 Tampered 支撑。局部 TruFor 0.9995 的高响应落在右侧白色衣物且同区可靠性高，原图该处边界较直，局部 Tampered；PIM 不补测不会改变这一局部判断。"),
         ('"report": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 只有整图高分、没有独立的整图来源支撑，整图 Uncertain，总体由局部篡改判 Fake。"',
          '"report": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。"'),
         ('"synthesis": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 只有整图高分、没有独立的整图来源支撑，整图 Uncertain，总体由局部篡改判 Fake。"',
          '"synthesis": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。"')])

    # --- category 1: high PROBE unedited generated -----------------------
    new_rows = [
        ("mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95",
         "high_probe_unedited_generated", "C1-1",
         "dataset/mnw_div2k/Fake/ByteDance_Seedream_v4/ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423.jpg",
         "Four men in front of a brick wall; generated whole image, no local edit. PROBE 0.999982.",
         "mnw_fake"),
        ("mnw__Fake__Google_Imagen4__8e423fb__q95",
         "high_probe_unedited_generated", "C1-2",
         "dataset/mnw_div2k/Fake/Google_Imagen4/Google_Imagen4_8e423fb379e2406c8884a9163.jpg",
         "Brick wall with a Caution: Wet Paint sign; generated whole image, no local edit. PROBE 0.999791.",
         "mnw_fake"),
        ("mnw__Fake__Midjourney_v7__b8114c6__q95",
         "high_probe_unedited_generated", "C1-3",
         "dataset/mnw_div2k/Fake/Midjourney_v7/Midjourney_v7_b8114c6e2d8f4214bfedbc1d2.jpg",
         "People walking up outdoor stairs; generated whole image, no local edit. PROBE 0.999773.",
         "mnw_fake"),
    ]
    for sid, category, short, path, note, kind in new_rows:
        manifest.append(make_sample(
            sid, category=category, short_id=short, role="candidate",
            path=path, truth=("Fake", "Not tampered"), note=note,
            kind=kind, group="MNW_Generated",
            source_path=path, whole="AI-generated",
            extra={"probe_screening": None}))
        scripts.append({
            "sample_id": sid,
            "call_order": ["probe", "trufor", "pim"],
            "outputs": [
                "<planning>\nSuspected Region: none\nVisual Observation: 画面主体和纹理完整，先确认整图来源。\nSuspected Anomalies: 暂无明显内容变化；先测 PROBE。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>",
                "<planning>\nSuspected Region: none\nVisual Observation: PROBE 返回后，画面仍以自然纹理和结构为主；需要一位局部专家确认是否存在内容添加/删除/替换，而不是把纹理响应直接当成编辑。\nSuspected Anomalies: 局部问题尚未测量。\nTool Target & Hypothesis: <call_trufor></call_trufor> —— 检查局部异常响应和可靠性。\n</planning>\n<call_trufor></call_trufor>",
                "<planning>\nSuspected Region: none\nVisual Observation: TruFor 已返回；热区主要落在纹理/边缘，没有形成可描述的内容替换边界。再用 PIM 补一张异常热图，确认同一区域是否有内容变化。\nSuspected Anomalies: 局部疑点仍未解决。\nTool Target & Hypothesis: <call_pim></call_pim> —— 复核 TruFor 热区，PIM 只返回热图。\n</planning>\n<call_pim></call_pim>",
                "<reasoning>\nPROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑。进入高档不等于必判 Fake；本案没有可核对的全局反证（不是用“画面自然”或局部低分来降权），因此总体仍判 Fake，certainty 取 Medium。TruFor 的局部分数为 {{TRUFOR_SCORE}}；热区落在纹理/边缘，未形成内容添加、删除或替换的边界。PIM 同区热图也没有补出连贯的内容变化。局部编辑问题已有测量，结论为 Not tampered；总体 Fake 与局部 Not tampered 不矛盾。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
            ],
        })

    # --- watermark contrast ---------------------------------------------
    watermark_rows = [
        ("wm_mnw_imagen_brick__original", "C3-5", "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_brick__original.jpg", "Controlled visible Imagen watermark on a generated brick-wall image; watermark is non-content."),
        ("wm_mnw_imagen_couple__original", "C3-6", "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_couple__original.jpg", "Controlled visible Imagen watermark on a generated couple-on-steps image; watermark is non-content."),
    ]
    for sid, short, path, note in watermark_rows:
        manifest.append(make_sample(
            sid, category="watermark_non_content", short_id=short,
            role="candidate", path=path,
            truth=("Fake", "Not tampered"), note=note,
            kind="controlled_watermark", group="MNW_Generated_Watermark",
            source_path=path, whole="AI-generated",
            extra={"controlled_watermark": True,
                   "watermark_text": "Imagen",
                   "watermark_bbox_norm": [954, 771, 992, 986]}))
        scripts.append({
            "sample_id": sid,
            "call_order": ["probe", "trufor", "pim"],
            "outputs": [
                "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: 画面右下角有一个可见的“Imagen”水印；其余内容完整。\nSuspected Anomalies: 水印区域可能触发局部高响应；先测整图来源。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>",
                "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: PROBE 返回后，先检查右下角水印区域的局部响应；水印是可见的非内容结构，不等于内容编辑。\nSuspected Anomalies: 水印区域是高响应候选，但需要确认响应是否恰好落在水印上。\nTool Target & Hypothesis: <call_trufor>[930, 750, 1000, 1000]</call_trufor> —— 检查水印区域的异常与可靠性。\n</planning>\n<call_trufor>[930, 750, 1000, 1000]</call_trufor>",
                "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: TruFor 的主要高响应落在右下角水印及其边缘；水印位置、形状和文字可见。再用 PIM 复核同一区域，确认是否有水印之外的内容变化。\nSuspected Anomalies: 水印本身不是内容添加/删除/替换；仍需看水印外是否有独立内容热点。\nTool Target & Hypothesis: <call_pim>[930, 750, 1000, 1000]</call_pim> —— 复核水印区域，PIM 只返回热图。\n</planning>\n<call_pim>[930, 750, 1000, 1000]</call_pim>",
                "<reasoning>\nPROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 {{TRUFOR_SCORE}}；高响应恰好落在右下角可见的“Imagen”水印及其边缘。PIM 的热图峰值在画面中部/其他内容区域，并不落在右下角水印上；PIM 无可靠性图，也没有在该处补出连贯的内容变化边界。TruFor 的水印响应可由可见水印解释；PIM 的独立峰值缺少内容变化支撑，不能据此判 Tampered。水印/logo 是非内容结构，不能被当作内容添加、删除或替换；局部因此判 Not tampered。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。\", \"synthesis\": \"PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
            ],
        })

    # --- rewrite 45883: overall Fake, local Uncertain --------------------
    manifest.append({
        **SAMPLES["autosplice__45883__1__q95"],
        "category": "high_probe_edited_local_uncertain",
        "short_id": "C1-4",
        "role": "candidate",
        "selection_note": ("Edited image, high PROBE 0.9802: overall Fake while "
                           "local stays Uncertain; do not use natural lighting "
                           "to lower the global score."),
    })
    scripts.append({
        "sample_id": "autosplice__45883__1__q95",
        "call_order": ["trufor", "pim", "probe"],
        "outputs": [
            "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: 女子对着麦克风唱歌，头部/上身与背景之间略有生硬；先检查该区域的局部响应。\nSuspected Anomalies: 头部/上身是具体疑点。\nTool Target & Hypothesis: <call_trufor>[10, 50, 360, 220]</call_trufor> —— 检查局部异常与可靠性。\n</planning>\n<call_trufor>[10, 50, 360, 220]</call_trufor>",
            "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: TruFor 的高响应只覆盖面部/颈部一小片，可靠性中等偏低；头部/肩部的大部分疑点未被覆盖。\nSuspected Anomalies: 需要 PIM 复核同一区域，确认是否能补出连贯的内容边界。\nTool Target & Hypothesis: <call_pim></call_pim> —— 同区覆盖不足，补一张热图。\n</planning>\n<call_pim></call_pim>",
            "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: PIM 的高响应仍集中在面部/颈部，没有覆盖头发和肩部的大部分疑点；局部证据未形成连贯边界。\nSuspected Anomalies: 局部只能保留 Uncertain；还需补测整图来源。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>",
            "<reasoning>\nTruFor 的局部分数为 {{TRUFOR_SCORE}}，低于阈值；高响应只落在面部/颈部一小片，同区可靠性中等偏低。PIM 的热图仍主要覆盖面部/颈部，没有覆盖头发和肩部的大部分疑点，也没有形成连贯的内容变化边界；局部因此保留 Uncertain，而不是 Tampered 或 Not tampered。PROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑，可支持总体 Fake；自然光照或局部 Uncertain 不能压低这个全局强信号，本案也没有可核对的全局反证。因此总体判 Fake，局部 Uncertain。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 只在面部/颈部有局部响应，未形成连贯内容边界，局部 Uncertain。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor/PIM 的热图覆盖不足，局部 Uncertain。\"}\n</verdict>",
        ],
    })

    # Targeted rewrites requested in the preliminary review.
    for script in scripts:
        if script["sample_id"] == "autosplice__60430__1__q95":
            script["outputs"][1] = (
                "<planning>\n"
                "Suspected Region: [0, 466, 988, 1000]\n"
                "Visual Observation: TruFor 的主要响应在右手/手腕；该处是本次最具体的局部热点，"
                "但同区可靠性偏低，不能只凭分数确认编辑。\n"
                "Suspected Anomalies: 需要 PIM 核实这一处热点本身的证据质量，而不是要求热图"
                "覆盖手掌、报纸或前臂的全部区域。\n"
                "Tool Target & Hypothesis: <call_pim></call_pim> —— 复核手腕热点的响应质量；"
                "PIM 只返回热图。\n"
                "</planning>\n<call_pim></call_pim>")
            script["outputs"][-1] = (
                "<reasoning>\n"
                "TruFor 的局部分数为 {{TRUFOR_SCORE}}，区域内高响应面积约 "
                "{{TRUFOR_REGION_HIGH_PCT}}，区域可靠性均值 {{TRUFOR_REGION_CONF_MEAN}}、"
                "低可靠 {{TRUFOR_REGION_LOWCONF_PCT}}；主要响应在右手/手腕，该处可靠性偏低。"
                "PIM 同区复核的高响应面积约 13.5%，在手腕附近及人物右侧有额外响应，与 TruFor 的"
                "手腕响应相连；PIM 没有可靠性图，但它补出的位置与人物边界一致。局部按 Tampered；"
                "整图来源未测；局部 Tampered 使总体为 Fake。\n"
                "</reasoning>\n<verdict>\n"
                "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
                "\"suspicious_regions\": [{\"bbox\": [0, 466, 988, 1000], "
                "\"reason\": \"TruFor 主要响应在手腕且该处可靠性偏低；PIM 在手腕附近及人物右侧"
                "补出额外响应，人物边界与背景不连续。\", \"evidence\": [\"{{TRUFOR_ID}}\", "
                "\"{{PIM_ID}}\"]}], \"certainty\": \"Medium\", \"primary_evidence\": "
                "[\"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"人物手腕有 TruFor 主要响应"
                "且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，局部按篡改；"
                "局部 Tampered 使总体为 Fake。\", \"synthesis\": \"TruFor 的手腕热点可靠性偏低，"
                "不能单独确认；PIM 在手腕附近及人物右侧补出额外响应，并与人物边界一致，局部按 "
                "Tampered；整图来源未测，局部 Tampered 使总体为 Fake。\"}\n</verdict>")
        if script["sample_id"] == "autosplice__40745__1__q95":
            script["outputs"][-1] = (
                "<reasoning>\n"
                "PROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.8,1] 高档，大幅增强整图 AI 生成"
                "嫌疑；但本案的局部 Tampered 不依赖 PROBE 推断。TruFor 的局部分数为 "
                "{{TRUFOR_SCORE}}，高响应只落在圆形箭头牌，作为该牌附近的参考；它不能单独"
                "覆盖整组路牌。PIM 同区复核的高响应面积约 38.9%、峰值约 0.996，覆盖整块标志组"
                "（圆形箭头牌、菱形牌和空白横牌），是本例的主要定位依据；原图牌组与天空、立柱"
                "的边界和空白横牌的形状与 PIM 热区对得上。局部 Tampered 只确认整组路牌区域，"
                "空白横牌的具体编辑方式仍未确认；总体因局部篡改判 Fake，certainty Medium。\n"
                "</reasoning>\n<verdict>\n"
                "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
                "\"suspicious_regions\": [{\"bbox\": [91, 141, 821, 961], "
                "\"reason\": \"PIM 高响应覆盖整组路牌（面积约 38.9%，峰值约 0.996），"
                "牌组与天空/立柱边界、空白横牌形状与热区对齐；TruFor 仅在圆形箭头牌附近提供参考。"
                "\", \"evidence\": [\"{{PIM_ID}}\", \"{{TRUFOR_ID}}\"]}], "
                "\"certainty\": \"Medium\", \"primary_evidence\": [\"{{PIM_ID}}\", "
                "\"{{TRUFOR_ID}}\", \"{{PROBE_ID}}\"], "
                "\"report\": \"PIM 覆盖整组路牌，是主要定位依据；TruFor 只在圆形箭头牌附近提供参考；"
                "局部 Tampered，总体 Fake。\", \"synthesis\": \"PIM 的广域高响应覆盖圆形箭头牌、"
                "菱形牌和空白横牌，牌组边界与热区对齐，是主要定位依据；TruFor 仅在箭头牌附近"
                "提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；"
                "总体因局部篡改判 Fake。\"}\n</verdict>")

    # Remove legacy overall-semantics wording from every final target.  The
    # verdict in the target is the unified overall truth; the old
    # whole_image_generation/Uncertain sentence must not contradict it.
    legacy = [
        ("整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
         "整图来源未测；局部 Tampered 使总体为 Fake。"),
        ("整图来源未测，保持 Uncertain。",
         "整图来源未测；局部 Tampered 支撑总体 Fake。"),
        ("整图来源未测，保持不确定",
         "整图来源未测；局部 Tampered 使总体为 Fake"),
        ("整图按 Uncertain，总体因局部篡改判 Fake",
         "PROBE 高档支持总体 Fake；局部 Tampered 使总体为 Fake"),
        ("整图 Uncertain，总体因局部篡改判 Fake",
         "PROBE 高档支持总体 Fake；局部 Tampered 使总体为 Fake"),
        ("PROBE 高分只说明整图来源存疑，整图 Uncertain，总体 Fake。",
         "PROBE 高档支持总体 Fake；局部 Tampered，总体 Fake。"),
        ("整图来源低分支持真实拍摄；",
         "PROBE 低档只减弱 AI 生成嫌疑；"),
        ("PROBE 低分支持整图 Real；",
         "PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；"),
        ("整图来源仅有 PROBE 高分，保持不确定",
         "PROBE 高档支持总体 Fake；局部 Tampered 也成立，总体 Fake"),
    ]
    for script in scripts:
        script["outputs"] = [
            _replace_all(text, legacy) for text in script["outputs"]]
        import re
        match = re.search(r"<verdict>\s*(\{.*\})\s*</verdict>",
                          script["outputs"][-1], re.S)
        if not match:
            raise SystemExit(f"no final verdict: {script['sample_id']}")
        target = json.loads(match.group(1))
        # The controller fills this compatibility field from the overall
        # verdict; the target copy must agree so the run's parity check is
        # meaningful.
        target["whole_image_generation"] = target["verdict"]
        script["verdict"] = target

    manifest_by_id = {row["sample_id"]: row for row in manifest}
    # Deduplicate while preserving order; an existing sample appears once.
    ordered = []
    seen = set()
    for row in manifest:
        if row["sample_id"] in seen:
            continue
        seen.add(row["sample_id"])
        ordered.append(row)

    (OUT / "manifest.json").write_text(
        json.dumps({"schema": "deep_sft_v2_manifest/1", "samples": ordered},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    script_by_id = {row["sample_id"]: row for row in scripts}
    ordered_scripts = [script_by_id[row["sample_id"]] for row in ordered
                       if row["sample_id"] in script_by_id]
    (OUT / "candidate_scripts.json").write_text(
        json.dumps({"schema": "deep_sft_v2_scripts/1", "samples": ordered_scripts},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT/'manifest.json'} ({len(ordered)} samples)")
    print(f"wrote {OUT/'candidate_scripts.json'} ({len(ordered_scripts)} scripts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
