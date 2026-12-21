"""Token check and access check of the MCP endpoint

The tokens are verified by the backend's own bearer token verification, the same as for the REST
API. The role checks (HD_AUTH_ALLOWED_ROLE, HD_MCP_ALLOWED_ROLE) are done when a tool is called,
not when the token is verified: a token without the role would otherwise be answered with 401,
which MCP clients take as "sign in again", so users would end up in a login loop instead of
seeing why they have no access.
"""

import logging

from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.exceptions import ToolError

from hetdesrun.webservice.auth import AuthentificationError
from hetdesrun.webservice.auth_dependency import (
    bearer_verifier,
    get_request_auth_context,
    set_request_auth_context,
)
from hetdesrun.webservice.config import get_config

logger = logging.getLogger(__name__)


def required_roles() -> list[str]:
    return [
        role
        for role in (get_config().auth_allowed_role, get_config().mcp_allowed_role)
        if role  # None or empty: not required
    ]


def missing_roles(payload: dict) -> list[str]:
    """The required roles the token payload lacks, with the role key of the REST API"""
    roles = payload.get(get_config().auth_role_key)
    if not isinstance(roles, list):
        roles = []
    return [role for role in required_roles() if role not in roles]


def check_tool_access() -> None:
    """Raise a ToolError if the signed-in user lacks a required role

    Without auth (HD_USE_AUTH=false) everybody has access, as for the REST API.
    """
    if not get_config().auth:
        return
    payload = get_request_auth_context().get("payload")
    if not isinstance(payload, dict):
        raise ToolError("Not signed in to the hetida designer.")
    missing = missing_roles(payload)
    if missing:
        raise ToolError(
            "Your account lacks the role "
            + ", ".join(repr(role) for role in missing)
            + " needed to use the hetida designer via MCP. Ask the administrators of this"
            " designer instance for it, then sign in again."
        )


class DesignerTokenVerifier:
    """MCP SDK TokenVerifier using the designer's own JWT verification

    On success the designer's request auth context is set, like has_access does for the REST
    API, so that role-based runtime routing and token forwarding work for the tools. The MCP SDK
    handles the tool call within the request task, which inherits the context variable.
    """

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload: dict = await bearer_verifier.verify_token(token)
        except AuthentificationError as e:
            logger.info("MCP: rejected bearer token: %s", str(e))
            return None
        set_request_auth_context({"token": token, "creds": None, "payload": payload})
        scope = payload.get("scope", "")
        return AccessToken(
            token=token,
            client_id=str(payload.get("azp", "")),
            scopes=scope.split() if isinstance(scope, str) else [],
            expires_at=payload.get("exp"),
            subject=payload.get("sub"),
            claims={k: payload[k] for k in ("iss", "aud", "preferred_username") if k in payload},
        )
