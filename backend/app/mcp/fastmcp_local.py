from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


ToolFn = Callable[..., Any]


@dataclass
class CallToolResult:
    data: Any


class FastMCP:
    def __init__(self, name: str) -> None:
        self.name = name
        self._tools: dict[str, ToolFn] = {}

    def tool(self, fn: ToolFn) -> ToolFn:
        self._tools[fn.__name__] = fn
        return fn

    def run(self) -> None:
        tool_names = ", ".join(sorted(self._tools.keys())) or "no tools"
        print(f"{self.name} registered tools: {tool_names}")


class Client:
    def __init__(self, server: FastMCP) -> None:
        self.server = server

    async def __aenter__(self) -> "Client":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> CallToolResult:
        if name not in self.server._tools:
            raise ValueError(f"Tool not found: {name}")
        fn = self.server._tools[name]
        payload = arguments or {}
        data = fn(**payload)
        return CallToolResult(data=data)
