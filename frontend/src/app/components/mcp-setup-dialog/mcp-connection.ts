import {
  Configuration,
  McpConfig
} from 'src/app/service/configuration/config.service';

/** The fixed local callback port of MCP clients like Claude Code (backend: HD_MCP_OAUTH_CALLBACK_PORT) */
export const DEFAULT_MCP_CALLBACK_PORT = 33418;

export const MCP_SERVER_NAME = 'hetida-designer';

// a single quote: as literal, eslint and prettier disagree on its quotes
const QUOTE = String.fromCharCode(39);

/** How MCP clients connect to the MCP server of this designer instance */
export interface McpConnection {
  url: string;
  authEnabled: boolean;
  clientId?: string;
  callbackPort?: number;
  redirectUri?: string;
  authServerMetadataUrl?: string;
}

/**
 * The connection values of this instance, from its frontend configuration
 *
 * The MCP URL is the (absolute) apiEndpoint plus /mcp, the client id the one of the frontend
 * and the authorization server its authority, unless the optional "mcp" block of the
 * configuration overrides them (e.g. for a separate Keycloak client for MCP).
 */
export function mcpConnection(
  config: Configuration,
  pageUrl: string
): McpConnection {
  const mcp: McpConfig = config.mcp ?? {};
  const apiEndpoint = new URL(config.apiEndpoint, pageUrl).href.replace(
    /\/+$/,
    ''
  );
  const url = mcp.url ?? `${apiEndpoint}/mcp`;
  if (!config.authEnabled) {
    return { url, authEnabled: false };
  }
  const callbackPort = mcp.callbackPort ?? DEFAULT_MCP_CALLBACK_PORT;
  const authority = config.authConfig?.authority?.replace(/\/+$/, '');
  return {
    url,
    authEnabled: true,
    clientId: mcp.clientId ?? config.authConfig?.clientId,
    callbackPort,
    redirectUri: `http://localhost:${callbackPort}/callback`,
    authServerMetadataUrl:
      mcp.authServerMetadataUrl ??
      (authority ? `${authority}/.well-known/openid-configuration` : undefined)
  };
}

/** The server entry for Claude Code (the format of .mcp.json) */
export function claudeCodeEntry(
  connection: McpConnection
): Record<string, unknown> {
  const entry: Record<string, unknown> = { type: 'http', url: connection.url };
  if (connection.authEnabled) {
    const oauth: Record<string, unknown> = {
      clientId: connection.clientId,
      callbackPort: connection.callbackPort
    };
    // Claude Code only accepts an https authServerMetadataUrl; without it, it finds the
    // authorization server via the metadata of the MCP server.
    if (connection.authServerMetadataUrl?.startsWith('https://')) {
      oauth.authServerMetadataUrl = connection.authServerMetadataUrl;
    }
    entry.oauth = oauth;
  }
  return entry;
}

/** The terminal command adding the MCP server to Claude Code for the current user */
export function claudeCodeCommand(connection: McpConnection): string {
  // single quotes for the shell, a single quote within as '\''
  const json = JSON.stringify(claudeCodeEntry(connection))
    .split(QUOTE)
    .join(`${QUOTE}\\${QUOTE}${QUOTE}`);
  return `claude mcp add-json ${MCP_SERVER_NAME} ${QUOTE}${json}${QUOTE} --scope user`;
}
