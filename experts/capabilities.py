"""Capability registry: the model-facing call contract, decoupled from experts.

The model must know *which tools this session serves* before it can call one.
What it does not need is the Python class, the source-name spelling or the
weight file behind a tool.  This module keeps those two layers apart:

    call ID (model)  ->  capability (question + evidence kind)  ->  expert

`experts/capability_registry.json` is the single binding table.  Prompts,
dispatch, closing checks and fixed-call baselines read the call ID and the
capability; traces keep the actual expert in `source` and also record the
call ID and capability on every token.

Compatibility:
  * a binding may carry `legacy: true` for retired tools that old sessions
    still replay;
  * resolution accepts both the call ID and the expert's `source_name`;
  * old traces that have no `call_id` resolve through the source name.

The registry is deliberately data, not code.  Adding a local expert means
adding one tool entry and one `expert` instance in `build_pipeline`; it must
not mean editing the prompt or the coverage checks.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from config import PROJECT_ROOT

REGISTRY_PATH = Path(PROJECT_ROOT) / "experts" / "capability_registry.json"
SCHEMA = 1
CAPABILITY_FIELDS = ("display_name", "question", "model_description",
                     "provides", "verdict_field")
TOOL_FIELDS = ("expert", "capability", "order")


class CapabilityError(ValueError):
    """A malformed binding table — loud, never a silent fallback."""


@dataclass(frozen=True)
class Capability:
    key: str
    display_name: str
    question: str
    model_description: str
    provides: str
    verdict_field: str

    @property
    def is_global(self) -> bool:
        return self.key == "whole_image_origin"

    @property
    def is_local(self) -> bool:
        return self.key == "local_manipulation"


@dataclass(frozen=True)
class ToolBinding:
    call_id: str
    source_name: str
    capability: str
    order: int
    legacy: bool = False
    model_note: str = ""
    artifacts: Tuple[str, ...] = ()
    aliases: Tuple[str, ...] = ()

    def aliases_for_model(self) -> Tuple[str, ...]:
        """Names the model may plausibly use for this tool in prose."""
        names = [self.call_id, self.source_name, *self.aliases]
        # A source name with the "_expert" suffix is often shortened by the
        # model; keep the stem as an alias as well.
        if self.source_name.endswith("_expert"):
            names.append(self.source_name[:-len("_expert")])
        seen = []
        for name in names:
            if name and name.lower() not in {item.lower() for item in seen}:
                seen.append(name)
        return tuple(seen)


class CapabilityRegistry:
    """Validated capabilities and their tool bindings."""

    def __init__(self, capabilities: Dict[str, Capability],
                 tools: Sequence[ToolBinding]):
        self.capabilities = dict(capabilities)
        self.tools = tuple(sorted(tools, key=lambda item: (item.order, item.call_id)))
        self._by_call: Dict[str, ToolBinding] = {}
        self._by_source: Dict[str, ToolBinding] = {}
        for binding in self.tools:
            if binding.capability not in self.capabilities:
                raise CapabilityError(
                    f"工具 {binding.call_id} 绑定了未知能力 {binding.capability!r}")
            if binding.source_name in self._by_source:
                raise CapabilityError(
                    f"专家 {binding.source_name!r} 被多个调用 ID 绑定；"
                    "两个调用 ID 必须对应不同专家，否则状态与证据会混淆")
            self._by_source[binding.source_name] = binding
            for alias in binding.aliases_for_model():
                key = _key(alias)
                if key in self._by_call and self._by_call[key] is not binding:
                    raise CapabilityError(
                        f"别名 {alias!r} 同时指向 {self._by_call[key].call_id} "
                        f"和 {binding.call_id}")
                self._by_call[key] = binding

    # -- construction ---------------------------------------------------
    @classmethod
    def from_dict(cls, data: dict) -> "CapabilityRegistry":
        if data.get("schema") != SCHEMA:
            raise CapabilityError(
                f"能力登记表 schema 应为 {SCHEMA}，实际 {data.get('schema')!r}")
        raw_caps = data.get("capabilities")
        raw_tools = data.get("tools")
        if not isinstance(raw_caps, dict) or not raw_caps:
            raise CapabilityError("能力登记表缺少 capabilities")
        if not isinstance(raw_tools, dict) or not raw_tools:
            raise CapabilityError("能力登记表缺少 tools")
        capabilities: Dict[str, Capability] = {}
        for key, record in raw_caps.items():
            missing = [field for field in CAPABILITY_FIELDS if field not in record]
            if missing:
                raise CapabilityError(f"能力 {key} 缺少字段：{missing}")
            capabilities[key] = Capability(
                key=key,
                display_name=str(record["display_name"]),
                question=str(record["question"]),
                model_description=str(record["model_description"]),
                provides=str(record["provides"]),
                verdict_field=str(record["verdict_field"]),
            )
        tools: List[ToolBinding] = []
        for call_id, record in raw_tools.items():
            missing = [field for field in TOOL_FIELDS if field not in record]
            if missing:
                raise CapabilityError(f"工具 {call_id} 缺少字段：{missing}")
            if not isinstance(record["order"], int):
                raise CapabilityError(f"工具 {call_id} 的 order 必须是整数")
            artifacts = record.get("artifacts") or []
            aliases = record.get("aliases") or []
            if not isinstance(artifacts, list) or not isinstance(aliases, list):
                raise CapabilityError(
                    f"工具 {call_id} 的 artifacts/aliases 必须是列表")
            tools.append(ToolBinding(
                call_id=str(call_id),
                source_name=str(record["expert"]),
                capability=str(record["capability"]),
                order=int(record["order"]),
                legacy=bool(record.get("legacy", False)),
                model_note=str(record.get("model_note") or ""),
                artifacts=tuple(str(item) for item in artifacts),
                aliases=tuple(str(item) for item in aliases),
            ))
        return cls(capabilities, tools)

    @classmethod
    def load(cls, path: Optional[str] = None) -> "CapabilityRegistry":
        target = Path(path) if path else REGISTRY_PATH
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CapabilityError(f"能力登记表读不出来：{target}（{exc}）") from exc
        return cls.from_dict(data)

    # -- queries --------------------------------------------------------
    def capability(self, key: str) -> Capability:
        if key not in self.capabilities:
            raise CapabilityError(f"能力登记表里没有 {key!r}")
        return self.capabilities[key]

    def binding(self, name: str) -> Optional[ToolBinding]:
        """Resolve a call ID, source name or registered alias."""
        return self._by_call.get(_key(name))

    def binding_for_source(self, source_name: str) -> Optional[ToolBinding]:
        return self._by_source.get(str(source_name))

    def require(self, name: str) -> ToolBinding:
        binding = self.binding(name)
        if binding is None:
            raise CapabilityError(f"未知工具/专家：{name!r}")
        return binding

    def capability_for(self, name: str) -> Optional[Capability]:
        binding = self.binding(name)
        return self.capability(binding.capability) if binding else None

    def capability_for_source(self, source_name: str) -> Optional[Capability]:
        binding = self.binding_for_source(source_name)
        return self.capability(binding.capability) if binding else None

    def call_id_for_source(self, source_name: str) -> Optional[str]:
        binding = self.binding_for_source(source_name)
        return binding.call_id if binding else None

    def tools_for(self, capability: str) -> Tuple[ToolBinding, ...]:
        return tuple(binding for binding in self.tools
                     if binding.capability == capability)

    def call_ids_for(self, capability: str) -> Tuple[str, ...]:
        return tuple(binding.call_id for binding in self.tools_for(capability))

    def sources_for(self, capability: str) -> Tuple[str, ...]:
        return tuple(binding.source_name for binding in self.tools_for(capability))

    def has_capability(self, capability: str) -> bool:
        return bool(self.tools_for(capability))

    def local_tools(self) -> Tuple[ToolBinding, ...]:
        return self.tools_for("local_manipulation")

    def whole_tools(self) -> Tuple[ToolBinding, ...]:
        return self.tools_for("whole_image_origin")

    def local_artifacts(self) -> bool:
        return any(binding.artifacts for binding in self.local_tools())

    def tool_ids(self) -> Tuple[str, ...]:
        return tuple(binding.call_id for binding in self.tools)

    def resolve_many(self, names: Iterable[str]) -> Tuple[ToolBinding, ...]:
        out: List[ToolBinding] = []
        seen = set()
        for name in names or ():
            binding = self.binding(name)
            if binding is None or binding.call_id in seen:
                continue
            out.append(binding)
            seen.add(binding.call_id)
        return tuple(out)

    def names_for_model(self, names: Iterable[str]) -> str:
        bindings = self.resolve_many(names)
        return ", ".join(f"`{binding.call_id}`" for binding in bindings) or "（无）"

    # -- overlays -------------------------------------------------------
    def with_binding(self, call_id: str, source_name: str,
                     capability: str, order: Optional[int] = None,
                     **extra) -> "CapabilityRegistry":
        """Return a new registry with one binding added or replaced."""
        data = self.to_dict()
        previous = data["tools"].get(call_id)
        if previous and previous.get("expert") != source_name:
            # A replacement must not leave the old expert behind under a
            # second call ID: that would make one measurement look like two.
            for other_id, record in list(data["tools"].items()):
                if other_id != call_id and record.get("expert") == source_name:
                    raise CapabilityError(
                        f"{source_name!r} 已经绑定到 {other_id}；"
                        "一个专家只能有一个调用 ID")
        record = {
            "expert": source_name,
            "capability": capability,
            "order": order if order is not None else (
                previous.get("order") if previous else 999),
        }
        record.update(extra)
        data["tools"][call_id] = record
        return CapabilityRegistry.from_dict(data)

    def without_tool(self, call_id: str) -> "CapabilityRegistry":
        data = self.to_dict()
        data["tools"].pop(call_id, None)
        return CapabilityRegistry.from_dict(data)

    def to_dict(self) -> dict:
        return {
            "schema": SCHEMA,
            "capabilities": {
                key: {
                    "display_name": cap.display_name,
                    "question": cap.question,
                    "model_description": cap.model_description,
                    "provides": cap.provides,
                    "verdict_field": cap.verdict_field,
                }
                for key, cap in self.capabilities.items()
            },
            "tools": {
                binding.call_id: {
                    "expert": binding.source_name,
                    "capability": binding.capability,
                    "order": binding.order,
                    **({"legacy": True} if binding.legacy else {}),
                    **({"model_note": binding.model_note}
                       if binding.model_note else {}),
                    **({"artifacts": list(binding.artifacts)}
                       if binding.artifacts else {}),
                    **({"aliases": list(binding.aliases)}
                       if binding.aliases else {}),
                }
                for binding in self.tools
            },
        }


def _key(name: str) -> str:
    value = str(name or "").strip().lower()
    if value.startswith("call_"):
        value = value[len("call_"):]
    return value


_CACHE: Optional[CapabilityRegistry] = None


def load_registry(path: Optional[str] = None,
                  use_cache: bool = True) -> CapabilityRegistry:
    global _CACHE
    if path is None and use_cache and _CACHE is not None:
        return _CACHE
    registry = CapabilityRegistry.load(path)
    if path is None:
        _CACHE = registry
    return registry
