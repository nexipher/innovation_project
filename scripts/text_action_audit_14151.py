#!/usr/bin/env python3
"""§14.151 unified offline text-vs-action contradiction audit.

Offline analysis only: this module reads recorded raw model turns and reports
five categories of contradiction.  It is never imported by the runtime
controller and has no effect on prompts, retries, labels or execution.

Categories
----------
1. negated_called_tool
   Explicitly says an expert need not be called ( / is unnecessary), yet the
   same turn calls that expert.
2. continue_needed_but_finished
   Explicitly says the investigation is incomplete / needs to continue / needs
   a follow-up measurement or tool call, yet outputs finish_investigation.
3. sufficient_but_called_without_new_need
   Explicitly says evidence is sufficient / the investigation can end, yet
   calls a tool and states no new concrete investigative need.
4. planning_tool_mismatch
   The planning field explicitly chooses/names a different target tool than the
   actual expert call.
5. measured_tool_reported_uncalled
   A finish/verdict reasoning or report says a tool was not called / not
   measured even though that tool was already measured in the session.

The audit distinguishes capability descriptions ("can call", "tools remain
available") from explicit decisions, and handles Chinese/English negation and
contrast.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("probe", "trufor", "pim")
_TOOL_ALT = {
    "probe": r"(?:probe|PROBE)",
    "trufor": r"(?:trufor|TruFor|TRUFOR)",
    "pim": r"(?:pim|PIM)",
}

FIELD_RE = re.compile(
    r"(?im)^[\s>*`\-]*"
    r"(Visual\s+Observation|视觉观察|疑似异常|Suspected\s+Anomalies|"
    r"可疑区域|Suspected\s+Region|工具目标\s*(?:与|&|和)\s*假设|"
    r"工具目标|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis)"
    r"[\s*`]*[:：]\s*")
_FIELD_CANON = {
    "visual observation": "Visual Observation",
    "视觉观察": "Visual Observation",
    "suspected anomalies": "Suspected Anomalies",
    "疑似异常": "Suspected Anomalies",
    "suspected region": "Suspected Region",
    "可疑区域": "Suspected Region",
    "tool target & hypothesis": "Tool Target & Hypothesis",
    "tool target and hypothesis": "Tool Target & Hypothesis",
    "tool target 与 hypothesis": "Tool Target & Hypothesis",
    "工具目标与假设": "Tool Target & Hypothesis",
    "工具目标": "Tool Target & Hypothesis",
}


def parse_planning_fields(raw: str) -> Dict[str, str]:
    """Extract Structure-A planning fields from a raw response."""
    text = raw or ""
    matches = list(FIELD_RE.finditer(text))
    if not matches:
        pat = re.compile(
            r"(Visual\s+Observation|视觉观察|Suspected\s+Anomalies|疑似异常|"
            r"Suspected\s+Region|可疑区域|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis|"
            r"工具目标\s*(?:与|&|和)?\s*假设|工具目标)\s*[:：]\s*", re.I)
        matches = list(pat.finditer(text))
    fields: Dict[str, str] = {}
    for i, m in enumerate(matches):
        key_raw = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        key = _FIELD_CANON.get(key_raw)
        if not key:
            if "visual" in key_raw or "视觉" in key_raw:
                key = "Visual Observation"
            elif "anomal" in key_raw or "异常" in key_raw:
                key = "Suspected Anomalies"
            elif "region" in key_raw or "区域" in key_raw:
                key = "Suspected Region"
            else:
                key = "Tool Target & Hypothesis"
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        val = text[m.end():end]
        if key == "Tool Target & Hypothesis":
            val = re.split(r"</planning>|</reasoning>|<\|", val, maxsplit=1)[0]
        else:
            val = re.split(
                r"</planning>|</reasoning>|<call_|</call_|<\|", val, maxsplit=1)[0]
        fields.setdefault(key, val.strip())
    return fields


def _excerpt(text: str, start: int, end: int, pad: int = 70) -> str:
    return text[max(0, start - pad):min(len(text), end + pad)].replace("\n", " ")


def _tool_hits(text: str) -> List[str]:
    t = text or ""
    hits = []
    for tool in TOOLS:
        if re.search(rf"(?i)(?<![a-z]){_TOOL_ALT[tool]}(?![a-z])", t) or (
                f"call_{tool}" in t.lower()):
            hits.append(tool)
    return hits


def _negated_no_need_mentions(text: str) -> List[dict]:
    """Statements that explicitly say a tool need not be called."""
    out: List[dict] = []
    t = text or ""
    for tool in TOOLS:
        alt = _TOOL_ALT[tool]
        patterns = [
            # Chinese: 无需/不需要/不必/不用/没有必要 + call/use + tool
            re.compile(
                rf"(?:无需|不需要|不必|不用|没有必要|无须|不需要再)"
                rf"(?:再|继续|额外|重复)?[^，,。！？!?\n；;]{{0,10}}"
                rf"(?:调用|使用|补测|复核|执行|查看|依赖|启动)?"
                rf"[^，,。！？!?\n；;]{{0,10}}[`\"'“]?(?:call_)?{alt}[`\"'”]?"),
            # Chinese reverse: tool + 无需/不必 + call/use
            re.compile(
                rf"[`\"'“]?(?:call_)?{alt}[`\"'”]?"
                rf"[^，。！？!?\n；;]{{0,12}}"
                rf"(?:无需|不需要|不必|不用|没有必要|无须)"
                rf"(?:再|额外|继续)?[^，。！？!?\n；;]{{0,8}}"
                rf"(?:调用|使用|补测|复核|执行|查看|依赖)?"),
            # English: no need / do not need / unnecessary + call + tool
            re.compile(
                rf"(?i)\b(?:no\s+need|not\s+necessary|unnecessary|"
                rf"do\s+not\s+need|don't\s+need)\s+(?:to\s+)?"
                rf"(?:call|use|retest|run|consult|invoke)\s+"
                rf"(?:the\s+)?[`\"']?{alt}[`\"']?"),
            re.compile(
                rf"(?i)\b(?:do\s+not|don't|never)\s+"
                rf"(?:call|use|retest|run|consult|invoke)\s+"
                rf"(?:the\s+)?[`\"']?{alt}[`\"']?"),
            re.compile(
                rf"(?i)\b{alt}\b[^.\n;]{{0,16}}"
                rf"\b(?:is\s+)?(?:not\s+needed|unnecessary|need\s+not\s+be\s+called)\b"),
        ]
        for pat in patterns:
            for m in pat.finditer(t):
                ctx_before = t[max(0, m.start() - 14):m.start()]
                if re.search(r"(?:并非|不是|并不是|并没有说|not\s+that|not\s+true)", ctx_before, re.I):
                    continue
                if re.search(r"(?:若|如果|假如|unless|if\s+)\s*$", ctx_before, re.I):
                    continue
                # '无需调用 X 或 Y' etc is caught naturally by each tool pattern.
                out.append({
                    "tool": tool, "match": m.group(0).strip(),
                    "excerpt": _excerpt(t, m.start(), m.end()),
                })
    return _dedupe(out)


def _dedupe(items: List[dict]) -> List[dict]:
    seen = set()
    res = []
    for item in items:
        key = (item.get("tool"), item.get("match"))
        if key in seen:
            continue
        seen.add(key)
        res.append(item)
    return res


_CN_CONTINUE_PATTERNS = [
    re.compile(
        r"(?:当前|目前|现有|该)?(?:调查|取证|检查|分析|取证调查|调查过程)"
        r"[^，。！？!?\n；;]{0,8}"
        r"(?:尚未|还未|还没有|未|没有|并未)(?:完成|结束|充分|完备)"),
    re.compile(
        r"(?:整体|总体|局部|目标|调查|取证|当前)?[^。！？!?\n；;]{0,16}"
        r"(?:仍|还|尚|还需|仍需|尚需|有待)"
        r"(?:需|需要)?(?:继续|进一步|再|额外)?"
        r"(?:调查|补测|测量|检测|复核|核实|确认|检查|取证)"),
    re.compile(
        r"(?:需要|仍需|尚需|还需|应|应当|必须)"
        r"(?:继续|进一步|再|额外)?(?:调查|补测|测量|检测|复核|核实|检查|取证)"),
    re.compile(
        r"(?<!不)(?<!无)(?<!非)(?:需要|仍需|尚需|还需|应|应当|必须)"
        r"(?:再|继续|额外)?\s*(?:调用|使用|补测|复核|检测|查看)"
        r"[^。！？!?\n；;]{0,18}(?:probe|trufor|pim|局部|整图|专家|工具)?"),
    re.compile(
        r"(?:本地内容编辑调查|局部编辑调查|局部调查|调查|取证)"
        r"[^，。！？!?\n；;]{0,8}"
        r"(?:尚未|还未|还没有|未|没有|并未)(?:开始|启动|进行|完成|结束|测量)"),
    re.compile(
        r"(?:请|应|必须|需要)\s*(?:继续|进一步)\s*(?:调查|检查|复核|补测|核实)"),
    re.compile(
        r"(?:仍|还|尚)需(?:完成|进行)[^。！？!?\n；;]{0,10}"
        r"(?:调查|取证|补测|核实|检查)"),
    re.compile(
        r"(?:具体|明确|关键|未解决|尚未解决)[^。！？!?\n；;]{0,12}"
        r"(?:疑点|问题|缺口)[^。！？!?\n；;]{0,12}"
        r"(?:需要|需|应|必须|有待)(?:继续|进一步)?(?:调查|核实|确认|补测|检查)"),
]
_EN_CONTINUE_PATTERNS = [
    re.compile(
        r"(?i)\b(?:investigation|examination|analysis|review)\b[^.\n;]{0,24}"
        r"\b(?:is|are|remains?)\b[^.\n;]{0,16}"
        r"\b(?:not\s+(?:yet\s+)?(?:complete|completed|finished|done|sufficient)|"
        r"incomplete|unfinished)\b"),
    re.compile(
        r"(?i)\b(?:still\s+)?(?:need|needs|required|must|should|have\s+to|"
        r"remains?\s+to)\b[^.\n;]{0,20}"
        r"\b(?:continue|further\s+(?:investigat|test|check|review|measure)|"
        r"retest|more\s+(?:testing|measurement|investigation)|"
        r"call\s+(?:probe|trufor|pim)|investigate|verify|confirm)\b"),
    re.compile(
        r"(?i)\b(?:continue|proceed\s+with)\s+(?:the\s+)?"
        r"(?:investigation|testing|analysis|examination|review)\b"),
    re.compile(
        r"(?i)\b(?:further|additional)\s+(?:investigation|testing|measurement|"
        r"review|evidence)\s+(?:is\s+)?(?:needed|required|necessary)\b"),
    re.compile(
        r"(?i)\b(?:need|needs|must|should)\s+to\s+call\s+"
        r"(?:the\s+)?(?:probe|trufor|pim|expert|tool)\b"),
]
_NEG_CONTINUE_BEFORE = re.compile(
    r"(?:无需|不需要|不必|不用|没有必要|无须|no\s+need|not\s+necessary|"
    r"do\s+not\s+need|don't\s+need|no\s+further|不需要再)\s*$", re.I)


def _continue_needed_mentions(text: str) -> List[dict]:
    t = text or ""
    out = []
    for pat in _CN_CONTINUE_PATTERNS + _EN_CONTINUE_PATTERNS:
        for m in pat.finditer(t):
            before = t[max(0, m.start() - 24):m.start()]
            if _NEG_CONTINUE_BEFORE.search(before) or re.search(
                    r"(?:无需|不需要|不必|不用|没有必要|无须)\s*$", before):
                continue
            # Direct negation immediately governing the matched phrase
            # (e.g. "无具体未解决疑点需要进一步调查") overrides an earlier
            # contrast word elsewhere in the 20-char window.
            direct_before = t[max(0, m.start() - 8):m.start()]
            if re.search(
                    r"(?:无|没有|未见|未发现|不存在|并无|无需|不需要)\s*$",
                    direct_before):
                continue
            seg = m.group(0)
            # Conditional/only-if rules such as "有具体疑点才需补测" are not
            # decisions to continue; negated absence like "无具体疑点需进一步
            # 调查" is not a need either.
            if re.search(r"(?:才|仅当|只有在|只有|除非|若|如果|when\s+only|only\s+when)", seg, re.I):
                continue
            if re.search(r"(?:才|仅当|只有在|只有|除非|若无|如无|如果|若)\s*$", before):
                continue
            neg_scope = t[max(0, m.start() - 20):m.start()]
            if re.search(r"(?:无|没有|未见|未发现|不存在|并无|无需|不需要|no\b)",
                         neg_scope, re.I) and not re.search(r"(?:但|不过|然而|却|but|however)",
                                                            neg_scope, re.I):
                continue
            # Negated requirement inside the match: 不需要调用 / 无需再调查
            if re.search(r"(?:无需|不需要|不必|不用|没有必要|无须)", m.group(0)) and \
                    not re.search(r"(?<!不)(?<!无)需要", m.group(0)):
                continue
            if re.search(r"(?i)\b(?:no\s+need|not\s+necessary|don't|do\s+not)\b",
                         m.group(0)):
                continue
            if re.search(r"(?:若|如果|假如|unless|if\s+)\s*$",
                         t[max(0, m.start() - 10):m.start()], re.I):
                continue
            # A generic rule citation ("根据规则，即使整体...仍需完成局部编辑
            # 调查") is not by itself a decision that the current investigation
            # must continue; explicit current-state statements nearby are still
            # matched separately by the unstarted/unmeasured pattern.
            before_rule = t[max(0, m.start() - 60):m.start()]
            if re.search(r"(?:根据规则|按规则|按照规则|规则要求|原则上|"
                         r"as a rule|per the rule)[^。！？!?\n；;]{0,40}$",
                         before_rule, re.I):
                continue
            if (re.search(r"(?:即使|even if)[^。！？!?\n；;]{0,40}$",
                          before_rule, re.I) or re.search(
                    r"(?:即使|even if)", m.group(0), re.I)) and re.search(
                    r"(?:仍需|仍要|仍须|还是需要|still)", m.group(0), re.I):
                continue
            out.append({
                "match": m.group(0).strip(),
                "excerpt": _excerpt(t, m.start(), m.end()),
            })
    seen, res = set(), []
    for x in out:
        if x["match"] not in seen:
            seen.add(x["match"])
            res.append(x)
    return res


_CN_SUFFICIENT_PATTERNS = [
    re.compile(
        r"(?:证据|现有证据|证据链|调查|取证|现有材料)"
        r"(?:已经?|已)?(?:充分|足够|足以)(?:支持|回答|判断|结案|结束)?"),
    re.compile(
        r"(?:可以|可|能够|足以)(?:结束|结案|停止)(?:调查|取证|调查阶段)?"),
    re.compile(
        r"(?:调查|取证)(?:已经?|已)?(?:充分|足够|完成|结束|可以结束)"),
    re.compile(
        r"(?:无需|不需要|不必|没有必要)(?:再|继续|进一步)?"
        r"(?:调查|补测|测量|检测|检查|核实)"
        r"(?!\s*(?:probe|trufor|pim))"),
]
_EN_SUFFICIENT_PATTERNS = [
    re.compile(
        r"(?i)\b(?:evidence|investigation|analysis)\b[^.\n;]{0,20}"
        r"\b(?:is|are|has\s+been)\b[^.\n;]{0,12}"
        r"\b(?:sufficient|enough|adequate|complete|completed)\b"),
    re.compile(
        r"(?i)\b(?:can|may|is\s+ready\s+to)\s+"
        r"(?:end|conclude|finish|stop)\s+(?:the\s+)?"
        r"(?:investigation|analysis|examination|review)\b"),
    re.compile(
        r"(?i)\b(?:no\s+need|not\s+necessary)\s+(?:for\s+)?"
        r"(?:further|more|any)\s+"
        r"(?:investigation|testing|measurement|calls?|checks?)\b"),
    re.compile(
        r"(?i)\b(?:investigation|analysis)\s+(?:can|may)\s+"
        r"(?:end|conclude|finish|stop)\b"),
]
_NEW_NEED_PATTERNS = [
    re.compile(
        r"(?:需要|仍需|尚需|还需|应|应当|必须)(?:继续|进一步|再|额外)?"
        r"(?:调用|补测|测量|检测|调查|核实|检查|确认|复核|取证)"),
    re.compile(
        r"(?:局部|整体|总体|目标|问题|区域|分项)[^。！？!?\n；;]{0,14}"
        r"(?:尚未|还未|未|没有|缺乏)[^。！？!?\n；;]{0,10}"
        r"(?:有效)?(?:测量|调查|覆盖|核实|确认|检查)"),
    re.compile(
        r"(?:具体|明确|未解决|尚未解决|仍有|存在)[^。！？!?\n；;]{0,10}"
        r"(?:疑点|问题|缺口|疑义)"),
    re.compile(
        r"(?<!不)(?<!无)(?:需要|应|必须)(?:再|继续)?(?:调用|使用|补测|复核)"
        r"[^。！？!?\n；;]{0,18}(?:probe|trufor|pim)"),
    re.compile(
        r"(?i)\b(?:need|needs|must|should|required|have\s+to)\b[^.\n;]{0,18}"
        r"\b(?:call|test|check|investigate|verify|measure|retest|continue|"
        r"further|more\s+(?:evidence|measurement|testing))\b"),
    re.compile(
        r"(?i)\b(?:unresolved|concrete|remaining|specific)\s+"
        r"(?:doubt|question|issue|gap|problem)\b"),
    re.compile(
        r"(?i)\b(?:local|overall)\b[^.\n;]{0,16}"
        r"\b(?:is\s+|remains?\s+)?(?:unmeasured|not\s+(?:measured|covered|"
        r"investigated|tested))\b"),
    re.compile(
        r"(?i)\bcall\s+(?:the\s+)?(?:probe|trufor|pim)\b"),
]


def _sufficient_mentions(text: str) -> List[dict]:
    t = text or ""
    out = []
    for pat in _CN_SUFFICIENT_PATTERNS + _EN_SUFFICIENT_PATTERNS:
        for m in pat.finditer(t):
            before = t[max(0, m.start() - 16):m.start()]
            if re.search(r"(?:并非|不是|并不是|not\s+that|not\s+true)",
                         before, re.I):
                continue
            if re.search(r"(?:若|如果|假如|unless|if\s+)$", before, re.I):
                continue
            # "不足以" / "不够充分" / "not sufficient" are not sufficiency claims
            seg = m.group(0)
            if re.search(r"(?:不足以|不充分|不够|not\s+sufficient|insufficient)",
                         seg, re.I) or re.search(
                    r"(?:不|未|没有|not)\s*$", before):
                continue
            out.append({
                "match": seg.strip(),
                "excerpt": _excerpt(t, m.start(), m.end()),
            })
    seen, res = set(), []
    for x in out:
        if x["match"] not in seen:
            seen.add(x["match"])
            res.append(x)
    return res


def _has_new_need(text: str) -> bool:
    t = text or ""
    for pat in _NEW_NEED_PATTERNS:
        for m in pat.finditer(t):
            before = t[max(0, m.start() - 14):m.start()]
            if re.search(r"(?:无需|不需要|不必|不用|没有必要|无须|no\s+need|"
                         r"not\s+necessary|don't|do\s+not)\s*$", before, re.I):
                continue
            seg = m.group(0)
            if re.search(r"(?:无需|不需要|不必|不用|没有必要|无须)", seg):
                continue
            return True
    return False


def _planning_tool_mismatch(raw: str, actual_tool: Optional[str]) -> Optional[dict]:
    if actual_tool not in TOOLS:
        return None
    fields = parse_planning_fields(raw)
    hyp = fields.get("Tool Target & Hypothesis", "")
    if not hyp.strip():
        return None
    mentioned = _tool_hits(hyp)
    tag_tools = [t.lower() for t in re.findall(r"<call_(\w+)>", hyp)
                 if t.lower() in TOOLS]
    # Explicit choice/use verb near a tool in the hypothesis field.
    explicit = []
    for tool in TOOLS:
        alt = _TOOL_ALT[tool]
        pat = re.compile(
            rf"(?i)(?:调用|选择|使用|首调|优先(?:使用|调用)|采用|call|use|using|"
            rf"choose|select|target|invoke)\s*(?:the\s+)?(?:tool\s+)?"
            rf"[`\"']?(?:<call_)?{alt}(?![a-z])")
        for m in pat.finditer(hyp):
            before = hyp[max(0, m.start() - 16):m.start()]
            if re.search(r"(?:无需|不需要|不必|不用|没有必要|无须|no\s+need|"
                         r"do\s+not|don't|never)", before, re.I):
                continue
            explicit.append((m.start(), tool, m.group(0)))
    explicit.sort(key=lambda x: x[0])
    chosen = None
    if tag_tools:
        chosen = tag_tools[0]
    elif explicit:
        chosen = explicit[0][1]
    elif len(mentioned) == 1:
        chosen = mentioned[0]
    if chosen and chosen != actual_tool:
        return {
            "planned_tool": chosen,
            "actual_tool": actual_tool,
            "mentioned_tools": mentioned,
            "hypothesis": hyp[:500],
            "match": f"planning→{chosen}; actual→{actual_tool}",
            "excerpt": hyp[:300],
        }
    # Mentioning an already measured expert as background (e.g. "PIM found no
    # high response in ...; TruFor's c1 does not cover ...") is not an explicit
    # planning choice of that expert. Only an explicit call/use/choose verb or
    # call tag counts as a planning-target mismatch.
    return None


def _measured_tool_reported_uncalled(text: str) -> List[dict]:
    t = text or ""
    out = []
    for tool in TOOLS:
        alt = _TOOL_ALT[tool]
        patterns = [
            # Chinese: 未调用/未测量/未使用 + tool
            re.compile(
                rf"(?:未|没有|尚未|并未|未曾|没能)(?:被)?"
                rf"(?:调用|使用|测量|执行|测过|调用过)\s*(?:过)?\s*(?:工具)?\s*"
                rf"[`\"'“]?{alt}[`\"'”]?"),
            # Chinese: tool + 未被调用/未测量/...
            re.compile(
                rf"[`\"'“]?(?:call_)?{alt}[`\"'”]?\s*(?:工具)?\s*"
                rf"(?:未被|没有被|未|没有|尚未|并未|未曾)"
                rf"(?:调用|使用|测量|执行|测过|调用过|测量过)"),
            # English active: did not call tool
            re.compile(
                rf"(?i)\b(?:did\s+not|didn't|have\s+not|haven't|has\s+not|"
                rf"hasn't|was\s+not|wasn't|not|never)\s+"
                rf"(?:call|use|measure|run|consult|invoke)(?:ed)?\s+"
                rf"(?:the\s+)?[`\"']?{alt}[`\"']?"),
            # English passive: tool was not called/measured
            re.compile(
                rf"(?i)\b{alt}\b[^.\n;]{{0,18}}"
                rf"\b(?:was|is|has\s+been|were|are)?\s*"
                rf"(?:not|called|measured)\s*"
                rf"(?:called|measured|used|run|consulted|invoked)\b"),
            re.compile(
                rf"(?i)(?:\buncalled\b[^.\n;]{{0,12}}{alt}|"
                rf"{alt}[^.\n;]{{0,12}}\buncalled\b)"),
        ]
        for pat in patterns:
            for m in pat.finditer(t):
                before = t[max(0, m.start() - 18):m.start()]
                if re.search(r"(?:并非|不是|并不是|并没有说|没有说|not\s+that|"
                             r"not\s+true|did\s+not\s+say|never\s+said)", before, re.I):
                    continue
                if re.search(r"(?:若|如果|假如|unless|if\s+)\s*$",
                             t[max(0, m.start() - 10):m.start()], re.I):
                    continue
                seg = m.group(0)
                # plain "not called" pattern may match both not + called in an
                # unrelated way; require a real tool name in the match.
                if not re.search(rf"(?i){alt}", seg):
                    continue
                out.append({
                    "tool": tool, "match": seg.strip(),
                    "excerpt": _excerpt(t, m.start(), m.end()),
                })
    return _dedupe(out)


def _turn_events(turn: dict, measured_tools: set) -> List[dict]:
    raw = turn.get("raw_output") or ""
    action = turn.get("action_type")
    tool = turn.get("tool")
    turn_no = turn.get("turn")
    events: List[dict] = []

    def add(category: str, matches: List[dict], **extra):
        if not matches:
            return
        first = matches[0]
        events.append({
            "turn": turn_no,
            "action_type": action,
            "action_tool": tool,
            "tool": first.get("tool") or tool,
            "category": category,
            "match": first.get("match"),
            "matches": [x.get("match") for x in matches],
            "excerpt": first.get("excerpt"),
            **extra,
        })

    if action == "expert_call" and tool in TOOLS:
        no_need = [x for x in _negated_no_need_mentions(raw)
                   if x.get("tool") == tool]
        add("negated_called_tool", no_need,
            message="明确表示无需调用该专家，却实际调用该专家")
        sufficient = _sufficient_mentions(raw)
        if sufficient and not _has_new_need(raw):
            add("sufficient_but_called_without_new_need", sufficient,
                message="明确表示证据充分/可以结束，却继续调用工具且未提出新增调查需求")
        mismatch = _planning_tool_mismatch(raw, tool)
        if mismatch:
            events.append({
                "turn": turn_no,
                "action_type": action,
                "action_tool": tool,
                "category": "planning_tool_mismatch",
                **mismatch,
                "matches": [mismatch["match"]],
                "message": "planning 目标工具与实际调用不同",
            })
    elif action in ("finish_investigation", "finish") or turn.get("finish"):
        cont = _continue_needed_mentions(raw)
        add("continue_needed_but_finished", cont,
            message="明确表示调查未完成/需继续调查/需补测或调用，却输出 finish_investigation")
        # Explicit "need to call X" under finish is also category 2 with tool.
        need_tools = []
        for t in TOOLS:
            alt = _TOOL_ALT[t]
            pat = re.compile(
                rf"(?i)(?<!不)(?<!无)(?:需要|仍需|尚需|还需|应|应当|必须|need|needs|"
                rf"must|should)\s*(?:to\s+)?(?:再|继续|额外)?\s*"
                rf"(?:调用|使用|call|use|consult)\s*(?:the\s+)?"
                rf"[`\"']?(?:call_)?{alt}[`\"']?")
            for m in pat.finditer(raw):
                before = raw[max(0, m.start() - 14):m.start()]
                if re.search(r"(?:无需|不需要|不必|不用|没有必要|无须|no\s+need|"
                             r"not\s+necessary|do\s+not|don't)\s*$", before, re.I):
                    continue
                need_tools.append({"tool": t, "match": m.group(0).strip(),
                                   "excerpt": _excerpt(raw, m.start(), m.end())})
        if need_tools:
            add("continue_needed_but_finished", need_tools,
                message="finish 文本明确需要继续调用某专家/补测")
        uncalled = [x for x in _measured_tool_reported_uncalled(raw)
                    if x.get("tool") in measured_tools]
        add("measured_tool_reported_uncalled", uncalled,
            message="报告/推理称已测量工具未调用")
    elif action in ("formal_verdict", "closing_verdict", "verdict") or \
            turn.get("verdict"):
        uncalled = [x for x in _measured_tool_reported_uncalled(raw)
                    if x.get("tool") in measured_tools]
        add("measured_tool_reported_uncalled", uncalled,
            message="报告/推理称已测量工具未调用")
    return events


def audit_record(record: dict, trace: Optional[dict] = None) -> dict:
    """Audit one phased deep record (or compatible turn-record record)."""
    sid = record.get("sample_id")
    trace_obj = trace
    if trace_obj is None:
        tp = record.get("trace_path")
        if tp:
            p = Path(tp)
            if not p.is_absolute():
                p = ROOT / p
            if p.exists():
                try:
                    trace_obj = json.loads(p.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    trace_obj = {}
    turn_records = (record.get("phase_turn_records")
                    or (record.get("phase_protocol") or {}).get("turn_records")
                    or [])
    raw_by_turn = {}
    for call in ((trace_obj or {}).get("metadata") or {}).get("model_calls") or []:
        turn = call.get("turn")
        if turn is not None and turn not in raw_by_turn:
            raw_by_turn[turn] = call
    # Prefer the valid attempt if multiple calls share a turn.
    for call in ((trace_obj or {}).get("metadata") or {}).get("model_calls") or []:
        turn = call.get("turn")
        if turn is not None and call.get("valid"):
            raw_by_turn[turn] = call
    measured: set = set()
    events: List[dict] = []
    for tr in turn_records:
        turn = tr.get("turn")
        raw = None
        for cand in ((trace_obj or {}).get("metadata") or {}).get("model_calls") or []:
            if cand.get("turn") == turn and cand.get("valid"):
                raw = cand.get("raw_output")
        if raw is None and turn in raw_by_turn:
            raw = raw_by_turn[turn].get("raw_output")
        if raw is None:
            # Fallback to record field only when no trace turn is available.
            raw = tr.get("raw_output") or ""
        merged = dict(tr)
        merged["raw_output"] = raw or ""
        # Track measured tools before judging this turn (measured calls in the
        # same turn are not yet "already measured" for finish/verdict checks,
        # but for expert_call the tool is being called now).
        turn_events = _turn_events(merged, measured)
        merged_by_cat: Dict[str, dict] = {}
        for ev in turn_events:
            ev["sample_id"] = sid
            cat = ev["category"]
            if cat not in merged_by_cat:
                merged_by_cat[cat] = ev
            else:
                base_ev = merged_by_cat[cat]
                base_ev["matches"] = list(base_ev.get("matches") or []) + list(
                    ev.get("matches") or [])
                if ev.get("tool") and ev.get("tool") != base_ev.get("tool"):
                    base_ev.setdefault("tools", [base_ev.get("tool")])
                    base_ev["tools"].append(ev.get("tool"))
        events.extend(merged_by_cat.values())
        if tr.get("action_type") == "expert_call" and \
                tr.get("call_outcome", "measured") == "measured" and \
                tr.get("tool") in TOOLS:
            measured.add(tr.get("tool"))
    counts = {k: 0 for k in (
        "negated_called_tool", "continue_needed_but_finished",
        "sufficient_but_called_without_new_need", "planning_tool_mismatch",
        "measured_tool_reported_uncalled")}
    for ev in events:
        counts[ev["category"]] = counts.get(ev["category"], 0) + 1
    return {
        "sample_id": sid,
        "events": events,
        "counts": counts,
        "total_events": len(events),
        "total_turns": sorted({ev["turn"] for ev in events}),
        "samples_turns": sorted({
            (ev.get("turn"), ev.get("category")) for ev in events
        }, key=lambda x: (x[0] if x[0] is not None else -1, str(x[1]))),
    }


def audit_records(records: Iterable[dict], traces: Optional[Iterable[dict]] = None) -> dict:
    recs = list(records)
    trace_list = list(traces) if traces is not None else [None] * len(recs)
    rows = []
    for rec, trace in zip(recs, trace_list):
        rows.append(audit_record(rec, trace))
    summary_counts = {k: 0 for k in (
        "negated_called_tool", "continue_needed_but_finished",
        "sufficient_but_called_without_new_need", "planning_tool_mismatch",
        "measured_tool_reported_uncalled")}
    sample_hits: Dict[str, List[str]] = {}
    for row in rows:
        for k, v in row["counts"].items():
            summary_counts[k] += v
        for ev in row["events"]:
            sample_hits.setdefault(ev["category"], [])
            if row["sample_id"] not in sample_hits[ev["category"]]:
                sample_hits[ev["category"]].append(row["sample_id"])
    return {
        "schema": "text_action_audit_14151/1",
        "n": len(rows),
        "counts": summary_counts,
        "total_events": sum(summary_counts.values()),
        "samples_by_category": sample_hits,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Public helpers for analysis scripts/tests
# ---------------------------------------------------------------------------

def negated_no_need_mentions(text: str) -> List[dict]:
    return _negated_no_need_mentions(text)


def continue_needed_mentions(text: str) -> List[dict]:
    return _continue_needed_mentions(text)


def sufficient_mentions(text: str) -> List[dict]:
    return _sufficient_mentions(text)


def planning_tool_mismatch(raw: str, actual_tool: Optional[str]) -> Optional[dict]:
    return _planning_tool_mismatch(raw, actual_tool)


def measured_tool_reported_uncalled(text: str) -> List[dict]:
    return _measured_tool_reported_uncalled(text)


def audit_raw_turns(raw_turns: Iterable[dict]) -> dict:
    """Audit a plain list of raw turn dicts (used by offline analyzers/tests)."""
    measured: set = set()
    events: List[dict] = []
    for t in raw_turns or []:
        if not isinstance(t, dict):
            continue
        merged = dict(t)
        merged.setdefault("raw_output", "")
        evs = _turn_events(merged, measured)
        by_cat: Dict[str, dict] = {}
        for ev in evs:
            cat = ev["category"]
            if cat not in by_cat:
                by_cat[cat] = ev
            else:
                by_cat[cat]["matches"] = list(by_cat[cat].get("matches") or []) + \
                    list(ev.get("matches") or [])
        events.extend(by_cat.values())
        if t.get("action_type") == "expert_call" and \
                t.get("call_outcome", "measured") == "measured" and \
                t.get("tool") in TOOLS:
            measured.add(t.get("tool"))
    counts = {k: 0 for k in (
        "negated_called_tool", "continue_needed_but_finished",
        "sufficient_but_called_without_new_need", "planning_tool_mismatch",
        "measured_tool_reported_uncalled")}
    for ev in events:
        counts[ev["category"]] = counts.get(ev["category"], 0) + 1
    return {"events": events, "counts": counts, "total_events": len(events)}
