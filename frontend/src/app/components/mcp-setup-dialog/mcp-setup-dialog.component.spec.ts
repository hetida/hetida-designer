import { ComponentFixture, TestBed, waitForAsync } from '@angular/core/testing';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { BasicTestModule } from 'src/app/basic-test.module';
import { McpConnection } from './mcp-connection';
import { McpSetupDialogComponent } from './mcp-setup-dialog.component';

describe('McpSetupDialogComponent', () => {
  let fixture: ComponentFixture<McpSetupDialogComponent>;
  const dialogRef = jasmine.createSpyObj('MatDialogRef', ['close']);

  function create(connection: McpConnection): HTMLElement {
    TestBed.overrideProvider(MAT_DIALOG_DATA, { useValue: connection });
    fixture = TestBed.createComponent(McpSetupDialogComponent);
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  function text(element: HTMLElement, testId: string): string | undefined {
    return element
      .querySelector(`[data-testid="${testId}"]`)
      ?.textContent?.trim();
  }

  beforeEach(waitForAsync(() => {
    TestBed.configureTestingModule({
      imports: [BasicTestModule, McpSetupDialogComponent],
      providers: [
        { provide: MAT_DIALOG_DATA, useValue: {} },
        { provide: MatDialogRef, useValue: dialogRef }
      ]
    }).compileComponents();
  }));

  it('shows the connection values and the Claude Code command with auth', () => {
    const element = create({
      url: 'https://designer.example.com/hdapi/mcp',
      authEnabled: true,
      clientId: 'hetida-designer',
      callbackPort: 33418,
      redirectUri: 'http://localhost:33418/callback',
      authServerMetadataUrl:
        'https://auth.example.com/realms/hetida/.well-known/openid-configuration'
    });
    expect(text(element, 'mcp-url')).toBe(
      'https://designer.example.com/hdapi/mcp'
    );
    expect(text(element, 'mcp-client-id')).toBe('hetida-designer');
    expect(text(element, 'mcp-redirect-uri')).toBe(
      'http://localhost:33418/callback'
    );
    expect(text(element, 'mcp-claude-code-command')).toContain(
      'claude mcp add-json hetida-designer'
    );
    expect(element.textContent).toContain('/mcp');
  });

  it('shows only the url without auth', () => {
    const q = String.fromCharCode(39); // a single quote
    const element = create({
      url: 'http://localhost:8080/api/mcp',
      authEnabled: false
    });
    expect(text(element, 'mcp-url')).toBe('http://localhost:8080/api/mcp');
    expect(element.querySelector('[data-testid="mcp-client-id"]')).toBeNull();
    expect(text(element, 'mcp-claude-code-command')).toBe(
      `claude mcp add-json hetida-designer ${q}{"type":"http","url":"http://localhost:8080/api/mcp"}${q} --scope user`
    );
  });

  it('copies values to the clipboard', async () => {
    const writeText = spyOn(navigator.clipboard, 'writeText').and.resolveTo();
    const element = create({
      url: 'http://localhost:8080/api/mcp',
      authEnabled: false
    });
    element
      .querySelector<HTMLButtonElement>(
        '[data-testid="mcp-claude-code-command-copy"]'
      )
      ?.click();
    // the then-callback of the clipboard promise runs after it
    await writeText.calls.mostRecent().returnValue;
    await Promise.resolve();
    expect(writeText).toHaveBeenCalledWith(fixture.componentInstance.command);
    expect(fixture.componentInstance.copied).toBe(
      fixture.componentInstance.command
    );
  });

  it('closes', () => {
    const element = create({ url: 'http://x/mcp', authEnabled: false });
    element
      .querySelector<HTMLButtonElement>(
        '[data-testid="close-btn-mcp-setup-dialog"]'
      )
      ?.click();
    expect(dialogRef.close).toHaveBeenCalled();
  });
});
