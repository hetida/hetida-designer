import { Page } from '@playwright/test';
import { expect, test } from '../fixtures/fixture';

const category = 'Test';
const versionTag = '0.1.0';

const componentName = (browserName: string, retry: number) =>
  `Test reorder io component ${browserName} ${retry}`;

/** The labels of the inputs or outputs in the order of their rows */
const labels = (page: Page, ioKind: 'input' | 'output') =>
  page
    .getByTestId(`${ioKind}s-component-io-dialog`)
    .locator(`input[data-testid$="-label-${ioKind}-component-io-dialog"]`)
    .evaluateAll(inputs =>
      inputs.map(input => (input as HTMLInputElement).value)
    );

// Inputs and outputs of a draft component are reordered by drag and drop in the
// io dialog, which sets the order of its io interface.
test('Reorder the inputs and outputs of a component', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const component = componentName(browserName, testInfo.retry);
  const componentId = await backendApi.createComponent({
    name: component,
    category,
    description: 'Has inputs and outputs to be reordered',
    versionTag,
    inputs: ['a', 'b', 'c'].map(name => ({ name, dataType: 'INT' })),
    outputs: ['x', 'y'].map(name => ({ name, dataType: 'INT' })),
    functionBody: 'return {"x": a, "y": b + c}',
    documentation: ''
  });

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();
  await hetidaDesigner.clickComponentsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${component}(${versionTag})`
  );
  const dialogTitle = `Configure Input / Output for Component ${component} ${versionTag}`;

  // Act
  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(`mat-dialog-container:has-text("${dialogTitle}")`);
  await hetidaDesigner.dragByHandleOnto(
    'c-move-input-component-io-dialog',
    'a-move-input-component-io-dialog'
  );
  await expect.poll(() => labels(page, 'input')).toEqual(['c', 'a', 'b']);
  await hetidaDesigner.dragByHandleOnto(
    'x-move-output-component-io-dialog',
    'y-move-output-component-io-dialog'
  );
  await expect.poll(() => labels(page, 'output')).toEqual(['y', 'x']);
  await hetidaDesigner.clickByTestId('save-component-io-dialog');

  // Assert
  await expect
    .poll(
      async () => {
        const { io_interface: ioInterface } =
          await backendApi.getTransformation(componentId);
        return [ioInterface.inputs, ioInterface.outputs].map(ios =>
          ios.map(io => io.name)
        );
      },
      { timeout: 15000 }
    )
    .toEqual([
      ['c', 'a', 'b'],
      ['y', 'x']
    ]);

  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(`mat-dialog-container:has-text("${dialogTitle}")`);
  expect(await labels(page, 'input')).toEqual(['c', 'a', 'b']);
  expect(await labels(page, 'output')).toEqual(['y', 'x']);
  await hetidaDesigner.clickByTestId('cancel-component-io-dialog');
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  await backendApi.deleteTransformationsByName(
    componentName(browserName, testInfo.retry)
  );
});
