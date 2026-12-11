import { expect, test } from '../fixtures/fixture';

const category = 'Test';
const versionTag = '0.1.0';

const names = (browserName: string, retry: number) => {
  const suffix = `${browserName} ${retry}`;
  return {
    component: `Test enum inputs component ${suffix}`,
    workflow: `Test enum inputs workflow ${suffix}`
  };
};

// The allowed values of the ENUM inputs of an operator are offered for constants
// in the workflow io dialog and passed on to the inputs of the workflow.
test('Use ENUM inputs of an operator as fixed and as workflow input', async ({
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
    description: 'Concatenates its ENUM inputs',
    versionTag,
    inputs: [
      { name: 'mode', dataType: 'ENUM', enumValues: ['first', 'second'] },
      { name: 'method', dataType: 'ENUM', enumValues: ['sum', 'mean', 'max'] }
    ],
    outputs: [{ name: 'result', dataType: 'STRING' }],
    functionBody: 'return {"result": mode + "-" + method}',
    documentation: ''
  });
  await backendApi.releaseComponent(componentId);
  const workflowId = await backendApi.createWorkflow({
    name: workflow,
    category,
    versionTag,
    operatorTransformationIds: [componentId]
  });

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();

  // Act
  await hetidaDesigner.clickWorkflowsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${workflow}(${versionTag})`
  );

  // Configure workflow I/O
  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(
    `mat-dialog-container:has-text("Configure Input / Output for Workflow ${workflow} ${versionTag}")`
  );
  await hetidaDesigner.selectItemInDropdown(
    `mode-${operator}-dynamic-fixed-workflow-io-dialog`,
    'FIXED'
  );
  await hetidaDesigner.clickByTestId(
    `mode-${operator}-input-data-workflow-io-dialog`
  );
  await expect(page.locator('mat-option')).toHaveText(['first', 'second']);
  await page.getByRole('option', { name: 'second', exact: true }).click();
  await hetidaDesigner.typeInInputByTestId(
    `method-${operator}-field-name-input-workflow-io-dialog`,
    'wf_method'
  );
  await hetidaDesigner.typeInInputByTestId(
    `result-${operator}-field-name-output-workflow-io-dialog`,
    'result'
  );
  await hetidaDesigner.clickByTestId('save-workflow-io-dialog');

  // The workflow input gets the allowed values of the operator input
  await expect
    .poll(
      async () =>
        (
          await backendApi.getTransformation(workflowId)
        ).io_interface.inputs.map(input => [
          input.name,
          input.data_type,
          input.enum_values
        ]),
      { timeout: 15000 }
    )
    .toEqual([['wf_method', 'ENUM', ['sum', 'mean', 'max']]]);

  // Execute workflow
  await hetidaDesigner.openExecuteDialog(
    `Execute Workflow ${workflow} ${versionTag}`
  );
  await hetidaDesigner.clickByTestId('wf_method-value-input-wiring-dialog');
  await expect(page.locator('mat-option')).toHaveText(['sum', 'mean', 'max']);
  await page.getByRole('option', { name: 'max', exact: true }).click();
  await hetidaDesigner.clickByTestId('execute-wiring-dialog');
  await page.waitForSelector('hd-protocol-viewer >> .protocol-content');

  // Assert
  await expect(
    page.locator('hd-protocol-viewer >> .protocol-content >> span >> nth=1')
  ).toHaveText('second-max');
});

// A transformation can only be deleted once no workflow contains it anymore.
test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { component, workflow } = names(browserName, testInfo.retry);
  for (const name of [workflow, component]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
