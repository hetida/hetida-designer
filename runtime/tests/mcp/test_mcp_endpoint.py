import json
from typing import Any

import pytest
from httpx import AsyncClient

from hetdesrun.mcp.server import client_config, instructions, version_source_url
from hetdesrun.webservice.config import get_config
from tests.mcp.helpers import rpc

ALL_TOOLS = {
    "search_transformations",
    "get_transformation",
    "get_component_code",
    "get_containing_workflows",
    "create_transformation",
    "update_transformation",
    "edit_component_code",
    "release_transformation",
    "deprecate_transformation",
    "delete_transformation",
    "create_new_revision",
    "copy_transformation",
    "upgrade_workflow_operators",
    "run_unit_tests",
    "execute",
    "get_guide",
    "get_operator_template",
    "search_docs",
    "read_doc",
    "list_python_packages",
    "list_package_files",
    "search_package_code",
    "read_package_file",
}


@pytest.mark.asyncio
async def test_initialize_and_list_tools(mcp_client: AsyncClient) -> None:
    init = await rpc(
        mcp_client,
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "0"},
        },
    )
    assert init["result"]["serverInfo"]["name"] == "hetida-designer"
    assert 'get_guide("component")' in init["result"]["instructions"]

    tools = await rpc(mcp_client, "tools/list")
    tools_by_name = {tool["name"]: tool for tool in tools["result"]["tools"]}
    assert set(tools_by_name) == ALL_TOOLS
    assert tools_by_name["search_transformations"]["annotations"]["readOnlyHint"] is True
    assert tools_by_name["delete_transformation"]["annotations"]["destructiveHint"] is True
    assert tools_by_name["create_transformation"]["annotations"]["destructiveHint"] is False
    assert (
        "expected_revision_hash"
        in (tools_by_name["update_transformation"]["inputSchema"]["properties"])
    )


def test_instructions_point_to_docs_and_source_of_the_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = instructions()
    assert "https://hetida.github.io/hetida-designer" in text
    assert "https://github.com/hetida/hetida-designer" in text
    assert version_source_url() in text

    monkeypatch.setattr("hetdesrun.mcp.server.VERSION", "0.14.13")
    assert version_source_url() == "https://github.com/hetida/hetida-designer/tree/v0.14.13"
    monkeypatch.setattr("hetdesrun.mcp.server.VERSION", "dev-snapshot-post-0.14.13")
    assert version_source_url() == "https://github.com/hetida/hetida-designer/tree/develop"

    monkeypatch.setattr(get_config(), "mcp_instructions", "Write documentation in German.")
    assert instructions().endswith(
        "Instructions for this designer instance:\nWrite documentation in German."
    )


def test_python_source_tools_can_be_switched_off(monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio  # noqa: PLC0415

    from hetdesrun.mcp.server import build_mcp_server  # noqa: PLC0415

    monkeypatch.setattr(get_config(), "python_source_access_enabled", False)
    names = {tool.name for tool in asyncio.run(build_mcp_server().list_tools())}
    assert "read_package_file" not in names
    assert "get_guide" in names


@pytest.mark.asyncio
async def test_client_config_without_auth(mcp_client: AsyncClient) -> None:
    response = await mcp_client.get("/api/mcp/client-config")
    assert response.status_code == 200
    entry = response.json()["mcpServers"]["hetida-designer"]
    assert entry["type"] == "http"
    assert entry["url"].endswith("/api/mcp")
    assert "oauth" not in entry


def test_client_config_with_auth_defaults_to_frontend_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_config(), "auth", True)
    monkeypatch.setattr(get_config(), "mcp_resource_url", "https://hd.example.com/hdapi/mcp")
    entry = client_config()["mcpServers"]["hetida-designer"]
    frontend = get_config().dashboarding_frontend_auth_settings
    assert entry["url"] == "https://hd.example.com/hdapi/mcp"
    assert entry["oauth"]["clientId"] == frontend.client_id
    assert entry["oauth"]["callbackPort"] == 33418
    # the default auth_url is http://localhost:8081/, Claude Code only accepts https here
    assert "authServerMetadataUrl" not in entry["oauth"]

    monkeypatch.setattr(get_config(), "mcp_oauth_client_id", "hetida-designer-mcp")
    monkeypatch.setattr(get_config(), "mcp_authorization_server", "https://kc.example.com/realms/x")
    entry = client_config()["mcpServers"]["hetida-designer"]
    assert entry["oauth"]["clientId"] == "hetida-designer-mcp"
    assert entry["oauth"]["authServerMetadataUrl"] == (
        "https://kc.example.com/realms/x/.well-known/openid-configuration"
    )
    assert json.dumps(entry)


@pytest.mark.asyncio
async def test_existing_routes_not_shadowed(mcp_client: AsyncClient) -> None:
    response = await mcp_client.get("/api/info")
    assert response.status_code == 200
    response = await mcp_client.get("/api/transformations/stubs")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_without_auth_no_protected_resource_metadata(mcp_client: AsyncClient) -> None:
    response = await mcp_client.get("/api/mcp/oauth-protected-resource")
    assert response.status_code in (404, 405)


@pytest.mark.asyncio
async def test_stateless_requests_without_initialize(mcp_client: Any) -> None:
    # stateless: every request stands alone, several workers need no shared session
    first = await rpc(mcp_client, "tools/list")
    second = await rpc(mcp_client, "tools/list")
    assert first["result"]["tools"] == second["result"]["tools"]


@pytest.mark.asyncio
async def test_lifespan_of_the_app_can_run_several_times(
    app_without_auth: Any, mocked_clean_test_db_session: Any
) -> None:
    from asgi_lifespan import LifespanManager  # noqa: PLC0415
    from httpx import ASGITransport  # noqa: PLC0415

    # the session manager of an MCP app can only run once, the app's lifespan more often
    for _ in range(2):
        async with (
            LifespanManager(app_without_auth) as manager,
            AsyncClient(
                transport=ASGITransport(app=manager.app), base_url="http://localhost:8080"
            ) as client,
        ):
            assert (await rpc(client, "tools/list"))["result"]["tools"]


def test_app_starts_without_the_mcp_package(
    deactivate_auth: Any, caplog: pytest.LogCaptureFixture
) -> None:
    import sys  # noqa: PLC0415
    from unittest import mock  # noqa: PLC0415

    from hetdesrun.webservice.application import init_app  # noqa: PLC0415

    # e.g. a development environment not yet synced to the new dependency
    with mock.patch.dict(sys.modules, {"hetdesrun.mcp.server": None}):
        app = init_app()
    assert not any(getattr(route, "path", None) == "/api/mcp/client-config" for route in app.routes)
    assert "The MCP endpoint is not available" in caplog.text
