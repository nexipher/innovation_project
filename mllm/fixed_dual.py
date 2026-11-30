"""Force one whole-image and one local call before the real Qwen speaks.

This is an evaluation-only dialogue mode.  It does **not** replace the model,
the experts, the evidence package or the controller: the wrapper returns
protocol-valid call turns, the existing state machine executes them and injects
their normal evidence tokens, and every later turn is delegated to the same
real Qwen client.  The fixed calls are recorded separately in the session
record so a trace cannot be mistaken for autonomous tool choice.

The baseline is expressed in **capabilities**, not expert names: it forces one
tool with ``whole_image_origin`` and one with ``local_manipulation``, resolved
from the capability registry.  Replacing TruFor or adding a second local tool
therefore does not require editing this baseline.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

from experts.capabilities import CapabilityRegistry, load_registry


def capability_baseline(registry: Optional[CapabilityRegistry] = None,
                        local_call: Optional[str] = None) -> tuple:
    """One whole-image call ID and one local call ID, in registry order."""
    cap_registry = registry or load_registry()
    whole = cap_registry.call_ids_for("whole_image_origin")
    local = cap_registry.call_ids_for("local_manipulation")
    if not whole or not local:
        raise ValueError("固定能力基线需要至少一个整图工具和一个局部工具")
    chosen_local = local_call or local[0]
    if chosen_local not in local:
        raise ValueError(f"{chosen_local!r} 不是已绑定的局部工具：{local}")
    return whole[0], chosen_local


class FixedDualMLLM:
    """A thin, resettable wrapper around the real Qwen client."""

    def __init__(self, client, calls: Optional[Iterable[str]] = None,
                 registry: Optional[CapabilityRegistry] = None,
                 local_call: Optional[str] = None):
        if calls is None:
            calls = capability_baseline(registry, local_call=local_call)
        self._client = client
        self._calls = tuple(calls)
        self._index = 0
        self._forced: List[dict] = []

    def reset(self) -> None:
        self._index = 0
        self._forced = []
        reset = getattr(self._client, "reset", None)
        if callable(reset):
            reset()

    def generate(self, image_path: str, history: List[dict]) -> str:
        if self._index < len(self._calls):
            name = self._calls[self._index]
            self._index += 1
            output = (
                "<planning>\nSuspected Region: none\n</planning>\n"
                f"<call_{name}></call_{name}>"
            )
            self._forced.append({
                "turn": self._index,
                "call": name,
                "raw_output": output,
                "forced": True,
            })
            return output
        return self._client.generate(image_path, history)

    @property
    def forced_calls(self) -> List[dict]:
        return [dict(entry) for entry in self._forced]

    @property
    def mode(self):
        return getattr(self._client, "mode", "")

    @property
    def name(self):
        return getattr(self._client, "name", type(self._client).__name__)

    @property
    def system_prompt(self):
        return getattr(self._client, "system_prompt", "")

    @system_prompt.setter
    def system_prompt(self, value):
        self._client.system_prompt = value

    def identity(self):
        identity = getattr(self._client, "identity", None)
        return identity() if callable(identity) else {}

    def __getattr__(self, name):
        # Everything not overridden (call_log, last_prompt_text, model ids,
        # generation settings, ...) is the real client's own attribute.
        return getattr(self._client, name)
