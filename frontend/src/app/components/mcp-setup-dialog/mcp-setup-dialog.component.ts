import { Component, Inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import {
  MAT_DIALOG_DATA,
  MatDialogActions,
  MatDialogContent,
  MatDialogRef,
  MatDialogTitle
} from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import {
  claudeCodeCommand,
  MCP_SERVER_NAME,
  McpConnection
} from './mcp-connection';

export const MCP_DOCUMENTATION_URL =
  'https://hetida.github.io/hetida-designer/user_guide/mcp_server/';

interface ConnectionValue {
  label: string;
  value: string;
  testId: string;
}

/**
 * How to use this designer instance with AI assistants via MCP, with its connection values
 * and the command for Claude Code
 */
@Component({
  selector: 'hd-mcp-setup-dialog',
  templateUrl: './mcp-setup-dialog.component.html',
  styleUrls: ['./mcp-setup-dialog.component.scss'],
  standalone: true,
  imports: [
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatButtonModule,
    MatIcon
  ]
})
export class McpSetupDialogComponent {
  public readonly serverName = MCP_SERVER_NAME;
  public readonly documentationUrl = MCP_DOCUMENTATION_URL;
  public readonly command: string;
  public readonly values: ConnectionValue[];
  public copied: string | null = null;

  constructor(
    public dialogRef: MatDialogRef<McpSetupDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public connection: McpConnection
  ) {
    this.command = claudeCodeCommand(connection);
    this.values = [
      { label: 'MCP server URL', value: connection.url, testId: 'mcp-url' }
    ];
    if (connection.authEnabled) {
      this.values.push(
        {
          label: 'OAuth client id',
          value: connection.clientId ?? '',
          testId: 'mcp-client-id'
        },
        {
          label: 'Redirect URI (callback port)',
          value: connection.redirectUri ?? '',
          testId: 'mcp-redirect-uri'
        },
        {
          label: 'Authorization server metadata',
          value: connection.authServerMetadataUrl ?? '',
          testId: 'mcp-auth-server'
        }
      );
    }
  }

  public copy(text: string): void {
    navigator.clipboard.writeText(text).then(
      () => {
        this.copied = text;
        setTimeout(() => {
          if (this.copied === text) {
            this.copied = null;
          }
        }, 1500);
      },
      err => {
        console.error('Failed to copy to clipboard:', err);
      }
    );
  }

  public close(): void {
    this.dialogRef.close();
  }
}
