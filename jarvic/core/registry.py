# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  core/registry.py
#  Central tool / skill registry — produces JSON schemas for function calling
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Any


@dataclass
class Tool:
    name: str
    description: str
    func: Callable[..., Any]
    parameters: dict = field(default_factory=dict)   # JSON Schema properties
    required: list[str] = field(default_factory=list)

    def to_openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": self.required,
                },
            },
        }


class SkillRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(
        self,
        name: str,
        func: Callable,
        description: str,
        parameters: dict | None = None,
        required: list[str] | None = None,
    ):
        self._tools[name] = Tool(
            name=name,
            description=description,
            func=func,
            parameters=parameters or {},
            required=required or [],
        )

    def execute(self, name: str, **kwargs) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"[error] Unknown tool: {name}"
        try:
            result = tool.func(**kwargs)
            return str(result)
        except Exception as e:
            return f"[error] Tool '{name}' failed: {e}"

    def schemas(self) -> list[dict]:
        return [t.to_openai_schema() for t in self._tools.values()]

    def list_tools(self) -> str:
        return "\n".join(
            f"  • {t.name}: {t.description}" for t in self._tools.values()
        )

    def has(self, name: str) -> bool:
        return name in self._tools
