import { APIRequestContext, Page } from '@playwright/test';
import { BackendApi } from '../fixtures/backend-api';
import { expect, test } from '../fixtures/fixture';
import { HetidaDesigner } from '../page-objects/hetida-designer';

// Wirings of metadata types, i.e. sources and sinks of type metadata(...):
// * A source or sink without metadataKey, like every source and sink of the component adapter,
//   is wired directly (ref_id_type SOURCE or SINK, ref_id its id).
// * A source or sink with metadataKey, like those of the Python-Demo-Adapter, stands for metadata
//   attached to its thing node (ref_id_type THINGNODE, ref_id the thing node, ref_key the key).
// * Metadata of a thing node can also be wired via its metadata menu.

const category = 'Test';
const tag = '0.1.0';
const demoAdapterId = 'demo-adapter-python';

const nameFor = (kind: string, browserName: string, retry: number) =>
  `Test metadata wiring ${kind} ${browserName} ${retry}`;
const kinds = [
  'component',
  'source',
  'sink',
  'demo tree component',
  'demo search component',
  'demo menu component',
  'demo source metadata component'
];

const openComponent = async (page: Page, id: string) => {
  await page.evaluate(() => document.fonts.ready);
  await page.goto(`home?id=${id}`);
};

const wireFromSearch = async (
  page: Page,
  hetidaDesigner: HetidaDesigner,
  ioName: string,
  direction: 'input' | 'output',
  adapterName: string,
  search: string,
  resultText?: string
) => {
  await hetidaDesigner.selectItemInDropdown(
    direction === 'input'
      ? `${ioName}-adapter-list-input-wiring-dialog`
      : `${ioName}-adapter-output-wiring-dialog`,
    adapterName
  );
  await hetidaDesigner.clickByTestId(
    direction === 'input'
      ? `${ioName}-browse-sources-input-wiring-dialog`
      : `${ioName}-browse-destinations-output-wiring-dialog`
  );
  await page.waitForSelector(
    `mat-dialog-container:has-text("${direction === 'input' ? 'Search Sources' : 'Search Sinks'}")`
  );
  await hetidaDesigner.typeInInputByTestId('search-tree-node', search);
  const results = page.locator('hd-node-search .node-item');
  await (
    resultText === undefined
      ? results.first()
      : results.filter({ hasText: resultText }).first()
  ).click();
  await hetidaDesigner.clickByTestId(`${ioName}-node-wiring-context-menu`);
  await page.mouse.click(0, 0); // Close context menu
  await hetidaDesigner.clickByTestId('done-tree-node-modal');
};

/**
 * Executes and returns the result of this execution. The protocol viewer still shows the result
 * of a previous execution for a moment, so the result is taken from the response.
 */
const execute = async (
  page: Page,
  hetidaDesigner: HetidaDesigner
): Promise<{
  error: unknown;
  output_results_by_output_name: Record<string, unknown>;
}> => {
  const executed = page.waitForResponse(
    response =>
      response.request().method() === 'POST' &&
      response.url().endsWith('/transformations/execute')
  );
  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  const response = await executed;
  expect(response.ok()).toBe(true);
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');
  return response.json();
};

const protocolResult = (page: Page) =>
  page.locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1');

type StoredWiring = {
  input_wirings: Record<string, unknown>[];
  output_wirings: Record<string, unknown>[];
};

const storedWiring = async (
  backendApi: BackendApi,
  id: string
): Promise<StoredWiring> =>
  (await backendApi.getTransformation(id)).test_wiring as StoredWiring;

test('Component adapter sources and sinks of metadata types are wired directly', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = nameFor('component', browserName, testInfo.retry);
  const sourceName = nameFor('source', browserName, testInfo.retry);
  const sinkName = nameFor('sink', browserName, testInfo.retry);

  const sourceId = await backendApi.createComponent({
    name: sourceName,
    category,
    description: 'Source with a STRING output, i.e. metadata(string)',
    versionTag: tag,
    inputs: [{ name: 'prefix', dataType: 'STRING' }],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": prefix + " via source"}',
    documentation: ''
  });
  await backendApi.releaseComponent(sourceId);
  const sinkId = await backendApi.createComponent({
    name: sinkName,
    category,
    description: 'Sink with a STRING data input, i.e. metadata(string)',
    versionTag: tag,
    inputs: [
      { name: 'data', dataType: 'STRING' },
      { name: 'expected', dataType: 'STRING' }
    ],
    outputs: [],
    // Fails the execution unless both the data and the filter arrive
    functionBody:
      'if data != expected:\n    raise ValueError("sink got unexpected data")\nreturn {}',
    documentation: ''
  });
  await backendApi.releaseComponent(sinkId);
  const componentId = await backendApi.createComponent({
    name: componentName,
    category,
    description: 'Shows its input and sends it to a sink',
    versionTag: tag,
    inputs: [{ name: 'text', dataType: 'STRING' }],
    outputs: [
      { name: 'shown', dataType: 'STRING' },
      { name: 'stored', dataType: 'STRING' }
    ],
    functionBody: 'return {"shown": text, "stored": text}',
    documentation: ''
  });
  const dialogTitle = `Execute Component ${componentName} ${tag}`;

  // Act
  await openComponent(page, componentId);
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await wireFromSearch(
    page,
    hetidaDesigner,
    'text',
    'input',
    'Component Adapter',
    sourceName
  );
  await page
    .getByTestId('text-free-text-filter-input-wiring-dialog')
    .fill('hello');
  await wireFromSearch(
    page,
    hetidaDesigner,
    'stored',
    'output',
    'Component Adapter',
    sinkName
  );
  await page
    .getByTestId('stored-free-text-filter-input-wiring-dialog')
    .fill('hello via source');
  const result = await execute(page, hetidaDesigner);

  // Assert
  expect(result.error).toBeNull();
  expect(result.output_results_by_output_name).toEqual({
    shown: 'hello via source'
  });
  await expect(protocolResult(page)).toHaveText('hello via source');

  const wiring = await storedWiring(backendApi, componentId);
  expect(wiring.input_wirings[0]).toMatchObject({
    workflow_input_name: 'text',
    adapter_id: 'component-adapter',
    ref_id: sourceId,
    ref_id_type: 'SOURCE',
    type: 'metadata(string)',
    filters: { prefix: 'hello' }
  });
  expect(wiring.input_wirings[0]['ref_key'] ?? null).toBeNull();
  expect(wiring.output_wirings[0]).toMatchObject({
    workflow_output_name: 'stored',
    adapter_id: 'component-adapter',
    ref_id: sinkId,
    ref_id_type: 'SINK',
    type: 'metadata(string)',
    filters: { expected: 'hello via source' }
  });
  expect(wiring.output_wirings[0]['ref_key'] ?? null).toBeNull();

  // Reopened, the wiring is shown as it was saved and executes again
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await expect(
    page.getByTestId('text-browse-sources-input-wiring-dialog')
  ).toHaveValue(`${sourceName} (${tag})`);
  await expect(
    page.getByTestId('text-free-text-filter-input-wiring-dialog')
  ).toHaveValue('hello');
  await expect(
    page.getByTestId('stored-browse-destinations-output-wiring-dialog')
  ).toHaveValue(`${sinkName} (${tag})`);
  await expect(
    page.getByTestId('stored-free-text-filter-input-wiring-dialog')
  ).toHaveValue('hello via source');
  const resultAgain = await execute(page, hetidaDesigner);
  expect(resultAgain.error).toBeNull();
  expect(resultAgain.output_results_by_output_name).toEqual({
    shown: 'hello via source'
  });
  expect(await storedWiring(backendApi, componentId)).toEqual(wiring);
});

const treeRow = (page: Page, name: string) =>
  page
    .locator('hd-tree-node .virtual-scroll-container .hd-align-items-center')
    .filter({ has: page.getByText(name, { exact: true }) });

/** Wires via the tree of the Python-Demo-Adapter, below Plants / Plant A */
const wireFromPlantATree = async (
  page: Page,
  hetidaDesigner: HetidaDesigner,
  ioName: string,
  direction: 'input' | 'output',
  nodeName: string
) => {
  await hetidaDesigner.selectItemInDropdown(
    direction === 'input'
      ? `${ioName}-adapter-list-input-wiring-dialog`
      : `${ioName}-adapter-output-wiring-dialog`,
    'Python-Demo-Adapter'
  );
  await hetidaDesigner.clickByTestId(
    direction === 'input'
      ? `${ioName}-browse-sources-input-wiring-dialog`
      : `${ioName}-browse-destinations-output-wiring-dialog`
  );
  await treeRow(page, 'Plants').getByRole('button').click();
  await treeRow(page, 'Plant A').getByRole('button').click();
  await treeRow(page, nodeName)
    .locator('mat-icon', { hasText: 'more_horiz' })
    .click();
  await hetidaDesigner.clickByTestId(`${ioName}-node-wiring-context-menu`);
  await page.mouse.click(0, 0); // Close context menu
  await hetidaDesigner.clickByTestId('done-tree-node-modal');
};

const demoComponent = (name: string) => ({
  name,
  category,
  description: 'Shows its input and sets an anomaly state',
  versionTag: tag,
  inputs: [{ name: 'text', dataType: 'STRING' }],
  outputs: [
    { name: 'shown', dataType: 'STRING' },
    { name: 'anomaly', dataType: 'BOOLEAN' }
  ],
  functionBody: 'return {"shown": text, "anomaly": True}',
  documentation: ''
});

const anomalyStateOfPlantA = async (
  request: APIRequestContext,
  backendApi: BackendApi
) => {
  const url = `${await backendApi.getAdapterUrl(demoAdapterId)}/thingNodes/root.plantA/metadata/Anomaly%20State`;
  return {
    reset: async () => {
      const response = await request.post(url, {
        data: { key: 'Anomaly State', value: false }
      });
      expect(response.ok()).toBe(true);
    },
    value: async () =>
      ((await (await request.get(url)).json()) as { value: unknown }).value
  };
};

const expectedDemoWiring = {
  input: {
    workflow_input_name: 'text',
    adapter_id: demoAdapterId,
    ref_id: 'root.plantA',
    ref_id_type: 'THINGNODE',
    ref_key: 'Temperature Unit',
    type: 'metadata(string)',
    filters: { latex_mode: 'yes' }
  },
  output: {
    workflow_output_name: 'anomaly',
    adapter_id: demoAdapterId,
    ref_id: 'root.plantA',
    ref_id_type: 'THINGNODE',
    ref_key: 'Anomaly State',
    type: 'metadata(boolean)'
  }
};

test('Python-Demo-Adapter source and sink with metadataKey from the tree are wired as thing node metadata', async ({
  page,
  request,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = nameFor(
    'demo tree component',
    browserName,
    testInfo.retry
  );
  const componentId = await backendApi.createComponent(
    demoComponent(componentName)
  );
  const dialogTitle = `Execute Component ${componentName} ${tag}`;
  const anomalyState = await anomalyStateOfPlantA(request, backendApi);

  // Act
  await openComponent(page, componentId);
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await wireFromPlantATree(
    page,
    hetidaDesigner,
    'text',
    'input',
    'Temperature Unit'
  );
  // The Latex filter of this source
  await page
    .getByTestId('text-free-text-filter-input-wiring-dialog')
    .fill('yes');
  await wireFromPlantATree(
    page,
    hetidaDesigner,
    'anomaly',
    'output',
    'Anomaly State'
  );
  await anomalyState.reset();
  const result = await execute(page, hetidaDesigner);

  // Assert
  expect(result.output_results_by_output_name).toEqual({ shown: '$^\\circ$C' });
  await expect(protocolResult(page)).toHaveText('$^\\circ$C');
  expect(await anomalyState.value()).toBe(true);
  const wiring = await storedWiring(backendApi, componentId);
  expect(wiring.input_wirings[0]).toMatchObject(expectedDemoWiring.input);
  expect(wiring.output_wirings[0]).toMatchObject(expectedDemoWiring.output);

  // Reopened, the wiring is shown as it was saved and executes again
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await expect
    .soft(page.getByTestId('text-browse-sources-input-wiring-dialog'))
    .toHaveValue('Temperature Unit');
  await expect
    .soft(page.getByTestId('text-free-text-filter-input-wiring-dialog'))
    .toHaveValue('yes');
  await expect
    .soft(page.getByTestId('anomaly-browse-destinations-output-wiring-dialog'))
    .toHaveValue('Anomaly State');
  await anomalyState.reset();
  const resultAgain = await execute(page, hetidaDesigner);
  expect
    .soft(resultAgain.output_results_by_output_name)
    .toEqual({ shown: '$^\\circ$C' });
  expect.soft(await anomalyState.value()).toBe(true);
  expect.soft(await storedWiring(backendApi, componentId)).toEqual(wiring);
});

test('Python-Demo-Adapter source and sink with metadataKey from the search are wired as thing node metadata', async ({
  page,
  request,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = nameFor(
    'demo search component',
    browserName,
    testInfo.retry
  );
  const componentId = await backendApi.createComponent(
    demoComponent(componentName)
  );
  const dialogTitle = `Execute Component ${componentName} ${tag}`;
  const anomalyState = await anomalyStateOfPlantA(request, backendApi);

  // Act
  await openComponent(page, componentId);
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await wireFromSearch(
    page,
    hetidaDesigner,
    'text',
    'input',
    'Python-Demo-Adapter',
    'Temperature Unit',
    'Plant A'
  );
  await page
    .getByTestId('text-free-text-filter-input-wiring-dialog')
    .fill('yes');
  await wireFromSearch(
    page,
    hetidaDesigner,
    'anomaly',
    'output',
    'Python-Demo-Adapter',
    'Anomaly State',
    'Plant A'
  );
  await anomalyState.reset();
  const savedTestWiring = page.waitForRequest(
    req =>
      req.method() === 'PUT' &&
      req.url().endsWith(`/transformations/${componentId}`)
  );
  await hetidaDesigner.clickByTestId('execute-wiring-dialog');

  // Assert
  const sent = (await savedTestWiring).postDataJSON().test_wiring;
  expect.soft(sent.input_wirings[0]).toMatchObject(expectedDemoWiring.input);
  expect.soft(sent.output_wirings[0]).toMatchObject(expectedDemoWiring.output);
  await expect(protocolResult(page)).toHaveText('$^\\circ$C');
  expect(await anomalyState.value()).toBe(true);
});

test('Python-Demo-Adapter metadata of a thing node via its metadata menu', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = nameFor(
    'demo menu component',
    browserName,
    testInfo.retry
  );
  const componentId = await backendApi.createComponent({
    name: componentName,
    category,
    description: 'Shows its input',
    versionTag: tag,
    inputs: [{ name: 'age', dataType: 'INT' }],
    outputs: [{ name: 'shown', dataType: 'INT' }],
    functionBody: 'return {"shown": age}',
    documentation: ''
  });
  const dialogTitle = `Execute Component ${componentName} ${tag}`;

  // Plant A was built on 2012-12-07, see the Python-Demo-Adapter
  const today = new Date();
  const plantAgeInYears =
    today.getFullYear() -
    2012 -
    (today.getMonth() < 11 || (today.getMonth() === 11 && today.getDate() < 7)
      ? 1
      : 0);

  // Act
  await openComponent(page, componentId);
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await hetidaDesigner.selectItemInDropdown(
    'age-adapter-list-input-wiring-dialog',
    'Python-Demo-Adapter'
  );
  await hetidaDesigner.clickByTestId('age-browse-sources-input-wiring-dialog');
  await treeRow(page, 'Plants').getByRole('button').click();
  await treeRow(page, 'Plant A')
    .locator('mat-icon', { hasText: 'ballot' })
    .click();
  await hetidaDesigner.selectItemInDropdown(
    'age-meta-data-wiring-modal',
    'Plant Age in Years'
  );
  await expect(page.locator('.mat-mdc-select-panel')).toBeHidden();
  // Close the metadata menu
  await page
    .locator('.cdk-overlay-backdrop.contextDropDown')
    .click({ position: { x: 1, y: 1 } });
  await hetidaDesigner.clickByTestId('done-tree-node-modal');
  const result = await execute(page, hetidaDesigner);

  // Assert
  expect(result.output_results_by_output_name).toEqual({
    shown: plantAgeInYears
  });
  await expect(protocolResult(page)).toHaveText(String(plantAgeInYears));
  const wiring = await storedWiring(backendApi, componentId);
  expect(wiring.input_wirings[0]).toMatchObject({
    workflow_input_name: 'age',
    adapter_id: demoAdapterId,
    ref_id: 'root.plantA',
    ref_id_type: 'THINGNODE',
    ref_key: 'Plant Age in Years',
    type: 'metadata(int)'
  });

  // Reopened, the wiring is shown as it was saved and executes again
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await expect
    .soft(page.getByTestId('age-browse-sources-input-wiring-dialog'))
    .toHaveValue('Plant Age in Years');
  const resultAgain = await execute(page, hetidaDesigner);
  expect
    .soft(resultAgain.output_results_by_output_name)
    .toEqual({ shown: plantAgeInYears });
  expect.soft(await storedWiring(backendApi, componentId)).toEqual(wiring);
});

test('Python-Demo-Adapter metadata of a source via its metadata menu', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = nameFor(
    'demo source metadata component',
    browserName,
    testInfo.retry
  );
  const componentId = await backendApi.createComponent({
    name: componentName,
    category,
    description: 'Shows its inputs',
    versionTag: tag,
    inputs: [
      { name: 'max_value', dataType: 'FLOAT' },
      { name: 'config', dataType: 'ANY' }
    ],
    outputs: [{ name: 'shown', dataType: 'ANY' }],
    functionBody: 'return {"shown": {"max": max_value, "config": config}}',
    documentation: ''
  });
  const dialogTitle = `Execute Component ${componentName} ${tag}`;
  // See the metadata of the temperature sources of the Python-Demo-Adapter
  const expectedResult = { shown: { max: 150.0, config: { mode: 'prod' } } };

  // Act
  await openComponent(page, componentId);
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  for (const ioName of ['max_value', 'config']) {
    // Only inputs with an adapter can be wired via the metadata menu
    await hetidaDesigner.selectItemInDropdown(
      `${ioName}-adapter-list-input-wiring-dialog`,
      'Python-Demo-Adapter'
    );
  }
  await hetidaDesigner.clickByTestId(
    'max_value-browse-sources-input-wiring-dialog'
  );
  // The tree only shows sources of the data type of the input, FLOAT here. The source with the
  // metadata is a timeseries, so it only shows up without this filter.
  await hetidaDesigner.clickByTestId('select-type-tree-node');
  await page.getByRole('option', { name: '-', exact: true }).click();
  for (const thingNode of ['Plants', 'Plant A', 'Pickling Unit']) {
    await treeRow(page, thingNode).getByRole('button').click();
  }
  await treeRow(page, 'Pickling Unit Influx').getByRole('button').click();
  await treeRow(page, 'Influx Temperature')
    .locator('mat-icon', { hasText: 'ballot' })
    .click();
  for (const [ioName, metadataKey] of [
    ['max_value', 'Max Value'],
    ['config', 'Sensor Config']
  ]) {
    await hetidaDesigner.selectItemInDropdown(
      `${ioName}-meta-data-wiring-modal`,
      metadataKey
    );
    await expect(page.locator('.mat-mdc-select-panel')).toBeHidden();
  }
  // Close the metadata menu
  await page
    .locator('.cdk-overlay-backdrop.contextDropDown')
    .click({ position: { x: 1, y: 1 } });
  await hetidaDesigner.clickByTestId('done-tree-node-modal');
  const result = await execute(page, hetidaDesigner);

  // Assert
  expect(result.error).toBeNull();
  expect(result.output_results_by_output_name).toEqual(expectedResult);
  const wiring = await storedWiring(backendApi, componentId);
  const sourceMetadataWiring = {
    adapter_id: demoAdapterId,
    ref_id: 'root.plantA.picklingUnit.influx.temp',
    ref_id_type: 'SOURCE'
  };
  expect(wiring.input_wirings).toEqual([
    expect.objectContaining({
      ...sourceMetadataWiring,
      workflow_input_name: 'max_value',
      ref_key: 'Max Value',
      type: 'metadata(float)'
    }),
    expect.objectContaining({
      ...sourceMetadataWiring,
      workflow_input_name: 'config',
      ref_key: 'Sensor Config',
      type: 'metadata(any)'
    })
  ]);

  // Reopened, the wiring is shown as it was saved and executes again
  await hetidaDesigner.openExecuteDialog(dialogTitle);
  await expect
    .soft(page.getByTestId('max_value-browse-sources-input-wiring-dialog'))
    .toHaveValue('Max Value');
  await expect
    .soft(page.getByTestId('config-browse-sources-input-wiring-dialog'))
    .toHaveValue('Sensor Config');
  const resultAgain = await execute(page, hetidaDesigner);
  expect
    .soft(resultAgain.output_results_by_output_name)
    .toEqual(expectedResult);
  expect.soft(await storedWiring(backendApi, componentId)).toEqual(wiring);
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  for (const kind of kinds) {
    await backendApi.deleteTransformationsByName(
      nameFor(kind, browserName, testInfo.retry)
    );
  }
});
