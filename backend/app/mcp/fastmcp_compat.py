from __future__ import annotations

try:
    from fastmcp import Client, FastMCP
except Exception:
    from .fastmcp_local import Client, FastMCP


__all__ = ["FastMCP", "Client"]
