"""
Regex-based parser for extracting structured forensic tags from MLLM output.

Handles the following XML-like tags:
  <planning>...</planning>
  <call_probe>[ymin, xmin, ymax, xmax]</call_probe>
  <call_npr>[ymin, xmin, ymax, xmax]</call_npr>
  <call_univfd>[ymin, xmin, ymax, xmax]</call_univfd>
  <reasoning>...</reasoning>
  <verdict>{"verdict": "...", "confidence": ..., ...}</verdict>
"""

import json
import re
from typing import Dict, Iterable, List, Optional, Tuple

from config import NORMALIZATION_SCALE


class Parser:
    """Stateless regex-based parser for MLLM forensic output tags."""

    # ------------------------------------------------------------------
    # Regex patterns (compiled once at class level)
    # ------------------------------------------------------------------

    _RE_PLANNING = re.compile(
        r"<planning>\s*(.*?)\s*</planning>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_REASONING = re.compile(
        r"<reasoning>\s*(.*?)\s*</reasoning>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_VERDICT = re.compile(
        r"<verdict>\s*(.*?)\s*</verdict>",
        re.DOTALL | re.IGNORECASE,
    )

    # §14.146 investigation-phase closing action.  It is a top-level action
    # only; a mention inside <planning>/<reasoning> is prose, like <call_x>.
    _RE_FINISH_OPEN = re.compile(
        r"<finish_investigation\b[^>]*>",
        re.IGNORECASE,
    )
    _FINISH_CLOSE = "</finish_investigation>"

    # Generic call tag: captures expert name and bbox
    # §4.17 R9: the bbox is optional.  Every expert measures the whole image,
    # so which region the model names is a diagnostic note, not a requirement
    # — and a model with nothing to point at must not be forced to invent a
    # region before it may consult the statistics.
    _RE_CALL_ANY = re.compile(
        r"<call_(\w+)>\s*"
        r"(?:\[\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?)?\s*"
        r"(?:</call_\w+>)?",
        re.I)

    _RE_CALL = re.compile(
        r"<call_(\w+)>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_\1>",
        re.DOTALL | re.IGNORECASE,
    )

    # Specific call tag patterns for extraction by name
    _RE_CALL_FREQ = re.compile(
        r"<call_freq>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_freq>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_NOISE = re.compile(
        r"<call_noise>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_noise>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_JPEG = re.compile(
        r"<call_jpeg>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_jpeg>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_PROBE = re.compile(
        r"<call_probe>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_probe>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_NPR = re.compile(
        r"<call_npr>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_npr>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_UNIVFD = re.compile(
        r"<call_univfd>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_univfd>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_TRUFOR = re.compile(
        r"<call_trufor>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_trufor>",
        re.DOTALL | re.IGNORECASE,
    )

    _RE_CALL_PIM = re.compile(
        r"<call_pim>\s*\[?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]?\s*</call_pim>",
        re.DOTALL | re.IGNORECASE,
    )

    _CALL_PATTERNS = {
        # 当前工具箱（阶段 4.4）
        "probe": _RE_CALL_PROBE,
        "npr": _RE_CALL_NPR,
        "univfd": _RE_CALL_UNIVFD,
        "trufor": _RE_CALL_TRUFOR,
        "pim": _RE_CALL_PIM,
        "noise": _RE_CALL_NOISE,
        # 退役工具：旧 trace 的解析与 v2 复算仍要认
        "freq": _RE_CALL_FREQ,
        "jpeg": _RE_CALL_JPEG,
    }

    # The names `extract_all_calls` will hand to the controller.  A call tag
    # outside this set is dropped silently — which is why adding a tool means
    # adding it here, and why a test asserts this set covers every expert in
    # the score-semantics registry rather than trusting the absence of an error.
    CALLABLE_TOOLS = tuple(_CALL_PATTERNS)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @classmethod
    def parse_planning(cls, text: str) -> Optional[str]:
        """Extract the content of the <planning> tag, or None."""
        m = cls._RE_PLANNING.search(text)
        return m.group(1).strip() if m else None

    @classmethod
    def parse_reasoning(cls, text: str) -> Optional[str]:
        """Extract the content of the <reasoning> tag, or None."""
        m = cls._RE_REASONING.search(text)
        return m.group(1).strip() if m else None

    @classmethod
    def parse_verdict(cls, text: str) -> Optional[dict]:
        """
        Extract and parse the JSON inside the one legal top-level verdict.

        A literal ``<verdict>`` mentioned inside <planning> or <reasoning> is
        prose, not an action.  A conclusion is adoptable only when the turn
        has exactly one top-level verdict and no top-level call; mixed turns,
        duplicate verdicts and unclosed output return None.  This is the same
        action rule used by the client and the controller.
        """
        calls, verdicts, finishes, unclosed, _stripped = (
            cls._scan_top_level_full(text))
        if unclosed or calls or finishes or len(verdicts) != 1:
            return None
        json_str = verdicts[0].strip()
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Try to repair common issues: single quotes, trailing commas
            try:
                repaired = json_str.replace("'", '"')
                return json.loads(repaired)
            except json.JSONDecodeError:
                return None

    @classmethod
    def parse_call(cls, expert_name: str, text: str) -> List[List[int]]:
        """
        Extract all bbox coordinates from <call_{expert_name}> tags.

        Args:
            expert_name: One of 'freq', 'noise', 'jpeg'.
            text: Raw MLLM output string.

        Returns:
            List of bboxes, each as [ymin, xmin, ymax, xmax] (integers, 0-1000 range).
        """
        pattern = cls._CALL_PATTERNS.get(expert_name)
        if pattern is None:
            return []
        results = []
        for m in pattern.finditer(text):
            bbox = [int(m.group(i)) for i in range(1, 5)]
            results.append(bbox)
        return results

    # ------------------------------------------------------------------
    # Tag normalisation — maps common LLM mistakes to correct tag names
    # ------------------------------------------------------------------
    _TAG_NORMALIZE = {
        # <call_call_*> patterns — LLM doubles the "call_" prefix
        "call_call_freq": "freq",
        "call_call_noise": "noise",
        "call_call_jpeg": "jpeg",
        "call_freq": "freq",
        "call_noise": "noise",
        "call_jpeg": "jpeg",
        # Other common LLM variations
        "call_frequency": "freq",
        "call_noise_residual": "noise",
        "call_jpeg_compression": "jpeg",
        # G7 external detector: the model may reach for the paper's name, the
        # expert's name or the model family.  Keys are what the regex
        # *captures*: `<call_call_probe>` arrives as "call_probe" and
        # `<call_probe_dino>` as "probe_dino".
        "call_probe": "probe",
        "probe_dino": "probe",
        "dino": "probe",
        "aigi": "probe",
        "call_probe_dino": "probe",
        "call_trufor": "trufor",
        "trufor_expert": "trufor",
        "tru for": "trufor",
        "call_pim": "pim",
        "pim_expert": "pim",
    }

    @classmethod
    def _normalize_expert_name(cls, name: str) -> str:
        """Normalise common LLM hallucinated expert names to canonical names."""
        return cls._TAG_NORMALIZE.get(name.lower(), name.lower())

    @classmethod
    def extract_all_calls(cls, text: str,
                          known_tools: Optional[Iterable[str]] = None
                          ) -> List[Tuple[str, Optional[List[int]]]]:
        """
        Extract ALL expert calls (any type) from the text.

        A call may carry a bbox or not: `bbox is None` means "measure the
        image as a whole, I have no region to point at", which is a legal
        request (R9).

        `known_tools` is the session's capability registry: a replacement
        expert may use a call ID (`local_b`) that the historical whitelist
        never heard of.  None keeps the old whitelist for old callers.

        Returns:
            List of (expert_name, bbox_or_None) tuples.
        """
        allowed = set(cls.CALLABLE_TOOLS if known_tools is None else known_tools)
        results = []
        for m in cls._RE_CALL_ANY.finditer(text):
            raw_name = m.group(1)
            expert_name = cls._normalize_expert_name(raw_name)
            if expert_name not in allowed:
                continue
            if m.group(2) is None:
                results.append((expert_name, None))
            else:
                results.append((expert_name, [int(m.group(i)) for i in range(2, 6)]))
        return results

    # A call tag *inside* the planning block is the model naming the tool it
    # is about to consult ("Expert Target & Hypothesis: <call_probe>"), not a
    # second request.  The acceptance batch showed every one of 56 sessions
    # doing this — and the strict reading refused all 160 such turns as
    # "multiple calls", which measured the parser rather than the model.
    _RE_PROSE_OPEN = re.compile(r"<(planning|reasoning)\b[^>]*>", re.I)
    _RE_VERDICT_OPEN = re.compile(r"<verdict\b[^>]*>", re.I)
    _RE_CALL_OPEN = re.compile(r"<call_([A-Za-z0-9_]+)\b[^>]*>", re.I)

    @classmethod
    def _verdict_close_index(cls, text: str, start: int) -> int:
        """Find ``</verdict>`` outside the JSON string.

        A report may legally contain the literal text ``</verdict>`` or an
        escaped quote.  Track double-quoted JSON strings and backslash
        escapes so only a closing tag in the JSON's outer syntax ends the
        block.  Returns -1 when no outer closing tag exists.
        """
        in_string = False
        escaped = False
        lower = text.lower()
        i, n = start, len(text)
        while i < n:
            char = text[i]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                i += 1
                continue
            if char == '"':
                in_string = True
                i += 1
                continue
            if lower.startswith("</verdict>", i):
                return i
            i += 1
        return -1

    @classmethod
    def _scan_top_level_full(cls, text: str,
                             known_tools: Optional[Iterable[str]] = None):
        """Scan the outer level, including §14.146 finish actions.

        Returns ``(calls, verdicts, finishes, unclosed, stripped)``.  Prose
        blocks, verdict JSON and finish_investigation payloads are opaque:
        action-shaped text quoted inside them is not a second action.
        """
        text = text or ""
        allowed = set(cls.CALLABLE_TOOLS if known_tools is None else known_tools)
        calls: List[Tuple[str, Optional[List[int]]]] = []
        verdicts: List[str] = []
        finishes: List[str] = []
        parts: List[str] = []
        unclosed: Optional[str] = None
        i, n = 0, len(text)
        while i < n:
            lt = text.find("<", i)
            if lt < 0:
                parts.append(text[i:])
                break
            parts.append(text[i:lt])
            rest = text[lt:]
            m = cls._RE_PROSE_OPEN.match(rest)
            if m:
                tag = m.group(1).lower()
                close = f"</{tag}>"
                end = text.lower().find(close, lt + m.end())
                if end < 0:
                    unclosed = tag
                    break
                parts.append(" ")
                i = end + len(close)
                continue
            m = cls._RE_VERDICT_OPEN.match(rest)
            if m:
                start = lt + m.end()
                end = cls._verdict_close_index(text, start)
                if end < 0:
                    unclosed = "verdict"
                    break
                verdicts.append(text[start:end])
                # Do not expose action-shaped strings inside the JSON payload.
                parts.append(" ")
                i = end + len("</verdict>")
                continue
            m = cls._RE_FINISH_OPEN.match(rest)
            if m:
                start = lt + m.end()
                end = text.lower().find(cls._FINISH_CLOSE, start)
                if end < 0:
                    unclosed = "finish_investigation"
                    break
                finishes.append(text[start:end])
                parts.append(" ")
                i = end + len(cls._FINISH_CLOSE)
                continue
            m = cls._RE_CALL_OPEN.match(rest)
            if m:
                cm = cls._RE_CALL_ANY.match(text, lt)
                if cm:
                    name = cls._normalize_expert_name(cm.group(1))
                    if name in allowed:
                        bbox = (None if cm.group(2) is None else
                                [int(cm.group(k)) for k in range(2, 6)])
                        calls.append((name, bbox))
                    parts.append(text[lt:cm.end()])
                    i = cm.end()
                    continue
            parts.append("<")
            i = lt + 1
        return calls, verdicts, finishes, unclosed, "".join(parts)

    @classmethod
    def _scan_top_level(cls, text: str,
                        known_tools: Optional[Iterable[str]] = None):
        """Backward-compatible 4-tuple wrapper (§14.145 callers/tests)."""
        calls, verdicts, _finishes, unclosed, stripped = (
            cls._scan_top_level_full(text, known_tools=known_tools))
        return calls, verdicts, unclosed, stripped

    @classmethod
    def strip_prose(cls, text: str) -> str:
        """
        The text the executor acts on: prose and verdict payloads removed.

        A <call_x> or <verdict> inside <planning> or <reasoning> is the model
        *referring* to a tag it used or intends to use ("1. <call_probe> 的
        结果表明…"), not an action.  A tag inside the verdict JSON is data
        (for example a report quoting <reasoning>) and must be preserved by
        the verdict parser, not scanned as an action.  An unterminated prose
        block is removed to the end, so a quoted tag inside malformed output
        is never executed.
        """
        return cls._scan_top_level(text)[3]

    # kept for callers written before the reasoning block was included
    strip_planning = strip_prose

    @classmethod
    def executable_calls(cls, text: str,
                         known_tools: Optional[Iterable[str]] = None):
        """Calls a session may execute: those outside the prose blocks."""
        return cls.extract_all_calls(cls.strip_prose(text), known_tools=known_tools)

    @classmethod
    def prose_only_calls(cls, text: str,
                         known_tools: Optional[Iterable[str]] = None) -> List[str]:
        """
        Experts whose call tags appear *only* inside a prose block.

        This is the shape the acceptance batch showed three times in one
        session: the model writes <call_probe> inside <planning>, so a
        correction that says "include a <call_*> tag" is telling it to do what
        it already did.  Naming the buried tags is what makes the correction
        actionable.
        """
        seen = {name for name, _ in cls.extract_all_calls(text, known_tools)}
        outside = {name for name, _ in cls.executable_calls(text, known_tools)}
        return sorted(seen - outside)

    @classmethod
    def protocol_action(cls, text: str,
                        known_tools: Optional[Iterable[str]] = None) -> dict:
        """
        What one turn did, judged by the single-action protocol (§4.17 R9).

        One tool request or one conclusion — never both, never two requests.
        The parser is where "mixed" is *decided* (rather than the executor
        quietly picking a half), so the controller can answer it with a
        protocol correction and execute nothing.
        """
        calls, verdicts, finishes, unclosed, _stripped = (
            cls._scan_top_level_full(text, known_tools=known_tools))
        if unclosed:
            return {"calls": [], "verdict": False, "violation": "unclosed_output"}
        verdict = bool(verdicts)
        finish = bool(finishes)
        violation = None
        if calls and verdict:
            violation = "call_and_verdict"
        elif calls and finish:
            violation = "call_and_finish"
        elif verdict and finish:
            violation = "finish_and_verdict"
        elif len(calls) > 1:
            violation = "multiple_calls"
        elif len(verdicts) > 1:
            violation = "multiple_verdicts"
        elif len(finishes) > 1:
            violation = "multiple_finishes"
        action = {"calls": calls, "verdict": verdict, "violation": violation}
        if finishes or violation in (
                "call_and_finish", "finish_and_verdict", "multiple_finishes"):
            action["finish"] = finish
            action["finish_count"] = len(finishes)
            action["finish_text"] = (finishes[0].strip()
                                     if len(finishes) == 1 else None)
        return action

    @classmethod
    def parse_finish_investigation(cls, text: str) -> Optional[str]:
        """Return the explanation of a sole top-level finish action, else None."""
        calls, verdicts, finishes, unclosed, _stripped = (
            cls._scan_top_level_full(text))
        if unclosed or calls or verdicts or len(finishes) != 1:
            return None
        return finishes[0].strip()

    @classmethod
    def has_verdict(cls, text: str) -> bool:
        """Check for exactly one top-level <verdict> tag."""
        _calls, verdicts, finishes, unclosed, _stripped = (
            cls._scan_top_level_full(text))
        return not unclosed and not finishes and len(verdicts) == 1

    @classmethod
    def has_call(cls, text: str) -> bool:
        """Check if the text contains a top-level <call_*> tag.

        The bbox is optional (§4.17 R9): `<call_probe></call_probe>` is a
        legal request to measure the whole image.  Using the bbox-requiring
        regex here made those calls look malformed, so every no-bbox call
        burned the client's retries before the controller could execute it.
        A call quoted inside <planning>/<reasoning> or inside a verdict JSON
        string is not a request.
        """
        calls, _verdicts, _finishes, unclosed, _stripped = (
            cls._scan_top_level_full(text))
        return not unclosed and bool(calls)

    @classmethod
    def validate_tag_structure(cls, text: str, protocol_mode: str = "normal"
                               ) -> Tuple[bool, str]:
        """
        Validate that the output contains the minimum required tag structure.

        ``protocol_mode='normal'`` is the ordinary decision turn: it requires
        planning/reasoning and exactly one top-level call or verdict.
        ``protocol_mode='final'`` is a closing/verdict-rewrite turn: it requires
        one verdict, permits a short reasoning block, and also accepts a
        structurally complete bare verdict.  It never permits a tool call.

        Returns:
            (is_valid, error_message). is_valid=False means the output
            is malformed and should trigger a format-correction feedback loop.
        """
        has_planning = cls.parse_planning(text) is not None
        has_reasoning = cls.parse_reasoning(text) is not None
        action = cls.protocol_action(text)

        if action["violation"] == "unclosed_output":
            return False, "存在未闭合的 <planning>/<reasoning>/<verdict>/<finish_investigation>，请补全后重新输出。"
        if action["violation"] == "multiple_verdicts":
            return False, "同一轮出现多个顶层 <verdict>，每轮只能输出一个结论。"
        if action["violation"] == "multiple_calls":
            return False, "同一轮出现多个顶层 <call_*>，每轮只能调用一个专家。"
        if action["violation"] == "multiple_finishes":
            return False, "同一轮出现多个顶层 <finish_investigation>，每轮只能输出一次结束调查。"
        if action["violation"] == "call_and_verdict":
            return False, "同一轮不能同时输出 <call_*> 和 <verdict>，请只输出一个动作。"
        if action["violation"] == "call_and_finish":
            return False, "同一轮不能同时输出 <call_*> 和 <finish_investigation>，请只输出一个动作。"
        if action["violation"] == "finish_and_verdict":
            return False, "同一轮不能同时输出 <finish_investigation> 和 <verdict>，请只输出一个动作。"
        finish = bool(action.get("finish"))

        if protocol_mode == "final":
            if action["calls"] or finish:
                return False, ("结案/重写裁决轮只接受 <verdict>，"
                               "不接受 <call_*>、<finish_investigation> 或专家调用。")
            if not action["verdict"]:
                return False, ("结案/重写裁决轮缺少 <verdict>；"
                               "请输出简短的 <reasoning> 和完整 <verdict>，"
                               "也接受结构完整的裸 <verdict>。")
            return True, ""

        if protocol_mode == "investigation":
            if action["verdict"]:
                return False, ("调查阶段不能输出 <verdict> 或正式裁决 JSON；"
                               "请只输出一个 <call_x> 或一个 <finish_investigation>。")
            if not has_planning and not has_reasoning:
                return False, "缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出。"
            if not action["calls"] and not finish:
                return False, ("缺少 <call_x> 或 <finish_investigation> 标签；"
                               "调查阶段每轮只输出一次专家调用或结束调查动作。")
            return True, ""

        if protocol_mode != "normal":
            return False, f"未知输出协议模式：{protocol_mode}"
        # Must have at least a planning block (first turn) OR reasoning (later turns)
        if not has_planning and not has_reasoning:
            return False, "缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出。"
        if not action["calls"] and not action["verdict"]:
            return False, "缺少 <verdict> 或 <call_*> 标签，请输出判定结论或调用法证专家。"
        return True, ""

    @classmethod
    def extract_bbox_from_text(cls, text: str) -> Optional[List[int]]:
        """
        Fallback: try to extract any bracketed 4-number tuple from text,
        even if XML tags are malformed.  Useful for error recovery.

        Returns:
            [ymin, xmin, ymax, xmax] or None.
        """
        # Look for patterns like [123, 456, 789, 1011] or [123,456,789,1011]
        m = re.search(
            r"\[\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]",
            text,
        )
        if m:
            bbox = [int(m.group(i)) for i in range(1, 5)]
            # Basic sanity: coords should be in [0, NORMALIZATION_SCALE]
            if all(0 <= v <= NORMALIZATION_SCALE for v in bbox):
                return bbox
            # If clearly pixel coords (some > 1000), return as-is for downstream clipping
            return bbox
        return None
