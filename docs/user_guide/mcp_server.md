# Working with AI assistants (MCP)

hetida designer offers an [MCP](https://modelcontextprotocol.io) server. AI assistants with MCP support can use it to work on the components and workflows of a designer instance with your account: search and read them, create and change them, run their unit tests and test executions, and release, deprecate or delete them.

The server is a standard MCP server. It is tested with [Claude Code](https://code.claude.com) in VS Code (or in the terminal), which this page uses as example. Other MCP clients work if they meet the [requirements](#other-mcp-clients).

The designer itself does not call any AI service and stores no conversations: the chat, the model and the conversations are those of your AI assistant.

## Setup

On the home tab of the designer, open **Use with AI assistants (MCP)** in the "Documentation" list. It shows the connection values of this designer instance and the command for Claude Code:

1. Add the server once, by running the shown command in a terminal, e.g.
   ```shell
   claude mcp add-json hetida-designer '{"type":"http","url":"https://designer.example.com/hdapi/mcp","oauth":{"clientId":"hetida-designer","callbackPort":33418,"authServerMetadataUrl":"https://auth.example.com/realms/hetida/.well-known/openid-configuration"}}' --scope user
   ```
   `--scope user` makes it available in all your projects. Use another name than `hetida-designer` for further designer instances.
2. In the Claude Code chat in VS Code, enter `/mcp`, select `hetida-designer` and sign in. The browser shows the usual login of the designer; afterwards Claude Code keeps you signed in and renews the access token itself.
3. Ask for what you need, e.g. "Find a hetida designer component for resampling time series" or "Write a new hetida designer component which computes daily energy sums from power values, with unit tests".

Without authentication (e.g. the local development setup) the server needs no sign-in:

```shell
claude mcp add --transport http hetida-designer http://localhost:8080/api/mcp
```

### Team setup

Instead of the command, a team can commit the server entry as `.mcp.json` in a repository it opens in VS Code:

```json
{
  "mcpServers": {
    "hetida-designer": {
      "type": "http",
      "url": "https://designer.example.com/hdapi/mcp",
      "oauth": {
        "clientId": "hetida-designer",
        "callbackPort": 33418,
        "authServerMetadataUrl": "https://auth.example.com/realms/hetida/.well-known/openid-configuration"
      }
    }
  }
}
```

Claude Code asks once whether to use the project's server; then sign in with `/mcp` as above.

## What the assistant can do

The tools of the server, grouped:

* **Read:** search transformations, also by [tags](./versioning_and_lifecycle.md#tags), read a transformation as JSON or a component as Python module, read component code with line numbers, list the workflows using a transformation.
* **Write:** create components and workflows (always as drafts), replace a transformation as a whole (the central tool, like the update endpoint of the REST API), replace a part of a component's code.
* **Lifecycle:** release, deprecate, delete, create a new revision (not of base components and workflows, as in the designer UI), copy, upgrade the operators of a workflow.
* **Run:** run the unit tests of a component, execute a component or workflow with its test wiring or another wiring.
* **Knowledge:** guides for components, workflows, wirings and the lifecycle, the documentation of the running designer version, read-only access to the source of the installed Python packages and of the designer itself.

The assistant gets short instructions from the server and reads the guides when needed. Since hetida designer is open source, assistants with web access can also read this documentation and the [repository](https://github.com/hetida/hetida-designer).

Components can be read and written in two ways: as JSON (inputs and outputs in the io interface, the generated header of the code is updated from it, as in the designer UI) or as Python module in the designer's file format (inputs and outputs in `COMPONENT_INFO`, documentation as module docstring, test wiring as `TEST_WIRING_FROM_PY_FILE_IMPORT`, see [special code parts](./component_writing/special_parts.md)). Workflows are read and written as JSON; their layout can be tidied with the "Auto layout" button of the workflow editor.

## Permissions

Your AI assistant decides when it asks before using a tool. Claude Code asks before each tool call by default. To allow tools without asking, e.g. reading and testing, add them to the permissions in `.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "mcp__hetida-designer__search_transformations",
      "mcp__hetida-designer__get_transformation",
      "mcp__hetida-designer__run_unit_tests",
      "mcp__hetida-designer__execute"
    ]
  }
}
```

We recommend to keep releasing, deprecating and deleting on "ask". Released and deprecated transformations are only overwritten when you explicitly ask for it.

## Working alongside the designer window

* Changes of the assistant are stored in the designer right away; there is no local copy. **Reload the designer page** to see them.
* Do not edit the same transformation in the designer while the assistant works on it: the designer saves its own state with every change in the editor and would overwrite the assistant's changes.
* The assistant passes the version it read with every change. If the transformation was changed in the meantime, e.g. in the designer, nothing is written and the assistant reads it again ("changed since you read it").
* Workflows written by the assistant can be tidied with the "Auto layout" button.

## Other MCP clients

Every MCP client meeting these requirements can use the server:

* Remote MCP over Streamable HTTP.
* With authentication: OAuth (authorization code flow with PKCE) with a configurable, pre-registered client id. The server offers no dynamic client registration.
* A redirect URI the administrators have registered at the Keycloak client. Claude Code uses `http://localhost:33418/callback` (its fixed `callbackPort`); other clients use their own.
* Network access to the designer: clients running on your computer (IDE extensions, command line tools) reach internal designer instances; clients running in the cloud of their provider would need a designer reachable from the internet.

The connection values are shown on the home tab (see [Setup](#setup)).

## Troubleshooting

* **"Needs authentication" / not connected:** sign in again with `/mcp`.
* **"Your account lacks the role ...":** the administrators restrict MCP access to a role; ask them for it, then sign in again.
* **Long test executions time out:** raise the tool timeout of your client, for Claude Code e.g. `MCP_TOOL_TIMEOUT=600000` (milliseconds) in the environment of VS Code. Ingresses may have their own timeouts, see [MCP endpoint](../deployment_operation/mcp.md).
* **Sign out:** in Claude Code `/mcp` → `hetida-designer` → clear authentication.

## Data

What the tools return, i.e. code, documentation, outputs of test executions (including data loaded via adapters) and logs, goes to the AI provider of your assistant, under the terms you or your company agreed with it. The designer itself sends nothing to AI services.
