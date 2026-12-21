"""The tools of the designer's MCP server

They call the same functions as the REST API endpoints, so the same checks apply as for the
designer UI, and return compact text for the model.
"""

from mcp.server.mcpserver import MCPServer

from hetdesrun.mcp.tools import knowledge, lifecycle, read, run, write


def register_tools(server: MCPServer) -> None:
    read.register(server)
    write.register(server)
    lifecycle.register(server)
    run.register(server)
    knowledge.register(server)
