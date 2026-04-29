from __future__ import annotations

import asyncio
from typing import Any

from .fastmcp_compat import Client

from .server import mcp_server


class EduDiscoverMCPClient:
    def __init__(self) -> None:
        self._client = Client(mcp_server)

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        return asyncio.run(self._call_tool(name, arguments or {}))

    async def _call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        async with self._client:
            result = await self._client.call_tool(name, arguments)
        return self._extract_result(result)

    @staticmethod
    def _extract_result(result: Any) -> Any:
        if hasattr(result, "data"):
            return result.data
        if isinstance(result, dict):
            return result
        return result
