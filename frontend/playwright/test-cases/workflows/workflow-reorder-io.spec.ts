import { Page } from '@playwright/test';
import { expect, test } from '../fixtures/fixture';

const category = 'Test';
const versionTag = '0.1.0';

const names = (browserName: string, retry: number) => {
  const suffix = `${browserName} ${retry}`;
  return {
    component: `Test reorder workflow io component ${suffix}`,
    workflow: `Test reorder io workflow ${suffix}`
  };
};

/** The connectors of the inputs or outputs in the order of their rows */
const connectors = (page: Page, ioKind: 'input' | 'output') =>
  page
    .getByTestId(`${ioKind}s-workflow-io-dialog`)
    .locator(`[data-testid$="-move-${ioKind}-workflow-io-dialog"]`)
    .evaluateAll(dragHandles =>
      dragHandles.map(
        dragHandle => dragHandle.getAttribute('data-testid').split('-')[0]
      )
    );

// Inputs and outputs of a draft workflow are reordered by drag and drop in the
// io dialog, which sets the order of its io interface. A fixed input which
// becomes dynamic keeps the position it is moved to.
test('Reorder the inputs and outputs of a workflow', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { component, workflow } = names(browserName, testInfo.retry);
  // test ids are lower case
  const operator = component.toLowerCase();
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
  await backendApi.releaseComponent(componentId);
  const workflowId = await backendApi.createWorkflow({
    name: workflow,
    category,
    versionTag,
    operatorTransformationIds: [componentId]
  });
  const ioInterfaceNames = async () => {
    const { io_interface: ioInterface } =
      await backendApi.getTransformation(workflowId);
    return [ioInterface.inputs, ioInterface.outputs].map(ios =>
      ios.map(io => io.name)
    );
  };

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();
  await hetidaDesigner.clickWorkflowsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${workflow}(${versionTag})`
  );
  const openIODialog = async () => {
    await hetidaDesigner.clickIconInToolbar('Configure_IO');
    await page.waitForSelector(
      `mat-dialog-container:has-text("Configure Input / Output for Workflow ${workflow} ${versionTag}")`
    );
  };

  await openIODialog();
  for (const input of ['a', 'c']) {
    await hetidaDesigner.typeInInputByTestId(
      `${input}-${operator}-field-name-input-workflow-io-dialog`,
      `wf_${input}`
    );
  }
  await hetidaDesigner.selectItemInDropdown(
    `b-${operator}-dynamic-fixed-workflow-io-dialog`,
    'FIXED'
  );
  await hetidaDesigner.typeInInputByTestId(
    `b-${operator}-input-data-workflow-io-dialog`,
    '1'
  );
  for (const output of ['x', 'y']) {
    await hetidaDesigner.typeInInputByTestId(
      `${output}-${operator}-field-name-output-workflow-io-dialog`,
      `wf_${output}`
    );
  }
  await hetidaDesigner.clickByTestId('save-workflow-io-dialog');
  await expect.poll(ioInterfaceNames, { timeout: 15000 }).toEqual([
    ['wf_a', 'wf_c'],
    ['wf_x', 'wf_y']
  ]);

  // Act
  await openIODialog();
  // the fixed input comes after the dynamic ones
  await expect.poll(() => connectors(page, 'input')).toEqual(['a', 'c', 'b']);
  await hetidaDesigner.selectItemInDropdown(
    `b-${operator}-dynamic-fixed-workflow-io-dialog`,
    'REQUIRED'
  );
  await hetidaDesigner.typeInInputByTestId(
    `b-${operator}-field-name-input-workflow-io-dialog`,
    'wf_b'
  );
  await hetidaDesigner.dragByHandleOnto(
    `b-${operator}-move-input-workflow-io-dialog`,
    `a-${operator}-move-input-workflow-io-dialog`
  );
  await expect.poll(() => connectors(page, 'input')).toEqual(['b', 'a', 'c']);
  await hetidaDesigner.dragByHandleOnto(
    `x-${operator}-move-output-workflow-io-dialog`,
    `y-${operator}-move-output-workflow-io-dialog`
  );
  await expect.poll(() => connectors(page, 'output')).toEqual(['y', 'x']);
  await hetidaDesigner.clickByTestId('save-workflow-io-dialog');

  // Assert
  await expect.poll(ioInterfaceNames, { timeout: 15000 }).toEqual([
    ['wf_b', 'wf_a', 'wf_c'],
    ['wf_y', 'wf_x']
  ]);

  await openIODialog();
  expect(await connectors(page, 'input')).toEqual(['b', 'a', 'c']);
  expect(await connectors(page, 'output')).toEqual(['y', 'x']);
  await hetidaDesigner.clickByTestId('cancel-workflow-io-dialog');
});

// A transformation can only be deleted once no workflow contains it anymore.
test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { component, workflow } = names(browserName, testInfo.retry);
  for (const name of [workflow, component]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
