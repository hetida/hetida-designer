import { Configuration } from 'src/app/service/configuration/config.service';
import {
  claudeCodeCommand,
  claudeCodeEntry,
  mcpConnection
} from './mcp-connection';

describe('mcpConnection', () => {
  const page = 'https://designer.example.com/some/route?id=1';
  const withAuth: Configuration = {
    apiEndpoint: '/hdapi',
    authEnabled: true,
    authConfig: {
      authority: 'https://auth.example.com/realms/hetida/',
      clientId: 'hetida-designer',
      userNameAttribute: 'preferred_username'
    }
  };

  it('uses only the url without auth, made absolute', () => {
    expect(
      mcpConnection({ apiEndpoint: '/hdapi/', authEnabled: false }, page)
    ).toEqual({
      url: 'https://designer.example.com/hdapi/mcp',
      authEnabled: false
    });
    expect(
      mcpConnection(
        { apiEndpoint: 'http://localhost:8080/api', authEnabled: false },
        'http://localhost:4200/'
      ).url
    ).toBe('http://localhost:8080/api/mcp');
  });

  it('defaults to the frontend client and authority with auth', () => {
    expect(mcpConnection(withAuth, page)).toEqual({
      url: 'https://designer.example.com/hdapi/mcp',
      authEnabled: true,
      clientId: 'hetida-designer',
      callbackPort: 33418,
      redirectUri: 'http://localhost:33418/callback',
      authServerMetadataUrl:
        'https://auth.example.com/realms/hetida/.well-known/openid-configuration'
    });
  });

  it('takes overrides from the mcp block of the configuration', () => {
    const connection = mcpConnection(
      {
        ...withAuth,
        mcp: {
          url: 'https://other.example.com/mcp',
          clientId: 'hetida-designer-mcp',
          callbackPort: 40000
        }
      },
      page
    );
    expect(connection.url).toBe('https://other.example.com/mcp');
    expect(connection.clientId).toBe('hetida-designer-mcp');
    expect(connection.redirectUri).toBe('http://localhost:40000/callback');
  });
});

describe('claudeCodeCommand', () => {
  const q = String.fromCharCode(39); // a single quote
  it('adds the server with OAuth settings for the current user', () => {
    const connection = mcpConnection(
      {
        apiEndpoint: '/hdapi',
        authEnabled: true,
        authConfig: {
          authority: 'https://auth.example.com/realms/hetida',
          clientId: 'hetida-designer',
          userNameAttribute: 'preferred_username'
        }
      },
      'https://designer.example.com/'
    );
    expect(claudeCodeCommand(connection)).toBe(
      `claude mcp add-json hetida-designer ${q}{"type":"http","url":"https://designer.example.com/hdapi/mcp",` +
        '"oauth":{"clientId":"hetida-designer","callbackPort":33418,' +
        `"authServerMetadataUrl":"https://auth.example.com/realms/hetida/.well-known/openid-configuration"}}${q} --scope user`
    );
  });

  it('leaves out an http authorization server metadata url', () => {
    // Claude Code only accepts https there and finds the server via the MCP server otherwise
    const connection = mcpConnection(
      {
        apiEndpoint: 'http://localhost:8080/api',
        authEnabled: true,
        authConfig: {
          authority: 'http://localhost:8081/realms/hetida-designer',
          clientId: 'hetida-designer',
          userNameAttribute: 'preferred_username'
        }
      },
      'http://localhost:4200/'
    );
    expect(claudeCodeEntry(connection)).toEqual({
      type: 'http',
      url: 'http://localhost:8080/api/mcp',
      oauth: { clientId: 'hetida-designer', callbackPort: 33418 }
    });
  });

  it('escapes single quotes for the shell', () => {
    const command = claudeCodeCommand({
      url: `https://example.com/it${q}s/mcp`,
      authEnabled: false
    });
    expect(command).toContain(`it${q}\\${q}${q}s`);
  });
});
