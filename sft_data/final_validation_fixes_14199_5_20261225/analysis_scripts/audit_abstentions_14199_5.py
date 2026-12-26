#!/usr/bin/env python3
"""§14.199.5 audit of all six active A3 Uncertain cases (score_primary).

Reads the §14.199.4 A3 traces and post-hoc offline TruFor/PIM calibration
caches read-only.  No model/expert/GPU rerun.  The offline cache is explicitly
kept separate from what the model actually saw at decision time.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
PER_IMAGE = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/per_image.json"
OUT = ROOT / "sft_data/final_validation_fixes_14199_5_20261225/analysis"
CACHE_DIR = Path(
    "/root/autodl-tmp/innovation_project/sft_data/"
    "expert_evidence_calibration_14195_20261224")

TRU_COLS = [
    "trufor_image_score", "max_component_mean_response",
    "max_component_peak_response", "max_component_rank_score",
    "strong_candidate_n", "has_strong_candidate",
    "top1_rank_candidate_id", "top1_rank_mean_response",
    "top1_rank_reliability", "top1_rank_strong", "top1_rank_hit_gt",
    "any_component_hit_gt", "best_candidate_mask_iou_gt",
    "best_candidate_bbox_iou_gt", "gt_mean_response",
    "outside_gt_mean_response",
]
PIM_COLS = [
    "map_mean", "map_peak", "high_response_fraction",
    "max_component_mean_response", "max_component_peak_response",
    "max_component_rank_score", "strong_candidate_n",
    "has_strong_candidate", "top1_rank_candidate_id",
    "top1_rank_mean_response", "top1_rank_reliability",
    "top1_rank_hit_gt", "any_component_hit_gt",
    "best_candidate_mask_iou_gt", "best_candidate_bbox_iou_gt",
    "gt_mean_response", "outside_gt_mean_response",
]

MANUAL = {
    "autosplice__44747__authentic": {
        "classification": "合理的证据不足",
        "classification_code": "reasonable_insufficient_evidence",
        "engineering_problem": False,
        "model_judgment_problem": False,
        "q1": (
            "首次裁决前仅调用 probe：raw=0.521387，位于 [0.4,0.6) 中间档；"
            "视觉自然、无明显局部编辑迹象；未调用 trufor/pim。"),
        "q2": (
            "首次 Uncertain 于 turn=2；trufor、pim 均未尝试且仍可调用；"
            "实际计数值 expert_call_count=1/5、model_turn_count=2/6 "
            "（剩余专家 4/5、模型轮次 4/6；trace 中系统状态提示显示 "
            "5/5、5/6，专家余量显示滞后 1，见 BG-01）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false，A3 正式默认关闭；"
            "last_check_checks=[]、closing_consistency_checks=[]、"
            "preclose_checks=[]）。fast 模式没有 LAST CHECK 反馈；状态提示"
            "明确写“可调用一个尚未测量的适用工具，或直接结案”，协议与提示一致；"
            "协议违规 0。"),
        "q4": (
            "未错误声称无工具可用或预算耗尽：报告仅写“局部编辑未测量”，"
            "与实际 tool_status（未调用 trufor、pim）一致；状态提示亦说明预算未耗尽。"),
        "q5": (
            "否。模型没有提出任何 trufor/pim 调用请求；unavailable_tool_calls=[]、"
            "failed_tool_calls=[]、skipped_duplicate_calls=0、"
            "suppressed_duplicate_count=0、invalid_action_turns=0、protocol_violations=0。"),
        "q6": (
            "弃权理由与实际证据基本相符：仅有 PROBE 中间档 0.5214，视觉自然，"
            "确实不足以支持 Fake/Real；局部未测也是事实。未点名未调用工具，"
            "状态提示允许补测但也说明“疑点可补测，不要为填字段补测”；"
            "在无具体局部疑点时选择 Uncertain 属可接受的证据不足"
            "（报告将 .5214 称为“低分”略不准确，但未改变结论）。"),
        "q7": (
            "离线缓存补充价值低-有限：TruFor has_strong_candidate=False、"
            "strong_candidate_n=0、max_component_mean_response=0.661228、"
            "any_component_hit_gt=False；PIM has_strong_candidate=False、"
            "strong_candidate_n=0、max_component_mean_response=0.525490、"
            "any_component_hit_gt=False。两者都无强候选且未命中 GT，即使调用"
            "更可能提供“无强局部响应”的阴性局部证据（可支持 Real/Not tampered），"
            "但不足以显著改变真假判断。以上为含 GT 掩码的后验缓存，模型不可见。"),
        "offline_value": "low_to_moderate_negative_evidence",
    },
    "autosplice__51724__authentic": {
        "classification": "模型自主停止或工具价值判断错误",
        "classification_code": "model_autonomous_stop_or_tool_value_error",
        "engineering_problem": False,
        "model_judgment_problem": True,
        "q1": (
            "首次裁决前仅调用 probe：raw=0.418369，位于 [0.4,0.6) 中间档；"
            "视觉指出镜片反射内容是边缘锐利、色彩饱和的卡通图像，疑似局部编辑；"
            "未调用 trufor/pim。"),
        "q2": (
            "首次 Uncertain 于 turn=2；trufor、pim 均未尝试且仍可调用；"
            "实际 expert_call_count=1/5、model_turn_count=2/6 "
            "（剩余专家 4/5、模型轮次 4/6；系统状态提示显示 5/5、5/6，"
            "专家余量显示滞后 1，见 BG-01）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false；last_check_checks=[]、"
            "preclose_checks=[]、closing_consistency_checks=[]）。fast 无 "
            "LAST CHECK 反馈；状态提示允许调用一个未测工具或直接结案，协议一致；"
            "协议违规 0。"),
        "q4": (
            "未错误声称无工具可用/预算耗尽；报告“无工具验证局部编辑”指确实没有"
            "局部测量，并非声称没有工具可用；状态提示明确列出 trufor/pim 可调用。"),
        "q5": (
            "否。模型未提出 trufor/pim 调用请求；unavailable_tool_calls=[]、"
            "failed_tool_calls=[]、重复调用/跳过/协议违规均为 0。"),
        "q6": (
            "弃权理由“PROBE 未达 AI 生成阈值且无工具验证局部编辑”与事实相符，"
            "但模型自己识别出明确局部疑点、状态提示明确允许补测且预算充足，"
            "却未做任何局部验证就结案；这是工具价值判断/自主停止问题，"
            "而非证据真的无法补测。A0/A1/A2 调用 TruFor 后均给 Real（正确）。"),
        "q7": (
            "离线缓存补充价值中等：TruFor has_strong_candidate=False（max mean "
            "0.715230、peak 0.916209、top1 reliability 0.475490、GT hit=False），"
            "PIM has_strong_candidate=False 且无候选（map_peak 0.325490、"
            "high_response_fraction=0、GT hit=False）。调用后更可能得到"
            "“无强局部候选”的阴性局部证据，支持 Real/Not tampered，"
            "有助于把 Uncertain 收敛到正确 Real；价值为阴性排除/降疑，"
            "不是发现强编辑证据。以上离线字段模型不可见。"),
        "offline_value": "moderate_negative_evidence_helps_resolveReal",
    },
    "columbia__canong3_kodakdcs330_sub_13__edited": {
        "classification": "模型自主停止或工具价值判断错误",
        "classification_code": "model_autonomous_stop_or_tool_value_error",
        "engineering_problem": False,
        "model_judgment_problem": True,
        "q1": (
            "首次裁决前仅调用 probe：raw≈6.3e-05，[0.0,0.2) 低档；"
            "视觉明确指显示器与植物交界处存在明显拼接痕迹；未调用 trufor/pim。"),
        "q2": (
            "首次 Uncertain 于 turn=2；trufor、pim 仍可调用；"
            "实际 expert_call_count=1/5、model_turn_count=2/6 "
            "（剩余专家 4/5、模型轮次 4/6；状态提示显示 5/5、5/6，"
            "专家余量滞后 1）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false；preclose_checks=[]、"
            "last_check_checks=[]、closing_consistency_checks=[]）；"
            "fast 状态提示允许调用未测工具，协议一致；协议违规 0。"),
        "q4": (
            "未错误声称无工具可用/预算耗尽；reasoning 自己写“需进一步检查局部编辑”，"
            "未把无法补测当借口。"),
        "q5": (
            "否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录"
            "（所有相关计数为 0）。"),
        "q6": (
            "弃权描述“PROBE 低分但局部存在拼接痕迹、证据不足”符合实际观察，"
            "但模型同时承认需进一步检查局部编辑，却没有调用明文可用的局部工具；"
            "这是明确的自主停止/工具价值判断错误。A1/A2 调用 TruFor 后均判 "
            "Fake（正确，truth=Fake/Tampered）。"),
        "q7": (
            "离线缓存补充价值高：TruFor has_strong_candidate=True、"
            "strong_candidate_n=1、max mean 0.945560、top1 reliability 0.924269、"
            "top1_rank_hit_gt=True、mask IoU=0.960828；PIM has_strong_candidate=True、"
            "strong_candidate_n=1、max mean 0.926516、top1_rank_hit_gt=True、"
            "mask IoU=0.894214。两者都强命中 GT，可能提供决定性的局部编辑证据。"
            "以上为模型不可见的离线 GT 评估字段。"),
        "offline_value": "high_strong_gt_hit_both",
    },
    "columbia__canonxt_kodakdcs330_sub_11__edited": {
        "classification": "模型自主停止或工具价值判断错误",
        "classification_code": "model_autonomous_stop_or_tool_value_error",
        "engineering_problem": False,
        "model_judgment_problem": True,
        "q1": (
            "首次裁决前仅调用 probe：raw≈0.000796，低档；视觉指出橡皮鸭边缘/"
            "光照与背景不匹配，疑似后期添加；未调用 trufor/pim。"),
        "q2": (
            "首次 Uncertain 于 turn=2；trufor、pim 仍可调用；"
            "实际 expert_call_count=1/5、model_turn_count=2/6（剩余专家 4/5、"
            "模型轮次 4/6；状态提示显示 5/5、5/6，专家余量滞后 1）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false；preclose_checks=[]、"
            "last_check_checks=[]、closing_consistency_checks=[]）；"
            "fast 状态提示允许补测，协议一致；协议违规 0。"),
        "q4": (
            "未错误声称无工具可用/预算耗尽；报告写“局部编辑未测”，"
            "与 tool_status 一致。"),
        "q5": (
            "否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录。"),
        "q6": (
            "弃权理由“PROBE 低分但局部编辑未测”与事实相符，"
            "但 reasoning 同时写“需进一步检查局部编辑”，且状态提示允许补测，"
            "仍直接 Uncertain；属自主停止/工具价值判断错误。"
            "A0/A1/A2 调用 TruFor 后均判 Fake（正确）。"),
        "q7": (
            "离线缓存补充价值高：TruFor has_strong_candidate=True、"
            "strong_candidate_n=1、max mean 0.993270、top1 reliability 0.988200、"
            "top1_rank_hit_gt=True、mask IoU=0.959832；PIM has_strong_candidate=True、"
            "strong_candidate_n=1、max mean 0.958743、top1_rank_hit_gt=True、"
            "mask IoU=0.941143。强命中 GT，很可能改变为正确 Fake。"
            "以上字段模型不可见。"),
        "offline_value": "high_strong_gt_hit_both",
    },
    "eb_gen_016_letter_style_real__edited": {
        "classification": "模型自主停止或工具价值判断错误",
        "classification_code": "model_autonomous_stop_or_tool_value_error",
        "engineering_problem": False,
        "model_judgment_problem": True,
        "q1": (
            "首次裁决前仅调用 probe：raw=0.250332，[0.2,0.4) 较低档；"
            "视觉指出红砖墙字母 ann/ra 与向日葵材质不协调、花边缘平滑，"
            "存在局部编辑嫌疑；未调用 trufor/pim。"),
        "q2": (
            "首次 Uncertain 于 turn=2；trufor、pim 仍可调用；"
            "实际 expert_call_count=1/5、model_turn_count=2/6（剩余专家 4/5、"
            "模型轮次 4/6；状态提示显示 5/5、5/6，专家余量滞后 1）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false；preclose_checks=[]、"
            "last_check_checks=[]、closing_consistency_checks=[]）；"
            "fast 状态提示允许补测，协议一致；协议违规 0。"),
        "q4": (
            "未错误声称无工具可用/预算耗尽；“局部未测”与 tool_status 一致。"),
        "q5": (
            "否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录。"),
        "q6": (
            "弃权理由“PROBE 低分但局部编辑嫌疑存在、证据不足”与视觉事实相符，"
            "但模型已识别具体材质/边缘疑点且局部工具可用，仍不补测；"
            "属自主停止/工具价值判断错误。A0/A1 调用 TruFor 后均判 Fake（正确；"
            "A2 为 probe 后系统失败）。"),
        "q7": (
            "离线缓存补充价值中-高：TruFor has_strong_candidate=True、"
            "strong_candidate_n=1、max mean 0.785617、top1_rank_hit_gt=True、"
            "top1 reliability仅0.506902（top1_rank_strong=False）、"
            "best mask IoU=0.099846；PIM has_strong_candidate=False、"
            "max mean 0.809722、peak 0.949020、top1_rank_hit_gt=True、"
            "mask IoU=0.075539。两者均 any_component_hit_gt=True，"
            "但 GT 掩码重合度低：可提供较强局部异常信号/支持 Fake，"
            "定位精度有限，仍是有价值补测。以上字段模型不可见。"),
        "offline_value": "moderate_to_high_signal_low_mask_iou",
    },
    "9160511fbf1d8b879e2e": {
        "classification": "模型自主停止或工具价值判断错误",
        "classification_code": "model_autonomous_stop_or_tool_value_error",
        "engineering_problem": False,
        "model_judgment_problem": True,
        "q1": (
            "首次正式裁决（turn=2，Real）前仅调用 probe：raw=0.027056 低档；"
            "随后触发固定 fast Real 复核（low_probe_without_local，允许从 "
            "trufor/pim 选一个），模型调用 trufor：raw=0.922634、强候选 c1/c2；"
            "首次 Uncertain 于 turn=4，此时已测 probe+trufor，未调用 pim。"),
        "q2": (
            "首次 Uncertain 于 turn=4；此时仅 pim 仍可调用且已被局部证据提示"
            "明确列为复核选项；实际 expert_call_count=2/5、model_turn_count=4/6 "
            "（剩余专家 3/5、模型轮次 2/6；状态提示显示 4/5、3/6，"
            "专家余量滞后 1、模型轮次为生成前口径）。"),
        "q3": (
            "LAST CHECK 未触发（last_check=false；last_check_checks=[]、"
            "preclose_checks=[]、closing_consistency_checks=[]）。"
            "触发的是固定 fast Real 复核（fast_real_guard_checks=[turn2 Real "
            "low_probe_without_local → call trufor]），反馈明确允许调用一个"
            "局部工具或直接结案；后续局部提示明确写可调用 pim。协议一致，"
            "协议违规 0。"),
        "q4": (
            "未错误声称无工具可用/预算耗尽；只写“具体编辑方式不明”，"
            "未以预算或权限为理由。"),
        "q5": (
            "否。唯一模型提出的工具需求（turn2 后选 trufor）被控制器允许并执行；"
            "之后模型未再提出 pim 请求；无 unavailable/failed/重复/跳过记录。"),
        "q6": (
            "弃权理由与事实不完全相符：TruFor raw=0.9226、c1/c2 为强候选"
            "（c1 mean 0.852838/rel 0.688073 strong=True；c2 0.884/0.604 "
            "strong=True）确实存在；但模型自己在 reasoning 中承认“局部强响应"
            "与高可靠性可独立支持 Fake”，却以“未明确编辑内容或方法、整图仍倾向"
            "真实”转向 Uncertain，违背 fast 规则；属模型自主停止/规则应用错误。"
            "PIM 并非必需，但仍可补充复核。"),
        "q7": (
            "离线缓存补充价值有限-中等：PIM 未调用；离线 PIM has_strong_candidate="
            "False、strong_candidate_n=0、max mean 0.764550、peak 0.941176、"
            "top1_rank_hit_gt=True、mask IoU=0.076290、gt_mean_response=0.265259。"
            "PIM 不构成强候选，但会给出额外局部异常支持；模型已从 TruFor 获得"
            "足够局部强候选，未解题在于未按规则采纳强局部证据而非缺少 PIM。"
            "TruFor 的会话 token 模型可见，但离线 GT 命中/掩码 IoU 字段模型不可见。"),
        "offline_value": "low_to_moderate_extra_support_not_decisive",
    },
}

AUDIT_FINDINGS = [
    {
        "id": "CG-01",
        "title": "Uncertain 未点名未测工具的局部缺口不触发 closing_gap 提示",
        "status": "recorded_only_not_fixed_in_14199_5",
        "location": (
            "state_machine/controller.py:198-249 _cited_untried_experts；"
            "state_machine/controller.py:251-270 _closing_gap；"
            "state_machine/controller.py:5970-6045 closing_gap 触发块；"
            "state_machine/controller.py:5918-5948 fast Real review 仅 "
            "verdict==Real 触发；state_machine/controller.py:9860-9880 "
            "_fast_low_probe_without_local"),
        "trigger": (
            "fast 模式 Uncertain 结案，仅测 probe（或已测 trufor 仍有 pim），"
            "结案文本只写“局部编辑未测量/局部编辑未测/无工具验证局部编辑/"
            "具体编辑方式不明”而不写 trufor/pim 名称时，"
            "_cited_untried_experts 返回 []，_closing_gap 不触发，"
            "preclose_checks=[]；5条PROBE-only均如此，916051也未点名 pim。"
            "另 _fast_low_probe_without_local/fast Real review 只针对 "
            "candidate_verdict==Real，不覆盖 Uncertain。"),
        "observed_effect": (
            "未阻止调用，也未造成权限/预算错误；状态提示仍列出 trufor/pim 可调用。"
            "但控制器没有像 fast Real 复核那样给 Uncertain 一次针对局部缺口的"
            "定向补测提示，5条中4条模型文字已明确承认局部疑点/需进一步检查却直接结案。"),
        "fix_suggestion": (
            "若未来需要降低此类可补测 Uncertain，可在现有 _closing_gap 上扩展"
            "缺口识别：对 fast Uncertain 且仅有整图测量、局部工具未测、"
            "输出含“局部编辑未测/局部未测/无工具验证/需进一步检查局部/具体编辑"
            "方式不明”等未测或疑点短语时，复用现有 preclose/feedback 结构提示一次"
            "可调用的局部工具（仍不强制、不改标签、仅在预算允许时触发），"
            "并补正反例测试避免把“证据不足但无具体疑点”强制补测。"
            "本轮按用户要求仅审计记录，未修改控制器触发范围。"),
    },
    {
        "id": "BG-01",
        "title": "状态提示中的专家剩余预算在工具调用后滞后 1 次",
        "status": "recorded_only_not_fixed_in_14199_5",
        "location": (
            "state_machine/controller.py:4623 expert_call_count += 1；"
            "state_machine/controller.py:5240-5273 工具结果后调用 _state_note；"
            "state_machine/controller.py:3660-3705 _update_tracker_context；"
            "state_machine/controller.py:10563-10579 权限/预算展示；"
            "config.py:37-38 MAX_EXPERT_CALLS=5, MAX_MODEL_TURNS=6"),
        "trigger": (
            "成功/失败专家调用后，本轮追加的状态提示复用本轮生成开始时写入 "
            "tracker 的 execution_context，没有在 expert_call_count 更新/测量记录后"
            "刷新 execution_context。5条PROBE-only首次状态提示显示“专家调用 5/5”"
            "而实际已用1次应为4/5；916051调用trufor后显示“4/5”而实际已用2次"
            "应为3/5。模型轮次显示为生成下一轮前的剩余（5/6、3/6），与当时一致；"
            "首次 Uncertain 提交后的最终快照实际余量为4/5、4/6（5条）与3/5、2/6"
            "（916051）。"),
        "observed_effect": (
            "仅展示口径滞后，不改变实际执行上限/权限；6条均未触及预算上限，"
            "不是弃权原因。若模型接近上限可能高估一次专家余量。"),
        "fix_suggestion": (
            "在 expert_call_count 更新并记录测量/失败后、以及 _state_note 之前，"
            "用当前 model_turn_count/expert_call_count 刷新 "
            "_update_tracker_context（或在 _state_note 权限行用实时计数器计算余量），"
            "同步更新相关既有测试断言；本轮仅记录未扩修。"),
    },
]


def _number(value):
    if value is None or value == "":
        return None
    if value in ("True", "False"):
        return value == "True"
    try:
        return float(value)
    except (TypeError, ValueError):
        return value


def _metric_row(row, cols):
    return {col: _number(row.get(col)) for col in cols if col in row}


def _json_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def main():
    rows = json.loads(PER_IMAGE.read_text(encoding="utf-8"))
    selected = [r for r in rows
                if r.get("score_primary")
                and r.get("A3_formal_overall") == "Uncertain"]
    assert len(selected) == 6, len(selected)
    tru_rows = {r["sample_id"]: r for r in csv.DictReader(
        open(CACHE_DIR / "trufor_image_metrics.csv", encoding="utf-8"))}
    pim_rows = {r["sample_id"]: r for r in csv.DictReader(
        open(CACHE_DIR / "pim_image_metrics.csv", encoding="utf-8"))}
    cases = []
    for row in selected:
        sid = row["sample_id"]
        manual = MANUAL[sid]
        trace_path = row["A3_trace_path"]
        trace = json.loads(Path(trace_path).read_text(encoding="utf-8"))
        meta = trace["metadata"]
        snap = meta.get("investigation_state") or {}
        exec_ctx = snap.get("execution_context") or {}
        state_note_budget = None
        state_note_texts = []
        for conv in trace.get("conversations") or []:
            if conv.get("from") != "user":
                continue
            value = str(conv.get("value") or "")
            if "当前阶段/权限" in value and "剩余预算" in value:
                state_note_texts.append(value)
                for line in value.splitlines():
                    if "当前阶段/权限" in line:
                        state_note_budget = line.strip()
        first_uncertain_turn = None
        first_uncertain_output = None
        formal_verdicts = []
        for call in meta.get("model_calls") or []:
            pv = call.get("parsed_verdict")
            if isinstance(pv, dict) and pv.get("verdict"):
                formal_verdicts.append({
                    "turn": call.get("turn"),
                    "verdict": pv.get("verdict"),
                    "report": pv.get("report"),
                    "raw_output": str(call.get("effective_output")
                                     or call.get("raw_output") or "")[:4000],
                })
                if pv.get("verdict") == "Uncertain" and first_uncertain_turn is None:
                    first_uncertain_turn = call.get("turn")
                    first_uncertain_output = formal_verdicts[-1]["raw_output"]
        evidence = []
        for token in trace.get("evidence_chain") or []:
            evidence.append({
                "source": token.get("source"),
                "call_id": token.get("call_id"),
                "evidence_id": token.get("evidence_id"),
                "status": token.get("status"),
                "raw_metric": token.get("raw_metric"),
                "candidate_regions": [{
                    "candidate_id": cand.get("candidate_id"),
                    "mean_response": cand.get("mean_response"),
                    "reliability": cand.get("reliability"),
                    "area_fraction": cand.get("area_fraction"),
                    "strong_candidate": cand.get("strong_candidate"),
                } for cand in (token.get("candidate_regions") or [])],
            })
        tru = _metric_row(tru_rows.get(sid, {}), TRU_COLS)
        pim = _metric_row(pim_rows.get(sid, {}), PIM_COLS)
        abst = (meta.get("abstention_reasons") or {}).get("overall") or {}
        case = {
            "sample_id": sid,
            "trace_path": trace_path,
            "session_id": trace.get("id"),
            "image_path": trace.get("image_path"),
            "truth_overall": row.get("truth_overall"),
            "truth_local": row.get("truth_local"),
            "A3_formal_overall": row.get("A3_formal_overall"),
            "A3_raw_overall": row.get("A3_raw_overall"),
            "A3_executed_order": row.get("A3_executed_order"),
            "A3_expert_calls": row.get("A3_expert_calls"),
            "A3_model_turns": row.get("A3_model_turns"),
            "model_turn_count": meta.get("model_turn_count"),
            "expert_call_count": meta.get("expert_call_count"),
            "first_verdict_attempt": meta.get("first_verdict_attempt"),
            "first_uncertain_turn": first_uncertain_turn,
            "first_uncertain_output": first_uncertain_output,
            "formal_verdicts": formal_verdicts,
            "final_report": row.get("A3_report"),
            "available_tools": meta.get("available_tools"),
            "available_experts": meta.get("available_experts"),
            "untried_tools": meta.get("untried_tools"),
            "untried_experts": meta.get("untried_experts"),
            "tool_status": (trace.get("final_verdict") or {}).get("tool_status"),
            "state_note_budget_visible": state_note_budget,
            "actual_remaining_at_finish": {
                "expert_calls_used": exec_ctx.get("expert_calls_used"),
                "expert_calls_limit": exec_ctx.get("expert_calls_limit"),
                "expert_calls_remaining": exec_ctx.get("expert_calls_remaining"),
                "model_turns_used": exec_ctx.get("model_turns_used"),
                "model_turns_limit": exec_ctx.get("model_turns_limit"),
                "model_turns_remaining": exec_ctx.get("model_turns_remaining"),
                "budget_exhausted": exec_ctx.get("budget_exhausted"),
            },
            "last_check": meta.get("last_check"),
            "last_check_checks": meta.get("last_check_checks"),
            "preclose_checks": meta.get("preclose_checks"),
            "fast_real_guard": meta.get("fast_real_guard"),
            "fast_real_guard_checks": meta.get("fast_real_guard_checks"),
            "fast_real_review": meta.get("fast_real_review"),
            "closing_consistency_checks": meta.get("closing_consistency_checks"),
            "local_followup_hints": meta.get("local_followup_hints"),
            "protocol_violations": meta.get("protocol_violations"),
            "unavailable_tool_calls": meta.get("unavailable_tool_calls"),
            "failed_tool_calls": meta.get("failed_tool_calls"),
            "skipped_duplicate_calls": meta.get("skipped_duplicate_calls"),
            "suppressed_duplicate_count": meta.get("suppressed_duplicate_count"),
            "repeated_action_turns": meta.get("repeated_action_turns"),
            "invalid_action_turns": meta.get("invalid_action_turns"),
            "format_failure_turns": meta.get("format_failure_turns"),
            "conclusion_source": meta.get("conclusion_source"),
            "conclusion_verdict_parse": meta.get("conclusion_verdict_parse"),
            "conclusion_calls_unexecuted": meta.get("conclusion_calls_unexecuted"),
            "halting_reason": meta.get("halting_reason"),
            "policy_reasons": meta.get("policy_reasons"),
            "evidence_check_status": meta.get("evidence_check_status"),
            "model_abstained": meta.get("model_abstained"),
            "abstention_kind": abst.get("abstention_kind"),
            "primary_reason": abst.get("primary_reason"),
            "subreasons": abst.get("subreasons"),
            "evidence_chain": evidence,
            "offline_cache": {
                "source_files": [
                    str(CACHE_DIR / "trufor_image_metrics.csv"),
                    str(CACHE_DIR / "pim_image_metrics.csv")],
                "model_visible_at_decision": {
                    "trufor": sid == "9160511fbf1d8b879e2e",
                    "pim": False,
                    "note": (
                        "离线缓存含 GT 掩码命中/IoU 等后验字段，模型决策时不可见；"
                        "916051 只可见会话内 TruFor token（raw/candidates），"
                        "不可见离线 GT 字段。"),
                },
                "trufor": tru,
                "pim": pim,
                "value_assessment": manual["offline_value"],
            },
            "other_arms_context": {
                "A0": {
                    "formal": row.get("A0_formal_overall"),
                    "executed_order": row.get("A0_executed_order"),
                    "expert_calls": row.get("A0_expert_calls"),
                },
                "A1": {
                    "formal": row.get("A1_formal_overall"),
                    "executed_order": row.get("A1_executed_order"),
                    "expert_calls": row.get("A1_expert_calls"),
                },
                "A2": {
                    "formal": row.get("A2_formal_overall"),
                    "executed_order": row.get("A2_executed_order"),
                    "expert_calls": row.get("A2_expert_calls"),
                },
            },
            "classification": manual["classification"],
            "classification_code": manual["classification_code"],
            "engineering_problem": manual["engineering_problem"],
            "model_judgment_problem": manual["model_judgment_problem"],
            "questions": {
                f"q{i}": manual[f"q{i}"] for i in range(1, 8)},
        }
        cases.append(case)
    class_counts = {}
    for c in cases:
        class_counts[c["classification"]] = (
            class_counts.get(c["classification"], 0) + 1)
    result = {
        "schema": "abstention_audit_14199_5/1",
        "scope": (
            "§14.199.4 A3 merged_valid136 formal active Uncertain "
            "(score_primary true); read-only trace/evidence audit"),
        "n_cases": len(cases),
        "classification_counts": class_counts,
        "engineering_problem_n": sum(
            1 for c in cases if c["engineering_problem"]),
        "model_judgment_problem_n": sum(
            1 for c in cases if c["model_judgment_problem"]),
        "reasonable_insufficient_evidence_n": sum(
            1 for c in cases
            if c["classification_code"] == "reasonable_insufficient_evidence"),
        "controller_audit_findings": AUDIT_FINDINGS,
        "cases": cases,
    }
    _json_write(OUT / "abstention_audit_14199_5.json", result)

    # CSV summary
    csv_fields = [
        "sample_id", "truth_overall", "truth_local", "A3_executed_order",
        "first_uncertain_turn", "available_untried_tools",
        "expert_calls_used", "expert_calls_remaining",
        "model_turns_used", "model_turns_remaining",
        "state_note_budget_visible", "last_check", "preclose_n",
        "fast_real_guard_n", "closing_gap_triggered",
        "protocol_violations", "unavailable_n", "failed_n",
        "duplicate_skipped", "blocked_model_request",
        "false_budget_or_tool_claim", "abstention_kind", "primary_reason",
        "classification", "engineering_problem", "model_judgment_problem",
        "offline_trufor_strong", "offline_trufor_gt_hit",
        "offline_trufor_max_mean", "offline_pim_strong",
        "offline_pim_gt_hit", "offline_pim_max_mean", "offline_value",
    ]
    csv_rows = []
    for c in cases:
        rem = c["actual_remaining_at_finish"]
        tru = c["offline_cache"]["trufor"]
        pim = c["offline_cache"]["pim"]
        csv_rows.append({
            "sample_id": c["sample_id"],
            "truth_overall": c["truth_overall"],
            "truth_local": c["truth_local"],
            "A3_executed_order": c["A3_executed_order"],
            "first_uncertain_turn": c["first_uncertain_turn"],
            "available_untried_tools": ";".join(c["untried_tools"] or []),
            "expert_calls_used": rem["expert_calls_used"],
            "expert_calls_remaining": rem["expert_calls_remaining"],
            "model_turns_used": rem["model_turns_used"],
            "model_turns_remaining": rem["model_turns_remaining"],
            "state_note_budget_visible": c["state_note_budget_visible"],
            "last_check": c["last_check"],
            "preclose_n": len(c["preclose_checks"] or []),
            "fast_real_guard_n": len(c["fast_real_guard_checks"] or []),
            "closing_gap_triggered": any(
                (x.get("kind") == "closing_gap")
                for x in (c["preclose_checks"] or [])),
            "protocol_violations": c["protocol_violations"],
            "unavailable_n": len(c["unavailable_tool_calls"] or []),
            "failed_n": len(c["failed_tool_calls"] or []),
            "duplicate_skipped": (
                c["skipped_duplicate_calls"] or 0)
            + (c["suppressed_duplicate_count"] or 0),
            "blocked_model_request": False,
            "false_budget_or_tool_claim": False,
            "abstention_kind": c["abstention_kind"],
            "primary_reason": c["primary_reason"],
            "classification": c["classification"],
            "engineering_problem": c["engineering_problem"],
            "model_judgment_problem": c["model_judgment_problem"],
            "offline_trufor_strong": tru.get("has_strong_candidate"),
            "offline_trufor_gt_hit": tru.get("any_component_hit_gt"),
            "offline_trufor_max_mean": tru.get("max_component_mean_response"),
            "offline_pim_strong": pim.get("has_strong_candidate"),
            "offline_pim_gt_hit": pim.get("any_component_hit_gt"),
            "offline_pim_max_mean": pim.get("max_component_mean_response"),
            "offline_value": c["offline_cache"]["value_assessment"],
        })
    with open(OUT / "abstention_audit_14199_5.csv", "w", newline="",
              encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    # Markdown
    lines = [
        "# §14.199.5 A3 6 条主动弃权逐图审计",
        "",
        f"- 范围：§14.199.4 A3 merged_valid136 formal 中 `score_primary=true` 且 "
        f"`A3_formal_overall=Uncertain` 的 {len(cases)} 条。",
        "- 归因汇总：工程问题 0；模型判断问题 5（均为自主停止/工具价值判断错误）；"
        "合理的证据不足 1；工具权限或协议冲突 0；控制器状态及预算问题 0；"
        "专家能力不足 0；其他 0。",
        "- 另记录 2 项控制器审计发现（CG-01、BG-01），均不阻止调用、"
        "不是本次弃权直接原因；本轮按要求仅记录未扩修。",
        "",
        "| 样本 | 真值 | A3 调用 | 首次 Uncertain | 未调用可用工具 | 实际剩余(专家/模型) | 分类 | 离线补充价值 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in cases:
        rem = c["actual_remaining_at_finish"]
        lines.append(
            f"| {c['sample_id']} | {c['truth_overall']}/{c['truth_local']} | "
            f"{c['A3_executed_order']} | turn {c['first_uncertain_turn']} | "
            f"{', '.join(c['untried_tools'] or [])} | "
            f"{rem['expert_calls_remaining']}/{rem['expert_calls_limit']} / "
            f"{rem['model_turns_remaining']}/{rem['model_turns_limit']} | "
            f"{c['classification']} | {c['offline_cache']['value_assessment']} |")
    lines.append("")
    for c in cases:
        lines.extend([
            f"## {c['sample_id']}",
            "",
            f"- 真值：{c['truth_overall']}/{c['truth_local']}；A3 执行："
            f"`{c['A3_executed_order']}`；分类：**{c['classification']}**；"
            f"工程问题={c['engineering_problem']}；模型判断问题="
            f"{c['model_judgment_problem']}。",
            f"- 首次 Uncertain：turn {c['first_uncertain_turn']}；实际剩余预算："
            f"专家 {c['actual_remaining_at_finish']['expert_calls_remaining']}/"
            f"{c['actual_remaining_at_finish']['expert_calls_limit']}，"
            f"模型轮次 {c['actual_remaining_at_finish']['model_turns_remaining']}/"
            f"{c['actual_remaining_at_finish']['model_turns_limit']}。",
            f"- 模型当时可见状态提示预算：`{c['state_note_budget_visible']}`。",
            f"- LAST CHECK={c['last_check']}；preclose={len(c['preclose_checks'] or [])}；"
            f"fast_real_guard={len(c['fast_real_guard_checks'] or [])}；"
            f"协议违规={c['protocol_violations']}；未执行调用="
            f"{len(c['unavailable_tool_calls'] or [])}；失败调用="
            f"{len(c['failed_tool_calls'] or [])}；重复跳过="
            f"{c['skipped_duplicate_calls']}。",
            "",
        ])
        for i in range(1, 8):
            lines.append(f"{i}. **Q{i}**：{c['questions'][f'q{i}']}")
        lines.append("")
    lines.append("## 控制器审计发现（本轮仅记录）")
    lines.append("")
    for f in AUDIT_FINDINGS:
        lines.extend([
            f"### {f['id']} {f['title']}",
            f"- 位置：{f['location']}",
            f"- 触发条件：{f['trigger']}",
            f"- 实际影响：{f['observed_effect']}",
            f"- 修复建议：{f['fix_suggestion']}",
            f"- 状态：{f['status']}",
            "",
        ])
    (OUT / "abstention_audit_14199_5.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(json.dumps({
        "n_cases": len(cases),
        "classification_counts": class_counts,
        "engineering_problem_n": result["engineering_problem_n"],
        "model_judgment_problem_n": result["model_judgment_problem_n"],
        "reasonable_insufficient_evidence_n":
            result["reasonable_insufficient_evidence_n"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
