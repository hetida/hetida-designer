# MCP Endpoint

The backend offers an [MCP](https://modelcontextprotocol.io) server at `/api/mcp` (behind the frontend nginx: `/hdapi/mcp`). AI assistants with MCP support, e.g. Claude Code in VS Code, use it to search, read, create, change, test, release, deprecate and delete transformations with the account of the signed-in user. See [Working with AI assistants](../user_guide/mcp_server.md) for the user's side.

* Transport: Streamable HTTP, stateless and with JSON responses. This works with several workers and replicas without sticky sessions and behind proxies which buffer responses.
* The tools call the same functions as the REST API, so the same checks apply as for the designer UI.
* With `HD_USE_AUTH=true` the endpoint is an OAuth resource server: it accepts the same Keycloak access tokens as the REST API (same signature, audience, issuer and role checks) and tells MCP clients where to sign in.
* The endpoint is only offered in backend mode, not by a [restricted execution service](../integration_guide/trafo_exec_guide/restricted_webservice.md).

## Configuration

| Environment variable | Default | Meaning |
|---|---|---|
| `HD_MCP_ENABLED` | `true` | Offer the endpoint |
| `HD_MCP_RESOURCE_URL` | `http://localhost:8080/api/mcp` | Public URL of the endpoint as MCP clients reach it, e.g. `https://designer.example.com/hdapi/mcp`. **Set it when using auth.** |
| `HD_MCP_AUTHORIZATION_SERVER` | `<auth_url>/realms/<realm>` of `HD_DASHBOARDING_FRONTEND_AUTH_SETTINGS` | Issuer URL of the Keycloak realm as the users' browsers reach it |
| `HD_MCP_OAUTH_CLIENT_ID` | `client_id` of `HD_DASHBOARDING_FRONTEND_AUTH_SETTINGS` (the frontend client) | Client id MCP clients sign in with |
| `HD_MCP_OAUTH_CALLBACK_PORT` | `33418` | Fixed local callback port of clients like Claude Code; redirect URI `http://localhost:<port>/callback` |
| `HD_MCP_OAUTH_SCOPES` | `openid offline_access` | Scopes advertised to MCP clients; `offline_access` gives long-lived refresh tokens |
| `HD_MCP_ALLOWED_ROLE` | unset | Only users with this role (under `HD_AUTH_ROLE_KEY`, like `HD_AUTH_ALLOWED_ROLE`) may use the tools |
| `HD_MCP_INSTRUCTIONS` | empty | Additional instructions for this instance sent to the assistants, e.g. "Write documentation in German." |
| `HD_PYTHON_SOURCE_ACCESS_ENABLED` | `true` | Offer the tools reading the source of the installed Python packages and of the designer (read-only, files are never imported) |

### Frontend configuration

The home tab entry "Use with AI assistants (MCP)" shows users the connection values of the instance. They come from the frontend configuration `hetida_designer_config.json`: the MCP URL from `apiEndpoint` plus `/mcp`, the client id from `authConfig.clientId` and the authorization server from `authConfig.authority`. An optional `mcp` block overrides them, e.g. for a separate Keycloak client:

```json
{
  "apiEndpoint": "/hdapi",
  "authEnabled": true,
  "authConfig": {
    "authority": "https://auth.example.com/realms/hetida",
    "clientId": "hetida-designer",
    "userNameAttribute": "preferred_username"
  },
  "mcp": {
    "clientId": "hetida-designer-mcp",
    "callbackPort": 33418
  }
}
```

Further keys of the `mcp` block: `url` (the MCP URL) and `authServerMetadataUrl` (default `<authority>/.well-known/openid-configuration`).

### Discovery behind the frontend nginx

MCP clients get a 401 response without a token. Its `WWW-Authenticate` header points to the OAuth Protected Resource Metadata (RFC 9728), which names the Keycloak realm. The metadata is served next to the endpoint (`<HD_MCP_RESOURCE_URL>/oauth-protected-resource`, e.g. `https://designer.example.com/hdapi/mcp/oauth-protected-resource`), so no additional nginx or ingress route is needed. The command shown on the home tab additionally names the authorization server metadata directly (Claude Code only accepts an https URL there).

### Timeouts

Test executions via MCP take as long as in the designer UI. Ingresses often time out after 60 s by default (ingress-nginx: `nginx.ingress.kubernetes.io/proxy-read-timeout`); raise this like for long executions, see [Timeouts](./timeouts.md). Users can raise the tool timeout of their client (Claude Code: `MCP_TOOL_TIMEOUT`).

### Data flow

The designer itself calls no AI service. What leaves the instance goes through the users' MCP clients to their AI providers: code, documentation, outputs of test executions (including data loaded via adapters) and logs. Operators who want to limit this can restrict who may use MCP (`HD_MCP_ALLOWED_ROLE` or a Keycloak flow, see below), which clients can sign in (redirect URIs at the Keycloak client) or switch the endpoint off (`HD_MCP_ENABLED=false`).

## Keycloak client

MCP clients sign in in the user's browser at Keycloak (authorization code flow with PKCE) with a pre-registered client and receive the user's access and refresh tokens. Users belong to the realm, not to a client: every user of the realm can sign in through every client of the realm, with the same account. With an active browser session, e.g. after signing in to the designer, the MCP sign-in needs no password.

There are two variants. In the local development setup with the repository's realm (`hetida-designer-realm.json`), the frontend client works without changes (redirect URI `*`, `offline_access` optional).

### Variant 1: reuse the frontend client (default)

The designer uses the frontend client by default. In Keycloak:

1. Add the redirect URI `http://localhost:33418/callback` (port: `HD_MCP_OAUTH_CALLBACK_PORT`) to the "Valid redirect URIs" of the frontend client, and the redirect URIs of further MCP clients you want to support.
2. Make sure the client scope `offline_access` is assigned to the client (as optional scope), so that MCP clients stay signed in.

Nothing needs to be configured in the designer.

Security considerations:

* The frontend client is a public client. MCP clients use PKCE, so an intercepted login code is useless without the verifier of the program that started the login. You can enforce PKCE with `S256` (client "Advanced" tab) if the frontend sends it as well; check before enforcing.
* Any program on a user's computer can start a login with the client id and the localhost redirect URI and, if the user has an active session in the browser, may get a code without the user noticing. This holds for every public client with a localhost redirect URI, the separate one of variant 2 as well. The mitigation, a consent screen, is only practical with a separate client: frontend users would see it at every login.
* `offline_access` allows long-lived offline tokens for the frontend client. MCP clients keep them locally (Claude Code: in the system keychain or its credentials file). Offline sessions can be revoked in the Keycloak admin console (user → Sessions / Consents) or by the user in the Keycloak account console ("Applications").
* MCP access cannot be switched off separately in Keycloak: use `HD_MCP_ENABLED=false` or `HD_MCP_ALLOWED_ROLE`. MCP logins look like frontend logins in Keycloak's sessions and events.
* As for the REST API: `HD_AUTH_AUDIENCE` defaults to `account`, which accepts tokens of all clients of the realm; set it to the audience of your designer's clients (see [Authentication](./authentication.md)).

### Variant 2: a separate client with a required role

A separate client can be switched off on its own, can have its own consent screen and session lifetimes, shows up separately in Keycloak's sessions and events, and can restrict sign-ins to users with a role.

1. **Create the client** (Clients → Create client): OpenID Connect, client id e.g. `hetida-designer-mcp`, "Client authentication" off (public client), only "Standard flow" enabled. Valid redirect URIs: `http://localhost:33418/callback` (and those of further MCP clients). No web origins needed.
2. **PKCE:** on the "Advanced" tab set "Proof Key for Code Exchange Code Challenge Method" to `S256`.
3. **Client scopes:** assign `offline_access` (optional) and the same client scopes as the frontend client, so that tokens contain what the backend checks:
    * the audience expected by `HD_AUTH_AUDIENCE`: if it is the frontend client id, add an "Audience" mapper (dedicated scope of the client → Add mapper → By configuration → Audience) with this client as "Included Client Audience" and "Add to access token" on;
    * the roles under the claim `HD_AUTH_ROLE_KEY`, if you use role checks, with the same role mapper as the frontend client.
4. **Optional:** "Consent required" (Settings → Login settings), own session and offline session lifetimes (Advanced → Advanced settings).
5. **Designer:** set `HD_MCP_OAUTH_CLIENT_ID=hetida-designer-mcp` in the backend and `"mcp": {"clientId": "hetida-designer-mcp"}` in the frontend configuration, so that the home tab shows the new client id.

**Requiring a role**, two ways which can be combined:

* In the designer: `HD_MCP_ALLOWED_ROLE=<role>`. Users without the role can sign in, but every tool call returns a message that the role is missing. This also works with variant 1.
* In Keycloak: duplicate the "browser" authentication flow, add a conditional sub-flow at its end with the condition "Condition - user role" (your role, "Negate output" on) and the step "Deny access", and bind the flow to the MCP client (client → Advanced → Authentication flow overrides → Browser Flow). Users without the role then get no token at all.

The client id is part of each user's MCP client configuration. When switching from variant 1 to variant 2 later, users have to add the server again with the command from the home tab and sign in once more. To revoke MCP access for everybody, disable the client.

!!! note
    The Keycloak steps follow the admin console of Keycloak 25 (the version of the repository's compose files); names may differ slightly in other versions.
