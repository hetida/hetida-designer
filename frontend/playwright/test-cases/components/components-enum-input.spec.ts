import { expect, test } from '../fixtures/fixture';

const componentCategory = 'Test';
const componentTag = '0.1.0';

const componentNameFor = (browserName: string, retry: number) =>
  `Test enum input component ${browserName} ${retry}`;

test('Configure an ENUM input with allowed values and a default value', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const componentName = componentNameFor(browserName, testInfo.retry);
  const componentInputName = 'method';
  const componentOutputName = 'result';
  const enumValues = ['sum', 'mean', 'max'];
  const defaultValue = 'mean';

  // Act
  // Add a new test component
  await hetidaDesigner.clickComponentsInNavigation();
  await hetidaDesigner.clickAddButtonInNavigation('Add component');
  await page.waitForSelector(
    'mat-dialog-container:has-text("Create new component")'
  );
  await hetidaDesigner.typeInInputById('name', componentName);
  await hetidaDesigner.typeInInputById('category', componentCategory);
  await hetidaDesigner.typeInInputById('description', 'Has an ENUM input');
  await hetidaDesigner.typeInInputById('tag', componentTag);
  await hetidaDesigner.clickByTestId(
    'create component-copy-transformation-dialog'
  );

  // Configure component I/O
  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(
    `mat-dialog-container:has-text("Configure Input / Output for Component ${componentName} ${componentTag}")`
  );
  await hetidaDesigner.clickByTestId('add-input-component-io-dialog');
  await hetidaDesigner.typeInInputByTestId(
    'new_input_1-label-input-component-io-dialog',
    componentInputName
  );
  await hetidaDesigner.selectItemInDropdown(
    `${componentInputName}-type-input-component-io-dialog`,
    'OPTIONAL'
  );
  await hetidaDesigner.selectItemInDropdown(
    `${componentInputName}-data-type-input-component-io-dialog`,
    'ENUM'
  );

  // An ENUM input cannot be saved without allowed values
  await expect(page.getByTestId('save-component-io-dialog')).toBeDisabled();

  const enumValueInput = page.getByTestId(
    `${componentInputName}-enum-values-input-component-io-dialog`
  );
  for (const enumValue of enumValues) {
    await enumValueInput.fill(enumValue);
    await enumValueInput.press('Enter');
  }
  const enumValueChips = page
    .getByTestId(`${componentInputName}-enum-values-component-io-dialog`)
    .locator('mat-chip-row .mdc-evolution-chip__text-label');
  await expect(enumValueChips).toHaveText(enumValues);

  // null and values already added are not added, the reason is shown
  await enumValueInput.fill('null');
  await enumValueInput.press('Enter');
  await expect(enumValueChips).toHaveText(enumValues);
  await expect(enumValueInput).toHaveValue('null');
  await expect(
    page.getByTestId(
      `${componentInputName}-enum-value-rejection-component-io-dialog`
    )
  ).toHaveText('"null" stands for None and cannot be an allowed value');
  await enumValueInput.fill('');

  // The default value is selected from the allowed values or null
  const defaultValueSelect = page.getByTestId(
    `${componentInputName}-optional-input-default-value-component-io-dialog`
  );
  await expect(defaultValueSelect).toHaveText('null');
  await defaultValueSelect.click();
  await expect(page.locator('mat-option')).toHaveText(['null', ...enumValues]);
  await page.getByRole('option', { name: defaultValue, exact: true }).click();
  await expect(defaultValueSelect).toHaveText(defaultValue);
  await defaultValueSelect.click();
  await page.getByRole('option', { name: 'null', exact: true }).click();
  await expect(defaultValueSelect).toHaveText('null');
  await defaultValueSelect.click();
  await page.getByRole('option', { name: defaultValue, exact: true }).click();
  await expect(defaultValueSelect).toHaveText(defaultValue);

  await hetidaDesigner.clickByTestId('add-output-component-io-dialog');
  await hetidaDesigner.typeInInputByTestId(
    'new_output_1-label-output-component-io-dialog',
    componentOutputName
  );

  // ENUM is only available for inputs
  await page
    .getByTestId(`${componentOutputName}-type-output-component-io-dialog`)
    .click();
  await expect(page.locator('mat-option')).not.toHaveText([/ENUM/]);
  await expect(
    page.getByRole('option', { name: 'STRING', exact: true })
  ).toBeVisible();
  await page.getByRole('option', { name: 'STRING', exact: true }).click();

  await hetidaDesigner.clickByTestId('save-component-io-dialog');

  // Assert
  await expect
    .poll(
      async () => {
        const [stub] =
          await backendApi.findTransformationsByName(componentName);
        const input = stub?.io_interface.inputs[0];
        return input === undefined
          ? null
          : {
              dataType: input.data_type,
              enumValues: input.enum_values,
              type: input.type,
              value: input.value
            };
      },
      { timeout: 15000 }
    )
    .toEqual({
      dataType: 'ENUM',
      enumValues,
      type: 'OPTIONAL',
      value: defaultValue
    });

  const [stub] = await backendApi.findTransformationsByName(componentName);
  const component = await backendApi.getTransformation(stub.id);
  expect(component.content).toContain(`"enum_values": ["sum", "mean", "max"],`);
  expect(component.content).toContain(`${componentInputName}="mean"`);

  // The default value null (None) is shown after reopening the dialog, although the
  // backend omits it
  const ioDialogTitle = `Configure Input / Output for Component ${componentName} ${componentTag}`;
  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(
    `mat-dialog-container:has-text("${ioDialogTitle}")`
  );
  await defaultValueSelect.click();
  await page.getByRole('option', { name: 'null', exact: true }).click();
  await hetidaDesigner.clickByTestId('save-component-io-dialog');
  await expect
    .poll(
      async () =>
        (await backendApi.getTransformation(stub.id)).io_interface.inputs[0]
          .value ?? null,
      { timeout: 15000 }
    )
    .toBeNull();

  // reload the component from the backend, its tab stays open
  await hetidaDesigner.reloadPage();
  await hetidaDesigner.clickIconInToolbar('Configure_IO');
  await page.waitForSelector(
    `mat-dialog-container:has-text("${ioDialogTitle}")`
  );
  await expect(defaultValueSelect).toHaveText('null');
  await hetidaDesigner.clickByTestId('close-component-io-dialog');

  // as well as in the execution dialog
  await hetidaDesigner.openExecuteDialog(
    `Execute Component ${componentName} ${componentTag}`
  );
  await expect(
    page.getByTestId(`${componentInputName}-value-input-wiring-dialog`)
  ).toHaveText('null');
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  await backendApi.deleteTransformationsByName(
    componentNameFor(browserName, testInfo.retry)
  );
});
