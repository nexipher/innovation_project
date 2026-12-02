"""Scripted assistant turns for the first-round SFT candidate exemplars.

The tool calls still run through the real controller and the real PROBE/TruFor
adapters.  Only the assistant text is pre-written, so a candidate can
demonstrate evidence reading without pretending that Qwen wrote it.  The class
fills `{{PROBE_ID}}` / `{{TRUFOR_ID}}` (and score placeholders) from the
evidence tokens that have actually been delivered so far; it never invents an
evidence id.
"""

from __future__ import annotations

import json
import re
from typing import Dict, List

from mllm.base import BaseMLLMClient

_EVIDENCE_ID = re.compile(r'"evidence_id"\s*:\s*"(E-[0-9a-f]+)"')
_EXPERT = re.compile(r'"expert"\s*:\s*"([^"]+)"')


class ScriptedCandidateMLLM(BaseMLLMClient):
    def __init__(self, outputs: List[str], system_prompt: str = "",
                 name: str = "sft_candidate_scripted",
                 call_order: List[str] | None = None):
        self._outputs = list(outputs)
        self._index = 0
        self.system_prompt = system_prompt
        self._name = name
        self._call_order = list(call_order or [])
        self._delivered: List[dict] = []
        self._generated: List[dict] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def mode(self) -> str:
        return "sft_candidate_scripted"

    def reset(self) -> None:
        self._index = 0
        self._delivered = []
        self._generated = []

    def _evidence(self, history: List[Dict[str, str]]) -> Dict[str, dict]:
        found: Dict[str, dict] = {}
        for turn in history:
            value = turn.get("value") or ""
            if not value.lstrip().startswith("{"):
                continue
            try:
                payload = json.loads(value)
            except ValueError:
                continue
            if not isinstance(payload, dict):
                continue
            expert = payload.get("expert")
            evidence_id = payload.get("evidence_id")
            if expert and evidence_id:
                found[expert] = payload
        return found

    def _fill(self, text: str, history: List[Dict[str, str]]) -> str:
        evidence = self._evidence(history)
        # New capability-interface traces use the stable call ID in `expert`;
        # old traces use the concrete source name.  Accept both so a scripted
        # candidate can be replayed after the interface change.
        probe = (evidence.get("probe_dino_expert")
                 or evidence.get("probe") or {})
        trufor = (evidence.get("trufor_expert")
                  or evidence.get("trufor") or {})
        pim = (evidence.get("pim_expert")
               or evidence.get("pim") or {})
        region = trufor.get("region_summary") or {}

        def _pct(value):
            return f"{float(value) * 100:.1f}%" if isinstance(value, (int, float)) else ""

        def _num(value):
            return f"{float(value):.4f}" if isinstance(value, (int, float)) else ""

        replacements = {
            "{{PROBE_ID}}": probe.get("evidence_id", ""),
            "{{TRUFOR_ID}}": trufor.get("evidence_id", ""),
            "{{PIM_ID}}": pim.get("evidence_id", ""),
            "{{PROBE_SCORE}}": str((probe.get("score") or {}).get("value", "")),
            "{{TRUFOR_SCORE}}": str((trufor.get("score") or {}).get("value", "")),
            # New evidence presentation: region-level summaries, filled from
            # the pack actually delivered in this turn.  Empty if the run used
            # the baseline presentation or no bbox was supplied.
            "{{TRUFOR_REGION_HIGH_PCT}}": _pct(region.get("anomaly_high_fraction")),
            "{{TRUFOR_REGION_LOWCONF_PCT}}": _pct(region.get("low_confidence_fraction")),
            "{{TRUFOR_REGION_CONF_MEAN}}": _num(region.get("confidence_mean")),
            "{{TRUFOR_REGION_PEAK}}": _num(region.get("anomaly_peak")),
            "{{TRUFOR_REGION_NORMALIZED}}": (
                json.dumps(region.get("requested_region_normalized_1000"),
                           ensure_ascii=False)
                if region.get("requested_region_normalized_1000") else ""),
        }
        for key, value in replacements.items():
            text = text.replace(key, value)
        return text

    def generate(self, image_path: str, history: List[Dict[str, str]]) -> str:
        if self._index >= len(self._outputs):
            last_user = ""
            for turn in reversed(history):
                if turn.get("from") == "user":
                    last_user = (turn.get("value") or "")[-1200:]
                    break
            raise RuntimeError(
                f"scripted candidate exhausted after {len(self._outputs)} outputs; "
                f"the controller asked for another turn. Last user message: {last_user!r}")
        output = self._fill(self._outputs[self._index], history)
        self._index += 1
        self._generated.append({"turn": self._index, "output": output,
                                "history_len": len(history)})
        return output

    def call_log(self) -> list:
        return list(self._generated)

    def system_prompt_record(self) -> dict:
        return {"text": self.system_prompt,
                "sha256": __import__("hashlib").sha256(
                    self.system_prompt.encode("utf-8")).hexdigest(),
                "chars": len(self.system_prompt)}
