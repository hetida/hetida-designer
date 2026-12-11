import { expect, test } from '../fixtures/fixture';

const componentCategory = 'Test';
const componentTag = '0.1.0';

const componentNameFor = (browserName: string, retry: number) =>
  `Test execute enum input component ${browserName} ${retry}`;
const uriComponentNameFor = (browserName: string, retry: number) =>
  `Test execute enum input uri component ${browserName} ${retry}`;
const filterComponentNameFor = (browserName: string, retry: number) =>
  `Test execute enum filter component ${browserName} ${retry}`;
const filterSourceComponentNameFor = (browserName: string, retry: number) =>
  `Test enum filter source component ${browserName} ${retry}`;

// Creating a component with an ENUM input through the ui is covered by
// components-enum-input.spec.ts, here it is about the manual input.
test('Execute a component with a manual input for an ENUM input', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = componentNameFor(browserName, testInfo.retry);
  const enumValues = ['sum', 'mean', 'max'];

  await backendApi.createComponent({
    name: componentName,
    category: componentCategory,
    description: 'Returns the value of its ENUM input',
    versionTag: componentTag,
    inputs: [{ name: 'method', dataType: 'ENUM', enumValues }],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": "chosen " + method}',
    documentation: ''
  });

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();

  // Act
  await hetidaDesigner.clickComponentsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(componentCategory);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${componentName}(${componentTag})`
  );
  await hetidaDesigner.openExecuteDialog(
    `Execute Component ${componentName} ${componentTag}`
  );

  // The manual input only offers the allowed values
  await hetidaDesigner.clickByTestId('method-value-input-wiring-dialog');
  await expect(page.locator('mat-option')).toHaveText(enumValues);
  await page.getByRole('option', { name: 'max', exact: true }).click();

  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  await expect(
    page.locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
  ).toHaveText('chosen max');
});

// The base component "Pass Through (String)", which the component adapter provides as source
const passThroughStringId = '2b1b474f-ddf5-1f4d-fec4-17ef9122112b';

// Wirings can be specified by a URI instead of an adapter and a source. The values provided
// for ENUM inputs this way are checked against the allowed values during execution as well.
test('Execute a component with an ENUM input wired via URI', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = uriComponentNameFor(browserName, testInfo.retry);
  const uriFor = (value: string) =>
    `hd://component-adapter/${passThroughStringId}?input=${value}`;

  await backendApi.createComponent({
    name: componentName,
    category: componentCategory,
    description: 'Returns the value of its ENUM input',
    versionTag: componentTag,
    inputs: [
      { name: 'method', dataType: 'ENUM', enumValues: ['sum', 'mean', 'max'] }
    ],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": "chosen " + method}',
    documentation: ''
  });

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();

  // Act
  await hetidaDesigner.clickComponentsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(componentCategory);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${componentName}(${componentTag})`
  );
  const executeDialogTitle = `Execute Component ${componentName} ${componentTag}`;
  await hetidaDesigner.openExecuteDialog(executeDialogTitle);

  await hetidaDesigner.selectItemInDropdown(
    'method-adapter-list-input-wiring-dialog',
    'Specify URI'
  );
  const uriInput = page.getByTestId('method-uri-input-wiring-dialog');
  await uriInput.fill(uriFor('mean'));
  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  await expect(
    page.locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
  ).toHaveText('chosen mean');

  // The URI is kept in the test wiring, a value which is not allowed is rejected
  await hetidaDesigner.openExecuteDialog(executeDialogTitle);
  await expect(uriInput).toHaveValue(uriFor('mean'));
  await uriInput.fill(uriFor('median'));
  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await expect(
    page.locator('hd-protocol-viewer >> .protocol-content')
  ).toContainText("'median' is not one of the allowed values");
});

// The component adapter provides released components as sources, their inputs become filters.
// The filters of ENUM inputs offer the allowed values for selection.
test('Execute a component wired to a component adapter source with an ENUM filter', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = filterComponentNameFor(browserName, testInfo.retry);
  const sourceComponentName = filterSourceComponentNameFor(
    browserName,
    testInfo.retry
  );
  const enumValues = ['sum', 'mean', 'max'];

  const sourceComponentId = await backendApi.createComponent({
    name: sourceComponentName,
    category: componentCategory,
    description: 'Provides the value of its ENUM input',
    versionTag: componentTag,
    inputs: [{ name: 'method', dataType: 'ENUM', enumValues }],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": "chosen " + method}',
    documentation: ''
  });
  await backendApi.releaseComponent(sourceComponentId);
  await backendApi.createComponent({
    name: componentName,
    category: componentCategory,
    description: 'Returns its input',
    versionTag: componentTag,
    inputs: [{ name: 'text', dataType: 'STRING' }],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": text}',
    documentation: ''
  });

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();

  // Act
  await hetidaDesigner.clickComponentsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(componentCategory);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${componentName}(${componentTag})`
  );
  const executeDialogTitle = `Execute Component ${componentName} ${componentTag}`;
  await hetidaDesigner.openExecuteDialog(executeDialogTitle);

  await hetidaDesigner.selectItemInDropdown(
    'text-adapter-list-input-wiring-dialog',
    'Component Adapter'
  );
  await hetidaDesigner.clickByTestId('text-browse-sources-input-wiring-dialog');
  await page.waitForSelector('mat-dialog-container:has-text("Search Sources")');
  await hetidaDesigner.typeInInputByTestId(
    'search-tree-node',
    sourceComponentName
  );
  await hetidaDesigner.selectSourceSearchResult(0);
  await hetidaDesigner.clickByTestId('text-node-wiring-context-menu');
  await page.mouse.click(0, 0); // Close context menu
  await hetidaDesigner.clickByTestId('done-tree-node-modal');

  // The filter of the ENUM input only offers its allowed values
  const methodFilter = page.getByTestId(
    'text-method-enum-filter-input-wiring-dialog'
  );
  await methodFilter.click();
  await expect(page.locator('mat-option')).toHaveText(enumValues);
  await page.getByRole('option', { name: 'max', exact: true }).click();

  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  await expect(
    page.locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
  ).toHaveText('chosen max');

  // The selected value is kept in the test wiring
  await hetidaDesigner.openExecuteDialog(executeDialogTitle);
  await expect(methodFilter).toHaveText('max');
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  for (const nameFor of [
    componentNameFor,
    uriComponentNameFor,
    filterComponentNameFor,
    filterSourceComponentNameFor
  ]) {
    await backendApi.deleteTransformationsByName(
      nameFor(browserName, testInfo.retry)
    );
  }
});
