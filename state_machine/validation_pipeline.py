"""Unified formal-verdict validation and closing pipeline (§14.189).

Three deliberately separate layers:

1. Protocol (format/XML/JSON/action legality) stays in ``utils.parser``,
   ``mllm.qwen_client`` and the controller's existing action dispatch.  This
   module does not duplicate parser/format rules.
2. Objective facts (always on, independent of FIRST LOOK / LAST CHECK):
   measurement-state consistency against the frozen/verdict-time tracker
   snapshot, evidence-citation consistency, region/spatial consistency and
   final-label/schema consistency.
3. LAST CHECK (configurable sufficiency/decision review) remains in the
   controller; objective findings and LAST CHECK findings from the same
   verdict are merged into one feedback instead of serial rewrites.

The module is intentionally pure/read-only: it never edits a model verdict,
label, report or evidence token.  The controller decides adoption.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence

from state_machine.investigation_state import derive_tool_views
from utils.certainty import certainty_issues

SCHEMA = "objective_validation/1"
PIPELINE_SCHEMA = "validation_pipeline_14189/1"

# Words that describe an evidence judgment, not a measurement state.  These
# are excluded from measurement-state pattern matching so "no clear local edit
# evidence" or "insufficient evidence" are never mistaken for "not measured".
_EVIDENCE_JUDGMENT = re.compile(
    r"(?:未发现|没有发现|未见|未观察到|未检出|未识别|缺乏|没有|无)"
    r"(?:明确|明显|确凿|充分|足够|可靠)?(?:的)?"
    r"(?:局部)?(?:编辑|篡改|修改|伪造)?(?:证据|痕迹|异常|迹象|线索|"
    r"结果|测量结果|有效性证据)", re.I)
_INSUFFICIENT = re.compile(
    r"(?:证据不足|证据不充分|不足以(?:确认|判断|支持|证明|认定)|"
    r"无法(?:确认|判断|确定|认定|证明)|难以(?:确认|判断|确定)|"
    r"尚不能(?:确认|判断|确定)|未达到(?:确认|判定)标准|"
    r"仍存疑|疑点未解|不确定性|不确定)", re.I)
# Standalone conditional/hypothetical markers.  "当" must not match lexical
# words such as 当前/当时/当中/当然/适当/相当/应当; require a genuine 当-clause.
_CONDITIONAL_WORDS = (
    r"(?:如果|若(?!干)|假如|倘若|假设|假定|一旦|若是|要是|如要|若需|如需|"
    r"若想|如果需|若再|即使|即便|纵然|哪怕|就算|尽管|万一|"
    r"(?<![应相适恰充])当(?!前|时|中|下|然|地|天|晚|早|初|年|月|日|场|即|真|作|成|选|量|归|值)|"
    r"if\s+|suppose|assuming)"
)
_CONDITIONAL = re.compile(_CONDITIONAL_WORDS, re.I)
_CONDITIONAL_SUFFIX = re.compile(r"^\s*(?:时|的时候|之时|的话|则|就|即)")
_CLAUSE_BOUNDARY = re.compile(r"[。；;，,\n]")
_CAUSAL_CONNECTIVE = re.compile(
    r"(?:因为|由于|因|故|因此|所以|因而|从而|由此|以致|以至于|鉴于|"
    r"原因是|是因为)")
_SPECULATIVE_OR_PLAN = re.compile(
    r"(?:即使|即便|哪怕|纵然|就算|尽管|如果|若|假如|倘若|假设|假定|等待|待|需要|需由|"
    r"应由|可由|必须|建议|可以|可考虑|优先|下一步|将要|将会|预计|计划|"
    r"以便|用于|希望|应当|应该)", re.I)
_NEGATED_CLAIM = re.compile(
    r"(?:并非|不是|并没有|并未否认|不存在)\s*$", re.I)

_SENTENCE_SPLIT = re.compile(r"[。；;！？!?\n]+")
_LOCAL_NOUN = (
    r"(?:局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?(?:检测|测量|检查|分析|"
    r"验证|评估|工具|专家|结果|状态))"
)
_LOCAL_MISSING_PATTERNS = [
    # "无任何局部编辑测量", "没有局部测量"
    re.compile(
        r"(?:当前)?(?:无任何|没有任何|尚无|暂无|无|没有)\s*(?:有效)?\s*"
        r"局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?\s*"
        r"(?:测量|检测(?!到|出)|检查|分析|结果|工具返回|专家返回|局部状态)",
        re.I),
    # "尚未取得局部编辑测量"
    re.compile(
        r"(?:尚未|未|没有|并未|不曾|还没|暂未|尚无|暂无|无)\s*(?:能|可|能够)?\s*"
        r"(?:取得|获得|拿到|收到|进行|完成|做过?)\s*"
        r"[^，,。；;\n]{0,10}?局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?\s*"
        r"(?:测量|检测(?!到|出)|检查|分析|验证|评估|结果)", re.I),
    # "局部编辑未被测量 / 局部编辑未测量 / 局部状态未测量"
    re.compile(
        r"局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?(?:状态)?\s*"
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:被)?\s*"
        r"(?:测量|检测(?!到|出|强|明|证|异|任|足)|检查|分析|验证|评估)",
        re.I),
    # "未进行局部测量 / 未做局部编辑检测"
    re.compile(
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:进行|开展|完成|做)\s*"
        r"局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?(?:测量|检测(?!到|出)|检查|分析)",
        re.I),
    # "局部结果尚未返回"
    re.compile(
        r"局部(?:测量|检测(?!到|出)|检查|结果)[^，,。；;\n]{0,8}?"
        r"(?:尚未|未|没有|还没|暂未)\s*(?:返回|出来|得到|取得|可用|完成)", re.I),
    # "尚未测量局部篡改 / 未测量局部编辑"
    re.compile(
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*"
        r"(?:进行|完成|做过?|测量|检测(?!到|出)|调用|执行)\s*(?:任何)?\s*"
        r"局部(?:内容)?(?:编辑|篡改|修改)(?:的)?\s*"
        r"(?:测量|检测(?!到|出)|状态)?", re.I),
    # "局部工具尚未测量 / 局部工具 pim 尚未调用"
    re.compile(
        r"局部工具(?:\s*[（(][^）)]{0,40}[）)])?\s*"
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:被)?\s*"
        r"(?:测量|检测(?!到|出)|调用|执行|使用)", re.I),
    # "尚未调用任何局部工具"
    re.compile(
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:调用|使用|测量|检测(?!到|出))"
        r"(?:任何|过)?\s*(?:的)?\s*局部工具", re.I),
]
_GLOBAL_MISSING_PATTERNS = [
    re.compile(
        r"(?:整体|整图)(?:的)?(?:真实性|真伪|来源|生成|状态|判断|问题|目标|结果){1,2}"
        r"[：:\s]{0,3}(?:尚未|未|没有|并未|不曾|无)\s*(?:被)?\s*"
        r"(?:测量|检测(?!到)|评估|判断|分析|调用)", re.I),
    re.compile(
        r"(?:当前)?(?:无任何|没有任何|尚无|暂无|无|没有)\s*(?:工具|专家)\s*"
        r"(?:测量|检测(?!到)|评估|分析)?\s*(?:整体|整图)", re.I),
    re.compile(
        r"(?:尚未|未|没有|并未)\s*(?:测量|检测(?!到)|评估|分析|检查)\s*"
        r"(?:整体|整图)(?:的)?(?:真实性|真伪|来源|状态|问题|目标)?", re.I),
]
_TOOLS_EXHAUSTED_PATTERNS = [
    re.compile(
        r"(?:所有|全部)(?:可用|剩余|已服务)?(?:的)?(?:工具|专家)"
        r"[^。；;\n]{0,16}?(?:均已|都已|已经全部|全部|已|均)\s*"
        r"(?:调用|测量|耗尽|用完|不可用|失败|尝试|使用)", re.I),
    re.compile(
        r"(?:所有|全部)(?:可用|剩余)?(?:的)?(?:工具|专家)[^。；;\n]{0,12}?"
        r"(?:均已|都已|全部)?\s*(?:耗尽|用完|不可用|失败)", re.I),
    re.compile(
        r"(?:当前)?(?:没有|无)\s*(?:任何)?\s*(?:剩余|可用|可调用)的?"
        r"(?:工具|专家)", re.I),
    re.compile(
        r"(?:没有|无)\s*(?:可用|可调用|剩余)的?(?:工具|专家)", re.I),
]
_TOOLS_EXHAUSTED_VALUE_JUDGMENT_RE = re.compile(
    r"(?:可|能|会|足以|可以|能够)\s*(?:进一步)?(?:改变|影响|解决|补足|解释|改善|"
    r"提供额外|提供更多|增加信息)|"
    r"(?:现有|当前)?(?:证据|结果|测量)(?:已经?|均)?(?:足够|充分)|"
    r"(?:继续|再)(?:调用|测量|补测)[^。；;\n]{0,12}(?:不会|无法|不能|难以)"
    r"(?:改变|影响|提供|增加)|没有(?:其他|任何)?工具(?:能够|可以|能)"
    r"(?:改变|影响|解决)", re.I)
_BUDGET_EXHAUSTED_CLAIM_RE = re.compile(
    r"(?:预算|轮次|额度|调用次数|次数限制|expert_calls|model_turns)"
    r"[^。；;\n]{0,14}?(?:已经?|已)?(?:耗尽|用完|不足|受限|达到上限|无剩余|没有剩余)|"
    r"(?:已经?|已)?(?:耗尽|用完|无剩余|没有剩余)[^。；;\n]{0,8}"
    r"(?:预算|轮次|额度)|"
    r"(?:预算|轮次|额度)[^。；;\n]{0,10}?(?:无法|不能|不允许|没法|无权)"
    r"[^。；;\n]{0,10}?(?:调用|补测|使用|测量|继续)|"
    r"(?:无法|不能|不允许|没法|无权)(?:调用|补测|使用|测量)"
    r"[^。；;\n]{0,16}?(?:预算|轮次|额度)[^。；;\n]{0,8}?"
    r"(?:耗尽|不足|受限|用完|限制)", re.I)
_TOOL_LIMIT_CLAIM_RE = re.compile(
    r"(?:工具限制|工具不可用|工具均不可用|没有可用工具|无可用工具|"
    r"受(?:到)?工具限制)[^。；;\n]{0,16}?(?:无法|不能|不允许|没法)"
    r"[^。；;\n]{0,10}?(?:调用|补测|使用|测量)|"
    r"(?:无法|不能|不允许|没法)(?:调用|补测|使用|测量)"
    r"[^。；;\n]{0,16}?(?:因为|由于|受限于)?[^。；;\n]{0,8}?"
    r"(?:预算|工具限制|工具不可用|没有可用工具)", re.I)
_UNCALLED_NEGATIVE_AFTER_RE = re.compile(
    r"^\s*(?:工具|专家)?\s*(?:的)?\s*(?:结果|响应|检测|测量|输出|证据)?\s*"
    r"(?:为|是|显示|表明|呈|偏)?\s*(?:阴性|较低|偏低|低响应|无异常|正常|"
    r"不支持(?:局部)?(?:篡改|编辑)|未(?:发现|检测到|检出|复现|观察到|提供|给出|"
    r"显示|返回)[^。；;\n]{0,22}?(?:异常|高响应|响应|编辑|篡改|证据|佐证|支持))",
    re.I)
_UNCALLED_NEGATIVE_VERB_RE = re.compile(
    r"(?:没有|未|并未|尚无|暂无|无)\s*(?:提供|给出|发现|检测到|检出|复现|"
    r"观察到|返回|显示)[^。；;\n]{0,20}?(?:佐证|支持|异常|高响应|编辑|篡改|"
    r"响应|证据)", re.I)

_MEASURED_WORDS = r"(?:测量|检测|分析|评估|调用|执行|运行|测试)"
_POSITIVE_RESULT = re.compile(
    r"(?:测量|检测|分析|评估|调用|执行|运行|测试|返回|给出|输出|显示|"
    r"检测到|测得|报告|得出|发现)", re.I)
_FAILURE_CONTEXT = re.compile(
    r"(?:失败|出错|错误|异常|超时|崩溃|无效|不可用|无结果|没有数值|"
    r"没有结果|未获得|未返回|不返回|failed|error|timeout|exception)", re.I)
_STRONG_SUCCESS_CONTEXT = re.compile(
    r"(?<!没有)(?<!未)(?<!无)(?:成功|测得|测量到|返回了|返回结果|返回候选|"
    r"已获得|已返回|响应为|得分为|score\s*[=:])", re.I)
_SPECIFIC_ALIASES = {
    "probe_dino_expert": ("probe_dino_expert", "probe", "PROBE"),
    "trufor_expert": ("trufor_expert", "trufor", "TruFor"),
    "pim_expert": ("pim_expert", "pim", "PIM"),
}


def _source_bindings(capabilities, served_sources, tool_names):
    bindings = []
    seen_sources = set()
    if capabilities is not None:
        for binding in getattr(capabilities, "tools", ()):
            if served_sources and binding.source_name not in served_sources:
                continue
            bindings.append(binding)
            seen_sources.add(binding.source_name)
    for source in served_sources or ():
        if source in seen_sources:
            continue
        binding = None
        if capabilities is not None:
            binding = capabilities.binding_for_source(source)
        if binding is not None:
            bindings.append(binding)
            seen_sources.add(source)
            continue
        aliases = list(_SPECIFIC_ALIASES.get(source, (source,)))
        call_id = (tool_names or {}).get(source)
        if call_id:
            aliases.insert(0, call_id)
        call = str(source).replace("_expert", "")
        if call and call not in aliases:
            aliases.append(call)
        bindings.append({
            "source_name": source,
            "call_id": call_id or source,
            "capability": (
                "local_manipulation"
                if any(token in source.lower() for token in ("trufor", "pim"))
                else "whole_image_origin"
                if "probe" in source.lower() else None),
            "aliases": tuple(dict.fromkeys(aliases)),
        })
    out = []
    for binding in bindings:
        if isinstance(binding, dict):
            source = binding["source_name"]
            call_id = binding["call_id"]
            capability = binding.get("capability")
            aliases = tuple(binding.get("aliases") or ())
        else:
            source = binding.source_name
            call_id = binding.call_id
            capability = binding.capability
            aliases = tuple(binding.aliases_for_model())
        extra = [str(item) for item in (aliases or ())]
        if source not in extra:
            extra.append(source)
        if call_id and call_id not in extra:
            extra.insert(0, call_id)
        for item in _SPECIFIC_ALIASES.get(source, ()):
            if item not in extra:
                extra.append(item)
        # Do not let a single-letter alias match prose accidentally; all
        # real aliases are >=3 characters.
        extra = [item for item in extra if len(str(item).strip()) >= 3]
        out.append({
            "source": source,
            "call_id": call_id,
            "capability": capability,
            "aliases": tuple(dict.fromkeys(extra)),
        })
    return out


def _alias_regex(aliases: Sequence[str]) -> str:
    ordered = sorted({str(a) for a in aliases if str(a).strip()},
                     key=len, reverse=True)
    parts = []
    for alias in ordered:
        escaped = re.escape(alias)
        if re.fullmatch(r"[A-Za-z0-9_]+", alias):
            parts.append(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])")
        else:
            parts.append(escaped)
    return "(?:" + "|".join(parts) + ")"


def _split_sentences(text: str) -> List[str]:
    return [part.strip() for part in _SENTENCE_SPLIT.split(text or "")
            if part.strip()]


def _split_clauses(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"[。；;！？!?\n，,]+", text or "")
            if part.strip()]


_TAG_BLOCK_RE = {
    tag: re.compile(rf"<{tag}[^>]*>(.*?)</{tag}>", re.S | re.I)
    for tag in ("reasoning", "planning", "verdict")
}


def _extract_tag_blocks(raw: str, tag: str) -> List[str]:
    rx = _TAG_BLOCK_RE[tag]
    return [m.group(1) for m in rx.finditer(raw or "") if m.group(1).strip()]


def _iter_text_sections(raw_output: str,
                        candidate_verdict: Optional[dict]
                        ) -> List[tuple]:
    """Yield (field, text) sections without duplicating report/reasoning.

    §14.199.9 KI-14199.8-04: feedback must identify whether an offending
    sentence is in reasoning / report / a structured field.  The previous
    validator joined raw_output + all verdict prose into one blob, losing
    field attribution and making it impossible to say "report is already
    correct; fix reasoning".
    """
    raw = str(raw_output or "")
    verdict = candidate_verdict if isinstance(candidate_verdict, dict) else {}
    out: List[tuple] = []
    seen_text = set()

    def add(field: str, text) -> None:
        if not isinstance(text, str):
            return
        stripped = text.strip()
        if not stripped:
            return
        key = (field, stripped)
        if key in seen_text:
            return
        seen_text.add(key)
        out.append((field, stripped))

    # Structured candidate fields first (their parsed text is authoritative).
    cand_reasoning = verdict.get("reasoning")
    if isinstance(cand_reasoning, str) and cand_reasoning.strip():
        add("reasoning", cand_reasoning)
    else:
        blocks = _extract_tag_blocks(raw, "reasoning")
        if blocks:
            add("reasoning", "\n".join(blocks))
    planning_blocks = _extract_tag_blocks(raw, "planning")
    if planning_blocks:
        add("planning", "\n".join(planning_blocks))
    report = verdict.get("report")
    if isinstance(report, str) and report.strip():
        add("report", report)
    for idx, region in enumerate(verdict.get("suspicious_regions") or []):
        if isinstance(region, dict):
            reason = region.get("reason")
            if isinstance(reason, str) and reason.strip():
                add(f"suspicious_regions[{idx}].reason", reason)
    for key in ("synthesis", "reason"):
        value = verdict.get(key)
        if isinstance(value, str) and value.strip():
            add(key, value)
    # If candidate_verdict did not carry report/reasoning (e.g. direct unit
    # tests passing raw XML), recover them from the <verdict> JSON block.
    if not any(f == "report" for f, _ in out):
        for block in _extract_tag_blocks(raw, "verdict"):
            try:
                obj = json.loads(block)
            except Exception:  # noqa: BLE001
                obj = None
            if isinstance(obj, dict):
                for key in ("report", "reasoning", "synthesis", "reason"):
                    value = obj.get(key)
                    if isinstance(value, str) and value.strip() and not any(
                            f == key for f, _ in out):
                        add(key, value)
            elif block.strip():
                add("verdict", block)
    # Residual prose outside XML tags (or a raw plain-text verdict output).
    residual = raw
    for tag in ("reasoning", "planning", "verdict"):
        residual = _TAG_BLOCK_RE[tag].sub(" ", residual)
    residual = residual.strip()
    if residual:
        if not out:
            add("raw_output", residual)
        elif not any(residual == text for _field, text in out):
            if re.search(r"[\u4e00-\u9fffA-Za-z]", residual):
                add("raw_output", residual)
    if not out and raw.strip():
        add("raw_output", raw)
    return out


def _location_label(field: Optional[str]) -> str:
    field = str(field or "").strip()
    if not field:
        return "结案文本"
    if field == "reasoning":
        return "reasoning 字段"
    if field == "report":
        return "report 字段"
    if field == "synthesis":
        return "synthesis 字段"
    if field == "reason":
        return "reason 字段"
    if field == "planning":
        return "planning 字段"
    if field.startswith("suspicious_regions"):
        return f"结构化字段 {field}"
    if field == "raw_output":
        return "原始输出"
    return field


def _attach_location(item: Optional[dict], field: Optional[str],
                     source_sentence: Optional[str] = None) -> Optional[dict]:
    if not isinstance(item, dict):
        return item
    details = item.setdefault("details", {})
    if field and not details.get("field"):
        details["field"] = field
    if field and not details.get("location"):
        details["location"] = field
    if source_sentence and not details.get("source_sentence"):
        details["source_sentence"] = source_sentence
    return item


_DISPLAY_TOOL = {"trufor": "TruFor", "pim": "PIM", "probe": "PROBE"}


def _display_tool(binding: dict) -> str:
    call_id = str(binding.get("call_id") or binding.get("source") or "")
    return _DISPLAY_TOOL.get(call_id.lower(), call_id or "该工具")


def _skip_context(sentence: str, match: Optional[re.Match] = None) -> bool:
    """Conditional/evidence-judgment context must not be read as state claim."""
    if _CONDITIONAL.search(sentence):
        return True
    if _EVIDENCE_JUDGMENT.search(sentence) and not re.search(
            r"(?:未|没有|尚未|并未|无)\s*(?:被)?\s*(?:调用|测量|检测|执行|运行)",
            sentence):
        # Pure evidence-quality sentence ("no clear local edit evidence") is
        # not a measurement-status assertion.  A sentence that also explicitly
        # says a tool was not called/measured is still checked below.
        return True
    if _INSUFFICIENT.search(sentence) and not re.search(
            r"(?:未|没有|尚未|并未|无)\s*(?:被)?\s*(?:调用|测量|检测|执行|运行|"
            r"取得|获得|进行|完成)", sentence):
        return True
    return False


def _missing_claim_is_scope_or_evidence_judgment(
        sentence: str, match: re.Match, binding: dict) -> bool:
    """Whole-image tools cannot measure local content; "did not return local
    edit evidence" is an evidence judgment, not an unmeasured-status claim."""
    matched = match.group(0)
    after = sentence[match.end():match.end() + 40]
    if re.search(r"(?:任何|明显|明确|足够|强|具体)?(?:的)?(?:局部)?"
                 r"(?:编辑|篡改|内容)?(?:证据|信号|迹象|痕迹)",
                 after, re.I):
        return True
    capability = binding.get("capability")
    if capability == "whole_image_origin":
        if re.search(r"局部(?:区域|内容|编辑|篡改|细节|异常)?|local", sentence, re.I):
            if not re.search(r"整图|整体|全局|whole.?image", matched, re.I):
                return True
    if capability == "local_manipulation":
        if re.search(r"整图|整体|全局|whole.?image", sentence, re.I):
            return True
    return False


def _claim_clause_context(sentence: str, match: re.Match) -> tuple[str, str]:
    """Return the clause-local prefix/suffix around one claim occurrence."""
    start = 0
    for boundary in _CLAUSE_BOUNDARY.finditer(sentence[:match.start()]):
        start = boundary.end()
    nxt = _CLAUSE_BOUNDARY.search(sentence, match.end())
    end = nxt.start() if nxt else len(sentence)
    return sentence[start:match.start()], sentence[match.end():end]


def _is_conditional_claim(sentence: str, match: re.Match) -> bool:
    """A hypothesis/conditional applies only inside the claim's own clause."""
    prefix_clause, suffix_clause = _claim_clause_context(sentence, match)
    return bool(_CONDITIONAL.search(prefix_clause)
                or _CONDITIONAL_SUFFIX.match(suffix_clause))


def _is_causal_lack_of_evidence(
        sentence: str, match: re.Match, *,
        alias_re: str, uncalled: str, status_verb: str) -> bool:
    """Allow truthful "no evidence because not called/measured" statements.

    Requires all three elements in the same sentence: (1) the matched claim is
    lack of returned/provided evidence or result, (2) an explicit causal
    connective, and (3) an explicit same-tool unmeasured/not-called status.
    Negative-result claims ("未发现异常"/"未复现异常") never satisfy (1).
    """
    matched = match.group(0)
    if not re.search(
            r"(?:未|没有|并未|没|尚无|暂无|无)(?:返回|提供|给出|输出|产生|获得|取得)?"
            r"[^。；;\n，,]{0,12}?(?:任何)?(?:证据|结果|佐证)", matched, re.I):
        return False
    if not _CAUSAL_CONNECTIVE.search(sentence):
        return False
    if re.search(
            rf"{alias_re}\s*(?:工具|专家)?\s*(?:（[^）]{{0,50}}）)?\s*{uncalled}"
            rf"\s*(?:被)?\s*{status_verb}", sentence, re.I):
        return True
    if re.search(
            rf"{uncalled}\s*(?:被)?\s*{status_verb}[^。；;\n，,]{{0,20}}?{alias_re}",
            sentence, re.I):
        return True
    # Generic no-call clause introduced by an explicit causal connective, e.g.
    # “PIM 未返回任何证据，因为没有调用”.
    if re.search(
            rf"{_CAUSAL_CONNECTIVE.pattern}[^。；;\n，,]{{0,12}}?{uncalled}"
            rf"\s*(?:被)?\s*{status_verb}", sentence, re.I):
        return True
    return False


def _is_explicit_rule_paraphrase(sentence: str, match: re.Match) -> bool:
    """Explicit rule paraphrase (tool unmeasured + rule citation + consequence)."""
    prefix_text = sentence[:match.start()]
    suffix_text = sentence[match.end():]
    return bool(
        "复现" in match.group(0)
        and re.search(r"(?:根据|按照|按)(?:共享|系统|深判)?(?:规则|提示)", prefix_text)
        and re.search(r"(?:尚未|还未|未被|未)(?:调用|测量|运行|执行)", prefix_text)
        and re.search(
            r"(?:不能|不可|不应|仅表示|只表示)[^。；;\n]{0,40}?"
            r"(?:否定|排除|推翻)", suffix_text))


def _tool_claim_finding(sentence: str, binding: dict, *,
                        measured: bool, failed: bool,
                        measured_sources: dict,
                        failed_reasons: dict) -> Optional[dict]:
    source = binding["source"]
    aliases = binding["aliases"]
    alias_re = _alias_regex(aliases)
    if not alias_re or alias_re == "(?:)":
        return None
    uncalled = (r"(?:尚未|未|没有|并未|不曾|还没|暂未|未被|没有被|没有过|"
                r"尚无|暂无|未有|未曾|从未|从没|并无)")
    verb_call = r"(?:调用|执行|使用|运行|测试|启动|发起|运行过)"
    # Evidence-judgment wording such as "未检测到强信号" is NOT a status
    # claim; only explicit measurement/fetch verbs count as missing status.
    verb_measure = r"(?:测量|检查|分析|评估|取得|获得|拿到|收到|返回|完成)"
    missing_called = [
        re.compile(rf"{alias_re}\s*(?:工具|专家)?\s*(?:（[^）]{{0,50}}）)?\s*"
                   rf"{uncalled}\s*(?:被)?\s*{verb_call}", re.I),
        re.compile(rf"{uncalled}\s*(?:被)?\s*{verb_call}(?:过)?\s*(?:的)?\s*"
                   rf"(?:工具|专家)?\s*的?\s*{alias_re}", re.I),
        re.compile(rf"(?:未|没有|尚未|并未|无)\s*(?:对)?\s*{alias_re}\s*"
                   rf"(?:进行|做|完成)?\s*(?:任何)?\s*(?:调用|执行|运行|"
                   rf"测试|启动|发起|使用)", re.I),
    ]
    missing_measured = [
        re.compile(rf"{alias_re}\s*(?:工具|专家)?\s*(?:（[^）]{{0,50}}）)?\s*"
                   rf"{uncalled}\s*(?:被)?\s*{verb_measure}", re.I),
        re.compile(rf"{uncalled}\s*(?:被)?\s*(?:进行|做|完成)?\s*"
                   rf"(?:任何)?\s*{verb_measure}\s*(?:过)?\s*(?:的)?\s*"
                   rf"(?:工具|专家)?\s*{alias_re}", re.I),
        re.compile(rf"{uncalled}\s*(?:对)?\s*{alias_re}\s*"
                   rf"(?:进行|做|完成)\s*(?:任何)?\s*{verb_measure}", re.I),
        re.compile(rf"{uncalled}\s*(?:被)?\s*(?:取得|获得|拿到|收到|完成|进行)?\s*"
                   rf"(?:过)?\s*(?:的)?\s*(?:工具|专家)?\s*{alias_re}\s*"
                   rf"(?:的)?\s*(?:测量|检测(?!到|出)|结果|证据|响应|数值|数据)", re.I),
        re.compile(rf"(?:缺少|缺乏|缺失|没有|无|尚无|暂无|并无)\s*(?:有效)?\s*{alias_re}\s*"
                   rf"(?:的)?\s*(?:测量|检测(?!到|出)|结果|数据|响应|数值)", re.I),
    ]
    # Positive (completed/result) claims must carry an explicit completion
    # marker or an inherently result-bearing verb.  Bare "PIM 测量" or
    # "等待 PIM 测量结果" is NOT a claim that PIM already returned a result.
    positive_patterns = [
        re.compile(rf"{alias_re}\s*(?:工具|专家)?\s*(?:（[^）]{{0,50}}）)?\s*"
                   rf"(?:已经?|成功|实际|确实|明确)\s*"
                   rf"(?:测量|检测|分析|评估|执行|运行|完成|返回|给出|输出|"
                   rf"显示|检测到|测得|记录|报告|提供)", re.I),
        re.compile(rf"{alias_re}\s*(?:工具|专家)?\s*(?:（[^）]{{0,50}}）)?\s*"
                   rf"(?:返回了?|给出了?|输出了?|显示了?|检测到|测得|记录了?|"
                   rf"报告了?|提供了?|完成了?)", re.I),
        re.compile(rf"{alias_re}\s*(?:的)?\s*(?:响应|结果|分数|得分|测量|"
                   rf"检测|输出|异常图|可靠性)[^。；;\n]{{0,16}}?"
                   rf"(?:为|是|=|:|：)\s*[0-9]", re.I),
    ]
    # 1) Actual measured tool claimed missing/uncalled.
    if measured:
        for pattern in missing_called:
            m = pattern.search(sentence)
            if m:
                if _missing_claim_is_scope_or_evidence_judgment(
                        sentence, m, binding):
                    continue
                return _finding(
                    "measurement_state", "measured_tool_claimed_not_called",
                    (
                        f"{_display_tool(binding)} 实际已测量"
                        f"（evidence_id={measured_sources.get(source) or '未知'}），"
                        "但结案文本将其写成未调用/未执行。"
                    ),
                    sentence=sentence, source=source, tool=binding["call_id"],
                    claim="not_called",
                    actual_state="measured",
                    actual_evidence_ids=[measured_sources.get(source)]
                    if measured_sources.get(source) else [],
                    phrase=m.group(0)[:160],
                    feedback=(
                        f"{_display_tool(binding)} 已测量并返回证据；请删除/改写"
                        "“未调用/未执行”的表述，保留实际工具与 evidence_id。"
                    ))
        for pattern in missing_measured:
            m = pattern.search(sentence)
            if m:
                if _missing_claim_is_scope_or_evidence_judgment(
                        sentence, m, binding):
                    continue
                return _finding(
                    "measurement_state", "measured_tool_claimed_unmeasured",
                    (
                        f"{_display_tool(binding)} 实际已测量"
                        f"（evidence_id={measured_sources.get(source) or '未知'}），"
                        "但结案文本称其未测量/未取得结果。"
                    ),
                    sentence=sentence, source=source, tool=binding["call_id"],
                    claim="unmeasured",
                    actual_state="measured",
                    actual_evidence_ids=[measured_sources.get(source)]
                    if measured_sources.get(source) else [],
                    phrase=m.group(0)[:160],
                    feedback=(
                        f"{_display_tool(binding)} 已取得有效测量；请按最新工具状态"
                        "改写该断言，不要写成本轮未测量。"
                    ))
    # 2) Failed tool claimed as valid measurement/result.
    if failed and not measured:
        for pattern in positive_patterns:
            m = pattern.search(sentence)
            if not m:
                continue
            if _SPECULATIVE_OR_PLAN.search(sentence):
                continue
            if _FAILURE_CONTEXT.search(sentence) and not _STRONG_SUCCESS_CONTEXT.search(sentence):
                continue
            return _finding(
                "measurement_state", "failed_tool_claimed_measured",
                (
                    f"{_display_tool(binding)} 本轮执行失败"
                    f"（原因={failed_reasons.get(source) or '执行失败'}），"
                    "没有有效测量，但结案文本将其描述为已测量/返回有效结果。"
                ),
                sentence=sentence, source=source, tool=binding["call_id"],
                claim="measured",
                actual_state="failed",
                failure_reason=failed_reasons.get(source),
                phrase=m.group(0)[:160],
                feedback=(
                    f"{_display_tool(binding)} 本轮执行失败，没有有效测量结果；"
                    "请如实写为测量失败/未取得有效结果，不能当作有效测量引用。"
                ))
        # Failed tool claimed never called (it was attempted and failed).
        for pattern in missing_called:
            m = pattern.search(sentence)
            if not m:
                continue
            return _finding(
                "measurement_state", "failed_tool_claimed_not_called",
                (
                    f"{_display_tool(binding)} 本轮已调用但执行失败"
                    f"（原因={failed_reasons.get(source) or '执行失败'}），"
                    "不能写成从未调用/未执行。"
                ),
                sentence=sentence, source=source, tool=binding["call_id"],
                claim="not_called",
                actual_state="failed",
                failure_reason=failed_reasons.get(source),
                phrase=m.group(0)[:160],
                feedback=(
                    f"请写清 {_display_tool(binding)} 已调用但执行失败/无有效测量，"
                    "不要写成未调用；也不能把失败结果当作有效测量。"
                ))
    # 3) Unmeasured (never called) tool claimed measured/returned result.
    if not measured and not failed:
        for pattern in positive_patterns:
            m = pattern.search(sentence)
            if not m:
                continue
            if _SPECULATIVE_OR_PLAN.search(sentence):
                continue
            # Extra guard: exclude an explicitly negated/failed context.
            if re.search(r"(?:未|没有|尚未|并未|无法|未能|未成功|不可用)\s*$",
                         sentence[:m.start()]):
                continue
            if _FAILURE_CONTEXT.search(sentence) and not _STRONG_SUCCESS_CONTEXT.search(sentence):
                continue
            return _finding(
                "measurement_state", "unmeasured_tool_claimed_measured",
                (
                    f"{_display_tool(binding)} 本轮尚未调用/未测量，"
                    "但结案文本声称它已测量或返回结果。"
                ),
                sentence=sentence, source=source, tool=binding["call_id"],
                claim="measured",
                actual_state="unmeasured",
                phrase=m.group(0)[:160],
                feedback=(
                    f"{_display_tool(binding)} 尚未调用，没有测量结果；请删除该"
                    "专家返回结果的断言，或仅引用实际已测证据。"
                ))
        # Uncalled tool described as producing a negative measurement result
        # ("PIM 未发现异常", "PIM 未在该区域提供佐证", "PIM 结果为阴性").
        # "PIM 尚未调用 / 尚未获得 PIM 佐证 / 没有来自 PIM 的证据" are
        # truthful status statements and do not match these alias-first
        # negative-result patterns.
        alias_after = re.compile(
            rf"(?:{alias_re})\s*(?:工具|专家)?\s*(?:的)?\s*"
            rf"(?:(?:检测|测量|检查|分析)?\s*)?"
            rf"(?:结果|响应|输出|证据)?\s*"
            rf"(?:均|都|也)?\s*"
            rf"(?:为|是|显示|表明|呈|偏)?\s*(?:阴性|阳性|较低|偏低|低响应|无异常|正常|"
            rf"不支持(?:局部)?(?:篡改|编辑)|"
            rf"(?:未|没有|并未|没|尚无|暂无|无)[^。；;\n，,]{{0,10}}?"
            rf"(?:发现|检测到|检出|复现|观察到|提供|给出|显示|返回)[^。；;\n]{{0,24}}?"
            rf"(?:异常|高响应|响应|编辑|篡改|证据|佐证|支持))", re.I)
        # Every occurrence is checked independently: a conditional earlier
        # claim in the same sentence must not mask a later independent false
        # negative-result claim (e.g. "若 PIM 未发现异常，…，但 PIM 未发现异常").
        status_verb = (r"(?:调用|执行|使用|运行|测试|启动|发起|测量|检查|分析|"
                       r"评估|运行过)")
        for m in alias_after.finditer(sentence):
            if _is_conditional_claim(sentence, m):
                continue
            if _is_causal_lack_of_evidence(
                    sentence, m, alias_re=alias_re, uncalled=uncalled,
                    status_verb=status_verb):
                continue
            if _is_explicit_rule_paraphrase(sentence, m):
                continue
            return _finding(
                "measurement_state", "unmeasured_tool_claimed_negative_result",
                (
                    f"{_display_tool(binding)} 本轮尚未调用/未测量，但结案文本"
                    "陈述了它的阴性结果/未复现异常等测量结论。"
                ),
                sentence=sentence, source=source, tool=binding["call_id"],
                claim="negative_result", actual_state="unmeasured",
                phrase=m.group(0)[:160],
                feedback=(
                    f"{_display_tool(binding)} 尚未调用，没有测量结果；请写"
                    "“尚未调用/尚未获得该专家佐证”，不要写成其检测结果阴性或"
                    "未复现异常。"))
    return None


def _finding(category: str, code: str, message: str, *,
             severity: str = "defect", **details) -> dict:
    feedback = details.pop("feedback", None) or (
        "请依据已记录的工具状态、证据和候选事实修正这处冲突，"
        "不要编造未执行的测量或未投递的证据。")
    return {
        "layer": "objective_facts",
        "category": category,
        "code": code,
        "severity": severity,
        "message": message,
        "feedback": feedback,
        "details": copy.deepcopy(details),
    }


def _local_missing_is_evidence_judgment(sentence: str, matched: str) -> bool:
    """Distinguish "measured but did not detect an edit" from "not measured".

    F17-11: "局部编辑未检测" describes an evidence judgment after a successful
    local measurement, not a claim that local tools were never run.  Explicit
    unmeasured wording (F17-15 "局部编辑尚未测量", F17-02) remains a defect.
    """
    if not re.search(r"(?:未(?:被)?检测|未(?:被)?发现|未见|未观察到|未检出|"
                     r"没有检测到|无异常|不足以确认|未能证实|没有明确)",
                     sentence, re.I):
        return False
    explicit_unmeasured = re.search(
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:进行|完成|做|取得|获得|调用|"
        r"执行|使用)?\s*(?:任何)?\s*(?:局部)?[^。；;\n]{0,6}?"
        r"(?:测量|检查|分析|检测工具|局部工具)|"
        r"局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?(?:状态)?\s*"
        r"(?:尚未|未|没有|并未|不曾|还没|暂未)\s*(?:被)?\s*"
        r"(?:测量|测量过|调用|取得|获得|完成)|"
        r"(?:没有|无|尚无|暂无)\s*(?:任何)?\s*(?:局部)?(?:编辑|篡改)?(?:的)?\s*"
        r"(?:测量|测量结果|检测结果|工具返回)", sentence, re.I)
    # "未检测" itself is not measurement-status wording; only explicit
    # unmeasured/call/measurement-fetch wording makes it a status claim.
    return not bool(explicit_unmeasured)


def validate_measurement_state(
        raw_output: str,
        candidate_verdict: Optional[dict],
        snapshot: Optional[dict],
        *,
        capabilities=None,
        tool_names: Optional[Dict[str, str]] = None,
        served_sources: Optional[Iterable[str]] = None,
        request_mode: str = "deep") -> List[dict]:
    """Check prose/structured measurement-state claims against tracker snapshot.

    Distinguishes:
    * measurement-status claims ("not measured/not called/returned value") —
      checked against the tracker snapshot;
    * evidence judgments ("no clear local edit evidence") and model judgments
      ("existing measurements insufficient") — never treated as status claims;
    * failed vs unmeasured vs untried distinction.
    """
    snap = snapshot if isinstance(snapshot, dict) else {}
    views = derive_tool_views(snap)
    measured_sources = dict(views.get("measured_sources") or {})
    failed_sources = set(views.get("failed_sources") or set())
    failed_reasons = dict(views.get("failed_reasons") or {})
    served = list(served_sources or views.get("served_sources") or ())
    if not served and capabilities is not None:
        served = [binding.source_name for binding in getattr(capabilities, "tools", ())]
    bindings = _source_bindings(capabilities, served, tool_names)
    findings: List[dict] = []
    seen = set()

    def add(item: Optional[dict]):
        if not item:
            return
        details = item.get("details") or {}
        if item.get("category") == "measurement_state":
            key = (
                item["code"], details.get("source"), details.get("tool"),
                tuple(details.get("sources") or ()),
                details.get("actual_state"),
                details.get("field") or details.get("location"))
        else:
            key = (item["code"], details.get("source"),
                   details.get("tool"), details.get("phrase"))
        if key in seen:
            return
        seen.add(key)
        findings.append(item)

    # Keep each authored field separate so a finding can say whether the
    # contradiction is in reasoning, report, or a structured field.
    sections = _iter_text_sections(raw_output, candidate_verdict)
    for field, section_text in sections:
        for sentence in _split_sentences(section_text):
            skipped = _skip_context(sentence)
            for binding in bindings:
                if binding.get("capability") not in (
                        "local_manipulation", "whole_image_origin", None):
                    continue
                # Evidence-judgment sentences are normally not instrument-status
                # claims, but an explicit uncalled-tool negative result such as
                # "PIM 未发现异常" must still be checked when the sentence names
                # that tool (P0-4).
                if skipped and not re.search(_alias_regex(binding["aliases"]),
                                             sentence, re.I):
                    continue
                item = _tool_claim_finding(
                    sentence, binding,
                    measured=binding["source"] in measured_sources,
                    failed=binding["source"] in failed_sources,
                    measured_sources=measured_sources,
                    failed_reasons=failed_reasons)
                add(_attach_location(item, field, sentence))

    def _iter_clause_sites():
        for field, section_text in sections:
            for source_sentence in _split_sentences(section_text):
                for clause in _split_clauses(source_sentence):
                    if clause.strip():
                        yield field, source_sentence, clause.strip()

    local_measured_ids = [
        measured_sources[source] for source in measured_sources
        if any(b["source"] == source and b.get("capability") == "local_manipulation"
               for b in bindings)]
    if local_measured_ids:
        local_bindings = [
            b for b in bindings
            if b.get("capability") == "local_manipulation"]
        measured_local_bindings = [
            b for b in local_bindings
            if b["source"] in measured_sources]
        local_actual_desc = "、".join(
            f"{_display_tool(b)}={measured_sources.get(b['source'])}"
            for b in measured_local_bindings)
        report_texts = [text for field, text in sections if field == "report"]

        def _local_conflict_present(text: str) -> bool:
            for sent in _split_sentences(text):
                for cl in _split_clauses(sent):
                    if _skip_context(cl):
                        continue
                    for pat in _LOCAL_MISSING_PATTERNS:
                        mm = pat.search(cl)
                        if mm and not _local_missing_is_evidence_judgment(
                                cl, mm.group(0)):
                            return True
            return False

        report_has_conflict = any(
            _local_conflict_present(t) for t in report_texts)
        for field, source_sentence, sentence in _iter_clause_sites():
            if _skip_context(sentence):
                continue
            matched = None
            for pattern in _LOCAL_MISSING_PATTERNS:
                candidate = pattern.search(sentence)
                if candidate:
                    matched = candidate.group(0)
                    break
            if not matched:
                continue
            if _local_missing_is_evidence_judgment(sentence, matched):
                continue
            named_bindings = [
                b for b in local_bindings
                if re.search(_alias_regex(b["aliases"]), sentence, re.I)]
            tool_level_claim = bool(
                re.search(r"局部工具", matched)
                or (re.search(r"局部工具", sentence)
                    and not re.search(
                        r"局部(?:内容)?(?:编辑|篡改|修改)?(?:的)?(?:状态)?\s*"
                        r"(?:尚未|未|没有|并未|不曾|还没|暂未)", matched)))
            if tool_level_claim:
                measured_named = [
                    b for b in named_bindings
                    if b["source"] in measured_sources]
                if named_bindings:
                    if not measured_named:
                        # The clause names only unmeasured/failed tool(s):
                        # truthful per-tool status, not a contradiction.
                        continue
                    # Names at least one actually measured tool while saying
                    # the local tool(s) were not measured -> contradiction.
                elif any(b["source"] not in measured_sources
                         for b in local_bindings):
                    # No tool named and another local tool is genuinely
                    # untried/failed: ambiguous wording, audit-only (do not
                    # turn it into a definite factual error).
                    continue
            loc = _location_label(field)
            report_clean = bool(
                field != "report" and report_texts and not report_has_conflict)
            if report_clean:
                report_note = " report 字段已正确记录该测量，需保持各字段一致。"
                fb_tail = ("report 字段已正确记录，请保持各字段一致，"
                           "只需修正该处过时描述。")
            elif report_has_conflict and field != "report":
                report_note = " report 字段也存在相同的过时描述。"
                fb_tail = "请同步修正 reasoning、report 与结构化字段，保持一致。"
            elif field == "report" and report_has_conflict:
                report_note = " report 字段仍包含该过时描述。"
                fb_tail = "请修正 report 字段中的过时描述，并保持各字段一致。"
            else:
                report_note = ""
                fb_tail = "请同步修正 reasoning、report 与结构化字段，保持一致。"
            add(_attach_location(_finding(
                "measurement_state", "local_measured_claimed_unmeasured",
                (
                    f"{loc}中的“{matched}”与当前工具状态冲突：局部编辑实际"
                    f"已测量（{local_actual_desc}）。" + report_note
                ),
                sentence=sentence,
                source_sentence=source_sentence,
                field=field,
                actual_state="measured",
                actual_evidence_ids=local_measured_ids,
                sources=sorted({
                    b["source"] for b in measured_local_bindings}),
                phrase=matched[:160],
                feedback=(
                    f"请将 {loc}中的“{matched}”改为与当前工具状态一致的"
                    f"描述（当前实际：{local_actual_desc}）。{fb_tail}"
                )), field, source_sentence))

    global_measured = [
        source for source in measured_sources
        if snap.get("global_investigation", {}).get("status") == "Measured"
        and any(b["source"] == source
                and b.get("capability") == "whole_image_origin"
                for b in bindings)]
    if not global_measured and snap.get("global_investigation", {}).get("status") == "Measured":
        global_measured = [source for source in measured_sources
                           if any(b["source"] == source
                                  and b.get("capability") == "whole_image_origin"
                                  for b in bindings)]
    if global_measured:
        global_bindings = [
            b for b in bindings if b["source"] in global_measured]
        global_actual_desc = "、".join(
            f"{_display_tool(b)}={measured_sources.get(b['source'])}"
            for b in global_bindings)
        for field, source_sentence, sentence in _iter_clause_sites():
            if _skip_context(sentence):
                continue
            for pattern in _GLOBAL_MISSING_PATTERNS:
                m = pattern.search(sentence)
                if not m:
                    continue
                loc = _location_label(field)
                add(_attach_location(_finding(
                    "measurement_state", "global_measured_claimed_unmeasured",
                    (
                        f"{loc}中的“{m.group(0)}”与当前工具状态冲突：整图来源"
                        f"实际已测量（{global_actual_desc}）。"
                    ),
                    sentence=sentence,
                    source_sentence=source_sentence,
                    field=field,
                    actual_state="measured",
                    actual_evidence_ids=[
                        measured_sources.get(source) for source in global_measured
                        if measured_sources.get(source)],
                    phrase=m.group(0)[:160],
                    feedback=(
                        f"请将 {loc}中的“{m.group(0)}”改为与当前工具状态一致"
                        f"的描述（当前实际：{global_actual_desc}）；保持各字段一致。"
                    )), field, source_sentence))
                break

    unused_sources = [source for source in (views.get("unused_sources") or [])
                      if source in set(served)]
    available_sources = [source for source in (views.get("available_sources") or [])
                         if source in set(served)]
    budget = snap.get("execution_context") or {}
    budget_exhausted = bool(
        (snap.get("budget") or {}).get("exhausted")
        or budget.get("budget_exhausted"))
    if unused_sources or available_sources:
        exec_ctx = snap.get("execution_context") or {}
        tools_allowed_now = exec_ctx.get("tools_allowed")
        phase_now = str(exec_ctx.get("phase") or "")
        permission_watch = (
            tools_allowed_now is None or bool(tools_allowed_now)
            or phase_now in ("", "investigation"))
        for field, source_sentence, sentence in _iter_clause_sites():
            if _skip_context(sentence):
                continue

            def add_here(item, _field=field, _source_sentence=source_sentence):
                add(_attach_location(item, _field, _source_sentence))
            # 1) Explicit false budget-exhaustion claim (checked against the
            #    verdict-time snapshot, not final session state).
            if (not budget_exhausted
                    and _BUDGET_EXHAUSTED_CLAIM_RE.search(sentence)
                    and not _SPECULATIVE_OR_PLAN.search(sentence)
                    and not re.search(r"(?:不|未)(?:需要|必)(?:因为)?[^。]{0,8}预算", sentence)):
                m = _BUDGET_EXHAUSTED_CLAIM_RE.search(sentence)
                add_here(_finding(
                    "measurement_state", "fabricated_budget_or_tool_limitation",
                    (
                        "当前轮预算并未耗尽（"
                        + f"budget_exhausted={str(budget_exhausted).lower()}"
                        + "，未用工具=" + "、".join(sorted(unused_sources or available_sources))
                        + "），但结案文本声称预算耗尽/受限而无法调用工具。"
                    ),
                    sentence=sentence, actual_state="budget_available",
                    phrase=m.group(0)[:160],
                    feedback=(
                        "当前预算并未耗尽；请按实际预算/工具状态改写，"
                        "不要以不存在的预算限制解释未调用工具。")))
                continue
            if (not budget_exhausted and permission_watch
                    and _TOOL_LIMIT_CLAIM_RE.search(sentence)
                    and not _SPECULATIVE_OR_PLAN.search(sentence)):
                m = _TOOL_LIMIT_CLAIM_RE.search(sentence)
                add_here(_finding(
                    "measurement_state", "fabricated_budget_or_tool_limitation",
                    (
                        "仍有可用且未使用的工具（"
                        + "、".join(sorted(unused_sources or available_sources))
                        + "）且当前轮允许调用，但结案文本声称因工具限制无法调用。"
                    ),
                    sentence=sentence, actual_state="tools_available",
                    phrase=m.group(0)[:160],
                    feedback=(
                        "当前仍有可用工具且无工具限制；请如实说明可用工具，"
                        "或改为自主判断“继续测量不会改变结论”。")))
                continue
            # 2) Objective tool-exhaustion claim; value judgments such as
            #    "无可用工具可改变此结论" are not tool-availability claims.
            for pattern in _TOOLS_EXHAUSTED_PATTERNS:
                m = pattern.search(sentence)
                if not m:
                    continue
                if _TOOLS_EXHAUSTED_VALUE_JUDGMENT_RE.search(sentence):
                    continue
                if re.search(r"(?:预算|轮次|额度|次数|expert_calls|model_turns)", sentence, re.I):
                    # Budget sentences are handled by the explicit checks
                    # above; do not re-read sufficiency discussion as a tool
                    # availability claim.
                    continue
                _matched_exhaust = m.group(0)
                _called_claim = bool(re.search(
                    r"(?:已经?|均已|都已|已经全部|全部|均)\s*"
                    r"(?:调用|测量|尝试|使用|执行|运行|扫描)|"
                    r"(?:调用|测量|尝试|使用|执行)\s*完", _matched_exhaust))
                if budget_exhausted and not _called_claim:
                    continue
                real = available_sources or unused_sources
                add_here(_finding(
                    "measurement_state", "available_tools_claimed_exhausted",
                    (
                        "仍有可用/未使用的工具（"
                        + "、".join(sorted(set(real)))
                        + "），但结案文本声称所有工具均已耗尽或不可用。"
                    ),
                    sentence=sentence,
                    actual_state="available",
                    unused_sources=sorted(set(unused_sources)),
                    available_sources=sorted(set(available_sources)),
                    phrase=m.group(0)[:160],
                    feedback=(
                        "仍有未使用且可用的工具（"
                        + "、".join(sorted(set(available_sources or unused_sources)))
                        + "）；请如实说明可用工具状态，不要声称所有工具已耗尽/不可用。"
                    )))
                break

    return findings


_PRIMARY_COMBO_RE = re.compile(
    r"^\s*([A-Za-z][A-Za-z0-9_-]*)\s*[（(]\s*(E-[A-Za-z0-9_-]+)\s*[)）]\s*$")


def normalize_primary_evidence_reference(
        item: str,
        *,
        tokens_by_id: Dict[str, dict],
        call_to_source: Dict[str, str],
        known_sources: Iterable[str],
        measured_sources: Dict[str, str],
        failed_sources: Iterable[str],
) -> dict:
    """Canonicalize one primary_evidence entry without mutating the verdict.

    Accepts exact evidence_id, tool/source name, or an unambiguous composite
    ``source(E-id)``.  The composite is accepted only when the evidence_id is
    in this session, the source matches that token's real source, and the
    measurement is not failed.  Returns a structured audit record; invalid
    references keep their raw form and reason.
    """
    raw = str(item or "")
    record = {"raw": raw, "normalized": None, "method": "raw",
              "status": "unknown", "reason": None}
    key = raw.strip()
    combo = _PRIMARY_COMBO_RE.match(key)
    failed_set = set(failed_sources or ())
    known_set = set(known_sources or ())
    source_aliases = {}
    for src in set(known_set) | set(call_to_source.values()):
        if not src:
            continue
        source_aliases.setdefault(str(src).lower(), str(src))
        short = str(src)[:-len("_expert")] if str(src).endswith("_expert") else str(src)
        source_aliases.setdefault(short.lower(), str(src))
    for call_id, src in (call_to_source or {}).items():
        if call_id and src:
            source_aliases.setdefault(str(call_id).lower(), str(src))
    if combo:
        cited_source, eid = combo.group(1), combo.group(2)
        canonical_source = source_aliases.get(cited_source.strip().lower(), cited_source)
        record["method"] = "source(evidence_id)"
        record["normalized"] = eid if canonical_source == cited_source else f"{canonical_source}({eid})"
        if eid not in tokens_by_id:
            record["status"] = "unknown"
            record["reason"] = "primary_evidence_unknown"
            return record
        token = tokens_by_id.get(eid) or {}
        token_source = str(token.get("source") or "")
        if str(canonical_source) != token_source:
            record["status"] = "source_mismatch"
            record["reason"] = "primary_evidence_source_mismatch"
            return record
        if token_source in failed_set or str(token.get("status", "")).lower() == "failed":
            record["status"] = "failed"
            record["reason"] = "primary_evidence_failed_measurement"
            return record
        if token_source in measured_sources:
            record["status"] = "measured"
            record["normalized"] = eid
            return record
        record["status"] = "unmeasured"
        record["reason"] = "primary_evidence_unmeasured_expert"
        return record
    if key in tokens_by_id:
        token = tokens_by_id[key]
        source = token.get("source")
        status = str(token.get("status", "measured") or "measured").lower()
        record.update(normalized=key, method="evidence_id",
                      normalized_source=source)
        if status == "failed" or source in failed_set:
            record.update(status="failed", reason="primary_evidence_failed_measurement")
        elif source in measured_sources:
            record["status"] = "measured"
        else:
            record.update(status="unmeasured", reason="primary_evidence_unmeasured_expert")
        return record
    if key in call_to_source or key in known_set:
        source = call_to_source.get(key, key)
        record.update(method="source", normalized_source=source)
        if source in measured_sources:
            record["status"] = "measured"
        elif source in failed_set:
            record.update(status="failed", reason="primary_evidence_failed_measurement")
        else:
            record.update(status="unmeasured", reason="primary_evidence_unmeasured_expert")
        return record
    record["reason"] = "primary_evidence_unknown"
    return record


def validate_primary_evidence(
        candidate_verdict: Optional[dict],
        snapshot: Optional[dict],
        evidence_chain: Sequence[dict],
        *,
        capabilities=None,
        tool_names: Optional[Dict[str, str]] = None,
        audit_log: Optional[List[dict]] = None,
) -> List[dict]:
    """Check structured primary_evidence references against actual records."""
    verdict = candidate_verdict or {}
    primary = verdict.get("primary_evidence")
    if not isinstance(primary, list):
        return []
    views = derive_tool_views(snapshot)
    measured_sources = dict(views.get("measured_sources") or {})
    failed_sources = set(views.get("failed_sources") or set())
    failed_reasons = dict(views.get("failed_reasons") or {})
    served_sources = set(views.get("served_sources") or set())
    tokens_by_id = {}
    for token in evidence_chain or []:
        if isinstance(token, dict) and token.get("evidence_id"):
            tokens_by_id[str(token["evidence_id"])] = token
    call_to_source = {
        str(token.get("call_id")): token.get("source")
        for token in evidence_chain or []
        if isinstance(token, dict) and token.get("call_id") and token.get("source")
    }
    for source, call_id in (tool_names or {}).items():
        if source and call_id:
            call_to_source.setdefault(str(call_id), str(source))
    if capabilities is not None:
        for binding in getattr(capabilities, "tools", ()):
            call_to_source.setdefault(binding.call_id, binding.source_name)
            if binding.source_name in served_sources:
                served_sources.add(binding.source_name)
    # Also accept call IDs / source names as citations when bound to a token
    # that actually exists in this session (served-but-unmeasured is handled
    # below as primary_evidence_unmeasured_expert, not unknown).
    known_sources = (set(measured_sources) | failed_sources | served_sources)
    out = []
    for item in primary:
        if not isinstance(item, str) or not item.strip():
            continue
        key = item.strip()
        normalized = normalize_primary_evidence_reference(
            key, tokens_by_id=tokens_by_id, call_to_source=call_to_source,
            known_sources=known_sources, measured_sources=measured_sources,
            failed_sources=failed_sources)
        if audit_log is not None:
            audit_log.append(copy.deepcopy(normalized))
        if normalized.get("method") == "source(evidence_id)":
            reason = normalized.get("reason")
            if reason is None and normalized.get("status") == "measured":
                continue
            eid = (normalized.get("normalized") or "").replace(
                str(normalized.get("normalized", "")).split("(")[0] + "(", ""
            ).rstrip(")") if "(" in str(normalized.get("normalized") or "") else normalized.get("normalized")
            combo = _PRIMARY_COMBO_RE.match(key)
            cited_source = combo.group(1) if combo else ""
            real_eid = combo.group(2) if combo else ""
            if reason == "primary_evidence_unknown":
                out.append(_finding(
                    "evidence_citation", "primary_evidence_unknown",
                    f"primary_evidence 组合引用 {key} 中的 evidence_id 在本会话不存在。",
                    cited=key, evidence_id=real_eid, actual_state="absent",
                    raw=key, normalized=normalized.get("normalized"),
                    normalization_method="source(evidence_id)",
                    failure_reason=reason))
            elif reason == "primary_evidence_source_mismatch":
                token_source = (tokens_by_id.get(real_eid) or {}).get("source")
                out.append(_finding(
                    "evidence_citation", "primary_evidence_source_mismatch",
                    f"primary_evidence 组合引用 {key} 的专家名与 {real_eid} "
                    f"实际来源 {token_source} 不一致；不能自动改成正确专家。",
                    cited=key, evidence_id=real_eid, cited_source=cited_source,
                    token_source=token_source, actual_state="mismatch",
                    raw=key, normalized=normalized.get("normalized"),
                    normalization_method="source(evidence_id)",
                    failure_reason=reason))
            elif reason == "primary_evidence_failed_measurement":
                out.append(_finding(
                    "evidence_citation", "primary_evidence_failed_measurement",
                    f"primary_evidence 组合引用 {key} 指向失败测量，不能作为支持证据。",
                    cited=key, evidence_id=real_eid, source=cited_source,
                    actual_state="failed", raw=key,
                    normalized=normalized.get("normalized"),
                    normalization_method="source(evidence_id)",
                    failure_reason=reason))
            elif reason == "primary_evidence_unmeasured_expert":
                out.append(_finding(
                    "evidence_citation", "primary_evidence_unmeasured_expert",
                    f"primary_evidence 组合引用 {key} 的专家尚未成功测量。",
                    cited=key, evidence_id=real_eid, source=cited_source,
                    actual_state="unmeasured", raw=key,
                    normalized=normalized.get("normalized"),
                    normalization_method="source(evidence_id)",
                    failure_reason=reason))
            continue
        if key in tokens_by_id:
            token = tokens_by_id[key]
            status = str(token.get("status", "measured") or "measured").lower()
            source = token.get("source")
            if status == "failed":
                out.append(_finding(
                    "evidence_citation", "primary_evidence_failed_measurement",
                    (
                        f"primary_evidence 引用了失败测量 {key}"
                        f"（{source or '未知'}），失败结果不能作为支持证据。"
                    ),
                    cited=key, source=source,
                    actual_state="failed",
                    failure_reason=failed_reasons.get(source),
                    feedback=f"请从 primary_evidence 移除失败测量 {key}，或改用有效证据。"))
            continue
        if key in call_to_source or key in known_sources:
            source = call_to_source.get(key, key)
            if source in measured_sources:
                continue
            if source in failed_sources:
                out.append(_finding(
                    "evidence_citation", "primary_evidence_failed_measurement",
                    (
                        f"primary_evidence 引用了执行失败的专家 {key}"
                        f"（{source}），失败结果没有有效测量。"
                    ),
                    cited=key, source=source,
                    actual_state="failed",
                    failure_reason=failed_reasons.get(source),
                    feedback=f"请从 primary_evidence 移除失败专家 {key}。"))
                continue
            out.append(_finding(
                "evidence_citation", "primary_evidence_unmeasured_expert",
                (
                    f"primary_evidence 引用了尚未调用/未测量的专家 {key}"
                    f"（{source}），该专家没有本轮测量结果。"
                ),
                cited=key, source=source,
                actual_state="unmeasured",
                feedback=(
                    f"{key} 尚未测量，不能作为 primary_evidence；请改用"
                    "已投递的 evidence_id 或移除该引用。")))
            continue
        out.append(_finding(
            "evidence_citation", "primary_evidence_unknown",
            f"primary_evidence 引用了本会话不存在的证据/专家 {key}。",
            cited=key,
            actual_state="absent",
            feedback=(
                f"本会话没有 {key} 对应的测量记录；请只引用实际投递的"
                " evidence_id/专家，或移除该引用。")))
    return out


def validate_label_consistency(
        candidate_verdict: Optional[dict],
        *,
        request_mode: str = "deep",
        has_local_capability: bool = True,
        evidence_chain: Optional[Sequence[dict]] = None,
        snapshot: Optional[dict] = None,
) -> List[dict]:
    """Final label/schema contract checks (labels are never edited here)."""
    verdict = candidate_verdict or {}
    out: List[dict] = []
    if request_mode != "deep":
        return out
    overall = verdict.get("verdict")
    # certainty is part of the deep formal verdict schema: Real/Fake require
    # High/Medium/Low and Uncertain requires null.  Check it as an objective
    # defect so an invalid value is corrected or fails validation; it is never
    # silently normalized to null and accepted (P0-5).
    _, cert_problems = certainty_issues(verdict, overall)
    if cert_problems:
        out.append(_finding(
            "label_consistency", "certainty_invalid",
            "certainty 字段不符合当前正式schema：" + "；".join(cert_problems),
            overall=overall, certainty=verdict.get("certainty"),
            issues=list(cert_problems),
            feedback=(
                "certainty 与总体标签不一致；请保留现有证据判断，Uncertain 时"
                " certainty 写 null，Real/Fake 时写 High/Medium/Low；"
                "不要为了让字段合法而改变证据结论。")))
    if not has_local_capability:
        return out
    local = verdict.get("local_manipulation")
    if local == "Tampered" and overall != "Fake":
        out.append(_finding(
            "label_consistency", "local_tampered_overall_not_fake",
            (
                f"local_manipulation=Tampered 但总体 verdict={overall}；"
                "规则要求局部 Tampered 时总体必须为 Fake。"
            ),
            local=local, overall=overall,
            feedback=(
                "请基于已有证据重新输出一致的正式裁决：若保留有证据支持的"
                "局部 Tampered，总体 verdict 必须为 Fake；只有依据具体证据"
                "认为 Tampered 不成立时，才可修改局部标签并说明证据依据。"
                "不要仅为满足标签一致性而降级。")))
    if local is not None:
        allowed_local = {"Tampered", "Not tampered", "Uncertain",
                         "Not applicable"}
        if str(local) not in allowed_local:
            out.append(_finding(
                "label_consistency", "illegal_local_label",
                f"local_manipulation={local!r} 不是合法标签。",
                local=local,
                feedback="local_manipulation 只能是 Tampered / Not tampered / Uncertain。"))
        elif local == "Not applicable":
            out.append(_finding(
                "label_consistency", "local_not_applicable_removed",
                "local_manipulation=Not applicable 已不合法。",
                local=local,
                feedback="请用 Tampered / Not tampered / Uncertain 表达局部判断。"))
    if overall is not None and overall not in ("Real", "Fake", "Uncertain"):
        out.append(_finding(
            "label_consistency", "illegal_overall_label",
            f"总体 verdict={overall!r} 不是合法标签。",
            overall=overall,
            feedback="总体 verdict 只能是 Real / Fake / Uncertain。"))
    # Definite local judgment requires a valid local measurement.
    srcs = {
        token.get("source") for token in (evidence_chain or [])
        if isinstance(token, dict)
        and token.get("source")
        and token.get("status", "measured") != "failed"
        and str(token.get("capability") or "")
        in ("local_manipulation", "")
    }
    # capability may be absent in old/direct unit fixtures; callers pass
    # actual evidence chain; pre-filter only when capability exists.
    if local in ("Tampered", "Not tampered") and (
            evidence_chain is not None or snapshot is not None):
        local_tokens = [
            token for token in evidence_chain or []
            if isinstance(token, dict)
            and token.get("status", "measured") != "failed"
            and (token.get("capability") == "local_manipulation"
                 or any(name in str(token.get("source") or "").lower()
                        for name in ("trufor", "pim")))
        ]
        snapshot_local_measured = bool(
            isinstance(snapshot, dict)
            and (snapshot.get("local_investigation") or {}).get("status")
            == "Measured")
        if not local_tokens and not snapshot_local_measured:
            out.append(_finding(
                "label_consistency", "local_judgment_without_measurement",
                (
                    f"local_manipulation={local} 是明确局部判断，但本会话"
                    "没有有效局部测量。"
                ),
                local=local,
                feedback=(
                    "明确局部判断需要有效局部测量；请先调用可用局部工具，"
                    "或在无局部测量时输出 local_manipulation=Uncertain。"
                )))
    return out


def evaluate_objective_facts(
        raw_output: str,
        candidate_verdict: Optional[dict],
        snapshot: Optional[dict],
        evidence_chain: Sequence[dict],
        *,
        capabilities=None,
        tool_names: Optional[Dict[str, str]] = None,
        served_sources: Optional[Iterable[str]] = None,
        request_mode: str = "deep",
        has_local_capability: bool = True,
        ledger=None,
        ledger_findings: Optional[Sequence[dict]] = None,
        region_findings: Optional[Sequence[dict]] = None,
        structured_region_findings: Optional[Sequence[dict]] = None,
) -> dict:
    """Run all always-on objective-fact checks for one formal verdict.

    Callers may pass precomputed region/ledger findings so existing helper
    implementations remain the single source of those judgments; this module
    is the one aggregator and status/issue schema.
    """
    issues: List[dict] = []
    measurement = validate_measurement_state(
        raw_output, candidate_verdict, snapshot,
        capabilities=capabilities, tool_names=tool_names,
        served_sources=served_sources, request_mode=request_mode)
    issues.extend(measurement)
    primary_audit: List[dict] = []
    primary = validate_primary_evidence(
        candidate_verdict, snapshot, evidence_chain,
        capabilities=capabilities, tool_names=tool_names,
        audit_log=primary_audit)
    issues.extend(primary)
    label = validate_label_consistency(
        candidate_verdict, request_mode=request_mode,
        has_local_capability=has_local_capability,
        evidence_chain=evidence_chain, snapshot=snapshot)
    issues.extend(label)
    raw_ledger_findings = list(ledger_findings or [])
    for finding in raw_ledger_findings:
        severity = str(finding.get("severity", "defect") or "defect")
        if severity != "defect":
            continue
        kind = str(finding.get("kind") or "evidence_citation")
        why = str(finding.get("why") or finding.get("message")
                  or finding.get("reason") or kind)
        feedback = (
            "请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；"
            "修正不一致的引用并保留真实测量值。"
        )
        field_hint = finding.get("field")
        sentence_hint = finding.get("sentence")
        if kind in {"fabricated_value", "comparison_inequality_mismatch",
                    "misattributed_value", "misattributed_field",
                    "unsupported_rule_threshold"}:
            field_part = f"字段={field_hint}；" if field_hint else ""
            sentence_part = (
                f"原句：“{str(sentence_hint)[:180]}”；"
                if sentence_hint and str(sentence_hint)[:120] not in why else "")
            feedback = (
                f"{field_part}{sentence_part}{why}。请按该字段/候选/实际投递"
                "数值修正引用，保留真实测量值，不要改写测量结果。"
            )
        elif sentence_hint:
            quote = str(sentence_hint)[:180]
            if quote[:120] not in why:
                feedback = (f"原句：“{quote}”；{feedback}")
        issues.append(_finding(
            "evidence_citation", kind, why,
            severity="defect",
            finding=copy.deepcopy(finding),
            feedback=feedback))
    for finding in list(region_findings or []):
        why = str(finding.get("why") or finding.get("message")
                  or finding.get("code") or "region_citation")
        issues.append(_finding(
            "region_spatial", str(finding.get("code") or "region_citation"),
            why, severity=str(finding.get("severity") or "defect"),
            finding=copy.deepcopy(finding),
            feedback=(
                "请按实际候选 bbox、专家归属和空间关系修正区域文字引用；"
                "不同区域结果不能写成同区支持。"
            )))
    for finding in list(structured_region_findings or []):
        why = str(finding.get("why") or finding.get("message")
                  or finding.get("code") or "structured_region_citation")
        issues.append(_finding(
            "region_spatial", str(finding.get("code") or "structured_region_citation"),
            why, severity=str(finding.get("severity") or "defect"),
            finding=copy.deepcopy(finding),
            feedback=(
                "请按实际投递候选与 per_source 归属修正 suspicious_regions 的 "
                "candidate_id/bbox/evidence；不得编造证据归属。"
            )))
    by_category: Dict[str, int] = {}
    for issue in issues:
        cat = issue.get("category") or "other"
        by_category[cat] = by_category.get(cat, 0) + 1
    defects = [issue for issue in issues if issue.get("severity") == "defect"]
    return {
        "schema": SCHEMA,
        "status": "pass" if not defects else "issues",
        "issues": issues,
        "defects": defects,
        "by_category": by_category,
        "ledger": ledger,
        "measurement_state": {
            "status": "pass" if not measurement else "issues",
            "findings": measurement,
        },
        "evidence_citation": {
            "status": "pass" if not (
                primary or [i for i in issues if i["category"] == "evidence_citation"])
            else "issues",
            "primary_evidence_findings": primary,
            "primary_evidence_audit": primary_audit,
        },
        "region_spatial": {
            "status": "pass" if not (
                region_findings or structured_region_findings) else "issues",
        },
        "label_consistency": {
            "status": "pass" if not label else "issues",
            "findings": label,
        },
    }


def format_objective_feedback(
        issues: Sequence[dict], *,
        extra_final_only: bool = False,
        allowed_actions: Optional[Sequence[str]] = None,
        allow_retest: bool = False,
        allowed_tools: Optional[Sequence[str]] = None,
        request_mode: str = "deep",
        include_contract: bool = True) -> str:
    """Short merged feedback: contradiction + true record + unified action contract.

    ``include_contract=False`` is for callers that append one shared closing /
    normal-action contract at the end of a merged message (§14.199.2c), so the
    protocol footer is not repeated twice in one feedback.
    """
    from mllm.output_protocol import closing_contract_cn, normal_review_contract_cn
    lines = ["[System: 客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突："]
    seen = set()
    seen_feedback = set()
    for issue in issues:
        msg = str(issue.get("message") or issue.get("feedback") or "").strip()
        if not msg or msg in seen:
            continue
        seen.add(msg)
        details = issue.get("details") if isinstance(issue.get("details"), dict) else {}
        finding = (details.get("finding")
                   if isinstance(details.get("finding"), dict) else {})
        loc = details.get("field") or details.get("location") or finding.get("field")
        sent = (details.get("source_sentence")
                or details.get("sentence")
                or finding.get("sentence"))
        line = f"- {msg}"
        if loc and str(loc) not in msg:
            line += f"（字段/位置：{loc}）"
        if sent and str(sent)[:120] not in msg:
            line = line.rstrip("。；; ") + f"；原句：“{str(sent)[:180]}”。"
        lines.append(line)
        fb = str(issue.get("feedback") or "").strip()
        if (fb and fb not in msg and fb not in line
                and fb not in seen_feedback):
            seen_feedback.add(fb)
            lines.append(f"  修正要求：{fb}")
        if len(seen) >= 6:
            break
    if extra_final_only:
        lines.append(
            "请基于已有证据修正上述冲突并重新输出完整正式裁决。")
        if include_contract:
            lines.append(closing_contract_cn(
                request_mode, stage="extra_final_only"))
    elif allow_retest and allowed_tools:
        if include_contract:
            lines.append("当前允许的动作：" + normal_review_contract_cn(
                request_mode, allowed_tools=allowed_tools))
        else:
            lines.append(
                "请基于当前仍可调用的工具继续调查，或基于已有证据重写正式裁决。")
    else:
        lines.append(
            "当前只允许基于已有证据重写正式裁决（不要调用新专家）；"
            "请修正上述与真实记录冲突的断言/引用，保留真实测量状态与证据，"
            "最终标签由你决定。")
        if include_contract:
            lines.append(closing_contract_cn(
                request_mode, stage="objective_correction"))
    lines.append("控制器不会替你修改标签、报告或候选事实。]")
    return "\n".join(lines)


def merge_feedback_parts(
        objective_issues: Sequence[dict],
        other_notes: Sequence[str],
        *,
        extra_final_only: bool = False,
        allow_retest: bool = False,
        allowed_tools: Optional[Sequence[str]] = None,
        request_mode: str = "deep",
        header: str = "同一份结案的复核意见") -> Optional[str]:
    """Combine objective and LAST CHECK feedback into one model message."""
    parts: List[str] = []
    if objective_issues:
        parts.append(format_objective_feedback(
            objective_issues, extra_final_only=extra_final_only,
            allow_retest=allow_retest, allowed_tools=allowed_tools,
            request_mode=request_mode))
    for note in other_notes or ():
        text = str(note or "").strip()
        if not text:
            continue
        if parts and text == parts[-1]:
            continue
        parts.append(text)
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    body = "\n".join(
        item.removeprefix("[System: ").removesuffix("]")
        for item in parts if item)
    return f"[System: {header}（客观事实与 LAST CHECK 合并，只发送一次）\n{body}]"


# ---------------------------------------------------------------------------
# Validation results / adoption manager
# ---------------------------------------------------------------------------

class ValidationCandidateManager:
    """Explicit record of every formal-verdict candidate and its validation.

    The controller never loses the original model output/verdict or an invalid
    correction.  A correction is adopted only when the caller marks it legal
    after protocol/label/objective checks; otherwise the prior candidate is
    retained only if it itself passed the applicable objective checks, and the
    final failure is explicit.
    """

    def __init__(self) -> None:
        self.candidates: List[dict] = []
        self._counter = 0
        self.final_adopted: Optional[dict] = None

    def add(self, *, raw_output: str, parsed_verdict: Optional[dict],
            entry: str, objective_result: Optional[dict] = None,
            protocol_valid: bool = True, legal_verdict: bool = True,
            has_report: bool = True, parent_id: Optional[str] = None,
            source: str = "model", reason: Optional[str] = None) -> dict:
        self._counter += 1
        candidate_id = f"v{self._counter}"
        issues = list((objective_result or {}).get("issues") or [])
        defects = [issue for issue in issues
                   if issue.get("severity", "defect") == "defect"]
        record = {
            "candidate_id": candidate_id,
            "parent_id": parent_id,
            "entry": entry,
            "source": source,
            "raw_output": raw_output,
            "parsed_verdict": copy.deepcopy(parsed_verdict or {}),
            "protocol_valid": bool(protocol_valid),
            "legal_verdict": bool(legal_verdict),
            "has_report": bool(has_report),
            "objective_status": (
                "pass" if (objective_result or {}).get("status") == "pass"
                and not defects
                else "issues" if issues else "not_checked"),
            "objective_issues": copy.deepcopy(issues),
            "objective_result_summary": {
                "schema": (objective_result or {}).get("schema"),
                "by_category": copy.deepcopy(
                    (objective_result or {}).get("by_category") or {}),
                "status": (objective_result or {}).get("status"),
            },
            "adopted": False,
            "rejected_reason": reason,
        }
        self.candidates.append(record)
        return record

    def mark_adopted(self, candidate_id: str,
                     reason: Optional[str] = None) -> Optional[dict]:
        record = self.get(candidate_id)
        if record is None:
            return None
        for item in self.candidates:
            if item["candidate_id"] == candidate_id:
                item["adopted"] = True
                item["rejected_reason"] = None
                item["adoption_reason"] = reason
            else:
                if item.get("adopted"):
                    item["adopted"] = False
            # A final record has exactly one adopted candidate.
        self.final_adopted = {
            "candidate_id": candidate_id,
            "entry": record.get("entry"),
            "source": record.get("source"),
            "reason": reason,
        }
        return record

    def reject(self, candidate_id: str, reason: str) -> Optional[dict]:
        record = self.get(candidate_id)
        if record is None:
            return None
        for item in self.candidates:
            if item["candidate_id"] == candidate_id:
                item["adopted"] = False
                item["rejected_reason"] = reason
        if self.final_adopted and self.final_adopted.get("candidate_id") == candidate_id:
            self.final_adopted = None
        return record

    def get(self, candidate_id: Optional[str]) -> Optional[dict]:
        if not candidate_id:
            return None
        return next((item for item in self.candidates
                     if item["candidate_id"] == candidate_id), None)

    def latest_passing(self, *,
                       require_objective: bool = True) -> Optional[dict]:
        for item in reversed(self.candidates):
            if not item.get("protocol_valid") or not item.get("legal_verdict"):
                continue
            if not item.get("has_report"):
                continue
            if require_objective and item.get("objective_status") != "pass":
                continue
            return item
        return None

    def to_dict(self, *, failure_reason: Optional[str] = None) -> dict:
        return {
            "schema": PIPELINE_SCHEMA,
            "candidates": copy.deepcopy(self.candidates),
            "final_adopted": copy.deepcopy(self.final_adopted),
            "failure_reason": failure_reason,
            "adopted_count": sum(1 for item in self.candidates
                                 if item.get("adopted")),
            "rejected_count": sum(1 for item in self.candidates
                                  if item.get("rejected_reason")),
        }
