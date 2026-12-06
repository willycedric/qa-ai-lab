"""MCP client side: start the browser server over stdio and expose its tools to the agent."""

import os
import shlex
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Protocol

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class Toolbox(Protocol):
    async def schemas(self) -> list[dict[str, Any]]: ...

    async def call(self, name: str, arguments: dict[str, Any]) -> str: ...


class McpToolbox:
    def __init__(self, session: ClientSession) -> None:
        self.session = session

    async def schemas(self) -> list[dict[str, Any]]:
        """Tool definitions in the shape the Messages API expects."""
        listed = await self.session.list_tools()
        return [
            {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
            for t in listed.tools
        ]

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        result: Any = await self.session.call_tool(name, arguments)
        text = "\n".join(c.text for c in getattr(result, "content", []) if hasattr(c, "text"))
        if getattr(result, "is_error", False):
            return f"ERROR: {text}"
        return text


def server_command() -> tuple[str, list[str]]:
    # MCP_BROWSER_COMMAND swaps in another server, e.g. the official Playwright MCP.
    # Scripted runs need this repository's server: they call its tool names.
    if custom := os.getenv("MCP_BROWSER_COMMAND"):
        parts = shlex.split(custom)
        return parts[0], parts[1:]
    return sys.executable, ["-m", "qa_ai_lab.browser_server"]


@asynccontextmanager
async def browser_tools() -> AsyncIterator[McpToolbox]:
    command, args = server_command()
    params = StdioServerParameters(command=command, args=args, env=dict(os.environ))
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        yield McpToolbox(session)
