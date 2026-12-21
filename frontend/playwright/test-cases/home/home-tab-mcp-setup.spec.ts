import { test, expect } from '../fixtures/fixture';

test('Show how to use the designer with AI assistants via MCP', async ({
  page,
  hetidaDesigner
}) => {
  // Arrange
  await hetidaDesigner.clickTabInNavigation(0);

  // Act
  await page.getByTestId('open-mcp-setup').click();

  // Assert
  const dialog = page.getByTestId('mcp-setup-dialog');
  await expect(dialog).toBeVisible();
  const url = (await page.getByTestId('mcp-url').textContent())?.trim() ?? '';
  expect(url).toMatch(/^https?:\/\/.+\/mcp$/);
  await expect(page.getByTestId('mcp-claude-code-command')).toContainText(
    `claude mcp add-json hetida-designer '{"type":"http","url":"${url}"`
  );

  // the shown URL is the MCP endpoint of the backend
  const response = await page.request.post(url, {
    headers: {
      Accept: 'application/json, text/event-stream',
      'Content-Type': 'application/json'
    },
    data: { jsonrpc: '2.0', id: 1, method: 'tools/list', params: {} }
  });
  if (response.status() !== 401) {
    // without auth in the test setup the tools are listed
    expect(response.status()).toBe(200);
    const tools = (await response.json()).result.tools as { name: string }[];
    expect(tools.map(tool => tool.name)).toContain('update_transformation');
  }

  await page.getByTestId('close-btn-mcp-setup-dialog').click();
  await expect(dialog).toBeHidden();

  await hetidaDesigner.clearTest();
});
