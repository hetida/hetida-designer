"""Helpers for calling the MCP tools in tests"""

import json
from pathlib import Path
from typing import Any

from httpx import AsyncClient

from hetdesrun.persistence.dbservice.revision import store_single_transformation_revision
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.trafoutils.io.load import transformation_revision_from_python_code

HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}

BASE_COMPONENTS = Path("transformations/components")
DIFFERENTIATE = (
    BASE_COMPONENTS
    / "arithmetic/differentiate-time-series_100_2da73403-dfc7-4168-bbf4-324c4e6c97db.py"
)


async def rpc(client: AsyncClient, method: str, params: dict | None = None) -> Any:
    response = await client.post(
        "/api/mcp",
        headers=HEADERS,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    assert response.status_code == 200, response.text
    return response.json()


class ToolResult:
    def __init__(self, result: dict) -> None:
        self.is_error = bool(result.get("isError"))
        self.text = "\n".join(
            block["text"] for block in result.get("content", []) if block["type"] == "text"
        )

    def line_value(self, key: str) -> str:
        """The value of a line "key: value" of the text"""
        for line in self.text.splitlines():
            if line.startswith(key + ": "):
                return line.removeprefix(key + ": ").strip()
        raise AssertionError(f"No line {key!r} in:\n{self.text}")

    @property
    def revision_hash(self) -> str:
        return self.line_value("revision_hash")

    @property
    def trafo_id(self) -> str:
        """The id of the transformation named in the first line of the text"""
        return self.text.splitlines()[0].split(" id=")[1].split()[0]

    def json_part(self) -> Any:
        """The JSON object following the header lines (get_transformation format json)"""
        return json.loads(self.text[self.text.index("\n{") + 1 :])


async def call_tool(client: AsyncClient, tool: str, /, **arguments: Any) -> ToolResult:
    response = await rpc(client, "tools/call", {"name": tool, "arguments": arguments})
    assert "result" in response, response
    return ToolResult(response["result"])


async def call_ok(client: AsyncClient, tool: str, /, **arguments: Any) -> ToolResult:
    result = await call_tool(client, tool, **arguments)
    assert not result.is_error, result.text
    return result


async def call_error(client: AsyncClient, tool: str, /, **arguments: Any) -> ToolResult:
    result = await call_tool(client, tool, **arguments)
    assert result.is_error, result.text
    return result


def store_base_component(
    path: Path = DIFFERENTIATE, tags: list[str] | None = None
) -> TransformationRevision:
    """Store a base component, with other tags it is a component as created by users"""
    trafo = transformation_revision_from_python_code(path.read_text())
    if tags is not None:
        trafo.tags = tags
    store_single_transformation_revision(trafo)
    return trafo
