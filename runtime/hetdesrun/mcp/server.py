"""MCP server: construction, configuration and mounting into the FastAPI app

Streamable HTTP, stateless and with JSON responses, so it works with several workers and
replicas and behind proxies which buffer responses. With HD_USE_AUTH the endpoint is an OAuth
resource server: it accepts the same Keycloak access tokens as the REST API and serves the
Protected Resource Metadata (RFC 9728) naming the Keycloak realm.

Discovery behind the frontend nginx: RFC 9728 places the metadata at the root of the host
(/.well-known/oauth-protected-resource/<resource path>), which the frontend nginx does not forward
to the backend. So the metadata is additionally served next to the endpoint
(<resource url>/oauth-protected-resource, i.e. /api/mcp/oauth-protected-resource in the backend)
and the WWW-Authenticate header of 401 responses points there; RFC 9728 allows any URL in it and
MCP clients use the header before guessing the well-known URL.
"""

import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from mcp.server.auth.routes import build_resource_metadata_url
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.auth import ProtectedResourceMetadata
from pydantic import AnyHttpUrl
from starlette.applications import Starlette
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hetdesrun import VERSION
from hetdesrun.mcp.auth import DesignerTokenVerifier
from hetdesrun.mcp.context import set_fastapi_app
from hetdesrun.mcp.tools import register_tools
from hetdesrun.webservice.config import get_config

logger = logging.getLogger(__name__)

MCP_PATH = "/api/mcp"
METADATA_SUFFIX = "/oauth-protected-resource"

DOCUMENTATION_URL = "https://hetida.github.io/hetida-designer"
REPOSITORY_URL = "https://github.com/hetida/hetida-designer"

INSTRUCTIONS = """\
hetida designer manages Python components and workflows (DAGs of operators, each operator a \
component or workflow) and runs them on data. This server works directly on the transformations \
stored in this designer instance.

- Before writing or changing a component or a workflow, read get_guide("component") or \
get_guide("workflow") once per session. get_guide("wiring") explains test wirings, \
get_guide("lifecycle") releasing, deprecating and revisions.
- Changes are stored in the designer right away, there is no local copy. Read a transformation \
before changing it and pass the revision_hash of your last read or write to \
update_transformation and edit_component_code. On "changed since you read it", read it again and \
tell the user: the change may come from the designer UI.
- Inputs and outputs of components: in JSON mode via io_interface (the code header is \
regenerated from it), in code mode via COMPONENT_INFO in the code.
- Run the unit tests (run_unit_tests) and a test execution (execute) before you say a component \
is done.
- Released and deprecated transformations are only changed when the user explicitly asks for it. \
Release, deprecate and delete transformations only when the user asks for it. Never suggest \
deprecated transformations.
- After structural changes of a workflow the user can tidy its layout with the "Auto layout" \
button in the workflow editor of the designer."""


def version_source_url() -> str:
    """Source of this instance's version on GitHub: its tag, or develop for dev snapshots"""
    if re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
        return f"{REPOSITORY_URL}/tree/v{VERSION}"
    return f"{REPOSITORY_URL}/tree/develop"


def instructions() -> str:
    text = (
        INSTRUCTIONS
        + "\n- hetida designer is open source. Documentation of the latest release: "
        + DOCUMENTATION_URL
        + ". Source code, base transformations (runtime/transformations), examples and issues: "
        + REPOSITORY_URL
        + f". The code of this instance's version ({VERSION}): "
        + version_source_url()
        + ". The tools search_docs, read_doc and the Python source tools serve exactly the"
        " running version and take precedence when versions differ."
    )
    if get_config().mcp_instructions:
        text += "\n\nInstructions for this designer instance:\n" + get_config().mcp_instructions
    return text


def authorization_server_url() -> str:
    """Issuer URL of the Keycloak realm as users' browsers reach it

    Defaults to the frontend auth settings the backend already knows
    (HD_DASHBOARDING_FRONTEND_AUTH_SETTINGS).
    """
    configured = get_config().mcp_authorization_server
    if configured:
        return configured.rstrip("/")
    frontend = get_config().dashboarding_frontend_auth_settings
    return f"{frontend.auth_url.rstrip('/')}/realms/{frontend.realm}"


def oauth_client_id() -> str:
    """Client id MCP clients should use: by default the frontend's client"""
    return (
        get_config().mcp_oauth_client_id
        or get_config().dashboarding_frontend_auth_settings.client_id
    )


def resource_url() -> str:
    return (get_config().mcp_resource_url or f"http://localhost:8080{MCP_PATH}").rstrip("/")


def metadata_url() -> str:
    """Public URL of the Protected Resource Metadata next to the endpoint"""
    return resource_url() + METADATA_SUFFIX


def scopes_supported() -> list[str] | None:
    return get_config().mcp_oauth_scopes.split() or None


def protected_resource_metadata() -> ProtectedResourceMetadata:
    return ProtectedResourceMetadata(
        resource=AnyHttpUrl(resource_url()),
        authorization_servers=[AnyHttpUrl(authorization_server_url())],
        scopes_supported=scopes_supported(),
        resource_name="hetida designer",
    )


def client_config() -> dict:
    """A ready MCP client entry (format of Claude Code's .mcp.json) for this instance"""
    entry: dict = {"type": "http", "url": resource_url()}
    if get_config().auth:
        entry["oauth"] = {
            "clientId": oauth_client_id(),
            "callbackPort": get_config().mcp_oauth_callback_port,
        }
        auth_server_metadata_url = f"{authorization_server_url()}/.well-known/openid-configuration"
        # Claude Code only accepts an https authServerMetadataUrl; without it, it discovers the
        # authorization server via the Protected Resource Metadata.
        if auth_server_metadata_url.startswith("https://"):
            entry["oauth"]["authServerMetadataUrl"] = auth_server_metadata_url
    return {"mcpServers": {"hetida-designer": entry}}


def build_mcp_server() -> MCPServer:
    auth_kwargs: dict = {}
    if get_config().auth:
        auth_kwargs = {
            "token_verifier": DesignerTokenVerifier(),
            "auth": AuthSettings(
                issuer_url=AnyHttpUrl(authorization_server_url()),
                resource_server_url=AnyHttpUrl(resource_url()),
                # the audience is checked by the designer's own token verification
                validate_token_resource=False,
                scopes_supported=scopes_supported(),
            ),
        }
    server = MCPServer(
        name="hetida-designer",
        title="hetida designer",
        instructions=instructions(),
        version=VERSION,
        log_level=None,  # do not reconfigure the designer's logging
        **auth_kwargs,
    )
    register_tools(server)
    return server


class MetadataUrlInChallenge:
    """ASGI middleware pointing the WWW-Authenticate header to the metadata next to the endpoint

    The MCP SDK names the RFC 9728 well-known URL at the root of the host in the header, which is
    not reachable behind the frontend nginx (see the module docstring).
    """

    def __init__(self, app: ASGIApp, sdk_metadata_url: str, metadata_url: str) -> None:
        self.app = app
        self.sdk_value = f'resource_metadata="{sdk_metadata_url}"'.encode()
        self.value = f'resource_metadata="{metadata_url}"'.encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_metadata_url(message: Message) -> None:
            if message["type"] == "http.response.start" and message["status"] in (401, 403):
                message["headers"] = [
                    (name, value.replace(self.sdk_value, self.value))
                    if name.lower() == b"www-authenticate"
                    else (name, value)
                    for name, value in message["headers"]
                ]
            await send(message)

        await self.app(scope, receive, send_with_metadata_url)


def build_mcp_app(server: MCPServer) -> Starlette:
    host = urlparse(resource_url()).netloc
    return server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[host, "localhost:*", "127.0.0.1:*"],
            allowed_origins=[],
        ),
    )


class RenewableMCPApp:
    """The mounted MCP app, built anew for every run of the FastAPI app's lifespan

    The session manager of an MCP app can run only once, while the lifespan of an app may run
    several times (e.g. in tests). The MCP server with its tools is reused.
    """

    def __init__(self, server: MCPServer) -> None:
        self.server = server
        self.renew()

    def renew(self) -> None:
        self.mcp_app = build_mcp_app(self.server)
        self.app: ASGIApp = self.mcp_app
        if get_config().auth:
            self.app = MetadataUrlInChallenge(
                self.mcp_app,
                sdk_metadata_url=str(build_resource_metadata_url(AnyHttpUrl(resource_url()))),
                metadata_url=metadata_url(),
            )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        await self.app(scope, receive, send)


def mount_mcp(app: FastAPI) -> None:
    """Mount the MCP app at the root, after all other routes

    Its routes are /api/mcp and, with auth, the Protected Resource Metadata at the RFC 9728
    well-known path of the resource URL. The metadata next to the endpoint and the client
    configuration are FastAPI routes, registered before the mount so that they are not shadowed.
    The lifespan of a mounted app is not run by Starlette, so the session manager is started by
    wrapping the app's lifespan.
    """
    set_fastapi_app(app)
    mounted = RenewableMCPApp(build_mcp_server())
    lifespan_runs = 0

    @app.get(MCP_PATH + "/client-config", tags=["mcp"])
    async def get_mcp_client_config() -> JSONResponse:
        """An MCP client entry (Claude Code .mcp.json format) to connect to this designer"""
        return JSONResponse(client_config())

    if get_config().auth:

        @app.get(MCP_PATH + METADATA_SUFFIX, tags=["mcp"])
        async def get_mcp_protected_resource_metadata() -> JSONResponse:
            """OAuth Protected Resource Metadata (RFC 9728) of the MCP endpoint"""
            return JSONResponse(
                protected_resource_metadata().model_dump(mode="json", exclude_none=True),
                headers={"Cache-Control": "public, max-age=3600"},
            )

    original_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan_with_mcp(fastapi_app: FastAPI) -> AsyncIterator[None]:
        nonlocal lifespan_runs
        if lifespan_runs > 0:
            mounted.renew()
        lifespan_runs += 1
        mcp_app = mounted.mcp_app
        async with original_lifespan(fastapi_app), mcp_app.router.lifespan_context(mcp_app):
            yield

    app.router.lifespan_context = lifespan_with_mcp  # type: ignore[assignment]
    app.mount("", mounted)
    logger.info("MCP endpoint mounted at %s (auth: %s)", MCP_PATH, get_config().auth)
