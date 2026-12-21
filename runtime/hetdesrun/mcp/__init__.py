"""MCP server of the designer backend

AI assistants with MCP support (e.g. Claude Code in VS Code) use the tools of this server to
search, read, create, change, release and test transformations of this designer instance. The
endpoint is /api/mcp (Streamable HTTP, stateless, JSON responses). With HD_USE_AUTH it is an
OAuth resource server accepting the same Keycloak access tokens as the REST API.
"""
