const moment = require('moment');
import { expect, test } from '../fixtures/fixture';

const componentCategory = 'Test';
const componentTag = '0.1.0';
const inputName = 'frame';

const componentNameFor = (browserName: string, retry: number) =>
  `Test execute singletsframe input component ${browserName} ${retry}`;

interface WrappedFrame {
  __hd_wrapped_data_object__: string;
  __data__: Record<string, Record<string, unknown>>;
}

test.beforeEach(
  async ({ page, hetidaDesigner, backendApi, browserName }, testInfo) => {
    const componentName = componentNameFor(browserName, testInfo.retry);

    const componentId = await backendApi.createComponent({
      name: componentName,
      category: componentCategory,
      description: 'Returns its SINGLETSFRAME input',
      versionTag: componentTag,
      inputs: [{ name: inputName, dataType: 'SINGLETSFRAME' }],
      outputs: [{ name: 'result', dataType: 'SINGLETSFRAME' }],
      functionBody: `return {"result": ${inputName}}`,
      documentation: ''
    });

    // The designer opens the transformations given by id in the url in tabs.
    // This is about the wiring dialog, so the component is opened that way
    // rather than by a double click in the navigation, which in firefox
    // occasionally hits another item or the category header while the
    // navigation is still being laid out. Like reloadPage, wait for the fonts:
    // leaving the page aborts their downloads, which firefox logs as errors.
    await page.evaluate(() => document.fonts.ready);
    await page.goto(`home?id=${componentId}`, {
      waitUntil: 'domcontentloaded'
    });

    await hetidaDesigner.openExecuteDialog(
      `Execute Component ${componentName} ${componentTag}`
    );
  }
);

// Like the inputs of the other frame types, a manual SINGLETSFRAME input is entered in the json
// editor, which offers an example to start from.
test('Execute a component with a manual SINGLETSFRAME input', async ({
  page,
  hetidaDesigner
}) => {
  // Act
  const valueInput = page.getByTestId(`${inputName}-value-input-wiring-dialog`);
  await valueInput.click();
  await page.waitForSelector(
    `mat-dialog-container:has-text("Json input for ${inputName}")`
  );
  const editorContent = page.locator('hd-json-editor >> .view-lines');
  await expect(editorContent).toContainText('timestamp');
  await expect(editorContent).not.toContainText('metric');
  await hetidaDesigner.clickByTestId('save-json-editor');

  // The json editor writes its content back into the wiring form
  // asynchronously. Executing before that lands would send an empty value.
  await expect(valueInput).toHaveValue(/timestamp/, { timeout: 15000 });

  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  // The example is a valid SINGLETSFRAME, which is passed through unchanged.
  const result = JSON.parse(
    await page
      .locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
      .innerText()
  ) as WrappedFrame;
  expect(result.__data__).toEqual({
    value: { 0: 1, 1: 1.2, 2: 0.5 },
    timestamp: {
      0: '2019-08-01T15:42:36.000Z',
      1: '2019-08-01T15:45:36.000Z',
      2: '2019-08-01T15:48:36.000Z'
    }
  });
});

// Like for SERIES and MULTITSFRAME, the time range to load is selected for a SINGLETSFRAME input
// wired to an adapter source.
test('Execute a component with a SINGLETSFRAME input from the Python-Demo-Adapter', async ({
  page,
  hetidaDesigner
}) => {
  // Arrange
  const timestampRangeFrom = moment('2023-01-01T12:00Z', 'YYYY-MM-DD HH:mm');
  const timestampRangeTo = moment('2023-01-01T18:00Z', 'YYYY-MM-DD HH:mm');

  // Act
  await hetidaDesigner.selectItemInDropdown(
    `${inputName}-adapter-list-input-wiring-dialog`,
    'Python-Demo-Adapter'
  );
  await hetidaDesigner.clickByTestId(
    `${inputName}-browse-sources-input-wiring-dialog`
  );
  await page.waitForSelector('mat-dialog-container:has-text("Search Sources")');
  await hetidaDesigner.typeInInputByTestId(
    'search-tree-node',
    'Influx Temperature With State'
  );
  await hetidaDesigner.selectSourceSearchResult(0);
  await hetidaDesigner.clickByTestId(`${inputName}-node-wiring-context-menu`);
  await page.mouse.click(0, 0); // Close context menu
  await hetidaDesigner.clickByTestId('done-tree-node-modal');

  await hetidaDesigner.clickByTestId(
    `${inputName}-timestamp-range-input-wiring-dialog`
  );
  await hetidaDesigner.selectTimestampRange(
    timestampRangeFrom,
    timestampRangeTo
  );

  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  // The demo adapter provides hourly values with a state for each of them.
  const result = JSON.parse(
    await page
      .locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
      .innerText()
  ) as WrappedFrame;
  expect(Object.keys(result.__data__).sort()).toEqual([
    'state',
    'timestamp',
    'value'
  ]);
  expect(Object.keys(result.__data__.timestamp)).toHaveLength(7);
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  await backendApi.deleteTransformationsByName(
    componentNameFor(browserName, testInfo.retry)
  );
});
