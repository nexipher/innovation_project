"""
The evidence ledger: what was actually measured, and what may be said about it
(G7 §4.17 R3/R4).

The audit found 45 sentences in which the model reports a result for an expert
that produced no token — including one that fabricated a whole
`calibrated_likelihood: Real=0.551` field.  The pipeline could not catch any of
them, because the validator reads the rendered sample and the fabrication lives
in the model's own closing turn.

This module is the authority that was missing.  A claim about a measurement
either matches the ledger or it does not, and the ledger is **bound by
expert → evidence_id → field → value**, not by "the number appears somewhere":

  * an expert's numbers may only be used for that expert (the review's
    "PROBE score quoted as the noise expert's result" is `misattributed_value`
    and names the real owner);
  * a value may only be called a calibrated probability when it comes from the
    likelihood fields (the review's "raw metric presented as a probability" is
    `misattributed_field`);
  * P(Real) and P(Fake) are different fields, so swapping them is visible.

Three boundaries matter as much as the checks:

  * advising a call, saying one was not made, or hypothesising a result are not
    claims and must not be flagged (the audit's first version flagged them);
  * negation is judged **per clause**, not per sentence: "噪声专家显示低噪声，
    但不能单独确定真假" still states a measurement and must be checked;
  * a flag is evidence for a person or a correction prompt to act on, never a
    verdict on its own.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

SENTENCE_SPLIT = re.compile(r"[。；;\n]")
CLAUSE_SPLIT = re.compile(r"[，,、]")
# §14.166 AD-1: a comma-like separator between candidate ids ("c1、c2、c3")
# lists candidates, it does not start a new claim clause.  Splitting there lost
# the earlier candidate ids and bound later values to only the last candidate.
_CLAUSE_SPLIT_SAFE = re.compile(r"[，,]|、(?!\s*c\d)", re.I)


def _split_clauses(text: str) -> List[str]:
    """Split on top-level commas; keep parenthetical descriptions intact.

    §14.191: commas inside '（响应 0.830，可靠性 0.406）' join one candidate's
    fields and must not detach the second field from its expert/candidate
    context.  'c1、c2、c3' lists also stay together, matching the previous
    safe-split behavior.
    """
    text = text or ""
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    index = 0
    while index < len(text):
        ch = text[index]
        # Only natural-language parentheses group fields across commas
        # (e.g. "（响应 0.830，可靠性 0.406）").  Square brackets are JSON
        # arrays/bboxes: coordinates are already stripped by _clean_sentence,
        # and treating JSON '[' as a parenthesis used to shield every comma in
        # a suspicious_regions reason from clause splitting, so an area value
        # after "同区可靠性为 0.639，覆盖图像 22.2%" inherited the earlier
        # reliability role.  JSON braces/brackets must not suppress prose
        # comma boundaries.
        if ch in "（(":
            depth += 1
        elif ch in "）)":
            depth = max(0, depth - 1)
        split = False
        if depth == 0:
            if ch in "，,":
                split = True
            elif ch == "、" and not re.match(
                    r"\s*c\d", text[index + 1:], re.I):
                split = True
        if split:
            piece = "".join(buf).strip()
            if piece:
                parts.append(piece)
            buf = []
        else:
            buf.append(ch)
        index += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts
# A leading-digit guard keeps ids (E-1a2b), versions (v2) and identifiers out.
# Scientific notation ("6.3e-05") is one value, not 6.3 followed by a stray id.
NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.\-])(?P<num>\d+(?:\.\d+)?)"
    r"(?:[eE](?P<exp>[+-]?\d+))?\s*(?P<pct>[%％])?")
COORDINATE_BLOCK = re.compile(r"\[[^\[\]]*\]")
DIMENSION = re.compile(r"\d+(?:\.\d+)?\s*[×xX*]\s*\d+(?:\.\d+)?")
# §14.138: legal score intervals / bands such as [0.6,0.8) or 0.6–0.8 are
# rules or reading bands, not measured values.  Bracketed half-open intervals
# were previously not matched by COORDINATE_BLOCK (it required a closing ]),
# so 0.6 and 0.8 were reported as fabricated expert values.
SCORE_INTERVAL_BRACKET = re.compile(
    r"[\[\(]\s*\d+(?:\.\d+)?\s*[,，]\s*\d+(?:\.\d+)?\s*[\]\)]")
SCORE_INTERVAL_RANGE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:–|—|-|~|～|至|到)\s*(\d+(?:\.\d+)?)(?![\d.])")
RULE_THRESHOLD_CONTEXT = re.compile(
    r"(强档|强候选|阈值|门槛|标准|规则|条件|要求|判定|strong|candidate threshold|threshold)",
    re.I)
RULE_COMPARATOR_BEFORE = re.compile(
    r"(?:≥|>=|＞=|>|≤|<=|＜=|＜|<|不低于|不超过|大于|小于|高于|低于|至少|至多|超过|"
    r"(?:阈值|门槛|强档|强候选|标准|规则|要求)(?:要求|标准|阈值|门槛)?\s*"
    r"(?:为|是|=|[:：])?)\s*$")
RULE_COMPARATOR_AFTER = re.compile(
    r"^\s*(?:以上|以下|及以上|及以下|即强|即可|才|便可|可视为|视为)")
# Threshold constants that are actually part of the delivered rules (`0.5` is
# the local diagnostic / PROBE discriminant threshold; `0.2/0.4/0.6/0.8` are
# PROBE reading-band edges).  Strong-candidate thresholds are imported lazily
# from the single rule definition in state_machine.candidate_policy so the
# ledger cannot drift from the controller/pif rules (a top-level import would
# be circular because state_machine.__init__ imports controller).
PROBE_THRESHOLD_EDGES = (0.2, 0.4, 0.6, 0.8)
_LOCAL_DIAGNOSTIC_THRESHOLD = 0.5
_STRONG_RULE_THRESHOLDS_CACHE: Optional[dict] = None
PROBE_CONTEXT = re.compile(
    r"(probe|探针|整图|图级|图像分数|整图异常分数|档位|五档|分档|区间|"
    r"弱信号|强信号|低档|高档|band|range)", re.I)
_EXPLICIT_RULE_THRESHOLD_RE = re.compile(
    r"(强候选|强档|strong[- ]candidate|strong\s+(?:threshold|standard|requirement)|"
    r"阈值|门槛|标准|规则|水平|级别|threshold|cutoff|standard|requirement|criteria)",
    re.I)
_SYSTEM_RULE_CONSEQUENCE_RE = re.compile(
    r"(?:系统|只要|一律|固定(?:规则|阈值)|必须(?:判|为|达到|满足|视为|写成)|"
    r"应当?判|即判|就(?:必须|应)?判)", re.I)
_RULE_THRESHOLD_LIST_RE = re.compile(
    r"(?:可用|合法)?规则阈值[^。；;\n]{0,24}?[：:=（(]?\s*$", re.I)
_DESCRIPTIVE_HIGH_RE = re.compile(
    r"(?:高于|大于|超过|不低于|至少|≥|>=|＞|>)\s*[（(]?\s*(?:约|约为|approximately|about)?\s*$", re.I)
_DESCRIPTIVE_LOW_RE = re.compile(
    r"(?:低于|小于|不超过|至多|不高于|≤|<=|＜|<)\s*[（(]?\s*(?:约|约为|approximately|about)?\s*$", re.I)
LOCAL_CONTEXT = re.compile(
    r"(trufor|pim|可靠性|reliability|响应|response|mean_response|强档|强候选|"
    r"strong[- ]candidate|阈值|threshold|局部)",
    re.I)


def _strong_rule_thresholds() -> dict:
    """Return the existing strong-candidate thresholds from candidate_policy."""
    global _STRONG_RULE_THRESHOLDS_CACHE
    if _STRONG_RULE_THRESHOLDS_CACHE is None:
        from state_machine.candidate_policy import (
            PIM_STRONG_MEAN_RESPONSE,
            TRUFOR_STRONG_MEAN_RESPONSE,
            TRUFOR_STRONG_RELIABILITY,
        )
        _STRONG_RULE_THRESHOLDS_CACHE = {
            "trufor_response": float(TRUFOR_STRONG_MEAN_RESPONSE),
            "trufor_reliability": float(TRUFOR_STRONG_RELIABILITY),
            "pim_response": float(PIM_STRONG_MEAN_RESPONSE),
        }
    return _STRONG_RULE_THRESHOLDS_CACHE


def _local_rule_thresholds() -> Tuple[float, ...]:
    cfg = _strong_rule_thresholds()
    return tuple(sorted({
        _LOCAL_DIAGNOSTIC_THRESHOLD,
        cfg["trufor_response"],
        cfg["trufor_reliability"],
        cfg["pim_response"],
    }))


def __getattr__(name):
    # Backward-compatible module attribute; lazy to avoid an import cycle.
    if name == "LOCAL_RULE_THRESHOLDS":
        return _local_rule_thresholds()
    raise AttributeError(name)
# Call tags are requests, not measurements; the bbox inside them is a
# coordinate, and "1. <call_noise>…" is a list marker, not a value.  Leaving
# them in made the replay flag "1" as the JPEG expert's reliability.
CALL_TAG = re.compile(r"</?call_\w+>", re.I)
# A list marker is followed by a space or a tag — never by a digit, which is
# what separates "1. 的测量结果" from the value "0.0750" (reading that as a
# marker turned every "0.XXXX" at a clause start into "XXXX").
# §14.163: also recognise list markers after a colon (：/ :), full-width
# parentheses and ASCII ) when not part of a decimal/measurement.  In
# particular "1）PROBE..." / "2）trufor..." used to leave the leading digit as
# a bare number and flag it as a fabricated / misattributed measurement.
ENUMERATOR = re.compile(
    r"(?P<prefix>^|[\s（(:：])(?P<num>\d+)\s*(?:"
    r"\.\s*(?=\s|<|$)|"
    r"[）)]\s*(?=\s|<|[^\d])|"
    r"、\s*)")
# "校准概率为 3.09" states a value without any of the verbs above; a bare
# copula only counts as a claim when a number follows it, so "因为…" and
# "认为…" are not read as measurements.
ASSIGNMENT = re.compile(r"(?:为|是|等于|约等于|≈|=)\s*约?\s*\d")
# "PROBE 原始分数 0.3431" states a value with no verb at all — the number
# follows the quantity's own name, which is a claim just as much as
# "得分为 0.3431" is.
CUE_VALUE = re.compile(r"(得分|分数|原始|度量|读数|水平|指标|概率|可能性|似然)"
                       r"\s*(?:为|是|等于|=|约|≈)?\s*[约≈]?\s*\d")

RESULT_VERBS = ("显示", "表明", "给出", "得到", "返回", "指出", "说明", "测得", "读数",
                "得分", "结果为", "水平为", "输出的", "报告了", "显示出",
                "measured", "reported", "returned", "shows", "showed",
                "indicates", "yielded", "detection result")
# What makes a clause *not* a claim: the act of measuring is what is negated
# ("未获得结果", "没有调用").  A negative *result* is still a claim —
# "noise 专家显示没有相机噪声" says a measurement was taken and came back
# clean, so a bare "没有" must not exempt the clause (it did: a session where
# noise never ran passed with that sentence).
NON_EXECUTION_MARKERS = (
    "未调用", "没有调用", "未执行", "尚未执行", "未做", "尚未做",
    "未获得", "没有获得", "未得到", "没有取得", "无法获得", "无法得到",
    "无法给出", "不能给出", "未能获得", "未产生", "未返回", "未产生结果",
    "尚未获得", "尚未", "跳过", "已跳过",
    "建议调用", "可以调用", "应该调用", "需要调用", "需要先调用",
    "若调用", "如果调用", "假设", "假定", "可能会得到", "将会",
)
# The same idea as a pattern: "没有再次测量" negates the *act*.  A bare "没有"
# cannot be a marker (a negative result is still a measurement), but
# "没有 + (再次) + 测量/调用/获得" is a statement about the act.
NON_EXECUTION_PATTERN = re.compile(
    r"(没有|尚未|未曾|不曾|未|无法|不能|无)\s*(再次|重新|重复)?\s*"
    # "无 PIM 返回" / "无 TruFor 测量": the expert name sits between the
    # negation and the act.  This is an absence statement, not a result claim.
    r"(?:[A-Za-z][A-Za-z0-9 _-]{0,24}\s*)?"
    r"(测量|调用|执行|得到|获得|取得|产生|返回|读取|给出|结果)")
# §14.163: a conditional / hypothetical sentence is a plan or counterfactual,
# not a claim that an expert already returned a result.  Example from §14.162:
# "若 pim 返回的证据与 trufor 一致" must not be flagged as fabricated.
CONDITIONAL_HYPOTHESIS = re.compile(
    r"(?:若|如果|假如|倘若|假设|假定|一旦|设若)[^。；;\n]{0,80}?"
    r"(?:返回|给出|显示|测得|得到|提供|输出|出现|存在|响应|证据|结果)")
# Additional absence / plan wording that only expresses "not measured yet".
NON_EXECUTION_EXTRA = (
    "尚未测量", "未测量", "尚未调用", "未调用", "尚未执行", "未执行",
    "当前没有", "当前无", "尚无", "还没有", "未有",
)
# A finding's severity: a defect triggers the one correction and can fail the
# session; a candidate is recorded for a person and never blocks on its own.
DEFECT = "defect"
CANDIDATE = "candidate"

SOURCE_WORDS: Dict[str, tuple] = {
    # 探针 is how the model actually names it in Chinese prose; leaving it out
    # meant eight of the audit's sentences were invisible to the check.
    "probe_dino_expert": ("probe", "探针", "鉴别器", "判别分数", "判别器", "检测器",
                          "探测器", "aigi"),
    # 阶段 4.4 起 NPR / UnivFD 就是默认工具箱里的工具，而这里曾经只有旧四家：
    # 模型写"NPR 的分数是 0.93"时，整句话对账本是**不可见**的——不查数字、不查方向、
    # 不查编造。名字按提示词给模型的写法收（display_name 里的那些词）。
    "npr_expert": ("npr", "邻域", "上采样", "upsampling", "neighboring pixel"),
    "univfd_expert": ("univfd", "univ-fd", "clip", "线性头"),
    # The acceptance batch named this expert "局部篡改检测器" / "局部篡改检测
    # 分数"; without those aliases the value belonged to no named expert and was
    # reported as misattributed (5 real false corrections in dual_20261107).
    "trufor_expert": (
        "trufor", "tru for", "trufor 专家", "trufor检测器",
        "局部定位", "定位专家", "局部篡改检测器", "局部篡改检测",
        "局部篡改检测分数", "局部编辑检测器", "局部编辑检测",
        "局部篡改", "局部编辑", "局部操纵", "局部操作",
    ),
    "pim_expert": ("pim", "pim 专家", "pim专家", "局部异常热图"),
    # 退役专家的**物证词**（压缩/噪声/频域）不算"点名专家"：RULES 6/8 明确
    # 让模型描述可见的块状、模糊与噪点，把"未发现压缩块"读成"引用 jpeg 专家"
    # 就会惩罚遵守提示词的行为（b2 实测发生）。工具原名与"××专家"仍算点名。
    "noise_expert": ("noise", "噪声专家", "噪声残留", "噪声检测"),
    "jpeg_expert": ("jpeg", "jpeg 专家", "jpeg专家", "压缩专家", "压缩检测", "压缩痕迹专家"),
    "frequency_expert_v2": ("freq", "frequency", "频域专家", "频谱专家", "频率专家"),
}

# What kind of quantity a clause claims the number to be.
#
# Only an explicit *calibrated* probability (or a P(Real)/P(Fake) class claim)
# is checked strictly against the likelihood fields.  A bare "概率" is how the
# model describes PROBE's own detection score, and that score is a probability
# in the detector's terms — flagging it would punish accurate narration.  What
# must not pass is a raw metric *presented as the calibrated value*.
STRICT_CUES = ("校准概率", "校准后概率", "似然")
LABELLED_STRICT_CUES = (("p(real)", "prob_real"), ("p（real）", "prob_real"),
                        ("p(fake)", "prob_fake"), ("p（fake）", "prob_fake"))
REAL_CUES = ("真实", "real", "真图")
FAKE_CUES = ("伪造", "fake", "生成图", "ai生成", "ai 生成")
LOOSE_PROBABILITY_CUES = ("概率", "可能性")
# A number introduced as a score is not being called a probability, whatever
# else the clause mentions.
METRIC_CUES = ("得分", "分数", "原始", "度量", "读数", "水平", "指标")
# Numbers the system itself put in the conversation (reference posterior,
# conflict score) are citable — but only as system numbers.
SYSTEM_CUES = ("系统", "策略", "参考后验", "后验", "冲突度")
# The model's own confidence is not an expert measurement.
SELF_CUES = ("置信度", "confidence", "把握")

# --- direction (what a measurement is used to infer) -----------------------
#
# The binding above checks *attribution*: right expert, right field, right
# value.  It cannot see the other failure the review found — quoting a real
# number and reading the opposite direction out of it ("PROBE 原始分数
# 0.3431，表明图像更可能真实").  That is a separate check with its own two
# verdicts, because the two cases differ in what they mean.
# Direction is read *clause by clause*, and only from a clause that draws an
# inference ("表明/说明/指向/支持/意味着"): listing a measurement is not an
# assertion about it.  A clause that negates the inference, hedges it, or
# mentions both directions is left alone — the check would rather miss a
# finding than invent one (22 flags on real traces were mostly this mistake
# before these rules: see the replay).
INFER_CONNECTIVES = ("表明", "说明", "指向", "支持", "意味着", "证实", "证明", "暗示",
                     "推断", "得出")
MENTION_REAL = ("真实", "自然", "real")
# Bare "生成" is not a generation claim ("由相机传感器生成的"), so the Fake
# vocabulary names the AI-generation phrasings instead.
MENTION_FAKE = ("伪造", "ai生成", "合成", "生成图像", "生成图", "生成痕迹",
                "人工生成", "fake")
NEGATED_ASSERTION = ("并不", "不直接", "不指向", "未指向", "不应", "不能", "难以",
                     "非真实", "不真实", "并非真实", "不是真实", "非伪造", "非AI", "非 AI",
                     "无法", "不足", "没有足够", "未提供", "不明确", "不确定",
                     "并没有", "尚不能", "很难", "未发现", "不足以",
                     "而不是", "并非", "不是", "没有", "无",
                     # 4.5：小批里真实出现过 "未被外部判别器识别为AI生成"——一个
                     # **否定**句被读成"断言 Fake"，于是和 Real 方向判成冲突。
                     # `未` 单独太宽（"未发现异常"已在上表），这里收具体形态。
                     "未被", "未能", "未识别", "未判定", "未构成", "不构成",
                     "不属于", "不表明", "不支持",
                     # §14.163: "未达到支持 Fake 的阈值"/"未支持 Fake" are
                     # negated inferences, not direction assertions.
                     "未支持", "未达到", "未表明", "未证实", "未证明",
                     "不证明", "无法证明")
# Detector names contain "AI 生成" without asserting a generation claim.
DETECTOR_PHRASE = re.compile(
    r"(?:ai\s*生成|aigi|agi)?\s*(?:探测器|检测器|鉴别器|判别器|鉴定器|分级器)")
# Carrying a citation into the next sentence only makes sense when that
# sentence is *about* it — "。这表明图像更可能真实。" — not when it opens a
# new topic ("然而，由于图像中存在一些视觉异常…这可能暗示了伪造").
ANAPHORIC_START = re.compile(
    r"^\s*[（(]?\s*(?:这|那|它|其|该|上述|此|据此|由此|因此|故而)(?!外|时)")
# A weak number may be reported and may lean; it may not be turned into a
# direction.  These markers are the allowed hedging (entry 4's policy).
HEDGES = ("接近随机", "接近于随机", "略偏", "略倾向于", "不足以", "不能单独",
          "无法单独", "轻微的", "有限的", "不确定性", "保留", "谨慎", "弱证据",
          "仅能", "只能说明", "不能确定", "无法确定", "不足以确定", "相当",
          "差距不大", "无明显差异")
# A calibrated direction is only decisive enough to contradict when it lies
# outside the band the calibration itself calls near chance (utils.weak_evidence
# uses the same numbers).  Inside it, a definite direction is an over-read and
# goes to a person, not to a correction.
NEAR_CHANCE_LOW = 0.4
NEAR_CHANCE_HIGH = 0.6

TOKEN_TEXT_FIELDS = ("reasoning", "interpretation_text", "phenomenon",
                     "counter_explanation", "evidence_name")
# Sub-metrics an expert names in its own prose ("blockiness=0.8779").  Quoting
# one *with its name* is quoting the expert; lifting the bare number is a role
# question for a person, because prose also carries calibration statistics and
# thresholds that are not measurements of this image.
NAMED_TEXT_VALUE = re.compile(r"([A-Za-z][A-Za-z _\-]{1,24}?)\s*[:=]\s*(\d+(?:\.\d+)?)")
# Structured fields whose values are probabilities, and the display tolerance
# each class of claim is allowed.  0.05 is *not* a general tolerance: a
# probability claim must be good to 0.005 unless it is written more precisely,
# so a fabricated "Fake=1" or "Real=0" cannot slip through.
PROBABILITY_TOLERANCE_CAP = 0.005
METRIC_TOLERANCE_CAP = 0.05


def _decimals(literal: str) -> int:
    return len(literal.split(".", 1)[1]) if "." in literal else 0


def _matches(claim: float, known: float, decimals: int, cap: float) -> bool:
    """A claim matches a correct rounding or reasonable decimal truncation.

    §14.163: displayed precision determines the tolerance.  A claim may be a
    correct rounding of the known value (half-ULP) OR a straightforward
    truncation to the displayed decimals (for >=2 decimals only, so a coarse
    ``0.9`` does not pass for ``0.9838`` or a fabricated certainty ``1.0``).
    Percentages are converted before comparison and gain two decimal digits.
    """
    tolerance = min(0.5 * 10 ** (-decimals), cap)
    if abs(claim - known) <= tolerance:
        return True
    if decimals >= 2:
        scale = 10 ** decimals
        truncated = math.trunc(known * scale) / scale
        trunc_tolerance = min(10 ** (-decimals), cap)
        if abs(claim - truncated) <= trunc_tolerance + 1e-12:
            return True
    return False


def _number_value(match, *, divide_percent: bool = True) -> Tuple[float, int]:
    """Parse one NUMBER match, including scientific notation and percent.

    Returns (value, decimals).  For "6.3e-05" the mantissa has one decimal and
    the exponent shifts it five places, so the rounding precision in the value
    domain is six decimals (not one).  For a percent claim the fraction-domain
    precision is two digits finer, as before.
    """
    mantissa = match.group("num")
    value = float(mantissa)
    decimals = _decimals(mantissa)
    exp_text = match.group("exp")
    if exp_text:
        exp = int(exp_text)
        value *= 10.0 ** exp
        decimals = max(0, decimals - exp)
    if divide_percent and match.group("pct"):
        value /= 100.0
        decimals += 2
    return value, decimals


def _numbers(text: str) -> List[float]:
    return [_number_value(match, divide_percent=False)[0]
            for match in NUMBER.finditer(text or "")]


def _strip_score_intervals(text: str) -> str:
    """Remove legal score intervals/bands before numeric claim checking."""
    def _replace_bracket(match):
        parts = re.findall(r"\d+(?:\.\d+)?", match.group(0))
        if len(parts) == 2:
            try:
                vals = [float(x) for x in parts]
            except ValueError:
                return match.group(0)
            if all(0.0 <= v <= 1.0 for v in vals):
                return " "
        return match.group(0)

    def _replace_range(match):
        try:
            vals = [float(match.group(1)), float(match.group(2))]
        except ValueError:
            return match.group(0)
        if all(0.0 <= v <= 1.0 for v in vals):
            return " "
        return match.group(0)

    out = SCORE_INTERVAL_BRACKET.sub(_replace_bracket, text or "")
    return SCORE_INTERVAL_RANGE.sub(_replace_range, out)


def _clean_sentence(sentence: str) -> str:
    cleaned = COORDINATE_BLOCK.sub(" ", sentence or "")
    cleaned = DIMENSION.sub(" ", CALL_TAG.sub(" ", cleaned))
    cleaned = _strip_score_intervals(cleaned)
    return ENUMERATOR.sub(lambda m: m.group("prefix"), cleaned)


# §14.163: "响应未达强候选标准（0.533418）" places the *measured value*
# after the compared standard.  A failure/comparison verb immediately before
# "标准/强候选/强档" means the parenthetical number is the measurement being
# compared, not a threshold declaration.  Explicit "阈值/门槛" citations stay
# thresholds.
_COMPARED_STANDARD_PREFIX = re.compile(
    r"(?:未达(?:到)?|未及|达不到|不足|低于|高于|超过|不符合|不满足|"
    r"达到|满足|符合|接近)\s*(?:该|其)?\s*$")
_RULE_THRESHOLD_WORD_BEFORE = re.compile(
    r"(?P<word>判定阈值|诊断阈值|阈值|门槛|标准|强档|强候选|规则要求|要求|"
    r"threshold|cutoff)(?:要求|标准|阈值|门槛)?\s*"
    r"(?:为|是|=|[:：])?\s*[（(]?\s*$", re.I)



def _is_compared_threshold_prefix(prefix: str) -> bool:
    text = prefix or ""
    if (_COMPARED_STANDARD_PREFIX.search(text)
            or _COMPARED_STANDARD_PREFIX_NEW.search(text)):
        return True
    return bool(re.search(
        r"(?:未达(?:到)?(?:高|强|较强|较高)?|未及|达不到|不足|低于|高于|超过|"
        r"不大于|不小于|大于|小于|不超过|不低于|不符合|不满足|达到|满足|符合|"
        r"接近|below|above|under|over|less\s+than|greater\s+than|"
        r"more\s+than|higher\s+than|lower\s+than|no\s+more\s+than|"
        r"no\s+less\s+than|did\s+not\s+reach|does\s+not\s+reach|"
        r"do\s+not\s+reach|not\s+reach(?:ed|es)?|failed\s+to\s+reach|"
        r"meet(?:s)?|reach(?:es)?|exceed(?:s)?)[^，,。；;\n]{0,12}$",
        text, re.I))


def _explicit_threshold_citation_before(before: str) -> bool:
    match = _RULE_THRESHOLD_WORD_BEFORE.search(before or "")
    if not match:
        return False
    prefix = (before or "")[:match.start()]
    if _is_compared_threshold_prefix(prefix):
        # "低于阈值 0.5" / "响应接近阈值（0.580）": comparison wording means
        # the following number is the compared measured value (or a legal
        # comparator bound handled by the scoped threshold classifier), not a
        # threshold declaration.
        return False
    word = match.group("word") or ""
    if re.search(r"阈值|门槛|threshold|cutoff", word, re.I):
        return True
    return True


def _compared_standard_cue(sub: str, match) -> bool:
    matched = match.group(0) or ""
    if re.search(r"阈值|门槛|threshold|cutoff", matched, re.I):
        return False
    prefix = (sub or "")[:match.start()]
    if _COMPARED_STANDARD_PREFIX.search(prefix):
        return True
    # Also cover "未达强候选标准" where "标准" itself is the second cue and
    # the comparator sits a few characters before it.
    return bool(re.search(
        r"(?:未达(?:到)?|未及|达不到|不足|低于|高于|超过|不符合|不满足|"
        r"达到|满足|符合|接近)[^，。；,;]{0,10}$", prefix))


# §14.166 AD-1: "响应未达 0.75 或可靠性未达 0.60" is a comparison against the
# strong-candidate rule thresholds, not a measurement claim.  Include the
# negated failure phrasings beside the plain greater/less comparators.
_COMPARATOR_BEFORE_RE = (
    r"(?:不低于|不超过|大于|小于|高于|低于|至少|至多|超过|"
    r"未达(?:到)?|未及|达不到|不足|不符合|不满足)\s*$")


def _rule_threshold_context_at(clause: str, match,
                               sentence_rule_context: bool = False) -> bool:
    """Whether a number is introduced as a rule threshold / comparator bound.

    §14.163: a plain comparison of a measured value ("响应均低于0.53",
    "可靠性均在0.787以上") is not a rule threshold declaration.  Chinese
    comparison words only trigger when the sentence/clause explicitly talks
    about rules/thresholds/strong candidates.  Symbolic comparators (>=, >,
    <, <=) directly next to a number are rule-style bounds (they still only
    flag when the value is not a legal delivered threshold).  A threshold
    word directly preceding the number ("诊断阈值（0.5）") is recognised as the
    delivered threshold field, not a score.
    """
    before = clause[max(0, match.start() - 32):match.start()]
    after = clause[match.end():match.end() + 16]
    # Chinese comparison words ("低于/高于/以上...") are treated as rule
    # thresholds only when THIS clause talks about rules/thresholds.  Using
    # sentence-wide rule words made a measurement comparison in a sibling
    # clause ("同区可靠性均低于 0.3") look like a threshold declaration when
    # the same sentence also quoted a legal strong-candidate rule.
    clause_rule = bool(RULE_THRESHOLD_CONTEXT.search(clause))
    # Explicit "阈值（0.5）" / "阈值 0.5" / "阈值=0.5" directly before number.
    # "未达强候选标准（0.533418）" is a compared measurement, not a threshold.
    if _explicit_threshold_citation_before(before):
        return True
    # Explicit rule word assignment immediately before number.
    if re.search(
            r"(?:阈值|门槛|标准|强档|强候选|规则|要求)(?:要求|标准|阈值|门槛)?"
            r"\s*(?:为|是|=|[:：])\s*$", before):
        return True
    # Symbolic comparison directly adjacent to a number is a rule-style bound.
    if re.search(r"(?:≥|>=|＞=|>|≤|<=|＜=|＜|<)\s*$", before):
        return True
    # Chinese comparator / suffix requires explicit rule context in sentence.
    if clause_rule:
        if re.search(_COMPARATOR_BEFORE_RE, before):
            return True
        if RULE_COMPARATOR_AFTER.search(after):
            return True
        if re.search(r"(?:≥|>=|＞=|>|≤|<=|＜=|＜|<)\s*$", before):
            return True
    return False


def _allowed_rule_thresholds(clause: str) -> List[float]:
    allowed = {_LOCAL_DIAGNOSTIC_THRESHOLD}
    if PROBE_CONTEXT.search(clause):
        allowed.update(PROBE_THRESHOLD_EDGES)
    if LOCAL_CONTEXT.search(clause) or not PROBE_CONTEXT.search(clause):
        allowed.update(_local_rule_thresholds())
    return sorted(allowed)


def _matches_rule_threshold(value: float, allowed: Sequence[float]) -> bool:
    return any(abs(value - float(edge)) <= 1e-6 for edge in allowed)


def _number_is_rule_threshold(clause: str, match,
                              sentence_rule_context: bool = False) -> bool:
    return _rule_threshold_context_at(
        clause, match, sentence_rule_context=sentence_rule_context) and bool(
        re.search(r"(?:≥|>=|＞=|>|≤|<=|＜=|＜|<|不低于|不超过|高于|低于|超过|"
                  r"未达(?:到)?|未及|达不到|不足|不符合|不满足|"
                  r"阈值|门槛|标准|强档|强候选|以上|以下)", clause))


def _is_legal_threshold_comparison(clause: str, match,
                                   sentence_rule_context: bool) -> bool:
    """A measured-value comparison against a legal delivered rule threshold.

    Example: "响应均低于 0.75，同区可靠性均低于 0.6 … 未达到强候选标准".
    0.75/0.6 are legal strong-candidate thresholds quoted in a comparison;
    they are neither invented rule thresholds nor fabricated measurements.
    A non-legal bound such as "低于 0.53" is handled as an approximate
    measurement comparison by the normal number check.
    """
    # §14.166 AD-1: a sentence may state a threshold comparison without
    # repeating the words "strong candidate"/"threshold" in that same sentence
    # ("另有两个响应高于 0.75 的候选").  A clause that explicitly mentions
    # 候选/阈值/门槛/标准/规则 supplies the rule context in its own right;
    # invented/non-legal bounds still fall through to the measurement check.
    rule_context = bool(sentence_rule_context) or bool(re.search(
        r"(?:候选|阈值|门槛|标准|强档|强候选|规则|threshold|cutoff)", clause, re.I))
    if not rule_context:
        return False
    before = clause[max(0, match.start() - 16):match.start()]
    after = clause[match.end():match.end() + 12]
    comparison = bool(
        re.search(_COMPARATOR_BEFORE_RE, before)
        or RULE_COMPARATOR_AFTER.search(after))
    if not comparison:
        return False
    value, _ = _number_value(match, divide_percent=True)
    return _matches_rule_threshold(value, _allowed_rule_thresholds(clause))


# ---------------------------------------------------------------------------
# §14.178 scoped rule-threshold semantics
#
# A number in a strong-candidate threshold comparison is a rule citation, not
# a measurement of this image; a number written as a measured value remains a
# measurement even when it happens to equal a rule threshold.  Thresholds are
# expert/metric specific and come from candidate_policy's single rule
# definition (lazy import to avoid the state_machine package import cycle).
# ---------------------------------------------------------------------------
_TRUFOR_SCOPE_RE = re.compile(r"(?i)(?<![a-z0-9_])tru\s*for(?![a-z0-9_])")
_PIM_SCOPE_RE = re.compile(r"(?i)(?<![a-z0-9_])pim(?![a-z0-9_])")
_RELIABILITY_METRIC_RE = re.compile(
    r"(同区可靠性|同区可靠|可靠性|reliability|confidence(?!\s*map))", re.I)
_RESPONSE_METRIC_RE = re.compile(
    r"(区域平均响应|平均响应|区域响应|自有区域响应|异常响应|响应强度|响应值|"
    r"响应|mean_response|mean response|average response|region response|"
    r"response)", re.I)
_STRONG_RULE_CONTEXT_RE = re.compile(
    r"(强候选|强档|强支持|强证据|strong[- ]candidate|strong candidate|strong_candidate)",
    re.I)
_RULE_THRESHOLD_SCOPE_RE = re.compile(
    r"(强档|强候选|阈值|门槛|标准|规则|条件|要求|判定|候选|"
    r"未达(?:到)?(?:高|强|较强|较高)|"
    r"strong[- ]candidate|candidate|threshold|cutoff|standard|requirement|"
    r"criteria|rule)", re.I)
_THRESHOLD_PHRASE_BEFORE_RE = re.compile(
    r"(?:强候选(?:阈值|标准|要求)?|强档(?:阈值|标准|要求)?|判定阈值|诊断阈值|"
    r"弱信号(?:阈值)?|强信号(?:阈值)?|阈值|门槛|标准|规则要求|要求|"
    r"strong[- ]candidate\s+(?:threshold|standard|requirement|criteria)|"
    r"candidate\s+(?:threshold|standard|requirement|criteria)|"
    r"strong\s+(?:threshold|standard|requirement)|"
    r"threshold|cutoff|standard|requirement|criteria)"
    r"(?:\s*(?:要求|标准|阈值|门槛))?"
    r"(?:\s*(?:is|are|was|were|of|for|to|at|为|是|[:：=]))*\s*[（(]?\s*$",
    re.I)
_COMPARED_STANDARD_PREFIX_NEW = re.compile(
    r"(?:未达(?:到)?(?:高|强|较强|较高)?|未及|达不到|不足|低于|高于|超过|不大于|不小于|"
    r"大于|小于|不超过|不低于|至少|至多|不符合|不满足|"
    r"达到|满足|符合|接近|did\s+not\s+reach|does\s+not\s+reach|"
    r"do\s+not\s+reach|not\s+reach(?:ed|es)?|failed\s+to\s+reach|"
    r"below|above|under|over|less\s+than|greater\s+than|more\s+than|"
    r"higher\s+than|lower\s+than|no\s+more\s+than|no\s+less\s+than|"
    r"meet(?:s)?|reach(?:es)?|exceed(?:s)?)(?:\s*(?:该|其|the|a|an))?\s*$", re.I)
_SYMBOLIC_COMPARATOR_BEFORE = re.compile(
    r"(?:≥|>=|＞=|>|≤|<=|＜=|＜|<)\s*[（(]?\s*$")
_COMPARATOR_NEAR_BEFORE = re.compile(
    r"(?:不低于|不超过|大于|小于|高于|低于|至少|至多|超过|"
    r"未达(?:到)?(?:高|强|较强|较高)?|未及|"
    r"达不到|不足|不符合|不满足|达到|满足|符合|接近|"
    r"at\s+least|at\s+most|less\s+than|greater\s+than|below|above|under|"
    r"over|did\s+not\s+reach|does\s+not\s+reach|do\s+not\s+reach|"
    r"not\s+reach(?:ed|es)?|failed\s+to\s+reach|reach(?:es)?|meet(?:s)?|exceed(?:s)?)"
    r"(?:\s*(?:该|其|the|a|an))?\s*[（(]?\s*$", re.I)
_COMPARATOR_NEAR_AFTER = re.compile(
    r"^\s*[）)]?\s*(?:或以上|及以上|以上|或以下|及以下|以下|即强|即可|才|"
    r"便可|可视为|视为|or\s+(?:more|higher|above|greater)|and\s+above|"
    r"to\s+be\s+(?:a\s+)?strong(?:\s+candidate)?)", re.I)
# §14.179: a threshold phrase directly *after* a number ("0.90 的强候选标准",
# "0.90 is the strong-candidate threshold") is a rule citation too.  Unlike
# "0.90，符合强候选标准" (comma separates an actual measurement from a later
# rule explanation), this postfix form binds the number itself to the rule.
_THRESHOLD_PHRASE_AFTER_RE = re.compile(
    r"^\s*(?:(?:的|为|是|作为|即|is|are|was|were|the|a|an|of|=|:|：)\s*)*"
    r"(?:强候选(?:阈值|标准|要求)?|强档(?:阈值|标准|要求)?|判定阈值|诊断阈值|"
    r"弱信号(?:阈值)?|强信号(?:阈值)?|阈值|门槛|标准|规则要求|要求|"
    r"strong[- ]candidate\s+(?:threshold|standard|requirement|criteria)|"
    r"candidate\s+(?:threshold|standard|requirement|criteria)|"
    r"strong\s+(?:threshold|standard|requirement)|"
    r"threshold|cutoff|standard|requirement|criteria)", re.I)
# §14.179: an explicit actual-measurement declaration outranks a rule
# explanation that appears later in the same sentence.  These patterns are
# intentionally narrower than "响应"/"可靠性": a rule sentence may mention a
# metric without claiming that this image/candidate measured a value.
_EXPLICIT_MEASUREMENT_RE = re.compile(
    r"(实测|测得|实际测量|实际检测|测出|测量得到|检测得到|"
    r"actual(?:ly)?\s+measured|as\s+measured|measured\s+(?:value|response|"
    r"reliability|mean|score)|observed\s+(?:value|response|reliability|mean|score))",
    re.I)
_CURRENT_REGION_RE = re.compile(
    r"(该区域|当前区域|此区域|本区域|这一区域|这个区域|该候选区域|"
    r"当前候选区域|current\s+region|this\s+region|the\s+region|"
    r"in\s+this\s+region)", re.I)
# A modal/rule-definition cue turns "response must reach 0.90" or
# "响应需达到 0.90 才属于强候选" into a rule statement, not a measurement.
_RULE_MODAL_NEAR_NUMBER_RE = re.compile(
    r"(?:需(?:要)?|必须|应当|应该|(?<![响反])应(?:当|该)?(?:达到|满足)?|"
    r"要求(?:达到|满足)?|must|should|need(?:s)?\s+to|required\s+to)"
    r"\s*(?:达到|满足|超过|不低于|至少|be|reach|meet|exceed|at\s+least)?\s*$",
    re.I)
_RULE_TARGET_AFTER_NUMBER_RE = re.compile(
    r"^\s*[）)]?\s*(?:才属于|才可|才能|即可|即为|即属于|即强|方可|"
    r"可视为|视为|判定为|判为|认定为|才算|"
    r"to\s+be\s+(?:a\s+)?strong(?:\s+candidate)?|"
    r"qualif(?:y|ies)\s+as\s+(?:a\s+)?strong)", re.I)
_RULE_DEFINITION_SENTENCE_RE = re.compile(
    r"(?:需(?:要)?\s*(?:达到|满足)|必须\s*(?:达到|满足)?|应当\s*(?:达到|满足)?|"
    r"应该\s*(?:达到|满足)?|才属于|才可|才能|即可|即为强候选|即属于|即强候选|"
    r"方可|可视为|视为强候选|判定为强候选|认定为强候选|标准为|阈值为|"
    r"\bmust\b|\bshould\b|\bneed(?:s)?\s+to\b|\brequired\s+to\b|"
    r"to\s+be\s+(?:a\s+)?strong(?:\s+candidate)?|"
    r"qualif(?:y|ies)\s+as\s+(?:a\s+)?strong|"
    r"(?:threshold|standard)\s+(?:is|of)\b)", re.I)
_METRIC_ASSERTION_BEFORE_RE = re.compile(
    r"(?:平均响应|区域平均响应|区域响应|响应|同区可靠性|可靠性|分数|得分|"
    r"mean_response|mean\s+response|average\s+response|region\s+response|"
    r"response|reliability|score|result|reading)"
    r"\s*(?:约为|约|为|是|达到|达|等于|测量为|测得为|实测为|"
    r"=|:|：|is|are|was|were|equals?|equaled|reaches?|reached|"
    r"measures?|measured|at)\s*(?:about\s+|approximately\s+|约|≈\s*)?$",
    re.I)
_CANDIDATE_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9])c(\d+)(?![A-Za-z0-9])", re.I)


def _measurement_declaration_context(clause: str, sentence: str,
                                     match) -> bool:
    """Whether this number declares an actual measurement in this clause.

    §14.179: a rule explanation in a *later* comma clause must not exempt an
    earlier/current actual measurement from evidence checking.  Candidate IDs,
    current-region wording, explicit 实测/测得/measured wording and metric
    value assertions are measurement context; a rule modal/target attached to
    the number (or a sentence-level rule definition) keeps it a rule citation.
    """
    before = clause[:match.start()]
    after = clause[match.end():]
    # Modal/rule target directly around this number wins even if the clause
    # also mentions a candidate/region ("…需达到0.90才属于强候选", or a
    # parenthetical rule comparison "未达到强候选标准（响应<0.75").
    if (_RULE_MODAL_NEAR_NUMBER_RE.search(before)
            or _RULE_TARGET_AFTER_NUMBER_RE.search(after)
            or (bool(_RULE_THRESHOLD_SCOPE_RE.search(before))
                and bool(_SYMBOLIC_COMPARATOR_BEFORE.search(before)))):
        return False
    explicit = bool(_EXPLICIT_MEASUREMENT_RE.search(clause))
    if explicit:
        return True
    # Do not let a sentence-level rule definition ("…，才属于强候选" /
    # "…must reach…to be a strong candidate") be overridden by a bare region
    # or candidate mention.
    if _RULE_DEFINITION_SENTENCE_RE.search(sentence or ""):
        return False
    if _CURRENT_REGION_RE.search(clause):
        return True
    # Candidate ID bound to this number.  A rule phrase between the candidate
    # id and the number (e.g. "（c1、c2、c3）均未达到强候选标准（响应未达
    # 0.75）") belongs to a comparison against the rule, not a measurement.
    # Also require a single candidate id (or explicit measurement/region cues
    # above): a candidate-list summary with a symbolic level bound
    # ("三个候选…明显水平（mean_response ≥ 0.75）") is a rule/level comparison.
    cand_ids = {m.group(1).lower()
                for m in _CANDIDATE_TOKEN_RE.finditer(clause)}
    cand_hits = list(_CANDIDATE_TOKEN_RE.finditer(before))
    if cand_hits and len(cand_ids) == 1:
        last = cand_hits[-1]
        between = before[last.end():]
        if (not _RULE_THRESHOLD_SCOPE_RE.search(between)
                and not re.search(
                    r"(未达(?:到)?|未及|达不到|不足|低于|高于|超过|大于|小于|"
                    r"≥|≤|>=|<=|>|<)\s*$",
                    between)
                and bool(re.search(
                    r"(响应|可靠性|分数|得分|均值|平均|实测|测得|实际|为|是|"
                    r"达到|到达|reached|reaches|is|was|equals?|mean|response|"
                    r"reliability|score)", between, re.I))):
            return True
    if _METRIC_ASSERTION_BEFORE_RE.search(before):
        return True
    return False


def _threshold_expert_scope(clause: str, match, sentence: str = "") -> Optional[str]:
    def _nearest(text: str) -> Optional[str]:
        best = None
        for name, pattern in (("trufor", _TRUFOR_SCOPE_RE),
                              ("pim", _PIM_SCOPE_RE)):
            for hit in pattern.finditer(text):
                if best is None or hit.end() > best[0]:
                    best = (hit.end(), name)
        return best[1] if best else None

    clause_found = {name for name, pattern in (
        ("trufor", _TRUFOR_SCOPE_RE), ("pim", _PIM_SCOPE_RE))
        if pattern.search(clause)}
    if len(clause_found) > 1:
        # A combined statement about both experts (e.g. "trufor 和 pim 的响应
        # ...") does not establish one expert's threshold.
        return None
    expert = _nearest(clause[:match.start()])
    if expert:
        return expert
    found = clause_found
    if len(found) == 1:
        return next(iter(found))
    if sentence:
        sentence_found = {name for name, pattern in (
            ("trufor", _TRUFOR_SCOPE_RE), ("pim", _PIM_SCOPE_RE))
            if pattern.search(sentence)}
        if len(sentence_found) > 1:
            return None
        pos = sentence.find(clause)
        if pos >= 0:
            expert = _nearest(sentence[:pos + match.start()])
            if expert:
                return expert
        if len(sentence_found) == 1:
            return next(iter(sentence_found))
    return None


def _threshold_metric_scope(clause: str, match, sentence: str = "") -> Optional[str]:
    def _nearest(text: str) -> Optional[str]:
        best = None
        for name, pattern in (("reliability", _RELIABILITY_METRIC_RE),
                              ("response", _RESPONSE_METRIC_RE)):
            for hit in pattern.finditer(text):
                if best is None or hit.end() > best[0]:
                    best = (hit.end(), name)
        return best[1] if best else None

    suffix = clause[match.end():match.end() + 24].lstrip(" ）)的")
    for name, pattern in (("reliability", _RELIABILITY_METRIC_RE),
                          ("response", _RESPONSE_METRIC_RE)):
        if pattern.match(suffix):
            return name
    metric = _nearest(clause[:match.start()])
    if metric:
        return metric
    return None


def _allowed_rule_thresholds_scoped(clause: str, match,
                                    sentence: str = "") -> List[float]:
    cfg = _strong_rule_thresholds()
    expert = _threshold_expert_scope(clause, match, sentence)
    metric = _threshold_metric_scope(clause, match, sentence)
    strong = bool(_STRONG_RULE_CONTEXT_RE.search(clause)
                  or _STRONG_RULE_CONTEXT_RE.search(sentence or ""))
    probe_context = bool(PROBE_CONTEXT.search(clause)
                         or PROBE_CONTEXT.search(sentence or ""))
    if expert == "pim":
        if metric == "reliability":
            allowed = set()
        elif metric == "response":
            allowed = {cfg["pim_response"]}
        elif strong:
            allowed = {cfg["pim_response"]}
        else:
            allowed = {_LOCAL_DIAGNOSTIC_THRESHOLD, cfg["pim_response"]}
    elif expert == "trufor":
        if metric == "reliability":
            allowed = {cfg["trufor_reliability"]}
        elif metric == "response":
            allowed = {cfg["trufor_response"]}
        elif strong:
            allowed = {cfg["trufor_response"], cfg["trufor_reliability"]}
        else:
            allowed = {_LOCAL_DIAGNOSTIC_THRESHOLD,
                       cfg["trufor_response"], cfg["trufor_reliability"]}
    else:
        if metric == "reliability":
            allowed = {cfg["trufor_reliability"]}
        elif metric == "response":
            allowed = {cfg["trufor_response"], cfg["pim_response"]}
        elif strong:
            allowed = {cfg["trufor_response"], cfg["trufor_reliability"],
                       cfg["pim_response"]}
        else:
            allowed = set(_local_rule_thresholds())
    clause_strong = bool(_STRONG_RULE_CONTEXT_RE.search(clause))
    if (not clause_strong and re.search(
            r"(阈值|门槛|标准|规则|要求|判定|诊断|threshold|cutoff|standard|"
            r"requirement|criteria|discriminant|decision)", clause, re.I)):
        allowed.add(_LOCAL_DIAGNOSTIC_THRESHOLD)
    if probe_context and expert in (None, "trufor") and metric is None:
        # TruFor image-level score uses the same five-band edges as PROBE
        # reading; legal band boundaries must not be re-read as candidate
        # area/response fields (F17-05).
        allowed.update({_LOCAL_DIAGNOSTIC_THRESHOLD, *PROBE_THRESHOLD_EDGES})
    if (strong and expert is None
            and re.search(r"\d(?:[.,]\d+)?\s*[+＋]\s*\d", clause)):
        # Compound strong-candidate summary "未达强候选标准（0.75+0.60）"
        # cites both TruFor response and reliability thresholds together.
        allowed.update({cfg["trufor_response"], cfg["trufor_reliability"],
                        cfg["pim_response"]})
    return sorted(allowed)


_RANGE_METRIC_RE = re.compile(
    r"(?:区域平均响应|平均响应|区域响应|自有区域响应|异常响应|响应强度|响应值|"
    r"同区可靠性|可靠性|图级[^，,。；;]{0,8}?分数|局部异常分数|检测分数|"
    r"异常分数|分数|得分|面积占比|面积百分比|面积分数|面积|占比|"
    r"覆盖区域|覆盖面积|覆盖范围|"
    r"reliability|response|mean_response|score|area)", re.I)
# A negated satisfaction/range phrase ("均未达到高可靠性（≥0.60）",
# "分数未达到强支持（如 >0.8）") asserts the opposite side of the comparator;
# it is not an affirmative range claim.
_NEGATED_COMPARISON_BEFORE_RE = re.compile(
    r"(?:未(?:能)?(?:达到|达|及|满足|符合|进入|高于|超过|低于|小于)|"
    r"尚未(?:达到|达|满足|符合|高于|超过|低于|小于)|"
    r"没有(?:达到|达|满足|符合)|没(?:达到|达|满足|符合)|"
    r"无法(?:达到|达|满足|符合)|达不到|不符合|不满足)"
    r"[^，,。；;\n]{0,24}$", re.I)
def _is_descriptive_range_clause(clause: str, match, high_cmp: bool,
                                 low_cmp: bool) -> bool:
    """Distinguish an actual measured range from a rule-threshold declaration.

    §14.199.5: “可靠性高（>0.9）”“三个候选可靠性均 >0.9”“图级分数高（>0.8）”
    describe the delivered measurement fields and are checked by
    ``_descriptive_comparison_findings``.  A clause that states a rule/modal/
    standard/threshold requirement (e.g. “系统规定可靠性必须 >0.9 才是强候选”)
    stays a rule citation, and symbolic bounds without a measurement context
    (e.g. “PIM 响应≥0.75”) keep their historical rule semantics.
    """
    if not (high_cmp or low_cmp):
        return False
    before = clause[:match.start()]
    after = clause[match.end():]
    if (_SYSTEM_RULE_CONSEQUENCE_RE.search(clause)
            or _RULE_MODAL_NEAR_NUMBER_RE.search(before)
            or _RULE_TARGET_AFTER_NUMBER_RE.search(after)
            or _RULE_DEFINITION_SENTENCE_RE.search(clause)):
        return False
    if re.search(
            r"(?:阈值|门槛|标准|规则|要求|需要|需|必须|应当|应该|"
            r"强候选|强档|规定|设定|"
            r"strong[- ]candidate|threshold|cutoff|standard|requirement|criteria)",
            clause, re.I):
        return False
    if _CANDIDATE_TOKEN_RE.search(clause):
        return True
    if re.search(r"候选(?:区域|项|们|均|都|的|中|里|集合|列表)", clause):
        return True
    # A metric with a high/low/medium qualitative descriptor immediately
    # before the comparator: "可靠性高（>0.9）", "响应强度高（>0.8）",
    # "图级异常分数较高（>0.9）".
    if re.search(
            _RANGE_METRIC_RE.pattern
            + r"[^，,。；;]{0,20}?(?:高|低|偏高|偏低|较高|较低|很强|较弱|"
              r"强|弱|大|小|中等|明显|很高|很低)[^，,。；;]{0,10}?$",
            before, re.I):
        return True
    return False


def _rule_threshold_reference(clause: str, sentence: str, match) -> Optional[dict]:
    """Classify one numeric match as a rule-threshold citation if applicable.

    Returns None when the number is not a rule reference (and must therefore be
    checked as a measured value), or a dict with legal/allowed/expert/metric.
    Non-legal values in an explicit declaration or in a comparison against a
    known rule threshold are returned as legal=False so the sentence-level
    check can report ``unsupported_rule_threshold``; unknown bounds such as
    "响应未达强候选标准（0.999）" remain measurements (None) for the normal
    fabricated-value check, preserving §14.163/AD-1 behavior.
    """
    before = clause[:match.start()]
    after = clause[match.end():]
    explicit, compared_prefix = _threshold_word_before(before)
    # A list of rule thresholds after a single label ("可用规则阈值：0.2, 0.4,
    # 0.5, 0.6, 0.75, 0.8, 0.9") cites rules for every listed number.  Do not
    # feed such a list back as fabricated measurement values (F17-01).
    rule_list_context = bool(_RULE_THRESHOLD_LIST_RE.search(before))
    postfix_threshold = bool(_THRESHOLD_PHRASE_AFTER_RE.search(after))
    symbolic = bool(_SYMBOLIC_COMPARATOR_BEFORE.search(before))
    comparator_before = bool(_COMPARATOR_NEAR_BEFORE.search(before))
    comparator_after = bool(_COMPARATOR_NEAR_AFTER.search(after))
    high_cmp = bool(_DESCRIPTIVE_HIGH_RE.search(before)) or bool(
        re.match(r"^\s*[）)]?\s*(?:以上|及以上|or\s+more|and\s+above)", after, re.I))
    low_cmp = bool(_DESCRIPTIVE_LOW_RE.search(before)) or bool(
        re.match(r"^\s*[）)]?\s*(?:以下|及以下|or\s+less|and\s+below)", after, re.I))
    has_comparator = bool(high_cmp or low_cmp or symbolic
                          or comparator_before or comparator_after)
    strong_context = bool(_STRONG_RULE_CONTEXT_RE.search(clause)
                          or _STRONG_RULE_CONTEXT_RE.search(sentence or ""))
    rule_context = bool(_RULE_THRESHOLD_SCOPE_RE.search(clause)
                        or _RULE_THRESHOLD_SCOPE_RE.search(sentence or ""))
    explicit_rule = bool(
        _EXPLICIT_RULE_THRESHOLD_RE.search(clause)
        or _SYSTEM_RULE_CONSEQUENCE_RE.search(clause)
        or _SYSTEM_RULE_CONSEQUENCE_RE.search(sentence or "")
        or re.search(r"(?:根据|按照|按|依据)[^。；;]{0,12}规则", sentence or ""))
    value, _ = _number_value(match, divide_percent=True)
    known_local = _local_rule_thresholds()
    # Only the current clause establishes the metric/expert scope for a
    # numeric comparison; a probe mention in an earlier clause of the same
    # sentence must not turn a reliability bound (<0.2) into a PROBE band edge.
    probe_context = bool(PROBE_CONTEXT.search(clause))
    known_compared = set(known_local)
    if probe_context:
        known_compared.update(PROBE_THRESHOLD_EDGES)
    if rule_list_context:
        # Only global legal thresholds can be a rule-list citation; invented
        # values after the label are still rejected as unsupported rules.
        all_known = set(known_local) | set(PROBE_THRESHOLD_EDGES)
        if value in all_known:
            return {"legal": True, "allowed": sorted(all_known), "expert": None,
                    "metric": None, "strong_context": strong_context,
                    "rule_list": True}
        explicit = True
    if explicit:
        intent = (value in known_compared) if compared_prefix else True
        strict_scope = True
    elif postfix_threshold:
        # "0.90 的强候选标准" / "0.90 is the strong-candidate threshold"
        # binds this number to the rule; enforce expert/metric scope.
        intent = True
        strict_scope = True
    elif _measurement_declaration_context(clause, sentence or clause, match):
        # §14.179: actual-measurement declarations are checked against the
        # delivered evidence; a later threshold/rule explanation cannot exempt
        # the measured value just because its digits equal a legal threshold.
        return None
    elif (not explicit_rule
          and _is_descriptive_range_clause(clause, match, high_cmp, low_cmp)):
        # §14.199.5: measured reliability/response/score/area range wording
        # (e.g. “可靠性高（>0.9）”, “三个候选可靠性均 >0.9”).  Sentence-level
        # mentions of “强候选区域” in another clause must not turn this into a
        # rule-threshold citation; `_descriptive_comparison_findings` checks
        # the actual delivered fields/candidates and reports the offending
        # candidates and values.
        return {"legal": True, "descriptive": True,
                "high": high_cmp, "low": low_cmp,
                "allowed": [], "expert": None, "metric": None,
                "strong_context": bool(_STRONG_RULE_CONTEXT_RE.search(clause))}
    elif (has_comparator and not explicit_rule and not strong_context
          and (value not in known_compared
               or bool(_CANDIDATE_TOKEN_RE.search(clause)))):
        # A plain measurement range/inequality ("mean_response > 0.77",
        # "<0.2", "c1/c2 响应>0.9") describes actual measurements unless the
        # clause states a rule/threshold/level.  It is validated by the
        # Ledger's inequality checker, not as an invented rule threshold.
        # Values that equal a delivered rule threshold in a non-measurement
        # rule-comparison clause keep the historical threshold semantics.
        return {"legal": True, "descriptive": True,
                "high": high_cmp, "low": low_cmp,
                "allowed": [], "expert": None, "metric": None,
                "strong_context": strong_context}
    elif (explicit_rule and not has_comparator and value in known_compared
          and not re.search(r"(?:实测|测得|测量为|测得为|实测为|measured|as measured)",
                            clause, re.I)):
        # Rule-definition sentence without an explicit comparator, e.g.
        # "系统将 0.75 作为 TruFor 区域强响应阈值": a legal rule threshold
        # citation, not a fabricated measurement.
        allowed = _allowed_rule_thresholds_scoped(clause, match, sentence)
        if _matches_rule_threshold(value, allowed):
            return {"legal": True, "allowed": allowed,
                    "expert": _threshold_expert_scope(clause, match, sentence),
                    "metric": _threshold_metric_scope(clause, match, sentence),
                    "strong_context": strong_context,
                    "rule_definition": True}
        intent = True
        strict_scope = True
    elif explicit_rule and has_comparator:
        # A comparison explicitly tied to a system rule/consequence ("只要…
        # 超过 0.77，系统就必须判 Tampered", "未达到强候选标准（响应<0.75）")
        # is a rule-threshold check; invented values are rejected.
        intent = True
        strict_scope = True
    elif symbolic:
        # A symbolic bound is a rule threshold when it equals a known delivered
        # threshold or the sentence talks about rules/thresholds; otherwise it
        # is a measured comparison such as "可靠性≤0.18".
        intent = (value in known_compared) or rule_context
        strict_scope = True
    elif rule_context and (comparator_before or comparator_after):
        intent = value in known_compared
        strict_scope = False
    else:
        intent = False
        strict_scope = False
    if not intent:
        return None
    allowed = _allowed_rule_thresholds_scoped(clause, match, sentence)
    legal = _matches_rule_threshold(value, allowed)
    if not legal and not strict_scope and value in known_compared:
        # AD-1 legacy: comparison-like wording with a legal delivered rule
        # threshold remains a threshold comparison when scope is ambiguous;
        # expert/metric-specific rejection is enforced for explicit threshold
        # citations/declarations and symbolic rule bounds.
        legal = True
        allowed = sorted(known_compared)
    return {
        "legal": legal,
        "allowed": allowed,
        "expert": _threshold_expert_scope(clause, match, sentence),
        "metric": _threshold_metric_scope(clause, match, sentence),
        "strong_context": strong_context,
    }


def _threshold_word_before(before: str) -> Tuple[bool, bool]:
    m = _THRESHOLD_PHRASE_BEFORE_RE.search(before or "")
    if not m:
        return False, False
    prefix = (before or "")[:m.start()]
    return True, _is_compared_threshold_prefix(prefix)


@dataclass
class ExpertRecord:
    """One executed measurement: which expert, which token, which fields."""

    source: str
    evidence_id: str = ""
    # Model-facing call ID (capability interface).  `source` is the actual
    # expert and remains the ledger's binding key.
    tool: str = ""
    fields: Dict[str, float] = field(default_factory=dict)
    # 模型当时**真的能看到**的字段（阶段 4.3）。引用了此表以外的字段值，
    # 就是把没给它看过的东西说成测量——数值可能千真万确，引用仍不成立。
    delivered: Dict[str, float] = field(default_factory=dict)
    text_values: List[float] = field(default_factory=list)
    # What this measurement supports, and on what basis.  `support_label` when
    # there is no calibration: the direction is then the expert's own label,
    # polarity-corrected, and much weaker ground for a conflict claim.
    direction: Optional[str] = None          # "Fake" / "Real" / None
    direction_gap: Optional[float] = None    # |P(Fake) - P(Real)| when calibrated
    direction_basis: str = ""
    named_text_fields: Dict[str, float] = field(default_factory=dict)
    # §14.191: provenance owner for candidate/source-specific fields.
    # Missing key = shared/global field; "__multiple__" = aggregate of several
    # experts and therefore not attributable to one expert's own measurement.
    field_owners: Dict[str, str] = field(default_factory=dict)

    def probability_fields(self) -> Dict[str, float]:
        return {name: value for name, value in self.fields.items()
                if name.startswith("calibrated_likelihood.")}

    def metric_fields(self) -> Dict[str, float]:
        return {name: value for name, value in self.fields.items()
                if not name.startswith("calibrated_likelihood.")}


def _registry_field(source: str) -> str:
    """登记表说这个专家的哪一个字段是"那个数"（未登记则退回 raw_metric）。"""
    try:
        from utils.score_semantics import entry

        return entry(source)["raw_score"]["field"]
    except Exception:
        return "raw_metric"


def is_slim_pack(token: dict) -> bool:
    """这条记录是不是**给模型看的**精简包（阶段 4.3）：字段名不同，数值在 score 里。"""
    return (isinstance(token, dict) and isinstance(token.get("expert"), str)
            and "source" not in token
            and ("score" in token or "reading" in token or "status" in token))


def ledger_view(token: dict) -> dict:
    """
    一条**投递记录** → 账本看的形状。

    运行时喂进来的是证据链上的完整 token（`source`/`raw_metric`/…），转换器的
    `audit_dialogue` 喂的却是 trace 里**当时真正投递的那段 JSON**——阶段 4.3 起
    那是一份精简包，用的是给模型看的字段名（`expert`/`scope`/`score.value`），而且
    没有 `support`/`calibrated_likelihood` 可读方向。账本只认完整 token 的话，
    精简会话里的每一条记录都会在 `source` 上落空、整条被跳过；于是同一句完全正确的
    引用（"PROBE 的分数 0.93 指向 AI 生成"）被判成 `fabricated_expert_result`
    ——实测如此，新主线的每一个样本都会倒在审核这一关。

    所以这里把精简包翻成内部形状：`expert`→`source`，`score.value`→登记表指定的那个
    字段（不是写死的 raw_metric），方向取自**登记表逐值规则**（比 support 标签硬）。
    失败包的形状同样要认：它没有 score，于是 `delivered` 为空——"跑过但什么都没给"
    与"根本没跑"是两件事，账本必须分得开。
    """
    if not is_slim_pack(token):
        return token
    visible_expert = str(token["expert"])
    source = visible_expert
    try:
        from experts.capabilities import load_registry

        binding = load_registry().binding(visible_expert)
        if binding is not None:
            source = binding.source_name
    except Exception:
        pass
    score = token.get("score") if isinstance(token.get("score"), dict) else {}
    view = {
        "source": source,
        "call_id": visible_expert,
        "evidence_id": token.get("evidence_id"),
        "evidence_name": score.get("name") or token.get("measurement"),
        "measurement_scope": token.get("scope"),
        "status": token.get("status", "measured"),
        "model_delivered": "slim",          # 投递方式就写在投递记录里
        "direction_for_this_value": score.get("direction_for_this_value"),
        "phenomenon": token.get("reading") or "",
    }
    value = score.get("value")
    if isinstance(value, (int, float)):
        view[_registry_field(source)] = float(value)
    if isinstance(score.get("threshold"), (int, float)):
        view["threshold"] = float(score["threshold"])
    # §14.199.4 NSF-02: historical validation metadata is part of what the
    # model actually received in the slim pack (`score.measured_performance`).
    # Carry it into the ledger view (still a separate role from this image's
    # measurement), so a faithful "验证集 AUROC 0.986" citation is not flagged
    # as a fabricated value.
    performance = score.get("measured_performance")
    if isinstance(performance, dict):
        view["measured_performance"] = dict(performance)
    if isinstance(token.get("region_summary"), dict):
        # The region-level summary is delivered in the slim pack (new evidence
        # presentation).  Carry it through the ledger view so a faithful
        # citation of the region high-response/reliability numbers is not
        # mistaken for an undelivered or fabricated value.
        view["region_summary"] = dict(token["region_summary"])
    if isinstance(token.get("candidate_regions"), list):
        view["candidate_regions"] = [
            dict(item) for item in token["candidate_regions"]
            if isinstance(item, dict)]
    if isinstance(token.get("pim_region_check"), dict):
        view["pim_region_check"] = dict(token["pim_region_check"])
    if isinstance(token.get("candidate_spatial_relations"), list):
        view["candidate_spatial_relations"] = [
            dict(item) for item in token["candidate_spatial_relations"]
            if isinstance(item, dict)]
    return {key: item for key, item in view.items() if item is not None}


def _delivered_fields(token: dict) -> Optional[Dict[str, float]]:
    """
    模型当时能看到的数值字段。

    `model_delivered` 是投递时盖的戳：`slim`（只给一个主分数，阶段 4.3 起）、
    `full`（v2 复算与旧批次：整个 token）、`none`（本轮不注入证据）。
    没有戳的 token 一律按 `full` 算——它们正是旧批次，当时投递的就是完整 token。
    """
    mode = token.get("model_delivered")
    if mode is None or mode == "full":
        return None                      # None = 调用方按"全部字段"处理
    if mode == "none":
        return {}
    source = token.get("source")
    if not source:
        return {}
    try:
        from utils.score_semantics import SemanticsError, entry

        field = entry(source)["raw_score"]["field"]
    except Exception:
        field = "raw_metric"
    value = token.get(field)
    if value is None:
        value = token.get("raw_metric", token.get("strength"))
    if not isinstance(value, (int, float)):
        return {}
    delivered = {field: float(value)}
    # 包还交付了**阈值**（`score.threshold`）：模型写"低于阈值 0.5"是在引用它看到
    # 过的东西，不该记成"自由文本里的数字"。只在一个分数真的交付了之后才算——
    # 失败测量什么都没交付。
    threshold = token.get("threshold")
    if threshold is None and source == "trufor_expert":
        # TruFor is deliberately not in the score-semantics registry, and the
        # first dual-expert traces predate the explicit token threshold.
        # Its official diagnostic threshold is fixed at 0.5; without this the
        # ledger read the model's correct "below the threshold 0.5" as a
        # fabricated measurement.
        threshold = 0.5
    if threshold is None:
        try:
            from utils.score_semantics import entry as _entry

            threshold = _entry(source)["threshold"]["value"]
        except Exception:
            threshold = None
    if isinstance(threshold, (int, float)):
        delivered["threshold"] = float(threshold)
    return delivered


GENERIC_LOCAL_WORDS = frozenset({
    "局部定位", "定位专家", "局部篡改检测器", "局部篡改检测",
    "局部篡改检测分数", "局部编辑检测器", "局部编辑检测",
    "局部篡改", "局部编辑", "局部操纵", "局部操作",
})


@dataclass
class Ledger:
    """What the session actually produced."""

    measured: Dict[str, ExpertRecord] = field(default_factory=dict)
    skipped: List[str] = field(default_factory=list)          # sources asked twice
    served: List[str] = field(default_factory=list)           # tools the policy offered
    system_values: List[float] = field(default_factory=list)  # numbers the system injected
    tool_names: Dict[str, str] = field(default_factory=dict)  # source -> call ID
    # source -> extra model-facing names (call IDs) seen in this session.
    # Session-local, unlike the static SOURCE_WORDS table: the same call ID
    # may be rebound to a different expert in another run.
    alias_words: Dict[str, tuple] = field(default_factory=dict)
    # Fast mode: generic "local editing" wording must not name TruFor.
    blocked_words: frozenset = field(default_factory=frozenset)

    @classmethod
    def from_session(cls, evidence_chain: Iterable[dict],
                     skipped_sources: Iterable[str] = (),
                     served: Iterable[str] = (),
                     system_texts: Iterable[str] = (),
                     tool_names: Optional[Dict[str, str]] = None,
                     strict_local_aliases: bool = False) -> "Ledger":
        measured: Dict[str, ExpertRecord] = {}
        aliases: Dict[str, set] = {}
        for token in evidence_chain or []:
            token = ledger_view(token)
            source = token.get("source")
            if not source:
                continue
            call_id = token.get("call_id") or token.get("expert")
            if call_id:
                aliases.setdefault(str(source), set()).add(str(call_id))
            record = ExpertRecord(source=source,
                                  evidence_id=str(token.get("evidence_id") or ""))
            for key in ("raw_metric", "strength", "reliability"):
                value = token.get(key)
                if isinstance(value, (int, float)):
                    record.fields[key] = float(value)
            delivered = _delivered_fields(token) if _delivered_fields(token) is not None \
                else dict(record.fields)
            record.delivered = delivered
            perf = token.get("measured_performance")
            if (not isinstance(perf, dict)
                    and token.get("model_delivered") == "slim"
                    and call_id and str(call_id) != str(source)):
                # Runtime evidence_chain keeps the full token (which may not
                # duplicate score.measured_performance); the model-visible
                # slim pack is built from the semantics registry, so recover
                # the same delivered metadata for ledger validation.  A
                # synthetic slim/converted pack whose call ID equals its
                # source name is not a runtime-delivered slim pack; do not
                # inject metadata it did not deliver.
                try:
                    from utils.score_semantics import entry as _perf_entry
                    perf = _perf_entry(source).get("measured_performance")
                except Exception:
                    perf = None
            if isinstance(perf, dict):
                for key, value in perf.items():
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        name = f"measured_performance.{key}"
                        record.fields[name] = float(value)
                        record.delivered[name] = float(value)
                        record.field_owners[name] = str(source)
            map_stats = token.get("map_stats") or {}
            if isinstance(map_stats, dict):
                value = map_stats.get("high_response_fraction")
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    name = "map_stats.high_response_fraction"
                    record.fields[name] = float(value)
                    record.delivered[name] = float(value)
                    record.field_owners[name] = str(source)
            region_summary = token.get("region_summary") or {}
            if isinstance(region_summary, dict):
                for key in ("anomaly_high_fraction", "anomaly_peak",
                            "anomaly_mean", "confidence_mean",
                            "low_confidence_fraction", "high_response_threshold",
                            "high_response_pixels",
                            "high_response_confidence_mean",
                            "high_response_low_confidence_fraction",
                            "pim_high_fraction", "pim_peak", "pim_mean",
                            "pim_high_response_fraction_global",
                            "pim_high_inside_requested_fraction"):
                    value = region_summary.get(key)
                    if isinstance(value, (int, float)):
                        name = f"region_summary.{key}"
                        record.fields[name] = float(value)
                        record.delivered[name] = float(value)
                        record.field_owners[name] = str(source)
            cross = token.get("cross_expert_trufor") or {}
            if isinstance(cross, dict):
                for key in ("anomaly_high_fraction", "anomaly_peak",
                            "anomaly_mean", "confidence_mean",
                            "low_confidence_fraction",
                            "high_response_pixels",
                            "high_response_confidence_mean",
                            "high_response_low_confidence_fraction",
                            "high_response_threshold"):
                    value = cross.get(key)
                    if isinstance(value, (int, float)):
                        name = f"cross_expert_trufor.{key}"
                        record.fields[name] = float(value)
                        record.delivered[name] = float(value)
                        record.field_owners[name] = "trufor"
                        # The cross field is a TruFor measurement read on
                        # PIM's response region.  The model may correctly
                        # attribute it to "trufor"; keep the same numeric
                        # citation valid under the TruFor record too.
                        if source == "pim_expert":
                            trufor_record = measured.get("trufor_expert")
                            if trufor_record is not None:
                                trufor_record.fields[name] = float(value)
                                trufor_record.delivered[name] = float(value)
                                trufor_record.field_owners[name] = "trufor"
            for candidate in (token.get("candidate_regions") or []):
                if not isinstance(candidate, dict):
                    continue
                cid = str(candidate.get("candidate_id") or "candidate")
                cand_per_source = candidate.get("per_source") or {}
                cand_sources = [str(x) for x in (candidate.get("sources") or [])]
                if not cand_sources and isinstance(cand_per_source, dict):
                    cand_sources = [str(x) for x in cand_per_source]
                if len(cand_sources) == 1:
                    top_owner = cand_sources[0]
                elif len(cand_sources) > 1:
                    top_owner = "__multiple__"
                else:
                    top_owner = None
                reliability_owner = (
                    str(candidate.get("reliability_source"))
                    if candidate.get("reliability_source") else top_owner)
                for key in ("rank_score", "mean_response", "area_fraction",
                            "high_response_pixels", "reliability", "merge_iou"):
                    value = candidate.get(key)
                    if isinstance(value, (int, float)):
                        name = f"candidate_regions.{cid}.{key}"
                        record.fields[name] = float(value)
                        record.delivered[name] = float(value)
                        if key == "reliability" and reliability_owner:
                            record.field_owners[name] = reliability_owner
                        elif key == "mean_response" and top_owner:
                            record.field_owners[name] = top_owner
                area_fraction = candidate.get("area_fraction")
                if isinstance(area_fraction, (int, float)):
                    name = f"candidate_regions.{cid}.area_percent"
                    value = round(float(area_fraction) * 100.0, 2)
                    record.fields[name] = value
                    record.delivered[name] = value
                for key, value in zip(
                        ("ymin", "xmin", "ymax", "xmax"),
                        candidate.get("bbox_normalized_1000") or []):
                    if isinstance(value, (int, float)):
                        name = f"candidate_regions.{cid}.bbox.{key}"
                        record.fields[name] = float(value)
                        record.delivered[name] = float(value)
                for source_name, stats in (
                        candidate.get("per_source") or {}).items():
                    if not isinstance(stats, dict):
                        continue
                    prefix = f"candidate_regions.{cid}.per_source.{source_name}"
                    for key in ("mean_response", "area_fraction",
                                "high_response_pixels", "reliability"):
                        value = stats.get(key)
                        if isinstance(value, (int, float)):
                            name = f"{prefix}.{key}"
                            record.fields[name] = float(value)
                            record.delivered[name] = float(value)
                            record.field_owners[name] = str(source_name)
                    for key, value in zip(
                            ("ymin", "xmin", "ymax", "xmax"),
                            stats.get("bbox_normalized_1000") or []):
                        if isinstance(value, (int, float)):
                            name = f"{prefix}.bbox.{key}"
                            record.fields[name] = float(value)
                            record.delivered[name] = float(value)
                overlap = candidate.get("overlap")
                if isinstance(overlap, dict):
                    prefix = f"candidate_regions.{cid}.overlap"
                    for key in ("area_fraction", "high_response_pixels",
                                "mask_iou", "overlap_fraction_of_trufor",
                                "overlap_fraction_of_pim",
                                "trufor_reliability_mean"):
                        value = overlap.get(key)
                        if isinstance(value, (int, float)):
                            name = f"{prefix}.{key}"
                            record.fields[name] = float(value)
                            record.delivered[name] = float(value)
                            if key == "trufor_reliability_mean":
                                record.field_owners[name] = "trufor"
                    for key, value in zip(
                            ("ymin", "xmin", "ymax", "xmax"),
                            overlap.get("bbox_normalized_1000") or []):
                        if isinstance(value, (int, float)):
                            name = f"{prefix}.bbox.{key}"
                            record.fields[name] = float(value)
                            record.delivered[name] = float(value)
            # §14.175 cross-expert spatial relation facts (actual response
            # masks).  Register geometry on both expert records and the
            # cross-expert response/reliability statistics on the record of
            # the expert who actually measured them, under paths containing
            # both candidate IDs so candidate-scoped citations resolve.
            spatial_relations = token.get("candidate_spatial_relations") or []
            if isinstance(spatial_relations, list) and spatial_relations:
                other_source = ("pim_expert" if source == "trufor_expert"
                                else "trufor_expert" if source == "pim_expert"
                                else None)
                other_record = measured.get(other_source) if other_source else None
                current_is_pim = source == "pim_expert"
                current_is_trufor = source == "trufor_expert"

                def _add_num(target_record, path, value, owner=None):
                    if (target_record is None
                            or not isinstance(value, (int, float))
                            or isinstance(value, bool)):
                        return
                    target_record.fields[path] = float(value)
                    target_record.delivered[path] = float(value)
                    if owner:
                        target_record.field_owners[path] = owner

                def _target_for(expert):
                    if expert == "pim":
                        return record if current_is_pim else measured.get("pim_expert")
                    if expert == "trufor":
                        return record if current_is_trufor else measured.get("trufor_expert")
                    return None

                for rel in spatial_relations:
                    if not isinstance(rel, dict):
                        continue
                    tcid = str(rel.get("trufor_candidate_id") or "candidate")
                    pcid = str(rel.get("pim_candidate_id") or "candidate")
                    base = f"candidate_spatial_relations.{tcid}.{pcid}"
                    geometry_keys = (
                        "mask_iou", "trufor_covered_by_pim",
                        "pim_covered_by_trufor", "overlap_fraction_of_trufor",
                        "overlap_fraction_of_pim", "intersection_pixels",
                        "intersection_area_fraction", "trufor_area_pixels",
                        "trufor_area_fraction", "pim_area_pixels",
                        "pim_area_fraction", "trufor_bbox_area_fraction",
                        "pim_bbox_area_fraction",
                        "trufor_reliability_mean_in_trufor_mask",
                        "trufor_reliability_mean_in_pim_mask")
                    for key in geometry_keys:
                        value = rel.get(key)
                        owner = ("trufor"
                                 if key.startswith("trufor_reliability")
                                 else None)
                        _add_num(record, f"{base}.{key}", value, owner=owner)
                        _add_num(other_record, f"{base}.{key}", value,
                                 owner=owner)
                    pim_sub = rel.get("pim_in_trufor_mask")
                    if isinstance(pim_sub, dict):
                        target = _target_for("pim")
                        for key in ("mean_response", "peak_response",
                                    "high_response_fraction",
                                    "high_response_pixels", "area_pixels",
                                    "trufor_reliability_mean"):
                            owner = ("trufor" if key == "trufor_reliability_mean"
                                     else "pim")
                            _add_num(target, f"{base}.pim_in_trufor_mask.{key}",
                                     pim_sub.get(key), owner=owner)
                        if current_is_pim and target is not record:
                            for key in ("mean_response", "peak_response",
                                        "high_response_fraction",
                                        "high_response_pixels"):
                                _add_num(record, f"{base}.pim_in_trufor_mask.{key}",
                                         pim_sub.get(key), owner="pim")
                    trufor_sub = rel.get("trufor_in_pim_mask")
                    if isinstance(trufor_sub, dict):
                        target = _target_for("trufor")
                        for key in ("mean_response", "peak_response",
                                    "high_response_fraction",
                                    "high_response_pixels", "area_pixels",
                                    "reliability_mean"):
                            _add_num(target, f"{base}.trufor_in_pim_mask.{key}",
                                     trufor_sub.get(key), owner="trufor")
                        if current_is_trufor and target is not record:
                            for key in ("mean_response", "peak_response",
                                        "high_response_fraction",
                                        "high_response_pixels"):
                                _add_num(record, f"{base}.trufor_in_pim_mask.{key}",
                                         trufor_sub.get(key), owner="trufor")
                    bbox = rel.get("bbox_response_stats")
                    if isinstance(bbox, dict):
                        for side, expert in (("pim_in_trufor_bbox", "pim"),
                                             ("trufor_in_pim_bbox", "trufor")):
                            sub = bbox.get(side)
                            if not isinstance(sub, dict):
                                continue
                            target = _target_for(expert)
                            for key in ("mean_response", "peak_response",
                                        "high_response_fraction",
                                        "high_response_pixels", "area_pixels",
                                        "reliability_mean"):
                                _add_num(target,
                                         f"{base}.bbox_response_stats.{side}.{key}",
                                         sub.get(key), owner=expert)
            pim_check = token.get("pim_region_check")
            if isinstance(pim_check, dict):
                def _add_check_num(name, value):
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        fname = f"pim_region_check.{name}"
                        record.fields[fname] = float(value)
                        record.delivered[fname] = float(value)
                        record.field_owners[fname] = (
                            "trufor" if "trufor_reliability_mean" in name
                            else "pim")
                req = pim_check.get("requested_region")
                if isinstance(req, dict):
                    req_cid = str(req.get("candidate_id") or "").lower()
                    for key in ("mean_response", "peak_response",
                                "high_response_fraction", "high_response_pixels"):
                        _add_check_num(f"requested_region.{key}", req.get(key))
                        if req_cid:
                            _add_check_num(
                                f"requested_region.{req_cid}.{key}", req.get(key))
                    for key in ("mask_iou", "trufor_covered_by_pim",
                                "pim_covered_by_trufor"):
                        _add_check_num(f"requested_region.{key}", req.get(key))
                        if req_cid:
                            _add_check_num(
                                f"requested_region.{req_cid}.{key}", req.get(key))
                    sub = req.get("actual_mask_response")
                    if isinstance(sub, dict):
                        for key in ("mean_response", "peak_response",
                                    "high_response_fraction",
                                    "high_response_pixels",
                                    "trufor_reliability_mean"):
                            _add_check_num(
                                f"requested_region.actual_mask_response.{key}",
                                sub.get(key))
                for item in pim_check.get("prior_candidate_regions") or []:
                    if not isinstance(item, dict):
                        continue
                    cid = item.get("candidate_id") or "candidate"
                    for key in ("mean_response", "peak_response",
                                "high_response_fraction", "high_response_pixels"):
                        _add_check_num(f"prior_candidate_regions.{cid}.{key}",
                                       item.get(key))
                    for key in ("mask_iou", "trufor_covered_by_pim",
                                "pim_covered_by_trufor"):
                        _add_check_num(f"prior_candidate_regions.{cid}.{key}",
                                       item.get(key))
                    sub = item.get("actual_mask_response")
                    if isinstance(sub, dict):
                        for key in ("mean_response", "peak_response",
                                    "high_response_fraction",
                                    "high_response_pixels",
                                    "trufor_reliability_mean"):
                            _add_check_num(
                                f"prior_candidate_regions.{cid}.actual_mask_response.{key}",
                                sub.get(key))
                for item in pim_check.get("independent_candidate_details") or []:
                    if not isinstance(item, dict):
                        continue
                    cid = item.get("candidate_id") or "candidate"
                    _add_check_num(
                        f"independent_candidate_details.{cid}.mean_response",
                        item.get("mean_response"))
                actual = pim_check.get("actual_high_response")
                if isinstance(actual, dict):
                    for key in ("peak_response", "high_response_pixels_global"):
                        _add_check_num(f"actual_high_response.{key}",
                                       actual.get(key))
            for name, value in (token.get("calibrated_likelihood") or {}).items():
                if isinstance(value, (int, float)):
                    record.fields[f"calibrated_likelihood.{name}"] = float(value)
            for name, value in (token.get("condition_metadata") or {}).items():
                if isinstance(value, (int, float)):
                    record.fields[f"condition_metadata.{name}"] = float(value)
            for key in TOKEN_TEXT_FIELDS:
                text = str(token.get(key) or "")
                record.text_values.extend(_numbers(text))
                for name, literal in NAMED_TEXT_VALUE.findall(text):
                    record.named_text_fields[name.strip().lower()] = float(literal)
            (record.direction, record.direction_gap,
             record.direction_basis) = _token_direction(token)
            measured[source] = record
        # §14.163: overlap/mask-IoU values live on a merged candidate that
        # contains both experts' per_source regions.  They are shared
        # cross-expert geometry, so attributing them to either measured
        # source in the merged candidate is faithful.  Copy overlap fields to
        # the other measured per_source experts after all tokens are parsed.
        for token in evidence_chain or []:
            token = ledger_view(token)
            token_source = token.get("source")
            if not token_source:
                continue
            for candidate in (token.get("candidate_regions") or []):
                if not isinstance(candidate, dict):
                    continue
                overlap = candidate.get("overlap")
                if not isinstance(overlap, dict) or not overlap:
                    continue
                per_source = candidate.get("per_source") or {}
                if len(per_source) < 2:
                    continue
                cid = str(candidate.get("candidate_id") or "candidate")
                prefix = f"candidate_regions.{cid}.overlap"
                overlap_values = {}
                for key in ("area_fraction", "high_response_pixels", "mask_iou",
                            "overlap_fraction_of_trufor", "overlap_fraction_of_pim",
                            "trufor_reliability_mean"):
                    value = overlap.get(key)
                    if isinstance(value, (int, float)):
                        overlap_values[f"{prefix}.{key}"] = float(value)
                for key, value in zip(("ymin", "xmin", "ymax", "xmax"),
                                      overlap.get("bbox_normalized_1000") or []):
                    if isinstance(value, (int, float)):
                        overlap_values[f"{prefix}.bbox.{key}"] = float(value)
                # per_source keys are call IDs ("trufor"/"pim"), while
                # measured keys are source names ("trufor_expert"/...).
                key_to_source = {}
                for src in measured:
                    key_to_source[str(src).lower()] = src
                    cid = (tool_names or {}).get(src)
                    if cid:
                        key_to_source[str(cid).lower()] = src
                    key_to_source[str(src).split("_")[0].lower()] = src
                for raw_key in per_source:
                    source_name = key_to_source.get(str(raw_key).lower())
                    target = measured.get(source_name) if source_name else None
                    if target is None or source_name == token_source:
                        continue
                    for name, value in overlap_values.items():
                        target.fields[name] = value
                        target.delivered[name] = value
        system_values: List[float] = []
        for text in system_texts or ():
            system_values.extend(_numbers(text))
        for source, call_id in (tool_names or {}).items():
            if source and call_id:
                aliases.setdefault(str(source), set()).add(str(call_id))
        return cls(measured=measured, skipped=sorted(set(skipped_sources)),
                   served=list(served), system_values=system_values,
                   tool_names=dict(tool_names or {}),
                   alias_words={source: tuple(sorted(words))
                                for source, words in aliases.items()},
                   blocked_words=(GENERIC_LOCAL_WORDS
                                  if strict_local_aliases else frozenset()))

    # ------------------------------------------------------------------

    def ran(self, source: str) -> bool:
        return source in self.measured

    def summary(self) -> str:
        """
        One line a correction prompt can carry: what ran, with which numbers.

        The metric fields are printed so a rewrite has the right values in
        front of it; the probability fields are referred to by count, because
        the note must not put a label name (Real / Fake) into the model's
        mouth.  The tokens themselves carry those values.
        """
        def tool_name(source: str) -> str:
            return self.tool_names.get(source) or source

        parts = []
        detailed_prefixes = ("candidate_regions.", "pim_region_check.",
                             "candidate_spatial_relations.")
        for source in sorted(self.measured):
            record = self.measured[source]
            # §14.176: keep the correction/status summary compact. Detailed
            # candidate/PIM/spatial arrays stay in the delivered tokens and
            # complete backend records; do not re-deliver every field here.
            core_fields = {
                name: value for name, value in record.metric_fields().items()
                if not name.startswith(detailed_prefixes)}
            metrics = ", ".join(f"{name}={value:g}"
                                for name, value in sorted(core_fields.items()))
            detail_bits = []
            candidate_ids = []
            for name in record.fields:
                if name.startswith("candidate_regions."):
                    bits = name.split(".")
                    if len(bits) > 2 and bits[1] not in candidate_ids:
                        candidate_ids.append(bits[1])
            if candidate_ids:
                detail_bits.append(
                    "候选 " + "/".join(candidate_ids[:6])
                    + " 的详细统计见已投递 token 的 candidate_regions")
            spatial_pairs = []
            for name in record.fields:
                if name.startswith("candidate_spatial_relations."):
                    bits = name.split(".")
                    if len(bits) > 3:
                        pair = f"{bits[1]}-{bits[2]}"
                        if pair not in spatial_pairs:
                            spatial_pairs.append(pair)
            if spatial_pairs:
                detail_bits.append(
                    f"跨专家空间关系 {len(spatial_pairs)} 组（"
                    + ", ".join(spatial_pairs[:8])
                    + "）见已投递 token 的 spatial_evidence"
                    "（紧凑关系/数值只在此处展开）")
            if any(name.startswith("pim_region_check.")
                   for name in record.fields):
                detail_bits.append("PIM区域统计见已投递 token 的 pim_region_check")
            likelihood = record.probability_fields()
            tail = f"；校准概率 {len(likelihood)} 项（数值见该工具的 token）" if likelihood else ""
            detail = ("；" + "；".join(detail_bits)) if detail_bits else ""
            parts.append(f"{record.tool or tool_name(source)}"
                         f"（{record.evidence_id or '无 id'}；{metrics}{detail}{tail}）")
        ran = "；".join(parts) or "（无）"
        unrun = ", ".join(tool_name(source)
                          for source in sorted(set(self.served) - set(self.measured))) or "（无）"
        text = f"已执行的专家/工具：{ran}；本会话未执行的专家/工具：{unrun}"
        if self.skipped:
            text += f"；其中被跳过（重复请求）：{', '.join(tool_name(source) for source in self.skipped)}"
        return text

    def permitted_numbers(self) -> List[float]:
        """Every number this session is allowed to quote, wherever it came from."""
        values: List[float] = list(self.system_values)
        for record in self.measured.values():
            values.extend(record.fields.values())
            values.extend(record.text_values)
        return values

    def field_index(self) -> Dict[str, Dict[str, float]]:
        """source → field → value, for readers that need the binding itself."""
        return {source: dict(record.fields) for source, record in self.measured.items()}

    # ------------------------------------------------------------------

    def findings(self, text: str) -> List[dict]:
        """
        Every way `text` says something the ledger does not support.

        A finding carries a `severity`: `defect` findings are the ones the
        correction loop acts on; `candidate` findings are recorded for a
        person.  Not finding anything is **not** a certificate of fidelity —
        the checks cover the patterns that have been defined and nothing else.
        """
        output: List[dict] = []
        recent: List[str] = []
        aliases = self.alias_words
        for sentence in SENTENCE_SPLIT.split(text or ""):
            sentence = sentence.strip()
            if not sentence:
                continue
            output.extend(self._rule_threshold_findings(sentence))
            output.extend(self._descriptive_comparison_findings(sentence, aliases))
            claims, cited = self._sentence_findings(sentence, aliases)
            output.extend(claims)
            # A direction is often asserted in the sentence after the number
            # ("…0.3431。这表明图像更可能真实。"), so a citation is carried one
            # sentence forward — but only into a sentence that names no expert
            # of its own, or "然而，噪声残留专家的得分…" would be judged
            # against PROBE from the sentence before it.
            if cited:
                sources = list(cited)
            elif recent and not _named_sources(sentence, aliases, self.blocked_words) and ANAPHORIC_START.match(sentence):
                sources = list(recent)
            else:
                sources = []
            output.extend(self._direction_findings(sentence, sources, aliases))
            recent = list(cited)
        return _dedupe(output)

    # -- sentence level -------------------------------------------------

    def _descriptive_comparison_findings(self, sentence: str,
                                         aliases=None) -> List[dict]:
        """Validate descriptive measurement inequalities against delivered values.

        F17-08/F17-14/F17-04: "mean_response > 0.77", "可靠性均低于 0.60",
        "响应>0.9" are descriptions of measured values, not rule thresholds.
        Each inequality is checked against the values of the explicitly scoped
        expert/candidate/role; when the scope cannot be resolved the check does
        not invent a fabricated value.
        """
        cleaned = _clean_sentence(sentence)
        findings: List[dict] = []
        last_cands: List[str] = []
        for clause in _split_clauses(cleaned):
            clause_cands = ["c" + x.lower() for x in re.findall(
                r"(?<![A-Za-z0-9])c(\d+)(?![A-Za-z0-9])", clause, re.I)]
            if clause_cands:
                last_cands = list(dict.fromkeys(clause_cands))
            cids = list(last_cands)
            subjects = _named_sources(clause, aliases or self.alias_words,
                                      self.blocked_words)
            for match in NUMBER.finditer(clause):
                if _number_is_quantifier(clause, match) or _number_is_quoted_text(clause, match):
                    continue
                ref = _rule_threshold_reference(clause, cleaned, match)
                if not ref or not ref.get("descriptive"):
                    continue
                before = clause[:match.start()]
                after = clause[match.end():]
                high = bool(_DESCRIPTIVE_HIGH_RE.search(before)) or bool(
                    re.match(r"^\s*[）)]?\s*(?:以上|及以上|or\s+more|and\s+above)", after, re.I))
                low = bool(_DESCRIPTIVE_LOW_RE.search(before)) or bool(
                    re.match(r"^\s*[）)]?\s*(?:以下|及以下|or\s+less|and\s+below)", after, re.I))
                if not (high or low):
                    continue
                role = _number_field_role(clause, match)
                if role == "threshold":
                    continue
                # A generic candidate statement ("三个候选区域的响应均低于
                # 0.6") scopes its range to candidate fields, not the experts'
                # whole-image raw metrics.
                generic_candidate_scope = (
                    not cids and bool(re.search(
                        r"候选(?:区域|项|们|均|都|的|中|里|集合|列表)?", clause)))
                rec_sources = subjects if subjects else list(self.measured.keys())
                # Scope field preference for area wording: "面积分数" is a
                # fraction (0-1), not area_percent (0-100) and not score.
                prefer_area_fraction = bool(re.search(
                    r"(?:面积分数|面积比例|area_fraction)", clause, re.I))
                # Scale follows the value's unit: a percent sign (or explicit
                # 面积百分比/area_percent wording) compares against the 0-100
                # area_percent domain; a bare fraction such as "热区面积小于
                # 0.31" compares against area_fraction (0-1).  Purely spatial
                # wording like "覆盖图像" without % does not force 0-100.
                prefer_area_percent = (
                    not prefer_area_fraction
                    and bool(re.search(
                        r"(?:%|％|面积百分比|area_percent)", clause, re.I)))
                high_response_pixel_clause = bool(re.search(
                    r"(?:高响应像素|高响应占比|像素占比|"
                    r"high[_ ]?response[_ ]?fraction)", clause, re.I))
                high_response_area_word = bool(re.search(
                    r"高响应面积", clause))
                # Percent values such as ">10%" compare against the
                # area_percent field (0-100), not the fractional 0-1 value.
                if prefer_area_percent and not prefer_area_fraction:
                    value, _ = _number_value(match, divide_percent=False)
                else:
                    value, _ = _number_value(match, divide_percent=True)
                entries: List[tuple] = []  # (src, cid, field_short, value)
                seen_entries = set()
                for src in rec_sources:
                    rec = self.measured.get(src)
                    if rec is None:
                        continue
                    fields = rec.delivered or rec.fields
                    for name, known in fields.items():
                        if not _field_owner_allows(rec, name, src):
                            continue
                        lowered = name.lower()
                        if "candidate_spatial_relations" in lowered or "prior_candidate_regions" in lowered:
                            continue
                        if ".per_source." in lowered:
                            # canonical candidate_regions.<cid>.<metric> entry
                            # is preferred; avoid duplicate actual values.
                            continue
                        if cids and not any(
                                lowered.startswith(f"candidate_regions.{cid}.")
                                for cid in cids):
                            continue
                        if (generic_candidate_scope
                                and not lowered.startswith("candidate_regions.")):
                            continue
                        if role and not _field_matches_role(name, role):
                            continue
                        if role == "area":
                            if not _area_field_allowed_for_clause(
                                    name, clause):
                                continue
                            if high_response_pixel_clause:
                                # "高响应像素占比" is high_response_fraction,
                                # never the geometric area_fraction/percent.
                                if not _is_high_response_fraction_field(name):
                                    continue
                            elif (high_response_area_word
                                  and _is_high_response_fraction_field(name)):
                                # "高响应面积" is ambiguous between the
                                # high-response fraction and the candidate
                                # region area; accept either delivered field.
                                pass
                            elif prefer_area_fraction:
                                if "area_fraction" not in lowered:
                                    continue
                            elif prefer_area_percent:
                                if "area_percent" in lowered:
                                    pass
                                elif "area_fraction" in lowered:
                                    # Use the exact fraction only when no
                                    # rounded area_percent companion exists;
                                    # otherwise the companion is preferred and
                                    # resolved from the exact fraction below.
                                    comp_pct = name[:-len("area_fraction")] + "area_percent"
                                    if comp_pct in fields:
                                        continue
                                else:
                                    continue
                            else:
                                if "area_fraction" in lowered:
                                    pass
                                elif "area_percent" in lowered:
                                    comp_frac = (name[:-len("area_percent")]
                                                 + "area_fraction")
                                    if comp_frac in fields:
                                        continue
                                else:
                                    continue
                        cid = ""
                        mcid = re.search(r"candidate_regions\.(c\d+)\.", lowered)
                        if mcid:
                            cid = mcid.group(1)
                        field_short = name.split(".")[-1]
                        try:
                            val = float(known)
                        except (TypeError, ValueError):
                            continue
                        if role == "area":
                            if "area_percent" in lowered:
                                # area_percent in delivered tokens is rounded
                                # to 2 decimals (0.016% -> 0.02).  Compare and
                                # display the exact companion fraction*100 so
                                # strict inequalities like "<0.02%" are not
                                # misclassified at rounding boundaries.
                                comp_frac = (name[:-len("area_percent")]
                                             + "area_fraction")
                                if comp_frac in fields:
                                    try:
                                        val = float(fields[comp_frac]) * 100.0
                                    except (TypeError, ValueError):
                                        pass
                                elif not prefer_area_percent:
                                    val = val / 100.0
                            elif "fraction" in field_short.lower():
                                if prefer_area_percent:
                                    val = val * 100.0
                        key = (src, cid, field_short, round(val, 9))
                        if key in seen_entries:
                            continue
                        seen_entries.add(key)
                        entries.append((src, cid, field_short, val))
                vals = [e[3] for e in entries]
                if not vals:
                    continue
                inclusive = bool(re.search(
                    r"(?:不低于|至少|≥|>=|不超过|不高于|至多|≤|<=)\s*$", before)) or bool(
                    re.match(r"^\s*[）)]?\s*(?:以上|及以上|以下|及以下)", after))
                negated = bool(_NEGATED_COMPARISON_BEFORE_RE.search(before))
                if high:
                    op = "≥" if inclusive else ">"
                    if negated:
                        # "未达到 ≥0.60" means every value is strictly <0.60;
                        # "未达到 >0.80" means every value is ≤0.80.
                        ok = all(v < value - 1e-9 if inclusive
                                 else v <= value + 1e-9 for v in vals)
                    else:
                        ok = all(v >= value - 1e-9 if inclusive
                                 else v > value + 1e-9 for v in vals)
                else:
                    op = "≤" if inclusive else "<"
                    if negated:
                        # "未低于 <0.60" means every value is ≥0.60.
                        ok = all(v >= value - 1e-9 if not inclusive
                                 else v > value + 1e-9 for v in vals)
                    else:
                        ok = all(v <= value + 1e-9 if inclusive
                                 else v < value - 1e-9 for v in vals)
                if not ok:
                    field_labels = sorted({e[2] for e in entries})
                    by_cid = {}
                    for _src, cid, fld, val in entries:
                        label = cid or _src
                        by_cid.setdefault(label, []).append(round(val, 6))
                    actual_parts = []
                    for label in sorted(by_cid):
                        actual_parts.append(
                            f"{label}: " + "/".join(f"{v:g}" for v in sorted(set(by_cid[label]))))
                    field_desc = "/".join(field_labels) or (role or "数值")
                    symbolic_cmp = bool(re.search(
                        r"(?:≥|≤|>=|<=|>|<|＞|＜)\s*[（(]?\s*(?:约|约为)?\s*$",
                        before))
                    findings.append({
                        # Symbolic bounds keep the historical fabricated_value
                        # code; Chinese range wording uses the explicit
                        # inequality-mismatch code.  Both preserve the actual
                        # field, candidate and measured values.
                        "kind": ("fabricated_value" if symbolic_cmp
                                 else "comparison_inequality_mismatch"),
                        "severity": DEFECT,
                        "value": value,
                        "field": field_desc,
                        "sentence": clause[:220],
                        "why": (
                            f"{'否定' if negated else '范围表述'} "
                            f"{field_desc} {op} {value:g} 与实际投递"
                            f"测量不符（{'；'.join(actual_parts[:8])}）"),
                    })
        return _dedupe(findings)

    def _rule_threshold_findings(self, sentence: str) -> List[dict]:
        """Flag invented strong-candidate / rule thresholds (e.g. >0.3即强).

        This runs even when the clause names no expert or is not a result
        claim: a rule threshold is a rule citation, not a measurement.  Legal
        intervals are stripped first; legal delivered thresholds pass; an
        invented threshold is reported even if the same digits happen to occur
        as a percentage/area value elsewhere in the evidence.
        """
        cleaned = _clean_sentence(sentence)
        findings: List[dict] = []
        for clause in _split_clauses(cleaned):
            for match in NUMBER.finditer(clause):
                ref = _rule_threshold_reference(clause, cleaned, match)
                if ref is None or ref["legal"]:
                    continue
                value, _ = _number_value(match, divide_percent=True)
                allowed = ref["allowed"]
                findings.append({
                    "kind": "unsupported_rule_threshold",
                    "severity": DEFECT,
                    "value": value,
                    "sentence": clause[:220],
                    "why": (f"{value:g} 被写成强档/阈值规则，但当前专家/指标"
                            "对应的规则定义不包含该值；请只引用当前规则的"
                            "阈值，或改写为实际测量值/范围描述。"),
                })
        return findings

    def _generic_measurement_findings(self, clause: str,
                                      sentence: str,
                                      candidate_ids: Optional[Sequence[str]] = None
                                      ) -> List[dict]:
        """Check a measurement claim with no named expert against all fields.

        Most claims name an expert and use the bound path above.  A generic
        sentence such as "专家检测结果为 0.90" or "当前区域响应 0.826" still
        states a measured value; it must match at least one delivered field
        (role-aware when the metric is named, and candidate-scoped when the
        clause names cN), otherwise it is fabricated — it is never exempt
        merely because it equals a rule threshold.
        """
        findings: List[dict] = []
        cids = [str(cid).lower() for cid in (candidate_ids or []) if cid]
        for match in NUMBER.finditer(clause):
            if _rule_threshold_reference(clause, sentence, match) is not None:
                continue
            if _number_is_quantifier(clause, match):
                continue
            if _number_is_quoted_text(clause, match):
                continue
            value, decimals = _number_value(match, divide_percent=True)
            role = _number_field_role(clause, match)
            matched = False
            other_hit: Optional[tuple] = None
            for source, record in self.measured.items():
                fields = record.delivered or record.fields
                for name, known in fields.items():
                    if not _field_owner_allows(record, name, source):
                        continue
                    if role and not _field_matches_role(name, role):
                        continue
                    if role == "area" and not _area_field_allowed_for_clause(
                            name, clause):
                        continue
                    in_scope = True
                    if cids:
                        lowered = name.lower()
                        in_scope = any(
                            f"candidate_regions.{cid}." in lowered
                            or f".{cid}." in lowered
                            or lowered.endswith(f".{cid}")
                            for cid in cids)
                    if _matches(value, known, decimals, METRIC_TOLERANCE_CAP):
                        if cids and not in_scope:
                            if other_hit is None:
                                other_hit = (source, name, known)
                            continue
                        matched = True
                        break
                if matched:
                    break
            if not matched:
                if other_hit is not None:
                    source, name, _known = other_hit
                    findings.append({
                        "kind": "misattributed_value",
                        "severity": DEFECT,
                        "source": source,
                        "field": name,
                        "value": value,
                        "sentence": clause[:220],
                        "why": (
                            f"{value:g} 属于 {source} 的 {name}，"
                            f"不属于句子所指的候选 {','.join(cids)}"),
                    })
                else:
                    findings.append({
                        "kind": "fabricated_value",
                        "severity": DEFECT,
                        "value": value,
                        "sentence": clause[:220],
                        "why": "句子给出的数值在本会话的任何 token 中都不存在",
                    })
        return findings

    def _sentence_findings(self, sentence: str, aliases=None) -> Tuple[List[dict], List[str]]:
        """Findings in one sentence, and the experts whose values it cites."""
        cleaned = _clean_sentence(sentence)
        sentence_rule_context = bool(RULE_THRESHOLD_CONTEXT.search(sentence))
        clauses = _split_clauses(cleaned)
        findings: List[dict] = []
        subjects: List[str] = []
        status_subjects: List[str] = []
        hypothetical_subjects: List[str] = []
        cited: List[str] = []
        skipped_here: set = set()
        conditional_context = False
        # §14.191: candidate context is sequential, never from a *later*
        # clause in the same sentence.  A single candidate id appearing later
        # in a JSON verdict/report fragment must not retroactively scope an
        # earlier clause's PROBE/whole-image or other-expert value.
        last_cands: List[str] = []
        for clause in clauses:
            breaks_conditional = bool(_ACTUAL_CONTRAST_RE.search(clause))
            explicit_actual_consequence = bool(
                re.search(r"(?i)\b(?:trufor|pim|probe)\b|探针", clause)
                and _STATUS_CONTINUATION_RESULT_RE.search(clause))
            if (conditional_context and not breaks_conditional
                    and not explicit_actual_consequence):
                # KI-14199.8-01: conditional/hypothetical wording propagates
                # across clauses.  A consequence such as "其返回的分数可
                # 提供更精确位置" is still hypothetical, not a result claim;
                # a concrete contrast/actual result or an explicit new result
                # assertion ("即使未调用 PIM，PIM 未发现异常") is not
                # suppressed.
                if _is_conditional_clause(clause, include_suffix=True):
                    pass
                continue
            if breaks_conditional:
                conditional_context = False
            if _is_conditional_clause(clause, include_suffix=True):
                conditional_context = True
            prior_candidate_ids = list(last_cands)
            clause_cands = re.findall(
                r"(?<![A-Za-z0-9])c(\d+)(?![A-Za-z0-9])", clause, re.I)
            if clause_cands:
                # §14.166 AD-1: a candidate id that only appears inside an
                # unclosed explanatory parenthesis ("…低于 0.3（c1 为 0.111")
                # describes the preceding candidate list; it must not narrow
                # the comparison clause's candidate scope to c1 alone.
                unmatched_parenthesis = (
                    clause.count("（") + clause.count("(")
                    > clause.count("）") + clause.count(")"))
                if not (unmatched_parenthesis and last_cands):
                    last_cands = ["c" + item for item in clause_cands]
            candidate_ids = list(last_cands)
            # §14.166 AD-1: an explicit expert mention updates the clause
            # subject even when the mention itself is not a result claim
            # ("但局部编辑证据明确（TruFor 响应 0.765，…，且图级异常分数
            # 0.7992）"; "局部工具 trufor 已测量，其返回的候选…").  Visual
            # artefact words (压缩/噪声/频域) remain blocked by _named_sources,
            # so b2's non-claim visual observation still cannot set a subject.
            prior_subjects = list(subjects)
            named = _named_sources(clause, aliases, self.blocked_words)
            clause_is_claim = _is_claim(clause)
            if named:
                if not clause_is_claim:
                    context = _non_claim_context(clause)
                    if context == "conditional":
                        # KI-14199.8-01: a hypothetical clause must not bind
                        # its expert to the consequence/next independent
                        # clause ("PIM 若…，也仅能说明…").  Keep it only for a
                        # later explicit contrast actual result ("…，但实际
                        # 返回了低响应").
                        subjects = []
                        status_subjects = []
                        hypothetical_subjects = list(named)
                    elif context in ("status", "availability", "capability"):
                        # Unmeasured/status or tool-capability statements:
                        # keep the expert only for an explicit anaphoric or
                        # continuation result claim ("PIM 尚未调用，其响应为
                        # 0.9" / "但返回了低响应" still fails), but do not let
                        # a capability description or independent judgment
                        # inherit it as a result subject.
                        subjects = []
                        status_subjects = list(named)
                        hypothetical_subjects = []
                    else:
                        # Preserve historical non-claim mention behavior for
                        # measured experts (e.g. "局部工具已测量，其候选…").
                        subjects = named
                        status_subjects = []
                        hypothetical_subjects = []
                else:
                    subjects = named
                    status_subjects = []
                    hypothetical_subjects = []
            elif (not subjects and hypothetical_subjects
                  and clause_is_claim
                  and _ACTUAL_CONTRAST_RE.search(clause)
                  and _STATUS_CONTINUATION_RESULT_RE.search(clause)):
                subjects = list(hypothetical_subjects)
                hypothetical_subjects = []
            elif (not subjects and status_subjects
                  and (_STATUS_ANAPHORA_RE.search(clause)
                       or (clause_is_claim
                           and _STATUS_CONTINUATION_RESULT_RE.search(clause)))):
                if (clause_is_claim
                        or _non_claim_context(clause) not in (
                            "conditional", "capability")):
                    subjects = list(status_subjects)
            # 顺序有意义：非断言子句仍不检查数值/不报未测专家；只有显式点名
            # 专家时才更新后续子句的主语归属。
            if not clause_is_claim:
                continue
            if not subjects:
                if _GENERIC_MEASUREMENT_CUE.search(clause):
                    findings.extend(self._generic_measurement_findings(
                        clause, cleaned, candidate_ids=candidate_ids))
                continue
            for source in subjects:
                if self.ran(source):
                    continue
                findings.append({
                    "kind": "fabricated_expert_result", "source": source,
                    "severity": DEFECT,
                    "sentence": clause[:220],
                    "why": f"{source} 在本会话没有产生任何 token，句子却陈述了它的结果",
                })
            skipped = self._skipped_as_new(clause, subjects)
            skipped_here.update(finding["source"] for finding in skipped)
            findings.extend(skipped)
            ran_subjects = [source for source in subjects if self.ran(source)]
            if ran_subjects:
                clause_findings, clause_cited = self._numbers_in(
                    clause, ran_subjects, aliases, candidate_ids=candidate_ids,
                    sentence_rule_context=sentence_rule_context,
                    sentence=cleaned,
                    prior_candidate_ids=prior_candidate_ids,
                    clause_candidate_ids=(
                        ["c" + item for item in clause_cands]
                        if clause_cands else []),
                    inherited_subjects=prior_subjects)
                findings.extend(clause_findings)
                cited.extend(clause_cited)
        # A skipped expert is unrun *and* was asked twice; when the clause
        # describes a re-measurement, the precise finding is the skipped one,
        # and reporting both double-counts the same defect.
        kept = [finding for finding in findings
                if not (finding["kind"] == "fabricated_expert_result"
                        and finding.get("source") in skipped_here)]
        return kept, cited

    # -- direction ------------------------------------------------------

    def _direction_findings(self, sentence: str, cited: Sequence[str],
                            aliases=None) -> List[dict]:
        """
        What the sentence *infers* from the values it cites.

        Attribution can be perfect and the inference still wrong: quoting
        PROBE's real raw score and reading "更可能真实" out of it passed every
        check the ledger had.  A calibrated direction outside the near-chance
        band contradicted in the same breath is a defect; a direction asserted
        out of a near-chance value is an over-read and goes to a person.
        """
        if not cited:
            return []
        asserted = _asserted_direction(sentence, aliases)
        if not asserted:
            return []
        if any(hedge in sentence for hedge in HEDGES):
            # The sentence keeps the measurement in proportion; entry 4's
            # policy allows that, whichever side of the band it is on.
            return []
        findings: List[dict] = []
        for source in cited:
            record = self.measured.get(source)
            if record is None:
                continue
            if record.direction is None:
                # 数值**不承载方向**（登记表逐值规则判 Uncertain，例如 JPEG 格里的
                # NPR 低分），句子却从它推出了方向。这正是用户 2026-10-15 划的那条
                # 界线："低分不得解释成强 Real 证据"——交人工裁决，不自动改。
                if record.direction_basis == "registry_rule:no_direction":
                    findings.append({
                        "kind": "direction_from_neutral_value", "source": source,
                        "severity": CANDIDATE, "asserted": asserted,
                        "evidence_id": record.evidence_id,
                        "sentence": sentence[:220],
                        "why": (f"{source} 的这个数值在登记表里不承载方向"
                                f"（Uncertain），句子却断言了 {asserted}；交人工裁决"),
                    })
                continue
            if record.direction == asserted:
                continue
            gap = record.direction_gap
            if record.direction_basis != "calibrated_likelihood":
                basis = ("登记表的逐值方向规则" if record.direction_basis == "registry_rule"
                         else "support 标签（未经校准）")
                findings.append({
                    "kind": "direction_conflict", "source": source,
                    "severity": CANDIDATE, "asserted": asserted,
                    "evidence_id": record.evidence_id,
                    "sentence": sentence[:220],
                    "why": (f"{source} 的方向来自{basis}，"
                            f"与句中断言的 {asserted} 相反；交人工裁决"),
                })
                continue
            if gap is not None and gap < (NEAR_CHANCE_HIGH - NEAR_CHANCE_LOW):
                findings.append({
                    "kind": "direction_overread", "source": source,
                    "severity": CANDIDATE, "asserted": asserted,
                    "evidence_id": record.evidence_id,
                    "sentence": sentence[:220],
                    "why": (f"{source} 的校准概率处于近随机箱"
                            f"（|P(Fake)−P(Real)|={gap:.2f}），句子却断言了明确方向"),
                })
                continue
            findings.append({
                "kind": "direction_conflict", "source": source,
                "severity": DEFECT, "asserted": asserted,
                "evidence_id": record.evidence_id,
                "field_direction": record.direction,
                "sentence": sentence[:220],
                "why": (f"{source} 的校准方向是 {record.direction}，"
                        f"句子断言相反方向 {asserted}"),
            })
        return findings

    def _owned_field_pairs(self, source: str, *, delivered: bool = False
                           ) -> List[Tuple[str, float]]:
        """Fields that belong to ``source`` across merged candidate records.

        §14.191: a merged candidate snapshot on another expert's token may
        carry source-specific top-level fields (e.g. reliability_source=trufor).
        They are licensed only for that source, never for the token that
        happened to carry the merged snapshot.
        """
        pairs: List[Tuple[str, float]] = []
        primary_record = self.measured.get(source)
        if primary_record is not None:
            source_map = (primary_record.delivered if delivered
                          else primary_record.fields)
            for name, value in source_map.items():
                if _field_owner_allows(primary_record, name, source):
                    pairs.append((name, value))
        target_identity = _source_identity(source)
        for other, record in self.measured.items():
            if other == source:
                continue
            source_map = record.delivered if delivered else record.fields
            owners = getattr(record, "field_owners", None) or {}
            for name, value in source_map.items():
                owner = owners.get(name)
                if (owner and owner != "__multiple__"
                        and _source_identity(owner) == target_identity):
                    pairs.append((name, value))
        return pairs

    # -- number checking -------------------------------------------------

    def _numbers_in(self, clause: str, subjects: Sequence[str],
                    aliases=None, candidate_ids: Optional[Sequence[str]] = None,
                    sentence_rule_context: bool = False,
                    sentence: str = "",
                    prior_candidate_ids: Optional[Sequence[str]] = None,
                    clause_candidate_ids: Optional[Sequence[str]] = None,
                    inherited_subjects: Optional[Sequence[str]] = None
                    ) -> Tuple[List[dict], List[str]]:
        cues = _cues(clause)
        system_cue = any(kind == "system" for _, kind in cues)
        positions = _mention_positions(clause, subjects, aliases)
        # "PIM 在 TruFor c1 实际掩码内平均响应 0.900": the expert named inside
        # a location/mask reference is not the subject of the measured value.
        spans = _mask_reference_spans(clause)
        if spans:
            positions = [
                (start, source) for start, source in positions
                if not any(left <= start < right for left, right in spans)]
        cand_ids = [str(c).lower() for c in (candidate_ids or []) if c]
        findings: List[dict] = []
        cited: List[str] = []
        for match in NUMBER.finditer(clause):
            # Rule thresholds/comparators are handled by the sentence-level
            # rule-threshold check, not as measured values.  Unknown bounds
            # ("响应未达强候选标准（0.999）") return None and fall through to
            # the normal measured-value check.
            if _rule_threshold_reference(
                    clause, sentence or clause, match) is not None:
                continue
            # Counts of objects/candidates ("3 个自有候选") are not a
            # measurement and must not be checked against expert fields.
            if _number_is_quantifier(clause, match):
                continue
            if _number_is_quoted_text(clause, match):
                continue
            cue = _cue_covering(cues, match.start())
            if cue == "self":
                continue
            # §14.199.4 NSF-03: expert mentions are scoped to the coordinated
            # sub-clause containing this number.  A TruFor mention after “且”
            # cannot own an earlier number such as “整图AI生成概率低（0.055）”.
            span_start, span_end = _subclause_bounds(clause, match)
            local_positions = [
                (pos, src) for pos, src in positions
                if span_start <= pos < span_end]
            prior_positions = [
                (pos, src) for pos, src in positions if pos < span_start]
            number_positions = local_positions or prior_positions
            if number_positions:
                primary = _nearest_source(number_positions, match.start(), [])
            elif inherited_subjects:
                # Preserve the established anaphoric fallback to the clause's
                # inherited expert (never to a source mentioned only in a
                # later coordinated sub-clause).
                primary = list(inherited_subjects)[0]
            else:
                primary = None
            label = _strict_label(cue, cues)
            strict = label != ""          # "" = the clause calls it no kind of probability
            role = _number_field_role(clause, match)
            value, decimals = _number_value(match, divide_percent=True)
            # Inherited/anaphoric clause (no expert name in this clause's
            # number scope): "PIM 主候选 c4 与 TruFor c1 存在部分交叠，其响应
            # 0.587（中等）" (F17-09).  Resolve against inherited subjects or,
            # when this is a fresh generic claim with no earlier expert, all
            # measured delivered fields by value/role.  If it matches, accept
            # (audit ambiguity when multiple experts/candidates match); only
            # fall through to strict checking when no value fits.
            if not number_positions:
                inherited = list(inherited_subjects or [])
                scope_subjects = inherited if inherited else list(self.measured.keys())
            else:
                scope_subjects = []
            if not number_positions and scope_subjects:
                scope_cids = list(dict.fromkeys(
                    [str(x).lower() for x in (clause_candidate_ids or [])]
                    + [str(x).lower() for x in (candidate_ids or [])]))
                matched_entries = []
                for src in scope_subjects:
                    rec = self.measured.get(src)
                    if rec is None:
                        continue
                    fields = rec.delivered or rec.fields
                    for name, known in fields.items():
                        if not _field_owner_allows(rec, name, src):
                            continue
                        lowered = name.lower()
                        if ("candidate_spatial_relations" in lowered
                                or "prior_candidate_regions" in lowered):
                            continue
                        if role and not _field_matches_role(name, role):
                            continue
                        if scope_cids and not any(
                                (lowered.startswith(f"candidate_regions.{cid}.")
                                 or f".{cid}." in lowered
                                 or lowered.endswith(f".{cid}"))
                                for cid in scope_cids):
                            continue
                        cap = (PROBABILITY_TOLERANCE_CAP
                               if name.startswith("calibrated_likelihood.")
                               else METRIC_TOLERANCE_CAP)
                        if _matches(value, known, decimals, cap):
                            matched_entries.append((src, name, known))
                if matched_entries:
                    # Collapse canonical/per_source duplicates of the same
                    # candidate metric before deciding whether the reference
                    # is genuinely ambiguous.
                    resolved = {}
                    for src, name, known in matched_entries:
                        mcid = re.search(
                            r"candidate_regions\.(c\d+)\.", name.lower())
                        cid = mcid.group(1) if mcid else ""
                        short = name.split(".")[-1].lower()
                        resolved.setdefault((src, cid, short), name)
                    unique_sources = sorted({k[0] for k in resolved})
                    unique_candidates = sorted({k[1] for k in resolved if k[1]})
                    unique_refs = sorted(
                        f"{k[0]}:{k[1] or '-'}:{k[2]}" for k in resolved)
                    if len(unique_sources) > 1 or len(unique_candidates) > 1:
                        findings.append({
                            "kind": "ambiguous_attribution",
                            "severity": CANDIDATE,
                            "source": unique_sources[0],
                            "field": sorted(resolved.values())[0],
                            "value": value,
                            "sentence": clause[:220],
                            "why": (
                                f"{value:g} 在继承的专家/候选作用域内可匹配"
                                f" {unique_refs[:6]}；指代存在歧义，"
                                "按实际投递字段接受并记录审计"),
                        })
                    for src in unique_sources:
                        if src not in cited:
                            cited.append(src)
                    continue
            active_cand_ids = list(cand_ids)
            explicit_ids = [str(item).lower() for item in (
                clause_candidate_ids or [])]
            if cand_ids or explicit_ids:
                cand_pat = r"(?<![A-Za-z0-9])c(\d+)(?![A-Za-z0-9])"
                before_ids = ["c" + x.lower() for x in re.findall(
                    cand_pat, clause[:match.start()], re.I)]
                after_matches = list(re.finditer(
                    cand_pat, clause[match.end():], re.I))
                after_ids = ["c" + m.group(1).lower() for m in after_matches]
                if before_ids:
                    active_cand_ids = list(dict.fromkeys(before_ids))
                elif after_ids:
                    # A trailing candidate id belongs to this value only when
                    # no prior candidate context exists and no different
                    # expert is introduced between the number and that id.
                    keep_after = []
                    for m in after_matches:
                        between = clause[match.end():match.end() + m.start()]
                        other_named = [
                            source for source in _named_sources(
                                between, aliases, self.blocked_words)
                            if primary and source != primary]
                        explains_reference = bool(re.search(
                            r"(?:见|参见|参考|详见|来自|对应|针对|see\b|refer\b)",
                            between, re.I))
                        across_list_boundary = bool(re.search(
                            r"[，,；;]", between))
                        if (not other_named and not explains_reference
                                and not across_list_boundary):
                            keep_after.append("c" + m.group(1).lower())
                    if prior_candidate_ids:
                        # "可靠性 0.599）和 c2（…": the trailing candidate ID
                        # belongs to the next candidate, not this value.
                        active_cand_ids = [str(x).lower()
                                           for x in prior_candidate_ids]
                    elif keep_after:
                        active_cand_ids = list(dict.fromkeys(keep_after))
                    else:
                        active_cand_ids = []
                if primary is not None:
                    record = self.measured.get(primary)
                    if record is not None and active_cand_ids:
                        explicit_set = set(explicit_ids)
                        def _owns(cid: str) -> bool:
                            lowered_cid = cid.lower()
                            for name in record.fields:
                                lname = name.lower()
                                if (f"candidate_regions.{lowered_cid}." in lname
                                        or f".{lowered_cid}." in lname
                                        or lname.endswith(f".{lowered_cid}")):
                                    return True
                            return False
                        # Candidate context inherited from an earlier clause
                        # is only valid when this number's expert actually
                        # measured that candidate.  An explicit candidate in
                        # the current clause stays scoped even if invalid so
                        # wrong/nonexistent references are still reported.
                        active_cand_ids = [
                            cid for cid in active_cand_ids
                            if cid in explicit_set or _owns(cid)]
            finding = self._check_number(
                value, decimals, primary, subjects, strict, label, system_cue, clause,
                role=role, candidate_ids=active_cand_ids)
            if finding is not None:
                # §14.191: a clause naming several experts before/around one
                # number has no reliable single-owner binding when a supposed
                # cross-expert match is the only evidence.  Record that as an
                # explicit ambiguity (non-defect) instead of a confident
                # misattribution defect.  A single-expert clause or an
                # explicit candidate/field mismatch is unaffected.
                if finding.get("kind") in (
                        "misattributed_value", "misattributed_field"):
                    before_sources = {
                        src for pos, src in number_positions if pos <= match.start()}
                    after_sources = {
                        src for pos, src in number_positions if pos > match.start()}
                    if (len(before_sources) >= 2
                            or len(after_sources) >= 2):
                        finding = {
                            "kind": "ambiguous_attribution",
                            "source": finding.get("source"),
                            "field": finding.get("field"),
                            "severity": CANDIDATE,
                            "evidence_id": finding.get("evidence_id"),
                            "why": (
                                f"{value:g} 在同一分句中有多位专家出现，"
                                f"仅凭相邻文本无法唯一确定归属；记录为歧义，"
                                f"候选来源 {finding.get('source')} "
                                f"{finding.get('field') or ''}"),
                        }
                finding["value"] = value
                finding["sentence"] = clause.strip()[:220]
                findings.append(finding)
            elif primary is not None and primary not in cited:
                # Only a value that resolved cleanly is a *citation*: the
                # direction check is about reading a real measurement the
                # wrong way, and a fabricated number is already its own defect.
                cited.append(primary)
        return findings, cited

    def _check_number(self, value: float, decimals: int, primary: Optional[str],
                      subjects: Sequence[str], strict: bool, label: Optional[str],
                      system_cue: bool, clause: str = "", role: Optional[str] = None,
                      candidate_ids: Optional[Sequence[str]] = None) -> Optional[dict]:
        """
        Judge one number: it belongs to the *nearest* named expert first.

        A sentence may name several experts; letting any mentioned expert's
        fields license the value was still too loose — so the nearest mention
        is the owner, a match on another mentioned expert is `misattributed_
        value` naming it, and a match that exists only in an expert's prose is
        a candidate ("this is a calibration statistic, not a measurement of
        this image").
        """
        metric_cap = METRIC_TOLERANCE_CAP
        prob_cap = PROBABILITY_TOLERANCE_CAP
        wrong_field: Optional[Tuple[str, str]] = None
        text_only: Optional[str] = None
        cand_ids = [str(c).lower() for c in (candidate_ids or []) if c]
        # Global/whole-image score fields (TruFor raw_metric, PROBE score)
        # belong to the expert, not to whichever candidate happened to be
        # mentioned earlier in the same sentence.  Do not bind them to a
        # candidate ID.
        effective_cand_ids = [] if role in ("score", "threshold") else cand_ids

        def _claim_field_allowed(field_name: str) -> bool:
            if primary is not None and not _field_owner_allows(
                    self.measured.get(primary), field_name, primary):
                return False
            if role and not _field_matches_role(field_name, role):
                return False
            if role == "area" and not _area_field_allowed_for_clause(
                    field_name, clause):
                return False
            if effective_cand_ids:
                lowered = field_name.lower()
                if not any(
                        f"candidate_regions.{cid}." in lowered
                        or f".{cid}." in lowered
                        or lowered.endswith(f".{cid}")
                        for cid in effective_cand_ids):
                    return False
            return True

        if primary is not None:
            record = self.measured[primary]
            if strict:
                swapped: Optional[str] = None
                for name, known in record.probability_fields().items():
                    if not _matches(value, known, decimals, prob_cap):
                        continue
                    if _field_allowed(name, label):
                        return None
                    # Right number, wrong class: the token says this value is
                    # P(Real) and the sentence calls it P(Fake).
                    swapped = swapped or name
                if swapped is not None:
                    wrong_field = wrong_field or (primary, swapped)
                if system_cue and _matches_any(self.system_values, value, decimals, prob_cap):
                    return None
                for name, known in record.metric_fields().items():
                    if _matches(value, known, decimals, metric_cap):
                        wrong_field = wrong_field or (primary, name)
                if wrong_field is None:
                    if _names_its_own_submetric(record, clause, value, decimals):
                        return None
                    if _matches_any(record.text_values, value, decimals, metric_cap):
                        text_only = primary
            else:
                restricted = bool(role or effective_cand_ids)
                delivered_allowed = [
                    known for name, known in self._owned_field_pairs(
                        primary, delivered=True)
                    if not restricted or _claim_field_allowed(name)]
                if _matches_any(delivered_allowed, value, decimals, metric_cap):
                    return None
                if restricted:
                    # The value may correspond to a real delivered field, but
                    # to a different candidate/role than the sentence claims.
                    wrong_field_match = None
                    wrong_cand_match = None
                    for name, known in record.delivered.items():
                        if not _field_owner_allows(record, name, primary):
                            continue
                        if not _matches(value, known, decimals, metric_cap):
                            continue
                        lowered = name.lower()
                        same_candidate = (not effective_cand_ids) or any(
                            f"candidate_regions.{cid}." in lowered
                            or f".{cid}." in lowered
                            or lowered.endswith(f".{cid}")
                            for cid in effective_cand_ids)
                        same_role = (not role) or _field_matches_role(name, role)
                        if same_candidate and not same_role:
                            wrong_field_match = wrong_field_match or (primary, name)
                        elif same_role and not same_candidate:
                            wrong_cand_match = wrong_cand_match or (primary, name)
                        elif not same_candidate and not same_role:
                            wrong_cand_match = wrong_cand_match or (primary, name)
                    if wrong_field_match is not None:
                        source, name = wrong_field_match
                        return {
                            "kind": "misattributed_field", "source": source,
                            "field": name, "severity": DEFECT,
                            "evidence_id": record.evidence_id,
                            "why": (f"{value:g} 是 {source} 的 {name}，不是句子所称的"
                                    f" {role or '字段'}"),
                        }
                    if wrong_cand_match is not None:
                        source, name = wrong_cand_match
                        return {
                            "kind": "misattributed_value", "source": source,
                            "field": name, "severity": DEFECT,
                            "evidence_id": record.evidence_id,
                            "why": (f"{value:g} 属于 {source} 的 {name}，"
                                    f"不属于句子所指的候选 {','.join(effective_cand_ids) or '—'}"),
                        }
                # 数值对得上，但对的是**没投递给它**的字段（阶段 4.3）：
                # 典型是 noise 的 raw_metric 与 strength 方向不同、量纲不同，
                # 引用另一个字段的数值等于在讨论一个它没见过的量。
                for name, known in record.fields.items():
                    if name in record.delivered:
                        continue
                    if not _field_owner_allows(record, name, primary):
                        continue
                    if restricted and not _claim_field_allowed(name):
                        continue
                    if _matches(value, known, decimals, metric_cap):
                        return {
                            "kind": "undelivered_field_reference", "source": primary,
                            "field": name, "severity": DEFECT,
                            "evidence_id": record.evidence_id,
                            "why": (f"{value:g} 是 {primary} 的 {name}，但本轮只向模型"
                                    f"投递了 {sorted(record.delivered) or ['（未投递）']}；"
                                    "引用未被投递的字段不能算忠实引用"),
                        }
                allowed_fields = [
                    known for name, known in self._owned_field_pairs(primary)
                    if not restricted or _claim_field_allowed(name)]
                if _matches_any(allowed_fields, value, decimals, metric_cap):
                    return None
                if system_cue and _matches_any(self.system_values, value, decimals, metric_cap):
                    return None
                if _names_its_own_submetric(record, clause, value, decimals):
                    return None
                if not restricted and _matches_any(record.text_values, value, decimals, metric_cap):
                    text_only = primary

        if wrong_field is not None:
            source, name = wrong_field
            if name.startswith("calibrated_likelihood."):
                why = (f"{value:g} 是 {source} 的 {name}，句子把它说成了另一种概率"
                       "（方向被说反）")
            else:
                why = (f"{value:g} 是 {source} 的 {name}（原始度量），"
                       "不是该专家的校准概率，句子把它说成了概率")
            return {
                "kind": "misattributed_field", "source": source,
                "field": name, "severity": DEFECT,
                "evidence_id": self.measured[source].evidence_id,
                "why": why,
            }
        for other in subjects:
            if other == primary:
                continue
            record = self.measured[other]
            for name, known in record.fields.items():
                if not _field_owner_allows(record, name, other):
                    continue
                if _matches(value, known, decimals,
                            prob_cap if name.startswith("calibrated_likelihood.") else metric_cap):
                    return {
                        "kind": "misattributed_value", "source": other,
                        "field": name, "severity": DEFECT,
                        "evidence_id": record.evidence_id,
                        "why": (f"{value:g} 是 {other} 的 {name}，"
                                "不属于句子最近提到的专家"),
                    }
        for other, record in self.measured.items():
            if other in subjects:
                continue
            for name, known in record.fields.items():
                if not _field_owner_allows(record, name, other):
                    continue
                if _matches(value, known, decimals,
                            prob_cap if name.startswith("calibrated_likelihood.") else metric_cap):
                    return {
                        "kind": "misattributed_value", "source": other,
                        "field": name, "severity": DEFECT,
                        "evidence_id": record.evidence_id,
                        "why": (f"{value:g} 是 {other} 的 {name}，"
                                "不属于句子提到的专家"),
                    }
        if text_only is not None:
            return {
                "kind": "text_value_as_measurement", "source": text_only,
                "severity": CANDIDATE,
                "evidence_id": self.measured[text_only].evidence_id,
                "why": (f"{value:g} 只出现在 {text_only} 的自由文本里"
                        "（可能是校准统计或阈值），不能据此断言它是本图的测量；交人工裁决"),
            }
        return {
            "kind": "fabricated_value", "severity": DEFECT,
            "why": "句子给出的数值在本会话的任何 token 中都不存在",
        }

    def _skipped_as_new(self, clause: str, sources: Sequence[str]) -> List[dict]:
        lowered = clause.lower()
        if not self.skipped:
            return []
        if not any(word in lowered for word in ("再次", "重新", "又一次", "新的测量", "再次测量")):
            return []
        if any(marker in lowered for marker in ("没有再次", "未再次", "没有重新", "未重新",
                                               "并未再次", "不曾再", "不再")):
            return []
        findings = []
        for source in self.skipped:
            if source not in sources:
                continue
            findings.append({
                "kind": "skipped_request_as_new_evidence", "source": source,
                "severity": DEFECT, "sentence": clause[:220],
                "why": "该专家的重复请求被跳过，句子里却当成了一次新的测量",
            })
        return findings


def _words_for(source: str, aliases=None) -> List[str]:
    """Static Chinese/English aliases plus this session's call IDs."""
    words = list(SOURCE_WORDS.get(source, ()))
    for word in (aliases or {}).get(source, ()):
        if str(word).lower() not in {item.lower() for item in words}:
            words.append(str(word).lower())
    return words


def _all_sources(aliases=None) -> List[str]:
    return list(dict.fromkeys(list(SOURCE_WORDS) + list((aliases or {}).keys())))


def _claimed_aliases(aliases=None) -> Dict[str, str]:
    """A call ID explicitly bound to one source wins over others' static words."""
    claimed: Dict[str, str] = {}
    for source, words in (aliases or {}).items():
        for word in words:
            claimed[str(word).lower()] = source
    return claimed


def _effective_words(source: str, aliases=None,
                     blocked_words=None) -> List[str]:
    claimed = _claimed_aliases(aliases)
    blocked = set(blocked_words or ())
    words = []
    for word in _words_for(source, aliases):
        owner = claimed.get(str(word).lower())
        if owner is not None and owner != source:
            continue
        if word.lower() in blocked:
            continue
        words.append(word)
    return words


_GENERIC_LOCAL_ALIASES = frozenset({
    "局部编辑", "局部篡改", "局部操作", "局部操纵", "局部定位",
})


def _named_sources(clause: str, aliases=None,
                   blocked_words=None) -> List[str]:
    lowered = clause.lower()
    matched_sources: List[str] = []
    for source in _all_sources(aliases):
        for word in _effective_words(source, aliases, blocked_words):
            start = lowered.find(word)
            while start != -1:
                if source == "trufor_expert" and word in _GENERIC_LOCAL_ALIASES:
                    after = lowered[start + len(word):
                                    start + len(word) + 12]
                    if not re.match(
                            r"\s*(?:专家|工具|检测器|检测|分数|模型|结果|测量)",
                            after):
                        start = lowered.find(word, start + 1)
                        continue
                if source not in matched_sources:
                    matched_sources.append(source)
                break
            if source in matched_sources:
                break
    return matched_sources


# §14.163: a measured quantity can be stated through a standard comparison
# ("响应未达强候选标准（0.533418）").  This is a claim about the measured
# value, not a threshold declaration; the numeric evidence check must run.
_COMPARED_MEASUREMENT = re.compile(
    r"(?:响应|可靠性|分数|得分|指标|水平|数值|值)[^。；;，,]{0,18}?"
    r"(?:未达(?:到)?|未及|达不到|不足|低于|高于|超过|不符合|不满足|"
    r"达到|满足|符合|接近)[^。；;，,]{0,18}?(?:[（(]\s*|为|是|=)?\s*\d")


# §14.178: a measured value is often written without a Chinese result verb
# ("当前区域响应0.826", "可靠性0.60") or in English ("response is 0.90",
# "measured response 0.75", "detection result is 0.90").  These patterns only
# make the clause a *claim*; the threshold/measurement split and the value
# binding still decide whether it passes.
_METRIC_VALUE_CLAIM = re.compile(
    r"(?:区域平均响应|区域响应|平均响应|自有区域响应|异常响应|响应强度|响应值|"
    r"响应|同区可靠性|可靠性|reliability|response|score|result|measurement|"
    r"reading|分数|得分|指标|"
    # Area coverage values are measurements too, even without "为/是"
    # ("覆盖图像22.2%", "面积占比30.2%").  The role/unit check still decides
    # which area field (fraction/percent/high-response fraction) is meant.
    r"覆盖(?:图像|画面|整图|全图|面积)|占(?:全图|画面|图像|整图|面积)|"
    r"面积占比|面积比例|面积分数|面积百分比|热区面积|高响应像素占比|"
    r"高响应面积|高响应占比|像素占比|area_fraction|area_percent|"
    r"high_response_fraction)"
    r"\s*(?:(?:为|是|约|≈|=|:|：|is|are|was|were|reached|reaches?|"
    r"equals?|equaled|measured|measures?|stood\s+at|stands\s+at)\s*)?"
    r"(?:约|≈|about\s+|approximately\s+|around\s+)?\s*\d|"
    # Compact summary forms inside a parenthesized list:
    # "区域响应中等，最高 0.621，同区可靠性最高 0.621".
    r"(?:区域响应|响应|同区可靠性|可靠性|response|reliability|分数|得分|"
    r"score)[^。；;\n\d]{0,18}?"
    r"(?:最高|最低|最高值|最低值|(?<!平)均|约|为|是|达到|达|中等|偏高|偏低)"
    r"\s*(?:约|≈)?\s*\d", re.I)
# A symbolic measurement comparison only becomes a claim when the clause also
# identifies an actual observation context (tested/measured/candidate/current
# region).  A symbol in a rule definition ("自有区域响应≥0.75") stays a rule
# citation and must not make an unmeasured expert look like a fabricated claim.
_SYMBOLIC_MEASUREMENT_CLAIM = re.compile(
    r"(?:实测|测得|实际测量|measured|该区域|当前区域|此区域|本区域|"
    r"current\s+region|this\s+region|(?<![A-Za-z0-9])c\d+(?![A-Za-z0-9]))"
    r".{0,80}?(?:响应|可靠性|response|reliability|mean_response|score|"
    r"分数|得分)[^，,。；;]{0,16}?(?:≥|>=|＞=|>|≤|<=|＜=|＜|<)\s*\d",
    re.I)
_ENGLISH_CLAIM = re.compile(
    r"\b(?:measured|measures?|reported|reports?|returned|returns?|"
    r"shows?|showed|indicates?|indicated|yields?|yielded|gives?|gave|"
    r"reached|reaches?|equals?|equaled|stood\s+at|stands\s+at|"
    r"results?\s+(?:is|are|was|were|shows?|of)|"
    r"detection\s+result)\b", re.I)
_ENGLISH_ASSIGNMENT = re.compile(
    r"\b(?:is|are|was|were|equals?)\s+(?:about\s+|approximately\s+|"
    r"around\s+|~\s*|≈\s*)?\d", re.I)
# §14.191: a terse report fragment such as "PROBE 0.7546" or
# "PROBE（0.7546）" states an expert's value without a result verb.  Before
# this, such numbers were skipped entirely; the same fragment beside a merged
# candidate then escaped source checks.  Rule thresholds/coordinates are still
# filtered inside _numbers_in by the existing threshold/quantifier helpers.
_BARE_EXPERT_VALUE = re.compile(
    r"(?<![A-Za-z0-9])(?:probe|trufor|pim|cat[-_ ]?net|npr)"
    r"(?:[_ ]?expert)?(?![A-Za-z0-9])"
    r"(?:\s*(?:候选|c\d+))?"
    r"\s*(?:响应|分数|得分|可靠性|response|reliability|score|raw_metric)?"
    r"\s*[（(:：=~≈约]?\s*\d", re.I)
_GENERIC_MEASUREMENT_CUE = re.compile(
    r"(?:专家|工具|检测器|模型|检测结果|测量结果|区域响应|平均响应|响应|"
    r"可靠性|分数|得分|覆盖图像|覆盖画面|面积占比|面积比例|面积分数|"
    r"面积百分比|热区面积|高响应像素占比|像素占比|area_fraction|"
    r"area_percent|high_response_fraction|"
    r"expert|tool|detector|response|reliability|score|"
    r"result|measurement|reading)", re.I)


_STATUS_ONLY_CLAUSE_RE = re.compile(
    r"(?:尚未|未|没有|并未|暂未|还没|还没有|无法|不能)\s*(?:被)?\s*"
    r"(?:进行|完成|做|取得|获得|调用|执行|使用|测量|检查|分析)"
    r"|(?:不可用|执行失败|调用失败|尚未就绪|未就绪|"
    r"尚未测量|未测量|尚未调用|未调用)",
    re.I)
# §14.199.9 KI-14199.8-01: availability / capability / hypothetical wording
# about an expert is not a claim that this session received its measurement.
# The helpers below distinguish those meta statements from real result claims
# ("PIM 返回了低响应", "PIM 未发现异常", "PIM 的热图显示…", "PIM 的响应为…").
_TOOL_RESULT_CLAIM_RE = re.compile(
    r"(?:返回了|给出了|输出了|显示了|显示出|热图显示|结果显示|"
    r"表明|说明|指出|测得|检测到|未发现|没有发现|发现异常|"
    r"复现|阴性|阳性|"
    r"(?:未|没有|并未|无)[^。；;\n，,]{0,8}"
    r"(?:编辑|篡改|异常|响应|证据|支持|佐证)|"
    r"响应\s*(?:为|是|低于|高于|达到|未达|约|在|>|<|≥|≤)|"
    r"结果\s*(?:为|是|显示)|"
    r"(?:分数|得分|响应|可靠性)\s*(?:为|是|=|[:：])?\s*\d|得分为|"
    r"可靠性\s*(?:为|是)|原始分数|读数|"
    r"支持\s*(?:局部|整体)?\s*(?:编辑|篡改|Fake|Real))", re.I)
_TOOL_CAPABILITY_RE = re.compile(
    r"(?:(?:仅|只)\s*(?:能|会)?\s*(?:返回|提供|输出|给出|是|有)\s*"
    r"(?:异常)?(?:热图|热力图|异常图|局部图|区域图|"
    r"图级分数|图级得分|图像级分数|整图分数|map)|"
    r"(?:仅|只)\s*(?:返回|提供|输出|给出)[^。；;\n，,]{0,20}?"
    r"(?:热图|热力图|异常图|局部图|区域图|图级分数|图级得分|"
    r"图像级分数|整图分数|map)|"
    r"(?:不|无法|不能)\s*(?:提供|返回|输出|给出)\s*[^。；;\n，,]{0,20}?"
    r"(?:图级分数|图级得分|图像级分数|可靠性图|整图分数|置信度图|"
    r"局部热图|局部定位|区域定位)|"
    r"(?:没有|无)\s*(?:图级分数|图级得分|图像级分数|可靠性图|整图分数|"
    r"置信度图|局部热图))", re.I)
_TOOL_AVAILABILITY_RE = re.compile(
    r"(?:(?:仍可|仍能|尚可|当前可|目前可|可以|可|能够)\s*"
    r"(?:用于|供|进行|被)?\s*(?:调用|使用|复核|补测|检查|检测|验证)|"
    r"(?:仍|尚|当前|目前|现在)?\s*(?:可调用|可用|可复核|可补测))", re.I)
_RECORD_META_RE = re.compile(
    r"^[\"'“]?\s*(?:已?执行记录|执行记录|工具状态|当前工具状态|状态记录|"
    r"系统记录|记录)\s*(?:显示|表明|指出|写明|确认)?\s*"
    r"[^。；;\n]{0,48}$", re.I)
_CONDITIONAL_MARKER_RE = re.compile(
    r"(?:如果|若(?!干)|假如|倘若|假设|假定|一旦|若是|要是|即使|即便|"
    r"纵然|哪怕|就算|尽管|万一)", re.I)
_CONDITIONAL_SUFFIX_RE = re.compile(
    r"(?:时|的时候|之时|的话)\s*[。.!！?？]*\s*$")


def _is_tool_capability_clause(clause: str) -> bool:
    text = clause or ""
    if _TOOL_RESULT_CLAIM_RE.search(text):
        return False
    return bool(_TOOL_CAPABILITY_RE.search(text))


def _is_tool_availability_clause(clause: str) -> bool:
    text = clause or ""
    if _TOOL_RESULT_CLAIM_RE.search(text):
        return False
    return bool(_TOOL_AVAILABILITY_RE.search(text))


def _is_record_meta_clause(clause: str) -> bool:
    text = (clause or "").strip()
    if not _RECORD_META_RE.match(text):
        return False
    return not bool(_TOOL_RESULT_CLAIM_RE.search(text))


def _is_conditional_clause(clause: str, *, include_suffix: bool = True) -> bool:
    text = clause or ""
    if CONDITIONAL_HYPOTHESIS.search(text):
        return True
    if _CONDITIONAL_MARKER_RE.search(text):
        return True
    if include_suffix and _CONDITIONAL_SUFFIX_RE.search(text):
        return True
    return False


def _non_claim_context(clause: str) -> Optional[str]:
    """Classify a non-claim clause for expert-subject propagation.

    Returns one of conditional / capability / availability / status or None.
    Conditional clauses never lend their expert to the following independent
    clause; status/availability/capability mentions retain the expert only as
    anaphoric referent (``PIM 尚未调用，其响应为…`` still fails as a result
    claim, while ``PIM 仅提供异常热图`` is a capability statement).
    """
    text = clause or ""
    if _is_conditional_clause(text, include_suffix=True):
        return "conditional"
    if _is_tool_capability_clause(text):
        return "capability"
    if _is_tool_availability_clause(text) or _is_record_meta_clause(text):
        return "availability"
    if _is_non_execution_status_clause(text):
        return "status"
    return None
# An explicit anaphoric reference can still bind a following result clause to
# the expert named in the preceding non-execution status clause
# (“PIM 尚未调用，其检测结果为阴性”).
_STATUS_ANAPHORA_RE = re.compile(
    r"(?:其|该(?:专家|工具|检测器|热图|异常图|异常热图|检测结果|测量结果|"
    r"结果|响应|输出)|此(?:专家|工具|热图|异常图|结果|响应)|"
    r"上述(?:专家|工具|热图|结果|响应)|这个(?:专家|工具|热图|结果|响应)|"
    r"(?:该|此|这个)?(?:热图|异常图|异常热图)(?:显示|表明|指出|结果|响应|为|是)|"
    r"(?:结果|响应|输出)(?:显示|表明|指出|为|是)|它们?|they\b|it\b)", re.I)
# A status clause can be followed by a contrast/result clause that still has
# the same expert as its subject ("PIM 尚未调用，但返回了低响应").  This is a
# concrete fabricated result, not an independent visual judgment, so it must
# remain checkable.  Deliberately narrower than _TOOL_RESULT_CLAIM_RE: generic
# "表明/说明" judgments after an unmeasured status keep the historical
# non-binding behavior.
_STATUS_CONTINUATION_RESULT_RE = re.compile(
    r"(?:返回了|给出了|输出了|显示了|显示出|热图显示|结果显示|检测到|测得|"
    r"未发现|没有发现|发现异常|复现了?|阴性|阳性|"
    r"响应\s*(?:为|是|低于|高于|达到|未达|在|>|<|≥|≤)|"
    r"结果\s*(?:为|是|显示)|分数\s*(?:为|是)|得分为|"
    r"可靠性\s*(?:为|是)|"
    r"支持\s*(?:局部|整体)?\s*(?:编辑|篡改|Fake|Real))", re.I)
_ACTUAL_CONTRAST_RE = re.compile(
    r"(?:但|但是|然而|不过|可是|却|实际上|实际|事实上|结果实际)", re.I)
_FUTURE_PLAN_RE = re.compile(
    r"(?:将会?|将|会|可以?|可能|能够|应当?|需要|建议|打算|计划|准备)"
    r"(?:同时|也|还|再)?\s*"
    r"(?:结合|根据|依据|参考|利用|使用|进行|调用|判断|评估|检查|"
    r"核查|验证|分析|比对|比较|发现|提供|给出|显示|返回|输出|定位|"
    r"作为|帮助|用于|补充|揭示|确认)|"
    r"(?:其|该|此)?返回的[^。；;\n]{0,32}?"
    r"(?:可|将|能|会)(?:提供|给出|显示|返回|输出|帮助|用于|补充|定位)",
    re.I)
_DONE_RESULT_RE = re.compile(
    r"(?:返回了|给出了|输出了|显示了|显示出|检测到|测得|未发现|"
    r"没有发现|发现异常|阴性|阳性|响应\s*(?:为|是|低于|高于|达到|未达)|"
    r"结果\s*(?:为|是|显示)|分数\s*(?:为|是)|可靠性\s*(?:为|是))", re.I)


def _is_future_plan_clause(clause: str) -> bool:
    """Plan/future wording about what a tool would provide is not a result."""
    text = clause or ""
    return bool(_FUTURE_PLAN_RE.search(text)
                and not _DONE_RESULT_RE.search(text))


def _has_mixed_status_result(clause: str) -> bool:
    """Whether one unpunctuated clause contains status + a real result claim.

    Example: "PIM 尚未调用但返回了低响应" used to be exempted merely because
    the status marker 尚未调用 appeared anywhere in the clause.
    """
    text = clause or ""
    status = _STATUS_ONLY_CLAUSE_RE.search(text)
    if not status:
        return False
    tail = text[status.end():]
    if _STATUS_CONTINUATION_RESULT_RE.search(tail):
        return True
    return bool(_ACTUAL_CONTRAST_RE.search(tail)
                and _STATUS_CONTINUATION_RESULT_RE.search(text))


# Coordinated negative/positive expert result wording ("检测结果均为阴性",
# "均未发现异常") is still a result claim about the named experts.
_RESULT_STATE_CLAIM_RE = re.compile(
    r"(?:结果(?:均|都)?\s*(?:为|是)\s*(?:阴性|阳性|正常|异常)|"
    r"(?:均|都)?\s*(?:未|没有|并未|无)\s*(?:发现|检测到|检出|复现|观察到)"
    r"\s*(?:明显)?异常)", re.I)
_CONDITIONAL_CLAUSE_PREFIX_RE = re.compile(
    r"(?:^|[，,；;。])\s*(?:若|如果|假如|倘若|假设|假定|即使|即便|一旦|"
    r"当(?!前))")
_CONDITIONAL_CLAUSE_SUFFIX_RE = re.compile(r"^\s*(?:时|的时候|之时|的话|则|就|即)")


def _is_non_execution_status_clause(clause: str) -> bool:
    """Whether a clause only declares that a tool was not run/measured.

    §14.199.5: such a clause can name an expert, but it is a status report,
    not a result claim.  Its expert names must not become the inherited
    subject of a later independent visual/evidence judgment in the same
    sentence (e.g. “trufor/pim 尚未测量……且无视觉或证据表明存在局部编辑”).
    Explicit result clauses naming the expert remain subject to the normal
    fabricated_expert_result check.
    """
    text = clause or ""
    return bool(_STATUS_ONLY_CLAUSE_RE.search(text))


def _has_result_verb(clause: str, lowered: str) -> bool:
    """Whether a result verb asserts a result (not "其返回的分数" noun)."""
    for verb in RESULT_VERBS:
        start = 0
        while True:
            idx = lowered.find(verb, start)
            if idx < 0:
                break
            if verb == "返回" and lowered.startswith("返回的", idx):
                start = idx + len(verb)
                continue
            return True
    return False


def _is_claim(clause: str) -> bool:
    """A statement about a measurement — including a *negative* one."""
    lowered = clause.lower()
    result_state = _RESULT_STATE_CLAIM_RE.search(lowered)
    if result_state and (
            _CONDITIONAL_CLAUSE_PREFIX_RE.search(
                lowered[:result_state.start()])
            or _CONDITIONAL_CLAUSE_SUFFIX_RE.match(
                lowered[result_state.end():])):
        result_state = None
    if (not _has_result_verb(clause, lowered)
            and not result_state
            and not ASSIGNMENT.search(clause) and not CUE_VALUE.search(lowered)
            and not _COMPARED_MEASUREMENT.search(clause)
            and not _METRIC_VALUE_CLAIM.search(clause)
            and not _SYMBOLIC_MEASUREMENT_CLAIM.search(clause)
            and not _ENGLISH_CLAIM.search(clause)
            and not _ENGLISH_ASSIGNMENT.search(clause)
            and not _BARE_EXPERT_VALUE.search(clause)):
        return False
    # A conditional/hypothetical clause ("若 pim 返回……", "如果……", "即使…")
    # is a plan or counterfactual, not a claim about an actual measured result.
    if CONDITIONAL_HYPOTHESIS.search(clause):
        return False
    if _is_conditional_clause(clause, include_suffix=False):
        return False
    # Availability / capability / execution-record meta statements describe
    # what a tool can do or whether it can still be called; they do not claim
    # that this session already received its result (KI-14199.8-01).
    if (_is_tool_capability_clause(clause)
            or _is_tool_availability_clause(clause)
            or _is_record_meta_clause(clause)):
        return False
    if _is_future_plan_clause(clause):
        return False
    if any(marker in lowered for marker in NON_EXECUTION_MARKERS):
        if not _has_mixed_status_result(clause):
            return False
    if any(marker in lowered for marker in NON_EXECUTION_EXTRA):
        # Only absence/plan wording; keep a concrete past assertion with a
        # value (e.g. "PIM 返回了高响应区域 [..]") or a mixed status+result
        # clause checkable.
        if (not _has_mixed_status_result(clause)
                and not re.search(
                    r"(?:已|已经|实际|确定|确实)(?:返回|给出|显示|测得|得到)",
                    lowered)):
            return False
    return (not NON_EXECUTION_PATTERN.search(lowered)
            or _has_mixed_status_result(clause))


# §14.163: phrase-level role patterns.  Role inference looks at the local
# coordinated sub-clause and prefers the cue directly before the number.
_ROLE_PATTERNS = {
    # §14.199.4: historical validation performance is delivered as structured
    # metadata (`score.measured_performance.*`, e.g. AUROC) and is *not* a
    # measurement of the current image.  Keep it a distinct role so a truthful
    # historical citation is accepted while "图级异常分数 0.986" is not.
    "historical_performance": re.compile(
        r"(?:\bauroc\b|\bauc\b|measured_performance|历史性能|历史验证|"
        r"验证集(?:上)?(?:的)?(?:auroc|auc|性能|表现)|"
        r"independent\s+validation|validation\s+(?:auroc|auc|performance))",
        re.I),
    "threshold": re.compile(
        r"(判定阈值|诊断阈值|阈值|门槛|标准|强档|强候选|规则要求|要求|"
        r"strong[- ]candidate|strong\s+threshold|candidate\s+threshold|"
        r"standard|requirement|criteria|threshold|cutoff)", re.I),
    "area": re.compile(
        r"(?:覆盖(?:图像|画面|整图|全图|区域|范围|面积|部分)|"
        r"覆盖了?(?:图像|画面|全图|整图)|"
        r"占(?:全图|画面|图像|整图|整幅|区域面积)|"
        r"面积占比|面积比例|面积分数|面积百分比|面积|占比|比例|百分比|"
        r"高响应像素(?:占比|比例|百分比|覆盖率)|像素占比|"
        r"(?:响应|异常|高响应|编辑|局部|候选|热区)区域"
        r"[^，。；;\n]{0,16}?(?:极小|很小|较小|小|大|仅覆盖|只覆盖|覆盖|占|面积)|"
        r"热区面积|热区范围|"
        r"area_percent|area_fraction|high_response_fraction|"
        r"(?<![A-Za-z])area(?![A-Za-z])|高响应面积|高响应占比)", re.I),
    "overlap": re.compile(
        r"(重叠|交集|(?<![A-Za-z])iou(?![A-Za-z])|overlap(?:ping)?|"
        r"mask_iou|merge_iou)", re.I),
    "reliability": re.compile(
        r"(同区可靠性|可靠性|reliability|同区可靠|"
        r"置信度(?!\s*(?:的)?\s*(?:AI\s*生成|生成|伪造|fake)?\s*概率)|"
        r"confidence(?!\s*(?:of\s+)?(?:ai\s+generation|generation|fake)?\s*"
        r"probabilit))", re.I),
    "pixels": re.compile(r"(像素|pixels|\bpx\b)", re.I),
    "response": re.compile(
        r"(区域平均响应|平均响应|异常响应|高响应(?:强度|值)?(?![像素占比面积区域])|"
        r"响应强度|响应值|响应(?!区域|面积|像素|占比|覆盖|范围|大小)|"
        r"response|峰值|peak|均值|mean)", re.I),
    "score": re.compile(
        r"(局部异常分数|局部篡改检测分数|异常分数|检测分数|原始分数|"
        r"原始度量|分数|得分|分值|高分|低分|raw_metric|图级|score|读数|"
        r"result|reading)", re.I),
}
_SUB_CLAUSE_BOUNDARY = re.compile(r"(?:且|并且|同时|而|但是|但|以及|；|;)")


def _number_subclause(clause: str, match) -> Tuple[str, int, int]:
    """Return (subclause, number_start, number_end) relative to subclause.

    Coordinated descriptions such as "响应中等（0.52555）且可靠性中等
    （0.448697）" bind each number to its own coordinated clause instead of
    letting the nearest keyword from the other half steal the role.
    """
    text = clause or ""
    start = 0
    end = len(text)
    for boundary in _SUB_CLAUSE_BOUNDARY.finditer(text):
        if boundary.end() <= match.start():
            start = boundary.end()
        elif boundary.start() >= match.end():
            end = boundary.start()
            break
    sub = text[start:end]
    return sub, match.start() - start, match.end() - start


def _subclause_bounds(clause: str, match) -> Tuple[int, int]:
    """Character span of the coordinated sub-clause containing ``match``.

    Same boundaries as ``_number_subclause`` (且/并且/同时/而/但是/但/以及/；/;),
    expressed in original-clause offsets so expert mentions in a *later*
    coordinated sub-clause cannot capture an earlier number (§14.199.4 NSF-03:
    “整图AI生成概率低（0.055）且局部TruFor无强异常响应”).
    """
    text = clause or ""
    start = 0
    end = len(text)
    for boundary in _SUB_CLAUSE_BOUNDARY.finditer(text):
        if boundary.end() <= match.start():
            start = boundary.end()
        elif boundary.start() >= match.end():
            end = boundary.start()
            break
    return start, end


def _number_field_role(clause: str, match) -> Optional[str]:
    """Infer the field category the number is bound to in its sub-clause.

    §14.163 fixes the nearest-keyword-over-whole-clause heuristic:
      * split coordinated sub-clauses (且/并且/同时/而/但);
      * treat an explicit immediately preceding threshold word as "threshold";
      * use percent + area wording ("约占画面12%") as "area" even when
        "高响应" appears before it;
      * prefer the nearest cue BEFORE the number; use a trailing cue only when
        no preceding cue exists in the sub-clause (so "0.0950 且响应区域"
        and "0.0315 且无高响应候选" cannot steal the role).
    """
    sub, n_start, n_end = _number_subclause(clause, match)
    if not sub:
        return None
    # "面积分数" contains the substring "分数"; it is an area fraction, not
    # a score.  Mask it with same-length text so positions stay valid and the
    # area cue wins over the score substring (F17-07).
    role_sub = re.sub(r"面积分数", "面积　　", sub)
    before = role_sub[:n_start]
    after = role_sub[n_end:]
    # 1) Explicit threshold citation/assignment directly before number.
    if _explicit_threshold_citation_before(before):
        return "threshold"
    # 2) Percent with area wording anywhere in the sub-clause is an area
    # fraction (e.g. "高响应区域约占画面12%").
    if match.group("pct") and _ROLE_PATTERNS["area"].search(sub):
        return "area"
    # 3) Collect nearest preceding and trailing cues in this sub-clause.
    best_pre = None
    best_post = None
    for order, (role, pattern) in enumerate(_ROLE_PATTERNS.items()):
        for m in pattern.finditer(role_sub):
            if m.end() <= n_start:
                if role == "threshold" and _compared_standard_cue(role_sub, m):
                    continue
                if (role == "threshold" and re.search(
                        r"(响应|response|可靠性|reliability|分数|得分|score)",
                        role_sub[:m.start()], re.I)):
                    # "响应接近阈值（0.580）": the number is the measured
                    # response being compared, not a separate threshold.
                    continue
                distance = n_start - m.end()
                key = (distance, order)
                if best_pre is None or key < best_pre[0]:
                    best_pre = (key, role)
            elif m.start() >= n_end:
                between = sub[n_end:m.start()]
                if role == "threshold" and re.search(
                        r"(?:低于|高于|超过|未达|不足|小于|大于|符合|接近|"
                        r"below|above|under|over|less\s+than|greater\s+than)",
                        between, re.I):
                    # "概率 0.251（低于其诊断阈值 0.5）": the threshold word
                    # compares the already-measured value; it does not make
                    # that value a rule threshold (0.5 is handled by the
                    # threshold-reference check).
                    continue
                distance = m.start() - n_end
                key = (distance, order)
                if best_post is None or key < best_post[0]:
                    best_post = (key, role)
    if best_pre is not None:
        # "异常图和可靠性图均显示强响应（0.989，0.923）": the second value
        # in a comma list shares the trailing cue; do not force the first
        # cue's role onto it.  Leave role unset so candidate/field matching
        # can resolve the actual field (e.g. reliability) without a false
        # misattributed_field claim.
        if best_pre[1] in ("response", "reliability") and re.search(
                r"\d(?:[eE][+-]?\d+)?\s*[^，,、]{0,12}[，,、]\s*$",
                sub[:n_start]):
            return None
        if best_pre[1] == "response":
            rel_hits = list(_ROLE_PATTERNS["reliability"].finditer(
                role_sub[:n_start]))
            if rel_hits and not re.search(
                    r"(响应|response|mean_response|峰值|peak)",
                    role_sub[:n_start], re.I):
                # "同区可靠性均值为 0.400": 均值 belongs to 可靠性.
                return "reliability"
        return best_pre[1]
    if best_post is not None and best_post[0][0] <= 16:
        return best_post[1]
    return None


def _number_is_quoted_text(clause: str, match) -> bool:
    """Whether a bare long integer is quoted content (digits/text), not a score.

    Example: 手写数字“31803055”.  Decimal scores in quotes are still checked.
    """
    literal = match.group("num") or ""
    if "." in literal or match.group("pct"):
        return False
    if len(literal) < 4:
        return False
    before = clause[:match.start()]
    after = clause[match.end():]
    pairs = (("“", "”"), ("‘", "’"), ('"', '"'), ("「", "」"))
    for left, right in pairs:
        if before.rstrip().endswith(left) or left in before[-(len(literal) + 2):]:
            # Quoted if the nearest quote on the left is not closed before us.
            lcount = before.count(left)
            rcount = before.count(right)
            if lcount > rcount:
                # ensure closing quote appears right after literal
                return after.lstrip().startswith(right)
    return False


def _number_is_quantifier(clause: str, match) -> bool:
    """Whether a bare integer counts objects rather than measuring a field.

    "trufor 返回 3 个自有候选" is a count, not a fabricated measurement.
    Decimals, scientific notation and percentages are never treated as
    counts.
    """
    literal = match.group("num") or ""
    if "." in literal or match.group("exp") or match.group("pct"):
        return False
    after = (clause or "")[match.end():match.end() + 12]
    return bool(re.match(
        r"\s*(?:个|项|张|次|组|处|条|块|种|位|名|轮|步|份|类|层|段)",
        after))


def _source_identity(value: str) -> str:
    lowered = str(value or "").strip().lower()
    if lowered.endswith("_expert"):
        lowered = lowered[:-len("_expert")]
    return lowered


def _field_owner_allows(record, field_name: str, source: str) -> bool:
    """Whether a field may be attributed to ``source``'s own measurement.

    §14.191: a merged candidate carries per_source blocks from both experts on
    the same record; TruFor's response/reliability must not satisfy a PIM
    citation (and vice versa).  Shared geometry/global fields have no owner.
    """
    owners = getattr(record, "field_owners", None) or {}
    owner = owners.get(field_name)
    if not owner:
        return True
    if owner == "__multiple__":
        return False
    return _source_identity(owner) == _source_identity(source)


_HIGH_RESPONSE_FRACTION_CLAUSE = re.compile(
    r"(?:高响应像素(?:占比|比例|百分比|覆盖率)|高响应占比|"
    r"像素占比|high[_ ]?response[_ ]?fraction)", re.I)
_HIGH_RESPONSE_AREA_WORD = re.compile(r"高响应面积", re.I)
_OVERLAP_AREA_CLAUSE = re.compile(
    r"(?:重叠|交集|(?<![A-Za-z])iou(?![A-Za-z])|overlap|"
    r"covered_by|覆盖了?(?:pim|trufor))", re.I)


def _is_high_response_fraction_field(field_name: str) -> bool:
    name = str(field_name or "").lower()
    return any(token in name for token in (
        "high_response_fraction", "pim_high_fraction",
        "anomaly_high_fraction", "pim_high_inside_requested_fraction"))


def _area_field_allowed_for_clause(field_name: str, clause: str) -> bool:
    """Keep area-family fields distinct within their local semantic context.

    "高响应像素占比" refers to high_response_fraction; "覆盖图像22.2%" /
    "响应区域极小（<0.02%）" refer to candidate area_fraction/area_percent;
    overlap/spatial coverage wording may refer to overlap fractions.  A role of
    "area" alone is too coarse to let these unrelated delivered fields license
    one another.
    """
    name = str(field_name or "").lower()
    text = clause or ""
    if _HIGH_RESPONSE_FRACTION_CLAUSE.search(text):
        return _is_high_response_fraction_field(name)
    if _HIGH_RESPONSE_AREA_WORD.search(text):
        # The wording "高响应面积" may denote either the high-response pixel
        # fraction from the map reading or the candidate high-response
        # region's geometric area_fraction.  Both delivered fields are
        # legitimate; unrelated reliability/response fields stay excluded.
        return (_is_high_response_fraction_field(name)
                or any(token in name for token in (
                    "area_fraction", "area_percent")))
    if _OVERLAP_AREA_CLAUSE.search(text):
        return any(token in name for token in (
            "overlap", "covered_by", "area_fraction", "area_percent",
            "intersection_area_fraction", "mask_iou"))
    # Default region/candidate area coverage: exclude high-response/overlap
    # fractions unless the sentence explicitly names them.
    if any(token in name for token in (
            "high_response_fraction", "overlap_fraction", "covered_by",
            "truth_fraction", "mask_iou")):
        return False
    return any(token in name for token in (
        "area_fraction", "area_percent", "pim_area_fraction",
        "trufor_area_fraction", "pim_bbox_area_fraction",
        "trufor_bbox_area_fraction", "intersection_area_fraction"))


def _field_matches_role(field_name: str, role: str) -> bool:
    name = field_name.lower()
    if role == "historical_performance":
        return name.startswith("measured_performance.")
    if role == "threshold":
        return name == "threshold" or name.endswith(".threshold")
    if role == "area":
        return any(token in name for token in (
            "area_fraction", "area_percent", "high_response_fraction",
            "pim_high_response_fraction_global",
            "pim_high_inside_requested_fraction",
            "anomaly_high_fraction", "pim_high_fraction",
            "overlap_fraction", "truth_fraction", "covered_by_pim",
            "covered_by_trufor", "covered_by_"))
    if role == "overlap":
        return any(token in name for token in (
            "mask_iou", "overlap", "iou", "covered_by_pim",
            "covered_by_trufor", "covered_by_"))
    if role == "reliability":
        return any(token in name for token in (
            "reliability", "confidence_mean", "confidence_low"))
    if role == "pixels":
        return "pixels" in name or name.endswith(".px")
    if role == "response":
        # A global whole-image anomaly score may be described loosely as the
        # tool's overall "response" when no candidate ID is cited; candidate-
        # scoped claims are still restricted by _claim_field_allowed().
        return any(token in name for token in (
            "mean_response", "anomaly_mean", "pim_mean", "anomaly_peak",
            "pim_peak", "peak_response", "raw_metric", "strength"))
    if role == "score":
        return any(token in name for token in (
            "raw_metric", "strength", "score", "anomaly_peak"))
    return True


def _names_its_own_submetric(record: ExpertRecord, clause: str, value: float,
                             decimals: int) -> bool:
    """The clause quotes a named sub-metric of this expert, name and all."""
    lowered = clause.lower()
    return any(name in lowered and _matches(value, known, decimals, METRIC_TOLERANCE_CAP)
               for name, known in record.named_text_fields.items())


def _token_direction(token: dict) -> Tuple[Optional[str], Optional[float], str]:
    """
    What the measurement supports, and on what basis.

    The calibration is the authority when it is there; otherwise the expert's
    own support label is used, polarity-corrected by `semantics_aligned`, and
    marked as the weaker basis it is.
    """
    # 精简包（阶段 4.3）：方向来自登记表的**逐值规则**（`direction_for_this_value`）。
    # 这是我们自己核过的判读，比专家自报的 support 标签硬；但它不是校准概率，
    # 所以自成一类基础，冲突仍交人工裁决。`Uncertain` 是"这个数值不承载方向"。
    pack_direction = token.get("direction_for_this_value")
    if pack_direction:
        if pack_direction == "Uncertain":
            return None, None, "registry_rule:no_direction"
        if pack_direction == "strengthens_whole_image_ai_generation_suspicion":
            return "Fake", None, "registry_rule"
        if pack_direction == "weakens_whole_image_ai_generation_suspicion":
            return "Real", None, "registry_rule"
        return ("Fake" if pack_direction == "AI-generated" else "Real"), None, "registry_rule"
    likelihood = token.get("calibrated_likelihood") or {}
    real = likelihood.get("Real")
    fake = likelihood.get("Fake")
    if isinstance(real, (int, float)) and isinstance(fake, (int, float)):
        gap = round(abs(float(fake) - float(real)), 4)
        if float(fake) > float(real):
            return "Fake", gap, "calibrated_likelihood"
        if float(real) > float(fake):
            return "Real", gap, "calibrated_likelihood"
        return None, 0.0, "calibrated_likelihood"
    support = str(token.get("support") or "").strip()
    if support in ("Real", "AI-generated"):
        label = "Real" if support == "Real" else "Fake"
        if token.get("semantics_aligned") is False:
            label = "Fake" if label == "Real" else "Real"
        return label, None, "support_label"
    return None, None, ""


def _mask_sources(text: str, aliases=None) -> str:
    """Blank out expert names so "AI 生成探测器" is not read as a direction."""
    masked = DETECTOR_PHRASE.sub(lambda match: " " * len(match.group(0)), text.lower())
    for source in _all_sources(aliases):
        for word in _effective_words(source, aliases):
            masked = masked.replace(word, " " * len(word))
    return masked


def _asserted_direction(text: str, aliases=None) -> Optional[str]:
    """
    The direction the text asserts, or None.

    One class must be mentioned, in a clause that also draws an inference and
    does not negate or hedge it.  Both classes in one clause, or conflicting
    clauses, mean the text is talking about directions rather than asserting
    one — and are not a finding.
    """
    asserted: set = set()
    for clause in CLAUSE_SPLIT.split(_mask_sources(text, aliases)):
        if not clause.strip():
            continue
        if not any(conn in clause for conn in INFER_CONNECTIVES):
            continue
        if any(marker in clause for marker in NEGATED_ASSERTION):
            continue
        real = any(word in clause for word in MENTION_REAL)
        fake = any(word in clause for word in MENTION_FAKE)
        if real and not fake:
            asserted.add("Real")
        elif fake and not real:
            asserted.add("Fake")
    return asserted.pop() if len(asserted) == 1 else None


_MASK_REFERENCE_SPAN = re.compile(
    r"(?:在|于|inside\s+|in\s+|within\s+)[^，,。；;]{0,48}?"
    r"(?:掩码|mask|bbox|区域|region)", re.I)


def _mask_reference_spans(clause: str) -> List[Tuple[int, int]]:
    return [(m.start(), m.end())
            for m in _MASK_REFERENCE_SPAN.finditer(clause or "")]


def _mention_positions(clause: str, sources: Sequence[str],
                       aliases=None) -> List[Tuple[int, str]]:
    lowered = clause.lower()
    positions: List[Tuple[int, str]] = []
    for source in sources:
        for word in _effective_words(source, aliases):
            start = lowered.find(word)
            while start != -1:
                positions.append((start, source))
                start = lowered.find(word, start + 1)
    return sorted(positions)


def _nearest_source(positions: Sequence[Tuple[int, str]], position: int,
                    fallback: Sequence[str]) -> Optional[str]:
    """The expert mentioned closest to this number; a trailing one still counts."""
    before = [source for start, source in positions if start <= position]
    if before:
        return before[-1]
    after = [source for start, source in positions if start > position]
    if after:
        return after[0]
    return fallback[0] if fallback else None


def _cues(clause: str) -> List[Tuple[int, str]]:
    """
    Every cue in the clause with its position.

    The strict cues are masked out before the loose ones are searched, so the
    "概率" inside "校准概率" cannot be read as a loose cue and silently drop
    the strictness the sentence asked for.
    """
    lowered = clause.lower()
    masked = list(lowered)
    cues: List[Tuple[int, str]] = []

    def blank(start: int, width: int) -> None:
        for index in range(start, min(start + width, len(masked))):
            masked[index] = " "

    for word in STRICT_CUES:
        start = lowered.find(word)
        while start != -1:
            cues.append((start, "strict"))
            blank(start, len(word))
            start = lowered.find(word, start + 1)
    for word, kind in LABELLED_STRICT_CUES:
        start = lowered.find(word)
        while start != -1:
            cues.append((start, kind))
            blank(start, len(word))
            start = lowered.find(word, start + 1)

    remaining = "".join(masked)
    for words, kind in ((REAL_CUES, "real"), (FAKE_CUES, "fake"),
                        (LOOSE_PROBABILITY_CUES, "loose"), (METRIC_CUES, "metric"),
                        (SYSTEM_CUES, "system"), (SELF_CUES, "self")):
        for word in words:
            start = remaining.find(word)
            while start != -1:
                cues.append((start, kind))
                start = remaining.find(word, start + 1)
    return sorted(cues)


def _cue_covering(cues: List[Tuple[int, str]], position: int) -> Optional[str]:
    """The nearest cue at or before the number; a trailing cue still counts."""
    before = [kind for start, kind in cues if start <= position]
    if before:
        return before[-1]
    after = [kind for start, kind in cues if start > position]
    return after[0] if after else None


def _strict_label(cue: Optional[str], cues: List[Tuple[int, str]]) -> Optional[str]:
    """The likelihood field a strict claim is about, or None for "any"."""
    strict_present = any(kind in ("strict", "prob_real", "prob_fake")
                         for _, kind in cues)
    if cue == "prob_real":
        return "real"
    if cue == "prob_fake":
        return "fake"
    if cue == "strict":
        return None
    if cue in ("real", "fake") and strict_present:
        return cue
    return ""            # "" means: not a strict claim at all


def _field_allowed(field_name: str, label: Optional[str]) -> bool:
    if not label:
        return True
    name = field_name.split(".", 1)[1].lower() if "." in field_name else ""
    return name == label


def _matches_any(values: Sequence[float], value: float, decimals: int, cap: float) -> bool:
    return any(_matches(value, known, decimals, cap) for known in values)


def correction_note(ledger: Ledger, findings: List[dict],
                    verdict_only: bool = False) -> str:
    """
    The single correction the pipeline is allowed to send (R3).

    It states what the ledger contains and forbids the specific defect, without
    suggesting a label: the model is asked to rewrite from the measurements it
    has, and to say plainly if they do not settle the question.
    """
    kinds = sorted({finding["kind"] for finding in findings})
    detail = "；".join(f"“{finding['sentence'][:60]}…”（{finding['why']}）"
                       for finding in findings[:3])
    tail = ("请只使用上面“已执行”的专家返回过的数值重写结论；"
            "如果这些测量不足以判定，就如实说明还缺什么测量，"
            "不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，"
            "不要自行编造不存在的强档规则或阈值。")
    if verdict_only:
        tail += ("本轮只接受结案：必须输出可解析的 <verdict>（且先输出 "
                 "<reasoning>...</reasoning>；完整 JSON <verdict>，不要输出裸 "
                 "<verdict>），不要再发起任何工具调用；无法结案时输出 Uncertain "
                 "并说明原因。")
    return (
        f"[System: 你的结论引用了本会话不存在的证据：{'、'.join(kinds)}。"
        f"{ledger.summary()}。{detail}。{tail}]"
    )


def _dedupe(findings: List[dict]) -> List[dict]:
    seen, output = set(), []
    for finding in findings:
        key = (finding["kind"], finding.get("sentence"),
               finding.get("source"), finding.get("value"),
               finding.get("field"))
        if key in seen:
            continue
        seen.add(key)
        output.append(finding)
    return output
