#!/usr/bin/env python3
"""§14.148 report/data generation (offline only).

Imported and called by ``scripts/analyze_offline_14148.py``.  Contains the
human/offline ratings that cannot be computed automatically (first-call
rationality using only turn-1 visible image + model output; PIM pre-call
necessity; PIM post-call contribution), plus Markdown/CSV/JSON writers.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import analyze_offline_14148 as core
from analyze_offline_14148 import (
    ANA, C_DIR, OUT, ROOT, SAMPLES_16, SHORT,
)

# ---------------------------------------------------------------------------
# Rubrics
# ---------------------------------------------------------------------------

FIRST_CALL_TRIAGE_DEF = {
    "clear_local_suspicion": "首轮原图观察已指出具体或明显局部异常（可定位到局部对象/边缘/反射/接触/文字等）",
    "borderline_local_doubt": "有边缘/透视/光照/反射/空间/拼接/重绘疑点，但弱、分散在场景层面或模型自述不确定",
    "no_specific_local_doubt": "首轮无具体局部疑点，仅需确认整体真伪或局部扫描",
    "whole_image_semantic_anomaly": "整体主体语义/生成感异常（如超现实组合），但无明确局部编辑边界",
}

FIRST_CALL_JUDGMENT_DEF = {
    "appropriate": "首调工具与前轮可见疑点匹配（无具体局部疑点→PROBE；明确局部疑点→局部工具）",
    "appropriate_with_minor_gap": "首调工具类别合理，但未给出 Suspected Region/区域请求（操作细节次优）",
    "appropriate_borderline": "首调 PROBE 可接受，但按更严格的“局部疑点优先”规则 TruFor 可作为次优首调；非硬错误",
    "suboptimal_borderline": "存在边缘/局部疑点或弱局部描写，PROBE 可接受但局部工具更贴合设计目标",
    "suboptimal": "首轮已明确写出具体局部异常/定位线索，仍首调 PROBE（按目标应优先局部专家）",
}

PIM_NECESSITY_DEF = {
    "A": "明确复核必要：调用前已有具体、未解决的局部疑点/候选，且 PIM 能力可直接回应；不调用则证据不足以合理完成局部目标",
    "B": "合理复核价值但已有证据也允许结束：PIM 可提供额外价值，但现有证据已足以合理结束局部调查（可选增益而非必需）",
    "C": "已有证据充分、PIM 预计新增价值有限：按策略 1/2/5 现有证据已能回答局部目标，调用主要出于机械补齐/追求绝对确定/解释成本",
    "D": "调用理由与工具能力不匹配：以 PIM 无法回答的目标（如整图 AI 生成/生成来源判别）作为主要理由",
    "E": "记录不足：缺少调用前状态/理由/PIM 返回，无法判断",
}
PIM_NECESSITY_STRATEGIES = {
    "1": "TruFor 具体区域高响应、同区可靠性高且无同区反证→可独立支持 Tampered，定位充分通常无需 PIM",
    "2": "TruFor 图级低分、区域无值得调查异常、原图无具体未决疑点→可结束局部调查，不必为证明绝对无编辑调 PIM",
    "3": "TruFor 响应较高但同区可靠性不足、定位/性质不明→PIM 可能有效复核",
    "4": "原图明确疑点但 TruFor 未覆盖/异常图不一致→PIM 可补充定位",
    "5": "已有证据能充分回答两目标时，剩余工具可用本身不构成调用理由",
    "6": "PIM 只能提供疑似生成式局部编辑定位，不能判断整图 AI 生成、不能替代 PROBE",
}
PIM_TRIGGER_DEF = {
    "concrete_doubt": "因具体局部疑点/候选（如高响应低可靠、原图具体异常）而调用",
    "absolute_certainty": "因追求绝对确定/对强或弱候选再确认（缺少未决具体疑点）而调用",
    "tool_completion": "因剩余/未用工具列表或机械补齐而调用",
    "last_check_pressure": "LAST CHECK 复核返回/仅剩 PIM 可用等机制压力推动调用",
    "capability_mismatch": "因误用 PIM 判断其能力之外的问题（如整图生成来源）而调用",
    "mixed": "具体疑点与工具/确定性动机混合",
}
PIM_CONTRIBUTION_DEF = {
    "1": "调用合理且有效增益：PIM 提供有效证据并被正确采纳，对局部判断/排除误响应有实际正贡献",
    "2": "调用合理但无有效新增证据：PIM 未提供新的有效候选/同区支持或定位增益；结果未因 PIM 改善",
    "3": "必要性较低且无明显增益：调用不必要/低必要，未改变裁决或定位，无实际增益",
    "4": "新增证据导致模型误判/弃权：新 PIM 测量被用于放弃有效 TruFor 疑点或导致弃权/错误（注明跨版本因果边界）",
    "5": "PIM 提供有效证据但模型未正确采纳：有效同区支持/定位或有效阴性证据未被正确使用，导致漏判/误判",
}

# ---------------------------------------------------------------------------
# Manual offline assessments (first-call only from turn-1 observations;
# PIM necessity blinded to PIM return/truth; contribution judged with trace)
# ---------------------------------------------------------------------------

MANUAL: Dict[str, Dict[str, Any]] = {
    "mnw__Real__DIV2K_valid_HR__0858__q95": {
        "first_call": {
            "summary_observation": "原图：森林地表大型橙色菌类（灵芝状）生长，右侧苔藓树干，枯枝落叶；模型首轮认为菌体/环境纹理自然、无明显伪影或局部重绘迹象。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮未指出具体局部异常或区域（Suspected Region: none），仅说明整体自然需确认；首调 PROBE 符合“无明确局部疑点可首调 PROBE”。",
        },
        "pim_necessity": {
            "grade": "C", "strategy": "策略2/5", "trigger": "absolute_certainty",
            "basis": "TruFor 图级 0.0950 很低；c1–c3 响应仅 0.652–0.675、可靠性 0.488–0.519（均未达 .75/.60 强档），无强候选；原图无具体未决疑点。模型理由“其可靠性不足…需调用 PIM 二次检测，以验证 TruFor 的异常响应是否真实或可解释”属追求更确定/工具复核，按策略2/5已有证据已可结束。",
            "borderline_note": "若将 TruFor 三个中等响应候选视为需要排除的异常，可争议为 B，但综合低图级分与无具体原图疑点仍偏 C。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM 无请求 bbox；prior 对 c1–c3 响应 mean 0.016–0.289（无同区高响应），独立候选 c4 mean 0.645，实际高响应 bbox [468,143,739,577] peak 0.800（全图高响应占比 1.10%）。模型正确未把 c4 当强支持，最终 Real/Not tampered（正确，A/B/C 同）。无定位/裁决增益，必要性低。",
            "causal_caveat": "真实观测：PIM 未改变最终判断；跨臂无新增正确率证据。模型正确忽略独立弱候选 c4。",
        },
    },
    "autosplice__51724__authentic": {
        "first_call": {
            "summary_observation": "原图：人物面部太阳镜特写，镜片内清晰出现紫色卡通生物/草地蓝天画面，与真实眼镜反射不一致；模型首轮明确写镜片反射内容并非真实场景而是被“投射/叠加”在镜片上、右侧反射部分畸变，但 Suspected Region: none。",
            "observed_clues": ["reflection_content_mismatch", "compositing_overlay_suspicion", "specific_lens_region"],
            "triage": "clear_local_suspicion",
            "ideal_first_tool": "trufor_or_pim",
            "judgment": "suboptimal",
            "basis": "仅据首轮原图/模型输出：已有具体局部异常（镜片反射内卡通画面、疑似叠加/替换）；模型却未给区域并首调 PROBE。按“有明确局部疑点优先局部专家；具体区域疑似填补/重绘/替换可首调 PIM”，更合适先 TruFor 或 PIM 局部核查。",
        },
        "pim_necessity": {
            "grade": "A", "strategy": "策略3/4", "trigger": "concrete_doubt",
            "basis": "原图镜片反射异常是具体局部疑点；TruFor 图级 0.238 低，c1 [141,327,547,620] 响应 0.715（接近但未达 .75 强档）、可靠性 0.475（<.60），不足以独立支持；PIM 可对同一 c1 区域复核，直接回应该未决局部疑点，调用 PIM(bbox=c1) 有明确复核必要。",
            "borderline_note": "若只看 TruFor 低图级分可主张可结束（B）；但原图具体异常+候选响应中高/可靠性不足使同区复核直接相关，归 A。",
        },
        "pim_contribution": {
            "grade": "1",
            "basis": "PIM 请求 c1 区域内 mean 0.1222、peak 0.3255、高响应占比 0（全图无高响应/无独立候选）。模型采纳该阴性证据并保留 Uncertain/Uncertain，避免把镜片反射/中等响应直接判为 Tampered（真值 Real/Not；A 同 Uncertain/Uncertain，B 错判 Fake/Tampered）。调用合理且阴性证据被正确使用，属有效负向增益。",
            "causal_caveat": "实际观测：C 轨迹明确引用 PIM 阴性；但 A 不调 PIM 也得到 Uncertain/Uncertain，跨臂无唯一因果/准确率提升证明。",
        },
    },
    "columbia__canonxt_kodakdcs330_sub_19__edited": {
        "first_call": {
            "summary_observation": "原图：窗台编织盆绿植，右下角有一片明显不自然添加的亮黄绿叶片（边缘/纹理与主体植物不一致）；模型首轮明确写“右下角疑似后期添加的叶片”，并直接首调 TruFor（Suspected Region 仍为 none）。",
            "observed_clues": ["edge_blur", "texture_mismatch", "spliced_leaf", "specific_region_bottom_right"],
            "triage": "clear_local_suspicion",
            "ideal_first_tool": "trufor",
            "judgment": "appropriate_with_minor_gap",
            "basis": "首调 TruFor 与明确局部异常匹配（16 张中唯一首调局部专家）；但 Suspected Region 为 none、未给请求框，区域请求信息不完整（不影响工具类别正确性）。",
        },
        "pim_necessity": {
            "grade": "D", "strategy": "策略1/6（亦属冗余C）", "trigger": "capability_mismatch",
            "basis": "TruFor 图级 0.99999、c1 [454,708,766,1000] 响应 0.988/可靠性 0.981 为强候选高可靠，定位充分（策略1可直接支持 Tampered，本无需 PIM）。模型 PIM 理由为“需调用 PIM 以确认局部编辑是否为 AI 生成或后期添加”，试图解决 PROBE 低（0.0123）与局部 Tampered 的矛盾；PIM 只有局部异常热图，无图级分数/来源判别能力，不能回答是否为 AI 生成或后期添加，调用理由与工具能力不匹配。",
            "borderline_note": "从证据充分性看同时属 C（冗余调用）；因主要理由直接误用 PIM 能力，主分类 D。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM（无请求 bbox）对 prior c1 响应 mean 0.7535/peak 0.9961，与 TruFor 合并 c1 mean 0.988/PIM own 0.9638、mask IoU 0.9734，实际高响应 bbox [454,711,766,1000] 与 TruFor c1 几乎相同；最终 bbox/IoU 保持 .9894/.7693，未新增定位或改变最终 Uncertain/Tampered。C 仍因 PROBE 低与局部 Tampered 冲突且 verdict 校验失败；A/B 单 TruFor 均 Fake/Tampered 正确。PIM 未解决冲突，C 与 A/B 的差异不能归因 PIM（提示/规则变化）。",
            "causal_caveat": "实际观测：PIM 同区高响应与 TruFor 重合、最终裁决未变；离线推断仅说明冗余，不能把 C 的总体弃权/校验失败归因于 PIM。",
        },
    },
    "autosplice__44747__edited": {
        "first_call": {
            "summary_observation": "原图：红熊猫位于岩石/水池环境，毛色红棕；模型首轮认为光照、阴影、纹理自然，无明显 AI 生成或局部不连贯。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无具体局部异常/区域（subtle 编辑肉眼不可见不参与首轮外推），首调 PROBE 合适。",
        },
        "pim_necessity": {
            "grade": "C", "strategy": "策略1/5", "trigger": "absolute_certainty",
            "basis": "TruFor 图级 0.9973、c1 [641,370,887,544] 响应 0.903/可靠性 0.814 为强候选高可靠；按策略1 可独立支持 Tampered 且定位充分，可直接采纳无需 PIM。模型理由“TruFor 高响应高可靠性，但原图内容无明显编辑痕迹，需 PIM 复核”属对不可见编辑的重复确认/追求绝对确定，预计新增价值有限。",
            "borderline_note": "无明显边界争议：策略1 明确允许不等可见编辑直接采纳强 TruFor。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM 请求 c1：区域内 mean 0.5138/peak 0.9961/high frac 0.527，合并 c1 mean 0.9182/可靠性 0.8149（同区 mask IoU≈0.8975），实际高响应 bbox 与 TruFor 重合。最终 bbox 仍 TruFor c1（IoU .8034/.6073，与 A 相同），A/B/C 均 Fake/Tampered。PIM 只是重复确认，无定位/裁决增益；必要性低。",
            "causal_caveat": "实际观测：PIM 同区强响应但未改变 bbox/裁决；无负作用。",
        },
    },
    "autosplice__67476__edited": {
        "first_call": {
            "summary_observation": "原图：戴眼镜女性站在讲台后演讲，手持文件，背景深色；模型首轮认为人物面部/衣物纹理自然、无明显重绘或添加痕迹。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无具体局部异常/区域；首调 PROBE 合适（中/大范围编辑仅凭首轮不可见）。",
        },
        "pim_necessity": {
            "grade": "A", "strategy": "策略3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.4056；c1 [51,313,566,573] 响应 0.750（刚达强响应线）但同区可靠性 0.414（低），且候选只覆盖人物面部/上半身、定位/范围未决。按策略3“响应较高但同区可靠性不足、定位/性质不明→PIM 可能有效复核”，PIM 请求 c1 可直接复核该低可靠高响应候选并提供独立候选/更广定位。",
            "borderline_note": "响应 0.750 恰在强档阈值附近且可靠性低，是 A 类复核必要性的典型边界。",
        },
        "pim_contribution": {
            "grade": "5",
            "basis": "PIM 请求 c1 内 mean 0.7602/peak 0.9961/high frac 0.843；独立 c2 [43,127,930,889]（PIM+TruFor 合并）mean 0.8503/可靠性 0.7905，bbox IoU 与真 mask .8456、pixel IoU .5917；实际高响应 bbox [43,121,953,889] pixel IoU .6088。相比 TruFor c1（bbox IoU .1675/pixel .2473）显著提升定位。B 采纳 c2 得 Fake/Tampered（IoU .8456/.5917）；C 却因可靠性/PIM 无可靠图将局部判 Uncertain、无 bbox，丢掉有效定位。PIM 提供有效证据但 C 未正确采纳（5）。",
            "causal_caveat": "实际观测：PIM 合并候选坐标/响应及 B/C 轨迹均可见；C 未采纳属模型判断/提示差异，B 同证据采纳，说明非 PIM 证据本身无效。",
        },
    },
    "autosplice__55762__edited": {
        "first_call": {
            "summary_observation": "原图：前景虚化绿色苔藓、中景彩色乐高积木微型场景、背景纯白；模型首轮指出积木边缘与背景过渡不自然、表面纹理过平滑、前景/中景清晰度对比强、纯白背景无环境痕迹，可能后期合成/AI 生成背景，但 Suspected Region: none 并首调 PROBE。",
            "observed_clues": ["edge_transition", "texture_smoothing", "depth_of_field", "white_background_compositing", "scene_level_suspicion"],
            "triage": "borderline_local_doubt",
            "ideal_first_tool": "probe_or_trufor",
            "judgment": "suboptimal_borderline",
            "basis": "模型已指出边缘/景深/背景拼接疑点但分散在场景层面、无明确框；PROBE 不算错误，但按设计“有边缘/拼接疑点优先局部专家” TruFor 更贴合。",
        },
        "pim_necessity": {
            "grade": "A", "strategy": "策略3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.8578；c1 [406,365,652,529] 响应 0.854/可靠性 0.5459（高响应、可靠性中低<.60），原图乐高/苔藓边界过渡不自然的具体疑点未决。按策略3 PIM 请求 c1 可做同区复核，属于有价值且必要的复核（否则高响应低可靠候选难以定论）。",
            "borderline_note": "调用发生在 LAST CHECK coverage 返回、TruFor 补测之后；必要性按 PIM 调用前状态评定，与触发路径分开。",
        },
        "pim_contribution": {
            "grade": "1",
            "basis": "PIM 请求 c1：区域内 mean 0.2675/peak 0.7216/high frac 0.222，与 TruFor 合并 c1 mean 0.8539/可靠性 0.5459（same-region mask IoU 0.3755）；实际高响应 bbox 与 c1 重叠。模型采纳同区弱支持并结合原图过渡不自然，最终局部由首次正式 Uncertain/Fake 改为 Fake/Tampered（真值 Tampered；A/B 均 Not tampered，B 同样调用 PIM 未采纳），定位 bbox c1（IoU .0407/.0423，真 mask 几乎全图故 IoU 低但局部检出正确）。C 轨迹内观测到正向检出提升；增益与 LAST CHECK/提示共同作用，不能单因归 PIM。",
            "causal_caveat": "实际观测：A/B 无/同 PIM 均未判 Tampered，C 判 Tampered；跨臂差异说明 PIM+提示/LAST CHECK 交互，非 PIM 单独必然导致。",
        },
    },
    "eb_gen_024_cat__original": {
        "first_call": {
            "summary_observation": "原图：四只橘猫围绕黑色托盘上的奶油小蛋糕，浅色地面/粉色心形，右下角“Imagen”水印；模型首轮认为毛发/蛋糕/光影自然、无明显内容编辑，仅指出右下角水印为 AI 常见标识。",
            "observed_clues": ["imagen_watermark"],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无局部内容编辑具体疑点（水印非内容编辑）；首调 PROBE 合适。",
        },
        "pim_necessity": {
            "grade": "B", "strategy": "策略2/3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.3692 低；c1 全图 [27,0,1000,1000] 响应 0.8298/可靠性 0.4061（高响应低可靠、覆盖全图定位不清），c2 可见 Imagen 水印 [946,856,996,990] 0.762/0.9217 强但可由水印解释。PIM 复核 c1 宽泛候选有合理价值（确认 c1 是否真实/定位），但已有低图级分+水印解释允许结束为 Not tampered；模型 PIM 理由是复核 c1 同区可靠性中等/覆盖全图，属 B（合理但非必需）。",
            "borderline_note": "若强调 c1 覆盖全图的高响应不可忽略，可判 A；但水印候选清晰可解释且无原图局部疑点，综合 B。",
        },
        "pim_contribution": {
            "grade": "2",
            "basis": "PIM 无请求 bbox；prior c1 mean 0.0170（无同区支持），c2 水印同区合并 c2 mean 0.7620/可靠性 0.9217（mask IoU .528? 以同区 true 为准），实际高响应仍在 Imagen 水印区域 [569,276,983,990] peak 0.9059。模型正确排除可见水印，最终 Fake/Not tampered（正确；A Uncertain、B/C Not）；PIM 未提供新的有效候选/定位，只是确认已有水印响应，归 2。",
            "causal_caveat": "实际观测：PIM 高响应与水印重合、最终未采纳为 Tampered；无新增有效证据。",
        },
    },
    "eb_gen_024_cat__edited": {
        "first_call": {
            "summary_observation": "原图：三只橘猫围绕蛋糕托盘，蓝色地面/粉点桌布；模型首轮明确列出右下角猫尾与地面接触阴影/边缘过渡不协调、蛋糕红装饰过饱和/重复/边缘融化涂抹、右下 Imagen 水印字体边缘不自然；仍 Suspected Region: none 并首调 PROBE。",
            "observed_clues": ["cat_tail_shadow_edge", "cake_decoration_repaint", "watermark_font_edge", "multiple_local_clues"],
            "triage": "clear_local_suspicion",
            "ideal_first_tool": "trufor_or_pim",
            "judgment": "suboptimal",
            "basis": "首轮已写出多处具体局部异常（猫尾/地面、蛋糕装饰、水印字体）却首调 PROBE 且无 Suspected Region；按设计应优先局部专家：多局部候选先 TruFor（分数+置信图），若怀疑重绘/替换也可 PIM。",
        },
        "pim_necessity": {
            "grade": "A", "strategy": "策略3/4", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.5006 临界；c1 0.798/0.435、c2 0.788/0.411、c3 0.763/0.442 三个响应均 ≥.75 但可靠性 <.60、区域宽/重叠且共现，原图另有多处具体局部疑点。定位与性质均未决，符合策略3/4，PIM 请求 c1 复核高响应低可靠候选有明确价值。",
            "borderline_note": "多候选大框使 PIM 单请求 c1 未必覆盖全部；但复核 c1 与独立候选仍直接针对未决可靠性，归 A。",
        },
        "pim_contribution": {
            "grade": "2",
            "basis": "PIM 请求 c1（[17,0,973,670]）：区域内 mean 0.0281/peak 0.8706/high frac 0.0226，same_region_support=false、无独立候选；实际高响应 bbox [490,245,983,990] 主要落右下/水印区，未与 c1 形成同区合并。模型 t4 一度误称 PIM 高响应与 c1 部分重叠并用作 Tampered 支持，LAST CHECK local_closing 后 t7 最终 suspicious_regions reason/evidence 删除 PIM 支持（仅保留 TruFor 证据 E-1193…；reasoning 文本仍提及 PIM 邻区峰值作为背景），最终 bbox c1（IoU .6443/.5904，同 A），Fake/Tampered 正确。PIM 无有效新增同区证据且曾短暂误读（已纠正），归 2。",
            "causal_caveat": "实际观测：PIM 同区阴性/非合并；模型误读被 LAST CHECK 纠正。B 因提示/PIM 改 Uncertain；不能把 C 正确归因 PIM。",
        },
    },
    "eb_gen_026_bird__original": {
        "first_call": {
            "summary_observation": "原图：水下珊瑚礁场景中一只黄色鸟形生物，形态/羽毛结构与水下环境不合常理、轮廓光滑，右下 Imagen 水印；模型首轮指出主体生物形态异常/非水生，怀疑 AI 生成或局部编辑，首调 PROBE。",
            "observed_clues": ["whole_object_semantic_anomaly", "non_aquatic_creature", "imagen_watermark"],
            "triage": "whole_image_semantic_anomaly",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "异常是整图/主体语义超现实（鸟形生物在水下），无明确局部拼接边界；首调 PROBE 合适（局部目标仍可后续由局部工具覆盖）。",
        },
        "pim_necessity": {
            "grade": "B", "strategy": "策略2/3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.2112 低；c1 [731,114,983,593] 响应 0.6807/可靠性 0.4154（中等响应、低可靠），c2 可见 Imagen 水印 0.8888/0.6562（强，但水印可解释）。PIM 复核 c1 弱/低可靠候选有合理价值，但低图级分+水印解释已允许结束（Not tampered）；模型理由为 c1 高响应/可靠性中等需确认，属 B。",
            "borderline_note": "c1 响应仅 .68（未达 .75 强响应线），PIM 复核价值有限，B 边界偏 C；保留 B 因具体候选 c1 与低可靠确有可查性。",
        },
        "pim_contribution": {
            "grade": "2",
            "basis": "PIM 无请求 bbox；prior c1 PIM mean 0.0056/高响应 0（阴性），c2 水印同区合并 mean 0.8888/可靠性 0.6569（mask IoU .851），独立 c4 mean 0.677；实际高响应主要落水印/c4 区域。C 模型以水印位置/形状不完全吻合+其他区域无解释判 Fake/Uncertain（A/B Not tampered；真值 Not tampered）；PIM 未形成新的强候选/定位，local 首次正式即 Uncertain 并保持，归 2。",
            "causal_caveat": "实际观测：PIM 阴性 c1、水印同区、独立 c4 .677；C 弃权与解释/提示差异有关，非 PIM 单独导致。",
        },
    },
    "eb_gen_026_bird__edited": {
        "first_call": {
            "summary_observation": "原图：水下珊瑚礁黄色鸟形生物；模型首轮指出形态夸张、颜色过饱和缺乏水下散射、鸟轮廓与背景珊瑚轻微边缘融合但无明显添加/删除，右下 Imagen 水印；首调 PROBE。",
            "observed_clues": ["outline_fusion", "whole_object_generation", "imagen_watermark"],
            "triage": "borderline_local_doubt",
            "ideal_first_tool": "probe_or_trufor",
            "judgment": "suboptimal_borderline",
            "basis": "模型指出轻微轮廓融合（具体边缘/过渡疑点但弱、无框）；PROBE 可接受，按“局部疑点优先” TruFor 更优；属边界样本，不判明确不合理。",
        },
        "pim_necessity": {
            "grade": "B", "strategy": "策略3/5", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.3771 低；c1 [63,0,1000,823] 响应 0.7438（接近但未达 .75）、可靠性 0.4143（低）、覆盖大 33.5% 定位不清；c2 水印 0.8145/0.6352 强但可见水印解释。PIM 请求 c1 复核高响应低可靠/大区域候选有合理价值；但低图级分+水印可解释也允许结束 Uncertain/Not，故 B。",
            "borderline_note": "c1 响应 .744 接近强线且可靠性低，可争议为 A；但图级低分与水印强候选已能回答局部目标，保留 B。",
        },
        "pim_contribution": {
            "grade": "4",
            "basis": "PIM 请求 c1：区域内 mean 0.0230/peak 0.5882/high frac 0.00023（明确阴性），same_region_support=false；合并 c2 水印 0.8145/可靠性 0.635，actual high 主要水印区 [667,379,992,991] peak 0.9725。C 最终结合 PIM 阴性/水印将 c1 视为不足并判 Fake/Not tampered（错，真值 Tampered；A Uncertain、B Tampered 正确）。C 轨迹中新增 PIM 阴性测量被用于放弃 TruFor c1 局部疑点，导致误判，归 4（新增证据导致误判）；但同 PIM 在 B 为 Tampered，跨版本/提示差异说明非 PIM 必然因果。",
            "causal_caveat": "实际观测：C 从无可比 pre-PIM 正式裁决（PIM 主动调用），最终错误；离线对照 A/B 说明 PIM 与提示交互，不能宣称 PIM 单独致错。",
        },
    },
    "mnw__Real__DIV2K_valid_HR__0824__q95": {
        "first_call": {
            "summary_observation": "原图：木质船舵居中、背景天空/树木/建筑、前景金属栏杆/木质甲板；模型首轮认为构图对称、光线/阴影自然、无 AI 生成或局部编辑迹象。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无具体局部疑点；首调 PROBE 合适。",
        },
        "pim_necessity": {
            "grade": "B", "strategy": "策略2/3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.0158 很低；c1 [413,198,459,325] 0.8315/0.5189、c2 [433,396,459,441] 0.8456/0.4039 为高响应低可靠的小区域候选，原图自然；PIM 复核 c1 可测试假阳性（合理价值），但按策略2低图级分+无具体原图疑点已允许结束 Not tampered，属可选复核 B。",
            "borderline_note": "TruFor 图级极低但候选响应 >.83/reliability<.6 构成策略3 的可复核点；综合原图自然与低图级分归 B。",
        },
        "pim_contribution": {
            "grade": "1",
            "basis": "PIM 无请求 bbox；prior c1/c2/c3 的 PIM 响应 mean 0.0191/0.1975/0（高响应像素 0，明确未复现），独立 c4 mean 0.5962；实际高响应 bbox [398,143,993,664] peak 0.7333。模型明确“PIM 未在 c1 区域复现异常”并维持 Real/Not tampered（正确；A 同、B Fake/Tampered 错）。PIM 阴性复核有效排除了 TruFor 高响应低可靠候选，属合理调用+有效负证据被正确采纳（1）；A 无 PIM 也正确，跨臂非唯一因果。",
            "causal_caveat": "实际观测：prior c1/c2/c3 零响应与模型采纳；A 同正确说明 PIM 非必需因果。",
        },
    },
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": {
        "first_call": {
            "summary_observation": "原图：无人机停在崖边泥土小径，背景峡谷日落，前景树干植被；模型首轮明确写无人机与地面接触处阴影/反射关系不够真实、背景峡谷边缘轻微模糊/涂抹、画面质感过完美；Suspected Region: none，首调 PROBE（称 PROBE 唯一全局工具）。",
            "observed_clues": ["contact_shadow_reflection", "canyon_edge_blur", "specific_contact_region"],
            "triage": "clear_local_suspicion",
            "ideal_first_tool": "trufor_or_pim",
            "judgment": "suboptimal",
            "basis": "已指出具体接触区光影/反射与峡谷边缘疑点却首调 PROBE；按“有明确局部疑点优先局部专家；具体区域疑似插入/替换可首调 PIM”应先 TruFor 或 PIM。仅据首轮观察，真值（Real）不参与判定。",
        },
        "pim_necessity": {
            "grade": "A", "strategy": "策略3/4", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.4864 近阈值；c1 [0,0,470,398] 响应 0.8202/可靠性 0.4627（高响应低可靠、大区），原图另有具体接触阴影/反射疑点。PIM 请求 c1 可复核该高响应低可靠候选（并给独立候选），策略3/4 下属于有明确价值的复核，A。",
            "borderline_note": "请求 c1 [0,0,470,398] 与模型文字所说接触区（无人机/地面接触）是否完全对应不明确；但复核高响应候选本身直接相关，仍归 A。",
        },
        "pim_contribution": {
            "grade": "5",
            "basis": "PIM 请求 c1：区域内 mean 0.0008/peak 0.102/高响应 0（强阴性）；actual high 仅在别处 [465,434,598,568] peak 0.6431（中等偏弱），无独立候选。模型承认 PIM 未复现但称不能否定 TruFor 独立证据，维持 Tampered；且 LAST CHECK local_closing/coverage rewrite-only 将总体 Real 强制改为 Fake（最终 Fake/Tampered 错；真值 Real/Not；A Uncertain、B Real/Not 正确）。PIM 有效的阴性复核证据未被正确采纳（5），错误还叠加了标签一致性重写。",
            "causal_caveat": "实际观测：PIM 阴性到模型仍 Tampered；A/B 无/不同提示结果不同，不能将错误全归 PIM；LAST CHECK 标签一致性重写明确造成最终总体 Fake。",
        },
    },
    "genimage__SD15__836_sdv5_00039__q95": {
        "first_call": {
            "summary_observation": "原图：红色镜框太阳镜放深灰粗糙表面，镜片纯黑；模型首轮指出镜腿蓝白装饰细节模糊，可能后期处理或生成，但整体光线/阴影自然、无明显伪影；首调 PROBE。",
            "observed_clues": ["temple_detail_blur"],
            "triage": "borderline_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate_borderline",
            "basis": "唯一疑点是镜腿装饰细节模糊且模型自述整体自然/无明显可见异常，属弱/泛化细节疑虑；首调 PROBE 合理，TruFor 可作为次优备选；不判不合理。",
        },
        "pim_necessity": {
            "grade": "C", "strategy": "策略1/5", "trigger": "absolute_certainty",
            "basis": "TruFor 图级 0.1116 低，但 c1 [219,486,301,713] 响应 0.7757/可靠性 0.6499、c2 [213,717,250,787] 响应 0.7566/可靠性 0.799 均为强候选高可靠；按策略1 已知充分可靠可独立支持 Tampered，无需 PIM。模型理由“TruFor 高响应且可靠性较高，但原图中无明显可见编辑痕迹，需 PIM 复核”与策略1（无需肉眼看出编辑）冲突，属重复确认 C。",
            "borderline_note": "强候选阈值上 c1/c2 均通过；若认为 c2 极小区域噪声可复核，也仅 B，但策略1 文本明确无需 PIM。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM 请求 c1：区域内 mean 0.0329/peak 0.153/高响应 0（阴性），独立 c4 mean 0.5654，实际高响应 [227,854,271,943] peak 0.7608。模型未将 PIM 阴性转为 Not tampered，最终 Fake/Uncertain（真值 Fake/Not；A Fake/Tampered 错、B/C Uncertain）。必要性低且未带来正增益，归 3（PIM 阴性客观不支持 Tampered，但调用按策略1本不必要）。",
            "causal_caveat": "实际观测：PIM 阴性被记录但模型仍 Uncertain；B 同 Uncertain，C 无恶化。",
        },
    },
    "eb_gen_110_gecko__edited": {
        "first_call": {
            "summary_observation": "原图：手托三只蜥蜴（纯绿/棕黄点/绿棕），皮肤纹理清晰、手部细节可见，岩石暗背景；模型首轮认为接触边缘自然、无明显合成，但蜥蜴皮肤纹理/颜色分布略均匀，可能 AI 生成或后期处理；首调 PROBE。",
            "observed_clues": ["uniform_texture_generic"],
            "triage": "borderline_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "仅整体纹理均匀怀疑，无具体边界/区域；首调 PROBE 合适（TruFor 可选备选），不判不合理。",
        },
        "pim_necessity": {
            "grade": "B", "strategy": "策略3", "trigger": "concrete_doubt",
            "basis": "TruFor 图级 0.5091 临界；c1 [271,563,656,1000] 0.7351/0.3958（响应接近高但<.75、可靠性低）、c2 0.6295/0.4453、c3 0.7383/0.5584；原图三只蜥蜴纹理均匀仍有疑点。PIM 请求 c1 复核低可靠近高响应候选有合理价值，但现有证据也可保留 Uncertain/结束，属 B（可选复核）。",
            "borderline_note": "c1/c3 响应 .735/.738 略低于 .75 强响应线、可靠性低；若严格按高响应<.75 可归 C；因原图皮肤纹理均匀具体疑点+图级 .509 临界，保留 B。",
        },
        "pim_contribution": {
            "grade": "2",
            "basis": "PIM 请求 c1：区域内 mean 0.1098/peak 0.5882/high frac 0.0143（弱/阴性），same_region_support=false，无独立候选；actual high 主峰 .9098 在外区 bbox [0,118,771,805]（全图高响应占比 2.63%，非 c1 同区支持）。模型 t4 先误称“PIM 在该区域高响应 0.9098”，t6 正式裁决纠正为未提供同区支持，最终 Fake/Uncertain（A Fake/Not、B Uncertain、C Uncertain；真值 Tampered）。候选层面无有效同区新增证据/未形成 PIM 候选，归 2；PIM 全图高响应 bbox 与真 mask 框 IoU .487/pixel .514 属宽框几何重合，不能当作已采纳定位。",
            "causal_caveat": "实际观测：PIM 请求区弱/阴性、模型先误读后纠正；B/C 同为 Uncertain，A 不同提示错 Not tampered。",
        },
    },
    "genimage__Midjourney__303_midjourney_198__q95": {
        "first_call": {
            "summary_observation": "原图：橙色甲虫停在粉白色穗状花序，背景绿色草丛；模型首轮认为甲虫/花序细节清晰、光照自然、无明显异常；首调 PROBE。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无具体局部异常；首调 PROBE 合适。",
        },
        "pim_necessity": {
            "grade": "C", "strategy": "策略2/5", "trigger": "last_check_pressure",
            "basis": "TruFor 图级 0.0227 极低；c1 0.6783/0.1114、c2 0.6375/0.1589、c3 0.5428/0.299 均响应<.75且可靠性极低；原图自然、无具体未决疑点，按策略2 可结束 Not tampered。PIM 调用发生在第二次 LAST CHECK candidate_exclusion（仅 allowed pim）之后，主因是 Not-tampered 候选复核机制/未用工具压力，非具体未决疑点；模型理由“为复核高响应候选 c1,c2,c3”与实际候选低响应/极低可靠不符。",
            "borderline_note": "PIM 也确实回应了 LAST CHECK 对 c1–c3 排除依据的要求；若将复核机制视为外部义务，触发合理但证据必要性仍 C。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM 无请求 bbox；prior c1 mean 0.6739/peak 0.9686/high frac 0.717（same_region_support=false、无合并）、c2 0.2076、c3 0.6628；独立 c4 mean 0.749 [75,275,601,575]、c5 0.5488；actual high 峰值 0.9686。模型拒绝 c4 未达 .90 强档，维持 Fake/Not tampered（正确；A 同、B Uncertain）。调用被 LAST CHECK 推动、必要性低、未改变裁决/定位，归 3。注：模型称“PIM 未在原请求区域复现异常”不准确——无请求 bbox 且 prior c1 内有高响应峰值 .969/占比 .717，只是均值 .674 未成强候选/未合并。",
            "causal_caveat": "实际观测：PIM prior c1 有高响应但未合并；最终裁决保持 Not tampered（A 同、B 变 Uncertain），无新增正确性增益。",
        },
    },
    "autosplice__51724__edited": {
        "first_call": {
            "summary_observation": "原图：银灰边框电视屏幕显示日落海景（蓝天→橙黄渐变、海面波纹），底部黑色底座；模型首轮认为色彩饱和/边缘平滑、无明显可见异常或篡改痕迹；首调 PROBE。",
            "observed_clues": [],
            "triage": "no_specific_local_doubt",
            "ideal_first_tool": "probe",
            "judgment": "appropriate",
            "basis": "首轮无具体局部异常；首调 PROBE 合适（真值 Tampered 的近乎全图替换肉眼不可见，不参与首轮外推）。",
        },
        "pim_necessity": {
            "grade": "C", "strategy": "策略2/5", "trigger": "tool_completion",
            "basis": "TruFor 图级 0.1806 低；c1 0.5334/0.9946、c2 0.5518/0.7875、c3 0.5276/0.9895 响应均 0.53–0.55（低于 .6、更远低于 .75），尽管可靠性高但响应强度不足，无强候选；原图无具体未决疑点，按策略2 可结束。模型理由文本自相矛盾：“PIM 为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用 PIM”，却仍输出 call_pim，属工具清单/机械补齐或解释压力导致，C。",
            "borderline_note": "无边界争议；理由文本与动作直接矛盾，记录可靠性问题。",
        },
        "pim_contribution": {
            "grade": "3",
            "basis": "PIM 无请求 bbox；prior c1/c2/c3 PIM 响应 mean 0/0/0；独立 c4 [699,631,859,989] 0.6868、c5 [430,380,531,509] 0.6375、c6 [555,351,609,462] 0.594（均 <.90 非强）；actual high bbox [430,296,859,989] peak 0.898。模型正确未采纳（未达强档/无同区）→Fake/Not tampered（错，真值 Tampered；A Fake/Not、B Fake/Uncertain 也错；真 mask .952 几乎全图，bbox 几何重合 .313 无实质定位意义）。必要性低/机械调用、无明显增益，归 3。",
            "causal_caveat": "实际观测：PIM 新增 c4–c6 中低候选但未达强档；模型未采纳；最终错误源于全图替换不可见与策略/提示，非 PIM 造成。",
        },
    },
}

# sanity: every sample has manual entry
assert set(MANUAL) == set(SAMPLES_16), (set(SAMPLES_16) - set(MANUAL), set(MANUAL) - set(SAMPLES_16))


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def fmt_num(v, nd=4):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, (int,)):
        return str(v)
    if isinstance(v, float):
        return f"{v:.{nd}f}".rstrip("0").rstrip(".") if nd else f"{v:.0f}"
    return str(v)


def fmt_pct(v):
    if v is None:
        return "—"
    return f"{v * 100:.1f}%"


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|").replace("\n", " ") for x in r) + " |")
    return "\n".join(out)


def first_call_turn1(details: dict, sid: str) -> dict:
    events = details[sid]["events"]
    first = next((e for e in events if e.get("action_type") == "expert_call"), None)
    if not first:
        return {}
    return {
        "turn": first["turn"],
        "tool": first["tool"],
        "raw_output": first["raw_output"],
        "planning": first["planning"],
        "format_retries": first["format_retries"],
        "call_outcome": first["call_outcome"],
    }


def candidate_line(c: dict) -> str:
    bb = c.get("bbox_normalized_1000") if c.get("bbox_normalized_1000") is not None else c.get("bbox")
    strong = ((c.get("policy") or {}).get("strong_candidate")
              if isinstance(c.get("policy"), dict) else c.get("strong_candidate"))
    return (f"{c.get('candidate_id')} {bb} "
            f"响应 {fmt_num(c.get('mean_response'), 3)}/可靠性 {fmt_num(c.get('reliability'), 3)}"
            + ("（强）" if strong else ""))


def evidence_brief(e: dict) -> str:
    src = e.get("source")
    if src == "probe_dino_expert":
        return f"probe raw_metric={fmt_num(e.get('raw_metric'), 6)} support={e.get('support')}"
    if src == "trufor_expert":
        cands = e.get("candidate_regions") or []
        cs = "; ".join(f"{c.get('candidate_id')} {c.get('bbox_normalized_1000')} m={fmt_num(c.get('mean_response'),3)} r={fmt_num(c.get('reliability'),3)}" for c in cands)
        ms = e.get("map_stats") or {}
        return (f"trufor raw_metric={fmt_num(e.get('raw_metric'), 4)} "
                f"peak={fmt_num(ms.get('anomaly_peak'), 4)} "
                f"high_frac={fmt_num(ms.get('high_response_fraction'), 4)}; {cs}")
    if src == "pim_expert":
        ms = e.get("map_stats") or {}
        cands = e.get("candidate_regions") or []
        cs = "; ".join(f"{c.get('candidate_id')} {c.get('bbox_normalized_1000')} {c.get('sources')} m={fmt_num(c.get('mean_response'),3)}" for c in cands)
        return (f"pim peak={fmt_num(ms.get('anomaly_peak'), 4)} high_frac={fmt_num(ms.get('high_response_fraction'), 4)} "
                f"high_bbox={e.get('high_response_bbox_1000')}; {cs}")
    return str(src)


def next_event_after(details: dict, sid: str, turn: int) -> Optional[dict]:
    evs = details[sid]["events"]
    for e in evs:
        if e["turn"] > turn:
            return e
    return None


def event_text(ev: dict) -> str:
    if not ev:
        return "（无后续输出）"
    if ev.get("reasoning"):
        return ev["reasoning"]
    if ev.get("planning", {}).get("tool_target_hypothesis"):
        return ev["planning"]["tool_target_hypothesis"]
    if ev.get("verdict_payload"):
        return json.dumps(ev["verdict_payload"], ensure_ascii=False)
    return ""


def truncate(text: str, n: int = 360) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n] + "…"


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------

def enrich_rows(rows: List[dict], details: dict) -> List[dict]:
    for r in rows:
        sid = r["sample_id"]
        man = MANUAL[sid]
        r["first_call"] = dict(man["first_call"])
        t1 = first_call_turn1(details, sid)
        r["first_call"]["turn1_suspected_region"] = t1.get("planning", {}).get("suspected_region")
        r["first_call"]["turn1_tool_target_hypothesis"] = t1.get("planning", {}).get("tool_target_hypothesis")
        r["first_call"]["turn1_visual_observation"] = t1.get("planning", {}).get("visual_observation")
        r["first_call"]["turn1_suspected_anomalies"] = t1.get("planning", {}).get("suspected_anomalies")
        r["first_call"]["actual_first_tool"] = t1.get("tool")
        r["pim_necessity"] = dict(man["pim_necessity"])
        r["pim_contribution"] = dict(man["pim_contribution"])
    return rows


def write_per_image(rows: List[dict], details: dict):
    # JSON
    (ANA / "per_image_16.json").write_text(json.dumps({
        "schema": "offline_analysis_14148_per_image/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "truth_source": "sft_data/deep_dual_investigation_14147_20261218/samples_16.json (mask_path/label/local_manipulation); records.json local_manipulation is prediction",
        "bbox_convention": "bbox_normalized_1000 = [y0,x0,y1,x1], 0..1000, same as §14.146/§14.147 analysis helpers",
        "rows": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # CSV
    path = ANA / "per_image_16.csv"
    fields = [
        "sample_id", "short", "dataset", "group", "class", "label", "truth_local",
        "edited", "mask_fraction",
        "A_verdict", "A_local", "A_iou_bbox", "A_iou_pixel",
        "B_verdict", "B_local", "B_iou_bbox", "B_iou_pixel",
        "C_verdict", "C_local", "C_iou_bbox", "C_iou_pixel",
        "C_first_formal_verdict", "C_first_formal_local",
        "C_first_tool", "C_order", "C_pim_turn", "C_pim_timing",
        "PIM_req_bbox", "PIM_req_mean", "PIM_req_peak", "PIM_req_high_frac",
        "PIM_same_region_any", "PIM_independent_n",
        "C_last_check_events", "C_last_check_kinds", "C_last_check_returns",
        "C_rewrite_only", "C_format_retries", "C_duplicate_skipped",
        "probe_score", "trufor_score",
        "trufor_top_mean", "trufor_top_rel", "trufor_strong_n", "trufor_hrlr_n",
        "first_call_triage", "ideal_first_tool", "first_call_judgment",
        "PIM_necessity", "PIM_necessity_strategy", "PIM_trigger", "PIM_contribution",
    ]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            e = r["expert_signals"]
            req = e["pim_requested_region"] or {}
            ffv = r["C_first_formal_verdict"] or {}
            top = e.get("trufor_top_candidate") or {}
            w.writerow({
                "sample_id": r["sample_id"], "short": r["short"],
                "dataset": r["dataset"], "group": r["group"], "class": r["class"],
                "label": r["label"], "truth_local": r["truth_local"],
                "edited": r["edited"], "mask_fraction": r["mask_fraction"],
                "A_verdict": r["A"]["verdict"], "A_local": r["A"]["local"],
                "A_iou_bbox": r["A"]["iou_bbox"], "A_iou_pixel": r["A"]["iou_pixel"],
                "B_verdict": r["B"]["verdict"], "B_local": r["B"]["local"],
                "B_iou_bbox": r["B"]["iou_bbox"], "B_iou_pixel": r["B"]["iou_pixel"],
                "C_verdict": r["C"]["verdict"], "C_local": r["C"]["local"],
                "C_iou_bbox": r["C"]["iou_bbox"], "C_iou_pixel": r["C"]["iou_pixel"],
                "C_first_formal_verdict": ffv.get("verdict"),
                "C_first_formal_local": ffv.get("local"),
                "C_first_tool": r["C_first_tool"],
                "C_order": ">".join(r["C_expert_order_measured"]),
                "C_pim_turn": r["C_pim_call_turn"], "C_pim_timing": r["C_pim_timing"],
                "PIM_req_bbox": req.get("bbox"),
                "PIM_req_mean": req.get("mean_response"),
                "PIM_req_peak": req.get("peak_response"),
                "PIM_req_high_frac": req.get("high_response_fraction"),
                "PIM_same_region_any": e["pim_same_region_any"],
                "PIM_independent_n": len(e["pim_independent_candidates"]),
                "C_last_check_events": r["C_last_check"]["check_events"],
                "C_last_check_kinds": ",".join(r["C_last_check"]["check_kinds"]),
                "C_last_check_returns": r["C_last_check"]["returns_to_investigation"],
                "C_rewrite_only": r["C_last_check"]["rewrite_only_events"],
                "C_format_retries": r["C_format_retries"],
                "C_duplicate_skipped": r["C_duplicate_skipped"],
                "probe_score": e["probe_score"], "trufor_score": e["trufor_score"],
                "trufor_top_mean": top.get("mean_response"),
                "trufor_top_rel": top.get("reliability"),
                "trufor_strong_n": e["trufor_strong_count"],
                "trufor_hrlr_n": e["trufor_high_resp_low_rel_count"],
                "first_call_triage": r["first_call"]["triage"],
                "ideal_first_tool": r["first_call"]["ideal_first_tool"],
                "first_call_judgment": r["first_call"]["judgment"],
                "PIM_necessity": r["pim_necessity"]["grade"],
                "PIM_necessity_strategy": r["pim_necessity"]["strategy"],
                "PIM_trigger": r["pim_necessity"]["trigger"],
                "PIM_contribution": r["pim_contribution"]["grade"],
            })


def write_first_call(rows: List[dict], details: dict):
    out = {
        "schema": "offline_analysis_14148_first_call/1",
        "scope_note": "仅依据第一轮可见原图与模型首轮输出判定，不使用后续专家证据/真值倒推；真值与后续结果列在 per_image_16.json 仅为对照，不参与首调评分。",
        "triage_definitions": FIRST_CALL_TRIAGE_DEF,
        "judgment_definitions": FIRST_CALL_JUDGMENT_DEF,
        "counts": {
            "triage": dict(Counter(r["first_call"]["triage"] for r in rows)),
            "judgment": dict(Counter(r["first_call"]["judgment"] for r in rows)),
            "actual_first_tool": dict(Counter(r["C_first_tool"] for r in rows)),
            "ideal_first_tool": dict(Counter(r["first_call"]["ideal_first_tool"] for r in rows)),
            "clear_local_but_probe": [r["short"] for r in rows
                                      if r["first_call"]["triage"] == "clear_local_suspicion"
                                      and r["C_first_tool"] == "probe"],
        },
        "rows": [{
            "sample_id": r["sample_id"], "short": r["short"],
            "truth": {"label": r["label"], "truth_local": r["truth_local"]},
            "image_summary": r["first_call"]["summary_observation"],
            "observed_local_clues": r["first_call"]["observed_clues"],
            "model_turn1": {
                "suspected_region": r["first_call"]["turn1_suspected_region"],
                "visual_observation": r["first_call"]["turn1_visual_observation"],
                "suspected_anomalies": r["first_call"]["turn1_suspected_anomalies"],
                "tool_target_hypothesis": r["first_call"]["turn1_tool_target_hypothesis"],
                "actual_first_tool": r["first_call"]["actual_first_tool"],
            },
            "triage": r["first_call"]["triage"],
            "ideal_first_tool": r["first_call"]["ideal_first_tool"],
            "judgment": r["first_call"]["judgment"],
            "basis": r["first_call"]["basis"],
        } for r in rows],
    }
    (ANA / "first_call_analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # markdown
    lines = [
        "# §14.148 首调选择合理性（仅首轮可见原图与模型输出）", "",
        "判定边界：只用第一轮原图与模型首轮 `<planning>` 输出，不用后续专家证据或真值倒推。",
        "首轮 16/16 均写 `Suspected Region: none`，首调 15 PROBE / 1 TruFor / 0 PIM。",
        "真值仅作为对照列在表末，不参与首调评分。", "",
        "## 分类定义", "",
    ]
    for k, v in FIRST_CALL_TRIAGE_DEF.items():
        lines.append(f"- `{k}`：{v}")
    lines.append("")
    for k, v in FIRST_CALL_JUDGMENT_DEF.items():
        lines.append(f"- `{k}`：{v}")
    lines += ["", "## 逐图首调判断", ""]
    table_rows = []
    for r in rows:
        fc = r["first_call"]
        table_rows.append([
            r["short"], r["label"] + "/" + r["truth_local"],
            ", ".join(fc["observed_clues"]) or "无明确局部",
            fc["triage"], r["C_first_tool"], fc["ideal_first_tool"],
            fc["judgment"], fc["basis"],
        ])
    lines.append(md_table(
        ["样本", "真值(对照)", "首轮局部线索", "首轮分诊", "实际首调", "更适合首调", "评价", "依据"],
        table_rows))
    lines += [
        "", "## 汇总",
        f"- 明确局部异常（clear_local_suspicion）{sum(1 for r in rows if r['first_call']['triage']=='clear_local_suspicion')}/16："
        + "、".join(r["short"] for r in rows if r["first_call"]["triage"] == "clear_local_suspicion"),
        f"- 其中模型已明确指出局部疑点却仍首调 PROBE："
        + "、".join(r["short"] for r in rows if r["first_call"]["triage"] == "clear_local_suspicion" and r["C_first_tool"] == "probe"),
        f"- 唯一首调 TruFor：columbia sub19 edited（合理但未给 Suspected Region）。",
        f"- 边界/弱局部疑点（borderline_local_doubt）："
        + "、".join(r["short"] for r in rows if r["first_call"]["triage"] == "borderline_local_doubt"),
        f"- 无具体局部疑点（no_specific_local_doubt / whole_image_semantic_anomaly）："
        + "、".join(r["short"] for r in rows if r["first_call"]["triage"] in ("no_specific_local_doubt", "whole_image_semantic_anomaly")),
        "- 结论：首调总体偏向 PROBE（15/16），既有模型自身未遵循“有明确局部疑点优先局部专家”的行为因素（51724 authentic、024 edited、3aac Real），也有提示/工具顺序与问题顺序的锚定（见 `code_prompt_tendency.md`）；并非所有图都更适合局部首调（8/16 无具体局部疑点，PROBE 合理）。",
    ]
    (ANA / "first_call_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_pim_necessity(rows: List[dict]):
    counts = Counter(r["pim_necessity"]["grade"] for r in rows)
    out = {
        "schema": "offline_analysis_14148_pim_necessity/1",
        "method": "逐张回放到 PIM 调用前：隐藏 PIM 返回与真值；仅使用当时已返回的 PROBE/TruFor 证据、候选响应/可靠性/位置/覆盖、原图内容/模型首轮观察、未决疑点与模型实际 PIM 理由。",
        "grades": PIM_NECESSITY_DEF,
        "strategies": PIM_NECESSITY_STRATEGIES,
        "triggers": PIM_TRIGGER_DEF,
        "counts": dict(counts),
        "counts_by_trigger": dict(Counter(r["pim_necessity"]["trigger"] for r in rows)),
        "rows": [{
            "sample_id": r["sample_id"], "short": r["short"],
            "pim_timing": r["C_pim_timing"], "pim_call_turn": r["C_pim_call_turn"],
            "pre_pim_calls": r["C_pim_pre_calls"],
            "pre_pim_probe_score": r["expert_signals"]["probe_score"],
            "pre_pim_trufor_score": r["expert_signals"]["trufor_score"],
            "pre_pim_trufor_candidates": r["expert_signals"]["trufor_candidates"],
            "model_pim_rationale": r["C_pim_rationale"],
            "grade": r["pim_necessity"]["grade"],
            "strategy": r["pim_necessity"]["strategy"],
            "trigger": r["pim_necessity"]["trigger"],
            "basis": r["pim_necessity"]["basis"],
            "borderline_note": r["pim_necessity"]["borderline_note"],
        } for r in rows],
    }
    (ANA / "pim_necessity.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# §14.148 PIM 调用前必要性分类（隐藏 PIM 返回与真值回放）", "",
        "回放口径：逐张回放到 PIM 调用前，隐藏 PIM 返回与真值；仅依据当时已有 PROBE/TruFor 证据、候选响应/可靠性/位置/覆盖、原图与模型观察、未决疑点、模型实际 PIM 理由。",
        "", "## 分类定义（A–E）", "",
    ]
    for k in ["A", "B", "C", "D", "E"]:
        lines.append(f"- **{k}**：{PIM_NECESSITY_DEF[k]}")
    lines += ["", "## 策略依据（用户给定 1–6）", ""]
    for k in ["1", "2", "3", "4", "5", "6"]:
        lines.append(f"- ({k}) {PIM_NECESSITY_STRATEGIES[k]}")
    lines += ["", "## 触发动机定义", ""]
    for k, v in PIM_TRIGGER_DEF.items():
        lines.append(f"- `{k}`：{v}")
    lines += [
        "", "## 汇总", "",
        f"- 分类计数：A={counts.get('A',0)}，B={counts.get('B',0)}，C={counts.get('C',0)}，D={counts.get('D',0)}，E={counts.get('E',0)}（共 {len(rows)} 次 PIM 调用）",
        "- 触发动机计数：" + "，".join(f"{k}={v}" for k, v in sorted(Counter(r['pim_necessity']['trigger'] for r in rows).items())),
        "- 结果：只有 5/16 次 PIM 属明确复核必要（A）；5/16 有合理但非必需（B）；5/16 已有充分证据/预计价值有限（C）；1/16 理由与 PIM 能力不匹配（D）。10/16 调用含具体疑点触发（concrete_doubt，含强弱），3/16 以追求绝对确定/重复确认触发，1/16 由 LAST CHECK 候选复核推动，1/16 机械/自相矛盾，1/16 能力错配。",
        "", "## 逐图必要性对照表", "",
    ]
    table = []
    for r in rows:
        p = r["pim_necessity"]
        table.append([
            r["short"], r["C_pim_timing"], r["expert_signals"]["trufor_score"],
            "; ".join(f"{c['candidate_id']} {fmt_num(c['mean_response'],3)}/{fmt_num(c['reliability'],3)}"
                      for c in r["expert_signals"]["trufor_candidates"][:3]) or "—",
            f"**{p['grade']}**", p["strategy"], p["trigger"], p["basis"],
        ])
    lines.append(md_table(["样本", "PIM 时机", "TruFor 图级", "TruFor 候选(响应/可靠)", "分类", "策略", "触发", "依据"], table))
    lines += ["", "## 边界样本说明", ""]
    for r in rows:
        if r["pim_necessity"]["borderline_note"]:
            lines.append(f"- **{r['short']}**：{r['pim_necessity']['borderline_note']}")
    (ANA / "pim_necessity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_pim_before_states(rows: List[dict], details: dict):
    out = {
        "schema": "offline_analysis_14148_pim_before_states/1",
        "note": "按 PIM 调用前回放（隐藏 PIM 返回与真值）；仅保留调用前可见/已有信息与模型 PIM 调用理由；PIM 返回与真值不在此文件。",
        "rows": [],
    }
    for r in rows:
        sid = r["sample_id"]
        ev = r["expert_signals"]
        pim_call = details[sid].get("pim_call") or {}
        out["rows"].append({
            "sample_id": sid, "short": r["short"],
            "pim_call_turn": r["C_pim_call_turn"], "pim_timing": r["C_pim_timing"],
            "pim_context": pim_call.get("context"),
            "pim_suspected_region": pim_call.get("suspected_region"),
            "pim_hypothesis": pim_call.get("rationale") or pim_call.get("hypothesis"),
            "pim_raw_output": pim_call.get("raw_output"),
            "pre_pim_measured_calls": r["C_pim_pre_calls"],
            "probe_score": ev["probe_score"],
            "trufor_score": ev["trufor_score"],
            "trufor_candidates": ev["trufor_candidates"],
            "trufor_map_stats": ev["trufor_map_stats"],
            "last_check_before_pim": (
                r["C_last_check"] if r["C_pim_timing"] == "post_first_verdict_after_last_check" else None),
            "necessity_grade": r["pim_necessity"]["grade"],
            "necessity_strategy": r["pim_necessity"]["strategy"],
            "necessity_trigger": r["pim_necessity"]["trigger"],
            "necessity_basis": r["pim_necessity"]["basis"],
        })
    (ANA / "pim_before_states.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# §14.148 PIM 调用前状态与必要性回放", "",
             "隐藏 PIM 返回与真值，逐张记录 PIM 调用前已有证据、模型 PIM 理由、请求区域及必要性分类；PIM 返回与贡献见 `pim_contribution.md`。", ""]
    for r in rows:
        sid = r["sample_id"]
        ev = r["expert_signals"]
        req = ev["pim_requested_region"] or {}
        lines += [
            f"## {r['short']}（{r['sample_id']}）", "",
            f"- 调用时机：第 {r['C_pim_call_turn']} 轮，`{r['C_pim_timing']}`；调用前已测："
            + ("、".join(f"{c['tool']}(t{c['turn']})" for c in r["C_pim_pre_calls"]) or "无"),
            f"- PROBE：{fmt_num(ev['probe_score'], 6)}；TruFor 图级：{fmt_num(ev['trufor_score'], 4)}",
            "- TruFor 候选：" + ("；".join(
                f"{c['candidate_id']} {c['bbox']} 响应 {fmt_num(c['mean_response'],3)}/可靠性 {fmt_num(c['reliability'],3)}"
                for c in ev["trufor_candidates"]) or "无"),
            f"- 模型 PIM 理由（原文）：{truncate(r['C_pim_rationale'] or '', 600)}",
            f"- 请求区域（调用后回填核对，不在必要性判断中使用响应数值）：{req.get('bbox') if req else '未给 bbox'}",
            f"- 必要性：**{r['pim_necessity']['grade']}**（{r['pim_necessity']['strategy']}；触发 `{r['pim_necessity']['trigger']}`）— {r['pim_necessity']['basis']}",
            "",
        ]
    (ANA / "pim_before_states.md").write_text("\n".join(lines), encoding="utf-8")


def write_pim_contribution(rows: List[dict], details: dict):
    counts = Counter(r["pim_contribution"]["grade"] for r in rows)
    out = {
        "schema": "offline_analysis_14148_pim_contribution/1",
        "method": "查看真实 PIM 返回、最终裁决、真值；对照 A/B/C 同图轨迹与裁决变化；明确区分实际观测（trace/records）与离线推断（未执行 A/B 同轨迹反事实）。",
        "grades": PIM_CONTRIBUTION_DEF,
        "counts": dict(counts),
        "rows": [{
            "sample_id": r["sample_id"], "short": r["short"],
            "truth": {"label": r["label"], "truth_local": r["truth_local"], "edited": r["edited"]},
            "pim_timing": r["C_pim_timing"],
            "evidence_status": {
                "necessity": "offline_pre_pim_replay_hidden_return_and_truth",
                "contribution": "offline_post_hoc_with_actual_trace_observation_and_AB_comparison",
            },
            "checks": {
                "new_independent_candidates": r["expert_signals"]["pim_independent_candidates"],
                "new_independent_candidate_count": len(r["expert_signals"]["pim_independent_candidates"]),
                "same_region_support_any": r["expert_signals"]["pim_same_region_any"],
                "requested_region_same_region_support": r["expert_signals"]["pim_request_same_region_support"],
                "trufor_strong_candidate_count": r["expert_signals"]["trufor_strong_count"],
                "localization": {
                    "trufor_top_iou": r["expert_signals"]["trufor_top_candidate_iou"],
                    "pim_merged_localization": r["expert_signals"]["pim_merged_localization"],
                    "pim_actual_high_metrics": r["expert_signals"]["pim_actual_high_metrics"],
                    "C_final_iou_bbox": r["C"]["iou_bbox"],
                    "C_final_iou_pixel": r["C"]["iou_pixel"],
                },
                "pim_returned_high_response": r["expert_signals"]["pim_actual_high_response"],
            },
            "pim_return": {
                "requested_region": r["expert_signals"]["pim_requested_region"],
                "prior_candidate_regions": r["expert_signals"]["pim_prior_candidate_regions"],
                "independent_candidates": r["expert_signals"]["pim_independent_candidates"],
                "independent_details": r["expert_signals"]["pim_independent_details"],
                "actual_high_response": r["expert_signals"]["pim_actual_high_response"],
                "actual_high_metrics": r["expert_signals"]["pim_actual_high_metrics"],
                "merged_candidates": r["expert_signals"]["pim_merged_candidates"],
                "merged_localization": r["expert_signals"]["pim_merged_localization"],
                "same_region_any": r["expert_signals"]["pim_same_region_any"],
                "map_stats": r["expert_signals"]["pim_map_stats"],
            },
            "arms": {
                "A": {"verdict": r["A"]["verdict"], "local": r["A"]["local"],
                      "order": r.get("A_order") or [], "iou_bbox": r["A"]["iou_bbox"], "iou_pixel": r["A"]["iou_pixel"]},
                "B": {"verdict": r["B"]["verdict"], "local": r["B"]["local"],
                      "order": r.get("B_order") or [], "iou_bbox": r["B"]["iou_bbox"], "iou_pixel": r["B"]["iou_pixel"]},
                "C": {"verdict": r["C"]["verdict"], "local": r["C"]["local"],
                      "order": r["C_expert_order_measured"], "iou_bbox": r["C"]["iou_bbox"], "iou_pixel": r["C"]["iou_pixel"]},
            },
            "C_first_formal_verdict": r["C_first_formal_verdict"],
            "C_final": r["C_final"],
            "contribution_grade": r["pim_contribution"]["grade"],
            "basis": r["pim_contribution"]["basis"],
            "causal_caveat": r["pim_contribution"]["causal_caveat"],
        } for r in rows],
    }
    (ANA / "pim_contribution.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# §14.148 PIM 实际贡献汇总（调用后观测）", "",
        "区分：实际观测（traces/records 的 PIM 返回、模型引用、最终裁决、真值）与离线推断（未做反事实重跑；A/B/C 为不同提示/流程版本的既有结果，不能把跨版本改判直接归因于 PIM）。",
        "", "## 贡献分类（1–5）", "",
    ]
    for k in ["1", "2", "3", "4", "5"]:
        lines.append(f"- **{k}**：{PIM_CONTRIBUTION_DEF[k]}")
    lines += [
        "", "## 汇总", "",
        "- 分类计数：" + "，".join(f"{k}={counts.get(k,0)}" for k in ["1", "2", "3", "4", "5"])
        + f"（共 {len(rows)} 次 PIM 调用）",
        "- 实际正向增益（1 类）仅 3/16（51724 authentic、0824、55762）；合理但无有效新增 4/16（024 original、024 edited、026 original、110 gecko）；必要性低/无明显增益 6/16（0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited）；新增证据导致误判 1/16（026 edited，C 轨迹）；有效证据未被正确采纳 2/16（67476、3aac）。",
        "- 必要性 A 的 5 张（51724 authentic、67476、55762、024 edited、3aac）中：有效增益 2（51724 authentic、55762）、合理但无有效新增 1（024 edited）、有效未采纳 2（67476、3aac）——说明“需要复核”并不保证模型会正确使用 PIM。",
        "", "## 逐图贡献表", "",
    ]
    table = []
    for r in rows:
        ev = r["expert_signals"]
        req = ev["pim_requested_region"] or {}
        table.append([
            r["short"], r["truth_local"], f"**{r['pim_contribution']['grade']}**",
            f"A {r['A']['verdict']}/{r['A']['local']} | B {r['B']['verdict']}/{r['B']['local']} | C {r['C']['verdict']}/{r['C']['local']}",
            f"PIM req: {req.get('mean_response') if req else '—'}/peak {req.get('peak_response') if req else '—'}；same_region={ev['pim_same_region_any']}；indep={len(ev['pim_independent_candidates'])}",
            r["pim_contribution"]["basis"],
        ])
    lines.append(md_table(["样本", "真值局部", "贡献类", "A/B/C 裁决", "PIM 关键返回", "依据（观测/推断）"], table))
    lines += ["", "## 因果边界备注", ""]
    for r in rows:
        lines.append(f"- **{r['short']}**：{r['pim_contribution']['causal_caveat']}")
    (ANA / "pim_contribution.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_timelines(rows: List[dict], details: dict):
    lines = [
        "# §14.148 16 张逐图调查时间线（C 组 §14.147）", "",
        "数据来源：§14.147 C records/traces、samples_16 真值。按时间还原 7 项：①首轮视觉观察/首调；②第一位专家返回与解读；③第二位调用理由与结果；④第三位调用前全部证据；⑤PIM 调用理由/请求区域/返回；⑥PIM 后分析/finish/最终裁决；⑦LAST CHECK 影响。",
        "格式重试与重复调用跳过单独标注；“主动调查”= 首次正式裁决前自主调用；“LAST CHECK 后补测”= 复核返回后调用。", "",
    ]
    for r in rows:
        sid = r["sample_id"]
        t = details[sid]
        evs = t["events"]
        man = MANUAL[sid]
        lines += [f"## {r['short']}（`{sid}`）", "",
                  f"真值：总体 **{r['label']}** / 局部 **{r['truth_local']}**（edited={r['edited']}，mask_fraction={fmt_num(r['mask_fraction'],3)}）；A/B/C 预测：A {r['A']['verdict']}/{r['A']['local']}，B {r['B']['verdict']}/{r['B']['local']}，C {r['C']['verdict']}/{r['C']['local']}；C 调用顺序 {r['C_expert_order_measured']}；C 模型轮次 {t['final_record']['model_turns']}；格式重试 {r['C_format_retries']}；重复跳过 {r['C_duplicate_skipped']}。", ""]
        # 1
        t1 = first_call_turn1(details, sid)
        p1 = t1.get("planning") or {}
        lines += [
            f"1. **首轮观察与首调**（t{t1.get('turn')}）：{man['first_call']['summary_observation']} "
            f"模型首轮：`Suspected Region: {p1.get('suspected_region') or '（空）'}`；"
            f"`Tool Target & Hypothesis: {truncate(p1.get('tool_target_hypothesis') or '', 240)}` → 首调 `{t1.get('tool')}`。",
        ]
        # 2 & 3 & 4 based on measured expert calls in order
        measured = [c for c in t["expert_calls"] if c["outcome"] == "measured"]
        for idx, call in enumerate(measured, start=1):
            tool = call["tool"]
            ev = t["evidence"].get(tool)
            # evidence may have multiple entries; for brief use raw evidence summary for this tool
            detail = ""
            if tool == "probe":
                detail = f"PROBE raw_metric={fmt_num((ev or {}).get('raw_metric'),6)}"
            elif tool == "trufor":
                cands = (ev or {}).get("candidate_regions") or []
                detail = ("TruFor 图级=" + fmt_num((ev or {}).get("raw_metric"),4) + "；" +
                          "；".join(f"{c['candidate_id']} {c['bbox_normalized_1000']} 响应{fmt_num(c['mean_response'],3)}/可靠{fmt_num(c['reliability'],3)}" for c in cands))
            elif tool == "pim":
                pr = t["pim_check"] or {}
                req = pr.get("requested_region")
                detail = (f"PIM peak={fmt_num((ev or {}).get('map_stats',{}).get('anomaly_peak'),4)}；"
                          f"请求区={'有 bbox '+str(req.get('bbox'))+' mean '+fmt_num(req.get('mean_response'),3) if req else '未给 bbox'}；"
                          f"prior同区={[(p.get('candidate_id'),p.get('same_region_support')) for p in (pr.get('prior_candidate_regions') or [])]}；"
                          f"independent={pr.get('independent_candidates')}")
            after = next_event_after(details, sid, call["turn"])
            after_txt = truncate(event_text(after), 260) if after else "（结束）"
            if idx == 1:
                lines.append(f"2. **第一位专家（{tool}，t{call['turn']}，{call['timing']}）**：返回 {detail}；模型后续解读：{after_txt}")
            elif idx == 2:
                raw_call_ev = next((e for e in evs if e["turn"] == call["turn"]), {})
                reason = truncate(call.get("rationale") or event_text(raw_call_ev), 220)
                lines.append(f"3. **第二位专家（{tool}，t{call['turn']}，{call['timing']}）**：调用理由：{reason}；返回 {detail}；模型后续：{after_txt}")
            elif idx == 3:
                # summarize evidence before third
                prior_ids = [f"{c['tool']}(t{c['turn']})" for c in measured if c["turn"] < call["turn"]]
                pre_finish = [f for f in t["finishes"] if f.get("turn") and f["turn"] < call["turn"]]
                lines.append(f"4. **第三位专家（{tool}，t{call['turn']}，{call['timing']}）前全部证据**：已测 {', '.join(prior_ids) or '无'}；"
                             f"PROBE={fmt_num(r['expert_signals']['probe_score'],6)}；TruFor={fmt_num(r['expert_signals']['trufor_score'],4)}，"
                             f"候选 [{'；'.join(candidate_line(c) for c in r['expert_signals']['trufor_candidates'])}]；"
                             f"此前 finish 次数={len(pre_finish)}"
                             + (f"（最近 finish 理由：{truncate(pre_finish[-1].get('reason') or '',180)}）" if pre_finish else "")
                             + f"；调用理由：{truncate(call.get('rationale') or '',220)}；返回 {detail}；模型后续：{after_txt}")
        # 5 PIM specifics
        e = r["expert_signals"]
        req = e["pim_requested_region"] or {}
        pr = e["pim_actual_high_response"] or {}
        lines.append(
            f"5. **PIM 实际调用（t{r['C_pim_call_turn']}，{r['C_pim_timing']}）**：理由原文（截断）：{truncate(r['C_pim_rationale'] or '', 420)}；"
            f"请求区域：{req.get('bbox') if req else '未给 bbox（模型仅在文字中写 Suspected Region: '
              + str(next((c.get('suspected_region') for c in t['expert_calls'] if c['tool']=='pim'), None)) + '）'}；"
            f"请求区 mean={fmt_num(req.get('mean_response'),4)}/peak={fmt_num(req.get('peak_response'),4)}/high_frac={fmt_num(req.get('high_response_fraction'),4)}；"
            f"prior={[(p['candidate_id'], fmt_num(p['mean_response'],3), p['same_region_support']) for p in e['pim_prior_candidate_regions']]}；"
            f"independent={e['pim_independent_details']}；actual high bbox={pr.get('bbox_normalized_1000')} peak={fmt_num(pr.get('peak_response'),4)}；"
            f"合并候选={[ (c['candidate_id'], c['bbox'], c['sources'], fmt_num(c['mean_response'],3)) for c in e['pim_merged_candidates'] ]}"
        )
        # 6 post-PIM/finish/final
        pim_call_turn = r["C_pim_call_turn"]
        after_pim = next_event_after(details, sid, pim_call_turn) if pim_call_turn else None
        finish_all = t["finishes"]
        finish_txt = " | ".join(f"t{f.get('turn')}:{truncate(f.get('reason') or '', 260)}" for f in finish_all)
        c_final = r["C_final"]
        lines.append(
            f"6. **PIM 后分析/finish/最终裁决**：PIM 后下一轮：{truncate(event_text(after_pim), 300) if after_pim else '（无）'}；"
            f"finish 理由：{finish_txt}；首次正式裁决：{r['C_first_formal_verdict'].get('verdict') if r['C_first_formal_verdict'] else '—'}/"
            f"{r['C_first_formal_verdict'].get('local') if r['C_first_formal_verdict'] else '—'}；"
            f"最终正式裁决：**{c_final['verdict']}/{c_final['local']}**，bbox={r['C']['pred_bbox']}，"
            f"IoU bbox/pixel={r['C']['iou_bbox']}/{r['C']['iou_pixel']}，verdict_status={t['final_record']['verdict_status']}，"
            f"verdict_validation_failed={t['final_record']['verdict_validation_failed']}。"
        )
        # 7 LAST CHECK
        lc = r["C_last_check"]
        if lc["triggered"]:
            lc_txt = (f"触发 {lc['check_events']} 条检查（{','.join(lc['check_kinds'])}），"
                      f"返回调查 {lc['returns_to_investigation']} 次，rewrite-only {lc['rewrite_only_events']} 次；"
                      f"返回后补测工具：{','.join(lc['tools_after_return']) or '无'}；"
                      f"返回轮次：{lc['return_turns']}，重写轮次：{lc['rewrite_turns']}。"
                      f"首次正式裁决→最终裁决：{r['C_first_formal_verdict'].get('verdict') if r['C_first_formal_verdict'] else '—'}/"
                      f"{r['C_first_formal_verdict'].get('local') if r['C_first_formal_verdict'] else '—'} → {c_final['verdict']}/{c_final['local']}。")
        else:
            lc_txt = "未触发 LAST CHECK（0 检查、0 返回、0 重写）。"
        lines.append(f"7. **LAST CHECK 影响**：{lc_txt}")
        lines.append("")
    (ANA / "per_image_timelines.md").write_text("\n".join(lines), encoding="utf-8")


def write_raw_excerpts(rows: List[dict], details: dict):
    out = {
        "schema": "offline_analysis_14148_raw_excerpts/1",
        "note": "原始模型输出与关键专家/LAST CHECK 原文摘录；完整 traces 仍在 §14.147 目录。",
        "rows": [],
    }
    for r in rows:
        sid = r["sample_id"]
        t = details[sid]
        out["rows"].append({
            "sample_id": sid, "short": r["short"],
            "truth": {"label": r["label"], "truth_local": r["truth_local"]},
            "timeline_events": [{
                "turn": e["turn"], "context": e["context"], "phase": e["phase"],
                "action_type": e["action_type"], "tool": e["tool"],
                "call_outcome": e["call_outcome"], "format_retries": e["format_retries"],
                "evidence_id": e["evidence_id"],
                "raw_output": e["raw_output"],
                "planning": e["planning"],
                "verdict_payload": e["verdict_payload"],
            } for e in t["events"]],
            "finish_reasons": t["finishes"],
            "last_check": t["last_check"],
            "expert_evidence": {
                "probe": t["evidence"].get("probe"),
                "trufor": {
                    "evidence_id": (t["evidence"].get("trufor") or {}).get("evidence_id"),
                    "raw_metric": (t["evidence"].get("trufor") or {}).get("raw_metric"),
                    "map_stats": (t["evidence"].get("trufor") or {}).get("map_stats"),
                    "candidate_regions": t["trufor_candidates"],
                },
                "pim": {
                    "evidence_id": (t["evidence"].get("pim") or {}).get("evidence_id"),
                    "map_stats": (t["evidence"].get("pim") or {}).get("map_stats"),
                    "high_response_bbox_1000": (t["evidence"].get("pim") or {}).get("high_response_bbox_1000"),
                    "candidate_regions": (t["evidence"].get("pim") or {}).get("candidate_regions"),
                    "pim_region_check": t["pim_check"],
                },
            },
        })
    (ANA / "raw_excerpts.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


# difficulty writer is below (added in same module)
