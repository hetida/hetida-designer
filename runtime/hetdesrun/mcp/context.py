"""Access to the FastAPI app from MCP tools

The execution endpoints get the runtime http client injected by a FastAPI dependency
(inject_runtime_http_client) from the app state. MCP tools are not FastAPI endpoints, so they
set it themselves from the app the MCP server is mounted into.
"""

from fastapi import FastAPI

from hetdesrun.backend.runtime_http_client import runtime_http_client

_fastapi_app: FastAPI | None = None


def set_fastapi_app(app: FastAPI) -> None:
    global _fastapi_app  # noqa: PLW0603
    _fastapi_app = app


def inject_runtime_http_client_from_app() -> None:
    """Like the FastAPI dependency inject_runtime_http_client, for tool calls"""
    if _fastapi_app is None:
        raise RuntimeError("The MCP server is not mounted into the FastAPI app.")
    runtime_http_client.set(_fastapi_app.state.runtime_http_client)
