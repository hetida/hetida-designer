"""Registration helpers and shared steps of the MCP tools"""

from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any

from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from hetdesrun.mcp.auth import check_tool_access
from hetdesrun.mcp.revisions import read_revision_or_none, revision_hash
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.utils import Type

ToolFunction = Callable[..., Awaitable[str]]


def designer_tool(
    server: MCPServer,
    *,
    read_only: bool = False,
    destructive: bool = False,
    idempotent: bool | None = None,
) -> Callable[[ToolFunction], ToolFunction]:
    """Register an async function as tool, with the access check before every call

    Tools are async like the backend's endpoints, which call the synchronous database functions
    directly; synchronous tools would run in worker threads. The docstring is the description.
    """

    def decorator(function: ToolFunction) -> ToolFunction:
        @wraps(function)
        async def checked(*args: Any, **kwargs: Any) -> str:
            check_tool_access()
            return await function(*args, **kwargs)

        server.tool(
            structured_output=False,
            annotations=ToolAnnotations(
                read_only_hint=read_only,
                destructive_hint=destructive if not read_only else None,
                idempotent_hint=idempotent,
                open_world_hint=False,
            ),
        )(checked)
        return function

    return decorator


async def call_endpoint[T](awaitable: Awaitable[T]) -> T:
    """Await an endpoint function of the REST API, turning its HTTP errors into tool errors

    The tools call the same functions as the REST endpoints, so the same checks apply and their
    error messages reach the model verbatim.
    """
    try:
        return await awaitable
    except HTTPException as e:
        raise ToolError(f"{e.detail}") from e


def stored_state_text(trafo_id: Any) -> str:
    """The current revision_hash of a revision after a failed write, for retrying"""
    stored = read_revision_or_none(trafo_id)
    if stored is None:
        return ""
    return f"\nThe stored revision is unchanged, revision_hash: {revision_hash(stored)}"


def require_type(trafo: TransformationRevision, type_: Type, action: str) -> None:
    if trafo.type is not type_:
        raise ToolError(
            f"{trafo.name} ({trafo.version_tag}) with id {trafo.id} is a {trafo.type.lower()},"
            f" {action} is only possible for a {type_.lower()}."
        )
