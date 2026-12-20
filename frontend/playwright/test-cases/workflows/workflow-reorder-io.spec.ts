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

interface Operator {
  transformation_id: string;
  inputs: { name: string }[];
  outputs: { name: string }[];
}

// The upgrade of operators, e.g. with "Upgrade workflow operators", takes over
// the order of the inputs and outputs of the new revision. Optional inputs are
// not moved to the end.
test('Upgrade an operator to a revision with reordered inputs and outputs', async ({
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { component, workflow } = names(browserName, testInfo.retry);
  const componentDefinition = {
    name: component,
    category,
    description: 'Has inputs and outputs to be reordered',
    versionTag,
    inputs: [
      { name: 'a', dataType: 'INT' },
      { name: 'opt', dataType: 'INT', defaultValue: '1' },
      { name: 'b', dataType: 'INT' }
    ],
    outputs: ['x', 'y'].map(name => ({ name, dataType: 'INT' })),
    functionBody: 'return {"x": a + opt, "y": b}',
    documentation: ''
  };
  const componentId = await backendApi.createComponent(componentDefinition);
  await backendApi.releaseComponent(componentId);
  const { revision_group_id: revisionGroupId } =
    await backendApi.getTransformation(componentId);
  const reorderedComponentId = await backendApi.createComponent({
    ...componentDefinition,
    versionTag: '0.2.0',
    revisionGroupId,
    inputs: ['b', 'opt', 'a'].map(name =>
      componentDefinition.inputs.find(input => input.name === name)
    ),
    outputs: ['y', 'x'].map(name => ({ name, dataType: 'INT' }))
  });
  await backendApi.releaseComponent(reorderedComponentId);
  const workflowId = await backendApi.createWorkflow({
    name: workflow,
    category,
    versionTag,
    operatorTransformationIds: [componentId]
  });
  const operator = async (): Promise<Operator> => {
    const { content } = await backendApi.getTransformation(workflowId);
    return (content as unknown as { operators: Operator[] }).operators[0];
  };
  const ioNames = ({ inputs, outputs }: Operator) =>
    [inputs, outputs].map(ios => ios.map(io => io.name));
  expect(ioNames(await operator())).toEqual([
    ['a', 'opt', 'b'],
    ['x', 'y']
  ]);

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();
  await hetidaDesigner.clickWorkflowsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${workflow}(${versionTag})`
  );

  // Act
  await hetidaDesigner.clickIconInToolbar('Upgrade_workflow_operators');

  // Assert
  await expect
    .poll(async () => (await operator()).transformation_id, {
      timeout: 15000
    })
    .toEqual(reorderedComponentId);
  expect(ioNames(await operator())).toEqual([
    ['b', 'opt', 'a'],
    ['y', 'x']
  ]);
});

// A transformation can only be deleted once no workflow contains it anymore.
test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { component, workflow } = names(browserName, testInfo.retry);
  for (const name of [workflow, component]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
