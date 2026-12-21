"""Auth of the MCP endpoint: OAuth resource server with the backend's token verification"""

from collections.abc import AsyncGenerator, Generator
from typing import Any
from unittest import mock

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from hetdesrun.webservice.application import init_app

HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}
LIST_TOOLS = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
SEARCH = {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {"name": "search_transformations", "arguments": {"query": ""}},
}
CONFIG = "hetdesrun.webservice.config.runtime_config"


@pytest.fixture
def app_with_auth_and_mcp() -> Generator[FastAPI]:
    """A new app per test: the MCP session manager can run only once"""
    with (
        mock.patch(f"{CONFIG}.auth", True),
        mock.patch(f"{CONFIG}.mcp_resource_url", "https://hd.example.com/hdapi/mcp"),
    ):
        yield init_app()


@pytest_asyncio.fixture
async def client(
    app_with_auth_and_mcp: FastAPI, mocked_clean_test_db_session: Any
) -> AsyncGenerator[AsyncClient]:
    async with (
        LifespanManager(app_with_auth_and_mcp) as manager,
        AsyncClient(
            transport=ASGITransport(app=manager.app), base_url="http://localhost:8080"
        ) as c,
    ):
        yield c


def bearer(token: str) -> dict[str, str]:
    return HEADERS | {"Authorization": "Bearer " + token}


@pytest.mark.asyncio
async def test_401_points_to_metadata_reachable_behind_the_frontend_nginx(
    client: AsyncClient,
) -> None:
    response = await client.post("/api/mcp", headers=HEADERS, json=LIST_TOOLS)
    assert response.status_code == 401
    challenge = response.headers["www-authenticate"]
    assert challenge.startswith("Bearer ")
    # next to the endpoint, i.e. under /hdapi, instead of the well-known URL at the host root
    assert 'resource_metadata="https://hd.example.com/hdapi/mcp/oauth-protected-resource"' in (
        challenge
    )


@pytest.mark.asyncio
async def test_protected_resource_metadata(client: AsyncClient) -> None:
    response = await client.get("/api/mcp/oauth-protected-resource")
    assert response.status_code == 200
    metadata = response.json()
    assert metadata["resource"] == "https://hd.example.com/hdapi/mcp"
    # default: the realm of the frontend auth settings
    assert metadata["authorization_servers"] == ["http://localhost:8081/realms/hetida-designer"]
    assert metadata["scopes_supported"] == ["openid", "offline_access"]

    # the RFC 9728 well-known location of the SDK is served as well
    response = await client.get("/.well-known/oauth-protected-resource/hdapi/mcp")
    assert response.status_code == 200
    assert response.json()["resource"] == "https://hd.example.com/hdapi/mcp"


@pytest.mark.asyncio
async def test_valid_token_gives_access(
    client: AsyncClient, valid_access_token: str, mocked_public_key_fetching: Any
) -> None:
    response = await client.post("/api/mcp", headers=bearer(valid_access_token), json=LIST_TOOLS)
    assert response.status_code == 200
    assert len(response.json()["result"]["tools"]) > 10

    response = await client.post("/api/mcp", headers=bearer(valid_access_token), json=SEARCH)
    assert response.status_code == 200
    assert response.json()["result"].get("isError") is not True


@pytest.mark.asyncio
async def test_invalid_token_is_rejected(
    client: AsyncClient, key_pair: Any, wrong_key_pair: Any, mocked_public_key_fetching: Any
) -> None:
    from tests.auth.conftest import generate_token  # noqa: PLC0415

    token = generate_token(algorithm="RS256", key=wrong_key_pair[0])
    response = await client.post("/api/mcp", headers=bearer(token), json=LIST_TOOLS)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_roles_are_checked_when_calling_tools(
    client: AsyncClient,
    valid_access_token: str,
    valid_access_token_with_role: str,  # "some_roles": ["allowed_hd_user"]
    mocked_public_key_fetching: Any,
) -> None:
    with (
        mock.patch(f"{CONFIG}.auth_role_key", "some_roles"),
        mock.patch(f"{CONFIG}.mcp_allowed_role", "allowed_hd_user"),
    ):
        response = await client.post(
            "/api/mcp", headers=bearer(valid_access_token_with_role), json=SEARCH
        )
        assert response.json()["result"].get("isError") is not True

        # without the role: no 401 (which MCP clients answer with a new login), but a clear
        # message when calling a tool
        response = await client.post("/api/mcp", headers=bearer(valid_access_token), json=SEARCH)
        assert response.status_code == 200
        result = response.json()["result"]
        assert result["isError"] is True
        assert "lacks the role 'allowed_hd_user'" in result["content"][0]["text"]

    with (
        mock.patch(f"{CONFIG}.auth_role_key", "some_roles"),
        mock.patch(f"{CONFIG}.auth_allowed_role", "other_role"),
    ):
        response = await client.post(
            "/api/mcp", headers=bearer(valid_access_token_with_role), json=SEARCH
        )
        result = response.json()["result"]
        assert result["isError"] is True
        assert "lacks the role 'other_role'" in result["content"][0]["text"]
