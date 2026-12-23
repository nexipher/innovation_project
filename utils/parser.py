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
from utils.format_quality import detect_degenerate_repetition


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

    # §14.181: planning fields are extracted by label, never by a fixed
    # position, so both the legacy order (Region first) and the deep order
    # (Visual Observation -> Suspected Anomalies -> Suspected Region) parse.
    _RE_PLANNING_FIELD = re.compile(
        r"(Visual\s+Observation|视觉观察|Suspected\s+Anomalies|疑似异常|"
        r"Suspected\s+Region|可疑区域|"
        r"Tool\s+Target\s*(?:&|and|与)\s*Hypothesis|"
        r"工具目标\s*(?:与|&|和)?\s*假设|工具目标)\s*[:：]\s*",
        re.IGNORECASE,
    )
    _PLANNING_FIELD_CANON = {
        "visual observation": "Visual Observation",
        "视觉观察": "Visual Observation",
        "suspected anomalies": "Suspected Anomalies",
        "疑似异常": "Suspected Anomalies",
        "suspected region": "Suspected Region",
        "可疑区域": "Suspected Region",
        "tool target & hypothesis": "Tool Target & Hypothesis",
        "tool target and hypothesis": "Tool Target & Hypothesis",
        "tool target 与 hypothesis": "Tool Target & Hypothesis",
        "工具目标假设": "Tool Target & Hypothesis",
        "工具目标与假设": "Tool Target & Hypothesis",
        "工具目标&假设": "Tool Target & Hypothesis",
        "工具目标和假设": "Tool Target & Hypothesis",
        "工具目标": "Tool Target & Hypothesis",
    }

    @classmethod
    def parse_planning_fields(cls, text: str) -> Dict[str, str]:
        """Extract planning fields by label (order-independent)."""
        raw = str(text or "")
        planning = cls.parse_planning(raw)
        if planning is not None:
            raw = planning
        matches = list(cls._RE_PLANNING_FIELD.finditer(raw))
        fields: Dict[str, str] = {}
        for index, match in enumerate(matches):
            key_raw = re.sub(r"\s+", " ", match.group(1)).strip().lower()
            key = cls._PLANNING_FIELD_CANON.get(key_raw)
            if key is None:
                if "visual" in key_raw or "视觉" in key_raw:
                    key = "Visual Observation"
                elif "anomal" in key_raw or "异常" in key_raw:
                    key = "Suspected Anomalies"
                elif "region" in key_raw or "区域" in key_raw:
                    key = "Suspected Region"
                else:
                    key = "Tool Target & Hypothesis"
            end = (matches[index + 1].start()
                   if index + 1 < len(matches) else len(raw))
            value = raw[match.end():end]
            value = re.split(
                r"</planning>|</reasoning>|<call_|</call_|<\|",
                value, maxsplit=1)[0]
            fields.setdefault(key, value.strip())
        return fields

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
        calls, verdicts, unclosed, _stripped = cls._scan_top_level(text)
        if unclosed or calls or len(verdicts) != 1:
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
    def _scan_top_level(cls, text: str,
                        known_tools: Optional[Iterable[str]] = None):
        """Scan only the outer level of a turn.

        Planning/reasoning blocks and the JSON inside a verdict are opaque:
        a tag quoted in either is not an action.  The verdict JSON is returned
        verbatim; only the outer action tags are counted.  An unterminated
        planning/reasoning/verdict block is reported as ``unclosed`` and no
        action after it is exposed.
        """
        text = text or ""
        allowed = set(cls.CALLABLE_TOOLS if known_tools is None else known_tools)
        calls: List[Tuple[str, Optional[List[int]]]] = []
        verdicts: List[str] = []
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
        return calls, verdicts, unclosed, "".join(parts)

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
        calls, verdicts, unclosed, _stripped = cls._scan_top_level(
            text, known_tools=known_tools)
        if unclosed:
            return {"calls": [], "verdict": False, "violation": "unclosed_output"}
        verdict = bool(verdicts)
        violation = None
        if calls and verdict:
            violation = "call_and_verdict"
        elif len(calls) > 1:
            violation = "multiple_calls"
        elif len(verdicts) > 1:
            violation = "multiple_verdicts"
        return {"calls": calls, "verdict": verdict, "violation": violation}

    @classmethod
    def has_verdict(cls, text: str) -> bool:
        """Check for exactly one top-level <verdict> tag."""
        _calls, verdicts, unclosed, _stripped = cls._scan_top_level(text)
        return not unclosed and len(verdicts) == 1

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
        calls, _verdicts, unclosed, _stripped = cls._scan_top_level(text)
        return not unclosed and bool(calls)

    # ------------------------------------------------------------------
    # §14.163: format diagnosis, structural repair, retry taxonomy
    # ------------------------------------------------------------------
    _FORMAT_VERDICT_REQUIRED_FIELDS = (
        "verdict", "local_manipulation", "suspicious_regions",
        "certainty", "primary_evidence", "report",
    )

    @classmethod
    def _parse_verdict_json(cls, json_str: str) -> Tuple[Optional[dict], Optional[str]]:
        """Parse verdict JSON with the same compatibility repair as parse_verdict."""
        text = (json_str or "").strip()
        if not text:
            return None, "empty JSON"
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            try:
                obj = json.loads(text.replace("'", '"'))
            except json.JSONDecodeError:
                return None, str(exc)
        if not isinstance(obj, dict):
            return None, "verdict JSON must be an object"
        return obj, None

    @classmethod
    def _verdict_fields_complete(cls, obj: Optional[dict]) -> bool:
        """Whether a structurally repaired verdict has the full deep schema.

        Structural repair is deliberately conservative: a missing/partial JSON
        payload must still go back to the model instead of being guessed.
        """
        if not isinstance(obj, dict):
            return False
        if any(key not in obj for key in cls._FORMAT_VERDICT_REQUIRED_FIELDS):
            return False
        if obj.get("verdict") not in ("Real", "Fake", "Uncertain"):
            return False
        if obj.get("local_manipulation") not in (
                "Tampered", "Not tampered", "Uncertain"):
            return False
        if not isinstance(obj.get("suspicious_regions"), list):
            return False
        if obj.get("certainty") not in (None, "High", "Medium", "Low"):
            return False
        if not isinstance(obj.get("primary_evidence"), list):
            return False
        if not isinstance(obj.get("report"), str) or not obj["report"].strip():
            return False
        return True

    @classmethod
    def _unmatched_prose_opener(cls, text: str):
        """Return (tag, start, end) for a uniquely unclosed planning/reasoning tag."""
        for tag in ("planning", "reasoning"):
            opens = list(re.finditer(
                rf"<{tag}\b[^>]*>", text or "", re.I))
            closes = list(re.finditer(
                rf"</{tag}\s*>", text or "", re.I))
            if not opens:
                continue
            if len(opens) == len(closes) + 1:
                # earlier opens must be matched in order; the last open is the
                # single unclosed one.
                ok = True
                for i in range(len(closes)):
                    if closes[i].start() < opens[i].end():
                        ok = False
                        break
                if ok and closes and closes[0].start() < opens[-1].end():
                    # opener before earlier closes is the unmatched one; this
                    # shape is ambiguous for conservative repair.
                    continue
                if ok:
                    return tag, opens[-1].start(), opens[-1].end()
            elif len(opens) != len(closes):
                return None
        return None

    @classmethod
    def repair_structural_output(cls, text: str,
                                 protocol_mode: str = "normal",
                                 known_tools: Optional[Iterable[str]] = None
                                 ) -> Optional[dict]:
        """Deterministically insert only missing structural closing tags.

        Supported conservative repairs:
          * unclosed <planning>/<reasoning> followed by exactly one complete
            valid action/verdict, e.g. ``<reasoning>...<verdict>{json}</verdict>``
            missing ``</reasoning>``;
          * an unclosed <verdict> whose JSON object is complete and unique;
          * combinations of the above (e.g. missing ``</reasoning>`` and
            ``</verdict>``).

        Never edits tag names, JSON values, scores, reasons, candidates or
        tool choices.  Multiple actions, ambiguous/unclosed payloads, invalid
        JSON and incomplete verdict fields are NOT repaired.
        """
        raw = text or ""
        if not raw.strip():
            return None
        calls, verdicts, unclosed, _stripped = cls._scan_top_level(
            raw, known_tools=known_tools)
        if unclosed is None:
            return None
        prose = cls._unmatched_prose_opener(raw)
        # If the scanner says unclosed is prose, the regex scan must agree.
        if unclosed in ("planning", "reasoning"):
            if prose is None or prose[0] != unclosed:
                return None
        elif prose is not None and prose[0] != unclosed:
            # scanner stopped at an unclosed verdict after a properly closed
            # prose block; no unmatched prose opener expected
            return None

        # Locate verdict blocks (opening tags outside JSON strings).
        verdict_opens = list(re.finditer(r"<verdict\b[^>]*>", raw, re.I))
        call_tags = list(re.finditer(r"<call_([A-Za-z0-9_]+)\b[^>]*>", raw, re.I))
        if len(verdict_opens) > 1:
            return None
        if verdict_opens and call_tags:
            return None
        if len(call_tags) > 1:
            return None

        insertions = []           # (position, text_to_insert)
        repairs = []
        action_summary = None
        if verdict_opens:
            vm = verdict_opens[0]
            open_end = vm.end()
            close_idx = cls._verdict_close_index(raw, open_end)
            if close_idx >= 0:
                payload = raw[open_end:close_idx]
                action_end = close_idx + len("</verdict>")
                trailing = raw[action_end:]
                needs_verdict_close = False
            else:
                # JSON must decode completely; remainder may only be whitespace.
                decoder = json.JSONDecoder()
                rest = raw[open_end:]
                stripped = rest.lstrip()
                lead = len(rest) - len(stripped)
                try:
                    _obj, end_rel = decoder.raw_decode(stripped)
                except json.JSONDecodeError:
                    return None
                json_end = open_end + lead + end_rel
                payload = raw[open_end:json_end]
                trailing = raw[json_end:]
                action_end = json_end
                needs_verdict_close = True
            if trailing.strip():
                return None
            obj, err = cls._parse_verdict_json(payload)
            if err or not cls._verdict_fields_complete(obj):
                return None
            action_start = vm.start()
            if needs_verdict_close:
                insertions.append((action_end, "</verdict>"))
                repairs.append("append_closing_verdict")
            action_summary = {
                "kind": "verdict", "verdict": obj.get("verdict"),
                "local_manipulation": obj.get("local_manipulation"),
                "suspicious_regions_n": len(obj.get("suspicious_regions") or []),
            }
        elif call_tags:
            cm = call_tags[0]
            name = cls._normalize_expert_name(cm.group(1))
            allowed = set(cls.CALLABLE_TOOLS if known_tools is None else known_tools)
            if name not in allowed:
                return None
            close_re = re.compile(rf"</call_{re.escape(cm.group(1))}\s*>", re.I)
            close_m = close_re.search(raw, cm.end())
            if not close_m:
                return None
            action_start = cm.start()
            action_end = close_m.end()
            if raw[action_end:].strip():
                return None
            # Validate call structure on the action itself before inserting.
            action_summary = {"kind": "call", "calls": [name]}
        else:
            return None

        if prose is not None:
            tag, p_start, p_end = prose
            if action_start < p_end:
                return None
            # Insert the missing closing prose tag right before the unique
            # complete action (preserves every original character).
            insertions.append((action_start, f"</{tag}>"))
            repairs.append(f"insert_closing_{tag}_before_{action_summary['kind']}")
        elif unclosed == "verdict":
            if not verdict_opens:
                return None
        else:
            return None

        # Apply insertions from right to left so positions stay valid.
        repaired = raw
        for pos, piece in sorted(insertions, key=lambda x: x[0], reverse=True):
            # Avoid visible punctuation changes: whitespace between prose and
            # action stays untouched.
            repaired = repaired[:pos] + piece + repaired[pos:]
        if repaired == raw:
            return None
        # Prove the repair is insertion-only: deleting exactly the recorded
        # closing tags must recover the original model output byte-for-byte.
        check = repaired
        for pos, piece in sorted(insertions, key=lambda x: x[0], reverse=True):
            if check[pos:pos + len(piece)] != piece:
                return None
            check = check[:pos] + check[pos + len(piece):]
        if check != raw:
            return None
        valid, msg = cls.validate_tag_structure(
            repaired, protocol_mode=protocol_mode)
        if not valid:
            return None
        # Verify the preserved content parses to exactly the same action.
        if action_summary["kind"] == "verdict":
            parsed = cls.parse_verdict(repaired)
            if parsed is None:
                return None
            action_summary["verdict"] = parsed.get("verdict")
            action_summary["local_manipulation"] = parsed.get("local_manipulation")
        else:
            action = cls.protocol_action(repaired, known_tools)
            if not action.get("calls"):
                return None
            action_summary["calls"] = [name for name, _ in action["calls"]]
        return {
            "repair_type": "+".join(repairs),
            "repairs": repairs,
            "inserted_tags": [piece for _, piece in insertions],
            "insertions": [
                {"pos": pos, "text": piece} for pos, piece in insertions],
            "content_preserved": True,
            "repaired_text": repaired,
            "original_sha_len": len(raw),
            "repaired_sha_len": len(repaired),
            "parsed_action": action_summary,
        }

    @classmethod
    def diagnose_format(cls, text: str, protocol_mode: str = "normal",
                        known_tools: Optional[Iterable[str]] = None,
                        generation_stats: Optional[dict] = None) -> dict:
        """Return a structured, accurate format diagnosis.

        Codes (primary ``code``; all applicable in ``flags``):
          valid, unclosed_output, multiple_actions, missing_required_block,
          invalid_json, truncated_generation, repetition_degenerate.
        """
        raw = text or ""
        stats = generation_stats or {}
        truncated = bool(stats.get("truncated"))
        repeat = detect_degenerate_repetition(raw)
        flags: List[str] = []
        if truncated:
            flags.append("truncated_generation")
        if repeat.get("degenerate"):
            flags.append("repetition_degenerate")
        if raw.strip():
            calls, verdicts, unclosed, _stripped = cls._scan_top_level(
                raw, known_tools=known_tools)
        else:
            calls, verdicts, unclosed = [], [], "empty"
        action_violation = None
        if unclosed is None:
            if calls and verdicts:
                action_violation = "call_and_verdict"
            elif len(calls) > 1:
                action_violation = "multiple_calls"
            elif len(verdicts) > 1:
                action_violation = "multiple_verdicts"

        def _with(code: str, message: str, **extra) -> dict:
            all_flags = list(flags)
            if code not in all_flags and code != "valid":
                all_flags.insert(0, code)
            return {
                "code": code, "flags": all_flags, "valid": code == "valid",
                "message": message, "unclosed_tag": unclosed,
                "action_violation": action_violation,
                "truncated": truncated,
                "repetition": repeat,
                "protocol_mode": protocol_mode,
                **extra,
            }

        if unclosed is not None and unclosed != "empty":
            tag = f"<{unclosed}>" if unclosed not in ("planning", "reasoning", "verdict") else f"<{unclosed}>"
            detail = ""
            if repeat.get("degenerate"):
                detail = ("检测到重复段落/周期性循环生成，且输出在到达长度上限或结束前未完成"
                          f"（未闭合标签 {tag}）。请立即停止重复已有说明，不要再次复述；"
                          "基于已获得的专家证据直接输出一个简洁、完整、所有标签闭合的"
                          "合法动作或裁决。已执行的专家结果已经保留，不要重复调用已执行专家。")
                code = "repetition_degenerate"
            elif truncated:
                detail = (f"生成达到长度上限而被截断（未闭合标签 {tag}）。请停止冗长重复，"
                          "基于已有证据输出一个简洁、完整、所有标签闭合的合法动作或裁决；"
                          "不要重复调用已经执行过的专家。")
                code = "truncated_generation"
            else:
                detail = (f"输出标签未闭合：{tag} 缺少对应闭合标签。请补全标签并输出"
                          "一个完整合法的动作或裁决（不要同时输出多个动作）。")
                code = "unclosed_output"
            if protocol_mode == "final":
                detail += (" 本轮是结案/仅重写裁决轮：只接受结构完整、JSON 合法的 <verdict>，"
                           "不接受 <call_*> 或专家调用。")
            else:
                detail += " 必须包含完整的 <planning>/<reasoning> 以及唯一一个 <call_*> 或 <verdict> 标签。"
            return _with(code, detail)
        if action_violation is not None:
            if action_violation == "multiple_verdicts":
                msg = "同一轮出现多个顶层 <verdict>，每轮只能输出一个结论。"
            elif action_violation == "multiple_calls":
                msg = "同一轮出现多个顶层 <call_*>，每轮只能调用一个专家。"
            else:
                msg = ("本轮同时出现了工具调用与结论（或同时出现多个动作），因此都未执行；"
                       "每轮只能保留一个动作：一次工具调用或一个 <verdict>。")
            if protocol_mode == "final":
                msg += " 结案/仅重写裁决轮不接受 <call_*>。"
            return _with("multiple_actions", msg,
                         violation_detail=action_violation)
        # JSON validity for a top-level verdict.
        if verdicts:
            for payload in verdicts:
                obj, err = cls._parse_verdict_json(payload)
                if err:
                    return _with(
                        "invalid_json",
                        f"<verdict> 内的 JSON 无效（{err}）。请只输出 JSON 合法且字段完整的唯一 <verdict>。",
                        json_error=err)
        if protocol_mode == "final":
            if calls:
                return _with(
                    "missing_required_block",
                    "结案/重写裁决轮只接受 <verdict>，不接受 <call_*> 或专家调用。")
            if not verdicts:
                return _with(
                    "missing_required_block",
                    "结案/重写裁决轮缺少 <verdict>；请输出简短的 <reasoning> 和完整 <verdict>，"
                    "也接受结构完整的裸 <verdict>。")
        elif protocol_mode == "normal":
            has_planning = cls.parse_planning(raw) is not None
            has_reasoning = cls.parse_reasoning(raw) is not None
            if not has_planning and not has_reasoning:
                return _with(
                    "missing_required_block",
                    "缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出完整的 reasoning/planning + 唯一动作。")
            if not calls and not verdicts:
                return _with(
                    "missing_required_block",
                    "缺少 <verdict> 或 <call_*> 标签，请输出判定结论或调用法证专家。")
        else:
            return _with("missing_required_block", f"未知输出协议模式：{protocol_mode}")
        # Valid output may still carry diagnostic repetition/flags but is accepted.
        return _with("valid", "",
                     repetition_flags=list(flags))

    @classmethod
    def validate_tag_structure(cls, text: str, protocol_mode: str = "normal"
                               ) -> Tuple[bool, str]:
        """
        Validate that the output contains the minimum required tag structure.

        §14.163: delegates to diagnose_format so client/Parser/controller use
        the same acceptance contract.  normal requires reasoning/planning +
        exactly one top-level call or verdict; final accepts one verdict and
        an optional reasoning block (including a bare complete verdict).
        """
        diagnosis = cls.diagnose_format(text, protocol_mode=protocol_mode)
        if diagnosis["valid"]:
            return True, ""
        return False, diagnosis["message"]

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
