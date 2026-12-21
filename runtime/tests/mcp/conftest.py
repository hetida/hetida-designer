from collections.abc import AsyncGenerator
from typing import Any

import pytest_asyncio
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture
async def mcp_client(
    app_without_auth: FastAPI, mocked_clean_test_db_session: Any
) -> AsyncGenerator[AsyncClient]:
    """Client for the app with the lifespan running: the MCP session manager lives in it"""
    async with (
        LifespanManager(app_without_auth) as manager,
        AsyncClient(
            transport=ASGITransport(app=manager.app), base_url="http://localhost:8080"
        ) as client,
    ):
        yield client
